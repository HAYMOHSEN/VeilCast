"""Where VeilCast keeps its files.

Settings and logs live in %LOCALAPPDATA%\\VeilCast. When the app runs from its
MSIX package, Windows redirects that folder into the package's private
LocalCache automatically, and removes it when the app is uninstalled.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_override: Path | None = None


def set_data_dir_override(path: os.PathLike | str | None) -> None:
    """Used by tests and the screenshot tools to run against a throwaway folder."""
    global _override
    _override = Path(path) if path else None


def data_dir() -> Path:
    if _override is not None:
        d = _override
    elif os.environ.get("VEILCAST_DATA_DIR"):
        d = Path(os.environ["VEILCAST_DATA_DIR"])
    elif sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        d = Path(base) / "VeilCast"
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
        d = Path(base) / "veilcast"
    d.mkdir(parents=True, exist_ok=True)
    return d


def logs_dir() -> Path:
    d = data_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def resource_dir() -> Path:
    """Folder that holds bundled assets (fonts, icons) in source and frozen builds."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "veilcast" / "assets"
    return Path(__file__).resolve().parent.parent / "assets"
