# BioForge Weird Overgrowth — Blender add-on (v1.4.0)

## Export-safe materials (2026-12-18, Godot white-disc fix)

glTF cannot carry Attribute-node graphs: linked Emission Color exported
as emissiveFactor [1,1,1] (white disc in Godot), Attribute-fed Col as
white base, palette gradients as grey. Now Col rides VertexColor
(COLOR_0 final colour), Emission Color is constant dim vein green, and
the vein mask x pulse drives Emission Strength. Export with Custom
Properties + Vertex Colors on. Regression: libraries/materials/
test_export_materials.py.


Sibling to Weird Iris Portal + Weird Gauntlet. Select **any mesh** and
grow vines, thorns, alien leaves and moss over its surface — a portal
ring, a gauntlet, a rock, a statue. The target mesh is never modified;
growth lands in its own **Weird Overgrowth** collection.

## Install (click-by-click)

1. Download `bioforge-weird-overgrowth-addon.zip` — **don't unzip it**.
2. Blender: **Edit → Preferences → Add-ons → Install from Disk…**
3. Pick the zip, tick **BioForge Weird Overgrowth** checkbox.
4. Close Preferences. Click the mesh you want overgrown so it's the
   active (bright-orange outline) object.
5. In the 3D Viewport press **N** → **Weird Overgrowth** tab.
6. Click **Grow Overgrowth**. (Also in Add → Mesh menu.)
7. Drag sliders — it regrows live a beat after you stop (untick
   **Live regrow** if you want Grow-button-only). **Clear Overgrowth**
   removes the growth and leaves your mesh untouched.
8. If it ever looks grey: top-right viewport shading spheres, third one
   = **Material Preview**. Grow forces it, but Blender can be reset.
9. Optional: shared material recipes can live as `.json` files in a
   folder — pick it in the add-on preferences (the **BioForge materials
   folder** picker under the add-on in step 3) or in the **Materials**
   accordion. No folder picked still works: `~/BioForge Materials` is
   checked next, then the recipes embedded in the zip.

## Sliders (accordion panels)

All sizes are relative to the target's bounding-box size, so the same
settings work on a pebble or a portal.

- **Weird Overgrowth** (main) — Grow / Clear buttons, which mesh it's
  growing on, Live regrow toggle, **Seed** (same seed + same mesh =
  same growth; change it for a new arrangement), **Surface smoothing**
  (how much growth orientation smooths over faceted/low-poly targets:
  0 = hug every facet, 1 = fully smooth).
- **Vines** — count, length, **wander** (root-like meander), branch
  depth (side shoots off side shoots), thickness, **climb** (upward
  bias; seeds start low so vines have somewhere to climb),
  **self-avoidance** (vines steer away from nearby vines and their own
  older trail instead of braiding through them).
- **Thorns** — density along the vines, size. Back-swept hooked cones.
- **Leaves** — count, size, **length** and **width** multipliers
  (independent), **pointiness** (blunt ↔ spear tip), **serration**
  (saw-tooth edges), and three blendable alien shapes: **Fork**
  (split tip, two splayed prongs), **Ribbon** (long wavy twisting
  strap), **Fan** (wide ribbed wedge, scalloped tip). They combine —
  forked serrated ribbons, fans with forked tips, etc. **Curl** bends
  tips back toward the surface. Leaves sprout sideways off the vines,
  folded along the midrib, each leaf's shape jittered a little so the
  plant isn't stamped clones.
- **Moss** — coverage (noise-clumped patches, prefers up-facing
  surfaces), thickness, **detail** (more, smaller clustered bumps per
  cushion instead of one blob), **strands** (tiny leaning spikes
  rising off the moss; their tips take the moss tip colour).
- **Materials** — shared BioForge material dials (same accordion in
  every Weird add-on): **Vine / Leaf / Moss / Vein glow / Bone**, each
  with colour, **Gloss** (0 = matte plant, 1 = wet glossy) and
  **Subsurface**. Gloss/subsurface update live, no regrow. Plants are
  matte by default (recipe defaults), so growth reads drier/less shiny
  than v1.1 until you raise Gloss. Thorns use the **Bone** recipe.
  There's no separate vein mesh — the glow stripe lives on the vines —
  so the **Vein** dials drive that stripe: colour = glow colour,
  Gloss = glow intensity (default 0.55 = 1×), Subsurface adds a little
  extra subsurface to the vines; the vine piece is tagged for both, so
  Vein stays visible after a grow. Palette colours (below) seed the
  colour dials and win over recipe colours; hand-editing a colour dial
  flips the palette to Custom, same as editing Glow + Colours. Colour
  dials set the gradient **base** only — tip colours stay in Glow +
  Colours.
  Runtime recipes (v1.3): the accordion top has a **Materials folder**
  picker, **Reload Materials**, and **Show all**. Recipe `.json` files
  in that folder override the embedded recipes with no zip rebuild
  (search order: picked folder → `~/BioForge Materials` → embedded;
  a folder picked in any BioForge add-on is honoured by the others).
  Folder gloss/subsurface push into the dials and live materials;
  folder colour does not override the palette on first load (palette
  wins), but editing a recipe's colour in the JSON and reloading does
  push it — and flips the palette to Custom. Removing the folder/file
  reverts untouched dials to embedded defaults. After a grow the
  accordion shows only components present in the scene (pieces are
  tagged; other add-ons' pieces are ignored) — **Show all** reveals the
  rest of this add-on's recipes plus any folder extras. A brand-new
  folder-only recipe name appears read-only from its JSON (Blender
  can't add sliders for a name discovered at runtime); overrides of
  the embedded recipe names always have sliders.
- **Glow + Colours** — **Palette** presets: Verdant (earth), and the
  alien Abyssal (teal/violet), Ember (rust/flame), Ultraviolet
  (purple/cyan), Acid (chartreuse/pink), Frost Spore (pale cyan).
  Picking one sets every colour below and switches glow veins on for
  the alien ones; hand-editing any colour flips it to Custom. Colours
  come in base + tip pairs — vines, leaves, thorns and moss all
  gradient from base colour at the root to tip colour at the tip.
  **Glow veins** toggle + strength runs a glowing stripe along the top
  of every vine.

Try: Abyssal + Fork 0.85 + Fan 0.35 + Serration 0.5 for split alien
fronds; Ember + Ribbon 0.9 + Serration 0.7 for burning straps;
Frost Spore + Fan 0.85 on a low-poly rock with Surface smoothing 1.

## Object tagging (v1.4)

Every generated object is tagged at build (materials library v2.1.0)
with custom properties: `bf_component` (what the part is), `bf_feel`
(how it feels), `bf_recipe` (its material recipe; `bf_material` is a
legacy alias), and `bf_owner`. The user's target object is **never**
tagged — only the generated **Weird Overgrowth** collection, with
`bf_tag_collection` as a safety net over that collection (skipped if
the target itself sits in it).

| Object | bf_component | bf_feel | bf_recipe |
|---|---|---|---|
| Overgrowth_Vines | vine | sinewy | vein |
| Overgrowth_Leaves | leaf | soft | leaf |
| Overgrowth_Thorns | thorn | hard | bone |
| Overgrowth_Moss | moss | soft | moss |

The vine piece carries `bf_recipe="vein"` (the glow stripe has no
mesh of its own) while its component name keeps `vine` in the
present-only Materials accordion. Undefined components — no defined
feel mapping in the canonical library, sensible heuristic feel
assigned, definition still owed: **thorn → hard**.

## How it grows

Each vine is a root-walk on the actual surface: step forward, wander,
then project back onto the mesh (BVH nearest point), so vines hug
curves and turn sharp corners. A spatial hash of already-grown points
repels each new step, so vines spread out instead of crossing
themselves. They taper fat-at-root to hair tip and throw recursive
side branches. Thorns and leaves are stamped along the vine paths,
oriented by the local surface normal + growth direction; leaves are a
parametric grid whose width profile, tip notch, teeth and ribbing are
driven by the shape dials. Moss patches are scattered by area, kept
where a 3D noise field is high (that's the clumping), and built as
clusters of small noise-height domes with strand spikes, rims
projected onto the surface. On faceted targets, normals are
barycentrically interpolated vertex normals blended with the face
normal, and vine paths are relaxed + re-projected, so growth turns
gradually instead of segmenting at every facet. Per-vertex colour
variation is baked into a `Col` attribute, the base→tip gradient into
a `mixf` attribute, and the glow stripe into a `glow` attribute
driving emission.

## Files

- `bioforge-weird-overgrowth-addon.zip` — installable add-on
- `make_weird_overgrowth.py` — same code; also runs as a plain script
  (Scripting workspace → Open → Run grows on the selected mesh)
- `overgrowth-sphere.png` — default growth on a stone sphere
- `overgrowth-sphere-alien.png` — Abyssal palette, forked/fan/serrated
  leaves, detailed moss, glow veins
- `overgrowth-box.png` — sharp-cornered box, Ember ribbon leaves
  (vines turn the edges)
- `overgrowth-faceted.png` — flat-shaded low-poly icosphere, Frost
  Spore fan leaves, surface smoothing at 1
- `overgrowth-torus.png` — iris-ring-like torus, classic Verdant
- `test_overgrowth.py` — headless install/grow/unit-check/render test
  (Cycles CPU; Eevee needs libEGL this VM doesn't have). Unit checks:
  avoidance reduces close vine encounters, leaf dials measurably change
  the leaf grid, palette writes colours + hand-edit flips to Custom,
  smoothed normals track the radial direction better on a faceted mesh,
  shared materials: bf_owner/bf_recipe tags, palette-seeded colour
  dials, gloss/subsurface sliders live without regrow, vein gain;
  runtime materials v2: preference folder picker, smart present-only
  accordion (foreign-owner pieces ignored, folder-only recipe
  read-only under Show all), folder recipe gloss/subsurface live +
  palette-wins colour, edited-JSON colour push on Reload flipping
  palette to Custom, regrow keeping folder gloss, clearing the folder
  reverting dials to embedded, home-folder layer, embedded fallback.
  `OG_SKIP_RENDERS=1` runs units + grows without the Cycles renders.

## Honest misses

- Shared materials are embedded verbatim from the canonical
  `bioforge-materials/bioforge_materials.py` (sync script + markers),
  so the zip stays one installable file — but the embedded fallback is
  only as fresh as the last sync run. The runtime folder is the way
  around that for recipe values, not for library code changes.
- Folder colour vs palette is last-explicit-act wins, which can
  surprise: first load keeps palette colour, an edited JSON colour +
  Reload overrides it (palette → Custom), and picking a palette again
  re-seeds every colour dial. Gloss/subsurface have no such fight.
- **Show all** means this add-on's recipes + folder extras, not all
  eleven embedded BioForge recipes — though dials for all eleven are
  pre-registered, so a folder override of e.g. carapace still gets
  sliders when it appears as an extra.
- Colour has two editors (Glow + Colours palette colours and the
  Materials colour dials): last edit wins per component, palette picks
  re-seed all dials. Tip colours have no material dial.
- Vein Gloss meaning "glow intensity" is a mapping, not literal
  glossiness — the stripe has no surface of its own to be glossy.

- Leaves/thorns/moss are stamped into one merged mesh each
  (export-friendly for Godot), not Geometry Nodes instances — no
  per-leaf editing after the fact; regrow with sliders instead.
- Vine self-avoidance is steering, not collision: dense settings can
  still cross occasionally, and branches don't know where their parent
  will grow next. It reads as tangled growth far more often than
  clipping, but it isn't a guarantee.
- Moss is clustered bumps + strands, still not true fuzzy velvet;
  at high coverage it reads as lumpy cushions rather than fur.
- Surface smoothing softens orientation, not position: growth still
  sits on the real facets, so a very low-poly target's silhouette
  stays chunky (by design — the target is never modified).
- Leaf shapes blend on one grid, so extreme combos (full fork + full
  fan + full ribbon) can look muddled rather than like a new species.
- Open (non-manifold) meshes work, but vines can walk around a rim
  onto the back side — sometimes a feature, sometimes not.
- Tested headless Blender 4.2.23; GUI install follows standard 4.2 flow.
