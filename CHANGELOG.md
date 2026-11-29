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

### 2026-11-29 — Found the real cause of the `libEGL` crash: snap terminal environment
- **Requested:** the previous fix did not work; debug and solve the launch failure again.
- **Root cause:** the user's terminal is snap-installed Alacritty (`/snap/alacritty/185`). Snap exports `LIBGL_DRIVERS_PATH=/snap/alacritty/185/usr/lib/x86_64-linux-gnu/dri` (and `LD_LIBRARY_PATH`/`LIBVA_DRIVERS_PATH`) to every child shell. Mesa's system EGL loader then loads snap's newer DRI drivers with a mismatched `DRI_Mesa` ABI and aborts. Reproduced exactly: setting only `LIBGL_DRIVERS_PATH` to the snap path yields `libEGL fatal: did not find extension DRI_Mesa version 1` with exit 1; clearing it makes the app run. `LIBGL_ALWAYS_SOFTWARE=1` cannot help because the driver path is still poisoned.
- **Changed:**
  - `desktop/src-tauri/src/main.rs` — on Linux, remove `LIBGL_DRIVERS_PATH`/`LIBVA_DRIVERS_PATH` when they point into `/snap/`, before Tauri/WebKit starts. `JARVIS_KEEP_ENV=1` opts out.
  - `desktop/launch.sh` — strips the same snap variables before launching.
  - `docs/USAGE.md` — replaced the earlier speculative EGL explanation with the verified snap-terminal cause and three ordered fixes.
- **Notes:** the earlier DMABuf hypothesis was a contributing EGL path but not the cause here; that guard is kept as a harmless extra safeguard. All bundles rebuilt and verified against a simulated snap environment.

### 2026-11-29 — Fixed the Linux `libEGL` / Mesa launch crash
- **Requested:** debug and solve the desktop launch failure `libEGL fatal: did not find extension DRI_Mesa version 1`.
- **Root cause:** WebKitGTK probes a surfaceless EGL display at startup for its DMABuf renderer. Packaged builds (AppImage/snap) can load an EGL loader whose DRI driver ABI disagrees with the system Mesa drivers, and WebKit aborts. This machine has system Mesa 23.2.1 plus newer Flatpak Mesa runtimes, so the mismatch is possible. Reproduced locally by breaking the DRI driver path.
- **Changed:**
  - `desktop/src-tauri/src/main.rs` — on Linux, set `WEBKIT_DISABLE_DMABUF_RENDERER=1` before Tauri starts (unless already set), removing the failing EGL probe.
  - `desktop/launch.sh` — new safe launcher: prefers a `.deb`-installed binary, then the built binary, then the AppImage; retries once with `LIBGL_ALWAYS_SOFTWARE=1` on EGL/DRI errors.
  - `docs/USAGE.md` — dedicated `libEGL` section with four ordered fixes and a troubleshooting row.
- **Notes:** all four bundles rebuilt with the fix; the launcher and the rebuilt AppImage were verified to stay running. The `.deb` build remains the most reliable Linux option because it links only against system libraries.

### 2026-11-29 — Fixed all desktop build issues; native bundles produced
- **Requested:** debug and solve the reported `npm install && npm run tauri build` failures and other build warnings.
- **Changed:**
  - `desktop/src-tauri/src/lib.rs` — replaced the removed `tauri_plugin_global_shortcut::init()` with `tauri_plugin_global_shortcut::Builder::new().build()`; exposed the `status` field in `list_agents` to clear the dead-code warning.
  - `desktop/package.json` / `package-lock.json` — upgraded `vite` to `^8.4.0` and `@vitejs/plugin-react` to `^6.3.0`, resolving the esbuild advisory; `npm audit` now reports **0 vulnerabilities**.
  - Approved the blocked esbuild install script, then removed the obsolete `allowScripts` override since the newer esbuild needs no special permission.
  - `docs/USAGE.md` — records the successful native build, how to install/run the `.deb`, `.rpm` and `.AppImage`, and troubleshooting entries for the Rust plugin API and npm audit.
- **Notes:**
  - Build is clean: no warnings, no errors, 0 npm vulnerabilities.
  - Produced bundles: `JARVIS_0.1.0_amd64.deb`, `JARVIS-0.1.0-1.x86_64.rpm`, `JARVIS_0.1.0_amd64.AppImage`, `JARVIS_0.1.0_x86_64.tar.gz`.
  - The GTK/WebKit system libraries are now present on this machine; the earlier `gdk-3.0` failure is resolved.

### 2026-11-29 — Built the project and wrote the usage guide
- **Requested:** build it and explain how to use it.
- **Changed:**
  - Created `.venv`, installed the package with `[voice,engine,dev]` extras (faster-whisper, sounddevice, edge-tts, Claude Agent SDK, websockets, pytest).
  - Created local editable configs from the examples: `config/jarvis.json`, `voice.json`, `agents.json`, `mcp-servers.json`, `workflows.json`, `routines.json`, `computer-use.json` and `.env`. Local configs are now git-ignored.
  - `config.py` gained `config_path()` so code prefers `config/<name>.json` over the shipped example.
  - Fixed real build-time bugs: `Language.parse` accepting enum members, policy default-deny order blocking all messages, `doctor` crashing on PortAudio `OSError`, free-first TTS never trying `edge-tts` for English, `routine` subcommand missing its `list`/`run` action.
  - Added `desktop/src-tauri/icons/icon.png`.
  - `docs/USAGE.md` — new complete guide: build status, quick start, desktop prerequisites per OS, browser fallback, first-run login flow, CLI reference, free vs premium, computer-use setup, safety config and troubleshooting.
- **Notes:**
  - Verified: `jarvis status`, `jarvis doctor`, `jarvis turn "who are you"`, `jarvis workflow list`, `jarvis routine list`, and free English + Urdu `jarvis say`.
  - Desktop frontend built (`desktop/dist`). Native Tauri bundle could not be completed here: Linux `gdk-3.0`/WebKit dev libraries need sudo. The exact apt/brew/Windows prerequisites are in `docs/USAGE.md`.
  - No API keys were added; premium voice and headless metered mode remain opt-in.

### 2026-11-29 — Complete implementation pass (core orchestration and all remaining layers)
- **Requested:** begin implementing the project completely, using all prior research and decisions.
- **Changed:**
  - `src/jarvis/core.py` — new `Jarvis` orchestrator: fast path → workflow → selected engine → policy decisions → autonomy/approval → memory → spoken output; pending spoken approvals with `yes`/`details`/deny-and-steer; budget gate; audit; routine runner; bridge runner; shutdown.
  - `src/jarvis/engine/generic_cli.py` — new provider-neutral headless adapter using the agent registry; `engine/__init__.py` now builds Claude Code, OpenCode ACP or any registered CLI (Codex, Gemini CLI, Hermes, Goose…).
  - `src/jarvis/router.py` — new intent router (fast path / workflow / engine).
  - `src/jarvis/workflows/` + `config/workflows.example.json` — deterministic, risk-labelled protocols with approval gates.
  - `src/jarvis/mcp/` + `config/mcp-servers.example.json` — stdio MCP JSON-RPC client with tool discovery and policy-gated calls.
  - `src/jarvis/computer_use/` — accessibility-first pointer/keyboard control delegated to MCP, always approval-gated.
  - `src/jarvis/proactivity/` + `config/routines.example.json` — daily routines, quiet hours and an idempotent run ledger.
  - `src/jarvis/voice/audio.py`, `src/jarvis/voice/wake.py` — microphone capture/playback and wake-word/VAD entry with guarded optional dependencies.
  - `src/jarvis/bridge/server.py` — rewritten to delegate to `Jarvis`; added `/voice` and `/routines` endpoints.
  - `src/jarvis/cli.py` — expanded with `turn`, `voice`, `setup`, `doctor`, `workflow`, `routine`.
  - `IMPLEMENTATION_PLAN.md` — Phase 7 records what is now implemented; corrected the default engine mode note to `hook`.
- **Notes:**
  - Real installs/builds, OS permission grants, native audio tests and eval suites remain external; nothing was installed, built or tested here.
  - The policy gate controls requests and approvals; final tool enforcement still depends on each CLI's own permission settings / hooks.

### 2026-11-29 — Provider-neutral agent login and setup
- **Requested:** the desktop app must work with any AI agent (Claude Code, OpenCode, Codex, Gemini CLI and so on), not just `claude login`.
- **Changed:**
  - `config/agents.example.json` — new registry of agent CLIs: binary, login command, status command, headless arguments (with `{PROMPT}` placeholder), ACP command and a human login hint. Includes Claude Code, OpenCode, Codex CLI, Gemini CLI, Hermes and Goose; extensible.
  - `desktop/src-tauri/src/lib.rs` — replaced Claude-only commands with `list_agents`, `default_agent`, `open_login_terminal(agent_id)` and `start_setup(agent_id, …)`. Terminal launcher is per-OS and per-agent; setup uses the selected agent's headless flags and streams output as before.
  - `desktop/src/lib/tauri.ts`, `desktop/src/App.tsx`, `desktop/src/components/LoginScreen.tsx`, `desktop/src/components/SetupWizard.tsx` — agent picker, detected/not-installed status, login hint, selected agent passed into setup.
  - `config/setup-prompt.md` — rewritten to be vendor-neutral and to use the selected agent's own auth status command.
  - `src/jarvis/setup/wizard.py` — reads the same registry, builds headless args per agent; same prompt shared with Rust.
  - `config/jarvis.example.json` — added `agents` section (registry, default, supported list).
  - `docs/DESKTOP_APP.md`, `docs/SETUP.md`, `README.md` — updated first-run flow and supported-agent table.
- **Notes:**
  - Auth modes verified: Claude `login`, OpenCode `auth login`, Codex `login` / `--with-api-key`, Gemini CLI signs in inside its TUI.
  - Login always opens a real terminal; WebViews cannot complete interactive OAuth.
  - No installs, builds or tests were run; headless flags should be verified against each installed CLI version.

### 2026-11-29 — Cross-platform desktop app researched and scaffolded
- **Requested:** check whether a framework/tool can provide a desktop app for Windows, Linux and macOS with filesystem, pointing-device/keyboard, input/output and MCP support; continue implementing it; minimum version logs in first and configures itself with an AI model via CLI/terminal.
- **Changed:**
  - `docs/DESKTOP_APP.md` — new: framework comparison, chosen stack, computer-use MCP comparison, platform permission matrix, first-run login/setup flow, safety rules.
  - `desktop/` — new Tauri 2 + React/TS scaffold: `package.json`, `vite.config.ts`, `tsconfig.json`, `index.html`, `src-tauri/{Cargo.toml,build.rs,tauri.conf.json,capabilities/default.json,src/main.rs,src/lib.rs}`, `src/{main.tsx,App.tsx,styles.css,lib/tauri.ts,lib/bridge.ts,components/LoginScreen.tsx,SetupWizard.tsx,ChatPanel.tsx}`, `desktop/README.md`.
  - Rust commands: `platform`, `detect_clis`, `bridge_url`, `open_login_terminal` (real terminal per OS), `start_setup` (streams `claude -p` plan-mode output as Tauri events), `reset_setup_state`.
  - `config/setup-prompt.md` — new shared first-run setup prompt, embedded in Rust and read by Python.
  - `config/computer-use.example.json` — new: `open-computer-use` default, Microsoft Hybrid Computer Use opt-in, policy notes.
  - `src/jarvis/setup/` — new: reusable Python setup agent (`run_setup`, `parse_plan`, consent-gated `apply_plan`).
  - `IMPLEMENTATION_PLAN.md`, `README.md`, `.gitignore` — updated.
- **Notes:**
  - Tauri 2 chosen over Electron: native WebView, small binary, capabilities-scoped permissions, global shortcut on all three OSes.
  - Pointer/keyboard is **not** implemented in the app: it is an MCP tool, gated as high-risk by `autonomy.controller`.
  - Interactive login opens a real terminal (a WebView cannot complete it); setup runs in plan mode and nothing is applied without user confirmation.
  - No `npm install`, `cargo build`, or `tauri build` was executed.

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
