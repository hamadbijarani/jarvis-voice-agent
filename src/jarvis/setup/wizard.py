"""AI-driven first-run setup, provider-neutral.

The same prompt and the same agent registry are used by the desktop app (Rust)
and by this Python package, so setup behaves identically across entry points.
Nothing here installs software or overwrites config without explicit consent.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
PROMPT_PATH = ROOT / "config" / "setup-prompt.md"
AGENTS_PATH = ROOT / "config" / "agents.example.json"


def setup_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def agents(registry_path: str | Path | None = None) -> dict[str, Any]:
    path = Path(registry_path) if registry_path else AGENTS_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def agent_config(agent_id: str, registry: dict[str, Any] | None = None) -> dict[str, Any]:
    registry = registry or agents()
    for item in registry.get("agents", []):
        if item.get("id") == agent_id:
            return item
    raise ValueError(f"Unknown agent: {agent_id}")


def build_args(agent: dict[str, Any]) -> list[str]:
    prompt = setup_prompt()
    template = agent.get("headless") or ["{PROMPT}"]
    return [prompt if arg == "{PROMPT}" else str(arg) for arg in template]


def run_setup(agent_id: str = "claude_code", registry_path: str | Path | None = None) -> str:
    """Ask the selected CLI agent for a plan. Runs in plan mode: no writes."""
    registry = agents(registry_path)
    agent = agent_config(agent_id, registry)
    completed = subprocess.run(
        [agent["binary"], *build_args(agent)],
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or f"{agent_id} setup agent failed")
    try:
        return str(json.loads(completed.stdout).get("result", ""))
    except json.JSONDecodeError:
        return completed.stdout.strip()


def parse_plan(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def apply_plan(root: Path, settings: dict[str, Any] | None = None, confirm: bool = False) -> list[str]:
    """Create missing config files from the shipped examples.

    `confirm=True` is the explicit consent gate. Existing files are never
    overwritten and installs are never executed here.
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
