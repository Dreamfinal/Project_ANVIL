"""Each factory has its own database (phase 7 10D; owner 9 Nov 2026: "คนละโรงงาน คนละdb แต่เป็น มองโกลเหมือนกัน" ·
"ไม่อยากให้ข้อมูลมันปนกันและช้าลง การแยกมันจัดการง่ายดี").

One MongoDB as before. The central database (ANVIL_DB, "anvil") keeps what every factory shares: machines,
the Agent library, settings (the Main group), the inboxes between factories, files (GridFS "blobs"), clocks,
valves, run presets. Every factory (a flow name) gets a database of its own, "<central>_f_<key>", for what its
runs make: FACTORY_COLLECTIONS below.

    factory_dbs (central): {_id: <key>, name: <flow name>, db: <database name>, created_at}
    about (in each factory database): {_id: "factory", key, name}

FactoryDB looks like a pymongo Database: db.jobs, db["packets"] go to the factory's own database, every other
collection (db.workers, db["blobs.files"], db.factory_inbox …) to the central one, so the code that works on a
run never has to know where a collection lives. One client, so a transaction can write both (MongoDB 4.4+).

Ids of runs, jobs and versions made since carry the factory's key ("run_<key>_<hex>"), so a run or a job is found
without asking every factory. Older ids (moved from before 10D) are looked up in each factory once, then cached.
"""

from __future__ import annotations

import re
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Iterator

from pymongo import ASCENDING
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import BulkWriteError, DuplicateKeyError, OperationFailure

FACTORY_COLLECTIONS = frozenset({
    "runs", "jobs", "packets", "join_buffers", "gate_held", "gate_timers", "gate_seen",
    "series_locks", "series_done", "receipts", "box_counters", "flow_versions",
    "edit_log", "edit_points",  # ประวัติการแก้ (phase 7 item 7)
    "notes", "note_hist",  # 📝 Note of the factory (phase 7 item 17)
    "disclosure_scans", "disclosure_rows",
    # what each 🛢 ถังจำ did with each piece, read by every screen poll of the run: was in the central database (the
    # index on it was made here, so it had none there) until phase 7 item 145 (move_memory_hits)
    "memory_hits",
    "stock_log",  # 🕘 who backed up / put back / deleted what at each box, 30 days (phase 7 item 185)
    # 🧰 the AI tool (phase 7 item 189): each change it asks for, kept to finish it after a stop (toolchange.py) ·
    # 🛡 what a box had before (past.py)
    "change_requests", "box_past",
    # 📚 the factory's own Agent library (phase 7 item 203, owner 28 Nov 2026 "ใช้แบบ Claude"): everyone who opens
    # the factory sees the same Agents, whatever machine they open it on · agents_undo: what one ลบ took away, for
    # เลิกทำ (a day; its files stay meanwhile, as the file sweep reads every document). Was the central "agents" until
    # agents.move_to_factories.
    "agents", "agents_undo",
})
# The ones that were not there when 10D moved the old shared collections (migrate): those have moves of their own
# (move_memory_hits, agents.move_to_factories), so migrate never takes the central "agents" for an old run collection.
AFTER_10D = frozenset({"agents", "agents_undo"})
REGISTRY = "factory_dbs"
ABOUT = "about"
MIGRATED = "split_10d"  # settings doc: the move of the old shared collections is done
OLD_PREFIX = "before10d_"  # the old shared collections, kept (renamed) after the move
ID_RE = re.compile(r"^[a-z]+_([0-9a-f]{8})_[0-9a-f]+$")

_lock = threading.Lock()
_by_name: dict[tuple[str, str], str] = {}  # (central db, flow name) -> key
_dbs: dict[tuple[str, str], "FactoryDB"] = {}  # (central db, key) -> FactoryDB
_old_ids: dict[tuple[str, str], str] = {}  # (central db, id made before 10D) -> key


def _now() -> datetime:
    return datetime.now(timezone.utc)


def db_name(central: Database, key: str) -> str:
    return f"{central.name}_f_{key}"


class FactoryDB(Database):
    """A factory's view of the store: its own collections from its database, the shared ones from the central."""

    def __init__(self, central: Database, key: str, flow: str):
        super().__init__(central.client, central.name, central.codec_options, central.read_preference,
                         central.write_concern, central.read_concern)
        self.central = central
        self.key = key
        self.flow = flow
        self.real = central.client.get_database(db_name(central, key), central.codec_options, central.read_preference,
                                                central.write_concern, central.read_concern)

    def _home(self, name: str) -> Database:
        return self.real if name in FACTORY_COLLECTIONS else self.central

    def __getitem__(self, name: str):
        return self._home(name)[name]

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        return self[name]

    def get_collection(self, name: str, *a, **k):
        return self._home(name).get_collection(name, *a, **k)

    def __repr__(self) -> str:
        return f"FactoryDB({self.flow!r}, {self.real.name!r})"

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, FactoryDB) and other.real.name == self.real.name

    def __hash__(self) -> int:
        return hash(self.real.name)


class WrongDatabase(RuntimeError):
    """A factory's own collection (runs, jobs, packets … FACTORY_COLLECTIONS) asked of the central database."""


class CentralDB(Database):
    """The central database as the Server holds it (db.connect): it refuses the collections that live in each
    factory's own database (phase 7 item 127, step 4 of item 122's plan). Reading db.runs from it found nothing,
    and writing made a copy no factory reads: now it fails at once and says where to look. Lint L4 catches the
    simple case while the code is written; this catches the rest when it runs.
    Reach a factory with for_flow(db, name) / queue.on_run / on_version / on_job; a whole-database tool that must
    see every collection by name (the one-time 10D move, backup) uses plain(db)."""

    def __getitem__(self, name: str):
        if name in FACTORY_COLLECTIONS:
            raise WrongDatabase(f"{name} อยู่ในฐานข้อมูลของแต่ละโรงงาน ไม่ใช่ฐานข้อมูลกลาง: ใช้ store.for_flow(db, ชื่อโรงงาน)"
                                " หรือ queue.on_run / on_version / on_job")
        return super().__getitem__(name)

    def get_collection(self, name: str, *a, **k):
        self[name]  # the same refusal
        return super().get_collection(name, *a, **k)


def guarded(db: Database) -> CentralDB:
    """The central database with the refusal (what db.connect hands out)."""
    if isinstance(db, CentralDB):
        return db
    return CentralDB(db.client, db.name, db.codec_options, db.read_preference, db.write_concern, db.read_concern)


def plain(db: Database) -> Database:
    """The central database without the refusal. Only for code that walks every collection by name: the one-time
    10D move (migrate) and backup / restore (an old backup still has runs in the central database). Never for
    working on a run: that goes through the factory's own database."""
    c = central(db)
    return c.client.get_database(c.name, c.codec_options, c.read_preference, c.write_concern, c.read_concern)


def central(db: Database) -> Database:
    return db.central if isinstance(db, FactoryDB) else db


def scoped_id(prefix: str, db: Database) -> str:
    """An id that says which factory it belongs to (when made in one)."""
    tail = uuid.uuid4().hex[:20]
    return f"{prefix}_{db.key}_{tail}" if isinstance(db, FactoryDB) else f"{prefix}_{tail}"


CHANGE_REQUESTS_KEPT = 24 * 3600  # 🧰 a finished change request, seconds (was 7 days until 30 Nov 2026)


def expire_after(coll: Collection, field: str, seconds: int) -> None:
    """A TTL index on one field, kept at `seconds` also where it was made with another number: create_index refuses
    to change it (IndexOptionsConflict), so the old one is changed in place (collMod), its documents untouched."""
    try:
        coll.create_index([(field, ASCENDING)], expireAfterSeconds=seconds)
    except OperationFailure as e:
        if e.code != 85:  # IndexOptionsConflict: the same key with another number
            raise
        coll.database.command("collMod", coll.name, index={"keyPattern": {field: 1}, "expireAfterSeconds": seconds})


def ensure_factory_indexes(db: Database) -> None:
    """Indexes of a factory's own database (db = the real Database)."""
    db.jobs.create_index([("status", ASCENDING), ("created_at", ASCENDING)])
    db.jobs.create_index([("status", ASCENDING), ("lease.expires_at", ASCENDING)])
    db.jobs.create_index([("run_id", ASCENDING), ("box", ASCENDING), ("status", ASCENDING)])
    db.jobs.create_index([("run_id", ASCENDING), ("trace", ASCENDING), ("status", ASCENDING)])
    db.jobs.create_index([("run_id", ASCENDING), ("status", ASCENDING), ("finished_at", ASCENDING)])  # live picture
    db.jobs.create_index([("status", ASCENDING), ("lease.worker", ASCENDING)])
    db.packets.create_index([("run_id", ASCENDING), ("sink", ASCENDING)])
    db.packets.create_index([("run_id", ASCENDING), ("dropped", ASCENDING)])
    db.packets.create_index([("run_id", ASCENDING), ("drop_reason", ASCENDING)])
    # work sitting at the boxes over every run (phase 7 10E)
    db.packets.create_index([("sink", ASCENDING), ("sink_port", ASCENDING)], sparse=True)
    db.packets.create_index([("drop_reason", ASCENDING), ("route", ASCENDING)], sparse=True)
    db.join_buffers.create_index([("run_id", ASCENDING)])
    db.flow_versions.create_index([("name", ASCENDING), ("created_at", ASCENDING)])
    db.flow_versions.create_index([("created_at", ASCENDING)])  # the newest one, for what waits (phase 7 item 157)
    db.gate_held.create_index([("run_id", ASCENDING), ("kind", ASCENDING), ("trace", ASCENDING)])
    db.gate_held.create_index([("gate", ASCENDING), ("traces", ASCENDING)])
    db.gate_held.create_index([("runs", ASCENDING)])
    db.gate_held.create_index([("kind", ASCENDING), ("flow", ASCENDING), ("gate", ASCENDING)])
    db.gate_timers.create_index([("due_at", ASCENDING)])
    db.gate_timers.create_index([("run_id", ASCENDING), ("gate", ASCENDING), ("trace", ASCENDING)])
    db.runs.create_index([("series.until", ASCENDING)], sparse=True)
    db.runs.create_index([("created_at", ASCENDING)])
    db.memory_hits.create_index([("run_id", ASCENDING), ("gate", ASCENDING)])  # 🛢 ถังจำ (phase 7 item 43)
    # phase 7 item 185: a copy put back with "ลบสำเนา" waiting for its piece to go on (read on every poll) · 🕘
    db.packets.create_index([("drop_after", ASCENDING)], sparse=True)
    db.stock_log.create_index([("node", ASCENDING), ("at", ASCENDING)])
    db.stock_log.create_index([("other", ASCENDING), ("at", ASCENDING)], sparse=True)
    db.stock_log.create_index([("at", ASCENDING)])
    # 🧰 phase 7 item 189: one request of a member is one change, done once · gone a day after it ended (one
    # still to finish has no finished_at and stays). Was 7 days; owner 30 Nov 2026 "เปลี่ยนเป็น 24ชม": a request is
    # sent again only while the member's AI is still at work, and one sent after its record is gone is checked anew
    # (the box is no longer what it read, so it is refused, never done twice)
    db.change_requests.create_index([("member_id", ASCENDING), ("request_id", ASCENDING)], unique=True)
    db.change_requests.create_index([("state", ASCENDING)])
    expire_after(db.change_requests, "finished_at", CHANGE_REQUESTS_KEPT)
    db.box_past.create_index([("box", ASCENDING), ("sha", ASCENDING)])
    # 📚 phase 7 item 203: what ลบ took away waits a day for เลิกทำ
    db.agents_undo.create_index([("at", ASCENDING)], expireAfterSeconds=24 * 3600)
    # made here so they exist before a transaction writes them
    for name in ("gate_seen", "series_locks", "series_done", "receipts", "box_counters", "notes", "note_hist"):
        if name not in db.list_collection_names():
            try:
                db.create_collection(name)
            except Exception:  # noqa: BLE001 - made by another process meanwhile
                pass


_indexed: set[tuple[str, str]] = set()


def _open(c: Database, key: str, name: str) -> FactoryDB:
    f = _dbs.get((c.name, key))
    if f is None or f.flow != name:
        f = FactoryDB(c, key, name)
        _dbs[(c.name, key)] = f
    if (c.name, key) not in _indexed:
        # once per factory each time the Server starts: an index added to ensure_factory_indexes reaches the
        # factories made before it (phase 7 item 145; it ran only when a factory was made or restored)
        with _lock:
            first = (c.name, key) not in _indexed
            _indexed.add((c.name, key))
        if first:
            try:
                ensure_factory_indexes(f.real)
            except Exception as e:  # noqa: BLE001 - the factory still works without a new index; tried again next start
                print(f"[anvil] indexes of factory {name}: {e}", flush=True)
    return f


def for_flow(db: Database, flow: str, create: bool = True) -> FactoryDB | None:
    """The database of the factory with this name (made the first time it is needed, when create)."""
    if isinstance(db, FactoryDB) and db.flow == flow:
        return db
    c = central(db)
    key = _by_name.get((c.name, flow))
    if key and (c.name, key) in _dbs and _dbs[(c.name, key)].flow == flow:
        return _dbs[(c.name, key)]
    doc = c[REGISTRY].find_one({"name": flow})
    if not doc:
        if not create:
            return None
        key = uuid.uuid4().hex[:8]
        try:
            c[REGISTRY].insert_one({"_id": key, "name": flow, "db": db_name(c, key), "created_at": _now()})
        except DuplicateKeyError:  # another thread made it meanwhile (or, once in 4 billion, the same key)
            doc = c[REGISTRY].find_one({"name": flow})
            if not doc:
                raise
        else:
            doc = {"_id": key, "name": flow}
            f = _open(c, key, flow)
            ensure_factory_indexes(f.real)
            f.real[ABOUT].replace_one({"_id": "factory"}, {"_id": "factory", "key": key, "name": flow}, upsert=True)
    with _lock:
        _by_name[(c.name, flow)] = doc["_id"]
    return _open(c, doc["_id"], doc["name"])


# A factory ลบ took away (retire) is no factory any more: all_factories does not walk it and by_key / on() do not
# find it (a run or job of it is "not found"), so nothing opens it (its name ends "· ลบแล้ว <key>", which nobody
# asks for_flow about). Opening one
# made its database again (the indexes, once per Server start), so the 46 databases dropped on 19 Nov 2026 were back,
# empty, after the next start; and every heartbeat looked at 65 factories for work instead of 19 (phase 7 item 184).
# Its database, while it is kept, is still read by the backup and by the file sweep: they read the registry themselves.
LIVE = {"deleted_at": {"$exists": False}}


def by_key(db: Database, key: str) -> FactoryDB | None:
    """The factory with this key (None = no such factory, or one ลบ took away)."""
    c = central(db)
    f = _dbs.get((c.name, key))
    if f is not None:
        return f
    doc = c[REGISTRY].find_one({"_id": key, **LIVE})
    return _open(c, key, doc["name"]) if doc else None


def all_factories(db: Database) -> list[FactoryDB]:
    """Every factory there is (not the ones ลบ took away), in the order they were made."""
    c = central(db)
    return [_open(c, d["_id"], d["name"]) for d in c[REGISTRY].find(LIVE, {"name": 1}).sort("created_at", 1)]


# Factories with work waiting or in hand (phase 7 item 144). Every heartbeat and every claim went through all 58
# factories with 4+ queries each (234 queries, 467 ms per heartbeat on 19 Nov 2026) though only a few had any work.
# One indexed find_one per factory says which, kept BUSY_SECONDS; a factory that gets new work (mark_busy, called
# where jobs are made or put back) counts at once, so no claim waits for the next look.
BUSY_SECONDS = 2.0
_busy: dict[str, tuple[float, set[str]]] = {}
_marked: dict[tuple[str, str], float] = {}


def mark_busy(db: Database) -> None:
    """This factory has work now (a job was made or put back to READY)."""
    if isinstance(db, FactoryDB):
        with _lock:
            _marked[(db.central.name, db.key)] = time.monotonic()


def work_marked_at(db: Database) -> float:
    """When work was last made or put back in any factory of this central database (time.monotonic; 0 = not yet)."""
    c = central(db).name
    with _lock:
        return max((at for (cn, _k), at in _marked.items() if cn == c), default=0.0)


def busy_factories(db: Database) -> list[FactoryDB]:
    """The factories that have a READY or CLAIMED job (as of at most BUSY_SECONDS ago, plus those marked since)."""
    c = central(db)
    t = time.monotonic()
    with _lock:
        hit = _busy.get(c.name)
    factories = all_factories(c)
    if hit is None or t - hit[0] >= BUSY_SECONDS:
        keys = {f.key for f in factories if f.real.jobs.find_one({"status": {"$in": ["READY", "CLAIMED"]}}, {"_id": 1})}
        with _lock:
            _busy[c.name] = hit = (t, keys)
    with _lock:
        # marked since a little before the last look (a job made while it was looking may not have been seen)
        marked = {k for (cn, k), at in _marked.items() if cn == c.name and at >= hit[0] - BUSY_SECONDS}
        for k in [k for k, at in _marked.items() if at < t - 4 * BUSY_SECONDS]:
            _marked.pop(k, None)
    return [f for f in factories if f.key in hit[1] or f.key in marked]


def on(db: Database, coll: str, doc_id: str) -> FactoryDB | None:
    """The factory a run / job / version belongs to (None = no factory has it)."""
    c = central(db)
    m = ID_RE.match(doc_id or "")
    if m:
        return by_key(c, m.group(1))
    key = _old_ids.get((c.name, doc_id))
    if key:
        return by_key(c, key)
    for f in all_factories(c):
        if f.real[coll].find_one({"_id": doc_id}, {"_id": 1}):
            with _lock:
                if len(_old_ids) > 100_000:
                    _old_ids.clear()
                _old_ids[(c.name, doc_id)] = f.key
            return f
    return None


def rename(db: Database, old: str, new: str) -> None:
    """A factory got a new name: its database goes with it. A stale entry already under the new name (a factory
    removed from the list long ago) keeps its data under a name nobody uses."""
    c = central(db)
    if old == new:
        return
    stale = c[REGISTRY].find_one({"name": new})
    if stale:
        c[REGISTRY].update_one({"_id": stale["_id"]}, {"$set": {"name": f"{new} · เก่า {stale['_id']}"}})
    c[REGISTRY].update_one({"name": old}, {"$set": {"name": new, "renamed_at": _now()}})
    with _lock:
        _by_name.pop((c.name, old), None)
        _by_name.pop((c.name, new), None)
        for k in [k for k, f in _dbs.items() if k[0] == c.name and f.flow in (old, new)]:
            _dbs.pop(k, None)
    f = for_flow(c, new, create=False)
    if f is not None:
        f.real[ABOUT].update_one({"_id": "factory"}, {"$set": {"name": new}}, upsert=True)


def retire(db: Database, name: str) -> str | None:
    """ลบโรงงาน: its database is taken off the name (kept, under a name nobody uses, in case the folder is put back
    from the Recycle Bin and its history is wanted again); a new factory of that name starts empty."""
    c = central(db)
    doc = c[REGISTRY].find_one({"name": name})
    if not doc:
        return None
    gone = f"{name} · ลบแล้ว {doc['_id']}"
    c[REGISTRY].update_one({"_id": doc["_id"]}, {"$set": {"name": gone, "deleted_at": _now()}})
    with _lock:
        _by_name.pop((c.name, name), None)
        for k in [k for k, f in _dbs.items() if k[0] == c.name and f.flow == name]:
            _dbs.pop(k, None)
    c.client[doc["db"]][ABOUT].update_one({"_id": "factory"}, {"$set": {"name": gone}}, upsert=True)
    return doc["db"]


def forget_cache() -> None:
    with _lock:
        _by_name.clear()
        _dbs.clear()
        _old_ids.clear()


def drop_all(db: Database) -> list[str]:
    """Every factory database of this central one (used by restore and by tests)."""
    c = central(db)
    names = [n for n in c.client.list_database_names() if n.startswith(c.name + "_f_")]
    for n in names:
        c.client.drop_database(n)
    c[REGISTRY].delete_many({})
    forget_cache()
    return names


# --------------------------------------------------------------------------- the move from one shared database

def _owners(c: Database) -> tuple[dict[str, str], dict[str, str]]:
    vname = {v["_id"]: v.get("name") or "" for v in c.flow_versions.find({}, {"name": 1})}
    rname = {r["_id"]: r.get("name") or vname.get(r.get("version_id")) or "" for r in c.runs.find({}, {"name": 1, "version_id": 1})}
    return vname, rname


def _owner(coll: str, d: dict[str, Any], vname: dict[str, str], rname: dict[str, str]) -> str | None:
    if coll == "flow_versions":
        return d.get("name") or None
    if coll == "runs":
        return rname.get(d["_id"]) or None
    if coll == "box_counters":
        return vname.get(str(d["_id"]).split(":", 1)[0]) or None
    rid = d.get("run_id") or next(iter(d.get("runs") or []), None)
    if rid:
        return rname.get(rid) or None
    if coll == "gate_held":
        if d.get("flow"):
            return d["flow"]
        if str(d["_id"]).startswith("b:flow:"):  # a buffer kept across runs: b:flow:<name>:<gate>
            return str(d["_id"])[7:].rsplit(":", 1)[0] or None
    return None  # e.g. receipts of finished calls: they stay in the old copy


def _batches(cursor, size: int = 500) -> Iterator[list[dict[str, Any]]]:
    batch: list[dict[str, Any]] = []
    for d in cursor:
        batch.append(d)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def _put(coll, docs: list[dict[str, Any]]) -> None:
    try:
        coll.insert_many(docs, ordered=False)
    except BulkWriteError as e:  # already there from a move that stopped half way: fine
        if any(err.get("code") != 11000 for err in e.details.get("writeErrors", [])):
            raise


def move_memory_hits(c: Database, log=print) -> int:
    """Phase 7 item 145, each time the Server starts while any are left: memory_hits made in the central database go
    to the database of their run's factory; the central collection is renamed before145_memory_hits (kept, as 10D
    kept its copies). A hit whose run no factory has stays behind in that copy. Safe to stop half way."""
    old = plain(c)
    if HITS_OLD not in old.list_collection_names() or not old[HITS_OLD].estimated_document_count():
        return 0
    moved = 0
    by_run: dict[str, FactoryDB | None] = {}
    for batch in _batches(old[HITS_OLD].find({})):
        put: dict[str, list[dict[str, Any]]] = {}
        for d in batch:
            rid = str(d.get("run_id") or "")
            if rid not in by_run:
                by_run[rid] = on(c, "runs", rid) if rid else None
            if by_run[rid] is not None:
                put.setdefault(by_run[rid].key, []).append(d)
        for key, docs in put.items():
            _put(by_key(c, key).real["memory_hits"], docs)
            moved += len(docs)
    old[HITS_OLD].rename(f"before145_{HITS_OLD}", dropTarget=True)
    log(f"[anvil] 145: moved {moved} 🛢 memory hits into their factories' databases")
    return moved


HITS_OLD = "memory_hits"


def migrate(c: Database, log=print) -> dict[str, Any] | None:
    """Once, when a Server from before 10D starts: copy every run (and what it made) into its factory's database,
    check the counts, then rename the old shared collections to before10d_<name> (kept, not deleted).
    Safe to stop half way: the next start copies again (what is there already is skipped)."""
    if c.settings.find_one({"_id": MIGRATED}):
        return None
    old = plain(c)  # the old shared runs, jobs … are what this moves: by name, without CentralDB's refusal
    present = sorted(set(old.list_collection_names()) & (FACTORY_COLLECTIONS - AFTER_10D))
    used = [n for n in present if old[n].estimated_document_count()]
    if not used:
        for n in present:  # empty ones made by an older Server: not needed in the central database any more
            old.drop_collection(n)
        c.settings.replace_one({"_id": MIGRATED}, {"_id": MIGRATED, "at": _now(), "moved": []}, upsert=True)
        return {}
    log(f"[anvil] 10D: moving runs into one database per factory ({', '.join(used)})")
    vname, rname = _owners(old)
    moved: dict[str, dict[str, int]] = {}
    for coll in used:
        for batch in _batches(old[coll].find({})):
            per: dict[str, list[dict[str, Any]]] = {}
            for d in batch:
                name = _owner(coll, d, vname, rname)
                if name:
                    per.setdefault(name, []).append(d)
            for name, docs in per.items():
                _put(for_flow(c, name).real[coll], docs)
                moved.setdefault(name, {})
                moved[name][coll] = moved[name].get(coll, 0) + len(docs)
    for name, colls in moved.items():  # check before the old ones are put aside
        f = for_flow(c, name)
        for coll, n in colls.items():
            have = f.real[coll].count_documents({})
            if have < n:
                raise RuntimeError(f"10D move of {name}/{coll}: {have} of {n} documents arrived")
    stamp = _now().strftime("%Y%m%d%H%M%S")
    existing = set(c.list_collection_names())
    for coll in present:
        target = OLD_PREFIX + coll if OLD_PREFIX + coll not in existing else f"{OLD_PREFIX}{stamp}_{coll}"
        old[coll].rename(target)
    c.settings.replace_one({"_id": MIGRATED}, {"_id": MIGRATED, "at": _now(),  # a list: names may hold a "."
                                               "moved": [{"flow": n, "counts": v} for n, v in moved.items()]}, upsert=True)
    log(f"[anvil] 10D: moved {sum(sum(v.values()) for v in moved.values())} documents into {len(moved)} factories;"
        f" the old copies are kept as {OLD_PREFIX}*")
    return moved
