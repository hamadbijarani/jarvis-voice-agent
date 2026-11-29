"""Daily routines with quiet hours and a simple idempotent run ledger."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PATH = ROOT / "config" / "routines.example.json"
LEDGER = Path("data/routines.jsonl")


@dataclass
class Routine:
    id: str
    at: time
    prompt: str
    enabled: bool = True


class Scheduler:
    def __init__(self, path: str | Path | None = None, ledger: str | Path | None = None):
        p = Path(path) if path else DEFAULT_PATH
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        self.quiet = data.get("quiet_hours", {})
        self.routines: list[Routine] = []
        for item in data.get("routines", []):
            hour, minute = (int(x) for x in str(item["at"]).split(":")[:2])
            self.routines.append(
                Routine(
                    id=str(item["id"]),
                    at=time(hour, minute),
                    prompt=str(item.get("prompt", "")),
                    enabled=bool(item.get("enabled", True)),
                )
            )
        self.ledger = Path(ledger) if ledger else LEDGER
        self.ledger.parent.mkdir(parents=True, exist_ok=True)

    def in_quiet_hours(self, now: datetime | None = None) -> bool:
        if not self.quiet:
            return False
        now = now or datetime.now()
        start = self.quiet.get("start")
        end = self.quiet.get("end")
        if not start or not end:
            return False
        sh, sm = (int(x) for x in start.split(":")[:2])
        eh, em = (int(x) for x in end.split(":")[:2])
        current = now.time()
        if sh > eh:  # crosses midnight
            return current >= time(sh, sm) or current < time(eh, em)
        return time(sh, sm) <= current < time(eh, em)

    def _already_ran(self, routine_id: str, today: str) -> bool:
        if not self.ledger.exists():
            return False
        for line in self.ledger.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("id") == routine_id and event.get("date") == today:
                return True
        return False

    def mark(self, routine_id: str) -> None:
        event = {"id": routine_id, "date": datetime.now().date().isoformat()}
        with self.ledger.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event) + "\n")

    def due(self, now: datetime | None = None) -> list[Routine]:
        now = now or datetime.now()
        if self.in_quiet_hours(now):
            return []
        today = now.date().isoformat()
        due: list[Routine] = []
        for routine in self.routines:
            if not routine.enabled or self._already_ran(routine.id, today):
                continue
            if now.time() >= routine.at:
                due.append(routine)
        return due
