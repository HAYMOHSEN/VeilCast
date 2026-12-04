"""Verifies every Store asset (exists, opens, exact size, PNG) and writes StoreAssets/ASSET_INVENTORY.md.
usage: python asset_inventory.py <StoreAssets dir>"""
import struct
import sys
from pathlib import Path


def png_size(p):
    with open(p, "rb") as fh:
        h = fh.read(24)
    assert h[:8] == b"\x89PNG\r\n\x1a\n", f"{p} is not a valid PNG"
    return struct.unpack(">II", h[16:24])


RULES = [  # (glob, expected size or None, purpose, requirement)
    ("Screenshots/en/*.png", (3840, 2160), "Store screenshot, English listing (real app, 200% scaling)", "Required: 1–10 per language; desktop ≥1366×768, 4K supported"),
    ("Screenshots/ar/*.png", (3840, 2160), "Store screenshot, Arabic listing (real app, 200% scaling)", "Required: 1–10 per language"),
    ("Icons/StoreAppTileIcon_300x300.png", (300, 300), "1:1 app tile icon (Store logos)", "Recommended; Store prefers it over the package logo"),
    ("Logos/BoxArt_1x1_2160x2160_*.png", (2160, 2160), "1:1 box art (Store logos)", "Optional for apps (1080 or 2160 square)"),
    ("Promotional/PosterArt_2x3_1440x2160_*.png", (1440, 2160), "2:3 poster art (Store logos)", "Recommended (720×1080 or 1440×2160)"),
    ("Promotional/SuperHeroArt_16x9_3840x2160.png", (3840, 2160), "16:9 Super hero art, no text or logo", "Recommended (1920×1080 or 3840×2160)"),
    ("Promotional/SuperHeroArt_16x9_1920x1080.png", (1920, 1080), "16:9 Super hero art, smaller copy", "Alternative size"),
    ("Promotional/FeatureGraphic_1200x630_*.png", (1200, 630), "Website / social sharing image", "Not a Store field"),
    ("Promotional/PromoBanner_1920x1080_*.png", (1920, 1080), "Website / video thumbnail banner", "Not a Store field"),
    ("ManifestAssets/Square44x44Logo.png", (44, 44), "Package logo: taskbar, Start list", "Required by AppxManifest"),
    ("ManifestAssets/StoreLogo.png", (50, 50), "Package Store logo", "Required by AppxManifest"),
    ("ManifestAssets/SmallTile.png", (71, 71), "Small tile", "Referenced by AppxManifest"),
    ("ManifestAssets/Square150x150Logo.png", (150, 150), "Medium tile", "Required by AppxManifest"),
    ("ManifestAssets/Wide310x150Logo.png", (310, 150), "Wide tile", "Referenced by AppxManifest"),
    ("ManifestAssets/LargeTile.png", (310, 310), "Large tile", "Referenced by AppxManifest"),
    ("ManifestAssets/SplashScreen.png", (620, 300), "Splash screen image", "Referenced by AppxManifest"),
    ("ManifestAssets/hidpi/*.png", None, "Scale/target-size variants for builds that run makepri (-HighDpiAssets)", "Optional"),
    ("Icons/VeilCast-*.png", None, "App icon PNG sizes 16–1024", "Branding"),
    ("Logos/VeilCast-logo-2048.png", (2048, 2048), "Master logo, transparent", "Branding"),
    ("Logos/VeilCast-lockup-*.png", (2400, 1200), "Logo + name + tagline on light/dark", "Branding"),
    ("Logos/VeilCast-wordmark-*.png", (1600, 300), "Horizontal wordmark, transparent, for light/dark backgrounds", "Branding"),
]


def main(root: Path) -> int:
    rows, problems, seen = [], [], set()
    for pattern, size, purpose, req in RULES:
        files = sorted(root.glob(pattern))
        if not files:
            problems.append(f"missing: {pattern}")
        for f in files:
            seen.add(f)
            w, h = png_size(f)
            ok = size is None or (w, h) == tuple(size)
            if not ok:
                problems.append(f"{f.relative_to(root)} is {w}x{h}, expected {size[0]}x{size[1]}")
            rows.append((str(f.relative_to(root)), f"{w}×{h}", "PNG", purpose, req, "Ready" if ok else "CHECK"))
    for extra in ("Icons/VeilCast.ico", "Logos/VeilCast-logo.svg"):
        f = root / extra
        if f.exists():
            rows.append((extra, "16–256 (10 sizes)" if extra.endswith(".ico") else "vector", f.suffix[1:].upper(),
                         "Executable icon" if extra.endswith(".ico") else "Master logo (vector)", "Branding", "Ready"))
        else:
            problems.append(f"missing {extra}")
    md = ["# VeilCast — Store asset inventory", "",
          "Generated and checked by `Source/tools/asset_inventory.py` (file exists, valid PNG, exact pixel size).", "",
          "| File | Size (px) | Format | Purpose | Store requirement | Status |", "| --- | --- | --- | --- | --- | --- |"]
    hidpi = [r for r in rows if r[0].startswith("ManifestAssets/hidpi/")]
    for r in rows:
        if r in hidpi:
            continue
        md.append("| " + " | ".join(r) + " |")
    md.append(f"| ManifestAssets/hidpi/ ({len(hidpi)} files) | various | PNG | scale-100…400 and targetsize-16…256 (plated, unplated, light-unplated) | Optional, needs makepri | Ready |")
    md += ["", f"Total files checked: {len(rows)}. Problems: {len(problems)}."]
    (root / "ASSET_INVENTORY.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for p in problems:
        print("PROBLEM:", p)
    print(f"{len(rows)} files checked, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
