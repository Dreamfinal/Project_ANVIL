"""A project = one folder (phase 4, "โปรเจกต์ = โฟลเดอร์"): copy the folder to another PC, open it with ANVIL
and the whole factory is there, control panels and attached files included.

    <ชื่อโปรเจกต์>/
        ผัง.anvil.json          boxes, pipes, places, settings (files are named, not inlined)
        อ่านก่อน.txt            says the folder opens with ANVIL
        กล่อง/<01-ชื่อกล่อง>/
            AGENTS.md            the text for the Agent
            แผงควบคุม.json       the panel's controls
            ค่าที่ตั้ง.json        the values set on the panel
            ตัวอย่าง/<ชื่อไฟล์>     example files (a PDF's text beside it as <ชื่อ>.pdf.txt)
            เครื่องมือ/<ชื่อ>.py    scripts
        ชุดค่ารัน/<ชื่อ>.json     saved run settings
        ตารางเวลา.json          whether the clocks were on
        เส้นท่อ.json            the pipes as the screen last laid them (phase 7 item 165): opened again, they are
                                drawn at once instead of laid again; lost or broken, they are simply laid again

Not in the folder: results and run history (the database of the machine that ran them), passwords, keys,
Google login, machine settings.

The rest of ANVIL keeps working on the usual flow (files as sha256 refs to stored blobs): reading a project
stores every file as a blob and gives the refs; writing one takes the blobs back out into files. The sha256
written in ผัง.anvil.json is what the file held when ANVIL last wrote it; a file changed by another program
simply gives another sha256 when read.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import tempfile
import threading
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

FORMAT = "anvil-project/1"
FLOW_FILE = "ผัง.anvil.json"
README = "อ่านก่อน.txt"
BOXES = "กล่อง"
PRESETS = "ชุดค่ารัน"
SCHEDULE = "ตารางเวลา.json"
ROUTES = "เส้นท่อ.json"
MAX_ROUTES_BYTES = 4 * 1024 * 1024
AGENTS_FILE = "AGENTS.md"
PANEL_FILE = "แผงควบคุม.json"
VALUES_FILE = "ค่าที่ตั้ง.json"
EXAMPLES = "ตัวอย่าง"
TOOLS = "เครื่องมือ"
NAME_RE = re.compile(r"^[0-9A-Za-z฀-๿ _.-]{1,64}$")
BAD_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
MAX_FLOW_BYTES = 8 * 1024 * 1024
MAX_PRESETS = 50

README_TEXT = """โฟลเดอร์นี้คือโปรเจกต์ของ ANVIL

เปิดด้วย ANVIL: ไฟล์ ▾ → เปิดโฟลเดอร์… แล้วเลือกโฟลเดอร์นี้
ก๊อบทั้งโฟลเดอร์ไปเครื่องอื่นได้ เปิดแล้วจะเห็นผังทั้งโรงงาน พร้อมแผงควบคุมและไฟล์แนบ

ข้างใน
  ผัง.anvil.json      กล่อง ท่อ ตำแหน่ง การตั้งค่า
  กล่อง\\             1 โฟลเดอร์ต่อ 1 กล่อง: AGENTS.md แผงควบคุม ค่าที่ตั้ง ตัวอย่าง เครื่องมือ
  ชุดค่ารัน\\          ชุดค่าที่บันทึกไว้ตอนกดรัน
  ตารางเวลา.json      เปิด/ปิดการทำงานตามเวลา
  เส้นท่อ.json        เส้นท่อที่จัดไว้แล้ว เปิดผังแล้วเห็นเส้นตรงทันที (ลบได้ ANVIL จะจัดเส้นใหม่เอง)

แก้ AGENTS.md ด้วยโปรแกรมอื่นได้ ANVIL จะเห็นว่าไฟล์เปลี่ยนและถามก่อนเขียนทับ
ไม่อยู่ในโฟลเดอร์: ผลงานและประวัติการรัน (อยู่ในเครื่องที่รัน) รหัสผ่าน กุญแจ ล็อกอิน Google
"""


class ProjectError(Exception):
    def __init__(self, status: int, message: str, code: str = "PROJECT", detail: Any = None):
        super().__init__(message)
        self.status, self.message, self.code, self.detail = status, message, code, detail


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_root() -> Path:
    if os.environ.get("ANVIL_PROJECTS_DIR"):
        return Path(os.environ["ANVIL_PROJECTS_DIR"])
    return Path.home() / "Documents" / "ANVIL"


def check_name(name: str) -> str:
    name = str(name or "").strip()
    if not NAME_RE.match(name) or name.strip(" .") != name or ".." in name:
        raise ProjectError(400, "ชื่อโปรเจกต์ใช้ได้เฉพาะตัวอักษรไทย อังกฤษ ตัวเลข ช่องว่าง - _ . ยาวไม่เกิน 64 ตัว", "NAME")
    return name


def is_project(folder: Path) -> bool:
    try:
        return (folder / FLOW_FILE).is_file()
    except OSError:
        return False


# ---------------------------------------------------------------- stored files (storing and checking: blobs.py)

def blob_bytes(db, digest: str) -> bytes | None:
    """A stored file, or None when there is none."""
    from . import blobs
    try:
        return blobs.read(db, digest)
    except blobs.Missing:
        return None


# ---------------------------------------------------------------- files

def _sha_file(p: Path) -> str | None:
    try:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            while chunk := f.read(1 << 20):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


# Windows will not put a new file in place of one that something has open, even only to read it (a scan by the
# antivirus, a backup, OneDrive, another request reading it): "Access is denied" (data/server-err.log 16-17 Nov 2026,
# projects.json while a project was being opened). Such a hold lasts a moment: the swap is tried again for ~2 s.
_REPLACE_TRIES = 12


def _replace(tmp: str, p: Path) -> None:
    for i in range(_REPLACE_TRIES):
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            if i == _REPLACE_TRIES - 1:
                raise
            time.sleep(min(0.02 * (i + 1), 0.3))


def _write_atomic(p: Path, data: bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".tmp-", suffix=p.suffix)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        _replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _write_if_changed(p: Path, data: bytes) -> bool:
    try:
        if p.stat().st_size == len(data) and p.read_bytes() == data:
            return False
    except OSError:
        pass
    _write_atomic(p, data)
    return True


def _inside(root: Path, rel: str) -> Path:
    """A path written in ผัง.anvil.json, kept inside the project folder."""
    rel = str(rel or "").replace("\\", "/")
    parts = [x for x in rel.split("/") if x]
    if not parts or any(x in (".", "..") or BAD_CHARS.search(x) for x in parts) or ":" in rel:
        raise ProjectError(422, f"ที่อยู่ไฟล์ในผังไม่ถูกต้อง: {rel}", "BAD_PATH")
    return root.joinpath(*parts)


def safe_file_name(name: str, fallback: str) -> str:
    name = BAD_CHARS.sub("_", str(name or "")).strip(" .")[:80]
    return name or fallback


def box_folder_name(label: str, node_id: str) -> str:
    """"1 คัดประเด็น" → "01-คัดประเด็น"; other labels as they are (without what Windows forbids)."""
    label = str(label or "").strip()
    m = re.match(r"^(\d{1,3})\s*[-.)]?\s+(.+)$", label)
    name = f"{int(m.group(1)):02d}-{m.group(2)}" if m else label
    return safe_file_name(name, node_id)[:60].strip(" .") or node_id


def _refs(ex: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """(path inside the box folder, ref) of every stored file a box holds."""
    out: list[tuple[str, dict[str, Any]]] = []
    p = ex.get("panel")
    if isinstance(p, dict):
        if isinstance(p.get("controls"), dict):
            out.append((PANEL_FILE, p["controls"]))
        if isinstance(p.get("values"), dict):
            out.append((VALUES_FILE, p["values"]))
    for f in ex.get("examples") or []:
        if isinstance(f, dict) and isinstance(f.get("name"), str):
            out.append((f"{EXAMPLES}/{f['name']}", f))
            if isinstance(f.get("text"), dict):
                out.append((f"{EXAMPLES}/{f['name']}.txt", f["text"]))
    for f in ex.get("scripts") or []:
        if isinstance(f, dict) and isinstance(f.get("name"), str):
            out.append((f"{TOOLS}/{f['name']}", f))
    return out


def _has_files(ex: Any) -> bool:
    return isinstance(ex, dict) and (isinstance(ex.get("agents_md"), (str, dict)) or bool(_refs(ex)))


def managed_files(doc: dict[str, Any]) -> list[str]:
    """Every file of the folder that ผัง.anvil.json names (relative, with /)."""
    out = []
    for n in doc.get("nodes") or []:
        folder, ex = n.get("folder"), n.get("executor")
        if not isinstance(folder, str) or not isinstance(ex, dict):
            continue
        if isinstance(ex.get("agents_md"), dict):
            out.append(f"{folder}/{AGENTS_FILE}")
        out += [f"{folder}/{rel}" for rel, _ref in _refs(ex)]
    return out


def read_doc(folder: Path) -> dict[str, Any]:
    p = folder / FLOW_FILE
    try:
        doc = json.loads(p.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ProjectError(404, f"ไม่พบ {FLOW_FILE} ในโฟลเดอร์นี้ (ยังไม่ใช่โปรเจกต์ ANVIL)", "NOT_PROJECT")
    except (OSError, ValueError) as e:
        raise ProjectError(422, f"อ่าน {FLOW_FILE} ไม่ได้: {e}", "BAD_FLOW_FILE")
    if not isinstance(doc, dict) or doc.get("schema") != "anvil-flow/1":
        raise ProjectError(422, f"{FLOW_FILE} ไม่ใช่ผัง ANVIL (anvil-flow/1)", "BAD_FLOW_FILE")
    return doc


def project_info(doc: dict[str, Any]) -> dict[str, Any]:
    p = doc.get("anvil_project")
    return p if isinstance(p, dict) else {}


# ---------------------------------------------------------------- write

def _with_agent_revs(db, flow: dict[str, Any]) -> dict[str, Any]:
    """A box holding a library Agent says which version its copy is (executor.agent.rev, phase 7 item 189 step 2ก):
    the live room gives it (agents.resolve); a flow saved another way (PUT /api/flows, a script) gets it here when its
    copy is the library's now. A copy that is not: no version (api._sync_agents decides on it as before)."""
    from .agent_refs import agent_rev, box_agent
    nodes = flow.get("nodes") or []
    need = {aid for n in nodes if isinstance(n, dict) and (aid := box_agent(n)) and not n["executor"]["agent"].get("rev")}
    if not need:
        return flow
    from . import store
    f = store.for_flow(db, flow["name"], create=False) if isinstance(flow.get("name"), str) and flow["name"] else None
    if f is None:  # no factory database yet: no library of it either (item 203: each factory has its own)
        return flow
    lib = {a["_id"]: a for a in f.agents.find({"_id": {"$in": sorted(need)}}, {"def": 1, "name": 1})}
    canon = lambda d: json.dumps(d, sort_keys=True, ensure_ascii=False)  # noqa: E731
    out = []
    for n in nodes:
        aid = box_agent(n) if isinstance(n, dict) else None
        a = lib.get(aid) if aid else None
        if a is not None and not n["executor"]["agent"].get("rev"):
            ex, ref = n["executor"], n["executor"]["agent"]
            if ref.get("name") == a["name"] and canon({k: v for k, v in ex.items() if k != "agent"}) == canon(a["def"]):
                n = {**n, "executor": {**ex, "agent": {**ref, "rev": agent_rev(a["name"], a["def"])}}}
        out.append(n)
    return {**flow, "nodes": out}


def write_project(db, folder: Path, flow: dict[str, Any], *, project_id: str | None = None,
                  name: str | None = None) -> dict[str, Any]:
    """Write the flow into the folder: files first, ผัง.anvil.json last, then files the flow no longer has.
    Only files whose content changed are written (their dates show what really changed)."""
    folder.mkdir(parents=True, exist_ok=True)
    flow = _with_agent_revs(db, flow)
    try:
        old = read_doc(folder)
    except ProjectError:
        old = {}
    info = project_info(old)
    pid = project_id or info.get("id") or "pj_" + secrets.token_hex(8)
    old_folder = {n.get("id"): n.get("folder") for n in old.get("nodes") or []
                  if isinstance(n, dict) and isinstance(n.get("folder"), str)}
    old_managed = set(managed_files(old))

    nodes_out: list[dict[str, Any]] = []
    taken: dict[str, str] = {}  # lower-case box folder → node id
    plan: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for n in flow.get("nodes") or []:
        if not isinstance(n, dict):
            continue
        n = dict(n)
        n.pop("folder", None)
        ex = n.get("executor")
        if _has_files(ex):
            want = box_folder_name(n.get("label"), str(n.get("id")))
            if want.lower() in taken:
                want = safe_file_name(f"{want} ({n.get('id')})", str(n.get("id")))
            taken[want.lower()] = str(n.get("id"))
            n["folder"] = f"{BOXES}/{want}"
            plan.append((n, dict(ex)))
        nodes_out.append(n)

    # a box whose name changed: its folder is renamed (when the new name is free), so files the user
    # put there themselves move with it
    for n, _ex in plan:
        was = old_folder.get(n.get("id"))
        if was and was != n["folder"]:
            src, dst = _inside(folder, was), _inside(folder, n["folder"])
            if src.is_dir() and not dst.exists():
                try:
                    src.rename(dst)
                    old_managed = {(n["folder"] + m[len(was):]) if m.startswith(was + "/") else m for m in old_managed}
                except OSError:
                    n["folder"] = was  # in use by another program: keep the old name this time

    written: list[str] = []
    for n, ex in plan:
        base = n["folder"]
        text = ex.get("agents_md")
        if isinstance(text, str):
            if _write_if_changed(_inside(folder, f"{base}/{AGENTS_FILE}"), text.encode("utf-8")):
                written.append(f"{base}/{AGENTS_FILE}")
            ex["agents_md"] = {"file": AGENTS_FILE}
        for rel, ref in _refs(ex):
            digest = ref.get("sha256")
            target = _inside(folder, f"{base}/{rel}")
            if not isinstance(digest, str) or _sha_file(target) == digest:
                continue
            data = blob_bytes(db, digest)
            if data is None:
                raise ProjectError(409, f"กล่อง {n.get('label')}: ไม่พบไฟล์ {rel} ในเครื่อง (sha256 {digest[:12]}…)", "BLOB_MISSING")
            _write_atomic(target, data)
            written.append(f"{base}/{rel}")
        n["executor"] = ex

    doc = {k: v for k, v in flow.items() if k not in ("nodes", "anvil_project")}
    doc["schema"] = "anvil-flow/1"
    doc["name"] = name or flow.get("name") or folder.name
    doc["nodes"] = nodes_out
    doc["anvil_project"] = {"format": FORMAT, "id": pid, "saved_at": now_iso()}
    data = json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8")
    if len(data) > MAX_FLOW_BYTES:
        raise ProjectError(413, "ผังใหญ่เกิน 8 MB", "TOO_BIG")
    _write_atomic(folder / FLOW_FILE, data)
    if not (folder / README).exists():
        _write_atomic(folder / README, README_TEXT.encode("utf-8"))

    # files the flow no longer has (a removed example, a removed box): only files ANVIL wrote itself;
    # a folder is removed only when nothing else is left in it
    gone = old_managed - set(managed_files(doc))
    for rel in sorted(gone):
        try:
            p = _inside(folder, rel)
            p.unlink(missing_ok=True)
            for d in (p.parent, p.parent.parent):
                if d != folder and folder in d.parents and d.is_dir() and not any(d.iterdir()):
                    d.rmdir()
        except (OSError, ProjectError):
            pass
    return {"id": pid, "written": written, "removed": sorted(gone), **stamp(folder)}


# ---------------------------------------------------------------- read

def read_project(db, folder: Path) -> dict[str, Any]:
    """The flow as the rest of ANVIL uses it: every file of the folder stored as a blob, refs filled in.
    `changed` = files that differ from what ANVIL last wrote (edited by another program, or a newer copy)."""
    from . import blobs
    doc = read_doc(folder)
    info = project_info(doc)
    warnings: list[str] = []
    changed: list[str] = []
    newest: dict[str, float] = {}  # node id → newest date of its files
    nodes = []
    for n in doc.get("nodes") or []:
        if not isinstance(n, dict):
            continue
        n = dict(n)
        base = n.pop("folder", None)
        ex = n.get("executor")
        if isinstance(base, str) and isinstance(ex, dict):
            ex = json.loads(json.dumps(ex))
            label = n.get("label") or n.get("id")
            times: list[float] = []
            if isinstance(ex.get("agents_md"), dict):
                p = _inside(folder, f"{base}/{AGENTS_FILE}")
                try:
                    ex["agents_md"] = p.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
                    times.append(p.stat().st_mtime)
                except FileNotFoundError:
                    ex["agents_md"] = ""
                    warnings.append(f"กล่อง {label}: ไม่พบ {base}/{AGENTS_FILE}")
                except (OSError, UnicodeDecodeError) as e:
                    ex["agents_md"] = ""
                    warnings.append(f"กล่อง {label}: อ่าน {AGENTS_FILE} ไม่ได้ ({e})")
            lost: list[dict[str, Any]] = []
            for rel, ref in _refs(ex):
                p = _inside(folder, f"{base}/{rel}")
                try:
                    data = p.read_bytes()
                    times.append(p.stat().st_mtime)
                except OSError:
                    if isinstance(ref.get("sha256"), str) and blobs.have(db, [ref["sha256"]]):
                        warnings.append(f"กล่อง {label}: ไม่พบ {base}/{rel} ใช้สำเนาที่อยู่ในเครื่องนี้แทน")
                    else:
                        warnings.append(f"กล่อง {label}: ไม่พบ {base}/{rel} (เอาออกจากกล่องแล้ว)")
                        lost.append(ref)
                    continue
                digest = blobs.put(db, data)["sha256"]
                if digest != ref.get("sha256"):
                    changed.append(f"{base}/{rel}")
                ref["sha256"], ref["size"] = digest, len(data)
            if lost:
                _drop(ex, lost)
            newest[str(n.get("id"))] = max(times) if times else 0.0
            n["executor"] = ex
        nodes.append(n)
    flow = {k: v for k, v in doc.items() if k not in ("nodes", "anvil_project")}
    flow["nodes"] = nodes
    return {"flow": flow, "id": info.get("id"), "saved_at": info.get("saved_at"), "warnings": warnings,
            "changed": changed, "newest": newest}


def _drop(ex: dict[str, Any], lost: list[dict[str, Any]]) -> None:
    ids = {id(r) for r in lost}
    p = ex.get("panel")
    if isinstance(p, dict) and any(id(p.get(k)) in ids for k in ("controls", "values")):
        ex.pop("panel", None)
    for key in ("examples", "scripts"):
        if isinstance(ex.get(key), list):
            keep = []
            for f in ex[key]:
                if id(f) in ids:
                    continue
                if isinstance(f, dict) and id(f.get("text")) in ids:
                    f = {k: v for k, v in f.items() if k != "text"}
                keep.append(f)
            ex[key] = keep


# ---------------------------------------------------------------- "changed outside"

_managed: dict[str, tuple[tuple[int, int], list[str]]] = {}  # flow file → (its date and size, managed_files of it)


def _managed_now(folder: Path) -> list[str]:
    """managed_files of the folder's flow, read again only when ผัง.anvil.json changed (phase 8 item 278)."""
    try:
        st = (folder / FLOW_FILE).stat()
    except OSError:
        return managed_files(read_doc(folder))  # (says what is wrong)
    key, at = str(folder), (st.st_mtime_ns, st.st_size)
    hit = _managed.get(key)
    if hit is None or hit[0] != at:
        _managed[key] = hit = (at, managed_files(read_doc(folder)))
    return hit[1]


def stamp(folder: Path) -> dict[str, Any]:
    """A fingerprint of the files ANVIL keeps in the folder (sizes and dates): a different one means
    something changed them since. `files` = path → date, to say which."""
    try:
        managed = _managed_now(folder)
    except ProjectError:
        return {"stamp": "", "files": {}}
    files: dict[str, str] = {}
    parts = []
    for rel in [FLOW_FILE, *managed]:
        try:
            st = _inside(folder, rel).stat()
            parts.append(f"{rel}|{st.st_size}|{st.st_mtime_ns}")
            files[rel] = datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat()
        except (OSError, ProjectError):
            parts.append(f"{rel}|-")
    return {"stamp": hashlib.sha1("\n".join(parts).encode("utf-8")).hexdigest(), "files": files}


# ---------------------------------------------------------------- what a folder holds (before opening it)

def inspect(db, folder: Path) -> dict[str, Any]:
    doc = read_doc(folder)
    info = project_info(doc)
    nodes = [n for n in doc.get("nodes") or [] if isinstance(n, dict)]
    boxes = [n for n in nodes if n.get("kind") == "box"]
    panels = [n for n in boxes if isinstance((n.get("executor") or {}).get("panel"), dict)]
    missing = [rel for rel in managed_files(doc) if not _inside(folder, rel).is_file()]
    return {
        "name": str(doc.get("name") or folder.name), "id": info.get("id"), "saved_at": info.get("saved_at"),
        "path": str(folder), "boxes": len(boxes), "edges": len(doc.get("edges") or []),
        "agents": sum(1 for n in boxes if isinstance((n.get("executor") or {}).get("agents_md"), (str, dict))),
        "panels": [{"box": n.get("label") or n.get("id"), "count": (n["executor"]["panel"].get("count") or 0)} for n in panels],
        "presets": len(list_presets(folder)), "schedule_active": bool(read_schedule(folder).get("active")),
        "clocks": sum(1 for n in nodes if n.get("kind") == "gate" and (n.get("gate") or {}).get("type") == "clock"),
        "missing": missing,
    }


# ---------------------------------------------------------------- run settings, schedule

def list_presets(folder: Path) -> list[dict[str, Any]]:
    d = folder / PRESETS
    out = []
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            j = json.loads(p.read_text(encoding="utf-8-sig"))
            if isinstance(j, dict) and isinstance(j.get("settings"), dict):
                out.append({"id": str(j.get("id") or p.stem), "name": str(j.get("name") or p.stem),
                            "settings": j["settings"], "created_at": j.get("created_at") or "", "file": p.name})
        except (OSError, ValueError):
            continue
    out.sort(key=lambda x: x["created_at"])
    return out


def add_preset(folder: Path, title: str, settings: dict[str, Any], pid: str | None = None,
               created_at: str | None = None) -> dict[str, Any]:
    have = list_presets(folder)
    if len(have) >= MAX_PRESETS:
        raise ProjectError(422, f"บันทึกแบบการรันได้ไม่เกิน {MAX_PRESETS} แบบต่อผัง", "TOO_MANY")
    used = {x["file"].lower() for x in have}
    base = safe_file_name(title, "แบบการรัน")
    fname, k = f"{base}.json", 2
    while fname.lower() in used:
        fname, k = f"{base} ({k}).json", k + 1
    pid = pid or "rp_" + secrets.token_hex(6)
    doc = {"id": pid, "name": title, "settings": settings, "created_at": created_at or now_iso()}
    _write_atomic(folder / PRESETS / fname, json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8"))
    return {"id": pid, "name": title, "settings": settings}


def update_preset(folder: Path, pid: str, title: str, settings: dict[str, Any]) -> dict[str, Any] | None:
    """Save over a run setting (owner 12 Nov 2026: "ควรมีปุ่มฟันเฟือง ให้กดแล้วปรับแต่ง หรือลบทิ้งได้"): same id, same
    file, same place in the list; the new name and settings."""
    for x in list_presets(folder):
        if x["id"] == pid:
            doc = {"id": pid, "name": title, "settings": settings, "created_at": x["created_at"] or now_iso()}
            _write_atomic(folder / PRESETS / x["file"], json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8"))
            return {"id": pid, "name": title, "settings": settings}
    return None


def delete_preset(folder: Path, pid: str) -> bool:
    for x in list_presets(folder):
        if x["id"] == pid:
            (folder / PRESETS / x["file"]).unlink(missing_ok=True)
            return True
    return False


def read_schedule(folder: Path) -> dict[str, Any]:
    try:
        j = json.loads((folder / SCHEDULE).read_text(encoding="utf-8-sig"))
        return j if isinstance(j, dict) else {}
    except (OSError, ValueError):
        return {}


def write_schedule(folder: Path, active: bool) -> None:
    _write_atomic(folder / SCHEDULE, json.dumps({"active": bool(active), "updated_at": now_iso()},
                                               ensure_ascii=False, indent=2).encode("utf-8"))


def read_routes(folder: Path) -> dict[str, Any] | None:
    """The pipes as last laid (เส้นท่อ.json), or None: none yet, or a file that is not one (laid again, nothing lost)."""
    try:
        j = json.loads((folder / ROUTES).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return j if isinstance(j, dict) else None


def write_routes(folder: Path, laid: dict[str, Any]) -> int:
    """Keep the pipes as laid (checked by bodies.RoutesSave first). Not part of the flow: not in its history, not in
    the folder's stamp (writing it is no "changed outside"). Returns the bytes written.
    Pipes of another flow (not one box of them in this folder's flow) are refused (phase 8 item 284): a page still open
    from before that fix sends the pipes of the factory it had open before this one."""
    laid_around, has = {n["id"] for n in laid["nodes"]}, {n.get("id") for n in read_doc(folder).get("nodes") or []}
    if laid_around and has and not laid_around & has:
        raise ProjectError(409, "เส้นท่อที่ส่งมาเป็นของผังอื่น (ไม่มีกล่องไหนอยู่ในผังนี้เลย) จึงไม่เก็บ", "OTHER_FLOW")
    data = json.dumps(laid, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(data) > MAX_ROUTES_BYTES:
        raise ProjectError(413, f"เส้นท่อของผังนี้ใหญ่เกิน {MAX_ROUTES_BYTES // (1024 * 1024)} MB เก็บไว้ไม่ได้ (เปิดผังครั้งหน้าจะจัดเส้นใหม่)",
                           "TOO_BIG")
    _write_if_changed(folder / ROUTES, data)
    return len(data)


# ---------------------------------------------------------------- the list of projects on this machine

class Registry:
    """data/projects.json: the projects this machine knows (name → folder), the ids it has seen (a folder
    whose id is new came from another machine), and where new projects go."""

    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.RLock()

    def load(self) -> dict[str, Any]:
        # read under the same lock as the writes: a request reading the list holds the file open for a moment, and
        # on Windows the write of another request could not put the new list in its place meanwhile
        with self.lock:
            try:
                j = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                j = {}
        j.setdefault("projects", {})
        j.setdefault("seen", [])
        j.setdefault("groups", [])
        return j

    def save(self, j: dict[str, Any]) -> None:
        _write_atomic(self.path, json.dumps(j, ensure_ascii=False, indent=2).encode("utf-8"))

    def root(self) -> Path:
        r = self.load().get("root")
        return Path(r) if r else default_root()

    def get(self, name: str) -> dict[str, Any] | None:
        return self.load()["projects"].get(name)

    def folder(self, name: str) -> Path | None:
        e = self.get(name)
        return Path(e["path"]) if e else None

    def put(self, name: str, folder: Path, pid: str | None, root: Path | None = None) -> None:
        with self.lock:
            j = self.load()
            j["projects"][name] = {"path": str(folder), "id": pid, "opened_at": now_iso()}
            if pid and pid not in j["seen"]:
                j["seen"].append(pid)
            if root is not None:
                j["root"] = str(root)
            self.save(j)

    def touch(self, name: str) -> None:
        """When a project was last opened (the projects page's order). Only a note: a list that cannot be written
        right now does not stop the project from opening (it failed the opening before, 16-17 Nov 2026)."""
        with self.lock:
            j = self.load()
            if name in j["projects"]:
                j["projects"][name]["opened_at"] = now_iso()
                try:
                    self.save(j)
                except OSError:
                    pass

    def remove(self, name: str) -> bool:
        with self.lock:
            j = self.load()
            if j["projects"].pop(name, None) is None:
                return False
            for g in j["groups"]:  # out of its group too (the group itself stays, the owner deletes it)
                g["projects"] = [n for n in g["projects"] if n != name]
            self.save(j)
            return True

    def rename(self, old: str, new: str, folder: Path) -> None:
        with self.lock:
            j = self.load()
            e = j["projects"].pop(old, None) or {}
            j["projects"][new] = {**e, "path": str(folder), "opened_at": now_iso()}
            for g in j["groups"]:  # stays in its group, at its place
                g["projects"] = [new if n == old else n for n in g["projects"]]
            self.save(j)

    def groups(self) -> list[dict[str, Any]]:
        """🗂 The left tab's groups (phase 7 item 164): [{name, projects}] in the owner's order. A project in no
        group is listed under "ไม่มีกลุ่ม"."""
        return self.load()["groups"]

    def set_groups(self, groups: list[dict[str, Any]]) -> None:
        """The whole layout at once. A name not on this list is refused (renamed or removed meanwhile: the page
        asks again), never kept or dropped quietly."""
        with self.lock:
            j = self.load()
            unknown = [n for g in groups for n in g["projects"] if n not in j["projects"]]
            if unknown:
                raise ProjectError(409, f"ไม่มีโปรเจกต์ชื่อ {', '.join(unknown)} ในเครื่องนี้แล้ว (อาจถูกเปลี่ยนชื่อหรือลบ) "
                                        "โหลดหน้าจัดกลุ่มใหม่แล้วลองอีกครั้ง", "NOT_FOUND", {"unknown": unknown})
            j["groups"] = [{"name": g["name"], "projects": list(g["projects"])} for g in groups]
            self.save(j)

    def seen(self, pid: str | None) -> bool:
        return bool(pid) and pid in self.load()["seen"]

    def by_path(self, folder: Path) -> str | None:
        key = os.path.normcase(str(folder.resolve()))
        for name, e in self.load()["projects"].items():
            try:
                if os.path.normcase(str(Path(e["path"]).resolve())) == key:
                    return name
            except OSError:
                continue
        return None


# ---------------------------------------------------------------- the folder as a zip, the folder browser

def zip_folder(folder: Path) -> Iterator[bytes]:
    buf = tempfile.SpooledTemporaryFile(max_size=32 * 1024 * 1024)
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(folder.rglob("*")):
            if p.is_file() and not p.name.startswith(".tmp-"):
                z.write(p, f"{folder.name}/{p.relative_to(folder).as_posix()}")
    buf.seek(0)
    while chunk := buf.read(1 << 20):
        yield chunk
    buf.close()


def places() -> list[dict[str, str]]:
    home = Path.home()
    out = []
    for label, p in (("Desktop", home / "Desktop"), ("Documents", home / "Documents"), ("Downloads", home / "Downloads")):
        if p.is_dir():
            out.append({"label": label, "path": str(p)})
    drives = os.listdrives() if hasattr(os, "listdrives") else ([] if os.name == "nt" else ["/"])
    for d in drives:
        out.append({"label": d.rstrip("\\") or d, "path": d})
    return out


def browse(path: str | None) -> dict[str, Any]:
    folder = Path(path) if path else Path.home()
    try:
        folder = folder.resolve()
        entries = sorted(folder.iterdir(), key=lambda p: p.name.lower())
    except OSError as e:
        raise ProjectError(404, f"เปิดโฟลเดอร์นี้ไม่ได้: {e.strerror or e}", "NO_FOLDER")
    dirs = []
    for p in entries:
        try:
            if not p.is_dir() or p.name.startswith((".", "$")) or p.name in ("System Volume Information",):
                continue
            # Windows' hidden / system folders (AppData, "Application Data", …) stay out of the way
            if getattr(os.lstat(p), "st_file_attributes", 0) & 0x6:  # lstat: the old "Application Data" links
                continue
        except OSError:
            continue
        item: dict[str, Any] = {"name": p.name, "path": str(p), "project": None}
        if is_project(p):
            try:
                doc = read_doc(p)
                item["project"] = {"name": str(doc.get("name") or p.name),
                                   "boxes": sum(1 for n in doc.get("nodes") or [] if isinstance(n, dict) and n.get("kind") == "box")}
            except ProjectError:
                item["project"] = {"name": p.name, "boxes": None}
        dirs.append(item)
    parent = str(folder.parent) if folder.parent != folder else None
    return {"path": str(folder), "parent": parent, "dirs": dirs, "is_project": is_project(folder), "places": places()}
