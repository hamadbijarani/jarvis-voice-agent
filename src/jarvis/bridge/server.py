"""Minimal loopback HTTP bridge (stdlib only).

Security rules are enforced in code, not by convention:
- bind to 127.0.0.1
- reject Host headers that are not loopback names (DNS-rebinding guard)
- reject non-local origins when an Origin header is present
- no authentication is provided; do not expose remotely
"""
from __future__ import annotations

import asyncio
import json
import urllib.parse
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from ..engine.base import AgentEngine
from ..safety.policy import Decision, Effect, PolicyEngine
from ..voice.language import Language
from ..voice.persona import format_for_voice
from ..voice.tts import TTSRouter


@dataclass
class BridgeApp:
    engine: AgentEngine
    policy: PolicyEngine
    tts: TTSRouter
    config: dict[str, Any]
    audit: Any = None
    autonomy: Any = None
    budget: Any = None

    @property
    def allowed_hosts(self) -> set[str]:
        return set(self.config.get("allowed_hosts", ["localhost", "127.0.0.1", "[::1]"]))

    @property
    def allowed_origins(self) -> set[str]:
        return set(self.config.get("allowed_origins", []))

    def check_request(self, handler: BaseHTTPRequestHandler) -> bool:
        host = (handler.headers.get("Host") or "").split(":")[0].strip("[]")
        if host not in {h.strip("[]") for h in self.allowed_hosts}:
            return False
        origin = handler.headers.get("Origin")
        if origin and origin not in self.allowed_origins:
            return False
        return True

    def record(self, event: str, **fields: Any) -> None:
        if self.audit is None:
            return
        payload = {"event": event, **fields}
        self.audit.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self.audit.flush()

    async def message(self, text: str, language: Language) -> dict[str, Any]:
        decision = self.policy.decide("message", "user-input")
        if decision.effect is Effect.DENY:
            self.record("message_denied", language=language.value)
            return {"error": "Input denied by policy"}
        if self.budget is not None and not self.budget.allow():
            self.record("budget_blocked", language=language.value)
            return {"error": "Daily cost limit reached; switch to local/free mode"}
        reply = await self.engine.send(text)
        spoken = format_for_voice(reply.text, language)
        self.record(
            "message",
            language=language.value,
            input=text,
            tools=[t.name for t in reply.tool_calls],
            session_id=reply.session_id,
        )
        return {
            "text": reply.text,
            "spoken": spoken,
            "language": language.value,
            "requires_approval": any(
                self.policy.decide(t.name, json.dumps(t.arguments)).effect is Effect.ASK
                for t in reply.tool_calls
            ),
            "autonomy_level": self.autonomy.level if self.autonomy is not None else None,
        }

    def speak(self, text: str, language: Language) -> bytes:
        return self.tts.synthesize(format_for_voice(text, language), language).data


def _handler_for(app: BridgeApp):
    class Handler(BaseHTTPRequestHandler):
        server_version = "JARVIS/0.1"

        def _reply(self, status: int, body: bytes, content_type: str = "application/json") -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, payload: dict) -> None:
            self._reply(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"))

        def _body(self) -> dict:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length else b"{}"
            try:
                return json.loads(raw or b"{}")
            except json.JSONDecodeError:
                return {}

        def do_GET(self) -> None:  # noqa: N802
            if not app.check_request(self):
                return self._json(403, {"error": "forbidden"})
            if self.path == "/health":
                return self._json(
                    200,
                    {
                        "ok": True,
                        "languages": ["en", "ur"],
                        "engine": type(app.engine).__name__,
                        "tts": True,
                    },
                )
            return self._json(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if not app.check_request(self):
                return self._json(403, {"error": "forbidden"})
            payload = self._body()
            parsed = urllib.parse.urlparse(self.path)
            try:
                language = Language.parse(str(payload.get("language", "en")))
            except ValueError:
                return self._json(400, {"error": "unsupported language (en, ur only)"})
            if parsed.path == "/message":
                result = asyncio.run(app.message(str(payload.get("text", "")), language))
                return self._json(200, result)
            if parsed.path == "/speak":
                audio = app.speak(str(payload.get("text", "")), language)
                return self._reply(200, audio, "audio/mpeg")
            return self._json(404, {"error": "not found"})

        def log_message(self, fmt: str, *args: Any) -> None:
            app.record("http", request=fmt % args)

    return Handler


def run_bridge(app: BridgeApp, host: str = "127.0.0.1", port: int = 8787) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Bridge must stay on loopback; use an authenticated proxy for remote access")
    server = ThreadingHTTPServer((host, port), _handler_for(app))
    app.record("bridge_start", host=host, port=port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
