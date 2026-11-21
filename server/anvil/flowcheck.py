"""ตรวจผัง: what is wrong with a flow, the one check of the owner's screen (/api/compile) and of the AI tool
(toolchange.py), so both see the same issues (phase 7 item 189: before it, only the owner's screen could ask).

The flow comes with its Agents already in it (agents.resolve, or the copy toolchange.py is trying): the check never
reads the library itself, so a change being tried is checked as it would be, not as the library has it now
(Codex 21 Nov 2026: "ถ้าเรียกตัวตรวจเดิมตรง ๆ มันจะดึงของในคลังมาทับสิ่งที่กำลังลอง").
"""

from __future__ import annotations

from typing import Any, Callable

from pymongo.database import Database


def check(db: Database, flow: dict[str, Any], saved_flow: Callable[[str], dict[str, Any] | None]) -> dict[str, Any]:
    """compile_flow's result ({ok, issues, …}), with what its stored files and its pipes to other factories add.
    saved_flow(name) = another factory's flow as saved (for its pipes)."""
    from .compile import compile_flow
    from .panelstore import main_ref, panel_issues
    r = compile_flow(flow)
    nodes = flow.get("nodes") or []
    if any(isinstance((n.get("executor") or {}).get("panel"), dict) for n in nodes) or main_ref(db):
        # control panels live in stored files: check what they build into (cached, so cheap on every edit)
        extra = panel_issues(db, flow)
        r["issues"] += extra
        r["ok"] = r["ok"] and not any(i["level"] == "error" for i in extra)
    if any((n.get("gate") or {}).get("type") == "send" for n in nodes):
        # pipes to other factories (phase 7 10C): is the other factory and its inbox still there
        from .factories import link_issues
        r["issues"] += link_issues(flow, r, saved_flow)
    return r
