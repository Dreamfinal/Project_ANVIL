"""🧰 Changes from the AI tool (phase 7 item 189; plan: data/เครื่องมือAIทีม/แผน.md, checked by Codex three times).

Owner 21 Nov 2026: the team's Claude / Codex dragged boxes on the team web, "มันทำงานผิด และช้ามาก"; they get a tool
(MCP, in a zip from the team web) instead. Every check is here, on the Server, never on the member's machine:

    read_box   a box as it runs (its library Agent as the library has it) + base = what was read
    read_flow · check_now · edits_of · runs_of · read_run    reading only (step 3)
    attempt    ลอง: what the changes would do (touched, new errors, old versions) · writes nothing at all
               changes: edit_text (step 1) · add_box add_gate remove_box add_port connect disconnect (step 3,
               pipes one at a time: pipes.py; every other way of the flow stays what it was: _same_ways)
               edit_text of a box whose library Agent other boxes use says which (step 2ข, ToolEditText.agent):
               "this_box" = a copy for this box (a new Agent: before None in the plan), "all_boxes" = every box
               using it, here and in the other factories (the boxes themselves are in the scope, not their count)
               set_files (step 2ค): the box's AGENTS.md and files as pull_box gave them and the member changed them,
               played as edit_text is (its files: "the box's files" below)
    apply      ส่งจริง: all of the changes or none, through the live room (whoever has the flow open sees it at once)
    recover    a change the Server stopped in the middle of: finished, or put back, before anything else

The live room alone is "last writer wins" and never asks what the sender saw; here a change is refused when
  - a box or its library Agent is not what was read (base) · what it touches is not what ลอง said (scope)
  - someone else holds the box (🔒 in the room) · its words are not in the AGENTS.md exactly once
  - the flow would have an error it does not have now (compared issue by issue, not by count)
  - it puts back a version the box / Agent moved on from (past.py), unless `rollback` names the box
  - the member is not (any more) allowed to edit: api.require_tool_edit asks on every call

🧾 change_requests (each factory's own database): one per (member, request_id), written before anything else is.
    {member_id, request_id, fp, who, why, state, plan, created_at, finished_at?, result?, error?}
    state: planned → library → room → folder → done | failed | stopped (the Server stopped before it wrote anything:
    the same request sent again is checked again and goes on) · undoing → failed (put back, until the folder has it).
    The flow file marks the change too (live.mark): it says the folder was written with it, when a stop fell before
    its record did (the marks of records still open are all kept: _open_ids). The old versions a change leaves
    behind are kept (past.remember: the database, or the file) before it writes anything: kept nowhere = refused.
    The answer "done" goes out only once the flow is in
    the folder (the room keeps changes in memory and writes the folder later: a stop in between lost them).
    Sent again (the answer lost on the way): the same body = the same answer, or the change finished first;
    another body under the same id is refused.
Locks, always in this order: room.lock → agents.LOCK (innermost, agents.py) · the project lock inside room.lock.

The owner's routes and the team's routes (api.py) call the same functions; the team's add the member and
check_open. Who = Who(id, name, side): history says "<name> · AI".
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from . import history, live, past, pipes, store
from . import queue as q
from .agent_refs import agent_rev, box_agent, ref_of
from .bodies import AgentCreate, AgentUpdate, ToolChanges, ToolChangesTry

TOOL_LATEST = "0.5.0"  # the tool in the zip the team web gives now (0.2.0: boxes and pipes, item 189 step 3 ·
# 0.2.1: the box's shared Agent, this_box / all_boxes, step 2ข · 0.3.0: --setup / --uninstall, finds the owner's
# new address, step 5 · 0.4.0: pull_box / push_box, the box's files, step 2ค · 0.4.1: read_path, 🧭 ดูเส้นทาง, item 200 ·
# 0.5.0: the layout, add_group move_into rename rename_port remove_port set_fail_port place, item 228)
TOOL_MIN = "0.1.0"     # older than this: refused, "โหลดชุดใหม่จากเว็บทีม"
DONE, FAILED, STOPPED = "done", "failed", "stopped"
OPEN_STATES = ("planned", "library", "room", "folder", "undoing")


class ToolError(q.QueueError):
    pass


@dataclass(frozen=True)
class Where:
    """One factory, and what the checks need from api.py."""
    db: Database  # the central one
    name: str
    folder: Path
    project_lock: Any
    # agents.boxes_using over every saved flow, and the flows that could not be read
    boxes: Callable[[], tuple[dict[str, dict[str, list[str]]], list[str]]]
    saved_flow: Callable[[str], dict[str, Any] | None]  # another factory's flow as saved (flowcheck)
    shared: Callable[[], set[str]]  # the factories open to the team (teamshare.shared)

    @property
    def lib(self) -> Database:
        """The factory's own database, where its Agent library is (phase 7 item 203)."""
        return store.for_flow(self.db, self.name)


@dataclass(frozen=True)
class Who:
    id: str      # member id, or "owner"
    name: str    # as people see it: "<member> · AI"
    side: str    # "team" | "boss" (history, live room)

    @property
    def cid(self) -> str:
        return f"tool:{self.id}"


# ---------------------------------------------------------------- versions of the tool

def _parts(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def check_version(v: str | None) -> str:
    """The version the tool says it is (header X-Anvil-Tool): one the Server still takes."""
    try:
        ok = v is not None and len(_parts(v)) == 3 and _parts(v) >= _parts(TOOL_MIN)
    except ValueError:
        ok = False
    if not ok:
        raise ToolError(426, "TOOL_OLD", f"เครื่องมือ AI รุ่น {v or '(ไม่บอกรุ่น)'} เก่าเกินไป Server รับตั้งแต่รุ่น {TOOL_MIN} · "
                                         f"โหลดชุดใหม่ (รุ่น {TOOL_LATEST}) จากเว็บทีม", {"latest": TOOL_LATEST, "min": TOOL_MIN})
    return v


def is_old(v: str) -> bool:
    """A version below the one the team web gives now (one that cannot be read counts as old)."""
    try:
        return _parts(v) < _parts(TOOL_LATEST)
    except ValueError:
        return True


def versions(v: str) -> dict[str, Any]:
    return {"yours": v, "latest": TOOL_LATEST, "min": TOOL_MIN, "update": _parts(v) < _parts(TOOL_LATEST)}


# ---------------------------------------------------------------- what was read

def _canon(x: Any) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def rev(x: Any) -> str:
    return hashlib.sha256(_canon(x).encode("utf-8")).hexdigest()


def _agent_rev(doc: dict[str, Any] | None) -> str | None:
    return agent_rev(doc["name"], doc["def"]) if doc else None  # = rev({"name", "def"})


def _library(db: Database, ids: set[str]) -> dict[str, dict[str, Any]]:
    return {a["_id"]: {"name": a["name"], "def": a["def"]}
            for a in db.agents.find({"_id": {"$in": sorted(ids)}}, {"name": 1, "def": 1})} if ids else {}


def _with_library(flow: dict[str, Any], lib: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """agent_refs.resolve with this library (a copy being tried, not the database)."""
    nodes = []
    for n in flow.get("nodes") or []:
        aid = box_agent(n)
        if aid in lib:
            n = {**n, "executor": {**lib[aid]["def"], "agent": {"id": aid, "name": lib[aid]["name"]}}}
        nodes.append(n)
    return {**flow, "nodes": nodes}


def _runs(node: dict[str, Any], lib: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """What a box runs: its library Agent as the library has it, else its own executor."""
    aid = box_agent(node)
    if aid in lib:
        return ref_of(aid, lib[aid])  # with the version, as agents.resolve gives a room its boxes
    return node.get("executor") or {}


def _units(where: Where, room: live.Room, aid: str, unknown: list[str] | None = None) -> list[str]:
    """Every box of this factory using this Agent, "<factory>/<box id>" (what a change of it touches; by box, not by
    count: moving it from one box to another keeps the count, Codex 21 Nov 2026), as the room has it. unknown stays
    as it is: since item 203 no other factory's boxes are read for it."""
    # 📚 phase 7 item 203: each factory has a library of its own, so an Agent is this factory's only: another factory's
    # box with the same id holds an Agent of that factory's library (made from the same one once), not this one
    here = sorted(i for i, n in room.nodes.items() if n.get("kind") == "box" and box_agent(n) == aid)
    return [f"{where.name}/{b}" for b in here]


def _all_counted(where: Where, who: Who, unknown: list[str], name: str) -> None:
    """A change of a library Agent goes only when every factory's boxes were read: one not read may use it too (Codex
    22 Nov 2026) · its name only to whom may see it."""
    if not unknown:
        return
    open_ = where.shared() if who.side == "team" else None
    said = [f for f in unknown if open_ is None or f in open_]
    hidden = len(unknown) - len(said)
    raise ToolError(503, "AGENT_USES_UNKNOWN", f"ยังนับไม่ครบว่า Agent {name} ใช้ที่กล่องไหนบ้าง: อ่านผังของ"
                    + (", ".join(said) if said else "")
                    + (f"{' และ' if said else ''}โรงงานที่ยังไม่ได้เปิดให้ทีม {hidden} โรงงาน" if hidden else "")
                    + " ไม่ได้ (ไฟล์กำลังถูกเขียน หรือเสีย) · รอสักครู่แล้วลองใหม่ ถ้ายังไม่ได้ให้บอกหัวหน้า"
                    + ' · แยกสำเนาให้กล่องนี้ ("this_box") ทำได้ตอนนี้ เพราะไม่แตะกล่องอื่น')


def _factory_of(unit: str) -> str:
    return unit.rsplit("/", 1)[0]


def _hidden(where: Where, who: Who, units: list[str]) -> list[str]:
    """The boxes a member cannot see: in a factory not open to the team (the owner sees every factory)."""
    if who.side != "team":
        return []
    open_ = where.shared()
    return [u for u in units if _factory_of(u) != where.name and _factory_of(u) not in open_]


def _say_units(where: Where, who: Who, units: list[str]) -> list[str]:
    """The boxes as the one asking may see them: a factory not open to the team only as how many boxes (its name is
    not said to a member, Codex 21 Nov 2026)."""
    hidden = set(_hidden(where, who, units))
    out = [u for u in units if u not in hidden]
    return out + ([f"โรงงานที่ยังไม่ได้เปิดให้ทีม ({len(hidden)} กล่อง)"] if hidden else [])


def _changed_by(room: live.Room, oid: str) -> str:
    for op in reversed(room.log):
        if op.get("id") == oid:
            return f" (ล่าสุดโดย {op.get('who') or '?'})"
    return ""


def read_box(where: Where, who: Who, box: str) -> dict[str, Any]:
    """A box as it runs, and its base: send the base back with a change of it."""
    with live.opened(where.db, where.name, where.folder, where.project_lock) as room:
        node = room.nodes.get(box)
        if node is None or node.get("kind") not in ("box", "gate"):  # a gate too: read before it is removed
            raise ToolError(404, "BOX_NOT_FOUND", f"ไม่มีกล่องรหัส {box} ในโรงงาน {where.name}")
        aid = box_agent(node)
        lib = _library(where.lib, {aid} if aid else set())
        ex = _runs(node, lib)
        lock = room.holder(node, who.cid)
        parent = room.nodes.get(node.get("parent") or "")
        return {
            "factory": where.name, "box": box, "label": node.get("label") or box, "kind": node.get("kind"),
            **({"gate": node.get("gate")} if node.get("kind") == "gate" else {}),
            "group": (parent.get("label") or parent["id"]) if parent else None,
            "inputs": [p.get("name") or p.get("id") for p in node.get("inputs") or []],
            "outputs": [p.get("name") or p.get("id") for p in node.get("outputs") or []],
            "type": ex.get("type"), "agents_md": ex.get("agents_md") if isinstance(ex.get("agents_md"), str) else None,
            "files": [{"what": w, "sha256": s} for s, w in past.shas_of({k: v for k, v in ex.items() if k != "agents_md"}).items()],
            **({"places": places_of(ex)} if node.get("kind") == "box" else {}),  # step 2ค: what pull_box writes
            "agent": _agent_seen(where, who, room, aid, lib[aid]["name"]) if aid in lib else None,
            "locked_by": lock["name"] if lock else None,
            "base": {"node": rev(node), "agent": _agent_rev(lib.get(aid)) if aid else None},
        }


def _agent_seen(where: Where, who: Who, room: live.Room, aid: str, name: str) -> dict[str, Any]:
    """counted: false = some factory's flow could not be read, so how many boxes use it is not sure (Codex 22 Nov
    2026): only this_box goes then."""
    unknown: list[str] = []
    units = _units(where, room, aid, unknown)
    out: dict[str, Any] = {"id": aid, "name": name, "boxes": _say_units(where, who, units), "shared": len(units) > 1,
                           "counted": not unknown}
    if unknown:
        out["say"] = ("ยังนับไม่ครบว่า Agent นี้ใช้กี่กล่อง (อ่านผังของบางโรงงานไม่ได้ ไฟล์กำลังถูกเขียน หรือเสีย) · "
                      'แก้คำสั่งกล่องนี้ตอนนี้ได้ทาง "this_box" เท่านั้น (แยกสำเนาให้กล่องนี้ กล่องอื่นไม่เปลี่ยน) · '
                      "หรือรอสักครู่แล้วอ่านกล่องใหม่")
    elif len(units) > 1:
        out["say"] = ('Agent นี้ใช้หลายกล่อง: แก้คำสั่งกล่องนี้ต้องบอก agent ในการแก้ · "this_box" = แยกสำเนาให้กล่องนี้ '
                      'แล้วแก้ที่สำเนา (กล่องอื่นไม่เปลี่ยน) · "all_boxes" = แก้ Agent ตัวนี้ ทุกกล่องที่ใช้เปลี่ยนตาม'
                      + (" (ทำไม่ได้: มีกล่องในโรงงานที่ยังไม่ได้เปิดให้ทีม)" if _hidden(where, who, units) else ""))
    return out


# ---------------------------------------------------------------- reading the factory (step 3; writes nothing)

FLOW_ISSUES_MAX, HISTORY_ROWS, RUNS_MAX, RESULT_TEXT = 300, 50, 50, 4000


def read_flow(where: Where, who: Who) -> dict[str, Any]:
    """The flow in short: its groups, boxes and gates (ids, names, ports, who holds them), and every way a pipe goes
    from a box to a box (through group ports, as a run goes), not the whole file (a big factory is MBs)."""
    from .compile import compile_flow
    with live.opened(where.db, where.name, where.folder, where.project_lock) as room:
        nodes = dict(room.nodes)
        flow = room.flow()
        locks = {nid: (room.holder(n, who.cid) or {}).get("name") for nid, n in nodes.items()}
    r = compile_flow(flow)
    ports = lambda n, k: [{"id": p.get("id"), "name": p.get("name") or p.get("id")} for p in n.get(k) or []]  # noqa: E731
    out_nodes = []
    for nid, n in nodes.items():
        x = {"id": nid, "kind": n.get("kind"), "label": n.get("label") or nid, "group": n.get("parent"),
             "inputs": ports(n, "inputs"), "outputs": ports(n, "outputs")}
        if n.get("kind") == "gate":
            x["gate"] = (n.get("gate") or {}).get("type")
        if n.get("kind") == "box":
            x["type"] = (n.get("executor") or {}).get("type")
            x["agent"] = ((n.get("executor") or {}).get("agent") or {}).get("name")
        if locks.get(nid):
            x["locked_by"] = locks[nid]
        out_nodes.append(x)
    name = lambda nid, pid: f"{pipes.label(nodes, nid)} · {pipes.port_name(nodes[nid], pid) if nid in nodes else pid}"  # noqa: E731
    ways = []
    for src, lst in (r.get("routes") or {}).items():
        a, ap = src.split(":", 1)
        for w in lst:
            ways.append({"from": {"box": a, "port": ap}, "to": {"box": w["box"], "port": w["port"]},
                         "says": f"{name(a, ap)} → {name(w['box'], w['port'])}",
                         **({"max_hops": w["maxHops"]} if w.get("maxHops") else {})})
    return {"factory": where.name, "nodes": out_nodes, "pipes": sorted(ways, key=lambda w: w["says"]),
            "counts": {"boxes": sum(1 for n in nodes.values() if n.get("kind") == "box"),
                       "gates": sum(1 for n in nodes.values() if n.get("kind") == "gate"),
                       "groups": sum(1 for n in nodes.values() if n.get("kind") == "group"), "pipes": len(ways)}}


def check_now(where: Where) -> dict[str, Any]:
    """ตรวจผัง of the flow as it is now: the screen's own check (flowcheck.py)."""
    from .flowcheck import check
    with live.opened(where.db, where.name, where.folder, where.project_lock) as room:
        lib = _library(where.lib, {a for n in room.nodes.values() if (a := box_agent(n))})
        flow = _with_library(room.flow(), lib)
        labels = {nid: n.get("label") or nid for nid, n in room.nodes.items()}
    issues = check(where.db, flow, where.saved_flow)["issues"]
    order = {"error": 0, "warning": 1, "info": 2}
    issues = sorted(issues, key=lambda i: order.get(i.get("level"), 3))
    return {"ok": not any(i.get("level") == "error" for i in issues),
            "counts": {lv: sum(1 for i in issues if i.get("level") == lv) for lv in order},
            "issues": [{"level": i.get("level"), "code": i.get("code"), "message": i.get("message"),
                        **({"box": i["node"], "label": labels.get(i["node"], i["node"])} if i.get("node") else {}),
                        **({"pipe": i["edge"]} if i.get("edge") else {})} for i in issues[:FLOW_ISSUES_MAX]]}


def edits_of(where: Where) -> dict[str, Any]:
    """Who changed what lately (ประวัติการแก้, newest first)."""
    rows = history.listing(where.db, where.name, rows=HISTORY_ROWS)["entries"]
    return {"entries": [{"at": e["at"], "who": e["who"], "text": e["text"]} for e in rows]}


def runs_of(where: Where, limit: int) -> dict[str, Any]:
    """The newest runs of this factory (the team had none before: /api/runs is the owner's, of every factory)."""
    f = store.for_flow(where.db, where.name, create=False)
    docs = list(f.runs.find({}, {"name": 1, "created_at": 1, "inputs": 1, "cancelled": 1, "by": 1, "member": 1, "admin": 1})
                .sort("created_at", -1).limit(min(max(limit, 1), RUNS_MAX))) if f is not None else []
    return {"runs": [{"run_id": r["_id"], "created_at": r["created_at"].isoformat(), "inputs": r.get("inputs", 0),
                      "cancelled": bool(r.get("cancelled")),
                      **({"by": r.get("by") or ""} if r.get("member") or r.get("admin") else {})} for r in docs]}


def read_run(db: Database, run_id: str, box: str | None) -> dict[str, Any]:
    """A run as its bar shows it, in short; with box, what that box made in it (each text cut to RESULT_TEXT)."""
    st = q.run_status(db, run_id)
    out = {k: st[k] for k in ("state", "totals", "boxes", "errors", "retrying", "waiting_for", "results", "elapsed") if k in st}
    if box is not None:
        rows = q.run_results(db, run_id, limit=20, box=box)
        out["made"] = [_cut(r) for r in rows]
    return {"run_id": run_id, **out}


def _cut(x: Any) -> Any:
    """Long texts cut, so one answer stays small for the AI reading it."""
    if isinstance(x, str):
        return x if len(x) <= RESULT_TEXT else x[:RESULT_TEXT] + f" …(ตัด เหลือ {RESULT_TEXT} จาก {len(x)} ตัวอักษร)"
    if isinstance(x, dict):
        return {k: _cut(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_cut(v) for v in x[:50]]
    return x if isinstance(x, (int, float, bool)) or x is None else str(x)


# ---------------------------------------------------------------- the plan (writes nothing)

def _error_keys(issues: list[dict[str, Any]]) -> Counter:
    """Errors one by one: the code, the box / pipe and the words (one code can be two errors of one box: FORM_FILE
    is said for the rules file and for the schema file, so counting codes misses one broken while one is fixed)."""
    return Counter((i.get("code"), i.get("node"), i.get("edge"), i.get("message"))
                   for i in issues if i.get("level") == "error")


STRUCTURE = ("add_box", "add_gate", "remove_box", "add_port", "connect", "disconnect",  # step 3: boxes and pipes
             "add_group", "move_into", "rename", "rename_port", "remove_port", "set_fail_port", "place")  # item 228: the layout
EDITS = ("edit_text", "set_files")  # what a box runs changes: its base is said, a shared Agent says which (2ข, 2ค)
FREE = ("x", "y")  # where a box sits is not what a change did (moving it meanwhile is not "someone else's")


def _plan(where: Where, room: live.Room, who: Who, body: ToolChangesTry) -> dict[str, Any]:
    """What the changes do, against the room and the library as they are now (holding room.lock). A change that
    cannot be what was meant (what was read changed, a lock, words not there) is refused here; new errors and old
    versions are found and said: ลอง shows them, ส่งจริง refuses them.

    The changes are played one after the other on one copy of the room (a pipe may name a box added before it by its
    key); what the copy ends up different from the room is the plan's "things", each as it was and as it will be
    (None: not there), and the ops that write it. A new box gets its id here: ส่งจริง keeps the plan (and the ids) in
    its record, so the same request sent again has the same ids."""
    from .flowcheck import check
    edits = [c for c in body.changes if c.do in EDITS]
    gone = [c.box for c in body.changes if c.do == "remove_box"]
    need = list(dict.fromkeys([c.box for c in edits] + gone))
    if set(body.base) != set(need):
        missing, extra = [b for b in need if b not in body.base], [b for b in body.base if b not in need]
        raise ToolError(422, "BASE", "ส่งเลขรุ่น (base) ให้ตรงกับกล่องที่แก้คำสั่งหรือลบ: "
                        + (f"ขาด {', '.join(missing)} (อ่านกล่องก่อนด้วย read_box) " if missing else "")
                        + (f"เกิน {', '.join(extra)} (ไม่ได้แก้คำสั่งหรือลบกล่องนี้)" if extra else ""))
    if set(gone) & {c.box for c in edits}:
        raise ToolError(422, "EDIT_AND_REMOVE", "แก้คำสั่งกับลบกล่องเดียวกันในชุดเดียวไม่ได้")
    edited = list(dict.fromkeys(c.box for c in edits))
    pick: dict[str, str | None] = {}  # box → its changes' agent (this_box / all_boxes / None)
    for c in edits:
        if c.box in pick and pick[c.box] != c.agent:
            raise ToolError(422, "AGENT_CHOICE", f"การแก้กล่อง {c.box} ในชุดเดียวกันต้องบอก agent แบบเดียวกันทุกครั้ง")
        pick[c.box] = c.agent
    aids = {a for b in edited if b in room.nodes and (a := box_agent(room.nodes[b]))}
    lib = _library(where.lib, aids)
    after_lib = {a: {"name": d["name"], "def": dict(d["def"])} for a, d in lib.items()}
    nodes: dict[str, dict[str, Any]] = dict(room.nodes)
    edges: dict[str, dict[str, Any]] = dict(room.edges)
    boxes: dict[str, dict[str, Any]] = {}
    scope: list[str] = []
    units_of: dict[str, list[str]] = {}  # an edited box's library Agent → every box using it
    for b in need:
        node = room.nodes.get(b)
        if node is None or node.get("kind") not in (("box",) if b in edited else ("box", "gate")):
            raise ToolError(404, "BOX_NOT_FOUND", f"ไม่มีกล่องรหัส {b} ในโรงงาน {where.name} (อาจถูกลบไปแล้ว)")
        label = node.get("label") or b
        base = body.base[b]
        if rev(node) != base.node:
            raise ToolError(409, "STALE", f"กล่อง {label} ถูกแก้ไปแล้วหลังจากที่อ่าน{_changed_by(room, b)} · อ่านกล่องใหม่ (read_box) แล้วค่อยแก้")
        aid = box_agent(node)
        if (_agent_rev(_library(where.lib, {aid}).get(aid)) if aid else None) != base.agent:
            raise ToolError(409, "STALE", f"Agent ของกล่อง {label} ในคลังถูกแก้ไปแล้วหลังจากที่อ่าน · อ่านกล่องใหม่ (read_box) แล้วค่อยแก้")
        lock = room.holder(node, who.cid)
        if lock:
            raise ToolError(423, "LOCKED", f"{lock['name']} กำลังแก้กล่อง {label} อยู่ · รอให้เขาปิดหน้าแก้ก่อน")
        if not aid and b in edited and pick[b]:
            raise ToolError(422, "AGENT_NOT_LIBRARY", f"กล่อง {label} ไม่ได้ใช้ Agent จากคลัง (มีคำสั่งของตัวเอง) · ไม่ต้องบอก agent "
                            "(เอาช่อง agent ออก) แล้วแก้ข้อความของกล่องตามปกติ")
        if aid and b in edited:
            unknown: list[str] = []
            units = _units(where, room, aid, unknown)
            mine = f"{where.name}/{b}"
            name = lib[aid]["name"]
            if pick[b] != "this_box":
                _all_counted(where, who, unknown, name)
            if units == [mine] and not unknown:  # one not read may use it too: this_box goes (Codex 22 Nov 2026)
                if pick[b]:
                    raise ToolError(422, "AGENT_NOT_SHARED", f"Agent {name} ของกล่อง {label} ใช้กล่องนี้กล่องเดียว · ไม่ต้องบอก agent (เอาช่อง agent ออก)")
            elif pick[b] is None:
                others = _say_units(where, who, [u for u in units if u != mine])
                raise ToolError(409, "AGENT_SHARED", f"Agent {name} ของกล่อง {label} ใช้ร่วมกับ {', '.join(others)} · บอก agent ในการแก้นี้: "
                                '"this_box" = แยกสำเนาให้กล่องนี้แล้วแก้ที่สำเนา (กล่องอื่นไม่เปลี่ยน) · "all_boxes" = แก้ Agent ตัวนี้ '
                                "ทุกกล่องที่ใช้เปลี่ยนตาม", {"boxes": others})
            elif pick[b] == "all_boxes" and _hidden(where, who, units):
                raise ToolError(403, "AGENT_HIDDEN", f"Agent {name} ของกล่อง {label} ใช้ในโรงงานที่ยังไม่ได้เปิดให้ทีมด้วย "
                                f"({len(_hidden(where, who, units))} กล่อง) · แก้ทุกกล่องไม่ได้ ใช้ \"this_box\" แทน หรือให้หัวหน้าแก้")
            if pick[b] != "this_box":  # a copy touches no other box: only the box itself is in the scope
                # by Agent: two Agents whose boxes swap between ลอง and ส่งจริง keep the same boxes (Codex 22 Nov 2026)
                scope += [f"unit:{aid}:{u}" for u in units]
            units_of[aid] = units
        scope.append(f"box:{where.name}/{b}")
        if b in edited:
            boxes[b] = {"label": label, "agent": aid, "base": base.node, "before": _runs(node, lib), "said": []}
    ways_of: dict[str, set[str | None]] = {}  # one Agent, one way in a request (a copy and all of it at once: which?)
    for b in edited:
        if boxes[b]["agent"] and len(units_of[boxes[b]["agent"]]) > 1:
            ways_of.setdefault(boxes[b]["agent"], set()).add(pick[b])
    for aid, w in ways_of.items():
        if len(w) > 1:
            raise ToolError(422, "AGENT_CHOICE", f"Agent {lib[aid]['name']} ในชุดนี้: กล่องหนึ่งเลือก this_box อีกกล่องเลือก all_boxes · ส่งแยกชุด")
    copies: dict[str, dict[str, Any]] = {}  # a new Agent for one box (this_box): its id → what it is a copy of
    for b in edited:
        if pick[b] == "this_box":
            aid = boxes[b]["agent"]
            cid = "ag_" + secrets.token_hex(8)  # kept in the record: the same request sent again makes no second one
            cname = f"{lib[aid]['name']} · {boxes[b]['label']}"[:80].strip()
            cat = (where.lib.agents.find_one({"_id": aid}, {"category": 1}) or {}).get("category") or ""
            copies[cid] = {"of": aid, "name": cname, "category": cat, "from": lib[aid]["def"]}
            after_lib[cid] = {"name": cname, "def": dict(lib[aid]["def"])}
            nodes[b] = {**nodes[b], "executor": {**nodes[b]["executor"], "agent": {"id": cid, "name": cname}}}
            boxes[b]["agent"] = cid
    keys: dict[str, str] = {}  # a new box's key in this request → its id
    lay = Lay()                # what the layout changes leave for after the play (item 228)
    looked: list[tuple] = []   # what was read to decide (the scope has its values: changed after ลอง = ลองใหม่)
    said: list[str] = []       # what the history and the answer say, change by change
    told: list[dict[str, Any]] = []  # the answer's "changes": one per change asked, in the order asked
    for c in body.changes:
        if c.do == "edit_text":
            b = c.box
            aid = boxes[b]["agent"]
            ex = _runs(nodes[b], after_lib)
            text = ex.get("agents_md")
            label = boxes[b]["label"]
            if not isinstance(text, str):
                raise ToolError(422, "NO_AGENTS_MD", f"กล่อง {label} ไม่มีคำสั่ง (AGENTS.md) ให้แก้ (เป็นกล่องแบบ {ex.get('type')})")
            n = text.count(c.old)
            if n != 1:
                raise ToolError(422, "TEXT_NOT_ONCE", f"คำเดิมที่ให้เปลี่ยนในกล่อง {label} " + ("ไม่มีใน AGENTS.md (อ่านกล่องใหม่ แล้วลอกคำมาให้ตรงทุกตัวอักษร)"
                                if n == 0 else f"มี {n} ที่ ต้องเจอที่เดียวพอดี · ใส่คำข้างหน้าหรือข้างหลังเพิ่มให้ชี้ที่เดียว"))
            ex = {**ex, "agents_md": text.replace(c.old, c.new, 1)}
            if aid:
                after_lib[aid]["def"] = {k: v for k, v in ex.items() if k != "agent"}
            nodes[b] = {**nodes[b], "executor": ex}
            boxes[b]["said"].append(f"AGENTS.md: เปลี่ยน {len(c.old)} ตัวอักษร เป็น {len(c.new)} ตัวอักษร")
            told.append({"do": c.do, "box": b, "label": label, "what": boxes[b]["said"][-1], **({"agent": c.agent} if c.agent else {})})
        elif c.do == "set_files":
            b = c.box
            aid = boxes[b]["agent"]
            label = boxes[b]["label"]
            ex, what = _set_files(where, who, c, _runs(nodes[b], after_lib), label, boxes[b]["before"])
            if aid:
                after_lib[aid]["def"] = {k: v for k, v in ex.items() if k != "agent"}
            nodes[b] = {**nodes[b], "executor": ex}
            boxes[b]["said"].append(what)
            told.append({"do": c.do, "box": b, "label": label, "what": what, **({"agent": c.agent} if c.agent else {})})
        else:
            n = len(said)
            try:
                _structure(where, room, who, c, nodes, edges, keys, looked, said, scope, lay)
            except pipes.PipeError as e:
                raise ToolError(e.status, e.code, e.message) from None
            told.append({"do": c.do, "what": " · ".join(said[n:])})
    if edited:
        filed = {c.box for c in edits if c.do == "set_files"}  # its files said in the history: what changed, place by place
        heads = ([f"แก้คำสั่งกล่อง {', '.join(boxes[b]['label'] for b in edited if b not in filed)}"] if set(edited) - filed else [])
        heads += [f"แก้ไฟล์ของกล่อง {boxes[b]['label']}: " + " · ".join(s.removeprefix("ไฟล์: ") for s in boxes[b]["said"])
                  for b in edited if b in filed]
        said.insert(0, " · ".join(heads))
    for b in edited:
        if pick[b] == "this_box":
            said.insert(1, f"แยก Agent {lib[copies[boxes[b]['agent']]['of']]['name']} ให้กล่อง {boxes[b]['label']} แล้วแก้")
    for aid in dict.fromkeys(boxes[b]["agent"] for b in edited if pick[b] == "all_boxes"):
        units = units_of[aid]
        said.insert(1, f"แก้ Agent {lib[aid]['name']} ทุกกล่อง ({len(units)} กล่องใน {len({_factory_of(u) for u in units})} โรงงาน)")
    if not past.flush():  # an old version not written yet (the database failed): the check below would miss it
        raise ToolError(503, "PAST_DUE", "Server ยังจดรุ่นเก่าของกล่องไม่ครบ (ฐานข้อมูลเขียนไม่ได้ชั่วคราว) · รอสักครู่แล้วลองใหม่")
    changing = {a for a in after_lib if a in copies or after_lib[a]["def"] != lib[a]["def"]}
    for nid, n in nodes.items():  # what each box runs: its Agent as the library will have it (all_boxes: every one here)
        if n.get("kind") == "box" and box_agent(n) in changing:
            nodes[nid] = {**n, "executor": _runs(n, after_lib)}
    things, ops = _things(room, nodes, edges, lay.placed)
    for key, th in things.items():  # someone else holds a box this changes (its ports, a group's): no
        kind, oid = key.split(":", 1)
        if th["fields"] is not None and set(th["fields"]) <= MOVES:
            continue  # moved only: the room lets anybody drag a box someone has open (live.FREE_FIELDS)
        cur = room.nodes.get(oid) if kind == "node" else None
        lock = room.holder(cur, who.cid) if cur else None
        if lock:
            raise ToolError(423, "LOCKED", f"{lock['name']} กำลังแก้ {cur.get('label') or oid} อยู่ · รอให้เขาปิดหน้าแก้ก่อน")
    old = []
    for b, info in boxes.items():
        after = nodes[b]["executor"]
        info["after"] = after
        aid = info["agent"]
        aid = copies[aid]["of"] if aid in copies else aid  # a copy: what the Agent it is made from moved on from
        was = past.old(store.for_flow(where.db, where.name) if not aid else where.db, "agent" if aid else "box", aid or b,
                       past.shas_of(after), past.shas_of(info["before"]))
        if was:
            old.append({"box": b, "label": info["label"], "what": was})
    flow_now = _with_library(room.flow(), lib)
    flow_after = _with_library({**room.flow(), "nodes": list(nodes.values()), "edges": list(edges.values())}, after_lib)
    now_r, after_r = check(where.db, flow_now, where.saved_flow), check(where.db, flow_after, where.saved_flow)
    before_errors = _error_keys(now_r["issues"])
    after_issues = after_r["issues"]
    new = _error_keys(after_issues) - before_errors
    new_errors = [i for i in after_issues if i.get("level") == "error" and (i.get("code"), i.get("node"), i.get("edge"), i.get("message")) in new]
    ways_added = _same_ways(body, keys, now_r, after_r, room, nodes, edges, lay)
    scope = sorted(set(scope))
    seen = {_stable(x, keys, room, nodes): _looked(room, x) for x in dict.fromkeys(looked)}
    return {
        "ops": ops, "things": things, "made": keys, "said": said, "changes": told, "ways_added": ways_added,
        # every Agent the change writes: as it was (None: a copy it makes), as it will be, the boxes using it
        "agents": {**{a: {"before": lib[a], "after": after_lib[a]["def"], "units": units_of.get(a) or [],
                          **({"all": True} if len(units_of.get(a) or []) > 1 else {})} for a in lib if a in changing},
                   **{c: {"before": None, "after": after_lib[c]["def"], **x} for c, x in copies.items()}},
        "boxes": {b: {"label": i["label"], "agent": i["agent"], "base": i["base"], "was": i["before"], "said": i["said"]}
                  for b, i in boxes.items()},
        "scope_items": scope, "scope": rev({"items": scope, "seen": seen}) if seen else rev(scope),
        "new_errors": [{"code": i.get("code"), "message": i.get("message"), "box": i.get("node")} for i in new_errors],
        "errors_before": sum(before_errors.values()),
        "old": old,
    }


# ---------------------------------------------------------------- the box's files (step 2ค)
# pull_box writes them into a folder of the member's machine, push_box sends back what changed: set_files, played
# like edit_text (base, the shared Agent's choice, ตรวจผัง, old versions, history). A sha a change names is one the
# box has now, or one this member uploaded through the tool in the last day (tool_uploads): never any other file
# of the store (Codex 21 Nov 2026: a key would otherwise reach another factory's files by their sha).

UPLOADS_KEPT = 24 * 3600  # seconds a tool's upload may be named by its member's change
UPLOADS_HOUR = 300        # files one member's tool uploads in an hour
PLACES = {"examples": "ตัวอย่าง", "scripts": "สคริปต์", "form_schema": "แบบฟอร์ม", "form_rules": "กติกาของแบบฟอร์ม",
          "check": "ตัวตรวจหลังงาน"}
_pdf_texts: dict[str, dict[str, Any]] = {}  # a PDF's sha → its text as stored ({sha256, size, pages, words})


def _uploads(db: Database):
    coll = db.tool_uploads
    if coll.full_name not in past._indexed:
        coll.create_index([("member", 1), ("sha", 1)])
        coll.create_index("at", expireAfterSeconds=2 * UPLOADS_KEPT)  # gone from the list a day after it stops counting
        past._indexed.add(coll.full_name)
    return coll


def upload_allowed(db: Database, who: Who) -> None:
    """Before an upload's bytes are read: not more than UPLOADS_HOUR in the last hour."""
    from datetime import timedelta
    n = _uploads(db).count_documents({"member": who.id, "at": {"$gte": q.now() - timedelta(hours=1)}})
    if n >= UPLOADS_HOUR:
        raise ToolError(429, "UPLOADS_MANY", f"อัปโหลดไฟล์ผ่านเครื่องมือได้ชั่วโมงละไม่เกิน {UPLOADS_HOUR} ไฟล์ · รอสักครู่แล้วส่งใหม่")


def uploaded(db: Database, who: Who, sha: str) -> None:
    """This member's tool stored (or found stored) this file: their change may name it for a day."""
    _uploads(db).insert_one({"member": who.id, "sha": sha, "at": q.now()})


def box_file(where: Where, box: str, sha: str) -> str:
    """A file the box runs now (pull_box): its sha, or 404 for any other (another box's, another factory's)."""
    with live.opened(where.db, where.name, where.folder, where.project_lock) as room:
        node = room.nodes.get(box)
        if node is None or node.get("kind") != "box":
            raise ToolError(404, "BOX_NOT_FOUND", f"ไม่มีกล่องรหัส {box} ในโรงงาน {where.name}")
        aid = box_agent(node)
        ex = _runs(node, _library(where.lib, {aid} if aid else set()))
    if sha not in _file_shas(ex):
        raise ToolError(404, "FILE_NOT_IN_BOX", f"กล่อง {box} ไม่มีไฟล์นี้ (อ่านกล่องใหม่ด้วย read_box)")
    return sha


def _file_shas(ex: dict[str, Any]) -> set[str]:
    """The stored files the box runs (compile.file_refs: a PDF's text and the panel too), never its AGENTS.md text:
    an example whose bytes are the AGENTS.md is a file of its own (Codex 23 Nov 2026: past.shas_of keys one sha
    once, the AGENTS.md won and the example could neither be read nor counted as the box's)."""
    from .compile import file_refs
    return {f["sha256"] for f in file_refs(ex) if isinstance(f.get("sha256"), str)}


def places_of(ex: dict[str, Any]) -> dict[str, Any]:
    """read_box's "places": the box's files place by place, as pull_box writes them and set_files sets them."""
    from .compile import SCRIPT_TYPES
    t = ex.get("type")
    ref = lambda f: {"name": f.get("name"), "sha256": f.get("sha256"), "size": f.get("size")}  # noqa: E731
    out: dict[str, Any] = {}
    if t in ("agent", "agent-python"):
        out["examples"] = [{**ref(f), **({"text": {"words": f["text"].get("words")}} if isinstance(f.get("text"), dict) else {})}
                           for f in ex.get("examples") or [] if isinstance(f, dict)]
    if t in SCRIPT_TYPES:
        out["scripts"] = [ref(f) for f in ex.get("scripts") or [] if isinstance(f, dict)]
        if t == "python":
            out["main"] = ex.get("main")
    form = ex.get("form") if isinstance(ex.get("form"), dict) else {}
    for key in ("schema", "rules"):
        if isinstance(form.get(key), dict):
            out[f"form_{key}"] = ref(form[key])
    if isinstance(ex.get("check"), dict):
        out["check"] = ref(ex["check"])
    return out


def read_pdfs(where: Where, who: Who, body: ToolChangesTry) -> None:
    """The text of every new PDF example the changes name, read before the room is held (a long PDF takes seconds;
    the room would wait): the same words the screen stores (/api/examples/pdf-text)."""
    shas = {f.sha256 for c in body.changes if c.do == "set_files" and c.files is not None and c.files.examples
            for f in c.files.examples if f.name.lower().endswith(".pdf") and f.sha256 not in _pdf_texts}
    if not shas:
        return
    from datetime import timedelta
    mine = {d["sha"] for d in _uploads(where.db).find(
        {"member": who.id, "sha": {"$in": sorted(shas)}, "at": {"$gte": q.now() - timedelta(seconds=UPLOADS_KEPT)}}, {"sha": 1})}
    for s in sorted(mine):  # a PDF the box has already keeps its text (_set_files): only the member's new ones
        _pdf_text(where.db, s)


def _pdf_text(db: Database, sha: str) -> dict[str, Any]:
    from . import blobs
    from .examples import pdf_text
    known = _pdf_texts.get(sha)
    if known and blobs.have(db, [known["sha256"]]):
        return known
    try:
        r = pdf_text(blobs.read(db, sha))
    except blobs.Missing:
        raise ToolError(404, "FILE_MISSING", "ไฟล์ PDF ที่ส่งไม่มีใน Server (อัปโหลดใหม่ด้วย push_box)") from None
    except ValueError as e:
        raise ToolError(422, "PDF_UNREADABLE", f"อ่าน PDF ไม่ได้: {e}") from None
    stored = blobs.put(db, r["text"].encode("utf-8"))
    if len(_pdf_texts) > 500:
        _pdf_texts.clear()
    _pdf_texts[sha] = {"sha256": stored["sha256"], "size": stored["size"], "pages": r["pages"], "words": r["words"]}
    return _pdf_texts[sha]


def _set_files(where: Where, who: Who, c: Any, ex: dict[str, Any], label: str, was: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """The box's executor with these files (c: ToolSetFiles) · what it says ("ไฟล์: AGENTS.md · ตัวอย่าง +1 −0")."""
    from datetime import timedelta

    from . import blobs
    from .compile import SCRIPT_TYPES
    from .pyscan import needed_packages
    t = ex.get("type")
    out = dict(ex)
    said: list[str] = []
    if c.agents_md is not None:
        if not isinstance(ex.get("agents_md"), str):
            raise ToolError(422, "NO_AGENTS_MD", f"กล่อง {label} ไม่มีคำสั่ง (AGENTS.md) (เป็นกล่องแบบ {t}) · เอา agents_md ออก")
        text = c.agents_md.replace("\r\n", "\n")  # a file written on Windows: as the box keeps it (past.text_sha)
        if text != ex["agents_md"]:
            out["agents_md"] = text
            said.append("AGENTS.md")
    f = c.files
    if f is not None:
        put = sorted(f.model_fields_set)
        sent = [x for k in put for x in (getattr(f, k) if isinstance(getattr(f, k), list) else [getattr(f, k)])]
        new = sorted({x.sha256 for x in sent} - _file_shas(was))
        if new:
            mine = {d["sha"] for d in _uploads(where.db).find(
                {"member": who.id, "sha": {"$in": new}, "at": {"$gte": q.now() - timedelta(seconds=UPLOADS_KEPT)}}, {"sha": 1})}
            if set(new) - mine:
                names = [x.name for x in sent if x.sha256 in set(new) - mine]
                raise ToolError(403, "FILE_NOT_YOURS", f"ไฟล์ {', '.join(dict.fromkeys(names))} ของกล่อง {label} ไม่ใช่ไฟล์ที่กล่องมีอยู่ "
                                "และไม่ได้อัปโหลดผ่านเครื่องมือนี้ในวันนี้ · ส่งด้วย push_box (มันอัปโหลดให้เอง)")
            missing = set(new) - blobs.have(where.db, new)
            if missing:
                raise ToolError(404, "FILE_MISSING", f"ไฟล์ {', '.join(x.name for x in sent if x.sha256 in missing)} ไม่มีใน Server แล้ว · ส่งใหม่ด้วย push_box")
        size = lambda s: blobs.stream(where.db, s).length  # noqa: E731
        for key, words in (("examples", "ตัวอย่าง"), ("scripts", "สคริปต์")):
            if key not in put:
                continue
            if (key == "examples" and t not in ("agent", "agent-python")) or (key == "scripts" and t not in SCRIPT_TYPES):
                raise ToolError(422, "PLACE_NOT_HERE", f"กล่อง {label} (แบบ {t}) ไม่มี{words} · เอา {key} ออก")
            old = [x for x in ex.get(key) or [] if isinstance(x, dict)]
            by = {(x.get("name"), x.get("sha256")): x for x in old}
            lst = []
            for x in getattr(f, key):
                keep = by.get((x.name, x.sha256))
                if keep is not None:
                    lst.append(keep)  # as it is: its size, a PDF's text
                    continue
                e: dict[str, Any] = {"name": x.name, "sha256": x.sha256, "size": size(x.sha256)}
                if key == "examples" and x.name.lower().endswith(".pdf"):
                    e["text"] = _pdf_text(where.db, x.sha256)
                lst.append(e)
            keys_old, keys_new = [(x.get("name"), x.get("sha256")) for x in old], [(x["name"], x["sha256"]) for x in lst]
            if keys_old == keys_new:
                continue
            out[key] = lst
            plus, minus = sum(1 for k in keys_new if k not in keys_old), sum(1 for k in keys_old if k not in keys_new)
            said.append(f"{words} +{plus} −{minus}" if plus or minus else f"{words} เรียงใหม่")
            if key == "scripts":  # the packages they import: found again, as the screen does on an upload
                out["packages"] = needed_packages({x["name"]: blobs.read(where.db, x["sha256"]).decode("utf-8", "replace") for x in lst})
        for key in ("form_schema", "form_rules", "check"):
            if key not in put:
                continue
            x = getattr(f, key)
            holder = dict(ex.get("form") or {}) if key != "check" else None
            cur = (holder or {}).get(key[5:]) if holder is not None else ex.get("check")
            if not isinstance(cur, dict):
                raise ToolError(422, "PLACE_NOT_HERE", f"กล่อง {label} ไม่มี{PLACES[key]} · เพิ่มหรือเอาออกทำบนจอ ส่งได้แค่เนื้อใหม่ของไฟล์ที่มีอยู่")
            if cur.get("name") != x.name:
                raise ToolError(422, "FILE_RENAMED", f"{PLACES[key]} ของกล่อง {label} ชื่อ {cur.get('name')} · เปลี่ยนชื่อไม่ได้ ส่งเนื้อใหม่ในชื่อเดิม")
            if cur.get("sha256") == x.sha256:
                continue
            ref = {**cur, "sha256": x.sha256, "size": size(x.sha256)}
            if holder is not None:
                out["form"] = {**(out.get("form") or holder), key[5:]: ref}
            else:
                out["check"] = ref
            said.append(f"{PLACES[key]}แทน")
    if not said:
        raise ToolError(422, "NOTHING_CHANGES", f"ไฟล์ที่ส่งของกล่อง {label} เหมือนที่กล่องมีอยู่แล้วทุกไฟล์ ไม่มีอะไรเปลี่ยน")
    return out, "ไฟล์: " + " · ".join(said)


# ---------------------------------------------------------------- boxes and pipes (step 3)

GATE_PORTS_SHOWN = {  # the names people see on a gate's ports (as editor/src/model.ts newGate makes them)
    "in": "เข้า", "out": "ออก", "in1": "1", "in2": "2", "pass": "จริง", "fail": "ไม่จริง", "new": "ใหม่", "dup": "ซ้ำ",
    "got": "ได้คิว", "none": "หมดคิว",
    "release": "สั่งปล่อย", "start": "เริ่มนับ", "arrived": "มาแล้ว", "late": "เกินเวลา",
}


def _gate_node(c: Any, nid: str, parent: str | None) -> dict[str, Any]:
    from .compile import GATE_PORTS
    need_in, outs = GATE_PORTS[c.gate]
    ins = ["in1", "in2"] if need_in == "many" else list(need_in)
    config = dict(c.config)
    if c.gate == "receive":
        config.setdefault("autostart", False)  # not said: it does not start runs by itself (the way doing less)
    if c.gate == "and":
        config.setdefault("mode", "pair")
        outs = [f"o_{p}" for p in ins]  # one way out per way in (model.ts andOutputs)
    config.pop("type", None)
    return {"id": nid, "kind": "gate", "parent": parent, "label": c.label,
            "inputs": [{"id": p, "name": GATE_PORTS_SHOWN.get(p, p)} for p in ins],
            "outputs": [{"id": p, "name": GATE_PORTS_SHOWN.get(p[2:] if p.startswith("o_") else p, p)} for p in outs],
            "gate": {"type": c.gate, **config}}


def _box_node(c: Any, nid: str, parent: str | None) -> dict[str, Any]:
    ex = {"type": "agent", "provider": "codex", "agents_md": c.agents_md} if c.agents_md else {"type": "none"}
    return {"id": nid, "kind": "box", "parent": parent, "label": c.label,
            "inputs": [{"id": pipes.uid("p"), "name": n, "required": True} for n in c.inputs],
            "outputs": [{"id": pipes.uid("p"), "name": n} for n in c.outputs],
            "executor": ex, "trigger": "each", "concurrency": None, "requires": []}


BOX_W, GATE_H, GAP = 231, 70, 50


def _height(n: dict[str, Any]) -> int:
    if n.get("kind") == "group":
        return int(n.get("h") or 260)
    if n.get("kind") == "gate":
        return GATE_H
    return 60 + 22 * max(len(n.get("inputs") or []), len(n.get("outputs") or []), 1)


def _place(nodes: dict[str, dict[str, Any]], node: dict[str, Any], parent: str | None, looked: list[tuple]) -> None:
    """Below everything already in its group (or at the top of the flow); the group grows to hold it. Nothing that
    is there moves (people tidy it on the screen)."""
    looked.append(("place", parent or ""))
    kids = [n for n in nodes.values() if (n.get("parent") or None) == parent and n["id"] != node["id"]]
    xs = [n.get("x") or 0 for n in kids]
    bottom = max(((n.get("y") or 0) + _height(n) for n in kids), default=0)
    node["x"], node["y"] = (min(xs) if xs else 40), bottom + GAP
    if parent:
        g = nodes[parent]
        need = node["y"] + _height(node) + GAP
        if int(g.get("h") or 260) < need:
            nodes[parent] = {**g, "h": need}


def _which(nodes: dict[str, dict[str, Any]], keys: dict[str, str], name: str) -> str:
    nid = keys.get(name, name)
    if nid not in nodes or nodes[nid].get("kind") not in ("box", "gate"):
        raise ToolError(404, "BOX_NOT_FOUND", f"ไม่มีกล่องหรือเกต {name} (รหัสกล่อง หรือ key ของกล่องที่เพิ่มก่อนหน้าในชุดนี้)")
    return nid


def _port(node: dict[str, Any], side: str, name: str) -> str:
    """A port by its name (found once on that side) or by its id. A name that is two ports, or is another port's id,
    has to be said by id (Codex 21 Nov 2026)."""
    mine = node.get("inputs" if side == "in" else "outputs") or []
    every = [*(node.get("inputs") or []), *(node.get("outputs") or [])]
    by_name = [p for p in mine if p.get("name") == name]
    by_id = [p for p in mine if p.get("id") == name]
    what = "ช่องรับ" if side == "in" else "ช่องส่ง"
    if by_id and not by_name:
        return by_id[0]["id"]
    if len(by_name) == 1 and not any(p.get("id") == name and p is not by_name[0] for p in every):
        return by_name[0]["id"]
    have = ", ".join(f"{p.get('name')} ({p.get('id')})" for p in mine) or "ไม่มี"
    if not by_name:
        raise ToolError(422, "PORT_NOT_FOUND", f"{node.get('label') or node['id']} ไม่มี{what}ชื่อหรือรหัส {name} · ที่มี: {have}")
    raise ToolError(422, "PORT_AMBIGUOUS", f"{what} {name} ของ {node.get('label') or node['id']} ชี้ได้หลายช่อง ให้ใช้รหัสช่องแทน · ที่มี: {have}")


@dataclass
class Lay:
    """What the layout changes of one request leave for after the play (item 228): the boxes placed (where they sit
    is then a field of the change, _things), the ways laid again through other frames (their route is compared,
    not their pieces: _same_ways), and every pipe asked for, with its ports as they were when it was played."""
    placed: set[str] = field(default_factory=set)
    rerouted: set[tuple[str, str]] = field(default_factory=set)
    asked: list[tuple[str, str, str, str, str, int | None]] = field(default_factory=list)


MOVES = {"x", "y", "parent"}  # a change of these alone is a move: not refused for a 🔒 (live.FREE_FIELDS)
KIND_SHOWN = {"box": "กล่อง", "gate": "เกต", "group": "กรุ๊ป", "sticker": "สติกเกอร์"}


def _group_of(nodes: dict[str, dict[str, Any]], keys: dict[str, str], name: str | None) -> str | None:
    """A group by its id or the key it was added with in this request; None = the top of the flow."""
    if name is None:
        return None
    gid = keys.get(name, name)
    if (nodes.get(gid) or {}).get("kind") != "group":
        raise ToolError(404, "GROUP_NOT_FOUND", f"ไม่มีกรุ๊ปรหัส {name} (ใส่ null = ชั้นบนสุดของผัง)")
    return gid


def _thing(nodes: dict[str, dict[str, Any]], keys: dict[str, str], name: str, kinds: tuple[str, ...]) -> str:
    """A box, gate, group or sticker (of these kinds) by its id or its key in this request."""
    nid = keys.get(name, name)
    kind = (nodes.get(nid) or {}).get("kind")
    if kind not in kinds:
        which = "/".join(KIND_SHOWN[k] for k in kinds)
        if kind is None:
            raise ToolError(404, "BOX_NOT_FOUND", f"ไม่มี{which} {name} (รหัส หรือ key ของที่เพิ่มก่อนหน้าในชุดนี้)")
        raise ToolError(422, "WRONG_KIND", f"{name} เป็น{KIND_SHOWN.get(kind, kind)} การแก้นี้ใช้กับ{which}เท่านั้น")
    return nid


def _inside(nodes: dict[str, dict[str, Any]], nid: str) -> set[str]:
    """The node and everything in it, to the bottom."""
    out, todo = {nid}, [nid]
    while todo:
        g = todo.pop()
        for n in nodes.values():
            if n.get("parent") == g and n["id"] not in out:
                out.add(n["id"])
                todo.append(n["id"])
    return out


def _in_group(nodes: dict[str, dict[str, Any]], gid: str | None) -> str:
    return f"กรุ๊ป {pipes.label(nodes, gid)}" if gid else "ชั้นบนสุดของผัง"


def _structure(where: Where, room: live.Room, who: Who, c: Any, nodes: dict[str, dict[str, Any]],
               edges: dict[str, dict[str, Any]], keys: dict[str, str], looked: list[tuple], said: list[str],
               scope: list[str], lay: Lay) -> None:
    """One change of boxes, pipes and the layout, played on the copy."""
    if c.do in ("add_box", "add_gate", "add_group"):
        parent = _group_of(nodes, keys, c.group)
        if c.do == "add_box":
            names = [*c.inputs, *c.outputs]
            if len(names) != len(set(names)):
                raise ToolError(422, "PORT_DUP", f"ชื่อช่องของกล่อง {c.label} ซ้ำกัน")
        nid = pipes.uid({"add_box": "b", "add_gate": "t", "add_group": "g"}[c.do])
        if c.do == "add_group":
            node = {"id": nid, "kind": "group", "parent": parent, "label": c.label, **({"detail": c.detail} if c.detail else {}),
                    "w": c.w, "h": c.h, "collapsed": False, "inputs": [], "outputs": []}
        else:
            node = (_box_node if c.do == "add_box" else _gate_node)(c, nid, parent)
        if getattr(c, "x", None) is not None:
            node["x"], node["y"] = c.x, c.y
        else:
            _place(nodes, node, parent, looked)
        nodes[nid] = node
        keys[c.key] = nid
        what = {"add_box": "กล่อง", "add_gate": "เกต", "add_group": "กรุ๊ป"}[c.do]
        said.append(f"เพิ่ม{what} {c.label}" + (f" ใน{_in_group(nodes, parent)}" if parent else ""))
        scope.append(f"new:{c.key}")
    elif c.do == "remove_box":
        if c.box not in nodes:
            raise ToolError(404, "BOX_NOT_FOUND", f"กล่อง {c.box} ถูกลบไปแล้วในชุดนี้")
        label = pipes.label(nodes, c.box)
        looked.append(("pipes", c.box))
        gone = pipes.remove(nodes, edges, c.box)
        said.append(f"ลบ{'เกต' if room.nodes[c.box].get('kind') == 'gate' else 'กล่อง'} {label}" + (f" (และท่อ {len(gone)} เส้นของมัน)" if gone else ""))
        scope.append(f"del:{where.name}/{c.box}")
    elif c.do == "add_port":
        b = _thing(nodes, keys, c.box, ("box", "gate", "group"))  # a group's port too (item 228)
        if nodes[b].get("kind") == "gate":
            raise ToolError(422, "GATE_PORTS", "ช่องของเกตเป็นไปตามชนิดของเกต เพิ่มเองไม่ได้")
        side = "inputs" if c.side == "in" else "outputs"
        if any(p.get("name") == c.name for p in nodes[b].get(side) or []):
            raise ToolError(422, "PORT_DUP", f"{pipes.label(nodes, b)} มีช่องชื่อ {c.name} อยู่แล้ว")
        looked.append(("ports", b))
        need = c.side == "in" and nodes[b].get("kind") == "box"
        p = {"id": pipes.uid("p"), "name": c.name, **({"required": True} if need else {})}
        nodes[b] = {**nodes[b], side: [*(nodes[b].get(side) or []), p]}
        said.append(f"เพิ่ม{'ช่องรับ' if c.side == 'in' else 'ช่องส่ง'} {c.name} ให้ {pipes.label(nodes, b)}")
        scope.append(f"port:{c.box}:{c.side}:{c.name}")
    elif c.do in ("connect", "disconnect"):
        a, z = _which(nodes, keys, c.from_.box), _which(nodes, keys, c.to.box)
        ap, zp = _port(nodes[a], "out", c.from_.port), _port(nodes[z], "in", c.to.port)
        looked += [("ports", a), ("ports", z)]
        what = f"{pipes.label(nodes, a)} · {pipes.port_name(nodes[a], ap)} → {pipes.label(nodes, z)} · {pipes.port_name(nodes[z], zp)}"
        if c.do == "connect":
            pipes.connect(nodes, edges, (a, ap), (z, zp), c.max_hops, looked)
            said.append(f"ต่อท่อ {what}" + (f" (วนได้ไม่เกิน {c.max_hops} รอบ)" if c.max_hops else ""))
        else:
            pipes.disconnect(nodes, edges, (a, ap), (z, zp), looked)
            said.append(f"ถอดท่อ {what}")
        lay.asked.append((c.do, a, ap, z, zp, c.max_hops if c.do == "connect" else None))
        scope.append(f"pipe:{c.from_.box}:{c.from_.port}>{c.to.box}:{c.to.port}")
    elif c.do == "move_into":
        _move_into(c, nodes, edges, keys, looked, said, scope, lay)
    elif c.do == "rename":
        b = _thing(nodes, keys, c.box, ("box", "gate", "group", "sticker"))
        looked.append(("named", b))
        was = pipes.label(nodes, b)
        n = dict(nodes[b])
        if c.label is not None:
            n["label"] = c.label
        if c.detail is not None:
            if c.detail:
                n["detail"] = c.detail
            else:
                n.pop("detail", None)
        nodes[b] = n
        parts = [f"เปลี่ยนชื่อ {was} เป็น {c.label}"] if c.label is not None and c.label != was else []
        parts += [f"แก้คำอธิบายของ {pipes.label(nodes, b)}"] if c.detail is not None else []
        said.append(" · ".join(parts) or f"ชื่อ {was} คงเดิม")
        scope.append(f"rename:{c.box}")
    elif c.do in ("rename_port", "remove_port"):
        b = _thing(nodes, keys, c.box, ("box", "group"))
        side = "inputs" if c.side == "in" else "outputs"
        pid = _port(nodes[b], c.side, c.port)
        looked.append(("ports", b))
        name = pipes.port_name(nodes[b], pid)
        if c.do == "rename_port":
            if any(p.get("name") == c.name and p.get("id") != pid for p in nodes[b].get(side) or []):
                raise ToolError(422, "PORT_DUP", f"{pipes.label(nodes, b)} มีช่องชื่อ {c.name} อยู่แล้ว")
            nodes[b] = {**nodes[b], side: [{**p, "name": c.name} if p.get("id") == pid else p for p in nodes[b].get(side) or []]}
            said.append(f"เปลี่ยนชื่อช่อง {name} ของ {pipes.label(nodes, b)} เป็น {c.name}")
            scope.append(f"port:{c.box}:{c.side}:{c.port}>{c.name}")
        else:
            looked.append(("at", b, pid))
            if pipes.into(edges, b, pid) or pipes.out_of(edges, b, pid):
                raise ToolError(409, "PORT_IN_USE", f"ช่อง {name} ของ {pipes.label(nodes, b)} ยังมีท่อต่ออยู่ · ถอดท่อก่อน (disconnect ในชุดเดียวกัน)")
            if nodes[b].get("on_fail") == pid:
                raise ToolError(409, "PORT_IS_FAIL", f"ช่อง {name} เป็นช่องพักงานของ {pipes.label(nodes, b)} · เลือกช่องพักงานใหม่ก่อน (set_fail_port)")
            nodes[b] = {**nodes[b], side: [p for p in nodes[b].get(side) or [] if p.get("id") != pid]}
            said.append(f"ลบช่อง {name} ของ {pipes.label(nodes, b)}")
            scope.append(f"port:{c.box}:{c.side}:{c.port}:del")
    elif c.do == "set_fail_port":
        b = _thing(nodes, keys, c.box, ("box",))
        looked.append(("ports", b))
        n = dict(nodes[b])
        if c.port is None:
            n.pop("on_fail", None)
            said.append(f"{pipes.label(nodes, b)} ไม่มีช่องพักงาน")
        else:
            n["on_fail"] = _port(n, "out", c.port)
            said.append(f"ช่องพักงานของ {pipes.label(nodes, b)} คือ {pipes.port_name(n, n['on_fail'])}")
        nodes[b] = n
        scope.append(f"fail:{c.box}")
    elif c.do == "place":
        for it in c.items:
            b = _thing(nodes, keys, it.box, ("box", "gate", "group", "sticker"))
            n = {**nodes[b], "x": it.x, "y": it.y}
            if it.w is not None or it.h is not None:
                if n.get("kind") not in ("group", "sticker"):
                    raise ToolError(422, "NO_SIZE", f"{pipes.label(nodes, b)} ไม่มีขนาดให้ตั้ง (w, h ใช้กับกรุ๊ปและสติกเกอร์)")
                n.update({k: v for k, v in (("w", it.w), ("h", it.h)) if v is not None})
            nodes[b] = n
            lay.placed.add(b)
        said.append(f"จัดตำแหน่ง {len(c.items)} ชิ้น")
    else:  # a kind bodies.ToolChange has and this does not: never guessed
        raise ToolError(500, "UNKNOWN_CHANGE", f"Server ยังไม่รู้จักการแก้ {c.do}")


def _move_into(c: Any, nodes: dict[str, dict[str, Any]], edges: dict[str, dict[str, Any]], keys: dict[str, str],
               looked: list[tuple], said: list[str], scope: list[str], lay: Lay) -> None:
    """A box, gate or group into another group (item 228). Every way with one end in what moves and the other out of
    it is taken apart and laid again from the new place (pipes.disconnect / connect: the pieces only it used go, the
    group ports it needs come); its ceiling (maxHops) stays. A way that cannot be taken apart is refused, as there."""
    nid = _thing(nodes, keys, c.box, ("box", "gate", "group"))
    to = _group_of(nodes, keys, c.group)
    label = pipes.label(nodes, nid)
    if (nodes[nid].get("parent") or None) == to:
        raise ToolError(422, "SAME_GROUP", f"{label} อยู่ใน{_in_group(nodes, to)}อยู่แล้ว")
    moving = _inside(nodes, nid)
    if to in moving:
        raise ToolError(422, "GROUP_IN_ITSELF", f"ย้ายกรุ๊ป {label} เข้าไปในตัวมันเองไม่ได้")
    ends = {m for m in moving if nodes[m].get("kind") in ("box", "gate")}
    looked.append(("ports", nid))
    looked += [("pipes", m) for m in sorted(ends)]
    cross: list[tuple[str, str, int | None]] = []
    for (a, z), es in sorted(pipes.ways(nodes, edges).items()):
        if (a.split(":", 1)[0] in ends) == (z.split(":", 1)[0] in ends):
            continue
        hops = {edges[e]["maxHops"] for e in es if edges[e].get("maxHops") is not None}
        if len(hops) > 1:
            raise ToolError(409, "PIPE_SHARED", f"ย้าย {label} ไม่ได้: ท่อ {pipes.label(nodes, a.split(':', 1)[0])} → "
                                                f"{pipes.label(nodes, z.split(':', 1)[0])} มีหลายทางที่วนได้ไม่เท่ากัน · ให้หัวหน้าย้ายบนจอ")
        cross.append((a, z, next(iter(hops), None)))

    def end(x: str) -> tuple[str, str]:
        node, port = x.split(":", 1)
        return node, port

    def at_groups() -> set[tuple[str, str]]:
        return {(x["node"], x["port"]) for e in edges.values() for x in (e.get("from") or {}, e.get("to") or {})
                if (nodes.get(x.get("node")) or {}).get("kind") == "group"}
    had = at_groups()
    ports_before = {g: {p["id"] for k in ("inputs", "outputs") for p in nodes[g].get(k) or []}
                    for g, n in nodes.items() if n.get("kind") == "group"}
    try:
        for a, z, _h in cross:
            pipes.disconnect(nodes, edges, end(a), end(z), looked)
        nodes[nid] = {**nodes[nid], "parent": to}
        if c.x is not None:
            nodes[nid] = {**nodes[nid], "x": c.x, "y": c.y}
        else:
            n = dict(nodes[nid])
            _place(nodes, n, to, looked)
            nodes[nid] = n
        for a, z, h in cross:
            pipes.connect(nodes, edges, end(a), end(z), h, looked)
    except pipes.PipeError as e:
        raise ToolError(e.status, e.code, f"ย้าย {label} ไม่ได้: {e.message}") from None
    _keep_people_ports(nodes, edges, had, ports_before, at_groups())
    lay.placed.add(nid)
    lay.rerouted |= {(a, z) for a, z, _h in cross}
    said.append(f"ย้าย {label} เข้า{_in_group(nodes, to)}" + (f" (วางท่อ {len(cross)} ทางใหม่ผ่านขอบกรุ๊ป)" if cross else ""))
    scope.append(f"move:{c.box}>{c.group}")


def _keep_people_ports(nodes: dict[str, dict[str, Any]], edges: dict[str, dict[str, Any]], had: set[tuple[str, str]],
                       ports_before: dict[str, set[str]], has: set[tuple[str, str]]) -> None:
    """After a move: a port people made on a group that the move left with nothing, and a port the tool added on the
    same side of the same group for it, are one: the pipes go back to the people's port (its name stays) and the
    tool's goes (owner's เฝ้า 4: the ports there are named · item 228)."""
    for g, before in ports_before.items():
        if g not in nodes:
            continue
        for side in ("inputs", "outputs"):
            ports = nodes[g].get(side) or []
            emptied = [p["id"] for p in ports if p["id"] in before and not p["id"].startswith(pipes.TOOL_PORT)
                       and (g, p["id"]) in had and (g, p["id"]) not in has]
            added = [p["id"] for p in ports if p["id"] not in before and p["id"].startswith(pipes.TOOL_PORT)]
            for old, new in zip(emptied, added):
                for eid, e in list(edges.items()):
                    e2 = {k: ({**v, "port": old} if isinstance(v, dict) and (v.get("node"), v.get("port")) == (g, new) else v)
                          for k, v in e.items()}
                    if e2 != e:
                        edges[eid] = e2
                nodes[g] = {**nodes[g], side: [p for p in nodes[g].get(side) or [] if p["id"] != new]}


def _stable(x: tuple, keys: dict[str, str], room: live.Room, nodes: dict[str, dict[str, Any]]) -> str:
    """The name in the scope of one thing read: what this request makes is new at every ลอง (a box's id, its ports',
    a group port the tool adds), so it is named by what stays (the box's key, the port's name), not by its id
    (Codex 21 Nov 2026: a new AI box with pipes in and out was refused SCOPE_CHANGED with nobody changing anything)."""
    new = {nid: f"new:{k}" for k, nid in keys.items()}
    out = [str(x[0])]
    if len(x) > 1:
        out.append(new.get(str(x[1]), str(x[1])))
    if len(x) > 2:
        nid, pid = str(x[1]), str(x[2])
        had = {p.get("id") for p in [*(room.nodes.get(nid, {}).get("inputs") or []), *(room.nodes.get(nid, {}).get("outputs") or [])]}
        out.append(pid if pid in had else f"+{pipes.port_name(nodes[nid], pid) if nid in nodes else pid}")
    return "·".join(out)


def _looked(room: live.Room, x: tuple) -> Any:
    """The value, in the room now, of one thing a change read to decide."""
    kind = x[0]
    if kind == "ports":
        n = room.nodes.get(x[1])
        return {k: n.get(k) for k in ("kind", "parent", "inputs", "outputs")} if n else None
    if kind == "at":  # every pipe at one port, none too
        return sorted((e for e in room.edges.values() if {"node": x[1], "port": x[2]} in (e.get("from"), e.get("to"))), key=lambda e: e["id"])
    if kind == "pipes":  # every pipe at a box
        return sorted((e for e in room.edges.values() if x[1] in ((e.get("from") or {}).get("node"), (e.get("to") or {}).get("node"))),
                      key=lambda e: e["id"])
    if kind == "edge":
        return room.edges.get(x[1])
    if kind == "named":  # a name changed by someone after ลอง (item 228): ลองใหม่, not written over
        n = room.nodes.get(x[1])
        return {k: n.get(k) for k in ("label", "detail")} if n else None
    if kind == "place":  # where the boxes of a group are, and its size
        parent = x[1] or None
        kids = sorted(([n["id"], n.get("x"), n.get("y"), _height(n)] for n in room.nodes.values()
                       if (n.get("parent") or None) == parent), key=lambda k: k[0])
        g = room.nodes.get(parent) if parent else None
        return {"kids": kids, "h": g.get("h") if g else None}
    return None


def _view(x: dict[str, Any] | None, fields: list[str] | None) -> Any:
    if x is None:
        return None
    x = _bare(x)
    if fields is None:
        return {k: v for k, v in x.items() if k not in FREE}
    return {k: x[k] for k in fields if k in x}


def _bare(node: dict[str, Any]) -> dict[str, Any]:
    """A box without the version of its Agent (executor.agent.rev): a record written before boxes held it (item 189
    step 2ก) still knows its box when the room has it with the version."""
    ex = node.get("executor")
    ref = ex.get("agent") if isinstance(ex, dict) else None
    if not isinstance(ref, dict) or "rev" not in ref:
        return node
    return {**node, "executor": {**ex, "agent": {k: v for k, v in ref.items() if k != "rev"}}}


def _things(room: live.Room, nodes: dict[str, dict[str, Any]], edges: dict[str, dict[str, Any]],
            placed: set[str] | frozenset[str] = frozenset()) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """What the copy has different from the room: {"node:<id>" | "edge:<id>": {before, after, fields, label}} and the
    ops that write it. fields None = the whole thing (new, or removed); a list = the fields changed. Where a box sits
    (FREE) is a field only of the boxes a change of this request placed (move_into, place: item 228)."""
    things: dict[str, Any] = {}
    for nid in [*room.nodes, *(n for n in nodes if n not in room.nodes)]:
        a, b = room.nodes.get(nid), nodes.get(nid)
        if a == b:
            continue
        lab = str((b or a).get("label") or nid)
        if a is None or b is None:
            things[f"node:{nid}"] = {"before": a, "after": b, "fields": None, "label": lab}
        else:
            fields = sorted(k for k in {*a, *b} if a.get(k, _NONE) != b.get(k, _NONE) and (k not in FREE or nid in placed))
            if fields:
                things[f"node:{nid}"] = {"before": {k: a[k] for k in fields if k in a}, "after": {k: b[k] for k in fields if k in b},
                                         "fields": fields, "label": lab}
    for eid in [*room.edges, *(e for e in edges if e not in room.edges)]:
        a, b = room.edges.get(eid), edges.get(eid)
        if a != b:
            things[f"edge:{eid}"] = {"before": a, "after": b, "fields": None, "label": eid}
    return things, _ops(things, "after")


_NONE = object()


def _op(key: str, th: dict[str, Any], to: str) -> dict[str, Any]:
    kind, oid = key.split(":", 1)
    v = th[to]
    if kind == "edge":
        return {"k": "edge", "id": oid, "v": v}
    if v is None:
        return {"k": "node", "id": oid, "del": True}
    if th["fields"] is None:
        return {"k": "node", "id": oid, "set": {k: x for k, x in v.items() if k != "id"}, "new": True}
    return {"k": "node", "id": oid, "set": {k: v[k] for k in th["fields"] if k in v}, "unset": [k for k in th["fields"] if k not in v]}


def _ops(things: dict[str, Any], to: str, only: set[str] | None = None) -> list[dict[str, Any]]:
    """The ops that make these things as they are `to` ("after" | "before"), in an order a screen can follow: boxes
    first, then pipes, a box going last."""
    ops = [_op(k, th, to) for k, th in things.items() if only is None or k in only]
    rank = lambda o: 3 if o.get("del") else 2 if o["k"] == "edge" else 0 if o.get("new") else 1  # noqa: E731
    return sorted(ops, key=rank)


def _routes(r: dict[str, Any]) -> set[tuple[str, str, str, Any]]:
    return {(k, x["box"], x["port"], x.get("maxHops")) for k, xs in (r.get("routes") or {}).items() for x in xs}


def _same_ways(body: ToolChangesTry, keys: dict[str, str], now_r: dict[str, Any], after_r: dict[str, Any],
               room: live.Room, nodes: dict[str, dict[str, Any]], edges: dict[str, dict[str, Any]], lay: "Lay") -> list[list[str]]:
    """Every way of the flow that this request did not ask for is what it was (Codex 21 Nov 2026: a group port used
    again may carry more than meant): the routes before and after, compared; only those asked for differ. Returns
    the ways it adds ([from box:port, to box:port]: a put back keeps every other way, _still_needed).
    The routes of the check keep the first way between two ports only (ROUTE_DUP): every piece of every other way
    (pipes.ways) is also still there, as it was (Codex 21 Nov 2026)."""
    before, after = _routes(now_r), _routes(after_r)
    added, lost = after - before, before - after
    want_add, want_lost = set(), set()
    gone = {keys.get(c.box, c.box) for c in body.changes if c.do == "remove_box"}
    # the ports as the pipe named them when it was played (a port renamed or removed later in the request: item 228)
    for do, a, ap, z, zp, hops in lay.asked:
        if a in gone or z in gone:
            continue
        if do == "connect":
            want_add.add((f"{a}:{ap}", z, zp, hops))
        else:
            want_lost |= {r for r in before if r[:3] == (f"{a}:{ap}", z, zp)}
    want_lost |= {r for r in before if r[0].split(":", 1)[0] in gone or r[1] in gone}
    # a way asked for and taken away again in the same request is neither
    if added != want_add - want_lost or lost != want_lost - want_add:
        def say(rs):
            return "; ".join(f"{pipes.label(nodes, f.split(':', 1)[0]) if f.split(':', 1)[0] in nodes else f} → "
                             f"{pipes.label(nodes, b) if b in nodes else b}" for f, b, _p, _h in sorted(rs, key=str)[:5])
        extra, missing = (added - want_add) | (lost - want_lost), (want_add - added) | (want_lost - lost)
        raise ToolError(409, "OTHER_WAYS_CHANGE", "ไม่รับ: การแก้นี้จะเปลี่ยนทางเดินของท่อเส้นอื่นด้วย"
                        + (f" ({say(extra)})" if extra else "") + (f" · ทางที่ขอไม่เกิดขึ้น ({say(missing)})" if missing else "")
                        + " · ให้หัวหน้าต่อบนจอ หรือบอกให้แก้เครื่องมือ")
    lost_ways = {(r[0], f"{r[1]}:{r[2]}") for r in want_lost}
    for (a, z), es in pipes.ways(room.nodes, room.edges).items():
        if (a, z) in lost_ways or (a, z) in lay.rerouted or a.split(":", 1)[0] in gone or z.split(":", 1)[0] in gone:
            continue  # rerouted: laid again through other frames (move_into), its route compared above
        cut = [eid for eid in es if edges.get(eid) != room.edges.get(eid)]
        if cut:
            raise ToolError(409, "OTHER_WAYS_CHANGE", f"ไม่รับ: การแก้นี้จะตัดช่วงท่อ ({', '.join(cut[:3])}) ที่ทาง "
                            f"{pipes.label(nodes, a.split(':', 1)[0])} → {pipes.label(nodes, z.split(':', 1)[0])} ใช้อยู่ · "
                            "ให้หัวหน้าต่อบนจอ หรือบอกให้แก้เครื่องมือ")
    return sorted([r[0], f"{r[1]}:{r[2]}"] for r in added)


def _told(plan: dict[str, Any]) -> list[dict[str, Any]]:
    """The answer's "changes": every change asked, in order (a box added or a pipe connected too, not only the text
    of a box: the pilot of Part B read an empty list as "nothing changes", 21 Nov 2026). A record written before this
    has only its boxes' text: told as it was."""
    if "changes" in plan:
        return plan["changes"]
    return [{"do": "edit_text", "box": b, "label": i["label"], "what": " · ".join(i["said"])} for b, i in plan["boxes"].items()]


def _shown(plan: dict[str, Any]) -> dict[str, Any]:
    """The plan as the tool sees it (not the executors themselves)."""
    th = plan.get("things") or {}
    return {
        "changes": _told(plan),
        "said": plan.get("said") or [],
        "pieces": {"boxes_added": sum(1 for k, t in th.items() if k.startswith("node:") and t["before"] is None),
                   "boxes_removed": sum(1 for k, t in th.items() if k.startswith("node:") and t["after"] is None),
                   "pipes_added": sum(1 for k, t in th.items() if k.startswith("edge:") and t["before"] is None),
                   "pipes_removed": sum(1 for k, t in th.items() if k.startswith("edge:") and t["after"] is None),
                   "changed": sorted(t["label"] for k, t in th.items() if k.startswith("node:") and t["fields"])},
        "scope": plan["scope"], "touches": plan["scope_items"],
        "new_errors": plan["new_errors"], "errors_before": plan["errors_before"], "old_versions": plan["old"],
    }


def attempt(where: Where, who: Who, body: ToolChangesTry) -> dict[str, Any]:
    """ลอง. Writes nothing: the room, the library, the history and the old versions are as they were (a new PDF's
    text is stored, as the screen stores it on an upload: read_pdfs)."""
    read_pdfs(where, who, body)
    with live.opened(where.db, where.name, where.folder, where.project_lock) as room:
        plan = _plan(where, room, who, body)
    out = _shown(plan)
    out["ok"] = not plan["new_errors"]
    out["say"] = ("ส่งจริงได้: ใช้ changes เดิมกับ base เดิม และ scope นี้"
                  + (" · มีรุ่นเก่า ถ้าตั้งใจย้อน ใส่ rollback เป็นรหัสกล่องพร้อมเหตุผลใน why" if plan["old"] else "")
                  if out["ok"] else "ส่งจริงไม่ได้: จะเกิดข้อผิดใหม่ในผัง (new_errors) แก้ให้หายก่อน")
    return out


# ---------------------------------------------------------------- ส่งจริง

def _die_after(state: str) -> None:
    """For tests only (tests/test_tool.py): the Server stops right after this state, as if the plug were pulled."""
    if os.environ.get("ANVIL_TEST_TOOL_DIE_AFTER") == state:
        os._exit(3)


def _fp(body: ToolChanges) -> str:
    """The request's fingerprint: an edit_text that says no agent is what it was before step 2ข (Codex 22 Nov 2026:
    a record written before it, sent again with its id, was REQUEST_REUSED: the new field came in as agent null)."""
    d = body.model_dump(by_alias=True)
    for c in d["changes"]:
        if c.get("do") == "edit_text" and c.get("agent") is None:
            c.pop("agent", None)
    return rev(d)


def _requests(where: Where):
    return store.for_flow(where.db, where.name).change_requests


def apply(where: Where, who: Who, body: ToolChanges) -> dict[str, Any]:
    """ส่งจริง: everything or nothing (module docstring)."""
    reqs = _requests(where)
    read_pdfs(where, who, body)
    with live.opened(where.db, where.name, where.folder, where.project_lock) as room:
        doc = reqs.find_one({"member_id": who.id, "request_id": body.request_id})
        again = None
        if doc is not None:
            if doc["fp"] != _fp(body):
                raise ToolError(409, "REQUEST_REUSED", f"เลขคำขอ {body.request_id} ใช้กับการแก้อื่นไปแล้ว · ใช้เลขใหม่ทุกครั้งที่แก้")
            if doc["state"] in OPEN_STATES:
                doc = _settle(where, room, doc)
            if doc["state"] != STOPPED:
                return _answer(doc)
            again = doc["_id"]  # stopped before it wrote anything: the same change is checked again and goes on
        plan = _plan(where, room, who, body)
        if plan["scope"] != body.scope:
            raise ToolError(409, "SCOPE_CHANGED", "สิ่งที่การแก้นี้กระทบไม่เหมือนตอนลองแล้ว (มีคนเปลี่ยนผังระหว่างนั้น) · ลองใหม่อีกครั้ง",
                            {"touches": plan["scope_items"], "scope": plan["scope"]})
        if plan["new_errors"]:
            raise ToolError(422, "NEW_ERRORS", "ไม่รับ: การแก้นี้ทำให้ผังมีข้อผิดใหม่", plan["new_errors"])
        olds = {o["box"] for o in plan["old"]}
        if olds - set(body.rollback):
            raise ToolError(409, "OLD_VERSION", "ไม่รับ: เป็นรุ่นเก่าที่กล่องเคยเปลี่ยนผ่านมาแล้ว "
                            + " · ".join(f"{o['label']} ({', '.join(o['what'])})" for o in plan["old"] if o["box"] not in body.rollback)
                            + " · ถ้าตั้งใจย้อนรุ่นจริง ใส่รหัสกล่องใน rollback และเหตุผลใน why", plan["old"])
        if set(body.rollback) - olds:
            raise ToolError(422, "NOT_A_ROLLBACK", f"บอกว่าย้อนรุ่นกล่อง {', '.join(sorted(set(body.rollback) - olds))} แต่ของที่ส่งไม่ใช่รุ่นเก่าของกล่องนั้น · เอาออกจาก rollback")
        if not _keep_old(where, plan, who):
            raise ToolError(503, "PAST_DUE", "Server จดรุ่นเก่าของกล่องไม่ได้ทั้งในฐานข้อมูลและในไฟล์ (ดิสก์อาจเต็ม) · ยังไม่ได้แก้อะไร "
                            "รอสักครู่แล้วลองใหม่ ถ้ายังไม่ได้ให้บอกเจ้าของ")
        fields = {"member_id": who.id, "request_id": body.request_id, "fp": _fp(body),
                  "who": {"id": who.id, "name": who.name, "side": who.side}, "why": body.why, "rollback": list(body.rollback),
                  "state": "planned", "plan": {k: plan[k] for k in ("ops", "things", "made", "said", "changes", "ways_added", "agents", "boxes", "scope_items")},
                  "created_at": q.now()}
        if again:
            if not reqs.update_one({"_id": again, "state": STOPPED},
                                   {"$set": fields, "$unset": {"finished_at": "", "error": ""}}).modified_count:
                raise ToolError(409, "BUSY", "คำขอเลขนี้กำลังทำอยู่ · รอสักครู่แล้วส่งเลขเดิมอีกครั้ง")
            doc = {"_id": again, **fields}
        else:
            doc = {"_id": q.new_id("cr"), **fields}
            try:
                reqs.insert_one(doc)
            except DuplicateKeyError:
                raise ToolError(409, "BUSY", "คำขอเลขนี้กำลังทำอยู่ · รอสักครู่แล้วส่งเลขเดิมอีกครั้ง") from None
        _die_after("planned")
        if history.due(where.db, where.name) or set(STRUCTURE) & {c.do for c in body.changes}:
            # the flow as it was before, to go back to (as the room does; a box or a pipe changed: every time)
            history.point(where.db, where.name, room.flow(), "auto", who.name)
        try:
            _write_library(where, room, doc)
        except Exception:
            _put_library_back(where, room, doc)
            _end(reqs, doc, FAILED, error="เขียนคลัง Agent ไม่ได้ ไม่มีอะไรเปลี่ยน")
            raise
        doc = _step(reqs, doc, "library")
        _die_after("library")
        return _answer(_finish(where, room, doc))


def _keep_old(where: Where, plan: dict[str, Any], who: Who) -> bool:
    """What every box and Agent of the plan has now and will not have: old, kept before anything is written (Codex
    21 Nov 2026: rows memory alone held were lost when the Server stopped after the answer "done"). A change that
    never happens leaves rows of what a box still has: harmless (past.old never counts what a box has now). The
    writes after (agents.update · live) keep the same rows again: a row twice is harmless."""
    ok = True
    afters = _afters(plan)
    for b, info in plan["boxes"].items():
        if not info["agent"]:
            ok = past.remember(store.for_flow(where.db, where.name), "box", b, info["was"], afters[b], who.name) and ok
    for aid, ch in plan["agents"].items():
        # a copy it makes (this_box): what the Agent had before it was split off is old for the copy too (Codex 22
        # Nov 2026: changed 4 → 6 on the split, then back to 4 on the copy, no warning)
        before = ch["before"]["def"] if ch["before"] is not None else ch.get("from")
        if before is not None:
            ok = past.remember(where.db, "agent", aid, before, ch["after"], who.name) and ok
    return ok


def _open_ids(where: Where) -> set[str]:
    """The records of this factory not finished: their marks in the flow file stay, however many (Codex 21 Nov
    2026: a mark cut off while its record is open would make a change the folder has look like one it never had)."""
    return {d["_id"] for d in _requests(where).find({"state": {"$in": list(OPEN_STATES)}}, {"_id": 1})}


def _step(reqs, doc: dict[str, Any], state: str, **more: Any) -> dict[str, Any]:
    reqs.update_one({"_id": doc["_id"]}, {"$set": {"state": state, **more}})
    return {**doc, "state": state, **more}


def _end(reqs, doc: dict[str, Any], state: str, result: dict[str, Any] | None = None, error: str | None = None) -> dict[str, Any]:
    s = {"state": state, "finished_at": q.now(), **({"result": result} if result else {}), **({"error": error} if error else {})}
    reqs.update_one({"_id": doc["_id"]}, {"$set": s})
    return {**doc, **s}


def _answer(doc: dict[str, Any]) -> dict[str, Any]:
    if doc["state"] == FAILED:
        raise ToolError(409, "REQUEST_FAILED", f"คำขอ {doc['request_id']} ไม่สำเร็จ: {doc.get('error') or ''} · อ่านกล่องใหม่แล้วส่งเลขคำขอใหม่")
    if doc["state"] == "undoing":
        raise ToolError(503, "UNDOING", f"คำขอ {doc['request_id']} ไม่สำเร็จ ({doc.get('error') or ''}) กำลังคืนค่าแต่ยังบันทึกลงโฟลเดอร์ไม่ได้ "
                        "ระบบจะลองเอง · ส่งเลขคำขอเดิมอีกครั้งเพื่อดูผล")
    if doc["state"] != DONE:
        raise ToolError(503, "NOT_IN_FOLDER", "แก้แล้วแต่ยังบันทึกลงโฟลเดอร์ไม่ได้ ระบบจะลองเอง · ส่งเลขคำขอเดิมอีกครั้งเพื่อดูผล")
    return doc["result"]


def _agent_after(ch: dict[str, Any]) -> dict[str, Any]:
    """An Agent of a plan as the change leaves it in the library."""
    return {"name": _agent_name(ch), "def": ch["after"]}


def _agent_name(ch: dict[str, Any]) -> str:
    return ch["name"] if ch["before"] is None else ch["before"]["name"]  # a copy (this_box) has its own


def _write_library(where: Where, room: live.Room, doc: dict[str, Any]) -> None:
    """The plan's Agents into the library, each still as the plan read it and still used by the boxes it was used by
    then (checked and written under agents.LOCK: who uses it is found again here, right before the write) · a copy
    for one box (this_box) made with the id the plan gave it."""
    from .agents import LOCK, OldNotKept, create, update
    plan = doc["plan"]
    with LOCK:
        lib = _library(where.lib, set(plan["agents"]))
        for aid, ch in plan["agents"].items():
            now = lib.get(aid)
            if now == _agent_after(ch):
                continue  # written already (finishing a change after a stop)
            if ch["before"] is None:
                if now is not None:
                    raise ToolError(409, "STALE", f"มี Agent รหัส {aid} ในคลังแล้ว (ไม่ใช่สำเนาที่คำขอนี้ทำ) · ลองใหม่อีกครั้ง")
                create(where.lib, AgentCreate.model_validate({"id": aid, "name": ch["name"], "category": ch.get("category") or "",
                                                              "total": 1, "def": ch["after"]}))
                continue
            if now != ch["before"]:
                raise ToolError(409, "STALE", f"Agent {ch['before']['name']} ในคลังถูกแก้ไปแล้วระหว่างนั้น · อ่านกล่องใหม่แล้วค่อยแก้")
            # a record written before step 2ข has no units: the boxes of its plan were all of them then
            want = ch.get("units") or sorted(f"{where.name}/{b}" for b, i in plan["boxes"].items() if i["agent"] == aid)
            unknown: list[str] = []
            units = _units(where, room, aid, unknown)
            who = Who(**doc["who"])
            _all_counted(where, who, unknown, ch["before"]["name"])
            if sorted(units) != sorted(want):
                moved = _say_units(where, who, sorted(set(units) ^ set(want)))
                raise ToolError(409, "SCOPE_CHANGED", f"Agent {ch['before']['name']} เปลี่ยนกล่องที่ใช้ระหว่างนั้น "
                                f"({', '.join(moved[:5])}) · ลองใหม่อีกครั้ง")
            try:
                update(where.lib, aid, AgentUpdate.model_validate({"def": ch["after"], "base": _agent_rev(ch["before"])}))
            except OldNotKept as e:  # kept by _keep_old already, unless the database and the disk failed since
                raise ToolError(503, "PAST_DUE", str(e)) from None


def _put_library_back(where: Where, room: live.Room, doc: dict[str, Any]) -> list[str]:
    """A change that will not finish: its Agents as they were (only those still as it wrote them) · a copy it made
    taken away, unless a box uses it or some factory's flow could not be read (then it stays, said: returns why, Codex
    22 Nov 2026: a box there may use it)."""
    from .agents import LOCK, drop_copy, put_back
    kept = []
    with LOCK:
        for aid, ch in doc["plan"]["agents"].items():
            if ch["before"] is not None:
                put_back(where.lib, aid, ch["after"], ch["before"]["def"])
            elif where.lib.agents.find_one({"_id": aid}, {"_id": 1}):
                unknown: list[str] = []
                if _units(where, room, aid, unknown):
                    kept.append(f"Agent {ch['name']} (สำเนาที่แยกให้กล่อง) ยังอยู่ เพราะมีกล่องใช้แล้ว")
                elif unknown:
                    kept.append(f"Agent {ch['name']} (สำเนาที่แยกให้กล่อง) ยังอยู่ เพราะอ่านผังของบางโรงงานไม่ได้ "
                                "ยืนยันไม่ได้ว่าไม่มีกล่องใช้ (ลบเองได้ในคลังเมื่อไม่มีใครใช้)")
                else:
                    drop_copy(where.lib, aid, _agent_after(ch))
    return kept


def _afters(plan: dict[str, Any]) -> dict[str, Any]:
    """What each box whose words change runs after the change."""
    return {b: plan["things"][f"node:{b}"]["after"]["executor"] for b in plan["boxes"]}


def _at(where: Where, room: live.Room, doc: dict[str, Any]) -> dict[str, str]:
    """Everything this change writes, as it is now: "before" (as it found it) · "after" (as it left it) · "other"
    (someone else's). Each library Agent; each box, gate, group and pipe by what the change wrote of it (a box's words
    with its Agent ref: an Agent taken off it and words of its own given is "other", even while the library is as the
    change left it · a pipe anybody changed, its ceiling too, is "other", Codex 21 Nov 2026)."""
    plan = doc["plan"]
    lib = _library(where.lib, set(plan["agents"]))
    at: dict[str, str] = {}
    for aid, ch in plan["agents"].items():
        now = lib.get(aid)  # a copy (this_box) not made yet: None, as it found it
        at[f"agent:{aid}"] = ("after" if now == _agent_after(ch) else "before" if now == ch["before"] else "other")
    for key, th in plan["things"].items():
        kind, oid = key.split(":", 1)
        v = _view((room.nodes if kind == "node" else room.edges).get(oid), th["fields"])
        at[key] = ("after" if v == _view(th["after"], th["fields"]) else "before" if v == _view(th["before"], th["fields"])
                   else "other")
    return at


def _labels(plan: dict[str, Any], at: dict[str, str], state: str) -> str:
    out = []
    for k, v in at.items():
        if v == state:
            kind, key = k.split(":", 1)
            th = plan["things"].get(k)
            out.append(f"Agent {_agent_name(plan['agents'][key])}" if kind == "agent"
                       else f"ท่อ {_pipe_words(plan, th)}" if kind == "edge" else f"{th['label']}")
    return ", ".join(out)


def _pipe_words(plan: dict[str, Any], th: dict[str, Any]) -> str:
    e = th["after"] or th["before"] or {}
    names = {k.split(":", 1)[1]: t["label"] for k, t in plan["things"].items() if k.startswith("node:")}
    a, b = (e.get("from") or {}).get("node"), (e.get("to") or {}).get("node")
    return f"{names.get(a, a)} → {names.get(b, b)}"


def _undo(where: Where, room: live.Room, doc: dict[str, Any]) -> tuple[bool, list[str], list[str], list[str]]:
    """A change that will not finish (holding room.lock): what it wrote goes back, what anybody else wrote stays: an
    Agent only while the library still has this change's words, a box / gate / pipe only while it is as the change
    left it. And what someone else's work needs since stays too (_still_needed). Done again after a stop (all of it
    is "only while"). (True when the folder has it too, what stayed, the pipes not put back, the copies a box still
    uses)."""
    plan = doc["plan"]
    _put_library_back(where, room, doc)
    at = _at(where, room, doc)
    back, stays, skipped = _still_needed(plan, room, {k for k, v in at.items() if v == "after" and k in plan["things"]})
    if back:
        live.put_checked(room, _ops(plan["things"], "before", back), f"tool:{doc['who']['id']}", doc["who"]["name"])
    _die_after("undo-room")
    kept = _put_library_back(where, room, doc)  # a copy its box no longer uses: taken away now
    # written even when nothing went back here: after a stop the room opens with the boxes of an Agent as the library
    # has them now (put back), while the folder may still hold this change's words for them (a later save of the
    # owner's screen would take those as newer and put them back in the library: api._sync_agents)
    return live.write_now(where.db, room, where.project_lock) is None, stays, skipped, kept


def _play(nodes: dict[str, dict[str, Any]], edges: dict[str, dict[str, Any]], ops: list[dict[str, Any]]) -> None:
    """Ops on copies, as live.put_checked puts them in the room."""
    for op in ops:
        oid = op["id"]
        if op["k"] == "edge":
            if op["v"] is None:
                edges.pop(oid, None)
            else:
                edges[oid] = {**op["v"], "id": oid}
        elif op.get("del"):
            nodes.pop(oid, None)
        else:
            cur = nodes.get(oid) or {"id": oid}
            nodes[oid] = {k: v for k, v in {**cur, **op["set"]}.items() if k not in (op.get("unset") or [])}


def _still_needed(plan: dict[str, Any], room: live.Room, back: set[str]) -> tuple[set[str], list[str], list[str]]:
    """Of what would go back, what someone else's work needs since (Codex 21 Nov 2026: someone changed the ceiling of
    the change's pipe and piped C into the same group port; the put back took the port away and left two pipes
    pointing at nothing): kept, and said. Tried on copies until nothing else is found:
      - a pipe left would point at a box, gate or port no longer there: that box / group stays as it is now; but a
        pipe the change took away, whose end someone else removed since, is not put back (their removal stays:
        Codex 21 Nov 2026, vs removed while stopped and e_vs put back pointing at nothing)
      - a way of someone else (not one this change made) would not go through any more: every piece of it stays
    (what goes back, what stays and why, the pipes not put back)"""
    ours = {tuple(w) for w in plan.get("ways_added") or []}
    before = pipes.ways(room.nodes, room.edges)
    theirs = {w: es for w, es in before.items() if w not in ours}
    stays: set[str] = set()
    skipped: set[str] = set()
    while True:
        nodes, edges = dict(room.nodes), dict(room.edges)
        _play(nodes, edges, _ops(plan["things"], "before", back))
        keep, skip = set(), set()
        for e in edges.values():
            for end in (e.get("from") or {}, e.get("to") or {}):
                n = nodes.get(end.get("node"))
                ports = {p.get("id") for p in [*((n or {}).get("inputs") or []), *((n or {}).get("outputs") or [])]}
                if n is None or end.get("port") not in ports:
                    mine = f"edge:{e['id']}"
                    if mine in back and plan["things"][mine]["after"] is None:
                        skip.add(mine)  # the change took it away; putting it back now has nothing to plug into
                    else:
                        keep.add(f"node:{end.get('node')}")
        after = pipes.ways(nodes, edges)
        for w, es in theirs.items():
            if w not in after:
                keep |= {f"edge:{eid}" for eid in es}
                for eid in es:
                    e = room.edges.get(eid) or {}
                    keep |= {f"node:{(e.get(s) or {}).get('node')}" for s in ("from", "to")}
        keep &= back
        if not keep and not skip:
            break
        back -= keep | skip
        stays |= keep
        skipped |= skip
    said = sorted({plan["things"][k]["label"] if k.startswith("node:") else f"ท่อ {_pipe_words(plan, plan['things'][k])}"
                   for k in stays})
    return back, said, sorted(f"ท่อ {_pipe_words(plan, plan['things'][k])}" for k in skipped)


def _fail(where: Where, room: live.Room, doc: dict[str, Any], error: str) -> dict[str, Any]:
    """Undone, then failed; "undoing" while the folder does not have it yet (after a stop: done again)."""
    reqs = _requests(where)
    if doc["state"] != "undoing":
        doc = _step(reqs, doc, "undoing", error=error)
    written, stays, skipped, kept = _undo(where, room, doc)
    if stays:
        error = f"{error} · {', '.join(stays)} ยังอยู่ เพราะมีคนต่อท่อเข้าแล้ว"
    if kept:
        error = f"{error} · {' · '.join(kept)}"
    if skipped:
        error = f"{error} · ไม่ได้ใส่{', '.join(skipped)} กลับ เพราะปลายท่อถูกลบไปแล้ว"
    if written:
        return _end(reqs, doc, FAILED, error=error)
    room.on_written[doc["_id"]] = lambda: _end(reqs, doc, FAILED, error=error)  # the room writes it by itself
    return doc


def _marks(plan: dict[str, Any]) -> list[str]:
    """What the mark in the flow file names: the nodes by their ids, the pipes as "edge:<id>" (live._diff_in)."""
    return sorted(k.split(":", 1)[1] if k.startswith("node:") else k for k in plan["things"])


def _finish(where: Where, room: live.Room, doc: dict[str, Any]) -> dict[str, Any]:
    """From "library" on (holding room.lock): the boxes and pipes in the room, the folder, the history, done."""
    reqs = _requests(where)
    who = doc["who"]
    plan = doc["plan"]
    if doc["state"] in ("planned", "library"):
        at = _at(where, room, doc)
        todo = {k for k in plan["things"] if at[k] != "after"}
        if todo:  # their old versions are kept already (_keep_old, before the record was written)
            live.put_checked(room, _ops(plan["things"], "after", todo), f"tool:{who['id']}", who["name"])
        live.mark(room, doc["_id"], _marks(plan), _open_ids(where))
        doc = _step(reqs, doc, "room", room=room.epoch, rev=room.rev)
        _die_after("room")
    room.on_written.pop(doc["_id"], None)
    if live.write_now(where.db, room, where.project_lock):  # the room keeps it and writes again by itself: then
        room.on_written[doc["_id"]] = lambda: _written(where, room, doc)  # this change finishes (sent again too)
        return doc
    return _written(where, room, doc)


def _written(where: Where, room: live.Room, doc: dict[str, Any]) -> dict[str, Any]:
    """The room wrote the folder (holding room.lock). A file of another program that came in since this change went
    into the room (it goes in first when the room writes, live._write; a write that failed may have brought it
    already) may have put a box or a pipe back: then this change did not happen, and it says so."""
    _die_after("written")
    plan = doc["plan"]
    hit = {f"{op.get('k')}:{op.get('id')}" for op in live.came_in(room, doc["rev"])}
    at = _at(where, room, doc)
    lost = [k for k in plan["things"] if k in hit and at[k] != "after"]
    if lost:
        return _fail(where, room, doc, "ระหว่างบันทึก มีไฟล์ผังจากโปรแกรมอื่นเข้ามาแทน "
                     + _labels(plan, {k: "x" for k in lost}, "x") + " จึงคืนการแก้นี้ทั้งหมด")
    doc = _step(_requests(where), doc, "folder")
    _die_after("folder")
    return _done(where, doc)


def _done(where: Where, doc: dict[str, Any], later: str = "") -> dict[str, Any]:
    """In the folder: the history (once, after a stop too), and the answer."""
    who = doc["who"]
    plan = doc["plan"]
    key = f"tool:{doc['_id']}"  # this record's: sent again it is one entry; a new record (the id used again after
    # the first expired, 7 days) is an entry of its own (Codex 21 Nov 2026)
    said = " · ".join(plan.get("said") or [])
    if not store.for_flow(where.db, where.name).edit_log.find_one({"key": key}, {"_id": 1}):
        back = f" (ย้อนรุ่น: {', '.join(plan['boxes'][b]['label'] for b in doc.get('rollback') or [])})" if doc.get("rollback") else ""
        history.record(where.db, where.name, who["name"], who["side"], [{"key": key, "text": f"🧰 {said}{back}: {doc['why']}"}])
    # all_boxes: each other factory it touched has it in its history too, one entry with every Agent of the change
    # (Codex 22 Nov 2026: two Agents, two boxes there, it said one) · once, after a stop or sent again too
    there: dict[str, list[tuple[str, int]]] = {}
    for ch in plan["agents"].values():
        if ch.get("all"):
            for f in sorted({_factory_of(u) for u in ch["units"]} - {where.name}):
                there.setdefault(f, []).append((_agent_name(ch), sum(1 for u in ch["units"] if _factory_of(u) == f)))
    for f, agents in there.items():
        if not store.for_flow(where.db, f).edit_log.find_one({"key": key}, {"_id": 1}):
            what = " · ".join(f"แก้ Agent {a} ทุกกล่องจากโรงงาน {where.name} (ที่นี่ {n} กล่อง)" for a, n in agents)
            total = f" · รวม {sum(n for _a, n in agents)} กล่อง" if len(agents) > 1 else ""
            history.record(where.db, f, who["name"], who["side"], [{"key": key, "text": f"🧰 {what}{total}: {doc['why']}"}])
    result = {"done": True, "request_id": doc["request_id"], "factory": where.name,
              "changes": _told(plan),
              "said": plan.get("said") or [], "made": plan.get("made") or {},
              "history": f"{who['name']} {said}",
              **({"changed_since": f"{later} ถูกคนอื่นแก้ต่อหลังจากนั้น (เก็บของเขาไว้)"} if later else {})}
    return _end(_requests(where), doc, DONE, result=result)


# ---------------------------------------------------------------- after a stop

def _upgrade(doc: dict[str, Any]) -> dict[str, Any]:
    """A record of step 1 (474b47c: plan = ops, agents, boxes, scope_items; every op set a box's executor) as step 3
    reads it (Codex 21 Nov 2026: one still open when the Server is updated would be skipped at start, KeyError)."""
    plan = doc["plan"]
    if "things" in plan:
        return doc
    things = {}
    for op in plan["ops"]:
        b = op["id"]
        info = plan["boxes"][b]
        things[f"node:{b}"] = {"before": {"executor": info["was"]}, "after": {"executor": op["set"]["executor"]},
                               "fields": ["executor"], "label": info["label"]}
    labels = ", ".join(i["label"] for i in plan["boxes"].values())
    return {**doc, "plan": {**plan, "things": things, "made": {}, "said": [f"แก้คำสั่งกล่อง {labels}"], "ways_added": []}}


def _settle(where: Where, room: live.Room, doc: dict[str, Any]) -> dict[str, Any]:
    """A change not finished (holding room.lock), decided from what is there, not from the state alone (a stop can
    fall between a write and its state):
      "folder": in the folder already            finished; what differs now is someone's later work, and it stays
      "room" in this very room still (epoch)     only the folder is left: written now, with whatever came on top
      otherwise (planned · library · a room opened again after the stop: what the room held is gone)
        someone else's on any of it              what this change wrote goes back, theirs stays · failed
        all as it found it                       nothing written: stopped (the same request sent again goes on)
        some as it left it, the rest as found    the rest is written, then finished"""
    doc = _upgrade(doc)
    plan = doc["plan"]
    if doc["state"] == "undoing":
        return _fail(where, room, doc, doc.get("error") or "")
    if doc["state"] == "room" and doc.get("room") == room.epoch:
        return _finish(where, room, doc)
    if doc["state"] == "folder" or (doc["state"] == "room" and live.marked(room, doc["_id"])):
        return _done(where, doc, _labels(plan, _at(where, room, doc), "other"))
    at = _at(where, room, doc)
    if "other" in at.values():
        return _fail(where, room, doc, f"ระหว่างที่ Server หยุด มีคนแก้ {_labels(plan, at, 'other')} "
                     "จึงคืนส่วนที่คำขอนี้เขียนไปแล้ว ของคนนั้นยังอยู่")
    if all(v == "before" for v in at.values()):
        return _end(_requests(where), doc, STOPPED, error="Server หยุดก่อนเขียนอะไร")
    try:
        _write_library(where, room, doc)
    except ToolError as e:
        return _fail(where, room, doc, e.message)
    return _finish(where, room, {**doc, "state": "library"} if doc["state"] == "room" else doc)


def recover(where_of: Callable[[str], Where | None], db: Database) -> int:
    """At Server start, before any request: every change the Server stopped in the middle of, in every factory."""
    n = 0
    for f in store.all_factories(db):
        docs = list(f.change_requests.find({"state": {"$in": list(OPEN_STATES)}}).sort("created_at", 1))
        if not docs:
            continue
        where = where_of(f.flow)
        for doc in docs:
            try:
                if where is None:
                    raise ToolError(404, "MISSING", "ไม่พบโฟลเดอร์ของโรงงาน")
                with live.opened(where.db, where.name, where.folder, where.project_lock) as room:
                    _settle(where, room, doc)
                n += 1
            except Exception as e:  # noqa: BLE001 (one factory must not stop the Server from starting)
                print(f"[anvil] tool change {doc['_id']} of {f.flow}: {e!r}", flush=True)
    return n
