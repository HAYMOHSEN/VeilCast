# PyInstaller build recipe for VeilCast (one-folder build, no UPX).
# Build:  python -m PyInstaller VeilCast.spec --noconfirm
import os

block_cipher = None
HERE = os.path.abspath(os.path.dirname(SPEC))  # noqa: F821 - provided by PyInstaller

a = Analysis(  # noqa: F821
    [os.path.join(HERE, "VeilCast.pyw")],
    pathex=[HERE],
    binaries=[],
    datas=[(os.path.join(HERE, "veilcast", "assets"), os.path.join("veilcast", "assets"))],
    hiddenimports=[
        "PySide6.QtSvg",
        "PySide6.QtNetwork",
        "winrt.runtime",
        "winrt.windows.media.ocr",
        "winrt.windows.graphics.imaging",
        "winrt.windows.storage.streams",
        "winrt.windows.globalization",
        "winrt.windows.foundation",
        "winrt.windows.foundation.collections",
        "winrt.windows.applicationmodel",
        "winrt.windows.applicationmodel.activation",
    ],
    excludes=[
        "tkinter", "unittest", "pytest", "_pytest", "pydoc", "Xlib", "pytesseract", "PIL", "numpy",
        "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtOpenGL", "PySide6.QtPdf", "PySide6.QtSql",
        "PySide6.QtTest", "PySide6.QtXml", "PySide6.QtDBus", "PySide6.QtConcurrent", "PySide6.QtPrintSupport",
        "veilcast.platform.x11",
    ],
    noarchive=False,
)

# Drop large files VeilCast never uses: Qt's own translations (the app ships its own
# English/Arabic text) and the software OpenGL fallback (widgets don't need OpenGL).
_drop = ("translations", "opengl32sw.dll", "Qt6Pdf", "Qt6Quick", "Qt6Qml", "Qt6VirtualKeyboard")
a.datas = [d for d in a.datas if not any(x in d[0] for x in _drop)]
a.binaries = [b for b in a.binaries if not any(x in b[0] for x in _drop)]

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)  # noqa: F821

exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VeilCast",
    icon=os.path.join(HERE, "veilcast", "assets", "icons", "VeilCast.ico"),
    manifest=os.path.join(HERE, "packaging", "VeilCast.exe.manifest"),
    version=os.path.join(HERE, "packaging", "version_info.txt"),
    console=False,
    upx=False,
    debug=False,
    strip=False,
)

coll = COLLECT(  # noqa: F821
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    upx=False,
    name="VeilCast",
)

