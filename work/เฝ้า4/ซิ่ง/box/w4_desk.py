"""กติกาของกลุ่ม 1 "เขียนและตรวจต้นฉบับ" ของเฝ้า 4 (AI คิดอย่างเดียว · คุณTop 29 พ.ย. 2569 "ทำเลย")

ไฟล์เดียวใช้กับ 5 กล่อง รหัสกล่องบอกว่ากล่องไหนทำอะไร (BOXES):
- 1.1 บก.วางโครง    แพ็กหลักฐานจากเฝ้า 3 → แผนข่าว + หลักฐานทุกไฟล์ (คัดลอกทุกไบต์)
- 1.2 นักเขียนข่าวไทย  แผน + หลักฐาน → <รหัส>.md (หัวไฟล์และบรรทัดรหัสข่าวเขียนโดยกติกา) + หลักฐาน/
- 1.3 บก.ภาษา        ร่าง หรือฉบับที่กรรมการส่งกลับ → ฉบับเกลา + ข้อมูลประกอบ + หลักฐาน/ + ใบคะแนนรอบก่อน
- 1.4 กรรมการข่าว    ฉบับเกลา → AI ให้ระดับ 0–5 ทีละเกณฑ์ (A1–A6 B1–B9) และบอก Gatekeeper ที่เข้าเงื่อนไข
                      กติกาคิดคะแนนตามสูตรในคู่มือ (ROUND แบบ Excel · MIN(Raw Total, เพดาน)) แล้วเลือกทาง
- 3.5 กรรมการข่าว · ฉบับสูตร2   เหมือน 1.4 แต่รับแฟ้มของนักเขียนสูตร2 (packet.json) ส่งกลับไปนักเกลาสูตร2
- 6.1 กรรมการข่าว (คุณTop 30 พ.ย. 2569 "ในวงน้ำเงิน กรรมการ มันเป็นโลจิคเหมือนกันเลย" · แบบ ข): กล่อง 1.4 เดิมรับทั้งสองทาง
                      ขาเข้า "ฉบับเกลา · เขียนไทย" กับ "แฟ้มสูตร2" · ขาออกแยกตามทาง (ผ่าน · เขียนไทย · ตกQC · สูตร2 …)
                      ของที่มาไม่ตรงกับช่องที่รับ ไม่ส่งให้ AI และไม่เดาทาง (LANES)

วนกับกรรมการ (คุณTop: "เกลา >> กรรมการ ไม่ผ่าน" สามครั้ง แล้ว "ส่งลงกล่องพักพร้อมเหตุผลว่าไม่ผ่านเพราะอะไร"):
  Final Score ≥ 60 → ผ่าน · ต่ำกว่า 60 รอบที่ 1–2 → ตกQC (ท่อวนกลับไปเกลา) · รอบที่ 3 → พักงาน พร้อมคะแนนทุกรอบ
  ใบคะแนนอยู่ในชิ้นงานเป็นไฟล์ _ผลประเมิน-รอบN-<รหัส>.md (ขึ้นต้นด้วย _ กล่องรวมแพ็กจึงไม่ส่งต่อไปเฝ้า 5)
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
ROUNDS = 3        # การตัดสินของกรรมการต่อหนึ่งข่าว: ครั้งที่ 3 ที่ยังไม่ผ่านไปพักงาน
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
        prompt = (f"งานรอบนี้: แก้ตามผลประเมินของกรรมการข่าวรอบที่ {sheets[-1][0]} (ไฟล์ {sheets[-1][1]}) ซึ่งให้ไม่ผ่าน "
                  "ดูหัวข้อ \"แก้ตามกรรมการ\" ในคู่มือ")
    else:
        prompt = "งานรอบนี้: เกลาร่างของนักเขียนตามคู่มือ"
    return {"attach": attach, "prompt": prompt}


def polish_after(job: Job, code: str, a: dict) -> dict:
    r, port = a["record"], a["port"]
    art = article_in(job, code)
    meta = meta_of(job, code)
    sheets = reports_in(job)
    keep = [{"name": f"{code}/{rel}", "from": p} for _, rel, p in job.files
            if rel.startswith("หลักฐาน/") or re.fullmatch(r"_ผลประเมิน-รอบ\d+-.+\.md", rel)]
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


# a judge that takes both ways in (6.1): which way an input port is, and the name that way has on the ports out
LANES = {"w4": "เขียนไทย", "s2": "สูตร2"}


def lane_of_port(port: str) -> str | None:
    return "s2" if port.startswith("แฟ้มสูตร2") else "w4" if port.startswith("ฉบับเกลา") else None


def lane_port(job: Job, base: str, lane: str) -> str:
    """"ผ่าน" of the สูตร2 way → "ผ่าน · สูตร2" on a judge with a port for each way; "ผ่าน" on a judge of one way"""
    outs = job.info.get("ports_out") or []
    for name in (f"{base} · {LANES[lane]}", base):
        if name in outs:
            return name
    raise Stop(f"กล่องนี้ไม่มีช่องออก {base} ของทาง{LANES[lane]} (มี {', '.join(outs)})")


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
    x = judge_input_any(job, code)
    came = {lane_of_port(port) for port, _, _ in job.files}
    if came != {x["lane"]}:
        ports = ", ".join(sorted({port for port, _, _ in job.files}))
        raise Stop(f"งานของทาง{LANES[x['lane']]} เข้ามาทางช่อง {ports}: ต่อท่อผิดช่อง ไม่ส่งให้กรรมการ (ไม่เดาทาง)")
    return x


def judge_input_any(job: Job, code: str):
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
    way = ""
    if f"ผ่าน · {LANES[x['lane']]}" in (job.info.get("ports_out") or []):  # a judge of both ways (6.1): the AI answers its way's port
        way = (f"งานนี้มาจากทาง{LANES[x['lane']]} · port ที่ตอบได้: {lane_port(job, 'ผ่าน', x['lane'])} หรือ "
               f"{lane_port(job, 'ตกQC', x['lane'])} ตามที่ประเมิน หรือ พักงาน เมื่อประเมินไม่ได้จริง\n\n")
    return {"attach": [], "prompt": way + f"บทความที่ต้องประเมิน (รหัสข่าว {x['sid']} · การตัดสินครั้งที่ {x['rounds'] + 1} จาก {ROUNDS})\n\n"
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
        return {"port": lane_port(job, "ผ่าน", x["lane"]), "files": files, "values": values,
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
    return {"port": lane_port(job, "ตกQC", x["lane"]), "files": files, "values": values,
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
    out = {"port": lane_port(job, "พักงาน", x["lane"]), "files": files}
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
