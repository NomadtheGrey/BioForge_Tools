# Headless proof for Weird Storage Pod v0.2.0 organic pass.
# ~/workspace/tools/blender-4.2/blender -b --factory-startup -noaudio \
#   --python addons/weird-storage-pod/test_storage_pod_blender.py
import bpy, importlib.util, json, math, os, struct, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
spec = importlib.util.spec_from_file_location(
    "bioforge_weird_storage_pod",
    os.path.join(ROOT, "addons/weird-storage-pod/"
                       "make_weird_storage_pod.py"))
m = importlib.util.module_from_spec(spec)
sys.modules["bioforge_weird_storage_pod"] = m
spec.loader.exec_module(m)
m.register()

fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)

bpy.ops.weird_storage_pod.build()
p = bpy.context.scene.weird_storage_pod
for piece, (coll_name, comp, feels, recipe, _mat) in m.PIECES.items():
    coll = bpy.data.collections.get(coll_name)
    check(coll is not None and len(coll.objects) >= 2,
          f"{piece}: collection {coll_name} built")
    tagged = [o for o in coll.objects
              if o.get("bf_component") == comp
              and o.get("bf_feel") == feels[0]
              and o.get("bf_feels") == ",".join(feels)
              and o.get("bf_recipe") == recipe]
    check(len(tagged) == len(coll.objects),
          f"{piece}: all objects tagged {comp}/{feels}/{recipe}")
check(not any("human" in o.name.lower() or "scale" in o.name.lower()
              for o in bpy.data.objects), "no sample guy anywhere")

# every piece slider moves geometry (bbox or vertex count changes)
def signature(piece):
    coll = bpy.data.collections[m.PIECES[piece][0]]
    verts = sum(len(o.data.vertices) for o in coll.objects
                if o.type == 'MESH')
    zs = [o.matrix_world.translation.z for o in coll.objects]
    dims = []
    for o in coll.objects:
        if o.type == 'MESH':
            dims.extend(round(c, 4) for c in o.dimensions)
    return verts, tuple(dims), tuple(round(z, 4) for z in zs)

SLIDER_MOVES = {
    "supports": ("leg_count", 8), "nest": ("bowl_width", 1.3),
    "shell_bottom": ("cup_depth", 0.5), "sac": ("belly_bulge", 1.25),
    "shell_top": ("dome_height", 0.55), "seal": ("drip_count", 20),
    "lashings": ("lashing_count", 12), "core": ("core_size", 1.7),
}
for piece, (prop, value) in SLIDER_MOVES.items():
    before = signature(piece)
    setattr(p, prop, value)
    check(signature(piece) != before, f"{piece}: slider {prop} live")
    # restore-ish defaults for the export proof
for prop, value in (("leg_count", 5), ("bowl_width", 1.08),
                    ("cup_depth", 0.36), ("belly_bulge", 1.0),
                    ("dome_height", 0.35), ("drip_count", 9),
                    ("lashing_count", 6), ("core_size", 1.0)):
    setattr(p, prop, value)

# organic amount slider moves every piece (0 clean vs 1.4 gnarl)
for piece in m.PIECE_ORDER:
    prop = f"organic_{piece}"
    setattr(p, prop, 0.0)
    clean = signature(piece)
    setattr(p, prop, 1.4)
    check(signature(piece) != clean, f"{piece}: Organic amount live")
    setattr(p, prop, 0.7)

# pod_open: lid rotates, sac mouth follows (overlap timers)
hinge = bpy.data.objects["Pod_LidHinge"]
sac = bpy.data.objects["Pod_StomachSac"]
p.pod_open = 0.0
check(abs(hinge.rotation_euler.x) < 1e-6, "pod_open 0: lid closed")
p.pod_open = 0.35
check(hinge.rotation_euler.x < -0.5, "pod_open .35: lid moving first")
check(abs(sac.data.shape_keys.key_blocks["pod_open"].value) < 1e-6,
      "pod_open .35: sac mouth not started yet")
p.pod_open = 1.0
check(abs(hinge.rotation_euler.x + math.radians(p.open_angle)) < 1e-4,
      "pod_open 1: lid at open angle")
check(abs(sac.data.shape_keys.key_blocks["pod_open"].value - 1.0) < 1e-6,
      "pod_open 1: sac mouth fully open")
check(hinge.animation_data.action.name == "pod_open",
      "action named pod_open")
p.pod_open = 0.0

# master datum: bigger pod, rim rises with it
z_before = bpy.data.objects["Pod_ResinSeal"].dimensions.z
p.pod_size = 1.4
check(bpy.data.objects["Pod_GlowCore"].dimensions.x > 0.3,
      "master Pod size scales pieces")
p.pod_size = 0.9

# export exactly like Adam's ticks, inspect the GLB guts
out = "/tmp/bioforge_storage_pod_test.glb"
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB',
                          export_apply=False, export_extras=True,
                          export_vertex_color='ACTIVE',
                          use_visible=True, use_renderable=True)
d = open(out, 'rb').read()
g = json.loads(d[20:20 + struct.unpack('<I', d[12:16])[0]])
mats = {mm['name']: mm for mm in g.get('materials', [])}
check(len(mats) >= 7, f"export: {len(mats)} materials")
for name, mm in mats.items():
    pbr = mm.get('pbrMetallicRoughness', {})
    base = pbr.get('baseColorFactor', [1, 1, 1, 1])[:3]
    emis = mm.get('emissiveFactor', [0, 0, 0])[:3]
    check(max(base) < 0.98 and sum(base) > 0.05,
          f"export: {name} base coloured {['%.2f' % c for c in base]}")
    check(max(emis) < 0.6,
          f"export: {name} emissive dim {['%.2f' % c for c in emis]}")
comps = {n.get('extras', {}).get('bf_component')
         for n in g.get('nodes', [])}
for _piece, (_c, comp, _f, _r, _m) in m.PIECES.items():
    check(comp in comps, f"export: bf_component {comp} in extras")
check(not any('human' in (n.get('name') or '').lower()
              for n in g.get('nodes', [])), "export: no sample guy")
color0 = sum(1 for mesh in g.get('meshes', [])
             for prim in mesh['primitives']
             if 'COLOR_0' in prim.get('attributes', {}))
check(color0 >= 8, f"export: COLOR_0 on {color0} primitives")
check(len(g.get('animations', [])) >= 1, "export: pod_open animation")
print(f"GLB {len(d)} bytes, {len(g.get('nodes', []))} nodes, "
      f"{len(g.get('meshes', []))} meshes")
print("STORAGE POD ALL PASS" if not fails
      else f"STORAGE POD {len(fails)} FAILURES")
sys.exit(1 if fails else 0)
