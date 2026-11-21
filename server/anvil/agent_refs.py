"""Which Agent of the library a box holds, and a flow with every box's Agent as the library has it now.

Split from agents.py (owner 18 Nov 2026): the team web's browser runs these two (editor/src/team/py.worker.ts
bundles this file for its flow checker), and the browser has the standard library only. agents.py, which writes
the library, needs pydantic and bodies.py; with resolve there the team web's checker did not start and ▶ รัน said
"ต่อ Server ไม่ได้". Keep this file free of anything but the standard library (tests/test_compile.py
TeamWebPythonTests checks it).
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def agent_rev(name: Any, d: Any) -> str:
    """Which version of a library Agent this is (its name and its settings): a box holds it with the copy it has
    (executor.agent.rev), so a change sent from that copy can be told from one sent from an older one (phase 7 item
    189 step 2, Codex 21 Nov 2026: a screen read A, the library became B, the room got B before the screen sent its
    edit of A). The same as toolchange.rev of {"name", "def"}."""
    text = json.dumps({"name": name, "def": d}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def ref_of(aid: str, a: dict[str, Any]) -> dict[str, Any]:
    """A box's executor as the library has this Agent now: its settings, and which Agent and version it is."""
    return {**a["def"], "agent": {"id": aid, "name": a["name"], "rev": agent_rev(a["name"], a["def"])}}


def box_agent(node: dict[str, Any]) -> str | None:
    ex = node.get("executor") if isinstance(node, dict) else None
    ref = ex.get("agent") if isinstance(ex, dict) else None
    return ref.get("id") if isinstance(ref, dict) and isinstance(ref.get("id"), str) else None


def resolve(db, flow: dict[str, Any]) -> dict[str, Any]:
    """The flow with every box's Agent taken from the library as it is now (all units of an Agent are
    the same Agent). A box whose Agent is not in the library keeps the copy it holds."""
    ids = {aid for n in flow.get("nodes") or [] if (aid := box_agent(n))}
    if not ids:
        return flow
    lib = {a["_id"]: a for a in db.agents.find({"_id": {"$in": list(ids)}}, {"def": 1, "name": 1})}
    nodes = []
    for n in flow.get("nodes") or []:
        aid = box_agent(n)
        if aid in lib:
            n = {**n, "executor": ref_of(aid, lib[aid])}
        nodes.append(n)
    return {**flow, "nodes": nodes}
