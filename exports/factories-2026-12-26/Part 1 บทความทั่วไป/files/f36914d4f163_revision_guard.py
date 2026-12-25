"""Register immutable research revisions and reject stale inputs before packing.

This is a file-integrity guard, not a search or article-writing engine. Paths in
plans/manifests are relative to the team root. Read-only commands never modify a
pack or select a result by filename similarity or modification time.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tempfile
from urllib.parse import unquote, urlsplit
import uuid


DISPATCHER = "02-0-ตัวแจกงาน"
PACKER = "02-10-Packงานส่ง"
# Format 5: one work order per category and one QC station per category. Categories 1-9, then 11-12
# (owner 18 Nov 2026, to cover every web category of พี่หวาน). There is no category 10: `02-10-` is the packer.
CATEGORY_FORMAT = 5
CATEGORY_NAMES = {
    1: "โบรกเกอร์และใบอนุญาต", 2: "ความรู้พื้นฐานการเทรด", 3: "แพลตฟอร์มและเครื่องมือ", 4: "Indicator",
    5: "กลยุทธ์และระบบเทรด", 6: "ความเสี่ยงและจิตวิทยา", 7: "ข่าวเศรษฐกิจและทองคำ", 8: "คริปโต", 9: "Social",
    11: "หุ้น ดัชนี และสินค้าโภคภัณฑ์", 12: "Prop firm",
}


def qc_dir(category):
    return f"02-{category}Q-QCหมวด{category}"


QC_DIRS = {number: qc_dir(number) for number in CATEGORY_NAMES}


def researcher_category(researcher):
    match = re.match(r"02-([1-9][0-9]?)-", researcher)
    require(match and int(match.group(1)) in CATEGORY_NAMES, f"Invalid researcher directory: {researcher}")
    return int(match.group(1))
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".svg"}
STATUSES = ("ตอบแล้ว", "ตอบได้บางส่วน", "ยังหาไม่เจอ")
HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")
REVISION_PATTERN = re.compile(r"^R([0-9]{3,})$")


class GuardError(ValueError):
    """An input or candidate cannot safely be used for this revision."""


def require(condition, message):
    if not condition:
        raise GuardError(message)


def private_dir(prefix="tmp", dir=None):
    """A new empty folder with an unpredictable name (like tempfile.mkdtemp), made with a plain mkdir.

    On Windows, Python 3.12.4+ gives every mkdtemp/TemporaryDirectory folder an owner-only ACL. Codex's
    Windows sandbox (a restricted token) can create such a folder but cannot write inside it, so every
    box run under Codex stopped with "Permission denied" (ANVIL run of 23 Nov 2026). A plain mkdir
    inherits the parent's permissions, which the sandbox may write. Returns the path as text, like mkdtemp."""
    parent = Path(tempfile.gettempdir() if dir is None else dir)
    for _ in range(100):
        path = parent / f"{prefix}{uuid.uuid4().hex[:12]}"
        try:
            path.mkdir()
        except FileExistsError:
            continue
        return os.path.abspath(path)
    raise FileExistsError(f"No free temporary folder name under {parent}")


def _remove_read_only(function, path, _error):
    """rmtree error hook: clear the read-only flag and try once more (as TemporaryDirectory does)."""
    os.chmod(path, 0o700)
    function(path)


@contextmanager
def private_tempdir(prefix="tmp", dir=None):
    """private_dir that is removed afterwards (replaces tempfile.TemporaryDirectory for the same reason).
    A folder that still cannot be removed raises, like TemporaryDirectory: nothing is left behind silently."""
    path = private_dir(prefix, dir)
    try:
        yield path
    finally:
        # onexc exists only from Python 3.12; older versions (a 3.11 worker failed every QC job on
        # 25 Nov 2026 with "unexpected keyword argument 'onexc'") take onerror, whose third value is exc_info.
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=_remove_read_only)
        else:
            shutil.rmtree(path, onerror=_remove_read_only)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise GuardError(f"Cannot read JSON {path}: {error}") from error


def safe_name(value, label):
    require(isinstance(value, str) and value.strip() == value and bool(value), f"Invalid {label}")
    require(value not in (".", "..") and not re.search(r'[\\/:*?"<>|\x00-\x1f]', value), f"Unsafe {label}: {value}")
    require(not value.endswith((".", " ")), f"Unsafe {label}: {value}")
    require(value.split(".")[0].upper() not in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}, f"Reserved {label}: {value}")
    return value


def team_path(root, relative):
    require(isinstance(relative, str) and relative and "\\" not in relative, "Use a nonempty team-relative POSIX path")
    parts = PurePosixPath(relative)
    require(not parts.is_absolute() and all(part not in (".", "..") for part in parts.parts), f"Unsafe relative path: {relative}")
    require(not re.match(r"^[A-Za-z]:", relative), f"Absolute path is not allowed: {relative}")
    target = root.joinpath(*parts.parts)
    require(target.resolve().is_relative_to(root.resolve()), f"Path escapes team root: {relative}")
    return target


def read_bytes(path, label):
    try:
        require(path.is_file(), f"Missing {label}: {path}")
        return path.read_bytes()
    except OSError as error:
        raise GuardError(f"Cannot read {label} {path}: {error}") from error


def markdown(path, label):
    try:
        return read_bytes(path, label).decode("utf-8-sig").replace("\r\n", "\n")
    except UnicodeError as error:
        raise GuardError(f"{label} is not UTF-8: {path}") from error


def field(text, name):
    matches = re.findall(r"^- " + re.escape(name) + r":[^\S\r\n]*(.*)$", text, re.M)
    require(len(matches) == 1, f"Expected one field '{name}', found {len(matches)}")
    value = matches[0].strip()
    if value.startswith("`") and value.endswith("`"):
        value = value[1:-1]
    return value


def identity_fields(text, manifest):
    expected = {
        "รหัสบทความ": manifest["article_code"],
        "ฉบับงาน": manifest["revision"],
        "SHA-256 เอกสารต้นทาง": manifest["source_sha256"],
        "เอกสารต้นทางฉบับนี้": manifest["source_snapshot"],
        "ทะเบียนฉบับงาน": manifest["manifest"],
    }
    for name, value in expected.items():
        require(field(text, name) == value, f"Revision identity mismatch in '{name}'; expected {value}")


def validate_plan(root, supplied):
    require(isinstance(supplied, dict), "Plan must be a JSON object")
    plan = json.loads(json.dumps(supplied, ensure_ascii=False))
    for key in ("article", "article_code", "source", "source_type", "jobs"):
        require(key in plan, f"Missing plan field: {key}")
    safe_name(plan["article"], "article")
    require(isinstance(plan["article_code"], str) and re.fullmatch(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*", plan["article_code"]), "Invalid article_code")
    require(plan["source_type"] in ("Brief", "Angle Plan"), "source_type must be Brief or Angle Plan")
    source = team_path(root, plan["source"])
    require(PurePosixPath(plan["source"]).parts[:2] == (DISPATCHER, "input"), "Source must be in the dispatcher input directory")
    require(source.suffix.lower() in (".md", ".json"), "Source extension must be .md or .json")
    source_data = read_bytes(source, "live source")
    if "source_sha256" in plan:
        require(plan["source_sha256"] == sha256(source_data), "Brief changed since the dispatch plan was prepared")
    try:
        decoded = source_data.decode("utf-8-sig")
        if source.suffix.lower() == ".json":
            json.loads(decoded)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise GuardError(f"Source is not valid UTF-8 {source.suffix}: {error}") from error
    require(isinstance(plan["jobs"], list), "jobs must be a list")
    topics = []
    for job in plan["jobs"]:
        require(isinstance(job, dict), "Each job must be an object")
        for key in ("topic_id", "title", "researcher", "short_title", "questions"):
            require(key in job, f"Missing job field: {key}")
        require(isinstance(job["topic_id"], str) and re.fullmatch(r"H1|H2-[1-9][0-9]*", job["topic_id"]), "Invalid topic_id")
        require(job["topic_id"] not in topics, f"Duplicate topic_id: {job['topic_id']}")
        topics.append(job["topic_id"])
        require(isinstance(job["title"], str) and job["title"].strip() == job["title"] and job["title"], "Invalid job title")
        safe_name(job["short_title"], "short_title")
        require(isinstance(job["researcher"], str) and re.fullmatch(r"02-[1-9][0-9]?-[^/\\]+", job["researcher"])
                and int(job["researcher"].split("-")[1]) in CATEGORY_NAMES, "Invalid researcher directory")
        require(team_path(root, job["researcher"]).is_dir(), f"Researcher directory does not exist: {job['researcher']}")
        require(isinstance(job["questions"], list) and 2 <= len(job["questions"]) <= 5, "A job needs 2-5 questions")
        require(all(isinstance(q, str) and q and q.strip() == q for q in job["questions"]), "Invalid question")
        require(len(set(job["questions"])) == len(job["questions"]), "Duplicate job questions")
        job.setdefault("h3", [])
        require(isinstance(job["h3"], list) and all(isinstance(h, str) and h and h.strip() == h for h in job["h3"]), "Invalid h3 list")
    return plan, source_data


def article_directory(root, article):
    return root / DISPATCHER / "output" / article


@contextmanager
def creation_lock(directory):
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / ".revision-create.lock"
    try:
        with lock.open("x", encoding="utf-8") as handle:
            handle.write(str(os.getpid()))
    except FileExistsError as error:
        raise GuardError(f"Another dispatcher holds the revision lock: {lock}") from error
    try:
        yield
    finally:
        lock.unlink()


def atomic_json(path, value):
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as handle:
            handle.write(json_bytes(value))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def ensure_unique_code(root, article, code):
    output = root / DISPATCHER / "output"
    if not output.exists():
        return
    for pointer in output.glob("*/ฉบับล่าสุด.json"):
        item = read_json(pointer)
        require(item.get("article_code") != code or item.get("article") == article, f"Article code already belongs to another article: {code}")
    for table in output.glob("*ตารางแจกงาน*.md"):
        text = markdown(table, "distribution table")
        codes = re.findall(r"^- รหัสบทความ:\s*(\S+)", text, re.M)
        names = re.findall(r"^- ชื่อบทความ:\s*(.+)$", text, re.M)
        if code in codes and names:
            require(names[0].strip() == article, f"Article code already belongs to another article: {code}")


def create_revision(root, supplied, force_new=False):
    root = Path(root).resolve()
    plan, _ = validate_plan(root, supplied)
    directory = article_directory(root, plan["article"])
    with creation_lock(directory):
        plan, source_data = validate_plan(root, supplied)
        ensure_unique_code(root, plan["article"], plan["article_code"])
        source_hash = sha256(source_data)
        plan_hash = sha256(json_bytes(plan))
        pointer_path = directory / "ฉบับล่าสุด.json"
        previous = None
        if pointer_path.exists():
            pointer = read_json(pointer_path)
            require(pointer.get("article_code") == plan["article_code"], "Existing article uses a different article code")
            previous = pointer.get("revision")
            if not force_new and pointer.get("source_sha256") == source_hash and pointer.get("plan_sha256") == plan_hash:
                manifest = inspect_revision(root, pointer["manifest"])
                return {**manifest, "created": False}
        revisions = directory / "ฉบับงาน"
        numbers = [int(match.group(1)) for child in revisions.iterdir() if child.is_dir() and (match := REVISION_PATTERN.fullmatch(child.name))] if revisions.exists() else []
        legacy_pack = root / PACKER / "output" / plan["article"]
        if legacy_pack.exists() and not numbers:
            prior_file = legacy_pack / (plan["article"] + ".md")
            if prior_file.is_file():
                prior_codes = re.findall(r"^- รหัสบทความ:\s*(\S+)", markdown(prior_file, "legacy pack"), re.M)
                require(not prior_codes or prior_codes == [plan["article_code"]], "Legacy pack uses a different article code")
            previous = "legacy"
        number = max(numbers, default=1 if legacy_pack.exists() else 0) + 1
        revision = f"R{number:03d}"
        revision_rel = f"{DISPATCHER}/output/{plan['article']}/ฉบับงาน/{revision}"
        revision_dir = team_path(root, revision_rel)
        revision_dir.mkdir(parents=True, exist_ok=False)
        source_name = PurePosixPath(plan["source"]).name
        snapshot_rel = f"{revision_rel}/ต้นฉบับ/{source_name}"
        snapshot = team_path(root, snapshot_rel)
        snapshot.parent.mkdir()
        with snapshot.open("xb") as handle:
            handle.write(source_data)
        manifest_rel = f"{revision_rel}/manifest.json"
        # Handoff files stay in the dispatcher's own output. The user carries each
        # file from ส่งต่อ/[destination]/ to that destination's input/ by hand.
        handoff_rel = f"{revision_rel}/ส่งต่อ"
        jobs = []
        by_category = plan.get("dispatch_format") == CATEGORY_FORMAT
        for supplied_job in plan["jobs"]:
            job = dict(supplied_job)
            if by_category:
                number = researcher_category(job["researcher"])
                job["job"] = f"{handoff_rel}/{job['researcher']}/{plan['article']}_{revision}_ใบสั่งงานหมวด{number}.md"
            else:
                job["job"] = f"{handoff_rel}/{job['researcher']}/{plan['article']}_{revision}_{job['topic_id']}.md"
            job["result"] = f"{job['researcher']}/output/{plan['article']}/{revision}/{job['topic_id']}_{job['short_title']}.md"
            require(not team_path(root, job["job"]).exists() and not team_path(root, job["result"]).exists(), "Allocated revision paths already exist")
            jobs.append(job)
        if by_category:
            owners = {}
            for job in jobs:
                owners.setdefault(job["job"], set()).add(job["researcher"])
            require(all(len(names) == 1 for names in owners.values()), "A category work order must belong to one researcher folder")
        manifest = {
            "schema_version": 1, "article": plan["article"], "article_code": plan["article_code"],
            "revision": revision, "previous_revision": previous, "source": plan["source"],
            "source_type": plan["source_type"], "source_sha256": source_hash, "source_snapshot": snapshot_rel,
            "manifest": manifest_rel, "plan_sha256": plan_hash, "plan": plan, "jobs": jobs,
            "table": f"{DISPATCHER}/output/{plan['article']}_{revision}_ตารางแจกงาน.md",
            "order": f"{handoff_rel}/{PACKER}/{plan['article']}_{revision}_ใบสั่งแพ็ค.md",
            "created_at": datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds"),
        }
        manifest_path = team_path(root, manifest_rel)
        with manifest_path.open("xb") as handle:
            handle.write(json_bytes(manifest))
        require(sha256(read_bytes(team_path(root, plan["source"]), "live source")) == source_hash, "Live source changed while registering; revision was not activated")
        pointer = {key: manifest[key] for key in ("schema_version", "article", "article_code", "revision", "source_sha256", "plan_sha256", "manifest")}
        pointer["manifest_sha256"] = sha256(manifest_path.read_bytes())
        atomic_json(pointer_path, pointer)
        return {**manifest, "created": True}


def inspect_revision(root, manifest_relative, *, received=None):
    root = Path(root).resolve()
    folder = team_path(root, received) if received is not None else None
    path = team_path(root, manifest_relative) if folder is None else folder / "manifest.json"
    if folder is not None:
        require(folder.resolve() == folder and path.resolve() == path, f"Received registration must use local files: {folder}")
    manifest = read_json(path)
    require(isinstance(manifest, dict) and manifest.get("schema_version") == 1, "Unsupported manifest schema")
    for name in ("article", "article_code", "revision", "source", "source_type", "source_sha256", "source_snapshot", "manifest", "jobs", "plan_sha256", "plan", "table", "order"):
        require(name in manifest, f"Manifest field missing: {name}")
    safe_name(manifest["article"], "article")
    require(manifest["manifest"] == manifest_relative, "Manifest self-path mismatch")
    require(REVISION_PATTERN.fullmatch(manifest["revision"]), "Invalid manifest revision")
    require(HASH_PATTERN.fullmatch(manifest["source_sha256"]), "Invalid source hash")
    require(sha256(json_bytes(manifest["plan"])) == manifest["plan_sha256"], "Manifest plan hash mismatch")
    pointer_folder = article_directory(root, manifest["article"]) if folder is None else folder
    pointer_path = pointer_folder / "ฉบับล่าสุด.json"
    if folder is not None:
        require(pointer_path.resolve() == pointer_path, f"Received pointer must be a local file: {pointer_path}")
    pointer = read_json(pointer_path)
    for name in ("article", "article_code", "revision", "source_sha256", "plan_sha256", "manifest"):
        require(pointer.get(name) == manifest[name], f"Manifest is not the current dispatched revision ({name})")
    require(pointer.get("manifest_sha256") == sha256(path.read_bytes()), "Manifest contents changed after registration")
    if folder is not None:
        source_name = safe_name(PurePosixPath(manifest["source_snapshot"]).name, "source snapshot filename")
        source = team_path(root, f"{received}/ต้นฉบับ/{source_name}")
        require(source.resolve() == source, f"Received Brief must be a local file: {source}")
        require(sha256(read_bytes(source, "received Brief")) == manifest["source_sha256"], "Received Brief differs from the registered revision")
    else:
        for name in ("source", "source_snapshot"):
            data = read_bytes(team_path(root, manifest[name]), name)
            require(sha256(data) == manifest["source_sha256"], f"{name} changed; redispatch before researching or packing")
    return manifest


def inventory(text, name):
    value = field(text, name)
    if value == "ไม่มี":
        return []
    names = re.findall(r"(?:H1|H2-[0-9]+)_ภาพ-[^`\s,;]+?\.(?:png|jpg|jpeg|gif|webp|bmp|tif|tiff|svg)", value, re.I)
    require(names, f"Cannot determine image filenames in '{name}'")
    require(len(names) == len(set(names)), f"Duplicate filenames in '{name}'")
    return names


def verify_questions(text, job):
    match = re.search(r"^## ผลตรวจรายคำถาม\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    require(match, f"Missing question checks: {job['topic_id']}")
    items = list(re.finditer(r"^([0-9]+)\.\s+(.+?)(?=^[0-9]+\.\s|\Z)", match.group(1), re.M | re.S))
    require(len(items) == len(job["questions"]), f"Question check count mismatch: {job['topic_id']}")
    labels = []
    for index, (item, question) in enumerate(zip(items, job["questions"]), 1):
        require(int(item.group(1)) == index and question in item.group(2), f"Question/order mismatch: {job['topic_id']} question {index}")
        statuses = re.findall(r"\*\*(ตอบแล้ว|ตอบได้บางส่วน|ยังหาไม่เจอ)\*\*", item.group(2))
        require(len(statuses) == 1, f"Expected one answer status: {job['topic_id']} question {index}")
        labels.append(statuses[0])
    expected = "พบ" if all(x == "ตอบแล้ว" for x in labels) else "ไม่พบ" if all(x == "ยังหาไม่เจอ" for x in labels) else "พบบางส่วน"
    require(field(text, "สถานะ") == expected, f"Overall answer status mismatch: {job['topic_id']}")
    for child in job.get("h3", []):
        require(re.search(r"^### (?:H3: )?" + re.escape(child) + r"\s*$", text, re.M), f"Missing H3: {child}")


def check_revision(root, manifest_relative):
    root = Path(root).resolve()
    manifest = inspect_revision(root, manifest_relative)
    table_path, order_path = team_path(root, manifest["table"]), team_path(root, manifest["order"])
    table_data = read_bytes(table_path, "distribution table")
    order_data = read_bytes(order_path, "pack order")
    require(table_data == order_data, "Pack order and distribution table differ")
    table_text = table_data.decode("utf-8-sig")
    identity_fields(table_text, manifest)
    h1 = next((job["title"] for job in manifest["jobs"] if job["topic_id"] == "H1"), None)
    selected, images = [], []
    input_hashes = {table_path: sha256(table_data), order_path: sha256(order_data)}
    directories = set()
    for job in manifest["jobs"]:
        require(job["job"] in table_text and job["result"] in table_text, f"Table/order does not name exact revision paths: {job['topic_id']}")
        job_path = team_path(root, job["job"])
        job_data = read_bytes(job_path, "job")
        input_hashes[job_path] = sha256(job_data)
        try:
            job_text = job_data.decode("utf-8-sig").replace("\r\n", "\n")
        except UnicodeError as error:
            raise GuardError(f"Job is not UTF-8: {job_path}") from error
        identity_fields(job_text, manifest)
        require(field(job_text, "หัวข้อที่ได้รับ") == f"{job['topic_id']} · {job['title']}", f"Job topic mismatch: {job['topic_id']}")
        result_path = team_path(root, job["result"])
        result_data = read_bytes(result_path, "exact allocated result (no legacy fallback)")
        input_hashes[result_path] = sha256(result_data)
        try:
            text = result_data.decode("utf-8-sig").replace("\r\n", "\n")
        except UnicodeError as error:
            raise GuardError(f"Result is not UTF-8: {result_path}") from error
        identity_fields(text, manifest)
        require(text.splitlines()[0] == "# ผลเจาะ: " + job["title"], f"Result title mismatch: {job['topic_id']}")
        require(field(text, "หัวข้อ") == job["topic_id"], f"Result topic mismatch: {job['topic_id']}")
        if h1 is not None:
            require(field(text, "บทความ (H1)") == h1, f"Result H1 mismatch: {job['topic_id']}")
        require(field(text, "ใบงาน") in (job["job"], PurePosixPath(job["job"]).name), f"Result job reference mismatch: {job['topic_id']}")
        verify_questions(text, job)
        names = inventory(text, "ไฟล์ภาพของฉบับนี้")
        retired = inventory(text, "ภาพที่เลิกใช้จากฉบับก่อน")
        require(not set(names).intersection(retired), f"Current/retired image ambiguity: {job['topic_id']}")
        require(all(Path(name).name == name and name.startswith(job["topic_id"] + "_ภาพ-") for name in names), f"Invalid current image ownership: {job['topic_id']}")
        disk = {p.name for p in result_path.parent.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS and p.name.startswith(job["topic_id"] + "_")}
        require(disk == set(names), f"Current image inventory differs from files: {job['topic_id']}")
        directories.add(result_path.parent)
        job_images = []
        for name in names:
            relative = (PurePosixPath(job["result"]).parent / name).as_posix()
            data = read_bytes(team_path(root, relative), "current image")
            input_hashes[team_path(root, relative)] = sha256(data)
            item = {"topic_id": job["topic_id"], "path": relative, "filename": name, "sha256": sha256(data), "bytes": len(data)}
            job_images.append(item)
            images.append(item)
        selected.append({**job, "result_sha256": sha256(result_data), "images": job_images})
    disk_all = {p.relative_to(root).as_posix() for directory in directories for p in directory.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS}
    require(disk_all == {image["path"] for image in images}, "Unassigned images in the revision directories")
    # Re-read current identities after reading all results to detect an intervening dispatch.
    inspect_revision(root, manifest_relative)
    for path, expected in input_hashes.items():
        require(sha256(read_bytes(path, "selected input")) == expected, f"Selected input changed while checking: {path}")
    return {"article": manifest["article"], "article_code": manifest["article_code"], "revision": manifest["revision"],
            "source": manifest["source"], "source_type": manifest["source_type"], "source_sha256": manifest["source_sha256"],
            "source_snapshot": manifest["source_snapshot"], "manifest": manifest_relative,
            "table": manifest["table"], "order": manifest["order"], "jobs": selected, "images": images,
            "picture_count": len(images), "question_count": sum(len(job["questions"]) for job in selected)}


def check_pack(root, manifest_relative, pack_directory):
    root = Path(root).resolve()
    selection = check_revision(root, manifest_relative)
    manifest = inspect_revision(root, manifest_relative)
    directory = Path(pack_directory).resolve()
    require(directory.is_dir(), f"Pack directory does not exist: {directory}")
    combined_name = manifest["article"] + ".md"
    combined_path = directory / combined_name
    combined_data = read_bytes(combined_path, "combined research")
    try:
        text = combined_data.decode("utf-8-sig").replace("\r\n", "\n")
    except UnicodeError as error:
        raise GuardError("Combined research is not UTF-8") from error
    combined_hash = sha256(combined_data)
    identity_fields(text, manifest)
    require(field(text, "ความครบของชุดส่งต่อ"), "Pack completeness must be declared")
    h1 = next((job["title"] for job in manifest["jobs"] if job["topic_id"] == "H1"), None)
    if h1 is not None:
        require(text.splitlines()[0] == "# " + h1, "Combined H1 mismatch")
    cursor = 0
    for job in manifest["jobs"]:
        if job["topic_id"] != "H1":
            match = re.search(r"^## " + re.escape(job["title"]) + r"\s*$", text[cursor:], re.M)
            require(match, f"Combined topic missing or out of order: {job['topic_id']}")
            cursor += match.end()
        for child in job.get("h3", []):
            match = re.search(r"^### (?:H3: )?" + re.escape(child) + r"\s*$", text[cursor:], re.M)
            require(match, f"Combined H3 missing: {child}")
            child_position = cursor + match.start()
            next_heading = re.search(r"^## ", text[cursor:], re.M)
            require(next_heading is None or child_position < cursor + next_heading.start(), f"Combined H3 belongs to a different H2: {child}")
    for job in manifest["jobs"]:
        for question in job["questions"]:
            require(question in text, f"Combined research lacks current question: {question}")
    source_name = PurePosixPath(manifest["source_snapshot"]).name
    while source_name == combined_name:
        source_name = "ต้นฉบับ_" + source_name
    source_copy = directory / source_name
    source_copy_data = read_bytes(source_copy, "packed source")
    require(source_copy_data == read_bytes(team_path(root, manifest["source_snapshot"]), "source snapshot"), "Packed Brief is not the registered revision")
    expected_images = Counter((image["sha256"], PurePosixPath(image["path"]).suffix.lower()) for image in selection["images"])
    packed_images = [p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS]
    image_names = []
    packed_image_hashes = {}
    for image in packed_images:
        require(re.fullmatch(re.escape(manifest["article_code"]) + r"_[0-9]{2,}\.[A-Za-z0-9]+", image.name), f"Invalid packed image name: {image.name}")
        image_names.append(image.name)
        packed_image_hashes[image.name] = sha256(read_bytes(image, "packed image"))
    # 26 Nov 2026: 02-10 packs one image file once per article even when several topics sent it, so the
    # pack holds each distinct registered image exactly once (no missing, no extra, no repeated file).
    packed_hashes = [packed_image_hashes[p.name] for p in packed_images]
    require(len(set(packed_hashes)) == len(packed_hashes)
            and set(packed_hashes) == {digest for digest, _ in expected_images},
            "Packed images differ from the selected revision")
    numbers = sorted(int(name.rsplit("_", 1)[1].split(".")[0]) for name in image_names)
    require(numbers == list(range(1, len(numbers) + 1)), "Packed image numbering must be unique and consecutive")
    expected_files = {combined_name, source_name, *image_names}
    require({p.name for p in directory.iterdir()} == expected_files, "Pack contains missing or unexpected files")
    candidate_hashes = {combined_name: combined_hash, source_name: sha256(source_copy_data), **packed_image_hashes}
    for link in re.findall(r"\]\(<?([^\)\n]+?)>?\)", text):
        target = link.strip("<>")
        if urlsplit(target).scheme or target.startswith("#"):
            continue
        local = directory / unquote(target.split("#", 1)[0])
        require(local.resolve().is_relative_to(directory) and local.is_file(), f"Broken or escaping pack link: {target}")
    require(source_name in text and re.search(r"\]\(<?" + re.escape(source_name) + r">?\)", text), "Combined file does not link its packed Brief")
    for name in image_names:
        require(re.search(r"\]\(<?" + re.escape(name) + r">?\)", text), f"Image absent from pack inventory/links: {name}")
    selection_after = check_revision(root, manifest_relative)
    require(selection_after == selection, "Selected research changed while checking pack")
    require({p.name for p in directory.iterdir()} == expected_files, "Pack file set changed while checking")
    for name, expected in candidate_hashes.items():
        require(sha256(read_bytes(directory / name, "candidate file")) == expected, f"Candidate changed while checking: {name}")
    return {**selection, "pack_directory": str(directory), "packed_source": source_name,
            "combined_sha256": combined_hash, "packed_images": sorted(image_names),
            "file_hashes": candidate_hashes,
            "source_copy_identical": True, "all_current_images_included": True, "all_local_links_valid": True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    subparsers = parser.add_subparsers(dest="command", required=True)
    create = subparsers.add_parser("create", help="Register an immutable source revision and exact result paths")
    create.add_argument("--plan", type=Path, required=True)
    create.add_argument("--force-new", action="store_true")
    for command in ("inspect", "check", "check-pack"):
        child = subparsers.add_parser(command)
        child.add_argument("--manifest", required=True)
        if command == "check-pack":
            child.add_argument("--pack-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "create":
            result = create_revision(args.root, read_json(args.plan), args.force_new)
        elif args.command == "inspect":
            result = inspect_revision(args.root, args.manifest)
        elif args.command == "check":
            result = check_revision(args.root, args.manifest)
        else:
            result = check_pack(args.root, args.manifest, args.pack_dir)
    except (GuardError, OSError) as error:
        print(f"Revision guard: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
