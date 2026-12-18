# BioForge Bench — the shell Godot test-bench app

A blank Godot scene whose only job is receiving freshly exported
pieces. Drop a GLB in `imports/`, and the bench frames it at true
scale (2.5 m tile grid, 1.7 m human), wires its `bf_feel` tags
through `../feel_office/`, and lets you poke it — day/torch light,
animation scrub, F9 feel sliders — before it earns a place in the
game. No game logic lives here, on purpose: the bench is where a
piece proves itself, not where it performs.

The bench lives inside the `godot/` project (not a separate project)
so `feel_office/` stays one home — no copied translator drifting out
of sync. The scene itself is the blank shell.

## Run it

From `godot/` (the folder holding `project.godot`), Godot 4.8:

```
godot --path . res://bench/bench.tscn
```

Or open the `godot/` project in the editor and run `bench/bench.tscn`.

## Use it

1. Export from Blender: glTF Binary `.glb`, **Custom Properties on**
   (tags ride as extras), baked textures embedded if the piece is
   baked.
2. Drop the file in `bench/imports/`. The bench polls once a second
   and loads the newest `.glb` / `.gltf`; re-exporting the same name
   reloads it in place. Exported builds watch `user://bench_imports/`
   instead (`res://` is read-only there).
3. Poke: drag to orbit, wheel to zoom, **T** day/torch, **R** reload,
   **Space** play/pause animation (scrub slider under the status
   line; `door_open` is picked first when present), **F9** sliders —
   **Feels** tab tunes How many / How fast / How big / Glow live
   (Save writes `user://feel_recipes.json`, which then wins over the
   shipped recipes everywhere feel_office runs); **Critter** tab
   performs the animation vector live (below). Both tabs are
   **accordion sections** (▾/▸ fold headers, same as the Blender
   addons): Feels folds Feel / Particles / Surface / Save; Critter
   folds Critter / States & scope / Playback / Animation sliders /
   Sensory / Sidecar (Sensory + Sidecar start folded). Folding only
   hides a section — sliders keep their values exactly as left.
4. Read the status line: file, tagged nodes wired, feels present,
   `bf_anim` parts, size in metres, animation name. Zero wired means
   tags didn't ride the export — check Custom Properties before
   blaming the model.

## Critter tab (animation vector, DRAFT numbers)

Motion is runtime, so the bench performs it: plain-word sliders
Squash / Stretch / Anticipation / Lag / Wobble / Ease / Breathing /
Lean / Blink / Bobble / Gait tempo (×, not m/s) / Step height /
Twitch (ear/nose flicks) / Startle (freeze before bolt),
state buttons Idle/Move/Hop/Attack/Hurt/Sleep, play/pause, slow-mo,
phase scrubber. Bobble = whole-body up-down travel; Wobble = shape
jiggle after landing. Scope selector edits **Base / This animation /
This phase portion**; overrides store **deltas-from-base** (● marks a
slider carrying one; Reset-to-base clears the scope), so a base
change propagates. n/a is a value, distinct from 0 — a snail's step
height and hop state disable with the reason, they don't read as
"dragging feet". Save writes `user://critter_sidecars/<critter_id>.json` in the canonical `bioforge-critter-sidecar/2` schema (sensory vector;
/1 cards upgrade with defaults on read) (`../../libraries/vectors/`; the flat bench draft still reads, writes canonical);
Copy/Paste moves a sidecar between critters; Mutate/Randomize/A-B
compare included.

**Sensory** accordion section (starts folded): checkboxes
Vision/Hearing/Ground/Smell/Light (off keeps its sliders stored but
resolves n/a — distinct from enabled-at-0), plain-word sliders
Regard (watches you) / Reaction delay / Attention span, vision cone
degrees + range + facing (0 forward, ±90 prey-side), hearing range +
wall muffle, ground disc + thickness + ring, smell strength + drift
+ wind lean, light sensitivity + preference (−1 night, +1 day).
**Show sensory debug shapes** draws them at true scale on the
critter: translucent vision cone, hearing sphere, ground disc/ring,
smell plume leaning downwind, light halo (warm day / cool night).
Sensory sliders edit base; per-state sensory deltas ride in the
sidecar and resolve live, scope-selector editing of them is not
built yet.

Parts perform by `bf_anim` role tag (GLB extras, metadata, or
`Part_anim-limb` name): body/head/limb/tail/eye plus lag-part kinds
`lag_part` (ears/antennae/whiskers), wing, eyestalk, hose, garden;
`bf_pivot` rides along. A sidecar JSON beside a dropped GLB
(`<name>.json` or `critter.json`) loads with it. Proof rigs in the
picker, draft proof order: two unconnected spheres → pogo spring
chain → template quadruped; sample sidecars in `critters/` (incl.
Soft-Puff and Amber Snail batch-1 DRAFT vectors).

Headless proofs (tagged GLB scan/load/wire/frame; critter sidecar
deltas, tag routes, proof rigs, pose math, panel scope editing):

```
godot --headless --path . --script res://bench/test_bench.gd
godot --headless --path . --script res://bench/test_critter.gd
```

## The five-stop map

Where a piece travels, and what each stop owes the next. The bench
is stop 4 — the first place Blender's promises meet Godot's reality.

| Stop | Where | What happens | Check before moving on |
|---|---|---|---|
| 1. Grow | Blender Weird addon sliders | Piece built parametric, plain-word dials, live | Proportions vs 1.7 m human; dims per `../../DIMENSIONS.md` (2.5 m increment, 0.1 m slab datum) |
| 2. Mean | Tags + materials/genre | Every object tags `bf_component` / `bf_feel` / `bf_recipe`; materials folder recipes; genre reroll themes by feel | No untagged objects; feel words canonical (`../../FEELS.md`); genre before bake — baked hue can't reroll |
| 3. Bake + export | Blender bake, glTF export | Base/emissive/roughness/normal textures embedded; pulse packing in UV2; Custom Properties on | GLB carries extras + textures; size sane for a hero piece; morph count budgeted |
| 4. Bench | **This app**, watched `imports/` | Drop GLB → framed, feels wired, day/torch, animation scrub, F9 sliders | Status line wired count > 0; scale reads right; slit/aperture walkable; torch read vs daylight read |
| 5. Game | BioForge-Godot project | Copy GLB + `feel_office/`, add collision, recipe/cost, placement rules | Collision = panel minus slit, not just visual; dissolve/refund whole unit; numbers pinned by Adam |

Traps that live between stops, learned the hard way: stale Godot
import cache faking a screenshot (reimport before judging), particle
origins instead of surface bounds, genre applied after bake, whole-
file pushes from two chats eating each other, and a socket that only
fits at one slider setting. The bench catches the visual half of
these; the rest is discipline.

## Honest misses

- Shell only: no collision, no placement/recipe rules, no game
  import — that's stop 5, deliberately not here.
- One model at a time (newest import wins); no side-by-side compare.
- Animation scrub picks `door_open` or the first clip; no clip list.
- Pulse shader is not auto-applied to imported materials — a baked
  piece shows its emissive texture as exported; wiring
  `pulse_baked.gdshader` per material is game-side work for now.
- Feel particles spawn across mesh AABB (feel_office's known limit),
  not true surface sampling.
- GUI run on Adam's laptop unclicked at landing; headless test is
  the proof so far.
