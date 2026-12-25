"""4.2 จับคู่บทแปลกับรูป — Python box (no AI) in front of 4.3 ประกอบ (โรงงาน เฝ้า 5 รูป-แปล).

History (kept short):
  27 Nov 2026: pairing by ANVIL ("AND ครบทุกชิ้น" in front of this box handed ONE job: every translation + the picture).
  30 Nov 2026: the picture is made in เฝ้า 5 · second check: the รหัสข่าว of every translation = the one in ข้อมูลภาพ.md.
  2 Dec 2026: no set unless every edition 1.1 บก.แปล chose had a translation.

15 Dec 2026 (คุณBig ทาง ข "รูปเดินไปกับใบมอบหมาย"): in Auto every box runs in its own run, so "4.1 AND ครบทุกชิ้น" could not
tell when the translators were done and the picture went with the wrong story. Now 3.1 แจกใบมอบหมาย puts the picture in
every edition's folder and each translator sends it on WITH its translation, in one folder <รหัสข่าว>/ (one piece).
4.1 is gone: this box gets one translation + its own picture per job, straight from the translator.
  - A translation is paired ONLY with the picture in its own folder (never with a picture from another folder).
  - The รหัสข่าว of the translation must be the รหัสข่าว in ข้อมูลภาพ.md beside it and the picture must be named
    <รหัสข่าว>.webp (2.5 names it so), or nothing is sent. Same rule as 3.1 and the translators (w5_desk.picture_problem).
  - The 2 Dec rule ("all chosen editions or none") is dropped by the owner: each language goes on when it is ready.
    4.3 ประกอบ still holds an edition that has no cover_alt in คำบรรยายรูป.json.

What it does: for each translation '<name>.<LANG>.md' writes one ready set
    out/ชุดพร้อม/<set>/บทแปล/<translation .md> + <set>/รูป/<.webp + ข้อมูลภาพ.md + คำบรรยายรูป.json> + <set>/จับคู่.json
Holds (out/พักงาน/<name>.md): no picture beside the translation, two different .webp beside it, no ข้อมูลภาพ.md /
คำบรรยายรูป.json, other story's picture, no translation, an empty translation, a .md without a language code, one file
name with two different contents.

Ports (names must match the box on ANVIL): in "บทแปล" · out "ชุดพร้อม", out "พักงาน". An in-port "รูป" may still be on
the box (old flow): it is not read.
Exit code: 0 done (holds included), 2 error (the box's on_fail sends the job to พักงาน).
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import sys
from pathlib import Path

IN_TEXT, IN_IMAGE = "บทแปล", "รูป"
OUT_SET, OUT_HOLD = "ชุดพร้อม", "พักงาน"
IMAGE_EXT = ".webp"
IMAGE_NOTE = "ข้อมูลภาพ.md"
ALT_FILE = "คำบรรยายรูป.json"
CODE = re.compile(r"^\*\*รหัสข่าว:\*\*\s*`?([A-Za-z0-9._-]+)", re.M)
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
NOTE_HEADS = ("# รอคู่ (ยังไม่พัง)", "# พักงาน:")
LANG_FILE = re.compile(r"\.[A-Z]{2,3}\.md$")  # X.TH.md, X.GL.md (4.3 reads the language from this code)


class PairError(Exception):
    pass


def safe(text: str, limit: int = 40) -> str:
    text = UNSAFE.sub("_", text).strip(" .") or "ชุด"
    return text[:limit].rstrip(" .")


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def is_side(p: Path) -> bool:
    """ANVIL's side files (_data.json, _data-N.json, *.values.json, _*), never a box's own file"""
    return p.name.startswith("_") or p.name.endswith(".values.json")


def real_files(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.rglob("*") if p.is_file() and not is_side(p))


def is_note(data: bytes) -> bool:
    try:
        first = next((l for l in data.decode("utf-8-sig").splitlines() if l.strip()), "")
    except UnicodeError:
        return False
    return first.strip().startswith(NOTE_HEADS)


def read_ports(job: Path) -> tuple[dict, dict]:
    path = job / "ports.json"
    try:
        ports = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise PairError(f"อ่าน ports.json ไม่ได้: {error}") from error
    if not isinstance(ports, dict):
        raise PairError("ports.json ไม่ใช่ JSON object")
    ins, outs = ports.get("inputs") or {}, ports.get("outputs") or {}
    missing = [n for n in (IN_TEXT,) if n not in ins] + [n for n in (OUT_SET, OUT_HOLD) if n not in outs]
    if missing:
        raise PairError("ชื่อพอร์ตของกล่องไม่ตรงกับสคริปต์ ขาด: " + ", ".join(missing))
    return {k: job / v for k, v in ins.items()}, {k: job / v for k, v in outs.items()}


def hold(outs: dict, name: str, text: str) -> None:
    folder = outs[OUT_HOLD]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{safe(name, 60)}.md").write_text(text, encoding="utf-8")


def code_of(data: bytes) -> str:
    m = CODE.search(data.decode("utf-8-sig", errors="replace"))
    return m.group(1) if m else ""


def is_blank(data: bytes) -> bool:
    try:
        return not data.decode("utf-8-sig").strip()
    except UnicodeError:
        return not data.strip()


def take_texts(job: Path, folder: Path, outs: dict) -> list[tuple[Path, bytes]]:
    """Translations '<name>.<LANG>.md' with their path. Other .md (ข้อมูลภาพ.md, a source article) never get a set;
    one file name with two different contents is held, not sent twice."""
    by_name: dict[str, list[tuple[Path, bytes]]] = {}
    stray = []
    for path in real_files(folder):
        rel = path.relative_to(job).as_posix()
        if path.suffix.lower() != ".md" or path.name == IMAGE_NOTE:
            print(f"ข้าม (ไม่ใช่บทแปล): {rel}")
            continue
        data = path.read_bytes()
        if is_note(data):
            print(f"ข้าม (เป็นโน้ตพักงาน ไม่ใช่บทแปล): {rel}")
            continue
        if not LANG_FILE.search(path.name):
            stray.append(rel)
            continue
        if is_blank(data):
            key = hashlib.sha256(rel.encode("utf-8")).hexdigest()[:6]
            hold(outs, f"บทแปลว่าง__{path.stem}__{key}", f"# พักงาน: บทแปลว่าง\n\nไฟล์ `{rel}` ไม่มีเนื้อหา\n")
            continue
        by_name.setdefault(path.name, []).append((path, data))
    if stray:
        hold(outs, "ไฟล์ที่ไม่ใช่บทแปล", "# พักงาน: ช่องบทแปลมีไฟล์ .md ที่ชื่อไม่ลงท้ายด้วยรหัสภาษา (เช่น `.TH.md`)\n\n"
             + "\n".join(f"- `{r}`" for r in stray) + "\n\nไฟล์เหล่านี้ไม่ได้ส่งไปประกอบ ส่วนบทแปลอื่นในงานนี้ส่งตามปกติ\n")
    texts = []
    for name, items in sorted(by_name.items()):
        contents = {hashlib.sha256(d).hexdigest(): (p, d) for p, d in items}
        if len(contents) > 1:
            paths = "\n".join(f"- `{p.relative_to(job).as_posix()}`" for p, _ in contents.values())
            hold(outs, f"บทแปลชื่อซ้ำ__{Path(name).stem[:40]}__{hashlib.sha256(name.encode('utf-8')).hexdigest()[:6]}",
                 f"# พักงาน: บทแปลชื่อ `{name}` มี {len(contents)} ฉบับที่เนื้อหาต่างกัน ไม่รู้ว่าใช้ฉบับไหน\n\n{paths}\n")
            continue
        texts.append(next(iter(contents.values())))
    return texts


def picture_beside(job: Path, text_path: Path) -> tuple[list[tuple[str, bytes]], list[str]]:
    """The picture that came WITH this translation: the files in the translation's own folder (not below, not beside
    another translation's folder). Returns (files, problems)."""
    here = [p for p in sorted(text_path.parent.iterdir()) if p.is_file() and not is_side(p)]
    distinct: dict[str, Path] = {}
    for p in here:
        if p.suffix.lower() == IMAGE_EXT:
            distinct.setdefault(hashlib.sha256(p.read_bytes()).hexdigest(), p)
    where = text_path.parent.relative_to(job).as_posix()
    if not distinct:
        return [], [f"ไม่มีรูป .webp มาพร้อมบทแปลในโฟลเดอร์ `{where}` (นักแปลต้องส่งรูปที่ได้จาก 3.1 ออกมาด้วย)"]
    if len(distinct) > 1:
        names = ", ".join(f"`{p.name}`" for p in distinct.values())
        return [], [f"โฟลเดอร์ `{where}` มี .webp ต่างกัน {len(distinct)} ไฟล์ ({names}) ไม่รู้ว่าใช้รูปไหน"]
    webp = next(iter(distinct.values()))
    files = [(webp.name, webp.read_bytes())]
    problems = []
    for name in (IMAGE_NOTE, ALT_FILE):
        found = [p for p in here if p.name == name]
        if found:
            files.append((name, found[0].read_bytes()))
        else:
            problems.append(f"ไม่มี `{name}` มาพร้อมรูปในโฟลเดอร์ `{where}`")
    return files, problems


def run(job: Path, trace: str = "", job_id: str = "") -> dict:
    ins, outs = read_ports(job)
    for folder in outs.values():
        folder.mkdir(parents=True, exist_ok=True)
    texts = take_texts(job, ins[IN_TEXT], outs)
    made: list[str] = []
    held: list[str] = []
    if not texts:
        hold(outs, "ไม่มีบทแปล", "# พักงาน: งานนี้ไม่มีบทแปล\n\n"
             f"- เลขเรื่อง: `{trace or '?'}`\n- ดูพักงานของกรุ๊ป 3 แปล ว่านักแปลพักงานไว้หรือไม่\n")
    for text_path, text_bytes in texts:
        text_name = text_path.name
        image, problems = picture_beside(job, text_path)
        story = code_of(text_bytes)
        picture = next((code_of(d) for n, d in image if n == IMAGE_NOTE), "")
        if not problems and (not story or story != picture):
            problems.append(f"รูปเป็นข่าว {picture or '(ข้อมูลภาพ.md ไม่มีรหัสข่าว)'} "
                            f"แต่บทแปลเป็นข่าว {story or '(บทแปลไม่มีรหัสข่าว)'}")
        if not problems and Path(image[0][0]).stem != story:  # CC m3: the .webp itself is named <sid>.webp by 2.5
            problems.append(f"ชื่อรูป `{image[0][0]}` ไม่ใช่ `{story}.webp` (รูปอาจเป็นของข่าวอื่น)")
        if problems:
            hold(outs, f"จับคู่ไม่ได้__{Path(text_name).stem[:40]}__{hashlib.sha256(text_bytes).hexdigest()[:6]}",
                 f"# พักงาน: จับคู่บทแปล `{text_name}` กับรูปไม่ได้ ไม่ส่งไปประกอบ\n\n"
                 + "\n".join(f"- {p}" for p in problems) + f"\n- เลขเรื่อง: `{trace or '?'}`\n")
            held.append(text_name)
            continue
        name = f"{safe(Path(text_name).stem)}__{hashlib.sha256(text_bytes).hexdigest()[:8]}"
        folder = outs[OUT_SET] / name
        (folder / IN_TEXT).mkdir(parents=True, exist_ok=True)
        (folder / IN_TEXT / text_name).write_bytes(text_bytes)
        (folder / IN_IMAGE).mkdir(parents=True, exist_ok=True)
        for file_name, data in image:
            (folder / IN_IMAGE / file_name).write_bytes(data)
        write_json(folder / "จับคู่.json", {
            "จับคู่ด้วย": "รูปที่มากับบทแปลในโฟลเดอร์เดียวกัน (รหัสข่าวตรงกัน)", "บทแปล": text_name, "รหัสข่าว": story,
            "รูป": [n for n, _ in image], "เลขเรื่อง": trace, "ส่งเมื่อ": now_iso(), "งาน": job_id,
        })
        made.append(name)
    result = {"ชุดที่ส่ง": made, "พักงาน": held, "บทแปล": len(texts)}
    print(json.dumps(result, ensure_ascii=False))
    return result


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # a cp874 console must not crash on Japanese/Arabic names
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        run(Path.cwd(), os.environ.get("ANVIL_TRACE", ""), os.environ.get("ANVIL_JOB", ""))
        return 0
    except Exception as error:  # noqa: BLE001 - any failure goes to the box's hold, never a half silent exit 1
        print(f"ผิดพลาด: {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
