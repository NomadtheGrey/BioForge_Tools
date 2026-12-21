# BioForge Weird Storage Pod -- Blender addon v0.2.0 (organic pass)
# v0.2.0 (Adam, 2026-12-20): every piece more organic -- irregular/
# asymmetric forms, woven variation + stray strands, shell ribs/
# growth rings/bumps, sac veins/bulge, resin drips/blobs, lashing
# twist/knot loops/tails, branch taper/root toes/knots, lumpy glow
# core with satellites/tendrils. Per-piece "Organic amount" slider
# (0 = proof-clean, 1.5 = full gnarl); datums/mating untouched.
# Adam mashup #4 (2026-12-20): woven nest cradle + clam shell top/bottom
# + stomach sac membrane, resin seal, lashings, glow core, branch
# supports. Piecewise on purpose: each of the 8 pieces builds alone in
# its own collection, plain-word accordion sliders per piece, shared
# datums (floor z=0, rim plane, hinge axis, centre axis) driven by the
# master Pod size slider. Piece sliders tune look, never break mating.
# Export-safe materials (a44b595 pattern): Col = normalized variation
# x constant base colour (baseColorFactor exports, Godot 4.7 ignores
# COLOR_0 albedo), constant dim emission only (Blender 5.3 exporter
# folds linked Emission Strength to white). No sample guy, ever.
# Numbers DRAFT until Adam pin. Collision not included: not game-ready.
import bpy
import math
import os
import random
from bpy.props import BoolProperty, FloatProperty, IntProperty, StringProperty
from bpy_extras.io_utils import ExportHelper

bl_info = {
    "name": "BioForge Weird Storage Pod",
    "author": "BioForge Tools",
    "version": (0, 2, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > Weird Storage Pod",
    "description": "Piecewise grown storage pod: branch supports, woven "
                   "nest, clam shells, stomach sac, resin seal, "
                   "lashings, glow core. Plain-word sliders per piece.",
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

BF_OWNER = "weird_storage_pod"
POD_VERSION = "0.2.0"

# piece key -> (collection, component, feels, recipe, material name)
PIECES = {
    "supports": ("Pod_Supports", "support_branch", ("barky", "sinewy"),
                 "bark", "Pod_Branch"),
    "nest": ("Pod_Nest", "nest_cradle", ("sinewy", "soft"),
             "husk", "Pod_NestWeave"),
    "shell_bottom": ("Pod_ShellBottom", "shell_bottom", ("hard", "glossy"),
                     "petal", "Pod_ShellBottom"),
    "sac": ("Pod_Sac", "stomach_sac", ("soft", "glorpy"),
            "membrane", "Pod_StomachSac"),
    "shell_top": ("Pod_ShellTop", "shell_top", ("hard", "glossy"),
                  "petal", "Pod_ShellTop"),
    "seal": ("Pod_Seal", "resin_seal", ("sticky", "glossy", "drippy"),
             "resin", "Pod_ResinSeal"),
    "lashings": ("Pod_Lashings", "lashing", ("sinewy",),
                 "vine", "Pod_Lashing"),
    "core": ("Pod_Core", "glow_core", ("glow", "glorpy"),
             "vein", "Pod_GlowCore"),
}
PIECE_ORDER = tuple(PIECES)
EXPLODE_STEP = {"supports": 0.0, "nest": 0.22, "shell_bottom": 0.44,
                "sac": 0.66, "core": 0.66, "shell_top": 1.10,
                "seal": 0.88, "lashings": 1.32}

_building = False


def datums(p):
    """Shared mating datums. Master Pod size (footprint diameter, m)
    drives everything; Pod height moves the rim plane only."""
    s = p.pod_size / 0.9
    return {
        "s": s,
        "rim_r": 0.42 * s,
        "rim_z": p.pod_height * s,
        "floor_z": 0.0,
    }


# ---------------------------------------------------------------- geometry
def _mesh_obj(name, verts, faces, coll, parent, mat, piece, shade=None):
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
    _tag(obj, piece)
    return obj


def _tag(obj, piece):
    _coll, comp, feels, recipe, _mat = PIECES[piece]
    bf_tag_object(obj, recipe, owner=BF_OWNER, component=comp,
                  feel=feels[0])
    obj["bf_feels"] = ",".join(feels)
    obj["bf_piece"] = piece
    return obj


def _empty(name, coll, parent, piece, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = 0.05
    coll.objects.link(obj)
    obj.parent = parent
    obj.location = location
    _tag(obj, piece)
    return obj


def _variation(seed=0, amount=0.16):
    """Deterministic per-vertex shade variation around 1.0."""
    def shade(v, i):
        n = math.sin(v[0] * 37.0 + v[1] * 53.0 + v[2] * 71.0 + seed) \
            * math.cos(v[1] * 29.0 - v[2] * 43.0 + seed * 2.0)
        return 1.0 + amount * n
    return shade


def _noise(a, z, seed=0.0):
    """Deterministic multi-frequency organic noise, roughly -1..1."""
    return (0.55 * math.sin(a * 3.0 + seed + z * 5.0)
            + 0.30 * math.sin(a * 7.0 - seed * 1.7 + z * 11.0)
            + 0.15 * math.sin(a * 13.0 + seed * 3.1 - z * 23.0))


def _band_shade(seed=0, amount=0.16, bands=26.0):
    """Variation + growth-ring banding by height (shells)."""
    base = _variation(seed, amount)
    def shade(v, i):
        return base(v, i) * (1.0 + 0.13 * math.sin(v[2] * bands + seed))
    return shade


def tube(points, radius, sides=8, taper=1.0, lump=0.0, seed=0.0):
    """Tube along a 3D path. Returns (verts, faces), capped ends.
    lump > 0: radius swells/necks along the path and around it, so
    strands read grown, not extruded."""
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
        if lump:
            r *= 1.0 + lump * 0.22 * math.sin(i * 1.9 + seed) \
                + lump * 0.10 * math.sin(i * 4.7 - seed)
        for j in range(sides):
            a = 2 * math.pi * j / sides
            d = [side[k] * math.cos(a) + norm[k] * math.sin(a)
                 for k in range(3)]
            rr = r * (1.0 + lump * 0.14
                      * math.sin(a * 3.0 + i * 1.3 + seed)) if lump else r
            verts.append(tuple(pt[k] + d[k] * rr for k in range(3)))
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


def lathe(profile, segments=40, lopsided=0.0, wrinkle=0.0, seed=0,
          organic=0.0):
    """Surface of revolution. profile = [(radius, z), ...] bottom-up.
    Open surface; give it a closed-ish profile for solid reads."""
    verts, faces = [], []
    for ri, (r, z) in enumerate(profile):
        for j in range(segments):
            a = 2 * math.pi * j / segments
            rr = r * (1.0 + lopsided * math.cos(a - 0.7))
            if wrinkle:
                rr *= 1.0 + wrinkle * math.sin(a * 9 + seed + z * 14.0)
            zz = z
            if organic:
                # damp at profile ends so rims/mouths still mate
                damp = math.sin(math.pi * ri
                                / max(1, len(profile) - 1)) ** 0.5
                rr *= 1.0 + organic * 0.05 * damp * _noise(a, z, seed)
                zz = z + organic * 0.012 * damp \
                    * math.sin(a * 3.0 + seed * 2.0 + z * 9.0)
            verts.append((rr * math.cos(a), rr * math.sin(a), zz))
    for ri in range(len(profile) - 1):
        for j in range(segments):
            j2 = (j + 1) % segments
            faces.append((ri * segments + j, ri * segments + j2,
                          (ri + 1) * segments + j2,
                          (ri + 1) * segments + j))
    return verts, faces


def ellipsoid(center, radii, segments=24, rings=16, lump=0.0, seed=0.0):
    verts, faces = [], []
    for i in range(rings + 1):
        phi = math.pi * i / rings
        for j in range(segments):
            a = 2 * math.pi * j / segments
            f = 1.0 + lump * 0.16 * _noise(a, phi * 1.7, seed) if lump else 1.0
            verts.append((center[0] + radii[0] * f * math.sin(phi) * math.cos(a),
                          center[1] + radii[1] * f * math.sin(phi) * math.sin(a),
                          center[2] + radii[2] * f * math.cos(phi)))
    for i in range(rings):
        for j in range(segments):
            j2 = (j + 1) % segments
            faces.append((i * segments + j, i * segments + j2,
                          (i + 1) * segments + j2, (i + 1) * segments + j))
    return verts, faces


def ring_tube(radius, z, tube_r, segments=44, squash=1.0, wobble=0.0,
              seed=0.0):
    pts = []
    for i in range(segments + 1):
        a = 2 * math.pi * i / segments
        rr = radius * (1.0 + wobble * 0.035 * _noise(a, z, seed))
        zz = z + wobble * 0.014 * math.sin(a * 4.0 + seed + z * 7.0)
        pts.append((rr * math.cos(a), rr * math.sin(a), zz))
    verts, faces = tube(pts, tube_r, sides=8, lump=wobble, seed=seed)
    if squash != 1.0:
        verts = [(x, y, z + (zz - z) * squash) for (x, y, zz) in verts]
    return verts, faces


def arc_points(radius_fn, angle, z0, z1, steps=10):
    """Radial arc over a lathe surface at fixed angle (shell ribs)."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        z = z0 + (z1 - z0) * t
        r = radius_fn(t)
        pts.append((r * math.cos(angle), r * math.sin(angle), z))
    return pts


# ------------------------------------------------------------------- pieces
def _material(p, piece):
    _c, _comp, _f, recipe, mat_name = PIECES[piece]
    return bf_make_material(mat_name, recipe, p, owner=BF_OWNER,
                            vertex_color=True)


def build_supports(p, coll, root, d):
    s, rim_r, rim_z = d["s"], d["rim_r"], d["rim_z"]
    org = p.organic_supports
    mat = _material(p, "supports")
    ring_z = rim_z - 0.20 * s
    rng = random.Random(p.seed + 31)
    parts = []
    for i in range(p.leg_count):
        a = 2 * math.pi * i / p.leg_count + 0.4 \
            + rng.uniform(-1, 1) * 0.10 * org
        foot_r = rim_r * p.leg_splay * (1.0 + rng.uniform(-0.08, 0.08) * org)
        lean = rng.uniform(-1, 1) * 0.06 * org
        pts = []
        for k in range(9):
            t = k / 8
            r = foot_r + (rim_r * 0.84 - foot_r) * t \
                + 0.03 * s * math.sin(t * math.pi) \
                + org * 0.02 * s * math.sin(t * 5.0 + i * 2.1)
            aa = a + lean * math.sin(t * math.pi)
            pts.append((r * math.cos(aa), r * math.sin(aa),
                        ring_z * t * t * (3 - 2 * t)))
        thick = 0.046 * s * p.leg_thickness * rng.uniform(0.85, 1.2)
        parts.append(tube(pts, thick, sides=9, taper=0.62,
                          lump=org, seed=i * 1.7))
        # knot bumps along the leg
        for k in range(2):
            t = rng.uniform(0.25, 0.8)
            idx = min(8, int(t * 8))
            cx, cy, cz = pts[idx]
            kr = thick * rng.uniform(1.15, 1.5) * (0.4 + 0.6 * org)
            parts.append(ellipsoid((cx, cy, cz), (kr, kr, kr * 0.8),
                                   segments=12, rings=8,
                                   lump=org, seed=i + k))
        # root flare + toes gripping the ground
        fx, fy = foot_r * math.cos(a), foot_r * math.sin(a)
        parts.append(ellipsoid(
            (fx, fy, 0.02 * s),
            (0.075 * s * p.root_flare, 0.075 * s * p.root_flare,
             0.026 * s), segments=16, rings=9, lump=org, seed=i * 3.0))
        for k in range(3):
            ta = a + (k - 1) * 0.55 + rng.uniform(-0.15, 0.15) * org
            toe_len = 0.13 * s * p.root_flare * rng.uniform(0.7, 1.25)
            tpts = [(fx, fy, 0.035 * s),
                    (fx + toe_len * 0.55 * math.cos(ta),
                     fy + toe_len * 0.55 * math.sin(ta), 0.018 * s),
                    (fx + toe_len * math.cos(ta),
                     fy + toe_len * math.sin(ta), 0.004 * s)]
            parts.append(tube(tpts, 0.020 * s * p.leg_thickness,
                              sides=7, taper=0.35, lump=org, seed=k + i))
    parts.append(ring_tube(rim_r * 0.84, ring_z, 0.030 * s,
                           wobble=org, seed=4.0))
    verts, faces = merge(parts)
    _mesh_obj("Pod_BranchSupports", verts, faces, coll, root, mat,
              "supports", shade=_variation(1, 0.22 + 0.18 * org))


def build_nest(p, coll, root, d):
    s, rim_r, rim_z = d["s"], d["rim_r"], d["rim_z"]
    org = p.organic_nest
    mat = _material(p, "nest")
    bowl_r = rim_r * p.bowl_width
    top_z = rim_z - 0.15 * s
    depth = p.bowl_depth * s
    sag_z = top_z - depth - p.sag * s
    rng = random.Random(p.seed + 37)

    def bowl_r_at(t):
        return bowl_r * math.sin(t * math.pi / 2) ** 0.8

    def bowl_z_at(t):
        return sag_z + (top_z - sag_z) * t ** 1.6

    parts = []
    strand = 0.016 * s * p.strand_thickness
    rings = max(3, int(p.weave_density))
    for i in range(rings):
        t = 0.18 + 0.82 * i / max(1, rings - 1)
        t += rng.uniform(-0.02, 0.02) * org
        parts.append(ring_tube(
            max(0.03 * s, bowl_r_at(t)), bowl_z_at(t),
            strand * rng.uniform(0.75, 1.3), segments=44,
            wobble=org, seed=i * 2.3))
    spokes = rings * 2
    for i in range(spokes):
        a = 2 * math.pi * i / spokes + rng.uniform(-1, 1) * 0.05 * org
        pts = []
        for k in range(9):
            t = 0.08 + 0.92 * k / 8
            wob = 0.012 * s * math.sin(t * rings * math.pi + i * math.pi)
            r = bowl_r_at(t) + wob \
                + org * 0.008 * s * math.sin(t * 9.0 + i * 1.9)
            pts.append((r * math.cos(a), r * math.sin(a), bowl_z_at(t)))
        parts.append(tube(pts, strand * rng.uniform(0.7, 1.15), sides=7,
                          lump=org, seed=i * 1.3))
    # stray strands escaping the rim, drooping outward
    for i in range(int(10 * org) + 2):
        a = rng.uniform(0, 2 * math.pi)
        ln = rng.uniform(0.08, 0.20) * s * (0.4 + org)
        x0, y0 = bowl_r * math.cos(a), bowl_r * math.sin(a)
        pts = [(x0, y0, top_z),
               (x0 + ln * 0.6 * math.cos(a + 0.3),
                y0 + ln * 0.6 * math.sin(a + 0.3), top_z + 0.02 * s),
               (x0 + ln * math.cos(a + 0.55),
                y0 + ln * math.sin(a + 0.55),
                top_z - rng.uniform(0.02, 0.09) * s)]
        parts.append(tube(pts, strand * 0.55, sides=6, taper=0.4,
                          lump=org, seed=i * 2.9))
    parts.append(ring_tube(bowl_r, top_z, 0.034 * s * p.rim_roll,
                           segments=48, wobble=org, seed=9.0))
    verts, faces = merge(parts)
    _mesh_obj("Pod_NestCradle", verts, faces, coll, root, mat, "nest",
              shade=_variation(2, 0.20 + 0.20 * org))


def _shell_profile(p, d, top=False):
    s, rim_r, rim_z = d["s"], d["rim_r"], d["rim_z"]
    if top:
        r_out = rim_r * p.lid_overhang
        dome = p.dome_height * s
        prof = []
        for i in range(9):
            t = i / 8  # rim -> crown
            prof.append((max(0.012 * s, r_out * math.cos(t * math.pi / 2)
                             ** 0.75),
                         rim_z + dome * math.sin(t * math.pi / 2) ** 1.2))
        return prof, r_out
    r_out = rim_r * p.shell_width
    cup = p.cup_depth * s
    prof = [(0.012 * s, rim_z - cup)]
    for i in range(1, 9):
        t = i / 8
        prof.append((r_out * math.sin(t * math.pi / 2) ** 0.8,
                     rim_z - cup * math.cos(t * math.pi / 2) ** 1.3))
    lip_r = r_out * (1.0 + 0.10 * p.lip_flare)
    prof.append((lip_r, rim_z + 0.025 * s * p.lip_flare))
    prof.append((lip_r * 0.97, rim_z + 0.045 * s * p.lip_flare))
    return prof, r_out


def _shell_detail(parts, prof, rib_count, org, s, seed, rng):
    """Ribs (irregular), growth rings, bumps on a shell profile."""
    for i in range(rib_count):
        a = 2 * math.pi * i / max(1, rib_count) \
            + rng.uniform(-1, 1) * 0.05 * org
        pts = [(r * 1.012 * math.cos(a), r * 1.012 * math.sin(a), z)
               for (r, z) in prof[1:-1]]
        if len(pts) >= 2:
            parts.append(tube(pts, 0.014 * s * rng.uniform(0.7, 1.45),
                              sides=7, lump=org, seed=seed + i))
    # growth rings following the profile, unevenly spaced
    for k in range(2, len(prof) - 1):
        if k % 2 and org < 0.4:
            continue
        r, z = prof[k]
        if r < 0.05 * s:
            continue
        parts.append(ring_tube(r * 1.006, z,
                               0.0075 * s * (0.5 + org),
                               segments=48, wobble=org, seed=seed + k * 3.1))
    # bumps / barnacle knobs scattered on the surface
    for i in range(int(16 * org) + 3):
        k = rng.randrange(1, len(prof) - 1)
        r, z = prof[k]
        if r < 0.06 * s:
            continue
        a = rng.uniform(0, 2 * math.pi)
        br = rng.uniform(0.012, 0.030) * s * (0.5 + org)
        parts.append(ellipsoid(
            (r * 1.01 * math.cos(a), r * 1.01 * math.sin(a), z),
            (br, br, br * 0.65), segments=12, rings=8,
            lump=org, seed=seed + i * 1.9))
    return parts


def build_shell_bottom(p, coll, root, d):
    s = d["s"]
    org = p.organic_shell_bottom
    mat = _material(p, "shell_bottom")
    prof, _r = _shell_profile(p, d)
    rng = random.Random(p.seed + 41)
    parts = [lathe(prof, segments=52, lopsided=p.lopsidedness,
                   organic=org, seed=2.0)]
    _shell_detail(parts, prof, p.rib_count_bottom, org, s, 3.0, rng)
    verts, faces = merge(parts)
    _mesh_obj("Pod_ShellBottom", verts, faces, coll, root, mat,
              "shell_bottom",
              shade=_band_shade(3, 0.14 + 0.16 * org, bands=30.0 / s))


def build_sac(p, coll, root, d):
    s, rim_r, rim_z = d["s"], d["rim_r"], d["rim_z"]
    org = p.organic_sac
    mat = _material(p, "sac")
    bsdf = next((n for n in mat.node_tree.nodes
                 if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = \
            max(0.35, 1.0 - 0.55 * p.show_through)
    belly_r = rim_r * 0.88 * p.belly_bulge
    prof = []
    for i in range(13):
        t = i / 12
        r = belly_r * math.sin(math.pi * (0.12 + 0.72 * t)) ** 0.9
        # asymmetric belly: one side swells lower, one higher
        r *= 1.0 + org * 0.05 * math.sin(t * 6.0 + 1.0)
        if t > 0.85:
            r = belly_r * 0.92 + (rim_r * 1.02 - belly_r * 0.92) \
                * (t - 0.85) / 0.15
        prof.append((max(0.02 * s, r),
                     rim_z - 0.34 * s + 0.40 * s * t ** 1.25))
    parts = [lathe(prof, segments=48,
                   wrinkle=0.05 * p.wrinkle_amount * (0.6 + org),
                   seed=1.3, organic=org * 1.2)]
    # veins crawling base -> mouth, with diagonal branches
    rng = random.Random(p.seed + 43)
    for i in range(9):
        a0 = 2 * math.pi * i / 9 + rng.uniform(-0.15, 0.15) * org
        pts = []
        for k in range(9):
            t = k / 8
            idx = min(len(prof) - 1, int(t * (len(prof) - 1)))
            r, z = prof[idx]
            a = a0 + org * 0.18 * math.sin(t * 4.0 + i * 2.0)
            pts.append((r * 1.015 * math.cos(a),
                        r * 1.015 * math.sin(a), z))
        parts.append(tube(pts, 0.0085 * s * (0.6 + 0.7 * org),
                          sides=6, taper=0.55, lump=org, seed=i * 1.7))
        # branch vein splitting off mid-belly
        if org > 0.25:
            bpts = []
            for k in range(5):
                t = 0.35 + 0.45 * k / 4
                idx = min(len(prof) - 1, int(t * (len(prof) - 1)))
                r, z = prof[idx]
                a = a0 + 0.12 + 0.35 * (k / 4) * (1 if i % 2 else -1)
                bpts.append((r * 1.015 * math.cos(a),
                             r * 1.015 * math.sin(a), z))
            parts.append(tube(bpts, 0.005 * s, sides=5, taper=0.4,
                              lump=org, seed=i * 3.3))
    # soft lumps under the skin
    for i in range(int(8 * org) + 2):
        k = rng.randrange(2, len(prof) - 3)
        r, z = prof[k]
        a = rng.uniform(0, 2 * math.pi)
        br = rng.uniform(0.025, 0.05) * s
        parts.append(ellipsoid(
            (r * 0.99 * math.cos(a), r * 0.99 * math.sin(a), z),
            (br, br, br * 0.7), segments=14, rings=9,
            lump=org, seed=i * 2.7))
    verts, faces = merge(parts)
    obj = _mesh_obj("Pod_StomachSac", verts, faces, coll, root, mat,
                    "sac", shade=_variation(4, 0.12 + 0.18 * org))
    mouth_r = rim_r * (0.55 + 0.45 * p.mouth_opening)
    mv, mf = ring_tube(mouth_r, rim_z + 0.055 * s,
                       0.028 * s * p.sac_thickness, segments=48,
                       wobble=org, seed=6.0)
    _mesh_obj("Pod_SacMouth", mv, mf, coll, root, mat, "sac",
              shade=_variation(5, 0.10 + 0.14 * org))
    obj.shape_key_add(name="Basis")
    key = obj.shape_key_add(name="pod_open")
    for i, v in enumerate(verts):
        t = max(0.0, min(1.0, (v[2] - (rim_z - 0.34 * s)) / (0.40 * s)))
        swell = 1.0 + 0.10 * p.pulse_amount * math.sin(t * math.pi) \
            + 0.35 * p.mouth_opening * max(0.0, t - 0.7) / 0.3
        key.data[i].co = (v[0] * swell, v[1] * swell, v[2])
    key.value = _sac_phase(p.pod_open)
    obj["bf_pulse_amount"] = p.pulse_amount


def _sac_phase(pod_open):
    # overlapping timers like Iris Door: lid first, sac mouth follows
    return max(0.0, min(1.0, (pod_open - 0.35) / 0.65))


def build_shell_top(p, coll, root, d):
    s, rim_r, rim_z = d["s"], d["rim_r"], d["rim_z"]
    org = p.organic_shell_top
    mat = _material(p, "shell_top")
    hinge = _empty("Pod_LidHinge", coll, root, "shell_top",
                   location=(0.0, rim_r * p.lid_overhang, rim_z))
    hinge["bf_hinge"] = "back_rim"
    prof, _r = _shell_profile(p, d, top=True)
    hy = rim_r * p.lid_overhang
    rng = random.Random(p.seed + 47)
    parts = [lathe(prof, segments=52, lopsided=p.lopsidedness_top,
                   organic=org, seed=5.0)]
    _shell_detail(parts, prof, p.rib_count_top, org, s, 6.0, rng)
    # crown knob: grown handle-ish bump at the top
    crown_r, crown_z = prof[-1]
    parts.append(ellipsoid((0.02 * s * org, -0.01 * s, crown_z + 0.01 * s),
                           (0.045 * s, 0.045 * s, 0.035 * s),
                           segments=16, rings=10, lump=org, seed=8.0))
    verts, faces = merge(parts)
    verts = [(x, y - hy, z - rim_z) for (x, y, z) in verts]
    _mesh_obj("Pod_ShellTop", verts, faces, coll, hinge, mat,
              "shell_top",
              shade=_band_shade(6, 0.14 + 0.16 * org, bands=30.0 / s))
    _pose_lid(p, hinge)


def _pose_lid(p, hinge):
    # hinge at back rim (+Y); opening rotates front (-Y) up
    hinge.rotation_euler = (-math.radians(p.open_angle)
                            * min(1.0, p.pod_open / 0.75), 0.0, 0.0)


def build_seal(p, coll, root, d):
    s, rim_r, rim_z = d["s"], d["rim_r"], d["rim_z"]
    org = p.organic_seal
    mat = _material(p, "seal")
    bsdf = next((n for n in mat.node_tree.nodes
                 if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None and "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = \
            max(0.03, 1.0 - p.shininess)
    bead_r = rim_r * (1.0 + 0.03 * p.seal_squeeze)
    parts = [ring_tube(bead_r, rim_z + 0.01 * s,
                       0.032 * s * p.bead_thickness, segments=56,
                       squash=1.0 - 0.45 * p.seal_squeeze,
                       wobble=org, seed=7.0)]
    rng = random.Random(p.seed + 7)
    for i in range(p.drip_count):
        a = 2 * math.pi * (i + rng.uniform(-0.45, 0.45)) / max(1, p.drip_count)
        length = p.drip_length * s * rng.uniform(0.35, 1.35)
        x, y = bead_r * math.cos(a), bead_r * math.sin(a)
        sway = rng.uniform(-1, 1) * 0.02 * s * org
        pts = [(x, y, rim_z),
               (x * 1.01 - sway * math.sin(a),
                y * 1.01 + sway * math.cos(a), rim_z - length * 0.55),
               (x * 1.015, y * 1.015, rim_z - length)]
        parts.append(tube(pts, 0.016 * s * p.bead_thickness
                          * rng.uniform(0.7, 1.3), sides=7,
                          taper=1.5, lump=org, seed=i * 1.9))
        br = rng.uniform(0.016, 0.032) * s
        parts.append(ellipsoid((x * 1.015, y * 1.015, rim_z - length),
                               (br, br, br * 1.4),
                               segments=12, rings=8, lump=org, seed=i))
        # secondary baby drip beside some main drips
        if org > 0.3 and rng.random() < 0.6:
            a2 = a + rng.uniform(0.06, 0.16)
            x2, y2 = bead_r * math.cos(a2), bead_r * math.sin(a2)
            l2 = length * rng.uniform(0.3, 0.6)
            parts.append(tube([(x2, y2, rim_z),
                               (x2 * 1.012, y2 * 1.012, rim_z - l2)],
                              0.009 * s, sides=6, taper=1.4,
                              lump=org, seed=i * 3.7))
    # resin blobs pooling on the bead
    for i in range(int(10 * org) + 2):
        a = rng.uniform(0, 2 * math.pi)
        br = rng.uniform(0.018, 0.038) * s
        parts.append(ellipsoid(
            (bead_r * math.cos(a), bead_r * math.sin(a),
             rim_z + 0.02 * s),
            (br, br, br * 0.6), segments=12, rings=8,
            lump=org, seed=i * 2.3))
    verts, faces = merge(parts)
    _mesh_obj("Pod_ResinSeal", verts, faces, coll, root, mat, "seal",
              shade=_variation(7, 0.18 + 0.16 * org))


def build_lashings(p, coll, root, d):
    s, rim_r, rim_z = d["s"], d["rim_r"], d["rim_z"]
    org = p.organic_lashings
    mat = _material(p, "lashings")
    rng = random.Random(p.seed + 13)
    nest_z = rim_z - 0.30 * s
    parts = []
    for i in range(p.lashing_count):
        a = 2 * math.pi * i / p.lashing_count \
            + rng.uniform(-1, 1) * 0.06 * p.spacing_wobble
        off = (0.035 - 0.025 * p.tightness) * s
        side_r = rim_r * p.lid_overhang + off
        half = [(side_r * 0.92, nest_z), (side_r, rim_z - 0.10 * s),
                (side_r, rim_z + 0.02 * s)]
        prof, _r = _shell_profile(p, d, top=True)
        half += [(r + off, z + off * 0.6) for (r, z) in prof[1:]]
        path = half + [(-r, z) for (r, z) in reversed(half[:-1])]
        rope_r = 0.015 * s * p.rope_thickness
        pts = []
        for k, (r, z) in enumerate(path):
            aa = a + org * 0.03 * math.sin(k * 1.7 + i * 2.4)
            pts.append((r * math.cos(aa), r * math.sin(aa), z))
        parts.append(tube(pts, rope_r, sides=8, lump=org, seed=i * 1.5))
        # twisted second strand spiralling around the main rope
        if org > 0.15:
            tpts = []
            for k, (x, y, z) in enumerate(pts):
                ph = k * 2.4 + i
                tpts.append((x + rope_r * 0.75 * math.cos(ph) * math.cos(a),
                             y + rope_r * 0.75 * math.cos(ph) * math.sin(a),
                             z + rope_r * 0.75 * math.sin(ph)))
            parts.append(tube(tpts, rope_r * 0.45, sides=6,
                              lump=org, seed=i * 2.9))
        # knot: lump + two loops + hanging tails at the front
        kx = (rim_r * 1.08) * math.cos(a)
        ky = (rim_r * 1.08) * math.sin(a)
        kz = rim_z - 0.05 * s
        parts.append(ellipsoid((kx, ky, kz),
                               (0.035 * s * p.knot_size,) * 3,
                               segments=14, rings=9, lump=org, seed=i))
        for loop in range(2):
            la = a + (loop - 0.5) * 0.9
            cx = kx + 0.045 * s * p.knot_size * math.cos(la)
            cy = ky + 0.045 * s * p.knot_size * math.sin(la)
            lpts = []
            for k in range(13):
                t = 2 * math.pi * k / 12
                lpts.append((cx + 0.032 * s * p.knot_size
                             * math.cos(t) * math.cos(a),
                             cy + 0.032 * s * p.knot_size
                             * math.cos(t) * math.sin(a),
                             kz + 0.032 * s * p.knot_size * math.sin(t)))
            parts.append(tube(lpts, rope_r * 0.7, sides=6,
                              lump=org, seed=i + loop))
        for tail in range(2):
            ta = a + (tail - 0.5) * 0.5
            tlen = rng.uniform(0.08, 0.16) * s * (0.5 + org)
            tpts = [(kx, ky, kz),
                    (kx + 0.03 * s * math.cos(ta),
                     ky + 0.03 * s * math.sin(ta), kz - tlen * 0.55),
                    (kx + 0.05 * s * math.cos(ta + 0.4),
                     ky + 0.05 * s * math.sin(ta + 0.4), kz - tlen)]
            parts.append(tube(tpts, rope_r * 0.8, sides=6, taper=0.45,
                              lump=org, seed=i * 4.1 + tail))
    verts, faces = merge(parts)
    _mesh_obj("Pod_Lashings", verts, faces, coll, root, mat, "lashings",
              shade=_variation(8, 0.20 + 0.18 * org))


def build_core(p, coll, root, d):
    s, rim_z = d["s"], d["rim_z"]
    org = p.organic_core
    mat = _material(p, "core")
    mat["bf_emission_dim"] = 0.08 + 0.35 * p.brightness
    _bf_apply(mat, "vein", p)
    r = 0.13 * s * p.core_size
    cz = rim_z - 0.16 * s
    rng = random.Random(p.seed + 53)
    parts = [ellipsoid((0.01 * s * org, -0.008 * s, cz),
                       (r, r * (1.0 - 0.08 * org), r * 0.9),
                       segments=28, rings=20, lump=org * 1.2, seed=3.0)]
    # satellite glow blobs budding off the core
    for i in range(int(6 * org) + 2):
        a = rng.uniform(0, 2 * math.pi)
        dist = r * rng.uniform(0.85, 1.25)
        br = r * rng.uniform(0.22, 0.45)
        parts.append(ellipsoid(
            (dist * math.cos(a), dist * math.sin(a),
             cz + rng.uniform(-0.5, 0.5) * r),
            (br, br, br * 0.85), segments=16, rings=11,
            lump=org, seed=i * 2.1))
    # tendrils curling down into the sac
    for i in range(5):
        a = 2 * math.pi * i / 5 + rng.uniform(-0.3, 0.3) * org
        pts = []
        for k in range(7):
            t = k / 6
            rr = r * (0.7 + 0.9 * t)
            aa = a + org * 0.7 * t * (1 if i % 2 else -1)
            pts.append((rr * math.cos(aa), rr * math.sin(aa),
                        cz - r * 0.5 - 0.14 * s * t))
        parts.append(tube(pts, 0.012 * s * p.core_size, sides=7,
                          taper=0.35, lump=org, seed=i * 1.9))
    verts, faces = merge(parts)
    warm = p.warmth

    def shade(v, i):
        f = 1.0 + 0.25 * math.sin(v[2] * 40.0) \
            + org * 0.30 * _noise(math.atan2(v[1], v[0]), v[2] * 3.0, 3.0)
        return (f * (0.8 + 0.7 * warm), f, f * (1.3 - 0.8 * warm))
    obj = _mesh_obj("Pod_GlowCore", verts, faces, coll, root, mat,
                    "core", shade=shade)
    obj["bf_pulse_speed"] = p.pulse_speed
    obj["bf_show_through"] = p.show_through


BUILDERS = {
    "supports": build_supports, "nest": build_nest,
    "shell_bottom": build_shell_bottom, "sac": build_sac,
    "shell_top": build_shell_top, "seal": build_seal,
    "lashings": build_lashings, "core": build_core,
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
        root = _empty(f"Pod_{piece}_root", coll, None, piece)
        root.location.z = EXPLODE_STEP[piece] * p.exploded * d["s"]
        BUILDERS[piece](p, coll, root, d)
        bf_tag_collection(coll, owner=BF_OWNER)
    finally:
        _building = False


def build_pod(p):
    for piece in PIECE_ORDER:
        rebuild_piece(p, piece)
    _keyframe_pod_open(p)


def _keyframe_pod_open(p):
    """Action pod_open 0..1: lid hinge frames 1..25 (lid phase
    0..0.75 of the travel), sac mouth shape key follows from 0.35.
    Overlapping timers like Iris Door."""
    hinge = bpy.data.objects.get("Pod_LidHinge")
    sac = bpy.data.objects.get("Pod_StomachSac")
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 25
    if hinge is not None:
        if hinge.animation_data:
            hinge.animation_data_clear()
        for act in list(bpy.data.actions):
            if act.name.startswith("pod_open"):
                bpy.data.actions.remove(act)
        for frame, amount in ((1, 0.0), (19, 0.75), (25, 1.0)):
            hinge.rotation_euler = (
                -math.radians(p.open_angle)
                * min(1.0, amount / 0.75), 0.0, 0.0)
            hinge.keyframe_insert("rotation_euler", frame=frame)
        if hinge.animation_data and hinge.animation_data.action:
            hinge.animation_data.action.name = "pod_open"
        _pose_lid(p, hinge)
    if sac is not None and sac.data.shape_keys:
        key = sac.data.shape_keys.key_blocks.get("pod_open")
        if key is not None:
            for frame, amount in ((1, 0.0), (10, 0.35), (25, 1.0)):
                key.value = _sac_phase(amount)
                key.keyframe_insert("value", frame=frame)
            key.value = _sac_phase(p.pod_open)
    scene.frame_set(1)


def _built():
    return bpy.data.objects.get("Pod_supports_root") is not None


def _update_piece(piece):
    def upd(self, context):
        if _built() and not _building:
            rebuild_piece(self, piece)
            if piece == "shell_top":
                _keyframe_pod_open(self)
    return upd


def _update_all(self, context):
    if _built() and not _building:
        build_pod(self)


def _update_open(self, context):
    if _building or not _built():
        return
    # the pod_open action lives on frames 1..25; scrubbing the
    # slider scrubs the timeline, else frame-1 keys override pose
    context.scene.frame_set(max(1, min(25, round(1 + 24 * self.pod_open))))
    hinge = bpy.data.objects.get("Pod_LidHinge")
    if hinge is not None:
        _pose_lid(self, hinge)
    sac = bpy.data.objects.get("Pod_StomachSac")
    if sac is not None and sac.data.shape_keys:
        key = sac.data.shape_keys.key_blocks.get("pod_open")
        if key is not None:
            key.value = _sac_phase(self.pod_open)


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


class WeirdStoragePodProps(bpy.types.PropertyGroup):
    __annotations__ = {
        # master datums
        "pod_size": _f("Pod size (footprint, m)", 0.9, 0.5, 1.8),
        "pod_height": _f("Pod height (rim, m)", 0.75, 0.45, 1.1),
        "pod_open": FloatProperty(name="Pod open", default=0.0,
                                  min=0.0, max=1.0,
                                  update=_update_open),
        "exploded": _f("Exploded view", 0.0, 0.0, 1.0),
        "seed": IntProperty(name="Seed", default=20261220,
                            update=_update_all),
        # 1 branch supports
        "organic_supports": _f("Organic amount", 0.7, 0.0, 1.5, "supports",
                              desc="0 proof-clean, 1.5 full gnarl"),
        "leg_count": _i("Leg count", 5, 3, 9, "supports"),
        "leg_splay": _f("Leg splay", 1.15, 0.8, 1.6, "supports"),
        "leg_thickness": _f("Leg thickness", 1.0, 0.5, 2.0, "supports"),
        "root_flare": _f("Root flare", 1.0, 0.3, 2.2, "supports"),
        # 2 woven nest cradle
        "organic_nest": _f("Organic amount", 0.7, 0.0, 1.5, "nest",
                              desc="0 proof-clean, 1.5 full gnarl"),
        "bowl_width": _f("Bowl width", 1.03, 0.85, 1.35, "nest"),
        "bowl_depth": _f("Bowl depth", 0.30, 0.15, 0.5, "nest"),
        "weave_density": _f("Weave density", 7, 3, 14, "nest"),
        "strand_thickness": _f("Strand thickness", 1.0, 0.5, 2.0, "nest"),
        "rim_roll": _f("Rim roll", 1.0, 0.4, 2.0, "nest"),
        "sag": _f("Sag", 0.03, 0.0, 0.15, "nest"),
        # 3 bottom clam shell
        "organic_shell_bottom": _f("Organic amount", 0.7, 0.0, 1.5, "shell_bottom",
                              desc="0 proof-clean, 1.5 full gnarl"),
        "shell_width": _f("Shell width", 1.0, 0.85, 1.2, "shell_bottom"),
        "cup_depth": _f("Cup depth", 0.36, 0.2, 0.55, "shell_bottom"),
        "rib_count_bottom": _i("Rib count", 14, 0, 28, "shell_bottom"),
        "lip_flare": _f("Lip flare", 0.6, 0.0, 1.5, "shell_bottom"),
        "lopsidedness": _f("Lopsidedness", 0.03, 0.0, 0.15,
                           "shell_bottom"),
        # 4 stomach sac
        "organic_sac": _f("Organic amount", 0.7, 0.0, 1.5, "sac",
                              desc="0 proof-clean, 1.5 full gnarl"),
        "belly_bulge": _f("Belly bulge", 1.0, 0.7, 1.3, "sac"),
        "sac_thickness": _f("Sac thickness", 1.0, 0.4, 2.2, "sac"),
        "wrinkle_amount": _f("Wrinkle amount", 0.6, 0.0, 1.5, "sac"),
        "mouth_opening": _f("Mouth opening", 0.7, 0.1, 1.0, "sac"),
        "pulse_amount": _f("Pulse amount", 0.5, 0.0, 1.0, "sac"),
        # 5 top clam shell lid
        "organic_shell_top": _f("Organic amount", 0.7, 0.0, 1.5, "shell_top",
                              desc="0 proof-clean, 1.5 full gnarl"),
        "dome_height": _f("Dome height", 0.35, 0.18, 0.6, "shell_top"),
        "rib_count_top": _i("Rib count", 14, 0, 28, "shell_top"),
        "lid_overhang": _f("Lid overhang", 1.05, 0.95, 1.25, "shell_top"),
        "open_angle": _f("Open angle (deg)", 95.0, 30.0, 140.0,
                         "shell_top"),
        "lopsidedness_top": _f("Lopsidedness", 0.03, 0.0, 0.15,
                               "shell_top"),
        # 6 resin seal
        "organic_seal": _f("Organic amount", 0.7, 0.0, 1.5, "seal",
                              desc="0 proof-clean, 1.5 full gnarl"),
        "bead_thickness": _f("Bead thickness", 1.0, 0.4, 2.2, "seal"),
        "drip_length": _f("Drip length", 0.16, 0.0, 0.4, "seal"),
        "drip_count": _i("Drip count", 9, 0, 24, "seal"),
        "shininess": _f("Shininess", 0.88, 0.0, 1.0, "seal"),
        "seal_squeeze": _f("Seal squeeze", 0.4, 0.0, 1.0, "seal"),
        # 7 lashings
        "organic_lashings": _f("Organic amount", 0.7, 0.0, 1.5, "lashings",
                              desc="0 proof-clean, 1.5 full gnarl"),
        "lashing_count": _i("Lashing count", 6, 2, 14, "lashings"),
        "rope_thickness": _f("Rope thickness", 1.0, 0.5, 2.2,
                             "lashings"),
        "tightness": _f("Tightness", 0.5, 0.0, 1.0, "lashings"),
        "knot_size": _f("Knot size", 1.0, 0.3, 2.2, "lashings"),
        "spacing_wobble": _f("Spacing wobble", 0.5, 0.0, 1.5,
                             "lashings"),
        # 8 glow core
        "organic_core": _f("Organic amount", 0.7, 0.0, 1.5, "core",
                              desc="0 proof-clean, 1.5 full gnarl"),
        "core_size": _f("Core size", 1.0, 0.4, 1.8, "core"),
        "brightness": _f("Brightness", 0.6, 0.0, 1.0, "core"),
        "warmth": _f("Warmth", 0.7, 0.0, 1.0, "core"),
        "pulse_speed": _f("Pulse speed", 0.5, 0.0, 2.0, "core"),
        "show_through": _f("Show-through", 0.5, 0.0, 1.0, "core"),
        **bf_material_annotations(update=_mat_update),
    }


class WeirdStoragePodPreferences(bpy.types.AddonPreferences):
    bl_idname = __name__
    __annotations__ = {**bf_preference_annotations()}

    def draw(self, context):
        bf_draw_preferences(self.layout, self)


class WEIRDPOD_OT_build(bpy.types.Operator):
    bl_idname = "weird_storage_pod.build"
    bl_label = "Grow Storage Pod"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        build_pod(context.scene.weird_storage_pod)
        self.report({'INFO'}, "Storage pod grown (8 pieces)")
        return {'FINISHED'}


class WEIRDPOD_OT_clear(bpy.types.Operator):
    bl_idname = "weird_storage_pod.clear"
    bl_label = "Clear Storage Pod"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        for piece in PIECE_ORDER:
            _clear_piece(piece)
        return {'FINISHED'}


class WEIRDPOD_OT_export(bpy.types.Operator, ExportHelper):
    """Export whole pod .glb with the right ticks baked in:
    Custom Properties + Vertex Colors on, Apply Modifiers off."""
    bl_idname = "weird_storage_pod.export_glb"
    bl_label = "Export Pod .glb"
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
    bl_category = "Weird Storage Pod"


class WEIRDPOD_PT_main(_Panel):
    bl_label = "Weird Storage Pod"
    bl_idname = "WEIRDPOD_PT_main"

    def draw(self, context):
        p = context.scene.weird_storage_pod
        lay = self.layout
        lay.operator("weird_storage_pod.build", icon='MESH_ICOSPHERE')
        for prop in ("pod_size", "pod_height", "pod_open", "exploded",
                     "seed"):
            lay.prop(p, prop)
        lay.operator("weird_storage_pod.export_glb", icon='EXPORT')
        lay.operator("weird_storage_pod.clear", icon='TRASH')
        lay.label(text="Numbers DRAFT until Adam pin.")


def _piece_panel(idname, label, props):
    def draw(self, context):
        p = context.scene.weird_storage_pod
        for prop in props:
            self.layout.prop(p, prop)
    return type(idname, (_Panel,), {
        "bl_label": label, "bl_idname": idname,
        "bl_parent_id": "WEIRDPOD_PT_main",
        "bl_options": {'DEFAULT_CLOSED'}, "draw": draw})


_PANELS = [
    _piece_panel("WEIRDPOD_PT_supports", "1 Branch supports",
                 ("organic_supports", "leg_count", "leg_splay", "leg_thickness",
                  "pod_height", "root_flare")),
    _piece_panel("WEIRDPOD_PT_nest", "2 Woven nest cradle",
                 ("organic_nest", "bowl_width", "bowl_depth", "weave_density",
                  "strand_thickness", "rim_roll", "sag")),
    _piece_panel("WEIRDPOD_PT_shell_bottom", "3 Bottom clam shell",
                 ("organic_shell_bottom", "shell_width", "cup_depth", "rib_count_bottom",
                  "lip_flare", "lopsidedness")),
    _piece_panel("WEIRDPOD_PT_sac", "4 Stomach sac membrane",
                 ("organic_sac", "belly_bulge", "sac_thickness", "wrinkle_amount",
                  "mouth_opening", "pulse_amount")),
    _piece_panel("WEIRDPOD_PT_shell_top", "5 Top clam shell (lid)",
                 ("organic_shell_top", "dome_height", "rib_count_top", "lid_overhang",
                  "open_angle", "lopsidedness_top")),
    _piece_panel("WEIRDPOD_PT_seal", "6 Resin seal ring",
                 ("organic_seal", "bead_thickness", "drip_length", "drip_count",
                  "shininess", "seal_squeeze")),
    _piece_panel("WEIRDPOD_PT_lashings", "7 Lashings",
                 ("organic_lashings", "lashing_count", "rope_thickness", "tightness",
                  "knot_size", "spacing_wobble")),
    _piece_panel("WEIRDPOD_PT_core", "8 Glow core",
                 ("organic_core", "core_size", "brightness", "warmth", "pulse_speed",
                  "show_through")),
]


class WEIRDPOD_PT_materials(_Panel):
    bl_label = "Materials"
    bl_idname = "WEIRDPOD_PT_materials"
    bl_parent_id = "WEIRDPOD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        bf_draw_materials(self.layout, context.scene.weird_storage_pod,
                          owner=BF_OWNER, context=context)


CLASSES = (WeirdStoragePodProps, WeirdStoragePodPreferences,
           WEIRDPOD_OT_build, WEIRDPOD_OT_clear, WEIRDPOD_OT_export,
           WEIRDPOD_PT_main, *_PANELS, WEIRDPOD_PT_materials,
           bf_make_reload_operator(BF_OWNER, "weird_storage_pod"))


def register():
    bf_configure(owner=BF_OWNER, module=__name__,
                 scene_attr="weird_storage_pod")
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.weird_storage_pod = bpy.props.PointerProperty(
        type=WeirdStoragePodProps)


def unregister():
    del bpy.types.Scene.weird_storage_pod
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
