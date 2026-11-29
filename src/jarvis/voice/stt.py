"""Speech-to-text with a strict en/ur language router.

Urdu is always pinned: auto-detect frequently mislabels Urdu as Hindi and
returns Devanagari, which most Pakistani users cannot read.
"""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass
from typing import Protocol

from ..config import env
from .language import Language, detect_language, normalize_output


@dataclass
class Transcript:
    text: str
    language: Language
    script: str
    engine: str


class Transcriber(Protocol):
    def transcribe(self, audio: bytes, language: Language) -> str: ...


class WhisperTranscriber:
    """faster-whisper; optional dependency, guarded at construction time."""

    def __init__(self, model: str = "large-v3-turbo", device: str = "auto"):
        try:
            from faster_whisper import WhisperModel  # type: ignore
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError("Install the [voice] extra to use Whisper STT") from exc
        self._model = WhisperModel(model, device=device)

    def transcribe(self, audio: bytes, language: Language) -> str:
        import io

        segments, _info = self._model.transcribe(
            io.BytesIO(audio),
            language=language.value,  # pinned, never "auto" for Urdu
            vad_filter=True,
        )
        return " ".join(seg.text.strip() for seg in segments).strip()


class GeminiTranscriber:
    """Fallback for code-switching / difficult Urdu audio."""

    def __init__(self, model: str = "gemini-2.5-pro", api_key: str | None = None):
        self.model = model
        self.api_key = api_key or env("GEMINI_API_KEY")
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is required for the STT fallback")

    def transcribe(self, audio: bytes, language: Language) -> str:
        import base64

        script = "Urdu script" if language is Language.UR else "English"
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "inline_data": {
                                "mime_type": "audio/wav",
                                "data": base64.b64encode(audio).decode("ascii"),
                            }
                        },
                        {
                            "text": (
                                "Transcribe this audio exactly. Output only the "
                                f"transcript in {script}. Do not translate."
                            )
                        },
                    ]
                }
            ]
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
        try:
            return body["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (KeyError, IndexError) as exc:
            raise RuntimeError(f"Unexpected Gemini response: {body!r}") from exc


class LanguageRouter:
    def __init__(self, voice_config: dict):
        self.config = voice_config
        self.stt_config = voice_config.get("stt", {})
        self.output_scripts = self.stt_config.get("output_script", {})
        self._primary: Transcriber | None = None
        self._fallback: Transcriber | None = None

    def _make_primary(self) -> Transcriber:
        if self._primary is None:
            model = str(
                self.stt_config.get("languages", {})
                .get("ur", {})
                .get("model", "large-v3-turbo")
            )
            self._primary = WhisperTranscriber(model=model)
        return self._primary

    def _make_fallback(self) -> Transcriber | None:
        if self._fallback is None:
            cfg = self.stt_config.get("languages", {}).get("ur", {})
            if cfg.get("fallback") != "gemini" or not os.environ.get("GEMINI_API_KEY"):
                return None
            self._fallback = GeminiTranscriber(
                model=str(cfg.get("fallback_model", "gemini-2.5-pro"))
            )
        return self._fallback

    def transcribe(
        self,
        audio: bytes,
        language: Language | None = None,
        use_fallback: bool = True,
        hint_text: str | None = None,
    ) -> Transcript:
        detected = language or detect_language(
            hint_text or self._hint_text(audio),
            default=Language.parse(self.config.get("default_language", "en")),
        )
        lang_cfg = self.stt_config.get("languages", {}).get(detected.value, {})
        try:
            text = self._make_primary().transcribe(audio, detected)
        except Exception:
            fallback = self._make_fallback() if use_fallback and detected is Language.UR else None
            if fallback is None:
                raise
            text = fallback.transcribe(audio, detected)
        script = str(self.output_scripts.get(detected.value, "urdu"))
        return Transcript(
            text=normalize_output(text, detected, script),
            language=detected,
            script=script,
            engine="gemini" if use_fallback and self._fallback else "whisper",
        )

    @staticmethod
    def _hint_text(_audio: bytes) -> str:
        """Audio cannot be language-detected without decoding; callers that have
        a prior text guess should pass `language` explicitly. Empty means default."""
        return ""
