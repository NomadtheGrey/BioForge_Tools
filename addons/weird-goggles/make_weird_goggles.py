# BioForge Weird Goggles -- Blender addon v0.1.0 (proof)
# Adam keeper 2026-12-20: A starter -> B loupe upgrade. A = classic
# round twin cups, amber resin lenses, bark/bone/vine, one raised
# flip-down loupe. B growth = asymmetric bigger right lens + stacked
# flip loupes on a bone hinge arm (the KNOW ladder: recipe-grown lens
# upgrades have somewhere to live). Piecewise on purpose: each of the
# 7 pieces builds alone in its own collection, plain-word accordion
# sliders per piece, shared datums (eye centres, lens radii, front
# plane, hinge axis) driven by master Face width. Piece sliders tune
# look, never break mating. True wearable scale in metres: face width
# ~0.15 m across the cups, strap wraps the head behind (+Y);
# front faces -Y (Blender/bench convention, lenses to camera).
# Export-safe materials (a44b595 pattern): Col = normalized variation
# x constant base colour, constant dim emission only. No sample guy.
# Numbers DRAFT until Adam pin. Collision not included: not game-ready.
import bpy
import math
import random
from bpy.props import BoolProperty, FloatProperty, IntProperty, StringProperty
from bpy_extras.io_utils import ExportHelper

bl_info = {
    "name": "BioForge Weird Goggles",
    "author": "BioForge Tools",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > Weird Goggles",
    "description": "Piecewise grown goggles: bark cups, amber resin "
                   "lenses, bone bridge, vine strap, lashings, glow "
                   "trim, flip-loupe stack (KNOW ladder). Plain-word "
                   "sliders per piece.",
    "category": "Add Mesh",
}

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

BF_OWNER = "weird_goggles"
GOGGLES_VERSION = "0.1.2"

# piece key -> (collection, component, feels, recipe, material name)
PIECES = {
    "cups": ("Goggles_Cups", "eye_cup", ("barky", "hard"),
             "bark", "Goggles_CupBark"),
    "lenses": ("Goggles_Lenses", "lens", ("glossy", "glow"),
               "resin", "Goggles_LensResin"),
    "bridge": ("Goggles_Bridge", "bridge", ("hard",),
               "bone", "Goggles_BridgeBone"),
    "strap": ("Goggles_Strap", "strap", ("sinewy", "soft"),
              "vine", "Goggles_StrapVine"),
    "lashings": ("Goggles_Lashings", "lashing", ("sinewy",),
                 "vine", "Goggles_Lashing"),
    "trim": ("Goggles_GlowTrim", "glow_trim", ("glow", "glorpy"),
             "vein", "Goggles_GlowTrim"),
    "loupe": ("Goggles_Loupe", "loupe_arm", ("hard",),
              "bone", "Goggles_LoupeBone"),
}
PIECE_ORDER = tuple(PIECES)
# Exploded view: each piece steps away from the face along its own
# honest direction (lenses forward, strap back, bridge up...).
EXPLODE_STEP = {
    "cups": (0.0, -0.02, 0.0), "lenses": (0.0, -0.07, 0.0),
    "bridge": (0.0, -0.03, 0.045), "strap": (0.0, 0.06, 0.0),
    "lashings": (0.0, 0.02, -0.04), "trim": (0.0, -0.11, 0.0),
    "loupe": (0.05, -0.05, 0.06),
}

_building = False


def datums(p):
    """Shared mating datums, metres. Front of the goggles faces -Y
    (bench camera side), strap wraps behind at +Y, eye centres X, z=0.
    Master Face width drives everything; Right lens bigger is the
    B-direction asymmetry (1.0 = A starter, symmetric)."""
    fw = p.face_width
    lens_r = fw * 0.185 * p.lens_size
    return {
        "fw": fw,
        "eye_x": fw * 0.235,
        "lens_r": lens_r,
        "lens_r_r": lens_r * p.right_lens_bigger,
        "front_y": -0.020,
        "cup_back_y": -0.020 + p.cup_depth,
    }


def _side_r(d, side):
    return d["lens_r_r"] if side > 0 else d["lens_r"]


# ---------------------------------------------------------------- geometry
def _mesh_obj(name, verts, faces, coll, parent, mat, piece, shade=None,
              component=None, feel=None, recipe=None):
    """Mesh from verts/faces with normalized-variation Col vertex
    colours (final = base colour x Col; see bf_wire_vertex_base)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    col = me.color_attributes.new(name="Col", type='FLOAT_COLOR',
                                  domain='POINT')
    for i, v in enumerate(verts):
        f = shade(v, i) if shade else 1.0
        if isinstance(f, (tuple, list)):
            col.data[i].color = (f[0], f[1], f[2], 1.0)
        else:
            col.data[i].color = (f, f, f, 1.0)
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    obj.parent = parent
    if mat is not None:
        me.materials.append(mat)
    _tag(obj, piece, component, feel, recipe)
    return obj


def _tag(obj, piece, component=None, feel=None, recipe=None):
    _coll, comp, feels, rec, _mat = PIECES[piece]
    bf_tag_object(obj, recipe or rec, owner=BF_OWNER,
                  component=component or comp, feel=feel or feels[0])
    obj["bf_feels"] = ",".join(feels)
    obj["bf_piece"] = piece
    obj["weird_goggles"] = True
    return obj


def _empty(name, coll, parent, piece, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = 0.02
    coll.objects.link(obj)
    obj.parent = parent
    obj.location = location
    _tag(obj, piece)
    return obj


def _variation(seed=0, amount=0.16):
    def shade(v, i):
        n = math.sin(v[0] * 211.0 + v[1] * 307.0 + v[2] * 401.0 + seed) \
            * math.cos(v[1] * 173.0 - v[2] * 139.0 + seed * 2.0)
        return 1.0 + amount * n
    return shade


def tube(points, radius, sides=8, taper=1.0):
    """Tube along a 3D path. Returns (verts, faces), capped ends."""
    verts, faces = [], []
    n = len(points)
    for i, pt in enumerate(points):
        if i == 0:
            tang = [points[1][k] - pt[k] for k in range(3)]
        elif i == n - 1:
            tang = [pt[k] - points[i - 1][k] for k in range(3)]
        else:
            tang = [points[i + 1][k] - points[i - 1][k] for k in range(3)]
        tl = math.sqrt(sum(c * c for c in tang)) or 1.0
        tang = [c / tl for c in tang]
        up = (0, 0, 1) if abs(tang[2]) < 0.9 else (1, 0, 0)
        side = [tang[1] * up[2] - tang[2] * up[1],
                tang[2] * up[0] - tang[0] * up[2],
                tang[0] * up[1] - tang[1] * up[0]]
        sl = math.sqrt(sum(c * c for c in side)) or 1.0
        side = [c / sl for c in side]
        norm = [side[1] * tang[2] - side[2] * tang[1],
                side[2] * tang[0] - side[0] * tang[2],
                side[0] * tang[1] - side[1] * tang[0]]
        r = radius * (1.0 + (taper - 1.0) * (i / max(1, n - 1)))
        for j in range(sides):
            a = 2 * math.pi * j / sides
            dd = [side[k] * math.cos(a) + norm[k] * math.sin(a)
                  for k in range(3)]
            verts.append(tuple(pt[k] + dd[k] * r for k in range(3)))
    for i in range(n - 1):
        for j in range(sides):
            j2 = (j + 1) % sides
            faces.append((i * sides + j, i * sides + j2,
                          (i + 1) * sides + j2, (i + 1) * sides + j))
    c0 = len(verts); verts.append(tuple(points[0]))
    c1 = len(verts); verts.append(tuple(points[-1]))
    for j in range(sides):
        j2 = (j + 1) % sides
        faces.append((c0, j2, j))
        base = (n - 1) * sides
        faces.append((c1, base + j, base + j2))
    return verts, faces


def merge(parts):
    verts, faces = [], []
    for v, f in parts:
        off = len(verts)
        verts.extend(v)
        faces.extend(tuple(i + off for i in face) for face in f)
    return verts, faces


def loft_y(cx, profile, segments=40, squash_z=0.94, wobble=0.0, seed=0):
    """Loft around the Y axis (lens axis): profile = [(radius, y), ...]
    back-to-front, rings in the XZ plane centred at (cx, z=0). Give a
    profile that turns back inward for a lip / closed-ish read."""
    verts, faces = [], []
    for ri, (r, y) in enumerate(profile):
        for j in range(segments):
            a = 2 * math.pi * j / segments
            rr = r * (1.0 + wobble * math.sin(a * 7 + seed + ri))
            verts.append((cx + rr * math.cos(a), y,
                          rr * squash_z * math.sin(a)))
    for ri in range(len(profile) - 1):
        for j in range(segments):
            j2 = (j + 1) % segments
            faces.append((ri * segments + j, ri * segments + j2,
                          (ri + 1) * segments + j2,
                          (ri + 1) * segments + j))
    return verts, faces


def ring_xz(cx, cy, radius, tube_r, segments=44, squash_z=0.94,
            wander=0.0, wander_count=7, seed=0, flat_y=1.0):
    """Ring in the XZ plane (around the lens axis). flat_y < 1 squashes
    the round tube into a flat band front-to-back, so a loupe ring reads
    as a made rim, not a pale donut/egg-white (Adam 2026-12-20)."""
    pts = []
    for i in range(segments + 1):
        a = 2 * math.pi * i / segments
        rr = radius * (1.0 + wander * math.sin(a * wander_count + seed))
        pts.append((cx + rr * math.cos(a), cy,
                    rr * squash_z * math.sin(a)))
    verts, faces = tube(pts, tube_r, sides=10)
    if flat_y != 1.0:
        verts = [(x, cy + (y - cy) * flat_y, z) for (x, y, z) in verts]
    return verts, faces


def ellipsoid(center, radii, segments=20, rings=14):
    verts, faces = [], []
    for i in range(rings + 1):
        phi = math.pi * i / rings
        for j in range(segments):
            a = 2 * math.pi * j / segments
            verts.append((center[0] + radii[0] * math.sin(phi) * math.cos(a),
                          center[1] + radii[1] * math.sin(phi) * math.sin(a),
                          center[2] + radii[2] * math.cos(phi)))
    for i in range(rings):
        for j in range(segments):
            j2 = (j + 1) % segments
            faces.append((i * segments + j, i * segments + j2,
                          (i + 1) * segments + j2, (i + 1) * segments + j))
    return verts, faces


# ------------------------------------------------------------------- pieces
def _material(p, piece, recipe=None, name=None):
    _c, _comp, _f, rec, mat_name = PIECES[piece]
    return bf_make_material(name or mat_name, recipe or rec, p,
                            owner=BF_OWNER, vertex_color=True)


def _resin_glass(p, mat):
    """Real see-through resin (Adam 2026-12-20: lenses looked opaque).
    Transmission alone does not survive the GLB/Godot route, so the
    Lens clarity slider drives Principled Alpha + blend mode, which
    glTF exports as alphaMode BLEND with baseColorFactor alpha."""
    alpha = 1.0 - 0.65 * max(0.0, min(1.0, p.lens_clarity))
    mat.diffuse_color = (*mat.diffuse_color[:3], alpha)
    if hasattr(mat, "blend_method"):
        mat.blend_method = 'BLEND'
    if hasattr(mat, "surface_render_method"):
        try:
            mat.surface_render_method = 'BLENDED'
        except Exception:
            pass
    if mat.use_nodes:
        bsdf = next((n for n in mat.node_tree.nodes
                     if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None and "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
    mat["bf_lens_alpha"] = alpha
    return mat


def build_cups(p, coll, root, d):
    mat = _material(p, "cups")
    rim_mat = _material(p, "cups", recipe="carapace",
                        name="Goggles_CupRim")
    shade = _variation(p.seed, 0.20)
    for side in (-1, 1):
        cx = side * d["eye_x"]
        r = _side_r(d, side)
        back, front = d["cup_back_y"], d["front_y"]
        depth = back - front
        profile = [
            (r * 0.90, back),
            (r * 1.00 * p.cup_flare, back - depth * 0.45),
            (r * 1.06, back - depth * 0.82),
            (r * 1.07, front),
            (r * 0.96, front + 0.004),          # lip turns inward
            (r * 0.88, back - depth * 0.30),    # inner wall
        ]
        verts, faces = loft_y(cx, profile, wobble=0.012, seed=p.seed + side)
        _mesh_obj(f"Goggles_Cup_{'R' if side > 0 else 'L'}", verts, faces,
                  coll, root, mat, "cups", shade=shade)
        # glossy carapace rim ring the lens seats against
        verts, faces = ring_xz(cx, front - 0.001, r * 1.045,
                               0.0035 * p.cup_wall)
        _mesh_obj(f"Goggles_CupRim_{'R' if side > 0 else 'L'}",
                  verts, faces, coll, root, rim_mat, "cups",
                  shade=shade, component="cup_rim", feel="glossy",
                  recipe="carapace")
        # bark ribs running back-to-front over the cup
        if p.rib_count > 0:
            ribs = []
            for i in range(p.rib_count):
                a = 2 * math.pi * i / p.rib_count + 0.13 * side
                pts = []
                for t in (0.0, 0.35, 0.7, 1.0):
                    rr = r * (0.94 + 0.13 * t) + 0.0012 * p.rib_lift
                    pts.append((cx + rr * math.cos(a),
                                back - depth * (0.06 + 0.88 * t),
                                rr * 0.94 * math.sin(a)))
                ribs.append(tube(pts, 0.0016 * p.rib_lift, sides=6,
                                 taper=0.7))
            verts, faces = merge(ribs)
            _mesh_obj(f"Goggles_CupRibs_{'R' if side > 0 else 'L'}",
                      verts, faces, coll, root, mat, "cups", shade=shade,
                      component="cup_rib", feel="barky", recipe="bark")


def build_lenses(p, coll, root, d):
    mat = _resin_glass(p, _material(p, "lenses"))
    shade = _variation(p.seed + 7, 0.08)
    for side in (-1, 1):
        cx = side * d["eye_x"]
        r = _side_r(d, side) * 0.97
        front = d["front_y"]
        dome = 0.010 * p.lens_dome
        profile = [
            (0.0012, front - dome),
            (r * 0.45, front - dome * 0.86),
            (r * 0.78, front - dome * 0.52),
            (r * 0.96, front - dome * 0.14),
            (r * 1.00, front + 0.002),
            (r * 0.92, front + 0.007),
            (0.0012, front + 0.008),
        ]
        verts, faces = loft_y(cx, profile, segments=44)
        obj = _mesh_obj(f"Goggles_Lens_{'R' if side > 0 else 'L'}",
                        verts, faces, coll, root, mat, "lenses",
                        shade=shade)
        obj["bf_glow_brightness"] = p.lens_glow


def build_bridge(p, coll, root, d):
    mat = _material(p, "bridge")
    shade = _variation(p.seed + 3, 0.12)
    x0 = d["eye_x"] - d["lens_r"] * 0.72
    x1 = d["eye_x"] - d["lens_r_r"] * 0.72
    pts = []
    for i in range(13):
        t = i / 12
        x = -x0 + (x0 + x1) * t
        arch = math.sin(math.pi * t)
        pts.append((x, d["front_y"] + 0.004 - 0.004 * arch,
                    0.010 * p.bridge_arch * arch - 0.002))
    verts, faces = tube(pts, 0.0032 * p.bridge_thickness, sides=8)
    _mesh_obj("Goggles_Bridge", verts, faces, coll, root, mat,
              "bridge", shade=shade)
    # nose pads: soft bone blobs low on the inner cup walls
    pads = []
    for side in (-1, 1):
        cx = side * (d["eye_x"] - _side_r(d, side) * 0.78)
        pads.append(ellipsoid(
            (cx, d["cup_back_y"] - 0.010, -d["lens_r"] * 0.42),
            (0.006 * p.nose_pad_size, 0.009 * p.nose_pad_size,
             0.010 * p.nose_pad_size)))
    verts, faces = merge(pads)
    _mesh_obj("Goggles_NosePads", verts, faces, coll, root, mat,
              "bridge", shade=shade, component="nose_pad", feel="soft",
              recipe="bone")


def build_strap(p, coll, root, d):
    mat = _material(p, "strap")
    shade = _variation(p.seed + 5, 0.18)
    outer = d["eye_x"] + d["lens_r_r"] * 1.07 + 0.004
    rx = outer + 0.006
    depth = 0.105 * p.strap_tightness
    parts = []
    # side arms: cup edge back to the strap ellipse
    for side in (-1, 1):
        sx = side * (d["eye_x"] + _side_r(d, side) * 1.05)
        pts = [(sx, d["front_y"] + 0.012, 0.0),
               (side * rx, 0.018, -0.002),
               (side * rx, 0.038, -0.004)]
        parts.append(tube(pts, 0.0034 * p.strap_thickness, sides=8))
    # woven strands around the back of the head
    for s in range(max(1, p.strand_count)):
        off = (s - (p.strand_count - 1) / 2) * 0.007
        pts = []
        for i in range(33):
            t = i / 32
            a = math.pi * t
            weave = 0.0022 * math.sin(t * math.pi * 14 + s * math.pi)
            pts.append((rx * math.cos(a),
                        0.030 + depth * math.sin(a) + weave,
                        off - 0.020 * p.strap_drop * math.sin(a)))
        parts.append(tube(pts, 0.0026 * p.strap_thickness, sides=7))
    verts, faces = merge(parts)
    _mesh_obj("Goggles_Strap", verts, faces, coll, root, mat,
              "strap", shade=shade)


def build_lashings(p, coll, root, d):
    mat = _material(p, "lashings")
    shade = _variation(p.seed + 9, 0.18)
    parts, knots = [], []
    for side in (-1, 1):
        sx = side * (d["eye_x"] + _side_r(d, side) * 1.05 + 0.003)
        for i in range(max(1, p.lashing_count)):
            x = sx + side * i * 0.0045
            pts = []
            for j in range(17):
                a = 2 * math.pi * j / 16
                pts.append((x, 0.006 + 0.0085 * math.cos(a),
                            0.0085 * math.sin(a)))
            parts.append(tube(pts, 0.0018 * p.rope_thickness, sides=6))
        knots.append(ellipsoid(
            (sx + side * 0.004, -0.004, 0.009),
            (0.004 * p.knot_size, 0.004 * p.knot_size,
             0.0035 * p.knot_size)))
    verts, faces = merge(parts)
    _mesh_obj("Goggles_Lashings", verts, faces, coll, root, mat,
              "lashings", shade=shade)
    verts, faces = merge(knots)
    _mesh_obj("Goggles_LashingKnots", verts, faces, coll, root, mat,
              "lashings", shade=shade, component="lashing_knot",
              feel="sinewy", recipe="vine")


def _aim_trim_emission(p, mat=None):
    """Re-aim trim emission at the vein colour dial (amber in the
    keeper poke): the vein recipe's baked emission is green, and the
    dial is the chosen glow colour. Constant values only, no links.
    Called again as the last word of build_goggles, because later
    piece builds refresh materials and would restore the green."""
    if mat is None:
        mat = bpy.data.materials.get("Goggles_GlowTrim")
    if mat is None:
        return
    mat["bf_emission_dim"] = 0.10
    if mat.use_nodes:
        for node in mat.node_tree.nodes:
            if node.type == 'BSDF_PRINCIPLED':
                node.inputs["Emission Color"].default_value = (
                    *p.mat_vein_color[:3], 1.0)
                node.inputs["Emission Strength"].default_value = (
                    0.9 * p.glow_brightness)


def build_trim(p, coll, root, d):
    mat = _material(p, "trim")
    _aim_trim_emission(p, mat)
    for side in (-1, 1):
        cx = side * d["eye_x"]
        r = _side_r(d, side)
        verts, faces = ring_xz(
            cx, d["front_y"] - 0.0045, r * 1.10,
            0.0013 * p.trim_thickness, segments=56,
            wander=0.03 * p.trim_wander,
            wander_count=max(3, p.vein_count), seed=p.seed + side * 2)
        obj = _mesh_obj(f"Goggles_GlowTrim_{'R' if side > 0 else 'L'}",
                        verts, faces, coll, root, mat, "trim")
        obj["bf_glow_brightness"] = p.glow_brightness
        obj["bf_pulse_speed"] = p.pulse_speed


def _hinge_pos(p, d):
    side = 1 if p.loupe_on_right else -1
    return (side * d["eye_x"], d["front_y"] - 0.006,
            _side_r(d, side) * 0.94 + 0.010 * p.hinge_lift)


def build_loupe(p, coll, root, d):
    """B upgrade: stacked flip loupes on a bone hinge arm. Loupe count
    0 = plain A starter (hinge knuckles only, growth socket ready),
    1 = A as drawn, 2-3 = B stack. Flip pose is the Loupe flip
    slider; hinge empty rotation carries it into the export."""
    mat = _material(p, "loupe")
    # Ring gets its own coloured material (Adam 2026-12-20: "the ring
    # around the lens, let's give it some color"): rust carapace, not
    # pale bone, so ring / amber lens / bark cup all read apart and the
    # loupe stops looking like a fried egg.
    ring_mat = _material(p, "loupe", recipe="carapace",
                         name="Goggles_LoupeRing")
    lens_mat = _resin_glass(p, _material(p, "loupe", recipe="resin",
                                         name="Goggles_LoupeLens"))
    shade = _variation(p.seed + 11, 0.12)
    hinge = _empty("Goggles_LoupeHinge", coll, root, "loupe",
                   location=_hinge_pos(p, d))
    # hinge knuckles along X (the socket, present even at count 0)
    knuckles = []
    for i, xoff in enumerate((-0.011, 0.0, 0.011)):
        pts = [(xoff - 0.004, 0, 0), (xoff + 0.004, 0, 0)]
        knuckles.append(tube(pts, 0.0038, sides=8))
    verts, faces = merge(knuckles)
    _mesh_obj("Goggles_LoupeKnuckles", verts, faces, coll, root, mat,
              "loupe", shade=shade, component="loupe_hinge",
              feel="hard", recipe="bone")
    # knuckles sit at the hinge datum, not the piece root
    knuckle_obj = bpy.data.objects["Goggles_LoupeKnuckles"]
    knuckle_obj.location = _hinge_pos(p, d)
    if p.loupe_count <= 0:
        _pose_loupe(p)
        return
    arm_len = 0.052 * p.arm_length
    for i in range(p.loupe_count):
        lr = 0.021 * p.loupe_size * (1.0 - 0.16 * i)
        cy = -0.010 - i * 0.009
        cz = -arm_len + i * 0.006
        # bone arm from hinge to ring top
        pts = [(0, 0, 0), (0, cy * 0.6, cz * 0.55),
               (0, cy, cz + lr * 0.92)]
        verts, faces = tube(pts, 0.0028, sides=8, taper=0.75)
        _mesh_obj(f"Goggles_LoupeArm_{i + 1}", verts, faces, coll,
                  hinge, mat, "loupe", shade=shade)
        # ring + resin lens, built in hinge-local coords
        verts, faces = ring_xz(0, cy, lr, 0.0026, segments=44,
                               squash_z=1.0, flat_y=p.loupe_ring_flat)
        verts = [(x, y, z + cz) for (x, y, z) in verts]
        _mesh_obj(f"Goggles_LoupeRing_{i + 1}", verts, faces, coll,
                  hinge, ring_mat, "loupe", shade=shade,
                  component="loupe_ring", feel="glossy",
                  recipe="carapace")
        # Flat magnifier, not an egg (Adam 2026-12-20, twice): near-flat
        # disc, barely convex front, seated inside the coloured ring.
        t = 0.00035 + 0.0011 * p.loupe_dome
        profile = [(0.0012, cy - t), (lr * 0.55, cy - t * 0.82),
                   (lr * 0.90, cy - t * 0.35), (lr * 0.94, cy + 0.0004),
                   (lr * 0.90, cy + t * 0.55), (0.0012, cy + t * 0.70)]
        verts, faces = loft_y(0, profile, segments=36, squash_z=1.0)
        verts = [(x, y, z + cz) for (x, y, z) in verts]
        _mesh_obj(f"Goggles_LoupeLens_{i + 1}", verts, faces, coll,
                  hinge, lens_mat, "loupe", shade=shade,
                  component="loupe_lens", feel="glossy", recipe="resin")
    _pose_loupe(p)


def _pose_loupe(p):
    hinge = bpy.data.objects.get("Goggles_LoupeHinge")
    if hinge is not None:
        hinge.rotation_euler = (-math.radians(115.0) * p.loupe_flip,
                                0.0, 0.0)


BUILDERS = {
    "cups": build_cups, "lenses": build_lenses, "bridge": build_bridge,
    "strap": build_strap, "lashings": build_lashings, "trim": build_trim,
    "loupe": build_loupe,
}


# ----------------------------------------------------------------- assembly
def _collection(piece):
    name = PIECES[piece][0]
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll


def _clear_piece(piece):
    coll = _collection(piece)
    for obj in list(coll.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    return coll


def rebuild_piece(p, piece):
    global _building
    if _building:
        return
    _building = True
    try:
        d = datums(p)
        coll = _clear_piece(piece)
        root = _empty(f"Goggles_{piece}_root", coll, None, piece)
        step = EXPLODE_STEP[piece]
        root.location = tuple(step[k] * p.exploded for k in range(3))
        BUILDERS[piece](p, coll, root, d)
        bf_tag_collection(coll, owner=BF_OWNER)
    finally:
        _building = False


def build_goggles(p):
    for piece in PIECE_ORDER:
        rebuild_piece(p, piece)
    _aim_trim_emission(p)
    _pose_loupe(p)
    parts = [o for o in bpy.data.objects if o.get("weird_goggles")]
    d = datums(p)
    stats = {
        "pieces": {piece: len(_collection(piece).objects)
                   for piece in PIECE_ORDER},
        "face_width_m": round(d["fw"], 4),
        "lens_diameter_m": round(d["lens_r"] * 2, 4),
        "loupe_count": p.loupe_count,
    }
    return parts, stats


# Pipe entry point (drive_blender.py calls build(props)).
build = build_goggles


def _built():
    return bpy.data.objects.get("Goggles_cups_root") is not None


def _update_piece(piece):
    def upd(self, context):
        if _built() and not _building:
            rebuild_piece(self, piece)
    return upd


def _update_all(self, context):
    if _built() and not _building:
        build_goggles(self)


def _update_flip(self, context):
    if not _building and _built():
        _pose_loupe(self)


def _mat_update(self, context):
    bf_refresh_materials(self, BF_OWNER)


def _f(name, default, lo, hi, piece=None, desc=""):
    return FloatProperty(name=name, default=default, min=lo, max=hi,
                         description=desc,
                         update=_update_piece(piece) if piece
                         else _update_all)


def _i(name, default, lo, hi, piece):
    return IntProperty(name=name, default=default, min=lo, max=hi,
                       update=_update_piece(piece))


class WeirdGogglesProps(bpy.types.PropertyGroup):
    __annotations__ = {
        # master datums
        "face_width": _f("Face width (across cups, m)", 0.15, 0.12, 0.19),
        "lens_size": _f("Lens size", 1.0, 0.8, 1.25),
        "right_lens_bigger": _f("Right lens bigger (B upgrade)",
                                1.0, 1.0, 1.35),
        "loupe_flip": FloatProperty(name="Loupe flip (down to raised)",
                                    default=0.65, min=0.0, max=1.0,
                                    update=_update_flip),
        "exploded": _f("Exploded view", 0.0, 0.0, 1.0),
        "seed": IntProperty(name="Seed", default=20261220,
                            update=_update_all),
        # 1 eye cups
        "cup_depth": _f("Cup depth (m)", 0.035, 0.02, 0.055, "cups"),
        "cup_wall": _f("Rim thickness", 1.0, 0.5, 2.0, "cups"),
        "cup_flare": _f("Cup flare", 1.0, 0.9, 1.15, "cups"),
        "rib_count": _i("Bark rib count", 12, 0, 24, "cups"),
        "rib_lift": _f("Rib lift", 1.0, 0.3, 2.2, "cups"),
        # 2 lenses
        "lens_dome": _f("Lens dome (bulge)", 1.0, 0.2, 2.0, "lenses"),
        "lens_glow": _f("Lens glow", 0.4, 0.0, 1.0, "lenses"),
        "lens_clarity": _f("Lens clarity (see-through)", 0.65, 0.0, 1.0,
                           "lenses"),
        # 3 bridge
        "bridge_arch": _f("Bridge arch", 1.0, 0.0, 2.0, "bridge"),
        "bridge_thickness": _f("Bridge thickness", 1.0, 0.5, 2.0,
                               "bridge"),
        "nose_pad_size": _f("Nose pad size", 1.0, 0.4, 1.8, "bridge"),
        # 4 strap
        "strand_count": _i("Strap strands", 2, 1, 4, "strap"),
        "strap_thickness": _f("Strap thickness", 1.0, 0.5, 2.0, "strap"),
        "strap_tightness": _f("Strap tightness (head wrap)", 1.0,
                              0.8, 1.25, "strap"),
        "strap_drop": _f("Strap drop at back", 1.0, 0.0, 2.0, "strap"),
        # 5 lashings
        "lashing_count": _i("Lashings per side", 3, 1, 6, "lashings"),
        "rope_thickness": _f("Rope thickness", 1.0, 0.5, 2.0,
                             "lashings"),
        "knot_size": _f("Knot size", 1.0, 0.3, 2.0, "lashings"),
        # 6 glow trim
        "trim_thickness": _f("Glow trim thickness", 1.0, 0.4, 2.2,
                             "trim"),
        "trim_wander": _f("Trim wander (windy)", 1.0, 0.0, 2.5, "trim"),
        "vein_count": _i("Vein waves around rim", 7, 3, 16, "trim"),
        "glow_brightness": _f("Glow brightness", 0.6, 0.0, 1.0, "trim"),
        "pulse_speed": _f("Pulse speed", 0.5, 0.0, 2.0, "trim"),
        # 7 loupe stack (B upgrade)
        "loupe_count": _i("Loupe count (upgrade growth)", 1, 0, 3,
                          "loupe"),
        "loupe_size": _f("Loupe size", 1.0, 0.7, 1.4, "loupe"),
        "loupe_dome": _f("Loupe dome (flat to bulgy)", 0.15, 0.0, 1.0,
                         "loupe"),
        "loupe_ring_flat": _f("Loupe ring flatness (band to donut)",
                              0.42, 0.15, 1.0, "loupe"),
        "arm_length": _f("Loupe arm length", 1.0, 0.7, 1.4, "loupe"),
        "hinge_lift": _f("Hinge lift above rim", 1.0, 0.3, 2.0,
                         "loupe"),
        "loupe_on_right": BoolProperty(
            name="Loupe on right eye", default=True,
            update=_update_piece("loupe")),
        **bf_material_annotations(update=_mat_update),
    }


class WeirdGogglesPreferences(bpy.types.AddonPreferences):
    bl_idname = __name__
    __annotations__ = {**bf_preference_annotations()}

    def draw(self, context):
        bf_draw_preferences(self.layout, self)


class WEIRDGOGGLES_OT_build(bpy.types.Operator):
    bl_idname = "weird_goggles.build"
    bl_label = "Grow Goggles"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        build_goggles(context.scene.weird_goggles)
        self.report({'INFO'}, "Goggles grown (7 pieces)")
        return {'FINISHED'}


class WEIRDGOGGLES_OT_clear(bpy.types.Operator):
    bl_idname = "weird_goggles.clear"
    bl_label = "Clear Goggles"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        for piece in PIECE_ORDER:
            _clear_piece(piece)
        return {'FINISHED'}


class WEIRDGOGGLES_OT_export(bpy.types.Operator, ExportHelper):
    """Export whole goggles .glb with the right ticks baked in:
    Custom Properties + Vertex Colors on, Apply Modifiers off."""
    bl_idname = "weird_goggles.export_glb"
    bl_label = "Export Goggles .glb"
    filename_ext = ".glb"
    filter_glob: StringProperty(default="*.glb", options={'HIDDEN'})

    def execute(self, context):
        bpy.ops.export_scene.gltf(
            filepath=self.filepath, export_format='GLB',
            export_apply=False, export_extras=True,
            export_vertex_color='ACTIVE',
            use_visible=True, use_renderable=True)
        self.report({'INFO'}, f"Exported {self.filepath}")
        return {'FINISHED'}


class _Panel(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Weird Goggles"


class WEIRDGOGGLES_PT_main(_Panel):
    bl_label = "Weird Goggles"
    bl_idname = "WEIRDGOGGLES_PT_main"

    def draw(self, context):
        p = context.scene.weird_goggles
        lay = self.layout
        lay.operator("weird_goggles.build", icon='MESH_ICOSPHERE')
        for prop in ("face_width", "lens_size", "right_lens_bigger",
                     "loupe_flip", "exploded", "seed"):
            lay.prop(p, prop)
        lay.operator("weird_goggles.export_glb", icon='EXPORT')
        lay.operator("weird_goggles.clear", icon='TRASH')
        lay.label(text="A starter -> B loupe upgrade. DRAFT numbers.")


def _piece_panel(idname, label, props):
    def draw(self, context):
        p = context.scene.weird_goggles
        for prop in props:
            self.layout.prop(p, prop)
    return type(idname, (_Panel,), {
        "bl_label": label, "bl_idname": idname,
        "bl_parent_id": "WEIRDGOGGLES_PT_main",
        "bl_options": {'DEFAULT_CLOSED'}, "draw": draw})


_PANELS = [
    _piece_panel("WEIRDGOGGLES_PT_cups", "1 Eye cups",
                 ("cup_depth", "cup_wall", "cup_flare", "rib_count",
                  "rib_lift")),
    _piece_panel("WEIRDGOGGLES_PT_lenses", "2 Amber lenses",
                 ("lens_dome", "lens_glow", "lens_clarity")),
    _piece_panel("WEIRDGOGGLES_PT_bridge", "3 Bone bridge",
                 ("bridge_arch", "bridge_thickness", "nose_pad_size")),
    _piece_panel("WEIRDGOGGLES_PT_strap", "4 Vine strap",
                 ("strand_count", "strap_thickness", "strap_tightness",
                  "strap_drop")),
    _piece_panel("WEIRDGOGGLES_PT_lashings", "5 Lashings",
                 ("lashing_count", "rope_thickness", "knot_size")),
    _piece_panel("WEIRDGOGGLES_PT_trim", "6 Glow trim",
                 ("trim_thickness", "trim_wander", "vein_count",
                  "glow_brightness", "pulse_speed")),
    _piece_panel("WEIRDGOGGLES_PT_loupe", "7 Loupe stack (B upgrade)",
                 ("loupe_count", "loupe_size", "loupe_dome",
                  "loupe_ring_flat", "arm_length", "hinge_lift",
                  "loupe_on_right", "loupe_flip")),
]


class WEIRDGOGGLES_PT_materials(_Panel):
    bl_label = "Materials"
    bl_idname = "WEIRDGOGGLES_PT_materials"
    bl_parent_id = "WEIRDGOGGLES_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        bf_draw_materials(self.layout, context.scene.weird_goggles,
                          owner=BF_OWNER, context=context)


CLASSES = (WeirdGogglesProps, WeirdGogglesPreferences,
           WEIRDGOGGLES_OT_build, WEIRDGOGGLES_OT_clear,
           WEIRDGOGGLES_OT_export, WEIRDGOGGLES_PT_main, *_PANELS,
           WEIRDGOGGLES_PT_materials,
           bf_make_reload_operator(BF_OWNER, "weird_goggles"))


def register():
    bf_configure(owner=BF_OWNER, module=__name__,
                 scene_attr="weird_goggles")
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.weird_goggles = bpy.props.PointerProperty(
        type=WeirdGogglesProps)


def unregister():
    del bpy.types.Scene.weird_goggles
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
