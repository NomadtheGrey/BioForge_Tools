# BioForge Weird Homestead — Blender addon v1.3.0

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
| House iris ring (outer) | 2.30 x 2.46 m | centre z=1.27 m, opening ~1.86 m tall |
| Root floor slab | 2.5 x 2.5 m, 0.1 m thick | top surface z=0 (Godot y=0), bottom z=-0.1 |
| Briar fence | 1 m wide, height slider (default 2.5 m) | bottom z=0 |
| Caulk trim allowance | vine/border trim inside footprint in plan, protrudes ~2-4 cm in depth per face | hides wall/floor, panel/panel, slab/slab seams + corners; socket doorway bottom left clear, sill flush |

People are 1.7-1.8 m, doors ~2 m. One wall panel = one floor slab
edge, so a room is counted in 2.5 m increments both ways. Junctions
are hidden by grown vine/border "3D modeling caulk" trim (Adam,
2026-12-17): **Caulk trim amount/size** sliders in Size & Thickness,
shared by floor/wall/socket so seams match.

## Pieces (piece selector, top of the panel)

- **Root Floor Tile** — 1×1 m bark slab (top flush at z=0), dense woven
  root network from fixed edge anchors (concept v1, Adam-liked), green
  vein-lightning in the gaps, moss/membrane/soil gap fill, edge-overlap
  braid, polished worn centre, bone corner pegs, resin droplets.
  **Root Floor panel:** root count/thickness/wander, gap fill
  (moss/membrane/soil/mixed) + amount, vein glow, edge overlap, wear;
  seed in Seed & Variation.
- **Chitin-Glass Wall** — one 2.5x2.5 m panel: carapace frame
  (posts, rails, segment ridges, bone rivets), translucent bulging
  membrane pane, glowing vein branching on both faces, moss,
  climbing vines, bark corner posts.
  **Chitin-Glass Wall panel:** height/thickness, frame width/gloss
  (gloss mirrors Materials carapace gloss), pane clear (0 frosted →
  1 clear chitin-glass) + tint (mirrors membrane colour) +
  thickness/bulge, vein density/glow/thickness, wall moss/vines,
  corner post toggle/size, mid rail; seed in Seed & Variation.
- **Iris Wall Socket** — one 2.5x2.5 m panel around the house iris
  ring (outer ellipse 2.30x2.46 m, centre 1.27 m): membrane/bark
  filler wedges run ring → square edge with carapace ribs and a
  collar overlapping the iris tube, so the door sits in a wall
  with no gap; passage stays open, bottom rail is a step-over
  threshold. **Iris Wall Socket panel:** width/height, filler
  segments, filler style (mixed/membrane/bark), rib/collar size;
  frame/pane/vein/moss/vine/corner dials shared with the wall panel
  so the socket matches the side walls. **Build Tiled Patch** with
  the socket selected builds the assembly: floor patch + socket +
  one flanking 2.5 m wall panel each side, flush.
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
| Root Floor | bark→root, moss, vine, leaf, carapace→shell_plate, membrane, vein, bone→peg, resin→berry |
| Chitin-Glass | carapace→frame, membrane→pane, vein, resin→berry, bone→peg, bark→post, moss, vine, leaf |
| Iris Socket | carapace→socket_frame, membrane→socket_filler, bark→socket_root, vein, resin→berry, bone→peg, moss, vine, leaf |
| Briar Wall | bark→post, vine→withy, bone→thorn, resin→berry, vein, moss, leaf |
| References | root_empty / human / grid, all `bf_recipe = reference` |

`frame` has no defined feel in the canonical library yet, so
`bf_feel_for` assigns glossy from its carapace recipe and records it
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
→ human height + toggles → 2×2 patch seam asserts → folder recipe
override + embedded fallback → disable/re-enable, with Cycles renders
(`root-floor.png`, `chitin-glass.png`, `briar-wall.png`,
`iris-socket.png`, `iris-socket-assembly.png`,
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
- Socket filler wedges are flat/bulged segments with radial ribs —
  grown-over read comes from collar + ribs + veins, not a fused
  remesh; close-ups show wedge seams. Socket width/height sliders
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
