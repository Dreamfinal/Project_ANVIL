"""ANVIL post-check for 05 ตั้งประเด็น: check every work order 05 actually sent, then build ONE packing order
(pack-order.json + source news + the orders) on port ข่าวต้นทาง for 02-10.

Rules (shared by 05 → 07 → 02-10):
- every order has 4 lines: รหัสชุดข่าว / ฉบับ / รหัสใบงาน / รหัสนักเจาะ
- one story and one revision per job; รหัสชุดข่าว and รหัสใบงาน use English letters, digits, . _ -
- รหัสใบงาน = <รหัสชุดข่าว>-<เลขนักเจาะ 2 หลัก>; one order per researcher port per story

News code (owner คุณBig, 20 Nov 2026, format 4 = ประเทศ-หมวด-ปี-ลำดับ; 05 sets ประเทศ-ปี-ลำดับ, 09 adds หมวด):
- R001: the agent writes only the country, e.g. รหัสชุดข่าว: TH (TH-2026 / TH-2026-005 are read as TH too).
  This check gives the year (Asia/Bangkok) and the next number from the Note "ทะเบียนรหัสข่าว"
  (code_rw on box 05: last number per year), e.g. TH-2026-001, writes it into every order and the
  source files, and records it in the Note. The box must run one job at a time (concurrency 1).
- R002…: the agent copies the full code it got before (TH-2026-001); it must already be in the register.
Called by ANVIL as: python check.py after <job folder>  → writes _check_result.json
"""
import datetime
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

STORY = r"[A-Za-z0-9][A-Za-z0-9._-]{1,50}"  # 02-10 takes up to 64
REV = r"R\d{3,}"
SLIP = "_prepared_news_slip"
REGISTER = "ทะเบียนรหัสข่าว"
CODE = re.compile(r"^(?P<cc>[A-Z]{2})(?:-(?P<yy>\d{4})(?:-(?P<nn>\d{3,}))?)?$")
# a year line: "2026 = 041", "- 2026: 41", "ปี 2026 = 50 (เริ่มปีนี้)" … (CC #1/#2: any line that starts like one must read)
YEAR_START = re.compile(r"(?m)^[ \t]*(?:[-*][ \t]*)?(?:ปี[ \t]*)?(\d{4})[ \t]*[=:：].*$")
YEAR_LINE = re.compile(r"^[ \t]*(?:[-*][ \t]*)?(?:ปี[ \t]*)?(\d{4})[ \t]*[=:：][ \t]*(\d{1,6})[ \t]*(?:[(#].*)?$")
# issued codes = list lines "- TH-2026-001 · …" only (CC R2 note: a code quoted inside an idea text is not issued)
ISSUED = re.compile(r"(?m)^[ \t]*[-*][ \t]*([A-Z]{2})-(\d{4})-(\d{3,})(?![0-9])")
REGISTER_HEAD = ("# ทะเบียนรหัสข่าว\n"
                 "ตัวตรวจหลังงานของ 05 ตั้งประเด็นเขียนเอง: บรรทัด `ปี = เลขล่าสุด` และรายการรหัสที่ออกแล้ว "
                 "แก้มือได้เฉพาะตั้งเลขเริ่มของปี · ห้ามเขียนหมายเหตุที่ขึ้นต้นบรรทัดด้วยปี (เช่น `2026: …`) "
                 "เพราะจะถูกอ่านเป็นบรรทัดเลขและทำให้ 05 หยุด\n")


class Stop(Exception):
    """A fault of the box set-up, not of the agent's work: trying again would fail the same way."""


def bangkok_year():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)).year


def register(root):
    """(path, text) of the editable Note ทะเบียนรหัสข่าว, from ports.json the worker wrote."""
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    info = (ports.get("notes") or {}).get(REGISTER)
    if not info or not info.get("editable"):
        raise Stop(f"กล่อง 05 ยังไม่มี Note \"{REGISTER}\" แบบแก้ได้ (code_rw) จึงออกเลขรหัสชุดข่าวไม่ได้")
    path = root / info["file"]
    return path, path.read_text(encoding="utf-8-sig") if path.exists() else ""


def read_register(text):
    """({year: last number}, {issued codes}). The last number of a year is the larger of its year line and the
    highest code of that year already issued (CC #2: lowering the line by hand never gives a number twice)."""
    last = {}
    for m in YEAR_START.finditer(text):
        line = YEAR_LINE.match(m[0])
        if not line:
            raise Stop(f"Note {REGISTER}: อ่านบรรทัดปี \"{m[0].strip()}\" ไม่ออก ให้เขียนแบบ `{m[1]} = 041` "
                       "(เลขล่าสุดที่ออกไปแล้ว) แล้วรันใหม่")
        last[int(line[1])] = max(last.get(int(line[1]), 0), int(line[2]))
    issued = set()
    for cc, yy, nn in ISSUED.findall(text):
        issued.add(f"{cc}-{yy}-{nn}")
        last[int(yy)] = max(last.get(int(yy), 0), int(nn))
    return last, issued


def numbered(root, story, revision, idea):
    """The full code for this story: a new number for R001, the given code for a resend."""
    m = CODE.match(story)
    resend = int(revision[1:]) != 1
    if not m:
        if resend:  # CC #3: a story sent before format 4 keeps its old code
            return story, None, None
        raise ValueError(f"รหัสชุดข่าว {story} ต้องเป็นรหัสประเทศ 2 ตัวพิมพ์ใหญ่ เช่น TH, JP, US หรือ GL (ข่าวระดับโลก) "
                         "ส่วนปีและเลขลำดับตัวตรวจใส่ให้เอง")
    path, text = register(root)
    last, issued = read_register(text)
    if resend:
        if not (m["yy"] and m["nn"]):
            raise ValueError(f"ฉบับ {revision} คือส่งข่าวเดิมใหม่ ให้ใช้รหัสชุดข่าวเต็มของฉบับก่อน เช่น {m['cc']}-2026-001")
        if story not in issued:  # CC #3: the exact code, not just a number below the year's last one
            raise ValueError(f"รหัสชุดข่าว {story} ไม่มีในทะเบียนรหัสข่าว ({revision} ต้องใช้รหัสเต็มที่ออกไปแล้วตรงตัว)")
        return story, path, None
    year = bangkok_year()
    number = last.get(year, 0) + 1
    new = f"{m['cc']}-{year}-{number:03d}"
    line = f"{year} = {number:03d}"
    lines = text.split("\n")
    at = [i for i, l in enumerate(lines) if (y := YEAR_LINE.match(l)) and int(y[1]) == year]
    if at:  # one canonical line where the first one was; other lines of the same year go
        lines[at[0]] = line
        lines = [l for i, l in enumerate(lines) if i not in at[1:]]
        body = "\n".join(lines)
    else:
        body = (text.rstrip("\n") + "\n" if text.strip() else REGISTER_HEAD) + line + "\n"
    if "## รายการ" not in body:
        body = body.rstrip("\n") + "\n\n## รายการ\n"
    body = body.rstrip("\n") + f"\n- {new} · {revision} · {idea}\n"
    again, codes = read_register(body)  # CC #1: what we write must read back as this number
    if again.get(year) != number or new not in codes or new in issued:
        raise Stop(f"Note {REGISTER}: เขียนเลข {new} แล้วอ่านกลับไม่ตรง ให้ตรวจ Note ก่อนรันใหม่")
    return new, path, body



def reserve_revision(root, story, revision, originals):
    """Reserve a revision in the same editable Note used for first issues."""
    path, text = register(root)
    sizes_and_hashes = sorted((p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()) for p in originals)
    fingerprint = sizes_and_hashes[0][1] if len(originals) == 1 else hashlib.sha256(
        json.dumps(sizes_and_hashes, separators=(",", ":")).encode("ascii")
    ).hexdigest()
    pattern = re.compile(r"(?m)^[-*]\s+" + re.escape(story) + r"\s*·\s*(R\d{3,})\b([^\n]*)")
    entries = [(r, tail) for r, tail in pattern.findall(text)]
    taken = [tail for r, tail in entries if r == revision]
    if taken and all(("sha256=" + fingerprint) in tail for tail in taken):
        return path, None
    highest = max((int(r[1:]) for r, _ in entries), default=1)
    if taken or int(revision[1:]) <= highest:
        raise ValueError(f"{story} {revision} มีประวัติรุ่นนี้แล้ว หรือทะเบียนมีรุ่นใหม่กว่า "
                         f"หากเป็นใบสั่งแก้จากแฟ้มคนละฉบับให้ใช้ R{highest+1:03d} ในข้อมูลระบุฉบับทุกใบ")
    return path, text.rstrip() + f"\n- {story} · {revision} · sha256={fingerprint}\n"

def clean(text):
    return text.replace("**", "").replace("`", "").replace("﻿", "")


def value(text, label):
    m = re.search(r"(?im)^\s*(?:[-*#>]+\s*)?(?:\|\s*)?" + label + r"\s*[:：|]\s*([^\s|]+)", clean(text))
    if not m:
        raise ValueError(f"ใบสั่งต้องมีบรรทัด {label}: แยกบรรทัดของตัวเอง")
    return m[1]


def build(root):
    job = json.loads((root / "_check_job.json").read_text(encoding="utf-8-sig"))
    staging = root / SLIP
    if staging.exists():
        shutil.rmtree(staging)  # left by an earlier failed check of this job
    orders = []
    for port, paths in job["outputs"].items():
        lane = re.match(r"^(\d{2})[- ·]", port)
        if not lane:
            continue
        mine = [p for p in paths if not Path(p).name.startswith("_")]
        if len(mine) > 1:
            raise ValueError(f"พอร์ต {port} มี {len(mine)} ไฟล์ ให้รวมเป็นใบสั่งงานเดียวต่อนักเจาะต่อข่าว")
        for name in mine:
            file = root / name
            if file.suffix.lower() != ".md":
                raise ValueError(f"ใบสั่งที่ {port} ต้องเป็นไฟล์ .md")
            body = file.read_text(encoding="utf-8-sig")
            story, rev = value(body, "รหัสชุดข่าว"), value(body, "ฉบับ").upper()
            task = value(body, "รหัสใบงาน")
            m = re.search(r"(?im)^\s*(?:[-*#>]+\s*)?(?:\|\s*)?รหัสนักเจาะ\s*[:：|]\s*(?:นักเจาะ\s*)?(\d{1,2})(?!\d)", clean(body))
            if not m:
                raise ValueError("ใบสั่งต้องมีบรรทัด รหัสนักเจาะ: เลข 2 หลัก")
            reporter = m[1].zfill(2)
            if not re.fullmatch(STORY, story):
                raise ValueError(f"รหัสชุดข่าว {story} ต้องเป็นอังกฤษ ตัวเลข . _ - เท่านั้น เช่น TH (ฉบับแรก) หรือ TH-2026-001 (ส่งใหม่)")
            if not re.fullmatch(REV, rev):
                raise ValueError(f"ฉบับ {rev} ต้องเป็น R001 หรือฉบับถัดไป")
            if reporter != lane[1]:
                raise ValueError(f"{task} ระบุรหัสนักเจาะ {reporter} แต่ส่งทางพอร์ต {port}")
            if task != f"{story}-{lane[1]}":
                raise ValueError(f"รหัสใบงานต้องเป็น {story}-{lane[1]} (ได้ {task})")
            orders.append((story, rev, task, lane[1], file))
    source = root / job["ports_out"]["ข่าวต้นทาง"]
    if not orders:
        if job["outputs"].get("พักงาน"):
            if source.exists() and any(source.iterdir()):
                park = root / job["ports_out"]["พักงาน"] / "ข่าวต้นทางที่พัก"
                park.mkdir(exist_ok=True)
                for path in sorted(source.iterdir()):
                    shutil.move(str(path), park / path.name)
            return "พักงานตามกติกา 05"
        raise ValueError("ไม่มีใบงานที่ส่งจริง ถ้าไม่มีงานให้ส่ง ให้เขียนเหตุผลทางพักงาน")
    stories = {(s, r) for s, r, *_ in orders}
    if len(stories) != 1:
        raise ValueError("ใบสั่งทุกใบในงานนี้ต้องเป็นข่าวเดียวกันและฉบับเดียวกัน")
    story, revision = stories.pop()
    originals = [root / name for name in job["inputs"] if not Path(name).name.startswith("_data")]
    if not originals:
        raise ValueError("ไม่มีไฟล์ต้นทางของ 05")
    # The agent writes the country only; the number comes from the register Note (one job at a time on box 05),
    # so two news items never share a code. Written into every order and the source files, on the ID lines only.
    idea = ""
    m = re.search(r"(?im)^\s*(?:[-*#>]+\s*)?ไอเดียข่าว\s*[:：]\s*(.+)$", clean(orders[0][4].read_text(encoding="utf-8-sig")))
    if m:
        idea = re.sub(r"\s+", " ", m[1]).strip()[:80]
    new, note_path, note_body = numbered(root, story, revision, idea)
    if revision != "R001":
        note_path, note_body = reserve_revision(root, new, revision, originals)
    if new != story:
        code = re.compile(r"(?<![A-Za-z0-9._-])" + re.escape(story) + r"(?![A-Za-z0-9._])")
        id_line = re.compile(r"(?im)^(\s*(?:[-*#>]+\s*)?(?:\|\s*)?(?:\*\*)?(?:รหัสชุดข่าว|รหัสใบงาน)\b.*)$")
        files = [f for *_, f in orders] + ([f for f in source.rglob("*") if f.is_file() and f.suffix.lower() in (".md", ".txt")]
                                           if source.exists() else [])
        for f in files:
            text = f.read_text(encoding="utf-8-sig")
            # only on the ID lines: the same letters elsewhere ("TH" in a sentence) are news text, not the code
            f.write_text(id_line.sub(lambda m: code.sub(new, m[1]), text), encoding="utf-8")
        # lines this job's agent added to other editable Notes (e.g. รายการแพ็ก: "TH-04 · …") get the full code too
        ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
        for name, info in (ports.get("notes") or {}).items():
            if name == REGISTER or not info.get("editable"):
                continue
            p = root / info["file"]
            if p.exists():
                text = p.read_text(encoding="utf-8-sig")
                # bullet, numbered or table row (CC note): "- TH-04 ·", "1. TH-04 ·", "| TH-04 |"
                fixed = re.sub(r"(?m)^([ \t]*(?:(?:[-*]|\d+[.)]|\|)[ \t]*)?)" + re.escape(story) + r"(?=-\d{2}(?!\d))",
                               lambda m: m[1] + new, text)
                if fixed != text:
                    p.write_text(fixed, encoding="utf-8")
        orders = [(new, r, new + task[len(story):], lane, f) for _, r, task, lane, f in orders]
        story = new
    if note_body is not None:
        note_path.write_text(note_body, encoding="utf-8")
    pairs = sorted([task, lane] for _, _, task, lane, _ in orders)
    staging.mkdir()
    for name in sorted(source.iterdir()) if source.exists() else []:
        dest = staging / "ต้นทางพร้อมรายการมอบหมาย" / name.name
        dest.parent.mkdir(exist_ok=True)
        (shutil.copytree if name.is_dir() else shutil.copyfile)(name, dest)
    for file in originals:
        dest = staging / "ข่าวต้นทาง" / file.relative_to(root / "in")
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(file, dest)
    for _, _, task, lane, file in orders:
        dest = staging / "ใบงานที่ส่งจริง" / lane / file.name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(file, dest)
    manifest = {"format": "anvil-news-order/1", "story": story, "revision": revision, "assignments": pairs}
    (staging / "pack-order.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    if source.exists():
        shutil.rmtree(source)
    source.mkdir(parents=True)
    staging.rename(source / "ใบสั่งแพ็ก")
    return f"{story} {revision} ใบงาน {len(pairs)} ใบ"


if __name__ == "__main__":
    base = Path(sys.argv[2])
    try:
        result = {"note": build(base)}
    except Stop as exc:
        result = {"error": str(exc), "retry": False}
    except (OSError, ValueError, KeyError) as exc:
        result = {"error": str(exc), "retry": True}
    (base / "_check_result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
