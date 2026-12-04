"""Sensitive-text detectors (Arabic + English).

Each detector returns character spans in the *original* text, so the OCR layer
can map them to the on-screen words that need a veil. Matching runs on a
digit-normalised copy (Arabic-Indic digits become ASCII) of identical length.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Sequence, Tuple

from .textnorm import has_arabic, is_word_char, map_span, normalize, normalize_digits, normalize_with_map

IBAN = "IBAN"
CARD = "CARD"
SECRET = "SECRET"
EMAIL = "EMAIL"
PHONE = "PHONE"
KEYWORD = "KEYWORD"

CATEGORIES = (IBAN, CARD, SECRET, EMAIL, PHONE, KEYWORD)
_PRIORITY = {c: i for i, c in enumerate(CATEGORIES)}

# Official IBAN lengths (SWIFT IBAN registry) for the countries most users meet.
IBAN_LENGTHS = {
    "AD": 24, "AE": 23, "AL": 28, "AT": 20, "AZ": 28, "BA": 20, "BE": 16, "BG": 22,
    "BH": 22, "BR": 29, "BY": 28, "CH": 21, "CR": 22, "CY": 28, "CZ": 24, "DE": 22,
    "DK": 18, "DO": 28, "EE": 20, "EG": 29, "ES": 24, "FI": 18, "FO": 18, "FR": 27,
    "GB": 22, "GE": 22, "GI": 23, "GL": 18, "GR": 27, "GT": 28, "HR": 21, "HU": 28,
    "IE": 22, "IL": 23, "IQ": 23, "IS": 26, "IT": 27, "JO": 30, "KW": 30, "KZ": 20,
    "LB": 28, "LC": 32, "LI": 21, "LT": 20, "LU": 20, "LV": 21, "LY": 25, "MC": 27,
    "MD": 24, "ME": 22, "MK": 19, "MR": 27, "MT": 31, "MU": 30, "NL": 18, "NO": 15,
    "PK": 24, "PL": 28, "PS": 29, "PT": 25, "QA": 29, "RO": 24, "RS": 22, "SA": 24,
    "SC": 31, "SD": 18, "SE": 24, "SI": 19, "SK": 24, "SM": 27, "ST": 25, "SV": 28,
    "TL": 23, "TN": 24, "TR": 26, "UA": 29, "VA": 22, "VG": 24, "XK": 20,
}

_SEP = " -"

_IBAN_CANDIDATE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{2}\d{2}(?:[ \-]?[A-Za-z0-9]){11,32}")
# OCR sometimes reads the country letters as digits ("GB82" -> "6882"); such candidates are
# accepted only when the repaired IBAN has the registry length AND a valid checksum.
_IBAN_OCR_CANDIDATE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9]{2}\d{2}(?:[ \-]?[A-Za-z0-9]){11,32}")
_OCR_LETTER = {"0": "O", "1": "I", "2": "Z", "4": "A", "5": "S", "6": "G", "7": "T", "8": "B"}
_CARD_CANDIDATE = re.compile(r"(?<![\d.,])(?:\d[ \-]?){12,18}\d(?![\d])")
_EMAIL = re.compile(r"(?<![A-Za-z0-9._%+\-])[A-Za-z0-9._%+\-]{1,64}\s?@\s?[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,24}(?![A-Za-z])")
_PHONE_PATTERNS = (
    re.compile(r"(?<![\w+])\+\s?\d(?:[\s\-.()]{0,2}\d){7,14}(?!\d)"),
    re.compile(r"(?<![\w])00\d(?:[\s\-.()]{0,2}\d){7,13}(?!\d)"),
    re.compile(r"(?<![\w.,/:])0\d(?:[\s\-.()]{0,2}\d){7,11}(?![\d/:])"),
    re.compile(r"(?<![\w])\(\d{3}\)\s?\d{3}[\s\-.]\d{4}(?!\d)"),
    re.compile(r"(?<![\w.])\d{3}[\-.]\d{3}[\-.]\d{4}(?![\d.])"),
)
_SECRET_LABELLED = re.compile(
    r"(?i)(?:password|passwd|pwd|passcode|pin\s*code|pin|secret|token|api[\s_\-]?key|access[\s_\-]?key"
    r"|private[\s_\-]?key|client[\s_\-]?secret"
    r"|كلمة\s*(?:ال)?مرور|كلمة\s*(?:ال)?سر|الرقم\s*السري|رمز\s*(?:ال)?(?:دخول|تحقق))"
    r"\s*[:=：]\s*(\S{3,})"
)
_SECRET_TOKENS = re.compile(
    r"(?<![A-Za-z0-9])(?:"
    r"sk-(?:proj-|ant-)?[A-Za-z0-9_\-]{20,}"
    r"|(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{16,}"
    r"|AKIA[0-9A-Z]{16}"
    r"|gh[pousr]_[A-Za-z0-9]{30,}"
    r"|github_pat_[A-Za-z0-9_]{30,}"
    r"|xox[abprs]-[A-Za-z0-9\-]{10,}"
    r"|AIza[0-9A-Za-z_\-]{35}"
    r"|eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r")"
)


@dataclass(frozen=True)
class Match:
    category: str
    start: int
    end: int
    text: str


@dataclass
class DetectorOptions:
    iban: bool = True
    cards: bool = True
    emails: bool = True
    phones: bool = True
    secrets: bool = True
    keywords: Sequence[str] = field(default_factory=tuple)
    ignore: Sequence[str] = field(default_factory=tuple)

    def any_enabled(self) -> bool:
        return self.iban or self.cards or self.emails or self.phones or self.secrets or bool(
            [k for k in self.keywords if k.strip()]
        )


# --------------------------------------------------------------------------- checks
def luhn_ok(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19):
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = ord(ch) - 48
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def iban_checksum_ok(iban: str) -> bool:
    iban = iban.upper()
    if len(iban) < 15 or len(iban) > 34 or not iban.isalnum():
        return False
    moved = iban[4:] + iban[:4]
    num = []
    for ch in moved:
        if ch.isdigit():
            num.append(ch)
        elif "A" <= ch <= "Z":
            num.append(str(ord(ch) - 55))
        else:
            return False
    rem = 0
    for ch in "".join(num):
        rem = (rem * 10 + ord(ch) - 48) % 97
    return rem == 1


def iban_valid(compact: str) -> bool:
    """Known country with the exact registry length, or any country with a valid checksum.

    The length rule alone accepts IBANs whose checksum was damaged by OCR
    (O/0, I/1 confusion); the pattern is specific enough that ordinary text
    does not match it by accident.
    """
    compact = compact.upper()
    if len(compact) < 15 or not compact[:2].isalpha() or not compact[2:4].isdigit():
        return False
    cc = compact[:2]
    if cc in IBAN_LENGTHS:
        return len(compact) == IBAN_LENGTHS[cc]
    return iban_checksum_ok(compact)


# --------------------------------------------------------------------------- detectors
def _compact_with_map(s: str, offset: int) -> Tuple[str, List[int]]:
    chars, idx = [], []
    for i, ch in enumerate(s):
        if ch in _SEP:
            continue
        chars.append(ch)
        idx.append(offset + i)
    return "".join(chars), idx


def _find_ibans(t: str) -> List[Tuple[int, int]]:
    spans = []
    for m in _IBAN_CANDIDATE.finditer(t):
        compact, idx = _compact_with_map(m.group(0), m.start())
        found = None
        cc = compact[:2].upper()
        if cc in IBAN_LENGTHS:
            n = IBAN_LENGTHS[cc]
            if len(compact) >= n and iban_valid(compact[:n]):
                nxt = compact[n] if len(compact) > n else ""
                # the IBAN must end at a group boundary, not in the middle of a word
                end_orig = idx[n - 1] + 1
                if not nxt or end_orig >= len(t) or not t[end_orig].isalnum():
                    found = n
                elif t[end_orig] in _SEP or not is_word_char(t[end_orig]):
                    found = n
        else:
            for n in range(min(len(compact), 34), 14, -1):
                if iban_checksum_ok(compact[:n]):
                    found = n
                    break
        if found:
            spans.append((idx[0], idx[found - 1] + 1))
    for m in _IBAN_OCR_CANDIDATE.finditer(t):
        head = m.group(0)[:2]
        if head.isalpha() or not any(ch.isdigit() for ch in head):
            continue
        cc = "".join(_OCR_LETTER.get(ch, ch) for ch in head.upper())
        if not cc.isalpha() or cc not in IBAN_LENGTHS:
            continue
        compact, idx = _compact_with_map(m.group(0), m.start())
        n = IBAN_LENGTHS[cc]
        if len(compact) >= n and iban_checksum_ok(cc + compact[2:n]):
            spans.append((idx[0], idx[n - 1] + 1))
    return spans


def _find_cards(t: str) -> List[Tuple[int, int]]:
    spans = []
    for m in _CARD_CANDIDATE.finditer(t):
        s = m.group(0).rstrip(_SEP)
        digits = re.sub(r"\D", "", s)
        if digits[:1] in "23456" and luhn_ok(digits):
            spans.append((m.start(), m.start() + len(s)))
    return spans


def _find_emails(t: str) -> List[Tuple[int, int]]:
    return [(m.start(), m.end()) for m in _EMAIL.finditer(t)]


def _find_phones(t: str) -> List[Tuple[int, int]]:
    spans = []
    for pat in _PHONE_PATTERNS:
        for m in pat.finditer(t):
            s = m.group(0).rstrip(" -.(")
            digits = re.sub(r"\D", "", s)
            if 8 <= len(digits) <= 15 and len(set(digits)) > 2:
                spans.append((m.start(), m.start() + len(s)))
    return spans


def _find_secrets(t: str) -> List[Tuple[int, int]]:
    spans = [(m.start(1), m.end(1)) for m in _SECRET_LABELLED.finditer(t)]
    spans += [(m.start(), m.end()) for m in _SECRET_TOKENS.finditer(t)]
    return spans


def _find_keywords(text: str, keywords: Iterable[str]) -> List[Tuple[int, int]]:
    norm, index_map = normalize_with_map(text)
    spans = []
    for kw in keywords:
        nkw = normalize(kw.strip())
        nkw = " ".join(nkw.split())
        if len(nkw) < 2:
            continue
        need_boundary = not has_arabic(nkw) and is_word_char(nkw[0]) and is_word_char(nkw[-1])
        start = 0
        while True:
            pos = norm.find(nkw, start)
            if pos < 0:
                break
            end = pos + len(nkw)
            ok = True
            if need_boundary:
                before = norm[pos - 1] if pos > 0 else ""
                after = norm[end] if end < len(norm) else ""
                ok = not (before and is_word_char(before)) and not (after and is_word_char(after))
            if ok:
                spans.append(map_span(index_map, pos, end, len(text)))
            start = pos + 1
    return spans


def _ignore_key(s: str) -> str:
    return "".join(ch for ch in normalize(s) if ch.isalnum())


def detect(text: str, opts: Optional[DetectorOptions] = None) -> List[Match]:
    """Return sensitive spans found in ``text``, most specific category first."""
    if not text or not text.strip():
        return []
    opts = opts or DetectorOptions()
    t = normalize_digits(text)
    found: List[Match] = []

    def add(cat: str, spans: Iterable[Tuple[int, int]]) -> None:
        for s, e in spans:
            if e > s:
                found.append(Match(cat, s, e, text[s:e]))

    if opts.iban:
        add(IBAN, _find_ibans(t))
    if opts.cards:
        add(CARD, _find_cards(t))
    if opts.secrets:
        add(SECRET, _find_secrets(t))
    if opts.emails:
        add(EMAIL, _find_emails(t))
    if opts.phones:
        add(PHONE, _find_phones(t))
    if opts.keywords:
        add(KEYWORD, _find_keywords(text, opts.keywords))

    ignore = {_ignore_key(v) for v in opts.ignore if _ignore_key(v)}
    if ignore:
        found = [m for m in found if _ignore_key(m.text) not in ignore]

    # Drop matches that sit entirely inside a more specific one (e.g. a phone
    # pattern inside an IBAN), and exact duplicates.
    found.sort(key=lambda m: (_PRIORITY[m.category], -(m.end - m.start), m.start))
    kept: List[Match] = []
    for m in found:
        if any(k.start <= m.start and m.end <= k.end for k in kept):
            continue
        kept.append(m)
    kept.sort(key=lambda m: (m.start, _PRIORITY[m.category]))
    return kept
