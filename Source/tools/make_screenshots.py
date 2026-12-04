"""Capture the Store screenshots from the real, running app (Linux/X11 development backend).

Run inside an X server at 3840x2160 with a window manager and a compositing
manager (see tools/screenshot_session.sh). Uses QT_SCALE_FACTOR=2 so the UI is
captured at 200% scaling. The fictional desktop apps come from demo_desktop.py;
the veils, presenter bar, curtain, text detection and pages are VeilCast's own
output. Text recognition runs through Tesseract here (Windows uses its
built-in OCR engine through the same pipeline).

usage: python make_screenshots.py <lang en|ar> <out_dir>
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_SCALE_FACTOR", "2")
LANG = sys.argv[1]
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DATA = Path(tempfile.mkdtemp(prefix=f"veilcast-shots-{LANG}-"))
os.environ["VEILCAST_DATA_DIR"] = str(DATA)

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer  # noqa: E402
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QRadialGradient  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from veilcast.app import VeilCastApp, setup_logging  # noqa: E402
from veilcast.core.config import Settings, SettingsStore  # noqa: E402
from veilcast.platform.ocr_engines import TesseractEngine  # noqa: E402
from veilcast.platform.x11 import X11Platform  # noqa: E402

AR = LANG == "ar"


def write_profile() -> None:
    s = Settings(
        language=LANG, theme="dark", onboarding_done=True, tray_hint_shown=True,
        app_rules=[{"value": v, "enabled": True} for v in ("teamchat.exe", "mailapp.exe", "vault.exe", "messenger.exe")]
        + [{"value": "notes-archive.exe", "enabled": False}],
        title_rules=[{"value": v, "enabled": True} for v in ("Online Banking", "Inbox", "Payroll", "بنك", "رواتب", "البريد الوارد")],
        meeting_apps=[{"value": v, "enabled": True} for v in ("meetingapp.exe", "webinar.exe", "recorder.exe")],
        meeting_titles=["Meeting –", "اجتماع –"],
        custom_words=["Project Falcon", "Horizon Trading", "سري للغاية"],
        ignore_values=["hello@example.com"],
        text_scan_enabled=False, block_notification_corner=True, show_hud_on_arm=True, veil_style="brand",
    )
    SettingsStore(DATA).save(s)
    (DATA / "stats.json").write_text(json.dumps({
        "day": time.strftime("%Y-%m-%d"),
        "today": {"windows_veiled": 12, "text_veiled": 7, "curtain_uses": 2, "shield_sessions": 3, "protected_seconds": 2820},
        "total": {"windows_veiled": 164, "text_veiled": 58, "curtain_uses": 19, "shield_sessions": 41, "protected_seconds": 86400},
    }), encoding="utf-8")


def wallpaper(path: Path) -> None:
    img = QImage(3840, 2160, QImage.Format_RGB32)
    p = QPainter(img)
    g = QLinearGradient(0, 0, 3840, 2160)
    g.setColorAt(0, QColor("#203A6B"))
    g.setColorAt(0.5, QColor("#3B3A8F"))
    g.setColorAt(1, QColor("#1C2547"))
    p.fillRect(img.rect(), g)
    for cx, cy, r, c in ((2900, 500, 1600, QColor(140, 120, 255, 90)), (700, 1900, 1500, QColor(60, 200, 190, 70)),
                         (2000, 1300, 1200, QColor(255, 255, 255, 25))):
        rg = QRadialGradient(QPointF(cx, cy), r)
        rg.setColorAt(0, c)
        rg.setColorAt(1, QColor(c.red(), c.green(), c.blue(), 0))
        p.fillRect(img.rect(), rg)
    p.end()
    img.save(str(path))


DEMO = None


def demo(scene: str) -> None:
    global DEMO
    if DEMO is not None:
        DEMO.terminate()
        DEMO.wait(5)
    DEMO = subprocess.Popen([sys.executable, str(ROOT / "tools" / "demo_desktop.py"), LANG, scene, "300"],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=os.environ.copy())
    t0 = time.time()
    while time.time() - t0 < 20:
        if "tagged" in (DEMO.stdout.readline() or ""):
            break
    time.sleep(0.8)


def shot(name: str) -> None:
    subprocess.run(["import", "-window", "root", str(OUT / f"{name}.png")], check=True)
    print("shot", name, flush=True)


def main() -> None:
    setup_logging()
    write_profile()
    wp = DATA / "wallpaper.png"
    wallpaper(wp)
    subprocess.run(["feh", "--no-fehbg", "--bg-fill", str(wp)], check=False)
    q = QApplication(sys.argv[:1])
    plat = X11Platform()
    # Windows 10 2004+ hides VeilCast's own windows from capture (SetWindowDisplayAffinity) and
    # then shows no warning. X11 has no equivalent, so mirror the Windows result here; otherwise the
    # Home page would show a notice Windows users never see.
    plat.set_exclude_from_capture = lambda hwnd, on: "excluded" if on else "unsupported"
    app = VeilCastApp(q, platform=plat, interactive=False, engine_factory=lambda: TesseractEngine("eng+ara"))
    app.start(minimized=True)
    c = app.controller
    w = app.window
    steps = []

    def at(delay, fn):
        steps.append((delay, fn))

    def place_main(page: int):
        w.resize(1560, 980)
        w.move(140, 70)
        w.go(page)
        w.showNormal()
        w.raise_()
        w.activateWindow()

    def hide_main():
        w.hide()

    # 01 hero: presenter view with veils over chat, mail, banking and the notification corner
    at(300, lambda: demo("all"))
    at(400, lambda: c.set_armed(True, user=True))
    at(600, lambda: (app.hud.place([700, 14]), app.hud.show(), c._raise_extras()))
    at(1500, lambda: shot("01_presenter_view"))
    # 02 home page over the veiled desktop
    at(200, lambda: place_main(0))
    at(1500, lambda: shot("02_home_shield_on"))
    # 03 sensitive text on a notes window
    at(200, lambda: (hide_main(), c.set_armed(False, user=True)))
    at(200, lambda: demo("notes"))
    at(300, lambda: setattr(app.settings, "text_scan_enabled", True) or setattr(app.settings, "text_scan_speed", "fast") or app.save_settings() or app.rebuild_ui())
    at(300, lambda: c.set_armed(True, user=True))
    at(300, lambda: (app.hud.place([700, 14]), app.hud.show(), c._raise_extras()))
    at(9000, lambda: shot("03_sensitive_text_veiled"))
    # 04 privacy curtain
    at(200, lambda: c.set_curtain(True))
    at(1200, lambda: shot("04_privacy_curtain"))
    at(200, lambda: c.set_curtain(False))
    at(200, lambda: (c.set_armed(False, user=True), app.hud.hide(), setattr(app.settings, "text_scan_speed", "balanced"),
                     app.save_settings(), app.rebuild_ui()))
    at(200, lambda: demo("none"))
    # 05-08 pages
    for i, (page, name) in enumerate(((1, "05_apps_and_windows"), (2, "06_sensitive_text_settings"),
                                      (3, "07_automation_and_shortcuts"), (4, "08_appearance"))):
        at(400, lambda p=page: place_main(p))
        at(1400, lambda n=name: shot(n))
    # 09 welcome tour
    def onboarding():
        from veilcast.ui.onboarding import Onboarding

        hide_main()
        dlg = Onboarding(app)
        dlg.adjustSize()
        dlg.move(int((1920 - dlg.width()) / 2), int((1080 - dlg.height()) / 2))
        dlg.setModal(False)
        dlg._go(0)
        dlg.show()
        app._ob = dlg

    at(400, onboarding)
    at(1400, lambda: shot("09_welcome_tour"))

    def finish():
        if DEMO is not None:
            DEMO.terminate()
        app.shutdown()
        q.quit()

    at(300, finish)

    def run(i=0):
        if i >= len(steps):
            return
        d, fn = steps[i]

        def go():
            try:
                fn()
            except Exception as exc:  # pragma: no cover
                print("step failed", i, exc, flush=True)
            run(i + 1)

        QTimer.singleShot(d, go)

    run()
    q.exec()


if __name__ == "__main__":
    main()
