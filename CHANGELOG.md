# Changelog

This file records **every change requested from this point onward**. Do not rewrite history here: add a new dated entry at the top of `Unreleased` (or bump a version section) each time a change is made.

Format used for each entry:

```markdown
### YYYY-MM-DD — short title
- **Requested:** what the user asked for
- **Changed:** files/modules touched
- **Notes:** decisions, caveats, follow-ups
```

---

## [Unreleased]

### 2026-11-29 — Autonomy and zero-cost requirements added
- **Requested:** keep everything working with minimal user interaction (learn user behaviour and decide accordingly) and with minimum or zero cost/money.
- **Changed:**
  - `docs/AUTONOMY.md` — new: autonomy levels 0–4, ask-once learning, silent mode, decision rules, cost tiers, budget guard, acceptance criteria.
  - `config/jarvis.example.json` — added `autonomy` (level 3, silent mode, learning, decision log, proactive) and `cost` (free-first, $0.50 daily limit, local-first, ledger); engine default switched to `hook` mode with a cheap model.
  - `config/voice.example.json` — added `tts.mode = "free-first"`, free provider map (`kokoro` en / `edge-tts` ur) and edge voice IDs; ElevenLabs remains premium opt-in.
  - `src/jarvis/autonomy/controller.py` — new: risk classification, ask-once learning from `decisions.jsonl`, corrections reset learning, question cap, proactive permission.
  - `src/jarvis/cost/budget.py` — new: daily spend ledger, hard limit, free-first routing/status.
  - `src/jarvis/voice/tts.py` — added `EdgeTTS` (free, no key) and two-tier `TTSRouter`; premium is fallback only.
  - `src/jarvis/config.py`, `src/jarvis/cli.py`, `src/jarvis/bridge/server.py` — expose autonomy/cost, enforce budget before a turn, report status.
  - `README.md`, `docs/ARCHITECTURE.md`, `docs/VOICE.md`, `docs/SETUP.md`, `IMPLEMENTATION_PLAN.md` — updated with the two requirements, new Phase 5.5 and acceptance criteria.
- **Notes:**
  - Free tier trades exact JARVIS voice identity for zero spend; premium tier is opt-in and never automatic.
  - Safety is independent of autonomy: a policy DENY is never overridden by learning or a high level.
  - No installs, builds or tests were run.

### 2026-11-29 — Initial project skeleton, plan and private repository setup
- **Requested:** create a complete implementation plan for a JARVIS-style PC agent (Claude Code / OpenCode brain, voice layer in English + Urdu, JARVIS-inspired voice), then begin implementation; subsequently add a changelog and create a private GitHub repository.
- **Changed:**
  - `IMPLEMENTATION_PLAN.md` — fixed decisions, 6 phases, acceptance criteria, risks and billing note.
  - `README.md`, `docs/ARCHITECTURE.md`, `docs/VOICE.md`, `docs/SECURITY.md`, `docs/SETUP.md`.
  - `config/jarvis.example.json`, `config/voice.example.json`, `config/opencode.example.jsonc`, `config/.env.example`.
  - `src/jarvis/` — config, CLI, voice (language / VAD / STT / TTS / persona), engine adapters (Claude Code Agent SDK, OpenCode ACP), safety (policy, spoken approvals), memory (SQLite FTS5), loopback bridge.
  - `pyproject.toml`, `tests/README.md`, `data/.gitkeep`, `logs/.gitkeep`, `.gitignore`.
  - `CHANGELOG.md` — created with this convention.
- **Notes:**
  - Scope is **English and Urdu only**; Hindi explicitly excluded.
  - Voice is designed from a text prompt ("JARVIS-inspired"), never cloned from a real actor.
  - Eleven v4 keeps one voice identity across `en` and `ur` but speaks each language natively; settings are Stability `0.75` / Similarity `0.80`.
  - All heavy dependencies are optional; no installs, builds or tests were run in this session.
  - Pre-existing `docs/research/jarvis-agent-landscape.md` was left untouched.
  - Private repository created: <https://github.com/hamadbijarani/jarvis-voice-agent> (default branch `main`, initial commit `39f6cb8`). Secrets and runtime data are excluded via `.gitignore`.

---

## [0.1.0] — 2026-11-29

Initial skeleton. See the entry above.
