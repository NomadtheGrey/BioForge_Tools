# Feel Office — Godot translator for Blender tags

Blender authors meaning, Godot performs it. Addons tag every generated
object (`bf_feel`, `bf_component`, `bf_recipe` — see `../../TAGGING.md`);
tags ride GLB extras into Godot. This folder reads them and wires live
effects: stinky → haze, drippy/glorpy/sticky → drips, glow → motes,
soft/crunchy → spore drift. Blender stays out of particles — bake what's
solid, simulate what's alive in the air.

## Pieces

| File | Job |
|---|---|
| `feel_tags.gd` | Tag reader: node metadata, GLB `extras` dict, `_feel-pokey` name fallback; aliases (chewy→sinewy, ouchy→pokey, glossy-hard→glossy) |
| `feel_office.gd` | Translator: scan subtree, attach effects, live retune, save/load recipes |
| `feel_effects.gd` | GPUParticles3D builders: haze / drip / motes / spore, soft radial sprites |
| `recipes/feel_recipes.json` | One recipe per feel (13): glorpy, slippery, sticky, sinewy, crunchy, barky, glossy, soft, glow, hard, pokey, stinky, drippy |
| `pulse.gdshader` | Vein pulse by branch depth: `pulse_phase` packed in UV.x, vein glow in UV.y (stored 1-glow, Godot flips glTF V), COLOR.rgb keeps baked bark; surge trunk → twig |
| `pulse_baked.gdshader` | Baked-texture variant: UV = bake UVs (base/emissive/roughness/normal textures embedded in GLB), pulse packing moves to UV2; emissive texture surges by depth. Proven on the iris, daylight + torch (2026-12-17) |
| `feel_dev_panel.gd` | Developer panel: plain-word sliders (How many / How fast / How big / Glow) in accordion sections (Feel / Particles / Surface / Save), live, Save JSON. F9 toggles |
| `accordion_section.gd` | Shared fold-header section (▾/▸) for dev panels; folding hides the body, never rebuilds controls, slider values preserved |
| `demo/` | Sandbox scene: one tagged primitive per feel + headless test + proof screenshot |

## Use in a game

Copy `feel_office/` into the project, then:

```gdscript
var office := FeelOffice.new()
add_child(office)
office.apply_to(self)  # scan + wire everything tagged under this node

var panel := FeelDevPanel.new()  # developer builds only
panel.office = office
add_child(panel)
```

Saved recipes (`user://feel_recipes.json`, written by the panel) win over
the shipped JSON — same snap-on idea as the Blender materials folder.
Unknown feels are skipped, not errors: undefined is OK, untagged is not.

## Demo + test

From `godot/` (the folder holding `project.godot`):

```
godot --path .                                   # sandbox, F9 = panel
godot --headless --path . --script res://feel_office/demo/test_feel_office.gd
```

Verified Godot 4.8 headless: tag reader (metadata / extras / name / alias),
13 recipes, 13 primitives wired with reference excluded, particle attach,
live retune, save round-trip, pulse shader loads, panel builds.
Proof screenshot: `demo/feel-office-demo.png` (stinky haze soft, panel live).

## Honest misses

- GLB extras surfacing depends on exporter/importer settings (Blender:
  enable Custom Properties on glTF export). Reader checks metadata,
  `extras`/`gltf_extras` dicts, and name tags; a real tagged GLB import
  still needs one end-to-end proof in the game project.
- Pulse shader expects the export pass to pack `pulse_phase` in UV.x and
  vein glow in UV.y (COLOR.rgb = baked surface colour). A piece that
  needs both a texture and the pulse uses `pulse_baked.gdshader` with
  the packing in UV2 instead (proven on the baked iris GLB).
- One effect per tagged node, spawning across the mesh AABB (box, not
  true surface sampling — a ring's hole can still catch spawns); no
  surface-area scaling,
  no wind/player reaction yet.
- Gloss recipe value is carried but not yet applied to imported materials.
- Demo labels are small; proof is primitives, not a real model.
