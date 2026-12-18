# Tagging contract

Every object an addon generates tags itself at build time with Blender
custom properties. Tags ride along in .blend files and GLB extras.
Undefined is OK; untagged is not.

## Current family

| Tag | Meaning | Examples |
|---|---|---|
| `bf_component` | What the part is | `petal`, `root`, `chamber`, `withy`, `thorn` |
| `bf_feel` | How it feels | see below |
| `bf_recipe` | Material recipe name | `carapace`, `moss`, `membrane` |
| `bf_material` | Legacy alias of `bf_recipe` | kept for older scenes |
| `bf_anim` | How the part moves (critters) | `body`, `head`, `limb`, `tail`, `eye`, `lag_part`, `wing`, `eyestalk`, `hose`, `garden`, `spring`, `reference` |
| `bf_lag` | Follow-through amount 0..1 for that part | ears/antennae high, body 0 |
| `bf_pivot` | Pivot convention for procedural motion | `origin` |

`bf_tag_object()` in the materials library writes all three;
`bf_tag_collection()` safety-nets anything a builder forgot.
Unknown components get a keyword-heuristic feel and are recorded so a
definition can be added later.

## Feels

The canonical feel list — tag values, aliases, effect-family feels,
and which consumers know which words — lives in `FEELS.md`. Summary:

Design language first, anatomy second:

- **glorpy / liquid** — blobby-wet: resin sacs, membrane beds, growth blobs
- **slippery** — sleek-wet: snail body, wet membrane (iris petals tag **soft** today)
- **sticky** — resin sap, nectar, slow gloss
- **sinewy / chewy** — tough-wet fibre: vines, tendons, skin
- **crunchy** — dry shell, chitin plates, brittle leaf
- **barky / crusty** — rough dry ground: bark, roots, posts
- **glossy** ("glossy-hard" label/alias) — carapace shell, clearcoat shine
- **soft / fuzzy** — moss, leaf, petal matte
- **glow** — veins, seams, lifeblood light
- **hard** — bone, pegs, mounts
- **pokey / ouchy** — thorns, spikes, teeth; sharp silhouette
- **stinky** — smell made visible: rot sacs, spore vents, carrion blooms
- **drippy** — slow liquid leaving: sap drips, membrane weep, nectar

Genre Reroll themes by feel, so a piece can mix feels freely:
glossy chamber, barky branches, soft moss, glow seam — each lockable.
All 13 feels work end to end (materials recipes `slick_skin`, `sap`,
`husk`, `thorn`, `rot`, `nectar` cover the six latecomers; `ouchy`
normalizes to `pokey` everywhere). Effect-family stinky/drippy/glow:
Blender tags + material cue only, Godot performs. Reroll before bake.
Object-level `bf_feel` is truth — a recipe existing never counts.

## Rules for consumers

- Count only tagged objects actually in the scene. Unused materials and
  material tags on untagged objects never count.
- Baked colour attributes (`Col`, `vein_glow`, `vein_mask`) are recolored
  only on tagged meshes; originals snapshot for exact restore.
- Reference objects (human silhouette, grid) tag as `reference` and are
  excluded from theming.
- A user model under Overgrowth stays untagged and untouched; only the
  grown layer carries tags.

## Later families (when the need crops up)

Add a whole family at once, retrofit while the model count is low:
biome, tier, interaction (harvestable, door, storage), effect (stinky,
spore puff, drip), sound voice. (Animation landed 2026-12-18 as
`bf_anim`/`bf_lag`/`bf_pivot` with the Weird Critter bolt-on; critter
vectors live in `libraries/vectors/`, sidecars in `samples/critters/`.)
