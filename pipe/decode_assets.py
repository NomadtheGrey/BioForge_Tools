#!/usr/bin/env python3
# Binary GLB/PNG ride GitHub as base64 text (connector is UTF-8 only).
# Decode in place: python3 pipe/decode_assets.py assets/weird-forge
# Reconstructed files are byte-identical; sidecar sha256 is the check.
# Oversized twins arrive as .b64.1/.b64.2/... parts; joined in order.
import base64, hashlib, pathlib, re, sys
for folder in sys.argv[1:] or ["assets"]:
    root = pathlib.Path(folder)
    for f in sorted(root.rglob("*.b64")):
        data = base64.b64decode(f.read_text())
        out = f.with_suffix("")
        out.write_bytes(data)
        print(out, len(data), hashlib.sha256(data).hexdigest())
    groups = {}
    for f in root.rglob("*.b64.*"):
        m = re.match(r"^(.*\.b64)\.(\d+)$", str(f))
        if m:
            groups.setdefault(m.group(1), []).append((int(m.group(2)), f))
    for base, parts in sorted(groups.items()):
        text = "".join(f.read_text() for _, f in sorted(parts))
        data = base64.b64decode(text)
        out = pathlib.Path(base).with_suffix("")
        out.write_bytes(data)
        print(out, len(data), hashlib.sha256(data).hexdigest(),
              f"from {len(parts)} parts")
