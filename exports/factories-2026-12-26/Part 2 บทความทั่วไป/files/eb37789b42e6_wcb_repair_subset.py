"""Minimal repair-subset helpers shared by WCB station scripts.

This template factory currently runs normal, full-job production.  The helper
keeps the station scripts compatible with the larger WCB workflow while making
the no-repair path explicit.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def active_prompts(card: dict[str, Any], workspace: Path) -> tuple[list[str], dict[str, Any] | None]:
    """Return the prompt set that should be processed for this run.

    If a future job-card supplies an ``active_prompt_subset`` object, use it and
    return that object as the repair subset.  Otherwise process the full
    ``required_set`` and report that this is not a repair run.
    """

    subset = card.get("active_prompt_subset")
    if isinstance(subset, dict):
        items = subset.get("items")
        if isinstance(items, dict) and items:
            return list(items), subset
        prompts = subset.get("prompts")
        if isinstance(prompts, list) and prompts:
            return [str(item) for item in prompts], subset

    required = card.get("required_set", [])
    return [str(item) for item in required], None


def remove_stale_prompt_pngs(directory: Path, active: set[str]) -> list[Path]:
    """Remove staged Prompt PNGs outside the active repair subset."""

    removed: list[Path] = []
    if not directory.exists():
        return removed

    for path in directory.glob("Prompt*.png"):
        if path.stem not in active:
            path.unlink()
            removed.append(path)
    return removed
