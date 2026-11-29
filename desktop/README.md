# JARVIS Desktop (Tauri 2 + React/TS)

Cross-platform desktop shell for the JARVIS project: **Windows, macOS, Linux**.

## What it does

- First-run **login** using the Claude Code CLI (a real terminal window; interactive auth cannot run inside a WebView).
- **AI setup wizard**: a setup agent inspects the machine and streams a proposed configuration into the UI. Nothing is applied until the user clicks "Apply".
- **Main window**: chat/voice UI that talks to the Python bridge on `127.0.0.1:8787`.
- **Computer use** is not implemented here: it is delegated to an MCP server (default `open-computer-use`, optional Microsoft Hybrid Computer Use). See `docs/DESKTOP_APP.md`.
- Filesystem access is scoped through Tauri capabilities, never raw from the frontend.

## Layout

```
desktop/
  package.json  vite.config.ts  tsconfig.json  index.html
  src/
    main.tsx  App.tsx  styles.css
    lib/tauri.ts  lib/bridge.ts
    components/LoginScreen.tsx  SetupWizard.tsx  ChatPanel.tsx
  src-tauri/
    Cargo.toml  build.rs  tauri.conf.json
    capabilities/default.json
    src/main.rs  src/lib.rs
```

## Build / run (later — not executed in this session)

```bash
cd desktop
npm install
npm run tauri dev      # development
npm run tauri build    # installers for Win/macOS/Linux
```

The Rust core spawns `claude` / `opencode` CLIs and the Python voice sidecar; both must be installed and logged in for full functionality.

## Security notes

- `capabilities/default.json` grants only the core defaults, scoped `fs`, and global shortcut registration.
- Config writes are confined to the app config directory.
- The UI talks only to loopback; the bridge stays on `127.0.0.1`.
- Pointer/keyboard actions are high-risk in `autonomy.controller` and require spoken confirmation.
