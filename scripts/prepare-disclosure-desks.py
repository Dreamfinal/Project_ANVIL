"""Prepare backed-up, reviewable replacements for the two news factory projects."""

import argparse
import ast
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLIENT = Path(__file__).with_name("disclosure_client.py")
FLOW = "ผัง.anvil.json"
BOXES = {"s12_index_entry", "s12_index_scan"}
FUNCTIONS = {"encode", "load", "write", "instant", "window", "input_object", "emit",
             "merge_entries", "bundle", "specs", "valid_url", "validate_entry"}
NAMES = {"TZ", "WAIT_CHECKS", "SOURCES"}
INDEX_NAME = "ดัชนีประกาศร่วม 1.2"
FACTORIES = ("โรงงานข่าว สูตร2", "โรงงานข่าว สูตร2 v2")


def upgrade(source: str) -> str:
    tree = ast.parse(source)
    lines = source.splitlines()
    fragments = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            keep = all(n.name not in ("base64", "zlib") for n in node.names)
        elif isinstance(node, ast.Assign):
            keep = any(isinstance(t, ast.Name) and t.id in NAMES for t in node.targets)
        else:
            keep = isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS
        if keep:
            fragments.append("\n".join(lines[node.lineno - 1:node.end_lineno]))
    required = {"route", "request_work", "save", "specs", "bundle"}
    if not required <= {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}:
        raise ValueError("เครื่องมือดัชนีเดิมมีรูปแบบต่างจากที่คาด")
    script = "\n\n".join([*fragments, CLIENT.read_text(encoding="utf-8"),
                          "\n".join(lines[tree.body[-1].lineno - 1:])]) + "\n"
    compile(script, "index_desk.py", "exec")
    return script


def prepare(project: Path, notes: dict[str, str]) -> dict[Path, bytes]:
    document = json.loads((project / FLOW).read_bytes())
    changes = {}
    boxes = [n for n in document["nodes"] if n["id"] in BOXES]
    if {n["id"] for n in boxes} != BOXES:
        raise ValueError(f"ไม่พบกล่องดัชนีทั้งสองใน {project}")
    for node in boxes:
        path = Path(node["folder"]) / "เครื่องมือ" / "index_desk.py"
        original = (project / path).read_bytes()
        if b"ANVIL_DISCLOSURE_URL" in original:
            raise ValueError(f"เครื่องมือนี้ปรับไปแล้ว {project / path}")
        content = upgrade(original.decode("utf-8-sig")).encode("utf-8")
        changes[path] = content
        if node["id"] == "s12_index_scan":
            instructions = Path(node["folder"]) / "AGENTS.md"
            wording = (project / instructions).read_bytes()
            old = "ช่วง start ถึง through".encode()
            if old in wording:
                changes[instructions] = wording.replace(old, "ช่วง scan_from ถึง through".encode())
        for ref in node["executor"]["scripts"]:
            if ref["name"] == path.name:
                ref.update(sha256=hashlib.sha256(content).hexdigest(), size=len(content))
        # the old index and lease Notes come off: the box reaches the index by requiring disclosure-cache
        node["notes"] = [n for n in node.get("notes", []) if n["id"] not in notes.values()]
        node["requires"] = list(dict.fromkeys([*(node.get("requires") or []), "disclosure-cache"]))
    changes[Path(FLOW)] = (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return changes


def write_atomic(path: Path, data: bytes) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(data)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def seed(notes: dict, *, dry_run: bool) -> None:
    sys.path.insert(0, str(ROOT / "server"))
    from pymongo import MongoClient
    from anvil import disclosures, store
    from anvil.db import DB_NAME, MONGO_URI

    with MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=5000) as client:
        for name in FACTORIES:
            db = store.for_flow(client[DB_NAME], name, create=False)
            note = db.notes.find_one({"_id": notes[name][INDEX_NAME], "name": INDEX_NAME}) if db is not None else None
            if note is None:
                raise ValueError(f"ไม่พบ Note ดัชนีของ {name}")
            result = disclosures.import_note(db, note.get("text") or "{}", dry_run=dry_run)
            print(name, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="empty workspace directory for prepared files and originals")
    parser.add_argument("notes", type=Path, help="JSON mapping factory name to Note name and ID")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="install only if original files still match the backup")
    mode.add_argument("--check-notes", action="store_true", help="validate the live Note contents without writing")
    mode.add_argument("--seed", action="store_true", help="seed fresh cache keys from the Notes after stopping old jobs")
    args = parser.parse_args()
    projects = json.loads((ROOT / "data" / "projects.json").read_bytes())["projects"]
    notes = json.loads(args.notes.read_bytes())
    if args.check_notes or args.seed:
        seed(notes, dry_run=args.check_notes)
        return
    queued = []
    for name in FACTORIES:
        project = Path(projects[name]["path"])
        backup = args.destination / name / "ก่อนแก้"
        staged = args.destination / name / "หลังแก้"
        if args.apply:
            if not (staged / FLOW).is_file():
                raise ValueError(f"ไม่มีฉบับเตรียมไว้สำหรับ {name}")
            for original in sorted(backup.rglob("*"), key=lambda p: p.name == FLOW):
                if original.is_file():
                    relative = original.relative_to(backup)
                    target = project / relative
                    if target.read_bytes() != original.read_bytes():
                        raise ValueError(f"ไฟล์ถูกแก้ระหว่างเตรียม {target}")
                    queued.append((target, (staged / relative).read_bytes(), original.read_bytes()))
        else:
            if backup.exists() or staged.exists():
                raise ValueError(f"ปลายทางมีข้อมูลแล้ว {backup.parent}")
            for relative, content in prepare(project, notes[name]).items():
                for folder, data in ((staged, content), (backup, (project / relative).read_bytes())):
                    path = folder / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
            print(f"เตรียม {name} แล้ว")
    updated = []
    try:
        for target, data, old in queued:
            write_atomic(target, data)
            updated.append((target, old))
    except OSError:
        for target, old in reversed(updated):
            write_atomic(target, old)
        raise
    if queued:
        print(f"เปลี่ยนไฟล์แล้ว {len(queued)} ไฟล์")


if __name__ == "__main__":
    main()
