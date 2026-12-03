"""Turns a snapshot of the desktop into a list of veils to draw.

The planner is pure Python and fully unit-tested. It receives the top-level
windows in Z-order (topmost first) and decides:

* which windows must be veiled (rules, the test window, session exceptions),
* which *part* of each window is actually visible (smart occlusion), so a veil
  never covers an unrelated window that sits in front of a protected one,
* where text veils from the last text scan are now (they follow their window).

Safety rule: whenever the planner is unsure (too many fragments, a window that
might be see-through), it covers more, never less.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

from .geometry import Rect, drop_slivers, largest, subtract_many, total_area
from .rules import RuleSet, friendly_app_name


@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    title: str
    process: str
    pid: int
    rect: Rect
    occludes: bool = True  # opaque enough to hide what is behind it
    own: bool = False  # belongs to VeilCast (never an occluder, never a target)


@dataclass(frozen=True)
class MaskSpec:
    key: str
    kind: str  # "window" | "text" | "notifications"
    parts: Tuple[Rect, ...]
    label: str = ""
    hwnd: int = 0
    category: str = ""

    @property
    def bounds(self) -> Rect:
        return Rect(
            min(p.left for p in self.parts),
            min(p.top for p in self.parts),
            max(p.right for p in self.parts),
            max(p.bottom for p in self.parts),
        )

    @property
    def label_rect(self) -> Optional[Rect]:
        return largest(self.parts)


@dataclass
class TextBoxes:
    """Result of one text scan of one window (boxes relative to the window's top-left)."""

    hwnd: int
    size: Tuple[int, int]
    boxes: List[Tuple[Rect, str]]


@dataclass
class PlanConfig:
    rules: RuleSet
    smart_occlusion: bool = True
    unveiled: FrozenSet[int] = frozenset()
    forced: FrozenSet[int] = frozenset()
    label_mode: str = "generic"
    generic_label: str = ""


@dataclass
class Plan:
    masks: List[MaskSpec] = field(default_factory=list)
    protected: List[WindowInfo] = field(default_factory=list)
    unveiled: List[WindowInfo] = field(default_factory=list)
    visible: Dict[int, List[Rect]] = field(default_factory=dict)
    stale_text: List[int] = field(default_factory=list)

    @property
    def window_count(self) -> int:
        return len(self.protected)

    @property
    def text_count(self) -> int:
        return sum(1 for m in self.masks if m.kind == "text")


def compute_visibility(windows: Sequence[WindowInfo], smart: bool = True) -> Dict[int, List[Rect]]:
    """Visible fragments of every non-own window, given Z-order (topmost first)."""
    occluders: List[Rect] = []
    out: Dict[int, List[Rect]] = {}
    for w in windows:
        if w.own:
            continue
        if w.rect.is_empty():
            out[w.hwnd] = []
            continue
        if smart:
            parts = subtract_many(w.rect, [o for o in occluders if o.intersects(w.rect)])
            parts = [w.rect] if parts is None else drop_slivers(parts)
        else:
            parts = [w.rect]
        out[w.hwnd] = parts
        if w.occludes:
            occluders.append(w.rect)
    return out


def _label_for(w: WindowInfo, cfg: PlanConfig) -> str:
    if cfg.label_mode == "none":
        return ""
    if cfg.label_mode == "app":
        return friendly_app_name(w.process) or cfg.generic_label
    return cfg.generic_label


def build_plan(
    windows: Sequence[WindowInfo],
    cfg: PlanConfig,
    text: Optional[Dict[int, TextBoxes]] = None,
) -> Plan:
    plan = Plan()
    vis = compute_visibility(windows, cfg.smart_occlusion)
    plan.visible = vis
    by_hwnd = {w.hwnd: w for w in windows}
    protected_hwnds = set()

    for w in windows:
        if w.own and w.hwnd not in cfg.forced:
            continue
        forced = w.hwnd in cfg.forced
        if not forced and not cfg.rules.match(w.process, w.title):
            continue
        if w.hwnd in cfg.unveiled:
            plan.unveiled.append(w)
            continue
        parts = vis.get(w.hwnd)
        if parts is None:  # forced own window (test window) - not in visibility map
            parts = [w.rect]
        protected_hwnds.add(w.hwnd)
        if not parts:
            continue  # fully hidden behind other windows: nothing to veil right now
        plan.protected.append(w)
        plan.masks.append(MaskSpec(f"win:{w.hwnd}", "window", tuple(parts), _label_for(w, cfg), w.hwnd))

    for tb in (text or {}).values():
        w = by_hwnd.get(tb.hwnd)
        if w is None or (w.rect.width, w.rect.height) != tuple(tb.size):
            plan.stale_text.append(tb.hwnd)
            continue
        if tb.hwnd in protected_hwnds:
            continue
        parts_w = vis.get(w.hwnd) or ([w.rect] if w.hwnd in cfg.forced else [])
        for i, (box, cat) in enumerate(tb.boxes):
            absolute = box.translated(w.rect.left, w.rect.top)
            parts = [p for p in (absolute.intersect(v) for v in parts_w) if p is not None]
            if parts:
                plan.masks.append(MaskSpec(f"text:{w.hwnd}:{i}", "text", tuple(parts), "", w.hwnd, cat))
    return plan


def ocr_candidates(
    windows: Sequence[WindowInfo],
    plan: Plan,
    max_windows: int = 4,
    min_visible_area: int = 120 * 60,
    include: Iterable[int] = (),
) -> List[WindowInfo]:
    """Windows worth scanning for sensitive text: visible, not already veiled, topmost first."""
    include = set(include)
    veiled = {w.hwnd for w in plan.protected} | {w.hwnd for w in plan.unveiled}
    out: List[WindowInfo] = []
    for w in windows:
        if (w.own and w.hwnd not in include) or w.hwnd in veiled:
            continue
        parts = plan.visible.get(w.hwnd, [w.rect] if w.hwnd in include else [])
        if total_area(parts) < min_visible_area:
            continue
        out.append(w)
        if len(out) >= max_windows:
            break
    return out


def notification_corner(work_area: Rect, scale: float, size: str) -> Rect:
    """Where Windows shows notification toasts: bottom-right of the primary work area."""
    w_dip = 396
    h_dip = {"compact": 176, "standard": 340, "tall": 520}.get(size, 340)
    w = int(round(w_dip * scale))
    h = int(round(h_dip * scale))
    margin = int(round(4 * scale))
    right = work_area.right - margin
    bottom = work_area.bottom - margin
    return Rect(max(work_area.left, right - w), max(work_area.top, bottom - h), right, bottom)
