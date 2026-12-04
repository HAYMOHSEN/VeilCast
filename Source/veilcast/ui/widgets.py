"""Reusable widgets: switches, cards, setting rows, editable lists, tiles, info bars."""
from __future__ import annotations

from typing import Callable, List, Optional

from PySide6.QtCore import (
    Property, QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, QTimer, Signal,
)
from PySide6.QtGui import QColor, QFont, QKeyEvent, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

from . import icons, theme
from .i18n import is_rtl, tr


def repolish(w: QWidget) -> None:
    w.style().unpolish(w)
    w.style().polish(w)
    w.update()


def set_prop(w: QWidget, name: str, value) -> None:
    if w.property(name) != value:
        w.setProperty(name, value)
        repolish(w)


def label(text: str, obj: str = "", wrap: bool = True) -> QLabel:
    lb = QLabel(text)
    if obj:
        lb.setObjectName(obj)
    lb.setWordWrap(wrap)
    lb.setTextInteractionFlags(Qt.NoTextInteraction)
    return lb


def button(text: str, kind: str = "", icon_name: str = "", tip: str = "") -> QPushButton:
    b = QPushButton(text.replace("&", "&&"))
    if kind:
        b.setProperty("kind", kind)
    if icon_name:
        p = theme.current()
        color = p.on_primary if kind == "primary" else (p.danger if kind == "danger" else p.text2)
        b.setIcon(icons.icon(icon_name, color, 18))
        b.setIconSize(QSize(18, 18))
    if tip:
        b.setToolTip(tip)
        b.setAccessibleDescription(tip)
    b.setAccessibleName(text or tip)
    b.setCursor(Qt.PointingHandCursor)
    return b


class ToggleSwitch(QAbstractButton):
    """An accessible on/off switch (Space toggles it, focus ring included)."""

    def __init__(self, checked: bool = False, parent=None, accessible_name: str = ""):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(46, 26)
        if accessible_name:
            self.setAccessibleName(accessible_name)
        self._pos = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"knob", self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._animate)

    def _animate(self, on: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def get_knob(self) -> float:
        return self._pos

    def set_knob(self, v: float) -> None:
        self._pos = v
        self.update()

    knob = Property(float, get_knob, set_knob)

    def setChecked(self, on: bool) -> None:  # noqa: N802 - Qt naming
        super().setChecked(on)
        self._pos = 1.0 if on else 0.0
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(46, 26)

    def paintEvent(self, _e) -> None:
        p = theme.current()
        pt = QPainter(self)
        pt.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        on = self.isChecked()
        track = QColor(p.primary) if on else QColor(p.surface2)
        if not self.isEnabled():
            track.setAlpha(110)
        pt.setPen(QPen(QColor(p.primary if on else p.text3), 1.2))
        pt.setBrush(track)
        pt.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        pos = self._pos if not is_rtl() else 1.0 - self._pos
        d = r.height() - 8
        x = r.left() + 4 + pos * (r.width() - d - 8)
        pt.setPen(Qt.NoPen)
        pt.setBrush(QColor("#FFFFFF") if on else QColor(p.text2))
        pt.drawEllipse(QRectF(x, r.top() + 4, d, d))
        if self.hasFocus():
            pt.setPen(QPen(QColor(p.primary_hover if on else p.primary), 2))
            pt.setBrush(Qt.NoBrush)
            pt.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 13, 13)
        pt.end()


class Card(QFrame):
    def __init__(self, title: str = "", desc: str = "", parent=None, spacing: int = 12):
        super().__init__(parent)
        self.setObjectName("Card")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(20, 18, 20, 18)
        self.lay.setSpacing(spacing)
        if title:
            self.lay.addWidget(label(title, "SectionTitle"))
        if desc:
            d = label(desc, "Muted")
            self.lay.addWidget(d)

    def add(self, w: QWidget, stretch: int = 0) -> QWidget:
        self.lay.addWidget(w, stretch)
        return w

    def add_layout(self, lay) -> None:
        self.lay.addLayout(lay)

    def divider(self) -> None:
        f = QFrame()
        f.setObjectName("Divider")
        self.lay.addWidget(f)


class SettingRow(QWidget):
    """Title + description on one side, a control on the other."""

    def __init__(self, title: str, desc: str = "", control: Optional[QWidget] = None, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(16)
        col = QVBoxLayout()
        col.setSpacing(2)
        self.title = label(title)
        f = self.title.font()
        f.setWeight(QFont.DemiBold)
        self.title.setFont(f)
        col.addWidget(self.title)
        if desc:
            self.desc = label(desc, "Faint")
            col.addWidget(self.desc)
        lay.addLayout(col, 1)
        self.control = control
        if control is not None:
            lay.addWidget(control, 0, Qt.AlignVCenter)
            if isinstance(control, QAbstractButton) and not control.accessibleName():
                control.setAccessibleName(title)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

    def mouseReleaseEvent(self, e) -> None:
        if isinstance(self.control, ToggleSwitch) and self.control.isEnabled():
            self.control.toggle()
        super().mouseReleaseEvent(e)


def toggle_row(title: str, desc: str, checked: bool, on_change: Callable[[bool], None]) -> SettingRow:
    sw = ToggleSwitch(checked, accessible_name=title)
    sw.toggled.connect(on_change)
    return SettingRow(title, desc, sw)


class PageHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 6)
        lay.setSpacing(4)
        lay.addWidget(label(title, "PageTitle"))
        if subtitle:
            lay.addWidget(label(subtitle, "PageSubtitle"))


class Pill(QLabel):
    def __init__(self, text: str = "", state: str = "off", parent=None):
        super().__init__(text, parent)
        self.setObjectName("Pill")
        self.setProperty("state", state)
        self.setAlignment(Qt.AlignCenter)

    def set_state(self, text: str, state: str) -> None:
        self.setText(text)
        set_prop(self, "state", state)


class InfoBar(QFrame):
    closed = Signal()

    def __init__(self, text: str, level: str = "info", closable: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("InfoBar")
        self.setProperty("level", level)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 10, 10)
        lay.setSpacing(10)
        p = theme.current()
        color = {"info": p.primary, "ok": p.accent, "warn": p.warn, "error": p.danger}.get(level, p.text2)
        ic = QLabel()
        ic.setPixmap(icons.pixmap({"warn": "warn", "error": "warn", "ok": "check"}.get(level, "info"), color, 18))
        ic.setFixedSize(20, 20)
        lay.addWidget(ic, 0, Qt.AlignTop)
        self.text = label(text)
        lay.addWidget(self.text, 1)
        if closable:
            x = QPushButton()
            x.setProperty("kind", "ghost")
            x.setIcon(icons.icon("x", p.text2, 16))
            x.setFixedSize(28, 28)
            x.setAccessibleName(tr("common.close"))
            x.clicked.connect(self._close)
            lay.addWidget(x, 0, Qt.AlignTop)

    def set_text(self, text: str, level: Optional[str] = None) -> None:
        self.text.setText(text)
        if level:
            set_prop(self, "level", level)

    def _close(self) -> None:
        self.hide()
        self.closed.emit()


class Tile(QFrame):
    clicked = Signal()

    def __init__(self, icon_name: str, title: str, desc: str, parent=None):
        super().__init__(parent)
        self.setObjectName("Tile")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(title)
        self.setAccessibleDescription(desc)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(6)
        p = theme.current()
        top = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(icons.pixmap(icon_name, p.primary, 24))
        top.addWidget(ic)
        top.addStretch(1)
        self.badge = QLabel("")
        self.badge.setObjectName("KeyCap")
        self.badge.hide()
        top.addWidget(self.badge)
        lay.addLayout(top)
        t = label(title)
        f = t.font()
        f.setWeight(QFont.DemiBold)
        t.setFont(f)
        lay.addWidget(t)
        lay.addWidget(label(desc, "Faint"))
        self.setMinimumHeight(112)

    def set_badge(self, text: str) -> None:
        self.badge.setText(text)
        self.badge.setVisible(bool(text))

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(e)

    def keyPressEvent(self, e: QKeyEvent) -> None:
        if e.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.clicked.emit()
            return
        super().keyPressEvent(e)


class StatCard(QFrame):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(2)
        self.value = label("0", "StatValue", wrap=False)
        lay.addWidget(self.value)
        lay.addWidget(label(title, "StatLabel"))

    def set_value(self, v: str) -> None:
        self.value.setText(v)


class ListEditor(QWidget):
    """Editable list with optional per-item on/off checkboxes.

    ``items`` is a list of dicts ``{"value", "enabled"}`` (checkable=True) or of
    strings. ``changed`` fires with the new list after every edit.
    """

    changed = Signal(list)

    def __init__(self, items: list, placeholder: str, checkable: bool = True,
                 cleaner: Callable[[str], str] = lambda s: s.strip(), min_len: int = 2,
                 accessible: str = "", parent=None, max_visible: int = 7):
        super().__init__(parent)
        self.checkable = checkable
        self.cleaner = cleaner
        self.min_len = min_len
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.input = QLineEdit()
        self.input.setPlaceholderText(placeholder)
        self.input.setAccessibleName(accessible or placeholder)
        self.input.setMaxLength(120)
        self.input.returnPressed.connect(self._add)
        self.input.textChanged.connect(lambda _t: self.error.hide())
        row.addWidget(self.input, 1)
        self.add_btn = button(tr("list.add"), "primary", "plus")
        self.add_btn.clicked.connect(self._add)
        row.addWidget(self.add_btn)
        lay.addLayout(row)
        self.error = label("", "Faint")
        self.error.setStyleSheet(f"color: {theme.current().danger};")
        self.error.hide()
        lay.addWidget(self.error)
        self.list = QListWidget()
        self.list.setAccessibleName(accessible or placeholder)
        self.list.setSelectionMode(QListWidget.SingleSelection)
        self.list.setUniformItemSizes(True)
        self.list.itemChanged.connect(lambda _i: self._emit())
        self.list.installEventFilter(self)
        lay.addWidget(self.list)
        bottom = QHBoxLayout()
        self.count = label("", "Small", wrap=False)
        bottom.addWidget(self.count)
        bottom.addStretch(1)
        self.remove_btn = button(tr("list.remove"), "ghost", "trash")
        self.remove_btn.clicked.connect(self._remove)
        self.remove_btn.setEnabled(False)
        self.list.currentRowChanged.connect(lambda r: self.remove_btn.setEnabled(r >= 0))
        bottom.addWidget(self.remove_btn)
        lay.addLayout(bottom)
        self._max_visible = max_visible
        self.set_items(items)

    def eventFilter(self, obj, ev) -> bool:
        if obj is self.list and ev.type() == ev.Type.KeyPress and ev.key() == Qt.Key_Delete:
            self._remove()
            return True
        return super().eventFilter(obj, ev)

    def set_items(self, items: list) -> None:
        self.list.blockSignals(True)
        self.list.clear()
        for it in items:
            if isinstance(it, dict):
                self._append(it["value"], it.get("enabled", True))
            else:
                self._append(str(it), True)
        self.list.blockSignals(False)
        self._refresh()

    def _append(self, value: str, enabled: bool) -> None:
        item = QListWidgetItem(value)
        if self.checkable:
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if enabled else Qt.Unchecked)
        self.list.addItem(item)

    def values(self) -> list:
        out = []
        for i in range(self.list.count()):
            it = self.list.item(i)
            if self.checkable:
                out.append({"value": it.text(), "enabled": it.checkState() == Qt.Checked})
            else:
                out.append(it.text())
        return out

    def _existing(self) -> List[str]:
        return [self.list.item(i).text().lower() for i in range(self.list.count())]

    def add_value(self, raw: str) -> bool:
        v = self.cleaner(raw or "")
        if len(v.replace(".exe", "")) < self.min_len:
            self._show_error(tr("list.invalid"))
            return False
        if v.lower() in self._existing():
            self._show_error(tr("list.duplicate"))
            return False
        self._append(v, True)
        self.list.scrollToBottom()
        self._emit()
        return True

    def _show_error(self, msg: str) -> None:
        self.error.setText(msg)
        self.error.show()

    def _add(self) -> None:
        if self.add_value(self.input.text()):
            self.input.clear()

    def _remove(self) -> None:
        row = self.list.currentRow()
        if row >= 0:
            self.list.takeItem(row)
            self._emit()

    def _refresh(self) -> None:
        n = self.list.count()
        self.count.setText(tr("list.empty") if n == 0 else tr("list.count", n=n))
        rows = max(2, min(n, self._max_visible))
        self.list.setFixedHeight(rows * 38 + 12)

    def _emit(self) -> None:
        self._refresh()
        self.changed.emit(self.values())


def hline() -> QFrame:
    f = QFrame()
    f.setObjectName("Divider")
    return f


class Toast(QFrame):
    """Small message that appears at the bottom of a window and fades away."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("InfoBar")
        self.setProperty("level", "ok")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 10, 16, 10)
        self.text = label("", wrap=True)
        lay.addWidget(self.text)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.hide)
        self.hide()

    def show_message(self, text: str, level: str = "ok", ms: int = 3200) -> None:
        self.text.setText(text)
        set_prop(self, "level", level)
        self.adjustSize()
        parent = self.parentWidget()
        w = min(560, parent.width() - 80)
        self.setFixedWidth(w)
        self.adjustSize()
        self.move((parent.width() - w) // 2, parent.height() - self.height() - 28)
        self.show()
        self.raise_()
        self.timer.start(ms)
