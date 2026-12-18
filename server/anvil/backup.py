"""Backups of everything the Server keeps (phase 5 B): the database (flows' versions, runs, jobs, results,
machines, presets, files in packets) and the flow drafts in data/flows.

One backup = one zip in data/backups:
    manifest.json            what is inside (counts per collection, number of files)
    db/<collection>.jsonl    one document per line (MongoDB extended JSON, so dates and bytes survive)
    blobs/<sha256>           the files in packets / panels / scripts, as they are (GridFS bucket "blobs")
    flows/<name>.json        the drafts on the canvas (old-style flows not in a folder)
    projects/<name>/...      every project folder on this machine's list, as it is
    projects.json            that list (data/projects.json): where each folder was

The server's secrets (data/server-secrets.json, worker key files) are NOT in a backup: on Windows they only
open for this user on this machine. Machines that joined keep working after a restore (their keys are checked
against the workers collection, which is in the backup); a restore on a new PC makes a new join code.

Restore runs from the command line with the Server off (anvil_cli.py restore <zip>), and first makes a
backup of what is there now, so a restore can itself be undone.
"""

from __future__ import annotations

import json
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bson import json_util
from pymongo.database import Database

FORMAT = "anvil-backup/1"
AUTO_KEEP = int(os.environ.get("ANVIL_BACKUP_KEEP", "2"))  # 2 since 16 Dec 2026 (owner: "ปรับให้เหลือ 2 เกินลบทิ้ง"; was 7)
NAME_RE = re.compile(r"^anvil-(auto|manual|before-restore)-(\d{8}-\d{6})(-\d+)?\.zip$")
BLOB_COLLECTIONS = ("blobs.files", "blobs.chunks")


def backup_dir(data_dir: Path) -> Path:
    return Path(os.environ.get("ANVIL_BACKUP_DIR", data_dir / "backups"))


def _stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _projects(data_dir: Path) -> dict[str, Path]:
    """name → folder of every project on the list (data/projects.json)."""
    try:
        j = json.loads((data_dir / "projects.json").read_text(encoding="utf-8"))
        return {n: Path(e["path"]) for n, e in (j.get("projects") or {}).items()}
    except (OSError, ValueError, KeyError, AttributeError):
        return {}


def make_backup(db: Database, data_dir: Path, flow_dir: Path, kind: str = "manual") -> dict[str, Any]:
    """Safe while the Server runs: each database (the central one, then every factory's own) is read from its
    own snapshot, so a run that moves on while the backup is made is in it as it was at one moment. MongoDB keeps
    a snapshot only minSnapshotHistoryWindowInSeconds (300 s): one snapshot over everything stopped fitting on
    27 Nov 2026 (the stored files alone take minutes), while one database takes seconds. The stored files are
    copied after the databases, plainly (see _write). Only when MongoDB still cannot keep a snapshot is the
    whole backup read again plainly; the manifest says which ("snapshot": true / false)."""
    from pymongo.errors import OperationFailure
    dest = backup_dir(data_dir)
    dest.mkdir(parents=True, exist_ok=True)
    stamp = _stamp()
    name, n = f"anvil-{kind}-{stamp}.zip", 1
    while (dest / name).exists():  # two backups in the same second
        n += 1
        name = f"anvil-{kind}-{stamp}-{n}.zip"
    part = dest / (name + ".part")
    where = _collections(db)
    try:
        try:
            _write(db, part, flow_dir, kind, True, where, data_dir)
        except OperationFailure as e:
            if e.code not in SNAPSHOT_LOST:
                raise  # anything else is a real fault: say it, do not hide it behind a plain read
            _write(db, part, flow_dir, kind, False, _collections(db), data_dir)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    os.replace(part, dest / name)
    if kind == "auto":
        prune(data_dir)
    return describe(dest / name)


# The snapshot could not be kept: SnapshotTooOld (239, older than MongoDB keeps history for) and
# SnapshotUnavailable (246, a collection was made again after the snapshot's moment). Only these fall back.
SNAPSHOT_LOST = (239, 246)


def _collections(db: Database) -> dict[str, list[str]]:
    """The collections to back up, listed before the snapshot opens: MongoDB does not list collections inside a
    snapshot (code 72), the same as blobs._named_in_databases. "" is the central database, every other key a
    factory (factory_dbs). A collection or factory made after this list is in the next backup."""
    from .store import REGISTRY, db_name, plain
    db = plain(db)
    out = {"": sorted(c for c in db.list_collection_names()
                      if c not in BLOB_COLLECTIONS and not c.startswith("system."))}
    for reg in db[REGISTRY].find({}, {"_id": 1}):
        out[reg["_id"]] = sorted(c for c in db.client[db_name(db, reg["_id"])].list_collection_names()
                                 if not c.startswith("system."))
    return out


def _write(db: Database, part: Path, flow_dir: Path, kind: str, snap: bool, where: dict[str, list[str]],
           data_dir: Path | None = None) -> None:
    """snap: every database is read from its own snapshot (a new session each, so no one snapshot has to last
    the whole backup); False: everything is read plainly."""
    import contextlib
    import gridfs
    from .store import plain
    db = plain(db)  # every collection by name, whatever it is

    def one_moment():
        return db.client.start_session(snapshot=True) if snap else contextlib.nullcontext(None)

    def dump(f, cursor) -> int:
        c = 0
        for doc in cursor:
            f.write(json_util.dumps(doc, json_options=json_util.CANONICAL_JSON_OPTIONS).encode("utf-8") + b"\n")
            c += 1
        return c

    counts: dict[str, int] = {}
    files = 0
    from .store import REGISTRY, db_name
    with zipfile.ZipFile(part, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        with one_moment() as s:  # the central database
            for coll in where[""]:
                with z.open(f"db/{coll}.jsonl", "w") as f:
                    counts[coll] = dump(f, db[coll].find({}, batch_size=500, session=s))
            regs = list(db[REGISTRY].find({}, session=s))
        # every factory's own database (phase 7 10D): factories/<key>/<collection>.jsonl, each at its own moment.
        # A run lives in one factory, so its jobs and pieces agree; a piece crossing between two factories just
        # then may be in both or in neither.
        factories: dict[str, dict[str, Any]] = {}
        for reg in regs:
            if reg["_id"] not in where:
                continue  # made after the list: its collections are not known yet, it is in the next backup
            fdb = db.client[db_name(db, reg["_id"])]
            fc: dict[str, int] = {}
            with one_moment() as s:
                for coll in where[reg["_id"]]:
                    with z.open(f"factories/{reg['_id']}/{coll}.jsonl", "w") as f:
                        fc[coll] = dump(f, fdb[coll].find({}, batch_size=500, session=s))
            factories[reg["_id"]] = {"name": reg.get("name"), "collections": fc}
        # The stored files come after every database, read plainly: a file is named by its content (sha256) and
        # never changes, so when it is copied does not matter, and listing them only now means every file a
        # document above names is here (one stored meanwhile is here too, unused). They are most of a backup's
        # time: inside the one snapshot they made it older than MongoDB keeps.
        bucket = gridfs.GridFSBucket(db, bucket_name="blobs")
        seen: set[str] = set()
        for fdoc in db["blobs.files"].find({}, {"filename": 1}):
            fn = fdoc["filename"]
            if fn in seen:
                continue
            seen.add(fn)
            try:
                src = bucket.open_download_stream(fdoc["_id"])
            except gridfs.errors.NoFile:
                continue  # swept since the list: only files nothing names for 7 days are (blobs.sweep)
            with src, z.open(zipfile.ZipInfo(f"blobs/{fn}", date_time=(2020, 1, 1, 0, 0, 0)), "w") as out:
                while chunk := src.read(1 << 20):
                    out.write(chunk)
            files += 1
        flows = 0
        if flow_dir.exists():
            for p in sorted(flow_dir.glob("*.json")):
                z.write(p, f"flows/{p.name}")
                flows += 1
        projects = 0
        if data_dir is not None and (data_dir / "projects.json").is_file():
            z.write(data_dir / "projects.json", "projects.json")
            for name, folder in _projects(data_dir).items():
                if not folder.is_dir():
                    continue
                for p in sorted(folder.rglob("*")):
                    if p.is_file() and not p.name.startswith(".tmp-"):
                        z.write(p, f"projects/{name}/{p.relative_to(folder).as_posix()}")
                projects += 1
        manifest = {"format": FORMAT, "created_at": datetime.now(timezone.utc).isoformat(), "kind": kind,
                    "snapshot": snap, "collections": counts, "factories": factories, "blobs": files,
                    "flows": flows, "projects": projects}
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))


def describe(p: Path) -> dict[str, Any]:
    m = NAME_RE.match(p.name)
    try:
        with zipfile.ZipFile(p) as z:
            man = json.loads(z.read("manifest.json"))
    except Exception:
        man = {}
    return {"name": p.name, "path": str(p), "size": p.stat().st_size, "kind": m.group(1) if m else "?",
            "created_at": man.get("created_at"), "flows": man.get("flows"), "blobs": man.get("blobs"),
            "projects": man.get("projects"), "snapshot": man.get("snapshot"),
            "runs": _runs_in(man)}


def _runs_in(man: dict[str, Any]) -> int | None:
    """Runs in a backup: in the one shared database (before phase 7 10D) or in every factory's own."""
    old = (man.get("collections") or {}).get("runs")
    per = [(f.get("collections") or {}).get("runs") or 0 for f in (man.get("factories") or {}).values()]
    if old is None and not per:
        return None
    return (old or 0) + sum(per)


def list_backups(data_dir: Path) -> list[dict[str, Any]]:
    d = backup_dir(data_dir)
    if not d.exists():
        return []
    return [describe(p) for p in sorted(d.glob("anvil-*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)]


def prune(data_dir: Path) -> None:
    """Keep the newest AUTO_KEEP automatic backups; ones made by hand or before a restore are never removed."""
    autos = sorted(backup_dir(data_dir).glob("anvil-auto-*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    for p in autos[AUTO_KEEP:]:
        p.unlink(missing_ok=True)


def last_auto_age_hours(data_dir: Path) -> float | None:
    autos = list(backup_dir(data_dir).glob("anvil-auto-*.zip")) if backup_dir(data_dir).exists() else []
    if not autos:
        return None
    newest = max(p.stat().st_mtime for p in autos)
    return (datetime.now().timestamp() - newest) / 3600


def check(zip_path: Path) -> dict[str, Any]:
    """Open a backup and check every part reads (CRC); returns its manifest."""
    with zipfile.ZipFile(zip_path) as z:
        man = json.loads(z.read("manifest.json"))
        if man.get("format") != FORMAT:
            raise ValueError(f"ไม่ใช่ไฟล์สำรองของ ANVIL ({man.get('format')!r})")
        bad = z.testzip()
        if bad:
            raise ValueError(f"ไฟล์สำรองเสีย: {bad}")
    return man


def restore(db: Database, zip_path: Path, data_dir: Path, flow_dir: Path) -> dict[str, Any]:
    """Put a backup back: every collection is replaced by the one in the backup (collections the backup does not
    have are emptied), files are re-stored, and data/flows is replaced (the old folder is kept beside it).
    The caller makes sure the Server is off."""
    import gridfs
    from .db import ensure_indexes
    man = check(zip_path)
    before = make_backup(db, data_dir, flow_dir, kind="before-restore")
    from .store import drop_all, plain
    db = plain(db)  # every collection by name: a backup from before 10D has runs in the central database
    drop_all(db)  # every factory's own database goes; the backup's come back below
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        in_backup = {n[3:-6] for n in names if n.startswith("db/") and n.endswith(".jsonl")}
        for coll in db.list_collection_names():
            if not coll.startswith("system.") and (coll in BLOB_COLLECTIONS or coll not in in_backup):
                db.drop_collection(coll)
        for coll in sorted(in_backup):
            db.drop_collection(coll)
            batch: list[dict[str, Any]] = []
            with z.open(f"db/{coll}.jsonl") as f:
                for line in f:
                    if line.strip():
                        batch.append(json_util.loads(line.decode("utf-8")))
                    if len(batch) >= 500:
                        db[coll].insert_many(batch, ordered=False)
                        batch = []
            if batch:
                db[coll].insert_many(batch, ordered=False)
        # the factories' own databases (phase 7 10D). A backup from before has none: its runs are in the shared
        # collections restored above, and the Server moves them into factories when it next starts.
        from .store import db_name, ensure_factory_indexes
        if not any(n.startswith("factories/") for n in names):
            db.settings.delete_one({"_id": "split_10d"})
        for n in sorted(names):
            parts = n.split("/")
            if len(parts) != 3 or parts[0] != "factories" or not parts[2].endswith(".jsonl"):
                continue
            fdb = db.client[db_name(db, parts[1])]
            coll = parts[2][:-6]
            batch = []
            with z.open(n) as f:
                for line in f:
                    if line.strip():
                        batch.append(json_util.loads(line.decode("utf-8")))
                    if len(batch) >= 500:
                        fdb[coll].insert_many(batch, ordered=False)
                        batch = []
            if batch:
                fdb[coll].insert_many(batch, ordered=False)
        for key in {n.split("/")[1] for n in names if n.startswith("factories/") and n.count("/") == 2}:
            ensure_factory_indexes(db.client[db_name(db, key)])
        bucket = gridfs.GridFSBucket(db, bucket_name="blobs")
        for n in names:
            if n.startswith("blobs/") and len(n) > 6:
                with z.open(n) as src:
                    bucket.upload_from_stream(n[6:], src)
        flows = [n for n in names if n.startswith("flows/") and n.endswith(".json")]
        kept = None
        if flow_dir.exists() and any(flow_dir.iterdir()):
            kept = flow_dir.with_name(f"{flow_dir.name}.before-restore-{_stamp()}")
            flow_dir.rename(kept)
        flow_dir.mkdir(parents=True, exist_ok=True)
        for n in flows:
            name = Path(n).name
            if name and "/" not in n[6:] and ".." not in name:
                (flow_dir / name).write_bytes(z.read(n))
        # project folders go back where they were; a folder there now is kept beside it (.before-restore-…)
        restored_projects = 0
        if "projects.json" in names:
            reg = json.loads(z.read("projects.json"))
            stamp = _stamp()
            for pname, e in (reg.get("projects") or {}).items():
                prefix = f"projects/{pname}/"
                members = [n for n in names if n.startswith(prefix) and not n.endswith("/")]
                if not members or not isinstance(e, dict) or not e.get("path"):
                    continue
                folder = Path(e["path"])
                if folder.exists():
                    folder.rename(folder.with_name(f"{folder.name}.before-restore-{stamp}"))
                for n in members:
                    rel = n[len(prefix):]
                    if ".." in rel.split("/"):
                        continue
                    target = folder.joinpath(*rel.split("/"))
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(z.read(n))
                restored_projects += 1
            (data_dir / "projects.json").write_bytes(z.read("projects.json"))
    ensure_indexes(db)
    return {"restored": zip_path.name, "created_at": man.get("created_at"), "collections": man.get("collections"),
            "blobs": man.get("blobs"), "flows": len(flows), "projects": restored_projects, "before": before["path"],
            "old_flows": str(kept) if kept else None}
