"""AI-driven first-run setup.

The same prompt is used by the desktop app (Rust reads it directly) and by the
Python package, so the setup behaviour stays identical across entry points.
Nothing here installs software or overwrites config without explicit consent.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

PROMPT_PATH = Path(__file__).resolve().parents[3] / "config" / "setup-prompt.md"


def setup_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def run_setup(cli: str = "claude", model: str = "claude-haiku-4-5") -> str:
    """Ask the CLI agent for a plan. Runs in plan mode: no writes, no installs."""
    completed = subprocess.run(
        [
            cli,
            "-p",
            setup_prompt(),
            "--output-format",
            "json",
            "--permission-mode",
            "plan",
            "--model",
            model,
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "Setup agent failed")
    try:
        return str(json.loads(completed.stdout).get("result", ""))
    except json.JSONDecodeError:
        return completed.stdout.strip()


def parse_plan(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def apply_plan(root: Path, settings: dict[str, Any] | None = None, confirm: bool = False) -> list[str]:
    """Create missing config files from the shipped examples.

    `confirm=True` is the explicit user consent gate. Existing files are never
    overwritten; installs are never executed from this function.
    """
    if not confirm:
        raise PermissionError("Setup plan must be explicitly confirmed before applying")
    root = Path(root)
    created: list[str] = []
    for example in ("config/jarvis.example.json", "config/voice.example.json"):
        source = root / example
        target = root / example.replace(".example", "")
        if not source.exists() or target.exists():
            continue
        target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        created.append(str(target))
    return created
