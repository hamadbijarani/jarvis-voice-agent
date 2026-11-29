"""Configuration loading with environment substitution.

No third-party dependencies. Config files are JSON; secrets stay in .env.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ENV_VAR = re.compile(r"\$\{([A-Z0-9_]+)\}")


def config_path(name: str) -> Path:
    """Return the user's config file if present, otherwise the shipped example."""
    real = PROJECT_ROOT / "config" / f"{name}.json"
    return real if real.exists() else PROJECT_ROOT / "config" / f"{name}.example.json"


def _substitute(value: Any) -> Any:
    if isinstance(value, str):
        return _ENV_VAR.sub(lambda m: os.environ.get(m.group(1), ""), value)
    if isinstance(value, dict):
        return {k: _substitute(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_substitute(v) for v in value]
    return value


def load_json(path: str | Path) -> dict[str, Any]:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"Config not found: {p}")
    with p.open("r", encoding="utf-8") as fh:
        return _substitute(json.load(fh))


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def expand(path: str) -> Path:
    return Path(path).expanduser()


@dataclass
class Settings:
    """Top-level settings loaded from jarvis.json and voice.json."""

    root: Path
    jarvis: dict[str, Any] = field(default_factory=dict)
    voice: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, root: str | Path | None = None) -> "Settings":
        root_path = Path(root or env("JARVIS_HOME", ".")).expanduser()
        jpath = Path(env("JARVIS_CONFIG", "config/jarvis.json"))
        vpath = Path(env("JARVIS_VOICE_CONFIG", "config/voice.json"))
        settings = cls(root=root_path)
        settings.jarvis = load_json(jpath) if jpath.exists() else {}
        settings.voice = load_json(vpath) if vpath.exists() else {}
        return settings

    def languages(self) -> list[str]:
        return list(self.jarvis.get("languages", {}).get("enabled", ["en"]))

    def bridge(self) -> dict[str, Any]:
        return self.jarvis.get("bridge", {})

    def safety(self) -> dict[str, Any]:
        return self.jarvis.get("safety", {})

    def memory(self) -> dict[str, Any]:
        return self.jarvis.get("memory", {})

    def engine(self) -> dict[str, Any]:
        return self.jarvis.get("engine", {})

    def autonomy(self) -> dict[str, Any]:
        return self.jarvis.get("autonomy", {})

    def cost(self) -> dict[str, Any]:
        return self.jarvis.get("cost", {})
