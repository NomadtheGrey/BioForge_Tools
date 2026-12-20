# BioForge Tools

Blender is a cockpit. These tools are plain-word sliders.

BioForge Tools is a set of Blender addons for growing weird, living things
without hunting menus, memorizing key commands, or hand-editing node trees.
You bring the design eye. The panel brings dials labeled what they do:
"Veins from wrist", "Thorn hook", "Gate gap", "Food points", "Smell distance".
Accordion sections keep the dials tidy. Sliders update live. No "Grow" poke
required after the first build.

Spoon-feeding is just good interface design with honesty.

## The addons

| Addon | What it grows |
|---|---|
| `addons/weird-iris/` | A living iris portal: pedestal + ring grown as one skin, petals both sides, cat-eye membrane, veins in the material, pulse by branch depth. |
| `addons/weird-gauntlet/` | A vascular gauntlet on a hand: vein bundle squished at the wrist, branching to the fingers, leaf scales, bone wrist ribs. Hand toggle included. |
| `addons/weird-overgrowth/` | Vines, thorns, alien leaves and moss grown over any model you select. Your model is never modified. |
| `addons/weird-forge/` | A mossy-branch forge with a split carapace chamber where items gestate. Glossy shell, matte plants. |
| `addons/weird-homestead/` | 2.5 m root floor slab, chitin-glass wall, Iris Door (wall included) and briar fence tiles that snap and tile, with a 1.7 m human scale reference. |
| `addons/weird-critter/` | Proof critters (two unconnected spheres, pogo, template quadruped) with body/feel/animation sliders; exports sidecar vector JSON for the Godot bench. |
| `addons/weird-storage-pod/` | Piecewise grown storage pod #4: branch supports, woven nest, clam shells, stomach sac, resin seal, lashings, glow core. Eight pieces, sliders per piece, pod_open lid+sac. |
| `addons/weird-goggles/` | Piecewise grown goggles: bark cups, amber resin lenses, bone bridge, vine strap, lashings, glow trim, flip-loupe stack (A starter -> B KNOW-ladder upgrade). Seven pieces, sliders per piece. |
| `addons/genre-reroll/` | Pretty / Horror / Grotesque theming bolt-on. Reroll a seed, lock a feel, step back/forward. Works on any tagged piece. |

## Install

Each addon is one self-contained Python module. Build the installable zips:

```bash
python3 build_zips.py
```

Then in Blender: Edit -> Preferences -> Add-ons -> Install from Disk ->
pick a zip from `dist/` -> tick its checkbox -> press N in the 3D viewport
and look for its tab. Install over an old version to upgrade; do not unzip.

## The shared machinery

- `libraries/materials/` — runtime materials snap-on. Recipes live in a
  folder you pick (preference -> `~/BioForge Materials` -> embedded
  fallback). Drop a recipe JSON in the folder and every addon picks it up;
  no zip rebuild. Sample recipes in `samples/materials/`.
- `libraries/growth/` — branching/veins library: space colonization for
  surface veins, root-walk for tendrils, Murray-to-Leonardo taper, loops,
  tropism, wander, apical dominance, phyllotaxis. Veins live in the
  material, never as tubes. Pulse travels by branch depth, not height.
- `libraries/vectors/` — critter body/feel/animation parallel vectors:
  deltas-from-base state/phase overrides, n/a distinct from 0, class
  clamping with flags. Sidecar samples in `samples/critters/`.
- `samples/genres/` — Pretty / Horror / Grotesque genre recipes (JSON).
  Edit one, drop it in your materials folder, reroll.

## Feels and tags

Every generated object tags itself at build time — see `TAGGING.md`,
with the canonical feel vocabulary in `FEELS.md` and the canonical
building dimensions in `DIMENSIONS.md`.
Components carry a *feel*: glorpy, slippery, sticky, sinewy/chewy, crunchy,
barky, glossy-hard, soft, glow, hard, pokey, stinky, drippy. Materials, genre theming and
future effects all read the same tags. Models that know what they are.

## Status

Young and honest about it. Built for BioForge, a game about growing —
never building — your gear and home. Numbers are draft until tuned by eye.
Proof renders and .blend files live outside this repo; scripts, recipes
and docs live here.
