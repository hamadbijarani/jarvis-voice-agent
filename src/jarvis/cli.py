"""CLI for inspection, manual turns, setup and the bridge server."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from .autonomy import AutonomyController
from .config import Settings
from .cost import BudgetGuard
from .engine import build_engine
from .setup.wizard import agents, apply_plan, run_setup
from .voice.language import Language
from .voice.stt import LanguageRouter as STTRouter
from .voice.tts import TTSRouter
from .workflows.engine import WorkflowEngine
from .proactivity.scheduler import Scheduler


def build_core(settings: Settings | None = None):
    from .core import Jarvis

    return Jarvis(settings)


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
    print(f"  cost      : {budget.tier}, spent today ${budget.spent_today():.4f} / ${budget.daily_limit:.2f}")
    ur = settings.voice.get("stt", {}).get("languages", {}).get("ur", {})
    print(f"  ur stt    : {ur.get('engine')} / {ur.get('model')}, pinned={ur.get('pin_language')}")
    bridge = settings.bridge()
    print(f"  bridge    : {bridge.get('host')}:{bridge.get('port')}")
    print(f"  agents    : {', '.join(a['id'] for a in agents().get('agents', []))}")
    print(f"  workflows : {len(WorkflowEngine().workflows)}")
    print(f"  routines  : {len(Scheduler().routines)}")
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


def cmd_design_voice(settings: Settings, _args: argparse.Namespace) -> int:
    prompts = settings.voice.get("design_prompts", {})
    print("Voice Design prompt — English (use this once in ElevenLabs):\n")
    print(prompts.get("en", ""))
    print("\nUrdu:\n")
    print(prompts.get("ur", ""))
    return 0


def cmd_say(settings: Settings, args: argparse.Namespace) -> int:
    core = build_core(settings)
    try:
        audio = core.speak(args.text, Language.parse(args.language))
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(audio)
        print(f"Wrote {len(audio)} bytes to {out}")
    finally:
        asyncio.run(core.shutdown())
    return 0


def cmd_listen(settings: Settings, args: argparse.Namespace) -> int:
    core = build_core(settings)
    try:
        language = Language.parse(args.language) if args.language else None
        audio = Path(args.wav).read_bytes()
        transcript = core.stt.transcribe(audio, language=language)
        print(f"[{transcript.language.value} / {transcript.script} / {transcript.engine}]")
        print(transcript.text)
    finally:
        asyncio.run(core.shutdown())
    return 0


def cmd_turn(settings: Settings, args: argparse.Namespace) -> int:
    core = build_core(settings)

    async def run() -> None:
        try:
            result = await core.handle_text(args.text, Language.parse(args.language))
            print(result.spoken or result.text)
            if result.requires_approval:
                print("(waiting for spoken approval on the next turn)")
        finally:
            await core.shutdown()

    asyncio.run(run())
    return 0


def cmd_voice(settings: Settings, args: argparse.Namespace) -> int:
    core = build_core(settings)

    async def run() -> None:
        try:
            result = await core.handle_voice_once(
                Language.parse(args.language) if args.language else None
            )
            print(result.spoken or result.text)
        finally:
            await core.shutdown()

    asyncio.run(run())
    return 0


def cmd_setup(settings: Settings, args: argparse.Namespace) -> int:
    registry = agents()
    plan = run_setup(args.agent)
    print(plan)
    if args.apply:
        created = apply_plan(Path.cwd(), settings.__dict__, confirm=True)
        print("Created:", ", ".join(created) or "nothing (files already exist)")
    return 0


def cmd_doctor(settings: Settings, _args: argparse.Namespace) -> int:
    modules = {
        "faster-whisper": "faster_whisper",
        "sounddevice": "sounddevice",
        "edge-tts": "edge_tts",
        "Claude Agent SDK": "claude_agent_sdk",
    }
    for label, module in modules.items():
        try:
            __import__(module)
            print(f"  {label:<20}: installed")
        except Exception as exc:  # noqa: BLE001 - diagnostic only
            print(f"  {label:<20}: unavailable ({exc})")
    for agent in agents().get("agents", []):
        import shutil

        found = shutil.which(agent["binary"]) is not None
        print(f"  {agent['name']:<20}: {'found' if found else 'missing'}")
    return 0


def cmd_workflow(settings: Settings, args: argparse.Namespace) -> int:
    engine = WorkflowEngine()
    if args.action == "list":
        for wf in engine.workflows.values():
            print(f"{wf.id}: {', '.join(wf.phrases)} ({len(wf.steps)} steps)")
        return 0
    workflow = engine.workflows.get(args.id)
    if not workflow:
        print(f"Unknown workflow: {args.id}")
        return 1
    core = build_core(settings)

    async def run() -> None:
        try:
            summary = await engine.run(workflow, lambda tool, cmd: asyncio.sleep(0, result=True))  # type: ignore[arg-type]
            print(summary)
        finally:
            await core.shutdown()

    asyncio.run(run())
    return 0


def cmd_routine(settings: Settings, args: argparse.Namespace) -> int:
    scheduler = Scheduler()
    for routine in scheduler.routines:
        state = "on" if routine.enabled else "off"
        print(f"{routine.id}: {routine.at.strftime('%H:%M')} [{state}] {routine.prompt}")
    if args.action == "run" or args.run:
        core = build_core(settings)

        async def run() -> None:
            try:
                for result in await core.run_due_routines():
                    print(result.spoken or result.text)
            finally:
                await core.shutdown()

        asyncio.run(run())
    return 0


def cmd_run(settings: Settings, _args: argparse.Namespace) -> int:
    core = build_core(settings)
    cfg = settings.bridge()
    print(f"Bridge listening on {cfg.get('host')}:{cfg.get('port')} (loopback only)")
    core.run()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="jarvis")
    parser.add_argument("--config-home", default=None, help="JARVIS home directory")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="show configuration and adapter availability")
    sub.add_parser("design-voice", help="print the ElevenLabs Voice Design prompts")
    sub.add_parser("doctor", help="check optional dependencies and agent CLIs")

    say = sub.add_parser("say", help="synthesise one spoken line")
    say.add_argument("text")
    say.add_argument("--language", default="en", choices=["en", "ur"])
    say.add_argument("--out", default="data/reply.mp3")

    listen = sub.add_parser("listen", help="transcribe a WAV file")
    listen.add_argument("wav")
    listen.add_argument("--language", default=None, choices=["en", "ur"])

    turn = sub.add_parser("turn", help="send one text turn through the full pipeline")
    turn.add_argument("text")
    turn.add_argument("--language", default="en", choices=["en", "ur"])

    voice = sub.add_parser("voice", help="one microphone → agent → speaker cycle")
    voice.add_argument("--language", default=None, choices=["en", "ur"])

    setup = sub.add_parser("setup", help="ask an agent CLI for a first-run plan")
    setup.add_argument("--agent", default="claude_code")
    setup.add_argument("--apply", action="store_true", help="create missing config files after confirmation")

    wf = sub.add_parser("workflow", help="list or run deterministic protocols")
    wf.add_argument("action", choices=["list", "run"])
    wf.add_argument("id", nargs="?", default=None)

    routine = sub.add_parser("routine", help="list routines and optionally run due ones")
    routine.add_argument("action", nargs="?", default="list", choices=["list", "run"])
    routine.add_argument("--run", action="store_true", help=argparse.SUPPRESS)

    sub.add_parser("run", help="start the loopback bridge")

    args = parser.parse_args()
    settings = Settings.load(args.config_home)
    handlers: dict[str, Any] = {
        "status": cmd_status,
        "design-voice": cmd_design_voice,
        "doctor": cmd_doctor,
        "say": cmd_say,
        "listen": cmd_listen,
        "turn": cmd_turn,
        "voice": cmd_voice,
        "setup": cmd_setup,
        "workflow": cmd_workflow,
        "routine": cmd_routine,
        "run": cmd_run,
    }
    result = handlers[args.command](settings, args)
    if asyncio.iscoroutine(result):  # pragma: no cover
        return asyncio.run(result)
    return int(result)


if __name__ == "__main__":
    raise SystemExit(main())
