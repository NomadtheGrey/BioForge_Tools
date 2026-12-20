# Headless proof for Weird Goggles v0.1.2.
# ~/workspace/tools/blender-4.2/blender -b --factory-startup -noaudio \
#   --python addons/weird-goggles/test_goggles_blender.py
import bpy, importlib.util, math, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
spec = importlib.util.spec_from_file_location(
    "bioforge_weird_goggles",
    os.path.join(ROOT, "addons/weird-goggles/make_weird_goggles.py"))
m = importlib.util.module_from_spec(spec)
sys.modules["bioforge_weird_goggles"] = m
spec.loader.exec_module(m)
m.register()

fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)

bpy.ops.weird_goggles.build()
p = bpy.context.scene.weird_goggles
for piece, (coll_name, comp, feels, recipe, _mat) in m.PIECES.items():
    coll = bpy.data.collections.get(coll_name)
    check(coll is not None and len(coll.objects) >= 2,
          f"{piece}: collection {coll_name} built")
    tagged = [o for o in coll.objects
              if o.get("bf_component") and o.get("bf_feel")
              and o.get("bf_recipe") and o.get("weird_goggles")]
    check(len(tagged) == len(coll.objects),
          f"{piece}: all objects tagged")
check(not any("human" in o.name.lower() or "scale" in o.name.lower()
              for o in bpy.data.objects), "no sample guy anywhere")

# A starter defaults: symmetric, one loupe
check(abs(p.right_lens_bigger - 1.0) < 1e-6, "A: symmetric lenses")
check(p.loupe_count == 1, "A: one loupe")

def signature(piece):
    coll = bpy.data.collections[m.PIECES[piece][0]]
    verts = sum(len(o.data.vertices) for o in coll.objects
                if o.type == 'MESH')
    dims = []
    for o in coll.objects:
        if o.type == 'MESH':
            dims.extend(round(c, 4) for c in o.dimensions)
    return verts, tuple(sorted(dims))

SLIDER_MOVES = {
    "cups": ("rib_count", 20), "lenses": ("lens_dome", 1.8),
    "bridge": ("bridge_arch", 1.9), "strap": ("strand_count", 4),
    "lashings": ("lashing_count", 6), "trim": ("vein_count", 14),
    "loupe": ("loupe_count", 3),
}
for piece, (prop, value) in SLIDER_MOVES.items():
    before = signature(piece)
    setattr(p, prop, value)
    check(signature(piece) != before, f"{piece}: slider {prop} live")

# B upgrade: bigger right lens + loupe stack
p.right_lens_bigger = 1.15
p.loupe_count = 2
lens_r = bpy.data.objects["Goggles_Lens_R"]
lens_l = bpy.data.objects["Goggles_Lens_L"]
check(lens_r.dimensions.x > lens_l.dimensions.x * 1.05,
      "B: right lens bigger")
check(bpy.data.objects.get("Goggles_LoupeRing_2") is not None,
      "B: second loupe in stack")

# loupe flip pose
hinge = bpy.data.objects["Goggles_LoupeHinge"]
p.loupe_flip = 0.0
check(abs(hinge.rotation_euler.x) < 1e-6, "flip 0: loupe down")
p.loupe_flip = 1.0
check(abs(hinge.rotation_euler.x + math.radians(115)) < 1e-4,
      "flip 1: loupe raised")

# loupe count 0 = plain starter, hinge socket remains
p.loupe_count = 0
check(bpy.data.objects.get("Goggles_LoupeRing_1") is None,
      "count 0: no loupe rings")
check(bpy.data.objects.get("Goggles_LoupeKnuckles") is not None,
      "count 0: hinge socket remains")
p.loupe_count = 2
p.loupe_flip = 0.7

# Adjust 2026-12-20: flat loupe (not egg) + see-through resin alpha
loupe_lens = bpy.data.objects["Goggles_LoupeLens_1"]
check(loupe_lens.dimensions.y < 0.0016,
      f"loupe lens flat, thickness {loupe_lens.dimensions.y:.4f} m")
for mname in ("Goggles_LensResin", "Goggles_LoupeLens"):
    mat = bpy.data.materials[mname]
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    check(bsdf.inputs["Alpha"].default_value < 0.7,
          f"{mname} alpha see-through {bsdf.inputs['Alpha'].default_value:.2f}")

# Ring colour + flat band (Adam 2026-12-20: still eggs, colour the ring)
ring = bpy.data.objects["Goggles_LoupeRing_1"]
check(ring.get("bf_recipe") == "carapace",
      f"loupe ring coloured carapace, recipe {ring.get('bf_recipe')}")
check(ring.dimensions.y < ring.dimensions.x * 0.09,
      f"loupe ring flat band depth {ring.dimensions.y:.4f} m vs width {ring.dimensions.x:.4f} m")
check(ring.data.materials[0].name.startswith("Goggles_LoupeRing"),
      f"loupe ring own material {ring.data.materials[0].name}")

print("ALL PASS" if not fails else f"FAILURES {fails}")
sys.exit(1 if fails else 0)
