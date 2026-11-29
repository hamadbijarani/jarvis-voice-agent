"""Small stdio MCP client (JSON-RPC, newline-delimited) with a policy gate.

Remote HTTP servers are intentionally not dialled directly from the WebView;
they should be reached through an authenticated proxy or the engine's own MCP
configuration.
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any

from ..safety.policy import Effect, PolicyEngine

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PATH = ROOT / "config" / "mcp-servers.example.json"


class MCPClient:
    def __init__(self, name: str, command: str, args: list[str], env: dict[str, str] | None = None):
        self.name = name
        self.command = command
        self.args = [str(a).replace("~", os.path.expanduser("~")) for a in args]
        self.env = {**os.environ, **(env or {})}
        self._process: asyncio.subprocess.Process | None = None
        self._id = 0

    async def start(self) -> None:
        if self._process:
            return
        self._process = await asyncio.create_subprocess_exec(
            self.command,
            *self.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=self.env,
        )

    async def rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        await self.start()
        if not self._process or not self._process.stdin or not self._process.stdout:
            raise RuntimeError("MCP client unavailable")
        self._id += 1
        call_id = self._id
        message = {"jsonrpc": "2.0", "id": call_id, "method": method, "params": params}
        self._process.stdin.write((json.dumps(message) + "\n").encode("utf-8"))
        await self._process.stdin.drain()
        while True:
            line = await self._process.stdout.readline()
            if not line:
                raise RuntimeError(f"MCP server {self.name} ended")
            try:
                response = json.loads(line)
            except json.JSONDecodeError:
                continue
            if response.get("id") == call_id:
                if "error" in response:
                    raise RuntimeError(f"{self.name}: {response['error']}")
                return response.get("result", {})

    async def list_tools(self) -> list[dict[str, Any]]:
        result = await self.rpc("tools/list", {})
        return list(result.get("tools", []))

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return await self.rpc("tools/call", {"name": name, "arguments": arguments})

    async def close(self) -> None:
        if self._process:
            self._process.terminate()
            await self._process.wait()
            self._process = None


class MCPManager:
    def __init__(self, path: str | Path | None = None, policy: PolicyEngine | None = None):
        p = Path(path) if path else DEFAULT_PATH
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"servers": {}}
        self.servers: dict[str, MCPClient] = {}
        for name, cfg in data.get("servers", {}).items():
            if not cfg.get("enabled", False) or not cfg.get("command"):
                continue
            self.servers[name] = MCPClient(
                name,
                str(cfg["command"]),
                list(cfg.get("args", [])),
                cfg.get("env"),
            )
        self.policy = policy or PolicyEngine()

    async def list_tools(self, server: str) -> list[dict[str, Any]]:
        if server not in self.servers:
            raise ValueError(f"Unknown or disabled MCP server: {server}")
        return await self.servers[server].list_tools()

    async def call(
        self, server: str, tool: str, arguments: dict[str, Any], approved: bool = False
    ) -> dict[str, Any]:
        client = self.servers.get(server)
        if not client:
            raise ValueError(f"Unknown or disabled MCP server: {server}")
        decision = self.policy.decide(tool, json.dumps(arguments))
        if decision.effect is Effect.DENY:
            raise PermissionError(f"Tool {tool} denied by policy")
        if decision.effect is Effect.ASK and not approved:
            raise PermissionError(f"Tool {tool} requires explicit approval")
        return await client.call_tool(tool, arguments)

    async def close_all(self) -> None:
        for client in self.servers.values():
            await client.close()
