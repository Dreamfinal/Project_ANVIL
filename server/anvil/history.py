"""What happened to a flow and going back (phase 7 item 7; design: docs/DESIGN-phase7.md sections 7 and 8).

In the factory's own database (phase 7 10D):

    edit_log    {_id, at, who, side, key, text, n}          who changed what; the same change by the same person
                                                            a moment later adds to one row (a drag, typing)
    edit_points {_id, at, why, by, sha, boxes, edges, size, the whole flow as a stored file, at most every 10
                 slot?, label?}                             minutes while it is being changed, and around every
                                                            going-back, so going back can itself be undone

Which points stay (phase 7 item 107, owner 17 Nov 2026: "ฉันอยากให้เป็นวันเวลา เช่น จะย้อนไปจันทร์ อังคาร พุธ ได้หมด
อยู่ๆเปลี่ยนใจอยากย้อน จันทร์ แล้วกลับมา พุธ ก็ได้หมด"): every point of the last KEEP_ALL_DAYS days (at most
MAX_RECENT), and for every day before that the last point of the day, never taken away. A point in a save slot
("💾 ช่องบันทึก", same day: "save ที่อยู่ใน slot นี้ระบบจะไม่ลบให้ มีแค่คนเท่านั้นที่เข้ามาลบเอง") is never taken away by
the system; only a person deletes it (delete_slot).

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
KEEP_ALL_DAYS = 2  # today and yesterday: every point; before that, the last point of each day
MAX_RECENT = 300  # at most this many points of those days (a day of editing is ~50)
SLOTS = 10  # 💾 ช่องบันทึก per factory
LABEL_MAX = 60
WORD = {"box": "กล่อง", "gate": "เกต", "group": "กรุ๊ป"}
WHY = {"auto": "จุดสำรองอัตโนมัติ", "before-restore": "ก่อนย้อนผัง", "restore": "หลังย้อนผัง", "slot": "บันทึกลงช่อง"}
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
    if "detail" in changed:  # 💬 รายละเอียด (phase 7 item 129)
        out.append({"key": f"detail:{oid}", "text": f"แก้รายละเอียดของ{title}"})
    if changed & {"inputs", "outputs"}:
        out.append({"key": f"ports:{oid}", "text": f"แก้พอร์ตของ{title}"})
    if "executor" in changed:
        out += _executor_words(cur.get("executor"), fields.get("executor"), title, oid)
    if "gate" in changed:
        out.append({"key": f"gate:{oid}", "text": f"ตั้งค่า{title}"})
    if changed & {"w", "h", "collapsed"}:
        out.append({"key": f"size:{oid}", "text": f"ปรับขนาด{title}"})
    if changed & {"trigger", "concurrency", "requires", "on_fail"}:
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
    c = store.central(db)
    f = store.for_flow(c, name)
    _ready(f)
    raw = _bytes(flow)
    sha = hashlib.sha256(raw).hexdigest()
    latest = f.edit_points.find_one(sort=[("at", DESCENDING)])
    if latest and latest["sha"] == sha:
        return latest
    doc = _insert(c, f, flow, raw, sha, why, by)
    trim(c, f)
    return doc


def _insert(c: Database, f: store.FactoryDB, flow: dict[str, Any], raw: bytes, sha: str, why: str, by: str,
            **more: Any) -> dict[str, Any]:
    from .projects import blob_put
    blob_put(c, raw)
    doc = {"_id": "pt_" + secrets.token_hex(8), "at": now(), "why": why, "by": by, "sha": sha, "size": len(raw),
           "boxes": sum(1 for n in flow.get("nodes") or [] if isinstance(n, dict) and n.get("kind") == "box"),
           "edges": len(flow.get("edges") or []), **more}
    f.edit_points.insert_one(doc)
    return doc


def _aware(at: datetime) -> datetime:
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)


def trim(c: Database, f: store.FactoryDB, at: datetime | None = None) -> int:
    """Take away the points nobody can need (see the top of this file): slot points never; the last point of each
    day (this machine's clock) never; of the last KEEP_ALL_DAYS days, the newest MAX_RECENT. Returns how many went."""
    cutoff = (at or now()) - timedelta(days=KEEP_ALL_DAYS)
    days: set[Any] = set()
    recent = 0
    drop = []
    for p in f.edit_points.find({"slot": {"$exists": False}}, {"_id": 1, "at": 1, "sha": 1}).sort("at", DESCENDING):
        when = _aware(p["at"])
        day = when.astimezone().date()
        last_of_day = day not in days
        days.add(day)
        if when >= cutoff and recent < MAX_RECENT:
            recent += 1
        elif not last_of_day:
            drop.append(p)
    for p in drop:
        _drop(c, f, p)
    return len(drop)


def _drop(c: Database, f: store.FactoryDB, p: dict[str, Any]) -> None:
    """One point and, when no other point holds the same flow, its stored file."""
    import gridfs
    f.edit_points.delete_one({"_id": p["_id"]})
    if not f.edit_points.find_one({"sha": p["sha"]}, {"_id": 1}):
        bucket = gridfs.GridFSBucket(c, bucket_name="blobs")
        for fl in c["blobs.files"].find({"filename": p["sha"]}, {"_id": 1}):
            bucket.delete(fl["_id"])


class SlotError(ValueError):
    pass


def save_slot(db: Database, name: str, flow: dict[str, Any], n: int, label: str, by: str, by_id: str = "boss") -> dict[str, Any]:
    """💾 บันทึกลงช่อง n (1..SLOTS): the flow as it is now, kept until a person deletes it. What was in the slot before
    stops being a slot point (an ordinary point then, kept by the day rule if it is the last of its day).
    by_id: who saved it ("boss", or the member's id: a member saves over or deletes only their own, item 109)."""
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= SLOTS:
        raise SlotError(f"ช่องบันทึกมี 1–{SLOTS}")
    label = " ".join(str(label or "").split())[:LABEL_MAX]
    c = store.central(db)
    f = store.for_flow(c, name)
    _ready(f)
    raw = _bytes(flow)
    f.edit_points.update_many({"slot": n}, {"$unset": {"slot": "", "label": ""}})
    doc = _insert(c, f, flow, raw, hashlib.sha256(raw).hexdigest(), "slot", by, slot=n, label=label, by_id=by_id)
    trim(c, f)
    return doc


def slot_point(db: Database, name: str, n: int) -> dict[str, Any] | None:
    """What is in slot n now (None = empty)."""
    f = store.for_flow(store.central(db), name, create=False)
    return f.edit_points.find_one({"slot": n}, {"flow": 0}) if f is not None else None


def is_slot_point(db: Database, name: str, pid: str) -> bool:
    f = store.for_flow(store.central(db), name, create=False)
    return f is not None and f.edit_points.count_documents({"_id": pid, "slot": {"$exists": True}}, limit=1) > 0


def delete_slot(db: Database, name: str, n: int) -> bool:
    """A person deletes what is in slot n. False = the slot was empty."""
    c = store.central(db)
    f = store.for_flow(c, name, create=False)
    p = f.edit_points.find_one({"slot": n}, {"_id": 1, "sha": 1}) if f is not None else None
    if not p:
        return False
    _drop(c, f, p)
    return True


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


def listing(db: Database, name: str, rows: int = 500, me: str | None = None) -> dict[str, Any]:
    """"ประวัติการแก้": newest first. me: a member asking (their own slots say mine; the owner's listing: all mine)."""
    f = store.for_flow(store.central(db), name, create=False)
    if f is None:
        return {"entries": [], "points": [], "slots": SLOTS}
    return {"entries": [{"id": d["_id"], "at": d["at"].isoformat(), "who": d["who"], "side": d.get("side", ""), "text": d["text"], "n": d.get("n", 1)}
                        for d in f.edit_log.find().sort("at", DESCENDING).limit(rows)],
            "points": [{"id": d["_id"], "at": d["at"].isoformat(), "why": d["why"], "why_text": WHY.get(d["why"], d["why"]), "by": d.get("by", ""),
                        "boxes": d.get("boxes", 0), "edges": d.get("edges", 0),
                        **({"slot": d["slot"], "label": d.get("label", ""), "mine": me is None or d.get("by_id") == me}
                           if d.get("slot") is not None else {})}
                       for d in f.edit_points.find().sort("at", DESCENDING).limit(MAX_RECENT + 5000)],
            "slots": SLOTS}
