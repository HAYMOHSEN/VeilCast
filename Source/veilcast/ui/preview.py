"""Audience view: a live, scaled copy of what a full-screen share transmits.

The screen is grabbed the same way capture tools grab it, so VeilCast's own
windows (excluded from capture) are absent here too, while the veils show.
"""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QPixmap
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from . import icons, theme
from .i18n import is_rtl, tr
from .widgets import label


class AudienceView(QWidget):
    def __init__(self, controller) -> None:
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.controller = controller
        self.setWindowTitle(f"{tr('act.preview')} — VeilCast")
        self.setWindowIcon(icons.app_icon())
        self.resize(640, 440)
        self.setMinimumSize(360, 260)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        top = QHBoxLayout()
        self.note = label(tr("preview.note"), "Faint")
        top.addWidget(self.note, 1)
        self.screens = QComboBox()
        self.screens.setAccessibleName(tr("preview.screen", n=""))
        top.addWidget(self.screens)
        lay.addLayout(top)
        self.view = QLabel()
        self.view.setAlignment(Qt.AlignCenter)
        self.view.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.view.setMinimumSize(200, 120)
        self.view.setAccessibleName(tr("act.preview"))
        lay.addWidget(self.view, 1)
        self.state = label("", "Small")
        lay.addWidget(self.state)
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.refresh)
        self._fill_screens()
        self.setLayoutDirection(Qt.RightToLeft if is_rtl() else Qt.LeftToRight)

    def _fill_screens(self) -> None:
        self.screens.clear()
        for i, s in enumerate(QGuiApplication.screens()):
            self.screens.addItem(tr("preview.screen", n=i + 1), i)
        self.screens.setVisible(self.screens.count() > 1)

    def showEvent(self, e) -> None:
        super().showEvent(e)
        self._fill_screens()
        self.timer.start()
        self.refresh()

    def hideEvent(self, e) -> None:
        self.timer.stop()
        super().hideEvent(e)

    def refresh(self) -> None:
        screens = QGuiApplication.screens()
        idx = self.screens.currentData() or 0
        if not screens:
            self.view.setText(tr("preview.na"))
            return
        scr = screens[min(idx, len(screens) - 1)]
        pm: QPixmap = scr.grabWindow(0)
        if pm.isNull():
            self.view.setText(tr("preview.na"))
            return
        size = self.view.size()
        self.view.setPixmap(pm.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        c = self.controller
        if c.curtain:
            self.state.setText(tr("status.curtain"))
        elif c.armed:
            self.state.setText(f"{tr('status.on')} · {tr('hud.count', n=c.plan.window_count + c.plan.text_count)}")
        else:
            self.state.setText(tr("preview.shield_off"))
