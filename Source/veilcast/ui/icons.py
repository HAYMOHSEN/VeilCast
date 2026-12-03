"""Line icons (drawn for VeilCast) and the app logo, rendered from SVG at any size."""
from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_P = {
    "home": '<path d="M3.5 10.5 12 4l8.5 6.5V19a1.5 1.5 0 0 1-1.5 1.5h-4.5v-6h-5v6H5A1.5 1.5 0 0 1 3.5 19z"/>',
    "windows": '<rect x="3" y="8" width="13" height="11" rx="2"/><path d="M8 8V6a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-3"/>',
    "scan": '<path d="M4 8V5.5A1.5 1.5 0 0 1 5.5 4H8M16 4h2.5A1.5 1.5 0 0 1 20 5.5V8M20 16v2.5a1.5 1.5 0 0 1-1.5 1.5H16M8 20H5.5A1.5 1.5 0 0 1 4 18.5V16M8 10h8M8 14h5"/>',
    "bolt": '<path d="M13 3 5 13.5h6.5L11 21l8-10.5h-6.5z"/>',
    "palette": '<path d="M12 3.5a8.5 8.5 0 1 0 0 17c1 0 1.7-.8 1.7-1.7 0-.5-.2-.9-.5-1.2a1.7 1.7 0 0 1 1.3-2.8h2.1A3.9 3.9 0 0 0 20.5 11c0-4.2-3.8-7.5-8.5-7.5z"/><circle cx="7.8" cy="11" r="1" fill="currentColor"/><circle cx="10.5" cy="7.5" r="1" fill="currentColor"/><circle cx="15" cy="7.8" r="1" fill="currentColor"/>',
    "sliders": '<path d="M4 7h9M17 7h3M4 12h3M11 12h9M4 17h11M19 17h1"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="17" r="2"/>',
    "shield": '<path d="M12 3.2 19 6v5.3c0 4.3-2.9 7.9-7 9.5-4.1-1.6-7-5.2-7-9.5V6z"/>',
    "shield_check": '<path d="M12 3.2 19 6v5.3c0 4.3-2.9 7.9-7 9.5-4.1-1.6-7-5.2-7-9.5V6z"/><path d="m8.8 12 2.2 2.2 4.3-4.4"/>',
    "shield_off": '<path d="M12 3.2 19 6v5.3c0 4.3-2.9 7.9-7 9.5-4.1-1.6-7-5.2-7-9.5V6z"/><path d="M9.5 9.5l5 5M14.5 9.5l-5 5"/>',
    "curtain": '<path d="M3 4h18M5.5 4v15.5c2.2 0 4.2-1.3 5-3.3C10.5 11.8 8.6 7.6 5.5 4M18.5 4v15.5c-2.2 0-4.2-1.3-5-3.3.1-4.4 1.9-8.6 5-12.2"/>',
    "pip": '<rect x="3" y="5" width="18" height="14" rx="2"/><rect x="12" y="11.5" width="6.5" height="5" rx="1"/>',
    "eye": '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
    "eye_off": '<path d="M4 4l16 16M10.6 6a9.6 9.6 0 0 1 1.4-.1c6 0 9.5 6.1 9.5 6.1a17 17 0 0 1-2.6 3.3M6.6 7.1C4 8.9 2.5 12 2.5 12s3.5 6.5 9.5 6.5a9 9 0 0 0 4.2-1M9.9 10a3 3 0 0 0 4.2 4.2"/>',
    "flask": '<path d="M9 3.5h6M10 3.5v5.8l-4.8 8.4A2 2 0 0 0 7 20.5h10a2 2 0 0 0 1.8-2.8L14 9.3V3.5M7.6 15h8.8"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "trash": '<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l.9 12.2A1.5 1.5 0 0 0 8.9 20.5h6.2a1.5 1.5 0 0 0 1.5-1.3L17.5 7"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "refresh": '<path d="M19.5 12a7.5 7.5 0 1 1-2.2-5.3M19.5 4.5v4h-4"/>',
    "lock": '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
    "info": '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5M12 8h.01"/>',
    "warn": '<path d="M12 4 21 19.5H3z"/><path d="M12 10v4.5M12 17h.01"/>',
    "keyboard": '<rect x="2.5" y="6" width="19" height="12" rx="2"/><path d="M6.5 10h.01M10 10h.01M14 10h.01M17.5 10h.01M7.5 14h9"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "external": '<path d="M14 4h6v6M20 4l-9 9M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6H10"/>',
    "folder": '<path d="M3.5 7A1.5 1.5 0 0 1 5 5.5h4l2 2h8A1.5 1.5 0 0 1 20.5 9v8.5A1.5 1.5 0 0 1 19 19H5a1.5 1.5 0 0 1-1.5-1.5z"/>',
    "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9A1.5 1.5 0 0 0 5.5 16H8"/>',
    "download": '<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M4.5 19.5h15"/>',
    "upload": '<path d="M12 15V4M7.5 8.5 12 4l4.5 4.5M4.5 19.5h15"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "grip": '<circle cx="9" cy="7" r="1" fill="currentColor"/><circle cx="15" cy="7" r="1" fill="currentColor"/><circle cx="9" cy="12" r="1" fill="currentColor"/><circle cx="15" cy="12" r="1" fill="currentColor"/><circle cx="9" cy="17" r="1" fill="currentColor"/><circle cx="15" cy="17" r="1" fill="currentColor"/>',
    "chevron_down": '<path d="m6 9 6 6 6-6"/>',
    "bell_off": '<path d="M4 4l16 16M9.5 5.2A6 6 0 0 1 18 10.5v3.2l1.5 2.8H11M6.4 7.8a6 6 0 0 0-.4 2.2v3.7L4.5 16.5h6M10 19.5a2.2 2.2 0 0 0 4 0"/>',
    "mail": '<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="m3.5 7 8.5 6 8.5-6"/>',
    "globe": '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.4 2.4 3.5 5.3 3.5 8.5s-1.1 6.1-3.5 8.5c-2.4-2.4-3.5-5.3-3.5-8.5S9.6 5.9 12 3.5z"/>',
    "rotate": '<path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3M4.5 4.5v4h4"/>',
}


def svg(name: str, color: str = "#000000", stroke: float = 1.8) -> str:
    body = _P.get(name, _P["info"]).replace("currentColor", color)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


def _render(svg_text: str, size: int) -> QPixmap:
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    r = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    r.render(p, QRectF(0, 0, size, size))
    p.end()
    return QPixmap.fromImage(img)


@lru_cache(maxsize=512)
def pixmap(name: str, color: str, size: int = 20, stroke: float = 1.8) -> QPixmap:
    return _render(svg(name, color, stroke), size)


def icon(name: str, color: str, size: int = 20) -> QIcon:
    ic = QIcon()
    for s in (size, size * 2):
        ic.addPixmap(pixmap(name, color, s))
    return ic


LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9182FF"/><stop offset="1" stop-color="#4A39DF"/></linearGradient>
<linearGradient id="veil" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6AF5D0"/><stop offset="1" stop-color="#16B88C"/></linearGradient>
<clipPath id="win"><rect x="40" y="58" width="176" height="140" rx="20"/></clipPath>
</defs>
<rect x="8" y="8" width="240" height="240" rx="56" fill="url(#bg)"/>
<rect x="40" y="58" width="176" height="140" rx="20" fill="#FFFFFF"/>
<circle cx="64" cy="80" r="6" fill="#CFC8FF"/><circle cx="84" cy="80" r="6" fill="#CFC8FF"/>
<rect x="60" y="108" width="52" height="10" rx="5" fill="#E4E0FF"/>
<rect x="60" y="130" width="40" height="10" rx="5" fill="#E4E0FF"/>
<rect x="60" y="152" width="48" height="10" rx="5" fill="#E4E0FF"/>
<g clip-path="url(#win)">
<path d="M126 40 C 106 92, 158 120, 122 210 L 230 210 L 230 40 Z" fill="url(#veil)"/>
<path d="M150 40 C 136 86, 174 112, 150 210" fill="none" stroke="#0F9C76" stroke-opacity="0.35" stroke-width="6"/>
<path d="M126 40 C 106 92, 158 120, 122 210" fill="none" stroke="#FFFFFF" stroke-opacity="0.6" stroke-width="4"/>
</g>
</svg>"""


@lru_cache(maxsize=32)
def logo_pixmap(size: int) -> QPixmap:
    return _render(LOGO_SVG, size)


def app_icon() -> QIcon:
    ic = QIcon()
    for s in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        ic.addPixmap(logo_pixmap(s))
    return ic


def tray_icon(state: str) -> QIcon:
    """Tray icon with a status dot: "on" (mint), "curtain" (amber) or "off" (none)."""
    ic = QIcon()
    for s in (16, 20, 24, 32, 48, 64):
        base = logo_pixmap(s).toImage()
        if state in ("on", "curtain"):
            p = QPainter(base)
            p.setRenderHint(QPainter.Antialiasing)
            d = max(6, int(s * 0.42))
            color = QColor("#2BD4A8" if state == "on" else "#F5A524")
            p.setPen(QColor("#0E1016"))
            p.setBrush(color)
            p.drawEllipse(s - d, s - d, d - 1, d - 1)
            p.end()
        ic.addPixmap(QPixmap.fromImage(base))
    return ic
