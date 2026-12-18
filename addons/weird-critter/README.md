# BioForge Weird Critter (v0.2.0)

One bolt-on addon for every critter — not 194 bespoke ones. Pick a
proof body plan, poke plain-word sliders, export the sidecar JSON the
Godot bench and game read. No hand-rigging, no keyframing, ever;
Mixamo is humanoid-only and does nothing for these guys.

Proof critters: **Two Spheres** (unconnected on purpose — do not
connect them), **Pogo** (spring body, antennae lag parts), **Template
Quadruped** (placeholder for the auto-rig route).

## Poke it

Install the zip (see repo README), press N, **Weird Critter** tab.
Build Critter once; sliders then update live. Colored on first build.

- **Body**: size in meters, odd asymmetry, 1.7 m human silhouette
  toggle, per-plan part sliders (sphere gap/top size, spring
  coils/height, body/leg/head/tail), eye count/size, seed.
- **Feel**: main feel (13 canonical), gloss, glow, pulse.
- **Animation Preview**: pick an animation (idle/move/hop/attack/
  hurt/sleep), scrub **Phase** in Material Preview shading and watch
  squash (volume preserved), bobble (body travel — not wobble, shape
  jiggle), lag, lean, **Twitch** (ear/nose flicks) and **Startle**
  (freeze before bolt, early hurt/attack) perform. Step height reads
  n/a on legless plans.
- **Sensory**: **Regard** (watches you), reaction delay, attention
  span; checkboxes Vision/Hearing/Ground/Smell/Light with shape
  sliders under each (cone deg/range/facing, sphere + wall muffle,
  disc radius/thickness/landing ring, drift/wind, light pref).
  Off = sense n/a in the sidecar resolve; sliders kept.
- **Export Sidecar JSON** writes `~/BioForge Critters/proof_<kind>.json`
  carrying body/feel/animation/sensory vectors, deltas-from-base overrides,
  phase fractions, and part tags.

Every generated object tags `bf_component` / `bf_feel` / `bf_recipe` /
`bf_anim` (body, head, limb, tail, eye, lag_part, spring…) + `bf_lag`.
The silhouette tags `reference` and stays out of theming.

## Honest misses (v0.2)

- Proof plans only; gait-dozen assignments plug in next, roster later.
- Feel colors are viewport stand-ins; materials-library snap-on not
  wired into this addon yet (recipes are named in tags/sidecar).
- Animation preview is pose math, not clips; final performance is
  Godot-side (bench Critter tab, DEV lane).
- No collision, no GLB export preset yet — not game-ready.
- GUI install on Adam's laptop unclicked; headless-proven only.

Tests: `python3 test_weird_critter.py` and
`blender -b --factory-startup --python test_weird_critter_blender.py`.
