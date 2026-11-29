"""Claude Code engine via the Agent SDK (or headless CLI in a later phase).

The SDK runs the real Claude Code binary in a process we operate, so skills,
MCP servers, memory and permissions are the ones the user already configured.
We deliberately set `setting_sources: []` so our own policy gate is the only
authority; a global bypassPermissions cannot override it.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
from typing import Callable

from ..config import env
from ..voice.language import Language
from ..voice.persona import persona_prompt
from .base import AgentEngine, AgentReply, EngineUnavailable, ToolCall


class ClaudeCodeEngine:
    def __init__(self, config: dict, settings):
        self.config = config
        self.settings = settings
        self.mode = config.get("mode", "headless")
        self.session_id: str | None = None
        self._sdk = None

    def _options(self, language: Language):
        try:
            from claude_agent_sdk import ClaudeAgentOptions  # type: ignore
        except ImportError as exc:  # pragma: no cover - optional extra
            raise EngineUnavailable(
                "Install the [engine] extra to use the Claude Agent SDK"
            ) from exc
        return ClaudeAgentOptions(
            system_prompt=persona_prompt(language),
            setting_sources=[],  # our policy gate is the only authority
            permission_mode=self.config.get("permission_mode", "default"),
            allowed_tools=list(self.config.get("allowed_tools", [])),
            model=self.config.get("model", "claude-sonnet-4-5"),
            resume=self.session_id if self.config.get("resume_last_session") else None,
        )

    async def send(
        self, text: str, on_delta: Callable[[str], None] | None = None
    ) -> AgentReply:
        if self.mode == "claude_p":
            return await asyncio.to_thread(self._send_cli, text, on_delta)
        try:
            from claude_agent_sdk import query  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise EngineUnavailable("Install the [engine] extra") from exc

        language = Language.parse(self.settings.jarvis.get("assistant", {}).get("default_language", "en"))
        reply = AgentReply(text="")
        async for message in query(prompt=text, options=self._options(language)):
            kind = type(message).__name__
            if kind == "AssistantMessage":
                for block in getattr(message, "content", []) or []:
                    block_kind = type(block).__name__
                    if block_kind == "TextBlock" and getattr(block, "text", None):
                        reply.text += block.text
                        if on_delta:
                            on_delta(block.text)
                    elif block_kind == "ToolUseBlock":
                        reply.tool_calls.append(
                            ToolCall(
                                name=getattr(block, "name", "unknown"),
                                arguments=dict(getattr(block, "input", {}) or {}),
                            )
                        )
            elif kind == "ResultMessage":
                reply.session_id = getattr(message, "session_id", None) or reply.session_id
                reply.usage = getattr(message, "usage", {}) or {}
        return reply

    def _send_cli(
        self, text: str, on_delta: Callable[[str], None] | None = None
    ) -> AgentReply:
        """Fallback transport for other languages / hook mode (synchronous)."""
        cmd = [
            "claude", "-p", text,
            "--output-format", "json",
            "--permission-mode", str(self.config.get("permission_mode", "default")),
        ]
        if self.session_id and self.config.get("resume_last_session"):
            cmd += ["--resume", self.session_id]
        completed = subprocess.run(
            cmd, capture_output=True, text=True, check=False, timeout=600
        )
        if completed.returncode != 0:
            raise EngineUnavailable(completed.stderr.strip() or "claude CLI failed")
        payload = json.loads(completed.stdout)
        answer = str(payload.get("result", ""))
        if on_delta:
            on_delta(answer)
        self.session_id = payload.get("session_id", self.session_id)
        return AgentReply(text=answer, session_id=self.session_id, usage=payload.get("usage", {}))

    async def close(self) -> None:
        self._sdk = None
