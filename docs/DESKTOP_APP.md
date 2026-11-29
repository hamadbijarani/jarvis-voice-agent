# Desktop app — framework decision and implementation

## 1. What exists (verified 2026-11-29 via TinyFish)

### Desktop frameworks
| Option | Fit | Verdict |
|---|---|---|
| **Tauri 2** (Rust core + web UI, native WebView) | Small binary, native on Win/macOS/Linux, capabilities-based permissions, plugins: global shortcut (Linux/Windows/macOS ✓), autostart, fs, shell, tray, single-instance, updater, sidecar | **Chosen**. Local-first AI-agent desktop apps such as `AnyiWang/OpenCovibe` (Tauri v2 + Svelte 5), `altafino/crazy` (Tauri 2 + Rust + Vue 3) and `mpolatcan/codehub` use exactly this shape. |
| Electron | Larger install, bundled Chromium; easy Node/MCP integration | Fallback only if a required native plugin proves unavailable. |
| Pure Python GUI | Cross-platform pain for packaging/permissions | Not chosen. |

### Computer use (pointer + keyboard + screen)
We do **not** implement OS-level input in the app. The agent uses an **MCP server**, which is already in the project's architecture:

| MCP server | Platforms | Tools | Choice |
|---|---|---|---|
| [`opensymph/open-computer-use`](https://github.com/opensymph/open-computer-use) | macOS / Windows / Linux, accessibility-first, local | 9 identical tools: `list_apps`, `get_app_state`, `click`, `perform_secondary_action`, `scroll`, `drag`, `type_text`, `press_key`, `set_value` + window tools; installers `ocu install-claude-mcp` / `ocu install-opencode-mcp` | **Default** — one npm install, `ocu doctor` checks permissions; Win/Linux work in a signed-in desktop, macOS needs Accessibility + Screen Recording once |
| [`microsoft/Hybrid-Computer-Use`](https://github.com/microsoft/Hybrid-Computer-Use) | Linux (AT-SPI2/X11), macOS 14+ (AXUIElement), Windows (UI Automation) | Exactly `AX` (apps/observe/find/act) + `GUI` (screenshot/zoom/click/move/drag/scroll/type/keypress/wait), live-target checks, stale batches rejected | **Opt-in upgrade** when verified actions matter more than setup simplicity; heavier build (Go + Swift + .NET) |
| `zavora-ai/computer-use-mcp`, `munimtechnologies/computer-use`, `vercel-labs/agent-desktop` | cross-platform, Rust-based | screenshot, mouse, keyboard, clipboard | Alternatives if the two above do not fit a platform |

**Filesystem access** comes from the engine's own MCP filesystem server plus Tauri's scoped `fs` plugin — the web UI never gets unrestricted disk access.

## 2. Architecture

```
┌─ Tauri 2 desktop app ────────────────────────────────────────────┐
│ Web UI (React/TS)    login → AI setup wizard → main chat/HUD    │
│ Rust core            platform detect, CLI detect/launch,        │
│                      scoped fs, global shortcut, tray,          │
│                      event streaming from setup agent           │
└───────────────┬──────────────────────────────┬──────────────────┘
                │ loopback HTTP/WS             │ subprocess / sidecar
┌───────────────▼──────────────┐  ┌────────────▼──────────────────┐
│ Python voice sidecar          │  │ claude CLI / opencode acp      │
│ VAD · STT · TTS · persona     │  │ + MCP servers: filesystem,     │
│ + bridge :8787                │  │   open-computer-use, (HCU)     │
└───────────────────────────────┘  └───────────────────────────────┘
```

## 3. Minimum version — first-run flow

1. **Welcome / login** — detect platform and all registered agent CLIs. The user picks **any** supported agent; the app opens a real terminal with that agent's own login command (interactive auth cannot be faked in a WebView). API-key flows also happen in the terminal, never in chat.
2. **AI setup** — the app starts the selected agent's headless mode with a shared setup prompt, inspects the machine, proposes a plan, and streams every step into the wizard UI via Tauri events.

### Supported agent CLIs (from `config/agents.example.json`)

| Agent | Login command | Headless mode | Notes |
|---|---|---|---|
| Claude Code | `claude login` | `claude -p …` | Account login or API key |
| OpenCode | `opencode auth login` | `opencode run …` | Provider picker: Anthropic, OpenAI, Gemini, local models |
| Codex CLI | `codex login` | `codex exec --json …` | Browser ChatGPT sign-in or `codex login --with-api-key` |
| Gemini CLI | sign in inside `gemini` TUI | `gemini -p …` | Google account / API key / Vertex AI |
| Hermes Agent | `hermes login` | `hermes -p …` | Provider-agnostic |
| Goose | `goose configure` | `goose run -i …` | Provider configured in terminal |

Add another CLI by appending an entry with its `binary`, `login`, `status`, `headless` and optional `acp` commands. Headless flags vary by version — verify with `<binary> --help`.
3. **Consent** — the agent may propose installs/config changes, but nothing is applied until the user clicks "Apply". This preserves the low-interaction goal without silent system changes.
4. **Voice check** — one spoken line in English and one in Urdu using the free tier.
5. **Main window** — chat + voice + status + cost/autonomy indicators.

## 4. Platform requirements

| Platform | Input method | One-time permission |
|---|---|---|
| Windows 10/11 | UI Automation + Win32 via `open-computer-use` | none in a signed-in session |
| Linux (GNOME/KDE/etc.) | AT-SPI2 + X11 | AT-SPI2 shipped by default; `xdotool`/`wmctrl` for some builds |
| macOS 14+ | AXUIElement + ScreenCaptureKit | Accessibility + Screen Recording granted once |

Global hotkey works on all three via Tauri `global-shortcut`.

## 5. Safety rules for the desktop app

- Web UI gets only capability-scoped Tauri commands; no unrestricted shell from the frontend.
- Config writes are confined to the app config directory and validated.
- The bridge remains loopback-only; the WebView talks to `127.0.0.1`.
- Pointer/keyboard actions go through the MCP server, which checks the live target before acting (HCU) and is gated by our policy engine (`gui_click` = high risk → always ask).
- No silent installs; the setup agent proposes, the user applies.

## 6. What is implemented in `desktop/`

Tauri 2 + React/TS scaffold: platform/CLI detection, terminal login launcher, streaming setup agent runner, first-run wizard UI, main chat UI talking to the Python bridge, scoped capabilities, computer-use MCP config example. See `desktop/README.md`.
