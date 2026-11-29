"""Language detection and script normalisation.

Only English and Urdu are supported. Hindi is intentionally out of scope.
"""
from __future__ import annotations

import re
from enum import Enum

URDU_SCRIPT = re.compile(r"[\u0600-\u06ff]")

# Common Roman-Urdu words. These are hints, not a classifier; ambiguous short
# utterances should be routed by the caller's explicit language setting.
ROMAN_URDU_HINTS = frozenset(
    {
        "aap", "ap", "kaise", "ho", "kya", "hai", "hain", "nahin", "nahi",
        "main", "mai", "aur", "se", "ko", "mein", "karna", "kar", "bhej",
        "kholo", "shukriya", "jarvis", "chalo", "dekho", "batao", "suno",
        "zara", "bar", "phir", "abhi", "kal", "aaj", "tum", "mera", "tera",
        "kahan", "kyun", "kaun", "theek", "achha", "bilkul", "haan", "jee",
    }
)

ENGLISH_HINTS = frozenset(
    {"the", "what", "please", "open", "show", "delete", "what's", "hello", "jarvis"}
)


class Language(str, Enum):
    EN = "en"
    UR = "ur"

    @classmethod
    def parse(cls, value: str | "Language") -> "Language":
        if isinstance(value, Language):
            return value
        value = value.lower().strip()
        if value in ("ur", "urdu", "u"):
            return cls.UR
        if value in ("en", "english", "e"):
            return cls.EN
        raise ValueError(f"Unsupported language: {value!r} (only en, ur are supported)")


def detect_language(text: str, default: Language = Language.EN) -> Language:
    """Detect en vs ur from text. Devanagari is never classified as Urdu."""
    if not text or not text.strip():
        return default
    if URDU_SCRIPT.search(text):
        return Language.UR
    if re.search(r"[\u0900-\u097f]", text):  # Devanagari -> out of scope
        return default
    words = {w.strip(".,!?;:\"'").lower() for w in text.split()}
    ur_score = len(words & ROMAN_URDU_HINTS)
    en_score = len(words & ENGLISH_HINTS)
    if ur_score > en_score and ur_score >= 2:
        return Language.UR
    return default


def normalize_output(text: str, language: Language, script: str = "urdu") -> str:
    """Normalise assistant text for the chosen output script.

    Urdu can be requested in Urdu script (default) or Roman Urdu. A true
    transliteration needs an optional library; when unavailable we keep the
    original text rather than producing broken output.
    """
    text = text.strip()
    if language is not Language.UR:
        return text
    if script in ("roman", "roman-urdu", "latin"):
        try:
            from indic_transliteration import sanscript  # type: ignore

            return sanscript.transliterate(text, sanscript.URDU, sanscript.ITRANS)
        except Exception:
            return text
    return text


def voice_language_code(language: Language, voice_config: dict) -> str:
    mapping = voice_config.get("tts", {}).get("elevenlabs", {}).get("languages", {})
    return str(mapping.get(language.value, language.value))


def wake_word(language: Language, config: dict) -> str:
    words = config.get("assistant", {}).get("wake_words", {})
    return str(words.get(language.value, words.get("en", "hey jarvis")))
