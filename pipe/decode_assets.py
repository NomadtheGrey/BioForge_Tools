#!/usr/bin/env python3
# Binary GLB/PNG ride GitHub as base64 text (connector is UTF-8 only).
# Decode in place: python3 pipe/decode_assets.py assets/weird-forge
# Reconstructed files are byte-identical; sidecar sha256 is the check.
import base64, hashlib, pathlib, sys
for folder in sys.argv[1:] or ["assets"]:
    for f in pathlib.Path(folder).rglob("*.b64"):
        data = base64.b64decode(f.read_text())
        out = f.with_suffix("")
        out.write_bytes(data)
        print(out, len(data), hashlib.sha256(data).hexdigest())
