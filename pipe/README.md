# BioForge asset pipe

Marlowe pokes Blender sliders from a manifest, exports the piece, applies
Godot feel effects on the bench, and pushes the result. Adam pulls with
GitHub Desktop and gives the verdict. Numbers stay DRAFT until his pin.

## Route

manifest.json -> Blender headless (drive_blender.py) -> GLB + sidecar.json
-> godot/bench/imports/ + bench_verify.gd (tagged/feels/size status)
-> bench_capture.gd day + torch pictures (needs a display or Xvfb)

Run: `BLENDER=... GODOT=... pipe/run_pipe.sh assets/weird-forge/manifest.json`

The sidecar is the receipt: sliders used, tags/feels per part, sizes in
metres, addon + materials versions and hashes, GLB sha256. Same seed +
same addon version reproduces the piece.

## Outputs and the binary rule

Outputs live in `assets/<piece>/`: manifest, sidecar, bench pictures, GLB.
The GitHub connector is UTF-8 only, so GLB/PNG ride as `.b64` base64 text
in the same WIP -> main pipeline as everything else. Reconstruct the real
files byte-identical with:

    python3 pipe/decode_assets.py assets/weird-forge

then check the GLB sha256 against the sidecar. Keep only kept variants in
assets/; rejected pokes live and die locally. Git LFS is the later lever
if the repo gets fat.

## Review loop

1. Marlowe runs the pipe, pushes assets/<piece>/ to wip, reports the bench
   status line and what changed in plain words.
2. Adam pulls with GitHub Desktop, decodes, eyeballs the bench pictures.
3. Verdict in chat becomes the next manifest edit. Merge wip -> main only
   on Adam's explicit word.
