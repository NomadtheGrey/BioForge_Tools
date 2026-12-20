# BioForge asset pipe

Marlowe pokes Blender sliders from a manifest, exports the piece, applies
Godot feel effects on the bench, and pushes the result. Adam pulls with
GitHub Desktop and gives the verdict. Numbers stay DRAFT until his pin.

## Route

manifest.json -> Blender headless (drive_blender.py) -> GLB + sidecar.json
(the Blender recipe receipt: sliders, part feels/recipes, sizes, hashes)
-> godot/bench/imports/ + bench_verify.gd (tagged/feels/size status)
-> bench_capture.gd day + torch pictures (needs a display or Xvfb)
-> contact_sheet.py pictures-first sheet -> encode_assets.py .b64 twins
-> GitHub wip -> main only on Adam's explicit word

Run: `BLENDER=... GODOT=... pipe/run_pipe.sh assets/weird-forge/manifest.json`

Contact sheet alone (from existing bench pictures, PNG or .b64):

    python3 pipe/contact_sheet.py assets/weird-forge   # one piece
    python3 pipe/contact_sheet.py assets/*             # batch grid
    python3 pipe/contact_sheet.py --keepers-only assets/*

The sheet is the first thing reviewed: day + torch pictures big, recipe
receipt underneath, verdict tag on top. The sidecar stays the full
receipt. Same seed + same addon version reproduces the piece.

## Keepers

Each manifest carries `"verdict"`: `unreviewed` until Adam eyeballs the
contact sheet, then `keeper` or `rejected`. Only keepers stay in
assets/ and ride WIP -> main; rejected pokes live and die locally and
never reach GitHub. A batch of pokes gets one batch contact sheet, so
the verdict pass is one picture, not a folder dive.

## Outputs and the binary rule

Outputs live in `assets/<piece>/`: manifest, sidecar, bench pictures,
contact sheet, GLB. The GitHub connector is UTF-8 only, so GLB/PNG ride
as `.b64` base64 text in the same WIP -> main pipeline as everything
else. Reconstruct the real files byte-identical with:

    python3 pipe/decode_assets.py assets/weird-forge

then check the GLB sha256 against the sidecar. Git LFS is the later
lever if the repo gets fat.

## Review loop

1. Marlowe runs the pipe, pushes assets/<piece>/ to wip, reports the
   contact sheet first and what changed in plain words.
2. Adam pulls with GitHub Desktop, decodes, eyeballs the contact sheet.
3. Verdict in chat (`keeper` / `rejected` / next poke) becomes the next
   manifest edit. Merge wip -> main only on Adam's explicit word.
