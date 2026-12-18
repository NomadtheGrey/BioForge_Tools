# BioForge vectors library

Canonical shared critter vectors (`bioforge_vectors.py`, v1.3.0).
Pure Python, no bpy — Blender authoring, the Godot bench, and tests
read the same numbers.

Parallel vectors per critter, independent so breeding crosses
each without tangling: **body** (size in meters required, asymmetry,
proportions), **feel** (prominence of the 13 canonical feels), and
**animation** (squash, stretch, anticipation, lag, wobble, ease
(UI label **Smoothness**), display (show-off),
breathing, lean, blink, bobble, gait tempo, step height, twitch =
secondary micro-motion, startle = held freeze before bolt), and
**sensory** (regard = how much it watches you, reaction delay,
attention span; checkboxes per sense with shape sliders — vision
cone angle/range/facing, hearing sphere + wall muffle, ground disc
radius/thickness/landing ring, smell strength/drift/wind, light
sensitivity/preference). Disabled sense resolves n/a, sliders kept.
Weirdness-budget tier (anchor/ordinary/showpiece/spitball) + verdict
ride the sidecar. Applies flora+fauna. **Behavior** is the 5th
parallel vector: mobility (rooted↔roaming, the flora/fauna dial),
voice call rate/carry, social (herd pull), curiosity
(approach-and-inspect, distinct from regard's watch), and **growth**
(0 static ↔ 1 dramatic; fungus creeps, critters grow/shrink) with a
`growth_spec`: trigger tags (sun/water/food/fear/dark/touch),
direction (grow/shrink/creep-spread), size caps (0.5–2.0×, bracketing
1), slow rate (≤0.05/min). Guardrails: slow, readable, reversible
(trigger gone → scale returns to 1), size caps, **never combat-stat
scaling** — body scale only. Creep-spread tendril geometry is the
growth library's job (`libraries/growth` root-walk/colonization);
the field shape says when/how much. `resolve_growth` steps it.
**Per-part override**: whole-body Growth is the default; named parts
(`growth_spec.parts`, bf_anim roles throat/crest/antler_garden/tail/
eyestalk(s)/belly/claws/pipes/shell — frog throat, hen crest, stag
garden, piper pipes, snail shell rings) override growth/triggers/
direction/caps/rate, unspecified fields inherit. Advanced/accordion
only in panels; breedable per part (`cross_copy_growth_spec` drops
overrides for absent parts, flagged). Blink is
advanced/folded and defaults n/a for compound-eye/eyeless critters
(numeric blink on older sidecars stays valid).

**Archetype presets** (Ambusher/Grazer/Darting Prey/Sentinel) set
whole vectors at once; sliders fine-tune. **Weirdness distance** is
the RMS normalized distance of animation+sensory+behavior from
Earth defaults (0 = Earth-normal, intentional anchor), with a
suggested tier — assigned tier still wins.

**Mortal layer**: 8 preset cards (Greeter, Shy Prey, Grazer,
Ambusher, Sentinel, Show-Off, Sleepy Giant, Darting Pest) + 3 macro
dials — Weird (Earth↔card↔showpiece; spitball never a dial
position — final cap after Friendly/Lively too), Friendly (regard/curiosity/social/voice up, startle
down), Lively (tempo/twitch/bobble/breathing/growth up, reaction
quicker). Growth folds into Weird/Lively — no new macro dial.
Applying writes full vectors. Checked against the 84 assigned
sidecars: preset+3 dials (0.25 grid) reproduces 81% within 0.12 RMS
vector distance, 94% within 0.15.

Pinned rules (2026-12-18): overrides are **deltas from base** per state
(idle/move/hop/attack/hurt/sleep) and phase portion
(anticipation/airborne/landing/settle), blended never snapped; phase
timing fractions sum to 1; **n/a is a value** distinct from 0 (JSON
null — a snail's hop does not exist); bobble (whole-body travel) is
not wobble (shape jiggle); gait tempo is a multiplier, never m/s;
copy/paste and breeding across body classes clamp to class bands,
drop n/a fields, and flag every change.

Sidecars are JSON (`bioforge-critter-sidecar/2`, additive fields;
/1 and older /2 read and upgrade with defaults); samples in
`samples/critters/` (proof trio + batch2 sensory plug-in, 30). The Weird Critter addon embeds a verbatim,
version-stamped copy between BIOFORGE VECTORS markers — edit here,
re-sync there, check the version matches. Numbers DRAFT until pin.

Tests: `python3 test_vectors.py` (exit 0 = all pass).
