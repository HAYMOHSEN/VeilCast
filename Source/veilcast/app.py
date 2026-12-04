"""Application start-up and wiring."""
from __future__ import annotations

import getpass
import hashlib
import json
import logging
import logging.handlers
import os
import platform as _pyplatform
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, QUrl, qVersion
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon, QWidget

from . import APP_NAME, SUPPORT_URL, VERSION
from .core import paths
from .core.config import Settings, SettingsStore
from .core.stats import Stats
from .platform.base import Platform, get_platform
from .platform.startup import StartupManager, launched_by_startup_task
from .ui import icons, theme
from .ui.controller import ShieldController
from .ui.hud import PresenterBar
from .ui.i18n import is_rtl, language, set_language, tr

log = logging.getLogger("veilcast")


# --------------------------------------------------------------------------- logging
def setup_logging() -> Path:
    folder = paths.logs_dir()
    path = folder / "veilcast.log"
    root = logging.getLogger()
    if any(isinstance(h, logging.handlers.RotatingFileHandler) for h in root.handlers):
        return path
    root.setLevel(logging.INFO)
    fh = logging.handlers.RotatingFileHandler(path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(fh)
    if not getattr(sys, "frozen", False):
        sh = logging.StreamHandler()
        sh.setLevel(logging.WARNING)
        root.addHandler(sh)
    return path


class CaptureGuard(QObject):
    """Hides every VeilCast window from screen capture as it appears.

    Veils, the curtain and the test window opt out (they must be seen by the
    audience) by setting the ``veilcast_capture`` property to "allow".
    """

    def __init__(self, app: "VeilCastApp"):
        super().__init__()
        self.app = app

    def eventFilter(self, obj, ev) -> bool:  # noqa: N802
        t = ev.type()
        if isinstance(obj, QWidget) and obj.isWindow():
            if t == QEvent.Show:
                self.app.exclude_window(obj)
            elif t in (QEvent.WindowActivate, QEvent.WindowDeactivate):
                self.app.keep_above_veils(obj, t == QEvent.WindowActivate)
        return False


class VeilCastApp(QObject):
    def __init__(self, qapp: QApplication, argv: Optional[List[str]] = None, platform: Optional[Platform] = None,
                 engine_factory=None, interactive: bool = True):
        super().__init__()
        self.qapp = qapp
        self.argv = list(argv or [])
        self.interactive = interactive
        self.store = SettingsStore()
        self.settings: Settings = self.store.load()
        self.load_status = self.store.last_status
        set_language(self.settings.language)
        theme.load_fonts()
        qapp.setFont(theme.app_font(14))
        qapp.setLayoutDirection(Qt.RightToLeft if is_rtl() else Qt.LeftToRight)
        theme.apply(qapp, self.settings.theme, is_rtl())
        qapp.setWindowIcon(icons.app_icon())
        self.platform = platform or get_platform()
        self.stats = Stats()
        self.startup = StartupManager(self.platform.is_packaged())
        self.capture_status = "off"
        self.preview = None
        self.test_window = None
        self.tray: Optional[QSystemTrayIcon] = None
        self._last_crash_note = 0.0
        self.quitting = False  # set when VeilCast (or Windows sign-out) really wants to exit

        self.controller = ShieldController(self.platform, self.settings, self.stats, engine_factory)
        self.controller.own_pids = {os.getpid()}
        self.guard = CaptureGuard(self)
        qapp.installEventFilter(self.guard)

        self.hud = PresenterBar()
        self.hud.toggle_shield.connect(self.controller.toggle)
        self.hud.toggle_curtain.connect(lambda: self.controller.set_curtain(not self.controller.curtain))
        self.hud.open_preview.connect(self.show_preview)
        self.hud.open_main.connect(self.show_main)
        self.hud.moved.connect(self._hud_moved)
        self.controller.topmost_extra.append(self.hud)
        self.controller.ui_above = lambda: [w for w in QApplication.topLevelWidgets()
                                            if getattr(w, "_vc_topmost", False) and w.isVisible()]

        from .ui.main_window import MainWindow

        self.window = MainWindow(self)
        self.controller.state_changed.connect(self._on_state)
        self.controller.plan_changed.connect(self._on_plan)
        self.controller.notify.connect(self.notify)
        self.controller.hotkeys_changed.connect(self._on_hotkeys)
        self._on_hotkeys(self.controller.hotkey_status)
        self._init_tray()
        self._on_state()
        qapp.aboutToQuit.connect(self.shutdown)
        # Windows sign-out / shutdown: let the windows close instead of hiding to the tray
        qapp.commitDataRequest.connect(lambda *_a: setattr(self, "quitting", True))
        try:
            qapp.styleHints().colorSchemeChanged.connect(self._system_theme_changed)
        except Exception:
            pass

    # ------------------------------------------------------------------ start
    def start(self, minimized: bool = False) -> None:
        if not minimized:
            self.show_main()
        if self.load_status == "recovered":
            QTimer.singleShot(600, lambda: self.toast(tr("msg.recovered"), "warn"))
        elif self.load_status == "reset":
            QTimer.singleShot(600, lambda: self.toast(tr("msg.reset_corrupt"), "warn"))
        if not self.settings.onboarding_done and self.interactive:
            QTimer.singleShot(350, self.show_onboarding)
        log.info("VeilCast %s started on %s (%s), packaged=%s, lang=%s", VERSION, self.platform.os_description(),
                 self.platform.name, self.platform.is_packaged(), language())

    # ------------------------------------------------------------------ settings
    def save_settings(self) -> None:
        if not self.store.save(self.settings):
            self.toast(tr("msg.save_failed"), "error")
        self.controller.reload_settings()
        self.hud.set_hotkeys(self.settings.hotkey_shield, self.settings.hotkey_curtain)

    def set_theme(self, value: str) -> None:
        self.settings.theme = value
        self.save_settings()
        self.rebuild_ui()

    def set_language(self, value: str) -> None:
        self.settings.language = value
        self.save_settings()
        set_language(value)
        self.rebuild_ui()

    def _system_theme_changed(self, *_a) -> None:
        if self.settings.theme == "system":
            self.rebuild_ui()

    def rebuild_ui(self) -> None:
        self.qapp.setLayoutDirection(Qt.RightToLeft if is_rtl() else Qt.LeftToRight)
        theme.apply(self.qapp, self.settings.theme, is_rtl())
        icons.pixmap.cache_clear()
        self.window.build()
        self.hud.set_hotkeys(self.settings.hotkey_shield, self.settings.hotkey_curtain)
        self.hud.refresh()
        self._on_state()
        self._build_tray_menu()
        if self.preview is not None:
            self.preview.close()
            self.preview.deleteLater()
            self.preview = None
        if self.test_window is not None and self.test_window.isVisible():
            self.test_window.close()

    # ------------------------------------------------------------------ capture exclusion
    def exclude_window(self, w: QWidget) -> None:
        if w.property("veilcast_capture") == "allow":
            return
        from .ui.overlays import CurtainWindow, VeilWindow
        from .ui.test_window import TestWindow

        if isinstance(w, (VeilWindow, CurtainWindow, TestWindow)):
            return
        try:
            res = self.platform.set_exclude_from_capture(int(w.winId()), self.settings.hide_from_capture)
        except Exception:
            log.debug("capture exclusion failed", exc_info=True)
            return
        if w is self.window:
            new = res if self.settings.hide_from_capture else "off"
            if new != self.capture_status:
                self.capture_status = new
                log.info("capture exclusion: %s", new)
                self._refresh_home_capture()

    def _is_veilcast_ui(self, w: QWidget) -> bool:
        from .ui.hud import PresenterBar
        from .ui.overlays import CurtainWindow, VeilWindow
        from .ui.test_window import TestWindow

        return not isinstance(w, (VeilWindow, CurtainWindow, TestWindow, PresenterBar))

    def keep_above_veils(self, w: QWidget, active: bool) -> None:
        """While you work in VeilCast with the shield on, its window sits above the veils.

        Veils are always-on-top, so without this a veil over an app behind
        VeilCast would also cover VeilCast's own controls. The veil itself
        stays in place underneath, so the audience still sees it.
        """
        if not self._is_veilcast_ui(w):
            return
        try:
            on = bool(active and (self.controller.armed or self.controller.curtain))
            if on or getattr(w, "_vc_topmost", False):
                self.platform.set_topmost(int(w.winId()), on)
                w._vc_topmost = on
        except RuntimeError:
            pass

    def _sync_topmost(self) -> None:
        aw = QApplication.activeWindow()
        for w in QApplication.topLevelWidgets():
            if w.isVisible() and self._is_veilcast_ui(w):
                self.keep_above_veils(w, w is aw)

    def apply_capture_exclusion(self) -> None:
        for w in QApplication.topLevelWidgets():
            if w.isVisible():
                self.exclude_window(w)
        if not self.settings.hide_from_capture:
            self.capture_status = "off"
        self._refresh_home_capture()

    def _refresh_home_capture(self) -> None:
        from .ui.pages import HomePage

        try:
            pg = self.window.page(HomePage)
            if pg is not None:
                pg.refresh_capture()
        except (RuntimeError, AttributeError):
            pass

    # ------------------------------------------------------------------ windows
    def show_main(self) -> None:
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    def toggle_hud(self) -> None:
        if self.hud.isVisible():
            self.hud.hide()
        else:
            self.hud.place(self.settings.hud_pos)
            self.hud.show()
            self.controller._raise_extras()

    def _hud_moved(self, pos: list) -> None:
        self.settings.hud_pos = pos
        self.store.save(self.settings)

    def show_preview(self) -> None:
        from .ui.preview import AudienceView

        if self.preview is None:
            self.preview = AudienceView(self.controller)
        self.preview.show()
        self.preview.raise_()
        self.preview.activateWindow()

    def open_test_window(self) -> None:
        from .ui.test_window import TestWindow

        if self.test_window is None:
            tw = TestWindow()
            tw.setProperty("veilcast_capture", "allow")
            tw.whole_changed.connect(lambda on: self._test_whole(on))
            tw.closed.connect(self._test_closed)
            self.test_window = tw
        tw = self.test_window
        tw.show()
        tw.raise_()
        tw.activateWindow()
        self._test_whole(tw.whole.isChecked())

    def _test_whole(self, on: bool) -> None:
        if self.test_window is None:
            return
        h = int(self.test_window.winId())
        self.controller.set_forced(h, on, scan=True)

    def _test_closed(self) -> None:
        if self.test_window is not None:
            self.controller.forget_window(int(self.test_window.winId()))
            self.test_window.deleteLater()
            self.test_window = None

    def show_onboarding(self) -> None:
        from .ui.onboarding import Onboarding

        while True:
            dlg = Onboarding(self, self.window if self.window.isVisible() else None)
            res = dlg.exec()
            if res == 2:  # language changed: rebuild and show again
                set_language(self.settings.language)
                self.rebuild_ui()
                continue
            break
        if not self.settings.onboarding_done:
            self.settings.onboarding_done = True
            self.save_settings()
        self.rebuild_ui()

    # ------------------------------------------------------------------ state
    def _on_state(self) -> None:
        c = self.controller
        self._sync_topmost()
        self.hud.set_state(c.armed, c.curtain, c.plan.window_count + c.plan.text_count)
        if c.armed and self.settings.show_hud_on_arm and not self.hud.isVisible():
            self.hud.place(self.settings.hud_pos)
            self.hud.show()
        if c.curtain and not self.hud.isVisible():
            self.hud.place(self.settings.hud_pos)
            self.hud.show()
        if c.curtain:
            self.hud.setToolTip(tr("hud.curtain_hint", key=self.settings.hotkey_curtain or "Esc"))
        else:
            self.hud.setToolTip(tr("hud.only_you"))
        c._raise_extras()
        if self.tray is not None:
            self.tray.setIcon(icons.tray_icon("curtain" if c.curtain else ("on" if c.armed else "off")))
            self.tray.setToolTip(f"VeilCast — {tr('status.curtain') if c.curtain else (tr('status.on') if c.armed else tr('status.off'))}")
            self._build_tray_menu()

    def _on_plan(self) -> None:
        c = self.controller
        self.hud.set_state(c.armed, c.curtain, c.plan.window_count + c.plan.text_count)

    def _on_hotkeys(self, status: dict) -> None:
        self.hud.set_hotkeys(self.settings.hotkey_shield, self.settings.hotkey_curtain)
        for name, st in status.items():
            if st == "taken":
                key = getattr(self.settings, f"hotkey_{name}")
                self.notify("warn", tr("tray.hotkey_fail", key=key))

    # ------------------------------------------------------------------ tray
    def _init_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            log.info("no system tray available")
            return
        self.tray = QSystemTrayIcon(icons.tray_icon("off"), self)
        self.tray.activated.connect(self._tray_activated)
        self._build_tray_menu()
        self.tray.show()

    def _build_tray_menu(self) -> None:
        if self.tray is None:
            return
        c = self.controller
        m = QMenu()
        p = theme.current()
        a = m.addAction(icons.icon("shield", p.text2, 18), (tr("tray.shield_off") if c.armed else tr("tray.shield_on")).replace("&", "&&"))
        a.triggered.connect(c.toggle)
        a = m.addAction(icons.icon("curtain", p.text2, 18), tr("act.curtain"))
        a.setCheckable(True)
        a.setChecked(c.curtain)
        a.triggered.connect(lambda: c.set_curtain(not c.curtain))
        a = m.addAction(icons.icon("pip", p.text2, 18), tr("act.hud"))
        a.triggered.connect(self.toggle_hud)
        a = m.addAction(icons.icon("eye", p.text2, 18), tr("act.preview"))
        a.triggered.connect(self.show_preview)
        m.addSeparator()
        a = m.addAction(tr("tray.open"))
        a.triggered.connect(self.show_main)
        a = m.addAction(tr("tray.quit"))
        a.triggered.connect(self.quit)
        old = self.tray.contextMenu()
        self.tray.setContextMenu(m)
        self._tray_menu = m
        if old is not None:
            old.deleteLater()

    def _tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.show_main()

    def notify(self, level: str, text: str) -> None:
        if self.tray is not None and self.tray.isVisible() and not self.window.isActiveWindow():
            icon = QSystemTrayIcon.Warning if level in ("warn", "error") else QSystemTrayIcon.Information
            self.tray.showMessage("VeilCast", text, icon, 5000)
        else:
            self.toast(text, {"info": "info", "warn": "warn", "error": "error"}.get(level, "ok"))

    def toast(self, text: str, level: str = "ok") -> None:
        try:
            self.window.show_toast(text, level)
        except RuntimeError:
            pass

    # ------------------------------------------------------------------ closing
    def handle_main_close(self) -> bool:
        """Return True to keep running in the tray instead of quitting."""
        if self.quitting:
            return False
        if self.settings.close_to_tray and self.tray is not None:
            self.window.hide()
            if not self.settings.tray_hint_shown:
                self.settings.tray_hint_shown = True
                self.store.save(self.settings)
                self.tray.showMessage("VeilCast", tr("tray.running"), QSystemTrayIcon.Information, 6000)
            return True
        if not self.confirm_quit():
            return True
        self.quitting = True
        QTimer.singleShot(0, self.quit)
        return False

    def confirm_quit(self) -> bool:
        if not (self.controller.armed or self.controller.curtain) or not self.interactive:
            return True
        box = QMessageBox(self.window)
        box.setIcon(QMessageBox.Question)
        box.setWindowTitle("VeilCast")
        box.setText(tr("quit.confirm"))
        yes = box.addButton(tr("common.yes_quit"), QMessageBox.AcceptRole)
        box.addButton(tr("common.cancel"), QMessageBox.RejectRole)
        box.exec()
        return box.clickedButton() is yes

    def quit(self) -> None:
        if self.window.isVisible() and not self.confirm_quit():
            return
        # Qt closes every window before quitting; without this flag the main window would
        # treat that as "close to tray", ignore it, and the quit would be cancelled.
        self.quitting = True
        self.shutdown()
        self.qapp.quit()

    def shutdown(self) -> None:
        if getattr(self, "_shut", False):
            return
        self._shut = True
        self.controller.shutdown()
        self.hud.hide()
        if self.tray is not None:
            self.tray.hide()
        self.store.save(self.settings)
        log.info("VeilCast stopped")

    # ------------------------------------------------------------------ settings page actions
    def export_settings(self) -> None:
        fn, _ = QFileDialog.getSaveFileName(self.window, tr("set.export"), str(Path.home() / "VeilCast-settings.json"),
                                            "JSON (*.json)")
        if not fn:
            return
        try:
            SettingsStore.export_to(self.settings, Path(fn))
            self.toast(tr("msg.export_ok"))
        except OSError:
            self.toast(tr("msg.export_fail"), "error")

    def import_settings(self) -> None:
        fn, _ = QFileDialog.getOpenFileName(self.window, tr("set.import"), str(Path.home()), "JSON (*.json)")
        if not fn:
            return
        try:
            new, _repaired = SettingsStore.import_from(Path(fn))
        except (OSError, ValueError):
            self.toast(tr("msg.import_fail"), "error")
            return
        new.onboarding_done = True
        new.tray_hint_shown = self.settings.tray_hint_shown
        new.hud_pos = self.settings.hud_pos
        if self._replace_settings(new):
            self.toast(tr("msg.import_ok"))

    def reset_settings(self) -> None:
        box = QMessageBox(self.window)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("VeilCast")
        box.setText(tr("msg.reset_confirm"))
        yes = box.addButton(tr("common.reset"), QMessageBox.DestructiveRole)
        box.addButton(tr("common.cancel"), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is not yes:
            return
        new = Settings(onboarding_done=True, tray_hint_shown=True, language=self.settings.language, theme=self.settings.theme)
        if self._replace_settings(new):
            self.toast(tr("msg.reset_done"))

    def _replace_settings(self, new: Settings) -> bool:
        if not self.store.save(new):
            self.toast(tr("msg.save_failed"), "error")
            return False
        self.settings = new
        self.controller.settings = new
        set_language(new.language)
        self.controller.reload_settings()
        self.rebuild_ui()
        return True

    def clear_stats(self) -> None:
        self.stats.reset()
        self.toast(tr("msg.stats_cleared"))

    def open_logs(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.logs_dir())))

    def open_url(self, url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))

    def diagnostics(self) -> str:
        c = self.controller
        scr = QGuiApplication.screens()
        s = self.settings
        lines = [
            f"VeilCast {VERSION}",
            f"OS: {self.platform.os_description()} · backend {self.platform.name} · packaged={self.platform.is_packaged()}",
            f"Python {_pyplatform.python_version()} · Qt {qVersion()}",
            f"Screens: {len(scr)} ({', '.join(f'{x.size().width()}x{x.size().height()}@{x.devicePixelRatio():g}' for x in scr)})",
            f"Capture exclusion: {self.capture_status}",
            f"Shield: {'on' if c.armed else 'off'} · curtain: {c.curtain} · veils: {c.overlays.count()}",
            f"Rules: {len(s.app_rules)} apps, {len(s.title_rules)} titles · smart overlap {s.smart_occlusion}",
            f"Text scan: {s.text_scan_enabled} ({s.text_scan_speed}) · engine {c.text_engine_status()} "
            f"{', '.join(c.scanner.languages) if c.scanner else ''} · last {c.last_scan_ms} ms",
            f"Hotkeys: {c.hotkey_status}",
            f"Auto on/off: {s.auto_arm}/{s.auto_disarm} · meeting apps listed {len(s.meeting_apps)}",
            f"Language: {language()} · theme {s.theme}",
            f"Data folder: {paths.data_dir()}",
        ]
        return "\n".join(lines)

    def copy_diagnostics(self) -> None:
        QGuiApplication.clipboard().setText(self.diagnostics())
        self.toast(tr("set.diag_copied"))

    # ------------------------------------------------------------------ errors
    def report_crash(self) -> None:
        now = time.monotonic()
        if now - self._last_crash_note < 60:
            return
        self._last_crash_note = now
        self.notify("error", tr("err.body"))


# --------------------------------------------------------------------------- single instance
def _instance_name() -> str:
    try:
        user = getpass.getuser()
    except Exception:
        user = "user"
    return "VeilCast-" + hashlib.sha1(user.encode("utf-8", "replace")).hexdigest()[:12]


def _signal_existing() -> bool:
    sock = QLocalSocket()
    sock.connectToServer(_instance_name())
    if sock.waitForConnected(400):
        sock.write(b"show\n")
        sock.flush()
        sock.waitForBytesWritten(400)
        sock.disconnectFromServer()
        return True
    return False


def _start_server(app: VeilCastApp) -> QLocalServer:
    server = QLocalServer()
    QLocalServer.removeServer(_instance_name())
    server.listen(_instance_name())

    def on_conn():
        s = server.nextPendingConnection()
        if s is None:
            return
        s.waitForReadyRead(300)
        if b"show" in bytes(s.readAll()):
            app.show_main()
        s.disconnectFromServer()

    server.newConnection.connect(on_conn)
    return server


# --------------------------------------------------------------------------- self-test (diagnostics)
def _selftest(app: VeilCastApp, out: str, protect: str) -> None:
    """Scripted check used to verify a build on a test machine.

    Protects ``protect`` (a program file name), turns the shield on, waits and
    writes what was found and veiled to ``out`` (JSON), then quits.
    """
    c = app.controller
    s = app.settings
    s.app_rules = [{"value": protect, "enabled": True}]
    s.title_rules = []
    s.block_notification_corner = True
    s.text_scan_enabled = True
    c.reload_settings()
    app.window.show()
    app.open_test_window()
    result = {"version": VERSION, "platform": app.platform.name, "os": app.platform.os_description(),
              "packaged": app.platform.is_packaged()}

    def step1():
        c.set_armed(True, user=True)
        QTimer.singleShot(1500, step2)

    def step2():
        c.set_curtain(True)
        QTimer.singleShot(700, step3)

    def step3():
        result["curtain_windows"] = len(c.curtains)
        c.set_curtain(False)
        QTimer.singleShot(500, step4)

    def step4():
        wins = app.platform.enumerate_windows(c.own_pids)
        result.update({
            "windows_seen": len(wins),
            "processes_seen": sorted({w.process for w in wins if w.process})[:40],
            "protected": [{"process": w.process, "rect": list(w.rect.as_tuple())} for w in c.plan.protected],
            "veil_windows": c.overlays.count(),
            "veil_rects": [list(v.rect_phys.as_tuple()) for v in c.overlays.active.values() if v.rect_phys],
            "monitors": [{"rect": list(m.rect.as_tuple()), "scale": m.scale, "primary": m.primary} for m in app.platform.monitors()],
            "capture_status": app.capture_status,
            "hotkeys": c.hotkey_status,
            "running_processes": len(app.platform.running_processes()),
            "startup_state": app.startup.state(),
            "text_engine": c.text_engine_status(),
            "text_languages": c.scanner.languages if c.scanner else [],
        })
        c.set_armed(False, user=True)
        result["veils_after_off"] = c.overlays.count()
        result["diagnostics"] = app.diagnostics()
        Path(out).write_text(json.dumps(result, indent=2), encoding="utf-8")
        app.quitting = True
        app.shutdown()
        app.qapp.quit()

    QTimer.singleShot(1200, step1)


# --------------------------------------------------------------------------- entry point
def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    selftest = next((a.split("=", 1)[1] for a in argv if a.startswith("--selftest=")), None)
    if selftest:
        # never touch the user's real settings during a self-test
        import tempfile

        paths.set_data_dir_override(tempfile.mkdtemp(prefix="veilcast-selftest-"))
    log_path = setup_logging()

    def excepthook(etype, value, tb):
        log.error("Unhandled error:\n%s", "".join(traceback.format_exception(etype, value, tb)))
        inst = getattr(excepthook, "app", None)
        if inst is not None:
            try:
                inst.report_crash()
            except Exception:
                pass

    sys.excepthook = excepthook
    threading.excepthook = lambda a: log.error("Thread error: %s", "".join(traceback.format_exception(a.exc_type, a.exc_value, a.exc_traceback)))

    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    qapp = QApplication(argv)
    qapp.setApplicationName(APP_NAME)
    qapp.setOrganizationName("Jotech")
    qapp.setApplicationVersion(VERSION)
    qapp.setQuitOnLastWindowClosed(False)

    if not selftest and _signal_existing():
        log.info("another instance is running; asked it to show itself")
        return 0
    try:
        app = VeilCastApp(qapp, argv, interactive=not selftest)
    except Exception:
        log.exception("start-up failed")
        QMessageBox.critical(None, "VeilCast", f"VeilCast could not start. Details are in:\n{log_path}\n\n{SUPPORT_URL}")
        return 1
    excepthook.app = app
    server = None if selftest else _start_server(app)  # noqa: F841 - kept alive
    if selftest:
        protect = next((a.split("=", 1)[1] for a in argv if a.startswith("--protect=")), "notepad.exe")
        app.settings.onboarding_done = True
        app.start(minimized=False)
        _selftest(app, selftest, protect)
    else:
        minimized = ("--startup" in argv or launched_by_startup_task()) and app.settings.start_minimized and app.tray is not None
        app.start(minimized=minimized)
    code = qapp.exec()
    app.shutdown()
    return code

