"""🗂 ตู้เอกสาร (phase 7 item 256): the Server sends what waits in a cabinet when the factory it sends to has room.

The owner's words and the rules of the settings and of the Note are in cabinet_rules.py. Here:

- tick (the Server's timer loop, every few seconds, the factories it looks at): of each cabinet whose way out is
  open, throw away what waited longer than its days, count what it sent that the other factory has not started yet,
  and send the top of its queue until that count is its `room`.
- "not started": waiting in the other factory's 📥 ช่องรับ, or taken into a run of it with no job of it taken by a
  machine yet (a job ready / held, a piece parked at a full box). A piece that went on, or is gone, no longer counts,
  and is marked so (`cab_started`) not to be looked at again.
- the queue: the Note read now (a change of the Note reorders what waits at once), each piece's `field` read once
  and kept with it (`cab` = {f: field, t: text}).
- a factory ⏸ switched off is not looked at (store.to_tick), so its cabinet sends nothing; the way out closed
  (🔒, the store's own switch) sends nothing either and throws nothing away.
"""

from __future__ import annotations

import threading
import time
from datetime import timedelta
from typing import Any

from pymongo.database import Database

from . import cabinet_rules as rules
from . import queue as q
from . import store

NOT_STARTED = ("READY", "HELD")  # a job of the other factory no machine took yet
STOPPED_AT_BOX = ("OUT_OF_RANGE", "VALVE_CLOSED", "BOX_FULL")  # a piece waiting before a box there (stock.STOPPED)
FRESH_DAYS = 2      # a piece taken into a run there and still not started after this is no longer counted
READ_PER_TICK = 300  # pieces whose field is read from their files in one look (the rest wait their turn, last)
SEND_PER_TICK = 100
KEPT_MAX = 20_000
SHOW_READ = 100      # pieces whose field the screen's count reads from their files (a cabinet the loop does not look at)
SHOW_EVERY = 20.0    # seconds: the queue counted again for the screen while nothing can be sent

_last: dict[tuple[str, str, str], dict[str, Any]] = {}  # (central db, factory, gate) -> what the last look saw
_lock = threading.Lock()


def cabinets(compiled: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {g: s for g, s in (compiled.get("gates") or {}).items()
            if s.get("type") == "store" and (s.get("config") or {}).get("mode") == rules.MODE}


def _send_gate(compiled: dict[str, Any], gid: str) -> str | None:
    """The one "ส่งไปโรงงานอื่น" its way out goes to (the flow check says when it is not one)."""
    to = {r["box"] for r in compiled["routes"].get(f"{gid}:out", [])}
    if len(to) != 1:
        return None
    d = next(iter(to))
    return d if ((compiled.get("gates") or {}).get(d) or {}).get("type") == "send" else None


def _target(db: Database, compiled: dict[str, Any], send: str) -> tuple[str, str]:
    from .teamshare import renamed_to
    cfg = compiled["gates"][send]["config"]
    name = str(cfg.get("factory") or "").strip()
    return renamed_to(db, name, None) or name, str(cfg.get("inbox") or "").strip()


def _kept(f: store.FactoryDB, gid: str, fields: dict[str, int] | None = None) -> list[dict[str, Any]]:
    from .stock import PARKED
    return list(f.packets.find({**PARKED, "sink": True, "sink_port": f"{gid}:out"}, fields).limit(KEPT_MAX))


def _text(c: Database, p: dict[str, Any], field: str) -> str:
    """What the piece's field reads: the values sent with it, else its .json file's."""
    from .memory import Piece
    piece = Piece(c, p)
    v = piece.values.get(field)
    if v is None:
        piece._json_fields()
        v = piece.values.get(field)
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return " · ".join(str(x) for x in v)
    return str(v)


def _note(f: store.FactoryDB, cfg: dict[str, Any]) -> tuple[list[dict[str, Any]] | None, list[str]]:
    """The topics of the cabinet's Note; None = the Note is not there (then nothing is sent: no order to go by)."""
    doc = f.notes.find_one({"_id": str(cfg.get("note") or "")}, {"text": 1})
    if doc is None:
        return None, ["ไม่พบ Note ลำดับที่เลือกไว้ (ถูกลบไปแล้ว?) · ตู้หยุดส่งจนกว่าจะเลือก Note ใหม่"]
    return rules.read_note(doc.get("text") or "")


def queue_of(f: store.FactoryDB, compiled: dict[str, Any], gid: str, *, read: int = READ_PER_TICK) -> dict[str, Any]:
    """The cabinet's queue now: {order: [(packet id, topic index or None)], topics, problems, counts}. Pieces whose
    field was not read yet are read now (up to `read` of them, the rest stand last until a later look)."""
    from .stock import _open_routes, _visible
    cfg = compiled["gates"][gid]["config"]
    field = cfg["field"].strip()
    topics, problems = _note(f, cfg)
    rx = [(i, rules.matcher(t["words"])) for i, t in enumerate(topics or [])]
    routes = _open_routes(f, f.flow, compiled)
    rows = []
    c = store.central(f)
    kept = _kept(f, gid, {"_id": 1, "created_at": 1, "cab": 1, "items": 1, "data": 1, "sink": 1, "sink_port": 1,
                            "route": 1, "taken": 1, "sent_in": 1})
    n_all = len(kept)
    too_old = q.now() - timedelta(days=int(cfg["keep_days"]))
    old: list[str] = []
    for p in kept:
        if not _visible(p, routes):
            continue
        if p.get("created_at") and p["created_at"] < too_old:
            old.append(p["_id"])  # past its days: never sent, thrown away (look)
            continue
        cab = p.get("cab") or {}
        if cab.get("f") != field:
            if read <= 0:
                rows.append((p, None, False))
                continue
            read -= 1
            cab = {"f": field, "t": _text(c, p, field)[:2000]}
            f.packets.update_one({"_id": p["_id"]}, {"$set": {"cab": cab}})
        rows.append((p, rules.rank_of(cab.get("t") or "", rx), True))
    last = len(topics or [])
    # topic order, then newest first; a piece not read yet stands after everything
    rows.sort(key=lambda r: (0 if r[2] else 1, last if r[1] is None else r[1], -(r[0]["created_at"].timestamp()
                                                                                   if r[0].get("created_at") else 0)))
    counts = [0] * last
    other = unread = 0
    for _, i, done in rows:
        if not done:
            unread += 1
        elif i is None:
            other += 1
        else:
            counts[i] += 1
    return {"order": [(r[0]["_id"], r[1]) for r in rows], "topics": topics, "problems": problems,
            "counts": [{"name": t["name"], "n": counts[i]} for i, t in enumerate(topics or [])], "other": other, "unread": unread,
            "kept": len(rows), "kept_all": n_all, "too_old": old}


def _started(t: store.FactoryDB | None, doc: dict[str, Any]) -> bool:
    """A piece the cabinet sent, taken into a run of the other factory: has a machine begun on it (or is it gone)?"""
    pid = (doc.get("from") or {}).get("packet")
    if t is None or not pid:
        return True
    # every copy of it there: one piece can be in two runs, a stale copy left at the edge of a run's range and the one
    # a later run worked on (phase 8 item 282, owner 18 Dec 2026: เฝ้า 2 v2 had done all 10, the cabinet counted 8 as
    # not started from their first copy and sent 2 at a time). Started = any copy started, or none is there any more
    copies = list(t.packets.find({"origin.from.packet": pid}, {"run_id": 1, "trace": 1, "dropped": 1, "drop_reason": 1,
                                                               "deleted": 1, "sink": 1}).limit(20))
    return not copies or any(_copy_started(t, pk) for pk in copies)


def _copy_started(t: store.FactoryDB, pk: dict[str, Any]) -> bool:
    """One copy of a sent piece in the other factory: has a machine begun on it (or is it gone)?"""
    if pk.get("deleted") or pk.get("sink"):
        return True
    jobs = list(t.jobs.find({"run_id": pk["run_id"], "trace": pk["trace"]}, {"status": 1, "attempt": 1}).limit(20))
    if jobs:
        return any(j.get("status") not in NOT_STARTED or (j.get("attempt") or 0) > 0 for j in jobs)
    # no job: waiting before a box there (a full box, out of the run's range), or gone some other way
    return not (pk.get("dropped") and pk.get("drop_reason") in STOPPED_AT_BOX) and bool(pk.get("dropped"))


def pending(db: Database, f: store.FactoryDB, send: str, target: str) -> int:
    """What went out through this send gate that the other factory has not started yet."""
    from .factories import INBOX
    c = store.central(db)[INBOX]
    mine = {"from.flow": f.flow, "from.gate": send, "flow": target}
    n = c.count_documents({**mine, "status": "waiting"})
    t = store.for_flow(db, target, create=False)
    since = q.now() - timedelta(days=FRESH_DAYS)
    for d in list(c.find({**mine, "status": "taken", "cab_started": {"$ne": True}, "taken_at": {"$gte": since}},
                         {"from": 1}).limit(rules.ROOM_MAX * 4)):
        if _started(t, d):
            c.update_one({"_id": d["_id"]}, {"$set": {"cab_started": True}})
        else:
            n += 1
    return n


def _expire(db: Database, f: store.FactoryDB, ids: list[str], cfg: dict[str, Any], label: str) -> int:
    """Throw away what waited in the cabinet longer than its days (as 🗑 ลบ does it, written in the box's history)."""
    from .stock import delete
    if not ids:
        return 0
    return delete(db, f.flow, ids=ids[:1000], by=f"🗂 {label} · อยู่ในตู้เกิน {cfg['keep_days']} วัน")["deleted"]


def _send_one(f: store.FactoryDB, compiled: dict[str, Any], gid: str, send: str, pid: str, topic: str | None) -> bool:
    from .factories import arrive
    from .stock import PARKED

    def txn(s):
        p = f.packets.find_one({**PARKED, "_id": pid, "sink": True, "sink_port": f"{gid}:out"}, session=s)
        if p is None:
            return False  # sent, moved or thrown away meanwhile
        run = (f.runs.find_one({"_id": p.get("run_id")}, session=s) if p.get("run_id") else None) or \
            {"_id": p.get("run_id"), "name": f.flow, **({"member": p["member"]} if p.get("member") else {})}
        with q.sending():
            arrive(f, s, run, compiled, send, p)
        f.packets.update_one({"_id": pid}, {"$set": {"cab_sent": {"at": q.now(), "topic": topic,
                                                                  "waited_s": int((q.now() - p["created_at"]).total_seconds())
                                                                  if p.get("created_at") else None}}}, session=s)
        return True
    return bool(q.in_txn(f, txn))


def look(db: Database, f: store.FactoryDB) -> dict[str, int]:
    """One look at every cabinet of this factory (the newest version of it). The queue is counted again only when
    something can be sent, or every SHOW_EVERY seconds for the screen (a cabinet of thousands of news waiting for a
    busy factory is not read every few seconds); what waited too long is thrown away when the queue is counted."""
    from .gates import valve_open
    from .stock import _latest
    out = {"sent": 0, "expired": 0}
    v = _latest(f)
    if v is None:
        return out
    compiled = v["compiled"]
    for gid, g in cabinets(compiled).items():
        cfg = g["config"]
        if rules.config_problem(cfg):
            continue
        key = (store.central(db).name, f.flow, gid)
        is_open = valve_open(f, None, f.flow, gid, {"open": bool(cfg.get("open"))})
        send = _send_gate(compiled, gid)
        info: dict[str, Any] = {"open": is_open, "room": cfg["room"], "send": send}
        last = _fresh(key, f, gid)
        if not is_open or send is None:
            _keep(key, {**info, **(last or _shown(queue_of(f, compiled, gid))), "pending": None}, last is None)
            continue
        target, _inbox = _target(db, compiled, send)
        n = pending(db, f, send, target)
        room = max(0, min(cfg["room"] - n, SEND_PER_TICK))
        if not room and last is not None:
            _keep(key, {**info, "pending": n, "target": target}, False)
            continue
        qd = queue_of(f, compiled, gid)
        out["expired"] += _expire(db, f, qd["too_old"], cfg, g.get("label") or gid)
        sent = 0
        if qd["topics"] is not None:
            for pid, i in qd["order"]:
                if sent >= room:
                    break
                if _send_one(f, compiled, gid, send, pid, qd["topics"][i]["name"] if i is not None else None):
                    sent += 1
        out["sent"] += sent
        if sent:
            # a FactoryDB refuses bool() (pymongo's Database does): `for_flow(...) or f` raised after every send
            other = store.for_flow(db, target, create=False)
            store.wake(other if other is not None else f)
            # counted again for the screen: what came in while sending is read too (read=0 left it "unread" on the
            # label until SHOW_EVERY: never seen while the wake above raised, test_fac1k after g7q)
            qd = queue_of(f, compiled, gid)
        _keep(key, {**info, **_shown(qd), "pending": n + sent, "target": target}, True)
    return out


def _shown(qd: dict[str, Any]) -> dict[str, Any]:
    return {"counts": qd["counts"], "other": qd["other"], "unread": qd["unread"], "kept": qd["kept"], "kept_all": qd["kept_all"],
            "problems": qd["problems"],
            "no_note": qd["topics"] is None}


def _keep(key: tuple[str, str, str], info: dict[str, Any], counted: bool) -> None:
    """What the screen shows of this cabinet; counted = its queue part (counts) was counted just now."""
    with _lock:
        was = _last.get(key) or {}
        _last[key] = {**was, **{k: v for k, v in info.items() if not k.startswith("_")},
                      "_counted": time.monotonic() if counted else was.get("_counted", 0.0), "at": q.now().isoformat()}


def _fresh(key: tuple[str, str, str], f: store.FactoryDB, gid: str) -> dict[str, Any] | None:
    """The queue part of the last look, when it was counted less than SHOW_EVERY seconds ago and as many pieces wait
    in the cabinet now (one that came in or went out is counted at once; a changed Note waits for SHOW_EVERY)."""
    from .stock import PARKED
    with _lock:
        was = _last.get(key)
    if not was or time.monotonic() - was.get("_counted", 0.0) > SHOW_EVERY:
        return None
    if f.packets.count_documents({**PARKED, "sink": True, "sink_port": f"{gid}:out"}) != was.get("kept_all"):
        return None
    return {k: was[k] for k in ("counts", "other", "unread", "kept", "kept_all", "problems", "no_note") if k in was}


def tick(db: Database, factories: list[store.FactoryDB]) -> dict[str, int]:
    """The Server's timer loop: every cabinet of the factories it looks at (never one ⏸ switched off)."""
    out = {"sent": 0, "expired": 0}
    for f in factories:
        got = look(db, f)
        out["sent"] += got["sent"]
        out["expired"] += got["expired"]
    return out


def needs_timer(f: store.FactoryDB) -> bool:
    """Something waits in a cabinet whose way out is open: the timer loop keeps looking at this factory."""
    from .gates import valve_open
    from .stock import PARKED, _latest
    v = _latest(f)
    if v is None:
        return False
    for gid, g in cabinets(v["compiled"]).items():
        if valve_open(f, None, f.flow, gid, {"open": bool((g.get("config") or {}).get("open"))}) and \
                f.packets.find_one({**PARKED, "sink": True, "sink_port": f"{gid}:out"}, {"_id": 1}):
            return True
    return False


def shown(db: Database, f: store.FactoryDB | None, compiled: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """What the screen shows on each cabinet (stock.summary): what the timer loop's last look saw; its queue counted
    again here (reading the field of SHOW_READ pieces at most) when that is older than SHOW_EVERY (a cabinet closed, or of a factory the
    loop does not look at now). pending None = not counted (closed, or no way out)."""
    out: dict[str, dict[str, Any]] = {}
    if f is None:
        return out
    for gid in cabinets(compiled):
        cfg = compiled["gates"][gid]["config"]
        if rules.config_problem(cfg):
            continue
        key = (store.central(db).name, f.flow, gid)
        if _fresh(key, f, gid) is None:
            _keep(key, {"room": cfg["room"], **_shown(queue_of(f, compiled, gid, read=SHOW_READ))}, True)
        with _lock:
            got = dict(_last[key])
        out[gid] = {"pending": None, **{k: v for k, v in got.items() if not k.startswith("_")}}
    return out
