"""Start-with-Windows support.

* Store (MSIX) install: uses the package's StartupTask ("VeilCastStartup"),
  which Windows shows under Settings > Apps > Startup and lets the user veto.
* Unpackaged install: a per-user "Run" registry value.
The task is off until the user turns it on.
"""
from __future__ import annotations

import logging
import sys

log = logging.getLogger(__name__)

TASK_ID = "VeilCastStartup"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "VeilCast"


def _finish(operation):
    """Let Windows dispatch STA messages while a startup operation is pending."""
    from PySide6.QtCore import QEventLoop, QTimer
    from winrt.windows.foundation import AsyncStatus

    if operation.status == AsyncStatus.STARTED:
        loop = QEventLoop()
        timer = QTimer()
        timer.timeout.connect(lambda: loop.quit() if operation.status != AsyncStatus.STARTED else None)
        timer.start(25)
        deadline = QTimer()
        deadline.setSingleShot(True)
        deadline.timeout.connect(loop.quit)
        deadline.start(30000)
        loop.exec(QEventLoop.ExcludeUserInputEvents)
        if operation.status == AsyncStatus.STARTED:
            operation.cancel()
            raise TimeoutError("Windows startup task timed out")
    return operation.get_results()


def launched_by_startup_task() -> bool:
    """True when Windows started the packaged app at sign-in (ActivationKind.StartupTask)."""
    if sys.platform != "win32":
        return False
    try:
        from winrt.windows.applicationmodel import AppInstance

        args = AppInstance.get_activated_event_args()
        return args is not None and int(args.kind) == 1020
    except Exception:
        return False


class StartupManager:
    def __init__(self, packaged: bool) -> None:
        self.packaged = packaged

    def supported(self) -> bool:
        return sys.platform == "win32"

    # returns "enabled", "disabled", "blocked" (turned off in Windows settings/policy) or "unsupported"
    def state(self) -> str:
        if not self.supported():
            return "unsupported"
        try:
            if self.packaged:
                from winrt.windows.applicationmodel import StartupTask, StartupTaskState

                task = _finish(StartupTask.get_async(TASK_ID))
                st = task.state
                if st in (StartupTaskState.ENABLED, StartupTaskState.ENABLED_BY_POLICY):
                    return "enabled"
                if st in (StartupTaskState.DISABLED_BY_USER, StartupTaskState.DISABLED_BY_POLICY):
                    return "blocked"
                return "disabled"
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                winreg.QueryValueEx(k, RUN_VALUE)
                return "enabled"
        except FileNotFoundError:
            return "disabled"
        except Exception as exc:
            log.warning("startup state unavailable: %s", exc)
            return "unsupported"

    def set_enabled(self, on: bool) -> str:
        if not self.supported():
            return "unsupported"
        try:
            if self.packaged:
                from winrt.windows.applicationmodel import StartupTask

                task = _finish(StartupTask.get_async(TASK_ID))
                if on:
                    _finish(task.request_enable_async())
                else:
                    task.disable()
                return self.state()
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                if on:
                    exe = sys.executable if getattr(sys, "frozen", False) else f'{sys.executable}" "-m" "veilcast'
                    winreg.SetValueEx(k, RUN_VALUE, 0, winreg.REG_SZ, f'"{exe}" --startup')
                else:
                    try:
                        winreg.DeleteValue(k, RUN_VALUE)
                    except FileNotFoundError:
                        pass
            return self.state()
        except Exception as exc:
            log.warning("changing startup failed: %s", exc)
            return "unsupported"
