"""Loopback HTTP bridge (stdlib only).

Security rules are enforced in code:
- bind to 127.0.0.1
- reject Host headers that are not loopback names (DNS-rebinding guard)
- reject non-local origins when an Origin header is present
- no authentication is provided; do not expose remotely

All real work is delegated to `Jarvis` in `core.py`.
"""
from __future__ import annotations

import asyncio
import json
import urllib.parse
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from ..voice.language import Language


@dataclass
class BridgeApp:
    core: Any
    config: dict[str, Any]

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
        self.core.audit("bridge_" + event, **fields)

    async def message(self, text: str, language: Language) -> dict[str, Any]:
        return (await self.core.handle_text(text, language)).as_dict()

    def speak(self, text: str, language: Language) -> bytes:
        return self.core.speak(text, language)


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

        def _language(self, payload: dict) -> Language:
            try:
                return Language.parse(str(payload.get("language", "en")))
            except ValueError as exc:
                raise ValueError("unsupported language (en, ur only)") from exc

        def do_GET(self) -> None:  # noqa: N802
            if not app.check_request(self):
                return self._json(403, {"error": "forbidden"})
            if self.path == "/health":
                return self._json(
                    200,
                    {
                        "ok": True,
                        "languages": ["en", "ur"],
                        "engine": type(app.core.engine).__name__,
                        "autonomy_level": app.core.autonomy.level,
                        "cost": app.core.budget.status(),
                    },
                )
            return self._json(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if not app.check_request(self):
                return self._json(403, {"error": "forbidden"})
            payload = self._body()
            parsed = urllib.parse.urlparse(self.path)
            try:
                language = self._language(payload)
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            if parsed.path == "/message":
                result = asyncio.run(app.message(str(payload.get("text", "")), language))
                return self._json(200, result)
            if parsed.path == "/speak":
                audio = app.speak(str(payload.get("text", "")), language)
                return self._reply(200, audio, "audio/mpeg")
            if parsed.path == "/voice":
                result = asyncio.run(app.core.handle_voice_once(language))
                return self._json(200, result.as_dict())
            if parsed.path == "/routines":
                results = asyncio.run(app.core.run_due_routines())
                return self._json(200, [r.as_dict() for r in results])
            return self._json(404, {"error": "not found"})

        def log_message(self, fmt: str, *args: Any) -> None:
            app.record("http", request=fmt % args)

    return Handler


def run_bridge(app: BridgeApp, host: str = "127.0.0.1", port: int = 8787) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Bridge must stay on loopback; use an authenticated proxy for remote access")
    server = ThreadingHTTPServer((host, port), _handler_for(app))
    app.record("start", host=host, port=port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
