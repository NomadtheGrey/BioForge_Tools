# BioForge Weird Forge — Blender add-on (v1.5.0)

Bio-Forge Station, sibling to Weird Iris Portal / Weird Gauntlet /
Weird Overgrowth. Adam's ruling: **not made of large bones** — the
structure is four mossy wandering branches that rise past a carapace
cradle and arch over a **split bowling-ball carapace chamber** where
items are grown. Bone appears only at bird-bone scale: small pegs
pinning the vine lashings and a hinge pin at the chamber back.
Vines / thorns / leaves / moss use the Weird Overgrowth language,
stamped along the branch and vine paths.

**v1.5:** object tagging retrofit (materials library v2.1.0). Every
generated object — chamber light included — is tagged at build with
custom properties: `bf_component` (what the part is), `bf_feel` (how
it feels), `bf_recipe` (its material recipe; `bf_material` is a
legacy alias), and `bf_owner`; `bf_tag_collection` runs as a safety
net over the generated **Weird Forge** collection.

| Object | bf_component | bf_feel | bf_recipe |
|---|---|---|---|
| Forge_Branches | branch | barky | bark |
| Forge_Roots | root | barky | bark |
| Forge_Worktop | worktop | glossy | carapace |
| Forge_ChamberShell | chamber | glossy | carapace |
| Forge_SeamGlow | seam | glow | vein |
| Forge_MembraneBed | membrane_bed | glorpy | membrane |
| Forge_GrowthBlob | blob | glorpy | membrane |
| Forge_Tendons | tendon | sinewy | vine |
| Forge_Resin | sac | glorpy | resin |
| Forge_Vines | vine | sinewy | vine |
| Forge_BonePegs | peg | hard | bone |
| Forge_Moss | moss | soft | moss |
| Forge_Leaves | leaf | soft | leaf |
| Forge_Thorns | thorn | hard | bone |
| Forge_ChamberLight | light | glow | vein |

Undefined components — no defined feel mapping in the canonical
library, sensible heuristic feel assigned, definition still owed:
**worktop → glossy**, **membrane_bed → glorpy**, **thorn → hard**.

**v1.4:** runtime materials v2. Recipes can also live as `.json`
files in a folder picked in **Edit → Preferences → Add-ons →
BioForge Weird Forge** (the picker is also at the top of the
Materials accordion), falling back to `~/BioForge Materials`, then
the embedded recipes — the zip still works alone. Drop e.g.
`carapace.json` (`{"gloss": 0.92, "color": [0.10, 0.16, 0.12]}`) in
the folder and it overrides the dials with no zip rebuild; the
folder is re-scanned on panel draw, build and slider refresh, and
**Reload Materials** forces it. A folder set in any one BioForge
add-on is honoured by the others. Built parts are tagged, so the
Materials accordion shows only components actually present in the
scene (**Show all** overrides; before the first build everything
shows so dials can be pre-tuned). Dials are pre-registered for all
11 embedded recipes, so any folder override has sliders.

**v1.3:** shared BioForge materials. Every component now uses the
canonical recipes (carapace / bark / moss / leaf / vine / membrane /
resin / bone / vein) embedded from
`../../bioforge-materials/bioforge_materials.py` by its sync script —
the zip stays one installable file, no dependency. The old Colours
panel and Shell gloss slider are replaced by the **Materials**
accordion: Gloss / Colour / Subsurface dials per recipe, refreshing
live without regrowing (Carapace gloss, default 0.85, is the old
Shell gloss). Look preserved by recipe character: carapace glossy
clearcoat, bark/moss/leaf matte, membrane wet, resin translucent,
bone satin, vein seam glow; bark grain and the seam pulse layer on
top unchanged. Colours now start from the shared palette (brighter
than v1.2's forge-only tints) — dial them per recipe to taste.

**v1.2:** the cinder heart is gone (that is the Cavern Heart's job).
In its place: glossy carapace hemispheres hinged at the back, tendon
cords drawing the lid, a veiny membrane bed and a growth blob
inside, green seam glow leaking through the split and pulsing.
The worktop centre is a cradle bowl with claw prongs, not an anvil.

## Install (click-by-click)

1. Download `bioforge-weird-forge-addon.zip` — **don't unzip it**.
   Installing over an older version updates it in place.
2. Blender: **Edit → Preferences → Add-ons → Install from Disk…**
   (older Blender: **Install…** button, top-right of the Add-ons tab).
3. Pick the zip, then tick the **BioForge Weird Forge** checkbox.
4. Close Preferences. In the 3D Viewport press **N** → **Weird Forge**
   tab on the right edge.
5. Click **Build Weird Forge**. (Also in the **Add → Mesh** menu.)
   The forge grows at the origin and the seam pulse auto-plays.
6. If it ever looks grey/flat: top-right of the viewport, the shading
   spheres — third one is **Material Preview**. Build forces it, but
   Blender can be reset.
7. Pulse runs with the timeline — **Play / Pause Pulse** button is in
   the main panel and in Chamber + Resin. Spacebar also toggles.

## Sliders (accordion panels)

Sliders rebuild automatically a beat after you stop dragging
(debounced live regrow; untick **Live regrow** in the main panel to
batch changes, then click Build). **Seed** re-rolls all the wander.

- **Size** — Overall scale, Worktop height, Worktop width.
- **Branches** — Branch thickness, Branch gnarl (wander + knobbiness
  of the four supports and their twigs).
- **Moss** — Moss coverage, Moss thickness.
- **Vines + Thorns** — Vine count (spirals climbing the branches),
  Vine wander, Thorn density, Thorn size.
- **Leaves** — Leaf count, Leaf size, Leaf curl.
- **Chamber + Resin** — Shell size, Shell squash (bowling ball to
  egg / squashed pod), **Split angle** (0 = closed, seam glow
  leaking; 80 = lid thrown back on its hinge), Shell thickness
  (reads at the split rim), Seam glow, Membrane veins, Membrane tendons, Growth blob
  size, Growth stage (0 = glorp puddle, 1 = lobed form with seam
  and sprout), Pulse speed, Resin amount, Play / Pause Pulse.
- **Materials** — shared BioForge recipes, one box each: Carapace
  (glossy shell), Bark / rootwood, Moss, Leaf, Vine, Membrane (wet),
  Resin (translucent), Bone (satin), Vein glow. Top of the panel:
  **Materials folder** picker, **Reload Materials**, **Show all**
  (off = only components present in the scene). A box tagged
  `[preference folder]` / `[home folder]` is coming from a recipe
  `.json`, not the embedded fallback. Each box: colour
  swatch, **Gloss** (0 = matte plants, 1 = wet glossy carapace),
  **Subsurface**. Dials refresh the materials live — no regrow, so
  gloss/colour tweaks are instant. Worktop + chamber shell share
  Carapace; branches + roots share Bark; tendons + vines share
  Vine; membrane bed + growth blob share Membrane; bone pegs +
  thorns share Bone; the seam ring is Vein glow.

## What's built

- **Split carapace chamber** — two glossy hemispheres with a real
  wall (outer skin, inner skin, rim annulus, so thickness reads at
  the split), hinged at the back rim with carapace hinge knuckles
  and a small bone hinge pin. Upper half opens by Split angle;
  tendon cords run from the lid sides to the cradle anchors and
  suspension tendrils from lid/hinge to the branch tips. Scale
  plates armour the exterior; **moss and vines creep the lower
  half only** — the upper shell stays clean and glossy. Clearcoat
  over tinted carapace justifies the bowling-ball gloss.
- **Inside** — a veiny **membrane bed** (branching vein channels in
  vertex colour + glow, radiating and forking from the centre),
  membrane **tendon cords** drawing the bed taut to the shell rim
  and feeding the blob, and the **growth blob** itself: glorp
  puddle at stage 0, lobed form with an equatorial seam and a
  sprout tendril at stage 1. A point light inside the split
  breathes with the pulse, stronger when open.
- **Seam glow** — a thin glowing ring on the lower rim plus rim
  glow in the shell material: light leaking through the split when
  closed, the glowing lip when open, pulsing by frame driver
  (same pattern as iris/gauntlet).
- **4 mossy branch supports** — tapered wandering branch tubes with
  knobby joints, splayed stance, twig offshoots (recursive), arching
  in over the chamber. **Bark grain**: longitudinal ridges/furrows
  carved into the geometry with dark furrow / pale ridge-top vertex
  colour and knots, plus a procedural noise bump in the material.
- **Carapace worktop / cradle** — level slab with a deep vertical
  rim band, flat-lying overlapping scale rows on the outer field,
  short blunt skirt plates under the soffit, forked branch corbels
  carrying it from underneath — and at the centre a **cradle bowl**
  with a worn rim lip and six claw prongs gripping the lower shell
  (front pair lower, so the seam stays readable).
- **Resin sacs** — translucent amber (transmission + SSS), hanging
  under the worktop on vine stems, faint pulse.
- **Root tangle base** — raised noise-lumped mound, thick buttress
  roots flaring from each branch base, arching roots that lift clear
  of the soil and dive back in, tangential crossing roots, root
  knees and half-buried clods.
- **Vine lashing** — spiral vines up each branch, tight wraps at knee
  and hip; faint glow along the vine tops.
- **Small bone accents only** — pegs + knob heads pinning each
  lashing, chamber hinge pin. Nothing structural, nothing large.
- **Overgrowth** — moss **cushions** (domed, lumpy multi-bump tops,
  dark skirt rings, pale speckled tips, clumped in colonies on thick
  hosts, including the lower shell), curled folded leaves,
  back-swept hooked thorns, stamped along branch/vine/root paths and
  the worktop rim.

Everything lands in a **Weird Forge** collection, named parts
(`Forge_Branches`, `Forge_Worktop`, `Forge_ChamberShell`,
`Forge_SeamGlow`, `Forge_MembraneBed`, `Forge_GrowthBlob`,
`Forge_Tendons`, …), materials per section. Rebuilding replaces the
previous forge; other objects in the scene are untouched.

## Files

- `bioforge-weird-forge-addon.zip` — installable add-on (one file)
- `make_weird_forge.py` — same code; also runs as a plain script
  (Scripting workspace → Open → Run builds immediately)
- `chamber-closed.png` / `chamber-cracked.png` / `chamber-open.png`
  — split angle 0 / 22 / 62; `forge-hero.png` / `forge-front.png` /
  `forge-side.png` — default renders; `forge-variant.png` — slider
  variant (bigger egg shell, thick wall, matte, hot seam, heavy
  membrane, big late-stage blob, gnarlier everything)
- `test_forge.py` / `test.log` — headless install → enable → build →
  material owner/recipe + gloss-slider roughness checks → chamber
  parts/slider checks → pulse check → closed/cracked/open renders →
  variant → re-seed → disable/re-enable test
- `test_runtime_forge.py` — headless v1.5 checks: install → enable →
  preferences picker → embedded-fallback build → part tagging /
  smart present-only accordion → folder recipe override + folder-only
  recipe → Reload Materials → folder build → folder cleared =
  fallback revert → disable/re-enable

## Honest misses

- A brand-new folder-only recipe name (e.g. `glowcap.json`) cannot
  gain Gloss/Colour/Subsurface sliders at runtime — Blender
  registers dials with the props class — so it draws read-only from
  its JSON under **Show all** and applies on build/reload. Overrides
  of the 11 embedded names always have sliders. Folder-only recipes
  also stay hidden in present-only view until a part is tagged with
  them; the forge's own parts only ever use the nine recipes above.
- Seam light/emission colour follows the vein recipe (folder
  override included) at build time; dragging the Vein colour dial
  afterwards does not retint the pulse until the next rebuild.
- Chamber shell is a lathe with an equator lip — clean bowling-ball
  read, but the silhouette is regular; asymmetric shell warp would
  push it further from "egg in a nest" at some angles.
- Scale plates are stamped quads; at glancing angles a few float or
  intersect the shell instead of hugging it perfectly.
- Membrane veins are vertex colour + glow, not baked texture; up
  close they soften. Tendon cords are tubes (they are cords — that
  one is honest geometry).
- Growth blob stage is a shape morph by construction, not a real
  item preview; the sprout only appears past stage ~0.25.
- Split angle rebuilds geometry (debounced) rather than animating a
  rig — dragging it regrows the forge each beat. Pulse is the only
  timeline animation.
- Moss cushions can still read blobby/fruit-like alone on a thin
  host; root mound apron edge is a flat polygon fringe; bark ridges
  don't flow across fork junctions.
- Shared palette is brighter than v1.2's forge-only tints (vine,
  leaf, membrane especially); the Materials dials are the fix, and
  worktop now shares the shell's glossy carapace instead of its own
  satin finish (grain still sets it apart).
- Pulse + transmission + clearcoat are Blender-only; GLB export
  carries geometry + baked final vertex colours (v1.5.2
  export-safe: Col COLOR_0 recipe x shade x grain, dim pulse
  emission). Export with Custom Properties + Vertex Colors on.
- Tested headless Blender 4.2.23; GUI install follows the standard
  4.2 flow.
