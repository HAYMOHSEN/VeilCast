"""Presenter bar: a small floating control strip that the audience never sees."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from . import icons, theme
from .i18n import is_rtl, tr


class PresenterBar(QWidget):
    toggle_shield = Signal()
    toggle_curtain = Signal()
    open_preview = Signal()
    open_main = Signal()
    moved = Signal(list)

    def __init__(self) -> None:
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setWindowTitle("VeilCast presenter bar")
        self.setToolTip(tr("hud.only_you"))
        self._drag: Optional[QPoint] = None
        self.armed = False
        self.curtain = False
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 8, 8, 8)
        lay.setSpacing(6)
        self.grip = QLabel()
        lay.addWidget(self.grip)
        self.dot = QLabel()
        self.dot.setFixedSize(10, 10)
        lay.addWidget(self.dot)
        self.status = QLabel()
        self.status.setMinimumWidth(110)
        lay.addWidget(self.status)
        lay.addSpacing(4)
        self.btn_shield = self._btn("shield", self.toggle_shield)
        self.btn_curtain = self._btn("curtain", self.toggle_curtain)
        self.btn_preview = self._btn("eye", self.open_preview)
        self.btn_open = self._btn("sliders", self.open_main)
        self.btn_hide = self._btn("x", None)
        self.btn_hide.clicked.connect(self.hide)
        for b in (self.btn_shield, self.btn_curtain, self.btn_preview, self.btn_open, self.btn_hide):
            lay.addWidget(b)
        self.set_hotkeys("", "")
        self.refresh()

    def _btn(self, name: str, sig) -> QPushButton:
        b = QPushButton()
        b.setFixedSize(QSize(34, 34))
        b.setIconSize(QSize(18, 18))
        b.setCursor(Qt.PointingHandCursor)
        b.setFocusPolicy(Qt.NoFocus)
        b.setProperty("icon_name", name)
        if sig is not None:
            b.clicked.connect(sig.emit)
        return b

    def set_hotkeys(self, shield: str, curtain: str) -> None:
        self.btn_shield.setToolTip(tr("hud.tip_shield", key=shield or tr("hk.none")))
        self.btn_curtain.setToolTip(tr("hud.tip_curtain", key=curtain or tr("hk.none")))
        self.btn_preview.setToolTip(tr("hud.tip_preview"))
        self.btn_open.setToolTip(tr("hud.tip_open"))
        self.btn_hide.setToolTip(tr("hud.tip_hide"))
        for b in (self.btn_shield, self.btn_curtain, self.btn_preview, self.btn_open, self.btn_hide):
            b.setAccessibleName(b.toolTip())
        self._curtain_key = curtain

    def set_state(self, armed: bool, curtain: bool, count: int) -> None:
        self.armed, self.curtain = armed, curtain
        if curtain:
            text = tr("status.curtain")
        elif armed:
            text = f"{tr('status.on')} · {tr('hud.count', n=count)}"
        else:
            text = tr("status.off")
        self.status.setText(text)
        self.refresh()

    def refresh(self) -> None:
        p = theme.current()
        self.setLayoutDirection(Qt.RightToLeft if is_rtl() else Qt.LeftToRight)
        self.grip.setPixmap(icons.pixmap("grip", p.text3, 16))
        dot = p.warn if self.curtain else (p.accent if self.armed else p.text3)
        self.dot.setStyleSheet(f"background:{dot}; border-radius:5px;")
        self.status.setStyleSheet(f"color:{p.text}; font-size:13px; font-weight:600; background: transparent;")
        base = (f"QPushButton {{ background: transparent; border: none; border-radius: 8px; }}"
                f"QPushButton:hover {{ background: {p.hover}; }}")
        for b in (self.btn_shield, self.btn_curtain, self.btn_preview, self.btn_open, self.btn_hide):
            name = b.property("icon_name")
            color = p.text2
            style = base
            if b is self.btn_shield:
                name = "shield_check" if self.armed else "shield_off"
                color = p.accent if self.armed else p.text2
            if b is self.btn_curtain and self.curtain:
                color = p.warn
                style = base + f"QPushButton {{ background: {p.warn_soft}; }}"
            b.setIcon(icons.icon(name, color, 18))
            b.setStyleSheet(style)
        self.adjustSize()
        self.update()

    def paintEvent(self, _e) -> None:
        p = theme.current()
        pt = QPainter(self)
        pt.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        bg = QColor(p.surface)
        bg.setAlpha(250)
        pt.setPen(QPen(QColor(p.accent if self.armed and not self.curtain else (p.warn if self.curtain else p.border)), 1.4))
        pt.setBrush(bg)
        pt.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        pt.end()

    # dragging ---------------------------------------------------------------
    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e) -> None:
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, e) -> None:
        if self._drag is not None:
            self._drag = None
            self.moved.emit([self.x(), self.y()])

    def place(self, pos: Optional[list]) -> None:
        self.adjustSize()
        if pos:
            pt = QPoint(int(pos[0]), int(pos[1]))
            for s in QGuiApplication.screens():
                if s.availableGeometry().adjusted(0, 0, -40, -20).contains(pt):
                    self.move(pt)
                    return
        scr = QGuiApplication.primaryScreen().availableGeometry()
        self.move(scr.center().x() - self.width() // 2, scr.top() + 18)
