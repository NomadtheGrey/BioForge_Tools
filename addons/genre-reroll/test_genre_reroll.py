# test_genre_reroll.py -- headless proof for Genre Reroll.
# Builds ONE tagged test piece using all seventeen roles, runs assertions
# (scan, determinism, locks, snapshot/restore, history, seed parsing,
# linked-input skip), then renders the same piece in Pretty / Horror /
# Grotesque at one seed + two rerolls. Run:
#   blender -b --factory-startup -noaudio --python test_genre_reroll.py
import bpy
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_genre_reroll as GR

FAILURES = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILURES.append(msg)


# --- clean scene -----------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
GR.register()
scene = bpy.context.scene
props = scene.genre_reroll_props

# --- build the tagged test piece (all 17 roles, plain Principled mats) -----
# Starting colours roughly follow the shared recipes' established look.
START = {
    "bark": (0.24, 0.16, 0.10), "skin": (0.35, 0.28, 0.18),
    "carapace": (0.16, 0.10, 0.07), "membrane": (0.45, 0.20, 0.22),
    "petal": (0.42, 0.20, 0.55), "vein": (0.10, 0.35, 0.12),
    "resin": (0.85, 0.45, 0.08), "moss": (0.13, 0.32, 0.10),
    "leaf": (0.16, 0.42, 0.14), "vine": (0.20, 0.30, 0.12),
    "bone": (0.82, 0.76, 0.62),
    "slick_skin": (0.18, 0.38, 0.34), "sap": (0.72, 0.42, 0.10),
    "husk": (0.55, 0.42, 0.24), "thorn": (0.48, 0.22, 0.14),
    "rot": (0.30, 0.34, 0.12), "nectar": (0.80, 0.55, 0.16),
}


def mat_for(role):
    mat = bpy.data.materials.new(f"Totem {role} [{role}]")
    mat.use_nodes = True
    mat["bf_recipe"] = role
    bsdf = GR._principled(mat)
    bsdf.inputs["Base Color"].default_value = (*START[role], 1.0)
    bsdf.inputs["Roughness"].default_value = 0.6
    if role == "vein":
        bsdf.inputs["Emission Color"].default_value = (0.15, 0.85, 0.25, 1)
        bsdf.inputs["Emission Strength"].default_value = 1.2
    mat.diffuse_color = (*START[role], 1.0)
    return mat


MATS = {role: mat_for(role) for role in START}


def tag(obj, role):
    obj.data.materials.append(MATS[role])
    obj["bf_component"] = role
    obj["bf_material"] = role
    return obj


def add(kind, name, role, loc, scale=(1, 1, 1), rot=(0, 0, 0), **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(location=loc, **kw)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale, obj.rotation_euler = scale, rot
    return tag(obj, role)


# Trunk, body, shell dome, membrane halo.
add("cone", "Trunk [bark]", "bark", (0, 0, 0.8),
    radius1=0.55, radius2=0.34, depth=1.6, vertices=24)
body = add("uv_sphere", "Body [skin]", "skin", (0, 0, 1.85),
    scale=(0.78, 0.72, 0.85), segments=32, ring_count=16)
add("uv_sphere", "Shell [carapace]", "carapace", (0, 0.08, 2.35),
    scale=(0.85, 0.8, 0.55), segments=32, ring_count=16)
add("cylinder", "Halo [membrane]", "membrane", (0, 0.42, 2.15),
    scale=(1.25, 1.25, 0.035), rot=(math.radians(78), 0, 0), vertices=40)
# Petal ring around the body.
for i in range(9):
    a = i / 9 * math.tau
    add("cone", f"Petal{i} [petal]", "petal",
        (math.cos(a) * 1.05, math.sin(a) * 1.05, 1.55),
        scale=(0.30, 0.10, 0.62),
        rot=(math.radians(65) * math.sin(a), -math.radians(65) * math.cos(a), 0),
        radius1=0.5, radius2=0.02, depth=1.4, vertices=16)
# Glowing vein rings up the trunk + across the body.
for i, z in enumerate((0.45, 0.95, 1.45)):
    add("torus", f"VeinRing{i} [vein]", "vein", (0, 0, z),
        scale=(1, 1, 0.55), major_radius=0.52 - i * 0.07, minor_radius=0.045,
        major_segments=36, minor_segments=10)
add("torus", "VeinSash [vein]", "vein", (0, 0, 1.9),
    rot=(math.radians(25), 0, math.radians(20)),
    major_radius=0.8, minor_radius=0.04, major_segments=40, minor_segments=10)
# Resin orbs at the base and on the shell.
for i in range(5):
    a = i / 5 * math.tau + 0.4
    add("uv_sphere", f"Resin{i} [resin]", "resin",
        (math.cos(a) * 0.95, math.sin(a) * 0.95, 0.22), scale=(0.2,) * 3,
        segments=20, ring_count=12)
add("uv_sphere", "ResinCrown [resin]", "resin", (0, -0.35, 2.72),
    scale=(0.17,) * 3, segments=20, ring_count=12)
# Moss blobs, leaves, vine wraps, bone spikes.
for i, (x, y, z) in enumerate(((-0.45, -0.3, 0.25), (0.5, -0.25, 0.35),
                               (-0.3, 0.4, 0.6), (0.35, 0.35, 1.1))):
    add("uv_sphere", f"Moss{i} [moss]", "moss", (x, y, z),
        scale=(0.34, 0.3, 0.18), segments=18, ring_count=10)
for i in range(6):
    a = i / 6 * math.tau + 0.25
    add("cone", f"Leaf{i} [leaf]", "leaf",
        (math.cos(a) * 1.35, math.sin(a) * 1.35, 0.28),
        scale=(0.34, 0.07, 0.55),
        rot=(math.radians(72) * math.sin(a), -math.radians(72) * math.cos(a), 0),
        radius1=0.5, radius2=0.02, depth=1.3, vertices=14)
for i, (z, tilt) in enumerate(((0.7, 18), (1.2, -14))):
    add("torus", f"Vine{i} [vine]", "vine", (0, 0, z),
        rot=(math.radians(tilt), math.radians(tilt * 0.6), 0),
        scale=(1, 1, 0.7), major_radius=0.55, minor_radius=0.07,
        major_segments=36, minor_segments=10)
for i in range(7):
    a = (i / 7 - 0.5) * 2.2
    add("cone", f"Spike{i} [bone]", "bone",
        (math.sin(a) * 0.62, 0.15, 2.72 + math.cos(a) * 0.18),
        scale=(0.11, 0.11, 0.42), rot=(0, -a * 0.7, 0),
        radius1=0.5, radius2=0.02, depth=1.0, vertices=12)

# Feel-coverage ring: one tagged piece per latecomer role.
for i, role in enumerate(("slick_skin", "sap", "husk", "thorn",
                          "rot", "nectar")):
    a = i / 6 * math.tau + 0.9
    add("cone", f"Feel{i} [{role}]", role,
        (math.cos(a) * 1.7, math.sin(a) * 1.7, 0.35),
        scale=(0.22, 0.22, 0.5), radius1=0.5, radius2=0.05,
        depth=1.0, vertices=12)

# Linked-input guard: a skin-tagged material whose Base Color is driven
# by an attribute node (like the iris vein mats). Out of frame; its base
# colour must survive a reroll untouched and be counted as skipped.
linked = bpy.data.materials.new("Linked guard [skin]")
linked.use_nodes = True
linked["bf_recipe"] = "skin"
attr = linked.node_tree.nodes.new("ShaderNodeAttribute")
attr.attribute_name = "Col"
linked.node_tree.links.new(
    attr.outputs["Color"], GR._principled(linked).inputs["Base Color"])
bpy.ops.mesh.primitive_cube_add(location=(10, 0, 0))
guard = bpy.context.active_object
guard.name = "Guard [skin]"
guard.data.materials.append(linked)
guard["bf_component"] = "skin"


# Baked veins on the body, iris-style: Col dark rim / green core,
# vein_glow green, vein_mask marking the cores. Material driven by
# the attributes (linked inputs), so only attribute recolor can move
# the vein hue -- the exact v0.1 cap this version lifts.
import colorsys as _cs
mesh = body.data
cols, glows, masks = [], [], []
for v in mesh.vertices:
    stripe = abs(math.sin(math.atan2(v.co.y, v.co.x) * 3 + v.co.z * 2))
    mask = max(0.0, 1.0 - stripe * 3.0) ** 2
    masks.append(mask)
    base = (0.30, 0.22, 0.16)
    core = (0.05, 0.55, 0.10)
    cols += [base[i] * (1 - mask) + core[i] * mask for i in range(3)] + [1.0]
    glows += [0.02 * mask, 0.85 * mask, 0.08 * mask, 1.0]
mesh.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
mesh.color_attributes["Col"].data.foreach_set("color", cols)
mesh.color_attributes.new("vein_glow", 'FLOAT_COLOR', 'POINT')
mesh.color_attributes["vein_glow"].data.foreach_set("color", glows)
mesh.attributes.new("vein_mask", 'FLOAT', 'POINT')
mesh.attributes["vein_mask"].data.foreach_set("value", masks)
baked_mat = bpy.data.materials.new("Body baked [skin]")
baked_mat.use_nodes = True
baked_mat["bf_recipe"] = "skin"
_nt = baked_mat.node_tree
_bsdf = GR._principled(baked_mat)
_col = _nt.nodes.new("ShaderNodeAttribute"); _col.attribute_name = "Col"
_glow = _nt.nodes.new("ShaderNodeAttribute"); _glow.attribute_name = "vein_glow"
_nt.links.new(_col.outputs["Color"], _bsdf.inputs["Base Color"])
_nt.links.new(_glow.outputs["Color"], _bsdf.inputs["Emission Color"])
_bsdf.inputs["Emission Strength"].default_value = 1.4
body.data.materials[0] = baked_mat

# Ground (untagged on purpose: must never be themed), camera, lights.
bpy.ops.mesh.primitive_circle_add(radius=3.2, location=(0, 0, 0.01),
                                  fill_type="NGON", vertices=40)
ground = bpy.context.active_object
ground.name = "Ground"
gmat = bpy.data.materials.new("GroundMat")
gmat.use_nodes = True
GR._principled(gmat).inputs["Base Color"].default_value = (0.16, 0.16, 0.17, 1)
ground.data.materials.append(gmat)

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (2.6, -6.4, 2.6)
cam.rotation_euler = (math.radians(78), 0, math.radians(22))
scene.camera = cam
for name, loc, energy, size in (("Key", (4, -4, 6), 900, 4),
                                ("Fill", (-5, -2, 3), 300, 5)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.shape, ld.size = energy, "DISK", size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (math.radians(55), 0, math.radians(35 if name == "Key" else -60))
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6

# --- assertions --------------------------------------------------------------
by_role, notes = GR.scan_scene(bpy.context)
check(sorted(by_role) == sorted(START),
      f"scan finds all 17 roles (got {sorted(by_role)})")
check(not notes, f"no scan conflicts (got {notes})")
feels, _fnotes = GR.scan_feels(bpy.context)
check(sorted(feels) == sorted(GR.FEEL_ORDER) and len(GR.FEEL_ORDER) == 13,
      f"scan groups into all 13 feels (got {sorted(feels)})")
check(all(sorted(GR.GENRES[g]["feels"]) == sorted(GR.FEEL_ORDER)
          for g in GR.GENRE_ORDER),
      "every genre carries ranges for all 13 feels")
check(GR._resolve_tag("ouchy") == ("thorn", "pokey")
      and GR._resolve_tag("glossy-hard") == ("carapace", "glossy"),
      "ouchy/glossy-hard aliases resolve canonical")
check(GR.ROLE_TO_FEEL["resin"] == "glorpy"
      and GR.ROLE_TO_FEEL["petal"] == "soft"
      and GR._resolve_tag("chewy") == ("vine", "sinewy")
      and GR._resolve_tag("fuzzy")[1] == "soft",
      "roles + feel aliases resolve to feels")
check(GR.theme_for("horror", 42) == GR.theme_for("horror", 42),
      "theme_for deterministic for same genre+seed")
check(GR.theme_for("horror", 42) != GR.theme_for("horror", 43),
      "different seed gives different theme")
check(GR.parse_seed_text("horror-48151623") == ("horror", 48151623),
      "seed text parses with genre")
check(GR.parse_seed_text("777001") == (None, 777001),
      "seed text parses bare number")
check(GR.parse_seed_text("banana") is None, "junk seed text rejected")

originals = {r: GR._read_values(MATS[r]) for r in MATS}
props.lock_soft = True
bpy.ops.genre_reroll.genre(genre="horror")          # fresh seed, petal locked
check(all(GR._read_values(MATS[r]) == originals[r]
          for r in ("petal", "leaf", "moss")),
      "locked soft feel (petal+leaf+moss) untouched by Horror apply")
check(GR._read_values(MATS["carapace"]) != originals["carapace"],
      "unlocked carapace changed by Horror apply")
check("linked input" in props.status,
      f"linked Base Color skipped + reported ({props.status})")
props.lock_soft = False

bpy.ops.genre_reroll.restore()
check(all(GR._read_values(MATS[r]) == originals[r] for r in MATS),
      "Restore Original returns every role to exact starting values")

# --- baked attribute recolor: vein green -> Horror hot, exact restore ---
def attr_list(name):
    return list(GR._attr_array(mesh.color_attributes[name]))
orig_col, orig_glow = attr_list("Col"), attr_list("vein_glow")
# pick a horror seed whose glow hue is far from baked green (~0.36)
seed_hot = next(sd for sd in range(1, 500)
                if abs((GR.theme_for("horror", sd)["feels"]["glow"]["hue"]
                        - 0.36 + 0.5) % 1 - 0.5) > 0.22)
props.seed_text = f"horror-{seed_hot}"
bpy.ops.genre_reroll.apply_seed()
hot_glow = attr_list("vein_glow")
def mean_hue(arr, mask_min=0.25):
    hs = []
    for i, m in enumerate(masks):
        if m > mask_min:
            h, sv, v = _cs.rgb_to_hsv(arr[i*4], arr[i*4+1], arr[i*4+2])
            if sv > 0.3 and v > 0.1:
                hs.append(h)
    return sum(hs) / len(hs)
check(abs((mean_hue(hot_glow) - 0.36 + 0.5) % 1 - 0.5) > 0.15,
      f"baked vein_glow hue moved off green in Horror "
      f"(mean hue {mean_hue(hot_glow):.2f}, seed {seed_hot})")
check("baked attribute" in props.status,
      f"status reports attribute recolor ({props.status})")
hot_col = attr_list("Col")
# idempotent: pretty in between, horror again == horror first time
props.seed_text = "pretty-111"; bpy.ops.genre_reroll.apply_seed()
props.seed_text = f"horror-{seed_hot}"; bpy.ops.genre_reroll.apply_seed()
check(attr_list("vein_glow") == hot_glow and attr_list("Col") == hot_col,
      "recolor from snapshot: genre switches never compound")
bpy.ops.genre_reroll.restore()
check(attr_list("Col") == orig_col and attr_list("vein_glow") == orig_glow,
      "Restore returns baked attributes exactly")

# --- genre JSON folder: sample write, override, bad JSON ignored ---
import json as _json, tempfile
tmp = tempfile.mkdtemp(prefix="genre-json-")
paths = GR.write_sample_genres(tmp)
check(len(paths) == 3 and all(os.path.isfile(p) for p in paths),
      "sample genre JSONs written")
with open(os.path.join(tmp, "genre-horror.json")) as fh:
    horror_json = _json.load(fh)
horror_json["feels"]["glow"]["sat"] = [0.11, 0.12]
horror_json["feels"]["bogus"] = {"sat": [0, 1]}
with open(os.path.join(tmp, "genre-horror.json"), "w") as fh:
    _json.dump(horror_json, fh)
with open(os.path.join(tmp, "genre-pretty.json"), "w") as fh:
    fh.write("{not json")
props.genre_folder = tmp
defs, sources, errors = GR.load_genre_defs(bpy.context)
check(sources["horror"].endswith("genre-horror.json")
      and defs["horror"]["feels"]["glow"]["sat"] == (0.11, 0.12),
      "folder genre JSON overrides embedded ranges")
check(sources["pretty"] == "embedded" and errors,
      f"bad genre JSON reported + embedded fallback ({errors[:1]})")
props.genre_folder = ""

# History: pretty-111 -> horror-222 (reroll keeps genre) -> back -> forward.
props.seed_text = "pretty-111"
bpy.ops.genre_reroll.apply_seed()
props.genre = "horror"
bpy.ops.genre_reroll.reroll(seed=222)
check((props.genre, props.seed) == ("horror", 222), "reroll applies seed 222")
bpy.ops.genre_reroll.history(delta=-1)
check((props.genre, props.seed) == ("pretty", 111),
      f"history back -> pretty-111 (got {props.genre}-{props.seed})")
bpy.ops.genre_reroll.history(delta=1)
check((props.genre, props.seed) == ("horror", 222),
      "history forward -> horror-222")
check(scene.get(GR.K_SEED) == 222 and scene.get(GR.K_GENRE) == "horror",
      "seed + genre stored on scene")
bpy.ops.genre_reroll.copy_seed()
# Headless Blender has no OS clipboard (setter is a no-op); in the GUI
# this lands on the real clipboard. Either way the copyable text must
# be sitting in the seed box.
check(props.seed_text == "horror-222"
      and (bpy.app.background
           or bpy.context.window_manager.clipboard == "horror-222"),
      "copy seed: seed text copyable (clipboard verified in GUI only)")

# Genre character, numerically: Horror darker+desaturated body, hotter
# glow than Pretty at the same seed; Grotesque most saturated.
def mean(theme, key, roles):
    return sum(theme["feels"][r][key] for r in roles) / len(roles)
body = ["soft", "glossy", "glorpy", "barky", "sinewy"]
tp, th, tg = (GR.theme_for(g, 48151623) for g in GR.GENRE_ORDER)
check(mean(th, "val", body) < mean(tp, "val", body),
      "Horror body darker than Pretty (same seed)")
check(mean(th, "sat", body) < mean(tp, "sat", body) < mean(tg, "sat", body),
      "saturation order Horror < Pretty < Grotesque (same seed)")
check(th["feels"]["glow"]["emission_strength"] > tp["feels"]["glow"]["emission_strength"],
      "Horror vein glow stronger than Pretty")

# --- v0.3 tagged-object counting: unused / name-only / material-only /
# reference excluded, undefined components heuristic + listed ----------
check(GR.bl_info["version"] == (0, 4, 0), "genre version 0.4.0")
tagged_before = [o for o in scene.objects
                 if o.get("bf_component") or o.get("bf_feel")
                 or o.get("bf_recipe")]
feels_before, _ = GR.scan_feels(bpy.context)
check(sum(e["objects"] for e in feels_before.values())
      == len(tagged_before),
      f"scan_feels objects = tagged objects "
      f"({sum(e['objects'] for e in feels_before.values())} vs "
      f"{len(tagged_before)}), not just baked")


def stray_mat(name, role, color=(0.9, 0.1, 0.9)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m["bf_recipe"] = role          # material tag: must not count alone
    GR._principled(m).inputs["Base Color"].default_value = (*color, 1)
    m.diffuse_color = (*color, 1)
    return m


def stray_cube(name, mat, loc=(20, 20, 20)):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    o.hide_render = True
    return o


unused_mat = stray_mat("UnusedTagged [vein]", "vein")       # no object
name_only_mat = stray_mat("NameOnlyMat [petal]", "petal")
name_only = stray_cube("Sneaky [petal]", name_only_mat)     # name tag only
untagged_mat = stray_mat("UntaggedObjMat [bone]", "bone")
untagged_obj = stray_cube("PlainCube", untagged_mat, (22, 20, 20))
# baked attribute on the untagged object: must never recolor/snapshot
untagged_obj.data.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
untagged_col = [0.2, 0.4, 0.6, 1.0] * len(untagged_obj.data.vertices)
untagged_obj.data.color_attributes["Col"].data.foreach_set(
    "color", untagged_col)
ref_mats = []
for comp in ("human", "grid", "reference"):
    m = stray_mat(f"RefMat {comp}", "reference", (0.3, 0.3, 0.3))
    o = stray_cube(f"Ref {comp}", m, (24, 20, 20))
    o["bf_component"] = comp
    o["bf_feel"] = "hard"
    o["bf_recipe"] = "reference"
    ref_mats.append(m)
root_empty = bpy.data.objects.new("RootEmpty", None)
scene.collection.objects.link(root_empty)
root_empty["bf_component"] = "root_empty"
root_empty["bf_feel"] = "hard"
root_empty["bf_recipe"] = "reference"
# undefined component: frame (carapace recipe -> glossy heuristic)
frame_mat = stray_mat("FrameMat", "carapace", (0.16, 0.10, 0.07))
frame_obj = stray_cube("FrameThing", frame_mat, (26, 20, 20))
frame_obj["bf_component"] = "frame"
frame_obj["bf_feel"] = "glossy"
frame_obj["bf_recipe"] = "carapace"
# undefined with no recipe/feel help: keyword heuristic (blob -> glorpy)
blob_mat = stray_mat("BlobMat", "wibble", (0.5, 0.2, 0.5))
blob_obj = stray_cube("WibbleThing", blob_mat, (28, 20, 20))
blob_obj["bf_component"] = "wibbleblob"

feels_after, scan_notes = GR.scan_feels(bpy.context)
check(sum(e["objects"] for e in feels_after.values())
      == len(tagged_before) + 2,
      "only the 2 new tagged objects count; name/material-only, "
      "unused and reference objects excluded")
check(GR.undefined_components(bpy.context)
      == {"frame": "glossy", "wibbleblob": "glorpy"},
      f"undefined components listed with heuristic feels "
      f"({GR.undefined_components(bpy.context)})")
check(any("undefined component 'frame'" in n for n in scan_notes),
      "undefined components in scan notes")
by_role_after, _ = GR.scan_scene(bpy.context)
themed_mats = {m.name for ms in by_role_after.values() for m in ms}
check(not ({unused_mat.name, name_only_mat.name, untagged_mat.name}
           & themed_mats)
      and not ({m.name for m in ref_mats} & themed_mats),
      "unused / untagged-object / reference materials not themed")
check(frame_mat.name in themed_mats and blob_mat.name in themed_mats,
      "undefined-component materials ARE themed (via tagged objects)")

stray_before = {m.name: GR._read_values(m) for m in
                [unused_mat, name_only_mat, untagged_mat, frame_mat, blob_mat] + ref_mats}
props.seed_text = "horror-48151623"
bpy.ops.genre_reroll.apply_seed()
check(all(GR._read_values(m) == stray_before[m.name] for m in
          [unused_mat, name_only_mat, untagged_mat] + ref_mats),
      "Horror apply leaves unused/untagged/reference materials exact")
check(GR._read_values(frame_mat) != stray_before.get(frame_mat.name)
      and "undefined component 'frame'" in props.status,
      f"frame themed + undefined listed in status ({props.status})")
check(all(abs(a - b) < 1e-6 for a, b in zip(
          GR._attr_array(untagged_obj.data.color_attributes["Col"]),
          untagged_col))
      and untagged_obj.data.color_attributes.get("bf_orig_Col") is None,
      "baked attribute on untagged object untouched, no snapshot")
# horror floor: soft/hard value ranges + attr_val lowered, glow hot,
# embedded == shipped genre-horror.json
horror = GR.GENRES["horror"]["feels"]
check(horror["soft"]["val"][1] <= 0.20 and horror["hard"]["val"][1] <= 0.32
      and horror["soft"]["attr_val"] < 0.7
      and horror["hard"]["attr_val"] < 0.85
      and horror["glow"]["val"] == (0.70, 1.00)
      and horror["glow"]["attr_val"] == 1.30,
      "Horror value floor lowered (soft/hard), glow stays hot")
with open(os.path.join(HERE, "..", "..", "samples", "genres", "genre-horror.json")) as fh:
    shipped = _json.load(fh)
check(all(list(horror[f]["val"]) == shipped["feels"][f]["val"]
          and horror[f]["attr_val"] == shipped["feels"][f]["attr_val"]
          for f in GR.FEEL_ORDER),
      "embedded Horror == samples/genres/genre-horror.json (val/attr_val)")
bpy.ops.genre_reroll.restore()
for o in (name_only, untagged_obj, frame_obj, blob_obj, root_empty):
    bpy.data.objects.remove(o, do_unlink=True)
for o in [o for o in list(scene.objects) if o.name.startswith("Ref ")]:
    bpy.data.objects.remove(o, do_unlink=True)


# --- proof renders: 3 genres at one seed + 2 rerolls -------------------------
bpy.ops.genre_reroll.restore()
if GR.K_HISTORY in scene:
    del scene[GR.K_HISTORY]
props.seed = 0
scene.render.resolution_x = scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
# EEVEE aborts headless on this VM (no libEGL.so.1 -- verified, exit
# 134, not a catchable exception), so the proof renders on Cycles CPU.
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.device = "CPU"
scene.cycles.use_denoising = True
print(f"Render engine: {scene.render.engine}")
out_dir = os.path.join(HERE, "renders")
os.makedirs(out_dir, exist_ok=True)


def render(name):
    scene.render.filepath = os.path.join(out_dir, name)
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {name}  status: {props.status}")


SEED_A, SEED_B = 48151623, 777001
props.seed_text = f"pretty-{SEED_A}"
bpy.ops.genre_reroll.apply_seed()
render("01-pretty-seedA.png")
bpy.ops.genre_reroll.genre(genre="horror")     # same seed, new genre
render("02-horror-seedA.png")
bpy.ops.genre_reroll.genre(genre="grotesque")
render("03-grotesque-seedA.png")
bpy.ops.genre_reroll.genre(genre="pretty")
bpy.ops.genre_reroll.reroll(seed=SEED_B)       # reroll #1
render("04-pretty-seedB-reroll.png")
bpy.ops.genre_reroll.genre(genre="horror")     # seed B in horror...
bpy.ops.genre_reroll.reroll(seed=SEED_B + 1)   # reroll #2
render("05-horror-reroll.png")

for name in sorted(n for n in os.listdir(out_dir) if n.endswith(".png")):
    check(os.path.getsize(os.path.join(out_dir, name)) > 10000,
          f"render {name} written ({os.path.getsize(os.path.join(out_dir, name))} bytes)")

print(f"\n{'ALL CHECKS PASSED' if not FAILURES else 'FAILURES: ' + str(FAILURES)}")
sys.exit(1 if FAILURES else 0)
