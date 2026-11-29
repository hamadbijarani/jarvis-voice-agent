# JARVIS-style AI Agent: Landscape & Architecture Research

**Research date:** 2026-11-28
**Goal:** Inform the design of a personal JARVIS-like agent that uses **OpenCode** and **Claude Code** as its agent engines and controls a PC via **MCP** and other tools.
**Method:** Primary-source review — project READMEs, official docs, papers and GitHub API metadata. The billed TinyFish deep-research run could not start (empty wallet), so this report was assembled from free search + page fetches. Sources are linked inline; star counts are a GitHub API snapshot on the research date and will drift.

---

## 1. Executive summary

1. **The category already exists and is crowded, but nobody has nailed the "coding agent as the brain + PC as the body" combination cleanly.** OpenClaw (~395k★) and Hermes Agent (~267k★) are the two dominant general-purpose personal-agent harnesses; OpenCode (~230k★) and Claude Code (~157k★) are the dominant coding agents. The sweet spot for this project is the seam between them.
2. **The winning pattern across mature projects is a thin orchestrator, not a new agent loop.** Route work to the best engine: fast local model for voice/routing, a tool-using model for PC actions, and a full coding-agent harness (OpenCode / Claude Code) for long work. Dodaios (formerly Personal Jarvis), Jarvis-Live, Danush-Aries/jarvis and bertrandmbanwi/Jarvis all converge on this.
3. **Desktop control is converging on "accessibility tree first, pixels as fallback, verification after every action."** Pure screenshot-coordinate agents are brittle. On Linux the mature options are `cua-driver` (X11/XWayland stable, native Wayland preview) and `computer-use-linux` (AT-SPI + compositor-aware window targeting across GNOME/KDE/Hyprland/niri/i3/Sway).
4. **Safety is the differentiator, not a feature.** Every serious project gates risky actions, blocks sensitive apps, supports a kill switch, and audits tool calls. Research confirms the risk is real: CUAHarm found frontier models executed harmful computer-use tasks at high rates (e.g. 90% Gemini 2.5 Pro, 54% Claude 4 Sonnet) even without jailbreaks, and monitors were only ~77% accurate.
5. **Benchmarks lie about reliability.** OSWorld-Verified is largely "solved" (~83.5% for Claude Opus 4.8), but OSWorld 2.0 — long-horizon, multi-app, dynamic — has the best model at **20.6% strict completion / 54.8% partial**. Design for human-in-the-loop verification and short, checkable tasks.
6. **OpenCode V2 and Claude Code both have first-class embedding APIs.** OpenCode: plugins (tools/hooks/transforms), MCP servers, agents, permissions, HTTP client, in-process SDK, `opencode run`. Claude Code: Agent SDK (Python/TS), hooks on every tool call, MCP, subagents, dynamic workflows, computer-use toolset. We should reuse these rather than reimplement.
7. **Naming trap:** the canonical OpenCode repo is **`anomalyco/opencode`** (moved from `sst/opencode`); **`opencode-ai/opencode`** is a different, archived project that became Crush. Use `https://opencode.ai/docs/` (V2) as the source of truth.

---

## 2. Landscape map

### 2.1 General-purpose personal agent harnesses ("the body + memory + channels")

| Project | Stars* | Stack / platform | Voice | PC control | MCP | Coding engines | Safety model |
|---|---|---|---|---|---|---|---|
| [OpenClaw](https://github.com/openclaw/openclaw) | ~395k | TypeScript; macOS/Linux/Windows + 20+ chat channels | Companion apps (mic/screen/camera) | Nodes, canvas, device-local actions; sandboxed execution | Plugin SDK, ClawHub | Codex, Claude Code and others as **plugins/runtimes** | Trusted Gateway vs untrusted execution; pairing, roles, policy in code; sandbox off by default |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | ~267k | Python; Linux/macOS/Windows; CLI, gateway, ACP, API | Optional via frontends | Background `computer_use` via `cua-driver`; no focus/cursor theft | Dynamic stdio + HTTP MCP, per-server tool filtering | Native agent loop + delegate tools | Permission modes (`standard`/`bounded`/`unrestricted`), dangerous-command detection, sandboxed tool backends |
| [Dodaios (formerly Personal Jarvis)](https://github.com/Dodaios/Dodaios) | ~464 | Python + FastAPI/React; Win/mac/Linux | Wake word, realtime voice, sub-second ack brain | Computer-use tools + CLI/mission workers | Gated MCP tools granted by capability | **Claude Code, Codex, OpenCode, Kimi, GLM, Grok Build** | Risk-tier ToolExecutor, mission isolation, Critic/Kontrollierer review, approval cards, no spawn tools in workers |
| [Jarvis (bertrandmbanwi)](https://github.com/bertrandmbanwi/Jarvis) | ~47 | Python + Next.js + Three.js; macOS | OpenWakeWord, Moonshine/faster-whisper, Kokoro, barge-in | 106 tools + Chrome extension + Playwright | MCP both directions (consume and expose tools) | **Codex or Claude Code** delegated coding tasks | Formal permission classes, redacted audit trail, keychain, PIN-protected remote access |
| [Jarvis-Live](https://github.com/samukbg/Jarvis-Live) | ~12 | JS/React 19; macOS/Linux/Windows | Gemini Live / OpenAI Realtime / local LFM3-Audio, barge-in, avatar | Vision + phone actions | — | **Claude Code, Codex, Antigravity, Hermes** auto-detected and routed | Local-first, single API key, per-agent routing |
| [isair/jarvis](https://github.com/isair/jarvis) | ~2.4k | Python; local-first, all OS | Voice-first, rolling room transcript, dictation | Screenshot OCR, file tools | Unlimited MCP tools | Local models (Ollama / OpenAI-compatible) | Redaction before model context; local diary/knowledge graph |
| [OpenDex](https://github.com/wassgha/opendex) | ~79 | Electron + React 19 + Vercel AI SDK v6 | Vosk/Whisper/system TTS or realtime; plug-in STT/TTS/wake | Opt-in screenshot + mouse/keyboard (nut.js) | Skills (MCP-like bundles) | Model-agnostic | Allow once / Always / Deny per skill; computer use off by default; OS keychain |
| [VYRSE](https://github.com/felixthosharon/vyrse) | ~3 | Electron + React + Android; Windows | Wake word, local Kokoro, phone + Echo | PC + Android control | Hermes MCP connectors | **Hermes Agent as brain** | Local-only data, drafts-not-sends, editable memory |
| [Jarvis (ankitjha67)](https://github.com/ankitjha67/JARVIS) | ~66 | Python + React + Kotlin; Windows, macOS beta | Wake word, faster-whisper, voiceprint | 231 tools / 64 modules, UI Automation, Playwright | — | Dev tools, subagents | Privacy modes, 30s cancellation window on shutdown, secret-aware clipboard |
| [Danush-Aries/jarvis](https://github.com/Danush-Aries/jarvis) | ~3 | Python; CLI/web/daemon/voice | "hey jarvis", VAD + faster-whisper + edge-tts/piper/espeak | OpenClaw skills for X11/Wayland/macOS | MCP bridge (Playwright MCP) | **claude-code/\*** via `claude -p`, 6 agents | Autonomy gate blocks destructive shell and outbound sends |
| [agentic-cortex](https://github.com/Albert-Ying/agentic-cortex) | — | Markdown vault + MCP, built for OpenClaw/Claude Code | Voice cloning from writing history | Screenpipe ambient screen/audio | Gmail, Calendar, Screenpipe MCP | OpenClaw / Claude Code | Drafts not sends, plaintext rules, permission gates |

\* GitHub API snapshot, 2026-11-28. Treat small numbers as "early stage" signals rather than quality judgments.

### 2.2 Computer-use agent frameworks (research / benchmark oriented)

- **[Agent S (Simular)](https://github.com/simular-ai/Agent-S)** — ~13k★, Apache-2.0. S3 exceeded human performance on OSWorld (72.6%, best-of-N). S4 (Oct 2026) evolves the *agent interfaces/tools themselves* from task experience: Qwen3.8-27B goes 5.6% → 21.3% on OSWorld 2.0 with lower cost per task. Strong evidence that **tool surface design matters more than model size**.
- **[UI-TARS Desktop](https://github.com/bytedance/UI-TARS-desktop)** — ~39.6k★, polished desktop app, 7B open weights.
- **[OpenCUA](https://github.com/xlang-ai/OpenCUA)** (via [comparison](https://platform.simular.ai/compare/open-source-computer-use-agents)) — open weights/data/tools; 72B reaches 45% OSWorld-Verified.
- **[Cua](https://github.com/trycua/cua)** — ~33k★, infrastructure: background driver (macOS/Windows/Linux), sandboxes/VMs, SDKs (Python/TS/Rust), benchmark harness. Best "computer-use plumbing" starting point.
- **[Microsoft OmniParser](https://github.com/microsoft/OmniParser)** — ~25.7k★, screen parsing / Set-of-Marks style grounding.
- **[OpenHands](https://github.com/All-Hands-AI/OpenHands)** — software-engineering agent platform with its own sandbox; different layer from desktop CUA.

### 2.3 MCP desktop-control servers (the "hands")

| Server | Platform | Design | Notable |
|---|---|---|---|
| [cua-driver (Cua)](https://github.com/trycua/cua) | macOS/Windows/Linux | A11y tree + input, background delivery | macOS AX/SkyLight, Windows UIAutomation, Linux AT-SPI 2; painted agent cursor; Hermes uses it over stdio MCP |
| [computer-use-linux](https://github.com/agent-sh/computer-use-linux) | Linux | AT-SPI semantic selectors first, pixels fallback | GNOME/KDE/Hyprland/niri/COSMIC/i3/Sway, X11; post-action verification in one round trip; CLI/plugin/MCP; click-through activity overlay |
| [OpenControl](https://github.com/JoshuaALawrence/OpenControl) | Windows | Single ~2 MB Rust binary, 54 tools | Set-of-Marks + indexed UIA tree, built-in OCR, app blocklist redaction, physical Escape abort |
| [UACC](https://github.com/chrisjaron03/UACC) | Win/mac/Linux | 68 tools, pure MCP | Self-healing a11y→OCR→VLM fallback, Set-of-Mark/grid overlays, CDP DOM bridge, workflow replay, safe mode |
| [PC-Control](https://github.com/VortexJer/PC-Control) | Windows | Cost-aware `look` + no focus steal | Chooses cheaper of UI-tree text vs image; answers with only *what changed*; permission modes and PAUSE kill switch |
| [claude_code_computer_use_mcp](https://github.com/SebastianBaltes/claude_code_computer_use_mcp) | Linux/X11 | xdotool + scrot + ImageMagick | Minimal, scaled coordinate space; no Wayland |
| [win-rdp-mcp](https://github.com/stubbedev/win-rdp-mcp), [OpenControl (Rust)](https://github.com/JoshuaALawrence/OpenControl), [TotalControl](https://github.com/ilyafainberg/TotalControl-MCP-Server) | Windows | Remote RDP / hardware-level UIA | Remote-host and hardware-level variants |

**Tool-surface lessons:** expose `observe`, `act_by_selector`, `click/type/scroll`, `window management`, `screenshot (Set-of-Marks / grid)`, `OCR`, `post-action verification`, `pause/kill`; prefer semantic element IDs over coordinates; send only *deltas* after actions to save tokens; explicitly fail rather than silently succeeding.

---

## 3. Deep dives on the most relevant projects

### 3.1 OpenClaw — the harness benchmark
- Architecture: one long-lived **Gateway** (default WS `127.0.0.1:18789`) owns channels/sessions/tools/events; clients and **nodes** connect over WebSocket; nodes declare `role: node` with caps/commands (camera, screen, location, `system.run`). Pairing + signed nonce handshake; idempotency keys for side-effecting methods. ([architecture](https://docs.openclaw.ai/concepts/architecture))
- Security thesis: "architecture decides what it *can* do long before policy decides what it *may* do" — trusted Gateway vs untrusted execution, policy enforced in code, versioned state. ([why](https://docs.openclaw.ai/start/why-openclaw))
- Vendor harnesses are **plugins**: Codex app-server, Anthropic plugin driving installed Claude Code over structured stdio, while OpenClaw keeps channels/sessions/policy/state. ~150 public plugin SDK entrypoints; CI import guards enforce boundaries.
- For untrusted surfaces, deny `gateway`, `cron`, `sessions_spawn`, `sessions_send` by default; cross-provider messaging is allowed by default and should be restricted. ([tool permissions](https://docs.openclaw.ai/gateway/security/tool-permissions))

**Lesson:** keep a small trusted control plane; make every capability (channel, memory, voice, engine) a plugin behind a typed contract; never let the model hold control-plane credentials.

### 3.2 Hermes Agent — the self-improving engine
- `AIAgent` facade with prompt builder, provider resolution, tool dispatch, compression/caching, 70+ tools / 28 toolsets, SQLite+FTS5 sessions, 7 terminal / 5 browser / 4 web backends + dynamic MCP. ([architecture](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/developer-guide/architecture.md))
- Computer use speaks MCP-over-stdio to `cua-driver`; works with **any tool-capable model**, no Anthropic-specific schema. Three runtime modes map to permission levels; browser work uses a separate `browser` toolset for signed-in profiles. ([computer use](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/computer-use.md))
- MCP catalog with reviewed entries, OAuth cards, per-server tool filtering, `mcpServers` import from Claude Code. ([MCP](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/mcp.md))

**Lesson:** decouple the CUA tool surface from the model provider; one tool contract works with Claude/GPT/Gemini/local models.

### 3.3 Dodaios / Personal Jarvis — closest sibling to the target design
- Voice-driven **meta-orchestrator**: supervisor routes heavy work via Mission Manager to capability-selected workers; MCP tools are granted by capability, not exposed as alternate harnesses. Realtime/chat/voice all use the same `spawn-worker` path. ([architecture](https://raw.githubusercontent.com/Dodaios/Dodaios/main/docs/architecture-overview.md))
- Three-model handover: realtime model for conversation → tool model for actions/PC → deep worker (Claude Code/Codex/etc.) for minutes-long work, all in the same voice. Local options at every tier (Ollama, Whisper/Nemotron STT, Piper/Kokoro TTS).
- Robustness patterns: Ack-Brain sub-second acknowledgement before deep thinking; worker→Critic→Kontrollierer review; mission isolation, retries, rerun with `parent_mission_id`; self-mod tools generate skills as `draft` only; no spawn tool inside workers (recursion vector); killed off "awareness" polling that burned tokens every turn.

**Lesson:** separate *acknowledge*, *act*, and *deep work*; keep delegation one-way and bounded; delete always-on context features that don't pay for themselves.

### 3.4 Jarvis-Live — delegation UX
Auto-detects installed agent CLIs, routes via fast path ("ask Claude to…") or LLM planner, streams progress, reads the outcome back aloud; live avatar + cards; Gemini Live/OpenAI Realtime/local LFM3 speech-to-speech with barge-in. ([README](https://github.com/samukbg/Jarvis-Live))

**Lesson:** the *reporting* loop matters as much as the execution loop — the user should hear/see what the delegated agent did.

### 3.5 bertrandmbanwi/Jarvis — well-engineered Mac implementation
106 tools/17 categories, planner + executor + QA agents, SQLite semantic memory, MCP both directions, `SKILL.md` skills, Playwright + Chrome extension, permission classifications, redacted audit trail and trace IDs in JSONL, durable jobs. ([README](https://github.com/bertrandmbanwi/Jarvis))

### 3.6 Danush-Aries/jarvis — subscription-aware routing
Routes tiers through `claude -p --output-format json --strict-mcp-config --setting-sources user` (Claude Max OAuth, no API key; cold start ~2 min → ~4s with those flags), falls through to LiteLLM providers and Ollama. Six agents incl. `openclaw` desktop operator and `hermes` chainer; autonomy gate hard-stops destructive shell and outbound sends. ([README](https://github.com/Danush-Aries/jarvis))

**Caveat:** the [Claude Agent SDK docs](https://docs.anthropic.com/en/docs/claude-code/sdk) state that, unless approved, Anthropic does not allow third-party developers to offer claude.ai login/rate limits in their products. For a personal tool used only by you this is a gray area; use API keys for anything shareable.

---

## 4. Cross-cutting design patterns

1. **Tiered routing.** `fast` (cheap/local: classify, acknowledge, simple tool calls) → `tool` (vision + function calling for PC actions) → `deep` (coding agent harness in its own context/worktree). Dodaios, jarvis (bertrandmbanwi), Jarvis-Live and Danush-Aries all use variants. Avoid sending every turn to Opus.
2. **Thin orchestrator, not a new agent loop.** Own: sessions, memory, permissions, approvals, UI, scheduling. Delegate: coding/reasoning to OpenCode/Claude Code; GUI to a CUA MCP server; web to Playwright/CDP MCP.
3. **Barge-in / full-duplex voice.** Wake word (openWakeWord/Vosk) → VAD (Silero) → STT (faster-whisper/RealtimeSTT) → model → TTS (Piper CPU-fast, Kokoro higher quality GPU). For natural interruption use Pipecat/LiveKit Agents or realtime speech-to-speech (Gemini Live, OpenAI Realtime, local LFM3-Audio). ([curated stack](https://github.com/alleyxd/awesome-local-voice-ai))
4. **Memory with provenance.** SQLite + FTS5 for episodic and semantic memory; a human-readable Markdown vault with dot-separated filenames as schema (agentic-cortex); explicit facts, feedback rules, daily journal; redact secrets before context; expose edit/delete UI.
5. **Per-action permissions + kill switch.** Risk tiers: `read` < `local write` < `external send` < `destructive`. Remember "allow once / always / deny" per tool. App blocklists for password managers, banking, terminals. Physical Escape / `PAUSE` file / gateway denial as hard stops. Audit JSONL with trace IDs.
6. **Isolation.** Sandbox or VM for untrusted work (Cua Spaces/Lume, Docker, worktrees). Keep the control-plane credential out of the execution environment; scoped worker credentials with separate lifecycle.
7. **Verification loop.** After each GUI action, require evidence: updated a11y tree, changed-region diff, `verify_action` result. If no evidence, fail loudly. OSWorld 2.0 attributes many failures to "guess rather than ask" and "skip verification".
8. **Observability.** Stream tool calls and agent progress to the UI; trajectory recording; cost tracking; quality monitor/QA retries.

---

## 5. Engine integration details

### 5.1 OpenCode (V2 — source of truth: https://opencode.ai/docs/)

- **Repo:** [anomalyco/opencode](https://github.com/anomalyco/opencode) (~230k★, TypeScript; `opencode-ai/opencode` is an unrelated archived project). Install: `curl -fsSL https://opencode.ai/v2/install | bash`, npm `@opencode/cli@latest`, brew, pacman, nix. Desktop app in beta (deb/rpm/AppImage on Linux).
- **Config:** `~/.config/opencode/opencode.jsonc` (global) and project `opencode.jsonc` / `.opencode/opencode.jsonc`; later `.opencode` overrides direct config; **hot reload** on save, `/reload` to force.
- **MCP:** `mcp.servers.<name>` with `type: local|remote`; `opencode mcp add …`; remote OAuth by default; `{env:NAME}` substitution; `codemode` defaults true (MCP tools exposed through Code Mode — set `false` if you want direct tool exposure). In V2, MCP permission actions are named `<server>_<tool>` (hyphens preserved).
- **Agents:** Markdown files in `.opencode/agents/*.md` with frontmatter (`description`, `mode: primary|subagent|all`, `model`, `permissions`); built-ins `build`, `plan`, `general`, `explore`. Subagents run in background child sessions with their own permissions; `default_agent` selects the primary.
- **Skills:** `SKILL.md` in `.opencode/skills/<id>/` (also reads `.claude/skills`, `.agents/skills`), advertised by description and loaded on demand via the `skill` tool; HTTP skill catalogs supported.
- **Permissions:** ordered rules `{action, resource, effect: allow|deny|ask}`, last match wins, default `ask`. Covers `read`, `edit`, `shell` (scanner-produced commands), `subagent`, `webfetch`, MCP tools, `external_directory`.
- **Plugins:** one npm/local package with server (`@opencode/plugin`), TUI, GUI (`./gui-experimental`, OpenCode Desktop) and RPC exports. `Plugin.define({ id, setup(ctx) })`; `setup` registers transforms (`ctx.agent.transform`, `ctx.provider.transform`, `ctx.model.transform`), tools, hooks, event subscriptions; local `.opencode/plugins/*.ts` load automatically. Two built-in policy plugins cannot be disabled.
- **Programmatic:** `@opencode/client` (HTTP client, typed resources, async event streams, plugin RPC), `@opencode/client/service` (`Service.ensure()` starts/discovers the shared server), `@opencode/sdk` (in-process host, no HTTP listener, `OpenCode.create({ plugins })`), CLI `opencode run "<prompt>"` for scripts, shared background service (starts automatically; `opencode service status/restart`).
- **Built-in tools:** read/glob/grep/edit/write/patch/shell/webfetch/websearch/generate_image/question/skill + browser and subagents.

**Recommended usage:** embed the SDK or connect to the local server with `@opencode/client`; put desktop/web MCP servers in the project config; create a `jarvis` primary agent plus `desktop-operator` / `researcher` subagents with narrowed permissions; add a plugin for Jarvis-specific hooks and RPC.

### 5.2 Claude Code

- **Agent SDK** ([docs](https://docs.anthropic.com/en/docs/claude-code/sdk)): Python and TypeScript library running the Claude Code binary with built-in tools, permissions, sessions, hooks, MCP, subagents, skills/commands/memory from `.claude/`. For other languages use CLI `-p --output-format json`. Third-party use of claude.ai login is restricted (see caveat above).
- **Hooks** ([docs](https://docs.anthropic.com/en/docs/claude-code/hooks)): lifecycle events including `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PermissionRequest`, `PostToolUse(Failure)`, `Stop`, `SubagentStart/Stop`, `PreCompact`, `FileChanged`, `ConfigChange`, `Elicitation`. Handlers can be shell commands, HTTP endpoints, MCP tool calls, LLM prompts, subagents, or in-process plugin functions. Ideal place to enforce Jarvis policy, log audits, and inject memory.
- **MCP** ([docs](https://docs.anthropic.com/en/docs/claude-code/mcp)): `claude mcp add --transport http`, stdio local servers, `.mcp.json` with `type: http|sse|ws|sdk`; `CLAUDE_PROJECT_DIR` is set for stdio servers. MCP servers can push messages into a session (Telegram/webhook style).
- **Subagents / parallelism** ([docs](https://docs.anthropic.com/en/docs/claude-code/agents), [workflows](https://docs.anthropic.com/en/docs/claude-code/workflows)): subagents, agent view, agent teams, dynamic workflows (JS script orchestrating dozens–hundreds of agents with cross-checking), worktrees for file isolation. Use subagents for a few tasks per turn; workflows for fan-out research/verification.
- **Computer use toolset** ([docs](https://docs.anthropic.com/en/docs/build-with-claude/computer-use)): `computer_toolset_20260801` gives 17 member tools (screenshot, left_click, type, zoom…), run by our own environment; batched actions; prompt-injection classifiers scan screenshots. For web-only tasks prefer the browser toolset. Reference implementation: [Computer Use Best Practices](https://github.com/anthropics/claude-quickstarts) — explicit tools, image sizing/pruning, prompt caching, server-side compaction, batched calls, sandboxed shell, trajectory recording.

### 5.3 Routing between the two engines

Use a small dispatcher with explicit handoff contracts:

```
voice/chat turn → Jarvis gateway (owns session, memory, policy, approvals)
   ├─ fast tier: local/Ollama or cheap model — classify, acknowledge, simple tools
   ├─ PC tier: tool-capable model + desktop MCP (a11y-first, verify, ask on risk)
   ├─ coding tier: OpenCode SDK session or Claude Agent SDK session (worktree/sandbox)
   └─ background/durable: scheduled jobs, cron, mission/worker + critic
```

Keep a **single approval surface** for both engines: translate OpenCode permission `ask` events and Claude `PermissionRequest` hooks into the same UI card. Record which engine handled each step.

---

## 6. Reality check: reliability and safety

- **OSWorld-Verified vs OSWorld 2.0:** Claude Opus 4.8 scores 83.5% on the former but only **20.6% strict / 54.8% partial** on the latter ([paper](https://arxiv.org/html/2606.29537v1)); tasks take humans ~1.6h and agents ~318 tool calls. Main failures: losing track of constraints, missing mid-task information, guessing instead of asking, skipping verification, failing on hidden state. Short demos ≠ useful assistant.
- **Tool design beats raw model power:** Agent S4 lifted a 27B model from 5.6% → 21.3% purely by evolving its tool interfaces, beating GPT-5.5 (13.0%) and near Claude Opus 4.8 (20.6%) at a fraction of the cost ([source](https://github.com/simular-ai/Agent-S)).
- **Misuse risk:** CUAHarm ([paper](https://arxiv.org/html/2508.00935v3)) — 104 realistic harmful computer tasks; without jailbreaks, success rates exceeded 40% for most tested frontier models (Gemini 2.5 Pro 90%, Mistral Large 2 81%, Llama 3.3 70B 65%, Claude 4 Sonnet 54%); the UI-TARS-1.5 harness improved capability *and* amplified misuse; action monitoring averaged only ~77% accuracy.
- **Prompt injection is structural.** Anthropic recommends isolating computer use from sensitive data/actions; OpenClaw marks network tool results as "tainted" and still re-validates authority before effects. Treat all screen/web content as untrusted input, never as authorization.
- **Practical consequence:** default to `ask`, keep humans in the loop for external effects, prefer reversible actions, sandbox where possible, and build a local eval suite of your real workflows before adding features.

---

## 7. Recommended architecture for this project

### 7.1 Shape

```
jarvis/
  gateway/            # TypeScript/Bun: sessions, routing, policy, approvals, scheduler, WS events
  engines/            # OpenCode (@opencode/sdk or @opencode/client) + Claude Agent SDK adapters
  mcp/                # local MCP servers: desktop control, browser/CDP, filesystem, calendar, etc.
  voice/              # optional Python sidecar: wake word, VAD, STT, TTS, barge-in (Pipecat/LiveKit)
  memory/             # SQLite FTS5 + Markdown vault, redaction, provenance
  ui/                 # local web HUD + desktop overlay; approval cards, live tool traces
  eval/               # local task suite + trajectory replay + OSWorld-style verifiers
```

**Why TypeScript core:** both `@opencode/sdk` and the Claude Agent SDK have TS APIs; event streams and plugin RPC are typed; the shared OpenCode service is discoverable from Node. **Why Python sidecar:** best voice/CUA ecosystem (faster-whisper, Kokoro, cua-driver, AT-SPI tooling). Communicate over local WebSocket/stdio, not shared global state.

Given the Linux environment, start with **`computer-use-linux`** (AT-SPI + compositor-aware, works on Wayland) or **`cua-driver`** (background, X11/XWayland stable; native Wayland preview). Keep a Playwright/CDP MCP server for browser work rather than clicking pixels.

### 7.2 Example OpenCode project config (`opencode.jsonc`)

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "default_agent": "jarvis",
  "agents": {
    "jarvis": { "mode": "primary", "system": "Jarvis orchestrator: delegate, verify, ask before risk." },
    "desktop-operator": {
      "mode": "subagent", "description": "Operates the desktop via MCP with verification",
      "permissions": [
        { "action": "shell", "resource": "*", "effect": "deny" },
        { "action": "desktop_screenshot", "resource": "*", "effect": "allow" },
        { "action": "desktop_click", "resource": "*", "effect": "ask" }
      ]
    }
  },
  "mcp": {
    "servers": {
      "desktop": { "type": "local", "command": ["computer-use-linux", "mcp"], "codemode": false },
      "browser": { "type": "local", "command": ["npx", "-y", "@playwright/mcp@latest"], "codemode": false }
    }
  },
  "permissions": [
    { "action": "shell", "resource": "*", "effect": "ask" },
    { "action": "external_directory", "resource": "*", "effect": "ask" }
  ]
}
```

### 7.3 Example Claude Code registration

```bash
claude mcp add --transport stdio desktop -- computer-use-linux mcp
claude mcp add --transport stdio browser -- npx -y @playwright/mcp@latest
```

Add a `PreToolUse` hook that maps desktop/shell/net tool calls to Jarvis risk tiers and returns `permissionDecision: "deny"` for blocked actions (same pattern as Anthropic's block-rm example), plus `PostToolUse` to append audit JSONL.

### 7.4 Build order

| Phase | Deliverable | Success criterion |
|---|---|---|
| 0 | Gateway skeleton: sessions, WS events, approval cards, audit log, local web HUD | A typed turn can be approved/denied end-to-end |
| 1 | Engine adapters: OpenCode SDK session + Claude Agent SDK session, routing, worktree isolation | Same prompt can run on either engine; trace shows which |
| 2 | Desktop MCP: a11y observe, act by selector, screenshot fallback, post-action verification, blocklist, kill switch | Can complete 10 scripted desktop tasks with verification |
| 3 | Memory: SQLite FTS5 + markdown vault, feedback rules, secret redaction, memory UI | Facts persist and can be edited/deleted |
| 4 | Voice (optional): wake word, VAD, STT, TTS, barge-in, ack-brain | Sub-second acknowledgement; interruption works |
| 5 | Background work: scheduler, missions/workers, critic review, phone/channel bridge | Recurring briefings and long tasks report back |
| 6 | Eval & hardening: local task suite, trajectory replay, prompt-injection tests, sandbox option | Measured completion rate; no ungated external sends |

### 7.5 What to avoid

- Reimplementing an agent loop that OpenCode/Claude Code already do better.
- Screenshot-only GUI control without an accessibility tree or post-action verification.
- Giving the model control-plane credentials or blocking apps it shouldn't see.
- Always-on "ambient awareness" that spends tokens every turn without measurable value (Dodaios removed exactly this).
- Self-spawning worker swarms; keep bounded, one-way delegation with a critic.
- Treating OSWorld-Verified scores as evidence the PC-control problem is solved.

---

## 8. Open questions to settle before implementation

1. **Primary UI:** local web HUD only, or native desktop overlay (Electron/Tauri) from day one?
2. **Engine default:** OpenCode as primary + Claude as specialist, or negotiate per task? (Both support MCP; OpenCode V2 plugin API is richer for in-process customization; Claude Agent SDK hooks are stronger for lifecycle enforcement.)
3. **Voice in v1 or later?** It roughly doubles the integration surface (audio devices, barge-in, latency tuning).
4. **Target OS:** Linux first (this machine), or cross-platform from the start? Cua and UACC give cross-platform; `computer-use-linux` gives the best Linux/Wayland behavior.
5. **Model budget:** local-only (Ollama + Whisper + Piper/Kokoro) or hybrid with API keys/subscriptions? Note the Claude subscription restriction for third-party products.
6. **Sandbox strategy:** agent on the real desktop with strict gates, or a dedicated VM/desktop (Cua Space / Lume / Docker) with teleportation of signed-in apps?

---

## 9. Sources (primary)

- [OpenCode docs](https://opencode.ai/docs/) — [plugins](https://opencode.ai/docs/build/plugins), [server plugin API](https://opencode.ai/docs/build/plugins/server.md), [MCP](https://opencode.ai/docs/mcp-servers), [agents](https://opencode.ai/docs/agents), [skills](https://opencode.ai/docs/skills), [permissions](https://opencode.ai/docs/permissions), [tools](https://opencode.ai/docs/tools/), [SDK](https://opencode.ai/docs/build/sdk), [client](https://opencode.ai/docs/build/client), [CLI](https://opencode.ai/docs/cli), [API](https://opencode.ai/docs/api)
- [OpenCode canonical repo](https://github.com/anomalyco/opencode)
- [Claude Agent SDK](https://docs.anthropic.com/en/docs/claude-code/sdk), [hooks](https://docs.anthropic.com/en/docs/claude-code/hooks), [MCP](https://docs.anthropic.com/en/docs/claude-code/mcp), [subagents](https://docs.anthropic.com/en/docs/claude-code/sub-agents), [parallel agents](https://docs.anthropic.com/en/docs/claude-code/agents), [workflows](https://docs.anthropic.com/en/docs/claude-code/workflows), [computer use](https://docs.anthropic.com/en/docs/build-with-claude/computer-use), [quickstarts](https://github.com/anthropics/claude-quickstarts)
- [OpenClaw repo/architecture/why/tool permissions](https://github.com/openclaw/openclaw), [docs](https://docs.openclaw.ai/concepts/architecture), [why](https://docs.openclaw.ai/start/why-openclaw), [tool permissions](https://docs.openclaw.ai/gateway/security/tool-permissions)
- [Hermes Agent architecture](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/developer-guide/architecture.md), [computer use](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/computer-use.md), [MCP](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/mcp.md)
- [Dodaios architecture](https://raw.githubusercontent.com/Dodaios/Dodaios/main/docs/architecture-overview.md), [Jarvis-Live](https://github.com/samukbg/Jarvis-Live), [bertrandmbanwi/Jarvis](https://github.com/bertrandmbanwi/Jarvis), [Danush-Aries/jarvis](https://github.com/Danush-Aries/jarvis), [isair/jarvis](https://github.com/isair/jarvis), [OpenDex](https://github.com/wassgha/opendex), [VYRSE](https://github.com/felixthosharon/vyrse), [ankitjha67/JARVIS](https://github.com/ankitjha67/JARVIS), [agentic-cortex](https://github.com/Albert-Ying/agentic-cortex)
- [Agent S](https://github.com/simular-ai/Agent-S), [Cua](https://github.com/trycua/cua), [CUA comparison](https://platform.simular.ai/compare/open-source-computer-use-agents), [Cua Linux internals](https://cua.ai/blog/inside-linux-computer-use)
- [computer-use-linux](https://github.com/agent-sh/computer-use-linux), [OpenControl](https://github.com/JoshuaALawrence/OpenControl), [UACC](https://github.com/chrisjaron03/UACC), [PC-Control](https://github.com/VortexJer/PC-Control)
- [OSWorld 2.0 paper](https://arxiv.org/html/2606.29537v1), [CUAHarm paper](https://arxiv.org/html/2508.00935v3), [awesome-local-voice-ai](https://github.com/alleyxd/awesome-local-voice-ai)
