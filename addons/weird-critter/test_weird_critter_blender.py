#!/usr/bin/env python3
"""Headless Blender test: blender -b --factory-startup --python test_weird_critter_blender.py
GUI install on Adam's laptop is NOT covered. Exit via printed verdict."""
import importlib.util, pathlib, sys
import bpy
path = pathlib.Path(__file__).resolve().parent / "make_weird_critter.py"
spec = importlib.util.spec_from_file_location("make_weird_critter", path)
addon = importlib.util.module_from_spec(spec); spec.loader.exec_module(addon)
addon.register()
fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)
props = bpy.context.scene.weird_critter
for kind in ("spheres", "pogo", "quadruped"):
    props.kind = kind
    bpy.ops.weird_critter.build()
    coll = bpy.data.collections["Weird Critter"]
    critters = [o for o in coll.objects if o.get("bf_anim") != "reference"]
    check(kind + " built objects", len(critters) >= 4)
    check(kind + " all tagged", all(o.get("bf_component") and o.get("bf_feel") and o.get("bf_recipe") and o.get("bf_anim") for o in critters))
    check(kind + " colored", all(o.data.materials for o in critters))
    ref = [o for o in coll.objects if o.get("bf_anim") == "reference"]
    check(kind + " silhouette absent by default (never exports)", len(ref) == 0)
# live slider update: size change rebuilds bigger
props.kind = "spheres"; props.size_m = 0.6
bpy.ops.weird_critter.build()
small = max(o.dimensions.z for o in bpy.data.collections["Weird Critter"].objects if o.name.startswith("Sphere"))
props.size_m = 1.8
big = max(o.dimensions.z for o in bpy.data.collections["Weird Critter"].objects if o.name.startswith("Sphere"))
check("size slider live rebuild", big > small * 2)
# phase scrub moves pose
props.size_m = 0.6; props.phase_t = 0.0
z0 = bpy.data.objects["Sphere Low"].location.z
props.phase_t = 0.25
z1 = bpy.data.objects["Sphere Low"].location.z
check("phase scrub poses", abs(z1 - z0) > 0.001)
# silhouette toggle reversible
props.show_silhouette = False
check("silhouette off", not [o for o in bpy.data.collections["Weird Critter"].objects if o.get("bf_anim") == "reference"])
props.show_silhouette = True
_ref = [o for o in bpy.data.collections["Weird Critter"].objects if o.get("bf_anim") == "reference"]
check("silhouette back on", bool(_ref))
check("silhouette render-hidden + bf_export False",
      all(o.hide_render and o.get("bf_export") is False for o in _ref))
props.show_silhouette = False
# sidecar export
bpy.ops.weird_critter.export_sidecar()
out = pathlib.Path.home() / "BioForge Critters" / "proof_spheres.json"
check("sidecar exported", out.is_file())
if out.is_file():
    sc = addon.sidecar_from_json(out.read_text())
    check("exported sidecar validates + n/a step", sc["animation"]["base"]["step_height"] is None)
# sensory panel props: checkboxes reversible, sliders present
for name in ("sense_vision", "sense_hearing", "sense_ground", "sense_smell",
             "sense_light", "regard", "reaction_s", "attention_s",
             "vision_cone_deg", "ground_disc_m", "twitch", "startle"):
    check("prop " + name, hasattr(props, name))
props.sense_vision = False
check("vision checkbox off", props.sense_vision is False)
props.sense_vision = True
props.regard = 0.9; props.twitch = 0.8
bpy.ops.weird_critter.export_sidecar()
sc = addon.sidecar_from_json(out.read_text())
check("exported sensory/regard/twitch",
      abs(sc["sensory"]["base"]["regard"] - 0.9) < 1e-6
      and abs(sc["animation"]["base"]["twitch"] - 0.8) < 1e-6
      and sc["schema"] == "bioforge-critter-sidecar/2")

# v0.3: mortal/behavior/advanced props + operators
for name in ("mobility", "voice_rate", "voice_carry", "social",
             "curiosity", "display", "eye_type", "mortal_preset",
             "dial_weird", "dial_friendly", "dial_lively", "archetype"):
    check("prop " + name, hasattr(props, name))
check("ease label Smoothness",
      props.bl_rna.properties["ease"].name == "Smoothness")
props.mortal_preset = "greeter"; props.dial_friendly = 1.0
bpy.ops.weird_critter.apply_mortal()
check("mortal operator regard up", props.regard > 0.9)
props.archetype = "Sentinel"
bpy.ops.weird_critter.apply_archetype()
check("archetype operator regard", abs(props.regard - 0.95) < 1e-6)
props.eye_type = "compound"
bpy.ops.weird_critter.export_sidecar()
sc = addon.sidecar_from_json(out.read_text())
check("compound blink n/a exported",
      sc["animation"]["base"]["blink"] is None
      and sc["behavior"]["base"]["mobility"] is not None
      and "weirdness_distance" in sc)
props.eye_type = "simple"
addon.unregister()
print("BLENDER ALL PASS" if not fails else "BLENDER FAILURES %s" % fails)
sys.exit(1 if fails else 0)
