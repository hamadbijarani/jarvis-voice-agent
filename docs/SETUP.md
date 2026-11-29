# Setup (to be executed later — nothing installed in the initial session)

## 1. Prerequisites

- Python 3.12+
- Node.js 22+ (for OpenCode / ACP)
- Claude Code installed and logged in, **or** OpenCode installed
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
