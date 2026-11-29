"""Accessibility-first screen/pointer/keyboard control via MCP.

The default server is `open-computer-use`; Microsoft Hybrid Computer Use can be
used instead by mapping `observe`→`AX` and `act`→`GUI`. Every input action is
high risk and must be approved before it is sent.
"""
from __future__ import annotations

from typing import Any

from ..mcp.client import MCPManager


class ComputerUse:
    def __init__(self, manager: MCPManager, server: str = "computer-use"):
        self.manager = manager
        self.server = server

    async def observe(self, app: str | None = None) -> dict[str, Any]:
        tool = "get_app_state" if app else "list_apps"
        args = {"app": app} if app else {}
        return await self.manager.call(self.server, tool, args)

    async def act(self, tool: str, arguments: dict[str, Any], approved: bool = False) -> dict[str, Any]:
        if tool not in {"click", "type_text", "press_key", "scroll", "drag", "set_value"}:
            raise ValueError(f"Unsupported computer-use action: {tool}")
        return await self.manager.call(self.server, tool, arguments, approved=approved)
