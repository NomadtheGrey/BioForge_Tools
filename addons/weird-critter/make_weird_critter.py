# BioForge Weird Critter -- Blender add-on / script
# Bolt-on sibling to the five Weird addons. One addon for every critter,
# not 194 bespoke ones: pick a proof body plan (two unconnected spheres,
# pogo, template quadruped), poke plain-word sliders for body, feel and
# animation preview, export a sidecar JSON carrying the three parallel
# vectors (body / feel / animation / sensory) for the Godot bench and the game.
#
# v0.2.0: Twitch/Startle/Regard + sensory panel (critter-guy recs).
# v0.1.0 skeleton (Adam commissioned 2026-12-18): proof critters only,
# no existing critter model is modified. Sliders update live after the
# first Build. Colored/materials on first build. Every generated object
# tags bf_component / bf_feel / bf_recipe / bf_anim (+ bf_pivot, bf_lag).
# Animation preview: pick a state, scrub Phase, watch squash/bobble/lag
# perform in the viewport (Material Preview shading; no timeline needed,
# the Phase slider IS the scrubber). Final performance is Godot-side;
# Blender decides what the critter is, Godot decides how it acts.
# Spheres guy: two spheres, NOT connected, on purpose. Do not connect.
bl_info = {
    "name": "BioForge Weird Critter",
    "author": "Marlowe for Adam Bailey",
    "version": (0, 2, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > Weird Critter",
    "description": "Proof critters with body/feel/animation sliders + sidecar vectors",
    "category": "Add Mesh",
}
import json
import math
import os

try:
    import bpy
except ImportError:  # plain-python tests import the spec half only
    bpy = None

COLL = "Weird Critter"
ADDON_VERSION = "0.2.0"

# === BIOFORGE VECTORS BEGIN (synced from bioforge_vectors.py; edit there) ===
# bioforge_vectors.py -- canonical shared BioForge critter vector library.
# Synced verbatim into the Weird Critter addon between BIOFORGE VECTORS
# markers, so the addon zip stays a single installable file with no
# dependency on this file at runtime. Edit HERE, then re-sync the copy
# and check BF_VECTORS_VERSION matches before delivery.
#
# Parallel vectors ride on every critter, independent so breeding
# can cross each without tangling the others:
#   body vector  -- size in meters, asymmetry, part proportions
#   feel vector  -- prominence 0..1 of each of the 13 canonical feels
#   animation vector -- animator tricks as numbers (squash, lag, wobble,
#     twitch = secondary micro-motion, startle = held freeze before bolt)
#   sensory vector -- regard (how much it watches you) + senses with
#     shapes: vision cone, hearing sphere, ground disc, smell drift,
#     light; checkboxes per sense, reaction delay, attention span.
#     Not omniscient: blind spots and mistakes are the design. Applies
#     flora+fauna; "plant" is stationary behavior, not a kingdom.
# v1.1.0 (2026-12-18, critter-guy recommendations, Adam commissioned):
# twitch/startle/regard + sensory vector + weirdness tier; sidecar
# schema /2, /1 sidecars still read and upgrade with defaults.
#
# Rules pinned 2026-12-18 (critter slider design + batch-1 traps):
#   * Overrides are DELTAS from base, per state and per phase portion.
#     Changing the base propagates; resolved values are never stored.
#   * n/a is a value, distinct from 0 and from at-base. A snail's hop
#     does not exist; 0 would breed as "dragging feet". JSON: null,
#     written "n/a" in docs, NA here.
#   * Bobble != Wobble. Bobble = whole-body up-down travel.
#     Wobble = shape jiggle after landing/stop.
#   * Gait tempo is a multiplier (x), never m/s. Species speed is
#     dealt data elsewhere; two sources of truth would drift.
#   * Phase timing fractions are stored per state and sum to 1, so a
#     scrubber knows where anticipation ends and landing begins.
#   * Phase/state overrides BLEND (smooth window), never snap.
#   * Copy/paste and breeding across body classes clamp to the target
#     class ranges, drop n/a fields, and FLAG every dropped/clamped
#     value instead of silently changing the critter.
#   * Size in meters is required in every sidecar.
#
# Pure Python, no bpy: Blender authoring, the Godot bench, and tests
# all read the same numbers. Numbers DRAFT until Adam's pin.
import json
import math

BF_VECTORS_VERSION = "1.1.0"
SCHEMA = "bioforge-critter-sidecar/2"
SUPPORTED_SCHEMAS = ("bioforge-critter-sidecar/1", SCHEMA)

# n/a sentinel. In JSON it is null; "n/a" strings are accepted on read.
NA = None


def is_na(value):
    return value is None or value == "n/a"


# --- vocabularies -------------------------------------------------------
FEELS = ("glorpy", "slippery", "sticky", "sinewy", "crunchy", "barky",
         "glossy", "soft", "glow", "hard", "pokey", "stinky", "drippy")

# bf_anim roles: what a part does when the critter moves. Lag is assigned
# per critter but performed per part, so laggy parts name themselves.
ANIM_ROLES = ("body", "head", "limb", "tail", "eye", "lag_part", "wing",
              "eyestalk", "hose", "garden", "spring", "reference")

STATES = ("idle", "move", "hop", "attack", "hurt", "sleep")
PHASES = ("anticipation", "airborne", "landing", "settle")

# Body classes (assignments draft): T/P/S/G spelled out for sidecars.
BODY_CLASSES = ("template", "part_built", "soft", "generated")

# --- field ranges -------------------------------------------------------
# Animation vector, fixed order: the assigned 9, then the bench three.
ANIM_FIELDS = ("squash", "stretch", "anticipation", "lag", "wobble",
               "ease", "breathing", "lean", "blink",
               "bobble", "gait_tempo", "step_height",
               "twitch", "startle")
ANIM_RANGES = {f: (0.0, 1.0) for f in ANIM_FIELDS}
ANIM_RANGES["gait_tempo"] = (0.2, 2.5)  # multiplier, not m/s

BODY_FIELDS = ("size_m", "asymmetry", "limb_length", "eye_size",
               "eye_count", "part_count", "seed")
BODY_RANGES = {"size_m": (0.05, 5.0), "asymmetry": (0.0, 1.0),
               "limb_length": (0.2, 2.5), "eye_size": (0.2, 2.5),
               "eye_count": (0, 12), "part_count": (1, 64),
               "seed": (0, 999999)}

# Per-class safe bands: crossing a vector onto another body class clamps
# into these. Fields absent here use the global range. NA = the field
# does not exist for that class.
CLASS_ANIM_BANDS = {
    # Rigid template rigs barely squash; step height is real.
    "template": {"squash": (0.0, 0.5), "stretch": (0.0, 0.5),
                 "wobble": (0.0, 0.4), "bobble": (0.0, 0.5),
                 "twitch": (0.0, 0.7)},
    # Rigid parts + pivots: squash is whole-body scale, capped.
    "part_built": {"squash": (0.0, 0.8), "stretch": (0.0, 0.8)},
    # Soft/blob: full squash/wobble, but no legs => no step height.
    "soft": {"step_height": NA},
    # Generated skeleton: in between.
    "generated": {"squash": (0.0, 0.7), "stretch": (0.0, 0.7),
                  "wobble": (0.0, 0.7)},
}

# States that do not exist per class (distinct from state-at-base).
CLASS_STATE_NA = {
    "template": (),
    "part_built": (),
    "soft": (),          # soft critters hop fine; snails set hop n/a per critter
    "generated": (),
}

# Default phase portions per state (fractions of the cycle, sum to 1).
# Held anticipation = a bigger anticipation fraction, not a vector value.
DEFAULT_PHASE_FRACTIONS = {
    "idle":   {"anticipation": 0.25, "airborne": 0.25,
               "landing": 0.25, "settle": 0.25},
    "move":   {"anticipation": 0.20, "airborne": 0.35,
               "landing": 0.20, "settle": 0.25},
    "hop":    {"anticipation": 0.30, "airborne": 0.35,
               "landing": 0.15, "settle": 0.20},
    "attack": {"anticipation": 0.40, "airborne": 0.25,
               "landing": 0.15, "settle": 0.20},
    "hurt":   {"anticipation": 0.10, "airborne": 0.30,
               "landing": 0.30, "settle": 0.30},
    "sleep":  {"anticipation": 0.25, "airborne": 0.25,
               "landing": 0.25, "settle": 0.25},
}

DEFAULT_ANIM = {"squash": 0.3, "stretch": 0.3, "anticipation": 0.4,
                "lag": 0.5, "wobble": 0.4, "ease": 0.7,
                "breathing": 0.5, "lean": 0.4, "blink": 0.5,
                "bobble": 0.4, "gait_tempo": 1.0, "step_height": 0.4,
                "twitch": 0.4, "startle": 0.4}

# --- sensory vector ------------------------------------------------------
# Checkboxes per sense; sliders per shape. A disabled sense keeps its
# stored sliders (reversible toggle) but resolves n/a -- distinct from
# enabled-at-0. Regard/reaction/attention are shared, always live.
SENSES = ("vision", "hearing", "ground", "smell", "light")
SENSORY_FIELDS = ("regard", "reaction_s", "attention_s",
                  "vision_cone_deg", "vision_m", "vision_facing_deg",
                  "hearing_m", "hearing_wall_muffle",
                  "ground_disc_m", "ground_thickness_m", "ground_ring",
                  "smell", "smell_drift_m", "smell_wind",
                  "light_sensitivity", "light_preference")
SENSORY_RANGES = {
    "regard": (0.0, 1.0), "reaction_s": (0.02, 3.0),
    "attention_s": (0.1, 60.0),
    "vision_cone_deg": (10.0, 360.0), "vision_m": (0.0, 60.0),
    "vision_facing_deg": (-180.0, 180.0),  # 0 predator-forward, +-90 prey-side
    "hearing_m": (0.0, 60.0), "hearing_wall_muffle": (0.0, 1.0),
    "ground_disc_m": (0.0, 40.0), "ground_thickness_m": (0.05, 3.0),
    "ground_ring": (0.0, 1.0),
    "smell": (0.0, 1.0), "smell_drift_m": (0.0, 60.0),
    "smell_wind": (0.0, 1.0),
    "light_sensitivity": (0.0, 1.0),
    "light_preference": (-1.0, 1.0),  # -1 night .. +1 day
}
# Which sliders belong to which checkbox (shared fields belong to none).
SENSE_FIELDS = {
    "vision": ("vision_cone_deg", "vision_m", "vision_facing_deg"),
    "hearing": ("hearing_m", "hearing_wall_muffle"),
    "ground": ("ground_disc_m", "ground_thickness_m", "ground_ring"),
    "smell": ("smell", "smell_drift_m", "smell_wind"),
    "light": ("light_sensitivity", "light_preference"),
}
DEFAULT_SENSORY = {"regard": 0.4, "reaction_s": 0.3, "attention_s": 4.0,
                   "vision_cone_deg": 180.0, "vision_m": 12.0,
                   "vision_facing_deg": 0.0, "hearing_m": 10.0,
                   "hearing_wall_muffle": 0.5, "ground_disc_m": 4.0,
                   "ground_thickness_m": 0.4, "ground_ring": 0.5,
                   "smell": 0.4, "smell_drift_m": 10.0, "smell_wind": 0.5,
                   "light_sensitivity": 0.5, "light_preference": 0.0}
DEFAULT_SENSES_ON = {sense: True for sense in SENSES}

# Weirdness budget tiers (critter guy, 2026-12-18): rationed contrast,
# one lead channel; anchor = Earth-readable on purpose, never accident.
WEIRDNESS_TIERS = ("anchor", "ordinary", "showpiece", "spitball")


def _clamp(value, lo, hi):
    return max(lo, min(hi, value))


def anim_band(body_class, field):
    """(lo, hi) safe band for a field on a class, or NA if nonexistent."""
    band = CLASS_ANIM_BANDS.get(body_class, {}).get(field)
    if band is NA and field in CLASS_ANIM_BANDS.get(body_class, {}):
        return NA
    return band if band is not None else ANIM_RANGES[field]


def clamp_anim(values, body_class):
    """Clamp an animation vector into a body class's safe bands.

    Returns (clamped, flags). n/a stays n/a. Fields that do not exist
    for the class are dropped to n/a and flagged; out-of-band values
    are clamped and flagged. Nothing changes silently.
    """
    out, flags = {}, []
    for field in ANIM_FIELDS:
        if field not in values:
            continue
        value = values[field]
        if is_na(value):
            out[field] = NA
            continue
        band = anim_band(body_class, field)
        if band is NA:
            out[field] = NA
            flags.append("%s dropped to n/a: no %s on %s critters"
                         % (field, field, body_class))
            continue
        clamped = _clamp(float(value), band[0], band[1])
        if clamped != float(value):
            flags.append("%s clamped %.3g -> %.3g for %s"
                         % (field, value, clamped, body_class))
        out[field] = clamped
    return out, flags


def cross_copy(values, target_class):
    """Copy/paste or breeding cross onto another body class, safely."""
    return clamp_anim(values, target_class)


def phase_window(phase, fractions, t):
    """Smooth 0..1 weight of a phase at cycle time t (0..1).

    Raised-cosine window over the phase's portion, feathered into its
    neighbours, so overrides blend and never snap.
    """
    starts, acc = {}, 0.0
    for name in PHASES:
        starts[name] = acc
        acc += fractions.get(name, 0.0)
    if acc <= 0:
        return 0.0
    t = (t % 1.0)
    start = starts[phase] / acc
    width = fractions.get(phase, 0.0) / acc
    if width <= 0:
        return 0.0
    # distance into the window, wrapping around the cycle; smoothstep
    # feather on both edges, plateau in the middle, zero outside.
    d = (t - start) % 1.0
    if d >= width:
        return 0.0
    feather = min(width / 2.0, 0.15)

    def smoothstep(x):
        x = _clamp(x, 0.0, 1.0)
        return x * x * (3.0 - 2.0 * x)

    return smoothstep(d / feather) * smoothstep((width - d) / feather)


def resolve_anim(base, overrides, state, t, body_class="part_built",
                 state_na=()):
    """Resolved animation vector at cycle time t in a state.

    overrides: {"states": {state: {field: delta} or NA},
                "phases": {state: {phase: {field: delta}}},
                "phase_fractions": {state: {phase: fraction}}}
    Deltas add to base, phase deltas weighted by their smooth window.
    Returns (resolved, flags); resolved is None if the state is n/a
    for this critter -- absent behavior, not at-base behavior.
    """
    if state in state_na or state in CLASS_STATE_NA.get(body_class, ()):
        return None, ["state %s is n/a for this critter" % state]
    overrides = overrides or {}
    state_delta = (overrides.get("states") or {}).get(state)
    if is_na(state_delta) and state in (overrides.get("states") or {}):
        return None, ["state %s is n/a for this critter" % state]
    fractions = (overrides.get("phase_fractions") or {}).get(
        state, DEFAULT_PHASE_FRACTIONS.get(state, {}))
    phase_deltas = (overrides.get("phases") or {}).get(state) or {}
    resolved = {}
    for field in ANIM_FIELDS:
        value = base.get(field, DEFAULT_ANIM[field])
        if is_na(value):
            resolved[field] = NA
            continue
        total = float(value)
        if state_delta and field in state_delta \
                and not is_na(state_delta[field]):
            total += float(state_delta[field])
        for phase in PHASES:
            delta = (phase_deltas.get(phase) or {}).get(field)
            if delta is None or is_na(delta):
                continue
            total += float(delta) * phase_window(phase, fractions, t)
        resolved[field] = total
    return clamp_anim(resolved, body_class)


def clamp_sensory(values):
    """Clamp a sensory vector into field ranges. Returns (clamped, flags).
    n/a stays n/a; nothing changes silently."""
    out, flags = {}, []
    for field in SENSORY_FIELDS:
        if field not in (values or {}):
            continue
        value = values[field]
        if is_na(value):
            out[field] = NA
            continue
        lo, hi = SENSORY_RANGES[field]
        clamped = _clamp(float(value), lo, hi)
        if clamped != float(value):
            flags.append("%s clamped %.3g -> %.3g" % (field, value, clamped))
        out[field] = clamped
    return out, flags


def cross_copy_sensory(values, senses_on=None):
    """Copy/paste or breeding cross for the sensory vector: ranges clamp
    and flag; checkboxes ride along unchanged (a sense is a sense)."""
    clamped, flags = clamp_sensory(values)
    return clamped, flags


def resolve_sensory(base, overrides=None, state=None, senses_on=None):
    """Resolved sensory vector. State overrides are deltas from base
    (or NA = state does not exist). Fields of a disabled sense resolve
    n/a; stored sliders are kept so the toggle is reversible."""
    overrides = overrides or {}
    state_delta = (overrides.get("states") or {}).get(state) if state else None
    if state and is_na(state_delta) and state in (overrides.get("states") or {}):
        return None, ["state %s is n/a for this critter" % state]
    on = {**DEFAULT_SENSES_ON, **(senses_on or {})}
    resolved = {}
    for field in SENSORY_FIELDS:
        value = (base or {}).get(field, DEFAULT_SENSORY[field])
        if is_na(value):
            resolved[field] = NA
            continue
        total = float(value)
        if state_delta and field in state_delta \
                and not is_na(state_delta[field]):
            total += float(state_delta[field])
        resolved[field] = total
    resolved, flags = clamp_sensory(resolved)
    for sense, fields in SENSE_FIELDS.items():
        if not on.get(sense, True):
            for field in fields:
                resolved[field] = NA
    return resolved, flags


def apply_batch2_sensory(sidecar, record):
    """Plug a critter-guy sensory-batch2 draft record into a sidecar:
    twitch/startle -> animation base, regard/reaction/senses -> sensory,
    tier/verdict -> weirdness fields. Returns (sidecar, flags)."""
    out = json.loads(json.dumps(sidecar))  # deep copy, never mutate input
    flags = []
    anim = out.setdefault("animation", {}).setdefault("base", {})
    for field in ("twitch", "startle"):
        if field in record:
            anim[field] = record[field]
    anim_clamped, anim_flags = clamp_anim(
        {**DEFAULT_ANIM, **anim}, out.get("body_class", "part_built"))
    out["animation"]["base"] = anim_clamped
    flags += anim_flags
    sensory = dict((out.get("sensory") or {}).get("base") or {})
    mapping = {"vision_cone_deg": "vision_cone_deg", "vision_m": "vision_m",
               "hearing_m": "hearing_m", "ground_disc_m": "ground_disc_m",
               "smell": "smell", "regard": "regard",
               "reaction_s": "reaction_s"}
    for src, dst in mapping.items():
        if src in record:
            sensory[dst] = record[src]
    sensory_clamped, sensory_flags = clamp_sensory(
        {**DEFAULT_SENSORY, **sensory})
    flags += sensory_flags
    senses_on = {**DEFAULT_SENSES_ON,
                 **((out.get("sensory") or {}).get("senses_on") or {})}
    # A drafted 0 radius means the sense barely exists; keep checkbox on
    # (0 is a value, n/a/disabled is a different statement).
    out["sensory"] = {"base": sensory_clamped, "senses_on": senses_on,
                      "overrides": (out.get("sensory") or {}).get(
                          "overrides") or {}}
    if record.get("tier") in WEIRDNESS_TIERS:
        out["weirdness_tier"] = record["tier"]
    if record.get("verdict"):
        out["verdict"] = record["verdict"]
    out["schema"] = SCHEMA
    out["vectors_version"] = BF_VECTORS_VERSION
    out["flags"] = list(out.get("flags") or []) + flags
    return out, flags



def make_sidecar(critter_id, body_class, body, feel, anim_base,
                 overrides=None, parts=None, gait="", sensory=None,
                 senses_on=None, sensory_overrides=None,
                 weirdness_tier=None, verdict=""):
    """Assemble a sidecar dict. Size in meters is required."""
    if body_class not in BODY_CLASSES:
        raise ValueError("unknown body class %r" % (body_class,))
    if not body or is_na(body.get("size_m")):
        raise ValueError("size_m is required in every sidecar")
    anim, flags = clamp_anim({**DEFAULT_ANIM, **(anim_base or {})},
                             body_class)
    sensory_base, sensory_flags = clamp_sensory(
        {**DEFAULT_SENSORY, **(sensory or {})})
    flags = flags + sensory_flags
    if weirdness_tier is not None and weirdness_tier not in WEIRDNESS_TIERS:
        raise ValueError("unknown weirdness tier %r" % (weirdness_tier,))
    return {
        "schema": SCHEMA,
        "vectors_version": BF_VECTORS_VERSION,
        "critter_id": critter_id,
        "body_class": body_class,
        "gait": gait,
        "body": dict(body),
        "feel": {f: float((feel or {}).get(f, 0.0)) for f in FEELS},
        "animation": {"base": anim, "overrides": overrides or {}},
        "sensory": {"base": sensory_base,
                    "senses_on": {**DEFAULT_SENSES_ON, **(senses_on or {})},
                    "overrides": sensory_overrides or {}},
        "weirdness_tier": weirdness_tier,
        "verdict": verdict,
        "parts": parts or [],
        "flags": flags,
    }


def validate_sidecar(sidecar):
    """Return a list of problems; empty means the sidecar is sound."""
    problems = []
    if sidecar.get("schema") not in SUPPORTED_SCHEMAS:
        problems.append("schema %r not in %s"
                        % (sidecar.get("schema"), SUPPORTED_SCHEMAS))
    tier = sidecar.get("weirdness_tier")
    if tier is not None and tier not in WEIRDNESS_TIERS:
        problems.append("unknown weirdness_tier %r" % tier)
    sensory = (sidecar.get("sensory") or {}).get("base") or {}
    for field, value in sensory.items():
        if field not in SENSORY_FIELDS:
            problems.append("unknown sensory field %r" % field)
        elif not is_na(value):
            lo, hi = SENSORY_RANGES[field]
            if not lo <= value <= hi:
                problems.append("%s %r outside %s..%s" % (field, value, lo, hi))
    for sense in (sidecar.get("sensory") or {}).get("senses_on") or {}:
        if sense not in SENSES:
            problems.append("unknown sense checkbox %r" % sense)
    if sidecar.get("body_class") not in BODY_CLASSES:
        problems.append("unknown body_class %r" % sidecar.get("body_class"))
    body = sidecar.get("body") or {}
    if is_na(body.get("size_m")):
        problems.append("size_m missing (required, meters)")
    elif not (BODY_RANGES["size_m"][0] <= body["size_m"]
              <= BODY_RANGES["size_m"][1]):
        problems.append("size_m %r outside %s"
                        % (body["size_m"], BODY_RANGES["size_m"]))
    feel = sidecar.get("feel") or {}
    for name in feel:
        if name not in FEELS:
            problems.append("unknown feel %r" % name)
    anim = (sidecar.get("animation") or {}).get("base") or {}
    for field, value in anim.items():
        if field not in ANIM_FIELDS:
            problems.append("unknown animation field %r" % field)
        elif not is_na(value):
            lo, hi = ANIM_RANGES[field]
            if not lo <= value <= hi:
                problems.append("%s %r outside %s..%s" % (field, value, lo, hi))
    overrides = (sidecar.get("animation") or {}).get("overrides") or {}
    for state, fractions in (overrides.get("phase_fractions")
                             or {}).items():
        if state not in STATES:
            problems.append("unknown state %r" % state)
        total = sum(fractions.get(p, 0.0) for p in PHASES)
        if abs(total - 1.0) > 1e-6:
            problems.append("phase fractions for %s sum to %.4g, not 1"
                            % (state, total))
    for part in sidecar.get("parts") or []:
        role = part.get("bf_anim")
        if role is not None and role not in ANIM_ROLES:
            problems.append("unknown bf_anim role %r" % role)
        if "lag" in part and not is_na(part["lag"]) \
                and not 0.0 <= part["lag"] <= 1.0:
            problems.append("part lag %r outside 0..1" % part["lag"])
    return problems


def sidecar_to_json(sidecar):
    return json.dumps(sidecar, indent=2, sort_keys=True) + "\n"


def upgrade_sidecar(sidecar):
    """Schema /1 -> /2 in place-copy: twitch/startle/regard/sensory get
    defaults, tier/verdict appear empty. /2 passes through unchanged."""
    if sidecar.get("schema") == SCHEMA:
        return sidecar
    out = json.loads(json.dumps(sidecar))
    anim = out.setdefault("animation", {}).setdefault("base", {})
    for field in ("twitch", "startle"):
        anim.setdefault(field, DEFAULT_ANIM[field])
    out.setdefault("sensory", {"base": dict(DEFAULT_SENSORY),
                               "senses_on": dict(DEFAULT_SENSES_ON),
                               "overrides": {}})
    out.setdefault("weirdness_tier", None)
    out.setdefault("verdict", "")
    out["schema"] = SCHEMA
    out["vectors_version"] = BF_VECTORS_VERSION
    out["flags"] = list(out.get("flags") or []) + [
        "upgraded sidecar /1 -> /2: sensory defaults added"]
    return out


def sidecar_from_json(text):
    sidecar = json.loads(text)
    problems = validate_sidecar(sidecar)
    if problems:
        raise ValueError("invalid sidecar: " + "; ".join(problems))
    return upgrade_sidecar(sidecar)
# === BIOFORGE VECTORS END ===

# --- proof critter defaults (DRAFT numbers until Adam's pin) ------------
KINDS = {
    "spheres": {"label": "Two Spheres", "body_class": "part_built",
                "gait": "bobble-drift", "size_m": 0.6},
    "pogo": {"label": "Pogo", "body_class": "part_built",
             "gait": "boing", "size_m": 0.9,
             "sensory": {"regard": 0.5, "vision_cone_deg": 140.0,
                         "twitch": 0.8, "startle": 0.7}},
    "quadruped": {"label": "Template Quadruped", "body_class": "template",
                  "gait": "graze-step", "size_m": 1.1,
                  "sensory": {"regard": 0.35, "vision_cone_deg": 280.0,
                              "vision_facing_deg": 90.0, "smell": 0.8,
                              "ground_disc_m": 8.0, "twitch": 0.45,
                              "startle": 0.55}},
}

DEFAULT_PARAMS = {
    "kind": "spheres", "size_m": 0.6, "asymmetry": 0.3,
    "sphere_gap": 0.18, "sphere_ratio": 0.75,     # spheres
    "spring_coils": 5, "spring_height": 0.55,     # pogo (fraction of size)
    "body_length": 1.4, "leg_length": 0.55,       # quadruped (x size)
    "head_size": 0.45, "tail_length": 0.6,
    "eye_count": 2, "eye_size": 0.09,
    "feel": "soft", "gloss": 0.4, "glow": 0.35, "pulse": 0.4,
    "seed": 7,
    # animation vector (plain words in the panel)
    "squash": 0.7, "stretch": 0.5, "anticipation": 0.6, "lag": 0.7,
    "wobble": 0.8, "ease": 0.7, "breathing": 0.6, "lean": 0.4,
    "blink": 0.5, "bobble": 0.8, "gait_tempo": 1.0, "step_height": 0.4,
    "twitch": 0.5, "startle": 0.6,
    # sensory vector: checkboxes + shape sliders (plain words in panel)
    "sense_vision": True, "sense_hearing": True, "sense_ground": True,
    "sense_smell": True, "sense_light": True,
    "regard": 0.65, "reaction_s": 0.25, "attention_s": 6.0,
    "vision_cone_deg": 270.0, "vision_m": 10.0, "vision_facing_deg": 0.0,
    "hearing_m": 8.0, "hearing_wall_muffle": 0.5,
    "ground_disc_m": 3.0, "ground_thickness_m": 0.4, "ground_ring": 0.5,
    "smell": 0.3, "smell_drift_m": 8.0, "smell_wind": 0.5,
    "light_sensitivity": 0.5, "light_preference": 0.0,
    "state": "hop", "phase_t": 0.0,
    "show_silhouette": True,
}

# Feel -> (recipe, base color) for first-build color. Recipes name the
# materials-library entries; color here is the viewport stand-in until
# the materials snap-on is wired into this addon (named miss, v0.1).
FEEL_LOOK = {
    "glorpy": ("membrane", (0.85, 0.35, 0.55)), "slippery": ("slick_skin", (0.3, 0.8, 0.7)),
    "sticky": ("sap", (0.9, 0.6, 0.15)), "sinewy": ("tendon", (0.75, 0.3, 0.3)),
    "crunchy": ("husk", (0.6, 0.45, 0.25)), "barky": ("bark", (0.4, 0.3, 0.2)),
    "glossy": ("carapace", (0.25, 0.5, 0.8)), "soft": ("moss", (0.45, 0.75, 0.4)),
    "glow": ("vein_glow", (0.4, 1.0, 0.75)), "hard": ("bone", (0.9, 0.85, 0.7)),
    "pokey": ("thorn", (0.55, 0.2, 0.6)), "stinky": ("rot", (0.5, 0.6, 0.25)),
    "drippy": ("nectar", (0.95, 0.75, 0.3)),
}


def _part(name, shape, loc, scale, component, feel, role, lag=0.0,
          rot=(0.0, 0.0, 0.0)):
    recipe, color = FEEL_LOOK[feel]
    return {"name": name, "shape": shape, "loc": tuple(loc),
            "scale": tuple(scale), "rot": tuple(rot),
            "bf_component": component, "bf_feel": feel,
            "bf_recipe": recipe, "bf_anim": role, "lag": lag,
            "color": color}


def critter_spec(params):
    """Pure-python part list for a proof critter. Blender builds this;
    tests measure it. Every visible part is listed with its tags.
    Units: meters, ground at z=0, critter faces +Y."""
    p = {**DEFAULT_PARAMS, **params}
    kind, size = p["kind"], float(p["size_m"])
    asym = float(p["asymmetry"])
    feel = p["feel"] if p["feel"] in FEEL_LOOK else "soft"
    parts = []
    if kind == "spheres":
        # Two unconnected spheres. The gap is the design; keep it.
        r_big = size * 0.32
        r_small = r_big * float(p["sphere_ratio"]) * (1.0 - 0.2 * asym)
        gap = float(p["sphere_gap"]) * size
        z_big = r_big + size * 0.12
        z_small = z_big + r_big + gap + r_small
        parts.append(_part("Sphere Low", "sphere", (0, 0, z_big),
                           (r_big,) * 3, "sphere", feel, "body"))
        parts.append(_part("Sphere High", "sphere",
                           (asym * 0.08 * size, 0, z_small),
                           (r_small,) * 3, "sphere", feel, "lag_part",
                           lag=0.85))
        head_z, head_r = z_small, r_small
    elif kind == "pogo":
        spring_h = size * float(p["spring_height"])
        coils = max(2, int(p["spring_coils"]))
        foot_r = size * 0.16
        parts.append(_part("Pogo Foot", "sphere", (0, 0, foot_r * 0.6),
                           (foot_r, foot_r, foot_r * 0.6),
                           "foot", "hard", "limb"))
        for i in range(coils):
            z = foot_r + spring_h * (i + 0.5) / coils
            parts.append(_part("Spring Coil %d" % (i + 1), "torus",
                               (0, 0, z),
                               (size * 0.13, size * 0.13, size * 0.035),
                               "spring", "sinewy", "spring",
                               lag=0.3 + 0.6 * i / max(1, coils - 1)))
        head_r = size * 0.24
        head_z = foot_r + spring_h + head_r
        parts.append(_part("Pogo Head", "sphere",
                           (asym * 0.06 * size, 0, head_z),
                           (head_r,) * 3, "head", feel, "head", lag=0.5))
        # antennae: lag parts, asymmetric on purpose when asymmetry > 0
        for side, sign in (("L", -1), ("R", 1)):
            length = size * (0.3 + (0.18 * asym if sign > 0 else 0.0))
            parts.append(_part("Antenna " + side, "cone",
                               (sign * head_r * 0.6, 0,
                                head_z + head_r + length * 0.4),
                               (size * 0.03, size * 0.03, length * 0.5),
                               "antenna", "pokey", "lag_part", lag=0.9,
                               rot=(0, sign * 0.5, 0)))
    else:  # quadruped template placeholder
        body_len = size * float(p["body_length"])
        leg = size * float(p["leg_length"])
        body_r = size * 0.34
        body_z = leg + body_r * 0.8
        parts.append(_part("Body", "sphere", (0, 0, body_z),
                           (body_r, body_len * 0.5, body_r),
                           "body", feel, "body"))
        head_r = size * float(p["head_size"]) * 0.5
        head_z = body_z + body_r * 0.5
        parts.append(_part("Head", "sphere",
                           (0, body_len * 0.5 + head_r * 0.7, head_z),
                           (head_r,) * 3, "head", feel, "head", lag=0.35))
        for name, sx, sy in (("Leg FL", -1, 1), ("Leg FR", 1, 1),
                             ("Leg BL", -1, -1), ("Leg BR", 1, -1)):
            longer = 1.0 + (0.15 * asym if name == "Leg FR" else 0.0)
            parts.append(_part(name, "cylinder",
                               (sx * body_r * 0.7,
                                sy * body_len * 0.34, leg * longer * 0.5),
                               (size * 0.07, size * 0.07, leg * longer * 0.5),
                               "leg", "sinewy", "limb", lag=0.15))
        tail_len = size * float(p["tail_length"])
        parts.append(_part("Tail", "cone",
                           (0, -body_len * 0.5 - tail_len * 0.35,
                            body_z + body_r * 0.3),
                           (size * 0.06, size * 0.06, tail_len * 0.5),
                           "tail", feel, "tail", lag=0.8,
                           rot=(math.radians(65), 0, 0)))
        for side, sign in (("L", -1), ("R", 1)):
            parts.append(_part("Ear " + side, "cone",
                               (sign * head_r * 0.7,
                                body_len * 0.5 + head_r * 0.5,
                                head_z + head_r * 1.1),
                               (size * 0.05, size * 0.05, size * 0.14),
                               "ear", feel, "lag_part", lag=0.85,
                               rot=(0, sign * 0.45, 0)))
    # eyes on the head sphere, count/size from sliders (0 = eyeless)
    eye_r = size * float(p["eye_size"])
    count = int(p["eye_count"])
    for i in range(count):
        spread = 0.0 if count == 1 else (i / (count - 1) - 0.5) * 1.4
        parts.append(_part("Eye %d" % (i + 1), "sphere",
                           (math.sin(spread) * head_r * 0.85,
                            math.cos(spread) * head_r * 0.85,
                            head_z + head_r * 0.25),
                           (eye_r,) * 3, "eye", "glossy", "eye", lag=0.1))
    return parts


def anim_vector(params):
    p = {**DEFAULT_PARAMS, **params}
    return {f: (None if p.get(f) is None else float(p[f]))
            for f in ANIM_FIELDS}


def sensory_for(params):
    """(sensory base, senses_on) from sliders; kind flavor only fills
    fields the caller did not set explicitly."""
    p = {**DEFAULT_PARAMS, **params}
    flavor = KINDS[p["kind"]].get("sensory") or {}
    base = {}
    for field in SENSORY_FIELDS:
        if field in params:
            base[field] = float(params[field])
        elif field in flavor:
            base[field] = float(flavor[field])
        else:
            base[field] = float(p[field])
    senses_on = {sense: bool(p["sense_" + sense]) for sense in SENSES}
    return base, senses_on


def sidecar_for(params):
    """Sidecar dict for the current sliders (deltas stored, n/a kept)."""
    p = {**DEFAULT_PARAMS, **params}
    meta = KINDS[p["kind"]]
    step = p["step_height"]
    if p["kind"] in ("spheres", "pogo"):
        step = None  # no legs: step height is n/a, not 0
    anim = anim_vector(p)
    anim["step_height"] = step
    flavor = KINDS[p["kind"]].get("sensory") or {}
    for field in ("twitch", "startle"):
        if field not in params and field in flavor:
            anim[field] = float(flavor[field])
    sensory_base, senses_on = sensory_for(params)
    overrides = {
        "states": {"hop": {"squash": 0.15, "bobble": 0.1},
                   "sleep": {"breathing": -0.2, "blink": 0.4}},
        "phases": {"hop": {"anticipation": {"squash": 0.25},
                           "airborne": {"stretch": 0.3},
                           "landing": {"squash": 0.3, "wobble": 0.25}}},
        "phase_fractions": {s: dict(f) for s, f in
                            DEFAULT_PHASE_FRACTIONS.items()},
    }
    parts = [{"bf_component": pt["bf_component"], "bf_feel": pt["bf_feel"],
              "bf_recipe": pt["bf_recipe"], "bf_anim": pt["bf_anim"],
              "lag": pt["lag"]} for pt in critter_spec(p)]
    return make_sidecar(
        "proof_" + p["kind"], meta["body_class"],
        {"size_m": float(p["size_m"]), "asymmetry": float(p["asymmetry"]),
         "eye_count": int(p["eye_count"]), "seed": int(p["seed"])},
        {p["feel"]: 0.8, "glow": float(p["glow"])},
        anim, overrides=overrides, parts=parts, gait=meta["gait"],
        sensory=sensory_base, senses_on=senses_on)


def pose_at(params, t=None):
    """Animation preview pose: (z_lift, squash_scale, lean_rad, lag_sway).
    Squash preserves volume (wider when shorter); bobble is whole-body
    travel, wobble is shape jiggle -- separate sliders, separate math."""
    p = {**DEFAULT_PARAMS, **params}
    t = float(p["phase_t"] if t is None else t)
    sidecar = sidecar_for(p)
    resolved, _flags = resolve_anim(
        sidecar["animation"]["base"], sidecar["animation"]["overrides"],
        p["state"], t, sidecar["body_class"])
    if resolved is None:
        resolved = sidecar["animation"]["base"]
    cycle = 2.0 * math.pi * t
    bobble = resolved["bobble"] * 0.12 * float(p["size_m"]) \
        * max(0.0, math.sin(cycle))
    squash_amt = resolved["squash"] * 0.35 * max(0.0, -math.sin(cycle)) \
        - resolved["stretch"] * 0.25 * max(0.0, math.sin(cycle))
    wobble = resolved["wobble"] * 0.08 * math.sin(cycle * 3.0) \
        * max(0.0, -math.sin(cycle))
    z_scale = 1.0 - squash_amt + wobble
    xy_scale = 1.0 / math.sqrt(max(0.2, z_scale))  # volume preserved
    lean = resolved["lean"] * 0.18 * math.sin(cycle)
    lag_sway = resolved["lag"] * 0.06 * float(p["size_m"]) \
        * math.sin(cycle - 0.9)  # lag parts trail the body beat
    # twitch: fast small secondary motion on lag parts (ear/nose/crest)
    twitch_offset = resolved["twitch"] * 0.012 * float(p["size_m"]) \
        * math.sin(cycle * 9.0)
    # startle: held freeze early in hurt/anticipation, then release
    freeze = 0.0
    if p["state"] in ("hurt", "attack"):
        freeze = resolved["startle"] * max(0.0, 1.0 - t / 0.35)
    return {"z_lift": bobble * (1.0 - freeze), "z_scale": z_scale,
            "xy_scale": xy_scale, "lean": lean,
            "lag_sway": lag_sway + twitch_offset,
            "twitch_offset": twitch_offset, "freeze": freeze,
            "resolved": resolved}


# === Blender half (skipped in plain-python tests) =======================
if bpy is not None:
    from bpy.props import (BoolProperty, EnumProperty, FloatProperty,
                           IntProperty, PointerProperty, StringProperty)

    def _rebuild(self, context):
        if context.scene.weird_critter_built:
            build_critter(context)

    def _pose(self, context):
        apply_pose(context)

    class WeirdCritterProps(bpy.types.PropertyGroup):
        kind: EnumProperty(
            name="Critter", items=[(k, v["label"], "") for k, v in KINDS.items()],
            default="spheres", update=_rebuild)
        size_m: FloatProperty(name="Size (meters)", default=0.6, min=0.05,
                              max=5.0, update=_rebuild)
        asymmetry: FloatProperty(name="Odd asymmetry", default=0.3,
                                 min=0.0, max=1.0, update=_rebuild)
        sphere_gap: FloatProperty(name="Sphere gap", default=0.18, min=0.0,
                                  max=1.0, update=_rebuild)
        sphere_ratio: FloatProperty(name="Top sphere size", default=0.75,
                                    min=0.3, max=1.4, update=_rebuild)
        spring_coils: IntProperty(name="Spring coils", default=5, min=2,
                                  max=12, update=_rebuild)
        spring_height: FloatProperty(name="Spring height", default=0.55,
                                     min=0.15, max=1.2, update=_rebuild)
        body_length: FloatProperty(name="Body length", default=1.4,
                                   min=0.6, max=2.5, update=_rebuild)
        leg_length: FloatProperty(name="Leg length", default=0.55,
                                  min=0.15, max=1.2, update=_rebuild)
        head_size: FloatProperty(name="Head size", default=0.45, min=0.2,
                                 max=1.0, update=_rebuild)
        tail_length: FloatProperty(name="Tail length", default=0.6,
                                   min=0.0, max=1.5, update=_rebuild)
        eye_count: IntProperty(name="Eye count", default=2, min=0, max=12,
                               update=_rebuild)
        eye_size: FloatProperty(name="Eye size", default=0.09, min=0.02,
                                max=0.3, update=_rebuild)
        feel: EnumProperty(name="Main feel",
                           items=[(f, f.capitalize(), "") for f in FEELS],
                           default="soft", update=_rebuild)
        gloss: FloatProperty(name="Gloss", default=0.4, min=0.0, max=1.0,
                             update=_rebuild)
        glow: FloatProperty(name="Glow", default=0.35, min=0.0, max=1.0,
                            update=_rebuild)
        pulse: FloatProperty(name="Pulse", default=0.4, min=0.0, max=1.0,
                             update=_rebuild)
        seed: IntProperty(name="Seed", default=7, min=0, max=999999,
                          update=_rebuild)
        squash: FloatProperty(name="Squash", default=0.7, min=0.0, max=1.0,
                              update=_pose)
        stretch: FloatProperty(name="Stretch", default=0.5, min=0.0,
                               max=1.0, update=_pose)
        anticipation: FloatProperty(name="Anticipation", default=0.6,
                                    min=0.0, max=1.0, update=_pose)
        lag: FloatProperty(name="Lag (follow-through)", default=0.7,
                           min=0.0, max=1.0, update=_pose)
        wobble: FloatProperty(name="Wobble (shape jiggle)", default=0.8,
                              min=0.0, max=1.0, update=_pose)
        ease: FloatProperty(name="Ease", default=0.7, min=0.0, max=1.0,
                            update=_pose)
        breathing: FloatProperty(name="Breathing", default=0.6, min=0.0,
                                 max=1.0, update=_pose)
        lean: FloatProperty(name="Lean", default=0.4, min=0.0, max=1.0,
                            update=_pose)
        blink: FloatProperty(name="Blink", default=0.5, min=0.0, max=1.0,
                             update=_pose)
        bobble: FloatProperty(name="Bobble (body travel)", default=0.8,
                              min=0.0, max=1.0, update=_pose)
        gait_tempo: FloatProperty(name="Gait tempo (x)", default=1.0,
                                  min=0.2, max=2.5, update=_pose)
        step_height: FloatProperty(name="Step height", default=0.4,
                                   min=0.0, max=1.0, update=_pose)
        twitch: FloatProperty(name="Twitch (ear/nose flicks)", default=0.5,
                              min=0.0, max=1.0, update=_pose)
        startle: FloatProperty(name="Startle (freeze before bolt)",
                               default=0.6, min=0.0, max=1.0, update=_pose)
        # sensory: checkboxes first, shape sliders under each
        sense_vision: BoolProperty(name="Vision", default=True)
        sense_hearing: BoolProperty(name="Hearing", default=True)
        sense_ground: BoolProperty(name="Ground sensing", default=True)
        sense_smell: BoolProperty(name="Smell", default=True)
        sense_light: BoolProperty(name="Light sense", default=True)
        regard: FloatProperty(name="Regard (watches you)", default=0.65,
                              min=0.0, max=1.0)
        reaction_s: FloatProperty(name="Reaction delay (s)", default=0.25,
                                  min=0.02, max=3.0)
        attention_s: FloatProperty(name="Attention span (s)", default=6.0,
                                   min=0.1, max=60.0)
        vision_cone_deg: FloatProperty(name="Vision cone (deg)",
                                       default=270.0, min=10.0, max=360.0)
        vision_m: FloatProperty(name="Vision range (m)", default=10.0,
                                min=0.0, max=60.0)
        vision_facing_deg: FloatProperty(
            name="Vision facing (0 fwd, 90 side)", default=0.0,
            min=-180.0, max=180.0)
        hearing_m: FloatProperty(name="Hearing sphere (m)", default=8.0,
                                 min=0.0, max=60.0)
        hearing_wall_muffle: FloatProperty(name="Wall muffle", default=0.5,
                                           min=0.0, max=1.0)
        ground_disc_m: FloatProperty(name="Ground disc (m)", default=3.0,
                                     min=0.0, max=40.0)
        ground_thickness_m: FloatProperty(name="Ground disc thickness (m)",
                                          default=0.4, min=0.05, max=3.0)
        ground_ring: FloatProperty(name="Landing ring feel", default=0.5,
                                   min=0.0, max=1.0)
        smell: FloatProperty(name="Smell strength", default=0.3,
                             min=0.0, max=1.0)
        smell_drift_m: FloatProperty(name="Smell drift (m)", default=8.0,
                                     min=0.0, max=60.0)
        smell_wind: FloatProperty(name="Wind sensitivity", default=0.5,
                                  min=0.0, max=1.0)
        light_sensitivity: FloatProperty(name="Light sensitivity",
                                         default=0.5, min=0.0, max=1.0)
        light_preference: FloatProperty(name="Night (-1) to day (+1)",
                                        default=0.0, min=-1.0, max=1.0)
        state: EnumProperty(name="Animation",
                            items=[(s, s.capitalize(), "") for s in STATES],
                            default="hop", update=_pose)
        phase_t: FloatProperty(name="Phase", default=0.0, min=0.0, max=1.0,
                               update=_pose)
        show_silhouette: BoolProperty(name="Human silhouette (1.7 m)",
                                      default=True, update=_rebuild)

    def params_from_props(props):
        return {key: getattr(props, key) for key in DEFAULT_PARAMS}

    def _material(name, color, gloss, glow):
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0 - 0.8 * gloss
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
            bsdf.inputs["Emission Strength"].default_value = glow * 0.6
        return mat

    def build_critter(context):
        props = context.scene.weird_critter
        params = params_from_props(props)
        coll = bpy.data.collections.get(COLL)
        if coll:
            for obj in list(coll.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
        else:
            coll = bpy.data.collections.new(COLL)
            context.scene.collection.children.link(coll)
        for part in critter_spec(params):
            loc, scale = part["loc"], part["scale"]
            if part["shape"] == "sphere":
                bpy.ops.mesh.primitive_uv_sphere_add(
                    radius=1.0, location=loc)
            elif part["shape"] == "cylinder":
                bpy.ops.mesh.primitive_cylinder_add(
                    radius=1.0, depth=2.0, location=loc)
            elif part["shape"] == "cone":
                bpy.ops.mesh.primitive_cone_add(
                    radius1=1.0, radius2=0.0, depth=2.0, location=loc)
            else:  # torus: spring coil
                bpy.ops.mesh.primitive_torus_add(
                    major_radius=scale[0], minor_radius=scale[2],
                    location=loc)
                scale = (1.0, 1.0, 1.0)
            obj = context.active_object
            obj.name = part["name"]
            obj.scale = scale
            obj.rotation_euler = part["rot"]
            for c in list(obj.users_collection):
                c.objects.unlink(obj)
            coll.objects.link(obj)
            obj.data.materials.append(_material(
                "BF Critter " + part["bf_recipe"], part["color"],
                props.gloss, props.glow if part["bf_feel"] == "glow"
                else props.glow * 0.25))
            obj["bf_component"] = part["bf_component"]
            obj["bf_feel"] = part["bf_feel"]
            obj["bf_recipe"] = part["bf_recipe"]
            obj["bf_anim"] = part["bf_anim"]
            obj["bf_lag"] = part["lag"]
            obj["bf_pivot"] = "origin"
            obj["bf_owner"] = "weird_critter"
        if props.show_silhouette:
            # 1.7 m human reference, tagged reference, excluded from theming
            bpy.ops.mesh.primitive_cylinder_add(
                radius=0.16, depth=1.45, location=(0.9, 0, 0.725))
            body = context.active_object
            body.name = "Human 1.7m"
            bpy.ops.mesh.primitive_uv_sphere_add(
                radius=0.13, location=(0.9, 0, 1.57))
            head = context.active_object
            head.name = "Human Head"
            for obj in (body, head):
                for c in list(obj.users_collection):
                    c.objects.unlink(obj)
                coll.objects.link(obj)
                obj.data.materials.append(_material(
                    "BF Reference", (0.25, 0.25, 0.28), 0.0, 0.0))
                obj["bf_component"] = "reference"
                obj["bf_anim"] = "reference"
        context.scene.weird_critter_built = True
        apply_pose(context)
        return coll

    def apply_pose(context):
        coll = bpy.data.collections.get(COLL)
        if not coll:
            return
        props = context.scene.weird_critter
        pose = pose_at(params_from_props(props))
        spec = {pt["name"]: pt for pt in critter_spec(params_from_props(props))}
        for obj in coll.objects:
            part = spec.get(obj.name)
            if part is None:
                continue
            lag = part["lag"]
            obj.location = (
                part["loc"][0] + pose["lag_sway"] * lag,
                part["loc"][1],
                part["loc"][2] * pose["z_scale"] + pose["z_lift"])
            base = part["scale"] if part["shape"] != "torus" else (1, 1, 1)
            obj.scale = (base[0] * pose["xy_scale"],
                         base[1] * pose["xy_scale"],
                         base[2] * pose["z_scale"])
            obj.rotation_euler = (part["rot"][0] + pose["lean"] * (0.3 + lag),
                                  part["rot"][1], part["rot"][2])

    class WEIRDCITTER_OT_build(bpy.types.Operator):
        bl_idname = "weird_critter.build"
        bl_label = "Build Critter"

        def execute(self, context):
            build_critter(context)
            self.report({"INFO"}, "Weird Critter built (colored, tagged)")
            return {"FINISHED"}

    class WEIRDCITTER_OT_clear(bpy.types.Operator):
        bl_idname = "weird_critter.clear"
        bl_label = "Clear Critter"

        def execute(self, context):
            coll = bpy.data.collections.get(COLL)
            if coll:
                for obj in list(coll.objects):
                    bpy.data.objects.remove(obj, do_unlink=True)
            context.scene.weird_critter_built = False
            return {"FINISHED"}

    class WEIRDCITTER_OT_export_sidecar(bpy.types.Operator):
        bl_idname = "weird_critter.export_sidecar"
        bl_label = "Export Sidecar JSON"

        def execute(self, context):
            props = context.scene.weird_critter
            sidecar = sidecar_for(params_from_props(props))
            problems = validate_sidecar(sidecar)
            if problems:
                self.report({"ERROR"}, "; ".join(problems))
                return {"CANCELLED"}
            folder = os.path.join(os.path.expanduser("~"),
                                  "BioForge Critters")
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, sidecar["critter_id"] + ".json")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(sidecar_to_json(sidecar))
            self.report({"INFO"}, "Sidecar written: " + path)
            return {"FINISHED"}

    class _Panel(bpy.types.Panel):
        bl_space_type = "VIEW_3D"
        bl_region_type = "UI"
        bl_category = "Weird Critter"

    class WEIRDCITTER_PT_main(_Panel):
        bl_idname = "WEIRDCITTER_PT_main"
        bl_label = "Weird Critter"

        def draw(self, context):
            layout, props = self.layout, context.scene.weird_critter
            layout.prop(props, "kind")
            layout.operator("weird_critter.build")
            layout.operator("weird_critter.clear")
            layout.operator("weird_critter.export_sidecar")
            layout.label(text="Size is meters; silhouette is 1.7 m.")

    class WEIRDCITTER_PT_body(_Panel):
        bl_idname = "WEIRDCITTER_PT_body"
        bl_label = "Body"
        bl_parent_id = "WEIRDCITTER_PT_main"

        def draw(self, context):
            layout, props = self.layout, context.scene.weird_critter
            for name in ("size_m", "asymmetry", "show_silhouette"):
                layout.prop(props, name)
            if props.kind == "spheres":
                layout.prop(props, "sphere_gap")
                layout.prop(props, "sphere_ratio")
            elif props.kind == "pogo":
                layout.prop(props, "spring_coils")
                layout.prop(props, "spring_height")
            else:
                for name in ("body_length", "leg_length", "head_size",
                             "tail_length"):
                    layout.prop(props, name)
            layout.prop(props, "eye_count")
            layout.prop(props, "eye_size")
            layout.prop(props, "seed")

    class WEIRDCITTER_PT_feel(_Panel):
        bl_idname = "WEIRDCITTER_PT_feel"
        bl_label = "Feel"
        bl_parent_id = "WEIRDCITTER_PT_main"

        def draw(self, context):
            layout, props = self.layout, context.scene.weird_critter
            for name in ("feel", "gloss", "glow", "pulse"):
                layout.prop(props, name)

    class WEIRDCITTER_PT_anim(_Panel):
        bl_idname = "WEIRDCITTER_PT_anim"
        bl_label = "Animation Preview"
        bl_parent_id = "WEIRDCITTER_PT_main"

        def draw(self, context):
            layout, props = self.layout, context.scene.weird_critter
            layout.prop(props, "state")
            layout.prop(props, "phase_t")
            for name in ANIM_FIELDS:
                if name == "step_height" and props.kind != "quadruped":
                    layout.label(text="Step height: n/a (no legs)")
                    continue
                layout.prop(props, name)
            layout.label(text="Scrub Phase in Material Preview shading.")

    class WEIRDCITTER_PT_sensory(_Panel):
        bl_idname = "WEIRDCITTER_PT_sensory"
        bl_label = "Sensory"
        bl_parent_id = "WEIRDCITTER_PT_main"

        def draw(self, context):
            layout, props = self.layout, context.scene.weird_critter
            for name in ("regard", "reaction_s", "attention_s"):
                layout.prop(props, name)
            for sense, fields in (
                    ("sense_vision", ("vision_cone_deg", "vision_m",
                                      "vision_facing_deg")),
                    ("sense_hearing", ("hearing_m", "hearing_wall_muffle")),
                    ("sense_ground", ("ground_disc_m",
                                      "ground_thickness_m", "ground_ring")),
                    ("sense_smell", ("smell", "smell_drift_m",
                                     "smell_wind")),
                    ("sense_light", ("light_sensitivity",
                                     "light_preference"))):
                layout.prop(props, sense)
                col = layout.column()
                col.enabled = getattr(props, sense)
                for name in fields:
                    col.prop(props, name)
            layout.label(text="Off = sense n/a; sliders kept.")

    CLASSES = (WeirdCritterProps, WEIRDCITTER_OT_build,
               WEIRDCITTER_OT_clear, WEIRDCITTER_OT_export_sidecar,
               WEIRDCITTER_PT_main, WEIRDCITTER_PT_body,
               WEIRDCITTER_PT_feel, WEIRDCITTER_PT_anim,
               WEIRDCITTER_PT_sensory)

    def register():
        for cls in CLASSES:
            bpy.utils.register_class(cls)
        bpy.types.Scene.weird_critter = PointerProperty(
            type=WeirdCritterProps)
        bpy.types.Scene.weird_critter_built = BoolProperty(default=False)

    def unregister():
        for cls in reversed(CLASSES):
            bpy.utils.unregister_class(cls)
        del bpy.types.Scene.weird_critter
        del bpy.types.Scene.weird_critter_built

    if __name__ == "__main__":
        register()
