# make_weird_iris_portal.py — BioForge iris portal, grown as ONE unit.
# This file is BOTH a Blender add-on (install the .zip, enable it, then
# press N in the 3D Viewport -> "Weird Iris" tab) and a plain script
# (Scripting workspace -> Open -> Run Script builds immediately).
#
# What it builds:
#   * Pedestal from Adam's equations: r(y)=R*(1-sqrt(y/H)), ellipse
#     squash s_z in depth, sliced flat at y=Y_cut.
#   * Oval torus ring seated deep into the pedestal + root-grip swellings.
#   * TRUE fusion: pedestal+ring+roots are voxel-remeshed into ONE
#     continuous skin (smooth-union style, fat fillet = Fusion slider),
#     then relaxed. No intersection seam, no playdoh joint.
#   * Organic pass AFTER fusion (press "Grow Organic Skin"): bark ridges
#     with noise warp + patch breakup (not corrugation), gnarls, knots,
#     and veins UNDER the skin — carved channels with green emission
#     bleeding through, true recursive branching from pedestal trunks up
#     into the ring, pulse travelling by branch depth (animated).
#   * Petals + cat's-eye membrane + resin rim. door_open phases
#     OVERLAP (v1.11): petals furl 0..0.75 while the membrane slit
#     starts widening at 0.35 and finishes at 1 -- separate timers,
#     plain-word sliders in Door + Pulse.
#
# v1.11: overlapping door timers (Adam, 2026-12-17: petals seemed
# to stop halfway because phase 1 ended before the iris began;
# "wire the timers up separately, let the petals continue to
# unfurl while the iris begins to open"). Petals now furl over
# door_open 0..0.75 (stagger window scaled to fit, last petal
# finishes exactly at the end slider) and the membrane slit
# widens 0.35..1, so at door half the slit is already parting
# while late petals are still coiling. Sliders in Door + Pulse:
# "Petals finish opening at" (default 0.75) and "Iris slit
# starts opening at" (default 0.35), both live on door_open;
# House Door Preset sets both. Set end 0.5 / start 0.5 to get
# the old sequential two-phase back. Applies to both variants
# (pedestal swing shares the petal timer).
#
# v1.10: house petal FURL (Adam, 2026-12-17: flat closed shield
# against the iris, coiled open -- "end the furling at 3/4 furled").
# The one-petal practice piece flipped: instead of swinging rigid
# blades + uniform curl, a roll FRONT travels base -> tip (tip coils
# LAST), curvature behind the front, flat ahead of it, ending 3/4
# furled (~270 deg tip roll back over the ring). Four morph keys
# (furl025/050/075/100) crossfaded per petal, staggered, both faces;
# house swing is gone (the coil does the work). "Petal furl
# (degrees)" slider, default 270. Membrane slit still phase 2.
# Pedestal variant unchanged (furl 0, swing as before).
# v1.9: petal curl direction fix (Adam, 2026-12-17: "petals seem
# to curl the wrong way, in toward the opening instead of out and
# away, around the ring... they could curl more"). The v1.8 curl
# offset (+local Y) pointed down/inward once a petal had swung
# toward the viewer; flipped to -local Y so tips roll OUTWARD over
# the frame, curvature is now the "Petal curl back" slider
# (default 3.6, was hardcoded 1.85 -- tip rolls ~223 degrees at
# house petal length), and the house swing is tuned to 1.75 rad
# with petal bases sitting proud of the frame face, so each
# face's petals unfurl out around the ring on their OWN side
# (a deeper swing rolled front petals behind the plane and let
# the back set invade the front view). Stagger unchanged.
# v1.13: centre drop (Adam, 2026-12-17): house centre
# 1.27 -> 1.25 m, so iris outer top 2.48 m leaves a 35 mm wall
# band above the CSG hole (top 2.465 at default overlap) instead
# of the 15 mm tangent sliver. Outer bottom 0.02 m, aperture
# bottom 0.32 m / top 2.18 m. Homestead IRIS_CENTRE_Z matches.
# v1.12: dimension ruling (Adam, 2026-12-17): walls are 2.5x2.5 m
# standard panels, iris socketed into ONE panel. People 1.7-1.8 m,
# doors ~2 m, so the house torus is thicker and taller: tube 0.15,
# oval 1.08, outer 2.30 wide x 2.46 tall, centre 1.25 m, inner
# opening ~1.86 m tall. Homestead socket filler matches this
# ellipse (IRIS_OUTER_RX/RZ there) -- keep the two in step.
# v1.8: HOUSE variant (Adam, 2026-12-17). The pedestal trunk is for
# the wilderness/Departure portal; a house door needs a flat
# threshold you step over, not climb. House = web-version scale:
# frame torus radius 1.0 m, tube 0.12, 2.24 m across, centre 1.2 m,
# bottom ~0.08 m, flat root sill fused under it, no pedestal.
# Petals CURL BACK over the portal (curl shape key, staggered per
# petal) instead of just swinging/hiding; membrane slit is now an
# "open" shape key (tendons too) so door_open exports as real
# glTF animation/morphs, two-phase as ever: petals 0..0.5, slit
# 0.5..1. Pedestal variant unchanged in shape/pose (curl 0 there).
# v1.7: object tagging retrofit (materials library v2.1.0). Every
# generated piece is tagged at build with bf_component (what the part
# IS: portal_skin / petal / membrane / tendon / rim -- not just its
# recipe), bf_feel (barky / soft / glorpy / sinewy) and bf_recipe
# (bark / petal / membrane / vein / resin; bf_material kept as the
# legacy alias), plus bf_owner. bf_tag_collection runs as a safety
# net at the end of build_all / regrow / petal rebuild so nothing in
# the WeirdIrisPortal collection ships untagged. Component is
# "portal_skin", not plain "skin": bf_present_recipes counts
# bf_component values that match recipe names, and plain "skin"
# would invent a Skin dial this portal does not use (its skin IS
# bark). Undefined components (no defined feel in the library,
# heuristic feel assigned, reported by bf_undefined_components()):
# portal_skin -> barky, rim -> glorpy.
# v1.6: runtime materials (library v2). Recipes can live as .json
# in a folder picked in the add-on preferences (or ~/BioForge
# Materials); folder values override the embedded recipes with no
# zip rebuild -- Reload Materials button in the accordion, plus
# auto-rescan on panel draw / build / slider refresh. Dials are
# pre-registered for every embedded recipe (no RECIPES_USED
# restriction) so any folder override has sliders; the accordion
# is smart: only components present in the scene show (builders
# bf_tag_object every piece: bark skin, petal, membrane, vein
# tendons, resin rim), Show all overrides. Missing folder falls
# back to embedded recipes + established palette, exactly as v1.5.
# _sync_palette scans the folder first and skips folder-sourced
# recipes, so a folder colour is never stomped by the palette.
# v1.5: shared BioForge materials. The canonical library
# (bioforge-materials/bioforge_materials.py) is embedded verbatim
# between the BIOFORGE MATERIALS markers by sync_materials.py; edit
# it there, never the embedded copy. Materials accordion gives
# Gloss / Colour / Subsurface dials per recipe used (bark, petal,
# membrane, vein, resin -- no skin recipe: no flesh component, the
# grown skin IS bark). Dials are LIVE: they re-apply to this
# add-on's tagged materials with no rebuild, and _bf_apply skips
# linked inputs, so vertex-colour veins + pulse drivers survive.
# Colour dials start synced to the established palette below (only
# while still at the recipe default, so a user colour is never
# stomped by a rebuild); gloss/subsurface take the shared defaults
# (plants matte, resin glossy/translucent).
# v1.4: veins live IN THE MATERIAL wherever they appear (Adam: tubes
# obscured the pulse). All vein tube geometry deleted -- skin vessels,
# petal vein tubes, membrane vein tubes. The branching network is
# baked into vertex attributes (Col dark-rim/green-core, vein_glow,
# vein_mask, pulse_phase by branch depth) + carved channel
# displacement, and the shader pulses emission by depth. Skin is
# subdivided once after fusion so attribute veins resolve instead of
# aliasing into dashes. Membrane tendon cords stay, subtle.
# v1.1: portal width, petal count/width/veins, membrane veins/tendons,
# per-section materials + viewport forced to Material Preview (Solid mode
# hides node colour/veins -- that was the 'nothing has colour' bug).
# v1.3: petals on BOTH sides (portal is enterable either way; both
# sets unfurl in door_open phase 1, membrane slit phase 2), resin rim
# both faces, membrane tendon/vein tubes both faces. Pulse made
# VISIBLE: the vessel/petal/membrane vein materials now pulse too
# (v1.2 only the faint skin glow did, and the timeline was not
# playing), Build auto-plays the timeline, Play/Pause button in panel.
# v1.2: veins are a parametric branching network ON the surfaces --
# trunks rise the pedestal, cross the fusion seam and climb both arcs
# of the ring, front AND back, as narrow carved channels with green
# glow under the skin (not blotches). Organic sliders are LIVE
# (debounced auto-regrow; no Grow poke). Petals and membrane get real
# vein/tendon tube geometry, not just vertex colour.
bl_info = {
    "name": "BioForge Weird Iris Portal",
    "author": "Adam Bailey / Marlowe",
    "version": (1, 13, 2),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > Weird Iris; Add > Mesh",
    "description": "Parametric iris portal grown as one fused organic unit, with sliders",
    "category": "Add Mesh",
}

import bpy, math, random
from mathutils import Vector, Matrix

# === BIOFORGE MATERIALS BEGIN (synced from bioforge_materials.py; edit there) ===
# bioforge_materials.py -- canonical shared BioForge material library.
# Synced verbatim into each Weird addon between BIOFORGE MATERIALS markers
# by sync_materials.py, so every addon zip stays a single installable file
# with no dependency on this file at runtime. Edit HERE, then run sync.
#
# Runtime materials (v2): recipes can also live as .json files in a folder
# the user picks in the addon preferences. Search order (highest wins):
#   1. preference folder  (AddonPreferences.materials_folder, picker in
#      preferences AND in the Materials accordion)
#   2. ~/BioForge Materials
#   3. embedded recipes below (fallback -- a lean zip works alone)
# Drop a <recipe>.json in the folder and it appears in / overrides the
# panel with no zip rebuild: the folder is re-scanned (mtime cache) on
# panel draw, on build (bf_make_material) and on slider refresh, and the
# Reload Materials button forces it. Each addon carries its own embedded
# copy of this library, so each scans independently; the folder is the
# shared source of truth, and a folder set in ANY BioForge addon's
# preferences is honoured by the others.
#
# Snap-on usage in an addon:
#   BF_OWNER = "myaddon"
#   def _mat_update(self, context): bf_refresh_materials(self, BF_OWNER)
#   class MyProps(bpy.types.PropertyGroup):
#       __annotations__ = {**own_props,
#                          **bf_material_annotations(update=_mat_update)}
#   # bf_material_annotations() with no recipe list pre-registers dials
#   # for every embedded recipe, so folder overrides always have sliders.
#   # (A brand-new folder-only recipe name cannot gain RNA dials at
#   # runtime; it draws read-only from its JSON and still applies.)
#   class MyPreferences(bpy.types.AddonPreferences):
#       bl_idname = __name__
#       __annotations__ = {**own_prefs, **bf_preference_annotations()}
#       def draw(self, context): bf_draw_preferences(self.layout, self)
#   CLASSES = (..., bf_make_reload_operator(BF_OWNER, "myaddon_props"))
#   def register():
#       bf_configure(owner=BF_OWNER, module=__name__,
#                    scene_attr="myaddon_props")
#       ... register CLASSES, PointerProperty ...
#   mat = bf_make_material("MyThing_Shell", "carapace", props, owner=BF_OWNER)
#   bf_tag_object(obj, "carapace", owner=BF_OWNER)   # smart-attach tag
#   # Materials accordion sub-panel draw():
#   bf_draw_materials(self.layout, props, owner=BF_OWNER, context=context)
#
# Tagging convention (smart GUI): EVERY generated object is tagged at
# build time with three custom props:
#   bf_component = what the part is      ("petal", "root", "chamber")
#   bf_feel      = how it feels          ("soft", "barky", "glorpy")
#   bf_recipe    = material recipe       ("petal", "bark", "membrane")
# (bf_material is kept as a legacy alias of bf_recipe.) The accordion
# shows only components actually present, counted from TAGGED OBJECTS
# in the scene only -- unused materials in bpy.data never count, and a
# material tag on an untagged object does not either. Objects tagged
# bf_owner for a different addon are ignored by that addon's accordion.
# Nothing tagged yet (pre-build) shows everything so dials can be
# pre-tuned; a "Show all" checkbox overrides the filter. Components
# with no defined feel get a sensible heuristic feel (bf_feel_for) and
# are recorded in bf_undefined_components() so they can be reported
# and defined properly later -- undefined is OK, untagged is not.
import bpy
import json
import os
import re

BF_MATERIALS_VERSION = "2.2.2"
BF_HOME_FOLDER_NAME = "BioForge Materials"   # ~/BioForge Materials

# Embedded fallback recipes. One per component kind.
# gloss: 0 matte .. 1 mirror-wet.
# Defaults preserve the established look: carapace/resin glossy, plants matte.
BF_RECIPES = {
    "carapace": dict(label="Carapace (glossy shell)", color=(0.16, 0.10, 0.07),
                     gloss=0.85, subsurface=0.05, clearcoat=0.9,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    "bark":     dict(label="Bark / rootwood", color=(0.24, 0.16, 0.10),
                     gloss=0.08, subsurface=0.0, clearcoat=0.0,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    "moss":     dict(label="Moss", color=(0.13, 0.32, 0.10),
                     gloss=0.02, subsurface=0.25, clearcoat=0.0,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    "leaf":     dict(label="Leaf", color=(0.16, 0.42, 0.14),
                     gloss=0.22, subsurface=0.35, clearcoat=0.0,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    "vine":     dict(label="Vine", color=(0.20, 0.30, 0.12),
                     gloss=0.18, subsurface=0.15, clearcoat=0.0,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    "membrane": dict(label="Membrane (wet)", color=(0.45, 0.20, 0.22),
                     gloss=0.65, subsurface=0.60, clearcoat=0.4,
                     transmission=0.15, emission=(0, 0, 0), emission_strength=0.0),
    "resin":    dict(label="Resin (translucent)", color=(0.85, 0.45, 0.08),
                     gloss=0.88, subsurface=0.20, clearcoat=0.7,
                     transmission=0.55, emission=(0.35, 0.12, 0.0),
                     emission_strength=0.15),
    "bone":     dict(label="Bone (satin)", color=(0.82, 0.76, 0.62),
                     gloss=0.42, subsurface=0.10, clearcoat=0.0,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    "vein":     dict(label="Vein glow", color=(0.10, 0.35, 0.12),
                     gloss=0.55, subsurface=0.30, clearcoat=0.2,
                     transmission=0.0, emission=(0.15, 0.85, 0.25),
                     emission_strength=1.2),
    "petal":    dict(label="Petal", color=(0.42, 0.20, 0.55),
                     gloss=0.38, subsurface=0.45, clearcoat=0.1,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    "skin":     dict(label="Skin / shell flesh", color=(0.35, 0.28, 0.18),
                     gloss=0.30, subsurface=0.35, clearcoat=0.1,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    # Feel-coverage recipes (2026-12-17): one plain-word recipe per
    # feel that used to live only in Godot feel_office. Effect-family
    # feels (stinky/drippy) get a colour/material cue here only --
    # Blender tags, Godot performs the particles. Reroll before bake:
    # baked textures carry final colour.
    "slick_skin": dict(label="Slick skin (slippery)", color=(0.18, 0.38, 0.34),
                     gloss=0.92, subsurface=0.45, clearcoat=0.6,
                     transmission=0.05, emission=(0, 0, 0), emission_strength=0.0),
    "sap":      dict(label="Sap (sticky)", color=(0.72, 0.42, 0.10),
                     gloss=0.78, subsurface=0.25, clearcoat=0.5,
                     transmission=0.35, emission=(0.30, 0.14, 0.0),
                     emission_strength=0.08),
    "husk":     dict(label="Husk (crunchy)", color=(0.55, 0.42, 0.24),
                     gloss=0.12, subsurface=0.05, clearcoat=0.0,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    "thorn":    dict(label="Thorn (pokey)", color=(0.48, 0.22, 0.14),
                     gloss=0.45, subsurface=0.10, clearcoat=0.2,
                     transmission=0.0, emission=(0, 0, 0), emission_strength=0.0),
    "rot":      dict(label="Rot (stinky cue)", color=(0.30, 0.34, 0.12),
                     gloss=0.35, subsurface=0.30, clearcoat=0.1,
                     transmission=0.0, emission=(0.18, 0.30, 0.05),
                     emission_strength=0.10),
    "nectar":   dict(label="Nectar (drippy cue)", color=(0.80, 0.55, 0.16),
                     gloss=0.90, subsurface=0.35, clearcoat=0.6,
                     transmission=0.50, emission=(0.35, 0.20, 0.03),
                     emission_strength=0.10),
}
BF_EMBEDDED_RECIPES = BF_RECIPES

# Base for a folder-only recipe that omits fields.
_BF_RECIPE_DEFAULTS = dict(label=None, color=(0.5, 0.5, 0.5), gloss=0.3,
                           subsurface=0.0, clearcoat=0.0, transmission=0.0,
                           emission=(0, 0, 0), emission_strength=0.0)
_BF_FIELDS = tuple(_BF_RECIPE_DEFAULTS)
_BF_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
_BF_TAG_RE = re.compile(r"\[([a-z0-9][a-z0-9_-]*)\]", re.I)

# Per-addon runtime state (each embedded copy has its own).
_BF = dict(
    owner="", module="", scene_attr="",
    folder_override=None,        # bf_set_materials_folder() / tests
    home_override=None,          # bf_set_home_materials_folder() / tests
    signature=None,              # ((path, mtime_ns, size), ...) last scan
    recipes=None,                # merged runtime recipes (None = unscanned)
    sources={},                  # name -> "embedded" | "preference: p" | "home: p"
    errors=[],                   # human-readable JSON problems, shown in panel
    prev_file_values={},         # name -> (gloss, color, subsurface) last pushed/seen
    pushing=False,               # reentrancy guard while writing dials
    applying=False,              # reentrancy guard: apply -> refresh -> scan
    timer_pending=False,
)


# --------------------------------------------------------------------------
# Configuration / folder resolution
# --------------------------------------------------------------------------

def bf_configure(owner="", module="", scene_attr=""):
    """Call once in register(): tells the library which addon it lives in,
    so it can find that addon's preferences and scene props."""
    _BF["owner"], _BF["module"], _BF["scene_attr"] = owner, module, scene_attr


def bf_set_addon_module(module):
    _BF["module"] = module


def bf_set_materials_folder(path):
    """Runtime override of the preference folder (None clears). For tests
    and scripted use; the preference picker is the user-facing route."""
    _BF["folder_override"] = path or None
    _BF["signature"] = None


def bf_set_home_materials_folder(path):
    """Runtime override of ~/BioForge Materials (None clears). Tests."""
    _BF["home_override"] = path or None
    _BF["signature"] = None


def bf_reset_recipe_cache():
    """Forget scan cache + pushed-value tracking; next scan re-reads disk.
    Troubleshooting / tests."""
    _BF.update(signature=None, recipes=None, sources={}, errors=[],
               prev_file_values={})


def _bf_expand(path):
    if not path:
        return ""
    try:
        path = bpy.path.abspath(path)      # //relative-to-blend paths
    except Exception:
        pass
    return os.path.normpath(os.path.expanduser(path))


def _bf_find_prefs():
    """This addon's preferences if it has the folder property, else any
    enabled addon's (one folder set anywhere serves every BioForge addon).
    Returns the preferences object or None (script run, not installed)."""
    try:
        addons = bpy.context.preferences.addons
    except Exception:
        return None
    names = ([_BF["module"]] if _BF["module"] else []) + sorted(addons.keys())
    for name in names:
        try:
            prefs = addons[name].preferences
        except Exception:
            continue
        if prefs is not None and hasattr(prefs, "materials_folder"):
            return prefs
    return None


def bf_preference_folder():
    """Folder from the preference picker (or runtime override), '' if unset."""
    if _BF["folder_override"]:
        return _bf_expand(_BF["folder_override"])
    prefs = _bf_find_prefs()
    if prefs is not None:
        return _bf_expand(getattr(prefs, "materials_folder", "") or "")
    return ""


def bf_home_folder():
    if _BF["home_override"]:
        return _bf_expand(_BF["home_override"])
    return os.path.join(os.path.expanduser("~"), BF_HOME_FOLDER_NAME)


def bf_resolved_folders():
    """[(kind, path), ...] in priority order: preference, then home.
    Paths may not exist; embedded recipes are the final fallback."""
    out = []
    pref = bf_preference_folder()
    if pref:
        out.append(("preference", pref))
    home = bf_home_folder()
    if home and home != pref:
        out.append(("home", home))
    return out


# --------------------------------------------------------------------------
# Recipe JSON loading (mtime-cached)
# --------------------------------------------------------------------------

def _bf_clamp01(v):
    return max(0.0, min(1.0, float(v)))


def _bf_clean_fields(raw, where, errors):
    """Whitelist + validate one recipe dict from JSON. Partial is fine:
    omitted fields merge over the embedded recipe (or defaults)."""
    out = {}
    for key, val in raw.items():
        if key not in _BF_FIELDS:
            continue                      # unknown keys ignored, not fatal
        try:
            if key == "label":
                out[key] = str(val)
            elif key in ("color", "emission"):
                rgb = tuple(_bf_clamp01(c) for c in list(val)[:3])
                if len(rgb) != 3:
                    raise ValueError("needs 3 numbers")
                out[key] = rgb
            elif key == "emission_strength":
                out[key] = max(0.0, min(100.0, float(val)))
            else:
                out[key] = _bf_clamp01(val)
        except Exception as exc:
            errors.append(f"{where}: bad {key!r} ({exc}); field ignored")
    return out


def _bf_parse_recipe_file(path, errors):
    """One .json file -> {recipe_name: partial_fields}.
    Accepted shapes:
      flat fields            {"label": ..., "gloss": ...}  name = filename
      wrapped                {"recipes": {"carapace": {...}, ...}}
      multi                  {"carapace": {...}, "moss": {...}}"""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as exc:
        errors.append(f"{os.path.basename(path)}: unreadable JSON ({exc})")
        return {}
    if not isinstance(data, dict):
        errors.append(f"{os.path.basename(path)}: top level must be an object")
        return {}
    if isinstance(data.get("recipes"), dict):
        items = data["recipes"].items()
    elif data and all(isinstance(v, dict) for v in data.values()) \
            and not any(k in _BF_FIELDS for k in data):
        items = data.items()
    else:
        stem = os.path.splitext(os.path.basename(path))[0].lower()
        items = [(stem, data)]
    out = {}
    for name, raw in items:
        name = str(name).strip().lower()
        if not _BF_NAME_RE.match(name):
            errors.append(f"{os.path.basename(path)}: bad recipe name "
                          f"{name!r} (use a-z 0-9 _ -); skipped")
            continue
        if not isinstance(raw, dict):
            errors.append(f"{os.path.basename(path)}: {name!r} must be an object")
            continue
        out[name] = _bf_clean_fields(raw, f"{os.path.basename(path)}:{name}",
                                     errors)
    return out


def _bf_folder_files():
    """[(kind, folder, [json paths])] low-to-high priority for merging,
    plus the cache signature. Missing/empty folders are simply absent."""
    layers, sig = [], []
    for kind, folder in reversed(bf_resolved_folders()):
        try:
            names = sorted(n for n in os.listdir(folder)
                           if n.lower().endswith(".json"))
        except OSError:
            continue                      # missing folder -> fallback layer
        paths = []
        for n in names:
            p = os.path.join(folder, n)
            try:
                st = os.stat(p)
            except OSError:
                continue
            paths.append(p)
            sig.append((p, st.st_mtime_ns, st.st_size))
        layers.append((kind, folder, paths))
    return layers, tuple(sig)


def _bf_parse_all():
    """Merge embedded <- home folder <- preference folder."""
    layers, sig = _bf_folder_files()
    recipes = {name: dict(rec) for name, rec in BF_RECIPES.items()}
    sources = {name: "embedded" for name in BF_RECIPES}
    errors = []
    for kind, folder, paths in layers:
        for path in paths:
            for name, fields in _bf_parse_recipe_file(path, errors).items():
                base = recipes.get(name) or dict(_BF_RECIPE_DEFAULTS)
                base.update(fields)
                if not base.get("label"):
                    base["label"] = name.replace("_", " ").title()
                recipes[name] = base
                sources[name] = f"{kind}: {path}"
    return recipes, sources, errors, sig


def bf_scan_recipes(props=None, owner="", force=False, push=True):
    """Re-scan recipe folders if any .json changed (mtime/size cache).
    With props+push, changed file values are written into the dials and
    live materials refreshed. Panel draw passes push=False (no ID writes
    during draw) and defers the push to a timer. Returns True if the
    merged recipe set changed since the last scan."""
    if _BF["pushing"]:
        return False
    layers_sig = _bf_folder_files()[1]
    changed = force or _BF["recipes"] is None or layers_sig != _BF["signature"]
    if changed:
        recipes, sources, errors, sig = _bf_parse_all()
        _BF.update(recipes=recipes, sources=sources, errors=errors,
                   signature=sig)
    if push and props is not None and not _BF["applying"]:
        bf_apply_folder_recipes(props, owner or _BF["owner"])
    return changed


def bf_all_recipes():
    """Merged runtime recipes {name: fields}; auto-scans (cheap if cached)."""
    bf_scan_recipes()
    return _BF["recipes"]


def bf_recipe_names():
    """Embedded order first, folder-only extras alphabetical."""
    recipes = bf_all_recipes()
    return [n for n in BF_RECIPES if n in recipes] + \
           sorted(n for n in recipes if n not in BF_RECIPES)


def bf_get_recipe(name):
    """Merged recipe for name; unknown names get defaults (label=name)
    rather than raising, so a typo'd tag is visible in the panel."""
    rec = bf_all_recipes().get(name)
    if rec is None:
        rec = dict(_BF_RECIPE_DEFAULTS, label=str(name))
    return rec


def bf_recipe_source(name):
    bf_scan_recipes()
    return _BF["sources"].get(name, "embedded")


def bf_recipe_errors():
    bf_scan_recipes()
    return list(_BF["errors"])


# --------------------------------------------------------------------------
# Pushing folder values into the dials
# --------------------------------------------------------------------------

def _bf_close(a, b):
    """RNA dials are float32; Python recipe floats are float64 -- exact
    equality would never see a dial as 'still at default'."""
    if isinstance(a, (tuple, list)):
        return len(a) == len(b) and all(abs(x - y) < 1e-6
                                        for x, y in zip(a, b))
    return abs(a - b) < 1e-6


def _bf_dial_values(props, recipe):
    g, c, s = bf_prop_names(recipe)
    return (getattr(props, g), tuple(getattr(props, c)), getattr(props, s))


def bf_apply_folder_recipes(props, owner=""):
    """Write folder-recipe gloss/colour/subsurface into the dials, then
    refresh live materials. Rules, so neither side stomps the other:
      first sight of a file value: push only dials still at the embedded
        default (a slider the user already moved wins);
      file value changed since last scan: push it (editing the JSON is
        an explicit act -- Reload / auto-scan must show it);
      file removed: revert dials still holding the file value to the
        embedded default (a since-moved slider wins)."""
    if props is None or _BF["pushing"] or _BF["applying"]:
        return
    _BF["applying"] = True
    try:
        _bf_apply_folder_recipes_inner(props, owner)
    finally:
        _BF["applying"] = False


def _bf_apply_folder_recipes_inner(props, owner):
    bf_scan_recipes()                     # ensure merged set is current
    prev = _BF["prev_file_values"]
    _BF["pushing"] = True                 # dial writes fire update callbacks;
    try:                                  # bf_refresh_materials no-ops meanwhile
        for name in bf_recipe_names():
            g, c, s = bf_prop_names(name)
            if not hasattr(props, g):
                continue                  # folder-only recipe: no dials
            embedded = BF_RECIPES.get(name)
            if bf_recipe_source(name) == "embedded":
                if name in prev and embedded is not None:
                    cur = _bf_dial_values(props, name)
                    old = prev.pop(name)
                    if _bf_close(cur[0], old[0]):
                        setattr(props, g, embedded["gloss"])
                    if _bf_close(cur[1], old[1]):
                        setattr(props, c, embedded["color"])
                    if _bf_close(cur[2], old[2]):
                        setattr(props, s, embedded["subsurface"])
                continue
            rec = bf_get_recipe(name)
            file_val = (rec["gloss"], tuple(rec["color"]), rec["subsurface"])
            cur = _bf_dial_values(props, name)
            if name not in prev:
                if embedded is not None:
                    if _bf_close(cur[0], embedded["gloss"]):
                        setattr(props, g, file_val[0])
                    if _bf_close(cur[1], embedded["color"]):
                        setattr(props, c, file_val[1])
                    if _bf_close(cur[2], embedded["subsurface"]):
                        setattr(props, s, file_val[2])
                else:
                    setattr(props, g, file_val[0])
                    setattr(props, c, file_val[1])
                    setattr(props, s, file_val[2])
            elif prev[name] != file_val:
                if prev[name][0] != file_val[0]:
                    setattr(props, g, file_val[0])
                if prev[name][1] != file_val[1]:
                    setattr(props, c, file_val[1])
                if prev[name][2] != file_val[2]:
                    setattr(props, s, file_val[2])
            prev[name] = file_val
    finally:
        _BF["pushing"] = False
    if owner:
        bf_refresh_materials(props, owner)


def _bf_schedule_push(props, owner):
    """Draw-time change detected: push+refresh from a timer, since ID
    writes are not allowed inside a panel draw callback."""
    if _BF["timer_pending"]:
        return
    _BF["timer_pending"] = True

    def _fire():
        _BF["timer_pending"] = False
        try:
            target = props
            scene = getattr(bpy.context, "scene", None)
            if _BF["scene_attr"] and scene is not None \
                    and hasattr(scene, _BF["scene_attr"]):
                target = getattr(scene, _BF["scene_attr"])
            bf_apply_folder_recipes(target, owner or _BF["owner"])
        except Exception as exc:
            print(f"BioForge materials: deferred reload failed: {exc}")
        return None

    try:
        bpy.app.timers.register(_fire, first_interval=0.05)
    except Exception:
        _BF["timer_pending"] = False


# --------------------------------------------------------------------------
# Properties: dials + preference folder picker
# --------------------------------------------------------------------------

def bf_prop_names(recipe):
    return (f"mat_{recipe}_gloss", f"mat_{recipe}_color",
            f"mat_{recipe}_subsurface")


def bf_material_annotations(recipes=None, update=None):
    """PropertyGroup annotations: gloss/colour/subsurface dial per recipe,
    plus the accordion's Show-all toggle. recipes=None (recommended)
    pre-registers dials for every embedded recipe so any folder override
    has sliders; a tuple restricts to those, as before."""
    if recipes is None:
        recipes = tuple(BF_RECIPES)
    ann = {}
    for r in recipes:
        rec = BF_RECIPES[r]
        g, c, s = bf_prop_names(r)
        ann[g] = bpy.props.FloatProperty(
            name=f"{rec['label']} gloss", min=0.0, max=1.0,
            default=rec["gloss"], update=update,
            description="0 = matte (plants), 1 = wet glossy (carapace)")
        ann[c] = bpy.props.FloatVectorProperty(
            name=f"{rec['label']} colour", subtype="COLOR", size=3,
            min=0.0, max=1.0, default=rec["color"], update=update)
        ann[s] = bpy.props.FloatProperty(
            name=f"{rec['label']} subsurface", min=0.0, max=1.0,
            default=rec["subsurface"], update=update,
            description="Light bleeding through the material")
    ann["bf_show_all_materials"] = bpy.props.BoolProperty(
        name="Show all materials", default=False,
        description="Off: only components present in the scene. "
                    "On: every recipe, present or not")
    return ann


def _bf_folder_pref_update(self, context):
    """Preference folder changed: rescan and push into this addon's dials."""
    _BF["signature"] = None
    props = None
    scene = getattr(context, "scene", None)
    if _BF["scene_attr"] and scene is not None \
            and hasattr(scene, _BF["scene_attr"]):
        props = getattr(scene, _BF["scene_attr"])
    bf_scan_recipes(props, _BF["owner"], force=True)


def bf_materials_folder_property():
    return bpy.props.StringProperty(
        name="BioForge materials folder", subtype="DIR_PATH", default="",
        description="Folder of recipe .json files. Overrides "
                    "~/BioForge Materials; empty = home folder, then "
                    "embedded recipes",
        update=_bf_folder_pref_update)


def bf_preference_annotations():
    """Merge into AddonPreferences.__annotations__."""
    return {"materials_folder": bf_materials_folder_property()}


def bf_draw_preferences(layout, prefs):
    """Preference UI: folder picker + where recipes resolve from."""
    layout.prop(prefs, "materials_folder")
    bf_scan_recipes()
    folder_recipes = [n for n in bf_recipe_names()
                      if bf_recipe_source(n) != "embedded"]
    layout.label(text="Recipe search: this folder, then "
                      f"~/{BF_HOME_FOLDER_NAME}, then embedded fallback.")
    layout.label(text=f"{len(bf_recipe_names())} recipes loaded "
                      f"({len(folder_recipes)} from folder"
                      f"{': ' + ', '.join(folder_recipes) if folder_recipes else ''}).")
    for err in bf_recipe_errors()[:3]:
        layout.label(text=err, icon="ERROR")


def bf_make_reload_operator(owner, scene_attr=""):
    """Operator class <owner>.reload_materials; add the returned class to
    the addon's CLASSES. Per-owner idname so several BioForge addons can
    be enabled at once without colliding."""
    class BF_OT_reload_materials(bpy.types.Operator):
        """Re-scan the materials folder and apply recipe JSON changes"""
        bl_idname = f"{owner}.reload_materials"
        bl_label = "Reload Materials"
        bl_options = {"REGISTER"}

        def execute(self, context):
            props = None
            if scene_attr and hasattr(context.scene, scene_attr):
                props = getattr(context.scene, scene_attr)
            bf_scan_recipes(props, owner, force=True)
            n_folder = sum(1 for name in bf_recipe_names()
                           if bf_recipe_source(name) != "embedded")
            self.report({"INFO"}, f"BioForge materials reloaded: "
                                  f"{len(bf_recipe_names())} recipes "
                                  f"({n_folder} from folder)")
            for area in context.screen.areas if context.screen else []:
                area.tag_redraw()
            return {"FINISHED"}

    BF_OT_reload_materials.__name__ = f"BF_OT_reload_materials_{owner}"
    return BF_OT_reload_materials


# --------------------------------------------------------------------------
# Smart attach: tagging + present-component scan
# --------------------------------------------------------------------------

# Feels: the 13 canonical categories genres/materials think in
# (FEELS.md is the home; Adam, 2026-12-17). Tag value is `glossy`;
# "glossy-hard" is a label/alias only. Every recipe and every known
# component maps to exactly one feel. Object-level bf_feel is truth:
# a recipe existing here never means a feel is present in a scene.
BF_FEELS = ("glorpy", "slippery", "sticky", "sinewy", "crunchy",
            "barky", "glossy", "soft", "glow", "hard", "pokey",
            "stinky", "drippy")
BF_FEEL_ALIASES = {
    "liquid": "glorpy", "wet": "glorpy", "glorp": "glorpy",
    "slick": "slippery", "sleek": "slippery",
    "tacky": "sticky", "sappy": "sticky",
    "chewy": "sinewy", "tough": "sinewy", "fibrous": "sinewy",
    "brittle": "crunchy", "crisp": "crunchy",
    "crusty": "barky", "rough": "barky",
    "glossy-hard": "glossy", "glossy_hard": "glossy", "shell": "glossy",
    "fuzzy": "soft", "matte": "soft",
    "glowing": "glow", "lifeblood": "glow",
    "bony": "hard",
    "ouchy": "pokey", "spiky": "pokey", "sharp": "pokey",
    "smelly": "stinky", "rotten": "stinky",
    "weepy": "drippy", "dripping": "drippy",
}
BF_FEEL_BY_RECIPE = {
    "resin": "glorpy", "membrane": "glorpy",
    "vine": "sinewy", "skin": "sinewy",
    "bark": "barky",
    "carapace": "glossy",
    "moss": "soft", "leaf": "soft", "petal": "soft",
    "vein": "glow",
    "bone": "hard",
    "slick_skin": "slippery", "sap": "sticky", "husk": "crunchy",
    "thorn": "pokey", "rot": "stinky", "nectar": "drippy",
}
# Components whose feel differs from (or is more specific than) their
# recipe's feel. Anything not here and not a recipe falls through to
# the keyword heuristic in bf_feel_for and is reported as undefined.
BF_FEEL_BY_COMPONENT = {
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
_BF_FEEL_KEYWORDS = (
    # Specific feels before the broad wet/dry families they resemble:
    # a sap_drip is drippy, not glorpy; a thorn is pokey, not hard.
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
_BF_UNDEFINED = {}   # component -> feel assigned heuristically


def bf_feel_for(recipe=None, component=None):
    """Feel for a recipe/component. Defined mappings win; undefined
    components get a keyword-heuristic feel (default "soft") and are
    recorded for bf_undefined_components() reporting."""
    comp = str(component or "").strip().lower()
    rec = str(recipe or "").strip().lower()
    if comp in BF_FEELS:
        return comp
    if comp in BF_FEEL_ALIASES:
        return BF_FEEL_ALIASES[comp]
    if comp in BF_FEEL_BY_COMPONENT:
        return BF_FEEL_BY_COMPONENT[comp]
    if rec in BF_FEEL_BY_RECIPE:
        if comp and comp not in BF_RECIPES:
            _BF_UNDEFINED.setdefault(comp, BF_FEEL_BY_RECIPE[rec])
        return BF_FEEL_BY_RECIPE[rec]
    if comp in BF_FEEL_BY_RECIPE:
        return BF_FEEL_BY_RECIPE[comp]
    for feel, words in _BF_FEEL_KEYWORDS:
        if any(w in comp or w in rec for w in words):
            if comp:
                _BF_UNDEFINED.setdefault(comp, feel)
            return feel
    if comp:
        _BF_UNDEFINED.setdefault(comp, "soft")
    return "soft"


def bf_undefined_components():
    """{component: feel} for components tagged without a defined feel
    mapping -- sensible feel assigned, definition still owed."""
    return dict(_BF_UNDEFINED)


def bf_tag_object(obj, recipe, owner="", component=None, feel=None):
    """Tag a generated object: bf_component (what it is), bf_feel (how
    it feels), bf_recipe (its material recipe; bf_material legacy
    alias). Call for EVERY generated object at build time."""
    comp = str(component or recipe).strip().lower()
    rec = str(recipe).strip().lower()
    obj["bf_component"] = comp
    obj["bf_feel"] = (BF_FEEL_ALIASES.get(str(feel).strip().lower(),
                                          str(feel).strip().lower())
                      if feel else bf_feel_for(rec, comp))
    obj["bf_recipe"] = rec
    obj["bf_material"] = rec
    if owner:
        obj["bf_owner"] = owner
    return obj


def bf_tag_collection(coll, owner=""):
    """Safety net: tag any untagged object in a generated collection
    from its material's bf_recipe (component = recipe), so nothing a
    builder forgot ships untagged. Returns names newly tagged."""
    tagged = []
    for obj in coll.objects:
        if obj.get("bf_component") and obj.get("bf_feel") \
                and obj.get("bf_recipe"):
            continue
        recipe = None
        for slot in getattr(obj, "material_slots", []):
            if slot.material is not None and slot.material.get("bf_recipe"):
                recipe = slot.material["bf_recipe"]
                break
        if recipe is None:
            recipe = "reference" if obj.type in ("EMPTY", "LIGHT",
                                                 "CAMERA") else "skin"
        bf_tag_object(obj, recipe, owner=owner,
                      component=obj.get("bf_component") or recipe)
        tagged.append(obj.name)
    return tagged


def _bf_tags_from_value(val):
    if isinstance(val, str):
        return [t.strip().lower() for t in re.split(r"[,; ]+", val) if t.strip()]
    return []


def bf_present_recipes(context=None, owner=None):
    """Recipes actually present, counted from TAGGED OBJECTS in the
    scene only (bf_recipe/bf_material/bf_component custom props, or a
    [recipe] name tag on the object). Unused materials in bpy.data
    and material tags on untagged objects never count. Pieces tagged
    bf_owner for a different addon are ignored when owner is given."""
    scene = getattr(context, "scene", None) if context is not None else None
    objects = scene.objects if scene is not None else bpy.data.objects
    found = set()
    for obj in objects:
        obj_owner = obj.get("bf_owner")
        if owner and obj_owner and obj_owner != owner:
            continue
        for key in ("bf_recipe", "bf_material", "bf_component"):
            found.update(_bf_tags_from_value(obj.get(key)))
        found.update(t.lower() for t in _BF_TAG_RE.findall(obj.name))
    # Component names that are not recipes (root, chamber, reference)
    # do not invent recipe dials; folder recipes still appear.
    found &= set(bf_recipe_names()) | set(BF_RECIPES)
    ordered = [n for n in BF_RECIPES if n in found]
    ordered += sorted(n for n in found if n not in BF_RECIPES)
    return ordered


def bf_attach_material(obj, recipe, props=None, owner="",
                       material_name=None, vertex_color=False):
    """Smart attach: make the recipe material, put it on the object, tag
    the object. Returns the material."""
    mat = bf_make_material(material_name or f"{obj.name} [{recipe}]",
                           recipe, props, owner=owner,
                           vertex_color=vertex_color)
    if obj.data is not None and hasattr(obj.data, "materials"):
        if len(obj.data.materials):
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
    bf_tag_object(obj, recipe, owner=owner)
    return mat


# --------------------------------------------------------------------------
# Material creation / live refresh
# --------------------------------------------------------------------------

def _bf_values(recipe, props):
    rec = bf_get_recipe(recipe)
    gloss, color, sss = rec["gloss"], rec["color"], rec["subsurface"]
    if props is not None:
        g, c, s = bf_prop_names(recipe)
        if hasattr(props, g):
            gloss = getattr(props, g)
            color = tuple(getattr(props, c))
            sss = getattr(props, s)
    return rec, gloss, color, sss


def _bf_apply(mat, recipe, props):
    """Push recipe+slider values into an existing material's Principled node.
    Safe on materials with extra vein/gradient nodes: only Principled
    inputs not driven by links are touched for colour/emission."""
    rec, gloss, color, sss = _bf_values(recipe, props)
    mat.diffuse_color = (*color, 1.0)
    if not mat.use_nodes:
        return
    bsdf = next((n for n in mat.node_tree.nodes
                 if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    inp = bsdf.inputs
    def set_in(names, value):
        for n in names:
            if n in inp and not inp[n].links:
                inp[n].default_value = value
                return
    def set_default_behind_link(names, value):
        # glTF export cannot carry Attribute/gradient graphs: for a
        # linked socket it falls back to the socket default (white /
        # grey Principled defaults = the 2026-12-18 Godot white-disc
        # blowout). Writing the recipe colour into the default does
        # not change the Blender render (the link still drives it)
        # but makes the exported fallback sane.
        for n in names:
            if n in inp and inp[n].links:
                inp[n].default_value = value
                return
    # bf_emission_dim: addons whose emission strength is graph-driven
    # (pulse masks) set this so the constant emission colour stays
    # dim -- glTF folds the strength graph at mask=1, so a full-
    # strength colour exports as a uniform wash (2026-12-18 gauntlet/
    # forge grey-base fix). Godot feel_office owns the real glow.
    dim = float(mat.get("bf_emission_dim", 1.0))
    emission = tuple(c * dim for c in rec["emission"])
    set_in(["Base Color"], (*color, 1.0))
    set_default_behind_link(["Base Color"], (*color, 1.0))
    set_default_behind_link(["Emission Color", "Emission"],
                            (*emission, 1.0))
    set_in(["Roughness"], max(0.03, 1.0 - gloss * 0.97))
    # Clearcoat scales with gloss for recipes that have it (carapace etc).
    set_in(["Coat Weight", "Clearcoat"], rec["clearcoat"] * gloss)
    set_in(["Coat Roughness", "Clearcoat Roughness"], max(0.03, 1.0 - gloss))
    set_in(["Subsurface Weight", "Subsurface"], sss)
    set_in(["Transmission Weight", "Transmission"], rec["transmission"])
    if rec["emission_strength"]:
        set_in(["Emission Color", "Emission"], (*emission, 1.0))
        # Don't stomp a driven/animated emission strength.
        if "Emission Strength" in inp and not inp["Emission Strength"].links \
                and not mat.node_tree.animation_data:
            inp["Emission Strength"].default_value = rec["emission_strength"]


def bf_make_material(name, recipe, props=None, owner="", vertex_color=False,
                     color_override=None):
    """Get-or-create a material from a recipe. Auto-scans the materials
    folder first, so builds pick up JSON edits. vertex_color=True
    drives Base Color straight from the 'Col' vertex colours, which
    must therefore carry FINAL colour (recipe colour baked in at
    build; bf_bake_base records it so live colour-dial moves can
    rescale Col -- see bf_refresh_materials). The old palette x
    shade-Col multiply graph exported white base x grey shade to
    Godot (2026-12-18 gauntlet/forge fix, same as overgrowth)."""
    bf_scan_recipes(props, owner or _BF["owner"])
    if recipe not in bf_all_recipes():
        print(f"BioForge materials: unknown recipe {recipe!r}; "
              f"using defaults (known: {', '.join(bf_recipe_names())})")
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat["bf_recipe"] = recipe
    mat["bf_owner"] = owner
    mat["bf_source"] = bf_recipe_source(recipe)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (300, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (0, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if vertex_color and not any(n.type == "VERTEX_COLOR" for n in nt.nodes):
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"; vc.location = (-420, 0)
        rec, gloss, color, sss = _bf_values(recipe, props)
        # Col is final colour; socket default is the recipe colour so
        # anything reading the unlinked value stays sane. Exported
        # baseColorFactor stays white, COLOR_0 carries the colour.
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
        mat["bf_vertex_color"] = True
        mat["bf_bake_base"] = [float(c) for c in color[:3]]
    _bf_apply(mat, recipe, props)
    if color_override is not None:
        mat.diffuse_color = (*color_override, 1.0)
        if "Base Color" in bsdf.inputs and not bsdf.inputs["Base Color"].links:
            bsdf.inputs["Base Color"].default_value = (*color_override, 1.0)
    return mat


def bf_refresh_materials(props, owner):
    """Live slider update: re-apply values to this addon's materials only.
    Also picks up folder JSON edits (mtime scan) before applying."""
    if _BF["pushing"]:
        return
    bf_scan_recipes(props, owner)
    for mat in bpy.data.materials:
        if mat.get("bf_owner") == owner and mat.get("bf_recipe"):
            _bf_apply(mat, mat["bf_recipe"], props)
            mat["bf_source"] = bf_recipe_source(mat["bf_recipe"])
            # Baked final colour follows the colour dial too: rescale
            # Col by new/baked per channel (no rebuild/regrow), the
            # overgrowth _sync_material_nodes pattern.
            if mat.get("bf_vertex_color") and mat.use_nodes:
                rec, gloss, color, sss = _bf_values(mat["bf_recipe"], props)
                baked = mat.get("bf_bake_base")
                if baked is not None and any(
                        abs(color[k] - baked[k]) > 1e-6 for k in range(3)):
                    ratio = [color[k] / baked[k] if baked[k] > 1e-6
                             else 1.0 for k in range(3)]
                    for ob in bpy.data.objects:
                        if ob.type != 'MESH' or mat.name not in [
                                sl.material.name if sl.material else ""
                                for sl in ob.material_slots]:
                            continue
                        col_attr = ob.data.attributes.get("Col")
                        if col_attr is None:
                            continue
                        for d in col_attr.data:
                            c = list(d.color)
                            for k in range(3):
                                c[k] = max(0.0, min(1.0, c[k] * ratio[k]))
                            d.color = c
                    mat["bf_bake_base"] = [float(c) for c in color[:3]]


# --------------------------------------------------------------------------
# Materials accordion draw
# --------------------------------------------------------------------------

def bf_draw_materials(layout, props, recipes=None, owner="", context=None,
                      present_only=True, show_folder=True):
    """Identical Materials accordion content in every addon: folder picker
    + Reload, then one box per recipe. With present_only (default) only
    components present in the scene are shown once anything is tagged;
    folder-only recipes appear without a zip rebuild."""
    owner = owner or _BF["owner"]
    changed = bf_scan_recipes(push=False)   # no ID writes during draw
    if changed and props is not None:
        _bf_schedule_push(props, owner)

    if show_folder:
        prefs = _bf_find_prefs()
        if prefs is not None:
            layout.prop(prefs, "materials_folder", text="Materials folder")
        else:
            folder = bf_preference_folder() or bf_home_folder()
            layout.label(text=f"Materials folder: {folder}")
        row = layout.row(align=True)
        if owner:
            try:
                getattr(getattr(bpy.ops, owner), "reload_materials")
                row.operator(f"{owner}.reload_materials", icon="FILE_REFRESH")
            except Exception:
                pass                      # operator not registered (yet)
        if props is not None and hasattr(props, "bf_show_all_materials"):
            row.prop(props, "bf_show_all_materials", text="Show all")
        for err in bf_recipe_errors()[:3]:
            layout.label(text=err, icon="ERROR")

    requested = list(recipes) if recipes else bf_recipe_names()
    extras = [n for n in bf_recipe_names()
              if n not in requested and bf_recipe_source(n) != "embedded"]
    base = requested + extras
    present = bf_present_recipes(context, owner or None)
    show_all = bool(getattr(props, "bf_show_all_materials", False)) \
        if props is not None else False
    if present_only and present and not show_all:
        shown = [n for n in base if n in present] + \
                [n for n in present if n not in base]
        layout.label(text=f"Present in scene: {', '.join(present)}")
    else:
        shown = base
        if present_only and not present:
            layout.label(text="Nothing tagged yet — showing all recipes. "
                              "Build first for present-only view.")

    for r in shown:
        rec = bf_get_recipe(r)
        g, c, s = bf_prop_names(r)
        box = layout.box()
        source = bf_recipe_source(r)
        tag = "" if source == "embedded" else \
            f"  [{source.split(':')[0]} folder]"
        box.label(text=f"{rec['label']}{tag}")
        if props is not None and hasattr(props, g):
            row = box.row(align=True)
            row.prop(props, c, text="")
            row.prop(props, g, text="Gloss", slider=True)
            box.prop(props, s, text="Subsurface", slider=True)
        else:
            # Folder-only recipe: no RNA dials can exist for a name
            # discovered at runtime; values come from the JSON.
            rgb = ", ".join(f"{v:.2f}" for v in rec["color"])
            box.label(text=f"From JSON — gloss {rec['gloss']:.2f}, "
                           f"colour ({rgb}), subsurface "
                           f"{rec['subsurface']:.2f}. Edit JSON + Reload.")
# === BIOFORGE MATERIALS END ===

COLL = "WeirdIrisPortal"
_busy = False

# ---------------------------------------------------------------- utils
def srgb(hexstr):
    h = hexstr.lstrip('#')
    vals = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
                 for v in vals)

BARK_LO, BARK_HI = srgb("#3d2b1f"), srgb("#7c5a43")
VEIN_RIM, VEIN_CORE, VEIN_PULSE = srgb("#234d26"), srgb("#2a7029"), srgb("#7dd899")

# Shared-material wiring (v1.5, runtime folders v1.6). Owner tag
# scopes live dial refresh + the smart accordion to this add-on's
# pieces only, never another Weird add-on's. No recipe restriction:
# dials exist for every embedded recipe so folder overrides of any
# of them get sliders; the accordion shows present pieces only.
BF_OWNER = "weird_iris"
# Established palette per recipe. The shared recipe colour defaults
# are generic (membrane is pinkish there; ours is green), so a dial
# still sitting at its recipe default is synced to the palette on
# build; a dial the user has moved is left alone forever after.
# Folder-sourced recipes are exempt: the folder is the user's
# explicit colour choice and wins over the palette.
BF_PALETTE = {"bark": "#6b4a33", "petal": "#7a1f6e",
              "membrane": "#1e5c2a", "vein": "#2e7d3a",
              "resin": "#c07f18"}

# Colour dials the palette sync imposed (recipe -> value), as
# opposed to colours the user picked. Needed v1.6: build first
# (palette applied), then point at a materials folder, and the
# library's first-sight rule sees the palette dial as user-moved
# and skips the folder colour (gloss/subsurface still push).
# Reconcile hands palette-imposed dials to the folder colour;
# a dial the user actually moved is dropped from the record in
# _mat_update and keeps winning.
_palette_imposed = {}
_reconciling = False
_reconcile_timer = False

def _close3(a, b):
    return all(abs(a[k] - b[k]) < 1e-4 for k in range(3))

def _palette_reconcile_needed(p):
    if p is None:
        return False
    for recipe, imposed in _palette_imposed.items():
        if bf_recipe_source(recipe) == "embedded":
            continue
        _, cname, _ = bf_prop_names(recipe)
        if not hasattr(p, cname):
            continue
        dial = tuple(getattr(p, cname))
        if _close3(dial, imposed) and \
                not _close3(dial, bf_get_recipe(recipe)["color"]):
            return True
    return False

def _reconcile_palette_colours(p):
    """Folder colour takes over palette-imposed colour dials."""
    global _reconciling
    if p is None or _reconciling:
        return
    bf_scan_recipes(p, BF_OWNER)
    if not _palette_reconcile_needed(p):
        return
    _reconciling = True
    try:
        for recipe, imposed in list(_palette_imposed.items()):
            if bf_recipe_source(recipe) == "embedded":
                continue
            _, cname, _ = bf_prop_names(recipe)
            if not hasattr(p, cname):
                continue
            folder_colour = tuple(bf_get_recipe(recipe)["color"])
            if _close3(tuple(getattr(p, cname)), imposed) and \
                    not _close3(tuple(getattr(p, cname)), folder_colour):
                _palette_imposed[recipe] = folder_colour
                setattr(p, cname, folder_colour)
    finally:
        _reconciling = False
    bf_refresh_materials(p, BF_OWNER)

def _schedule_palette_reconcile():
    """Panel-draw path: ID writes are banned in draw, so defer.
    Covers setting the folder in preferences, then opening the
    accordion -- the colour lands a beat after the panel opens."""
    global _reconcile_timer
    if _reconcile_timer:
        return
    _reconcile_timer = True
    def _fire():
        global _reconcile_timer
        _reconcile_timer = False
        try:
            _reconcile_palette_colours(bpy.context.scene.weird_iris)
        except Exception as exc:
            print(f"Weird Iris palette reconcile failed: {exc}")
        return None
    try:
        bpy.app.timers.register(_fire, first_interval=0.05)
    except Exception:
        _reconcile_timer = False

def _sync_palette(p):
    if p is None:
        return
    # Scan first (v1.6): pushes any folder-recipe values into the
    # dials before the palette check, so a folder colour sitting
    # behind an untouched dial is not stomped by the palette sync
    # below (bf_make_material's own scan would come too late).
    bf_scan_recipes(p, BF_OWNER)
    _reconcile_palette_colours(p)  # palette-imposed -> folder colour
    for recipe, hexcol in BF_PALETTE.items():
        if bf_recipe_source(recipe) != "embedded":
            continue  # folder recipe: its colour wins, no palette
        _, cname, _ = bf_prop_names(recipe)
        if not hasattr(p, cname):
            continue
        dial = tuple(getattr(p, cname))
        default = BF_RECIPES[recipe]["color"]
        if _close3(dial, default):
            # Record BEFORE setting: the set fires _mat_update,
            # which must see this as imposed, not user-picked.
            _palette_imposed[recipe] = srgb(hexcol)
            setattr(p, cname, srgb(hexcol))  # fires live refresh
        elif _close3(dial, srgb(hexcol)):
            _palette_imposed.setdefault(recipe, srgb(hexcol))

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def hash3(x, y, z, seed):
    n = math.sin(x * 127.1 + y * 311.7 + z * 74.7 + seed * 0.913) * 43758.5453
    return n - math.floor(n)

def vnoise(p, seed):
    xi, yi, zi = math.floor(p.x), math.floor(p.y), math.floor(p.z)
    xf, yf, zf = p.x - xi, p.y - yi, p.z - zi
    u, v, w = xf*xf*(3-2*xf), yf*yf*(3-2*yf), zf*zf*(3-2*zf)
    def L(a, b, t): return a + (b - a) * t
    return L(L(L(hash3(xi,yi,zi,seed),   hash3(xi+1,yi,zi,seed), u),
               L(hash3(xi,yi+1,zi,seed), hash3(xi+1,yi+1,zi,seed), u), v),
             L(L(hash3(xi,yi,zi+1,seed),   hash3(xi+1,yi,zi+1,seed), u),
               L(hash3(xi,yi+1,zi+1,seed), hash3(xi+1,yi+1,zi+1,seed), u), v), w)

def fbm(p, seed, octaves=3):
    s, amp, f = 0.0, 0.5, 1.0
    for i in range(octaves):
        s += amp * vnoise(p * f, seed + i * 17)
        f *= 2.1; amp *= 0.5
    return s

def get_coll():
    c = bpy.data.collections.get(COLL)
    if not c:
        c = bpy.data.collections.new(COLL)
        bpy.context.scene.collection.children.link(c)
    return c

def clear_coll():
    c = get_coll()
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    return c

def mesh_obj(name, verts, faces, coll, material=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    if material:
        me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = True
    return o

def tube_geom(points, radius, verts, faces, sides=6, taper=0.55):
    """Append a tapered tube along a polyline (real vein/tendon geometry).
    Frames use a fixed reference so short surface-hugging tubes stay stable."""
    if len(points) < 2 or radius <= 0.0005:
        return
    base = len(verts)
    for j, pt in enumerate(points):
        t = j / (len(points) - 1)
        r = radius * (1.0 - (1.0 - taper) * t)
        if j == 0:
            tang = (points[1] - points[0])
        elif j == len(points) - 1:
            tang = (points[-1] - points[-2])
        else:
            tang = (points[j + 1] - points[j - 1])
        if tang.length < 1e-6:
            tang = Vector((0, 0, 1))
        tang.normalize()
        ref = Vector((0, -1, 0)) if abs(tang.y) < 0.85 else Vector((1, 0, 0))
        side = tang.cross(ref).normalized()
        up = side.cross(tang).normalized()
        for i in range(sides):
            a = 2 * math.pi * i / sides
            off = side * (math.cos(a) * r) + up * (math.sin(a) * r)
            verts.append(tuple(pt + off))
    for j in range(len(points) - 1):
        for i in range(sides):
            a = base + j * sides + i
            b = base + j * sides + (i + 1) % sides
            faces.append((a, b, b + sides, a + sides))

def iris_mat(name, recipe, p):
    """Plain (non-vertex-colour) component material from a shared
    BioForge recipe: pre-grow bark, tendon cords, resin rim.
    Gloss/colour/subsurface come from the Materials dials; the
    subsurface radius keeps the old green-bleed tint (the library
    refresh never touches radius). diffuse_color (Solid shading)
    is set by _bf_apply from the colour dial."""
    _sync_palette(p)
    m = bf_make_material(name, recipe, p, owner=BF_OWNER)
    for nd in m.node_tree.nodes:
        if nd.type == 'BSDF_PRINCIPLED':
            nd.inputs["Subsurface Radius"].default_value = (0.15, 0.45, 0.12)
    return m

def vein_attr_mat(name, base, recipe, p, estr=1.0, alpha=1.0,
                  pulse_speed=1.1):
    """Veins IN THE MATERIAL (v1.4): base colour from 'Col' (dark rim /
    green core baked per-vertex), emission from 'vein_glow' multiplied
    by a pulse wave phased by 'pulse_phase' (branch depth), so the
    surge travels trunk -> twig through the texture itself. No tube
    geometry anywhere. diffuse_color fallback keeps Solid mode coloured.
    v1.5: tagged with a shared recipe and _bf_apply'd -- Base Color
    and Emission Color are LINKED, so the library skips them and the
    vertex palette + pulse survive; gloss/subsurface/coat/transmission
    follow the Materials dials live."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*base, 1)
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (640, 0)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (360, 0)
    b.inputs["Alpha"].default_value = alpha
    # Export-safe emission (2026-12-18 Godot white-disc fix): glTF
    # cannot carry Attribute graphs -- a linked Emission Color
    # exports as emissiveFactor [1,1,1] (white blowout) and an
    # Attribute-fed Base Color exports white, whatever the socket
    # defaults say. So: Col rides a VertexColor node (exports as
    # COLOR_0, final baked colour), Emission Color is the constant
    # vein green, and the per-vertex vein mask x pulse drives
    # Emission Strength instead (exporter falls back to the socket
    # default below: a dim sane glow, feel_office does the rest).
    b.inputs["Emission Color"].default_value = (0.0045, 0.0255, 0.0075, 1.0)  # vein x0.03: exporter folds strength at mask=1, uniform wash must stay under dark petal base; Godot feel_office owns real glow
    b.inputs["Emission Strength"].default_value = estr * 0.18
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Subsurface Radius"].default_value = (0.12, 0.4, 0.1)
    col = nt.nodes.new("ShaderNodeVertexColor"); col.layer_name = "Col"
    col.location = (-260, 140)
    glow = nt.nodes.new("ShaderNodeVertexColor")
    glow.layer_name = "vein_glow"
    glow.location = (-260, -80)
    sep = nt.nodes.new("ShaderNodeSeparateColor"); sep.location = (-80, -80)
    ph = nt.nodes.new("ShaderNodeAttribute"); ph.attribute_name = "pulse_phase"
    ph.location = (-260, -280)
    time = nt.nodes.new("ShaderNodeValue"); time.name = "PulseTime"
    time.location = (-260, -440)
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = -6.28318; mul.location = (-40, -280)
    add = nt.nodes.new("ShaderNodeMath"); add.operation = 'ADD'
    add.location = (100, -340)
    sine = nt.nodes.new("ShaderNodeMath"); sine.operation = 'SINE'
    sine.location = (240, -340)
    scale = nt.nodes.new("ShaderNodeMath"); scale.operation = 'MULTIPLY_ADD'
    scale.inputs[1].default_value = 0.75; scale.inputs[2].default_value = 0.85
    scale.location = (380, -340)
    # strength = vein_glow green x pulse x estr (was: emission
    # colour = vein_glow rgb x pulse at constant estr -- same look)
    gmul = nt.nodes.new("ShaderNodeMath"); gmul.operation = 'MULTIPLY'
    gmul.location = (40, -80)
    gain = nt.nodes.new("ShaderNodeMath"); gain.operation = 'MULTIPLY'
    gain.name = "BFVeinGain"; gain.inputs[1].default_value = estr
    gain.location = (200, -80)
    nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(ph.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs[0], add.inputs[0])
    nt.links.new(time.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], sine.inputs[0])
    nt.links.new(sine.outputs[0], scale.inputs[0])
    nt.links.new(glow.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], gmul.inputs[0])
    nt.links.new(scale.outputs[0], gmul.inputs[1])
    nt.links.new(gmul.outputs[0], gain.inputs[0])
    nt.links.new(gain.outputs[0], b.inputs["Emission Strength"])
    nt.links.new(b.outputs[0], out.inputs[0])
    if alpha < 1:
        m.surface_render_method = 'DITHERED'
    drv = time.outputs[0].driver_add("default_value")
    drv.driver.type = 'SCRIPTED'
    drv.driver.expression = f"frame * 0.09 * {pulse_speed:.3f}"
    var = drv.driver.variables.new(); var.name = "frame"
    var.type = 'SINGLE_PROP'
    var.targets[0].id_type = 'SCENE'
    var.targets[0].id = bpy.context.scene
    var.targets[0].data_path = "frame_current"
    # Shared recipe tag + dial values (linked inputs skipped, above).
    m["bf_recipe"] = recipe
    m["bf_owner"] = BF_OWNER
    _sync_palette(p)  # scans folder first (v1.6)
    m["bf_source"] = bf_recipe_source(recipe)
    _bf_apply(m, recipe, p)
    return m

def set_viewport_material_preview():
    # Force Material Preview + Solid colour=Material so colour/veins show
    # without Adam hunting shading buttons. Safe headless (no areas).
    try:
        for area in bpy.context.screen.areas:
            if area.type != 'VIEW_3D': continue
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.shading.type = 'MATERIAL'
                    try: space.shading.color_type = 'MATERIAL'
                    except Exception: pass
    except Exception:
        pass

def set_pulse_driver(mat, base, speed, glow_factor=1.0):
    """Animate a material's Emission Strength with the frame counter.
    Global (no depth) pulse for petal/membrane veins; the skin and the
    main vessels pulse by branch depth via a PulseTime node instead."""
    if not mat or not mat.use_nodes:
        return
    mat["pulse_base"] = base
    for nd in mat.node_tree.nodes:
        if nd.type == 'BSDF_PRINCIPLED':
            sock = nd.inputs["Emission Strength"]
            drv = sock.driver_add("default_value")
            drv.driver.type = 'SCRIPTED'
            drv.driver.expression = (
                f"{base * glow_factor:.4f}*(0.45+1.05*(0.5+0.5*"
                f"sin(frame*0.09*{speed:.3f})))")
            if not drv.driver.variables:
                var = drv.driver.variables.new(); var.name = "frame"
                var.type = 'SINGLE_PROP'
                var.targets[0].id_type = 'SCENE'
                var.targets[0].id = bpy.context.scene
                var.targets[0].data_path = "frame_current"

def ensure_playing():
    """Pulse is frame-driven: if the timeline is paused it looks
    frozen (Adam: 'can't see the pulse speed'). Auto-play on Build
    and on pulse-slider changes. GUI only, never toggles OFF."""
    if bpy.app.background:
        return
    try:
        scr = bpy.context.screen
        if scr is None or scr.is_animation_playing:
            return
        win = bpy.context.window
        area = next((a for a in scr.areas if a.type == 'VIEW_3D'), None)
        if win and area:
            with bpy.context.temp_override(window=win, area=area):
                bpy.ops.screen.animation_play()
        else:
            bpy.ops.screen.animation_play()
    except Exception:
        pass

# ---------------------------------------------------------------- params
def P():
    return bpy.context.scene.weird_iris

def is_house(p):
    return getattr(p, "variant", "pedestal") == "house"

def ring_rx(p):
    # Portal width: independent X scale of the opening/ring.
    # House door is pinned to the web scale: radius 1.0 m.
    if is_house(p):
        return 1.0
    return p.ring_radius * p.portal_width

def ring_center(p):
    if is_house(p):
        # House iris in a 2.5 m wall panel: centre 1.25 m (dropped
        # 2 cm, Adam 2026-12-17, tangent fix), oval rz 1.08 +
        # tube 0.15 = outer 2.46 m tall, top 2.48 m (35 mm wall
        # band above CSG hole), bottom 0.02 m over flat sill.
        return Vector((0, 0, 1.25)), 1.08
    rz = p.ring_radius * p.ring_oval
    return Vector((0, 0, p.Y_cut + rz - p.tube * 0.95)), rz

# ---------------------------------------------------------------- skin base
def pedestal_geom(p, verts, faces):
    seg, rings = 72, 18
    base = len(verts)
    for j in range(rings + 1):
        y = p.Y_cut * j / rings
        r = max(0.02, p.R * (1 - math.sqrt(min(y, p.H * 0.999) / p.H)))
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((r * math.cos(a), p.s_z * r * math.sin(a), y))
    for j in range(rings):
        for i in range(seg):
            a = base + j * seg + i; b = base + j * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    # top + bottom caps (fans)
    top = len(verts); verts.append((0, 0, p.Y_cut))
    bot = len(verts); verts.append((0, 0, 0))
    for i in range(seg):
        a = base + rings * seg + i; b = base + rings * seg + (i + 1) % seg
        faces.append((a, b, top))
        faces.append((base + (i + 1) % seg, base + i, bot))

def torus_geom(p, verts, faces):
    C, rz = ring_center(p)
    seg, tub = 72, 20
    base = len(verts)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        cx, cz = ring_rx(p) * math.cos(a), C.z + rz * math.sin(a)
        # outward radial direction in XZ (approx ellipse normal)
        rad = Vector((math.cos(a) / max(ring_rx(p), .01), 0,
                      math.sin(a) / max(rz, .01))).normalized()
        for j in range(tub):
            t = 2 * math.pi * j / tub
            off = rad * (math.cos(t) * p.tube) + Vector((0, math.sin(t) * p.tube * 1.08, 0))
            verts.append((cx + off.x, off.y, cz + off.z))
    for i in range(seg):
        for j in range(tub):
            a = base + i * tub + j
            b = base + ((i + 1) % seg) * tub + j
            faces.append((a, b, b + 1 if j + 1 < tub else b - tub + 1,
                          a + 1 if j + 1 < tub else a - tub + 1))

def blob_geom(center, radii, verts, faces):
    seg, rings = 20, 12
    base = len(verts)
    for j in range(rings + 1):
        phi = math.pi * j / rings
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((center.x + radii.x * math.sin(phi) * math.cos(a),
                          center.y + radii.y * math.sin(phi) * math.sin(a),
                          center.z + radii.z * math.cos(phi)))
    for j in range(rings):
        for i in range(seg):
            a = base + j * seg + i; b = base + j * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))

def threshold_geom(verts, faces):
    # Flat root sill for the house door: a low tapered bar under the
    # frame (top 0.085 m) you step OVER, not a trunk you climb.
    # Fused into the skin by the same voxel remesh as everything.
    base = len(verts)
    # bottom rectangle (wider) -> top rectangle (narrower, rounded feel)
    for (hx, hy, z) in ((0.92, 0.21, 0.0), (0.88, 0.185, 0.045),
                        (0.80, 0.15, 0.085)):
        for (x, y) in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
            verts.append((x, y, z))
    for ring in range(2):
        a0 = base + ring * 4
        for i in range(4):
            faces.append((a0 + i, a0 + (i + 1) % 4,
                          a0 + 4 + (i + 1) % 4, a0 + 4 + i))
    faces.append((base + 8, base + 9, base + 10, base + 11))  # top
    faces.append((base + 3, base + 2, base + 1, base + 0))    # bottom

def build_skin(p, coll):
    verts, faces = [], []
    if is_house(p):
        torus_geom(p, verts, faces)
        threshold_geom(verts, faces)
        # root feet where frame meets sill, both sides
        for sx in (-1, 1):
            blob_geom(Vector((sx * 0.93, 0, 0.12)),
                      Vector((0.13, 0.14, 0.15)), verts, faces)
    else:
        pedestal_geom(p, verts, faces)
        torus_geom(p, verts, faces)
    # root-grip swellings: pedestal mass climbing the ring's lower arc
    C, rz = ring_center(p)
    rng = random.Random(p.seed)
    for k in range(0 if is_house(p) else 9):
        a = math.pi * (1.15 + 0.7 * k / 8) + rng.uniform(-.05, .05)  # lower arc
        cx = ring_rx(p) * math.cos(a) * 1.02
        cz = C.z + rz * math.sin(a)
        s = p.tube * rng.uniform(0.9, 1.35) * (0.55 + 0.7 * p.fusion)
        blob_geom(Vector((cx, rng.uniform(-.12, .12), max(cz, p.Y_cut * .55))),
                  Vector((s, s * .8, s * 1.25)), verts, faces)
    skin = mesh_obj("PortalSkin", verts, faces, coll,
                    iris_mat("PedestalRingBark", "bark", p))
    bf_tag_object(skin, "bark", owner=BF_OWNER, component="portal_skin")
    # THE FUSION: voxel remesh = smooth union of all three masses into
    # one skin; bigger voxels + relax = fatter fillet.
    rem = skin.modifiers.new("FusionRemesh", 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = (0.034 if is_house(p) else 0.095 - 0.045 * p.fusion)
    rem.use_smooth_shade = True
    sm = skin.modifiers.new("FusionRelax", 'SMOOTH')
    sm.factor = 0.45 + 0.3 * p.fusion
    sm.iterations = 3
    return skin

# ---------------------------------------------------------------- petals / membrane / rim
PETAL_ROWS, PETAL_COLS = 30, 21

def petal_vein_segments():
    """Branching vein network in petal (u, v) space: centre rib from
    base to tip (depth grows along it), diagonal side veins splitting
    off the rib toward the edges (deeper). Returns segments
    (u0, v0, u1, v1, depth0, depth1, halfwidth_m). Baked into vertex
    attributes -- no tube geometry (v1.4)."""
    segs = []
    steps = 12
    for i in range(steps):
        v0, v1 = i / steps, (i + 1) / steps
        segs.append((0.0, v0, 0.0, v1, v0 * 0.45, v1 * 0.45, 0.024))
    for sgn in (-1, 1):
        for j in range(6):
            v0 = 0.12 + j * 0.14
            prev = (0.0, v0)
            for t in range(1, 5):
                f = t / 4.0
                pt = (sgn * 0.88 * f ** 0.85, v0 + 0.15 * f)
                segs.append((prev[0], prev[1], pt[0], pt[1],
                             0.45 + (f - 0.25) * 0.5, 0.45 + f * 0.5, 0.017))
                prev = pt
    return segs

def petal_geom(p):
    # pointed leaf blade, local +Z = length, slight cup in Y.
    # Fine grid (26x15) so attribute veins resolve on the blade.
    # Vein channels are CARVED into the blade (pushed +Y, into the
    # leaf) with the green living in Col/vein_glow/pulse_phase.
    rows, cols = PETAL_ROWS, PETAL_COLS
    segs = petal_vein_segments()
    verts, faces = [], []
    col_vals, glow_vals, phase_vals, mask_vals = [], [], [], []
    for j in range(rows + 1):
        v = j / rows
        w = p.petal_width * math.sin(math.pi * min(1, 0.15 + v * 0.95)) ** 0.7 * (1 - v * 0.55)
        for i in range(cols):
            u = i / (cols - 1) * 2 - 1
            # distance to vein network, in metres on the blade
            best_m, best_depth = 0.0, 0.0
            for (u0, v0, u1, v1, d0, d1, hw) in segs:
                ax, ay = u0 * p.petal_width, v0 * p.petal_length
                bx, by = u1 * p.petal_width, v1 * p.petal_length
                px, py = u * p.petal_width, v * p.petal_length
                dx, dy = bx - ax, by - ay
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy)
                                 / max(dx * dx + dy * dy, 1e-9)))
                dist = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
                m = math.exp(-(dist / hw) ** 2)
                if m > best_m:
                    best_m, best_depth = m, d0 + (d1 - d0) * t
            vm = min(1.0, best_m * p.petal_vein)
            carve = 0.007 * vm - 0.0025 * math.exp(-((best_m - 0.45) / 0.3) ** 2) * p.petal_vein
            verts.append((u * w,
                          -0.05 * (1 - u * u) - 0.10 * v * v + carve,
                          v * p.petal_length))
            base = srgb("#8a2578"); edge = srgb("#3d0f42")
            c = [edge[k] + (base[k] - edge[k]) * (1 - abs(u) * 0.7)
                 for k in range(3)]
            vein_col = [VEIN_RIM[k] + (VEIN_CORE[k] - VEIN_RIM[k]) *
                        min(1.0, vm * 1.4) for k in range(3)]
            mixw = min(1.0, vm ** 2 * 1.6)
            col_vals.extend([c[k] * (1 - mixw) + vein_col[k] * mixw
                             for k in range(3)] + [1.0])
            g = vm ** 2 * (0.35 + 0.45 * best_depth)
            glow_vals.extend([VEIN_PULSE[0] * g, VEIN_PULSE[1] * g,
                              VEIN_PULSE[2] * g, 1.0])
            phase_vals.append(best_depth)
            mask_vals.append(vm)
    for j in range(rows):
        for i in range(cols - 1):
            a = j * cols + i
            faces.append((a, a + 1, a + cols + 1, a + cols))
    return verts, faces, col_vals, glow_vals, phase_vals, mask_vals

def petal_furl_positions(p, verts, t):
    """Blade vertex positions at furl t (0 flat shield, 1 coiled).

    Centreline integration in local petal space (+Z = length,
    bend toward -Y). Roll front at s = t*(L+band)-band/2 so t=0
    is fully flat and t=1 fully coiled; smoothstep band blends
    curvature at the front. Total roll = petal_curl degrees
    (default 270 = 3/4 furled), distributed tip-tight."""
    L = max(0.05, p.petal_length)
    total = math.radians(max(0.0, getattr(p, "petal_curl", 270.0)))
    band = 0.34 * L   # wide front: no kink/starburst mid-furl
    front = t * (L + band) - band * 0.5
    rows = PETAL_ROWS
    ds = L / rows
    theta = 0.0
    cy = cz = 0.0
    stations = []          # (centre_y, centre_z, theta) per row
    for j in range(rows + 1):
        s = j * ds
        stations.append((cy, cz, theta))
        v = s / L
        k_coil = (total / L) * (0.75 + 0.5 * v)
        behind = 1.0 - smoothstep(front - band * 0.5,
                                  front + band * 0.5, s)
        theta += k_coil * behind * ds
        cy += -math.sin(theta) * ds
        cz += math.cos(theta) * ds
    cols = PETAL_COLS
    out = []
    for vi, (x, y, z) in enumerate(verts):
        j = min(rows, vi // cols)
        cy, cz, th = stations[j]
        # cup/carve offset y rides the rotated blade normal
        out.append((x, cy + y * math.cos(th), cz + y * math.sin(th)))
    return out

def build_petals(p, coll):
    # Per-section materials: petal blade x2 tints, veins in material.
    # Both tints share the petal recipe/dials (v1.5): the vibrant
    # variant's old rough/sss split is gone, its diffuse tint is
    # re-applied after _bf_apply so Solid mode still alternates.
    mats = [vein_attr_mat("PetalBlade", srgb("#7a1f6e"), "petal", p,
                          estr=0.9 * p.bloodGlow,
                          pulse_speed=p.pulseSpeed),
            vein_attr_mat("PetalBladeVibrant", srgb("#93307f"), "petal", p,
                          estr=0.9 * p.bloodGlow,
                          pulse_speed=p.pulseSpeed)]
    mats[1].diffuse_color = (*srgb("#93307f"), 1)
    verts, faces, cols, glows, phases, masks = petal_geom(p)
    petals = []
    # Portal is enterable from EITHER side: full petal set per face.
    for tag in ("F", "B"):
        for k in range(p.petal_count):
            o = mesh_obj(f"Petal{tag}{k:02d}", verts, faces, coll, mats[k % 2])
            bf_tag_object(o, "petal", owner=BF_OWNER, component="petal")
            me = o.data
            me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
            me.color_attributes["Col"].data.foreach_set("color", cols)
            me.color_attributes.new("vein_glow", 'FLOAT_COLOR', 'POINT')
            me.color_attributes["vein_glow"].data.foreach_set("color", glows)
            me.attributes.new("pulse_phase", 'FLOAT', 'POINT')
            me.attributes["pulse_phase"].data.foreach_set("value", phases)
            me.attributes.new("vein_mask", 'FLOAT', 'POINT')
            me.attributes["vein_mask"].data.foreach_set("value", masks)
            # Furl shape keys (v1.10, flipped one-petal practice):
            # Basis = FLAT shield against the iris. Each furl key
            # integrates the blade centreline with curvature only
            # BEHIND a roll front travelling base -> tip, so the
            # base coils first and the tip coils last; ahead of
            # the front the blade stays flat (tangent to the coil).
            # End state 3/4 furled: total tip roll = the "Petal
            # furl (degrees)" slider (default 270), tip tighter
            # than base (profile 0.75..1.25, mean 1). Bend toward
            # local -Y = out of the door face, back over the ring
            # on BOTH faces (pose basis flips with side).
            o.shape_key_add(name="Basis")
            for q in (0.25, 0.5, 0.75, 1.0):
                key = o.shape_key_add(name="furl%03d" % int(q * 100))
                for vi, co in enumerate(petal_furl_positions(p, verts, q)):
                    key.data[vi].co = co
            o.color = (*srgb("#8a2578"), 1)
            sol = o.modifiers.new("Thickness", 'SOLIDIFY')
            sol.thickness = 0.02
            petals.append(o)
    return petals

def pose_petals(p):
    C, rz = ring_center(p)
    # Petals furl over door_open 0..petal_phase_end (default 0.75,
    # v1.11 overlap), STAGGERED: each petal starts at a different
    # point in the phase (hash order, so neighbours don't move in
    # lockstep). Stagger window scales with the end slider: first
    # petal starts at 0, last starts at 32% of the phase, each
    # petal's own furl takes 68% of it, so the last petal finishes
    # exactly at petal_phase_end (old 0.16/0.34 split at end=0.5).
    petal_end = max(0.05, min(1.0, getattr(p, "petal_phase_end", 0.75)))
    house = is_house(p)
    for side, tag in ((-1, "F"), (1, "B")):          # both faces
     for k in range(p.petal_count):
        o = bpy.data.objects.get(f"Petal{tag}{k:02d}")
        if not o:
            continue
        a = 2 * math.pi * k / max(p.petal_count,1) + 0.12
        order = ((k * 5 + (0 if tag == "F" else 3)) % max(p.petal_count, 1))
        start = 0.32 * petal_end * order / max(p.petal_count - 1, 1)
        phase = smoothstep(start, start + 0.68 * petal_end, p.door_open)
        if o.data.shape_keys:
            # Crossfade the four furl keys (triangular weights);
            # phase 0 = flat shield, 1 = 3/4-coiled over the ring.
            for q in (0.25, 0.5, 0.75, 1.0):
                name = "furl%03d" % int(q * 100)
                if name in o.data.shape_keys.key_blocks:
                    w = max(0.0, 1.0 - abs(phase - q) / 0.25)
                    o.data.shape_keys.key_blocks[name].value = \
                        w if house else 0.0
        # House petals sit proud of the frame face (+0.10) so the
        # curl scroll clears the ring instead of crossing planes.
        base = Vector((ring_rx(p) * math.cos(a),
                       side * (p.tube * 0.95 + (0.10 if house else 0.0)),
                       C.z + rz * math.sin(a)))
        inward = Vector((-math.cos(a), 0, -math.sin(a) / p.ring_oval)).normalized()
        outward = -inward
        # blade direction: inward (closed, covering iris) -> swung out/up
        # House: NO rigid swing (v1.10) -- the travelling-front
        # furl does the work, base pinned at the ring, coil
        # rolling back over the frame on its own face.
        # Pedestal keeps its swing (furl keys stay 0 there).
        swing = phase * (0.0 if house else 2.35)
        # blade swings inward -> toward viewer -> outward, all petals alike
        direction = (inward * math.cos(swing)
                     + Vector((0, side, 0)) * math.sin(swing)).normalized()
        # flip tangent on the back so blade cup + veins face out
        axis = Vector((-math.sin(a), 0, math.cos(a))).normalized() * (-side)
        # basis: local Z = direction, local X = tangent, Y = cross
        x = axis; z = direction; y = z.cross(x).normalized(); x = y.cross(z).normalized()
        m = Matrix(((x.x, y.x, z.x, base.x), (x.y, y.y, z.y, base.y),
                    (x.z, y.z, z.z, base.z), (0, 0, 0, 1)))
        o.matrix_world = m

def membrane_point(p, side, u, v, phase):
    """One point on a membrane half. u: 0 rim .. 1 centre slit,
    v: -1 bottom .. 1 top. Grid, tendons and veins all use this, so
    the geometry always hugs the membrane as it opens."""
    C, rz = ring_center(p)
    half_w = ring_rx(p) * math.sqrt(max(0.0, 1 - v * v))
    # closed: halves expand to centre (sealed). open: centre edge
    # contracts toward rim, slit widens, rim stays pinned.
    reach = 1.0 - phase * 0.62 * (1 - abs(v) ** 1.5)
    x = side * half_w * (1 - u * reach)
    bulge = -0.16 * math.sin(math.pi * u) * (1 - v * v) * (1 - phase * .6)
    ang = math.atan2(v, side * max(0.05, 1 - u))
    tendon = max(0.0, math.cos(ang * 9.0)) ** 6 * math.sin(math.pi * u)
    vein = max(0.0, 1 - abs(math.sin(ang * 5.0 + u * 4.0)) * 2.2) * u
    bulge -= (tendon * 0.045 * p.membrane_tendon
              + vein * 0.02 * p.membrane_vein)
    return Vector((x, bulge, C.z + rz * v)), vein, tendon

def membrane_vein_segments(p, side):
    """Recursive branching veins in membrane (u, v) space: stems
    enter at the rim (u=0) and split toward the slit (u=1), depth
    growing along the branch. Baked into attributes (v1.4)."""
    rng = random.Random(p.seed + (31 if side < 0 else 47))
    segs = []
    def vgrow(u, v, du, dv, depth):
        for _ in range(rng.randint(3, 5)):
            u2, v2 = u + du, v + dv
            dv += rng.uniform(-0.03, 0.03)
            if u2 > 0.98 or abs(v2) > 0.95:
                break
            segs.append((u, v, u2, v2, depth, depth + 0.18))
            u, v = u2, v2
            if depth < 2.6 and rng.random() < 0.45:
                sgn = 1 if rng.random() < 0.5 else -1
                vgrow(u, v, du * 0.85, dv + sgn * rng.uniform(0.05, 0.11),
                      depth + 0.8)
    for k in range(5):
        v0 = -0.7 + k * 0.35 + rng.uniform(-0.05, 0.05)
        vgrow(0.02, v0, 0.11, -v0 * 0.03, 0.0)
    return segs

def build_membrane(p, coll):
    mat = vein_attr_mat("MembraneVeiny", srgb("#1e5c2a"), "membrane", p,
                        estr=1.0 * p.bloodGlow, alpha=0.96,
                        pulse_speed=p.pulseSpeed)
    halves = []
    for side in (-1, 1):
        tag = 'L' if side < 0 else 'R'
        o = mesh_obj(f"Membrane{tag}", [(0, 0, 0)], [], coll, mat)
        bf_tag_object(o, "membrane", owner=BF_OWNER, component="membrane")
        o["side"] = side
        halves.append(o)
        # Tendon cords stay as geometry (they read as tendons, not
        # veins) -- thin, sunk, subtle. No vein tubes (v1.4).
        # Vein recipe (emission colour/strength from the library);
        # the pulse driver then owns Emission Strength, so a dial
        # refresh cannot stomp it (_bf_apply checks animation_data).
        tmat = iris_mat("MembraneTendons", "vein", p)
        set_pulse_driver(tmat, 0.18, p.pulseSpeed,
                         0.4 + 0.5 * p.bloodGlow)
        to = mesh_obj(f"MembraneTendons{tag}", [(0, 0, 0)], [], coll, tmat)
        bf_tag_object(to, "vein", owner=BF_OWNER, component="tendon")
        to["side"] = side
    return halves

def pose_membrane(p):
    # Iris slit widens over door_open membrane_phase_start..1
    # (default 0.35..1, v1.11 overlap: starts while petals are
    # still furling) via the "open" shape key, so the whole door
    # exports as glTF morphs/animation.
    start = max(0.0, min(0.95, getattr(p, "membrane_phase_start", 0.35)))
    phase = smoothstep(start, 1.0, p.door_open)
    for name in ("MembraneL", "MembraneR",
                 "MembraneTendonsL", "MembraneTendonsR"):
        o = bpy.data.objects.get(name)
        if o and o.data.shape_keys and \
                "open" in o.data.shape_keys.key_blocks:
            o.data.shape_keys.key_blocks["open"].value = phase

def build_membrane_geometry(p):
    # Closed geometry + "open" shape key (v1.8). Attributes (veins)
    # are baked once on the closed grid; the key only moves verts,
    # so vein texture/attributes follow the slit as it widens.
    phase = 0.0
    rows, cols = 44, 22      # fine grid: attribute veins resolve
    for name in ("MembraneL", "MembraneR"):
        o = bpy.data.objects.get(name)
        if not o:
            continue
        side = o["side"]
        segs = membrane_vein_segments(p, side)
        verts, faces = [], []
        mcols, glows, phases, masks, vms = [], [], [], [], []
        for j in range(rows + 1):
            v = j / rows * 2 - 1                       # -1 bottom .. 1 top
            for i in range(cols + 1):
                u = i / cols                           # 0 rim .. 1 centre
                pt, vein, tendon = membrane_point(p, side, u, v, phase)
                # distance to branching network in (u, v), scaled to
                # roughly metres (u span ~ ring radius, v span ~ 2*rz)
                best_m, best_depth = 0.0, 0.0
                for (u0, v0, u1, v1, d0, d1) in segs:
                    ax, ay = u0 * 0.85, v0 * 1.3
                    bx, by = u1 * 0.85, v1 * 1.3
                    px, py = u * 0.85, v * 1.3
                    dx, dy = bx - ax, by - ay
                    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy)
                                     / max(dx * dx + dy * dy, 1e-9)))
                    dist = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
                    m = math.exp(-(dist / 0.014) ** 2)
                    if m > best_m:
                        best_m, best_depth = m, (d0 + (d1 - d0) * t) / 3.2
                vm = min(1.0, best_m * p.membrane_vein)
                # carved channel: sink the vein line into the membrane
                pt = pt + Vector((0, 0.010 * vm, 0))
                verts.append(tuple(pt))
                base = srgb("#1e5c2a"); dark = srgb("#0f3318")
                c = [dark[k] + (base[k] - dark[k]) * (1 - u * 0.5)
                     for k in range(3)]
                vein_col = [VEIN_RIM[k] + (VEIN_CORE[k] - VEIN_RIM[k]) *
                            min(1.0, vm * 1.4) for k in range(3)]
                mixw = min(1.0, vm ** 2 * 1.6)
                c = [c[k] * (1 - mixw) + vein_col[k] * mixw for k in range(3)]
                # tendon shading stays in the colour, subtle
                tw = tendon * 0.30 * p.membrane_tendon
                c = [c[k] * (1 - tw) + VEIN_PULSE[k] * tw for k in range(3)]
                mcols.extend([*c, 1.0])
                g = vm ** 2 * (0.35 + 0.5 * best_depth)
                glows.extend([VEIN_PULSE[0] * g, VEIN_PULSE[1] * g,
                              VEIN_PULSE[2] * g, 1.0])
                phases.append(best_depth)
                masks.append(vm)
                vms.append(vm)
        for j in range(rows):
            for i in range(cols):
                a = j * (cols + 1) + i
                faces.append((a, a + 1, a + cols + 2, a + cols + 1))
        me = o.data
        me.clear_geometry()
        me.from_pydata(verts, [], faces)
        me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        me.color_attributes["Col"].data.foreach_set("color", mcols)
        me.color_attributes.new("vein_glow", 'FLOAT_COLOR', 'POINT')
        me.color_attributes["vein_glow"].data.foreach_set("color", glows)
        me.attributes.new("pulse_phase", 'FLOAT', 'POINT')
        me.attributes["pulse_phase"].data.foreach_set("value", phases)
        me.attributes.new("vein_mask", 'FLOAT', 'POINT')
        me.attributes["vein_mask"].data.foreach_set("value", masks)
        me.update()
        for poly in me.polygons:
            poly.use_smooth = True
        o.shape_key_add(name="Basis")
        open_key = o.shape_key_add(name="open")
        idx = 0
        for j in range(rows + 1):
            v = j / rows * 2 - 1
            for i in range(cols + 1):
                u = i / cols
                pt, _, _ = membrane_point(p, side, u, v, 1.0)
                pt = pt + Vector((0, 0.010 * vms[idx], 0))
                open_key.data[idx].co = pt
                idx += 1
        # --- tendon cords: fan rim -> slit, both faces, thin + sunk
        tag = 'L' if side < 0 else 'R'
        to = bpy.data.objects.get(f"MembraneTendons{tag}")
        if to:
            tv, tf = [], []
            if p.membrane_tendon > 0.01:
             for face in (-1, 1):
                for k in range(9):
                    v0 = -0.82 + k * 0.205
                    pts = []
                    for s in range(9):
                        u = s / 8.0
                        v = v0 * (1 - u * 0.55)
                        pt, _, _ = membrane_point(p, side, u, v, phase)
                        pts.append(pt + Vector((0, face * 0.005, 0)))
                    tube_geom(pts, 0.011 * p.membrane_tendon, tv, tf,
                              sides=6, taper=0.35)
            to.data.clear_geometry()
            if tf:
                to.data.from_pydata(tv, [], tf)
            to.data.update()
            for poly in to.data.polygons:
                poly.use_smooth = True
            if tf and p.membrane_tendon > 0.01:
                # same tube construction at phase 1 = "open" key;
                # vert count is identical by construction.
                ov, of = [], []
                for face in (-1, 1):
                    for k in range(9):
                        v0 = -0.82 + k * 0.205
                        pts = []
                        for s_ in range(9):
                            u = s_ / 8.0
                            v = v0 * (1 - u * 0.55)
                            pt, _, _ = membrane_point(p, side, u, v, 1.0)
                            pts.append(pt + Vector((0, face * 0.005, 0)))
                        tube_geom(pts, 0.011 * p.membrane_tendon, ov, of,
                                  sides=6, taper=0.35)
                if len(ov) == len(tv):
                    to.shape_key_add(name="Basis")
                    ok = to.shape_key_add(name="open")
                    for vi, co in enumerate(ov):
                        ok.data[vi].co = co

def build_rim(p, coll):
    C, rz = ring_center(p)
    rims = []
    for side, tag in ((-1, "F"), (1, "B")):   # resin rim, both faces
     bpy.ops.mesh.primitive_torus_add(major_radius=1.0,
                                     minor_radius=0.035 if is_house(p) else 0.055,
                                     major_segments=64, minor_segments=10,
                                     location=(0, side * p.tube * 0.92, C.z))
     rim = bpy.context.object
     rim.name = f"ResinRim{tag}"
     rim.rotation_euler = (math.pi / 2, 0, 0)
     rim.scale = (ring_rx(p), rz, 1)
     for c in list(rim.users_collection):
         c.objects.unlink(rim)
     coll.objects.link(rim)
     rim.data.materials.append(iris_mat("ResinRimAmber", "resin", p))
     bf_tag_object(rim, "resin", owner=BF_OWNER, component="rim")
     rims.append(rim)
    return rims

# ---------------------------------------------------------------- veins (branching)
def vein_branches(p):
    """Parametric branching vein network ON the fused surfaces.

    v1.1 grew veins in world space and snapped them to the ring
    ellipse, so on the ring they sat INSIDE the tube and read as
    faint blotches; trunks also stalled at the pedestal top.
    v1.2 grows in surface coordinates instead:
      * trunks rise the pedestal front/back (angle phi around the
        vertical axis, near -Y / +Y), leaning toward the ring;
      * at the pedestal top each trunk crosses the fusion seam onto
        the ring at its bottom arc and splits into branches that
        CLIMB both arcs of the ring (arc angle a), recursively
        splitting, radius tapering by depth;
      * every point sits on the tube's front/back surface (tube
        angle psi near the face), wobbling slightly around the tube
        so veins wrap like they are under skin, not decals.
    Returns segments (a, b, depth, radius), world space.
    Pulse phase = depth, so the surge runs trunk -> twig."""
    rng = random.Random(p.seed + 7)
    C, rz = ring_center(p)
    segs = []

    def pedestal_pt(phi, z):
        r = max(0.05, p.R * (1 - math.sqrt(max(z, 0.0) / p.H)))
        return Vector((r * math.cos(phi), p.s_z * r * math.sin(phi), z))

    def ring_pt(a, face, wobble):
        # a: arc angle (0 = +X side, pi/2 = top, -pi/2 = bottom).
        # face: -1 front (-Y), +1 back. wobble: tube-angle offset
        # from the face-most line, so veins wander over the tube.
        ex, ez = ring_rx(p) * math.cos(a), C.z + rz * math.sin(a)
        rad = Vector((math.cos(a) / max(ring_rx(p), .01), 0,
                      math.sin(a) / max(rz, .01))).normalized()
        psi = face * math.pi / 2 + wobble   # tube angle, face-most
        off = rad * (math.cos(psi) * p.tube) \
            + Vector((0, math.sin(psi) * p.tube * 1.08, 0))
        return Vector((ex + off.x, off.y, ez + off.z))

    def add_path(pts, depth, radius):
        for i in range(len(pts) - 1):
            segs.append((pts[i], pts[i + 1], depth, radius))

    def climb(a, direction, face, depth, radius, steps, wobble):
        """Branch climbing the ring arc from angle a."""
        pts = [ring_pt(a, face, wobble)]
        for s in range(steps):
            a += direction * rng.uniform(0.10, 0.16)
            wobble += rng.uniform(-0.16, 0.16)
            wobble = max(-0.85, min(0.85, wobble))
            pts.append(ring_pt(a, face, wobble))
            if depth < 4 and rng.random() < 0.20 * p.veinDensity:
                # split: child keeps climbing, veers around the tube
                # and may reverse arc direction (anastomosing twig)
                cdir = direction if rng.random() < 0.75 else -direction
                climb(a, cdir, face, depth + 1, radius * 0.62,
                      max(2, steps - s - 1),
                      wobble + rng.choice((-1, 1)) * rng.uniform(0.25, 0.55))
        add_path(pts, depth, radius)

    trunks = max(3, int(round(6 * p.veinDensity)))
    if is_house(p):
        # House door: veins root at the threshold/frame bottom arc
        # and climb both arcs; no pedestal to rise up.
        for face in (-1, 1):
            for k in range(trunks):
                spread = (k / max(trunks - 1, 1) - 0.5) * 1.5
                a0 = -math.pi / 2 + spread * 0.55 + rng.uniform(-0.08, 0.08)
                direction = 1 if spread >= 0 else -1
                climb(a0, direction, face, 1, 0.030,
                      rng.randint(9, 13), rng.uniform(-0.25, 0.25))
                climb(a0, -direction, face, 2, 0.020,
                      rng.randint(5, 8), rng.uniform(-0.4, 0.4))
        return segs
    for face in (-1, 1):                    # front AND back
        face_phi = face * math.pi / 2       # pedestal angle of the face
        for k in range(trunks):
            spread = (k / max(trunks - 1, 1) - 0.5) * 1.5
            phi = face_phi + spread + rng.uniform(-0.12, 0.12)
            # trunk up the pedestal, leaning toward the ring centre
            pts = []
            steps = 7
            for s in range(steps + 1):
                t = s / steps
                z = 0.04 + t * (p.Y_cut - 0.02)
                ph = phi + (face_phi - phi) * t * 0.45 \
                    + math.sin(t * 5.0 + k) * 0.05
                pts.append(pedestal_pt(ph, z))
            add_path(pts, 0, 0.060)
            # side twigs on the pedestal
            for _ in range(2):
                t0 = rng.uniform(0.3, 0.8)
                z0 = 0.04 + t0 * (p.Y_cut - 0.02)
                ph0 = phi + (face_phi - phi) * t0 * 0.45
                sgn = rng.choice((-1, 1))
                twig = [pedestal_pt(ph0 + sgn * 0.16 * math.sin(i * 0.7),
                                    z0 + 0.085 * i) for i in range(5)]
                add_path(twig, 2, 0.024)
            # CROSS THE SEAM: trunk top -> ring bottom arc, then climb.
            # Bottom arc angle offset follows the trunk's lean so
            # left trunks feed the left arc, right trunks the right.
            a0 = -math.pi / 2 + spread * 0.55 + rng.uniform(-0.08, 0.08)
            seam = [pts[-1], ring_pt(a0, face, rng.uniform(-0.2, 0.2))]
            add_path(seam, 0, 0.054)
            direction = 1 if spread >= 0 else -1
            # main climb up its own arc, past the side, toward the top
            climb(a0, direction, face, 1, 0.047,
                  rng.randint(9, 13), rng.uniform(-0.25, 0.25))
            # and a counter-branch up the other arc (depth 2, thinner)
            climb(a0, -direction, face, 2, 0.031,
                  rng.randint(5, 8), rng.uniform(-0.4, 0.4))
    return segs

def _vnoise_np(np, pts, seed):
    """Vectorised value noise (same hash family as vnoise) so the
    subdivided skin (~40k verts) grows in seconds, sliders stay live."""
    fl = np.floor(pts)
    f = pts - fl
    u = f * f * (3 - 2 * f)
    def h(ix, iy, iz):
        n = np.sin(ix * 127.1 + iy * 311.7 + iz * 74.7 + seed * 0.913) * 43758.5453
        return n - np.floor(n)
    x0, y0, z0 = fl[:, 0], fl[:, 1], fl[:, 2]
    ux, uy, uz = u[:, 0], u[:, 1], u[:, 2]
    def L(a, b, t): return a + (b - a) * t
    return L(L(L(h(x0, y0, z0), h(x0+1, y0, z0), ux),
               L(h(x0, y0+1, z0), h(x0+1, y0+1, z0), ux), uy),
             L(L(h(x0, y0, z0+1), h(x0+1, y0, z0+1), ux),
               L(h(x0, y0+1, z0+1), h(x0+1, y0+1, z0+1), ux), uy), uz)

def _fbm_np(np, pts, seed, octaves=3):
    s = np.zeros(len(pts)); amp, f = 0.5, 1.0
    for i in range(octaves):
        s = s + amp * _vnoise_np(np, pts * f, seed + i * 17)
        f *= 2.1; amp *= 0.5
    return s

def grow_organic(p):
    skin = bpy.data.objects.get("PortalSkin")
    if not skin:
        return
    if "vein_mask" in skin.data.attributes:
        # already grown: displacement is destructive, start fresh
        regrow_skin(p)
        return
    # bake the fusion: evaluated (remeshed+relaxed) mesh becomes the skin
    dg = bpy.context.evaluated_depsgraph_get()
    ev = skin.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    old = skin.data
    skin.data = me
    skin.modifiers.clear()
    if old.users == 0:
        bpy.data.meshes.remove(old)
    # v1.4: subdivide once so attribute veins resolve on the skin
    # (voxel spacing ~6.5 cm aliased vein colour into dashes -- the
    # reason v1.2 resorted to tubes; Adam wants veins in material).
    sub = skin.modifiers.new("VeinResolution", 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 1
    dg = bpy.context.evaluated_depsgraph_get()
    ev = skin.evaluated_get(dg)
    me2 = bpy.data.meshes.new_from_object(ev)
    old = skin.data
    skin.data = me2
    skin.modifiers.clear()
    if old.users == 0:
        bpy.data.meshes.remove(old)
    me = skin.data
    me.calc_loop_triangles()
    n = len(me.vertices)
    import numpy as np
    pts = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", pts)
    pts = pts.reshape(n, 3)
    normals = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("normal", normals)
    normals = normals.reshape(n, 3)
    rng = random.Random(p.seed)
    centres = np.array([tuple(me.vertices[rng.randrange(n)].co)
                        for _ in range(26)])
    segs = vein_branches(p)
    A = np.array([tuple(s[0]) for s in segs]); B = np.array([tuple(s[1]) for s in segs])
    dep = np.array([s[2] for s in segs], dtype=np.float64)
    rad = np.array([s[3] for s in segs], dtype=np.float64)
    vein_mask = np.zeros(n); vein_depth = np.zeros(n)
    vein_dist = np.full(n, 9.9); vein_rad = np.full(n, 0.04)
    AB = B - A; denom = np.maximum((AB * AB).sum(1), 1e-9)
    for s0 in range(0, n, 2000):
        chunk = pts[s0:s0+2000]
        t = np.clip(((chunk[:, None, :] - A[None]) * AB[None]).sum(2) / denom[None], 0, 1)
        closest = A[None] + t[:, :, None] * AB[None]
        d = np.sqrt(((chunk[:, None, :] - closest) ** 2).sum(2))
        # narrow core: mask is 1 only near the channel centreline, so
        # veins read as branching channels in the material, not stains
        m = np.exp(-(d / (rad[None] * 0.95)) ** 2)
        idx = np.argmax(m, axis=1)
        vein_mask[s0:s0+2000] = m[np.arange(len(chunk)), idx]
        vein_depth[s0:s0+2000] = dep[idx]
        vein_dist[s0:s0+2000] = d[np.arange(len(chunk)), idx]
        vein_rad[s0:s0+2000] = rad[idx]
    amp = 0.17  # bench units -> metres (noted in README)
    # bark: ridges along growth direction, warped + patch-broken
    warp = (_fbm_np(np, pts * 1.15, p.seed) - 0.5) * 9.0
    ang = np.arctan2(pts[:, 1], pts[:, 0])
    ridge = np.cos(17 * (ang + p.twist * pts[:, 2] * 0.35) + warp
                   + 6.0 * _fbm_np(np, pts * 2.2, p.seed + 3))
    patch_raw = _fbm_np(np, pts * 0.85, p.seed + 9)
    tt = np.clip((patch_raw - 0.30) / 0.36, 0, 1)
    patch = tt * tt * (3 - 2 * tt)
    disp = p.barkAmp * amp * (ridge * 0.6) * (0.08 + 0.92 * patch)
    # gnarls + knots (vectorised over centres)
    for ci in range(len(centres)):
        d = np.sqrt(((pts - centres[ci]) ** 2).sum(1))
        if ci < 16:
            disp = disp + p.gnarlAmp * amp * 0.8 * np.exp(-(d / 0.34) ** 2) \
                * (0.7 + 0.6 * _fbm_np(np, pts * 3.0, p.seed + ci, octaves=2))
        else:
            disp = disp + p.knotAmp * amp * np.exp(-(d / 0.22) ** 2) \
                * np.cos(d * 34.0)
    # veins UNDER skin: carved channel, raised shoulders, glow core
    vm = vein_mask
    shoulder = np.exp(-((vein_dist - vein_rad * 1.15) / (vein_rad * 0.55)) ** 2)
    disp = disp + p.veinAmp * amp * (0.55 * shoulder - 1.35 * vm)
    # keep the seating plane clean
    tt = np.clip(pts[:, 2] / 0.07, 0, 1)
    disp = disp * (tt * tt * (3 - 2 * tt))
    new_pts = pts + normals * disp[:, None]
    if is_house(p):
        # Pin grown frame exactly: 2.30 m across, 2.46 m tall,
        # bottom z=0.02, top z=2.48 (centre 1.25 m, 2 cm drop
        # tangent fix) -- fits one 2.5x2.5 m wall panel with a
        # 35 mm band above the CSG hole, no caulk knot needed.
        lo = new_pts.min(axis=0); hi = new_pts.max(axis=0)
        new_pts[:, 0] = (new_pts[:, 0] - (hi[0] + lo[0]) / 2) * \
            2.30 / max(hi[0] - lo[0], 1e-6)
        new_pts[:, 2] = 0.02 + (new_pts[:, 2] - lo[2]) * \
            2.46 / max(hi[2] - lo[2], 1e-6)
    me.vertices.foreach_set("co", new_pts.reshape(-1).astype(np.float32))
    # colour: bark gradient, dark rim -> green core in the channel
    tcol = 0.5 + 0.5 * ridge
    base = np.array(BARK_LO)[None] + (np.array(BARK_HI) - np.array(BARK_LO))[None] * tcol[:, None]
    vein_col = np.array(VEIN_RIM)[None] + (np.array(VEIN_CORE) - np.array(VEIN_RIM))[None] \
        * np.minimum(1.0, vm * 1.35)[:, None]
    mixw = np.minimum(1.0, vm ** 2 * 1.7)[:, None]
    col = base * (1 - mixw) + vein_col * mixw
    depth_t = vein_depth / 4.0
    g = vm ** 2 * (0.22 + 0.35 * depth_t)
    glow = np.array(VEIN_PULSE)[None] * g[:, None]
    def rgba(rgb):
        out = np.ones((n, 4), dtype=np.float32)
        out[:, :3] = rgb
        return out.reshape(-1)
    me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
    me.color_attributes.new("vein_glow", 'FLOAT_COLOR', 'POINT')
    me.attributes.new("pulse_phase", 'FLOAT', 'POINT')
    me.attributes.new("vein_mask", 'FLOAT', 'POINT')
    # foreach_set per attribute: direct .data[i].color references alias
    # the active colour attribute in Blender 4.2 (verified headless).
    me.color_attributes["Col"].data.foreach_set("color", rgba(col))
    me.color_attributes["vein_glow"].data.foreach_set("color", rgba(glow))
    me.attributes["pulse_phase"].data.foreach_set(
        "value", depth_t.astype(np.float32))
    me.attributes["vein_mask"].data.foreach_set(
        "value", vm.astype(np.float32))
    me.update()
    skin.data.materials.clear()
    skin.data.materials.append(vein_attr_mat(
        "GrownSkinBarkVeins", srgb("#6b4a33"), "bark", p,
        estr=0.95 * p.bloodGlow, pulse_speed=p.pulseSpeed))
    # Re-tag: covers Grow on a pre-v1.6 scene whose skin is untagged.
    bf_tag_object(skin, "bark", owner=BF_OWNER, component="portal_skin")
    # v1.4: NO vessel tube geometry -- veins are in the material.
    old_v = bpy.data.objects.get("PortalVeins")
    if old_v:
        bpy.data.objects.remove(old_v, do_unlink=True)
    p.grown = True

def tag_generated_safety_net(coll=None):
    """Safety net (v1.7): tag anything in the generated collection a
    builder forgot, from its material's recipe (empties/lights/cameras
    become reference/hard). Returns names newly tagged -- normally [].
    Only the WeirdIrisPortal collection is touched, never the user's
    own objects elsewhere in the scene."""
    coll = coll or bpy.data.collections.get(COLL)
    if coll is None:
        return []
    return bf_tag_collection(coll, owner=BF_OWNER)

# ---------------------------------------------------------------- build all
def build_all(p):
    global _busy
    if _busy:
        return
    _busy = True
    try:
        coll = clear_coll()
        build_skin(p, coll)
        build_petals(p, coll)
        build_membrane(p, coll)
        build_membrane_geometry(p)
        build_rim(p, coll)
        pose_petals(p)
        pose_membrane(p)
        set_viewport_material_preview()
        p.grown = False
        # v1.2: skin grows itself -- no Grow poke after Build either.
        grow_organic(p)
        tag_generated_safety_net(coll)
        ensure_playing()   # pulse is frame-driven; show it moving
    finally:
        _busy = False

def regrow_skin(p):
    """Rebuild just the fused skin and re-grow the organic pass with
    current dials (petals/membrane/door state untouched). Organic
    displacement is destructive, so live sliders start from a fresh
    fused base every time -- never compounding."""
    global _busy
    if _busy:
        return
    if not bpy.data.objects.get("PortalSkin"):
        build_all(p)
        return
    _busy = True
    try:
        coll = get_coll()
        old = bpy.data.objects.get("PortalSkin")
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        build_skin(p, coll)
        grow_organic(p)
        tag_generated_safety_net(coll)
        set_viewport_material_preview()
    finally:
        _busy = False

_timer_cb = None
def schedule(fn):
    """Debounce slider drags: regrow 0.35 s after the last change.
    Headless (background) runs immediately so tests see live updates."""
    global _timer_cb
    if bpy.app.background:
        fn()
        return
    if _timer_cb is not None:
        try:
            bpy.app.timers.unregister(_timer_cb)
        except Exception:
            pass
    def cb():
        global _timer_cb
        _timer_cb = None
        fn()
        return None
    _timer_cb = cb
    bpy.app.timers.register(cb, first_interval=0.35)

def on_shape(self, context):
    schedule(lambda: build_all(self))

def on_organic(self, context):
    # v1.2: bark/gnarl/knot/twist/vein sliders are LIVE (auto-regrow).
    schedule(lambda: regrow_skin(self))

def on_petals(self, context):
    coll = get_coll()
    for o in list(coll.objects):
        if o.name.startswith("Petal"):
            bpy.data.objects.remove(o, do_unlink=True)
    build_petals(self, coll); pose_petals(self)
    tag_generated_safety_net(coll)
    set_viewport_material_preview()

def on_membrane(self, context):
    build_membrane_geometry(self)
    pose_membrane(self)

def on_door(self, context):
    pose_petals(self); pose_membrane(self)

def on_glow(self, context):
    # Vein materials (skin/petals/membrane): emission strength from
    # bloodGlow, PulseTime driver rate from pulseSpeed.
    strengths = {"GrownSkinBarkVeins": 0.95, "PetalBlade": 0.9,
                 "PetalBladeVibrant": 0.9, "MembraneVeiny": 1.0}
    for name, k in strengths.items():
        m = bpy.data.materials.get(name)
        if not m or not m.use_nodes:
            continue
        for nd in m.node_tree.nodes:
            if nd.type == 'BSDF_PRINCIPLED':
                # socket default = glTF export fallback (dim); the
                # BFVeinGain node carries the live Blender strength
                nd.inputs["Emission Strength"].default_value = \
                    k * self.bloodGlow * 0.18
            if nd.name == "BFVeinGain":
                nd.inputs[1].default_value = k * self.bloodGlow
        # drivers live on the node TREE in 4.2
        if m.node_tree.animation_data:
            for d in m.node_tree.animation_data.drivers:
                if "PulseTime" in d.data_path:
                    d.driver.expression = f"frame * 0.09 * {self.pulseSpeed:.3f}"
    for m in bpy.data.materials:      # global-pulse materials (tendons)
        if "pulse_base" in m:
            set_pulse_driver(m, m["pulse_base"], self.pulseSpeed,
                             0.4 + 0.5 * self.bloodGlow)
    ensure_playing()                  # speed change must be visible

def _mat_update(self, context):
    # Materials dials are LIVE: re-apply to tagged materials only,
    # no rebuild/regrow. Linked vertex-colour/pulse inputs survive.
    if _reconciling:
        return  # reconcile refreshes once, after all dials settle
    # A colour dial moved off its palette-imposed value is the
    # user's now: drop the record so folder reconcile never
    # overrides a colour they actually picked.
    for recipe, imposed in list(_palette_imposed.items()):
        _, cname, _ = bf_prop_names(recipe)
        if hasattr(self, cname) and \
                not _close3(tuple(getattr(self, cname)), imposed):
            del _palette_imposed[recipe]
    _reconcile_palette_colours(self)
    bf_refresh_materials(self, BF_OWNER)

class WeirdIrisProps(bpy.types.PropertyGroup):
    variant: bpy.props.EnumProperty(
        name="Variant",
        items=(("pedestal", "Pedestal portal (wilderness)", ""),
               ("house", "House door (flat threshold)", "")),
        default="pedestal", update=on_shape)
    R: bpy.props.FloatProperty(name="R (pedestal radius)", default=2.1, min=0.4, max=4.0, update=on_shape)
    H: bpy.props.FloatProperty(name="H (parabola height)", default=8.0, min=1.0, max=20.0, update=on_shape)
    Y_cut: bpy.props.FloatProperty(name="Y_cut (pedestal height)", default=0.95, min=0.1, max=2.5, update=on_shape)
    s_z: bpy.props.FloatProperty(name="s_z (depth squash)", default=0.55, min=0.2, max=1.2, update=on_shape)
    ring_radius: bpy.props.FloatProperty(name="Ring radius", default=0.82, min=0.35, max=1.8, update=on_shape)
    portal_width: bpy.props.FloatProperty(name="Portal width (X)", default=1.0, min=0.45, max=2.2, update=on_shape)
    petal_count: bpy.props.IntProperty(name="Petal count", default=13, min=5, max=27, update=on_petals)
    petal_width: bpy.props.FloatProperty(name="Petal width", default=0.26, min=0.08, max=0.65, update=on_petals)
    petal_length: bpy.props.FloatProperty(name="Petal length", default=1.28, min=0.5, max=2.2, update=on_petals)
    petal_vein: bpy.props.FloatProperty(name="Petal veins", default=0.85, min=0.0, max=2.0, update=on_petals)
    petal_curl: bpy.props.FloatProperty(name="Petal furl (degrees)", default=270.0, min=0.0, max=360.0, update=on_petals)
    membrane_vein: bpy.props.FloatProperty(name="Membrane veins", default=0.9, min=0.0, max=2.0, update=on_membrane)
    membrane_tendon: bpy.props.FloatProperty(name="Membrane tendons", default=0.9, min=0.0, max=2.0, update=on_membrane)
    ring_oval: bpy.props.FloatProperty(name="Ring oval (height/width)", default=1.585, min=0.8, max=2.4, update=on_shape)
    tube: bpy.props.FloatProperty(name="Ring tube", default=0.30, min=0.1, max=0.65, update=on_shape)
    fusion: bpy.props.FloatProperty(name="Fusion (fillet fatness)", default=0.65, min=0.0, max=1.0, update=on_shape)
    barkAmp: bpy.props.FloatProperty(name="Bark", default=0.22, min=0.0, max=0.4, update=on_organic)
    gnarlAmp: bpy.props.FloatProperty(name="Gnarl", default=0.28, min=0.0, max=0.45, update=on_organic)
    knotAmp: bpy.props.FloatProperty(name="Knot", default=0.15, min=0.0, max=0.35, update=on_organic)
    twist: bpy.props.FloatProperty(name="Twist", default=0.4, min=-1.5, max=1.5, update=on_organic)
    veinAmp: bpy.props.FloatProperty(name="Vein relief (channel)", default=0.07, min=0.0, max=0.2, update=on_organic)
    veinDensity: bpy.props.FloatProperty(name="Vein density", default=1.05, min=0.2, max=2.2, update=on_organic)
    bloodGlow: bpy.props.FloatProperty(name="Blood glow", default=1.2, min=0.0, max=3.0, update=on_glow)
    pulseSpeed: bpy.props.FloatProperty(name="Pulse speed", default=1.1, min=0.0, max=4.0, update=on_glow)
    door_open: bpy.props.FloatProperty(name="door_open", default=0.0, min=0.0, max=1.0, update=on_door)
    # Overlapping door timers (v1.11): petals keep furling until
    # petal_phase_end while the slit starts at membrane_phase_start.
    petal_phase_end: bpy.props.FloatProperty(name="Petals finish opening at", default=0.75, min=0.1, max=1.0, update=on_door)
    membrane_phase_start: bpy.props.FloatProperty(name="Iris slit starts opening at", default=0.35, min=0.0, max=0.9, update=on_door)
    seed: bpy.props.IntProperty(name="Seed", default=20261216, min=1, max=99999999, update=on_shape)
    grown: bpy.props.BoolProperty(name="Grown", default=False)

# Merge the shared Materials dials (gloss/colour/subsurface per
# recipe) into the props before registration reads __annotations__.
# No recipe list (v1.6): dials for every embedded recipe, so a
# folder override of any of them has sliders with no zip rebuild.
WeirdIrisProps.__annotations__.update(
    bf_material_annotations(update=_mat_update))

class WEIRDIRIS_OT_build(bpy.types.Operator):
    """Build (or rebuild) the fused portal base from the shape sliders"""
    bl_idname = "weird_iris.build"
    bl_label = "Build Weird Iris Portal"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        build_all(context.scene.weird_iris)
        self.report({'INFO'}, "Weird Iris Portal built and grown — drag the sliders")
        return {'FINISHED'}

class WEIRDIRIS_OT_house(bpy.types.Operator):
    """House door preset: web scale, flat threshold, no pedestal"""
    bl_idname = "weird_iris.house_preset"
    bl_label = "House Door Preset (flat threshold)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        p = context.scene.weird_iris
        # set fields without triggering rebuild per field: variant
        # last, its update rebuilds once with everything in place.
        p.tube = 0.15; p.ring_radius = 1.0; p.ring_oval = 1.08
        p.portal_width = 1.0; p.petal_length = 1.08
        p.petal_width = 0.30; p.petal_curl = 270.0  # 3/4 furled
        p.petal_phase_end = 0.75; p.membrane_phase_start = 0.35  # overlap
        p.gnarlAmp = 0.14; p.knotAmp = 0.07
        p.variant = "house"
        self.report({'INFO'}, "House iris door built — flat threshold")
        return {'FINISHED'}

class WEIRDIRIS_OT_grow(bpy.types.Operator):
    """Grow bark, gnarls, knots and under-skin branching veins"""
    bl_idname = "weird_iris.grow"
    bl_label = "Grow Organic Skin (bark / veins / pulse)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        if not bpy.data.objects.get("PortalSkin"):
            build_all(context.scene.weird_iris)
        grow_organic(context.scene.weird_iris)
        self.report({'INFO'}, "Organic skin grown — press Play to see the pulse")
        return {'FINISHED'}

class WEIRDIRIS_OT_play(bpy.types.Operator):
    """Play/pause the timeline so the green pulse runs trunk -> twig"""
    bl_idname = "weird_iris.play_pulse"
    bl_label = "Play / Pause Pulse"

    def execute(self, context):
        try:
            bpy.ops.screen.animation_play()
        except Exception as e:
            self.report({'WARNING'}, f"Timeline play failed: {e}")
            return {'CANCELLED'}
        return {'FINISHED'}

class WEIRDIRIS_PT_panel(bpy.types.Panel):
    bl_label = "Weird Iris Portal"
    bl_idname = "WEIRDIRIS_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Weird Iris"

    def draw(self, context):
        lay = self.layout
        lay.operator("weird_iris.build", icon='OUTLINER_OB_META')
        lay.operator("weird_iris.house_preset", icon='HOME')
        lay.operator("weird_iris.grow", icon='OUTLINER_OB_META')
        if not context.scene.weird_iris.grown:
            lay.label(text="Organic sliders regrow live — no Grow poke", icon='INFO')

class WEIRDIRIS_PT_shape(bpy.types.Panel):
    bl_label = "Pedestal + Ring (rebuilds live)"
    bl_idname = "WEIRDIRIS_PT_shape"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Weird Iris"
    bl_parent_id = "WEIRDIRIS_PT_panel"

    def draw(self, context):
        p = context.scene.weird_iris
        self.layout.prop(p, "variant")
        for k in ("R", "H", "Y_cut", "s_z", "portal_width", "ring_radius", "ring_oval",
                  "tube", "fusion", "seed"):
            self.layout.prop(p, k, slider=True)

class WEIRDIRIS_PT_organic(bpy.types.Panel):
    bl_label = "Bark, Gnarl + Veins (live)"
    bl_idname = "WEIRDIRIS_PT_organic"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Weird Iris"
    bl_parent_id = "WEIRDIRIS_PT_panel"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        p = context.scene.weird_iris
        for k in ("barkAmp", "gnarlAmp", "knotAmp", "twist",
                  "veinAmp", "veinDensity"):
            self.layout.prop(p, k, slider=True)

class WEIRDIRIS_PT_life(bpy.types.Panel):
    bl_label = "Door + Pulse (live)"
    bl_idname = "WEIRDIRIS_PT_life"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Weird Iris"
    bl_parent_id = "WEIRDIRIS_PT_panel"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        p = context.scene.weird_iris
        for k in ("door_open", "petal_phase_end",
                  "membrane_phase_start", "bloodGlow", "pulseSpeed"):
            self.layout.prop(p, k, slider=True)
        self.layout.operator("weird_iris.play_pulse", icon='PLAY')
        self.layout.label(text="Pulse runs with the timeline (auto-plays on Build)")

class WEIRDIRIS_PT_petals(bpy.types.Panel):
    bl_label = "Petals (live)"
    bl_idname = "WEIRDIRIS_PT_petals"
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category="Weird Iris"
    bl_parent_id="WEIRDIRIS_PT_panel"; bl_options={'DEFAULT_CLOSED'}
    def draw(self, context):
        p=context.scene.weird_iris
        for k in ("petal_count","petal_width","petal_length","petal_vein","petal_curl"):
            self.layout.prop(p,k,slider=True)

class WEIRDIRIS_PT_membrane(bpy.types.Panel):
    bl_label = "Membrane veins + tendons (live)"
    bl_idname = "WEIRDIRIS_PT_membrane"
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category="Weird Iris"
    bl_parent_id="WEIRDIRIS_PT_panel"; bl_options={'DEFAULT_CLOSED'}
    def draw(self, context):
        p=context.scene.weird_iris
        for k in ("membrane_vein","membrane_tendon"):
            self.layout.prop(p,k,slider=True)
        self.layout.label(text="Tip: shading = Material Preview (top-right spheres)")

class WEIRDIRIS_PT_materials(bpy.types.Panel):
    bl_label = "Materials (shared BioForge, live)"
    bl_idname = "WEIRDIRIS_PT_materials"
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category="Weird Iris"
    bl_parent_id="WEIRDIRIS_PT_panel"; bl_options={'DEFAULT_CLOSED'}
    def draw(self, context):
        # Identical accordion content in every Weird add-on.
        # Smart (v1.6): present components only, folder picker +
        # Reload Materials at the top, Show all overrides.
        bf_draw_materials(self.layout, context.scene.weird_iris,
                          owner=BF_OWNER, context=context)
        if _palette_reconcile_needed(context.scene.weird_iris):
            _schedule_palette_reconcile()

class WEIRDIRIS_Preferences(bpy.types.AddonPreferences):
    bl_idname = __name__

    auto_build: bpy.props.BoolProperty(
        name="Build portal when add-on is enabled",
        description="Off by default: enabling never touches your scene",
        default=False)

    def draw(self, context):
        self.layout.prop(self, "auto_build")
        self.layout.label(
            text="Panel: 3D Viewport, press N, 'Weird Iris' tab.")
        # Runtime recipe folder picker + resolution status (v1.6).
        bf_draw_preferences(self.layout, self)

# Merge the shared materials-folder preference into the existing
# preferences (v1.6), same pattern as the props dials above.
WEIRDIRIS_Preferences.__annotations__.update(bf_preference_annotations())

def menu_add(self, context):
    self.layout.operator("weird_iris.build", icon='OUTLINER_OB_META')

CLASSES = (WeirdIrisProps, WEIRDIRIS_OT_build, WEIRDIRIS_OT_house, WEIRDIRIS_OT_grow, WEIRDIRIS_OT_play,
           WEIRDIRIS_PT_panel, WEIRDIRIS_PT_shape,
           WEIRDIRIS_PT_organic, WEIRDIRIS_PT_life, WEIRDIRIS_PT_petals, WEIRDIRIS_PT_membrane,
           WEIRDIRIS_PT_materials, WEIRDIRIS_Preferences,
           bf_make_reload_operator(BF_OWNER, "weird_iris"))

def register():
    bf_configure(owner=BF_OWNER, module=__name__, scene_attr="weird_iris")
    for c in CLASSES:
        try:
            bpy.utils.register_class(c)
        except ValueError:
            pass  # already registered (script re-run); not an error
    if not hasattr(bpy.types.Scene, "weird_iris"):
        bpy.types.Scene.weird_iris = bpy.props.PointerProperty(
            type=WeirdIrisProps)
    try:
        bpy.types.VIEW3D_MT_mesh_add.append(menu_add)
    except Exception:
        pass
    # Optional auto-build, only when installed as an add-on and the
    # preference is on. Enabling must never surprise-delete a scene.
    try:
        prefs = bpy.context.preferences.addons[__name__].preferences
        if prefs.auto_build:
            build_all(P())
    except Exception:
        pass

def unregister():
    try:
        bpy.types.VIEW3D_MT_mesh_add.remove(menu_add)
    except Exception:
        pass
    if hasattr(bpy.types.Scene, "weird_iris"):
        del bpy.types.Scene.weird_iris
    for c in reversed(CLASSES):
        try:
            bpy.utils.unregister_class(c)
        except (ValueError, RuntimeError):
            pass

def main():
    register()
    for name in ("Cube", "Light", "Camera"):  # factory-default clutter
        o = bpy.data.objects.get(name)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    build_all(P())
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.region_3d.view_location = (0, 0, 1.6)
                    space.region_3d.view_distance = 8.0
    print("Weird Iris Portal built. Press N in the 3D Viewport -> 'Weird Iris' tab.")

if __name__ == "__main__":
    main()
