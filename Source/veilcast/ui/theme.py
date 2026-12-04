"""Colours, fonts and the Qt style sheet for light and dark mode."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QPalette
from PySide6.QtCore import Qt

from ..core.paths import resource_dir

FONT_FAMILIES = ["Inter", "Noto Sans Arabic UI", "Segoe UI", "Tahoma"]


@dataclass(frozen=True)
class Palette:
    dark: bool
    bg: str
    sidebar: str
    surface: str
    surface2: str
    hover: str
    border: str
    text: str
    text2: str
    text3: str
    primary: str
    primary_hover: str
    primary_soft: str
    on_primary: str
    accent: str
    accent_soft: str
    accent_text: str
    warn: str
    warn_soft: str
    danger: str
    danger_soft: str


DARK = Palette(
    dark=True, bg="#0E1016", sidebar="#12141C", surface="#171A24", surface2="#1E2230", hover="#252A3A",
    border="#2A2F40", text="#ECEEF5", text2="#A9AFC2", text3="#7D849A", primary="#7C6CFF",
    primary_hover="#9085FF", primary_soft="#272347", on_primary="#FFFFFF", accent="#2BD4A8",
    accent_soft="#123A33", accent_text="#4BE3BB", warn="#F5A524", warn_soft="#3A2D12", danger="#F0565C",
    danger_soft="#3B1A1E",
)
LIGHT = Palette(
    dark=False, bg="#F5F6FA", sidebar="#EDEFF5", surface="#FFFFFF", surface2="#F3F4F8", hover="#E8EAF2",
    border="#DFE2EB", text="#141824", text2="#4F5669", text3="#747B90", primary="#5B4BF0",
    primary_hover="#4A3AE0", primary_soft="#ECEAFF", on_primary="#FFFFFF", accent="#0E9F7B",
    accent_soft="#E2F6F0", accent_text="#087358", warn="#B7791F", warn_soft="#FDF3E1", danger="#D93A41",
    danger_soft="#FCE8E9",
)

_current = DARK


def current() -> Palette:
    return _current


def system_prefers_dark() -> bool:
    app = QGuiApplication.instance()
    try:
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        return True


def resolve(theme: str) -> Palette:
    if theme == "light":
        return LIGHT
    if theme == "dark":
        return DARK
    return DARK if system_prefers_dark() else LIGHT


def load_fonts() -> None:
    folder: Path = resource_dir() / "fonts"
    for f in sorted(folder.glob("*.[ot]tf")):
        QFontDatabase.addApplicationFont(str(f))


def app_font(px: int = 14) -> QFont:
    f = QFont()
    f.setFamilies(FONT_FAMILIES)
    f.setPixelSize(px)
    f.setHintingPreference(QFont.PreferNoHinting)
    return f


def font(px: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    f = app_font(px)
    f.setWeight(weight)
    return f


def apply(app, theme: str, rtl: bool = False) -> Palette:
    global _current
    _current = resolve(theme)
    p = _current
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(p.bg))
    pal.setColor(QPalette.WindowText, QColor(p.text))
    pal.setColor(QPalette.Base, QColor(p.surface))
    pal.setColor(QPalette.AlternateBase, QColor(p.surface2))
    pal.setColor(QPalette.Text, QColor(p.text))
    pal.setColor(QPalette.Button, QColor(p.surface2))
    pal.setColor(QPalette.ButtonText, QColor(p.text))
    pal.setColor(QPalette.Highlight, QColor(p.primary))
    pal.setColor(QPalette.HighlightedText, QColor(p.on_primary))
    pal.setColor(QPalette.ToolTipBase, QColor(p.surface2))
    pal.setColor(QPalette.ToolTipText, QColor(p.text))
    pal.setColor(QPalette.PlaceholderText, QColor(p.text3))
    pal.setColor(QPalette.Link, QColor(p.primary))
    app.setPalette(pal)
    app.setStyleSheet(stylesheet(p, _check_file(p), rtl, _chevron_file(p)))
    return p


def _check_file(p: Palette) -> str:
    """The checkbox tick is an SVG file because style sheets can only load images from files."""
    from ..core.paths import data_dir

    folder = data_dir() / "cache"
    folder.mkdir(parents=True, exist_ok=True)
    f = folder / f"check-{p.on_primary.strip('#')}.svg"
    try:
        if not f.exists():
            f.write_text(resource_check_svg(p), encoding="utf-8")
    except OSError:
        return ""
    return f.as_posix()


def _chevron_file(p: Palette) -> str:
    from ..core.paths import data_dir

    folder = data_dir() / "cache"
    folder.mkdir(parents=True, exist_ok=True)
    f = folder / f"chevron-{p.text2.strip('#')}.svg"
    try:
        if not f.exists():
            f.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6" fill="none" '
                f'stroke="{p.text2}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
                encoding="utf-8")
    except OSError:
        return ""
    return f.as_posix()


def stylesheet(p: Palette, check_url: str = "", rtl: bool = False, chevron_url: str = "") -> str:
    align = "right" if rtl else "left"
    return f"""
* {{ outline: none; }}
QWidget {{ color: {p.text}; font-size: 14px; }}
QMainWindow, QDialog, #Page, #PageScroll, #PageScroll > QWidget > QWidget {{ background: {p.bg}; }}
QToolTip {{ background: {p.surface2}; color: {p.text}; border: 1px solid {p.border}; padding: 6px 8px; border-radius: 6px; }}

#Sidebar {{ background: {p.sidebar}; border: none; }}
#BrandName {{ font-size: 17px; font-weight: 700; color: {p.text}; }}
#BrandTag {{ font-size: 12px; color: {p.text3}; }}
QPushButton#Nav {{
    text-align: {align}; padding: 10px 12px; border: none; border-radius: 8px;
    background: transparent; color: {p.text2}; font-size: 14px; font-weight: 500;
}}
QPushButton#Nav:hover {{ background: {p.hover}; color: {p.text}; }}
QPushButton#Nav:checked {{ background: {p.primary_soft}; color: {p.text}; font-weight: 600; }}
QPushButton#Nav:focus {{ border: 2px solid {p.primary}; }}

#PageTitle {{ font-size: 26px; font-weight: 700; color: {p.text}; }}
#PageSubtitle {{ font-size: 14px; color: {p.text2}; }}
#SectionTitle {{ font-size: 16px; font-weight: 600; color: {p.text}; }}
#Muted {{ color: {p.text2}; }}
#Faint {{ color: {p.text3}; font-size: 13px; }}
#Small {{ font-size: 12px; color: {p.text3}; }}

QFrame#Card {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 12px; }}
QFrame#Hero {{ border-radius: 16px; border: 1px solid {p.border}; background: {p.surface}; }}
QFrame#Hero[state="on"] {{ border: 1px solid {p.accent}; }}
QFrame#Hero[state="curtain"] {{ border: 1px solid {p.warn}; }}
QFrame#Divider {{ background: {p.border}; max-height: 1px; min-height: 1px; border: none; }}
QFrame#Tile {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 12px; }}
QFrame#Tile:hover {{ border: 1px solid {p.primary}; background: {p.surface2}; }}
QFrame#Tile:focus {{ border: 2px solid {p.primary}; }}

QPushButton {{
    background: {p.surface2}; color: {p.text}; border: 1px solid {p.border};
    border-radius: 8px; padding: 8px 14px; font-weight: 500; min-height: 20px;
}}
QPushButton:hover {{ background: {p.hover}; }}
QPushButton:pressed {{ background: {p.border}; }}
QPushButton:focus {{ border: 2px solid {p.primary}; }}
QPushButton:disabled {{ color: {p.text3}; background: {p.surface2}; }}
QPushButton[kind="primary"] {{ background: {p.primary}; color: {p.on_primary}; border: 1px solid {p.primary}; font-weight: 600; }}
QPushButton[kind="primary"]:hover {{ background: {p.primary_hover}; }}
QPushButton[kind="primary"]:focus {{ border: 2px solid {p.text}; }}
QPushButton[kind="danger"] {{ background: {p.danger_soft}; color: {p.danger}; border: 1px solid {p.danger}; font-weight: 600; }}
QPushButton[kind="ghost"] {{ background: transparent; border: 1px solid transparent; color: {p.text2}; }}
QPushButton[kind="ghost"]:hover {{ background: {p.hover}; color: {p.text}; }}
QPushButton[kind="link"] {{ background: transparent; border: none; color: {p.primary}; padding: 4px 2px; text-align: {align}; }}
QPushButton[kind="link"]:hover {{ text-decoration: underline; }}
QPushButton#Big {{ font-size: 16px; padding: 12px 22px; border-radius: 10px; }}
QPushButton#Chip {{ border-radius: 15px; padding: 6px 12px; font-size: 13px; }}

QLineEdit, QComboBox, QKeySequenceEdit QLineEdit {{
    background: {p.surface2}; color: {p.text}; border: 1px solid {p.border};
    border-radius: 8px; padding: 8px 10px; selection-background-color: {p.primary};
}}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {p.primary}; padding: 7px 9px; }}
QComboBox::drop-down {{ border: none; width: 28px; subcontrol-position: center {"left" if rtl else "right"}; }}
QComboBox::down-arrow {{ image: url("{chevron_url}"); width: 14px; height: 14px; }}
QComboBox QAbstractItemView {{
    background: {p.surface}; color: {p.text}; border: 1px solid {p.border};
    selection-background-color: {p.primary_soft}; selection-color: {p.text}; padding: 4px; outline: none;
}}
QCheckBox {{ spacing: 10px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 5px; border: 1.5px solid {p.text3}; background: {p.surface}; }}
QCheckBox::indicator:checked {{ background: {p.primary}; border-color: {p.primary}; image: url("{check_url}"); }}
QCheckBox:focus {{ color: {p.text}; }}
QRadioButton {{ spacing: 10px; }}

QListWidget {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 10px; padding: 4px; }}
QListWidget::item {{ padding: 8px 10px; border-radius: 6px; margin: 1px 0; }}
QListWidget::item:hover {{ background: {p.hover}; }}
QListWidget::item:selected {{ background: {p.primary_soft}; color: {p.text}; }}
QListView::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1.5px solid {p.text3}; background: {p.surface}; }}
QListView::indicator:checked {{ background: {p.primary}; border-color: {p.primary}; image: url("{check_url}"); }}

QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p.border}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {p.text3}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QScrollBar:horizontal {{ height: 0; }}

QMenu {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 8px; padding: 6px; }}
QMenu::item {{ padding: 8px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {p.primary_soft}; }}
QMenu::separator {{ height: 1px; background: {p.border}; margin: 4px 8px; }}

QLabel#Pill {{ border-radius: 11px; padding: 3px 10px; font-size: 12px; font-weight: 600; }}
QLabel#Pill[state="on"] {{ background: {p.accent_soft}; color: {p.accent_text}; }}
QLabel#Pill[state="off"] {{ background: {p.surface2}; color: {p.text2}; }}
QLabel#Pill[state="curtain"] {{ background: {p.warn_soft}; color: {p.warn}; }}
QLabel#KeyCap {{ background: {p.surface2}; border: 1px solid {p.border}; border-radius: 6px; padding: 3px 8px; font-size: 12px; font-weight: 600; color: {p.text2}; }}

QFrame#InfoBar {{ border-radius: 10px; border: 1px solid {p.border}; background: {p.surface2}; }}
QFrame#InfoBar[level="info"] {{ background: {p.primary_soft}; border-color: {p.primary}; }}
QFrame#InfoBar[level="ok"] {{ background: {p.accent_soft}; border-color: {p.accent}; }}
QFrame#InfoBar[level="warn"] {{ background: {p.warn_soft}; border-color: {p.warn}; }}
QFrame#InfoBar[level="error"] {{ background: {p.danger_soft}; border-color: {p.danger}; }}
#StatValue {{ font-size: 26px; font-weight: 700; color: {p.text}; }}
#StatLabel {{ font-size: 13px; color: {p.text2}; }}
#HeroTitle {{ font-size: 22px; font-weight: 700; }}
#HeroBody {{ font-size: 14px; color: {p.text2}; }}
"""


def resource_check_svg(p: Palette) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 18 18"><path d="M4.5 9.5l3 3 6-7" fill="none" '
        f'stroke="{p.on_primary}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )
