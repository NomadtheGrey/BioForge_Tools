# BioForge Weird Overgrowth -- Blender add-on / script
# Sibling to Weird Iris Portal + Weird Gauntlet. Sliders in N-panel
# "Weird Overgrowth". Select ANY mesh, click Grow: vines root-walk over
# its surface (BVH nearest-point projection each step, so they hug
# curves and turn corners), tapering and branching, with light
# spatial-hash self-avoidance so they braid less through themselves;
# thorns (back-swept cones) and alien leaves (blendable fork / ribbon /
# fan shapes, serration, pointiness, curl) are stamped along the vine
# paths; moss is noise-clumped clusters of small bumps + strands, not
# single blobby discs. Faceted targets get smoothed normals (vertex-
# normal interpolation blended with the face normal) plus path
# smoothing, so growth doesn't segment at every facet. Colour palettes
# (earthy Verdant through Abyssal / Ultraviolet / Acid alien) drive
# base->tip gradients on vines, leaves and moss. Everything lands in a
# separate "Weird Overgrowth" collection -- the target is never modified.
# v1.2: shared BioForge materials (embedded below) -- Materials accordion
# with vine/leaf/moss/vein/bone(thorn) gloss+subsurface dials; palette
# base->tip gradients still win over recipe colours.
# v1.3: runtime materials v2 -- recipe .json folder (addon preferences /
# Materials accordion picker, then ~/BioForge Materials, then embedded
# fallback), Reload Materials, smart present-only accordion (pieces are
# tagged; the vine piece also carries "vein" so the glow dials stay).
# v1.4: object tagging retrofit (materials lib v2.1.0) -- every generated
# object is tagged at build with bf_component / bf_feel / bf_recipe
# (+ bf_material legacy alias, bf_owner): vine/sinewy, leaf/soft,
# thorn/hard (bone recipe), moss/soft. The user's target is NEVER
# tagged; bf_tag_collection is the safety net over the generated
# collection only. Undefined components (no defined feel mapping in the
# canonical library, heuristic feel assigned): thorn -> hard.
# Sizes are relative to the target's bounding-box diagonal, so the same
# sliders work on a pebble or a portal ring.
bl_info = {
    "name": "BioForge Weird Overgrowth",
    "author": "Marlowe for Adam Bailey",
    "version": (1, 4, 3),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > Weird Overgrowth",
    "description": "Grow alien vines, thorns, leaves and moss over any selected mesh",
    "category": "Add Mesh",
}
import bpy, math, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree

COLL = "Weird Overgrowth"
TAG = "weird_overgrowth"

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

# Shared-material wiring: one recipe per component. Thorns use "bone"
# (pale satin). There is no separate vein mesh -- the glow stripe lives
# on the vine material -- so the vein dials drive that stripe: colour =
# emission colour, gloss = emission gain (0.55 default = 1x, preserving
# the old look), subsurface = extra subsurface on the vine.
BF_OWNER = "weird_overgrowth"
BF_SCENE_ATTR = "weird_overgrowth"
RECIPES_USED = ("vine", "leaf", "moss", "vein", "bone")

def _tag_part(ob, recipe, component, feel=None):
    """Tag a generated part at build: bf_component (what it is --
    vine/leaf/thorn/moss), bf_feel (how it feels), bf_recipe (its
    material recipe; bf_material legacy alias), bf_owner. Only ever
    called on generated parts -- the user's target is never tagged.
    The vine piece carries bf_recipe="vein" with component="vine" and
    feel="sinewy": the glow stripe has no mesh of its own, and the
    component name keeps "vine" in the present-only accordion while
    the recipe keeps the vein dials there."""
    bf_tag_object(ob, recipe, owner=BF_OWNER, component=component,
                  feel=feel)
    return ob
_MAT_COMPONENTS = (("Overgrowth_Vine", "vine"), ("Overgrowth_Leaf", "leaf"),
                   ("Overgrowth_Moss", "moss"), ("Overgrowth_Thorn", "bone"))
# palette colour prop -> material colour dial it feeds (tips stay palette-only)
_PALETTE_TO_DIAL = {"vine_color": "mat_vine_color",
                    "leaf_color": "mat_leaf_color",
                    "thorn_color": "mat_bone_color",
                    "moss_color": "mat_moss_color",
                    "glow_color": "mat_vein_color"}
_applying_palette = [False]   # guard: palette/sync writes aren't hand edits
_mat_synced = [False]         # dials have been seeded from the palette once
_last_palette_colors = [None]  # snapshot, to spot which colour was hand-edited

def _apply_vein(mat, p):
    """Vein dials -> glow stripe on the vine material (see above)."""
    if not mat.use_nodes:
        return
    bsdf = next((n for n in mat.node_tree.nodes
                 if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = clamp(
            p.mat_vine_subsurface + p.mat_vein_subsurface * 0.3)
    if bsdf.inputs["Emission Strength"].default_value > 0:
        # glow stripe exists: constant dim emission, dial-scaled
        bsdf.inputs["Emission Strength"].default_value = \
            0.12 * p.mat_vein_gloss / 0.55
        bsdf.inputs["Emission Color"].default_value = (
            *(c * 0.06 for c in tuple(p.mat_vein_color)[:3]), 1.0)

def _sync_material_nodes(p):
    """Material colour dials -> gradient base nodes (Base Color itself is
    link-driven, so bf_refresh can't reach it; palette colours win by
    being written into the dials, see _sync_dials_from_palette)."""
    for name, recipe in _MAT_COMPONENTS:
        mat = bpy.data.materials.get(name)
        if mat is None or not mat.use_nodes:
            continue
        dial = tuple(getattr(p, f"mat_{recipe}_color"))
        bf_set_vbase(mat, dial)
        mat.diffuse_color = (*dial, 1.0)
        # Palette gradient is baked into Col (export-safe, see
        # section_mat): a live colour-dial move rescales Col by
        # new-gradient / baked-gradient per vertex (mixf = gradient
        # position), so no regrow is needed to see the new colour.
        baked = mat.get("bf_bake_base")
        if baked is not None and any(
                abs(dial[k] - baked[k]) > 1e-6 for k in range(3)):
            tip = tuple(mat.get("bf_bake_tip") or baked)
            for ob in bpy.data.objects:
                if ob.type != 'MESH' or mat.name not in [
                        sl.material.name if sl.material else ""
                        for sl in ob.material_slots]:
                    continue
                col_attr = ob.data.attributes.get("Col")
                if col_attr is None:
                    continue
                mix_attr = ob.data.attributes.get("mixf")
                for i, d in enumerate(col_attr.data):
                    t = mix_attr.data[i].value if mix_attr else 0.0
                    c = list(d.color)
                    for k in range(3):
                        old_g = baked[k] + (tip[k] - baked[k]) * t
                        new_g = dial[k] + (tip[k] - dial[k]) * t
                        if old_g > 1e-6 and dial[k] > 1e-6:
                            # Col normalized: final/base both move
                            c[k] = c[k] * (new_g / old_g) * \
                                (baked[k] / dial[k])
                    d.color = c
            mat["bf_bake_base"] = [float(c) for c in dial[:3]]
        if recipe == "vine":
            _apply_vein(mat, p)

_mat_sync_timer = [None]
def _schedule_mat_sync():
    """Folder-recipe push (Reload / preference change / panel-draw scan)
    writes dials under the library's pushing guard, then finishes with
    bf_refresh_materials -- which resets the vine subsurface to the vine
    dial alone, stomping _apply_vein's vein contribution that
    _sync_material_nodes set during those dial writes. Re-sync on a
    timer, after the push has completed."""
    if _mat_sync_timer[0] is not None:
        return
    def cb():
        _mat_sync_timer[0] = None
        scene = getattr(bpy.context, "scene", None)
        if scene is not None and hasattr(scene, BF_SCENE_ATTR):
            _sync_material_nodes(getattr(scene, BF_SCENE_ATTR))
        return None
    _mat_sync_timer[0] = cb
    try:
        bpy.app.timers.register(cb, first_interval=0.05)
    except Exception:
        _mat_sync_timer[0] = None

def _mat_update(self, context):
    """Materials accordion dial moved: live-refresh this addon's materials
    only (no regrow). Hand-editing a colour dial past the palette flips
    the palette to Custom, same as editing Glow + Colours."""
    bf_refresh_materials(self, BF_OWNER)
    _sync_material_nodes(self)
    if _BF["pushing"]:
        _schedule_mat_sync()
    if (_mat_synced[0] and not _applying_palette[0]
            and self.palette != 'CUSTOM'):
        for prop, dial in _PALETTE_TO_DIAL.items():
            if any(abs(getattr(self, prop)[i] - getattr(self, dial)[i]) > 1e-4
                   for i in range(3)):
                _applying_palette[0] = True
                try:
                    self.palette = 'CUSTOM'
                finally:
                    _applying_palette[0] = False
                break

def _snapshot_palette_colors(p):
    _last_palette_colors[0] = {
        k: tuple(getattr(p, k)[:3]) for k in
        list(_PALETTE_TO_DIAL) + ["vine_tip_color", "leaf_tip_color",
                                  "thorn_tip_color", "moss_tip_color"]}

def _sync_dials_from_palette(p):
    """Palette colours win over recipe defaults: write them into the
    material colour dials. Caller holds _applying_palette guard."""
    for prop, dial in _PALETTE_TO_DIAL.items():
        setattr(p, dial, tuple(getattr(p, prop)[:3]))
    _mat_synced[0] = True
    _snapshot_palette_colors(p)

# ---------------- helpers ----------------
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def lerp(a, b, t):
    return a + (b - a) * t

def smoothstep(a, b, x):
    t = clamp((x - a) / max(1e-9, b - a))
    return t * t * (3 - 2 * t)

def srgb(c):
    """sRGB 0..1 tuple -> linear tuple (Blender colour props are linear)."""
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
                 for v in c)

# Colour palettes, authored in sRGB. Each drives base->tip gradients:
# vine root->tip, leaf base->tip, moss cushion->strand tip, plus thorn
# and glow. Picking one writes the colour props below; hand-editing any
# colour flips the palette back to Custom.
PALETTES = {
    'VERDANT': dict(
        vine=(0.16, 0.24, 0.10), vine_tip=(0.35, 0.48, 0.18),
        leaf=(0.13, 0.42, 0.14), leaf_tip=(0.45, 0.72, 0.22),
        thorn=(0.78, 0.70, 0.52),
        moss=(0.20, 0.38, 0.13), moss_tip=(0.48, 0.66, 0.24),
        glow=(0.25, 0.95, 0.35)),
    'ABYSSAL': dict(  # deep-sea teal, violet leaf tips
        vine=(0.05, 0.20, 0.24), vine_tip=(0.10, 0.55, 0.58),
        leaf=(0.04, 0.48, 0.52), leaf_tip=(0.62, 0.25, 0.85),
        thorn=(0.75, 0.85, 0.88),
        moss=(0.05, 0.34, 0.34), moss_tip=(0.20, 0.90, 0.80),
        glow=(0.10, 0.95, 0.90)),
    'EMBER': dict(  # rust vines, flame-tipped leaves
        vine=(0.24, 0.10, 0.08), vine_tip=(0.62, 0.22, 0.10),
        leaf=(0.55, 0.16, 0.10), leaf_tip=(0.98, 0.55, 0.12),
        thorn=(0.92, 0.78, 0.55),
        moss=(0.38, 0.14, 0.10), moss_tip=(0.95, 0.42, 0.15),
        glow=(1.00, 0.45, 0.08)),
    'ULTRAVIOLET': dict(  # purple growth, cyan tips, magenta moss tips
        vine=(0.16, 0.08, 0.34), vine_tip=(0.42, 0.18, 0.72),
        leaf=(0.34, 0.12, 0.66), leaf_tip=(0.10, 0.85, 0.95),
        thorn=(0.85, 0.80, 0.95),
        moss=(0.22, 0.10, 0.45), moss_tip=(0.90, 0.25, 0.85),
        glow=(0.75, 0.20, 1.00)),
    'ACID': dict(  # chartreuse with hot-pink leaf tips
        vine=(0.20, 0.30, 0.05), vine_tip=(0.55, 0.75, 0.10),
        leaf=(0.45, 0.80, 0.08), leaf_tip=(0.95, 0.25, 0.65),
        thorn=(0.90, 0.92, 0.70),
        moss=(0.30, 0.55, 0.08), moss_tip=(0.85, 0.95, 0.25),
        glow=(0.65, 1.00, 0.15)),
    'FROST_SPORE': dict(  # pale cyan, near-white tips
        vine=(0.35, 0.48, 0.52), vine_tip=(0.65, 0.85, 0.88),
        leaf=(0.45, 0.75, 0.78), leaf_tip=(0.92, 0.98, 1.00),
        thorn=(0.95, 0.97, 1.00),
        moss=(0.40, 0.62, 0.60), moss_tip=(0.85, 0.95, 0.92),
        glow=(0.45, 0.90, 1.00)),
}

def rand_tangent(rng, normal):
    for _ in range(12):
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
        v -= normal * v.dot(normal)
        if v.length > 1e-5:
            return v.normalized()
    return Vector((1, 0, 0)).cross(normal).normalized()

def rot_around(v, axis, ang):
    return v.copy() if abs(ang) < 1e-9 else _rot(v, axis, ang)

def _rot(v, axis, ang):
    from mathutils import Matrix
    return Matrix.Rotation(ang, 3, axis) @ v

def hash3(x, y, z):
    n = math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453
    return n - math.floor(n)

def value_noise(p, scale):
    """Trilinear value noise in [0,1] -- moss clumping."""
    x, y, z = p.x * scale, p.y * scale, p.z * scale
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    xf, yf, zf = x - xi, y - yi, z - zi
    u = xf * xf * (3 - 2 * xf); v = yf * yf * (3 - 2 * yf); w = zf * zf * (3 - 2 * zf)
    def L(a, b, t): return a + (b - a) * t
    return L(L(L(hash3(xi, yi, zi), hash3(xi+1, yi, zi), u),
               L(hash3(xi, yi+1, zi), hash3(xi+1, yi+1, zi), u), v),
             L(L(hash3(xi, yi, zi+1), hash3(xi+1, yi, zi+1), u),
               L(hash3(xi, yi+1, zi+1), hash3(xi+1, yi+1, zi+1), u), v), w)

# ---------------- materials ----------------
def section_mat(name, recipe, p, color, tip_color=None, glow_color=None):
    """Shared BioForge material (bf_make_material, owner weird_overgrowth)
    with this addon's gradient graph rebuilt on top: base colour (the
    material colour dial, seeded from the palette) -> tip colour driven
    by the float 'mixf' attribute, multiplied by the 'Col' vertex
    attribute. Optional emission driven by the float 'glow' attribute
    (vine top stripe) through the BFVeinGain node. Gloss/subsurface come
    from the Materials accordion dials via _bf_apply -- Base Color is
    link-driven there, so the palette gradient is never stomped."""
    mat = bf_make_material(name, recipe, p, owner=BF_OWNER,
                           color_override=color)
    nt = mat.node_tree; nt.nodes.clear()
    def N(t, x, y):
        n = nt.nodes.new(t); n.location = (x, y); return n
    def L(a, ao, b, bi): nt.links.new(a.outputs[ao], b.inputs[bi])
    out = N("ShaderNodeOutputMaterial", 420, 0)
    bsdf = N("ShaderNodeBsdfPrincipled", 180, 0)
    L(bsdf, "BSDF", out, "Surface")
    # Export-safe base (2026-12-18 Godot grey-vine fix): glTF cannot
    # carry the old palette-gradient x Col-shade graph -- it exported
    # baseColorFactor white x grey shade = grey vines. The palette
    # gradient is now baked into Col at grow time (mesh_object bake=)
    # and Col rides a VertexColor node straight to Base Color, which
    # exports as COLOR_0 final colour. Live colour-dial moves rescale
    # Col in _sync_material_nodes (bf_bake_base records what's baked).
    mat["bf_bake_base"] = [float(c) for c in color[:3]]
    mat["bf_bake_tip"] = [float(c) for c in (tip_color or color)[:3]]
    # Col normalized variation x palette base (bf_wire_vertex_base):
    # base exports as baseColorFactor, plain Godot 4.7 shows colour
    # (importer ignores COLOR_0 albedo).
    bf_wire_vertex_base(nt, bsdf, tuple(color[:3]))
    mat["bf_vertex_color"] = True
    if glow_color is not None:
        # Constant dim emission only: linked Emission Strength
        # graph folds to emissiveFactor [1,1,1] in Blender 5.3
        # exporter. glow attribute exports for feel_office.
        bsdf.inputs["Emission Color"].default_value = (*(c * 0.06 for c in glow_color[:3]), 1)
        bsdf.inputs["Emission Strength"].default_value = 0.12
    # gloss / subsurface / coat from the recipe + dials (plants matte
    # by recipe default); linked Base Color + Emission Strength survive
    _bf_apply(mat, recipe, p)
    mat.diffuse_color = (*color[:3], 1)
    if recipe == "vine":
        _apply_vein(mat, p)
    return mat

def force_material_preview():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        space.shading.type = 'MATERIAL'
                        try: space.shading.color_type = 'MATERIAL'
                        except Exception: pass

# ---------------- mesh building ----------------
def mesh_object(name, verts, faces, mat, colors=None, glow=None, smooth=True,
                mixf=None, bake=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if colors:
        if bake is not None:
            # bake palette gradient (base->tip by mixf) into the shade
            # colours so Col is FINAL colour (glTF COLOR_0); see
            # section_mat. Shade may exceed 1 (tip tint) -- clamp after.
            base_c, tip_c = bake
            baked = []
            for i, c in enumerate(colors):
                t = mixf[i] if mixf else 0.0
                # normalized variation: shade x gradient / base;
                # material multiplies Col x base (baseColorFactor)
                baked.append(tuple(
                    c[k] * (base_c[k] + (tip_c[k] - base_c[k]) * t)
                    / base_c[k] if base_c[k] > 1e-6 else c[k]
                    for k in range(3)))
            colors = baked
        attr = me.attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        flat = []
        for c in colors:
            flat += (c[0], c[1], c[2], 1.0)  # HDR variation ok
        attr.data.foreach_set("color", flat)
    if mixf is not None:
        attr = me.attributes.new("mixf", 'FLOAT', 'POINT')
        attr.data.foreach_set("value", [clamp(g) for g in mixf])
    if glow is not None:
        attr = me.attributes.new("glow", 'FLOAT', 'POINT')
        attr.data.foreach_set("value", glow)
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob[TAG] = True
    return ob

def get_collection():
    coll = bpy.data.collections.get(COLL)
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        bpy.context.scene.collection.children.link(coll)
    return coll

def clear_overgrowth():
    n = 0
    for ob in list(bpy.data.objects):
        if ob.get(TAG):
            me = ob.data if ob.type == 'MESH' else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)
            n += 1
    return n

def resolve_target(p):
    """Active/selected mesh wins; fall back to the remembered target so
    slider regrows work after the selection moves to generated parts."""
    ctx = bpy.context
    cand = []
    if ctx.view_layer.objects.active:
        cand.append(ctx.view_layer.objects.active)
    cand += list(ctx.selected_objects)
    for ob in cand:
        if ob and ob.type == 'MESH' and not ob.get(TAG):
            return ob
    if p.target_name:
        ob = bpy.data.objects.get(p.target_name)
        if ob and ob.type == 'MESH':
            return ob
    return None

# ---------------- surface ----------------
class Surface:
    """Evaluated target mesh in world space: BVH for projection,
    area-weighted triangle sampling for seeds / moss.

    Faceted-target smoothing: per-vertex normals (area-weighted average
    of adjacent faces) are barycentrically interpolated at every
    sample/projection point and blended with the flat face normal by
    `smoothing` (0 = old faceted behaviour, 1 = fully smooth). Growth
    orientation then turns gradually across a low-poly target instead of
    snapping at each facet edge. Positions still sit on the real mesh."""
    def __init__(self, target, smoothing=0.7):
        self.smoothing = clamp(smoothing)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = target.evaluated_get(dg)
        me = ev.to_mesh()
        mw = target.matrix_world
        self.verts = [mw @ v.co for v in me.vertices]
        self.tris = []       # (a, b, c) world positions
        self.tri_idx = []    # (ia, ib, ic) vertex indices, parallel
        self.cum = []
        total = 0.0
        vnorm = [Vector() for _ in self.verts]
        for poly in me.polygons:
            idx = list(poly.vertices)
            for i in range(1, len(idx) - 1):
                tri = (idx[0], idx[i], idx[i + 1])
                a, b, c = (self.verts[tri[0]], self.verts[tri[1]],
                           self.verts[tri[2]])
                area = (b - a).cross(c - a).length * 0.5
                if area <= 0:
                    continue
                total += area
                self.tris.append((a, b, c))
                self.tri_idx.append(tri)
                self.cum.append(total)
                # area-weighted face normal into each corner vertex
                w = (b - a).cross(c - a)  # length = 2*area
                for vi in tri:
                    vnorm[vi] += w
        self.total_area = total
        self.face_norm = []
        for a, b, c in self.tris:
            fn = (b - a).cross(c - a)
            self.face_norm.append(fn.normalized() if fn.length > 1e-12
                                  else Vector((0, 0, 1)))
        self.vnorm = [(n.normalized() if n.length > 1e-9
                       else Vector((0, 0, 1))) for n in vnorm]
        # BVH over the same triangles, so find_nearest's face index maps
        # straight back to tri_idx for barycentric normal interpolation
        self.bvh = BVHTree.FromPolygons([tuple(v) for v in self.verts],
                                        self.tri_idx)
        ev.to_mesh_clear()
        bb = [mw @ Vector(c) for c in target.bound_box]
        self.center = sum(bb, Vector()) / 8.0
        self.diag = max((bb[i] - bb[j]).length
                        for i in range(8) for j in range(i)) or 1.0

    def _normal(self, tri_i, wa, wb, wc):
        """Face normal blended toward the interpolated vertex normal."""
        face = self.face_norm[tri_i]
        if self.smoothing <= 0.0:
            return face
        ia, ib, ic = self.tri_idx[tri_i]
        smooth = (self.vnorm[ia] * wa + self.vnorm[ib] * wb
                  + self.vnorm[ic] * wc)
        if smooth.length < 1e-9 or smooth.dot(face) < 0:
            return face  # degenerate / flipped: trust the face
        n = face.lerp(smooth.normalized(), self.smoothing)
        return n.normalized() if n.length > 1e-9 else face

    def sample(self, rng):
        r = rng.random() * self.total_area
        lo, hi = 0, len(self.cum) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if self.cum[mid] < r: lo = mid + 1
            else: hi = mid
        a, b, c = self.tris[lo]
        u, v = rng.random(), rng.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        pos = a + (b - a) * u + (c - a) * v
        return pos, self._normal(lo, 1 - u - v, u, v)

    def project(self, pos):
        loc, _normal, idx, _d = self.bvh.find_nearest(pos)
        if loc is None or idx is None or idx >= len(self.tris):
            return pos, Vector((0, 0, 1))
        # barycentric weights of the projected point in its triangle
        a, b, c = self.tris[idx]
        v0, v1, v2 = b - a, c - a, loc - a
        d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
        d20, d21 = v2.dot(v0), v2.dot(v1)
        denom = d00 * d11 - d01 * d01
        if abs(denom) < 1e-14:
            return loc, self._normal(idx, 1, 0, 0)
        wb = min(1.0, max(0.0, (d11 * d20 - d01 * d21) / denom))
        wc = min(1.0, max(0.0, (d00 * d21 - d01 * d20) / denom))
        wa = min(1.0, max(0.0, 1 - wb - wc))
        return loc, self._normal(idx, wa, wb, wc)

# ---------------- vine root-walk ----------------
def grow_vine_paths(surf, p, rng):
    """Returns list of paths; each path = [(pos, normal, heading, radius)].

    Self-avoidance (light): every stepped point goes into a spatial hash;
    each new step is repelled from hashed points within ~1.5 steps --
    other vines, older parts of its own vine -- so dense growth spreads
    and braids less through itself. It's steering, not collision: a
    determined vine can still cross, it just prefers not to.
    """
    diag = surf.diag
    step = diag * 0.021
    base_r = diag * 0.0135 * p.vine_thickness
    paths = []
    budget = [520]  # hard cap on paths, keeps sliders snappy
    avoid = getattr(p, "vine_avoidance", 0.0)
    cell = step * 1.6
    repel_r = step * 1.6
    grid = {}  # (ix,iy,iz) -> [(pos, path_uid, step_index, parent_uid)]
    uid_seq = [0]

    def cell_of(pos):
        return (math.floor(pos.x / cell), math.floor(pos.y / cell),
                math.floor(pos.z / cell))

    def hash_add(pos, uid, i, parent_uid):
        if avoid > 0:
            grid.setdefault(cell_of(pos), []).append(
                (pos.copy(), uid, i, parent_uid))

    def repulsion(pos, normal, uid, i, parent_uid):
        if avoid <= 0:
            return Vector()
        force = Vector()
        cx, cy, cz = cell_of(pos)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for other, ouid, oi, oparent in grid.get((cx + dx, cy + dy, cz + dz), ()):
                        if ouid == uid and oi > i - 10:
                            continue  # own recent trail isn't an obstacle
                        if ouid == parent_uid and i < 5:
                            continue  # a branch starts on its parent
                        if oparent == uid and oi < 5:
                            continue  # ...and the parent ignores that start
                        delta = pos - other
                        d = delta.length
                        if 1e-9 < d < repel_r:
                            w = (1 - d / repel_r) ** 2
                            force += delta / d * w
        force -= normal * force.dot(normal)  # steer along the surface
        if force.length > 1.5:
            force = force.normalized() * 1.5
        return force

    def walk(pos, normal, heading, steps, r0, depth, parent_uid=-1):
        if budget[0] <= 0 or steps < 3:
            return
        budget[0] -= 1
        uid_seq[0] += 1
        uid = uid_seq[0]
        curl = rng.gauss(0, 0.55) * p.vine_wander  # per-vine handedness
        raw = []  # (surface pos, normal, heading, radius) before smoothing
        for i in range(steps):
            t = i / max(1, steps - 1)
            r = max(diag * 0.0016,
                    r0 * ((1 - t) ** 0.65) * (1 + 0.16 * math.sin(i * 1.7 + depth))
                    * min(1.0, 0.30 + 0.35 * i))  # root ramps in, no blunt cut
            raw.append((pos.copy(), normal.copy(), heading.copy(), r))
            if i % 2 == 0:
                hash_add(pos, uid, i, parent_uid)
            # branch: side shoot, thinner + shorter, wanders harder
            if (depth < p.branch_depth and 3 < i < steps - 4
                    and rng.random() < 0.055 + 0.02 * depth):
                side = 1 if rng.random() < 0.5 else -1
                bh = rot_around(heading, normal,
                                side * rng.uniform(0.55, 1.05))
                walk(pos, normal, bh,
                     int(steps * rng.uniform(0.32, 0.55) * (1 - t * 0.6)),
                     r * 0.62, depth + 1, parent_uid=uid)
            # wander: random turn + curl bias + climb + avoidance,
            # then re-project onto the surface
            turn = (rng.gauss(0, 0.34) + curl * 0.16) * p.vine_wander
            heading = rot_around(heading, normal, turn)
            if p.climb:
                up = Vector((0, 0, 1))
                up -= normal * up.dot(normal)
                if up.length > 1e-4:
                    heading = (heading + up.normalized() * p.climb * 0.14).normalized()
            if avoid > 0:
                push = repulsion(pos, normal, uid, i, parent_uid)
                if push.length > 1e-6:
                    heading = (heading + push * avoid * 0.85).normalized()
            cand = pos + heading * step
            pos, normal = surf.project(cand)
            heading -= normal * heading.dot(normal)
            if heading.length < 1e-5:
                heading = rand_tangent(rng, normal)
            else:
                heading.normalize()
        if len(raw) < 3:
            return
        # Projection smoothing: relax the walked polyline toward its
        # neighbours and re-project, so facet kinks on a low-poly target
        # round off instead of segmenting the vine. Amount follows the
        # surface-smoothing slider; endpoints stay put (roots/tips).
        sm = surf.smoothing
        if sm > 0.01 and len(raw) > 4:
            for _pass in range(1):
                relaxed = [raw[0]]
                for i in range(1, len(raw) - 1):
                    mid = (raw[i - 1][0] + raw[i + 1][0]) * 0.5
                    moved = raw[i][0].lerp(mid, 0.50 * sm)
                    npos, nnormal = surf.project(moved)
                    relaxed.append((npos, nnormal, raw[i][2], raw[i][3]))
                relaxed.append(raw[-1])
                raw = relaxed
            # headings from the smoothed polyline, kept tangent
            fixed = []
            for i, (pos_i, normal_i, _h, r) in enumerate(raw):
                nxt = raw[min(i + 1, len(raw) - 1)][0]
                prv = raw[max(i - 1, 0)][0]
                h = nxt - prv
                h -= normal_i * h.dot(normal_i)
                if h.length < 1e-6:
                    h = _h
                else:
                    h.normalize()
                fixed.append((pos_i, normal_i, h, r))
            raw = fixed
        paths.append([(pos_i + normal_i * r * 0.55, normal_i, h, r)
                      for pos_i, normal_i, h, r in raw])

    for _ in range(p.vine_count):
        pos, normal = surf.sample(rng)
        # prefer starting low when climbing, so vines have somewhere to go
        if p.climb > 0.15:
            for _try in range(6):
                if pos.z < surf.center.z + surf.diag * 0.18:
                    break
                pos, normal = surf.sample(rng)
        steps = int(rng.uniform(0.75, 1.25) * 52 * p.vine_length)
        walk(pos, normal, rand_tangent(rng, normal), steps, base_r, 0)
    return paths

def build_vines(paths, p, rng):
    verts, faces, colors, glow, mixf = [], [], [], [], []
    SIDES = 6
    for pts in paths:
        start = len(verts)
        n = len(pts)
        tint = rng.uniform(0.82, 1.05)
        for i, (pos, normal, heading, r) in enumerate(pts):
            t = i / max(1, n - 1)
            side = heading.cross(normal)
            if side.length < 1e-5:
                side = Vector((1, 0, 0))
            side.normalize()
            shade = tint * (0.62 + 0.5 * t)  # dark root -> pale tip
            for k in range(SIDES):
                a = 2 * math.pi * k / SIDES
                dirv = side * math.cos(a) + normal * math.sin(a)
                verts.append(pos + dirv * r)
                colors.append((shade, shade * (0.95 + 0.1 * t), shade * 0.9))
                mixf.append(t)  # root colour -> tip colour
                # glow stripe along the top of the vine
                top = max(0.0, math.sin(a)) ** 8
                glow.append(top * p.glow_strength if p.glow_on else 0.0)
        for i in range(n - 1):
            for k in range(SIDES):
                a0 = start + i * SIDES + k
                a1 = start + i * SIDES + (k + 1) % SIDES
                faces.append((a0, a1, a1 + SIDES, a0 + SIDES))
        # tip cap
        pos, normal, heading, r = pts[-1]
        tip = len(verts)
        verts.append(pos + heading * r * 2.2)
        colors.append((tint * 1.1,) * 3); glow.append(0.0); mixf.append(1.0)
        ring = start + (n - 1) * SIDES
        for k in range(SIDES):
            faces.append((ring + k, ring + (k + 1) % SIDES, tip))
    return verts, faces, colors, glow, mixf

# ---------------- leaves + thorns (stamped along vines) ----------------
def vine_points(paths):
    out = []
    for pts in paths:
        for i in range(2, len(pts) - 1):
            out.append(pts[i])
    return out

def build_leaves(paths, surf, p, rng):
    """Alien leaf shapes on a parametric grid (t along, u across -1..1).

    Blend sliders, all 0..1 and combinable:
      fork    -- tip splits into two splayed prongs with a V notch
      ribbon  -- long narrow strap, near-uniform width, wavy + twisting
      fan     -- wide wedge opening toward a scalloped, ribbed tip
    Plus length / width multipliers, pointiness (spear tip vs blunt),
    serration (saw-tooth edges) and the original curl. Each leaf jitters
    its blend amounts a little so a plant isn't stamped clones.
    """
    verts, faces, colors, mixf = [], [], [], []
    if p.leaf_count <= 0:
        return verts, faces, colors, mixf
    spots = vine_points(paths)
    if not spots:
        return verts, faces, colors, mixf
    diag = surf.diag
    SEG = 7    # rows along the leaf
    ACROSS = 6  # columns across (u = -1..1)
    COLS = []
    for _j in range(ACROSS + 1):
        _u = _j / ACROSS * 2 - 1
        COLS.append((_u, abs(_u), smoothstep(0.55, 1.0, abs(_u)),
                     math.cos(_u * math.pi * 2.5)))
    for _ in range(p.leaf_count):
        pos, normal, heading, r = spots[rng.randrange(len(spots))]
        side = heading.cross(normal).normalized()
        sgn = 1 if rng.random() < 0.5 else -1
        # leaf reaches out sideways + forward, lifted off the surface
        fwd = (side * sgn * rng.uniform(0.65, 1.0)
               + heading * rng.uniform(0.1, 0.55)
               + normal * rng.uniform(0.35, 0.75)).normalized()
        up = normal - fwd * normal.dot(fwd)
        if up.length < 1e-4:
            up = heading.copy()
        up.normalize()
        right = fwd.cross(up).normalized()
        # per-leaf jittered shape dials
        def jit(v):
            return clamp(v * rng.uniform(0.82, 1.18))
        fork = jit(p.leaf_fork)
        ribbon = jit(p.leaf_ribbon)
        fan = jit(p.leaf_fan)
        point = jit(p.leaf_pointiness)
        serr = jit(p.leaf_serration)
        phase = rng.uniform(0, math.tau)
        base_len = diag * 0.058 * p.leaf_size * rng.uniform(0.65, 1.35)
        length = base_len * p.leaf_length * (1 + 0.55 * ribbon)
        width = (base_len * 0.30 * p.leaf_width * rng.uniform(0.85, 1.15)
                 * (1 - 0.52 * ribbon) * (1 + 1.05 * fan)
                 * (1 + 0.35 * fork))
        origin = pos + normal * r * 0.4
        tint = rng.uniform(0.7, 1.12)
        warm = rng.uniform(0.85, 1.1)
        start = len(verts)
        for i in range(SEG + 1):
            t = i / SEG
            # --- width profile along the leaf, per shape, blended ---
            classic = math.sin(math.pi * clamp(0.04 + 0.94 * t)) ** (1.15 + 1.1 * point)
            strap = (0.42 + 0.58 * math.sin(math.pi * clamp(0.10 + 0.72 * t)) ** 0.6)
            strap *= 1 - 0.75 * smoothstep(0.86, 1.0, t) ** 2  # rounded strap end
            wedge = (0.16 + 0.98 * t ** 1.25) * (1 - 0.30 * smoothstep(0.88, 1.0, t))
            profile = lerp(classic, strap, ribbon)
            profile = lerp(profile, wedge, fan)
            profile *= 1 + fork * 0.45 * smoothstep(0.45, 1.0, t)
            if i == 0:
                profile *= 0.25  # narrow petiole base for every shape
            w = width * profile
            # curl: tip bends back down toward the surface; ribbons wave
            lift = length * (0.30 * math.sin(t * math.pi * 0.7)
                             - p.leaf_curl * 0.55 * t * t
                             + ribbon * 0.10 * math.sin(t * 8.0 + phase) * t)
            sway = ribbon * length * 0.10 * math.sin(t * 5.0 + phase) * t
            # serration tooth phase: alternates row to row at the edge
            tooth = 1.0 if i % 2 == 0 else -1.0
            fork_row = fork * 0.40 * smoothstep(0.40, 1.0, t)
            point_row = point * 0.30 * t ** 3 * (1 - fork)
            fan_row = fan * 0.07 * smoothstep(0.7, 1.0, t)
            serr_row = serr * smoothstep(0.08, 0.35, t) \
                * (1 - smoothstep(0.92, 1.0, t))
            for j in range(ACROSS + 1):
                u, au, edge, rib = COLS[j]
                # axial position: fork notch pulls the centre back,
                # pointiness spears the centre forward, fan scallops,
                # serration teeth jut forward/back at the edge
                axial = t
                axial -= fork_row * (1 - au) ** 2
                axial += point_row * (1 - au)
                axial -= fan_row * (0.5 + 0.5 * rib)
                axial += serr_row * 0.035 * tooth * edge
                # lateral: fork prongs splay, serration teeth bite the edge
                dx = u * w
                dx *= 1 + fork * 0.55 * t * t * au
                dx *= 1 + serr_row * 0.55 * tooth * edge
                # height: V-fold midrib, fan ribbing, ribbon twist
                dz = -w * 0.55 * au ** 1.5 * (1 - 0.55 * fan)
                dz += fan * w * 0.22 * rib * t
                dz += ribbon * u * w * 0.9 * math.sin(t * 6.0 + phase)
                vpos = (origin + fwd * (length * axial)
                        + right * (dx + sway) + up * (lift + dz))
                verts.append(vpos)
                shade = tint * (0.72 + 0.48 * t) * (1 - 0.18 * au)
                colors.append((shade * warm, shade, shade * 0.88))
                mixf.append(clamp(t ** 1.35 * (0.70 + 0.50 * au)))  # tips/edges shift colour
        cols = ACROSS + 1
        for i in range(SEG):
            for j in range(ACROSS):
                a = start + i * cols + j
                faces.append((a, a + 1, a + 1 + cols, a + cols))
    return verts, faces, colors, mixf

def build_thorns(paths, surf, p, rng):
    verts, faces, colors, mixf = [], [], [], []
    if p.thorn_density <= 0:
        return verts, faces, colors, mixf
    diag = surf.diag
    SIDES = 6
    count = 0
    for pts in paths:
        for i in range(2, len(pts) - 1):
            if count >= 700:
                break
            if rng.random() > p.thorn_density * 0.34:
                continue
            pos, normal, heading, r = pts[i]
            side = heading.cross(normal).normalized()
            # back-swept: out of the surface, tilted against growth
            dirv = (normal * rng.uniform(0.85, 1.15)
                    - heading * rng.uniform(0.25, 0.6)
                    + side * rng.uniform(-0.3, 0.3)).normalized()
            length = diag * 0.045 * p.thorn_size * rng.uniform(0.6, 1.4)
            br = max(r * 0.55, length * 0.16)
            base_c = pos + normal * r * 0.35
            u = dirv.cross(normal)
            if u.length < 1e-4: u = side.copy()
            u.normalize(); v = dirv.cross(u).normalized()
            start = len(verts)
            tint = rng.uniform(0.85, 1.05)
            # base ring, bent mid ring, tip -- slight hook
            bend = -heading * length * 0.16
            rings = [(base_c, br, 0.55, 0.0),
                     (base_c + dirv * length * 0.55 + bend * 0.4, br * 0.55, 0.85, 0.55)]
            for centre, rr, shade, mf in rings:
                for k in range(SIDES):
                    a = 2 * math.pi * k / SIDES
                    verts.append(centre + (u * math.cos(a) + v * math.sin(a)) * rr)
                    s = tint * shade
                    colors.append((s, s * 0.96, s * 0.88))
                    mixf.append(mf)
            tip = len(verts)
            verts.append(base_c + dirv * length + bend)
            colors.append((tint * 1.08,) * 3)
            mixf.append(1.0)
            for k in range(SIDES):
                k1 = (k + 1) % SIDES
                faces.append((start + k, start + k1, start + SIDES + k1, start + SIDES + k))
                faces.append((start + SIDES + k, start + SIDES + k1, tip))
            count += 1
    return verts, faces, colors, mixf

# ---------------- moss ----------------
def build_moss(surf, p, rng):
    """Moss as clusters, not blobs: each noise-clumped patch is a crowd of
    small overlapping domes (bump count/size from Moss detail) with
    noise-modulated heights, plus leaning 3-sided strands whose tips
    take the moss tip colour. Rim vertices are projected onto the
    surface so cushions hug curves and corners."""
    verts, faces, colors, mixf = [], [], [], []
    if p.moss_coverage <= 0:
        return verts, faces, colors, mixf
    diag = surf.diag
    thick = diag * 0.017 * p.moss_thickness
    want = int(p.moss_coverage * 380)
    placed, tries = 0, 0
    noise_scale = 3.2 / diag
    detail = clamp(getattr(p, "moss_detail", 0.6))
    strands_amt = clamp(getattr(p, "moss_strands", 0.6), 0.0, 2.0)
    while placed < want and tries < want * 14 + 200:
        tries += 1
        pos, normal = surf.sample(rng)
        # clumping: patches gather where the noise is high; coverage
        # lowers the bar. Slight preference for up-facing surfaces.
        n = value_noise(pos, noise_scale) * 0.72 + value_noise(pos, noise_scale * 3.1) * 0.28
        up_bias = 0.10 * (normal.z * 0.5 + 0.5)
        if n + up_bias < 1.02 - p.moss_coverage * 0.95:
            continue
        radius = diag * rng.uniform(0.020, 0.042) * (0.7 + p.moss_coverage * 0.6)
        t1 = rand_tangent(rng, normal)
        t2 = normal.cross(t1).normalized()
        patch_tint = rng.uniform(0.65, 1.1)
        patch_warm = rng.uniform(0.8, 1.15)
        # --- clustered bumps ---
        bumps = int(round(lerp(3, 10, detail) * rng.uniform(0.8, 1.25)))
        bump_centres = []
        for _b in range(bumps):
            # gaussian-ish scatter, denser toward the patch centre
            ang = rng.uniform(0, math.tau)
            dist = radius * abs(rng.gauss(0, 0.48))
            cpos = pos + (t1 * math.cos(ang) + t2 * math.sin(ang)) * dist
            cpos, cn = surf.project(cpos)
            # smaller bumps when detail is high; edge bumps shrink
            br = radius * rng.uniform(0.20, 0.40) * lerp(1.25, 0.72, detail) \
                * (1 - 0.35 * clamp(dist / max(radius, 1e-9)))
            # noise-modulated height: lumpy, not uniform domes
            hn = value_noise(cpos, noise_scale * 9.0)
            height = thick * rng.uniform(0.55, 1.25) * (0.45 + 1.1 * hn)
            bump_centres.append((cpos, cn, br, height))
            bt1 = rand_tangent(rng, cn)
            bt2 = cn.cross(bt1).normalized()
            tint = patch_tint * rng.uniform(0.75, 1.25)
            warm = patch_warm * rng.uniform(0.88, 1.12)
            bump_mix = rng.uniform(0.15, 0.75)  # per-bump colour shift
            SIDES = 5
            start = len(verts)
            verts.append(cpos + cn * height)
            s = tint * rng.uniform(0.95, 1.2)
            colors.append((s * warm, s, s * 0.85))
            mixf.append(bump_mix)
            # inner ring (unprojected, follows bump normal) + projected rim
            for ring_r, ring_h, shade_lo, shade_hi, project_it in (
                    (0.55, 0.62, 0.75, 1.0, False),
                    (1.0, 0.05, 0.45, 0.72, True)):
                for k in range(SIDES):
                    a = 2 * math.pi * k / SIDES + rng.uniform(-0.2, 0.2)
                    rr = br * ring_r * rng.uniform(0.72, 1.22)
                    rim = cpos + (bt1 * math.cos(a) + bt2 * math.sin(a)) * rr
                    if project_it:
                        rim, rn = surf.project(rim)
                    else:
                        rn = cn
                    h_jit = rng.uniform(0.5, 1.5) if ring_h > 0.2 else rng.uniform(0.2, 1.0)
                    verts.append(rim + rn * height * ring_h * h_jit
                                 - rn * thick * 0.06)  # rim tucked in
                    s = tint * rng.uniform(shade_lo, shade_hi)
                    colors.append((s * warm, s, s * 0.85))
                    mixf.append(bump_mix * ring_h)
            for k in range(SIDES):
                k1 = (k + 1) % SIDES
                faces.append((start, start + 1 + k, start + 1 + k1))
                faces.append((start + 1 + k, start + 1 + SIDES + k,
                              start + 1 + SIDES + k1, start + 1 + k1))
        # --- strands: tiny leaning spikes rising off the bumps ---
        n_strands = int(round(strands_amt * rng.uniform(6, 13)))
        for _s in range(n_strands):
            if not bump_centres:
                break
            cpos, cn, br, height = bump_centres[rng.randrange(len(bump_centres))]
            st1 = rand_tangent(rng, cn)
            st2 = cn.cross(st1).normalized()
            base = (cpos + (st1 * rng.uniform(-0.5, 0.5)
                            + st2 * rng.uniform(-0.5, 0.5)) * br
                    + cn * height * rng.uniform(0.35, 0.8))
            lean = (st1 * rng.uniform(-0.55, 0.55)
                    + st2 * rng.uniform(-0.55, 0.55))
            slen = thick * rng.uniform(0.8, 1.9) * (0.55 + 0.35 * strands_amt)
            srad = max(diag * 0.0011, br * 0.10)
            tint = patch_tint * rng.uniform(0.8, 1.2)
            start = len(verts)
            for k in range(3):
                a = 2 * math.pi * k / 3 + rng.uniform(0, math.tau)
                verts.append(base + (st1 * math.cos(a) + st2 * math.sin(a)) * srad
                             - cn * thick * 0.25)  # base embedded
                s = tint * 0.7
                colors.append((s * patch_warm, s, s * 0.85))
                mixf.append(0.25)
            verts.append(base + cn * slen + lean * slen * 0.55)
            s = tint * 1.15
            colors.append((s * patch_warm, s, s * 0.85))
            mixf.append(1.0)  # strand tips take the tip colour
            for k in range(3):
                faces.append((start + k, start + (k + 1) % 3, start + 3))
        placed += 1
    return verts, faces, colors, mixf

# ---------------- build ----------------
def build(p, target=None):
    target = target or resolve_target(p)
    if target is None:
        return None, "Select a mesh first, then Grow"
    surf = Surface(target, smoothing=p.surface_smoothing)
    if not surf.tris:
        return None, f"'{target.name}' has no faces to grow on"
    p.target_name = target.name
    if not _mat_synced[0]:
        # first grow: palette colours seed the material dials (after
        # that, dial hand-edits survive regrows -- last edit wins)
        _applying_palette[0] = True
        try:
            _sync_dials_from_palette(p)
        finally:
            _applying_palette[0] = False
    rng = random.Random(p.seed)
    clear_overgrowth()
    coll = get_collection()

    paths = grow_vine_paths(surf, p, rng)
    parts = []
    v, f, c, g, mf = build_vines(paths, p, rng)
    if f:
        parts.append(_tag_part(mesh_object(
            "Overgrowth_Vines", v, f,
            section_mat("Overgrowth_Vine", "vine", p,
                        tuple(p.mat_vine_color),
                        glow_color=(tuple(p.mat_vein_color)
                                    if p.glow_on else None),
                        tip_color=p.vine_tip_color),
            colors=c, glow=g, mixf=mf,
            bake=(tuple(p.mat_vine_color), tuple(p.vine_tip_color))),
            "vein", "vine",
            feel="sinewy"))
    v, f, c, mf = build_leaves(paths, surf, p, rng)
    if f:
        parts.append(_tag_part(mesh_object(
            "Overgrowth_Leaves", v, f,
            section_mat("Overgrowth_Leaf", "leaf", p,
                        tuple(p.mat_leaf_color),
                        tip_color=p.leaf_tip_color),
            colors=c, mixf=mf,
            bake=(tuple(p.mat_leaf_color), tuple(p.leaf_tip_color))),
            "leaf", "leaf"))
    v, f, c, mf = build_thorns(paths, surf, p, rng)
    if f:
        parts.append(_tag_part(mesh_object(
            "Overgrowth_Thorns", v, f,
            section_mat("Overgrowth_Thorn", "bone", p,
                        tuple(p.mat_bone_color),
                        tip_color=p.thorn_tip_color),
            colors=c, mixf=mf,
            bake=(tuple(p.mat_bone_color), tuple(p.thorn_tip_color))),
            "bone", "thorn"))
    v, f, c, mf = build_moss(surf, p, rng)
    if f:
        parts.append(_tag_part(mesh_object(
            "Overgrowth_Moss", v, f,
            section_mat("Overgrowth_Moss", "moss", p,
                        tuple(p.mat_moss_color),
                        tip_color=p.moss_tip_color),
            colors=c, mixf=mf,
            bake=(tuple(p.mat_moss_color), tuple(p.moss_tip_color))),
            "moss", "moss"))
    for ob in parts:
        coll.objects.link(ob)
    # Safety net: tag anything in the generated collection a builder
    # forgot (from its material's recipe). Skipped if the user's
    # target itself sits in that collection -- the target is never
    # tagged, and every generated part above is already tagged.
    if target.name not in coll.objects:
        bf_tag_collection(coll, owner=BF_OWNER)
    # bf_make_material's folder scan refreshes owner materials as each
    # section is built, resetting the vine subsurface to the vine dial
    # alone; re-apply gradient bases + vein contribution once at the end
    _sync_material_nodes(p)
    force_material_preview()
    stats = (f"{len(paths)} vine paths on '{target.name}' "
             f"({sum(len(x) for x in paths)} steps)")
    return parts, stats

# ---------------- properties / UI ----------------
_timer = [None]
def schedule_rebuild(self, context):
    p = context.scene.weird_overgrowth
    if not p.live_update:
        return
    if not any(ob.get(TAG) for ob in bpy.data.objects):
        return  # nothing grown yet -- don't spawn on slider touch
    if _timer[0] is not None:
        try: bpy.app.timers.unregister(_timer[0])
        except Exception: pass
    def cb():
        _timer[0] = None
        build(context.scene.weird_overgrowth)
        return None
    _timer[0] = cb
    bpy.app.timers.register(cb, first_interval=0.4)

F = bpy.props.FloatProperty; I = bpy.props.IntProperty
B = bpy.props.BoolProperty; C = bpy.props.FloatVectorProperty
S = bpy.props.StringProperty; E = bpy.props.EnumProperty

def apply_palette(self, context):
    """Palette preset -> write all colour props (base + tip + glow).
    Alien presets also switch glow veins on so the colour shows."""
    pal = PALETTES.get(self.palette)
    if pal is None:  # CUSTOM: leave colours as they are
        schedule_rebuild(self, context)
        return
    _applying_palette[0] = True
    try:
        for key, srgb_col in pal.items():
            setattr(self, key + "_color", (*srgb(srgb_col), 1.0))
        # thorn tips: paler version of the thorn colour
        pale = tuple(lerp(v, 1.0, 0.55) for v in pal['thorn'])
        self.thorn_tip_color = (*srgb(pale), 1.0)
        if self.palette != 'VERDANT':
            self.glow_on = True
        _sync_dials_from_palette(self)  # palette colours win over dials
    finally:
        _applying_palette[0] = False
    schedule_rebuild(self, context)

def color_changed(self, context):
    # hand-editing a colour means the preset no longer describes it
    if _applying_palette[0]:
        schedule_rebuild(self, context)
        return
    if self.palette != 'CUSTOM':
        _applying_palette[0] = True
        try:
            self.palette = 'CUSTOM'
        finally:
            _applying_palette[0] = False
    # feed the edited base/glow colour into its material dial (only the
    # one that changed vs the snapshot, so a material-dial hand edit on
    # another component isn't reverted); tips have no dial
    snap = _last_palette_colors[0]
    _applying_palette[0] = True
    try:
        for prop, dial in _PALETTE_TO_DIAL.items():
            cur = tuple(getattr(self, prop)[:3])
            if snap is None or any(abs(cur[i] - snap[prop][i]) > 1e-6
                                   for i in range(3)):
                setattr(self, dial, cur)
        _mat_synced[0] = True
        _snapshot_palette_colors(self)
    finally:
        _applying_palette[0] = False
    schedule_rebuild(self, context)

class WeirdOvergrowthProps(bpy.types.PropertyGroup):
    target_name: S(name="Target", default="")
    live_update: B(name="Live regrow on slider change", default=True)
    seed: I(name="Seed", default=20261216, min=0, max=99999999,
            update=schedule_rebuild)
    surface_smoothing: F(
        name="Surface smoothing", default=0.7, min=0.0, max=1.0,
        description="Smooths growth orientation over faceted/low-poly "
                    "targets (0 = hug every facet, 1 = fully smooth)",
        update=schedule_rebuild)
    # vines
    vine_count: I(name="Vine count", default=14, min=0, max=80,
                  update=schedule_rebuild)
    vine_length: F(name="Vine length", default=1.0, min=0.15, max=3.0,
                   update=schedule_rebuild)
    vine_wander: F(name="Vine wander", default=1.0, min=0.0, max=2.5,
                   description="How much vines meander like roots",
                   update=schedule_rebuild)
    branch_depth: I(name="Branch depth", default=2, min=0, max=4,
                    update=schedule_rebuild)
    vine_thickness: F(name="Vine thickness", default=1.0, min=0.2, max=3.5,
                      update=schedule_rebuild)
    climb: F(name="Climb (up bias)", default=0.35, min=0.0, max=1.5,
             description="Vines prefer growing upward; seeds start low",
             update=schedule_rebuild)
    vine_avoidance: F(
        name="Vine self-avoidance", default=0.8, min=0.0, max=2.0,
        description="Vines steer away from nearby vines (and their own "
                    "older trail) instead of braiding through them",
        update=schedule_rebuild)
    # thorns
    thorn_density: F(name="Thorn density", default=0.45, min=0.0, max=1.0,
                     update=schedule_rebuild)
    thorn_size: F(name="Thorn size", default=1.0, min=0.2, max=3.0,
                  update=schedule_rebuild)
    # leaves: count/size/curl plus alien shape blend dials
    leaf_count: I(name="Leaf count", default=300, min=0, max=900,
                  update=schedule_rebuild)
    leaf_size: F(name="Leaf size", default=1.0, min=0.2, max=3.0,
                 update=schedule_rebuild)
    leaf_length: F(name="Leaf length", default=1.0, min=0.25, max=3.0,
                   description="Length multiplier (width stays put)",
                   update=schedule_rebuild)
    leaf_width: F(name="Leaf width", default=1.0, min=0.15, max=3.0,
                  description="Width multiplier (length stays put)",
                  update=schedule_rebuild)
    leaf_pointiness: F(name="Pointiness", default=0.35, min=0.0, max=1.0,
                       description="0 = blunt rounded tip, 1 = spear point",
                       update=schedule_rebuild)
    leaf_serration: F(name="Serration", default=0.0, min=0.0, max=1.0,
                      description="Saw-tooth leaf edges",
                      update=schedule_rebuild)
    leaf_fork: F(name="Fork (split tip)", default=0.0, min=0.0, max=1.0,
                 description="Tip splits into two splayed prongs",
                 update=schedule_rebuild)
    leaf_ribbon: F(name="Ribbon (strap)", default=0.0, min=0.0, max=1.0,
                   description="Long narrow wavy twisting strap leaf",
                   update=schedule_rebuild)
    leaf_fan: F(name="Fan", default=0.0, min=0.0, max=1.0,
                description="Wide ribbed wedge with a scalloped tip",
                update=schedule_rebuild)
    leaf_curl: F(name="Leaf curl", default=0.45, min=0.0, max=1.5,
                 description="Tips bend back down toward the surface",
                 update=schedule_rebuild)
    # moss
    moss_coverage: F(name="Moss coverage", default=0.45, min=0.0, max=1.0,
                     update=schedule_rebuild)
    moss_thickness: F(name="Moss thickness", default=1.0, min=0.1, max=3.5,
                      update=schedule_rebuild)
    moss_detail: F(name="Moss detail (bumps)", default=0.6, min=0.0, max=1.0,
                   description="Higher = more, smaller clustered bumps "
                               "per cushion instead of one blob",
                   update=schedule_rebuild)
    moss_strands: F(name="Moss strands", default=0.6, min=0.0, max=2.0,
                    description="Tiny leaning spikes rising off the moss; "
                                "tips take the moss tip colour",
                    update=schedule_rebuild)
    # glow + colours (defaults = Verdant palette, linear)
    palette: E(name="Palette", default='VERDANT', update=apply_palette,
               items=(('CUSTOM', "Custom", "Your own colours below"),
                      ('VERDANT', "Verdant (earth)", "Earthy greens"),
                      ('ABYSSAL', "Abyssal (alien)", "Deep-sea teal, violet leaf tips"),
                      ('EMBER', "Ember (alien)", "Rust vines, flame-tipped leaves"),
                      ('ULTRAVIOLET', "Ultraviolet (alien)", "Purple growth, cyan tips"),
                      ('ACID', "Acid (alien)", "Chartreuse, hot-pink leaf tips"),
                      ('FROST_SPORE', "Frost Spore (alien)", "Pale cyan, near-white tips")))
    glow_on: B(name="Glow veins", default=False, update=schedule_rebuild)
    glow_strength: F(name="Glow strength", default=1.1, min=0.0, max=4.0,
                     update=schedule_rebuild)
    vine_color: C(name="Vine", subtype='COLOR', size=4,
                  default=(0.022, 0.047, 0.010, 1), min=0, max=1,
                  update=color_changed)
    vine_tip_color: C(name="Vine tip", subtype='COLOR', size=4,
                      default=(0.1005, 0.196, 0.0272, 1), min=0, max=1,
                      update=color_changed)
    leaf_color: C(name="Leaf", subtype='COLOR', size=4,
                  default=(0.0153, 0.1473, 0.0174, 1), min=0, max=1,
                  update=color_changed)
    leaf_tip_color: C(name="Leaf tip", subtype='COLOR', size=4,
                      default=(0.1706, 0.477, 0.0397, 1), min=0, max=1,
                      update=color_changed)
    thorn_color: C(name="Thorn", subtype='COLOR', size=4,
                   default=(0.5705, 0.448, 0.233, 1), min=0, max=1,
                   update=color_changed)
    thorn_tip_color: C(name="Thorn tip", subtype='COLOR', size=4,
                       default=(0.80, 0.72, 0.55, 1), min=0, max=1,
                       update=color_changed)
    moss_color: C(name="Moss", subtype='COLOR', size=4,
                  default=(0.0331, 0.1193, 0.0153, 1), min=0, max=1,
                  update=color_changed)
    moss_tip_color: C(name="Moss tip / strands", subtype='COLOR', size=4,
                      default=(0.196, 0.3931, 0.047, 1), min=0, max=1,
                      update=color_changed)
    glow_color: C(name="Glow", subtype='COLOR', size=4,
                  default=(0.0509, 0.89, 0.1005, 1), min=0, max=1,
                  update=color_changed)

# Shared BioForge material dials merged into the same PropertyGroup.
# No recipe list: dials are pre-registered for every embedded recipe, so
# a folder .json overriding any of them (not just RECIPES_USED) always
# has sliders; the accordion itself shows RECIPES_USED + folder extras,
# present-only once pieces are tagged.
WeirdOvergrowthProps.__annotations__.update(
    bf_material_annotations(update=_mat_update))

class WEIRDOVERGROWTH_OT_grow(bpy.types.Operator):
    bl_idname = "weird_overgrowth.grow"; bl_label = "Grow Overgrowth"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        parts, msg = build(context.scene.weird_overgrowth)
        self.report({'INFO'} if parts else {'WARNING'}, msg)
        return {'FINISHED'} if parts else {'CANCELLED'}

class WEIRDOVERGROWTH_OT_clear(bpy.types.Operator):
    bl_idname = "weird_overgrowth.clear"; bl_label = "Clear Overgrowth"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        n = clear_overgrowth()
        self.report({'INFO'}, f"Cleared {n} overgrowth objects (target untouched)")
        return {'FINISHED'}

class _Panel(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'
    bl_category = "Weird Overgrowth"
    def props(self, context): return context.scene.weird_overgrowth
    def draw_props(self, layout, p, keys):
        for k in keys: layout.prop(p, k)

class WEIRDOVERGROWTH_PT_main(_Panel):
    bl_idname = "WEIRDOVERGROWTH_PT_main"; bl_label = "Weird Overgrowth"
    def draw(self, context):
        p = self.props(context)
        lay = self.layout
        lay.operator("weird_overgrowth.grow", icon='OUTLINER_OB_CURVE')
        lay.operator("weird_overgrowth.clear", icon='TRASH')
        if p.target_name:
            lay.label(text=f"Growing on: {p.target_name}", icon='MESH_DATA')
        else:
            lay.label(text="Select a mesh, then Grow", icon='INFO')
        lay.prop(p, "live_update")
        lay.prop(p, "seed")
        lay.prop(p, "surface_smoothing")

class WEIRDOVERGROWTH_PT_vines(_Panel):
    bl_idname = "WEIRDOVERGROWTH_PT_vines"; bl_label = "Vines"
    bl_parent_id = "WEIRDOVERGROWTH_PT_main"
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("vine_count", "vine_length", "vine_wander",
                         "branch_depth", "vine_thickness", "climb",
                         "vine_avoidance"))

class WEIRDOVERGROWTH_PT_thorns(_Panel):
    bl_idname = "WEIRDOVERGROWTH_PT_thorns"; bl_label = "Thorns"
    bl_parent_id = "WEIRDOVERGROWTH_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("thorn_density", "thorn_size"))

class WEIRDOVERGROWTH_PT_leaves(_Panel):
    bl_idname = "WEIRDOVERGROWTH_PT_leaves"; bl_label = "Leaves"
    bl_parent_id = "WEIRDOVERGROWTH_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("leaf_count", "leaf_size", "leaf_length",
                         "leaf_width", "leaf_pointiness", "leaf_serration",
                         "leaf_fork", "leaf_ribbon", "leaf_fan",
                         "leaf_curl"))

class WEIRDOVERGROWTH_PT_moss(_Panel):
    bl_idname = "WEIRDOVERGROWTH_PT_moss"; bl_label = "Moss"
    bl_parent_id = "WEIRDOVERGROWTH_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("moss_coverage", "moss_thickness",
                         "moss_detail", "moss_strands"))

class WEIRDOVERGROWTH_PT_colours(_Panel):
    bl_idname = "WEIRDOVERGROWTH_PT_colours"; bl_label = "Glow + Colours"
    bl_parent_id = "WEIRDOVERGROWTH_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("palette", "glow_on", "glow_strength",
                         "vine_color", "vine_tip_color",
                         "leaf_color", "leaf_tip_color",
                         "thorn_color", "thorn_tip_color",
                         "moss_color", "moss_tip_color",
                         "glow_color"))

class WEIRDOVERGROWTH_PT_materials(_Panel):
    bl_idname = "WEIRDOVERGROWTH_PT_materials"; bl_label = "Materials"
    bl_parent_id = "WEIRDOVERGROWTH_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        lay = self.layout
        bf_draw_materials(lay, self.props(context), RECIPES_USED,
                          owner=BF_OWNER, context=context)
        lay.label(text="Thorns use Bone; Vein dials drive the glow stripe",
                  icon='INFO')
        lay.label(text="Palette colours seed the colour dials (base only)")

class WeirdOvergrowthPreferences(bpy.types.AddonPreferences):
    bl_idname = __name__
    __annotations__ = {**bf_preference_annotations()}
    def draw(self, context):
        bf_draw_preferences(self.layout, self)

CLASSES = (WeirdOvergrowthProps, WeirdOvergrowthPreferences,
           bf_make_reload_operator(BF_OWNER, BF_SCENE_ATTR),
           WEIRDOVERGROWTH_OT_grow,
           WEIRDOVERGROWTH_OT_clear, WEIRDOVERGROWTH_PT_main,
           WEIRDOVERGROWTH_PT_vines, WEIRDOVERGROWTH_PT_thorns,
           WEIRDOVERGROWTH_PT_leaves, WEIRDOVERGROWTH_PT_moss,
           WEIRDOVERGROWTH_PT_colours,
           WEIRDOVERGROWTH_PT_materials)

def menu_fn(self, context):
    self.layout.operator("weird_overgrowth.grow", icon='OUTLINER_OB_CURVE')

def register():
    bf_configure(owner=BF_OWNER, module=__name__, scene_attr=BF_SCENE_ATTR)
    for c in CLASSES: bpy.utils.register_class(c)
    bpy.types.Scene.weird_overgrowth = bpy.props.PointerProperty(
        type=WeirdOvergrowthProps)
    bpy.types.VIEW3D_MT_mesh_add.append(menu_fn)

def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(menu_fn)
    del bpy.types.Scene.weird_overgrowth
    for c in reversed(CLASSES): bpy.utils.unregister_class(c)

if __name__ == "__main__":
    try: register()
    except Exception: pass
    build(bpy.context.scene.weird_overgrowth)
