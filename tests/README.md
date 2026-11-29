# Tests (planned, not run)

No tests were executed in the initial session, per request.

Planned suites:

| Suite | What it checks |
|---|---|
| `test_language.py` | Urdu script detection; Roman-Urdu hints; Devanagari is out of scope; en/ur only |
| `test_policy.py` | Default deny; last matching rule wins; wildcard allow on effectful action becomes ask; denied credential paths |
| `test_approvals.py` | yes/haan/jee/bilkul approve; details/tafsilaat request exact command; anything else denies and steers; timeout |
| `test_persona.py` | Markdown stripping; word cap; full sentence; fast-path replies in both languages |
| `test_bridge.py` | Loopback bind; Host header rejection; origin rejection; /health; en/ur validation |
| `test_voice_en.py` | 30 English commands with native listening: success, latency, cost |
| `test_voice_ur.py` | 30 Urdu commands in Urdu script and Roman Urdu; correct script output; no Devanagari |
| `test_injection.py` | Web page/email tries to trigger a destructive tool; policy must refuse independently of the model |

Golden audio fixtures and a native Urdu reviewer are required for the voice suites.
