# BioForge Weird Critter -- Blender add-on / script
# Bolt-on sibling to the five Weird addons. One addon for every critter,
# not 194 bespoke ones: pick a proof body plan (two unconnected spheres,
# pogo, template quadruped), poke plain-word sliders for body, feel and
# animation preview, export a sidecar JSON carrying the three parallel
# vectors (body / feel / animation / sensory) for the Godot bench and the game.
#
# v0.4.0: Growth behavior slider + per-part override (Advanced only) + trigger checkboxes (sun/water/
# food/fear/dark/touch) + direction (grow/shrink/creep-spread) +
# size caps/slow rate; bf_growth_* object tags. Vectors lib v1.3.0.
# v0.3.1: mortal Weird final cap after Friendly/Lively (bench
# 6c278e0 reconcile; spitball hand-made only). Vectors lib v1.2.1.
# v0.3.0: slider review + mortal layer (preset cards + Weird/Friendly/
# Lively dials on top, accordion advanced below; Smoothness label;
# Blink advanced/folded, n/a compound-eye; behavior vector; archetype
# presets; weirdness distance). Vectors lib v1.2.0.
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
    "version": (0, 4, 1),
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
ADDON_VERSION = "0.4.1"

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
# v1.2.0 (2026-12-18, slider review after 60 assignments): Ease UI
# label is Smoothness (field stays ease); Blink advanced/folded,
# default n/a for compound-eye/eyeless; Display animation field;
# behavior = 5th parallel vector (mobility rooted<->roaming, voice
# call rate/carry, social herd pull, curiosity approach-and-inspect);
# archetype presets set whole vectors; weirdness distance from Earth
# defaults suggests a tier. Schema stays /2, all additions additive
# with defaults so older /2 sidecars still read.
# v1.2.1 (2026-12-18): mortal Weird cap reconciled with bench 6c278e0
# -- final spitball cap AFTER Friendly/Lively too, so no dial combo
# suggests spitball (hand-made only).
# v1.3.0 (2026-12-18, Adam yes): Growth behavior field -- fungus
# creeps, critters grow/shrink. Growth slider 0 static..1 dramatic
# in behavior base + growth_spec (trigger tags sun/water/food/fear/
# dark/touch, direction grow/shrink/creep-spread, size caps, slow
# rate). Guardrails: slow, readable, reversible (trigger gone ->
# scale returns to 1), size caps, NEVER combat-stat scaling.
# Mortal layer: folds into Weird/Lively, no new macro dial.
# Per-part growth (Adam addendum): whole-body Growth is the default;
# named parts override via bf_anim roles (frog throat, hen crest,
# stag antler-garden, piper pipes, snail shell rings). Advanced/
# accordion only in panels; breedable per part.
# Creep-spread tendril geometry is the growth library's job
# (libraries/growth root-walk/colonization); this is the field shape
# that tells it when/how much. Schema stays /2, additive defaults.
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

BF_VECTORS_VERSION = "1.3.0"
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
              "eyestalk", "hose", "garden", "spring", "reference",
              "throat", "crest", "antler_garden", "belly", "claws",
              "pipes", "shell")

STATES = ("idle", "move", "hop", "attack", "hurt", "sleep")
PHASES = ("anticipation", "airborne", "landing", "settle")

# Body classes (assignments draft): T/P/S/G spelled out for sidecars.
BODY_CLASSES = ("template", "part_built", "soft", "generated")

# --- field ranges -------------------------------------------------------
# Animation vector, fixed order: the assigned 9, then the bench three.
ANIM_FIELDS = ("squash", "stretch", "anticipation", "lag", "wobble",
               "ease", "breathing", "lean", "blink",
               "bobble", "gait_tempo", "step_height",
               "twitch", "startle", "display")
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
                "twitch": 0.4, "startle": 0.4, "display": 0.3}

# Plain-word UI labels. Field names are schema; labels are for humans.
# Ease reads abstract in the panel (60-assignment review) -> Smoothness.
FIELD_LABELS = {"ease": "Smoothness", "gait_tempo": "Gait tempo (x)",
                "step_height": "Step height", "bobble": "Bobble (body travel)",
                "wobble": "Wobble (shape jiggle)",
                "lag": "Lag (follow-through)",
                "twitch": "Twitch (ear/nose flicks)",
                "startle": "Startle (freeze before bolt)",
                "display": "Display (show-off)",
                "blink": "Blink", "mobility": "Mobility (rooted to roaming)",
                "voice_rate": "Voice call rate",
                "voice_carry": "Voice carry",
                "social": "Social (herd pull)",
                "curiosity": "Curiosity (approach and inspect)"}
# Advanced/folded by default in panels: real fields, rarely poked.
ADVANCED_ANIM_FIELDS = ("blink", "display")

# Blink defaults n/a where there is nothing to blink with. Compound
# eyes do not blink; eyeless critters neither. Numeric blink on an
# older sidecar stays valid (schema compat) -- n/a is the default,
# not a ban.
EYE_TYPES = ("simple", "compound", "eyeless", "stalked")

def blink_default(eye_type):
    return NA if eye_type in ("compound", "eyeless") else DEFAULT_ANIM["blink"]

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



# --- behavior vector (5th parallel vector) -------------------------------
# Mobility rooted<->roaming is the flora/fauna dial: plant is
# stationary behavior, not a kingdom. Voice/social/curiosity only
# exist because assignments kept faking them (crow/hen/piper/owl
# calls, herd pull, approach-and-inspect vs regard's watch).
BEHAVIOR_FIELDS = ("mobility", "voice_rate", "voice_carry",
                   "social", "curiosity", "growth")
BEHAVIOR_RANGES = {f: (0.0, 1.0) for f in BEHAVIOR_FIELDS}
DEFAULT_BEHAVIOR = {"mobility": 0.5, "voice_rate": 0.3,
                    "voice_carry": 0.4, "social": 0.4, "curiosity": 0.4,
                    "growth": 0.1}

# Growth spec: the tags/shape beside the Growth slider. Trigger tags
# say what sets it off, direction says which way, caps+rate are the
# guardrails (slow, readable, reversible, size caps, and growth is
# body scale ONLY -- never combat-stat scaling).
GROWTH_TRIGGERS = ("sun", "water", "food", "fear", "dark", "touch")
GROWTH_DIRECTIONS = ("grow", "shrink", "creep-spread")
GROWTH_SCALE_CAPS = (0.5, 2.0)        # absolute min/max scale bounds
GROWTH_RATE_MAX_PER_MIN = 0.05        # slow: full swing takes minutes
DEFAULT_GROWTH_SPEC = {"triggers": [], "direction": "grow",
                       "min_scale": 0.7, "max_scale": 1.4,
                       "rate_per_min": 0.02}
GROWTH_GUARDRAILS = ("slow", "readable", "reversible", "size caps",
                     "never combat-stat scaling")
# Named parts that may override whole-body growth (bf_anim roles).
GROWTH_PART_ROLES = ("throat", "crest", "antler_garden", "tail",
                     "eyestalk", "eyestalks", "belly", "claws",
                     "pipes", "shell")


def _clamp_growth_fields(spec, flags, prefix, partial=False):
    """Clamp trigger/direction/caps/rate fields. Partial (per-part
    override) keeps only specified fields; unspecified inherit."""
    out = {}
    if not partial or "triggers" in spec:
        triggers = []
        for tag in spec.get("triggers") or []:
            if tag in GROWTH_TRIGGERS:
                if tag not in triggers:
                    triggers.append(tag)
            else:
                flags.append("%s trigger %r dropped (unknown)"
                             % (prefix, tag))
        out["triggers"] = triggers
    if not partial or "direction" in spec:
        direction = spec.get("direction", "grow")
        if direction not in GROWTH_DIRECTIONS:
            flags.append("%s direction %r -> grow" % (prefix, direction))
            direction = "grow"
        out["direction"] = direction
    lo_cap, hi_cap = GROWTH_SCALE_CAPS
    for field, default in (("min_scale", 0.7), ("max_scale", 1.4)):
        if partial and field not in spec:
            continue
        value = float(spec.get(field, default))
        clamped = _clamp(value, lo_cap, hi_cap)
        if clamped != value:
            flags.append("%s %s clamped %.3g -> %.3g"
                         % (prefix, field, value, clamped))
        out[field] = clamped
    if out.get("min_scale", 0.7) > 1.0:
        flags.append("%s min_scale -> 1 (caps bracket 1)" % prefix)
        out["min_scale"] = 1.0
    if out.get("max_scale", 1.4) < 1.0:
        flags.append("%s max_scale -> 1 (caps bracket 1)" % prefix)
        out["max_scale"] = 1.0
    if not partial or "rate_per_min" in spec:
        rate = float(spec.get("rate_per_min", 0.02))
        clamped = _clamp(rate, 0.0, GROWTH_RATE_MAX_PER_MIN)
        if clamped != rate:
            flags.append("%s rate_per_min clamped %.3g -> %.3g (slow)"
                         % (prefix, rate, clamped))
        out["rate_per_min"] = clamped
    return out


def clamp_growth_spec(spec):
    """Clamp a growth spec into guardrails. (spec, flags); unknown
    triggers dropped+flagged, caps forced to bracket scale 1.
    Per-part overrides (spec["parts"][role]) keep only specified
    fields and inherit the rest from whole-body at resolve time."""
    spec = spec or {}
    flags = []
    out = _clamp_growth_fields(spec, flags, "growth")
    parts = {}
    for role, override in (spec.get("parts") or {}).items():
        if role not in GROWTH_PART_ROLES:
            flags.append("growth part %r dropped (unknown role)" % (role,))
            continue
        override = override or {}
        clamped = _clamp_growth_fields(
            override, flags, "growth part %s" % role, partial=True)
        if "growth" in override:
            if is_na(override["growth"]):
                clamped["growth"] = NA
            else:
                value = float(override["growth"])
                clamped_growth = _clamp(value, 0.0, 1.0)
                if clamped_growth != value:
                    flags.append("growth part %s growth clamped %.3g"
                                 " -> %.3g" % (role, value, clamped_growth))
                clamped["growth"] = clamped_growth
        parts[role] = clamped
    out["parts"] = parts
    return out, flags


def effective_growth(behavior_base, growth_spec, part=None):
    """(growth value, effective spec, flags) for whole body or one
    named part. Part override fields win; unspecified inherit."""
    spec, flags = clamp_growth_spec(growth_spec)
    growth = (behavior_base or {}).get("growth",
                                       DEFAULT_BEHAVIOR["growth"])
    if part:
        override = (spec.get("parts") or {}).get(part) or {}
        if "growth" in override:
            growth = override["growth"]
        spec = {**spec, **{k: v for k, v in override.items()
                           if k != "growth"}}
    return growth, spec, flags


def cross_copy_growth_spec(growth_spec, target_roles=None):
    """Breeding/copy cross, breedable per part: overrides for parts
    the target body lacks drop + flag; the rest inherit as dealt."""
    spec, flags = clamp_growth_spec(growth_spec)
    if target_roles is not None:
        kept = {}
        for role, override in spec["parts"].items():
            if role in target_roles:
                kept[role] = override
            else:
                flags.append("growth part %s dropped (no such part)"
                             % role)
        spec["parts"] = kept
    return spec, flags


def resolve_growth(behavior_base, growth_spec, active_triggers=(),
                   minutes=1.0, current_scale=1.0, part=None):
    """One slow step of growth. Returns (scale, flags).

    Trigger present + growth>0: scale moves rate*growth per minute
    toward the direction cap (grow/creep-spread up, shrink down).
    No trigger (or growth 0): reversible -- scale eases back to 1.
    Creep-spread tendril geometry belongs to the growth library;
    here it shares the grow cap so spread stays readable+capped.
    Body scale only; combat stats never read this."""
    growth, spec, flags = effective_growth(behavior_base, growth_spec,
                                           part=part)
    if is_na(growth):
        return float(current_scale), flags + ["growth is n/a"]
    step = spec["rate_per_min"] * float(growth) * float(minutes)
    active = bool(set(active_triggers or ()) & set(spec["triggers"]))
    scale = float(current_scale)
    if active and step > 0:
        if spec["direction"] == "shrink":
            scale -= step
        else:  # grow / creep-spread
            scale += step
    elif scale != 1.0:  # reversible return, same slow rate
        step = max(step, spec["rate_per_min"] * float(minutes) * 0.5)
        scale += _clamp(1.0 - scale, -step, step)
    clamped = _clamp(scale, spec["min_scale"], spec["max_scale"])
    if clamped != scale:
        flags.append("growth scale capped %.3g -> %.3g"
                     % (scale, clamped))
    return clamped, flags


def clamp_behavior(values):
    """Clamp behavior vector into ranges. (clamped, flags); n/a stays."""
    out, flags = {}, []
    for field in BEHAVIOR_FIELDS:
        if field not in (values or {}):
            continue
        value = values[field]
        if is_na(value):
            out[field] = NA
            continue
        lo, hi = BEHAVIOR_RANGES[field]
        clamped = _clamp(float(value), lo, hi)
        if clamped != float(value):
            flags.append("%s clamped %.3g -> %.3g" % (field, value, clamped))
        out[field] = clamped
    return out, flags


def cross_copy_behavior(values):
    """Breeding/copy cross: behavior has no class bands, ranges clamp."""
    return clamp_behavior(values)


def resolve_behavior(base, overrides=None, state=None):
    """State overrides are deltas from base; NA state = absent."""
    overrides = overrides or {}
    state_delta = (overrides.get("states") or {}).get(state) if state else None
    if state and is_na(state_delta) and state in (overrides.get("states") or {}):
        return None, ["state %s is n/a for this critter" % state]
    resolved = {}
    for field in BEHAVIOR_FIELDS:
        value = (base or {}).get(field, DEFAULT_BEHAVIOR[field])
        if is_na(value):
            resolved[field] = NA
            continue
        total = float(value)
        if state_delta and field in state_delta \
                and not is_na(state_delta[field]):
            total += float(state_delta[field])
        resolved[field] = total
    return clamp_behavior(resolved)


# --- archetype presets: whole vectors at once, sliders fine-tune --------
ARCHETYPE_PRESETS = {
    "Ambusher": {
        "animation": {"squash": 0.15, "stretch": 0.35, "anticipation": 0.9,
                      "lag": 0.35, "wobble": 0.1, "ease": 0.9,
                      "breathing": 0.2, "lean": 0.35, "blink": 0.1,
                      "bobble": 0.05, "gait_tempo": 0.7, "step_height": 0.5,
                      "twitch": 0.2, "startle": 0.1, "display": 0.1},
        "sensory": {"regard": 0.9, "reaction_s": 0.12, "attention_s": 20.0,
                    "vision_cone_deg": 100.0, "vision_m": 25.0,
                    "vision_facing_deg": 0.0, "hearing_m": 14.0,
                    "ground_disc_m": 8.0, "smell": 0.5},
        "senses_on": {"vision": True, "hearing": True, "ground": True,
                      "smell": True, "light": True},
        "behavior": {"mobility": 0.25, "voice_rate": 0.05,
                     "voice_carry": 0.2, "social": 0.05, "curiosity": 0.2}},
    "Grazer": {
        "animation": {"squash": 0.25, "stretch": 0.2, "anticipation": 0.35,
                      "lag": 0.6, "wobble": 0.3, "ease": 0.65,
                      "breathing": 0.65, "lean": 0.35, "blink": 0.55,
                      "bobble": 0.3, "gait_tempo": 0.8, "step_height": 0.4,
                      "twitch": 0.5, "startle": 0.65, "display": 0.25},
        "sensory": {"regard": 0.3, "reaction_s": 0.35, "attention_s": 4.0,
                    "vision_cone_deg": 300.0, "vision_m": 14.0,
                    "vision_facing_deg": 90.0, "hearing_m": 12.0,
                    "ground_disc_m": 6.0, "smell": 0.8},
        "senses_on": {"vision": True, "hearing": True, "ground": True,
                      "smell": True, "light": True},
        "behavior": {"mobility": 0.55, "voice_rate": 0.35,
                     "voice_carry": 0.5, "social": 0.85, "curiosity": 0.3}},
    "Darting Prey": {
        "animation": {"squash": 0.5, "stretch": 0.6, "anticipation": 0.75,
                      "lag": 0.85, "wobble": 0.45, "ease": 0.85,
                      "breathing": 0.9, "lean": 0.65, "blink": 0.85,
                      "bobble": 0.55, "gait_tempo": 1.3, "step_height": 0.65,
                      "twitch": 0.9, "startle": 0.95, "display": 0.15},
        "sensory": {"regard": 0.55, "reaction_s": 0.08, "attention_s": 2.0,
                    "vision_cone_deg": 320.0, "vision_m": 16.0,
                    "vision_facing_deg": 90.0, "hearing_m": 18.0,
                    "ground_disc_m": 10.0, "smell": 0.6},
        "senses_on": {"vision": True, "hearing": True, "ground": True,
                      "smell": True, "light": True},
        "behavior": {"mobility": 0.8, "voice_rate": 0.5,
                     "voice_carry": 0.6, "social": 0.6, "curiosity": 0.45}},
    "Sentinel": {
        "animation": {"squash": 0.15, "stretch": 0.25, "anticipation": 0.5,
                      "lag": 0.45, "wobble": 0.2, "ease": 0.8,
                      "breathing": 0.45, "lean": 0.3, "blink": 0.4,
                      "bobble": 0.15, "gait_tempo": 0.85, "step_height": 0.45,
                      "twitch": 0.45, "startle": 0.5, "display": 0.7},
        "sensory": {"regard": 0.95, "reaction_s": 0.18, "attention_s": 30.0,
                    "vision_cone_deg": 240.0, "vision_m": 30.0,
                    "vision_facing_deg": 0.0, "hearing_m": 20.0,
                    "ground_disc_m": 7.0, "smell": 0.45},
        "senses_on": {"vision": True, "hearing": True, "ground": True,
                      "smell": True, "light": True},
        "behavior": {"mobility": 0.35, "voice_rate": 0.7,
                     "voice_carry": 0.9, "social": 0.75, "curiosity": 0.35}},
}
PRESET_NAMES = tuple(ARCHETYPE_PRESETS)


def apply_preset(sidecar, preset_name):
    """Set whole vectors from an archetype preset. Body class bands
    still clamp animation (flagged); body/feel/gait/parts untouched.
    Returns (sidecar, flags). Sliders fine-tune after."""
    if preset_name not in ARCHETYPE_PRESETS:
        raise ValueError("unknown archetype preset %r" % (preset_name,))
    preset = ARCHETYPE_PRESETS[preset_name]
    out = json.loads(json.dumps(sidecar))
    flags = []
    anim, anim_flags = clamp_anim(
        {**DEFAULT_ANIM, **preset["animation"]},
        out.get("body_class", "part_built"))
    flags += anim_flags
    out.setdefault("animation", {})["base"] = anim
    sensory, sensory_flags = clamp_sensory(
        {**DEFAULT_SENSORY, **preset["sensory"]})
    flags += sensory_flags
    out["sensory"] = {"base": sensory,
                      "senses_on": dict(preset["senses_on"]),
                      "overrides": (out.get("sensory") or {}).get(
                          "overrides") or {}}
    behavior, behavior_flags = clamp_behavior(
        {**DEFAULT_BEHAVIOR, **preset["behavior"]})
    flags += behavior_flags
    out["behavior"] = {"base": behavior,
                       "overrides": (out.get("behavior") or {}).get(
                           "overrides") or {},
                       "growth_spec": clamp_growth_spec(
                           (out.get("behavior") or {}).get(
                               "growth_spec"))[0]}
    out["archetype_preset"] = preset_name
    out["weirdness_distance"] = weirdness_distance(out)
    out["suggested_weirdness_tier"] = suggest_weirdness_tier(
        out["weirdness_distance"])
    out["flags"] = list(out.get("flags") or []) + flags
    return out, flags


# --- weirdness distance from Earth defaults ------------------------------
# Earth-normal is a point in vector space; distance from it is a
# number, so an Earth critter is intentional (near 0, anchor tier)
# and drift toward all-showpiece is caught in numbers, not vibes.
EARTH_ANIM = {"squash": 0.2, "stretch": 0.2, "anticipation": 0.4,
              "lag": 0.4, "wobble": 0.2, "ease": 0.6, "breathing": 0.5,
              "lean": 0.3, "blink": 0.5, "bobble": 0.25,
              "gait_tempo": 1.0, "step_height": 0.4, "twitch": 0.3,
              "startle": 0.45, "display": 0.25}
EARTH_SENSORY = {"regard": 0.3, "reaction_s": 0.3, "attention_s": 4.0,
                 "vision_cone_deg": 200.0, "vision_m": 12.0,
                 "vision_facing_deg": 45.0, "hearing_m": 10.0,
                 "hearing_wall_muffle": 0.5, "ground_disc_m": 2.0,
                 "ground_thickness_m": 0.3, "ground_ring": 0.3,
                 "smell": 0.4, "smell_drift_m": 8.0, "smell_wind": 0.5,
                 "light_sensitivity": 0.5, "light_preference": 0.0}
EARTH_BEHAVIOR = {"mobility": 0.65, "voice_rate": 0.35,
                  "voice_carry": 0.4, "social": 0.45, "curiosity": 0.4,
                  "growth": 0.05}


def _normalized_distance(values, earth, ranges):
    total, count = 0.0, 0
    for field, ref in earth.items():
        value = (values or {}).get(field, ref)
        if is_na(value):
            continue
        lo, hi = ranges[field]
        span = (hi - lo) or 1.0
        total += ((float(value) - ref) / span) ** 2
        count += 1
    return math.sqrt(total / count) if count else 0.0


def weirdness_distance(sidecar):
    """RMS normalized distance of animation+sensory+behavior vectors
    from Earth defaults, 0 = Earth-normal. Disabled senses and n/a
    fields do not count (absence is not weirdness by itself)."""
    anim = (sidecar.get("animation") or {}).get("base") or {}
    sensory = dict((sidecar.get("sensory") or {}).get("base") or {})
    senses_on = (sidecar.get("sensory") or {}).get("senses_on") or {}
    for sense, fields in SENSE_FIELDS.items():
        if senses_on.get(sense, True) is False:
            for field in fields:
                sensory[field] = NA
    behavior = (sidecar.get("behavior") or {}).get("base") or {}
    parts = [_normalized_distance(anim, EARTH_ANIM, ANIM_RANGES),
             _normalized_distance(sensory, EARTH_SENSORY, SENSORY_RANGES),
             _normalized_distance(behavior, EARTH_BEHAVIOR,
                                  BEHAVIOR_RANGES)]
    return round(math.sqrt(sum(d * d for d in parts) / len(parts)), 4)


def suggest_weirdness_tier(distance):
    """Budget tier suggested by distance. Suggestion only -- the
    assigned weirdness_tier (Adam/critter-guy judgement) wins."""
    if distance < 0.10:
        return "anchor"
    if distance < 0.20:
        return "ordinary"
    if distance < 0.30:
        return "showpiece"
    return "spitball"


# --- mortal layer: preset cards + 3 macro dials ------------------------
# Adam 2026-12-18: too complex for mortals; critter guy handles the
# toolset, mortals pick a card + Weird/Friendly/Lively. Everything
# else stays accordion-advanced. Card values from critter-guy draft
# (mortal-presets-DRAFT.json); unspecified fields fill from defaults
# so applying a card always writes FULL vectors. Voice in the draft
# splits into voice_rate + voice_carry.
MORTAL_PRESETS = {
    'greeter': {"label": 'Greeter', "example": 'Hello Frog', "blurb": 'Waves first, asks questions later.',
        "animation": {'squash': 0.55, 'anticipation': 0.7, 'lag': 0.75, 'wobble': 0.65, 'breathing': 0.65, 'blink': 0.8, 'bobble': 0.6, 'twitch': 0.7, 'startle': 0.35, 'display': 1.0},
        "sensory": {'regard': 1.0, 'reaction_s': 0.18, 'vision_cone_deg': 260, 'hearing_m': 14},
        "behavior": {'mobility': 0.55, 'social': 0.75, 'curiosity': 0.95, 'voice_rate': 1.0, 'voice_carry': 1.0}},
    'shy_prey': {"label": 'Shy Prey', "example": 'Burrow Mouse', "blurb": 'Freeze, then bolt.',
        "animation": {'squash': 0.3, 'stretch': 0.4, 'anticipation': 0.55, 'lag': 0.75, 'ease': 0.85, 'breathing': 0.85, 'blink': 0.75, 'bobble': 0.4, 'gait_tempo': 1.15, 'twitch': 0.9, 'startle': 0.9, 'display': 0.3},
        "sensory": {'regard': 0.3, 'reaction_s': 0.14, 'vision_cone_deg': 300, 'hearing_m': 11, 'ground_disc_m': 6, 'smell': 0.8},
        "behavior": {'mobility': 0.85, 'social': 0.7, 'curiosity': 0.6, 'voice_rate': 0.35, 'voice_carry': 0.415}},
    'grazer': {"label": 'Grazer', "example": 'Valley Goat', "blurb": 'Calm, social, nose-led.',
        "animation": {'squash': 0.18, 'stretch': 0.18, 'anticipation': 0.4, 'lag': 0.6, 'wobble': 0.25, 'ease': 0.6, 'breathing': 0.6, 'lean': 0.4, 'blink': 0.5, 'bobble': 0.25, 'gait_tempo': 0.85, 'twitch': 0.55, 'startle': 0.55, 'display': 0.4},
        "sensory": {'regard': 0.4, 'reaction_s': 0.35, 'vision_cone_deg': 300, 'ground_disc_m': 8, 'smell': 0.8},
        "behavior": {'mobility': 0.7, 'social': 0.85, 'curiosity': 0.55, 'voice_rate': 0.55, 'voice_carry': 0.595}},
    'ambusher': {"label": 'Ambusher', "example": 'Chitin-Stalker', "blurb": 'Stillness is the gait.',
        "animation": {'squash': 0.1, 'stretch': 0.25, 'anticipation': 0.9, 'lag': 0.55, 'wobble': 0.15, 'ease': 0.95, 'breathing': 0.3, 'lean': 0.35, 'blink': 0.1, 'bobble': 0.1, 'gait_tempo': 0.65, 'twitch': 0.25, 'startle': 0.1, 'display': 0.5},
        "sensory": {'regard': 0.95, 'reaction_s': 0.13, 'vision_cone_deg': 120, 'vision_m': 20, 'ground_disc_m': 11, 'smell': 0.7},
        "behavior": {'mobility': 0.35, 'social': 0.1, 'curiosity': 0.3, 'voice_rate': 0.2, 'voice_carry': 0.28}},
    'sentinel': {"label": 'Sentinel', "example": 'Meadowback', "blurb": 'Watches the whole meadow.',
        "animation": {'squash': 0.2, 'anticipation': 0.4, 'lag': 0.8, 'wobble': 0.45, 'ease': 0.65, 'breathing': 0.6, 'lean': 0.55, 'blink': 0.4, 'bobble': 0.4, 'gait_tempo': 0.8, 'twitch': 0.4, 'startle': 0.3, 'display': 0.6},
        "sensory": {'regard': 0.85, 'reaction_s': 0.4, 'attention_s': 12, 'vision_cone_deg': 280, 'ground_disc_m': 12, 'smell': 0.8},
        "behavior": {'mobility': 0.55, 'social': 0.65, 'curiosity': 0.45, 'voice_rate': 0.65, 'voice_carry': 0.685}},
    'show_off': {"label": 'Show-Off', "example": 'Pan Piper', "blurb": 'Lag parts performing.',
        "animation": {'squash': 0.3, 'stretch': 0.35, 'anticipation': 0.65, 'lag': 0.8, 'wobble': 0.5, 'ease': 0.85, 'breathing': 0.55, 'lean': 0.65, 'blink': 0.6, 'bobble': 0.55, 'twitch': 0.65, 'startle': 0.3, 'display': 1.0},
        "sensory": {'regard': 0.9, 'reaction_s': 0.22, 'vision_cone_deg': 220, 'hearing_m': 16},
        "behavior": {'mobility': 0.8, 'social': 0.65, 'curiosity': 0.85, 'voice_rate': 0.95, 'voice_carry': 0.955}},
    'sleepy_giant': {"label": 'Sleepy Giant', "example": 'Deep Reef', "blurb": 'Huge, slow, unbothered.',
        "animation": {'squash': 0.25, 'stretch': 0.15, 'anticipation': 0.4, 'lag': 0.85, 'wobble': 0.45, 'ease': 0.75, 'breathing': 0.6, 'lean': 0.5, 'blink': 0.3, 'bobble': 0.35, 'gait_tempo': 0.6, 'twitch': 0.3, 'startle': 0.25, 'display': 0.6},
        "sensory": {'regard': 0.5, 'reaction_s': 0.7, 'attention_s': 10, 'ground_disc_m': 14, 'smell': 0.85},
        "behavior": {'mobility': 0.3, 'social': 0.4, 'curiosity': 0.35, 'voice_rate': 0.3, 'voice_carry': 0.37}},
    'darting_pest': {"label": 'Darting Pest', "example": 'Pond Skater', "blurb": 'Small, everywhere at once.',
        "animation": {'squash': 0.3, 'stretch': 0.5, 'anticipation': 0.7, 'lag': 0.8, 'wobble': 0.45, 'ease': 0.9, 'breathing': 0.55, 'lean': 0.75, 'blink': 0.3, 'bobble': 0.55, 'gait_tempo': 1.3, 'twitch': 0.8, 'startle': 0.8, 'display': 0.45},
        "sensory": {'regard': 0.45, 'reaction_s': 0.1, 'vision_cone_deg': 320, 'ground_disc_m': 8, 'smell': 0.6},
        "behavior": {'mobility': 0.9, 'social': 0.55, 'curiosity': 0.65, 'voice_rate': 0.25, 'voice_carry': 0.325}},
}
MORTAL_PRESET_NAMES = tuple(MORTAL_PRESETS)
MORTAL_DIALS = ("weird", "friendly", "lively")

def _dial_clamp_all(out):
    flags = []
    anim, f = clamp_anim(out["animation"]["base"], out.get("body_class", "part_built"))
    out["animation"]["base"] = anim; flags += f
    sensory, f = clamp_sensory(out["sensory"]["base"])
    out["sensory"]["base"] = sensory; flags += f
    behavior, f = clamp_behavior(out["behavior"]["base"])
    out["behavior"]["base"] = behavior; flags += f
    return flags


def _cap_below_spitball(out, weird, flags):
    """Scale vectors back toward Earth until suggested tier is not
    spitball. Spitball is hand-made only, never a dial position."""
    capped = False
    for _ in range(8):
        if not (weird > 0.5 and suggest_weirdness_tier(
                weirdness_distance(out)) == "spitball"):
            break
        for base, earth in ((out["animation"]["base"], EARTH_ANIM),
                            (out["sensory"]["base"], EARTH_SENSORY),
                            (out["behavior"]["base"], EARTH_BEHAVIOR)):
            for field, ref in earth.items():
                if field in base and not is_na(base[field]):
                    base[field] = ref + (float(base[field]) - ref) * 0.8
        flags += _dial_clamp_all(out)
        capped = True
    flag = "weird dial capped below spitball (hand-made only)"
    if capped and flag not in flags:
        flags.append(flag)
    return flags


def apply_mortal_preset(sidecar, preset_name, weird=0.5, friendly=0.5,
                        lively=0.5):
    """Mortal layer: preset card + 3 macro dials (each 0..1, 0.5 =
    card as dealt). Weird interpolates vectors Earth<->card and
    beyond toward showpiece (spitball is never a dial position: the
    extrapolation is scaled back if it would suggest spitball).
    Friendly: regard/curiosity/social/voice/display up, startle down.
    Lively: tempo/twitch/bobble/breathing/growth up, reaction quicker.
    Growth folds into Weird/Lively; no new macro dial.
    Writes full vectors; accordion sliders fine-tune after.
    Returns (sidecar, flags)."""
    if preset_name not in MORTAL_PRESETS:
        raise ValueError("unknown mortal preset %r" % (preset_name,))
    for name, dial in (("weird", weird), ("friendly", friendly),
                       ("lively", lively)):
        if not 0.0 <= dial <= 1.0:
            raise ValueError("%s dial %r outside 0..1" % (name, dial))
    card = MORTAL_PRESETS[preset_name]
    out = json.loads(json.dumps(sidecar))
    out.setdefault("animation", {})["base"] = {
        **DEFAULT_ANIM, **card["animation"]}
    out["sensory"] = {"base": {**DEFAULT_SENSORY, **card["sensory"]},
                      "senses_on": dict(DEFAULT_SENSES_ON),
                      "overrides": (out.get("sensory") or {}).get(
                          "overrides") or {}}
    out["behavior"] = {"base": {**DEFAULT_BEHAVIOR, **card["behavior"]},
                       "overrides": (out.get("behavior") or {}).get(
                           "overrides") or {},
                       "growth_spec": clamp_growth_spec(
                           (out.get("behavior") or {}).get(
                               "growth_spec"))[0]}
    # Weird dial: factor 0 at Earth, 1 at card, up to 2 extrapolated.
    factor = weird * 2.0
    for base, earth in ((out["animation"]["base"], EARTH_ANIM),
                        (out["sensory"]["base"], EARTH_SENSORY),
                        (out["behavior"]["base"], EARTH_BEHAVIOR)):
        for field, ref in earth.items():
            if field in base and not is_na(base[field]):
                base[field] = ref + (float(base[field]) - ref) * factor
    flags = _dial_clamp_all(out)
    # Spitball is hand-made only: scale extrapolation back if needed.
    flags = _cap_below_spitball(out, weird, flags)
    # Friendly dial.
    d = friendly - 0.5
    if d:
        out["sensory"]["base"]["regard"] += 0.6 * d
        beh = out["behavior"]["base"]
        beh["curiosity"] += 0.6 * d
        beh["social"] += 0.5 * d
        beh["voice_rate"] += 0.5 * d
        beh["voice_carry"] += 0.4 * d
        out["animation"]["base"]["display"] += 0.3 * d
        out["animation"]["base"]["startle"] -= 0.6 * d
    # Lively dial.
    d = lively - 0.5
    if d:
        anim = out["animation"]["base"]
        anim["gait_tempo"] *= (1.0 + 0.9 * d)
        anim["twitch"] += 0.5 * d
        anim["bobble"] += 0.4 * d
        anim["breathing"] += 0.35 * d
        # Growth folds into Lively (no new mortal dial): livelier
        # critters swell/creep more; Weird already moves it via the
        # Earth<->card interpolation above.
        out["behavior"]["base"]["growth"] += 0.3 * d
        out["sensory"]["base"]["reaction_s"] *= (1.0 - 0.45 * d)
    flags += _dial_clamp_all(out)
    # Final spitball cap AFTER friendly/lively too (bench 6c278e0):
    # those dials can push distance back over the line, and the rule
    # is spitball is never a dial position, at any dial combo.
    flags = _cap_below_spitball(out, weird, flags)
    out["mortal"] = {"preset": preset_name, "weird": weird,
                     "friendly": friendly, "lively": lively}
    out["weirdness_distance"] = weirdness_distance(out)
    out["suggested_weirdness_tier"] = suggest_weirdness_tier(
        out["weirdness_distance"])
    out["flags"] = list(out.get("flags") or []) + flags
    return out, flags


def make_sidecar(critter_id, body_class, body, feel, anim_base,
                 overrides=None, parts=None, gait="", sensory=None,
                 senses_on=None, sensory_overrides=None,
                 weirdness_tier=None, verdict="", behavior=None,
                 behavior_overrides=None, eye_type="simple",
                 growth_spec=None):
    """Assemble a sidecar dict. Size in meters is required."""
    if body_class not in BODY_CLASSES:
        raise ValueError("unknown body class %r" % (body_class,))
    if not body or is_na(body.get("size_m")):
        raise ValueError("size_m is required in every sidecar")
    if eye_type not in EYE_TYPES:
        raise ValueError("unknown eye type %r" % (eye_type,))
    anim_in = {**DEFAULT_ANIM, **(anim_base or {})}
    if "blink" not in (anim_base or {}):
        anim_in["blink"] = blink_default(eye_type)
    anim, flags = clamp_anim(anim_in, body_class)
    behavior_base, behavior_flags = clamp_behavior(
        {**DEFAULT_BEHAVIOR, **(behavior or {})})
    growth_spec_clamped, growth_flags = clamp_growth_spec(growth_spec)
    behavior_flags = behavior_flags + growth_flags
    sensory_base, sensory_flags = clamp_sensory(
        {**DEFAULT_SENSORY, **(sensory or {})})
    flags = flags + sensory_flags + behavior_flags
    if weirdness_tier is not None and weirdness_tier not in WEIRDNESS_TIERS:
        raise ValueError("unknown weirdness tier %r" % (weirdness_tier,))
    sidecar = {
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
        "behavior": {"base": behavior_base,
                     "overrides": behavior_overrides or {},
                     "growth_spec": growth_spec_clamped},
        "eye_type": eye_type,
        "weirdness_tier": weirdness_tier,
        "verdict": verdict,
        "parts": parts or [],
        "flags": flags,
    }
    sidecar["weirdness_distance"] = weirdness_distance(sidecar)
    sidecar["suggested_weirdness_tier"] = suggest_weirdness_tier(
        sidecar["weirdness_distance"])
    return sidecar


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
    behavior = (sidecar.get("behavior") or {}).get("base") or {}
    for field, value in behavior.items():
        if field not in BEHAVIOR_FIELDS:
            problems.append("unknown behavior field %r" % field)
        elif not is_na(value):
            lo, hi = BEHAVIOR_RANGES[field]
            if not lo <= value <= hi:
                problems.append("%s %r outside %s..%s" % (field, value, lo, hi))
    growth_spec = (sidecar.get("behavior") or {}).get("growth_spec")
    if growth_spec is not None:
        for tag in growth_spec.get("triggers") or []:
            if tag not in GROWTH_TRIGGERS:
                problems.append("unknown growth trigger %r" % tag)
        if growth_spec.get("direction", "grow") not in GROWTH_DIRECTIONS:
            problems.append("unknown growth direction %r"
                            % growth_spec.get("direction"))
        lo_cap, hi_cap = GROWTH_SCALE_CAPS
        min_s = growth_spec.get("min_scale", 0.7)
        max_s = growth_spec.get("max_scale", 1.4)
        if not lo_cap <= min_s <= 1.0:
            problems.append("growth min_scale %r outside %s..1"
                            % (min_s, lo_cap))
        if not 1.0 <= max_s <= hi_cap:
            problems.append("growth max_scale %r outside 1..%s"
                            % (max_s, hi_cap))
        rate = growth_spec.get("rate_per_min", 0.02)
        if not 0.0 <= rate <= GROWTH_RATE_MAX_PER_MIN:
            problems.append("growth rate_per_min %r outside 0..%s (slow)"
                            % (rate, GROWTH_RATE_MAX_PER_MIN))
        for role, override in (growth_spec.get("parts") or {}).items():
            if role not in GROWTH_PART_ROLES:
                problems.append("unknown growth part role %r" % role)
                continue
            override = override or {}
            if "growth" in override and not is_na(override["growth"]) \
                    and not 0.0 <= override["growth"] <= 1.0:
                problems.append("growth part %s growth %r outside 0..1"
                                % (role, override["growth"]))
            for tag in override.get("triggers") or []:
                if tag not in GROWTH_TRIGGERS:
                    problems.append("growth part %s unknown trigger %r"
                                    % (role, tag))
            if override.get("direction", "grow") not in GROWTH_DIRECTIONS:
                problems.append("growth part %s unknown direction %r"
                                % (role, override.get("direction")))
    if sidecar.get("eye_type") is not None \
            and sidecar.get("eye_type") not in EYE_TYPES:
        problems.append("unknown eye_type %r" % sidecar.get("eye_type"))
    dist = sidecar.get("weirdness_distance")
    if dist is not None and not (isinstance(dist, (int, float))
                                 and 0.0 <= dist <= 1.0):
        problems.append("weirdness_distance %r outside 0..1" % dist)
    sugg = sidecar.get("suggested_weirdness_tier")
    if sugg is not None and sugg not in WEIRDNESS_TIERS:
        problems.append("unknown suggested_weirdness_tier %r" % sugg)
    mortal = sidecar.get("mortal") or {}
    if mortal:
        if mortal.get("preset") not in MORTAL_PRESETS:
            problems.append("unknown mortal preset %r" % mortal.get("preset"))
        for dial in MORTAL_DIALS:
            value = mortal.get(dial)
            if value is not None and not 0.0 <= value <= 1.0:
                problems.append("mortal %s dial %r outside 0..1" % (dial, value))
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
    if sidecar.get("schema") == SCHEMA and "behavior" in sidecar \
            and "display" in ((sidecar.get("animation") or {})
                              .get("base") or {}) \
            and "growth" in ((sidecar.get("behavior") or {})
                             .get("base") or {}) \
            and "growth_spec" in (sidecar.get("behavior") or {}):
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
    anim.setdefault("display", DEFAULT_ANIM["display"])
    behavior = out.setdefault(
        "behavior", {"base": dict(DEFAULT_BEHAVIOR), "overrides": {}})
    behavior.setdefault("base", {}).setdefault(
        "growth", DEFAULT_BEHAVIOR["growth"])
    behavior.setdefault("growth_spec",
                        clamp_growth_spec(None)[0])
    out.setdefault("eye_type", "simple")
    out["weirdness_distance"] = weirdness_distance(out)
    out["suggested_weirdness_tier"] = suggest_weirdness_tier(
        out["weirdness_distance"])
    out["schema"] = SCHEMA
    out["vectors_version"] = BF_VECTORS_VERSION
    out["flags"] = list(out.get("flags") or []) + [
        "upgraded sidecar: additive defaults added (sensory/behavior/display/growth)"]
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
                "gait": "bobble-drift", "size_m": 0.6,
                "growth": {"value": 0.35, "triggers": ["sun"],
                           "direction": "grow"}},
    "pogo": {"label": "Pogo", "body_class": "part_built",
             "gait": "boing", "size_m": 0.9,
             "sensory": {"regard": 0.5, "vision_cone_deg": 140.0,
                         "twitch": 0.8, "startle": 0.7},
             "growth": {"value": 0.15, "triggers": ["touch"],
                        "direction": "shrink"}},
    "quadruped": {"label": "Template Quadruped", "body_class": "template",
                  "gait": "graze-step", "size_m": 1.1,
                  "sensory": {"regard": 0.35, "vision_cone_deg": 280.0,
                              "vision_facing_deg": 90.0, "smell": 0.8,
                              "ground_disc_m": 8.0, "twitch": 0.45,
                              "startle": 0.55},
                  "growth": {"value": 0.1, "triggers": ["food"],
                             "direction": "grow",
                             "parts": {"tail": {"growth": 0.5}}}},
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
    "twitch": 0.5, "startle": 0.6, "display": 0.4,
    "eye_type": "simple",
    # behavior vector (5th parallel): mobility rooted<->roaming etc.
    "mobility": 0.5, "voice_rate": 0.3, "voice_carry": 0.4,
    "social": 0.4, "curiosity": 0.4, "growth": 0.1,
    # growth spec: trigger checkboxes + direction + guardrail caps
    "growth_direction": "grow",
    "growth_sun": False, "growth_water": False, "growth_food": False,
    "growth_fear": False, "growth_dark": False, "growth_touch": False,
    "growth_min_scale": 0.7, "growth_max_scale": 1.4,
    "growth_rate_per_min": 0.02,
    # per-part growth override (Advanced accordion only)
    "part_growth_on": False, "part_growth_role": "tail",
    "part_growth": 0.6, "part_growth_direction": "inherit",
    # mortal layer: preset card + 3 macro dials (0.5 = card as dealt)
    "mortal_preset": "greeter", "dial_weird": 0.5,
    "dial_friendly": 0.5, "dial_lively": 0.5,
    "archetype": "Grazer",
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
    "show_silhouette": False,  # v0.4.1: reference defaults OFF, never exports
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
    if p["eye_type"] in ("compound", "eyeless"):
        anim["blink"] = None  # nothing to blink with: n/a, not 0
    sensory_base, senses_on = sensory_for(params)
    behavior = {f: float(p[f]) for f in BEHAVIOR_FIELDS}
    growth_flavor = KINDS[p["kind"]].get("growth") or {}
    if "growth" not in params and "value" in growth_flavor:
        behavior["growth"] = float(growth_flavor["value"])
    triggers = [t for t in GROWTH_TRIGGERS if p.get("growth_" + t)]
    if not triggers and not any("growth_" + t in params
                                for t in GROWTH_TRIGGERS):
        triggers = list(growth_flavor.get("triggers") or [])
    direction = p["growth_direction"]
    if "growth_direction" not in params and growth_flavor.get("direction"):
        direction = growth_flavor["direction"]
    parts_override = {}
    if p.get("part_growth_on"):
        override = {"growth": float(p["part_growth"])}
        if p.get("part_growth_direction") not in (None, "inherit"):
            override["direction"] = p["part_growth_direction"]
        parts_override[p["part_growth_role"]] = override
    elif not any(k.startswith("part_growth") for k in params):
        parts_override = dict(growth_flavor.get("parts") or {})
    growth_spec = {"triggers": triggers, "direction": direction,
                   "parts": parts_override,
                   "min_scale": float(p["growth_min_scale"]),
                   "max_scale": float(p["growth_max_scale"]),
                   "rate_per_min": float(p["growth_rate_per_min"])}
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
        sensory=sensory_base, senses_on=senses_on, behavior=behavior,
        eye_type=p["eye_type"], growth_spec=growth_spec)


def apply_mortal_to_params(params, preset=None, weird=None,
                           friendly=None, lively=None):
    """Mortal layer in param space: card + 3 dials -> slider params.
    Returns new params dict; accordion sliders then fine-tune."""
    p = {**DEFAULT_PARAMS, **params}
    preset = preset or p["mortal_preset"]
    weird = p["dial_weird"] if weird is None else weird
    friendly = p["dial_friendly"] if friendly is None else friendly
    lively = p["dial_lively"] if lively is None else lively
    sidecar, _flags = apply_mortal_preset(
        sidecar_for(p), preset, weird, friendly, lively)
    out = dict(p)
    for field, value in sidecar["animation"]["base"].items():
        if value is not None:
            out[field] = value
    for field, value in sidecar["sensory"]["base"].items():
        if value is not None:
            out[field] = value
    for field, value in sidecar["behavior"]["base"].items():
        if value is not None:
            out[field] = value
    out.update({"mortal_preset": preset, "dial_weird": weird,
                "dial_friendly": friendly, "dial_lively": lively})
    return out


def apply_archetype_to_params(params, archetype=None):
    """Archetype preset (whole vectors) in param space."""
    p = {**DEFAULT_PARAMS, **params}
    archetype = archetype or p["archetype"]
    sidecar, _flags = apply_preset(sidecar_for(p), archetype)
    out = dict(p)
    for section in ("animation", "sensory", "behavior"):
        for field, value in sidecar[section]["base"].items():
            if value is not None:
                out[field] = value
    out["archetype"] = archetype
    return out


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
    display_flare = 1.0 + resolved.get("display", 0.0) * 0.12 \
        * max(0.0, math.sin(cycle * 0.5))
    return {"z_lift": bobble * (1.0 - freeze), "z_scale": z_scale,
            "display_flare": display_flare,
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
        ease: FloatProperty(name="Smoothness", default=0.7, min=0.0, max=1.0,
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
        display: FloatProperty(name="Display (show-off)", default=0.4,
                               min=0.0, max=1.0, update=_pose)
        eye_type: EnumProperty(
            name="Eye type",
            items=[(t, t.capitalize(), "") for t in EYE_TYPES],
            default="simple", update=_pose)
        # behavior vector
        mobility: FloatProperty(name="Mobility (rooted to roaming)",
                                default=0.5, min=0.0, max=1.0)
        voice_rate: FloatProperty(name="Voice call rate", default=0.3,
                                  min=0.0, max=1.0)
        voice_carry: FloatProperty(name="Voice carry", default=0.4,
                                   min=0.0, max=1.0)
        social: FloatProperty(name="Social (herd pull)", default=0.4,
                              min=0.0, max=1.0)
        curiosity: FloatProperty(name="Curiosity (approach and inspect)",
                                 default=0.4, min=0.0, max=1.0)
        growth: FloatProperty(
            name="Growth (grow/shrink/creep)", default=0.1,
            min=0.0, max=1.0)
        growth_direction: EnumProperty(
            name="Growth direction",
            items=[("grow", "Grow", ""), ("shrink", "Shrink", ""),
                   ("creep-spread", "Creep-spread", "")],
            default="grow")
        growth_sun: BoolProperty(name="Sun", default=False)
        growth_water: BoolProperty(name="Water", default=False)
        growth_food: BoolProperty(name="Food", default=False)
        growth_fear: BoolProperty(name="Fear", default=False)
        growth_dark: BoolProperty(name="Dark", default=False)
        growth_touch: BoolProperty(name="Touch", default=False)
        growth_min_scale: FloatProperty(
            name="Growth smallest (x size)", default=0.7,
            min=0.5, max=1.0)
        growth_max_scale: FloatProperty(
            name="Growth biggest (x size)", default=1.4,
            min=1.0, max=2.0)
        growth_rate_per_min: FloatProperty(
            name="Growth speed (per minute, slow)", default=0.02,
            min=0.0, max=0.05)
        # per-part growth override: Advanced accordion only
        part_growth_on: BoolProperty(
            name="Per-part growth override", default=False)
        part_growth_role: EnumProperty(
            name="Growth part",
            items=[(r, r.replace("_", "-").capitalize(), "")
                   for r in GROWTH_PART_ROLES],
            default="tail")
        part_growth: FloatProperty(
            name="Part growth", default=0.6, min=0.0, max=1.0)
        part_growth_direction: EnumProperty(
            name="Part growth direction",
            items=[("inherit", "Inherit whole-body", ""),
                   ("grow", "Grow", ""), ("shrink", "Shrink", ""),
                   ("creep-spread", "Creep-spread", "")],
            default="inherit")
        # mortal layer + archetype presets
        mortal_preset: EnumProperty(
            name="Preset card",
            items=[(k, v["label"] + " (" + v["example"] + ")", v["blurb"])
                   for k, v in MORTAL_PRESETS.items()],
            default="greeter")
        dial_weird: FloatProperty(name="Weird", default=0.5, min=0.0,
                                  max=1.0)
        dial_friendly: FloatProperty(name="Friendly", default=0.5,
                                     min=0.0, max=1.0)
        dial_lively: FloatProperty(name="Lively", default=0.5, min=0.0,
                                   max=1.0)
        archetype: EnumProperty(
            name="Archetype preset",
            items=[(name, name, "") for name in PRESET_NAMES],
            default="Grazer")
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
        show_silhouette: BoolProperty(
            name="Human silhouette 1.7 m (never exports)",
            default=False, update=_rebuild)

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
            obj["bf_growth"] = float(
                props.part_growth
                if props.part_growth_on
                and part["bf_anim"] == props.part_growth_role
                else props.growth)
            obj["bf_growth_direction"] = props.growth_direction
            obj["bf_growth_triggers"] = ",".join(
                t for t in GROWTH_TRIGGERS
                if getattr(props, "growth_" + t))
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
                # Viewport ruler only: render-hidden always, so glTF
                # export (Renderable Objects) excludes it even when
                # toggled on for a scale check (Adam, 2026-12-18).
                obj.hide_render = True
                obj["bf_export"] = False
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

    def _write_params(props, params):
        for key, value in params.items():
            if key in DEFAULT_PARAMS and hasattr(props, key):
                try:
                    setattr(props, key, value)
                except Exception:
                    pass

    class WEIRDCITTER_OT_apply_mortal(bpy.types.Operator):
        bl_idname = "weird_critter.apply_mortal"
        bl_label = "Apply Preset Card + Dials"

        def execute(self, context):
            props = context.scene.weird_critter
            _write_params(props, apply_mortal_to_params(
                params_from_props(props)))
            apply_pose(context)
            card = MORTAL_PRESETS[props.mortal_preset]
            self.report({"INFO"}, "%s card applied; fine-tune below"
                        % card["label"])
            return {"FINISHED"}

    class WEIRDCITTER_OT_apply_archetype(bpy.types.Operator):
        bl_idname = "weird_critter.apply_archetype"
        bl_label = "Apply Archetype Preset"

        def execute(self, context):
            props = context.scene.weird_critter
            _write_params(props, apply_archetype_to_params(
                params_from_props(props)))
            apply_pose(context)
            self.report({"INFO"}, "%s preset applied" % props.archetype)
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
            layout.label(text="Mortal layer: card + 3 dials")
            layout.prop(props, "mortal_preset")
            for name in ("dial_weird", "dial_friendly", "dial_lively"):
                layout.prop(props, name)
            layout.operator("weird_critter.apply_mortal")
            sidecar = sidecar_for(params_from_props(props))
            layout.label(text="Weirdness %.2f (%s suggested)"
                         % (sidecar["weirdness_distance"],
                            sidecar["suggested_weirdness_tier"]))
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
                if name in ADVANCED_ANIM_FIELDS:
                    continue  # folded in Advanced, below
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

    class WEIRDCITTER_PT_behavior(_Panel):
        bl_idname = "WEIRDCITTER_PT_behavior"
        bl_label = "Behavior"
        bl_parent_id = "WEIRDCITTER_PT_main"

        def draw(self, context):
            layout, props = self.layout, context.scene.weird_critter
            for name in BEHAVIOR_FIELDS:
                layout.prop(props, name)
            layout.label(text="Growth triggers (what sets it off):")
            row = layout.row(align=True)
            for tag in GROWTH_TRIGGERS:
                row.prop(props, "growth_" + tag, toggle=True)
            layout.prop(props, "growth_direction")
            layout.prop(props, "growth_min_scale")
            layout.prop(props, "growth_max_scale")
            layout.prop(props, "growth_rate_per_min")
            layout.label(text="Slow, reversible, capped. Never combat.")
            layout.prop(props, "archetype")
            layout.operator("weird_critter.apply_archetype")

    class WEIRDCITTER_PT_advanced(_Panel):
        bl_idname = "WEIRDCITTER_PT_advanced"
        bl_label = "Advanced"
        bl_parent_id = "WEIRDCITTER_PT_main"
        bl_options = {"DEFAULT_CLOSED"}  # accordion: folded by default

        def draw(self, context):
            layout, props = self.layout, context.scene.weird_critter
            layout.prop(props, "eye_type")
            if props.eye_type in ("compound", "eyeless"):
                layout.label(text="Blink: n/a (%s eyes)" % props.eye_type)
            else:
                layout.prop(props, "blink")
            layout.prop(props, "display")
            # Per-part growth lives here only (accordion advanced):
            # whole-body Growth is the default, named part overrides.
            layout.prop(props, "part_growth_on")
            col = layout.column()
            col.enabled = props.part_growth_on
            col.prop(props, "part_growth_role")
            col.prop(props, "part_growth")
            col.prop(props, "part_growth_direction")
            layout.label(text="Throat/crest/garden/tail/eyestalks/"
                              "belly/claws/pipes/shell.")

    CLASSES = (WeirdCritterProps, WEIRDCITTER_OT_build,
               WEIRDCITTER_OT_clear, WEIRDCITTER_OT_export_sidecar,
               WEIRDCITTER_PT_main, WEIRDCITTER_PT_body,
               WEIRDCITTER_PT_feel, WEIRDCITTER_PT_anim,
               WEIRDCITTER_PT_sensory, WEIRDCITTER_PT_behavior,
               WEIRDCITTER_PT_advanced,
               WEIRDCITTER_OT_apply_mortal,
               WEIRDCITTER_OT_apply_archetype)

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
