"""Phase 7 item 143, once: saved flow versions from before it keep every box's AGENTS.md twice (in "flow" and in
"compiled"), so one version of a 126-box factory was 16 MB, MongoDB's ceiling. This rewrites them the way a new
version is kept: each AGENTS.md once in the files (by sha256), {"agents_md_ref": {sha256, size}} in its place.

Nothing a run reads changes: before a version is written back, every box's AGENTS.md is read back from the files
and must be the same text, letter for letter; a version that differs is left as it was and named.

    server\\.venv\\Scripts\\python scripts\\shrink-versions.py            # look only: what it would save
    server\\.venv\\Scripts\\python scripts\\shrink-versions.py --apply    # write (needs a backup made in the last 2 h)

Make the backup first (server\\anvil_cli.py backup, or "สำรองตอนนี้" in the เครื่อง tab) and run it while no machine
is busy. MongoDB reuses the freed space; the files on disk shrink only after its compact command.
"""

import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))

from bson import BSON  # noqa: E402

from anvil import queue as q  # noqa: E402
from anvil import store  # noqa: E402
from anvil.backup import backup_dir  # noqa: E402
from anvil.db import DB_NAME, MONGO_URI  # noqa: E402


def connect():
    """The database as it is: not db.connect, which also runs the moves a Server makes when it starts (a Server
    still running the code from before them must not have its data moved under it)."""
    from pymongo import MongoClient
    return store.guarded(MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=5000)[DB_NAME])


def texts(doc: dict) -> dict[str, str]:
    """Every AGENTS.md text a version holds, by where it sits."""
    out = {}
    for i, n in enumerate((doc.get("flow") or {}).get("nodes") or []):
        ex = n.get("executor") if isinstance(n, dict) else None
        if isinstance(ex, dict) and isinstance(ex.get("agents_md"), str) and ex["agents_md"]:
            out[f"flow.nodes[{i}]"] = ex["agents_md"]
    for bid, b in ((doc.get("compiled") or {}).get("boxes") or {}).items():
        ex = b.get("executor")
        if isinstance(ex, dict) and isinstance(ex.get("agents_md"), str) and ex["agents_md"]:
            out[f"compiled.boxes.{bid}"] = ex["agents_md"]
    return out


def read_back(f, doc: dict) -> dict[str, str]:
    """The AGENTS.md texts of a rewritten version, read from the files (not from memory)."""
    import gridfs
    bucket = gridfs.GridFSBucket(f, bucket_name="blobs")
    out = {}

    def one(where, ex):
        ref = ex.get("agents_md_ref") if isinstance(ex, dict) else None
        if isinstance(ref, dict):
            raw = bucket.open_download_stream_by_name(ref["sha256"]).read()
            if hashlib.sha256(raw).hexdigest() != ref["sha256"]:
                raise ValueError(f"{where}: ไฟล์ในคลังไม่ตรงกับ sha256")
            out[where] = raw.decode("utf-8")
    for i, n in enumerate((doc.get("flow") or {}).get("nodes") or []):
        one(f"flow.nodes[{i}]", n.get("executor") if isinstance(n, dict) else None)
    for bid, b in ((doc.get("compiled") or {}).get("boxes") or {}).items():
        one(f"compiled.boxes.{bid}", b.get("executor"))
    return out


def as_refs(doc: dict) -> dict:
    """The version as --apply would write it, worked out without writing anything (for the look-only run)."""
    def one(ex):
        if isinstance(ex, dict) and isinstance(ex.get("agents_md"), str) and ex["agents_md"]:
            raw = ex["agents_md"].encode("utf-8")
            return {**{k: v for k, v in ex.items() if k != "agents_md"},
                    "agents_md_ref": {"sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw)}}
        return ex
    flow = doc.get("flow") or {}
    nodes = [{**n, "executor": one(n["executor"])} if isinstance(n, dict) and "executor" in n else n for n in flow.get("nodes") or []]
    boxes = {k: {**b, "executor": one(b["executor"])} if "executor" in b else b for k, b in doc["compiled"].get("boxes", {}).items()}
    return {**doc, "flow": {**flow, "nodes": nodes}, "compiled": {**doc["compiled"], "boxes": boxes}}


def recent_backup(hours: float = 2.0) -> Path | None:
    data = Path(os.environ.get("ANVIL_DATA_DIR", ROOT / "data"))
    files = sorted(backup_dir(data).glob("anvil-*.zip"), key=lambda p: p.stat().st_mtime)
    return files[-1] if files and time.time() - files[-1].stat().st_mtime < hours * 3600 else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="เขียนจริง (ต้องมีไฟล์สำรองที่ทำภายใน 2 ชั่วโมง)")
    a = ap.parse_args()
    if a.apply:
        b = recent_backup()
        if b is None:
            print("ยังไม่มีไฟล์สำรองที่ทำภายใน 2 ชั่วโมง: สั่ง anvil_cli.py backup ก่อน แล้วค่อยรันอีกครั้ง")
            return 2
        print(f"ไฟล์สำรอง: {b.name}")
    db = connect()
    before = after = n_done = n_skip = 0
    wrong = []
    for f in store.all_factories(db):
        for doc in f.real["flow_versions"].find({}):
            had = texts(doc)
            if not had:
                continue
            if a.apply:  # the texts go into the files (each once), then are read back from there
                flow, compiled = q.agents_out(f, doc.get("flow") or {}, doc["compiled"])
                new = {**doc, "flow": flow, "compiled": compiled}
                if read_back(f, new) != had:
                    wrong.append(f"{f.flow} / {doc['_id']}")
                    n_skip += 1
                    continue
            else:
                new = as_refs(doc)
            size0, size1 = len(BSON.encode(doc)), len(BSON.encode(new))
            before, after, n_done = before + size0, after + size1, n_done + 1
            if a.apply:
                f.real["flow_versions"].replace_one({"_id": doc["_id"]}, new)
    word = "ย่อแล้ว" if a.apply else "ย่อได้"
    print(f"{word} {n_done} รุ่น: {before / 1e6:.1f} MB → {after / 1e6:.1f} MB (ข้อความ AGENTS.md เก็บครั้งเดียวในคลังไฟล์)")
    if wrong:
        print(f"ไม่ได้แตะ {n_skip} รุ่น เพราะอ่านกลับมาแล้วข้อความไม่ตรง:")
        for w in wrong:
            print("  -", w)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
