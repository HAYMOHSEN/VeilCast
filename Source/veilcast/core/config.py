"""Settings model with strict validation and crash-safe storage.

* Every field is validated and coerced on load; a bad value falls back to its
  default instead of breaking the app.
* Saves are atomic (write a temp file, fsync, then rename) so a power cut can
  never leave a half-written file.
* The previous good file is kept as ``settings.json.bak``. If the main file is
  unreadable, the backup is used; if both are bad, the broken file is kept as
  ``settings.corrupt-<time>.json`` for diagnosis and defaults are used.
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
import time
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import paths
from .rules import (
    DEFAULT_MEETING_APPS,
    DEFAULT_MEETING_TITLES,
    DEFAULT_PRESETS,
    RuleItem,
    clean_app_value,
    clean_title_value,
    preset_rules,
)

log = logging.getLogger(__name__)

SCHEMA_VERSION = 1
MAX_LIST_ITEMS = 300
MAX_TEXT = 200

SCAN_SPEEDS = {"fast": 1.0, "balanced": 2.0, "light": 4.0}
CORNER_SIZES = ("compact", "standard", "tall")
VEIL_STYLES = ("graphite", "midnight", "stripes", "brand")
LABEL_MODES = ("generic", "app", "none")
THEMES = ("system", "light", "dark")
LANGUAGES = ("auto", "en", "ar")


def _default_app_rules() -> List[Dict[str, Any]]:
    apps, _ = preset_rules(DEFAULT_PRESETS)
    return [r.to_dict() for r in apps]


def _default_title_rules() -> List[Dict[str, Any]]:
    _, titles = preset_rules(DEFAULT_PRESETS)
    return [r.to_dict() for r in titles]


@dataclass
class Settings:
    schema_version: int = SCHEMA_VERSION
    # general
    language: str = "auto"
    theme: str = "system"
    onboarding_done: bool = False
    close_to_tray: bool = True
    tray_hint_shown: bool = False
    start_minimized: bool = True
    # protection rules
    app_rules: List[Dict[str, Any]] = field(default_factory=_default_app_rules)
    title_rules: List[Dict[str, Any]] = field(default_factory=_default_title_rules)
    smart_occlusion: bool = True
    block_notification_corner: bool = True
    notification_corner_size: str = "standard"
    # sensitive text
    text_scan_enabled: bool = False
    text_scan_speed: str = "balanced"
    detect_iban: bool = True
    detect_cards: bool = True
    detect_emails: bool = True
    detect_phones: bool = True
    detect_secrets: bool = True
    custom_words: List[str] = field(default_factory=lambda: ["Confidential", "سري للغاية"])
    ignore_values: List[str] = field(default_factory=list)
    # automation
    auto_arm: bool = True
    auto_disarm: bool = True
    meeting_apps: List[Dict[str, Any]] = field(
        default_factory=lambda: [RuleItem(a).to_dict() for a in DEFAULT_MEETING_APPS]
    )
    meeting_titles: List[str] = field(default_factory=lambda: list(DEFAULT_MEETING_TITLES))
    hotkey_shield: str = "Ctrl+Alt+Shift+V"
    hotkey_curtain: str = "Ctrl+Alt+Shift+B"
    # appearance
    veil_style: str = "graphite"
    veil_label_mode: str = "generic"
    veil_label_text: str = ""
    curtain_message: str = ""
    curtain_show_clock: bool = True
    hide_from_capture: bool = True
    show_hud_on_arm: bool = True
    hud_pos: Optional[List[int]] = None

    # ------------------------------------------------------------------ helpers
    def app_rule_items(self) -> List[RuleItem]:
        return [RuleItem(d["value"], d["enabled"]) for d in self.app_rules]

    def title_rule_items(self) -> List[RuleItem]:
        return [RuleItem(d["value"], d["enabled"]) for d in self.title_rules]

    def meeting_app_items(self) -> List[RuleItem]:
        return [RuleItem(d["value"], d["enabled"]) for d in self.meeting_apps]

    def scan_interval(self) -> float:
        return SCAN_SPEEDS.get(self.text_scan_speed, 2.0)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: Any) -> Tuple["Settings", List[str]]:
        """Build validated settings; returns (settings, list of fields that were repaired)."""
        repaired: List[str] = []
        base = cls()
        if not isinstance(raw, dict):
            return base, ["<root>"]
        values: Dict[str, Any] = {}
        for f in fields(cls):
            if f.name not in raw:
                continue
            default = getattr(base, f.name)
            ok, val = _validate(f.name, raw[f.name], default)
            if ok:
                values[f.name] = val
            else:
                repaired.append(f.name)
        s = cls(**{**{f.name: getattr(base, f.name) for f in fields(cls)}, **values})
        s.schema_version = SCHEMA_VERSION
        return s, repaired


def _as_bool(v: Any) -> Tuple[bool, bool]:
    if isinstance(v, bool):
        return True, v
    if isinstance(v, int) and v in (0, 1):
        return True, bool(v)
    return False, False


def _clean_str(v: Any, limit: int = MAX_TEXT) -> Optional[str]:
    if not isinstance(v, str):
        return None
    v = "".join(ch for ch in v if ch.isprintable())
    return v.strip()[:limit]


def _rule_list(v: Any, cleaner) -> Optional[List[Dict[str, Any]]]:
    if not isinstance(v, list):
        return None
    out, seen = [], set()
    for item in v[: MAX_LIST_ITEMS * 2]:
        if isinstance(item, str):
            value, enabled = item, True
        elif isinstance(item, dict):
            value, enabled = item.get("value"), item.get("enabled", True)
        else:
            continue
        value = _clean_str(value)
        if not value:
            continue
        value = cleaner(value)
        ok, enabled = _as_bool(enabled)
        if not value or value.lower() in seen:
            continue
        seen.add(value.lower())
        out.append({"value": value, "enabled": enabled if ok else True})
        if len(out) >= MAX_LIST_ITEMS:
            break
    return out


def _str_list(v: Any) -> Optional[List[str]]:
    if not isinstance(v, list):
        return None
    out, seen = [], set()
    for item in v[: MAX_LIST_ITEMS * 2]:
        s = _clean_str(item)
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
        if len(out) >= MAX_LIST_ITEMS:
            break
    return out


_ENUMS = {
    "language": LANGUAGES,
    "theme": THEMES,
    "notification_corner_size": CORNER_SIZES,
    "text_scan_speed": tuple(SCAN_SPEEDS),
    "veil_style": VEIL_STYLES,
    "veil_label_mode": LABEL_MODES,
}


def _validate(name: str, value: Any, default: Any) -> Tuple[bool, Any]:
    if name == "schema_version":
        return (True, SCHEMA_VERSION) if isinstance(value, int) else (False, None)
    if name in _ENUMS:
        return (True, value) if value in _ENUMS[name] else (False, None)
    if isinstance(default, bool):
        return _as_bool(value)
    if name in ("app_rules", "meeting_apps"):
        r = _rule_list(value, clean_app_value)
        return (r is not None, r)
    if name == "title_rules":
        r = _rule_list(value, clean_title_value)
        return (r is not None, r)
    if name in ("custom_words", "ignore_values", "meeting_titles"):
        r = _str_list(value)
        return (r is not None, r)
    if name in ("hotkey_shield", "hotkey_curtain"):
        from .hotkeys import parse_hotkey

        s = _clean_str(value, 60)
        if s is None:
            return False, None
        if s == "":
            return True, ""
        try:
            parse_hotkey(s)
            return True, s
        except ValueError:
            return False, None
    if name in ("veil_label_text", "curtain_message"):
        s = _clean_str(value, 80)
        return (s is not None, s)
    if name == "hud_pos":
        if value is None:
            return True, None
        if (
            isinstance(value, list)
            and len(value) == 2
            and all(isinstance(x, int) and not isinstance(x, bool) and -100000 < x < 100000 for x in value)
        ):
            return True, list(value)
        return False, None
    return False, None


def _atomic_write(target: Path, data: bytes) -> None:
    fd, name = tempfile.mkstemp(prefix=".veilcast-", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)


class SettingsStore:
    """Loads and saves :class:`Settings` with backup and corruption recovery."""

    FILE = "settings.json"

    def __init__(self, folder: Optional[Path] = None):
        self.folder = Path(folder) if folder else paths.data_dir()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / self.FILE
        self.backup = self.folder / (self.FILE + ".bak")
        self.last_status = "new"
        self.last_repaired: List[str] = []

    def _read(self, p: Path) -> Optional[Settings]:
        try:
            if not p.exists() or p.stat().st_size > 2_000_000:
                return None
            raw = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError) as exc:
            log.warning("Could not read %s: %s", p.name, exc)
            return None
        s, repaired = Settings.from_dict(raw)
        if "<root>" in repaired:
            return None
        self.last_repaired = repaired
        return s

    def load(self) -> Settings:
        if not self.path.exists() and not self.backup.exists():
            self.last_status = "new"
            return Settings()
        s = self._read(self.path)
        if s is not None:
            self.last_status = "repaired" if self.last_repaired else "ok"
            return s
        s = self._read(self.backup)
        if self.path.exists():
            stamp = time.strftime("%Y%m%d-%H%M%S")
            try:
                shutil.move(str(self.path), str(self.folder / f"settings.corrupt-{stamp}.json"))
            except OSError:
                pass
        if s is not None:
            self.last_status = "recovered"
            self.save(s)
            return s
        self.last_status = "reset"
        return Settings()

    def save(self, settings: Settings) -> bool:
        data = json.dumps(settings.to_dict(), ensure_ascii=False, indent=2)
        try:
            if self.path.exists() and self._read(self.path) is not None:
                _atomic_write(self.backup, self.path.read_bytes())
            _atomic_write(self.path, data.encode("utf-8"))
            return True
        except OSError as exc:
            log.error("Saving settings failed: %s", exc)
            return False

    # export / import --------------------------------------------------------
    @staticmethod
    def export_to(settings: Settings, target: Path) -> None:
        d = settings.to_dict()
        d.pop("hud_pos", None)
        d.pop("tray_hint_shown", None)
        d["exported_by"] = "VeilCast"
        _atomic_write(Path(target), json.dumps(d, ensure_ascii=False, indent=2).encode("utf-8"))

    @staticmethod
    def import_from(source: Path) -> Tuple[Settings, List[str]]:
        p = Path(source)
        if p.stat().st_size > 2_000_000:
            raise ValueError("file too large")
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except RecursionError as exc:
            raise ValueError("settings file is nested too deeply") from exc
        if not isinstance(raw, dict):
            raise ValueError("not a VeilCast settings file")
        known = {f.name for f in fields(Settings)}
        if not (known & set(raw)):
            raise ValueError("not a VeilCast settings file")
        return Settings.from_dict(raw)
