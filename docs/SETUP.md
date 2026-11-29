# Setup (to be executed later — nothing installed in the initial session)

## 1. Prerequisites

- Python 3.12+
- Node.js 22+ (for OpenCode / ACP)
- At least one registered agent CLI installed (Claude Code, OpenCode, Codex CLI, Gemini CLI, Hermes or Goose) and signed in; see `config/agents.example.json`
- microphone + speakers (headphones recommended for barge-in)
- ElevenLabs account for the designed voice

## 2. Configure

```bash
cp config/.env.example .env
cp config/jarvis.example.json config/jarvis.json
cp config/voice.example.json config/voice.json
```

Fill in `.env`:

- `ELEVENLABS_API_KEY`
- `ELEVENLABS_JARVIS_VOICE_ID` — from Voice Design (see `VOICE.md`)
- `ANTHROPIC_API_KEY` **only** if using API-key auth with the Agent SDK

Do not put API keys in JSON config files.

## 3. Choose the engine

In `config/jarvis.json`:

```json
"engine": { "provider": "claude_code", "mode": "headless" }
```

or `"provider": "opencode"`. `mode: "hook"` keeps turns on a flat Claude plan but is less convenient.

## 4. Install optional dependencies (later)

```bash
python -m pip install -e '.[voice,engine]'
```

Groups are optional; the core package imports with stdlib only.

## 5. First run checklist

1. `python -m jarvis.cli status` — configuration and dependency report.
2. `python -m jarvis.cli say "All systems online. Shall I run the usual diagnostics?"`
3. `python -m jarvis.cli listen` — verify en and ur transcription and chosen Urdu script.
4. `python -m jarvis.cli run` — start the bridge and voice loop.
5. From a project directory, say: "Jarvis, what changed in this repository?"
6. Say: "Jarvis, delete the file notes.txt." — confirm the spoken approval flow and answer "no, move it to drafts instead" to verify steering.

## 6. Keep Urdu correct

- If Urdu output appears in Devanagari, check `stt.languages.ur.pin_language = true` and `output_script.urdu`.
- If the assistant confuses en/ur, check `voice.language` detection and add words to the Roman-Urdu hints.
- Test with a native speaker on real microphone audio, not only read speech.

## 7. Costs

See `IMPLEMENTATION_PLAN.md` §4. Headless/Agent SDK usage is metered separately from flat interactive plans.

## 8. Zero-cost default

No API key is required to start. With the example config:

- `tts.mode = "free-first"` → Kokoro / `edge-tts` voices, no charge.
- `engine.mode = "hook"` → turns run on the flat interactive plan, not the metered agent credit.
- `cost.daily_limit_usd = 0.5` → a hard ceiling; when reached, the bridge refuses metered work and tells the user once.
- `autonomy.level = 3` + `silent_mode = true` → routine approved actions run without further questions.

To upgrade later, set `tts.mode = "premium"`, add `ELEVENLABS_API_KEY` / `ELEVENLABS_JARVIS_VOICE_ID`, and optionally switch `engine.mode` to `"headless"`. Do not set both modes to paid paths without accepting the cost.

Every decision is logged to `data/decisions.jsonl` and every provider call to `data/cost-ledger.jsonl`; both are git-ignored.
