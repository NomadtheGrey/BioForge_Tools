# BioForge Weird Gauntlet -- Blender add-on / script
# Sibling to Weird Iris Portal. Sliders in N-panel "Weird Gauntlet".
# Base hand: "Realistic Hand" by J-Toastie, CC-BY 3.0, via Poly Pizza
# https://poly.pizza/m/2lEkhDqfQf  (attribution required; mesh embedded
# compressed below so the add-on is one installable file).
# Veins live IN the material: branching network wrist-trunk -> fingers,
# denser distally, baked to vertex attributes (Col / vein_glow /
# vein_mask / pulse_phase by branch depth), carved channel in skin,
# pulse travels trunk->twig. No vein tubes.
# v1.3: shared BioForge materials (embedded below between markers;
# canonical bioforge_materials.py) -- Materials accordion with
# Gloss/Colour/Subsurface per recipe: skin (hand), vein (shell sheen
# + glow colour), leaf (scales), bone (ribs), bark (cuff + shell base).
# v1.5: object tagging retrofit (materials library v2.1.0). Every
# generated piece is tagged at build with bf_component (what the part
# IS: hand / shell / cuff / scale / rib / mount / knob -- not just
# its recipe), bf_feel (sinewy / glossy / barky / soft / hard) and
# bf_recipe (skin / vein / bark / leaf / bone; bf_material kept as
# the legacy alias), plus bf_owner. A bf_tag_collection safety net
# runs at the end of build() over the flagged generated pieces only
# (this add-on has no dedicated collection, and the user's own scene
# objects must never be tagged). Undefined components (no defined
# feel in the library, heuristic feel assigned, reported by
# bf_undefined_components()): hand -> sinewy, cuff -> barky,
# mount -> hard. shell (glossy, via the library's feel aliases) and
# scale/rib/knob feels are defined in the library.
# v1.5.2: export-safe materials (materials v2.2.2) -- shell/cuff Col
# baked final colour via VertexColor direct, constant dim emission;
# Godot no longer gets a grey shell / green wash. Export ticks:
# Custom Properties + Vertex Colors.
# v1.6: wrist is piecewise and hand-derived (Adam 2026-12-20): the
# shell is a copy of the original hand, and cuff / scales / ribs all
# read the same measured wrist profile from that hand instead of a
# fixed cone. Wrist width / thickness, cuff padding and cuff flare
# are plain-word sliders; cuff is a hollow loft, open at the forearm.
# v1.6.2: hand seam sewn (Adam 2026-12-20): source hand duplicates
# welded in hand_mesh_data, so shell inflate no longer cracks the
# pinky edge open. The v1.6.1 fade softened the colour line; this
# closes the actual geometry gap underneath it.
# v1.6.1: Palm fade softness slider (Adam 2026-12-20 pinky seam):
# the Palm bare vein fade is a wide smoothstep instead of a hard
# side-on cutoff, so carve/rim colour no longer bake a seam line
# down the pinky side. Amber/rust is the keeper colour poke; player
# colour presets live in the Godot Options screen.
# v1.4: runtime materials v2 -- recipe .json folder picked in the addon
# preferences (or ~/BioForge Materials) overrides the embedded recipes
# with no zip rebuild; Reload Materials button; smart Materials
# accordion (only components present in the scene, Show all overrides);
# dials pre-registered for every embedded recipe.
bl_info = {
    "name": "BioForge Weird Gauntlet",
    "author": "Marlowe for Adam Bailey (hand: J-Toastie, CC-BY 3.0)",
    "version": (1, 6, 2),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > Weird Gauntlet",
    "description": "Parametric living gauntlet: hand toggle, finger cutoff, "
                   "branching veins in material, leaf scales, bone ribs, "
                   "runtime BioForge material recipes (folder JSON + "
                   "embedded fallback)",
    "category": "Add Mesh",
}
import bpy, bmesh, math, random, json, zlib, base64
from mathutils import Vector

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

BF_MATERIALS_VERSION = "2.3.0"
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
    # bf_emission_dim: constant emission colour stays dim. NO links
    # or drivers into Emission Color/Strength anywhere: Blender
    # 5.3's exporter folds a linked strength graph to emissiveFactor
    # [1,1,1] (Adam GUI white portal, 2026-12-18) where 4.2 folded
    # dim. Pulse attributes still export for Godot feel_office,
    # which owns the real glow.
    if mat.get("bf_vbase_dial"):
        # Col is normalized variation; the colour dial IS the
        # exported baseColorFactor, final colour follows live.
        bf_set_vbase(mat, color)
        mat["bf_bake_base"] = [float(c) for c in color[:3]]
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


def bf_wire_vertex_base(nt, bsdf, base):
    """Wire 'Col' vertex colours into Base Color as Col x base.

    Col carries NORMALIZED variation (final colour / base, HDR
    values >1 allowed for vein cores), base is the constant colour.
    The ShaderNodeMix MULTIPLY graph is the one shape glTF exporters
    fold into baseColorFactor=base + COLOR_0=Col (verified Blender
    4.2 exporter; Adam's 5.3 exporter folds the same standard graph).
    That matters twice over (2026-12-18, Adam GUI): Godot 4.7's
    importer does NOT set vertex_color_use_as_albedo (4.8 does), so
    a white baseColorFactor x ignored COLOR_0 renders white in a
    plain scene; with base exported, 4.7 shows the base colour and
    4.8/Blender show base x Col = final. Returns the Mix node
    (named BF_VBASE; its B input is the exported base colour)."""
    for n in list(nt.nodes):
        if n.name in ("BF_VC", "BF_VBASE"):
            nt.nodes.remove(n)
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.name = "BF_VC"; vc.layer_name = "Col"; vc.location = (-640, 0)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.name = "BF_VBASE"; mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'; mix.location = (-420, 0)
    mix.inputs[0].default_value = 1.0
    mix.inputs["B"].default_value = (*base[:3], 1.0)
    nt.links.new(vc.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Base Color"].default_value = (*base[:3], 1.0)
    return mix


def bf_normalize_col(final, base):
    """Final colour -> normalized Col variation (final / base).
    No clamp: vein cores legitimately exceed 1 in the channel the
    base is dark in; float COLOR_0 carries it, and a clamping
    exporter only mutes the vein, never whites the piece."""
    return tuple(final[k] / base[k] if base[k] > 1e-6 else final[k]
                 for k in range(3))


def bf_set_vbase(mat, base):
    """Update the exported base colour (BF_VBASE B input) if present."""
    if not mat.use_nodes:
        return False
    mix = next((n for n in mat.node_tree.nodes if n.name == "BF_VBASE"),
               None)
    if mix is None:
        return False
    mix.inputs["B"].default_value = (*base[:3], 1.0)
    return True



def bf_make_material(name, recipe, props=None, owner="", vertex_color=False,
                     color_override=None):
    """Get-or-create a material from a recipe. Auto-scans the materials
    folder first, so builds pick up JSON edits. vertex_color=True
    wires Base Color = 'Col' x dial colour (bf_wire_vertex_base):
    Col carries NORMALIZED variation (final / dial colour, HDR ok),
    the dial colour exports as baseColorFactor so plain Godot 4.7
    -- whose importer ignores COLOR_0 albedo -- still shows the
    colour, while Blender/4.8 multiply through to final. Live
    colour-dial moves just re-aim the base; Col never rescales."""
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
    if vertex_color:
        rec, gloss, color, sss = _bf_values(recipe, props)
        # Col = normalized variation (final / dial colour), wired
        # Col x dial colour so baseColorFactor exports the dial
        # colour -- plain Godot 4.7 (no vertex-colour albedo) shows
        # the colour, 4.8/Blender show final. See bf_wire_vertex_base.
        bf_wire_vertex_base(nt, bsdf, color)
        mat["bf_vertex_color"] = True
        mat["bf_vbase_dial"] = True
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
            # Normalized Col needs no rescale on colour-dial moves:
            # _bf_apply re-aims BF_VBASE (the exported base colour)
            # and final = base x Col follows live.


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

HAND_B85 = (
"c-owO36d<SuH}ZJzA+DLdDi>iMso%ck=5yu{k~acT^A6zI}Xy(fcVdU{*(Tv%(-9x@ZW`hb6xHKyik!d3(9I;6;<W4RhE}LS>CfM"
"YRha`YG#kQ^{ro|sbAzVRMGT{+-g%-v#_H07r8gKtUd9UIW_-a_?eb^D!IqKGYdx2TeRZ0n4|kCyDO%<YHB%WQ&&azPCGT-yYl_g"
"F1klrjrS-!sjHNyE2=8W9{R<OA*_1*+V!~AH?M7Ih*FBN^$Yeg{bKqzCy(KpS$!uD)z(wxq3@T5-s3b_`bBZY-1<eX!%wBhtgY&)"
"&duCa<uBTKQ~h$3ub<;_iY$$7t!|&2pK0q3bqzjKTJf2R9<rXHQ$_0jeh<^Lw#@;lSzjgRsb91-<7;^A^Y`i5vRalsJ?7>6IHgjT"
"CxS<K#zfF-<(XpYRL?0-gsf*c@2y*OEr3)sOVeI4Q2uze`QFuU(W^$TWl!7fkGHcbvj1J(Q))IAsH0Se-uiqRzC^2YM2EU{-KywX"
"2maPAb$x(QbmQ~G7;g<*DqdkpFL&m+UOFa!*I=}nhCWd8B5vdBmus`>1FhmUur*3;X?|6Gpfvo-t+>4RAK$0;$$~n?CDJncXk~cj"
"XAgS}w>VaGc*bn`gX-P<71FrnPt2ptsPHqD;R+ANR{7W%J>E;>S&CO<BfHV0$nHx|)$dRG{Nzxl!t<|aSsiBKyChHL>ak8*v8n5+"
"&NrE_Lngg{n*KzmU2)H55uOEyUse2|slT*G55Cn<UXxd;S>yRM8|B4p`7BD^V0pG~R_FMlhfR~No?=m4Gy=^FuZ|US&*ML)Ig=`S"
"j6^Hz#{>1UH2IQ$afasmbnR8Ms0@FGIg2YaUu)J9OR-d{mS&r0zVc-(in1otS#VurVz!$+$%el|wJ=D&!I^#j8g+l0W#llLMdv4;"
"$#c18Yn7DcAuFp#jktBu6iwyb*|xOxtf^%D>P&pRdmdDB6?I#^c>OY-n(e#;s`W~T%lH*7?^;adVa(7^1!zC*Se|Ge639o4ZAjXw"
"Rn#C@Q9hU1C7-kB#c6w_jMsZ(@2h&+lwc5t`*9t3_9S<o61&}Iilqe;9hmlqCtCK#yqucX$;+;l;EA!6SIpP!xzx?u%uJ0rdh<A2"
"UM8=%w)8dY(t=BYkRIpvxucjyx8N9FiqA`BiOn23M2#7B)$5*rIjY5|rW*LQwa5(SvdlUhonJxUW(A(oEA;bi#X3gJ6bYt4I{C87"
"tjTcDVfSdPzovce-7-S&kly9P5Yr>ems5>agQs@NcbOP^#$yGa-j)vA%OuacfJXKr@G|kVKX|Wbo*C2`%pLXz)^Om17m?>voqF0f"
"`gnZ^w9@rjXACvs!)&^17WC9H<aZwD-J91#W_jR~#M_SUX}rBm&V+su7it<8^Pf5^r+w?jz3%=XD0W-*+PPW*I1_@Ocz8mcndaH;"
"k+WFJF_U^=@9H~bFQD`O`a0dBeR|e>`GvmcnML{*%P%*Q(CnER%MVfAmGGcBQZ>7;S+lMI{qZGYVrZz(lI1iuaD8CjnlITk%M90?"
"xa8$YImF#!?v=beixUU(LV;7ERSghJRM>vZ;;a!*DeWKSDWJodl76aXWD*QK@2Dwa-L-l$hq_QYXF-*!g2{Y&E~awdKR(0(pjy3s"
"ZH}Kcn*w!&$jH3aDnSMOCgN~E+uvbz^k35OoH0n~O_R(E`}T7_r!kB*D&yAC{eabzFB=pc&?H`*w(sC&GPC7jm7;rf$!W=cIHftk"
"n&0nno;7r^`T78&d<iN@nPYwtkg@NPqAXt{%Dd)L9aV#BZJ<h0k-2lFdRAKZJJ?12%=pO0T)ido^j(9ynMd`kIoU=?`XyO*fK$_)"
"{A+q=t3jtGc<zd6JfnutC^d7?VrBd+CIQv?uJBSRlC=AFC58?bN`P?hplQ8^%gfJ)I<vf*4aECR_8f{+VALZh#Dg^%4q~y~IvANl"
"ZJyp%j9{VM%gHRO&d?ReG0qaLp#$2E(!oVbvyCH<U_jGCKnv&$O>kog%)&WSaxm{|A<bn}t}gn!X!xDIp}m$*(?I9YbRI>Ckp7vd"
"80W*#%lFkk7aw{TE5M%c2gqYq6#yy1m}M@qHwS0vsg4}=Lg-xmM=sbllZ{oHB&whGnh!d}IR;TuAt!VBw#i7dHN{-5E_d}01zqh&"
"NRi3e&@_6dzI)}{W?+*^@y8m&+_jn;`T3uDOFUsUWGqI)V`!ZnIc4R@iuV|@q0}CHY-wUmtG6Z8hLz2Yw#-rIo0ElZYbM>AXVZ*4"
"0B3%e!jFvb@z#&xc?vTgx#kIAD0Iq=W5bq`jk&itLer{hJEW1O@1`<#KwJLGAoFs2L82pryjaIF<6LULt=A;IX>Zgh4mSxEY3RXw"
"qqxd%3EZaD!y=L0{EJ+-kwgfx%ez9KWO;C|v!Yd=1q$N^*JRfAdh3}gFwYc<C~5wSndUC-DWJ{48$}h#Dr*3eRjt`9|04Ku?&kVw"
"{)^A*rp;*K!s;dFSPWD~`A{UOdun!vJ=YL3xbMEkP88Pwl9yc!O`|I2eDJctMH2t0SY0T$`Sq|16%)f8`0nlj?Wu2jT8FW*Q(rvH"
"%6L5tO<C<jrJghNzpTeBp$2-P<-y0RVQCB~I;aJoK~O)-+;rqAz0>8}SZ8{w9HwMsZuW9`0zXHyVjJtV)L=(O&(YBn*Lhr)7N6B-"
"!qjaGo;6Hm)~7Da$`Vj@5&xyokslZM$iv2Cij4E=gEjZJRgV)*9WB4>USSybM=%OW6kH|jz=wZGAJ~m}G=<%`2nHTiUsI@jM_x<s"
"SvOZ@87&Z5wyH+msU+X_iLqp}<WBi=#7B+h7Q33bS8YvpiS$Mb-5KTiC+eCqz8n!r_Fnb~Mlo&nlo6(wL)rU6b^*W=8t{2IIe3y#"
"W&7Yb;ivf*`|!e8rHe~k-euK($`Esv?6P$4Gks(+3@d5L)iXQG*!Ib0ZOJ5X3@+P<lFot?_nnsy@ul)GAG*fYEOjH6@)1zh?}pHp"
";a;6B+(()|HB83g(-NSuwrP2QHIEUf!}r}iEKcI#ss>65t9`M{g?GP}ZL*uT>>Egd49SGg8n!vuuAx@Q-s&{lswu3dnzK_9>gcjo"
"u3@&KgU?1fTQo;y|2gdJe)h36^5!k;&1|&LNBBCdR;^40qD|Y5M|Qce|6ykPhi7307pvCKRzQPpW@b->x#eo+Nz>&vV{BWw4~O{a"
"TN?JI)Fq2my_iHgXU(>{4WqhQ$Nuqy5l?EIw2X!f0uA;mY_jqOeuFT<;OdePONNFIy`P)gWk$mqT%+zi+r7uNRhnH&tw>|8S^C5D"
"DCDW}s-EeV06E}D5(gS9I8(EAP75I5=p#Zpm_aIM&p#Pf4OLW#I|bhHk~;XP$eQ#ApbA%DTS=PSFmGsSdz=X-&deLPVtqoVR;>&+"
"vt9BhdSP8YbC?l@*;f2u+6yTkz{pW-c)tXX#@d&KTHsbWSn`|au4@_Qnw;@=wreE&P}XJZdiHHaw+5r+qSV;sc?VTrWeWM154FF^"
"DkJr}kN7xL0}H;9?5=i*X^z-}c(`q_RhknHmNWPCOg~J3Q`vUS6fpaI5VFHOJg37QFgceG$I3svo=4rp;~d2${K=uslAE_24wCR+"
"h3jlcjePg72Q0Hm9W}1>l55ot-4Z?_vMd_BuT=sTb569<EvmxO2(W~Avp4)gqcSX_tP>fWPFYkgx-)w_Y_GpObmE`W<(KbS*R<bs"
"`=RZPKI_fp;g+ajLi5`mc4W7N4Z+po<qVTKrJcaV<GgK>r}5*{0XMBu9-b}v7^dAZZC>4S$!uFU)-W8D)#cjUwprz}dDZrTBW0VJ"
"mW6~-;%vn_s}}t>i+*CF!*KJUM;T*^$4E@2bPJ6XioH!$RSvDg=G=Yo2Nm|O(6l+QrKT?NKG*lVmaT#_W0uS%)^BXAJ}jK&Ylnmv"
"em_%@Z@Y8&AT`QmQthqj`X;*>pV}`={$%4q&*XbR05*cjT6{pXWQ^HBl2+ZsPD%^*_J~fwF{OtK=%n~X-daVy^E>9!>UV9}F0$U`"
"o48=M49(fYDdgKL?GN}Ho~LHcI=i2#7h6`E*8Pl!?bSNVrhb=Zs#gqThdfCR%quurAPBoTuLLpxZE~oGfwndY21(0LZeMMf61xv)"
"Ss79hr=)@A=|8rFkr9%a)E*9lOhZ`_BuT;^0(Dt4Oa0h`3Qq$er&NLDWq-bNr9y1kRPE`>QuAw>KLaTan4m%&>ip=}htSA(jco#x"
"l);g2!_aV;e;+wp?Dn)Bz-&F)J)%;p;pZi7rrPt9+jluG<0}>e*P)eOZCcE>)6PWAuh{050zFDp<zcr{cjv2aNnlGV2diwYpwt}d"
"7M|a|vL{0LEo^){3~@&YiJ3IUGUJnk$?^wRU%{JtpnbErT+D=a1U9&Q1qk|KmmXP~>Jh@`pdN?T%|W;9+2$R?HiRSFmzK8gJ7m*6"
"OwOv19Y@0<L`QxNg9CF>L7-|d5hmO)XEn{}9SXaB<3+qUY&8$J%~%^Y6twx%1J!3#XldA(8DT<s(<)ZQgE+~v&1hT%$sVh7qhh_e"
"Xd1daWX9Ai49A15Lq?}%U5~^_W>^%RN0kiQTJbNIq(JZUR&-lAIilAF`2@X}#^xw^`edOU7Ynkkkw`i8bqB}v609=VSa=iUuj*w5"
"-y431rihFHoZWFZp%dkB0i9<tly163SO~kL?dUroD-CYE{iQ2$*ZC@bi{Ut@l7@`@5e?Aow8^qZ<m-RxEl0>I!9?0W9}25mj{JB%"
"o3WD|{4((U<DfTwLTi*Q22f_sEVN$2tWm4X6pPX<#qbrYZgN4@_&j+@b=#6lqefhW7+U25IqNS#dF8_}&XZb>qr}Lf_cA2!VJWBR"
"YW7SX2J6*P3E__%j@Sm9C>GoI?9ee;i9Q1|o0xGJx+3I7{@VlS0wZw|O$|(##ad;ngKyefe4&`Ur!|=pb{Od%3>^>VlHb98-CWLX"
"Xo`np=1B*TJ*QdThp$<Di@&#CJmCVO`&+`s%x=ypJCVLw_>Jb2KP?BGHfpXzksC(A!y;>^s)=kjRN%QibvN4tEp0N^VT%Y1d)uoj"
"Z2w(7#FLq3k9gz=iLyqpBCJBP6@knyx6UmMG)JJ<n%P!e`ANFpV2xoLi8SbCDRlIT;n-rqIXmLE9gH;q)GQ%LlcSVl66~m`_LJ>!"
"NmxKR@V7<)-wf5l3|rs?t_}-28|zY$+*;oS=96F?OXmODlcqrOSl7@NA{dTtiOhgJi?sT~s5oo_D{?+v$<;mO^CD-gIRbaWouefv"
"=jLPo`Gz``X8nDaaEMr?tVuo1@SjA4JWFr5XGB;~;MZ(tYjy~xl$XN^tz9$=c14&V?lL6iib&b^eqF(9iJ>B^#p-X{lQ4@cm`C3U"
"cx<mhv&`?U{UI8w1I7ATdklxU&NGAEqmd90?l1y9+NI81x0WP#+YF=iqd4sXiLwmjYs~K6K2YtR3$YyD*0RM_M|k0EnkX&n#-Uvd"
"8}HzkCqK#2Q$#cLYB_$zwG;@6mKpMlk-GdK5eXJ=R-~?lOCekkV!CHS%0id!plWT%ew1zy)=>{RwWNIo%o#8HFfXg)q<Fm}jpKe&"
"(3>3<&90?X_;$@sezP)Iv?&lA{vT%Y+-YMw94x}J!#T-Gc9h|WU!SoX0`GD#h8_5^hWHV>L|HE1#qC3D!HolTn}&OYzmmnW=$?<}"
"@WRbG-Im}|3C~3AVpv{owiOH`fhZ3jtb>A67yQkaCrl%Urd1w(INANrCzk@d%d-G=sA+3i0fwO&RNC7Q2WN4q5e!HvS4(K)5o6(4"
"liEKe2N#81!h~|!qE!m99dRjq#5-vz3?sc^6?YGQptDleM<7GSWa=Sa?B59PtsB~KahRUUV>eL>7dL@e25_3*cG7+rL03-mLnM|`"
"L%`WwF~ewWncgga0sw_x{3PI}9WK?jfbOA~cBRq?M=P)W8{WlJnsBBBE5yc!g7+EiJq#8PlhqXI7Xvz&Z`v#zE{m)Fv)G#JfjeO_"
"mHRzHwwkwF^*RmNV%6K;R*LR>bugRbivjcvZ=cCQqs#WQD>uB&MvB(D_VNb}tcsx@4O0_3_$uR0C^W<n=QTYo8{*7ILjusNCT&;D"
"FGSpM=+WUm<fJzw`mk;;i=<gG!!p!{BD`w2CR%WG@meCyg9n4rm!?QA#|&LhhLG!7&f@erIJyn5jsxjoBCClWU4y3-1~TrHp@FIX"
"P}P!{Y+GB8bG@{*7cI%J*yC5EEKGX`BDhSkU%kYxlGqr>S=^Uf*Wh;w+BkEyd#i#uFXhT%c9IQd8|OQy7yBFosn^E$?(*;C2%;^v"
"94acHW{VO<x#&Y7GS3WF+}tQC0$Jyhu~pWE8+E^=3!ODEWz1@3UzCcmXEBBIbjz}QLrq4tW>98e3&&4(aieg#w7EWF)iXwMyx!i3"
"w7q5z43~kwNEsU6nb&OgtVzDr@Encl$UjYhT0(>Q9g=40l?qw%NS7OHYuhYs(zWF9&XybVBAcaU(28h%1^p-*J}a{6b6@B%!+z48"
"9vOKn_5=xU#Dm%p7>^l|YTj;}iers-@H&4Ff|Ob>>?yHJk39zmoZAoI{jy>AostE%t{@O0Jb-pDi(Mf6Fd&#?nzgCx_EcI#oN}cU"
"dAq+El?>;b5OoO@Ty_M=$yabuaFsKn%c*xbPk_s&$=n_MSN8e?X!9BIuiT{b;_MNQjV6~}j*4Ytslq;TM7|6UMxdLJIHT9kNP%})"
";InVx(J=M^@~xRy8tn57zsc~HQtpntIOki%bm)D}X4#<?Oz)RGEMR&EfGZ@`$}swm5AkSUd$!2M4k-`#_*<-b?+-kCG9-8aM~SDE"
"JvD_*u6J*VN>iacG33u$&$O4m*oe_WeKIRaoUy<;f4xSIJ&r=OBhT*^$6=_Fs}@CB@%e1rI%BuBU!wk@qD^m@&BDWHLd~d%olI}b"
"4d2desTmjq@`%mLa@mgFzqUVMO(CIjdCj*~w#YO}h@Wo&z8HVr+eX~*&b1zzxfDt->0yti{9`L3$`0C>qe|<ogr&9=#a$_SeZ{jQ"
")qt#^`Ya=&y=X|G;v{7tHUkhW^=+%%4LT<97)`rk`;Db%eC@FA*&R8P*H&@;+=})HFn;gE45%${%CR;D_XpvKc6h};lcv?vq#@;P"
"3+R(dmT7jVRbON}=;KNI5_COcQ;{NeRUh3!@?t6OKH~N{-0}(=xip7P3NeQpt8Y%rFpQUITnG@WEnRmjn)Vsg?7c<Ls^x>S_@EVz"
"D%D6oI{Hequ5$Tkmq5Jplg4Qquesrh*jhW;w;~Zk!+*ec(>5)0mYpI-O=jigt#~uyCA4Z*uCI@P<efBZ28nrDQ7Z<6*XD1Pb?LR8"
"$ioaC;A@7wH1;s|>RvB)&)y&8*m)Z}2sB^6D8CNLJLL|Y4jdZcy%9y2;ttLs5->?h;v@P(Pu^Xw$n%4k>mNw>@$G&`glD+DbGDlC"
"Mu6gU^u?4%x%gWy?`p1!oGio6_vHYE(qqD`u)V)sob;FavpE{Aj;+YK+-$^m0*|3ZS;P0ds}m@c&p9+(_&u|bXsn6ph)%88T4Q_+"
"rfN9LQcMd?pDLv%)#c(8+uFs$Z5-$hA`WdoQli8j@I>`goDJXInHIWMdG;7QssW7emd#Hu6*~vSyNBL2Hbs}Jz~o{BdYJy~Dv&#-"
"#%}D0w?Fbi&)BZM>UWZ*rPjOY%=@5hUnn6wvkeB0&!{!_ZshH_rcoUE5NNr3FT=JQIsB$IhreC{?end<d&|nsGFXR%el$ur+-GR}"
"!dtjL!su0uySHRlKvwyBMw;Hn9GFL%SWnqt==R^e16`)|x$7U0_0jS@v)6_U&DRky=l0r5j?jsoBKJo?go~Zlk5I3GxQ`vJX79?7"
"tFH&5n-T0)ibP#lpSlCBxyy~4sp3QU0|}3xIqGu9FJy;rhg)Rs75G+?<^ua2p@;(TD{e5&j&0M4-9C>Ha2AP8zw?cU>NdtF#rBqX"
"&@sAWdL8+A^)W$nX@b}l;2Bx1d~SKR;{|FLGmtmnt(cq#5tfQ=&yj~jK{;cp|8{qW@wrDttr}xJ*>-H_9NH*-b2dGgeClZOCu?ud"
"j!pHy1GuVvw_Wj8N6ZJ@Q|yUYaS0avgzJ7cpVunSw!#5QOXC}6EQ8?Y@Ku2|dqu0$nM^UJY-i?gz-~CgyesU=c<}+6%w?gceKE23"
"a1U7#vZ2PcUnK_(Ek}t&)X%i7z^>d8F+WoIYyvDh{NQpsg~hN31{ll!CZ}a8El`HQMf4LAZb#xA%cxr(ft}ue9TL}pZbt{#=Jt^E"
"56IxLeKM{JQ0w^7Bf5Wx=oWVOcGIg!a{G0=qi!9IE~E1MwGj00d??QXo$?}<+ei1brf9VbG>1dJg{qg_`i_~6^vM=wLq%^5o=Q@2"
"b5Ja)?B#9F;`qr4C?zo>yoz=yCvEqu5%8Cnxs)EeL=Gp1)N^$lk$ppI1w1)jkHo&dg%vz=z28zY-n#`Q`p4a|<f!Yu)l-Q6=GaC%"
"LF(OW*}Ypq4rVOG2<mtA?-r)1VUD<YL^AnXm}es4TQB(|@ZhTp`^n<w%q6`_3u(cC>xj+k-dVZxU!cR=VVge2;l1N4Sm?G;(@;XK"
"D(oQ6tz+|6i|;UugGTji3}5gOM)uiAD+-syle68M<-`CF60CoKl;I>`-FxKowHA%$bVb^oP{K?8Y<^5KNHrN8%AFg-&f8{H{%%b1"
"(^e%BD0SRO0^`V}Xv%em+jdFW0LpxWzlYcBVd$4b6hQo|VX`@MVN*VY67kus$Cgr=YEpy>j!3*UHC@Zaiw{QExokqUh*?p=@F~u7"
"MGCgq^>=_!{>aaf??#~I3amo1x<K^X?%guY4x+2ad#vuXTT3?4u-iRaSBI0f6kGbzwV*lNx^ykB7BhKvr!Xwyk=HJ{vUl)n$A7+g"
"K&JgaWen}&dLzIGP&!kxOpw_pn9!qj^$Dy#+Dac`@3T#GIY!#1lN<B@Xe{kcjDj2ow!y?=tr0;d7xy(#$HsJfh{t6s<L-EoLGrKn"
"_Ii=8ulB#Nev-kX)U6B|p%g89c+#{xCBF5rMLEfpTJI0K%{Vp-%(oiwJKB#u01Dk5!3m}{Xl<#@cYkr;(h3yjcDU_zrYIh6Oeb3l"
"P`?G<wG+WvC@54U5Zl;4p8r={tqcWn`^u*<TKg9G^SeJ;`}4f*CBO6D5%=_74OF7}pbxt@Z@s(W0#D_?xT~L^<>98e(AZ$XdDHLw"
"s_AHp79)aWgpZIqB_a!_>dk=#jSc1AevvMANz#|{h$Lut7*V{d)8388dn$)5JFk&pE#i+A4>z`VWje6tLA!F2tTwkK-;8J@InBLi"
"_3jVhDm@ZCD=SUpNu&B>&0$=#yMn$H&AB3sDcG@0JUP@h#jRGc#q!RPC)1ohrHwE6Sj)S~Wzwy&mB9*_HcLjDl|idfX_oEQtitfC"
"jqG=$+>&A1FVjLH5VKM2MZO!Kf7O+iOkhV&Nm%TN7?3|#Hp|dU_w;UIhvBwv#Y)hnNiom1t$L$>NltK~XlG#f>O7A5z0vxMJz3k+"
"lC$|7sItGr9Ax>b8Dj1viJ{F&EiKMyrX-cLB|A*jxd5X5_Bzl`69n-`dnYSU3M9Ao;;5Q0Wrb1I=_^_-pP6WWwFzgYfBD#1eCD?;"
"_KtI?3J$s3taoh@i={oNPD}NxEtm1zkw{>D+7)(*4TVy(*NW|#w(;tN)oY?ok>JRRr9+(OnjgEC&rn1Tj~!VQSRAUHQ&?5!H7POf"
"cIj40uI7gvPSdG4>DtPBE-97Jcq;&4;_~8ZWz>k)Y;9}vy>_NWrj)vrph{~aN=w&A3pY<><=*z*8Uv)*B0sGP$Vlu^muzX0t((4M"
"Pqh_K;gL0PaWZN}K3H$HyNaTHBO2TH26-D7WX^YhioEOAAUy>6?u}gDDI=y?+Ex4_CZNgA7LuzuEn>^D)hLX|4ubF9@Fp<!ql)sV"
"u=Odcg!bK?Ru`ic6?;eMRq!4axuVw_Lz{cAopY?vA!VPuyDX<vye>oES?K)_OZ1bjc<#_YRO(z~KjrZ5w62XCp$3~}Xd6(uSkhb4"
">Qsn~3>06C(ETQ^*iKFoc;8_s+p0qk<z&YX>g(okBsO&9d}<!-@|ObCW0#vuUNun7&N0bsYiZy0pEYB{mv)4VYcMZXbF>qu)X-_y"
"auCy$%Q*M)ZB!pM+9wsbc>^M|2Ph6N5UXuaLjkZO-mNuft<=t+eLXDU-jv~M-tyR+BL33DyVJc#@T?)N+yH-}$RzEBDEn%zj+?Vk"
"Ix1oR>I+y-u$7a|(J?c6iOdgjPTYwh8K^wqJ9M;ZK|Uo;?zZeNI>v*mVTV-h;WQsnAsKJ4+#imE2i@Z-*knZ5l^{^QVOidPCcALC"
"adSgK59hJ9|LU4i_!vqzo#*(&?J*;$)<F>gv!67o>Cgqkxp|ev(xn<TJ>}bWBU}B*^Nrn}Lu;NwdWXTR6U|*8S)W=Dir_t<G6uOy"
"v`+aI(j9y!S(t)fE$kOvo3`yU+IP>$BG;?R8=dPrdz3`Ba&N~&mOvoR=+?gn`aH!KKgA1GrTui&;}KTje;uRPjH^J3@m)EU<<;97"
"VW^Gm_ga@uoN$LeD`>J7r?=cU7E(A&Zj5(s;V0EsuBfVCl^ZLVWCtO;Vlo)}t+jpC$uP_1oJqFNu5Fd&njxQ}rsVc+-iaNVlvDFV"
"=Kk~HA9_zxqU<%uk>f=xc{;UwL}fpOUTL%CP!^Fh*hXaAYHkzkjC6m$hgk9Uean0qj(-_3hBnDM2T7KTOg^VGtM8KyeH*#mt@WM>"
"%*MkU##x!F)2%L<g<71apm{TGC@JCflPYLz9w7`l;>2Z#y2(2=^|mwf*mJn_SVM~1ip}(zP|U)7y&GgWRSp5o&Ina<{&H)%+tcar"
"cD;=5ym#oEq4sLUwwroIO1d=3J|a<qrMNdzL~5Gf^iUSdd+3*qoCi}{^0G=W??%TR>4+GbXeDXOz-;e!wvPLxRce-t$0x0sFDk2("
"=nW@iT2_c{W7|H6V1;hu9NfFT?f(o}>XC9@dQ&uybaGnPCH#8Z!B9%>lym+g4k&wXiMm;y-$zMwAdmt8vlqy6w#{5@uzT+xiZchu"
"&u^YMLzp(5T+_uee`)_!?R9?lNzTXwEuJTH;<HW}snnH7@Qi!@rnUE}yjk8LRA*$qlO&f9s>+s|wU+6^lV_*pugm3OaXl>OGxH^d"
")kz$oQIZW{>vL^+*FMt|(lxjv|F^i8Vw#+^#kz=6ww`yqdZ}WNhl7_w_9W$Oc81nk``b~OW1Ib3>6c;}*;*xY!<z!YZ2YYBFv0R8"
"zjH*CMLMy_H&LozVZIYl6rb+2oM<Mt9og*CW%JtC+U&!*>JUqq>qcP9d+N=TA3n7wzumCnJ-n`N7Kdj|_QBB?f#gHstLMvvm!-O="
"Vq5A3-qtgnhWZaZcDBgFG=x)cxjtQA(|ET1<%NBA|2^pYPkz4YOkOFX3jcC+JiEIdTv5-lSw0A=7U|a`^y}?YnW}ct<cqtuch<Kg"
"XGDq-Tzia<)WPq_v+a!NRhcWCKjOI}E61sh>iL=LX<O+lO}d$n{mJhQ@QQnS9~|+dd+)m4lhSd8tL3PXR^nv>4wvhrVd2?d=!)tc"
"_E!&m*5V&*6h~``T#EZ`d5;}2a%?#c{m!U3NlB?j?(s-pd~*-pyrV}dq(#8_`l^N$$YjmvDtcu)UyGQ{_0wm4vGoQz-?aPYSOtfU"
"<oCuKN1lnT9~e`w?{9zDTT73L{Nxne#VN3oW6&dlV;6@6ZM$27mp$v{k(yU=T<`2Nd-@m?@ur*jQ|XIRm-*#7#b%KSL4h>yAe2Yb"
"f@3_T4MGo#eXP}b<o;J6!-F#XpqxLb@(((4pMH$wUE>kVnH)NkeAinpO|QuAu*NkBMChJA*v+f(sB1sy=1ror+ier0_7oxMT+e1k"
"z#h@w0mp*fm;bk{pravU?A`EO!tphnNb{Xo!`af_n;7Zr*K1kp9amlT&R1zr>mIcui-4l)%6nV(lY0AGdu8C1E-yEjgF%xtv-Tsa"
"t$flgj-!a9*`|UrLo%(<Nad;ZIxp+vAT<bA$;0x^4f-}IjO4Rk_RZ$SsW)W3@wswJ#x9jt$%lL7b``7~Q|{DqGnqVfBdg@hn%R+B"
"{~<&+soSYd(~(d<3(F6wSvm69XD;cHY@Qm=&ex)Zh}8gk+q?DPlPz*h)@A3b0rZg++N2|y6v=6x6!5Mmv3@z@y{9(>SYvFl3EQD_"
"HNRu-o^<WsozcH5@l%1mhegj%$6H@Lzw<cO_cm^O5w)8;4isHRW8zK`xx1$ivoL3ER&TYJq3EzWpTqgA3|ASHN473M!d0tcx&ECw"
"C@a6H58>(gM#V}^mGM>X7`s<#yYeYyp$bP3Ptk~kMy;sEq%$e9FiqCU9hB6Hmzl90U4GFrW!R{Zi^As-6mOHC);>e$JtI4B<_7>K"
"7gzfnJ+mXNRT7^)?9gA+n=UnbYIpjwakJjq_?X`g>3{C-l2XFb@L%e-Pu=9un#5;EoT$)r29UL{Y!~ydQ!c*~wN-}$xY%)CIFCqP"
"mLKOK*>~%lQaV&o>b>l;_3rLY?Vcqm4v?>ta>ijY9JKw``Ftc_^-7)JeQW}rLtsDeP!EQ)@eV0`XL{y~NUACX#9OWZTQ%+3<0wbb"
"Fr-g`=pq-3lSilhj>F?K%^Zv7?lX~#ayWx)zS~J2?y!=RKyL5-n_o3buM2PEd~b1H-ex?q7WYlbw2IuaVH$4{JiHu&YT&l&Uv9jo"
"A8c>xsoJoB<6#4N7Kd+6?+>Y86(xpSY;V7JwgvfC%q5j#SunPTnl@r>Iu@!&U-2H@%0LX&7yZrF3nx4F?k=i=j^viYJ})fWN}G{~"
"lPz6)N2GrhdZ=&D*Q3YK@%2fW`C<{R*xhKO#u(RQ=nNavk%>2+@WGY1?*XFXVwV-{NDHrBaCroHrP@l_^TXNxtM4(#Q5-%`?KZv>"
")u*h@tFB0$&_Qt51^c8mJh|3>)#%!mGh3(_S+@Uj&^>4k+8U9?^72K|(-uR0lYC8Yb7&8Z^Ixv;)(_?BFLQXp?eE&h*!tK@o{yWp"
"Z76?rt@B4xf~UyLChSm$MRd8xA4p0n&0M+uZ^V~yPAa+EzIi%^t(tPL?{MBFtrKIBde0sN>-L#GKLcQz{P0DF)`;ri`K(IF`-#u8"
"{62oGvV2ZS^3y3LU5TTwbLk4&l=z#YfALx=;{)AD;+Et6=$xnBJMXWw{Jq$rf}_c<{5~jjDOS?i_GU;K?CqleODc1|M`y6#Y4cDH"
"Wiu%lZ7Ret-Tfm;!H!dQ|GV|VR*)&Z<vsh7yjOELz$y1Hj=Lm!+S#%lG4^Xv=+iy9y^_6XlTMDa8I`JTi0hZoK(zg_`@oX%&39*&"
"F6Lu+Fn$M6+emgfk3pR4AZZjqWF?MD@No~#`F*ZSs=ZgJ4{IUZmVrlxyIq|7d&@WA4Fl^NH2>XACG|Wnt8=}7>q60RXVy4dWFSEY"
"rVa;9-(tB+gc|R5Z0*L;OGiLuU2#a5A_9s5tPx;wW{Dj^j1H$!0*%9d0>j5S7UDLMQg+(NH<Gb>L|{htc?I8Cm6Gux31`(f3T`b&"
"tg4S52ON4!+cN8jWCPA_<%Fv~pWz8KEBS{wyVL8JaLC8*sCT9+ozn6S2dV8H?{~8!%cOIiDzWu_Id8`w0QfP0?$KW`i^7ja^KPgc"
"Y4!vY=gJ1zx<?CN$nrtp)0)(}xY9r9*UB4+)|sY8b_~?r0^w-*Vb5)fA$h{UEAsPgXPJp(*4DE7uvvh{Ydm`l9!%;xj{5a-@!q<u"
"6UW{s$ff)Jb{yao2|{FyMt+BG|AzAw$*A`Y)n*?nP}@DP&$rJd<r{eXkIw6IZ_^>hNm56X^D9L5maj7GE)8`k+;uS(@3|Py7H*%I"
">>UVYh78+r#-d%WAt0VD+`rqaGeZ`A%%UQLd%SqW)U`ONtbfOtt2rgTf_frMYYXNi+dRvC>E96e<85=?&+O1VTtDy@5pnBwy;(}R"
"w0%@z>|AUzL3uOswWe0bASlA~{5DXU<F<U3M_v89x5C@)@^nyRy^cU1!84q6^AGU+2+fD1P0T~rUtn7{nxc~d>pdI#351VoG?{Gp"
">VJf{mHdH9ks>HSwJc}O;?l3{_QBM@bW%-~h)H)J+|)Qb^8cMcYk5P6Hc{k#6>vq!6=8SeG>CHTGf|Y&dpG2h67h83p?MN#qOE<E"
"4v9>CofeGnDV(qCF>5%<?{-_c`y6|6w?j9@QWVGLtPl%0ZbO0Rj*7oWSI8u)6Hx2OABSmBRQ}lF9T^IK?5CF4%_CdnhhtLFy%FX="
"Zf^0dy#iW3y?pgKB<-A%2e8zLoD;tDGu|^kwV;N#@5Gtg|1XSvXJH=Bp;$uOe^Ngj30It}B4X<weGyOXwGC<3;jJ|{!0|!VC_1@;"
"3hzJnfUhs!3vJt23S3Ng|ABG)TsG{q^+lD@gYh|)8S<{lq)@;)<Q}_wE+j;3@rc;7qzwmSj>r`K^zon*NH#|n&p5|ydtZ)R*l|SL"
"f1xVaqyEmD&{kmg?v1y~n11cG58&OhN{JHI{2l@)9l{%EBJ+~00E(n8DShoYZ)X|IpH}%$A(ACz#CYi>0G|$s%{a#YD-KOmTvZ%e"
";q*iHupvK!zJU&dPsu)}NWUe;J}HM&Z7s0-jMMP;`*eb=ys$pi`5m7{c;wxZ%dp#O*zjS73MH#864U;!)I94zzq><{R$Ov!>k^S("
"zuPu`XK)@U25>0_X=I&JI?LjTb+--G{gLhJ4dowf*3a;}N+TPZ4EbhrTv@R{GqR~)B>xEh|9ktl4~82f)W0y%EE`vcG5t+fx>mIn"
"Uw~)a;2(FT>?6_Bqy08ZfBYwo=DFL@pCNwa&rtg2gM!<iK;E0}s-ruTO;b#P=W{*ma<L@`bKYsPrW51VPzr8dE$x50J{TWtr*K0@"
"e16-}@)(=*s1iKE(MJRIE>6CqqoL2c+(;G2w#dAEmP!C~uV^O=Dp$Ao-9Vjn?vqpnrwyC&IeY@UG9RUja`sf<Mm5H|8?7Gong`In"
"jkbjaicSZ8zB8Do?(Fl2@+k3x;>{=3n<>8<-yiJeTfqlsgp9e{H(ey_<VczZm5=Afyh+Z>=XjprW`U73sb+=&10Jwf4X2|x)6KC!"
"k05>8+IJm;IlE&#t0Okrcl-NtIKCsAVz#d-o3QN5d8MBUpDkkPrpcMzZeb;KUlFk}rNGyvep>${n5Rp#@NS?BsJB~N%Z#CnkQ|S}"
"Tdn(j%$|fok%^VZ)BcbOzXNUWzVpe$wcR6leh1aw@sPGmUG46(`5jgN2A?IfwJpQ8m3?>F$PDh7sS7IQ>_1pn4#t~e;Q{3q9k();"
"GnIsVcrwdp<-(njg(d8CO1$P>U3uS=Np*I@bOQP4<-z){2pmVr<yzjUBnhm&i}Gf3{#7w}h-iNdSU|$GmyZb7DH)I9CtpC_ujXQ>"
"(9Mp}3~;5)4Y_FN<lSrkyBYa6i*t%&!xfSvs~S(ujAVYAZ%&cWwc$eNjn>F|@GD$@2#t7FG9Qe&znOl&dHf#@q>tcf%Pl^ePcFJA"
"Xnny#&(>DO($2hYdfaPyo2uD959n^~^p5Xgo81lU+dfir+_STzvq#AFWb55Nyn6V+T%9xc&3u_1Hr~>Ry`+JLhV816-Y-W@uW|md"
"<9&Bj_&5vaYKn7C5VJEQ1L^h#U5mtG#9!m(wa*4M*|{O+@DZ&&q`i;0j8kTPUi@S5L4Kcw>jNm~Hvq>&g4)Lkmsw}zezTJ1VgRR2"
"U}@}rfvA%#_K$G(dp<_e@kF^@;M(GCBN`%q@5r`*NW+|SJkfBR#TXwkH#trnc78t}vi*pNp4%sH4t9ueJijC5QkdVu{QG2~dbCT5"
"$s`{U9(zrE_}z4p_56oX^#MRV8Y`Wqy?RIcJx#z_3BCR9s(jiOTb6edUU!dE2}-n;3mzVAl{(k0rARP-k&<kT0xeEoLLR5EvLU;~"
"+<(|kA8e9Ofdt-+VslHmLCiYTa&F}a8T)JNFV6U1Q9^CB;7#TIhq?PZ+NeT3!`rx9oZF#j<LTpZQ@a+@CL>ns`Qx;Ldp!2a)^_iS"
"4bR5BLA1VXS<dqhc-4|@d^VexZzA1h{yeM?&GOX*^ebBU1pqu);3Q!vtvq8w6L*gLDQR(-P3S?+3Vgn*kBM#h54rasDWTPS@6#}9"
"`l@ZC!f~IY`Sh5-Jb=%#?NNeRKDFfIDDtR(85Ex7l#{V9vwHc(QSPMfHPW%S@EMk{XINLa`{tX~g2%T}v?;In<=ay0&(s<}4xRj6"
"7k^^h7+sqIl&K~XPBQGmpIWCa%$@%bZO&xx&FMAdmrqWVT`gbZj-BaFvz~NtIKOKBe4hKhPlD421tiDewYYC~`fM5Zb2xe*Z@avg"
"S>w6-71&Cu;TV#Bb^UFuQ9k!`J?i34yrAN7L)CmJZTLLi87!;M1^X0_OTp|#(#pH(ziH^rdu)HQ(Cx!VWc7*YzDMn!GN)y8!yC^!"
"ZQ}AK%+<bY`BM(X_QM(YBmf^o(SxS>8wb{j^a{|Dvmth?Jqnh`=Ing6pFwI>cH?P3W4|`Tl`ZEKjP@@>-&|&_?VjQD<RdC#>8pnh"
"_l|(!Jy*5qtN$SyOCj!9lE7)r_1)X_)c><V`*#cRe=U8UP3e!i-Ty|CMSObz?l62jC|A!49Jhi<WNE0z)w+IV&fg@%qt5drWPam6"
"P`BbdT5+=)OfrtG3Il7fG45@3c6T568w}Bh7W=5;V8adw_coVR|LmtsX=Of^F8LU_{69MEC|TZKjml@7`5@vrJ@oN;er4Ow*nKMK"
"sSdk}E{vJgr?A!^#?oEGbnTS--+1WmOKChDArqokd&6pV2Km74PyAVlZ|d?9y5Zg4+Nal)tP-2|zN;6CoNEG2H<aMfE~oRwR~7@T"
"(fb2mEZYCNhSSK*t6Ye8$hLgZwqk~svbtiIZ76V@jyf_b<*>dyG0}(Sr}N62Iuk>SFtkUdz(Lvv<NH+Sd*Jz`b#euBxax>DTdomj"
"q(%J5BVT{!CjTvG$~-vKxKUhg=Rf$2y+l>}{?3}Ke*)k~%>2OP9<l6KCiign=QsS#vhxLcKR(n0jE);8r~dA9|AkwN15kx<M!1~H"
"E|CaEAH4V#YVnEAItw&~mQrW8q@Lw{KpB5vF=L%|G{2p*&Y$&TTUv0zdU=9)@5q1j^n{L|tV*T%$j0i}zx@|;w=Z{l<Kn*JtT;??"
"d>oefG^)=~*lE>b<Kwuz(~$!5`qb;{e0^*{x*Mjl&xo3zpCt{4O6bkrT)g_Y9;v4}6k10RL^taS=oJT;$+mj~UG+jv1k~DJKzmQ6"
"_LdTse;x+3Yze*RUq0ehJ)Xj7(z-cko?z^M+0BD>r;RRKiWqr%pMOC?u;z?Z+c&HdFT0bYSW{S89$9?T=UB0-=O5s?YR|!1+u(M7"
"W$+o$!E4B;xYo;R^ugs7D&akUL|V>aoZ?i#61=QBk45s0RxG*}hj{ytkGD~{Nvbo$-9Mju09)~4Qa(v=)%wRx&Vn<5GK)w%n2jvO"
"PBxk2y{ir+NL^d$R~Q(cc+juo^aXI`;cf3f&M<gb*m9_r<(!W(AAeo&%okmpoAe#iM!&sM<oMvraZMl(OFmKp`e>O{!&H@>&SzOx"
"hCKcq0p`dz(!6fQO;w{oKTt1!q{T;jS-_RJAzdTn6Exh~=-R|w?~%Su$;#IJv8nKBu|BN%UsoQc#|%%!XXNY`F}Q7sk-+HjQJ%%)"
"(**Q>W#`Ynl4!><Zn2p?|Fwu5lRX2!1SWV~D@}(4rij-MCymc0^ZAQ$cEH1<!gi-Ue6|wrh!6NOZyltpfR28BJw7j3UaYrDry;98"
"NGqjzaimVIh+P>s;z!=117)2aC+_ehBp+7Bml>U%gG4L1eqj3F6oyCn@FY;0^uQ$pT*{#bKFE#V#l!iKK8`B+Anw%vKWd(M@#FmR"
"zQ5+!`FSI<9w0_mctq_AP95#~41HdmmsX8C7o7xI;{c6OFTNW#{}m@jjyo(Vkyh?UsNI6mEsVAOZqpD#Y|U=Vx8GArYBx9@-xwhM"
"+3d!L736^H%~tHBm6Iamu!Vor*&9;{m+rF=eP%GfGm^)}{KUW>8PD^Sd7K#!E8ThWTT+h9eg#qN+BD3*`2ImaWo_}RLmZ=A7l*TX"
"7iFTJ^$&)jZR&M8d(~cl@DZm3ZQ*q(<<3;?Jod!%X6-NYOFJi8(?_`cCF^*arrkPM4SrfUPWpLIZoc}@<HFGfoiI%HcD3WK<ip-*"
"R<2*7P$h4@goUAfT_IT(iPmkUO*gP2E4i^`SWG&n2zDOAG()C64)pVv|Mg2gk5IQ0S`egO)l`u`b$iagU+m#YA71QfCO$pq14DcK"
"UXSnf^t~Rx@Z%dl4bekS2$GODF#9m|YmRz8POSMnEUW7`)qC+NaS9;M*VXiN?%!hu%qpbg-0pX4?{8;HJxBk1lgqz>&?n^k%nzOf"
"%P)-URQxBs@{3V$ukxas{nbe4SAQ{d?=@bSh~>3d-(H*b?bPRVF6QfS6y9W_==^*BUtVN5`*g<Os{J}Bhf#H>;M{Wfa=x~&){Clh"
"InQw(sQ9wJs2$<5zbJMNo<}JkX}%7JV1x4yd#dLtX@^9`d{sPPO|P@CxY2B!msN<tdD*IGJeQqsc(~7bG;Yf{Pgq}yTs)Ue12Im?"
"i`?%#_8EI+Fg};((Orrc;S23oJ^%4}&vPfg#dtNmo-fZx^HKU4Q8M{+b;Kf`v+VO8Tnne*XwO`$xEy-BbBV_2^t{@^b7bSV+^?Q="
"d0v~??#wDYL(}D%+*~mzZ5kAeck<w#+Vf%gHu*JQLl<Yp@B^PA>r<nK%k`oV#pQkt-1gL-QtH3w@(h>So_~iX%eg!iY;b1jVN|qs"
"olAUw-tGMS4E@$6#?z%}&i5U!vjQpAap})+E;0O^0u!Y~WoL-bK+|k{xWza_%4ay8O*J@|M-EPxo`L3v#0Q<~_Y@t94bIr(3$U{@"
"Vb1UrU7j{%9w@~p!sYqRDeb;IzudY!pNg*DekPjd<heYPl}!Bzay)X^<vgF&rRM|Ey>q6|5$c3SxZIjdm{dcP>3qHO4Ox2F-AXSa"
"uk-y5<E1V7Tw>z0?Rp(dMOJ(+PpLlPDed|~<NW;m5})vVsq+E2B1S<2!k%+Eyd=)Q3!hGxXv1%@Upu`RPjW8Lsvr|QFSfJZ?OdMM"
"qoRC@j=Z6<5Vb`O4%0ihjUF;wju(y5=L2t0=pnt1w4wFxT%OOuRe{fwTzdLFH%{bL_<;U!8(e|wrlI=qu;g;A5w-@015;=sCU_TF"
"21`+kCpgX7L(%n)6;|+x*%68kN2GIj<Klcnj^CMRhkMhfirIO7%t6^$g~gW{EGS>%bV-JHCQ!eZ*#0GmcUB_SBcAJgTpVJYIj0xb"
"E5Gn!*-P=1hd5u8&<CHr=*!~+qZJ<VNR1=PxK0;%J^tAI@F-kkjL(wA!fn1h>}2Ck1Crnj|I{^jCKvX3e+&b;JP4e#t<)MM+RLf$"
"3i>+iF^DrS*ldFz;m^dFVh9_*JkP{+MPh5}@ETq7VK;uDDYdb@$qLS8u9!<`zA>k=0^L*M{J8|uk0^TW5C>yTRh-AEF;_@oen^Cn"
"55{bnXo%`80{o%t67x+$B{k1HGQR^bIDI6zAX+hRmZ^Pb76(W}H^J+)m@s7!!7c{{D9jyBoI=h{rg*NghnPI#Ec&zbmHa+)CXfek"
"(zN1<BdWf%T^ZrpNXh7(q@d13(I!+}od3G7)l}5N{1Go9(a@)Q#{;8enmXKN?Wk!GwVZ_N;Z2;WM<xVj)bxuD5x!qa0C0#i7HqO5"
"D7r3>28l_<L2X>33bo*1W6+gH6VnSHL%SV{xRZVb7y!9UyaS=}qHPE>srQ&b6<_PzN!c(l{FJCAsKb+T*L}}#&T7tFv!p0T)ysTw"
"j_8ELLy=W!>YWb8oh^xwfLK+fsI8Zp(T-CWx94{mO?6!Kq<W6!3aZ4EV>wDVidd`QXI`)Ur3I|V+FZ(Vw~;z)P{}+GahRWeL~Mwm"
"-=?P7BRJd&Mo4yt1xvx40o=}L3&LX-p9!qld#<4d=@bs)O-$Ho3erzN^mGU2&V@({Q#rruFfI8SD4%!!V!Cn;b1d4>#MCJspwLo$"
"jT08s3TnozMdqdqNv#Eq3(zKT+`Q7Vqm9~@pupj^P5W@!!(g|5H7F;iuMwWAoQqIVkp4*da73ZM9TZlI9s^fkCT|M7eybNqa@?6?"
"fGJPbI)ehU-KxXYxu2ee6na@fm2F<FIy`}v67F!oO-ezregy?S%^Os#vG+A1aB>d{P2B}o)i4Oah8wKNqN#r<L^;KZoNQSr=T(mS"
"W(u3*bJy!^adoZ8k+@oQlph#8`TR72GdOe>6|S(_bke4%XenyOvObcua6J@LT)k2%SdRL9DLhKMRP*mj1{_37)!_;yofJ^Uc{<JC"
"(*u61(>nO|Hz+>m;jyJ~PMAWvNo^N^cMu^2O0EwIOIt^+;R;sBEJ=iNtZDH#bcx5@rYNYWC15q<fG@9TQn*Ps#T74cHt`r(PSq3_"
"wpMO6&S|D_Jg+ipVnt)iLa8YzOcAbeTop_vGG&%?#p`$DrTTiQ8f%=bE^nB4s1@Q2SEr;15Rlp-+yLV%o?w_leX*hm$XtR`oGS!v"
"=wKd}^S9EF@Ko#aiu@Ay;QKYg@KazyvW{chB^;HC0u)xLt8h1b>1ImUN_U&)7Tr{V5~6K{m>HZQDJUp4f(aX%D3tnUiYr^f^l*w("
"{&IR_QkQpZ==r#(R!tIr(5OJT_6yezMeLT?u#hJxdxEHD`HHIo-ODSzy;x5vk5$gqPV}x;XkCKp<OHNJgOk@iOg9CbrAzalT%=yI"
"T}$0;;856~Az{ql95E;pq^KDzf)scVS;YCxS)f>`L7}IvMY`B$8LGp=#scRZ^3+lvvOW}kFda`t3d}_81Hb@6f&!V;Mx8!1gh#)1"
"-M{0w6n^BFjyocS#V__jtImEYr4`GMkT0B%q}X}~h4pTR0V@v7LCur^f*8$~+EaCh^DJ2X<`}RLalxCC@E6B8V}d_rWQ5qKz~>ub"
"*^?QRpt$_`rEB40FPvtiu>867RbD<REqEHK@D6yZ9Tae!TQ;^VT&AQTQOF;~5@4dqL2>zWbTN;P@Gq+cMYbUEjB>OdrUVt<b<?1M"
"?1JDRT?#e{J{en8_W}xOz|199BdaMZD8h`c<&G!D(yXS0i8-ER17}Rh7(jtJ2#j#%lx&DW3c^R?rUi`PcQ~M{kg1GIo#zyjI?St("
"#fWKaK@0&0Fbpykt$rB2(hsT_I}k+>P3SqvXkH3hA=R_711a89>o()+rC3W+tiN@=1d_njd7i2}^rAlfyYj-h&B1%fg<jh8L27^l"
"3{z;S!#;F{l4eRhX{F|uTB~L8@7kq$a0b|i(wj>S@-ywgW;yHEr7o-i_JPSyd=M14BH;-FV{x>1B|j6@gV&)IY!>2Y<R<5S`rYAW"
"h?LebJeAO8`Z-C#C?zgT3s?yb)(lrQcN@&VEoL3;RT*~}mx9Pq9r)umtRc1W1maoSeCbj!JrXLZ9PhAA)e;;`;0GK|Jo4PHzyuu>"
"aE%ZUu@J<qe>bGlxbEBwR&OF8;hpo<WK;&I0n{M^0#(TiRkx+QTuR(6nX2qpT<VMof4fboKI+Kp#1$tji02)}2gw6FN^afdgXDV4"
"U<q4vP**Q?xE|`sU(nwf8-gB|6V9}t_*+r=rPlpY#b5~((qC2aNR+cAD8x}Iuo&D@JhYjr<Y(#y&w=~t$zb(Qmn(ugeG<%&BQBV^"
"Q&9MR>=VDirV;T-^)TXhK)$DSwanSFDEL{<of~;5=WexH)J&1rwV-N)O_uKmZrO?<7%1d2F#p6XZg|dRigR1f!v5;*1y|eLRCWE{"
"?>s-SkGb%838INQy_16tQvht)9CL~9zA4;6{A|Onf4&R>pm-;G(vy*Q-nxye^CzB#tMl%}S(Qkwn497x4+K0^`6fWI^|*EG@<DJm"
"+<gTFPDJ#iR;RUH6$@7{rO&8DdFKxDT_n_1b3UX)!#=|*n>VNgXHnFNf68M~!S#&YK#>o+7xagI+48iiKtg&lQm20Ccj)i@PCg7$"
"GdL}rTn9brfL>DIs8ihZyzOk}gP_0*&1tcoF&erbD0sujX~8WK)gf+5-Z|dA@am=0G<CHu1&0c(ttlv=RgFuY;<R>R!5K1dOHkYB"
"5LXCCD0*8^s3*1|&js%#wm~bku0dg4mvpKAk{25Ik~ougQ>6YAryZ9<>!75Eat@wW*y|ylEDF!U=LA<+@BxY|k~_bOxoM-ZN!S!o"
"o!DnnP2o4^p1TGmM0)G0Ijy+tHm4O|J-u+<A~zR;T`E^9DdJ2%8M!R#M^IRCRV~k$V8vC{!CH?e5a+Arn8j2};KJ&25r2xCg2Fjp"
"N&sJIWWsN!sfHCtE``lL*fZaRLr8UVQ}9kCw^!n+N)DA!Pj?qu75@%s6EO`{oQTFL;8Q*scoz9ty%e56Jb4mh>ReP%aHKbRDIv!="
"(`Qh0#${7zS&1=)MEm8KojkJTVhTYCI)SN>kI%rZ8xG(aT#@K@8@GZZqE1KXRXPRx<$OuV@lpu;sl=_|dN`KYoR8?JeNr9oz;`F7"
">B0HP_27^bM@i&^O>1R<d!fDtMZP5N)=klGR^YTdPtJ7&O1x0~4E;5uJoR^;MJs14@<AoCWGl9&8<qWK_X3I>PVQJx6Tj0pD&}Y1"
"R3U#Yrdok}ZAVM;JMlVv<#OxVtHEzx^Q~LvZaB6VW24i8NX<8ooNTERa5-1b%8L1d@_y^qOLx%<Sd`43b?^@}u0T8lysQ{wk~-^M"
"(f=%8c$RgkYW&HoQ=+u-qWa~E@K&GSwV+Vn>=i#xg;mwWd#H84lx7T6qbr<Wa|w+K#ezZ%jq+lW>w)`;n__KZ)k#_u+<h9G5~VUq"
"L-#{3>!pJfE4l2xEtfE+zBImMBcG&K86MqauBfa0L1F(}>*Z4C{fH+-;kV*h`K6LK)h{>A#<YC*ZT?wxceEPDw4m_2Cagi~yp`4;"
"T9MPXOZ8hf&3F5y@H>tt%1?<ll7VVipIdzQlw;ir_mBgZ%e~LY5Aeur3b<D27aSNV1r*N(3Vd037w8sIo-I{Vz^y{Yh|&X34lX=i"
";?hB}UYr3TD+49dlyI&3v<Xm>5?>OL6^hpYS4enAy5)&$hSw3fGdP1*f6k(abQ;|LSjC)6q8ds_;R+>uPPRIIlCvXmtm?!E6HSgq"
"GYj(pD^5Iw+Wa*71=X<rXj>z%UfKLwTz#19gR0c_6_3))%S%vLslq576zci?sCC!Cw3t;HzGB^dlFuteA2wOG1!|chmn!0sc*gS%"
"9BXW3Ye(Yg&=FG5|A?$qUZM_E>BgU+!0VM>N7TGBpuNQTYf!tnrEoAgIPZ6!6LWr#OP!~tb)+$T1$E-W2%EqYEK|U)T{D?=p!6*L"
"T(#&Ey`$e!E>$caM9tG$!9WO;LOc&g3F{r$XD(C7_N9Pg#GYbIJ2|wda%Di{?{p3#sGdvAR+iUW2mYVkXM?m$@0pBwhHxOshfNvK"
"EyuR7u)<UjxJ0f$P2o&kp<i5qvkUK%I`v(WtD*PvMwBGv|EIoZ#WxipW36yf-SPoc&j^Q+d^r6P3vW}xyyMm($VI<9&yPBCeOw_g"
"W>**%G(~WCadskKmYC|41LAds+}l_fsF)TBz5~l~ziEn`U-J`jHwDkbd5u+twNw?M)nDS-T&agU_ap7Q>p&IrWSjtmlqJH+xI(_`"
"UYjY@>*QlmkVpF6eyMdcg=owslt45M&c96c3eG3)hUWl3FQ$O8g}s5MfvSbJK_Mk)BYpv|CeK#v(xH%Fzf+<ETX%eWeN7;3tm4#6"
"0YeLktGq@_P~_fx_dyi?L7`qrwt>5WxP{U|AxC<@6nMFCxw!hYoq-fvv*kg6$j`2bWKmZlAV93)Z<#_)NO5+QtAtTl4Zl0@PP-{7"
"%nS4RVfmo@q1BlsLIR+`U&NCkQxIdN2sxHF*Ku`omFHX6QO{tzGkY*+W;P|cB6)Pi1apG8K+iw%bfgwrY99o8P*42QxF2G{IC~^v"
"!0Us;M&PE^PYTgI>=W@l;JYg*%Bx&%9qW0AZmUXANVnfsGbITn8F!uv++BPEItTQ>u9lP5n5cs+LQnnHg@!^|bTsxZJfEp$*s20b"
"T8MZgTFu*XNqdpRqqM`gte_wRCGkK(>Pg}qzJ!u)8HZq)ZM}n6;5g#K(5xAv#y8psZAI&#B<Cb^&PZS`alJzpNha~TV-4YJJH``N"
"kWeWojG1CZVQZz%5)}3;YKwy;TDPnMg}oO#g$CLQ^#_LmpD%f4kkW7?fFCla)gBbq7`2I>lSYXsp>u{~R<b3o7*BX9{8mw>kW3x*"
"*_2j~qzpL2vi1TBvP^PJGVDCLr4yvju)ZP+L5I~8<eVfPT0vGxd(m$YQ>^G^_0lb?@DArWH7CFWDd!~PWM|hgUeZn=SJ(^7p+gK)"
")KEBIB&VwDsE<${O;b1*wo|H611X`e;OrB~oYqAxYZ^gyN;chLi`vDMv=C`1kd!;>poda_P&jb5bmCK2#F(O&dZ}v3MLD&bC6J^R"
"Vt@OsLvWPpPOA+$Ccc}fg-FwA3;={26W7PRAg`t=XdBW(pk)k7uVt#s0%VGsNKycGrS(U3kW9#<tD}`gg#_xf^@N7f@ui`elB3|N"
"GZcPY3cYY7D1Goe%@n1OTOz=@pTBWic1xg6eP!7)gz~}P1*PBWcY`gJ=xI=fp*33~+_&RBc2JZ;>DDbv1W2Eelh+X>%s4AjJ2gb5"
"kU7BeD_!ng%#*Vz@#}gi^uj)etVXI+E8Mf0I#(~9d<2~XB|7XF6g3goArgE9FJH1Ry{SQpa{`(^u%gBqag}+Q3xfhLA6e8kPv)2n"
"wtDI8YH1+J`U5#Bxh6+qBCH(zu3rk<2gJRbIJC40=oQp2#7z@<Yjd#u`946Z!VE_T7{I4<nSy5EmXOgCnnnu>v!^Ho9(NC(3@(ej"
"N9MGoSYk^0g|<g*aaw(&x%s=Httkazsfb=>*gLLJqJ0~{8NeGt9)}tgUz5~AON8DRQ|ebU@_cCo_KO#Q%D96zfPg!n5tOvRtOBps"
"egSgla|f>e&V4Dvyd25xk?d)Z7l0CnuD7mR@6gq<ra|h|>s&T*ZoG&1JhYc=UJh!2ABY#Qu2?7Oh2<|Lp28JMx`NPIex8hLS`=C<"
"7{Aay--t0mVb@=mG{k(6cEjgf)K@GY7)K0!Mtx4o07(Q~;RHNM1eLF-!+gNjhqg^YyHU!M0Ups2uvsp3o|;%nS14h4I(R`xjIyHX"
"JAU)h*3|(-Nj-=6ql7uns!bk;8sy-*!+B0}aLz37Yj6NX>+=fxX~w0-t!t*{r4TaBcVKzHbqJ|HPd)Rc&Rxjsc*T+y)WJkickVY4"
"zt8tOI0{L%2GN=*1m}ywj-69N^gA%;G0Qbuxorgdd#WiMMxj))ykb39z~K`E^HA6gni(~;W@<2Sm~#Sqi@>EQ<GOtz(&MP7!9JmV"
"PS{I?St68&?F5(?niI6bHS21_`j{jhD5PqUCWW(0ks4QW4CP}(j`g6>THg;m3;3+54m+4o*MdU5H#gu45^9^Ge$*t@uwyH<rLm<g"
"Npi6q^?LX2I*m(5V0*GIgR?!6;&Ae*b=6)v98?tQ$EC*ko1`jQoj+~|V)=eeZ6^eUAW^l%HZ-)>2E&YA&J&P-imJC4lw&Iv@1F4+"
"Y||P+v0ioEEp-Rn4|V%esAr!npRY+NL#klU2fss>6qN=hd3x?rB()_|C1I&I(R$ZRA=|M|p4HWPmLfTg%}J=|{2cVxSnC0WoKHGg"
"XGn{(OhpD?q@$7)9hAe<EwPCj*+VBK5UC@NbYc<9S;Fx=G6$PdCuN5yY-wXJM~X~rd?DALKzNkZ^-|T^5{_<>rd3S!88$~q?1>e?"
"@dO1q-o*<rvJLg+QsqkfPHJd$sZ(7oi+UQi)m2kC5MYYWvu=g1HZARi<gnqUv4qs3)V3ytO?HiP+!Qq}{|--u`z=${2(?EH(g2)_"
"8s_9Kz%#;HV}<D9r3|=``xC3mvLBm(ie)&*8T<cw3ksv}uY$Vf?*J4)Y#^@4I{b0<W96JWoksvlmJHP;pv_Y^P2ucP;R4_VP|EcT"
"gdh~rOku~iF#`}M=KZB`yx#OK!b%;_2!eP4G4aAS%Sd3FLZUfob%UF8uw}BC>fp(m*A+Wi&QlLzjqy@RP{>j}CAp{xZsQ43tdBaR"
"bX1mWpa5iiQ}%U8`U$IprTutG{%e2M8Iyr0lY~vSRW4IN0#kB~SNT#KS1)Df1%=kGqijFVq7^{d-mkPj_roUA*-fE-61U=f7Sss|"
"h+^wY;R(pkASt00^q`Qoc<4KfKnbGMa*CgEcTNpyPl<i*z9hqwC3-c5eAq*~7%7!665#Hg^E}!uirKT!ul73@N@iJKkL*6>r?vJC"
"E=p|cx44?rnY$^rmX?gQN3E7~5PX2rewdPuE7^~Yv-s^aMIBdjcjL~G|H~9LUe4V?Nnfn{4t#e?^=b-Qt#n^#v$VHX$y@5SFP&j9"
"DT~XM;h|GDQ)7o_iYp{r8hUq@qhtkz_e-MC>WuE*m)cj_Z_55fRDwiq$bzP0mvx1bb}8%?=62A-SCM{pkq@30=W5}%m)fsIIW7Ki"
"TIOs@TC4g*5B2`e@?CeJ-4rE~_T4hPm|B$F+QYjgnY9y^GVVOJ>L5w5S4tASU`uATev7M>hovtl)UPaFH&{2d!sS!5?mP4w)blyV"
"OFb=9=jydAZztvSk{pvS&U&$ACQt%bT*cPw^VFqWs)j6vtUWCkB@oJSFvG0Plv?w5+*-au!XkzR79OrKB*>7=Ev6uuCugK&E$+@Y"
"D(DZAOY-Q93FMAAA9SD;+VyPm&h=SLLC#6y4L;|Fd?Ym~DOXKFQL1sy_heaIFLh=Q*So0dJ}D*J3b}dY%{sD7S)(ZJSRyLpUgxiw"
"qTG~h<elSLBnk6viT=*FHJU;B3=~8Po8hM^VIuvm%QmByojsgCe%sEg*J{a>R)OAcVr85<Q43e+ub4u%qmZ{}9$_T<Hl^0uOWi4N"
"m#{wW+}=`@8oA}|kPd$9CMBhGZBe*8-;d?ko69j9$N;b{8zn)pzh9CI)OlmtF{N3jD>u*YF!I*58#Hoj?4TAf1K)P_#+Hl7LszUf"
"rJguHF}fHx@eoqyjlDOWdOdpLa}LU4No`yqtCJ+NWc2)~L+iy+k{rhVP~{%LRk>85oPJXaW2Vi-*h-9%pq8ww^PH58qENptwQkEH"
"iqanEg)H8aBY`^{{Z}XFib7fi{*G5DnU`9(?({j)6QAtJ{l(3r9C=z5U_B5@046xCDbdgWU&u<YgSbH<<(~5B0uvx-tIlAbl+(p1"
"K@{%5*@NG)wKiOz9)NxHM(1kL@-Ty9z3@bLOVuGi#Cdn}Gf}9oml|lz`&C*UbaEtm*IhUgkZ&8?!nMmgnc`mfBj5IsY?~5KR6Bp%"
"?9Hoj{^q4n&z=9NyQS*Z3n~9~S|+I@<F+Io?G~_KC^rS_FgC-K>=$|mSO~H$8K8E?R(*~9=^gr}-*&%*eK^a36L;7(K;anKEv*$i"
"o+Y9(@zNGfK3@`f6sOTsmp_1GMhiy`3kawUO-t4T*gI-iKtSQ}foasW=%1E71QrfjI+C(mAPE7ocyN@C3=_q%M*0R)<5K9CV~y+#"
"*vd<ZAnNo)uE=thu+Q2|$*zG`=gE!8XzveX#c^3-IU$9XykEsGbM!KTI{a*lLlYfNTTVbBMg81DLHi}_!#Q|n07^Ec8Ytw|4=lCV"
"a<`z6FH;%#*@~@)soju0U|kBo71jW+M$2uA+F2Hs>PB+Q)P^KYN`JDA-MT59BN|o}BvAnhs-|R-ku?U{Fo3~?y3q1%9ci+huumkL"
"MH;Oweobl`pDkK3GD=LLZj*a&N<*~Xrq0!CD;o*YLlEU@Jb|&0+J#>Q{<smg5+W|*FpbOR@3u0NfTC@tnL6d?k8caj8+VZv2X=dU"
"Blw(nVsP(LE_I$$+#9nW^K2;1NPnqb6v}aTJ`3hNWC!P&P+Y!9t`YNXqqRn?p(Jh_(tvoXn8HDnI%kr|iTiP@DcLrZxuOxt?b%Hs"
"RrXeH6jBTImpX4m-h)h}d!bLRD)21i;#t|0>@VrowcF>S-9~+)73=vsP_ou=bdkem5m}NNFIioRDWoS}LdI<nN6P*J47r(TB$-0p"
"mUM#Eo%R{d5GH9kPqzA{x=|humBg`{vbf-iB}>_GrmQMNa-eVu@G^z|fB@Ae-VJx>3<1Xgr<DYP#R1xj&<w_e_1P58x7|YGsN>pI"
"nw^aGeCnzxpgh@MZ~)v!@)k+MLoI&$b?eU4ZQT!85hcRc+a8=|3OI6ap}Yjtc&KFxSaR8tfoI&tgUEBfz(cf-fWnCmZyk2?B&m@d"
"og(*)I3dZfz<@%<%cqnPIWjMjlukmqZUDEGjG<k0H;e<-?{ei_Z?azmIoVOxseZ0ulM(d!9~$u$1|N&{T&e_$m&8BFtB`;o-!$9j"
"90f#};#Nwc5}<J@D+9}_X~4#;(;hPpiWcPKy(epsTtzvVL^BzXfL=B16VPjdc2n>TSMvwOj)cS55tC2}=K|S<wP<07ZYoT0Ro-;H"
"z>rrg;xn^`O<K@ALQ`3yffI!Qr>Rpp3>_Epg`I^o$r^BllG8w_4;T+9l!LL^Ee5*0X{dGvg(Ne}NDuv38+{Y==+tUp$V*_w4>IGZ"
"4dvF{kf=zdpff%}p37m(=ga*`q9y(}KMIHii38aa{wH3^pN@+Xr;(?yrn<gOi@|2U6jS*qH4*bi;l-pe)2aqrnov0&0zg3`9Oh3L"
"+olqxb%H~|NKhFWus7xA<_v56-+a^4;4vpIX*Tacy9+G|q`664-pYZLn2oA42b#WyuGwsS6tLO+D8P-p&X5ivad9ePiwp2&l<>p_"
"h0Rp3?rnV+yvR_`O1p(=JD6%~d=#*w&ldO~${pm^Em};v4*}S_snaq8C6jE7ijjR0)Tspc6@=^zl97S&RPd*4(mx9D$j)`9>-y0G"
"4~onIN$E@y(>ihDDv^h;^S=tztbMd#k~#O$;x0<ZmAGU%oBX6IU`{coXJaLkIi+{O&L2Nvh8NyNP#&PZUzpG4xFuIBVKzX|7VwrS"
"G(h<jU{?-6h-Curs5@PB6e&>@`(@$!C}0*nJ^5yeh-7q*Vl@!GnGyzyqSDMT6PJIJqX6e=sUBAuN6u!Y{WFdHGg|7RE0DZNVR}_="
"*?cHQB>UNul!5+|dLVerF4@^MO=wSX?OHzMc+<ep!rkFZZKg7Fa48KLVLh_$_=Vx>ffAyH?9_rtyF+;eY!93+e<!GnR6BzEAmI#+"
"o(Dm^46vZGk`0>16O2zXD=A#o3j#Uw-YZBb1zhK@V0Mq7-GPvICbpMd7FQYBud>pU3H6f{+{U-wRs=w0<{Ff4dN_xFUrc7^eslK0"
"Ok|$?W0E=31FPh9a>m}y_`t)ugUQJ<wH{U<E}4-xYt!&16(mP%keSH~sWgC;svtFixgLSylSx!&B{$U1^!pWb&IHE%HQ_&t)EOS}"
"NJ}dLD-*u!&}&ev^qD-UaaoW&qBkpToPHQThHV*EW%+YKp&1kal6-<;gfFbm`|$Oddy)uU{bC*xloRaOJt}i8sEoV`vJZ<y0*I_+"
"M5-!pnh6Y5P@{m_lNc&VCYrNm&|k70H&Yoo;ABQNsWQ^TF4tm;jkkm{^h4^2#S~IeL(yQuNsKC!$B83=KejL}i*Z0oE4vevh0Oet"
"O1dH%x}w-EENj#v_z`zgWmX15)5R*q2Ciy9scQ2xsJ(d`X)W{vyHdIaUa<$6nS4n$6OIaa#9k($phP9ix9Qfg6`Dt-e8tLDI;pE<"
"Cq<-!!PINX2@c`Nl1`%bn>K6Nvq4cWaT3KWWq>B{51J`0a}-#Saqsn|R?fo4AH%95i)YWTXd`)(m^Y9GEefRiSed|pjZf`mO1a5S"
"p~y-mQFEFj7w`?=1@1^fFY|%-TV<hsg10ipp->=?aN<&;JD5_Oyi_^}Ze-x01fKj^`zT;e*#1$_ukHdPt@N2oLIa#0*L~m0c|iGd"
"=966?1)HVReqb2Q*USxr_qfB#{B}&5ICs!%N^KNkXMHyQhnfT$L-J9Om{!z7#C)SIG$_~QANB4<?+>>c9MgIL9I9-ksRW&wF3ZUl"
"6LVuygeYwiQ!iS#YPW#N6_W)F60AwL@-5LFImIrw0LQ~g`HBXWtyC~yQR-hT8{XX`-kJ>IM*$|n9v=nNfAl2@3pEh+7BH`4QtERT"
"FfpqWwrbekKjDJj%+{K20n;uy-5a$pW@Nf5Sl0*7&e~}GY}gu)b}ybe@3V8MujQgdy89Mbl~Zoa#G4?GaQZA@M^47c%Kg!T+40g<"
"L0CY|=l+D5W|4l+CIIBQf>yWv;8O6|phf{yzgv%lnt)PD(g?2t{0TY|2cCnBL~dD08$m0kLYf|b#%I(Zke5+^Yc9xF7wory>H3N%"
"K2<R4UP>BD6^yyLO8G3ngV;hK&98oFdohrqsYyxWV=Jd;W(Gob)ZYaf`>o8zXw8g+#i@>Y%~H2u=IF#y-DQR@7s?%eQkfK4j}EcR"
"l#NQ`1~&;DB-x1>nVJo`)^v^^d?UGV%1CM>`WW#nwBo@#0x!w5NkWPn?>OHDt9__*d|>`hZ@@_lw33_(SFJx<aH3$!IHMX1q|-^A"
"bBlU4Kws~-O2}l8NTTM{iY^#$Es`3gG)LcMyrP+YBIOT*uiR=ZKsKLTY$Z?u)BL870=}VNZiQMIS|onX3FxV|_;b8%mlvqQ=L6r5"
"sf>h+as$Cxl#xkH9wXPViIyg(8)u?sr3>&t@=DNz1NG7lq5YCmC`TnS^5kOc0~<~^&V|cFy6C%r=@OH97&B=S3xsmX{HBdM<SnrJ"
"I&T4gQY`1xI^TlAl<I@|&*w+MVyOyvz5i9fi7#R7g2HAhU@mps)>DY<Mx`GGlj+qZo1mV;W^Euv1jCQ7T+=K-I<Tz#4)Nm}E#R68"
")iYgMs%kbZ7nVYAsS`$2Fx6q`!J#25@OW#|FtafH8oir@7t5Y6DzN=V^iIeA>ZQn!;Mq_@Qqa(#-`X=@O1i8HnEaT})}nxFv-0xz"
"G58HNPUOv0p)4#RNs+c87t6*Rs<GHHv$z)KSX2r}Cf}yUTbxoIwikZy<viqr^mg`lYF<(|=Ph7<M<;M(c4Q{bQPxxyC^_?f7Zj$D"
"6|ms7G)uX1>3(WfqBfBlnU<_Nq_LLmO&YAh|MbpWwS*yJ!)iM|8ZcRO4^5MrWJZ>S?NNhs1KRYGj$2=HFD+ASYwePHr`5}LX*MWc"
"hIPK8^j(0|WLY`kHyIaUjV2&{N8yvA{t2B^4y4VYCghPeN4L|ovoK>HtwzI{^jRP^RV?2HNF<v)`bc}4_`mv5kXWiGKr%sQh?l)-"
"%TXo06%;C{a_ark%Vvcfbgon}<gH#zx~=yxO)r`Auft#rjdfea-Y+u<Jq(vNHBM=jU1U}w$;=eMP#u>waxijfmR!$D=et8ev^t1v"
"y5bykWsT2jMLXFYl;py?3M5`FON&%Nu|`>aK*Eqdc%h~X(ubB<tmVnK6&fGai*yU5`}r5^6`GutI6gnVsW=Bx5@qB}%St#I1@mfk"
"zD_?2{1Z*3ykAl30#ugtuLAa5@<$7N3>&?q!`17;Qci7@R_iH~tueQ(r${ZtyV%w>S;?N~N5Km1k*b<>HvM2Fk6#Qq3IOp#zf*&D"
"6>TaU($~yLRnV{2VRZr{BDh$k%IvFku%Hq@rhE&ST)O(O26~ywTdiYSQEP7P7S#Gy>wL}9_EE5Zwy4r){OI*+Y3UZ!I<6i^rLU4J"
"c}b}N3&STR&=*mtJZe#G9vFdlvEfSv<*nKw>`}M&fZ@9mJUVYZO*&WzUKuQ?1d^KfEU?mLHErA7W#-nX2)xxJ7p$vH@S1+0D9EAz"
"q~-!%*PjJQ8kCiTEwm**oJ1gJIKXKQ7gl2+`p)hF-$zN%R}?^b+CC9X^_h+IdmiY*f)WMxqe*?CA}?o^cr;J3L230-Au4$Lx2SYg"
"f|ZhPffO{|l^OS|yl9$_<eJpB^r9?qGpj(!<7>BCC8K0|bn!c1Ga0$=A`J?q!$;X{t5MZYT6yjOGnuzrAZ=@=j~4wZTFhgOWNlKU"
"c$q7io?r<J=vh+(Tuz=~bIJJ8y8x=#wwj7?O$0`WL?*ag*`~b<s9ISY<8>wK)!by_)%xKW<F!ja3aD^}>#SH$vNpzoN-J0>PAnK7"
"`dV=xN+yVZZh>30>(hG|R4Rd<T%5_e?S2<5zK{zDz4M3iRqV0*Q6RTnz6F&ko=>*nM5F!5N09*fR=E<b;xUj90evFzoQsV#EvSsK"
"+a5HvuB)Np`$LJ;si{%0LL;NXMLn$LAah-BB@F4Jb44^x^{El0dB9P*1#VSufpj<jf@zj9JH-ZFFj=YsR#J;{pTnA6@##A#U^BOH"
"Wxa|Vuh~bnG?G%sboF{uo};5?`xe;QXx)#UB0qhoi{)jPqlOz(yfIn14}syFm;R>@z!|}%5iN4eBw2#pf_GZ)g0|mNi>6!hO3zmm"
"G@+*a(ISUCLTa8|4yoS)YpvE7H#d6h?x#Qw>-2+$QWts{odDU66gd)+Y%VJ|J`3z2v>w;O`^eunDWmhMVJv7g?)iA0q}I0}(`lH("
"=_r3>BLenZ=cyct&%JMfP6IMK$I3vSuiUIY!uum9W6|M6IC6wKrw=Tl*^uhn`e=Y|e1=KpDP5QndQ%qo$g}a$BLDmewLPnUzFr>%"
">lF%}PuStlG01v(7vNpRon5f6!hlrKp~2N#fCP5Ac{KK0g=-%LpDnukP{KGBG^)GO`dol}`+PVo#74pDbtg4XztibW<rTlHx4=Ic"
"9|e34-(|W*Gn}RCkxxE@Mjcf^&CkxwCEI+H$Hz^(_F@#~eNh*%lX(j~gjNANV-D?C4COrE55RL~sGwCFM1V(hGLGh2FJ6<%45kHJ"
"8AZ@P3MLtBx&<;EP3vt{?!T+2@ws=n{HU`@du#SR_v`i3vQlH7xs`4~qj|xHjB=TF9wnEfK!J;TFG>h5qUwiYx_c^4ISRH8=<}Oz"
"D|pIE7T&@fE<!<Cs(n}E%dfz)8h<Xa%K!C`0?amJV->s=I$y7kg7%7LF2EGv+_5N<Vm7YsRS6e49}Qv(4<6&mM0zkzBf@a4RTtnc"
"%}+|u&SUl@->A!T+=Uq%=Z<urd<&46FIRsh72rv2-ct}C51jLHaqSh#(6|Li!k4Shq*DPN-SbVA{kCvH``My(X-Dc~Sj({<#OuZh"
"XLKu_C|^B@8jl@VK6{amKxLtP6kynV&R)I-faaex&!A?=%mR*jC_>G?B`ZSqGp(NmRR<!9Ws(oe$srkJorg-nEs%a>O{kOzkuwmX"
"xn0`N{3zflo9z}<9X6*CgCxiH)vO(>^c~TOlzgBaaY$ZQ)uCEM-ADPBRDisHS?QRd(BOJr{|~Plafb@*Eov-Pi}i|T`&~f1Vnamd"
"A(`W9L(+_N*rUb=$fVKu(ES|43Y4-cNi(8Kq(pzY@!&q5%N57)v4Hm;9|b&%FTD$R=$`DYzQ!v{@~c42^b;M-#};~0U9(hT8iop&"
">b6)=$byuWkS(s+>Ha8SGcA|J!@YQ1m&7AuTqmc8b*%mhO|0Dl>;}!vV3=r<BGy<}1yr+KFs*m_0J6%{7<o9V`3b)qW#qOd$4Zv&"
"TVSu5pLDp7?gRJ;T7^a51zi%!2VAnCQe{&g)PdTE?`(yuEHu7m@0yY^<j%ADC?xguSwQ{Es+SAuhsMW)j3z@UZvnMD>vL50tg^ie"
"y3VcjZP~~ExGf9NEc<QuD>TJ<3woBTPo3g5$TF+~(kwv3lORGTSmjBiTKX*L<OM>_Zc(pyt<y|`j+CD%3d&UhsqFD5%EqVu-1Gb>"
"p!%sN#a0Z(d-^eWoJqP$Aq&tdR}a{FyW#pr0XjDD;{lC4bJc=zv4H1TmXCsR6-OzFo%imypb}I0097JVsfzD{PAjFQiwbza>v;cU"
"u~WT0tt8SFHD7peEM;jZkISl|^8H06nn}2_pz}aV%hFBNB3&OJ3)s<T3uHM6O^|APXB0quxa@dbtNT{$-%dXwJwd!_{Kx+Khf;Jy"
"N44VQrkdB=MbB5KzzzjeI@fi7*%ii)$1Ujfqs3+zUpP|aL?M<|wuQK!KMQmSZ-7d+;P6<1VYFkqPBj)FOG8#dKWSk|%@C>>3#g#k"
"t0p}St5_KbL+!#iYe{zELvrQ(F6cx8Yu<v!1=4){DJ$1U3p^Omm0fQxz}xyPLsrs=u|5m(^~JHE6P)>gTDlOWk$HfU6%OTshywN@"
"5hfifeYD`gsp&&a!pji_l>SkWSgHcz{?2dlQBXd9()^*UNU60>Pqy!?DMZqKH2Rq6Z1S<0dJCPZtmVYxBFQU!UaJb&Y<(1LmZ|_>"
"mFKg@(Xc}Sw7G<a7Ur~W)Fi#WT-}J3w7R(k@&QS+v2xVpGGhzPC<<b^t;Q{&0@MY?kRd8}N?^MiQfNoroB*p)p^;)pna@aVsonzW"
"NLG&oTgfVnU9%LQ>j0w`L%pQhI>G~}#`sWFSipmDHKeM1t1@yJNpsPmn-uQAB1%e;kuL(*ER{|{4^qEwB;@qVNb#8ad>62p5<*F>"
"={kG4-vVkpb~GWgYwkLo)f&`#g||uXLM$wOMl+qqp8^APpT(>K>PPws&HPeuG{sivC9S7h&<O*(Rhf3(G2<3=nutPC*}O(+y#>~1"
"e3tZlNjcF8I4bBwj{b6-$i#@A4)W&o|J&7>B-pOvKy*WQV2tS&^Y_1vN}UJ<uO?11EHI6b0(>p<9go*+{VeU;vO2Wgma%_#rR6g~"
"!$#Sx;aYKeHaGz5NeO5>1YVJYHt<|a85SHdlwvCYZE>jyusEqc1e?jgd6D*{`e7Q?RiE-U01Kp@o3=LKl?p(Ens#TQ8Ps%Lz&cg$"
"oUk4T?dct0!;osZqAY{;M9pP~fjBivy9E*Dr*zz@UF)b`sVKlti3mO=0`nDpF~8H}0%!({HJxs%n=>x!0?L)8>@vy)U?P@}8IQ(c"
"5%%I{?WN0J4<QjXwJ{jOz&E@OX}MDII%Ms2h@6_!^Zx-#R*x+z##z~3L)83To(k0x<Sa}8;-l^IS%cWa3;pOmUwu&?mC<0Y@!QK4"
"*F$TPeCI^E@qX813-t;yMWoYB(C)LXVWAui`W&F+41IjKZq{770Caqx-;%PuuGdc`f%bg)DvC6yBH)z%?j?g4CIGB(a&a@fWa#Fm"
"Iy}7P(uJEwdjftp<*Lto(d4Jl714Z=RRNW!NDGw)^|9np>##80=P%<HFpi#4_1$#Vl(@d8vwrnKx~U+q88|t)UF(qP#f^f^?VE^o"
"0i@?8vCBw_>7`3bL_<GLQlAG<8RL?OCVO2r&kL)OKxb>ne62p4-tX3O9D69PS)sT;Xip$Q%VzTd>X!?Eh$vS&TRBoGr&|KN4&lYf"
">v<bMX93_%3H`QiB>*iqh4*8p=~-_jfzE=_%m98vr|eDS^Yb;80m*)lP)*x@3zEbdf?O{iJ${=A*9)i@kDkBHd;L;llj7zs4Cm81"
"i(B5*e2@Cy5(6>OLP+Fy5y#LKWzopN3`B~3v^a(KBhe^yB`KDK@|m6%OLQ$m0qA72WOX>T>m>o@+gXq(IWD|AXxfb*3Gf!dzyA_t"
"ZvEoT`<+AYN224FcYpNX?t^s!H6<*)PL}>A=Pe0D5aGSwAK|!4L=G+rtf{n757hS)6IM8^O^7MkCWo7Evf@vc0&6)FAfJsAjK^of"
"KM6pb&4bv7hvRxP-W&4(G8aKN%zRe@=EkPQbSG^w9c2_}Zs?OXx)SJ|>nm5#G5U}YkzNDyWC0i|S=5>%g})@u5kpmgVi9ei=W7F#"
"XwZ>BXOqeMpn9h;l53k0ujI*1($QL3m@XFlBrWbv=Y~EM83_eyjz5u(28m4cOTuK6n`ejLKm)yi4yrQX+BLHPIEz{vH;o$j{0=}7"
"ALCD?7ld2Hx&QX70ylrSKR&P2Avo(fJehsfemJfHHp|}xBIadLu%e*4q~l_V@e_?z_{aDYY4VK=AfNP<%_d%iYDW2HO`Z%jjSxwj"
"pBjjMbfEz7AbI2n9cjQ02X_+0Xl(ZR{dPX{)0vdkk6ost-E;pTdx?wcp_`yJf%ql&X0UK~b98BtsOdNiC4d3H7K810)>ph%66Lpv"
"E)o%8y6{!BB1a2|_`JnGFLxTTbpWWf89iGW(R^p2JXqf@w9wEQ`Q8iY*JHU^Qz8OEizk1}jiX&rs9ZF_5YQ5UUuTxi&A6Brf2P(t"
"!&5H={Axf06&peEQ~08&*Be-%2QZpIXBWw%|H2EOtBmT#=?DV>uxG`Kia#mg-T3NZ@SZ;%?y*=G(9bYv3xz^8fuddJr%wWGlX!>3"
"+b73+h~J6&jSINA<;MeXLn{Hq6mO~wD#@Ac^2knuYOr-^`vO%Nkj6l*$vVUx=BPqLlLs|5G2#s@rfLIZueoClz>c+oPl<R!Hmj$4"
"00Ub5xgMl@ZcvksxL3hR6F_X#8(@#tMDhFW?ctWdz@>Via0~kVOi93dw6e*fl{9%Jz*g>-z#L;{<X?uFC<Up|_a{`*sNzqgW1!>-"
"VSwg>8e0**Xxvv5utYlmY*BnnbdG!mI!~!d;Y8;`Vi)S&v;eHQRFcPb)pXd2D<o?CNjGn1(0|*t+ePEy*#c|I5{1%*B8mpsXj=*3"
"+U?a1%=GF=JD<u31}Jm`(Van@hbg{1a!DuN<!{N-5@?br2@DA4KfnML5Pd@@%V!&iin-V2;X9~+^^+$b9tJt|mR>!+3n&AUs-54a"
"GAOhr;EguZjc(?+4GPpFW>oH>(2Vnv84n*J#>?0qx%@WT6Nn(Cf0ubl;K`*Q;m`+;ZxeyfUR_~M_stN~4lBT5UuwCvJOGLJ0Gvjy"
"#}WuDVzF#Og3BLh;b;lK1{6zbOSJU+5n)tWbV7t#!Wc;vhBm5j;&yzY8liOd`$L3eB{LZEtY7YJkrrw_?VC&G7GwEs^Z?#xv`hNz"
"_q{RWO`117P{cV6XZ&}OS{f*q6X)h7aXhjp?eIPqo?Jk5&_u#Md;InWmlPLQJGJALKpgQ<6ggeK7x(Iy?sCTHda-MyjN`KfEW{+S"
"w!hsDm^A2o4}gKS2cn_t?vHnOkhzp3D9AQ>*uVI*SOYz`I|MA;iGcUp-gFtLKRey!=0`)(ytiM#Ukj&oOgCo$s%ga)JONO#h?-d@"
"8dP1=^4m_=0O>Epz62r=Pf>964Gd5LUpnBSr*ywm)|nda3dqFQ5|~iG-9Z4fWhQ{1o}xXvS)NN`{<cf~5|E#hClp|pDnpMGJnl7O"
"6P5_ZUi4+;PJjOoAl3wQ99RG&0eqX?+AK4@*hpZa&chO<+rI#jdF<A_ER9aFo<>9GdwZbAJ}R9S-l!l(p^_$_h5-++6`uio4NtMP"
"e1CEfQv@wSsh7!6cAL*`t8HruFyUb1NZ8P8um@F`$7+vayRMHDeN$p9feH1~7D0rfE)mDFOzWxab3EHR7Qn2>YESeO%~L1K*p9Q("
"0w6+-!su*3sDSm`sD=_=6;51HX*Td&)}d}oXVVwy2!d4<`Fxwf3VHyqSp+ns<Ki{p%zb`KbOX~$hepDsw7Da@xXyBgG~Wm+uH^<|"
"BAaaqn3uJz+t7Qk7j?Q?D<JBjDMmDy2x(pv-F&A@PIUuOT@fQf$YBhoDJ{+uov;=@6dF};;{s$5Rj91qC4rUVQBtX3O$5T!0T6`{"
"l|+cqIS)?9VrpuS%>ZJq$6jjKILZw6FKuCjd)Z}Z5@NC1muAbxg_66nM7v@}O|Ng++Y&dn1W!RsWiWS`FPa_(qEPYVh@x2tj;W}d"
"WnxR1FCu6WN3-w^;`DqOlu;;IK%_&p6<B=(<th~E$S3EiI;k?AbJgY|=WSFB<rlXkEmRV^8J^1_Ur3v_y$Q$|Y>91Q90Z1dn={sx"
"iqUQW30oLREX<5dP7*~AHZF-NA>|h!3-et-R9Aj~G8@QJUB>s@1*wcxw}tU+P?|DY0_KG-l<ZMm5di@*TWTC>i5VDMLi{x1!pl_I"
"Yzc^oyhIg96ZI*9*JjHxSpcw1IsvB;s?)S>B!D3@r^6lrC@g6Fi8N?Sz!LqE7;#Zs!ea3`rOg(AIh`feCTPnhCz?^Xlmuk9JW%+&"
"n3et*5`dosr`bZHrcvT%#Gxq)T3?6`%IA*`A?h@!rzw590#JX1VIZE0qGfJN5n1H3BaD2BSn<W*^x3$KV^9E8kQ?`Hi|ZZ(p!x5Y"
"K!l_(%l1@2%jWxLKN6EVF@e+{G2P^aMe=+Tv6(;wsNXZ&65lC96S7~Ea2Z&dgc0%n@50Pp2}B6pzm#VK6488Z?s$eqw|UM<qF-|k"
"-~$zK=8Gy8YdZpMF3+d{;vj{bm6BM9T@qAXZISd{2DOfhse&X{vJ0ixk%*|ce`)621r$&X)TeY@sw7B%$u69({{l-hu^vGAH0R=G"
"1nn#e#Tj!kXQiLgetT+Kf?6+T^8uK*%~fBf8;-MSVCF;yh%elVKXD`c36VmUIsZ3*TTBvVTPX*xQ{OOowPhkeL_qb>l&wiOhz}*y"
"RH0GHdAI{igRU2M@XZj@whMFElh6~0DvWDJMb(2lEYFu96MXrmXqN_Jz9`PWr7;F#2F^}F?E+R7>Y4GR<74h<7Ii;1>eLa_Q<yt_"
"<pf%CU{6jUO@#2|ioCgjsIJ(Bv|6ZDitdaKl54bzmUJgXosH-yMe+IzA8}ggoQ3izV;lgn(J!E#Eb<eV_mD<L?X<NQA^Ho!Vio+~"
"K#&?o?UBBrd15&P_av;Rg1lP2&@1i3sG&hq96Ut;O_sxvCSV-xEC5gv50oUhsHQVDXam%AQILR<5-J1J*S~ZHR<HL`sk*h$Dpk2T"
"j>Sba0AwwRvuXX%*rEwCj_$&;^<&io1cy;@6OS_^ZW{y;u0SC+LkYGzY=A2CV}nMjgJ_QcEQ0NahIJmJ6ik$#itf>$DIsE{n~Oeu"
"4)B-n^>=YG@b9C!|6PF4KY*Jr@h&B?0VF)wZ<;NaQTOz)4f^YfHzHoX4%n~0p+B%=Z^XoWBLx4e82uZFnxcgUN<15r6L_R+hz$XC"
"OKjlVg|g7x>F+$Hw0!J1K#9f`RZQu&B?_@rZ5^aRq-7n{V}-G$pm_jPz@xv^6<Z?4Jko0$1JdsUby|G`R+xVzqP6dPNeobc_xWux"
"NxadPw^H&2P=?3$*$T5%b^Ine@wN@T5xB&oA9w(amY(v|-&PVA+V*UK7+DkE==Ilw-PL2ZFz%Z-s$QQ1D4()aG+~@h7BEj1(&Y2p"
"U()*kRMQ$YtsnJ20Bvz=N!NI6?FUfv-KTwL*%H(mU|zsgF>Zpst~xgZ_?`oN1r*?mUZ;gFL%?%odG=Ebe9;!fHV_T{qAj0ls&rK5"
"n->uEXwL;iz9yCWqP2}eHBhbWET4Le?xY`Ey?}N)S?!|9?scBXQ&dKKvSJ1zd*j*4(#GzworO9fp|((-`czeKk?v7)7tkY1kD7M1"
"g>UH;agx(&;`|xTXD$9OHsJIg@=utbJQDmu-&mFm8|tqNXMQs19Aj@M$QWy{L7NOFQB-E;YRD@i>M1=KQU4JgI8>-c3!wh@-+%uD"
"72GQN"
)

# ---------------- hand data ----------------
def hand_mesh_data():
    verts, faces = json.loads(zlib.decompress(base64.b85decode(HAND_B85)))
    # Sew the hand back together (Adam 2026-12-20, seam along the
    # pinky edge): the source mesh carries 498 duplicate positions
    # (split UV/normal seams, 1052 boundary edges), and inflating the
    # shell along per-vertex normals pulled those duplicates apart
    # into a visible crack where top and palm normals diverge.
    # Weld duplicates by position and remap faces: one closed
    # manifold (1520 verts, 0 boundary edges), one normal per point,
    # so shell inflate / carve / smooth can never split it again.
    remap = {}; welded = []; index_of = []
    for v in verts:
        key = tuple(round(c, 5) for c in v)
        if key not in remap:
            remap[key] = len(welded); welded.append(tuple(v))
        index_of.append(remap[key])
    sewn = []
    for f in faces:
        g = tuple(index_of[i] for i in f)
        if len(set(g)) == len(g):
            sewn.append(g)
    return welded, sewn

def mesh_object(name, verts, faces, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    ob["weird_gauntlet"] = True
    return ob

def vertex_normals(verts, faces):
    n = [[0.0, 0.0, 0.0] for _ in verts]
    for f in faces:
        for i in range(1, len(f) - 1):
            a, b, c = (Vector(verts[f[0]]), Vector(verts[f[i]]),
                       Vector(verts[f[i + 1]]))
            fn = (b - a).cross(c - a)
            for j in (f[0], f[i], f[i + 1]):
                n[j][0] += fn.x; n[j][1] += fn.y; n[j][2] += fn.z
    out = []
    for x, y, z in n:
        l = math.sqrt(x*x + y*y + z*z) or 1.0
        out.append((x/l, y/l, z/l))
    return out

# ---------------- materials (shared BioForge recipes) ----------------
# Component -> recipe: hand=skin, shell=vein (wet sheen; its colour
# dial is the glow colour), cuff=bark (matte rootwood), scales=leaf,
# bone ribs/mounts=bone (satin). Bark colour is the shell/cuff base:
# Col is baked as FINAL colour (bark base -> dark rim -> vein core)
# riding a VertexColor node straight to Base Color, so glTF exports
# it as COLOR_0 (the old BarkBaseColor x Col-ratio multiply graph
# exported white base x near-neutral shade = grey shell in Godot,
# 2026-12-18). Bark/vein dials stay live: _mat_update recomputes
# Col from the vein_mask attribute, no rebuild.
# Recipes this add-on builds with. The Materials panel itself is
# unrestricted (dials exist for every embedded recipe, so folder
# overrides always have sliders); the smart present-in-scene filter
# narrows it to these once built.
RECIPES_USED = ("skin", "vein", "leaf", "bone", "bark")
BF_OWNER = "weird_gauntlet"

def _mat_update(self, context):
    """Materials accordion dials: live refresh, no rebuild."""
    bf_refresh_materials(self, BF_OWNER)
    # shell/cuff Col is baked final colour: recompute from vein_mask
    # so bark/vein colour dials stay live without a rebuild.
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or "vein_mask" not in ob.data.attributes:
            continue
        if not any(sl.material and sl.material.get("bf_owner") == BF_OWNER
                   and sl.material.get("bf_recipe") in ("vein", "bark")
                   for sl in ob.material_slots):
            continue
        mask = [d.value for d in ob.data.attributes["vein_mask"].data]
        _bake_vein_col(ob, self, mask)
    for mat in bpy.data.materials:
        if mat.get("bf_owner") != BF_OWNER or not mat.use_nodes:
            continue
        if mat.get("bf_recipe") in ("vein", "bark"):
            # constant dim emission colour (strength graph folds on
            # export; see vein_skin_mat)
            bsdf = next((n for n in mat.node_tree.nodes
                         if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                bsdf.inputs["Emission Color"].default_value = (
                    *(c * 0.10 for c in self.mat_vein_color[:3]), 1)
                bf_set_vbase(mat, tuple(self.mat_bark_color[:3]))
        if mat.get("bf_recipe") == "vein":
            # solid-view colour = bark base, not glow green
            mat.diffuse_color = (*self.mat_bark_color[:3], 1)
        if mat.get("bf_recipe") == "leaf":
            # scales keep their faint vein emission tint
            bsdf = next((n for n in mat.node_tree.nodes
                         if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None and not bsdf.inputs["Emission Color"].links:
                bsdf.inputs["Emission Color"].default_value = \
                    (*self.mat_vein_color[:3], 1)

def vein_skin_mat(p, name, recipe):
    """Veined shell/cuff material: Col normalized variation
    (final/bark, baked in apply_veins) x bark base colour, bark
    exporting as baseColorFactor for plain Godot 4.7. Constant dim
    emission (linked strength graph = white emissive in Blender
    5.3 exporter); pulse attributes export for feel_office."""
    m = bf_make_material(name, recipe, p, owner=BF_OWNER)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    for n in list(nt.nodes):
        if n not in (bsdf, out):
            nt.nodes.remove(n)   # drop last build's vein graph
    bsdf.location = (420, 0); out.location = (700, 0)
    if not bsdf.outputs["BSDF"].links:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    def N(t, x, y):
        n = nt.nodes.new(t); n.location = (x, y); return n
    def L(a, ao, b, bi): nt.links.new(a.outputs[ao], b.inputs[bi])
    # Col normalized variation x bark base (bf_wire_vertex_base):
    # bark exports as baseColorFactor, plain Godot 4.7 shows bark
    # instead of white (importer ignores COLOR_0 albedo).
    bf_wire_vertex_base(nt, bsdf, tuple(p.mat_bark_color[:3]))
    m["bf_vertex_color"] = True
    # Constant dim emission only: linked Emission Strength pulse
    # graph folds to emissiveFactor [1,1,1] in Blender 5.3 exporter.
    # vein_glow/pulse_phase attributes export for feel_office.
    m["bf_emission_dim"] = 0.10
    bsdf.inputs["Emission Color"].default_value = (
        *(c * 0.10 for c in p.mat_vein_color[:3]), 1)
    bsdf.inputs["Emission Strength"].default_value = \
        0.95 * p.blood_glow if p.vein_glow_on else 0.0
    nt.animation_data_clear()
    # recipe finish (roughness/subsurface/coat) from the dials
    _bf_apply(m, recipe, p)
    # _bf_apply writes recipe emission x dim; re-aim at the vein dial
    bsdf.inputs["Emission Color"].default_value = (
        *(c * 0.10 for c in p.mat_vein_color[:3]), 1)
    bf_set_vbase(m, tuple(p.mat_bark_color[:3]))
    m.diffuse_color = (*p.mat_bark_color[:3], 1)
    return m

def force_material_preview():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        space.shading.type = 'MATERIAL'
                        try: space.shading.color_type = 'MATERIAL'
                        except Exception: pass

def ensure_playing():
    try:
        if not bpy.context.screen.is_animation_playing:
            bpy.ops.screen.animation_play()
    except Exception:
        pass

# ---------------- vein network (plan view, x wrist->fingers -x) ----
MAINS = {
    "pinky":  [(0.56,-0.02),(0.25,-0.28),(-0.05,-0.50),(-0.38,-0.62),(-0.62,-0.67),(-0.74,-0.68)],
    "ring":   [(0.56,-0.01),(0.22,-0.16),(-0.12,-0.30),(-0.45,-0.37),(-0.72,-0.38),(-0.94,-0.38)],
    "middle": [(0.56,0.0),(0.20,-0.01),(-0.15,-0.02),(-0.50,-0.02),(-0.80,-0.02),(-1.04,-0.02)],
    "index":  [(0.56,0.02),(0.22,0.16),(-0.12,0.27),(-0.45,0.32),(-0.72,0.33),(-0.94,0.33)],
    "thumb":  [(0.52,0.06),(0.28,0.34),(0.02,0.55),(-0.20,0.70),(-0.34,0.80)],
    "valley1":[(0.56,-0.04),(0.22,-0.24),(-0.10,-0.44),(-0.34,-0.52)],
    "valley2":[(0.56,0.04),(0.22,0.10),(-0.10,0.15),(-0.34,0.16)],
}


def vein_segments(p):
    """Root-like veins: [(x1,y1,x2,y2,radius,phase)].

    Every vein is a wandering walk, not a straight polyline: heading
    random-walks with a per-vein curl bias, is gently attracted to its
    target (finger main / wrist fan), meanders on a sine, tapers
    non-linearly, and throws recursive side branches whose children
    wander harder. Phase = branch depth + distance travelled, so the
    pulse arrives at twig tips last.
    """
    rng = random.Random(p.seed)
    segs = []
    wander = max(0.0, p.vein_wander)

    def add_path(pts, r0, r1, depth, phase0):
        # taper: fat at root, fast thin-out, hair tip
        n = len(pts)
        for i in range(n - 1):
            t = i / max(1, n - 2)
            r = r1 + (r0 - r1) * (1.0 - t) ** 1.6
            ph = min(1.0, phase0 + 0.55 * t + 0.13 * depth)
            segs.append((pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], r, ph))

    def walk(x, y, ang, length, step=0.045, target=None, pull=0.10,
             curl=None, bounds=(-1.12, 1.95, -0.88, 0.98)):
        """Wandering root walk. Returns point list."""
        if curl is None:
            curl = rng.uniform(-0.55, 0.55) * wander
        phase = rng.uniform(0, 6.283)
        freq = rng.uniform(2.2, 4.6)
        pts = [(x, y)]; cx, cy, ca = x, y, ang
        n = max(2, int(length / step))
        for i in range(n):
            t = i / n
            # heading: random walk + curl bias + sine meander
            ca += (rng.uniform(-0.34, 0.34) * wander
                   + curl * 0.10
                   + math.sin(phase + t * freq * 3.14) * 0.16 * wander)
            if target is not None:
                want = math.atan2(target[1] - cy, target[0] - cx)
                d = (want - ca + math.pi) % (2 * math.pi) - math.pi
                ca += d * pull * (0.35 + 0.65 * t)  # commit late
            cx += math.cos(ca) * step; cy += math.sin(ca) * step
            if not (bounds[0] <= cx <= bounds[1] and bounds[2] <= cy <= bounds[3]):
                break
            pts.append((cx, cy))
        return pts, ca

    def branch(x, y, ang, rad, length, depth, phase0):
        """Recursive windy branch; children wander harder, taper thinner."""
        pts, end_ang = walk(x, y, ang, length,
                            step=0.04, curl=rng.uniform(-0.8, 0.8) * wander)
        if len(pts) < 3:
            return
        add_path(pts, rad, max(0.0035, rad * 0.22), depth, phase0)
        if depth >= p.branch_depth:
            return
        kids = rng.choice((1, 2, 2, 3)) if depth < 2 else rng.choice((1, 1, 2))
        for _ in range(kids):
            j = rng.randrange(len(pts) // 3, len(pts))
            side = rng.choice((-1, 1))
            branch(pts[j][0], pts[j][1],
                   end_ang + side * rng.uniform(0.5, 1.15),
                   rad * rng.uniform(0.5, 0.68),
                   length * rng.uniform(0.42, 0.66),
                   depth + 1, min(0.85, phase0 + 0.16))

    finger_names = ["pinky", "ring", "middle", "index", "thumb"]
    # ---- wrist trunks: Adam's count, squished bundle fanning out ----
    if p.vein_trunks:
        for k in range(p.trunk_count):
            name = finger_names[k % len(finger_names)]
            ty = MAINS[name][2][1] + rng.uniform(-0.05, 0.05)
            # start clustered at wrist centre, spread grows along walk
            y0 = (k - (p.trunk_count - 1) / 2) * 0.035
            pts, end_ang = walk(1.85, y0, math.pi + rng.uniform(-0.12, 0.12),
                                length=1.45, step=0.05,
                                target=(0.45, ty), pull=0.16)
            add_path(pts, 0.062, 0.026, 0, 0.0)
            # rootlets off the trunk while still on the cuff
            if p.vein_twigs:
                for _ in range(rng.choice((1, 2))):
                    j = rng.randrange(len(pts) // 4, max(len(pts)//4 + 1, len(pts) * 3 // 4))
                    branch(pts[j][0], pts[j][1],
                           end_ang + rng.choice((-1, 1)) * rng.uniform(0.6, 1.2),
                           0.024, rng.uniform(0.22, 0.4), 1, 0.18)
    # ---- finger mains: wandering walks along each finger ----
    mains_pts = []
    for name, ctrl in MAINS.items():
        pts = []
        for i in range(len(ctrl) - 1):
            seg_len = math.hypot(ctrl[i+1][0]-ctrl[i][0], ctrl[i+1][1]-ctrl[i][1])
            ang = math.atan2(ctrl[i+1][1]-ctrl[i][1], ctrl[i+1][0]-ctrl[i][0])
            sub, _ = walk(ctrl[i][0], ctrl[i][1], ang, seg_len * 1.04,
                          step=0.04, target=ctrl[i+1], pull=0.30,
                          bounds=(-1.15, 0.65, -0.9, 1.0))
            pts.extend(sub if i == 0 else sub[1:])
        mains_pts.append(pts)
        add_path(pts, 0.05, 0.011, 0, 0.22)
    # ---- twigs off mains, denser toward fingers ----
    if p.vein_twigs:
        for pts in mains_pts:
            for i in range(0, len(pts) - 1, 2):
                x, y = pts[i]
                if x > 0.58:
                    continue
                distal = max(0.0, min(1.0, (0.56 - x) / 1.5))
                if rng.random() > (0.10 + 0.38 * distal) * p.vein_density:
                    continue
                base = math.atan2(pts[i+1][1]-y, pts[i+1][0]-x)
                branch(x, y, base + rng.choice((-1, 1)) * rng.uniform(0.55, 1.2),
                       0.027, rng.uniform(0.2, 0.45), 1, 0.3 + 0.3 * distal)
    return segs

def _bake_vein_col(ob, p, mask):
    """Col = normalized variation: (bark -> rim -> vein core) /
    bark, from vein mask + dials; material multiplies Col x bark
    (exported baseColorFactor). Called at build and on dial moves."""
    import numpy as np
    me = ob.data
    mask = np.asarray(mask, dtype=np.float64)
    n = len(mask)
    bark = np.array(p.mat_bark_color[:3], dtype=np.float64)
    rim = bark * 0.30 + np.array(p.mat_vein_color[:3], dtype=np.float64) * 0.08
    core = np.array(p.mat_vein_color[:3], dtype=np.float64) * 0.55
    col = np.tile(bark, (n, 1))
    rim_m = np.clip(mask * 1.6, 0, 1)[:, None]
    col = col * (1 - rim_m) + rim * rim_m
    core_m = np.clip((mask - 0.55) / 0.45, 0, 1)[:, None] ** 1.5
    col = col * (1 - core_m) + core * core_m
    col = col / np.maximum(bark, 1e-6)[None]  # normalized variation
    rgba = np.hstack([col, np.ones((n, 1))]).astype(np.float32)
    if "Col" in me.attributes: me.attributes.remove(me.attributes["Col"])
    attr = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
    attr.data.foreach_set("color", rgba.reshape(-1))
    me.update()

def apply_veins(ob, p, segs):
    """Bake vein mask/glow/phase into attributes; carve channel."""
    import numpy as np
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
    no = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("normal", no); no = no.reshape(n, 3)
    mask = np.zeros(n); phase = np.zeros(n)
    if segs and p.vein_amount > 0:
        S = np.array(segs, dtype=np.float64)  # x1 y1 x2 y2 r phase
        P = co[:, :2]
        for s0 in range(0, len(S), 64):
            s = S[s0:s0+64]
            a = s[:, :2]; ab = s[:, 2:4] - a
            denom = np.maximum((ab * ab).sum(1), 1e-9)
            # (verts, segs) projection
            t = ((P[:, None, :] - a[None]) * ab[None]).sum(2) / denom[None]
            t = np.clip(t, 0, 1)
            proj = a[None] + t[:, :, None] * ab[None]
            d = np.sqrt(((P[:, None, :] - proj) ** 2).sum(2))
            r = s[None, :, 4]
            u = np.clip(1.0 - d / np.maximum(r * 1.25, 1e-6), 0, 1)
            m = u * u * (3.0 - 2.0 * u)  # smooth under-skin profile
            better = m > mask[:, None]
            if better.any():
                ph = np.broadcast_to(s[None, :, 5], m.shape)
                idx = np.argmax(np.where(better, m, -1), axis=1)
                rows = np.arange(n)
                upd = better[rows, idx]
                phase[upd] = ph[rows, idx][upd]
                mask = np.maximum(mask, m.max(1))
    if p.palm_bare:
        # Wide smoothstep, not a cliff: a hard side-on cutoff baked
        # a visible seam down the pinky side (Adam 2026-12-20).
        softness = max(float(getattr(p, "palm_fade_softness", 0.6)), 0.01)
        fade = np.clip((no[:, 2] - 0.02) / softness, 0, 1)
        mask = mask * (fade * fade * (3.0 - 2.0 * fade))
    mask = np.clip(mask * p.vein_amount, 0, 1)
    # carve channel + slight raised shoulder
    carve = (mask * 0.016 * p.vein_relief)
    co2 = co - no * carve[:, None]
    me.vertices.foreach_set("co", co2.reshape(-1).astype(np.float32))
    _bake_vein_col(ob, p, mask)
    for name, vals in (("vein_glow", np.clip((mask-0.55)/0.45, 0, 1) ** 1.5),
                       ("vein_mask", mask), ("pulse_phase", phase)):
        if name in me.attributes: me.attributes.remove(me.attributes[name])
        a = me.attributes.new(name, 'FLOAT', 'POINT')
        a.data.foreach_set("value", vals.astype(np.float32))
    me.update()
    return float(mask.max()) if n else 0.0

# ---------------- build ----------------
def cap_line(y):
    if y < -0.45: return -0.80
    if y < -0.15: return -1.04
    if y < 0.18: return -1.16
    return -1.06

def leaf_mesh():
    # pointed-oval leaf/scale, length 1 along +X, width 1, slight dome
    verts, faces = [], []
    rows = 7; cols = 5
    for i in range(rows):
        t = i / (rows - 1)
        w = math.sin(math.pi * min(1.0, t * 1.08)) ** 0.7 * 0.5
        for j in range(cols):
            s = j / (cols - 1) * 2 - 1
            verts.append((t - 0.5, s * w, 0.10 * (1 - s*s) * math.sin(math.pi*t)))
    for i in range(rows - 1):
        for j in range(cols - 1):
            a = i*cols+j; faces.append((a, a+1, a+cols+1, a+cols))
    return verts, faces



# ---------------- wrist profile: one hand-derived datum ----------------
# Adam's route: copy the original hand, modify the copy, add pieces to
# it. The shell already is that copy; v1.6 makes every added wrist
# piece read the SAME measured profile from the hand mesh, so wrist
# width is one piecewise datum instead of each part guessing (the old
# fixed cuff cone measured 0.99 x 0.86 against a 0.68 x 0.49 wrist).
def _smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)

def _hand_slice(verts, x, half=0.07):
    """Measured centre + radii of the hand at x (robust percentiles)."""
    pts = [v for v in verts if abs(v[0] - x) <= half]
    if len(pts) < 8:
        pts = sorted(verts, key=lambda v: abs(v[0] - x))[:24]
    out = []
    for axis in (1, 2):
        vals = sorted(v[axis] for v in pts)
        lo = vals[int(0.02 * (len(vals) - 1))]
        hi = vals[int(0.98 * (len(vals) - 1))]
        out.append(((lo + hi) / 2, max(0.05, (hi - lo) / 2)))
    return out[0][0], out[1][0], out[0][1], out[1][1]  # cy, cz, ry, rz

def wrist_profile(p, verts, x):
    """Outer wrist/forearm profile at x: hand slice + shell room.

    Inside the hand's span this follows the measured taper; past the
    hand it eases toward the cuff-flare slider (forearm, not a log).
    Returns (cy, cz, ry, rz) in model units.
    """
    cy, cz, ry, rz = _hand_slice(verts, min(x, 1.12))
    if x > 1.12:
        t = _smooth01((x - 1.12) / max(0.25, p.cuff_length))
        grow = 1.0 + (p.cuff_flare - 1.0) * t
        ry *= grow; rz *= grow
    ry = (ry + p.shell_inflate + p.cuff_padding) * p.wrist_width
    rz = (rz + p.shell_inflate * 0.75 + p.cuff_padding) * p.wrist_thickness
    return cy, cz, ry, rz

def _wrist_shaped(p, verts, point):
    """Blend a copied-hand vertex toward the wrist sliders.

    Palm/fingers (x <= 0.35) stay exactly the original hand; the
    wrist end takes wrist_width / wrist_thickness around the hand's
    own measured centre, so shell and inner hand stay fitted.
    """
    x, y, z = point
    blend = _smooth01((x - 0.35) / 0.45)
    if blend <= 0:
        return point
    cy, cz, _, _ = _hand_slice(verts, min(x, 1.12))
    wy = 1.0 + (p.wrist_width - 1.0) * blend
    wz = 1.0 + (p.wrist_thickness - 1.0) * blend
    return (x, cy + (y - cy) * wy, cz + (z - cz) * wz)

def hollow_cuff(p, verts, cuff_mat):
    """Lofted open cuff following wrist_profile, inner wall + rim."""
    x0, x1 = 0.68, 0.82 + p.cuff_length
    rings, segs = 30, 48
    wall = 0.035
    outer, inner = [], []
    for i in range(rings):
        t = i / (rings - 1)
        x = x0 + (x1 - x0) * t
        cy, cz, ry, rz = wrist_profile(p, verts, x)
        # slight organic unevenness, deterministic from the seed
        wob = 1.0 + 0.012 * math.sin(t * 17.0 + p.seed % 13)
        for k in range(segs):
            a = 2 * math.pi * k / segs
            outer.append((x, cy + math.cos(a) * ry * wob,
                             cz + math.sin(a) * rz * wob))
            inner.append((x, cy + math.cos(a) * max(0.03, ry - wall),
                             cz + math.sin(a) * max(0.03, rz - wall)))
    verts_out = outer + inner
    faces = []
    def O(i, k): return i * segs + (k % segs)
    def I(i, k): return rings * segs + i * segs + (k % segs)
    for i in range(rings - 1):
        for k in range(segs):
            faces.append((O(i,k), O(i,k+1), O(i+1,k+1), O(i+1,k)))
            faces.append((I(i,k), I(i+1,k), I(i+1,k+1), I(i,k+1)))
    for k in range(segs):  # forearm rim + tucked start rim: truly hollow
        faces.append((O(rings-1,k), I(rings-1,k), I(rings-1,k+1), O(rings-1,k+1)))
        faces.append((O(0,k), O(0,k+1), I(0,k+1), I(0,k)))
    cuff = mesh_object("GauntletCuff", verts_out, faces, cuff_mat)
    cuff["weird_gauntlet"] = True
    bf_tag_object(cuff, "bark", owner=BF_OWNER, component="cuff")
    for pol in cuff.data.polygons:
        pol.use_smooth = True
    return cuff

# ---------------- bone ribs: surface-following arcs ----------------
# v1.2: ribs used to be full tilted tori at fixed oval size; the wrist
# cross-section changes under them, so they speared through shell/hand.
# Now each rib samples the actual shell+cuff surface in its x-slice,
# builds an oval arc over the back of the wrist offset outward by
# rib_lift + tube radius, tapers, and tucks its ends into anchored
# mounts at the sides. No full torus, nothing through the wrist.
def _surface_profile(objs, x, centre, radii, bins=64, half=0.10):
    """Max normalised radius per angle bin from real surface verts."""
    prof = [0.0] * bins
    for ob in objs:
        mw = ob.matrix_world
        for v in ob.data.vertices:
            w = mw @ v.co
            if abs(w.x - x) > half:
                continue
            dy = (w.y - centre[0]) / radii[0]
            dz = (w.z - centre[1]) / radii[1]
            r = math.hypot(dy, dz)
            if r < 0.05:
                continue
            b = int((math.atan2(dz, dy) % (2 * math.pi)) / (2 * math.pi) * bins) % bins
            if r > prof[b]:
                prof[b] = r
    # fill empty bins from neighbours, then circular-smooth
    known = [i for i, r in enumerate(prof) if r > 0]
    if not known:
        return [1.0] * bins
    for i in range(bins):
        if prof[i] == 0:
            prof[i] = prof[min(known, key=lambda k: min(abs(k-i), bins-abs(k-i)))]
    for _ in range(2):
        prof = [(prof[i-1] + 2*prof[i] + prof[(i+1) % bins]) / 4 for i in range(bins)]
    return prof

def _prof_at(prof, a):
    bins = len(prof)
    t = (a % (2 * math.pi)) / (2 * math.pi) * bins
    i, f = int(t) % bins, t - int(t)
    return prof[i] * (1-f) + prof[(i+1) % bins] * f

def bone_rib_arc(p, objs, i, bone_mat, hand_verts):
    """One tapered arc rib hugging the surface; returns (rib, mounts).

    Centre/radii come from the same hand-derived wrist_profile as the
    cuff and scales -- one datum for every wrist piece.
    """
    x = 0.60 + i * 0.17
    cy, cz, ry, rz = wrist_profile(p, hand_verts, x)
    prof = _surface_profile(objs, x, (cy, cz), (ry, rz))
    tube = 0.035 * p.rib_size
    a0, a1 = math.radians(-8), math.radians(188)   # over the back, ends at sides
    steps, sides = 56, 10
    centres, radii = [], []
    for s_i in range(steps + 1):
        t = s_i / steps
        a = a0 + (a1 - a0) * t
        # taper + tuck: ends thin out and dive to the surface (anchored)
        end = min(t, 1 - t)
        taper = 0.28 + 0.72 * min(1.0, end / 0.14) ** 0.7
        tuck = min(1.0, end / 0.10)          # 0 at tip -> 1 along arc
        lift = p.rib_lift * tuck + tube * 0.80 * taper
        R = _prof_at(prof, a) + lift
        # slight diagonal sweep so ribs read lashed, not machined
        cx = x + 0.045 * math.sin(a - math.pi/2) * (1 if i % 2 == 0 else -1)
        centres.append(Vector((cx, cy + ry * R * math.cos(a),
                                   cz + rz * R * math.sin(a))))
        radii.append(tube * taper)
    verts, faces = [], []
    for s_i, (c, tr) in enumerate(zip(centres, radii)):
        t = s_i / steps
        a = a0 + (a1 - a0) * t
        tan = (centres[min(s_i+1, steps)] - centres[max(s_i-1, 0)]).normalized()
        nrm = Vector((0, math.cos(a)/ry, math.sin(a)/rz)).normalized()
        binm = tan.cross(nrm).normalized()
        nrm = binm.cross(tan).normalized()
        for k in range(sides):
            th = 2 * math.pi * k / sides
            off = nrm * (math.cos(th) * tr) + binm * (math.sin(th) * tr)
            verts.append(tuple(c + off))
    for s_i in range(steps):
        for k in range(sides):
            a_ = s_i*sides + k; b_ = s_i*sides + (k+1) % sides
            faces.append((a_, b_, b_+sides, a_+sides))
    # end caps
    for end_i, flip in ((0, True), (steps, False)):
        ci = len(verts); verts.append(tuple(centres[end_i]))
        ring = [end_i*sides + k for k in range(sides)]
        for k in range(sides):
            tri = (ci, ring[k], ring[(k+1) % sides])
            faces.append(tri[::-1] if flip else tri)
    rib = mesh_object(f"BoneRib_{i}", verts, faces, bone_mat)
    bf_tag_object(rib, "bone", owner=BF_OWNER, component="rib")
    # anchored mounts: flattened bone pads where ends tuck in, plus
    # knobs ON the arc (were fixed coords floating/embedded before)
    mounts = []
    for j, a in enumerate((a0, a1, math.radians(52), math.radians(128))):
        R = _prof_at(prof, a) + (0.012 if j < 2 else p.rib_lift + tube*0.8)
        loc = (x, cy + ry*R*math.cos(a), cz + rz*R*math.sin(a))
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=14, ring_count=10,
            radius=(0.062 if j < 2 else 0.052) * p.rib_size, location=loc)
        m = bpy.context.active_object
        m.name = f"BoneMount_{i}_{j}" if j < 2 else f"BoneKnob_{i}_{j-2}"
        m["weird_gauntlet"] = True
        bf_tag_object(m, "bone", owner=BF_OWNER,
                      component="mount" if j < 2 else "knob")
        m.scale = (1.55, 0.72, 0.45)
        m.rotation_euler = (a - math.pi/2, 0, 0)
        bpy.ops.object.transform_apply(scale=True)
        m.data.materials.append(bone_mat)
        mounts.append(m)
    return rib, mounts

class _GeneratedPieces:
    """Minimal collection shim for bf_tag_collection: the gauntlet
    builds into the scene collection (no dedicated collection), so
    the safety net is handed ONLY the flagged generated pieces --
    tagging the whole scene collection would stamp the user's own
    objects (factory Cube/Light/Camera included)."""
    def __init__(self, objects):
        self.objects = objects

def tag_generated_safety_net():
    """Safety net (v1.5): tag any flagged generated piece a builder
    forgot, from its material's recipe (empties/lights/cameras
    become reference/hard). Returns names newly tagged -- normally
    []. User objects (no weird_gauntlet flag) are never touched."""
    pieces = [o for o in bpy.data.objects if o.get("weird_gauntlet")]
    return bf_tag_collection(_GeneratedPieces(pieces), owner=BF_OWNER)

def build(p):
    for ob in list(bpy.data.objects):
        if ob.get("weird_gauntlet"):
            bpy.data.objects.remove(ob, do_unlink=True)
    skin_mat = bf_make_material("GauntletHandSkin", "skin", p, owner=BF_OWNER)
    shell_mat = vein_skin_mat(p, "GauntletSkinVeins", "vein")
    cuff_mat = vein_skin_mat(p, "GauntletCuffBark", "bark")
    scale_mat = bf_make_material("GauntletScales", "leaf", p, owner=BF_OWNER)
    # scales keep a faint vein emission (leaf recipe has none; the
    # refresh path leaves emission alone for emission-free recipes)
    _sbsdf = next(n for n in scale_mat.node_tree.nodes
                  if n.type == "BSDF_PRINCIPLED")
    _sbsdf.inputs["Emission Color"].default_value = (*p.mat_vein_color[:3], 1)
    _sbsdf.inputs["Emission Strength"].default_value = 0.06 * p.blood_glow
    bone_mat = bf_make_material("GauntletBone", "bone", p, owner=BF_OWNER)
    verts, faces = hand_mesh_data()
    # Inner hand is the original, wrist-shaped by the same sliders so
    # it stays fitted inside the shell copy below.
    hand = mesh_object("InnerHand",
                       [_wrist_shaped(p, verts, v) for v in verts],
                       faces, skin_mat)
    bf_tag_object(hand, "skin", owner=BF_OWNER, component="hand")
    hand.hide_viewport = hand.hide_render = not p.show_hand
    # shell: inflate along normals, chunk on back of hand
    normals = vertex_normals(verts, faces)
    sverts = []
    for (x, y, z), (nx, ny, nz) in zip(verts, normals):
        d = p.shell_inflate
        if nz > 0.3 and -0.4 < x < 1.0:
            d += p.shell_chunk * nz
        sverts.append(_wrist_shaped(p, verts,
                                    (x + nx*d, y + ny*d, z + nz*d)))
    shell = mesh_object("GauntletShell", sverts, faces, shell_mat)
    bf_tag_object(shell, "vein", owner=BF_OWNER, component="shell")
    bpy.context.view_layer.objects.active = shell
    shell.select_set(True)
    sm = shell.modifiers.new("smooth", 'LAPLACIANSMOOTH')
    sm.iterations = 6; sm.lambda_factor = 0.35; sm.use_volume_preserve = True
    bpy.ops.object.modifier_apply(modifier=sm.name)
    # finger cutoff: higher = more fingertip showing
    shift = (p.finger_cutoff - 0.35) * 0.75
    bm = bmesh.new(); bm.from_mesh(shell.data)
    thumb_tip = Vector((-0.55, 0.92, 0.1))
    doomed = [v for v in bm.verts
              if (v.co.y < 0.55 and v.co.x < cap_line(v.co.y) + shift)
              or (v.co.y > 0.55 and (v.co - thumb_tip).length < 0.34 - shift*0.5
                  and v.co.x < -0.15)]
    bmesh.ops.delete(bm, geom=list(set(doomed)), context='VERTS')
    bm.to_mesh(shell.data); bm.free()
    sub = shell.modifiers.new("sub", 'SUBSURF')
    sub.subdivision_type = 'SIMPLE'; sub.levels = 2  # vein attribute resolution
    bpy.ops.object.modifier_apply(modifier=sub.name)
    sol = shell.modifiers.new("rim", 'SOLIDIFY')
    sol.thickness = 0.02; sol.offset = -1.0
    bpy.ops.object.modifier_apply(modifier=sol.name)
    shell.select_set(False)
    # cuff: hollow loft on the hand-derived wrist profile (v1.6) --
    # no fixed cone, open at the forearm end like direction C.
    cuff = hollow_cuff(p, verts, cuff_mat)
    # veins in material on shell + cuff
    segs = vein_segments(p)
    apply_veins(shell, p, segs)
    apply_veins(cuff, p, segs)
    # leaf scales on cuff
    lv, lf = leaf_mesh()
    for row in range(p.scale_rows):
        x = 1.02 + row * (0.26 - 0.13 * p.scale_overlap)
        for k in range(p.scale_count):
            ang = math.radians(-75 + 150 * (k / max(1, p.scale_count - 1))
                               + (12 if row % 2 else 0))
            cy, cz, ry, rz = wrist_profile(p, verts, x)
            y = cy + math.sin(ang) * (ry + 0.01)
            z = cz + math.cos(ang) * (rz + 0.01)
            sc = mesh_object(f"Scale_{row}_{k}", lv, lf, scale_mat)
            bf_tag_object(sc, "leaf", owner=BF_OWNER, component="scale")
            sc.location = (x, y, z)
            sc.scale = (p.scale_length, p.scale_width, p.scale_length)
            sc.rotation_euler = (ang, math.radians(-8 - 35 * p.scale_curl), 0)
    # bone wrist ribs: surface-following arcs (v1.2, no wrist spearing)
    for i in range(p.rib_count):
        bone_rib_arc(p, (shell, cuff), i, bone_mat, verts)
    # Last word on vein emission: later material creation can
    # refresh the shell back to the vein recipe's green glow
    # (2026-12-20 amber poke arrived green-washed). The dial
    # the player/preset chose wins, at Blood glow strength.
    for mat in (shell_mat, cuff_mat):
        bsdf = next((n for n in mat.node_tree.nodes
                     if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Emission Color"].default_value = (
                *(c * 0.10 for c in p.mat_vein_color[:3]), 1)
            bsdf.inputs["Emission Strength"].default_value = \
                0.95 * p.blood_glow if p.vein_glow_on else 0.0
    tag_generated_safety_net()
    force_material_preview()
    ensure_playing()
    return shell

# ---------------- properties / UI ----------------
_timer = [None]
def schedule_rebuild(self, context):
    if _timer[0] is not None:
        try: bpy.app.timers.unregister(_timer[0])
        except Exception: pass
    def cb():
        _timer[0] = None
        build(context.scene.weird_gauntlet)
        return None
    _timer[0] = cb
    bpy.app.timers.register(cb, first_interval=0.35)

def on_hand_toggle(self, context):
    hand = bpy.data.objects.get("InnerHand")
    if hand:
        hand.hide_viewport = hand.hide_render = not self.show_hand
    else:
        schedule_rebuild(self, context)

F = bpy.props.FloatProperty; I = bpy.props.IntProperty
B = bpy.props.BoolProperty; C = bpy.props.FloatVectorProperty
_OWN_PROPS = {
    "show_hand": B(name="Show hand", default=True, update=on_hand_toggle),
    "finger_cutoff": F(name="Finger cutoff (tip showing)", default=0.35,
                         min=0.0, max=1.0, update=schedule_rebuild),
    "shell_inflate": F(name="Shell inflate", default=0.075, min=0.01, max=0.22,
                         update=schedule_rebuild),
    "shell_chunk": F(name="Back-of-hand chunk", default=0.05, min=0.0, max=0.22,
                       update=schedule_rebuild),
    "cuff_length": F(name="Cuff length", default=1.05, min=0.4, max=2.0,
                       update=schedule_rebuild),
    "wrist_width": F(name="Wrist width", default=1.0, min=0.65, max=1.35,
                       description="Piecewide wrist width vs the original hand; shell, cuff, scales and ribs all follow",
                       update=schedule_rebuild),
    "wrist_thickness": F(name="Wrist thickness", default=1.0, min=0.65, max=1.35,
                       description="Piecewide wrist thickness (back-to-palm) vs the original hand",
                       update=schedule_rebuild),
    "cuff_padding": F(name="Cuff padding", default=0.025, min=0.0, max=0.12,
                       description="Room between wrist profile and cuff wall",
                       update=schedule_rebuild),
    "cuff_flare": F(name="Cuff flare (forearm)", default=1.08, min=0.8, max=1.45,
                       description="How much the open cuff end widens past the wrist",
                       update=schedule_rebuild),
    "vein_trunks": B(name="Wrist trunk bundle", default=True, update=schedule_rebuild),
    "vein_twigs": B(name="Branching twigs", default=True, update=schedule_rebuild),
    "vein_glow_on": B(name="Vein glow", default=True, update=schedule_rebuild),
    "vein_pulse": B(name="Pulse by branch depth", default=True, update=schedule_rebuild),
    "palm_bare": B(name="Palm bare", default=True, update=schedule_rebuild),
    "palm_fade_softness": F(name="Palm fade softness", default=0.6,
                        min=0.05, max=1.2,
                        description="How gradually veins fade toward the palm; wider removes the pinky seam",
                        update=schedule_rebuild),
    "vein_amount": F(name="Vein amount", default=0.85, min=0.0, max=2.0,
                       update=schedule_rebuild),
    "vein_density": F(name="Twig density", default=1.0, min=0.1, max=2.5,
                        update=schedule_rebuild),
    "vein_relief": F(name="Channel relief", default=1.0, min=0.0, max=2.5,
                       update=schedule_rebuild),
    "branch_depth": I(name="Branch depth", default=3, min=1, max=5,
                        update=schedule_rebuild),
    "trunk_count": I(name="Veins from wrist", default=7, min=1, max=16,
                       description="How many root-like trunk veins emerge from the wrist",
                       update=schedule_rebuild),
    "vein_wander": F(name="Vein wander (windy)", default=1.0, min=0.0, max=2.5,
                       description="How much veins meander like roots / real veins",
                       update=schedule_rebuild),
    "blood_glow": F(name="Blood glow", default=1.2, min=0.0, max=3.0,
                      update=schedule_rebuild),
    "pulse_speed": F(name="Pulse speed", default=1.1, min=0.0, max=4.0,
                       update=schedule_rebuild),
    "seed": I(name="Seed", default=20261216, min=0, max=99999999,
                update=schedule_rebuild),
    "scale_count": I(name="Scales per row", default=7, min=3, max=16,
                       update=schedule_rebuild),
    "scale_rows": I(name="Scale rows", default=4, min=1, max=9,
                      update=schedule_rebuild),
    "scale_width": F(name="Scale width", default=0.30, min=0.08, max=0.7,
                       update=schedule_rebuild),
    "scale_length": F(name="Scale length", default=0.42, min=0.12, max=0.9,
                        update=schedule_rebuild),
    "scale_overlap": F(name="Scale overlap", default=0.5, min=0.0, max=1.0,
                         update=schedule_rebuild),
    "scale_curl": F(name="Scale curl", default=0.35, min=0.0, max=1.0,
                      update=schedule_rebuild),
    "rib_count": I(name="Bone ribs", default=4, min=0, max=8,
                     update=schedule_rebuild),
    "rib_size": F(name="Rib size", default=1.0, min=0.4, max=2.2,
                    update=schedule_rebuild),
    "rib_lift": F(name="Rib lift", default=0.015, min=-0.02, max=0.12,
                    description="How far bone ribs hover off the shell surface",
                    update=schedule_rebuild),
}

class WeirdGauntletProps(bpy.types.PropertyGroup):
    # own dials + shared BioForge material dials (Materials panel).
    # No recipe list: dials for every embedded recipe, so a folder
    # override of any recipe always has sliders.
    __annotations__ = {**_OWN_PROPS,
                       **bf_material_annotations(update=_mat_update)}

class WeirdGauntletPreferences(bpy.types.AddonPreferences):
    # bl_idname must be the module name for Blender to attach these
    # preferences to this add-on (materials folder picker lives here,
    # and is mirrored in the Materials accordion).
    bl_idname = __name__
    __annotations__ = {**bf_preference_annotations()}
    def draw(self, context):
        bf_draw_preferences(self.layout, self)

class WEIRDGAUNTLET_OT_build(bpy.types.Operator):
    bl_idname = "weird_gauntlet.build"; bl_label = "Build Weird Gauntlet"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        build(context.scene.weird_gauntlet)
        self.report({'INFO'}, "Gauntlet grown — pulse plays with timeline")
        return {'FINISHED'}

class WEIRDGAUNTLET_OT_play(bpy.types.Operator):
    bl_idname = "weird_gauntlet.play_pulse"; bl_label = "Play / Pause Pulse"
    def execute(self, context):
        try: bpy.ops.screen.animation_play()
        except Exception: pass
        return {'FINISHED'}

class _Panel(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'
    bl_category = "Weird Gauntlet"
    def props(self, context): return context.scene.weird_gauntlet
    def draw_props(self, layout, p, keys):
        for k in keys: layout.prop(p, k)

class WEIRDGAUNTLET_PT_main(_Panel):
    bl_idname = "WEIRDGAUNTLET_PT_main"; bl_label = "Weird Gauntlet"
    def draw(self, context):
        self.layout.operator("weird_gauntlet.build", icon='HAND')
        self.layout.label(text="Hand: J-Toastie, CC-BY 3.0", icon='INFO')

class WEIRDGAUNTLET_PT_hand(_Panel):
    bl_idname = "WEIRDGAUNTLET_PT_hand"; bl_label = "Hand + Shell"
    bl_parent_id = "WEIRDGAUNTLET_PT_main"
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("show_hand", "finger_cutoff", "shell_inflate",
                         "shell_chunk", "cuff_length", "wrist_width",
                         "wrist_thickness", "cuff_padding", "cuff_flare"))

class WEIRDGAUNTLET_PT_veins(_Panel):
    bl_idname = "WEIRDGAUNTLET_PT_veins"; bl_label = "Veins + Pulse"
    bl_parent_id = "WEIRDGAUNTLET_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        p = self.props(context)
        self.draw_props(self.layout, p,
                        ("trunk_count", "vein_wander", "vein_trunks",
                         "vein_twigs", "vein_glow_on", "vein_pulse",
                         "palm_bare", "palm_fade_softness", "vein_amount", "vein_density",
                         "vein_relief", "branch_depth", "blood_glow",
                         "pulse_speed", "seed"))
        self.layout.operator("weird_gauntlet.play_pulse", icon='PLAY')

class WEIRDGAUNTLET_PT_scales(_Panel):
    bl_idname = "WEIRDGAUNTLET_PT_scales"; bl_label = "Scales (leaves)"
    bl_parent_id = "WEIRDGAUNTLET_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("scale_count", "scale_rows", "scale_width",
                         "scale_length", "scale_overlap", "scale_curl"))

class WEIRDGAUNTLET_PT_bone(_Panel):
    bl_idname = "WEIRDGAUNTLET_PT_bone"; bl_label = "Bone Ribs"
    bl_parent_id = "WEIRDGAUNTLET_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("rib_count", "rib_size", "rib_lift"))

class WEIRDGAUNTLET_PT_materials(_Panel):
    bl_idname = "WEIRDGAUNTLET_PT_materials"; bl_label = "Materials"
    bl_parent_id = "WEIRDGAUNTLET_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        # shared BioForge accordion (runtime v2): folder picker +
        # Reload, smart present-only filter. Built pieces are
        # skin=hand, vein=shell sheen/glow, leaf=scales, bone=ribs,
        # bark=cuff + shell base colour.
        bf_draw_materials(self.layout, self.props(context),
                          owner=BF_OWNER, context=context)

CLASSES = (WeirdGauntletProps, WeirdGauntletPreferences,
           WEIRDGAUNTLET_OT_build, WEIRDGAUNTLET_OT_play,
           WEIRDGAUNTLET_PT_main, WEIRDGAUNTLET_PT_hand,
           WEIRDGAUNTLET_PT_veins, WEIRDGAUNTLET_PT_scales,
           WEIRDGAUNTLET_PT_bone, WEIRDGAUNTLET_PT_materials,
           bf_make_reload_operator(BF_OWNER, "weird_gauntlet"))

def menu_fn(self, context):
    self.layout.operator("weird_gauntlet.build", icon='HAND')

def register():
    bf_configure(owner=BF_OWNER, module=__name__, scene_attr="weird_gauntlet")
    for c in CLASSES: bpy.utils.register_class(c)
    bpy.types.Scene.weird_gauntlet = bpy.props.PointerProperty(
        type=WeirdGauntletProps)
    bpy.types.VIEW3D_MT_mesh_add.append(menu_fn)

def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(menu_fn)
    del bpy.types.Scene.weird_gauntlet
    for c in reversed(CLASSES): bpy.utils.unregister_class(c)

if __name__ == "__main__":
    try: register()
    except Exception: pass
    build(bpy.context.scene.weird_gauntlet)
