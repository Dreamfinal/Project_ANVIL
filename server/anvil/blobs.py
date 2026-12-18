"""Files (GridFS bucket "blobs" in the central database): the one place that stores, finds and removes them
(phase 7 item 166; owner 19 Nov 2026: "ถ้าลบออก จะได้พื้นที่ disk คืนมาใช่ปะ" → "เริ่มขั้น 1 ก่อน").

A file is stored once, named by its sha256, and shared by everything that names it: pieces, job logs, versions,
edit history, panels, documents, comments. Nothing kept a count of who uses a file, so a file nobody names any
more stayed for ever (184 MB of 1.3 GB on 19 Nov 2026). `unused` finds those and `sweep` deletes them.

What keeps a file:
  - its sha256 is written anywhere: any field or key of any document of the central database or of a factory's
    database (as part of any text), a flow file on disk (data/flows, a project folder's .json files), or the
    text of a file that is itself kept (an edit-history point is a flow that names its boxes' files)
  - it was stored or asked for (put / have) in the last GRACE: an upload comes before the piece that names it
Everything is read from one snapshot of the database, so a reference copied from one document to another while
the sweep reads cannot be missed.

Why one place (lint L5): a file named again after the sweep read the database would be deleted under it. put()
and have() mark the file used (now, or within TOUCH_EVERY), and the sweep deletes only a file unused for GRACE
before its snapshot, in the same delete. Code that looked at "blobs.files" itself and then wrote a reference would race the sweep, so every
store / check / delete of a file goes through here. backup.py copies the bucket as it is (backup and restore).
"""

from __future__ import annotations

import hashlib
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from pymongo.database import Database

BUCKET = "blobs"
FILES = BUCKET + ".files"
CHUNKS = BUCKET + ".chunks"
GRACE = timedelta(days=7)  # a file unused for less than this stays: a worker away for days still sends its result
# A file is marked used again only when its mark is older than this. Marking is a write, and a write waits for the
# disk (w: majority, ~55 ms on 19 Nov 2026 against ~18 ms for a read): marking every file on every check made a
# worker's result several seconds slower (test_fac2). Safe while it is far below GRACE: the sweep deletes only a
# file unused for GRACE, and a file used in the last hour has a mark at most this old.
TOUCH_EVERY = timedelta(hours=1)
DROP_IDLE = 2 * TOUCH_EVERY  # drop(): a file used this recently may be named again right now (its mark may lag)
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
_HEX = re.compile(rb"[0-9a-f]{64,}")
_READ = 1 << 20


class Missing(LookupError):
    """No file with this sha256 is stored."""


class SweepError(RuntimeError):
    """The sweep could not read everything at once: nothing was deleted."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _c(db: Database) -> Database:
    from .store import central
    return central(db)


def _bucket(db: Database):
    import gridfs
    return gridfs.GridFSBucket(_c(db), bucket_name=BUCKET)


# ---------------------------------------------------------------- storing, finding, reading

def put(db: Database, data: bytes) -> dict[str, Any]:
    """Store these bytes (once: the same bytes again only mark the file used). {"sha256", "size"}."""
    digest = hashlib.sha256(data).hexdigest()
    if not have(db, [digest]):
        _bucket(db).upload_from_stream(digest, data, metadata={"used_at": _now()})
    return {"sha256": digest, "size": len(data)}


def have(db: Database, shas: Iterable[str]) -> set[str]:
    """Which of these files are stored, marking them used now: whoever asks is about to name them (a piece, a
    version), and the sweep leaves a file used since its snapshot. A mark newer than TOUCH_EVERY is left as it is,
    so the usual check (a file uploaded a moment ago) is one read."""
    want = list(dict.fromkeys(s for s in shas if isinstance(s, str)))
    if not want:
        return set()
    files = _c(db)[FILES]
    old = _now() - TOUCH_EVERY
    found: dict[str, bool] = {}  # sha → its mark is fresh enough
    for d in files.find({"filename": {"$in": want}}, {"filename": 1, "uploadDate": 1, "metadata.used_at": 1}):
        times = [t for t in (_utc(d.get("uploadDate")), _utc((d.get("metadata") or {}).get("used_at"))) if t]
        found[d["filename"]] = found.get(d["filename"], False) or bool(times and max(times) >= old)
    stale = [h for h, fresh in found.items() if not fresh]
    if stale:
        # mark first, then look again: one the sweep deleted meanwhile is not in the answer (the caller stores it again)
        files.update_many({"filename": {"$in": stale}}, {"$set": {"metadata.used_at": _now()}})
        there = {d["filename"] for d in files.find({"filename": {"$in": stale}}, {"filename": 1})}
        for h in stale:
            if h not in there:
                del found[h]
    return set(found)


def open_upload(db: Database, digest: str):
    """A stream to write a file into, for an upload that arrives in parts (PUT /api/blobs/<sha256>). The caller
    checks the bytes match the name and closes it (or aborts)."""
    return _bucket(db).open_upload_stream(digest, metadata={"used_at": _now()})


def stream(db: Database, sha: str):
    """The stored file to read from (.length, .read()). Missing when there is none."""
    import gridfs
    try:
        return _bucket(db).open_download_stream_by_name(sha)
    except gridfs.errors.NoFile:
        raise Missing(sha) from None


def read(db: Database, sha: str) -> bytes:
    return stream(db, sha).read()


def drop(db: Database, sha: str) -> int:
    """Delete a file its one user stopped naming (an edit-history point that was trimmed). Not when it was used in
    the last DROP_IDLE: the same bytes may be stored again for a new point right now. How many were deleted."""
    c = _c(db)
    cut = _now() - DROP_IDLE
    n = 0
    for d in c[FILES].find({"filename": sha}, {"_id": 1}):
        n += _delete_if_idle(c, d["_id"], cut)
    return n


def head(db: Database, sha: str, n: int = 16) -> bytes:
    """The first bytes of a stored file (what kind of file it is), b"" when there is none. Reads only."""
    try:
        return stream(db, sha).read(n)
    except Missing:
        return b""


def drop_unused_since(db: Database, sha: str, idle: timedelta, dry: bool = False) -> int:
    """🖼 Delete a file nobody stored or named for `idle` (never less than DROP_IDLE), though pieces still name it: the
    owner set it to go after that long (phase 8 item 283, pictures.py says which files). The bytes deleted, 0 = kept.
    dry = only the bytes it would delete now."""
    c = _c(db)
    cut = _now() - max(idle, DROP_IDLE)
    freed = 0
    for d in c[FILES].find({"filename": sha}, {"_id": 1, "length": 1, "uploadDate": 1, "metadata.used_at": 1}):
        if dry:
            times = [t for t in (_utc(d.get("uploadDate")), _utc((d.get("metadata") or {}).get("used_at"))) if t]
            freed += (d.get("length") or 0) if times and max(times) < cut else 0
        elif _delete_if_idle(c, d["_id"], cut):
            freed += d.get("length") or 0
    return freed


def _delete_if_idle(c: Database, fid: Any, cut: datetime) -> int:
    """Delete one stored file when it was neither stored nor used since `cut`, in the same delete (so a put or a
    have that marks it first keeps it). 1 when deleted."""
    gone = c[FILES].delete_one({"_id": fid, "uploadDate": {"$lt": cut},
                                "$or": [{"metadata.used_at": {"$exists": False}}, {"metadata.used_at": {"$lt": cut}}]})
    if not gone.deleted_count:
        return 0
    c[CHUNKS].delete_many({"files_id": fid})
    return 1


# ---------------------------------------------------------------- the files nobody names

def _shas_in(raw: bytes, known: set[str], out: set[str]) -> None:
    for m in _HEX.finditer(raw):
        run = m.group()
        for i in range(len(run) - 63):  # a longer run of hex digits may hold a name anywhere in it
            h = run[i:i + 64].decode("ascii")
            if h in known:
                out.add(h)


def _databases(c: Database) -> list[Database]:
    """The central database and every factory's own (by name: one taken off the list is still read)."""
    from .store import REGISTRY, db_name
    names = {c.name} | {db_name(c, r["_id"]) for r in c[REGISTRY].find({}, {"_id": 1})}
    names |= {n for n in c.client.list_database_names() if n.startswith(c.name + "_f_")}
    return [c.client[n] for n in sorted(names)]


def _named_in_databases(c: Database, known: set[str]) -> set[str]:
    """Every file named in any document, all read from one snapshot of the database."""
    from bson.codec_options import CodecOptions
    from bson.raw_bson import RawBSONDocument
    from pymongo.errors import OperationFailure
    raw = CodecOptions(document_class=RawBSONDocument)
    out: set[str] = set()
    # the list first: MongoDB does not list collections inside a snapshot (code 72)
    where = [(d, coll) for d in _databases(c) for coll in d.list_collection_names()
             if not coll.startswith("system.") and not (d.name == c.name and coll in (FILES, CHUNKS))]
    try:
        with c.client.start_session(snapshot=True) as s:
            for d, coll in where:
                for doc in d.get_collection(coll, codec_options=raw).find({}, batch_size=500, session=s):
                    _shas_in(doc.raw, known, out)
    except OperationFailure as e:
        raise SweepError("อ่านฐานข้อมูลทั้งหมดในครั้งเดียวไม่ทัน (ฐานข้อมูลใหญ่หรือเครื่องทำงานหนักอยู่) "
                         f"ยังไม่ได้ลบอะไร ลองใหม่ตอนเครื่องว่าง ({e.code})") from None
    return out


def _named_on_disk(places: Iterable[Path], known: set[str]) -> set[str]:
    """Files named in the flow files on disk: a folder's .json files (every level), or a file itself."""
    out: set[str] = set()
    for p in places:
        try:
            files = sorted(p.rglob("*.json")) if p.is_dir() else [p] if p.is_file() else []
        except OSError:
            continue
        for f in files:
            try:
                _shas_in(f.read_bytes(), known, out)
            except OSError:
                continue
    return out


def _named_in_files(c: Database, kept: set[str], known: set[str]) -> int:
    """Add to `kept` the files named in the text of kept files, and in theirs, ... How many were added."""
    import gridfs
    bucket = gridfs.GridFSBucket(c, bucket_name=BUCKET)
    todo, read, added = list(kept), set(), 0
    while todo:
        h = todo.pop()
        if h in read:
            continue
        read.add(h)
        try:
            src = bucket.open_download_stream_by_name(h)
        except gridfs.errors.NoFile:
            continue
        found: set[str] = set()
        tail = b""
        first = True
        while chunk := src.read(_READ):
            if first and b"\x00" in chunk[:4096]:
                break  # a picture, a PDF's insides, a zip: not text, names no file
            first = False
            _shas_in(tail + chunk, known, found)
            tail = chunk[-63:]
        for f in found - kept:
            kept.add(f)
            todo.append(f)
            added += 1
    return added


def _utc(d: Any) -> datetime | None:
    if not isinstance(d, datetime):
        return None
    return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d


def _look(db: Database, places: Iterable[Path], grace: timedelta) -> tuple[dict[str, Any], list[Any], datetime]:
    """(what unused() says, the stored files to delete, the time a file must be unused since)."""
    c = _c(db)
    started = time.monotonic()
    cut = _now() - grace  # taken before the snapshot: a file used after it is kept
    stored = list(c[FILES].find({}, {"filename": 1, "length": 1, "uploadDate": 1, "metadata.used_at": 1}))
    known = {d["filename"] for d in stored}
    kept = _named_in_databases(c, known)
    kept |= _named_on_disk(places, known)
    by_text = _named_in_files(c, kept, known)
    use = {"files": 0, "bytes": 0}
    recent = {"files": 0, "bytes": 0}
    unused = {"files": 0, "bytes": 0}
    doomed: list[Any] = []
    for d in stored:
        n = d.get("length") or 0
        if d["filename"] in kept:
            box = use
        else:
            times = [t for t in (_utc(d.get("uploadDate")), _utc((d.get("metadata") or {}).get("used_at")))
                     if isinstance(t, datetime)]
            if times and max(times) >= cut:
                box = recent
            else:
                box = unused
                doomed.append(d["_id"])
        box["files"] += 1
        box["bytes"] += n
    report = {"files": unused["files"], "bytes": unused["bytes"], "unused_days": grace.days,
              "in_use": use, "recent": recent, "named_in_files": by_text,
              "total": {"files": len(stored), "bytes": sum(d.get("length") or 0 for d in stored)},
              "seconds": round(time.monotonic() - started, 1)}
    return report, doomed, cut


def unused(db: Database, places: Iterable[Path], grace: timedelta = GRACE) -> dict[str, Any]:
    """How many stored files nothing names and nobody used for `grace` (files, bytes), with what stays: in use,
    or unused but newer. Reads only."""
    return _look(db, places, grace)[0]


def sweep(db: Database, places: Iterable[Path], grace: timedelta = GRACE) -> dict[str, Any]:
    """Delete the files unused() counts. A file stored or asked for since the look began stays (`kept_now`)."""
    report, doomed, cut = _look(db, places, grace)
    c = _c(db)
    size = {d["_id"]: d.get("length") or 0 for d in c[FILES].find({"_id": {"$in": doomed}}, {"length": 1})}
    deleted = freed = 0
    for fid in doomed:
        if _delete_if_idle(c, fid, cut):
            deleted += 1
            freed += size.get(fid, 0)
    return {**report, "deleted": deleted, "freed": freed, "kept_now": len(doomed) - deleted}
