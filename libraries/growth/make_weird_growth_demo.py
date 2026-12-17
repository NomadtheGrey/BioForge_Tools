"""Weird Growth demo addon + proof render.

Two iris-ring faces side by side:
  LEFT  space colonization veins filling the annulus (surface veins)
  RIGHT root-walk tendrils wandering the same annulus (free roots)
Same sliders, same material baking. Run in Blender Scripting, or install
as addon (N-panel "Weird Growth"). Headless proof:
  blender -b --python make_weird_growth_demo.py -- --render out.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bioforge_growth as bg  # noqa: E402

bl_info = {"name": "BioForge Weird Growth (demo)", "author": "BioForge",
           "version": (1, 0, 0), "blender": (4, 2, 0), "category": "Object"}

R_IN, R_OUT = 0.55, 1.35


def annulus_mesh(name, cx):
    """Polar grid ring face, slight dome. Returns (obj, domain points)."""
    import bpy
    rings, segs = 42, 140
    verts, faces, pts = [], [], []
    for i in range(rings + 1):
        r = R_IN + (R_OUT - R_IN) * i / rings
        for j in range(segs):
            a = 2 * math.pi * j / segs
            x, y = r * math.cos(a), r * math.sin(a)
            z = 0.16 * math.sin(math.pi * i / rings)   # gentle dome
            verts.append((cx + x, y, z))
            pts.append((x, y))
    for i in range(rings):
        for j in range(segs):
            a = i * segs + j
            b = i * segs + (j + 1) % segs
            faces.append((a, b, b + segs, a + segs))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj, pts


def roots_at_base(n):
    return [(math.cos(-math.pi / 2 + (i - (n - 1) / 2) * 0.22) * 1.28,
             math.sin(-math.pi / 2 + (i - (n - 1) / 2) * 0.22) * 1.28)
            for i in range(n)]


def build(params=None):
    import bpy
    p = {**bg.DEFAULTS, **(params or {})}
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    rng = random.Random(p["seed"])
    attractors = []
    while len(attractors) < p["attractor_density"]:
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(R_IN ** 2, R_OUT ** 2))
        attractors.append((r * math.cos(a), r * math.sin(a)))
    roots = roots_at_base(p["roots"])

    nets = {}
    for label, cx, engine in (("Colonization", -1.65, "colonization"),
                              ("RootWalk", 1.65, "rootwalk")):
        obj, pts = annulus_mesh("Ring_" + label, cx)
        net = bg.grow({**p, "engine": engine}, attractors, roots)
        # keep tendrils roughly on the ring for the comparison
        attrs = bg.bake_attributes(net, pts)
        bg.apply_attributes(obj.data, attrs)
        obj.data.materials.append(bg.vein_material("Veins_" + label))
        nets[label] = net
        # label
        bpy.ops.object.text_add(location=(cx - 0.85, -1.72, 0))
        txt = bpy.context.object
        txt.data.body = "SPACE COLONIZATION" if engine == "colonization" else "ROOT-WALK"
        txt.data.size = 0.21
    return nets


def render(path):
    import bpy
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 760
    scene.render.filepath = path
    world = bpy.data.worlds.new("W") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.015, 0.02, 0.018, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    bpy.ops.object.camera_add(location=(0, -0.35, 8.6), rotation=(0, 0, 0))
    scene.camera = bpy.context.object
    bpy.ops.object.light_add(type="AREA", location=(0, 1.5, 5))
    bpy.context.object.data.energy = 450
    bpy.context.object.data.size = 5
    scene.frame_set(18)
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------- addon
def register():
    import bpy
    from bpy.props import PointerProperty
    props_cls = bg._props_class()
    bpy.utils.register_class(props_cls)
    bpy.types.Scene.weird_growth = PointerProperty(type=props_cls)

    class WEIRDGROWTH_OT_build(bpy.types.Operator):
        bl_idname = "weird_growth.build"
        bl_label = "Grow Comparison Rings"

        def execute(self, context):
            build(context.scene.weird_growth.as_params())
            return {"FINISHED"}

    class WEIRDGROWTH_PT_panel(bpy.types.Panel):
        bl_label = "Weird Growth"
        bl_space_type = "VIEW_3D"
        bl_region_type = "UI"
        bl_category = "Weird Growth"

        def draw(self, context):
            self.layout.operator("weird_growth.build")
            bg.draw_growth_panels(self.layout, context.scene.weird_growth)

    bpy.utils.register_class(WEIRDGROWTH_OT_build)
    bpy.utils.register_class(WEIRDGROWTH_PT_panel)


def unregister():
    import bpy
    for cls in list(bpy.types.Panel.__subclasses__()):
        if cls.__name__.startswith("WEIRDGROWTH"):
            bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    nets = build()
    for k, net in nets.items():
        print(f"{k}: nodes={len(net.nodes)} loops={len(net.loop_edges)} "
              f"max_strahler={net.max_strahler} max_depth={net.max_depth}")
    if "--render" in argv:
        render(argv[argv.index("--render") + 1])
