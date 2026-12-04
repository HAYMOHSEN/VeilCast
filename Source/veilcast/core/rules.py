"""Which windows get a veil: app (program file) rules and window-title rules."""
from __future__ import annotations

import fnmatch
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .textnorm import normalize


@dataclass
class RuleItem:
    value: str
    enabled: bool = True

    def to_dict(self) -> dict:
        return {"value": self.value, "enabled": bool(self.enabled)}


def clean_app_value(value: str) -> str:
    """Normalise what a user types into a program-file rule ("WhatsApp" -> "whatsapp.exe")."""
    v = (value or "").strip().strip('"').strip()
    v = v.replace("/", "\\").rsplit("\\", 1)[-1].lower()
    if not v:
        return ""
    if "*" not in v and "?" not in v and not v.endswith(".exe"):
        v += ".exe"
    return v


def clean_title_value(value: str) -> str:
    return " ".join((value or "").split())


def app_matches(process: str, pattern: str) -> bool:
    proc = (process or "").lower()
    pat = (pattern or "").lower()
    if not proc or not pat:
        return False
    if "*" in pat or "?" in pat:
        return fnmatch.fnmatchcase(proc, pat)
    return proc == pat


class RuleSet:
    """Pre-normalised rules for fast matching on every tracking tick."""

    def __init__(self, app_rules: Iterable[RuleItem], title_rules: Iterable[RuleItem]):
        self.apps: List[str] = [r.value.lower() for r in app_rules if r.enabled and r.value.strip()]
        self.titles: List[Tuple[str, str]] = []
        for r in title_rules:
            if r.enabled and r.value.strip():
                n = " ".join(normalize(r.value).split())
                if len(n) >= 2:
                    self.titles.append((r.value, n))
        self._title_cache: Dict[str, Optional[str]] = {}

    def is_empty(self) -> bool:
        return not self.apps and not self.titles

    def match(self, process: str, title: str) -> Optional[str]:
        """Return a short reason ("app" or "title") when the window must be veiled."""
        for pat in self.apps:
            if app_matches(process, pat):
                return "app"
        if title and self.titles:
            if title in self._title_cache:
                return self._title_cache[title]
            nt = " ".join(normalize(title).split())
            res = "title" if any(k in nt for _, k in self.titles) else None
            if len(self._title_cache) > 2048:
                self._title_cache.clear()
            self._title_cache[title] = res
            return res
        return None


def friendly_app_name(process: str) -> str:
    name = (process or "").rsplit("\\", 1)[-1]
    if name.lower().endswith(".exe"):
        name = name[:-4]
    if not name:
        return ""
    return name[:1].upper() + name[1:]


# Presets offered in onboarding and on the Protection page. Program-file names
# appear only inside the app (never in Store text or screenshots).
PRESETS: Dict[str, Dict[str, Sequence[str]]] = {
    "chat": {
        "apps": ("whatsapp.exe", "whatsapp.root.exe", "telegram.exe", "signal.exe", "slack.exe", "viber.exe", "line.exe"),
        "titles": ("WhatsApp", "Telegram", "Messenger", "واتساب", "تيليجرام"),
    },
    "mail": {
        "apps": ("outlook.exe", "olk.exe", "hxoutlook.exe", "thunderbird.exe", "mailbird.exe"),
        "titles": ("Gmail", "Inbox", "Outlook", "البريد الوارد", "صندوق الوارد"),
    },
    "passwords": {
        "apps": ("keepass.exe", "keepassxc.exe", "1password.exe", "bitwarden.exe", "dashlane.exe", "nordpass.exe"),
        "titles": ("Password", "Vault", "كلمة المرور", "كلمات المرور"),
    },
    "finance": {
        "apps": (),
        "titles": ("Online Banking", "Bank", "Payroll", "Salary", "Invoice", "بنك", "مصرف", "رواتب", "الراتب", "كشف حساب"),
    },
}

DEFAULT_PRESETS = ("chat", "mail", "passwords", "finance")


def preset_rules(preset_ids: Iterable[str]) -> Tuple[List[RuleItem], List[RuleItem]]:
    apps: List[RuleItem] = []
    titles: List[RuleItem] = []
    for pid in preset_ids:
        p = PRESETS.get(pid)
        if not p:
            continue
        for a in p["apps"]:
            if a not in [r.value for r in apps]:
                apps.append(RuleItem(a))
        for t in p["titles"]:
            if t not in [r.value for r in titles]:
                titles.append(RuleItem(t))
    return apps, titles


DEFAULT_MEETING_APPS = (
    "zoom.exe",
    "ms-teams.exe",
    "teams.exe",
    "webex.exe",
    "ciscocollabhost.exe",
    "atmgr.exe",
    "g2mcomm.exe",
    "obs64.exe",
)
DEFAULT_MEETING_TITLES = ("Zoom Meeting", "Meet –", "Meet -", "Webex Meeting")
