"""Decide when to ask, when to act silently, and what to learn.

Safety stays independent of autonomy: a policy DENY is never overridden by a
learned preference or a high autonomy level.
"""
from __future__ import annotations

import json
import time
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from ..voice.language import Language

READ_ACTIONS = {"read", "glob", "grep", "webfetch", "websearch", "listen", "speak"}
MEDIUM_ACTIONS = {"edit", "write", "shell", "bash", "install", "gui_type", "open_app"}
HIGH_ACTIONS = {"delete", "send", "pay", "power", "gui_click", "purchase"}


class Risk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AutonomyController:
    def __init__(self, config: dict[str, Any] | None = None, log_path: str = "data/decisions.jsonl"):
        config = config or {}
        self.level = int(config.get("level", 3))
        self.silent_mode = bool(config.get("silent_mode", True))
        self.ask_once = bool(config.get("ask_once_per_action", True))
        self.learn = bool(config.get("learn_from_corrections", True))
        self.max_questions = int(config.get("max_questions_per_day", 3))
        self.min_confidence = float(config.get("min_confidence", 0.6))
        self.proactive = dict(config.get("proactive", {}))
        self.log_path = Path(config.get("decision_log", log_path)).expanduser()
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.learned: dict[str, int] = {}
        self._questions_today = 0
        self._load()

    def _load(self) -> None:
        if not self.log_path.exists():
            return
        today = datetime.now().date().isoformat()
        with self.log_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                action = str(event.get("action", ""))
                if event.get("type") == "approval" and action:
                    self.learned[action] = self.learned.get(action, 0) + 1
                elif event.get("type") == "correction" and action:
                    self.learned[action] = 0
                if event.get("type") == "asked" and str(event.get("date", "")) == today:
                    self._questions_today += 1

    def _write(self, event: dict[str, Any]) -> None:
        payload = {"ts": time.time(), "date": datetime.now().date().isoformat(), **event}
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def risk(self, action: str) -> Risk:
        action = action.lower()
        if action in HIGH_ACTIONS:
            return Risk.HIGH
        if action in MEDIUM_ACTIONS:
            return Risk.MEDIUM
        return Risk.LOW

    def should_ask(
        self,
        action: str,
        policy_effect: str,
        confidence: float = 1.0,
        language: Language = Language.EN,
    ) -> bool:
        effect = str(policy_effect).lower()
        if effect == "deny":
            return False  # refusal, not a question
        if effect != "ask":
            return False
        risk = self.risk(action)
        if risk is Risk.HIGH:
            return True
        if self.level <= 1:
            return True
        if confidence < self.min_confidence:
            return True
        if self._questions_today >= self.max_questions:
            return False
        if self.ask_once and self.learned.get(action.lower(), 0) >= 1:
            return False
        return True

    def record_ask(self, action: str, language: Language) -> None:
        self._questions_today += 1
        self._write({"type": "asked", "action": action, "language": language.value})

    def learn_approval(self, action: str, resource: str, language: Language) -> None:
        if not self.learn:
            return
        self.learned[action.lower()] = self.learned.get(action.lower(), 0) + 1
        self._write(
            {
                "type": "approval",
                "action": action,
                "resource": resource,
                "language": language.value,
            }
        )

    def learn_correction(self, action: str, correction: str, language: Language) -> None:
        if not self.learn:
            return
        self.learned[action.lower()] = 0
        self._write(
            {
                "type": "correction",
                "action": action,
                "correction": correction,
                "language": language.value,
            }
        )

    def proactive_allowed(self, kind: str) -> bool:
        if not self.proactive.get("enabled", False):
            return False
        if self.level < 3:
            return False
        allowed = self.proactive.get("activities", [])
        return not allowed or kind in allowed
