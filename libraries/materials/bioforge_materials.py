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
