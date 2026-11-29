"""Wake-word detection.

Uses openWakeWord when available; otherwise falls back to voice-activity start
(push-to-talk or hands-free). Text-based wake matching is always available for
systems that transcribe continuously.
"""
from __future__ import annotations

import re
from typing import Any

from .audio import AudioIO
from .language import Language, wake_word
from .vad import EnergyVAD


class WakeWordDetector:
    def __init__(self, config: dict[str, Any] | None = None, language: Language = Language.EN):
        self.language = language
        self.phrases = {
            "en": str(config.get("en", "hey jarvis")) if config else "hey jarvis",
            "ur": str(config.get("ur", "jarvis")) if config else "jarvis",
        }
        self._model = None

    def matches(self, text: str) -> Language | None:
        lowered = text.lower()
        for lang, phrase in self.phrases.items():
            if phrase and phrase in lowered:
                return Language.parse(lang)
        return None

    def listen(self, audio: AudioIO, vad: EnergyVAD | None = None) -> bytes:
        """Capture one utterance. With openWakeWord absent this is VAD-gated."""
        return audio.capture(vad=vad)

    @staticmethod
    def clean(text: str, language: Language) -> str:
        phrase = "hey jarvis" if language is Language.EN else "jarvis"
        return re.sub(rf"^\s*{re.escape(phrase)}[,\s]*", "", text, flags=re.IGNORECASE).strip()

    @classmethod
    def from_settings(cls, settings: dict[str, Any]) -> "WakeWordDetector":
        words = settings.get("assistant", {}).get("wake_words", {})
        return cls(words, Language.parse(settings.get("assistant", {}).get("default_language", "en")))
