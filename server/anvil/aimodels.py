"""The AI models a job may ask for (owner's request 8 Nov 2026: "ให้ AI วิเคราะห์" asks which model and how hard to
think, and the job uses exactly that).

The list is the one the Codex installed on this PC shows (its models_cache.json, only models it lists), so new
models appear without a change here. A job runs on any machine with Codex logged in to the same kind of account,
so the list of this PC is the list of every machine in practice."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

EFFORTS = ("low", "medium", "high", "xhigh", "max", "ultra")  # model_reasoning_effort values Codex knows (0.167)
MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")


def bad_choice(model: Any, effort: Any) -> str | None:
    """Why a model / effort cannot be used (None = fine; empty = none named, which a run takes as Luna high: queue.with_default)."""
    if model not in (None, "") and not (isinstance(model, str) and MODEL_RE.match(model)):
        return "ชื่อโมเดลใช้ได้แค่ตัวอังกฤษ ตัวเลข . _ - :"
    if effort not in (None, "") and effort not in EFFORTS:
        return f"ระดับความคิดต้องเป็นหนึ่งใน {', '.join(EFFORTS)}"
    return None


def _codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def codex_models(home: Path | None = None) -> dict[str, Any]:
    """{models: [{id, name, efforts, default_effort}], default_model, default_effort}; empty list when this PC
    has no Codex list (the dialog then lets the person type a name)."""
    home = home or _codex_home()
    models: list[dict[str, Any]] = []
    try:
        doc = json.loads((home / "models_cache.json").read_text(encoding="utf-8"))
        rows = doc.get("models") if isinstance(doc, dict) else doc
        for m in sorted((r for r in rows or [] if isinstance(r, dict)), key=lambda r: r.get("priority") or 999):
            slug = m.get("slug")
            if m.get("visibility") != "list" or not isinstance(slug, str) or not MODEL_RE.match(slug):
                continue
            levels = [e.get("effort") if isinstance(e, dict) else e for e in m.get("supported_reasoning_levels") or []]
            models.append({"id": slug, "name": str(m.get("display_name") or slug),
                           "efforts": [e for e in levels if e in EFFORTS] or list(EFFORTS[:3]),
                           "default_effort": m.get("default_reasoning_level") if m.get("default_reasoning_level") in EFFORTS else None})
    except (OSError, ValueError, AttributeError, TypeError):
        models = []
    default_model = default_effort = None
    try:  # only the top-level keys (before the first [table]) of config.toml
        for line in (home / "config.toml").read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("["):
                break
            m = re.match(r'\s*(model|model_reasoning_effort)\s*=\s*"([^"]*)"', line)
            if m and m.group(1) == "model" and MODEL_RE.match(m.group(2)):
                default_model = m.group(2)
            elif m and m.group(2) in EFFORTS:
                default_effort = m.group(2)
    except OSError:
        pass
    return {"models": models, "default_model": default_model, "default_effort": default_effort}
