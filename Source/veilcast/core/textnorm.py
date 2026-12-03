"""Text normalisation for Arabic and English matching.

Every function that the detectors use returns the normalised text together
with an index map, so a match found in the normalised text can be mapped back
to the exact characters (and so to the exact words on screen) of the original.
"""
from __future__ import annotations

from typing import List, Tuple

# Harakat, superscript alef, Quranic marks and tatweel are ignored for matching.
_IGNORABLE = set(chr(c) for c in range(0x0610, 0x061B))
_IGNORABLE |= set(chr(c) for c in range(0x064B, 0x0660))
_IGNORABLE |= {"ٰ", "ـ", "‌", "‍", "‎", "‏", "؜"}

_LETTER_MAP = {
    "أ": "ا",
    "إ": "ا",
    "آ": "ا",
    "ٱ": "ا",
    "ة": "ه",
    "ى": "ي",
    "ؤ": "و",
    "ئ": "ي",
    "ک": "ك",
    "ی": "ي",
}

_DIGIT_MAP = {}
for _i in range(10):
    _DIGIT_MAP[chr(0x0660 + _i)] = str(_i)  # Arabic-Indic
    _DIGIT_MAP[chr(0x06F0 + _i)] = str(_i)  # Extended (Persian/Urdu)
    _DIGIT_MAP[chr(0xFF10 + _i)] = str(_i)  # full-width

_PUNCT_MAP = {
    "،": ",",  # Arabic comma
    "٫": ".",  # Arabic decimal separator
    "٬": ",",  # Arabic thousands separator
    "‐": "-",
    "‑": "-",
    "‒": "-",
    "–": "-",
    "—": "-",
    "−": "-",
    "＋": "+",
    " ": " ",
    " ": " ",
    " ": " ",
}


def normalize_digits(text: str) -> str:
    """Replace Arabic-Indic and full-width digits with ASCII digits (1:1, same length)."""
    if not text:
        return ""
    return "".join(_DIGIT_MAP.get(ch, _PUNCT_MAP.get(ch, ch)) for ch in text)


def normalize_with_map(text: str) -> Tuple[str, List[int]]:
    """Normalise for keyword matching and return (normalised, index_map).

    ``index_map[i]`` is the index in ``text`` of normalised character ``i``.
    Diacritics and tatweel are dropped, letter variants unified, digits mapped
    to ASCII and the result lower-cased.
    """
    out: List[str] = []
    idx: List[int] = []
    for i, ch in enumerate(text or ""):
        if ch in _IGNORABLE:
            continue
        ch = _LETTER_MAP.get(ch, ch)
        ch = _DIGIT_MAP.get(ch, _PUNCT_MAP.get(ch, ch))
        low = ch.lower()
        # lower() of a few characters (e.g. "İ") is longer than one char; keep 1:1
        if len(low) != 1:
            low = ch
        out.append(low)
        idx.append(i)
    return "".join(out), idx


def normalize(text: str) -> str:
    return normalize_with_map(text)[0]


def map_span(index_map: List[int], start: int, end: int, original_len: int) -> Tuple[int, int]:
    """Map a [start, end) span of normalised text back to the original string."""
    if not index_map or start >= len(index_map):
        return (original_len, original_len)
    o_start = index_map[start]
    o_end = index_map[end - 1] + 1 if end - 1 < len(index_map) else original_len
    return (o_start, o_end)


def has_arabic(text: str) -> bool:
    return any("؀" <= ch <= "ۿ" or "ݐ" <= ch <= "ݿ" for ch in text or "")


def is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch == "_"
