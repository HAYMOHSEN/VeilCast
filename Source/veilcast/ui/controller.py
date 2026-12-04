"""The shield engine: tracking loop, veils, curtain, text scanning, meetings and hotkeys."""
from __future__ import annotations

import ctypes
import logging
import queue
import sys
import threading
import time
from typing import Dict, List, Optional, Set

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import QWidget

from ..core.config import Settings
from ..core.detectors import DetectorOptions
from ..core.geometry import Rect
from ..core.hotkeys import parse_hotkey
from ..core.meetings import AutoArmPolicy, meeting_window_titles, running_meeting_apps
from ..core.ocr_map import find_sensitive_boxes
from ..core.planner import MaskSpec, Plan, PlanConfig, TextBoxes, WindowInfo, build_plan, notification_corner, ocr_candidates
from ..core.rules import RuleSet
from ..core.stats import Stats
from ..core.textnorm import has_arabic
from ..platform.base import Platform
from ..platform.ocr_engines import OcrEngineBase, default_engine
from .i18n import tr
from .overlays import CurtainWindow, OverlayController

log = logging.getLogger(__name__)

WM_HOTKEY = 0x0312
HK_SHIELD = 0xB001
HK_CURTAIN = 0xB002


class HotkeyHost(QWidget):
    """Hidden native window that receives WM_HOTKEY from RegisterHotKey."""

    pressed = Signal(int)

    def __init__(self) -> None:
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_DontShowOnScreen, True)
        self.setWindowTitle("VeilCast hotkeys")
        self.winId()  # create the native window without showing it

    def nativeEvent(self, event_type, message):  # noqa: N802 - Qt naming
        if sys.platform == "win32":
            try:
                from ctypes import wintypes

                msg = wintypes.MSG.from_address(int(message))
                if msg.message == WM_HOTKEY:
                    self.pressed.emit(int(msg.wParam))
                    return True, 0
            except Exception:
                log.debug("hotkey message parse failed", exc_info=True)
        return super().nativeEvent(event_type, message)


class _Bridge(QObject):
    done = Signal(object)


class ScanWorker(threading.Thread):
    """Runs text recognition off the UI thread. Screen pixels never leave memory."""

    def __init__(self, platform: Platform, engine_factory) -> None:
        super().__init__(name="VeilCastTextScan", daemon=True)
        self.platform = platform
        self.engine_factory = engine_factory
        self.engine: Optional[OcrEngineBase] = None
        self.jobs: "queue.Queue" = queue.Queue(maxsize=1)
        self.bridge = _Bridge()
        self.busy = False
        self.status = "starting"
        self.languages: List[str] = []
        self.installed: List[str] = []
        self._stop = threading.Event()

    def submit(self, windows: List[WindowInfo], opts: DetectorOptions) -> bool:
        if self.busy:
            return False
        try:
            self.jobs.put_nowait((windows, opts))
            self.busy = True
            return True
        except queue.Full:
            return False

    def stop(self) -> None:
        self._stop.set()
        try:
            self.jobs.put_nowait(None)
        except queue.Full:
            pass

    def run(self) -> None:
        if sys.platform == "win32":
            try:
                from winrt.runtime import MTA, init_apartment

                init_apartment(MTA)
            except Exception:
                pass
        try:
            self.engine = self.engine_factory()
            self.status = self.engine.status()
            self.languages = self.engine.languages()
            if hasattr(self.engine, "installed_languages"):
                self.installed = self.engine.installed_languages()
        except Exception as exc:
            self.status = f"error: {exc}"
            log.warning("text engine failed to start: %s", exc)
        self.bridge.done.emit({"type": "status"})
        while not self._stop.is_set():
            job = self.jobs.get()
            if job is None:
                break
            windows, opts = job
            results: Dict[int, TextBoxes] = {}
            scanned: List[int] = []
            t0 = time.perf_counter()
            try:
                if self.engine is not None and self.engine.available():
                    for w in windows:
                        img = self.platform.capture_window(w)
                        if img is None:
                            continue
                        lines = self.engine.recognize(img)
                        boxes = find_sensitive_boxes(lines, opts)
                        now = self.platform.window_bounds(w.hwnd) if hasattr(self.platform, "window_bounds") else None
                        ref = now or w.rect
                        rel = []
                        for b, cat in boxes:
                            ab = b.translated(img.origin_x, img.origin_y)
                            rel.append((ab.translated(-ref.left, -ref.top), cat))
                        scanned.append(w.hwnd)
                        if rel:
                            results[w.hwnd] = TextBoxes(w.hwnd, (ref.width, ref.height), rel)
            except Exception:
                log.warning("text scan failed", exc_info=True)
            self.busy = False
            self.bridge.done.emit({"type": "scan", "results": results, "scanned": scanned,
                                   "ms": int((time.perf_counter() - t0) * 1000)})


class ShieldController(QObject):
    state_changed = Signal()
    plan_changed = Signal()
    meeting_changed = Signal(list)
    notify = Signal(str, str)  # level, text (tray/toast)
    text_engine_changed = Signal()
    hotkeys_changed = Signal(dict)
    toggle_requested = Signal(str)  # "hud" | "preview" (from hotkeys etc.)

    TRACK_MS = 100

    def __init__(self, platform: Platform, settings: Settings, stats: Stats, engine_factory=None):
        super().__init__()
        self.platform = platform
        self.settings = settings
        self.stats = stats
        self.armed = False
        self.curtain = False
        self.plan = Plan()
        self.unveiled: Set[int] = set()
        self.forced: Set[int] = set()
        self.ocr_include: Set[int] = set()
        self.text_boxes: Dict[int, TextBoxes] = {}
        self.session_hwnds: Set[int] = set()
        self.session_text = 0
        self.meeting_apps: List[str] = []
        self.policy = AutoArmPolicy()
        self.overlays = OverlayController(platform)
        self.curtains: List[CurtainWindow] = []
        self.topmost_extra: List[QWidget] = []  # e.g. the presenter bar: kept above veils
        self.ui_above = lambda: []  # VeilCast windows currently in use (set by the app)
        self.own_pids = set()
        self._last_error_log = 0.0
        self._summary = None
        self._arm_time = 0.0
        self._rules = RuleSet([], [])
        self._last_windows: List[WindowInfo] = []
        self.hotkey_status: Dict[str, str] = {}
        self.engine_factory = engine_factory or (lambda: default_engine(self._want_arabic()))
        self.scanner: Optional[ScanWorker] = None
        self.last_scan_ms = 0

        self.track_timer = QTimer(self)
        self.track_timer.setInterval(self.TRACK_MS)
        self.track_timer.timeout.connect(self.tick)
        self.event_timer = QTimer(self)
        self.event_timer.setSingleShot(True)
        self.event_timer.setInterval(8)
        self.event_timer.timeout.connect(self.tick)
        self.meeting_timer = QTimer(self)
        self.meeting_timer.setInterval(3000)
        self.meeting_timer.timeout.connect(self.check_meetings)
        self.ocr_timer = QTimer(self)
        self.ocr_timer.timeout.connect(self.request_scan)
        self.raise_timer = QTimer(self)
        self.raise_timer.setInterval(1000)
        self.raise_timer.timeout.connect(self._keep_on_top)
        self.minute_timer = QTimer(self)
        self.minute_timer.setInterval(60_000)
        self.minute_timer.timeout.connect(self._minute)
        self.minute_timer.start()

        self.hotkey_host = HotkeyHost()
        self.hotkey_host.pressed.connect(self._on_hotkey)
        self.reload_settings()
        self.meeting_timer.start()
        QTimer.singleShot(1500, self.check_meetings)

    # ------------------------------------------------------------------ settings
    def _want_arabic(self) -> bool:
        s = self.settings
        from .i18n import language

        return language() == "ar" or any(has_arabic(w) for w in s.custom_words) or any(
            has_arabic(r["value"]) for r in s.title_rules
        )

    def reload_settings(self) -> None:
        s = self.settings
        self._rules = RuleSet(s.app_rule_items(), s.title_rule_items())
        self.ocr_timer.setInterval(int(s.scan_interval() * 1000))
        self._update_text_scanning()
        self.register_hotkeys()
        if self.curtain:
            for c in self.curtains:
                c.message = s.curtain_message or tr("curtain.default")
                c.show_clock = s.curtain_show_clock
                c.update()
        if self.armed:
            for w in self.overlays.active.values():
                w.update()
            self.schedule_tick()

    def detector_options(self) -> DetectorOptions:
        s = self.settings
        return DetectorOptions(s.detect_iban, s.detect_cards, s.detect_emails, s.detect_phones, s.detect_secrets,
                               tuple(s.custom_words), tuple(s.ignore_values))

    # ------------------------------------------------------------------ hotkeys
    def register_hotkeys(self) -> Dict[str, str]:
        hwnd = int(self.hotkey_host.winId())
        status = {}
        for hid, name, text in ((HK_SHIELD, "shield", self.settings.hotkey_shield),
                                (HK_CURTAIN, "curtain", self.settings.hotkey_curtain)):
            self.platform.unregister_hotkey(hwnd, hid)
            if not text:
                status[name] = "none"
                continue
            try:
                mods, vk = parse_hotkey(text)
            except ValueError:
                status[name] = "invalid"
                continue
            if sys.platform != "win32":
                status[name] = "unsupported"
                continue
            ok = self.platform.register_hotkey(hwnd, hid, mods | 0x4000, vk)
            status[name] = "ok" if ok else "taken"
            if not ok:
                log.warning("hotkey %s could not be registered", name)
        self.hotkey_status = status
        self.hotkeys_changed.emit(status)
        return status

    def test_hotkey(self, text: str, which: str) -> str:
        """Try registering ``text`` for ``which`` without saving; returns ok/taken/invalid."""
        try:
            mods, vk = parse_hotkey(text)
        except ValueError:
            return "invalid"
        if sys.platform != "win32":
            return "ok"
        hwnd = int(self.hotkey_host.winId())
        hid = HK_SHIELD if which == "shield" else HK_CURTAIN
        self.platform.unregister_hotkey(hwnd, hid)
        ok = self.platform.register_hotkey(hwnd, hid, mods | 0x4000, vk)
        if ok:
            self.platform.unregister_hotkey(hwnd, hid)
        self.register_hotkeys()
        return "ok" if ok else "taken"

    def _on_hotkey(self, hid: int) -> None:
        if hid == HK_SHIELD:
            if self.curtain:
                self.set_curtain(False)
            self.set_armed(not self.armed, user=True)
        elif hid == HK_CURTAIN:
            self.set_curtain(not self.curtain)

    # ------------------------------------------------------------------ shield
    def set_armed(self, on: bool, user: bool = False, reason: str = "") -> None:
        if on == self.armed:
            return
        self.armed = on
        if user:
            self.policy.note_user_toggle(on)
        if on:
            self.session_hwnds = set()
            self.session_text = 0
            self._arm_time = time.monotonic()
            self.stats.add("shield_sessions")
            ok = self.platform.install_event_hook(self._on_win_event)
            log.info("shield on (%s) event hook=%s", reason or ("user" if user else "auto"), ok)
            self.track_timer.start()
            self.raise_timer.start()
            self._update_text_scanning()
            self.tick()
        else:
            self._add_protected_time()
            self.track_timer.stop()
            self.raise_timer.stop()
            self.ocr_timer.stop()
            self.platform.remove_event_hook()
            self.overlays.hide_all()
            self.unveiled.clear()
            self.text_boxes.clear()
            self.plan = Plan()
            self._summary = None
            log.info("shield off (%s)", reason or ("user" if user else "auto"))
            self.plan_changed.emit()
        self.stats.save()
        self.state_changed.emit()

    def toggle(self) -> None:
        if self.curtain:
            self.set_curtain(False)
            return
        self.set_armed(not self.armed, user=True)

    def set_curtain(self, on: bool) -> None:
        if on == self.curtain:
            return
        self.curtain = on
        if on:
            self.stats.add("curtain_uses")
            msg = self.settings.curtain_message or tr("curtain.default")
            for i, m in enumerate(self.platform.monitors()):
                c = CurtainWindow(self.platform, m, msg, self.settings.curtain_show_clock, m.primary or i == 0)
                c.dismiss.connect(lambda: self.set_curtain(False))
                c.place()
                self.curtains.append(c)
            self._raise_extras()
            log.info("curtain up on %d screen(s)", len(self.curtains))
        else:
            for c in self.curtains:
                c.hide()
                c.deleteLater()
            self.curtains = []
            log.info("curtain down")
            if self.armed:
                self.tick()
        self.stats.save()
        self.state_changed.emit()

    def unveil(self, hwnd: int, show: bool) -> None:
        """Let the presenter deliberately show one veiled window for this session."""
        if show:
            self.unveiled.add(hwnd)
        else:
            self.unveiled.discard(hwnd)
        self.tick()

    def set_forced(self, hwnd: int, on: bool, scan: bool = True) -> None:
        if on:
            self.forced.add(hwnd)
        else:
            self.forced.discard(hwnd)
        if scan:
            self.ocr_include.add(hwnd)
        else:
            self.ocr_include.discard(hwnd)
        self.text_boxes.pop(hwnd, None)
        self.schedule_tick()
        if self.armed and self.settings.text_scan_enabled:
            QTimer.singleShot(150, self.request_scan)

    def forget_window(self, hwnd: int) -> None:
        self.forced.discard(hwnd)
        self.ocr_include.discard(hwnd)
        self.text_boxes.pop(hwnd, None)
        self.schedule_tick()

    # ------------------------------------------------------------------ tracking
    def _on_win_event(self, event: int, hwnd: int) -> None:
        if not self.armed:
            return
        self.schedule_tick()
        if event in (0x0003, 0x800C) and self.settings.text_scan_enabled:  # foreground / title change
            QTimer.singleShot(250, self.request_scan)

    def schedule_tick(self) -> None:
        if self.armed and not self.event_timer.isActive():
            self.event_timer.start()

    def _notification_mask(self) -> Optional[MaskSpec]:
        if not self.settings.block_notification_corner:
            return None
        mons = self.platform.monitors()
        prim = next((m for m in mons if m.primary), mons[0] if mons else None)
        if prim is None:
            return None
        r = notification_corner(prim.work, prim.scale, self.settings.notification_corner_size)
        return MaskSpec("notifications", "notifications", (r,), tr("label.default") if self.settings.veil_label_mode != "none" else "")

    def tick(self) -> None:
        if not self.armed or self.curtain:
            return
        try:
            wins = self.platform.enumerate_windows(self.own_pids)
            self._last_windows = wins
            s = self.settings
            label = s.veil_label_text or tr("label.default")
            cfg = PlanConfig(self._rules, s.smart_occlusion, frozenset(self.unveiled), frozenset(self.forced),
                             s.veil_label_mode, label)
            plan = build_plan(wins, cfg, self.text_boxes)
            for h in plan.stale_text:
                self.text_boxes.pop(h, None)
            masks = list(plan.masks)
            nm = self._notification_mask()
            if nm is not None:
                masks.append(nm)
            shown = self.overlays.apply(masks, s.veil_style)
            self.plan = plan
            new = {w.hwnd for w in plan.protected} - self.session_hwnds
            if new:
                self.session_hwnds |= new
                self.stats.add("windows_veiled", len(new))
            if shown:
                self._raise_extras()
            self._check_zorder(wins, plan)
            summary = (tuple(sorted((w.hwnd, w.process) for w in plan.protected)),
                       tuple(sorted(w.hwnd for w in plan.unveiled)), plan.text_count)
            if summary != self._summary:
                self._summary = summary
                self.plan_changed.emit()
        except Exception:
            now = time.monotonic()
            if now - self._last_error_log > 60:
                self._last_error_log = now
                log.exception("tracking tick failed (veils kept as they were)")

    def _check_zorder(self, wins: List[WindowInfo], plan: Plan) -> None:
        ours = set(self.overlays.hwnds())
        if not ours or not plan.protected:
            return
        prot = {w.hwnd for w in plan.protected}
        for w in wins:
            if w.hwnd in ours:
                return  # our veils come first: fine
            if w.hwnd in prot:
                self.overlays.raise_all()
                self._raise_extras()
                return

    def _keep_on_top(self) -> None:
        if self.armed and self.overlays.count() and not self.curtain:
            self.overlays.raise_all()
            self._raise_extras()

    def _raise_extras(self) -> None:
        widgets = [w for w in self.ui_above() if w.isVisible()] + [w for w in self.topmost_extra if w.isVisible()]
        hw = [int(w.winId()) for w in widgets]
        if self.curtain:
            hw = [int(c.winId()) for c in self.curtains] + hw
        if self.platform.native_placement:
            self.platform.raise_topmost(hw)
        else:
            for c in self.curtains:
                c.raise_()
            for w in widgets:
                w.raise_()

    # ------------------------------------------------------------------ text scanning
    def _update_text_scanning(self) -> None:
        on = self.settings.text_scan_enabled
        if on and self.scanner is None:
            self.scanner = ScanWorker(self.platform, self.engine_factory)
            self.scanner.bridge.done.connect(self._on_scan)
            self.scanner.start()
        if on and self.armed:
            self.ocr_timer.start()
            QTimer.singleShot(200, self.request_scan)
        else:
            self.ocr_timer.stop()
            if self.text_boxes:
                self.text_boxes.clear()
                self.schedule_tick()

    def text_engine_status(self) -> str:
        if self.scanner is None:
            return "off"
        return self.scanner.status

    def request_scan(self) -> None:
        if not (self.armed and self.settings.text_scan_enabled) or self.curtain or self.scanner is None:
            return
        opts = self.detector_options()
        if not opts.any_enabled():
            return
        cands = ocr_candidates(self._last_windows, self.plan, include=self.ocr_include)
        cands = [w for w in cands if not w.own or w.hwnd in self.ocr_include]
        if cands:
            self.scanner.submit(cands, opts)

    def _on_scan(self, res: dict) -> None:
        if res.get("type") == "status":
            self.text_engine_changed.emit()
            return
        if not self.armed:
            return
        self.last_scan_ms = res.get("ms", 0)
        before = sum(len(t.boxes) for t in self.text_boxes.values())
        for h in res.get("scanned", []):
            self.text_boxes.pop(h, None)
        self.text_boxes.update(res.get("results", {}))
        after = sum(len(t.boxes) for t in self.text_boxes.values())
        if after > before:
            self.stats.add("text_veiled", after - before)
        self.tick()

    # ------------------------------------------------------------------ meetings
    def check_meetings(self) -> None:
        try:
            procs = self.platform.running_processes()
            apps = running_meeting_apps(procs, self.settings.meeting_app_items())
            wins = self._last_windows if self.armed else self.platform.enumerate_windows(self.own_pids)
            titles = meeting_window_titles([w.title for w in wins if not w.own], self.settings.meeting_titles)
            found = apps + [t[:40] for t in titles[:1]]
        except Exception:
            log.debug("meeting check failed", exc_info=True)
            return
        if found != self.meeting_apps:
            self.meeting_apps = found
            self.meeting_changed.emit(found)
        action = self.policy.update(bool(found), self.armed, self.settings.auto_arm, self.settings.auto_disarm)
        if action == "arm" and not self.curtain:
            self.set_armed(True, reason="meeting")
            self.notify.emit("info", tr("tray.auto_on"))
        elif action == "disarm":
            self.set_armed(False, reason="meeting ended")
            self.notify.emit("info", tr("tray.auto_off"))

    # ------------------------------------------------------------------ stats & shutdown
    def _add_protected_time(self) -> None:
        if self._arm_time:
            secs = int(time.monotonic() - self._arm_time)
            if secs > 0:
                self.stats.add("protected_seconds", secs)
            self._arm_time = time.monotonic() if self.armed else 0.0

    def _minute(self) -> None:
        if self.armed:
            self._add_protected_time()
        self.stats.save()

    def shutdown(self) -> None:
        try:
            if self.curtain:
                self.set_curtain(False)
            if self.armed:
                self.set_armed(False, reason="quit")
            hwnd = int(self.hotkey_host.winId())
            self.platform.unregister_hotkey(hwnd, HK_SHIELD)
            self.platform.unregister_hotkey(hwnd, HK_CURTAIN)
            self.platform.remove_event_hook()
            self.overlays.destroy()
            if self.scanner is not None:
                self.scanner.stop()
            self.stats.save(force=True)
        except Exception:
            log.exception("shutdown problem")
