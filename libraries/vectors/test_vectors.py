#!/usr/bin/env python3
"""Headless tests for bioforge_vectors. Plain python, no bpy.
Run: python3 test_vectors.py   (exit 0 = all pass)"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bioforge_vectors as bv

FAILS = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


# n/a is distinct from 0 and from at-base
check("n/a distinct from 0", bv.is_na(None) and not bv.is_na(0.0))
check("n/a string accepted", bv.is_na("n/a"))

# bobble and wobble are separate fields; gait tempo is a multiplier
check("bobble/wobble separate",
      "bobble" in bv.ANIM_FIELDS and "wobble" in bv.ANIM_FIELDS)
check("gait tempo multiplier range", bv.ANIM_RANGES["gait_tempo"] == (0.2, 2.5))

# class clamping flags, never silent; soft step_height drops to n/a
clamped, flags = bv.clamp_anim(
    {"squash": 0.85, "step_height": 0.4, "blink": 0.05}, "template")
check("template squash clamped to band", clamped["squash"] == 0.5)
check("clamp flagged", any("squash" in f for f in flags))
clamped, flags = bv.clamp_anim({"step_height": 0.4}, "soft")
check("soft step_height n/a", clamped["step_height"] is None)
check("drop flagged", any("step_height" in f for f in flags))
clamped, flags = bv.clamp_anim({"step_height": None}, "part_built")
check("n/a survives clamp unflagged",
      clamped["step_height"] is None and not flags)

# cross-copy breeding safety
crossed, flags = bv.cross_copy({"squash": 0.9, "wobble": 0.9}, "template")
check("cross-copy clamps + flags",
      crossed["squash"] == 0.5 and crossed["wobble"] == 0.4 and flags)

# deltas-from-base: changing base propagates through overrides
overrides = {"states": {"hop": {"squash": 0.2}},
             "phases": {"hop": {"landing": {"wobble": 0.3}}}}
base = dict(bv.DEFAULT_ANIM, squash=0.3, wobble=0.2)
resolved, _ = bv.resolve_anim(base, overrides, "hop", 0.8)
check("state delta adds to base", abs(resolved["squash"] - 0.5) < 1e-9)
base2 = dict(base, squash=0.6)
resolved2, _ = bv.resolve_anim(base2, overrides, "hop", 0.8)
check("base change propagates", abs(resolved2["squash"] - 0.8) < 1e-9)

# phase blend: no snap across the cycle (max step between samples small)
prev, max_step = None, 0.0
for i in range(201):
    r, _ = bv.resolve_anim(base, overrides, "hop", i / 200.0)
    if prev is not None:
        max_step = max(max_step, abs(r["wobble"] - prev))
    prev = r["wobble"]
check("phase override blends, never snaps", max_step < 0.05)

# phase fractions sum to 1 by default; bad fractions caught
for state, fr in bv.DEFAULT_PHASE_FRACTIONS.items():
    check("fractions sum 1: " + state, abs(sum(fr.values()) - 1.0) < 1e-9)

# state n/a distinct from at-base
resolved, flags = bv.resolve_anim(base, {"states": {"hop": None}}, "hop", 0.5)
check("state n/a resolves None + flag", resolved is None and flags)
resolved, _ = bv.resolve_anim(base, {}, "hop", 0.5)
check("state at-base resolves values", resolved is not None)

# sidecar: size required, roundtrip, validation
try:
    bv.make_sidecar("x", "soft", {}, {}, {})
    check("size_m required", False)
except ValueError:
    check("size_m required", True)
sidecar = bv.make_sidecar(
    "spheres", "part_built",
    {"size_m": 0.6, "asymmetry": 0.3, "seed": 7},
    {"soft": 0.8, "glow": 0.4},
    {"squash": 0.85, "bobble": 0.9, "step_height": None},
    overrides=overrides,
    parts=[{"bf_component": "sphere", "bf_anim": "body", "lag": 0.0},
           {"bf_component": "sphere", "bf_anim": "lag_part", "lag": 0.8}],
    gait="bobble-drift")
check("sidecar validates", bv.validate_sidecar(sidecar) == [])
back = bv.sidecar_from_json(bv.sidecar_to_json(sidecar))
check("sidecar JSON roundtrip", back["critter_id"] == "spheres"
      and back["animation"]["base"]["step_height"] is None)
bad = dict(sidecar, body={"size_m": 99})
check("oversize caught", bool(bv.validate_sidecar(bad)))
bad = bv.make_sidecar("y", "soft", {"size_m": 1.0}, {}, {},
                      overrides={"phase_fractions":
                                 {"hop": {"anticipation": 0.5}}})
check("bad phase fractions caught", bool(bv.validate_sidecar(bad)))

# feel/role vocabularies complete
check("13 feels", len(bv.FEELS) == 13)
for role in ("lag_part", "wing", "eyestalk", "hose", "garden"):
    check("role " + role, role in bv.ANIM_ROLES)

# v1.1: twitch/startle animation, regard + sensory vector
check("twitch/startle fields", "twitch" in bv.ANIM_FIELDS and "startle" in bv.ANIM_FIELDS)
check("regard sensory", "regard" in bv.SENSORY_FIELDS)
check("sense checkboxes", bv.SENSES == ("vision", "hearing", "ground", "smell", "light"))
for f in ("vision_cone_deg", "vision_facing_deg", "hearing_wall_muffle",
          "ground_disc_m", "ground_thickness_m", "ground_ring",
          "smell_drift_m", "smell_wind", "light_sensitivity",
          "light_preference", "reaction_s", "attention_s"):
    check("sensory field " + f, f in bv.SENSORY_FIELDS)
clamped, flags = bv.clamp_sensory({"regard": 1.4, "vision_cone_deg": 400})
check("sensory clamp + flag", clamped["regard"] == 1.0 and clamped["vision_cone_deg"] == 360.0 and flags)
resolved, _ = bv.resolve_sensory(dict(bv.DEFAULT_SENSORY), senses_on={"vision": False})
check("disabled vision resolves n/a, regard live",
      resolved["vision_m"] is None and resolved["regard"] == bv.DEFAULT_SENSORY["regard"])
resolved, _ = bv.resolve_sensory(dict(bv.DEFAULT_SENSORY),
    {"states": {"sleep": {"regard": -0.3, "attention_s": 20}}}, state="sleep")
check("sensory state deltas", abs(resolved["regard"] - 0.1) < 1e-9 and resolved["attention_s"] == 24.0)
resolved, flags = bv.resolve_sensory(dict(bv.DEFAULT_SENSORY),
    {"states": {"hop": None}}, state="hop")
check("sensory state n/a", resolved is None and flags)
# schema /1 backward compat: reads, upgrades, validates as /2
v1 = {"schema": "bioforge-critter-sidecar/1", "vectors_version": "1.0.0",
      "critter_id": "old", "body_class": "soft", "gait": "hop",
      "body": {"size_m": 0.5}, "feel": {"soft": 0.8},
      "animation": {"base": dict(bv.DEFAULT_ANIM), "overrides": {}},
      "parts": [], "flags": []}
import json as _json
up = bv.sidecar_from_json(_json.dumps(v1))
check("v1 upgrades to /2 sensory defaults",
      up["schema"] == bv.SCHEMA and up["sensory"]["base"]["regard"] == 0.4
      and up["animation"]["base"]["twitch"] == bv.DEFAULT_ANIM["twitch"]
      and bv.validate_sidecar(up) == [])
# batch2 sensory plug-in (critter-guy draft record shape)
record = {"vision_cone_deg": 90, "vision_m": 20, "hearing_m": 8,
          "ground_disc_m": 5, "smell": 0.4, "regard": 0.9,
          "reaction_s": 0.12, "twitch": 0.3, "startle": 0.15,
          "tier": "showpiece", "verdict": "leave alone"}
plugged, flags = bv.apply_batch2_sensory(
    bv.make_sidecar("dartfisher", "part_built", {"size_m": 0.9}, {}, {}), record)
check("batch2 plug validates", bv.validate_sidecar(plugged) == [] and not flags)
check("batch2 plug values",
      plugged["animation"]["base"]["twitch"] == 0.3
      and plugged["sensory"]["base"]["regard"] == 0.9
      and plugged["sensory"]["base"]["vision_cone_deg"] == 90.0
      and plugged["weirdness_tier"] == "showpiece")
# shipped batch2 sample: all 30 plugged sidecars validate
import pathlib as _pl
sample = _pl.Path(__file__).resolve().parents[2] / "samples" / "critters" / "batch2_sensory_plugin.json"
if sample.is_file():
    rows = _json.loads(sample.read_text())
    check("batch2 sample 30 validate",
          len(rows) == 30 and all(bv.validate_sidecar(r) == [] for r in rows))
    check("batch2 sample tiers", {r["weirdness_tier"] for r in rows}
          <= set(bv.WEIRDNESS_TIERS))


# v1.2: Smoothness label, blink advanced/n-a, behavior, presets, mortal
check("ease label Smoothness", bv.FIELD_LABELS["ease"] == "Smoothness")
check("blink advanced folded", "blink" in bv.ADVANCED_ANIM_FIELDS)
check("compound blink default n/a", bv.blink_default("compound") is None)
check("simple blink default numeric", bv.blink_default("simple") == 0.5)
check("display field", "display" in bv.ANIM_FIELDS)
sc = bv.make_sidecar("moth", "part_built", {"size_m": 0.4}, {}, {},
                     eye_type="compound")
check("compound sidecar blink n/a",
      sc["animation"]["base"]["blink"] is None
      and bv.validate_sidecar(sc) == [])
sc_old = bv.make_sidecar("moth", "part_built", {"size_m": 0.4}, {}, {},
                         eye_type="compound")
sc_old["animation"]["base"]["blink"] = 0.15  # older numeric stays valid
check("numeric blink compat", bv.validate_sidecar(sc_old) == [])
check("behavior fields", bv.BEHAVIOR_FIELDS ==
      ("mobility", "voice_rate", "voice_carry", "social", "curiosity",
       "growth"))
check("behavior in sidecar defaults",
      sc["behavior"]["base"]["mobility"] == 0.5)
clamped, flags = bv.clamp_behavior({"mobility": 1.4, "social": None})
check("behavior clamp + n/a", clamped["mobility"] == 1.0
      and clamped["social"] is None and flags)
resolved, _ = bv.resolve_behavior(dict(bv.DEFAULT_BEHAVIOR),
    {"states": {"sleep": {"mobility": -0.4}}}, state="sleep")
check("behavior state delta", abs(resolved["mobility"] - 0.1) < 1e-9)
# archetype presets whole-vector
for name in ("Ambusher", "Grazer", "Darting Prey", "Sentinel"):
    preset_sc, _f = bv.apply_preset(
        bv.make_sidecar("x", "part_built", {"size_m": 1.0}, {}, {}), name)
    check("preset " + name, bv.validate_sidecar(preset_sc) == []
          and preset_sc["archetype_preset"] == name
          and set(preset_sc["behavior"]["base"]) == set(bv.BEHAVIOR_FIELDS))
amb, _ = bv.apply_preset(bv.make_sidecar("x", "part_built",
                         {"size_m": 1.0}, {}, {}), "Ambusher")
check("ambusher regard/mobility", amb["sensory"]["base"]["regard"] == 0.9
      and amb["behavior"]["base"]["mobility"] == 0.25)
# weirdness distance: Earth point near 0, extreme far, tiers suggest
earth = bv.make_sidecar("earth", "part_built", {"size_m": 1.0}, {},
                        dict(bv.EARTH_ANIM), sensory=dict(bv.EARTH_SENSORY),
                        behavior=dict(bv.EARTH_BEHAVIOR))
check("earth distance ~0 anchor", earth["weirdness_distance"] < 0.02
      and earth["suggested_weirdness_tier"] == "anchor")
check("tier thresholds", bv.suggest_weirdness_tier(0.05) == "anchor"
      and bv.suggest_weirdness_tier(0.15) == "ordinary"
      and bv.suggest_weirdness_tier(0.25) == "showpiece"
      and bv.suggest_weirdness_tier(0.4) == "spitball")
# mortal layer: 8 cards, full vectors, dials move the right things
check("8 mortal cards", len(bv.MORTAL_PRESETS) == 8)
for key, card in bv.MORTAL_PRESETS.items():
    msc, _f = bv.apply_mortal_preset(
        bv.make_sidecar("x", "part_built", {"size_m": 1.0}, {}, {}), key)
    check("mortal card " + key, bv.validate_sidecar(msc) == []
          and set(msc["animation"]["base"]) == set(bv.ANIM_FIELDS)
          and set(msc["sensory"]["base"]) == set(bv.SENSORY_FIELDS)
          and set(msc["behavior"]["base"]) == set(bv.BEHAVIOR_FIELDS)
          and msc["mortal"]["preset"] == key)
base_sc = bv.make_sidecar("x", "part_built", {"size_m": 1.0}, {}, {})
w0, _ = bv.apply_mortal_preset(base_sc, "greeter", weird=0.0)
w1, _ = bv.apply_mortal_preset(base_sc, "greeter", weird=1.0)
check("weird dial distance rises",
      w0["weirdness_distance"] < w1["weirdness_distance"])
check("weird dial never spitball",
      w1["suggested_weirdness_tier"] != "spitball")
# Final cap after friendly/lively (bench 6c278e0): no card at max
# dials may suggest spitball; show_off max is the bench case.
for key in bv.MORTAL_PRESETS:
    mx, mx_flags = bv.apply_mortal_preset(
        base_sc, key, weird=1.0, friendly=1.0, lively=1.0)
    check("max dials never spitball " + key,
          mx["suggested_weirdness_tier"] != "spitball"
          and bv.validate_sidecar(mx) == [])
mx, mx_flags = bv.apply_mortal_preset(
    base_sc, "show_off", weird=1.0, friendly=1.0, lively=1.0)
check("show_off max dials capped flag",
      "weird dial capped below spitball (hand-made only)" in mx_flags)
f0, _ = bv.apply_mortal_preset(base_sc, "grazer", friendly=0.0)
f1, _ = bv.apply_mortal_preset(base_sc, "grazer", friendly=1.0)
check("friendly dial regard/curiosity up, startle down",
      f1["sensory"]["base"]["regard"] > f0["sensory"]["base"]["regard"]
      and f1["behavior"]["base"]["curiosity"]
          > f0["behavior"]["base"]["curiosity"]
      and f1["animation"]["base"]["startle"]
          < f0["animation"]["base"]["startle"])
l0, _ = bv.apply_mortal_preset(base_sc, "grazer", lively=0.0)
l1, _ = bv.apply_mortal_preset(base_sc, "grazer", lively=1.0)
check("lively dial tempo/twitch up, reaction quicker",
      l1["animation"]["base"]["gait_tempo"]
          > l0["animation"]["base"]["gait_tempo"]
      and l1["animation"]["base"]["twitch"]
          > l0["animation"]["base"]["twitch"]
      and l1["sensory"]["base"]["reaction_s"]
          < l0["sensory"]["base"]["reaction_s"])
# older /2 sidecar (no behavior/display) upgrades additive
old = bv.make_sidecar("old2", "soft", {"size_m": 0.5}, {}, {})
del old["behavior"]; del old["animation"]["base"]["display"]
up2 = bv.sidecar_from_json(_json.dumps(old))
check("older /2 additive upgrade",
      up2["behavior"]["base"]["mobility"] == 0.5
      and up2["animation"]["base"]["display"] == bv.DEFAULT_ANIM["display"]
      and bv.validate_sidecar(up2) == [])

# v1.3 Growth behavior field (Adam yes: fungus creeps, grow/shrink)
check("growth vocab", bv.GROWTH_TRIGGERS ==
      ("sun", "water", "food", "fear", "dark", "touch")
      and bv.GROWTH_DIRECTIONS == ("grow", "shrink", "creep-spread"))
gsc = bv.make_sidecar("fungus", "soft", {"size_m": 0.4}, {}, {},
                      behavior={"mobility": 0.05, "growth": 0.9},
                      growth_spec={"triggers": ["dark", "bogus"],
                                   "direction": "creep-spread",
                                   "max_scale": 9.0, "rate_per_min": 1.0})
check("growth spec guardrail clamps",
      gsc["behavior"]["growth_spec"]["triggers"] == ["dark"]
      and gsc["behavior"]["growth_spec"]["max_scale"] == 2.0
      and gsc["behavior"]["growth_spec"]["rate_per_min"] == 0.05
      and any("bogus" in f for f in gsc["flags"])
      and bv.validate_sidecar(gsc) == [])
scale, _ = bv.resolve_growth(gsc["behavior"]["base"],
                             gsc["behavior"]["growth_spec"], ["dark"],
                             minutes=10)
check("growth trigger creeps slow", abs(scale - 1.45) < 1e-9)
scale, _ = bv.resolve_growth(gsc["behavior"]["base"],
                             gsc["behavior"]["growth_spec"], [],
                             minutes=10, current_scale=1.45)
check("growth reversible return", scale < 1.45)
scale, flags = bv.resolve_growth({"growth": 1.0},
                                 {"triggers": ["fear"],
                                  "direction": "shrink",
                                  "min_scale": 0.7}, ["fear"],
                                 minutes=100)
check("growth shrink capped", scale == 0.7 and flags)
scale, _ = bv.resolve_growth({"growth": 0.0},
                             {"triggers": ["sun"]}, ["sun"], minutes=100)
check("growth 0 static", scale == 1.0)
bad = bv.make_sidecar("bad", "soft", {"size_m": 0.4}, {}, {})
bad["behavior"]["growth_spec"] = {"triggers": ["moon"],
                                  "direction": "explode",
                                  "min_scale": 0.1, "max_scale": 3.0,
                                  "rate_per_min": 1.0}
check("growth validate catches bad spec",
      len(bv.validate_sidecar(bad)) >= 4)
# mortal: growth folds into Weird/Lively, no new dial
check("mortal dials unchanged", bv.MORTAL_DIALS ==
      ("weird", "friendly", "lively"))
gl0, _ = bv.apply_mortal_preset(base_sc, "grazer", lively=0.0)
gl1, _ = bv.apply_mortal_preset(base_sc, "grazer", lively=1.0)
check("lively folds growth up",
      gl1["behavior"]["base"]["growth"]
      > gl0["behavior"]["base"]["growth"])
gw0, _ = bv.apply_mortal_preset(base_sc, "grazer", weird=0.0)
gw1, _ = bv.apply_mortal_preset(base_sc, "grazer", weird=1.0)
check("weird folds growth", gw0["behavior"]["base"]["growth"]
      != gw1["behavior"]["base"]["growth"])
# older /2 without growth upgrades additive
oldg = bv.make_sidecar("oldg", "soft", {"size_m": 0.5}, {}, {})
del oldg["behavior"]["base"]["growth"]
del oldg["behavior"]["growth_spec"]
upg = bv.sidecar_from_json(_json.dumps(oldg))
check("older /2 growth additive upgrade",
      upg["behavior"]["base"]["growth"] == bv.DEFAULT_BEHAVIOR["growth"]
      and upg["behavior"]["growth_spec"]["direction"] == "grow"
      and bv.validate_sidecar(upg) == [])

# per-part growth override (frog throat etc.), breedable per part
check("growth part roles", set(bv.GROWTH_PART_ROLES) >=
      {"throat", "crest", "antler_garden", "tail", "eyestalks",
       "belly", "claws", "pipes", "shell"})
frog = bv.make_sidecar("frog", "soft", {"size_m": 0.3}, {}, {},
                       behavior={"growth": 0.1},
                       growth_spec={"triggers": ["food"],
                                    "parts": {"throat":
                                              {"growth": 0.95,
                                               "triggers": ["touch"]},
                                              "bogus": {"growth": 1.0}}})
check("growth part override kept, bogus dropped",
      frog["behavior"]["growth_spec"]["parts"]["throat"]["growth"] == 0.95
      and "bogus" not in frog["behavior"]["growth_spec"]["parts"]
      and bv.validate_sidecar(frog) == [])
throat_scale, _ = bv.resolve_growth(
    frog["behavior"]["base"], frog["behavior"]["growth_spec"],
    ["touch"], minutes=10, part="throat")
body_scale, _ = bv.resolve_growth(
    frog["behavior"]["base"], frog["behavior"]["growth_spec"],
    ["touch"], minutes=10)
check("part grows, whole body inherits default",
      throat_scale > 1.15 and body_scale == 1.0)
crossed_spec, cross_flags = bv.cross_copy_growth_spec(
    frog["behavior"]["growth_spec"], target_roles=["tail"])
check("per-part breeding drop+flag",
      crossed_spec["parts"] == {} and cross_flags)
kept_spec, _ = bv.cross_copy_growth_spec(
    frog["behavior"]["growth_spec"], target_roles=["throat"])
check("per-part breeding kept when part exists",
      kept_spec["parts"]["throat"]["growth"] == 0.95)

print("ALL PASS" if not FAILS else "FAILURES: %s" % FAILS)
raise SystemExit(1 if FAILS else 0)
