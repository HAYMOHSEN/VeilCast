"""Windows implementation (pure ctypes, no extra native modules).

All coordinates are physical pixels. Qt makes the process per-monitor DPI
aware (V2) before any of these functions run, so DWM bounds, SetWindowPos and
PrintWindow all agree on one coordinate space across mixed-DPI monitors.
"""
from __future__ import annotations

import ctypes
import logging
import os
import time
from ctypes import WINFUNCTYPE, byref, sizeof
from ctypes import wintypes as wt
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from .. import APP_ID
from ..core.geometry import Rect
from ..core.planner import WindowInfo
from .base import CapturedImage, Monitor, Platform

log = logging.getLogger(__name__)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
ntdll = ctypes.WinDLL("ntdll")
try:
    shcore = ctypes.WinDLL("shcore")
except OSError:  # pragma: no cover - very old systems
    shcore = None

LONG_PTR = ctypes.c_ssize_t
HRESULT = ctypes.c_long

WNDENUMPROC = WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
MONITORENUMPROC = WINFUNCTYPE(wt.BOOL, wt.HMONITOR, wt.HDC, ctypes.POINTER(wt.RECT), wt.LPARAM)
WINEVENTPROC = WINFUNCTYPE(None, wt.HANDLE, wt.DWORD, wt.HWND, wt.LONG, wt.LONG, wt.DWORD, wt.DWORD)


def _fn(dll, name, restype, *argtypes):
    f = getattr(dll, name)
    f.restype = restype
    f.argtypes = list(argtypes)
    return f


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT),
                ("dwFlags", wt.DWORD), ("szDevice", wt.WCHAR * 32)]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD),
                ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD),
                ("pcPriClassBase", wt.LONG), ("dwFlags", wt.DWORD), ("szExeFile", wt.WCHAR * 260)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


class OSVERSIONINFOEXW(ctypes.Structure):
    _fields_ = [("dwOSVersionInfoSize", wt.DWORD), ("dwMajorVersion", wt.DWORD),
                ("dwMinorVersion", wt.DWORD), ("dwBuildNumber", wt.DWORD), ("dwPlatformId", wt.DWORD),
                ("szCSDVersion", wt.WCHAR * 128), ("wServicePackMajor", wt.WORD),
                ("wServicePackMinor", wt.WORD), ("wSuiteMask", wt.WORD), ("wProductType", wt.BYTE),
                ("wReserved", wt.BYTE)]


EnumWindows = _fn(user32, "EnumWindows", wt.BOOL, WNDENUMPROC, wt.LPARAM)
EnumChildWindows = _fn(user32, "EnumChildWindows", wt.BOOL, wt.HWND, WNDENUMPROC, wt.LPARAM)
IsWindowVisible = _fn(user32, "IsWindowVisible", wt.BOOL, wt.HWND)
IsWindow = _fn(user32, "IsWindow", wt.BOOL, wt.HWND)
IsIconic = _fn(user32, "IsIconic", wt.BOOL, wt.HWND)
InternalGetWindowText = _fn(user32, "InternalGetWindowText", ctypes.c_int, wt.HWND, wt.LPWSTR, ctypes.c_int)
GetClassNameW = _fn(user32, "GetClassNameW", ctypes.c_int, wt.HWND, wt.LPWSTR, ctypes.c_int)
GetWindowThreadProcessId = _fn(user32, "GetWindowThreadProcessId", wt.DWORD, wt.HWND, ctypes.POINTER(wt.DWORD))
GetWindowLongPtrW = _fn(user32, "GetWindowLongPtrW", LONG_PTR, wt.HWND, ctypes.c_int)
SetWindowLongPtrW = _fn(user32, "SetWindowLongPtrW", LONG_PTR, wt.HWND, ctypes.c_int, LONG_PTR)
GetLayeredWindowAttributes = _fn(user32, "GetLayeredWindowAttributes", wt.BOOL, wt.HWND,
                                 ctypes.POINTER(wt.DWORD), ctypes.POINTER(wt.BYTE), ctypes.POINTER(wt.DWORD))
SetLayeredWindowAttributes = _fn(user32, "SetLayeredWindowAttributes", wt.BOOL, wt.HWND, wt.DWORD, wt.BYTE, wt.DWORD)
GetWindowRect = _fn(user32, "GetWindowRect", wt.BOOL, wt.HWND, ctypes.POINTER(wt.RECT))
SetWindowPos = _fn(user32, "SetWindowPos", wt.BOOL, wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                   ctypes.c_int, ctypes.c_int, wt.UINT)
SetWindowDisplayAffinity = _fn(user32, "SetWindowDisplayAffinity", wt.BOOL, wt.HWND, wt.DWORD)
RegisterHotKey = _fn(user32, "RegisterHotKey", wt.BOOL, wt.HWND, ctypes.c_int, wt.UINT, wt.UINT)
UnregisterHotKey = _fn(user32, "UnregisterHotKey", wt.BOOL, wt.HWND, ctypes.c_int)
SetWinEventHook = _fn(user32, "SetWinEventHook", wt.HANDLE, wt.DWORD, wt.DWORD, wt.HMODULE, WINEVENTPROC,
                      wt.DWORD, wt.DWORD, wt.DWORD)
UnhookWinEvent = _fn(user32, "UnhookWinEvent", wt.BOOL, wt.HANDLE)
GetAncestor = _fn(user32, "GetAncestor", wt.HWND, wt.HWND, wt.UINT)
GetForegroundWindow = _fn(user32, "GetForegroundWindow", wt.HWND)
IsHungAppWindow = _fn(user32, "IsHungAppWindow", wt.BOOL, wt.HWND)
EnumDisplayMonitors = _fn(user32, "EnumDisplayMonitors", wt.BOOL, wt.HDC, ctypes.POINTER(wt.RECT), MONITORENUMPROC, wt.LPARAM)
GetMonitorInfoW = _fn(user32, "GetMonitorInfoW", wt.BOOL, wt.HMONITOR, ctypes.POINTER(MONITORINFOEXW))
PrintWindow = _fn(user32, "PrintWindow", wt.BOOL, wt.HWND, wt.HDC, wt.UINT)
GetDC = _fn(user32, "GetDC", wt.HDC, wt.HWND)
ReleaseDC = _fn(user32, "ReleaseDC", ctypes.c_int, wt.HWND, wt.HDC)
CreateCompatibleDC = _fn(gdi32, "CreateCompatibleDC", wt.HDC, wt.HDC)
CreateDIBSection = _fn(gdi32, "CreateDIBSection", wt.HBITMAP, wt.HDC, ctypes.POINTER(BITMAPINFO), wt.UINT,
                       ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD)
SelectObject = _fn(gdi32, "SelectObject", wt.HGDIOBJ, wt.HDC, wt.HGDIOBJ)
DeleteObject = _fn(gdi32, "DeleteObject", wt.BOOL, wt.HGDIOBJ)
DeleteDC = _fn(gdi32, "DeleteDC", wt.BOOL, wt.HDC)
DwmGetWindowAttribute = _fn(dwmapi, "DwmGetWindowAttribute", HRESULT, wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD)
OpenProcess = _fn(kernel32, "OpenProcess", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
QueryFullProcessImageNameW = _fn(kernel32, "QueryFullProcessImageNameW", wt.BOOL, wt.HANDLE, wt.DWORD,
                                 wt.LPWSTR, ctypes.POINTER(wt.DWORD))
CloseHandle = _fn(kernel32, "CloseHandle", wt.BOOL, wt.HANDLE)
CreateToolhelp32Snapshot = _fn(kernel32, "CreateToolhelp32Snapshot", wt.HANDLE, wt.DWORD, wt.DWORD)
Process32FirstW = _fn(kernel32, "Process32FirstW", wt.BOOL, wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W))
Process32NextW = _fn(kernel32, "Process32NextW", wt.BOOL, wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W))
RtlGetVersion = _fn(ntdll, "RtlGetVersion", ctypes.c_long, ctypes.POINTER(OSVERSIONINFOEXW))
if shcore is not None:
    GetDpiForMonitor = _fn(shcore, "GetDpiForMonitor", HRESULT, wt.HMONITOR, ctypes.c_int,
                           ctypes.POINTER(wt.UINT), ctypes.POINTER(wt.UINT))
else:  # pragma: no cover
    GetDpiForMonitor = None
try:
    GetCurrentPackageFullName = _fn(kernel32, "GetCurrentPackageFullName", ctypes.c_long,
                                    ctypes.POINTER(ctypes.c_uint32), wt.LPWSTR)
except AttributeError:  # pragma: no cover - Windows 7
    GetCurrentPackageFullName = None

GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
LWA_COLORKEY = 0x1
LWA_ALPHA = 0x2
HWND_TOPMOST = wt.HWND(-1)
HWND_NOTOPMOST = wt.HWND(-2)
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_NOOWNERZORDER = 0x0200
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14
WDA_NONE = 0x0
WDA_MONITOR = 0x1
WDA_EXCLUDEFROMCAPTURE = 0x11
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TH32CS_SNAPPROCESS = 0x2
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
MONITORINFOF_PRIMARY = 0x1
MDT_EFFECTIVE_DPI = 0
PW_RENDERFULLCONTENT = 0x2
GA_ROOT = 2
WINEVENT_OUTOFCONTEXT = 0x0000
WINEVENT_SKIPOWNPROCESS = 0x0002
OBJID_WINDOW = 0
ERROR_INSUFFICIENT_BUFFER = 122

EVENT_SYSTEM_FOREGROUND = 0x0003
EVENT_SYSTEM_MOVESIZEEND = 0x000B
EVENT_SYSTEM_MINIMIZESTART = 0x0016
EVENT_SYSTEM_MINIMIZEEND = 0x0017
EVENT_OBJECT_CREATE = 0x8000
EVENT_OBJECT_DESTROY = 0x8001
EVENT_OBJECT_SHOW = 0x8002
EVENT_OBJECT_HIDE = 0x8003
EVENT_OBJECT_REORDER = 0x8004
EVENT_OBJECT_LOCATIONCHANGE = 0x800B
EVENT_OBJECT_NAMECHANGE = 0x800C
EVENT_OBJECT_CLOAKED = 0x8017
EVENT_OBJECT_UNCLOAKED = 0x8018

_INTERESTING = {
    EVENT_SYSTEM_FOREGROUND, EVENT_SYSTEM_MOVESIZEEND, EVENT_SYSTEM_MINIMIZESTART, EVENT_SYSTEM_MINIMIZEEND,
    EVENT_OBJECT_SHOW, EVENT_OBJECT_HIDE, EVENT_OBJECT_REORDER, EVENT_OBJECT_LOCATIONCHANGE,
    EVENT_OBJECT_NAMECHANGE, EVENT_OBJECT_CLOAKED, EVENT_OBJECT_UNCLOAKED, EVENT_OBJECT_DESTROY,
}

_SKIP_CLASSES = {"Progman", "WorkerW"}


def _rect(r: wt.RECT) -> Rect:
    return Rect(int(r.left), int(r.top), int(r.right), int(r.bottom))


class WindowsPlatform(Platform):
    name = "windows"
    native_placement = True

    def __init__(self) -> None:
        self._proc_cache: Dict[int, Tuple[str, float]] = {}
        self._uwp_cache: Dict[int, Tuple[str, int, float]] = {}
        self._hooks: List[int] = []
        self._hook_proc = None
        self._build = self._read_build()
        self.supports_capture_exclusion = self._build >= 19041

    # ------------------------------------------------------------------ info
    @staticmethod
    def _read_build() -> int:
        try:
            v = OSVERSIONINFOEXW()
            v.dwOSVersionInfoSize = sizeof(v)
            if RtlGetVersion(byref(v)) == 0:
                return int(v.dwBuildNumber)
        except Exception:  # pragma: no cover
            pass
        return 0

    def os_build(self) -> int:
        return self._build

    def os_description(self) -> str:
        name = "Windows 11" if self._build >= 22000 else "Windows 10"
        return f"{name} (build {self._build})"

    def is_packaged(self) -> bool:
        if GetCurrentPackageFullName is None:
            return False
        length = ctypes.c_uint32(0)
        try:
            rc = GetCurrentPackageFullName(byref(length), None)
            if rc != ERROR_INSUFFICIENT_BUFFER or not length.value:
                return False
            name = ctypes.create_unicode_buffer(length.value)
            return GetCurrentPackageFullName(byref(length), name) == 0 and name.value.startswith(APP_ID + "_")
        except Exception:
            return False

    def foreground_window(self) -> int:
        h = GetForegroundWindow()
        return int(h or 0)

    # ------------------------------------------------------------------ processes
    def _process_name(self, pid: int) -> str:
        now = time.monotonic()
        hit = self._proc_cache.get(pid)
        if hit and now - hit[1] < 30.0:
            return hit[0]
        name = ""
        h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if h:
            try:
                buf = ctypes.create_unicode_buffer(1024)
                size = wt.DWORD(1024)
                if QueryFullProcessImageNameW(h, 0, buf, byref(size)):
                    name = buf.value.rsplit("\\", 1)[-1].lower()
            finally:
                CloseHandle(h)
        if len(self._proc_cache) > 4096:
            self._proc_cache.clear()
        self._proc_cache[pid] = (name, now)
        return name

    def _uwp_process(self, hwnd: int, frame_pid: int) -> Tuple[str, int]:
        """Windows hosted by ApplicationFrameHost belong to the app inside them."""
        now = time.monotonic()
        hit = self._uwp_cache.get(hwnd)
        if hit and now - hit[2] < 5.0:
            return hit[0], hit[1]
        found = []

        @WNDENUMPROC
        def child_cb(ch, _lp):
            pid = wt.DWORD(0)
            GetWindowThreadProcessId(ch, byref(pid))
            if pid.value and pid.value != frame_pid:
                found.append(int(pid.value))
                return False
            return True

        try:
            EnumChildWindows(wt.HWND(hwnd), child_cb, 0)
        except Exception:
            pass
        if found:
            res = (self._process_name(found[0]), found[0])
        else:
            res = ("applicationframehost.exe", frame_pid)
        self._uwp_cache[hwnd] = (res[0], res[1], now)
        if len(self._uwp_cache) > 512:
            self._uwp_cache.clear()
        return res

    def running_processes(self) -> List[str]:
        names: List[str] = []
        snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if not snap or snap == INVALID_HANDLE_VALUE:
            return names
        try:
            e = PROCESSENTRY32W()
            e.dwSize = sizeof(e)
            ok = Process32FirstW(snap, byref(e))
            while ok:
                names.append(e.szExeFile.lower())
                ok = Process32NextW(snap, byref(e))
        finally:
            CloseHandle(snap)
        return names

    # ------------------------------------------------------------------ windows
    @staticmethod
    def _cloaked(hwnd) -> bool:
        v = wt.DWORD(0)
        hr = DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, byref(v), sizeof(v))
        return hr == 0 and v.value != 0

    @staticmethod
    def _bounds(hwnd) -> Optional[Rect]:
        r = wt.RECT()
        hr = DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, byref(r), sizeof(r))
        if hr != 0 and not GetWindowRect(hwnd, byref(r)):
            return None
        return _rect(r)

    @staticmethod
    def _occludes(hwnd, exstyle: int) -> bool:
        if exstyle & WS_EX_TRANSPARENT:
            return False
        if exstyle & WS_EX_LAYERED:
            key, alpha, flags = wt.DWORD(0), wt.BYTE(0), wt.DWORD(0)
            if not GetLayeredWindowAttributes(hwnd, byref(key), byref(alpha), byref(flags)):
                return False  # per-pixel alpha window: may be see-through
            if flags.value & LWA_COLORKEY:
                return False
            if flags.value & LWA_ALPHA and (alpha.value & 0xFF) < 255:
                return False
        return True

    def enumerate_windows(self, own_pids: Iterable[int] = ()) -> List[WindowInfo]:
        own = set(own_pids) | {os.getpid()}
        out: List[WindowInfo] = []
        title_buf = ctypes.create_unicode_buffer(512)
        class_buf = ctypes.create_unicode_buffer(128)

        @WNDENUMPROC
        def cb(hwnd, _lp):
            try:
                if not IsWindowVisible(hwnd) or IsIconic(hwnd) or self._cloaked(hwnd):
                    return True
                rect = self._bounds(hwnd)
                if rect is None or rect.width < 2 or rect.height < 2:
                    return True
                GetClassNameW(hwnd, class_buf, 128)
                cls = class_buf.value
                if cls in _SKIP_CLASSES:
                    return True
                pid = wt.DWORD(0)
                GetWindowThreadProcessId(hwnd, byref(pid))
                n = InternalGetWindowText(hwnd, title_buf, 512)
                title = title_buf.value[:n] if n > 0 else ""
                exstyle = int(GetWindowLongPtrW(hwnd, GWL_EXSTYLE))
                is_own = pid.value in own
                proc = "" if is_own else self._process_name(pid.value)
                real_pid = int(pid.value)
                if proc == "applicationframehost.exe":
                    proc, real_pid = self._uwp_process(int(hwnd), int(pid.value))
                out.append(WindowInfo(
                    hwnd=int(hwnd), title=title, process=proc, pid=real_pid, rect=rect,
                    occludes=self._occludes(hwnd, exstyle), own=is_own,
                ))
            except Exception:  # never let one odd window stop the scan
                log.debug("window skipped", exc_info=True)
            return True

        EnumWindows(cb, 0)
        return out

    def monitors(self) -> List[Monitor]:
        mons: List[Monitor] = []

        @MONITORENUMPROC
        def cb(hmon, _hdc, _rc, _lp):
            mi = MONITORINFOEXW()
            mi.cbSize = sizeof(mi)
            if GetMonitorInfoW(hmon, byref(mi)):
                scale = 1.0
                if GetDpiForMonitor is not None:
                    dx, dy = wt.UINT(96), wt.UINT(96)
                    if GetDpiForMonitor(hmon, MDT_EFFECTIVE_DPI, byref(dx), byref(dy)) == 0:
                        scale = max(0.5, dx.value / 96.0)
                mons.append(Monitor(_rect(mi.rcMonitor), _rect(mi.rcWork), scale,
                                    bool(mi.dwFlags & MONITORINFOF_PRIMARY), mi.szDevice))
            return True

        EnumDisplayMonitors(None, None, cb, 0)
        if not mons:
            return super().monitors()
        mons.sort(key=lambda m: (not m.primary, m.rect.left, m.rect.top))
        return mons

    # ------------------------------------------------------------------ our windows
    def set_exclude_from_capture(self, hwnd: int, on: bool) -> str:
        h = wt.HWND(hwnd)
        if not on:
            SetWindowDisplayAffinity(h, WDA_NONE)
            return "unsupported"
        if self.supports_capture_exclusion and SetWindowDisplayAffinity(h, WDA_EXCLUDEFROMCAPTURE):
            return "excluded"
        if SetWindowDisplayAffinity(h, WDA_MONITOR):
            return "black"
        log.warning("SetWindowDisplayAffinity failed (error %s)", ctypes.get_last_error())
        return "unsupported"

    def place_window(self, hwnd: int, rect: Rect, topmost: bool = True) -> bool:
        after = HWND_TOPMOST if topmost else wt.HWND(0)
        flags = SWP_NOACTIVATE | SWP_NOOWNERZORDER
        return bool(SetWindowPos(wt.HWND(hwnd), after, rect.left, rect.top, max(1, rect.width), max(1, rect.height), flags))

    def raise_topmost(self, hwnds: Sequence[int]) -> None:
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_NOOWNERZORDER
        for h in hwnds:
            SetWindowPos(wt.HWND(h), HWND_TOPMOST, 0, 0, 0, 0, flags)

    def set_topmost(self, hwnd: int, on: bool) -> None:
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_NOOWNERZORDER
        SetWindowPos(wt.HWND(hwnd), HWND_TOPMOST if on else HWND_NOTOPMOST, 0, 0, 0, 0, flags)

    def make_click_through(self, hwnd: int) -> None:
        h = wt.HWND(hwnd)
        ex = int(GetWindowLongPtrW(h, GWL_EXSTYLE))
        new = ex | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        if new != ex:
            SetWindowLongPtrW(h, GWL_EXSTYLE, new)
        if not ex & WS_EX_LAYERED:
            # a freshly layered window is invisible until its opacity is set
            SetLayeredWindowAttributes(h, 0, 255, LWA_ALPHA)

    # ------------------------------------------------------------------ capture
    def window_bounds(self, hwnd: int) -> Optional[Rect]:
        h = wt.HWND(hwnd)
        if not IsWindow(h):
            return None
        return self._bounds(h)

    def capture_window(self, w: WindowInfo) -> Optional[CapturedImage]:
        h = wt.HWND(w.hwnd)
        if not IsWindow(h) or IsHungAppWindow(h):
            return None
        wr = wt.RECT()
        if not GetWindowRect(h, byref(wr)):
            return None
        width, height = wr.right - wr.left, wr.bottom - wr.top
        if width < 16 or height < 16 or width * height > 40_000_000:
            return None
        screen = GetDC(None)
        mem = CreateCompatibleDC(screen)
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height  # top-down rows
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bits = ctypes.c_void_p()
        hbmp = CreateDIBSection(mem, byref(bmi), 0, byref(bits), None, 0)
        try:
            if not hbmp or not bits:
                return None
            old = SelectObject(mem, hbmp)
            ok = PrintWindow(h, mem, PW_RENDERFULLCONTENT)
            SelectObject(mem, old)
            if not ok:
                return None
            data = ctypes.string_at(bits, width * height * 4)
        finally:
            if hbmp:
                DeleteObject(hbmp)
            DeleteDC(mem)
            ReleaseDC(None, screen)
        if not data.strip(b"\x00"):
            return None  # nothing rendered (e.g. protected video surface)
        return CapturedImage(data, width, height, int(wr.left), int(wr.top))

    # ------------------------------------------------------------------ hotkeys & events
    def register_hotkey(self, hwnd: int, hotkey_id: int, mods: int, vk: int) -> bool:
        return bool(RegisterHotKey(wt.HWND(hwnd), hotkey_id, mods, vk))

    def unregister_hotkey(self, hwnd: int, hotkey_id: int) -> None:
        UnregisterHotKey(wt.HWND(hwnd), hotkey_id)

    def install_event_hook(self, callback: Callable[[int, int], None]) -> bool:
        self.remove_event_hook()

        @WINEVENTPROC
        def proc(_hook, event, hwnd, id_object, id_child, _thread, _time):
            if id_object != OBJID_WINDOW or id_child != 0 or event not in _INTERESTING or not hwnd:
                return
            try:
                if event != EVENT_SYSTEM_FOREGROUND and GetAncestor(hwnd, GA_ROOT) != hwnd:
                    return
                callback(int(event), int(hwnd))
            except Exception:
                log.debug("event callback failed", exc_info=True)

        self._hook_proc = proc  # keep the C callback alive
        flags = WINEVENT_OUTOFCONTEXT | WINEVENT_SKIPOWNPROCESS
        for lo, hi in ((EVENT_SYSTEM_FOREGROUND, EVENT_SYSTEM_MINIMIZEEND), (EVENT_OBJECT_DESTROY, EVENT_OBJECT_UNCLOAKED)):
            hk = SetWinEventHook(lo, hi, None, proc, 0, 0, flags)
            if hk:
                self._hooks.append(hk)
        return bool(self._hooks)

    def remove_event_hook(self) -> None:
        for hk in self._hooks:
            UnhookWinEvent(hk)
        self._hooks = []
        self._hook_proc = None
