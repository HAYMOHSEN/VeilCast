"""Meeting/recording detection and the automatic on/off policy."""
from __future__ import annotations

from typing import Iterable, List, Optional, Sequence

from .rules import RuleItem, app_matches
from .textnorm import normalize


def running_meeting_apps(process_names: Iterable[str], rules: Sequence[RuleItem]) -> List[str]:
    pats = [r.value.lower() for r in rules if r.enabled and r.value.strip()]
    found = set()
    for p in process_names:
        pl = (p or "").lower()
        if any(app_matches(pl, pat) for pat in pats):
            found.add(pl)
    return sorted(found)


def meeting_window_titles(titles: Iterable[str], keywords: Sequence[str]) -> List[str]:
    keys = [" ".join(normalize(k).split()) for k in keywords if k and k.strip()]
    keys = [k for k in keys if len(k) >= 3]
    hits = []
    for t in titles:
        nt = " ".join(normalize(t).split())
        if any(k in nt for k in keys):
            hits.append(t)
    return hits


class AutoArmPolicy:
    """Decides when the shield turns itself on and off around meetings.

    * A meeting app appearing turns the shield on (if ``auto_arm``).
    * If the user turns the shield off during the meeting, VeilCast respects it
      and does not turn it back on until the meeting ends and a new one starts.
    * When the meeting ends, the shield turns off again (if ``auto_disarm``),
      but only if it was VeilCast that turned it on.
    """

    def __init__(self) -> None:
        self.meeting_active = False
        self.armed_by_policy = False
        self.user_overrode = False

    def note_user_toggle(self, shield_on: bool) -> None:
        if self.meeting_active and not shield_on:
            self.user_overrode = True
        if shield_on is False:
            self.armed_by_policy = False

    def update(self, meeting_running: bool, shield_on: bool, auto_arm: bool, auto_disarm: bool) -> Optional[str]:
        action = None
        if meeting_running and not self.meeting_active:
            self.meeting_active = True
            self.user_overrode = False
            if auto_arm and not shield_on:
                self.armed_by_policy = True
                action = "arm"
        elif meeting_running and self.meeting_active:
            if auto_arm and not shield_on and not self.user_overrode and self.armed_by_policy:
                # shield was turned off by something other than the user (e.g. crash recovery)
                action = "arm"
        elif not meeting_running and self.meeting_active:
            self.meeting_active = False
            if auto_disarm and self.armed_by_policy and shield_on:
                action = "disarm"
            self.armed_by_policy = False
            self.user_overrode = False
        return action
