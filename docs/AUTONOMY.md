# Autonomy and cost — two hard requirements

These are **product requirements**, not optional features:

1. **Minimal user interaction.** The assistant learns the user's behaviour and takes decisions accordingly. It should not ask about routine, low-risk matters forever.
2. **Minimum or zero cost.** The default path must work with little or no money. Paid services are opt-in upgrades, never required to boot.

## 1. Autonomy levels

| Level | Name | Behaviour |
|---:|---|---|
| 0 | Manual | Every turn needs an explicit instruction. |
| 1 | Assisted | Read-only work is autonomous; every effectful action is confirmed. |
| 2 | Guided | Learned low-risk actions run silently; new/medium actions are confirmed once. |
| 3 | Proactive **(default target)** | Learns preferences and routines, acts on known low-risk patterns, asks only for high-risk or genuinely ambiguous actions, offers briefings and reminders. |
| 4 | Delegated | Broad autonomy inside a strict policy envelope; still never bypasses safety rules. |

The level is configurable (`autonomy.level`) and must be ratcheted up only after the decision log shows reliable behaviour. Safety is independent of level: `deny` always denies.

## 2. How it learns

- **Decision log** (`data/decisions.jsonl`): every action, its risk, policy effect, whether we asked, and the user's answer.
- **Ask once, then remember:** if the user approves the same low/medium-risk action pattern, similar future actions proceed silently. Set `ask_once_per_action: true`.
- **Corrections are signal:** "no, put that in drafts instead" is stored as a correction and resets the learned approval for that action. This follows the `backtalk` pattern where a denial steers the agent rather than just stopping it.
- **Routines:** repeated timings and phrasings become scheduled routines (morning briefing, reminders), opt-in.
- **Confidence gate:** low confidence (< 0.6) or code-switched ambiguity triggers a question regardless of learned approvals.
- **Quiet hours / max questions:** never interrupt more than `max_questions_per_day` times; batch questions into one status report.

## 3. Decision rules

```
policy DENY                     -> refuse, no question, log
risk HIGH (delete/send/pay/power/install)
                                -> always ask in words, name the exact action
risk MEDIUM, not learned        -> ask once; remember the answer
risk MEDIUM, learned & confident-> act silently, announce briefly if silent_mode is off
risk LOW / read-only            -> act silently
ambiguous or low confidence     -> ask, even if previously learned
```

`silent_mode: true` means low/medium actions produce no chatter; the assistant reports results in a short status line only when something changed. This is the "minimal interaction" experience.

## 4. Cost tiers

| Tier | STT | TTS | Engine | Cost |
|---|---|---|---|---|
| **Free-first (default)** | local faster-whisper | `edge-tts` neural voices (free, no key): `en-GB-RyanNeural` / `ur-PK-AsadNeural`; Kokoro `bm_lewis` locally for English | interactive Claude Code hook mode, or a local Ollama model for routing/fast paths | **zero additional spend** |
| Premium (opt-in) | Gemini fallback for hard code-switching | ElevenLabs designed JARVIS-style voice, one ID for en + ur | headless Agent SDK / OpenCode via ACP | metered |

The free tier accepts an identity compromise: the voice is *close* to the butler register (Kokoro `bm_lewis` / `en-GB-RyanNeural`) rather than the exact designed voice. The premium tier is the same architecture with a better voice and stronger model.

## 5. Budget guard

`cost.daily_limit_usd` defaults to a small non-zero value (e.g. `0.50`) rather than unlimited, and `cost.never_charge_without_notice` is true. Before a metered turn:

1. estimate the cost,
2. check today's ledger,
3. if the limit would be exceeded, route to the local/free tier and tell the user once,
4. never silently upgrade to a paid model or provider.

Every metered call is written to `data/cost-ledger.jsonl` with provider, model, tokens and cost.

## 6. Acceptance criteria for this requirement

- Starting the project requires no API key and spends no money.
- English and Urdu voice I/O work on the free tier.
- A routine approved action is not asked about again unless it changes or confidence drops.
- A high-risk action is always confirmed, at every autonomy level.
- Cost never exceeds the configured daily limit without an explicit user decision.
