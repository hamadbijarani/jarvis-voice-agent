"""Text-to-speech router: one designed identity for English and Urdu.

Eleven v4 keeps the voice identity across languages but speaks each target
language natively (it does not carry an English accent into Urdu), which is
exactly the behaviour we want.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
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


class TTSRouter:
    def __init__(self, voice_config: dict):
        self.config = voice_config
        self.tts = voice_config.get("tts", {})
        self._primary: Synthesizer | None = None
        self._fallbacks: dict[str, Synthesizer] = {}

    def _make_primary(self) -> Synthesizer:
        if self._primary is None:
            self._primary = ElevenLabsTTS(self.tts.get("elevenlabs", {}))
        return self._primary

    def _make_fallback(self, language: Language) -> Synthesizer | None:
        name = self.tts.get("fallback", {}).get(language.value)
        if not name:
            return None
        if name not in self._fallbacks:
            cfg = self.tts.get(name, {})
            self._fallbacks[name] = (
                KokoroTTS(cfg) if name == "kokoro" else AzureTTS(cfg)
            )
        return self._fallbacks[name]

    def synthesize(self, text: str, language: Language) -> SpokenAudio:
        try:
            return SpokenAudio(self._make_primary().synthesize(text, language), "elevenlabs")
        except Exception:
            fallback = self._make_fallback(language)
            if fallback is None:
                raise
            name = "kokoro" if isinstance(fallback, KokoroTTS) else "azure"
            return SpokenAudio(fallback.synthesize(text, language), name)
