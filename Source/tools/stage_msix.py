"""Stage the MSIX package folder and check it before packing.

Creates <stage>/AppxManifest.xml, <stage>/Assets/*.png and <stage>/VeilCast/ (the
PyInstaller output), then verifies: every file the manifest names exists,
tile images have the required pixel sizes, the version is four numbers ending
in .0 for Store submission, identity tokens are filled, no stray files.

usage: python stage_msix.py <pyinstaller_dist_folder> <manifest_assets_folder> <stage_dir>
       [--identity-name NAME] [--publisher CN=...] [--publisher-display-name NAME]
       [--display-name NAME] [--version 1.0.0.0] [--hidpi]
"""
from __future__ import annotations

import argparse
import re
import shutil
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "packaging" / "AppxManifest.template.xml"

DEFAULTS = {
    "identity_name": "Jotech.VeilCast",
    "publisher": "CN=73B709AB-BF94-4318-AE43-BAAA136F59D9",
    "publisher_display_name": "Jotech",
    "display_name": "VeilCast",
    "version": "1.0.0.0",
}

SIZES = {
    "Square44x44Logo.png": (44, 44), "StoreLogo.png": (50, 50), "SmallTile.png": (71, 71),
    "Square150x150Logo.png": (150, 150), "Wide310x150Logo.png": (310, 150), "LargeTile.png": (310, 310),
    "SplashScreen.png": (620, 300),
}


def png_size(p: Path):
    with open(p, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{p.name} is not a PNG")
    return struct.unpack(">II", head[16:24])


def stage(dist: Path, assets: Path, out: Path, a) -> None:
    exe = dist / "VeilCast.exe"
    if not exe.exists():
        raise SystemExit(f"missing {exe} - build with PyInstaller first")
    if out.is_symlink() or out.is_junction() or any(
        out.resolve().is_relative_to(p.resolve()) or p.resolve().is_relative_to(out.resolve())
        for p in (dist, assets)
    ):
        raise SystemExit("stage must be separate from the input folders")
    if out.exists() and any(out.iterdir()):
        if out.resolve() != HERE.parent / "build" / "msix" or not (out / "AppxManifest.xml").is_file():
            raise SystemExit("choose a new empty staging directory")
        shutil.rmtree(out)
    (out / "Assets").mkdir(parents=True)
    shutil.copytree(dist, out / "VeilCast")
    for name in SIZES:
        shutil.copy(assets / name, out / "Assets" / name)
    if a.hidpi:
        for f in (assets / "hidpi").glob("*.png"):
            shutil.copy(f, out / "Assets" / f.name)
    xml = TEMPLATE.read_text(encoding="utf-8")
    for key in DEFAULTS:
        xml = xml.replace("{{" + key.upper() + "}}", getattr(a, key))
    (out / "AppxManifest.xml").write_text(xml, encoding="utf-8")


def verify(out: Path) -> list:
    problems = []
    man = (out / "AppxManifest.xml").read_text(encoding="utf-8")
    if "{{" in man:
        problems.append("manifest still contains {{tokens}}")
    root = ET.fromstring(man)
    ns = {"m": "http://schemas.microsoft.com/appx/manifest/foundation/windows10"}
    ident = root.find("m:Identity", ns)
    ver = ident.get("Version")
    if not re.fullmatch(r"\d+\.\d+\.\d+\.0", ver or ""):
        problems.append(f"version {ver} must be four numbers ending in .0 for the Store")
    if not re.fullmatch(r"[A-Za-z0-9.\-]{3,50}", ident.get("Name") or ""):
        problems.append("identity name has invalid characters")
    if not (ident.get("Publisher") or "").startswith("CN="):
        problems.append("publisher must start with CN=")
    for ref in set(re.findall(r'="(Assets\\[^"]+|VeilCast\\[^"]+)"', man)) | set(re.findall(r">(Assets\\[^<]+)<", man)):
        if not (out / ref.replace("\\", "/")).exists():
            problems.append(f"manifest names a missing file: {ref}")
    for name, size in SIZES.items():
        got = png_size(out / "Assets" / name)
        if got != size:
            problems.append(f"{name} is {got[0]}x{got[1]}, expected {size[0]}x{size[1]}")
    for junk in list(out.rglob("*.pdb")) + list(out.rglob("__pycache__")) + list(out.rglob("*.log")):
        problems.append(f"unexpected file in package: {junk.relative_to(out)}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dist", type=Path)
    ap.add_argument("assets", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--identity-name", default=DEFAULTS["identity_name"])
    ap.add_argument("--publisher", default=DEFAULTS["publisher"])
    ap.add_argument("--publisher-display-name", default=DEFAULTS["publisher_display_name"])
    ap.add_argument("--display-name", default=DEFAULTS["display_name"])
    ap.add_argument("--version", default=DEFAULTS["version"])
    ap.add_argument("--hidpi", action="store_true", help="also copy scale-/targetsize- assets (needs makepri)")
    a = ap.parse_args(argv)
    stage(a.dist, a.assets, a.out, a)
    problems = verify(a.out)
    for p in problems:
        print("PROBLEM:", p)
    files = sum(1 for f in a.out.rglob("*") if f.is_file())
    size = sum(f.stat().st_size for f in a.out.rglob("*") if f.is_file())
    print(f"staged {files} files, {size / 1e6:.1f} MB at {a.out}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
