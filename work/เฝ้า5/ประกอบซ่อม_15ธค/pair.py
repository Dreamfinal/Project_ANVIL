"""15.1 จับคู่บทแปลกับรูป — Python box (no AI) in front of 15.2 ทีมประกอบ (โรงงาน เฝ้า 5 แปลข่าว).

27 Nov 2026 (ทาง ก แบบสูตร 2): pairing is done by ANVIL, not by this box.
  - เฝ้า 4: an AND (pair) waits for the article and the image of the same story, then sends them as one piece.
  - เฝ้า 5: "AND ครบทุกชิ้น" in front of this box waits until every translator of the run is done, then hands
    this box ONE job: every translation of the story in port "บทแปล" and the piece from เฝ้า 4 in port "รูป".
So everything in this job is the same news. No stash, no file-name matching.

30 Nov 2026 (owner: the picture is made in เฝ้า 5 now, "ข้อควรระวังคือ มันจะต้องจับคู่ได้ถูกข่าว ไม่ใช่ว่า ข่าวA แต่ไปกับคู่กับ
รูปของข่าวB"): port "รูป" gets the folder of 2.6 คำบรรยายรูป (the .webp, ข้อมูลภาพ.md, คำบรรยายรูป.json), no pack from
เฝ้า 4. คำบรรยายรูป.json goes into every set with the picture (3.3 ประกอบ takes its edition's cover_alt). A second
check on top of ANVIL's: the รหัสข่าว of every translation must be the รหัสข่าว in ข้อมูลภาพ.md, or nothing is sent.

What it does: one image (.webp) serves every language. For each translation it writes one ready set
    out/ชุดพร้อม/<set>/บทแปล/<translation .md> + <set>/รูป/<.webp + ข้อมูลภาพ.md> + <set>/จับคู่.json
Holds (out/พักงาน/<name>.md): no .webp, more than one different .webp, no translation, an empty translation.

2 Dec 2026 (owner: "แก้ทั้งสองข้อ", after "AND ครบทุกชิ้น" let a story go with what had come): the job goes to
3.3 only with a translation for every edition 1.1 บก.แปล chose. Those are the editions in คำบรรยายรูป.json (2.6 writes
a cover_alt for each of them, or does not pass). One missing (its translator parked it, or is not done yet), or no
คำบรรยายรูป.json: no set at all, the job is held saying which editions are missing. The news never goes to the web
in some languages and not others, and a late translation never comes to a set without its picture.

Ports (names must match the box on ANVIL): in "บทแปล", in "รูป" · out "ชุดพร้อม", out "พักงาน".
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
LANG_FILE = re.compile(r"\.[A-Z]{2,3}\.md$")  # X.TH.md, X.GL.md (15.2 reads the language from this code)


class PairError(Exception):
    pass


def safe(text: str, limit: int = 40) -> str:
    text = UNSAFE.sub("_", text).strip(" .") or "ชุด"
    return text[:limit].rstrip(" .")


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def real_files(folder: Path) -> list[Path]:
    """Files a box sent: not ANVIL's side files (_data.json, _data-N.json, *.values.json, _*)."""
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.rglob("*")
                  if p.is_file() and not p.name.startswith("_") and not p.name.endswith(".values.json"))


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
    missing = [n for n in (IN_TEXT, IN_IMAGE) if n not in ins] + [n for n in (OUT_SET, OUT_HOLD) if n not in outs]
    if missing:
        raise PairError("ชื่อพอร์ตของกล่องไม่ตรงกับสคริปต์ ขาด: " + ", ".join(missing))
    return {k: job / v for k, v in ins.items()}, {k: job / v for k, v in outs.items()}


def hold(outs: dict, name: str, text: str) -> None:
    folder = outs[OUT_HOLD]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{safe(name, 60)}.md").write_text(text, encoding="utf-8")


def find_image(job: Path, folder: Path) -> tuple[list[tuple[str, bytes]], list[str]]:
    """The image set from port รูป: the .webp and its ข้อมูลภาพ.md (same folder).
    Returns (files, problems). The article that came with the image from เฝ้า 4 is ignored here."""
    webps = [p for p in real_files(folder) if p.suffix.lower() == IMAGE_EXT]
    distinct: dict[str, Path] = {}
    for p in webps:
        distinct.setdefault(hashlib.sha256(p.read_bytes()).hexdigest(), p)
    if not distinct:
        return [], ["ช่องรูปไม่มีไฟล์ .webp"]
    if len(distinct) > 1:
        names = ", ".join(f"`{p.relative_to(job).as_posix()}`" for p in distinct.values())
        return [], [f"ช่องรูปมี .webp ต่างกัน {len(distinct)} ไฟล์ ({names}) ไม่รู้ว่าใช้รูปไหน"]
    webp = next(iter(distinct.values()))
    files = [(webp.name, webp.read_bytes())]
    note = webp.parent / IMAGE_NOTE
    if not note.is_file():  # CC #2: the note may sit in another subfolder of the package
        notes = [p for p in real_files(folder) if p.name == IMAGE_NOTE]
        note = notes[0] if len(notes) == 1 else None
    if note is not None:
        files.append((note.name, note.read_bytes()))
    alts = [p for p in real_files(folder) if p.name == ALT_FILE]
    if len(alts) == 1:
        files.append((ALT_FILE, alts[0].read_bytes()))
    return files, []


def code_of(data: bytes) -> str:
    m = CODE.search(data.decode("utf-8-sig", errors="replace"))
    return m.group(1) if m else ""


def editions_missing(image: list[tuple[str, bytes]], texts: list[tuple[str, bytes]]) -> tuple[list[str], str]:
    """The editions 1.1 บก.แปล chose that have no translation here: ([codes], why) · ([], "") when every one is here.
    The chosen ones are the keys of cover_alt in คำบรรยายรูป.json; a translation's edition is its file's code (X.TH.md)."""
    raw = next((d for n, d in image if n == ALT_FILE), None)
    if raw is None:
        return [], f"- รูปไม่มี `{ALT_FILE}` จาก 2.6 คำบรรยายรูป จึงไม่รู้ว่า บก.แปล เลือกภาษาอะไรไว้"
    try:
        alts = json.loads(raw.decode("utf-8-sig")).get("cover_alt")
    except (ValueError, AttributeError):
        alts = None
    if not isinstance(alts, dict) or not alts:
        return [], f"- `{ALT_FILE}` ไม่มีรายการ cover_alt ของฉบับที่เลือก จึงไม่รู้ว่าต้องมีภาษาอะไร"
    got = {m.group(0)[1:-3].lower() for n, _ in texts for m in [LANG_FILE.search(n)] if m}
    missing = sorted(str(k).lower() for k in alts if str(k).lower() not in got)
    if not missing:
        return [], ""
    return missing, ("- บก.แปล เลือก: " + ", ".join(f"`{str(k).upper()}`" for k in alts)
                     + "\n- ยังขาด: " + ", ".join(f"`{k.upper()}`" for k in missing))


def is_blank(data: bytes) -> bool:
    try:
        return not data.decode("utf-8-sig").strip()
    except UnicodeError:
        return not data.strip()


def take_texts(job: Path, folder: Path, outs: dict) -> list[tuple[str, bytes]]:
    """Translations: '<name>.<LANG>.md'. Other .md (ข้อมูลภาพ.md, a Brief, the source article) never get a set (CC #1);
    one file name with two different contents is held, not sent twice (CC #3)."""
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
        texts.append((name, next(iter(contents.values()))[1]))
    return texts


def run(job: Path, trace: str = "", job_id: str = "") -> dict:
    ins, outs = read_ports(job)
    for folder in outs.values():
        folder.mkdir(parents=True, exist_ok=True)
    texts = take_texts(job, ins[IN_TEXT], outs)
    image, problems = find_image(job, ins[IN_IMAGE])
    made: list[str] = []
    missing: list[str] = []
    names = ", ".join(f"`{n}`" for n, _ in texts) or "(ไม่มี)"
    if problems:
        hold(outs, "ไม่มีรูปที่ใช้ได้", "# พักงาน: จับคู่ไม่ได้เพราะรูป\n\n" + "\n".join(f"- {p}" for p in problems)
             + f"\n- บทแปลในงานนี้: {names}\n- เลขเรื่อง: `{trace or '?'}`\n")
    elif not texts:
        hold(outs, "ไม่มีบทแปล", "# พักงาน: งานนี้มีรูปแต่ไม่มีบทแปล\n\n"
             f"- รูป: {', '.join(f'`{n}`' for n, _ in image)}\n- เลขเรื่อง: `{trace or '?'}`\n"
             "- ดูพักงานของกลุ่ม 11 แปล ว่าบก.แปลหรือนักแปลพักงานไว้หรือไม่\n")
    else:
        picture = next((code_of(d) for n, d in image if n == IMAGE_NOTE), "")
        wrong = [f"`{n}` เป็นข่าว {code_of(d) or '(ไม่มีรหัสข่าว)'}" for n, d in texts if not picture or code_of(d) != picture]
        missing, why = editions_missing(image, texts)
        if why and not wrong:
            hold(outs, f"บทแปลยังไม่ครบ__{picture or 'ไม่มีรหัส'}",
                 "# พักงาน: บทแปลยังไม่ครบทุกภาษาที่ บก.แปล เลือก ไม่ส่งไปประกอบสักภาษา\n\n" + why
                 + f"\n- บทแปลที่มี: {names}\n- เลขเรื่อง: `{trace or '?'}`\n"
                 "- ดูพักงานของกรุ๊ป 3 แปล ว่านักแปลภาษาที่ขาดพักงานไว้หรือไม่ ข่าวนี้จะไม่ขึ้นเว็บจนกว่าจะครบ\n")
            texts = []
        if wrong:
            hold(outs, f"รูปกับบทแปลคนละข่าว__{picture or 'ไม่มีรหัส'}",
                 "# พักงาน: รูปกับบทแปลไม่ใช่ข่าวเดียวกัน ไม่ส่งไปประกอบ\n\n"
                 f"- รูป: ข่าว {picture or '(ข้อมูลภาพ.md ไม่มีรหัสข่าว)'}\n" + "\n".join(f"- {w}" for w in wrong)
                 + f"\n- เลขเรื่อง: `{trace or '?'}`\n")
            texts = []
        for text_name, text_bytes in texts:
            name = f"{safe(Path(text_name).stem)}__{hashlib.sha256(text_bytes).hexdigest()[:8]}"
            folder = outs[OUT_SET] / name
            (folder / IN_TEXT).mkdir(parents=True, exist_ok=True)
            (folder / IN_TEXT / text_name).write_bytes(text_bytes)
            (folder / IN_IMAGE).mkdir(parents=True, exist_ok=True)
            for file_name, data in image:
                (folder / IN_IMAGE / file_name).write_bytes(data)
            write_json(folder / "จับคู่.json", {
                "จับคู่ด้วย": "งานเดียวกันจาก AND ครบทุกชิ้น", "บทแปล": text_name,
                "รูป": [n for n, _ in image], "เลขเรื่อง": trace, "ส่งเมื่อ": now_iso(), "งาน": job_id,
                "ข้อมูลภาพ": "มี" if any(n == IMAGE_NOTE for n, _ in image) else "ไม่มี",
            })
            made.append(name)
    result = {"ชุดที่ส่ง": made, "บทแปล": len(texts), "รูป": [n for n, _ in image], "ปัญหา": problems,
              "ขาดภาษา": [k.upper() for k in missing]}
    print(json.dumps(result, ensure_ascii=False))
    return result


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # CC #4: a cp874 console must not crash on Japanese/Arabic names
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
