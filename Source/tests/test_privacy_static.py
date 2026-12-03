"""Static checks that back the privacy policy and Store listing claims."""
from __future__ import annotations

import ast
import re
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "veilcast"
NETWORK_MODULES = {"socket", "ssl", "http", "urllib", "requests", "httpx", "aiohttp", "ftplib", "smtplib",
                   "websocket", "websockets", "asyncio"}
# The development-only Linux backend (not shipped in the Windows build) is excluded.
SHIPPED = [p for p in PKG.rglob("*.py") if p.name != "x11.py"]


def _imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield a.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            yield node.module.split(".")[0]


def test_no_network_libraries_in_app_code():
    for p in SHIPPED:
        bad = NETWORK_MODULES & set(_imports(p))
        assert not bad, f"{p.name} imports {bad}"


def test_only_local_ipc_from_qtnetwork():
    for p in SHIPPED:
        src = p.read_text(encoding="utf-8")
        for m in re.findall(r"from PySide6\.QtNetwork import ([^\n]+)", src):
            names = {n.strip() for n in m.split(",")}
            assert names <= {"QLocalServer", "QLocalSocket"}, (p.name, names)
        assert "QNetworkAccessManager" not in src and "QTcpSocket" not in src and "QUdpSocket" not in src


def test_logs_never_include_titles_or_text():
    """Log calls must not pass window titles, OCR text or rule values."""
    for p in SHIPPED:
        src = p.read_text(encoding="utf-8")
        for call in re.findall(r"log\.\w+\(([^\n]*)", src):
            assert ".title" not in call and ".text" not in call and "custom_words" not in call, (p.name, call)


def test_no_hardcoded_secrets():
    pat = re.compile(r"(api[_-]?key|secret|token|password)\s*=\s*['\"][^'\"]{8,}['\"]", re.I)
    for p in SHIPPED:
        assert not pat.search(p.read_text(encoding="utf-8")), p.name


def test_veil_styles_are_fully_opaque():
    from veilcast.ui.overlays import STYLES

    for base, edge, ink in STYLES.values():
        assert re.fullmatch(r"#[0-9A-Fa-f]{6}", base), "veil colours must have no alpha channel"
