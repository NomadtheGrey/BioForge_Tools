#!/usr/bin/env python3
"""Embed canonical bioforge_materials.py into each Weird addon between
BIOFORGE MATERIALS markers, keeping each addon a single installable file
(embedded recipes are the runtime fallback; folder JSON overrides them).
Run after editing bioforge_materials.py, then rebuild addon zips.
--check reports drift without writing (exit 1 if any addon is stale)."""
import pathlib, re, sys

HERE = pathlib.Path(__file__).parent
LIB = (HERE / "bioforge_materials.py").read_text()
ADDONS = [
    HERE.parent.parent / "addons/weird-iris/make_weird_iris_portal.py",
    HERE.parent.parent / "addons/weird-gauntlet/make_weird_gauntlet.py",
    HERE.parent.parent / "addons/weird-overgrowth/make_weird_overgrowth.py",
    HERE.parent.parent / "addons/weird-forge/make_weird_forge.py",
    HERE.parent.parent / "addons/weird-homestead/make_weird_homestead.py",
    HERE.parent.parent / "addons/weird-storage-pod/make_weird_storage_pod.py",
]
BEGIN = "# === BIOFORGE MATERIALS BEGIN (synced from bioforge_materials.py; edit there) ==="
END = "# === BIOFORGE MATERIALS END ==="
assert BEGIN not in LIB and END not in LIB, "library must not contain sync markers"
block = f"{BEGIN}\n{LIB.rstrip()}\n{END}"
version = re.search(r'BF_MATERIALS_VERSION = "([^"]+)"', LIB).group(1)
check = "--check" in sys.argv
stale = 0

for path in ADDONS:
    src = path.read_text()
    if BEGIN in src and END in src:
        new = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), block,
                     src, flags=re.S)
    else:
        print(f"SKIP (no markers yet): {path}")
        stale += 1
        continue
    if new != src:
        stale += 1
        if check:
            print(f"STALE: {path}")
        else:
            path.write_text(new)
            print(f"synced: {path}")
    else:
        print(f"current: {path}")

print(f"bioforge_materials v{version}, {len(LIB.splitlines())} lines, "
      f"{stale} stale" if check else
      f"bioforge_materials v{version}, {len(LIB.splitlines())} lines synced")
sys.exit(1 if check and stale else 0)
