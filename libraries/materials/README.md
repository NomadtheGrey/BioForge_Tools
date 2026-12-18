# BioForge Materials — shared snap-on library (runtime, v2.3.0)

Canonical: `bioforge_materials.py`. Recipes defined once: carapace (glossy
clearcoat), bark, moss, leaf, vine, membrane (wet), resin (translucent),
bone (satin), vein glow, petal, skin, plus feel-coverage recipes
slick_skin (slippery), sap (sticky), husk (crunchy), thorn (pokey),
rot (stinky cue), nectar (drippy cue) — all 13 canonical feels
(`FEELS.md`) map here. Effect-family stinky/drippy: colour/material
cue only, Blender tags and Godot performs. Each gets Gloss / Colour / Subsurface
dials in an identical Materials accordion in every Weird addon.

Packaging: `sync_materials.py` embeds the library verbatim into each addon
between BIOFORGE MATERIALS markers, so each addon zip remains one
installable file — no dependency, no install order. Edit the canonical
file, run sync, rebuild zips. Never edit the embedded copy.
(`sync_materials.py --check` reports drift without writing.)

## Export-safe materials (2026-12-18, Godot white-disc fix)

glTF cannot carry Attribute-node graphs: linked Emission Color exported
as emissiveFactor [1,1,1] (white disc in Godot), Attribute-fed Col as
white base, palette gradients as grey.

v2.3.0 (Adam GUI retest, same day): two more traps. Godot **4.7**'s
importer does not set `vertex_color_use_as_albedo` (4.8 does), so a
white baseColorFactor × COLOR_0 renders white in a plain scene; and
Blender **5.3**'s exporter folds a linked/driver Emission Strength
graph to emissiveFactor [1,1,1] (4.2 folded dim). Now Base Color =
`Col` normalized variation (final/base, HDR vein cores) × constant
base via a ShaderNodeMix MULTIPLY graph (`bf_wire_vertex_base`), which
exporters fold to baseColorFactor=base + COLOR_0=Col: plain 4.7 shows
the base colour, Blender/4.8 multiply through to final. Emission is
constant dim only — no links/drivers into Emission Color/Strength;
vein_glow/pulse_phase attributes still export for feel_office to
pulse. Export with Custom Properties + Vertex Colors on. Regression:
libraries/materials/test_export_materials.py (asserts coloured
baseColorFactor + dim emissive), plain-Godot-4.7 screenshot proof.

## Runtime recipe folders

Recipes can also live as `.json` files in a user-picked folder; they
appear in / override the accordion with no zip rebuild. Search order,
highest wins: **preference folder** (AddonPreferences picker, also shown
in the accordion; set in any one BioForge addon, honoured by all) →
**`~/BioForge Materials`** → **embedded fallback** (lean zip works alone).
The folder is re-scanned with an mtime/size cache on panel draw, build
(`bf_make_material`), and slider refresh; **Reload Materials** forces it.
Sample folder + format + tagging docs: `sample-materials/README.md`.

## Object tagging (v2.1)

Every generated object is tagged at build time with three custom props:
`bf_component` (what the part is: petal, root, chamber…), `bf_feel`
(how it feels: the 13 canonical feels in `FEELS.md`; `glossy` is
canonical, "glossy-hard" and `ouchy`→`pokey` are aliases) and
`bf_recipe` (its material recipe; `bf_material` is a legacy alias).
`bf_tag_object(obj, recipe, owner, component)` writes all three;
`bf_tag_collection(coll, owner)` is the safety net for anything a
builder forgot. Components with no defined feel get a sensible
keyword-heuristic feel via `bf_feel_for()` and are recorded in
`bf_undefined_components()` for reporting — undefined is OK, untagged
is not. New parts slot into a feel; no new plumbing.

Smart GUI: the accordion shows only components present in the scene,
counted from **tagged objects only** — unused materials in `bpy.data`
never count, and neither do material tags on untagged objects.
Pre-build (nothing tagged) shows all; **Show all** overrides.

Known limit: a brand-new folder-only recipe name cannot gain RNA sliders
at runtime (Blender registers dials with the props class), so it draws
read-only from its JSON and applies on build/reload. Overrides of the 17
embedded names always have sliders — `bf_material_annotations()` with no
recipe list pre-registers all of them.

Defaults preserve the established look: carapace/resin glossy, plants matte.

Test: `test_runtime_materials.py` (headless Blender, see its header).
