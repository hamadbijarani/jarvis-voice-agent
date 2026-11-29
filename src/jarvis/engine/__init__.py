"""Pluggable agent engines. The engine is the brain; this project is the voice."""

from .base import AgentEngine, AgentReply, EngineUnavailable, ToolCall
from .claude_code import ClaudeCodeEngine
from .generic_cli import GenericCLIEngine
from .opencode import OpenCodeEngine

__all__ = [
    "AgentEngine",
    "AgentReply",
    "EngineUnavailable",
    "ToolCall",
    "ClaudeCodeEngine",
    "OpenCodeEngine",
    "GenericCLIEngine",
    "build_engine",
]


def build_engine(config: dict, settings) -> AgentEngine:
    provider = str(config.get("provider") or config.get("agent") or "claude_code")
    if provider == "claude_code":
        return ClaudeCodeEngine(config, settings)
    if provider == "opencode":
        return OpenCodeEngine(config, settings)
    # Codex, Gemini CLI, Hermes, Goose or any user-added CLI.
    return GenericCLIEngine(provider, config, settings)
