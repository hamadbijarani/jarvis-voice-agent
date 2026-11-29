"""The orchestration core: one turn from voice/text to engine to voice.

This is the piece that ties the voice layer, the selected agent engine, the
policy gate, behaviour learning, cost guard, memory and workflows together.
"""
from __future__ import annotations

import asyncio
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

from .autonomy import AutonomyController
from .bridge.server import BridgeApp, run_bridge
from .computer_use.controller import ComputerUse
from .config import Settings
from .cost import BudgetGuard
from .engine import build_engine
from .mcp.client import MCPManager
from .memory.store import MemoryStore
from .proactivity.scheduler import Scheduler
from .router import IntentRouter
from .safety.approvals import ApprovalRequest, SpokenApproval, Utterance
from .safety.policy import Effect, PolicyEngine
from .voice.audio import AudioIO
from .voice.language import Language
from .voice.persona import format_for_voice
from .voice.stt import LanguageRouter as STTRouter
from .voice.tts import TTSRouter
from .voice.vad import VADConfig, EnergyVAD
from .voice.wake import WakeWordDetector
from .workflows.engine import WorkflowEngine

Delta = Callable[[str], None]


@dataclass
class TurnResult:
    text: str
    spoken: str = ""
    language: str = "en"
    source: str = "engine"
    requires_approval: bool = False
    error: str = ""

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class Jarvis:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings.load()
        safety = self.settings.safety()
        self.policy = PolicyEngine(safety)
        self.approval = SpokenApproval(safety.get("spoken_approval", {}))
        self.autonomy = AutonomyController(self.settings.autonomy())
        self.budget = BudgetGuard(self.settings.cost())

        memory_cfg = self.settings.memory()
        self.memory = MemoryStore(
            memory_cfg.get("db", "data/jarvis.db"),
            memory_cfg.get("path", "data/memory"),
            int(memory_cfg.get("recent_days", 2)),
            int(memory_cfg.get("summary_days", 13)),
        )

        self.tts = TTSRouter(self.settings.voice)
        self.stt = STTRouter(self.settings.voice)
        self.vad = EnergyVAD(VADConfig.from_dict(self.settings.voice.get("vad", {})))
        self.audio = AudioIO(self.settings.voice.get("vad", {}))
        self.wake = WakeWordDetector.from_settings(self.settings.jarvis)

        self.workflows = WorkflowEngine()
        self.router = IntentRouter(
            self.workflows,
            bool(self.settings.jarvis.get("fast_path", {}).get("enabled", True)),
        )
        self.mcp = MCPManager(policy=self.policy)
        self.computer_use = ComputerUse(self.mcp)
        self.scheduler = Scheduler()
        self.engine = build_engine(self.settings.engine(), self.settings)

        audit_path = Path(safety.get("audit_log", "logs/audit.jsonl"))
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        self.audit_file = audit_path.open("a", encoding="utf-8")
        self.pending: ApprovalRequest | None = None

    def audit(self, event: str, **fields: Any) -> None:
        payload = {"event": event, **fields}
        self.audit_file.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self.audit_file.flush()

    # ---------- approval handling ----------

    def _ask(self, action: str, resource: str, command: str, language: Language) -> str:
        request = ApprovalRequest(
            action=action,
            description=resource,
            exact_command=command,
            language=language,
        )
        self.pending = request
        self.autonomy.record_ask(action, language)
        self.audit("approval_requested", action=action, resource=resource)
        return self.approval.prompt(request)

    async def _resolve_pending(self, text: str, language: Language) -> str | None:
        request = self.pending
        if request is None:
            return None
        verdict = self.approval.interpret(text, request)
        if verdict is Utterance.APPROVE:
            self.autonomy.learn_approval(request.action, request.description, language)
            self.pending = None
            self.audit("approval_granted", action=request.action)
            return f"Understood. Proceeding with: {request.description}."
        if verdict is Utterance.DETAILS:
            self.audit("approval_details", action=request.action)
            return self.approval.details(request)
        self.autonomy.learn_correction(request.action, text, language)
        self.pending = None
        self.audit("approval_denied", action=request.action, correction=text)
        return self.approval.correction(text)

    # ---------- one text turn ----------

    async def handle_text(
        self,
        text: str,
        language: Language | None = None,
        on_delta: Delta | None = None,
    ) -> TurnResult:
        language = language or self.settings.jarvis.get("assistant", {}).get("default_language", "en")
        language = Language.parse(str(language))
        text = text.strip()
        if not text:
            return TurnResult("", "", language.value, "empty")

        corrected = await self._resolve_pending(text, language)
        if corrected is not None:
            text = corrected
        elif self.pending is not None:
            prompt = self.approval.details(self.pending)
            return TurnResult(prompt, prompt, language.value, "approval", True)

        decision = self.policy.decide("message", "user-input")
        if decision.effect is Effect.DENY:
            self.audit("message_denied", input=text)
            return TurnResult("That request is not permitted.", "That request is not permitted.", language.value, "policy", error="denied")

        if not self.budget.allow():
            self.audit("budget_blocked")
            return TurnResult(
                "The daily cost limit has been reached. I can continue with local tools only.",
                "The daily cost limit has been reached. I can continue with local tools only.",
                language.value,
                "budget",
                error="budget",
            )

        route = self.router.route(text, language)
        if route.kind == "fast":
            spoken = route.payload
            self.audit("fast_path", input=text)
            return TurnResult(spoken, spoken, language.value, "fast")

        if route.kind == "workflow":
            workflow = route.payload
            high_risk = [s for s in workflow.steps if s.risk == "high"]
            if high_risk:
                step = high_risk[0]
                prompt = self._ask(step.tool, workflow.id, json.dumps(step.arguments), language)
                return TurnResult(prompt, prompt, language.value, "workflow", True)
            summary = await self.workflows.run(
                workflow,
                lambda tool, command: asyncio.sleep(0, result=True),  # type: ignore[arg-type]
            )
            self.audit("workflow", id=workflow.id)
            return TurnResult(summary, format_for_voice(summary, language), language.value, "workflow")

        reply = await self.engine.send(text, on_delta)
        for call in reply.tool_calls:
            tool_decision = self.policy.decide(call.name, json.dumps(call.arguments))
            if tool_decision.effect is Effect.DENY:
                self.audit("tool_denied", tool=call.name)
                continue
            if tool_decision.effect is Effect.ASK and self.autonomy.should_ask(
                call.name, tool_decision.effect.value
            ):
                prompt = self._ask(call.name, call.arguments.get("path", call.name), json.dumps(call.arguments), language)
                return TurnResult(prompt, prompt, language.value, "approval", True)
            self.autonomy.learn_approval(call.name, json.dumps(call.arguments), language)

        spoken = format_for_voice(reply.text, language)
        self.memory.append_daily(f"{language.value}: {text} -> {reply.text[:200]}")
        self.budget.record(self.settings.engine().get("provider", "claude_code"), str(self.settings.engine().get("model", "")), 0.0)
        self.audit("message", input=text, tools=[c.name for c in reply.tool_calls], session_id=reply.session_id)
        return TurnResult(reply.text, spoken, language.value, "engine")

    # ---------- voice ----------

    async def handle_voice_once(self, language: Language | None = None) -> TurnResult:
        audio = self.audio.capture(vad=self.vad)
        transcript = self.stt.transcribe(audio, language=language)
        result = await self.handle_text(
            self.wake.clean(transcript.text, transcript.language),
            transcript.language,
        )
        if result.spoken:
            self.audio.play(self.tts.synthesize(result.spoken, transcript.language).data)
        return result

    def speak(self, text: str, language: Language = Language.EN) -> bytes:
        return self.tts.synthesize(format_for_voice(text, language), language).data

    async def run_due_routines(self) -> list[TurnResult]:
        results = []
        for routine in self.scheduler.due():
            results.append(await self.handle_text(routine.prompt, Language.EN))
            self.scheduler.mark(routine.id)
        return results

    # ---------- lifecycle ----------

    def run(self) -> None:
        cfg = self.settings.bridge()
        app = BridgeApp(self, cfg)
        self.audit("bridge_start", host=cfg.get("host"), port=cfg.get("port"))
        run_bridge(app, str(cfg.get("host", "127.0.0.1")), int(cfg.get("port", 8787)))

    async def shutdown(self) -> None:
        await self.engine.close()
        await self.mcp.close_all()
        self.memory.close()
        self.audit_file.close()
