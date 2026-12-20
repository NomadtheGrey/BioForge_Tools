#!/usr/bin/env python3
# Binary GLB/PNG ride GitHub as base64 text (connector is UTF-8 only).
# Encode in place: python3 pipe/encode_assets.py assets/weird-forge
# Inverse of decode_assets.py; reconstructed files are byte-identical.
# Oversized twins split into .b64.1/.b64.2/... parts (GitHub push body
# cap); decode_assets.py joins them back in order.
import base64, hashlib, pathlib, sys
CHUNK = 3_000_000
for folder in sys.argv[1:] or ["assets"]:
    for f in sorted(pathlib.Path(folder).rglob("*")):
        if f.is_file() and f.suffix in (".glb", ".png"):
            data = f.read_bytes()
            text = base64.b64encode(data).decode()
            for old in pathlib.Path(str(f) + ".b64").parent.glob(f.name + ".b64*"):
                old.unlink()
            if len(text) <= CHUNK:
                out = pathlib.Path(str(f) + ".b64")
                out.write_text(text)
                print(out, len(data), hashlib.sha256(data).hexdigest())
            else:
                parts = [text[i:i + CHUNK] for i in range(0, len(text), CHUNK)]
                for n, part in enumerate(parts, 1):
                    out = pathlib.Path(f"{f}.b64.{n}")
                    out.write_text(part)
                    print(out, len(part))
                print(f, len(data), hashlib.sha256(data).hexdigest(),
                      f"split into {len(parts)} parts")
