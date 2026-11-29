"""First-run setup agent: propose a machine-specific plan, apply only on consent."""

from .wizard import (
    agent_config,
    agents,
    apply_plan,
    build_args,
    parse_plan,
    run_setup,
    setup_prompt,
)

__all__ = [
    "agent_config",
    "agents",
    "apply_plan",
    "build_args",
    "parse_plan",
    "run_setup",
    "setup_prompt",
]
