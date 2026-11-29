"""Pluggable agent engines. The engine is the brain; this project is the voice."""

from .base import AgentEngine, AgentReply, EngineUnavailable, ToolCall
from .claude_code import ClaudeCodeEngine
from .opencode import OpenCodeEngine

__all__ = [
    "AgentEngine",
    "AgentReply",
    "EngineUnavailable",
    "ToolCall",
    "ClaudeCodeEngine",
    "OpenCodeEngine",
]


def build_engine(config: dict, settings) -> AgentEngine:
    provider = config.get("provider", "claude_code")
    if provider == "claude_code":
        return ClaudeCodeEngine(config, settings)
    if provider == "opencode":
        return OpenCodeEngine(config, settings)
    raise EngineUnavailable(f"Unknown engine provider: {provider!r} (use claude_code or opencode)")
