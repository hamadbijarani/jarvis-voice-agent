"""OpenCode engine over ACP (Agent Client Protocol) stdio.

ACP is the harness boundary: the client owns the UI and permission dialogs,
the agent owns the LLM loop, and MCP servers sit underneath the agent.
This adapter implements only the three methods we need: initialize,
session/new and session/prompt.
"""
from __future__ import annotations

import asyncio
import json
from typing import Callable

from .base import AgentEngine, AgentReply, EngineUnavailable


class AcpClient:
    def __init__(self, command: list[str], cwd: str | None = None):
        self.command = command
        self.cwd = cwd
        self._proc: asyncio.subprocess.Process | None = None
        self._next_id = 1
        self.session_id: str | None = None

    async def start(self) -> None:
        if self._proc:
            return
        self._proc = await asyncio.create_subprocess_exec(
            *self.command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=self.cwd,
        )
        await self.rpc("initialize", {"protocolVersion": 1})

    async def rpc(self, method: str, params: dict) -> dict:
        if not self._proc or not self._proc.stdin or not self._proc.stdout:
            raise EngineUnavailable("ACP client is not started")
        call_id = self._next_id
        self._next_id += 1
        message = {"jsonrpc": "2.0", "id": call_id, "method": method, "params": params}
        self._proc.stdin.write((json.dumps(message) + "\n").encode("utf-8"))
        await self._proc.stdin.drain()
        while True:
            line = await self._proc.stdout.readline()
            if not line:
                stderr = await self._proc.stderr.read() if self._proc.stderr else b""
                raise EngineUnavailable(f"ACP process ended: {stderr.decode(errors='replace')}")
            try:
                response = json.loads(line)
            except json.JSONDecodeError:
                continue  # ignore non-JSON log lines
            if response.get("id") == call_id:
                if "error" in response:
                    raise EngineUnavailable(f"ACP {method} failed: {response['error']}")
                return response.get("result", {})

    async def close(self) -> None:
        if self._proc:
            self._proc.terminate()
            await self._proc.wait()
            self._proc = None


class OpenCodeEngine:
    def __init__(self, config: dict, settings):
        self.config = config
        self.settings = settings
        self.command = list(config.get("acp_command", ["opencode", "acp"]))
        self.client = AcpClient(self.command)

    async def send(
        self, text: str, on_delta: Callable[[str], None] | None = None
    ) -> AgentReply:
        await self.client.start()
        if not self.client.session_id:
            result = await self.client.rpc("session/new", {"cwd": None, "mcpServers": []})
            self.client.session_id = result.get("sessionId")
        result = await self.client.rpc(
            "session/prompt",
            {"sessionId": self.client.session_id, "prompt": [{"type": "text", "text": text}]},
        )
        chunks: list[str] = []
        for item in result.get("updates", []) or []:
            if isinstance(item, dict) and item.get("type") == "text":
                chunks.append(str(item.get("text", "")))
        answer = "".join(chunks) or str(result.get("text", ""))
        if on_delta and answer:
            on_delta(answer)
        return AgentReply(text=answer, session_id=self.client.session_id)

    async def close(self) -> None:
        await self.client.close()
