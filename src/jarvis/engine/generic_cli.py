"""Engine adapter for any registered CLI (Codex, Gemini CLI, Hermes, Goose…).

Uses `config/agents.example.json` for the binary and headless arguments, and
prepends the JARVIS persona to every prompt so behaviour is consistent across
vendors. No new agent loop is introduced.
"""
from __future__ import annotations

import asyncio
import json
from typing import Callable

from ..setup.wizard import agent_config, agents
from ..voice.language import Language
from ..voice.persona import persona_prompt
from .base import AgentEngine, AgentReply, EngineUnavailable


class GenericCLIEngine:
    def __init__(self, agent_id: str, config: dict, settings):
        self.agent_id = agent_id
        self.config = config
        self.settings = settings
        try:
            self.agent = agent_config(agent_id, agents())
        except ValueError as exc:
            raise EngineUnavailable(str(exc)) from exc
        self.binary = str(self.agent["binary"])
        self.headless = list(self.agent.get("headless") or ["{PROMPT}"])

    async def send(
        self, text: str, on_delta: Callable[[str], None] | None = None
    ) -> AgentReply:
        language = Language.parse(
            self.settings.jarvis.get("assistant", {}).get("default_language", "en")
        )
        full_prompt = f"{persona_prompt(language)}\n\nUser request: {text}"
        args = [full_prompt if a == "{PROMPT}" else str(a) for a in self.headless]
        process = await asyncio.create_subprocess_exec(
            self.binary,
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            raise EngineUnavailable(stderr.decode(errors="replace").strip() or f"{self.binary} failed")
        raw = stdout.decode(errors="replace").strip()
        answer = self._extract(raw)
        if on_delta and answer:
            on_delta(answer)
        return AgentReply(text=answer, session_id=None, usage={"engine": self.agent_id})

    @staticmethod
    def _extract(raw: str) -> str:
        try:
            payload = json.loads(raw)
            if isinstance(payload, dict):
                return str(payload.get("result", payload.get("text", raw)))
        except json.JSONDecodeError:
            pass
        return raw

    async def close(self) -> None:
        return None
