"""Track spend and refuse metered work past the daily limit.

The free-first path records zero-cost turns too, so the ledger is a complete
history of what the assistant did and what it cost.
"""
from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path
from typing import Any


class BudgetGuard:
    def __init__(self, config: dict[str, Any] | None = None):
        config = config or {}
        self.tier = str(config.get("tier", "free-first"))
        self.daily_limit = float(config.get("daily_limit_usd", 0.5))
        self.prefer_local = bool(config.get("prefer_local_models", True))
        self.notice_required = bool(config.get("never_charge_without_notice", True))
        self.cheap_model = str(config.get("cheap_model", "claude-haiku-4-5"))
        self.local_model = str(config.get("local_model", "qwen2.5:7b"))
        self.ledger = Path(config.get("ledger", "data/cost-ledger.jsonl")).expanduser()
        self.ledger.parent.mkdir(parents=True, exist_ok=True)

    def spent_today(self) -> float:
        today = date.today().isoformat()
        total = 0.0
        if not self.ledger.exists():
            return total
        with self.ledger.open("r", encoding="utf-8") as fh:
            for line in fh:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event.get("date") == today:
                    total += float(event.get("cost_usd", 0.0))
        return total

    def allow(self, estimated_cost: float = 0.0) -> bool:
        if self.daily_limit <= 0:
            return True
        return self.spent_today() + max(0.0, estimated_cost) <= self.daily_limit

    def record(self, provider: str, model: str, cost_usd: float = 0.0, tokens: int = 0) -> None:
        event = {
            "ts": time.time(),
            "date": date.today().isoformat(),
            "provider": provider,
            "model": model,
            "cost_usd": float(cost_usd),
            "tokens": int(tokens),
        }
        with self.ledger.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")

    def status(self) -> dict[str, Any]:
        return {
            "tier": self.tier,
            "spent_today_usd": round(self.spent_today(), 4),
            "daily_limit_usd": self.daily_limit,
            "prefer_local": self.prefer_local,
        }
