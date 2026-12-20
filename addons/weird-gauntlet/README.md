# BioForge Weird Gauntlet — Blender add-on (v1.6.0)

Sibling to Weird Iris Portal. Parametric living gauntlet with sliders.

## Install (click-by-click)

1. Download `bioforge-weird-gauntlet-addon.zip` — **don't unzip it**.
2. Blender: **Edit → Preferences → Add-ons → Install from Disk…**
3. Pick the zip, tick **BioForge Weird Gauntlet** checkbox.
4. Close Preferences. In the 3D Viewport press **N** → **Weird Gauntlet** tab.
5. Click **Build Weird Gauntlet**. (Also in Add → Mesh menu.)
6. If it ever looks grey: top-right viewport shading spheres, third one
   = **Material Preview**. Build forces it, but Blender can be reset.
7. Pulse runs with the timeline — Build auto-plays; **Play / Pause
   Pulse** button is in the Veins + Pulse panel. Spacebar also toggles.

## Sliders (accordion panels)

- **Hand + Shell** — Show hand toggle, finger cutoff (how much fingertip
  sticks out of the open caps), shell inflate, back-of-hand chunk,
  cuff length, **wrist width**, **wrist thickness**, cuff padding,
  cuff flare (forearm). The shell is a copy of the original hand;
  cuff, scales and bone ribs all read the same measured wrist
  profile from that hand (v1.6, Adam 2026-12-20), so the wrist
  sliders move every wrist piece together. The cuff is a hollow
  loft, open at the forearm end — no fixed cone, no capped log.
- **Veins + Pulse** — first dial: **Veins from wrist** (1–16, how many
  root-like trunks emerge from the wrist bundle), then **Vein wander
  (windy)**. Toggles: wrist trunk bundle, branching twigs, vein glow,
  pulse by branch depth, palm bare. Dials: vein amount, twig density
  (denser toward fingers), channel relief, branch depth, blood glow,
  pulse speed, seed.
- **Scales (leaves)** — count per row, rows, width, length, overlap, curl.
- **Bone Ribs** — rib count/size/**Rib lift** (how far ribs
  hover off the shell).
- **Materials** (v1.4, runtime BioForge recipes v2 — same accordion
  in every Weird add-on) — Gloss / Colour / Subsurface per recipe,
  live, no rebuild: **Skin** = inner hand, **Vein glow** = shell
  wet sheen + glow colour, **Leaf** = scales (matte-ish),
  **Bone** = ribs/mounts (satin), **Bark** = cuff (matte rootwood)
  and the shell/cuff base colour. Smart filter: after a build only
  the components present in the scene show (**Show all** overrides;
  before the first build everything shows so dials can be pre-tuned).
  Dials exist for all 11 embedded recipes, not just the five above.

## Object tagging (v1.5, materials library v2.1.0)

Every generated piece is tagged at build with three custom
properties — `bf_component` (what the part IS), `bf_feel` (how it
feels) and `bf_recipe` (its material recipe; `bf_material` kept as
the legacy alias) — plus `bf_owner="weird_gauntlet"`. Components
are the specific part, not just the recipe:

| component | recipe | feel | count (defaults) |
|---|---|---|---|
| hand | skin | sinewy | 1 |
| shell | vein | glossy | 1 |
| cuff | bark | barky | 1 |
| scale | leaf | soft | 28 |
| rib | bone | hard | 4 |
| mount | bone | hard | 8 |
| knob | bone | hard | 8 |

51 generated pieces at defaults, all tagged; present recipes stay
exactly skin/vein/bark/leaf/bone. **Safety net:** a
`bf_tag_collection` pass runs at the end of Build over the flagged
generated pieces only (this add-on has no dedicated collection, so
the net is handed just its own pieces — your scene objects and the
factory Cube/Light/Camera are never tagged; a forgotten
empty/light becomes `reference`/`hard`).

**Undefined components** (no defined feel in the library yet;
heuristic feel assigned and reported by
`bf_undefined_components()`): `hand -> sinewy`, `cuff -> barky`,
`mount -> hard`. Definitions are owed in the canonical library.
`shell` feels `glossy` via the library's defined feel aliases, and
`scale`/`rib`/`knob` feels are defined there too.

Test: `test_v15.py` (isolated HOME + scripts dir). Verified
headless Blender 4.2: install zip → enable (v1.5.0, library
v2.1.0) → Build → all 51 pieces carry all three tags + legacy
alias + owner, feels valid, table exact, present set unchanged,
undefined list as above → safety net tags forgotten flagged
empty/mesh and spares user/factory objects → full rebuild still
fully tagged → disable/re-enable clean.

## Runtime recipe folder (v1.4)

Recipes can live as `.json` files in a folder — drop one in and it
overrides the panel with no zip rebuild. Search order, highest wins:
**preference folder** (Edit → Preferences → Add-ons → BioForge Weird
Gauntlet → *BioForge materials folder*; the picker is mirrored at the
top of the Materials accordion, and a folder set in any one BioForge
add-on is honoured by the others) → **`~/BioForge Materials`** →
**embedded recipes** (the lean zip works alone). The folder is
re-scanned on panel draw, build, and slider refresh; **Reload
Materials** in the accordion forces it. Example `bark.json` in the
folder (partial is fine — omitted fields merge over the embedded
recipe):

```json
{"label": "Bark (mine)", "gloss": 0.11, "color": [0.11, 0.22, 0.33],
 "subsurface": 0.44}
```

Clearing the folder reverts dials that still hold folder values back
to the embedded defaults. Sample folder + full format:
`../../bioforge-materials/sample-materials/README.md`.

Sliders rebuild automatically a beat after you stop dragging
(debounced auto-regrow, ~3 s per rebuild). Hand toggle is instant.

## How veins work

In the material, no tubes: every vein is a wandering root-walk —
heading random-walks with a curl bias and sine meander, gently pulled
toward its finger, tapering fat-at-root to hair tip, throwing recursive
side branches that wander harder. Wrist trunks start squished in a
bundle and fan out; count is the **Veins from wrist** slider. Baked into
vertex attributes (`Col`, `vein_glow`, `vein_mask`, `pulse_phase` by
branch depth) with a carved channel in the skin. Shader pulses emission
trunk → twig. Palm stays bare unless you untick it. Since v1.3 `Col`
is a multiply pattern over the Bark base colour, so bark/vein colour
dials update live; the pulse driver is untouched by material refreshes.

## Attribution (required)

Base hand: **"Realistic Hand" by J-Toastie, CC-BY 3.0**, via Poly Pizza:
https://poly.pizza/m/2lEkhDqfQf — mesh embedded compressed in the add-on
so it installs as one file. Credit J-Toastie wherever the gauntlet ships.

## Files

- `bioforge-weird-gauntlet-addon.zip` — installable add-on (58 KB,
  single module; runtime materials v2 library embedded between markers)
- `make_weird_gauntlet.py` — same code; also runs as a plain script
  (Scripting workspace → Open → Run builds immediately)
- `gauntlet-v11-hero.png` / `gauntlet-v11-top.png` — v1.1 renders
  (7 veins from wrist); `gauntlet-v11-trunks3.png` /
  `gauntlet-v11-trunks14.png` — wrist-count variants, same seed
- `gauntlet-hero.png` etc. — v1.0 renders
- `gauntlet-v12-top/side/nohand/lift.png` — v1.2 rib renders
  (lift = Rib lift 0.09 variant); `test_v12.py` — headless
  install/build/penetration-check/render test;
- `test_v11.py` — headless install/build/wrist-count/render test;
  `test_addon.py` — v1.0 test
- `gauntlet-v13-top/side.png` — v1.3 shared-materials renders;
  `test_v13.py` — headless install/build/material-tags/gloss-slider/
  pulse-driver/render test
- `test_v14.py` — v1.4 headless install/preferences/build-on-embedded-
  fallback/smart-present/per-piece-tags/folder-recipe-pickup/reload-
  operator/rebuild/fallback-revert/re-enable test (no render; v1.3
  renders still show the default look)
- `test_v15.py` — v1.5 headless install/build/object-tagging-table/
  undefined-components/safety-net/rebuild/re-enable test

## Honest misses

- v1.6: wrist profile is measured from hand slices (2–98 percentile)
  and lofted as ellipses; the cuff follows the hand's taper/flare
  but is not a literal copy of forearm skin. Numbers DRAFT until
  Adam's pin. GUI panel unclicked headless.

- v1.5: `hand`, `cuff` and `mount` have no defined feel in the
  canonical library yet (heuristic sinewy/barky/hard assigned,
  reported as undefined — see Object tagging). Tagging is
  build-time only: pieces in a scene saved by an older version get
  tagged on the next Build, not on file open. No dedicated
  collection was added — pieces still build into the scene
  collection under the `weird_gauntlet` flag, and the safety net
  scopes itself to that flag.
- v1.4: a brand-new folder-only recipe name (e.g. `glowcap.json`)
  cannot gain Gloss/Colour/Subsurface sliders at runtime — Blender
  registers dials with the props class — so it shows read-only from
  its JSON in the accordion. Overrides of the 11 embedded names
  always have sliders. Nothing in the gauntlet builds with a
  folder-only recipe yet; it would apply if a piece were tagged with
  it.
- v1.4: before the first build the Materials accordion lists all 11
  recipes (nothing tagged yet); it narrows to the gauntlet's five
  once built. That is the shared smart-GUI behaviour, not a leak.
- v1.3 palette shift: shared recipe defaults are brighter than the
  v1.2 near-black shell (bark-brown base, pale satin bone, brighter
  leaf scales, cuff now matte bark instead of shell-sheen). Finishes
  preserved (bone satin, scales matte-ish, shell wet sheen, vein
  pulse intact); exact v1.2 colours are a dial-turn away (darken
  Bark colour, raise Bark gloss) but not the default.
- Vein-core/rim ratios in `Col` are baked at build time: dragging
  Bark/Vein colour live scales them proportionally rather than
  re-baking; a rebuild re-centres them exactly.

- Finest twigs still slightly jagged/feathery at glancing angles
  (vertex-attribute resolution, improved v1.1 by finer subdivision;
  no UV bake yet — Godot needs bake + depth shader). Rebuild is slower
  than v1.0 for the same reason.
- Finger caps slightly ragged; thumb shell has a flap read from top.
- Bone ribs (v1.2): surface-following oval arcs sampled from the
  actual shell/cuff in each rib's slice, offset by Rib lift, tapered
  ends tucked into anchored side mounts — no longer full tori spearing
  the wrist (min rib-to-hand radial clearance 0.066 in test). Still
  clean/smooth, not gnarled/lashed.
- Scales only on cuff, not knuckle/back plates yet.
- Pulse is Blender-only; GLB export carries geometry + baked final
  vertex colours (v1.5.2 export-safe: Col COLOR_0 bark/rim/vein,
  dim emission). Export with Custom Properties + Vertex Colors on.
- Tested headless Blender 4.2.23 (v1.4: `test_v14.py` PASS, plus
  plain-script run); GUI install follows standard 4.2 flow. Panel/
  preferences draw itself was not exercised headless — the smart
  present-scan, folder scan, reload operator, and dial pushes under
  it were.
