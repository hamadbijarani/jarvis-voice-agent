"""Text-to-speech router: one designed identity for English and Urdu.

Eleven v4 keeps the voice identity across languages but speaks each target
language natively (it does not carry an English accent into Urdu), which is
exactly the behaviour we want.
"""
from __future__ import annotations

import asyncio
import json
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from ..config import env
from .language import Language, voice_language_code


@dataclass
class SpokenAudio:
    data: bytes
    provider: str
    content_type: str = "audio/mpeg"


class Synthesizer(Protocol):
    def synthesize(self, text: str, language: Language) -> bytes: ...


class ElevenLabsTTS:
    BASE = "https://api.elevenlabs.io/v1/text-to-speech"

    def __init__(self, config: dict):
        self.config = config
        self.api_key = env("ELEVENLABS_API_KEY")
        self.voice_id = env(config.get("voice_id_env", "ELEVENLABS_JARVIS_VOICE_ID"))
        self.model = str(config.get("model", "eleven_v4_turbo"))
        self.stability = float(config.get("stability", 0.75))
        self.similarity = float(config.get("similarity", 0.8))
        if not self.api_key or not self.voice_id:
            raise RuntimeError(
                "ELEVENLABS_API_KEY and ELEVENLABS_JARVIS_VOICE_ID are required; "
                "design the voice once as described in docs/VOICE.md"
            )

    def synthesize(self, text: str, language: Language) -> bytes:
        body = {
            "text": text,
            "model_id": self.model,
            "language_code": voice_language_code(language, {"tts": self.config}),
            "voice_settings": {
                "stability": self.stability,
                # API field name is similarity_boost; docs call it Similarity.
                "similarity_boost": self.similarity,
            },
        }
        req = urllib.request.Request(
            f"{self.BASE}/{self.voice_id}",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "xi-api-key": self.api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            return response.read()


class KokoroTTS:
    """OpenAI-compatible local endpoint. English only (British `bm_lewis`)."""

    def __init__(self, config: dict):
        self.endpoint = str(config.get("endpoint", "http://127.0.0.1:8880/v1")).rstrip("/")
        self.voice = str(config.get("en_voice", "bm_lewis"))

    def synthesize(self, text: str, language: Language) -> bytes:
        if language is not Language.EN:
            raise RuntimeError("Kokoro fallback has no Urdu voice; use Azure instead")
        body = {"model": "kokoro-82m", "voice": self.voice, "input": text}
        req = urllib.request.Request(
            f"{self.endpoint}/audio/speech",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            return response.read()


class AzureTTS:
    """Loopback-safe REST synthesis for the Urdu offline fallback."""

    def __init__(self, config: dict):
        self.key = env(str(config.get("key_env", "AZURE_SPEECH_KEY")))
        self.region = env(str(config.get("region_env", "AZURE_SPEECH_REGION")))
        self.voice = str(config.get("ur_voice", "ur-PK-AsadNeural"))
        if not self.key or not self.region:
            raise RuntimeError("AZURE_SPEECH_KEY and AZURE_SPEECH_REGION are required")

    def synthesize(self, text: str, language: Language) -> bytes:
        from xml.sax.saxutils import escape

        ssml = (
            "<speak version='1.0' xml:lang='ur-PK'>"
            f"<voice name='{self.voice}'>{escape(text)}</voice></speak>"
        )
        req = urllib.request.Request(
            f"https://{self.region}.tts.speech.microsoft.com/cognitiveservices/v1",
            data=ssml.encode("utf-8"),
            headers={
                "Ocp-Apim-Subscription-Key": self.key,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            return response.read()


class EdgeTTS:
    """Free Microsoft neural voices via edge-tts — no API key required.

    English: en-GB-RyanNeural (close to the butler register).
    Urdu:    ur-PK-AsadNeural (free Urdu voice; identity differs from premium).
    """

    def __init__(self, config: dict):
        self.voices = dict(
            config.get("voices", {"en": "en-GB-RyanNeural", "ur": "ur-PK-AsadNeural"})
        )

    def synthesize(self, text: str, language: Language) -> bytes:
        try:
            import edge_tts  # type: ignore
        except ImportError as exc:  # pragma: no cover - optional extra
            raise RuntimeError("Install the [voice] extra to use free edge-tts voices") from exc

        voice = str(self.voices.get(language.value, self.voices.get("en", "en-GB-RyanNeural")))

        async def run() -> bytes:
            tmp = Path(tempfile.mkstemp(suffix=".mp3")[1])
            try:
                await edge_tts.Communicate(text, voice).save(str(tmp))
                return tmp.read_bytes()
            finally:
                tmp.unlink(missing_ok=True)

        return asyncio.run(run())


class TTSRouter:
    """Two tiers: `free-first` (default, zero spend) and `premium` (ElevenLabs)."""

    def __init__(self, voice_config: dict):
        self.config = voice_config
        self.tts = voice_config.get("tts", {})
        self.mode = str(self.tts.get("mode", "free-first"))
        self.free = dict(self.tts.get("free", {}))
        self._cache: dict[str, Synthesizer] = {}

    def _make(self, name: str) -> Synthesizer:
        if name not in self._cache:
            cfg = self.tts.get(name, {})
            factories = {
                "elevenlabs": ElevenLabsTTS,
                "kokoro": KokoroTTS,
                "edge": EdgeTTS,
                "azure": AzureTTS,
            }
            if name not in factories:
                raise RuntimeError(f"Unknown TTS provider: {name}")
            self._cache[name] = factories[name](cfg)
        return self._cache[name]

    def _make_primary(self) -> Synthesizer:
        name = (
            self.free.get("en", "edge")
            if self.mode == "free-first"
            else "elevenlabs"
        )
        return self._make(str(name))

    def synthesize(self, text: str, language: Language) -> SpokenAudio:
        preferred = self.tts.get("fallback", {}).get(language.value)
        if self.mode == "free-first":
            candidates = [
                self.free.get(language.value),
                self.free.get("en"),
                preferred,
                "elevenlabs",
            ]
        else:
            candidates = ["elevenlabs", self.free.get(language.value), preferred]
        errors: list[str] = []
        for name in candidates:
            if not name:
                continue
            try:
                return SpokenAudio(self._make(str(name)).synthesize(text, language), str(name))
            except Exception as exc:  # noqa: BLE001 - try the next tier
                errors.append(f"{name}: {exc.__class__.__name__}: {exc}")
        raise RuntimeError("No TTS provider available: " + " | ".join(errors))
