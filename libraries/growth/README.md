# BioForge Growth — shared branching/vein library

Built 2026-12-17 from `branching-veins-notes.md`. Local proof, no push.

## Files
- `bioforge_growth.py` — library. Pure-Python core (no bpy/numpy), Blender
  helpers lazily imported. Usable by any Weird addon.
- `make_weird_growth_demo.py` — demo addon + proof: two iris-ring faces,
  space colonization (left) vs root-walk (right), same sliders/material.
  N-panel "Weird Growth", plain-word accordion sections.
- `growth-proof.png` — proof render (Cycles, frame 18 pulse).
- `test_growth.py` — pure-python tests, `python3 test_growth.py`.

## Pipeline (layers stack; only engine choice is either/or)
1. **Engine**: space colonization (attractors pull nearest tip, consumed
   when reached — fills a surface, stops itself) for surface veins;
   root-walk recursive tendrils for free roots/vines.
2. **Thickness**: pipe model, width from tips fed. Taper exponent slider
   3 = Murray (veins) ↔ 2 = Leonardo (branches).
3. **Topology**: loop amount 0 = open tree (ginkgo) ↔ 1 = closed
   venation mesh (maple), stitching nearby different-branch nodes.
4. **Direction**: tropism pull, wander curl, apical dominance
   (trunk suppresses side branches), phyllotaxis branch placement
   (137.5° golden angle default).
5. **Rendering (pin)**: veins in material attributes — `Col` dark rim /
   green core, `vein_mask`, `vein_glow` (core-only), `pulse_phase`
   by branch depth + Strahler order + distance. Shader emission =
   glow × pulse(depth), surge travels trunk→twig. No tubes.

## Plain-word sliders
Veins from base · Food points · Smell distance · Food eaten distance ·
Step length (wiggle) · Taper: veins to branches · Trunk thickness ·
Loops (closed venation) · Pull toward light/up · Wander (windy) ·
Trunk dominance · Branch placement angle · Seed.
Accordion: Growth Engine / Thickness + Loops / Direction.

## Use from an addon
```python
import bioforge_growth as bg
net = bg.grow(params, attractors=[(x, y), ...], roots=[(x, y), ...])
attrs = bg.bake_attributes(net, domain_points_of_mesh_verts)
bg.apply_attributes(mesh, attrs)
mesh.materials.append(bg.vein_material())
```
Domain is 2D; caller maps domain→surface (ring face, membrane, shell).

## Verified
- Pure tests pass: both engines, Strahler ≥3, taper direction,
  loops off/on, attribute core/bark.
- Headless Blender 4.2.23: register, build operator, attributes present.
- Proof render eyeballed: colonization fills annulus evenly;
  root-walk clumps into tendrils crossing the hole — the intended contrast.
  Colonization 622 nodes/5 loops/Strahler 4; root-walk 819/49/3 at defaults.

## Honest misses
- Veins still pale mint at proof lighting; twigs dotted at vertex-attribute
  resolution (no UV bake yet — same known limit as Iris/Gauntlet).
- Colonization loops sparse at default 0.35 (5 vs root-walk 49):
  depth-difference gate rarely met on a filled annulus.
- Domain is flat 2D; wrapping a torus/shell needs caller-side domain
  metric (theta/phi scaling) — not yet in library.
- Pulse is Blender shader only; GLB/Godot needs depth shader reading
  `pulse_phase` (attribute exports, shader doesn't).
- Demo unregister is minimal; not yet retrofitted into Iris/Gauntlet/
  Overgrowth/Forge — that's the adoption step, per piece, on Adam's word.
