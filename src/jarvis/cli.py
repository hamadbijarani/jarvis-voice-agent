"""Small CLI for inspection and manual runs. No heavy commands are executed here."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from .autonomy import AutonomyController
from .bridge.server import BridgeApp, run_bridge
from .config import Settings
from .cost import BudgetGuard
from .engine import build_engine
from .safety.policy import PolicyEngine
from .voice.language import Language
from .voice.persona import format_for_voice
from .voice.stt import LanguageRouter as STTRouter
from .voice.tts import TTSRouter


def build_app(settings: Settings) -> BridgeApp:
    engine_cfg = settings.engine()
    engine = build_engine(engine_cfg, settings)
    safety = settings.safety()
    audit_path = Path(safety.get("audit_log", "logs/audit.jsonl"))
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    return BridgeApp(
        engine=engine,
        policy=PolicyEngine(safety),
        tts=TTSRouter(settings.voice),
        config=settings.bridge(),
        audit=audit_path.open("a", encoding="utf-8"),
        autonomy=AutonomyController(settings.autonomy()),
        budget=BudgetGuard(settings.cost()),
    )


def cmd_status(settings: Settings, _args: argparse.Namespace) -> int:
    print("JARVIS status")
    print(f"  languages : {', '.join(settings.languages())} (en + ur only)")
    engine = settings.engine()
    print(f"  engine    : {engine.get('provider')} / {engine.get('mode')}")
    print(f"  model     : {engine.get('model')}")
    tts = settings.voice.get("tts", {})
    print(f"  tts       : {tts.get('mode', 'free-first')} / premium={tts.get('primary')}")
    autonomy = AutonomyController(settings.autonomy())
    print(f"  autonomy  : level {autonomy.level}, silent={autonomy.silent_mode}, learn={autonomy.learn}")
    budget = BudgetGuard(settings.cost())
    print(
        f"  cost      : {budget.tier}, spent today ${budget.spent_today():.4f} "
        f"/ ${budget.daily_limit:.2f}"
    )
    ur = settings.voice.get("stt", {}).get("languages", {}).get("ur", {})
    print(f"  ur stt    : {ur.get('engine')} / {ur.get('model')}, pinned={ur.get('pin_language')}")
    print(f"  ur script : {settings.voice.get('stt', {}).get('output_script', {}).get('ur')}")
    bridge = settings.bridge()
    print(f"  bridge    : {bridge.get('host')}:{bridge.get('port')}")
    for label, factory in (
        ("tts adapter", lambda: TTSRouter(settings.voice)._make_primary()),
        ("engine adapter", lambda: build_engine(engine, settings)),
    ):
        try:
            factory()
            print(f"  {label:<10}: available")
        except Exception as exc:  # noqa: BLE001 - diagnostic only
            print(f"  {label:<10}: unavailable ({exc.__class__.__name__}: {exc})")
    return 0


def cmd_say(settings: Settings, args: argparse.Namespace) -> int:
    language = Language.parse(args.language)
    app = build_app(settings)
    audio = app.speak(args.text, language)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(audio)
    print(f"Wrote {len(audio)} bytes to {out}")
    return 0


def cmd_design_voice(settings: Settings, _args: argparse.Namespace) -> int:
    prompts = settings.voice.get("design_prompts", {})
    print("Voice Design prompt — English (use this once in ElevenLabs):\n")
    print(prompts.get("en", ""))
    print("\nUrdu:\n")
    print(prompts.get("ur", ""))
    return 0


def cmd_listen(settings: Settings, args: argparse.Namespace) -> int:
    language = Language.parse(args.language) if args.language else None
    audio = Path(args.wav).read_bytes()
    transcript = STTRouter(settings.voice).transcribe(audio, language=language)
    print(f"[{transcript.language.value} / {transcript.script} / {transcript.engine}]")
    print(transcript.text)
    return 0


def cmd_run(settings: Settings, _args: argparse.Namespace) -> int:
    app = build_app(settings)
    cfg = settings.bridge()
    print(f"Bridge listening on {cfg.get('host')}:{cfg.get('port')} (loopback only)")
    run_bridge(app, str(cfg.get("host", "127.0.0.1")), int(cfg.get("port", 8787)))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="jarvis")
    parser.add_argument("--config-home", default=None, help="JARVIS home directory")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="show configuration and adapter availability")
    sub.add_parser("design-voice", help="print the ElevenLabs Voice Design prompts")

    say = sub.add_parser("say", help="synthesise one spoken line")
    say.add_argument("text")
    say.add_argument("--language", default="en", choices=["en", "ur"])
    say.add_argument("--out", default="data/reply.mp3")

    listen = sub.add_parser("listen", help="transcribe a WAV file")
    listen.add_argument("wav")
    listen.add_argument("--language", default=None, choices=["en", "ur"])

    sub.add_parser("run", help="start the loopback bridge")

    args = parser.parse_args()
    settings = Settings.load(args.config_home)
    handlers = {
        "status": cmd_status,
        "design-voice": cmd_design_voice,
        "say": cmd_say,
        "listen": cmd_listen,
        "run": cmd_run,
    }
    result = handlers[args.command](settings, args)
    if asyncio.iscoroutine(result):  # pragma: no cover - future async commands
        return asyncio.run(result)
    return int(result)


if __name__ == "__main__":
    raise SystemExit(main())
