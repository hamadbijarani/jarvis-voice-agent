# Complete implementation plan — JARVIS (English + Urdu)

Date: 2026-11-29. Scope: English and Urdu only. No Hindi.

## 0. Fixed decisions (from the research)

| Decision | Choice | Reason |
|---|---|---|
| Brain | Pluggable engine: **Claude Code (default)** and **OpenCode** | Both are real agent harnesses with tools, MCP, sessions and permissions. We do not write a new agent loop. |
| Engine integration | Claude Code → Agent SDK / headless CLI; OpenCode → **ACP** stdio subprocess | ACP is the standard harness boundary and lets the same voice frontend serve either engine. |
| Voice identity | **ElevenLabs Voice Design** → one designed voice ID; **Eleven v4 / v4 Turbo** with `language_code` `en` / `ur` | v4 supports 90+ languages incl. Urdu and preserves voice identity across languages. |
| Accent behaviour | English = Modern RP butler register; Urdu = fluent native Urdu with the *same timbre/cadence* | v4 deliberately does not carry the English accent into other languages. A British-accented Urdu would be a parody, not JARVIS. |
| Offline fallback | Kokoro `bm_lewis` (English) + Azure `ur-PK-AsadNeural` (Urdu) | Free/local options; accept the identity break when falling back. |
| Urdu STT | Whisper large-v3-turbo **pinned to `language='ur'`**; optional Gemini fallback | Auto-detect misreads Urdu as Hindi and emits Devanagari. Pinning fixes it. |
| Roman Urdu | Configurable output script (`urdu` / `roman`) | Pakistan voice notes are often Roman Urdu; the user chooses the script. |
| VAT/barge-in | Local energy VAD; half-duplex gate by default | Voice cannot see permission dialogs; avoid the agent hearing its own voice. |
| Safety | Default-deny effectful tools; spoken approval `yes` / `details` / anything-else-denies | Adapted from `jaredrhod/backtalk`. |
| Grounding | No celebrity voice cloning, no movie audio, no Marvel affiliation claims | Legal + provider policy constraint. |
| **Autonomy** | Learn from a decision log; ask once, then act silently for known low/medium-risk actions; always ask for high risk | User requires **minimal user interaction**; see `docs/AUTONOMY.md` |
| **Cost** | `free-first` default (local STT, free edge-tts/Kokoro, hook mode) with a hard daily budget; premium is opt-in | User requires **minimum or zero cost**; no key needed to start |
| **Desktop shell** | **Tauri 2** (Rust core + web UI), Python voice sidecar, computer-use delegated to MCP | One binary set for Windows/macOS/Linux; small, capability-scoped, local-first (see `docs/DESKTOP_APP.md`) |
| **Computer use** | `open-computer-use` MCP default; Microsoft Hybrid Computer Use opt-in | Cross-platform pointer/keyboard/screen without reimplementing OS input in the app |

## 1. Architecture

```
interfaces:  wake word · VAD · mic ──► STT router ──► text (en | ur)
                                            │
orchestration:  persona system prompt · fast-path matcher · task queue
                                            │
engine:        ClaudeCodeEngine (Agent SDK) | OpenCodeEngine (ACP)
                                            │
capabilities:  MCP servers (filesystem, shell, browser, computer-use MCP later)
                                            │
safety:        PolicyEngine + SpokenApproval + audit log
autonomy:      AutonomyController + decision log (learn, ask less, act silently)
cost:          BudgetGuard + free-first routing (zero spend default)
                                            │
output:        persona formatter ──► TTS router ──► speaker
state:         SQLite FTS5 memory + decisions.jsonl + cost-ledger.jsonl + Markdown facts
```

## 2. Directory layout

```
README.md
IMPLEMENTATION_PLAN.md
docs/ARCHITECTURE.md  VOICE.md  SECURITY.md  SETUP.md  AUTONOMY.md  DESKTOP_APP.md
desktop/ (Tauri 2 + React/TS shell)
config/computer-use.example.json  config/setup-prompt.md
config/jarvis.example.json
config/voice.example.json
config/opencode.example.jsonc
config/.env.example
pyproject.toml
src/jarvis/
  config.py  cli.py
  voice/     language.py vad.py stt.py tts.py persona.py
  engine/    base.py claude_code.py opencode.py
  safety/    policy.py approvals.py
  autonomy/  controller.py
  cost/      budget.py
  memory/    store.py
  bridge/    server.py
  setup/     wizard.py
data/.gitkeep  logs/.gitkeep
tests/README.md
```

## 3. Phases

### Phase 0 — Foundations (done in this repository)
- [x] Scope locked to en + ur
- [x] Config schema and examples
- [x] Interfaces for all layers with guarded optional imports
- [x] Plan and documentation

**Acceptance:** the repository can be read and imported without installing heavy packages.

### Phase 1 — Text-only spine (next)
- [ ] Wire `ClaudeCodeEngine` to the Agent SDK with `setting_sources: []` so only our policy gate decides.
- [ ] Implement fast-path intents (volume, open app, screenshot, "what time", "who are you") in `persona.py` / a new `router.py`.
- [ ] Add filesystem + shell MCP servers with `allow` / `ask` / `deny` rules.
- [ ] Write audit log for every tool call.

**Acceptance:** typed English and Urdu text reach the engine; effectful tools require approval; read-only tools run; every decision is logged.

### Phase 2 — English voice + safety
- [ ] Create the designed ElevenLabs voice from the prompt in `docs/VOICE.md`; save its ID to `.env`.
- [ ] Implement wake word + VAD + push-to-talk; barge-in via local VAD.
- [ ] Wire ElevenLabs TTS with `eleven_v4_turbo`, `stability`, `similarity`.
- [ ] Wire spoken approvals (yes/details/deny) with English phrases.

**Acceptance:** "Hey Jarvis, what's on my calendar?" produces a spoken JARVIS-style reply; "delete X" produces a spoken confirmation and waits.

### Phase 3 — Urdu voice
- [ ] Pin STT to `language='ur'`; add Roman-Urdu detection and output script setting.
- [ ] Use the **same** ElevenLabs voice ID with `language_code='ur'`.
- [ ] Add Urdu approval phrases (`haan`, `jee`, `bilkul`, `tafsilaat` for details).
- [ ] Urdu persona prompt and status phrases.

**Acceptance:** an Urdu utterance is transcribed in the chosen script, answered by the same voice identity, and destructive actions require an Urdu or English explicit yes.

### Phase 4 — OpenCode / ACP parity
- [ ] Implement ACP `initialize` → `session/new` → `session/prompt` in `opencode.py`.
- [ ] Add engine switch in config; same voice/policy/memory layers unchanged.
- [ ] Compare latency and tool behaviour.

**Acceptance:** switching `engine.provider` from `claude_code` to `opencode` requires no changes outside config.

### Phase 5 — Computer use (GUI fallback)
- [ ] Add a computer-use MCP (accessibility-first: `AX` tool, then `GUI` screenshots).
- [ ] Verify live UI target before input; reject stale plans.
- [ ] Require confirmation for clicks that are irreversible.

**Acceptance:** a task that cannot be done via shell/file tools is completed via accessibility actions, with verification and no unattended destructive clicks.

### Phase 5.5 — Autonomy and zero-cost default (in progress)
- [x] `AutonomyController` scaffolded: risk levels, ask-once learning, silent mode, decision log.
- [x] `BudgetGuard` scaffolded: free-first tier, daily limit, cost ledger.
- [x] `free-first` TTS route added: Kokoro / `edge-tts` (free) before ElevenLabs.
- [x] Default config switched to `engine.mode = "hook"`, cheap model, `tts.mode = "free-first"`.
- [ ] Wire autonomy decisions into the tool-execution path so learned approvals suppress repeat questions.
- [ ] Implement local Ollama fallback for routing/fast paths (no API key).
- [ ] Native en + ur listening test of the free tier before any premium spend.

**Acceptance:** cold start needs no API key and spends nothing; routine approved actions stop asking; high-risk actions always ask; the daily limit is never silently exceeded.

### Phase 5.6 — Desktop shell (in progress)
- [x] Framework decision: Tauri 2 + React/TS, Rust core, Python sidecar, MCP computer use (`docs/DESKTOP_APP.md`).
- [x] Tauri core scaffold: platform/CLI detection, terminal login launcher, streaming setup agent, scoped capabilities.
- [x] Frontend: login screen → AI setup wizard → main chat/HUD.
- [x] `config/computer-use.example.json` with `open-computer-use` default and HCU opt-in.
- [x] Shared first-run setup prompt used by both Rust and Python (`config/setup-prompt.md`, `src/jarvis/setup/`).
- [ ] Install/build Tauri app and test on Windows, macOS, Linux (needs real machines or CI).
- [ ] Apply proposed config from the wizard with one click; install computer-use MCP with consent.
- [ ] Register global hotkey and system tray; bundle the Python sidecar.

**Acceptance:** one installer per OS; cold start shows login, setup streams a plan, and the chat window reaches the loopback bridge without exposing raw shell to the WebView.

### Phase 6 — Memory, proactivity, evaluation
- [ ] Three-tier memory: context (rolling), daily (log), core (facts).
- [ ] Scheduled routines and proactive briefings (opt-in).
- [ ] Local eval suite: 30 en + 30 ur commands, success + safety + latency + cost.
- [ ] Prompt-injection red-team set (page/email tries to trigger a tool).

**Acceptance:** measured numbers, no regressions in safety tests, cost tracked per turn.

### Phase 7 — Complete implementation pass (done in this repository)
- [x] `core.py` orchestration: fast path → workflow → engine → policy → autonomy → memory → voice, with pending spoken approvals.
- [x] Provider-neutral engine registry: Claude Code, OpenCode, and generic CLI adapter for Codex, Gemini CLI, Hermes, Goose and user-added CLIs.
- [x] `router.py` + `workflows/`: deterministic protocols with risk-labelled steps and approval gates.
- [x] `mcp/client.py`: stdio MCP JSON-RPC client with tool discovery and policy-gated calls; `mcp-servers.example.json`.
- [x] `computer_use/`: accessibility-first control delegated to MCP, never implemented in-app.
- [x] `voice/audio.py` + `voice/wake.py`: microphone capture, playback and wake-word/voice-activity entry.
- [x] `proactivity/scheduler.py`: daily routines with quiet hours and an idempotent run ledger.
- [x] Loopback bridge delegates to the core and adds `/voice` and `/routines` endpoints.
- [x] CLI expanded: `turn`, `voice`, `setup`, `doctor`, `workflow`, `routine`.
- [ ] Real installs/builds, machine-level permission grants, native audio tests and eval suites remain external.

**Acceptance:** a single `jarvis run` starts the full pipeline; a text or voice turn reaches the selected agent and returns spoken output; risky actions pause for approval; cost and decisions are logged.

## 4. Cost and billing note

Headless `claude -p` / Agent SDK usage is billed from a **separate monthly agent credit** (Pro $20 / Max 5× $100 / Max 20× $200, standard API rates, overflow off by default) since 2026-06-15. Interactive typing stays on the flat plan. Two modes:

- `engine.mode = "hook"` (**default in config**) — voice loop on a live interactive session, flat-plan usage.
- `engine.mode = "headless"` — full voice loop via Agent SDK / `claude -p`, metered from the separate monthly agent credit. Opt in only when the extra convenience is worth the cost.

## 5. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Voice cannot answer permission prompts | Spoken pre-approved policy; exact yes/details; anything else denies and steers |
| Urdu heard as Hindi | Pin `language='ur'`; Roman-Urdu path; native-listener eval set |
| Code-switching failures | Language ID upstream; route per language; confirm high-stakes fields |
| Accent loss in Urdu | Expected and desired; keep timbre/similarity, let Urdu phonology be native |
| Prompt injection from web/email | Treat all retrieved text as untrusted; policy gate independent of model |
| Accidental writes | `setting_sources: []`, default-deny, workspace-scoped file tools, loopback bridge |
| Cost overrun | Small model for spoken turns, short replies, cost log, hook mode option |

## 6. Immediate next actions (not executed here)

1. Copy `config/.env.example` → `.env` and add `ELEVENLABS_API_KEY` plus your Claude Code login.
2. Design the voice once using the prompt in `docs/VOICE.md`; store the returned ID as `ELEVENLABS_JARVIS_VOICE_ID`.
3. Implement `src/jarvis/router.py` fast-path intents (Phase 1).
4. Install only the optional extras you need (see `pyproject.toml`) — *not done in this session*.
