"""15.0 จับคู่บทแปลกับรูป — Python box (no AI) in front of 15 ทีมประกอบ (Part 4 แปล-รูป, news factory สูตร1).

Why: a translation and the cover image of the same news come down two separate lines (11 แปล, 13–14 ทำรูป).
An "AND ครบทุกชิ้น" gate only joins them inside one run, so when they finish in different runs (or different
people press run) 15 got half a set and held it. This box keeps every piece in a stash on the machine and sends
a ready set to 15 as soon as a translation and the image of the same news are both there.

How a pair is found (in this order):
  1. the ANVIL story id (env ANVIL_TRACE): every piece that came from the same item of
     "รับจาก 12 กรรมการ · ผ่าน" carries it, through both lines and across runs;
  2. a line "รหัสข่าว: <code>" inside the files (for pieces put back by hand, which get a new story id);
  3. a name: the translation's file name (without .<lang>.md) or its code, against the image's .webp name,
     the folder name 14 sent it in (`folder` in _data*.json) or its code (20 Nov: a hand-fed pair had only names).
One image serves every language of its news. A translation is sent once (per exact content).
A piece that waits for its other half gets a note in พักงาน (once), so the wait shows on ANVIL.

Ports (names must match the box on ANVIL): in "บทแปล", in "รูป" · out "ชุดพร้อม", out "พักงาน".
Output: out/ชุดพร้อม/<set>/บทแปล/<translation .md> + out/ชุดพร้อม/<set>/รูป/<image files> + <set>/จับคู่.json
Stash: %LOCALAPPDATA%/ANVIL-stash-news-15 (env ANVIL_PAIR_STASH overrides). Pieces expire after 30 days.
Limit: the stash is per machine, so both halves of a news must reach this box on the same machine.
Exit code: 0 done (including "waiting for the other half"), 2 error (the box's on_fail sends the job to พักงาน).
"""
from __future__ import annotations

import contextlib
import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import sys
import time
from pathlib import Path

IN_TEXT, IN_IMAGE = "บทแปล", "รูป"
OUT_SET, OUT_HOLD = "ชุดพร้อม", "พักงาน"
STASH_ENV = "ANVIL_PAIR_STASH"
STASH_NAME = "ANVIL-stash-news-15"
STASH_DAYS = 30
LOCK_WAIT = 10 * 60
IMAGE_EXT = ".webp"
CODE_LINE = re.compile(r"^[\s>*_#-]*รหัสข่าว[\s*_]*[:：][\s*_]*(.+?)[\s*_]*$", re.M)
SCORE_PREFIX = re.compile(r"^\[[0-9.]+\]\s*")
LANG_SUFFIX = re.compile(r"\.[A-Za-z]{2,3}(?:-[A-Za-z]{2,4})?$")
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
MIN_NAME = 4  # names shorter than this (after norm) are too generic to pair on


class PairError(Exception):
    pass


# --- lock ----------------------------------------------------------------------------------------
if sys.platform == "win32":
    import msvcrt

    def _try_lock(fd):
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)

    def _unlock(fd):
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _try_lock(fd):
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(fd):
        fcntl.flock(fd, fcntl.LOCK_UN)


@contextlib.contextmanager
def locked(root: Path, wait: float = LOCK_WAIT):
    """One job at a time reads and changes the stash (an OS lock: freed when a job dies)."""
    fd = os.open(root / ".lock", os.O_RDWR | os.O_CREAT)
    try:
        start = time.monotonic()
        while True:
            try:
                _try_lock(fd)
                break
            except OSError:
                if time.monotonic() - start > wait:
                    raise PairError(f"ที่พักของถูกงานอื่นใช้อยู่นานเกิน {int(wait)} วินาที: {root}")
                time.sleep(0.2)
        try:
            yield
        finally:
            _unlock(fd)
    finally:
        os.close(fd)


# --- helpers -------------------------------------------------------------------------------------
def norm_code(text: str) -> str:
    """'[70.00]เงินบาทกับรายรับผู้ส่งออกเกษตร.md', 'เงินบาทกับ รายรับผู้ส่งออกเกษตร' and
    'เงินบาทกับ-รายรับผู้ส่งออกเกษตร' give the same code (space, - and _ count as one space)."""
    text = text.strip().strip("`'\"").strip()
    text = SCORE_PREFIX.sub("", text)
    if text.lower().endswith(".md"):
        text = text[:-3]
    return re.sub(r"[\s_\-]+", " ", text).strip().casefold()


def text_names(path: Path) -> list[str]:
    """'[70.00]ข่าวA.TH.md' -> ['ข่าวa']: the file name without score, language code and .md."""
    stem = path.name[:-3] if path.name.lower().endswith(".md") else path.stem
    name = norm_code(LANG_SUFFIX.sub("", SCORE_PREFIX.sub("", stem)))
    return [name] if len(name) >= MIN_NAME else []


def image_names(files: list[Path]) -> list[str]:
    """The .webp names and the folder name 14 sent the piece in (`folder` in the worker's _data*.json)."""
    found = []
    for path in files:
        if path.suffix.lower() == IMAGE_EXT:
            found.append(norm_code(path.stem))
    folders = {p.parent for p in files}
    for folder in folders:
        for side in sorted(folder.glob("_data*.json")):
            try:
                data = json.loads(side.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict) and isinstance(data.get("folder"), str):
                found.append(norm_code(data["folder"]))
    out = []
    for name in found:
        if len(name) >= MIN_NAME and name not in out:
            out.append(name)
    return out


def codes_in(files: list[Path]) -> list[str]:
    found = []
    for path in files:
        if path.suffix.lower() not in (".md", ".txt"):
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            continue
        for m in CODE_LINE.finditer(text):
            code = norm_code(m.group(1))
            if code and code not in found:
                found.append(code)
    return found


def real_files(folder: Path) -> list[Path]:
    """Files a box sent: not ANVIL's side files (_data.json, _data-N.json, *.values.json, _*)."""
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.rglob("*")
                  if p.is_file() and not p.name.startswith("_") and not p.name.endswith(".values.json"))


def digest(files: list[tuple[str, bytes]]) -> str:
    h = hashlib.sha256()
    for name, data in sorted(files):
        h.update(name.encode("utf-8") + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def safe(text: str, limit: int = 40) -> str:
    text = UNSAFE.sub("_", text).strip(" .") or "ชุด"
    return text[:limit].rstrip(" .")


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def write_json(path: Path, data) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: Path, default):
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise PairError(f"อ่าน {path} ไม่ได้ ({error}) ต้องแก้หรือลบไฟล์นี้") from error


# --- stash ---------------------------------------------------------------------------------------
class Stash:
    """<root>/items/<id>/meta.json + <root>/items/<id>/f<N><ext>; <root>/sent.json; <root>/.lock"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.items = self.root / "items"
        self.items.mkdir(parents=True, exist_ok=True)
        self.sent_file = self.root / "sent.json"

    @staticmethod
    def default() -> Path:
        base = os.environ.get(STASH_ENV)
        if base:
            return Path(base)
        return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / STASH_NAME

    def put(self, side: str, files: list[tuple[str, bytes]], trace: str, codes: list[str],
            names: list[str] = ()) -> str:
        """Keep a piece. The same content arriving again (a copy, a rerun) adds its story id, codes and names."""
        item_id = side[0] + digest(files)[:20]
        folder = self.items / item_id
        meta_file = folder / "meta.json"
        meta = read_json(meta_file, None)
        if meta is None:
            folder.mkdir(parents=True, exist_ok=True)
            kept = []
            for i, (name, data) in enumerate(files):
                stored = f"f{i}{Path(name).suffix.lower()}"
                (folder / stored).write_bytes(data)
                kept.append([name, stored])
            meta = {"side": side, "files": kept, "traces": [], "codes": [], "arrived": now_iso()}
        if trace and trace not in meta["traces"]:
            meta["traces"].append(trace)
        for code in codes:
            if code not in meta["codes"]:
                meta["codes"].append(code)
        meta.setdefault("names", [])
        for name in names:
            if name not in meta["names"]:
                meta["names"].append(name)
        meta["seen"] = now_iso()
        write_json(meta_file, meta)
        return item_id

    @staticmethod
    def _keys(meta: dict) -> dict:
        """Pieces kept by an older version: codes normalised the old way and no names. Read them like new ones."""
        if not meta:
            return meta
        codes = []
        for code in meta.get("codes", []):
            code = norm_code(code)
            if code and code not in codes:
                codes.append(code)
        meta["codes"] = codes
        if "names" not in meta:
            files = [Path(n) for n, _ in meta.get("files", [])]
            if meta.get("side") == IN_TEXT:
                meta["names"] = text_names(files[0]) if files else []
            else:
                meta["names"] = [n for n in (norm_code(p.stem) for p in files if p.suffix.lower() == IMAGE_EXT)
                                 if len(n) >= MIN_NAME]
        return meta

    def meta(self, item_id: str) -> dict:
        return self._keys(read_json(self.items / item_id / "meta.json", None) or {})

    def all(self, side: str) -> list[tuple[str, dict]]:
        out = []
        for folder in sorted(self.items.iterdir()):
            meta = read_json(folder / "meta.json", None) if folder.is_dir() else None
            if meta and meta.get("side") == side:
                out.append((folder.name, self._keys(meta)))
        return out

    def files(self, item_id: str) -> list[tuple[str, bytes]]:
        meta = self.meta(item_id)
        return [(name, (self.items / item_id / stored).read_bytes()) for name, stored in meta.get("files", [])]

    def sent(self) -> dict:
        data = read_json(self.sent_file, {})
        if not isinstance(data, dict):
            raise PairError(f"{self.sent_file} ไม่ใช่ JSON object ต้องแก้หรือลบไฟล์นี้")
        return data

    def noted(self, item_id: str, job: str) -> bool:
        """True the first time only (and again on a retry of that same job, whose output never reached ANVIL):
        a waiting piece gets one note in พักงาน, not one per job."""
        meta = self.meta(item_id)
        if not meta:
            return False
        prev = meta.get("noted")
        if prev:
            return bool(job) and isinstance(prev, dict) and prev.get("job") == job
        meta["noted"] = {"at": now_iso(), "job": job}
        write_json(self.items / item_id / "meta.json", meta)
        return True

    def mark_sent(self, text_id: str, image_id: str, job: str, how: str = "") -> None:
        data = self.sent()
        data[text_id] = {"image": image_id, "at": now_iso(), "job": job, "how": how}
        write_json(self.sent_file, data)

    def owned_images(self) -> set[str]:
        """Images already sent with a news by story id or รหัสข่าว (an entry without `how` counts as that too):
        a name match must not take them for another news with the same title (CC R4-1, e.g. a daily gold price)."""
        return {v.get("image") for v in self.sent().values() if v.get("how") != "ชื่อไฟล์"}

    def expire(self, now: float | None = None) -> None:
        limit = (now or time.time()) - STASH_DAYS * 86400
        for folder in list(self.items.iterdir()):
            meta = folder / "meta.json"
            with contextlib.suppress(OSError):
                if folder.is_dir() and (not meta.exists() or meta.stat().st_mtime < limit):
                    shutil.rmtree(folder, ignore_errors=True)
        sent = self.sent()
        kept = {k: v for k, v in sent.items() if (self.items / k).is_dir()}
        if kept != sent:
            write_json(self.sent_file, kept)


def match(text_meta: dict, image_meta: dict) -> str | None:
    """How a translation and an image are the same news: เลขเรื่อง, รหัสข่าว, ชื่อไฟล์ (strongest first) or None."""
    t, i = text_meta, image_meta
    if set(t.get("traces", [])) & set(i.get("traces", [])):
        return "เลขเรื่อง"
    if set(t.get("codes", [])) & set(i.get("codes", [])):
        return "รหัสข่าว"
    if t.get("codes") and i.get("codes"):
        return None  # both carry a รหัสข่าว and they differ: not the same news, whatever the names say (CC R4-2)
    t_keys = set(t.get("codes", [])) | set(t.get("names", []))
    i_keys = set(i.get("codes", [])) | set(i.get("names", []))
    if t_keys & i_keys:
        return "ชื่อไฟล์"
    return None


RANK = {"เลขเรื่อง": 0, "รหัสข่าว": 1, "ชื่อไฟล์": 2}


def best_image(stash: Stash, text_meta: dict) -> tuple[str, str] | None:
    """The newest image of the strongest kind of match (story id, then รหัสข่าว, then name).
    A name match only takes an image no other news already owns."""
    hits = []
    owned = stash.owned_images()
    for image_id, meta in stash.all(IN_IMAGE):
        how = match(text_meta, meta)
        if how == "ชื่อไฟล์" and image_id in owned:
            continue
        if how:
            hits.append((-RANK[how], meta.get("arrived", ""), image_id, how))
    if not hits:
        return None
    _, _, image_id, how = max(hits)
    return image_id, how


# --- job -----------------------------------------------------------------------------------------
def read_ports(job: Path) -> tuple[dict, dict]:
    ports = read_json(job / "ports.json", None)
    if not isinstance(ports, dict):
        raise PairError("ไม่พบ ports.json ในโฟลเดอร์งาน")
    ins, outs = ports.get("inputs") or {}, ports.get("outputs") or {}
    missing = [n for n in (IN_TEXT, IN_IMAGE) if n not in ins] + [n for n in (OUT_SET, OUT_HOLD) if n not in outs]
    if missing:
        raise PairError("ชื่อพอร์ตของกล่องไม่ตรงกับสคริปต์ ขาด: " + ", ".join(missing))
    return {k: job / v for k, v in ins.items()}, {k: job / v for k, v in outs.items()}


def hold(outs: dict, name: str, text: str, suffix: str = "") -> None:
    """Only the title part is cut to 60 characters; the suffix (a short id) is always kept (CC R4F-1)."""
    folder = outs[OUT_HOLD]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{safe(name, 60)}{safe(suffix, 20) if suffix else ''}.md").write_text(text, encoding="utf-8")


def take_in(job: Path, ins: dict, outs: dict, stash: Stash, trace: str) -> tuple[list[str], list[str]]:
    """Put this job's pieces in the stash. Returns (new translation ids, new image ids)."""
    texts, images = [], []
    for path in real_files(ins[IN_TEXT]):
        if path.suffix.lower() != ".md":
            print(f"ข้าม (บทแปลต้องเป็น .md): {path.relative_to(job).as_posix()}")
            continue
        data = path.read_bytes()
        if is_note(data):  # a พักงาน note of this box fed back by hand is not a translation (CC R4-5)
            print(f"ข้าม (เป็นโน้ตพักงานของ 15.0 ไม่ใช่บทแปล): {path.relative_to(job).as_posix()}")
            continue
        if not data.strip():
            hold(outs, f"บทแปลว่าง__{path.stem}", f"# พักงาน: บทแปลว่าง\n\nไฟล์ `{path.relative_to(job).as_posix()}` ไม่มีเนื้อหา\n")
            continue
        texts.append(stash.put(IN_TEXT, [(path.name, data)], trace, codes_in([path]), text_names(path)))
    pieces: dict[Path, list[Path]] = {}
    for path in real_files(ins[IN_IMAGE]):
        pieces.setdefault(path.parent, []).append(path)
    for folder, files in pieces.items():
        if not any(p.suffix.lower() == IMAGE_EXT for p in files):
            continue
        group = [(p.name, p.read_bytes()) for p in files if p.suffix.lower() != ".png"]
        images.append(stash.put(IN_IMAGE, group, trace, codes_in(files), image_names(files)))
    if pieces and not images:
        names = ", ".join(p.relative_to(job).as_posix() for fs in pieces.values() for p in fs)
        hold(outs, "รูปไม่มีไฟล์webp", f"# พักงาน: ช่องรูปได้ของแต่ไม่มีไฟล์ .webp\n\nไฟล์ที่ได้: {names}\n")
    return texts, images


def emit(job_id: str, outs: dict, stash: Stash, text_id: str, image_id: str, how: str) -> str:
    text_meta, image_meta = stash.meta(text_id), stash.meta(image_id)
    (text_name, text_bytes), = stash.files(text_id)
    name = f"{safe(Path(text_name).stem)}__{text_id[1:9]}"
    folder = outs[OUT_SET] / name
    (folder / IN_TEXT).mkdir(parents=True, exist_ok=True)
    (folder / IN_TEXT / text_name).write_bytes(text_bytes)
    (folder / IN_IMAGE).mkdir(parents=True, exist_ok=True)
    for file_name, data in stash.files(image_id):
        (folder / IN_IMAGE / file_name).write_bytes(data)
    write_json(folder / "จับคู่.json", {
        "จับคู่ด้วย": how, "บทแปล": text_name, "รูป": [n for n, _ in image_meta.get("files", [])],
        "เลขเรื่องบทแปล": text_meta.get("traces", []), "เลขเรื่องรูป": image_meta.get("traces", []),
        "รหัสข่าว": sorted(set(text_meta.get("codes", [])) | set(image_meta.get("codes", []))),
        "ส่งเมื่อ": now_iso(), "งาน": job_id,
    })
    stash.mark_sent(text_id, image_id, job_id, how)
    return name


def run(job: Path, stash_root: Path, trace: str, job_id: str = "") -> dict:
    ins, outs = read_ports(job)
    for folder in outs.values():
        folder.mkdir(parents=True, exist_ok=True)
    stash_root.mkdir(parents=True, exist_ok=True)
    with locked(stash_root):
        stash = Stash(stash_root)
        stash.expire()
        new_texts, new_images = take_in(job, ins, outs, stash, trace)
        sent = stash.sent()
        # translations to try: the new ones, and (when an image came) every waiting one of the same news
        todo = list(new_texts)
        for image_id in new_images:
            meta = stash.meta(image_id)
            for text_id, text_meta in stash.all(IN_TEXT):
                prev = sent.get(text_id)
                if text_id in todo or (prev and not (job_id and prev.get("job") == job_id)):
                    continue
                if match(text_meta, meta):
                    todo.append(text_id)
        made = []
        for text_id in todo:
            before = stash.sent().get(text_id)
            # a retry of the same job keeps its job id: the earlier attempt's output never reached ANVIL, so send again
            if before and not (job_id and before.get("job") == job_id):
                name = stash.meta(text_id)["files"][0][0]
                print(f"ส่งไปแล้วครั้งก่อน ไม่ส่งซ้ำ: {name}")
                if text_id in new_texts:
                    hold(outs, f"ส่งไปแล้ว__{Path(name).stem}",
                         f"# พักงาน: บทแปลนี้ถูกจับคู่และส่งไป 15 แล้ว\n\nไฟล์ `{name}` (เนื้อหาเดียวกันทุกตัวอักษร) "
                         f"ส่งไปเมื่อ {before.get('at', '?')} ในงาน `{before.get('job', '?')}` จึงไม่ส่งซ้ำ "
                         "ถ้าต้องการประกอบใหม่ ให้ดูผลที่กล่อง 15 ก่อน\n")
                continue
            found = best_image(stash, stash.meta(text_id))
            if not found:
                continue
            made.append(emit(job_id, outs, stash, text_id, *found))
        note_waiting(outs, stash, new_texts, new_images, job_id)
        all_waiting, unused = waiting_now(stash)
    result = {"ชุดที่ส่ง": made, "บทแปลที่รอรูป": all_waiting, "รูปที่ยังไม่ได้ใช้": unused,
              "บทแปลใหม่": len(new_texts), "รูปใหม่": len(new_images)}
    print(json.dumps(result, ensure_ascii=False))
    return result


NOTE_HEADS = ("# รอคู่ (ยังไม่พัง)", "# พักงาน:")


def is_note(data: bytes) -> bool:
    try:
        first = next((l for l in data.decode("utf-8-sig").splitlines() if l.strip()), "")
    except UnicodeError:
        return False
    return first.strip().startswith(NOTE_HEADS)


def image_title(meta: dict) -> str:
    """The .webp name, else the folder name 14 sent it in, else the first file (CC R4-4: not 'ข้อมูลภาพ')."""
    webp = [Path(n).stem for n, _ in meta.get("files", []) if Path(n).suffix.lower() == IMAGE_EXT]
    if webp:
        return webp[0]
    names = meta.get("names", [])
    return names[0] if names else Path(meta["files"][0][0]).stem


def label(meta: dict) -> str:
    keys = meta.get("codes", []) + [n for n in meta.get("names", []) if n not in meta.get("codes", [])]
    return ", ".join(f"`{k}`" for k in keys) or "(ไม่มี)"


def waiting_now(stash: Stash) -> tuple[list[str], list[str]]:
    """Every translation on this machine not yet sent, and every image no translation was ever sent with."""
    sent = stash.sent()
    used = {v.get("image") for v in sent.values()}
    texts = [m["files"][0][0] for i, m in stash.all(IN_TEXT) if i not in sent]
    images = [", ".join(n for n, _ in m.get("files", [])) for i, m in stash.all(IN_IMAGE) if i not in used]
    return texts, images


def note_waiting(outs: dict, stash: Stash, new_texts: list[str], new_images: list[str], job_id: str) -> None:
    """A piece that came in this job and still waits gets one note in พักงาน (not an error: it shows the wait)."""
    sent = stash.sent()
    used = {v.get("image") for v in sent.values()}
    machine = platform.node() or "?"
    for text_id in new_texts:
        if text_id in sent or not stash.noted(text_id, job_id):
            continue
        meta = stash.meta(text_id)
        name = meta["files"][0][0]
        hold(outs, f"รอรูป__{Path(name).stem}", suffix=f"__{text_id[1:7]}", text=
             f"# รอคู่ (ยังไม่พัง): บทแปลนี้ยังไม่มีรูปของข่าวเดียวกัน\n\n"
             f"- บทแปล: `{name}`\n- เก็บรออยู่ที่เครื่อง: `{machine}` (กล่อง 15.0 จำของไว้ในเครื่องที่รัน)\n"
             f"- ใช้จับคู่ได้: เลขเรื่อง {len(meta.get('traces', []))} เลข · รหัสข่าว/ชื่อ: {label(meta)}\n\n"
             "เมื่อรูปของข่าวนี้มาถึง 15.0 **บนเครื่องเดียวกัน** จะส่งชุดไป 15 เอง "
             "ถ้ารูปมีชื่อหรือรหัสข่าวไม่ตรงกับข้างบน จะจับคู่ไม่ได้ ให้แก้บรรทัด `**รหัสข่าว:**` ให้ตรงกันแล้วป้อนใหม่\n")
    for image_id in new_images:
        if image_id in used or not stash.noted(image_id, job_id):
            continue
        meta = stash.meta(image_id)
        names = ", ".join(f"`{n}`" for n, _ in meta.get("files", []))
        hold(outs, f"รอบทแปล__{image_title(meta)}", suffix=f"__{image_id[1:7]}", text=
             f"# รอคู่ (ยังไม่พัง): รูปนี้ยังไม่มีบทแปลของข่าวเดียวกัน\n\n"
             f"- รูป: {names}\n- เก็บรออยู่ที่เครื่อง: `{machine}` (กล่อง 15.0 จำของไว้ในเครื่องที่รัน)\n"
             f"- ใช้จับคู่ได้: เลขเรื่อง {len(meta.get('traces', []))} เลข · รหัสข่าว/ชื่อ: {label(meta)}\n\n"
             "เมื่อบทแปลของข่าวนี้มาถึง 15.0 **บนเครื่องเดียวกัน** จะส่งชุดไป 15 เอง (รูปเดียวใช้ได้ทุกภาษา)\n")


def main() -> int:
    job = Path.cwd()
    try:
        run(job, Stash.default(), os.environ.get("ANVIL_TRACE", ""), os.environ.get("ANVIL_JOB", ""))
        return 0
    except (PairError, OSError) as error:
        print(f"ผิดพลาด: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
