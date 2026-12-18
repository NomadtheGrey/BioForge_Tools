# BioForge Weird Homestead — Blender addon v1.5.3

## Scale references never export (v1.5.3, 2026-12-18)

The 1.7 m human and 1 m grid default OFF and stay render-hidden even
when toggled on for a scale check (`bf_export=False`), so a glTF
export with Visible + Renderable Objects ticked never carries the
sample guy into the .glb.

## Export-safe materials (2026-12-18, Godot white-disc fix)

glTF cannot carry Attribute-node graphs: linked Emission Color exported
as emissiveFactor [1,1,1] (white disc in Godot), Attribute-fed Col as
white base, palette gradients as grey. Now Col rides VertexColor
(COLOR_0 final colour), Emission Color is constant dim vein green, and
the vein mask x pulse drives Emission Strength. Export with Custom
Properties + Vertex Colors on. Regression: libraries/materials/
test_export_materials.py.


Grown building tiles on Adam's 2026-12-17 dimension ruling,
sibling to Weird Iris /
Forge. Install `bioforge-weird-homestead-addon.zip` via
Edit → Preferences → Add-ons → Install, enable **BioForge Weird
Homestead**, then use the **Weird Homestead** tab in the 3D Viewport
sidebar (N). Source: `make_weird_homestead.py` (the zip holds the same
file as `bioforge_weird_homestead.py`).

## Canonical dimensions (Adam pin, 2026-12-17)

| piece | size | datum |
|---|---|---|
| Chitin-glass wall panel | 2.5 x 2.5 m | bottom z=0, story height exactly 2.5 m |
| Iris wall socket panel | 2.5 x 2.5 m | bottom z=0, sill flush with floor datum |
| House iris ring (outer) | 2.30 x 2.46 m | centre z=1.25 m, opening ~1.86 m tall |
| Root floor slab | 2.5 x 2.5 m, 0.1 m thick | top surface z=0 (Godot y=0), bottom z=-0.1 |
| Briar fence | 1 m wide, height slider (default 2.5 m) | bottom z=0 |
| Caulk trim allowance | vine/border trim inside footprint in plan, protrudes ~2-4 cm in depth per face | hides wall/floor, panel/panel, slab/slab seams + corners; socket doorway bottom left clear, sill flush; NOT needed at the iris join (CSG cut + overlap, v1.4) |
| Iris hole (CSG cut) | outer ellipse minus overlap slider (0-4 cm, default 1.5) | hole radii 1.135 x 1.215 m at default; iris tube overlaps the cut edge all round |

People are 1.7-1.8 m, doors ~2 m. One wall panel = one floor slab
edge, so a room is counted in 2.5 m increments both ways. Junctions
are hidden by grown vine/border "3D modeling caulk" trim (Adam,
2026-12-17): **Caulk trim amount/size** sliders in Size & Thickness,
shared by floor/wall/socket so seams match.

## Pieces (piece selector, top of the panel)

- **Root Floor Slab (Inner slab)** — 2.5×2.5 m, 0.1 m thick, top
  flush at z=0, bottom z=-0.1 (dims unchanged v1.5). Roots/moss/wear
  live in the MATERIAL (Adam 2026-12-17): subdivided top skin with
  Col / vein_glow / vein_mask / pulse_phase / floor_rough vertex
  channels — root network distance field from fixed edge anchors
  (roots meet across seams, interiors wander per seed), seeded-noise
  moss patches (no grey discs, no blob geometry), membrane/soil gap
  fill in colour, polished wear path (band + centre, lower
  roughness), vein glow channels. Relief is a few mm
  (**Root relief** slider). Underside is a distinct membrane
  **ceiling** skin (Inner slab = floor above, ceiling below; Outer
  roof is a separate piece) with its own vein glow slider. Caulk
  vine trim + corner knots hide slab seams. Genre Reroll recolours
  Col/vein_glow **pre-bake**; bake captures them into textures.
  **Root Floor panel:** root count/thickness/wander/relief, gap fill
  (moss/membrane/soil/mixed) + amount, vein glow, ceiling vein glow,
  edge overlap, wear path; seed in Seed & Variation.
- **Chitin-Glass Wall** — one 2.5x2.5 m panel: carapace frame
  (posts, rails, segment ridges, bone rivets), translucent bulging
  membrane pane, glowing vein branching on both faces, moss,
  climbing vines, bark corner posts.
  **Chitin-Glass Wall panel:** height/thickness, frame width/gloss
  (gloss mirrors Materials carapace gloss), pane clear (0 frosted →
  1 clear chitin-glass) + tint (mirrors membrane colour) +
  thickness/bulge, vein density/glow/thickness, wall moss/vines,
  corner post toggle/size, mid rail; seed in Seed & Variation.
- **Iris Door (wall included; socket is internal)** — Adam, 2026-12-17:
  the socketed wall and the house iris portal are ONE build unit.
  When the player builds the iris, its socketed wall panel comes
  with it; nobody builds a holed wall on its own. One placement,
  one recipe/cost, dissolve removes the whole unit, collision is
  panel-minus-slit (passage walkable, petals/membrane non-blocking
  when open), one animated tagged GLB (door_open + bf_feel extras),
  genre themes wall+iris together, orientation = panel facing
  (petals both faces, so no wrong-side door), stacking = one 2.5 m
  story panel in a wall run, never a free-standing hole.
  Audit state (2026-12-17): iris outer top is tangent to the panel
  top (centre 1.27 + outer radius 1.23 = 2.50), so the CSG hole
  (top 2.485 at default overlap) leaves a 15 mm radial sliver at
  top centre — verify in geometry; centre-drop vs caulk-knot fix
  is Adam's call, not yet chosen. Aperture (inner ring) is
  1.70 m wide, bottom 0.34 m, top 2.20 m: sill is NOT flush at
  floor datum, the tube bottom (0.04 m) is stepped over; membrane
  slit width unpinned. Collision is owed — this proof is not
  game-ready until panel-minus-slit collision lands in game.
  The piece itself: one 2.5x2.5 m solid wall panel with the
  house iris shape (outer ellipse 2.30x2.46 m, centre 1.25 m)
  CSG-cut out of it (v1.4, Adam 2026-12-17: the v1.3 filler wedges
  showed black/pink seam bits, so no wedges, no collar, no caulk
  at the join — the iris pops into the wall). The cut hole is
  smaller than the iris tube's outside by the **Iris overlap into
  wall (cm)** slider (0–4, default 1.5), so the tube overlaps the
  cut edge all round; passage stays open, sill flush with the
  floor datum. Grown carapace ribs + glow veins ride both panel
  faces, hole rim → frame. **Iris Wall Socket panel:** iris
  overlap, width/height, ribs around iris, rib size, wall fill
  style (membrane wall / bark wall — the one panel material;
  membrane matches the side panes and the pane-clear dial
  applies); frame/pane/vein/moss/vine/corner dials shared with
  the wall panel so the socket matches the side walls. **Build
  Tiled Patch** with the socket selected builds the assembly:
  floor patch + socket + one flanking 2.5 m wall panel each side,
  flush. The panel object (`IrisSocket_socket_wall`) and piece
  root carry `iris_hole_rx_m` / `iris_hole_rz_m` /
  `iris_overlap_cm` custom properties as built.
- **Briar Wall / Fence** — 1 m wide gnarled thorn posts + rails, woven
  withies/strands + sweeping diagonals (concept v1, Adam-liked), hooked
  bone thorns, alien leaves, dark berry clusters, green vein threads,
  post moss, optional centre gate gap.
  **Briar Fence panel:** height, withy count, weave tightness, thorn
  density/size/hook, leaf count/shape (pointed/fork/ribbon/fan)/
  palette (verdant/abyssal/ember/ultraviolet/acid/frost), berry
  clusters + glow, sag, post thickness/moss, gate gap toggle.

## Tiling contract

Floor slabs are **exactly 2.5 m**; chitin-glass wall and iris
socket panels are **exactly 2.5 m wide** (height slider defaults
2.5 m, square standard panel); briar fence stays 1 m wide.
Decoration is clamped inside the footprint — cut faces sit flush
on the seam — so panels snap edge-to-edge with no overlap or gap.
Root/strand edge anchors sit at fixed fractions, so roots meet
across seams at any seed; only the interiors wander. The build
origin snaps to whole metres (toggleable). **Build Tiled Patch**
lays a Cols×Rows floor patch with a wall row along the back edge
(2.5 m chitin panels flush, or alternating briar/chitin), or the
socket assembly when the socket piece is selected.

Note: thorn tips and the pane bulge may pass the wall *thickness*
slider; they never pass the panel width or height.

## Sliders (accordion sub-panels)

- **Size & Thickness** — floor thickness, frame/root size, briar
  weave rows.
- **Moss, Vine & Thorn** — shared amounts/sizes.
- **Root Floor / Chitin-Glass Wall / Iris Wall Socket / Briar
  Fence** — per-piece sliders (above).
- **Seed & Variation** — seed + wander amount.
- **Scale Reference** — toggles for the 1.7 m human figure (crown at
  exactly 1.70 m) and the 1 m ground grid. Both are built with every
  build and hidden/shown by the toggles; they are reference only.
- **Materials** — shared BioForge materials v2 (see below).

Live rebuild on slider change is on by default (debounced); a rebuild
replaces the previous homestead build, it does not add to it.

## Object tagging (v1.2 retrofit)

Every generated object — mesh, piece/root empty, scale human, ground
grid — is tagged at build time via the canonical `bf_tag_object`:
`bf_component` (what the part is), `bf_feel` (glorpy/sinewy/barky/
glossy/soft/glow/hard), `bf_recipe` (material recipe), `bf_owner`.
Geometry is merged per recipe, so each mesh carries the meaningful
component that recipe's geometry mostly is in that piece:

| Piece | Components (recipe → component) |
|---|---|
| Root Floor | bark→root (core/skirt), bark→floor_top (skin, barky), membrane→ceiling_membrane (glorpy), vine (caulk) |
| Chitin-Glass | carapace→frame, membrane→pane, vein, resin→berry, bone→peg, bark→post, moss, vine, leaf |
| Iris Socket | carapace→socket_frame, CSG panel→socket_wall (membrane or bark by wall fill style), bark→socket_root, vein, resin→berry, bone→peg, moss, vine, leaf |
| Briar Wall | bark→post, vine→withy, bone→thorn, resin→berry, vein, moss, leaf |
| References | root_empty / human / grid, all `bf_recipe = reference` |

`frame` (and `socket_wall` / `socket_frame` / `socket_root`) has
no defined feel in the canonical library yet, so `bf_feel_for`
assigns from the recipe (socket_wall: glorpy membrane / barky
bark) and records it
in `bf_undefined_components()` (Genre Reroll lists it the same way).
Generated objects also live in a **WeirdHomestead** collection, and
each build ends with the canonical `bf_tag_collection` safety net
over that collection — anything a builder forgot gets tagged instead
of shipping untagged (normally it finds nothing; the test audits
every object). Reference tags keep the human/grid/empties out of
genre theming and the present-only Materials accordion.

## Materials (runtime v2, snap-on from birth)

The shared library (`bioforge-materials/bioforge_materials.py`) is
embedded verbatim between the BIOFORGE MATERIALS sync markers —
`sync_materials.py` now includes this addon, so edit the canonical
file, run sync, rebuild the zip; never edit the embedded copy. Owner /
scene attribute: `weird_homestead`. The Materials accordion shows
Gloss/Colour/Subsurface dials per recipe present in the scene (pieces
are tagged with `bf_tag_object`), plus the materials-folder picker and
**Reload Materials** (`weird_homestead.reload_materials`). Recipe JSON
in the preference folder (or `~/BioForge Materials`) overrides the
embedded recipes; with no folder, the embedded fallback carries the
lean zip alone. The pane's opacity is an alpha tweak on the membrane
material — it is not a recipe field, and material refreshes don't
touch it.

## Test

`test_homestead.py`, headless Blender 4.2: install zip → enable →
build each piece (footprint/full tagging audit incl. empties/human/grid/material asserts) → seed variation
→ human height + toggles → socket assembly → v1.4 CSG socket
(overlap 0/1.5/4 cm hole radii + rim/manifold/no-wedge asserts,
wall fill styles, vein-density dial, slider extremes) → 2×2 patch
seam asserts → folder recipe override + embedded fallback →
disable/re-enable, with Cycles renders (`root-floor.png`,
`chitin-glass.png`, `briar-wall.png`, `iris-socket.png`,
`iris-socket-back.png`, `iris-socket-with-iris.png`,
`iris-socket-with-iris-back.png`, `iris-socket-assembly.png`,
`tiled-patch-human.png`).

## Honest misses / limits

- Geometry is merged low-poly tubes/blobs/boxes per material — no UVs,
  no vertex-colour variation, no bevels; close-ups will look faceted
  (smooth shading only on tubes/blobs/cones/pane).
- The membrane pane's translucency is Principled alpha (pane clear
  slider) + the membrane recipe's transmission; in Eevee it needs
  the usual blend settings to read as glass. Veins are tube geometry
  on both pane faces, not in-material channels.
- Wall height off 2.5 m stretches the same design rather than
  stacking distinct panels.
- Socket panel is a flat CSG-cut slab (recessed a touch inside
  the frame) with grown ribs/veins on both faces — the cut rim is
  clean, but the panel face itself has no bulge or relief beyond
  material noise; membrane style is translucent by the pane-clear
  dial, bark style is the solid read. Socket width/height sliders
  below the iris outer ellipse would clip the ring (defaults are
  the ruling; mins keep it sane).
- The human is a proportions mannequin, not a character; the grid is
  geometry lines, not viewport overlay.
- Rebuild replaces the whole previous build (single or patch) — there
  is no per-tile editing or "keep this tile" yet, and duplicated tiles
  made by hand won't live-update.
- Corner posts exist as a wall/socket toggle; no roof tile or
  window variant yet.
- Folder-only *new* recipe names draw read-only in the accordion (no
  runtime RNA dials) — inherited library limit; overrides of embedded
  names always have sliders.
