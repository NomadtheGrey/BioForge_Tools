#!/usr/bin/env bash
# manifest -> Blender GLB + sidecar (recipe receipt) -> Godot bench
# verify + day/torch pictures -> contact sheet (pictures-first review)
# -> .b64 twins for GitHub WIP. Keepers only stay in assets/; merge
# wip -> main only on Adam's explicit word.
# Usage: BLENDER=... GODOT=... pipe/run_pipe.sh assets/weird-forge/manifest.json
set -euo pipefail
cd "$(dirname "$0")/.."
MANIFEST="${1:?manifest path}"; OUT="$(dirname "$MANIFEST")"
PIECE="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["piece"])' "$MANIFEST")"
export BF_PIECE="$PIECE"
"${BLENDER:?set BLENDER}" --background --factory-startup --python pipe/drive_blender.py -- "$MANIFEST" "$OUT"
python3 pipe/verify_glb.py "$OUT"/*.glb
cp "$OUT"/*.glb godot/bench/imports/
cp pipe/bench_verify.gd pipe/bench_capture.gd godot/
"${GODOT:?set GODOT}" --headless --path godot --import
"${GODOT}" --headless --path godot --script res://bench_verify.gd
mkdir -p out
xvfb-run -a -s "-screen 0 1280x800x24" "${GODOT}" --path godot --resolution 1152x648 --script res://bench_capture.gd
cp "out/$PIECE-bench-day.png" "out/$PIECE-bench-torch.png" "$OUT/"
python3 pipe/contact_sheet.py "$OUT"
python3 pipe/encode_assets.py "$OUT"
echo "PIPE DONE $PIECE — contact sheet first: $OUT/$PIECE-contact-sheet.png"
