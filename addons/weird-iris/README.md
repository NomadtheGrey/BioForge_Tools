# BioForge Weird Iris Portal — Blender add-on (v1.13.0)

## Export-safe materials (2026-12-18, Godot white-disc fix)

glTF cannot carry Attribute-node graphs: linked Emission Color exported
as emissiveFactor [1,1,1] (white disc in Godot), Attribute-fed Col as
white base, palette gradients as grey. Now Col rides VertexColor
(COLOR_0 final colour), Emission Color is constant dim vein green, and
the vein mask x pulse drives Emission Strength. Export with Custom
Properties + Vertex Colors on. Regression: libraries/materials/
test_export_materials.py.

## v1.13: centre drop tangent fix (2026-12-17)

Adam chose centre drop over caulk knot: house centre 1.27 ->
1.25 m, outer top 2.48 m, bottom 0.02 m, aperture bottom
0.32 m / top 2.18 m. Homestead socket centre matches; CSG hole
top 2.465 m at default overlap leaves 35 mm top band.

## v1.12: dimension ruling — thicker/taller torus (2026-12-17)

Adam: walls 2.5x2.5 m standard panels, iris socketed into one
panel; people 1.7-1.8 m, doors ~2 m. House preset now tube 0.15,
oval 1.08, centre 1.25 m: outer ellipse 2.30 wide x 2.46 tall,
inner opening ~1.86 m tall, sill bottom z=0.02 after v1.13 centre drop. Homestead's Iris
Wall Socket filler matches this ellipse — keep the two in step.
Test: `test_v111.py` (updated) house dims assert.

## v1.11: overlapping door timers (2026-12-17)

Adam: petals seemed to stop halfway because phase 1 ended
before the iris began — "wire the timers up separately, let
the petals continue to unfurl while the iris begins to open."
Petals now furl over door_open 0..0.75 (stagger window scaled
to fit; last petal finishes exactly at the end) while the
membrane slit widens 0.35..1, so at door half the slit is
already parting (0.135) while late petals are still coiling
(2/26 done in Blender). Plain-word sliders in Door + Pulse:
**Petals finish opening at** (default 0.75) and **Iris slit
starts opening at** (default 0.35), both live; House Door
Preset sets both. End 0.5 / start 0.5 restores the old
sequential two-phase. Applies to both variants (pedestal
swing shares the petal timer; furl still 0 there).
Test: `test_v111.py` ALL_PASS. Baked house GLB re-exported
(8,597,068 B, 108 tracks); Godot test PASS (33 tagged,
mem@half 0.118, petalsDone@half 0/26, all 26 by 0.75,
mem@0.75 0.658, wired 33); torch frames
quarter/half/three-quarter/open verified by eye — half now
shows the slit parting while petals finish, no dead stop.
Misses unchanged: quarter leafy-starburst, closed
pizza/spiderweb, coils scallop face-on, snail feet,
membrane crescents uneven, no collision/wall socket,
GUI on Adam's laptop unclicked.

## v1.10: house petal furl — flat shield to 3/4 coil (2026-12-17)

Adam: petals should start flat against the iris and end coiled,
"end the furling at 3/4 furled" (~270° tip roll back over the
ring). The one-petal practice piece, flipped: a roll front travels
base -> tip (tip coils last), curvature behind the front, flat
ahead of it. Four morph keys per petal (`furl025/050/075/100`)
crossfaded, staggered, both faces (26 petals); house rigid swing
removed — the coil does the work. **Petal furl (degrees)** slider
in Petals, default 270, House Door Preset sets it. Membrane slit
still phase 2 (door_open 0.5..1); pedestal variant unchanged
(furl 0, swing as before). Test: `test_v110.py`. Baked house GLB
re-exported with the furl animation (108 tracks); Godot torch
frames closed/quarter/half/open verified, feel office wired 33.
Honest misses: quarter frame is leafy-starburst mid-furl (distal
flat sections stick out tangent to the coil); closed shield still
pizza/spiderweb; GLB grew to ~8.6 MB (4 morphs x 26 petals).

## v1.9: petal curl direction + amount (2026-12-17)

Adam: house petals "curl the wrong way, in toward the opening
instead of out and away, around the ring... they could curl
more." Curl shape-key offset flipped (-local Y: in the pose
basis +Y pointed down/inward once a petal swung toward the
viewer), curvature is now the **Petal curl back** slider in
Petals (default 3.6, was hardcoded 1.85 — tip rolls ~223° at
house petal length), house swing tuned to 1.75 rad with petal
bases sitting proud of the frame face so each face's petals
unfurl out around the ring on their own side. Stagger
unchanged; pedestal variant still curl 0. Snail feet stay.

## v1.8: house door variant (2026-12-17)

Adam: the pedestal trunk is for the wilderness/Departure portal —
a house door needs a flat threshold you step over, not climb.
**House Door Preset** button (or Variant dropdown in Pedestal +
Ring): web-version scale, frame torus radius 1.0 m / tube 0.12,
2.24 m across, centre 1.2 m, bottom ~0.08 m, flat root sill fused
under the frame, no pedestal. Petals **curl back over the portal**
(curl shape key, staggered per petal) as they swing; membrane slit
is an "open" shape key (tendons too), so door_open exports as real
glTF animation + morphs. Two-phase as ever: petals 0..0.5, slit
0.5..1. Pedestal variant preserved (curl 0 there).

## v1.7: object tagging (materials library v2.1.0)
- Every generated piece is tagged at build with three custom
  properties — `bf_component` (what the part IS), `bf_feel` (how it
  feels) and `bf_recipe` (its material recipe; `bf_material` kept
  as the legacy alias) — plus `bf_owner="weird_iris"`. Components
  are the specific part, not just the recipe:

  | component | recipe | feel | count (defaults) |
  |---|---|---|---|
  | portal_skin | bark | barky | 1 |
  | petal | petal | soft | 26 (13 front + 13 back) |
  | membrane | membrane | glorpy | 2 |
  | tendon | vein | sinewy | 2 |
  | rim | resin | glorpy | 2 |

  33 objects in the `WeirdIrisPortal` collection, all tagged.
  The skin's component is `portal_skin`, not plain `skin`:
  `bf_present_recipes` counts `bf_component` values that match
  recipe names, so plain `skin` would invent a Skin dial this
  portal does not use (its skin IS bark) — present set stays
  exactly bark/petal/membrane/vein/resin.
- **Safety net:** `bf_tag_collection` runs at the end of Build,
  skin regrow and petal rebuild over the `WeirdIrisPortal`
  collection, so anything a builder forgot gets tagged from its
  material's recipe (empties/lights/cameras become
  `reference`/`hard`). Objects outside the collection — your own
  scene pieces, factory Cube/Light/Camera — are never tagged.
  (Corollary: anything you park inside `WeirdIrisPortal` yourself
  will be treated as a generated piece.)
- **Undefined components** (no defined feel in the library yet;
  heuristic feel assigned and reported by
  `bf_undefined_components()`): `portal_skin -> barky`,
  `rim -> glorpy`. Definitions are owed in the canonical library;
  the assigned feels are sensible meanwhile.
- Test: `test_v17.py` (isolated HOME + scripts dir). Verified
  headless Blender 4.2: install zip → enable (v1.7.0, library
  v2.1.0) → Build → all 33 collection objects carry all three
  tags + legacy alias + owner, feels valid, table exact, present
  set unchanged, undefined list as above → safety net tags a
  forgotten empty/light/mesh added to the collection and spares
  factory objects → petal-count rebuild (14 petals) still fully
  tagged → disable/re-enable clean.

## v1.6: runtime recipe folders (materials library v2)
- Recipes can live as `.json` files in a folder you pick — Edit →
  Preferences → Add-ons → BioForge Weird Iris Portal →
  **BioForge materials folder** (same picker atop the Materials
  accordion; set in any BioForge add-on, honoured by all) — or in
  `~/BioForge Materials`. Search order, highest wins: preference
  folder → `~/BioForge Materials` → embedded recipes. No folder
  anywhere = exactly the v1.5 look (embedded + established
  palette). Format + sample folder:
  `../bioforge-materials/sample-materials/README.md`.
- Folder edits land with **no zip rebuild**: **Reload Materials**
  button in the accordion, plus auto-rescan on panel draw, build
  and slider refresh. Dials are now pre-registered for every
  embedded recipe (the old bark/petal/membrane/vein/resin
  restriction is gone), so a folder override of any recipe gets
  sliders; a brand-new folder-only recipe name shows read-only
  from its JSON (Blender can't add sliders at runtime).
- **Smart accordion:** only components present in the scene show
  — bark (skin), petal, membrane, vein (tendons), resin (rim);
  builders tag every piece (`bf_tag_object`, owner `weird_iris`).
  Pre-build everything shows for pre-tuning; **Show all**
  overrides.
- Palette vs folder colour: the established palette only fills
  colour dials still at the embedded default and never stomps a
  folder colour or a colour you picked. (Build first, then point
  at a folder: the palette-imposed dial is handed to the folder
  colour automatically; a dial you moved yourself wins.)
- Test: `test_v16.py` (isolated HOME + scripts dir). Verified
  headless Blender 4.2.23: install zip → enable (v1.6.0, folder
  preference merged beside auto-build, `weird_iris.reload_materials`
  present) → fallback build (embedded bark gloss 0.08, palette
  membrane green, present set exactly bark/membrane/resin/vein/
  petal, accordion labels present-only, Show all reveals the
  rest) → folder `bark.json` override pushed live on preference
  set (gloss 0.9 / colour / subsurface 0.33, skin roughness
  0.127) → user-picked petal colour survives first sight while
  folder gloss pushes → JSON edits picked up by Reload and by an
  unrelated slider move → palette sync does not stomp a folder
  colour → missing folder reverts to embedded (gloss 0.08) →
  disable/re-enable clean.

## v1.5: shared BioForge materials (snap-on library)
- The canonical library (`../bioforge-materials/bioforge_materials.py`)
  is embedded verbatim between BIOFORGE MATERIALS markers by
  `sync_materials.py` — edit it there, never the embedded copy; the
  zip stays one installable file. New **Materials** accordion:
  Gloss / Colour / Subsurface dials per recipe used — bark (grown
  skin + pre-grow pedestal), petal (both blade tints), membrane,
  vein (tendon cords), resin (rim). No skin recipe: no flesh
  component, the grown skin is bark.
- Dials are **live, no rebuild**: they re-apply only to this
  add-on's tagged materials (`bf_owner="weird_iris"`), and linked
  inputs are skipped, so vertex-colour veins (`Col`/`vein_glow`),
  pulse-by-depth drivers, membrane alpha and blood-glow/pulse-speed
  all survive a dial drag.
- Colour dials start synced to the established palette (bark
  #6b4a33, petal #7a1f6e, membrane #1e5c2a, vein #2e7d3a, resin
  #c07f18) instead of the generic recipe colours — only while a
  dial still sits at its recipe default, so a colour you pick is
  never stomped by a rebuild. Gloss/subsurface take the shared
  defaults: plants matte (bark gloss 0.08, roughness ~0.92, was
  0.72; petal ~0.63, was 0.45), membrane wet (transmission 0.15
  added), resin glossy + translucent (roughness ~0.15, transmission
  0.55). Bark subsurface drops to the recipe 0 (was 0.45) — dial it
  back up in Materials if the skin reads flat.
- Test: `test_v15.py`, renders `v15-front-closed/open.png`.
  Verified headless Blender 4.2: install → enable → Build; all 7
  materials tagged with recipe/owner; bark gloss 0.08→0.9 moves
  roughness 0.922→0.127 with the same skin mesh/materials (no
  rebuild) and Col/emission links + drivers intact; resin colour
  and petal subsurface dials live; user resin colour survives a
  rebuild; bloodGlow still drives emission strength.

## v1.4 fixes (Adam: veins in the texture/material, tubes obscure pulse)
- **All vein tube geometry deleted:** skin vessels (PortalVeins),
  petal vein tubes, membrane vein tubes — gone. Veins live in the
  material wherever they appear: the branching network is baked into
  vertex attributes (`Col` dark rim / green core, `vein_glow`,
  `vein_mask`, `pulse_phase` by branch depth) with carved channel
  displacement in skin, petals and membrane; the shader pulses
  emission by depth, surge travelling trunk -> twig through the
  texture itself.
- Skin is subdivided once after fusion (36,768 verts) so attribute
  veins resolve instead of aliasing into dashes (the v1.2 reason for
  tubes); grow pass vectorised with numpy. Petal grid 30x21,
  membrane grid 44x22, same reason.
- Membrane **tendon cords kept** — thin, sunk, subtle; they read as
  tendons. Everything else from v1.3 stands: petals both sides,
  membrane both faces, all dials live, pulse auto-play + Play button.
- Test: `test_v14.py`, renders `v14-front-closed/open.png`,
  `v14-back-closed/open.png`, `v14-pulse-f01/17/33/49.png`.
  Verified headless Blender 4.2.23: no vein objects, attributes on
  skin/petals/membrane, live veinDensity regrow with no Grow poke,
  pulse drivers on all vein materials, green-glow pixel area swings
  across quarter-period frames.

## v1.3 fixes (Adam: petals both sides; can't see pulse)
- **Petals on BOTH sides:** the portal is enterable either way, so a
  full petal set guards each face (front + back, vein tubes facing
  out on both), resin rim on both faces, membrane tendon/vein tubes
  on both faces. Petal dials (count/width/length/veins) drive both
  sets; door_open phase 1 unfurls both, phase 2 widens the slit.
- **Pulse you can see:** diagnosis -- in v1.2 only the faint skin
  glow pulsed; the main vessel geometry, petal veins and membrane
  veins had constant emission, and the timeline was not playing, so
  pulse speed appeared to do nothing. Now vessels pulse by branch
  depth (pulse_phase attribute on PortalVeins), petal/membrane veins
  pulse with the same frame driver, Build auto-plays the timeline,
  pulse sliders re-start playback, and Door + Pulse has a
  **Play / Pause Pulse** button. Pulse speed/glow update every
  driver live. (Also fixed: vein-relief slider was missing its live
  update callback.)
- Test: `test_v13.py`, renders `v13-front-closed/open.png`,
  `v13-back-closed/open.png`, `v13-pulse-f01/17/33/49.png`.
  Verified: 13+13 petals, petal_count drives both sets, back tips
  mirror front, drivers present on all vein materials, speed 2.5
  rewrites every expression, green-glow pixel area swings
  3,916 -> 5,573 across quarter-period frames (surge moving by depth).

## v1.2 fixes (Adam's notes: veins pedestal-only, Grow poke, blotches)
- **Veins climb the ring:** the network is now grown in surface
  coordinates — trunks rise the pedestal front AND back, cross the
  fusion seam at the ring's bottom arc, and split into branches
  climbing both arcs of the ring (depth <= 4, tapering). Pulse still
  travels by branch depth, trunk -> twig.
- **No more alien-sacrificial blotch:** narrow carved channels with
  raised shoulders + embedded vessel geometry sunk into the skin
  (only a low cap presses up), green core glow, bark untouched
  beside the channel. Vertex colour alone aliased into dashes on
  the voxel skin; the vessels keep branches continuous.
- **Organic sliders are LIVE:** bark / gnarl / knot / twist / vein
  relief / vein density auto-regrow (debounced ~0.35 s after you
  stop dragging). Build also grows itself. The Grow button remains
  as a manual re-grow, but no poke is required.
- **Membrane + petals got real geometry:** petal centre-rib and
  side-vein tubes on every blade; membrane fan-tendon cords and
  recursive vein tubes that hug the membrane as it opens. Materials
  per section throughout (PortalVeinsGreen, PetalVeinsGreen,
  MembraneTendons, MembraneVeinsGreen added).
- Test: `test_v12.py`, renders `v12-closed.png` / `v12-open.png` /
  `v12-back.png`. Verified: auto-grown after Build, organic slider
  change alters the skin with NO Grow call, 374 vein segments on
  the ring (front + back, 111 in the upper ring).

## v1.1 fixes (Adam's hands-on notes)
- **"Nothing has any colour / veins not visible" — diagnosed:** Blender's
  default **Solid** viewport shading ignores node materials, vertex colour
  and emission, so everything reads grey; veins were also front-only (-Y,
  easy to view the back) and too faint. Fixes: Build now forces
  **Material Preview** shading, every material carries a viewport
  `diffuse_color` (Solid + Colour=Material also reads coloured), veins
  grow on **both faces** with stronger green emission.
  Tip if it ever looks grey again: top-right of viewport, click the
  **Material Preview** sphere icon (third of four shading spheres).
- **Portal width** slider (Pedestal + Ring): independent X scale of the
  opening/ring/petals/membrane/rim.
- **Petals** accordion: count, width, length, vein amount (live rebuild).
- **Membrane** accordion: vein amount + tendon ridges (fan ridges +
  green vein colour/emission on the membrane itself).
- **Materials per section:** PedestalRingBark (pre-Grow) / GrownSkinBarkVeins,
  PetalBlade + PetalBladeVibrant, MembraneVeiny, ResinRimAmber — all
  Principled, vertex-colour veins where they grow.
- Test: `test_v11.py`, renders `v11-closed.png` / `v11-open.png`
  (portal_width 1.35, 17 petals, wider petals; defaults otherwise).
  Install the new zip over the old one to update.

## Install (click-by-click)

1. Download `bioforge-weird-iris-portal-addon.zip` (do not unzip it).
2. Open Blender 4.2 or newer.
3. Top menu: **Edit → Preferences…**
4. Left side: **Add-ons**.
5. Top right of that page: **Install…** (in Blender 4.2+, the
   down-arrow / **Install from Disk…** button).
6. Pick `bioforge-weird-iris-portal-addon.zip`, click **Install Add-on**.
7. Find **BioForge Weird Iris Portal** in the list and tick its
   checkbox to enable it. (Optional: expand it and tick "Build portal
   when add-on is enabled" if you want that; off by default so
   enabling never touches your scene.)
8. Close Preferences. Click in the 3D Viewport, press **N**, click
   the **Weird Iris** tab.
9. Click **Build Weird Iris Portal** (it grows itself). Drag
   sliders: shape, organic, petal, membrane, door_open / glow /
   pulse are all live — no Grow poke needed. Sections fold open/closed
   (accordion). Also in **Add → Mesh → Build Weird Iris Portal**.
10. To update later: install the newer zip over the old one the same
    way. To remove: Preferences → Add-ons → untick, or expand and
    click **Remove**.

The same code still works as a plain script
(`make_weird_iris_portal.py`, Scripting → Open → Run Script), which
builds immediately and removes the factory Cube/Light/Camera. The
add-on does not delete anything.

Verified headless in Blender 4.2.23: install → enable → disable →
re-enable (no duplicate-registration errors) → Build → slider change
(R 1.6, Y_cut 0.6, live rebuild) → Grow → door_open 0.75 → render
(`addon-proof.png`, `test_addon.py`).

---

## Plain-script route (alternative)

1. Open Blender (4.2 tested; 4.x should work). Start from a new file
   if you can — the script removes the factory Cube/Light/Camera.
2. Top menu: **Scripting** workspace tab.
3. In the text editor area: **Open** (folder icon / Text → Open Text
   Block), pick `make_weird_iris_portal.py`.
4. Click **Run Script** (▶ play button in the text editor header).
   The portal builds in the 3D Viewport.
5. Switch back to the **Layout** workspace. Click in the 3D Viewport,
   press **N** — a side panel opens. Click the **Weird Iris** tab.
6. Drag sliders:
   - **Shape** (R, H, Y_cut, s_z, ring radius/oval/tube, fusion, seed)
     rebuild the fused base live.
   - **Organic** (bark, gnarl, knot, twist, vein relief/density) —
     set them, then click **Grow Organic Skin**. Re-Grow after changes.
     (Shape changes un-grow the skin; press Grow again.)
   - **Life** (door_open, blood glow, pulse speed) are live.
     door_open: first half petals unfurl, second half iris slit widens.
7. Press **Play** on the timeline (bottom) to see the green pulse run
   trunk→twig. Scrub frames to inspect it frozen.
8. Happy with numbers? Save the .blend (Ctrl+S). The slider values
   live in the scene and come back with the file — but re-run the
   script after reopening if the panel is missing (panel code lives
   in the script, values live in the file).

Defaults are your bench numbers: R 2.1, H 8, Y_cut 0.95, s_z 0.55,
bark .22, gnarl .28, knot .15, twist .4, vein .07, density 1.05,
seed 20261216. Organic amps are scaled ×0.17 bench-units→metres
inside the grow pass (bench units aren't metres on this form).
That pedestal really is 4.2 × 2.31 m at the base, ~0.95 m tall —
shrink R / Y_cut if you want a doorstep instead of a dining table.

## Test renders (headless, Blender 4.2.23, Cycles)

- `portal-closed.png` — defaults, door_open 0, grown.
- `portal-open.png` — defaults, door_open 1.
- `portal-variant.png` — sliders changed (R 1.45, Y_cut 0.55,
  fusion 0.95, bark 0.34, vein density 1.7), rebuilt + re-grown,
  door_open 0.5. Proves the rebuild path.
- `weird-iris-portal.blend` — saved test scene (variant state).
- `test_render.py` / `test.log` — the headless harness + log.

## Honest misses

- v1.7: `portal_skin` and `rim` have no defined feel in the
  canonical library yet (heuristic barky/glorpy assigned, reported
  as undefined — see v1.7 notes). Tendon cords feel `sinewy` by
  the library's defined tendon mapping even though their recipe is
  vein/glow; if tendons should read as glow, that is a canonical
  library call, not an add-on one. Tagging is build-time only:
  pieces in a scene saved by an older version get tagged on the
  next Build/regrow (skin also re-tags on Grow), not on file open.
- v1.6: removing the materials folder reverts untouched dials to
  the *embedded* recipe values — for colour that is the generic
  recipe colour, not the iris palette, until the next Build
  re-syncs the palette. A colour you deliberately set to exactly
  the palette value is indistinguishable from palette-imposed, so
  a folder colour would take it over. The accordion-draw timer
  reconcile path is GUI-only and untested headless (the same
  reconcile logic is tested via preference-set/build/slider
  paths). A folder-only recipe with no tagged piece in the scene
  stays hidden in present-only view until Show all.
- v1.5: both petal tints now share one petal recipe, so the
  vibrant variant's old roughness split (0.40 vs 0.45) is gone —
  only its Solid-mode diffuse tint still alternates, and a Materials
  dial drag resets that tint to the petal colour dial. Tendon/resin
  emission now comes from the vein/resin recipes (brighter green /
  weaker amber than v1.4's hand values). Shared gloss defaults make
  bark/petals matter than v1.4 (see v1.5 notes) — that's the
  library's plants-matte call, reversible per dial.
- Fusion is voxel-remesh smooth union, not analytic SDF marching
  cubes: fillet is fat and seam-free, but very high Fusion eats
  detail (that's the trade the slider exposes).
- Veins grow on front AND back faces (mirrored network); true sides
  still get bark/gnarl/knot only. Pedestal veins read blobby/waterfall
  at default density — vein relief/density/glow sliders tame it; ring
  veins are fainter than pedestal veins.
- Pulse animates in Blender via a frame driver on the material;
  GLB export won't carry it — Godot needs the same depth-attribute
  shader (pulse_phase attribute is on the skin, ready for that).
- Petals are simple cupped blades with vertex-colour veins; membrane
  veins/tendons are vertex colour + ridge displacement, not texture.
- Vertex colour only — no baked texture/normal/AO yet (bake gate).
- Grow takes a few seconds (9–10k skin verts); shape sliders rebuild
  the remesh live, which can chug on a slow laptop at low Fusion
  (finer voxels). Drag, release, let it settle.
