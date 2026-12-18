"""Editing a flow together (phase 7 item 6; design: docs/DESIGN-phase7.md section 6).

A flow opened to the team has one "room" on the owner's Server while anybody has it open. The room holds the
flow in memory; every open editor (the owner's ANVIL and the team web) calls sync about once a second:

    in:  cid (this open page) · epoch + since (what it has seen) · ops (its changes) · selected · want (locks)
    out: the changes of the others since then (or the whole flow) · who is here · who holds which lock

A change is a small op on one thing, last writer wins, field by field:

    {k: "node", id, set: {field: value}, unset: [field], new: true}   {k: "node", id, del: true}
    {k: "edge", id, v: {...} | null}

Ops are applied under one lock, so everybody sees them in the same order (rev). The room writes the flow into
the project's folder by itself a moment after the last change (what "บันทึกเองทันที" means). A file in the folder
changed by another program comes in as ops by "โปรแกรมอื่น".

Locks: whoever is working on a box's settings (AGENTS.md, scripts, panel, ports, its name) holds it; the others
may still drag it but not change or delete it. A lock ends with the editor closing, 30 s of silence, or 5 minutes
without a change. The owner may take a lock over ("ขอแก้แทน").

An op on a box with a library Agent also changes that Agent in the factory's library (all units are the same
Agent · each factory has a library of its own, phase 7 item 203: agents.py).
"""

from __future__ import annotations

import json
import threading
import time
import uuid
from collections import deque
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from pymongo.database import Database

from . import history
from . import store
from . import queue as q
from .bodies import LiveSync, TeamLiveSync

NODE_FIELDS = {"id", "kind", "parent", "label", "detail", "x", "y", "w", "h", "collapsed", "inputs", "outputs", "executor", "trigger", "notes",
               "concurrency", "ai_lock", "requires", "gate", "on_fail", "sticker", "picture_hours"}
FREE_FIELDS = {"x", "y", "parent"}  # moving a box is allowed while someone else has its settings open
COLORS = ["#2f7ed8", "#d9483b", "#2e9e5b", "#c77d0a", "#8e4ec6", "#0e9aa7", "#d6336c", "#5c7c1f"]
MAX_LOG = 5000
MAX_OP_BYTES = 6 * 1024 * 1024
HEARTBEAT = 30      # seconds without a sync: that person left, their locks end
IDLE_LOCK = 300     # seconds without a change: the lock ends
QUIET = 1.2         # write the folder this long after the last change …
MAX_WAIT = 5.0      # … or at least this often while changes keep coming
CHECK_FOLDER = 3.0  # how often the folder is compared for changes by other programs
FORGET = 60.0       # a room nobody has open is dropped after this (the next one starts from the folder)


class Room:
    def __init__(self, name: str, folder: Path, flow: dict[str, Any], stamp: str):
        self.name, self.folder, self.stamp = name, folder, stamp
        self.epoch = uuid.uuid4().hex[:12]
        self.rev = 0
        self.meta = {k: v for k, v in flow.items() if k not in ("nodes", "edges")}
        self.nodes: dict[str, dict[str, Any]] = {n["id"]: n for n in flow.get("nodes") or [] if isinstance(n, dict) and n.get("id")}
        self.edges: dict[str, dict[str, Any]] = {e["id"]: e for e in flow.get("edges") or [] if isinstance(e, dict) and e.get("id")}
        self.log: deque[dict[str, Any]] = deque(maxlen=MAX_LOG)
        self.people: dict[str, dict[str, Any]] = {}
        self.locks: dict[str, dict[str, Any]] = {}
        self.notes: dict[str, list[dict[str, Any]]] = {}
        self.dirty, self.changed_at, self.written_at, self.checked_at = False, 0.0, 0.0, time.time()
        self.empty_since = time.time()
        self.error: str | None = None
        # ประวัติการแก้ (phase 7 item 7): written to Mongo by the tick, not while people wait
        self.labels: dict[str, str] = {i: str(n.get("label") or i) for i, n in self.nodes.items()}
        self.words: list[tuple[str, str, list[dict[str, Any]]]] = []
        self.point_checked = time.time()
        self.next_author: str | None = None  # who wrote the folder next (a save that did not come through the room)
        # a change of the AI tool waiting for the folder (toolchange.py): called once the room has written it
        self.on_written: dict[str, Callable[[], Any]] = {}
        # (member, page) → {Agent id: the versions that page's own saves went through} (_agent_in, item 189 step 2ก)
        self.made: dict[tuple[str, str], dict[str, list[str]]] = {}
        # everything above is read and changed only while holding this (phase 7 item 148)
        self.lock = threading.RLock()

    def flow(self) -> dict[str, Any]:
        return {**self.meta, "name": self.name, "nodes": list(self.nodes.values()), "edges": list(self.edges.values())}

    def color(self) -> str:
        used = [p["color"] for p in self.people.values()]
        return min(COLORS, key=lambda c: (used.count(c), COLORS.index(c)))

    def add(self, op: dict[str, Any], cid: str, who: str) -> None:
        self.rev += 1
        self.log.append({**op, "rev": self.rev, "by": cid, "who": who})

    # ---- locks
    def keys_of(self, node: dict[str, Any]) -> list[str]:
        aid = ((node.get("executor") or {}).get("agent") or {}).get("id")
        return [node["id"]] + ([f"agent:{aid}"] if aid else [])

    def holder(self, node: dict[str, Any], cid: str) -> dict[str, Any] | None:
        """Someone else's lock on this box, if any."""
        for k in self.keys_of(node):
            lock = self.locks.get(k)
            if lock and lock["cid"] != cid:
                return lock
        return None

    def touch(self, node: dict[str, Any], cid: str, t: float) -> None:
        for k in self.keys_of(node):
            if self.locks.get(k, {}).get("cid") == cid:
                self.locks[k]["touched"] = t

    def note(self, cid: str, note: dict[str, Any]) -> None:
        self.notes.setdefault(cid, []).append(note)


# Locks (phase 7 item 148). One lock for every room made one room writing its folder (compile, write, every file
# read and hashed) wait for the others, and every member's sync of every flow waited behind it.
# - _lock: only the list of rooms (_rooms), held for a moment and never while waiting for another lock
# - room.lock: one room's state; may take the project lock inside it (never the other way round)
_rooms: dict[str, Room] = {}
_lock = threading.RLock()

# 🚪 pages the owner sent out of a flow for a while (kick, owner 26 Nov 2026: "เวลานายแก้ผัง นายจะทำผ่าน script …
# นายก้ใช้ scrip นั่นแหละเตะ"): a script that changes a flow sends out whoever has it open instead of waiting for them
# to close it, so an old copy on their screen cannot write back over the change. Kept outside the rooms (a room
# nobody is in ends after FORGET; the page must still be told), under its own lock:
# - (flow, cid) → (until, why): that open page · a member's (flow, member id) too, so a new tab waits the same
_out: dict[tuple[str, str], tuple[float, str]] = {}
_out_lock = threading.Lock()
KICK_MINUTES_MAX = 30


@contextmanager
def _held(name: str):
    """The room of this flow, locked (None when there is none). A room ended meanwhile is not handed out."""
    while True:
        with _lock:
            room = _rooms.get(name)
        if room is None:
            yield None
            return
        with room.lock:
            if _rooms.get(name) is room:
                yield room
                return


def _load(db: Database, name: str, folder: Path, project_lock: Any) -> Room:
    from .agents import resolve
    from .projects import read_project, stamp
    with project_lock:
        flow = read_project(db, folder)["flow"]
        st = stamp(folder)["stamp"]
    return Room(name, folder, resolve(store.for_flow(db, name), {**flow, "name": name}), st)


def _room(db: Database, name: str, folder: Path, project_lock: Any) -> Room:
    """The room of this flow, opened from its folder if there is none (read without holding any room's lock)."""
    with _lock:
        room = _rooms.get(name)
    if room is not None and room.folder == folder:
        return room
    new = _load(db, name, folder, project_lock)
    with _lock:
        room = _rooms.get(name)
        if room is not None and room.folder == folder:
            return room  # another sync opened it meanwhile
        room = _rooms[name] = new
    history.point(db, name, room.flow())  # what it was when the room opened
    return room


NO_REV_WHY = ("ยังไม่ได้บันทึก: หน้านี้เป็นรุ่นเก่า ไม่ได้บอกว่าแก้จาก Agent รุ่นไหน (executor.agent.rev) "
              "· เปิดหน้าใหม่ (กด F5) แล้วแก้อีกครั้ง")


def _stale_why(name: str) -> str:
    return (f"Agent {name} ในคลังเปลี่ยนไปแล้ว (มีคนแก้หลังจากที่หน้านี้อ่าน) · กล่องใช้รุ่นล่าสุดในคลัง "
            "คำที่พิมพ์ไว้ยังไม่ได้บันทึก ดูรุ่นใหม่ก่อน แล้วค่อยแก้อีกครั้ง")


def _same_def(a: Any, b: Any) -> bool:
    return json.dumps(a, sort_keys=True, ensure_ascii=False) == json.dumps(b, sort_keys=True, ensure_ascii=False)


def _agent_in(db: Database, room: Room, cur: dict[str, Any] | None, node: dict[str, Any], who: dict[str, Any],
              cid: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """A screen's change of the executor of a box that holds a library Agent (phase 7 item 189 step 2ก). The library
    is what runs, and every room shows it (resolve · _agents_changed): a copy a screen held from before someone
    changed the Agent must not be written over the newer one. So the change says the version it was made from
    (executor.agent.rev, which the box holds with its copy):
      - the Agent just put on the box: the library's copy, not the screen's (an Agent from a shelf loaded long ago,
        Codex) · an id the library does not have: a member's box brings it in
      - the Agent's name and settings as the library has them: nothing of the Agent changed
      - made from another version than the library's now: not taken (stale: the box keeps the library's)
      - made from the library's version: a member's goes into the library here; the owner's page writes the library
        itself (PUT /api/flows/<name>/agents/<id> with the same base), the room holds it meanwhile.
    Returns (the executor the box keeps, None) or (None, why not: {why, keep?, stale?, agent?: the library's copy to
    put on the box instead}). A box kept with another version than the library's (sent with an old rev, nothing of
    it changed) is told to _agents_changed: the tick gives every screen of the room the library's version, the
    sender's too (its own ops never come back to it).

    A page that goes on typing sends its next change before the new version of its last one reaches it: made from a
    version this same page's own saves went through, while nobody else wrote the Agent since, is made from the
    library's (room.made[(member, page)]: {agent id: the versions its saves went through, the last = the library's
    after them}; by member too: a page's cid is what the page says)."""
    from .agent_refs import agent_rev, box_agent, ref_of
    from .agents import LOCK, AgentError, OldNotKept, create, update
    ex = node["executor"]
    ref = ex["agent"]
    aid = ref["id"]
    d = {k: v for k, v in ex.items() if k != "agent"}
    name = str(ref.get("name") or aid)
    db = store.for_flow(db, room.name)  # the factory's own library (item 203)
    with LOCK:  # read, decide and write the library as one (agents.LOCK)
        a = db.agents.find_one({"_id": aid}, {"def": 1, "name": 1})
        if a is None:
            if who["boss"]:
                return ex, None  # the owner's page moves an Agent into the library itself (useLibrary), as before
            try:
                a = create(db, {"id": aid, "name": name, "category": "", "total": 1, "def": d})
            except AgentError as e:
                return None, {"why": str(e)}
            return ref_of(aid, a), None
        now = agent_rev(a["name"], a["def"])
        same = a["name"] == name and _same_def(d, a["def"])
        if (box_agent(cur) if cur else None) != aid:
            if not same:
                return None, {"why": f"ใช้ Agent {a['name']} ตามที่อยู่ในคลัง (รุ่นล่าสุด)", "agent": ref_of(aid, a)}
            if ref.get("rev") != now:
                _changed_here.add(aid)
            return ex, None
        if same:
            if ref.get("rev") != now:
                _changed_here.add(aid)
            return ex, None
        if who["boss"]:
            # the owner's page writes the library itself, with its base (PUT /api/agents): checked there. The room holds
            # the copy meanwhile, as the version it will be once in the library: the same as the library's after the
            # save goes in (nothing to give the boxes then); a save refused leaves a version the library never had,
            # so a member's change made from it is refused, and the folder's copy does not win (api._sync_agents)
            return {**ex, "agent": {**ref, "rev": agent_rev(name, d)}}, None
        if not isinstance(ref.get("rev"), str):
            return None, {"why": NO_REV_WHY}
        made = room.made.setdefault((str(who["id"]), cid), {})
        mine = made.get(aid) or []
        if ref["rev"] != now and not (ref["rev"] in mine and mine[-1] == now):
            return None, {"why": _stale_why(a["name"]), "stale": True}
        try:
            update(db, aid, {"def": d, "name": name, "base": now})  # tells _agents_changed itself
        except OldNotKept as e:
            return None, {"why": str(e), "keep": True}
        except AgentError as e:
            return None, {"why": str(e)}
        made[aid] = [*(mine if mine and mine[-1] == now else [now]), agent_rev(name, d)][-20:]
        return ex, None


# Agents a room kept with another version than the library's (_agent_in): the tick gives the boxes the library's
_changed_here: set[str] = set()
LIBRARY_CID, LIBRARY_WHO = "library", "คลัง Agent"  # who an op of _agents_changed is by (not "": that is a file, came_in)


def _agents_changed(db: Database) -> None:
    """Every box of every open room that holds an Agent changed in the library (agents.changed) gets the library's
    copy and version, as an op everybody in the room gets (phase 7 item 189 step 2ก: before this a room kept the
    copy it had, and a screen or the room's own folder wrote it back over the newer one). Each room reads the library
    itself while holding its lock (room.lock → the library), so two changes told out of order still end on the
    newest (Codex 21 Nov 2026). Called by the tick, holding no lock."""
    from .agents import changed
    global _changed_here
    ids, _changed_here = changed() | _changed_here, set()
    if not ids:
        return
    with _lock:
        rooms = list(_rooms.values())
    try:
        _give_rooms(db, rooms, ids)
    except Exception:
        _changed_here |= ids  # the library could not be read: tried again next round (Codex 22 Nov 2026)
        raise


def _give_rooms(db: Database, rooms: list[Room], ids: set[str]) -> None:
    from .agent_refs import box_agent, ref_of
    t = time.time()
    for room in rooms:
        with room.lock:
            mine = {oid: aid for oid, n in room.nodes.items() if n.get("kind") == "box" and (aid := box_agent(n)) in ids}
            if not mine:
                continue
            lib = {a["_id"]: a for a in store.for_flow(db, room.name).agents.find(
                {"_id": {"$in": sorted(set(mine.values()))}}, {"def": 1, "name": 1})}
            for oid, aid in mine.items():
                if aid not in lib:
                    continue  # taken out of the library: the box keeps the copy it has
                ex = ref_of(aid, lib[aid])
                n = room.nodes[oid]
                if n.get("executor") != ex:
                    room.nodes[oid] = {**n, "executor": ex}
                    room.add({"k": "node", "id": oid, "set": {"executor": ex}, "unset": []}, LIBRARY_CID, LIBRARY_WHO)
                    room.dirty, room.changed_at = True, t


def _apply(db: Database, room: Room, op: Any, cid: str, who: dict[str, Any], t: float) -> dict[str, Any] | None:
    """One op; returns a fix (what the thing really is, and why) when it was refused."""
    if not isinstance(op, dict) or not isinstance(op.get("id"), str):
        return None
    oid, kind = op["id"], op.get("k")
    if len(json.dumps(op, ensure_ascii=False)) > MAX_OP_BYTES:
        return {"k": kind, "id": oid, "v": (room.nodes if kind == "node" else room.edges).get(oid), "why": "การแก้นี้ใหญ่เกินกำหนด"}
    if kind == "edge":
        if op.get("v") is None:
            if room.edges.pop(oid, None) is not None:
                room.add({"k": "edge", "id": oid, "v": None}, cid, who["name"])
            else:
                return None
        elif isinstance(op["v"], dict):
            room.edges[oid] = {**op["v"], "id": oid}
            room.add({"k": "edge", "id": oid, "v": room.edges[oid]}, cid, who["name"])
        else:
            return None
        room.dirty, room.changed_at = True, t
        return None
    if kind != "node":
        return None
    cur = room.nodes.get(oid)
    if op.get("del"):
        if cur is None:
            return None
        lock = room.holder(cur, cid)
        if lock:
            return {"k": "node", "id": oid, "v": cur, "why": f"ลบไม่ได้: {lock['name']} กำลังแก้กล่องนี้อยู่"}
        del room.nodes[oid]
        room.add({"k": "node", "id": oid, "del": True}, cid, who["name"])
        room.dirty, room.changed_at = True, t
        return None
    fields = {k: v for k, v in (op.get("set") or {}).items() if k in NODE_FIELDS and k != "id"}
    unset = [k for k in (op.get("unset") or []) if k in NODE_FIELDS and k not in ("id", "kind")]
    if cur is None:
        if not op.get("new") or fields.get("kind") not in ("box", "group", "gate", "sticker"):
            return {"k": "node", "id": oid, "v": None, "why": "สิ่งนี้ถูกคนอื่นลบไปแล้ว"}
        next_node = {"id": oid, **fields}
    else:
        settings = {k for k in [*fields, *unset] if k not in FREE_FIELDS}
        lock = room.holder(cur, cid) if settings else None
        if lock:
            return {"k": "node", "id": oid, "v": cur, "why": f"{lock['name']} กำลังแก้กล่องนี้อยู่ แก้ไม่ได้ตอนนี้"}
        next_node = {k: v for k, v in {**cur, **fields}.items() if k not in unset}
    if cur is not None and isinstance(fields.get("executor"), dict) and not fields["executor"].get("agent"):
        if not _remember_box(db, room.name, oid, cur.get("executor"), next_node.get("executor"), who["name"]):
            return {"k": "node", "id": oid, "v": cur, "why": NOT_KEPT_WHY, "keep": True}
    refused: dict[str, Any] | None = None
    ex = fields.get("executor")
    if isinstance(ex, dict) and isinstance(ex.get("agent"), dict) and isinstance(ex["agent"].get("id"), str):
        kept, refused = _agent_in(db, room, cur, next_node, who, cid)
        if kept is not None:
            fields["executor"] = next_node["executor"] = kept
        else:
            # the Agent's part is not taken; what came with it (a name, a place) is (Codex 21 Nov 2026)
            lib_ex = refused.pop("agent", None)
            if lib_ex is not None:
                fields["executor"] = next_node["executor"] = lib_ex
            else:
                del fields["executor"]
                if cur is not None and "executor" in cur:
                    next_node["executor"] = cur["executor"]
                else:
                    next_node.pop("executor", None)
            if cur is None and lib_ex is None:
                return {"k": "node", "id": oid, "v": None, **refused}
            if not fields and not unset:
                return {"k": "node", "id": oid, "v": cur, **refused}
    room.nodes[oid] = next_node
    room.touch(next_node, cid, t)
    room.add({"k": "node", "id": oid, "set": fields, "unset": unset, **({"new": True} if cur is None else {})}, cid, who["name"])
    room.dirty, room.changed_at = True, t
    return {"k": "node", "id": oid, "v": next_node, **refused} if refused else None


# 🛡 Kept nowhere (Codex 21 Nov 2026: a save the screen was told went in, its old version in memory only, lost when
# the Server stopped): the change is not taken yet; the screen keeps what was typed and sends it again (keep).
NOT_KEPT_WHY = "ยังบันทึกไม่ได้: Server จดประวัติรุ่นเก่าไม่ได้ (ฐานข้อมูลและดิสก์) · คำที่พิมพ์ยังอยู่บนจอ ระบบจะส่งซ้ำเอง อย่าเพิ่งปิดหน้านี้"


def _remember_box(db: Database, name: str, box: str, before: Any, after: Any, by: str) -> bool:
    """🛡 what a box without a library Agent had is old from now on (past.py; an Agent's: agents.update). What the
    database does not take now, past.py keeps in its file and writes again (the tick), and the AI tool is refused
    until it has. False: kept nowhere (NOT_KEPT_WHY)."""
    from . import store
    from .past import remember
    return remember(store.for_flow(db, name), "box", box, before, after, by)


def _remember_flow(db: Database, name: str, before: dict[str, dict[str, Any]], after: dict[str, dict[str, Any]], by: str) -> None:
    """A whole flow that came in (a file of another program, going back): what its boxes without a library Agent
    had is old from now on, as when edited on a screen (Codex 21 Nov 2026: a script put old rules back over the
    boxes). It cannot be refused (the folder has it already): kept nowhere waits in memory, and is said."""
    for oid, node in after.items():
        cur = before.get(oid)
        ex = node.get("executor")
        if cur is not None and isinstance(ex, dict) and not ex.get("agent") and cur.get("executor") != ex:
            if not _remember_box(db, name, oid, cur.get("executor"), ex, by):
                print(f"[anvil] old versions of box {oid} ({name}) kept in memory only", flush=True)


@contextmanager
def opened(db: Database, name: str, folder: Path, project_lock: Any):
    """The room of this flow, opened from its folder when nobody has it open, held locked (toolchange.py: a change
    of the AI tool goes in through the room, so everybody with the flow open sees it at once)."""
    while True:
        room = _room(db, name, folder, project_lock)
        with room.lock:
            if _rooms.get(name) is room:  # not ended meanwhile
                yield room
                return


def put_checked(room: Room, ops: list[dict[str, Any]], cid: str, who: str) -> None:
    """Ops toolchange.py has already checked (what was read, locks, the library written by itself): into the room as
    they are, every kind (a box's fields · a new box · a box away · a pipe, item 189 step 3). Not _apply: that writes
    the library (_agent_ok), which a change of the tool does first itself. Holding room.lock."""
    t = time.time()
    for op in ops:
        oid = op["id"]
        if op["k"] == "edge":
            if op["v"] is None:
                if room.edges.pop(oid, None) is not None:
                    room.add({"k": "edge", "id": oid, "v": None}, cid, who)
            else:
                room.edges[oid] = {**op["v"], "id": oid}
                room.add({"k": "edge", "id": oid, "v": room.edges[oid]}, cid, who)
        elif op.get("del"):
            if room.nodes.pop(oid, None) is not None:
                room.add({"k": "node", "id": oid, "del": True}, cid, who)
        else:
            cur = room.nodes.get(oid)
            fields, unset = op["set"], op.get("unset") or []
            room.nodes[oid] = {k: v for k, v in {**(cur or {"id": oid}), **fields}.items() if k not in unset}
            room.labels[oid] = str(room.nodes[oid].get("label") or oid)
            room.add({"k": "node", "id": oid, "set": fields, "unset": unset, **({"new": True} if cur is None else {})}, cid, who)
    room.dirty, room.changed_at = True, t


def write_now(db: Database, room: Room, project_lock: Any) -> str | None:
    """Write the room's flow into the folder now (holding room.lock), even when the room thinks it is written (a
    change put back after the Server stopped). Why it could not, or None."""
    room.dirty = True
    _write(db, room, project_lock)
    return room.error


# 🧰 A change of the AI tool, in the flow file itself (Codex 21 Nov 2026): the folder written with the change in it,
# and the Server stopped before its record (toolchange.change_requests) said so; after the stop the boxes alone cannot
# say whether it went in and someone changed them after, or never went in. {record id: [its boxes]}, the last few;
# a file of another program or a going back that changes one of those boxes or pipes takes its mark away (_diff_in).
TOOL_MARKS, KEEP_MARKS = "tool_changes", 20


def mark(room: Room, key: str, boxes: list[str], still_open: set[str]) -> None:
    """Holding room.lock, with the change in the room: the next write of the folder carries the mark. The marks of
    records `still_open` all stay (one cut off would make a change the folder has look like one it never had,
    Codex 21 Nov 2026); of the finished ones only the last few, KEEP_MARKS in all."""
    marks = dict(room.meta.get(TOOL_MARKS) or {})
    marks.pop(key, None)
    marks[key] = sorted(boxes)
    keep = still_open | {key}
    extra = len(marks) - KEEP_MARKS
    for k in list(marks):
        if extra <= 0:
            break
        if k not in keep:
            del marks[k]
            extra -= 1
    room.meta[TOOL_MARKS] = marks


def marked(room: Room, key: str) -> bool:
    marks = room.meta.get(TOOL_MARKS)
    return isinstance(marks, dict) and key in marks


def came_in(room: Room, rev: int) -> list[dict[str, Any]]:
    """The ops after `rev` that no editor sent: a file of another program (_merge_folder, which goes in first when
    the room writes) or a going back (restore). Holding room.lock."""
    return [op for op in _since(room, rev) if not op.get("by")]


def _since(room: Room, rev: int) -> list[dict[str, Any]]:
    out = []
    for op in reversed(room.log):
        if op["rev"] <= rev:
            break
        out.append(op)
    return out[::-1]


def open_boxes(skip: str) -> dict[str, dict[str, list[str]]]:
    """{flow: {agent id: [box ids]}} of every room open now but `skip` (an Agent just put on a box there is not in its
    folder yet; toolchange.py says who uses an Agent). Without taking their locks: list() of a dict is one step
    for Python, and the caller holds agents.LOCK, never inside a room.lock (the order is room.lock → agents.LOCK)."""
    from .agent_refs import box_agent
    with _lock:
        rooms = [(n, r) for n, r in _rooms.items() if n != skip]
    out: dict[str, dict[str, list[str]]] = {}
    for name, room in rooms:
        ids = out.setdefault(name, {})
        for n in list(room.nodes.values()):
            aid = box_agent(n) if n.get("kind") == "box" else None
            if aid:
                ids.setdefault(aid, []).append(str(n.get("id")))
    return out


def boxes_now(name: str) -> dict[str, list[dict[str, str]]] | None:
    """The boxes of this factory's room holding each Agent now, {agent id: [{id, label}]} as agents.in_boxes (None:
    no room open): what ลบ in the library asks right before it deletes (phase 7 item 203). Without the room's lock,
    as open_boxes: the caller holds agents.LOCK."""
    from .agents import in_boxes
    with _lock:
        room = _rooms.get(name)
    return None if room is None else in_boxes({"nodes": list(room.nodes.values())})


WIPE_MIN = 5  # a flow this small may be cleared at once
WIPE_WHY = "ไม่รับ: ลบเกือบทั้งผังในครั้งเดียว (กันผังหาย) · ถ้าตั้งใจลบ ให้ลบทีละส่วน"


def _wipes(room: Room, ops: list[Any]) -> bool:
    """Does this one request delete (nearly) every box, group and gate of the flow?"""
    if len(room.nodes) < WIPE_MIN:
        return False
    gone = {o["id"] for o in ops if isinstance(o, dict) and o.get("k") == "node" and o.get("del") and o.get("id") in room.nodes}
    return len(gone) >= WIPE_MIN and len(gone) >= 0.8 * len(room.nodes)


def sync(db: Database, name: str, folder: Path, who: dict[str, Any], body: TeamLiveSync, project_lock: Any) -> dict[str, Any]:
    """who = {id, name, side, edit (may change things), boss}. body = a member's TeamLiveSync, or the owner's LiveSync
    (with takeover), checked by bodies.py. See the top of this file."""
    cid = body.cid
    t = time.time()
    _not_sent_out(name, cid, who, t)
    while True:
        room = _room(db, name, folder, project_lock)
        with room.lock:
            if _rooms.get(name) is room:  # not ended meanwhile
                return _sync(db, room, name, who, body, cid, t)


def _sync(db: Database, room: Room, name: str, who: dict[str, Any], body: TeamLiveSync, cid: str, t: float) -> dict[str, Any]:
    """sync, holding room.lock."""
    p = room.people.get(cid)
    if p is None:
        p = room.people[cid] = {"cid": cid, "who": who["id"], "name": who["name"], "side": who["side"], "color": room.color(), "selected": []}
    p["seen"] = t
    p["selected"] = list(body.selected)[:200]  # shown to the others: the first 200 are plenty
    room.empty_since = t
    epoch, since = body.epoch, body.since
    # what the others did, before this page's own changes go in (they are the newest of this round)
    ops: list[dict[str, Any]] | None = None
    if epoch == room.epoch and isinstance(since, int) and 0 <= since <= room.rev and (since == room.rev or (room.log and room.log[0]["rev"] <= since + 1)):
        ops = [o for o in room.log if o["rev"] > since and o["by"] != cid]
    fix: list[dict[str, Any]] = []
    if who["edit"]:
        ops_in = list(body.ops)
        if _wipes(room, ops_in):
            # (10 Nov 2026 a page switching to a new empty factory sent "delete everything" to the one it left,
            # and the news factory lost every box) one page taking away nearly the whole flow in one go is
            # not taken: everything stays as it is, and that page is told so
            fix += [{"k": o.get("k"), "id": o["id"], "v": (room.nodes if o.get("k") == "node" else room.edges).get(o["id"])}
                    for o in ops_in if isinstance(o, dict) and isinstance(o.get("id"), str)]
            if fix:
                fix[0]["why"] = WIPE_WHY
            ops_in = []
        if ops_in and t - room.point_checked >= 30:  # every 10 minutes of work: the flow as it was before this change
            room.point_checked = t
            if history.due(db, name):
                history.point(db, name, room.flow())
        for op in ops_in:
            try:
                words = history.describe(op, room.nodes, room.edges, room.labels) if isinstance(op, dict) else []
            except (AttributeError, TypeError):
                words = []
            f = _apply(db, room, op, cid, who, t)
            if f:
                fix.append(f)
            elif words:
                room.words.append((who["name"], who["side"], words))
    notes = room.notes.pop(cid, [])
    # locks: what this page wants now; one that was just taken from it is not asked for again
    want = set(body.want) if who["edit"] else set()
    want -= {n["key"] for n in notes if n.get("key")}
    for key, lock in list(room.locks.items()):
        if lock["cid"] == cid and key not in want:
            del room.locks[key]
    for key in sorted(want)[:50]:
        if key not in room.locks:
            room.locks[key] = {"cid": cid, "name": who["name"], "color": p["color"], "since": t, "touched": t}
    take = body.takeover if isinstance(body, LiveSync) else None
    if who["boss"] and take is not None and take in room.locks and room.locks[take]["cid"] != cid:
        room.note(room.locks[take]["cid"], {"type": "lock_lost", "key": take, "text": "หัวหน้าขอแก้แทน กล่องนี้ล็อกให้หัวหน้าแล้ว"})
        room.locks[take] = {"cid": cid, "name": who["name"], "color": p["color"], "since": t, "touched": t}
    out: dict[str, Any] = {
        "epoch": room.epoch, "rev": room.rev, "fix": fix, "notes": notes, "me": {"color": p["color"]},
        "people": [{k: x[k] for k in ("cid", "name", "side", "color", "selected")} for x in room.people.values()],
        "locks": [{"key": k, "cid": x["cid"], "name": x["name"], "color": x["color"]} for k, x in room.locks.items()],
        "can_edit": who["edit"],
        **({"error": room.error} if room.error else {}), **({"stamp": room.stamp} if who["boss"] else {}),
    }
    if ops is None:
        out["doc"] = {"nodes": list(room.nodes.values()), "edges": list(room.edges.values())}
    else:
        out["ops"] = [{k: v for k, v in o.items() if k != "by"} for o in ops]
    return out


# ---------------------------------------------------------------- the folder

def _diff_in(db: Database, room: Room, flow: dict[str, Any], t: float, who: str = "โปรแกรมอื่น", log: bool = True) -> int:
    """A whole flow (the folder changed by another program, or going back to a point): into the room as ops."""
    n = 0
    now_nodes = {x["id"]: x for x in flow.get("nodes") or [] if isinstance(x, dict) and x.get("id")}
    _remember_flow(db, room.name, room.nodes, now_nodes, who)
    now_edges = {x["id"]: x for x in flow.get("edges") or [] if isinstance(x, dict) and x.get("id")}
    if log:
        words = history.words_between(room.flow(), flow)
        if words:
            room.words.append((who, "boss" if who == "หัวหน้า" else "", words))
    hit: set[str] = set()
    for oid in list(room.nodes):
        if oid not in now_nodes:
            del room.nodes[oid]
            room.add({"k": "node", "id": oid, "del": True}, "", who)
            hit.add(oid)
            n += 1
    for oid, node in now_nodes.items():
        cur = room.nodes.get(oid)
        if cur == node:
            continue
        s = {k: v for k, v in node.items() if k != "id" and (cur is None or cur.get(k) != v)}
        u = [k for k in (cur or {}) if k not in node]
        room.nodes[oid] = node
        room.add({"k": "node", "id": oid, "set": s, "unset": u, **({"new": True} if cur is None else {})}, "", who)
        hit.add(oid)
        n += 1
    for oid in list(room.edges):
        if oid not in now_edges:
            del room.edges[oid]
            room.add({"k": "edge", "id": oid, "v": None}, "", who)
            hit.add(f"edge:{oid}")
            n += 1
    for oid, edge in now_edges.items():
        if room.edges.get(oid) != edge:
            room.edges[oid] = edge
            room.add({"k": "edge", "id": oid, "v": edge}, "", who)
            hit.add(f"edge:{oid}")
            n += 1
    marks = room.meta.get(TOOL_MARKS)  # a mark names boxes by id, pipes as "edge:<id>" (toolchange._marks)
    if isinstance(marks, dict) and any(set(b) & hit for b in marks.values()):  # the folder no longer shows they went in
        room.meta[TOOL_MARKS] = {k: b for k, b in marks.items() if not set(b) & hit}
    return n


def _merge_folder(db: Database, room: Room, project_lock: Any, t: float) -> None:
    from .agents import resolve
    from .projects import read_project, stamp
    with project_lock:
        now = stamp(room.folder)["stamp"]
        if not now or now == room.stamp:
            room.checked_at = t
            return
        flow = read_project(db, room.folder)["flow"]
    room.stamp = now
    room.checked_at = t
    who, room.next_author = room.next_author or "โปรแกรมอื่น", None
    _diff_in(db, room, resolve(store.for_flow(db, room.name), {**flow, "name": room.name}), t, who)


def _write(db: Database, room: Room, project_lock: Any) -> None:
    from .compile import compile_flow
    from .projects import stamp, write_project
    t = time.time()
    try:
        flow = room.flow()
        if any(i["code"] in ("NOT_OBJECT", "SCHEMA", "SHAPE") for i in compile_flow(flow)["issues"]):
            raise ValueError("ผังเสียรูปแบบ")
        with project_lock:
            if stamp(room.folder)["stamp"] != room.stamp:  # another program got there first: its changes come in first
                _merge_folder(db, room, project_lock, t)
                flow = room.flow()
            r = write_project(db, room.folder, flow)
        room.stamp, room.dirty, room.written_at, room.error = r["stamp"], False, t, None
    except Exception as e:  # noqa: BLE001 (the room keeps the work; everybody is told, the next tick tries again)
        room.error = f"บันทึกลงโฟลเดอร์ไม่ได้: {e}"
        room.written_at = t
        print(f"[anvil] live {room.name}: {e!r}", flush=True)
        return
    waiting, room.on_written = room.on_written, {}
    for key, then in waiting.items():
        try:
            then()
        except Exception as e:  # noqa: BLE001 (sent again, the change finishes then: toolchange._settle)
            print(f"[anvil] live {room.name}: after writing {key}: {e!r}", flush=True)


def _write_words(db: Database, room: Room) -> None:
    words, room.words = room.words, []
    for who, side, entries in words:
        history.record(db, room.name, who, side, entries)


def tick(db: Database, project_lock: Any) -> None:
    """Every second: people who left, locks that ended, the folder written and checked."""
    from . import past
    t = time.time()
    if past.due():
        past.flush()
    try:
        _agents_changed(db)
    except Exception as e:  # noqa: BLE001 (the rooms must go on; the next change of the Agent tells them again)
        print(f"[anvil] Agents changed in the library: {e!r}", flush=True)
    with _lock:
        rooms = list(_rooms.items())
    for name, room in rooms:
        with room.lock:
            for cid, p in list(room.people.items()):
                if t - p["seen"] > HEARTBEAT:
                    del room.people[cid]
                    room.notes.pop(cid, None)
                    room.made.pop((str(p["who"]), cid), None)
            for key, lock in list(room.locks.items()):
                if lock["cid"] not in room.people:
                    del room.locks[key]
                elif t - lock["touched"] > IDLE_LOCK:
                    del room.locks[key]
                    room.note(lock["cid"], {"type": "lock_lost", "key": key, "text": "ไม่ได้แก้มา 5 นาที ปลดล็อกกล่องให้แล้ว"})
            if room.words:
                try:
                    _write_words(db, room)
                except Exception as e:  # noqa: BLE001 (the history must never stop the editing)
                    print(f"[anvil] live history {name}: {e!r}", flush=True)
            if room.dirty and (t - room.changed_at >= QUIET or t - room.written_at >= MAX_WAIT):
                _write(db, room, project_lock)
            elif not room.dirty and t - room.checked_at >= CHECK_FOLDER:
                try:
                    _merge_folder(db, room, project_lock, t)
                except Exception as e:  # noqa: BLE001
                    room.checked_at = t
                    print(f"[anvil] live {name}: {e!r}", flush=True)
            if not room.people and not room.dirty and t - room.empty_since > FORGET:
                with _lock:
                    if _rooms.get(name) is room:
                        del _rooms[name]


def _not_sent_out(name: str, cid: str, who: dict[str, Any], t: float) -> None:
    """A page the owner sent out (kick) is refused for the minutes given: 409, which the editor and the team web
    already take as "เลิกแก้ร่วมกันแล้ว" (api.ts LiveGone): it stops sending, so its old copy never comes back in.
    A member is held out by who they are (a new tab waits too); the owner's pages one by one (they all are "owner")."""
    keys = [(name, cid)] + ([(name, "member:" + str(who["id"]))] if who.get("side") == "team" else [])
    with _out_lock:
        for k in [k for k, (until, _) in _out.items() if until <= t]:
            del _out[k]
        why = next((_out[k][1] for k in keys if k in _out), None)
    if why:
        raise q.QueueError(409, "LIVE_SENT_OUT", why)


def kick(name: str, cid: str, minutes: int) -> dict[str, Any]:
    """Send one open page out of a flow for `minutes` (owner only, api.live_kick): out of the room now, its locks let
    go, and its next syncs refused (_not_sent_out). A member's other tabs of this flow go too, and the member may come
    back once the minutes are over (then they load the flow as it is). A page not in the room = refused, nothing kept."""
    if not 1 <= minutes <= KICK_MINUTES_MAX:
        raise q.QueueError(422, "BAD_MINUTES", f"minutes ต้องเป็น 1–{KICK_MINUTES_MAX}")
    with _lock:
        room = _rooms.get(name)
    if room is None:
        raise q.QueueError(404, "LIVE_NOT_HERE", f"ตอนนี้ไม่มีใครเปิดผัง {name} อยู่")
    t = time.time()
    with room.lock:
        p = room.people.get(cid)
        if p is None:
            raise q.QueueError(404, "LIVE_NOT_HERE", f"หน้านี้ ({cid}) ไม่ได้เปิดผัง {name} อยู่แล้ว")
        member = p.get("side") == "team"
        gone = {c for c, x in room.people.items() if member and x.get("who") == p.get("who")} | {cid}
        until = t + minutes * 60
        why = (f"หัวหน้าให้ออกจากผังนี้ชั่วคราว {minutes} นาที เพื่ออัปเดตผัง · การแก้บนหน้านี้ไม่ถูกส่งขึ้นไปแล้ว · "
               f"เปิดผังใหม่หลัง {time.strftime('%H:%M', time.localtime(until))} น. เพื่อโหลดผังล่าสุด")
        with _out_lock:
            for c in gone:
                _out[(name, c)] = (until, why)
            if member:
                _out[(name, "member:" + str(p.get("who")))] = (until, why)
        names = sorted({room.people[c]["name"] for c in gone})
        for c in gone:
            del room.people[c]
            room.notes.pop(c, None)
        for key, lock in list(room.locks.items()):
            if lock["cid"] in gone:
                del room.locks[key]
    return {"sent_out": names, "pages": len(gone), "until": datetime.fromtimestamp(until, timezone.utc).isoformat()}


def drop(who_id: str) -> int:
    """A member was suspended or taken off the list (phase 7 item 8): out of every room at once, their locks
    let go, so the others do not wait up to HEARTBEAT seconds for boxes nobody can edit any more."""
    n = 0
    with _lock:
        rooms = list(_rooms.values())
    for room in rooms:
        with room.lock:
            gone = {cid for cid, p in room.people.items() if p.get("who") == who_id}
            for cid in gone:
                del room.people[cid]
                room.notes.pop(cid, None)
            for key, lock in list(room.locks.items()):
                if lock["cid"] in gone:
                    del room.locks[key]
            n += len(gone)
    return n


def flush(db: Database, name: str, project_lock: Any) -> dict[str, Any] | None:
    """Write now (before someone reads the folder). The room's state afterwards, or None when there is no room."""
    with _held(name) as room:
        if room is None:
            return None
        if room.dirty:
            _write(db, room, project_lock)
        return {"stamp": room.stamp, "error": room.error}


def close(db: Database, name: str, project_lock: Any) -> None:
    """The flow was renamed, closed to the team or taken off the list: write what is pending and end the room."""
    with _lock:
        room = _rooms.pop(name, None)
    if room is None:
        return
    with room.lock:
        if room.dirty:
            _write(db, room, project_lock)
        if room.words:
            _write_words(db, room)


def _agents_back(db: Database, flow: dict[str, Any]) -> None:
    """Going back: the Agents the boxes hold go back in the library too (it is what a run uses)."""
    from .agent_refs import agent_rev
    from .agents import LOCK, AgentError, create, update
    db = store.for_flow(db, str(flow.get("name") or ""))  # the factory's own library (item 203)
    with LOCK:  # the library as one write while going back (agents.LOCK)
        done: set[str] = set()
        for n in flow.get("nodes") or []:
            ex = n.get("executor") if isinstance(n, dict) else None
            ref = ex.get("agent") if isinstance(ex, dict) else None
            aid = ref.get("id") if isinstance(ref, dict) else None
            if not isinstance(aid, str) or aid in done:
                continue
            done.add(aid)
            d = {k: v for k, v in ex.items() if k != "agent"}
            try:
                cur = db.agents.find_one({"_id": aid}, {"def": 1, "name": 1})
                if not cur:
                    create(db, {"id": aid, "name": str(ref.get("name") or aid), "category": "", "total": 1, "def": d})
                elif cur.get("def") != d:  # going back is on purpose: made from the version the library has now
                    update(db, aid, {"def": d, "base": agent_rev(cur["name"], cur["def"])})
            except AgentError as e:
                print(f"[anvil] going back: Agent {aid}: {e}", flush=True)


def restore(db: Database, name: str, folder: Path, pid: str, who: str, project_lock: Any, dry: bool = False,
            side: str = "boss") -> dict[str, Any]:
    """ย้อนผังไปจุดเก่า. The flow as it is now is kept first (it can be gone back to); dry = only say what would change."""
    from .projects import read_project, write_project
    p = history.load_point(db, name, pid)
    if p is None:
        raise q.QueueError(404, "POINT_NOT_FOUND", "ไม่พบจุดสำรองนี้")
    target = {**p["flow"], "name": name}
    when = p["at"].astimezone().strftime("%d/%m %H:%M")
    with _held(name) as room:
        if room is not None:
            cur = room.flow()
        else:
            with project_lock:
                cur = {**read_project(db, folder)["flow"], "name": name}
        words = [history.text_of(e) for e in history.words_between(cur, target)]
        if dry or not words:
            return {"changes": words[:200], "n": len(words), "restored": False}
        before = history.point(db, name, cur, "before-restore", who)
        _agents_back(db, target)
        t = time.time()
        if room is not None:
            _diff_in(db, room, target, t, who, log=False)
            room.meta = {k: v for k, v in target.items() if k not in ("nodes", "edges")}
            room.dirty, room.changed_at = True, t
            for key, lock in room.locks.items():
                room.note(lock["cid"], {"type": "lock_lost", "key": key, "text": f"{who}ย้อนผังไปจุดเก่า ({when}) กล่องที่แก้อยู่ถูกปลดล็อก"})
            room.locks.clear()
            for cid in room.people:
                if not any(n.get("type") == "lock_lost" for n in room.notes.get(cid, [])):
                    room.note(cid, {"type": "restored", "text": f"{who}ย้อนผังไปจุดเก่า ({when})"})
            _write(db, room, project_lock)
        else:
            nodes = lambda f: {x["id"]: x for x in f.get("nodes") or [] if isinstance(x, dict) and x.get("id")}  # noqa: E731
            _remember_flow(db, name, nodes(cur), nodes(target), who)
            with project_lock:
                write_project(db, folder, target)
        history.point(db, name, target, "restore", who)
        history.record(db, name, who, side, [{"key": f"restore:{pid}", "text": f"ย้อนผังไปจุด {when} (เปลี่ยน {len(words)} อย่าง)"}])
        return {"changes": words[:200], "n": len(words), "restored": True, "before": before["_id"], "live": room is not None}


def author_next(name: str, who: str | None) -> bool:
    """The next change of the folder is this person's save (None = nobody's, the save did not happen).
    False = there is no room for this flow. Never call it holding the project lock: this file takes `_lock`
    first and the project lock inside it, the other order freezes the Server (phase 7 item 103)."""
    with _held(name) as room:
        if room is None:
            return False
        room.next_author = who
        return True


def people_in() -> dict[str, list[dict[str, str]]]:
    """Who has each flow open right now (phase 7 10F: the project list says who works on what), once per person."""
    out: dict[str, list[dict[str, str]]] = {}
    with _lock:
        rooms = list(_rooms.items())
    for name, room in rooms:
        with room.lock:
            seen: dict[str, dict[str, str]] = {}
            for p in room.people.values():
                seen.setdefault(p["who"], {"name": p["name"], "side": p["side"], "color": p["color"]})
        if seen:
            out[name] = list(seen.values())
    return out


def flow_of(name: str) -> dict[str, Any] | None:
    with _held(name) as room:
        return json.loads(json.dumps(room.flow(), ensure_ascii=False)) if room else None


def reset() -> None:
    """Tests: forget every room."""
    with _lock:
        _rooms.clear()
