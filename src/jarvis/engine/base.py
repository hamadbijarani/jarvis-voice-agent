"""Minimal engine boundary shared by Claude Code and OpenCode adapters."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Protocol


class EngineUnavailable(RuntimeError):
    pass


@dataclass
class ToolCall:
    name: str
    arguments: dict
    event: str = "tool_use"


@dataclass
class AgentReply:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    session_id: str | None = None
    usage: dict = field(default_factory=dict)


class AgentEngine(Protocol):
    async def send(
        self, text: str, on_delta: Callable[[str], None] | None = None
    ) -> AgentReply: ...

    async def close(self) -> None: ...
