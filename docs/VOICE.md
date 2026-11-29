# Voice design and speech layer (English + Urdu)

## 1. The target register

JARVIS is **not** a robot voice. The defining properties are:

- Modern Received Pronunciation / Standard Southern British for English
- Narrow pitch range; calm, unflappable, almost no emotional swing
- Measured pace; every sentence completed fully
- Dry, deadpan wit delivered with total seriousness
- A person being *extremely efficient*, not a machine pretending to be a person

Half the illusion lives in the script: formal status reports, "sir" or the user's name, British spelling, full stops instead of exclamation marks, and one dry aside at the end. See `voice/persona.py`.

## 2. Legal boundary

- **Do not clone Paul Bettany's voice.** ElevenLabs blocks celebrity/high-risk voices; Professional Voice Clones are own-voice only; its Prohibited Use Policy forbids replicating another person's voice without consent and forbids implying endorsement.
- **Do not use movie audio** as a clone reference.
- Use **Voice Design**: a new voice described in words. Call it "JARVIS-inspired", never an official Marvel product.

## 3. Designing the voice (one time)

In ElevenLabs: Voices → My Voices → Add a new voice → Voice Design. Paste the prompt below, generate, keep the best of the three previews, save it, then put the resulting `voice_id` in `.env` as `ELEVENLABS_JARVIS_VOICE_ID`.

### Voice design prompt — English (primary)

```
Native British English (Modern Received Pronunciation, Standard Southern British).
Male, 40–45. High quality.
Persona: unfailingly composed digital butler. Emotion: calm, precise, dryly amused.
Deep, resonant baritone-tenor with a narrow pitch range, non-rhotic RP clarity and
crisp plosives. Measured, unhurried pacing; completes every sentence fully; minimal
emotional inflection, with a trace of dry warmth on the final clause.
```

### Why there is no separate "Urdu voice design"

Do **not** describe a British accent in Urdu. That produces a parody. **Use the same designed voice ID** and switch only `language_code` to `ur`.

Eleven v4 behaviour (verified from the official docs on 2026-11-29):

- When generating in the same language as the reference voice, the accent is preserved.
- When generating in a **different** language, v4 produces fluent, natural speech in the target language — it deliberately does **not** carry the original accent over.
- Voice identity (timbre, cadence, delivery) is still preserved; `similarity` controls how closely.

That is exactly the desired outcome: same JARVIS *presence*, fluent native Urdu.

### Settings for Eleven v4 / v4 Turbo

v4 uses **Stability** and **Similarity** (style exaggeration belongs to older models):

| Setting | Value | Effect |
|---|---:|---|
| Stability | `0.75` | Consistent, controlled delivery; no erratic emotion |
| Similarity | `0.80` | Keeps the designed identity without sounding strained |
| Model | `eleven_v4_turbo` for conversation, `eleven_v4` for quality | Turbo ≈100 ms class latency |

## 4. Language coverage

| Language | TTS primary | TTS offline fallback | STT primary | STT fallback |
|---|---|---|---|---|
| English (`en`) | ElevenLabs designed voice, `en` | Kokoro `bm_lewis` (British male) | faster-whisper `large-v3-turbo` | — |
| Urdu (`ur`) | **same** ElevenLabs voice, `ur` | Azure `ur-PK-AsadNeural` | Whisper pinned `language='ur'` | Gemini 2.5 Pro |

**Hindi is intentionally absent** from detection, profiles and prompts.

## 5. Speech recognition rules

1. **Always pin Urdu.** With auto-detect, Whisper often decides Urdu speech is Hindi and writes Devanagari, which most Pakistani users do not read.
2. **Choose the output script deliberately.** `config/voice.example.json` sets `stt.output_script.urdu = "urdu"`; change to `"roman"` for Roman Urdu, which is how people actually type on WhatsApp.
3. **Code-switching is the hard case.** Published results: Whisper-large-v3 WER 28.9% clean vs **53.2% with code-switching**; Gemini 2.5 Pro 2.3% / 2.8%. Switch-point errors exceed 0.93 in compact models. Route ambiguous or high-stakes turns to the stronger recognizer.
4. **Fine-tuned options** (optional): Urdu Sukhan ASR v1 (~39% fewer word errors on Urdu sets), or `Trelis/tara` for Hindi-English (out of scope here, listed only for context).
5. **Confirm high-stakes fields.** Money, medicine, addresses and times are re-read before any action.

## 6. Barge-in and echo

- Default: half-duplex — mic muted while speaking. Safe with speakers; cannot interrupt mid-sentence.
- Headphones: full duplex, barge-in works.
- Energy VAD is local and instant; a spoken interruption stops TTS immediately.
- Push-to-talk is supported for noisy rooms.

## 7. Reply length

Voice replies are short by default (`persona.py` caps at ~60 words). Long answers are offered as a card/log instead of being read aloud.

## 8. Free-first tier (zero cost)

The default `tts.mode = "free-first"` uses, in order:

1. English: local **Kokoro `bm_lewis`** (British male, the closest free butler register), then free `edge-tts` `en-GB-RyanNeural`.
2. Urdu: free `edge-tts` **`ur-PK-AsadNeural`** (no API key), then Azure if configured.
3. Only if all free options fail, and only with user notice, ElevenLabs.

This tier deliberately trades exact voice identity for zero spend. Set `tts.mode = "premium"` to reverse the order and always use the designed ElevenLabs voice. See [AUTONOMY.md](AUTONOMY.md) §4.
