"""What an AI pick may be: the providers, model names, thinking levels, and a box's 🔒 locked model (phase 7 item 260).

Only rules, no file or database: compile.py checks a box's lock with them, and the team web runs compile.py in the
browser (editor/src/team/py.worker.ts bundles this file). aimodels.py reads this PC's Codex list and keeps the
rules here; the run dialog's pick (queue.clean_ai) and the worker use the same."""
from __future__ import annotations

import re
from typing import Any

EFFORTS = ("low", "medium", "high", "xhigh", "max", "ultra")  # model_reasoning_effort values Codex knows (0.167)
PROVIDERS = ("codex", "claude")  # the AI tools a machine may run (worker.find_cli)
CLAUDE_EFFORTS = ("low", "medium", "high", "xhigh", "max")  # claude --effort (editor/src/AiPick.tsx CLAUDE_EFFORTS)
LOCK_KEYS = ("provider", "model", "effort")
MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")


def bad_choice(model: Any, effort: Any) -> str | None:
    """Why a model / effort cannot be used (None = fine; empty = none named, which a run takes as Luna high: queue.with_default)."""
    if model not in (None, "") and not (isinstance(model, str) and MODEL_RE.match(model)):
        return "ชื่อโมเดลใช้ได้แค่ตัวอังกฤษ ตัวเลข . _ - :"
    if effort not in (None, "") and effort not in EFFORTS:
        return f"ระดับความคิดต้องเป็นหนึ่งใน {', '.join(EFFORTS)}"
    return None


def lock_problem(lock: Any) -> tuple[dict[str, str] | None, str | None]:
    """🔒 ล็อกโมเดลที่กล่อง (phase 7 item 260, owner 4 Dec 2026: "ถ้าติ๊กเลือกไว้กล่องนี้จะใช้โมเดลตามที่ตั้งค่าไว้ในกล่อง
    จะไม่ใช้ค่าที่ตั้งไว้ในรัน"): (the lock as kept, None) or (None, why it cannot be used). None / {} = no lock.
    The provider and the model are named, never left to a default: a lock that says "whatever" locks nothing."""
    if lock is None or lock == {}:
        return None, None
    if not isinstance(lock, dict):
        return None, "ล็อกโมเดลต้องบอก ค่าย โมเดล และความคิดลึก"
    if extra := sorted(set(lock) - set(LOCK_KEYS)):
        return None, f"ล็อกโมเดลมีช่องที่ไม่รู้จัก: {', '.join(map(str, extra))}"
    provider, model, effort = (lock.get(k) for k in LOCK_KEYS)
    if provider not in PROVIDERS:
        return None, f"ล็อกโมเดล: ค่ายต้องเป็นหนึ่งใน {', '.join(PROVIDERS)}"
    if not isinstance(model, str) or not model.strip():
        return None, "ล็อกโมเดล: ต้องเลือกโมเดล"
    if effort is not None and not isinstance(effort, str):
        return None, "ล็อกโมเดล: ความคิดลึกต้องเป็นข้อความ"
    model, effort = model.strip(), (effort or "").strip()
    if why := bad_choice(model, effort):
        return None, f"ล็อกโมเดล: {why}"
    if provider == "claude" and effort and effort not in CLAUDE_EFFORTS:
        return None, f"ล็อกโมเดล: Claude Code คิดลึกได้แค่ {', '.join(CLAUDE_EFFORTS)}"
    return {"provider": provider, "model": model, **({"effort": effort} if effort else {})}, None
