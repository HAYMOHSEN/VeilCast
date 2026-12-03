"""Maps OCR words to the screen boxes that need a text veil."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Sequence, Tuple

from .detectors import DetectorOptions, detect
from .geometry import Rect, bounding
from .textnorm import has_arabic


@dataclass(frozen=True)
class OcrWord:
    text: str
    rect: Rect


@dataclass
class OcrLine:
    words: List[OcrWord]


_BIDI = dict.fromkeys(map(ord, "\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"))


def clean_word(text: str) -> str:
    """Remove invisible direction marks that OCR engines attach to words in mixed Arabic/Latin lines."""
    return (text or "").translate(_BIDI).strip()


def _spans_for(words: Sequence[OcrWord]) -> Tuple[str, List[Tuple[int, int, int]]]:
    parts, spans, pos = [], [], 0
    for i, w in enumerate(words):
        t = clean_word(w.text)
        if not t:
            continue
        if parts:
            pos += 1
        spans.append((pos, pos + len(t), i))
        parts.append(t)
        pos += len(t)
    return " ".join(parts), spans


def _boxes_for_order(words: Sequence[OcrWord], opts: DetectorOptions, pad: int) -> List[Tuple[Rect, str]]:
    text, spans = _spans_for(words)
    out = []
    for m in detect(text, opts):
        hit = [words[i].rect for (s, e, i) in spans if s < m.end and e > m.start]
        b = bounding(hit)
        if b is not None:
            out.append((b.inflated(pad), m.category))
    return out


def find_sensitive_boxes(
    lines: Iterable[OcrLine], opts: DetectorOptions, pad: int = 4
) -> List[Tuple[Rect, str]]:
    """Return (box, category) for each sensitive item found in the recognised lines.

    Lines that contain Arabic are also checked with their words reversed and
    in left-to-right / right-to-left visual order, because OCR engines differ
    in how they order words in mixed-direction lines.
    """
    boxes: List[Tuple[Rect, str]] = []
    for line in lines:
        words = [w for w in line.words if clean_word(w.text)]
        if not words:
            continue
        found = _boxes_for_order(words, opts, pad)
        if any(has_arabic(w.text) for w in words):
            ltr = sorted(words, key=lambda w: w.rect.left)
            orders = [list(reversed(words)), ltr, list(reversed(ltr))]
            seen = [list(map(id, words))]
            for order in orders:
                key = list(map(id, order))
                if key not in seen:
                    seen.append(key)
                    found += _boxes_for_order(order, opts, pad)
        boxes.extend(found)
    return dedupe_boxes(boxes)


def dedupe_boxes(boxes: List[Tuple[Rect, str]]) -> List[Tuple[Rect, str]]:
    out: List[Tuple[Rect, str]] = []
    for b, c in boxes:
        if any(o.contains(b) for o, _ in out):
            continue
        out = [(o, oc) for o, oc in out if not b.contains(o)]
        out.append((b, c))
    return out


def tiles(width: int, height: int, max_dim: int, overlap: int = 96) -> List[Rect]:
    """Split an image into tiles no larger than ``max_dim`` (OCR engines cap image size)."""
    if width <= max_dim and height <= max_dim:
        return [Rect(0, 0, width, height)]
    step = max(1, max_dim - overlap)
    xs = list(range(0, max(1, width - overlap), step)) or [0]
    ys = list(range(0, max(1, height - overlap), step)) or [0]
    out = []
    for y in ys:
        for x in xs:
            out.append(Rect(x, y, min(width, x + max_dim), min(height, y + max_dim)))
    return out


def merge_tile_lines(per_tile: Iterable[Tuple[Rect, List[OcrLine]]]) -> List[OcrLine]:
    """Offset each tile's lines into image coordinates and drop duplicate words from overlaps."""
    merged: List[OcrLine] = []
    seen: List[Tuple[str, Rect]] = []
    for tile, lines in per_tile:
        for line in lines:
            words = []
            for w in line.words:
                r = w.rect.translated(tile.left, tile.top)
                dup = any(t == w.text and abs(s.left - r.left) <= 4 and abs(s.top - r.top) <= 4 for t, s in seen)
                if dup:
                    continue
                seen.append((w.text, r))
                words.append(OcrWord(w.text, r))
            if words:
                merged.append(OcrLine(words))
    return merged
