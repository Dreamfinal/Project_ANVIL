"""The Agent library (phase 3 section 10): a box is the gun, the Agent is the bullet.

An Agent is everything about the work: its kind (agent / python / agent-python), AGENTS.md, scripts,
packages, example files, control panel, AI tool, model, effort, timeout, Work/QC and the internet switch.
A box keeps its name, ports, concurrency and machine tags, and holds a copy of the Agent it was given:
executor = {**the agent's settings, "agent": {"id", "name"}}.

Each factory has a library of its own (phase 7 item 203, owner 28 Nov 2026: Top and Big open "เฝ้า 4 เขียนและรูป" and
see the same Agents, whichever machine they open it on; "เฝ้า 5 แปล" has its own): the collection "agents" of the
factory's database (store.FACTORY_COLLECTIONS), so every function here takes the factory's database
(store.for_flow(db, name)) · the central one refuses it (store.WrongDatabase). An Agent of another factory comes in
only as a copy with an id of its own (take): changing the copy never changes the one it came from. category is a
group inside the factory. Each Agent has a number of units (total); every box that uses it takes one. All units
are the same Agent: change it once, every box using it changes (publishing always takes the latest settings from
the library). A factory made as a copy of another gets Agents of its own (own_copies).
"""

from __future__ import annotations

import functools
import json
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, TypeVar

from pydantic import BaseModel, ValidationError

# box_agent / resolve live in agent_refs.py: the team web's browser runs them, and it has no pydantic or bodies.py
# (owner 18 Nov 2026: with them here the team web's flow checker did not start, and ▶ รัน said "ต่อ Server ไม่ได้")
from .agent_refs import agent_rev, box_agent, resolve  # noqa: F401  (agents.resolve / agents.box_agent: the Server's callers)
from .bodies import AgentCreate, AgentUpdate, thai_errors
from . import store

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


def _from(a: dict[str, Any]) -> dict[str, Any]:
    """The factory a copy came from (take), by name: the screen shows "จาก <factory>" · none = made here."""
    f = a.get("from")
    return {"from": f["factory"]} if isinstance(f, dict) and isinstance(f.get("factory"), str) else {}


def _public(a: dict[str, Any]) -> dict[str, Any]:
    return {"id": a["_id"], "name": a["name"], "category": a.get("category") or "", "total": a["total"],
            "def": a["def"], "rev": agent_rev(a["name"], a["def"]),  # send it back as base with a change (update)
            "updated_at": a["updated_at"].isoformat() if a.get("updated_at") else None, **_from(a)}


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
    """An Agent without its settings (phase 7 item 178): what the library's list shows. The kind stands for the
    settings."""
    t = (a.get("def") or {}).get("type")
    return {"id": a["_id"], "name": a["name"], "category": a.get("category") or "", "total": a["total"],
            "kind": t if isinstance(t, str) else "agent",
            "updated_at": a["updated_at"].isoformat() if a.get("updated_at") else None, **_from(a)}


_LIST_KEYS = {"name": 1, "category": 1, "total": 1, "def.type": 1, "updated_at": 1, "from": 1}


def list_agents(f) -> list[dict[str, Any]]:
    """Every Agent of this factory's library, without its settings (phase 7 item 178, owner 19 Nov 2026: "ทำให้มันลื่น
    โหลดไว"): 738 Agents with their AGENTS.md were 21.6 MB on every page load. A screen asks full_agents for the few
    it uses."""
    return [_info(a) for a in f.agents.find({}, _LIST_KEYS).sort([("category", 1), ("name", 1)])]


SEARCH_MAX = 500


def search(factories: list, words: str) -> dict[str, Any]:
    """🔎 ค้นหาข้ามโรงงาน (item 203): the Agents of these factories (only the ones the person may open: the caller
    says which) whose name, group or factory holds the words, each with its factory · at most SEARCH_MAX, and says
    when there were more. No words = every Agent of them (up to the same number)."""
    w = words.strip().lower()
    out: list[dict[str, Any]] = []
    more = False
    for f in factories:
        for a in f.agents.find({}, _LIST_KEYS).sort([("category", 1), ("name", 1)]):
            if w and w not in f"{a['name']} {a.get('category') or ''} {f.flow}".lower():
                continue
            if len(out) >= SEARCH_MAX:
                more = True
                break
            out.append({**_info(a), "factory": f.flow})
        if more:
            break
    return {"agents": out, "more": more}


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


def _copy_of(a: dict[str, Any], src_name: str | None) -> dict[str, Any]:
    """A new Agent (its own id) with what `a` is now · from = the factory it came from, when another one."""
    return {"_id": "ag_" + secrets.token_hex(8), "name": a["name"], "category": a.get("category") or "",
            "total": a.get("total") or 1, "def": a["def"], "created_at": now(), "updated_at": now(),
            **({"from": {"factory": src_name, "id": a["_id"]}} if src_name else {})}


@_locked
def own_copies(src, dst, flow: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """A factory made from another one (a copy, or a copied folder opened as a new project) gets an Agent of its own
    for each one its boxes hold (owner 27 Nov 2026: "ถ้าโคลนมา ก็ต้องเป็น agent ของโรงงานนั้นๆ ของใครของมัน แก้ agent
    แล้วไม่กระทบกัน"), in its own library (dst). Boxes of this flow that shared one Agent share its new one, as they
    did. The new one has the name and settings of src's library now (the same version: rev stays, as rev is its name
    and settings); an Agent src does not have (src None: a folder from elsewhere) is made from the copy its first box
    holds. Returns the flow and the Agents made, for drop_new when the factory is not made after all."""
    nodes = flow.get("nodes") or []
    ids = list(dict.fromkeys(aid for n in nodes if (aid := box_agent(n))))
    if not ids:
        return flow, []
    lib = {a["_id"]: a for a in src.agents.find({"_id": {"$in": ids}})} if src is not None else {}
    new: dict[str, str] = {}
    made: list[str] = []
    try:
        for aid in ids:
            a = lib.get(aid)
            if a is None:  # the box's own copy (as a box with an Agent no library has keeps it)
                ex = next(n["executor"] for n in nodes if box_agent(n) == aid)
                try:
                    d = _clean_def(ex)
                except AgentError:  # not a kind the library takes: the box keeps its copy under a new id, as before
                    new[aid] = "ag_" + secrets.token_hex(8)
                    continue
                a = {"_id": aid, "name": str(ex["agent"].get("name") or "Agent")[:80].strip() or "Agent",
                     "category": "", "total": 1, "def": d}
            doc = _copy_of(a, None)
            dst.agents.insert_one(doc)
            new[aid] = doc["_id"]
            made.append(doc["_id"])
    except BaseException:
        drop_new(dst, made)
        raise
    out = []
    for n in nodes:
        aid = box_agent(n)
        if aid:
            ex = n["executor"]
            n = {**n, "executor": {**ex, "agent": {**ex["agent"], "id": new[aid]}}}
        out.append(n)
    return {**flow, "nodes": out}, made


@_locked
def drop_new(db, ids: list[str]) -> None:
    """Take away the Agents own_copies made for a factory that was not made after all (no box holds them)."""
    if ids:
        db.agents.delete_many({"_id": {"$in": list(ids)}})


# ---------------------------------------------------------------- the boxes of this factory, ลบ, เลิกทำ, copies, groups
# (phase 7 item 203: the library screen of each factory · api.py _agents_* is what the owner's and the team's routes call)

def in_boxes(flow: dict[str, Any] | None) -> dict[str, list[dict[str, str]]]:
    """The boxes of this flow holding each Agent: {agent id: [{id, label}]} (what the list shows as "ใช้ในกล่อง …")."""
    out: dict[str, list[dict[str, str]]] = {}
    for n in (flow or {}).get("nodes") or []:
        aid = box_agent(n) if isinstance(n, dict) and n.get("kind") == "box" else None
        if aid:
            out.setdefault(aid, []).append({"id": str(n.get("id")), "label": str(n.get("label") or n.get("id"))})
    return out


DELETE_MAX = 1000


@_locked
def delete(f, ids: list[str], holding: Callable[[], dict[str, list[dict[str, str]]]], by: str) -> dict[str, Any]:
    """ลบ these Agents of the factory (always said one by one: there is no "every Agent"). Who holds them is asked
    again here, under LOCK, right before they go (holding: the boxes of the factory as its room has them now, or as
    saved; it raises AgentError when the flow cannot be read, as nobody knows then which boxes hold what): one put on
    a box since the screen looked is not deleted, and said (skipped). What goes is kept for เลิกทำ (agents_undo, a
    day: undo = its key). Returns {deleted: [ids], skipped: [{id, name, boxes: [labels]}], missing: [ids], undo}."""
    want = list(dict.fromkeys(ids))
    if not want or len(want) > DELETE_MAX:
        raise AgentError(422, f"บอกรหัส Agent ที่จะลบ อย่างน้อย 1 อย่างมาก {DELETE_MAX} ตัว")
    used = holding()
    docs = {a["_id"]: a for a in f.agents.find({"_id": {"$in": want}})}
    go, skipped = [], []
    for aid in want:
        a = docs.get(aid)
        if a is None:
            continue
        if used.get(aid):
            skipped.append({"id": aid, "name": a["name"], "boxes": [b["label"] for b in used[aid]]})
        else:
            go.append(a)
    undo = None
    if go:
        undo = "un_" + secrets.token_hex(10)
        f.agents_undo.insert_one({"_id": undo, "docs": go, "by": by, "at": now()})
        f.agents.delete_many({"_id": {"$in": [a["_id"] for a in go]}})
        for a in go:
            _tell(a["_id"])
    return {"deleted": [a["_id"] for a in go], "skipped": skipped, "missing": [i for i in want if i not in docs], "undo": undo}


@_locked
def restore(f, undo: str) -> dict[str, Any]:
    """เลิกทำ one ลบ: every Agent it took away comes back as it was (its id, name, group, settings, units). One the
    library has again meanwhile (the same id) stays as the library has it, and is said (kept)."""
    d = f.agents_undo.find_one({"_id": undo})
    if not d:
        raise AgentError(404, "เลิกทำไม่ได้แล้ว: ไม่พบการลบนี้ (เกิน 1 วัน หรือเลิกทำไปแล้ว)")
    back, kept = [], []
    for a in d["docs"]:
        if f.agents.find_one({"_id": a["_id"]}, {"_id": 1}):
            kept.append(a["_id"])
            continue
        f.agents.insert_one(a)
        back.append(a["_id"])
        _tell(a["_id"])
    f.agents_undo.delete_one({"_id": undo})
    return {"restored": back, "kept": kept}


@_locked
def take(dst, src, ids: list[str]) -> dict[str, Any]:
    """คัดลอกมาโรงงานนี้: a copy of each of these Agents of another factory (src) into this one (dst), with an id of its
    own and from = where it came from: changing the copy never changes the original. Returns {made, missing}."""
    if dst == src:
        raise AgentError(422, "Agent อยู่ในโรงงานนี้แล้ว: ใช้ ทำสำเนา แทน")
    want = list(dict.fromkeys(ids))
    docs = {a["_id"]: a for a in src.agents.find({"_id": {"$in": want}})}
    made = []
    for aid in want:
        if aid in docs:
            doc = _copy_of(docs[aid], src.flow)
            dst.agents.insert_one(doc)
            made.append(_public(doc))
    return {"made": made, "missing": [i for i in want if i not in docs]}


@_locked
def regroup(f, ids: list[str], category: str) -> dict[str, Any]:
    """ย้ายหมวด: these Agents into one group (only the group changes: no new version, no box changes)."""
    want = list(dict.fromkeys(ids))
    r = f.agents.update_many({"_id": {"$in": want}}, {"$set": {"category": category, "updated_at": now()}})
    return {"moved": r.matched_count}


# ---------------------------------------------------------------- once: the central library into each factory's

def move_to_factories(c, flow_dir: Path, projects: dict[str, Path], log=print) -> dict[str, int] | None:
    """Phase 7 item 203, once (each Server start looks; nothing to do = nothing done): every Agent of the old central
    library goes into the library of the factory whose boxes hold it (none was held in two on 28 Nov 2026; one that
    is gets the same id in each, as the boxes point to it). One no box holds goes to the factory named by its group
    (category: the factory it was made in), when there is one. The rest (no box, no factory of that name: 389 on
    28 Nov 2026) are deleted, as the owner said ("ลบทิ้ง", 28 Nov 2026; the backup before has them) · but not while
    a saved flow cannot be read (which boxes it holds is not known): those wait for the next start. Each Agent leaves
    the central library only once it is in its factory's, so a stop half way loses nothing.
    The members' machine shelves (team_shelf) go too ("ลบ", owner 28 Nov 2026): the library of each factory took
    their place, and 355 of their 380 Agents were the same Agents as the factories hold."""
    old = store.plain(c)
    if "team_shelf" in old.list_collection_names():
        old.drop_collection("team_shelf")
        log("[anvil] 203: the machine shelves (team_shelf) are gone: each factory has its own library")
    if not old.agents.estimated_document_count():
        return None
    unread: list[str] = []
    used = boxes_using(flow_dir, projects, unread)
    names = set(projects) | ({p.stem for p in flow_dir.glob("*.json")} if flow_dir.exists() else set())
    counts = {"moved": 0, "deleted": 0, "waiting": 0}
    with LOCK:
        for a in list(old.agents.find({})):
            homes = sorted(used.get(a["_id"]) or ([a["category"]] if a.get("category") in names else []))
            if not homes:
                if unread:
                    counts["waiting"] += 1
                    continue
                old.agents.delete_one({"_id": a["_id"]})
                counts["deleted"] += 1
                continue
            for h in homes:
                store.for_flow(c, h).agents.replace_one({"_id": a["_id"]}, a, upsert=True)
            old.agents.delete_one({"_id": a["_id"]})
            counts["moved"] += 1
    if not old.agents.estimated_document_count():
        old.drop_collection("agents")
    waiting = f", {counts['waiting']} wait (flows not read: {', '.join(unread)})" if counts["waiting"] else ""
    log(f"[anvil] 203: Agent library into each factory: {counts['moved']} moved, {counts['deleted']} deleted "
        f"(no box, no factory){waiting}")
    return counts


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
