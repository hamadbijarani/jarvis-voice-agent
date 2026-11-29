# How to build and use JARVIS

This machine has been built successfully at the Python level and the desktop **frontend** level. The native Tauri bundle needs OS system libraries that require admin rights (see §3).

---

## 1. What was built here

| Component | Status | Location |
|---|---|---|
| Python package + all extras | Installed | `.venv/` |
| CLI (`jarvis`) | Working | `.venv/bin/jarvis` |
| Local configs (editable copies of examples) | Created | `config/*.json`, `.env` |
| Desktop frontend | Built | `desktop/dist/` |
| Desktop native bundle | **Built**: `.deb`, `.rpm`, `.AppImage`, `.tar.gz` | `desktop/src-tauri/target/release/bundle/` |

Verified working: `jarvis status`, `jarvis doctor`, `jarvis turn "who are you"`, `jarvis workflow list`, `jarvis routine list`, `jarvis say` in **English and Urdu** via free `edge-tts`.

---

## 2. Quick start (this machine)

```bash
cd "/media/hamadullah/Local Disk/Projects/8 JARVIS AI Assistant"

# activate the environment
source .venv/bin/activate

# check installation
jarvis status
jarvis doctor

# one text turn (fast path, no model call)
jarvis turn "who are you" --language en

# speak a line in English / Urdu (free, no API key)
jarvis say "All systems online, sir." --language en --out data/en.mp3
jarvis say "تمام سسٹم آن لائن ہیں، sir۔" --language ur --out data/ur.mp3

# start the full loopback service used by the desktop UI
jarvis run
```

`jarvis run` serves `http://127.0.0.1:8787` with:

| Endpoint | Purpose |
|---|---|
| `GET /health` | status, languages, engine, autonomy level, cost |
| `POST /message` | `{"text":"…","language":"en"|"ur"}` → full turn |
| `POST /speak` | `{"text":"…","language":"en"}` → MP3 bytes |
| `POST /voice` | one mic → STT → agent → TTS cycle |
| `POST /routines` | run any due proactive routines |

---

## 3. Building the desktop app

### Linux prerequisites (needs sudo on your machine)

```bash
sudo apt update
sudo apt install -y libgtk-3-dev libwebkit2gtk-4.1-dev \
  libayatana-appindicator3-dev librsvg2-dev libportaudio2 patchelf
```

`libportaudio2` also fixes microphone input for `sounddevice`.

Then:

```bash
cd desktop
npm install
npm run tauri build
```

Installers appear in `desktop/src-tauri/target/release/bundle/`. On this machine they are already built:

```bash
# Debian/Ubuntu
sudo dpkg -i desktop/src-tauri/target/release/bundle/deb/JARVIS_0.1.0_amd64.deb

# Fedora/RHEL
sudo rpm -i desktop/src-tauri/target/release/bundle/rpm/JARVIS-0.1.0-1.x86_64.rpm

# Any distro — no install needed
chmod +x desktop/src-tauri/target/release/bundle/appimage/JARVIS_0.1.0_amd64.AppImage
desktop/src-tauri/target/release/bundle/appimage/JARVIS_0.1.0_amd64.AppImage
```

**Recommended Linux launcher** (handles the Mesa/EGL issue below and retries with software rendering):

```bash
desktop/launch.sh
```

The app expects the Python bridge on `127.0.0.1:8787`, so start `jarvis run` first.

### `libEGL fatal: did not find extension DRI_Mesa version 1`

This is **not a JARVIS bug**. On this machine it is caused by launching from a **snap terminal** (Alacritty from `/snap/alacritty/185`). Snap injects these into every child shell:

```
LD_LIBRARY_PATH=/snap/alacritty/185/usr/lib/x86_64-linux-gnu/dri
LIBGL_DRIVERS_PATH=/snap/alacritty/185/usr/lib/x86_64-linux-gnu/dri
```

The system EGL loader then loads snap's newer DRI drivers, whose `DRI_Mesa` ABI doesn't match, and WebKit aborts. This was reproduced exactly: setting only `LIBGL_DRIVERS_PATH` to the snap path produces the fatal error; clearing it makes the app start. `LIBGL_ALWAYS_SOFTWARE=1` does **not** help because the poisoned driver path is still used.

Fixes, in order of preference:

1. Just use `desktop/launch.sh` — it removes snap `LIBGL_DRIVERS_PATH`/`LIBVA_DRIVERS_PATH` before launching. The Rust entry point does the same at startup, so direct `jarvis-desktop` launches are also fixed.
2. Clear the variable manually in your terminal:
   ```bash
   unset LIBGL_DRIVERS_PATH LIBVA_DRIVERS_PATH
   jarvis-desktop
   ```
3. Use a non-snap terminal (system Alacritty, GNOME Terminal, XFCE Terminal) or install the `.deb` build:
   ```bash
   sudo dpkg -i desktop/src-tauri/target/release/bundle/deb/JARVIS_0.1.0_amd64.deb
   jarvis-desktop
   ```

Set `JARVIS_KEEP_ENV=1` if you deliberately want the inherited graphics environment preserved.

### macOS

```bash
xcode-select --install
brew install portaudio
cd desktop && npm install && npm run tauri build
```

### Windows

Install Visual Studio Build Tools (C++ workload) and WebView2 Runtime, then:

```powershell
cd desktop
npm install
npm run tauri build
```

### Browser fallback (no native bundle needed)

The built frontend already talks to the Python bridge:

```bash
# terminal 1
source .venv/bin/activate && jarvis run

# terminal 2
cd desktop && npm run preview     # or: npm run dev
```

Open the printed localhost URL. Login/setup/chat will work against the bridge even though it is a web window. (Note: mic permissions depend on the browser.)

---

## 4. First run in the desktop app

1. **Welcome / login** — choose any agent: Claude Code, OpenCode, Codex CLI, Gemini CLI, Hermes or Goose. The app opens a **real terminal** with that agent's login command; interactive OAuth cannot happen in a WebView.
   - Claude Code: `claude login`
   - OpenCode: `opencode auth login`
   - Codex: `codex login` (or `codex login --with-api-key`)
   - Gemini CLI: run `gemini`, then choose *Sign in with Google* in its TUI
2. **AI setup** — click *Run AI setup*. The selected agent runs in plan mode and streams a machine-specific plan. Nothing is installed or overwritten automatically.
3. **Apply** — review the plan; only then copy/apply configs. `jarvis setup --agent claude_code --apply` creates missing config files from the examples.
4. **Main window** — chat/voice panel. Pick English or اردو.

---

## 5. CLI reference

| Command | What it does |
|---|---|
| `jarvis status` | config, engine, tts, autonomy, cost, bridge, agents/workflows/routines |
| `jarvis doctor` | dependency + agent CLI check |
| `jarvis design-voice` | print the ElevenLabs Voice Design prompt |
| `jarvis say TEXT --language en|ur --out FILE.mp3` | synthesise one line |
| `jarvis listen FILE.wav --language en|ur` | transcribe audio (Urdu pinned) |
| `jarvis turn TEXT --language en|ur` | full text turn through the pipeline |
| `jarvis voice --language en|ur` | one microphone → agent → speaker cycle |
| `jarvis setup --agent ID [--apply]` | AI-generated first-run plan |
| `jarvis workflow list` / `jarvis workflow run ID` | deterministic protocols |
| `jarvis routine list` / `jarvis routine run` | scheduled routines |
| `jarvis run` | start the loopback bridge |

---

## 6. Free tier vs premium

**Free (default, zero cost)**
- STT: local `faster-whisper` (first run downloads a model)
- TTS: local Kokoro if running, otherwise free `edge-tts` (`en-GB-RyanNeural`, `ur-PK-AsadNeural`)
- Engine: `hook` mode on your existing agent CLI subscription
- No API keys needed

**Premium (opt-in)**
- Set `ELEVENLABS_API_KEY` and `ELEVENLABS_JARVIS_VOICE_ID` in `.env`
- Run `jarvis design-voice`, create the voice once in ElevenLabs
- In `config/voice.json`: `"tts": {"mode": "premium", …}`
- Same voice ID for `en` and `ur` (Eleven v4 speaks each language natively)

Hard limit: `cost.daily_limit_usd` in `config/jarvis.json` (default $0.50). When reached, metered turns are refused and logged.

---

## 7. Computer use (pointer/keyboard)

```bash
npm i -g @opensymph/open-computer-use
ocu doctor
ocu install-claude-mcp        # or: install-opencode-mcp / install-codex-mcp
```

Then set `config/mcp-servers.json` → `computer-use.enabled = true` and restart. In `config/agents.json` the registry carries the matching install hints.

- macOS 14+: grant **Accessibility** and **Screen Recording** once.
- Windows/Linux: works in a signed-in desktop session; Linux needs AT-SPI2.
- All `click` / `type_text` / `press_key` calls are high risk and require spoken approval.

Optional upgrade: Microsoft Hybrid Computer Use (`AX` + `GUI`, live-target checks) — build instructions in `docs/DESKTOP_APP.md`.

---

## 8. Behaviour, memory and safety

- `autonomy.level = 3` + `silent_mode = true`: routine actions stop asking once learned; high-risk always asks.
- Decisions log: `data/decisions.jsonl`; cost log: `data/cost-ledger.jsonl`; audit: `logs/audit.jsonl`.
- Memory DB: `data/jarvis.db`; editable facts in `data/memory/*.md`.
- Routines and quiet hours: `config/routines.json`.
- Workflows/protocols: `config/workflows.json`.
- Configs are git-ignored; only `*.example.json` files are tracked.

---

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| `PortAudio library not found` | `sudo apt install libportaudio2` (or `brew install portaudio`) |
| `Package gdk-3.0 was not found` during `tauri build` | Install the Linux prerequisites in §3 |
| `esbuild postinstall blocked` | `npm install-scripts approve esbuild` (npm 12), then rebuild |
| Urdu output in Devanagari | Ensure `config/voice.json` → `stt.languages.ur.pin_language = true` |
| "Daily cost limit reached" | Raise `cost.daily_limit_usd` or stay in hook/free-first mode |
| Desktop shows offline | Run `jarvis run` first; bridge is loopback-only |
| TTS fails with connection refused | Kokoro isn't running; free-first falls back to `edge-tts` automatically |
| `cannot find function init in tauri_plugin_global_shortcut` | Use `tauri_plugin_global_shortcut::Builder::new().build()` (fixed in this repo) |
| npm audit warnings about esbuild | Vite upgraded to 8.4.0; audit now reports 0 vulnerabilities |
| `libEGL fatal: did not find extension DRI_Mesa version 1` | See §3: snap terminal leaked `LIBGL_DRIVERS_PATH`; use `desktop/launch.sh` or `unset LIBGL_DRIVERS_PATH` |

---

## 10. Repo

Private GitHub repository: <https://github.com/hamadbijarani/jarvis-voice-agent>
