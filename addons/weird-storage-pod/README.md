# BioForge Weird Storage Pod — Blender add-on (v0.2.0 organic pass)

Adam mashup #4 (2026-12-20): woven nest cradle + clam shell top/bottom
+ stomach sac membrane, resin seal, lashings, glow core, branch
supports. Piecewise on purpose — each piece builds alone in its own
collection, plain-word accordion sliders per piece, shared datums
(floor z=0, rim plane, hinge axis, centre axis) driven by the master
**Pod size** slider. Piece sliders tune look, never break mating.
Numbers DRAFT until Adam pin.

Install the zip (do not unzip), enable, press **N** in the 3D viewport,
tab **Weird Storage Pod**, hit **Grow Storage Pod**. Sliders live-rebuild
only their piece. **Pod open** scrubs lid + sac mouth (overlapping
timers like Iris Door: lid first, sac follows from 0.35).
**Exploded view** lifts the stack apart piece by piece.
Every piece panel starts with **Organic amount** (0 proof-clean …
1.5 full gnarl, default 0.7): irregular/asymmetric forms, woven
variation + stray strands, shell ribs/growth rings/bumps, sac
veins/bulge/lumps, resin drips/blobs, lashing twist/knot
loops/tails, branch taper/root toes/knots, lumpy glow core with
satellite blobs + tendrils. Datums/mating never move.
**Export Pod .glb** bakes in the right ticks (Custom Properties ✓,
Vertex Colors ✓, Apply Modifiers OFF) — no accordion hunting.

| # | Piece (collection) | Sliders | bf_component | bf_feel |
|---|---|---|---|---|
| 1 | Branch supports (`Pod_Supports`) | Organic amount, Leg count, Leg splay, Leg thickness, Pod height, Root flare | support_branch | barky, sinewy |
| 2 | Woven nest cradle (`Pod_Nest`) | Organic amount, Bowl width, Bowl depth, Weave density, Strand thickness, Rim roll, Sag | nest_cradle | sinewy, soft |
| 3 | Bottom clam shell (`Pod_ShellBottom`) | Organic amount, Shell width, Cup depth, Rib count, Lip flare, Lopsidedness | shell_bottom | hard, glossy |
| 4 | Stomach sac (`Pod_Sac`) | Organic amount, Belly bulge, Sac thickness, Wrinkle amount, Mouth opening, Pulse amount | stomach_sac | soft, glorpy |
| 5 | Top clam shell lid (`Pod_ShellTop`) | Organic amount, Dome height, Rib count, Lid overhang, Open angle, Lopsidedness | shell_top | hard, glossy |
| 6 | Resin seal ring (`Pod_Seal`) | Organic amount, Bead thickness, Drip length, Drip count, Shininess, Seal squeeze | resin_seal | sticky, glossy, drippy |
| 7 | Lashings (`Pod_Lashings`) | Organic amount, Lashing count, Rope thickness, Tightness, Knot size, Spacing wobble | lashing | sinewy |
| 8 | Glow core (`Pod_Core`) | Organic amount, Core size, Brightness, Warmth, Pulse speed, Show-through | glow_core | glow, glorpy |

`bf_feel` carries the primary feel, `bf_feels` the full comma list.
Materials library v2.3.0 embedded (sync via
`libraries/materials/sync_materials.py`): Col = normalized variation ×
constant base colour, constant dim emission only — the a44b595
export-safe pattern (Godot 4.7 ignores COLOR_0 albedo, Blender 5.3
folds linked emission to white). No sample guy, ever.

Open/close exports as action `pod_open` (lid hinge frames 1–25, lid
phase 0–0.75) plus sac mouth shape key `pod_open` following from 0.35.
Glow pulse / resin drip / sac wobble are Godot feel_office's job —
Blender authors, Godot performs (`bf_pulse_speed`, `bf_pulse_amount`,
`bf_show_through` tags ride along).

Known misses (v0.2.0 organic pass): no collision (not game-ready), lashings
are modelled in the closed pose and do not follow the lid open,
shell/sac are open lathe surfaces (no wall thickness), GUI install on
Adam's Blender 5.3 unclicked — headless proof is Blender 4.2.23 +
plain Godot import.

Test: `blender -b --factory-startup -noaudio --python
addons/weird-storage-pod/test_storage_pod_blender.py`
