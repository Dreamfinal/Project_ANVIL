"""What happened to a flow and going back (phase 7 item 7; design: docs/DESIGN-phase7.md sections 7 and 8).

In the factory's own database (phase 7 10D):

    edit_log    {_id, at, who, side, key, text, n}          who changed what; the same change by the same person
                                                            a moment later adds to one row (a drag, typing)
    edit_points {_id, at, why, by, sha, boxes, edges, size} the whole flow as a stored file, at most every 10
                                                            minutes while it is being changed, and around every
                                                            going-back, so going back can itself be undone

Plain Python apart from Mongo; the wording is what the owner reads in "ประวัติการแก้".
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from . import store

GAP = 600  # seconds between automatic points
MERGE = 90  # seconds in which the same change by the same person is one row
MAX_ROWS = 5000
MAX_POINTS = 200
WORD = {"box": "กล่อง", "gate": "เกต", "group": "กรุ๊ป"}
WHY = {"auto": "จุดสำรองอัตโนมัติ", "before-restore": "ก่อนย้อนผัง", "restore": "หลังย้อนผัง"}
_indexed: set[str] = set()


def now() -> datetime:
    return datetime.now(timezone.utc)


def _ready(f: store.FactoryDB) -> None:
    if f.real.name not in _indexed:
        f.edit_log.create_index([("at", DESCENDING)])
        f.edit_log.create_index([("who", ASCENDING), ("key", ASCENDING), ("at", DESCENDING)])
        f.edit_points.create_index([("at", DESCENDING)])
        _indexed.add(f.real.name)


# ---------------------------------------------------------------- what a change is, in words

def _title(n: dict[str, Any]) -> str:
    return f"{WORD.get(n.get('kind') or '', 'ชิ้น')} {n.get('label') or n.get('id')}"


def _shas(items: Any) -> list[Any]:
    return [i.get("sha256") for i in items or [] if isinstance(i, dict)]


def _panel(p: Any) -> list[Any]:
    return [(p.get("controls") or {}).get("sha256"), (p.get("values") or {}).get("sha256")] if isinstance(p, dict) else []


def _executor_words(old: Any, new: Any, title: str, nid: str) -> list[dict[str, Any]]:
    a, b = old if isinstance(old, dict) else {}, new if isinstance(new, dict) else {}
    out: list[dict[str, Any]] = []
    ra, rb = (a.get("agent") or {}).get("id"), (b.get("agent") or {}).get("id")
    if ra != rb:
        out.append({"key": f"agent:{nid}", "text": f"แปะ Agent {(b.get('agent') or {}).get('name')} ที่{title}" if rb
                    else f"เอา Agent {(a.get('agent') or {}).get('name')} ออกจาก{title}"})
        return out
    if (a.get("agents_md") or "").rstrip() != (b.get("agents_md") or "").rstrip():
        out.append({"key": f"md:{nid}", "text": f"แก้ AGENTS.md ของ{title}"})
    if _panel(a.get("panel")) != _panel(b.get("panel")):
        out.append({"key": f"panel:{nid}", "text": f"ปรับแผงควบคุมของ{title}"})
    if _shas(a.get("scripts")) != _shas(b.get("scripts")):
        out.append({"key": f"scripts:{nid}", "text": f"แก้สคริปต์ของ{title}"})
    if _shas(a.get("examples")) != _shas(b.get("examples")):
        out.append({"key": f"examples:{nid}", "text": f"แก้ไฟล์ตัวอย่างของ{title}"})
    skip = {"agent", "agents_md", "panel", "scripts", "examples", "built"}
    if any(a.get(k) != b.get(k) for k in (set(a) | set(b)) - skip):
        out.append({"key": f"work:{nid}", "text": f"ตั้งค่างานของ{title}"})
    return out


def describe(op: dict[str, Any], nodes: dict[str, dict[str, Any]], edges: dict[str, dict[str, Any]], labels: dict[str, str]) -> list[dict[str, Any]]:
    """An op, in words, against the flow as it was just before it. Nothing changes = no words."""
    oid = op.get("id")
    if op.get("k") == "edge":
        cur, v = edges.get(oid), op.get("v")
        e = v or cur
        if not isinstance(e, dict) or (v is None and cur is None) or v == cur:
            return []
        name = lambda end: labels.get((e.get(end) or {}).get("node"), "?")  # noqa: E731
        ends = f"{name('from')} → {name('to')}"
        if v is None:
            return [{"key": f"edge-:{oid}", "text": f"ลบท่อ {ends}"}]
        return [{"key": f"edge+:{oid}", "text": f"{'ตั้งค่าท่อ' if cur else 'ต่อท่อ'} {ends}"}]
    cur = nodes.get(oid)
    if op.get("del"):
        return [{"key": f"del:{oid}", "text": f"ลบ{_title(cur)}"}] if cur else []
    fields = op.get("set") or {}
    if cur is None:
        n = {"id": oid, **fields}
        labels[oid] = str(n.get("label") or oid)
        return [{"key": f"new:{oid}", "text": f"เพิ่ม{_title(n)}"}]
    changed = {k for k, v in fields.items() if cur.get(k) != v} | {k for k in op.get("unset") or [] if cur.get(k) is not None}
    title = _title(cur)
    out: list[dict[str, Any]] = []
    if changed & {"x", "y", "parent"}:
        out.append({"key": f"move:{oid}", "text": f"ย้าย{title}"})
    if "label" in changed:
        labels[oid] = str(fields.get("label") or oid)
        out.append({"key": f"label:{oid}", "pre": f"เปลี่ยนชื่อ{WORD.get(cur.get('kind') or '', 'ชิ้น')}", "old": str(cur.get("label") or ""), "new": str(fields.get("label") or "")})
    if changed & {"inputs", "outputs"}:
        out.append({"key": f"ports:{oid}", "text": f"แก้พอร์ตของ{title}"})
    if "executor" in changed:
        out += _executor_words(cur.get("executor"), fields.get("executor"), title, oid)
    if "gate" in changed:
        out.append({"key": f"gate:{oid}", "text": f"ตั้งค่า{title}"})
    if changed & {"w", "h", "collapsed"}:
        out.append({"key": f"size:{oid}", "text": f"ปรับขนาด{title}"})
    if changed & {"trigger", "concurrency", "requires"}:
        out.append({"key": f"work:{oid}", "text": f"ตั้งค่างานของ{title}"})
    return out


def compare(old: dict[str, Any] | None, new: dict[str, Any]) -> list[dict[str, Any]]:
    """Two whole flows as ops (boxes first, then pipes)."""
    a = {n["id"]: n for n in (old or {}).get("nodes") or [] if isinstance(n, dict) and n.get("id")}
    b = {n["id"]: n for n in new.get("nodes") or [] if isinstance(n, dict) and n.get("id")}
    ae = {e["id"]: e for e in (old or {}).get("edges") or [] if isinstance(e, dict) and e.get("id")}
    be = {e["id"]: e for e in new.get("edges") or [] if isinstance(e, dict) and e.get("id")}
    ops: list[dict[str, Any]] = []
    for oid in a:
        if oid not in b:
            ops.append({"k": "node", "id": oid, "del": True})
    for oid, n in b.items():
        cur = a.get(oid)
        if cur is None:
            ops.append({"k": "node", "id": oid, "new": True, "set": {k: v for k, v in n.items() if k != "id"}})
            continue
        s = {k: v for k, v in n.items() if k != "id" and cur.get(k) != v}
        u = [k for k in cur if k not in n and cur.get(k) is not None]
        if s or u:
            ops.append({"k": "node", "id": oid, "set": s, "unset": u})
    for oid in ae:
        if oid not in be:
            ops.append({"k": "edge", "id": oid, "v": None})
    for oid, e in be.items():
        if ae.get(oid) != e:
            ops.append({"k": "edge", "id": oid, "v": e})
    return ops


def words_between(old: dict[str, Any] | None, new: dict[str, Any]) -> list[dict[str, Any]]:
    """Everything that differs between two whole flows, in words."""
    nodes = {n["id"]: n for n in (old or {}).get("nodes") or [] if isinstance(n, dict) and n.get("id")}
    edges = {e["id"]: e for e in (old or {}).get("edges") or [] if isinstance(e, dict) and e.get("id")}
    labels = {n["id"]: str(n.get("label") or n["id"]) for n in [*nodes.values(), *new.get("nodes", [])] if isinstance(n, dict) and n.get("id")}
    out: list[dict[str, Any]] = []
    for op in compare(old, new):
        out += describe(op, nodes, edges, labels)
    return out


def text_of(e: dict[str, Any]) -> str:
    return e["text"] if "text" in e else f"{e['pre']} {e['old']} → {e['new']}"


# ---------------------------------------------------------------- the log

def record(db: Database, flow: str, who: str, side: str, entries: list[dict[str, Any]], at: datetime | None = None) -> None:
    if not entries:
        return
    f = store.for_flow(store.central(db), flow)
    _ready(f)
    t = at or now()
    for e in entries:
        last = f.edit_log.find_one({"who": who, "key": e["key"], "at": {"$gte": t - timedelta(seconds=MERGE)}}, sort=[("at", DESCENDING)])
        if last:
            s: dict[str, Any] = {"at": t}
            if "old" in e:  # a name typed letter by letter: from the first to the last
                s["text"] = text_of({**e, "old": last.get("old", e["old"])})
            f.edit_log.update_one({"_id": last["_id"]}, {"$set": s, "$inc": {"n": 1}})
        else:
            f.edit_log.insert_one({"_id": "el_" + secrets.token_hex(8), "at": t, "who": who, "side": side, "key": e["key"], "text": text_of(e), "n": 1,
                                   **({"old": e["old"]} if "old" in e else {})})
    over = f.edit_log.count_documents({}) - MAX_ROWS
    if over > 200:
        ids = [d["_id"] for d in f.edit_log.find({}, {"_id": 1}).sort("at", ASCENDING).limit(over)]
        f.edit_log.delete_many({"_id": {"$in": ids}})


# ---------------------------------------------------------------- points

def _bytes(flow: dict[str, Any]) -> bytes:
    doc = {k: v for k, v in flow.items() if k != "anvil_project"}
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def point(db: Database, name: str, flow: dict[str, Any], why: str = "auto", by: str = "") -> dict[str, Any]:
    """Keep the flow as it is now. The same flow as the newest point is that point."""
    from .projects import blob_put
    c = store.central(db)
    f = store.for_flow(c, name)
    _ready(f)
    raw = _bytes(flow)
    sha = hashlib.sha256(raw).hexdigest()
    latest = f.edit_points.find_one(sort=[("at", DESCENDING)])
    if latest and latest["sha"] == sha:
        return latest
    blob_put(c, raw)
    doc = {"_id": "pt_" + secrets.token_hex(8), "at": now(), "why": why, "by": by, "sha": sha, "size": len(raw),
           "boxes": sum(1 for n in flow.get("nodes") or [] if isinstance(n, dict) and n.get("kind") == "box"),
           "edges": len(flow.get("edges") or [])}
    f.edit_points.insert_one(doc)
    over = f.edit_points.count_documents({}) - MAX_POINTS
    if over > 0:
        import gridfs
        bucket = gridfs.GridFSBucket(c, bucket_name="blobs")
        for old in list(f.edit_points.find().sort("at", ASCENDING).limit(over)):
            f.edit_points.delete_one({"_id": old["_id"]})
            if not f.edit_points.find_one({"sha": old["sha"]}, {"_id": 1}):
                for fl in c["blobs.files"].find({"filename": old["sha"]}, {"_id": 1}):
                    bucket.delete(fl["_id"])
    return doc


def due(db: Database, name: str) -> bool:
    """Time for another automatic point (none yet, or the newest is 10 minutes old)."""
    f = store.for_flow(store.central(db), name)
    latest = f.edit_points.find_one(sort=[("at", DESCENDING)], projection={"at": 1})
    if not latest:
        return True
    at = latest["at"]
    at = at if at.tzinfo else at.replace(tzinfo=timezone.utc)
    return (now() - at).total_seconds() >= GAP


def load_point(db: Database, name: str, pid: str) -> dict[str, Any] | None:
    import gridfs
    if not re.fullmatch(r"pt_[0-9a-f]{16}", pid or ""):
        return None
    c = store.central(db)
    f = store.for_flow(c, name, create=False)
    doc = f.edit_points.find_one({"_id": pid}) if f is not None else None
    if not doc:
        return None
    try:
        raw = gridfs.GridFSBucket(c, bucket_name="blobs").open_download_stream_by_name(doc["sha"]).read()
    except gridfs.errors.NoFile:
        return None
    return {**doc, "flow": json.loads(raw)}


def saved(db: Database, name: str, old: dict[str, Any] | None, new: dict[str, Any], who: str = "หัวหน้า", side: str = "boss") -> None:
    """A save that did not go through a room (a flow not opened to the team)."""
    entries = words_between(old, new)
    if not entries:
        return
    if due(db, name):
        if old and old.get("nodes"):
            point(db, name, old)
        point(db, name, new)
    record(db, name, who, side, entries)


def listing(db: Database, name: str, rows: int = 500) -> dict[str, Any]:
    """"ประวัติการแก้": newest first."""
    f = store.for_flow(store.central(db), name, create=False)
    if f is None:
        return {"entries": [], "points": []}
    return {"entries": [{"id": d["_id"], "at": d["at"].isoformat(), "who": d["who"], "side": d.get("side", ""), "text": d["text"], "n": d.get("n", 1)}
                        for d in f.edit_log.find().sort("at", DESCENDING).limit(rows)],
            "points": [{"id": d["_id"], "at": d["at"].isoformat(), "why": d["why"], "why_text": WHY.get(d["why"], d["why"]), "by": d.get("by", ""),
                        "boxes": d.get("boxes", 0), "edges": d.get("edges", 0)}
                       for d in f.edit_points.find().sort("at", DESCENDING).limit(MAX_POINTS)]}
