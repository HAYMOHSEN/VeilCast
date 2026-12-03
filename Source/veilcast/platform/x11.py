"""Linux/X11 development backend (not shipped in the Windows build).

It lets the real planner, overlay and text-scan code run against real windows
under Xvfb, which is how the end-to-end tests and the Store screenshots are
produced. Demo windows may set the X property ``_VEILCAST_DEMO_EXE`` to pose as
a Windows program file (e.g. "teamchat.exe").
"""
from __future__ import annotations

import os
import threading
from typing import Iterable, List, Optional

from Xlib import X, display

from ..core.geometry import Rect
from ..core.planner import WindowInfo
from .base import CapturedImage, Monitor, Platform


class X11Platform(Platform):
    name = "x11"
    native_placement = False

    def __init__(self) -> None:
        self.d = display.Display()
        self.root = self.d.screen().root
        a = self.d.intern_atom
        self.A_STACK = a("_NET_CLIENT_LIST_STACKING")
        self.A_NAME = a("_NET_WM_NAME")
        self.A_UTF8 = a("UTF8_STRING")
        self.A_PID = a("_NET_WM_PID")
        self.A_STATE = a("_NET_WM_STATE")
        self.A_HIDDEN = a("_NET_WM_STATE_HIDDEN")
        self.A_DEMO = a("_VEILCAST_DEMO_EXE")
        self.A_FRAME = a("_NET_FRAME_EXTENTS")
        self._lock = threading.Lock()

    def _prop(self, w, atom, typ=X.AnyPropertyType):
        try:
            p = w.get_full_property(atom, typ)
            return p.value if p else None
        except Exception:
            return None

    def enumerate_windows(self, own_pids: Iterable[int] = ()) -> List[WindowInfo]:
        own = set(own_pids) | {os.getpid()}
        out: List[WindowInfo] = []
        with self._lock:
            stack = self._prop(self.root, self.A_STACK) or []
            for wid in reversed(list(stack)):
                try:
                    w = self.d.create_resource_object("window", wid)
                    if w.get_attributes().map_state != X.IsViewable:
                        continue
                    state = self._prop(w, self.A_STATE) or []
                    if self.A_HIDDEN in list(state):
                        continue
                    g = w.get_geometry()
                    c = w.translate_coords(self.root, 0, 0)
                    x, y = -c.x, -c.y
                    ext = self._prop(w, self.A_FRAME)
                    fl, fr, ft, fb = (list(ext) + [0, 0, 0, 0])[:4] if ext is not None else (0, 0, 0, 0)
                    name = self._prop(w, self.A_NAME, self.A_UTF8)
                    if isinstance(name, bytes):
                        title = name.decode("utf-8", "replace")
                    else:
                        title = w.get_wm_name() or ""
                    pidv = self._prop(w, self.A_PID)
                    pid = int(pidv[0]) if pidv is not None and len(pidv) else 0
                    demo = self._prop(w, self.A_DEMO)
                    if isinstance(demo, bytes) and demo:
                        proc = demo.decode("utf-8", "replace").lower()
                    else:
                        try:
                            with open(f"/proc/{pid}/comm", encoding="utf-8") as fh:
                                proc = fh.read().strip().lower()
                        except OSError:
                            proc = ""
                    out.append(WindowInfo(int(wid), title, proc, pid,
                                          Rect(x - fl, y - ft, x + g.width + fr, y + g.height + fb),
                                          True, pid in own and not demo))
                except Exception:
                    continue
        return out

    def monitors(self) -> List[Monitor]:
        from PySide6.QtGui import QGuiApplication

        app = QGuiApplication.instance()
        if app is None:
            return super().monitors()
        prim = QGuiApplication.primaryScreen()
        mons = []
        for s in QGuiApplication.screens():
            g, a, dpr = s.geometry(), s.availableGeometry(), s.devicePixelRatio()
            mons.append(Monitor(
                Rect.from_xywh(int(g.x() * dpr), int(g.y() * dpr), int(g.width() * dpr), int(g.height() * dpr)),
                Rect.from_xywh(int(a.x() * dpr), int(a.y() * dpr), int(a.width() * dpr), int(a.height() * dpr)),
                float(dpr), s is prim, s.name()))
        mons.sort(key=lambda m: not m.primary)
        return mons

    def running_processes(self) -> List[str]:
        names = []
        for pid in os.listdir("/proc"):
            if pid.isdigit():
                try:
                    with open(f"/proc/{pid}/comm", encoding="utf-8") as fh:
                        names.append(fh.read().strip().lower())
                except OSError:
                    pass
        return names

    def set_topmost(self, hwnd: int, on: bool) -> None:
        from Xlib import protocol

        d = display.Display()
        try:
            root = d.screen().root
            w = d.create_resource_object("window", hwnd)
            ev = protocol.event.ClientMessage(
                window=w, client_type=d.intern_atom("_NET_WM_STATE"),
                data=(32, [1 if on else 0, d.intern_atom("_NET_WM_STATE_ABOVE"), 0, 1, 0]))
            root.send_event(ev, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
            d.sync()
        except Exception:
            pass
        finally:
            d.close()

    def window_bounds(self, hwnd: int) -> Optional[Rect]:
        d = display.Display()
        try:
            w = d.create_resource_object("window", hwnd)
            g = w.get_geometry()
            c = w.translate_coords(d.screen().root, 0, 0)
            p = w.get_full_property(d.intern_atom("_NET_FRAME_EXTENTS"), X.AnyPropertyType)
            fl, fr, ft, fb = (list(p.value) + [0, 0, 0, 0])[:4] if p else (0, 0, 0, 0)
            x, y = -c.x, -c.y
            return Rect(x - fl, y - ft, x + g.width + fr, y + g.height + fb)
        except Exception:
            return None
        finally:
            d.close()

    def capture_window(self, w: WindowInfo) -> Optional[CapturedImage]:
        """Capture a window's own pixels (like PrintWindow on Windows), not what covers it.

        Uses the Composite extension so overlapping windows - including our own
        veils - never end up in the image. Falls back to a screen grab.
        """
        d = display.Display()
        try:
            root = d.screen().root
            top = d.create_resource_object("window", w.hwnd)
            while True:  # climb to the WM frame (direct child of the root)
                tree = top.query_tree()
                if tree.parent == root or tree.parent.id == root.id or tree.parent.id == 0:
                    break
                top = tree.parent
            try:
                from Xlib.ext import composite

                if d.has_extension("Composite"):
                    # works when a compositing manager redirects windows (as in the test setup)
                    pm = composite.name_window_pixmap(top)
                    g = top.get_geometry()
                    img = pm.get_image(0, 0, g.width, g.height, X.ZPixmap, 0xFFFFFFFF)
                    pm.free()
                    data = bytes(img.data)
                    c = top.translate_coords(root, 0, 0)
                    if len(data) == g.width * g.height * 4:
                        return CapturedImage(data, g.width, g.height, -c.x, -c.y)
            except Exception:
                pass
            r = w.rect
            img = root.get_image(r.left, r.top, r.width, r.height, X.ZPixmap, 0xFFFFFFFF)
            data = bytes(img.data)
            if len(data) != r.width * r.height * 4:
                return None
            return CapturedImage(data, r.width, r.height, r.left, r.top)
        except Exception:
            return None
        finally:
            d.close()
