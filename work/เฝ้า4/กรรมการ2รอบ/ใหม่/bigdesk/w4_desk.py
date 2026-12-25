"""กติกาของกลุ่ม 1 "เขียนและตรวจต้นฉบับ" ของเฝ้า 4 (AI คิดอย่างเดียว · คุณBig (เดิม คุณTop) 29 พ.ย. 2569 "ทำเลย")

ไฟล์เดียวใช้กับ 5 กล่อง รหัสกล่องบอกว่ากล่องไหนทำอะไร (BOXES):
- 1.1 บก.วางโครง    แพ็กหลักฐานจากเฝ้า 3 → แผนข่าว + หลักฐานทุกไฟล์ (คัดลอกทุกไบต์)
- 1.2 นักเขียนข่าวไทย  แผน + หลักฐาน → <รหัส>.md (หัวไฟล์และบรรทัดรหัสข่าวเขียนโดยกติกา) + หลักฐาน/
- 1.3 บก.ภาษา        ร่าง หรือฉบับที่กรรมการส่งกลับ → ฉบับเกลา + ข้อมูลประกอบ + หลักฐาน/ + ใบคะแนนรอบก่อน
- 1.4 กรรมการข่าว    ฉบับเกลา → AI ให้ระดับ 0–5 ทีละเกณฑ์ (A1–A6 B1–B9) และบอก Gatekeeper ที่เข้าเงื่อนไข
                      กติกาคิดคะแนนตามสูตรในคู่มือ (ROUND แบบ Excel · MIN(Raw Total, เพดาน)) แล้วเลือกทาง
- 3.5 กรรมการข่าว · ฉบับสูตร2   เหมือน 1.4 แต่รับแฟ้มของนักเขียนสูตร2 (packet.json) ส่งกลับไปนักเกลาสูตร2

วนกับกรรมการ (คุณTop: "เกลา >> กรรมการ ไม่ผ่าน" สามครั้ง แล้ว "ส่งลงกล่องพักพร้อมเหตุผลว่าไม่ผ่านเพราะอะไร"):
  Final Score ≥ 60 → ผ่าน · ต่ำกว่า 60 รอบที่ 1–2 → ตกQC (ท่อวนกลับไปเกลา) · รอบที่ 3 → พักงาน พร้อมคะแนนทุกรอบ
  ใบคะแนนอยู่ในชิ้นงานเป็นไฟล์ _ผลประเมิน-รอบN-<รหัส>.md (ขึ้นต้นด้วย _ กล่องรวมแพ็กจึงไม่ส่งต่อไปเฝ้า 5)

แหล่งอ้างอิงท้ายข่าว (คุณBig 30 พ.ย. 2569 ลองที่กรุ๊ป 1B ก่อน): เนื้อข่าวไม่มีลิงก์และไม่เอ่ยชื่อสื่อที่นำข่าวมาลง
  นักเขียนตอบช่อง แหล่งอ้างอิง แยก กติกาต่อเป็น **แหล่งอ้างอิง** + รายการลิงก์ท้ายข่าว (ลิงก์ต้องมีในหลักฐาน)
  บก.ภาษา ส่งบทความทั้งชิ้นพร้อมรายการนั้น กติกาตรวจแบบเดียวกัน (check_article · split_refs · tidy_refs)
"""
import datetime
import difflib
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

BOXES = {"b_y3ejkg0e4": "plan", "b_1fvi330e4": "write", "b_0czvf90e4": "polish", "b_q4ump70e4": "judge",
         "b_w4judge2": "judge",
         # กรุ๊ป Big (สำเนาของกรุ๊ป 1 · คุณBig 30 พ.ย. 2569)
         "b_8ylhmdgqf": "write", "b_ieigvzgqf": "polish", "b_wkp89cgqf": "judge"}
ROUNDS = 2        # การตัดสินของกรรมการต่อหนึ่งข่าว (คุณTop 1 ธ.ค. 2569 บ่าย: "1 รอบ" = ส่งกลับให้เขียนใหม่ 1 ครั้ง กรรมการจึงตัดสิน 2 ครั้ง แล้วเลือกฉบับดีสุด) · ไฟล์นี้ใช้แค่คำบอกงาน Big 1.3 ตัวตัดสินอยู่ที่ Big 1.4
PASS_SCORE = Decimal(60)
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
            raise Stop(f"กติกานี้ใช้กับกล่องของกลุ่มเขียนเฝ้า 4 เท่านั้น (ได้ {self.info.get('box_id')})")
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
    """house rules that send the answer back (style points are in style_issues and never stop a job)"""
    bad = []
    if not body.startswith("# ") or body.startswith("## "):
        bad.append("บทความต้องขึ้นต้นด้วยพาดหัว H1 บรรทัดเดียว (# ...)")
    if "ซึ่ง" in body.split("\n", 1)[0]:  # คุณBig 30 พ.ย.: พาดหัวเป็นท่อนสั้น ไม่ซ้อนประโยค
        bad.append("พาดหัวห้ามมีประโยคซ้อน \"ซึ่ง…\" เขียนเป็นท่อนสั้นเรียงกัน: ใครทำอะไร → ตัวเลขหลัก → ผล ตัวเลขอยู่ติดกับสิ่งที่มันวัด")
    if need_keypoints and "KEY POINTS" not in body.upper():
        bad.append("บทความต้องมีส่วน KEY POINTS")
    if re.search(r"\]\((?!https?://)[^)]*\)|หลักฐาน/|ข้อมูลดิบ/|ผลเจาะ-|ผลคัดหลักฐาน-", body):
        bad.append("บทความห้ามมีชื่อไฟล์หรือลิงก์แฟ้มภายใน (เช่น หลักฐาน/… ผลเจาะ-…) ใช้ได้เฉพาะลิงก์ https ของแหล่งสาธารณะ")
    main, refs, odd = split_refs(body)
    if URL.search(main) or re.search(r"\]\(", main):
        bad.append("เนื้อข่าวห้ามมีลิงก์ ย้ายลิงก์ทุกตัวไปไว้ในรายการ แหล่งอ้างอิง ท้ายข่าว")
    named = sorted({m.group(0) for m in MEDIA.finditer(main)})
    if named:
        bad.append("เนื้อข่าวห้ามเอ่ยชื่อสื่อหรือเว็บข่าวที่นำข่าวมาลง (" + ", ".join(named) + ") ให้เล่าเหตุการณ์และอ้างผู้พูด"
                   " หน่วยงาน หรือเอกสารต้นทางตัวจริงแทน ส่วนลิงก์ของสื่อให้อยู่ในรายการ แหล่งอ้างอิง ท้ายข่าวเท่านั้น")
    if need_keypoints:
        lead = main.split("\n", 1)[1] if "\n" in main else ""
        lead = re.sub(r"^\*\*รหัสข่าว:\*\*.*$", "", lead.split("**KEY POINTS**")[0], flags=re.M).strip()
        if len(lead) < 80:
            bad.append("บทความต้องมีลีดหนึ่งหรือสองย่อหน้าระหว่างพาดหัวกับ **KEY POINTS** (ลำดับ: พาดหัว → ลีด → KEY POINTS → เนื้อข่าว)")
        if re.search(r"ซึ่ง(?:มี)?(?:มูลค่า|อยู่ที่)", lead):  # round 12: "…เพิ่มเป้าหมายการค้า ซึ่งมีมูลค่า 24,000…" reads as the new target
            bad.append("ลีดห้ามต่อตัวเลขด้วย \"ซึ่งมีมูลค่า…/ซึ่งอยู่ที่…\" เพราะอ่านแล้วไม่รู้ว่าตัวเลขเป็นของอะไร ให้ตัวเลขอยู่ติดกับสิ่งที่มันวัด เช่น \"หลังมูลค่าการค้าไทย–เวียดนามอยู่ที่ …\"")
    told = unquoted(main)  # a direct quote is the speaker's words, never sent back (CC r3 S1)
    said = [m for m in PROCESS.finditer(told)]
    if said:
        where = " · ".join(dict.fromkeys(f"\"…{told[max(0, m.start() - 50):m.end() + 40].strip()}…\"" for m in said[:4]))
        bad.append("บทความห้ามพูดถึงการตรวจหลักฐานของกองข่าว ตัดวลีเหล่านี้ทิ้ง: " + where
                   + " · จบประโยคที่สถานะที่ต้นทางบอก เช่น \"…อยู่ระหว่างคัดเลือกผู้ดำเนินโครงการ\" ไม่ต่อท้ายว่ายังไม่ได้ระบุอะไร")
    empty = sorted({m.group(0) for m in EMPTY.finditer(told)})
    if empty:
        bad.append("ตัดประโยคที่พูดถึงตัวบทความหรือสรุปลอย ๆ โดยไม่ให้ข้อเท็จจริงใหม่ (" + ", ".join(empty) + ")"
                   " จบย่อหน้าด้วยข้อเท็จจริง ขั้นต่อไป หรือสิ่งที่เรื่องนี้หมายถึงสำหรับคนอ่าน")
    twice = []  # the same "says" word twice close together (คุณBig 30 พ.ย.: "ระบุว่า สองรอบติดใกล้ ๆ กันไม่ควรทำ")
    for w in SAYS:  # every close pair in one message, so one retry can fix them all (CC r3 S3)
        hits = [m.start() for m in re.finditer(w, main)]
        for a, b in zip(hits, hits[1:]):
            if b - a <= NEAR and not re.search(r"\n\s*\n\s*(?:#|\*\*KEY POINTS)", main[a:b]):
                twice.append(f"\"…{main[max(0, a - 20):b + len(w) + 20].strip()}…\"")
    if twice:
        bad.append("คำบอกที่มาซ้ำใกล้กัน ให้รวมเป็นประโยคเดียวหรือเปลี่ยนโครงประโยค แก้ทุกจุดในรอบเดียว: " + " · ".join(twice[:5]))
    if odd:
        bad.append(f"บรรทัดนี้ใต้หัวข้อ แหล่งอ้างอิง ไม่ใช่รูปแบบ - [ชื่อเอกสาร](https://…): {odd[:200]} · ใต้หัวข้อนี้มีได้เฉพาะรายการลิงก์ ข้อละบรรทัด")
    elif not refs:
        bad.append("ท้ายข่าวต้องมีรายการ แหล่งอ้างอิง อย่างน้อย 1 รายการ: บรรทัด **แหล่งอ้างอิง** แล้วตามด้วย"
                   " - [ชื่อเอกสาร](https://…) ข้อละบรรทัด ไม่มีข้อความอื่นใต้หัวข้อนี้ ใช้ลิงก์ของแหล่งสาธารณะที่ใช้จริง")
    if len(main) < 500:  # คุณBig 30 พ.ย.: ไม่มีขั้นต่ำ (ขั้นต่ำเดิมทำให้เล่าซ้ำ) เหลือไว้กันข่าวว่างหรือขาดครึ่ง
        bad.append(f"บทความสั้นผิดปกติ ({len(main)} ตัวอักษร ไม่นับแหล่งอ้างอิง) ตรวจว่าเนื้อข่าวครบ")
    return bad


# คุณBig 30 พ.ย. 2569: เนื้อข่าวไม่เอ่ยชื่อสื่อที่นำข่าวมาลงและไม่ฝังลิงก์ อ้างอิงไว้ท้ายข่าวที่เดียว
# (กรุ๊ป 1B เป็นที่ลองก่อน แบบเดียวกับกรุ๊ป 3 สูตร2 ที่ต่อ "แหล่งที่ตรวจ" ท้ายข่าว)
REF_TITLE = "แหล่งอ้างอิง"
REF_HEAD = re.compile(r"^[ \t]*(?:#{1,6}[ \t]*|\*\*[ \t]*)?แหล่ง(?:อ้างอิง|ที่มา|ที่ตรวจ)(?:[ \t]*\*\*)?[ \t]*:?[ \t]*$", re.M)
REF_ITEM = re.compile(r"^[ \t]*(?:[-*•]|\d+[.)])[ \t]+\[([^\]\n]+)\]\((https?://[^\s)]+)\)[ \t.,;]*$")
# Media that carry news to us (not the people or bodies the news is about): the body must not tell the story through them.
# Latin names: any case, not inside a longer Latin word (Thai text has no spaces, so \b is not used).
# Kept out on purpose (CC r1 ข้อ 3): index names (Bloomberg Dollar…, Nikkei 225), polls (Reuters/Ipsos),
# สำนักข่าวกรอง (a state body), ไทยรัฐบาล/ไทยรัฐสภา…, มติชนะ, สื่อสาร…
_L, _R = r"(?<![A-Za-z])", r"(?![A-Za-z0-9])"
MEDIA = re.compile(
    rf"(?i:{_L}(?:ryt9|InfoQuest|Thai\s?PBS|CNBC|BBC|AFP|PPTV|Kyodo|Xinhua|Bangkok\s?Post|Financial\s?Times|"
    rf"Wall\s?Street\s?Journal){_R}|{_L}Reuters{_R}(?!/)|"
    rf"{_L}Bloomberg{_R}(?![ \t]*(?:Dollar|Commodity|Barclays|Index|Billionaires|Intelligence|ดอลลาร์|ดัชนี)))|"
    rf"{_L}The\s?Standard{_R}|"
    r"อินโฟเควสท์|ไทยพีบีเอส|รอยเตอร์(?!/)|บลูมเบิร์ก(?![ \t]*(?:ดอลลาร์|คอมโมดิตี้|ดัชนี))|เอเอฟพี|ซินหัว|เกียวโด|บางกอกโพสต์|"
    r"ประชาชาติธุรกิจ|กรุงเทพธุรกิจ|ฐานเศรษฐกิจ|ข่าวหุ้น(?!กู้)|ทันหุ้น|ข่าวสด(?!ใส|ชื่น)|ผู้จัดการออนไลน์|มติชน(?!ะ)|"
    r"ไทยรัฐ(?!บาล|สภา|วิสาหกิจ|มนตรี|ธรรมนูญ)|สำนักข่าว(?!กรอง)|สื่อ(?!สาร|สังคม|โซเชียล|ออนไลน์)\S{0,12}?(?:รายงาน|ระบุ|อ้างว่า|อ้างอิงว่า)")


# คุณBig 30 พ.ย. 2569: งานตรวจหลักฐานเป็นงานหลังบ้าน บทความเล่าเฉพาะสิ่งที่รู้ ไม่บอกว่ายังไม่รู้อะไร
# PROCESS = only the newsroom's own back-office talk: sent back. GAP = words that are gap talk in our drafts but can be
# the news itself (a court's evidence, talks "ยังสรุปไม่ได้", an auditor "ตรวจสอบไม่ได้"): a note to the editor (CC r3 S1)
# (CC r3 fix 1 F2: "ผลคัดเลือก", "ผลเจาะหลุม", "แผนข่าวสาร", an agency's "ยังไม่พบหลักฐาน" were refused; all the gap
# talk in our real drafts is caught by the narrow forms alone)
PROCESS = re.compile(r"หลักฐาน(?:ที่ตรวจ|ชุดนี้)|หลักฐาน(?:ไม่ได้|ยังไม่)(?:ยืนยัน|ระบุ)|ข้อมูลที่ตรวจ|ชุดที่ตรวจ|"
                     r"ยังไม่พบประกาศ|ผลคัดหลักฐาน(?!-)|ผลเจาะ(?!-|หลุม|สำรวจ|น้ำ|บ่อ)|แผนข่าว(?!-|สาร)")
GAP = re.compile(r"ไม่ได้ยืนยันว่า|ยังยืนยันไม่ได้|ยังสรุปไม่ได้|ตรวจสอบไม่ได้|ไม่ได้ระบุ|ยังไม่มี(?:ประกาศ|รายละเอียด|ข้อมูล)|"
                 r"ยังไม่พบ(?:หลักฐาน|ข้อมูล|เอกสาร)|หลักฐานไม่พบ")


def unquoted(text: str) -> str:
    """the text with blockquote lines (> …) and “…” / "…" quotes blanked out, same length (offsets still match)"""
    text = re.sub(r"(?m)^[ \t]*>.*$", lambda m: " " * len(m.group(0)), text)
    return re.sub(r"“[^”\n]{1,400}”|\"[^\"\n]{1,400}\"", lambda m: " " * len(m.group(0)), text)
# ประโยคที่พูดถึงตัวบทความเอง ไม่ให้ข้อเท็จจริง (รอบทดลอง 4–5 ของ 12860056)
EMPTY = re.compile(r"เป็นบริบทของ|ตามข้อมูลของหน่วยงานที่เกี่ยวข้อง|มีสถานะตามที่หน่วยงานระบุ|เป็นข้อมูลเกี่ยวกับ|"
                   r"ประเด็นเหล่านี้เป็น|เป็นคนละโครงการและมีสถานะ|ไม่ได้อยู่ในรายละเอียด|"
                   r"เป็นข้อมูล(?:ความคืบหน้า)?(?:ของโครงการ)?ตามที่|(?m:ตามที่หน่วยงาน(?:เผยแพร่|ระบุ)\s*$)")
# คำที่คุณBig ให้เปลี่ยน (คำราชการหรือคำแปลตรงตัว → คำที่คนอ่านใช้)
# กติกาเปลี่ยนให้เอง (AI หลุดกลับไปใช้คำในหลักฐานซ้ำ ๆ: รอบทดลอง 3 ของ 12860056 ถูกตีกลับครบ 3 ครั้ง)
# only the owner's exact case: a bare "ผู้เดินทาง" can be a commuter, a migrant worker or a business traveller,
# so it is a note to the editor in JARGON, never swapped by the rules (CC r3 B1)
PLAIN = {r"(?:ผู้|นัก)เดินทาง(?:ชาว|จาก)ไทย(?!แลนด์)|(?:ผู้|นัก)เดินทางไทย(?!แลนด์)": "นักท่องเที่ยวชาวไทย"}
# คำบอกที่มาที่ห้ามซ้ำใกล้กัน (ภายใน NEAR ตัวอักษร ≈ ประโยคเดียวกันหรือประโยคติดกัน)
SAYS = ("ระบุว่า", "กล่าวว่า", "เปิดเผยว่า", "รายงานว่า", "แถลงว่า")
NEAR = 150
SAYS_MAX = 2  # "ระบุ" anywhere in the story, any form


def style_issues(body: str) -> list[str]:
    """style points the editor fixes, never a reason to send an answer back (12860056 round 13: the writer was refused
    3 times over bold and "ระบุ" and the job stopped). The writer's are handed to the editor in its prompt."""
    main = kp_heading(split_refs(body)[0])
    out = []
    under = re.sub(r"\A\s*(?:[-*•] .*\n*)+", "", main.split("**KEY POINTS**", 1)[-1])
    # one bold per ## section: (title, text) pairs; the text before the first ## has no title
    pieces = re.split(r"^(## .*)$", under, flags=re.M)
    sections = [("", pieces[0])] + [(pieces[i][3:].strip(), pieces[i + 1]) for i in range(1, len(pieces) - 1, 2)]
    lacking = [t or "ก่อนหัวข้อแรก" for t, p in sections if p.strip() and not re.search(r"\*\*[^*\n]+\*\*", p)]
    if lacking:
        out.append("เน้นคำสำคัญด้วยตัวหนา **…** ในเนื้อข่าว หัวข้อละอย่างน้อย 1 จุด ยังขาดที่หัวข้อ: "
                   + " · ".join(f"\"{t}\"" for t in lacking) + " เช่น ตัวเลขหลัก ชื่อมาตรการ วันที่มีผล สถานะสำคัญ ไม่ทำตัวหนาทั้งประโยค")
    gaps = sorted({m.group(0) for m in GAP.finditer(unquoted(main))})
    if gaps:  # CC r3 S1: a refusal before, now the editor decides (keep it when the source itself gives that status)
        out.append("วลีที่มักเป็นการบอกว่ายังไม่รู้อะไร: " + " · ".join(f"\"{g}\"" for g in gaps)
                   + " ถ้าเป็นช่องว่างของหลักฐาน ให้ตัดทิ้ง ถ้าต้นทางบอกเองว่าเป็นสถานะของเรื่อง (เช่น การเจรจายังสรุปไม่ได้) เก็บไว้ได้")
    n_says = len(re.findall("ระบุ", main))  # 12860055: "รัฐบาลระบุ" ×3 far apart slipped past NEAR (คุณBig 30 พ.ย.)
    if n_says > SAYS_MAX:
        out.append(f"ใช้คำว่า \"ระบุ\" {n_says} ครั้ง (ได้ไม่เกิน {SAYS_MAX}) ให้เปลี่ยนเป็นกริยาที่บอกการกระทำจริง"
                   " เช่น \"กำหนด\" \"ตั้ง\" \"เปิดเผย\" หรือรวมประโยค")
    hard = [f"\"{m.group(0)}\" → \"{easy}\"" for p, easy in JARGON.items() for m in [re.search(p, main)] if m]
    if hard:  # the manual lists these, the AI still copied them from the source (12860055 round 17)
        out.append("ศัพท์ที่คนอ่านต้องตีความ ถ้าความหมายตรงกับคำง่ายนี้ ให้เปลี่ยนทุกจุด ถ้าไม่ตรง ให้อธิบายสั้น ๆ ด้วยคำของคนอ่าน: "
                   + " · ".join(hard))
    if "**KEY POINTS**" in main:  # a lead paragraph told again in the story
        top, rest = main.split("**KEY POINTS**", 1)
        leads = [p.strip() for p in top.split("\n\n")[1:] if len(p.strip()) >= 80 and not p.startswith("**รหัสข่าว")]
        paras = [p.strip() for p in rest.split("\n\n") if len(p.strip()) >= 80 and not p.lstrip().startswith(("#", "-", "1."))]
        again = [b for a in leads for b in paras if difflib.SequenceMatcher(None, a, b).ratio() >= SAME]
        if again:
            out.append("ย่อหน้านี้ในเนื้อข่าวเล่าซ้ำกับลีด ให้ตัดหรือเหลือเฉพาะรายละเอียดใหม่: \"" + again[0][:80] + "…\"")
    filler = sorted({m.group(0) for m in FILLER.finditer(main)})
    if filler:  # คุณBig 30 พ.ย. ข่าวรถไฟ: "เขียนอธิบายยาวไปและอ่านเข้าใจยาก"
        out.append("ตัดวลีที่ไม่ให้ข้อมูลหรือคำสวยที่ใช้ได้กับทุกข่าว: " + " · ".join(f"\"{f}\"" for f in filler))
    return out


# official words → what is really done (คุณBig 30 พ.ย. 2569: "ผมคนไทยยังอ่านไม่เข้าใจเลย") · add a pair when the owner flags one
# keys are regexes, as narrow as the case the owner flagged (CC r3 S4: "จัดสรรสิทธิ" alone hit share-rights news)
JARGON = {
    r"บาท\s*ต่อ\s*(?:คัน|ตัน|ขบวน)\s*[-–]\s*(?:กิโลเมตร|กม\.?)": "คันละ … บาทต่อกิโลเมตร (ตันละ … / ขบวนละ … ตามหน่วย)",
    r"ความจุทาง": "จำนวนขบวนที่รางรับได้",
    r"เอกสารโครงข่าย(?:ราง)?": "เอกสารบอกค่าใช้รางและเงื่อนไขการขอใช้ราง (ครั้งแรกเขียนเต็ม ครั้งต่อไปใช้ \"เอกสารฉบับนี้\")",
    r"จัดสรรสิทธิ(?:ใน|การ)?(?:เส้นทาง|การเดินรถ)": "เลือกว่าจะเปิดเส้นทางไหนให้เอกชน",
    r"ห่วงโซ่อุปทาน": "การผลิตและส่งสินค้าร่วมกัน",
    r"ขีดความสามารถในการแข่งขัน": "ความสามารถในการแข่งขัน (บอกทิศทางขึ้นหรือลงตามต้นทาง)",
    r"(?<!นัก)ผู้เดินทาง(?!ชาว|จาก|ไทย)": "ถ้าหมายถึงคนไปเที่ยว ใช้ \"นักท่องเที่ยว\" ถ้าเป็นคนเดินทางทั่วไป แรงงาน หรือคนเดินทางไปทำงาน คงคำเดิม",
}
SAME = 0.5  # how alike a lead paragraph and a story paragraph are before it counts as told twice

# phrases that tell the reader nothing: style_issues hands them to the editor (never a refusal)
FILLER = re.compile(r"ตามแผนที่(?:รัฐบาล)?รายงาน(?:ไว้)?(?:\s*(?:ณ|เมื่อ)(?:วันที่)?\s*[0-9]{1,2}\s*\S+\s*[0-9]{4})?"
                    r"|โปร่งใส\s*(?:และ)?\s*เป็นธรรม|ตามกำหนดการที่รายงาน")


def plain_words(text: str) -> str:
    """คำราชการ/คำแปลตรงตัว → คำที่คนอ่านใช้ (ตามลำดับใน PLAIN: แบบยาวก่อน)"""
    for p, w in PLAIN.items():
        text = re.sub(p, w, text)
    return text


def split_refs(body: str):
    """(article before the reference list, [(title, url)] or None when there is no list, first odd line or "")
    The list is the last 'แหล่งอ้างอิง' heading and the link lines under it, to the end of the article.
    A line under it that is not a link line comes back as `odd` (the check names that line, not the whole article)."""
    heads = list(REF_HEAD.finditer(body))
    if not heads:
        return body.strip(), None, ""
    h = heads[-1]
    items = []
    for line in body[h.end():].strip("\n").split("\n"):
        if not line.strip():
            continue
        m = REF_ITEM.match(line)
        if not m:
            return head_off(body[:h.start()]), None, line.strip()
        items.append((" ".join(m.group(1).split()), m.group(2).rstrip(".,;:")))
    return head_off(body[:h.start()]), items, ""


def head_off(main: str) -> str:
    """the part above the list, without empty 'แหล่งอ้างอิง' heading lines left at its end (CC r2 ข้อ A)"""
    lines = main.rstrip().split("\n")
    while lines and (not lines[-1].strip() or REF_HEAD.fullmatch(lines[-1])):
        lines.pop()
    return "\n".join(lines).strip()


def ref_block(items) -> str:
    """'**แหล่งอ้างอิง**' + one line per link (each link once, in the given order)
    [ ] in a title would break the link line, so they become ( ) (CC r1 ข้อ 1)."""
    seen, lines = set(), []
    for title, url in items:
        if url in seen:
            continue
        seen.add(url)
        title = (title or url).replace("[", "(").replace("]", ")")
        lines.append(f"- [{title}]({url})")
    return f"**{REF_TITLE}**\n\n" + "\n".join(lines)


def tidy_refs(body: str, job: "Job", code: str) -> str:
    """the article with its reference list rewritten as one clean block · Refuse a link that is not in the evidence"""
    main, refs, _ = split_refs(body)
    if not refs:
        return plain_words(body.strip())
    main = plain_words(main)
    good = evidence_links(job, code)
    off = [u for _, u in refs if u not in good]
    if off:
        raise Refuse("ลิงก์ในแหล่งอ้างอิงต้องเป็นลิงก์ที่มีอยู่ในหลักฐานของข่าวนี้ทุกตัวอักษร ตัวนี้ไม่พบ: " + " · ".join(u[:160] for u in off))
    return main + "\n\n" + ref_block(refs)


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


def report(t: dict, r: dict, title: str, sid: str, rnd: int, was: list[str]) -> str:
    sp = r.get("story_profile") or {}
    x = r.get("x_factor") or {}
    esc = lambda s: " ".join(str(s or "").split()).replace("|", "\\|")
    head = f"[{label(t['final'])}]{title}"
    lines = [f"# {head} — ผลประเมิน", "", f"**รหัสข่าว:** {sid} · รอบที่ {rnd} จาก {ROUNDS} · "
             + ("**PASS**" if t["pass"] else "**ไม่ผ่าน**") + f" · Final Score {label(t['final'])}/100 · {t['grade']}", ""]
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
              f"- ผล: {'PASS' if t['pass'] else 'ไม่ผ่าน'} (เกณฑ์ผ่าน Final Score ตั้งแต่ 60)",
              "", "## 4. ข้อสรุปการประเมิน", "",
              f"- **Top Strength:** {esc(r.get('top_strength'))}", f"- **Biggest Weakness:** {esc(r.get('biggest_weakness'))}",
              f"- **Priority Fix:** {esc(r.get('priority_fix'))}", "", "## 5. ข้อจำกัดการตรวจ", "",
              esc(r.get("ข้อจำกัดการตรวจ")) or "ไม่มี", "",
              "---", "คะแนนรายข้อ ผลรวม เพดาน และผลผ่าน คิดโดยกติกาของกล่องตามสูตรในคู่มือ จากระดับ 0–5 ที่กรรมการให้", ""]
    return "\n".join(lines)


def judge_notes(t: dict, r: dict) -> dict:
    """what goes back to the polisher: the weakest criteria with their fixes, the gatekeepers, the priority fix"""
    weak = sorted(t["rows"], key=lambda x: (x["score"] / x["max"], x["id"]))[:6]
    return {"Final Score": label(t["final"]), "Grade": t["grade"],
            "Priority Fix": r.get("priority_fix"), "Biggest Weakness": r.get("biggest_weakness"),
            "Gatekeeper ที่ทำให้ถูกเพดาน": [f"{g} เพดาน {c}: {w}" for g, c, w in t["gates"]],
            "เกณฑ์ที่คะแนนต่ำสุด": [{"เกณฑ์": f"{x['id']} {x['name']}", "ระดับ": x["level"], "เหตุผล": x["evidence"],
                                    "วิธีแก้": x["fix"]} for x in weak]}


# ---------------------------------------------------------------- 1.1 บก.วางโครง
# The AI answers one field per section; the rules write every heading, the story's info (from ใบงาน) and the file
# index, so a plan cannot carry a wrong heading, the info twice, or an index of paths the writer never sees.
PLAN_TEXT = ("แกนข่าวและคำถามที่ต้องตอบ", "ลำดับการเล่าที่เสนอ", "สาระประกอบที่เลือกใช้ได้", "ข้อเสนอพาดหัวหรือรูปแบบ",
             "ขอบเขตที่ยังสรุปไม่ได้")
PLAN_MUST = ("ผู้อ่านหลัก", "แกนข่าวและคำถามที่ต้องตอบ", "ลำดับการเล่าที่เสนอ", "ขอบเขตที่ยังสรุปไม่ได้")
ITEM_KEYS = ("ประเด็น", "สาระและเงื่อนไขการใช้", "หลักฐาน")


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
            f"- ผู้อ่านหลัก: {one(r.get('ผู้อ่านหลัก'))}", *([f"- วันสำคัญ: {one(r['วันสำคัญ'])}"] if one(r.get("วันสำคัญ")) else []),
            "- ความยาวเป้าหมาย: 400–600 คำ"]
    items = [f"{i}. **{one(x.get('ประเด็น')).strip('*')}** — {one(x.get('สาระและเงื่อนไขการใช้'))} หลักฐาน: {one(x.get('หลักฐาน'))}"
             for i, x in enumerate(r.get("ประเด็นบังคับ") or [], 1)]
    sec = lambda title, body: [f"## {title}", "", body or "ไม่มี", ""]
    return "\n".join([*sec("ข้อมูลประจำข่าวและผู้อ่านหลัก", "\n".join(info)),
                      *sec("แกนข่าวและคำถามที่ต้องตอบ", plan_tidy(r.get("แกนข่าวและคำถามที่ต้องตอบ"))),
                      *sec("ประเด็นบังคับ", "\n".join(items)),
                      *[ln for t in PLAN_TEXT[1:] for ln in sec(t, plan_tidy(r.get(t)))]])


def plan_before(job: Job, code: str) -> dict:
    miss = [n for n in ("ผลคัดหลักฐาน", "ผลเจาะ") if not job.find(rf"{n}-{re.escape(code)}\.md")]
    out = {"attach": evidence_paths(job, skip_old=False)}
    if miss:
        out["prompt"] = f"แพ็กนี้ไม่มี {' และ '.join(miss)} กติกาของกล่องจะพักงานเอง ให้ตอบแบบฟอร์มสั้น ๆ"
    return out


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
        if empty:
            raise Refuse("แผนข่าวยังว่าง: " + ", ".join(empty))
        body = plan_text(r, meta, code)
        if len(body) < 1200:
            raise Refuse(f"แผนข่าวสั้นเกินไป ({len(body)} ตัวอักษร)")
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
    # กรุ๊ป Big (เจ้าของงาน 30 พ.ย. 2569: แผนของ 0.1 เป็นแค่ไอเดีย): ข่าวต้นทางมาก่อน แผนข่าวอยู่ท้ายสุด
    # รอบทดลอง 1–6 ของ 12860056 แผนที่อ่านก่อนพาให้ตั้งแกนจาก QR ปี 2564 แทนเหตุการณ์ของวันนั้น
    paths = evidence_paths(job)
    first = lambda p: (0 if Path(p).name.startswith("ryt9-") else 2 if Path(p).name.startswith("แผนข่าว-") else 1)
    out = {"attach": sorted(paths, key=first)}
    if not job.find(rf"แผนข่าว-{re.escape(code)}\.md"):
        out["prompt"] = "ขาเข้าไม่มีแผนข่าว กติกาของกล่องจะพักงานเอง ให้ตอบแบบฟอร์มสั้น ๆ"
    else:
        out["prompt"] = ("งานรอบนี้: อ่านข่าวต้นทาง (ryt9-…) ไฟล์แรกก่อน ตั้งพาดหัวและลีดจากเหตุการณ์และตัวเลขหลักในย่อหน้าแรกของข่าวต้นทาง "
                         "แผนข่าวแนบไว้ท้ายสุดเป็นไอเดีย ปรับหรือทิ้งได้ทุกส่วน") + rate_examples(job)
    return out


# a rate per vehicle/tonne per km ("46.02 บาทต่อคัน-กิโลเมตร"): the rules work out one easy example for the reader
# (คุณBig 30 พ.ย. 2569: "1 คัน พอ"), so the AI does not skip it or multiply wrong
RATE = re.compile(r"(?<![0-9.,])([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]+)?|[0-9]{1,5}(?:\.[0-9]+)?)\s*บาท\s*ต่อ\s*"  # ≤5 digits without commas: "ปี256946.02บาท" is a year + rate
                  r"(คัน|ตัน|ขบวน)\s*(?:[-–]|ต่อ)\s*(?:กิโลเมตร|กม\.?)")
VERB = {"คัน": "วิ่ง", "ขบวน": "วิ่ง", "ตัน": "ขนส่ง"}  # CC r3: "1 ตัน วิ่ง" reads oddly


def rate_examples(job: Job) -> str:
    src = next((p for _, rel, p in job.files if Path(rel).name.startswith("ryt9-")), None)
    if not src:
        return ""
    text = job.text(src)
    seen, lines = set(), []
    for m in RATE.finditer(text):
        if re.search(r"[0-9]\s*(?:บาท\s*)?(?:[-–]|(?:ไป)?(?:จน)?ถึง)\s*$", text[max(0, m.start() - 16):m.start()]):
            continue  # the top of a range ("7.38-46.02 บาท…"); a bullet "- 46.02 บาท…" is not a range (CC r3 S5, N3)
        rate, unit = Decimal(m.group(1).replace(",", "")), m.group(2)
        if (rate, unit) in seen:
            continue
        seen.add((rate, unit))
        shown = f"{(rate * 100).normalize():,f}"  # exact: no rounding (CC r3 S5: 0.12345 → 12.345, not 12.34)
        lines.append(f"- {m.group(1)} บาทต่อ{unit}-กิโลเมตร → 1 {unit} {VERB[unit]} 100 กิโลเมตร จ่าย {shown} บาท"
                     f" (เขียนอัตราว่า \"{unit}ละ {m.group(1)} บาทต่อกิโลเมตร\")")
    if not lines:
        return ""
    return ("\nตัวอย่างคิดเลขที่กติกาของกล่องคิดไว้ให้แล้ว ใส่ในเนื้อข่าวอย่างน้อยหนึ่งตัวอย่าง (อัตราที่เป็นแกนข่าว) ใช้ตัวเลขนี้ตามตัวอักษร"
            " และบอกว่าคิดจากอัตรานี้:\n" + "\n".join(lines[:4]))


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
    body = tidy_refs(fix_links(draft_text(r), job, code), job, code)
    bad = check_article(body, need_keypoints=True)
    if bad:
        raise Refuse(" · ".join(bad))
    return {"port": "ร่าง", "files": [{"name": f"{code}/{code}.md", "text": with_head(body, meta, code)}] + keep}


# The writer answers headline, lead, KEY POINTS and body apart; the rules put the article together, so the KEY POINTS
# part cannot be left out (a live run of 29 Nov lost one try and 33k tokens to a draft that went lead → H2).
KP_HEAD = re.compile(r"^\s*(?:#+\s*|\*\*\s*)?KEY\s*POINTS\s*(?:\*\*)?\s*:?\s*$", re.I | re.M)
# the heading line only (spaces and tabs, never \s: \s eats the blank lines around it and glued KEY POINTS to the lead, r19)
KP_LINE = re.compile(r"^[ \t]*(?:#+[ \t]*|\*\*[ \t]*)?KEY[ \t]*POINTS[ \t]*(?:\*\*)?[ \t]*:?[ \t]*$", re.I | re.M)


def kp_heading(text: str) -> str:
    """the first KEY POINTS heading written as **KEY POINTS**, with a blank line before and after it (CC r3 S2)"""
    m = KP_LINE.search(text)
    if not m:
        return text
    return text[:m.start()].rstrip() + "\n\n**KEY POINTS**\n\n" + text[m.end():].lstrip("\n")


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
    refs = [(" ".join(str(x.get("ชื่อ") or "").split()), str(x.get("url") or "").strip())
            for x in r.get("แหล่งอ้างอิง") or [] if isinstance(x, dict)]
    refs = [(t, u) for t, u in refs if u]
    main, more, odd = split_refs(body)                                       # a list written again in the body (CC r1 ข้อ 5)
    if more and not odd:
        body, refs = main, more + refs
    if not refs:
        raise Refuse("ช่อง แหล่งอ้างอิง ต้องมีอย่างน้อย 1 รายการ: ชื่อเอกสารหรือข่าวต้นทาง และลิงก์ https จากหลักฐานที่ใช้จริง")
    if any(not re.fullmatch(r"https?://\S+", u) for _, u in refs):
        raise Refuse("ช่อง url ของ แหล่งอ้างอิง ต้องเป็นลิงก์ https เดี่ยว ๆ คัดลอกจากหลักฐานทุกตัวอักษร")
    return "\n\n".join([f"# {title}", lead, "**KEY POINTS**", "\n".join(f"- {p}" for p in points), body, ref_block(refs)])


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
    style = style_issues(strip_front(job.text(art)))
    tell = ("\nจุดที่ต้องเกลาเพิ่มในบทความนี้ (กติกาของกล่องตรวจพบ): " + " · ".join(style)) if style else ""
    if sheets:
        attach = [sheets[-1][2], art, *([notes] if notes else []), *attach[1:]]
        # คุณTop 30 พ.ย. 2569: กรรมการส่งทุกข่าวกลับจนครบรอบ ไม่ว่าจะได้กี่คะแนน แล้วเลือกฉบับดีสุด (1 ธ.ค.: ROUNDS = 2)
        m = re.search(r"Final Score ([0-9.]+)/100", job.text(sheets[-1][2]))
        prompt = (f"งานรอบนี้: แก้ตามผลประเมินของกรรมการข่าวรอบที่ {sheets[-1][0]} จาก {ROUNDS} (ไฟล์ {sheets[-1][1]}) "
                  f"ซึ่งให้ {m.group(1) if m else '?'} คะแนน กรรมการส่งทุกข่าวกลับมาจนครบ {ROUNDS} รอบไม่ว่าจะได้กี่คะแนน "
                  "รอบนี้ทำให้ได้คะแนนเพิ่ม ดูหัวข้อ \"แก้ตามกรรมการ\" ในคู่มือ และ \"ทางเพิ่มคะแนนรอบหน้า\" ในใบคะแนน")
    else:
        prompt = "งานรอบนี้: เกลาร่างของนักเขียนตามคู่มือ"
    return {"attach": attach, "prompt": prompt + tell + rate_examples(job)}


def polish_after(job: Job, code: str, a: dict) -> dict:
    r, port = a["record"], a["port"]
    art = article_in(job, code)
    meta = meta_of(job, code)
    sheets = reports_in(job)
    keep = [{"name": f"{code}/{rel}", "from": p} for _, rel, p in job.files
            # _ฉบับรอบN: the article as the judge scored it that round (it picks the best after round 3)
            if rel.startswith("หลักฐาน/") or re.fullmatch(r"_(?:ผลประเมิน-รอบ|ฉบับรอบ)\d+-.+\.md", rel)]
    old_notes = job.find(r"ข้อมูลประกอบ\.md")
    notes = own = str(r.get("ข้อมูลประกอบ") or "").strip()  # `own`: the length check is on the editor's text only (CC r3 F4)
    if old_notes:
        notes += "\n\n## บันทึกรอบก่อน\n\n" + re.sub(r"\A#[^\n]*\n+", "", job.text(old_notes).strip())
    if port == "พักงาน":
        why = str(r.get("เหตุผลที่พักงาน") or "").strip()
        if len(why) < 20:
            raise Refuse("พักงานต้องบอกรหัสข่าว ข้อความที่มีปัญหา และตำแหน่งหลักฐานที่ตรวจได้")
        return {"port": "พักงาน", "files": keep + [{"name": f"{code}/{code}.md", "from": art},
                                                       {"name": f"{code}/พักงาน-{code}.md", "text": f"# พักงาน — บก.ภาษา — ข่าว {code}\n\n{why}\n"}]}
    body = tidy_refs(fix_links(article_body(str(r.get("บทความ") or "")), job, code), job, code)
    body = kp_heading(body)  # "## KEY POINTS" etc: the lead check cuts at this exact line (CC r3 S2)
    bad = check_article(body, need_keypoints=True)  # bold / "ระบุ" are style_issues: told to the editor, never sent back
    left = style_issues(body)
    if left:  # what the editor did not fix, for the owner to see (never a refusal)
        notes += "\n\n## จุดที่กติกาของกล่องยังเห็น (ไม่ได้ตีกลับ)\n\n" + "\n".join(f"- {s}" for s in left)
    if len(own) < 30:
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
        raise Stop("แฟ้มสูตร2 ยังไม่มีข่าวที่ผ่าน 2.3 ตรวจตัวเลข")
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
                "packet": (p, d), "rounds": len(s2_rounds(d)),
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
            "art": art, "rounds": len(sheets), "was": was}


def judge_code(job: Job) -> str:
    pk = packet_in(job)
    return pk[1]["w4"]["code"] if pk else story_code(job)


def judge_before(job: Job, code: str) -> dict:
    x = judge_input(job, code)
    return {"attach": [], "prompt": f"บทความที่ต้องประเมิน (รหัสข่าว {x['sid']} · การตัดสินครั้งที่ {x['rounds'] + 1} จาก {ROUNDS})\n\n"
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
        return hold(job, x, f"# พักงาน — กรรมการข่าว — {sid}\n\nประเมินไม่ได้ (รอบที่ {rnd}): {why}\n", [], None)
    t = tally(r)
    sheet = report(t, r, title, sid, rnd, x["was"])
    values = {"score": float(t["final"]), "grade": t["grade"], "round": rnd}
    if t["pass"]:
        name = f"[{label(t['final'])}]{sid}"
        files = [{"name": f"{name}/{name}.md", "text": with_head(x["body"], x["meta"], sid)},
                 {"name": f"{name}/{sheet_name}", "text": sheet}]
        if x["lane"] == "w4":
            files += [{"name": f"{name}/{rel}", "from": p} for _, rel, p in job.files if Path(rel).name.startswith("_ผลประเมิน-")]
        else:
            p, d = x["packet"]
            d = {**d, "history": [*d["history"], s2_record(d, "PASS", t, r)]}
            files += [{"name": f"{name}/_แฟ้มสูตร2.json", "json": d}, *s2_sheets(d, name)]
        return {"port": "ผ่าน", "files": files, "values": values,
                "note": f"Final Score {label(t['final'])} ≥ 60 · รอบที่ {rnd}"}
    if rnd >= ROUNDS:
        every = " · ".join([*x["was"], f"รอบ {rnd}: {label(t['final'])}"])
        why = (f"# พักงาน — ไม่ผ่านกรรมการข่าวครบ {ROUNDS} รอบ — {sid}\n\n"
               f"คะแนนทุกรอบ: {every}\n\n"
               f"## ไม่ผ่านเพราะ\n\n- **Biggest Weakness:** {r.get('biggest_weakness')}\n- **Priority Fix:** {r.get('priority_fix')}\n"
               + "".join(f"- {g} เพดาน {c}: {w}\n" for g, c, w in t["gates"])
               + "\n## เกณฑ์ที่คะแนนต่ำสุด\n\n"
               + "".join(f"- {w['เกณฑ์']} ระดับ {w['ระดับ']}: {w['เหตุผล']}\n" for w in judge_notes(t, r)["เกณฑ์ที่คะแนนต่ำสุด"])
               + f"\nใบคะแนนเต็มของรอบนี้: {sheet_name}\n")
        return hold(job, x, why, [{"name": sheet_name, "text": sheet}], (t, r), values)
    # ไม่ผ่าน ยังวนได้: กลับไปเกลาพร้อมใบคะแนน
    if x["lane"] == "w4":
        files = [{"name": f"{code}/{rel}", "from": p} for _, rel, p in job.files]
        files.append({"name": f"{code}/{sheet_name}", "text": sheet})
    else:
        p, d = x["packet"]
        files = [{"name": "packet.json", "json": {**d, "history": [*d["history"], s2_record(d, "REWORK", t, r)]}}]
    return {"port": "ตกQC", "files": files, "values": values,
            "note": f"Final Score {label(t['final'])} < 60 · รอบที่ {rnd} จาก {ROUNDS} · กลับไปเกลา"}


def s2_record(d: dict, status: str, t: dict, r: dict) -> dict:
    prev = s2_rounds(d)
    return {"run_id": d["run"]["id"], "step": "6.4", "revision": len(prev) + 1, "status": status,
            "next": "6.2" if status == "REWORK" else "พักงาน" if status == "HOLD" else "จบ",
            "rows": [{"case": d["active_case"], "final": label(t["final"]), "grade": t["grade"], "notes": judge_notes(t, r)}],
            "issues": [] if status == "PASS" else [str(r.get("priority_fix") or "")]}


def s2_sheets(d: dict, folder: str) -> list[dict]:
    """earlier rounds' notes of the สูตร2 lane, as a file beside the article"""
    rounds = s2_rounds(d)[:-1]
    if not rounds:
        return []
    text = "\n\n".join(f"## รอบ {h['revision']}: {h['rows'][0].get('final')} ({h['status']})\n\n```json\n"
                       + json.dumps(h["rows"][0].get("notes"), ensure_ascii=False, indent=1) + "\n```" for h in rounds)
    return [{"name": f"{folder}/_ผลประเมินรอบก่อน.md", "text": "# ผลประเมินรอบก่อน\n\n" + text + "\n"}]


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
                 *[{"name": f"{sid}/{e['name']}", "text": e["text"]} for e in extra], *s2_sheets(d, sid)]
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
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        result = {"error": f"{type(e).__name__}: {e}", "retry": stage == "after"}
    out.write_text(json.dumps(result, ensure_ascii=False, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
