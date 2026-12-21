# BioForge Weird Homestead -- Blender add-on / script (v1.4.1 CSG socket, centre drop)
# Sibling to Weird Iris Portal, Weird Gauntlet, Weird Overgrowth,
# Weird Forge. Grown homestead pieces on the 2.5 m
# building increment (Adam 2026-12-17/21):
#   * Root Floor Tile   -- bark slab, root network whose edge anchors sit
#                          at fixed fractions so neighbouring tiles' roots
#                          meet, moss cushions, vine tendrils, leaves.
#   * Chitin-Glass Wall -- 2.5x2.5 m panel, carapace frame,
#                          translucent membrane pane with
#                          glowing vein branching, moss, climbing vine.
#   * Briar Wall/Fence  -- bark posts + rails, woven withies/strands,
#                          bone thorns, leaves, moss.
#   * Iris Wall Socket  -- 2.5x2.5 m wall panel (Adam dimension
#                          ruling 2026-12-17: walls are 2.5x2.5 m
#                          standard increment, iris socketed into
#                          one panel; floor slab also 2.5x2.5 m).
#                          v1.4 CSG ruling (Adam, 2026-12-17): the
#                          v1.3 filler wedges showed black/pink seam
#                          bits around the iris cutout, so the socket
#                          is now ONE solid wall panel with the iris
#                          shape CSG-cut out of it (boolean
#                          DIFFERENCE, exact solver, applied, cutter
#                          removed) and the iris pops into the wall --
#                          no wedge seams, no collar, and no caulk
#                          needed at the iris join (caulk trim stays
#                          on the outer panel junctions only). The
#                          "Iris overlap into wall (cm)" slider
#                          (0-4, default 1.5) makes the cut hole that
#                          much smaller than the iris tube's outer
#                          ellipse, so the tube overlaps the wall
#                          edge all round instead of butting it.
# v1.3: dedicated Chitin-Glass Wall sliders (frame width/gloss, pane
# clear/tint, vein density/glow, moss/vine, corner posts) + socket.
# The building increment is 2.5 m (Adam 2026-12-17, reflected
# in the Godot world 2026-12-21): floor slab 2.5x2.5x0.1 m
# (top y=0), wall/socket panels 2.5x2.5 m, story 2.5 m,
# caulk vine junctions. Decoration is clamped inside the
# panel footprint, so pieces snap edge-to-edge on the 2.5 m
# grid with no overlap or gap. (Briar fence still deals on
# its own 1 m tile until it joins the module.)
# Scale references: a 1.7 m human figure and a 1 m ground grid, each
# with its own toggle. v1.5.3 (Adam GUI export 2026-12-18: sample guy
# rode along in the .glb): references default OFF and are render-hidden
# ALWAYS (hide_render=True even when shown for a scale check), so a
# glTF export with Renderable Objects ticked excludes them; marked
# bf_export=False. They are viewport rulers, never model parts.
# Sliders in N-panel "Weird Homestead" (accordion sub-panels), debounced
# live rebuild. Shared BioForge materials v2 from birth: the library
# below is embedded between sync markers (edit the canonical
# bioforge-materials/bioforge_materials.py, run sync_materials.py);
# folder JSON recipes override it, embedded recipes are the fallback.
bl_info = {
    "name": "BioForge Weird Homestead",
    "author": "Marlowe for Adam Bailey",
    "version": (1, 5, 5),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > Weird Homestead",
    "description": "2.5 m grown building pieces: root floor, chitin-glass "
                   "wall, briar wall/fence, iris wall socket, scale references",
    "category": "Add Mesh",
}
import bpy, math, random
from mathutils import Vector, Euler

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

BF_OWNER = "weird_homestead"
TAG = "weird_homestead"          # custom prop marking our objects
TILE = 1.0                       # floor tile metres
WALL_W = 2.5                     # wall panel width (Adam ruling)
WALL_H = 2.5                     # wall panel height
HUMAN_H = 1.7
RECIPES_USED = ["bark", "moss", "vine", "leaf", "carapace", "membrane",
                "vein", "bone", "resin", "thorn"]  # thorn: briar wall (test caught missing dial)
PIECES = ("ROOT_FLOOR", "CHITIN_GLASS", "BRIAR_WALL", "IRIS_SOCKET")
PIECE_LABEL = {"ROOT_FLOOR": "RootFloor", "CHITIN_GLASS": "ChitinGlass",
               "BRIAR_WALL": "BriarWall", "IRIS_SOCKET": "IrisSocket"}
# House iris in a 2.5 m panel: torus thicker/taller (tube 0.15,
# oval 1.08), outer ellipse 2.30 wide x 2.46 tall, centre 1.25 m
# (2 cm centre drop, Adam 2026-12-17: outer top 2.48 m, CSG hole
# top 2.465 m at default overlap, 35 mm top band, no tangent sliver),
# inner opening ~1.86 m tall for 1.7-1.8 m people. The v1.4 CSG
# hole is this outer ellipse shrunk by the overlap slider, so the
# iris tube overlaps the cut wall edge -- overlap, never a gap.
IRIS_CENTRE_Z = 1.25
IRIS_OUTER_RX = 1.15
IRIS_OUTER_RZ = 1.23

# Object tagging (v1.2 retrofit): geometry is merged per recipe, so each
# generated mesh object carries the meaningful component that recipe's
# geometry mostly IS in that piece (bf_component), its feel
# (bf_feel, via canonical bf_tag_object / bf_feel_for) and its material
# recipe (bf_recipe). Empties and scale references are tagged too:
# root_empty / human / grid, all with bf_recipe "reference" so genre
# theming and the materials accordion leave them alone. "frame" has no
# defined feel in the canonical library yet, so bf_feel_for assigns it
# glossy from its carapace recipe and records it in
# bf_undefined_components() -- undefined is OK, untagged is not.
COMPONENT_BY_PIECE_RECIPE = {
    "ROOT_FLOOR": {
        "bark": "root", "moss": "moss", "vine": "vine", "leaf": "leaf",
        "carapace": "shell_plate", "membrane": "membrane",
        "vein": "vein", "bone": "peg", "resin": "berry",
        # v1.5 tuple pieces: top skin / ceiling underside
        "floor_top": "floor_top", "ceiling_membrane": "ceiling_membrane",
    },
    "CHITIN_GLASS": {
        "bark": "post", "moss": "moss", "vine": "vine", "leaf": "leaf",
        "carapace": "frame", "membrane": "pane",
        "vein": "vein", "bone": "peg", "resin": "berry",
    },
    "BRIAR_WALL": {
        "bark": "post", "moss": "moss", "vine": "withy", "leaf": "leaf",
        "carapace": "frame", "membrane": "pane",
        "vein": "vein", "bone": "thorn", "resin": "berry",
    },
    "IRIS_SOCKET": {
        "bark": "socket_root", "moss": "moss", "vine": "vine",
        "leaf": "leaf", "carapace": "socket_frame",
        "membrane": "socket_wall", "vein": "vein",
        "bone": "peg", "resin": "berry",
    },
}
REFERENCE_COMPONENTS = ("root_empty", "human", "grid", "reference")


def _mat_update(self, context):
    """Materials accordion dial moved: live-refresh, no regrow."""
    bf_refresh_materials(self, BF_OWNER)


# --------------------------------------------------------------------------
# Geometry accumulator: merged verts/faces per recipe, so each piece is a
# handful of objects (one per material) instead of hundreds of blobs.
# --------------------------------------------------------------------------
def _basis(tangent):
    t = tangent.normalized()
    ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
    n = t.cross(ref).normalized()
    return n, t.cross(n).normalized()


class Geo:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.smooth = []
        # Per-vertex material channels (v1.5 floor skin): name ->
        # list aligned with verts; RGBA tuples for colour attributes
        # (Col / vein_glow), floats for vein_mask / pulse_phase /
        # floor_rough. Genre Reroll recolours Col/vein_glow pre-bake.
        self.attrs = {}

    def _add(self, verts, faces, smooth=False):
        base = len(self.verts)
        self.verts.extend(verts)
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
            self.smooth.append(smooth)

    def box(self, center, size, rot=(0, 0, 0)):
        """Axis box, optionally Euler-rotated. Corners duplicated per
        face so flat faces stay crisp next to smooth tubes."""
        c, s = Vector(center), Vector(size)
        m = Euler(rot).to_matrix()
        corner = [Vector((x * s.x / 2, y * s.y / 2, z * s.z / 2))
                  for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        # index bits: x=4? built x-major: i = xi*4 + yi*2 + zi
        quads = [(0, 1, 3, 2), (4, 6, 7, 5),      # -x, +x
                 (0, 4, 5, 1), (2, 3, 7, 6),      # -y, +y
                 (0, 2, 6, 4), (1, 5, 7, 3)]      # -z, +z
        verts, faces = [], []
        for q in quads:
            faces.append(tuple(len(verts) + i for i in range(4)))
            verts.extend(c + m @ corner[i] for i in q)
        self._add(verts, faces, smooth=False)

    def tube(self, points, radii, sides=7):
        """Tapered tube along a polyline, capped ends."""
        pts = [Vector(p) for p in points]
        if isinstance(radii, (int, float)):
            radii = [radii] * len(pts)
        rings, n = [], None
        for i, p in enumerate(pts):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == len(pts) - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            if t.length < 1e-9:
                t = Vector((0, 0, 1))
            t = t.normalized()
            if n is None:
                n, _ = _basis(t)
            else:  # parallel-transport-ish: project previous normal
                n = n - t * n.dot(t)
                if n.length < 1e-6:
                    n, _ = _basis(t)
                n = n.normalized()
            b = t.cross(n).normalized()
            rings.append([p + radii[i] * (math.cos(a) * n + math.sin(a) * b)
                          for a in (2 * math.pi * k / sides
                                    for k in range(sides))])
        verts = [v for ring in rings for v in ring]
        faces = []
        for i in range(len(rings) - 1):
            for k in range(sides):
                k2 = (k + 1) % sides
                faces.append((i * sides + k, i * sides + k2,
                              (i + 1) * sides + k2, (i + 1) * sides + k))
        # caps as fans around end centres
        c0, c1 = len(verts), len(verts) + 1
        verts += [pts[0], pts[-1]]
        last = (len(rings) - 1) * sides
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((c0, k2, k))
            faces.append((c1, last + k, last + k2))
        self._add(verts, faces, smooth=True)

    def cone(self, base, tip, radius, sides=7):
        base, tip = Vector(base), Vector(tip)
        d = tip - base
        if d.length < 1e-9:
            return
        n, b = _basis(d)
        ring = [base + radius * (math.cos(a) * n + math.sin(a) * b)
                for a in (2 * math.pi * k / sides for k in range(sides))]
        verts = ring + [tip, base]
        faces = [(k, (k + 1) % sides, sides) for k in range(sides)]
        faces += [(sides + 1, (k + 1) % sides, k) for k in range(sides)]
        self._add(verts, faces, smooth=True)

    def blob(self, center, radii, seg=10, rings=7):
        c, r = Vector(center), Vector(radii)
        verts = []
        for i in range(rings + 1):
            phi = math.pi * i / rings
            for k in range(seg):
                th = 2 * math.pi * k / seg
                verts.append(c + Vector((r.x * math.sin(phi) * math.cos(th),
                                         r.y * math.sin(phi) * math.sin(th),
                                         r.z * math.cos(phi))))
        faces = []
        for i in range(rings):
            for k in range(seg):
                k2 = (k + 1) % seg
                faces.append((i * seg + k, i * seg + k2,
                              (i + 1) * seg + k2, (i + 1) * seg + k))
        self._add(verts, faces, smooth=True)

    def leaf(self, center, direction, size, lift=0.35, shape='POINTED'):
        """Alien leaf: pointed / fork / ribbon / fan, thin prism.
        Shape changes length, width and tip split; same cheap geometry."""
        c, d = Vector(center), Vector(direction)
        if d.length < 1e-9:
            d = Vector((1, 0, 0))
        d = d.normalized()
        side = Vector((0, 0, 1)).cross(d)
        if side.length < 1e-6:
            side = Vector((0, 1, 0))
        side = side.normalized()
        up = d.cross(side).normalized()
        length, width = {'POINTED': (1.0, 0.32), 'FORK': (1.05, 0.30),
                         'RIBBON': (1.75, 0.13), 'FAN': (0.82, 0.58)}[shape]
        tip = c + d * size * length + up * size * lift
        tail = c - d * size * 0.25
        left = c + d * size * 0.35 + side * size * width + up * size * 0.1
        right = c + d * size * 0.35 - side * size * width + up * size * 0.1
        if shape == 'FORK':  # twin tips with a notch between
            top = [tail, left, tip + side * size * 0.16,
                   c + d * size * 0.72 + up * size * lift * 0.7,
                   tip - side * size * 0.16, right]
            t = up * 0.0025
            verts = top + [v - t for v in top]
            n = len(top)
            faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
            faces += [(i, i + n, (i + 1) % n + n, (i + 1) % n)
                      for i in range(n)]
            self._add(verts, faces, smooth=False)
            return
        t = up * 0.0025
        top = [tail, left, tip, right]
        verts = top + [v - t for v in top]
        faces = [(0, 1, 2, 3), (7, 6, 5, 4),
                 (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        self._add(verts, faces, smooth=False)

    def pane(self, width, height, z0, thickness, bulge, seg=8):
        """Membrane pane in the XZ plane, gently bulging toward +Y."""
        def pt(u, v, back):
            y = bulge * math.sin(math.pi * u) * math.sin(math.pi * v)
            return Vector((-width / 2 + width * u,
                           y - (thickness if back else 0.0),
                           z0 + height * v))
        verts, faces = [], []
        for back in (False, True):
            for j in range(seg + 1):
                for i in range(seg + 1):
                    verts.append(pt(i / seg, j / seg, back))
        n = seg + 1
        for j in range(seg):
            for i in range(seg):
                a = j * n + i
                faces.append((a, a + n, a + n + 1, a + 1))               # front (+Y)
                b = a + n * n
                faces.append((b, b + 1, b + n + 1, b + n))               # back
        for i in range(seg):  # rim: bottom, top, left, right
            faces.append((i, n * n + i, n * n + i + 1, i + 1))
            a, b = seg * n + i, n * n + seg * n + i
            faces.append((a, a + 1, b + 1, b))
            a, b = i * n, n * n + i * n
            faces.append((a, b, b + n, a + n))
            a, b = i * n + seg, n * n + i * n + seg
            faces.append((a, a + n, b + n, b))
        self._add(verts, faces, smooth=True)


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def wander_path(rng, start, end, steps, amount, z_fn=None):
    """Polyline start->end with seeded sideways wander (endpoints exact,
    so edge anchors stay put however the seed/variation sliders move)."""
    s, e = Vector(start), Vector(end)
    d = e - s
    side = Vector((-d.y, d.x, 0))
    side = side.normalized() if side.length > 1e-9 else Vector((1, 0, 0))
    pts = []
    for i in range(steps + 1):
        t = i / steps
        p = s.lerp(e, t)
        if 0 < i < steps:
            p += side * rng.uniform(-amount, amount) * math.sin(math.pi * t)
        if z_fn is not None:
            p.z = z_fn(t)
        pts.append(p)
    return pts


# --------------------------------------------------------------------------
# Piece builders. Each returns {recipe: Geo} in tile-local metres.
# Footprint contract: floor x,y in [-0.5, 0.5], top at z=0; walls
# x in [-0.5, 0.5], z in [0, wall_height], centred on y=0. Decoration
# is clamped inside the footprint; only thorn tips / pane bulge may
# pass the wall *thickness* (never the 1 m width).
# --------------------------------------------------------------------------
def _moss_scatter(geo, rng, p, count, place):
    """place(rng) -> (center, max_radius) or None to skip."""
    for _ in range(count):
        got = place(rng)
        if got is None:
            continue
        c, rmax = got
        for _ in range(3):
            r = rng.uniform(0.3, 0.75) * rmax * p.moss_size
            cc = Vector(c) + Vector((rng.uniform(-0.5, 0.5) * rmax,
                                     rng.uniform(-0.5, 0.5) * rmax, 0))
            geo.blob(cc, (r, r * rng.uniform(0.7, 1.0), r * 0.55),
                     seg=9, rings=6)


def _vine_run(geos, rng, p, start, end, steps=7, leaf_chance=0.55,
              wander=0.09):
    """One wandering vine with leaves, endpoints exact."""
    pts = wander_path(rng, start, end, steps,
                      wander * p.variation + 0.015)
    r = 0.011 * p.vine_thickness
    geos["vine"].tube(pts, [r * (1.25 - 0.6 * i / steps)
                            for i in range(steps + 1)], sides=6)
    for pt in pts[1:-1]:
        if rng.random() < leaf_chance * p.leaf_amount:
            ang = rng.uniform(0, 2 * math.pi)
            geos["leaf"].leaf(pt + Vector((0, 0, 0.012)),
                              Vector((math.cos(ang), math.sin(ang), 0.45)),
                              rng.uniform(0.035, 0.06) * p.leaf_size)
    return pts



def _value_noise(rng, cells):
    """Seeded value-noise grid + bilinear sampler over the 1 m canvas.
    Moss/soil patches come from this, never from disc blobs."""
    grid = [[rng.random() for _ in range(cells + 1)]
            for _ in range(cells + 1)]
    def sample(x, y):
        u = clamp((x + 0.5) * cells, 0.0, cells - 1e-6)
        v = clamp((y + 0.5) * cells, 0.0, cells - 1e-6)
        i, j = int(u), int(v)
        fu, fv = u - i, v - j
        su, sv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        a = grid[j][i] * (1 - su) + grid[j][i + 1] * su
        b = grid[j + 1][i] * (1 - su) + grid[j + 1][i + 1] * su
        return a * (1 - sv) + b * sv
    return sample


def _seg_field(paths):
    """Bucketed segment distance field over the canvas: paths is a
    list of (points, width, strength). Returns fn(x, y) ->
    (profile 0..1, nearest width) with profile exp(-(d/width)^2)."""
    cell = 0.08
    buckets = {}
    segs = []
    for pts, width, strength in paths:
        for a, b in zip(pts, pts[1:]):
            idx = len(segs)
            segs.append((a.x, a.y, b.x, b.y, width, strength))
            reach = width * 2.6
            i0 = int((min(a.x, b.x) - reach + 0.5) / cell)
            i1 = int((max(a.x, b.x) + reach + 0.5) / cell)
            j0 = int((min(a.y, b.y) - reach + 0.5) / cell)
            j1 = int((max(a.y, b.y) + reach + 0.5) / cell)
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    buckets.setdefault((i, j), []).append(idx)
    def field(x, y):
        key = (int((x + 0.5) / cell), int((y + 0.5) / cell))
        best, best_w = 0.0, 0.02
        for idx in buckets.get(key, ()):
            ax, ay, bx, by, width, strength = segs[idx]
            dx, dy = bx - ax, by - ay
            ll = dx * dx + dy * dy
            tt = 0.0 if ll < 1e-12 else clamp(
                ((x - ax) * dx + (y - ay) * dy) / ll, 0.0, 1.0)
            d = math.hypot(x - (ax + dx * tt), y - (ay + dy * tt))
            prof = strength * math.exp(-(d / width) ** 2)
            if prof > best:
                best, best_w = prof, width
        return best, best_w
    return field


def _lerp3(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def build_root_floor(p, rng):
    """Inner slab (Adam 2026-12-17): 2.5x2.5x0.1 m, top datum z=0.
    Roots/moss/wear live in the MATERIAL, not chunky geometry: a
    subdivided top skin carries Col / vein_glow / vein_mask /
    pulse_phase / floor_rough vertex channels (root network distance
    field + seeded noise moss patches -- no grey discs), relief is a
    few mm. Underside is a distinct membrane ceiling skin (Inner
    slab = floor above, ceiling below). Caulk vine trim + corner
    knots hide slab seams. Edge anchors fixed so roots meet across
    seams at any seed; interiors wander per seed/tile."""
    geos = {r: Geo() for r in RECIPES_USED}
    t = p.floor_thickness
    k = p.floor_size
    # Slab core inset + perimeter skirt full height: top at datum,
    # bottom -t, but the core bottom sits above the ceiling skin so
    # the membrane underside is what you see from below.
    geos["bark"].box((0, 0, -(t - 0.014) / 2), (0.96, 0.96, t - 0.014))
    for sx, sy, size in ((0, -0.49, (1.0, 0.02, t)), (0, 0.49, (1.0, 0.02, t)),
                         (-0.49, 0, (0.02, 0.96, t)), (0.49, 0, (0.02, 0.96, t))):
        geos["bark"].box((sx, sy, -t / 2), size)
    anchors = [(-0.5, -0.25), (-0.5, 0.25), (0.5, -0.25), (0.5, 0.25),
               (-0.25, -0.5), (0.25, -0.5), (-0.25, 0.5), (0.25, 0.5)]
    hub = Vector((rng.uniform(-0.06, 0.06) * p.variation,
                  rng.uniform(-0.06, 0.06) * p.variation, 0))
    wander = 0.05 + 0.16 * p.floor_root_wander * p.variation
    w0 = 0.027 * p.member_size * p.floor_root_thickness
    root_paths, vein_paths = [], []
    def path(start, end, steps=7):
        pts = wander_path(rng, start, end, steps, wander)
        for pt in pts[1:-1]:
            pt.x = clamp(pt.x, -0.49, 0.49)
            pt.y = clamp(pt.y, -0.49, 0.49)
        smooth = []
        ext = [pts[0]] + pts + [pts[-1]]
        for i in range(len(pts) - 1):
            p0, p1, p2, p3 = ext[i:i + 4]
            for k in range(4):
                tt = k / 4.0
                smooth.append(0.5 * ((2 * p1) + (-p0 + p2) * tt
                    + (2 * p0 - 5 * p1 + 4 * p2 - p3) * tt * tt
                    + (-p0 + 3 * p1 - 3 * p2 + p3) * tt ** 3))
        smooth.append(pts[-1])
        return smooth
    main = []
    for ax, ay in anchors:
        pts = path(Vector((ax, ay, 0)), hub)
        main.append(pts)
        root_paths.append((pts, w0, 1.0))
        vein_paths.append((pts, w0 * 0.16, 1.0))
    extra = max(0, p.floor_root_count - len(anchors))
    for _ in range(extra):
        side_a = rng.randrange(4)
        side_b = (side_a + rng.choice((1, 2, 3))) % 4
        def edge_pt(side):
            u = rng.uniform(-0.42, 0.42)
            return [Vector((-0.5, u, 0)), Vector((u, -0.5, 0)),
                    Vector((0.5, u, 0)), Vector((u, 0.5, 0))][side]
        root_paths.append((path(edge_pt(side_a), edge_pt(side_b), 8),
                           w0 * rng.uniform(0.45, 0.85), 0.9))
    for pts in main:  # branch rootlets
        for _ in range(2):
            mid = pts[rng.randint(2, 5)]
            ang = rng.uniform(0, 2 * math.pi)
            end = mid + Vector((math.cos(ang), math.sin(ang), 0)) \
                * rng.uniform(0.13, 0.28)
            end.x = clamp(end.x, -0.46, 0.46)
            end.y = clamp(end.y, -0.46, 0.46)
            root_paths.append((path(mid, end, 4), w0 * 0.42, 0.85))
    if p.floor_edge_overlap > 0.02:  # braid hugging each seam
        inset = 0.5 - 0.018
        for a, b in [((-inset, -inset), (inset, -inset)),
                     ((inset, -inset), (inset, inset)),
                     ((inset, inset), (-inset, inset)),
                     ((-inset, inset), (-inset, -inset))]:
            pts = wander_path(rng, Vector((*a, 0)), Vector((*b, 0)), 9,
                              0.012 * p.floor_edge_overlap)
            root_paths.append((pts, w0 * 0.55 * p.floor_edge_overlap, 0.9))
    root_field = _seg_field(root_paths)
    vein_field = _seg_field(vein_paths)
    moss_n = _value_noise(rng, 7)
    moss_fine = _value_noise(rng, 18)
    soil_n = _value_noise(rng, 12)
    fill = p.floor_gap_fill
    moss_amt = p.moss_amount * (0.4 + p.floor_gap_amount) \
        if fill in ('MOSS', 'MIXED') else 0.0
    memb_amt = p.floor_gap_amount if fill in ('MEMBRANE', 'MIXED') else 0.0
    soil_amt = p.floor_gap_amount if fill in ('SOIL', 'MIXED') else 0.0
    # --- top skin --------------------------------------------------
    N = 88
    top = Geo()
    cols, glows, masks, phases, roughs = [], [], [], [], []
    relief = 0.011 * p.floor_root_relief
    for j in range(N + 1):
        for i in range(N + 1):
            x, y = -0.5 + i / N, -0.5 + j / N
            prof, _w = root_field(x, y)
            vein, _vw = vein_field(x, y)
            # wear path: polished band down the middle (door side
            # -Y to +Y) + worn centre; flattens relief, drops rough
            band = math.exp(-(x / (0.10 + 0.16 * p.floor_wear)) ** 2)
            centre = math.exp(-((x / 0.30) ** 2 + (y / 0.30) ** 2))
            wear = clamp(p.floor_wear * max(band * 0.85, centre), 0, 1)
            z = 0.0015 + relief * prof * (1 - 0.75 * wear) \
                + 0.0012 * soil_n(x, y)
            top.verts.append(Vector((x, y, z)))
            soil = _lerp3((0.055, 0.04, 0.028), (0.13, 0.09, 0.055),
                          soil_n(x, y))
            col = _lerp3(soil, (0.16, 0.10, 0.07), soil_amt * 0.5)
            if memb_amt > 0:  # membrane showing through gaps
                m = clamp((soil_n(-x, y) - 0.55) * 2.2, 0, 1) \
                    * memb_amt * (1 - prof)
                col = _lerp3(col, (0.30, 0.13, 0.15), m * 0.8)
            if moss_amt > 0:  # noise patches, feathered, no discs
                m = clamp((moss_n(x, y) * 0.72 + moss_fine(x, y) * 0.45
                           - 0.50) * 3.2, 0, 1) * clamp(moss_amt, 0, 1) \
                    * (1 - prof * 0.85) * (1 - wear * 0.9)
                moss_col = _lerp3((0.05, 0.16, 0.05), (0.16, 0.38, 0.12),
                                  moss_fine(y, x))
                col = _lerp3(col, moss_col, m)
            # root body: dark rim at the profile shoulder, pale core
            rim = clamp(prof * 2.2, 0, 1) * (1 - clamp(prof * 1.6, 0, 1))
            col = _lerp3(col, (0.07, 0.045, 0.03), rim * 0.85)
            root_col = _lerp3((0.20, 0.125, 0.07), (0.34, 0.22, 0.13),
                              soil_n(y, x))
            col = _lerp3(col, root_col, clamp(prof * 1.5, 0, 1))
            col = _lerp3(col, (0.36, 0.27, 0.17), wear * 0.5)
            cols.append((*bf_normalize_col(
                [c ** 1.8 for c in col], BF_RECIPES["bark"]["color"]),
                1.0))
            glow = clamp(vein * 1.4, 0, 1) * p.floor_vein_glow * 0.5
            glows.append((0.10 * glow, 0.85 * glow, 0.22 * glow, 1.0))
            masks.append(clamp(vein * 1.4, 0, 1))
            phases.append(clamp(math.hypot(x - hub.x, y - hub.y) * 1.4,
                                0.0, 1.0))
            roughs.append(clamp(0.92 - 0.55 * wear - 0.18 * prof,
                                0.18, 1.0))
    for j in range(N):
        for i in range(N):
            a = j * (N + 1) + i
            top.faces.append((a, a + 1, a + N + 2, a + N + 1))
            top.smooth.append(True)
    top.attrs = {"Col": cols, "vein_glow": glows, "vein_mask": masks,
                 "pulse_phase": phases, "floor_rough": roughs}
    geos[("floor_top", "bark")] = top
    # --- membrane ceiling underside --------------------------------
    M = 44
    ceil = Geo()
    c_cols, c_glows, c_masks, c_phases, c_roughs = [], [], [], [], []
    ceil_paths = []
    for ax, ay in anchors:
        ceil_paths.append((path(Vector((ax, ay, 0)),
                                Vector((-ax * 0.4, -ay * 0.4, 0)), 6),
                           0.014, 1.0))
    ceil_field = _seg_field(ceil_paths)
    for j in range(M + 1):
        for i in range(M + 1):
            x, y = -0.5 + i / M, -0.5 + j / M
            prof, _w = ceil_field(x, y)
            sag = 0.006 * max(0.0, 1 - (x * x + y * y) * 2.2)
            ceil.verts.append(Vector((x, y, -t + 0.0012 + sag
                                      + 0.002 * prof)))
            base = _lerp3((0.30, 0.16, 0.20), (0.44, 0.24, 0.30),
                          soil_n(x, -y))
            col = _lerp3(base, (0.55, 0.32, 0.36), clamp(prof * 1.4, 0, 1))
            c_cols.append((*bf_normalize_col(
                [c ** 1.8 for c in col],
                BF_RECIPES["membrane"]["color"]), 1.0))
            glow = clamp(prof * 1.3, 0, 1) * p.floor_ceiling_glow
            c_glows.append((0.30 * glow, 0.75 * glow, 0.45 * glow, 1.0))
            c_masks.append(clamp(prof * 1.3, 0, 1))
            c_phases.append(clamp(math.hypot(x, y) * 1.4, 0.0, 1.0))
            c_roughs.append(0.42)
    for j in range(M):
        for i in range(M):
            a = j * (M + 1) + i
            ceil.faces.append((a, a + M + 1, a + M + 2, a + 1))  # down
            ceil.smooth.append(True)
    ceil.attrs = {"Col": c_cols, "vein_glow": c_glows,
                  "vein_mask": c_masks, "pulse_phase": c_phases,
                  "floor_rough": c_roughs}
    geos[("ceiling_membrane", "membrane")] = ceil
    # --- caulk vine trim + corner knots ----------------------------
    if p.trim_amount >= 0.05:
        tr = 0.010 * p.trim_size * min(p.trim_amount, 1.5)
        inset = 0.5 - tr - 0.003
        for a, b in [((-inset, -inset), (inset, -inset)),
                     ((inset, -inset), (inset, inset)),
                     ((inset, inset), (-inset, inset)),
                     ((-inset, inset), (-inset, -inset))]:
            pts = wander_path(rng, Vector((*a, 0.010)),
                              Vector((*b, 0.010)), 11,
                              0.010 * p.variation + 0.003,
                              z_fn=lambda tt: 0.010
                              + 0.005 * math.sin(math.pi * tt * 4))
            for pt in pts:
                pt.x = clamp(pt.x, -0.5 + tr * 0.6, 0.5 - tr * 0.6)
                pt.y = clamp(pt.y, -0.5 + tr * 0.6, 0.5 - tr * 0.6)
            geos["vine"].tube(pts, [tr] * len(pts), sides=6)
        for sx in (-1, 1):
            for sy in (-1, 1):
                geos["vine"].blob((sx * inset, sy * inset, 0.010),
                                  (tr * 1.7, tr * 1.7, tr * 1.1),
                                  seg=8, rings=6)
    # Scale canvas to slab plan; relief/ceiling z stay as authored
    # (datum + thickness are slider truth, never scaled).
    for geo in geos.values():
        geo.verts = [Vector((v.x * k, v.y * k, v.z)) for v in geo.verts]
    return geos


def _caulk_trim(geos, rng, p, half_w, h, depth, bottom_gap=0.0):
    """Grown vine/border caulk (Adam, 2026-12-17): wandering vine
    trim along panel edges, both faces, hiding wall/floor and
    panel/panel seams and corners. Trim lives inside the panel
    footprint in plan (clamped) and protrudes only in depth --
    that protrusion is the explicit dims-table allowance.
    bottom_gap: half-width to leave clear at the bottom (socket
    doorway, sill stays flush)."""
    if p.trim_amount < 0.05:
        return
    r = 0.020 * p.trim_size * min(p.trim_amount, 1.5)
    def run(a, b, steps=13):
        pts = wander_path(rng, a, b, steps, 0.02 * p.variation + 0.004)
        for pt in pts:
            pt.x = clamp(pt.x, -half_w + r * 0.6, half_w - r * 0.6)
            pt.z = clamp(pt.z, r * 0.6, h - r * 0.6)
        geos["vine"].tube(pts, [r * (0.8 + 0.4 * math.sin(math.pi * i / steps))
                                for i in range(steps + 1)], sides=6)
        for pt in pts[2:-2:3]:
            if rng.random() < 0.5 * p.leaf_amount:
                ang = rng.uniform(0, 2 * math.pi)
                geos["leaf"].leaf(pt + Vector((0, 0, 0.01)),
                                  Vector((math.cos(ang), math.sin(ang), 0.5)),
                                  rng.uniform(0.035, 0.055) * p.leaf_size)
    for face in (-1, 1):
        y = face * (depth / 2 + r * 0.35)
        # vertical corner trim (panel/panel seam + corner hide)
        for sx in (-1, 1):
            run(Vector((sx * (half_w - r), y, 0.02)),
                Vector((sx * (half_w - r), y, h - 0.02)))
        # top border
        run(Vector((-half_w + 0.02, y, h - r)),
            Vector((half_w - 0.02, y, h - r)))
        # bottom border (wall/floor junction), gap at doorway
        if bottom_gap > 0:
            for sx in (-1, 1):
                run(Vector((sx * bottom_gap, y, r)),
                    Vector((sx * (half_w - 0.02), y, r)), steps=5)
        else:
            run(Vector((-half_w + 0.02, y, r)),
                Vector((half_w - 0.02, y, r)))


def build_chitin_glass(p, rng):
    """Concept v1 + v1.3 sliders: glossy carapace frame, membrane
    pane (clear slider + tint), branching glow veins on BOTH faces,
    moss, climbing vines, optional bark corner posts. Exactly
    2.5 m wide; height slider defaults 2.5 m (square panel)."""
    geos = {r: Geo() for r in RECIPES_USED}
    h, depth = p.wall_height, p.wall_thickness
    w = 0.11 * p.wall_frame_width        # frame member width
    rail = 0.10 * p.wall_frame_width
    # Carapace frame: posts + rails span exactly 2.5 m wide, 0..h.
    for sx in (-1, 1):
        geos["carapace"].box((sx * (WALL_W / 2 - w / 2), 0, h / 2),
                             (w, depth, h))
    geos["carapace"].box((0, 0, rail / 2), (WALL_W, depth, rail))
    geos["carapace"].box((0, 0, h - rail / 2), (WALL_W, depth, rail))
    if p.mid_rail:
        geos["carapace"].box((0, 0, h / 2), (WALL_W - 2 * w, depth * 0.8,
                                             rail * 0.7))
    # Segment ridges on the posts (insect-plate feel).
    n_seg = max(2, round(h / 0.22))
    for sx in (-1, 1):
        for i in range(1, n_seg):
            z = h * i / n_seg
            geos["carapace"].box((sx * (WALL_W / 2 - w / 2), 0, z),
                                 (w * 1.12, depth * 1.06, 0.018))
    # Bark corner posts at both tile edges (wall ends / corners):
    # column + root flare + cap, clamped inside the 1 m width so a
    # neighbouring tile butts flush against it.
    if p.wall_corner_post:
        r = 0.045 * p.wall_corner_size
        for sx in (-1, 1):
            x = sx * (WALL_W / 2 - r * 0.72)
            geos["bark"].tube([(x, 0, 0.0), (x, 0, h * 0.5), (x, 0, h)],
                              [r * 1.25, r, r * 0.85], sides=8)
            geos["bark"].blob((x, 0, 0.03), (r * 1.7, r * 1.7, 0.05),
                              seg=9, rings=6)          # root flare
            geos["bark"].blob((x, 0, h - 0.01), (r * 1.25, r * 1.25, r),
                              seg=9, rings=6)          # cap knob
    # Translucent membrane pane, tucked under the frame. Clear/tint
    # live in the material (build_piece); bulge is geometry.
    pane_w, pane_h = WALL_W - 2 * w + 0.03, h - 2 * rail + 0.03
    geos["membrane"].pane(pane_w, pane_h, rail - 0.015, p.pane_thickness,
                          bulge=-0.03 * p.pane_bulge)
    # Vein branching across the pane, seeded recursive, BOTH faces
    # (a wall is seen from inside the house too). Density slider
    # drives tree count + recursion depth; glow is material-side.
    def vein(start, direction, length, radius, depth_left, face):
        end = start + direction * length
        end.x = clamp(end.x, -pane_w / 2 + 0.02, pane_w / 2 - 0.02)
        end.z = clamp(end.z, rail + 0.02, h - rail - 0.02)
        end.y = face * (0.012 + 0.03 * p.pane_bulge *
                        math.sin(math.pi * (end.x / pane_w + 0.5)) *
                        math.sin(math.pi * clamp(
                            (end.z - rail) / max(pane_h, 1e-6), 0, 1)))
        pts = wander_path(rng, start, end, 4, 0.03 * p.variation + 0.005)
        geos["vein"].tube(pts, [radius * (1 - 0.45 * i / 4) for i in range(5)],
                          sides=5)
        if depth_left <= 0 or radius < 0.0022:
            geos["resin"].blob(end, (0.011, 0.011, 0.011), seg=7, rings=5)
            return
        for sgn in (-1, 1):
            ang = sgn * rng.uniform(0.35, 0.8) * (0.5 + p.variation)
            d = Vector((direction.x * math.cos(ang) - direction.z * math.sin(ang),
                        0,
                        direction.x * math.sin(ang) + direction.z * math.cos(ang)))
            vein(end, d.normalized(), length * rng.uniform(0.55, 0.75),
                 radius * 0.68, depth_left - 1, face)
    dens = p.wall_vein_density
    trees = max(0, round(dens * 3))
    depth_left = 2 + round(dens * 1.5)
    for face in (-1, 1):
        for t in range(trees):
            up = (t % 2 == 0)
            z0 = rail + 0.01 if up else h - rail - 0.01
            vein(Vector((rng.uniform(-0.95, 0.95), face * 0.014, z0)),
                 Vector((rng.uniform(-0.25, 0.25), 0,
                         1 if up else -1)).normalized(),
                 h * rng.uniform(0.26, 0.38),
                 0.009 * p.wall_vein_thickness, depth_left, face)
    # Bone rivets along the rails, both faces.
    for i in range(9):
        x = -1.1 + 0.275 * i
        for z in (rail / 2, h - rail / 2):
            for face in (-1, 1):
                geos["bone"].cone((x, face * depth / 2, z),
                                  (x, face * (depth / 2 + 0.03), z),
                                  0.013 * p.member_size, sides=6)
    # Moss along both rails, both faces.
    def moss_place(r):
        return (r.uniform(-1.15, 1.15), r.choice((-1, 1)) * depth * 0.32,
                r.choice((rail + 0.01, h - rail - 0.01))), 0.06
    _moss_scatter(geos["moss"], rng, p,
                  round(20 * p.wall_moss_amount), moss_place)
    # Climbing vines: count from the vine slider, alternating
    # post/face so front and back both grow.
    for vi in range(round(p.wall_vine_amount * 3)):
        sx = -1 if vi % 2 == 0 else 1
        face = -1 if vi % 3 else 1
        _vine_run(geos, rng, p,
                  Vector((sx * (WALL_W / 2 - w / 2),
                          face * (depth / 2 + 0.01), 0.02)),
                  Vector((sx * rng.uniform(0.75, 1.12),
                          face * (depth / 2 + 0.01), h - rail - 0.02)),
                  steps=11, wander=0.16)
    _caulk_trim(geos, rng, p, WALL_W / 2, h, depth)
    return geos



def build_briar_wall(p, rng):
    """Concept v1: gnarled thorn posts, woven withies, hooked bone
    thorns, alien leaves, dark berry clusters, green vein threads."""
    geos = {r: Geo() for r in RECIPES_USED}
    h, depth = p.wall_height, p.wall_thickness
    post_r = 0.042 * p.member_size * p.fence_post_thickness
    gate = p.fence_gate_gap
    gap_half = 0.17 if gate else 0.0
    def sag_z(x, z):
        return z - p.fence_sag * 0.12 * math.sin(math.pi*(x+0.5)) * (z/max(h,1e-6))
    def in_gap(x):
        return gate and abs(x) < gap_half
    post_x = [-0.5+post_r, 0.5-post_r]
    if gate:
        post_x += [-gap_half, gap_half]
    else:
        post_x.append(0.0)
    for x in post_x:
        pts=wander_path(rng,Vector((x,0,0)),Vector((x,0,h)),7,0.035*p.variation+0.004)
        for pt in pts[1:-1]:
            pt.x=clamp(pt.x,-0.5+post_r,0.5-post_r); pt.y=clamp(pt.y,-depth/2,depth/2)
        geos["bark"].tube(pts,[post_r*(1.25-0.45*i/7) for i in range(8)],sides=8)
        # root flare feet + lashing rings
        for k in range(4):
            ang=k*math.pi/2+rng.uniform(-0.3,0.3)
            end=Vector((clamp(x+math.cos(ang)*0.09,-0.49,0.49),
                        math.sin(ang)*depth*0.7,0.012))
            geos["bark"].tube([Vector((x,0,0.07)),end],[post_r*0.55,post_r*0.18],sides=6)
        for z in (0.16*h,0.82*h):
            ring=[Vector((x+math.cos(a)*(post_r+0.006),math.sin(a)*(post_r+0.006),z+0.008*math.sin(a*3)))
                  for a in [2*math.pi*i/10 for i in range(11)]]
            geos["vine"].tube(ring,[0.007*p.vine_thickness]*11,sides=5)
        # hooked thorns on posts
        for _ in range(round(14*p.fence_thorn_density)):
            z=rng.uniform(0.06,h-0.04); sgn=(1 if x>0 else -1) if gate and abs(abs(x)-gap_half)<1e-6 else rng.choice((-1,1))  # gate thorns point out, not into opening
            base=Vector((x+sgn*post_r*0.7,rng.uniform(-depth*0.3,depth*0.3),z))
            hook=p.fence_thorn_hook
            mid=base+Vector((sgn*0.045*p.thorn_size,0,0.018*p.thorn_size))
            tip=mid+Vector((sgn*0.035*p.thorn_size,0,(0.05-0.09*hook)*p.thorn_size))
            tip.x=clamp(tip.x,-0.49,0.49); tip.z=clamp(tip.z,0.02,h-0.005)
            geos["bone"].tube([base,mid,tip],[0.011*p.thorn_size,0.008*p.thorn_size,0.0015],sides=6)
    # Rails (split at gate)
    spans=[(-0.5,-gap_half),(gap_half,0.5)] if gate else [(-0.5,0.5)]
    for z0 in (0.055,h-0.055):
        for xa,xb in spans:
            pts=[]
            for i in range(9):
                x=xa+(xb-xa)*i/8
                pts.append(Vector((x,rng.uniform(-0.008,0.008)*p.variation,sag_z(x,z0))))
            geos["bark"].tube(pts,[post_r*0.78]*9,sides=7)
    # Withies
    n_withy=max(2,p.fence_withy_count)
    withy_x=[-0.44+0.88*i/max(n_withy-1,1) for i in range(n_withy)]
    withy_x=[x for x in withy_x if not in_gap(x)]
    for x in withy_x:
        pts=[]
        for i in range(7):
            z=0.04+(h-0.08)*i/6
            pts.append(Vector((x+rng.uniform(-0.01,0.01)*p.variation,0,sag_z(x,z))))
        geos["vine"].tube(pts,[0.014*p.vine_thickness]*7,sides=6)
    # Woven strands; tightness pulls weave toward centre plane + fattens.
    rows=max(2,round(p.weave_rows*h))
    strand_r=0.016*p.vine_thickness*(0.75+0.55*p.fence_weave_tightness)
    y_amp=(depth/2)*(1.05-0.65*p.fence_weave_tightness)
    leaf_budget=p.fence_leaf_count
    for row in range(rows):
        z_base=0.10+(h-0.20)*(row/max(rows-1,1)) if rows>1 else h/2
        for xa,xb in spans:
            xs=[xa]+[x for x in withy_x if xa<x<xb]+[xb]
            pts=[]
            for i,x in enumerate(xs):
                y=y_amp*(1 if (i+row)%2==0 else -1)
                if i in (0,len(xs)-1): y=0.0
                pts.append(Vector((x,y,sag_z(x,z_base+rng.uniform(-0.012,0.012)*p.variation))))
            geos["vine" if row%2 else "bark"].tube(pts,[strand_r]*len(pts),sides=6)
            # green vein thread along some strands
            if row%2==0:
                vpts=[pt+Vector((0,(0.018 if pt.y>=0 else -0.018),0.012)) for pt in pts]
                geos["vein"].tube(vpts,[0.0035]*len(vpts),sides=5)
            for pt in pts[1:-1]:
                if not in_gap(pt.x) and rng.random()<0.85*p.fence_thorn_density:
                    sgn=1 if pt.y>=0 else -1
                    mid=pt+Vector((rng.uniform(-0.015,0.015),sgn*0.04*p.thorn_size,0.015*p.thorn_size))
                    tip=mid+Vector((0,sgn*0.035*p.thorn_size,(0.045-0.085*p.fence_thorn_hook)*p.thorn_size))
                    tip.x=clamp(tip.x,-0.49,0.49); tip.z=clamp(tip.z,0.02,h-0.005)
                    geos["bone"].tube([pt,mid,tip],[0.010*p.thorn_size,0.007*p.thorn_size,0.0015],sides=6)
                if leaf_budget>0 and not in_gap(pt.x) and rng.random()<0.65*p.leaf_amount:
                    leaf_budget-=1
                    ang=rng.uniform(0,2*math.pi)
                    geos["leaf"].leaf(pt+Vector((0,0.025,0.015)),
                        Vector((math.cos(ang),0.65,0.55)),
                        rng.uniform(0.045,0.075)*p.leaf_size,
                        shape=p.fence_leaf_shape)
    # Diagonal woven strands (concept: big sweeping diagonals over grid)
    for xa,xb in spans:
        for k in range(3):
            z0=0.14+k*(h-0.28)/2
            pts=[]
            for i in range(9):
                x=xa+(xb-xa)*i/8
                z=z0+(0.16 if k%2==0 else -0.16)*(i/8-0.5)*2
                pts.append(Vector((x,depth*0.42*(1 if k%2==0 else -1)+rng.uniform(-0.012,0.012),sag_z(x,clamp(z+rng.uniform(-0.02,0.02)*p.variation,0.06,h-0.06)))))
            geos["bark"].tube(pts,[strand_r*1.25]*9,sides=6)
    # Remaining leaves clustered top/posts (concept: leaves crown the fence)
    while leaf_budget>0:
        leaf_budget-=1
        x=rng.uniform(-0.46,0.46)
        if in_gap(x): continue
        z=rng.uniform(h*0.55,h-0.03)
        ang=rng.uniform(0,2*math.pi)
        geos["leaf"].leaf(Vector((x,rng.choice((-1,1))*depth*0.4,z)),
            Vector((math.cos(ang),0.6,0.7)),rng.uniform(0.05,0.085)*p.leaf_size,
            shape=p.fence_leaf_shape)
    # Berry clusters hanging in weave
    for _ in range(p.fence_berry_count):
        x=rng.uniform(-0.42,0.42)
        if in_gap(x): continue
        y=rng.choice((-1,1))*depth*0.48; z=rng.uniform(0.22,max(h-0.18,0.24))
        geos["vine"].tube([Vector((x,y,z+0.07)),Vector((x,y,z))],[0.004,0.003],sides=5)
        for k in range(rng.randint(5,9)):
            geos["resin"].blob((x+rng.uniform(-0.025,0.025),y+rng.uniform(-0.015,0.015),
                                z-k*0.018+rng.uniform(-0.008,0.008)),
                               (0.015,0.015,0.015),seg=8,rings=6)
    def moss_place(r):
        x=r.choice(post_x)+r.uniform(-0.05,0.05)
        if in_gap(x):
            return None
        return (clamp(x,-0.45,0.45),r.uniform(-depth/2,depth/2),r.uniform(0.02,0.30*h)),0.065
    _moss_scatter(geos["moss"],rng,p,round(22*p.moss_amount*p.fence_post_moss),moss_place)
    return geos


def _square_boundary(angle, half_w, height):
    """Point where the ray from the iris centre at `angle` exits the
    socket rectangle [-half_w, half_w] x [0, height] (XZ plane)."""
    dx, dz = math.cos(angle), math.sin(angle)
    t = 1e9
    if abs(dx) > 1e-9:
        t = min(t, half_w / abs(dx))
    if dz > 1e-9:
        t = min(t, (height - IRIS_CENTRE_Z) / dz)
    elif dz < -1e-9:
        t = min(t, IRIS_CENTRE_Z / -dz)
    return Vector((dx * t, 0, IRIS_CENTRE_Z + dz * t))


# Hole actually cut by the most recent socket build:
# (hole_rx_m, hole_rz_m, overlap_m). For tests / inspection; the
# panel object also carries these as custom properties.
LAST_SOCKET_HOLE = None


def _box_geo(center, size):
    """Manifold axis box with shared corners and outward winding --
    the CSG panel blank. (Geo.box duplicates corners per face for
    crisp shading; a boolean wants one watertight solid instead.)"""
    c, s = Vector(center), Vector(size)
    corners = [c + Vector((x * s.x / 2, y * s.y / 2, z * s.z / 2))
               for x, y, z in ((-1, -1, -1), (1, -1, -1), (1, 1, -1),
                               (-1, 1, -1), (-1, -1, 1), (1, -1, 1),
                               (1, 1, 1), (-1, 1, 1))]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7),      # bottom, top
             (0, 1, 5, 4), (2, 3, 7, 6),      # front (-Y), back (+Y)
             (0, 4, 7, 3), (1, 2, 6, 5)]      # left, right
    geo = Geo()
    geo._add(corners, faces, smooth=False)
    return geo


def _ellipse_prism_geo(rx, rz, y_half, seg=96):
    """Solid elliptical prism along Y, centred on the iris centre:
    the CSG cutter. Manifold, outward winding, capped both ends,
    long enough to pass clean through the panel."""
    verts, faces = [], []
    for y in (-y_half, y_half):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append(Vector((rx * math.cos(a), y,
                                 IRIS_CENTRE_Z + rz * math.sin(a))))
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((i, seg + i, seg + j, j))        # side wall
    c0, c1 = len(verts), len(verts) + 1
    verts += [Vector((0, -y_half, IRIS_CENTRE_Z)),
              Vector((0, y_half, IRIS_CENTRE_Z))]
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((c0, i, j))                      # -Y cap
        faces.append((c1, seg + j, seg + i))          # +Y cap
    geo = Geo()
    geo._add(verts, faces, smooth=False)
    return geo


def _csg_cut_panel(panel_geo, hole_rx, hole_rz, panel_depth):
    """Cut the iris hole out of the solid panel blank with a real
    Blender boolean (DIFFERENCE, exact solver), applied via the
    evaluated depsgraph; cutter and temp objects are removed, so
    what ships is one finished mesh -- no live modifier, no seam
    geometry (Adam's CSG ruling, 2026-12-17). Returns a Geo in
    panel-local coordinates. Raises if the cut did not happen, so
    a solid wall can never silently ship as a doorway."""
    def temp_object(name, geo):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in geo.verts], [], geo.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    panel = temp_object("IrisSocket_CSGPanelTemp", panel_geo)
    cutter = temp_object(
        "IrisSocket_CSGCutterTemp",
        _ellipse_prism_geo(hole_rx, hole_rz, panel_depth))
    try:
        mod = panel.modifiers.new("IrisHoleCSG", 'BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.solver = 'EXACT'
        mod.object = cutter
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        evaluated = panel.evaluated_get(dg)
        cut_mesh = evaluated.to_mesh()
        try:
            verts = [v.co.copy() for v in cut_mesh.vertices]
            faces = [tuple(poly.vertices) for poly in cut_mesh.polygons]
            # Smooth only the cut rim (faces facing sideways, normal
            # mostly in the XZ plane); panel faces stay flat.
            smooth = [abs(poly.normal.y) < 0.5
                      for poly in cut_mesh.polygons]
        finally:
            evaluated.to_mesh_clear()
    finally:
        for obj in (panel, cutter):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)
    # Proof the hole exists: no panel vertex inside the cut ellipse,
    # and rim vertices sitting on it. A failed boolean leaves the
    # blank's corners only, nowhere near the ellipse.
    rim = [v for v in verts
           if abs(math.hypot(v.x / hole_rx,
                             (v.z - IRIS_CENTRE_Z) / hole_rz) - 1.0) < 0.02]
    inside = [v for v in verts
              if math.hypot(v.x / hole_rx,
                            (v.z - IRIS_CENTRE_Z) / hole_rz) < 0.98]
    if len(rim) < 24 or inside:
        raise RuntimeError(
            f"Iris socket CSG cut failed: {len(rim)} rim verts, "
            f"{len(inside)} verts inside the hole ellipse")
    geo = Geo()
    geo.verts, geo.faces, geo.smooth = verts, faces, smooth
    return geo


def build_iris_socket(p, rng):
    """Wall panel around the house iris (Adam, 2026-12-17; CSG
    rework same day): ONE solid panel (default one 2.5x2.5 m wall
    panel) with the iris ellipse CSG-cut out of it, hole smaller
    than the iris tube's outer ellipse by the overlap slider, so
    the iris pops into the wall and overlaps the cut edge all
    round -- no filler wedges, no collar, no caulk at the join.
    Carapace frame + corner posts, grown ribs on BOTH panel faces
    running hole -> frame, glow veins riding the ribs, moss/vine
    shared with the chitin-glass wall sliders, caulk trim on the
    outer junctions only. The passage stays open and the sill is
    flush with the floor datum (z=0): the sill plate sits below
    datum, no raised threshold to step over."""
    global LAST_SOCKET_HOLE
    geos = {r: Geo() for r in RECIPES_USED}
    W, H, depth = p.socket_width, p.socket_height, p.wall_thickness
    half_w = W / 2
    frame = 0.085 * p.wall_frame_width
    # Square outer frame (carapace); sill plate below datum, flush.
    for sx in (-1, 1):
        geos["carapace"].box((sx * (half_w - frame / 2), 0, H / 2),
                             (frame, depth, H))
    geos["carapace"].box((0, 0, H - frame / 2), (W, depth, frame))
    geos["carapace"].box((0, 0, -0.025), (W, depth * 1.15, 0.05))
    # Solid wall panel, CSG-cut. Panel is a touch thinner than the
    # frame (recessed both faces, no coplanar z-fighting) and its
    # edges embed into the frame/sill, so the only visible join is
    # the clean cut rim around the iris hole.
    overlap = p.socket_overlap_cm / 100.0
    hole_rx = IRIS_OUTER_RX - overlap
    hole_rz = IRIS_OUTER_RZ - overlap
    panel_depth = depth * 0.92
    panel_top, panel_bottom = H - frame / 2, -0.02
    panel_geo = _box_geo(
        (0, 0, (panel_top + panel_bottom) / 2),
        (W - frame, panel_depth, panel_top - panel_bottom))
    # Wall fill style chooses the one panel material: membrane
    # (matches the flanking chitin-glass panes, pane-clear dial
    # applies) or bark (solid grown wall). Stored under a tuple
    # key so build_piece makes it its own socket_wall object
    # instead of merging it into the corner posts / pane recipe.
    panel_recipe = "bark" if p.socket_filler == 'BARK' else "membrane"
    geos[("panel", panel_recipe)] = _csg_cut_panel(
        panel_geo, hole_rx, hole_rz, panel_depth)
    LAST_SOCKET_HOLE = (hole_rx, hole_rz, overlap)
    # Grown ribs on both panel faces, hole rim -> frame (tips embed
    # in the frame), with a glow vein riding each rib's outer
    # surface where the density gate lets it. Ribs sit ON the solid
    # panel -- decoration, not seams between filler pieces.
    segs = max(8, round(p.socket_segments))
    rib_r = 0.026 * p.socket_rib_size
    for i in range(segs):
        a = 2 * math.pi * i / segs
        inner = Vector((hole_rx * math.cos(a), 0,
                        IRIS_CENTRE_Z + hole_rz * math.sin(a)))
        outer = _square_boundary(a, half_w - frame / 2, H - frame / 2)
        mid = inner.lerp(outer, 0.5)
        vein = rng.random() < p.wall_vein_density
        for face in (-1, 1):
            y = face * (panel_depth / 2 - rib_r * 0.3)
            geos["carapace"].tube(
                [(inner.x, y, inner.z), (mid.x, y, mid.z),
                 (outer.x, y, outer.z)],
                [rib_r * 1.3, rib_r, rib_r * 0.75], sides=7)
            if vein:
                # Vein on the rib's outer skin, stopping short of
                # the frame so it reads grown-in, not nailed on.
                start = inner.lerp(outer, 0.06)
                tip = inner.lerp(outer, 0.82)
                vy = face * (panel_depth / 2 + rib_r * 0.55)
                geos["vein"].tube(
                    [(start.x, vy, start.z), (mid.x, vy, mid.z),
                     (tip.x, vy, tip.z)],
                    [0.005 * p.wall_vein_thickness] * 3, sides=5)
                if face < 0:
                    geos["resin"].blob(
                        (tip.x, vy, tip.z), (0.011, 0.011, 0.011),
                        seg=7, rings=5)
    # Corner posts at the square corners + root flares.
    if p.wall_corner_post:
        r = 0.055 * p.wall_corner_size
        for sx in (-1, 1):
            x = sx * (half_w - r * 0.72)
            geos["bark"].tube([(x, 0, 0.0), (x, 0, H * 0.5), (x, 0, H)],
                              [r * 1.25, r, r * 0.85], sides=8)
            geos["bark"].blob((x, 0, 0.04), (r * 1.8, r * 1.8, 0.06),
                              seg=9, rings=6)
            geos["bark"].blob((x, 0, H - 0.01), (r * 1.3, r * 1.3, r),
                              seg=9, rings=6)
    # Bone pegs along the top frame, both faces.
    for i in range(7):
        x = -half_w + 0.25 + i * (W - 0.5) / 6
        for face in (-1, 1):
            geos["bone"].cone((x, face * depth / 2, H - frame / 2),
                              (x, face * (depth / 2 + 0.03), H - frame / 2),
                              0.014 * p.member_size, sides=6)
    # Moss in the bottom corners + along the threshold.
    def moss_place(r):
        # Corners + threshold only -- never in the doorway opening.
        if r.random() < 0.6:
            x = r.choice((-1, 1)) * r.uniform(half_w - 0.45, half_w - 0.08)
            z = r.uniform(0.05, 0.55)
        else:
            x, z = r.uniform(-0.8, 0.8), r.uniform(0.02, 0.07)
        return (x, r.choice((-1, 1)) * depth * 0.35, z), 0.07
    _moss_scatter(geos["moss"], rng, p,
                  round(24 * p.wall_moss_amount), moss_place)
    # Vines climbing the side frames.
    for vi in range(round(p.wall_vine_amount * 3)):
        sx = -1 if vi % 2 == 0 else 1
        face = -1 if vi % 3 else 1
        _vine_run(geos, rng, p,
                  Vector((sx * (half_w - frame / 2),
                          face * (depth / 2 + 0.01), 0.02)),
                  Vector((sx * rng.uniform(1.05, 1.35),
                          face * (depth / 2 + 0.01), H - frame - 0.02)),
                  steps=11)
    # Caulk trim on the OUTER junctions only (corners / top /
    # bottom outside the doorway). The iris join needs none: the
    # tube overlaps the CSG-cut edge (Adam, 2026-12-17).
    _caulk_trim(geos, rng, p, half_w, H, depth, bottom_gap=0.98)
    return geos

BUILDERS = {"ROOT_FLOOR": build_root_floor,
            "CHITIN_GLASS": build_chitin_glass,
            "BRIAR_WALL": build_briar_wall,
            "IRIS_SOCKET": build_iris_socket}


# --------------------------------------------------------------------------
# Scene assembly
# --------------------------------------------------------------------------
def _clamp_geos(geos, piece, p):
    """Hard guarantee of the tiling contract, whatever the sliders do:
    floor verts stay in the slab square, wall verts in panel width
    and 0..height. Cut faces sit flush on the seam, so a neighbour
    tile continues the root/strand instead of overlapping it."""
    for geo in geos.values():
        out = []
        for v in geo.verts:
            if piece == "IRIS_SOCKET":
                out.append(Vector((clamp(v.x, -p.socket_width / 2,
                                         p.socket_width / 2), v.y,
                                   clamp(v.z, -0.05, p.socket_height))))
                continue
            half = (WALL_W / 2 if piece == "CHITIN_GLASS"
                    else p.floor_size / 2 if piece == "ROOT_FLOOR"
                    else TILE / 2)
            x = clamp(v.x, -half, half)
            if piece == "ROOT_FLOOR":
                out.append(Vector((x, clamp(v.y, -p.floor_size / 2,
                                            p.floor_size / 2), v.z)))
            else:
                out.append(Vector((x, v.y, clamp(v.z, 0.0, p.wall_height))))
        geo.verts = out


def _plain_material(name, color, alpha=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes
                 if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.85
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
    mat.diffuse_color = (*color, alpha)
    return mat


def _homestead_collection():
    """Collection holding every generated object (also linked into the
    scene collection), so bf_tag_collection can run as a safety net
    over exactly our objects -- never the user's camera/lights/etc."""
    coll = bpy.data.collections.get("WeirdHomestead")
    if coll is None:
        coll = bpy.data.collections.new("WeirdHomestead")
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    return coll


def _link_generated(obj):
    bpy.context.scene.collection.objects.link(obj)
    coll = _homestead_collection()
    if obj.name not in coll.objects:
        coll.objects.link(obj)


def _mesh_object(name, geo, mat, parent, piece, recipe=None,
                 component=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in geo.verts], [], geo.faces)
    mesh.update()
    # Vertex material channels (floor skin): Col/vein_glow colour
    # attributes + float vein_mask/pulse_phase/floor_rough, the same
    # contract Genre Reroll + pulse shader already read on the iris.
    for attr_name, values in getattr(geo, "attrs", {}).items():
        if values and isinstance(values[0], tuple):
            attr = mesh.color_attributes.new(
                name=attr_name, type='FLOAT_COLOR', domain='POINT')
            flat = [c for rgba in values for c in rgba]
        else:
            attr = mesh.attributes.new(
                name=attr_name, type='FLOAT', domain='POINT')
            flat = list(values)
        attr.data.foreach_set(
            "color" if isinstance(values[0], tuple) else "value", flat)
    if "Col" in mesh.color_attributes:
        mesh.color_attributes.active_color = \
            mesh.color_attributes["Col"]
    for poly, smooth in zip(mesh.polygons, geo.smooth):
        poly.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    _link_generated(obj)
    if mat is not None:
        mesh.materials.append(mat)
    obj.parent = parent
    obj[TAG] = piece
    # Every generated mesh is tagged, no exceptions: piece geometry
    # with its meaningful component, scale references as reference.
    bf_tag_object(obj, recipe or "reference", owner=BF_OWNER,
                  component=component or recipe or "reference")
    return obj


def _empty(name, location, piece, parent=None, component="root_empty"):
    obj = bpy.data.objects.new(name, None)
    _link_generated(obj)
    obj.location = location
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = 0.18
    obj[TAG] = piece
    obj["tile_size_m"] = TILE
    bf_tag_object(obj, "reference", owner=BF_OWNER, component=component)
    if parent is not None:
        obj.parent = parent
    return obj


def _apply_concept_materials(p, piece, recipes):
    """Concept sliders that live in the material (vein/berry glow,
    leaf palette), applied AFTER every material exists: creating a
    later material can trigger a folder-recipe scan/refresh that
    would otherwise stomp an earlier override back to recipe
    values (found by the v1.3 wall-glow test)."""
    for recipe in recipes:
        mat = bpy.data.materials.get(f"Homestead_{recipe} [{recipe}]")
        if mat is None:
            continue
        bsdf = next((n for n in mat.node_tree.nodes
                     if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            palettes = {'VERDANT': (0.16, 0.42, 0.14),
                        'ABYSSAL': (0.05, 0.28, 0.34),
                        'EMBER': (0.55, 0.20, 0.06),
                        'ULTRAVIOLET': (0.32, 0.12, 0.48),
                        'ACID': (0.45, 0.72, 0.10),
                        'FROST': (0.55, 0.75, 0.72)}
            if recipe == "leaf" and piece == "BRIAR_WALL":
                c = palettes[p.fence_leaf_palette]
                bsdf.inputs["Base Color"].default_value = (*c, 1.0)
                mat.diffuse_color = (*c, 1.0)
            if recipe == "vein" and piece in ("CHITIN_GLASS",
                                              "IRIS_SOCKET"):
                for key in ("Emission Color", "Emission"):
                    if key in bsdf.inputs:
                        bsdf.inputs[key].default_value = (0.08, 0.9, 0.18, 1.0)
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = \
                        2.0 * p.wall_vein_glow
            if recipe == "vein" and piece == "ROOT_FLOOR":
                for key in ("Emission Color", "Emission"):
                    if key in bsdf.inputs:
                        bsdf.inputs[key].default_value = (0.08, 0.9, 0.18, 1.0)
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = \
                        2.2 * p.floor_vein_glow
            if recipe == "resin" and piece == "BRIAR_WALL":
                # dark glossy berries, glow dial lifts emission
                bsdf.inputs["Base Color"].default_value = (0.03, 0.02, 0.06, 1.0)
                mat.diffuse_color = (0.03, 0.02, 0.06, 1.0)
                for key in ("Emission Color", "Emission"):
                    if key in bsdf.inputs:
                        bsdf.inputs[key].default_value = (0.25, 0.05, 0.45, 1.0)
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = \
                        0.9 * p.fence_berry_glow


def _skin_material(name, recipe, p):
    """Floor-skin material: Col normalized variation x dial colour
    (bf_wire_vertex_base, bf_vbase_dial so the colour dial is the
    exported baseColorFactor -- plain Godot 4.7 ignores COLOR_0
    albedo and would show white otherwise). Constant dim emission
    only: a linked Emission Strength graph folds to emissiveFactor
    [1,1,1] in Blender 5.3's exporter (Adam white floor);
    vein_glow/pulse_phase attributes export for feel_office."""
    mat = bf_make_material(name, recipe, p, owner=BF_OWNER)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"),
                None)
    if bsdf is None:
        return mat
    for node in list(nt.nodes):
        if node.name.startswith("BF_SKIN_") or \
                node.name in ("BF_VC", "BF_VBASE"):
            nt.nodes.remove(node)
    rec, gloss, color, sss = _bf_values(recipe, p)
    bf_wire_vertex_base(nt, bsdf, color)
    mat["bf_vertex_color"] = True
    mat["bf_vbase_dial"] = True
    mat["bf_bake_base"] = [float(c) for c in color[:3]]
    for key in ("Emission Color", "Emission"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = (0.0035, 0.03, 0.008, 1.0)
            break
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.15
    rough = nt.nodes.new('ShaderNodeAttribute')
    rough.name = "BF_SKIN_floor_rough"
    rough.attribute_name = "floor_rough"
    rough.location = (-420, -180)
    nt.links.new(rough.outputs["Fac"], bsdf.inputs["Roughness"])
    return mat

def build_piece(p, piece, location, tile_index=0, parent=None):
    """Build one tile at `location` (its origin: floor top centre /
    wall base centre). Returns the parent empty."""
    rng = random.Random(p.seed + tile_index * 7919 +
                        PIECES.index(piece) * 104729)
    geos = BUILDERS[piece](p, rng)
    _clamp_geos(geos, piece, p)
    root = _empty(f"WeirdHomestead_{PIECE_LABEL[piece]}", location, piece,
                  parent=parent)
    root["piece"] = piece
    root["seed"] = p.seed + tile_index
    if piece == "IRIS_SOCKET" and LAST_SOCKET_HOLE is not None:
        # The CSG hole as built, readable in the Outliner / N-panel
        # custom properties: hole radii + the overlap that made them.
        root["iris_hole_rx_m"] = LAST_SOCKET_HOLE[0]
        root["iris_hole_rz_m"] = LAST_SOCKET_HOLE[1]
        root["iris_overlap_cm"] = LAST_SOCKET_HOLE[2] * 100.0
        root["iris_centre_z_m"] = IRIS_CENTRE_Z
    for key, geo in geos.items():
        if not geo.faces:
            continue
        # Tuple key (component, recipe): its own object, never merged
        # into that recipe's other geometry -- CSG socket panel
        # ("panel", style) and v1.5 floor skins ("floor_top", bark) /
        # ("ceiling_membrane", membrane).
        is_panel = isinstance(key, tuple) and key[0] == "panel"
        is_skin = isinstance(key, tuple) and key[0] in (
            "floor_top", "ceiling_membrane")
        recipe = key[1] if isinstance(key, tuple) else key
        if is_skin:
            mat = _skin_material(
                f"Homestead_{key[0]} [{recipe}]", recipe, p)
        else:
            mat = bf_make_material(f"Homestead_{recipe} [{recipe}]",
                                   recipe, p, owner=BF_OWNER)
        if recipe == "membrane" and piece in ("CHITIN_GLASS",
                                              "IRIS_SOCKET"):
            # Pane clear slider: 0 = frosted/opaque, 1 = clear
            # chitin-glass. Alpha is not a recipe field and
            # bf_refresh_materials never touches it, so it survives
            # dial moves and folder reloads. Tint rides the shared
            # membrane colour dial (synced by _pane_tint_update).
            bsdf = next((n for n in mat.node_tree.nodes
                         if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None and "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = \
                    0.88 - 0.80 * p.pane_clear
            mat.diffuse_color = (*tuple(p.pane_tint),
                                 0.88 - 0.80 * p.pane_clear)
            if hasattr(mat, "blend_method"):
                mat.blend_method = 'BLEND'
            if hasattr(mat, "surface_render_method"):
                try:
                    mat.surface_render_method = 'BLENDED'
                except Exception:
                    pass
        component = ("socket_wall" if is_panel else
                     key[0] if is_skin else
                     COMPONENT_BY_PIECE_RECIPE[piece].get(recipe, recipe))
        obj = _mesh_object(f"{PIECE_LABEL[piece]}_{component} [{recipe}]",
                           geo, mat, root, piece, recipe=recipe,
                           component=component)
        if is_panel and LAST_SOCKET_HOLE is not None:
            obj["iris_hole_rx_m"] = LAST_SOCKET_HOLE[0]
            obj["iris_hole_rz_m"] = LAST_SOCKET_HOLE[1]
            obj["iris_overlap_cm"] = LAST_SOCKET_HOLE[2] * 100.0
            obj["iris_centre_z_m"] = IRIS_CENTRE_Z
    _apply_concept_materials(
        p, piece,
        [(k[1] if isinstance(k, tuple) else k)
         for k, g in geos.items() if g.faces])
    return root


def build_human(p, location, parent):
    """1.7 m scale figure, feet at z=0, crown exactly at 1.70 m."""
    geo = Geo()
    # legs, torso, arms as tapered tubes; head sphere crowns at 1.70.
    for sx in (-1, 1):
        geo.tube([(sx * 0.09, 0, 0.02), (sx * 0.085, 0, 0.45),
                  (sx * 0.08, 0, 0.88)], [0.055, 0.05, 0.065], sides=8)
        geo.box((sx * 0.09, 0.05, 0.025), (0.09, 0.24, 0.05))       # foot
        geo.tube([(sx * 0.21, 0, 1.38), (sx * 0.25, 0, 1.05),
                  (sx * 0.24, 0, 0.76)], [0.045, 0.04, 0.035], sides=8)
    geo.blob((0, 0, 1.13), (0.17, 0.105, 0.31), seg=12, rings=9)    # torso
    geo.tube([(0, 0, 1.40), (0, 0, 1.50)], [0.05, 0.045], sides=8)  # neck
    geo.blob((0, 0, HUMAN_H - 0.115), (0.105, 0.11, 0.115),
             seg=12, rings=9)                                       # head
    root = _empty("ScaleHuman_1.7m", location, "REFERENCE", parent=parent,
                  component="human")
    root["height_m"] = HUMAN_H
    root["bf_export"] = False
    obj = _mesh_object("ScaleHuman_1.7m_Body", geo,
                       _plain_material("Homestead_ScaleHuman",
                                       (0.35, 0.45, 0.55)),
                       root, "REFERENCE", recipe="reference",
                       component="human")
    obj["height_m"] = HUMAN_H
    obj["bf_export"] = False
    return root


def build_grid(p, location, parent, extent=2):
    """1 m ground grid lines, `extent` metres each way from origin."""
    geo = Geo()
    for i in range(-extent, extent + 1):
        geo.box((i * TILE, 0, 0.002), (0.012, 2 * extent * TILE, 0.004))
        geo.box((0, i * TILE, 0.002), (2 * extent * TILE, 0.012, 0.004))
    root = _empty("ScaleGrid_1m", location, "REFERENCE", parent=parent,
                  component="grid")
    root["spacing_m"] = TILE
    root["bf_export"] = False
    lines = _mesh_object("ScaleGrid_1m_Lines", geo,
                 _plain_material("Homestead_ScaleGrid", (0.75, 0.72, 0.3)),
                 root, "REFERENCE", recipe="reference", component="grid")
    lines["bf_export"] = False
    return root


def clear_homestead():
    for obj in [o for o in bpy.data.objects if o.get(TAG)]:
        bpy.data.objects.remove(obj, do_unlink=True)


def _apply_reference_visibility(p):
    # References are viewport rulers, never model parts: hide_render
    # stays True even when toggled on for a scale check, so glTF
    # export (Renderable Objects) can never carry the sample guy or
    # grid into a .glb. Defaults are OFF as the first line of defence.
    for obj in bpy.data.objects:
        if obj.name.startswith("ScaleHuman"):
            obj.hide_viewport = not p.show_human
            obj.hide_render = True
            obj["bf_export"] = False
        elif obj.name.startswith("ScaleGrid"):
            obj.hide_viewport = not p.show_grid
            obj.hide_render = True
            obj["bf_export"] = False


def _origin(p):
    loc = bpy.context.scene.cursor.location.copy()
    if p.snap_to_grid:
        loc.x = round(loc.x / WALL_W) * WALL_W
        loc.y = round(loc.y / WALL_W) * WALL_W
        loc.z = round(loc.z / WALL_W) * WALL_W
    return loc


def build(p, mode=None):
    """mode: 'SINGLE' (selected piece) or 'PATCH' (cols x rows floor
    tiles with a wall row along the back edge). Replaces the previous
    homestead build. Returns (root_empty, message)."""
    mode = mode or p.last_mode
    p.last_mode = mode
    clear_homestead()
    origin = _origin(p)
    root = _empty("WeirdHomestead", origin, "ROOT")
    root["mode"] = mode
    if mode == "PATCH" and p.piece == "IRIS_SOCKET":
        # Door-wall assembly: floor patch, socket panel centred on
        # the back edge, one 2.5 m chitin-glass panel flanking each
        # side flush at the socket edge -- iris in one wall panel,
        # wall all around, no gap.
        rows = max(2, p.tile_rows)
        idx = 0
        for iy in range(rows):
            for ix in range(3):   # one 2.5 m slab per wall panel
                build_piece(p, "ROOT_FLOOR",
                            Vector(((ix - 1) * p.floor_size,
                                    -(iy + 0.5) * p.floor_size, 0)),
                            tile_index=idx, parent=root)
                idx += 1
        back_y = 0.0
        build_piece(p, "IRIS_SOCKET", Vector((0, back_y, 0)),
                    tile_index=idx, parent=root)
        idx += 1
        for sx in (-1, 1):   # one 2.5 m wall panel each side, flush
            build_piece(p, "CHITIN_GLASS",
                        Vector((sx * (p.socket_width / 2 + WALL_W / 2),
                                back_y, 0)),
                        tile_index=idx, parent=root)
            idx += 1
        msg = (f"iris-in-wall assembly: {p.socket_width:.1f}x"
               f"{p.socket_height:.1f} m socket panel + flanking "
               f"2.5 m walls + 3x{rows} floor slabs")
        human_loc = Vector((p.socket_width / 2 + WALL_W + 0.55, 0, 0))
        extent = 4
    elif mode == "PATCH":
        cols, rows = p.tile_cols, p.tile_rows
        wall = p.piece if p.piece != "ROOT_FLOOR" else "CHITIN_GLASS"
        idx = 0
        for iy in range(rows):
            for ix in range(cols):
                build_piece(p, "ROOT_FLOOR",
                            Vector(((ix - (cols - 1) / 2) * p.floor_size,
                                    (iy - (rows - 1) / 2) * p.floor_size, 0)),
                            tile_index=idx, parent=root)
                idx += 1
        for ix in range(cols):  # wall row on the back (+Y) edge
            if wall == "CHITIN_GLASS":
                # 2.5 m panels side by side, flush seams
                piece, wx = wall, (ix - (cols - 1) / 2) * WALL_W
            else:
                piece = wall if ix % 2 == 0 else "CHITIN_GLASS"
                wx = (ix - (cols - 1) / 2) * TILE
            build_piece(p, piece,
                        Vector((wx, rows * p.floor_size / 2, 0)),
                        tile_index=idx, parent=root)
            idx += 1
        msg = (f"{cols}x{rows} root floor slabs + {cols} wall panels "
               f"({cols * p.floor_size:.1f}x{rows * p.floor_size:.1f} m)")
        human_loc = Vector((cols * p.floor_size / 2 + 0.55, 0, 0))
        extent = max(cols, rows)
    else:
        build_piece(p, p.piece, Vector((0, 0, 0)), parent=root)
        if p.piece == "IRIS_SOCKET":
            msg = (f"IrisSocket panel ({p.socket_width:.1f}x"
                   f"{p.socket_height:.1f} m solid wall, CSG iris "
                   f"hole, overlap {p.socket_overlap_cm:.1f} cm)")
            human_loc = Vector((p.socket_width / 2 + 0.55, 0, 0))
            extent = 3
        elif p.piece == "ROOT_FLOOR":
            msg = (f"RootFloor slab ({p.floor_size:.1f}x"
                   f"{p.floor_size:.1f} m)")
            human_loc = Vector((p.floor_size / 2 + 0.55, 0, 0))
            extent = 3
        elif p.piece == "CHITIN_GLASS":
            msg = (f"ChitinGlass wall panel ({WALL_W:.1f}x"
                   f"{p.wall_height:.1f} m)")
            human_loc = Vector((WALL_W / 2 + 0.55, 0, 0))
            extent = 3
        else:
            msg = f"{PIECE_LABEL[p.piece]} tile (1.000 m footprint)"
            human_loc = Vector((0.95, 0, 0))
            extent = 2
    build_human(p, human_loc, root)
    build_grid(p, Vector((0, 0, 0)), root, extent=extent)
    # Safety net: anything a builder forgot gets tagged from its
    # material (component = recipe; empties as reference) instead of
    # shipping untagged. Explicit tags above mean this normally
    # finds nothing -- the test asserts exactly that.
    newly = bf_tag_collection(_homestead_collection(), owner=BF_OWNER)
    if newly:
        print(f"Weird Homestead: safety-net tagged {newly}")
    _apply_reference_visibility(p)
    return root, msg


# --------------------------------------------------------------------------
# Properties / UI
# --------------------------------------------------------------------------
_timer = [None]


def schedule_rebuild(self, context):
    p = context.scene.weird_homestead
    if not p.live_update:
        return
    if not any(ob.get(TAG) for ob in bpy.data.objects):
        return  # nothing built yet -- don't spawn on slider touch
    if _timer[0] is not None:
        try:
            bpy.app.timers.unregister(_timer[0])
        except Exception:
            pass

    def cb():
        _timer[0] = None
        build(context.scene.weird_homestead)
        return None
    _timer[0] = cb
    bpy.app.timers.register(cb, first_interval=0.4)


def _wall_gloss_update(self, context):
    """Frame gloss shortcut -> shared carapace gloss dial (one
    editor of record in Materials; this slider mirrors it)."""
    p = context.scene.weird_homestead
    if abs(p.mat_carapace_gloss - p.wall_frame_gloss) > 1e-6:
        p.mat_carapace_gloss = p.wall_frame_gloss
    schedule_rebuild(self, context)


def _pane_tint_update(self, context):
    """Pane tint shortcut -> shared membrane colour dial."""
    p = context.scene.weird_homestead
    if tuple(p.mat_membrane_color) != tuple(p.pane_tint):
        p.mat_membrane_color = tuple(p.pane_tint)
    schedule_rebuild(self, context)


def _reference_toggle(self, context):
    _apply_reference_visibility(context.scene.weird_homestead)


F = bpy.props.FloatProperty
I = bpy.props.IntProperty
B = bpy.props.BoolProperty
E = bpy.props.EnumProperty


class WeirdHomesteadProps(bpy.types.PropertyGroup):
    __annotations__ = {
        # piece selector + build behaviour
        "piece": E(name="Piece", default='ROOT_FLOOR',
                   update=schedule_rebuild, items=(
                       ('ROOT_FLOOR', "Root Floor Tile",
                        "2.5x2.5 m bark slab with a root network, moss, vines"),
                       ('CHITIN_GLASS', "Chitin-Glass Wall",
                        "2.5x2.5 m carapace frame, translucent veined membrane"),
                       ('BRIAR_WALL', "Briar Wall / Fence",
                        "1 m woven thorn fence"),
                       ('IRIS_SOCKET', "Iris Wall Socket",
                        "2.5x2.5 m solid wall panel with the house "
                        "iris shape CSG-cut out of it -- iris pops "
                        "in, no seams, no gap"))),
        "live_update": B(name="Live rebuild on slider change", default=True),
        "snap_to_grid": B(name="Snap build origin to 2.5 m grid", default=True,
                          description="Build origin rounds to the "
                                      "2.5 m panel increment so slabs "
                                      "and panels land edge-to-edge"),
        "last_mode": E(name="Last build mode", default='SINGLE',
                       items=(('SINGLE', "Single", ""), ('PATCH', "Patch", ""))),
        "tile_cols": I(name="Patch columns", default=2, min=1, max=8,
                       update=schedule_rebuild),
        "tile_rows": I(name="Patch rows", default=2, min=1, max=8,
                       update=schedule_rebuild),
        # size / thickness
        "wall_height": F(name="Wall height (m)", default=2.5, min=1.0,
                         max=3.5, update=schedule_rebuild,
                         description="Wall panel height; width 2.5 m. "
                                     "2.5 = square standard panel"),
        "trim_amount": F(name="Caulk trim amount", default=1.0, min=0.0,
                         max=2.0, update=schedule_rebuild,
                         description="Grown vine/border trim hiding "
                                     "wall/floor/panel seams and corners"),
        "trim_size": F(name="Caulk trim size", default=1.0, min=0.3,
                       max=2.5, update=schedule_rebuild),
        "floor_thickness": F(name="Floor slab thickness", default=0.10, min=0.04,
                             max=0.35, update=schedule_rebuild),
        "wall_thickness": F(name="Wall thickness", default=0.14, min=0.06,
                            max=0.40, update=schedule_rebuild),
        "member_size": F(name="Frame / root size", default=1.0, min=0.45,
                         max=2.2, update=schedule_rebuild),
        "pane_thickness": F(name="Pane thickness", default=0.012, min=0.004,
                            max=0.05, update=schedule_rebuild),
        "pane_bulge": F(name="Pane bulge", default=1.0, min=0.0, max=2.5,
                        update=schedule_rebuild),
        "pane_alpha": F(name="Pane opacity", default=0.45, min=0.05, max=1.0,
                        update=schedule_rebuild,
                        description="Membrane pane alpha (lower = clearer)"),
        "mid_rail": B(name="Chitin mid rail", default=False,
                      update=schedule_rebuild),
        "weave_rows": I(name="Briar weave rows / m", default=7, min=2,
                        max=10, update=schedule_rebuild),
        # chitin-glass wall (v1.3 dedicated sliders; socket shares
        # frame/pane/vein/moss/vine so door wall matches side walls)
        "wall_frame_width": F(name="Frame width", default=1.0, min=0.4,
                              max=2.4, update=schedule_rebuild,
                              description="Carapace frame member width"),
        "wall_frame_gloss": F(name="Frame gloss", default=0.85, min=0.0,
                              max=1.0, update=_wall_gloss_update,
                              description="0 = matte, 1 = wet glossy "
                                          "shell (mirrors Materials "
                                          "carapace gloss)"),
        "pane_clear": F(name="Pane clear (0 frosted, 1 clear)",
                        default=0.45, min=0.0, max=1.0,
                        update=schedule_rebuild,
                        description="Clear chitin-glass recipe: slide "
                                    "to 1 for a see-through pane"),
        "pane_tint": bpy.props.FloatVectorProperty(
            name="Pane tint", subtype='COLOR', size=3, min=0.0, max=1.0,
            default=(0.45, 0.72, 0.62), update=_pane_tint_update,
            description="Membrane pane colour (mirrors Materials "
                        "membrane colour)"),
        "wall_vein_density": F(name="Vein density", default=0.65,
                               min=0.0, max=1.5,
                               update=schedule_rebuild,
                               description="Branching glow veins on "
                                           "both pane faces"),
        "wall_vein_glow": F(name="Vein glow", default=0.7, min=0.0,
                            max=2.0, update=schedule_rebuild),
        "wall_vein_thickness": F(name="Vein thickness", default=1.0,
                                 min=0.4, max=2.5,
                                 update=schedule_rebuild),
        "wall_moss_amount": F(name="Wall moss", default=0.45, min=0.0,
                              max=1.5, update=schedule_rebuild),
        "wall_vine_amount": F(name="Wall vines", default=0.5, min=0.0,
                              max=1.5, update=schedule_rebuild,
                              description="Climbing vines, front and "
                                          "back faces"),
        "wall_corner_post": B(name="Corner posts", default=True,
                              update=schedule_rebuild,
                              description="Bark posts at tile edges / "
                                          "socket corners"),
        "wall_corner_size": F(name="Corner post size", default=1.0,
                              min=0.4, max=2.2,
                              update=schedule_rebuild),
        # iris wall socket (v1.3; v1.4 CSG panel + overlap slider)
        "socket_overlap_cm": F(
            name="Iris overlap into wall (cm)", default=1.5, min=0.0,
            max=4.0, update=schedule_rebuild,
            description="How much smaller the CSG-cut hole is than "
                        "the iris tube's outside, so the tube "
                        "overlaps the wall edge all round. "
                        "0 = exact fit, 4 = deep overlap"),
        "socket_width": F(name="Socket width (m)", default=2.5, min=2.4,
                          max=4.0, update=schedule_rebuild,
                          description="Panel width; 2.5 = one standard "
                                      "wall panel"),
        "socket_height": F(name="Socket height (m)", default=2.5,
                           min=2.5, max=4.0, update=schedule_rebuild,
                           description="Panel height; 2.5 = one "
                                       "standard wall panel"),
        "socket_segments": I(name="Ribs around iris", default=36, min=8,
                             max=72, update=schedule_rebuild,
                             description="Grown carapace ribs on both "
                                         "panel faces, hole rim to "
                                         "frame"),
        # Prop name kept from v1.3 (saved scenes); it now chooses
        # the one solid panel material, there is no filler.
        "socket_filler": E(name="Wall fill style", default='MEMBRANE',
                           update=schedule_rebuild, items=(
                               ('MEMBRANE', "Membrane wall",
                                "Matches the chitin-glass panes; "
                                "pane-clear dial applies"),
                               ('BARK', "Bark wall",
                                "Solid grown bark panel"))),
        "socket_rib_size": F(name="Rib size", default=1.0,
                             min=0.4, max=2.2,
                             update=schedule_rebuild,
                             description="Thickness of the grown ribs "
                                         "on both panel faces"),
        # growth
        "moss_amount": F(name="Moss amount", default=0.45, min=0.0, max=1.0,
                         update=schedule_rebuild),
        "moss_size": F(name="Moss cushion size", default=1.0, min=0.4,
                       max=2.2, update=schedule_rebuild),
        "vine_amount": F(name="Vine amount", default=0.5, min=0.0, max=1.0,
                         update=schedule_rebuild),
        "vine_thickness": F(name="Vine thickness", default=1.0, min=0.4,
                            max=2.5, update=schedule_rebuild),
        "leaf_amount": F(name="Leaf amount", default=0.6, min=0.0, max=1.0,
                         update=schedule_rebuild),
        "leaf_size": F(name="Leaf size", default=1.0, min=0.4, max=2.2,
                       update=schedule_rebuild),
        "thorn_amount": F(name="Thorn amount", default=0.7, min=0.0, max=1.0,
                          update=schedule_rebuild),
        "thorn_size": F(name="Thorn size", default=1.0, min=0.4, max=2.2,
                        update=schedule_rebuild),
        # root floor (concept v1 sliders)
        "floor_size": F(name="Floor slab size (m)", default=2.5, min=1.0,
                        max=4.0, update=schedule_rebuild,
                        description="Square slab edge; 2.5 matches the "
                                    "wall panel increment"),
        "floor_root_count": I(name="Root count", default=34, min=8, max=80,
                              update=schedule_rebuild),
        "floor_root_thickness": F(name="Root thickness", default=1.0, min=0.4,
                                  max=2.2, update=schedule_rebuild),
        "floor_root_wander": F(name="Root wander", default=0.7, min=0.0,
                               max=1.5, update=schedule_rebuild),
        "floor_gap_fill": E(name="Gap fill", default='MIXED',
                            update=schedule_rebuild, items=(
                                ('MOSS', "Moss", ""), ('MEMBRANE', "Membrane", ""),
                                ('SOIL', "Soil / clods", ""), ('MIXED', "Mixed", ""))),
        "floor_gap_amount": F(name="Gap fill amount", default=0.7, min=0.0,
                              max=1.5, update=schedule_rebuild),
        "floor_vein_glow": F(name="Vein glow", default=0.55, min=0.0, max=2.0,
                             update=schedule_rebuild),
        "floor_edge_overlap": F(name="Edge overlap braid", default=0.7, min=0.0,
                                max=1.5, update=schedule_rebuild,
                                description="Roots hugging each seam so "
                                            "tiles read continuous"),
        "floor_wear": F(name="Wear path (polished)", default=0.45, min=0.0,
                        max=1.0, update=schedule_rebuild,
                        description="Polished walking band + worn "
                                    "centre in the floor material"),
        "floor_root_relief": F(name="Root relief (mm feel)", default=1.0,
                               min=0.0, max=2.5, update=schedule_rebuild,
                               description="How much the root network "
                                           "rises from the slab skin; "
                                           "roots are material channels, "
                                           "relief is a few mm"),
        "floor_ceiling_glow": F(name="Ceiling vein glow", default=0.35,
                                min=0.0, max=2.0, update=schedule_rebuild,
                                description="Membrane ceiling underside "
                                            "vein glow"),
        # briar fence (concept v1 sliders)
        "fence_withy_count": I(name="Withy count", default=9, min=3, max=21,
                               update=schedule_rebuild),
        "fence_weave_tightness": F(name="Weave tightness", default=0.55, min=0.0,
                                   max=1.0, update=schedule_rebuild),
        "fence_thorn_density": F(name="Thorn density", default=0.75, min=0.0,
                                 max=1.5, update=schedule_rebuild),
        "fence_thorn_hook": F(name="Thorn hook", default=0.55, min=0.0, max=1.0,
                              update=schedule_rebuild,
                              description="0 = straight spikes, 1 = hooked claws"),
        "fence_leaf_count": I(name="Leaf count", default=42, min=0, max=160,
                              update=schedule_rebuild),
        "fence_leaf_shape": E(name="Leaf shape (alien)", default='POINTED',
                              update=schedule_rebuild, items=(
                                  ('POINTED', "Pointed", ""), ('FORK', "Forked", ""),
                                  ('RIBBON', "Ribbon", ""), ('FAN', "Fan", ""))),
        "fence_leaf_palette": E(name="Leaf palette", default='VERDANT',
                                update=schedule_rebuild, items=(
                                    ('VERDANT', "Verdant", ""), ('ABYSSAL', "Abyssal", ""),
                                    ('EMBER', "Ember", ""), ('ULTRAVIOLET', "Ultraviolet", ""),
                                    ('ACID', "Acid", ""), ('FROST', "Frost Spore", ""))),
        "fence_berry_count": I(name="Berry clusters", default=6, min=0, max=24,
                               update=schedule_rebuild),
        "fence_berry_glow": F(name="Berry glow", default=0.15, min=0.0, max=2.0,
                              update=schedule_rebuild),
        "fence_sag": F(name="Sag", default=0.35, min=0.0, max=1.0,
                       update=schedule_rebuild,
                       description="Middle droop (height is Wall height)"),
        "fence_post_thickness": F(name="Post thickness", default=1.0, min=0.5,
                                  max=2.0, update=schedule_rebuild),
        "fence_post_moss": F(name="Post moss", default=0.8, min=0.0, max=1.5,
                             update=schedule_rebuild),
        "fence_gate_gap": B(name="Gate gap", default=False,
                            update=schedule_rebuild,
                            description="Leave a centre opening with gate posts"),
        # variation
        "seed": I(name="Seed", default=20261216, min=0, max=99999999,
                  update=schedule_rebuild),
        "variation": F(name="Variation (wander)", default=0.7, min=0.0,
                       max=1.5, update=schedule_rebuild,
                       description="How far roots/vines/weave stray from "
                                   "straight. Edge anchors never move, so "
                                   "seams keep meeting at any setting"),
        # scale references
        "show_human": B(name="Show 1.7 m human (never exports)",
                        default=False, update=_reference_toggle),
        "show_grid": B(name="Show 1 m grid (never exports)",
                       default=False, update=_reference_toggle),
        # shared BioForge material dials (all embedded recipes, so
        # folder overrides always have sliders)
        **bf_material_annotations(update=_mat_update),
    }


class WeirdHomesteadPreferences(bpy.types.AddonPreferences):
    bl_idname = __name__
    __annotations__ = {**bf_preference_annotations()}

    def draw(self, context):
        bf_draw_preferences(self.layout, self)


class WEIRDHOMESTEAD_OT_build(bpy.types.Operator):
    bl_idname = "weird_homestead.build"
    bl_label = "Build Tile"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        _root, msg = build(context.scene.weird_homestead, mode='SINGLE')
        self.report({'INFO'}, f"Weird Homestead: {msg}")
        return {'FINISHED'}


class WEIRDHOMESTEAD_OT_build_patch(bpy.types.Operator):
    bl_idname = "weird_homestead.build_patch"
    bl_label = "Build Tiled Patch"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        _root, msg = build(context.scene.weird_homestead, mode='PATCH')
        self.report({'INFO'}, f"Weird Homestead: {msg}")
        return {'FINISHED'}


class WEIRDHOMESTEAD_OT_clear(bpy.types.Operator):
    bl_idname = "weird_homestead.clear"
    bl_label = "Clear Homestead"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        clear_homestead()
        return {'FINISHED'}


class _Panel(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Weird Homestead"

    def props(self, context):
        return context.scene.weird_homestead


class WEIRDHOMESTEAD_PT_main(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_main"
    bl_label = "Weird Homestead"

    def draw(self, context):
        lay, p = self.layout, self.props(context)
        lay.prop(p, "piece", text="")
        lay.operator("weird_homestead.build", icon='MESH_GRID')
        row = lay.row(align=True)
        row.prop(p, "tile_cols", text="Cols")
        row.prop(p, "tile_rows", text="Rows")
        lay.operator("weird_homestead.build_patch", icon='MOD_ARRAY')
        lay.operator("weird_homestead.clear", icon='TRASH')
        lay.prop(p, "live_update")
        lay.prop(p, "snap_to_grid")
        lay.label(text="Tiles are exactly 1.000 m in footprint;",
                  icon='SNAP_GRID')
        lay.label(text="wall/socket/floor panels are 2.5x2.5 m.")


class WEIRDHOMESTEAD_PT_size(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_size"
    bl_label = "Size & Thickness"
    bl_parent_id = "WEIRDHOMESTEAD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        lay, p = self.layout, self.props(context)
        for k in ("trim_amount", "trim_size", "floor_thickness",
                  "member_size", "weave_rows"):
            lay.prop(p, k, slider=True)
        lay.label(text="Wall size/frame/pane: Chitin-Glass Wall panel.",
                  icon='INFO')


class WEIRDHOMESTEAD_PT_growth(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_growth"
    bl_label = "Moss, Vine & Thorn"
    bl_parent_id = "WEIRDHOMESTEAD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        lay, p = self.layout, self.props(context)
        for k in ("moss_amount", "moss_size", "vine_amount",
                  "vine_thickness", "leaf_amount", "leaf_size",
                  "thorn_amount", "thorn_size"):
            lay.prop(p, k, slider=True)


class WEIRDHOMESTEAD_PT_floor(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_floor"
    bl_label = "Root Floor"
    bl_parent_id = "WEIRDHOMESTEAD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        lay, p = self.layout, self.props(context)
        for k in ("floor_size", "floor_root_count", "floor_root_thickness",
                  "floor_root_wander", "floor_gap_amount", "floor_vein_glow",
                  "floor_edge_overlap", "floor_wear",
                  "floor_root_relief", "floor_ceiling_glow"):
            lay.prop(p, k, slider=True)
        lay.prop(p, "floor_gap_fill", text="Gap fill")
        lay.label(text="Seed is in Seed & Variation.", icon='INFO')


class WEIRDHOMESTEAD_PT_fence(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_fence"
    bl_label = "Briar Fence"
    bl_parent_id = "WEIRDHOMESTEAD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        lay, p = self.layout, self.props(context)
        lay.label(text="Fence height = Wall height (wall panel).",
                  icon='INFO')
        for k in ("fence_withy_count", "fence_weave_tightness",
                  "fence_thorn_density", "thorn_size", "fence_thorn_hook",
                  "fence_leaf_count", "fence_berry_count", "fence_berry_glow",
                  "fence_sag", "fence_post_thickness", "fence_post_moss"):
            lay.prop(p, k, slider=True)
        lay.prop(p, "fence_leaf_shape", text="Leaf shape")
        lay.prop(p, "fence_leaf_palette", text="Leaf palette")
        lay.prop(p, "fence_gate_gap")


class WEIRDHOMESTEAD_PT_wall(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_wall"
    bl_label = "Chitin-Glass Wall"
    bl_parent_id = "WEIRDHOMESTEAD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        lay, p = self.layout, self.props(context)
        lay.label(text="2.5 m wide panel; height defaults 2.5 m.",
                  icon='SNAP_GRID')
        for k in ("wall_height", "wall_thickness", "wall_frame_width",
                  "wall_frame_gloss", "pane_clear", "pane_thickness",
                  "pane_bulge", "wall_vein_density", "wall_vein_glow",
                  "wall_vein_thickness", "wall_moss_amount",
                  "wall_vine_amount", "wall_corner_size"):
            lay.prop(p, k, slider=True)
        lay.prop(p, "pane_tint")
        lay.prop(p, "mid_rail")
        lay.prop(p, "wall_corner_post")
        lay.label(text="Seed is in Seed & Variation.", icon='INFO')


class WEIRDHOMESTEAD_PT_socket(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_socket"
    bl_label = "Iris Wall Socket"
    bl_parent_id = "WEIRDHOMESTEAD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        lay, p = self.layout, self.props(context)
        lay.label(text="One 2.5x2.5 m solid wall panel, iris shape",
                  icon='HOME')
        lay.label(text="CSG-cut out of it: iris pops in, no seams.")
        lay.label(text="Frame/pane/vein/moss/vine dials: wall panel.")
        for k in ("socket_overlap_cm", "socket_width", "socket_height",
                  "socket_segments", "socket_rib_size"):
            lay.prop(p, k, slider=True)
        lay.prop(p, "socket_filler", text="Wall fill style")
        lay.label(text="Build Tiled Patch with socket selected =",
                  icon='INFO')
        lay.label(text="floor + socket + flanking wall panels.")


class WEIRDHOMESTEAD_PT_variation(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_variation"
    bl_label = "Seed & Variation"
    bl_parent_id = "WEIRDHOMESTEAD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        lay, p = self.layout, self.props(context)
        lay.prop(p, "seed")
        lay.prop(p, "variation", slider=True)
        lay.label(text="Edge anchors are fixed: roots meet", icon='INFO')
        lay.label(text="across seams at any seed.")


class WEIRDHOMESTEAD_PT_scale(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_scale"
    bl_label = "Scale Reference"
    bl_parent_id = "WEIRDHOMESTEAD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        lay, p = self.layout, self.props(context)
        lay.prop(p, "show_human")
        lay.prop(p, "show_grid")
        lay.label(text="Human crown = 1.70 m; grid = 1 m squares.")
        lay.label(text="References never export to .glb.")


class WEIRDHOMESTEAD_PT_materials(_Panel):
    bl_idname = "WEIRDHOMESTEAD_PT_materials"
    bl_label = "Materials"
    bl_parent_id = "WEIRDHOMESTEAD_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        bf_draw_materials(self.layout, self.props(context), RECIPES_USED,
                          owner=BF_OWNER, context=context)


def menu_fn(self, context):
    self.layout.operator("weird_homestead.build", icon='MESH_GRID')


CLASSES = (WeirdHomesteadProps, WeirdHomesteadPreferences,
           WEIRDHOMESTEAD_OT_build, WEIRDHOMESTEAD_OT_build_patch,
           WEIRDHOMESTEAD_OT_clear,
           bf_make_reload_operator(BF_OWNER, "weird_homestead"),
           WEIRDHOMESTEAD_PT_main, WEIRDHOMESTEAD_PT_size,
           WEIRDHOMESTEAD_PT_growth, WEIRDHOMESTEAD_PT_floor,
           WEIRDHOMESTEAD_PT_wall, WEIRDHOMESTEAD_PT_socket,
           WEIRDHOMESTEAD_PT_fence, WEIRDHOMESTEAD_PT_variation,
           WEIRDHOMESTEAD_PT_scale, WEIRDHOMESTEAD_PT_materials)


def register():
    bf_configure(owner=BF_OWNER, module=__name__, scene_attr="weird_homestead")
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.weird_homestead = bpy.props.PointerProperty(
        type=WeirdHomesteadProps)
    bpy.types.VIEW3D_MT_mesh_add.append(menu_fn)


def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(menu_fn)
    del bpy.types.Scene.weird_homestead
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    try:
        register()
    except Exception:
        pass
    build(bpy.context.scene.weird_homestead, mode='SINGLE')
