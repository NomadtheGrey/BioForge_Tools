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

print("ALL PASS" if not FAILS else "FAILURES: %s" % FAILS)
raise SystemExit(1 if FAILS else 0)
