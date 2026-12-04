"""Main window: sidebar navigation and the page stack."""
from __future__ import annotations

from typing import TYPE_CHECKING, List

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout,
    QWidget,
)

from .. import VERSION
from . import icons, theme
from .i18n import is_rtl, tr
from .pages import AppearancePage, AutomationPage, HomePage, ProtectionPage, SettingsPage, TextPage
from .widgets import Pill, Toast, label

if TYPE_CHECKING:  # pragma: no cover
    from ..app import VeilCastApp

NAV = [
    ("home", "nav.home", HomePage),
    ("windows", "nav.protection", ProtectionPage),
    ("scan", "nav.text", TextPage),
    ("bolt", "nav.automation", AutomationPage),
    ("palette", "nav.appearance", AppearancePage),
    ("sliders", "nav.settings", SettingsPage),
]


class MainWindow(QMainWindow):
    def __init__(self, app: "VeilCastApp"):
        super().__init__()
        self.app = app
        self.setWindowIcon(icons.app_icon())
        available = self.screen().availableGeometry()
        self.setMinimumSize(min(980, available.width() - 24), min(660, available.height() - 64))
        self.resize(min(1200, available.width() - 24), min(800, available.height() - 64))
        self.current = 0
        self.toast = None
        self.build()
        self.app.controller.state_changed.connect(self.refresh_status)
        for i in range(len(NAV)):
            sc = QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self)
            sc.activated.connect(lambda i=i: self.go(i))

    def build(self) -> None:
        self.setWindowTitle(f"{tr('app.name')} — {tr('app.tagline')}" if is_rtl() else "VeilCast")
        old = self.centralWidget()
        if old is not None:
            old.setParent(None)
            old.deleteLater()
        self.setLayoutDirection(Qt.RightToLeft if is_rtl() else Qt.LeftToRight)
        p = theme.current()
        root = QWidget()
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        side = QFrame()
        side.setObjectName("Sidebar")
        side.setFixedWidth(248)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(16, 20, 16, 16)
        sv.setSpacing(4)
        brand = QHBoxLayout()
        brand.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(icons.logo_pixmap(40))
        brand.addWidget(logo)
        bcol = QVBoxLayout()
        bcol.setSpacing(0)
        bcol.addWidget(label(tr("app.name"), "BrandName", wrap=False))
        bcol.addWidget(label(tr("app.tagline"), "BrandTag"))
        brand.addLayout(bcol, 1)
        sv.addLayout(brand)
        sv.addSpacing(18)
        self.nav_group = QButtonGroup(side)
        self.nav_group.setExclusive(True)
        self.nav_buttons: List[QPushButton] = []
        for i, (ic, key, _cls) in enumerate(NAV):
            b = QPushButton("  " + tr(key).replace("&", "&&"))
            b.setObjectName("Nav")
            b.setCheckable(True)
            b.setFocusPolicy(Qt.TabFocus)
            b.setIcon(icons.icon(ic, p.text2, 20))
            b.setIconSize(QSize(20, 20))
            b.setCursor(Qt.PointingHandCursor)
            b.setAccessibleName(tr(key))
            b.setToolTip(f"{tr(key)}  (Ctrl+{i + 1})")
            b.clicked.connect(lambda _=False, i=i: self.go(i))
            self.nav_group.addButton(b, i)
            sv.addWidget(b)
            self.nav_buttons.append(b)
        sv.addStretch(1)
        self.pill = Pill()
        self.pill.setAccessibleName(tr("status.off"))
        sv.addWidget(self.pill, 0, Qt.AlignLeft if not is_rtl() else Qt.AlignRight)
        sv.addSpacing(8)
        sv.addWidget(label(f"v{VERSION} · Jotech", "Small", wrap=False))
        sidebar_scroll = QScrollArea()
        sidebar_scroll.setFrameShape(QFrame.NoFrame)
        sidebar_scroll.setWidgetResizable(True)
        sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sidebar_scroll.setFixedWidth(side.width())
        sidebar_scroll.setWidget(side)
        h.addWidget(sidebar_scroll)

        self.stack = QStackedWidget()
        self.pages = []
        for _ic, _key, cls in NAV:
            page = cls(self.app)
            scroll = QScrollArea()
            scroll.setObjectName("PageScroll")
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            holder = QWidget()
            holder.setObjectName("Page")
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.addStretch(1)
            page.setMaximumWidth(1040)
            hl.addWidget(page, 100)
            hl.addStretch(1)
            scroll.setWidget(holder)
            self.stack.addWidget(scroll)
            self.pages.append(page)
        h.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.toast = Toast(root)
        self.go(min(self.current, len(NAV) - 1))
        self.stack.setFocus()
        self.refresh_status()

    def go(self, i: int) -> None:
        self.current = i
        self.stack.setCurrentIndex(i)
        self.nav_buttons[i].setChecked(True)
        p = theme.current()
        for j, (ic, _k, _c) in enumerate(NAV):
            self.nav_buttons[j].setIcon(icons.icon(ic, p.primary if j == i else p.text2, 20))

    def page(self, cls):
        for pg in self.pages:
            if isinstance(pg, cls):
                return pg
        return None

    def refresh_status(self) -> None:
        try:
            c = self.app.controller
            if c.curtain:
                self.pill.set_state("●  " + tr("status.curtain"), "curtain")
            elif c.armed:
                self.pill.set_state("●  " + tr("status.on"), "on")
            else:
                self.pill.set_state("●  " + tr("status.off"), "off")
            self.pill.setAccessibleName(self.pill.text())
        except RuntimeError:
            pass  # widget being rebuilt

    def show_toast(self, text: str, level: str = "ok") -> None:
        if self.toast is not None:
            self.toast.show_message(text, level)

    def closeEvent(self, e) -> None:
        if self.app.handle_main_close():
            e.ignore()
        else:
            e.accept()
