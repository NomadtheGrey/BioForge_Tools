# Headless test: install zip -> enable -> build each piece (exact 1 m
# footprint) -> human/grid scale reference + toggles -> 2x2 tiled patch
# -> folder recipe override + embedded fallback -> renders ->
# disable/re-enable.
# ~/workspace/tools/blender-4.2/blender -b --factory-startup -noaudio \
#   --python test_homestead.py
import bpy, os, json, math, shutil
from mathutils import Vector

HERE = os.path.expanduser("~/workspace/blender-proof/homestead/slider-script")
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
z = os.path.join(HERE, "bioforge-weird-homestead-addon.zip")
bpy.ops.preferences.addon_install(filepath=z, overwrite=True)
bpy.ops.preferences.addon_enable(module="bioforge_weird_homestead")
import bioforge_weird_homestead as hs

p = bpy.context.scene.weird_homestead
print("VERSION", hs.bl_info["version"], "materials lib", hs.BF_MATERIALS_VERSION)
assert hs.bl_info["version"] == (1, 5, 3)
assert hs.BF_OWNER == "weird_homestead"
for k in ("piece", "wall_height", "floor_thickness", "wall_thickness",
          "member_size", "moss_amount", "vine_amount", "thorn_amount",
          "seed", "variation", "show_human", "show_grid",
          "tile_cols", "tile_rows", "snap_to_grid",
          "floor_root_count", "floor_root_thickness", "floor_root_wander",
          "floor_gap_fill", "floor_gap_amount", "floor_vein_glow",
          "floor_edge_overlap", "floor_wear", "floor_root_relief", "floor_ceiling_glow",
          "fence_withy_count", "fence_weave_tightness",
          "fence_thorn_density", "fence_thorn_hook", "fence_leaf_count",
          "fence_leaf_shape", "fence_leaf_palette", "fence_berry_count",
          "fence_berry_glow", "fence_sag", "fence_post_thickness",
          "fence_post_moss", "fence_gate_gap",
          "wall_frame_width", "wall_frame_gloss", "pane_clear",
          "pane_tint", "wall_vein_density", "wall_vein_glow",
          "wall_vein_thickness", "wall_moss_amount",
          "wall_vine_amount", "wall_corner_post", "wall_corner_size",
          "socket_width", "socket_height", "socket_segments",
          "socket_filler", "socket_rib_size", "socket_overlap_cm"):
    assert hasattr(p, k), k
for r in hs.RECIPES_USED:  # material dials for every recipe used
    for suffix in ("gloss", "color", "subsurface"):
        assert hasattr(p, f"mat_{r}_{suffix}"), (r, suffix)
prefs = bpy.context.preferences.addons["bioforge_weird_homestead"].preferences
assert hasattr(prefs, "materials_folder"), "preference folder picker missing"
assert hasattr(bpy.ops.weird_homestead, "reload_materials")
print("PROPS + PREFS + RELOAD OP OK")


def bbox(objects):
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for o in objects:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def piece_objects(piece):
    return [o for o in bpy.data.objects
            if o.get("weird_homestead") == piece and o.type == 'MESH']


def audit_tagging(label):
    """v1.2: EVERY generated object (mesh + empty + human/grid) is
    tagged bf_component/bf_feel/bf_recipe/bf_owner with a meaningful
    component. Returns {(component, feel, recipe): count}."""
    from collections import Counter
    allowed = set()
    for m in hs.COMPONENT_BY_PIECE_RECIPE.values():
        allowed.update(m.values())
    allowed.update(hs.REFERENCE_COMPONENTS)
    table = Counter()
    objs = [o for o in bpy.data.objects if o.get("weird_homestead")]
    assert objs, label
    for o in objs:
        comp, feel, rec = (o.get("bf_component"), o.get("bf_feel"),
                           o.get("bf_recipe"))
        assert comp in allowed, (label, o.name, comp)
        assert feel in hs.BF_FEELS, (label, o.name, feel)
        assert rec in hs.RECIPES_USED or rec == "reference", \
            (label, o.name, rec)
        assert o.get("bf_owner") == "weird_homestead", o.name
        if comp in hs.REFERENCE_COMPONENTS:
            assert rec == "reference", (label, o.name, comp, rec)
        table[(comp, feel, rec)] += 1
    print("TAGGING", label, "objects", len(objs),
          dict(sorted(table.items())),
          "undefined", hs.bf_undefined_components())
    return table


def setup_render(cam_loc, target, name):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24
    sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = 680
    world = bpy.data.worlds.new("W") if not sc.world else sc.world
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.05, 0.06, 0.05, 1)
    bg.inputs[1].default_value = 0.8
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = cam_loc
    direction = Vector(target) - Vector(cam_loc)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sun_data = bpy.data.lights.new("Sun", 'SUN')
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("Sun", sun_data)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), 0, math.radians(35))
    sc.render.filepath = os.path.join(HERE, name)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)
    for o in (cam, sun):
        bpy.data.objects.remove(o, do_unlink=True)


bpy.context.scene.cursor.location = (0, 0, 0)
p.live_update = False  # deterministic headless builds

# --- each piece: exact footprint, tagging, materials -------------------
expect = {"ROOT_FLOOR": (2.5, 2.5), "CHITIN_GLASS": (2.5, None),
          "BRIAR_WALL": (1.0, None)}
for piece in hs.PIECES:
    p.piece = piece
    bpy.ops.weird_homestead.build()
    bpy.context.view_layer.update()
    objs = piece_objects(piece)
    assert objs, piece
    lo, hi = bbox(objs)
    size = hi - lo
    print(piece, "objects", len(objs), "bbox lo", tuple(round(v, 4) for v in lo),
          "hi", tuple(round(v, 4) for v in hi))
    if piece == "IRIS_SOCKET":
        assert abs(size.x - 2.5) < 1e-4, (piece, size.x)  # one wall panel
        assert abs(hi.z - 2.5) < 1e-4, (piece, hi.z)  # story exact
        assert abs(lo.z + 0.05) < 1e-4   # sill plate below datum, flush top
        # passage open: no filler verts inside the ring opening
        # (r < 1.0 from centre, above the threshold sill)
        inner = [(o.name, tuple(round(c, 3) for c in v.co))
                 for o in objs for v in o.data.vertices
                 if (v.co.x / 1.0) ** 2 + ((v.co.z - 1.27) / 1.08) ** 2 < 1.0
                 and v.co.z > 0.12]
        print("SOCKET inner-opening verts", len(inner), inner[:5])
        assert not inner, inner[:5]
    elif piece == "CHITIN_GLASS":
        assert abs(size.x - 2.5) < 1e-4, (piece, size.x)  # 2.5 m panel
        assert abs(size.z - 2.5) < 1e-4, (piece, size.z)
    elif piece == "ROOT_FLOOR":
        assert abs(size.x - 2.5) < 1e-4, (piece, size.x)      # 2.5 m slab
    else:
        assert abs(size.x - 1.0) < 1e-4, (piece, size.x)      # fence 1 m
    if piece == "ROOT_FLOOR":
        assert abs(size.y - 2.5) < 1e-4, size.y               # 2.5x2.5 m
        assert abs(lo.x + 1.25) < 1e-4 and abs(hi.x - 1.25) < 1e-4
        assert abs(lo.y + 1.25) < 1e-4 and abs(hi.y - 1.25) < 1e-4
        # slab 0.1 m thick, top surface on datum z=0
        assert abs(p.floor_thickness - 0.10) < 1e-6
        assert abs(lo.z + 0.10) < 1e-4, lo.z
    elif piece == "BRIAR_WALL":
        assert abs(size.z - p.wall_height) < 1e-4, (piece, size.z)
        assert abs(lo.z) < 1e-4
    # every mesh tagged for the smart Materials accordion
    for o in objs:
        assert o.get("bf_owner") == "weird_homestead", o.name
        assert o.get("bf_material") in hs.RECIPES_USED, o.name
        mat = o.data.materials[0]
        assert mat.get("bf_owner") == "weird_homestead", mat.name
        assert mat.get("bf_recipe") == o.get("bf_material"), mat.name
    present = hs.bf_present_recipes(bpy.context, owner="weird_homestead")
    print(piece, "present recipes", present)
    assert len(present) >= (3 if piece == "ROOT_FLOOR" else 4), present
    assert all(r in hs.RECIPES_USED for r in present), present
    assert "reference" not in present, present
    table = audit_tagging(piece)
    comps = {c for c, _f, _r in table}
    assert {"root_empty", "human", "grid"} <= comps, comps
    if piece == "ROOT_FLOOR":
        assert {"root", "floor_top", "ceiling_membrane", "vine"} <= comps, comps
        assert not ({"moss", "berry", "leaf", "vein"} & comps), comps  # v1.5: no disc/blob geometry
        top = next(o for o in objs if o.get("bf_component") == "floor_top")
        ceil = next(o for o in objs if o.get("bf_component") == "ceiling_membrane")
        for skin in (top, ceil):
            for attr in ("Col", "vein_glow", "vein_mask", "pulse_phase", "floor_rough"):
                assert attr in skin.data.attributes, (skin.name, attr)
        assert top.get("bf_feel") == "barky" and ceil.get("bf_feel") == "glorpy"
        cz = [v.co.z for v in ceil.data.vertices]
        assert min(cz) > -0.10 and max(cz) < -0.08, (min(cz), max(cz))  # ceiling inside slab band
    elif piece == "CHITIN_GLASS":
        assert {"frame", "pane", "vein", "berry", "peg"} <= comps, comps
        # frame: no defined feel yet -> glossy heuristic, recorded
        assert hs.bf_undefined_components().get("frame") == "glossy"
    elif piece == "IRIS_SOCKET":
        assert {"socket_frame", "socket_wall", "socket_root",
                "vein", "berry", "peg"} <= comps, comps
        assert "socket_filler" not in comps, comps  # v1.4: no wedges
    else:
        assert {"post", "withy", "thorn", "berry", "leaf"} <= comps, comps

# seed variation changes geometry but not the footprint
p.piece = 'ROOT_FLOOR'
bpy.ops.weird_homestead.build()
v1 = [tuple(v.co) for o in piece_objects('ROOT_FLOOR')
      for v in o.data.vertices[:40]]
p.seed += 12345
bpy.ops.weird_homestead.build()
bpy.context.view_layer.update()
v2 = [tuple(v.co) for o in piece_objects('ROOT_FLOOR')
      for v in o.data.vertices[:40]]
assert v1 != v2, "seed change did not change geometry"
def _col_sig():
    o=next(o for o in piece_objects('ROOT_FLOOR') if o.get("bf_component")=="floor_top")
    buf=[0.0]*(len(o.data.vertices)*4); o.data.color_attributes["Col"].data.foreach_get("color",buf)
    return [round(c,4) for c in buf[::997]]
_c2=_col_sig(); p.seed-=12345; bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
assert _col_sig()!=_c2, "seed change did not change floor colours"
p.seed+=12345; bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
lo, hi = bbox(piece_objects('ROOT_FLOOR'))
assert abs((hi - lo).x - 2.5) < 1e-4 and abs((hi - lo).y - 2.5) < 1e-4
print("SEED VARIATION OK (footprint unchanged)")

# --- scale references ----------------------------------------------------
human = bpy.data.objects["ScaleHuman_1.7m_Body"]
lo, hi = bbox([human])
print("HUMAN height", round(hi.z - lo.z, 4), "lo.z", round(lo.z, 4))
assert abs((hi.z - lo.z) - 1.7) < 0.01
grid = bpy.data.objects["ScaleGrid_1m_Lines"]
assert grid.parent["spacing_m"] == 1.0
# v1.5.3: references default OFF + render-hidden ALWAYS (never export)
assert p.show_human is False and p.show_grid is False, "reference defaults must be OFF"
assert human.hide_viewport and human.hide_render
assert grid.hide_viewport and grid.hide_render
assert human["bf_export"] is False and grid["bf_export"] is False
p.show_human = True
assert not human.hide_viewport and human.hide_render, "shown human must stay render-hidden"
p.show_grid = True
assert not grid.hide_viewport and grid.hide_render, "shown grid must stay render-hidden"
p.show_human = False; p.show_grid = False
assert human.hide_viewport and grid.hide_viewport
print("SCALE REFERENCE + TOGGLES OK (default OFF, never exports)")

# --- v1.1 slider variants: floor dials, fence gate/palette/shape --------
p.piece='ROOT_FLOOR'; p.floor_root_count=34; p.floor_gap_fill='MIXED'
p.floor_vein_glow=1.4; p.floor_wear=0.7; p.floor_edge_overlap=1.2
bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
lo,hi=bbox(piece_objects('ROOT_FLOOR')); assert abs((hi-lo).x-2.5)<1e-4 and abs((hi-lo).y-2.5)<1e-4
_top=next(o for o in piece_objects('ROOT_FLOOR') if o.get("bf_component")=="floor_top")
_glow=[0.0]*(len(_top.data.vertices)*4); _top.data.color_attributes["vein_glow"].data.foreach_get("color",_glow)
assert max(_glow[1::4])>0.2, "floor vein glow channel empty"
assert not any(o.get("bf_component")=="moss" for o in piece_objects('ROOT_FLOOR'))
p.piece='BRIAR_WALL'; p.fence_gate_gap=True; p.fence_leaf_shape='FORK'
p.fence_leaf_palette='ULTRAVIOLET'; p.fence_berry_count=10; p.fence_sag=0.7
bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
lo,hi=bbox(piece_objects('BRIAR_WALL')); assert abs((hi-lo).x-1)<1e-4 and abs((hi-lo).z-p.wall_height)<1e-4
# gate: no bark/vine verts in centre opening above ankle height
centre=[v.co.x for o in piece_objects('BRIAR_WALL') for v in o.data.vertices
        if abs(v.co.x)<0.10 and v.co.z>0.25]
print("GATE centre verts above ankle", len(centre))
assert len(centre) < 40, centre
p.fence_gate_gap=False; p.fence_leaf_shape='POINTED'; p.fence_leaf_palette='VERDANT'
p.floor_root_count=34; p.floor_vein_glow=0.55; p.floor_wear=0.45; p.floor_edge_overlap=0.7
p.fence_berry_count=6; p.fence_sag=0.35; p.seed=20261216
print("V1.1 FLOOR+FENCE SLIDERS OK")

# --- v1.3 wall sliders + socket assembly ---------------------------------
p.piece='CHITIN_GLASS'; p.wall_frame_width=1.6; p.pane_clear=0.95
p.wall_vein_density=1.3; p.wall_vein_glow=1.6; p.wall_moss_amount=1.2
p.wall_vine_amount=1.2; p.wall_corner_post=True
p.wall_frame_gloss=0.3
assert abs(p.mat_carapace_gloss - 0.3) < 1e-6, "gloss mirror"
p.pane_tint=(0.2, 0.5, 0.9)
assert all(abs(a-b)<1e-6 for a,b in zip(p.mat_membrane_color,(0.2,0.5,0.9))), "tint mirror"
bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
lo,hi=bbox(piece_objects('CHITIN_GLASS'))
assert abs((hi-lo).x-2.5)<1e-4 and abs((hi-lo).z-2.5)<1e-4
pane_mat=bpy.data.materials["Homestead_membrane [membrane]"]
alpha=pane_mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value
print("PANE alpha at clear=0.95", round(alpha,3))
assert alpha < 0.15, alpha
vein_mat=bpy.data.materials["Homestead_vein [vein]"]
estr=vein_mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value
assert abs(estr - 3.2) < 0.01, estr
# veins on both faces
vein_ys=[v.co.y for o in piece_objects('CHITIN_GLASS')
         if o.get("bf_material")=="vein" for v in o.data.vertices]
assert min(vein_ys) < -0.01 and max(vein_ys) > 0.01, (min(vein_ys), max(vein_ys))
print("V1.3 WALL SLIDERS OK (both-face veins, clear pane, gloss/tint mirrors)")
p.wall_frame_width=1.0; p.pane_clear=0.45; p.wall_vein_density=0.65
p.wall_vein_glow=0.7; p.wall_moss_amount=0.45; p.wall_vine_amount=0.5
p.wall_frame_gloss=0.85; p.pane_tint=(0.45, 0.72, 0.62)
# socket patch assembly: socket + flank stacks flush, floor patch
p.piece='IRIS_SOCKET'; p.tile_rows=3
bpy.ops.weird_homestead.build_patch(); bpy.context.view_layer.update()
sockets=[o for o in bpy.data.objects if o.get("piece")=="IRIS_SOCKET"]
flanks=[o for o in bpy.data.objects if o.get("piece")=="CHITIN_GLASS"]
floors=[o for o in bpy.data.objects if o.get("piece")=="ROOT_FLOOR"]
print("SOCKET PATCH socket",len(sockets),"flank tiles",len(flanks),
      "floor tiles",len(floors))
assert len(sockets)==1 and len(flanks)==2 and len(floors)==9  # 3x3 slabs
lo,hi=bbox(piece_objects('IRIS_SOCKET')+piece_objects('CHITIN_GLASS'))
print("SOCKET PATCH wall bbox x",round(lo.x,3),round(hi.x,3),
      "z",round(lo.z,3),round(hi.z,3))
assert abs(lo.x+3.75)<1e-4 and abs(hi.x-3.75)<1e-4 and abs(hi.z-2.5)<1e-4
audit_tagging("SOCKET_PATCH")
setup_render((5.2,-7.2,3.6),(0,-0.6,1.1),"iris-socket-assembly.png")
print("V1.3 SOCKET ASSEMBLY OK")

# --- v1.4 CSG socket: overlap slider, solid panel, no wedges -------------
# Adam's CSG ruling (2026-12-17): iris shape cut from a solid wall
# panel, overlap slider 0-4 cm default 1.5, no seams/collar/caulk
# at the join. Geometry is checked, not just the slider value.
import bmesh
p.piece='IRIS_SOCKET'
assert abs(p.socket_overlap_cm - 1.5) < 1e-6, p.socket_overlap_cm
for ov in (0.0, 1.5, 4.0):
    p.socket_overlap_cm = ov
    bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
    panels=[o for o in piece_objects('IRIS_SOCKET')
            if o.get("bf_component")=="socket_wall"]
    assert len(panels)==1, [o.name for o in panels]
    panel=panels[0]
    exp_rx, exp_rz = hs.IRIS_OUTER_RX-ov/100.0, hs.IRIS_OUTER_RZ-ov/100.0
    assert hs.LAST_SOCKET_HOLE == (exp_rx, exp_rz, ov/100.0), hs.LAST_SOCKET_HOLE
    assert abs(panel["iris_hole_rx_m"]-exp_rx)<1e-9
    assert abs(panel["iris_overlap_cm"]-ov)<1e-9
    # hole really cut at the labelled radii: rim verts on the
    # ellipse, no panel verts inside it, passage column empty
    norm=[math.hypot(v.co.x/exp_rx,(v.co.z-hs.IRIS_CENTRE_Z)/exp_rz)
          for v in panel.data.vertices]
    rim=sum(1 for n in norm if abs(n-1.0)<0.02)
    assert rim>=24, (ov,rim)
    assert min(norm)>0.98, (ov,min(norm))
    assert not [v.co for v in panel.data.vertices
                if abs(v.co.x)<0.5 and 0.3<v.co.z<2.2]
    # one watertight solid, no wedge/collar/temp geometry left
    bm=bmesh.new(); bm.from_mesh(panel.data)
    bad=[e for e in bm.edges if len(e.link_faces)!=2]; bm.free()
    assert not bad, (ov,len(bad))
    assert not [o for o in bpy.data.objects if "CSG" in o.name]
    assert not [o for o in piece_objects('IRIS_SOCKET')
                if o.get("bf_component")=="socket_filler"]
    # panel dims/datum unchanged at every overlap
    lo,hi=bbox(piece_objects('IRIS_SOCKET'))
    assert abs((hi-lo).x-2.5)<1e-4 and abs(hi.z-2.5)<1e-4, (ov,lo,hi)
    assert abs(lo.z+0.05)<1e-4, (ov,lo.z)  # sill flush below datum
    print("CSG SOCKET overlap",ov,"cm hole rx/rz",round(exp_rx,3),
          round(exp_rz,3),"rim verts",rim,"panel polys",
          len(panel.data.polygons))
# wall fill style chooses the one panel material
for style,recipe in (('MEMBRANE','membrane'),('BARK','bark')):
    p.socket_filler=style; p.socket_overlap_cm=1.5
    bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
    panel=[o for o in piece_objects('IRIS_SOCKET')
           if o.get("bf_component")=="socket_wall"][0]
    assert panel.get("bf_recipe")==recipe, (style,panel.get("bf_recipe"))
    print("CSG SOCKET style",style,"->",panel.name)
p.socket_filler='MEMBRANE'
# veins/moss/vine still work on the solid panel, both faces
bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
objs=piece_objects('IRIS_SOCKET')
vein_ys=[v.co.y for o in objs if o.get("bf_material")=="vein"
         for v in o.data.vertices]
assert vein_ys and min(vein_ys)<-0.01 and max(vein_ys)>0.01, vein_ys[:3]
assert any(o.get("bf_material")=="moss" for o in objs)
assert any(o.get("bf_material")=="vine" for o in objs)
vein_verts=len(vein_ys)
p.wall_vein_density=0.0
bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
assert not [o for o in piece_objects('IRIS_SOCKET')
            if o.get("bf_material")=="vein"], "vein density 0 still veined"
p.wall_vein_density=1.5
bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
more=sum(len(o.data.vertices) for o in piece_objects('IRIS_SOCKET')
         if o.get("bf_material")=="vein")
assert more>vein_verts, (vein_verts,more)
p.wall_vein_density=0.65
print("CSG SOCKET veins both faces, density dial moves count",
      vein_verts,"->",more,"moss+vine present")
# slider extremes build without crashing, footprint holds
for segs,rib,ov in ((8,0.4,0.0),(72,2.2,4.0),(36,1.0,1.5)):
    p.socket_segments=segs; p.socket_rib_size=rib; p.socket_overlap_cm=ov
    bpy.ops.weird_homestead.build(); bpy.context.view_layer.update()
    lo,hi=bbox(piece_objects('IRIS_SOCKET'))
    assert abs((hi-lo).x-2.5)<1e-4 and abs(hi.z-2.5)<1e-4, (segs,rib,ov)
    audit_tagging(f"CSG_EXTREME_{segs}_{rib}_{ov}")
p.socket_segments=36; p.socket_rib_size=1.0; p.socket_overlap_cm=1.5
print("V1.4 CSG SOCKET OK (overlap 0/1.5/4, manifold panel, no wedges)")

# --- renders: each piece, then patch with human --------------------------
for piece, cam, tgt, name in (
        ('ROOT_FLOOR', (3.4, -4.0, 3.2), (0, 0, 0), "root-floor.png"),
        ('CHITIN_GLASS', (3.0, -4.2, 2.2), (0, 0, 1.2), "chitin-glass.png"),
        ('BRIAR_WALL', (2.4, -2.7, 1.5), (0.25, 0, 0.55), "briar-wall.png"),
        ('IRIS_SOCKET', (2.8, -3.8, 2.2), (0, 0, 1.25), "iris-socket.png")):
    p.piece = piece
    p.show_grid = False
    bpy.ops.weird_homestead.build()
    setup_render(cam, tgt, name)
p.show_grid = True
# socket back face + socket with a stand-in iris ring popped in
# (centreline rx 1.0 / rz 1.08, tube 0.15 = outer 1.15/1.23, the
# house iris the hole is cut for): both faces finished, tube
# overlaps the cut edge by the 1.5 cm default, no seam gap.
p.piece='IRIS_SOCKET'; p.show_grid=False
bpy.ops.weird_homestead.build()
setup_render((-2.8, 3.8, 2.2), (0, 0, 1.25), "iris-socket-back.png")
iris_geo=hs.Geo()
iris_pts=[(1.0*math.cos(2*math.pi*i/64), 0,
           hs.IRIS_CENTRE_Z+1.08*math.sin(2*math.pi*i/64))
          for i in range(65)]
iris_geo.tube(iris_pts, [0.15]*65, sides=12)
iris_mesh=bpy.data.meshes.new("TestIrisRing")
iris_mesh.from_pydata([tuple(v) for v in iris_geo.verts], [],
                      iris_geo.faces)
iris_mesh.update()
for poly in iris_mesh.polygons:
    poly.use_smooth=True
iris_obj=bpy.data.objects.new("TestIrisRing", iris_mesh)
bpy.context.scene.collection.objects.link(iris_obj)
iris_mesh.materials.append(
    hs._plain_material("TestIrisRingMat", (0.32, 0.14, 0.38)))
setup_render((2.8, -3.8, 2.2), (0, 0, 1.25), "iris-socket-with-iris.png")
setup_render((-2.8, 3.8, 2.2), (0, 0, 1.25),
             "iris-socket-with-iris-back.png")
bpy.data.objects.remove(iris_obj, do_unlink=True)
bpy.data.meshes.remove(iris_mesh)
p.show_grid=True

# --- 2x2 tiled patch + wall row ------------------------------------------
p.piece = 'CHITIN_GLASS'
p.tile_cols, p.tile_rows = 2, 2
bpy.ops.weird_homestead.build_patch()
bpy.context.view_layer.update()
floors = [o for o in bpy.data.objects if o.name.startswith("WeirdHomestead_RootFloor")]
walls = [o for o in bpy.data.objects
         if o.get("piece") in ("CHITIN_GLASS", "BRIAR_WALL")]
print("PATCH floor tiles", len(floors), "wall tiles", len(walls),
      [o.get("piece") for o in walls])
assert len(floors) == 4 and len(walls) == 2
lo, hi = bbox(piece_objects('ROOT_FLOOR'))
print("PATCH floor bbox", tuple(round(v, 3) for v in lo),
      tuple(round(v, 3) for v in hi))
assert abs((hi - lo).x - 5.0) < 1e-4 and abs((hi - lo).y - 5.0) < 1e-4
# adjacent floor tiles share an exact seam (no gap/overlap)
centers = sorted((o.matrix_world.translation.x, o.matrix_world.translation.y)
                 for o in floors)
assert centers == [(-1.25, -1.25), (-1.25, 1.25), (1.25, -1.25), (1.25, 1.25)], centers
setup_render((5.4, -6.4, 4.2), (0.3, 0.2, 0.4), "tiled-patch-human.png")
audit_tagging("PATCH")
print("TILED PATCH OK")

# --- folder recipe override, then embedded fallback ----------------------
folder = os.path.join(HERE, "_test_materials")
shutil.rmtree(folder, ignore_errors=True)
os.makedirs(folder)
with open(os.path.join(folder, "moss.json"), "w") as f:
    json.dump({"label": "Moss (homestead test override)",
               "color": [0.9, 0.1, 0.8], "gloss": 0.5,
               "subsurface": 0.1}, f)
prefs.materials_folder = folder
bpy.ops.weird_homestead.reload_materials()
print("MOSS SOURCE (folder)", hs.bf_recipe_source("moss"))
assert hs.bf_recipe_source("moss") != "embedded"
bpy.ops.weird_homestead.build_patch()
moss_mat = bpy.data.materials["Homestead_moss [moss]"]
col = tuple(moss_mat.node_tree.nodes["Principled BSDF"]
            .inputs["Base Color"].default_value)[:3]
print("MOSS COLOUR (folder)", tuple(round(c, 3) for c in col),
      "mat source", moss_mat.get("bf_source"))
assert abs(col[0] - 0.9) < 0.02 and abs(col[2] - 0.8) < 0.02, col
# fallback: clear the folder, reload, embedded recipe returns
prefs.materials_folder = ""
hs.bf_set_home_materials_folder(os.path.join(HERE, "_no_such_folder"))
bpy.ops.weird_homestead.reload_materials()
print("MOSS SOURCE (fallback)", hs.bf_recipe_source("moss"))
assert hs.bf_recipe_source("moss") == "embedded"
bpy.ops.weird_homestead.build_patch()
col = tuple(moss_mat.node_tree.nodes["Principled BSDF"]
            .inputs["Base Color"].default_value)[:3]
embedded = hs.BF_EMBEDDED_RECIPES["moss"]["color"]
print("MOSS COLOUR (fallback)", tuple(round(c, 3) for c in col),
      "embedded", embedded)
assert all(abs(a - b) < 0.02 for a, b in zip(col, embedded)), col
hs.bf_set_home_materials_folder(None)
shutil.rmtree(folder, ignore_errors=True)
print("FOLDER RECIPE + FALLBACK OK")

# --- disable / re-enable --------------------------------------------------
bpy.ops.preferences.addon_disable(module="bioforge_weird_homestead")
bpy.ops.preferences.addon_enable(module="bioforge_weird_homestead")
p2 = bpy.context.scene.weird_homestead
p2.live_update = False
bpy.ops.weird_homestead.build()
assert piece_objects(p2.piece)
print("DISABLE/RE-ENABLE OK")
print("ALL HOMESTEAD TESTS PASSED")
