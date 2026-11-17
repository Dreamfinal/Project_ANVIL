"""Each machine's own Agent shelf, seen by the others (phase 7 item 111, owner 17 Nov 2026: "ทำเป็นหมวดแยกเครื่อง BIG
เครื่องServer เครื่องนุ ว่าใครอยากใช้ agent ของใครก็ไปหยิบในเครื่องคนๆนั้นก๊อบ มาใส่เครื่องตัวเอง" · "สรุปคลังนี้จะเป็นของใคร
ของมันของเครื่องตัวเอง แต่เราจะเห็นคลังของเครื่องคนอื่นได้ และก๊อบ agent มาใส่เครื่องเราเองได้").

A member's shelf lives in their browser; the team web sends it here so the others can look at it even while that
browser is closed: team_shelf {_id: "<member>:<agent>", member, id, name, category, total, def, updated_at, at}.
"เครื่อง Server" is the owner's library, but only the Agents the boxes of the flows opened to the team hold (the owner,
same day: "เฉพาะผังที่เปิดให้ทีม"). Copying takes an Agent's work with every file it names; the copy is a new Agent of
whoever copies it, the original is never touched."""
from __future__ import annotations

import base64
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from pymongo.database import Database

COLL = "team_shelf"
SERVER = "server"
MAX_AGENTS = 3000  # one machine's shelf
MAX_DEF_BYTES = 2_000_000  # one Agent's work as text
MAX_COPY_BYTES = 30_000_000  # the files that come with one copy


class ShelfError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _kind(d: Any) -> str:
    t = d.get("type") if isinstance(d, dict) else None
    return t if isinstance(t, str) else "agent"


def _summary(a: dict[str, Any]) -> dict[str, Any]:
    return {"id": a["id"], "name": a.get("name") or a["id"], "category": a.get("category") or "", "total": a.get("total") or 1,
            "kind": _kind(a.get("def")), "updated_at": a.get("updated_at")}


# ---------------------------------------------------------------- a member sends their shelf

def sync(db: Database, member: dict[str, Any], have: Any) -> list[str]:
    """have = [{id, updated_at}] of the whole shelf in the browser now: what is no longer there goes; returns the ids
    whose work is wanted (new here, or changed since)."""
    items = [x for x in (have or [])[:MAX_AGENTS] if isinstance(x, dict) and isinstance(x.get("id"), str)]
    ids = [x["id"] for x in items]
    mid = member["_id"]
    db[COLL].delete_many({"member": mid, "id": {"$nin": ids}})
    known = {d["id"]: d.get("updated_at") for d in db[COLL].find({"member": mid}, {"id": 1, "updated_at": 1})}
    db[COLL].update_many({"member": mid}, {"$set": {"who": member.get("name") or ""}})
    return [x["id"] for x in items if x["id"] not in known or known[x["id"]] != x.get("updated_at")]


def put(db: Database, member: dict[str, Any], agents: Any) -> int:
    import json
    n = 0
    for a in (agents or [])[:200]:
        if not isinstance(a, dict) or not isinstance(a.get("id"), str) or not isinstance(a.get("def"), dict):
            continue
        if len(json.dumps(a["def"], ensure_ascii=False)) > MAX_DEF_BYTES:
            raise ShelfError(413, f"Agent {a.get('name') or a['id']} ใหญ่เกินกำหนด")
        if db[COLL].count_documents({"member": member["_id"]}) >= MAX_AGENTS and not db[COLL].find_one({"_id": f"{member['_id']}:{a['id']}"}):
            raise ShelfError(413, f"คลังหนึ่งเครื่องมีได้ไม่เกิน {MAX_AGENTS} ตัว")
        doc = {"member": member["_id"], "who": member.get("name") or "", "id": a["id"], "name": str(a.get("name") or a["id"])[:80],
               "category": str(a.get("category") or "")[:80], "total": max(1, min(999, int(a.get("total") or 1))),
               "def": a["def"], "updated_at": a.get("updated_at"), "at": _now()}
        db[COLL].replace_one({"_id": f"{member['_id']}:{a['id']}"}, doc, upsert=True)
        n += 1
    return n


# ---------------------------------------------------------------- looking at the others

def _server_agents(db: Database, shared: list[str], folder_of: Callable[[str], Path | None]) -> list[dict[str, Any]]:
    """The owner's Agents the boxes of the flows opened to the team hold (the flow files as they are on disk)."""
    from .projects import read_doc
    ids: list[str] = []
    for name in shared:
        folder = folder_of(name)
        if folder is None:
            continue
        try:
            nodes = read_doc(folder).get("nodes") or []
        except Exception:  # noqa: BLE001 - a broken folder shows nothing, not an error for the whole shelf
            continue
        for n in nodes:
            aid = (((n or {}).get("executor") or {}).get("agent") or {}).get("id") if isinstance(n, dict) else None
            if isinstance(aid, str) and aid not in ids:
                ids.append(aid)
    return [{"id": a["_id"], "name": a.get("name"), "category": a.get("category"), "total": a.get("total"), "def": a.get("def"),
             "updated_at": a["updated_at"].isoformat() if isinstance(a.get("updated_at"), datetime) else a.get("updated_at")}
            for a in db.agents.find({"_id": {"$in": ids}})]


def machines(db: Database, me: str | None, with_server: bool) -> list[dict[str, Any]]:
    """The other machines that have a shelf here: "เครื่อง Server" first (for a member), then the members by name."""
    out: list[dict[str, Any]] = []
    rows = db[COLL].aggregate([{"$group": {"_id": "$member", "n": {"$sum": 1}, "at": {"$max": "$at"}}}])
    # not the 👁 view link's (phase 7 item 119): it puts nothing there, and an old one is not shown
    names = {m["_id"]: m.get("name") or "" for m in db.members.find({"status": "approved", "guest": {"$ne": True}}, {"name": 1})}
    for r in rows:
        if r["_id"] == me or r["_id"] not in names:
            continue
        out.append({"key": r["_id"], "name": f"เครื่อง{names[r['_id']]}", "count": r["n"], "at": r["at"].isoformat() if r.get("at") else None})
    out.sort(key=lambda x: x["name"])
    if with_server:
        out.insert(0, {"key": SERVER, "name": "เครื่อง Server", "count": None, "at": None})
    return out


def listing(db: Database, key: str, shared: list[str], folder_of: Callable[[str], Path | None]) -> list[dict[str, Any]]:
    if key == SERVER:
        return [_summary(a) for a in _server_agents(db, shared, folder_of)]
    if not db.members.find_one({"_id": key, "status": "approved"}, {"_id": 1}):
        raise ShelfError(404, "ไม่พบเครื่องนี้")
    return [_summary(d) for d in db[COLL].find({"member": key}, {"def.agents_md": 0}).limit(MAX_AGENTS)]


def one(db: Database, key: str, aid: str, shared: list[str], folder_of: Callable[[str], Path | None]) -> dict[str, Any]:
    """One Agent to copy: its work and the files it names (base64)."""
    from .projects import blob_bytes
    from .teamshare import executor_refs
    if key == SERVER:
        a = next((x for x in _server_agents(db, shared, folder_of) if x["id"] == aid), None)
    else:
        a = db[COLL].find_one({"member": key, "id": aid})
    if not a:
        raise ShelfError(404, "ไม่พบ Agent นี้ในเครื่องนั้นแล้ว")
    blobs: dict[str, str] = {}
    size = 0
    for sha in dict.fromkeys(executor_refs(a.get("def"))):
        data = blob_bytes(db, sha)
        if data is None:
            continue
        size += len(data)
        if size > MAX_COPY_BYTES:
            raise ShelfError(413, "ไฟล์ที่ Agent นี้ใช้ใหญ่เกินกว่าจะก๊อบทีเดียว")
        blobs[sha] = base64.b64encode(data).decode("ascii")
    return {"agent": {**_summary(a), "def": a.get("def")}, "blobs": blobs}
