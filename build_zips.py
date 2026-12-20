#!/usr/bin/env python3
"""Build installable Blender addon zips from the single-module scripts.

Each addon script is self-contained (shared libraries are embedded by the
sync step), so a zip is just that one module at the archive root.
Usage: python3 build_zips.py [output-dir]   (default: dist/)
"""
import pathlib
import sys
import zipfile

# zip name -> (source script, arcname inside zip). Arcnames are the
# installed module names docs/tests expect (bioforge_weird_*.py),
# not the make_*.py source names.
ADDONS = {
    "bioforge-weird-iris-portal-addon.zip": (
        "addons/weird-iris/make_weird_iris_portal.py",
        "bioforge_weird_iris_portal.py"),
    "bioforge-weird-gauntlet-addon.zip": (
        "addons/weird-gauntlet/make_weird_gauntlet.py",
        "bioforge_weird_gauntlet.py"),
    "bioforge-weird-overgrowth-addon.zip": (
        "addons/weird-overgrowth/make_weird_overgrowth.py",
        "bioforge_weird_overgrowth.py"),
    "bioforge-weird-forge-addon.zip": (
        "addons/weird-forge/make_weird_forge.py",
        "bioforge_weird_forge.py"),
    "bioforge-weird-homestead-addon.zip": (
        "addons/weird-homestead/make_weird_homestead.py",
        "bioforge_weird_homestead.py"),
    "bioforge-weird-critter-addon.zip": (
        "addons/weird-critter/make_weird_critter.py",
        "bioforge_weird_critter.py"),
    "bioforge-weird-storage-pod-addon.zip": (
        "addons/weird-storage-pod/make_weird_storage_pod.py",
        "bioforge_weird_storage_pod.py"),
    "bioforge-weird-goggles-addon.zip": (
        "addons/weird-goggles/make_weird_goggles.py",
        "bioforge_weird_goggles.py"),
    "bioforge-genre-reroll-addon.zip": (
        "addons/genre-reroll/make_genre_reroll.py",
        "bioforge_genre_reroll.py"),
}


def main() -> int:
    root = pathlib.Path(__file__).resolve().parent
    out = root / (sys.argv[1] if len(sys.argv) > 1 else "dist")
    out.mkdir(parents=True, exist_ok=True)
    for zip_name, (script, arcname) in ADDONS.items():
        src = root / script
        if not src.is_file():
            print(f"MISSING {script}")
            return 1
        target = out / zip_name
        if target.exists():
            target.unlink()  # never append to a stale archive
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.write(src, arcname=arcname)
        print(f"{zip_name}  {target.stat().st_size} bytes  <- {script}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
