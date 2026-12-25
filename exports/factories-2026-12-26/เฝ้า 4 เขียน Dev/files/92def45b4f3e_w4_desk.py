"""กติกาของกลุ่ม 1 "เขียนและตรวจต้นฉบับ" ของเฝ้า 4 (AI คิดอย่างเดียว · คุณTop 29 พ.ย. 2569 "ทำเลย")

ไฟล์เดียวใช้กับ 5 กล่อง รหัสกล่องบอกว่ากล่องไหนทำอะไร (BOXES):
- 1.1 บก.วางโครง    แพ็กหลักฐานจากเฝ้า 3 → แผนข่าว + หลักฐานทุกไฟล์ (คัดลอกทุกไบต์) · กล่องอื่นที่ชื่อมี "วางโครง" ก็ใช้ส่วนนี้ (NAMES)
- 1.2 นักเขียนข่าวไทย  แผน + หลักฐาน → <รหัส>.md (หัวไฟล์และบรรทัดรหัสข่าวเขียนโดยกติกา) + หลักฐาน/
- 1.3 บก.ภาษา        ร่าง หรือฉบับที่กรรมการส่งกลับ → ฉบับเกลา + ข้อมูลประกอบ + หลักฐาน/ + ใบคะแนนและฉบับที่ตัดสินของรอบก่อน
- 1.4 กรรมการข่าว    ฉบับเกลา → AI ให้ระดับ 0–5 ทีละเกณฑ์ (A1–A6 B1–B9) และบอก Gatekeeper ที่เข้าเงื่อนไข
                      กติกาคิดคะแนนตามสูตรในคู่มือ (ROUND แบบ Excel · MIN(Raw Total, เพดาน)) แล้วเลือกทาง
- 3.5 กรรมการข่าว · ฉบับสูตร2   เหมือน 1.4 แต่รับแฟ้มของนักเขียนสูตร2 (packet.json) ส่งกลับไปนักเกลาสูตร2

จำนวนครั้งที่กรรมการตัดสินต่อข่าวคือ ROUNDS · คุณTop 1 ธ.ค. 2569 "ให้ลดเหลือ 1 รอบพอ" → ตัดสินครั้งเดียว ถึง 60 ผ่าน ไม่ถึงพักงาน
(ทางวนข้างล่างยังอยู่ ใช้เมื่อ ROUNDS มากกว่า 1) · เดิมวนครบ 3 รอบเสมอ (คุณTop 30 พ.ย. 2569: "ไม่ว่ามันจะได้กี่คะแนนก็ตาม กรรมการจะส่งกลับ พร้อมเหตุผลว่าจะต้องทำยังไง
ให้นักเขียน เขียนแล้วได้คะแนนเพิ่มขึ้น วนจนครบ 3 รอบ ถ้าวนครบ กรรมการจะเอาอันที่ได้คะแนนสูงสุดอะ ปล่อยงานออกไป (แต่ถ้าต่ำกว่า 60
ก็จะใส่ถังพัง)" · ใช้ทั้งสองทาง 1.4 และ 3.5):
  ก่อนรอบสุดท้าย → ตกQC (ท่อวนกลับไปเกลา) ทุกคะแนน พร้อมใบคะแนนที่มีหัวข้อ "ทางเพิ่มคะแนนรอบหน้า"
  รอบสุดท้าย (ครั้งที่ ROUNDS) → เลือกฉบับคะแนนสูงสุดในทุกรอบที่ตัดสิน (เท่ากัน = รอบหลัง) · ≥ 60 ผ่าน · ต่ำกว่า 60 พักงาน พร้อมคะแนนทุกรอบ
  ฉบับที่ตัดสินแต่ละรอบติดไปกับงาน: ทางเขียนไทยเป็นไฟล์ _ฉบับรอบN-<รหัส>.md ข้างใบคะแนน _ผลประเมิน-รอบN-<รหัส>.md
  (ขึ้นต้นด้วย _ กล่องรวมแพ็กจึงไม่ส่งต่อไปเฝ้า 5) · ทางสูตร2 อยู่ในบันทึก 6.4 ของแฟ้ม (rows[0].release)
  งานที่ถูกพักกลางทางหลังตัดสินไปแล้ว (เกลาหรือตรวจตัวเลขพักงาน กล่องพังจนหมดสิทธิ์ลองใหม่ กรรมการให้คะแนนไม่ได้):
  ทางพักงานของกล่องเหล่านั้นเข้ากล่อง "คัดฉบับดีสุดก่อนพัก" (คัดฉบับดีสุด.py ใช้ best_take / take_files ของไฟล์นี้)
  ซึ่งปล่อยฉบับคะแนนสูงสุดที่ถึง 60 ไปทางผ่าน ไม่ถึงก็พักงาน
"""
import datetime
import difflib
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

BOXES = {"b_y3ejkg0e4": "plan", "b_1fvi330e4": "write", "b_0czvf90e4": "polish", "b_q4ump70e4": "judge",
         "b_w4judge2": "judge"}
# กล่องที่ไม่อยู่ใน BOXES: รู้จักจากชื่อกล่อง (แบบกติกานักเจาะเฝ้า 3 · คุณBig 8 ธ.ค. 2569 "เปลี่ยนเป็นชื่อกล่องแทน")
# ลบแล้วสร้างกล่องวางโครงใหม่ ไม่ต้องตามเติมรหัส · ชื่อกล่องต้องมีคำในรายการนี้ (คำเดียว ไม่งั้นหยุดงาน)
NAMES = {"วางโครง": "plan"}
ROUNDS = 1        # การตัดสินของกรรมการต่อหนึ่งข่าว (คุณTop 1 ธ.ค. 2569 ลดจาก 3): ครั้งที่ ROUNDS ปล่อยฉบับดีสุดที่ถึง 60
#                   ไม่ถึงพักงาน · ก่อนครั้งนั้นส่งกลับไปเกลาทุกคะแนน · ข่าวที่ถูกส่งกลับไปก่อนลดรอบ มาถึงอีกครั้งก็เป็นครั้งสุดท้าย
#                   คำบอกงานนักเกลาในไฟล์อื่น (intern_desk_w4.py · nu_desk.py · ไฟล์ของคุณBig) ยังเขียนว่า 3 รอบ:
#                   ใช้แค่กับข่าวที่ถูกส่งกลับไปก่อนลดรอบ จึงไม่ได้แก้
PASS_SCORE = Decimal(60)
SHEET_NAME = re.compile(r"_ผลประเมิน-รอบ(\d+)-(.+)\.md")
TAKE_NAME = re.compile(r"_ฉบับรอบ(\d+)-(.+)\.md")  # the article as judged in that round (เขียนไทย)
MONTHS = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน",
          "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]
SHORT = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
# Work sheets of English pages carry the page's own date ("Saturday November 28, 2026 10:25"): 3 of 10 on 29 Nov,
# which left the article's date: empty
ENGLISH = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]
CRITERIA = [("A1", "Added Value & Verification", 10), ("A2", "Evidence Sufficiency & Traceability", 12),
            ("A3", "Source Independence, Fairness & Conflict", 8), ("A4", "Quantitative & Causal Discipline", 10),
            ("A5", "Why / How / Mechanism", 10), ("A6", "Significance & Public Value", 10),
            ("B1", "Headline, Lead & Reader Pull", 6), ("B2", "Clarity & Complexity Handling", 6),
            ("B3", "Precision, Attribution & Tone", 5), ("B4", "Concision", 4),
            ("B5", "Flow, Scope & Thesis Coherence", 6), ("B6", "Rhythm & Readability", 3),
            ("B7", "Concrete Detail & Human Consequence", 4), ("B8", "Genre-Fit Structure & Timing", 4),
            ("B9", "Appropriate Closure", 2)]
GATES = {"G2": 59, "G3": 69, "G5": 69, "G6": 79, "G7": 69}  # AI บอกว่าเข้าเงื่อนไขไหม · G1 G4 กติกาคิดจากคะแนน
GATE_TEXT = {"G1": "A2 ต่ำกว่า 6/12", "G2": "factual error ที่กระทบแก่นเรื่อง", "G3": "Thesis เกิน Evidence หรือฐานเทียบไม่ได้",
             "G4": "A1 ต่ำกว่า 4/10", "G5": "กล่าวหาโดยไม่มี right of reply", "G6": "Forecast/ข้อกล่าวหากลายเป็น Fact",
             "G7": "ปกปิดผลประโยชน์ หรือ Forecast เสี่ยงสูงไม่มีสมมติฐาน"}
GRADES = [(90, "Exceptional"), (80, "Strong"), (70, "Publishable"), (60, "Weak"), (50, "Poor"), (0, "Rewrite")]
EVIDENCE_ORDER = ("แผนข่าว-", "ใบงาน-", "ผลคัดหลักฐาน-", "ผลตรวจตัวเลข-", "ผลเจาะ-", "ryt9-")


class Refuse(Exception):
    """The AI's answer cannot be used: it answers again, told why (retry)."""


class Stop(Exception):
    """The job itself cannot go on (wrong inputs): no retry."""


# ---------------------------------------------------------------- reading the job
def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def folder_note(job: Path, p: str, rel: str) -> bool:
    """ANVIL's own folder note: _data-*.json at the top of a port, or one copied deeper ({"folder": ...} only)."""
    if not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return False
    if "/" not in rel:
        return True
    try:
        d = read_json(job / p)
    except ValueError:
        return False
    return isinstance(d, dict) and set(d) == {"folder"}


class Job:
    def __init__(self, job: Path):
        self.dir = job
        self.info = read_json(job / "_form_job.json")
        self.role = BOXES.get(self.info.get("box_id"))
        if not self.role:
            label = str(self.info.get("box_label") or "")
            roles = {r for word, r in NAMES.items() if word in label}
            if len(roles) == 1:
                self.role = roles.pop()
        if not self.role:
            raise Stop(f"กติกานี้ใช้กับกล่องของกลุ่มเขียนเฝ้า 4 เท่านั้น: รหัสกล่องไม่อยู่ในรายการ และชื่อกล่องต้องมีคำว่า "
                       f"{' หรือ '.join(NAMES)} (ได้ {self.info.get('box_id')} · {self.info.get('box_label')!r})")
        self.folder = None
        self.files = []  # (port dir, rel, path)
        for p in self.info["inputs"]:
            if p.endswith(".values.json"):
                continue
            parts = Path(p).parts
            port, rel = parts[1], "/".join(parts[2:])
            if folder_note(job, p, rel):
                if "/" not in rel:
                    try:
                        self.folder = self.folder or read_json(job / p).get("folder")
                    except (ValueError, AttributeError):
                        pass
                continue
            self.files.append((port, rel, p))
        if not self.files:
            raise Stop("ไม่มีไฟล์ขาเข้า")

    def text(self, p: str) -> str:
        return (self.dir / p).read_text(encoding="utf-8-sig")

    def find(self, pattern: str, under: str = "") -> str | None:
        """the input path of the shallowest file whose name matches (ข้อเสนอเดิม/ last)"""
        hits = [(rel.startswith(("ข้อเสนอเดิม/", "หลักฐาน/ข้อเสนอเดิม/")), rel.count("/"), p)
                for _, rel, p in self.files if re.fullmatch(pattern, Path(rel).name) and rel.startswith(under)]
        return sorted(hits)[0][2] if hits else None

    def rel_of(self, p: str) -> str:
        return next(rel for _, rel, q in self.files if q == p)


def story_code(job: Job) -> str:
    names = [Path(rel).name for _, rel, _ in job.files]
    codes = {m.group(1) for n in names
             for m in [re.fullmatch(r"(?:ใบงาน|ผลคัดหลักฐาน|ผลเจาะ|ผลตรวจตัวเลข|แผนข่าว|ryt9)-([A-Za-z0-9._-]+)\.md", n)] if m}
    if len(codes) == 1:
        return codes.pop()
    folder = re.sub(r"^\[[0-9.]+\]", "", str(job.folder or ""))
    if folder and re.fullmatch(r"[A-Za-z0-9._-]+", folder):
        return folder
    raise Stop(f"หารหัสข่าวไม่ได้ หรือมีหลายข่าวในงานเดียว ({sorted(codes) or 'ไม่มี'})")


def sheet_fields(text: str) -> dict:
    out = {}
    for key in ("รหัสข่าว", "category", "subcat", "วันที่ข่าว", "tags", "แหล่งหลัก", "ผู้อ่านหลัก", "คำถามผู้อ่าน"):
        m = re.search(rf"^- {re.escape(key)}:\s*(.*)$", text, re.M)
        if m:
            out[key] = m.group(1).strip()
    for key, title in (("ผู้อ่านหลัก", "ผู้อ่านหลัก"), ("คำถามผู้อ่าน", "คำถามหลัก")):
        m = re.search(rf"^## {title}\s*\n+(.+?)(?=\n## |\Z)", text, re.M | re.S)
        if m and key not in out:
            out[key] = " ".join(m.group(1).split())
    return out


def iso_date(text: str) -> str:
    """'28 พฤศจิกายน 2026 เวลา 10:26 น.' → 2026-11-28 (พ.ศ. ลบ 543) · not found → ''"""
    m = re.search(r"(\d{1,2})\s*(" + "|".join(map(re.escape, MONTHS + SHORT)) + r")\s*(\d{4})", text or "")
    if m:
        month = (MONTHS.index(m.group(2)) if m.group(2) in MONTHS else SHORT.index(m.group(2))) + 1
        year = int(m.group(3)) - (543 if int(m.group(3)) > 2400 else 0)
        try:
            return datetime.date(year, month, int(m.group(1))).isoformat()
        except ValueError:
            return ""
    month = r"\b(" + "|".join(ENGLISH) + r"|" + "|".join(e[:3] for e in ENGLISH) + r")\.?"
    for pat, d_, mo, y in ((month + r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", 2, 1, 3),
                           (r"(\d{1,2})(?:st|nd|rd|th)?\s+" + month + r",?\s+(\d{4})", 1, 2, 3)):
        m = re.search(pat, text or "", re.I)
        if m:
            k = m.group(mo).lower()[:3]
            try:
                return datetime.date(int(m.group(y)), [e[:3] for e in ENGLISH].index(k) + 1, int(m.group(d_))).isoformat()
            except ValueError:
                return ""
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", text or "")
    return m.group(0) if m else ""


def meta_of(job: Job, code: str) -> dict:
    p = job.find(rf"ใบงาน-{re.escape(code)}\.md") or job.find(rf"ผลคัดหลักฐาน-{re.escape(code)}\.md")
    f = sheet_fields(job.text(p)) if p else {}
    return {"code": code, "category": f.get("category", ""), "subcat": f.get("subcat", ""),
            "date": iso_date(f.get("วันที่ข่าว", "")), "tags": [t.strip() for t in f.get("tags", "").split(",") if t.strip()],
            "reader": f.get("ผู้อ่านหลัก", ""), "question": f.get("คำถามผู้อ่าน", ""), "date_text": f.get("วันที่ข่าว", "")}


def yaml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def front_matter(meta: dict, sid: str) -> str:
    lines = ["---", f"id: {yaml_str(sid)}", f"category: {meta['category']}", f"subcat: {meta['subcat']}",
             f"date: {meta['date']}", "tags:", *[f"  - {t}" for t in meta["tags"]], "---", ""]
    return "\n".join(lines)


def strip_front(md: str) -> str:
    md = md.lstrip("﻿")
    if md.startswith("---\n"):
        end = md.find("\n---", 4)
        if end != -1:
            return md[end + 4:].lstrip("\n")
    return md


def article_body(md: str) -> str:
    """the article without front matter and without the code line (the rules write both)"""
    md = strip_front(md).replace("\r\n", "\n").strip()
    return re.sub(r"^\*\*รหัสข่าว:\*\*.*\n+", "", md, count=1, flags=re.M)


def with_head(body: str, meta: dict, sid: str) -> str:
    """front matter + H1 + `**รหัสข่าว:** <sid>` as the first line under H1 + the rest"""
    title, _, rest = body.partition("\n")
    return front_matter(meta, sid) + title.strip() + "\n\n" + f"**รหัสข่าว:** {sid}" + "\n\n" + rest.strip() + "\n"


def check_article(body: str, need_keypoints: bool) -> list[str]:
    bad = []
    if not body.startswith("# ") or body.startswith("## "):
        bad.append("บทความต้องขึ้นต้นด้วยพาดหัว H1 บรรทัดเดียว (# ...)")
    if need_keypoints and "KEY POINTS" not in body.upper():
        bad.append("บทความต้องมีส่วน KEY POINTS")
    if re.search(r"\]\((?!https?://)[^)]*\)|หลักฐาน/|ข้อมูลดิบ/|ผลเจาะ-|ผลคัดหลักฐาน-", body):
        bad.append("บทความห้ามมีชื่อไฟล์หรือลิงก์แฟ้มภายใน (เช่น หลักฐาน/… ผลเจาะ-…) ใช้ได้เฉพาะลิงก์ https ของแหล่งสาธารณะ")
    if not re.search(r"https?://", body):
        bad.append("บทความไม่มีลิงก์แหล่งสาธารณะเลย ใส่ลิงก์ https ของเอกสารต้นทางใกล้ข้อความที่รองรับ")
    if len(body) < 1200:
        bad.append(f"บทความสั้นเกินไป ({len(body)} ตัวอักษร) ข่าว 400–600 คำต้องยาวกว่านี้")
    return bad


# Long links that spell Thai in %E0%B8%… get bent when an AI copies them: a live run of 29 Nov had a Thai letter in
# place of two hex digits (epo01.pcd.go.th/th/view/?file=…&n=%E0%B8%B้ำ…), so the reader's click went nowhere.
# The rules put back the link as the evidence spells it; the AI is asked again only when no evidence link fits.
URL = re.compile(r"https?://[^\s<>\"'\]\[)]+")
THAI = re.compile(r"[฀-๿]")


def bent(u: str) -> bool:
    """a % without two hex digits after it, or raw Thai inside a link that spells Thai in %E0%B8 / %E0%B9"""
    return bool(re.search(r"%(?![0-9A-Fa-f]{2})", u) or (THAI.search(u) and re.search(r"%E0%B[89]", u, re.I)))


def evidence_links(job: Job, code: str) -> set[str]:
    """every unbent link in the job's evidence (not the article itself, its notes, or the judge's sheets)"""
    out = set()
    for _, rel, p in job.files:
        name = Path(rel).name
        if "/" not in rel and re.fullmatch(rf"(?:\[[0-9.]+\])?{re.escape(code)}\.md|ข้อมูลประกอบ\.md", name):
            continue
        if name.startswith("_ผลประเมิน") or not rel.endswith((".md", ".txt", ".json")):
            continue
        out |= {u.rstrip(".,;:") for u in URL.findall(job.text(p)) if not bent(u.rstrip(".,;:"))}
    return out


def fix_links(body: str, job: Job, code: str) -> str:
    """put back each bent link as the evidence spells it · Refuse when a bent link has no clear match
    A link cut short is put back too: the 29 Nov rerun's 1.3 wrote …/2026-011-…-iranian-attacks for the evidence's
    …-iranian-attacks-commercial-vessels (only when exactly one evidence link starts with it)."""
    good = evidence_links(job, code)
    def mend(m):
        u = m.group(0).rstrip(".,;:")
        if u in good:
            return m.group(0)
        longer = [g for g in good if g.startswith(u) and len(g) > len(u)]
        if len(longer) == 1 and not bent(u) and u.split("://", 1)[-1].strip("/").count("/"):  # a page, not a site
            return longer[0] + m.group(0)[len(u):]
        if not bent(u):
            return m.group(0)
        head = u.split("?", 1)[0]
        near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in good
                       if g.split("?", 1)[0] == head), reverse=True)
        if near and near[0][0] >= 0.8 and (len(near) == 1 or near[0][0] - near[1][0] >= 0.05):
            return near[0][1] + m.group(0)[len(u):]
        raise Refuse(f"ลิงก์นี้เพี้ยน (ตัวอักษรไทยหรือ % แทรกในรหัสลิงก์) และไม่ตรงกับลิงก์ใดในหลักฐาน: {u[:160]}"
                     " · คัดลอกลิงก์จากไฟล์หลักฐานทุกตัวอักษร หรือใช้ลิงก์หน้าต้นทางที่สั้นกว่า")
    return URL.sub(mend, body)


def evidence_paths(job: Job, under: str = "", skip_old: bool = True) -> list[str]:
    """text files of the evidence, in reading order, one copy each (the same bytes once)"""
    seen, out = set(), []
    def rank(item):
        _, rel, _ = item
        name = Path(rel).name
        k = next((i for i, pre in enumerate(EVIDENCE_ORDER) if name.startswith(pre)), len(EVIDENCE_ORDER))
        return (rel.split("/")[0] in ("ข้อเสนอเดิม",) or "/ข้อเสนอเดิม/" in "/" + rel, k, rel)
    for port, rel, p in sorted(job.files, key=rank):
        if not rel.startswith(under) or not rel.endswith((".md", ".txt", ".json")) or Path(rel).name.startswith("_ผลประเมิน"):
            continue
        if skip_old and ("ข้อเสนอเดิม/" in rel):
            continue
        b = (job.dir / p).read_bytes()
        if b in seen:
            continue
        seen.add(b)
        out.append(p)
    return out


# ---------------------------------------------------------------- the judge's sums
def q2(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def label(score: Decimal) -> str:
    s = f"{score:.2f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def grade(score: Decimal) -> str:
    return next(g for floor, g in GRADES if score >= floor)


def tally(r: dict) -> dict:
    scores = r.get("คะแนน") or {}
    rows, problems = [], []
    for cid, name, top in CRITERIA:
        c = scores.get(cid) or {}
        lv = c.get("raw_level")
        if type(lv) is not int or not 0 <= lv <= 5:
            problems.append(f"{cid} raw_level ต้องเป็นจำนวนเต็ม 0–5")
            continue
        if len(" ".join(str(c.get("evidence") or "").split())) < 15:
            problems.append(f"{cid} ต้องมีเหตุผลจากบทความ (evidence)")
        rows.append({"id": cid, "name": name, "max": top, "level": lv, "score": q2(Decimal(lv) / 5 * top),
                     "evidence": str(c.get("evidence") or "").strip(), "fix": str(c.get("fix") or "").strip()})
    if problems:
        raise Refuse(" · ".join(problems[:10]))
    by = {x["id"]: x for x in rows}
    journal = sum((x["score"] for x in rows if x["id"][0] == "A"), Decimal(0))
    writing = sum((x["score"] for x in rows if x["id"][0] == "B"), Decimal(0))
    raw = journal + writing
    hit = []
    if by["A2"]["score"] < 6:
        hit.append(("G1", 69, f"A2 ได้ {label(by['A2']['score'])}/12"))
    if by["A1"]["score"] < 4:
        hit.append(("G4", 79, f"A1 ได้ {label(by['A1']['score'])}/10"))
    gates = r.get("gatekeepers") or {}
    for g, cap in GATES.items():
        x = gates.get(g) or {}
        if x.get("hit") is True:
            why = str(x.get("reason") or "").strip()
            if len(why) < 10:
                raise Refuse(f"{g} เข้าเงื่อนไข ต้องบอกเหตุผลจากบทความ")
            hit.append((g, cap, why))
    cap = min([c for _, c, _ in hit], default=100)
    final = min(raw, Decimal(cap))
    return {"rows": rows, "journal": journal, "writing": writing, "raw": raw, "gates": hit, "cap": cap,
            "final": final, "grade": grade(final), "pass": final >= PASS_SCORE}


def gains(t: dict) -> list[dict]:
    """the criteria with the most points still to win, most first (a story at 68 gets them too)"""
    rows = [x for x in t["rows"] if x["score"] < x["max"]]
    return sorted(rows, key=lambda x: (-(x["max"] - x["score"]), x["id"]))[:6]


def report(t: dict, r: dict, title: str, sid: str, rnd: int, was: list[str]) -> str:
    sp = r.get("story_profile") or {}
    x = r.get("x_factor") or {}
    esc = lambda s: " ".join(str(s or "").split()).replace("|", "\\|")
    head = f"[{label(t['final'])}]{title}"
    lines = [f"# {head} — ผลประเมิน", "", f"**รหัสข่าว:** {sid} · รอบที่ {rnd} จาก {max(rnd, ROUNDS)} · "
             + ("**ถึงเกณฑ์ 60**" if t["pass"] else "**ยังไม่ถึง 60**") + f" · Final Score {label(t['final'])}/100 · {t['grade']}", ""]
    if was:
        lines += ["คะแนนรอบก่อน: " + " · ".join(was), ""]
    lines += ["## 1. Story Profile", ""]
    for k, name in (("story_type", "Story Type"), ("core_claim", "Core Claim / Question"), ("evidence_burden", "Evidence Burden"),
                    ("source_map", "Source Map"), ("right_of_reply", "Right of Reply"), ("quantitative_risk", "Quantitative Risk"),
                    ("forecast_status", "Time / Forecast Status"), ("evaluator_note", "Evaluator Note")):
        lines.append(f"- **{name}:** {esc(sp.get(k))}")
    lines += ["", "## 2. คะแนนรายเกณฑ์", "", "| Criterion | Raw Level | Weighted Score | Evidence/Reason | Recommended Fix |",
              "|---|---|---|---|---|"]
    for row in t["rows"]:
        lines.append(f"| {row['id']} {row['name']} | {row['level']} | {label(row['score'])}/{row['max']} | {esc(row['evidence'])} | {esc(row['fix'])} |")
    gate_txt = "; ".join(f"{g} ({GATE_TEXT[g]}) เพดาน {c}: {esc(w)}" for g, c, w in t["gates"]) or "ไม่มี"
    lines += ["", "## 3. สรุปคะแนน", "",
              f"- Journalism Subtotal: {label(t['journal'])}/60", f"- Writing Subtotal: {label(t['writing'])}/40",
              f"- Raw Total: {label(t['raw'])}/100", f"- Gatekeeper Applied: {gate_txt}", f"- Score Cap: {t['cap']}",
              f"- Final Score: {label(t['final'])}/100", f"- Grade: {t['grade']}",
              f"- X-Factor: {x.get('level') or 'X0'} — {esc(x.get('reason'))}",
              f"- ผล: {'ถึงเกณฑ์' if t['pass'] else 'ยังไม่ถึงเกณฑ์'} (เกณฑ์ผ่าน Final Score ตั้งแต่ 60)"
              + (f" · ส่งกลับให้เกลาเพิ่มคะแนน (ทุกข่าววนครบ {ROUNDS} รอบ แล้วเลือกฉบับคะแนนสูงสุด)" if rnd < ROUNDS else
                 (f" · รอบสุดท้าย: เลือกฉบับคะแนนสูงสุดใน {rnd} รอบ" if rnd > 1 else " · ตัดสินครั้งเดียว ไม่ส่งกลับไปเกลา")),
              "", "## 4. ข้อสรุปการประเมิน", "",
              f"- **Top Strength:** {esc(r.get('top_strength'))}", f"- **Biggest Weakness:** {esc(r.get('biggest_weakness'))}",
              f"- **Priority Fix:** {esc(r.get('priority_fix'))}", "", "## 5. ข้อจำกัดการตรวจ", "",
              esc(r.get("ข้อจำกัดการตรวจ")) or "ไม่มี", ""]
    if rnd < ROUNDS:
        lines += ["## 6. ทางเพิ่มคะแนนรอบหน้า", "", f"- **แก้ก่อน:** {esc(r.get('priority_fix'))}"]
        lines += [f"- **{g} เพดาน {c}:** คะแนนรวมจะไม่เกิน {c} จนกว่าจะแก้ข้อนี้ — {esc(w)}" for g, c, w in t["gates"]]
        lines += [f"- **{g['id']} {g['name']}** ได้ {label(g['score'])}/{g['max']} (เก็บเพิ่มได้อีก {label(g['max'] - g['score'])}): "
                  f"{esc(g['fix']) or esc(g['evidence'])}" for g in gains(t)]
        lines += ["- ส่วนที่ได้คะแนนเต็มหรือเกือบเต็มอยู่แล้ว ให้คงไว้ อย่าแก้จนเสีย", ""]
    lines += ["---", "คะแนนรายข้อ ผลรวม เพดาน และผลผ่าน คิดโดยกติกาของกล่องตามสูตรในคู่มือ จากระดับ 0–5 ที่กรรมการให้", ""]
    return "\n".join(lines)


def judge_notes(t: dict, r: dict) -> dict:
    """what goes back to the polisher: where the most points are still to win, the gatekeepers, the priority fix"""
    return {"Final Score": label(t["final"]), "Grade": t["grade"],
            "Priority Fix": r.get("priority_fix"), "Biggest Weakness": r.get("biggest_weakness"),
            "Gatekeeper ที่ทำให้ถูกเพดาน": [f"{g} เพดาน {c}: {w}" for g, c, w in t["gates"]],
            "เกณฑ์ที่ยังเก็บคะแนนเพิ่มได้มากที่สุด": [
                {"เกณฑ์": f"{x['id']} {x['name']}", "ได้": f"{label(x['score'])}/{x['max']}",
                 "เก็บเพิ่มได้อีก": label(x["max"] - x["score"]), "เหตุผล": x["evidence"], "วิธีแก้": x["fix"]}
                for x in gains(t)],
            "Top Strength (คงไว้)": r.get("top_strength")}


# ---------------------------------------------------------------- 1.1 บก.วางโครง
# The AI answers one field per section; the rules write every heading, the story's info (from ใบงาน) and the file
# index, so a plan cannot carry a wrong heading, the info twice, or an index of paths the writer never sees.
PLAN_TEXT = ("แกนข่าวและคำถามที่ต้องตอบ", "ลำดับการเล่าที่เสนอ", "สาระประกอบที่เลือกใช้ได้", "ข้อเสนอพาดหัวหรือรูปแบบ",
             "ขอบเขตที่ยังสรุปไม่ได้")
PLAN_MUST = ("ผู้อ่านหลัก", "แกนข่าวและคำถามที่ต้องตอบ", "ลำดับการเล่าที่เสนอ", "ขอบเขตที่ยังสรุปไม่ได้")
ITEM_KEYS = ("ประเด็น", "สาระและเงื่อนไขการใช้", "หลักฐาน")
# จุดเชื่อม (คุณBig 17 ธ.ค. 2569): สองเรื่องในข่าว + ความเกี่ยวกัน ให้นักเขียนผสมเรื่อง ไม่เล่าทีละเรื่อง · 1–3 รายการเมื่อส่งแผน
LINK_KEYS = ("เรื่องที่ 1", "เรื่องที่ 2", "ขั้นเหตุผล", "ความเกี่ยวกัน", "หลักฐาน")  # ขั้นเหตุผล: รอบ 2 17 ธ.ค.
STEP_MARK = re.compile(r"→|->")
STEP_MIN = 2  # arrows = at least three steps, no jump from cause to effect (CC r2)
# fixed instruction printed under the links · not counted in the plan's minimum length (it is not the AI's work)
LINK_NOTE = ("ลีดเปิดด้วยเหตุการณ์ในข่าวหลักแล้วบอกความเกี่ยวกันของข้อ 1 ในย่อหน้าเดียวกัน แล้วเล่าขั้นเหตุผลของข้อ 1 เต็มใต้ H2 แรก "
             "ข้อที่เหลือเป็นแกนของ H2 ถัดไป ใต้ H2 ที่ใช้จุดเชื่อม เล่าข้อเท็จจริงทั้งสองฝั่งในย่อหน้าเดียวกัน เดินตามขั้นเหตุผล "
             "แล้วจบด้วยความเกี่ยวกัน เขียน ทำให้/เพราะ/จึง ได้ตามขั้นเหตุผล ไม่เล่าทีละเรื่องหรือวางคู่แบบ \"ด้าน X… ส่วน Y…\"")
LINK_MAX = 3


def link_names(job: Job) -> set[str]:
    """names a จุดเชื่อม หลักฐาน may cite: every input file's name without .md (ryt9-<รหัส>, ผลเจาะ-<รหัส>, ต้นฉบับ-1-…),
    every folder as 'folder/' and the core folder ข้อมูลดิบ · built from the job's real files (CC 17 ธ.ค. ข้อ 1)"""
    names = {"ข้อมูลดิบ"}
    for _, rel, _ in job.files:
        parts = rel.split("/")
        names.update(f"{d}/" for d in parts[:-1])
        if not parts[-1].startswith("_data"):
            names.add(Path(parts[-1]).stem)
    return names


def plan_tidy(text: str) -> str:
    """a field as plan text: '#' lines become bold lines, the work-folder prefix in/(หลักฐาน/) goes, and a file index the
    AI wrote anyway (a block that starts with สารบัญ, with the list of files after it) is dropped"""
    text = re.sub(r"(?<![\w/.:-])in/(?:หลักฐาน/)?", "", str(text or "").replace("\r\n", "\n")).strip()
    text = re.sub(r"^#+[ \t]*(.+?)[ \t#]*$", r"**\1**", text, flags=re.M)
    blocks, out, drop = re.split(r"\n\s*\n", text), [], False
    for b in blocks:
        lines = [x for x in b.splitlines() if x.strip()]
        if lines and "สารบัญ" in lines[0]:
            drop = True
            continue
        if drop and lines and all(re.match(r"\s*([-*]|\d+\.)\s", x) for x in lines):
            continue
        drop = False
        out.append(b.strip())
    return "\n\n".join(x for x in out if x)


# Scripts that are neither Thai nor Latin. One in an answer is a slip of the model (a live 0.1 plan read "ยังไม่ยثبتเงื่อนไข",
# Arabic inside a Thai word) unless the story's own evidence has it too (12860019 quotes Korean notices).
SCRIPTS = {"อาหรับ": "؀-ۿݐ-ݿ", "ฮีบรู": "֐-׿", "ซีริลลิก": "Ѐ-ӿ",
           "เทวนาครี": "ऀ-ॿ", "จีน/ญี่ปุ่น": "぀-ヿ㐀-䶿一-鿿", "เกาหลี": "가-힯ᄀ-ᇿ"}


def stray_script(text: str, job: Job) -> str | None:
    """'<script>: …context…' for the first script in text that no text input of the job has · None = clean"""
    seen = None
    for name, rng in SCRIPTS.items():
        m = re.search(f"[{rng}]+", text)
        if not m:
            continue
        if seen is None:
            seen = "".join(job.text(p) for _, rel, p in job.files if rel.endswith((".md", ".json", ".txt")))
        if not re.search(f"[{rng}]", seen):
            return f"{name}: …{text[max(0, m.start() - 15):m.end() + 10]}…"
    return None


def plan_text(r: dict, meta: dict, code: str) -> str:
    """the plan file's body from the form's fields, headings fixed and in order"""
    one = lambda s: " ".join(plan_tidy(s).split())
    info = [f"- รหัสข่าว: {code}", f"- category: {meta['category']}", f"- subcat: {meta['subcat']}",
            f"- วันที่ข่าว: {meta['date_text'] or meta['date']}", f"- tags: {', '.join(meta['tags'])}",
            f"- ผู้อ่านหลัก: {one(r.get('ผู้อ่านหลัก'))}", *([f"- วันสำคัญ: {one(r['วันสำคัญ'])}"] if one(r.get("วันสำคัญ")) else [])]
    # ไม่กำหนดความยาวในแผน (คุณBig 8 ธ.ค. 2569 "ไม่ต้องกำหนดความยาว คำเลย") · เดิมเขียน "ความยาวเป้าหมาย: 400–600 คำ"
    items = [f"{i}. **{one(x.get('ประเด็น')).strip('*')}** — {one(x.get('สาระและเงื่อนไขการใช้'))} หลักฐาน: {one(x.get('หลักฐาน'))}"
             for i, x in enumerate(r.get("ประเด็นบังคับ") or [], 1)]
    links = [f"{i}. {'(มุมของลีด) ' if i == 1 else ''}**เรื่องที่ 1:** {one(x.get('เรื่องที่ 1'))} · **เรื่องที่ 2:** {one(x.get('เรื่องที่ 2'))} "
             f"· **ขั้นเหตุผล:** {one(x.get('ขั้นเหตุผล'))} · **ความเกี่ยวกัน:** {one(x.get('ความเกี่ยวกัน'))} หลักฐาน: {one(x.get('หลักฐาน'))}"
             for i, x in enumerate(r.get("จุดเชื่อม") or [], 1)]
    sec = lambda title, body: [f"## {title}", "", body or "ไม่มี", ""]
    return "\n".join([*sec("ข้อมูลประจำข่าวและผู้อ่านหลัก", "\n".join(info)),
                      *sec("แกนข่าวและคำถามที่ต้องตอบ", plan_tidy(r.get("แกนข่าวและคำถามที่ต้องตอบ"))),
                      *sec("ประเด็นบังคับ", "\n".join(items)),
                      *(sec("จุดเชื่อมของเรื่อง", "\n".join([*links, "", LINK_NOTE])) if links else []),
                      *[ln for t in PLAN_TEXT[1:] for ln in sec(t, plan_tidy(r.get(t)))]])


def plan_before(job: Job, code: str) -> dict:
    miss = [n for n in ("ผลคัดหลักฐาน", "ผลเจาะ") if not job.find(rf"{n}-{re.escape(code)}\.md")]
    # ข่าวหลัก (ข้อมูลดิบ/) อ่านก่อนทุกไฟล์ · ต้นฉบับ/ ผลเจาะ ผลตรวจ ผลคัด เป็นข้อมูลเสริม (คุณBig 8 ธ.ค. 2569)
    # เดิมใช้ลำดับกลาง EVIDENCE_ORDER ที่วาง ryt9- ไว้หลังผลเจาะ ทำให้แผนเอาข้อมูลเสริมขึ้นเป็นแกน · กล่องอื่นยังใช้ลำดับกลางเหมือนเดิม
    paths = evidence_paths(job, skip_old=False)
    core = [p for p in paths if job.rel_of(p).startswith("ข้อมูลดิบ/")]
    out = {"attach": core + [p for p in paths if p not in core]}
    if miss:
        out["prompt"] = f"แพ็กนี้ไม่มี {' และ '.join(miss)} กติกาของกล่องจะพักงานเอง ให้ตอบแบบฟอร์มสั้น ๆ"
    elif core:
        out["prompt"] = (f"ข่าวหลักของงานนี้คือ {' · '.join(job.rel_of(p) for p in core)} (แนบไว้เป็นไฟล์แรก) "
                         "แกนข่าว H1 และลีดต้องมาจากเหตุการณ์ในข่าวหลักนี้ ไฟล์ใน ต้นฉบับ/ ผลเจาะ ผลตรวจตัวเลข "
                         "และผลคัดหลักฐาน เป็นข้อมูลเสริม ใช้ยืนยันหรือขยายความใต้ H2 ห้ามยกขึ้นเป็นแกนหรือพาดหัว "
                         "หาจุดเชื่อมระหว่างเรื่องในข่าวพร้อมขั้นเหตุผล (ดูส่วน จุดเชื่อมของเรื่อง) ข้อ 1 เป็นมุมของลีด ข้อที่เหลือเป็นแกนของ H2 ไม่เล่าทีละเรื่อง")
    return out


def check_plan_media_credit(record):
    """Prose guidance is public-facing. Document pointers and the internal omission notes may name an outlet."""
    sections = ["ผู้อ่านหลัก", "วันสำคัญ", *[k for k in PLAN_TEXT if k != "ขอบเขตที่ยังสรุปไม่ได้"]]
    fields = [(k, record.get(k) or "") for k in sections]
    for index, item in enumerate(record.get("ประเด็นบังคับ") or [], 1):
        fields.extend((f"ประเด็นบังคับ {index} {k}", item.get(k) or "") for k in ITEM_KEYS if k != "หลักฐาน")
    for index, item in enumerate(record.get("จุดเชื่อม") or [], 1):
        fields.extend((f"จุดเชื่อม {index} {k}", item.get(k) or "") for k in LINK_KEYS if k != "หลักฐาน")
    outlet = (r"(?:RYT\s*9(?:\.com)?|(?:สำนักข่าว)?อินโฟเควส(?:ท์|ท)?|InfoQuest|CNN|ซีเอ็นเอ็น|Reuters|รอยเตอร์(?:ส)?"
              r"|Bloomberg|บลูมเบิร์ก|Associated Press|สำนักข่าว(?:ต่างประเทศ|แห่งหนึ่ง)|สื่อต่างประเทศ|สื่อ)")
    verb = r"(?:ได้\s*)?(?:รายงาน|ระบุ|เผย|อ้าง)"
    relay = re.compile(outlet + r"\s*" + verb + r"|(?:ให้สัมภาษณ์(?:กับ|แก่)?|กล่าวกับ|ตามรายงานของ|อ้างรายงานของ)\s*" + outlet, re.I)
    for field, value in fields:
        if relay.search(str(value)) or re.search(r"มีรายงาน(?:ว่า|กรอบ)|ตามข้อความที่(?:มีการ)?รายงาน", str(value)):
            raise Refuse(f"{field} มีการเล่าผ่านชื่อสื่อ เขียนใหม่โดยไม่เล่าผ่านชื่อสื่อ "
                         "ข้อเท็จจริงและตัวเลขจากข่าวหลักให้เขียนตรง ๆ โดยไม่เอ่ยชื่อสื่อ ไม่ต้องตัดออก "
                         "เก็บชื่อสื่อและพิกัดไว้ในช่องหลักฐาน ข้อกล่าวหาหรือคำสัมภาษณ์ให้ระบุผู้พูดตัวจริง")


def plan_after(job: Job, code: str, a: dict) -> dict:
    r, port = a["record"], a["port"]
    meta = meta_of(job, code)
    miss = [n for n in ("ผลคัดหลักฐาน", "ผลเจาะ") if not job.find(rf"{n}-{re.escape(code)}\.md")]
    if miss:
        port = "พักงาน"
    elif port == "แผนข่าว":
        empty = [k for k in PLAN_MUST if not plan_tidy(r.get(k))]
        items = r.get("ประเด็นบังคับ") or []
        if not items:
            empty.append("ประเด็นบังคับ")
        empty += [f"ประเด็นบังคับข้อ {i} ช่อง {k}" for i, x in enumerate(items, 1) for k in ITEM_KEYS if not plan_tidy(x.get(k))]
        links = r.get("จุดเชื่อม") or []
        if not links:
            empty.append("จุดเชื่อม")
        empty += [f"จุดเชื่อมข้อ {i} ช่อง {k}" for i, x in enumerate(links, 1) for k in LINK_KEYS if not plan_tidy(x.get(k))]
        if empty:
            raise Refuse("แผนข่าวยังว่าง: " + ", ".join(empty))
        nostep = [str(i) for i, x in enumerate(links, 1) if len(STEP_MARK.findall(str(x.get("ขั้นเหตุผล")))) < STEP_MIN]
        if nostep:
            raise Refuse(f"จุดเชื่อมข้อ {', '.join(nostep)} ช่องขั้นเหตุผลต้องเรียงทีละขั้นคั่นด้วย → อย่างน้อยสามขั้น "
                         "(ลูกศรอย่างน้อยสองตัว) ไม่กระโดดจากเหตุไปผล เช่น ระบบจองล่ม → ยกเลิกเที่ยวบิน → ผู้โดยสารหาที่นั่งอื่นไม่ได้")
        if len(links) > LINK_MAX:
            raise Refuse(f"จุดเชื่อมมี {len(links)} รายการ เลือกที่สำคัญที่สุดไม่เกิน {LINK_MAX} รายการ")
        names = link_names(job)
        core = {"ข้อมูลดิบ"} | {Path(rel).stem for _, rel, _ in job.files if rel.startswith("ข้อมูลดิบ/") and not Path(rel).name.startswith("_data")}
        if len(core) > 1 and not any(c in str(links[0].get("หลักฐาน")) for c in core):
            raise Refuse("จุดเชื่อมข้อ 1 เป็นมุมของลีด ต้องมีอย่างน้อยหนึ่งฝั่งมาจากข่าวหลัก และช่องหลักฐานต้องอ้างไฟล์ใน ข้อมูลดิบ/ "
                         "ถ้าข้อที่แรงที่สุดมาจากข้อมูลเสริมทั้งสองฝั่ง ให้สลับข้อที่อ้างข่าวหลักขึ้นเป็นข้อ 1")
        nofile = [str(i) for i, x in enumerate(links, 1) if not any(f in str(x.get("หลักฐาน")) for f in names)]
        if nofile:
            raise Refuse(f"จุดเชื่อมข้อ {', '.join(nofile)} ช่องหลักฐานต้องบอกชื่อไฟล์ในแพ็ก เช่น ข้อมูลดิบ/ryt9-{code}.md "
                         f"หรือ ผลเจาะ-{code}.md พร้อมหัวข้อหรือย่อหน้า")
        check_plan_media_credit(r)
        body = plan_text(r, meta, code)
        size = len(body) - (len(LINK_NOTE) if LINK_NOTE in body else 0)
        if size < 1200:
            raise Refuse(f"แผนข่าวสั้นเกินไป ({size} ตัวอักษร)")
        odd = stray_script(body, job)
        if odd:
            raise Refuse(f"แผนมีอักษร{odd} ซึ่งไม่มีในหลักฐานของข่าวนี้ เขียนคำนั้นเป็นภาษาไทยใหม่")
    elif len(str(r.get("เหตุผลที่พักงาน") or "").strip()) < 20:
        raise Refuse("พักงานต้องบอกเหตุผล สิ่งที่ตอบได้ และสิ่งที่ต้องแก้ก่อนส่งนักเขียน")
    files = [{"name": f"{code}/{rel}", "from": p} for _, rel, p in job.files]
    head = [f"- รหัสข่าว: {code}", f"- category: {meta['category']}", f"- subcat: {meta['subcat']}",
            f"- วันที่ข่าว: {meta['date_text'] or meta['date']}", f"- tags: {', '.join(meta['tags'])}", ""]
    if port == "พักงาน":
        why = (f"แพ็กไม่มี {' และ '.join(miss)} จึงวางโครงไม่ได้" if miss else str(r["เหตุผลที่พักงาน"]).strip())
        files.append({"name": f"{code}/พักงาน-{code}.md", "text": "\n".join([f"# พักงาน — บก.วางโครง — ข่าว {code}", "", *head,
                                                                              "## เหตุผล", "", why, ""])})
        return {"port": "พักงาน", "files": files}
    index = ["## ไฟล์ที่ส่งต่อ", "", *[f"- {rel}" for _, rel, _ in job.files], ""]
    files.append({"name": f"{code}/แผนข่าว-{code}.md", "text": "\n".join([f"# แผนข่าว — {code}", "", plan_text(r, meta, code), *index])})
    return {"port": "แผนข่าว", "files": files}


# ---------------------------------------------------------------- 1.2 นักเขียนข่าวไทย
def write_before(job: Job, code: str) -> dict:
    out = {"attach": evidence_paths(job)}
    if not job.find(rf"แผนข่าว-{re.escape(code)}\.md"):
        out["prompt"] = "ขาเข้าไม่มีแผนข่าว กติกาของกล่องจะพักงานเอง ให้ตอบแบบฟอร์มสั้น ๆ"
    return out


def write_after(job: Job, code: str, a: dict) -> dict:
    r, port = a["record"], a["port"]
    meta = meta_of(job, code)
    keep = [{"name": f"{code}/หลักฐาน/{rel}", "from": p} for _, rel, p in job.files]
    if not job.find(rf"แผนข่าว-{re.escape(code)}\.md"):
        port, r = "พักงาน", {**r, "เหตุผลที่พักงาน": "ขาเข้าไม่มีแผนข่าวจาก บก.วางโครง"}
    if port == "พักงาน":
        why = str(r.get("เหตุผลที่พักงาน") or "").strip()
        if len(why) < 20:
            raise Refuse("พักงานต้องบอกปัญหา สิ่งที่ตอบได้ และข้อมูลที่ต้องหาเพิ่ม")
        return {"port": "พักงาน", "files": keep + [{"name": f"{code}/พักงาน-{code}.md",
                                                       "text": f"# พักงาน — นักเขียนข่าวไทย — ข่าว {code}\n\n{why}\n"}]}
    body = fix_links(draft_text(r), job, code)
    bad = check_article(body, need_keypoints=True)
    if bad:
        raise Refuse(" · ".join(bad))
    return {"port": "ร่าง", "files": [{"name": f"{code}/{code}.md", "text": with_head(body, meta, code)}] + keep}


# The writer answers headline, lead, KEY POINTS and body apart; the rules put the article together, so the KEY POINTS
# part cannot be left out (a live run of 29 Nov lost one try and 33k tokens to a draft that went lead → H2).
KP_HEAD = re.compile(r"^\s*(?:#+\s*|\*\*\s*)?KEY\s*POINTS\s*(?:\*\*)?\s*:?\s*$", re.I | re.M)


def draft_text(r: dict) -> str:
    """'# <headline>\\n\\n<lead>\\n\\n**KEY POINTS**\\n\\n- …\\n\\n<body>' · Refuse when a part is missing"""
    title = re.sub(r"^#+\s*|\*\*", "", " ".join(str(r.get("พาดหัว") or "").split())).strip()
    lead = re.sub(r"^#+[ \t]*(.+?)[ \t#]*$", r"**\1**", str(r.get("ลีด") or "").replace("\r\n", "\n"), flags=re.M).strip()
    points = [p for p in (re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", " ".join(str(x).split())) for x in r.get("KEY POINTS") or []) if p]
    body = str(r.get("เนื้อข่าว") or "").replace("\r\n", "\n").strip()
    body = re.sub(r"^#[ \t]+", "## ", body, flags=re.M)                      # one H1 only: the headline
    if title and body.startswith(f"## {title}\n"):
        body = body[len(f"## {title}\n"):].strip()
    m = KP_HEAD.search(body)                                                 # a KEY POINTS block written again in the body
    if m:
        after = body[m.end():].lstrip("\n")
        rest = re.match(r"(?:\s*(?:[-*•]|\d+[.)])\s.*(?:\n|$))*", after)
        body = (body[:m.start()] + after[rest.end():]).strip()
    miss = [n for n, v in (("พาดหัว", title), ("ลีด", lead), ("เนื้อข่าว", body)) if not v]
    if miss:
        raise Refuse("ช่องที่ยังว่าง: " + ", ".join(miss))
    if len(points) < 2:
        raise Refuse(f"KEY POINTS ต้องมีอย่างน้อย 2 ข้อ (ได้ {len(points)})")
    return "\n\n".join([f"# {title}", lead, "**KEY POINTS**", "\n".join(f"- {p}" for p in points), body])


# ---------------------------------------------------------------- 1.3 บก.ภาษา
def reports_in(job: Job) -> list[tuple[int, str, str]]:
    """(round, rel, path) of the judge's score sheets that came with the job"""
    out = []
    for _, rel, p in job.files:
        m = re.fullmatch(r"_ผลประเมิน-รอบ(\d+)-.+\.md", Path(rel).name)
        if m:
            out.append((int(m.group(1)), rel, p))
    return sorted(out)


def article_in(job: Job, code: str) -> str | None:
    """the article at the top of the job: <code>.md or [score]<code>.md"""
    hits = [p for _, rel, p in job.files if "/" not in rel and re.fullmatch(rf"(?:\[[0-9.]+\])?{re.escape(code)}\.md", rel)]
    return hits[0] if len(hits) == 1 else None


def polish_before(job: Job, code: str) -> dict:
    art = article_in(job, code)
    if not art:
        raise Stop(f"ขาเข้าไม่มีบทความ {code}.md")
    sheets = reports_in(job)
    attach = [art, *evidence_paths(job, under="หลักฐาน/")]
    notes = job.find(r"ข้อมูลประกอบ\.md")
    if sheets:
        attach = [sheets[-1][2], art, *([notes] if notes else []), *attach[1:]]
        m = re.search(r"Final Score ([0-9.]+)/100", job.text(sheets[-1][2]))
        prompt = (f"งานรอบนี้: แก้ตามผลประเมินของกรรมการข่าวรอบที่ {sheets[-1][0]} (ไฟล์ {sheets[-1][1]}) "
                  f"ซึ่งให้ {m.group(1) if m else '?'} คะแนน กรรมการส่งกลับมาให้ทำคะแนนเพิ่ม "
                  "รอบนี้ทำให้ได้คะแนนเพิ่ม ดูหัวข้อ \"แก้ตามกรรมการ\" ในคู่มือ และ \"ทางเพิ่มคะแนนรอบหน้า\" ในใบคะแนน")
    else:
        prompt = "งานรอบนี้: เกลาร่างของนักเขียนตามคู่มือ"
    return {"attach": attach, "prompt": prompt}


def polish_after(job: Job, code: str, a: dict) -> dict:
    r, port = a["record"], a["port"]
    art = article_in(job, code)
    meta = meta_of(job, code)
    sheets = reports_in(job)
    keep = [{"name": f"{code}/{rel}", "from": p} for _, rel, p in job.files
            if rel.startswith("หลักฐาน/") or SHEET_NAME.fullmatch(rel) or TAKE_NAME.fullmatch(rel)]
    old_notes = job.find(r"ข้อมูลประกอบ\.md")
    notes = str(r.get("ข้อมูลประกอบ") or "").strip()
    if old_notes:
        notes += "\n\n## บันทึกรอบก่อน\n\n" + re.sub(r"\A#[^\n]*\n+", "", job.text(old_notes).strip())
    if port == "พักงาน":
        why = str(r.get("เหตุผลที่พักงาน") or "").strip()
        if len(why) < 20:
            raise Refuse("พักงานต้องบอกรหัสข่าว ข้อความที่มีปัญหา และตำแหน่งหลักฐานที่ตรวจได้")
        return {"port": "พักงาน", "files": keep + [{"name": f"{code}/{code}.md", "from": art},
                                                       {"name": f"{code}/พักงาน-{code}.md", "text": f"# พักงาน — บก.ภาษา — ข่าว {code}\n\n{why}\n"}]}
    body = fix_links(article_body(str(r.get("บทความ") or "")), job, code)
    bad = check_article(body, need_keypoints=True)
    if len(notes) < 30:
        bad.append("ข้อมูลประกอบต้องบอกสิ่งที่ตรวจ สิ่งที่แก้ และข้อที่ยังไม่แน่ชัด" + (" รวมถึงแก้ข้อไหนตามกรรมการอย่างไร" if sheets else ""))
    if bad:
        raise Refuse(" · ".join(bad))
    return {"port": "ฉบับเกลา", "files": [{"name": f"{code}/{code}.md", "text": with_head(body, meta, code)},
                                           {"name": f"{code}/ข้อมูลประกอบ.md", "text": f"# ข้อมูลประกอบ — {code}\n\n{notes}\n"}] + keep}


# ---------------------------------------------------------------- 1.4 / 3.5 กรรมการข่าว
def packet_in(job: Job):
    """(path, dossier) of the สูตร2 file, or None"""
    for _, rel, p in job.files:
        if rel.endswith(".json") and not Path(rel).name.startswith("_"):
            try:
                d = read_json(job.dir / p)
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get("history"), list) and isinstance(d.get("w4"), dict):
                return p, d
    return None


def s2_story(d: dict) -> dict:
    checks = [h for h in d["history"] if str(h.get("step")) == "6.3" and h.get("status") == "PASS"]
    if not checks:
        raise Stop("แฟ้มสูตร2 ยังไม่มีข่าวที่ผ่าน 3.4 ตรวจตัวเลข")
    return checks[-1]["rows"][0]["accepted_story"]


def s2_article(d: dict) -> str:
    """the สูตร2 story as a เฝ้า 4 article body (H1, paragraphs, แหล่งที่ตรวจ)"""
    s = s2_story(d)
    src = d.get("sources") or {}
    # public documents only (D2 ผลเจาะ, D3 ผลตรวจตัวเลข are เฝ้า 3's own notes, with no link) · one line per link
    used = list(dict.fromkeys(src[x]["url"] for x in s.get("refs") or [] if x in src and src[x].get("url")))
    title = {v["url"]: v.get("title") or v["url"] for v in src.values() if v.get("url")}
    links = [f"- [{title[u]}]({u})" for u in used]
    return "\n\n".join([f"# {s['headline']}", *s["body"], "**แหล่งที่ตรวจ**\n\n" + "\n".join(links)]) if links else \
        "\n\n".join([f"# {s['headline']}", *s["body"]])


def s2_rounds(d: dict) -> list[dict]:
    return [h for h in d["history"] if str(h.get("step")) == "6.4"]


def judge_input(job: Job, code: str):
    pk = packet_in(job)
    if pk:
        p, d = pk
        return {"lane": "s2", "sid": f"{d['w4']['code']}-s2", "code": d["w4"]["code"], "meta": d["w4"], "body": s2_article(d),
                "packet": (p, d), "rounds": len(s2_rounds(d)), "takes": s2_takes(d),
                "was": [f"รอบ {i}: {h['rows'][0].get('final')}" for i, h in enumerate(s2_rounds(d), 1)]}
    art = article_in(job, code)
    if not art:
        raise Stop(f"ขาเข้าไม่มีบทความ {code}.md")
    sheets = reports_in(job)
    was = []
    for n, _, p in sheets:
        m = re.search(r"Final Score ([0-9.]+)/100", job.text(p))
        was.append(f"รอบ {n}: {m.group(1) if m else '?'}")
    return {"lane": "w4", "sid": code, "code": code, "meta": meta_of(job, code), "body": article_body(job.text(art)),
            "art": art, "rounds": len(sheets), "was": was,
            "takes": w4_takes([(rel, lambda p=p: job.text(p)) for _, rel, p in job.files])}


def judge_code(job: Job) -> str:
    pk = packet_in(job)
    return pk[1]["w4"]["code"] if pk else story_code(job)


def judge_before(job: Job, code: str) -> dict:
    x = judge_input(job, code)
    return {"attach": [], "prompt": f"บทความที่ต้องประเมิน (รหัสข่าว {x['sid']} · การตัดสินครั้งที่ {x['rounds'] + 1} จาก {max(x['rounds'] + 1, ROUNDS)})\n\n"
                                    "----- บทความ -----\n" + x["body"] + "\n----- จบบทความ -----"}


def judge_after(job: Job, code: str, a: dict) -> dict:
    x = judge_input(job, code)
    r, sid, rnd = a["record"], x["sid"], x["rounds"] + 1
    title = x["body"].split("\n", 1)[0].lstrip("#").strip()
    sheet_name = f"_ผลประเมิน-รอบ{rnd}-{sid}.md"
    if a["port"] == "พักงาน" or r.get("อยู่ในขอบเขต") is False:
        why = str(r.get("เหตุผลที่พักงาน") or "").strip()
        if len(why) < 20:
            raise Refuse("พักงานต้องบอกว่าประเมินไม่ได้เพราะอะไร หรืออยู่นอกขอบเขตอย่างไร")
        # a story judged before goes on to คัดฉบับดีสุดก่อนพัก with its earlier takes (it may let the best one out)
        return hold(job, x, f"# พักงาน — กรรมการข่าว — {sid}\n\nประเมินไม่ได้ (รอบที่ {rnd}): {why}\n", [], None)
    t = tally(r)
    sheet = report(t, r, title, sid, rnd, x["was"])
    take = {"round": rnd, "final": label(t["final"]), "md": with_head(x["body"], x["meta"], sid),
            "sheet_name": sheet_name, "sheet": sheet}
    values = {"score": float(t["final"]), "grade": t["grade"], "round": rnd}
    if rnd < ROUNDS:
        # every story goes back for more points until the last round, whatever it got (owner 30 Nov 2026)
        if x["lane"] == "w4":
            files = [{"name": f"{code}/{rel}", "from": p} for _, rel, p in job.files]
            files += [{"name": f"{code}/{sheet_name}", "text": sheet}, {"name": f"{code}/_ฉบับรอบ{rnd}-{sid}.md", "text": take["md"]}]
        else:
            p, d = x["packet"]
            files = [{"name": "packet.json", "json": {**d, "history": [*d["history"], s2_record(d, "REWORK", t, r, take)]}}]
        return {"port": "ตกQC", "files": files, "values": values,
                "note": f"Final Score {label(t['final'])} · รอบที่ {rnd} จาก {ROUNDS} · ส่งกลับให้เกลาเพิ่มคะแนน (ทุกข่าววนครบ {ROUNDS} รอบ)"}
    # the last round: the best take of all rounds goes out if it reaches 60
    takes = [*x["takes"], take]
    best = best_take(takes)
    every = every_round(takes)
    if best and Decimal(best["final"]) >= PASS_SCORE:
        name, files = take_files(best, takes, sid)
        if x["lane"] == "s2":
            p, d = x["packet"]
            d = {**d, "history": [*d["history"], s2_record(d, "PASS", t, r, take, chosen=best["round"])]}
            files.append({"name": f"{name}/_แฟ้มสูตร2.json", "json": d})
        values.update({"release_round": best["round"], "release_score": float(best["final"])})
        return {"port": "ผ่าน", "files": files, "values": values,
                "note": f"ตัดสิน {len(takes)} รอบ ({every}) · ปล่อยฉบับรอบที่ {best['round']} ได้ {best['final']}"}
    why = (f"# พักงาน — กรรมการข่าวตัดสิน {len(takes)} รอบ ไม่มีฉบับไหนถึง 60 — {sid}\n\n"
           f"คะแนนทุกรอบ: {every}\n\n"
           f"## รอบสุดท้ายยังไม่ถึงเพราะ\n\n- **Biggest Weakness:** {r.get('biggest_weakness')}\n- **Priority Fix:** {r.get('priority_fix')}\n"
           + "".join(f"- {g} เพดาน {c}: {w}\n" for g, c, w in t["gates"])
           + "\n## เกณฑ์ที่ยังเก็บคะแนนเพิ่มได้มากที่สุด\n\n"
           + "".join(f"- {g['id']} {g['name']} ได้ {label(g['score'])}/{g['max']}: {g['evidence']}\n" for g in gains(t))
           + f"\nใบคะแนนเต็มของรอบนี้: {sheet_name}\n")
    extra = [{"name": sheet_name, "text": sheet}, {"name": f"_ฉบับรอบ{rnd}-{sid}.md", "text": take["md"]}] if x["lane"] == "w4" else []
    return hold(job, x, why, extra, (t, r, take), values)


# ---------------------------------------------------------------- the takes: what each round judged
# used by 1.4 / 3.5 here and by คัดฉบับดีสุด.py (box "คัดฉบับดีสุดก่อนพัก", which takes this file beside it)
def w4_takes(files) -> list[dict]:
    """[(name, read)] of a เขียนไทย piece → the rounds judged so far, from the score sheets and _ฉบับรอบN files
    (a sheet with no take beside it, from before 30 Nov 2026, counts for the scores but cannot go out)"""
    sheets, copies = {}, {}
    for name, read in files:
        name = Path(name).name
        m = SHEET_NAME.fullmatch(name)
        if m:
            sheets[int(m.group(1))] = (name, read)
        m = TAKE_NAME.fullmatch(name)
        if m:
            copies[int(m.group(1))] = read
    out = []
    for n, (name, read) in sorted(sheets.items()):
        text = read()
        m = re.search(r"Final Score ([0-9.]+)/100", text)
        out.append({"round": n, "final": m.group(1) if m else None, "md": copies[n]() if n in copies else None,
                    "sheet_name": name, "sheet": text})
    return out


def s2_takes(d: dict) -> list[dict]:
    out = []
    for n, h in enumerate(s2_rounds(d), 1):
        row = (h.get("rows") or [{}])[0]
        rel = row.get("release") or {}
        out.append({"round": n, "final": row.get("final"), "md": rel.get("md"), "sheet_name": rel.get("sheet_name"),
                    "sheet": rel.get("sheet")})
    return out


def best_take(takes: list[dict]) -> dict | None:
    """the highest Final Score that can go out (a tie: the later round, polished more)"""
    ok = [t for t in takes if t.get("md") and t.get("final")]
    return max(ok, key=lambda t: (Decimal(t["final"]), t["round"])) if ok else None


def every_round(takes: list[dict]) -> str:
    return " · ".join(f"รอบ {t['round']}: {t.get('final') or '?'}" + ("" if t.get("md") else " (ไม่มีฉบับที่ตัดสินติดมา)")
                      for t in takes)


def take_files(best: dict, takes: list[dict], sid: str) -> tuple[str, list[dict]]:
    """the piece that goes out as ผ่าน: [score]<id>/[score]<id>.md + every round's score sheet"""
    name = f"[{best['final']}]{sid}"
    return name, [{"name": f"{name}/{name}.md", "text": best["md"]},
                  *[{"name": f"{name}/{t['sheet_name']}", "text": t["sheet"]} for t in takes if t.get("sheet") and t.get("sheet_name")]]


def s2_record(d: dict, status: str, t: dict, r: dict, take: dict | None = None, chosen: int | None = None) -> dict:
    prev = s2_rounds(d)
    row = {"case": d["active_case"], "final": label(t["final"]), "grade": t["grade"], "notes": judge_notes(t, r)}
    if take:
        row["release"] = {k: take[k] for k in ("md", "sheet_name", "sheet")}
    if chosen:
        row["chosen_round"] = chosen
    return {"run_id": d["run"]["id"], "step": "6.4", "revision": len(prev) + 1, "status": status,
            "next": "6.2" if status == "REWORK" else "พักงาน" if status == "HOLD" else "จบ",
            "rows": [row], "issues": [] if status == "PASS" else [str(r.get("priority_fix") or "")]}


def hold(job: Job, x: dict, why: str, extra: list[dict], tr, values=None) -> dict:
    sid, code = x["sid"], x["code"]
    if x["lane"] == "w4":
        files = [{"name": f"{code}/{rel}", "from": p} for _, rel, p in job.files]
        files += [{"name": f"{code}/{e['name']}", "text": e["text"]} for e in extra]
        files.append({"name": f"{code}/พักงาน-{code}.md", "text": why})
    else:
        p, d = x["packet"]
        if tr:
            d = {**d, "history": [*d["history"], s2_record(d, "HOLD", *tr)]}
        files = [{"name": f"{sid}/{sid}.md", "text": with_head(x["body"], x["meta"], sid)},
                 {"name": f"{sid}/พักงาน-{sid}.md", "text": why}, {"name": f"{sid}/_แฟ้มสูตร2.json", "json": d},
                 *[{"name": f"{sid}/{e['name']}", "text": e["text"]} for e in extra],
                 *[{"name": f"{sid}/{k['sheet_name']}", "text": k["sheet"]} for k in s2_takes(d) if k.get("sheet")]]
    out = {"port": "พักงาน", "files": files}
    if values:
        out["values"] = values
    return out


# ---------------------------------------------------------------- main
STEPS = {"plan": (plan_before, plan_after), "write": (write_before, write_after),
         "polish": (polish_before, polish_after), "judge": (judge_before, judge_after)}


def main() -> None:
    stage, root = sys.argv[1], Path(sys.argv[2]).resolve()
    out = root / ("_form_before.json" if stage == "before" else "_form_result.json")
    try:
        job = Job(root)
        code = judge_code(job) if job.role == "judge" else story_code(job)
        before, after = STEPS[job.role]
        if stage == "before":
            result = before(job, code)
            print(f"{job.role} · ข่าว {code} · แนบ {len(result.get('attach') or [])} ไฟล์")
        else:
            a = read_json(root / "_form_answer.json")
            result = after(job, code, a)
            print(f"{job.role} · ข่าว {code} → {result['port']} · {len(result['files'])} ไฟล์ · {result.get('note', '')}")
    except Refuse as e:
        result = {"error": str(e), "retry": True}
    except Stop as e:
        result = {"error": str(e), "retry": False}
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        result = {"error": f"{type(e).__name__}: {e}", "retry": stage == "after"}
    out.write_text(json.dumps(result, ensure_ascii=False, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
