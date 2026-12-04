"""Application-level tests: real UI and controller, simulated desktop (no display needed)."""
from __future__ import annotations

import json
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from veilcast.core import paths  # noqa: E402
from veilcast.core.geometry import Rect  # noqa: E402
from veilcast.core.ocr_map import OcrLine, OcrWord  # noqa: E402
from veilcast.core.planner import WindowInfo  # noqa: E402
from veilcast.platform.base import CapturedImage, Monitor, SimulatedPlatform  # noqa: E402
from veilcast.platform.ocr_engines import OcrEngineBase  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def wait(ms: int) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


class FakeOcr(OcrEngineBase):
    name = "fake"

    def available(self):
        return True

    def languages(self):
        return ["en-US"]

    def status(self):
        return "ready"

    def _recognize_region(self, img, r):
        words = [OcrWord("IBAN", Rect.from_xywh(10, 20, 40, 14))] + [
            OcrWord(t, Rect.from_xywh(60 + i * 48, 20, 44, 14)) for i, t in enumerate("GB82 WEST 1234 5698 7654 32".split())]
        return [OcrLine(words), OcrLine([OcrWord("hello", Rect.from_xywh(10, 60, 40, 14))])]


def make_app(tmp_path, windows=None, processes=None, monitors=None, settings=None):
    from veilcast.app import VeilCastApp

    paths.set_data_dir_override(tmp_path)
    plat = SimulatedPlatform(windows or [], processes or [], monitors)
    app = VeilCastApp(QApplication.instance(), platform=plat, interactive=False, engine_factory=lambda: FakeOcr())
    app.settings.onboarding_done = True
    for k, v in (settings or {}).items():
        setattr(app.settings, k, v)
    app.save_settings()
    app.start(minimized=True)
    return app, plat


def close(app):
    app.shutdown()
    app.window.hide()
    app.hud.hide()
    app.window.deleteLater()


WINS = [
    WindowInfo(1, "Notes", "editor.exe", 11, Rect(200, 200, 600, 500)),
    WindowInfo(2, "Chat", "teamchat.exe", 12, Rect(0, 0, 900, 700)),
    WindowInfo(3, "Inbox (4) - Mail", "browser.exe", 13, Rect(1000, 100, 1800, 900)),
]
RULES = {"app_rules": [{"value": "teamchat.exe", "enabled": True}], "title_rules": [{"value": "Inbox", "enabled": True}]}


def test_pages_languages_and_themes(qapp, tmp_path):
    app, _ = make_app(tmp_path)
    for i in range(6):
        app.window.go(i)
    for lang, theme in (("ar", "light"), ("en", "dark"), ("auto", "system")):
        app.set_language(lang)
        app.set_theme(theme)
        assert len(app.window.pages) == 6
    saved = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    assert saved["language"] == "auto" and saved["theme"] == "system"
    close(app)


def test_import_save_denied_keeps_active_profile(qapp, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    from veilcast.core.config import Settings, SettingsStore

    app, _ = make_app(tmp_path)
    old = app.settings
    file = tmp_path / "إعدادات جديدة.json"
    SettingsStore.export_to(Settings(custom_words=["Example account"]), file)
    notices = []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(file), ""))
    monkeypatch.setattr(app.store, "save", lambda settings: False)
    monkeypatch.setattr(app, "toast", lambda text, level="ok": notices.append(level))
    try:
        app.import_settings()
        assert app.settings is old
        assert app.controller.settings is old
        assert notices == ["error"]
    finally:
        close(app)


def test_shield_veils_unveil_and_curtain(qapp, tmp_path):
    mons = [Monitor(Rect(0, 0, 1920, 1080), Rect(0, 0, 1920, 1040), 1.0, True),
            Monitor(Rect(1920, 0, 4480, 1440), Rect(1920, 0, 4480, 1400), 1.5, False)]
    app, plat = make_app(tmp_path, WINS, monitors=mons, settings=RULES)
    c = app.controller
    c.set_armed(True, user=True)
    assert {w.hwnd for w in c.plan.protected} == {2, 3}
    keys = set(c.overlays.active)
    assert any(k.startswith("win:2#") for k in keys) and any(k.startswith("win:3#") for k in keys)
    assert "notifications#0" in keys
    # chat (hwnd 2) is behind the editor: its veil must not cover the editor
    for k, v in c.overlays.active.items():
        if k.startswith("win:2#"):
            assert v.rect_phys.intersect(WINS[0].rect) is None
    c.unveil(3, True)
    assert 3 not in {w.hwnd for w in c.plan.protected} and 3 in {w.hwnd for w in c.plan.unveiled}
    c.set_curtain(True)
    assert len(c.curtains) == 2
    c.set_curtain(False)
    assert c.curtains == []
    c.set_armed(False, user=True)
    assert c.overlays.count() == 0 and c.unveiled == set()
    assert app.stats.today["windows_veiled"] >= 2 and app.stats.today["curtain_uses"] == 1
    close(app)


def test_window_moves_are_followed(qapp, tmp_path):
    app, plat = make_app(tmp_path, list(WINS), settings=RULES)
    c = app.controller
    c.set_armed(True, user=True)
    plat.windows = [WINS[0], WindowInfo(2, "Chat", "teamchat.exe", 12, Rect(1000, 600, 1600, 1000)), WINS[2]]
    c.tick()
    chat = [v.rect_phys for k, v in c.overlays.active.items() if k.startswith("win:2#")]
    assert Rect(1000, 600, 1600, 1000) in chat or all(Rect(1000, 600, 1600, 1000).contains(r) for r in chat)
    close(app)


def test_tick_errors_keep_existing_veils(qapp, tmp_path):
    app, plat = make_app(tmp_path, WINS, settings=RULES)
    c = app.controller
    c.set_armed(True, user=True)
    before = set(c.overlays.active)

    def boom(*_a, **_k):
        raise RuntimeError("simulated failure")

    plat.enumerate_windows = boom
    c.tick()
    assert set(c.overlays.active) == before
    close(app)


def test_auto_arm_with_meeting_app_and_user_override(qapp, tmp_path):
    app, plat = make_app(tmp_path, WINS, ["zoom.exe"], settings=RULES)
    c = app.controller
    c.check_meetings()
    assert c.armed and c.meeting_apps == ["zoom.exe"]
    c.toggle()  # user turns it off during the meeting
    c.check_meetings()
    assert not c.armed
    plat.processes = []
    c.check_meetings()
    plat.processes = ["zoom.exe"]
    c.check_meetings()
    assert c.armed  # a new meeting arms again
    plat.processes = []
    c.check_meetings()
    assert not c.armed  # and the end of it disarms
    close(app)


def test_list_editor_validation_and_persistence(qapp, tmp_path):
    from veilcast.ui.pages import ProtectionPage

    app, _ = make_app(tmp_path)
    page = app.window.page(ProtectionPage)
    ed = page.apps
    n = len(ed.values())
    assert ed.add_value("Quillchat") is True
    assert ed.add_value("quillchat.exe") is False  # duplicate
    assert ed.add_value("x") is False  # too short
    assert "quillchat.exe" in [v["value"] for v in ed.values()] and len(ed.values()) == n + 1
    saved = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    assert {"value": "quillchat.exe", "enabled": True} in saved["app_rules"]
    ed.list.setCurrentRow(ed.list.count() - 1)
    ed._remove()
    assert "quillchat.exe" not in [v["value"] for v in app.settings.app_rules]
    close(app)


def test_presets_add_without_duplicates(qapp, tmp_path):
    from veilcast.ui.pages import ProtectionPage

    app, _ = make_app(tmp_path, settings={"app_rules": [], "title_rules": []})
    page = app.window.page(ProtectionPage)
    page._preset("mail")
    first = (len(app.settings.app_rules), len(app.settings.title_rules))
    page._preset("mail")
    assert (len(app.settings.app_rules), len(app.settings.title_rules)) == first and first[0] > 0
    close(app)


def test_hotkey_conflict_detection(qapp, tmp_path):
    app, plat = make_app(tmp_path)
    plat.hotkeys[999] = (0x0002 | 0x0001 | 0x4000, ord("K"))  # another app owns Ctrl+Alt+K
    # on Linux the controller reports "ok" without registering; check the platform rule directly
    assert plat.register_hotkey(0, 1, 0x0002 | 0x0001 | 0x4000, ord("K")) is False
    assert app.controller.test_hotkey("Ctrl+Nope", "shield") == "invalid"
    close(app)


def test_text_scan_pipeline_with_fake_engine(qapp, tmp_path):
    doc = WindowInfo(7, "Statement", "editor.exe", 17, Rect(100, 100, 700, 500))
    app, plat = make_app(tmp_path, [doc], settings={"app_rules": [], "title_rules": [], "text_scan_enabled": True,
                                                     "block_notification_corner": False})
    plat.captures[7] = CapturedImage(b"\x00\x01\x02\x03" * (600 * 400), 600, 400, 100, 100)
    c = app.controller
    c.set_armed(True, user=True)
    t0 = time.time()
    while time.time() - t0 < 5 and not c.text_boxes:
        c.request_scan()
        wait(100)
    assert 7 in c.text_boxes
    text = [m for m in c.plan.masks if m.kind == "text"]
    assert len(text) == 1 and text[0].category == "IBAN"
    b = text[0].bounds
    assert doc.rect.contains(b) and b.left >= 100 + 60 - 4 and b.right <= 100 + 60 + 6 * 48 + 4
    c.set_armed(False, user=True)
    assert c.text_boxes == {}
    close(app)


def test_test_window_is_veiled_when_forced(qapp, tmp_path):
    app, plat = make_app(tmp_path, [], settings={"block_notification_corner": False})
    app.open_test_window()
    h = int(app.test_window.winId())
    plat.windows = [WindowInfo(h, "VeilCast test", "", os.getpid(), Rect(10, 10, 500, 400), own=True)]
    c = app.controller
    c.set_armed(True, user=True)
    assert [m.hwnd for m in c.plan.masks] == [h]
    app.test_window.whole.setChecked(False)
    c.tick()
    assert [m for m in c.plan.masks if m.kind == "window"] == []
    app.test_window.close()
    close(app)


def test_corrupt_settings_recovered_on_start(qapp, tmp_path):
    (tmp_path / "settings.json").write_text("{broken", encoding="utf-8")
    app, _ = make_app(tmp_path)
    assert app.load_status in ("reset", "recovered")
    assert list(tmp_path.glob("settings.corrupt-*.json"))
    close(app)


def test_diagnostics_contain_no_window_titles(qapp, tmp_path):
    app, _ = make_app(tmp_path, WINS, settings=RULES)
    app.controller.set_armed(True, user=True)
    d = app.diagnostics()
    assert "Inbox (4)" not in d and "Chat" not in d and "VeilCast" in d
    close(app)


def test_quit_really_ends_the_event_loop_when_closing_to_tray(qapp, tmp_path):
    """Regression: Qt closes all windows on quit; close-to-tray used to cancel the quit."""
    from PySide6.QtWidgets import QSystemTrayIcon

    app, _ = make_app(tmp_path, settings={"close_to_tray": True})
    app.tray = QSystemTrayIcon()  # behave as if a notification area exists
    app.window.show()
    assert app.handle_main_close() is True  # closing the window alone keeps running
    app.window.show()
    result = {}
    QTimer.singleShot(50, app.quit)
    QTimer.singleShot(4000, lambda: (result.setdefault("timeout", True), qapp.exit(99)))
    code = qapp.exec()
    assert "timeout" not in result and code == 0
    app.tray.hide()
    close(app)
