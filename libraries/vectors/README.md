# BioForge vectors library

Canonical shared critter vectors (`bioforge_vectors.py`, v1.0.0).
Pure Python, no bpy — Blender authoring, the Godot bench, and tests
read the same numbers.

Three parallel vectors per critter, independent so breeding crosses
each without tangling: **body** (size in meters required, asymmetry,
proportions), **feel** (prominence of the 13 canonical feels), and
**animation** (squash, stretch, anticipation, lag, wobble, ease,
breathing, lean, blink, bobble, gait tempo, step height).

Pinned rules (2026-12-18): overrides are **deltas from base** per state
(idle/move/hop/attack/hurt/sleep) and phase portion
(anticipation/airborne/landing/settle), blended never snapped; phase
timing fractions sum to 1; **n/a is a value** distinct from 0 (JSON
null — a snail's hop does not exist); bobble (whole-body travel) is
not wobble (shape jiggle); gait tempo is a multiplier, never m/s;
copy/paste and breeding across body classes clamp to class bands,
drop n/a fields, and flag every change.

Sidecars are JSON (`bioforge-critter-sidecar/1`); samples in
`samples/critters/`. The Weird Critter addon embeds a verbatim,
version-stamped copy between BIOFORGE VECTORS markers — edit here,
re-sync there, check the version matches. Numbers DRAFT until pin.

Tests: `python3 test_vectors.py` (exit 0 = all pass).
