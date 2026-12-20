# drive_blender.py — headless slider-poker for a BioForge Weird addon.
# Run: blender --background --factory-startup --python drive_blender.py -- <manifest.json> <out_dir>
# Manifest in -> <piece>.glb + <piece>.sidecar.json out. No GUI, no panel,
# no operator context: import addon module, register(), set plain-word
# slider properties from the manifest dict, call build(props) directly.
import bpy, importlib.util, json, os, sys, hashlib

argv = sys.argv[sys.argv.index("--") + 1:]
manifest_path, out_dir = os.path.abspath(argv[0]), os.path.abspath(argv[1])
root = os.path.dirname(manifest_path)
man = json.load(open(manifest_path))
os.makedirs(out_dir, exist_ok=True)

# --- load addon as a module (NOT __main__, so its auto-build guard stays off)
mod_path = os.path.join(root, man["addon_module"])
spec = importlib.util.spec_from_file_location("bf_addon_module", mod_path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print("ADDON", mod.bl_info["name"], ".".join(map(str, mod.bl_info["version"])),
      "materials", getattr(mod, "BF_MATERIALS_VERSION", "?"))
mod.register()

# --- clean factory scene (Cube/Light/Camera never ride the export)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

props = getattr(bpy.context.scene, man["scene_attr"])
# Live-regrow OFF first: slider writes then cannot schedule timer rebuilds.
# (Even with it on, schedule_rebuild no-ops before first build because no
# tagged objects exist yet — verified in source; off is belt-and-braces.)
if hasattr(props, "live_update"):
    props.live_update = False

rna = {p.identifier: p for p in props.bl_rna.properties}
applied, unknown = {}, []
for group in ("sliders", "material_dials"):
    for key, val in man.get(group, {}).items():
        if key not in rna:
            unknown.append(key); continue
        setattr(props, key, val)
        got = getattr(props, key)
        applied[key] = {"plain_word": rna[key].name,
                        "value": list(got) if hasattr(got, "__len__") and not isinstance(got, str) else got,
                        "default": (list(rna[key].default) if hasattr(rna[key], "default") and hasattr(rna[key].default, "__len__") else getattr(rna[key], "default", None))}
if unknown:
    raise SystemExit(f"UNKNOWN SLIDERS in manifest: {unknown}")

# --- build (the same function the Build operator calls)
# Addons differ: Forge returns (parts, stats); Gauntlet returns its
# shell object. Accept both — stats are a receipt nicety, not a gate.
built = mod.build(props)
if isinstance(built, tuple) and len(built) == 2:
    parts, stats = built
else:
    parts, stats = built, {}
print("BUILD", stats)

# Export set: a dedicated collection when the addon makes one (Forge),
# else every object carrying the manifest's flag (Gauntlet builds into
# the scene collection and stamps "weird_gauntlet" on its pieces —
# the user's own scene objects never carry it). Manifest may also
# exclude components (Gauntlet C direction: no inner hand in export).
if man.get("collection"):
    objs = list(bpy.data.collections[man["collection"]].objects)
elif man.get("export_flag"):
    objs = [ob for ob in bpy.data.objects if ob.get(man["export_flag"])]
else:
    raise SystemExit("manifest needs \"collection\" or \"export_flag\"")
exclude = set(man.get("exclude_components", []))
if exclude:
    objs = [ob for ob in objs if ob.get("bf_component") not in exclude]
if not objs:
    raise SystemExit("export set is empty")
for ob in bpy.data.objects:
    ob.select_set(ob in objs)
bpy.context.view_layer.objects.active = objs[0] if objs else None

def world_bbox(ob):
    if ob.type != "MESH":
        return None
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    if not pts:
        return None
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return {"min_m": [round(x, 4) for x in lo], "max_m": [round(x, 4) for x in hi],
            "size_m": [round(hi[i] - lo[i], 4) for i in range(3)]}

part_rows, all_lo, all_hi = [], [1e9]*3, [-1e9]*3
for ob in sorted(objs, key=lambda o: o.name):
    bb = world_bbox(ob)
    if bb:
        for i in range(3):
            all_lo[i] = min(all_lo[i], bb["min_m"][i]); all_hi[i] = max(all_hi[i], bb["max_m"][i])
    part_rows.append({
        "name": ob.name, "type": ob.type,
        "bf_component": ob.get("bf_component"), "bf_feel": ob.get("bf_feel"),
        "bf_recipe": ob.get("bf_recipe"), "bf_owner": ob.get("bf_owner"),
        "verts": len(ob.data.vertices) if ob.type == "MESH" else None,
        "color_attrs": [a.name for a in ob.data.attributes if a.data_type in ("FLOAT_COLOR", "BYTE_COLOR")] if ob.type == "MESH" else [],
        "materials": [s.material.name if s.material else None for s in ob.material_slots],
        "bbox_blender_zup_m": bb})

glb_path = os.path.join(out_dir, man["piece"] + ".glb")
bpy.ops.export_scene.gltf(filepath=glb_path, **man["export"])
print("EXPORTED", glb_path, os.path.getsize(glb_path))

sidecar = {
    "schema": "bioforge-asset-sidecar/1-DRAFT",
    "piece": man["piece"],
    "addon": {"name": mod.bl_info["name"],
              "version": ".".join(map(str, mod.bl_info["version"])),
              "materials_version": getattr(mod, "BF_MATERIALS_VERSION", None),
              "source_file": man["addon_module"],
              "source_sha256": hashlib.sha256(open(mod_path, "rb").read()).hexdigest()},
    "sliders_applied": applied,
    "build_stats": stats,
    "parts": part_rows,
    "overall_bbox_blender_zup_m": {"min_m": [round(x, 4) for x in all_lo],
                                   "max_m": [round(x, 4) for x in all_hi],
                                   "size_m": [round(all_hi[i]-all_lo[i], 4) for i in range(3)]},
    "export_settings": man["export"],
    "glb": {"file": os.path.basename(glb_path), "bytes": os.path.getsize(glb_path),
            "sha256": hashlib.sha256(open(glb_path, "rb").read()).hexdigest()},
}
side_path = os.path.join(out_dir, man["piece"] + ".sidecar.json")
json.dump(sidecar, open(side_path, "w"), indent=2)
print("SIDECAR", side_path)
print("PARTS", len(part_rows), "TAGGED", sum(1 for r in part_rows if r["bf_feel"]))
