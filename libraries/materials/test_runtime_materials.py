# test_runtime_materials.py -- headless test for runtime BioForge materials.
# Run:
#   BLENDER_USER_SCRIPTS=/tmp/bf-test-scripts \
#   ~/workspace/tools/blender-4.2/blender -b --factory-startup \
#     --python-exit-code 1 --python test_runtime_materials.py
# Installs a throwaway addon (bf_test_addon) using the exact retrofit
# pattern, then tests: embedded fallback (missing/empty folder), home
# folder override, preference folder beating home, JSON edit picked up
# on build-scan, new folder-only recipe, bad JSON, smart present-only
# accordion, folder-removal revert, shipped sample folder.
import json
import os
import pathlib
import shutil
import sys
import tempfile
import time

import addon_utils
import importlib
import bpy

HERE = pathlib.Path(__file__).parent
TMP = pathlib.Path(tempfile.mkdtemp(prefix="bf-materials-test-"))
HOME_DIR = TMP / "home-materials"; HOME_DIR.mkdir()
PREF_DIR = TMP / "pref-materials"; PREF_DIR.mkdir()
EMPTY_DIR = TMP / "empty"; EMPTY_DIR.mkdir()

ADDON_SRC = '''
import sys
sys.path.insert(0, {lib_dir!r})
from bioforge_materials import *  # noqa: F401,F403  (embedded copy in real addons)
import bpy

bl_info = {{"name": "BF Test", "version": (1, 0), "blender": (4, 2, 0),
            "category": "Object"}}
BF_OWNER = "bf_test"

def _mat_update(self, context):
    bf_refresh_materials(self, BF_OWNER)

class BFTestProps(bpy.types.PropertyGroup):
    __annotations__ = {{**bf_material_annotations(update=_mat_update)}}

class BFTestPreferences(bpy.types.AddonPreferences):
    bl_idname = __name__
    __annotations__ = {{**bf_preference_annotations()}}
    def draw(self, context):
        bf_draw_preferences(self.layout, self)

CLASSES = (BFTestProps, BFTestPreferences,
           bf_make_reload_operator(BF_OWNER, "bf_test_props"))

def register():
    bf_configure(owner=BF_OWNER, module=__name__, scene_attr="bf_test_props")
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.bf_test_props = bpy.props.PointerProperty(type=BFTestProps)

def unregister():
    del bpy.types.Scene.bf_test_props
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
'''


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        raise AssertionError(msg)


def write_json(folder, name, data):
    p = folder / name
    p.write_text(json.dumps(data))
    future = time.time() + 10          # beat mtime granularity
    os.utime(p, (future, future))
    return p


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def rough(mat):
    return bsdf(mat).inputs["Roughness"].default_value


def base_color(mat):
    return tuple(bsdf(mat).inputs["Base Color"].default_value[:3])


class FakeLayout:
    """Records what bf_draw_materials would draw."""
    def __init__(self, record=None):
        self.record = record if record is not None else []
    def box(self): return FakeLayout(self.record)
    def row(self, align=False): return FakeLayout(self.record)
    def label(self, text="", icon="NONE"): self.record.append(("label", text))
    def prop(self, obj, name, text=None, slider=False):
        self.record.append(("prop", name))
    def operator(self, idname, icon="NONE"):
        self.record.append(("operator", idname))


def main():
    addons_dir = pathlib.Path(bpy.utils.user_resource(
        "SCRIPTS", path="addons", create=True))
    addon_file = addons_dir / "bf_test_addon.py"
    addon_file.write_text(ADDON_SRC.format(lib_dir=str(HERE)))
    if str(addons_dir) not in sys.path:  # dir may be new this run
        sys.path.insert(0, str(addons_dir))
    importlib.invalidate_caches()  # new file in addons dir
    addon_utils.modules_refresh()
    bpy.ops.preferences.addon_enable(module="bf_test_addon")
    import bf_test_addon as A

    props = bpy.context.scene.bf_test_props
    prefs = bpy.context.preferences.addons["bf_test_addon"].preferences

    # -- registration pattern -------------------------------------------
    rna = prefs.bl_rna.properties["materials_folder"]
    check(rna.subtype == "DIR_PATH", "preference folder picker is DIR_PATH")
    check(all(hasattr(props, f"mat_{r}_gloss") for r in A.BF_RECIPES),
          "dials pre-registered for all 17 embedded recipes")
    check(not hasattr(props, "mat_glowcap_gloss"),
          "folder-only recipe has no dials (documented limit)")

    # -- feel coverage: all 13 canonical feels map end to end ----------
    check(len(A.BF_FEELS) == 13
          and set(A.BF_FEEL_BY_RECIPE.values()) == set(A.BF_FEELS),
          "13 canonical feels, every feel has a recipe")
    check(A.bf_feel_for("slick_skin") == "slippery"
          and A.bf_feel_for("sap") == "sticky"
          and A.bf_feel_for("husk") == "crunchy"
          and A.bf_feel_for("thorn") == "pokey"
          and A.bf_feel_for("rot") == "stinky"
          and A.bf_feel_for("nectar") == "drippy",
          "six latecomer recipes map to their feels")
    check(A.bf_feel_for(component="ouchy") == "pokey"
          and A.bf_feel_for(component="glossy-hard") == "glossy"
          and A.bf_feel_for(component="sap_drip") == "drippy"
          and A.bf_feel_for(component="snail_body") == "slippery",
          "aliases normalize (ouchy/glossy-hard) + components resolve")

    # -- fallback: missing pref folder + empty home folder --------------
    A.bf_set_home_materials_folder(str(EMPTY_DIR))
    prefs.materials_folder = str(TMP / "does-not-exist")
    A.bf_scan_recipes(props, A.BF_OWNER, force=True)
    check(A.bf_recipe_source("carapace") == "embedded",
          "missing/empty folders -> embedded fallback")
    check(abs(props.mat_carapace_gloss - 0.85) < 1e-6,
          "embedded gloss dial untouched")
    mat = A.bf_make_material("TestShell", "carapace", props, owner=A.BF_OWNER)
    check(abs(rough(mat) - (1 - 0.85 * 0.97)) < 1e-4,
          "embedded material roughness from recipe")

    # -- home folder override via Reload operator ------------------------
    prefs.materials_folder = ""
    A.bf_set_home_materials_folder(str(HOME_DIR))
    write_json(HOME_DIR, "carapace.json",
               {"label": "Carapace (home)", "color": [1, 0, 0], "gloss": 0.2})
    bpy.ops.bf_test.reload_materials()
    check(A.bf_recipe_source("carapace").startswith("home:"),
          "home folder recipe loaded")
    check(abs(props.mat_carapace_gloss - 0.2) < 1e-6,
          "home JSON gloss pushed into dial")
    check(abs(rough(mat) - (1 - 0.2 * 0.97)) < 1e-4
          and base_color(mat) == (1.0, 0.0, 0.0),
          "live material updated by reload (roughness + colour)")

    # -- preference folder beats home; picker update callback pushes ----
    write_json(PREF_DIR, "carapace.json",
               {"label": "Carapace (pref)", "color": [0, 0, 1], "gloss": 0.95})
    prefs.materials_folder = str(PREF_DIR)   # fires _bf_folder_pref_update
    check(A.bf_recipe_source("carapace").startswith("preference:"),
          "preference folder beats home folder")
    check(abs(props.mat_carapace_gloss - 0.95) < 1e-6
          and base_color(mat) == (0.0, 0.0, 1.0),
          "picker change pushed JSON into dial + material")

    # -- JSON edit picked up on build scan (no reload click) -------------
    write_json(PREF_DIR, "carapace.json",
               {"label": "Carapace (pref)", "color": [0, 1, 0], "gloss": 0.5})
    A.bf_make_material("TestShell", "carapace", props, owner=A.BF_OWNER)
    check(abs(props.mat_carapace_gloss - 0.5) < 1e-6
          and base_color(mat) == (0.0, 1.0, 0.0),
          "edited JSON picked up by build-time auto-scan")

    # -- new folder-only recipe appears + applies ------------------------
    write_json(PREF_DIR, "glowcap.json",
               {"label": "Glowcap", "color": [0.2, 0.55, 0.45], "gloss": 0.5,
                "emission": [0.2, 0.9, 0.7], "emission_strength": 0.8})
    A.bf_scan_recipes(props, A.BF_OWNER)
    check("glowcap" in A.bf_recipe_names(), "new recipe appears from folder")
    gmat = A.bf_make_material("TestGlow", "glowcap", props, owner=A.BF_OWNER)
    check(abs(bsdf(gmat).inputs["Emission Strength"].default_value - 0.8) < 1e-6,
          "new recipe material applies emission from JSON")

    # -- bad JSON skipped, rest still loads ------------------------------
    (PREF_DIR / "broken.json").write_text("{not json")
    A.bf_scan_recipes(props, A.BF_OWNER, force=True)
    check(any("broken.json" in e for e in A.bf_recipe_errors()),
          "bad JSON reported in errors")
    check(A.bf_get_recipe("carapace")["gloss"] == 0.5,
          "good recipes still load beside bad JSON")
    (PREF_DIR / "broken.json").unlink()

    # -- smart present-only accordion ------------------------------------
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.ops.mesh.primitive_cube_add()
    shell = bpy.context.object; shell.name = "Shell"
    A.bf_attach_material(shell, "carapace", props, owner=A.BF_OWNER)
    check(shell.get("bf_material") == "carapace", "bf_attach_material tags object")
    bpy.ops.mesh.primitive_uv_sphere_add()
    cap = bpy.context.object; cap.name = "Cap [moss]"
    cap.data.materials.append(bpy.data.materials.new("CapMat"))
    bpy.ops.mesh.primitive_cube_add()
    other = bpy.context.object; other.name = "OtherAddonThing"
    bone = A.bf_make_material("OtherBone", "bone", props, owner="other_addon")
    other.data.materials.append(bone)
    present = A.bf_present_recipes(bpy.context, A.BF_OWNER)
    check(present == ["carapace", "moss"],
          f"present scan = tagged + name-tag only, owner-filtered (got {present})")
    fake = FakeLayout()
    A.bf_draw_materials(fake, props, owner=A.BF_OWNER, context=bpy.context)
    labels = " | ".join(t for kind, t in fake.record if kind == "label")
    drawn_props = [n for kind, n in fake.record if kind == "prop"]
    check("Carapace" in labels and "Moss" in labels
          and "Bark" not in labels and "Bone" not in labels,
          "accordion shows only present components")
    check("materials_folder" in drawn_props
          and ("operator", "bf_test.reload_materials") in fake.record,
          "accordion has folder picker + reload button")
    props.bf_show_all_materials = True
    fake = FakeLayout()
    A.bf_draw_materials(fake, props, owner=A.BF_OWNER, context=bpy.context)
    labels = " | ".join(t for kind, t in fake.record if kind == "label")
    check("Bark" in labels and "Glowcap" in labels,
          "Show all reveals every recipe incl. folder-only")
    props.bf_show_all_materials = False
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    fake = FakeLayout()
    A.bf_draw_materials(fake, props, owner=A.BF_OWNER, context=bpy.context)
    labels = " | ".join(t for kind, t in fake.record if kind == "label")
    check("Bark" in labels, "nothing tagged (pre-build) shows all recipes")

    # -- folder removal reverts untouched dials to embedded --------------
    prefs.materials_folder = ""
    A.bf_set_home_materials_folder(str(EMPTY_DIR))
    A.bf_scan_recipes(props, A.BF_OWNER, force=True)
    check(A.bf_recipe_source("carapace") == "embedded"
          and abs(props.mat_carapace_gloss - 0.85) < 1e-6
          and "glowcap" not in A.bf_recipe_names(),
          "removing folder reverts to embedded fallback")

    # -- shipped sample folder loads --------------------------------------
    prefs.materials_folder = str(HERE.parent.parent / "samples" / "materials")
    A.bf_scan_recipes(props, A.BF_OWNER, force=True)
    check(A.bf_get_recipe("carapace")["gloss"] == 0.92
          and "glowcap" in A.bf_recipe_names()
          and not A.bf_recipe_errors(),
          "sample-materials folder loads clean")

    bpy.ops.preferences.addon_disable(module="bf_test_addon")
    addon_file.unlink(missing_ok=True)
    shutil.rmtree(TMP, ignore_errors=True)
    print("ALL PASS: runtime BioForge materials")


main()
