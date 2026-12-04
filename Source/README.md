# Build VeilCast 1.0.0

On Windows x64, install Python 3.12 x64 and a Windows SDK that includes x64 MakeAppx. The release was built with Python 3.12.10, PyInstaller 6.16.0, Qt 6.8.3 and SDK 10.0.28000.0. Use a clean source directory.

    powershell -NoProfile -ExecutionPolicy Bypass -File .\build_store.ps1

The script creates .venv, installs requirements-windows-lock.txt, runs the Windows tests, freezes the executable and packs Release\VeilCast_1.0.0.0_x64.msix. Python 3.12 and installed OCR language support are needed for the Windows OCR integration test. The test skips if the OS has no OCR engine. The X11 suite is for Linux development.

To repeat tests after setup:

    .\.venv\Scripts\python.exe -m pytest -q tests --ignore=tests/test_e2e_x11.py

The confirmed build defaults are Jotech.VeilCast, CN=73B709AB-BF94-4318-AE43-BAAA136F59D9 and Jotech. Release packaging is local. Keep the fourth version component zero. For a future update, synchronize the manifest version, executable resource and application version.

Use the handover START_HERE guide for installation, package testing, licensing and submission.
