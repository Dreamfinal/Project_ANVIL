"""The Agent library (phase 3 section 10): a box is the gun, the Agent is the bullet.

An Agent is everything about the work: its kind (agent / python / agent-python), AGENTS.md, scripts,
packages, example files, control panel, AI tool, model, effort, timeout, Work/QC and the internet switch.
A box keeps its name, ports, concurrency and machine tags, and holds a copy of the Agent it was given:
executor = {**the agent's settings, "agent": {"id", "name"}}.

The library is shared by every flow and grouped by flow (category). Each Agent has a number of units
(total); every box that uses it takes one. All units are the same Agent: change it once, every box
using it changes (publishing always takes the latest settings from the library).
"""

from __future__ import annotations

import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

KINDS = ("agent", "python", "agent-python")
ID_RE = re.compile(r"^ag_[0-9A-Za-z]{6,40}$")
MAX_DEF_BYTES = 4 * 1024 * 1024
MAX_TOTAL = 1000


class AgentError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def now() -> datetime:
    return datetime.now(timezone.utc)


def _public(a: dict[str, Any]) -> dict[str, Any]:
    return {"id": a["_id"], "name": a["name"], "category": a.get("category") or "", "total": a["total"],
            "def": a["def"], "updated_at": a["updated_at"].isoformat() if a.get("updated_at") else None}


def _clean_def(d: Any) -> dict[str, Any]:
    if not isinstance(d, dict) or d.get("type") not in KINDS:
        raise AgentError(422, "Agent ต้องเป็นแบบ agent, python หรือ agent-python")
    d = {k: v for k, v in d.items() if k != "agent"}
    if len(json.dumps(d, ensure_ascii=False).encode("utf-8")) > MAX_DEF_BYTES:
        raise AgentError(413, "Agent ใหญ่เกิน 4 MB (AGENTS.md ยาวเกินไป)")
    return d


def _clean_name(name: Any) -> str:
    name = str(name or "").strip()
    if not name or len(name) > 80:
        raise AgentError(422, "ชื่อ Agent ต้องมี 1–80 ตัวอักษร")
    return name


def _clean_total(total: Any) -> int:
    if not isinstance(total, int) or isinstance(total, bool) or not 1 <= total <= MAX_TOTAL:
        raise AgentError(422, f"จำนวนตัวต้องเป็น 1–{MAX_TOTAL}")
    return total


def list_agents(db) -> list[dict[str, Any]]:
    return [_public(a) for a in db.agents.find().sort([("category", 1), ("name", 1)])]


def create(db, body: dict[str, Any]) -> dict[str, Any]:
    aid = body.get("id")
    if aid is not None:  # moving an old box (or a flow from elsewhere) in keeps the id its boxes already point to
        if not (isinstance(aid, str) and ID_RE.match(aid)):
            raise AgentError(422, "รหัส Agent ไม่ถูกต้อง")
        if db.agents.find_one({"_id": aid}, {"_id": 1}):
            raise AgentError(409, "มี Agent รหัสนี้ในคลังแล้ว")
    else:
        aid = "ag_" + secrets.token_hex(8)
    doc = {"_id": aid, "name": _clean_name(body.get("name")), "category": str(body.get("category") or "")[:80],
           "total": _clean_total(body.get("total", 1)), "def": _clean_def(body.get("def")),
           "created_at": now(), "updated_at": now()}
    db.agents.insert_one(doc)
    return _public(doc)


def update(db, aid: str, body: dict[str, Any]) -> dict[str, Any]:
    s: dict[str, Any] = {"updated_at": now()}
    if "name" in body:
        s["name"] = _clean_name(body["name"])
    if "category" in body:
        s["category"] = str(body["category"] or "")[:80]
    if "total" in body:
        s["total"] = _clean_total(body["total"])
    if "def" in body:
        s["def"] = _clean_def(body["def"])
    a = db.agents.find_one_and_update({"_id": aid}, {"$set": s}, return_document=True)
    if not a:
        raise AgentError(404, "ไม่พบ Agent นี้ในคลัง")
    return _public(a)


def copy(db, aid: str) -> dict[str, Any]:
    a = db.agents.find_one({"_id": aid})
    if not a:
        raise AgentError(404, "ไม่พบ Agent นี้ในคลัง")
    return create(db, {"name": f"{a['name']} (สำเนา)"[:80], "category": a.get("category"), "total": 1, "def": a["def"]})


def delete(db, aid: str, flow_dir: Path, projects: dict[str, Path] | None = None) -> dict[str, Any]:
    used = uses(flow_dir, projects).get(aid) or {}
    if used:
        where = ", ".join(f"{f} ({n})" for f, n in used.items())
        raise AgentError(409, f"Agent นี้ยังแปะอยู่ในกล่องของผัง {where} เอาออกจากกล่องก่อนจึงลบได้")
    if not db.agents.delete_one({"_id": aid}).deleted_count:
        raise AgentError(404, "ไม่พบ Agent นี้ในคลัง")
    return {"deleted": aid}


def box_agent(node: dict[str, Any]) -> str | None:
    ex = node.get("executor") if isinstance(node, dict) else None
    ref = ex.get("agent") if isinstance(ex, dict) else None
    return ref.get("id") if isinstance(ref, dict) and isinstance(ref.get("id"), str) else None


def uses(flow_dir: Path, projects: dict[str, Path] | None = None) -> dict[str, dict[str, int]]:
    """How many boxes of each saved flow hold each Agent: {agent id: {flow name: boxes}}.
    projects = name → the project's ผัง.anvil.json (a project hides an old-style flow of the same name)."""
    files = {p.stem: p for p in sorted(flow_dir.glob("*.json"))} if flow_dir.exists() else {}
    files.update(projects or {})
    out: dict[str, dict[str, int]] = {}
    for name, p in files.items():
        try:
            flow = json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        for n in flow.get("nodes") or [] if isinstance(flow, dict) else []:
            aid = box_agent(n) if isinstance(n, dict) and n.get("kind") == "box" else None
            if aid:
                out.setdefault(aid, {})
                out[aid][name] = out[aid].get(name, 0) + 1
    return out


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
            n = {**n, "executor": {**lib[aid]["def"], "agent": {"id": aid, "name": lib[aid]["name"]}}}
        nodes.append(n)
    return {**flow, "nodes": nodes}
