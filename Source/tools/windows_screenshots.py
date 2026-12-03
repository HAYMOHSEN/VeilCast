"""Capture only VeilCast's own main window, using a temporary profile on Windows."""
import sys
import tempfile
from pathlib import Path

from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veilcast.app import VeilCastApp
from veilcast.core import paths
from veilcast.core.config import Settings, SettingsStore


def main():
    out = Path(sys.argv[1])
    qapp = QApplication([])
    with tempfile.TemporaryDirectory() as profile:
        paths.set_data_dir_override(profile)
        SettingsStore().save(Settings(onboarding_done=True, language="en", theme="light", auto_arm=False))
        app = VeilCastApp(qapp, interactive=False)
        app.window.resize(1400, 790)
        app.start()
        for language in ("en", "ar"):
            app.set_language(language)
            if language == "ar":
                app.set_theme("dark")
            folder = out / language
            folder.mkdir(parents=True, exist_ok=True)
            for index, key in enumerate(("home", "protection", "text", "automation", "appearance", "settings")):
                app.window.go(index)
                qapp.processEvents()
                capture = app.window.grab()
                if not capture.save(str(folder / f"{index + 1}-{key}.png")):
                    raise OSError("Could not save screenshot")
        app.shutdown()
        app.window.hide()


if __name__ == "__main__":
    main()
