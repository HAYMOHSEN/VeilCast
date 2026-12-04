"""First-run welcome tour (three short steps)."""
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget,
)

from ..core.rules import PRESETS, preset_rules
from . import icons, theme
from .i18n import is_rtl, tr
from .widgets import button, label

if TYPE_CHECKING:  # pragma: no cover
    from ..app import VeilCastApp


class Onboarding(QDialog):
    def __init__(self, app: "VeilCastApp", parent=None):
        super().__init__(parent)
        self.app = app
        self.setWindowTitle(tr("app.name"))
        self.setWindowIcon(icons.app_icon())
        self.setMinimumSize(640, 520)
        self.setLayoutDirection(Qt.RightToLeft if is_rtl() else Qt.LeftToRight)
        p = theme.current()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 30, 36, 24)
        lay.setSpacing(14)
        self.stack = QStackedWidget()
        lay.addWidget(self.stack, 1)

        # step 1
        s1 = QWidget()
        v = QVBoxLayout(s1)
        v.setSpacing(14)
        top = QHBoxLayout()
        lg = QLabel()
        lg.setPixmap(icons.logo_pixmap(64))
        top.addWidget(lg)
        top.addStretch(1)
        self.lang = QComboBox()
        self.lang.addItem("English", "en")
        self.lang.addItem("العربية", "ar")
        self.lang.setCurrentIndex(1 if is_rtl() else 0)
        self.lang.setAccessibleName(tr("look.language"))
        self.lang.currentIndexChanged.connect(self._lang)
        top.addWidget(self.lang, 0, Qt.AlignTop)
        v.addLayout(top)
        v.addWidget(label(tr("ob.s1_title"), "PageTitle"))
        v.addWidget(label(tr("ob.s1_body"), "Muted"))
        for k, ic in (("ob.p1", "windows"), ("ob.p2", "curtain"), ("ob.p3", "lock")):
            r = QHBoxLayout()
            i = QLabel()
            i.setPixmap(icons.pixmap(ic, p.primary, 22))
            r.addWidget(i)
            r.addWidget(label(tr(k)), 1)
            v.addLayout(r)
        v.addStretch(1)
        self.stack.addWidget(s1)

        # step 2
        s2 = QWidget()
        v2 = QVBoxLayout(s2)
        v2.setSpacing(12)
        v2.addWidget(label(tr("ob.s2_title"), "PageTitle"))
        v2.addWidget(label(tr("ob.s2_body"), "Muted"))
        self.checks = {}
        for pid in PRESETS:
            cb = QCheckBox(tr(f"preset.{pid}").replace("&", "&&"))
            cb.setChecked(True)
            v2.addWidget(cb)
            self.checks[pid] = cb
        self.cb_notif = QCheckBox(tr("prot.notif"))
        self.cb_notif.setChecked(app.settings.block_notification_corner)
        v2.addWidget(self.cb_notif)
        self.cb_text = QCheckBox(tr("ob.text"))
        self.cb_text.setChecked(app.settings.text_scan_enabled)
        v2.addWidget(self.cb_text)
        self.cb_auto = QCheckBox(tr("auto.arm"))
        self.cb_auto.setChecked(app.settings.auto_arm)
        v2.addWidget(self.cb_auto)
        v2.addStretch(1)
        self.stack.addWidget(s2)

        # step 3
        s3 = QWidget()
        v3 = QVBoxLayout(s3)
        v3.setSpacing(12)
        v3.addWidget(label(tr("ob.s3_title"), "PageTitle"))
        v3.addWidget(label(tr("ob.s3_body"), "Muted"))
        for name, key in ((tr("hk.shield"), app.settings.hotkey_shield), (tr("hk.curtain"), app.settings.hotkey_curtain)):
            r = QHBoxLayout()
            r.addWidget(label(name, wrap=False), 1)
            cap = QLabel(key or tr("hk.none"))
            cap.setObjectName("KeyCap")
            r.addWidget(cap)
            v3.addLayout(r)
        tb = button(tr("ob.try"), "", "flask")
        tb.clicked.connect(app.open_test_window)
        v3.addWidget(tb, 0, Qt.AlignLeft if not is_rtl() else Qt.AlignRight)
        v3.addStretch(1)
        self.stack.addWidget(s3)

        line = QFrame()
        line.setObjectName("Divider")
        lay.addWidget(line)
        nav = QHBoxLayout()
        self.step_lbl = label("", "Faint", wrap=False)
        nav.addWidget(self.step_lbl)
        nav.addStretch(1)
        self.skip = button(tr("ob.skip"), "ghost")
        self.skip.clicked.connect(self._finish)
        self.back = button(tr("ob.back"))
        self.back.clicked.connect(lambda: self._go(self.stack.currentIndex() - 1))
        self.next = button(tr("ob.next"), "primary")
        self.next.clicked.connect(self._next)
        nav.addWidget(self.skip)
        nav.addWidget(self.back)
        nav.addWidget(self.next)
        lay.addLayout(nav)
        self._go(0)

    def _lang(self) -> None:
        code = self.lang.currentData()
        self.app.settings.language = code
        self.app.save_settings()
        self.done(2)  # caller reopens in the new language

    def _go(self, i: int) -> None:
        i = max(0, min(i, self.stack.count() - 1))
        self.stack.setCurrentIndex(i)
        self.back.setEnabled(i > 0)
        last = i == self.stack.count() - 1
        self.next.setText(tr("ob.finish") if last else tr("ob.next"))
        self.skip.setVisible(not last)
        self.step_lbl.setText(tr("ob.step", i=i + 1, n=self.stack.count()))

    def _next(self) -> None:
        if self.stack.currentIndex() == self.stack.count() - 1:
            self._finish()
        else:
            self._go(self.stack.currentIndex() + 1)

    def _finish(self) -> None:
        s = self.app.settings
        if not s.onboarding_done:
            chosen = [pid for pid, cb in self.checks.items() if cb.isChecked()]
            apps, titles = preset_rules(chosen)
            s.app_rules = [r.to_dict() for r in apps]
            s.title_rules = [r.to_dict() for r in titles]
        else:
            chosen = [pid for pid, cb in self.checks.items() if cb.isChecked()]
            apps, titles = preset_rules(chosen)
            have_a = {r["value"].lower() for r in s.app_rules}
            have_t = {r["value"].lower() for r in s.title_rules}
            s.app_rules += [r.to_dict() for r in apps if r.value.lower() not in have_a]
            s.title_rules += [r.to_dict() for r in titles if r.value.lower() not in have_t]
        s.block_notification_corner = self.cb_notif.isChecked()
        s.text_scan_enabled = self.cb_text.isChecked()
        s.auto_arm = self.cb_auto.isChecked()
        s.onboarding_done = True
        self.app.save_settings()
        self.accept()
