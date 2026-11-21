"""🧰 Changes from the AI tool (phase 7 item 189; plan: data/เครื่องมือAIทีม/แผน.md, checked by Codex three times).

Owner 21 Nov 2026: the team's Claude / Codex dragged boxes on the team web, "มันทำงานผิด และช้ามาก"; they get a tool
(MCP, in a zip from the team web) instead. Every check is here, on the Server, never on the member's machine:

    read_box   a box as it runs (its library Agent as the library has it) + base = what was read
    attempt    ลอง: what the changes would do (touched, new errors, old versions) · writes nothing at all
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
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from . import history, live, past, store
from . import queue as q
from .agent_refs import box_agent
from .bodies import AgentUpdate, ToolChanges, ToolChangesTry

TOOL_LATEST = "0.1.0"  # the tool in the zip the team web gives now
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
    uses: Callable[[], dict[str, dict[str, int]]]  # agents.uses over every saved flow
    saved_flow: Callable[[str], dict[str, Any] | None]  # another factory's flow as saved (flowcheck)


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


def versions(v: str) -> dict[str, Any]:
    return {"yours": v, "latest": TOOL_LATEST, "min": TOOL_MIN, "update": _parts(v) < _parts(TOOL_LATEST)}


# ---------------------------------------------------------------- what was read

def _canon(x: Any) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def rev(x: Any) -> str:
    return hashlib.sha256(_canon(x).encode("utf-8")).hexdigest()


def _agent_rev(doc: dict[str, Any] | None) -> str | None:
    return rev({"name": doc["name"], "def": doc["def"]}) if doc else None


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
        return {**lib[aid]["def"], "agent": {"id": aid, "name": lib[aid]["name"]}}
    return node.get("executor") or {}


def _units(where: Where, room: live.Room, aid: str) -> list[str]:
    """Every box using this Agent: this factory's by id, the others' by count (what a change of it touches). Another
    factory open in a room counts as the room has it (an Agent just put on a box there is not in its folder yet)."""
    here = sorted(i for i, n in room.nodes.items() if n.get("kind") == "box" and box_agent(n) == aid)
    rooms = live.open_uses(where.name)
    counts = {f: c for f, c in (where.uses().get(aid) or {}).items() if f not in rooms}
    counts.update({f: u[aid] for f, u in rooms.items() if u.get(aid)})
    others = sorted((f, c) for f, c in counts.items() if f != where.name)
    return [f"{where.name}/{b}" for b in here] + [f"{f}/({c} กล่อง)" for f, c in others]


def _changed_by(room: live.Room, oid: str) -> str:
    for op in reversed(room.log):
        if op.get("id") == oid:
            return f" (ล่าสุดโดย {op.get('who') or '?'})"
    return ""


def read_box(where: Where, who: Who, box: str) -> dict[str, Any]:
    """A box as it runs, and its base: send the base back with a change of it."""
    with live.opened(where.db, where.name, where.folder, where.project_lock) as room:
        node = room.nodes.get(box)
        if node is None or node.get("kind") != "box":
            raise ToolError(404, "BOX_NOT_FOUND", f"ไม่มีกล่องรหัส {box} ในโรงงาน {where.name}")
        aid = box_agent(node)
        lib = _library(where.db, {aid} if aid else set())
        ex = _runs(node, lib)
        lock = room.holder(node, who.cid)
        parent = room.nodes.get(node.get("parent") or "")
        return {
            "factory": where.name, "box": box, "label": node.get("label") or box,
            "group": (parent.get("label") or parent["id"]) if parent else None,
            "inputs": [p.get("name") or p.get("id") for p in node.get("inputs") or []],
            "outputs": [p.get("name") or p.get("id") for p in node.get("outputs") or []],
            "type": ex.get("type"), "agents_md": ex.get("agents_md") if isinstance(ex.get("agents_md"), str) else None,
            "files": [{"what": w, "sha256": s} for s, w in past.shas_of(ex).items() if w != past.AGENTS_MD],
            "agent": {"id": aid, "name": lib[aid]["name"], "boxes": _units(where, room, aid)} if aid in lib else None,
            "locked_by": lock["name"] if lock else None,
            "base": {"node": rev(node), "agent": _agent_rev(lib.get(aid)) if aid else None},
        }


# ---------------------------------------------------------------- the plan (writes nothing)

def _error_keys(issues: list[dict[str, Any]]) -> Counter:
    """Errors one by one: the code, the box / pipe and the words (one code can be two errors of one box: FORM_FILE
    is said for the rules file and for the schema file, so counting codes misses one broken while one is fixed)."""
    return Counter((i.get("code"), i.get("node"), i.get("edge"), i.get("message"))
                   for i in issues if i.get("level") == "error")


def _plan(where: Where, room: live.Room, who: Who, body: ToolChangesTry) -> dict[str, Any]:
    """What the changes do, against the room and the library as they are now (holding room.lock). A change that
    cannot be what was meant (what was read changed, a lock, words not there) is refused here; new errors and old
    versions are found and said: ลอง shows them, ส่งจริง refuses them."""
    from .flowcheck import check
    touched = list(dict.fromkeys(c.box for c in body.changes))
    if set(body.base) != set(touched):
        missing, extra = [b for b in touched if b not in body.base], [b for b in body.base if b not in touched]
        raise ToolError(422, "BASE", "ส่งเลขรุ่น (base) ให้ตรงกับกล่องที่แก้: "
                        + (f"ขาด {', '.join(missing)} (อ่านกล่องก่อนด้วย read_box) " if missing else "")
                        + (f"เกิน {', '.join(extra)} (ไม่ได้แก้กล่องนี้)" if extra else ""))
    aids = {a for b in touched if b in room.nodes and (a := box_agent(room.nodes[b]))}
    lib = _library(where.db, aids)
    after_lib = {a: {"name": d["name"], "def": dict(d["def"])} for a, d in lib.items()}
    work: dict[str, dict[str, Any]] = {}
    boxes: dict[str, dict[str, Any]] = {}
    scope: list[str] = []
    for b in touched:
        node = room.nodes.get(b)
        if node is None or node.get("kind") != "box":
            raise ToolError(404, "BOX_NOT_FOUND", f"ไม่มีกล่องรหัส {b} ในโรงงาน {where.name} (อาจถูกลบไปแล้ว)")
        label = node.get("label") or b
        base = body.base[b]
        if rev(node) != base.node:
            raise ToolError(409, "STALE", f"กล่อง {label} ถูกแก้ไปแล้วหลังจากที่อ่าน{_changed_by(room, b)} · อ่านกล่องใหม่ (read_box) แล้วค่อยแก้")
        aid = box_agent(node)
        if (_agent_rev(lib.get(aid)) if aid else None) != base.agent:
            raise ToolError(409, "STALE", f"Agent ของกล่อง {label} ในคลังถูกแก้ไปแล้วหลังจากที่อ่าน · อ่านกล่องใหม่ (read_box) แล้วค่อยแก้")
        lock = room.holder(node, who.cid)
        if lock:
            raise ToolError(423, "LOCKED", f"{lock['name']} กำลังแก้กล่อง {label} อยู่ · รอให้เขาปิดหน้าแก้ก่อน")
        if aid:
            units = _units(where, room, aid)
            if units != [f"{where.name}/{b}"]:
                raise ToolError(409, "AGENT_SHARED", f"Agent {lib[aid]['name']} ของกล่อง {label} ใช้ร่วมกับ {', '.join(u for u in units if u != f'{where.name}/{b}')} · "
                                "แก้ที่นี่ = เปลี่ยนทุกกล่องที่ใช้ เครื่องมือรุ่นนี้ยังแก้ Agent ที่ใช้ร่วมไม่ได้")
            scope += [f"unit:{u}" for u in units]
        scope.append(f"box:{where.name}/{b}")
        boxes[b] = {"label": label, "agent": aid, "base": base.node, "before": _runs(node, lib), "said": []}
        work[b] = node
    for c in body.changes:
        b = c.box
        aid = boxes[b]["agent"]
        ex = _runs(work[b], after_lib)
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
        work[b] = {**work[b], "executor": ex}
        boxes[b]["said"].append(f"AGENTS.md: เปลี่ยน {len(c.old)} ตัวอักษร เป็น {len(c.new)} ตัวอักษร")
    if not past.flush():  # an old version not written yet (the database failed): the check below would miss it
        raise ToolError(503, "PAST_DUE", "Server ยังจดรุ่นเก่าของกล่องไม่ครบ (ฐานข้อมูลเขียนไม่ได้ชั่วคราว) · รอสักครู่แล้วลองใหม่")
    ops, old = [], []
    for b, info in boxes.items():
        after = _runs(work[b], after_lib)
        ops.append({"k": "node", "id": b, "set": {"executor": after}})
        info["after"] = after
        new_shas = past.shas_of(after)
        aid = info["agent"]
        was = past.old(store.for_flow(where.db, where.name) if not aid else where.db, "agent" if aid else "box", aid or b,
                       new_shas, past.shas_of(info["before"]))
        if was:
            old.append({"box": b, "label": info["label"], "what": was})
    flow_now = _with_library(room.flow(), lib)
    nodes_after = {**room.nodes, **{b: {**room.nodes[b], **op["set"]} for b, op in ((o["id"], o) for o in ops)}}
    flow_after = _with_library({**room.flow(), "nodes": list(nodes_after.values())}, after_lib)
    before_errors = _error_keys(check(where.db, flow_now, where.saved_flow)["issues"])
    after_issues = check(where.db, flow_after, where.saved_flow)["issues"]
    new = _error_keys(after_issues) - before_errors
    new_errors = [i for i in after_issues if i.get("level") == "error" and (i.get("code"), i.get("node"), i.get("edge"), i.get("message")) in new]
    scope = sorted(set(scope))
    return {
        "ops": ops,
        "agents": {a: {"before": lib[a], "after": after_lib[a]["def"]} for a in lib},
        "boxes": {b: {"label": i["label"], "agent": i["agent"], "base": i["base"], "was": i["before"], "said": i["said"]}
                  for b, i in boxes.items()},
        "scope_items": scope, "scope": rev(scope),
        "new_errors": [{"code": i.get("code"), "message": i.get("message"), "box": i.get("node")} for i in new_errors],
        "errors_before": sum(before_errors.values()),
        "old": old,
    }


def _shown(plan: dict[str, Any]) -> dict[str, Any]:
    """The plan as the tool sees it (not the executors themselves)."""
    return {
        "changes": [{"box": b, "label": i["label"], "what": i["said"]} for b, i in plan["boxes"].items()],
        "scope": plan["scope"], "touches": plan["scope_items"],
        "new_errors": plan["new_errors"], "errors_before": plan["errors_before"], "old_versions": plan["old"],
    }


def attempt(where: Where, who: Who, body: ToolChangesTry) -> dict[str, Any]:
    """ลอง. Writes nothing: the room, the library, the history and the old versions are as they were."""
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
    return rev(body.model_dump(by_alias=True))


def _requests(where: Where):
    return store.for_flow(where.db, where.name).change_requests


def apply(where: Where, who: Who, body: ToolChanges) -> dict[str, Any]:
    """ส่งจริง: everything or nothing (module docstring)."""
    reqs = _requests(where)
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
                  "state": "planned", "plan": {k: plan[k] for k in ("ops", "agents", "boxes", "scope_items")}, "created_at": q.now()}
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
        if history.due(where.db, where.name):  # the flow as it was before, to go back to (as the room does)
            history.point(where.db, where.name, room.flow())
        try:
            _write_library(where, room, doc)
        except Exception:
            _put_library_back(where, doc)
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
        ok = past.remember(where.db, "agent", aid, ch["before"]["def"], ch["after"], who.name) and ok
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


def _write_library(where: Where, room: live.Room, doc: dict[str, Any]) -> None:
    """The plan's Agents into the library, each still as the plan read it and still used by this change's boxes only
    (checked and written under agents.LOCK: who uses it is counted again here, right before the write)."""
    from .agents import LOCK, OldNotKept, update
    plan = doc["plan"]
    with LOCK:
        lib = _library(where.db, set(plan["agents"]))
        for aid, ch in plan["agents"].items():
            now = lib.get(aid)
            if now == {"name": ch["before"]["name"], "def": ch["after"]}:
                continue  # written already (finishing a change after a stop)
            if now != ch["before"]:
                raise ToolError(409, "STALE", f"Agent {ch['before']['name']} ในคลังถูกแก้ไปแล้วระหว่างนั้น · อ่านกล่องใหม่แล้วค่อยแก้")
            mine = sorted(f"{where.name}/{b}" for b, i in plan["boxes"].items() if i["agent"] == aid)
            units = _units(where, room, aid)
            if units != mine:
                raise ToolError(409, "AGENT_SHARED", f"Agent {ch['before']['name']} เพิ่งถูกใช้ร่วมกับ {', '.join(u for u in units if u not in mine)} "
                                "ระหว่างนั้น · เครื่องมือรุ่นนี้ยังแก้ Agent ที่ใช้ร่วมไม่ได้")
            try:
                update(where.db, aid, AgentUpdate.model_validate({"def": ch["after"]}))
            except OldNotKept as e:  # kept by _keep_old already, unless the database and the disk failed since
                raise ToolError(503, "PAST_DUE", str(e)) from None


def _put_library_back(where: Where, doc: dict[str, Any]) -> None:
    """A change that will not finish: its Agents as they were (only those still as it wrote them)."""
    from .agents import LOCK, put_back
    with LOCK:
        for aid, ch in doc["plan"]["agents"].items():
            put_back(where.db, aid, ch["after"], ch["before"]["def"])


def _afters(plan: dict[str, Any]) -> dict[str, Any]:
    return {op["id"]: op["set"]["executor"] for op in plan["ops"]}


def _at(where: Where, room: live.Room, doc: dict[str, Any]) -> dict[str, str]:
    """Everything this change writes, as it is now: "before" (as it found it) · "after" (as it left it) · "other"
    (someone else's). Each library Agent, and each box by what it runs; a box with an Agent must still hold that
    Agent (taken off it and given words of its own is "other", even while the library is as the change left it)."""
    plan = doc["plan"]
    lib = _library(where.db, set(plan["agents"]))
    at: dict[str, str] = {}
    for aid, ch in plan["agents"].items():
        now = lib.get(aid)
        at[f"agent:{aid}"] = ("after" if now == {"name": ch["before"]["name"], "def": ch["after"]}
                              else "before" if now == ch["before"] else "other")
    afters = _afters(plan)
    for b, info in plan["boxes"].items():
        node = room.nodes.get(b)
        if node is None or box_agent(node) != info["agent"]:
            at[f"box:{b}"] = "other"
            continue
        ex = _canon(node.get("executor"))
        at[f"box:{b}"] = "after" if ex == _canon(afters[b]) else "before" if ex == _canon(info["was"]) else "other"
    return at


def _labels(plan: dict[str, Any], at: dict[str, str], state: str) -> str:
    out = []
    for k, v in at.items():
        if v == state:
            kind, key = k.split(":", 1)
            out.append(f"กล่อง {plan['boxes'][key]['label']}" if kind == "box" else f"Agent {plan['agents'][key]['before']['name']}")
    return ", ".join(out)


def _undo(where: Where, room: live.Room, doc: dict[str, Any]) -> bool:
    """A change that will not finish (holding room.lock): what it wrote goes back, what anybody else wrote stays: an
    Agent only while the library still has this change's words, a box only while it still runs them. Done again
    after a stop (all of it is "only while"). True when the folder has it too."""
    plan = doc["plan"]
    _put_library_back(where, doc)
    afters = _afters(plan)
    back = [{"k": "node", "id": b, "set": {"executor": i["was"]}} for b, i in plan["boxes"].items()
            if b in room.nodes and _canon(room.nodes[b].get("executor")) == _canon(afters[b])]
    if back:
        live.put_checked(room, back, f"tool:{doc['who']['id']}", doc["who"]["name"])
    _die_after("undo-room")
    # written even when no box went back here: after a stop the room opens with the boxes of an Agent as the library
    # has them now (put back), while the folder may still hold this change's words for them (a later save of the
    # owner's screen would take those as newer and put them back in the library: api._sync_agents)
    return live.write_now(where.db, room, where.project_lock) is None


def _fail(where: Where, room: live.Room, doc: dict[str, Any], error: str) -> dict[str, Any]:
    """Undone, then failed; "undoing" while the folder does not have it yet (after a stop: done again)."""
    reqs = _requests(where)
    if doc["state"] != "undoing":
        doc = _step(reqs, doc, "undoing", error=error)
    if _undo(where, room, doc):
        return _end(reqs, doc, FAILED, error=error)
    room.on_written[doc["_id"]] = lambda: _end(reqs, doc, FAILED, error=error)  # the room writes it by itself
    return doc


def _finish(where: Where, room: live.Room, doc: dict[str, Any]) -> dict[str, Any]:
    """From "library" on (holding room.lock): the boxes in the room, the folder, the history, done."""
    reqs = _requests(where)
    who = doc["who"]
    plan = doc["plan"]
    if doc["state"] in ("planned", "library"):
        todo = [op for op in plan["ops"] if _canon((room.nodes.get(op["id"]) or {}).get("executor")) != _canon(op["set"]["executor"])]
        if todo:  # their old versions are kept already (_keep_old, before the record was written)
            live.put_checked(room, todo, f"tool:{who['id']}", who["name"])
        live.mark(room, doc["_id"], list(plan["boxes"]), _open_ids(where))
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
    already) may have put a box back: then this change did not happen, and it says so."""
    _die_after("written")
    plan = doc["plan"]
    hit = {op["id"] for op in live.came_in(room, doc["rev"]) if op.get("k") == "node"}
    at = _at(where, room, doc)
    lost = [b for b in plan["boxes"] if b in hit and at[f"box:{b}"] != "after"]
    if lost:
        return _fail(where, room, doc, "ระหว่างบันทึก มีไฟล์ผังจากโปรแกรมอื่นเข้ามาแทนกล่อง "
                     + ", ".join(plan["boxes"][b]["label"] for b in lost) + " จึงคืนการแก้นี้ทั้งหมด")
    doc = _step(_requests(where), doc, "folder")
    _die_after("folder")
    return _done(where, doc)


def _done(where: Where, doc: dict[str, Any], later: str = "") -> dict[str, Any]:
    """In the folder: the history (once, after a stop too), and the answer."""
    who = doc["who"]
    plan = doc["plan"]
    key = f"tool:{doc['_id']}"  # this record's: sent again it is one entry; a new record (the id used again after
    # the first expired, 7 days) is an entry of its own (Codex 21 Nov 2026)
    labels = ", ".join(i["label"] for i in plan["boxes"].values())
    if not store.for_flow(where.db, where.name).edit_log.find_one({"key": key}, {"_id": 1}):
        back = f" (ย้อนรุ่น: {', '.join(plan['boxes'][b]['label'] for b in doc.get('rollback') or [])})" if doc.get("rollback") else ""
        history.record(where.db, where.name, who["name"], who["side"],
                       [{"key": key, "text": f"🧰 แก้คำสั่งกล่อง {labels}{back}: {doc['why']}"}])
    result = {"done": True, "request_id": doc["request_id"], "factory": where.name,
              "changes": [{"box": b, "label": i["label"], "what": i["said"]} for b, i in plan["boxes"].items()],
              "history": f"{who['name']} แก้คำสั่งกล่อง {labels}",
              **({"changed_since": f"{later} ถูกคนอื่นแก้ต่อหลังจากนั้น (เก็บของเขาไว้)"} if later else {})}
    return _end(_requests(where), doc, DONE, result=result)


# ---------------------------------------------------------------- after a stop

def _settle(where: Where, room: live.Room, doc: dict[str, Any]) -> dict[str, Any]:
    """A change not finished (holding room.lock), decided from what is there, not from the state alone (a stop can
    fall between a write and its state):
      "folder": in the folder already            finished; what differs now is someone's later work, and it stays
      "room" in this very room still (epoch)     only the folder is left: written now, with whatever came on top
      otherwise (planned · library · a room opened again after the stop: what the room held is gone)
        someone else's on any of it              what this change wrote goes back, theirs stays · failed
        all as it found it                       nothing written: stopped (the same request sent again goes on)
        some as it left it, the rest as found    the rest is written, then finished"""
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
