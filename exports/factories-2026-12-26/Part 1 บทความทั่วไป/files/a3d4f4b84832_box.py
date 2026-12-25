"""Box mode: run one station of team 02 alone, as an ANVIL box (Agent + Python).

Each box sees only its own folders: things that arrived on its input ports (`--in`, searched
recursively, nested or flat) and the folders of its output ports (`--out/<port name>/`). No box reads
another station's folder and nothing is kept between runs: every run builds a private team layout in
a fresh temporary folder and deletes it at the end.

The dispatcher's registry (manifest, latest-revision pointer, Brief, distribution table, pack order
and work orders, exact bytes) travels inside every handed-off file, appended as one last line
`<!-- ทะเบียน02:v1 ... -->`. A receiving box strips that line, gets the original file back byte for
byte and runs the same checks as the folder workflow (revision_guard, merge_research_images,
qc_gate, pack_received). Files are found by their content, not by their names.

Port files (flat, unique per article, revision and topic):
  CODE_REV_ใบสั่งงานหมวดN.md · CODE_REV_TOPIC_ผลเจาะ.md · CODE_REV_TOPIC_รายงานภาพ.md · CODE_REV_<ชื่อภาพเดิม>

Revision numbers: a first dispatch is R001. A re-dispatch must get a different number:
  - if an earlier work order of the same article code is among the files in --in, the next number is used;
  - otherwise pass `--revision N`.

Reading copies without the registry line are written to --read-dir (default อ่าน) by
`research open` and `qc inspect`; read those instead of opening files on the ports.

Exit codes: 0 done · 2 error · 3 waiting for more input (nothing was sent).
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import re
from pathlib import Path, PurePosixPath
import shutil
import sys
import unicodedata
import zlib

import dispatch_research as dispatch
import merge_research_images as split
import pack_checklist as checklist
import pack_received as received
import qc_gate as qc
import revision_guard as guard

FORMAT = "anvil-02/1"
MARK = "<!-- ทะเบียน02:v1 "
END = " -->"
MARK_BYTES = MARK.encode("utf-8")
WORK_MARKER = ".box02-work"
READ_MARKER = ".box02-read"
READ_DIR = "อ่าน"
MAX_REVISION_JUMP = 20
ERRORS = (OSError, ValueError, KeyError, TypeError, zlib.error)
SIDES = ("content", "images")
SIDE_ALIAS = {"content": "content", "images": "images", "เนื้อหา": "content", "ภาพ": "images"}
LABEL = {"content": "เนื้อหา", "images": "ภาพ"}
FILE_NAME = {"content": "ผลเจาะ.md", "images": "รายงานภาพ.md"}
PORT_DEFAULTS = {"order": "ใบสั่งงานหมวด {n}", "brief": "Brief", "content": "ข้อมูลเนื้อหา", "images": "รูป", "fail": "ตก QC",
                 "bundle": "ชุดวัตถุดิบ"}


def researcher_dir(number):
    name = guard.CATEGORY_NAMES[number]
    return f"02-{number}-นักเจาะ{' ' if name[0].isascii() else ''}{name}"


RESEARCHERS = {number: researcher_dir(number) for number in guard.CATEGORY_NAMES}


class Waiting(Exception):
    """Not everything this box needs has arrived; nothing was sent."""

    def __init__(self, result):
        super().__init__(result.get("message", "waiting"))
        self.result = result


class MissingImage(guard.GuardError):
    """An image named in a report has not arrived (yet)."""


# --- paths ---------------------------------------------------------------------------------------
def long_path(path):
    """Absolute path; on Windows with the long-path prefix (the private layout nests deeply)."""
    path = Path(path).resolve()
    text = str(path)
    if sys.platform == "win32" and not text.startswith("\\\\?\\"):
        return Path("\\\\?\\UNC\\" + text[2:] if text.startswith("\\\\") else "\\\\?\\" + text)
    return path


def plain(path):
    """Show a path without the Windows long-path prefix."""
    text = str(path)
    if text.startswith("\\\\?\\UNC\\"):
        return "\\\\" + text[8:]
    return text[4:] if text.startswith("\\\\?\\") else text


def write_file(path, data):
    path = long_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_bytes() == data:
        return path
    path.write_bytes(data)
    return path


def under(path, folder):
    try:
        return long_path(path).is_relative_to(long_path(folder))
    except (OSError, ValueError):
        return False


def input_files(folder, skip=()):
    folder = long_path(folder)
    guard.require(folder.is_dir(), f"Input folder does not exist: {plain(folder)}")
    skipped = [long_path(path) for path in skip if path is not None]
    # a <file>.values.json is a score/value side file (ANVIL never passes it on): never an input piece
    return [path for path in sorted(folder.rglob("*"))
            if path.is_file() and not path.name.endswith(".values.json")
            and not any(path.is_relative_to(other) for other in skipped)]


def port_key(name):
    name = unicodedata.normalize("NFC", name)
    start = 0
    while start < len(name) and unicodedata.category(name[start]).startswith("M"):
        start += 1
    return name[start:].strip()


def existing_port(out, name):
    """The folder of an output port if it exists already (nothing is created)."""
    out = long_path(out)
    if not out.is_dir():
        return None
    wanted = port_key(name)
    found = [path for path in sorted(out.iterdir()) if path.is_dir() and port_key(path.name) == wanted]
    return found[0] if found else None


def port_dir(out, name):
    """Folder of an output port: an existing folder with the same name (stray leading tone marks and
    spaces ignored) or a new one. More than one match is an error."""
    out = long_path(out)
    out.mkdir(parents=True, exist_ok=True)
    wanted = port_key(name)
    found = [path for path in sorted(out.iterdir()) if path.is_dir() and port_key(path.name) == wanted]
    guard.require(len(found) <= 1, f"Two folders match the port '{name}' in {plain(out)}")
    return found[0] if found else out / name


# --- work and reading folders (nothing is kept between runs) ------------------------------------
def marked_folder(path, marker, label):
    """A folder this program may empty: absent, empty, or carrying its marker file."""
    path = long_path(path)
    if path.exists():
        guard.require(path.is_dir(), f"{label} is not a folder: {plain(path)}")
        entries = list(path.iterdir())
        guard.require(not entries or (path / marker).is_file(),
                      f"{label} {plain(path)} is not empty and has no {marker}; pass an empty or new folder")
        for entry in entries:
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry, ignore_errors=True)
            else:
                entry.unlink()
    else:
        path.mkdir(parents=True)
    (path / marker).write_text("box02", encoding="utf-8")
    return path


def check_folders(args):
    """--work and --read-dir must not be, contain or lie inside --in or --out (their cleanup would erase the ports)."""
    ports = [("--in", args.input), ("--out", getattr(args, "out", None))]
    for label, folder in (("--work", args.work), ("--read-dir", args.read_dir)):
        if folder is None:
            continue
        for port_label, port in ports:
            if port is not None and (under(folder, port) or under(port, folder)):
                raise guard.GuardError(f"{label} must be a different folder from {port_label} and not inside it")
    if getattr(args, "out", None) is not None and args.work is not None and args.read_dir is not None:
        guard.require(not (under(args.work, args.read_dir) or under(args.read_dir, args.work)), "--work and --read-dir must be different folders")


def make_work(args, cleanups):
    if args.work is None:
        path = long_path(guard.private_dir(prefix="b02-"))  # not mkdtemp: Codex's sandbox can't write in it
        (path / WORK_MARKER).write_text("box02", encoding="utf-8")
        if not args.keep_work:
            cleanups.append(lambda: shutil.rmtree(path, ignore_errors=True))
        return path
    existed = Path(args.work).exists()
    path = marked_folder(args.work, WORK_MARKER, "--work")
    if not args.keep_work:
        cleanups.append(lambda: shutil.rmtree(path, ignore_errors=True) if not existed else
                        [shutil.rmtree(e, ignore_errors=True) if e.is_dir() else e.unlink() for e in list(path.iterdir())])
    return path


def make_read(args):
    return marked_folder(args.read_dir, READ_MARKER, "--read-dir")


def skip_dirs(args):
    """Folders of this box that lie under --in must not be read as input."""
    return [path for path in (args.work, args.read_dir) if path is not None and under(path, args.input)]


# --- the registry line ---------------------------------------------------------------------------
def b64(data):
    return base64.b64encode(data).decode("ascii")


def attach(body, payload):
    payload = {**payload, "format": FORMAT, "body_sha256": guard.sha256(body)}
    blob = b64(zlib.compress(guard.json_bytes(payload), 9))
    return body + b"\n" + MARK_BYTES + blob.encode("ascii") + END.encode("ascii") + b"\n"


def detach(data):
    """Return (original bytes, payload) for a handed-off file, or None for any other file."""
    index = data.rfind(b"\n" + MARK_BYTES)
    if index < 0:
        return None
    tail = data[index + 1 + len(MARK_BYTES):].rstrip(b"\r\n")
    guard.require(tail.endswith(END.encode("ascii")), "Registry line is cut or edited")
    try:
        payload = json.loads(zlib.decompress(base64.b64decode(tail[:-len(END)], validate=True)).decode("utf-8"))
    except (ValueError, zlib.error) as error:
        raise guard.GuardError(f"Registry line cannot be read: {error}") from error
    guard.require(isinstance(payload, dict) and payload.get("format") == FORMAT, "Unsupported registry line")
    body = data[:index]
    guard.require(guard.sha256(body) == payload.get("body_sha256"), "File was edited after it was handed off")
    return body, payload


def registry_payload(root, manifest):
    pointer = f"{guard.DISPATCHER}/output/{manifest['article']}/ฉบับล่าสุด.json"
    names = [manifest["manifest"], pointer, manifest["source_snapshot"], manifest["table"], manifest["order"],
             *dict.fromkeys(job["job"] for job in manifest["jobs"])]
    return {"article_code": manifest["article_code"], "revision": manifest["revision"], "manifest": manifest["manifest"],
            "pointer": pointer, "files": {name: b64(guard.read_bytes(guard.team_path(root, name), name)) for name in names}}


class Registry:
    """A dispatcher registry carried in a packet: checked once, then written into private layouts."""

    def __init__(self, data):
        guard.require(isinstance(data, dict) and isinstance(data.get("files"), dict), "Packet has no registry")
        self.data = data
        self.files = {name: base64.b64decode(value, validate=True) for name, value in data["files"].items()}
        self.manifest = json.loads(self.files[data["manifest"]].decode("utf-8"))
        guard.require(self.manifest.get("manifest") == data["manifest"], "Registry manifest path mismatch")
        pointer = json.loads(self.files[data["pointer"]].decode("utf-8"))
        guard.require(pointer.get("manifest_sha256") == guard.sha256(self.files[data["manifest"]]), "Registry manifest was changed")
        guard.require(guard.sha256(self.files[self.manifest["source_snapshot"]]) == self.manifest["source_sha256"], "Registry Brief was changed")
        guard.require(checklist.through_qc(self.manifest), "Box mode supports category work orders (format 5) only")
        self.code, self.revision = self.manifest["article_code"], self.manifest["revision"]
        self.digest = guard.sha256(self.files[data["manifest"]])

    def key(self):
        return self.code, self.revision

    def number(self):
        return int(self.revision[1:])

    def brief_name(self):
        return PurePosixPath(self.manifest["source_snapshot"]).name

    def write_received(self, root, folder):
        """Registry copy for a researcher: input/ทะเบียน/CODE/REV/{manifest, pointer, ต้นฉบับ/Brief}."""
        base = guard.team_path(root, folder)
        write_file(base / "manifest.json", self.files[self.data["manifest"]])
        write_file(base / "ฉบับล่าสุด.json", self.files[self.data["pointer"]])
        write_file(base / "ต้นฉบับ" / self.brief_name(), self.files[self.manifest["source_snapshot"]])

    def write_base(self, root, inbox):
        """ฐานงาน for a QC station or 02-10: registry, Brief, table, order and every work order."""
        base = f"{inbox}/ฐานงาน"
        self.write_received(root, base)
        for key in ("table", "order"):
            write_file(guard.team_path(root, f"{base}/{PurePosixPath(self.manifest[key]).name}"), self.files[self.manifest[key]])
        for job in dict.fromkeys(job["job"] for job in self.manifest["jobs"]):
            write_file(guard.team_path(root, f"{base}/ใบงาน/{PurePosixPath(job).name}"), self.files[job])


def prefix(registry, topic=None):
    return f"{registry.code}_{registry.revision}_" + (f"{topic}_" if topic else "")


# --- reading what arrived ------------------------------------------------------------------------
def kind_label(packet):
    kind = packet.get("kind")
    return LABEL.get(kind, "ใบสั่งงาน")


def pick_duplicates(rows):
    """Packets for the same article, revision, kind and topic: identical files count once; releases that
    differ only in their QC stamp (same work, same QC) keep the latest; anything else is an error."""
    unique = list({row["sha"]: row for row in rows}.values())
    if len(unique) == 1:
        return unique[0]
    same_work = all("qc" in row["packet"] for row in unique) and len({
        (guard.sha256(row["body"]), guard.json_bytes(row["packet"].get("ready")), guard.json_bytes(row["packet"].get("images")))
        for row in unique}) == 1
    if same_work:
        return max(unique, key=lambda row: row["packet"]["qc"].get("released_at", ""))
    first = unique[0]
    code, revision = first["registry"].key()
    raise guard.GuardError(f"{code} {revision} {first['packet'].get('topic', '')} {kind_label(first['packet'])}: "
                           "มีไฟล์สองชุดที่ไม่ตรงกัน ให้ส่งเฉพาะชุดปัจจุบัน")


class Arrivals:
    """Every handed-off file under --in, found by content (names and folders do not matter);
    plain files (Briefs, images) kept by name and by SHA-256."""

    def __init__(self, folder, skip=()):
        self.packets, self.others, self.registries, self._sha = [], {}, {}, None
        raw = []
        for path in input_files(folder, skip):
            data = path.read_bytes()
            found = detach(data) if path.suffix.lower() not in guard.IMAGE_EXTENSIONS else None
            if found is None:
                self.others.setdefault(path.name, []).append(path)
                continue
            body, payload = found
            registry = Registry(payload.get("registry"))
            known = self.registries.setdefault(registry.key(), registry)
            guard.require(known.digest == registry.digest,
                          f"{registry.code} {registry.revision}: files from two different dispatches arrived; send only the current one")
            packet = payload.get("packet", {})
            guard.require(isinstance(packet, dict) and isinstance(packet.get("kind"), str), f"Packet block is invalid: {path.name}")
            raw.append({"path": path, "body": body, "packet": packet, "registry": known, "sha": guard.sha256(data)})
        groups = {}
        for row in raw:
            packet = row["packet"]
            groups.setdefault((row["registry"].key(), packet.get("kind"), packet.get("topic", packet.get("category"))), []).append(row)
        self.packets = [pick_duplicates(rows) for rows in groups.values()]

    def other(self, name):
        """One plain file by its exact name (copies with the same bytes are fine)."""
        paths = self.others.get(name, [])
        if not paths:
            return None
        guard.require(len({path.read_bytes() for path in paths}) == 1, f"Two different files named {name} arrived")
        return paths[0]

    def by_sha(self, digest):
        if self._sha is None:
            self._sha = {}
            for paths in self.others.values():
                for path in paths:
                    self._sha.setdefault(guard.sha256(path.read_bytes()), path)
        return self._sha.get(digest)

    def of_kind(self, kind, category=None):
        rows = [row for row in self.packets if row["packet"].get("kind") == kind]
        if category is not None:
            rows = [row for row in rows if row["packet"].get("category") == category]
        return rows

    def latest_number(self, code):
        numbers = [registry.number() for (known, _), registry in self.registries.items() if known == code]
        return max(numbers, default=0)


def job_of(registry, topic):
    jobs = [job for job in registry.manifest["jobs"] if job["topic_id"] == topic]
    guard.require(len(jobs) == 1, f"{registry.code} {registry.revision}: topic {topic} is not in the registry")
    return jobs[0]


def side_paths(registry, topic, side):
    return next(item for item in checklist.role_paths(registry.manifest, job_of(registry, topic)) if item[0] == side)


def side_images(arrivals, row):
    """Images of an image report: {internal name: bytes}. Found by the port name, else by SHA-256."""
    images = {}
    for port_name, item in row["packet"].get("images", {}).items():
        path = arrivals.other(port_name)
        data = path.read_bytes() if path is not None else None
        if data is None or guard.sha256(data) != item["sha256"]:
            found = arrivals.by_sha(item["sha256"])
            if found is None:
                if data is None:
                    raise MissingImage(f"รอภาพ {port_name}")
                raise guard.GuardError(f"Image changed after it was handed off: {port_name}")
            data = found.read_bytes()
        images[item["name"]] = data
    return images


def write_side(root, folder, row, images):
    """Put one side (artifact + readiness receipt + images) into a layout folder."""
    packet = row["packet"]
    name = PurePosixPath(packet["artifact"]).name
    target = guard.team_path(root, folder)
    if target.exists():
        shutil.rmtree(target)
    write_file(target / name, row["body"])
    write_file(target / (name + ".ready.json"), guard.json_bytes(packet["ready"]))
    for image, data in images.items():
        write_file(target / guard.safe_name(image, "image filename"), data)


def export_side(registry, side, topic, artifact_data, receipt, images, folder, extra=None):
    """Hand one side to the next box: artifact with the registry line, plus images with unique names."""
    folder = long_path(folder)
    name = prefix(registry, topic) + FILE_NAME[side]
    listed = {}
    for image, data in images.items():
        port_name = f"{registry.code}_{registry.revision}_{image}"
        listed[port_name] = {"name": image, "sha256": guard.sha256(data)}
        write_file(folder / port_name, data)
    _, _, _, artifact = side_paths(registry, topic, side)
    packet = {"kind": side, "topic": topic, "category": checklist.category_of(job_of(registry, topic)),
              "artifact": artifact, "ready": receipt, "images": listed, **(extra or {})}
    path = write_file(folder / name, attach(artifact_data, {"registry": registry.data, "packet": packet}))
    return [plain(path), *(plain(folder / port_name) for port_name in listed)]


def out_port(args, kind, explicit=None):
    return Path(explicit) if explicit else port_dir(args.out, getattr(args, f"{kind}_port") or PORT_DEFAULTS[kind])


# --- 02-0 ----------------------------------------------------------------------------------------
def revision_for(arrivals, plan, requested):
    """Revision number of this dispatch: explicit, else the next after an earlier work order of the
    same article code among the arrivals, else 1."""
    known = arrivals.latest_number(plan.get("article_code"))
    if requested is not None:
        guard.require(requested > known, f"{plan.get('article_code')}: R{requested:03d} is not after the earlier R{known:03d} that arrived")
        guard.require(requested - known <= MAX_REVISION_JUMP, f"เลขฉบับกระโดดเกินไป (มากสุด {MAX_REVISION_JUMP} ฉบับจากฉบับก่อน)")
        return requested, "explicit"
    return known + 1, ("history" if known else "first")


def dispatcher_root(args, work, arrivals):
    root = long_path(work)
    for name in (f"{guard.DISPATCHER}/input", f"{guard.DISPATCHER}/output", *RESEARCHERS.values()):
        guard.team_path(root, name).mkdir(parents=True, exist_ok=True)
    briefs = []
    for name in sorted(arrivals.others):
        if PurePosixPath(name).suffix.lower() not in (".md", ".json"):
            continue
        guard.safe_name(name, "Brief filename")
        write_file(guard.team_path(root, f"{guard.DISPATCHER}/input/{name}"), arrivals.other(name).read_bytes())
        briefs.append(name)
    return root, briefs


def export_dispatch(root, manifest, args):
    registry = Registry(registry_payload(root, manifest))
    # every port first, so a missing port (e.g. ใบสั่งงานหมวด 11 not added on ANVIL) sends nothing at all
    for category in checklist.categories(manifest):
        require_box_port(args.out, args.order_port.format(n=category), "nothing was sent")
    if args.brief_port:
        require_box_port(args.out, args.brief_port, "nothing was sent")
    sent = []
    for category in checklist.categories(manifest):
        job = checklist.category_jobs(manifest, category)[0]["job"]
        body = guard.read_bytes(guard.team_path(root, job), "category work order")
        folder = port_dir(args.out, args.order_port.format(n=category))
        name = f"{prefix(registry)}ใบสั่งงานหมวด{category}.md"
        sent.append(plain(write_file(folder / name, attach(body, {"registry": registry.data, "packet": {"kind": "order", "category": category, "job": job}}))))
    if args.brief_port:
        sent.append(plain(write_file(port_dir(args.out, args.brief_port) / registry.brief_name(), registry.files[manifest["source_snapshot"]])))
    return sent


def cmd_dispatch(args, work):
    arrivals = Arrivals(args.input, skip_dirs(args))
    history = [{"article_code": code, "revision": revision} for code, revision in sorted(arrivals.registries)]
    root, briefs = dispatcher_root(args, work, arrivals)
    if not briefs:
        raise Waiting({"status": "waiting", "message": f"ยังไม่มี Brief ใน {args.input}"})
    if args.action == "probe":
        return {"status": "ready", "briefs": briefs, "history": history,
                "completed": dispatch.probe(root, dispatch.inputs(root, briefs)),
                "plan_source": {name: f"{guard.DISPATCHER}/input/{name}" for name in briefs}}
    guard.require(not under(args.plan, args.input), "วางไฟล์แผนนอกโฟลเดอร์รับ เช่น งาน/แผน.json")
    plans = guard.read_json(long_path(args.plan))
    if isinstance(plans, dict):
        plans = [plans]
    guard.require(isinstance(plans, list) and plans, "Pass a nonempty JSON array of article plans")
    numbers = {}
    for plan in plans:
        guard.require(isinstance(plan, dict), "Each plan must be an object")
        number, origin = revision_for(arrivals, plan, args.revision)
        numbers[plan["article_code"]] = (number, origin)
        # ports of every plan before anything is generated or sent, so one run never sends part of its plans
        for job in plan.get("jobs") or []:
            if isinstance(job, dict) and isinstance(job.get("researcher"), str):
                category = guard.researcher_category(job["researcher"])
                require_box_port(args.out, args.order_port.format(n=category), "nothing was sent")
        article = guard.safe_name(plan["article"], "article")
        for earlier in range(1, number):  # earlier revisions are known to exist: make this one the next number
            guard.team_path(root, f"{guard.DISPATCHER}/output/{article}/ฉบับงาน/R{earlier:03d}").mkdir(parents=True, exist_ok=True)
    completed = []
    for item in dispatch.generate(root, plans, force_new=args.force_new):
        manifest = guard.inspect_revision(root, item["manifest"])
        number, origin = numbers[manifest["article_code"]]
        guard.require(manifest["revision"] == f"R{number:03d}", f"Unexpected revision {manifest['revision']}")
        item["revision_source"] = origin
        item["sent"] = export_dispatch(root, manifest, args)
        completed.append(item)
    return {"status": "sent", "completed": completed}


# --- researchers (02-N content, 02-NX images) ----------------------------------------------------
def owner_of(registry, side, category):
    job = checklist.category_jobs(registry.manifest, category)[0]
    return job["researcher"] if side == "content" else checklist.photo_owner(job)


def open_orders(args, work, arrivals):
    root = long_path(work)
    orders = []
    for row in arrivals.of_kind("order", args.category):
        registry = row["registry"]
        job = row["packet"]["job"]
        guard.require(registry.files.get(job) == row["body"], f"Work order differs from its registry: {row['path'].name}")
        owner = owner_of(registry, args.side, args.category)
        folder = f"{owner}/input/ทะเบียน/{registry.code}/{registry.revision}"
        registry.write_received(root, folder)
        guard.inspect_revision(root, registry.manifest["manifest"], received=folder)
        # job_name = the exact value for the draft's "- ใบงาน:" line. The reading copy is renamed
        # CODE_REV_ใบสั่งงานหมวดN.md, so the researcher cannot see this name anywhere else.
        topics = [{"topic": item["topic_id"], "title": item["title"],
                   "write_to": f"งาน/{registry.code}_{registry.revision}/{item['topic_id']}/{FILE_NAME[args.side]}",
                   **({"job_name": PurePosixPath(item["job"]).name} if args.side == "content" else {})}
                  for item in checklist.category_jobs(registry.manifest, args.category)]
        orders.append({"article_code": registry.code, "revision": registry.revision, "article": registry.manifest["article"],
                       "topics": topics, "registry": registry, "owner": owner, "received": folder, "row": row})
    return root, orders


def revision_name(value):
    """`1`, `R1` and `R001` all mean R001."""
    if value is None:
        return None
    text = str(value).strip().upper().removeprefix("R")
    guard.require(text.isdigit() and int(text) >= 1, f"Invalid revision: {value}")
    return f"R{int(text):03d}"


def pick_order(orders, code, revision):
    rows = [row for row in orders if (code is None or row["article_code"] == code) and (revision is None or row["revision"] == revision)]
    guard.require(rows, "No matching work order arrived for this category")
    guard.require(len(rows) == 1, "Several work orders arrived; pass --code and --revision")
    return rows[0]


def cmd_research_open(args, work):
    arrivals = Arrivals(args.input, skip_dirs(args))
    _, orders = open_orders(args, work, arrivals)
    if not orders:
        raise Waiting({"status": "waiting", "message": f"ยังไม่มีใบสั่งงานหมวด {args.category} ใน {args.input}"})
    read = make_read(args)
    result = []
    for order in orders:
        registry = order["registry"]
        order_file = write_file(read / f"{prefix(registry)}ใบสั่งงานหมวด{args.category}.md", order["row"]["body"])
        brief_file = write_file(read / f"{prefix(registry)}Brief" / registry.brief_name(), registry.files[registry.manifest["source_snapshot"]])
        result.append({"article_code": registry.code, "revision": registry.revision, "article": registry.manifest["article"],
                       "topics": order["topics"], "read_order": plain(order_file), "read_brief": plain(brief_file)})
    return {"status": "ready", "side": args.side, "category": args.category, "orders": result}


def cmd_research_send(args, work):
    arrivals = Arrivals(args.input, skip_dirs(args))
    root, orders = open_orders(args, work, arrivals)
    order = pick_order(orders, args.code, revision_name(args.revision))
    registry = order["registry"]
    job = job_of(registry, args.topic)
    guard.require(checklist.category_of(job) == args.category, f"{args.topic} is not in category {args.category}")
    _, _, _, artifact = side_paths(registry, args.topic, args.side)
    source = long_path(args.file)
    data = guard.read_bytes(source, "finished file")
    guard.require(MARK_BYTES not in data, "ไฟล์นี้มีบรรทัดทะเบียน ให้ส่งไฟล์ที่เขียนใน งาน/ เท่านั้น ไม่ใช่ไฟล์จาก in/ หรือ out/")
    target = guard.team_path(root, artifact)
    if target.parent.exists():
        shutil.rmtree(target.parent)
    write_file(target, data)
    images = {}
    if args.side == "images":
        for name in guard.inventory(guard.markdown(target, "image report"), split.IMAGE_FIELD):
            guard.safe_name(name, "image filename")
            images[name] = guard.read_bytes(source.parent / name, f"image {name} (keep it beside the report)")
            write_file(target.parent / name, images[name])
    receipt = split.mark_ready(root, registry.manifest["manifest"], args.topic, args.side, artifact, received=order["received"])
    folder = out_port(args, args.side, args.to)
    sent = export_side(registry, args.side, args.topic, target.read_bytes(), guard.read_json(receipt), images, folder)
    return {"status": "sent", "article_code": registry.code, "revision": registry.revision, "topic": args.topic,
            "side": args.side, "sent": sent}


# --- category QC (02-NQ) -------------------------------------------------------------------------
def qc_import(args, work, arrivals):
    """Rebuild the QC inbox from what arrived: ฐานงาน from the registry, each side from its packet."""
    root = long_path(work)
    station = guard.qc_dir(args.category)
    keys = []
    for side in SIDES:
        for row in arrivals.of_kind(side, args.category):
            registry = row["registry"]
            guard.require("qc" not in row["packet"], f"{row['path'].name} was already checked by a QC station")
            try:
                images = side_images(arrivals, row) if side == "images" else {}
            except MissingImage:
                images = None  # this side is still waiting for its images
            if registry.key() not in keys:
                keys.append(registry.key())
            inbox = qc.inbox(station, registry.code, registry.revision)
            registry.write_base(root, inbox)
            if images is not None:
                write_side(root, f"{inbox}/{row['packet']['topic']}/{LABEL[side]}", row, images)
    return root, station, keys


def write_read_copies(read, registry, category, rows, images_of):
    """Reading copies of one article: files without the registry line, under อ่าน/CODE_REV/."""
    head = f"{registry.code}_{registry.revision}"
    base = read / head / "ฐานงาน"
    write_file(base / registry.brief_name(), registry.files[registry.manifest["source_snapshot"]])
    job = checklist.category_jobs(registry.manifest, category)[0]["job"]
    write_file(base / PurePosixPath(job).name, registry.files[job])
    write_file(base / PurePosixPath(registry.manifest["table"]).name, registry.files[registry.manifest["table"]])
    found = {}
    for side, row in rows:
        folder = read / head / row["packet"]["topic"] / LABEL[side]
        files = [write_file(folder / PurePosixPath(row["packet"]["artifact"]).name, row["body"])]
        files += [write_file(folder / name, data) for name, data in images_of.get(id(row), {}).items()]
        found[(row["packet"]["topic"], side)] = [plain(path) for path in files]
    return plain(base), found


def cmd_qc_inspect(args, work):
    arrivals = Arrivals(args.input, skip_dirs(args))
    root, station, keys = qc_import(args, work, arrivals)
    if not keys:
        raise Waiting({"status": "waiting", "message": f"ยังไม่มีงานหมวด {args.category} ใน {args.input}"})
    read = make_read(args)
    articles = []
    for code, revision in keys:
        registry = arrivals.registries[(code, revision)]
        result = qc.check_files(root, station, code, revision)
        rows, images_of = [], {}
        for side in SIDES:
            for row in arrivals.of_kind(side, args.category):
                if row["registry"].key() == (code, revision):
                    rows.append((side, row))
                    if side == "images":
                        try:
                            images_of[id(row)] = side_images(arrivals, row)
                        except MissingImage:
                            pass
        base, found = write_read_copies(read, registry, args.category, rows, images_of)
        for item in result.get("checkable", []):
            item["files"] = found.get((item["topic"], item["role"]), [])
        result["state"] = qc.load_state(root, station, code, revision)
        articles.append({"article_code": code, "revision": revision, "base": base, **result})
    return {"status": "ready", "category": args.category, "articles": articles}


def flat_copy(folder, target, head):
    """Copy a folder into one flat port folder: every file gets the article/topic prefix and its subpath."""
    sent = []
    for path in sorted(long_path(folder).rglob("*")):
        if path.is_file():
            sent.append(plain(write_file(long_path(target) / (head + "_".join(path.relative_to(long_path(folder)).parts)), path.read_bytes())))
    return sent


# ANVIL marks a QC box's job as failed (and runs it again) unless every file the box sends has a
# `<file>.values.json` with {"score": 0-100}. The agent used to write these by hand and missed the
# side files (.qc.json, .ready.json) that go out with a failed side (12 Nov 2026), so box.py writes them.
VERDICT_SCORE = {"pass": 100, "pass_with_notes": 90, "return": 0}


def write_scores(sent, score):
    """Give every sent file its score file; the worker reads it and does not pass it on as a piece."""
    for path in sent:
        write_file(Path(path + ".values.json"), guard.json_bytes({"score": score}))


def qc_score(args, verdict):
    """The agent's --score (checked before recording), else a fixed score for the verdict."""
    return VERDICT_SCORE[verdict] if args.score is None else args.score


def image_shape(data, label):
    """(format, width, height) of an image, read with Pillow (the QC box already uses it to blur)."""
    try:
        from PIL import Image
    except ImportError:
        raise guard.GuardError("--reblur needs Pillow (python -m pip install pillow)") from None
    try:
        with Image.open(io.BytesIO(data)) as picture:
            return (picture.format, *picture.size)
    except Exception as error:  # noqa: BLE001 - any unreadable image is the same refusal
        raise guard.GuardError(f"{label}: not a readable image ({error})") from None


def reblur_plan(args, root, station, registry, side, draft):
    """`--reblur IMAGE=FILE` (owner, 19 Nov 2026): a QC that finds an amount, P&L figure, account number or
    name still readable (criterion 10) blurs the image itself and passes the side, instead of failing the whole
    article. Only a pass may carry it; the new file must be the same picture (same type and size, no crop).
    Returns {image: new bytes} and adds one note per image to the draft."""
    if not args.reblur:
        return {}
    guard.require(side == "images", "--reblur is for the image side only")
    items = draft.get("items")
    guard.require(isinstance(items, dict), "Draft 'items' must be an object of criterion: verdict")
    guard.require(isinstance(draft.get("notes", []), list), "Draft 'notes' must be a list of text")
    values = [v.get("result") if isinstance(v, dict) else v for v in items.values()]
    guard.require("return" not in values, "--reblur ใช้ได้เฉพาะเมื่อตัดสินผ่าน: เบลอแก้แล้วให้ข้อ 10 เป็น pass")
    files = qc.check_files(root, station, args.code, args.revision, [args.topic])["topics"][args.topic]["roles"][side]
    guard.require(not files["errors"], "--reblur: ไฟล์รับเข้าของฝ่ายภาพนี้ตกเกณฑ์ข้อ 1–2 อยู่แล้ว (ตก QC) ใช้ --reblur ไม่ได้")
    box = guard.team_path(root, f"{qc.inbox(station, args.code, args.revision)}/{args.topic}/{LABEL[side]}")
    _, _, _, artifact = side_paths(registry, args.topic, side)
    listed = guard.inventory(guard.markdown(box / PurePosixPath(artifact).name, "image report"), split.IMAGE_FIELD)
    plan = {}
    for item in args.reblur:
        image, sep, path = item.partition("=")
        guard.require(sep and image and path, f"--reblur takes IMAGE=FILE (got {item})")
        guard.require(image in listed, f"--reblur: {image} is not an image of {args.topic} ({', '.join(listed) or 'none'})")
        guard.require(image not in plan, f"--reblur: {image} is given twice")
        old = guard.read_bytes(box / image, "checked image")
        new = guard.read_bytes(long_path(Path(path)), "re-blurred image")
        guard.require(Path(path).suffix.lower() == Path(image).suffix.lower(), f"--reblur: {path} must keep the type {Path(image).suffix}")
        guard.require(new != old, f"--reblur: {path} is the same as the image that arrived")
        before, after = image_shape(old, image), image_shape(new, path)
        guard.require(after[0] == before[0], f"--reblur: {path} must keep the image type {before[0]} (got {after[0]})")
        guard.require(after[1:] == before[1:], f"--reblur: {path} must keep the full picture (same size, no crop)")
        plan[image] = new
        draft.setdefault("notes", []).append(f"QC เบลอเพิ่มเองในภาพ {image} ตามเกณฑ์ข้อ 10 · ก่อน {guard.sha256(old)} → หลัง {guard.sha256(new)}")
    return plan


def reblurred_receipt(receipt, plan):
    """The readiness receipt with the digests of the re-blurred images, so 02-10 checks the files QC passed."""
    files = dict(receipt["files"])
    for image, data in plan.items():
        keys = [key for key in files if PurePosixPath(key).name == image]
        guard.require(len(keys) == 1, f"readiness receipt does not list {image} once")
        files[keys[0]] = guard.sha256(data)
    return {**receipt, "files": files}


def cmd_qc_record(args, work):
    arrivals = Arrivals(args.input, skip_dirs(args))
    root, station, keys = qc_import(args, work, arrivals)
    guard.require((args.code, args.revision) in keys, f"{args.code} {args.revision}: nothing of category {args.category} arrived")
    side = SIDE_ALIAS.get(args.side)
    guard.require(side is not None, "Side must be content or images (เนื้อหา / ภาพ)")
    guard.require(args.score is None or 0 <= args.score <= 100, f"--score must be 0-100 (got {args.score})")
    draft = guard.read_json(long_path(args.draft))
    guard.require(isinstance(draft, dict), "Draft must be a JSON object")
    reblur = reblur_plan(args, root, station, arrivals.registries[(args.code, args.revision)], side, draft)
    outcome = qc.record_verdict(root, station, args.code, args.revision, args.topic, side, draft)
    registry = arrivals.registries[(args.code, args.revision)]
    head = prefix(registry, args.topic) + LABEL[side] + "_"
    fail_dir = existing_port(args.out, args.fail_port) if not args.fail_to else Path(args.fail_to)
    pass_dir = existing_port(args.out, getattr(args, f"{side}_port")) if not args.to else Path(args.to)
    failed_before = fail_dir is not None and long_path(fail_dir).is_dir() and any(p.name.startswith(head) for p in long_path(fail_dir).iterdir())
    passed_before = pass_dir is not None and long_path(pass_dir).is_dir() and (long_path(pass_dir) / (prefix(registry, args.topic) + FILE_NAME[side])).is_file()
    if outcome["verdict"] == "return":
        guard.require(not passed_before, f"{args.topic} {LABEL[side]}: ฝ่ายนี้ส่งออกเป็นผ่านไปแล้วใน out/ ห้ามบันทึกใหม่ให้ตก")
        folder = guard.team_path(root, PurePosixPath(outcome["summary"]).parent.as_posix())
        outcome["sent"] = flat_copy(folder, out_port(args, "fail", args.fail_to), prefix(registry, args.topic) + LABEL[side] + "_")
        outcome["score"] = qc_score(args, outcome["verdict"])
        write_scores(outcome["sent"], outcome["score"])
        return {"status": "ตกQC", "topic": args.topic, "role": side, **outcome}
    guard.require(not failed_before, f"{args.topic} {LABEL[side]}: ฝ่ายนี้เคยตก QC แล้ว (มีไฟล์ในพอร์ตตก QC) ห้ามบันทึกใหม่ให้ผ่าน")
    box = guard.team_path(root, f"{qc.inbox(station, args.code, args.revision)}/{args.topic}/{LABEL[side]}")
    _, _, _, artifact = side_paths(registry, args.topic, side)
    name = PurePosixPath(artifact).name
    images = {}
    if side == "images":
        images = {image: guard.read_bytes(box / image, "checked image")
                  for image in guard.inventory(guard.markdown(box / name, "image report"), split.IMAGE_FIELD)}
    receipt = guard.read_json(box / (name + ".ready.json"))
    if reblur:
        images.update(reblur)
        receipt = reblurred_receipt(receipt, reblur)
        outcome["reblurred"] = sorted(reblur)
    result = guard.team_path(root, outcome["result"])
    checked = {"category": args.category, "verdict": outcome["verdict"], "result": outcome["result"],
               "result_md": result.read_text(encoding="utf-8"), "released_at": qc.now()}
    outcome["sent"] = export_side(registry, side, args.topic, guard.read_bytes(box / name, "checked file"),
                                  receipt, images, out_port(args, side, args.to), {"qc": checked})
    outcome["score"] = qc_score(args, outcome["verdict"])
    write_scores(outcome["sent"], outcome["score"])
    return {"status": "ผ่าน", "topic": args.topic, "role": side, **outcome}


# --- 02-10 ---------------------------------------------------------------------------------------
def require_box_port(out, name, outcome="nothing was packed"):
    """In an ANVIL job the worker makes out/<port>/ for every output port of the box before the run and sends only
    what lies in those folders. A port folder this program would make itself is never sent: the pack would end
    `published` and the article would be lost. So when out/ already holds port folders, `name` must be one of them."""
    out = long_path(out)
    ports = [path.name for path in out.iterdir() if path.is_dir()] if out.is_dir() else []
    guard.require(not ports or existing_port(out, name) is not None,
                  f"this box has no output port '{name}' (ports here: {', '.join(sorted(ports))}): "
                  f"add the port on ANVIL; {outcome}")


def cmd_pack(args, work):
    require_box_port(args.out, args.bundle_port)
    root = long_path(work)
    arrivals = Arrivals(args.input, skip_dirs(args))
    checked = [row for row in arrivals.packets if row["packet"].get("kind") in SIDES]
    if not checked:
        raise Waiting({"status": "waiting", "message": received.QC_WAIT_MESSAGE, "waiting": []})
    guard.require(all("qc" in row["packet"] for row in checked), "02-10 accepts only sides released by a category QC")
    latest, superseded = {}, []
    for code, revision in sorted({row["registry"].key() for row in checked}, key=lambda key: (key[0], int(key[1][1:]))):
        if code in latest:
            superseded.append(f"{code} {latest[code]}")
        latest[code] = revision
    articles, pending = [], []
    for code, revision in latest.items():
        registry = arrivals.registries[(code, revision)]
        rows = {(row["packet"]["topic"], row["packet"]["kind"]): row for row in checked if row["registry"].key() == (code, revision)}
        missing = [{"article_code": code, "revision": revision, "topic": job["topic_id"], "side": LABEL[side],
                    "from": guard.qc_dir(checklist.category_of(job))}
                   for job in registry.manifest["jobs"] for side in SIDES if (job["topic_id"], side) not in rows]
        if missing:
            pending += missing
            continue
        inbox = f"{guard.PACKER}/input/ส่งเข้า/{code}/{revision}"
        registry.write_base(root, inbox)
        receipts = {}
        late = None
        for (topic, side), row in rows.items():
            try:
                images = side_images(arrivals, row) if side == "images" else {}
            except MissingImage as error:
                late = {"article_code": code, "revision": revision, "topic": topic, "side": LABEL[side], "from": str(error)}
                break
            write_side(root, f"{inbox}/{topic}/{LABEL[side]}", row, images)
            folder = guard.team_path(root, f"{inbox}/{topic}/{LABEL[side]}")
            files = {PurePosixPath(name).name: digest for name, digest in row["packet"]["ready"]["files"].items()}
            for name, digest in files.items():
                guard.require(guard.sha256(guard.read_bytes(folder / name, "released file")) == digest,
                              f"{code} {topic} {LABEL[side]}: file differs from what QC passed")
            check = row["packet"]["qc"]
            guard.require(check.get("verdict") in ("pass", "pass_with_notes"), f"{topic} {LABEL[side]} did not pass QC")
            category = checklist.category_of(job_of(registry, topic))
            guard.require(check.get("category") == category, f"{topic} {LABEL[side]}: released by the wrong QC station")
            entry = receipts.setdefault(category, {"article_code": code, "revision": revision, "category": category,
                                                    "released_at": check["released_at"], "topics": {}, "notes": {}, "files": {}})
            entry["topics"].setdefault(topic, {})[side] = {"verdict": check["verdict"], "result": check["result"]}
            if check["verdict"] == "pass_with_notes":
                entry["notes"][f"{topic}/{LABEL[side]}"] = check["result"]
            entry["files"].update({f"{topic}/{LABEL[side]}/{name}": digest for name, digest in files.items()})
        if late:
            pending.append(late)
            continue
        for category, entry in receipts.items():
            write_file(guard.team_path(root, f"{inbox}/{received.QC_RECEIPT_PREFIX}{category}.json"), guard.json_bytes(entry))
        result = received.pack_article(root, code, revision)
        guard.require(result.get("status") == "published", f"{code} {revision}: {result}")
        result.pop("output", None)
        result.pop("backup", None)
        result["sent"] = export_pack(root, registry, args)
        articles.append(result)
    if not articles:
        raise Waiting({"status": "waiting", "message": received.QC_WAIT_MESSAGE, "waiting": pending})
    return {"status": "published", "articles": articles, "waiting": pending, "superseded": superseded}


def export_pack(root, registry, args):
    """One article = one piece: the combined research <article>.md, its images and the Brief go together as
    the folder out/<bundle port>/<article>/ (ANVIL sends a sub-folder of a port as one piece, so the three
    always travel together and 03-1 needs no gate to put them back together). The files sit flat in the
    folder: ANVIL turns a "/" in a file name into "_". A new pack of the article replaces its old folder."""
    article = registry.manifest["article"]
    folder = guard.team_path(root, f"{guard.PACKER}/output/{article}")
    files = sorted(folder.iterdir())
    guard.require(all(path.is_file() for path in files), f"{article}: the pack folder holds a sub-folder")
    guard.require(any(path.name == article + ".md" for path in files), f"{article}: no combined research {article}.md")
    target = port_dir(args.out, args.bundle_port) / guard.safe_name(article, "article")
    if long_path(target).exists():
        shutil.rmtree(long_path(target))
    return [plain(write_file(target / path.name, path.read_bytes())) for path in files]


# --- command line --------------------------------------------------------------------------------
def default_in():
    return "in" if Path("in").is_dir() or not Path("input").is_dir() else "input"


def parser():
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    top.add_argument("--work", default=None, help="private working folder (default: a new temporary folder, deleted at the end); "
                     f"an existing non-empty folder must carry {WORK_MARKER}")
    top.add_argument("--keep-work", action="store_true", help="do not delete the working folder at the end")
    top.add_argument("--read-dir", default=READ_DIR, help=f"where reading copies without the registry line are written (default {READ_DIR}); "
                     f"an existing non-empty folder must carry {READ_MARKER}")
    commands = top.add_subparsers(dest="station", required=True)

    def common(child, out=True):
        child.add_argument("--in", dest="input", default=None, help="folder of the input ports (default in/, else input/)")
        if out:
            child.add_argument("--out", default="out", help="folder holding the output port folders (default out/)")

    dispatcher = commands.add_parser("dispatch", help="02-0: register a Brief and send category work orders")
    actions = dispatcher.add_subparsers(dest="action", required=True)
    common(actions.add_parser("probe"), out=False)
    generate = actions.add_parser("generate")
    common(generate)
    generate.add_argument("--plan", required=True, help="dispatch plan JSON, kept outside --in")
    generate.add_argument("--force-new", action="store_true")
    generate.add_argument("--revision", type=int, help="revision number of a re-dispatch (R002 = 2); default: next after the earlier "
                          "work order of the same article found in --in, else 1")
    generate.add_argument("--order-port", default=PORT_DEFAULTS["order"], help="work order port per category; {n} = category number 1-9, 11-12 (default: %(default)s)")
    generate.add_argument("--brief-port", default=PORT_DEFAULTS["brief"], help="port of the Brief for 02-10; empty = do not send (default: %(default)s)")

    research = commands.add_parser("research", help="02-N / 02-NX: open work orders, send a finished side")
    actions = research.add_subparsers(dest="action", required=True)
    for name in ("open", "send"):
        child = actions.add_parser(name)
        common(child, out=name == "send")
        child.add_argument("--category", type=int, choices=sorted(guard.CATEGORY_NAMES), required=True)
        child.add_argument("--side", choices=sorted(SIDE_ALIAS), required=True)
        if name == "send":
            child.add_argument("--topic", required=True)
            child.add_argument("--file", required=True, help="finished ผลเจาะ.md / รายงานภาพ.md (images beside it)")
            child.add_argument("--code")
            child.add_argument("--revision")
            child.add_argument("--content-port", default=PORT_DEFAULTS["content"], help="port of the content side (default: %(default)s)")
            child.add_argument("--images-port", default=PORT_DEFAULTS["images"], help="port of the image side (default: %(default)s)")
            child.add_argument("--to", help="output port folder, used instead of --out/<port>")

    station = commands.add_parser("qc", help="02-NQ: check arrived sides, record a verdict and send it on")
    actions = station.add_subparsers(dest="action", required=True)
    child = actions.add_parser("inspect")
    common(child, out=False)
    child.add_argument("--category", type=int, choices=sorted(guard.CATEGORY_NAMES), required=True)
    child = actions.add_parser("record")
    common(child)
    child.add_argument("--category", type=int, choices=sorted(guard.CATEGORY_NAMES), required=True)
    for name in ("code", "revision", "topic", "side", "draft"):
        child.add_argument(name)
    child.add_argument("--content-port", default=PORT_DEFAULTS["content"], help="port of a passed content side (default: %(default)s)")
    child.add_argument("--images-port", default=PORT_DEFAULTS["images"], help="port of a passed image side (default: %(default)s)")
    child.add_argument("--fail-port", default=PORT_DEFAULTS["fail"], help="port of a failed side (default: %(default)s)")
    child.add_argument("--to", help="output port folder of a passed side, used instead of --out/<port>")
    child.add_argument("--fail-to", help="output port folder of a failed side, used instead of --out/<port>")
    child.add_argument("--score", type=int, help="QC score 0-100 written next to every sent file "
                       "(default from the verdict: pass 100, pass_with_notes 90, return 0)")
    child.add_argument("--reblur", action="append", metavar="IMAGE=FILE",
                       help="image side, pass only: send FILE (QC's own extra blur, same type and size) in place of IMAGE")

    packer = commands.add_parser("pack", help="02-10: pack an article once every side passed its category QC")
    common(packer)
    packer.add_argument("--bundle-port", default=PORT_DEFAULTS["bundle"],
                        help="port of the packed article: one folder per article with research, images and Brief (default: %(default)s)")
    return top


HANDLERS = {("dispatch", "probe"): cmd_dispatch, ("dispatch", "generate"): cmd_dispatch,
            ("research", "open"): cmd_research_open, ("research", "send"): cmd_research_send,
            ("qc", "inspect"): cmd_qc_inspect, ("qc", "record"): cmd_qc_record, ("pack", None): cmd_pack}



# --------------------------------------------------------------------------- read receipt (ANVIL)
# ANVIL asks every job for a read receipt: three lines of AGENTS.md copied exactly and the list of
# headings. Agents kept copying a neighbouring line (12 Nov 2026) and the finished job was thrown away,
# so this command writes the receipt from the job's own _prompt.txt, where AGENTS.md is numbered.

RECEIPT_NAME = "_ยืนยันการอ่าน.json"
PROMPT_NAME = "_prompt.txt"


def read_receipt(job):
    """Build the read receipt for the job folder `job` from its _prompt.txt. Returns (file name, receipt)."""
    import re
    path = job / PROMPT_NAME
    if not path.is_file():
        raise ValueError(f"{PROMPT_NAME} not found in {job}: run this from the job folder, or write the receipt by hand")
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    start = re.search(r"^===== AGENTS\.md เริ่ม =====\n", text, re.M)
    end = start and re.search(r"^===== AGENTS\.md จบ \(บรรทัด (\d+) จาก (\d+)\) =====$", text[start.end():], re.M)
    if not start or not end:
        raise ValueError(f"{PROMPT_NAME} has no numbered AGENTS.md block: write the receipt by hand")
    body = text[start.end():start.end() + end.start()]
    lines = []
    for number, raw in enumerate(body[:-1].split("\n") if body.endswith("\n") else body.split("\n"), 1):
        match = re.match(r" *(\d+) \| ?", raw)
        if not match or int(match.group(1)) != number:
            raise ValueError(f"AGENTS.md line {number} in {PROMPT_NAME} is not numbered as expected: write the receipt by hand")
        lines.append(raw[match.end():])
    if len(lines) != int(end.group(1)):
        raise ValueError(f"{PROMPT_NAME} says AGENTS.md has {end.group(1)} lines but {len(lines)} were found")
    task = text[start.end() + end.end():]
    wanted = re.search(r"คัดลอกข้อความของบรรทัด ([\d, ]+) ของ AGENTS\.md", task)
    if not wanted:
        raise ValueError("this job does not ask for a read receipt (no line numbers in the task text)")
    numbers = [int(n) for n in re.findall(r"\d+", wanted.group(1))]
    if not numbers or any(n < 1 or n > len(lines) for n in numbers):
        raise ValueError(f"the task asks for lines {numbers} but AGENTS.md has {len(lines)} lines")
    headings, fence = [], False
    for line in lines:  # same rule as ANVIL: lines starting with #, not inside a ``` block
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence and re.match(r"#{1,6}\s+\S", line):
            headings.append(re.sub(r"^#+\s*", "", line).strip())
    named = re.search(r"ให้เขียนไฟล์ (\S+) ไว้ที่โฟลเดอร์งาน", task)
    name = named.group(1) if named and "/" not in named.group(1) and "\\" not in named.group(1) else RECEIPT_NAME
    return name, {"บรรทัด": {str(n): lines[n - 1] for n in numbers}, "หัวข้อ": headings}


def receipt_main(argv):
    """`box.py receipt [--job FOLDER]`: write the read receipt next to ports.json. Exit 0 written · 2 error."""
    import json as _json
    from pathlib import Path as _Path
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if argv and argv[0] == "--job" and len(argv) == 2:
            job = _Path(argv[1])
        elif not argv:
            job = _Path.cwd() if (_Path.cwd() / PROMPT_NAME).is_file() else _Path(__file__).resolve().parent.parent
        else:
            raise ValueError("bad command: use `receipt` or `receipt --job FOLDER`")
        name, receipt = read_receipt(job)
        (job / name).write_text(_json.dumps(receipt, ensure_ascii=False, indent=1), encoding="utf-8")
        result, code = {"status": "written", "file": name, "lines": [int(n) for n in receipt["บรรทัด"]],
                        "headings": len(receipt["หัวข้อ"])}, 0
    except (OSError, ValueError) as error:
        result, code = {"status": "error", "error": str(error)}, 2
    print(_json.dumps(result, ensure_ascii=False, indent=1))
    return code

# --------------------------------------------------------------------------- hold port (ANVIL)
# What arrived cannot be worked on: `box.py hold --reason "..."` writes one short note into the hold
# port (พักงาน), which the flow wires to the black store of the group. It is the only problem note
# allowed in out/. A box without that port gets an error and reports in its reply text instead.

HOLD_PORT = "พักงาน"


def hold_note(job, reason, now=None):
    """Write the hold note for job folder `job`. Returns (note path relative to the job folder, files this
    job already put into its other output ports)."""
    import datetime
    import hashlib
    import json as _json
    import re
    reason = " ".join(str(reason).split())
    if not reason:
        raise ValueError("--reason is empty: say in one or two sentences what is missing or wrong")
    if len(reason) > 2000:
        raise ValueError("--reason is longer than 2,000 characters: keep it short")
    ports = job / "ports.json"
    if not ports.is_file():
        raise ValueError(f"ports.json not found in {job}: hold only works in an ANVIL job folder; report in your reply instead")
    try:
        outputs = _json.loads(ports.read_text(encoding="utf-8-sig")).get("outputs") or {}
    except (ValueError, AttributeError):
        raise ValueError("ports.json is not readable; report in your reply instead") from None
    if not isinstance(outputs, dict) or not isinstance(outputs.get(HOLD_PORT), str) or not outputs[HOLD_PORT].strip():
        raise ValueError(f"this box has no output port named {HOLD_PORT}: do not write any file, report in your reply instead")
    root = job.resolve()
    folder = lambda value: (root / str(value).replace("\\", "/")).resolve()  # noqa: E731
    target = folder(outputs[HOLD_PORT])
    others = {name: folder(value) for name, value in outputs.items() if name != HOLD_PORT and isinstance(value, str)}
    if (root / "out") not in target.parents or target in others.values():
        raise ValueError(f"port {HOLD_PORT} does not point to its own folder inside out/: report in your reply instead")
    sent = sorted(path.relative_to(root).as_posix() for where in others.values() if where.is_dir() and root in where.parents
                  for path in where.rglob("*") if path.is_file())
    box = ""
    prompt = job / "_prompt.txt"
    if prompt.is_file():
        with prompt.open(encoding="utf-8", errors="replace") as handle:
            found = re.match(r'คุณคือกล่อง "([^"\n]+)"', handle.readline())
        box = found.group(1) if found else ""
    arrived = []
    inputs = root / "in"
    if inputs.is_dir():
        for path in sorted(p for p in inputs.rglob("*") if p.is_file()):
            data = path.read_bytes()
            arrived.append(f"- `{path.relative_to(root).as_posix()}` · {len(data):,} bytes · sha256 {hashlib.sha256(data).hexdigest()[:16]}")
    now = now or datetime.datetime.now()
    label = re.sub(r'[\\/:*?"<>|\s]+', " ", box).strip()[:60]
    name = f"พักงาน_{label + '_' if label else ''}{now.strftime('%Y%m%d-%H%M%S')}.md"
    if (target / name).exists():
        raise ValueError(f"a hold note was already written in this second ({name}): one note per job is enough")
    lines = ["# พักงาน", "", f"- กล่อง: {box or 'ไม่ทราบชื่อ'}", f"- เวลา: {now.strftime('%Y-%m-%d %H:%M:%S')}",
             f"- เหตุผล: {reason}", "", "## ของที่เข้ามา", "", *(arrived or ["- ไม่มีไฟล์"]), "",
             "## ส่งออกไปแล้วในรอบนี้", "", *([f"- `{item}`" for item in sent] or ["- ไม่มี"]), ""]
    target.mkdir(parents=True, exist_ok=True)
    (target / name).write_text("\n".join(lines), encoding="utf-8")
    return (target / name).relative_to(root).as_posix(), sent


def hold_main(argv):
    """`box.py hold --reason TEXT [--job FOLDER]`. Exit 0 held · 2 error (nothing written)."""
    import json as _json
    from pathlib import Path as _Path
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    usage = 'bad command: use `hold --reason "what is missing or wrong"`'
    try:
        options = {}
        rest = list(argv)
        while rest:
            key = rest.pop(0)
            if key not in ("--reason", "--job") or key in options or not rest:
                raise ValueError(usage)
            options[key] = rest.pop(0)
        if "--reason" not in options:
            raise ValueError(usage)
        if "--job" in options:
            job = _Path(options["--job"])
        else:
            job = _Path.cwd() if (_Path.cwd() / "ports.json").is_file() else _Path(__file__).resolve().parent.parent
        note, sent = hold_note(job, options["--reason"])
        result, code = {"status": "held", "file": note, "port": HOLD_PORT, "already_sent": sent}, 0
    except (OSError, ValueError) as error:
        result, code = {"status": "error", "error": str(error)}, 2
    print(_json.dumps(result, ensure_ascii=False, indent=1))
    return code


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["receipt"]:
        return receipt_main(argv[1:])
    if argv[:1] == ["hold"]:
        return hold_main(argv[1:])
    args = parser().parse_args(argv)
    args.input = args.input or default_in()
    if args.station == "research":
        args.side = SIDE_ALIAS[args.side]
    handler = HANDLERS[(args.station, getattr(args, "action", None))]
    cleanups = []
    try:
        check_folders(args)
        work = make_work(args, cleanups)
        result, code = handler(args, work), 0
    except Waiting as waiting:
        result, code = waiting.result, 3
    except Exception as error:  # every failure ends as JSON with exit 2, never a traceback
        result, code = {"status": "error", "error": f"{type(error).__name__}: {error}" if not isinstance(error, ERRORS) else str(error)}, 2
    finally:
        for cleanup in cleanups:
            cleanup()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
