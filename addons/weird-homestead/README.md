# BioForge Weird Homestead — Blender addon v1.2.0

1 m grown building tiles, sibling to Weird Iris / Gauntlet / Overgrowth /
Forge. Install `bioforge-weird-homestead-addon.zip` via
Edit → Preferences → Add-ons → Install, enable **BioForge Weird
Homestead**, then use the **Weird Homestead** tab in the 3D Viewport
sidebar (N). Source: `make_weird_homestead.py` (the zip holds the same
file as `bioforge_weird_homestead.py`).

## Pieces (piece selector, top of the panel)

- **Root Floor Tile** — 1×1 m bark slab (top flush at z=0), dense woven
  root network from fixed edge anchors (concept v1, Adam-liked), green
  vein-lightning in the gaps, moss/membrane/soil gap fill, edge-overlap
  braid, polished worn centre, bone corner pegs, resin droplets.
  **Root Floor panel:** root count/thickness/wander, gap fill
  (moss/membrane/soil/mixed) + amount, vein glow, edge overlap, wear;
  seed in Seed & Variation.
- **Chitin-Glass Wall** — 1 m wide carapace frame (posts, rails,
  segment ridges, bone rivets), translucent bulging membrane pane with
  glowing vein branching and resin tips, moss, a climbing vine.
- **Briar Wall / Fence** — 1 m wide gnarled thorn posts + rails, woven
  withies/strands + sweeping diagonals (concept v1, Adam-liked), hooked
  bone thorns, alien leaves, dark berry clusters, green vein threads,
  post moss, optional centre gate gap.
  **Briar Fence panel:** height, withy count, weave tightness, thorn
  density/size/hook, leaf count/shape (pointed/fork/ribbon/fan)/
  palette (verdant/abyssal/ember/ultraviolet/acid/frost), berry
  clusters + glow, sag, post thickness/moss, gate gap toggle.

## Tiling contract

Every piece is **exactly 1.000 m in its tiling footprint** (floor
1×1 m; walls 1 m wide, height slider defaulting to 1 m for a square
tile). Decoration is clamped inside the footprint — cut faces sit flush
on the seam — so tiles snap edge-to-edge on a 1 m grid with no overlap
or gap. Root/strand edge anchors sit at fixed fractions, so roots meet
across seams at any seed; only the interiors wander. The build origin
snaps to whole metres (toggleable). **Build Tiled Patch** lays a
Cols×Rows floor patch with a wall row (alternating chitin-glass /
briar) along the back edge — the quick way to eyeball seams.

Note: thorn tips and the pane bulge may pass the wall *thickness*
slider; they never pass the 1 m width or the height.

## Sliders (accordion sub-panels)

- **Size & Thickness** — wall height, floor/wall thickness, frame/root
  size, pane thickness/bulge/opacity, briar weave rows, chitin mid rail.
- **Moss, Vine & Thorn** — shared amounts/sizes.
- **Root Floor / Briar Fence** — per-piece concept sliders (above).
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
| Chitin-Glass | carapace→frame, membrane→pane, vein, resin→berry, bone→peg, moss, vine, leaf |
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
`tiled-patch-human.png`). Log: `test.log`.

## Honest misses / limits

- Geometry is merged low-poly tubes/blobs/boxes per material — no UVs,
  no vertex-colour variation, no bevels; close-ups will look faceted
  (smooth shading only on tubes/blobs/cones/pane).
- The membrane pane's translucency is Principled alpha + the membrane
  recipe's transmission; in Eevee it needs the usual blend settings to
  read as glass, and veins sit on the front face only.
- Wall height above 1 m stretches the same design (more weave rows /
  vein length) rather than stacking distinct tiles; stacking two 1 m
  walls by hand is the intended route for a 2 m wall.
- The human is a proportions mannequin, not a character; the grid is
  geometry lines, not viewport overlay.
- Rebuild replaces the whole previous build (single or patch) — there
  is no per-tile editing or "keep this tile" yet, and duplicated tiles
  made by hand won't live-update.
- No corner/end-cap pieces, door/window variants, or roof tile yet —
  those are the obvious next pieces if the set earns them.
- Folder-only *new* recipe names draw read-only in the accordion (no
  runtime RNA dials) — inherited library limit; overrides of embedded
  names always have sliders.
