"""ANVIL job queue: runs, packets, jobs, leases and routing along the published graph.

Guarantees (see docs/archive/DESIGN-phase1.md section 5):
- a READY job is handed to exactly one worker at a time (compare-and-swap inside a transaction)
- every claim gets a fresh secret token; only the current token may heartbeat / complete / fail,
  so a worker whose lease expired can never commit late results
- an expired lease puts the job back to READY automatically (up to max_attempts, then DEAD)
- completing a job, creating its output packets, routing them along the pipes and creating the
  next jobs happen in ONE transaction: there is no moment where a job is done but its output is lost
- a completion retried with the same request_id returns the stored answer instead of running twice
- per-box concurrency is counted on the server across all workers
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import threading
import uuid
from collections import Counter, OrderedDict
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from pymongo import ReturnDocument, UpdateOne, WriteConcern
from pymongo.collection import Collection
from pymongo.database import Database

from . import store
from .ai_rules import PROVIDERS  # the AI tools a machine may run (worker.find_cli): one list with the box lock
from .compile import DEFAULT_MAX_HOPS, PACKAGE_NAME as PACKAGE_RE, compile_flow, example_refs, file_refs

# how long a machine's hold on a job lasts without a heartbeat (it beats every 5 s). 60 s lost finished work when the
# database was busy (25 Nov 2026, Part 1 with 3 other factories running: 9 jobs taken back, ~10 min lost; owner:
# "ตามหน่อยว่ามันนานเพราะอะไร" · "แก้ทั้งสองอย่าง"). 180 s: a dead machine's job goes to another 2 min later instead
LEASE_SECONDS = int(os.environ.get("ANVIL_LEASE_SECONDS", "180"))
MAX_ATTEMPTS = int(os.environ.get("ANVIL_MAX_ATTEMPTS", "3"))  # owner 9 Nov 2026: a broken job may retry, 3 tries max
RETRY_BACKOFF_SECONDS = 2
MAX_PACKAGES = 5000  # Python packages a worker may report
LOGS_KEPT = 5  # log.txt of the last N attempts are kept on a job


class QueueError(Exception):
    def __init__(self, status: int, code: str, message: str, detail: Any = None):
        super().__init__(message)
        self.status, self.code, self.message, self.detail = status, code, message, detail


def now() -> datetime:
    return datetime.now(timezone.utc)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:20]}"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------- "still here" writes (28 Nov 2026)
# The owner's database is on a hard disk (SATA). Every write waited until it was on the disk (a replica set's
# default, w:majority, waits for the journal) and the disk makes only ~100–150 such trips a second, so with many runs
# at once it sat at 100% (owner: "Disk จะขึ้น 100% เพราะดาต้าเบสมันรับข้อมูลถี่เกินไป"). Most of those writes said only
# "still here": a machine's / member's last_seen (9 a second in one hour of 26 Nov) and every job's lease and
# progress every 5 s. Those are written only when the stored value is old (mark_seen, LEASE_RENEW, _progress_news),
# and with QUICK: kept in memory at once, on the disk with the journal ~0.1 s later; a MongoDB crash loses at most
# that, and the next beat says it again. Results, packets, runs, jobs made … keep the default and wait for the disk.
QUICK = WriteConcern(w=1, j=False)
SEEN_EVERY = 5  # s: a machine counts as on for 20 s (WAIT_ONLINE_SECONDS, list_workers, members), so 4 tries in it


def quick(coll: Collection) -> Collection:
    """coll for a write that may be lost (see QUICK). Only for "still here" writes, never a result."""
    return coll.with_options(write_concern=QUICK)


def stale(seen: Any, every: float) -> bool:
    """The stored time is missing or at least `every` seconds old."""
    return not isinstance(seen, datetime) or (now() - seen).total_seconds() >= every


def mark_seen(db: Database, worker: dict[str, Any], also: dict[str, Any] | None = None) -> None:
    """The machine was seen now: written only when the stored last_seen is SEEN_EVERY old or `also` (tags, py)
    changes something. `worker` is the document authenticate read on this request; it is kept up to date, so a
    claim of 50 jobs in one call writes once."""
    also = {k: v for k, v in (also or {}).items() if worker.get(k) != v}
    if not also and not stale(worker.get("last_seen"), SEEN_EVERY):
        return
    t = now()
    quick(db.workers).update_one({"_id": worker["_id"]}, {"$set": {"last_seen": t, **also}})
    worker.update({"last_seen": t, **also})


def fingerprint(obj: Any) -> str:
    return sha(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str))


# "AND ครบทุกชิ้น" asks "is anything above me still working on this story?" when a piece arrives. A box that finished
# sends its ports one after another (and an AND lets its legs go one after another), so asked at once the answer
# came while the second piece was still on its way: owner 12 Nov 2026, QC หมวด6 sent "ข้อมูลเนื้อหา" and "รูป"
# together and "AND ครบทุกชิ้น · ก่อน 02-10" let go twice (02-10 got everything, then the picture alone).
# While pieces are being sent the question waits, and is asked once every piece of that send has arrived.
_soon = threading.local()


@contextmanager
def sending():
    """Hold back "AND ครบทุกชิ้น" checks until everything sent inside this block has arrived (nested: the outermost)."""
    if getattr(_soon, "later", None) is not None:
        yield
        return
    later: list[tuple[Any, ...]] = []
    _soon.later = later
    try:
        yield
        from .gates import sweep
        while later:  # what a check lets go is sent in turn, and its own checks wait for all of that
            db, s, run, compiled, traces = later.pop(0)
            sweep(db, s, run, compiled, traces)
    finally:
        _soon.later = None


def sweep_soon(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], traces: list[str]) -> bool:
    """Queue an "AND ครบทุกชิ้น" check for after the send in progress (False: no send in progress, check now)."""
    later = getattr(_soon, "later", None)
    if later is None:
        return False
    later.append((db, s, run, compiled, traces))
    return True


def in_txn(db: Database, fn: Callable[[Any], Any]) -> Any:
    """Run fn(session) in a transaction; pymongo retries transient conflicts for us."""
    with db.client.start_session() as s:
        return s.with_transaction(lambda sess: fn(sess))


# --------------------------------------------------------------------------- which factory (phase 7 10D)

def on_run(db: Database, run_id: str) -> store.FactoryDB:
    """The database of the factory this run belongs to."""
    f = store.on(db, "runs", str(run_id or ""))
    if f is None:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    return f


def on_job(db: Database, job_id: str) -> store.FactoryDB:
    f = store.on(db, "jobs", str(job_id or ""))
    if f is None:
        raise QueueError(409, "LEASE_LOST", "ไม่พบงานนี้แล้ว")
    return f


def on_version(db: Database, vid: str) -> store.FactoryDB:
    f = store.on(db, "flow_versions", str(vid or ""))
    if f is None:
        raise QueueError(404, "VERSION_NOT_FOUND", f"ไม่พบผังเวอร์ชัน {vid}")
    return f


# --------------------------------------------------------------------------- publish / runs

def publish(db: Database, name: str, flow: dict[str, Any], library: bool = True) -> dict[str, Any]:
    """library=False: the boxes keep the Agents they carry (a test's own flow, the read test). Every run of a factory
    (the owner's ▶ and the team web's, phase 7 item 221) takes the library's."""
    from .agents import resolve
    db = store.for_flow(db, name)  # the factory's own database (made the first time)
    if library:
        flow = resolve(db, flow)  # every box gets its Agent as the library has it now
    compiled = compile_flow(flow)
    if not compiled["ok"]:
        raise QueueError(422, "FLOW_HAS_ERRORS", "ผังยังมีจุดผิด เผยแพร่ไม่ได้",
                         [i for i in compiled["issues"] if i["level"] == "error"])
    # files attached to boxes (scripts) must already be uploaded: workers fetch them by sha256
    for n in flow.get("nodes") or []:
        if n.get("kind") == "box":
            try:
                _check_items(db, file_refs(n.get("executor") or {}))
            except QueueError as e:
                raise QueueError(422, e.code, f"กล่อง {n.get('label') or n.get('id')}: {e.message}") from None
        elif n.get("kind") == "gate" and (n.get("gate") or {}).get("type") == "paste":  # 📝 โจทย์ทีม's examples (item 250)
            try:
                _check_items(db, example_refs((n.get("gate") or {}).get("examples")))
            except QueueError as e:
                raise QueueError(422, e.code, f"เกต {n.get('label') or n.get('id')}: {e.message}") from None
    # boxes with a control panel: build "AGENTS.md ที่ใช้จริง" once here, the version this run uses
    from . import blobs
    from .panel import PanelError
    from .panelstore import attach_built
    try:
        attach_built(db, flow, compiled, blobs.put)
    except PanelError as e:
        raise QueueError(422, "PANEL_BROKEN", str(e)) from None
    flow, compiled = agents_out(db, flow, compiled)
    vid = store.scoped_id("v", db)
    db.flow_versions.insert_one({"_id": vid, "name": name, "flow": flow, "compiled": compiled, "created_at": now()})
    return {"version_id": vid, "name": name, "boxes": len(compiled["boxes"]),
            "routes": sum(len(r) for r in compiled["routes"].values()), "entries": compiled["entries"]}


# --------------------------------------------------------------------------- saved versions (phase 7 item 143)
# A claim, a finished job, the gates and every screen poll read the version their run uses. The biggest was 16 MB,
# MongoDB's ceiling (126 boxes, each AGENTS.md once in "flow" and again in "compiled"), read whole every time. Now:
# - AGENTS.md is kept once in the files by sha256; a version holds {"agents_md_ref": {sha256, size}} in its place
#   (agents_out), and a claim puts the text back (with_agents), so a worker gets what it always got
# - "flow" is read only by the one caller that needs it (with_flow=True)
# - a version never changes once written, so the newest VERSION_CACHE stay in memory. Callers only read what they
#   get: with ANVIL_CHECK_CACHE=1 (test_runtime turns it on) every hit checks nothing changed it.
VERSION_CACHE = int(os.environ.get("ANVIL_VERSION_CACHE", "32"))
TEXT_CACHE_BYTES = 64 * 1024 * 1024
_CHECK_CACHE = os.environ.get("ANVIL_CHECK_CACHE") == "1"
_versions: OrderedDict[str, tuple[dict[str, Any], str | None]] = OrderedDict()
_texts: OrderedDict[str, str] = OrderedDict()
_texts_bytes = 0
_cache_lock = threading.Lock()


def _print(v: Any) -> str:
    return hashlib.sha1(json.dumps(v, sort_keys=True, default=str, ensure_ascii=False).encode("utf-8")).hexdigest()


def _version(db: Database, vid: str, s=None, with_flow: bool = False) -> dict[str, Any]:
    if not (isinstance(db, store.FactoryDB) and store.ID_RE.match(vid or "") and vid.split("_")[1] == db.key):
        db = on_version(db, vid)
    if not with_flow:
        with _cache_lock:
            hit = _versions.get(vid)
            if hit is not None:
                _versions.move_to_end(vid)
        if hit is not None:
            if _CHECK_CACHE and _print(hit[0]) != hit[1]:
                raise RuntimeError(f"ผังเวอร์ชัน {vid} ในหน่วยความจำถูกแก้ (ผู้เรียกต้องอ่านอย่างเดียว)")
            return hit[0]
    v = db.flow_versions.find_one({"_id": vid}, None if with_flow else {"flow": 0}, session=s)
    if not v:
        raise QueueError(404, "VERSION_NOT_FOUND", f"ไม่พบผังเวอร์ชัน {vid}")
    if not with_flow:
        with _cache_lock:
            _versions[vid] = (v, _print(v) if _CHECK_CACHE else None)
            _versions.move_to_end(vid)
            while len(_versions) > VERSION_CACHE:
                _versions.popitem(last=False)
    return v


def _agents_ref(db: Database, ex: Any, done: dict[int, Any]) -> Any:
    """An executor with its AGENTS.md text stored once in the files, by sha256 (the same text in another box or
    another version is the same file)."""
    if not isinstance(ex, dict) or not isinstance(ex.get("agents_md"), str) or not ex["agents_md"]:
        return ex
    if id(ex) not in done:
        from . import blobs
        text = ex["agents_md"]
        ref = blobs.put(db, text.encode("utf-8"))
        _keep_text(ref["sha256"], text)
        done[id(ex)] = {**{k: v for k, v in ex.items() if k != "agents_md"}, "agents_md_ref": ref}
    return done[id(ex)]


def agents_out(db: Database, flow: dict[str, Any], compiled: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """The flow and its compiled form as a version keeps them: every box's AGENTS.md as a file reference."""
    done: dict[int, Any] = {}
    nodes = [{**n, "executor": _agents_ref(db, n["executor"], done)} if isinstance(n, dict) and "executor" in n else n
             for n in flow.get("nodes") or []]
    boxes = {bid: {**b, "executor": _agents_ref(db, b["executor"], done)} if "executor" in b else b
             for bid, b in (compiled.get("boxes") or {}).items()}
    return {**flow, "nodes": nodes}, {**compiled, "boxes": boxes}


def _keep_text(digest: str, text: str) -> None:
    global _texts_bytes
    with _cache_lock:
        if digest in _texts:
            _texts.move_to_end(digest)
            return
        _texts[digest] = text
        _texts_bytes += len(text)
        while _texts_bytes > TEXT_CACHE_BYTES and len(_texts) > 1:
            _texts_bytes -= len(_texts.popitem(last=False)[1])


def agents_text(db: Database, ex: dict[str, Any]) -> str:
    """A box's AGENTS.md, from a version of either kind (the text itself before phase 7 item 143, a reference after)."""
    if isinstance(ex.get("agents_md"), str):
        return ex["agents_md"]
    ref = ex.get("agents_md_ref")
    if not isinstance(ref, dict) or not isinstance(ref.get("sha256"), str):
        return ""
    with _cache_lock:
        text = _texts.get(ref["sha256"])
    if text is None:
        from . import blobs
        try:
            raw = blobs.read(db, ref["sha256"])
        except blobs.Missing:
            raise QueueError(500, "AGENTS_MD_MISSING", "ไม่พบไฟล์ AGENTS.md ของกล่องนี้ในคลัง") from None
        if hashlib.sha256(raw).hexdigest() != ref["sha256"]:
            raise QueueError(500, "AGENTS_MD_MISSING", "ไฟล์ AGENTS.md ของกล่องนี้ในคลังไม่ตรงกับที่บันทึกไว้")
        text = raw.decode("utf-8")
        _keep_text(ref["sha256"], text)
    return text


def with_agents(db: Database, ex: Any) -> Any:
    """An executor as a worker gets it: AGENTS.md as text."""
    if not isinstance(ex, dict) or "agents_md_ref" not in ex:
        return ex
    return {**{k: v for k, v in ex.items() if k != "agents_md_ref"}, "agents_md": agents_text(db, ex)}


def keep_gate(compiled: dict[str, Any], node: str) -> bool:
    """A 🎫 จองคิว gate that keeps its list (📋 เก็บรายชื่อไว้, phase 7 item 262, owner 4 Dec 2026: "ควรเริ่มรันจากเกตจองได้
    ฉันจะได้ส่ง 10 session ไปลุยหยิบงานในคิวไปทำ"): a run may start at it, each set one ask, one item handed out."""
    g = (compiled.get("gates") or {}).get(node) or {}
    return g.get("type") == "claim" and bool((g.get("config") or {}).get("keep"))


def gate_reach(compiled: dict[str, Any], gid: str) -> tuple[set[str], set[str]]:
    """(gates passed, boxes met) from a gate going forward through gates only: where a run started at it goes."""
    fwd = _graph(compiled)[0]
    gates = compiled.get("gates") or {}
    seen, met, todo = {gid}, set(), [gid]
    while todo:
        for b in fwd.get(todo.pop(), ()):
            if b in gates and b not in seen:
                seen.add(b)
                todo.append(b)
            elif b in compiled["boxes"]:
                met.add(b)
    return seen, met


def _run_after_gate(run: dict[str, Any], compiled: dict[str, Any], gid: str) -> set[str]:
    """The boxes of this run a gate sends to, through gates only."""
    met, rng = gate_reach(compiled, gid)[1], run.get("range")
    return met & set(rng.get("boxes") or rng["allowed"]) if rng else met


def list_goes_on(run: dict[str, Any], compiled: dict[str, Any], gid: str) -> bool:
    """The run that just brought a 📋 kept list to a 🎫 จองคิว gate hands it out too: a box after the gate is in the run
    (phase 8 item 272, owner 14 Dec 2026, boxes before and after the gate ticked in one run: "มันรันแค่ py กล่องแรก …
    มันไม่ยอมรันตรงเกตจองคิว"). A run of the box that makes the list only (item 262) keeps it and hands out nothing."""
    return bool(_run_after_gate(run, compiled, gid))


def ask_after_list(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], gid: str, pkt: dict[str, Any], n: int) -> None:
    """A list was kept in a run that goes on (list_goes_on). With limits, the gate joins series.asks and _fill hands out
    one item per free place ("พร้อมกัน") until no one is free; a run with no limits gets all that is free now."""
    if not run.get("series"):
        from .memory import ask
        ask(db, s, run, compiled, gid, pkt["trace"], take=max(1, n))
        return
    m = SET_TRACE.match(pkt["trace"] or "")
    db.runs.update_one({"_id": run["_id"], "series.asks.gate": {"$ne": gid}},
                       {"$push": {"series.asks": {"gate": gid, "set": int(m.group(1)) if m else None}}}, session=s)


STRAIGHT_GATES = ("valve", "or", "memory", "filter", "switch")  # a piece is through these at once, none keeps it for later


def lists_before(compiled: dict[str, Any], boxes: set[str], shut: set[str] | None = None) -> list[str]:
    """The 📋 gates (keep_gate) whose items go into one of these boxes, through gates only (phase 8 item 277). Only over
    gates that pass a piece at once, and no closed valve (shut): a ⏱ รอเวลา, Buffer or AND in between would hold what is
    handed out and leave the run its room, so the whole list would go out into it. There ▶ แจกงาน hands it out."""
    gates = compiled.get("gates") or {}
    keeps = [g for g in gates if keep_gate(compiled, g)]
    if not keeps:
        return []
    from .stock import _back, _gates_before
    stop = {g for g, sp in gates.items() if sp.get("type") not in STRAIGHT_GATES} | (shut or set())
    back = _back(compiled)
    return sorted(g for g in keeps if any(g in _gates_before(compiled, b, stop - {g}, back) for b in boxes))


def _resolve_port(box: dict[str, Any], port: str, side: str) -> str:
    # a first box with no input at all (owner 10 Nov 2026: "กล่องแรก สถานีแรก มันเป็นจุดเริ่มต้น มันไม่ต้องมี input ก็ได้นิ"):
    # port "" = just start it, nothing goes in
    if side == "inputs" and not box[side] and port == "":
        return ""
    for p in box[side]:
        if port in (p["id"], p["name"]):
            return p["id"]
    raise QueueError(422, "PORT_NOT_FOUND", f"กล่อง {box['label']} ไม่มีพอร์ต {port}")


def _resolve_box(compiled: dict[str, Any], box: str) -> str:
    if box in compiled["boxes"]:
        return box
    hits = [bid for bid, b in compiled["boxes"].items() if b["label"] == box]
    if len(hits) == 1:
        return hits[0]
    raise QueueError(422, "BOX_NOT_FOUND", f"ไม่พบกล่อง {box}" if not hits else f"มีกล่องชื่อ {box} หลายกล่อง ใช้ id แทน")


MAX_SETS = 100_000  # sets (ชุด) one run may make in all
MAX_SET_PACKETS = 1_000_000  # packets all sets of a run may put in at the start, at the same time


def _graph(compiled: dict[str, Any]) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Which node sends to which (boxes and gates), from the compiled routes."""
    fwd: dict[str, set[str]] = {}
    back: dict[str, set[str]] = {}
    for src, lst in compiled["routes"].items():
        a = src.split(":", 1)[0]
        for r in lst:
            fwd.setdefault(a, set()).add(r["box"])
            back.setdefault(r["box"], set()).add(a)
    return fwd, back


def _reach(start: str, nxt: dict[str, set[str]]) -> set[str]:
    seen, todo = {start}, [start]
    while todo:
        for b in nxt.get(todo.pop(), ()):
            if b not in seen:
                seen.add(b)
                todo.append(b)
    return seen


def box_range(compiled: dict[str, Any], first: str, last: str) -> list[str]:
    """"รันตั้งแต่กล่อง…ถึงกล่อง…": every box and gate on some path from the first box to the last one."""
    fwd, back = _graph(compiled)
    allowed = _reach(first, fwd) & _reach(last, back)
    if last not in allowed:
        raise QueueError(422, "RANGE_NOT_CONNECTED",
                         f"ของจากกล่อง {compiled['boxes'][first]['label']} ไหลไปไม่ถึงกล่อง {compiled['boxes'][last]['label']}")
    # a 📥 กล่องเก็บของ a box of the range pipes into is in the range too: it does no work, it only keeps what comes
    # (owner 14 Nov 2026: "มันมีข่าวเสียพยายามจะไหลลงกล่องเสีย แต่ว่ากล่องเสียไม่เห็นมีงานงอกขึ้นมาเลย" — a run of
    # 3.1–3.4: what 3.2 threw out stayed at 3.2 as "out of range" instead of going into 3.6 พักงาน)
    return sorted(allowed | ends_after(compiled, allowed, fwd))


def group_range(compiled: dict[str, Any], boxes: list[str]) -> tuple[list[str], list[str]]:
    """"รันเฉพาะกรุ๊ป" (phase 7 item 101, owner 17 Nov 2026: "จริงๆมันคือโหมดรันหลายกล่องนั่นแหละ แต่แทนที่ user จะกดเลือก
    กล่องไหนถึงกล่องไหน ก็เป็นเลือกกรุ๊ปแทนไง"): every box of the group, not only those on a path from one box to
    another (a group that branches would lose a branch), the gates between them (through gates only, no box outside the
    group in between) and the 📥 กล่องเก็บของ they pipe into, as box_range. Returns (allowed, entries): the entries are
    the boxes of the group that no other box of the group sends to, where new pieces go in."""
    fwd, back = _graph(compiled)
    gates = compiled.get("gates") or {}
    inside = set(boxes)

    def through_gates(start: str, nxt: dict[str, set[str]]) -> tuple[set[str], set[str]]:
        """(gates passed, boxes met) from a box, going through gates only"""
        seen: set[str] = set()
        met: set[str] = set()
        todo = [start]
        while todo:
            for b in nxt.get(todo.pop(), ()):
                if b in gates and b not in seen:
                    seen.add(b)
                    todo.append(b)
                elif b in compiled["boxes"]:
                    met.add(b)
        return seen, met

    after: set[str] = set()
    for b in inside:
        after |= through_gates(b, fwd)[0]
    allowed = set(inside)
    entries = []
    for b in sorted(inside):
        before, senders = through_gates(b, back)
        allowed |= before & after  # a gate between two boxes of the group
        if not senders & inside:
            entries.append(b)
    return sorted(allowed | ends_after(compiled, allowed, fwd)), entries


def ends_after(compiled: dict[str, Any], allowed: set[str], fwd: dict[str, set[str]]) -> set[str]:
    """Where a piece the range finished ends up without more work: the 📥 กล่องเก็บของ and the "ส่งไปโรงงานอื่น" gates
    right after the range, through gates only (a valve, an IF, …, no box in between), and the gates on the way.
    Phase 7 item 112 (17 Nov 2026: Big ran the group "เขียนบทความ" of บทความทั่วไป Part 1, ART001 stopped in front of
    "ส่งไป Part 2" as out of the range and Part 2 never got it) and item 121 (owner 17 Nov 2026: "งานตรงกรุ๊ปสุดท้าย
    พอทำเสร็จ มันจะต้องไหลไปกล่องสุดท้าย … มันคาอยู่ในที่งานสุดท้ายในกรุ๊ป": a store behind a valve was out of the
    range, so the piece stopped at the valve). Keeping and sending are not work: no box outside the range runs."""
    gates = compiled.get("gates") or {}
    reach: set[str] = set()
    ends: set[str] = set()
    todo = list(allowed)
    while todo:
        for b in fwd.get(todo.pop(), ()):
            if b not in gates or b in allowed:
                continue
            if gates[b].get("type") in ("store", "send"):
                ends.add(b)  # the piece stops here: a store keeps it, a send gate passes it to the other factory
                continue
            if keep_gate(compiled, b):
                ends.add(b)  # a list stops here too: the 📋 gate keeps it (item 272; before, only with a store after it)
            if b not in reach:
                reach.add(b)
                todo.append(b)
    if not ends:
        return set()
    back: dict[str, set[str]] = {}
    for a, nxt in fwd.items():
        for b in nxt:
            back.setdefault(b, set()).add(a)
    out = set(ends)
    todo = list(ends)
    while todo:
        for a in back.get(todo.pop(), ()):
            if a in reach and a not in out:
                out.add(a)
                todo.append(a)
    return out


def _clean_limits(limits: Any, compiled: dict[str, Any], new: bool, take: bool, ends_itself: bool = False) -> dict[str, Any] | None:
    """"จำนวนและเป้าหยุด" (phase 7 item 190, bodies.RunLimits) as the run keeps it in `series`:
    conc = jobs of the run at once (every mode, all boxes together) · total = new sets to start in all (None = on
    and on until a target: "ส่งซ้ำ", phase 7 item 207) · pieces = waiting pieces to take in all (None = all) · boxes =
    {box id: {at_once, good}} · targets / how = when and how the whole run stops. feed counts new sets when there are
    new pieces (with "ทั้งสองอย่าง" what waits goes in whole), else waiting pieces. Anything else is refused, never
    guessed."""
    if limits is None:
        return None
    if not isinstance(limits, dict):
        raise QueueError(422, "BAD_LIMITS", "จำนวนและเป้าหยุดต้องเป็นแบบฟอร์ม (bodies.RunLimits)")
    num = lambda v, lo, hi: v if isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi else None  # noqa: E731
    conc = num(limits.get("at_once"), 1, 10_000)
    feed = limits.get("feed")
    if conc is None or not (feed == "all" or num(feed, 1, MAX_FEED) is not None):
        raise QueueError(422, "BAD_LIMITS", "จำนวนและเป้าหยุด: ต้องบอกพร้อมกันกี่งาน (1–10,000) และรับเข้ากี่ชิ้น หรือทั้งหมด")
    t = limits.get("stop") if isinstance(limits.get("stop"), dict) else {}
    targets = {k: v for k, v in {"results": num(t.get("results"), 1, 10**9), "tokens": num(t.get("tokens"), 1, 10**13),
                                 "minutes": num(t.get("minutes"), 1, 10**6), "failed": num(t.get("failed"), 1, 10**6)}.items() if v}
    if t.get("store") is not None:
        # "มีของเข้ากล่องเก็บของครบ n ชิ้น" (phase 7 item 239): a 📥 store of this flow, kept with its name for the run bar
        st = t["store"]
        g = (compiled.get("gates") or {}).get(st.get("gate")) if isinstance(st, dict) and isinstance(st.get("gate"), str) else None
        n = num(st.get("n"), 1, 10**6) if isinstance(st, dict) else None
        if not g or g.get("type") != "store" or n is None or set(st) != {"gate", "n"}:
            raise QueueError(422, "BAD_LIMITS", "เงื่อนไขหยุด \"มีของเข้า\": ต้องบอกกล่องเก็บของ (gate) ของโรงงานนี้ และจำนวน 1–1,000,000 ชิ้น")
        targets["store"] = {"gate": st["gate"], "n": n, "label": g.get("label") or st["gate"]}
    if new and feed == "all" and not _ends(targets) and not ends_itself:
        raise QueueError(422, "SERIES_NEVER_STOPS", "ส่งของชุดเดิมซ้ำ ต้องตั้ง Output หรือเงื่อนไขหยุดอย่างน้อย 1 ข้อ")
    if new and feed != "all" and feed > MAX_SETS:
        raise QueueError(422, "TOO_MANY", f"ของใหม่ได้ไม่เกิน {MAX_SETS:,} ชุดต่อรอบ")
    boxes: dict[str, dict[str, int]] = {}
    for b, lim in (limits.get("boxes") or {}).items():
        bid = _resolve_box(compiled, str(b))
        row = {k: num((lim or {}).get(k), 1, 10_000 if k == "at_once" else MAX_FEED) for k in BOX_LIMITS}
        if not any(row.values()):
            raise QueueError(422, "BAD_LIMITS", f"เพดานกล่อง {compiled['boxes'][bid]['label']}: ตั้งอย่างน้อย 1 ช่อง")
        boxes[bid] = {k: v for k, v in row.items() if v}
    loop, gap = limits.get("loop", False), limits.get("gap")
    if not isinstance(loop, bool):
        raise QueueError(422, "BAD_LIMITS", "🔁 วนรอบใหม่ (loop) ต้องเป็น true หรือ false")
    if gap is not None and not (loop and isinstance(gap, dict) and set(gap) == {"min", "max"}
                                and num(gap["min"], 1, 1440) and num(gap["max"], 1, 1440) and gap["min"] <= gap["max"]):
        raise QueueError(422, "BAD_LIMITS", "พักระหว่างรอบ (gap) ต้องเป็น {min, max} นาที 1–1,440 (min ไม่เกิน max) และใช้คู่กับ loop")
    pace = limits.get("pace")
    if pace is not None and not (isinstance(pace, dict) and set(pace) == {"min", "max"} and num(pace["min"], 1, 1440)
                                 and num(pace["max"], 1, 1440) and pace["min"] <= pace["max"]):
        raise QueueError(422, "BAD_LIMITS", "⏰ เว้นระยะ (pace) ต้องเป็น {min, max} นาที 1–1,440 (min ไม่เกิน max)")
    return {"conc": conc, "total": (None if feed == "all" else feed) if new else 0,
            **({"loop": True, **({"gap": {"min": gap["min"], "max": gap["max"]}} if gap else {})} if loop else {}),
            **({"pace": {"min": pace["min"], "max": pace["max"]}} if pace else {}),
            "pieces": (None if feed == "all" or new else feed) if take else 0,
            **({"boxes": boxes} if boxes else {}), "targets": targets, "how": "now" if limits.get("how") == "now" else "finish",
            "launched": 0, "finished": 0}


BOX_LIMITS = ("at_once", "good")  # a box's "take" (its "Input") is gone since phase 7 item 207
MAX_FEED = 1_000_000  # bodies.MAX_FEED


AI_TYPES = ("agent", "agent-python", "llm-cli")

# 🔒 Claude is locked on this Server (phase 7 item 248, owner 1 Dec 2026: "ช่วยเมคชัวด้วยนะว่ามันลอคได้จริงๆ ฉันไม่อยากให้
# โควต้านายกับฉันหมดซะก่อน" · "รวมถึง admin ที่สั่ง server รันด้วย"): a run of the owner's, or of a แอดมิน on the machines
# they picked, may use these only. A team member's run on their own machine spends their own quota: every provider.
# Three locks, each one alone enough: start_run refuses (check_provider), no machine takes such a job (_may_take),
# and the Server's own worker is started with --no-claude (worker.NO_CLAUDE).
SERVER_PROVIDERS = ("codex",)
CLAUDE_LOCKED = ("Server นี้ล็อกให้ใช้ได้แค่ Codex (กันโควตา Claude ของเจ้าของหมด) · รอบของเจ้าของและรอบที่แอดมินสั่งรัน"
                 "บนเครื่องที่เลือก เลือกค่าย Claude ไม่ได้ · เปลี่ยนค่ายเป็น Codex แล้วรันใหม่")


def check_provider(ai: dict[str, Any] | None, member: dict[str, Any] | None) -> None:
    """Refuses a run that is not a member's own and picks an AI this Server does not run (SERVER_PROVIDERS): said, never
    switched to Codex quietly."""
    provider = (ai or {}).get("provider") or "codex"
    if not member and provider not in SERVER_PROVIDERS:
        raise QueueError(422, "CLAUDE_LOCKED", CLAUDE_LOCKED)


def clean_ai(ai: Any) -> dict[str, str] | None:
    """The run dialog's pick: provider (owner 10 Nov 2026: "ให้เลือกโมเดลเป็น claude ได้ด้วย … ในอนาคตจะได้ใช้ค่ายไหน
    ก็ได้"), model, effort; a bad one is refused (the worker would refuse it anyway)."""
    if not isinstance(ai, dict):
        return None
    from .ai_rules import bad_choice
    provider = str(ai.get("provider") or "").strip()
    model = str(ai.get("model") or "").strip()
    effort = str(ai.get("effort") or "").strip()
    if provider and provider not in PROVIDERS:
        raise QueueError(422, "BAD_AI", f"ไม่รู้จักค่าย AI: {provider}")
    if provider == "claude" and effort == "ultra":
        effort = "max"  # Claude Code's deepest is "max" (claude --effort low|medium|high|xhigh|max)
    if why := bad_choice(model or None, effort or None):
        raise QueueError(422, "BAD_AI", why)
    out = {**({"provider": provider} if provider else {}), **({"model": model} if model else {}),
           **({"effort": effort} if effort else {})}
    return out or None


# The model a run with none picked works with (phase 7 item 182, owner 20 Nov 2026: "ค่าประจำเครื่องก็ไม่ควรเป็น astra
# ฉันเคยตั้งดีฟอลไว้เป็น luna high"): Luna high, as every AI picker opens (editor/src/AiPick.tsx), never the machine's
# own Codex default (gpt-6.2-astra on the owner's PC), so a way to start a run that has no picker (▾ รันเร็ว,
# ▶ ปล่อยออก, a run the Server starts itself) cannot spend a costly model unseen. Claude Code: Sonnet high.
DEFAULT_MODEL = {"codex": "gpt-6-luna", "claude": "sonnet"}
DEFAULT_EFFORT = "high"


def with_default(ai: dict[str, Any] | None) -> dict[str, Any]:
    """The run's pick with Luna high (Sonnet high for Claude Code) where it names no model. A model picked without an
    effort keeps the machine's effort for it (not every model offers high)."""
    ai = dict(ai or {})
    if not ai.get("model"):
        ai["model"] = DEFAULT_MODEL[ai.get("provider") or "codex"]
        ai["effort"] = ai.get("effort") or DEFAULT_EFFORT
    return ai


def picked(executor: Any, ai: dict[str, Any] | None) -> Any:
    """An AI box's executor for its run: the provider, model and effort come from the run dialog only (owner
    10 Nov 2026: "ตรงกล่อง มีการตั้งค่า Agent model ที่ใช้ได้ด้วย อันนี้แปลกๆ ในเมื่อเราเลือกจะรันด้วยโมเดลอะไร ตอนจะกด
    รันนิ"). What an older flow still has in the box is not used; nothing picked = Luna high (with_default; a run
    started before item 182 has no ai kept)."""
    if not isinstance(executor, dict) or executor.get("type") not in AI_TYPES:
        return executor
    # one set of switches for both AIs (phase 7 item 105): internet and "ตอบเป็นแบบฟอร์ม" work the same with Codex
    # and Claude; the extras are Codex's own (the worker gives Claude none)
    ex = {k: v for k, v in executor.items() if k not in ("model", "effort")}
    ai = with_default(ai)
    ex["provider"] = ai.get("provider") or "codex"
    return {**ex, **{k: v for k, v in ai.items() if k != "provider"}}


def _needs(spec: dict[str, Any], ai: dict[str, Any] | None) -> list[str]:
    """What a machine must have for this box's job: the run's provider (Codex when none is picked), never the
    one an older flow still has in the box."""
    req = list(spec.get("requires") or [])
    ex = spec.get("executor") or {}
    if isinstance(ex, dict) and ex.get("type") in AI_TYPES:
        req = [t for t in req if t not in PROVIDERS] + [(ai or {}).get("provider") or "codex"]
    return req


def _with_pick(db: Database, job: dict[str, Any], executor: Any) -> Any:
    """An AI box's executor with the model / effort picked for its run (if any), or the box's own 🔒 locked one
    (phase 7 item 260: kept on the job when it was made, so a lock changed later does not touch a run already going)."""
    if not isinstance(executor, dict) or executor.get("type") not in AI_TYPES:
        return executor
    if job.get("ai_lock"):
        return picked(executor, job["ai_lock"])
    run = db.runs.find_one({"_id": job["run_id"]}, {"ai": 1}) or {}
    return picked(executor, run.get("ai"))


def box_ai(spec: dict[str, Any], run: dict[str, Any]) -> dict[str, Any] | None:
    """The AI a job of this box runs with: the box's 🔒 locked model (phase 7 item 260, owner 4 Dec 2026: "ถ้าติ๊กเลือกไว้
    กล่องนี้จะใช้โมเดลตามที่ตั้งค่าไว้ในกล่อง จะไม่ใช้ค่าที่ตั้งไว้ในรัน"), else the run dialog's pick."""
    return spec.get("ai_lock") or run.get("ai")


def check_locks(compiled: dict[str, Any], boxes: Any, member: dict[str, Any] | None) -> None:
    """🔒 Claude is locked on this Server (item 248) for a box's locked model too: a run of the owner's or a แอดมิน's
    that would run a box locked to Claude is refused, naming the box (never switched to Codex quietly)."""
    for bid in boxes:
        lock = (compiled["boxes"].get(bid) or {}).get("ai_lock")
        if lock and not member and lock["provider"] not in SERVER_PROVIDERS:
            raise QueueError(422, "CLAUDE_LOCKED", f"กล่อง {compiled['boxes'][bid]['label']} ล็อกโมเดลไว้ที่ Claude · " + CLAUDE_LOCKED)


def box_counter(job: dict[str, Any]) -> str:
    """The count of a box's jobs at work (its "ทำพร้อมกันไม่เกิน"): one per box of the factory, every run and every
    version of the flow together (phase 7 item 260, owner 4 Dec 2026: "กล่องนี้รันทีละ 1 เสมอ แม้ว่าจะตั้งค่ารันยังไง
    ก็ตาม"). It was one per version: a run started after the flow was edited had a count of its own, so 4.1 คัดข่าว,
    set to 1, could work on two jobs at once. A job made before keeps the key it was claimed with."""
    return job.get("box_counter") or f"{job['version_id']}:{job['box']}"


def blank_piece(items: Any, data: Any) -> bool:
    """A blank envelope: no file and no text, at most a test number {"n": k} (what the run window's "ชิ้นงานเปล่า"
    sent until 19 Nov 2026). The box gets nothing to work on."""
    return not items and (data is None or (isinstance(data, dict) and set(data) <= {"n"}))


def start_run(db: Database, version_id: str, inputs: list[dict[str, Any]],
              max_attempts: int | None = None, lease_seconds: int | None = None,
              limits: Any = None, range_: Any = None, workers: Any = None, inbox: bool = False,
              trigger: dict[str, Any] | None = None, member: dict[str, Any] | None = None,
              take: str | None = None, group: str | None = None, ai: Any = None, box_workers: Any = None,
              release: str | None = None, pick: Any = None, wait: bool = False,
              admin: dict[str, Any] | None = None, loop_of: dict[str, Any] | None = None) -> dict[str, Any]:
    """limits = "จำนวนและเป้าหยุด" (bodies.RunLimits.plain, phase 7 item 190): no more than at_once jobs of the run
    at once, pieces going into the first boxes only while it has room (_fill), the limits of the boxes, the stop
    targets. None = everything at once, no limit (▶ on a box, an inbox starting a run, the Server's own runs).
    wait = "📡 เฝ้ากล่อง" (phase 7 item 172): with take "first" and limits, the run does what waits for its
    boxes now and then keeps taking what comes to them (feed_waiting) until "รับเข้า" or a stop target ends it.
    pick = with take, only these waiting pieces (ids from "⏳ รอทำ"), the run window's "🎯 เลือกชิ้นที่จะรัน"
    (phase 7 item 104, owner 17 Nov 2026: "เขาอาจจะเลือกรันงานที่ 1 3 4 6 จากทั้งหมด 10 งาน").
    release = a 📥 กล่องเก็บของ: "ปล่อยออก" (phase 7 item 49), what is kept there goes along its pipe, on through
    the rest of the flow (a closed valve after it holds them as usual).
    ai = {model, effort} picked in the run dialog (owner 10 Nov 2026: "มันต้องมีปุ่มให้ปรับก่อนกดรันนะ"): every
    AI box of this run uses it instead of its own setting (empty = the box's own / the machine's default).
    inbox = also take every piece waiting in this factory's inboxes (phase 7 10C, "เอาของที่รออยู่").
    member = the team member who started it from the team web (phase 7 item 5): every job of the run is theirs.
    admin = 🛡 a แอดมิน who started it on the machines they picked (members.ROLES): a run like the owner's (any
    machine listed takes it, the Server's too), with their name on it and theirs to stop (teamshare.own_run).
    take = "ทำต่อของที่คาอยู่" (phase 7 10E/10F): "first" = what waits for the first box of the range, "all" = what
    waits anywhere in this factory (stock.take). group = runs of several factories started together: pieces one
    sends to another factory of the group go into that factory's run of the group (factories.arrive)."""
    if member and admin:
        raise QueueError(422, "MEMBER_AND_ADMIN", "รอบหนึ่งเป็นได้แบบเดียว: บนเครื่องของสมาชิก หรือบนเครื่องที่แอดมินเลือก")
    check_provider(clean_ai(ai), member)  # 🔒 the owner's and a แอดมิน's runs: Codex only (item 248), before anything is kept
    db = on_version(db, version_id)
    _refuse_off(db)
    v = _version(db, version_id)
    compiled = v["compiled"]
    prepared = []
    for item in inputs:
        if keep_gate(compiled, str(item.get("box", ""))):
            # 📋 a run started at the 🎫 จองคิว gate that keeps its list (item 262): each set is one ask, an empty piece
            bid, pid = str(item["box"]), "in"
            if not blank_piece(item.get("items"), item.get("data")) or item.get("blank") is not True:
                raise QueueError(422, "GATE_ASK", f"เริ่มที่ 🎫 {compiled['gates'][bid]['label']}: ส่งซองเปล่า (blank: true) "
                                                  "ทีละซอง เกตแจกตัวที่ยังว่างจากรายชื่อที่เก็บไว้ให้ซองละตัว")
            prepared.append((bid, pid, [], None))
            continue
        bid = _resolve_box(compiled, str(item.get("box", "")))
        pid = _resolve_port(compiled["boxes"][bid], str(item.get("port", "")), "inputs")
        if pid and blank_piece(item.get("items"), item.get("data")) and item.get("blank") is not True:
            # owner 19 Nov 2026: 14 blank envelopes went into 03 บก.หาข่าว · ค่าเงิน and the AI wrote "ไม่มีโจทย์ข่าว"
            # 14 times · "มันไม่ควรเกิดซองเปล่าเกิดขึ้นอีก": only one said to be blank goes in
            raise QueueError(422, "BLANK_PIECE", f"ซองเปล่า (ไม่มีไฟล์ ไม่มีข้อความ) เข้ากล่อง {compiled['boxes'][bid]['label']} ไม่ได้ · "
                             "พิมพ์หรือแนบไฟล์ หรือถ้าตั้งใจส่งซองเปล่าจริง ให้บอก blank: true")
        prepared.append((bid, pid, item.get("items") or [], item.get("data")))
    for _, _, items, _ in prepared:
        _check_items(db, items)
    asks = bool(prepared) and all(keep_gate(compiled, b) for b, *_ in prepared)
    if any(keep_gate(compiled, b) for b, *_ in prepared) and not asks:
        raise QueueError(422, "GATE_ASK_ALONE", "เริ่มที่เกตจองคิวที่เก็บรายชื่อ ใส่ของเข้ากล่องอื่นพร้อมกันไม่ได้")
    # a run asking a 📋 gate ends when its list runs out (memory._request_ends): "ส่งซ้ำ" needs no stop target there
    ser = _clean_limits(limits, compiled, new=bool(prepared), take=bool(take), ends_itself=asks)
    if ser and ser.get("loop") and (pick or wait or release is not None or group or trigger or inbox):
        # "ทำงานไปเรื่อยๆ" (phase 7 item 234) starts the same run again: not one of several factories, pieces picked
        # by hand, 📡 เฝ้ากล่อง, a store let out, or a run started by a clock / an inbox
        raise QueueError(422, "LOOP_NOT_HERE", "🔁 วนรอบใหม่ ใช้ได้กับรันโรงงานเดียวจากหน้ารัน "
                                               "(ไม่ใช่หลายโรงงาน โหมดโฟกัส เฝ้ากล่อง ปล่อยออก หรือรอบที่นาฬิกา/กล่องรับของเริ่ม)")
    rng = None
    if isinstance(range_, dict) and isinstance(range_.get("boxes"), list) and range_["boxes"]:
        # "รันเฉพาะกรุ๊ป" (phase 7 item 101): the boxes of one group, label = its name; or "หลายกล่อง" (phase 7 item 131,
        # owner 18 Nov 2026: "ติ๊กว่า 1 3 5 มันก็จะรันกล่อง 1 3 5 ไม่ใช่ รัน 1 2 3 4 5"): the boxes ticked, no label.
        # Both run the same way: only those boxes and the gates between them
        boxes = sorted({_resolve_box(compiled, str(b)) for b in range_["boxes"][:2000]})
        allowed_l, entries = group_range(compiled, boxes)
        allowed = set(allowed_l)
        if take == "first":  # what waits in front of any box of the group comes through the gates before it
            from .stock import _gates_before
            for b in boxes:
                allowed |= _gates_before(compiled, b)
        label = str(range_.get("label") or "")[:200]
        for g in {b for b, *_ in prepared if keep_gate(compiled, b)}:
            # 📋 started at the gate (item 262): it, the gates from it to the group's boxes and the stores after them
            passed, met = gate_reach(compiled, g)
            if not met & set(boxes):
                raise QueueError(422, "RANGE_INPUT", f"🎫 {compiled['gates'][g]['label']} ไม่ได้ส่งของเข้ากล่องของกรุ๊ปนี้")
            allowed |= passed | ends_after(compiled, passed, _graph(compiled)[0])
            entries = sorted({*entries, g})
        rng = {"boxes": boxes, "entries": entries, "label": label, "from": (entries or boxes)[0], "to": None,
               "allowed": sorted(allowed)}
        if any(bid not in entries for bid, *_ in prepared):
            raise QueueError(422, "RANGE_INPUT", ("ของที่ใส่ต้องเข้ากล่องแรกของกรุ๊ป (" if label else
                                                  "ของที่ใส่ต้องเข้ากล่องที่ติ๊กที่ไม่มีกล่องที่ติ๊กส่งของมาให้ (")
                             + ", ".join(compiled["boxes"][b]["label"] for b in entries) + ")")
    elif isinstance(range_, dict) and (range_.get("from") or range_.get("to")):
        first = _resolve_box(compiled, str(range_.get("from") or ""))
        last = _resolve_box(compiled, str(range_.get("to") or ""))
        allowed = set(box_range(compiled, first, last))
        if take == "first":  # what waits in front of the first box comes through the gates before it
            from .stock import _gates_before
            allowed |= _gates_before(compiled, first)
        starts = {first}
        for g in {b for b, *_ in prepared if keep_gate(compiled, b)}:
            # 📋 started at the gate (item 262) with a range of boxes (the run window opens on "กล่อง" when the gate's
            # group is the only box of a group inside a group: owner 4 Dec 2026, "เริ่มรันไม่ได้: ของที่ใส่ต้องเข้า
            # กล่องแรกของช่วง"): the gate must reach the first box through gates only; it and those gates join
            passed, met = gate_reach(compiled, g)
            if first not in met:
                raise QueueError(422, "RANGE_INPUT", f"🎫 {compiled['gates'][g]['label']} ไม่ได้ส่งของเข้า "
                                                     f"{compiled['boxes'][first]['label']} (กล่องแรกของช่วง)")
            allowed |= passed | ends_after(compiled, passed, _graph(compiled)[0])
            starts.add(g)
        rng = {"from": first, "to": last, "allowed": sorted(allowed)}
        if any(bid not in starts for bid, *_ in prepared):
            raise QueueError(422, "RANGE_INPUT", f"ของที่ใส่ต้องเข้ากล่องแรกของช่วง ({compiled['boxes'][first]['label']})")
    elif range_ is not None:
        # a range given but empty or of no known shape was taken as no range, and the whole factory ran
        # (phase 7 item 126): it is refused; no range at all (None) is a run of the whole flow
        raise QueueError(422, "BAD_RANGE", "ช่วงที่จะรันว่างหรือไม่ครบ: บอกกล่องแรกและกล่องสุดท้าย หรือกล่องของกรุ๊ป")
    if take == "first" and not rng:
        raise QueueError(422, "TAKE_NEEDS_BOX", "ทำต่อของที่คาก่อนกล่องแรก ต้องเลือกกล่อง")
    if wait and rng:
        # 📡 hands out the 📋 lists before its boxes (item 277): what a gate on the way turns away (ซ้ำ) goes on into the
        # store there, as in a run started at the gate
        for g in lists_before(compiled, _first_boxes(rng)):
            passed = gate_reach(compiled, g)[0]
            rng["allowed"] = sorted({*rng["allowed"], *passed, *ends_after(compiled, passed, _graph(compiled)[0])})
    check_locks(compiled, [b for b in rng["allowed"] if b in compiled["boxes"]] if rng else compiled["boxes"], member)
    if wait and (take != "first" or prepared or pick or release is not None or not ser
                 or (ser["pieces"] is None and not _ends(ser["targets"]))):
        # bodies._RunWith says which part is missing; this keeps any other caller to the same rule
        raise QueueError(422, "BAD_WAIT", "เฝ้ากล่อง ต้องเลือกกล่องที่จะรอ (take: first) ตั้งหยิบกี่ชิ้น หรือ Output / เงื่อนไขหยุดอย่างน้อย 1 ข้อ "
                                          "และไม่ใส่ของใหม่หรือเลือกชิ้นพร้อมกัน")
    picked = {str(i) for i in pick[:5000]} if isinstance(pick, list) and pick else None
    if picked and not take:
        raise QueueError(422, "PICK_NEEDS_TAKE", "เลือกชิ้นที่จะรันได้เฉพาะตอนทำต่อของที่คาอยู่")
    if release is not None:
        g = (compiled.get("gates") or {}).get(release)
        if not g or g.get("type") != "store":
            raise QueueError(422, "NOT_A_STORE", "ปล่อยออกได้เฉพาะกล่องเก็บของ")
        if (g.get("config") or {}).get("mode") == "cabinet":
            # 🗂 ตู้เอกสาร (item 256): it sends by itself, the top of its queue when the other factory has room
            raise QueueError(422, "CABINET_SENDS_ITSELF", f"🗂 {g['label']} ส่งข่าวเองตามลำดับใน Note เมื่อโรงงานปลายทางว่าง "
                                                          "ไม่มีปล่อยออกทีเดียวทั้งตู้ · อยากหยุดส่ง ให้ปิดช่องออก")
        if f"{release}:out" not in compiled["routes"]:
            raise QueueError(422, "STORE_NO_PIPE", f"{g['label']} ยังไม่ได้ต่อท่อออก ต่อท่อจากขา 'ออก' ไปกล่องที่จะใช้ของก่อน")
        if prepared or rng:
            raise QueueError(422, "RELEASE_ALONE", "ปล่อยของออกจากกล่องเก็บของ ใส่ของใหม่หรือเลือกช่วงพร้อมกันไม่ได้")
        take, ser = None, None
    at_once = None
    if ser:
        # one meaning in every mode (phase 7 item 190, owner 22 Nov 2026: "ให้มันเป็นไปในทางเดียวกัน ไม่ใช่ตัดผ้าแปะๆ"):
        # no more than "พร้อมกัน n" jobs of the run at once (claim, run_cap), what waits is taken in only while the
        # run has room (_fill), "รับเข้า" pieces in all (all = what waits now), and the stop targets hold
        at_once = ser["conc"]
        if take:
            ser["waiting"] = True
            if picked:
                ser["pick"] = sorted(picked)
                ser["pieces"] = None  # every piece picked by hand goes in ("🎯 โหมดโฟกัส"), one place at a time
            if wait:
                ser["wait"] = True  # feed_waiting keeps taking until "รับเข้า" or a stop target ends the run
            else:
                ser["before"] = now()  # only what waits now, never what comes later
    wlist = sorted({str(w) for w in workers})[:500] if isinstance(workers, list) and workers else None
    # "กล่องไหนรันเครื่องไหน" (owner 10 Nov 2026: "เลือกเครื่องTop ให้เครื่องTopรันกล่อง 1 … เลือกเครื่องนี้ รันกล่อง 2"):
    # {box: [machine ids]}; a box not listed goes to the run's machines (or any). The owner's runs only.
    bw: dict[str, list[str]] = {}
    if isinstance(box_workers, dict) and not member:
        for b, ws in list(box_workers.items())[:2000]:
            ids = sorted({str(w) for w in (ws if isinstance(ws, list) else [ws]) if w})[:50]
            if not ids:
                continue
            bid = _resolve_box(compiled, str(b))
            known = {d["_id"] for d in db.workers.find({"_id": {"$in": ids}, "revoked": {"$ne": True}}, {"_id": 1})}
            if set(ids) - known:
                raise QueueError(422, "NO_SUCH_MACHINE", f"ไม่พบเครื่องที่เลือกให้กล่อง {compiled['boxes'][bid]['label']} (ถูกถอนสิทธิ์หรือลบไปแล้ว)")
            bw[bid] = ids
    if ser and ser["conc"] * max(1, len(prepared)) > MAX_SET_PACKETS:
        raise QueueError(422, "TOO_MANY", f"พร้อมกัน × ของต่อชุด ต้องไม่เกิน {MAX_SET_PACKETS:,} ซอง")
    pick = with_default(clean_ai(ai))  # kept on the run, so its page says what it runs with (item 182)
    run_id = store.scoped_id("run", db)
    t0 = now()
    run = {"_id": run_id, "version_id": version_id, "name": v["name"], "created_at": t0,
           **({"ai": pick} if pick else {}), **({"at_once": at_once} if at_once else {}),
           "max_attempts": max_attempts or MAX_ATTEMPTS, "lease_seconds": lease_seconds or LEASE_SECONDS,
           "inputs": len(prepared),
           **({"range": rng} if rng else {}), **({"workers": wlist} if wlist else {}),
           **({"box_workers": bw} if bw else {}),
           **({"trigger": trigger} if trigger else {}), **({"group": group} if group else {}),
           **({"picked": len(picked)} if picked else {}),
           **({"member": member["_id"], "by": member.get("name") or ""} if member else {}),
           **({"admin": admin["_id"], "by": admin.get("name") or ""} if admin else {})}
    if ser and ser.get("loop"):
        # the rounds of "ทำงานไปเรื่อยๆ" (item 234): one chain (the first round's id), each round its own run started
        # from this recipe (tick_loops), so a round is what pressing ▶ again would be. targets = the stop targets
        # of the whole chain but Output (per round): what is left of them goes to each round (_round_limits)
        run["loop"] = {**loop_of, "round": loop_of["round"] + 1} if loop_of else {
            "chain": run_id, "round": 1, "started": t0, "gap": ser.get("gap"),
            "targets": {k: x for k, x in ser["targets"].items() if k != "results"},
            "recipe": {"version_id": version_id, "inputs": inputs, "max_attempts": max_attempts, "lease_seconds": lease_seconds,
                       "limits": limits, "range_": range_, "workers": workers, "take": take, "ai": ai, "box_workers": box_workers,
                       "member": member["_id"] if member else None, "admin": admin["_id"] if admin else None}}
        for k in ("next_at", "next_run", "starting", "done", "end", "error", "wait_minutes"):
            run["loop"].pop(k, None)
    taken = [0]
    stocked = [0]
    if ser:
        ser["until"] = t0 + timedelta(minutes=ser["targets"]["minutes"]) if ser["targets"].get("minutes") else None
        run.update(series=ser, counters={"results": 0, "tokens": 0},
                   set_inputs=[{"box": b, "port": p, "items": i, "data": d} for b, p, i, d in prepared])

    def txn(s):
        _refuse_off(db, s)  # switched off meanwhile: the switch and this start never both go through (store.run_starts)
        db.runs.insert_one(run, session=s)
        if inbox:
            from .factories import take_waiting
            taken[0] = take_waiting(db, s, run, compiled)
            if taken[0]:
                db.runs.update_one({"_id": run_id}, {"$set": {"from_inbox": taken[0]}}, session=s)
        if take or release is not None:
            from .stock import take as take_stock
            first = (set(rng["boxes"]) if rng.get("boxes") else rng["from"]) if take == "first" and rng else None
            short: list[dict[str, Any]] = []
            # with limits: no more than the run works on at once, the rest goes in as jobs end (_fill) or is left for
            # other machines waiting at the same boxes
            lim_n = ((1 if ser.get("pace") else  # ⏰ เว้นระยะ (item 243): one, then the wait
                      min(ser["conc"], ser["pieces"]) if ser["pieces"] is not None else ser["conc"]) if ser else None)
            if ser and first is not None and release is None:
                # a box that works so many at a time takes no more than that, the room left goes to the others (item 263)
                firsts = {first} if isinstance(first, str) else first
                stocked[0] = _take_waiting(db, s, run, compiled, firsts, lim_n,
                                           {b: _box_slots(db, s, run, compiled, b) for b in firsts},
                                           pick=picked, short=short, before=ser.get("before"))
            else:
                stocked[0] = take_stock(db, s, run, compiled, first, source=release, limit=lim_n, pick=picked, short=short,
                                        before=(ser or {}).get("before"))
            if short and not stocked[0] and not prepared and not taken[0] and not group and not wait:
                # an AND gate "จับคู่" in front: no story is whole, nothing moves (phase 7 item 113)
                raise QueueError(422, "PAIR_NOT_WHOLE", _pair_short_text(compiled, short))
            if stocked[0]:
                db.runs.update_one({"_id": run_id}, {"$set": {"taken": stocked[0], **({"released": release} if release else {})}},
                                   session=s)
                if ser:
                    _pace_after(db, s, run_id, ser, stocked[0])
            elif wait:
                pass  # nothing waits yet (or no story is whole yet): the run waits for what comes
            elif release is not None:
                raise QueueError(422, "NOTHING_KEPT", f"ไม่มีของใน {compiled['gates'][release]['label']} ให้ปล่อยออก")
            elif not prepared and not taken[0] and not group and picked:
                raise QueueError(422, "NOTHING_WAITING", "ชิ้นที่เลือกไม่ได้รออยู่แล้ว (ทำไปแล้ว หรือถูกลบ) · เปิดหน้าต่างรันใหม่แล้วเลือกอีกครั้ง")
            elif not prepared and not taken[0] and not group:
                what = (("กรุ๊ป " + rng["label"] if rng["label"]
                         else "กล่องที่ติ๊ก (" + ", ".join(compiled["boxes"][b]["label"] for b in rng["boxes"]) + ")")
                        if rng.get("boxes") else f"กล่อง {compiled['boxes'][rng['from']]['label']}")                     if take == "first" and rng else "โรงงานนี้"
                raise QueueError(422, "NOTHING_WAITING", f"ไม่มีของรอให้{what}ทำ")
        if ser:
            _fill(db, s, run_id, compiled)  # new sets (and what waits, if there is room left) up to "พร้อมกัน n"
            if wait:  # the answer says what went in, items of 📋 lists too (item 277)
                stocked[0] = (db.runs.find_one({"_id": run_id}, {"taken": 1}, session=s) or {}).get("taken", 0)
            return run_id
        with sending():
            for bid, pid, items, data in prepared:
                pkt = {"_id": new_id("pk"), "run_id": run_id, "trace": new_id("tr"), "origin": None,
                       "items": items, "data": data, "hops": {}, "created_at": now()}
                db.packets.insert_one(pkt, session=s)
                _deliver(db, s, run, compiled, pkt, bid, pid)
        return run_id

    in_txn(db, txn)
    store.wake(db)  # its timers, waits and rounds go by the Server's timer loop (phase 7 item 251)
    return {"run_id": run_id, "inputs": len(prepared), **({"sets": ser["total"]} if ser and prepared else {}),
            **({"from_inbox": taken[0]} if inbox else {}), **({"taken": stocked[0]} if take or release is not None else {})}


# --------------------------------------------------------------------------- sets (ชุด) of a run — phase 5 E
# Every packet of set k has a trace starting with "tr_s<k>_", so everything that set made (jobs, joins,
# gate holdings) is found by that prefix. A set is done when nothing of it is waiting or being worked on.

SET_TRACE = re.compile(r"^tr_s(\d+)_")


def _set_prefix(k: int) -> dict[str, Any]:
    return {"$regex": f"^tr_s{k}_"}


@sending()
def _launch_set(db: Database, s, run_id: str, compiled: dict[str, Any]) -> int | None:
    """Start the next set of a run, if it still may start one. Returns its number."""
    run = db.runs.find_one({"_id": run_id}, session=s)
    ser = run.get("series") or {}
    if run.get("held") or run.get("cancelled"):
        return None
    cond: dict[str, Any] = {"_id": run_id}
    if ser.get("total") is not None:
        cond["series.launched"] = {"$lt": ser["total"]}
    run = db.runs.find_one_and_update(cond, {"$inc": {"series.launched": 1}}, return_document=ReturnDocument.AFTER, session=s)
    if not run:
        return None
    k = run["series"]["launched"]
    for it in run.get("set_inputs") or []:
        pkt = {"_id": new_id("pk"), "run_id": run_id, "trace": f"tr_s{k}_{uuid.uuid4().hex[:16]}", "origin": None, "set": k,
               "items": it["items"], "data": it["data"], "hops": {}, "created_at": now()}
        db.packets.insert_one(pkt, session=s)
        _deliver(db, s, run, compiled, pkt, it["box"], it["port"])
    return k


def _set_busy(db: Database, s, run_id: str, k: int) -> bool:
    pre = _set_prefix(k)
    return bool(db.runs.find_one({"_id": run_id, "series.asks.set": k}, {"_id": 1}, session=s)  # its list is not out yet
                or db.jobs.find_one({"run_id": run_id, "trace": pre, "status": {"$in": ["READY", "CLAIMED", "HELD"]}}, {"_id": 1}, session=s)
                or db.join_buffers.find_one({"run_id": run_id, "trace": pre}, {"_id": 1}, session=s)
                or db.gate_held.find_one({"run_id": run_id, "traces": pre}, {"_id": 1}, session=s)
                or db.gate_held.find_one({"run_id": run_id, "trace": pre}, {"_id": 1}, session=s)
                or db.gate_timers.find_one({"run_id": run_id, "trace": pre}, {"_id": 1}, session=s))


def _series_after(db: Database, s, run_id: str, compiled: dict[str, Any], trace: str) -> None:
    """After a job of a run with limits ended (done or given up), in the same transaction: check the stop targets,
    count its set finished when nothing of it is left (the run bar's "ชุดเสร็จ"), let a box short of "ได้ผลครบ"
    take back what waits in front of it, and fill the room the job left (_fill). Done here, not later, so the run
    never looks finished between a job ending and the next piece going in."""
    run = db.runs.find_one({"_id": run_id}, session=s)
    if not run or not run.get("series"):
        return
    _check_targets(db, s, run)
    _rerun_first(db, s, run_id, compiled)  # before the set is counted: a first box going again keeps its set open
    m = SET_TRACE.match(trace or "")
    if m:
        _close_set(db, s, run_id, int(m.group(1)))
    _refill(db, s, run_id, compiled)
    _fill(db, s, run_id, compiled)


def _close_set(db: Database, s, run_id: str, k: int) -> None:
    """Count set k finished, once, when nothing of it is left."""
    # The last two jobs of a set finishing at the same moment would each still see the other one as running
    # (each transaction reads its own snapshot) and neither would close the set. Both write this one document
    # first, so the second transaction conflicts, is retried after the first commits, and then sees it done.
    db.series_locks.update_one({"_id": f"{run_id}:{k}"}, {"$inc": {"n": 1}, "$setOnInsert": {"run_id": run_id}},
                               upsert=True, session=s)
    if not _set_busy(db, s, run_id, k):
        first = db.series_done.update_one({"_id": f"{run_id}:{k}"}, {"$setOnInsert": {"run_id": run_id, "at": now()}},
                                          upsert=True, session=s).upserted_id is not None
        if first:
            db.runs.update_one({"_id": run_id}, {"$inc": {"series.finished": 1}}, session=s)


# --------------------------------------------------------------------------- "จำนวนและเป้าหยุด" — phase 7 item 190
# Owner 22 Nov 2026 (asked how 20 at once is shared when several boxes run): "กล่อง1รัน 20 เลย … พอกล่อง1มีงานออกมา 5ชิ้น
# จะกลายเป็นกล่อง 1 15 session กล่อง 2 5 session แบบนี้หรือเปล่า" · then "ให้มันเป็นไปในทางเดียวกัน ไม่ใช่ตัดผ้าแปะๆ". One
# rule for every mode: "พร้อมกัน n" = jobs of the run at once, and pieces go into the first boxes only while the run
# has fewer than n jobs waiting or being worked on, so a job that ends leaves its place to what it sent on.

def _active(db: Database, s, run_id: str, box: str | None = None) -> int:
    """Jobs of the run (of one box) waiting for a machine or being worked on."""
    return db.jobs.count_documents({"run_id": run_id, **({"box": box} if box else {}),
                                    "status": {"$in": ["READY", "CLAIMED"]}}, session=s)


def _box_room(db: Database, s, run: dict[str, Any], box: str) -> int | None:
    """How many more jobs this box may start in the run by its "Output" / "ได้ผลครบ" (None = no such limit): the
    pieces it sent on, and the jobs that may still send some, so it never starts more than it still needs (owner:
    "ทำต่อจนกว่าจะมีงานสำเร็จ 30 งาน"). A run started before phase 7 item 207 may still keep a box's "take": it is
    not read any more."""
    lim = ((run.get("series") or {}).get("boxes") or {}).get(box) or {}
    if not lim.get("good"):
        return None
    n = (run.get("box_n") or {}).get(box) or {}
    going = db.jobs.count_documents({"run_id": run["_id"], "box": box, "status": {"$in": ["READY", "CLAIMED", "HELD"]}},
                                    session=s)
    return max(0, lim["good"] - n.get("made", 0) - going)


def _box_slots(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], box: str) -> int | None:
    """How many more of what waits this box can work on now (None = no limit of its own): its "ทำพร้อมกัน" (concurrency,
    counted over every run at claim) or the run's Session of that box (at_once), less the jobs of this run waiting for it
    or being worked on there. Phase 7 item 263, owner 5 Dec 2026: ▶ 4.1ก (one at a time) + 4.1ข with Session 5 put 5 of
    4.1ก's waiting news into 4.1ก, 4 of them queued behind the one at work and counted as the run's room, so what waited
    for 4.1ข went in one at a time ("กล่อง2มันควรจะทำ 1-4 session")."""
    caps = [c for c in ((compiled["boxes"].get(box) or {}).get("concurrency"),
                        (((run.get("series") or {}).get("boxes") or {}).get(box) or {}).get("at_once")) if c]
    if not caps:
        return None
    return max(0, min(caps) - _active(db, s, run["_id"], box))


def _take_waiting(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], firsts: set[str] | None, limit: int | None,
                  slots: dict[str, int | None], **kw: Any) -> int:
    """stock.take of what waits for these boxes, up to limit: a box with slots of its own (_box_slots) takes no more
    than them and the rest of the room goes to the others (item 263) · those boxes first, each up to its slots, then the
    others together, oldest first as before. No limit, or no such box: one take, as before."""
    from .stock import take
    capped = sorted(b for b in firsts or () if slots.get(b) is not None)
    if limit is None or not capped:
        return take(db, s, run, compiled, firsts, limit=limit, **kw)
    k = 0
    for b in capped:
        if limit - k > 0 and slots[b]:
            k += take(db, s, run, compiled, {b}, limit=min(limit - k, slots[b] or 0), **kw)
    rest = (firsts or set()) - set(capped)
    if limit - k > 0 and rest:
        k += take(db, s, run, compiled, rest, limit=limit - k, **kw)
    return k


BOX_FULL = "BOX_FULL"  # a piece that came to a box at its limit: it waits in front of the box (stock.STOPPED)


def _box_full(db: Database, s, box: str, inputs: dict[str, list[str]]) -> None:
    """What came to a full box stays in front of it, as any piece that stopped there (stock.py shows it, "▶" or a
    later run takes it). A piece the run took from what waited goes back to waiting where it was."""
    ids = [pid for xs in inputs.values() for pid in xs]
    for p in db.packets.find({"_id": {"$in": ids}}, {"from_stock": 1, "route": 1}, session=s):
        if p.get("from_stock") and not p.get("route"):
            # a copy stock.take made: its original waits again, the copy is only a record
            db.packets.update_one({"_id": p["from_stock"]}, {"$pull": {"taken": box}}, session=s)
            db.packets.update_one({"_id": p["_id"]}, {"$set": {"dropped": True, "drop_reason": "BOX_FULL_BACK", "drop_node": box}},
                                  session=s)
        else:
            db.packets.update_one({"_id": p["_id"]}, {"$set": {"dropped": True, "drop_reason": BOX_FULL, "drop_node": box}},
                                  session=s)


@sending()
def _refill(db: Database, s, run_id: str, compiled: dict[str, Any]) -> int:
    """A box short of "ได้ผลครบ" (a job failed or sent nothing): what this run left waiting in front of it goes in
    again, as many as it still needs."""
    run = db.runs.find_one({"_id": run_id}, session=s)
    boxes = ((run or {}).get("series") or {}).get("boxes") or {}
    if not run or run.get("held") or run.get("cancelled") or not any(lim.get("good") for lim in boxes.values()):
        return 0
    n = 0
    for box, lim in boxes.items():
        if not lim.get("good") or box not in compiled["boxes"]:
            continue
        room = _box_room(db, s, run, box) or 0
        for p in list(db.packets.find({"run_id": run_id, "drop_reason": BOX_FULL, "drop_node": box, "taken": {"$ne": box},
                                       "deleted": {"$ne": True}}, session=s).sort("created_at", 1).limit(room)):
            db.packets.update_one({"_id": p["_id"]}, {"$addToSet": {"taken": box}}, session=s)
            port = (p.get("route") or ":>:").split(">", 1)[1].split(":", 1)[1]
            pkt = {k: p[k] for k in ("trace", "origin", "items", "data", "hops", "route") if k in p}
            pkt.update(_id=new_id("pk"), run_id=run_id, from_stock=p["_id"], created_at=now())
            db.packets.insert_one(pkt, session=s)
            _deliver_box(db, s, run, compiled, [pkt], box, port)
            n += 1
    return n


# A first box (no input port) short of "ได้ผลครบ" does its own work again (phase 7 item 197, owner 27 Nov 2026: "ถ้ามันคือ
# สถาณีแรก … มันไม่ต้องรองานอะไรเลย … หน้าที่ข้องมันคือ ทำงานของตัวเองให้ครบ3" · "กล่องแรกของโรงงานดูยังไง ให้ดูว่ามี input
# ไหม"). One more job at a time, so it reads what the one before it wrote; this many jobs in a row that sent nothing
# on (or gave up) and it stops trying, so a box that cannot make anything does not burn tokens on and on.
FIRST_EMPTY_STOP = 2


def _first_box_tried(db: Database, s, run_id: str, box: str, made: int) -> None:
    """A job of a first box with "ได้ผลครบ" ended: count the jobs in a row that sent nothing on (made 0 or gave up)."""
    db.runs.update_one({"_id": run_id}, {"$set": {f"box_n.{box}.empty": 0}} if made else {"$inc": {f"box_n.{box}.empty": 1}},
                       session=s)


def _drives(ser: dict[str, Any], spec: dict[str, Any] | None, box: str) -> bool:
    """A first box (no input port) without a "ได้ผลครบ" of its own in a run whose whole-run Output is set (phase 7
    item 209, owner 29 Nov 2026 ran group v2 of เฝ้า 1 with Session 1 · Output 5 and got 1: "มันดันได้แค่ 1 output แล้ว
    หยุดทันทีเลย"): it does its own work again, one job at a time, until the run has its Output, as item 197's box
    does until its own. A box with no way in cannot be sent more (the run window has no "ส่งซ้ำ" for it), so the
    run's Output would only ever have been a ceiling. It is not told a number (want): the run's Output is counted at
    the end, not in what this box sends."""
    return bool((ser.get("targets") or {}).get("results")) and bool(spec) and not spec["inputs"] \
        and not ((ser.get("boxes") or {}).get(box) or {}).get("good")


def _rerun_first(db: Database, s, run_id: str, compiled: dict[str, Any]) -> int:
    """The first boxes of the run short of "ได้ผลครบ" (or of the run's Output, _drives), with no job of theirs
    waiting or being worked on, start one more job each (while the run has room, "พร้อมกัน n"). Its trace is of the
    same set, so the set (ชุดเสร็จ) is done only once the box is. Returns how many jobs it started."""
    run = db.runs.find_one({"_id": run_id}, session=s)
    ser = (run or {}).get("series") or {}
    if not run or not ser or run.get("held") or run.get("cancelled") or _pace_shut(ser):
        return 0
    room = ser["conc"] - _active(db, s, run_id)
    if ser.get("pace"):
        room = min(room, 1)  # ⏰ เว้นระยะ (item 243): one job, then the wait
    n = 0
    want = (ser.get("targets") or {}).get("results")
    short = bool(want) and _results(db, s, run_id) < want
    driven = {b: {} for b, c in (run.get("box_n") or {}).items()
              if c.get("started") and _drives(ser, compiled["boxes"].get(b), b)} if short else {}
    for box, lim in [*(ser.get("boxes") or {}).items(), *driven.items()]:
        spec = compiled["boxes"].get(box)
        c = (run.get("box_n") or {}).get(box) or {}
        if room <= 0:
            break
        own = bool(lim.get("good"))
        if not (own or box in driven) or not spec or spec["inputs"] or not c.get("started") \
                or c.get("empty", 0) >= FIRST_EMPTY_STOP:
            continue
        if db.jobs.find_one({"run_id": run_id, "box": box, "status": {"$in": ["READY", "CLAIMED", "HELD"]}}, {"_id": 1}, session=s):
            continue  # one at a time
        if own and not _box_room(db, s, run, box):
            continue
        last = db.jobs.find_one({"run_id": run_id, "box": box}, {"trace": 1}, sort=[("created_at", -1)], session=s)
        m = SET_TRACE.match((last or {}).get("trace") or "")
        _new_job(db, s, run, spec, box, {}, f"tr_s{m.group(1)}_{uuid.uuid4().hex[:16]}" if m else new_id("tr"))
        room -= 1
        n += 1
    if n:
        _pace_after(db, s, run_id, ser, n)
    return n


def _fill(db: Database, s, run_id: str, compiled: dict[str, Any]) -> int:
    """Fill the room of a run with limits: what waits for its first boxes (ทำของที่คา / 📡 เฝ้ากล่อง, "รับเข้า" pieces
    in all, a box at its own limit takes none), then its new sets, while it has fewer than "พร้อมกัน n" jobs waiting
    or being worked on. Returns how many pieces / sets went in."""
    run = db.runs.find_one({"_id": run_id}, session=s)
    ser = (run or {}).get("series") or {}
    if not run or not ser or run.get("held") or run.get("cancelled"):
        return 0
    n = _rerun_first(db, s, run_id, compiled)  # "รันต่อ" too: a first box short of its "ได้ผลครบ" goes on
    room = ser["conc"] - _active(db, s, run_id)
    paced, shut = bool(ser.get("pace")), False
    if not paced and ser.get("next_in") is not None:
        db.runs.update_one({"_id": run_id}, {"$unset": {"series.next_in": ""}}, session=s)  # _fill_asks' mark: looked at now
    if paced:
        # ⏰ เว้นระยะ (item 243): nothing while the wait is not up, else one piece or set; _rerun_first drew a wait if it
        # started a job
        ser = (db.runs.find_one({"_id": run_id}, {"series": 1}, session=s) or {}).get("series") or ser
        shut = bool(n) or _pace_shut(ser)
        room = 0 if shut else min(room, 1)
    if room > 0 and ser.get("waiting") and "pieces" in ser:  # a run started before item 190 took everything at once
        left = room if ser["pieces"] is None else min(room, ser["pieces"] - run.get("taken", 0))
        rng = run.get("range") or {}
        open_: set[str] | None = None  # no range: what waits anywhere in the factory (take "all")
        cap = left
        slots: dict[str, int | None] = {}
        if rng:
            firsts = _first_boxes(rng)
            rooms = {b: _box_room(db, s, run, b) for b in firsts}
            slots = {b: _box_slots(db, s, run, compiled, b) for b in firsts}
            open_ = {b for b in firsts if rooms[b] != 0 and slots[b] != 0}
            if not any(rooms[b] is None for b in open_):
                cap = min(left, sum(rooms[b] or 0 for b in open_))
        if cap > 0 and open_ != set() and (not ser.get("wait") or _wait_machine_on(db, run)):
            k = _take_waiting(db, s, run, compiled, open_, cap, slots, pick=set(ser["pick"]) if ser.get("pick") else None,
                              before=ser.get("before"))
            if k:
                db.runs.update_one({"_id": run_id}, {"$inc": {"taken": k}}, session=s)
                n += k
                room -= k
            if ser.get("wait") and open_ and cap > k:
                # what a 📋 gate before these boxes keeps waits for them too (item 277), after the pieces already there
                k = _ask_lists(db, s, run_id, compiled, open_, 1 if paced else None)
                n += k
                room -= k
        if ser.get("wait") and ser["pieces"] is not None and run.get("taken", 0) + n >= ser["pieces"]:
            # 📡 took all it was to take: it waits for nothing more, it ends when its jobs do
            db.runs.update_one({"_id": run_id}, {"$set": {"series.wait": False}}, session=s)
    if room > 0 and (run.get("series") or {}).get("asks"):
        # 📋 lists this run brought to their gates (item 272) go out before new sets go in
        k = _fill_asks(db, s, run_id, compiled, 1 if paced else None)
        n += k
        run = db.runs.find_one({"_id": run_id}, session=s) or run
        ser = run.get("series") or ser
        room = room - k if paced else ser["conc"] - _active(db, s, run_id)
    per_set = max(1, len(run.get("set_inputs") or []))
    starts = {x["box"] for x in run.get("set_inputs") or []}
    # 📋 asks to a 🎫 gate (item 262): an ask may end at once with no job (the item handed out was a duplicate, parked),
    # so the room is counted again after each; the list running out stops the asks (memory._request_ends sets total)
    asks = bool(starts) and all(keep_gate(compiled, b) for b in starts)
    tries = 0
    while room > 0 and run.get("set_inputs") and (ser.get("total") is None or ser.get("launched", 0) < ser["total"]):
        if starts and not asks and all(_box_room(db, s, run, b) == 0 for b in starts):
            break  # every box new pieces go into is at its limit: a set would only wait in front of it
        if _launch_set(db, s, run_id, compiled) is None:
            break
        ser["launched"] = ser.get("launched", 0) + 1
        run = db.runs.find_one({"_id": run_id}, session=s) or run
        n += 1
        tries += 1
        if asks:
            if tries >= ASKS_AT_ONCE:
                break  # the rest at the next fill (a job ending, the timer): one transaction stays small
            ser = run.get("series") or ser
            room = ser["conc"] - _active(db, s, run_id)
        else:
            room -= per_set
    if paced and not shut:
        _pace_after(db, s, run_id, ser, n)
    return n


def _fill_asks(db: Database, s, run_id: str, compiled: dict[str, Any], most: int | None) -> int:
    """Hand out the 📋 lists the run brought (series.asks, ask_after_list): one item at a time, the gates by turns, while
    the run has fewer than "พร้อมกัน n" jobs (most = no more than so many now: ⏰ เว้นระยะ). A gate with no one free is
    done and leaves series.asks. A gate all of whose boxes are at their "ได้ผลครบ" is not asked. Returns how many
    items went out. The room is counted again after each: an item may end with no job (a 🛢 ถังจำ says ซ้ำ)."""
    from .memory import ask
    went = 0
    for _ in range(ASKS_AT_ONCE):
        run = db.runs.find_one({"_id": run_id}, session=s) or {}
        ser = run.get("series") or {}
        full = lambda g: all(_box_room(db, s, run, b) == 0 for b in _run_after_gate(run, compiled, g))  # noqa: B023, E731
        gate = next((a for a in ser.get("asks") or [] if not full(a["gate"])), None)
        if not gate or run.get("held") or (most is not None and went >= most) or _active(db, s, run_id) >= ser["conc"]:
            return went
        k = gate.get("set")
        # out of the list, and back at its end when an item went out: the next gate has its turn
        db.runs.update_one({"_id": run_id}, {"$pull": {"series.asks": {"gate": gate["gate"]}}}, session=s)
        if ask(db, s, run, compiled, gate["gate"], f"tr_s{k}_{uuid.uuid4().hex[:16]}" if k else new_id("tr")):
            db.runs.update_one({"_id": run_id}, {"$push": {"series.asks": gate}}, session=s)
            went += 1
        elif k:
            _close_set(db, s, run_id, k)
    # so many items and still room: the rest at the timer's next look (tick_series), so one transaction stays small
    db.runs.update_one({"_id": run_id}, {"$set": {"series.next_in": now()}}, session=s)
    return went


def _first_boxes(rng: dict[str, Any]) -> set[str]:
    """The boxes of a run's range that take what waits in front of them (take "first", 📡 เฝ้ากล่อง)."""
    return set(rng["boxes"]) if rng.get("boxes") else {rng["from"]}


def _ask_lists(db: Database, s, run_id: str, compiled: dict[str, Any], boxes: set[str], most: int | None) -> int:
    """📡 เฝ้ากล่อง hands out the 📋 lists kept before its boxes (phase 8 item 277, คุณTop 15 Dec 2026, 10.4 behind 10.2
    จองคิว: "มันก็มีงานคออยู่ … แต่มันไม่ยอมทำงาน น่าจะเป็นเพราะเกตมันไม่ใช่กล่อง"): the items are no pieces yet, so stock.take
    sees none. One item an ask (whatever the gate's own number), the gates by turns, while the run has room, its box
    has, and "หยิบ n ชิ้น" is not full (most = no more than so many now: ⏰ เว้นระยะ). Counted in `taken`, a duplicate
    turned away on the way too. Unlike _fill_asks a list that runs out is asked again at every look: the box before
    the gate brings the next one in another run. Returns how many items went out."""
    from .memory import ask, kept_list
    from .stock import _shut
    if not lists_before(compiled, boxes):
        return 0
    run = db.runs.find_one({"_id": run_id}, session=s) or {}
    # looked at first, in a few queries: a list with no one free is not walked item by item every few seconds
    gates = [g for g in lists_before(compiled, boxes, _shut(db, run.get("name") or "", compiled, s))
             if (kept_list(db, g, compiled["gates"][g]["config"]) or {}).get("free")]
    went = 0
    while gates and went < (most or ASKS_AT_ONCE):
        run = db.runs.find_one({"_id": run_id}, session=s) or {}
        ser = run.get("series") or {}
        if run.get("held") or _active(db, s, run_id) >= ser["conc"] \
                or (ser["pieces"] is not None and run.get("taken", 0) >= ser["pieces"]):
            break
        gate = gates.pop(0)
        if all(_box_room(db, s, run, b) == 0 or _box_slots(db, s, run, compiled, b) == 0
               for b in _run_after_gate(run, compiled, gate) & boxes):
            continue
        if ask(db, s, run, compiled, gate, new_id("tr"), take=1):
            db.runs.update_one({"_id": run_id}, {"$inc": {"taken": 1}}, session=s)
            went += 1
            gates.append(gate)  # the next gate has its turn
    return went


ASKS_AT_ONCE = 200  # asks to a 📋 gate in one fill at most (each is a delivery inside the same transaction)


def _pace_shut(ser: dict[str, Any]) -> bool:
    """⏰ เว้นระยะ (phase 7 item 243): the wait drawn after the last piece that went in is not up yet."""
    return bool(ser.get("pace")) and ser.get("next_in") is not None and _aware(ser["next_in"]) > now()


def _aware(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _pace_after(db: Database, s, run_id: str, ser: dict[str, Any], went: int) -> None:
    """⏰ เว้นระยะ (item 243): after a piece, a set or a first box's job went in, draw the wait before the next one
    (series.next_in: the run waits, not finished, until it is up and tick_series fills it again). Nothing went in
    once the wait is up: the wait is cleared, so a run with nothing more to take ends."""
    import random
    p = ser.get("pace")
    if not p:
        return
    if went and not (ser.get("waiting") or ser.get("wait") or ser.get("boxes") or (ser.get("targets") or {}).get("results")
                     or ser.get("total") is None or ser.get("launched", 0) < ser["total"] or ser.get("asks")):
        went = 0  # the last set went in and nothing else can come (no waiting pieces, no first box going again): no wait
    if went:
        w = random.randint(p["min"], p["max"])
        ser["next_in"] = now() + timedelta(minutes=w)
        db.runs.update_one({"_id": run_id}, {"$set": {"series.next_in": ser["next_in"], "series.pace_minutes": w}}, session=s)
    elif ser.get("next_in") is not None:
        ser.pop("next_in", None)
        db.runs.update_one({"_id": run_id}, {"$unset": {"series.next_in": "", "series.pace_minutes": ""}}, session=s)


def _results(db: Database, s, run_id: str) -> int:
    """The run's Output so far, as its whole-run target counts it: pieces that ended in it (sink: a store, the end of
    a flow) and pieces a send gate handed to another factory (sent_to, factories.arrive), which is an end of the
    range too (ends_after). Before phase 7 item 209 only the first were counted, so a run whose work leaves by
    "ส่งไปโรงงานอื่น" stayed at Output 0 (group v2 of เฝ้า 1, 29 Nov 2026). Pieces that left a run of some boxes only
    (range_end, _out_of_range, item 232) count too: they stop at the range's edge, where its work ends.

    A piece sent down several pipes is one piece of Output (phase 7 item 259, owner 4 Dec 2026 ran group "เฝ้าคู่แข่ง v2
    ryt9" with Output 10 and got 5: "เหมือนมันนับ output แบบรายกล่อง อันนี้น่าจะบัค"): box 1.4 sends each news card
    to the team's lane and to the v2 valve, two ends of one piece. The copies keep the piece's trace, origin (job and
    output port, and n: which piece of that port), so they count once. Not by trace alone: all the pieces of one job
    share its trace, so a box that sends out ten news in one job is ten. Not by data: a gate on the way may add to it
    (🛢 ถังจำ writes its verdict). A piece made before item 259 has no origin.n: its files tell it apart instead.
    A list a 🎫 จองคิว gate keeps (📋 เก็บรายชื่อไว้, item 262) ends there and counts too: the run of the box that makes
    the list has done its work once the gate has it."""
    rows = db.packets.aggregate([
        {"$match": {"run_id": run_id, "$or": [{"sink": True}, {"sent_to": {"$exists": True}}, {"range_end": True},
                                              {"list_kept": True}]}},  # a list a 📋 จองคิว gate kept (item 262)
        {"$group": {"_id": {"trace": "$trace", "origin": "$origin", "files": "$items.sha256"}}},
        {"$count": "n"}], session=s)
    return next(iter(rows), {}).get("n", 0)


def _ends(targets: dict[str, Any]) -> bool:
    """The run has a stop target, any of them. Until phase 7 item 239 "งานพังครบ n" (failed, item 233) did not count,
    being a stop that may never come; the owner (1 Dec 2026, ส่งซ้ำ with งานพังครบ 1 only: "มันแจ้งเตือนตัวแดงว่าฉัน
    ไม่ได้ติ๊ก" · and "ถ้ากล่อง 1.5 พักงาน มีของเข้าไป 1ชิ้น จะหยุดรันทันที") runs on and on until one comes, as
    "ทำงานไปเรื่อยๆ" (item 234) does until stopped by hand; the run window says so. None at all is still refused."""
    return any(targets.values())


def _stored(db: Database, s, run_ids: list[str], gate: str) -> int:
    """Pieces of these runs that came into the 📥 store `gate` (gates.py keeps them at "<gate>:out", as its "เก็บเข้า n
    ชิ้น" counts them), for "มีของเข้ากล่องเก็บของครบ n ชิ้น" (phase 7 item 239)."""
    return db.packets.count_documents({"run_id": {"$in": run_ids}, "sink": True, "sink_port": f"{gate}:out"}, session=s)


def _failed(db: Database, s, run_id: str) -> int:
    """Jobs of the run that gave up for good (all their tries, or the machine gone on the last: DEAD), as "หยุดเมื่อ
    งานพังครบ n" counts them (phase 7 item 233, owner 30 Nov 2026: ""หยุดรันเมื่อมีงานพัง" ใส่จำนวน เช่น พัง 10 จะ
    หยุดรัน"). A try that failed and is tried again is not one; nor is a piece sent round a pipe past "วนได้ n รอบ"."""
    return db.jobs.count_documents({"run_id": run_id, "status": {"$in": ["FAILED", "DEAD"]}}, session=s)


def _check_targets(db: Database, s, run: dict[str, Any]) -> None:
    if run.get("held") or run.get("cancelled"):
        return
    ser, c = run["series"], run.get("counters") or {}
    t = ser.get("targets") or {}
    why = kind = None
    # results are counted where they are (a gate can also end a flow), tokens are added up on each finished job
    if t.get("results") and _results(db, s, run["_id"]) >= t["results"]:
        why, kind = f"Output ครบ {t['results']:,} ชิ้น", "results"
    elif t.get("store") and _stored(db, s, [run["_id"]], t["store"]["gate"]) >= t["store"]["n"]:
        why, kind = f"ของเข้า {t['store']['label']} ครบ {t['store']['n']:,} ชิ้น", "store"
    elif t.get("failed") and _failed(db, s, run["_id"]) >= t["failed"]:
        why, kind = f"งานพังครบ {t['failed']:,} งาน", "failed"
    elif t.get("tokens") and c.get("tokens", 0) >= t["tokens"]:
        why, kind = f"ใช้ token ครบ {t['tokens']:,}", "tokens"
    elif ser.get("until") and now() >= ser["until"]:
        why, kind = f"ครบเวลา {t.get('minutes')} นาที", "minutes"
    if why:
        hold_run(db, s, run["_id"], why, ser.get("how") or "finish", kind)


def _pair_short_text(compiled: dict[str, Any], short: list[dict[str, Any]]) -> str:
    """Why "▶" after an AND gate took nothing (phase 7 item 113 "จับคู่", item 249 "ครบทุกชิ้น" too): which leg each
    story still misses, or that both pieces of the story have to be picked. Everything stays where it waits."""
    from .stock import _legs_text
    by: dict[tuple[str, tuple[str, ...], bool], int] = {}
    for x in short:
        k = (x["gate"], tuple(x["missing"]), bool(x.get("pick")))
        by[k] = by.get(k, 0) + 1
    parts = []
    for (gid, missing, pick), n in sorted(by.items(), key=lambda kv: -kv[1])[:4]:
        label = compiled["gates"][gid].get("label") or gid
        legs = _legs_text(compiled, gid, list(missing))
        if pick:
            parts.append(f"{label}: {n:,} เรื่องเลือกไว้ไม่ครบคู่ ต้องเลือกชิ้นขา {legs} ของเรื่องเดียวกันด้วย")
        else:
            parts.append(f"{label}: {n:,} เรื่องยังขาดขา {legs}")
    return "ของหน้าเกต AND ยังไม่ครบทุกขา จึงยังไม่เริ่มรัน · " + " · ".join(parts) + " · ทุกชิ้นยังอยู่ที่เดิม"


def hold_run(db: Database, s, run_id: str, why: str, how: str, kind: str | None = None) -> dict[str, Any]:
    """Stop a run without losing anything: jobs not started yet are held (HELD), not cancelled, so
    "รันต่อ" can pick them up again. how = "now" also takes back the jobs being worked on (the machine's
    late result is refused because its lease is gone; the job is done again from the start)."""
    # "หยุดทันที" after "หยุดรับงานใหม่" still takes back the jobs being worked on (10 Nov 2026: a member pressed
    # it on a run already stopping and the job went on to the end; the button stayed red)
    cond: dict[str, Any] = {"_id": run_id, "held": {"$ne": True}}
    if how == "now":
        cond = {"_id": run_id, "$or": [{"held": {"$ne": True}}, {"stop.how": {"$ne": "now"}}]}
    # kind = the stop target reached (results / failed / tokens / minutes); none = by hand. "ทำงานไปเรื่อยๆ" (item 234)
    # goes on to its next round only after "results" (a round's Output)
    r = db.runs.update_one(cond, {"$set": {"held": True, "stop": {"why": why, "how": how, "at": now(),
                                                                  **({"kind": kind} if kind else {})}}}, session=s)
    if not r.modified_count:
        return {"run_id": run_id, "held": 0, "taken_back": 0}
    held = db.jobs.update_many({"run_id": run_id, "status": "READY"}, {"$set": {"status": "HELD", "updated_at": now()}},
                               session=s).modified_count
    taken = 0
    if how == "now":
        for job in list(db.jobs.find({"run_id": run_id, "status": "CLAIMED"}, session=s)):
            db.jobs.update_one({"_id": job["_id"]}, {
                "$set": {"status": "HELD", "lease": None, "updated_at": now()},
                "$push": {"history": {"$each": [{"at": now(), "worker": (job.get("lease") or {}).get("worker"), "event": "stopped"}],
                                      "$slice": -20}}}, session=s)
            _release_counter(db, s, job)
            taken += 1
    return {"run_id": run_id, "held": held, "taken_back": taken}


def stop_run(db: Database, run_id: str, how: str) -> dict[str, Any]:
    """"หยุดรับงานใหม่" (finish) / "หยุดทันที" (now) from the run bar. Any other how is refused, never taken as one
    of the two (phase 7 item 124)."""
    if how not in ("finish", "now"):
        raise QueueError(422, "BAD_REQUEST", "วิธีหยุดต้องเป็น finish หรือ now")
    db = on_run(db, run_id)
    run = db.runs.find_one({"_id": run_id}, {"_id": 1, "loop.chain": 1})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    # "ทำงานไปเรื่อยๆ" (item 234): stop on any round of it stops the chain, the round going now (or waited for)
    run_id = _end_loop(db, run, "คุณสั่งหยุด")
    return in_txn(db, lambda s: hold_run(db, s, run_id, "คุณสั่งหยุด", "now" if how == "now" else "finish"))


def resume_run(db: Database, run_id: str) -> dict[str, Any]:
    """"รันต่อจนของที่ค้างหมด": held jobs go back to the queue; no new sets start and the stop targets are off."""
    db = on_run(db, run_id)
    _refuse_off(db)

    def txn(s):
        _refuse_off(db, s)
        run = db.runs.find_one({"_id": run_id}, session=s)
        if not run:
            raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
        ser = run.get("series") or {}
        # a run that waited (phase 7 item 172) only finishes what it holds now: it waits for nothing more, and asks no
        # more of the lists it brought (item 272): what is free stays on the gate's list for the next run
        db.runs.update_one({"_id": run_id}, {"$set": {"held": False, "resumed_at": now(),
                                                      **({"series.total": ser.get("launched", 0), "series.targets": {},
                                                          "series.pieces": run.get("taken", 0),
                                                          "series.until": None, "series.wait": False, "series.asks": []} if ser else {})},
                                             "$unset": {"stop": ""}}, session=s)
        store.mark_busy(db)
        return db.jobs.update_many({"run_id": run_id, "status": "HELD"},
                                   {"$set": {"status": "READY", "updated_at": now(), "not_before": now()}}, session=s).modified_count
    return {"run_id": run_id, "resumed_jobs": in_txn(db, txn)}


# --------------------------------------------------------------------------- "ทำงานไปเรื่อยๆ" — phase 7 item 234
# Owner 30 Nov 2026 (group "1 · เฝ้าคู่แข่ง v2 ryt9" of เฝ้า 1, Session 1 · Output 1): "อยากให้มีเพิ่มอีกอันคือ "ทำงาน
# ไปเรื่อยๆจนกว่าผู้ใช้จะกดหยุดเอง" … ส่วนตั้งเวลารัน ก็ให้ตั้งได้นั่นละ กับตั้งสุ่มได้" (each wait 7–15 minutes). A
# round is a run of its own, started from the first round's recipe as ▶ would start it again, so what one leaves
# waits for the next as it would for a person. It goes on after a round that ended (its work done, or its Output
# reached); a stop by hand, a cancel, or any other target of the chain (tokens / time / งานพังครบ, counted over all
# rounds) ends it. The Server does it (tick_loops in its timer loop): no page has to stay open.

LOOP_RETRY_MINUTES = 1  # a round that could not start (nothing waits, a machine gone) is tried again after this
LOOP_START_STALE = timedelta(minutes=5)  # a start marked but never finished (the Server stopped in between)


def _end_loop(db: Database, run: dict[str, Any], why: str) -> str:
    """Stop / cancel pressed on a round of a chain: the chain ends there (no next round). Returns the run to act on:
    the chain's last round (a page may still show an earlier one), or run itself when it is no round."""
    lp = run.get("loop")
    if not lp:
        return run["_id"]
    last = db.runs.find_one({"loop.chain": lp["chain"]}, {"_id": 1}, sort=[("loop.round", -1)]) or run
    db.runs.update_many({"loop.chain": lp["chain"], "loop.done": {"$ne": True}}, {"$set": {"loop.done": True, "loop.end": why}})
    return last["_id"]


def _loop_going(run: dict[str, Any]) -> bool:
    """The chain goes on after this round: it is its last, not ended, and the round was not stopped by hand or by a
    target of the whole chain (a round's Output, "results", is the one stop it goes on after)."""
    lp = run.get("loop") or {}
    return bool(lp) and not lp.get("done") and not lp.get("next_run") and not run.get("cancelled") \
        and (not run.get("held") or (run.get("stop") or {}).get("kind") == "results")


def _round_limits(db: Database, run: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """The next round's limits: the recipe's, with what is left of the chain's tokens / time / งานพังครบ. None and why
    when one of them is used up."""
    import copy
    import math
    lp = run["loop"]
    lim = copy.deepcopy(lp["recipe"]["limits"])
    t, stop = lp.get("targets") or {}, dict(lim.get("stop") or {})
    rounds = list(db.runs.find({"loop.chain": lp["chain"]}, {"counters.tokens": 1}))
    if t.get("tokens"):
        left = t["tokens"] - sum((r.get("counters") or {}).get("tokens", 0) for r in rounds)
        if left <= 0:
            return None, f"ใช้ token ครบ {t['tokens']:,} (รวมทุกรอบ)"
        stop["tokens"] = left
    if t.get("failed"):
        left = t["failed"] - db.jobs.count_documents({"run_id": {"$in": [r["_id"] for r in rounds]},
                                                     "status": {"$in": ["FAILED", "DEAD"]}})
        if left <= 0:
            return None, f"งานพังครบ {t['failed']:,} งาน (รวมทุกรอบ)"
        stop["failed"] = left
    if t.get("store"):  # item 239: pieces into the store, all rounds together
        left = t["store"]["n"] - _stored(db, None, [r["_id"] for r in rounds], t["store"]["gate"])
        if left <= 0:
            return None, f"ของเข้า {t['store']['label']} ครบ {t['store']['n']:,} ชิ้น (รวมทุกรอบ)"
        stop["store"] = {"gate": t["store"]["gate"], "n": left}
    if t.get("minutes"):
        left = t["minutes"] - (now() - lp["started"]).total_seconds() / 60
        if left <= 0:
            return None, f"ครบเวลา {t['minutes']:,} นาที (นับจากรอบแรก)"
        stop["minutes"] = max(1, math.ceil(left))
    return {**lim, "stop": stop}, None


def _round_over(db: Database, f: Database, run: dict[str, Any]) -> bool:
    """The round has nothing left to do: finished, or held (its Output reached) with no job still being worked on."""
    if run.get("held"):
        return not f.jobs.find_one({"run_id": run["_id"], "status": "CLAIMED"}, {"_id": 1})
    return _light_state(db, run["_id"]) == "finished"


def tick_loops(db: Database, factories: list[store.FactoryDB]) -> int:
    """The chains of "ทำงานไปเรื่อยๆ" whose last round is over: draw the wait (gap), and when it is up, start the next
    round. Called by the Server's timer loop with the factories it looks at (store.to_tick). Returns how many rounds
    it started."""
    import random
    started = 0
    for f in factories:
        for run in list(f.runs.find({"loop": {"$exists": True}, "loop.done": {"$ne": True},
                                     "loop.next_run": {"$exists": False}}).limit(200)):
            lp = run["loop"]
            if not _loop_going(run):
                stop = run.get("stop") or {}
                f.runs.update_one({"_id": run["_id"]}, {"$set": {
                    "loop.done": True, "loop.end": "ยกเลิกรอบแล้ว" if run.get("cancelled") else stop.get("why") or "หยุดแล้ว"}})
                continue
            if not _round_over(db, f, run):
                continue
            t = now()
            if not lp.get("next_at"):
                g = lp.get("gap")
                wait = random.randint(g["min"], g["max"]) if g else 0
                lp["next_at"] = t + timedelta(minutes=wait)
                f.runs.update_one({"_id": run["_id"], "loop.next_at": {"$exists": False}},
                                  {"$set": {"loop.next_at": lp["next_at"], "loop.wait_minutes": wait}})
            if lp["next_at"] > t:
                continue
            claim = f.runs.find_one_and_update(
                {"_id": run["_id"], "loop.done": {"$ne": True}, "loop.next_run": {"$exists": False},
                 "$or": [{"loop.starting": {"$exists": False}}, {"loop.starting": {"$lt": t - LOOP_START_STALE}}]},
                {"$set": {"loop.starting": t}}, return_document=ReturnDocument.AFTER)
            if not claim:
                continue
            lim, spent = _round_limits(f, claim)
            if spent:
                f.runs.update_one({"_id": run["_id"]}, {"$set": {"loop.done": True, "loop.end": spent},
                                                        "$unset": {"loop.starting": ""}})
                continue
            rec = claim["loop"]["recipe"]
            member = db.members.find_one({"_id": rec["member"]}) if rec.get("member") else None
            admin = db.members.find_one({"_id": rec["admin"]}) if rec.get("admin") else None
            if (rec.get("member") and not member) or (rec.get("admin") and not admin):
                f.runs.update_one({"_id": run["_id"]}, {"$set": {"loop.done": True, "loop.end": "ไม่พบสมาชิกที่เริ่มรอบนี้แล้ว"},
                                                        "$unset": {"loop.starting": ""}})
                continue
            try:
                r = start_run(db, rec["version_id"], rec["inputs"], max_attempts=rec.get("max_attempts"),
                              lease_seconds=rec.get("lease_seconds"), limits=lim, range_=rec.get("range_"),
                              workers=rec.get("workers"), take=rec.get("take"), ai=rec.get("ai"),
                              box_workers=rec.get("box_workers"), member=member, admin=admin, loop_of=claim["loop"])
            except QueueError as e:
                if e.code == "CLAUDE_LOCKED":
                    # 🔒 a chain started with Claude before the lock (item 248): it never may again, so it ends, said why
                    f.runs.update_one({"_id": run["_id"]}, {"$set": {"loop.done": True, "loop.end": e.message},
                                                            "$unset": {"loop.starting": ""}})
                    continue
                # nothing waits for the boxes yet, a machine is gone …: tried again later, said on the run bar
                f.runs.update_one({"_id": run["_id"]}, {"$set": {"loop.error": e.message,
                                                                 "loop.next_at": t + timedelta(minutes=LOOP_RETRY_MINUTES)},
                                                        "$unset": {"loop.starting": ""}})
                continue
            f.runs.update_one({"_id": run["_id"]}, {"$set": {"loop.next_run": r["run_id"]},
                                                    "$unset": {"loop.starting": "", "loop.error": ""}})
            started += 1
    return started


def tick_series(db: Database, factories: list[store.FactoryDB]) -> int:
    """The time target ("หยุดเมื่อเวลาผ่านไป n นาที"), checked by the server's timer loop in the factories it looks at
    (store.to_tick), and the runs whose ⏰ เว้นระยะ (item 243) is up: the next piece goes in."""
    n = 0
    for f in factories:
        for run in list(f.runs.find({"series.next_in": {"$lte": now()}, "held": {"$ne": True}, "cancelled": {"$ne": True}},
                                    {"_id": 1, "version_id": 1}).limit(100)):
            in_txn(f, lambda s, rid=run["_id"], vid=run["version_id"], f=f: _fill(f, s, rid, _version(f, vid, s)["compiled"]))
            n += 1
        for run in f.runs.find({"series.until": {"$lte": now()}, "held": {"$ne": True}, "cancelled": {"$ne": True}}, {"_id": 1}).limit(100):
            def txn(s, rid=run["_id"], f=f):
                cur = f.runs.find_one({"_id": rid}, session=s)
                if cur and cur.get("series"):
                    _check_targets(f, s, cur)
            in_txn(f, txn)
            n += 1
    return n


# --------------------------------------------------------------------------- runs that wait — phase 7 item 172
# Owner 19 Nov 2026: "ฉันสามารถใช้ pc/mac 10-20เครื่องช่วยกันรันงานได้ ไม่ว่าจะช่วยกันรันคนละกล่อง หรือช่วยกันรันกล่องเดียวกัน" ·
# "pc1 รันกล่อง 1 2 3 รัน 60นาที … pc2 ตั้งให้รันกล่อง 4 5 6 เป็นเวลา 60นาที มันก็จะรัน 4 5 6 "รอ" ได้ … ถ้า pc1 งานไหลมาถึง 3
# และ3ส่งoutputออกไปปุ๊บ 4เห็น 4 จะหยิบไปทำ". A run started with wait (series.wait) takes, every few seconds and right
# after any job of its factory ends, what waits for its boxes: no more than it has room for ("รับพร้อมกัน n งาน"), so
# several machines waiting at the same box share what comes; and only while a machine that takes its jobs is on, so
# nothing is taken into a run that cannot work on it. A stop target ends the waiting (hold_run).

WAIT_ONLINE_SECONDS = 20  # a machine seen this recently is on (as list_workers counts it)


def _wait_machine_on(db: Database, run: dict[str, Any]) -> bool:
    """A machine that takes this run's jobs is on and not paused: the member's own for a member's run, else the
    owner's (the run's machines, or the ones its boxes were sent to, when it names them)."""
    q_: dict[str, Any] = {"last_seen": {"$gte": now() - timedelta(seconds=WAIT_ONLINE_SECONDS)}, "paused": {"$ne": True},
                          "revoked": {"$ne": True}, "approved": True}
    named = sorted({*(run.get("workers") or []), *(w for ws in (run.get("box_workers") or {}).values() for w in ws)})
    if run.get("member"):
        q_["member"] = run["member"]
    elif named:
        q_["_id"] = {"$in": named}
    else:
        q_["member"] = None
    return db.workers.find_one(q_, {"_id": 1}) is not None


def _feed(db: store.FactoryDB, s, run_id: str) -> int:
    """One run that waits: what waits for its boxes goes into it, as much as it has room for. Returns how many."""
    # written first, so two feeds of the same run (the timer and a job ending) take turns, and the second counts the
    # jobs the first made (a transaction conflict, tried again)
    run = db.runs.find_one_and_update({"_id": run_id}, {"$set": {"series.fed_at": now()}}, session=s,
                                      return_document=ReturnDocument.AFTER)
    ser = (run or {}).get("series") or {}
    if not run or not ser.get("wait") or run.get("held") or run.get("cancelled"):
        return 0
    _check_targets(db, s, run)  # a target reached while nothing came (the time): stop here, take nothing more
    # the same filling as after a job of the run ends (phase 7 item 190): no more than its room, a full box takes none
    return _fill(db, s, run_id, _version(db, run["version_id"], s)["compiled"])


def feed_waiting(db: Database, factories: list[store.FactoryDB]) -> int:
    """Every run that waits, of these factories: what came to its boxes goes into it. Called by the Server's timer
    loop (the factories it looks at, store.to_tick), and after a job ends (complete / fail: its factory), so a piece
    another machine just finished goes on at once."""
    n = 0
    for f in factories:
        for run in list(f.runs.find({"series.wait": True, "held": {"$ne": True}, "cancelled": {"$ne": True}},
                                    {"_id": 1}).sort("created_at", 1).limit(200)):
            n += in_txn(f, lambda s, rid=run["_id"], f=f: _feed(f, s, rid))
    return n


def _feed_after(db: store.FactoryDB) -> None:
    """After a job of this factory ended: feed its runs that wait. The job's result is already kept; a feed that
    fails here is done again by the timer loop a few seconds later."""
    # the timer loop looks at it again (phase 7 item 251): a round of "ทำงานไปเรื่อยๆ" may be over, a ⏰ เว้นระยะ
    # or a gate's timer may have begun
    store.wake(db)
    try:
        feed_waiting(db, [db])
    except Exception as e:  # noqa: BLE001 - the worker's call must not fail for it; said in the Server's log
        print(f"[anvil] runs that wait (after a job): {e!r}", flush=True)


# --------------------------------------------------------------------------- ⏰ / ⏸ the timer loop's factories — item 251
# Owner 2 Dec 2026: "ทำไมไม่เดินดูเฉพาะโรงงานที่มีคนกำลังสั่งรัน" · "ปุ่มปิดเปิดโรงงานก็ยังต้องมีอยู่ บางโรงงานไม่ได้ใช้เลย
# แค่เก็บไว้ดูเฉยๆ จะเชคทำไมอะ". The timer loop looks only at the factories store.to_tick gives (awake ones); after
# the look, settle puts to sleep each one with nothing left that needs the loop. A factory ⏸ switched off is not
# looked at, its jobs are not taken and no run of it starts; it is switched off only with no job in a machine's hands.

def _needs_timer(f: store.FactoryDB) -> bool:
    """Something of this factory waits for the timer loop: a gate's timer (delay / timeout), a run with a time
    target, a ⏰ เว้นระยะ or 📡 เฝ้ากล่อง, a chain of "ทำงานไปเรื่อยๆ" not ended. Jobs taken by machines are the
    busy factories' (reap_expired), not this."""
    if f.gate_timers.find_one({}, {"_id": 1}):
        return True
    going = {"held": {"$ne": True}, "cancelled": {"$ne": True}}
    if f.runs.find_one({**going, "$or": [{"series.next_in": {"$ne": None}}, {"series.until": {"$ne": None}},
                                         {"series.wait": True}]}, {"_id": 1}):
        return True
    if f.runs.find_one({"loop": {"$exists": True}, "loop.done": {"$ne": True}, "loop.next_run": {"$exists": False}},
                       {"_id": 1}) is not None:
        return True
    from .cabinet import needs_timer
    return needs_timer(f)  # 🗂 ตู้เอกสาร (item 256): news waiting to be sent when the other factory has room


def settle(factories: list[store.FactoryDB], since: float) -> int:
    """After the timer loop looked at these factories (store.to_tick, its look began at since): each with nothing
    left for the loop sleeps, the others stay awake. Returns how many sleep."""
    asleep = 0
    for f in factories:
        if _needs_timer(f):
            store.keep_awake(f)
        else:
            store.sleep_if_done(f, since)
            asleep += 1
    return asleep


def _refuse_off(db: Database, s=None) -> None:
    """No run of a factory ⏸ switched off starts or goes on. In a transaction (s) it is the registry's own word,
    written there too (store.run_starts), so a switch at the same moment makes one of the two try again."""
    if store.run_starts(db, s) if s is not None else store.is_off(db):
        raise QueueError(409, "FACTORY_OFF", f"โรงงาน {db.flow} ปิดอยู่ (⏸) · กดเปิดโรงงานก่อน แล้วค่อยรัน")


def in_hand(f: store.FactoryDB) -> list[str]:
    """The runs of this factory with a job in a machine's hands now (CLAIMED): the only thing that keeps ⏸ off
    from going through. Everything else of a run waits while the factory is off and goes on when it is on again:
    a job waiting for a machine, a gate holding a piece or counting down, a ⏰ เว้นระยะ, a chain of "ทำงานไปเรื่อยๆ"."""
    return sorted(f.jobs.distinct("run_id", {"status": "CLAIMED"}))


def switch_factory(db: Database, name: str, on: bool, by: str) -> dict[str, Any]:
    """⏸ / ▶ เปิดปิดโรงงาน (phase 7 item 251). Off: refused while a machine works on a job of it (wait for it, or stop
    the run). Switched off it waits as it is: its runs keep what they hold, their waiting jobs are not taken, what
    other factories send waits in its inboxes; switched on, it all goes on (owner 2 Dec 2026, after old runs of
    members' machines that never took their jobs kept ลูปเทสนักเขียน from being switched off: "ฉันกดไม่ได้ เพราะมันไม่มีโชว
    ปุ่มหยุดมันโชวเครื่องใครเครื่องมัน")."""
    f = store.for_flow(db, name)
    if on:
        store.set_off(f, False, by)
        return {"name": name, "on": True}

    def refuse(runs: list[str]) -> None:
        n = f.jobs.count_documents({"status": "CLAIMED"})
        raise QueueError(409, "RUNS_GOING", f"โรงงาน {name} มีเครื่องกำลังทำงานอยู่ {n} งาน · รอให้เสร็จ หรือหยุดรอบก่อน แล้วค่อยปิดโรงงาน",
                         {"runs": runs[:20]})

    if runs := in_hand(f):
        refuse(runs)
    store.set_off(f, True, by)
    # a machine that took a job between the look and the switch (its claim read the factories just before): on again
    if runs := in_hand(f):
        store.set_off(f, False, by)
        refuse(runs)
    return {"name": name, "on": False}


def _check_items(db: Database, items: list[dict[str, Any]]) -> None:
    """Every file these refs name is stored (and marked used now: the piece that names them is written next)."""
    from . import blobs
    for it in items:
        h = it.get("sha256")
        if not isinstance(h, str) or len(h) != 64:
            raise QueueError(422, "BAD_ITEM", "ไฟล์ในซองต้องอ้างด้วย sha256")
    stored = blobs.have(db, [it["sha256"] for it in items])
    for it in items:
        if it["sha256"] not in stored:
            raise QueueError(422, "BLOB_MISSING", f"ยังไม่ได้อัปโหลดไฟล์ {it.get('name') or it['sha256']}")


# --------------------------------------------------------------------------- delivery / routing

def _out_of_range(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], pkts: list[dict[str, Any]],
                  node: str) -> bool:
    """"รันตั้งแต่กล่อง…ถึงกล่อง…": a packet flowing to a box or gate outside the range is not worked on.

    It left the range, so it is Output of the run (range_end, _results), unless it left by its box's ⚠ ทางงานพัง (phase
    7 item 232, owner 30 Nov 2026 ran group "1 · นักเจาะข่าว 11 หมวด" of เฝ้า 3 with Output 1: "มันพยายามจะรัน
    กล่องละ 1 output"): a group's work leaves it this way, the range has no "to" box whose sends are results, and
    before this the run stayed at Output 0, taking the next waiting piece, and the next, box after box."""
    rng = run.get("range")
    if not rng or node in rng["allowed"]:
        return False
    for end in (True, False):
        ids = [p["_id"] for p in pkts if end != _by_fail_way(compiled, p)]
        if ids:
            db.packets.update_many({"_id": {"$in": ids}}, {"$set": {"dropped": True, "drop_reason": "OUT_OF_RANGE",
                                                                    "drop_node": node, **({"range_end": True} if end else {})}},
                                   session=s)
    return True


def _by_fail_way(compiled: dict[str, Any], pkt: dict[str, Any]) -> bool:
    """The piece left its box by that box's ⚠ ทางงานพัง (on_fail): a job that gave up, a round past "วนได้ n รอบ", or
    the box's own "พักงาน" when that is the same output. Not a piece the run made (as "ได้ผลครบ" counts, item 190)."""
    o = pkt.get("origin") or {}
    fail = (compiled["boxes"].get(o.get("box")) or {}).get("on_fail")
    return bool(fail) and o.get("port") == fail


def _deliver(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], pkt: dict[str, Any], node: str, port: str) -> None:
    """A packet arrived at node:port — a box (create a job) or a gate (let the gate decide). port "" = a first box
    with no input ports was started: one job with nothing in it (the packet only carries the set's trace)."""
    if _out_of_range(db, s, run, compiled, [pkt], node):
        return
    if port == "" and node in compiled["boxes"]:
        _new_job(db, s, run, compiled["boxes"][node], node, {}, pkt["trace"])
        return
    if node in compiled.get("gates", {}):
        from .gates import gate_receive
        gate_receive(db, s, run, compiled, node, port, pkt)
        return
    _deliver_box(db, s, run, compiled, [pkt], node, port)


def _deliver_box(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], pkts: list[dict[str, Any]],
                 box: str, port: str) -> None:
    """One job for these packets (several when a gate released a batch), or wait for the box's own join."""
    if _out_of_range(db, s, run, compiled, pkts, box):
        return
    spec = compiled["boxes"][box]
    if len(pkts) > 1 or spec.get("trigger", "each") != "join":
        _new_job(db, s, run, spec, box, {port: [p["_id"] for p in pkts]}, pkts[0]["trace"])
        return
    pkt = pkts[0]
    key = f"{run['_id']}:{box}:{pkt['trace']}"
    buf = db.join_buffers.find_one_and_update(
        {"_id": key}, {"$push": {f"ports.{port}": pkt["_id"]},
                       "$setOnInsert": {"run_id": run["_id"], "box": box, "trace": pkt["trace"], "created_at": now()}},
        upsert=True, return_document=ReturnDocument.AFTER, session=s)
    required = [p["id"] for p in spec["inputs"] if p.get("required", True)] or [p["id"] for p in spec["inputs"]]
    ports = buf.get("ports", {})
    if not all(ports.get(p) for p in required):
        return
    take = {p: [ids[0]] for p, ids in ports.items() if ids}
    rest = {f"ports.{p}": ids[1:] for p, ids in ports.items() if ids}
    if all(not ids[1:] for ids in ports.values()):
        db.join_buffers.delete_one({"_id": key}, session=s)
    else:
        db.join_buffers.update_one({"_id": key}, {"$set": rest}, session=s)
    _new_job(db, s, run, spec, box, take, pkt["trace"])


_made = threading.local()


def _job_time() -> datetime:
    """A new job's time, later than the job this thread made before it. Jobs are claimed oldest first, and the
    database keeps milliseconds, so jobs made in one go (a run taking what waits, in the order set in "⏳ รอทำ",
    phase 7 item 104) are worked on in the order they were made, not at random among the same millisecond."""
    t = now()
    t = t.replace(microsecond=t.microsecond // 1000 * 1000)
    last = getattr(_made, "t", None)
    if last is not None and t <= last:
        t = last + timedelta(milliseconds=1)
    _made.t = t
    return t


def _new_job(db: Database, s, run: dict[str, Any], spec: dict[str, Any], box: str,
             inputs: dict[str, list[str]], trace: str) -> None:
    if run.get("cancelled"):
        return  # a cancelled run lets running jobs finish but starts nothing new
    t = _job_time()
    # a stopped (held) run keeps new work aside, not lost: "รันต่อ" picks it up
    cur = db.runs.find_one({"_id": run["_id"]}, {"held": 1, "series.boxes": 1, "series.targets": 1, "box_n": 1}, session=s) \
        if run.get("series") or run.get("held") else None
    held = bool((cur or {}).get("held"))
    lim = (((cur or {}).get("series") or {}).get("boxes") or {}).get(box) or {}
    want = None
    if lim.get("good"):
        # "ได้ผลครบ" of the box (phase 7 item 190): a full box takes no more, what came waits in front
        room = _box_room(db, s, {**cur, "_id": run["_id"]}, box)
        if not held and room == 0:
            _box_full(db, s, box, inputs)
            return
        db.runs.update_one({"_id": run["_id"]}, {"$inc": {f"box_n.{box}.started": 1}}, session=s)
        if lim.get("good") and not spec["inputs"] and room:
            want = room  # a first box is told how many pieces the run still needs from it (item 197)
    elif cur and _drives(cur.get("series") or {}, spec, box):
        # a first box the run's Output keeps going (item 209): _rerun_first starts the next only after one started
        db.runs.update_one({"_id": run["_id"]}, {"$inc": {f"box_n.{box}.started": 1}}, session=s)
    store.mark_busy(db)
    db.jobs.insert_one({
        "_id": store.scoped_id("job", db), "run_id": run["_id"], "version_id": run["version_id"], "box": box,
        "inputs": inputs, "trace": trace, "status": "HELD" if held else "READY", "attempt": 0,
        # every piece it got in one list, indexed: 🌳 Family tree walks down from a piece to the jobs that took it (item 270)
        "took": [pid for ids in inputs.values() for pid in ids],
        # the machines this box was sent to (กล่องไหนรันเครื่องไหน), else the run's
        **({"workers": (run.get("box_workers") or {}).get(box) or run["workers"]} if (run.get("box_workers") or {}).get(box) or run.get("workers") else {}),
        # a team member's run: only that member's machine takes it (claim), never the owner's (phase 7 item 5)
        **({"member": run["member"]} if run.get("member") else {}),
        "max_attempts": run.get("max_attempts", MAX_ATTEMPTS), "lease_seconds": run.get("lease_seconds", LEASE_SECONDS),
        "requires": _needs(spec, box_ai(spec, run)), "concurrency": spec.get("concurrency"),
        **({"box_counter": f"box:{box}"} if spec.get("concurrency") else {}),  # one count per box, every run (item 260)
        **({"ai_lock": spec["ai_lock"]} if spec.get("ai_lock") else {}),  # 🔒 the box's model, not the run's (item 260)
        # 📋 รวมโจทย์ (phase 7 item 250): the Server does it (chatbox.combine_due, from gates.tick), no machine takes it
        **({"by_server": True} if (spec.get("executor") or {}).get("type") == "combine" else {}),
        **({"run_cap": run["at_once"]} if run.get("at_once") else {}),
        **({"box_cap": lim["at_once"]} if lim.get("at_once") else {}),  # "พร้อมกันไม่เกิน" of the box (item 190)
        **({"want": want} if want else {}),
        "not_before": t, "created_at": t, "updated_at": t, "lease": None, "history": [],
    }, session=s)


def open_routes(db: Database, s, run: dict[str, Any], compiled: dict[str, Any],
                routes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The pipes a piece can take now: not the ones into a closed valve. Owner 11 Nov 2026: "วาว์ลอะ ควรมีพฤติกรรมที่ว่า
    ถ้าปิด ของจะไม่ไหลมาเส้นนี้เลย" · "วาว์ล จะไม่มีของมากองอีก": a closed valve is a pipe taken off for now, nothing
    waits in front of it. When every pipe of a port is shut the piece sits at that port (finished, still on its way
    to what is behind the valve), so nothing is lost; "▶" on the box behind the valve takes it once the valve is open."""
    gates = compiled.get("gates") or {}
    if not any((gates.get(r["box"]) or {}).get("type") == "valve" for r in routes):
        return routes
    from .gates import _flow_name, valves_open
    # every valve of these pipes in one query (phase 7 item 157), as what waits at each box asks them
    opened = valves_open(db, s, _flow_name(db, s, run), {r["box"]: gates[r["box"]].get("config") or {} for r in routes
                                                         if (gates.get(r["box"]) or {}).get("type") == "valve"})
    return [r for r in routes if (gates.get(r["box"]) or {}).get("type") != "valve" or opened[r["box"]]]


def _round_limit(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], src: str, port: str, rk: str,
                 limit: int, pc: dict[str, Any]) -> bool:
    """A piece a box sends round a pipe once more than "วนได้ n รอบ" goes out of that box's ⚠ ทางของงานพัง, marked
    with why (owner 25 Nov 2026: "ถ้าเป็นการแก้งานฉันให้วนไม่เกิน 3 นะ ถ้าเกินลงไปพักงานเลย เพราะเราจะดูว่าทำไมมันถึง
    วน 3 แล้วยังไม่ได้งาน"), the way a box that gives up sends its files (_send_failed). Before, it was dropped, seen
    only as a number. False = no such way out (a gate, a box without one, or that way out is the loop): dropped, as
    before."""
    fail = (compiled["boxes"].get(src) or {}).get("on_fail")
    if not fail or fail == port or run.get("cancelled") or not compiled["routes"].get(f"{src}:{fail}"):
        return False
    origin = pc.get("origin") or {}
    why = {"box": src, "job": origin.get("job"), "tries": limit, "loop": rk,
           "error": f"วนครบ {limit} รอบแล้วยังไม่ผ่าน ({(compiled['boxes'][src].get('label') or src)} ส่งกลับอีกไม่ได้)"}
    data = {**(pc["data"] if isinstance(pc.get("data"), dict) else {}), "status": "FAILED", "failed": why}
    send(db, s, run, compiled, src, fail, [{"items": pc.get("items") or [], "data": data, "trace": pc["trace"],
                                            "hops": pc.get("hops") or {}, "origin": {**origin, "port": fail},
                                            **({"leg": pc["leg"]} if pc.get("leg") else {})}])
    return True


@sending()
def send(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], src: str, port: str,
         pieces: list[dict[str, Any]], batch: bool = False, stats: dict[str, int] | None = None,
         only: list[dict[str, Any]] | None = None) -> dict[str, int]:
    """Send pieces leaving src:port along every pipe of that port (only = along these pipes of it).

    A piece is {items, data, trace, hops, origin}. With batch=True each target box gets all pieces in ONE
    job (used by AND / Buffer); otherwise every piece is its own delivery.
    """
    stats = stats if stats is not None else {"packets": 0, "routed": 0, "sinks": 0, "dropped": 0}
    routes = open_routes(db, s, run, compiled, only if only is not None else compiled["routes"].get(f"{src}:{port}", []))
    for pc in pieces:
        stats["packets"] += 1
        if not routes:
            db.packets.insert_one({"_id": new_id("pk"), "run_id": run["_id"], "trace": pc["trace"], "origin": pc.get("origin"),
                                   "items": pc.get("items") or [], "data": pc.get("data"), "hops": pc.get("hops") or {},
                                   "sink": True, "sink_port": f"{src}:{port}", "created_at": now()}, session=s)
            stats["sinks"] += 1
    for r in routes:
        rk = f"{src}:{port}>{r['box']}:{r['port']}"
        limit = r.get("maxHops") or DEFAULT_MAX_HOPS
        made = []
        for pc in pieces:
            hops = pc.get("hops") or {}
            n = hops.get(rk, 0) + 1
            pkt = {"_id": new_id("pk"), "run_id": run["_id"], "trace": pc["trace"], "origin": pc.get("origin"),
                   "items": pc.get("items") or [], "data": pc.get("data"), "hops": {**hops, rk: n}, "route": rk,
                   "created_at": now(), **({"leg": pc["leg"]} if pc.get("leg") else {})}
            if n > limit:
                if _round_limit(db, s, run, compiled, src, port, rk, limit, pc):
                    stats["held"] = stats.get("held", 0) + 1
                    continue
                pkt.update(dropped=True, drop_reason="HOP_LIMIT", drop_route=rk)
                db.packets.insert_one(pkt, session=s)
                stats["dropped"] += 1
                continue
            db.packets.insert_one(pkt, session=s)
            made.append(pkt)
            stats["routed"] += 1
        if not made:
            continue
        if batch and r["box"] in compiled["boxes"]:
            _deliver_box(db, s, run, compiled, made, r["box"], r["port"])
        else:
            for pkt in made:
                _deliver(db, s, run, compiled, pkt, r["box"], r["port"])
    return stats


def keep(db: Database, s, run: dict[str, Any], src: str, port: str, pc: dict[str, Any]) -> None:
    """📥 กล่องเก็บของ (phase 7 item 49): the piece stays at src:port as a result even when a pipe leaves that port;
    "ปล่อยออก" (stock.take with source) sends it along the pipe later."""
    db.packets.insert_one({"_id": new_id("pk"), "run_id": run["_id"], "trace": pc["trace"], "origin": pc.get("origin"),
                           "items": pc.get("items") or [], "data": pc.get("data"), "hops": pc.get("hops") or {},
                           "sink": True, "sink_port": f"{src}:{port}", "kept": True, "created_at": now(),
                           # whose run kept it: a 🗂 ตู้เอกสาร sends it later, maybe after the run is cleared away (item 256)
                           **({"member": run["member"]} if run.get("member") else {})}, session=s)


@sending()
def send_together(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], src: str,
                  parts: list[tuple[str, dict[str, Any]]]) -> dict[str, int]:
    """An AND gate with one way out per way in (owner 10 Nov 2026: "ข้อความ+รูป … AND มันควรกำหนดขาออกได้"): each
    piece leaves by its own output port, and a box that gets several of them gets them in ONE job, each in the port
    its pipe goes to (text in "ข้อความ", picture in "รูป"). parts = [(output port, piece)]. A gate after it gets
    each piece on its own; an output with no pipe makes the piece a result there."""
    stats = {"packets": 0, "routed": 0, "sinks": 0, "dropped": 0}
    to_box: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for port, pc in parts:
        stats["packets"] += 1
        routes = open_routes(db, s, run, compiled, compiled["routes"].get(f"{src}:{port}", []))
        if not routes:
            db.packets.insert_one({"_id": new_id("pk"), "run_id": run["_id"], "trace": pc["trace"], "origin": pc.get("origin"),
                                   "items": pc.get("items") or [], "data": pc.get("data"), "hops": pc.get("hops") or {},
                                   "sink": True, "sink_port": f"{src}:{port}", "created_at": now()}, session=s)
            stats["sinks"] += 1
            continue
        for r in routes:
            rk = f"{src}:{port}>{r['box']}:{r['port']}"
            hops = pc.get("hops") or {}
            n = hops.get(rk, 0) + 1
            pkt = {"_id": new_id("pk"), "run_id": run["_id"], "trace": pc["trace"], "origin": pc.get("origin"),
                   "items": pc.get("items") or [], "data": pc.get("data"), "hops": {**hops, rk: n}, "route": rk,
                   "created_at": now(), **({"leg": pc["leg"]} if pc.get("leg") else {})}
            if n > (r.get("maxHops") or DEFAULT_MAX_HOPS):
                pkt.update(dropped=True, drop_reason="HOP_LIMIT", drop_route=rk)
                db.packets.insert_one(pkt, session=s)
                stats["dropped"] += 1
                continue
            db.packets.insert_one(pkt, session=s)
            stats["routed"] += 1
            if r["box"] in compiled["boxes"]:
                to_box.setdefault(r["box"], {}).setdefault(r["port"], []).append(pkt)
            else:
                _deliver(db, s, run, compiled, pkt, r["box"], r["port"])
    for box, ports in to_box.items():
        every = [p for lst in ports.values() for p in lst]
        if _out_of_range(db, s, run, compiled, every, box):
            continue
        _new_job(db, s, run, compiled["boxes"][box], box, {p: [x["_id"] for x in lst] for p, lst in ports.items()}, every[0]["trace"])
    return stats


@sending()
def _route_outputs(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], job: dict[str, Any],
                   outputs: dict[str, list[dict[str, Any]]], hops: dict[str, int]) -> dict[str, int]:
    spec = compiled["boxes"][job["box"]]
    out_ids = {p["id"] for p in spec["outputs"]}
    stats = {"packets": 0, "routed": 0, "sinks": 0, "dropped": 0}
    # "…ถึงกล่อง X": what leaves the last box of the run's range is a result, wherever its pipes go to boxes. Into the
    # 📥 กล่องเก็บของ it pipes into, and on to a "ส่งไปโรงงานอื่น" gate after it, it still goes (phase 7 item 115,
    # 17 Nov 2026: ▶ on 8.1 จัดหน้าข่าว HTML alone, the page stayed at 8.1 as "คา 1", the store หน้าอ่านข่าว HTML
    # behind it stayed empty, though the run had it in its range); through a valve or other gates too (item 121)
    rng = run.get("range") or {}
    last = rng.get("to") == job["box"]
    onward: set[str] = set()
    if last:
        fwd = _graph(compiled)[0]
        onward = ends_after(compiled, {job["box"]}, fwd) & set(rng.get("allowed") or [])
    for port, items in outputs.items():
        if port not in out_ids:
            raise QueueError(422, "UNKNOWN_OUTPUT_PORT", f"กล่อง {spec['label']} ไม่มีพอร์ตส่ง {port}")
        # origin.n = which piece of this job's port it is: its copies down every pipe and through every gate keep it,
        # so the run's Output counts the piece once (_results, item 259)
        pieces = [{"items": it.get("items") or [], "data": it.get("data"), "trace": job["trace"], "hops": hops,
                   "origin": {"box": job["box"], "port": port, "job": job["_id"], "n": k}} for k, it in enumerate(items)]
        if last:
            pipes = compiled["routes"].get(f"{job['box']}:{port}", [])
            on = open_routes(db, s, run, compiled, [r for r in pipes if r["box"] in onward])
            if on:
                send(db, s, run, compiled, job["box"], port, pieces, stats=stats, only=on)
                stats["packets"] -= len(pieces) if len(on) < len(pipes) else 0  # counted once below
            if not on or len(on) < len(pipes):
                # the rest of its pipes go to boxes outside the range: it waits for them here
                gone = sorted({r["box"] for r in on})
                for pc in pieces:
                    db.packets.insert_one({"_id": new_id("pk"), "run_id": run["_id"], "trace": pc["trace"], "origin": pc["origin"],
                                           "items": pc["items"], "data": pc["data"], "hops": hops, "sink": True,
                                           "sink_port": f"{job['box']}:{port}", "created_at": now(),
                                           **({"taken": gone} if gone else {})}, session=s)
                    stats["packets"] += 1
                    stats["sinks"] += 1
            continue
        send(db, s, run, compiled, job["box"], port, pieces, stats=stats)
    return stats


# --------------------------------------------------------------------------- workers

def register_worker(db: Database, name: str, tags: list[str], slots: int, approved: bool = True,
                    local: bool = False) -> dict[str, Any]:
    """A new machine. One registering from another machine waits for the owner to approve it (phase 5 C4);
    the server's own machine is trusted right away."""
    key = "wk_" + secrets.token_urlsafe(32)
    wid = new_id("w")
    db.workers.insert_one({"_id": wid, "name": name[:80], "key_hash": sha(key), "tags": sorted(set(tags)),
                           "slots": max(1, int(slots)), "approved": bool(approved), "local": bool(local),
                           "created_at": now(), "last_seen": now()})
    return {"worker_id": wid, "key": key, "approved": bool(approved)}


def authenticate(db: Database, key: str) -> dict[str, Any]:
    w = db.workers.find_one({"key_hash": sha(key)})
    if not w:
        raise QueueError(401, "WORKER_UNKNOWN", "เครื่องนี้ยังไม่ได้ลงทะเบียน")
    if w.get("revoked"):
        raise QueueError(401, "WORKER_REVOKED", "เจ้าของ Server ถอนสิทธิ์เครื่องนี้แล้ว")
    if not w.get("approved"):
        # still counts as seen: the owner sees it is waiting right now
        mark_seen(db, w)
        raise QueueError(401, "WORKER_PENDING", "รอเจ้าของ Server อนุมัติเครื่องนี้")
    return w


def holds_lease(db: store.FactoryDB, job_id: str, token: str) -> bool:
    """This token is the lease of this job, and the job still runs: what a box's own script shows (X-Anvil-Job-Token)."""
    return db.jobs.find_one({"_id": job_id, "status": "CLAIMED", "lease.token_hash": sha(token),
                             "lease.expires_at": {"$gt": now()}}, {"_id": 1}) is not None


def _worker_or_404(db: Database, wid: str) -> dict[str, Any]:
    w = db.workers.find_one({"_id": wid})
    if not w:
        raise QueueError(404, "WORKER_NOT_FOUND", "ไม่พบเครื่องนี้")
    return w


def _give_back_jobs(db: Database, wid: str, event: str) -> int:
    """Jobs a machine holds go back to the queue now (another machine does them), instead of waiting
    for the lease to run out. The machine's own late result is refused (its lease is gone)."""
    n = 0
    for f in store.all_factories(db):
        for job in f.jobs.find({"status": "CLAIMED", "lease.worker": wid}, {"_id": 1, "lease": 1}):
            def txn(s, job=job, f=f):
                cur = f.jobs.find_one({"_id": job["_id"], "status": "CLAIMED", "lease.worker": wid}, session=s)
                if not cur:
                    return 0
                f.jobs.update_one({"_id": cur["_id"]}, {
                    "$set": {"status": "READY", "lease": None, "updated_at": now(), "not_before": now()},
                    "$push": {"history": {"$each": [{"at": now(), "worker": wid, "event": event}], "$slice": -20}}}, session=s)
                _release_counter(f, s, cur)
                return 1
            n += in_txn(f, txn)
    return n


def approve_worker(db: Database, wid: str) -> dict[str, Any]:
    _worker_or_404(db, wid)
    db.workers.update_one({"_id": wid}, {"$set": {"approved": True, "revoked": False, "approved_at": now()}})
    return {"worker_id": wid, "approved": True}


def reject_worker(db: Database, wid: str) -> dict[str, Any]:
    w = _worker_or_404(db, wid)
    if w.get("approved"):
        raise QueueError(409, "WORKER_APPROVED", "เครื่องนี้อนุมัติไปแล้ว ใช้ถอนสิทธิ์แทน")
    db.workers.delete_one({"_id": wid})
    return {"worker_id": wid, "removed": True}


def pause_worker(db: Database, wid: str, paused: bool) -> dict[str, Any]:
    _worker_or_404(db, wid)
    db.workers.update_one({"_id": wid}, {"$set": {"paused": bool(paused)}})
    return {"worker_id": wid, "paused": bool(paused)}


def revoke_worker(db: Database, wid: str) -> dict[str, Any]:
    _worker_or_404(db, wid)
    db.workers.update_one({"_id": wid}, {"$set": {"approved": False, "revoked": True, "revoked_at": now()}})
    return {"worker_id": wid, "revoked": True, "returned_jobs": _give_back_jobs(db, wid, "revoked")}


# ---------------------------------------------------------------- a member's Worker updates itself (phase 7 item 130)
# "current" = the files the owner's Server would hand out now (installer.kit_version), passed in by the caller.
KIT_RE = re.compile(r"[0-9a-f]{8,64}")
UPDATE_WAIT = 600  # an update asked for and not done by then (machine off, download failing) is asked again by a person


def kit_state(w: dict[str, Any], current: str) -> str | None:
    """How a member's machine stands: "current", "old" (it can update itself: ⟳ อัพเดท), "reinstall" (installed before
    machines could update themselves: the installer once more). None = not a member's installed machine (the owner's
    own machines run the Server's files)."""
    if not w.get("member"):
        return None
    if not w.get("kit"):
        return "reinstall"
    return "current" if w["kit"] == current else "old"


def updating(w: dict[str, Any], current: str) -> bool:
    """An update was asked for, is not done yet and has not been waiting too long."""
    asked = w.get("update_asked")
    return kit_state(w, current) == "old" and bool(asked) and (now() - asked).total_seconds() < UPDATE_WAIT


def note_kit(db: Database, worker: dict[str, Any], kit: str | None, current: str) -> bool:
    """With each claim: the version the machine says it runs. True = it should update itself now (and take no job)."""
    if kit is None:
        return False  # a machine from before item 130 (or the owner's own): sends none
    if not KIT_RE.fullmatch(kit):
        raise QueueError(422, "BAD_KIT", "เลขรุ่นของเครื่องรับงานไม่ถูกต้อง")
    change: dict[str, Any] = {}
    if worker.get("kit") != kit:
        change["$set"] = {"kit": kit}
    if kit == current and worker.get("update_asked"):
        change["$unset"] = {"update_asked": ""}  # done: the new files answer now
    if change:
        db.workers.update_one({"_id": worker["_id"]}, change)
    return updating({**worker, "kit": kit}, current)


def ask_update(db: Database, wid: str, current: str) -> dict[str, Any]:
    """⟳ อัพเดท (the owner on the machines tab, or the member on the team web): the machine takes no new job, finishes
    what it holds, loads the new files from this Server and opens itself again."""
    w = _worker_or_404(db, wid)
    state = kit_state(w, current)
    if state is None:
        raise QueueError(409, "WORKER_NOT_INSTALLED", "เครื่องนี้ไม่ได้ติดตั้งจากตัวติดตั้งของทีม ใช้ไฟล์ของ Server อยู่แล้ว ไม่ต้องอัพเดท")
    if state == "reinstall":
        raise QueueError(409, "WORKER_TOO_OLD", "เครื่องรับงานรุ่นนี้อัพเดทเองไม่ได้ ต้องติดตั้งใหม่ครั้งเดียวจากเว็บทีม (ครั้งต่อไปกดอัพเดทได้เลย)")
    if state == "current":
        raise QueueError(409, "WORKER_UP_TO_DATE", "เครื่องรับงานนี้เป็นรุ่นล่าสุดแล้ว")
    db.workers.update_one({"_id": wid}, {"$set": {"update_asked": now()}})
    return {"worker_id": wid, "updating": True}


def clean_packages(py: Any) -> list[str] | None:
    """The Python packages (import names) a worker says it has; None = not sent this time."""
    if not isinstance(py, list):
        return None
    return sorted({p for p in py if isinstance(p, str) and PACKAGE_RE.fullmatch(p)})[:MAX_PACKAGES]


def worker_tags(tags: list[str], py: list[str]) -> list[str]:
    """Everything a machine offers: its tags plus py:<name> for every Python package it has."""
    return sorted(set(tags) | {f"py:{p}" for p in py})


def _may_take(worker: dict[str, Any], offers: list[str]) -> dict[str, Any]:
    """The jobs this machine may work on (what it has, whose runs)."""
    base: dict[str, Any] = {"requires": {"$not": {"$elemMatch": {"$nin": offers}}}, "by_server": {"$ne": True}}
    # 🔒 a job of the owner's or a แอดมิน's run (member None) needs Codex, never Claude, whatever this machine has
    # (item 248): one that does (a run started before the lock) is taken by no machine
    server = [t for t in offers if t not in PROVIDERS or t in SERVER_PROVIDERS]
    owners: dict[str, Any] = {"requires": {"$not": {"$elemMatch": {"$nin": server}}}, "by_server": {"$ne": True}}
    if worker.get("member"):
        # a team member's machine (phase 7 item 2) takes jobs of runs that member started, and the owner's jobs
        # of a box the owner sent to this very machine (owner 10 Nov 2026: "ให้เครื่องเซิบเว่อคุมเครื่องลูก และสั่ง
        # รันได้ทุกเครื่อง" · "หัวหน้าใช้ได้เลย"): never anyone else's, never the owner's that were not sent here
        return {"$or": [{**base, "member": worker["member"]}, {**owners, "member": None, "workers": worker["_id"]}]}
    # a run may be limited to some machines ("ใช้เครื่องไหน"): jobs without a list go to anyone
    return {**owners, "member": None, "$or": [{"workers": None}, {"workers": worker["_id"]}]}


def _claimed_by(f: store.FactoryDB) -> tuple[Counter, Counter, Counter]:
    """The jobs of this factory in machines' hands now, counted in one look: per run · per (run, box) · per machine."""
    runs, boxes, machines = Counter(), Counter(), Counter()
    for g in f.jobs.aggregate([{"$match": {"status": "CLAIMED"}},
                               {"$group": {"_id": {"run": "$run_id", "box": "$box", "w": "$lease.worker"}, "n": {"$sum": 1}}}]):
        k = g["_id"]
        runs[k["run"]] += g["n"]
        boxes[(k["run"], k["box"])] += g["n"]
        machines[k.get("w")] += g["n"]
    return runs, boxes, machines


def _ready_by(f: store.FactoryDB, q_ready: dict[str, Any], worker_id: str) -> list[dict[str, Any]]:
    """The jobs q_ready finds, per run and box: n · alone (sent to this machine only) · the limits they carry."""
    return list(f.jobs.aggregate([{"$match": q_ready}, {"$group": {
        "_id": {"run": "$run_id", "box": "$box", "counter": "$box_counter"}, "n": {"$sum": 1}, "cap": {"$max": "$run_cap"},
        "box_cap": {"$max": "$box_cap"}, "limit": {"$max": "$concurrency"},
        "alone": {"$sum": {"$cond": [{"$eq": ["$workers", [worker_id]]}, 1, 0]}}}}]))


def _no_room(f: store.FactoryDB, groups: list[dict[str, Any]]) -> tuple[set[str], set[tuple[str, str]], set[str]]:
    """Which of these waiting jobs (_ready_by) are behind a limit that is full now: runs · (run, box) · box counters.
    A look before the claim's transaction, so a claim that can take nothing writes nothing and one that can goes
    straight to it (phase 8 item 278: 95 questions a claim, most about jobs whose turn had not come). The transaction
    counts again itself; a place freed just after this look is seen by the machine's next claim, 2 seconds later at most."""
    runs, boxes, _ = _claimed_by(f)
    counters = {g["_id"]["counter"]: g["limit"] for g in groups if g["_id"].get("counter") and g.get("limit")}
    running = {d["_id"]: d.get("running", 0) for d in f.box_counters.find({"_id": {"$in": list(counters)}})} if counters else {}
    return ({g["_id"]["run"] for g in groups if g.get("cap") and runs[g["_id"]["run"]] >= g["cap"]},
            {(g["_id"]["run"], g["_id"]["box"]) for g in groups
             if g.get("box_cap") and boxes[(g["_id"]["run"], g["_id"]["box"])] >= g["box_cap"]},
            {k for k, limit in counters.items() if running.get(k, 0) >= limit})


def want_slots(db: Database, worker: dict[str, Any]) -> int:
    """How many jobs at once this machine should work on now (owner 10 Nov 2026: "ช่องงานไม่ควรไปอยู่ที่อื่น มันควรอยู่
    ตอนจะกดรัน … ถ้าเลือกจะรัน 10 session มันก็ต้องรันพร้อมกันได้ 10 session"): the jobs waiting that it may take plus
    those it works on, so "รันพร้อมกัน n ชุด" in the run dialog decides it. The machine never goes below its own setting.
    There is no ceiling (owner 17 Nov 2026: "เพดานมันไม่มีสิ ถ้าฉันรันแล้วค้างนั่นแหละเพดานที่ฉันต้องรู้ด้วยตัวฉันเอง"):
    32, then 200, were the helper's own guesses; how much one machine can take is the owner's to find out."""
    if worker.get("paused"):
        return 0
    offers = worker_tags(sorted(set(worker.get("tags") or [])), worker.get("py") or [])
    waiting = alone = mine = 0
    t = now()
    for f in store.busy_factories(db):  # a factory with no READY / CLAIMED job adds nothing (phase 7 item 144)
        q_ready = {"status": "READY", "not_before": {"$lte": t}, **_may_take(worker, offers)}
        groups = _ready_by(f, q_ready, worker["_id"])
        busy_runs, busy_boxes, machines = _claimed_by(f)
        waiting += sum(g["n"] for g in groups)
        # sent to this machine alone ("ใช้เครื่องไหน" = this one): no other machine can take them, all of them are its
        # own (owner 12 Nov 2026: "เครื่อง A รัน 50 ตัว … เครื่องB รัน 20ตัว … ฉันจะมี 70 session อยู่ในระบบ": with B on,
        # A's 50 were halved to 25 before)
        alone += sum(g["alone"] for g in groups)
        # a run that works on no more than n at once ("พร้อมกัน n", phase 7 items 75 / 190), and a box of it with its own
        # "พร้อมกันไม่เกิน": what waits its turn opens no slot
        per_run: dict[str, list[dict[str, Any]]] = {}
        for g in groups:
            if not g.get("cap"):
                continue
            per_run.setdefault(g["_id"]["run"], []).append(g)
        for rid, gs in per_run.items():
            n = sum(g["n"] for g in gs)
            can = 0
            for g in gs:
                if g.get("box_cap"):
                    busy_box = busy_boxes[(rid, g["_id"]["box"])]
                    can += max(0, min(g["n"], g["box_cap"] - busy_box))
                else:
                    can += g["n"]
            busy = busy_runs[rid]
            extra = n - max(0, min(can, gs[0]["cap"] - busy))
            waiting -= extra
            alone -= min(sum(g["alone"] for g in gs), extra)
        mine += machines[worker["_id"]]
    # the rest is shared with the other machines that are on and may take it (the owner's machines share the
    # owner's work; a member's machine has its member's work to itself), so no machine takes everything
    if worker.get("member"):
        others = 0
    else:
        others = db.workers.count_documents({"_id": {"$ne": worker["_id"]}, "member": None, "approved": True, "revoked": {"$ne": True},
                                             "paused": {"$ne": True}, "last_seen": {"$gte": t - timedelta(seconds=20)}})
    share = -(-(waiting - alone) // (others + 1))  # rounded up
    return mine + alone + share


CLAIM_SPREAD = 4  # a claim tried again starts at one of this many oldest jobs


def claim_many(db: Database, worker: dict[str, Any], tags: list[str] | None = None, py: list[str] | None = None,
               n: int = 1) -> list[dict[str, Any]]:
    """Up to n jobs for one machine in one call (phase 7 item 149): a machine with 50 free slots asked 50 times,
    each a round trip through Cloudflare and a look at every factory."""
    jobs: list[dict[str, Any]] = []
    for _ in range(max(1, n)):
        job = claim(db, worker, tags, py)
        if not job:
            break
        jobs.append(job)
    return jobs


SLOTS_SECONDS = 3.0
_slots: dict[tuple[Any, ...], tuple[float, int]] = {}


def slots_for(db: Database, worker: dict[str, Any]) -> int:
    """want_slots as the claim and heartbeat answers carry it: worked out at most once per SLOTS_SECONDS for each
    machine (phase 7 item 144). A machine with 50 jobs beats 10 times a second; each beat asked it again. New work
    anywhere (store.mark_busy) makes it worked out again at once: a run that starts opens its slots straight away."""
    import time
    key = (store.central(db).name, worker.get("_id"), tuple(sorted(set(worker.get("tags") or []))),
           tuple(sorted(map(str, worker.get("py") or []))), bool(worker.get("paused")), worker.get("member"))
    t = time.monotonic()
    hit = _slots.get(key)
    if hit is not None and t - hit[0] < SLOTS_SECONDS and hit[0] > store.work_marked_at(db):
        return hit[1]
    n = want_slots(db, worker)
    if len(_slots) > 10_000:
        _slots.clear()
    _slots[key] = (t, n)
    return n


def claim(db: Database, worker: dict[str, Any], tags: list[str] | None = None,
          py: list[str] | None = None) -> dict[str, Any] | None:
    tags = sorted(set(tags if tags is not None else worker.get("tags") or []))
    # the package list only comes when it changed (it can be long); otherwise use the stored one
    packages = py if py is not None else worker.get("py") or []
    offers = worker_tags(tags, packages)
    token = secrets.token_urlsafe(32)
    if worker.get("paused"):
        # a paused machine finishes what it holds but takes nothing new
        mark_seen(db, worker, {"tags": tags, **({"py": py} if py is not None else {})})
        return None

    def ready(t):
        return {"status": "READY", "not_before": {"$lte": t}, **_may_take(worker, offers)}

    tries = [0]

    def but(full, full_box, full_all):
        """not the jobs behind these full limits"""
        return {**({"run_id": {"$nin": sorted(full)}} if full else {}),
                **({"$nor": [*({"run_id": r, "box": b} for r, b in sorted(full_box)), *({"box_counter": k} for k in sorted(full_all))]}
                   if full_box or full_all else {})}

    def txn(s, db, seen_full):
        t = now()
        tries[0] += 1
        # what the look before found full (_no_room), unless another machine got in between: then all is counted here
        seen = seen_full if tries[0] == 1 else (set(), set(), set())
        full: set[str] = set(seen[0])  # runs already working on as many jobs as they allow at once
        full_all: set[str] = set(seen[2])  # boxes at their "ทำพร้อมกัน" over every run (box_counter)
        full_box: set[tuple[str, str]] = set(seen[1])  # boxes of a run at their "พร้อมกันไม่เกิน" (phase 7 item 190)
        for _ in range(4):
            q_ready = {**ready(t), **but(full, full_box, full_all)}
            more = len(full) + len(full_box) + len(full_all)
            cands = list(db.jobs.find(q_ready, session=s).sort("created_at", 1).limit(25))
            if tries[0] > 1 and len(cands) > 1:
                # tried again: another machine took the same oldest job at the same moment (a write conflict). The
                # machines then start at different ones of the few oldest, not all at the same again (item 149);
                # the first try always takes the oldest, so the order stays "oldest first"
                k = secrets.randbelow(min(CLAIM_SPREAD, len(cands)))
                cands = cands[k:] + cands[:k]
            got = take_one(s, db, t, cands, full, full_box, full_all)
            if got or len(full) + len(full_box) + len(full_all) == more:
                return got
        return None

    def take_one(s, db, t, cands, full, full_box, full_all):
        for job in cands:
            cap = job.get("run_cap")
            if job.get("concurrency") and box_counter(job) in full_all:
                continue  # seen full in this very look (item 278: each of its jobs was asked about, 4 questions each)
            if cap:
                if job["run_id"] in full or (job["run_id"], job["box"]) in full_box:
                    continue
                # no more than "พร้อมกัน n" jobs of the run at once; two machines claiming for it at the same time
                # both write the run, so one of them waits and counts again (transaction conflict)
                db.runs.update_one({"_id": job["run_id"]}, {"$set": {"claim_at": t}}, session=s)
                if db.jobs.count_documents({"run_id": job["run_id"], "status": "CLAIMED"}, session=s) >= cap:
                    full.add(job["run_id"])
                    continue
                if job.get("box_cap") and db.jobs.count_documents({"run_id": job["run_id"], "box": job["box"],
                                                                    "status": "CLAIMED"}, session=s) >= job["box_cap"]:
                    full_box.add((job["run_id"], job["box"]))
                    continue
            limit = job.get("concurrency")
            ckey = box_counter(job)
            if limit:
                db.box_counters.update_one({"_id": ckey}, {"$setOnInsert": {"running": 0}}, upsert=True, session=s)
                ok = db.box_counters.find_one_and_update({"_id": ckey, "running": {"$lt": limit}},
                                                         {"$inc": {"running": 1}}, session=s)
                if not ok:
                    full_all.add(ckey)
                    continue
            lease = {"worker": worker["_id"], "token_hash": sha(token),
                     "expires_at": t + timedelta(seconds=job.get("lease_seconds", LEASE_SECONDS)), "claimed_at": t}
            got = db.jobs.find_one_and_update({"_id": job["_id"], "status": "READY"},
                                              {"$set": {"status": "CLAIMED", "lease": lease, "updated_at": t},
                                               "$inc": {"attempt": 1}},
                                              return_document=ReturnDocument.AFTER, session=s)
            if not got:
                if limit:
                    db.box_counters.update_one({"_id": ckey}, {"$inc": {"running": -1}}, session=s)
                continue
            return got
        return None

    # every factory has its own queue (phase 7 10D): the oldest job any factory has waiting goes first
    t0 = now()
    heads = []
    for f in store.busy_factories(db):
        groups = _ready_by(f, ready(t0), worker["_id"])
        if not groups:
            continue
        shut = _no_room(f, groups)
        head = f.jobs.find_one({**ready(t0), **but(*shut)}, {"created_at": 1}, sort=[("created_at", 1)])
        if head:
            heads.append((head["created_at"], f, shut))
    job = None
    for _, f, shut in sorted(heads, key=lambda h: h[0]):
        tries[0] = 0
        job = in_txn(f, lambda s, f=f, shut=shut: txn(s, f, shut))
        if job:
            db = f
            break
    # the tags a machine claims with are what it really has now (e.g. codex installed later): show those
    mark_seen(db, worker, {"tags": tags, **({"py": py} if py is not None else {})})
    if not job:
        return None
    v = _version(db, job["version_id"])
    spec = v["compiled"]["boxes"][job["box"]]
    pkt_ids = [pid for ids in job["inputs"].values() for pid in ids]
    pkts = {p["_id"]: p for p in db.packets.find({"_id": {"$in": pkt_ids}})}
    labels = {**{k: b["label"] for k, b in v["compiled"]["boxes"].items()},
              **{k: g["label"] for k, g in v["compiled"].get("gates", {}).items()}}

    def from_label(p):
        o = p.get("origin") or {}
        return labels.get(o.get("box"), "") if o else ""
    inputs = {port: [{"packet": pid, "items": pkts[pid].get("items") or [], "data": pkts[pid].get("data"),
                      "from": from_label(pkts[pid]), "leg": pkts[pid].get("leg")}
                     for pid in ids if pid in pkts] for port, ids in job["inputs"].items()}
    return {"job_id": job["_id"], "token": token, "attempt": job["attempt"], "run_id": job["run_id"],
            "lease_seconds": job.get("lease_seconds", LEASE_SECONDS), "expires_at": job["lease"]["expires_at"].isoformat(),
            "box": {"id": job["box"], **{k: spec[k] for k in ("label", "inputs", "outputs", "trigger")},
                    "executor": _with_pick(db, job, with_agents(db, spec["executor"]))},
            "inputs": inputs, "trace": job["trace"], "requires": list(job.get("requires") or []),
            # 📝 Notes stuck on the box (phase 7 item 17): their latest text, read before the job
            "notes": _job_notes(db, spec),
            # how many pieces the run still needs from this first box ("ได้ผลครบ", item 197): the worker tells the AI
            **({"want": job["want"]} if job.get("want") else {}),
            # why the try before failed (phase 7 item 80: a form box's next try is told which rows it left out)
            **({"previous_error": str(job["error"])[:3000]} if job["attempt"] > 1 and job.get("error") else {})}


def _job_notes(db: Database, spec: dict[str, Any]) -> list[dict[str, Any]]:
    from .notes import for_job
    return for_job(db, spec.get("notes") or [])


def _owned_filter(job_id: str, worker: dict[str, Any], token: str) -> dict[str, Any]:
    return {"_id": job_id, "status": "CLAIMED", "lease.worker": worker["_id"],
            "lease.token_hash": sha(token), "lease.expires_at": {"$gt": now()}}


def clean_progress(p: Any) -> dict[str, Any] | None:
    """What a machine says about the job it works on (owner 10 Nov 2026: "มันรันจริงป่าวเนี่ย … รันด้วยโมเดลอะไร
    effort อะไร"): the AI model and effort from the AI tool's own log, how many steps it took (web searches,
    commands), its latest step, and how many seconds since it last wrote anything."""
    if not isinstance(p, dict):
        return None
    txt = lambda v, n: str(v)[:n] if isinstance(v, str) and v.strip() else None  # noqa: E731
    num = lambda v: int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 10**7 else None  # noqa: E731
    out = {"model": txt(p.get("model"), 60), "effort": txt(p.get("effort"), 20), "steps": num(p.get("steps")),
           "last": txt(p.get("last"), 160), "quiet": num(p.get("quiet"))}
    return {k: v for k, v in out.items() if v is not None} or None


LOST = {"code": "LEASE_LOST", "message": "ใบจองหมดอายุหรือถูกส่งให้เครื่องอื่นแล้ว หยุดงานนี้"}
# a lease is written again only when less than this part of it is left (180 s: about once a minute, not every 5 s
# beat): the machine still beats every lease/3 s, so a missed write is made up well before the lease runs out
LEASE_RENEW = 2 / 3
QUIET_SLACK = 10  # s: "how long since the AI wrote anything" drifting less than this from what the screen works out


def _progress_news(old: Any, new: dict[str, Any], t: datetime) -> bool:
    """The progress says something the screen does not know yet. Its quiet grows by itself (the screen adds the
    seconds since progress.at, `age`), so only a quiet that went back (the AI wrote again) or drifted counts."""
    if not isinstance(old, dict) or not isinstance(old.get("at"), datetime):
        return True
    if any(old.get(k) != new.get(k) for k in ("model", "effort", "steps", "last")):
        return True
    if not isinstance(old.get("quiet"), (int, float)) or not isinstance(new.get("quiet"), (int, float)):
        return old.get("quiet") != new.get("quiet")
    return abs(new["quiet"] - (old["quiet"] + (t - old["at"]).total_seconds())) > QUIET_SLACK


def _beat_factory(f: store.FactoryDB, worker: dict[str, Any], beats: list[tuple[str, str, Any]]) -> dict[str, dict[str, Any]]:
    """The beats of one factory's jobs: one read, then one write for the jobs whose lease or progress is worth
    writing (most beats write nothing)."""
    t = now()
    docs = {d["_id"]: d for d in f.jobs.find({"_id": {"$in": [b[0] for b in beats]}},
                                              {"status": 1, "lease": 1, "lease_seconds": 1, "progress": 1})}
    out: dict[str, dict[str, Any]] = {}
    ops: list[UpdateOne] = []
    written: list[tuple[str, str]] = []
    for job_id, token, progress in beats:
        d = docs.get(job_id) or {}
        lease = d.get("lease") or {}
        exp = lease.get("expires_at")
        if d.get("status") != "CLAIMED" or lease.get("worker") != worker["_id"]                 or lease.get("token_hash") != sha(token) or not isinstance(exp, datetime) or exp <= t:
            out[job_id] = dict(LOST)
            continue
        secs = d.get("lease_seconds", LEASE_SECONDS)
        sets: dict[str, Any] = {}
        if (exp - t).total_seconds() < secs * LEASE_RENEW:
            exp = t + timedelta(seconds=secs)
            sets["lease.expires_at"] = exp
        p = clean_progress(progress)
        if p and _progress_news(d.get("progress"), p, t):
            sets["progress"] = {**p, "at": t}
        if sets:
            ops.append(UpdateOne(_owned_filter(job_id, worker, token), {"$set": {**sets, "updated_at": t}}))
            written.append((job_id, token))
        out[job_id] = {"expires_at": exp.isoformat()}
    if ops and quick(f.jobs).bulk_write(ops, ordered=False).matched_count != len(ops):
        # taken back or finished between the read and the write: say which (rare, so one look each)
        for job_id, token in written:
            if f.jobs.find_one(_owned_filter(job_id, worker, token), {"_id": 1}) is None:
                out[job_id] = dict(LOST)
    return out


def machine_beat(db: Database, worker: dict[str, Any], jobs: list[tuple[str, str, Any]]) -> dict[str, dict[str, Any]]:
    """Every job a machine works on, in one beat (phase 7 item 150): [(job_id, token, progress)] -> per job what a
    heartbeat of its own answers, or {"code", "message"} when its lease is gone. A machine busy with long jobs
    (every slot full) does not come to claim, but it is online: its beats count as seen."""
    out: dict[str, dict[str, Any]] = {}
    by_factory: dict[str, tuple[store.FactoryDB, list[tuple[str, str, Any]]]] = {}
    for job_id, token, progress in jobs:
        try:
            f = on_job(db, job_id)
        except QueueError as e:
            out[job_id] = {"code": e.code, "message": e.message}
            continue
        by_factory.setdefault(f.real.name, (f, []))[1].append((job_id, token, progress))
    for f, beats in by_factory.values():
        out.update(_beat_factory(f, worker, beats))
    mark_seen(db, worker)
    return out


def heartbeat(db: Database, worker: dict[str, Any], job_id: str, token: str, progress: Any = None) -> dict[str, Any]:
    """One job's beat (machines from before machine_beat)."""
    r = machine_beat(db, worker, [(job_id, token, progress)])[job_id]
    if "code" in r:
        raise QueueError(409, r["code"], r["message"])
    return r


def _release_counter(db: Database, s, job: dict[str, Any]) -> None:
    if job.get("concurrency"):
        db.box_counters.update_one({"_id": box_counter(job)}, {"$inc": {"running": -1}}, session=s)


def _with_receipt(db: Database, worker: dict[str, Any], op: str, job_id: str, request_id: str,
                  fp: str, body: Callable[[Any], dict[str, Any]]) -> dict[str, Any]:
    if not request_id or len(request_id) > 200:
        raise QueueError(422, "REQUEST_ID", "ต้องส่ง request_id")
    rid = sha(f"{worker['_id']}|{op}|{job_id}|{request_id}")

    def txn(s):
        old = db.receipts.find_one({"_id": rid}, session=s)
        if old:
            if old["fingerprint"] != fp:
                raise QueueError(409, "CONFLICTING_REPLAY", "request_id เดิมแต่เนื้อหาไม่ตรงกับครั้งก่อน")
            return {**old["response"], "replayed": True}
        resp = body(s)
        db.receipts.insert_one({"_id": rid, "fingerprint": fp, "response": resp, "created_at": now()}, session=s)
        return resp

    return in_txn(db, txn)


def _clean_read_check(rc: Any) -> dict[str, Any] | None:
    """The worker's summary of a matched read receipt (read check, layer 2), kept on the job."""
    if not isinstance(rc, dict):
        return None
    lines = [int(n) for n in (rc.get("lines") or []) if isinstance(n, int) and not isinstance(n, bool)][:10]
    heads = rc.get("headings")
    out = {"ok": bool(rc.get("ok")), "lines": lines, "headings": heads if isinstance(heads, int) else None}
    live = rc.get("live")  # checked while the agent worked: receipts sent, passed, web searches before it passed
    if isinstance(live, dict):
        num = lambda v: v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v < 10_000 else 0  # noqa: E731
        out["live"] = {"tries": num(live.get("tries")), "passed": bool(live.get("passed")),
                       "searches_before": num(live.get("searches_before"))}
    return out


def _clean_log(db: Database, log: Any) -> dict[str, Any] | None:
    """log.txt of a job (what the script or agent printed), already uploaded as a blob by the worker."""
    if not isinstance(log, dict):
        return None
    ref = {"sha256": log.get("sha256"), "size": log.get("size") if isinstance(log.get("size"), int) else 0}
    _check_items(db, [ref])
    return {**ref, "truncated": bool(log.get("truncated"))}


def _clean_metrics(m: Any) -> dict[str, Any] | None:
    """Time and cost of one try, from the worker (golden triangle): seconds, and AI tokens
    (None = the AI tool did not report them; scripts use 0)."""
    if not isinstance(m, dict):
        return None
    sec, tok = m.get("seconds"), m.get("tokens")
    ok_num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1e12  # noqa: E731
    out = {"seconds": round(float(sec), 2) if ok_num(sec) else None,
           "tokens": int(tok) if ok_num(tok) else None}
    # where the time of the AI run went (phase 7 item 80): a few numbers, nothing else
    tm = m.get("timing")
    if isinstance(tm, dict):
        keep = {k: (round(float(v), 2) if not isinstance(v, int) else v) for k, v in tm.items()
                if k in TIMING_KEYS and ok_num(v)}
        if keep:
            out["timing"] = keep
    return out


TIMING_KEYS = ("total", "prompt_sent", "first_output", "first_step", "tool_seconds", "tool_calls", "rest")


def _clean_rolls(r: Any) -> dict[str, str] | None:
    """What a control panel's random controls rolled for one job: {control id: result}."""
    if not isinstance(r, dict):
        return None
    out = {str(k)[:200]: str(v)[:200] for k, v in list(r.items())[:5000] if isinstance(v, str)}
    return out or None


def _qc_score(outputs: dict[str, list[dict[str, Any]]]) -> float | None:
    """The score a QC job gave: the mean of the scores on its pieces (the worker already refused pieces
    without one)."""
    scores = []
    for items in outputs.values():
        for it in items:
            v = ((it.get("data") or {}).get("values") or {}) if isinstance(it.get("data"), dict) else {}
            s = v.get("score") if isinstance(v, dict) else None
            if isinstance(s, (int, float)) and not isinstance(s, bool):
                scores.append(float(s))
    return round(sum(scores) / len(scores), 4) if scores else None


def _log_entry(job: dict[str, Any], log: dict[str, Any], ok: bool, t: datetime) -> dict[str, Any]:
    return {"$push": {"logs": {"$each": [{"attempt": job["attempt"], "ok": ok, "at": t, **log}], "$slice": -LOGS_KEPT}}}


def complete(db: Database, worker: dict[str, Any], job_id: str, token: str, request_id: str,
             outputs: dict[str, list[dict[str, Any]]], read_check: Any = None, log: Any = None,
             metrics: Any = None, sources: Any = None, rolls: Any = None, notes: Any = None) -> dict[str, Any]:
    """notes = 📝 Notes the box may change (rw), as the job left them: [{id, text, rev, base}] (phase 7 item 17)."""
    if not isinstance(outputs, dict):
        raise QueueError(422, "BAD_OUTPUTS", "outputs ต้องเป็น {port: [ {items, data} ]}")
    db = on_job(db, job_id)
    for items in outputs.values():
        for it in items:
            _check_items(db, it.get("items") or [])
    rc = _clean_read_check(read_check)
    lg = _clean_log(db, log)
    mt = _clean_metrics(metrics)
    src = _clean_log(db, sources)  # _แหล่งที่มา.md of an internet box, uploaded like log.txt
    rl = _clean_rolls(rolls)
    fp = fingerprint({"outputs": outputs, "read_check": rc, "log": lg, "metrics": mt, "sources": src, "rolls": rl,
                      "notes": notes, "token": sha(token)})

    def body(s):
        t = now()
        job = db.jobs.find_one_and_update(_owned_filter(job_id, worker, token),
                                          {"$set": {"status": "DONE", "finished_at": t, "updated_at": t,
                                                    **({"read_check": rc} if rc else {}),
                                                    **({"metrics": mt} if mt else {}),
                                                    **({"sources": {k: src[k] for k in ("sha256", "size")}} if src else {}),
                                                    **({"rolls": rl} if rl else {})}},
                                          return_document=ReturnDocument.AFTER, session=s)
        if job and lg:
            db.jobs.update_one({"_id": job_id}, _log_entry(job, lg, True, t), session=s)
        if not job:
            raise QueueError(409, "LEASE_LOST", "ใบจองหมดอายุหรือถูกส่งให้เครื่องอื่นแล้ว ผลนี้ไม่ถูกบันทึก")
        _release_counter(db, s, job)
        v = _version(db, job["version_id"], s)
        run = db.runs.find_one({"_id": job["run_id"]}, session=s)
        pkt_ids = [pid for ids in job["inputs"].values() for pid in ids]
        spec = v["compiled"]["boxes"].get(job["box"]) or {}
        if notes and spec.get("notes"):
            from .notes import from_job
            changed = from_job(db, s, spec["notes"], notes, f"Agent ({spec.get('label') or job['box']} · งาน {job_id[-6:]})")
            if changed:
                db.jobs.update_one({"_id": job_id}, {"$set": {"notes_changed": changed}}, session=s)
        if ((v["compiled"]["boxes"].get(job["box"]) or {}).get("executor") or {}).get("role") == "qc":
            # a QC box's score goes back onto the pieces it checked, so it counts for the box that made them
            score = _qc_score(outputs)
            if score is not None:
                db.jobs.update_one({"_id": job_id}, {"$set": {"score": score}}, session=s)
                db.packets.update_many({"_id": {"$in": pkt_ids}}, {"$set": {"score": score, "scored_by": job["box"]}},
                                       session=s)
        hops: dict[str, int] = {}
        for p in db.packets.find({"_id": {"$in": pkt_ids}}, {"hops": 1}, session=s):
            for k, n in (p.get("hops") or {}).items():
                hops[k] = max(hops.get(k, 0), n)
        routed_outputs = outputs
        for gid, gate in v["compiled"].get("gates", {}).items():
            cfg = gate.get("config") or {}
            final = cfg.get("finish_at") if gate.get("type") == "memory" else None
            if not final or final["box"] != job["box"] or not outputs.get(final["out"]):
                continue
            from .memory import finish_output
            passed = outputs[final["out"]]
            reason = ("ส่งผ่านพร้อมพักในงานเดียวกัน" if any(xs for port, xs in outputs.items() if port != final["out"])
                      else finish_output(db, s, job, gid, cfg, passed, pkt_ids))
            if reason:
                routed_outputs = dict(outputs)
                routed_outputs.pop(final["out"])
                routed_outputs[final["hold"]] = [*outputs.get(final["hold"], []),
                    *[{**pc, "data": {**(pc["data"] if isinstance(pc.get("data"), dict) else {}),
                                       "status": "HOLD", "reason": reason}} for pc in passed]]
        stats = _route_outputs(db, s, run, v["compiled"], job, routed_outputs, hops)
        from .gates import sweep
        sweep(db, s, run, v["compiled"], [job["trace"]])
        if run.get("series"):
            inc: dict[str, int] = {"counters.tokens": mt["tokens"]} if mt and mt.get("tokens") else {}
            if (((run["series"].get("boxes") or {}).get(job["box"])) or {}).get("good"):
                # "ได้ผลครบ" of the box (phase 7 item 190): the pieces it sent on; its ⚠ way for failed work is not one
                made = sum(len(xs) for port, xs in outputs.items() if port != spec.get("on_fail"))
                if made:
                    inc[f"box_n.{job['box']}.made"] = made
                if not spec["inputs"]:
                    _first_box_tried(db, s, run["_id"], job["box"], made)
            elif _drives(run["series"], spec, job["box"]):
                # a first box kept going by the run's Output (item 209): two jobs in a row that send nothing, it stops
                _first_box_tried(db, s, run["_id"], job["box"],
                                 sum(len(xs) for port, xs in outputs.items() if port != spec.get("on_fail")))
            if inc:
                db.runs.update_one({"_id": run["_id"]}, {"$inc": inc}, session=s)
            _series_after(db, s, run["_id"], v["compiled"], job["trace"])
        return {"job_id": job_id, "status": "DONE", **stats}

    out = _with_receipt(db, worker, "complete", job_id, request_id, fp, body)
    _feed_after(db)  # what this job sent on may be waited for by another run (phase 7 item 172)
    return out


# failures that are counted on the box: READ_CHECK = AGENTS.md read receipt wrong, QC_SCORE = a QC box gave no score,
# AGENT_TOOLS = the AI tool's own commands broke, so there was no receipt through no fault of the reading (item 210)
FAIL_KINDS = {"READ_CHECK": "read_fails", "QC_SCORE": "qc_fails", "PANEL_CHECK": "panel_fails", "AFTER_CHECK": "check_fails",
              "AGENT_TOOLS": "tool_fails"}


_MODEL_REFUSED = re.compile(r"The '([^']{1,80})' model is not supported|\"code\"\s*:\s*\"model_not_found\"|model_not_found")


_LOGIN_GONE = [  # the AI tool on the machine is not logged in (any more): (pattern, tool, how to log in again)
    # only the tool's own answer, never the job's text (the error carries the end of the log, AGENTS.md and all)
    (re.compile(r'"result"\s*:\s*"(Failed to authenticate|OAuth [^"]*expired|Invalid API key|[^"]{0,80}/login)', re.I),
     "Claude Code", "พิมพ์ claude แล้วกด Enter จากนั้นพิมพ์ /login"),
    (re.compile(r"^(ERROR|Error):[^\n]{0,300}(401 Unauthorized|not logged in|token could not be refreshed|codex login)", re.I | re.M),
     "Codex", "พิมพ์ codex login แล้วกด Enter"),
]


def model_refused(error: str, machine: str) -> str | None:
    """Codex said the model cannot be used with this machine's account (10 Nov 2026: Top's ChatGPT account and
    gpt-6-luna, the default of Codex on that machine), or the AI tool there is not logged in (Top's Claude Code:
    "OAuth session expired"): a clear reason, and no retry (every try fails the same)."""
    for pat, tool, how in _LOGIN_GONE:
        if pat.search(error or ""):
            return (f"{tool} ในเครื่อง {machine} ยังไม่ได้ล็อกอิน หรือการล็อกอินหมดอายุ · บนเครื่องนั้น เปิด Command Prompt (Mac: Terminal) "
                    f"{how} แล้วล็อกอินด้วยบัญชีของเจ้าของเครื่อง · แล้วกดรันใหม่ · ไม่ลองซ้ำ เพราะลองกี่ครั้งก็ไม่ผ่าน\n\n" + error)
    m = _MODEL_REFUSED.search(error or "")
    if not m:
        return None
    name = next((g for g in m.groups() if g), None) or "ที่ตั้งไว้"
    return (f"โมเดล {name} ใช้กับบัญชี Codex ของเครื่อง {machine} ไม่ได้ (บัญชีนี้ไม่รองรับโมเดลนี้) · "
            "เลือกโมเดลอื่นที่ \"🤖 AI ที่ใช้รอบนี้\" ในหน้าต่างรัน หรือตั้งโมเดลในกล่อง · ไม่ลองซ้ำ เพราะลองกี่ครั้งก็ไม่ผ่าน\n\n"
            + error)


def fail(db: Database, worker: dict[str, Any], job_id: str, token: str, request_id: str,
         error: str, retryable: bool = True, kind: str | None = None, log: Any = None,
         metrics: Any = None, sources: Any = None, rolls: Any = None) -> dict[str, Any]:
    if (why := model_refused(error, str(worker.get("name") or worker.get("_id") or ""))):
        error, retryable = why, False
    kind = kind if kind in FAIL_KINDS else None
    db = on_job(db, job_id)
    lg = _clean_log(db, log)
    mt = _clean_metrics(metrics)
    src = _clean_log(db, sources)
    rl = _clean_rolls(rolls)
    fp = fingerprint({"error": error, "retryable": retryable, "kind": kind, "log": lg, "metrics": mt, "sources": src,
                      "token": sha(token)})
    # a failed try still cost time and tokens: kept apart as "lost on failed tries"
    inc: dict[str, Any] = {"wasted.tries": 1} if mt else {}
    if mt and mt["seconds"] is not None:
        inc["wasted.seconds"] = mt["seconds"]
    if mt and mt["tokens"] is not None:
        inc["wasted.tokens"] = mt["tokens"]
    if kind:
        inc[FAIL_KINDS[kind]] = 1

    def body(s):
        t = now()
        job = db.jobs.find_one(_owned_filter(job_id, worker, token), session=s)
        if not job:
            raise QueueError(409, "LEASE_LOST", "ใบจองหมดอายุหรือถูกส่งให้เครื่องอื่นแล้ว")
        again = retryable and job["attempt"] < job["max_attempts"]
        status = "READY" if again else "FAILED"
        db.jobs.update_one({"_id": job_id, "lease.token_hash": sha(token)}, {
            "$set": {"status": status, "lease": None, "updated_at": t, "error": error[:4000],
                     "not_before": t + timedelta(seconds=RETRY_BACKOFF_SECONDS * job["attempt"]),
                     **({"sources": {k: src[k] for k in ("sha256", "size")}} if src else {}),
                     **({"rolls": rl} if rl else {})},
            **({"$inc": inc} if inc else {}),
            "$push": {"history": {"$each": [{"at": t, "worker": worker["_id"], "event": "failed", "error": error[:500],
                                             **({"kind": kind} if kind else {})}],
                                  "$slice": -20},
                      **(_log_entry(job, lg, False, t)["$push"] if lg else {})}}, session=s)
        _release_counter(db, s, job)
        if status == "FAILED":
            _after_terminal(db, s, job, error)
        return {"job_id": job_id, "status": status}

    out = _with_receipt(db, worker, "fail", job_id, request_id, fp, body)
    _feed_after(db)  # what this job sent on may be waited for by another run (phase 7 item 172)
    return out


def reap_expired(db: Database, limit: int = 200) -> int:
    """Put jobs whose lease expired back in the queue (or DEAD after too many attempts)."""
    n = 0
    for f in store.busy_factories(db):  # an expired lease is a CLAIMED job
        n += _reap(f, limit)
    return n


def _reap(db: Database, limit: int) -> int:
    t = now()
    n = 0
    for job in db.jobs.find({"status": "CLAIMED", "lease.expires_at": {"$lte": t}},
                            {"_id": 1, "lease": 1}).limit(limit):
        def txn(s, job=job):
            cur = db.jobs.find_one({"_id": job["_id"], "status": "CLAIMED",
                                    "lease.token_hash": job["lease"]["token_hash"],
                                    "lease.expires_at": {"$lte": now()}}, session=s)
            if not cur:
                return 0
            dead = cur["attempt"] >= cur["max_attempts"]
            db.jobs.update_one({"_id": cur["_id"]}, {
                "$set": {"status": "DEAD" if dead else "READY", "lease": None, "updated_at": now(),
                         "not_before": now(), **({"error": "LEASE_EXPIRED"} if dead else {})},
                "$push": {"history": {"$each": [{"at": now(), "worker": cur["lease"]["worker"], "event": "lease_expired"}],
                                      "$slice": -20}}}, session=s)
            _release_counter(db, s, cur)
            if dead:
                _after_terminal(db, s, cur, "LEASE_EXPIRED: เครื่องหายไประหว่างทำ ลองครบแล้ว")
            return 1
        n += in_txn(db, txn)
    return n


def _after_terminal(db: Database, s, job: dict[str, Any], error: str = "") -> None:
    """A job gave up for good: what came in leaves by the box's ⚠ ทางของงานพัง when it has one (phase 7 item 116),
    and an "AND (all pieces)" gate waiting on it may now be able to go."""
    run = db.runs.find_one({"_id": job["run_id"]}, session=s)
    if run:
        from .gates import sweep
        compiled = _version(db, run["version_id"], s)["compiled"]
        _send_failed(db, s, run, compiled, job, error)
        sweep(db, s, run, compiled, [job["trace"]])
        if run.get("series"):
            spec = compiled["boxes"].get(job["box"]) or {}
            if ((((run["series"].get("boxes") or {}).get(job["box"])) or {}).get("good") and spec and not spec["inputs"]) \
                    or _drives(run["series"], spec, job["box"]):
                _first_box_tried(db, s, run["_id"], job["box"], 0)
            _series_after(db, s, run["_id"], compiled, job["trace"])


def _send_failed(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], job: dict[str, Any], error: str) -> None:
    """⚠ ทางของงานพัง (phase 7 item 116, owner 17 Nov 2026: "ถ้างานเสร็จไปท่อนี้ ถ้างานพังไปอีกท่อนี้ ฉันจะต้องเห็นใน
    หน้า uxui จริงๆว่ามันไหลไปไหน"): the files the job was given leave by that output, along its pipes like any piece,
    marked with why the box gave up. No such output = they stay with the failed job, as before."""
    port = (compiled["boxes"].get(job["box"]) or {}).get("on_fail")
    if not port or run.get("cancelled"):
        return
    ids = [pid for xs in (job.get("inputs") or {}).values() for pid in xs]
    pkts = {p["_id"]: p for p in db.packets.find({"_id": {"$in": ids}}, session=s)}
    hops: dict[str, int] = {}
    for p in pkts.values():
        for k, n in (p.get("hops") or {}).items():
            hops[k] = max(hops.get(k, 0), n)
    why = {"box": job["box"], "job": job["_id"], "tries": job.get("attempt") or 0, "error": (error or job.get("error") or "")[:500]}
    pieces = [{"items": p.get("items") or [],
               "data": {**(p["data"] if isinstance(p.get("data"), dict) else {}), "status": "FAILED", "failed": why}}
              for pid in ids if (p := pkts.get(pid))]
    if pieces:
        _route_outputs(db, s, run, compiled, job, {port: pieces}, hops)
        db.jobs.update_one({"_id": job["_id"]}, {"$set": {"failed_to": port}}, session=s)


def _failed_where(db: Database, compiled: dict[str, Any], job: dict[str, Any]) -> dict[str, Any] | None:
    """Where a failed job's files went (phase 7 item 116), read from the pieces themselves, so the run window says
    only what the Server has done: kept in a 📥 store (with the piece, to open it), sent to a box, or left at the box."""
    port = job.get("failed_to")
    spec = compiled["boxes"].get(job["box"]) or {}
    if not port:
        return {"port": None} if not spec.get("on_fail") else None
    names = {p["id"]: p["name"] for p in spec.get("outputs") or []}
    gates, boxes = compiled.get("gates") or {}, compiled["boxes"]
    to: list[dict[str, Any]] = []
    for p in db.packets.find({"origin.job": job["_id"], "origin.port": port, "deleted": {"$ne": True}},
                             {"sink": 1, "sink_port": 1, "kept": 1, "route": 1, "dropped": 1, "drop_reason": 1}):
        if p.get("kept") and p.get("sink_port"):
            node = p["sink_port"].split(":")[0]
            to.append({"kind": "store", "node": node, "label": (gates.get(node) or {}).get("label", node), "packet": p["_id"]})
        elif p.get("sink"):
            to.append({"kind": "here", "node": job["box"], "label": spec.get("label", job["box"]), "packet": p["_id"]})
        elif p.get("route") and not p.get("dropped"):
            node = p["route"].split(">")[1].split(":")[0]
            if (gates.get(node) or {}).get("type") == "store":
                continue  # on its way into a store: the piece kept there (above) says it
            to.append({"kind": "box" if node in boxes else "gate", "node": node,
                       "label": (boxes.get(node) or gates.get(node) or {}).get("label", node), "packet": p["_id"]})
    return {"port": port, "port_name": names.get(port, port), "to": to}


# --------------------------------------------------------------------------- views

# The screen asks for a run's status every second, from every tab that shows it: 68 queries and 125 ms for one
# run on 19 Nov 2026. Most of it (failures, pipes, gates, the golden triangle …) moves only when a job changes
# status or a piece is made, so it is kept per run with what it was worked out from (phase 7 item 147): the jobs
# per box and status, the number of pieces and the run's own settings. While those stay the same, a poll redoes
# only the picture of who works on what (live) and the time; the rest is worked out again at least every
# STATUS_FRESH seconds (a valve opened by hand moves no job).
STATUS_FRESH = 5.0
_status: dict[str, tuple[float, str, dict[str, Any]]] = {}
_status_lock = threading.Lock()


def run_status(db: Database, run_id: str) -> dict[str, Any]:
    import time
    db = on_run(db, run_id)
    run = db.runs.find_one({"_id": run_id})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    v = _version(db, run["version_id"])
    rows = list(db.jobs.aggregate([{"$match": {"run_id": run_id}},
                                   {"$group": {"_id": {"box": "$box", "status": "$status"}, "n": {"$sum": 1}}}]))
    pieces = db.packets.count_documents({"run_id": run_id})
    # what the gates hold for it: another run can take pieces from a buffer that collects across runs, which moves
    # none of this run's jobs (test g13); a group's other runs say whether this one still waits
    held = (db.gate_held.count_documents({"$or": [{"run_id": run_id}, {"runs": run_id}]}),
            db.gate_timers.count_documents({"run_id": run_id}))
    group = [_light_state(db, x["run_id"]) for x in _group_of(db, run_id)] if run.get("group") else []
    sig = _print([sorted((r["_id"]["box"], r["_id"]["status"], r["n"]) for r in rows), pieces, held, group,
                  {k: run.get(k) for k in ("held", "cancelled", "stop", "range", "workers", "group", "taken", "ai", "member", "by")},
                  {k: (run.get("series") or {}).get(k) for k in ("launched", "finished", "total", "pieces", "waiting", "targets", "wait",
                                                                 "next_in")},
                  run.get("box_n")])
    t = time.monotonic()
    with _status_lock:
        hit = _status.get(run_id)
    if hit is not None and hit[1] == sig and t - hit[0] < STATUS_FRESH:
        out = hit[2]
    else:
        out = _status_of(db, run, v, rows)
        with _status_lock:
            if len(_status) > 2000:
                _status.clear()
            _status[run_id] = (t, sig, out)
    if run.get("series"):
        # read again after the jobs: a job finishing meanwhile commits its set count with it, so the
        # numbers never show "finished" with one set short
        run = db.runs.find_one({"_id": run_id}) or run
    return {**out, "elapsed": _elapsed(db, run, out["state"]), "live": live_view(db, run_id),
            **({"series": _series_view(run, out, v["compiled"], db)} if run.get("series") else {})}


def _status_of(db: Database, run: dict[str, Any], v: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    """What run_status keeps between polls (all but live, elapsed and series)."""
    run_id = run["_id"]
    boxes: dict[str, dict[str, int]] = {}
    totals: dict[str, int] = {}
    for row in rows:
        b, st = row["_id"]["box"], row["_id"]["status"]
        boxes.setdefault(b, {})[st] = row["n"]
        totals[st] = totals.get(st, 0) + row["n"]
    # wrong AGENTS.md read receipts per box (each one was retried): a warning on the box
    for row in db.jobs.aggregate([{"$match": {"run_id": run_id, "$or": [{"read_fails": {"$gt": 0}}, {"qc_fails": {"$gt": 0}},
                                                                          {"tool_fails": {"$gt": 0}}]}},
                                  {"$group": {"_id": "$box", "n": {"$sum": "$read_fails"}, "q": {"$sum": "$qc_fails"},
                                              "t": {"$sum": "$tool_fails"}}}]):
        if row["n"]:
            boxes.setdefault(row["_id"], {})["READ_FAILS"] = row["n"]
        if row["q"]:
            boxes.setdefault(row["_id"], {})["QC_FAILS"] = row["q"]  # a QC box gave no score (each was retried)
        if row["t"]:
            boxes.setdefault(row["_id"], {})["TOOL_FAILS"] = row["t"]  # the AI tool's commands broke (item 210, retried)
    # what gave up, after how many tries, and where its files went (phase 7 item 116)
    errors = [{"box": j["box"], "label": v["compiled"]["boxes"].get(j["box"], {}).get("label", j["box"]),
               "status": j["status"], "error": (j.get("error") or "")[:1000],
               "log": _public_log((j.get("logs") or [None])[-1]), "job_id": j["_id"], "trace": j.get("trace"),
               "tries": j.get("attempt") or 0, "max": j.get("max_attempts") or 0,
               **({"went": w} if (w := _failed_where(db, v["compiled"], j)) else {})}
              for j in db.jobs.find({"run_id": run_id, "status": {"$in": ["FAILED", "DEAD"]}},
                                    {"box": 1, "status": 1, "error": 1, "logs": 1, "attempt": 1, "max_attempts": 1,
                                     "failed_to": 1, "trace": 1}).limit(5)]
    # a job that failed a try and goes again: which try is next, and why the last one failed
    retrying = [{"box": j["box"], "label": v["compiled"]["boxes"].get(j["box"], {}).get("label", j["box"]),
                 "job_id": j["_id"], "trace": j.get("trace"), "doing": j["status"] == "CLAIMED",
                 "try": (j.get("attempt") or 0) + (0 if j["status"] == "CLAIMED" else 1), "max": j.get("max_attempts") or 0,
                 "error": (j.get("error") or "")[:500],
                 **({"on_fail": (v["compiled"]["boxes"].get(j["box"]) or {}).get("on_fail")}
                    if (v["compiled"]["boxes"].get(j["box"]) or {}).get("on_fail") else {})}
                for j in db.jobs.find({"run_id": run_id, "status": {"$in": ["READY", "CLAIMED"]}, "error": {"$nin": [None, ""]}},
                                      {"box": 1, "status": 1, "error": 1, "attempt": 1, "max_attempts": 1, "trace": 1}).limit(5)]
    waiting_for = _waiting_for(db, v["compiled"], [b for b, c in boxes.items() if c.get("READY")], run.get("member"))
    # the run's pieces, counted in one look (phase 8 item 278: it was a look per number, for every page that asks)
    def many(*cond: Any) -> dict[str, Any]:
        return {"$sum": {"$cond": [{"$and": list(cond)}, 1, 0]}}
    here = {"$ne": ["$deleted", True]}
    n_of = next(iter(db.packets.aggregate([{"$match": {"run_id": run_id}}, {"$group": {
        "_id": None, "sinks": many({"$eq": ["$sink", True]}, here),
        # handed to another factory by a send gate: Output of the run too (item 209, _results), not a result kept here
        "sent": many({"$ne": [{"$type": "$sent_to"}, "missing"]}, here),
        "dropped": many({"$eq": ["$drop_reason", "HOP_LIMIT"]}),
        "out_of_range": many({"$eq": ["$drop_reason", "OUT_OF_RANGE"]}),
        # of those, the ones that are Output of the run (item 232, _results): not the ones that left by ⚠ ทางงานพัง
        "ended": many({"$eq": ["$range_end", True]}, here)}}])), {})
    sinks, sent, dropped = (n_of.get(k, 0) for k in ("sinks", "sent", "dropped"))
    waiting_joins = db.join_buffers.count_documents({"run_id": run_id})
    active = totals.get("READY", 0) + totals.get("CLAIMED", 0)

    # packets per drawn pipe: a route between two real boxes runs through one or more pipes (via)
    via: dict[str, list[str]] = {}
    for src, lst in v["compiled"]["routes"].items():
        for r in lst:
            via[f"{src}>{r['box']}:{r['port']}"] = r["via"]
    edges: dict[str, int] = {}
    for row in db.packets.aggregate([{"$match": {"run_id": run_id, "route": {"$exists": True}, "drop_reason": {"$ne": "HOP_LIMIT"}}},
                                     {"$group": {"_id": "$route", "n": {"$sum": 1}}}]):
        for eid in via.get(row["_id"], []):
            edges[eid] = edges.get(eid, 0) + row["n"]

    if run.get("cancelled") and totals.get("READY"):
        # a job finishing right as the run was cancelled may have queued one more step; sweep it
        n = db.jobs.update_many({"run_id": run_id, "status": "READY"},
                                {"$set": {"status": "CANCELLED", "updated_at": now()}}).modified_count
        totals["READY"] -= n
        totals["CANCELLED"] = totals.get("CANCELLED", 0) + n
        active = totals.get("READY", 0) + totals.get("CLAIMED", 0)
    from .gates import held_anything, run_gates
    if run.get("cancelled") and not totals.get("CLAIMED"):
        state = "cancelled"
    elif run.get("held") and not run.get("cancelled"):
        state = "stopping" if totals.get("CLAIMED") else "stopped"  # stopped by a target or by hand; HELD jobs wait
    elif active:
        state = "running"
    elif run.get("cancelled"):
        state = "cancelled"
    elif held_anything(db, run_id):
        state = "waiting"  # nothing to do right now, but gates are holding pieces (buffer, valve, AND, timer)
    elif (run.get("series") or {}).get("wait"):
        state = "waiting"  # 📡 เฝ้ากล่อง (phase 7 item 172): nothing to do right now, its boxes are watched
    elif (run.get("series") or {}).get("next_in"):
        state = "waiting"  # ⏰ เว้นระยะ (item 243): the next piece goes in when the wait is up
    else:
        state = "finished"
    if state in ("finished", "stopped") and _loop_going(run):
        state = "waiting"  # "ทำงานไปเรื่อยๆ" (item 234): between rounds, the next one starts by itself
    # several factories run as one group (phase 7 10F): the others' state; this one waits while one of them works
    # (a piece may still come through a pipe)
    group: list[dict[str, Any]] = []
    if run.get("group"):
        from .factories import group_of
        group = [{**x, "state": _light_state(db, x["run_id"])} for x in group_of(db, run_id)]
        if state == "finished" and any(x["state"] == "running" for x in group):
            state = "waiting"
    labels = v["compiled"]["boxes"]
    out_of_range = n_of.get("out_of_range", 0) if run.get("range") else 0
    ended = n_of.get("ended", 0) if out_of_range else 0
    return {
        "run_id": run_id, "version_id": run["version_id"], "name": run.get("name"), "state": state,
        "created_at": run["created_at"].isoformat(), "inputs": run.get("inputs", 0),
        "jobs": totals, "boxes": {b: {"label": labels.get(b, {}).get("label", b), **c} for b, c in boxes.items()},
        "gates": run_gates(db, run, v["compiled"]),
        "edges": edges, "results": sinks, "sent": sent, "dropped": dropped, "waiting_joins": waiting_joins,
        "errors": errors, "retrying": retrying, "waiting_for": waiting_for, "stats": box_stats(db, [run_id]),
        **({"stop": {"why": run["stop"]["why"], "how": run["stop"]["how"]}} if run.get("held") and run.get("stop") else {}),
        **({"range": {"from": run["range"]["from"], "to": run["range"]["to"], "out_of_range": out_of_range, "ended": ended,
                      # a group run has its name; the boxes ticked in "หลายกล่อง" (phase 7 item 131) only how many
                      **({"boxes": len(run["range"]["boxes"]), **({"group": run["range"]["label"]} if run["range"].get("label") else {})}
                         if run["range"].get("boxes") else {})}}
           if run.get("range") else {}),
        **({"workers": run["workers"]} if run.get("workers") else {}),
        **({"group": group} if run.get("group") else {}),
        **({"taken": run["taken"]} if run.get("taken") else {}),
        **({"ai": run["ai"]} if run.get("ai") else {}),  # the model / effort picked in the run dialog
        **({"loop": _loop_view(run)} if run.get("loop") else {}),
        # started by a team member (phase 7 item 5): runs only on their machine, with their Codex quota
        # machine = the member has set up a machine at all (no: the installer is the next step, not an icon)
        **({"by": {"member_id": run["member"], "name": run.get("by") or "",
                   "machine": _member_has_machine(db, run["member"])}} if run.get("member") else {}),
        # 🛡 started by a แอดมิน on the machines they picked: the machines' quota, not theirs
        **({"by_admin": {"member_id": run["admin"], "name": run.get("by") or ""}} if run.get("admin") else {}),
    }


def _group_of(db: Database, run_id: str) -> list[dict[str, Any]]:
    from .factories import group_of
    return group_of(db, run_id)


def _loop_view(run: dict[str, Any]) -> dict[str, Any]:
    """"ทำงานไปเรื่อยๆ" (item 234) as the run bar shows it: which round, the wait drawn and when the next starts, the
    next round once it has (the page goes on to it), why the chain ended, why a round could not start."""
    lp = run["loop"]
    return {"chain": lp["chain"], "round": lp["round"], **({"gap": lp["gap"]} if lp.get("gap") else {}),
            "going": _loop_going(run), **({"next_at": lp["next_at"].isoformat()} if lp.get("next_at") else {}),
            **{k: lp[k] for k in ("next_run", "end", "error", "wait_minutes") if lp.get(k) is not None}}


def _light_state(db: Database, run_id: str) -> str:
    """A run's state in a few reads (for the other runs of a group): running / stopped / cancelled / finished."""
    try:
        f = on_run(db, run_id)
    except QueueError:
        return "finished"
    run = f.runs.find_one({"_id": run_id}, {"held": 1, "cancelled": 1, "series.wait": 1, "series.next_in": 1}) or {}
    if run.get("cancelled"):
        return "cancelled"
    if f.jobs.find_one({"run_id": run_id, "status": {"$in": ["READY", "CLAIMED"]}}, {"_id": 1}):
        return "running"
    if run.get("held"):
        return "stopped"
    if (run.get("series") or {}).get("wait") or (run.get("series") or {}).get("next_in"):
        return "running"  # waits for what comes to its boxes (phase 7 item 172), or for its ⏰ เว้นระยะ (item 243)
    from .gates import held_anything
    return "running" if held_anything(f, run_id) else "finished"


def _member_has_machine(db: Database, member: str) -> bool:
    m = db.members.find_one({"_id": member}, {"worker_id": 1}) or {}
    return bool(m.get("worker_id") and db.workers.find_one({"_id": m["worker_id"], "revoked": {"$ne": True}}, {"_id": 1}))


def _elapsed(db: Database, run: dict[str, Any], state: str) -> float:
    """Seconds from the start of the run to now while it goes, else to when its last job ended (owner 12 Nov 2026:
    "ตรงนี้นายมีบอก token รวม แต่นายลืมบอกเวลารวมอะ")."""
    end = now()
    if state not in ("running", "waiting", "stopping"):
        # the last job that ended (a stopped run's work taken into another run later does not count)
        done = db.jobs.find_one({"run_id": run["_id"], "finished_at": {"$exists": True}}, {"finished_at": 1}, sort=[("finished_at", -1)])
        last = None if done else db.jobs.find_one({"run_id": run["_id"], "moved_to": {"$exists": False}}, {"updated_at": 1},
                                                  sort=[("updated_at", -1)])
        end = (done or {}).get("finished_at") or (last or {}).get("updated_at") or run["created_at"]
    return round(max(0.0, (end - run["created_at"]).total_seconds()), 1)


def _series_view(run: dict[str, Any], out: dict[str, Any], compiled: dict[str, Any], db: Database) -> dict[str, Any]:
    """"จำนวนและเป้าหยุด" as the run bar shows it (phase 7 item 190), in the words of the run window: at once ·
    new sets started / done (total None = on and on) · waiting pieces taken (pieces None = all) · the boxes' rows,
    with what each has done so far (started, sent on, being worked on) · the stop targets."""
    ser = run["series"]
    boxes = {}
    for b, lim in (ser.get("boxes") or {}).items():
        n = (run.get("box_n") or {}).get(b) or {}
        boxes[b] = {"label": (compiled["boxes"].get(b) or {}).get("label", b), **lim, "started": n.get("started", 0),
                    "made": n.get("made", 0), "running": ((out.get("boxes") or {}).get(b) or {}).get("CLAIMED", 0),
                    # a first box that stopped trying (item 197): this many jobs in a row sent nothing on
                    **({"gave_up": n["empty"]} if n.get("empty", 0) >= FIRST_EMPTY_STOP else {})}
    return {"conc": ser["conc"], "launched": ser.get("launched", 0), "finished": ser.get("finished", 0),
            "total": ser.get("total", 0),
            # what waited: the pieces taken so far, and how many in all (None = all that wait)
            **({"waiting": True, "taken": run.get("taken", 0), "pieces": ser.get("pieces")} if ser.get("waiting") else {}),
            # 📡 เฝ้ากล่อง (phase 7 item 172): the run bar says it is waiting, not stuck
            **({"wait": True} if ser.get("wait") else {}),
            # ⏰ เว้นระยะ (item 243): the wait asked for, and when the next piece goes in
            **({"pace": ser["pace"]} if ser.get("pace") else {}),
            **({"next_in": _aware(ser["next_in"]).isoformat(), "pace_minutes": ser.get("pace_minutes")} if ser.get("next_in") else {}),
            # 📋 the 🎫 gate's list ran out (item 262): no more asks, what was handed out goes on to the end
            **({"empty": ser["empty"]} if ser.get("empty") else {}),
            **({"boxes": boxes} if boxes else {}),
            "targets": ser.get("targets") or {}, "how": ser.get("how", "finish"),
            # the run bar's Output is what its target counts (item 259: a piece down two pipes is one)
            "results": _results(db, None, run["_id"]), "tokens": (run.get("counters") or {}).get("tokens", 0),
            "minutes": round((now() - run["created_at"]).total_seconds() / 60, 2),
            # "มีของเข้ากล่องเก็บของครบ n" (phase 7 item 239): what came into that store in this run so far
            **({"stored": _stored(db, None, [run["_id"]], st["gate"])} if (st := (ser.get("targets") or {}).get("store")) else {})}


RECENT_SECONDS = 6


def live_view(db: Database, run_id: str) -> dict[str, Any]:
    """The live picture of one run."""
    return live_of(db, [run_id])


def live_of(db: Database, run_ids: list[str]) -> dict[str, Any]:
    """Who is working on what right now, for the picture on the canvas (phase 5 D): per box the jobs being
    worked on (which machine, for how many seconds), and the jobs that finished in the last few seconds
    (the piece then flows along the pipes in that machine's colour)."""
    t = now()
    claimed: dict[str, list[dict[str, Any]]] = {}
    wids: set[str] = set()
    for j in db.jobs.find({"run_id": {"$in": run_ids}, "status": "CLAIMED"}, {"box": 1, "lease": 1, "progress": 1}).limit(2000):
        lease = j.get("lease") or {}
        w = lease.get("worker")
        since = lease.get("claimed_at")
        pr = j.get("progress") or {}
        # what the machine last said (model · effort · steps · latest step), with its age; an older try's note is not shown
        if pr.get("at") and since and pr["at"] >= since:
            pr = {**{k: v for k, v in pr.items() if k != "at"}, "age": round((t - pr["at"]).total_seconds())}
        else:
            pr = None
        claimed.setdefault(j["box"], []).append({"w": w, "s": round((t - since).total_seconds(), 1) if since else 0,
                                                 **({"p": pr} if pr else {})})
        wids.add(w)
    recent = []
    done = list(db.jobs.find({"run_id": {"$in": run_ids}, "status": "DONE", "finished_at": {"$gte": t - timedelta(seconds=RECENT_SECONDS)}},
                             {"box": 1, "lease": 1, "finished_at": 1}).sort("finished_at", -1).limit(300))
    # the ways out each one's pieces went: only those pipes show a piece flowing (owner 12 Nov 2026: "มันวิ่งไปทั้ง
    # สองเส้น … ทำให้สับสนมากว่าสรุปงานมันเสร็จหรือเสีย"); a piece that stays at the box (the run's last box, a box
    # out of the run's range, a shut valve) flows nowhere
    ports: dict[str, set[str]] = {}
    if done:
        for p in db.packets.find({"run_id": {"$in": run_ids}, "origin.job": {"$in": [j["_id"] for j in done]},
                                  "sink": {"$ne": True}, "drop_reason": {"$nin": ["OUT_OF_RANGE", "VALVE_CLOSED", BOX_FULL]}},
                                 {"origin": 1}):
            o = p.get("origin") or {}
            ports.setdefault(o.get("job"), set()).add(o.get("port"))
    for j in done:
        w = (j.get("lease") or {}).get("worker")
        recent.append({"id": j["_id"], "box": j["box"], "w": w, "ago": round((t - j["finished_at"]).total_seconds(), 2),
                       "ports": sorted(ports.get(j["_id"], set()) - {None})})
        wids.add(w)
    names = {w["_id"]: w["name"] for w in db.workers.find({"_id": {"$in": [w for w in wids if w]}}, {"name": 1})}
    return {"claimed": claimed, "recent": recent, "workers": names}


def _spread(row: dict[str, Any], key: str) -> dict[str, Any] | None:
    n = row.get(f"{key}_n") or 0
    if not n:
        return None
    r = lambda x: round(x, 2) if isinstance(x, float) else x  # noqa: E731
    return {"avg": r(row[f"{key}_avg"]), "min": r(row[f"{key}_min"]), "max": r(row[f"{key}_max"]), "n": n}


FAIL_BELOW = 50  # a QC score under this = the piece was thrown out ("งานเสีย")


def box_stats(db: Database, run_ids: list[str]) -> dict[str, dict[str, Any]]:
    """Golden triangle per box over these runs: time and tokens of finished jobs (average / lowest / highest),
    the scores QC boxes gave to the pieces the box made ("score"), the scores a QC box gave ("given"),
    and what failed tries cost ("wasted")."""
    if not run_ids:
        return {}
    match: dict[str, Any] = {"run_id": run_ids[0]} if len(run_ids) == 1 else {"run_id": {"$in": run_ids}}
    # a piece someone deleted (phase 7 10E) no longer counts: neither the job that made it nor its score
    match["stats_off"] = {"$ne": True}
    # numbers the owner cleared from the box (phase 7 item 77) no longer count either; the pieces stay
    match["stats_cleared"] = {"$ne": True}
    pmatch = {**match, "deleted": {"$ne": True}}
    del pmatch["stats_off"]
    out: dict[str, dict[str, Any]] = {}

    def spread(field: str, key: str) -> dict[str, Any]:
        # $avg / $min / $max skip missing and null values (e.g. tokens an AI tool did not report)
        num = {"$cond": [{"$isNumber": f"${field}"}, 1, 0]}
        return {f"{key}_avg": {"$avg": f"${field}"}, f"{key}_min": {"$min": f"${field}"},
                f"{key}_max": {"$max": f"${field}"}, f"{key}_n": {"$sum": num}}

    for row in db.jobs.aggregate([{"$match": {**match, "status": "DONE", "metrics": {"$exists": True}}},
                                  {"$group": {"_id": "$box", **spread("metrics.seconds", "s"), **spread("metrics.tokens", "t"),
                                              "t_sum": {"$sum": "$metrics.tokens"}}}]):
        b = out.setdefault(row["_id"], {})
        b["seconds"], b["tokens"] = _spread(row, "s"), _spread(row, "t")
        if b["tokens"]:
            b["tokens"]["sum"] = row["t_sum"]
    for row in db.jobs.aggregate([{"$match": {**match, "score": {"$exists": True}}},
                                  {"$group": {"_id": "$box", **spread("score", "g")}}]):
        out.setdefault(row["_id"], {})["given"] = _spread(row, "g")
    for row in db.packets.aggregate([{"$match": {**pmatch, "score": {"$exists": True}, "origin.box": {"$exists": True}}},
                                     {"$group": {"_id": "$origin.box", **spread("score", "q"),
                                                 "failed": {"$sum": {"$cond": [{"$lt": ["$score", FAIL_BELOW]}, 1, 0]}}}}]):
        b = out.setdefault(row["_id"], {})
        b["score"] = _spread(row, "q")
        # fail rate: pieces of this box the next box checked and threw out (score under FAIL_BELOW)
        b["checked"] = {"n": row["q_n"], "failed": row["failed"]}
    for row in db.jobs.aggregate([{"$match": {**match, "wasted": {"$exists": True}}},
                                  {"$group": {"_id": "$box", "tries": {"$sum": "$wasted.tries"},
                                              "seconds": {"$sum": "$wasted.seconds"}, "tokens": {"$sum": "$wasted.tokens"}}}]):
        out.setdefault(row["_id"], {})["wasted"] = {"tries": row["tries"], "seconds": round(row["seconds"] or 0, 2),
                                                    "tokens": row["tokens"] or 0}
    return out


def flow_stats(db: Database, name: str) -> dict[str, Any]:
    """box_stats over every run of the flow with this name (all versions): the "สะสมทุกรอบ" view."""
    f = store.for_flow(db, name, create=False)
    if f is None:
        return {"name": name, "runs": 0, "stats": {}}
    run_ids = [r["_id"] for r in f.runs.find({}, {"_id": 1})]  # its own database: every run is of this factory
    return {"name": name, "runs": len(run_ids), "stats": box_stats(f, run_ids)}


BUSY = ["READY", "CLAIMED", "HELD"]  # a job still to finish: clearing leaves it, so what it does later counts


def _avg(xs: list[Any]) -> float | None:
    xs = [x for x in xs if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return round(sum(xs) / len(xs), 2) if xs else None


def box_rounds(db: Database, name: str, box: str, jobs_per_run: int = 60) -> dict[str, Any]:
    """What one box used in each run of the flow (phase 7 item 77, owner 14 Nov 2026: "เวลาเฉลี่ย / token ตรงแถบล่าง
    นั่นอะ ควรกดเข้าไปดูได้ว่าแต่ละรอบใช้เท่าไหร่ และสามารถกดล้างได้"): newest run first, its averages the way the box's
    line counts them (box_stats), and its jobs one by one (time · tokens · score)."""
    f = store.for_flow(db, name, create=False)
    if f is None:
        return {"box": box, "runs": [], "cleared": 0, "removed": 0}
    off = {"stats_off": {"$ne": True}, "stats_cleared": {"$ne": True}}
    jobs = list(f.jobs.find({"box": box, **off, "$or": [{"status": "DONE", "metrics": {"$exists": True}},
                                                        {"score": {"$exists": True}}, {"wasted": {"$exists": True}}]},
                            {"run_id": 1, "status": 1, "metrics": 1, "score": 1, "wasted": 1, "finished_at": 1})
                .sort("finished_at", -1).limit(5000))
    got: dict[str, list[Any]] = {}  # job -> the scores the next (QC) box gave its pieces
    run_scores: dict[str, list[Any]] = {}  # run -> those scores, counted as box_stats counts them (by the piece)
    for p in f.packets.find({"origin.box": box, "score": {"$exists": True}, "deleted": {"$ne": True},
                             "stats_cleared": {"$ne": True}}, {"origin": 1, "score": 1, "run_id": 1}).limit(20000):
        got.setdefault((p.get("origin") or {}).get("job"), []).append(p.get("score"))
        run_scores.setdefault(p.get("run_id"), []).append(p.get("score"))
    order = {r["_id"]: (i + 1, r) for i, r in enumerate(f.runs.find({}, {"created_at": 1}).sort("created_at", 1))}
    by_run: dict[str, list[dict[str, Any]]] = {}
    for j in jobs:
        by_run.setdefault(j["run_id"], []).append(j)
    for rid in run_scores:  # a run whose jobs no longer count (their pieces were deleted) still shows its scores
        by_run.setdefault(rid, [])
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)  # noqa: E731
    out = []
    for rid, js in by_run.items():
        n, r = order.get(rid, (None, {}))
        done = [j for j in js if j.get("status") == "DONE" and j.get("metrics")]
        secs = [x for x in ((j["metrics"] or {}).get("seconds") for j in done) if num(x)]
        toks = [x for x in ((j["metrics"] or {}).get("tokens") for j in done) if num(x)]
        given = [j.get("score") for j in js if "score" in j]
        scores = run_scores.get(rid, [])
        w = [j["wasted"] for j in js if j.get("wasted")]
        out.append({
            "run_id": rid, "n": n,
            "at": r["created_at"].isoformat() if r.get("created_at") else None,
            "jobs": len(done), "seconds": _avg(secs), "seconds_sum": round(sum(secs), 2) if secs else None,
            "tokens": _avg(toks) if any(t > 0 for t in toks) else None, "tokens_sum": sum(toks) if any(t > 0 for t in toks) else None,
            "score": _avg(scores), "given": _avg(given),
            **({"wasted": {"tries": sum(x.get("tries") or 0 for x in w), "seconds": round(sum(x.get("seconds") or 0 for x in w), 2),
                           "tokens": sum(x.get("tokens") or 0 for x in w)}} if w else {}),
            "list": [{"id": j["_id"], "at": j["finished_at"].isoformat() if j.get("finished_at") else None,
                      "status": j.get("status"), "seconds": (j.get("metrics") or {}).get("seconds"),
                      "tokens": (j.get("metrics") or {}).get("tokens"), "given": j.get("score"),
                      "score": _avg(got.get(j["_id"], []))} for j in js[:jobs_per_run]],
            "more": max(0, len(js) - jobs_per_run),
        })
    out.sort(key=lambda x: x["at"] or "", reverse=True)
    # "รอบที่" counts only the runs this box still shows, oldest = 1 (owner 29 Nov 2026: "ถ้าเคลียแล้วก็ให้มันเริ่มรอบ
    # 1 ใหม่สิ"): after ล้าง the next run is รอบที่ 1 again, not its place among every run the factory ever made
    for i, x in enumerate(reversed(out)):
        x["n"] = i + 1
    cleared = f.jobs.count_documents({"box": box, "stats_cleared": True})
    # jobs whose pieces someone deleted from the box (10E): their time / tokens left the numbers then
    removed = f.jobs.count_documents({"box": box, "stats_off": True, "stats_cleared": {"$ne": True}})
    return {"box": box, "runs": out, "cleared": cleared, "removed": removed}


def clear_box_stats(db: Database, name: str, box: str, run_id: Any) -> dict[str, Any]:
    """Clear a box's time · tokens · score (one run by its id, or every run: stock.ALL): the jobs and pieces stay,
    they only stop counting in the box's line and card. A job still to finish is left, so what it does next counts.
    No run given is a mistake in the caller, not "every run" (phase 7 item 124)."""
    from .stock import ALL
    if run_id is not ALL and not (isinstance(run_id, str) and run_id):
        raise TypeError("run_id: a run id, or stock.ALL")
    f = store.for_flow(db, name, create=False)
    if f is None:
        raise QueueError(404, "FLOW_NOT_FOUND", "ไม่พบโรงงานนี้")
    one = {} if run_id is ALL else {"run_id": run_id}
    n = f.jobs.update_many({"box": box, **one, "status": {"$nin": BUSY}, "stats_cleared": {"$ne": True}},
                           {"$set": {"stats_cleared": True}}).modified_count
    f.packets.update_many({"origin.box": box, **one, "score": {"$exists": True}, "stats_cleared": {"$ne": True}},
                          {"$set": {"stats_cleared": True}})
    return {"cleared": n}


def unclear_box_stats(db: Database, name: str, box: str) -> dict[str, Any]:
    """Bring back what was cleared from a box (every run)."""
    f = store.for_flow(db, name, create=False)
    if f is None:
        raise QueueError(404, "FLOW_NOT_FOUND", "ไม่พบโรงงานนี้")
    ids = f.jobs.distinct("_id", {"box": box, "stats_cleared": True})
    n = f.jobs.update_many({"_id": {"$in": ids}}, {"$unset": {"stats_cleared": ""}}).modified_count
    # only the pieces of jobs still here: a piece whose job was deleted for good (purge_box_stats) keeps its mark,
    # so its score never comes back without the job
    f.packets.update_many({"origin.job": {"$in": ids}, "stats_cleared": True}, {"$unset": {"stats_cleared": ""}})
    return {"restored": n}


def purge_box_stats(db: Database, name: str, box: str) -> dict[str, Any]:
    """🗑 ลบถาวร (owner 4 Dec 2026: "ถ้าฉันกดลบถาวร มันจะหายไปจาก db ไปเลย"): delete for good the jobs whose numbers
    were cleared from this box, so they can no longer be brought back. A job still to finish, or of a run still going,
    is left. The pieces stay and keep their mark (their score never counts again); the job logs go with the sweep of
    stored files nothing names."""
    f = store.for_flow(db, name, create=False)
    if f is None:
        raise QueueError(404, "FLOW_NOT_FOUND", "ไม่พบโรงงานนี้")
    going = f.jobs.distinct("run_id", {"status": {"$in": BUSY}})
    n = f.jobs.delete_many({"box": box, "stats_cleared": True, "status": {"$nin": BUSY},
                            "run_id": {"$nin": going}}).deleted_count
    return {"deleted": n, "left": f.jobs.count_documents({"box": box, "stats_cleared": True})}


def _public_log(e: dict[str, Any] | None) -> dict[str, Any] | None:
    if not e:
        return None
    return {"attempt": e.get("attempt"), "ok": e.get("ok"), "sha256": e["sha256"], "size": e.get("size", 0),
            "truncated": bool(e.get("truncated")), "at": e["at"].isoformat() if e.get("at") else None}


def _online_offers(db: Database, online_seconds: int = 20, member: str | None = None) -> list[set[str]]:
    """What the machines online can do: for a member's run only that member's machine counts, for the owner's
    runs only the owner's machines (phase 7: a member's machine never takes the owner's work)."""
    t = now()
    return [set(worker_tags(w.get("tags") or [], w.get("py") or []))
            for w in db.workers.find({"last_seen": {"$gte": t - timedelta(seconds=online_seconds)}, "member": member},
                                     {"tags": 1, "py": 1})]


def _waiting_for(db: Database, compiled: dict[str, Any], box_ids: list[str], member: str | None = None) -> list[dict[str, Any]]:
    """Boxes with queued jobs that no machine online right now can take: what is missing
    (an AI tool, a tag, or a Python package py:<name>), counted against the machine that is closest."""
    if not box_ids:
        return []
    offers = _online_offers(db, member=member)
    out = []
    for b in box_ids:
        spec = compiled["boxes"].get(b) or {}
        if (spec.get("executor") or {}).get("type") == "combine":
            continue  # 📋 the Server does it, it waits for no machine (item 250)
        need = set(spec.get("requires") or [])
        if member and not offers:  # the member's own machine is off: their work waits for it, nowhere else
            out.append({"box": b, "label": spec.get("label", b), "missing": sorted(need), "machines": 0})
            continue
        if not need or any(need <= o for o in offers):
            continue
        missing = min((sorted(need - o) for o in offers), key=len) if offers else sorted(need)
        out.append({"box": b, "label": spec.get("label", b), "missing": missing, "machines": len(offers)})
    return out


def run_rolls(db: Database, run_id: str) -> list[dict[str, Any]]:
    """What the random controls of each box's control panel rolled in a run, against what was set:
    e.g. ข่าวคริปโต ติด 12 · ไม่ติด 38 (ตั้งไว้ 30%). Counted once per job (its last try)."""
    db = on_run(db, run_id)
    run = db.runs.find_one({"_id": run_id})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    boxes = _version(db, run["version_id"])["compiled"]["boxes"]
    from .panelstore import load_json
    out = []
    for bid, b in boxes.items():
        ref = (b.get("executor") or {}).get("built")
        if not isinstance(ref, dict):
            continue
        slots = [s for s in (load_json(db, ref).get("slots") or [])]
        if not slots:
            continue
        counts: dict[str, dict[str, int]] = {}
        jobs = 0
        for j in db.jobs.find({"run_id": run_id, "box": bid, "rolls": {"$exists": True}}, {"rolls": 1}):
            jobs += 1
            for cid, res in (j.get("rolls") or {}).items():
                counts.setdefault(cid, {})
                counts[cid][res] = counts[cid].get(res, 0) + 1
        controls = []
        for s in slots:
            set_to = ({"ติด": s["chance"], "ไม่ติด": 100 - s["chance"]} if s["type"] == "chance"
                      else _shares({o["label"]: o["weight"] for o in s["options"]}))
            controls.append({"id": s["control"], "name": s["name"], "type": s["type"], "set": set_to,
                             "counts": counts.get(s["control"], {})})
        out.append({"box": bid, "label": b["label"], "jobs": jobs, "controls": controls})
    return out


def _shares(weights: dict[str, float]) -> dict[str, float]:
    total = sum(weights.values()) or 1
    return {k: round(v * 100 / total, 1) for k, v in weights.items()}


def job_logs(db: Database, run_id: str, per_box: int = 30) -> list[dict[str, Any]]:
    """log.txt of the jobs in a run (what each script / agent printed), newest first, per box."""
    db = on_run(db, run_id)
    run = db.runs.find_one({"_id": run_id})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    boxes = _version(db, run["version_id"])["compiled"]["boxes"]
    out = []
    for bid, b in boxes.items():
        q = {"run_id": run_id, "box": bid, "logs.0": {"$exists": True}}
        total = db.jobs.count_documents(q)
        if not total:
            continue
        jobs = []
        for j in db.jobs.find(q, {"logs": 1, "status": 1, "trace": 1, "sources": 1}).sort("updated_at", -1).limit(per_box):
            jobs.append({"job_id": j["_id"], "trace": j["trace"], "status": j["status"],
                         "logs": [_public_log(e) for e in reversed(j.get("logs") or [])],
                         **({"sources": j["sources"]} if j.get("sources") else {})})
        out.append({"box": bid, "label": b["label"], "total": total, "jobs": jobs})
    return out


MADE_SHOWN = 200   # pieces of one job in a box_jobs answer, of each kind (a box that splits its work can make many)
DATA_SHOWN = 4000  # characters of a piece's data, as JSON text


def box_jobs(db: Database, run_id: str, box: str, trace: str | None = None, status: str | None = None,
             limit: int = 20) -> dict[str, Any]:
    """ตัวอ่านผลกล่อง (item 189, for the session that tunes the news factory: "งานนี้ได้รับอะไร ตอบอะไร แล้วชิ้นงานออกทาง
    ไหน"): the jobs of one box in one run, each on its own (one piece can go through a box twice: two jobs, one trace).
    Read only, and only stored facts: the files each job got by input, every try kept (its log.txt, why it failed as
    the Server kept it), the model / effort the machine last said and the one picked at ▶, and every piece it made, by
    which output and where it is now (the files of a failed job sent on by ⚠ ทางของงานพัง too), apart from the copies
    of them gates passed on after (Codex letter 21: "ส่งออก" twice for one piece read as two). No file contents:
    each file is fetched by its sha256. trace = the whole trace or its end; status, limit as BoxJobsQuery says."""
    f = on_run(db, run_id)
    run = f.runs.find_one({"_id": run_id}, {"version_id": 1, "ai": 1})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    boxes = _version(f, run["version_id"])["compiled"]["boxes"]
    spec = boxes.get(box)
    if spec is None:
        raise QueueError(404, "BOX_NOT_IN_RUN", f"รอบรันนี้ไม่มีกล่อง {box}")
    query: dict[str, Any] = {"run_id": run_id, "box": box}
    if trace:
        query["trace"] = {"$regex": re.escape(trace) + "$"}
    if status:
        query["status"] = status
    total = f.jobs.count_documents(query)
    jobs = list(f.jobs.find(query, {"trace": 1, "status": 1, "attempt": 1, "max_attempts": 1, "created_at": 1,
                                    "updated_at": 1, "finished_at": 1, "lease": 1, "error": 1, "logs": 1, "history": 1,
                                    "progress": 1, "metrics": 1, "wasted": 1, "inputs": 1, "failed_to": 1, "sources": 1,
                                    "ai_lock": 1})
                .sort([("created_at", 1), ("_id", 1)]).limit(limit))
    ins = {p["id"]: p.get("name") or p["id"] for p in spec.get("inputs") or []}
    outs = {p["id"]: p.get("name") or p["id"] for p in spec.get("outputs") or []}
    given = {p["_id"]: p for p in f.packets.find(
        {"run_id": run_id, "_id": {"$in": [i for j in jobs for ids in (j.get("inputs") or {}).values() for i in ids]}},
        {"items": 1, "data": 1})}
    left = _reader_from_box(box)

    def pieces(jid: str, direct: bool) -> tuple[list[dict[str, Any]], int]:
        """What left the box itself (direct), or what gates passed on after it: at most MADE_SHOWN loaded, and how many."""
        q = {"run_id": run_id, "origin.job": jid, **(left if direct else {"$nor": left["$or"]})}
        return (list(f.packets.find(q).sort([("created_at", 1), ("_id", 1)]).limit(MADE_SHOWN)),
                f.packets.count_documents(q))
    iso = lambda t: t.isoformat() if isinstance(t, datetime) else None  # noqa: E731
    out = []
    for j in jobs:
        port_of = {pid: port for port, ids in (j.get("inputs") or {}).items() for pid in ids}
        made, made_total = pieces(j["_id"], True)
        onward, onward_total = pieces(j["_id"], False)
        out.append({
            "job_id": j["_id"], "trace": j.get("trace"), "status": j["status"],
            "attempt": j.get("attempt") or 0, "max_attempts": j.get("max_attempts") or 0,
            "created_at": iso(j.get("created_at")), "claimed_at": iso((j.get("lease") or {}).get("claimed_at")),
            "finished_at": iso(j.get("finished_at")), "updated_at": iso(j.get("updated_at")),
            "metrics": j.get("metrics"), "wasted": j.get("wasted"),
            "error": _reader_error(j),
            "tries": _reader_tries(j),
            "events": [{"at": iso(h.get("at")), "event": h.get("event"),
                        **({"error": h["error"]} if h.get("error") else {}), **({"kind": h["kind"]} if h.get("kind") else {})}
                       for h in j.get("history") or []],
            "ran_with": {"reported": ({k: v for k, v in j["progress"].items() if k in ("model", "effort")}
                                      | {"at": iso(j["progress"].get("at"))}) if j.get("progress") else None,
                         "picked": j.get("ai_lock") or run.get("ai"), **({"locked": True} if j.get("ai_lock") else {})},
            # a piece may carry its words in data with no file (Codex letter 20): data comes with the files
            "got": [{"port": port_of.get(pid), "port_name": ins.get(port_of.get(pid), port_of.get(pid)), "packet": pid,
                     **({"items": [_reader_item(it) for it in given[pid].get("items") or []], **_reader_data(given[pid])} if pid in given
                        else {"items": [], "missing": True})}
                    for pid in port_of],
            "made": [_reader_piece(p, outs, j.get("failed_to")) for p in made], "made_total": made_total,
            # the same pieces further on: copies a gate (valve, 📥 store, AND …) made of them, to see where they went
            "onward": [_reader_piece(p, outs, j.get("failed_to")) for p in onward], "onward_total": onward_total,
            "failed_to": j.get("failed_to"),
            **({"sources": j["sources"]} if j.get("sources") else {}),
        })
    return {"run_id": run_id, "box": box, "label": spec.get("label") or box, "total": total, "shown": len(out),
            "more": total > len(out), "logs_kept": LOGS_KEPT, "jobs": out}


def _reader_from_box(box: str) -> dict[str, Any]:
    """A packet that left this box itself: its pipe, its place as a result or the pipe it was dropped on starts with
    "<box>:" (a copy a gate made starts with the gate's id; queue.send, keep, _route_outputs)."""
    start = {"$regex": "^" + re.escape(box + ":")}
    return {"$or": [{"route": start}, {"sink_port": start}, {"drop_route": start}]}


def _reader_item(it: dict[str, Any]) -> dict[str, Any]:
    return {"name": it.get("name"), "sha256": it.get("sha256"), "size": it.get("size")}


def _reader_error(j: dict[str, Any]) -> dict[str, Any] | None:
    """Why the job's last failed try failed, as the Server kept it (job.error, up to 4000 characters; the worker cuts
    a box's rules' refusal shorter before that), and which try that was when its log tells (fail() stamps the log
    and the history line of a failed try with the same time, and that line keeps the reason's first 500 characters:
    both have to agree, or attempt is None · Codex letter 21: a try that failed, then one whose machine was gone for
    good, LEASE_EXPIRED, was told as the first try's). earlier_try: a later try came after it (the job then
    passed, or goes again), so the job is not failing for this reason now (Codex letter 20)."""
    text = j.get("error")
    if not text:
        return None
    last = next((h for h in reversed(j.get("history") or []) if h.get("event") == "failed"), None)
    if last and last.get("error") != text[:500]:
        last = None  # the reason came from something else (reap_expired: LEASE_EXPIRED), not from this failed try
    log = next((e for e in j.get("logs") or [] if last and e.get("at") == last.get("at")), None) if last else None
    n = log.get("attempt") if log else None
    later = j["status"] in ("DONE", "CLAIMED") or (n is not None and n < (j.get("attempt") or 0))
    return {"text": text, "attempt": n, "cut_at_server": len(text) >= 4000, "earlier_try": later}


def _reader_tries(j: dict[str, Any]) -> list[dict[str, Any]]:
    """Every try of the job, 1 … attempt: its log.txt when the Server still keeps it (the last LOGS_KEPT), and why it
    failed when the history still says (500 characters there; the whole kept text is error)."""
    fails = {h["at"]: h for h in j.get("history") or [] if h.get("event") == "failed" and h.get("at")}
    logs = {e.get("attempt"): e for e in j.get("logs") or []}
    out = []
    for n in range(1, (j.get("attempt") or 0) + 1):
        e = logs.get(n)
        h = fails.get(e.get("at")) if e else None
        out.append({"attempt": n, "ok": e.get("ok") if e else None, "log": _public_log(e),
                    **({"error": h.get("error"), **({"kind": h["kind"]} if h.get("kind") else {})} if h else {})})
    return out


def _reader_data(p: dict[str, Any]) -> dict[str, Any]:
    """A piece's data as JSON text, cut at DATA_SHOWN characters."""
    text = json.dumps(p.get("data"), ensure_ascii=False, default=str)
    return {"data": text[:DATA_SHOWN], "data_cut": len(text) > DATA_SHOWN}


def _reader_piece(p: dict[str, Any], outs: dict[str, str], failed_to: str | None) -> dict[str, Any]:
    """One piece a job made: by which output, its files, its data (cut), and where it is now."""
    o = p.get("origin") or {}
    where = {k: p[k] for k in ("route", "sink_port", "drop_route", "drop_reason") if p.get(k)}
    flags = [k for k in ("sink", "kept", "dropped", "deleted") if p.get(k)]
    return {"packet": p["_id"], "port": o.get("port"), "port_name": outs.get(o.get("port"), o.get("port")),
            "on_fail": bool(failed_to) and o.get("port") == failed_to,
            "items": [_reader_item(it) for it in p.get("items") or []], **_reader_data(p),
            "where": {**where, **({"flags": flags} if flags else {})},
            "at": p["created_at"].isoformat() if isinstance(p.get("created_at"), datetime) else None}


def read_checks(db: Database, run_id: str) -> list[dict[str, Any]]:
    """Read receipts of every Agent box in a run: jobs that passed, wrong receipts (retried), last reason."""
    db = on_run(db, run_id)
    run = db.runs.find_one({"_id": run_id})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    boxes = _version(db, run["version_id"])["compiled"]["boxes"]
    out = []
    for bid, b in boxes.items():
        if (b.get("executor") or {}).get("type") not in ("agent", "agent-python"):
            continue
        passed, wrong, last = 0, 0, None
        for j in db.jobs.find({"run_id": run_id, "box": bid}, {"read_check": 1, "read_fails": 1, "history": 1}):
            passed += 1 if (j.get("read_check") or {}).get("ok") else 0
            wrong += j.get("read_fails") or 0
            for h in j.get("history") or []:
                if h.get("kind") == "READ_CHECK" and (last is None or h["at"] > last["at"]):
                    last = h
        out.append({"box": bid, "label": b["label"], "passed": passed, "wrong": wrong,
                    "last_wrong": last["error"] if last else None})
    return out


def cancel_run(db: Database, run_id: str) -> dict[str, Any]:
    db = on_run(db, run_id)
    cur = db.runs.find_one({"_id": run_id}, {"_id": 1, "loop.chain": 1})
    if cur:  # "ทำงานไปเรื่อยๆ" (item 234): the chain ends, its last round is the one cancelled
        run_id = _end_loop(db, cur, "ยกเลิกรอบแล้ว")
    run = db.runs.find_one_and_update({"_id": run_id}, {"$set": {"cancelled": True, "cancelled_at": now()}})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    r = db.jobs.update_many({"run_id": run_id, "status": {"$in": ["READY", "HELD"]}},
                            {"$set": {"status": "CANCELLED", "lease": None, "updated_at": now()}})
    # the jobs being worked on stop too: the machine's next heartbeat is refused and it kills the work (10 Nov
    # 2026: a cancelled run's job went on for another minute and came back DONE)
    working = 0
    for job in list(db.jobs.find({"run_id": run_id, "status": "CLAIMED"})):
        w = db.jobs.update_one({"_id": job["_id"], "status": "CLAIMED"}, {
            "$set": {"status": "CANCELLED", "lease": None, "updated_at": now()},
            "$push": {"history": {"$each": [{"at": now(), "worker": (job.get("lease") or {}).get("worker"), "event": "cancelled"}],
                                  "$slice": -20}}})
        if w.modified_count:
            in_txn(db, lambda s, j=job: _release_counter(db, s, j))
            working += 1
    db.join_buffers.delete_many({"run_id": run_id})
    from .gates import forget_run
    forget_run(db, run_id)
    return {"run_id": run_id, "cancelled_jobs": r.modified_count + working}


def list_runs(db: Database, limit: int = 20) -> list[dict[str, Any]]:
    runs = [r for f in store.all_factories(db) for r in f.runs.find().sort("created_at", -1).limit(limit)]
    runs.sort(key=lambda r: r["created_at"], reverse=True)
    return [{"run_id": r["_id"], "name": r.get("name"), "created_at": r["created_at"].isoformat(),
             "inputs": r.get("inputs", 0), "cancelled": bool(r.get("cancelled")),
             **({"by": r.get("by") or ""} if r.get("member") or r.get("admin") else {})}
            for r in runs[:limit]]


def server_started_run(db: Database, flow: str) -> dict[str, Any] | None:
    """The newest run of this factory that the Server started by itself (pieces came in from another factory,
    or the clock's time came) and that is still going, so the owner's layout page can show its run bar.
    A team member's runs are theirs: not shown here."""
    f = store.for_flow(db, flow, create=False)
    if f is None:
        return None
    for r in f.runs.find({"name": flow, "trigger": {"$exists": True}, "member": {"$exists": False},
                          "cancelled": {"$ne": True}}, {"trigger": 1, "created_at": 1}).sort("created_at", -1).limit(5):
        if _light_state(db, r["_id"]) == "running":
            t = r.get("trigger") or {}
            return {"run_id": r["_id"], "created_at": r["created_at"].isoformat(),
                    "why": "inbox" if t.get("inbox") else "clock" if t.get("clock") else "other"}
    return None


GOING_MAX = 10  # runs of one factory told to a page: it asks about each every second or two


def going_runs(db: Database, flow: str, member: str | None = None) -> list[dict[str, Any]]:
    """Every run of this factory that goes now, whoever pressed ▶ (phase 8 item 275, owner 14 Dec 2026: "อยากให้ตอน
    กดรันงาน คนอื่นก็มองเห็นเส้น มองเห็นหลอดการทำงานด้วย"): a page knew only the runs started in that very browser.
    Oldest first, the newest GOING_MAX of them: {run_id, created_at, who, mine}. who = the member's name, "Server"
    (clock, inbox) or "หัวหน้า" · mine = pressed by the one asking (member = a team member's id, None = the owner).

    Goes = a job of it waits for a machine or is worked on, a gate's clock will send a piece on, or it starts work by
    itself (📡 เฝ้ากล่อง, ⏰ เว้นระยะ, "ทำงานไปเรื่อยๆ"). A run with only pieces kept at a gate, or stopped with work
    left, moves nothing: left out, else old ones would stay on everybody's board for good."""
    f = store.for_flow(db, flow, create=False)
    if f is None:
        return []
    active = set(f.jobs.distinct("run_id", {"status": {"$in": ["READY", "CLAIMED"]}}))
    timed = set(f.gate_timers.distinct("run_id"))
    rows = [r for r in f.runs.find(
        {"name": flow, "cancelled": {"$ne": True}, "$or": [
            {"_id": {"$in": sorted(active | timed)}}, {"series.wait": {"$exists": True}}, {"series.next_in": {"$exists": True}},
            {"loop": {"$exists": True}, "loop.next_run": None}]},
        {"created_at": 1, "held": 1, "stop": 1, "series.wait": 1, "series.next_in": 1, "loop.done": 1, "loop.chain": 1,
         "member": 1, "admin": 1, "by": 1, "trigger": 1}).sort("created_at", -1)
        if r["_id"] in active or _loop_going(r)
        or (not r.get("held") and (r["_id"] in timed or (r.get("series") or {}).get("wait") or (r.get("series") or {}).get("next_in")))]
    return [{"run_id": r["_id"], "created_at": r["created_at"].isoformat(),
             "who": (r.get("by") or "ทีม") if r.get("member") or r.get("admin") else "Server" if r.get("trigger") else "หัวหน้า",
             "mine": member in (r.get("member"), r.get("admin")) if member else not (r.get("member") or r.get("admin"))}
            for r in reversed(rows[:GOING_MAX])]


def list_workers(db: Database, online_seconds: int = 20) -> list[dict[str, Any]]:
    t = now()
    out = []
    busy_by: dict[str, int] = {}
    for f in store.busy_factories(db):
        for r in f.jobs.aggregate([{"$match": {"status": "CLAIMED"}}, {"$group": {"_id": "$lease.worker", "n": {"$sum": 1}}}]):
            busy_by[r["_id"]] = busy_by.get(r["_id"], 0) + r["n"]
    for w in db.workers.find({"revoked": {"$ne": True}}).sort("created_at", 1).limit(200):
        seen = w.get("last_seen")
        out.append({"worker_id": w["_id"], "name": w["name"], "tags": w.get("tags", []), "py": w.get("py") or [],
                    # its own setting, or more while a run asks for more at once (want_slots)
                    "slots": max(w.get("slots", 1), busy_by.get(w["_id"], 0)),
                    "busy": busy_by.get(w["_id"], 0), "online": bool(seen and (t - seen).total_seconds() < online_seconds),
                    "last_seen": seen.isoformat() if seen else None,
                    "approved": bool(w.get("approved")), "paused": bool(w.get("paused")), "local": bool(w.get("local")),
                    # a team member's machine: only works on runs that member starts (phase 7 item 2)
                    **({"member": {"member_id": w["member"], "name": w.get("member_name") or ""}} if w.get("member") else {}),
                    "created_at": w["created_at"].isoformat() if w.get("created_at") else None})
    return out


def run_results(db: Database, run_id: str, limit: int = 1000, box: str | None = None) -> list[dict[str, Any]]:
    """What came out of the flow's ends; or, with box, everything that box made in this run, wherever it went
    (owner 9 Nov 2026: the work of every station can be looked at, not only of the last one)."""
    db = on_run(db, run_id)
    query: dict[str, Any] = {"run_id": run_id, "origin.box": box} if box else {"run_id": run_id, "sink": True}
    query["deleted"] = {"$ne": True}  # thrown away from the box it sat at (phase 7 10E)
    pkts = list(db.packets.find(query).sort("created_at", 1).limit(limit))
    # every piece carries the time and tokens of the job that made it, and its score (golden triangle)
    jobs = {j["_id"]: j for j in db.jobs.find({"_id": {"$in": list({(p.get("origin") or {}).get("job") for p in pkts} - {None})}},
                                               {"metrics": 1, "score": 1, "sources": 1, "box": 1, "inputs": 1})}
    # with box: the files each job got, so the editor can show what this box itself added to them
    got: dict[str, list[dict[str, Any]]] = {}
    if box:
        ids = [i for j in jobs.values() for ids in (j.get("inputs") or {}).values() for i in ids]
        items = {p["_id"]: p.get("items") or [] for p in db.packets.find({"_id": {"$in": ids}}, {"items": 1})}
        got = {jid: [it for ids in (j.get("inputs") or {}).values() for i in ids for it in items.get(i, [])] for jid, j in jobs.items()}
    run = db.runs.find_one({"_id": run_id}, {"version_id": 1})
    boxes = _version(db, run["version_id"])["compiled"]["boxes"] if run else {}
    out = []
    for p in pkts:
        j = jobs.get((p.get("origin") or {}).get("job")) or {}
        values = (p.get("data") or {}).get("values") if isinstance(p.get("data"), dict) else None
        own = values.get("score") if isinstance(values, dict) else None
        score = p.get("score", own if isinstance(own, (int, float)) and not isinstance(own, bool) else None)
        origin = p.get("origin") or {}
        made = boxes.get(origin.get("box")) or {}
        port_name = next((o.get("name") for o in made.get("outputs") or [] if o.get("id") == origin.get("port")), origin.get("port"))
        out.append({"packet": p["_id"], "trace": p["trace"], "port": p.get("sink_port"),
                    "items": p.get("items") or [], "data": p.get("data"),
                    "metrics": j.get("metrics"), "score": score,
                    **({"box": origin.get("box"), "out_port": port_name, "scored_by": p.get("scored_by"),
                        "input_items": got.get(origin.get("job"), []),
                        "at": p["created_at"].isoformat() if p.get("created_at") else None} if box else {}),
                    # internet boxes: the links the agent used (_แหล่งที่มา.md), or None when it wrote none
                    **({"internet": True, "sources": j.get("sources")}
                       if ((boxes.get(j.get("box")) or {}).get("executor") or {}).get("internet") else {})})
    return out
