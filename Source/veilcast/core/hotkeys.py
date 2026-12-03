"""Parse and format global keyboard shortcuts ("Ctrl+Alt+Shift+V") for RegisterHotKey."""
from __future__ import annotations

from typing import Tuple

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

_MOD_NAMES = {
    "ctrl": MOD_CONTROL,
    "control": MOD_CONTROL,
    "alt": MOD_ALT,
    "shift": MOD_SHIFT,
    "win": MOD_WIN,
    "meta": MOD_WIN,
    "super": MOD_WIN,
}

_KEYS = {
    "space": 0x20, "pgup": 0x21, "pageup": 0x21, "pgdown": 0x22, "pagedown": 0x22,
    "end": 0x23, "home": 0x24, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "ins": 0x2D, "insert": 0x2D, "del": 0x2E, "delete": 0x2E, "pause": 0x13,
    "backspace": 0x08, "tab": 0x09, "return": 0x0D, "enter": 0x0D, "esc": 0x1B, "escape": 0x1B,
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF, "`": 0xC0,
    "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
}
for _i in range(1, 25):
    _KEYS[f"f{_i}"] = 0x6F + _i
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
    _KEYS[_c.lower()] = ord(_c)

# Keys that may not be used as a shortcut's main key.
_FORBIDDEN = {0x1B, 0x0D, 0x09, 0x08}

_ORDER = ((MOD_CONTROL, "Ctrl"), (MOD_ALT, "Alt"), (MOD_SHIFT, "Shift"), (MOD_WIN, "Win"))


def parse_hotkey(text: str) -> Tuple[int, int]:
    """Return (modifiers, virtual-key) or raise ValueError with a short reason."""
    if not text or not text.strip():
        raise ValueError("empty")
    parts = [p.strip() for p in text.replace(" ", "").split("+")]
    # "Ctrl++" style (plus key) is not supported; the last part is the key
    if any(not p for p in parts):
        raise ValueError("unsupported key")
    *mods, key = parts
    m = 0
    for name in mods:
        bit = _MOD_NAMES.get(name.lower())
        if bit is None:
            raise ValueError(f"unknown modifier {name}")
        m |= bit
    vk = _KEYS.get(key.lower())
    if vk is None:
        raise ValueError(f"unknown key {key}")
    if vk in _FORBIDDEN:
        raise ValueError("reserved key")
    if not m & (MOD_CONTROL | MOD_ALT | MOD_WIN):
        raise ValueError("needs Ctrl, Alt or Win")
    return m, vk


def format_hotkey(text: str) -> str:
    """Canonical spelling, e.g. "shift+ctrl+v" -> "Ctrl+Shift+V"."""
    m, vk = parse_hotkey(text)
    names = [n for bit, n in _ORDER if m & bit]
    key = next(k for k, v in _KEYS.items() if v == vk and (len(k) > 1 or k.isalnum()))
    key = key.upper() if len(key) == 1 else key[:1].upper() + key[1:]
    if key.lower().startswith("f") and key[1:].isdigit():
        key = key.upper()
    return "+".join(names + [key])
