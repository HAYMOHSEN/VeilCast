"""The veils themselves: opaque, click-through, always-on-top windows.

Each visible fragment of a protected window gets its own rectangular veil
window, so no window regions are needed and the same code runs everywhere.
Veils are 100% opaque: a translucent veil would let a recording be enhanced
to reveal what is underneath.
"""
from __future__ import annotations

import datetime as _dt
import logging
from typing import Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from ..core.geometry import Rect
from ..core.planner import MaskSpec
from ..platform.base import Monitor, Platform
from . import icons, theme
from .i18n import tr

log = logging.getLogger(__name__)

STYLES = {
    # base, edge, label colour
    "graphite": ("#2A2E39", "#3B4150", "#E7E9F0"),
    "midnight": ("#0C1022", "#2B3366", "#DCE1FF"),
    "stripes": ("#1B1D23", "#F5A524", "#FFE3AE"),
    "brand": ("#5B4BF0", "#8E80FF", "#FFFFFF"),
}


def paint_veil(pt: QPainter, rect: QRectF, style: str, label: str = "", phase: float = 0.0,
               kind: str = "window", label_rect: Optional[QRectF] = None,
               edges: Tuple[bool, bool, bool, bool] = (True, True, True, True)) -> None:
    base, edge, ink = STYLES.get(style, STYLES["graphite"])
    pt.setRenderHint(QPainter.Antialiasing, True)
    if style == "midnight":
        g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        g.setColorAt(0.0, QColor("#141A38"))
        g.setColorAt(1.0, QColor(base))
        pt.fillRect(rect, g)
    elif style == "brand":
        g = QLinearGradient(rect.topLeft(), rect.bottomRight())
        g.setColorAt(0.0, QColor("#7565FF"))
        g.setColorAt(1.0, QColor("#4334D6"))
        pt.fillRect(rect, g)
    else:
        pt.fillRect(rect, QColor(base))
    if style == "stripes":
        pt.save()
        pt.setClipRect(rect)
        pen = QPen(QColor("#2C2615"), 10)
        pt.setPen(pen)
        step = 28
        h = rect.height()
        start = -h - (phase % step)
        x = rect.left() + start
        while x < rect.right() + step:
            pt.drawLine(QPointF(x, rect.bottom()), QPointF(x + h, rect.top()))
            x += step
        pt.restore()
    # edge line (inside the rect so neighbouring fragments join cleanly)
    if kind != "text":
        pt.setPen(QPen(QColor(edge), 2))
        pt.setBrush(Qt.NoBrush)
        r = rect.adjusted(1, 1, -1, -1)
        left, top, right, bottom = edges
        if left:
            pt.drawLine(r.topLeft(), r.bottomLeft())
        if top:
            pt.drawLine(r.topLeft(), r.topRight())
        if right:
            pt.drawLine(r.topRight(), r.bottomRight())
        if bottom:
            pt.drawLine(r.bottomLeft(), r.bottomRight())
    lr = label_rect or rect
    if label and lr.width() >= 120 and lr.height() >= 56:
        size = max(13.0, min(22.0, lr.height() / 9))
        f = theme.font(int(size), QFont.DemiBold)
        pt.setFont(f)
        icon_px = int(size * 1.35)
        fm = pt.fontMetrics()
        text = fm.elidedText(label, Qt.ElideRight, int(lr.width() - icon_px - 48))
        tw = fm.horizontalAdvance(text)
        total = icon_px + 10 + tw
        cx = lr.center().x() - total / 2
        cy = lr.center().y()
        pill = QRectF(cx - 16, cy - icon_px / 2 - 9, total + 32, icon_px + 18)
        pt.setPen(Qt.NoPen)
        pt.setBrush(QColor(0, 0, 0, 70) if style != "brand" else QColor(255, 255, 255, 40))
        pt.drawRoundedRect(pill, pill.height() / 2, pill.height() / 2)
        pm = icons.pixmap("lock", ink, icon_px, 2.0)
        pt.drawPixmap(int(cx), int(cy - icon_px / 2), pm)
        pt.setPen(QColor(ink))
        pt.drawText(QRectF(cx + icon_px + 10, cy - fm.height() / 2, tw + 4, fm.height()), Qt.AlignVCenter | Qt.AlignLeft, text)


def _logical(r: Rect, dpr: float) -> QRect:
    """Physical-pixel rect to Qt's device-independent pixels (exact edges, no gaps)."""
    left, top = int(round(r.left / dpr)), int(round(r.top / dpr))
    right, bottom = int(round(r.right / dpr)), int(round(r.bottom / dpr))
    return QRect(left, top, max(1, right - left), max(1, bottom - top))


class VeilWindow(QWidget):
    def __init__(self, platform: Platform):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        self.setWindowTitle("VeilCast veil")
        self.platform = platform
        self.rect_phys: Optional[Rect] = None
        self.style_name = "graphite"
        self.label_text = ""
        self.kind = "window"
        self.edges = (True, True, True, True)
        self._click_through_done = False

    def hwnd(self) -> int:
        return int(self.winId())

    def apply(self, r: Rect, style: str, label_text: str, kind: str,
              edges: Tuple[bool, bool, bool, bool] = (True, True, True, True)) -> bool:
        """Show/move the veil. Returns True if it was newly shown."""
        newly = not self.isVisible()
        repaint = style != self.style_name or label_text != self.label_text or kind != self.kind or edges != self.edges
        self.style_name, self.label_text, self.kind, self.edges = style, label_text, kind, edges
        if newly:
            dpr = self.devicePixelRatioF() or 1.0
            self.setGeometry(_logical(r, dpr))
            self.show()
            if not self._click_through_done:
                self.platform.make_click_through(self.hwnd())
                self._click_through_done = True
        if r != self.rect_phys or newly:
            self.rect_phys = r
            if self.platform.native_placement:
                self.platform.place_window(self.hwnd(), r, True)
            else:
                self.setGeometry(_logical(r, self.devicePixelRatioF() or 1.0))
            repaint = True
        if repaint:
            self.update()
        return newly

    def paintEvent(self, _e) -> None:
        pt = QPainter(self)
        phase = (self.rect_phys.left + self.rect_phys.top) if self.rect_phys else 0
        paint_veil(pt, QRectF(self.rect()), self.style_name, self.label_text, phase, self.kind, edges=self.edges)
        pt.end()


def outer_edges(p: Rect, parts: Sequence[Rect]) -> Tuple[bool, bool, bool, bool]:
    """Which sides of fragment ``p`` are a real edge (not shared with another fragment of the same veil)."""
    def shared(cond) -> bool:
        return any(q is not p and cond(q) for q in parts)

    vert = lambda q: q.top < p.bottom and q.bottom > p.top  # noqa: E731
    horiz = lambda q: q.left < p.right and q.right > p.left  # noqa: E731
    return (
        not shared(lambda q: q.right == p.left and vert(q)),
        not shared(lambda q: q.bottom == p.top and horiz(q)),
        not shared(lambda q: q.left == p.right and vert(q)),
        not shared(lambda q: q.top == p.bottom and horiz(q)),
    )


class OverlayController:
    """Keeps one veil window per fragment, reusing windows to avoid flicker."""

    SPARES = 16

    def __init__(self, platform: Platform):
        self.platform = platform
        self.active: Dict[str, VeilWindow] = {}
        self.spare: List[VeilWindow] = []
        self.style = "graphite"

    def _take(self) -> VeilWindow:
        return self.spare.pop() if self.spare else VeilWindow(self.platform)

    def apply(self, masks: Sequence[MaskSpec], style: str) -> int:
        """Show exactly these veils. Returns how many veil windows were newly shown."""
        self.style = style
        wanted: Dict[str, Tuple[Rect, str, str, tuple]] = {}
        for m in masks:
            lr = m.label_rect
            for i, part in enumerate(m.parts):
                wanted[f"{m.key}#{i}"] = (part, m.label if part == lr else "", m.kind, outer_edges(part, m.parts))
        # free veils that are no longer needed first, so they can be reused
        for key in [k for k in self.active if k not in wanted]:
            w = self.active.pop(key)
            w.hide()
            w.rect_phys = None
            self.spare.append(w)
        shown = 0
        for key, (r, lab, kind, edges) in wanted.items():
            w = self.active.get(key)
            if w is None:
                w = self._take()
                self.active[key] = w
            if w.apply(r, style, lab, kind, edges):
                shown += 1
        while len(self.spare) > self.SPARES:
            self.spare.pop().deleteLater()
        return shown

    def hwnds(self) -> List[int]:
        return [w.hwnd() for w in self.active.values()]

    def raise_all(self) -> None:
        if self.platform.native_placement:
            self.platform.raise_topmost(self.hwnds())
        else:
            for w in self.active.values():
                w.raise_()

    def hide_all(self) -> None:
        for w in self.active.values():
            w.hide()
            w.rect_phys = None
            self.spare.append(w)
        self.active.clear()

    def count(self) -> int:
        return len(self.active)

    def destroy(self) -> None:
        self.hide_all()
        for w in self.spare:
            w.close()
            w.deleteLater()
        self.spare.clear()


class CurtainWindow(QWidget):
    """Full-screen privacy curtain for one monitor (visible to the audience)."""

    dismiss = Signal()

    def __init__(self, platform: Platform, monitor: Monitor, message: str, show_clock: bool, primary: bool):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setWindowTitle("VeilCast curtain")
        self.platform = platform
        self.monitor = monitor
        self.message = message
        self.show_clock = show_clock
        self.primary = primary
        self.setCursor(Qt.ArrowCursor)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(15_000)

    def place(self) -> None:
        r = self.monitor.rect
        dpr = self.monitor.scale or 1.0
        self.setGeometry(_logical(r, dpr))
        self.show()
        if self.platform.native_placement:
            self.platform.place_window(int(self.winId()), r, True)
        self.raise_()

    def mouseDoubleClickEvent(self, _e) -> None:
        self.dismiss.emit()

    def keyPressEvent(self, e) -> None:
        if e.key() == Qt.Key_Escape:
            self.dismiss.emit()
            return
        super().keyPressEvent(e)

    def paintEvent(self, _e) -> None:
        pt = QPainter(self)
        pt.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0.0, QColor("#141633"))
        g.setColorAt(0.55, QColor("#0D0F1C"))
        g.setColorAt(1.0, QColor("#0A0B12"))
        pt.fillRect(r, g)
        # soft glow behind the logo
        glow = QPainterPath()
        cx, cy = r.center().x(), r.center().y() - r.height() * 0.08
        rad = min(r.width(), r.height()) * 0.28
        glow.addEllipse(QPointF(cx, cy), rad, rad)
        from PySide6.QtGui import QRadialGradient

        rg = QRadialGradient(QPointF(cx, cy), rad)
        rg.setColorAt(0.0, QColor(124, 108, 255, 70))
        rg.setColorAt(1.0, QColor(124, 108, 255, 0))
        pt.fillPath(glow, rg)
        size = int(min(r.width(), r.height()) * 0.16)
        size = max(72, min(size, 220))
        pt.drawPixmap(int(cx - size / 2), int(cy - size / 2), icons.logo_pixmap(size))
        if self.primary:
            pt.setPen(QColor("#F1F2F8"))
            f = theme.font(max(22, int(size * 0.24)), QFont.Bold)
            pt.setFont(f)
            msg_rect = QRectF(r.left() + 40, cy + size / 2 + 24, r.width() - 80, f.pixelSize() * 2.6)
            pt.drawText(msg_rect, Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, self.message)
            if self.show_clock:
                pt.setPen(QColor("#9DA3BD"))
                pt.setFont(theme.font(max(15, int(size * 0.13)), QFont.Medium))
                now = _dt.datetime.now().strftime("%H:%M")
                pt.drawText(QRectF(r.left(), msg_rect.bottom() + 6, r.width(), 40), Qt.AlignHCenter | Qt.AlignTop, now)
        pt.end()
