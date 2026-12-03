"""Generate every VeilCast image asset from the master logo (veilcast/assets/icons/veilcast-logo.svg).

Outputs (relative to the given output root):
  ManifestAssets/            unscaled tiles referenced by AppxManifest.xml
  ManifestAssets/hidpi/      scale-/targetsize-qualified tiles (only for builds that run makepri)
  Icons/                     .ico, PNG icon sizes, Store 300x300 tile icon
  Logos/                     logo PNG/SVG, light/dark lockups, wordmarks, box art
  Promotional/               poster art, super hero art, feature graphics (en/ar)

usage: python make_assets.py <out_root>
"""
from __future__ import annotations

import io
import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
    QRadialGradient,
)

ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "veilcast" / "assets" / "icons" / "veilcast-logo.svg"
FONTS = ROOT / "veilcast" / "assets" / "fonts"

TAG = {
    "en": ("VeilCast", "Share your screen, not your secrets", "Live privacy veils for presentations, meetings and recordings"),
    "ar": ("سِتر كاست", "شارك شاشتك لا أسرارك", "ستائر خصوصية حيّة للعروض والاجتماعات والتسجيلات"),
}


def svg_png(size_w: int, size_h: int | None = None, src: Path = LOGO) -> QImage:
    data = subprocess.check_output(["rsvg-convert", "-w", str(size_w), "-h", str(size_h or size_w), str(src)])
    img = QImage()
    img.loadFromData(data, "PNG")
    return img.convertToFormat(QImage.Format_ARGB32_Premultiplied)


def canvas(w: int, h: int, transparent: bool = True) -> QImage:
    img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent if transparent else QColor("#FFFFFF"))
    return img


def font(px: int, bold: bool = False, arabic: bool = False) -> QFont:
    f = QFont()
    f.setFamilies(["Noto Sans Arabic UI", "Inter"] if arabic else ["Inter", "Noto Sans Arabic UI"])
    f.setPixelSize(px)
    f.setWeight(QFont.Bold if bold else QFont.Normal)
    return f


def centered_logo(w: int, h: int, logo_px: int) -> QImage:
    img = canvas(w, h)
    p = QPainter(img)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    lg = svg_png(logo_px)
    p.drawImage(int((w - logo_px) / 2), int((h - logo_px) / 2), lg)
    p.end()
    return img


def brand_bg(p: QPainter, r: QRectF, dark: bool = True) -> None:
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    if dark:
        g.setColorAt(0, QColor("#1B1840"))
        g.setColorAt(0.55, QColor("#100F24"))
        g.setColorAt(1, QColor("#0A0A14"))
    else:
        g.setColorAt(0, QColor("#F4F2FF"))
        g.setColorAt(1, QColor("#E6E2FF"))
    p.fillRect(r, g)
    rg = QRadialGradient(QPointF(r.width() * 0.78, r.height() * 0.2), r.width() * 0.6)
    rg.setColorAt(0, QColor(124, 108, 255, 90 if dark else 60))
    rg.setColorAt(1, QColor(124, 108, 255, 0))
    p.fillRect(r, rg)
    rg2 = QRadialGradient(QPointF(r.width() * 0.15, r.height() * 0.9), r.width() * 0.5)
    rg2.setColorAt(0, QColor(43, 212, 168, 55 if dark else 40))
    rg2.setColorAt(1, QColor(43, 212, 168, 0))
    p.fillRect(r, rg2)


def draw_window(p: QPainter, r: QRectF, veiled: bool, accent: str = "#FFFFFF", veil: str = "mint") -> None:
    """Abstract window shape (no text) used in promotional art."""
    path = QPainterPath()
    rad = r.height() * 0.06
    path.addRoundedRect(r, rad, rad)
    p.save()
    p.setClipPath(path)
    p.fillRect(r, QColor(accent))
    bar = QRectF(r.left(), r.top(), r.width(), r.height() * 0.12)
    p.fillRect(bar, QColor("#E9E7F7"))
    lines = 5
    for i in range(lines):
        y = r.top() + r.height() * (0.24 + i * 0.13)
        w = r.width() * (0.7 - 0.08 * (i % 3))
        p.fillRect(QRectF(r.left() + r.width() * 0.08, y, w, r.height() * 0.05), QColor("#DAD6F3"))
    if veiled:
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        if veil == "mint":
            g.setColorAt(0, QColor("#5DF2CA"))
            g.setColorAt(1, QColor("#17B98D"))
        else:
            g.setColorAt(0, QColor("#2E3242"))
            g.setColorAt(1, QColor("#1E212C"))
        p.fillRect(r, g)
        # lock glyph drawn with shapes
        cx, cy, s = r.center().x(), r.center().y(), r.height() * 0.16
        p.setPen(QPen(QColor(255, 255, 255, 235), s * 0.16, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(cx - s * 0.45, cy - s * 0.95, s * 0.9, s * 1.0), 0, 180 * 16)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 235))
        p.drawRoundedRect(QRectF(cx - s * 0.65, cy - s * 0.45, s * 1.3, s * 1.0), s * 0.18, s * 0.18)
    p.restore()


def wordmark(w: int, h: int, lang: str, dark_text: bool) -> QImage:
    img = canvas(w, h)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    lg = svg_png(h)
    ar = lang == "ar"
    name = TAG[lang][0]
    f = font(int(h * 0.52), True, ar)
    p.setFont(f)
    tw = p.fontMetrics().horizontalAdvance(name)
    total = h + int(h * 0.28) + tw
    x0 = (w - total) / 2
    if ar:
        p.drawImage(int(x0 + tw + h * 0.28), 0, lg)
        tx = x0
    else:
        p.drawImage(int(x0), 0, lg)
        tx = x0 + h + h * 0.28
    p.setPen(QColor("#141824" if dark_text else "#FFFFFF"))
    p.drawText(QRectF(tx, 0, tw + 4, h), Qt.AlignVCenter | Qt.AlignLeft, name)
    p.end()
    return img


def lockup(w: int, h: int, lang: str, dark: bool) -> QImage:
    img = canvas(w, h, transparent=False)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    brand_bg(p, QRectF(0, 0, w, h), dark)
    wm = wordmark(int(w * 0.8), int(h * 0.22), lang, not dark)
    p.drawImage(int(w * 0.1), int(h * 0.3), wm)
    p.setPen(QColor("#C8C9DA" if dark else "#4F5669"))
    p.setFont(font(int(h * 0.055), False, lang == "ar"))
    p.drawText(QRectF(0, h * 0.58, w, h * 0.1), Qt.AlignCenter, TAG[lang][1])
    p.end()
    return img


def box_art(size: int, lang: str) -> QImage:
    img = canvas(size, size, transparent=False)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    brand_bg(p, QRectF(0, 0, size, size), True)
    lg = svg_png(int(size * 0.42))
    p.drawImage(int(size * 0.29), int(size * 0.17), lg)
    ar = lang == "ar"
    p.setPen(QColor("#FFFFFF"))
    p.setFont(font(int(size * 0.085), True, ar))
    p.drawText(QRectF(0, size * 0.63, size, size * 0.12), Qt.AlignCenter, TAG[lang][0])
    p.setPen(QColor("#BFC2DA"))
    p.setFont(font(int(size * 0.036), False, ar))
    p.drawText(QRectF(size * 0.08, size * 0.76, size * 0.84, size * 0.1), Qt.AlignCenter | Qt.TextWordWrap, TAG[lang][1])
    p.end()
    return img


def poster_art(w: int, h: int, lang: str) -> QImage:
    img = canvas(w, h, transparent=False)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    brand_bg(p, QRectF(0, 0, w, h), True)
    # three stacked windows, two veiled
    draw_window(p, QRectF(w * 0.12, h * 0.1, w * 0.62, h * 0.26), False)
    draw_window(p, QRectF(w * 0.28, h * 0.22, w * 0.6, h * 0.26), True, veil="mint")
    draw_window(p, QRectF(w * 0.18, h * 0.36, w * 0.56, h * 0.22), True, veil="graphite")
    lg = svg_png(int(w * 0.2))
    p.drawImage(int(w * 0.4), int(h * 0.62), lg)
    ar = lang == "ar"
    p.setPen(QColor("#FFFFFF"))
    p.setFont(font(int(w * 0.095), True, ar))
    p.drawText(QRectF(0, h * 0.74, w, h * 0.08), Qt.AlignCenter, TAG[lang][0])
    p.setPen(QColor("#BFC2DA"))
    p.setFont(font(int(w * 0.042), False, ar))
    p.drawText(QRectF(w * 0.08, h * 0.83, w * 0.84, h * 0.1), Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, TAG[lang][1])
    p.end()
    return img


def super_hero(w: int, h: int) -> QImage:
    """16:9 hero art: no text and no logo; the lower-left third is kept calm for the Store's title overlay."""
    img = canvas(w, h, transparent=False)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    brand_bg(p, QRectF(0, 0, w, h), True)
    s = w / 3840
    draw_window(p, QRectF(1700 * s, 260 * s, 1500 * s, 900 * s), False)
    draw_window(p, QRectF(2350 * s, 700 * s, 1250 * s, 760 * s), True, veil="mint")
    draw_window(p, QRectF(1950 * s, 1180 * s, 1000 * s, 620 * s), True, veil="graphite")
    draw_window(p, QRectF(3000 * s, 1500 * s, 640 * s, 420 * s), True, veil="mint")
    p.end()
    return img


def feature_graphic(w: int, h: int, lang: str) -> QImage:
    img = canvas(w, h, transparent=False)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    brand_bg(p, QRectF(0, 0, w, h), True)
    ar = lang == "ar"
    text_x = w * 0.52 if ar else w * 0.06
    art_x = w * 0.06 if ar else w * 0.56
    draw_window(p, QRectF(art_x, h * 0.16, w * 0.3, h * 0.42), False)
    draw_window(p, QRectF(art_x + w * 0.08, h * 0.36, w * 0.3, h * 0.42), True, veil="mint")
    lg = svg_png(int(h * 0.2))
    align = Qt.AlignRight if ar else Qt.AlignLeft
    if ar:
        p.drawImage(int(w * 0.94 - h * 0.2), int(h * 0.14), lg)
    else:
        p.drawImage(int(text_x), int(h * 0.14), lg)
    p.setPen(QColor("#FFFFFF"))
    p.setFont(font(int(h * 0.12), True, ar))
    p.drawText(QRectF(text_x, h * 0.4, w * 0.42, h * 0.16), align | Qt.AlignVCenter, TAG[lang][0])
    p.setPen(QColor("#C8C9DA"))
    p.setFont(font(int(h * 0.05), False, ar))
    p.drawText(QRectF(text_x, h * 0.58, w * 0.42, h * 0.3), align | Qt.AlignTop | Qt.TextWordWrap, TAG[lang][2])
    p.end()
    return img


def save(img: QImage, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    assert img.save(str(path), "PNG"), path


def main(out: Path) -> None:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    for f in FONTS.glob("*.[ot]tf"):
        QFontDatabase.addApplicationFont(str(f))

    man = out / "ManifestAssets"
    # unscaled tiles (no resources.pri needed); logo occupies most of the tile
    save(svg_png(44), man / "Square44x44Logo.png")
    save(svg_png(50), man / "StoreLogo.png")
    save(centered_logo(71, 71, 60), man / "SmallTile.png")
    save(centered_logo(150, 150, 104), man / "Square150x150Logo.png")
    save(centered_logo(310, 150, 104), man / "Wide310x150Logo.png")
    save(centered_logo(310, 310, 200), man / "LargeTile.png")
    save(centered_logo(620, 300, 200), man / "SplashScreen.png")
    # qualified high-DPI variants (used only when the build runs makepri)
    hd = man / "hidpi"
    for sc in (100, 125, 150, 200, 400):
        k = sc / 100
        save(svg_png(round(44 * k)), hd / f"Square44x44Logo.scale-{sc}.png")
        save(svg_png(round(50 * k)), hd / f"StoreLogo.scale-{sc}.png")
        save(centered_logo(round(71 * k), round(71 * k), round(60 * k)), hd / f"SmallTile.scale-{sc}.png")
        save(centered_logo(round(150 * k), round(150 * k), round(104 * k)), hd / f"Square150x150Logo.scale-{sc}.png")
        save(centered_logo(round(310 * k), round(150 * k), round(104 * k)), hd / f"Wide310x150Logo.scale-{sc}.png")
        save(centered_logo(round(310 * k), round(310 * k), round(200 * k)), hd / f"LargeTile.scale-{sc}.png")
        save(centered_logo(round(620 * k), round(300 * k), round(200 * k)), hd / f"SplashScreen.scale-{sc}.png")
    for ts in (16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256):
        im = svg_png(ts)
        save(im, hd / f"Square44x44Logo.targetsize-{ts}.png")
        save(im, hd / f"Square44x44Logo.targetsize-{ts}_altform-unplated.png")
        save(im, hd / f"Square44x44Logo.targetsize-{ts}_altform-lightunplated.png")

    icons = out / "Icons"
    for s in (16, 24, 32, 48, 64, 128, 256, 512, 1024):
        save(svg_png(s), icons / f"VeilCast-{s}.png")
    save(svg_png(300), icons / "StoreAppTileIcon_300x300.png")
    shutil.copy(ROOT / "veilcast" / "assets" / "icons" / "VeilCast.ico", icons / "VeilCast.ico")

    logos = out / "Logos"
    shutil.copy(LOGO, logos / "VeilCast-logo.svg") if logos.exists() else (logos.mkdir(parents=True), shutil.copy(LOGO, logos / "VeilCast-logo.svg"))
    save(svg_png(2048), logos / "VeilCast-logo-2048.png")
    for lang in ("en", "ar"):
        save(lockup(2400, 1200, lang, False), logos / f"VeilCast-lockup-light-{lang}.png")
        save(lockup(2400, 1200, lang, True), logos / f"VeilCast-lockup-dark-{lang}.png")
        save(wordmark(1600, 300, lang, True), logos / f"VeilCast-wordmark-on-light-{lang}.png")
        save(wordmark(1600, 300, lang, False), logos / f"VeilCast-wordmark-on-dark-{lang}.png")
        save(box_art(2160, lang), logos / f"BoxArt_1x1_2160x2160_{lang}.png")

    promo = out / "Promotional"
    for lang in ("en", "ar"):
        save(poster_art(1440, 2160, lang), promo / f"PosterArt_2x3_1440x2160_{lang}.png")
        save(feature_graphic(1200, 630, lang), promo / f"FeatureGraphic_1200x630_{lang}.png")
        save(feature_graphic(1920, 1080, lang), promo / f"PromoBanner_1920x1080_{lang}.png")
    save(super_hero(3840, 2160), promo / "SuperHeroArt_16x9_3840x2160.png")
    save(super_hero(1920, 1080), promo / "SuperHeroArt_16x9_1920x1080.png")
    print("assets written to", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
