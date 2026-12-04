"""Operating-system abstraction used by the shield controller."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional, Sequence, Tuple

from ..core.geometry import Rect
from ..core.planner import WindowInfo


@dataclass(frozen=True)
class Monitor:
    rect: Rect  # physical pixels
    work: Rect  # physical pixels, excludes the taskbar
    scale: float
    primary: bool
    name: str = ""


@dataclass
class CapturedImage:
    """BGRA8 pixels of one window plus the screen position of its top-left pixel."""

    data: bytes
    width: int
    height: int
    origin_x: int
    origin_y: int


class Platform:
    """Default implementation: no native window access (used in tests)."""

    name = "generic"
    native_placement = False  # True: overlays are positioned in physical pixels by the platform
    supports_capture_exclusion = False

    # -- windows -------------------------------------------------------------
    def enumerate_windows(self, own_pids: Iterable[int] = ()) -> List[WindowInfo]:
        return []

    def monitors(self) -> List[Monitor]:
        return [Monitor(Rect(0, 0, 1920, 1080), Rect(0, 0, 1920, 1040), 1.0, True, "Display 1")]

    def running_processes(self) -> List[str]:
        return []

    # -- our own windows -----------------------------------------------------
    def set_exclude_from_capture(self, hwnd: int, on: bool) -> str:
        """Hide one of our windows from screen capture.

        Returns "excluded" (invisible in captures), "black" (shown as a black
        box - older Windows) or "unsupported".
        """
        return "unsupported"

    def place_window(self, hwnd: int, rect: Rect, topmost: bool = True) -> bool:
        return False

    def raise_topmost(self, hwnds: Sequence[int]) -> None:
        pass

    def set_topmost(self, hwnd: int, on: bool) -> None:
        """Keep one of our own windows above the veils (or release it)."""
        pass

    def make_click_through(self, hwnd: int) -> None:
        pass

    # -- capture for text scanning (called from a worker thread) -------------
    def window_bounds(self, hwnd: int) -> Optional[Rect]:
        return None

    def capture_window(self, w: WindowInfo) -> Optional[CapturedImage]:
        return None

    # -- hotkeys & events ----------------------------------------------------
    def register_hotkey(self, hwnd: int, hotkey_id: int, mods: int, vk: int) -> bool:
        return False

    def unregister_hotkey(self, hwnd: int, hotkey_id: int) -> None:
        pass

    def install_event_hook(self, callback: Callable[[int, int], None]) -> bool:
        return False

    def remove_event_hook(self) -> None:
        pass

    # -- info ------------------------------------------------------------------
    def os_description(self) -> str:
        import platform as _p

        return f"{_p.system()} {_p.release()}"

    def os_build(self) -> int:
        return 0

    def is_packaged(self) -> bool:
        return False

    def foreground_window(self) -> int:
        return 0


class SimulatedPlatform(Platform):
    """Scriptable platform for tests and demos: windows are set by the caller."""

    name = "simulated"

    def __init__(self, windows: Optional[List[WindowInfo]] = None, processes: Optional[List[str]] = None,
                 monitors: Optional[List[Monitor]] = None):
        self.windows: List[WindowInfo] = list(windows or [])
        self.processes: List[str] = list(processes or [])
        self._monitors = monitors
        self.excluded: dict = {}
        self.hotkeys: dict = {}
        self.captures: dict = {}

    def enumerate_windows(self, own_pids: Iterable[int] = ()) -> List[WindowInfo]:
        return list(self.windows)

    def monitors(self) -> List[Monitor]:
        return self._monitors or super().monitors()

    def running_processes(self) -> List[str]:
        return list(self.processes)

    def set_exclude_from_capture(self, hwnd: int, on: bool) -> str:
        self.excluded[hwnd] = on
        return "excluded"

    def register_hotkey(self, hwnd: int, hotkey_id: int, mods: int, vk: int) -> bool:
        if any(v == (mods, vk) for k, v in self.hotkeys.items() if k != hotkey_id):
            return False
        self.hotkeys[hotkey_id] = (mods, vk)
        return True

    def unregister_hotkey(self, hwnd: int, hotkey_id: int) -> None:
        self.hotkeys.pop(hotkey_id, None)

    def capture_window(self, w: WindowInfo) -> Optional[CapturedImage]:
        return self.captures.get(w.hwnd)


def get_platform() -> Platform:
    import os
    import sys

    if sys.platform == "win32":
        from .win32 import WindowsPlatform

        return WindowsPlatform()
    if os.environ.get("VEILCAST_PLATFORM") == "x11" or (sys.platform.startswith("linux") and os.environ.get("DISPLAY")):
        try:
            from .x11 import X11Platform

            return X11Platform()
        except Exception:  # python-xlib missing or no X server
            pass
    return Platform()
