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
| Engine adapters (Claude Code, OpenCode ACP, generic CLI for Codex/Gemini/Hermes/Goose) | Done |
| Safety / policy / approvals | Done |
| Autonomy / behaviour learning | Scaffolded (Phase 5.5) |
| Cost guard / free-first routing | Scaffolded (Phase 5.5) |
| Desktop app (Tauri 2 + React/TS) | Scaffolded (Phase 5.6, not built) |
| Memory (SQLite FTS5) | Done |
| Orchestration core (`core.py`) | Done |
| Workflows / protocols | Done |
| MCP client + computer-use control | Done (server install still external) |
| Audio I/O + wake word | Done (optional dependencies) |
| Scheduler / routines | Done |
| Bridge (loopback HTTP) | Done (`/message`, `/speak`, `/voice`, `/routines`) |
| CLI | Done (`status`, `turn`, `voice`, `setup`, `doctor`, `workflow`, `routine`, `run`) |
| Tests | Not written / not run (per request) |

## Quick start

See [`docs/USAGE.md`](docs/USAGE.md) for the full build, first-run login, CLI reference, desktop build prerequisites and troubleshooting. On this machine: `source .venv/bin/activate && jarvis status && jarvis run`.

## Desktop app

A **Tauri 2** desktop shell for Windows, macOS and Linux lives in [`desktop/`](desktop/README.md). It provides provider-neutral first-run login (**any** registered agent CLI: Claude Code, OpenCode, Codex, Gemini CLI, Hermes, Goose…), an AI setup wizard that streams a plan from the selected agent, and a chat/voice window that talks to the loopback bridge. Pointer/keyboard control is delegated to an MCP server (`open-computer-use` by default, Microsoft Hybrid Computer Use optional) — see [`docs/DESKTOP_APP.md`](docs/DESKTOP_APP.md).

## Core requirements (non-negotiable)

- **Minimal user interaction:** the assistant learns behaviour from a decision log, approves routine low/medium-risk actions once and then acts silently, asks only for high-risk or ambiguous cases, and can work proactively (`silent_mode`, autonomy level 3). See [docs/AUTONOMY.md](docs/AUTONOMY.md).
- **Minimum or zero cost:** the default `free-first` tier uses local Whisper, free `edge-tts`/Kokoro voices and interactive hook mode — no API key and no spend. ElevenLabs and headless metered runs are opt-in upgrades with a hard daily budget guard.

## Important constraints

- **No cloned actor voice.** The voice is designed from a text description ("JARVIS-inspired"), never cloned from Paul Bettany or any movie audio. See [docs/VOICE.md](docs/VOICE.md).
- **No silent destructive actions.** Effectful tools are denied by default; spoken `yes` / `haan` / `jee` approves, `details` reads the exact action.
- **Bridge binds to `127.0.0.1` only.**
- **No Hindi** in language detection, voice profiles or prompts.
