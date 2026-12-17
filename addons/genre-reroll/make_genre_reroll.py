# make_genre_reroll.py -- BioForge Genre Reroll, a theming bolt-on.
#
# This file is BOTH a Blender add-on (install the .zip, enable it, then
# press N in the 3D Viewport -> "Genre Reroll" tab) and a plain script
# (Scripting workspace -> Open -> Run Script registers the same panel).
#
# v0.4.0 -- feel coverage: all 13 canonical feels theme (slippery,
#   sticky, crunchy, pokey, stinky, drippy join the original seven;
#   ouchy->pokey alias parity; glossy canonical, glossy-hard alias).
#   Effect-family stinky/drippy get colour/material cue only here --
#   Blender tags, Godot feel_office performs particles. Reroll
#   before bake. Object-level bf_feel is truth; unused materials
#   never count.
#
# v0.3.0 -- tagged-object counting only (Adam, 2026-12-17 retrofit):
#   * A component counts ONLY when a scene OBJECT carries bf_component
#     / bf_feel / bf_recipe (bf_material legacy alias). Name-tag-only
#     objects ("Thing [petal]") and material-tag-only materials no
#     longer count, unused materials in bpy.data are ignored, and a
#     tagged material on an untagged object is not themed.
#   * Theming follows the tagged object: materials themed are exactly
#     those used by tagged objects; baked attributes recolor only on
#     tagged mesh objects. scan_feels object counts are tagged-object
#     counts (not just baked-attribute objects).
#   * Reference objects (bf_component reference/human/grid, or
#     bf_recipe reference -- scale humans, grids, root empties) are
#     excluded from counts and theming.
#   * Undefined components (tagged component that is not a known role,
#     feel or defined component) get a sensible feel from the same
#     keyword heuristic as the canonical materials library
#     (bf_feel_for) and are listed in the panel, status and scan notes.
#   * Horror value floor lowered (soft/hard especially; glow stays
#     hot) so Horror reads dark, not light grey.
#
# v0.2.0 -- FEEL categories + baked-attribute recolor (Adam, 2026-12-17:
# "What about more basic... 'glorpy' or 'liquid' or something tougher,
# like 'sinewy' or 'chewy'"). The eleven recipe roles still tag the
# pieces, but genres now think in FEELS (13 canonical, FEELS.md),
# so a new model part
# slots into a feel instead of needing new plumbing:
#
#   glorpy / liquid    resin, membrane     wet, glossy, translucent
#   sinewy / chewy     vine, skin          matte-tough, fibrous
#   barky / crusty     bark                rough, dry, dark ground
#   glossy-hard        carapace            shell, clearcoat
#   soft / fuzzy       moss, leaf, petal   matte plant softness
#   glow               vein                the lifeblood light
#   hard               bone, thorn         pale, satin, structural
#
# Pieces may also be tagged directly with a feel word ("glorpy",
# "chewy", "crusty", "fuzzy", "liquid"...) in bf_component / name tag.
#
# What it does, and ONLY what it does (feature-creep guard):
#   * Finds the tagged components already in your scene (same tag
#     contract as the Weird addons / materials library), groups them
#     by feel, and the panel shows ONLY the feels present, each with
#     a lock.
#   * Pretty / Horror / Grotesque re-theme those feels from a seed:
#     one base hue, a harmony, per-feel saturation / value / gloss /
#     glow / subsurface ranges. Same genre + seed = same theme.
#   * Genre definitions are JSON, materials-folder style: drop
#     genre-pretty.json (or genres/pretty.json) into the folder set
#     in the panel / add-on preferences, else ~/BioForge Materials,
#     else the embedded defaults. Partial JSON merges over embedded;
#     bad JSON is reported and ignored, never fatal. "Write Sample
#     Genre JSONs" drops editable copies of the embedded genres.
#   * Reroll = fresh seed, same genre. Genre buttons keep the seed.
#     Back / Forward walk history (locks included). Seed is copyable
#     text ("horror-48151623"), stored on the scene.
#
# Baked-attribute recolor (the v0.1 cap, lifted):
#   * Colour baked into vertex attributes (iris Col dark-rim/green-
#     core, vein_glow, petal/membrane veins) is REMAPPED, not stomped:
#     hue is pulled toward the feel's theme hue in proportion to how
#     saturated the baked colour is (grey/dark rim stays dark),
#     saturation and value scale by the genre's per-feel factors.
#   * vein_glow / *glow* / *emission* attributes always take the
#     GLOW feel, whatever the object is tagged -- that is how iris
#     veins (on a bark-tagged skin) go Horror-hot.
#   * Where a vein_mask float attribute exists, Col vertices blend
#     from the object's feel toward glow by mask, so vein cores
#     recolor as glow and the surrounding bark/petal/membrane as
#     itself.
#   * Recolor always starts from the SNAPSHOT of the original
#     attributes (copied to bf_orig_<name> on the mesh), so switching
#     genres never compounds. Restore Original copies them back
#     exactly; Re-snapshot makes the current look the new original.
#
# Non-destructive rules:
#   * Never rebuilds geometry, never touches the other addons.
#   * Materials: edits Principled inputs only; linked inputs skipped
#     (attribute nodes keep driving colour -- now recolored at the
#     attribute), pulse drivers untouched. Skips counted in status.
#   * Material originals snapshotted as JSON on the scene before the
#     first edit; attribute originals as bf_orig_* mesh attributes.
#     Both survive save/reload. Locked feels untouched entirely.
#
# Known limits (honest misses):
#   * One theme colour per feel (+ small per-role offsets); no
#     per-piece jitter.
#   * Material snapshot keyed by material NAME; renaming orphans it.
#   * Attribute snapshot adds bf_orig_* attributes to themed meshes
#     (visible in mesh data; delete them and Restore for attributes
#     has nothing to copy back -- status says so).
#   * Shared mesh data between differently-tagged objects: first
#     object's feel wins for attributes, conflict noted in status.
#   * Recolor works in stored (linear) colour space with HSV math;
#     very dark baked colours barely move hue, by design.

bl_info = {
    "name": "BioForge Genre Reroll",
    "author": "Adam Bailey / Marlowe",
    "version": (0, 4, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > Genre Reroll",
    "description": "Re-theme tagged BioForge components by feel + genre "
                   "+ seed (Pretty / Horror / Grotesque), including "
                   "baked vein attributes, non-destructively",
    "category": "Material",
}

import bpy
import colorsys
import copy
import json
import os
import random
import re

# ---------------------------------------------------------------------------
# Feels: the basic categories genres think in. Roles map into feels;
# feel words themselves are also valid tags (aliases in FEEL_ALIASES).
#   slot: harmony hue slot (0 base, 1 accent, 2 glow/third)
# ---------------------------------------------------------------------------
FEELS = {
    "glorpy": dict(label="Glorpy / liquid", slot=1,
                   roles=("resin", "membrane"),
                   blurb="wet, glossy, translucent"),
    "sinewy": dict(label="Sinewy / chewy", slot=0,
                   roles=("vine", "skin"),
                   blurb="matte-tough, fibrous"),
    "barky": dict(label="Barky / crusty", slot=0,
                  roles=("bark",),
                  blurb="rough, dry, dark ground"),
    "glossy": dict(label="Glossy-hard", slot=0,
                   roles=("carapace",),
                   blurb="shell, clearcoat"),
    "soft": dict(label="Soft / fuzzy", slot=1,
                 roles=("moss", "leaf", "petal"),
                 blurb="matte plant softness"),
    "glow": dict(label="Glow", slot=2,
                 roles=("vein",),
                 blurb="the lifeblood light"),
    "hard": dict(label="Hard", slot=1,
                 roles=("bone",),
                 blurb="pale, satin, structural"),
    "slippery": dict(label="Slippery / slick", slot=1,
                     roles=("slick_skin",),
                     blurb="sleek-wet, smooth slide"),
    "sticky": dict(label="Sticky / tacky", slot=1,
                   roles=("sap",),
                   blurb="resin sap, nectar, slow gloss, strings"),
    "crunchy": dict(label="Crunchy / brittle", slot=0,
                    roles=("husk",),
                    blurb="dry shell, brittle snap"),
    "pokey": dict(label="Pokey / ouchy", slot=1,
                  roles=("thorn",),
                  blurb="sharp silhouette, ouch"),
    "stinky": dict(label="Stinky", slot=1,
                   roles=("rot",),
                   blurb="smell made visible (cue; Godot haze)"),
    "drippy": dict(label="Drippy", slot=2,
                   roles=("nectar",),
                   blurb="slow liquid leaving (cue; Godot drips)"),
}
FEEL_ORDER = list(FEELS)
ROLE_TO_FEEL = {role: feel for feel in FEEL_ORDER
                for role in FEELS[feel]["roles"]}
ROLE_ORDER = [role for feel in FEEL_ORDER for role in FEELS[feel]["roles"]]
FEEL_ALIASES = {
    "liquid": "glorpy", "wet": "glorpy", "glorp": "glorpy",
    "chewy": "sinewy", "tough": "sinewy", "fibrous": "sinewy",
    "crusty": "barky", "rough": "barky",
    "glossy-hard": "glossy", "glossy_hard": "glossy", "shell": "glossy",
    "fuzzy": "soft", "matte": "soft",
    "glowing": "glow", "lifeblood": "glow",
    "bony": "hard",
    "slick": "slippery", "sleek": "slippery",
    "tacky": "sticky", "sappy": "sticky",
    "brittle": "crunchy", "crisp": "crunchy",
    "ouchy": "pokey", "spiky": "pokey", "sharp": "pokey",
    "smelly": "stinky", "rotten": "stinky",
    "weepy": "drippy", "dripping": "drippy",
}
# Small per-role offsets inside a feel, so petal != moss != leaf even
# though all three are "soft". hue in turns; rest are multipliers.
ROLE_MOD = {
    "resin":    dict(hue=0.00, sat=1.05, val=1.10, gloss=1.05, glow=0.45),
    "membrane": dict(hue=0.01, sat=0.85, val=1.15, gloss=1.00, glow=0.0),
    "vine":     dict(hue=-0.01, sat=0.95, val=0.85, gloss=0.90, glow=0.0),
    "skin":     dict(hue=0.01, sat=0.85, val=1.05, gloss=1.10, glow=0.0),
    "bark":     dict(hue=0.00, sat=1.00, val=1.00, gloss=1.00, glow=0.0),
    "carapace": dict(hue=0.00, sat=1.00, val=1.00, gloss=1.00, glow=0.0),
    "moss":     dict(hue=-0.02, sat=0.95, val=0.80, gloss=0.50, glow=0.0),
    "leaf":     dict(hue=-0.01, sat=1.00, val=0.95, gloss=0.80, glow=0.0),
    "petal":    dict(hue=0.02, sat=1.05, val=1.10, gloss=0.90, glow=0.0),
    "vein":     dict(hue=0.00, sat=1.00, val=1.00, gloss=1.00, glow=1.0),
    "bone":     dict(hue=0.00, sat=0.70, val=1.15, gloss=0.90, glow=0.0),
    "slick_skin": dict(hue=0.01, sat=0.95, val=1.00, gloss=1.05, glow=0.0),
    "sap":      dict(hue=0.00, sat=1.05, val=1.05, gloss=1.00, glow=0.35),
    "husk":     dict(hue=-0.01, sat=0.90, val=1.00, gloss=0.70, glow=0.0),
    "thorn":    dict(hue=-0.01, sat=0.90, val=0.90, gloss=1.10, glow=0.0),
    "rot":      dict(hue=0.02, sat=0.85, val=0.85, gloss=0.90, glow=0.30),
    "nectar":   dict(hue=0.00, sat=1.05, val=1.10, gloss=1.05, glow=0.40),
}

# ---------------------------------------------------------------------------
# Embedded genre definitions. Ranges are per FEEL:
#   sat/val/gloss  draw ranges for the theme colour / finish
#   glow           emission-strength range (0 = never emits)
#   sss            subsurface range
#   hue_pull       how hard baked attribute hue is pulled to theme hue
#   attr_sat/val   baked attribute saturation/value multipliers
# A genre JSON file overrides any subset of this (see load_genre_defs).
# ---------------------------------------------------------------------------
def _feel(sat, val, gloss, glow, sss, hue_pull, attr_sat, attr_val):
    return dict(sat=sat, val=val, gloss=gloss, glow=glow, sss=sss,
                hue_pull=hue_pull, attr_sat=attr_sat, attr_val=attr_val)


GENRES = {
    "pretty": dict(
        label="Pretty",
        harmony=(("analogous", 0.5), ("triadic", 0.5)),
        glow_sat=(0.50, 0.85), jitter=0.020,
        feels={
            "glorpy": _feel((0.45, 0.75), (0.55, 0.85), (0.65, 0.90),
                            (0.3, 0.9), (0.40, 0.70), 0.65, 1.05, 1.00),
            "sinewy": _feel((0.35, 0.60), (0.45, 0.75), (0.35, 0.60),
                            (0, 0), (0.30, 0.55), 0.60, 1.00, 1.00),
            "barky":  _feel((0.25, 0.50), (0.30, 0.55), (0.05, 0.25),
                            (0, 0), (0.00, 0.08), 0.55, 0.95, 1.00),
            "glossy": _feel((0.40, 0.70), (0.35, 0.65), (0.80, 0.98),
                            (0, 0), (0.00, 0.10), 0.60, 1.00, 1.00),
            "soft":   _feel((0.45, 0.80), (0.55, 0.90), (0.05, 0.30),
                            (0, 0), (0.25, 0.50), 0.70, 1.10, 1.05),
            "glow":   _feel((0.55, 0.85), (0.60, 0.95), (0.50, 0.80),
                            (0.5, 1.4), (0.20, 0.40), 0.80, 1.10, 1.05),
            "hard":   _feel((0.10, 0.30), (0.65, 0.90), (0.30, 0.55),
                            (0, 0), (0.05, 0.15), 0.50, 0.90, 1.00),
            # Pretty: candy pokey, perfume stinky, honeyed drippy.
            "slippery": _feel((0.40, 0.70), (0.50, 0.80), (0.85, 0.98),
                            (0, 0), (0.35, 0.60), 0.65, 1.05, 1.00),
            "sticky": _feel((0.50, 0.80), (0.55, 0.85), (0.70, 0.92),
                            (0.1, 0.4), (0.20, 0.45), 0.65, 1.05, 1.00),
            "crunchy": _feel((0.30, 0.55), (0.45, 0.75), (0.05, 0.25),
                            (0, 0), (0.00, 0.10), 0.55, 0.95, 1.00),
            "pokey":  _feel((0.55, 0.85), (0.55, 0.85), (0.40, 0.70),
                            (0, 0), (0.05, 0.20), 0.70, 1.10, 1.05),
            "stinky": _feel((0.35, 0.65), (0.50, 0.80), (0.25, 0.50),
                            (0.1, 0.5), (0.25, 0.50), 0.65, 1.05, 1.00),
            "drippy": _feel((0.50, 0.80), (0.60, 0.90), (0.80, 0.97),
                            (0.2, 0.6), (0.30, 0.55), 0.70, 1.10, 1.05),
        }),
    "horror": dict(
        label="Horror",
        harmony=(("complementary", 0.7), ("analogous", 0.3)),
        glow_sat=(0.70, 1.00), jitter=0.015,
        feels={
            "glorpy": _feel((0.15, 0.40), (0.05, 0.20), (0.70, 0.95),
                            (0.8, 2.0), (0.30, 0.60), 0.90, 0.80, 0.55),
            "sinewy": _feel((0.10, 0.35), (0.04, 0.18), (0.50, 0.85),
                            (0, 0), (0.20, 0.45), 0.85, 0.70, 0.50),
            "barky":  _feel((0.08, 0.30), (0.03, 0.15), (0.10, 0.40),
                            (0, 0), (0.00, 0.06), 0.80, 0.65, 0.45),
            "glossy": _feel((0.10, 0.35), (0.04, 0.18), (0.75, 0.98),
                            (0, 0), (0.00, 0.08), 0.85, 0.70, 0.50),
            "soft":   _feel((0.12, 0.40), (0.04, 0.20), (0.15, 0.45),
                            (0, 0), (0.15, 0.40), 0.85, 0.70, 0.45),
            "glow":   _feel((0.75, 1.00), (0.70, 1.00), (0.60, 0.90),
                            (2.0, 4.5), (0.15, 0.35), 0.97, 1.25, 1.30),
            "hard":   _feel((0.05, 0.20), (0.12, 0.32), (0.40, 0.70),
                            (0, 0), (0.03, 0.10), 0.70, 0.60, 0.55),
            # Horror: pokey longer/darker read, stinky amplified.
            "slippery": _feel((0.15, 0.40), (0.05, 0.20), (0.85, 0.98),
                            (0, 0), (0.30, 0.55), 0.90, 0.75, 0.50),
            "sticky": _feel((0.20, 0.45), (0.06, 0.22), (0.75, 0.95),
                            (0.3, 0.9), (0.20, 0.45), 0.90, 0.80, 0.55),
            "crunchy": _feel((0.08, 0.30), (0.04, 0.18), (0.05, 0.30),
                            (0, 0), (0.00, 0.06), 0.85, 0.65, 0.45),
            "pokey":  _feel((0.15, 0.40), (0.03, 0.14), (0.45, 0.75),
                            (0, 0), (0.03, 0.12), 0.90, 0.70, 0.40),
            "stinky": _feel((0.25, 0.55), (0.05, 0.20), (0.35, 0.65),
                            (0.6, 1.6), (0.25, 0.50), 0.95, 0.90, 0.55),
            "drippy": _feel((0.25, 0.55), (0.08, 0.28), (0.80, 0.97),
                            (0.5, 1.4), (0.25, 0.50), 0.95, 0.90, 0.60),
        }),
    "grotesque": dict(
        label="Grotesque",
        harmony=(("triadic", 0.5), ("complementary", 0.5)),
        glow_sat=(0.85, 1.00), jitter=0.045,
        feels={
            "glorpy": _feel((0.65, 1.00), (0.40, 0.75), (0.80, 1.00),
                            (1.0, 2.5), (0.50, 0.85), 0.90, 1.30, 1.10),
            "sinewy": _feel((0.55, 0.90), (0.35, 0.70), (0.55, 0.90),
                            (0, 0), (0.35, 0.65), 0.85, 1.25, 1.05),
            "barky":  _feel((0.40, 0.75), (0.25, 0.55), (0.20, 0.50),
                            (0, 0), (0.00, 0.10), 0.80, 1.20, 1.00),
            "glossy": _feel((0.60, 0.95), (0.30, 0.65), (0.85, 1.00),
                            (0, 0), (0.00, 0.12), 0.85, 1.25, 1.05),
            "soft":   _feel((0.70, 1.00), (0.45, 0.85), (0.20, 0.50),
                            (0, 0), (0.30, 0.60), 0.90, 1.35, 1.10),
            "glow":   _feel((0.85, 1.00), (0.75, 1.00), (0.65, 0.95),
                            (1.5, 3.5), (0.25, 0.50), 0.97, 1.35, 1.20),
            "hard":   _feel((0.25, 0.55), (0.50, 0.85), (0.50, 0.80),
                            (0, 0), (0.05, 0.20), 0.75, 1.10, 1.05),
            "slippery": _feel((0.65, 1.00), (0.40, 0.75), (0.88, 1.00),
                            (0, 0), (0.40, 0.70), 0.90, 1.30, 1.10),
            "sticky": _feel((0.70, 1.00), (0.45, 0.80), (0.80, 0.98),
                            (0.5, 1.4), (0.30, 0.60), 0.90, 1.30, 1.10),
            "crunchy": _feel((0.50, 0.85), (0.35, 0.70), (0.10, 0.40),
                            (0, 0), (0.00, 0.12), 0.85, 1.25, 1.05),
            "pokey":  _feel((0.70, 1.00), (0.35, 0.70), (0.55, 0.85),
                            (0, 0), (0.05, 0.20), 0.90, 1.35, 1.10),
            "stinky": _feel((0.75, 1.00), (0.35, 0.70), (0.40, 0.75),
                            (1.0, 2.5), (0.35, 0.65), 0.95, 1.40, 1.10),
            "drippy": _feel((0.75, 1.00), (0.50, 0.85), (0.85, 1.00),
                            (0.8, 2.0), (0.40, 0.70), 0.95, 1.35, 1.15),
        }),
}
GENRE_ORDER = list(GENRES)

HARMONY_OFFSETS = {
    "analogous":     (0.0, 1 / 12, -1 / 12),
    "complementary": (0.0, 0.5, 0.5),
    "triadic":       (0.0, 1 / 3, 2 / 3),
}

_TAG_RE = re.compile(r"\[([a-z0-9][a-z0-9_-]*)\]", re.I)
_SEED_RE = re.compile(r"^\s*(pretty|horror|grotesque)?[-_ ]?(\d+)\s*$", re.I)

K_SEED, K_GENRE = "bf_genre_reroll_seed", "bf_genre_reroll_genre"
K_HISTORY, K_SNAPSHOT = "bf_genre_reroll_history", "bf_genre_reroll_snapshot"
ORIG_PREFIX = "bf_orig_"


def _clamp01(v):
    return max(0.0, min(1.0, float(v)))


def _srgb_to_linear(rgb):
    return tuple(c ** 2.2 for c in rgb)


# ---------------------------------------------------------------------------
# Genre JSON: materials-folder style. Search order per genre:
#   <panel/prefs folder>/genre-<name>.json
#   <panel/prefs folder>/genres/<name>.json
#   ~/BioForge Materials/genre-<name>.json
#   ~/BioForge Materials/genres/<name>.json
#   embedded defaults
# Partial JSON merges over embedded; invalid fields are reported and
# ignored. Rescanned on every apply, so dropping a file in just works.
# ---------------------------------------------------------------------------
def _genre_folders(context=None):
    folders = []
    if context is not None:
        props = getattr(context.scene, "genre_reroll_props", None)
        if props is not None and props.genre_folder:
            folders.append(bpy.path.abspath(props.genre_folder))
    try:
        prefs = bpy.context.preferences.addons[__name__].preferences
        if getattr(prefs, "genre_folder", ""):
            folders.append(bpy.path.abspath(prefs.genre_folder))
    except (KeyError, AttributeError):
        pass                      # running as a script: no prefs entry
    folders.append(os.path.expanduser("~/BioForge Materials"))
    seen, out = set(), []
    for f in folders:
        if f and f not in seen:
            seen.add(f)
            out.append(f)
    return out


def _range_pair(val, fallback, where, errors):
    try:
        lo, hi = float(val[0]), float(val[1])
        if lo > hi:
            lo, hi = hi, lo
        return (lo, hi)
    except (TypeError, ValueError, IndexError):
        errors.append(f"{where}: want [lo, hi], got {val!r}")
        return fallback


def _merge_genre_json(base, raw, where, errors):
    """Merge one parsed genre JSON dict over the embedded definition."""
    g = copy.deepcopy(base)
    if not isinstance(raw, dict):
        errors.append(f"{where}: top level must be an object")
        return g
    if isinstance(raw.get("label"), str):
        g["label"] = raw["label"]
    if "jitter" in raw:
        try:
            g["jitter"] = max(0.0, min(0.25, float(raw["jitter"])))
        except (TypeError, ValueError):
            errors.append(f"{where}.jitter: not a number")
    if "glow_sat" in raw:
        g["glow_sat"] = _range_pair(raw["glow_sat"], g["glow_sat"],
                                     f"{where}.glow_sat", errors)
    if "harmony" in raw:
        try:
            pairs = tuple((str(n), float(w)) for n, w in raw["harmony"]
                          if str(n) in HARMONY_OFFSETS and float(w) > 0)
            if pairs:
                g["harmony"] = pairs
            else:
                errors.append(f"{where}.harmony: no usable pairs")
        except (TypeError, ValueError):
            errors.append(f"{where}.harmony: want [[name, weight], ...]")
    feels = raw.get("feels") or {}
    if isinstance(feels, dict):
        for feel, fields in feels.items():
            feel = FEEL_ALIASES.get(str(feel).lower(), str(feel).lower())
            if feel not in FEELS or not isinstance(fields, dict):
                if feel not in FEELS:
                    errors.append(f"{where}.feels.{feel}: unknown feel")
                continue
            for key, val in fields.items():
                if key not in g["feels"][feel]:
                    errors.append(f"{where}.feels.{feel}.{key}: unknown")
                elif key in ("hue_pull", "attr_sat", "attr_val"):
                    try:
                        g["feels"][feel][key] = float(val)
                    except (TypeError, ValueError):
                        errors.append(
                            f"{where}.feels.{feel}.{key}: not a number")
                else:
                    g["feels"][feel][key] = _range_pair(
                        val, g["feels"][feel][key],
                        f"{where}.feels.{feel}.{key}", errors)
    return g


def load_genre_defs(context=None, folders=None):
    """({genre: definition}, {genre: source}, [errors]). Embedded
    defaults underneath, folder JSON on top, first folder wins."""
    defs = {name: copy.deepcopy(GENRES[name]) for name in GENRE_ORDER}
    sources = {name: "embedded" for name in GENRE_ORDER}
    errors = []
    for folder in (folders if folders is not None
                   else _genre_folders(context)):
        for name in GENRE_ORDER:
            if sources[name] != "embedded":
                continue
            for cand in (os.path.join(folder, f"genre-{name}.json"),
                         os.path.join(folder, "genres", f"{name}.json"),
                         os.path.join(folder, "genres",
                                      f"genre-{name}.json")):
                if not os.path.isfile(cand):
                    continue
                try:
                    with open(cand, "r", encoding="utf-8") as fh:
                        raw = json.load(fh)
                except (OSError, ValueError) as exc:
                    errors.append(f"{cand}: {exc}")
                    break
                defs[name] = _merge_genre_json(defs[name], raw, cand,
                                               errors)
                sources[name] = cand
                break
    return defs, sources, errors


def genre_json_dict(genre):
    """Embedded genre definition as a JSON-ready dict (sample files)."""
    g = GENRES[genre]
    return {
        "_comment": "BioForge Genre Reroll genre recipe. Ranges are "
                    "[lo, hi] draws per feel; delete any line to fall "
                    "back to the embedded default. Feels: "
                    + ", ".join(FEEL_ORDER) + ".",
        "label": g["label"],
        "harmony": [[n, w] for n, w in g["harmony"]],
        "glow_sat": list(g["glow_sat"]),
        "jitter": g["jitter"],
        "feels": {feel: {k: (list(v) if isinstance(v, tuple) else v)
                         for k, v in g["feels"][feel].items()}
                  for feel in FEEL_ORDER},
    }


def write_sample_genres(folder):
    """Write genre-<name>.json samples into folder. Returns paths."""
    os.makedirs(folder, exist_ok=True)
    paths = []
    for name in GENRE_ORDER:
        path = os.path.join(folder, f"genre-{name}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(genre_json_dict(name), fh, indent=2)
            fh.write("\n")
        paths.append(path)
    return paths


# ---------------------------------------------------------------------------
# Theme derivation: pure function of (genre definition, seed). Each feel
# draws from its own RNG stream, so locking/adding a feel never shifts
# the others. Role entries derive from their feel + ROLE_MOD offsets.
# ---------------------------------------------------------------------------
def theme_for(genre, seed, genre_def=None):
    g = genre_def if genre_def is not None else GENRES[genre]
    base_rng = random.Random(f"genre-reroll:{genre}:{seed}:base")
    base_hue = base_rng.random()
    pick, acc, harmony = base_rng.random(), 0.0, g["harmony"][-1][0]
    for name, weight in g["harmony"]:
        acc += weight
        if pick <= acc:
            harmony = name
            break
    offsets = HARMONY_OFFSETS[harmony]
    theme = {"_meta": dict(base_hue=base_hue, harmony=harmony),
             "feels": {}}
    for feel in FEEL_ORDER:
        f = g["feels"][feel]
        rng = random.Random(f"genre-reroll:{genre}:{seed}:feel:{feel}")
        hue = (base_hue + offsets[FEELS[feel]["slot"]]
               + rng.uniform(-g["jitter"], g["jitter"])) % 1.0
        sat = _clamp01(rng.uniform(*f["sat"]))
        val = _clamp01(rng.uniform(*f["val"]))
        gloss = _clamp01(rng.uniform(*f["gloss"]))
        sss = _clamp01(rng.uniform(*f["sss"]))
        glow_strength = rng.uniform(*f["glow"])
        glow_hue = hue
        glow_rgb = colorsys.hsv_to_rgb(
            glow_hue, _clamp01(rng.uniform(*g["glow_sat"])), 1.0)
        theme["feels"][feel] = dict(
            color=_srgb_to_linear(colorsys.hsv_to_rgb(hue, sat, val)),
            emission=_srgb_to_linear(glow_rgb),
            emission_strength=glow_strength,
            gloss=gloss, sss=sss, hue=hue, sat=sat, val=val,
            glow_hue=glow_hue, hue_pull=f["hue_pull"],
            attr_sat=f["attr_sat"], attr_val=f["attr_val"])
    for role in ROLE_ORDER:
        feel_entry = theme["feels"][ROLE_TO_FEEL[role]]
        mod = ROLE_MOD[role]
        hue = (feel_entry["hue"] + mod["hue"]) % 1.0
        sat = _clamp01(feel_entry["sat"] * mod["sat"])
        val = _clamp01(feel_entry["val"] * mod["val"])
        entry = dict(feel_entry)
        entry.update(
            color=_srgb_to_linear(colorsys.hsv_to_rgb(hue, sat, val)),
            emission_strength=feel_entry["emission_strength"]
            * (mod["glow"] if mod["glow"] else 0.0)
            if ROLE_TO_FEEL[role] in ("glow", "glorpy", "sticky",
                                      "stinky", "drippy") else 0.0,
            gloss=_clamp01(feel_entry["gloss"] * mod["gloss"]),
            hue=hue, sat=sat, val=val, feel=ROLE_TO_FEEL[role])
        # Glorpy resin glows a little; membrane (same feel) does not.
        if role == "membrane":
            entry["emission_strength"] = 0.0
        theme[role] = entry
    return theme


def seed_text(genre, seed):
    return f"{genre}-{seed}"


def parse_seed_text(text):
    m = _SEED_RE.match(text or "")
    if not m:
        return None
    genre = m.group(1).lower() if m.group(1) else None
    return genre, int(m.group(2))


# ---------------------------------------------------------------------------
# Scene scan (v0.3): ONLY tagged objects count. An object is tagged
# when it carries bf_component / bf_feel / bf_recipe (bf_material is
# the legacy alias of bf_recipe) as custom props. Name tags
# ("Thing [petal]") and material tags alone do NOT count: unused
# materials are ignored, and a tagged material sitting on an untagged
# object is neither counted nor themed. Materials themed are exactly
# those used by tagged objects, resolved from the OBJECT's tag, never
# the material's own tag/name.
#
# Reference objects -- bf_component reference/human/grid, or
# bf_recipe reference (scale human, ground grid, root empties) -- are
# excluded from counts and theming entirely.
#
# A tagged component that is not a known role, feel, alias or defined
# component (COMPONENT_TO_FEEL, mirroring the canonical materials
# library) is UNDEFINED: it still themes, with a sensible feel from
# the same keyword heuristic as canonical bf_feel_for, and it is
# listed in scan notes / panel / status so it can be defined later.
# ---------------------------------------------------------------------------
COMPONENT_TO_FEEL = {
    "root": "barky", "branch": "barky", "trunk": "barky",
    "post": "barky", "withy": "sinewy", "tendril": "sinewy",
    "tendon": "sinewy", "string": "sinewy", "cord": "sinewy",
    "chamber": "glossy", "shell_plate": "glossy", "scale": "soft",
    "berry": "glorpy", "sac": "glorpy", "blob": "glorpy",
    "pane": "glorpy", "seam": "glow", "orb": "glow",
    "rib": "hard", "peg": "hard", "knob": "hard", "tooth": "hard",
    "reference": "hard", "human": "hard", "grid": "hard",
    "light": "glow", "empty": "hard", "root_empty": "hard",
    "snail": "slippery", "slug": "slippery", "snail_body": "slippery",
    "sap_seam": "sticky", "honey_trap": "sticky", "resin_drip": "sticky",
    "chitin_plate": "crunchy", "thorn_husk": "crunchy",
    "brittle_leaf": "crunchy",
    "spike": "pokey", "briar": "pokey",
    "rot_sac": "stinky", "spore_vent": "stinky",
    "carrion_bloom": "stinky",
    "drip": "drippy", "sap_drip": "drippy", "nectar_drip": "drippy",
}
# Same keyword heuristic (same order) as canonical bf_feel_for.
_FEEL_KEYWORDS = (
    ("pokey", ("thorn", "spike", "briar", "ouchy", "spiky")),
    ("stinky", ("stink", "rot", "carrion", "spore_vent", "smelly")),
    ("drippy", ("drip", "weep", "nectar")),
    ("sticky", ("sticky", "sap", "honey", "tacky")),
    ("slippery", ("slippery", "slick", "snail", "slug", "sleek")),
    ("crunchy", ("crunch", "husk", "brittle", "crisp")),
    ("glow", ("glow", "vein", "lifeblood", "ember", "seam")),
    ("glorpy", ("resin", "membrane", "sac", "blob", "berry", "pane",
                "liquid", "glorp", "wet", "jelly", "ooze")),
    ("glossy", ("carapace", "shell", "chitin", "glass", "chamber")),
    ("soft", ("moss", "leaf", "petal", "scale", "fuzz", "down",
              "feather", "frond")),
    ("sinewy", ("vine", "skin", "sinew", "tendon", "tendril", "withy",
                "string", "cord", "fibre", "fiber", "muscle")),
    ("barky", ("bark", "root", "branch", "trunk", "wood", "post",
               "stump", "twig")),
    ("hard", ("bone", "rib", "peg", "knob", "tooth", "claw", "horn")),
)
REFERENCE_COMPONENTS = ("reference", "human", "grid")
_TAG_KEYS = ("bf_component", "bf_feel", "bf_recipe", "bf_material")


def _resolve_tag(tag):
    """Known role/feel/alias/component -> (theme role, feel), else None.
    Kept for callers/tests; undefined components resolve via
    _feel_heuristic in _tagged_objects, not here."""
    tag = str(tag).strip().lower()
    if tag in ROLE_TO_FEEL:
        return tag, ROLE_TO_FEEL[tag]
    feel = FEEL_ALIASES.get(tag, tag)
    if feel in FEELS:
        return FEELS[feel]["roles"][0], feel
    if tag in COMPONENT_TO_FEEL:
        feel = COMPONENT_TO_FEEL[tag]
        return FEELS[feel]["roles"][0], feel
    return None


def _tags_from_value(val):
    if isinstance(val, str):
        return [t for t in re.split(r"[,; ]+", val.strip().lower()) if t]
    return []


def _first_tag(obj, keys):
    for key in keys:
        tags = _tags_from_value(obj.get(key))
        if tags:
            return tags[0]
    return ""


def _is_known_component(comp):
    return (comp in ROLE_TO_FEEL or comp in FEELS
            or comp in FEEL_ALIASES or comp in COMPONENT_TO_FEEL)


def _feel_heuristic(recipe="", component=""):
    """Mirror of canonical bf_feel_for (without its undefined
    registry): defined mappings win, then recipe feel, then keyword
    scan, default soft."""
    comp = str(component or "").strip().lower()
    rec = str(recipe or "").strip().lower()
    if comp in FEELS:
        return comp
    if comp in FEEL_ALIASES:
        return FEEL_ALIASES[comp]
    if comp in COMPONENT_TO_FEEL:
        return COMPONENT_TO_FEEL[comp]
    if rec in ROLE_TO_FEEL:
        return ROLE_TO_FEEL[rec]
    if comp in ROLE_TO_FEEL:
        return ROLE_TO_FEEL[comp]
    for feel, words in _FEEL_KEYWORDS:
        if any(w in comp or w in rec for w in words):
            return feel
    return "soft"


def _tagged_objects(context=None):
    """([entry, ...], [notes]) -- every non-reference tagged scene
    object. Entry: obj, component, recipe, feel, role (theme role),
    undefined (component not known). Name/material tags never make
    an object tagged."""
    scene = context.scene if context is not None else bpy.context.scene
    entries, notes, undefined = [], [], {}
    for obj in scene.objects:
        if not any(_tags_from_value(obj.get(key)) for key in _TAG_KEYS):
            continue                      # untagged: never counts
        component = _first_tag(obj, ("bf_component",))
        recipe = _first_tag(obj, ("bf_recipe", "bf_material"))
        feel_tag = _first_tag(obj, ("bf_feel",))
        if component in REFERENCE_COMPONENTS or recipe == "reference":
            continue                      # human/grid/root_empty etc
        # Component defaults to the recipe (older tags), recipe to
        # the component, feel to the heuristic -- any one tag suffices.
        component = component or recipe or feel_tag
        recipe = recipe or component
        feel = FEEL_ALIASES.get(feel_tag, feel_tag)
        if feel not in FEELS:
            feel = _feel_heuristic(recipe, component)
        # Theme role: the recipe when it is a known role (frame on
        # carapace themes as carapace), else the component when known,
        # else the feel's first role.
        if recipe in ROLE_TO_FEEL:
            role = recipe
        elif component in ROLE_TO_FEEL:
            role = component
        else:
            role = FEELS[feel]["roles"][0]
        is_undefined = bool(component) and not _is_known_component(component)
        if is_undefined:
            undefined.setdefault(component, feel)
        entries.append(dict(obj=obj, component=component, recipe=recipe,
                            feel=feel, role=role,
                            undefined=is_undefined))
    for comp in sorted(undefined):
        notes.append(f"undefined component {comp!r} -> {undefined[comp]} "
                     f"(heuristic feel; define it in the materials "
                     f"library)")
    return entries, notes


def undefined_components(context=None):
    """{component: feel} for tagged-but-undefined components present."""
    entries, _notes = _tagged_objects(context)
    return {e["component"]: e["feel"] for e in entries if e["undefined"]}


def scan_scene(context=None):
    """({role: [material, ...]}, [notes]) -- materials used by tagged
    objects only, grouped by the tagged object's theme role. Unused
    materials and materials on untagged/reference objects are absent,
    however they are tagged/named."""
    entries, notes = _tagged_objects(context)
    by_role, role_of = {}, {}
    for entry in entries:
        for slot in getattr(entry["obj"], "material_slots", []):
            mat = slot.material
            if mat is None:
                continue
            role = entry["role"]
            if mat.name in role_of:
                if role_of[mat.name] != role:
                    notes.append(f"{mat.name}: used by tagged objects "
                                 f"as both {role_of[mat.name]} and "
                                 f"{role}; keeping {role_of[mat.name]}")
                continue
            role_of[mat.name] = role
            by_role.setdefault(role, []).append(mat)
    return {r: by_role[r] for r in ROLE_ORDER if r in by_role}, notes


def scan_objects(context=None):
    """({feel: [(obj, role), ...]}, [notes]) for tagged MESH objects
    with baked colour attributes -- the only meshes whose attributes
    recolor. Shared mesh data: first tagged object wins."""
    entries, notes = _tagged_objects(context)
    by_feel, mesh_feel = {}, {}
    for entry in entries:
        obj = entry["obj"]
        if obj.type != "MESH" or obj.data is None:
            continue
        if not len(obj.data.color_attributes):
            continue
        if obj.data.name in mesh_feel:
            if mesh_feel[obj.data.name] != entry["feel"]:
                notes.append(f"mesh {obj.data.name}: shared by "
                             f"{mesh_feel[obj.data.name]} and "
                             f"{entry['feel']}; keeping "
                             f"{mesh_feel[obj.data.name]}")
            continue
        mesh_feel[obj.data.name] = entry["feel"]
        by_feel.setdefault(entry["feel"], []).append((obj, entry["role"]))
    return {f: by_feel[f] for f in FEEL_ORDER if f in by_feel}, notes


def scan_feels(context=None):
    """({feel: dict(roles/components=set, materials=n, objects=n,
    undefined={component: feel})}, notes) -- what the panel lists:
    only feels with tagged objects present. objects = tagged-object
    count (not just baked), materials = distinct materials used by
    those tagged objects."""
    entries, notes = _tagged_objects(context)
    feels, mat_feel = {}, {}
    for entry in entries:
        e = feels.setdefault(entry["feel"],
                             dict(roles=set(), components=set(),
                                  materials=0, objects=0, undefined={}))
        e["objects"] += 1
        e["components"].add(entry["component"])
        e["roles"].add(entry["component"])
        if entry["undefined"]:
            e["undefined"][entry["component"]] = entry["feel"]
        for slot in getattr(entry["obj"], "material_slots", []):
            mat = slot.material
            if mat is None or mat.name in mat_feel:
                continue
            mat_feel[mat.name] = entry["feel"]
            e["materials"] += 1
    return ({f: feels[f] for f in FEEL_ORDER if f in feels}, notes)


# ---------------------------------------------------------------------------
# Material snapshot / restore (JSON on the scene, as v0.1).
# ---------------------------------------------------------------------------
_INPUTS = ("Base Color", "Roughness", "Coat Weight", "Coat Roughness",
           "Subsurface Weight", "Emission Color", "Emission Strength")


def _principled(mat):
    if not mat.use_nodes or mat.node_tree is None:
        return None
    return next((n for n in mat.node_tree.nodes
                 if n.type == "BSDF_PRINCIPLED"), None)


def _read_values(mat):
    vals = {"diffuse_color": list(mat.diffuse_color)}
    bsdf = _principled(mat)
    if bsdf is not None:
        for name in _INPUTS:
            if name in bsdf.inputs:
                v = bsdf.inputs[name].default_value
                vals[name] = list(v) if hasattr(v, "__len__") else float(v)
    return vals


def _snapshot(scene, materials, force=False):
    snap = {}
    if not force and scene.get(K_SNAPSHOT):
        try:
            snap = json.loads(scene[K_SNAPSHOT])
        except (ValueError, TypeError):
            snap = {}
    added = 0
    for mat in materials:
        if force or mat.name not in snap:
            snap[mat.name] = _read_values(mat)
            added += 1
    scene[K_SNAPSHOT] = json.dumps(snap)
    return added


def _restore_materials(scene):
    if not scene.get(K_SNAPSHOT):
        return 0, []
    try:
        snap = json.loads(scene[K_SNAPSHOT])
    except (ValueError, TypeError):
        return 0, []
    restored, missing = 0, []
    for name, vals in snap.items():
        mat = bpy.data.materials.get(name)
        if mat is None:
            missing.append(name)
            continue
        if "diffuse_color" in vals:
            mat.diffuse_color = vals["diffuse_color"]
        bsdf = _principled(mat)
        if bsdf is not None:
            for inp_name, v in vals.items():
                if inp_name in bsdf.inputs \
                        and not bsdf.inputs[inp_name].links:
                    bsdf.inputs[inp_name].default_value = v
        restored += 1
    return restored, missing


# ---------------------------------------------------------------------------
# Baked-attribute snapshot / recolor / restore.
# Originals live on the mesh as bf_orig_<attr>; recolor always reads
# from there, so genre switches never compound and Restore is exact.
# ---------------------------------------------------------------------------
def _attr_array(attr):
    from array import array
    buf = array("f", [0.0]) * (len(attr.data) * 4)
    attr.data.foreach_get("color", buf)
    return buf


def _snapshot_attributes(mesh, force=False):
    """Copy each colour attribute to bf_orig_<name> (first time, or
    always when force). Returns count snapshotted."""
    # Capture every buffer BEFORE creating any bf_orig_* attribute:
    # adding an attribute reallocates mesh data and invalidates live
    # attribute references (they silently resolve to the new, white,
    # attribute -- verified headless, that bug whitened everything).
    pending = []
    for attr in list(mesh.color_attributes):
        if attr.name.startswith(ORIG_PREFIX):
            continue
        orig = mesh.color_attributes.get(ORIG_PREFIX + attr.name)
        if orig is not None and not force \
                and orig.domain == attr.domain \
                and len(orig.data) == len(attr.data):
            continue
        pending.append((attr.name, attr.data_type, attr.domain,
                        _attr_array(attr)))
    count = 0
    for name, data_type, domain, buf in pending:
        orig_name = ORIG_PREFIX + name
        orig = mesh.color_attributes.get(orig_name)
        if orig is None or orig.domain != domain \
                or len(orig.data) * 4 != len(buf):
            if orig is not None:
                mesh.color_attributes.remove(orig)
            orig = mesh.color_attributes.new(orig_name, data_type, domain)
        orig.data.foreach_set("color", buf)
        count += 1
    return count


def _restore_attributes(context=None):
    """Copy bf_orig_* back over their attributes on tagged mesh
    objects only (baked attributes are a tagged-object affair).
    Returns (attributes restored, meshes touched)."""
    entries, _notes = _tagged_objects(context)
    restored, meshes = 0, set()
    for obj in (e["obj"] for e in entries):
        if obj.type != "MESH" or obj.data is None:
            continue
        mesh = obj.data
        if mesh.name in meshes:
            continue
        for attr in list(mesh.color_attributes):
            if not attr.name.startswith(ORIG_PREFIX):
                continue
            target = mesh.color_attributes.get(
                attr.name[len(ORIG_PREFIX):])
            if target is None or len(target.data) != len(attr.data):
                continue
            target.data.foreach_set("color", _attr_array(attr))
            restored += 1
            meshes.add(mesh.name)
    return restored, len(meshes)


def _hue_lerp(h0, h1, t):
    delta = (h1 - h0 + 0.5) % 1.0 - 0.5
    return (h0 + delta * t) % 1.0


def _recolor_one(r, g, b, entry):
    """Remap one baked colour toward a theme entry. Hue pull scales
    with baked saturation (grey/dark rim stays put); saturation and
    value scale by the genre's attr factors. Values >1 (hot glow)
    keep their headroom."""
    v_max = max(r, g, b)
    scale = v_max if v_max > 1.0 else 1.0
    h, s, v = colorsys.rgb_to_hsv(r / scale, g / scale, b / scale)
    pull = entry["hue_pull"] * _clamp01(s * 1.6)
    h = _hue_lerp(h, entry["hue"], pull)
    s = _clamp01(s * entry["attr_sat"])
    v = _clamp01(v * entry["attr_val"])
    nr, ng, nb = colorsys.hsv_to_rgb(h, s, v)
    return nr * scale, ng * scale, nb * scale


def _blend_entries(a, b, t):
    """Interpolate two theme entries (object feel -> glow by mask)."""
    if t <= 0.0:
        return a
    if t >= 1.0:
        return b
    out = dict(a)
    out["hue"] = _hue_lerp(a["hue"], b["hue"], t)
    for key in ("hue_pull", "attr_sat", "attr_val"):
        out[key] = a[key] + (b[key] - a[key]) * t
    return out


def _recolor_mesh_attributes(mesh, feel, theme, locked=()):
    """Recolor every baked colour attribute on one mesh from its
    bf_orig_* snapshot. Returns (attributes, vertices)."""
    # Capture current values BEFORE snapshot: a locked glow feel must
    # keep its baked vein colours exactly as they are now, even when
    # they live on a non-glow object (stress-test find, 2026-12-17).
    current = {a.name: _attr_array(a) for a in mesh.color_attributes
               if not a.name.startswith(ORIG_PREFIX)}
    _snapshot_attributes(mesh)
    glow_entry = theme["feels"]["glow"]
    # Glow attributes take the glow feel's EMISSION hue at full pull.
    glow_attr_entry = dict(glow_entry, hue=glow_entry["glow_hue"],
                           hue_pull=max(glow_entry["hue_pull"], 0.9))
    base_entry = theme["feels"][feel]
    mask = None
    mask_attr = mesh.attributes.get("vein_mask")
    if mask_attr is not None and mask_attr.data_type == "FLOAT":
        from array import array
        mask = array("f", [0.0]) * len(mask_attr.data)
        mask_attr.data.foreach_get("value", mask)
    attrs_done, verts_done = 0, 0
    for attr in list(mesh.color_attributes):
        if attr.name.startswith(ORIG_PREFIX):
            continue
        orig = mesh.color_attributes.get(ORIG_PREFIX + attr.name)
        if orig is None or len(orig.data) != len(attr.data):
            continue
        src = _attr_array(orig)
        is_glow = any(word in attr.name.lower()
                      for word in ("glow", "emission", "emit"))
        use_mask = (mask is not None and not is_glow
                    and len(mask) == len(attr.data)
                    and attr.domain == "POINT")
        if is_glow and "glow" in locked:
            continue  # locked glow: baked veins untouched, wherever they live
        out = src[:]
        for i in range(len(attr.data)):
            j = i * 4
            if is_glow:
                entry = glow_attr_entry
            elif use_mask:
                entry = _blend_entries(base_entry, glow_attr_entry,
                                       _clamp01(mask[i]))
            else:
                entry = base_entry
            out[j], out[j + 1], out[j + 2] = _recolor_one(
                src[j], src[j + 1], src[j + 2], entry)
            if use_mask and "glow" in locked:
                # Vein cores (mask->1) keep their current colour;
                # surrounding surface takes the new base theme.
                cur = current.get(attr.name)
                if cur is not None and len(cur) == len(out):
                    m = _clamp01(mask[i])
                    for k in range(3):
                        out[j + k] = out[j + k] * (1.0 - m) + cur[j + k] * m
            # alpha (out[j+3]) untouched
        attr.data.foreach_set("color", out)
        attrs_done += 1
        verts_done += len(attr.data)
    return attrs_done, verts_done


# ---------------------------------------------------------------------------
# Apply: materials (Principled inputs, linked skipped) + baked
# attributes (remapped from snapshot). Locked feels untouched.
# ---------------------------------------------------------------------------
def _set_input(bsdf, names, value):
    for name in names:
        if name in bsdf.inputs and not bsdf.inputs[name].links:
            bsdf.inputs[name].default_value = value
            return True
    return False


def apply_theme(context, genre, seed, locked=()):
    scene = context.scene
    by_role, notes = scan_scene(context)
    by_obj, obj_notes = scan_objects(context)
    notes = list(dict.fromkeys(notes + obj_notes))  # dedupe undefined
    if not by_role and not by_obj:
        return ("No tagged objects found -- build a Weird piece first "
                "(object tags: bf_component / bf_feel / bf_recipe; "
                "name and material tags alone do not count).")
    defs, sources, errors = load_genre_defs(context)
    theme = theme_for(genre, seed, defs[genre])
    todo = [m for role, mats in by_role.items()
            if ROLE_TO_FEEL[role] not in locked for m in mats]
    _snapshot(scene, todo)
    edited, skipped = 0, 0
    for role, mats in by_role.items():
        if ROLE_TO_FEEL[role] in locked:
            continue
        t = theme[role]
        for mat in mats:
            mat.diffuse_color = (*t["color"], 1.0)
            bsdf = _principled(mat)
            if bsdf is None:
                skipped += 1
                continue
            base_in = bsdf.inputs.get("Base Color")
            tinted = False
            if base_in is not None and base_in.links:
                src = base_in.links[0].from_node
                if src.type == "MIX_RGB" and src.blend_type == "MULTIPLY" \
                        and not src.inputs["Color1"].links:
                    src.inputs["Color1"].default_value = (*t["color"], 1.0)
                    tinted = True
            if not tinted and not _set_input(
                    bsdf, ["Base Color"], (*t["color"], 1.0)):
                skipped += 1
            _set_input(bsdf, ["Roughness"],
                       max(0.03, 1.0 - t["gloss"] * 0.97))
            _set_input(bsdf, ["Coat Weight", "Clearcoat"], t["gloss"] * 0.8)
            _set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"],
                       max(0.03, 1.0 - t["gloss"]))
            _set_input(bsdf, ["Subsurface Weight", "Subsurface"], t["sss"])
            if not _set_input(bsdf, ["Emission Color", "Emission"],
                              (*t["emission"], 1.0)):
                skipped += 1
            if not _set_input(bsdf, ["Emission Strength"],
                              t["emission_strength"]):
                skipped += 1
            edited += 1
    attr_count, vert_count = 0, 0
    for feel, objs in by_obj.items():
        if feel in locked:
            continue
        for obj, _role in objs:
            a, v = _recolor_mesh_attributes(obj.data, feel, theme, locked)
            attr_count += a
            vert_count += v
    meta = theme["_meta"]
    status = (f"{defs[genre]['label']} {seed_text(genre, seed)}: "
              f"{edited} material(s) themed, {meta['harmony']} harmony, "
              f"base hue {meta['base_hue']:.2f}")
    if attr_count:
        status += (f"; {attr_count} baked attribute(s) recolored "
                   f"({vert_count} verts, veins included)")
    if sources[genre] != "embedded":
        status += f"; genre from {sources[genre]}"
    if locked:
        status += f"; locked: {', '.join(sorted(locked))}"
    if skipped:
        status += f"; {skipped} linked input(s) left alone"
    if errors:
        status += f"; genre JSON problems: {errors[0]}"
        if len(errors) > 1:
            status += f" (+{len(errors) - 1} more)"
    undefined = [n for n in notes if n.startswith("undefined component")]
    other = [n for n in notes if not n.startswith("undefined component")]
    if undefined:
        status += "; " + "; ".join(undefined)
    if other:
        status += "; " + "; ".join(other[:2])
    return status


# ---------------------------------------------------------------------------
# History stack: [{genre, seed, locked:[feels]}, ...] + index, on scene.
# v0.1 entries locked roles; those map to their feels on the way in.
# ---------------------------------------------------------------------------
def _history(scene):
    try:
        data = json.loads(scene.get(K_HISTORY) or "{}")
        return data.get("stack", []), data.get("index", -1)
    except (ValueError, TypeError):
        return [], -1


def _push_history(scene, genre, seed, locked):
    stack, index = _history(scene)
    stack = stack[:index + 1]
    entry = dict(genre=genre, seed=seed, locked=sorted(locked))
    if not stack or stack[-1] != entry:
        stack.append(entry)
    stack = stack[-50:]
    scene[K_HISTORY] = json.dumps(dict(stack=stack, index=len(stack) - 1))


def _locked_feels(props):
    return {f for f in FEEL_ORDER if getattr(props, f"lock_{f}", False)}


def _apply_and_record(context, props, genre, seed, push=True):
    locked = _locked_feels(props)
    status = apply_theme(context, genre, seed, locked)
    props.genre, props.seed = genre, seed
    props.seed_text = seed_text(genre, seed)
    props.status = status
    scene = context.scene
    scene[K_GENRE], scene[K_SEED] = genre, seed
    if push:
        _push_history(scene, genre, seed, locked)
    return status


def _step_history(context, props, delta):
    scene = context.scene
    stack, index = _history(scene)
    new_index = index + delta
    if not (0 <= new_index < len(stack)):
        return None
    entry = stack[new_index]
    scene[K_HISTORY] = json.dumps(dict(stack=stack, index=new_index))
    locked = {ROLE_TO_FEEL.get(x, x) for x in entry.get("locked", [])}
    for feel in FEEL_ORDER:
        setattr(props, f"lock_{feel}", feel in locked)
    return _apply_and_record(context, props, entry["genre"],
                             entry["seed"], push=False)


def _fresh_seed():
    return random.SystemRandom().randrange(1, 100_000_000)


# ---------------------------------------------------------------------------
# Properties / preferences / operators / panel
# ---------------------------------------------------------------------------
class GenreRerollPreferences(bpy.types.AddonPreferences):
    bl_idname = __name__
    genre_folder: bpy.props.StringProperty(
        name="Genre JSON folder", subtype="DIR_PATH", default="",
        description="Folder holding genre-pretty.json / genre-horror.json "
                    "/ genre-grotesque.json. Empty = ~/BioForge Materials, "
                    "then embedded defaults")

    def draw(self, context):
        self.layout.prop(self, "genre_folder")


class GenreRerollProps(bpy.types.PropertyGroup):
    __annotations__ = {
        "genre": bpy.props.EnumProperty(
            name="Genre",
            items=[(g, GENRES[g]["label"], "") for g in GENRE_ORDER],
            default="pretty"),
        "seed": bpy.props.IntProperty(name="Seed", default=0, min=0),
        "seed_text": bpy.props.StringProperty(
            name="Seed (copy/paste)",
            description="Copyable seed, e.g. horror-48151623. Paste one "
                        "here and press Apply Seed to reproduce a look",
            default=""),
        "genre_folder": bpy.props.StringProperty(
            name="Genre JSON folder", subtype="DIR_PATH", default="",
            description="Folder with genre-*.json recipes. Empty = "
                        "add-on preferences folder, then "
                        "~/BioForge Materials, then embedded defaults"),
        "status": bpy.props.StringProperty(name="Status", default=""),
        **{f"lock_{f}": bpy.props.BoolProperty(
            name=f"Lock {FEELS[f]['label']}",
            description=f"Leave {FEELS[f]['label']} ({FEELS[f]['blurb']}) "
                        f"untouched -- materials and baked attributes",
            default=False) for f in FEEL_ORDER},
    }


class GENREREROLL_OT_genre(bpy.types.Operator):
    """Apply this genre, keeping the current seed (fresh seed if none)"""
    bl_idname = "genre_reroll.genre"
    bl_label = "Apply Genre"
    bl_options = {"REGISTER", "UNDO"}
    genre: bpy.props.EnumProperty(
        items=[(g, GENRES[g]["label"], "") for g in GENRE_ORDER])

    def execute(self, context):
        props = context.scene.genre_reroll_props
        seed = props.seed or _fresh_seed()
        self.report({"INFO"}, _apply_and_record(
            context, props, self.genre, seed))
        return {"FINISHED"}


class GENREREROLL_OT_reroll(bpy.types.Operator):
    """Roll a fresh seed in the current genre"""
    bl_idname = "genre_reroll.reroll"
    bl_label = "Reroll"
    bl_options = {"REGISTER", "UNDO"}
    seed: bpy.props.IntProperty(
        name="Seed override", default=-1,
        description="-1 rolls a fresh seed (tests pass an exact seed)")

    def execute(self, context):
        props = context.scene.genre_reroll_props
        seed = self.seed if self.seed >= 0 else _fresh_seed()
        self.report({"INFO"}, _apply_and_record(
            context, props, props.genre, seed))
        return {"FINISHED"}


class GENREREROLL_OT_history(bpy.types.Operator):
    """Step back/forward through previous rolls"""
    bl_idname = "genre_reroll.history"
    bl_label = "History"
    bl_options = {"REGISTER", "UNDO"}
    delta: bpy.props.IntProperty(default=-1)

    def execute(self, context):
        props = context.scene.genre_reroll_props
        status = _step_history(context, props, self.delta)
        if status is None:
            self.report({"WARNING"}, "Nothing that way in history")
            return {"CANCELLED"}
        self.report({"INFO"}, status)
        return {"FINISHED"}


class GENREREROLL_OT_apply_seed(bpy.types.Operator):
    """Apply the pasted seed text, e.g. horror-48151623"""
    bl_idname = "genre_reroll.apply_seed"
    bl_label = "Apply Seed"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        props = context.scene.genre_reroll_props
        parsed = parse_seed_text(props.seed_text)
        if parsed is None:
            self.report({"WARNING"},
                        "Seed text not understood -- want e.g. "
                        "horror-48151623")
            return {"CANCELLED"}
        genre, seed = parsed
        self.report({"INFO"}, _apply_and_record(
            context, props, genre or props.genre, seed))
        return {"FINISHED"}


class GENREREROLL_OT_copy_seed(bpy.types.Operator):
    """Copy the current seed text to the clipboard"""
    bl_idname = "genre_reroll.copy_seed"
    bl_label = "Copy Seed"

    def execute(self, context):
        props = context.scene.genre_reroll_props
        text = props.seed_text or seed_text(props.genre, props.seed)
        context.window_manager.clipboard = text
        self.report({"INFO"}, f"Copied {text}")
        return {"FINISHED"}


class GENREREROLL_OT_restore(bpy.types.Operator):
    """Restore materials AND baked attributes to the original snapshot"""
    bl_idname = "genre_reroll.restore"
    bl_label = "Restore Original"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        props = context.scene.genre_reroll_props
        restored, missing = _restore_materials(context.scene)
        attr_restored, meshes = _restore_attributes(context)
        if not restored and not missing and not attr_restored:
            self.report({"WARNING"}, "No snapshot yet -- nothing to restore")
            return {"CANCELLED"}
        status = (f"Restored {restored} material(s) and "
                  f"{attr_restored} baked attribute(s) on {meshes} "
                  f"mesh(es) to original")
        if missing:
            status += f"; missing (renamed/deleted): {', '.join(missing)}"
        props.status = status
        self.report({"INFO"}, status)
        return {"FINISHED"}


class GENREREROLL_OT_snapshot(bpy.types.Operator):
    """Make the current look (materials + baked attributes) the new
    'original' for Restore"""
    bl_idname = "genre_reroll.snapshot"
    bl_label = "Re-snapshot Original"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        by_role, _notes = scan_scene(context)
        by_obj, _onotes = scan_objects(context)
        mats = [m for ms in by_role.values() for m in ms]
        if not mats and not by_obj:
            self.report({"WARNING"}, "No tagged components to snapshot")
            return {"CANCELLED"}
        n = _snapshot(context.scene, mats, force=True)
        attr_n = sum(_snapshot_attributes(obj.data, force=True)
                     for objs in by_obj.values() for obj, _r in objs)
        status = (f"Snapshotted {n} material(s) + {attr_n} baked "
                  f"attribute(s) as the new original")
        context.scene.genre_reroll_props.status = status
        self.report({"INFO"}, status)
        return {"FINISHED"}


class GENREREROLL_OT_reload_genres(bpy.types.Operator):
    """Re-read genre JSON files and report where each genre came from"""
    bl_idname = "genre_reroll.reload_genres"
    bl_label = "Reload Genre JSONs"

    def execute(self, context):
        _defs, sources, errors = load_genre_defs(context)
        status = "; ".join(f"{g}: {sources[g]}" for g in GENRE_ORDER)
        if errors:
            status += f"; problems: {errors[0]}"
        context.scene.genre_reroll_props.status = status
        self.report({"INFO"}, status)
        return {"FINISHED"}


class GENREREROLL_OT_write_samples(bpy.types.Operator):
    """Write editable genre-*.json samples into the genre folder
    (panel folder, else ~/BioForge Materials)"""
    bl_idname = "genre_reroll.write_sample_genres"
    bl_label = "Write Sample Genre JSONs"

    def execute(self, context):
        props = context.scene.genre_reroll_props
        folder = (bpy.path.abspath(props.genre_folder)
                  if props.genre_folder
                  else os.path.expanduser("~/BioForge Materials"))
        try:
            paths = write_sample_genres(folder)
        except OSError as exc:
            self.report({"WARNING"}, f"Could not write samples: {exc}")
            return {"CANCELLED"}
        status = f"Wrote {len(paths)} genre JSONs to {folder}"
        props.status = status
        self.report({"INFO"}, status)
        return {"FINISHED"}


class GENREREROLL_PT_panel(bpy.types.Panel):
    bl_label = "Genre Reroll"
    bl_idname = "GENREREROLL_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Genre Reroll"

    def draw(self, context):
        layout = self.layout
        props = context.scene.genre_reroll_props
        feels, _notes = scan_feels(context)

        row = layout.row(align=True)
        for genre in GENRE_ORDER:
            op = row.operator("genre_reroll.genre",
                              text=GENRES[genre]["label"],
                              depress=(props.genre == genre
                                       and props.seed > 0))
            op.genre = genre
        row = layout.row(align=True)
        row.operator("genre_reroll.reroll", text="Reroll",
                     icon="FILE_REFRESH")
        back = row.operator("genre_reroll.history", text="Back",
                            icon="LOOP_BACK")
        back.delta = -1
        fwd = row.operator("genre_reroll.history", text="Forward",
                           icon="LOOP_FORWARDS")
        fwd.delta = 1

        row = layout.row(align=True)
        row.prop(props, "seed_text", text="Seed")
        row.operator("genre_reroll.copy_seed", text="", icon="COPYDOWN")
        layout.operator("genre_reroll.apply_seed",
                        text="Apply Pasted Seed")

        box = layout.box()
        if not feels:
            box.label(text="No tagged components in scene yet.",
                      icon="INFO")
            box.label(text="Build a Weird piece, or tag objects with")
            box.label(text="bf_component / bf_feel / bf_recipe")
            box.label(text="(name/material tags alone do not count)")
        else:
            box.label(text="Feels present (lock = leave alone):")
            for feel, entry in feels.items():
                row = box.row()
                row.prop(props, f"lock_{feel}", text="")
                roles = ", ".join(sorted(entry["roles"]))
                row.label(text=f"{FEELS[feel]['label']} -- {roles} "
                               f"({entry['materials']} mat, "
                               f"{entry['objects']} tagged obj)")
            undefined = undefined_components(context)
            if undefined:
                box.label(text="Undefined components (heuristic feel): "
                          + ", ".join(f"{c} -> {f}" for c, f in
                                      sorted(undefined.items())),
                          icon="QUESTION")

        layout.prop(props, "genre_folder", text="Genre JSONs")
        row = layout.row(align=True)
        row.operator("genre_reroll.reload_genres", text="Reload JSONs")
        row.operator("genre_reroll.write_sample_genres",
                     text="Write Samples")

        row = layout.row(align=True)
        row.operator("genre_reroll.restore", text="Restore Original",
                     icon="LOOP_BACK")
        row.operator("genre_reroll.snapshot", text="Re-snapshot")
        if props.status:
            layout.label(text=props.status, icon="INFO")


CLASSES = (GenreRerollPreferences, GenreRerollProps,
           GENREREROLL_OT_genre, GENREREROLL_OT_reroll,
           GENREREROLL_OT_history, GENREREROLL_OT_apply_seed,
           GENREREROLL_OT_copy_seed, GENREREROLL_OT_restore,
           GENREREROLL_OT_snapshot, GENREREROLL_OT_reload_genres,
           GENREREROLL_OT_write_samples, GENREREROLL_PT_panel)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.genre_reroll_props = bpy.props.PointerProperty(
        type=GenreRerollProps)


def unregister():
    del bpy.types.Scene.genre_reroll_props
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    try:
        register()
    except (ValueError, RuntimeError):
        unregister()
        register()
    print("Genre Reroll: panel registered -- press N in the 3D Viewport, "
          "'Genre Reroll' tab.")
