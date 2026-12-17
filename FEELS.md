# Canonical feels

One home for the feel vocabulary. A *feel* is how a part of a grown
thing behaves to the hand and eye — design language first, anatomy
second. Every object an addon generates carries a `bf_feel` tag (see
`TAGGING.md`); materials, Genre Reroll, and Godot effects all read the
same word. If a feel word is not in this file, it is not canonical yet.

Tag values are lowercase, one word, no hyphen: `glorpy`, not
`Glorpy` or `glossy-hard`. Friendly labels may pair words
("Glossy-hard", "Sinewy / chewy"); the tag value is the first column.

## The list

| Tag value | Plain words | Typical components | In code today |
|---|---|---|---|
| `glorpy` | blobby-wet, translucent, slow glow | resin sacs, membrane beds, growth blobs | everywhere |
| `slippery` | sleek-wet, smooth slide | snail body, wet membrane, resin sac skin | feel_office + docs |
| `sticky` | resin sap, nectar, slow gloss, strings | sap seams, honey traps, resin drips | feel_office + docs |
| `sinewy` | tough-wet fibre, matte, warm | vines, tendons, skin | everywhere |
| `crunchy` | dry shell, brittle snap | chitin plates, thorn husks, brittle leaf | feel_office + docs |
| `barky` | rough, dry, dark ground | bark, roots, posts | everywhere |
| `glossy` | shell with clearcoat shine ("glossy-hard") | carapace, chamber shell, frame | everywhere |
| `soft` | matte plant softness | moss, leaf, petal | everywhere |
| `glow` | the lifeblood light | veins, seams, vein-lightning | everywhere |
| `hard` | pale, satin, structural | bone, pegs, mounts, teeth | everywhere |
| `pokey` | sharp silhouette, ouch | thorns, spikes, briar, bone teeth | feel_office + docs |
| `stinky` | smell made visible | rot sacs, spore vents, carrion blooms | feel_office + docs |
| `drippy` | slow liquid leaving | sap drips, membrane weep, nectar | feel_office + docs |

"In code today" audited against origin main `7284ee5` (2026-12-17);
feel-coverage lane same day closed the Blender-side gap:

- **Everywhere** = materials library, Genre Reroll, samples, and
  feel_office all know the word. All 13 feels theme in Genre Reroll
  (Pretty / Horror / Grotesque ranges per feel; pokey Horror reads
  longer/darker, Pretty candy; stinky Horror amplifies, Pretty
  perfume) and map in the materials library, one plain-word recipe
  each for the six latecomers: `slick_skin` (slippery), `sap`
  (sticky), `husk` (crunchy), `thorn` (pokey), `rot` (stinky cue),
  `nectar` (drippy cue).
- Iris petals read slippery but **tag `soft`** today (petal is a
  `soft` typical component); retagging pieces is deliberate, per
  piece, not a side effect of coverage.
- Embedded copies of the materials library inside the Weird addons
  refresh via `sync_materials.py`; until a sync lands, an addon zip
  may still carry the seven-feel embedded copy. The canonical
  library + Genre Reroll are the coverage surfaces.

## Aliases

Adam's words may arrive in several spellings; consumers normalize to
the canonical tag value. Aliases are input tolerance, never new feels.

| Alias | Canonical | Known to |
|---|---|---|
| liquid, wet, glorp | `glorpy` | materials, genre, feel_office (liquid) |
| chewy, tough, fibrous | `sinewy` | materials, genre, feel_office (chewy) |
| crusty, rough | `barky` | materials, genre, feel_office (crusty) |
| glossy-hard, glossy_hard, shell | `glossy` | materials, genre, feel_office |
| fuzzy, matte | `soft` | materials, genre, feel_office (fuzzy) |
| glowing, lifeblood | `glow` | materials, genre |
| bony | `hard` | materials, genre |
| slick, sleek | `slippery` | materials, genre |
| tacky, sappy | `sticky` | materials, genre |
| brittle, crisp | `crunchy` | materials, genre |
| ouchy, spiky, sharp | `pokey` | materials, genre, feel_office (ouchy) |
| smelly, rotten | `stinky` | materials, genre |
| weepy, dripping | `drippy` | materials, genre |

Note the one real spelling trap: docs and labels say **glossy-hard**,
but the canonical tag value in every code path is **`glossy`**.
`glossy-hard` only ever works because alias tables catch it.

## Effect-family feels

`stinky`, `drippy`, and `glow` are performed at runtime, not baked.
Blender's job ends at the tag; Godot's feel_office reads the tag and
wires the effect (stinky → haze, drippy/glorpy/sticky → drips,
glow → motes, soft/crunchy → spore drift). Blender stays out of
particles: bake what is solid, simulate what is alive in the air.
A feel can be both a material look and an effect trigger — glorpy
themes like a material and drips like an effect.

## Genre Reroll and baked colour

Genre Reroll (Pretty / Horror / Grotesque) themes by feel, so one
piece can mix feels freely — glossy chamber, barky branches, soft
moss, glow seam — each lockable, seeded, with exact restore. Two
rules keep it honest:

- **Reroll before bake.** Baked GLB textures carry final colour; a
  genre reroll after baking cannot change baked hue. Theme in
  Blender (or via a runtime shader tint), then bake.
- **Object tags are truth.** Count only tagged objects actually in
  the scene. The materials library creates every recipe whether used
  or not, so material-level tags over-report feels that no object
  carries. Unused materials never count. Undefined is OK; untagged
  is not.

## Adding a feel

Add the word here first, with its plain-words definition and typical
components, then teach the consumers: materials library mapping,
Genre Reroll theming set, feel_office recipe, samples. A feel that
only one consumer knows is a divergence to list in the table above,
not a silent feature.
