"""The six pages of the main window."""
from __future__ import annotations

from typing import TYPE_CHECKING, Callable, List

from PySide6.QtCore import QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QKeySequence, QPainter
from PySide6.QtWidgets import (
    QAbstractButton, QComboBox, QDialog, QDialogButtonBox, QFrame, QGridLayout, QHBoxLayout, QKeySequenceEdit, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from .. import APP_NAME, SUPPORT_URL, VERSION
from ..core.paths import resource_dir
from ..core.config import CORNER_SIZES, SCAN_SPEEDS
from ..core.hotkeys import format_hotkey, parse_hotkey
from ..core.rules import PRESETS, clean_app_value, clean_title_value, friendly_app_name, preset_rules
from . import icons, theme
from .i18n import is_rtl, tr
from .overlays import paint_veil
from .widgets import (
    Card, InfoBar, ListEditor, PageHeader, SettingRow, StatCard, Tile, ToggleSwitch, button, hline, label,
    set_prop, toggle_row,
)

if TYPE_CHECKING:  # pragma: no cover
    from ..app import VeilCastApp


class Page(QWidget):
    def __init__(self, app: "VeilCastApp", title: str, subtitle: str):
        super().__init__()
        self.app = app
        self.setObjectName("Page")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(36, 30, 36, 36)
        self.lay.setSpacing(16)
        self.lay.addWidget(PageHeader(title, subtitle))

    @property
    def s(self):
        return self.app.settings

    def save(self) -> None:
        self.app.save_settings()

    def setter(self, name: str) -> Callable:
        def _set(value):
            setattr(self.app.settings, name, value)
            self.save()

        return _set

    def finish(self) -> None:
        self.lay.addStretch(1)


def language_name(tag: str) -> str:
    """Readable name for an OCR language tag ("en-US", "ar-SA", "eng", "ara")."""
    t = (tag or "").lower()
    if t.startswith("en"):
        return "English"
    if t.startswith("ar"):
        return "العربية" if is_rtl() else "Arabic"
    try:
        from PySide6.QtCore import QLocale

        name = QLocale(tag).nativeLanguageName()
        return name or tag
    except Exception:
        return tag


def combo(items: List[tuple], current, on_change: Callable, name: str = "") -> QComboBox:
    c = QComboBox()
    for text, data in items:
        c.addItem(text, data)
    i = c.findData(current)
    c.setCurrentIndex(max(0, i))
    c.setMinimumWidth(220)
    if name:
        c.setAccessibleName(name)
    c.currentIndexChanged.connect(lambda _i: on_change(c.currentData()))
    return c


# =========================================================================== Home
class HomePage(Page):
    def __init__(self, app):
        super().__init__(app, tr("nav.home"), tr("home.subtitle"))
        p = theme.current()
        self.hero = QFrame()
        self.hero.setObjectName("Hero")
        h = QHBoxLayout(self.hero)
        h.setContentsMargins(26, 24, 26, 24)
        h.setSpacing(22)
        self.hero_icon = QLabel()
        self.hero_icon.setFixedSize(72, 72)
        self.hero_icon.setAlignment(Qt.AlignCenter)
        h.addWidget(self.hero_icon, 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(6)
        self.hero_title = label("", "HeroTitle")
        self.hero_body = label("", "HeroBody")
        col.addWidget(self.hero_title)
        col.addWidget(self.hero_body)
        meta = QHBoxLayout()
        meta.setSpacing(10)
        self.meeting_icon = QLabel()
        self.meeting_lbl = label("", "Faint", wrap=False)
        meta.addWidget(self.meeting_icon)
        meta.addWidget(self.meeting_lbl)
        meta.addStretch(1)
        col.addSpacing(4)
        col.addLayout(meta)
        h.addLayout(col, 1)
        right = QVBoxLayout()
        right.setSpacing(8)
        self.hero_btn = QPushButton()
        self.hero_btn.setObjectName("Big")
        self.hero_btn.setCursor(Qt.PointingHandCursor)
        self.hero_btn.setMinimumWidth(190)
        self.hero_btn.clicked.connect(app.controller.toggle)
        right.addWidget(self.hero_btn)
        self.key_lbl = QLabel()
        self.key_lbl.setObjectName("KeyCap")
        self.key_lbl.setAlignment(Qt.AlignCenter)
        right.addWidget(self.key_lbl, 0, Qt.AlignHCenter)
        right.addStretch(1)
        h.addLayout(right)
        self.lay.addWidget(self.hero)

        self.lay.addWidget(label(tr("home.actions"), "SectionTitle"))
        grid = QGridLayout()
        grid.setSpacing(12)
        self.tile_curtain = Tile("curtain", tr("act.curtain"), tr("act.curtain_desc"))
        self.tile_curtain.clicked.connect(lambda: app.controller.set_curtain(not app.controller.curtain))
        t_hud = Tile("pip", tr("act.hud"), tr("act.hud_desc"))
        t_hud.clicked.connect(app.toggle_hud)
        t_prev = Tile("eye", tr("act.preview"), tr("act.preview_desc"))
        t_prev.clicked.connect(app.show_preview)
        t_test = Tile("flask", tr("act.test"), tr("act.test_desc"))
        t_test.clicked.connect(app.open_test_window)
        for i, t in enumerate((self.tile_curtain, t_hud, t_prev, t_test)):
            grid.addWidget(t, 0, i)
        self.lay.addLayout(grid)

        row = QHBoxLayout()
        row.setSpacing(16)
        self.veiled_card = Card(tr("home.veiled"))
        self.veiled_list = QVBoxLayout()
        self.veiled_list.setSpacing(6)
        self.veiled_card.add_layout(self.veiled_list)
        self.veiled_card.lay.addStretch(1)
        row.addWidget(self.veiled_card, 3)
        stats = QFrame()
        sg = QGridLayout(stats)
        sg.setContentsMargins(0, 0, 0, 0)
        sg.setSpacing(12)
        self.st_windows = StatCard(tr("stats.windows"))
        self.st_text = StatCard(tr("stats.text"))
        self.st_curtain = StatCard(tr("stats.curtain"))
        self.st_time = StatCard(tr("stats.time"))
        for i, w in enumerate((self.st_windows, self.st_text, self.st_curtain, self.st_time)):
            sg.addWidget(w, i // 2, i % 2)
        scol = QVBoxLayout()
        scol.setSpacing(8)
        scol.addWidget(label(tr("home.today"), "SectionTitle"))
        scol.addWidget(stats)
        scol.addStretch(1)
        row.addLayout(scol, 2)
        self.lay.addLayout(row)
        self.capture_bar = InfoBar("", "warn")
        self.capture_bar.hide()
        self.lay.addWidget(self.capture_bar)
        self.finish()

        c = app.controller
        c.state_changed.connect(self.refresh)
        c.plan_changed.connect(self.refresh_veiled)
        c.meeting_changed.connect(self.refresh_meeting)
        c.hotkeys_changed.connect(self.refresh)
        self.stat_timer = QTimer(self)
        self.stat_timer.timeout.connect(self.refresh_stats)
        self.stat_timer.start(5000)
        self.refresh()
        self.refresh_veiled()
        self.refresh_meeting()
        self.refresh_stats()

    def refresh(self) -> None:
        p = theme.current()
        c = self.app.controller
        state = "curtain" if c.curtain else ("on" if c.armed else "off")
        set_prop(self.hero, "state", state)
        name = {"on": "shield_check", "off": "shield_off", "curtain": "curtain"}[state]
        color = {"on": p.accent, "off": p.text3, "curtain": p.warn}[state]
        self.hero_icon.setPixmap(icons.pixmap(name, color, 64, 1.6))
        self.hero_title.setText(tr({"on": "home.on_title", "off": "home.off_title", "curtain": "home.curtain_title"}[state]))
        self.hero_body.setText(tr({"on": "home.on_body", "off": "home.off_body", "curtain": "home.curtain_body"}[state]))
        self.hero_title.setStyleSheet(f"color: {p.accent_text if state == 'on' else (p.warn if state == 'curtain' else p.text)};")
        if state == "curtain":
            self.hero_btn.setText(tr("home.btn_curtain_off"))
            kind = "primary"
        elif state == "on":
            self.hero_btn.setText(tr("home.btn_off"))
            kind = "danger"
        else:
            self.hero_btn.setText(tr("home.btn_on"))
            kind = "primary"
        set_prop(self.hero_btn, "kind", kind)
        self.hero_btn.setIcon(icons.icon("curtain" if state == "curtain" else ("shield_off" if state == "on" else "shield_check"),
                                         p.danger if kind == "danger" else p.on_primary, 20))
        self.hero_btn.setIconSize(QSize(20, 20))
        key = self.s.hotkey_curtain if state == "curtain" else self.s.hotkey_shield
        self.key_lbl.setText(tr("home.shortcut", key=key) if key else "")
        self.key_lbl.setVisible(bool(key))
        self.tile_curtain.set_badge(self.s.hotkey_curtain)
        self.refresh_capture()

    def refresh_capture(self) -> None:
        st = self.app.capture_status
        if st == "excluded":
            self.capture_bar.hide()
            return
        key = {"black": "cap.black", "off": "cap.off", "unsupported": "cap.unsupported"}.get(st)
        if key is None:
            self.capture_bar.hide()
            return
        self.capture_bar.set_text(tr(key), "warn" if st != "off" else "info")
        self.capture_bar.show()

    def refresh_meeting(self) -> None:
        p = theme.current()
        apps = self.app.controller.meeting_apps
        if apps:
            names = ", ".join(friendly_app_name(a) if a.endswith(".exe") else a for a in apps[:3])
            self.meeting_lbl.setText(tr("home.meeting_found", names=names))
            self.meeting_icon.setPixmap(icons.pixmap("bolt", p.accent, 16))
        else:
            self.meeting_lbl.setText(tr("home.meeting_none"))
            self.meeting_icon.setPixmap(icons.pixmap("clock", p.text3, 16))

    def refresh_veiled(self) -> None:
        while self.veiled_list.count():
            it = self.veiled_list.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        c = self.app.controller
        p = theme.current()
        if not c.armed:
            self.veiled_list.addWidget(label(tr("home.veiled_off"), "Faint"))
            return
        rows = [(w, False) for w in c.plan.protected] + [(w, True) for w in c.plan.unveiled]
        if not rows and not c.plan.text_count:
            self.veiled_list.addWidget(label(tr("home.veiled_none"), "Faint"))
            return
        seen = set()
        for w, shown in rows[:8]:
            if w.hwnd in seen:
                continue
            seen.add(w.hwnd)
            r = QHBoxLayout()
            ic = QLabel()
            ic.setPixmap(icons.pixmap("eye" if shown else "lock", p.warn if shown else p.accent, 18))
            r.addWidget(ic)
            name = friendly_app_name(w.process) or tr("label.default")
            if w.hwnd in c.forced:
                name = tr("act.test")
            col = QVBoxLayout()
            col.setSpacing(0)
            col.addWidget(label(name, wrap=False))
            if shown:
                col.addWidget(label(tr("home.shown_note"), "Small"))
            r.addLayout(col, 1)
            b = button(tr("home.veil_again") if shown else tr("home.show"), "ghost")
            b.clicked.connect(lambda _=False, h=w.hwnd, sh=shown: c.unveil(h, not sh))
            r.addWidget(b)
            holder = QWidget()
            holder.setLayout(r)
            self.veiled_list.addWidget(holder)
        if c.plan.text_count:
            self.veiled_list.addWidget(label(tr("home.text_items", n=c.plan.text_count), "Faint"))

    def refresh_stats(self) -> None:
        st = self.app.stats.today
        self.st_windows.set_value(str(st["windows_veiled"]))
        self.st_text.set_value(str(st["text_veiled"]))
        self.st_curtain.set_value(str(st["curtain_uses"]))
        secs = st["protected_seconds"]
        c = self.app.controller
        if c.armed and c._arm_time:
            import time

            secs += int(time.monotonic() - c._arm_time)
        m = secs // 60
        self.st_time.set_value(tr("stats.minutes", n=m) if m < 60 else tr("stats.hours", h=m // 60, m=m % 60))


# =========================================================================== Protection
class WindowPicker(QDialog):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.setWindowTitle(tr("picker.title"))
        self.setMinimumSize(560, 460)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(10)
        lay.addWidget(label(tr("picker.title"), "SectionTitle"))
        lay.addWidget(label(tr("picker.desc"), "Muted"))
        self.list = QListWidget()
        self.list.setAccessibleName(tr("picker.title"))
        self.list.itemDoubleClicked.connect(lambda _i: self._add_app())
        self.list.currentRowChanged.connect(self._sel)
        lay.addWidget(self.list, 1)
        row = QHBoxLayout()
        rb = button(tr("picker.refresh"), "ghost", "refresh")
        rb.clicked.connect(self.fill)
        row.addWidget(rb)
        row.addStretch(1)
        self.b_title = button(tr("picker.add_title"))
        self.b_title.clicked.connect(self._add_title)
        self.b_app = button(tr("picker.add_app"), "primary")
        self.b_app.clicked.connect(self._add_app)
        row.addWidget(self.b_title)
        row.addWidget(self.b_app)
        lay.addLayout(row)
        self.result = None
        self.fill()

    def fill(self) -> None:
        self.list.clear()
        p = theme.current()
        apps = {r["value"].lower() for r in self.app.settings.app_rules}
        seen = set()
        for w in self.app.platform.enumerate_windows(self.app.controller.own_pids):
            if w.own or not w.title.strip() or not w.process:
                continue
            key = (w.process, w.title)
            if key in seen:
                continue
            seen.add(key)
            extra = f"  ·  {tr('picker.protected')}" if w.process.lower() in apps else ""
            it = QListWidgetItem(icons.icon("windows", p.text2, 18), f"{friendly_app_name(w.process)}  —  {w.title[:70]}{extra}")
            it.setData(Qt.UserRole, (w.process, w.title))
            self.list.addItem(it)
        if not self.list.count():
            it = QListWidgetItem(tr("picker.empty"))
            it.setFlags(Qt.NoItemFlags)
            self.list.addItem(it)
        self._sel(-1)

    def _sel(self, row: int) -> None:
        ok = row >= 0 and self.list.item(row) is not None and self.list.item(row).data(Qt.UserRole) is not None
        self.b_app.setEnabled(ok)
        self.b_title.setEnabled(ok)

    def _current(self):
        it = self.list.currentItem()
        return it.data(Qt.UserRole) if it else None

    def _add_app(self) -> None:
        d = self._current()
        if d:
            self.result = ("app", d[0])
            self.accept()

    def _add_title(self) -> None:
        d = self._current()
        if d:
            self.result = ("title", d[1][:60])
            self.accept()


class ProtectionPage(Page):
    def __init__(self, app):
        super().__init__(app, tr("nav.protection"), tr("prot.subtitle"))
        c1 = Card(tr("prot.apps"), tr("prot.apps_desc"))
        self.apps = ListEditor(self.s.app_rules, tr("prot.apps_ph"), True, clean_app_value, accessible=tr("prot.apps"))
        self.apps.changed.connect(self._apps_changed)
        c1.add(self.apps)
        pick = button(tr("prot.pick"), "", "windows")
        pick.clicked.connect(self._pick)
        pr = QHBoxLayout()
        pr.addWidget(pick)
        pr.addStretch(1)
        c1.add_layout(pr)
        self.lay.addWidget(c1)

        c2 = Card(tr("prot.titles"), tr("prot.titles_desc"))
        self.titles = ListEditor(self.s.title_rules, tr("prot.titles_ph"), True, clean_title_value, accessible=tr("prot.titles"))
        self.titles.changed.connect(self._titles_changed)
        c2.add(self.titles)
        c2.add(label(tr("prot.browser_note"), "Faint"))
        self.lay.addWidget(c2)

        c3 = Card(tr("prot.presets"))
        chips = QHBoxLayout()
        chips.setSpacing(8)
        for pid in PRESETS:
            b = button(tr(f"preset.{pid}"), "", "plus")
            b.setObjectName("Chip")
            b.clicked.connect(lambda _=False, x=pid: self._preset(x))
            chips.addWidget(b)
        chips.addStretch(1)
        c3.add_layout(chips)
        self.lay.addWidget(c3)

        c4 = Card()
        c4.add(toggle_row(tr("prot.notif"), tr("prot.notif_desc"), self.s.block_notification_corner,
                          self.setter("block_notification_corner")))
        size = combo([(tr(f"size.{k}"), k) for k in CORNER_SIZES], self.s.notification_corner_size,
                     self.setter("notification_corner_size"), tr("prot.size"))
        c4.add(SettingRow(tr("prot.size"), "", size))
        c4.divider()
        c4.add(toggle_row(tr("prot.smart"), tr("prot.smart_desc"), self.s.smart_occlusion, self.setter("smart_occlusion")))
        self.lay.addWidget(c4)
        self.finish()

    def _apps_changed(self, items) -> None:
        self.s.app_rules = items
        self.save()

    def _titles_changed(self, items) -> None:
        self.s.title_rules = items
        self.save()

    def _pick(self) -> None:
        dlg = WindowPicker(self.app, self.window())
        if dlg.exec() == QDialog.Accepted and dlg.result:
            kind, value = dlg.result
            if kind == "app":
                if self.apps.add_value(value):
                    self.app.toast(tr("preset.added", n=1))
            else:
                if self.titles.add_value(value):
                    self.app.toast(tr("preset.added", n=1))

    def _preset(self, pid: str) -> None:
        apps, titles = preset_rules([pid])
        n = 0
        have_a = {r["value"].lower() for r in self.s.app_rules}
        have_t = {r["value"].lower() for r in self.s.title_rules}
        for r in apps:
            if r.value.lower() not in have_a:
                self.s.app_rules.append(r.to_dict())
                n += 1
        for r in titles:
            if r.value.lower() not in have_t:
                self.s.title_rules.append(r.to_dict())
                n += 1
        self.apps.set_items(self.s.app_rules)
        self.titles.set_items(self.s.title_rules)
        self.save()
        self.app.toast(tr("preset.added", n=n) if n else tr("preset.none"), "ok" if n else "info")


# =========================================================================== Sensitive text
class TextPage(Page):
    def __init__(self, app):
        super().__init__(app, tr("nav.text"), tr("text.subtitle"))
        c1 = Card()
        c1.add(toggle_row(tr("text.enable"), tr("text.enable_desc"), self.s.text_scan_enabled, self._enable))
        self.engine_bar = InfoBar("", "info")
        c1.add(self.engine_bar)
        speed = combo([(tr(f"speed.{k}"), k) for k in SCAN_SPEEDS], self.s.text_scan_speed, self.setter("text_scan_speed"),
                      tr("text.speed"))
        c1.add(SettingRow(tr("text.speed"), "", speed))
        self.lay.addWidget(c1)

        c2 = Card(tr("text.kinds"))
        for key, attr in (("iban", "detect_iban"), ("cards", "detect_cards"), ("emails", "detect_emails"),
                          ("phones", "detect_phones"), ("secrets", "detect_secrets")):
            c2.add(toggle_row(tr(f"kind.{key}"), tr(f"kind.{key}_desc"), getattr(self.s, attr), self.setter(attr)))
        self.lay.addWidget(c2)

        c3 = Card(tr("text.words"), tr("text.words_desc"))
        words = ListEditor(self.s.custom_words, tr("text.words_ph"), False, lambda v: " ".join(v.split()),
                           accessible=tr("text.words"))
        words.changed.connect(self.setter("custom_words"))
        c3.add(words)
        self.lay.addWidget(c3)

        c4 = Card(tr("text.ignore"), tr("text.ignore_desc"))
        ign = ListEditor(self.s.ignore_values, tr("text.ignore_ph"), False, lambda v: v.strip(), min_len=3,
                         accessible=tr("text.ignore"))
        ign.changed.connect(self.setter("ignore_values"))
        c4.add(ign)
        self.lay.addWidget(c4)
        self.lay.addWidget(InfoBar(tr("text.limit"), "warn"))
        self.finish()
        app.controller.text_engine_changed.connect(self.refresh_engine)
        self.refresh_engine()

    def _enable(self, on: bool) -> None:
        self.s.text_scan_enabled = on
        self.save()
        QTimer.singleShot(50, self.refresh_engine)

    def refresh_engine(self) -> None:
        c = self.app.controller
        st = c.text_engine_status()
        if not self.s.text_scan_enabled or st == "off":
            self.engine_bar.hide()
            return
        self.engine_bar.show()
        if st == "starting":
            self.engine_bar.set_text("…", "info")
            return
        if st == "ready":
            langs = ", ".join(language_name(t) for t in (c.scanner.languages if c.scanner else []))
            installed = c.scanner.installed if c.scanner else []
            need_ar = c._want_arabic()
            if need_ar and not any(t.lower().startswith("ar") for t in (installed or c.scanner.languages)):
                self.engine_bar.set_text(tr("text.engine_ready", langs=langs) + "\n" + tr("text.engine_noarabic"), "warn")
            else:
                self.engine_bar.set_text(tr("text.engine_ready", langs=langs), "ok")
        else:
            self.engine_bar.set_text(tr("text.engine_missing"), "error")


# =========================================================================== Automation
class HotkeyDialog(QDialog):
    def __init__(self, app, which: str, parent=None):
        super().__init__(parent)
        self.app = app
        self.which = which
        self.value = ""
        self.setWindowTitle(tr("hk.shield" if which == "shield" else "hk.curtain"))
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(10)
        lay.addWidget(label(tr("hk.press"), "Muted"))
        self.edit = QKeySequenceEdit()
        try:
            self.edit.setMaximumSequenceLength(1)
        except AttributeError:
            pass
        self.edit.setAccessibleName(tr("hk.press"))
        lay.addWidget(self.edit)
        self.err = label("", "Faint")
        self.err.setStyleSheet(f"color: {theme.current().danger};")
        lay.addWidget(self.err)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("common.ok"))
        bb.button(QDialogButtonBox.Cancel).setText(tr("common.cancel"))
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.edit.setFocus()

    def _ok(self) -> None:
        seq = self.edit.keySequence()
        text = seq.toString(QKeySequence.PortableText).split(",")[0].strip()
        try:
            parse_hotkey(text)
            text = format_hotkey(text)
        except ValueError:
            self.err.setText(tr("hk.invalid"))
            return
        other = self.app.settings.hotkey_curtain if self.which == "shield" else self.app.settings.hotkey_shield
        if other and text.lower() == other.lower():
            self.err.setText(tr("hk.same"))
            return
        res = self.app.controller.test_hotkey(text, self.which)
        if res == "taken":
            self.err.setText(tr("hk.taken", key=text))
            return
        self.value = text
        self.accept()


class AutomationPage(Page):
    def __init__(self, app):
        super().__init__(app, tr("nav.automation"), tr("auto.subtitle"))
        c1 = Card()
        c1.add(toggle_row(tr("auto.arm"), tr("auto.arm_desc"), self.s.auto_arm, self.setter("auto_arm")))
        c1.add(toggle_row(tr("auto.disarm"), tr("auto.disarm_desc"), self.s.auto_disarm, self.setter("auto_disarm")))
        self.lay.addWidget(c1)
        c2 = Card(tr("auto.apps"))
        apps = ListEditor(self.s.meeting_apps, tr("auto.apps_ph"), True, clean_app_value, accessible=tr("auto.apps"))
        apps.changed.connect(self.setter("meeting_apps"))
        c2.add(apps)
        self.lay.addWidget(c2)
        c3 = Card(tr("auto.titles"), tr("auto.titles_desc"))
        tl = ListEditor(self.s.meeting_titles, tr("auto.titles_ph"), False, clean_title_value, min_len=3,
                        accessible=tr("auto.titles"))
        tl.changed.connect(self.setter("meeting_titles"))
        c3.add(tl)
        self.lay.addWidget(c3)

        c4 = Card(tr("auto.hotkeys"), tr("auto.hotkeys_desc"))
        self.hk_rows = {}
        for which in ("shield", "curtain"):
            row = QHBoxLayout()
            name = label(tr(f"hk.{which}"), wrap=False)
            f = name.font()
            f.setWeight(QFont.DemiBold)
            name.setFont(f)
            row.addWidget(name, 1)
            cap = QLabel()
            cap.setObjectName("KeyCap")
            row.addWidget(cap)
            ch = button(tr("hk.change"), "", "keyboard")
            ch.clicked.connect(lambda _=False, w=which: self._change(w))
            row.addWidget(ch)
            cl = button(tr("hk.clear"), "ghost")
            cl.clicked.connect(lambda _=False, w=which: self._set_hotkey(w, ""))
            row.addWidget(cl)
            c4.add_layout(row)
            st = label("", "Faint")
            c4.add(st)
            self.hk_rows[which] = (cap, st)
        self.lay.addWidget(c4)

        c5 = Card()
        self.startup_sw = ToggleSwitch(False, accessible_name=tr("auto.startup"))
        self.startup_row = SettingRow(tr("auto.startup"), tr("auto.startup_desc"), self.startup_sw)
        c5.add(self.startup_row)
        self.startup_note = label("", "Faint")
        c5.add(self.startup_note)
        c5.add(toggle_row(tr("set.tray"), "", self.s.close_to_tray, self.setter("close_to_tray")))
        self.lay.addWidget(c5)
        self.finish()
        self._load_startup()
        self.startup_sw.toggled.connect(self._startup)
        app.controller.hotkeys_changed.connect(self.refresh_hotkeys)
        self.refresh_hotkeys()

    def refresh_hotkeys(self) -> None:
        st = self.app.controller.hotkey_status
        for which, (cap, note) in self.hk_rows.items():
            val = getattr(self.s, f"hotkey_{which}")
            cap.setText(val or tr("hk.none"))
            s = st.get(which, "")
            note.setVisible(s in ("taken",))
            if s == "taken":
                note.setText(tr("hk.taken", key=val))
                note.setStyleSheet(f"color: {theme.current().danger};")

    def _change(self, which: str) -> None:
        dlg = HotkeyDialog(self.app, which, self.window())
        if dlg.exec() == QDialog.Accepted and dlg.value:
            self._set_hotkey(which, dlg.value)

    def _set_hotkey(self, which: str, value: str) -> None:
        setattr(self.s, f"hotkey_{which}", value)
        self.save()
        self.refresh_hotkeys()

    def _load_startup(self) -> None:
        st = self.app.startup.state()
        self.startup_sw.blockSignals(True)
        self.startup_sw.setChecked(st == "enabled")
        self.startup_sw.blockSignals(False)
        self.startup_sw.setEnabled(st not in ("unsupported",))
        if st == "blocked":
            self.startup_note.setText(tr("auto.startup_blocked"))
            self.startup_note.show()
        elif st == "unsupported":
            self.startup_note.setText(tr("auto.startup_unsupported"))
            self.startup_note.show()
        else:
            self.startup_note.hide()

    def _startup(self, on: bool) -> None:
        self.app.startup.set_enabled(on)
        self._load_startup()


# =========================================================================== Appearance
class StyleSwatch(QAbstractButton):
    def __init__(self, style: str, text: str):
        super().__init__()
        self.style_name = style
        self.setCheckable(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(150, 112)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(text)
        self.setToolTip(text)
        self.text_ = text

    def paintEvent(self, _e) -> None:
        p = theme.current()
        pt = QPainter(self)
        pt.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        sw = QRectF(r.left() + 8, r.top() + 8, r.width() - 16, r.height() - 40)
        pt.save()
        from PySide6.QtGui import QPainterPath

        path = QPainterPath()
        path.addRoundedRect(sw, 8, 8)
        pt.setClipPath(path)
        paint_veil(pt, sw, self.style_name, "", 0, "window")
        pt.restore()
        pm = icons.pixmap("lock", "#FFFFFF", 22, 2.0)
        pt.drawPixmap(int(sw.center().x() - 11), int(sw.center().y() - 11), pm)
        pt.setPen(p.text if self.isChecked() else p.text2)
        pt.setFont(theme.font(13, QFont.DemiBold if self.isChecked() else QFont.Normal))
        pt.drawText(QRectF(r.left(), sw.bottom() + 4, r.width(), 26), Qt.AlignCenter, self.text_)
        from PySide6.QtGui import QPen, QColor

        pt.setPen(QPen(QColor(p.primary if self.isChecked() else p.border), 2 if self.isChecked() else 1))
        pt.setBrush(Qt.NoBrush)
        pt.drawRoundedRect(r, 12, 12)
        if self.hasFocus():
            pt.setPen(QPen(QColor(p.primary_hover), 1, Qt.DashLine))
            pt.drawRoundedRect(r.adjusted(3, 3, -3, -3), 10, 10)
        pt.end()


class AppearancePage(Page):
    def __init__(self, app):
        super().__init__(app, tr("nav.appearance"), tr("look.subtitle"))
        c1 = Card(tr("look.style"), tr("look.style_desc"))
        row = QHBoxLayout()
        row.setSpacing(12)
        self.swatches = []
        for st in ("graphite", "midnight", "stripes", "brand"):
            sw = StyleSwatch(st, tr(f"style.{st}"))
            sw.setChecked(self.s.veil_style == st)
            sw.clicked.connect(lambda _=False, x=st: self._style(x))
            row.addWidget(sw)
            self.swatches.append(sw)
        row.addStretch(1)
        c1.add_layout(row)
        c1.divider()
        lm = combo([(tr("label.generic"), "generic"), (tr("label.app"), "app"), (tr("label.none"), "none")],
                   self.s.veil_label_mode, self._label_mode, tr("look.label"))
        c1.add(SettingRow(tr("look.label"), tr("look.label_desc"), lm))
        self.label_edit = QLineEdit(self.s.veil_label_text)
        self.label_edit.setPlaceholderText(tr("label.default"))
        self.label_edit.setMaxLength(40)
        self.label_edit.setMinimumWidth(220)
        self.label_edit.setAccessibleName(tr("label.text"))
        self.label_edit.editingFinished.connect(lambda: self.setter("veil_label_text")(self.label_edit.text().strip()))
        self.label_row = SettingRow(tr("label.text"), "", self.label_edit)
        self.label_row.setVisible(self.s.veil_label_mode == "generic")
        c1.add(self.label_row)
        self.lay.addWidget(c1)

        c2 = Card(tr("look.curtain"))
        msg = QLineEdit(self.s.curtain_message)
        msg.setPlaceholderText(tr("curtain.default"))
        msg.setMaxLength(80)
        msg.setMinimumWidth(260)
        msg.setAccessibleName(tr("curtain.msg"))
        msg.editingFinished.connect(lambda: self.setter("curtain_message")(msg.text().strip()))
        c2.add(SettingRow(tr("curtain.msg"), "", msg))
        c2.add(toggle_row(tr("curtain.clock"), "", self.s.curtain_show_clock, self.setter("curtain_show_clock")))
        tryb = button(tr("act.curtain"), "", "curtain")
        tryb.clicked.connect(lambda: app.controller.set_curtain(True))
        tr_row = QHBoxLayout()
        tr_row.addWidget(tryb)
        tr_row.addStretch(1)
        c2.add_layout(tr_row)
        c2.add(label(tr("hud.curtain_hint", key=self.s.hotkey_curtain or "Esc"), "Faint"))
        self.lay.addWidget(c2)

        c3 = Card()
        th = combo([(tr("theme.system"), "system"), (tr("theme.light"), "light"), (tr("theme.dark"), "dark")],
                   self.s.theme, app.set_theme, tr("look.theme"))
        c3.add(SettingRow(tr("look.theme"), "", th))
        lg = combo([(tr("lang.auto"), "auto"), ("English", "en"), ("العربية", "ar")], self.s.language, app.set_language,
                   tr("look.language"))
        c3.add(SettingRow(tr("look.language"), "", lg))
        c3.divider()
        c3.add(toggle_row(tr("look.hud"), tr("act.hud_desc"), self.s.show_hud_on_arm, self.setter("show_hud_on_arm")))
        self.lay.addWidget(c3)
        self.finish()

    def _style(self, st: str) -> None:
        for sw in self.swatches:
            sw.setChecked(sw.style_name == st)
        self.s.veil_style = st
        self.save()

    def _label_mode(self, mode: str) -> None:
        self.s.veil_label_mode = mode
        self.label_row.setVisible(mode == "generic")
        self.save()


# =========================================================================== Settings
class SettingsPage(Page):
    def __init__(self, app):
        super().__init__(app, tr("nav.settings"), tr("set.subtitle"))
        c1 = Card()
        c1.add(toggle_row(tr("set.hide"), tr("set.hide_desc"), self.s.hide_from_capture, self._hide))
        self.lay.addWidget(c1)

        c2 = Card(tr("set.data"), tr("set.data_desc"))
        r = QHBoxLayout()
        r.setSpacing(8)
        for text, icon_name, fn in ((tr("set.export"), "download", app.export_settings),
                                    (tr("set.import"), "upload", app.import_settings),
                                    (tr("set.reset_stats"), "rotate", app.clear_stats),
                                    (tr("set.reset"), "refresh", app.reset_settings)):
            b = button(text, "", icon_name)
            b.clicked.connect(fn)
            r.addWidget(b)
        r.addStretch(1)
        c2.add_layout(r)
        self.lay.addWidget(c2)

        c3 = Card(tr("set.help"))
        r2 = QHBoxLayout()
        r2.setSpacing(8)
        for text, icon_name, fn in ((tr("set.logs"), "folder", app.open_logs),
                                    (tr("set.diag"), "copy", app.copy_diagnostics),
                                    (tr("set.onboarding"), "info", app.show_onboarding)):
            b = button(text, "", icon_name)
            b.clicked.connect(fn)
            r2.addWidget(b)
        r2.addStretch(1)
        c3.add_layout(r2)
        c3.divider()
        c3.add(label(tr("set.limits"), "SectionTitle"))
        for k in ("limit.1", "limit.2", "limit.3"):
            row = QHBoxLayout()
            dot = QLabel()
            dot.setPixmap(icons.pixmap("info", theme.current().text3, 16))
            row.addWidget(dot, 0, Qt.AlignTop)
            row.addWidget(label(tr(k), "Muted"), 1)
            c3.add_layout(row)
        self.lay.addWidget(c3)

        c4 = Card(tr("set.about"))
        top = QHBoxLayout()
        lg = QLabel()
        lg.setPixmap(icons.logo_pixmap(56))
        top.addWidget(lg)
        col = QVBoxLayout()
        col.setSpacing(2)
        nm = label(f"{APP_NAME}  ·  {tr('app.name')}" if tr("app.name") != APP_NAME else APP_NAME, "SectionTitle")
        col.addWidget(nm)
        col.addWidget(label(tr("about.version", v=VERSION), "Muted"))
        col.addWidget(label(tr("about.copyright"), "Faint"))
        top.addLayout(col, 1)
        c4.add_layout(top)
        policy = (resource_dir() / "privacy.html").as_uri() + ("#ar" if is_rtl() else "#en")
        links = QHBoxLayout()
        for text, icon_name, url in ((tr("about.privacy"), "lock", policy),
                                     (tr("about.support"), "globe", SUPPORT_URL)):
            b = button(text, "link", icon_name)
            b.clicked.connect(lambda _=False, u=url: app.open_url(u))
            links.addWidget(b)
        links.addStretch(1)
        c4.add_layout(links)
        self.lay.addWidget(c4)
        self.finish()

    def _hide(self, on: bool) -> None:
        self.s.hide_from_capture = on
        self.save()
        self.app.apply_capture_exclusion()



