# BioForge Weird Goggles — Blender add-on (v0.1.2)

Adam keeper 2026-12-20: **A starter → B loupe upgrade.** A = classic
round twin cups, amber resin lenses, bark/bone/vine, one raised
flip-down loupe. B growth = asymmetric bigger right lens + stacked
flip loupes on a bone hinge arm — the KNOW ladder, so recipe-grown
lens upgrades have somewhere to live even if the starter ships plain.
Piecewise on purpose — each piece builds alone in its own collection,
plain-word accordion sliders per piece, shared datums (eye centres,
lens radii, front plane, hinge axis) driven by master **Face width**
(true wearable scale, ~0.15 m across the cups; strap wraps behind).
Piece sliders tune look, never break mating. Numbers DRAFT until
Adam pin.

Install the zip (do not unzip), enable, press **N** in the 3D viewport,
tab **Weird Goggles**, hit **Grow Goggles**. Sliders live-rebuild only
their piece. **Loupe flip** poses the stack down ↔ raised;
**Loupe count** 0 = plain starter (hinge socket remains), 1 = A as
drawn, 2–3 = B stack. **Right lens bigger** 1.0 = A symmetric.
**Exploded view** steps the pieces apart. **Export Goggles .glb**
bakes in the right ticks (Custom Properties ✓, Vertex Colors ✓,
Apply Modifiers OFF) — no accordion hunting.

| # | Piece (collection) | Sliders | bf_component | bf_feel |
|---|---|---|---|---|
| 1 | Eye cups (`Goggles_Cups`) | Cup depth, Rim thickness, Cup flare, Bark rib count, Rib lift | eye_cup / cup_rim / cup_rib | barky, glossy |
| 2 | Amber lenses (`Goggles_Lenses`) | Lens dome, Lens glow, Lens clarity (see-through) | lens | glossy, glow |
| 3 | Bone bridge (`Goggles_Bridge`) | Bridge arch, Bridge thickness, Nose pad size | bridge / nose_pad | hard, soft |
| 4 | Vine strap (`Goggles_Strap`) | Strap strands, Strap thickness, Strap tightness, Strap drop | strap | sinewy, soft |
| 5 | Lashings (`Goggles_Lashings`) | Lashings per side, Rope thickness, Knot size | lashing / lashing_knot | sinewy |
| 6 | Glow trim (`Goggles_GlowTrim`) | Glow trim thickness, Trim wander, Vein waves, Glow brightness, Pulse speed | glow_trim | glow, glorpy |
| 7 | Loupe stack (`Goggles_Loupe`) | Loupe count, Loupe size, Loupe dome (flat to bulgy), Loupe ring flatness (band to donut), Loupe arm length, Hinge lift, Loupe on right eye, Loupe flip | loupe_arm / loupe_ring / loupe_lens / loupe_hinge | hard, glossy |

`bf_feel` carries the primary feel, `bf_feels` the full comma list.
Materials library v2.3.0 embedded (sync via
`libraries/materials/sync_materials.py`): Col = normalized variation ×
constant base colour, constant dim emission only — the a44b595
export-safe pattern. No sample guy, ever.

Glow pulse / lens glow are Godot feel_office's job — Blender authors,
Godot performs (`bf_glow_brightness`, `bf_pulse_speed` tags ride along).

Known misses (v0.1.2): no collision (not game-ready), cup is an
open loft surface (inner wall, no true thickness), strap is a woven
tube ellipse not a fitted head band, GUI install on Adam's Blender
unclicked — headless proof is Blender 4.2 + Godot bench.

Test: `blender -b --factory-startup -noaudio --python
addons/weird-goggles/test_goggles_blender.py`

Loupe rings are rust carapace flat bands (not pale bone donuts) and
the loupe lens is a near-flat disc — Adam 2026-12-20, loupes must
not read as eggs. Ring colour rides the carapace material dial.
