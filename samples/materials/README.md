# BioForge Materials — sample recipe folder

Drop-in recipe overrides for the Weird addons. No zip rebuild, no
reinstall: point an addon at a folder of `.json` files and the recipes
appear in (or override) its Materials accordion.

## Try it

1. In Blender: Edit → Preferences → Add-ons → any Weird addon →
   **BioForge materials folder** → pick this `sample-materials` folder.
   (The same picker is at the top of each addon's Materials accordion.
   Setting it in one addon serves them all.)
2. Open a Weird addon's Materials accordion. `carapace` and `moss` now
   show a `[preference folder]` tag with the sample values, and a new
   `glowcap` recipe has appeared.
3. Edit any `.json` here (try `carapace.json` gloss), then click
   **Reload Materials** in the accordion — or just rebuild / move a
   slider; the folder is re-scanned automatically (mtime cache) on
   panel draw, build, and slider refresh. The material updates live.
4. Clear the folder field to fall back. Search order, highest wins:
   preference folder → `~/BioForge Materials` → embedded recipes.
   With no folder anywhere, the addon works exactly as before.

To make it permanent without the picker, copy these files into
`~/BioForge Materials/` (create the folder) — every BioForge addon
finds them there.

## Recipe file format

One file per recipe; the filename (without `.json`) is the recipe name
(`a-z 0-9 _ -`). All fields optional — omitted fields merge over the
embedded recipe of the same name, or over plain defaults for a new name:

```json
{
  "label": "Carapace (glossy shell)",
  "color": [0.16, 0.10, 0.07],
  "gloss": 0.85,
  "subsurface": 0.05,
  "clearcoat": 0.9,
  "transmission": 0.0,
  "emission": [0, 0, 0],
  "emission_strength": 0.0
}
```

- `color` / `emission`: RGB, 0–1 each. `gloss`: 0 matte … 1 wet mirror.
  `subsurface`, `clearcoat`, `transmission`: 0–1. `emission_strength`: 0+.
- Embedded names you can override: `carapace`, `bark`, `moss`, `leaf`,
  `vine`, `membrane`, `resin`, `bone`, `vein`, `petal`, `skin`,
  `slick_skin`, `sap`, `husk`, `thorn`, `rot`, `nectar` (the last six
  cover slippery/sticky/crunchy/pokey/stinky/drippy). Sample JSONs for
  them sit beside this README.
  Overrides keep their Gloss/Colour/Subsurface sliders; the JSON value
  is pushed into the sliders when the file first loads (unless you
  already moved that slider) and whenever the file changes. Deleting
  the file reverts untouched sliders to the embedded look.
- A new name (like `glowcap.json` here) creates a new recipe. It shows
  in the accordion read-only — Blender can't add sliders for a name
  discovered at runtime — and applies from the JSON on build/reload.
- One file may also hold several recipes:
  `{"recipes": {"carapace": {...}, "moss": {...}}}`.
- Bad JSON or bad fields are skipped and reported in the accordion;
  the rest still load.

## Tagging (smart accordion)

Every generated object is tagged at build time with `bf_component`
(what the part is), `bf_feel` (the 13 canonical feels, `FEELS.md`) and `bf_recipe` (material recipe) — builders do this with
`bf_tag_object()`. The Materials accordion shows only components
present, counted from tagged objects in the scene only: unused
materials never count, and neither do material tags on untagged
objects. Undefined components get a sensible heuristic feel and are
reported via `bf_undefined_components()`.

Nothing tagged yet (before first build) shows every recipe so dials can
be pre-tuned; the **Show all** checkbox overrides the present-only view.
