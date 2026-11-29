"""Spoken approvals: a voice interface cannot answer a normal dialog.

Default: describe the concrete action, wait. `yes` / `haan` / `jee` / `bilkul`
approves; `details` / `tafsilaat` reads the exact command; anything else is a
denial and the user's words are fed back to the engine as a correction.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum

from ..voice.language import Language


class Utterance(str, Enum):
    APPROVE = "approve"
    DENY = "deny"
    DETAILS = "details"
    PENDING = "pending"


@dataclass
class ApprovalRequest:
    action: str
    description: str
    exact_command: str = ""
    language: Language = Language.EN
    created_at: float = 0.0

    def __post_init__(self) -> None:
        if not self.created_at:
            self.created_at = time.monotonic()


class SpokenApproval:
    def __init__(self, config: dict | None = None):
        config = config or {}
        self.approve_phrases = [
            p.lower() for p in config.get("approve", ["yes", "haan", "jee", "bilkul"])
        ]
        self.details_phrases = [
            p.lower() for p in config.get("details", ["details", "tafsilaat"])
        ]
        self.timeout = float(config.get("timeout_seconds", 75))

    def prompt(self, request: ApprovalRequest) -> str:
        clean = request.description.strip().rstrip(".")
        if request.language is Language.UR:
            return f"میں {clean} چاہتا ہوں۔ کیا میں آگے بڑھوں؟"
        return f"I want to {clean[0].lower() + clean[1:] if clean else clean}. Shall I proceed, sir?"

    def details(self, request: ApprovalRequest) -> str:
        command = request.exact_command or "(no command was supplied)"
        if request.language is Language.UR:
            return f"عین کمانڈ یہ ہے: {command}۔ دوبارہ اجازت دیں؟"
        return f"The exact command is: {command}. Do I have your approval?"

    def interpret(self, text: str, request: ApprovalRequest) -> Utterance:
        value = text.strip().lower().strip(".,!?؟")
        if time.monotonic() - request.created_at > self.timeout:
            return Utterance.DENY
        if value in self.approve_phrases:
            return Utterance.APPROVE
        if value in self.details_phrases:
            return Utterance.DETAILS
        return Utterance.DENY

    @staticmethod
    def correction(text: str) -> str:
        """Non-approvals become steering instructions for the engine."""
        return f"The user declined and corrected you: {text.strip()}"
