#!/usr/bin/env python3
"""Headless tests for Weird Critter addon spec half (plain python) plus
embedded-library freshness. Blender GUI install is NOT covered here.
Run: python3 test_weird_critter.py   (exit 0 = all pass)"""
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location(
    "make_weird_critter", HERE / "make_weird_critter.py")
addon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(addon)

FAILS = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


def bbox(parts):
    lo = [min(p["loc"][i] - p["scale"][i] for p in parts) for i in range(3)]
    hi = [max(p["loc"][i] + p["scale"][i] for p in parts) for i in range(3)]
    return [hi[i] - lo[i] for i in range(3)]


# embedded vector library is the canonical one, version-stamped
canonical = (ROOT / "libraries" / "vectors"
             / "bioforge_vectors.py").read_text()
embedded = (HERE / "make_weird_critter.py").read_text()
check("embedded vectors verbatim canonical",
      canonical.rstrip() in embedded)
check("vectors version stamped", addon.BF_VECTORS_VERSION == "1.3.0")

for kind in ("spheres", "pogo", "quadruped"):
    parts = addon.critter_spec({"kind": kind})
    check(kind + " parts tagged",
          all(p["bf_component"] and p["bf_feel"] and p["bf_recipe"]
              and p["bf_anim"] in addon.ANIM_ROLES for p in parts))
    check(kind + " colored first build", all(p["color"] for p in parts))
    sidecar = addon.sidecar_for({"kind": kind})
    check(kind + " sidecar validates",
          addon.validate_sidecar(sidecar) == [])
    check(kind + " size_m in sidecar", sidecar["body"]["size_m"] > 0)

# spheres: two spheres, unconnected (gap > 0), top is a lag part
parts = addon.critter_spec({"kind": "spheres"})
spheres = [p for p in parts if p["bf_component"] == "sphere"]
check("spheres exactly two", len(spheres) == 2)
low, high = sorted(spheres, key=lambda p: p["loc"][2])
gap = (high["loc"][2] - high["scale"][2]) - (low["loc"][2] + low["scale"][2])
check("spheres unconnected, gap > 0", gap > 0.01)
check("top sphere lag_part", high["bf_anim"] == "lag_part")
check("spheres step_height n/a",
      addon.sidecar_for({"kind": "spheres"})
      ["animation"]["base"]["step_height"] is None)

# slider extremes produce visible (measurable) change
for kind, slider, lo, hi in (
        ("spheres", "sphere_gap", 0.0, 1.0),
        ("spheres", "size_m", 0.2, 2.0),
        ("pogo", "spring_height", 0.15, 1.2),
        ("pogo", "spring_coils", 2, 12),
        ("quadruped", "leg_length", 0.15, 1.2),
        ("quadruped", "body_length", 0.6, 2.5),
        ("quadruped", "tail_length", 0.0, 1.5)):
    a = addon.critter_spec({"kind": kind, slider: lo})
    b = addon.critter_spec({"kind": kind, slider: hi})
    check("%s %s extremes differ" % (kind, slider),
          bbox(a) != bbox(b) or len(a) != len(b))

# eye count extremes; asymmetry moves the top sphere off-axis
check("eye_count 0 vs 6",
      len(addon.critter_spec({"eye_count": 0}))
      < len(addon.critter_spec({"eye_count": 6})))
sym = addon.critter_spec({"asymmetry": 0.0})
asym = addon.critter_spec({"asymmetry": 1.0})
check("asymmetry visible",
      [p["loc"] for p in sym] != [p["loc"] for p in asym])

# animation preview: squash preserves volume, bobble lifts, lag sways
poses = [addon.pose_at({"kind": "spheres"}, t=i / 20.0) for i in range(21)]
check("pose bobble lifts", max(p["z_lift"] for p in poses) > 0.01)
check("pose squash volume preserved",
      all(abs(p["z_scale"] * p["xy_scale"] ** 2 - 1.0) < 0.02
          for p in poses))
check("pose lag sways", max(abs(p["lag_sway"]) for p in poses) > 0.005)
still = addon.pose_at({"state": "idle", "squash": 0, "stretch": 0,
                       "wobble": 0, "bobble": 0, "lag": 0, "lean": 0},
                      t=0.3)
check("zero vector = still pose",
      abs(still["z_scale"] - 1) < 0.05 and still["z_lift"] == 0)

# roles beyond the coarse five appear across proof critters
roles = set()
for kind in ("spheres", "pogo", "quadruped"):
    roles |= {p["bf_anim"] for p in addon.critter_spec({"kind": kind})}
for role in ("lag_part", "spring", "tail", "eye", "limb", "head", "body"):
    check("role present " + role, role in roles)

# v0.2: twitch/startle/regard + sensory checkboxes/sliders
for kind in ("spheres", "pogo", "quadruped"):
    sc = addon.sidecar_for({"kind": kind})
    check(kind + " schema /2 sensory",
          sc["schema"] == "bioforge-critter-sidecar/2"
          and set(sc["sensory"]["senses_on"]) == set(addon.SENSES)
          and "regard" in sc["sensory"]["base"]
          and "twitch" in sc["animation"]["base"]
          and "startle" in sc["animation"]["base"])
sc = addon.sidecar_for({"sense_vision": False, "regard": 0.9})
check("vision checkbox off in sidecar",
      sc["sensory"]["senses_on"]["vision"] is False
      and sc["sensory"]["base"]["regard"] == 0.9)
base, on = addon.sensory_for({"vision_cone_deg": 90.0})
check("sensory slider extreme", base["vision_cone_deg"] == 90.0)
check("quadruped prey-side facing flavor",
      addon.sensory_for({"kind": "quadruped"})[0]["vision_facing_deg"] == 90.0)
tw = [addon.pose_at({"twitch": 1.0}, t=i / 40.0)["twitch_offset"] for i in range(41)]
check("twitch micro-motion moves", max(tw) - min(tw) > 0.001)
fr = addon.pose_at({"state": "hurt", "startle": 1.0}, t=0.02)
check("startle freeze early hurt", fr["freeze"] > 0.5)
fr2 = addon.pose_at({"state": "hurt", "startle": 1.0}, t=0.9)
check("startle releases", fr2["freeze"] == 0.0)


# v0.3 slider review + mortal layer
check("smoothness label in addon source",
      'name="Smoothness"' in embedded and 'name="Ease"' not in embedded)
check("advanced panel folded default",
      "DEFAULT_CLOSED" in embedded and "WEIRDCITTER_PT_advanced" in embedded)
check("behavior panel", "WEIRDCITTER_PT_behavior" in embedded)
sc = addon.sidecar_for({"kind": "quadruped", "eye_type": "compound"})
check("compound blink n/a sidecar",
      sc["animation"]["base"]["blink"] is None
      and addon.validate_sidecar(sc) == [])
sc = addon.sidecar_for({"kind": "spheres", "mobility": 0.1,
                        "curiosity": 0.9, "display": 0.8})
check("behavior/display in sidecar",
      sc["behavior"]["base"]["mobility"] == 0.1
      and sc["behavior"]["base"]["curiosity"] == 0.9
      and sc["animation"]["base"]["display"] == 0.8
      and "weirdness_distance" in sc)
mp = addon.apply_mortal_to_params({"kind": "spheres"}, "greeter",
                                  weird=0.5, friendly=1.0, lively=0.5)
check("mortal greeter friendly params",
      mp["regard"] > 0.9 and mp["curiosity"] > 0.9
      and mp["mortal_preset"] == "greeter")
mp0 = addon.apply_mortal_to_params({}, "ambusher", weird=0.0)
mp1 = addon.apply_mortal_to_params({}, "ambusher", weird=1.0)
check("mortal weird dial moves params", mp0["regard"] != mp1["regard"])
mx_sc, mx_flags = addon.apply_mortal_preset(
    addon.sidecar_for({}), "show_off", weird=1.0, friendly=1.0,
    lively=1.0)
check("addon max dials never spitball",
      mx_sc["suggested_weirdness_tier"] != "spitball"
      and "weird dial capped below spitball (hand-made only)"
      in mx_flags)
ap = addon.apply_archetype_to_params({}, "Sentinel")
check("archetype sentinel params", ap["regard"] == 0.95
      and ap["voice_carry"] == 0.9)
check("display flare pose",
      addon.pose_at({"display": 1.0}, t=0.25)["display_flare"] > 1.0)

# v0.4 Growth slider/triggers/direction/tags
check("growth slider + checkboxes in addon source",
      'name="Growth (grow/shrink/creep)"' in embedded
      and "growth_direction" in embedded
      and "bf_growth_triggers" in embedded)
gsc = addon.sidecar_for({"kind": "spheres", "growth": 0.9,
                         "growth_dark": True,
                         "growth_direction": "creep-spread"})
check("growth spec in sidecar",
      gsc["behavior"]["base"]["growth"] == 0.9
      and gsc["behavior"]["growth_spec"]["triggers"] == ["dark"]
      and gsc["behavior"]["growth_spec"]["direction"] == "creep-spread"
      and addon.validate_sidecar(gsc) == [])
for kind, trig in (("spheres", "sun"), ("pogo", "touch"),
                   ("quadruped", "food")):
    ksc = addon.sidecar_for({"kind": kind})
    check("growth flavor " + kind,
          ksc["behavior"]["growth_spec"]["triggers"] == [trig]
          and addon.validate_sidecar(ksc) == [])
check("growth extremes differ",
      addon.sidecar_for({"growth": 0.0})["behavior"]["base"]["growth"]
      != addon.sidecar_for({"growth": 1.0})["behavior"]["base"]["growth"])

check("per-part growth advanced only",
      "part_growth_on" in embedded
      and embedded.rindex('layout.prop(props, "part_growth_on")')
      > embedded.index("class WEIRDCITTER_PT_advanced"))
psc = addon.sidecar_for({"kind": "spheres", "part_growth_on": True,
                         "part_growth_role": "throat",
                         "part_growth": 0.95})
check("per-part growth in sidecar",
      psc["behavior"]["growth_spec"]["parts"]["throat"]["growth"] == 0.95
      and addon.validate_sidecar(psc) == [])
qsc = addon.sidecar_for({"kind": "quadruped"})
check("quadruped tail growth flavor",
      qsc["behavior"]["growth_spec"]["parts"]["tail"]["growth"] == 0.5)

print("ALL PASS" if not FAILS else "FAILURES: %s" % FAILS)
raise SystemExit(1 if FAILS else 0)
