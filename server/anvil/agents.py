"""The Agent library (phase 3 section 10): a box is the gun, the Agent is the bullet.

An Agent is everything about the work: its kind (agent / python / agent-python), AGENTS.md, scripts,
packages, example files, control panel, AI tool, model, effort, timeout, Work/QC and the internet switch.
A box keeps its name, ports, concurrency and machine tags, and holds a copy of the Agent it was given:
executor = {**the agent's settings, "agent": {"id", "name"}}.

The library is shared by every flow and grouped by flow (category). Each Agent has a number of units
(total); every box that uses it takes one. All units are the same Agent: change it once, every box
using it changes (publishing always takes the latest settings from the library).
"""

from __future__ import annotations

import functools
import json
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

# box_agent / resolve live in agent_refs.py: the team web's browser runs them, and it has no pydantic or bodies.py
# (owner 18 Nov 2026: with them here the team web's flow checker did not start, and ▶ รัน said "ต่อ Server ไม่ได้")
from .agent_refs import agent_rev, box_agent, resolve  # noqa: F401  (agents.resolve / agents.box_agent: the Server's callers)
from .bodies import AgentCreate, AgentUpdate, thai_errors

# One lock for every write of the library (phase 7 item 189, Codex 21 Nov 2026: "ให้ `_agent_ok` และทุกทางที่เขียน
# Agent ใช้ล็อกเดียวกัน"). create / update / copy / delete take it; a caller that reads an Agent, decides, then writes
# (live._agent_ok, live._agents_back, api._sync_agents, toolchange) holds it from the read to the write, so no other
# room or factory changes the Agent in between. Always the innermost lock: while holding it take no other (no
# room.lock, no project lock), so two paths can never wait for each other.
LOCK = threading.RLock()


def _locked(fn):
    @functools.wraps(fn)
    def run(*a, **k):
        with LOCK:
            return fn(*a, **k)
    return run


# Agents whose name or settings changed, for the rooms open now (live.tick takes them, phase 7 item 189 step 2ก):
# a room holds a copy of each Agent its boxes use, and sent back from an old copy it wrote the library over a newer
# one. Only the ids: the room reads the library itself when it gets there (room.lock → the library, the order every
# path keeps), so two changes told out of order still end on the newest (Codex 21 Nov 2026).
_changed: set[str] = set()
_changed_lock = threading.Lock()


def _tell(aid: str) -> None:
    with _changed_lock:
        _changed.add(aid)


def changed() -> set[str]:
    """The Agents changed since the last call (and forgets them)."""
    global _changed
    with _changed_lock:
        out, _changed = _changed, set()
    return out

KINDS = ("agent", "python", "agent-python")
MAX_DEF_BYTES = 4 * 1024 * 1024
MAX_TOTAL = 1000  # bodies.AgentTotal holds it
M = TypeVar("M", bound=BaseModel)


class AgentError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class AgentStale(AgentError):
    """update(): the change was made from another version of the Agent than the library has now (someone changed it
    after it was read): not taken, the newer one stays. Its code tells the screen to keep what was typed."""

    def __init__(self, name: str) -> None:
        super().__init__(409, f"Agent {name} ในคลังเปลี่ยนไปแล้ว (มีคนแก้หลังจากที่อ่าน) · ยังไม่ได้บันทึก "
                              "ดูรุ่นล่าสุดก่อน แล้วค่อยแก้อีกครั้ง")


class OldNotKept(AgentError):
    """🛡 update(): the old version kept nowhere (past.remember: not in the database, not in its file), so the
    Agent is not changed yet (Codex 21 Nov 2026: a save said done, its old version in memory only). Sent again
    later it goes in (live: the screen keeps what was typed and sends it again)."""

    def __init__(self) -> None:
        super().__init__(503, "ยังบันทึก Agent ไม่ได้: Server จดประวัติรุ่นเก่าไม่ได้ (ฐานข้อมูลและดิสก์) · ลองใหม่อีกครั้ง")


def now() -> datetime:
    return datetime.now(timezone.utc)


def _public(a: dict[str, Any]) -> dict[str, Any]:
    return {"id": a["_id"], "name": a["name"], "category": a.get("category") or "", "total": a["total"],
            "def": a["def"], "rev": agent_rev(a["name"], a["def"]),  # send it back as base with a change (update)
            "updated_at": a["updated_at"].isoformat() if a.get("updated_at") else None}


def _clean_def(d: Any) -> dict[str, Any]:
    if not isinstance(d, dict) or d.get("type") not in KINDS:
        raise AgentError(422, "Agent ต้องเป็นแบบ agent, python หรือ agent-python")
    d = {k: v for k, v in d.items() if k != "agent"}
    if len(json.dumps(d, ensure_ascii=False).encode("utf-8")) > MAX_DEF_BYTES:
        raise AgentError(413, "Agent ใหญ่เกิน 4 MB (AGENTS.md ยาวเกินไป)")
    return d


def _checked(model: type[M], given: M | dict[str, Any]) -> M:
    """The model as it is, or a dict put through it (the same refusals, in Thai, as an AgentError 422).

    Only for live.py's two callers (_agent_ok, _agents_back), which still build a dict: that file was being edited
    by someone else when the routes moved to models (phase 7 item 135). New code passes AgentCreate / AgentUpdate;
    once live.py does too, the dict goes from these signatures."""
    if isinstance(given, model):
        return given
    try:
        return model.model_validate(given)
    except ValidationError as e:
        raise AgentError(422, thai_errors(list(e.errors()))) from None


def _info(a: dict[str, Any]) -> dict[str, Any]:
    """An Agent without its settings (phase 7 item 178): what the library's list shows. Same fields as a shelf's
    Agent (shelves._summary): the kind stands for the settings."""
    t = (a.get("def") or {}).get("type")
    return {"id": a["_id"], "name": a["name"], "category": a.get("category") or "", "total": a["total"],
            "kind": t if isinstance(t, str) else "agent",
            "updated_at": a["updated_at"].isoformat() if a.get("updated_at") else None}


def list_agents(db) -> list[dict[str, Any]]:
    """Every Agent of the library, without its settings (phase 7 item 178, owner 19 Nov 2026: "ทำให้มันลื่น โหลดไว"):
    738 Agents with their AGENTS.md were 21.6 MB on every page load. A screen asks full_agents for the few it uses."""
    keep = {"name": 1, "category": 1, "total": 1, "def.type": 1, "updated_at": 1}
    return [_info(a) for a in db.agents.find({}, keep).sort([("category", 1), ("name", 1)])]


def full_agents(db, ids: list[str]) -> dict[str, Any]:
    """These Agents with all their settings · missing = ids the library does not have (deleted, or never there)."""
    found = {a["_id"]: _public(a) for a in db.agents.find({"_id": {"$in": list(ids)}})}
    return {"agents": [found[i] for i in dict.fromkeys(ids) if i in found],
            "missing": [i for i in dict.fromkeys(ids) if i not in found]}


@_locked
def create(db, new: AgentCreate | dict[str, Any]) -> dict[str, Any]:
    """A new Agent in the library (its name, category, total and def already checked by AgentCreate)."""
    new = _checked(AgentCreate, new)
    aid = new.id
    if aid is not None:  # moving an old box (or a flow from elsewhere) in keeps the id its boxes already point to
        if db.agents.find_one({"_id": aid}, {"_id": 1}):
            raise AgentError(409, "มี Agent รหัสนี้ในคลังแล้ว")
    else:
        aid = "ag_" + secrets.token_hex(8)
    doc = {"_id": aid, "name": new.name, "category": new.category, "total": new.total, "def": _clean_def(new.def_),
           "created_at": now(), "updated_at": now()}
    db.agents.insert_one(doc)
    _tell(aid)  # a box may hold this id already (a member's box moved in, live._agent_ok)
    return _public(doc)


def _canon(d: Any) -> str:
    return json.dumps(d, sort_keys=True, ensure_ascii=False)  # Mongo compares key order too: not ==


@_locked
def update(db, aid: str, change: AgentUpdate | dict[str, Any]) -> dict[str, Any]:
    """Change only what AgentUpdate says was sent. A new name or settings must say which version they were made
    from (base, AgentUpdate holds it): another than the library's now = AgentStale, nothing changes (phase 7 item
    189 step 2ก). What the library has already (sent twice, or the room took it first) is no change: no base asked."""
    change = _checked(AgentUpdate, change)
    s: dict[str, Any] = {}
    for field, key in (("name", "name"), ("category", "category"), ("total", "total"), ("def_", "def")):
        if field in change.model_fields_set:
            s[key] = getattr(change, field)
    if "def" in s:
        s["def"] = _clean_def(s["def"])
    a = db.agents.find_one({"_id": aid})
    if not a:
        raise AgentError(404, "ไม่พบ Agent นี้ในคลัง")
    if s.get("name", a["name"]) == a["name"] and _canon(s.get("def", a["def"])) == _canon(a["def"]):
        s.pop("name", None)
        s.pop("def", None)
    elif change.base != agent_rev(a["name"], a["def"]):  # bodies.AgentUpdate asks for base with a name or def
        _tell(aid)  # a room holding the owner's copy meanwhile (live._agent_in) shows the library's again
        raise AgentStale(a["name"])
    if not s:
        return _public(a)
    if "def" in s:  # 🛡 what it had is old from now on, whoever changes it, kept before it changes (past.py, phase 7 item 189)
        from .past import remember
        if not remember(db, "agent", aid, a.get("def"), s["def"], ""):
            raise OldNotKept()
    s["updated_at"] = now()
    db.agents.update_one({"_id": aid}, {"$set": s})  # under LOCK (_locked): nobody writes it in between
    if "def" in s or "name" in s:
        _tell(aid)
    return _public({**a, **s})


@_locked
def put_back(db, aid: str, written: dict[str, Any], before: dict[str, Any]) -> bool:
    """Undo a change that never finished (toolchange.py: someone changed the box meanwhile, or the change failed
    half way): the Agent's def back to `before`, only while it is still what that change `written`. Not update():
    the words it put there were never in use, so they do not become "old" (past.py) and may be sent again."""
    a = db.agents.find_one({"_id": aid}, {"def": 1})
    if not a or _canon(a.get("def")) != _canon(written):
        return False
    db.agents.update_one({"_id": aid}, {"$set": {"def": before, "updated_at": now()}})  # under LOCK: nobody in between
    _tell(aid)
    return True


@_locked
def drop_copy(db, aid: str, written: dict[str, Any]) -> bool:
    """Take away a copy the AI tool made for one box (toolchange.py, "this_box") when its change will not finish: only
    while it is still what that change wrote. The caller holds LOCK and has counted that no box uses it."""
    a = db.agents.find_one({"_id": aid}, {"name": 1, "def": 1})
    if not a or _canon({"name": a["name"], "def": a.get("def")}) != _canon(written):
        return False
    db.agents.delete_one({"_id": aid})  # under LOCK: nobody in between
    _tell(aid)
    return True


@_locked
def copy(db, aid: str) -> dict[str, Any]:
    a = db.agents.find_one({"_id": aid})
    if not a:
        raise AgentError(404, "ไม่พบ Agent นี้ในคลัง")
    return create(db, AgentCreate.model_validate({"name": f"{a['name']} (สำเนา)"[:80], "category": a.get("category") or "",
                                                   "total": 1, "def": a["def"]}))


@_locked
def delete(db, aid: str, flow_dir: Path, projects: dict[str, Path] | None = None) -> dict[str, Any]:
    """Refused while a box holds it: in a saved flow, or in a factory open now (an Agent just put on a box there is not
    in its folder yet; the room counts as it has it, as toolchange._units) · and while a saved flow cannot be read,
    as nobody knows which boxes it holds (Codex 22 Nov 2026: deleting went ahead past a flow not read)."""
    from .live import open_boxes
    unread: list[str] = []
    saved = boxes_using(flow_dir, projects, unread).get(aid) or {}
    rooms = open_boxes("")  # every room: no factory is named ""
    used = {f: len(ids) for f, ids in saved.items() if f not in rooms}
    used.update({f: len(u[aid]) for f, u in rooms.items() if u.get(aid)})
    if used:
        where = ", ".join(f"{f} ({n})" for f, n in sorted(used.items()))
        raise AgentError(409, f"Agent นี้ยังแปะอยู่ในกล่องของผัง {where} เอาออกจากกล่องก่อนจึงลบได้")
    unknown = sorted(f for f in unread if f not in rooms)
    if unknown:
        raise AgentError(503, f"ยังลบไม่ได้: อ่านผังของ {', '.join(unknown)} ไม่ได้ (ไฟล์กำลังถูกเขียน หรือเสีย) "
                              "จึงยังไม่รู้ว่ามีกล่องไหนใช้ Agent นี้ · รอสักครู่แล้วลองใหม่ ถ้ายังไม่ได้ให้เปิดโรงงานนั้นดูก่อน")
    if not db.agents.delete_one({"_id": aid}).deleted_count:
        raise AgentError(404, "ไม่พบ Agent นี้ในคลัง")
    return {"deleted": aid}


def uses(flow_dir: Path, projects: dict[str, Path] | None = None) -> dict[str, dict[str, int]]:
    """How many boxes of each saved flow hold each Agent: {agent id: {flow name: boxes}}."""
    return {aid: {f: len(ids) for f, ids in flows.items()} for aid, flows in boxes_using(flow_dir, projects).items()}


def boxes_using(flow_dir: Path, projects: dict[str, Path] | None = None,
                unread: list[str] | None = None) -> dict[str, dict[str, list[str]]]:
    """The boxes of each saved flow holding each Agent: {agent id: {flow name: [box ids]}} (item 189 step 2ข: the tool
    says, and checks again, which boxes a change of a shared Agent touches).
    projects = name → the project's ผัง.anvil.json (a project hides an old-style flow of the same name).
    unread: the flows there that could not be read are added to it (a file being written, broken): which boxes they
    hold is not known (Codex 22 Nov 2026: skipped, a shared box fell off the list): JSON that is no ANVIL flow (`[]`)
    too, and a factory still in the registry whose flow file is not found (Codex 22 Nov 2026, second look) · an
    old-style flow file gone since the folder was listed is no flow (deleted)."""
    files = {p.stem: p for p in sorted(flow_dir.glob("*.json"))} if flow_dir.exists() else {}
    files.update(projects or {})
    registered = set(projects or {})
    out: dict[str, dict[str, list[str]]] = {}
    for name, p in files.items():
        try:
            flow = json.loads(p.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            if name not in registered:
                continue
            flow = None
        except (OSError, ValueError):
            flow = None
        if not (isinstance(flow, dict) and flow.get("schema") == "anvil-flow/1" and isinstance(flow.get("nodes", []), list)):
            if unread is not None:
                unread.append(name)
            continue
        for n in flow.get("nodes", []):
            aid = box_agent(n) if isinstance(n, dict) and n.get("kind") == "box" else None
            if aid:
                out.setdefault(aid, {}).setdefault(name, []).append(str(n.get("id")))
    return out
