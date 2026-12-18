"""Pipes to other factories (phase 7 10C; owner 9 Nov 2026: "ควรมีท่อที่ต่อ input output ไปโรงงานอื่นได้ด้วยนะ
เพราะเราไม่ได้มีแค่โรงงานเดียว").

Two gates:
  send    "ส่งไปโรงงานอื่น"   config {factory: <flow name>, inbox: <id of a receive gate in that flow>}
  receive "รับจากโรงงานอื่น"  config {autostart: bool, format?: "md"}; one output "out", a start of its flow

A piece reaching a send gate goes to the inbox of the other factory, kept here on the owner's Server:
  factory_inbox: {_id, flow, inbox, items, data, from: {flow, run, gate, label}, at,
                  status: "waiting" | "taken", run_id?, taken_at?}
If that factory has a run going (jobs to do, or gates holding pieces) whose version has the inbox and whose range
lets the piece on past it, the piece goes into it at once. Otherwise it waits: the run dialog of that factory can take what waits, and an inbox set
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


def live_run(db: Database, s, flow: str, inbox: str, member: str | None = None) -> tuple[dict[str, Any], dict[str, Any], Database] | None:
    """The newest run of that factory that is going and has this inbox (stopped and cancelled runs do not count),
    with that factory's database (phase 7 10D: every run in it is of this factory). member: only a run of that
    team member (phase 7 10F: what a member sends is worked on by their own machine); None: only the owner's.
    A run of "ทำต่อของที่คาอยู่" that is not 📡 เฝ้ากล่อง (series.waiting, no series.wait) does not count: it took what
    waited when it began, so many pieces or the ones picked, "never what comes later" (queue.start_run's `before`).
    Owner 5 Dec 2026 (phase 7 item 266, "แก้ได้เลย"): ▶ on เฝ้า 2's box 2.1 with 1 piece took 5, because each job it
    began let 🗂 ตู้เอกสาร send one more and that one went straight into the run. What comes later waits in the inbox."""
    f = store.for_flow(db, flow, create=False)
    if f is None:
        return None  # it never ran: nothing going
    for run in f.runs.find({"cancelled": {"$ne": True}, "held": {"$ne": True}, "member": member,
                            "$nor": [{"series.waiting": True, "series.wait": {"$ne": True}}]},
                           session=s).sort("created_at", -1).limit(5):
        v = f.flow_versions.find_one({"_id": run["version_id"]}, {"compiled": 1}, session=s)
        compiled = (v or {}).get("compiled") or {}
        if _gate_cfg(compiled, inbox) and _in_range(run, compiled, inbox) and _going(f, s, run["_id"]):
            return run, compiled, f
    return None


def _in_range(run: dict[str, Any], compiled: dict[str, Any], inbox: str) -> bool:
    """A run of a range of boxes takes from this inbox only if a node the inbox sends to is in its range (phase 8 item
    282, owner 18 Dec 2026: เฝ้า 2 v2 ran 2.0a in one run and 2.0b–2.4 in a newer one; what 🗂 ตู้เอกสาร sent went into
    the newer, stopped at the edge of its range before 2.0a, and was never worked on there)."""
    rng = run.get("range")
    return not rng or bool(q._graph(compiled)[0].get(inbox, set()) & set(rng.get("allowed") or []))


def group_run(db: Database, s, flow: str, inbox: str, group: str) -> tuple[dict[str, Any], dict[str, Any], Database] | None:
    """That factory's run of the same group (phase 7 10F "หลายโรงงาน / ทุกโรงงาน"): it takes the piece even when it
    has nothing else to do yet, as long as it is not cancelled."""
    f = store.for_flow(db, flow, create=False)
    if f is None:
        return None
    run = f.runs.find_one({"group": group, "cancelled": {"$ne": True}}, session=s)
    if not run:
        return None
    v = f.flow_versions.find_one({"_id": run["version_id"]}, {"compiled": 1}, session=s)
    compiled = (v or {}).get("compiled") or {}
    return (run, compiled, f) if _gate_cfg(compiled, inbox) else None


# --------------------------------------------------------------------------- several factories in one run (10F)

GROUPS = "run_groups"


def start_group(db: Database, version_id: str, names: list[str], opts: dict[str, Any], member: dict[str, Any] | None,
                load: Callable[[str], dict[str, Any]], publish: Callable[[str, dict[str, Any]], str],
                admin: dict[str, Any] | None = None) -> dict[str, Any]:
    """"หลายโรงงาน / ทุกโรงงาน" (owner 10 Nov 2026): one run in each of these factories, as a group. The open
    factory (version_id, as it is in the editor) gets what was put in; the others run their saved flow. member / admin
    as queue.start_run (a member's own machine, or 🛡 a แอดมิน's machines picked). What one
    sends through a pipe to another of the group goes straight into that one's run. take ("all") = each also works
    on what waits in it. Runs are made from the end of the pipes back, so a run exists before a piece reaches it."""
    v = q._version(db, version_id, with_flow=True)  # the one caller that reads the saved flow (its pipes to other factories)
    cur = v["name"]
    names = list(dict.fromkeys([cur] + [n for n in names if n and n != cur]))
    flows = {cur: v.get("flow") or {}}
    for n in names[1:]:
        flows[n] = load(n)
    feeds = {n: {s["factory"] for s in sends_of(flows[n]) if s["factory"] in flows and s["factory"] != n} for n in names}
    order: list[str] = []
    left = set(names)
    while left:  # those whose targets in the group already have a run come next (a loop: any order)
        ready = sorted(n for n in left if feeds[n] <= set(order)) or sorted(left)
        for n in ready:
            if n not in order:
                order.append(n)
        left -= set(ready)
    gid = q.new_id("grp")
    db[GROUPS].insert_one({"_id": gid, "runs": [], "created_at": q.now(), **({"member": member["_id"]} if member else {}),
                           **({"admin": admin["_id"]} if admin else {})})
    take = "all" if opts.get("take") else None
    common = {"max_attempts": opts.get("max_attempts"), "workers": opts.get("workers"), "member": member, "group": gid,
              "ai": opts.get("ai"), "admin": admin}  # the model / effort picked in the run dialog: every factory of the group
    runs, first = [], None
    for n in order:
        if n == cur:
            r = q.start_run(db, version_id, opts.get("inputs") or [], limits=opts.get("limits"), take=take,
                            box_workers=opts.get("box_workers"), **common)  # the boxes picked are this factory's
            first = r
        else:
            r = q.start_run(db, publish(n, flows[n]), [], take=take, **common)
        runs.append({"flow": n, "run_id": r["run_id"], "taken": r.get("taken", 0)})
        db[GROUPS].update_one({"_id": gid}, {"$push": {"runs": {"flow": n, "run_id": r["run_id"]}}})
    assert first is not None
    if not (opts.get("inputs") or sum(x["taken"] for x in runs)):
        for x in runs:  # nothing to do anywhere: no empty runs left behind
            q.cancel_run(db, x["run_id"])
        raise q.QueueError(422, "NOTHING_WAITING", "ไม่มีของให้ทำ: ใส่ของใหม่ หรือติ๊กทำต่อของที่คาอยู่ (โรงงานที่เลือกยังไม่มีของคา)")
    return {**first, "group": gid, "runs": runs}


def group_of(db: Database, run_id: str) -> list[dict[str, Any]]:
    """The other runs of the group this run belongs to ([] = not in a group)."""
    f = q.on_run(db, run_id)
    run = f.runs.find_one({"_id": run_id}, {"group": 1}) or {}
    if not run.get("group"):
        return []
    g = db[GROUPS].find_one({"_id": run["group"]}) or {}
    return [x for x in g.get("runs") or [] if x["run_id"] != run_id]


def _deliver(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], doc: dict[str, Any]) -> None:
    piece = {"items": doc.get("items") or [], "data": doc.get("data"), "trace": q.new_id("tr"), "hops": {},
             "origin": {"box": doc["inbox"], "port": "out", "from": doc.get("from")}}
    q.send(db, s, run, compiled, doc["inbox"], "out", [piece])


def arrive(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], gid: str, pkt: dict[str, Any]) -> None:
    """A piece reached a send gate (inside the delivery's transaction)."""
    g = compiled["gates"][gid]
    cfg = g["config"]
    target, inbox = str(cfg.get("factory") or "").strip(), str(cfg.get("inbox") or "").strip()
    from .teamshare import renamed_to
    target = renamed_to(db, target, s) or target  # renamed while this run was going (phase 7 item 84)
    me = run.get("name") or (db.runs.find_one({"_id": run["_id"]}, {"name": 1}, session=s) or {}).get("name") or ""
    member = run.get("member")
    doc = {"_id": q.new_id("ib"), "flow": target, "inbox": inbox, "items": pkt.get("items") or [], "data": pkt.get("data"),
           # packet + trace: the piece that reached this gate, so 🧭 ดูเส้นทาง (lineage.py) walks on into this
           # factory from the other one (owner 27 Nov 2026: "ข้ามโรงงาน แล้วทำต่อ … บอสสามารถดูได้")
           "from": {"flow": me, "run": run["_id"], "gate": gid, "label": g["label"], "packet": pkt["_id"],
                    "trace": pkt.get("trace")},
           "at": q.now(), "status": "waiting",
           # sent by a team member's run (phase 7 10F, owner: "ใครกด ก็รันที่เครื่องคนนั้น"): only a run of
           # theirs takes it; the Server's timer starts one by itself if none is going
           **({"member": member} if member else {})}
    live = group_run(db, s, target, inbox, run["group"]) if run.get("group") else None
    live = live or live_run(db, s, target, inbox, member)
    if live:
        _deliver(live[2], s, live[0], live[1], doc)  # into the other factory's database, same transaction
        doc.update(status="taken", run_id=live[0]["_id"], taken_at=q.now())
    db[INBOX].insert_one(doc, session=s)
    db.packets.update_one({"_id": pkt["_id"]}, {"$set": {"sent_to": {"flow": target, "inbox": inbox, "id": doc["_id"]}}},
                          session=s)


IMPORT_MAX = 5_000  # pieces one "นำเข้าไฟล์ / โฟลเดอร์" adds at once


def import_pieces(db: Database, flow: str, inbox: str, pieces: list[dict[str, Any]], label: str = "",
                  member: dict[str, Any] | None = None) -> dict[str, int]:
    """"นำเข้าไฟล์ / โฟลเดอร์" on a receive gate (owner 10 Nov 2026: "บางทีมันเป็นแบบ รับ import ไฟล์ หรือ folder
    อันนึงมา แล้วเอาจาก folder นั้นมาใช้ต่อ"): the owner puts pieces into the inbox by hand. They are like pieces
    another factory sent: a going run of this factory takes them at once, else they wait (the run dialog's
    "ทำต่อของที่คาอยู่", ▶ on the box after the inbox, or "เริ่มรันเองเมื่อมีของเข้า"). A piece: {items, data}.
    member: a team member imported them (phase 7 item 137): like what a member's run sends, only a run of theirs
    takes them ("ใครกด ก็รันที่เครื่องคนนั้น"); None: the owner's."""
    mid = member["_id"] if member else None
    flow, inbox = str(flow or "").strip(), str(inbox or "").strip()
    if not flow or not inbox:
        raise q.QueueError(422, "INBOX_IMPORT", "ต้องระบุโรงงานและช่องรับ")
    clean = []
    for p in pieces[:IMPORT_MAX]:
        items = [{"name": str(it.get("name") or it["sha256"][:12]), "sha256": str(it["sha256"]), "size": int(it.get("size") or 0)}
                 for it in (p.get("items") or []) if isinstance(it, dict) and it.get("sha256")]
        if items:
            clean.append({"items": items, "data": p.get("data") if isinstance(p.get("data"), dict) else None})
    if not clean:
        raise q.QueueError(422, "INBOX_IMPORT", "ไม่มีไฟล์ให้นำเข้า")
    out = {"waiting": 0, "taken": 0}

    def put(s):
        out.update(waiting=0, taken=0)  # a retried transaction counts again from 0
        live = live_run(db, s, flow, inbox, mid)
        for p in clean:
            doc = {"_id": q.new_id("ib"), "flow": flow, "inbox": inbox, "items": p["items"], "data": p["data"],
                   "from": {"flow": "", "run": None, "gate": None, "label": label or "นำเข้าเอง", "imported": True,
                            **({"by": member.get("name") or ""} if member else {})},
                   "at": q.now(), "status": "waiting", **({"member": mid} if mid else {})}
            if live:
                _deliver(live[2], s, live[0], live[1], doc)
                doc.update(status="taken", run_id=live[0]["_id"], taken_at=q.now())
                out["taken"] += 1
            else:
                out["waiting"] += 1
            db[INBOX].insert_one(doc, session=s)
    q.in_txn(db, put)
    return out


def take_waiting(db: Database, s, run: dict[str, Any], compiled: dict[str, Any]) -> int:
    """"เอาของที่รออยู่": every piece waiting in this factory's inboxes goes into this run."""
    n = 0
    for gid, g in (compiled.get("gates") or {}).items():
        if g.get("type") != "receive":
            continue
        # the owner's runs take the owner's pieces; a member's run only what that member sent
        for doc in list(db[INBOX].find({"flow": run.get("name") or "", "inbox": gid, "status": "waiting", "member": run.get("member")},
                                       session=s).sort("at", 1).limit(TAKE_MAX - n)):
            _deliver(db, s, run, compiled, doc)
            db[INBOX].update_one({"_id": doc["_id"]}, {"$set": {"status": "taken", "run_id": run["_id"], "taken_at": q.now()}},
                                 session=s)
            n += 1
    return n


def waiting(db: Database, flow: str, member: str | None = None) -> dict[str, int]:
    """{inbox gate id: pieces waiting} of a factory (for "📥 12 ชิ้นรออยู่"): the owner's pieces, and with member
    (the team web) that member's too, so what they imported shows (phase 7 item 137)."""
    who: Any = {"$in": [None, member]} if member else None
    return {row["_id"]: row["n"] for row in db[INBOX].aggregate([
        {"$match": {"flow": flow, "status": "waiting", "member": who}}, {"$group": {"_id": "$inbox", "n": {"$sum": 1}}}])}


def clear_waiting(db: Database, flow: str, inbox: str) -> int:
    """"ทิ้งของที่รออยู่" of one 📥 ช่องรับ (they are kept, marked thrown away, not deleted). The owner's pieces only.
    No inbox is a mistake in the caller: it used to mean every inbox of the factory (phase 7 item 124)."""
    if not (isinstance(inbox, str) and inbox):
        raise TypeError("inbox: the id of one 📥 ช่องรับ")
    cond: dict[str, Any] = {"flow": flow, "status": "waiting", "member": None, "inbox": inbox}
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
    itself: put them into its going run, or publish its saved flow and start a run that takes them. A factory
    ⏸ switched off (phase 7 item 251) starts nothing: its pieces wait until it is switched on."""
    off = store.off_names(db)
    started = _member_runs(db, load, publish, off)
    pairs = {(r["_id"]["flow"], r["_id"]["inbox"]) for r in db[INBOX].aggregate([
        {"$match": {"status": "waiting", "member": None}}, {"$group": {"_id": {"flow": "$flow", "inbox": "$inbox"}}}])}
    for flow in sorted({f for f, _ in pairs} - off):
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


def _member_runs(db: Database, load: Callable[[str], dict[str, Any]],
                 publish: Callable[[str, dict[str, Any]], str], off: set[str]) -> list[str]:
    """Pieces a team member's run sent to another factory (phase 7 10F, owner 10 Nov 2026: "ใครกด ก็รันที่เครื่อง
    คนนั้น"), waiting in an inbox set to start by itself: into a going run of that member there, or a new run of
    theirs (their machine, their Codex quota) — never the owner's. Not set to start by itself: they wait, and
    "ทำต่อของที่คาอยู่" or ▶ on the box after the inbox takes them (the run dialog's "หลายโรงงาน" runs both at once)."""
    from .teamshare import shared
    started = []
    rows = {(r["_id"]["flow"], r["_id"]["member"], r["_id"]["inbox"]) for r in db[INBOX].aggregate([
        {"$match": {"status": "waiting", "member": {"$ne": None}}},
        {"$group": {"_id": {"flow": "$flow", "member": "$member", "inbox": "$inbox"}}}])
            if r["_id"]["flow"] not in off}
    if not rows:
        return started
    team = set(shared(db))
    loaded: dict[str, set[str]] = {}
    groups = set()
    for flow, mid, ib in rows:
        if flow not in loaded:
            try:
                loaded[flow] = {i["id"] for i in inboxes_of(load(flow)) if i["autostart"]}
            except Exception:  # noqa: BLE001 - no such factory: the pieces wait
                loaded[flow] = set()
        if ib in loaded[flow]:
            groups.add((flow, mid))
    for flow, mid in sorted(groups):
        key = f"{flow}\x00{mid}"
        if time.time() - _failed.get(key, 0) < RETRY_SECONDS:
            continue
        member = db.members.find_one({"_id": mid, "status": "approved"})
        if not member or flow not in team:
            continue  # suspended, or the factory is no longer open to the team: the pieces wait
        try:
            saved = load(flow)
            boxes = loaded[flow]

            def into_live(s, flow=flow, mid=mid, boxes=boxes):
                for ib in boxes:
                    live = live_run(db, s, flow, ib, mid)
                    if live:
                        return take_waiting(live[2], s, live[0], live[1])
                return None
            if q.in_txn(db, into_live) is not None:
                continue
            vid = publish(flow, saved)
            r = q.start_run(db, vid, [], inbox=True, trigger={"inbox": sorted(boxes)}, member=member)
            started.append(r["run_id"])
        except Exception as e:  # noqa: BLE001 - e.g. the flow has errors: try again later, say why in the log
            _failed[key] = time.time()
            print(f"[anvil] factory {flow}: could not start a run for member {mid}: {e!r}", flush=True)
    return started
