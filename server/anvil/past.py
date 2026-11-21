"""🛡 What a box or an Agent had before it changed (phase 7 item 189): a change never puts an old version back by
mistake.

Why (owner 20 Nov 2026, after round 7 of the news-scout factory): every round kept its files in a folder of its own,
and a script run again put the 19 Nov rules back on four boxes and undid rounds 2–7 without a word. The guard of
then (data/news-scout-pilot/บันไดคิด/guard.py) lived on the owner's machine; the team's AI tool needs it on the
Server, one history for every machine (Codex 21 Nov 2026: "มีกรณีที่เลขรุ่นตรงทุกอย่าง แต่ AI หยิบไฟล์เมื่อวานจาก
อีกโฟลเดอร์มาทับของวันนี้").

    box_past   (each factory's own database)  {box, sha, what, at, by}    a box without a library Agent
    agent_past (central, as the library)      {agent, sha, what, at, by}  an Agent of the library

A row is written for every file (rules, schema, script, example …) and the AGENTS.md text a box or an Agent had
and no longer has, whatever changed it: the AI tool (toolchange.py), the screen (live._apply), a file of another
program or going back to a point (live._remember_flow) or the library
(agents.update). Content a box or an Agent has now is never old. Going back on purpose is said by the change itself
(toolchange: `rollback` names the boxes, with the reason in `why`).

A row the database does not take (it failed for a moment) is never dropped and does not stop the edit while the
file keeps it (Codex 21 Nov 2026: "ถ้าจดประวัติรุ่นเก่าไม่ได้ … กล่องอาจรับเนื้อหาเก่ากลับมาในภายหลังโดยด่านจำไม่ได้"); kept
nowhere, the edit is not taken yet: the screen keeps what was typed and sends it again (live.NOT_KEPT_WHY,
agents.OldNotKept), the AI tool is refused. A file of another program cannot be refused: its rows wait in memory,
and are said. It waits here and is
written again every second (live.tick), and the AI tool refuses every change while anything waits (flush()).
A row waits until the database has taken it: one flush at a time, the rows of a flush still writing are still
waiting (Codex 21 Nov 2026: a second flush said "all written" while the first was still writing). The rows waiting
are in a file too (WAITING_FILE in the data folder, load() at Server start), so a Server stopping meanwhile does
not lose them. remember() says whether the rows are kept (the database took them, or the file has them): the AI
tool keeps a change's old versions before it writes anything, and refuses the change when neither did (Codex 21 Nov
2026: a change answered "done" whose rows only memory had would lose them when the Server stopped).
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from pymongo import ASCENDING
from pymongo.database import Database

from . import queue as q

AGENTS_MD = "AGENTS.md"
_indexed: set[str] = set()
WAITING_FILE = "รุ่นเก่ารอจด.json"
_waiting: list[dict[str, Any]] = []  # {id, field, in, factory, flow, rows, db}: rows the database did not take yet
_unread: list[dict[str, Any]] = []   # rows of the file not matched to their database yet (the database was not up)
_waiting_lock = threading.Lock()  # the list, for a moment
_flush_lock = threading.Lock()    # one flush at a time (it writes the database while holding it)
_file: Path | None = None         # where the list is kept (load()); None: in memory only (tests in one process)
_to_load: Callable[[], Database] | None = None  # the central, for _unread: flush() tries again
_to_read: Path | None = None      # the file, set before it is opened: not read yet (flush() tries again; Codex 21 Nov
# 2026: a file there but not readable at start was taken for "nothing waits")


def text_sha(text: str) -> str:
    """AGENTS.md as a box holds it (a file read on Windows may carry CRLF)."""
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def shas_of(ex: Any) -> dict[str, str]:
    """Every file and the AGENTS.md text in a box's executor (or an Agent's def): {sha: what}."""
    out: dict[str, str] = {}

    def walk(v: Any, where: str) -> None:
        if isinstance(v, dict):
            if isinstance(v.get("sha256"), str) and isinstance(v.get("name"), str):
                out[v["sha256"]] = f"{where} {v['name']}".strip()
            for k, x in v.items():
                if k != "agent":
                    walk(x, f"{where}.{k}" if where else k)
        elif isinstance(v, list):
            for x in v:
                walk(x, where)
    if isinstance(ex, dict):
        walk(ex, "")
        if isinstance(ex.get("agents_md"), str) and ex["agents_md"]:
            out[text_sha(ex["agents_md"])] = AGENTS_MD
    return out


def _coll(db: Database, field: str):
    coll = db["box_past" if field == "box" else "agent_past"]
    if coll.full_name not in _indexed:
        coll.create_index([(field, ASCENDING), ("sha", ASCENDING)])
        _indexed.add(coll.full_name)
    return coll


def remember(db: Database, field: str, key: str, before: Any, after: Any, by: str) -> bool:
    """What `before` had and `after` does not: kept as old for this box (field "box", db = the factory's) or this
    Agent (field "agent", db = the central). Never raises (module docstring). False: neither the database nor the
    file has the rows (memory only, until the Server stops)."""
    now_has = shas_of(after)
    gone = [(s, w) for s, w in shas_of(before).items() if s not in now_has]
    if not gone:
        return True
    t = q.now()
    rows = [{field: key, "sha": s, "what": w, "at": t, "by": by} for s, w in gone]
    try:
        _write(db, field, rows)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"[anvil] old versions of {field} {key} wait: {e!r}", flush=True)
    if field == "box":  # a factory's database: kept by its key (a factory renamed keeps it)
        from .store import FactoryDB
        where = ({"in": "factory", "factory": db.key, "flow": db.flow} if isinstance(db, FactoryDB)
                 else None)  # not a factory's database: a mistake of the caller, and not kept
    else:  # an Agent's: the central itself (Codex 21 Nov 2026: the central's .key is a collection, not a key)
        where = {"in": "central", "factory": None, "flow": None}
    if where is None:
        print(f"[anvil] old versions of box {key}: not a factory's database ({type(db).__name__}), not kept", flush=True)
        return False
    with _waiting_lock:
        _waiting.append({"id": uuid.uuid4().hex, "field": field, **where, "rows": rows, "db": db})
        return _save()


def _write(db: Database, field: str, rows: list[dict[str, Any]]) -> None:
    flag = os.environ.get("ANVIL_TEST_PAST_FAILS")  # tests only (tests/test_tool.py): the database refuses while this file is there
    if flag and os.path.exists(flag):
        raise OSError("ANVIL_TEST_PAST_FAILS")
    _coll(db, field).insert_many([dict(r) for r in rows], ordered=False)  # a row twice is harmless (old() asks "any?")


def due() -> bool:
    return bool(_waiting) or _to_load is not None or _to_read is not None


def flush() -> bool:
    """Write the rows waiting; True when none is left. A flush running elsewhere is waited for (its rows count as
    waiting until written)."""
    with _flush_lock:
        if _to_load is not None or _to_read is not None:
            try:
                _catch_up()
            except Exception:  # noqa: BLE001 (the file not read, or its rows not matched yet: nothing may count as written)
                return False
        with _waiting_lock:
            todo = list(_waiting)
        done = set()
        for w in todo:
            try:
                _write(w["db"], w["field"], w["rows"])
                done.add(w["id"])
            except Exception:  # noqa: BLE001
                pass
        with _waiting_lock:
            if done:
                _waiting[:] = [w for w in _waiting if w["id"] not in done]
                _save()
            return not _waiting


def _save() -> bool:
    """The list into its file (holding _waiting_lock). False: not written (still in memory, and said)."""
    if _file is None:
        return False
    try:
        if not _waiting and not _unread:
            _file.unlink(missing_ok=True)
            return True
        out = _unread + [{**{k: v for k, v in w.items() if k != "db"},
                          "rows": [{**r, "at": r["at"].isoformat()} for r in w["rows"]]} for w in _waiting]
        tmp = _file.with_suffix(".tmp")
        tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, _file)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"[anvil] old versions waiting: cannot keep them in {_file}: {e!r}", flush=True)
        return False


def load(central_of: Callable[[], Database], data_dir: Path) -> int:
    """At Server start: the rows that were waiting when it stopped, back in the list (then written, if the database
    takes them now). How many lists of rows came back. "Not read yet" is said before the file is opened: a file
    that cannot be read now (or a database not up yet) leaves flush() saying "not all written" until it has been
    read and matched (it tries again each time). Read first, without the database, so rows waiting from then on are
    kept in the file next to those; until it is read the file is not written (it would lose what it holds)."""
    global _to_load, _to_read
    with _waiting_lock:
        _to_read, _to_load = data_dir / WAITING_FILE, central_of
    try:
        with _flush_lock:
            n = _catch_up()
    except Exception as e:  # noqa: BLE001
        print(f"[anvil] old versions waiting: not read yet: {e!r}", flush=True)
        return 0
    flush()
    return n


def _catch_up() -> int:
    """(holding _flush_lock) The file read, then its rows matched to their databases."""
    global _file, _to_read
    if _to_read is not None:
        flag = os.environ.get("ANVIL_TEST_PAST_UNREADABLE")  # tests only (tests/test_tool.py): the file cannot be read while this one is there
        if flag and os.path.exists(flag):
            raise OSError("ANVIL_TEST_PAST_UNREADABLE")
        try:
            kept = json.loads(_to_read.read_text(encoding="utf-8"))
        except FileNotFoundError:
            kept = []
        with _waiting_lock:
            _unread[:0] = kept
            _file, _to_read = _to_read, None
            _save()  # rows that waited in memory meanwhile, next to the file's
    return _resolve(_to_load) if _to_load is not None else 0


def _resolve(central_of: Callable[[], Database]) -> int:
    """The file's rows, each with its database (holding _flush_lock)."""
    global _to_load
    from . import store
    with _waiting_lock:
        kept = list(_unread)
    central = central_of()
    factories = {f.key: f for f in store.all_factories(central)} if any(w["in"] == "factory" for w in kept) else {}
    back = []
    for w in kept:
        db = central if w["in"] == "central" else factories.get(w["factory"])
        if db is None:  # a factory deleted meanwhile: its boxes are gone with it
            continue
        rows = [{**r, "at": datetime.fromisoformat(r["at"])} for r in w["rows"]]
        back.append({**w, "rows": rows, "db": db})
    with _waiting_lock:
        del _unread[:len(kept)]
        _to_load = None
        _waiting[:0] = back
        _save()
    return len(back)


def old(db: Database, field: str, key: str, shas: dict[str, str], now_has: dict[str, str]) -> list[str]:
    """Which of `shas` this box / Agent had before and moved on from (and does not have now): what each was."""
    ask = [s for s in shas if s not in now_has]
    if not ask:
        return []
    seen = {d["sha"] for d in _coll(db, field).find({field: key, "sha": {"$in": ask}}, {"sha": 1})}
    return [shas[s] for s in ask if s in seen]
