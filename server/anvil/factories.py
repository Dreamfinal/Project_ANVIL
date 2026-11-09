"""Pipes to other factories (phase 7 10C; owner 9 Nov 2026: "ควรมีท่อที่ต่อ input output ไปโรงงานอื่นได้ด้วยนะ
เพราะเราไม่ได้มีแค่โรงงานเดียว").

Two gates:
  send    "ส่งไปโรงงานอื่น"   config {factory: <flow name>, inbox: <id of a receive gate in that flow>}
  receive "รับจากโรงงานอื่น"  config {autostart: bool, format?: "md"}; one output "out", a start of its flow

A piece reaching a send gate goes to the inbox of the other factory, kept here on the owner's Server:
  factory_inbox: {_id, flow, inbox, items, data, from: {flow, run, gate, label}, at,
                  status: "waiting" | "taken", run_id?, taken_at?}
If that factory has a run going (jobs to do, or gates holding pieces) whose version has the inbox, the piece
goes into it at once. Otherwise it waits: the run dialog of that factory can take what waits, and an inbox set
to "เริ่มรันเองเมื่อมีของเข้า" starts a run of the saved flow by itself (the Server's timer loop, every few s).
"""

from __future__ import annotations

import time
from typing import Any, Callable

from pymongo.database import Database

from . import queue as q
from . import store

INBOX = "factory_inbox"
TAKE_MAX = 10_000  # pieces one run takes from an inbox at once


def _gate_cfg(compiled: dict[str, Any], gid: str) -> dict[str, Any] | None:
    g = (compiled.get("gates") or {}).get(gid)
    return g if g and g.get("type") == "receive" else None


def _going(db: Database, s, run_id: str) -> bool:
    """A run that is still doing something (jobs to do or being done, or gates holding pieces)."""
    return bool(db.jobs.find_one({"run_id": run_id, "status": {"$in": ["READY", "CLAIMED"]}}, {"_id": 1}, session=s)
                or db.gate_held.find_one({"$or": [{"run_id": run_id}, {"runs": run_id}]}, {"_id": 1}, session=s)
                or db.gate_timers.find_one({"run_id": run_id}, {"_id": 1}, session=s))


def live_run(db: Database, s, flow: str, inbox: str) -> tuple[dict[str, Any], dict[str, Any], Database] | None:
    """The newest run of that factory that is going and has this inbox (stopped and cancelled runs do not count),
    with that factory's database (phase 7 10D: every run in it is of this factory)."""
    f = store.for_flow(db, flow, create=False)
    if f is None:
        return None  # it never ran: nothing going
    for run in f.runs.find({"cancelled": {"$ne": True}, "held": {"$ne": True}},
                           session=s).sort("created_at", -1).limit(5):
        v = f.flow_versions.find_one({"_id": run["version_id"]}, {"compiled": 1}, session=s)
        compiled = (v or {}).get("compiled") or {}
        if _gate_cfg(compiled, inbox) and _going(f, s, run["_id"]):
            return run, compiled, f
    return None


def _deliver(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], doc: dict[str, Any]) -> None:
    piece = {"items": doc.get("items") or [], "data": doc.get("data"), "trace": q.new_id("tr"), "hops": {},
             "origin": {"box": doc["inbox"], "port": "out", "from": doc.get("from")}}
    q.send(db, s, run, compiled, doc["inbox"], "out", [piece])


def arrive(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], gid: str, pkt: dict[str, Any]) -> None:
    """A piece reached a send gate (inside the delivery's transaction)."""
    g = compiled["gates"][gid]
    cfg = g["config"]
    target, inbox = str(cfg.get("factory") or "").strip(), str(cfg.get("inbox") or "").strip()
    me = run.get("name") or (db.runs.find_one({"_id": run["_id"]}, {"name": 1}, session=s) or {}).get("name") or ""
    doc = {"_id": q.new_id("ib"), "flow": target, "inbox": inbox, "items": pkt.get("items") or [], "data": pkt.get("data"),
           "from": {"flow": me, "run": run["_id"], "gate": gid, "label": g["label"]},
           "at": q.now(), "status": "waiting"}
    live = live_run(db, s, target, inbox)
    if live:
        _deliver(live[2], s, live[0], live[1], doc)  # into the other factory's database, same transaction
        doc.update(status="taken", run_id=live[0]["_id"], taken_at=q.now())
    db[INBOX].insert_one(doc, session=s)
    db.packets.update_one({"_id": pkt["_id"]}, {"$set": {"sent_to": {"flow": target, "inbox": inbox, "id": doc["_id"]}}},
                          session=s)


def take_waiting(db: Database, s, run: dict[str, Any], compiled: dict[str, Any]) -> int:
    """"เอาของที่รออยู่": every piece waiting in this factory's inboxes goes into this run."""
    n = 0
    for gid, g in (compiled.get("gates") or {}).items():
        if g.get("type") != "receive":
            continue
        for doc in list(db[INBOX].find({"flow": run.get("name") or "", "inbox": gid, "status": "waiting"},
                                       session=s).sort("at", 1).limit(TAKE_MAX - n)):
            _deliver(db, s, run, compiled, doc)
            db[INBOX].update_one({"_id": doc["_id"]}, {"$set": {"status": "taken", "run_id": run["_id"], "taken_at": q.now()}},
                                 session=s)
            n += 1
    return n


def waiting(db: Database, flow: str) -> dict[str, int]:
    """{inbox gate id: pieces waiting} of a factory (for "📥 12 ชิ้นรออยู่")."""
    return {row["_id"]: row["n"] for row in db[INBOX].aggregate([
        {"$match": {"flow": flow, "status": "waiting"}}, {"$group": {"_id": "$inbox", "n": {"$sum": 1}}}])}


def clear_waiting(db: Database, flow: str, inbox: str | None = None) -> int:
    """"ทิ้งของที่รออยู่" (they are kept, marked thrown away, not deleted)."""
    cond: dict[str, Any] = {"flow": flow, "status": "waiting", **({"inbox": inbox} if inbox else {})}
    return db[INBOX].update_many(cond, {"$set": {"status": "thrown", "taken_at": q.now()}}).modified_count


def run_counts(db: Database, run: dict[str, Any], compiled: dict[str, Any]) -> dict[str, int]:
    """Per gate of a run: pieces a send gate sent on / a receive gate took (for the label under the gate)."""
    out: dict[str, int] = {}
    for gid, g in (compiled.get("gates") or {}).items():
        if g.get("type") == "send":
            out[gid] = db[INBOX].count_documents({"from.run": run["_id"], "from.gate": gid})
        elif g.get("type") == "receive":
            out[gid] = db[INBOX].count_documents({"run_id": run["_id"], "inbox": gid})
    return out


# --------------------------------------------------------------------------- flows on disk

def inboxes_of(flow: dict[str, Any]) -> list[dict[str, Any]]:
    """The receive gates of a saved flow: what a send gate in another factory can choose."""
    out = []
    for n in flow.get("nodes") or []:
        g = n.get("gate") or {}
        if n.get("kind") == "gate" and g.get("type") == "receive":
            out.append({"id": n["id"], "label": n.get("label") or n["id"], "format": g.get("format") or None,
                        "autostart": bool(g.get("autostart"))})
    return out


def sends_of(flow: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for n in flow.get("nodes") or []:
        g = n.get("gate") or {}
        if n.get("kind") == "gate" and g.get("type") == "send":
            out.append({"id": n["id"], "label": n.get("label") or n["id"], "factory": str(g.get("factory") or "").strip(),
                        "inbox": str(g.get("inbox") or "").strip()})
    return out


def link_issues(flow: dict[str, Any], compiled: dict[str, Any],
                load: Callable[[str], dict[str, Any] | None]) -> list[dict[str, Any]]:
    """The flow check for send gates: the other factory and its inbox are still there, the file kinds match."""
    out = []
    cache: dict[str, dict[str, Any] | None] = {}
    for s in sends_of(flow):
        if not s["factory"] or not s["inbox"]:
            continue  # the gate's own check says what is missing
        if s["factory"] not in cache:
            try:
                cache[s["factory"]] = load(s["factory"])
            except Exception:  # noqa: BLE001 - missing / unreadable: said below
                cache[s["factory"]] = None
        other = cache[s["factory"]]
        if other is None:
            out.append({"level": "warning", "code": "FACTORY_MISSING", "node": s["id"], "edge": None,
                        "message": f"{s['label']}: ไม่พบโรงงาน \"{s['factory']}\" ของที่ส่งไปจะรออยู่จนกว่าจะมีโรงงานนี้"})
            continue
        boxes = {i["id"]: i for i in inboxes_of(other)}
        ib = boxes.get(s["inbox"])
        if ib is None:
            out.append({"level": "warning", "code": "INBOX_MISSING", "node": s["id"], "edge": None,
                        "message": f"{s['label']}: โรงงาน \"{s['factory']}\" ไม่มีช่องรับนี้แล้ว เลือกช่องรับใหม่"})
            continue
        if ib["format"]:
            fed = {b["format"] for k, lst in (compiled.get("routes") or {}).items() for r in lst if r["box"] == s["id"]
                   for b in [next((p for p in (compiled.get("boxes") or {}).get(k.split(":", 1)[0], {}).get("outputs", [])
                                   if p["id"] == k.split(":", 1)[1]), {})] if b.get("format")}
            wrong = sorted(f for f in fed if f != ib["format"])
            if wrong:
                out.append({"level": "warning", "code": "INBOX_FORMAT", "node": s["id"], "edge": None,
                            "message": f"{s['label']}: ส่งไฟล์ .{', .'.join(wrong)} แต่ช่องรับ \"{ib['label']}\" "
                                       f"ของโรงงาน {s['factory']} รับ .{ib['format']}"})
    return out


def links(flows: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """หน้าโปรเจกต์: which factory sends to which (from the saved flows)."""
    out = []
    for name, f in flows.items():
        for s in sends_of(f):
            other = flows.get(s["factory"])
            ib = next((i for i in inboxes_of(other) if i["id"] == s["inbox"]), None) if other else None
            out.append({"from": name, "gate": s["id"], "label": s["label"], "to": s["factory"], "inbox": s["inbox"],
                        "inbox_label": ib["label"] if ib else None, "ok": ib is not None})
    return out


# --------------------------------------------------------------------------- "เริ่มรันเองเมื่อมีของเข้า"

_failed: dict[str, float] = {}  # factory -> when starting it last failed (tried again a minute later)
RETRY_SECONDS = 60


def autostart(db: Database, load: Callable[[str], dict[str, Any]],
              publish: Callable[[str, dict[str, Any]], str]) -> list[str]:
    """Called by the Server's timer loop. For each factory with pieces waiting in an inbox set to start by
    itself: put them into its going run, or publish its saved flow and start a run that takes them."""
    started = []
    pairs = {(r["_id"]["flow"], r["_id"]["inbox"]) for r in db[INBOX].aggregate([
        {"$match": {"status": "waiting"}}, {"$group": {"_id": {"flow": "$flow", "inbox": "$inbox"}}}])}
    for flow in sorted({f for f, _ in pairs}):
        if time.time() - _failed.get(flow, 0) < RETRY_SECONDS:
            continue
        try:
            saved = load(flow)
        except Exception:  # noqa: BLE001 - no such factory: the pieces wait
            continue
        auto = {i["id"] for i in inboxes_of(saved) if i["autostart"]}
        if not any((flow, ib) in pairs for ib in auto):
            continue
        try:
            def into_live(s):
                for ib in auto:
                    live = live_run(db, s, flow, ib)
                    if live:
                        return take_waiting(live[2], s, live[0], live[1])
                return None
            if q.in_txn(db, into_live) is not None:
                continue
            vid = publish(flow, saved)
            r = q.start_run(db, vid, [], inbox=True, trigger={"inbox": sorted(auto)})
            started.append(r["run_id"])
        except Exception as e:  # noqa: BLE001 - e.g. the flow has errors: try again later, say why in the log
            _failed[flow] = time.time()
            print(f"[anvil] factory {flow}: could not start by itself: {e!r}", flush=True)
    return started
