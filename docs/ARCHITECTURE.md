# Architecture

## Principle

**The agent engine is not ours.** Claude Code or OpenCode owns the planning, tool loop, MCP servers, sessions and permissions. This repo owns only:

1. voice in / out,
2. persona and reply formatting,
3. a policy gate that the engine cannot bypass,
4. memory and audit,
5. a local bridge that exposes one safe interface to the UI.

## Components

| Module | Responsibility | Does NOT do |
|---|---|---|
| `voice.language` | Detect en vs ur; choose output script; normalize text | Translate (that is the engine's job) |
| `voice.vad` | Energy-based voice activity detection, barge-in signal | Recognize words |
| `voice.stt` | Route audio to the right recognizer; pin Urdu | Decide actions |
| `voice.tts` | Route reply text to the right synthesizer; keep one voice ID | Write persona text |
| `voice.persona` | JARVIS system prompt; strip markdown; length caps; status phrasing | Call tools |
| `engine.base` | `AgentEngine` protocol | Implement a model |
| `engine.claude_code` | Agent SDK / headless adapter | Own permissions |
| `engine.opencode` | ACP stdio adapter | Own permissions |
| `safety.policy` | Ordered `allow` / `ask` / `deny` rules, last match wins | Guess intent |
| `safety.approvals` | Spoken yes / details / deny flow | Grant blanket access |
| `memory.store` | SQLite FTS5 + Markdown facts, three tiers | Vector search |
| `autonomy.controller` | Risk classification, ask-once learning, silent mode, proactive permissions | Override a policy DENY |
| `cost.budget` | Daily spend ledger, free-first routing, hard limit | Silently upgrade to a paid provider |
| `core.Jarvis` | One turn end-to-end: route, engine, policy, approval, memory, voice | Reimplement an agent loop |
| `router` | Fast path / workflow / engine decision | Call tools |
| `workflows.engine` | Deterministic named protocols with risk-labelled steps | Improvise plans |
| `mcp.client` | stdio MCP discovery and policy-gated tool calls | Bypass policy |
| `computer_use.controller` | Delegate pointer/keyboard to MCP with approval | Inject synthetic input unchecked |
| `proactivity.scheduler` | Daily routines, quiet hours, idempotent runs | Interrupt constantly |
| `bridge.server` | Loopback HTTP endpoints, host check, CORS | Expose to LAN |

## Message flow (one turn)

```
1.  wake word / push-to-talk  -> vad.py
2.  audio                     -> stt.py (language router: en | ur)
3.  transcript                -> safety.policy (is this an action request?)
4.  text                      -> engine.*.send()
5.  engine streams events     -> policy.decide() per tool call
6.  ASK                       -> approvals.ask() -> user speaks yes/details/no
7.  final text                -> persona.format_for_voice()
8.  formatted text            -> tts.py (voice ID + language_code)
9.  memory.store.record()     -> audit + facts
```

## Engine boundary

`AgentEngine` is a minimal async protocol:

```python
class AgentEngine(Protocol):
    async def send(self, text: str, on_delta: Callable[[str], None] | None = None) -> AgentReply: ...
    async def close(self) -> None: ...
```

Both adapters must set the engine's own permission discovery to empty (`setting_sources: []` for the Agent SDK) so the policy engine is the only authority. Never rely on a global `bypassPermissions` setting.

## Bridge boundary

- Host: `127.0.0.1` only by default.
- Host header must be `localhost`, `127.0.0.1` or `[::1]` (blocks DNS rebinding).
- WebSocket/HTTP origins limited to local dev origins.
- No authentication is shipped. If remote access is ever needed, put an authenticated reverse proxy in front; do not simply change the bind host.

## Extension points

- New engine: implement `AgentEngine` and add a config entry; no changes to voice or safety.
- New language: add to `voice/language.py` **and** `config/voice.example.json`. Hindi remains excluded.
- New tool: expose through MCP and add a policy rule; do not give the model raw unrestricted shell.
- Computer use: add an accessibility-first MCP server; keep GUI as fallback, never the only channel.
