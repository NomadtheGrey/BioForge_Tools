# BioForge Genre Reroll (v0.4.0 — all 13 feels theme)

A small theming bolt-on for the Weird addons. It does **not** build
geometry and does **not** modify the other addons. It finds the
components already tagged in your scene, groups them by **feel**, and
re-themes them by genre + seed: **Pretty / Horror / Grotesque**, with
a **Reroll** button, per-feel **locks**, a copyable **seed**,
**back/forward history**, and a non-destructive **Restore Original**.

## Feels, not parts (Adam, 2026-12-17)

Genres think in the 13 canonical feel categories (`FEELS.md`), so a
new model part slots into a feel instead of needing new plumbing:

| Feel | Roles that map in | Character |
|---|---|---|
| **Glorpy / liquid** | resin, membrane | wet, glossy, translucent |
| **Sinewy / chewy** | vine, skin | matte-tough, fibrous |
| **Barky / crusty** | bark | rough, dry, dark ground |
| **Glossy** ("glossy-hard") | carapace | shell, clearcoat |
| **Soft / fuzzy** | moss, leaf, petal | matte plant softness |
| **Glow** | vein | the lifeblood light |
| **Hard** | bone | pale, satin, structural |
| **Slippery / slick** | slick_skin | sleek-wet, smooth slide |
| **Sticky / tacky** | sap | resin sap, slow gloss, strings |
| **Crunchy / brittle** | husk | dry shell, brittle snap |
| **Pokey / ouchy** | thorn | sharp silhouette (Horror longer/darker, Pretty candy) |
| **Stinky** | rot | smell cue (Horror amplified, Pretty perfume; Godot haze) |
| **Drippy** | nectar | slow liquid cue (Godot drips) |

**Counting rule (v0.3): only tagged objects count.** An object is
tagged when it carries `bf_component` / `bf_feel` / `bf_recipe`
(`bf_material` legacy alias) custom props. Name-tag-only objects
(`Thing [petal]`) and material-tag-only materials no longer count:
unused materials in `bpy.data` are ignored, and a tagged material on
an untagged object is neither counted nor themed. Materials themed
are exactly those used by tagged objects (resolved from the object's
tag, never the material's), baked attributes recolor only on tagged
mesh objects, and the panel's object counts are tagged-object counts
(not just baked-attribute objects). Reference objects
(`bf_component` reference/human/grid, or `bf_recipe` reference —
scale humans, grids, root empties) are excluded from counts and
theming. A component tag may be a role (`petal`), a feel (`soft`), a
feel alias (`fuzzy`, `chewy`, `crusty`, `liquid`, `ouchy`...), a defined
component (`root`, `post`, `withy`, `pane`, `berry`, `thorn`...), or
an **undefined component** (e.g. `frame`): undefined components still
theme, with a sensible feel from the canonical materials library's
keyword heuristic (`bf_feel_for` mirror — frame → glossy via its
carapace recipe), and are listed in the panel, the status line and
scan notes so they can be defined properly later. Small per-role
offsets inside a feel keep petal ≠ moss ≠ leaf even though all three
are soft.

## Baked veins recolor now (the v0.1 cap, lifted)

Colour baked into vertex attributes — iris `Col` dark-rim/green-core,
`vein_glow`, petal/membrane veins — is **remapped**, not stomped:

- Hue is pulled toward the feel's theme hue in proportion to how
  saturated the baked colour is, so dark rims and greys stay dark.
- Saturation/value scale by the genre's per-feel `attr_sat`/`attr_val`
  (Horror drags the body down, pushes glow up).
- `vein_glow` / `*glow*` / `*emission*` attributes always take the
  **glow** feel, whatever the object is tagged — that's how veins on
  a bark-tagged iris skin go Horror-hot.
- Where a `vein_mask` attribute exists, `Col` vertices blend from
  the object's feel toward glow by mask: vein cores recolor as glow,
  surrounding bark/petal/membrane as itself.
- Recolor always starts from a snapshot of the original attributes
  (`bf_orig_<name>` copies on the mesh), so switching genres never
  compounds. **Restore Original** copies them back exactly;
  **Re-snapshot** makes the current look the new original.

Proof on the real iris (fresh build, seed 48151623): baked
`vein_glow` mean hue 0.37 (green) → 0.95 in Horror; 58 attributes /
111,528 verts recolored; Restore exact. See `renders/iris-*.png`.

## Genre JSONs (materials-folder style)

Genre definitions are recipes, not code. Search order per genre:

1. Folder set in the panel (or add-on preferences): `genre-pretty.json`,
   `genres/pretty.json`, or `genres/genre-pretty.json`
2. `~/BioForge Materials/` (same filenames)
3. Embedded defaults — the zip works alone, no folder needed

Partial JSON merges over embedded; delete any line to fall back.
Bad JSON / unknown feels / bad ranges are reported in the status
line and ignored, never fatal. Files are re-read on every apply, so
dropping an edited JSON in just works — no zip rebuild.
**Write Samples** in the panel drops editable `genre-*.json` copies
of the embedded genres into your folder; samples also live in
`genres/` here. Each genre JSON carries harmony weights, glow
saturation, hue jitter, and per-feel ranges: `sat`, `val`, `gloss`,
`glow`, `sss`, `hue_pull`, `attr_sat`, `attr_val`.

## Install (zip)

1. Blender: **Edit → Preferences → Add-ons → Install…**
2. Pick `bioforge-genre-reroll-addon.zip` (install over the old
   version, don't unzip), tick **Material: BioForge Genre Reroll**.
3. Build (or open) a Weird piece first — the panel only lists feels
   actually in the scene. Use **Material Preview** shading to see it.
4. 3D Viewport: press **N** → **Genre Reroll** tab.

Or run as a script: Scripting workspace → Open `make_genre_reroll.py`
→ Run Script. Same panel.

## Click-by-click

1. **Pretty / Horror / Grotesque** — apply that genre, keeping the
   current seed (first press rolls one). Compare one seed across
   genres this way.
2. **Reroll** — fresh seed, same genre. The slot-machine lever.
3. **Back / Forward** — walk previous rolls, locks included.
4. **Seed box** — copyable text like `horror-48151623`; paste one
   back and **Apply Pasted Seed** to reproduce a look exactly. The
   seed is stored on the scene and survives saving the `.blend`.
5. **Feels present** — only feels in the scene, with their roles and
   material/tagged-object counts. Tick to **lock** a feel: locked
   feels are untouched, materials and baked attributes both.
6. **Genre JSONs** folder + **Reload JSONs** (reports where each
   genre loaded from) + **Write Samples**.
7. **Restore Original** / **Re-snapshot** — as described above.

## How a theme is derived (deterministic)

Same genre definition + same seed = same theme. The seed picks a
base hue and a harmony (analogous / complementary / triadic, weighted
per genre); each feel sits in a harmony slot and draws saturation /
value / gloss / glow / subsurface from its genre ranges, from its
own RNG stream — locking or adding a feel never shifts the others.

- **Pretty** — bright, pastel-leaning, gentle glow, soft gloss.
- **Horror** — dark desaturated wet body (v0.3 value floor lowered, soft/hard especially, so it reads dark not light grey), hot vivid lifeblood glow (glow ranges unchanged).
- **Grotesque** — garish saturation, wet everything, strong glow.

Materials are edited at Principled inputs only; linked inputs
(attribute nodes, pulse drivers) are skipped and counted — the
attribute recolor moves the colour those nodes carry.

## Honest misses / limits

- **One theme colour per feel** (+ small role offsets); no per-piece
  jitter.
- **Attribute snapshots add `bf_orig_*` attributes** to themed
  meshes (visible in mesh data). Delete them and attribute Restore
  has nothing to copy back.
- **Material snapshot keyed by material name**; renaming orphans it
  (Restore reports missing names).
- **Shared mesh data** between differently-tagged objects: first
  object's feel wins for attributes; conflict noted in status.
- **Recolor is HSV math in stored colour space**; very dark baked
  colours barely move hue, by design (dark rim stays dark).
- **Old saved pieces may predate tagging** — the saved
  `weird-iris-portal.blend` has no component tags, so Genre Reroll
  finds nothing in it. Rebuild the piece with the current addon
  (fresh builds are tagged) or tag objects by hand. A fresh
  tagged + grown `iris-genre-ready.blend` sits in this folder
  (2026-12-17, reopen-verified: glorpy/barky/soft/glow) — open
  that instead of the old saved iris for a first Genre try.
- Proof renders are Cycles CPU (EEVEE aborts headless on this VM).
  GUI install on Adam's laptop still unclicked.

## Files

- `make_genre_reroll.py` — the addon (also runnable as a script)
- `bioforge-genre-reroll-addon.zip` — installable zip (single .py)
- `genres/genre-{pretty,horror,grotesque}.json` — sample recipes
- `test_genre_reroll.py` — totem proof (all feels, baked-vein body,
  locks, JSON override, restore/idempotence, v0.3 unused/name-only/
  material-only/reference/undefined counting, darker-Horror ranges,
  3 genres + 2 rerolls)
- `proof_models.py` — per-model proof (homestead floor/fence renders
  in `renders/models/`, feels/tagged-object counts, undefined list,
  unused-material test, exact restore, Horror pixel-mean < Pretty;
  proof light energy scales with model size² so a 1 m tile is not
  blown out to light grey in every genre)
- `test_iris_proof.py` — real iris build, vein hue assertions,
  `renders/iris-{pretty,horror,grotesque}.png`
- `renders/` — totem `01`–`05` + iris proofs; `test.log`,
  `test-iris.log` — last proof runs

Run the proofs:

```
~/workspace/tools/blender-4.2/blender -b --factory-startup -noaudio \
  --python test_genre_reroll.py
~/workspace/tools/blender-4.2/blender -b --factory-startup -noaudio \
  --python test_iris_proof.py
```
