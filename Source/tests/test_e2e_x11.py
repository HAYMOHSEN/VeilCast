"""End-to-end tests against real windows (Linux/X11 development backend).

They start the fictional demo apps, run the real VeilCast app (planner,
veil windows, text scanning with Tesseract standing in for Windows OCR) and
check the veils that actually appear on the X server.

Skipped automatically when no X display, python-xlib or tesseract is present.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY") or sys.platform == "win32", reason="needs an X display"
)


def _xlib_ok():
    try:
        import Xlib  # noqa: F401

        return True
    except ImportError:
        return False


def isolated(fn):
    """Run the decorated test in a fresh interpreter: one QApplication per test."""
    import functools

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if os.environ.get("VEILCAST_E2E_CHILD") == "1":
            return fn(*args, **kwargs)
        node = os.environ.get("PYTEST_CURRENT_TEST", "").split(" ")[0]
        env = {k: v for k, v in os.environ.items() if k != "QT_QPA_PLATFORM"}  # other tests set offscreen
        env["VEILCAST_E2E_CHILD"] = "1"
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", node],
                           cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=240)
        assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-2000:]

    return wrapper


@pytest.fixture()
def demo(request):
    if os.environ.get("VEILCAST_E2E_CHILD") != "1":
        yield request.param
        return
    scene = request.param
    env = {k: v for k, v in os.environ.items() if k != "QT_QPA_PLATFORM"}
    proc = subprocess.Popen([sys.executable, str(ROOT / "tools" / "demo_desktop.py"), "en", scene, "60"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    t0 = time.time()
    while time.time() - t0 < 15:
        line = proc.stdout.readline()
        if "tagged" in line:
            break
    time.sleep(0.5)
    yield scene
    proc.terminate()
    proc.wait(5)


def _run_app(tmp_path, configure, steps, engine_factory=None):
    """Runs inside a fresh interpreter (see _isolated) so every test gets its own QApplication."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from veilcast.app import VeilCastApp
    from veilcast.core import paths
    from veilcast.platform.x11 import X11Platform

    paths.set_data_dir_override(tmp_path)
    q = QApplication.instance() or QApplication([])
    plat = X11Platform()
    app = VeilCastApp(q, platform=plat, interactive=False, engine_factory=engine_factory)
    app.settings.onboarding_done = True
    configure(app.settings)
    app.save_settings()
    app.start(minimized=True)
    result = {}
    queue = list(steps)

    def run_next():
        if not queue:
            q.quit()
            return
        delay, fn = queue.pop(0)
        QTimer.singleShot(delay, lambda: (fn(app, plat, result), run_next()))

    QTimer.singleShot(0, run_next)
    QTimer.singleShot(60_000, q.quit)
    q.exec()
    app.shutdown()
    app.window.close()
    app.hud.close()
    return result


@pytest.mark.skipif(not _xlib_ok(), reason="python-xlib missing")
@pytest.mark.parametrize("demo", ["all"], indirect=True)
@isolated
def test_veils_cover_protected_windows_only(demo, tmp_path):
    from veilcast.core.geometry import Rect

    def configure(s):
        s.app_rules = [{"value": "teamchat.exe", "enabled": True}, {"value": "mailapp.exe", "enabled": True}]
        s.title_rules = [{"value": "Online Banking", "enabled": True}]
        s.block_notification_corner = False
        s.show_hud_on_arm = False

    def arm(app, plat, res):
        app.controller.set_armed(True, user=True)

    def snapshot(app, plat, res, key):
        from veilcast.core.planner import compute_visibility

        c = app.controller
        wins = [w for w in plat.enumerate_windows(c.own_pids) if not w.own]
        vis = compute_visibility(wins)
        prot = {"teamchat.exe", "mailapp.exe", "browser.exe"}
        res[key] = {
            "protected": sorted(w.process for w in c.plan.protected),
            "expected": sorted(p.as_tuple() for w in wins if w.process in prot for p in vis[w.hwnd]),
            "open_parts": [p for w in wins if w.process not in prot for p in vis[w.hwnd]],
            "veils": sorted(v.rect_phys.as_tuple() for v in c.overlays.active.values()),
            "mapped": sorted((v.x(), v.y(), v.width(), v.height()) for v in c.overlays.active.values() if v.isVisible()),
        }

    def arm(app, plat, res):
        app.controller.set_armed(True, user=True)

    def move(app, plat, res):
        subprocess.run(["xdotool", "search", "--name", "Cedar Bank", "windowmove", "700", "120"], check=False)

    def disarm(app, plat, res):
        app.controller.set_armed(False, user=True)
        res["veils_off"] = app.controller.overlays.count()

    res = _run_app(tmp_path, configure, [
        (1200, arm), (900, lambda a, p, r: snapshot(a, p, r, "before")), (100, move),
        (900, lambda a, p, r: snapshot(a, p, r, "after")), (100, disarm)])
    for key in ("before", "after"):
        snap = res[key]
        assert snap["protected"] == ["browser.exe", "mailapp.exe", "teamchat.exe"], key
        # veils are exactly the visible parts of the protected windows...
        assert snap["veils"] == snap["expected"], key
        # ...they really are on screen where planned...
        assert snap["mapped"] == snap["veils"], key
        # ...and never cover the visible parts of windows that are not protected
        for v in snap["veils"]:
            vr = Rect.from_xywh(*v)
            assert all(vr.intersect(o) is None for o in snap["open_parts"]), key
    assert res["before"]["veils"] != res["after"]["veils"]  # the veil followed the moved window
    assert res["veils_off"] == 0


@pytest.mark.skipif(not _xlib_ok() or not shutil.which("tesseract"), reason="needs tesseract")
@pytest.mark.parametrize("demo", ["notes"], indirect=True)
@isolated
def test_text_scan_veils_sensitive_items(demo, tmp_path):
    from veilcast.platform.ocr_engines import TesseractEngine

    def configure(s):
        s.app_rules = []
        s.title_rules = []
        s.block_notification_corner = False
        s.text_scan_enabled = True
        s.text_scan_speed = "fast"
        s.show_hud_on_arm = False
        s.custom_words = ["Project Falcon"]

    def arm(app, plat, res):
        app.controller.set_armed(True, user=True)

    def check(app, plat, res):
        c = app.controller
        res["cats"] = sorted({cat for tb in c.text_boxes.values() for _b, cat in tb.boxes})
        res["text_count"] = c.plan.text_count
        notes = [w for w in plat.enumerate_windows(c.own_pids) if w.process == "notes.exe"][0]
        res["notes"] = notes.rect
        res["boxes"] = [m.bounds for m in c.plan.masks if m.kind == "text"]

    res = _run_app(tmp_path, configure, [(1200, arm), (6000, check)],
                   engine_factory=lambda: TesseractEngine("eng"))
    assert {"IBAN", "EMAIL", "PHONE", "CARD", "SECRET", "KEYWORD"} <= set(res["cats"]), res["cats"]
    assert res["text_count"] >= 6
    assert all(res["notes"].contains(b) for b in res["boxes"])
