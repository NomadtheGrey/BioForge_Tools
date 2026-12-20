#!/usr/bin/env python3
# Binary GLB/PNG ride GitHub as base64 text (connector is UTF-8 only).
# Encode in place: python3 pipe/encode_assets.py assets/weird-forge
# Inverse of decode_assets.py; reconstructed files are byte-identical.
import base64, hashlib, pathlib, sys
for folder in sys.argv[1:] or ["assets"]:
    for f in sorted(pathlib.Path(folder).rglob("*")):
        if f.is_file() and f.suffix in (".glb", ".png"):
            data = f.read_bytes()
            out = pathlib.Path(str(f) + ".b64")
            out.write_text(base64.b64encode(data).decode())
            print(out, len(data), hashlib.sha256(data).hexdigest())
