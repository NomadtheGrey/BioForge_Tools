# Headless export test (2026-12-18 Godot white-disc regression):
# build Iris Door (house iris + Homestead socket) + Homestead floor
# skin + Overgrowth (glow on) + Gauntlet + Forge in Blender, export
# GLB the way Adam does (extras/tags, vertex colours, shape keys),
# and assert the exported material factors are sane for Godot: no
# white emissive, no white base on vertex-coloured pieces, COLOR_0
# + morphs + bf extras present. Root cause was Attribute-node
# graphs glTF cannot carry (linked Emission Color -> emissiveFactor
# [1,1,1], Attribute Col -> white base, palette gradient -> grey
# vines; palette x shade-Col multiply -> grey gauntlet shell /
# forge branches, fixed same day).
# ~/workspace/tools/blender-4.2/blender -b --factory-startup -noaudio \
#   --python libraries/materials/test_export_materials.py
import bpy, importlib.util, json, os, struct, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    spec.loader.exec_module(m); m.register(); return m

load("bioforge_weird_iris_portal", "addons/weird-iris/make_weird_iris_portal.py")
load("bioforge_weird_homestead", "addons/weird-homestead/make_weird_homestead.py")
load("bioforge_weird_overgrowth", "addons/weird-overgrowth/make_weird_overgrowth.py")
load("bioforge_weird_gauntlet", "addons/weird-gauntlet/make_weird_gauntlet.py")
load("bioforge_weird_forge", "addons/weird-forge/make_weird_forge.py")

bpy.ops.weird_iris.house_preset()
p = bpy.context.scene.weird_homestead
p.piece = "IRIS_SOCKET"; bpy.ops.weird_homestead.build()
p.piece = "ROOT_FLOOR"; bpy.ops.weird_homestead.build()  # clears socket, keeps iris+floor skin
target = next(o for o in bpy.data.objects
              if o.type == 'MESH' and 'floor' in o.name.lower())
bpy.context.view_layer.objects.active = target
target.select_set(True)
bpy.context.scene.weird_overgrowth.glow_on = True
bpy.ops.weird_overgrowth.grow()
bpy.ops.weird_gauntlet.build()
bpy.ops.weird_forge.build()

# live colour dials re-aim exported base (BF_VBASE), Col is
# normalized variation and does not rescale (forge); gauntlet
# recomputes normalized Col from vein_mask
def col_avg(obj_name):
    o = bpy.data.objects[obj_name]
    cols = [tuple(d.color) for d in o.data.attributes["Col"].data]
    return [sum(c[k] for c in cols) / len(cols) for k in range(3)]
branch_before = col_avg("Forge_Branches")
bpy.context.scene.weird_forge.mat_bark_color = (0.48, 0.20, 0.10)
branch_after = col_avg("Forge_Branches")
forge_vbase = next(n for n in bpy.data.materials["Forge_Branch"]
                   .node_tree.nodes if n.name == "BF_VBASE")
forge_base_after = list(forge_vbase.inputs["B"].default_value)[:3]
shell_before = col_avg("GauntletShell")
bpy.context.scene.weird_gauntlet.mat_bark_color = (0.50, 0.25, 0.12)
shell_after = col_avg("GauntletShell")

# Scale references: default OFF; even toggled ON for a scale check
# they must not ride into the .glb (Adam GUI export, 2026-12-18).
hp = bpy.context.scene.weird_homestead
assert hp.show_human is False and hp.show_grid is False
hp.show_human = True; hp.show_grid = True  # worst case: visible rulers
out = "/tmp/bioforge_export_test.glb"
# Adam's export dialog: Visible Objects + Renderable Objects ticked
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB',
                          export_apply=False, export_extras=True,
                          export_vertex_color='ACTIVE',
                          use_visible=True, use_renderable=True)
d = open(out, 'rb').read()
g = json.loads(d[20:20 + struct.unpack('<I', d[12:16])[0]])
mats = {m['name']: m for m in g['materials']}
fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)

for name, m in mats.items():
    e = m.get('emissiveFactor')
    if e:
        check(not (e[0] > 0.9 and e[1] > 0.9 and e[2] > 0.9),
              f"{name} emissive not white {e}")
        check(max(e) <= 1.0, f"{name} emissive <= 1 {e}")
for name in ("PetalBlade", "MembraneVeiny", "GrownSkinBarkVeins"):
    e = mats[name].get('emissiveFactor', [0, 0, 0])
    check(max(e) < 0.35, f"{name} emissive dim {e}")
    check(e[1] > e[0] and e[1] > e[2], f"{name} emissive green {e}")
for name in ("Overgrowth_Vine", "Overgrowth_Leaf",
             "Overgrowth_Thorn", "Overgrowth_Moss"):
    check(name in mats, f"{name} exported")
# Plain Godot 4.7: importer ignores COLOR_0 albedo, so every
# vertex-coloured material must export a non-white baseColorFactor
for name in ("PetalBlade", "PetalBladeVibrant", "MembraneVeiny",
             "GrownSkinBarkVeins", "Homestead_floor_top [bark]",
             "Homestead_ceiling_membrane [membrane]",
             "Overgrowth_Vine", "Overgrowth_Leaf", "GauntletSkinVeins",
             "Forge_Branch"):
    base = mats[name].get('pbrMetallicRoughness', {}).get('baseColorFactor')
    check(base is not None and max(base[:3]) < 0.9,
          f"{name} baseColorFactor coloured (plain 4.7) {base}")
attrs = [m['primitives'][0]['attributes'] for m in g['meshes']]
check(sum('COLOR_0' in a for a in attrs) >= 30,
      f"COLOR_0 on vertex-coloured meshes ({sum('COLOR_0' in a for a in attrs)})")
check(any('targets' in m['primitives'][0] for m in g['meshes']),
      "shape-key morph targets exported")
check(any('bf_component' in json.dumps(n.get('extras', {}))
          for n in g['nodes']), "bf tags in node extras")
# Col final colour, not grey shade: overgrowth vine verts greenish
vine = next(o for o in bpy.data.objects if o.name == "Overgrowth_Vines")
cols = [tuple(d.color) for d in vine.data.attributes["Col"].data]
avg = [sum(c[k] for c in cols) / len(cols) for k in range(3)]
base = mats["Overgrowth_Vine"]['pbrMetallicRoughness']['baseColorFactor']
final = [avg[k] * base[k] for k in range(3)]
check(final[1] > final[0], f"vine final green {final} (Col {avg})")
petal = next(o for o in bpy.data.objects if o.name.startswith("Petal"))
cols = [tuple(d.color) for d in petal.data.attributes["Col"].data]
avg = [sum(c[k] for c in cols) / len(cols) for k in range(3)]
base = mats["PetalBlade"]['pbrMetallicRoughness']['baseColorFactor']
final = [avg[k] * base[k] for k in range(3)]
check(final[2] > final[1] and final[0] > final[1],
      f"petal final purple {final} (Col {avg})")

# gauntlet/forge: Col final colour (not grey shade), emissive dim
check(abs(branch_after[0] - branch_before[0]) < 1e-6,
      f"forge Col normalized, dial does not rescale {branch_before}")
check(abs(forge_base_after[0] - 0.48) < 1e-6,
      f"forge bark dial re-aims exported base {forge_base_after}")
# final colour = exported base x normalized Col
avg = col_avg("Forge_Branches")
final = [avg[k] * forge_base_after[k] for k in range(3)]
check(final[0] > final[1] > final[2],
      f"forge branch final bark brown {final}")
avg = col_avg("GauntletShell")
check(avg[0] > 0.5, f"gauntlet shell Col normalized ~1 at bark {avg}")
for name in ("GauntletSkinVeins", "GauntletCuffBark", "Forge_Branch",
             "Forge_Root", "Forge_Carapace", "Forge_ChamberShell",
             "Forge_SeamGlow", "Forge_MembraneBed", "Forge_Resin",
             "Forge_Vine", "Forge_Moss", "Forge_Leaf"):
    check(name in mats, f"{name} exported")
    e = mats[name].get('emissiveFactor', [0, 0, 0])
    check(max(e) < 0.15, f"{name} emissive dim {e}")

node_names = [n.get('name', '') for n in g['nodes']]
check(not any('ScaleHuman' in n or 'ScaleGrid' in n or 'Human' in n
              for n in node_names),
      f"no scale-human/grid nodes in GLB {node_names}")
check(not any(n.get('extras', {}).get('bf_component') in ('human', 'grid')
              for n in g['nodes']), "no human/grid bf_component in GLB")

print("EXPORT TEST", "ALL PASS" if not fails else f"FAILURES {fails}")
sys.exit(1 if fails else 0)
