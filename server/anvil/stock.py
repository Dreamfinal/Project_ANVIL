"""Work sitting at the boxes of a factory, over every run (phase 7 10E).

Owner, 10 Nov 2026: "มันควรจะโชวงานคาไว้ที่กล่องเลย ถ้าเคยรันก็โชวคาไว้แบบนั้นแหละ เพราะงานเรามันเป็นงานต่อเนื่อง".
Work belongs to the factory, not to the run that made it. Like a conveyor:

- a piece a box finished that has not gone on (the run ended at that box, or what it went to was outside the
  run's boxes) sits at that box until the box it goes to takes it ("▶" on that box), then it is gone from here
- a piece of a stopped run not worked on yet (HELD job) sits at the box that would work on it
- what came out of the flow's ends sits at the box (or gate) that made it, as the result
- any of them can be deleted, one by one or all of a box; a deleted piece no longer counts in the box's numbers

Nothing is stored twice: these are the packets every run already keeps (sink / OUT_OF_RANGE / VALVE_CLOSED / BOX_FULL) and
its HELD jobs.
A packet gets `taken: [node]` when a box took it, `deleted: True` when someone threw it away.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import timedelta
from typing import Any, Callable

from pymongo import ReturnDocument
from pymongo.database import Database

from . import queue as q
from . import store

MAX_LIST = 300  # pieces of one box listed at a time (newest first)
MAX_PICK = 5000  # pieces one press may pick


class _Every:
    """ALL: every piece that can go, said out loud ({"all": true} on the screen). A list left out (None) is never
    taken as "all" (owner 17 Nov 2026: "ออกแบบ API ให้ใช้ผิดได้ยาก"): that is how a missing list emptied a whole box."""
    __slots__ = ()

    def __repr__(self) -> str:
        return "ALL"


ALL = _Every()


def _picked(ids: list[str] | _Every) -> list[str] | None:
    """These ids (None = ALL). Anything else is a mistake in the caller, not a request for everything."""
    if ids is ALL:
        return None
    if not isinstance(ids, list) or not ids:
        raise TypeError("ids: a list of piece ids, or stock.ALL")
    return [str(i) for i in ids][:MAX_PICK]

# a piece that stopped somewhere: at a flow's end / the end of a run's range, or headed outside a run's boxes;
# not thrown away, not sent to another factory
# (VALVE_CLOSED: it reached a valve that was shut, so it stays at the node before the valve, owner 11 Nov 2026:
# "วาว์ล จะไม่มีของมากองอีก") · moved_to: "ดูด" took it into a 📥 กล่องเก็บของ (phase 7 item 53)
# (BOX_FULL: it came to a box at its limit in the run, "ได้ผลครบ" of phase 7 item 190, so it waits in front
# of that box: owner 22 Nov 2026 "ของที่มาถึงทีหลังคาไว้หน้ากล่อง ไม่หาย")
STOPPED: dict[str, Any] = {"$in": ["OUT_OF_RANGE", "VALVE_CLOSED", "BOX_FULL"]}
# SENT_IN: "ดูด" / "ก๊อปปี้" sent it out of a 📥 กล่องเก็บของ along its pipe to a box (owner 12 Nov 2026: "ทำไมนายไม่ทำให้มัน
# ดูด/ก๊อบโดยอิงจากเส้นทางล่ะ"): it waits at that box's way in (sent_in = the box) for "▶" there, no longer kept in the store
SENT = "SENT_IN"
# passed: every pipe its box had took it (stock.take): it stays gone even when a new pipe is drawn from that box
PARKED: dict[str, Any] = {"$or": [{"sink": True}, {"drop_reason": STOPPED}, {"drop_reason": SENT}],
                          "deleted": {"$ne": True}, "sent_to": {"$exists": False}, "moved_to": {"$exists": False},
                          "passed": {"$ne": True}}


# --------------------------------------------------------------------------- 🗄 used wrong no more (phase 7 item 185)
# Team 20 Nov 2026, of the Backup boxes: "กดคืนงานแล้วงานหายบ้าง กดคืนงานไม่ได้บ้าง กดคืนงานไม่ครบบ้าง" · owner: "ไม่ให้ user
# ทำผิดพลาดอีก ทั้งตัวระบบและ uxui (เราควรออกแบบให้เหมือน usb c ที่เสียบด้านไหนก็ไม่มีทางผิดพลาด)". Nothing here keeps a piece
# "deleted but can come back": the owner has a caretaker who keeps clearing whatever is marked deleted ("ถ้านายทำแบบนั้น
# มันจะระเบิดแน่ๆ"), and no code reads a deleted piece. A mistake is stopped before it happens instead: a copy ↩ put back
# with "ลบสำเนา" goes only once its piece went on (_settle), "🗑 ลบทั้งหมด" throws away only what the screen showed
# (`seen`), a piece is counted once however many pipes it waits on (`files`), and each box keeps 🕘 who did what.

LOG_DAYS = 30  # 🕘 how long what was done at a box is kept (text and counts only: it reads the same once pieces are gone)
LOG_SHOWN = 40


def _log(f: store.FactoryDB, by: str, act: str, node: str, n: int, other: str | None = None,
         other_label: str | None = None) -> None:
    """One line of 🕘: by did act (backup · restore · delete · copy · pull · redo · clear = n lines of 🕘 · list_clear = a 🎫 gate's 📋 list of n) to n pieces at node (with the other
    box: where they went or came from). Lines older than LOG_DAYS go."""
    if not n:
        return
    t = q.now()
    f.stock_log.insert_one({"_id": q.new_id("sl"), "at": t, "by": by, "act": act, "node": node, "n": n,
                            **({"other": other, "other_label": other_label or other} if other else {})})
    f.stock_log.delete_many({"at": {"$lt": t - timedelta(days=LOG_DAYS)}})


def _log_of(f: store.FactoryDB, node: str, labels: dict[str, str]) -> list[dict[str, Any]]:
    """🕘 of one box, newest first: what was done there (here = True, other = the box it went to or came from), and
    what was put into it or taken out of it at another box (here = False, other = that box)."""
    out = []
    for d in f.stock_log.find({"$or": [{"node": node}, {"other": node}]}).sort("at", -1).limit(LOG_SHOWN):
        here = d["node"] == node
        other = (d.get("other_label") or d.get("other")) if here else labels.get(d["node"], d["node"])
        out.append({"at": d["at"].isoformat(), "by": d.get("by") or "", "act": d["act"], "n": d["n"], "here": here,
                    **({"other": other} if other else {})})
    return out


def clear_log(db: Database, name: str, node: str, by: str) -> dict[str, Any]:
    """🗑 ลบประวัติ of one box (owner 4 Dec 2026, after 🗑 ลบถาวร of the box numbers: "อันนี้ด้วยอะ"): every line its
    🕘 shows goes from the database for good, also a line shared with another box (moved from here to there: gone
    from both). One line stays, who cleared how many, so the team still sees that it was cleared (item 185)."""
    f = _factory(db, name)
    if f is None:
        return {"deleted": 0}
    n = f.stock_log.delete_many({"$or": [{"node": node}, {"other": node}]}).deleted_count
    if n:
        _log(f, by, "clear", node, n)
    return {"deleted": n}


def _kept_list_gate(db: Database, name: str, gid: str) -> tuple[store.FactoryDB, dict[str, Any]]:
    """The factory and the config of a 🎫 จองคิว gate that keeps its list (item 262), as the latest version has it."""
    f = _factory(db, name)
    v = _latest(f) if f is not None else None
    g = ((v or {}).get("compiled", {}).get("gates") or {}).get(gid) or {}
    if f is None or g.get("type") != "claim" or not (g.get("config") or {}).get("keep"):
        raise q.QueueError(404, "NOT_A_KEPT_LIST", "ไม่พบเกตจองคิวที่เก็บรายชื่อไว้ (ต้องติ๊ก 📋 เก็บรายชื่อไว้ และรันโรงงานนี้มาแล้ว)")
    return f, g["config"]


def claim_list(db: Database, name: str, gid: str) -> dict[str, Any]:
    """📋 ดูรายชื่อ of a 🎫 จองคิว gate: every item it keeps, handed out already or still free (memory.list_view)."""
    from .memory import list_view
    f, cfg = _kept_list_gate(db, name, gid)
    return list_view(f, gid, cfg)


def clear_claim_list(db: Database, name: str, gid: str, by: str) -> dict[str, Any]:
    """🗑 ล้างรายชื่อ of a 🎫 จองคิว gate: the list goes, the bucket stays · one 🕘 line of who cleared how many."""
    from .memory import clear_list
    f, _ = _kept_list_gate(db, name, gid)
    out = clear_list(f, gid)
    _log(f, by, "list_clear", gid, out["deleted"])
    return out


def _seen(db: Database, f: store.FactoryDB | None, name: str, node: str, routes: dict[str, list[dict[str, Any]]]) -> str:
    """What sits at node now, as one short stamp: the list the screen shows carries it, and "🗑 ลบทั้งหมด" sends it back.
    Anything that came or went since (another member's ↩ คืน, a run) changes it, and the delete is refused.
    f None: a factory that never ran, only what other factories sent can sit there."""
    from .factories import INBOX
    ids: list[str] = []
    if f is not None:
        ids += sorted(str(p["_id"]) for p in f.packets.find(_sitting(node), {"sink": 1, "sink_port": 1, "route": 1, "taken": 1})
                      if _visible(p, routes))
        ids += sorted(str(j["_id"]) for j in f.jobs.find({"box": node, "status": "HELD"}, {"_id": 1}))
    ids += sorted(str(d["_id"]) for d in store.central(db)[INBOX].find({"flow": name, "inbox": node, "status": "waiting"}, {"_id": 1}))
    return hashlib.sha1("\n".join(ids).encode("utf-8")).hexdigest()[:16]


def _still_there(f: store.FactoryDB, pid: str, routes: dict[str, list[dict[str, Any]]]) -> bool | None:
    """The piece is still sitting where it was put (True) · went on: a box took it, pulled into a store, sent to another
    factory (False) · thrown away, or cleared from the database (None)."""
    p = f.packets.find_one({"_id": pid}, {"deleted": 1, "sink": 1, "sink_port": 1, "route": 1, "taken": 1})
    if p is None:  # put back into a 📥 ช่องรับ (item 199): waiting · a run took it · thrown away
        from .factories import INBOX
        d = f[INBOX].find_one({"_id": pid}, {"status": 1})
        return {"waiting": True, "taken": False}.get((d or {}).get("status") or "")
    if p.get("deleted"):
        return None
    return bool(f.packets.find_one({**PARKED, "_id": pid}, {"_id": 1})) and _visible(p, routes)


def _settle(f: store.FactoryDB, routes: dict[str, list[dict[str, Any]]]) -> None:
    """A copy put back with "คืนแล้วลบสำเนา" (`drop_after` = the piece put back) goes from its backup box only once that
    piece went on. The piece thrown away (or still waiting there): the copy stays, so a piece put back and then deleted
    is never gone from both places (Part 1 บทความทั่วไป, 20 Nov 2026 09:22: put back with the box ticked, deleted 11 s
    later, nothing left anywhere)."""
    for c in f.packets.find({"drop_after": {"$exists": True}, "deleted": {"$ne": True}}, {"drop_after": 1}):
        there = _still_there(f, c["drop_after"], routes)
        if there is None:
            f.packets.update_one({"_id": c["_id"]}, {"$unset": {"drop_after": ""}, "$set": {"kept_back": True}})
        elif not there:
            f.packets.update_one({"_id": c["_id"], "deleted": {"$ne": True}},
                                 {"$set": {"deleted": True, "deleted_at": q.now()}, "$unset": {"drop_after": ""}})


def _factory(db: Database, name: str) -> store.FactoryDB | None:
    return store.for_flow(db, name, create=False)


def _latest(f: store.FactoryDB) -> dict[str, Any] | None:
    """The newest version of the factory (read only: it may be the copy queue._version keeps in memory).
    Phase 7 item 157: only its id is asked for, by the created_at index (store.ensure_factory_indexes); the whole
    version (286 kB for Part2) comes from that memory, read once. Every poll used to read and sort every version
    in full (no index fitted: a renamed factory keeps the old name on its versions, so name cannot be the filter)."""
    top = f.flow_versions.find_one({}, {"_id": 1}, sort=[("created_at", -1)])
    if top is None:
        return None
    vid = str(top["_id"])
    if store.ID_RE.match(vid) and vid.split("_")[1] == f.key:
        return q._version(f, vid)
    return f.flow_versions.find_one({"_id": top["_id"]}, {"compiled": 1})  # an id made before 10D: not kept


def _where(p: dict[str, Any], routes: dict[str, list[dict[str, Any]]]) -> tuple[str, str, list[tuple[str, str]]]:
    """(the node it sits at, its port there, [(node, port) it still has to go to])."""
    if p.get("sink"):
        sp = p.get("sink_port") or ":"
        node, port = sp.split(":", 1)
        dests = [(r["box"], r["port"]) for r in routes.get(sp, [])]
    else:
        src, dst = (p.get("route") or ":>:").split(">", 1)
        node, port = src.split(":", 1)
        dests = [tuple(dst.split(":", 1))]  # type: ignore[list-item]
    taken = set(p.get("taken") or [])
    return node, port, [(n, pt) for n, pt in dests if n not in taken]


def _visible(p: dict[str, Any], routes: dict[str, list[dict[str, Any]]]) -> bool:
    """A result (nowhere to go) stays until deleted; a piece on its way stays until every box it goes to took it."""
    if p.get("sink") and not routes.get(p.get("sink_port") or ""):
        return True
    return bool(_where(p, routes)[2])


def _shut(db: Database, flow: str, compiled: dict[str, Any], s=None) -> set[str]:
    """The valves that are closed now. Nothing goes into one, so what is behind it has nothing waiting through it:
    the count, the list and "▶" of a box all ask here (phase 8 item 276)."""
    from .gates import valves_open
    cfgs = {g: sp.get("config") or {} for g, sp in (compiled.get("gates") or {}).items() if sp.get("type") == "valve"}
    return {g for g, is_open in valves_open(db, s, flow, cfgs).items() if not is_open}


def _no_way_on(compiled: dict[str, Any], shut: set[str]) -> set[str]:
    """The closed valves, and the valves / OR gates whose every pipe leads to one: a piece put in there gets nowhere."""
    gates, routes = compiled.get("gates") or {}, compiled["routes"]
    out = set(shut)
    more = True
    while more:
        more = False
        for g, sp in gates.items():
            on = routes.get(f"{g}:out") or []
            if g not in out and sp.get("type") in PASS_GATES and on and all(r["box"] in out for r in on):
                out.add(g)
                more = True
    return out


def _open_routes(f: store.FactoryDB | None, flow: str, compiled: dict[str, Any],
                 shut: set[str] | None = None) -> dict[str, list[dict[str, Any]]]:
    """The pipes as they are now, for what is shown waiting: a pipe into a closed valve is taken off for now while
    another pipe of the same way out is open, as for a piece leaving the box in a run (queue.open_routes, owner 11 Nov
    2026: "ถ้าปิด ของจะไม่ไหลมาเส้นนี้เลย"). Owner 13 Nov 2026, 1.3 piped to 2.1 and through a closed valve into a backup
    store: "งานที่ข้ามกรุ๊ป พอกดรัน มันไม่ยอมเดรนหายไป มันยังคาอยู่ 5" (2.1 took them, the closed line kept them at 1.3).
    When every pipe is shut the piece still sits at the box (nothing lost), and the boxes behind the valve have nothing
    waiting (_shut, item 276); opening the valve shows it on its way again. shut = _shut, when the caller has asked already."""
    routes = compiled["routes"]
    if f is None:
        return routes
    if shut is None:
        shut = _shut(f, flow, compiled)
    if not shut:
        return routes
    out: dict[str, list[dict[str, Any]]] = {}
    for k, lst in routes.items():
        keep = [r for r in lst if r["box"] not in shut]
        out[k] = keep or lst
    return out


def _stores(compiled: dict[str, Any]) -> set[str]:
    """📥 กล่องเก็บของ (phase 7 item 49): what sits there leaves only by its own "ปล่อยออก", never by "▶" on a box
    after it or by "ทำต่อของที่คาอยู่"."""
    return {g for g, s in (compiled.get("gates") or {}).items() if s.get("type") == "store"}


def _back(compiled: dict[str, Any]) -> dict[str, set[str]]:
    """node → the nodes with a pipe into it."""
    back: dict[str, set[str]] = {}
    for src, lst in compiled["routes"].items():
        for r in lst:
            back.setdefault(r["box"], set()).add(src.split(":", 1)[0])
    return back


def _gates_before(compiled: dict[str, Any], box: str, stop: set[str] | None = None,
                  back: dict[str, set[str]] | None = None) -> set[str]:
    """The gates a piece passes on its way into this box (through gates only, no other box in between). Not through a
    📥 กล่องเก็บของ: what goes into one stays there (owner 12 Nov 2026, a store piped back into 1.1: what 1.1 made on its
    way into the store counted as "รอทำ" for 1.1 and 1.2, and "▶" there would only have put it into the store).
    stop = gates not passed either (closed valves; the gates that choose a way, for what is sure to reach the box).
    back = _back(compiled), made once by a caller asking for many boxes (phase 7 item 157: made again for each of
    Part2's 126 boxes it was 60 of the 72 ms of every poll of what waits)."""
    gates = compiled.get("gates") or {}
    if back is None:
        back = _back(compiled)
    seen: set[str] = set()
    todo = [box]
    while todo:
        for a in back.get(todo.pop(), ()):
            if a in gates and a not in seen and gates[a].get("type") != "store" and not (stop and a in stop):
                seen.add(a)
                todo.append(a)
    return seen


def _goes_into(compiled: dict[str, Any], stop: set[str] | None = None) -> dict[str, set[str]]:
    """node → the boxes a piece arriving there reaches with "▶" on that box (the box itself, or through gates).
    stop = not through these gates (_shut: closed valves · _deciders: only the boxes a piece is sure to reach)."""
    out: dict[str, set[str]] = {}
    back = _back(compiled)
    for b in compiled["boxes"]:
        out.setdefault(b, set()).add(b)
        for g in _gates_before(compiled, b, stop, back):
            out.setdefault(g, set()).add(b)
    # a "ส่งไปโรงงานอื่น" gate is where a piece goes on to the other factory: one waiting in front of it waits for
    # that gate (phase 7 item 112: ART001 sat at กรรมการ of บทความทั่วไป Part 1 as "ready 0", nobody could send it on)
    for g, spec in (compiled.get("gates") or {}).items():
        if spec.get("type") == "send":
            out.setdefault(g, set()).add(g)
            for a in _gates_before(compiled, g, stop, back):
                out.setdefault(a, set()).add(g)
    return out


# --------------------------------------------------------------------------- gates that choose a way
# Owner's team, 17 Nov 2026 (7.1 → 7.2 จองรหัสเหตุการณ์ → 7.3.1 new / 7.3.2 dup): a news item done at 7.1 showed
# "รอทำ 1 ชิ้น" at both 7.3.1 and 7.3.2, as if it had been sent both ways. Which way it goes is known only once 7.2
# has looked: until then it counts once, at 7.2 ("รอตรวจทะเบียน"); after, at the box of the way chosen. "▶" on a box
# behind 7.2 still takes it (through 7.2, which chooses then): `checks` at that box says how many may come.

DECIDE = ("memory", "filter", "claim", "switch")  # 🛢 ถังจำ (new / dup) · IF (pass / fail) · 🎫 จองคิว (got / none) · ⑂ แยกทาง


def claim_none_why(data: Any) -> str | None:
    """Why a piece left a 🎫 จองคิว by "หมดคิว", in words, from the note the gate put on it (memory.claim); None for
    any other piece. คุณTop, 29 Nov 2026 (เฝ้า 1: the news list sat in 1.5 พักงาน and "มันไม่ยอมบอกเหตุผล"): the
    window of a box's pieces and 📍 ชิ้นงานอยู่ที่ไหน show it."""
    note = data.get("จองคิว") if isinstance(data, dict) else None
    if not isinstance(note, dict) or "ได้ตัวที่" in note or not isinstance(note.get("เหตุ"), str):
        return None
    total, taken = note.get("ทั้งหมด"), note.get("มีคนหยิบไปแล้ว")
    counts = f" (หยิบไปแล้ว {taken:,} จาก {total:,} ตัว)" if isinstance(total, int) and isinstance(taken, int) and total else ""
    return f"หมดคิว: {note['เหตุ']}{counts}"


def _deciders(compiled: dict[str, Any]) -> set[str]:
    return {g for g, sp in (compiled.get("gates") or {}).items() if sp.get("type") in DECIDE}


def _checks_into(compiled: dict[str, Any], deciders: set[str], shut: set[str]) -> dict[str, set[str]]:
    """node → the gates choosing a way that a piece arriving there meets first (no box in between), not through the
    closed valves (shut)."""
    out: dict[str, set[str]] = {}
    back = _back(compiled)
    for d in deciders:
        out.setdefault(d, set()).add(d)
        for g in _gates_before(compiled, d, deciders | shut, back):
            out.setdefault(g, set()).add(d)
    return out


_ways: dict[tuple[str, frozenset[str]], tuple[Any, ...]] = {}  # (version, closed valves) → where its pipes lead


def _ways_of(vid: str | None, compiled: dict[str, Any], shut: set[str]) -> tuple[Any, ...]:
    """(into, sure, checks, stores) for summary: worked out once per version of the flow and set of closed valves
    (phase 8 item 278: 70 of the 80 ms of every look at what waits). vid None = a flow not published yet, not kept.
    Read only."""
    key = (vid, frozenset(shut)) if vid else None
    hit = _ways.get(key) if key else None
    if hit is None:
        into = _goes_into(compiled, shut)
        decide = _deciders(compiled)
        hit = (into, _goes_into(compiled, decide | shut) if decide else into, _checks_into(compiled, decide, shut), _stores(compiled))
        if key:
            if len(_ways) > 200:
                _ways.clear()
            _ways[key] = hit
    return hit


def waiting_n(b: dict[str, Any]) -> int:
    """What "▶" on this node would take: ready, or waiting for a check before it (counted at that gate)."""
    return int(b.get("ready", 0)) + int(b.get("check", 0)) + sum((b.get("checks") or {}).values())


def _ends(compiled: dict[str, Any], into: dict[str, set[str]], d: str) -> set[str]:
    """Where a piece headed for d ends up, to show: the boxes behind it, and the 📥 กล่องเก็บของ behind it (a valve in
    front of a store shows the store, not the valve)."""
    gates = compiled.get("gates") or {}
    if (gates.get(d) or {}).get("type") == "store":
        return {d}
    out = set(into.get(d) or ())
    if d in gates:
        out |= set(store_paths(compiled, d))
    return out or {d}


# --------------------------------------------------------------------------- AND gates: a story goes in whole
# Owner's team, 17 Nov 2026 (โรงงานทดลอง, ▶ on "จับคู่ต้นฉบับและภาพของเรื่องเดียวกัน", 1 ชิ้น × 1 รอบ): the news and
# its picture waited in front of the AND gate, the run took the picture alone (1 piece) and made no job, the news
# stayed outside. What waits for an AND gate is one story (its trace): taken together, counted once.

def _together_box(compiled: dict[str, Any], box: str) -> bool:
    """A box whose ways in all come from one AND gate with a way out per way in (split): the flow gives it its pieces
    in ONE job, one per port (queue.send_together)."""
    spec = compiled["boxes"].get(box) or {}
    if len(spec.get("inputs") or []) < 2:
        return False
    srcs = {k.split(":", 1)[0] for k, lst in compiled["routes"].items() if any(r["box"] == box for r in lst)}
    if len(srcs) != 1:
        return False
    g = (compiled.get("gates") or {}).get(next(iter(srcs))) or {}
    return g.get("type") == "and" and bool(g.get("split"))


def _to_and(compiled: dict[str, Any], d: str, port: str, shut: set[str]) -> tuple[str, str] | None:
    """The AND gate (and its way in) a piece headed for d:port lands at: d itself, or through valves / OR gates with
    one pipe on. None: not into an AND gate, or a closed valve (shut) is on the way."""
    gates = compiled.get("gates") or {}
    seen: set[str] = set()
    while d in gates and d not in seen:
        seen.add(d)
        t = gates[d].get("type")
        if t == "and":
            return d, port
        if t not in PASS_GATES or d in shut:
            return None
        nxt = compiled["routes"].get(f"{d}:out") or []
        if len(nxt) != 1:
            return None
        d, port = nxt[0]["box"], nxt[0]["port"]
    return None


def _stranded(f: store.FactoryDB, s, gids: set[str], traces: set[str] | None = None,
              but: str | None = None) -> list[dict[str, Any]]:
    """Legs an AND gate holds for a stopped run (held or cancelled): that run waits for the other leg, which waits
    outside it (the case above: the picture went into the gate of a run that was then stopped, "รันต่อ" had no job to
    wake). A new run taking the story takes them along. but = the run taking them."""
    if not gids:
        return []
    cond: dict[str, Any] = {"gate": {"$in": sorted(gids)}, "kind": {"$in": ["and_pair", "and_all"]}}
    if traces is not None:
        cond["trace"] = {"$in": sorted(traces)}
    docs = [d for d in f.gate_held.find(cond, session=s).limit(5000) if d.get("run_id") and d["run_id"] != but]
    if not docs:
        return []
    stopped = {r["_id"] for r in f.runs.find({"_id": {"$in": sorted({d["run_id"] for d in docs})},
                                              "$or": [{"held": True}, {"cancelled": True}]}, {"_id": 1}, session=s)}
    return [d for d in docs if d["run_id"] in stopped]


def _legs_text(compiled: dict[str, Any], gid: str, ports: list[str]) -> str:
    names = {p["id"]: p["name"] for p in compiled["gates"][gid].get("inputs") or []}
    return " · ".join(f'"{names.get(p, p)}"' for p in ports)


def _count_stories(f: store.FactoryDB | None, compiled: dict[str, Any], routes: dict[str, list[dict[str, Any]]],
                   by_sink: set[str], by_route: set[str], shut: set[str], spread: Callable[[str, int, str], None]) -> None:
    """For the canvas: what waits for an AND gate counts one per story at the boxes after it ("ready"), a story
    that still misses a leg counts as "short" there (not ready: "▶" would not take it). The pieces a whole story
    has beyond its first go there as "together": the box shows how many pieces its ready ones are (owner 1 Dec
    2026, 5.2 ทำรีพอท of เฝ้า 4: "มันโชวว่า รอ 2 ชิ้น แต่พอคลิ๊กเข้าไปดูจริงๆมันมี 3 อัน", two pieces of one news
    from two runs were one report)."""
    if f is None:
        return
    legs: dict[tuple[str, str], set[str]] = {}
    pieces: dict[tuple[str, str], set[str]] = {}
    if by_sink or by_route:
        cond = {"$and": [PARKED, {"$or": [{"sink": True, "sink_port": {"$in": sorted(by_sink)}},
                                          {"route": {"$in": sorted(by_route)}}]}]}
        for p in f.packets.find(cond, {"trace": 1, "sink": 1, "sink_port": 1, "route": 1, "taken": 1, "sent_in": 1}).limit(50_000):
            if p.get("sent_in") or not _visible(p, routes):
                continue
            for d, port in _where(p, routes)[2]:
                hit = _to_and(compiled, d, port, shut)
                if hit:
                    legs.setdefault((hit[0], p["trace"]), set()).add(hit[1])
                    pieces.setdefault((hit[0], p["trace"]), set()).add(p["_id"])
    ands = {g for g, sp in (compiled.get("gates") or {}).items() if sp.get("type") == "and"}
    for doc in _stranded(f, None, ands):
        for port, ids in (doc.get("ports") or {}).items():
            if ids:
                legs.setdefault((doc["gate"], doc["trace"]), set()).add(port)
                pieces.setdefault((doc["gate"], doc["trace"]), set()).update(ids)
    from .gates import legs_needed
    need = {g: set(legs_needed(compiled, g)) for g in ands}
    for key, got in legs.items():
        whole = need.get(key[0], set()) <= got
        spread(key[0], 1, "ready" if whole else "short")
        if whole and len(pieces.get(key, ())) > 1:
            spread(key[0], len(pieces[key]) - 1, "together")


# --------------------------------------------------------------------------- what the canvas shows

def summary(db: Database, name: str, saved: Callable[[], dict[str, Any] | None] | None = None,
            drawn: dict[str, Any] | None = None) -> dict[str, Any]:
    """Per node: here = pieces sitting there (finished, or results) · held = pieces of stopped runs waiting
    for it · ready = what "▶" on that box would work on now. saved = the flow as saved, for a factory that never
    ran yet (no version of its own) while other factories already sent it pieces.
    drawn = the flow as drawn now, not yet published: counted with its pipes, as the run about to start will take
    them (owner 12 Nov 2026: "ฉันรัน 1.2 แล้ว งานยังคา 1.1 อยู่เลย", 1.1 had been re-piped to 1.2 since the last
    publish, so the run window saw nothing waiting for 1.2 and put a blank piece in instead)."""
    from .factories import INBOX
    f = _factory(db, name)
    v = _latest(f) if f is not None else None
    if drawn is not None:
        compiled = drawn
    elif v is not None:
        compiled = v["compiled"]
    else:
        if saved is None or not store.central(db)[INBOX].find_one({"flow": name, "status": "waiting"}, {"_id": 1}):
            return {"boxes": {}}
        from .compile import compile_flow
        doc = saved()
        if not doc:
            return {"boxes": {}}
        compiled = compile_flow(doc)
    # คุณTop 15 Dec 2026 (เฝ้า 4, item 276): "ถ้าปิดวาว์ลไว้มันไม่ควรขึ้นงานพร้อมทำนะ": nothing is ready through a closed valve
    shut = _shut(f if f is not None else db, name, compiled)
    routes = _open_routes(f, name, compiled, shut)
    into, sure, checks, stores = _ways_of(str(v["_id"]) if v is not None and drawn is None else None, compiled, shut)
    boxes: dict[str, dict[str, Any]] = {}

    def add(node: str, key: str, n: int) -> None:
        b = boxes.setdefault(node, {"here": 0, "held": 0, "ready": 0})
        b[key] = b.get(key, 0) + n

    def spread(d: str, n: int, key: str = "ready") -> None:
        """n pieces headed for d: ready at the boxes they are sure to reach; waiting at a gate that chooses the way
        ("check" there, counted once), the boxes behind it get `checks` {gate: n} ("▶" there takes them through it)."""
        to = sure.get(d, set())
        for b in to:
            add(b, key, n)
        if key != "ready":
            return
        for g in checks.get(d, ()):
            add(g, "check", n)
            for b in into.get(g, set()) - to:
                c = boxes.setdefault(b, {"here": 0, "held": 0, "ready": 0}).setdefault("checks", {})
                c[g] = c.get(g, 0) + n

    if f is not None and drawn is None:
        _settle(f, routes)
    # one piece is counted once at the box it sits at, however many pipes it waits on (item 185, Big 20 Nov 2026:
    # "งานมันมี 7งาน แต่มันแบ๊คอัพไปได้แค่ 4งาน": 4 pieces, 3 of them on 2 pipes) · "here" stays one per pipe copy
    group = {"sink": "$sink", "sink_port": "$sink_port", "route": "$route", "taken": "$taken", "sent_in": "$sent_in",
             "story": "$trace", "job": "$origin.job", "oport": "$origin.port", "files": "$items.sha256"}
    files: dict[str, set[tuple[Any, ...]]] = {}
    by_sink: set[str] = set()
    by_route: set[str] = set()
    for row in (f.packets.aggregate([{"$match": PARKED}, {"$group": {"_id": group, "n": {"$sum": 1}}}]) if f is not None else []):
        key = row["_id"]
        p = {k: v for k, v in key.items() if v is not None and k in ("sink", "sink_port", "route", "taken", "sent_in")}
        if not _visible(p, routes):
            continue
        node, port, pending = _where(p, routes)
        if p.get("sent_in"):  # sent out of a store to one box: it waits for that box only
            if any(p["sent_in"] in into.get(d, ()) for d, _ in pending):  # (none: its valve was closed since)
                add(p["sent_in"], "ready", row["n"])
            continue
        add(node, "here", row["n"])
        before = len(files.setdefault(node, set()))
        files[node].add((port, key.get("story"), key.get("job"), key.get("oport"), tuple(key.get("files") or ())))
        # two pieces of one story and one job at one way out (rare: the same job wrote it twice) stay two
        if row["n"] > 1 and len(files[node]) > before:
            files[node].update((port, key.get("story"), key.get("job"), key.get("oport"), tuple(key.get("files") or ()), i)
                               for i in range(1, row["n"]))
        if node in stores:
            if pending:  # a pipe leaves it: "ปล่อยออก" can send these on
                add(node, "release", row["n"])
            continue
        for d, port in pending:
            if _to_and(compiled, d, port, shut):  # one story, counted once below
                (by_sink if p.get("sink") else by_route).add(p.get("sink_port") if p.get("sink") else p.get("route"))
                continue
            spread(d, row["n"])
    _count_stories(f, compiled, routes, by_sink, by_route, shut, spread)
    for row in (f.jobs.aggregate([{"$match": {"status": "HELD"}}, {"$group": {"_id": "$box", "n": {"$sum": 1}}}]) if f is not None else []):
        add(row["_id"], "held", row["n"])
        add(row["_id"], "ready", row["n"])
    # pieces other factories sent, waiting in an inbox: they wait for the boxes after it (10F)
    for row in store.central(db)[INBOX].aggregate([{"$match": {"flow": name, "status": "waiting"}}, {"$group": {"_id": "$inbox", "n": {"$sum": 1}}}]):
        add(row["_id"], "here", row["n"])
        spread(row["_id"], row["n"])
        files.setdefault(row["_id"], set()).update(("inbox", row["_id"], i) for i in range(row["n"]))
    if f is not None and drawn is None:
        from .cabinet import shown
        for gid, info in shown(db, f, compiled).items():  # 🗂 ตู้เอกสาร (item 256): its queue by topic
            boxes.setdefault(gid, {"here": 0, "held": 0, "ready": 0})["cabinet"] = info
    if f is not None:
        # 📋 a 🎫 จองคิว gate that keeps its list (item 262): how many it has, how many are still free, since when
        from .memory import kept_list
        for gid, g in (compiled.get("gates") or {}).items():
            if g.get("type") == "claim" and (g.get("config") or {}).get("keep"):
                info = kept_list(f, gid, g.get("config") or {})
                if info:
                    boxes.setdefault(gid, {"here": 0, "held": 0, "ready": 0})["list"] = info
    for node, b in boxes.items():
        b["files"] = len(files.get(node, ()))
        if b.get("together"):  # ready counts stories at an AND gate: these are the pieces they are (_count_stories)
            b["ready_pieces"] = b["ready"] + b.pop("together")
    return {"boxes": boxes}


# --------------------------------------------------------------------------- what other factories sent (10F)
# Owner 19 Nov 2026, a 📥 ช่องรับ "รับจาก 04 ให้คะแนน · ส่งต่อ" of Part 3: "มันขึ้นว่ามีงานคา 1ชิ้น แต่พอกดดูงาน มันไม่มีงาน".
# summary counts what waits in an inbox (at the inbox, and for the boxes after it), so the lists show it too, and
# delete / reorder take it like any other piece. It is not a packet of the factory: it sits in the central
# factory_inbox until a run takes it (factories._deliver).

def _sent(db: Database, name: str, gids: list[str], newest: bool) -> list[dict[str, Any]]:
    """What waits in these 📥 ช่องรับ of the factory: sent by another factory, or imported by hand."""
    from .factories import INBOX
    if not gids:
        return []
    return list(store.central(db)[INBOX].find({"flow": name, "inbox": {"$in": gids}, "status": "waiting"})
                .sort("at", -1 if newest else 1).limit(MAX_LIST))


def _folder(data: Any) -> dict[str, str]:
    """the folder a piece's files go in (data.folder: เฝ้า 3 sends the news number, {"folder": "12860144"}), so the screen
    can tell pieces apart (owner 3 Dec 2026: what ↩ คืนที่เดิม put back must be seen to be "ข่าวเดิม" in 🎯 โหมดโฟกัส)"""
    v = data.get("folder") if isinstance(data, dict) else None
    return {"folder": v} if isinstance(v, str) and v else {}


def _put_back(doc: dict[str, Any], labels: dict[str, str], at: str | None) -> dict[str, Any]:
    """a piece ↩ put back from a backup box: from which, when, by whom (item 185: it looked just like the piece deleted
    a moment before, and was deleted again)"""
    r = doc.get("restored")
    if not isinstance(r, dict):
        return {}
    return {"restored": {"from": labels.get(r.get("backup") or "", r.get("label") or ""), "by": r.get("by") or "", "at": at}}


def _sent_pieces(db: Database, docs: list[dict[str, Any]], kind: str, to: Callable[[str], list[str]],
                 gate: Callable[[str], str] | None = None, labels: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """docs as the stock window shows a piece. sender = which factory and which send gate (or "นำเข้าเอง");
    gate = the inbox's label, for "มาจาก" in the list of what waits for a box after it · labels: the factory's names,
    for the backup box a piece was put back from (none: the name it had then)."""
    mids = list({d["member"] for d in docs if d.get("member")})
    names = {m["_id"]: m.get("name") or "" for m in store.central(db).members.find({"_id": {"$in": mids}}, {"name": 1})} if mids else {}
    out = []
    for d in docs:
        fr = d.get("from") or {}
        who = fr.get("by") or names.get(d.get("member") or "")
        sender = (fr.get("label") or "นำเข้าเอง") if fr.get("imported") else " · ".join(x for x in (fr.get("flow"), fr.get("label")) if x)
        at = d["at"].isoformat() if d.get("at") else None
        out.append({"id": d["_id"], "kind": kind, "run_id": fr.get("run") or "", "trace": "", "items": d.get("items") or [],
                    "data": d.get("data"), "metrics": None, "score": None, "out_port": None, "to": to(d["inbox"]),
                    "input_items": [], "from": gate(d["inbox"]) if gate else None, "sender": sender or None,
                    "at": at, **({"by": who} if who else {}), **_folder(d.get("data")), **_put_back(d, labels or {}, at)})
    return out


MAX_READ = 2000  # 🔗 ลิงก์อ่าน: pieces of one store shown at a time (newest first)


def kept_at(f: store.FactoryDB, gate: str) -> list[dict[str, Any]] | None:
    """What sits in one 📥 กล่องเก็บของ now, newest first, files only: [{id, at, items}] (🔗 ลิงก์อ่าน, phase 7 item
    237: a piece that comes in shows at once, one deleted or let out is gone). None = no such store in the newest
    version of the factory."""
    v = _latest(f)
    if v is None or gate not in _stores(v["compiled"]):
        return None
    routes = _open_routes(f, f.flow, v["compiled"])
    out: list[dict[str, Any]] = []
    for p in f.packets.find({**PARKED, "sink": True, "sink_port": f"{gate}:out"}).sort("created_at", -1):
        if _visible(p, routes):
            out.append({"id": p["_id"], "at": p.get("created_at"),
                        "items": [{"name": it["name"], "sha256": it["sha256"], "size": it.get("size")}
                                  for it in p.get("items") or [] if not it["name"].endswith(".values.json")]})
            if len(out) >= MAX_READ:
                break
    return out


def pieces(db: Database, name: str, node: str) -> dict[str, Any]:
    """Everything sitting at one box, newest first, as the run results show a piece (files, time, tokens, score).
    At a 📥 ช่องรับ: what other factories sent, waiting there (kind "inbox")."""
    f = _factory(db, name)
    v = _latest(f) if f is not None else None
    if f is None or v is None:
        # a factory that never ran yet can already have pieces other factories sent (summary counts them)
        from .factories import INBOX
        sent = _sent_pieces(db, _sent(db, name, [node], newest=True), "inbox", lambda _: [])
        n = store.central(db)[INBOX].count_documents({"flow": name, "inbox": node, "status": "waiting"})
        return {"pieces": sent, "more": max(0, n - len(sent)), "seen": _seen(db, f if v is not None else None, name, node, {}),
                "log": []}
    compiled = v["compiled"]
    routes = _open_routes(f, name, compiled)
    labels = {**{b: s["label"] for b, s in compiled["boxes"].items()},
              **{g: s.get("label") or g for g, s in (compiled.get("gates") or {}).items()}}
    at = f"^{re.escape(node)}:"
    pkts = [p for p in f.packets.find({**PARKED, "$or": [{"sink": True, "sink_port": {"$regex": at}},
                                                          {"drop_reason": STOPPED, "route": {"$regex": at}}]})
            .sort("created_at", -1).limit(MAX_LIST * 2) if _visible(p, routes)][:MAX_LIST]
    held = list(f.jobs.find({"box": node, "status": "HELD"}).sort("created_at", -1).limit(MAX_LIST))
    job_ids = list({(p.get("origin") or {}).get("job") for p in pkts} - {None})
    jobs = {j["_id"]: j for j in f.jobs.find({"_id": {"$in": job_ids}}, {"metrics": 1, "score": 1, "sources": 1, "inputs": 1})}
    in_ids = [i for j in [*jobs.values(), *held] for ids in (j.get("inputs") or {}).values() for i in ids]
    items = {p["_id"]: p.get("items") or [] for p in f.packets.find({"_id": {"$in": in_ids}}, {"items": 1})}
    got = lambda j: [it for ids in (j.get("inputs") or {}).values() for i in ids for it in items.get(i, [])]  # noqa: E731
    runs = {r["_id"]: r for r in f.runs.find({"_id": {"$in": list({p.get("run_id") or p.get("from_run") for p in pkts} | {j["run_id"] for j in held})}},
                                             {"by": 1, "member": 1, "admin": 1})}
    spec = compiled["boxes"].get(node) or (compiled.get("gates") or {}).get(node) or {}
    out_name = {o["id"]: o["name"] for o in spec.get("outputs") or []}
    into = _goes_into(compiled)  # for "รอไป …": where the pipes lead, also through a valve closed for now
    checks = _checks_into(compiled, _deciders(compiled), set())
    kept = node in _stores(compiled)  # 📥 กล่องเก็บของ: kept, whether or not a pipe leaves it
    bk = node in _backups(compiled)  # 🗄 กล่อง Backup (item 163): copies, each remembering where it sat

    def home(p: dict[str, Any]) -> dict[str, Any]:
        """a copy in a backup box: the place it was copied from, for "↩ คืนที่เดิม" (none: that place is gone)"""
        h = p.get("home") or {}
        n = compiled["boxes"].get(h.get("node") or "") or (compiled.get("gates") or {}).get(h.get("node") or "")
        names = {x["id"]: x["name"] for x in (n or {}).get("outputs") or []}
        return ({"home": {"node": h["node"], "label": n.get("label") or h["node"], "port": names[h["port"]]}}
                if n and h.get("port") in names else {})

    def who(run_id: str | None) -> str | None:
        r = runs.get(run_id) or {}
        return (r.get("by") or "สมาชิก") if r.get("member") or r.get("admin") else None

    held_ways = redo_choices(f, compiled, pkts) if kept else {}

    def again(p: dict[str, Any]) -> dict[str, Any]:
        """a failed piece kept in a store (item 173): the box "↻ ทำใหม่" sends it back to, or why it cannot · a piece
        held on purpose (item 196): the boxes it may go back to, for the owner to pick (nothing said when there is none:
        most pieces in a store are kept, not waiting to be done again)"""
        fl = _failed(p)
        if not fl:
            w = held_ways.get(p["_id"]) or {}
            return {"redo": {"choices": [{"box": b, "label": labels.get(b, b)} for b in w["choices"]],
                             "suggest": w["suggest"]}} if w.get("choices") else {}
        box, why = redo_target(compiled, jobs.get(fl["job"]), fl)
        return {"redo": {"box": box, "label": labels.get(box, box)}} if box else {"redo": {"why": why}}

    gates = compiled.get("gates") or {}
    backups = _backups(compiled)
    # item 185: which backup boxes keep a copy of each piece sitting here (shown before 🗑, so nobody throws away the
    # only one without being told) · in a backup box: whether ↩ คืน would put each copy back now, and why not
    copies: dict[str, set[str]] = {}
    if not bk and backups:
        for c in f.packets.find({**PARKED, "sink": True, "sink_port": {"$in": [f"{b}:out" for b in backups]}},
                                {"home": 1, "origin": 1, "trace": 1, "copied_trace": 1, "items": 1, "data": 1, "sink_port": 1}):
            k = _home_story(c)
            if k:
                copies.setdefault(k, set()).add(labels.get(c["sink_port"][:-4], c["sink_port"][:-4]))
    sitting_at: dict[str, dict[str, list[dict[str, Any]]]] = {}
    waiting_in: dict[str, set[str]] = {}  # a 📥 ช่องรับ → the stories waiting there (item 199)

    def state(p: dict[str, Any]) -> dict[str, Any]:
        """a copy in a backup box: ready (↩ puts it back) · there (its piece still sits at home: not put back twice,
        with the boxes it still waits for) · gone (that place is no longer in the flow) · leaving (put back with
        "ลบสำเนา": it goes once that piece went on) · kept_back: put back, that piece thrown away, so it stayed"""
        h = p.get("home") or {}
        if p.get("drop_after"):
            return {"state": "leaving"}
        spec_h = compiled["boxes"].get(h.get("node") or "") or gates.get(h.get("node") or "") or {}
        if not spec_h or h.get("port") not in {x["id"] for x in spec_h.get("outputs") or []}:
            return {"state": "gone"}
        if h.get("inbox"):  # item 199: its piece still waits in the 📥 ช่องรับ
            if h["node"] not in waiting_in:
                waiting_in[h["node"]] = {_story(_inbox_piece(d), h["node"], "out") for d in _waiting_in(f, h["node"])}
            extra = {"kept_back": True} if p.get("kept_back") else {}
            if (_home_story(p) or "") in waiting_in[h["node"]]:
                return {"state": "there", "waits_for": sorted({labels.get(b, b) for b in _ends(compiled, into, h["node"])} - {h["node"]}), **extra}
            return {"state": "ready", **extra}
        if h["node"] not in sitting_at:
            at_home: dict[str, list[dict[str, Any]]] = {}
            for x in f.packets.find(_sitting(h["node"])):
                if _visible(x, routes):
                    at_home.setdefault(_story(x, *_where(x, routes)[:2]), []).append(x)
            sitting_at[h["node"]] = at_home
        same = sitting_at[h["node"]].get(_home_story(p) or "")
        extra = {"kept_back": True} if p.get("kept_back") else {}
        if same:
            wait = sorted({labels.get(b, b) for x in same for d, _ in _where(x, routes)[2] for b in _ends(compiled, into, d)})
            return {"state": "there", "waits_for": wait, **extra}
        return {"state": "ready", **extra}

    out: list[dict[str, Any]] = []
    rows: dict[str, dict[str, Any]] = {}  # one row per piece: its copies for each pipe go with it (item 185)
    for p in pkts:
        j = jobs.get((p.get("origin") or {}).get("job")) or {}
        at_, port, pending = _where(p, routes)
        key = p["_id"] if bk else _one_piece(p, at_, port)
        to = {labels.get(b, b) for d, _ in pending for b in (checks.get(d) or _ends(compiled, into, d))}
        if key in rows:
            row = rows[key]
            row["ids"].append(p["_id"])
            row["to"] = sorted(set(row["to"]) | to)
            row["ways"] += 1
            if pending and row["kind"] == "result":
                row["kind"] = "on"
            continue
        values = (p.get("data") or {}).get("values") if isinstance(p.get("data"), dict) else None
        own = values.get("score") if isinstance(values, dict) else None
        out.append({"id": p["_id"], "ids": [p["_id"]], "ways": 1, "kind": "backup" if bk else "kept" if kept else "on" if pending else "result", "run_id": p["run_id"], "trace": p["trace"],
                    "items": p.get("items") or [], "data": p.get("data"), "metrics": j.get("metrics"),
                    "score": p.get("score", own if isinstance(own, (int, float)) and not isinstance(own, bool) else None),
                    # the boxes it goes to (through the gates in between): where "▶" takes it
                    "out_port": None if kept or bk else out_name.get(port, port),
                    # (a gate that chooses the way first: that gate, the way is not known yet)
                    "to": sorted(to),
                    "input_items": got(j), "at": p["created_at"].isoformat() if p.get("created_at") else None,
                    # 🧭 ดูเส้นทาง (item 200) is asked through a run: a copy kept here has none, the one it came from
                    "path_run": p.get("run_id") or p.get("from_run"),
                    **({"by": who(p.get("run_id") or p.get("from_run"))} if who(p.get("run_id") or p.get("from_run")) else {}),
                    **({"copy": True} if p.get("copied_from") or p.get("moved_from") else {}),
                    **({"copy_of": p["copied_trace"]} if p.get("copied_trace") else {}),
                    **({"why": claim_none_why(p.get("data"))} if claim_none_why(p.get("data")) else {}),
                    **(home(p) if bk else {}), **(state(p) if bk else {}), **(again(p) if kept else {}),
                    **({} if bk else {"backed_up": sorted(copies.get(_story(p, at_, port), ()))}), **_folder(p.get("data")),
                    **_put_back(p, labels, p["created_at"].isoformat() if p.get("created_at") else None)})
        rows[key] = out[-1]
    for j in held:
        ins = got(j)
        out.append({"id": j["_id"], "kind": "held", "run_id": j["run_id"], "trace": j["trace"], "items": ins, "data": None,
                    "metrics": None, "score": None, "out_port": None, "to": [], "input_items": ins,
                    "at": j["created_at"].isoformat() if j.get("created_at") else None,
                    **({"by": who(j["run_id"])} if who(j["run_id"]) else {})})
    if ((compiled.get("gates") or {}).get(node) or {}).get("type") == "receive":
        docs = _sent(db, name, [node], newest=True)
        sent = _sent_pieces(db, docs, "inbox", lambda g: sorted({labels.get(b, b) for b in _ends(compiled, into, g)} - {g}),
                            labels=labels)
        for d, x in zip(docs, sent):  # item 199: which backup boxes keep a copy of it
            x["backed_up"] = sorted(copies.get(_story(_inbox_piece(d), node, "out"), ()))
        out += sent
    out.sort(key=lambda x: x["at"] or "", reverse=True)
    total = summary(db, name)["boxes"].get(node, {})
    return {"pieces": out, "more": max(0, total.get("files", 0) + total.get("held", 0) - len(out)),
            "seen": _seen(db, f, name, node, routes), "log": _log_of(f, node, labels)}


def waiting(db: Database, name: str, node: str) -> dict[str, Any]:
    """What waits for one box ("▶ ทำต่อ n ชิ้น"), to look at before running it (owner 10 Nov 2026: "งานเสีย มันลงมา
    กล่องเสีย ฉันอยากดูว่ามันเสียเพราะอะไร แต่กดดูไม่ได้เพราะถ้ากดที่ตัวผลงาน มันจะรันโรงงานทันทีเลย"): the pieces a box
    before it finished (with which box and which way out they came), a stopped run's work for it, in the order they
    are worked on (phase 7 item 104: top first; ↑↓ there changes it, `reorder`)."""
    f = _factory(db, name)
    v = _latest(f) if f is not None else None
    if f is None or v is None:
        return {"pieces": [], "more": 0}
    compiled = v["compiled"]
    shut = _shut(f, name, compiled)
    routes = _open_routes(f, name, compiled, shut)
    into = _goes_into(compiled, shut)  # the same pieces summary counts as ready: none through a closed valve
    checks = _checks_into(compiled, _deciders(compiled), shut)
    stores = _stores(compiled)
    labels = {**{b: s["label"] for b, s in compiled["boxes"].items()},
              **{g: s.get("label") or g for g, s in (compiled.get("gates") or {}).items()}}
    # in the order they are worked on, top first (phase 7 item 104): moved with ↑↓, else oldest first
    found: list[tuple[float, str, dict[str, Any]]] = []
    for p in f.packets.find(PARKED).sort("created_at", 1).limit(MAX_LIST * 40):
        if not _visible(p, routes):
            continue
        at, port, pending = _where(p, routes)
        if p.get("sent_in"):
            if p["sent_in"] != node or not any(node in into.get(d, ()) for d, _ in pending):
                continue
        elif at in stores or not any(node in (into.get(d) or {d}) or node in checks.get(d, ()) for d, _ in pending):
            continue
        found.append((order_key(p), "pk", p))
    for j in f.jobs.find({"box": node, "status": "HELD"}).sort("created_at", 1).limit(MAX_LIST * 4):
        found.append((order_key(j), "held", j))
    # what other factories sent to an inbox in front of this box (take: the inboxes going into it)
    inboxes = [g for g, sp in (compiled.get("gates") or {}).items()
               if sp.get("type") == "receive" and (node in (into.get(g) or ()) or node in checks.get(g, ()))]
    for d in _sent(db, name, inboxes, newest=False):
        found.append((order_key(d, "at"), "ib", d))
    found.sort(key=lambda x: (x[0], x[1] != "pk"))
    found = found[:MAX_LIST]
    job_ids = list({(p.get("origin") or {}).get("job") for _, k, p in found if k == "pk"} - {None})
    jobs = {j["_id"]: j for j in f.jobs.find({"_id": {"$in": job_ids}}, {"metrics": 1, "error": 1})}
    out: list[dict[str, Any]] = []
    sent = {x["id"]: x for x in _sent_pieces(db, [p for _, k, p in found if k == "ib"], "waiting",
                                              lambda _: [labels.get(node, node)], lambda g: labels.get(g, g), labels)}
    for _, k, p in found:
        if k == "ib":
            out.append(sent[p["_id"]])
            continue
        if k == "held":
            ids = [i for ids in (p.get("inputs") or {}).values() for i in ids]
            items = [it for pk in f.packets.find({"_id": {"$in": ids}}, {"items": 1}) for it in pk.get("items") or []]
            out.append({"id": p["_id"], "kind": "held", "run_id": p["run_id"], "trace": p["trace"], "items": items, "data": None,
                        "metrics": None, "score": None, "out_port": None, "to": [], "input_items": items, "from": None,
                        "at": p["created_at"].isoformat() if p.get("created_at") else None})
            continue
        at, port, _ = _where(p, routes)
        spec = compiled["boxes"].get(at) or (compiled.get("gates") or {}).get(at) or {}
        out_name = {o["id"]: o["name"] for o in spec.get("outputs") or []}
        j = jobs.get((p.get("origin") or {}).get("job")) or {}
        made = p["created_at"].isoformat() if p.get("created_at") else None
        out.append({"id": p["_id"], "kind": "waiting", "run_id": p["run_id"], "trace": p["trace"],
                    "items": p.get("items") or [], "data": p.get("data"), "metrics": j.get("metrics"), "score": p.get("score"),
                    "out_port": out_name.get(port, port), "to": [labels.get(node, node)], "input_items": [],
                    "from": labels.get(at, at), "at": made, **_folder(p.get("data")), **_put_back(p, labels, made)})
    total = waiting_n(summary(db, name)["boxes"].get(node, {}))
    return {"pieces": out, "more": max(0, total - len(out)), "ordered": True}


# --------------------------------------------------------------------------- delete

def delete(db: Database, name: str, *, ids: list[str] | None = None, node: str | None = None, seen: str | None = None,
           by: str) -> dict[str, Any]:
    """Throw away pieces sitting at boxes: these ids, or everything sitting at one box (exactly one of the two). The
    packet stays in the database marked deleted (the run's history keeps its shape); the job that made it no longer
    counts in the box's numbers (time · tokens · score). A held job is cancelled. What another factory sent, waiting
    in a 📥 ช่องรับ, is marked thrown away (kept, as factories.clear_waiting does), whoever's run sent it.
    node needs seen, the stamp of the list the screen showed (item 185): what came since (a piece another member ↩ put
    back 11 s later, as on 20 Nov 2026) is not thrown away with it unseen, the delete is refused (409 CHANGED)."""
    from .factories import INBOX
    if (ids is None) == (node is None):
        raise TypeError("delete: ids or node, exactly one")
    if (node is None) != (seen is None):
        raise TypeError("delete: node goes with seen (the list the screen showed), ids without")
    want = _picked(ids) if ids is not None else None
    f = _factory(db, name)
    v = _latest(f) if f is not None else None
    routes = _open_routes(f, name, v["compiled"]) if f is not None and v is not None else {}
    if node is not None and seen != _seen(db, f if v is not None else None, name, node, routes):
        label = ((v["compiled"]["boxes"].get(node) or (v["compiled"].get("gates") or {}).get(node) or {}).get("label") or node
                 if v is not None else node)
        raise q.QueueError(409, "CHANGED", f"มีงานเข้ามาหรือออกไปที่ {label} ตั้งแต่เปิดหน้าต่างนี้ · ดูรายการใหม่ก่อน แล้วค่อยกดลบทั้งหมด")
    thrown = store.central(db)[INBOX].update_many(
        {"flow": name, "status": "waiting", **({"inbox": node} if node else {"_id": {"$in": want}})},
        {"$set": {"status": "thrown", "taken_at": q.now()}}).modified_count
    if f is None or v is None:
        return {"deleted": thrown}
    fields = {"sink": 1, "sink_port": 1, "route": 1, "taken": 1, "origin": 1, "trace": 1, "items.sha256": 1}
    if node:
        at = f"^{re.escape(node)}:"
        cand = list(f.packets.find({**PARKED, "$or": [{"sink": True, "sink_port": {"$regex": at}},
                                                       {"drop_reason": STOPPED, "route": {"$regex": at}}]}, fields))
        held_q: dict[str, Any] = {"box": node, "status": "HELD"}
    else:
        cand = list(f.packets.find({**PARKED, "_id": {"$in": want}}, fields))
        held_q = {"_id": {"$in": want}, "status": "HELD"}
    pkts = [p for p in cand if _visible(p, routes)]
    made_by = list({(p.get("origin") or {}).get("job") for p in pkts} - {None})
    # counted one per piece, as the list shows it (its copies for each pipe go with it, item 185)
    per_node: dict[str, set[tuple[Any, ...]]] = {}
    for p in pkts:
        at_, port, _ = _where(p, routes)
        o = p.get("origin") or {}
        per_node.setdefault(at_, set()).add(_one_piece(p, at_, port))

    def txn(s):
        t = q.now()
        f.packets.update_many({"_id": {"$in": [p["_id"] for p in pkts]}, "deleted": {"$ne": True}},
                              {"$set": {"deleted": True, "deleted_at": t}}, session=s)
        if made_by:
            f.jobs.update_many({"_id": {"$in": made_by}}, {"$set": {"stats_off": True}}, session=s)
        return f.jobs.update_many(held_q, {"$set": {"status": "CANCELLED", "deleted": True, "lease": None, "updated_at": t}},
                                  session=s).modified_count
    held_n = q.in_txn(f, txn)
    for at_, got in per_node.items():
        _log(f, by, "delete", at_, len(got))
    if node:
        _log(f, by, "delete", node, held_n + thrown)
    return {"deleted": thrown + held_n + sum(len(x) for x in per_node.values())}


# --------------------------------------------------------------------------- taking what waits into a run

@q.sending()
def take(f: store.FactoryDB, s, run: dict[str, Any], compiled: dict[str, Any], first: str | set[str] | None,
         source: str | None = None, limit: int | None = None, pick: set[str] | None = None,
         short: list[dict[str, Any]] | None = None, before: Any = None) -> int:
    """Inside a run's start transaction: what waits goes into this run (phase 7 10E/10F "ทำต่อของที่คาอยู่").
    first = a box: what waits for that box (pieces the boxes before it finished, through the gates in between;
    the run's stopped work at that box; pieces other factories sent to an inbox in front of it).
    A set of boxes = what waits for any of them ("รันเฉพาะกรุ๊ป", phase 7 item 101).
    None = everything waiting anywhere in this factory. Whoever starts the run has its machine work on them
    ("ใครกด ก็รันที่เครื่องคนนั้น"), so pieces any team member sent are taken too. Returns how many.
    source = a 📥 กล่องเก็บของ: "ปล่อยออก", only what is kept there goes along its pipe (phase 7 item 49); what is
    kept in a store never goes otherwise.
    limit = take no more than this many, from the top of the work order (the run dialog's "พร้อมกัน × รอบ", phase 7
    item 75); the rest stay where they wait.
    pick = only these ids (a parked packet, a held job, an inbox piece), phase 7 item 104.
    before = only what started waiting by then: a run of "what waits now" taking it in bit by bit (queue._fill,
    phase 7 item 190) never takes what came after it started.
    What waits for an AND gate goes in by story, every leg together, and counts once (phase 7 item 113). With
    "▶" on a box or a group (first), a story missing a leg ("จับคู่", and "ครบทุกชิ้น" since item 249) stays where it waits; short gets
    {gate, missing: [legs], pick: the missing legs wait too, only not picked}, for the run window to say why.
    Nothing is taken for a box behind a closed valve: it stays where it waits (item 276: "▶" there took what waited in a
    📥 ช่องรับ, made no job, and the box never had it once the valve was open)."""
    from .factories import INBOX, _deliver as inbox_deliver
    from .gates import legs_needed
    routes = compiled["routes"]
    run_id = run["_id"]
    stores = _stores(compiled)
    gates = compiled.get("gates") or {}
    shut = _shut(f, run.get("name") or "", compiled, s)
    # nothing goes into a closed valve, nor into a gate that leads only there ("ปล่อยออก" checks its own way: release_store)
    blocked = shut if source is not None else _no_way_on(compiled, shut)
    if source is not None:
        targets = None
        held_q: dict[str, Any] = {"_id": None}  # no stopped work, no inboxes: only the store
    elif first is not None:
        firsts = {first} if isinstance(first, str) else set(first)
        targets = set(firsts)
        for b in firsts:
            targets |= _gates_before(compiled, b, shut)
        held_q = {"box": {"$in": sorted(firsts)}, "status": "HELD"}
    else:
        targets = None
        held_q = {"status": "HELD"}

    def copy(p: dict[str, Any], src: str) -> dict[str, Any]:
        return {"_id": q.new_id("pk"), "run_id": run_id, "trace": p["trace"], "origin": p.get("origin"),
                "items": p.get("items") or [], "data": p.get("data"), "hops": p.get("hops") or {},
                "from_stock": src, **_saved(p.get("path_saved")), "created_at": q.now()}

    n = 0
    full = lambda: limit is not None and n >= limit  # noqa: E731

    def ways(p: dict[str, Any]) -> list[tuple[str, str]]:
        """Where "▶" of this run would take this piece: [(node, port)]."""
        if not _visible(p, routes):
            return []
        at = _where(p, routes)[0]
        kept = at in stores and not p.get("sent_in")  # sent out of a store along its pipe: it waits for that box
        if (source is None) == kept:  # a store's pieces: only its own "ปล่อยออก"; it: only those
            return []
        if p.get("sent_in") and first is not None and p["sent_in"] not in firsts:
            return []  # for that box alone, even through an OR in front of several
        return [(d, port) for d, port in _where(p, routes)[2]
                if not ((targets is not None and d not in targets) or (d not in compiled["boxes"] and d not in gates) or d in blocked)]

    def deliver(p: dict[str, Any], d: str, port: str) -> bool:
        # taken by that box once: two runs started at the same moment cannot both take it
        now = f.packets.find_one_and_update({"_id": p["_id"], "taken": {"$ne": d}, "deleted": {"$ne": True}},
                                            {"$addToSet": {"taken": d}}, session=s, return_document=ReturnDocument.AFTER)
        if not now:
            return False
        pkt = copy(p, p["_id"])
        f.packets.insert_one(pkt, session=s)
        q._deliver(f, s, run, compiled, pkt, d, port)
        if p.get("sink") and not _where(now, routes)[2]:
            # every pipe it had took it: done here, a pipe drawn later does not bring it back (owner 12 Nov 2026:
            # 1.1 piped to a new box, 15 pieces 1.2.1 had already done counted again as "คา")
            f.packets.update_one({"_id": p["_id"]}, {"$set": {"passed": True}}, session=s)
        return True

    # what goes into an AND gate goes by story (its trace): every leg of it together, counted once
    stories: dict[tuple[str, str], list[tuple[dict[str, Any], str, str, str]]] = {}  # (gate, trace) → [(pkt, d, port, leg)]
    in_story: dict[str, set[str]] = {}  # packet → the nodes its story takes it to

    def one_packet(p: dict[str, Any]) -> None:
        nonlocal n
        went = False
        for d, port in ways(p):
            if full():
                break
            if d in in_story.get(p["_id"], ()):
                continue
            if deliver(p, d, port):
                if source is None or not went:  # a released piece counts once, however many pipes leave the store
                    n += 1
                went = True

    def one_story(key: tuple[str, str], legs: list[tuple[dict[str, Any], str, str, str]]) -> None:
        nonlocal n
        gid, trace = key
        mine = [x for x in legs if picked(x[0]["_id"])]
        held = [d for d in _stranded(f, s, {gid}, {trace}, but=run_id)]
        got = {x[3] for x in mine} | {pt for d in held for pt, ids in (d.get("ports") or {}).items() if ids}
        ins = legs_needed(compiled, gid)
        if first is not None and not set(ins) <= got:
            # "▶" on the box after it: the story is not whole yet, everything stays where it waits; say which leg
            # ("จับคู่" and, since item 249, "ครบทุกชิ้น": every way in a pipe comes to). With "▶" on the whole factory
            # it goes into the gate, which holds it until the rest comes (gates.sweep)
            missing = [pt for pt in ins if pt not in got]
            unpicked = {x[3] for x in legs} - {x[3] for x in mine}
            if short is not None:
                short.append({"gate": gid, "missing": missing, "pick": bool(set(missing) <= unpicked)})
            return
        went = False
        for p, d, port, _ in mine:
            went = deliver(p, d, port) or went
        for doc in held:  # the legs a stopped run held for it come along
            for pt, ids in (doc.get("ports") or {}).items():
                for pid in ids:
                    old = f.packets.find_one({"_id": pid}, session=s)
                    if not old:
                        continue
                    pkt = copy(old, pid)
                    f.packets.insert_one(pkt, session=s)
                    q._deliver(f, s, run, compiled, pkt, gid, pt)
                    went = True
            f.gate_held.delete_one({"_id": doc["_id"]}, session=s)
        if went:
            n += 1

    # sent back by ↻ to a box that gets its pieces together from an AND gate (phase 7 item 247, owner 1 Dec 2026 "แก้เลย"):
    # เฝ้า 5's 2.6 คำบรรยายรูป failed, ↻ sent its picture and its ใบสั่งแปล back on their story, and "▶" made one job of each
    # (no picture · no ใบสั่งแปล), both failed. The pieces of one story, one per port, go in as one job again
    sent_sets: dict[tuple[str, str], list[tuple[dict[str, Any], str]]] = {}  # (box, trace) → [(pkt, port)]

    def one_sent_set(box: str, legs: list[tuple[dict[str, Any], str]]) -> None:
        nonlocal n
        mine = [(p, port) for p, port in legs if picked(p["_id"])]
        ports = [port for _, port in mine]
        if len(mine) < 2 or len(set(ports)) != len(ports):
            for p, _ in mine:  # one piece, or two on one port: each its own job, as before
                if not full():
                    one_packet(p)
            return
        made: dict[str, dict[str, Any]] = {}
        for p, port in mine:
            if f.packets.find_one_and_update({"_id": p["_id"], "taken": {"$ne": box}, "deleted": {"$ne": True}},
                                             {"$addToSet": {"taken": box}}, session=s):
                made[port] = copy(p, p["_id"])
                f.packets.insert_one(made[port], session=s)
        if len(made) == 1:  # the other was taken a moment ago (another run): this one goes on its own
            (port, pkt), = made.items()
            q._deliver(f, s, run, compiled, pkt, box, port)
        elif made and not q._out_of_range(f, s, run, compiled, list(made.values()), box):
            q._new_job(f, s, run, compiled["boxes"][box], box, {pt: [pk["_id"]] for pt, pk in made.items()},
                       next(iter(made.values()))["trace"])
        if made:
            n += 1

    def one_held(jid: str) -> None:
        nonlocal n
        j = f.jobs.find_one_and_update({"_id": jid, "status": "HELD"},
                                       {"$set": {"status": "CANCELLED", "moved_to": run_id, "updated_at": q.now()}}, session=s)
        if not j or j["box"] not in compiled["boxes"]:
            return
        if not j.get("inputs"):
            # a first box with no input ports (owner 12 Nov 2026: "▶ ทำ" on 1.1 กำหนดรอบข่าว started "งานเสร็จ 0/0"):
            # nothing to carry over, the job starts again as it was
            q._new_job(f, s, run, compiled["boxes"][j["box"]], j["box"], {}, j["trace"])
            n += 1
            return
        join = compiled["boxes"][j["box"]].get("trigger", "each") == "join"
        ins = {p["_id"]: p for p in f.packets.find({"_id": {"$in": [i for ids in j["inputs"].values() for i in ids]}}, session=s)}
        for port, ids in j["inputs"].items():
            made = [copy(ins[i], i) for i in ids if i in ins]
            for pkt in made:
                f.packets.insert_one(pkt, session=s)
            if join and len(j["inputs"]) > 1:
                for pkt in made:
                    q._deliver_box(f, s, run, compiled, [pkt], j["box"], port)
            elif made:
                q._deliver_box(f, s, run, compiled, made, j["box"], port)
        n += 1

    def one_inbox(doc: dict[str, Any]) -> None:
        nonlocal n
        inbox_deliver(f, s, run, compiled, doc)
        f[INBOX].update_one({"_id": doc["_id"]}, {"$set": {"status": "taken", "run_id": run_id, "taken_at": q.now()}}, session=s)
        n += 1

    # everything that waits, in the order it is worked on (phase 7 item 104, owner 17 Nov 2026: "เวลาทำงานจะทำงานจาก
    # บนลงล่าง คุณสามารถเลื่อนลำดับได้"): the order set in "⏳ รอทำ", else oldest first. Each piece makes its job in
    # turn and jobs are claimed oldest first (queue._new_job), so the top of the list is worked on first.
    # pick = only these pieces ("🎯 เลือกชิ้นที่จะรัน" in the run window: "เขาอาจจะเลือกรันงานที่ 1 3 4 6 จากทั้งหมด 10 งาน")
    picked = (lambda i: str(i) in pick) if pick is not None else (lambda i: True)
    where = {**PARKED, "sink": True, "sink_port": f"{source}:out"} if source is not None else PARKED
    if source is None and targets is not None:
        # only what could go to these boxes (what ways() keeps anyway), read by the database, not one by one here: a run
        # with limits takes what waits each time a job of it ends (queue._fill, phase 7 item 190), and a factory keeps
        # every result it ever made
        into = sorted({sp for sp, lst in routes.items() if any(r["box"] in targets for r in lst)})
        alt = "|".join(re.escape(t) for t in sorted(targets))
        where = {**where, "$and": [{"$or": [{"sink": True, "sink_port": {"$in": into}}, {"route": {"$regex": f">({alt}):"}}]}]}
    if before is not None:
        where = {**where, "created_at": {"$lte": before}}
        held_q = {**held_q, "created_at": {"$lte": before}}
    todo: list[tuple[float, int, Callable[[], None]]] = []
    for p in f.packets.find(where, session=s).sort("created_at", 1):
        if p.get("sent_in") and source is None:
            w = ways(p)
            if len(w) == 1 and w[0][0] == p["sent_in"] and _together_box(compiled, w[0][0]):
                sent_sets.setdefault((w[0][0], p["trace"]), []).append((p, w[0][1]))
                continue
        rest = False
        for d, port in ways(p):
            hit = _to_and(compiled, d, port, shut) if source is None else None
            if hit:
                stories.setdefault((hit[0], p["trace"]), []).append((p, d, port, hit[1]))
                in_story.setdefault(p["_id"], set()).add(d)
            else:
                rest = True
        if rest and picked(p["_id"]):
            todo.append((order_key(p), 0, lambda p=p: one_packet(p)))
    for key, legs in stories.items():
        if any(picked(x[0]["_id"]) for x in legs):
            todo.append((min(order_key(x[0]) for x in legs), 0, lambda key=key, legs=legs: one_story(key, legs)))
    for (box, _), sent in sent_sets.items():
        if any(picked(p["_id"]) for p, _ in sent):
            todo.append((min(order_key(p) for p, _ in sent), 0, lambda box=box, sent=sent: one_sent_set(box, sent)))
    for j in f.jobs.find(held_q, {"_id": 1, "order": 1, "created_at": 1}, session=s).sort("created_at", 1):
        if picked(j["_id"]):
            todo.append((order_key(j), 1, lambda jid=j["_id"]: one_held(jid)))
    # pieces other factories sent, waiting in an inbox of this factory (in front of the box, or any)
    for gid, g in gates.items():
        if source is not None:
            break
        if g.get("type") != "receive" or (targets is not None and gid not in targets):
            continue
        on = routes.get(f"{gid}:out") or []
        if on and all(r["box"] in blocked for r in on):
            continue  # every pipe of it closed: what waits there stays
        for doc in f[INBOX].find({"flow": run.get("name") or "", "inbox": gid, "status": "waiting",
                                  **({"at": {"$lte": before}} if before is not None else {})}, session=s).sort("at", 1).limit(10_000):
            if picked(doc["_id"]):
                todo.append((order_key(doc, "at"), 2, lambda doc=doc: one_inbox(doc)))
    todo.sort(key=lambda t: (t[0], t[1]))
    for _, _, go in todo:
        if full():
            break
        go()
    return n


def order_key(doc: dict[str, Any], field: str = "created_at") -> float:
    """Where a waiting piece stands in the work order (phase 7 item 104): moved in "⏳ รอทำ" = its `order`, else the
    time it started waiting. Smaller goes first."""
    o = doc.get("order")
    if isinstance(o, (int, float)) and not isinstance(o, bool):
        return float(o)
    t = doc.get(field)
    return t.timestamp() if t is not None else 0.0


def reorder(db: Database, name: str, ids: list[str]) -> dict[str, Any]:
    """"⏳ รอทำ" ↑↓ (phase 7 item 104): these pieces (top first) are worked on in this order. They take the places they
    had among themselves, so pieces not on the list (more than shown, or waiting for another box) keep theirs.
    A piece waiting for two boxes has one place for both. What another factory sent (an inbox piece) takes a place
    among them too (stock.take orders it by the same key)."""
    from .factories import INBOX
    f = _factory(db, name)
    if f is None:
        return {"ordered": 0}
    want = list(dict.fromkeys(str(i) for i in ids))[:MAX_LIST]
    sent = store.central(db)[INBOX]
    pk = {p["_id"]: p for p in f.packets.find({**PARKED, "_id": {"$in": want}}, {"order": 1, "created_at": 1})}
    jb = {j["_id"]: j for j in f.jobs.find({"_id": {"$in": want}, "status": "HELD"}, {"order": 1, "created_at": 1})}
    ib = {d["_id"]: d for d in sent.find({"flow": name, "status": "waiting", "_id": {"$in": want}}, {"order": 1, "at": 1})}
    where = {**{i: (f.packets, "created_at") for i in pk}, **{i: (f.jobs, "created_at") for i in jb}, **{i: (sent, "at") for i in ib}}
    docs = [(i, pk.get(i) or jb.get(i) or ib[i]) for i in want if i in where]
    keys = sorted(order_key(d, where[i][1]) for i, d in docs)
    for k in range(1, len(keys)):
        keys[k] = max(keys[k], keys[k - 1] + 0.001)  # two that started waiting at the same moment: still one after the other
    for (i, _), k in zip(docs, keys):
        where[i][0].update_one({"_id": i}, {"$set": {"order": k}})
    return {"ordered": len(docs)}


def run_box(db: Database, version_id: str, box: str, member: dict[str, Any] | None = None) -> dict[str, Any]:
    """"▶" on a box: a run of that box alone with everything waiting for it. What it makes sits at the box."""
    r = q.start_run(db, version_id, [], range_={"from": box, "to": box}, take="first", member=member)
    return {"run_id": r["run_id"], "inputs": r.get("taken", 0), "box": box}


def release_store(db: Database, version_id: str, gate: str, member: dict[str, Any] | None = None,
                  workers: Any = None, ai: Any = None) -> dict[str, Any]:
    """"ปล่อยออก" on a 📥 กล่องเก็บของ (phase 7 item 49, owner 11 Nov 2026: "ถ้าฉันอยากใช้ของในกล่องนั้นอะ ต่อวาว แล้ว
    กดเปิดออกมา มันควรไหลออกไปได้นะ"): a run of the rest of the flow with everything kept there.
    Its way out has a switch like a valve (owner: "กล่องเก็บของ ควรปิดช่องออกได้นะ ฉันจะได้ไม่ต้องต่อวาว"), closed
    unless opened: a closed one lets nothing out."""
    from .gates import valve_open, valves_open
    v = q._version(q.on_version(db, version_id), version_id)
    g = (v["compiled"].get("gates") or {}).get(gate) or {}
    if (g.get("type") == "store" and f"{gate}:out" in v["compiled"]["routes"]
            and not valve_open(db, None, v["name"], gate, {"open": bool(g.get("config", {}).get("open"))})):
        raise q.QueueError(422, "STORE_CLOSED", f"ช่องออกของ {g['label']} ปิดอยู่ เปิดช่องออกก่อนแล้วค่อยปล่อย")
    valves = [r["box"] for r in v["compiled"]["routes"].get(f"{gate}:out", [])
              if ((v["compiled"].get("gates") or {}).get(r["box"]) or {}).get("type") == "valve"]
    opened = valves_open(db, None, v["name"], {b: v["compiled"]["gates"][b].get("config") or {} for b in valves})
    shut = [b for b in valves if not opened[b]]
    if shut and len(shut) == len(v["compiled"]["routes"].get(f"{gate}:out", [])):
        names = ", ".join(v["compiled"]["gates"][b].get("label") or b for b in shut)
        raise q.QueueError(422, "VALVE_CLOSED", f"ทางออกของ {g.get('label') or gate} ผ่านวาล์ว {names} ที่ปิดอยู่ เปิดวาล์วก่อนแล้วค่อยปล่อย")
    r = q.start_run(db, version_id, [], member=member, workers=workers, ai=ai, release=gate)
    return {"run_id": r["run_id"], "inputs": r.get("taken", 0), "gate": gate}




# --------------------------------------------------------------------------- into a 📥 กล่องเก็บของ, without a run

PASS_GATES = ("valve", "or")  # a piece goes straight through these to the store behind them


Path = tuple[str, tuple[str, ...], tuple[str, str]]  # the node's output port, the valves on the way, the first hop (node, port)


def pipe_paths(compiled: dict[str, Any], node: str) -> dict[str, list[Path]]:
    """Where a pipe from this node leads (straight, or through valves / OR): the 📥 กล่องเก็บของ and the boxes →
    [(the node's output port, the valves on the way, the first hop)]."""
    gates = compiled.get("gates") or {}
    routes = compiled["routes"]
    spec = compiled["boxes"].get(node) or gates.get(node) or {}
    out: dict[str, list[Path]] = {}
    for o in spec.get("outputs") or []:
        todo = [(r["box"], (), (r["box"], r["port"])) for r in routes.get(f"{node}:{o['id']}", [])]
        seen: set[str] = set()
        while todo:
            d, valves, hop = todo.pop()
            if d in seen or d == node:
                continue
            seen.add(d)
            if d in compiled["boxes"]:
                out.setdefault(d, []).append((o["id"], valves, hop))
                continue
            g = gates.get(d)
            if not g:
                continue
            if g.get("type") == "store":
                out.setdefault(d, []).append((o["id"], valves, hop))
            elif g.get("type") in PASS_GATES:
                more = valves + ((d,) if g["type"] == "valve" else ())
                for gp in g.get("outputs") or [{"id": "out"}]:
                    todo += [(r["box"], more, hop) for r in routes.get(f"{d}:{gp['id']}", [])]
    return out


def store_paths(compiled: dict[str, Any], node: str) -> dict[str, list[tuple[str, tuple[str, ...]]]]:
    """The 📥 กล่องเก็บของ a pipe from this node leads to: store → [(the node's output port, the valves on the way)]."""
    stores = _stores(compiled)
    return {d: [(port, vs) for port, vs, _ in ps] for d, ps in pipe_paths(compiled, node).items() if d in stores}


def to_store(db: Database, version_id: str, node: str, gate: str, ids: list[str] | _Every, move: bool, *,
             by: str) -> dict[str, Any]:
    """"ดูด" / "ก๊อปปี้" (phase 7 item 53, owner 11 Nov 2026: "งานที่มันทำเสร็จแล้ว แล้วคาอยู่ บางทีฉันอยากทำสำเนา มันไว้ก่อน
    … กดดูดไปได้เลยโดยไม่ต้องรัน" · "คือมีดูด กับก๊อปปี้"): finished pieces sitting at a node go into a 📥 กล่องเก็บของ
    its pipe leads to, with no run and no AI; the node may be a store itself (what it keeps goes into the next one).
    move = they leave the node (gone from here, as if the store took
    them); copy = they stay here too. The pipe must be open: a closed valve on the way means nothing goes (owner:
    "ถ้าปิด ของจะไม่ไหลมาเส้นนี้เลย"). ids = these pieces; ALL = every finished piece of the node that can go."""
    ids = _picked(ids)
    from .gates import valve_open, valves_open
    f = q.on_version(db, version_id)
    v = q._version(f, version_id)
    compiled, flow = v["compiled"], v["name"]
    gates = compiled.get("gates") or {}
    g = gates.get(gate) or {}
    src = gates.get(node) or {}
    from_store = src.get("type") == "store"
    # from a store, along its pipe to a box too (owner 12 Nov 2026: "ทำไมนายไม่ทำให้มันดูด/ก๊อบโดยอิงจากเส้นทางล่ะ"): it waits
    # at that box's way in for "▶" there. A box's own finished pieces already wait for the box after it.
    to_box = from_store and gate in compiled["boxes"]
    if g.get("type") != "store" and not to_box:
        raise q.QueueError(422, "NOT_A_STORE", "ย้ายหรือก๊อปปี้ได้เฉพาะเข้ากล่องเก็บของ หรือจากกล่องเก็บของไปกล่องที่ท่อต่อถึง")
    label = (compiled["boxes"][gate].get("label") if to_box else g.get("label")) or gate
    paths = pipe_paths(compiled, node).get(gate)
    if not paths:
        raise q.QueueError(422, "STORE_NOT_CONNECTED", f"ยังไม่ได้ต่อท่อจากกล่องนี้ไป {label}")
    # from one 📥 กล่องเก็บของ into another (owner 12 Nov 2026: "ฉันอยากดูดของจากกล่องไปใส่อีกกล่องนึง (ฉันจะแบ๊คอัพมันไว้)"):
    # its way out is a switch like a valve, so a closed one lets nothing go this way either
    if from_store and not valve_open(f, None, flow, node, {"open": bool((src.get("config") or {}).get("open"))}):
        raise q.QueueError(422, "STORE_CLOSED", f"ช่องออกของ {src.get('label') or node} ปิดอยู่ เปิดช่องออกก่อน")
    opened = valves_open(f, None, flow, {x: gates[x].get("config") or {} for _, vs, _ in paths for x in vs})
    shut = {x for x, is_open in opened.items() if not is_open}
    open_paths = [(p, hop) for p, vs, hop in paths if not set(vs) & shut]
    ports = {p for p, _ in open_paths}
    if not ports:
        names = ", ".join(gates[x].get("label") or x for x in sorted(shut))
        raise q.QueueError(422, "VALVE_CLOSED", f"วาล์ว {names} ที่อยู่ระหว่างทางไป {label} ปิดอยู่ เปิดวาล์วก่อน")
    routes = compiled["routes"]
    at = f"^{re.escape(node)}:"
    find: dict[str, Any] = {**PARKED, "$or": [{"sink": True, "sink_port": {"$regex": at}},
                                              {"drop_reason": STOPPED, "route": {"$regex": at}}]}
    if ids is not None:
        find["_id"] = {"$in": [str(i) for i in ids][:5000]}
    pkts = []
    for p in f.packets.find(find).sort("created_at", 1):
        if not _visible(p, routes):
            continue
        n, port, _ = _where(p, routes)
        if n == node and port in ports:
            pkts.append(p)

    def p_port(p: dict[str, Any]) -> str:
        return _where(p, routes)[1]

    def same(p: dict[str, Any]) -> str:
        """One piece a box made, whichever pipes it went along (a box run alone keeps one copy per pipe of its way out)."""
        o = p.get("origin") or {}
        return json.dumps([o.get("job"), o.get("port"), p.get("trace"), p.get("items"), p.get("data")], sort_keys=True, default=str)

    # "ก๊อปปี้" into a store: the store has it now, so the piece no longer waits for the pipe into that store (item 185:
    # Part 2's "Backup 01" kept 34 copies while the 34 pieces still waited at the boxes for it, forever, and a run
    # would have put them in a second time). The other pipes of its way out still wait. A hop that also leads
    # elsewhere (a valve with more pipes) is left as it is. From a store, nothing changes: a store keeps what it has
    # until it is let out (a copy into the next store leaves it there, test_p15c).
    only_there = {h[0] for _, h in open_paths
                  if h[0] == gate or all(r["box"] == gate for k, lst in routes.items() if k.startswith(f"{h[0]}:") for r in lst)}

    # 🧭 the way each one came, kept with its copy (item 255): a piece of a store that has one already passes it on
    from .lineage import save_path
    paths: dict[str, dict[str, Any] | None] = {}
    for p in pkts:
        if same(p) not in paths:
            paths[same(p)] = p.get("path_saved") or save_path(db, f, p, label)

    def txn(s):
        n = 0
        put: set[str] = set()
        for p in pkts:
            if move and not f.packets.find_one_and_update(
                    {"_id": p["_id"], "moved_to": {"$exists": False}, "deleted": {"$ne": True}},
                    {"$set": {"moved_to": gate, "moved_at": q.now()}}, session=s):
                continue  # taken a moment ago (by a box, or another "ดูด")
            if not move and not to_box and not from_store:
                hit = [d for d, _ in _where(p, routes)[2] if d in only_there]
                if hit:
                    f.packets.update_one({"_id": p["_id"]}, {"$addToSet": {"taken": {"$each": hit}}}, session=s)
            if same(p) in put:
                continue  # its other pipe's copy: gone from here too, but in the store once
            put.add(same(p))
            # run_id None: not a result of the run that made it (that run's results stay as they were)
            # a copy is a story of its own from now on (owner 12 Nov 2026: "ไอดีมันเหมือนกันเป๊ะเลย มันจะมีปัญหาในอนาคตไหม"):
            # two pieces with one story id in a run are taken as one (a box waiting for all its inputs, AND, XOR "first
            # wins"); it remembers the story it was copied from. A pulled piece keeps its id: the original is gone.
            # into a box: on its way along the pipe (its first hop), waiting there for "▶" on that box
            hop = next(h for pt, h in open_paths if pt == p_port(p))
            where = ({"route": f"{node}:{p_port(p)}>{hop[0]}:{hop[1]}", "drop_reason": SENT, "sent_in": gate} if to_box
                     else {"sink": True, "sink_port": f"{gate}:out", "kept": True})
            f.packets.insert_one({"_id": q.new_id("pk"), "run_id": None, "from_run": p.get("run_id") or p.get("from_run"),
                                  "trace": p["trace"] if move else q.new_id("tr"),
                                  **({} if move else {"copied_trace": p["trace"]}),
                                  "origin": p.get("origin"), "items": p.get("items") or [],
                                  "data": p.get("data"), "hops": p.get("hops") or {}, **where,
                                  ("moved_from" if move else "copied_from"): p["_id"], **_saved(paths.get(same(p))),
                                  **({"score": p["score"]} if "score" in p else {}), "created_at": q.now()}, session=s)
            n += 1
        return n
    done = q.in_txn(f, txn) if pkts else 0
    _log(f, by, "pull" if move else "copy", node, done, gate, label)
    return {"moved" if move else "copied": done, "store": gate}


# --------------------------------------------------------------------------- 🗄 กล่อง Backup (phase 7 item 163)
# Owner 19 Nov 2026: "กล่องเก็บของ ตอนนี้มันทำหลายหน้าที่เกิน ทั้งเก็บงานพัง เก็บงาน และ backup · ฉันอยากเพิ่มกล่อง Backup มา
# ต่างหาก · เวลาจะแบ๊คอัพงานที่คา ก็แค่เลือกว่าจะ backup ไปกล่องไหน (โดยไม่ต้องต่อท่อ …) · เวลากดคืน ก็จะคืนกลับมาที่เดิมเสมอ".
# A backup box has no pipe at all. "🗄 แบ็กอัป" puts a copy of pieces sitting at a node (a box's finished work, a result,
# what a 📥 กล่องเก็บของ keeps) into it; the piece itself stays where it is. Each copy remembers that place (`home`):
# "↩ คืนที่เดิม" puts it back there, waiting for the same boxes it was waiting for, and the copy stays in the backup.
# A copy sits at f"{backup}:out" (a result there: no pipe can leave a backup box), so a run never takes it.


def _backups(compiled: dict[str, Any]) -> set[str]:
    return {g for g, sp in (compiled.get("gates") or {}).items() if sp.get("type") == "backup"}


def _sitting(node: str) -> dict[str, Any]:
    """What sits at a node (finished, a result, kept), as "📦 คา" shows it: not what waits at a box's way in."""
    at = f"^{re.escape(node)}:"
    return {**PARKED, "$or": [{"sink": True, "sink_port": {"$regex": at}}, {"drop_reason": STOPPED, "route": {"$regex": at}}]}


def _story(p: dict[str, Any], node: str, port: str) -> str:
    """One piece at one place, however many copies of it there are: a box run alone keeps one copy per pipe of its way
    out, and a copy has a story id of its own (it remembers the first one in copied_trace)."""
    o = p.get("origin") or {}
    return json.dumps([node, port, o.get("job"), o.get("port"), p.get("copied_trace") or p.get("trace"), p.get("items"),
                       p.get("data")], sort_keys=True, default=str)


def _one_piece(p: dict[str, Any], node: str, port: str) -> str:
    """One piece at one place, its copies for each pipe of the way out together (they share the story id and files;
    phase 7 item 185) · two copies of it made by "ก๊อปปี้" / ↩ คืน have story ids of their own, so they stay two."""
    o = p.get("origin") or {}
    return json.dumps([node, port, p.get("trace"), o.get("job"), o.get("port"), [i.get("sha256") for i in p.get("items") or []]],
                      sort_keys=True, default=str)


def _home_story(p: dict[str, Any]) -> str | None:
    h = p.get("home") or {}
    return _story(p, h["node"], h["port"]) if h.get("node") and h.get("port") else None


# Phase 7 item 199 (owner 27 Nov 2026, "off 2": 7 pieces off 1 sent, waiting in a 📥 ช่องรับ, "ฉันจะดูดงานเข้ากล่องแบ๊คอัพ
# มันดูดไม่ได้" · "แก้เลย"): what another factory sent is not a packet of this factory, it waits in the central
# factory_inbox (factories.INBOX). 🗄 แบ็กอัป copies it too (home.inbox: True); ↩ คืนที่เดิม puts a new piece waiting in
# that inbox again, from the same sender, for the same member's run (an inbox set to start by itself starts a run then,
# as an import does). Its story is the piece it was first copied from (copied_trace = that inbox piece's id).

def _saved(path: dict[str, Any] | None) -> dict[str, Any]:
    """🧭 the way kept with a copy that has no run (lineage.save_path, item 255), as a field to put in it"""
    return {"path_saved": path} if path else {}


def _inbox_piece(doc: dict[str, Any]) -> dict[str, Any]:
    """a piece waiting in a 📥 ช่องรับ as its copy in a backup box carries it, so both give the same _story"""
    return {"origin": {"box": doc["inbox"], "port": "out", "from": doc.get("from")},
            "copied_trace": doc.get("copied_trace") or doc["_id"], "items": doc.get("items") or [], "data": doc.get("data"),
            **({"path_saved": doc["path_saved"]} if doc.get("path_saved") else {})}  # 🧭 item 255


def _waiting_in(f: store.FactoryDB, gid: str, ids: list[str] | None = None) -> list[dict[str, Any]]:
    """what waits in this 📥 ช่องรับ of the factory (anyone's: as the 📦 list shows it), oldest first"""
    from .factories import INBOX
    return list(f[INBOX].find({"flow": f.flow, "inbox": gid, "status": "waiting", **({"_id": {"$in": ids}} if ids is not None else {})})
                .sort("at", 1))


def backup(db: Database, version_id: str, node: str, bk: str, ids: list[str] | _Every, *, by: str) -> dict[str, Any]:
    """"🗄 แบ็กอัป": a copy of pieces sitting at node goes into the backup box bk, with no pipe, no run, no AI. The
    pieces stay where they are. ids = these pieces; ALL = every piece sitting there. A piece the backup already has
    (the same piece from the same place) is not put in twice (counted in "already")."""
    ids = _picked(ids)
    f = q.on_version(db, version_id)
    v = q._version(f, version_id)
    compiled, flow = v["compiled"], v["name"]
    gates = compiled.get("gates") or {}
    if (gates.get(bk) or {}).get("type") != "backup":
        raise q.QueueError(422, "NOT_A_BACKUP", "แบ็กอัปได้เฉพาะเข้ากล่อง Backup")
    if node not in compiled["boxes"] and node not in gates:
        raise q.QueueError(422, "NO_SUCH_NODE", "ไม่พบกล่องนี้ในผัง")
    if (gates.get(node) or {}).get("type") == "backup":
        raise q.QueueError(422, "FROM_BACKUP", "ของในกล่อง Backup แบ็กอัปต่อไม่ได้ (เป็นสำเนาอยู่แล้ว)")
    routes = compiled["routes"]
    shown = _open_routes(f, flow, compiled)
    find = _sitting(node)
    if ids is not None:
        find["_id"] = {"$in": ids}
    pkts = [p for p in f.packets.find(find).sort("created_at", 1) if _visible(p, shown) and _where(p, routes)[0] == node]
    have = {_home_story(p) for p in f.packets.find({**PARKED, "sink": True, "sink_port": f"{bk}:out"},
                                                   {"home": 1, "origin": 1, "trace": 1, "copied_trace": 1, "items": 1, "data": 1})}
    # where each piece sits and which boxes it still waits for: the pipes of its way out that took it already (or
    # were inside the run) are not waited for. One piece kept once per pipe waits for all of its copies' boxes.
    waits: dict[str, set[str]] = {}
    todo: list[tuple[str, dict[str, Any], dict[str, Any]]] = []  # (its story, the piece, where it sat: home)
    for p in pkts:
        at, port, pending = _where(p, routes)
        waits.setdefault(_story(p, at, port), set()).update(d for d, _ in pending)
    for p in pkts:
        at, port, _ = _where(p, routes)
        key = _story(p, at, port)
        todo.append((key, {**p, "copied_trace": p.get("copied_trace") or p["trace"], "from_run": p.get("run_id") or p.get("from_run")},
                     {"node": at, "port": port, "waits": sorted(waits[key]), **({"kept": True} if p.get("kept") else {})}))
    # item 199: what another factory sent, waiting in this 📥 ช่องรับ: it waits for every box after the inbox
    if (gates.get(node) or {}).get("type") == "receive":
        after = sorted({r["box"] for r in routes.get(f"{node}:out", [])})
        for d in _waiting_in(f, node, ids):
            p = _inbox_piece(d)
            todo.append((_story(p, node, "out"), {**p, "_id": d["_id"], "from_run": (d.get("from") or {}).get("run")},
                         {"node": node, "port": "out", "waits": after, "inbox": True, **({"member": d["member"]} if d.get("member") else {})}))

    # 🧭 the way each one came, kept with its copy: the copy outlives the runs cleared away (item 255). Walked here,
    # outside the transaction (read only; a walk is many reads)
    from .lineage import save_path
    paths: dict[str, dict[str, Any] | None] = {}
    for key, p, _ in todo:
        if key not in have and key not in paths:
            paths[key] = save_path(db, f, p, gates[bk].get("label") or bk)

    def txn(s):
        n = already = 0
        put: set[str] = set()
        for key, p, home in todo:
            if key in put:
                continue  # its other pipe's copy: in the backup once
            put.add(key)
            if key in have:
                already += 1
                continue
            f.packets.insert_one({"_id": q.new_id("pk"), "run_id": None, "from_run": p.get("from_run"),
                                  "trace": q.new_id("tr"), "copied_trace": p["copied_trace"],
                                  "origin": p.get("origin"), "items": p.get("items") or [], "data": p.get("data"),
                                  "hops": p.get("hops") or {}, "sink": True, "sink_port": f"{bk}:out", "backup": True,
                                  "home": home, "copied_from": p["_id"], **_saved(paths.get(key)),
                                  **({"score": p["score"]} if "score" in p else {}), "created_at": q.now()}, session=s)
            n += 1
        return n, already
    done, already = q.in_txn(f, txn) if todo else (0, 0)
    _log(f, by, "backup", node, done, bk, gates[bk].get("label"))
    return {"backed_up": done, "already": already, "backup": bk}


def restore(db: Database, version_id: str, bk: str, ids: list[str] | _Every, *, move: bool, by: str) -> dict[str, Any]:
    """"↩ คืนที่เดิม": a copy in the backup box bk goes back to the place it was copied from (`home`), finished again
    there, waiting for the boxes it waited for then. No run, no AI, no pipe. move = False: the copy stays in the
    backup (🗑 throws it away) · True (item 167, "คืนแล้วลบสำเนาในกล่อง Backup ทิ้ง"): a copy that went back goes from
    the backup once the piece put back went on (item 185, "drop_later": _settle); that piece thrown away, the copy
    stays. ids = these copies; ALL = every one. Not put back when the piece is still sitting there ("already"), or when
    that place is no longer in the flow ("stayed"): those copies stay in the backup either way.
    took_before {box label: n}: boxes it waited for at the backup that took that same piece since get it again (put
    back = as it was at the backup), and the screen says so. The piece put back remembers where from and who
    (`restored`), so it does not look like the one thrown away a moment before."""
    if not isinstance(move, bool):
        raise TypeError("restore: move is True or False")
    ids = _picked(ids)
    f = q.on_version(db, version_id)
    v = q._version(f, version_id)
    compiled, flow = v["compiled"], v["name"]
    gates = compiled.get("gates") or {}
    if (gates.get(bk) or {}).get("type") != "backup":
        raise q.QueueError(422, "NOT_A_BACKUP", "คืนที่เดิมได้เฉพาะของในกล่อง Backup")
    routes = compiled["routes"]
    shown = _open_routes(f, flow, compiled)
    _settle(f, shown)
    labels = {**{b: s["label"] for b, s in compiled["boxes"].items()}, **{g: s.get("label") or g for g, s in gates.items()}}
    find: dict[str, Any] = {**PARKED, "sink": True, "sink_port": f"{bk}:out"}
    if ids is not None:
        find["_id"] = {"$in": ids}
    pkts, stayed = [], 0
    for p in f.packets.find(find).sort("created_at", 1):
        h = p.get("home") or {}
        spec = compiled["boxes"].get(h.get("node") or "") or gates.get(h.get("node") or "") or {}
        if not spec or h.get("port") not in {x["id"] for x in spec.get("outputs") or []}:
            stayed += 1
            continue
        pkts.append(p)
    there: dict[str, set[str]] = {}  # node → the pieces sitting there now
    for node in {p["home"]["node"] for p in pkts}:
        there[node] = {_story(x, *_where(x, routes)[:2]) for x in f.packets.find(_sitting(node)) if _visible(x, shown)}
        if gates.get(node, {}).get("type") == "receive":  # item 199: what waits in a 📥 ช่องรับ
            there[node] |= {_story(_inbox_piece(d), node, "out") for d in _waiting_in(f, node)}
    # item 199: a copy of an inbox piece whose piece (or one put back before) a run took since: the boxes after the inbox get it again
    from .factories import INBOX
    roots = [p["copied_trace"] for p in pkts if p["home"].get("inbox") and p.get("copied_trace")]
    taken_roots = {d.get("copied_trace") or d["_id"] for d in f[INBOX].find(
        {"flow": f.flow, "status": "taken", "$or": [{"_id": {"$in": roots}}, {"copied_trace": {"$in": roots}}]},
        {"copied_trace": 1})} if roots else set()

    stories = sorted({p.get("copied_trace") or p["trace"] for p in pkts})
    same_story: dict[str, list[dict[str, Any]]] = {}  # one read for all: the piece itself, or a copy put back before
    for x in (f.packets.find({"$or": [{"trace": {"$in": stories}}, {"copied_trace": {"$in": stories}, "restored_from": {"$exists": True}}],
                              "backup": {"$ne": True}},
                             {"sink": 1, "sink_port": 1, "route": 1, "taken": 1, "passed": 1, "trace": 1, "copied_trace": 1,
                              "restored_from": 1, "origin": 1}) if stories else []):
        same_story.setdefault(x["copied_trace"] if x.get("restored_from") else x["trace"], []).append(x)

    def took_since(p: dict[str, Any], waits: set[str]) -> set[str]:
        """the boxes among those it waited for that took this same piece after the backup (from its way out at home)"""
        h, story = p["home"], p.get("copied_trace") or p["trace"]
        got: set[str] = set()
        job = (p.get("origin") or {}).get("job")
        for x in same_story.get(story, []):
            if (x.get("origin") or {}).get("job") != job:
                continue
            at_, port, _ = _where(x, routes)
            if (at_, port) != (h["node"], h["port"]):
                continue
            got |= set(x.get("taken") or [])
            if x.get("passed"):
                got |= ({r["box"] for r in routes.get(x.get("sink_port") or "", [])} if x.get("sink")
                        else {(x.get("route") or ">").split(">", 1)[1].split(":", 1)[0]})
        return got & waits

    # Owner 4 Dec 2026 (เฝ้า 4, "แก้ได้เลย"): a piece left 📥 ช่องรับ while the valve "เปิดทาง · ChatGPT API" was shut, so
    # that pipe was cut (queue.open_routes) and the piece sitting there waited for 0.1 only. Backed up like that, then the
    # valve opened, ↩ คืนที่เดิม put it back for 0.1 only: the API box behind the valve never had it. A pipe into a valve
    # this story never went through is not "taken": put back, it goes as a piece leaving now would, waiting for that
    # valve when it is open now, cut when it is shut now. A valve the story did go through stays taken (no second job,
    # no second API bill).
    valves = {r["box"] for p in pkts if not (p.get("home") or {}).get("inbox")
              for r in routes.get(f"{p['home']['node']}:{p['home']['port']}", []) if (gates.get(r["box"]) or {}).get("type") == "valve"}
    if valves:
        from .gates import valves_open
        opened = valves_open(f, None, flow, {g: gates[g].get("config") or {} for g in valves})
    else:
        opened = {}
    # what came after a copy put back before carries that copy's own new trace: read those too
    later_traces = sorted({x["trace"] for lst in same_story.values() for x in lst if x.get("restored_from")})
    went_routes: dict[str, list[dict[str, Any]]] = {}
    for x in (f.packets.find({"$or": [{"trace": {"$in": stories + later_traces}}, {"copied_trace": {"$in": stories}}],
                              "route": {"$type": "string"}, "drop_reason": {"$exists": False}, "backup": {"$ne": True}},
                             {"route": 1, "trace": 1, "copied_trace": 1, "origin": 1}) if valves else []):
        went_routes.setdefault(x["trace"], []).append(x)
    story_of = {x["trace"]: k for k, lst in same_story.items() for x in lst}

    def went_through(p: dict[str, Any], valve: str) -> bool:
        """this story went from its home into this valve, or out of it, in some run (a box behind it had it then)"""
        h, story = p["home"], p.get("copied_trace") or p["trace"]
        job = (p.get("origin") or {}).get("job")
        into, out = f"{h['node']}:{h['port']}>{valve}:", f"{valve}:"
        for tr, lst in went_routes.items():
            if tr != story and story_of.get(tr) != story:
                continue
            for x in lst:
                if (x.get("origin") or {}).get("job") == job and (x["route"].startswith(into) or x["route"].startswith(out)):
                    return True
        return False

    def txn(s):
        n = already = later = 0
        took: dict[str, int] = {}
        homes: dict[str, int] = {}
        now_there = {k: set(v) for k, v in there.items()}  # a transaction tried again starts from the same
        for p in pkts:
            h = p["home"]
            key = _home_story(p)
            if key in now_there[h["node"]]:
                already += 1
                continue
            now_there[h["node"]].add(key)
            dests = {r["box"] for r in routes.get(f"{h['node']}:{h['port']}", [])}
            if h.get("inbox"):  # item 199: waiting in the 📥 ช่องรับ again, as the sender sent it
                nid = q.new_id("ib")
                f[INBOX].insert_one({"_id": nid, "flow": f.flow, "inbox": h["node"], "items": p.get("items") or [], "data": p.get("data"),
                                     "from": (p.get("origin") or {}).get("from") or {}, "at": q.now(), "status": "waiting",
                                     "copied_trace": p.get("copied_trace"), "restored_from": p["_id"], **_saved(p.get("path_saved")),
                                     "restored": {"backup": bk, "label": labels.get(bk, bk), "by": by},
                                     **({"member": h["member"]} if h.get("member") else {})}, session=s)
                if p.get("copied_trace") in taken_roots:
                    for b in dests:
                        took[labels.get(b, b)] = took.get(labels.get(b, b), 0) + 1
                n += 1
                homes[h["node"]] = homes.get(h["node"], 0) + 1
                if move:
                    later += f.packets.update_one({"_id": p["_id"], "deleted": {"$ne": True}}, {"$set": {"drop_after": nid}},
                                                  session=s).modified_count
                continue
            # the boxes it did not wait for count as having taken it. A copy that does not say (made before item 163,
            # in a 📥 กล่องเก็บของ) waits for every pipe; so does one whose boxes are all gone (else it would be nowhere,
            # not a result and waiting for nobody)
            taken = sorted(d for d in dests - set(h["waits"])
                           if not (opened.get(d) and not went_through(p, d))) if "waits" in h else []
            if dests and not dests - set(taken):
                taken = []
            for b in took_since(p, dests - set(taken)):
                took[labels.get(b, b)] = took.get(labels.get(b, b), 0) + 1
            nid = q.new_id("pk")
            f.packets.insert_one({"_id": nid, "run_id": None, "from_run": p.get("from_run"),
                                  "trace": q.new_id("tr"), "copied_trace": p.get("copied_trace") or p["trace"],
                                  "origin": p.get("origin"), "items": p.get("items") or [], "data": p.get("data"),
                                  "hops": p.get("hops") or {}, "sink": True, "sink_port": f"{h['node']}:{h['port']}",
                                  **({"taken": taken} if taken else {}), **({"kept": True} if h.get("kept") else {}),
                                  "restored_from": p["_id"], "copied_from": p["_id"], **_saved(p.get("path_saved")),
                                  "restored": {"backup": bk, "label": labels.get(bk, bk), "by": by},
                                  **({"score": p["score"]} if "score" in p else {}), "created_at": q.now()}, session=s)
            n += 1
            homes[h["node"]] = homes.get(h["node"], 0) + 1
            if move:
                later += f.packets.update_one({"_id": p["_id"], "deleted": {"$ne": True}}, {"$set": {"drop_after": nid}},
                                              session=s).modified_count
        return n, already, later, took, homes
    done, already, later, took, homes = q.in_txn(f, txn) if pkts else (0, 0, 0, {}, {})
    for node, k in homes.items():
        _log(f, by, "restore", node, k, bk, labels.get(bk, bk))
    return {"restored": done, "already": already, "stayed": stayed, "drop_later": later, "took_before": took}


# --------------------------------------------------------------------------- ↻ ทำใหม่ที่กล่องที่พัง (phase 7 item 173)
# Owner 19 Nov 2026, after the plan to tidy โรงงานนักหาข่าวมือโปร ("นายทำเองเลย"): a box that gave up sends the files it
# was given down its ⚠ ทางของงานพัง into a 📥 กล่องเก็บของ (item 116), marked data.failed {box, job, tries, error}. The
# factory had a Python box (9.2) with a way out to every station to send them back, and a pipe from every box to it.
# This puts them back with no pipe: the inputs of the failed job, as the job got them (files, data, port), wait at the
# way in of the box that failed, for "▶" there or a run. The pieces leave the store.

def _failed(p: dict[str, Any]) -> dict[str, Any] | None:
    d = p.get("data")
    f = d.get("failed") if isinstance(d, dict) and d.get("status") == "FAILED" else None
    return f if isinstance(f, dict) and isinstance(f.get("box"), str) and isinstance(f.get("job"), str) else None


# Phase 7 item 196 (owner 27 Nov 2026, "วางแผนแก้ปุ่ม ↻" · "ทำตามแผนเลย"): a piece a box put on hold on purpose (not a
# failure) waits in a 📥 กล่องเก็บของ too, e.g. Part 2's picture that 3.2 ruled "พัก" and 3.3 sent to 3.4. ↻ could not send
# it back, and a piece put in by hand gets a new story, so 4.1 "รอข่าวและภาพให้ครบคู่" would never pair it with its
# article. Now ↻ sends it, on its story, to a box the owner picks: one before the box it came out of, that this story
# passed. To the box the one it came out of sends back to by a pipe, its own files go (with why it was held, e.g. 3.2's
# verdict); to any other box, what that box was given for this story last time. Never guessed: no box, nothing sent · the box the one it came out of already sends back to (3.3 "กลับแก้ภาพ" → 3.1) is the one suggested.

def _upstream(compiled: dict[str, Any], node: str) -> set[str]:
    """the boxes a piece reaches node from (through gates), node itself too when it is a box"""
    back, seen, todo = _back(compiled), {node}, [node]
    while todo:
        for n in back.get(todo.pop(), ()):
            if n not in seen:
                seen.add(n)
                todo.append(n)
    return {n for n in seen if n in compiled["boxes"]}


def redo_choices(f: store.FactoryDB, compiled: dict[str, Any], kept: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """piece id → {choices: [box, …] in the order its story passed them, suggest: box | None} for pieces held on purpose
    (not failed) in a store · a piece with no box to go back to: {why}"""
    held = [p for p in kept if not _failed(p) and p.get("trace")]
    traces = list({p["trace"] for p in held})
    passed: dict[str, list[str]] = {}
    for j in f.jobs.find({"trace": {"$in": traces}}, {"trace": 1, "box": 1}).sort("created_at", 1) if traces else ():
        lst = passed.setdefault(j["trace"], [])
        if j["box"] not in lst:
            lst.append(j["box"])
    out: dict[str, dict[str, Any]] = {}
    for p in held:
        came = (p.get("origin") or {}).get("box")
        if not came or came not in compiled["boxes"]:
            out[p["_id"]] = {"why": "ไม่รู้ว่างานนี้ออกมาจากกล่องไหน หรือกล่องนั้นไม่มีในผังแล้ว"}
            continue
        before = _upstream(compiled, came)
        choices = [b for b in passed.get(p["trace"], []) if b in before and compiled["boxes"][b].get("inputs")]
        if not choices:
            out[p["_id"]] = {"why": "เรื่องนี้ยังไม่เคยผ่านกล่องไหนก่อนกล่องที่ส่งมาพัก"}
            continue
        back = [r["box"] for src, lst in compiled["routes"].items() if src.split(":", 1)[0] == came for r in lst]
        out[p["_id"]] = {"choices": choices, "suggest": next((b for b in back if b in choices and b != came), None)}
    return out


def _redo_held(f: store.FactoryDB, compiled: dict[str, Any], gate: str, ids: list[str], box: str, port: str | None,
               by: str) -> dict[str, Any]:
    """↻ for pieces held on purpose: to box (port), on their own story, waiting for "▶" there"""
    spec = compiled["boxes"].get(box)
    if not spec:
        raise q.QueueError(422, "NO_SUCH_BOX", "ไม่มีกล่องนี้ในผัง")
    ports = [x["id"] for x in spec.get("inputs") or []]
    if port is None:
        if len(ports) != 1:
            raise q.QueueError(422, "PORT_NEEDED", f"กล่อง {spec['label']} มีช่องรับ {len(ports)} ช่อง · บอกช่องรับ (port) ด้วย")
        port = ports[0]
    elif port not in ports:
        raise q.QueueError(422, "NO_SUCH_PORT", f"กล่อง {spec['label']} ไม่มีช่องรับนี้")
    pkts = list(f.packets.find({**PARKED, "sink": True, "sink_port": f"{gate}:out", "_id": {"$in": ids}}).sort("created_at", 1))
    ways = redo_choices(f, compiled, pkts)
    stayed: list[dict[str, str]] = []
    go: list[dict[str, Any]] = []
    for p in pkts:
        w = ways.get(p["_id"])
        if _failed(p):
            stayed.append({"piece": p["_id"], "why": "งานพังกลับไปกล่องที่พังเอง: กด ↻ โดยไม่ต้องเลือกกล่อง"})
        elif not w or "why" in w:
            stayed.append({"piece": p["_id"], "why": (w or {}).get("why") or "ไม่มีเรื่องของงานนี้"})
        elif box not in w["choices"]:
            names = ", ".join(compiled["boxes"][b]["label"] for b in w["choices"])
            stayed.append({"piece": p["_id"], "why": f"เรื่องนี้ไม่ได้ผ่าน {spec['label']} ก่อนมาพัก · ส่งได้ที่: {names}"})
        else:
            go.append(p)

    def given(p: dict[str, Any]) -> dict[str, Any]:
        """what goes: to the box the one it came out of sends back to by a pipe (3.3 "กลับแก้ภาพ" → 3.1), what that pipe
        carries, the piece's own files (with why it was held, e.g. 3.2's verdict) · to any other box, what that box was
        given for this story the last time, so it does that job again (27 Nov 2026: 3.1 held the TILA picture again and
        its piece held only its reason.txt · 4.6's piece held only packet.json, 4.3 takes the picture with it)"""
        came = (p.get("origin") or {}).get("box")
        back_to = {r["box"] for src, lst in compiled["routes"].items() if src.split(":", 1)[0] == came for r in lst}
        if box not in back_to or box == came:
            j = f.jobs.find_one({"trace": p["trace"], "box": box}, {"inputs": 1}, sort=[("created_at", -1)])
            ins = (j or {}).get("inputs") or {}
            if len(ins.get(port) or []) == 1:
                old = f.packets.find_one({"_id": ins[port][0]}, {"items": 1, "data": 1, "hops": 1})
                if old:
                    return {"items": old.get("items") or [], "data": old.get("data"), "hops": old.get("hops") or {}}
        return {"items": p.get("items") or [], "data": p.get("data"), "hops": p.get("hops") or {}}

    def send_back(p: dict[str, Any], s) -> bool:
        left = f.packets.update_one({"_id": p["_id"], "moved_to": {"$exists": False}, "deleted": {"$ne": True}},
                                    {"$set": {"moved_to": box, "moved_at": q.now()}}, session=s).modified_count
        if not left:
            raise _Gone
        f.packets.insert_one({"_id": q.new_id("pk"), "run_id": None, "from_run": p.get("run_id"), "trace": p["trace"],
                              "copied_trace": p.get("copied_trace") or p["trace"], "origin": p.get("origin"),
                              **given(p), "route": f"{gate}:out>{box}:{port}", "drop_reason": SENT, "sent_in": box,
                              "redo_of_held": p["_id"], **_saved(p.get("path_saved")), "created_at": q.now()}, session=s)
        return True

    sent = already = 0
    for p in go:  # a transaction per piece: one sent a moment ago does not stop the others
        try:
            q.in_txn(f, lambda s, p=p: send_back(p, s))
            sent += 1
        except _Gone:
            already += 1
    _log(f, by, "redo", gate, sent, box, spec["label"])
    return {"jobs": sent, "to": {spec["label"]: sent} if sent else {}, "already": already, "stayed": stayed}


def redo_target(compiled: dict[str, Any], job: dict[str, Any] | None, failed: dict[str, Any]) -> tuple[str | None, str]:
    """(None, why not) or (the box, "") a failed piece can go back to: the box is still in the flow with the ports the
    job was given its files on, and the job had one piece per port (a batch a gate let out together would come back
    as one job per piece, so it is not split: it is said, and left in the store)."""
    spec = compiled["boxes"].get(failed["box"])
    if not spec:
        return None, "กล่องที่พังไม่มีในผังแล้ว"
    if not job:
        return None, "ไม่พบงานที่พัง"
    ins = job.get("inputs") or {}
    names = {x["id"] for x in spec.get("inputs") or []}
    if not ins or set(ins) - names:
        return None, "ขารับของกล่องนี้เปลี่ยนไปแล้ว"
    if any(len(ids) != 1 for ids in ins.values()):
        return None, "งานนี้รับหลายชิ้นรวมกันจากเกตเดียว ส่งกลับทีละชิ้นจะแตกชุด · ปล่อยชุดเดิมจากเกตก่อนหน้าแทน"
    return failed["box"], ""


def redo(db: Database, version_id: str, gate: str, ids: list[str] | _Every, *, by: str, box: str | None = None,
         port: str | None = None) -> dict[str, Any]:
    """"↻ ทำใหม่ที่ …": failed pieces kept in the 📥 กล่องเก็บของ gate go back to the way in of the box that failed,
    waiting for "▶" there (no run, no AI here). ids = these pieces; ALL = every failed piece it keeps. One job's
    pieces go back together as the job got them, on the job's own story; the pieces leave the store, once: pressed twice at
    the same moment, the second finds them gone ("already"). Not sent: that box or its ports are gone, the job had
    several pieces on one port, or the job is not found ("stayed", with why).
    box (item 196): pieces held on purpose (not failed) go to that box instead, on their story (_redo_held) · only with
    ids, never ALL · port only with box"""
    ids = _picked(ids)
    f = q.on_version(db, version_id)
    v = q._version(f, version_id)
    compiled = v["compiled"]
    if ((compiled.get("gates") or {}).get(gate) or {}).get("type") != "store":
        raise q.QueueError(422, "NOT_A_STORE", "ส่งกลับไปทำใหม่ได้เฉพาะงานที่อยู่ในกล่องเก็บของ")
    if box is not None:
        if ids is None:
            raise q.QueueError(422, "PICK_PIECES", "ส่งไปกล่องที่เลือกได้เฉพาะชิ้นที่เลือก (ids) ไม่ใช่ทั้งหมด")
        return _redo_held(f, compiled, gate, ids, box, port, by)
    if port is not None:
        raise q.QueueError(422, "PORT_WITHOUT_BOX", "บอกช่องรับ (port) ได้เมื่อเลือกกล่อง (box) เท่านั้น")
    find: dict[str, Any] = {**PARKED, "sink": True, "sink_port": f"{gate}:out"}
    if ids is not None:
        find["_id"] = {"$in": ids}
    by_job: dict[str, list[dict[str, Any]]] = {}
    for p in f.packets.find(find).sort("created_at", 1):
        fl = _failed(p)
        if fl:
            by_job.setdefault(fl["job"], []).append(p)
    jobs = {j["_id"]: j for j in f.jobs.find({"_id": {"$in": list(by_job)}}, {"inputs": 1, "run_id": 1, "box": 1, "trace": 1})}
    plan: list[tuple[str, dict[str, Any], list[dict[str, Any]]]] = []
    stayed: list[dict[str, str]] = []
    for jid, pkts in by_job.items():
        box, why = redo_target(compiled, jobs.get(jid), _failed(pkts[0]) or {})
        if box is None:
            stayed.append({"piece": pkts[0]["_id"], "why": why})
        else:
            plan.append((box, jobs[jid], pkts))
    given = [i for _, j, _ in plan for xs in j["inputs"].values() for i in xs]
    originals = {p["_id"]: p for p in f.packets.find({"_id": {"$in": given}})}

    def send_back(box: str, job: dict[str, Any], pkts: list[dict[str, Any]], s) -> bool:
        # leave the store first: a press a moment ago that moved any of them means this job went already
        left = f.packets.update_many({"_id": {"$in": [p["_id"] for p in pkts]}, "moved_to": {"$exists": False},
                                      "deleted": {"$ne": True}},
                                     {"$set": {"moved_to": box, "moved_at": q.now()}}, session=s).modified_count
        if left != len(pkts):
            raise _Gone
        # the story the job was on (phase 7 item 194, owner 26 Nov 2026: "เอาแบบ ก"): a job's pieces were all on its trace,
        # so they still go as one job; a new story id here made an AND "จับคู่" after the box wait for ever (the picture
        # of Part 2 sent back by ↻ never met its article at 4.1) · a new one only for a job from before traces were kept
        trace = job.get("trace") or q.new_id("tr")
        for port, (pid,) in job["inputs"].items():
            o = originals.get(pid)
            if o is None:  # the job's own packet is gone: the copy the store kept, without the failure mark
                o = {**pkts[0], "data": {k: x for k, x in (pkts[0].get("data") or {}).items() if k not in ("status", "failed")}}
            f.packets.insert_one({"_id": q.new_id("pk"), "run_id": None, "from_run": job.get("run_id"),
                                  "trace": trace, "copied_trace": o.get("copied_trace") or o.get("trace"),
                                  "origin": o.get("origin"), "items": o.get("items") or [], "data": o.get("data"),
                                  "hops": o.get("hops") or {}, "route": f"{gate}:out>{box}:{port}",
                                  "drop_reason": SENT, "sent_in": box, "redo_of": job["_id"], **_saved(o.get("path_saved")),
                                  "created_at": q.now()}, session=s)
        return True

    labels = {b: s["label"] for b, s in compiled["boxes"].items()}
    to: dict[str, int] = {}
    sent: dict[str, int] = {}
    already = 0
    for box, job, pkts in plan:  # a transaction per job: one sent a moment ago does not stop the others
        try:
            q.in_txn(f, lambda s, box=box, job=job, pkts=pkts: send_back(box, job, pkts, s))
        except _Gone:
            already += 1
            continue
        to[labels.get(box, box)] = to.get(labels.get(box, box), 0) + 1
        sent[box] = sent.get(box, 0) + 1
    for box, n in sent.items():
        _log(f, by, "redo", gate, n, box, labels.get(box, box))
    return {"jobs": sum(to.values()), "to": to, "already": already, "stayed": stayed}


class _Gone(Exception):
    """↻ ทำใหม่: the pieces of that job left the store a moment ago (another press): nothing of this job is sent."""


# --------------------------------------------------------------------------- where a run's pieces are (📍)
# Owner 26 Nov 2026: the run bar says how long, how many tokens and what failed, but not "ตอนที่รันจบ ชิ้นงานแต่ละชิ้น
# คาอยู่กล่องไหน" (ชิ้นที่ 1 อยู่ โรงงาน AAA · กรุ๊ป 3 · กล่อง 3.7), and a press on a piece takes the board to that box.
# Read from what the run keeps (its packets, jobs, gate holds), as they are now: a piece a later run already took on is
# no longer listed. A run of a group (10F) lists the pieces of every factory of its group.
MAX_WHERE = 300  # rows one answer lists (the rest are counted in "more")
# the kinds of rows, in the order the list shows them within a story (failed first: that is what needs a look)
WHERE_KINDS = ("failed", "held", "cancelled", "doing", "queued", "join", "gate", "parked", "sent", "store", "result")


def _group_path(flow: dict[str, Any] | None) -> dict[str, list[dict[str, str]]]:
    """node → the groups it sits in, outermost first, from the flow the run was published from."""
    nodes = {n["id"]: n for n in (flow or {}).get("nodes") or [] if isinstance(n, dict) and n.get("id")}
    out: dict[str, list[dict[str, str]]] = {}
    for nid, n in nodes.items():
        path: list[dict[str, str]] = []
        seen: set[str] = set()
        p = n.get("parent")
        while p and p in nodes and p not in seen:  # a broken file with a loop stops at the second visit
            seen.add(p)
            path.insert(0, {"id": p, "label": str(nodes[p].get("label") or p)})
            p = nodes[p].get("parent")
        out[nid] = path
    return out


def _run_where(db: Database, f: store.FactoryDB, run: dict[str, Any]) -> list[dict[str, Any]]:
    """The rows of one run: one per story and place (pieces of one story at one place, many pipe copies, are one row)."""
    from .factories import INBOX
    run_id, flow = run["_id"], run.get("name") or ""
    mine = q._version(f, run["version_id"], with_flow=True)
    latest = _latest(f) or mine
    compiled = latest["compiled"]  # the pipes as they are now, as 📦 on the boxes counts them
    routes = _open_routes(f, flow, compiled)
    stores = _stores(compiled)
    groups = _group_path(mine.get("flow"))
    named = {k: s.get("label", k) for c in (mine["compiled"], compiled) for part in ("boxes", "gates")
             for k, s in (c.get(part) or {}).items()}
    ports = {f"{b}:{p['id']}": p.get("name") or p["id"]
             for c in (mine["compiled"], compiled) for b, s in (c.get("boxes") or {}).items() for p in s.get("outputs") or []}
    # story numbers (ชิ้นที่): what was put in, in the order it was put in (one start makes them all in the same
    # millisecond, so the order they were written in, not their time), then the stories boxes made on the way
    order: dict[str, int] = {}
    for p in f.packets.find({"run_id": run_id, "origin": None}, {"trace": 1}):
        if p.get("trace"):
            order.setdefault(p["trace"], len(order) + 1)
    for row in f.packets.aggregate([{"$match": {"run_id": run_id}}, {"$group": {"_id": "$trace", "t": {"$min": "$created_at"}}},
                                    {"$sort": {"t": 1, "_id": 1}}]):
        if row["_id"]:
            order.setdefault(row["_id"], len(order) + 1)
    rows: dict[tuple[Any, ...], dict[str, Any]] = {}

    def add(kind: str, node: str, trace: str | None, *, why: str | None = None, to: list[str] | None = None,
            port: str | None = None, there: str | None = None, label: str | None = None) -> None:
        if trace and trace not in order:
            order[trace] = len(order) + 1
        key = (kind, there or flow, node, trace, why, port)
        r = rows.get(key)
        if r is None:
            r = rows[key] = {"n": order.get(trace or "", 0), "trace": trace, "flow": there or flow, "run_id": run_id,
                             "node": node, "label": label or named.get(node, node),
                             "groups": [] if there else groups.get(node, []), "kind": kind, "count": 0, "to": [],
                             **({"why": why} if why else {}), **({"port": port} if port else {})}
        r["count"] += 1
        for t in to or ():
            if t not in r["to"]:
                r["to"].append(t)

    fields = {"sink": 1, "sink_port": 1, "route": 1, "taken": 1, "sent_in": 1, "trace": 1, "drop_reason": 1, "data.จองคิว": 1}
    for p in f.packets.find({**PARKED, "run_id": run_id}, fields):
        if not _visible(p, routes):
            continue
        node, port, pending = _where(p, routes)
        if node in stores:
            add("store", node, p.get("trace"), why=claim_none_why(p.get("data")))
        elif pending:
            add("parked", node, p.get("trace"), why=p.get("drop_reason"), to=[named.get(d, d) for d, _ in pending])
        else:
            add("result", node, p.get("trace"), port=ports.get(f"{node}:{port}", port))
    # sent to another factory and not taken there yet (10F): it waits in that factory's 📥 ช่องรับ
    sent = list(f.packets.find({"run_id": run_id, "sent_to": {"$exists": True}, "deleted": {"$ne": True}}, {"sent_to": 1, "trace": 1}))
    if sent:
        inbox = store.central(db)[INBOX]
        waiting = {d["_id"] for d in inbox.find({"_id": {"$in": [p["sent_to"].get("id") for p in sent]}, "status": "waiting"}, {"_id": 1})}
        theirs: dict[str, dict[str, str]] = {}
        for p in sent:
            to = p["sent_to"]
            if to.get("id") not in waiting:
                continue
            if to["flow"] not in theirs:
                other = _factory(db, to["flow"])
                v = _latest(other) if other is not None else None
                theirs[to["flow"]] = {k: s.get("label", k) for k, s in (((v or {}).get("compiled") or {}).get("gates") or {}).items()}
            add("sent", to["inbox"], p.get("trace"), there=to["flow"], label=theirs[to["flow"]].get(to["inbox"], to["inbox"]))
    kinds = {"HELD": "held", "FAILED": "failed", "DEAD": "failed", "CANCELLED": "cancelled", "READY": "queued", "CLAIMED": "doing"}
    for j in f.jobs.find({"run_id": run_id, "status": {"$in": list(kinds)}}, {"box": 1, "status": 1, "trace": 1, "failed_to": 1}):
        if j["status"] in ("FAILED", "DEAD") and j.get("failed_to"):
            continue  # its files went out of "⚠ ทางของงานพัง": listed where they went
        add(kinds[j["status"]], j["box"], j.get("trace"))
    for b in f.join_buffers.find({"run_id": run_id}, {"box": 1, "trace": 1}):
        add("join", b["box"], b.get("trace"))
    for g in f.gate_held.find({"$or": [{"run_id": run_id}, {"runs": run_id}]}, {"gate": 1, "trace": 1, "traces": 1}):
        for t in [g["trace"]] if g.get("trace") else (g.get("traces") or [None]):
            add("gate", g["gate"], t)
    return list(rows.values())


def run_where(db: Database, run_id: str, limit: int = MAX_WHERE) -> dict[str, Any]:
    """📍 where each piece of this run (and of the other factories of its group) is now: {pieces: [{n (ชิ้นที่; 0 = not
    known), trace, flow, run_id, node, label, groups [{id, label}] outermost first, kind (one of WHERE_KINDS), count,
    to [labels of the boxes it waits for], why?, port?}], more}. This run's factory first, then story by story."""
    f = q.on_run(db, run_id)
    run = f.runs.find_one({"_id": run_id}, {"version_id": 1, "name": 1, "group": 1})
    if not run:
        raise q.QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    rows = _run_where(db, f, run)
    if run.get("group"):
        from .factories import group_of
        for x in group_of(db, run_id):
            try:
                g = q.on_run(db, x["run_id"])
            except q.QueueError:
                continue  # a factory of the group deleted since
            other = g.runs.find_one({"_id": x["run_id"]}, {"version_id": 1, "name": 1})
            if other:
                rows += _run_where(db, g, other)
    rank = {k: i for i, k in enumerate(WHERE_KINDS)}
    rows.sort(key=lambda r: (r["run_id"] != run_id, r["flow"], r["n"] or 10**9, rank.get(r["kind"], 99), r["label"]))
    return {"pieces": rows[:limit], "more": max(0, len(rows) - limit)}
