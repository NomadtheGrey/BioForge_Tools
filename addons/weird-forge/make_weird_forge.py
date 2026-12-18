# BioForge Weird Forge (Bio-Forge Station) -- Blender add-on / script
# Sibling to Weird Iris Portal, Weird Gauntlet, Weird Overgrowth.
# Adam's ruling: the forge is NOT made of large bones. Structure is
# four mossy wandering branches (tapered tubes, twig offshoots) that
# rise past a carapace cradle and arch over a split bowling-ball
# carapace chamber: glossy hemispheres hinged at the back, tendon
# cords, a veiny membrane bed and a growth blob inside, seam glow
# pulsing through the split. (v1.2 replaces the cinder heart --
# that is the Cavern Heart's job; items are GROWN in the chamber.)
# Bone appears only at bird-bone scale: small pegs pinning the vine
# lashings. Overgrowth
# language (vines / thorns / leaves / moss, root-walk wander, stamped
# along paths) comes from make_weird_overgrowth.py, adapted from
# surface-projection to the forge's own branch/vine paths.
# Sliders in N-panel "Weird Forge", debounced live regrow, seam pulse
# is frame-driven (auto-play on Build, Play/Pause button).
# v1.3: shared BioForge materials (embedded library below, synced by
# bioforge-materials/sync_materials.py -- edit the canonical file,
# never the embedded copy). Per-recipe Gloss/Colour/Subsurface dials
# in the Materials accordion replace the old Colours panel and the
# Shell gloss slider (now Carapace gloss, default 0.85 ~ old 0.8);
# material dials refresh live without regrowing the forge.
# v1.4: runtime materials v2. Recipes can live as .json in a folder
# picked in the addon preferences (or ~/BioForge Materials), falling
# back to the embedded recipes; Reload Materials re-scans. Dials are
# pre-registered for every embedded recipe, built parts are tagged
# (bf_tag_object) and the Materials accordion shows only components
# present in the scene (Show all overrides).
# v1.5.2: export-safe materials (materials v2.2.2) -- Col baked
# final colour (recipe x shade x grain) via VertexColor direct,
# constant dim pulse emission; Godot no longer gets grey branches.
# Export ticks: Custom Properties + Vertex Colors.
# v1.5: object tagging retrofit (materials lib v2.1.0) -- every
# generated object (chamber light included) is tagged at build with
# bf_component / bf_feel / bf_recipe (+ bf_material legacy alias,
# bf_owner) under meaningful component names (branch/root/worktop/
# chamber/seam/membrane_bed/blob/tendon/sac/vine/peg/moss/leaf/thorn/
# light); bf_tag_collection is the safety net over the generated
# collection. Undefined components (no defined feel mapping in the
# canonical library, heuristic feel assigned): worktop -> glossy,
# membrane_bed -> glorpy, thorn -> hard.
bl_info = {
    "name": "BioForge Weird Forge",
    "author": "Marlowe for Adam Bailey",
    "version": (1, 5, 3),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > Weird Forge",
    "description": "Mossy-branch Bio-Forge Station: split carapace "
                   "growth chamber, resin sacs, vine lashing",
    "category": "Add Mesh",
}
import bpy, math, random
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

RECIPES_USED = ("carapace", "bark", "moss", "leaf", "vine",
                "membrane", "resin", "bone", "vein")
BF_OWNER = "weird_forge"   # material owner + scene_attr of same name
def _mat_update(self, context):
    bf_refresh_materials(self, BF_OWNER)

COLL = "Weird Forge"
TAG = "weird_forge"

# ---------------- helpers ----------------
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def hash3(x, y, z):
    n = math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453
    return n - math.floor(n)

def value_noise(p, scale):
    x, y, z = p.x * scale, p.y * scale, p.z * scale
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    xf, yf, zf = x - xi, y - yi, z - zi
    u = xf * xf * (3 - 2 * xf); v = yf * yf * (3 - 2 * yf); w = zf * zf * (3 - 2 * zf)
    def L(a, b, t): return a + (b - a) * t
    return L(L(L(hash3(xi, yi, zi), hash3(xi+1, yi, zi), u),
               L(hash3(xi, yi+1, zi), hash3(xi+1, yi+1, zi), u), v),
             L(L(hash3(xi, yi, zi+1), hash3(xi+1, yi, zi+1), u),
               L(hash3(xi, yi+1, zi+1), hash3(xi+1, yi+1, zi+1), u), v), w)

def catmull(pts, samples_per=7):
    """Smooth path through control points."""
    if len(pts) < 3:
        return list(pts)
    ext = [pts[0] * 2 - pts[1]] + list(pts) + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(len(ext) - 3):
        p0, p1, p2, p3 = ext[i], ext[i+1], ext[i+2], ext[i+3]
        for j in range(samples_per):
            t = j / samples_per; t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t
                              + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1].copy())
    return out

def bezier(a, b, c, n=16):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(a * (1-t)**2 + b * (2 * t * (1-t)) + c * t**2)
    return out

# ---------------- geometry accumulator ----------------
class Acc:
    """Merged verts/faces with Col variation (+ optional glow attr)."""
    def __init__(self):
        self.v, self.f, self.c, self.g = [], [], [], []
    def add(self, verts, faces, colors, glow=None):
        s = len(self.v)
        self.v += verts
        self.f += [tuple(s + i for i in fc) for fc in faces]
        self.c += colors
        self.g += glow if glow is not None else [0.0] * len(verts)
    def tube(self, pts, radii, tint=1.0, sides=7, shade_lo=0.62,
             shade_hi=1.05, glow_top=0.0, cap_tip=True, cap_base=False,
             wobble=0.0, rng=None, bark=0.0):
        """Tapered tube along pts (parallel-transport frames).
        bark>0 carves longitudinal bark ridges/furrows into the radius
        and the vertex colour (dark furrows, pale ridge tops, knots),
        spiralling slowly along the tube -- geometry grain, so it
        survives export, backed by a procedural bump in the material."""
        n = len(pts)
        if n < 2:
            return
        tangents = []
        for i in range(n):
            a = pts[max(0, i-1)]; b = pts[min(n-1, i+1)]
            t = b - a
            tangents.append(t.normalized() if t.length else Vector((0, 0, 1)))
        # initial normal
        ref = Vector((0, 0, 1))
        if abs(tangents[0].dot(ref)) > 0.9:
            ref = Vector((1, 0, 0))
        normal = ref - tangents[0] * ref.dot(tangents[0])
        normal.normalize()
        verts, faces, colors, glow = [], [], [], []
        phase = rng.uniform(0, 6.28) if rng else 0.0
        for i in range(n):
            t = tangents[i]
            normal = normal - t * normal.dot(t)
            if normal.length < 1e-5:
                normal = t.cross(Vector((1, 0, 0)))
                if normal.length < 1e-5:
                    normal = t.cross(Vector((0, 1, 0)))
            normal.normalize()
            binorm = t.cross(normal).normalized()
            tt = i / max(1, n - 1)
            shade = tint * (shade_lo + (shade_hi - shade_lo) * tt)
            for k in range(sides):
                a = 2 * math.pi * k / sides
                dirv = normal * math.cos(a) + binorm * math.sin(a)
                rr = radii[i] * (1 + wobble * math.sin(a * 3 + phase + i * 0.55)
                                 + wobble * 0.6 * math.sin(a * 5 - i * 0.3))
                s = shade * (0.88 + 0.18 * max(0.0, dirv.z))
                if bark > 0:
                    # bark ridges: ~9 longitudinal ribs, slow spiral,
                    # ridge line wanders; furrows pinched + darkened,
                    # ridge tops raised + pale; knots darken locally
                    ridges = 9
                    drift = phase + tt * 2.6 + 0.55 * math.sin(i * 0.32 + phase)
                    rib = 0.5 + 0.5 * math.sin(a * ridges + drift)
                    rib = rib ** 1.6                       # narrow furrows
                    rr *= 1.0 + bark * (0.13 * rib - 0.10)
                    # cross-grain checks breaking the ribs up
                    check = value_noise(
                        Vector((math.cos(a) * 2.2, math.sin(a) * 2.2,
                                i * 0.55 + phase)), 1.6)
                    rr *= 1.0 - bark * 0.05 * clamp((check - 0.62) * 3.0)
                    knot = value_noise(pts[i] * 5.0 + Vector((phase, 0, 0)), 1.0)
                    s *= 0.52 + 0.62 * rib                  # furrow shadow
                    s *= 0.82 + 0.30 * check                # grain streaks
                    if knot > 0.78:                         # dark knot eye
                        s *= 0.55
                        rr *= 1.0 + bark * 0.10
                verts.append(pts[i] + dirv * rr)
                colors.append((s, s * 0.95, s * 0.88))
                glow.append(glow_top * max(0.0, dirv.z) ** 6)
        for i in range(n - 1):
            for k in range(sides):
                a0 = i * sides + k; a1 = i * sides + (k + 1) % sides
                faces.append((a0, a1, a1 + sides, a0 + sides))
        if cap_tip:
            tip = len(verts)
            verts.append(pts[-1] + tangents[-1] * radii[-1] * 2.0)
            colors.append((tint * shade_hi,) * 3); glow.append(0.0)
            ring = (n - 1) * sides
            for k in range(sides):
                faces.append((ring + k, ring + (k + 1) % sides, tip))
        if cap_base:
            tip = len(verts)
            verts.append(pts[0] - tangents[0] * radii[0] * 1.2)
            colors.append((tint * shade_lo,) * 3); glow.append(0.0)
            for k in range(sides):
                faces.append(((k + 1) % sides, k, tip))
        self.add(verts, faces, colors, glow)
    def ball(self, centre, r, tint=1.0, squash=1.0, glow_c=0.0,
             lobes=0.0, rng=None, rings=10, segs=14, teardrop=0.0):
        """Lathe ball; teardrop narrows the top into a gathered neck,
        lobes bulge the wall (resin sacs)."""
        verts, faces, colors, glow = [], [], [], []
        seed = rng.uniform(0, 10) if rng else 0.0
        for i in range(rings + 1):
            phi = math.pi * i / rings          # 0 top .. pi bottom
            sp, cp = math.sin(phi), math.cos(phi)
            # profile: teardrop pulls upper half in toward the neck
            prof = sp ** (1.0 + teardrop * max(0.0, cp) * 1.6)
            z = cp * (1.0 + teardrop * 0.55 * max(0.0, cp))
            for k in range(segs):
                th = 2 * math.pi * k / segs
                dirv = Vector((sp * math.cos(th), sp * math.sin(th), cp))
                nz = value_noise(dirv * 2.3 + Vector((seed, seed * 0.7, 0)), 1.0)
                lobe = 1.0 + lobes * 2.4 * sp * (nz - 0.5)
                rr = r * prof * lobe
                pos = centre + Vector((rr * math.cos(th), rr * math.sin(th),
                                       r * z * squash))
                verts.append(pos)
                cell = clamp((nz - 0.22) * 1.9)
                shade = tint * (0.34 + 0.72 * (cell ** 1.6) * sp + 0.12 * max(0.0, cp))
                colors.append((shade, shade * 0.92, shade * 0.85))
                glow.append(glow_c * (cell ** 2.2) * sp)
        for i in range(rings):
            for k in range(segs):
                a0 = i * segs + k; a1 = i * segs + (k + 1) % segs
                faces.append((a0, a0 + segs, a1 + segs, a1))
        self.add(verts, faces, colors, glow)
    def shell_half(self, centre, R, squash, thickness, upper,
                   split_rad, rng, seam_glow=1.0):
        """One glossy carapace hemisphere (bowling-ball shell) with a
        real wall: outer skin, inner skin and a rim annulus at the
        equator, so shell thickness reads at the split. The UPPER
        half rotates open around a hinge axis (X) at the BACK rim
        (+Y equator) by split_rad; the lower half stays seated in
        the cradle. Vertex colour: dark polished carapace with pale
        worn high spots outside, warm membrane-dark inside; glow
        attribute lives only on the rim verts (the seam). Returns
        (rim_points, hinge_point, top_point) in world space."""
        hinge = centre + Vector((0, R * 0.96, 0))
        def xf(pos):
            if not upper or split_rad == 0.0:
                return pos
            rel = pos - hinge
            c, sn = math.cos(-split_rad), math.sin(-split_rad)
            return hinge + Vector((rel.x,
                                   rel.y * c - rel.z * sn,
                                   rel.y * sn + rel.z * c))
        seed = rng.uniform(0, 10)
        RINGS, SEGS = 22, 48
        phi0 = 0.0 if upper else math.pi / 2
        phi1 = math.pi / 2 if upper else math.pi
        # slight equator lip: shell bulges a touch at the rim, like a
        # bowling ball / seed pod, and pinches at the poles
        def surf(phi, th, r_scale):
            sp, cp = math.sin(phi), math.cos(phi)
            lip = 1.0 + 0.045 * math.exp(-((phi - math.pi / 2) / 0.30) ** 2)
            dirv = Vector((sp * math.cos(th), sp * math.sin(th), cp))
            nz = value_noise(dirv * 2.6 + Vector((seed, seed * 0.6, 0)), 1.0)
            rr = R * r_scale * lip * (0.985 + 0.03 * nz)
            return centre + Vector((rr * sp * math.cos(th),
                                    rr * sp * math.sin(th),
                                    R * squash * r_scale * cp)), dirv, nz
        inner_scale = max(0.55, 1.0 - thickness / max(0.05, R))
        verts, faces, colors, glow = [], [], [], []
        rim_pts = []
        # outer then inner grids
        for layer, r_scale in ((0, 1.0), (1, inner_scale)):
            for i in range(RINGS + 1):
                phi = phi0 + (phi1 - phi0) * i / RINGS
                for k in range(SEGS):
                    th = 2 * math.pi * k / SEGS
                    pos, dirv, nz = surf(phi, th, r_scale)
                    wpos = xf(pos)
                    verts.append(wpos)
                    # seam glow only near the equator rim
                    rim_t = clamp(1.0 - abs(phi - math.pi / 2) / 0.16)
                    if layer == 0:
                        # polished outside: dark base, pale worn crown,
                        # faint green-brown mottling low on the shell
                        shade = 0.58 + 0.55 * nz + 0.38 * max(0.0, dirv.z)
                        if not upper:
                            shade *= 0.82 + 0.30 * clamp(dirv.z + 1.0)
                        colors.append((clamp(shade), clamp(shade * 0.93),
                                       clamp(shade * 0.84)))
                        glow.append(seam_glow * rim_t ** 3 * 0.85)
                    else:
                        # inside: warm dark membrane-carapace, glow
                        # pooling toward the rim/seam
                        shade = 0.22 + 0.30 * nz + 0.22 * rim_t
                        colors.append((clamp(shade), clamp(shade * 0.82),
                                       clamp(shade * 0.70)))
                        glow.append(seam_glow * (0.10 + 0.55 * rim_t ** 2))
                    if layer == 0 and i == (RINGS if upper else 0):
                        rim_pts.append(wpos)
        grid = (RINGS + 1) * SEGS
        for layer in (0, 1):
            base = layer * grid
            for i in range(RINGS):
                for k in range(SEGS):
                    a0 = base + i * SEGS + k
                    a1 = base + i * SEGS + (k + 1) % SEGS
                    if (layer == 0) == upper:
                        faces.append((a0, a0 + SEGS, a1 + SEGS, a1))
                    else:
                        faces.append((a0, a1, a1 + SEGS, a0 + SEGS))
        # rim annulus joining outer equator ring to inner equator ring
        eq_o = (RINGS * SEGS) if upper else 0
        eq_i = grid + eq_o
        for k in range(SEGS):
            k1 = (k + 1) % SEGS
            if upper:
                faces.append((eq_o + k, eq_i + k, eq_i + k1, eq_o + k1))
            else:
                faces.append((eq_o + k, eq_o + k1, eq_i + k1, eq_i + k))
        self.add(verts, faces, colors, glow)
        top = xf(centre + Vector((0, 0, R * squash)))
        return rim_pts, hinge, top

    def membrane_bed(self, centre, R, vein_amt, rng, seam_glow=1.0):
        """Veiny membrane bed inside the lower shell: a shallow bowl
        disc the growth blob sits on. Branching vein channels are
        vertex colour + glow (dark rim, hot core), radiating and
        forking from the centre; slight sag between vein ribs."""
        RINGS, SEGS = 16, 56
        seed = rng.uniform(0, 10)
        # vein trunks: azimuths with wander; branches fork off them
        trunks = []
        n_trunk = max(3, int(round(9 * vein_amt)))
        for i in range(n_trunk):
            trunks.append((2 * math.pi * i / n_trunk + rng.uniform(-0.2, 0.2),
                           rng.uniform(1.5, 3.5), rng.uniform(0, 6.28)))
        verts, faces, colors, glow = [], [], [], []
        for i in range(RINGS + 1):
            rf = i / RINGS
            for k in range(SEGS):
                th = 2 * math.pi * k / SEGS
                rr = R * 0.92 * rf
                # bowl sag: centre low, rim rises to meet the shell
                z = centre.z + (-0.16 + 0.30 * rf ** 2.2) * R \
                    + 0.012 * R * math.sin(th * 7 + seed) * rf
                pos = Vector((centre.x + rr * math.cos(th),
                              centre.y + rr * math.sin(th), z))
                # vein mask: nearest wandering trunk / fork line
                vein = 0.0
                if vein_amt > 0.01:
                    for az, wf, ph in trunks:
                        for fork, foff in ((0.0, 0.0), (0.45, 0.55),
                                           (-0.45, 0.72)):
                            if fork and rf < foff:
                                continue
                            line = az + fork * clamp((rf - foff) * 2.2) \
                                + 0.16 * math.sin(rf * wf * 3.1 + ph) * rf
                            d = abs(math.atan2(math.sin(th - line),
                                               math.cos(th - line)))
                            width = 0.10 * (1.15 - rf * 0.55) \
                                * (0.55 if fork else 1.0)
                            vein = max(vein, clamp(1.0 - d / max(0.02, width))
                                       * clamp(rf * 3.0))
                    vein = vein ** 1.6 * clamp(vein_amt, 0.0, 1.6)
                # membrane colour: deep plum-brown, veins hot
                shade = 0.34 + 0.30 * value_noise(pos, 5.0) \
                    + 0.55 * clamp(vein)
                colors.append((clamp(shade), clamp(shade * (0.72 - 0.2 * vein)),
                               clamp(shade * (0.66 - 0.25 * vein))))
                glow.append(seam_glow * clamp(vein) ** 1.8 * 0.95
                            + seam_glow * 0.10 * (1.0 - rf))
                verts.append(pos + Vector((0, 0, vein * 0.020 * R)))
        for i in range(RINGS):
            for k in range(SEGS):
                a0 = i * SEGS + k; a1 = i * SEGS + (k + 1) % SEGS
                faces.append((a0, a1, a1 + SEGS, a0 + SEGS))
        self.add(verts, faces, colors, glow)
        return centre + Vector((0, 0, -0.16 * R))

    def growth_blob(self, centre, r, stage, rng, seam_glow=1.0):
        """The item being grown: stage 0 = small glorp puddle-blob,
        stage 1 = larger lobed form with a sprout nub and a seam
        line, like a thing deciding what it will be. Glow pools in
        the lobes and along the seam."""
        lobes = []
        a0 = rng.uniform(0, 6.28)
        for k in range(5):
            az = a0 + k * 2 * math.pi / 5 + rng.uniform(-0.3, 0.3)
            el = rng.uniform(-0.35, 0.55)
            lobes.append((Vector((math.cos(el) * math.cos(az),
                                  math.cos(el) * math.sin(az),
                                  math.sin(el))),
                          rng.uniform(0.14, 0.26) * (0.4 + stage), 0.62))
        seed = rng.uniform(0, 10)
        RINGS, SEGS = 30, 44
        verts, faces, colors, glow = [], [], [], []
        squash = 0.62 + 0.38 * stage          # puddle -> upright form
        for i in range(RINGS + 1):
            phi = math.pi * i / RINGS
            sp, cp = math.sin(phi), math.cos(phi)
            for k in range(SEGS):
                th = 2 * math.pi * k / SEGS
                dirv = Vector((sp * math.cos(th), sp * math.sin(th), cp))
                best = 0.0
                for d, amp, wid in lobes:
                    ang = math.acos(clamp(dirv.dot(d), -1.0, 1.0))
                    best = max(best, amp * math.exp(-(ang * ang)
                                                    / (2 * wid * wid)))
                nz = value_noise(dirv * 2.4 + Vector((seed, 0, 0)), 1.0)
                # seam line around the equator, deepens with stage
                seam = math.exp(-((phi - math.pi / 2) / 0.13) ** 2)
                rf = 0.82 + best + 0.10 * (nz - 0.5) - seam * 0.10 * stage
                pos = centre + Vector((r * rf * sp * math.cos(th),
                                       r * rf * sp * math.sin(th),
                                       r * squash * rf * cp))
                verts.append(pos)
                hot = clamp(best * 2.6) * sp
                shade = 0.30 + 0.62 * hot + 0.38 * seam * stage \
                    + 0.16 * max(0.0, cp)
                colors.append((clamp(shade), clamp(shade * 0.86),
                               clamp(shade * 0.74)))
                glow.append(seam_glow * (0.30 + 0.70 * hot)
                            * (0.35 + 0.65 * seam * stage + 0.3 * sp))
        for i in range(RINGS):
            for k in range(SEGS):
                a0i = i * SEGS + k; a1i = i * SEGS + (k + 1) % SEGS
                faces.append((a0i, a0i + SEGS, a1i + SEGS, a1i))
        self.add(verts, faces, colors, glow)
        if stage > 0.25:
            # sprout nub: a small curled tendril from the top
            top = centre + Vector((0, 0, r * squash * 0.92))
            pts = [top,
                   top + Vector((0.10 * r, 0, 0.42 * r * stage)),
                   top + Vector((0.34 * r, 0.08 * r, 0.66 * r * stage)),
                   top + Vector((0.55 * r, 0.16 * r, 0.52 * r * stage))]
            pts = catmull(pts, 6)
            radii = [r * 0.10 * (1 - i / max(1, len(pts) - 1)) ** 0.7
                     + r * 0.012 for i in range(len(pts))]
            self.tube(pts, radii, tint=1.05, sides=7, rng=rng,
                      shade_lo=0.6, shade_hi=1.15, glow_top=0.8)


    def torus(self, centre, R, r, tint=1.0, axis=Vector((0, 0, 1)),
              segs=28, sides=8):
        axis = axis.normalized()
        ref = Vector((1, 0, 0)) if abs(axis.x) < 0.9 else Vector((0, 1, 0))
        u = (ref - axis * ref.dot(axis)).normalized()
        v = axis.cross(u).normalized()
        verts, faces, colors = [], [], []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            c = centre + (u * math.cos(a) + v * math.sin(a)) * R
            for k in range(sides):
                b = 2 * math.pi * k / sides
                dirv = (u * math.cos(a) + v * math.sin(a)) * math.cos(b) \
                       + axis * math.sin(b)
                verts.append(c + dirv * r)
                s = tint * (0.8 + 0.25 * max(0.0, dirv.z))
                colors.append((s, s * 0.96, s * 0.9))
        for i in range(segs):
            for k in range(sides):
                a0 = i * sides + k
                a1 = i * sides + (k + 1) % sides
                b0 = ((i + 1) % segs) * sides + k
                b1 = ((i + 1) % segs) * sides + (k + 1) % sides
                faces.append((a0, b0, b1, a1))
        self.add(verts, faces, colors)

# ---------------- materials ----------------
# Shared BioForge recipes via bf_make_material vertex_color=True:
# 'Col' carries FINAL colour (recipe colour x shade x grain baked
# in mesh_object) straight to Base Color, so glTF exports COLOR_0
# colour instead of white base x grey shade (2026-12-18 Godot
# grey-branch fix). Gloss/colour/subsurface dials in the Materials
# accordion, live refresh under owner "weird_forge" (colour dials
# rescale Col, no regrow). Forge-only extras: bark grain (baked
# into Col + bump node) and the seam pulse (glow attribute x a
# frame-driver wave) through a constant DIM emission colour --
# glTF folds the strength graph at mask=1.
def forge_mat(name, recipe, p, pulse=None, grain=0.0):
    existing = bpy.data.materials.get(name)
    if existing is not None and existing.use_nodes:
        # rebuild clean: drop last build's grain/pulse nodes + drivers
        # so bf_make_material recreates a plain recipe material
        existing.node_tree.animation_data_clear()
        existing.node_tree.nodes.clear()
    m = bf_make_material(name, recipe, p, owner=BF_OWNER,
                         vertex_color=True)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    def N(t, x, y):
        n = nt.nodes.new(t); n.location = (x, y); return n
    def L(a, ao, b, bi): nt.links.new(a.outputs[ao], b.inputs[bi])
    m["bf_grain"] = float(grain)
    if grain > 0:
        # Bark grain: the colour darkening is baked into Col in
        # mesh_object (noise ramp approximated per-vertex, export-
        # safe); the shader keeps only the bump. The old noise-ramp
        # multiply graph between Col and Base Color exported as
        # white base x grey shade.
        tc = N("ShaderNodeTexCoord", -760, -360)
        nz = N("ShaderNodeTexNoise", -560, -360)
        nz.inputs["Scale"].default_value = 7.0
        nz.inputs["Detail"].default_value = 5.0
        nz.inputs["Roughness"].default_value = 0.75
        L(tc, "Object", nz, "Vector")
        bump = N("ShaderNodeBump", -60, -460)
        bump.inputs["Strength"].default_value = 0.55 * grain
        bump.inputs["Distance"].default_value = 0.025
        L(nz, "Fac", bump, "Height")
        L(bump, "Normal", bsdf, "Normal")
    if pulse is not None:
        base_e, speed = pulse
        # Constant DIM emission colour: glTF folds the strength
        # graph at mask=1, so full colour exports as a uniform
        # wash. bf_emission_dim keeps refreshes dim for recipes
        # with their own emission (vein/resin).
        m["bf_emission_dim"] = 0.10
        if bf_get_recipe(recipe)["emission_strength"]:
            bsdf.inputs["Emission Color"].default_value = \
                (*(c * 0.10 for c in bf_get_recipe(recipe)["emission"]), 1)
        else:
            # recipe carries no emission of its own: seam glow green,
            # vein emission scaled to the old seam intensity, dimmed.
            # bf_get_recipe, not BF_RECIPES: folder JSON overrides win.
            bsdf.inputs["Emission Color"].default_value = \
                (*(c * 0.096 for c in bf_get_recipe("vein")["emission"]), 1)
        # Constant emission strength only: linked/driver strength
        # graph folds to emissiveFactor [1,1,1] in Blender 5.3
        # exporter. glow attribute exports for feel_office pulse.
        bsdf.inputs["Emission Strength"].default_value = base_e
        nt.animation_data_clear()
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

# ---------------- scene plumbing ----------------
def mesh_object(name, acc, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in acc.v], [], acc.f)
    me.update()
    # Col = normalized variation: shade x bark grain (material
    # multiplies Col x dial colour). Grain
    # approximates the old shader noise ramp per-vertex (object
    # coords, scale 7; ramp 0.32->dark furrow, 0.72->pale ridge).
    grain = float(mat.get("bf_grain", 0.0)) if mat else 0.0
    attr = me.attributes.new("Col", 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(acc.c):
        # normalized variation: shade x grain; material multiplies
        # Col x dial colour (exported baseColorFactor)
        col = [c[k] for k in range(3)]
        if grain > 0:
            from mathutils import noise as _noise
            v = acc.v[i]
            t = 0.5 + 0.5 * _noise.noise(Vector((v[0], v[1], v[2])) * 7.0)
            t = clamp((t - 0.32) / 0.40)
            ramp = (0.42 + 0.70 * t, 0.38 + 0.67 * t, 0.34 + 0.61 * t)
            col = [col[k] * (1.0 - grain + grain * ramp[k])
                   for k in range(3)]
        attr.data[i].color = (col[0], col[1], col[2], 1.0)
    attr = me.attributes.new("glow", 'FLOAT', 'POINT')
    for i, g in enumerate(acc.g):
        attr.data[i].value = g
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

def clear_forge():
    n = 0
    for ob in list(bpy.data.objects):
        if ob.get(TAG):
            data = ob.data if ob.type in ('MESH', 'LIGHT') else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if data and data.users == 0:
                (bpy.data.meshes if isinstance(data, bpy.types.Mesh)
                 else bpy.data.lights).remove(data)
            n += 1
    return n

# ---------------- overgrowth stamps (adapted) ----------------
# A "spot" is (pos, outward_normal, heading, host_radius) sampled along
# a branch / vine / root path -- the overgrowth builders stamped along
# vine paths on a target surface; here the paths ARE the structure.
def path_spots(pts, radii, step=1):
    spots = []
    for i in range(1, len(pts) - 1, step):
        heading = pts[i+1] - pts[i-1]
        if heading.length < 1e-6:
            continue
        heading.normalize()
        out = Vector((pts[i].x, pts[i].y, 0))
        out = out.normalized() if out.length > 0.05 else Vector((1, 0, 0))
        normal = out - heading * out.dot(heading)
        if normal.length < 1e-4:
            normal = Vector((0, 0, 1)) - heading * heading.z
        normal.normalize()
        spots.append((pts[i] + normal * radii[i] * 0.82, normal,
                      heading, radii[i]))
    return spots

def stamp_moss(acc, spots, p, rng, unit):
    """Moss CUSHIONS, not flat patches: fewer, larger, domed mounds
    with a lumpy multi-bump top, dark shaded skirt ring and pale
    yellow-green speckled tips, clumped by noise onto thick hosts
    (branches / roots / worktop rim / mound) and kept off thin vines
    so they read as cushions at render distance, distinct from the
    flatter, more saturated leaves."""
    if p.moss_coverage <= 0 or not spots:
        return 0
    thick = unit * 0.045 * p.moss_thickness
    want = int(p.moss_coverage * 360)
    placed, tries = 0, 0
    SIDES = 11
    while placed < want and tries < want * 16 + 300:
        tries += 1
        pos, normal, heading, r = spots[rng.randrange(len(spots))]
        # cushions need a host thick enough to sit on; thin vines and
        # twig tips mostly get passed over
        if r < 0.030 * unit and rng.random() < 0.82:
            continue
        # strong clumping: cushions gather in colonies, bare bark
        # between them (that contrast is what reads as "mossy")
        n = value_noise(pos, 2.1 / unit) * 0.74 \
            + value_noise(pos, 6.5 / unit) * 0.26
        bias = 0.20 * (normal.z * 0.5 + 0.5) + 0.08 * clamp(pos.z / (2.2 * unit))
        if n + bias < 1.02 - p.moss_coverage * 0.92:
            continue
        side = heading.cross(normal).normalized()
        ang = rng.gauss(0, 0.55)
        nrm = (normal * math.cos(ang) + side * math.sin(ang)).normalized()
        centre = pos + (nrm - normal) * r * 0.82
        radius = unit * rng.uniform(0.052, 0.098) * (0.75 + p.moss_coverage * 0.5)
        radius = min(radius, max(0.045 * unit, r * 1.5))
        height = thick * rng.uniform(0.85, 1.45)
        t1 = heading.copy()
        t2 = nrm.cross(t1).normalized()
        tint = rng.uniform(0.80, 1.12); warm = rng.uniform(0.90, 1.15)
        # per-cushion bump pattern: 3-5 sub-domes on the top
        bumps = [(rng.uniform(-0.55, 0.55), rng.uniform(-0.55, 0.55),
                  rng.uniform(0.35, 0.8)) for _ in range(rng.randint(3, 5))]
        def dome_h(x, y):
            """Height fraction at cushion-local (x, y) in radius units."""
            d2 = x * x + y * y
            base = max(0.0, 1.0 - d2) ** 0.62
            lump = 0.0
            for bx, by, ba in bumps:
                lump = max(lump, ba * math.exp(
                    -((x - bx) ** 2 + (y - by) ** 2) / 0.16))
            return base * (0.55 + 0.65 * lump)
        # rings: centre + 3 rings (skirt tucked onto the host)
        ring_defs = ((0.0, 1.0), (0.38, 0.92), (0.72, 0.62), (1.0, 0.10))
        verts, colors, faces = [], [], []
        for ri, (rf, _hf) in enumerate(ring_defs):
            count = 1 if ri == 0 else SIDES
            for k in range(count):
                a = 2 * math.pi * k / SIDES + rng.uniform(-0.06, 0.06)
                lx, ly = math.cos(a) * rf, math.sin(a) * rf
                rr = radius * rf * rng.uniform(0.88, 1.10)
                rim = centre + (t1 * math.cos(a) + t2 * math.sin(a)) * rr
                rim -= nrm * (rr * rr) / max(0.02, 2.4 * r)   # hug host
                h = height * dome_h(lx, ly) * rng.uniform(0.9, 1.1)
                verts.append(rim + nrm * h)
                # dark base -> mid green -> pale speckled tips; speckle
                # by hash so tips read granular, not airbrushed
                hf = clamp(h / max(1e-5, height))
                speck = hash3(placed * 7.1, k * 3.3, ri * 5.7)
                s = tint * (0.34 + 0.85 * hf) * (0.82 + 0.42 * speck)
                if hf > 0.72 and speck > 0.62:
                    s *= 1.15                            # pale tip flecks
                colors.append((s * warm, s, s * 0.72))
        # centre fan + ring quads (ring starts: 0, 1, 1+S, 1+2S)
        for k in range(SIDES):
            faces.append((0, 1 + k, 1 + (k + 1) % SIDES))
        for ri in range(2):
            b0 = 1 + ri * SIDES; b1 = b0 + SIDES
            for k in range(SIDES):
                k1 = (k + 1) % SIDES
                faces.append((b0 + k, b1 + k, b1 + k1, b0 + k1))
        acc.add(verts, faces, colors)
        placed += 1
    return placed

def stamp_leaves(acc, spots, p, rng, unit):
    if p.leaf_count <= 0 or not spots:
        return 0
    SEG = 6
    for _ in range(p.leaf_count):
        pos, normal, heading, r = spots[rng.randrange(len(spots))]
        side = heading.cross(normal).normalized()
        sgn = 1 if rng.random() < 0.5 else -1
        fwd = (side * sgn * rng.uniform(0.6, 1.0)
               + heading * rng.uniform(0.05, 0.5)
               + normal * rng.uniform(0.35, 0.8)
               + Vector((0, 0, rng.uniform(0.1, 0.55)))).normalized()
        up = normal - fwd * normal.dot(fwd)
        if up.length < 1e-4:
            up = heading.copy()
        up.normalize()
        right = fwd.cross(up).normalized()
        length = unit * 0.085 * p.leaf_size * rng.uniform(0.65, 1.35)
        width = length * rng.uniform(0.24, 0.33)
        origin = pos + normal * r * 0.25
        tint = rng.uniform(0.7, 1.12); warm = rng.uniform(0.85, 1.1)
        verts, colors, faces = [], [], []
        for i in range(SEG + 1):
            t = i / SEG
            w = width * math.sin(math.pi * clamp(0.04 + 0.94 * t)) ** 1.35
            if i == SEG:
                w = 0.0
            lift = length * (0.30 * math.sin(t * math.pi * 0.7)
                             - p.leaf_curl * 0.55 * t * t)
            centre = origin + fwd * (length * t) + up * lift
            fold = w * 0.55
            for dx, dz in ((-w, -fold), (0.0, 0.0), (w, -fold)):
                verts.append(centre + right * dx + up * dz)
                shade = tint * (0.75 + 0.45 * t)
                colors.append((shade * warm, shade, shade * 0.88))
        for i in range(SEG):
            a = i * 3
            faces.append((a, a + 1, a + 4, a + 3))
            faces.append((a + 1, a + 2, a + 5, a + 4))
        acc.add(verts, faces, colors)
    return p.leaf_count

def stamp_thorns(acc, spots, p, rng, unit):
    if p.thorn_density <= 0 or not spots:
        return 0
    SIDES = 6
    count = 0
    for pos, normal, heading, r in spots:
        if count >= 650:
            break
        if rng.random() > p.thorn_density * 0.30:
            continue
        side = heading.cross(normal).normalized()
        dirv = (normal * rng.uniform(0.85, 1.15)
                - heading * rng.uniform(0.25, 0.6)
                + side * rng.uniform(-0.3, 0.3)).normalized()
        length = unit * 0.062 * p.thorn_size * rng.uniform(0.6, 1.4)
        br = max(r * 0.4, length * 0.15)
        base_c = pos + normal * r * 0.2
        u = dirv.cross(normal)
        if u.length < 1e-4:
            u = side.copy()
        u.normalize(); v = dirv.cross(u).normalized()
        tint = rng.uniform(0.85, 1.05)
        bend = -heading * length * 0.16
        verts, colors, faces = [], [], []
        for centre, rr, shade in ((base_c, br, 0.55),
                                  (base_c + dirv * length * 0.55 + bend * 0.4,
                                   br * 0.55, 0.85)):
            for k in range(SIDES):
                a = 2 * math.pi * k / SIDES
                verts.append(centre + (u * math.cos(a) + v * math.sin(a)) * rr)
                s = tint * shade
                colors.append((s, s * 0.96, s * 0.88))
        tip = len(verts)
        verts.append(base_c + dirv * length + bend)
        colors.append((tint * 1.08,) * 3)
        for k in range(SIDES):
            k1 = (k + 1) % SIDES
            faces.append((k, k1, SIDES + k1, SIDES + k))
            faces.append((SIDES + k, SIDES + k1, tip))
        acc.add(verts, faces, colors)
        count += 1
    return count

# ---------------- forge build ----------------
def build(p):
    rng = random.Random(p.seed)
    clear_forge()
    coll = get_collection()
    S = p.overall_scale
    H = 1.02 * p.worktop_height * S          # worktop top height
    W = 0.78 * p.worktop_width * S           # worktop half-width (x)
    D = 0.54 * p.worktop_width * S           # worktop half-depth (y)
    unit = S

    branch_acc, vine_acc, root_acc = Acc(), Acc(), Acc()
    cara_acc, shell_acc, membrane_acc = Acc(), Acc(), Acc()
    blob_acc, tendon_acc, seam_acc = Acc(), Acc(), Acc()
    resin_acc, bone_acc = Acc(), Acc()
    moss_acc, leaf_acc, thorn_acc = Acc(), Acc(), Acc()

    all_spots = []        # moss / leaf / thorn hosts
    branch_tips = []
    lash_points = []      # (pos, outward) for bone pegs

    # ---- four mossy branch supports, arching over the chamber ----
    for sx in (-1, 1):
        for sy in (-1, 1):
            gnarl = p.branch_gnarl
            def J(amt):
                return Vector((rng.gauss(0, amt), rng.gauss(0, amt),
                               rng.gauss(0, amt * 0.4))) * S
            ctrl = [
                Vector((sx * 0.92, sy * 0.64, -0.06)) * S,
                Vector((sx * 0.88, sy * 0.61, 0.30)) * S + J(0.03 * gnarl),
                Vector((sx * 0.96, sy * 0.66, 0.58)) * S + J(0.05 * gnarl),  # knee out
                Vector((sx * (W / S + 0.10), sy * (D / S + 0.08),
                        H / S - 0.10)) * S + J(0.03 * gnarl),                  # hip at worktop
                Vector((sx * (W / S + 0.16), sy * (D / S + 0.12),
                        H / S + 0.42)) * S + J(0.05 * gnarl),
                Vector((sx * 0.62, sy * 0.44, H / S + 0.86)) * S + J(0.06 * gnarl),
                Vector((sx * 0.30, sy * 0.22, H / S + 1.08)) * S + J(0.04 * gnarl),
                Vector((sx * 0.13, sy * 0.10, H / S + 1.16)) * S,              # tip over chamber
            ]
            pts = catmull(ctrl, 7)
            # gnarl: perpendicular wander along the path (root-walk feel)
            wandered = []
            phase = rng.uniform(0, 6.28)
            for i, q in enumerate(pts):
                t = i / max(1, len(pts) - 1)
                amp = 0.028 * gnarl * S * math.sin(math.pi * clamp(t * 1.05))
                wandered.append(q + Vector((
                    math.sin(i * 0.55 + phase) * amp,
                    math.cos(i * 0.47 + phase * 1.7) * amp,
                    math.sin(i * 0.38 + phase) * amp * 0.35)))
            pts = wandered
            base_r = 0.115 * S * p.branch_thickness
            radii = []
            for i in range(len(pts)):
                t = i / max(1, len(pts) - 1)
                r = base_r * (1.25 - 1.02 * t ** 0.8) \
                    * (1 + 0.16 * math.sin(t * 22 + phase))   # knobby joints
                radii.append(max(0.012 * S, r))
            branch_acc.tube(pts, radii, tint=rng.uniform(0.9, 1.05),
                            sides=13, wobble=0.10 * gnarl, rng=rng,
                            shade_lo=0.5, shade_hi=1.0, bark=1.0)
            spots = path_spots(pts, radii)
            all_spots += spots
            branch_tips.append(pts[-1])

            # twig offshoots (upper half, reaching out/up, recursive once)
            def twig(origin, direction, length, r0, depth):
                steps = 9
                heading = direction.normalized()
                curl = rng.gauss(0, 0.5) * p.vine_wander
                tpts = [origin.copy()]
                pos = origin.copy()
                for i in range(steps):
                    turn_axis = heading.cross(Vector((0, 0, 1)))
                    if turn_axis.length < 1e-4:
                        turn_axis = Vector((1, 0, 0))
                    turn_axis.normalize()
                    from mathutils import Matrix
                    heading = Matrix.Rotation(
                        (rng.gauss(0, 0.16) + curl * 0.05) * p.branch_gnarl,
                        3, turn_axis) @ heading
                    heading = (heading + Vector((0, 0, 0.10))).normalized()
                    pos = pos + heading * (length / steps)
                    tpts.append(pos.copy())
                    if depth < 1 and 3 < i < steps - 2 and rng.random() < 0.30:
                        side = heading.cross(Vector((0, 0, 1))).normalized() \
                            if heading.cross(Vector((0, 0, 1))).length > 1e-4 \
                            else Vector((1, 0, 0))
                        twig(pos, heading + side * rng.choice((-0.7, 0.7)),
                             length * 0.55, r0 * 0.6, depth + 1)
                tradii = [max(0.004 * S, r0 * (1 - i / steps) ** 0.7)
                          for i in range(steps + 1)]
                branch_acc.tube(tpts, tradii, tint=rng.uniform(0.85, 1.05),
                                sides=9, wobble=0.06, rng=rng, bark=0.8)
                all_spots.extend(path_spots(tpts, tradii, step=2))
            for _ in range(rng.randint(3, 5)):
                i = rng.randrange(len(pts) // 2, len(pts) - 4)
                out = Vector((pts[i].x, pts[i].y, 0.35)).normalized()
                twig(pts[i], out + Vector((rng.gauss(0, 0.3),
                                           rng.gauss(0, 0.3), 0.45)),
                     rng.uniform(0.30, 0.52) * S, radii[i] * 0.42, 0)

            # ---- vine lashing: spiral up the branch + tight wraps ----
            def branch_frame(i):
                heading = pts[min(len(pts)-1, i+1)] - pts[max(0, i-1)]
                heading.normalize()
                ref = Vector((0, 0, 1)) if abs(heading.z) < 0.9 \
                    else Vector((1, 0, 0))
                u = (ref - heading * ref.dot(heading)).normalized()
                return heading, u, heading.cross(u).normalized()
            if p.vine_count > 0:
                per = max(1, round(p.vine_count / 4))
                for vi in range(per):
                    vpts, vradii = [], []
                    a0 = rng.uniform(0, 6.28)
                    turns = rng.uniform(2.2, 3.6) * (0.6 + 0.4 * p.vine_wander)
                    i0, i1 = 3, len(pts) - 6
                    for j in range(46):
                        t = j / 45
                        fi = i0 + (i1 - i0) * t
                        i = int(fi); frac = fi - i
                        centre = pts[i] * (1 - frac) + pts[min(len(pts)-1, i+1)] * frac
                        rr = radii[i] * (1 - frac) + radii[min(len(pts)-1, i+1)] * frac
                        _h, u, v = branch_frame(i)
                        a = a0 + turns * 2 * math.pi * t \
                            + math.sin(t * 19 + a0) * 0.35 * p.vine_wander
                        vr = 0.020 * S * (1 - 0.55 * t)
                        vpts.append(centre + (u * math.cos(a) + v * math.sin(a))
                                    * (rr * 0.92 + vr * 0.4))
                        vradii.append(vr)
                    vine_acc.tube(vpts, vradii, tint=rng.uniform(0.85, 1.05),
                                  sides=6, wobble=0.08, rng=rng,
                                  glow_top=0.35)
                    all_spots.extend(path_spots(vpts, vradii, step=3))
            # tight lashing wraps at knee + hip, pegged with small bone
            for frac_h in (0.30, 0.52):
                i = int(frac_h * (len(pts) - 1))
                heading, u, v = branch_frame(i)
                wpts, wradii = [], []
                for j in range(30):
                    t = j / 29
                    a = t * 3 * 2 * math.pi
                    centre = pts[i] + heading * (t - 0.5) * 0.11 * S
                    wpts.append(centre + (u * math.cos(a) + v * math.sin(a))
                                * (radii[i] * 0.98 + 0.008 * S))
                    wradii.append(0.013 * S)
                vine_acc.tube(wpts, wradii, tint=0.95, sides=5, rng=rng)
                out = Vector((pts[i].x, pts[i].y, 0)).normalized()
                lash_points.append((pts[i] + out * radii[i] * 0.95, out))

            # ---- worktop support: forked branch corbels ----
            # The slab must visibly REST on the branches, not float
            # between them (v1.0 mushroom-cap lean): two bark struts
            # fork from each branch below the hip and land on the
            # slab underside, lashed where they meet the branch.
            hip_i = min(range(len(pts)),
                        key=lambda i: abs(pts[i].z - (H - 0.42 * S)))
            fork_base = pts[hip_i]
            for tx, ty, tr in ((0.42, 0.42, 0.050), (0.78, 0.16, 0.036),
                               (0.16, 0.78, 0.036)):
                target = Vector((sx * W * tx, sy * D * ty, H - 0.13 * S))
                mid = (fork_base + target) / 2 \
                    + Vector((sx * 0.05, sy * 0.05, -0.045)) * S
                spts = catmull([fork_base.copy(), mid, target], 6)
                sradii = [max(0.014 * S,
                              tr * S * p.branch_thickness
                              * (1.15 - 0.55 * i / max(1, len(spts) - 1)))
                          for i in range(len(spts))]
                branch_acc.tube(spts, sradii, tint=rng.uniform(0.88, 1.0),
                                sides=10, wobble=0.05, rng=rng, bark=1.0,
                                cap_tip=False)
                all_spots.extend(path_spots(spts, sradii, step=2))
            # lashing wrap + peg at the fork junction
            heading, u, v = branch_frame(hip_i)
            wpts, wradii = [], []
            for j in range(30):
                t = j / 29
                a = t * 3 * 2 * math.pi
                centre = fork_base + heading * (t - 0.5) * 0.13 * S
                wpts.append(centre + (u * math.cos(a) + v * math.sin(a))
                            * (radii[hip_i] * 1.02 + 0.010 * S))
                wradii.append(0.014 * S)
            vine_acc.tube(wpts, wradii, tint=0.95, sides=5, rng=rng)
            out = Vector((fork_base.x, fork_base.y, 0)).normalized()
            lash_points.append((fork_base + out * radii[hip_i] * 0.98, out))

    # ---- carapace worktop: LEVEL slab, thick rim, cradle centre ----
    # v1.0 leaned mushroom-cap: dished top, thin edge, long pointed
    # skirt plates drooping like gills. Now the top is a level working
    # surface, the rim is a deep vertical band (tabletop edge), scale
    # plates lie flat, skirt plates are short/blunt/tucked under, and
    # a cradle bowl at the centre holds the chamber. The
    # forked branch corbels above carry it from underneath.
    def outline(a):
        return 1.0 + 0.030 * math.sin(a * 5 + 1.3) + 0.020 * math.sin(a * 9)
    SEGS = 44
    verts, colors, faces = [], [], []
    # (radius frac, dz) -- flat top at dz~0.02, vertical rim band,
    # underside stepping in to a flat soffit the corbels land on
    ring_defs = [(0.0, 0.020), (0.35, 0.020), (0.65, 0.021), (0.88, 0.023),
                 (1.0, 0.024), (1.015, -0.030), (1.01, -0.105),
                 (0.96, -0.145), (0.70, -0.165), (0.0, -0.170)]
    for rf, dz in ring_defs:
        for k in range(SEGS):
            a = 2 * math.pi * k / SEGS
            rr = rf * outline(a)
            verts.append(Vector((math.cos(a) * W * rr, math.sin(a) * D * rr,
                                 H + dz * S)))
            shade = 0.66 + 0.30 * rf + 0.10 * math.sin(a * 7)
            if dz < -0.02:
                shade *= 0.62          # shadowed rim band / soffit
            elif rf < 0.4:
                shade *= 1.16          # pale worn working pool
            colors.append((shade, shade * 0.94, shade * 0.88))
    for i in range(len(ring_defs) - 1):
        for k in range(SEGS):
            a0 = i * SEGS + k; a1 = i * SEGS + (k + 1) % SEGS
            faces.append((a0, a1, a1 + SEGS, a0 + SEGS))
    cara_acc.add(verts, faces, colors)
    # rim band plates: blunt scales riveted flat against the vertical
    # edge -- reads as armoured tabletop rim, not a cap fringe
    for k in range(30):
        a = 2 * math.pi * k / 30 + rng.uniform(-0.03, 0.03)
        rr = 1.012 * outline(a)
        centre = Vector((math.cos(a) * W * rr, math.sin(a) * D * rr,
                         H - 0.038 * S))
        out = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-math.sin(a), math.cos(a), 0))
        plen = rng.uniform(0.070, 0.095) * S
        pwid = plen * 0.62
        tint = rng.uniform(0.68, 0.98)
        pv, pc, pf = [], [], []
        for i in range(4):
            t = i / 3
            w = pwid * (0.55 + 0.45 * math.sin(math.pi * clamp(0.15 + 0.8 * t)))
            c = centre + Vector((0, 0, -plen * t)) \
                + out * (0.010 * S * math.sin(t * math.pi))
            for dx in (-w, 0, w):
                pv.append(c + side * dx
                          + out * (0.014 * S if dx == 0 else 0))
                s = tint * (0.95 - 0.30 * t)
                pc.append((s, s * 0.94, s * 0.87))
        for i in range(3):
            b = i * 3
            pf.append((b, b + 1, b + 4, b + 3))
            pf.append((b + 1, b + 2, b + 5, b + 4))
        cara_acc.add(pv, pf, pc)
    # scale plates: overlapping rows lying FLAT on top, outer field
    # only -- the centre stays a clear level working surface
    for row, rf in enumerate((0.58, 0.74, 0.88, 0.97)):
        count = int(13 + row * 5)
        for k in range(count):
            a = 2 * math.pi * (k + (0.5 if row % 2 else 0)) / count
            rr = rf * outline(a)
            centre = Vector((math.cos(a) * W * rr, math.sin(a) * D * rr,
                             H + (0.026 + row * 0.004) * S))
            out = Vector((math.cos(a), math.sin(a), 0))
            side = Vector((-math.sin(a), math.cos(a), 0))
            plen = 0.165 * S * rng.uniform(0.85, 1.12)
            pwid = plen * 0.54
            tint = rng.uniform(0.88, 1.2)
            pv, pc, pf = [], [], []
            for i in range(5):
                t = i / 4
                w = pwid * math.sin(math.pi * clamp(0.08 + 0.9 * t)) ** 1.2
                c = centre + out * (plen * (t - 0.35)) \
                    + Vector((0, 0, (0.012 * math.sin(t * math.pi)
                                      - 0.018 * t * t) * S))
                for dx, dz in ((-w, -0.006 * S), (0, 0.006 * S),
                               (w, -0.006 * S)):
                    pv.append(c + side * dx + Vector((0, 0, dz)))
                    s = tint * (0.72 + 0.42 * t)
                    pc.append((s, s * 0.94, s * 0.87))
            for i in range(4):
                b = i * 3
                pf.append((b, b + 1, b + 4, b + 3))
                pf.append((b + 1, b + 2, b + 5, b + 4))
            cara_acc.add(pv, pf, pc)
    # chamber dimensions first: the cradle is sized to the shell
    shell_R = 0.42 * S * p.shell_size
    chamber_c = Vector((0, 0, H + 0.10 * S
                        + shell_R * p.shell_squash * 0.92))
    # cradle: the worktop centre is now a carapace bowl the chamber
    # sits IN, with a raised rim ring and claw prongs gripping the
    # lower shell -- worktop as cradle, not anvil (v1.2)
    av, ac, af = [], [], []
    cradle_rings = [(0.0, 0.02), (0.45, 0.03), (0.72, 0.09),
                    (0.88, 0.20), (0.97, 0.30), (1.04, 0.24),
                    (1.07, 0.10), (0.98, 0.0)]
    ASEGS = 36
    for rf, dz in cradle_rings:
        for k in range(ASEGS):
            a = 2 * math.pi * k / ASEGS
            wob = 1.0 + 0.04 * math.sin(a * 6 + 0.7)
            av.append(Vector((math.cos(a) * rf * shell_R * wob,
                              math.sin(a) * rf * shell_R * wob,
                              H + dz * shell_R)))
            shade = 0.70 + 0.22 * rf + 0.12 * math.sin(a * 5)
            if dz > 0.26:
                shade = 1.12           # worn pale rim lip
            elif rf < 0.5:
                shade *= 0.78          # shadowed bowl
            ac.append((shade, shade * 0.94, shade * 0.87))
    for i in range(len(cradle_rings) - 1):
        for k in range(ASEGS):
            a0 = i * ASEGS + k; a1 = i * ASEGS + (k + 1) % ASEGS
            af.append((a0, a1, a1 + ASEGS, a0 + ASEGS))
    cara_acc.add(av, af, ac)
    # claw prongs: curved carapace fingers rising from the cradle rim
    # and gripping the lower shell (front pair lower, so the split
    # and seam stay readable from the front)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.35
        grip = 0.55 if math.sin(a) < -0.6 else 1.0   # front = -Y
        pts = []
        for j in range(9):
            t = j / 8
            rr = shell_R * (1.04 - 0.20 * t * t)
            z = H + shell_R * (0.10 + 0.52 * grip * t ** 1.25)
            pts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, z)))
        radii = [shell_R * 0.075 * (1 - 0.62 * j / 8) for j in range(9)]
        cara_acc.tube(pts, radii, tint=0.95, sides=9, rng=rng,
                      shade_lo=0.55, shade_hi=1.05, wobble=0.04)
    # short blunt skirt plates tucked UNDER the soffit edge, angled
    # barely out -- a hem, not gills
    for k in range(24):
        a = 2 * math.pi * k / 24 + rng.uniform(-0.04, 0.04)
        rr = 0.94 * outline(a)
        centre = Vector((math.cos(a) * W * rr, math.sin(a) * D * rr,
                         H - 0.135 * S))
        out = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-math.sin(a), math.cos(a), 0))
        plen = rng.uniform(0.055, 0.085) * S
        pwid = plen * 0.55
        tint = rng.uniform(0.55, 0.85)
        pv, pc, pf = [], [], []
        for i in range(4):
            t = i / 3
            w = pwid * (0.45 + 0.55 * math.sin(math.pi * clamp(0.12 + 0.82 * t)))
            c = centre + out * (0.028 * S * t) + Vector((0, 0, -plen * t))
            for dx in (-w, 0, w):
                pv.append(c + side * dx
                          + out * (0.008 * S if dx == 0 else 0))
                s = tint * (0.9 - 0.3 * t)
                pc.append((s, s * 0.94, s * 0.87))
        for i in range(3):
            b = i * 3
            pf.append((b, b + 1, b + 4, b + 3))
            pf.append((b + 1, b + 2, b + 5, b + 4))
        cara_acc.add(pv, pf, pc)
    # worktop-top moss/leaf hosts (no thorns on the working surface)
    top_spots = []
    for _ in range(90):
        a = rng.uniform(0, 6.28); rf = rng.uniform(0.55, 1.0)
        pos = Vector((math.cos(a) * W * rf, math.sin(a) * D * rf, H + 0.03 * S))
        top_spots.append((pos, Vector((0, 0, 1)),
                          Vector((math.cos(a), math.sin(a), 0)), 0.10 * S))

    # ---- split carapace chamber: items are GROWN in here ----
    # Glossy bowling-ball shell, two hemispheres hinged at the back
    # rim; upper half opens by split_angle, tendon cords draw it,
    # veiny membrane bed + growth blob inside, seam glow leaking
    # through the split and pulsing. Scale plates armour the
    # exterior; moss/vines creep the LOWER half only (upper stays
    # clean glossy, per the design note).
    split_rad = math.radians(p.split_angle)
    thick = p.shell_thickness * S
    rim_lo, hinge, _top_lo = shell_acc.shell_half(
        chamber_c, shell_R, p.shell_squash, thick, False, 0.0, rng,
        seam_glow=p.seam_glow)
    rim_hi, _h, shell_top = shell_acc.shell_half(
        chamber_c, shell_R, p.shell_squash, thick, True, split_rad, rng,
        seam_glow=p.seam_glow)
    # seam glow ring on the lower rim: the light leaking through the
    # split when closed, the glowing lip when open
    seam_acc.torus(chamber_c, shell_R * 1.005, 0.0065 * S * (0.5 + p.seam_glow * 0.5),
                   tint=1.0, segs=56, sides=8)
    for i in range(len(seam_acc.g)):
        seam_acc.g[i] = 1.0
    # hinge knuckles at the back rim + small bone hinge pins
    for dx in (-0.42, 0.0, 0.42):
        hp = hinge + Vector((dx * shell_R, 0.01 * S, 0))
        cara_acc.ball(hp, shell_R * 0.13, tint=0.95, squash=0.85,
                      rng=rng, rings=10, segs=14)
    bone_acc.tube([hinge + Vector((-shell_R * 0.62, 0.02 * S, 0)),
                   hinge + Vector((shell_R * 0.62, 0.02 * S, 0))],
                  [0.016 * S, 0.016 * S], tint=1.0, sides=7, rng=rng,
                  cap_tip=False)
    # scale plates armouring the shell exterior (both halves; the
    # upper set rotates with the lid around the hinge)
    def shell_point(phi, th, upper):
        sp, cp = math.sin(phi), math.cos(phi)
        pos = chamber_c + Vector((shell_R * 1.01 * sp * math.cos(th),
                                  shell_R * 1.01 * sp * math.sin(th),
                                  shell_R * p.shell_squash * 1.01 * cp))
        if upper and split_rad:
            rel = pos - hinge
            c, sn = math.cos(-split_rad), math.sin(-split_rad)
            pos = hinge + Vector((rel.x, rel.y * c - rel.z * sn,
                                  rel.y * sn + rel.z * c))
        nrm = Vector((sp * math.cos(th), sp * math.sin(th),
                      cp / max(0.3, p.shell_squash))).normalized()
        if upper and split_rad:
            c, sn = math.cos(-split_rad), math.sin(-split_rad)
            nrm = Vector((nrm.x, nrm.y * c - nrm.z * sn,
                          nrm.y * sn + nrm.z * c))
        return pos, nrm
    for upper in (False, True):
        for row, phi in enumerate((0.55, 0.92, 1.30) if upper
                                  else (1.84, 2.22, 2.60)):
            count = 10 + row * 2
            for k in range(count):
                th = 2 * math.pi * (k + (0.5 if row % 2 else 0)) / count
                # keep the hinge zone at the back clear of plates
                if abs(math.atan2(math.sin(th - math.pi / 2),
                                  math.cos(th - math.pi / 2))) < 0.35 \
                        and abs(phi - math.pi / 2) < 0.45:
                    continue
                centre, nrm = shell_point(phi, th, upper)
                side = Vector((-math.sin(th), math.cos(th), 0))
                if upper and split_rad:
                    c, sn = math.cos(-split_rad), math.sin(-split_rad)
                    side = Vector((side.x, side.y * c - side.z * sn,
                                   side.y * sn + side.z * c))
                down = nrm.cross(side).normalized()
                if not upper:
                    down = -down
                plen = shell_R * rng.uniform(0.20, 0.28)
                pwid = plen * 0.52
                tint = rng.uniform(0.72, 1.0)
                pv, pc, pf = [], [], []
                for i in range(5):
                    t = i / 4
                    w = pwid * math.sin(math.pi * clamp(0.08 + 0.9 * t)) ** 1.2
                    cpos = centre + down * (plen * (t - 0.35)) \
                        + nrm * (0.016 * S * math.sin(t * math.pi)
                                 - 0.010 * S * t * t)
                    for dx, dn in ((-w, -0.006 * S), (0, 0.008 * S),
                                   (w, -0.006 * S)):
                        pv.append(cpos + side * dx + nrm * dn)
                        s_ = tint * (0.70 + 0.45 * t)
                        pc.append((s_, s_ * 0.94, s_ * 0.87))
                for i in range(4):
                    b = i * 3
                    pf.append((b, b + 1, b + 4, b + 3))
                    pf.append((b + 1, b + 2, b + 5, b + 4))
                cara_acc.add(pv, pf, pc)
    # moss / leaf hosts on the LOWER shell only
    for _ in range(150):
        phi = rng.uniform(1.62, 2.75)
        th = rng.uniform(0, 2 * math.pi)
        pos, nrm = shell_point(phi, th, False)
        heading = Vector((-math.sin(th), math.cos(th), 0))
        all_spots.append((pos + nrm * 0.01 * S, nrm, heading,
                          shell_R * 0.55))
    # membrane bed + growth blob inside
    bed_c = membrane_acc.membrane_bed(chamber_c, shell_R,
                                      p.membrane_veins, rng,
                                      seam_glow=p.seam_glow)
    blob_r = shell_R * 0.46 * p.blob_size * (0.55 + 0.45 * p.blob_stage)
    blob_c = bed_c + Vector((0, 0, blob_r * (0.55 + 0.35 * p.blob_stage)))
    blob_acc.growth_blob(blob_c, blob_r, p.blob_stage, rng,
                         seam_glow=p.seam_glow)
    # membrane tendons: cords from bed rim up to the shell rim and
    # in to the blob, amount by slider; they draw the bed taut
    n_tendon = int(round(p.membrane_tendons * 14))
    for i in range(n_tendon):
        th = 2 * math.pi * i / max(1, n_tendon) + rng.uniform(-0.15, 0.15)
        rim_p = chamber_c + Vector((math.cos(th) * shell_R * 0.94,
                                    math.sin(th) * shell_R * 0.94,
                                    -0.02 * shell_R))
        bed_p = Vector((math.cos(th) * shell_R * 0.62,
                        math.sin(th) * shell_R * 0.62,
                        bed_c.z + 0.10 * shell_R))
        mid = (rim_p + bed_p) / 2 + Vector((0, 0, 0.05 * shell_R))
        tpts = bezier(bed_p, mid, rim_p, 12)
        tradii = [0.013 * S * (0.7 + 0.3 * math.sin(math.pi * j / 12))
                  for j in range(13)]
        tendon_acc.tube(tpts, tradii, tint=0.9, sides=6, rng=rng,
                        shade_lo=0.5, shade_hi=0.95, glow_top=0.45)
        if i % 2 == 0:
            # feeder cord bed -> blob flank
            flank = blob_c + Vector((math.cos(th) * blob_r * 0.82,
                                     math.sin(th) * blob_r * 0.82,
                                     -blob_r * 0.15))
            fpts = bezier(bed_p, (bed_p + flank) / 2
                          + Vector((0, 0, 0.04 * shell_R)), flank, 10)
            fradii = [0.010 * S] * 11
            tendon_acc.tube(fpts, fradii, tint=0.95, sides=5, rng=rng,
                            shade_lo=0.55, shade_hi=1.0, glow_top=0.6)
    # lid tendon cords: upper shell sides -> cradle / branch tips,
    # the cords that draw the lid open (iris-door language)
    for sx in (-1, 1):
        lid_p, _n = shell_point(1.05, 0.0 if sx > 0 else math.pi, True)
        anchor = Vector((sx * (W + 0.10 * S), 0.18 * S, H + 0.05 * S))
        mid = (lid_p + anchor) / 2 + Vector((sx * 0.06 * S, 0, -0.05 * S))
        tpts = bezier(lid_p, mid, anchor, 16)
        tradii = [0.015 * S * (1 - 0.35 * abs(j / 16 - 0.5) * 2)
                  for j in range(17)]
        tendon_acc.tube(tpts, tradii, tint=0.92, sides=6, rng=rng,
                        shade_lo=0.5, shade_hi=0.95, glow_top=0.4)
        all_spots.extend(path_spots(tpts, tradii, step=3))
    # suspension tendrils: lid top / hinge -> each branch tip
    for tip in branch_tips:
        src = shell_top if tip.y < 0 else hinge + Vector((0, 0, 0.05 * S))
        mid = (src + tip) / 2 + Vector((0, 0, -0.06 * S))
        tpts = bezier(src, mid, tip, 16)
        tradii = [0.014 * S * (1 - 0.4 * abs(i / 16 - 0.5) * 2)
                  for i in range(17)]
        vine_acc.tube(tpts, tradii, tint=0.95, sides=6, rng=rng,
                      glow_top=0.5)
        all_spots.extend(path_spots(tpts, tradii, step=3))
    # chamber point light inside the split, breathing with the pulse;
    # stronger when open so the blob/membrane read from the front
    light_data = bpy.data.lights.new("Forge_ChamberLight", 'POINT')
    light_data.color = tuple(c * 0.24
                             for c in bf_get_recipe("vein")["emission"])
    open_frac = clamp(p.split_angle / 60.0)
    light_energy = (3.0 + 6.5 * open_frac) * p.seam_glow * S
    light_data.energy = light_energy
    light_data.shadow_soft_size = 0.22 * S
    light = bpy.data.objects.new("Forge_ChamberLight", light_data)
    light.location = chamber_c + Vector((0, -0.10 * shell_R, 0.10 * shell_R))
    light[TAG] = True
    # tagged like every generated part: component light, feel glow,
    # vein recipe (its colour/energy follow the vein emission)
    bf_tag_object(light, "vein", owner=BF_OWNER, component="light")
    drv = light_data.driver_add("energy").driver
    drv.type = 'SCRIPTED'
    var = drv.variables.new(); var.name = "frame"; var.type = 'SINGLE_PROP'
    var.targets[0].id_type = 'SCENE'; var.targets[0].id = bpy.context.scene
    var.targets[0].data_path = "frame_current"
    drv.expression = (f"{light_energy:.3f} * "
                      f"(0.79 + 0.42 * sin(frame * 0.11 * {p.pulse_speed:.3f}))")

    # ---- resin sacs: translucent amber clusters under the worktop ----
    n_sacs = int(round(p.resin_amount * 14))
    for i in range(n_sacs):
        a = 2 * math.pi * i / max(1, n_sacs) + rng.uniform(-0.2, 0.2)
        rf = rng.uniform(0.62, 0.92)
        top = Vector((math.cos(a) * W * rf, math.sin(a) * D * rf,
                      H - 0.14 * S))
        r = rng.uniform(0.055, 0.095) * S * (0.7 + 0.5 * p.resin_amount)
        centre = top + Vector((0, 0, -r * 1.75))
        resin_acc.ball(centre, r, tint=rng.uniform(0.9, 1.1), squash=1.25,
                       glow_c=0.22, lobes=0.05, rng=rng, rings=12, segs=16,
                       teardrop=0.7)
        vine_acc.tube([top + Vector((0, 0, 0.05 * S)),
                       centre + Vector((0, 0, r * 1.35))],
                      [0.009 * S, 0.007 * S], tint=0.9, sides=5, rng=rng)

    # ---- small bone pegs pinning the lashings ----
    for pos, out in lash_points:
        a = pos - out * 0.02 * S
        b = pos + out * 0.075 * S
        bone_acc.tube([a, b], [0.013 * S, 0.011 * S], tint=1.0, sides=6,
                      rng=rng, cap_tip=False)
        bone_acc.ball(b, 0.021 * S, tint=1.05, rng=rng, rings=8, segs=10)

    # ---- root tangle base: RAISED lumpy mound + root volume ----
    # v1.0 was a flat dark disc. Now a proper mound (centre ~0.30,
    # noise-lumped, terraced rings), thick buttress roots flaring
    # from each branch base down the mound, arching roots that lift
    # clear of the soil and dive back in, tangential crossing roots,
    # root knees and half-buried clods -- volume from every angle.
    MR = 1.34 * S
    def mound_h(rf, a):
        """Mound surface height at radius-frac rf, angle a (world)."""
        base = 0.30 * max(0.0, 1.0 - rf ** 1.7) + 0.012
        lump = 0.055 * (value_noise(
            Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, rf * 2.2)), 1.8)
            - 0.5) * (1.0 - rf * 0.55)
        terrace = 0.012 * math.sin(rf * 15.0 + a * 2.0)
        return max(0.0, (base + lump + terrace)) * S
    verts, colors, faces = [], [], []
    mound_rings = (0.0, 0.22, 0.45, 0.68, 0.86, 1.0, 1.08)
    for rf in mound_rings:
        for k in range(SEGS):
            a = 2 * math.pi * k / SEGS
            rr = rf * (1 + 0.09 * math.sin(a * 6 + 2.0)
                       + 0.05 * math.sin(a * 11))
            z = mound_h(rf, a) if rf <= 1.0 else -0.035 * S
            pos = Vector((math.cos(a) * MR * rr,
                          math.sin(a) * MR * 0.80 * rr, z))
            verts.append(pos)
            s = 0.42 + 0.55 * value_noise(pos, 4.5 / S) \
                + 0.22 * clamp(z / (0.30 * S))
            colors.append((s, s * 0.94, s * 0.86))
    for i in range(len(mound_rings) - 1):
        for k in range(SEGS):
            a0 = i * SEGS + k; a1 = i * SEGS + (k + 1) % SEGS
            faces.append((a0, a1, a1 + SEGS, a0 + SEGS))
    root_acc.add(verts, faces, colors)
    # moss/leaf hosts scattered over the mound top
    mound_spots = []
    for _ in range(110):
        a = rng.uniform(0, 6.28); rf = rng.uniform(0.25, 0.95)
        pos = Vector((math.cos(a) * MR * rf, math.sin(a) * MR * 0.80 * rf,
                      mound_h(rf, a) + 0.01 * S))
        mound_spots.append((pos, Vector((0, 0, 1)),
                            Vector((math.cos(a), math.sin(a), 0)), 0.16 * S))
    # buttress roots: thick flares from each branch base, running
    # down the mound and out past its edge (the stance made visible)
    for sx in (-1, 1):
        for sy in (-1, 1):
            base_a = math.atan2(sy * 0.64, sx * 0.92)
            for da, r0 in ((0.0, 0.085), (0.55, 0.058), (-0.55, 0.058)):
                a = base_a + da + rng.uniform(-0.08, 0.08)
                rpts, rradii = [], []
                steps = 13
                for i in range(steps):
                    t = i / (steps - 1)
                    rf = 0.52 + 0.68 * t
                    wob = math.sin(t * 5.0 + a * 3.0) * 0.05 * t
                    aa = a + wob
                    z = mound_h(min(rf, 1.0), aa) \
                        + (0.16 * (1 - t) ** 2 - 0.02 * t) * S
                    rpts.append(Vector((math.cos(aa) * MR * rf * 0.92,
                                        math.sin(aa) * MR * 0.80 * rf * 0.92,
                                        max(0.0, z))))
                    rradii.append(max(0.006 * S,
                                      r0 * S * p.branch_thickness
                                      * (1.25 - 1.1 * t ** 0.8)))
                root_acc.tube(rpts, rradii, tint=rng.uniform(0.85, 1.0),
                              sides=11, wobble=0.07, rng=rng, bark=1.0,
                              shade_lo=0.45, shade_hi=0.95)
                all_spots.extend(path_spots(rpts, rradii, step=2))
    # wandering + arching + crossing roots over the mound
    for n_root in range(46):
        a = rng.uniform(0, 6.28)
        arching = n_root % 3 == 0        # every third lifts clear
        crossing = n_root % 4 == 1       # some run tangentially
        heading = Vector((math.cos(a), math.sin(a), 0))
        if crossing:
            heading = Vector((-math.sin(a), math.cos(a), 0)) \
                * rng.choice((-1, 1))
        rf0 = rng.uniform(0.12, 0.5)
        pos = Vector((math.cos(a) * MR * rf0,
                      math.sin(a) * MR * 0.80 * rf0, 0))
        curl = rng.gauss(0, 0.6) * p.vine_wander
        rpts, rradii = [], []
        steps = rng.randint(10, 16)
        r0 = rng.uniform(0.042, 0.075) * S
        arch_h = rng.uniform(0.10, 0.20) * S if arching else 0.0
        for i in range(steps):
            t = i / max(1, steps - 1)
            rf = clamp(math.hypot(pos.x / MR, pos.y / (MR * 0.80)), 0, 1.2)
            pa = math.atan2(pos.y / 0.80, pos.x)
            ground = mound_h(min(rf, 1.0), pa)
            lift = arch_h * math.sin(math.pi * clamp(t * 1.15)) ** 1.4
            pos = Vector((pos.x, pos.y,
                          max(0.006 * S, ground + lift
                              + math.sin(i * 1.25 + a) * 0.016 * S
                              - 0.03 * S * t * t)))
            rpts.append(pos.copy())
            rradii.append(max(0.005 * S, r0 * (1 - t) ** 0.72
                              * (1 + 0.25 * math.sin(math.pi * t))))
            from mathutils import Matrix
            heading = Matrix.Rotation(
                (rng.gauss(0, 0.20) + curl * 0.06) * p.vine_wander,
                3, Vector((0, 0, 1))) @ heading
            if not crossing:
                out = Vector((pos.x, pos.y / 0.64, 0))
                if out.length > 1e-4:
                    heading = (heading + out.normalized() * 0.16).normalized()
            pos = pos + heading * (0.078 * S)
        root_acc.tube(rpts, rradii, tint=rng.uniform(0.8, 1.02), sides=10,
                      wobble=0.08, rng=rng, bark=1.0,
                      shade_lo=0.42, shade_hi=0.92)
        all_spots.extend(path_spots(rpts, rradii, step=2))
    # root knees + half-buried clods: lumpy squashed balls on the mound
    for _ in range(26):
        a = rng.uniform(0, 6.28); rf = rng.uniform(0.35, 1.02)
        c = Vector((math.cos(a) * MR * rf, math.sin(a) * MR * 0.80 * rf,
                    mound_h(min(rf, 1.0), a) + 0.005 * S))
        root_acc.ball(c, rng.uniform(0.055, 0.115) * S,
                      tint=rng.uniform(0.55, 0.95), squash=0.52,
                      lobes=0.16, rng=rng, rings=9, segs=13)

    # ---- overgrowth stamps over everything ----
    n_moss = stamp_moss(moss_acc, all_spots + top_spots + mound_spots,
                        p, rng, unit)
    n_leaf = stamp_leaves(leaf_acc, all_spots + top_spots + mound_spots,
                          p, rng, unit)
    n_thorn = stamp_thorns(thorn_acc, all_spots, p, rng, unit)

    parts = []
    def emit(name, acc, mat, component):
        if acc.f:
            ob = mesh_object(name, acc, mat)
            # Tag at build: bf_component (what the part is), bf_feel
            # (how it feels), bf_recipe (recipe from the material
            # bf_make_material just stamped; bf_material legacy
            # alias), bf_owner -- so the Materials accordion shows
            # only recipes present in the scene.
            recipe = mat.get("bf_recipe") if mat else None
            if recipe:
                bf_tag_object(ob, recipe, owner=BF_OWNER,
                              component=component)
            coll.objects.link(ob)
            parts.append(ob)
    # component -> shared recipe: carapace glossy clearcoat (worktop
    # + chamber shell), bark matte with grain, plants matte, membrane
    # wet, resin translucent, bone satin (pegs + thorns), vein glow
    # for the seam ring. Pulse products match v1.2 intensity.
    emit("Forge_Branches", branch_acc,
         forge_mat("Forge_Branch", "bark", p, grain=0.85), "branch")
    emit("Forge_Roots", root_acc,
         forge_mat("Forge_Root", "bark", p, grain=0.9), "root")
    emit("Forge_Worktop", cara_acc,
         forge_mat("Forge_Carapace", "carapace", p, grain=0.35), "worktop")
    emit("Forge_ChamberShell", shell_acc,
         forge_mat("Forge_ChamberShell", "carapace", p,
                   pulse=(1.15 * p.seam_glow, p.pulse_speed)), "chamber")
    emit("Forge_SeamGlow", seam_acc,
         forge_mat("Forge_SeamGlow", "vein", p,
                   # gain x0.24: vein emission is ~4x the old seam
                   # colour, product keeps v1.2 seam intensity
                   pulse=(0.37 * p.seam_glow, p.pulse_speed)), "seam")
    emit("Forge_MembraneBed", membrane_acc,
         forge_mat("Forge_MembraneBed", "membrane", p,
                   pulse=(1.05 * p.seam_glow, p.pulse_speed)), "membrane_bed")
    emit("Forge_GrowthBlob", blob_acc,
         forge_mat("Forge_GrowthBlob", "membrane", p,
                   pulse=(0.85 * p.seam_glow, p.pulse_speed)), "blob")
    emit("Forge_Tendons", tendon_acc,
         forge_mat("Forge_Tendon", "vine", p,
                   pulse=(0.7 * p.seam_glow, p.pulse_speed)), "tendon")
    emit("Forge_Resin", resin_acc,
         forge_mat("Forge_Resin", "resin", p,
                   pulse=(0.55 * p.seam_glow, p.pulse_speed)), "sac")  # resin emission is dimmer than the old resin colour
    emit("Forge_Vines", vine_acc,
         forge_mat("Forge_Vine", "vine", p,
                   pulse=(0.55 * p.seam_glow, p.pulse_speed)), "vine")
    emit("Forge_BonePegs", bone_acc,
         forge_mat("Forge_Bone", "bone", p), "peg")
    emit("Forge_Moss", moss_acc,
         forge_mat("Forge_Moss", "moss", p), "moss")
    emit("Forge_Leaves", leaf_acc,
         forge_mat("Forge_Leaf", "leaf", p), "leaf")
    emit("Forge_Thorns", thorn_acc,
         forge_mat("Forge_Thorn", "bone", p), "thorn")
    coll.objects.link(light)
    parts.append(light)
    # Safety net: tag anything in the generated collection a builder
    # forgot (from its material's recipe; light/empty -> reference).
    bf_tag_collection(coll, owner=BF_OWNER)
    force_material_preview()
    ensure_playing()
    stats = (f"Weird Forge grown: {len(parts)} parts, moss {n_moss}, "
             f"leaves {n_leaf}, thorns {n_thorn}, split {p.split_angle:.0f}° "
             f"— seam pulse playing")
    return parts, stats

# ---------------- properties / UI ----------------
_timer = [None]
def schedule_rebuild(self, context):
    p = context.scene.weird_forge
    if not p.live_update:
        return
    if not any(ob.get(TAG) for ob in bpy.data.objects):
        return  # nothing grown yet -- don't spawn on slider touch
    if _timer[0] is not None:
        try: bpy.app.timers.unregister(_timer[0])
        except Exception: pass
    def cb():
        _timer[0] = None
        build(context.scene.weird_forge)
        return None
    _timer[0] = cb
    bpy.app.timers.register(cb, first_interval=0.4)

F = bpy.props.FloatProperty; I = bpy.props.IntProperty
B = bpy.props.BoolProperty
class WeirdForgeProps(bpy.types.PropertyGroup):
    # Own sliders (debounced regrow) merged with the shared material
    # dials (live refresh, no regrow). Shell gloss and the old colour
    # props are gone: Carapace gloss/colour in Materials replace them.
    __annotations__ = {
        "live_update": B(name="Live regrow on slider change", default=True),
        "seed": I(name="Seed", default=20261216, min=0, max=99999999,
                  update=schedule_rebuild),
        # size
        "overall_scale": F(name="Overall scale", default=1.0, min=0.3,
                           max=3.0, update=schedule_rebuild),
        "worktop_height": F(name="Worktop height", default=1.0, min=0.5,
                            max=1.8, update=schedule_rebuild),
        "worktop_width": F(name="Worktop width", default=1.0, min=0.6,
                           max=1.8, update=schedule_rebuild),
        # branches
        "branch_thickness": F(name="Branch thickness", default=1.0,
                              min=0.35, max=2.2, update=schedule_rebuild),
        "branch_gnarl": F(name="Branch gnarl", default=1.0, min=0.0,
                          max=2.5, description="Wander + knobbiness of "
                          "the branch supports", update=schedule_rebuild),
        # moss
        "moss_coverage": F(name="Moss coverage", default=0.55, min=0.0,
                           max=1.0, update=schedule_rebuild),
        "moss_thickness": F(name="Moss thickness", default=1.0, min=0.1,
                            max=3.5, update=schedule_rebuild),
        # vines + thorns
        "vine_count": I(name="Vine count", default=12, min=0, max=40,
                        description="Spiral vines climbing the four "
                        "branches", update=schedule_rebuild),
        "vine_wander": F(name="Vine wander", default=1.0, min=0.0, max=2.5,
                         description="How much vines / twigs / roots "
                         "meander", update=schedule_rebuild),
        "thorn_density": F(name="Thorn density", default=0.35, min=0.0,
                           max=1.0, update=schedule_rebuild),
        "thorn_size": F(name="Thorn size", default=1.0, min=0.2, max=3.0,
                        update=schedule_rebuild),
        # leaves
        "leaf_count": I(name="Leaf count", default=260, min=0, max=800,
                        update=schedule_rebuild),
        "leaf_size": F(name="Leaf size", default=1.0, min=0.2, max=3.0,
                       update=schedule_rebuild),
        "leaf_curl": F(name="Leaf curl", default=0.45, min=0.0, max=1.5,
                       update=schedule_rebuild),
        # carapace chamber (split bowling ball; items grown inside)
        "shell_size": F(name="Shell size", default=1.0, min=0.45, max=1.9,
                        description="Chamber shell radius",
                        update=schedule_rebuild),
        "shell_squash": F(name="Shell squash", default=0.92, min=0.55,
                          max=1.35, description="Bowling ball (1.0) to "
                          "egg / squashed pod", update=schedule_rebuild),
        "split_angle": F(name="Split angle", default=22.0, min=0.0,
                         max=80.0, description="0 = closed, seam glow "
                         "leaking; 80 = lid thrown back on its hinge",
                         update=schedule_rebuild),
        "shell_thickness": F(name="Shell thickness", default=0.045,
                             min=0.012, max=0.14, description="Wall "
                             "thickness, reads at the split rim",
                             update=schedule_rebuild),
        "seam_glow": F(name="Seam glow", default=1.0, min=0.0, max=3.0,
                       description="Light leaking through the split, "
                       "membrane veins and blob", update=schedule_rebuild),
        "membrane_veins": F(name="Membrane veins", default=1.0, min=0.0,
                            max=2.0, update=schedule_rebuild),
        "membrane_tendons": F(name="Membrane tendons", default=0.8,
                              min=0.0, max=1.8, description="Cords "
                              "drawing the bed taut and feeding the blob",
                              update=schedule_rebuild),
        "blob_size": F(name="Growth blob size", default=1.0, min=0.2,
                       max=1.8, update=schedule_rebuild),
        "blob_stage": F(name="Growth stage", default=0.55, min=0.0, max=1.0,
                        description="0 = glorp puddle, 1 = lobed form with "
                        "seam and sprout", update=schedule_rebuild),
        "pulse_speed": F(name="Pulse speed", default=1.1, min=0.0, max=4.0,
                         update=schedule_rebuild),
        "resin_amount": F(name="Resin amount", default=0.7, min=0.0,
                          max=1.5, description="Resin sac count + size "
                          "under the worktop", update=schedule_rebuild),
        # no recipe list: dials pre-registered for every embedded
        # recipe, so any folder override has sliders; the accordion
        # itself is scoped to RECIPES_USED + present/folder extras
        **bf_material_annotations(update=_mat_update),
    }

class WeirdForgePreferences(bpy.types.AddonPreferences):
    # runtime materials v2: folder of recipe .json files (also
    # picker in the Materials accordion); empty = ~/BioForge
    # Materials, then embedded fallback
    bl_idname = __name__
    __annotations__ = {**bf_preference_annotations()}
    def draw(self, context):
        bf_draw_preferences(self.layout, self)

class WEIRDFORGE_OT_build(bpy.types.Operator):
    bl_idname = "weird_forge.build"; bl_label = "Build Weird Forge"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        _parts, msg = build(context.scene.weird_forge)
        self.report({'INFO'}, msg)
        return {'FINISHED'}

class WEIRDFORGE_OT_play(bpy.types.Operator):
    bl_idname = "weird_forge.play_pulse"; bl_label = "Play / Pause Pulse"
    def execute(self, context):
        try: bpy.ops.screen.animation_play()
        except Exception: pass
        return {'FINISHED'}

class _Panel(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'
    bl_category = "Weird Forge"
    def props(self, context): return context.scene.weird_forge
    def draw_props(self, layout, p, keys):
        for k in keys: layout.prop(p, k)

class WEIRDFORGE_PT_main(_Panel):
    bl_idname = "WEIRDFORGE_PT_main"; bl_label = "Weird Forge"
    def draw(self, context):
        p = self.props(context)
        lay = self.layout
        lay.operator("weird_forge.build", icon='OUTLINER_OB_CURVE')
        lay.operator("weird_forge.play_pulse", icon='PLAY')
        lay.label(text="Mossy branches, split carapace chamber", icon='INFO')
        lay.prop(p, "live_update")
        lay.prop(p, "seed")

class WEIRDFORGE_PT_size(_Panel):
    bl_idname = "WEIRDFORGE_PT_size"; bl_label = "Size"
    bl_parent_id = "WEIRDFORGE_PT_main"
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("overall_scale", "worktop_height", "worktop_width"))

class WEIRDFORGE_PT_branches(_Panel):
    bl_idname = "WEIRDFORGE_PT_branches"; bl_label = "Branches"
    bl_parent_id = "WEIRDFORGE_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("branch_thickness", "branch_gnarl"))

class WEIRDFORGE_PT_moss(_Panel):
    bl_idname = "WEIRDFORGE_PT_moss"; bl_label = "Moss"
    bl_parent_id = "WEIRDFORGE_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("moss_coverage", "moss_thickness"))

class WEIRDFORGE_PT_vines(_Panel):
    bl_idname = "WEIRDFORGE_PT_vines"; bl_label = "Vines + Thorns"
    bl_parent_id = "WEIRDFORGE_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("vine_count", "vine_wander",
                         "thorn_density", "thorn_size"))

class WEIRDFORGE_PT_leaves(_Panel):
    bl_idname = "WEIRDFORGE_PT_leaves"; bl_label = "Leaves"
    bl_parent_id = "WEIRDFORGE_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        self.draw_props(self.layout, self.props(context),
                        ("leaf_count", "leaf_size", "leaf_curl"))

class WEIRDFORGE_PT_chamber(_Panel):
    bl_idname = "WEIRDFORGE_PT_chamber"; bl_label = "Chamber + Resin"
    bl_parent_id = "WEIRDFORGE_PT_main"
    def draw(self, context):
        p = self.props(context)
        self.draw_props(self.layout, p,
                        ("shell_size", "shell_squash", "split_angle",
                         "shell_thickness", "seam_glow",
                         "membrane_veins", "membrane_tendons",
                         "blob_size", "blob_stage",
                         "pulse_speed", "resin_amount"))
        self.layout.operator("weird_forge.play_pulse", icon='PLAY')

class WEIRDFORGE_PT_materials(_Panel):
    bl_idname = "WEIRDFORGE_PT_materials"; bl_label = "Materials"
    bl_parent_id = "WEIRDFORGE_PT_main"; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        # identical shared accordion: folder picker + Reload,
        # gloss/colour/subsurface per recipe present in the scene
        # (Show all overrides), live refresh without regrowing
        bf_draw_materials(self.layout, self.props(context), RECIPES_USED,
                          owner=BF_OWNER, context=context)

# weird_forge.reload_materials (per-owner idname, shared library)
WEIRDFORGE_OT_reload_materials = bf_make_reload_operator(BF_OWNER,
                                                         "weird_forge")

CLASSES = (WeirdForgeProps, WeirdForgePreferences,
           WEIRDFORGE_OT_build, WEIRDFORGE_OT_play,
           WEIRDFORGE_OT_reload_materials,
           WEIRDFORGE_PT_main, WEIRDFORGE_PT_size, WEIRDFORGE_PT_branches,
           WEIRDFORGE_PT_moss, WEIRDFORGE_PT_vines, WEIRDFORGE_PT_leaves,
           WEIRDFORGE_PT_chamber, WEIRDFORGE_PT_materials)

def menu_fn(self, context):
    self.layout.operator("weird_forge.build", icon='OUTLINER_OB_CURVE')

def register():
    bf_configure(owner=BF_OWNER, module=__name__, scene_attr="weird_forge")
    for c in CLASSES: bpy.utils.register_class(c)
    bpy.types.Scene.weird_forge = bpy.props.PointerProperty(
        type=WeirdForgeProps)
    bpy.types.VIEW3D_MT_mesh_add.append(menu_fn)

def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(menu_fn)
    del bpy.types.Scene.weird_forge
    for c in reversed(CLASSES): bpy.utils.unregister_class(c)

if __name__ == "__main__":
    try: register()
    except Exception: pass
    build(bpy.context.scene.weird_forge)
