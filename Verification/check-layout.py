"""Run with the source folder on PYTHONPATH and QT_SCALE_FACTOR set before launch."""
import json
import tempfile

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from veilcast.app import VeilCastApp
from veilcast.core import paths
from veilcast.core.config import Settings, SettingsStore


def main():
    qapp = QApplication([])
    errors = []
    with tempfile.TemporaryDirectory() as profile:
        paths.set_data_dir_override(profile)
        SettingsStore().save(Settings(onboarding_done=True, auto_arm=False))
        app = VeilCastApp(qapp, interactive=False)
        app.start()
        app.window.resize(app.window.minimumSize())
        for lang, mode in (("ar", "dark"), ("en", "light")):
            app.set_language(lang)
            app.set_theme(mode)
            app.window.raise_()
            app.window.stack.setFocus()
            QTest.qWait(150)
            app.window.activateWindow()
            if not QTest.qWaitForWindowActive(app.window, 3000):
                raise RuntimeError("Windows did not activate the test window")
            for index in range(6):
                key = getattr(Qt.Key, f"Key_{index + 1}")
                QTest.keyClick(qapp.focusWidget() or app.window, key, Qt.ControlModifier)
                qapp.processEvents()
                if index != app.window.current or not app.window.nav_buttons[index].accessibleName():
                    errors.append((lang, index))
        print(json.dumps(dict(scale=app.window.devicePixelRatioF(), width=app.window.width(),
                              height=app.window.height(), errors=errors)))
        app.shutdown()
        app.window.hide()
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
