"""Deterministic, inspectable multi-step workflows.

Instead of asking a model to improvise, a workflow fixes the tool order,
arguments and risk. High-risk steps require explicit approval. This is the
practical equivalent of JARVIS's named protocols.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PATH = ROOT / "config" / "workflows.example.json"

Approval = Callable[[str, str], Awaitable[bool]]


@dataclass
class Step:
    tool: str
    arguments: dict[str, Any]
    risk: str = "low"


@dataclass
class Workflow:
    id: str
    phrases: list[str]
    steps: list[Step]


class WorkflowEngine:
    def __init__(self, path: str | Path | None = None):
        p = Path(path) if path else DEFAULT_PATH
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"workflows": []}
        self.workflows: dict[str, Workflow] = {}
        for item in data.get("workflows", []):
            workflow = Workflow(
                id=str(item["id"]),
                phrases=[str(p).lower() for p in item.get("phrases", [])],
                steps=[
                    Step(
                        tool=str(s["tool"]),
                        arguments=dict(s.get("arguments", {})),
                        risk=str(s.get("risk", "low")),
                    )
                    for s in item.get("steps", [])
                ],
            )
            self.workflows[workflow.id] = workflow

    def match(self, text: str) -> Workflow | None:
        lowered = text.lower().strip()
        for workflow in self.workflows.values():
            if any(phrase in lowered for phrase in workflow.phrases):
                return workflow
        return None

    async def run(self, workflow: Workflow, approve: Approval, executor: Any = None) -> str:
        lines = [f"Running protocol {workflow.id}."]
        for step in workflow.steps:
            if step.risk == "high" and not await approve(step.tool, json.dumps(step.arguments)):
                return f"Protocol {workflow.id} aborted at {step.tool}; no changes made."
            detail = ""
            if executor is not None:
                try:
                    result = executor(step.tool, step.arguments)
                    if hasattr(result, "__await__"):
                        result = await result
                    detail = str(result)[:240]
                except Exception as exc:  # noqa: BLE001 - report, do not crash the turn
                    detail = f"failed: {exc}"
            lines.append(f"{step.tool}: {detail or 'ok'}")
        return " ".join(lines)
