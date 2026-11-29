"""Ordered allow / ask / deny policy. Last matching rule wins."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from fnmatch import fnmatch
from typing import Any

READ_ACTIONS = {"read", "glob", "grep", "webfetch", "websearch"}
EFFECTFUL_ACTIONS = {
    "edit", "write", "shell", "bash", "delete", "send", "install",
    "pay", "power", "gui_click", "gui_type", "execute",
}


class Effect(str, Enum):
    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


@dataclass
class Rule:
    action: str
    resource: str
    effect: Effect

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Rule":
        return cls(
            action=str(data.get("action", "*")),
            resource=str(data.get("resource", "*")),
            effect=Effect(str(data.get("effect", "deny")).lower()),
        )


@dataclass
class Decision:
    effect: Effect
    matched: Rule | None = None


class PolicyEngine:
    def __init__(self, config: dict[str, Any] | None = None):
        config = config or {}
        default = config.get("default_effect", "deny")
        self.default = Effect(str(default).lower())
        self.workspace_only = bool(config.get("workspace_only", True))
        self.denied_paths = list(config.get("denied_paths", []))
        approvals = config.get("spoken_approval", {})
        self.approve_phrases = [p.lower() for p in approvals.get("approve", ["yes"])]
        self.details_phrases = [p.lower() for p in approvals.get("details", ["details"])]
        self.audit_log = str(config.get("audit_log", "logs/audit.jsonl"))
        self.rules: list[Rule] = [
            # Default deny first; later, more specific rules override it.
            Rule("*", "*", Effect.DENY),
            Rule("message", "*", Effect.ALLOW),
            Rule("read", "*", Effect.ALLOW),
            Rule("glob", "*", Effect.ALLOW),
            Rule("grep", "*", Effect.ALLOW),
            Rule("webfetch", "*", Effect.ALLOW),
            Rule("websearch", "*", Effect.ALLOW),
        ]
        for raw in config.get("rules", []):
            self.rules.append(Rule.from_dict(raw))
        for action in ("shell", "edit", "write"):
            self.rules.append(Rule(action, "*", Effect.ASK))

    def decide(self, action: str, resource: str = "*") -> Decision:
        action = action.lower()
        if self.workspace_only and any(
            fnmatch(resource, pattern) for pattern in self.denied_paths
        ):
            return Decision(Effect.DENY)
        matched = None
        for rule in self.rules:
            if fnmatch(action, rule.action) and fnmatch(resource, rule.resource):
                matched = rule
        if matched is None:
            return Decision(self.default)
        if matched.effect is Effect.ALLOW and action in EFFECTFUL_ACTIONS and resource == "*":
            # An unqualified wildcard allow must never silently grant power.
            return Decision(Effect.ASK, matched)
        return Decision(matched.effect, matched)

    @staticmethod
    def is_effectful(action: str) -> bool:
        return action.lower() in EFFECTFUL_ACTIONS
