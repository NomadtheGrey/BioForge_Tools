#!/usr/bin/env bash
# manifest -> GLB + sidecar -> Godot bench verify + day/torch pictures.
# Usage: BLENDER=... GODOT=... pipe/run_pipe.sh assets/weird-forge/manifest.json
set -euo pipefail
cd "$(dirname "$0")/.."
MANIFEST="${1:?manifest path}"; OUT="$(dirname "$MANIFEST")"
"${BLENDER:?set BLENDER}" --background --factory-startup --python pipe/drive_blender.py -- "$MANIFEST" "$OUT"
python3 pipe/verify_glb.py "$OUT"/*.glb
cp "$OUT"/*.glb godot/bench/imports/
cp pipe/bench_verify.gd pipe/bench_capture.gd godot/
"${GODOT:?set GODOT}" --headless --path godot --import
"${GODOT}" --headless --path godot --script res://bench_verify.gd
xvfb-run -a -s "-screen 0 1280x800x24" "${GODOT}" --path godot --resolution 1152x648 --script res://bench_capture.gd
