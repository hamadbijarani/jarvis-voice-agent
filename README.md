# JARVIS — voice-controlled PC agent (English + Urdu)

A local-first, JARVIS-inspired personal assistant. **An existing coding agent is the brain** (Claude Code or OpenCode); this project adds the voice, the persona, the safety gate and the memory around it.

> Scope decision (2026-11-29): **English and Urdu only.** Hindi is explicitly out of scope.

```
mic → wake word → VAD → STT (en | ur) → language router
                                           │
                    Claude Code / OpenCode  ← agent engine (ACP / Agent SDK)
                    + JARVIS persona
                    + policy gate + spoken approvals
                                           │
                 reply → persona formatter → TTS (one identity, en + ur)
```

## What is implemented here

This repository currently contains the **implementation skeleton**: configuration schema, voice layer (VAD / STT routing / TTS routing / persona), pluggable engine adapters, policy engine, spoken approvals, memory store, local bridge and CLI. Optional heavy dependencies are guarded so the tree can be inspected without installing anything.

- [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) — full plan, phases, acceptance criteria
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — component boundaries
- [docs/VOICE.md](docs/VOICE.md) — JARVIS voice design, English/Urdu prompts, STT rules
- [docs/SECURITY.md](docs/SECURITY.md) — permissions, spoken approvals, loopback bridge
- [docs/SETUP.md](docs/SETUP.md) — step-by-step setup (to be executed later)

## Status

| Layer | State |
|---|---|
| Plan & docs | Done |
| Config templates | Done |
| Voice layer (interfaces + routing) | Done (adapters are stubs where a paid/local service is required) |
| Engine adapters (Claude Code, OpenCode ACP) | Scaffolded |
| Safety / policy / approvals | Done |
| Memory (SQLite FTS5) | Done |
| Bridge (loopback HTTP) | Scaffolded |
| CLI | Done |
| Tests | Not written / not run (per request) |

## Important constraints

- **No cloned actor voice.** The voice is designed from a text description ("JARVIS-inspired"), never cloned from Paul Bettany or any movie audio. See [docs/VOICE.md](docs/VOICE.md).
- **No silent destructive actions.** Effectful tools are denied by default; spoken `yes` / `haan` / `jee` approves, `details` reads the exact action.
- **Bridge binds to `127.0.0.1` only.**
- **No Hindi** in language detection, voice profiles or prompts.
