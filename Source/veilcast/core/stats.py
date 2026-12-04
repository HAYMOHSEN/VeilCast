"""Privacy-friendly activity counters (numbers only - never titles or text)."""
from __future__ import annotations

import datetime as _dt
import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Dict, Optional

from . import paths

log = logging.getLogger(__name__)

KEYS = ("windows_veiled", "text_veiled", "curtain_uses", "shield_sessions", "protected_seconds")


class Stats:
    FILE = "stats.json"

    def __init__(self, folder: Optional[Path] = None, today: Optional[_dt.date] = None):
        self.folder = Path(folder) if folder else paths.data_dir()
        self.path = self.folder / self.FILE
        self._today_fn = (lambda: today) if today else _dt.date.today
        self.day = self._today_fn().isoformat()
        self.today: Dict[str, int] = {k: 0 for k in KEYS}
        self.total: Dict[str, int] = {k: 0 for k in KEYS}
        self._dirty = False
        self.load()

    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(raw, dict):
            return
        for bucket, target in (("today", self.today), ("total", self.total)):
            src = raw.get(bucket, {})
            if isinstance(src, dict):
                for k in KEYS:
                    v = src.get(k)
                    if isinstance(v, int) and not isinstance(v, bool) and 0 <= v < 10**12:
                        target[k] = v
        if raw.get("day") != self.day:
            self.today = {k: 0 for k in KEYS}

    def _roll(self) -> None:
        d = self._today_fn().isoformat()
        if d != self.day:
            self.day = d
            self.today = {k: 0 for k in KEYS}

    def add(self, key: str, n: int = 1) -> None:
        if key not in KEYS or n <= 0:
            return
        self._roll()
        self.today[key] += n
        self.total[key] += n
        self._dirty = True

    def save(self, force: bool = False) -> None:
        if not self._dirty and not force:
            return
        data = json.dumps({"day": self.day, "today": self.today, "total": self.total}, indent=1)
        try:
            fd, tmp = tempfile.mkstemp(prefix=".stats-", dir=str(self.folder))
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(data)
            os.replace(tmp, self.path)
            self._dirty = False
        except OSError as exc:
            log.warning("Saving stats failed: %s", exc)

    def reset(self) -> None:
        self.today = {k: 0 for k in KEYS}
        self.total = {k: 0 for k in KEYS}
        self._dirty = True
        self.save()
