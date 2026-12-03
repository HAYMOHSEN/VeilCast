"""Integer rectangle maths used by the mask planner.

All coordinates are physical screen pixels. Rectangles are half-open:
``left <= x < right`` and ``top <= y < bottom``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence


@dataclass(frozen=True)
class Rect:
    left: int
    top: int
    right: int
    bottom: int

    @staticmethod
    def from_xywh(x: int, y: int, w: int, h: int) -> "Rect":
        return Rect(int(x), int(y), int(x) + int(w), int(y) + int(h))

    @property
    def width(self) -> int:
        return max(0, self.right - self.left)

    @property
    def height(self) -> int:
        return max(0, self.bottom - self.top)

    @property
    def area(self) -> int:
        return self.width * self.height

    def is_empty(self) -> bool:
        return self.right <= self.left or self.bottom <= self.top

    def intersect(self, other: "Rect") -> Optional["Rect"]:
        r = Rect(
            max(self.left, other.left),
            max(self.top, other.top),
            min(self.right, other.right),
            min(self.bottom, other.bottom),
        )
        return None if r.is_empty() else r

    def intersects(self, other: "Rect") -> bool:
        return self.intersect(other) is not None

    def contains(self, other: "Rect") -> bool:
        return (
            self.left <= other.left
            and self.top <= other.top
            and self.right >= other.right
            and self.bottom >= other.bottom
        )

    def translated(self, dx: int, dy: int) -> "Rect":
        return Rect(self.left + dx, self.top + dy, self.right + dx, self.bottom + dy)

    def inflated(self, d: int) -> "Rect":
        return Rect(self.left - d, self.top - d, self.right + d, self.bottom + d)

    def subtract(self, other: "Rect") -> List["Rect"]:
        """Return the parts of ``self`` not covered by ``other`` (at most 4 rects)."""
        inter = self.intersect(other)
        if inter is None:
            return [self]
        parts: List[Rect] = []
        if inter.top > self.top:  # band above
            parts.append(Rect(self.left, self.top, self.right, inter.top))
        if inter.bottom < self.bottom:  # band below
            parts.append(Rect(self.left, inter.bottom, self.right, self.bottom))
        if inter.left > self.left:  # left of the hole, within the middle band
            parts.append(Rect(self.left, inter.top, inter.left, inter.bottom))
        if inter.right < self.right:  # right of the hole
            parts.append(Rect(inter.right, inter.top, self.right, inter.bottom))
        return parts

    def as_tuple(self):
        return (self.left, self.top, self.width, self.height)


def bounding(rects: Iterable[Rect]) -> Optional[Rect]:
    rects = list(rects)
    if not rects:
        return None
    return Rect(
        min(r.left for r in rects),
        min(r.top for r in rects),
        max(r.right for r in rects),
        max(r.bottom for r in rects),
    )


def subtract_many(base: Rect, holes: Sequence[Rect], max_parts: int = 96) -> Optional[List[Rect]]:
    """Subtract every hole from ``base``.

    Returns the visible fragments, or ``None`` when the result would need more
    than ``max_parts`` fragments. Callers treat ``None`` as "cover the whole
    rectangle", which is the safe failure for a privacy mask.
    """
    parts = [base]
    for hole in holes:
        if not parts:
            break
        nxt: List[Rect] = []
        for p in parts:
            nxt.extend(p.subtract(hole))
        parts = nxt
        if len(parts) > max_parts:
            return None
    return parts


def drop_slivers(parts: Iterable[Rect], min_size: int = 3) -> List[Rect]:
    """Remove fragments too thin to show readable content."""
    return [p for p in parts if p.width >= min_size and p.height >= min_size]


def largest(parts: Sequence[Rect]) -> Optional[Rect]:
    return max(parts, key=lambda r: r.area) if parts else None


def total_area(parts: Iterable[Rect]) -> int:
    return sum(p.area for p in parts)
