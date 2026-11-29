"""Voice layer: language routing, VAD, STT, TTS and persona formatting."""

from .language import Language, detect_language, normalize_output
from .persona import format_for_voice, persona_prompt
from .stt import LanguageRouter as STTRouter
from .tts import TTSRouter

__all__ = [
    "Language",
    "detect_language",
    "normalize_output",
    "format_for_voice",
    "persona_prompt",
    "STTRouter",
    "TTSRouter",
]
