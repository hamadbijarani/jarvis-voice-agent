"""Intent routing: fast path → workflow → agent engine.

Simple commands never touch the model; named protocols run deterministically;
everything else goes to the selected agent CLI.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .voice.language import Language
from .voice.persona import fast_path
from .workflows.engine import Workflow, WorkflowEngine


@dataclass
class Route:
    kind: str  # "fast" | "workflow" | "engine"
    payload: Any = None


class IntentRouter:
    def __init__(self, workflows: WorkflowEngine | None = None, fast_path_enabled: bool = True):
        self.workflows = workflows or WorkflowEngine()
        self.fast_path_enabled = fast_path_enabled

    def route(self, text: str, language: Language) -> Route:
        if self.fast_path_enabled:
            answer = fast_path(text, language)
            if answer:
                return Route("fast", answer)
        workflow: Workflow | None = self.workflows.match(text)
        if workflow:
            return Route("workflow", workflow)
        return Route("engine", text)
