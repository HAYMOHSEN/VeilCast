"""A sample private window so anyone (including Store testers) can see the shield work."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from . import icons, theme
from .i18n import is_rtl, tr
from .widgets import button, label

SAMPLE = [
    ("IBAN", "GB82 WEST 1234 5698 7654 32"),
    ("Card", "4111 1111 1111 1111"),
    ("Email", "jane.doe@example.com"),
    ("Phone", "+962 79 123 4567"),
    ("Password", "Password: Falcon-2026!"),
]


class TestWindow(QWidget):
    whole_changed = Signal(bool)
    closed = Signal()

    def __init__(self) -> None:
        super().__init__(None, Qt.Window)
        self.setWindowTitle(tr("test.title"))
        self.setWindowIcon(icons.app_icon())
        self.setLayoutDirection(Qt.RightToLeft if is_rtl() else Qt.LeftToRight)
        self.resize(720, 520)
        p = theme.current()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)
        head = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(icons.pixmap("lock", p.primary, 28))
        head.addWidget(ic)
        h = label(tr("test.heading"), "PageTitle")
        head.addWidget(h, 1)
        lay.addLayout(head)
        lay.addWidget(label(tr("test.body"), "Muted"))
        self.whole = QCheckBox(tr("test.whole"))
        self.whole.setChecked(True)
        self.whole.toggled.connect(self.whole_changed.emit)
        lay.addWidget(self.whole)
        lay.addWidget(label(tr("test.whole_desc"), "Faint"))
        box = QFrame()
        box.setObjectName("Card")
        g = QGridLayout(box)
        g.setContentsMargins(20, 16, 20, 16)
        g.setHorizontalSpacing(24)
        g.setVerticalSpacing(12)
        g.addWidget(label(tr("test.sample"), "SectionTitle"), 0, 0, 1, 2)
        rows = [(tr("test.name"), tr("test.client"))] + SAMPLE
        for i, (k, v) in enumerate(rows, start=1):
            kl = label(k, "Muted", wrap=False)
            vl = QLabel(v)
            vl.setLayoutDirection(Qt.LeftToRight)
            f = theme.font(18, QFont.Medium)
            vl.setFont(f)
            vl.setTextInteractionFlags(Qt.TextSelectableByMouse)
            g.addWidget(kl, i, 0)
            g.addWidget(vl, i, 1)
        lay.addWidget(box, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        b = button(tr("common.close"))
        b.clicked.connect(self.close)
        row.addWidget(b)
        lay.addLayout(row)

    def closeEvent(self, e) -> None:
        self.closed.emit()
        super().closeEvent(e)
