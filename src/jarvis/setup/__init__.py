"""First-run setup agent: propose a machine-specific plan, apply only on consent."""

from .wizard import apply_plan, parse_plan, run_setup, setup_prompt

__all__ = ["apply_plan", "parse_plan", "run_setup", "setup_prompt"]
