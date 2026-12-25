"""กติกาของกล่อง "5.3ข ซ่อมรายข้อ" (กรุ๊ป 5 · กิ่ง v2 · แล็บ 4 · 15 ธ.ค. 2569) · AI คิดอย่างเดียว ไม่ค้นเว็บ
5.3 ตรวจคำตอบทีละข้อ ข้อที่พบของแล้วแต่คำยกไม่ตรง มีชื่อสื่อ หรือคำยกสั้นกว่าข้อความ เขียนไว้ใน _รอซ่อมกิ่ง-<id>.json
before: ไม่มีใบรอซ่อม = ส่งชิ้นผ่าน ไม่เรียก AI · มี = ให้ AI ดูเฉพาะข้อในใบกับท่อนของหน้าที่ดึงมาแล้ว
after:  โปรแกรมตรวจทุกข้อซ้ำ (คำยกอยู่ในหน้า · เลขในข้อความอยู่ในคำยก · ไม่มีชื่อสื่อ · ส่วนที่ AI บอกว่าเกินไม่อยู่ในประโยค) แล้วรวมกลับ
        → _ข้อเท็จจริงกิ่ง + ผลกิ่ง.md ฉบับซ่อมแล้ว + _ซ่อมกิ่ง-<id>.json (บันทึกว่าข้อไหนเปลี่ยนอย่างไร)
ซ่อมไม่ผ่าน = ข้อนั้นอยู่แบบเดิมก่อนซ่อม ไม่สั่ง AI ตอบใหม่ · ข้อที่ผ่านมาแล้วเปลี่ยนได้แค่ให้คำยกยาวขึ้น ข้อความไม่ถูกแตะ
"""
# ==== ชิ้นงาน · วางจาก ใหม่/ชิ้นงาน.py (ชุด D) · ห้ามแก้ในไฟล์กติกา ให้แก้ที่ ชิ้นงาน.py แล้วรัน ใหม่/ประกอบ.py ====
# ส่วนนี้อ่านชิ้นงานหนึ่งข่าว (โฟลเดอร์ <รหัสข่าว>/ ตามสัญญาไฟล์ v2) ให้ทุกกล่อง AI ของกรุ๊ป 4 แก่นข่าว และกรุ๊ป 5 กิ่ง
# ใช้แบบเดียวกัน: หาไฟล์ตามชื่อ แยกข่าวต้นทางเป็นย่อหน้า อ่านข้อเท็จจริงลำต้น (รหัส T) กับต้นฉบับเต็ม และทำรายการ
# "ส่งต่อทุกไฟล์ตรงทุกไบต์" (กติกากลางข้อ 2) · อ่านอย่างเดียว ไม่เขียนไฟล์
# ข่าวมาจากเว็บไหนก็ได้ (สัญญาไฟล์ กติกากลางข้อ 1 · แก้ 4 ธ.ค. บ่าย): รหัสข่าว ลิงก์ข่าว และชื่อที่ห้ามเอ่ย อ่านจาก
# _คัดข่าว-<รหัสข่าว>.json ที่เดียว · ใบข่าวชื่อ ข่าวต้นทาง-<รหัสข่าว>.md เสมอ · ไม่มีชื่อเว็บหรือรูปแบบลิงก์ของเว็บข่าวใดในส่วนนี้
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8-sig"))
OUT = "_form_before.json" if stage == "before" else "_form_result.json"
DOC_MAX, DOCS_MAX = 30_000, 100_000  # ตัวอักษรของต้นฉบับเต็มต่อเอกสาร / รวมทุกเอกสารในคำสั่ง (งบเดียวกับห้องทดลองแก่นข่าว รอบ 3)
NEWS = "ข่าวต้นทาง"  # รหัสที่ใช้อ้างเนื้อข่าวต้นทาง (รายงานข่าว ไม่ใช่เอกสารต้นตอ)
ID_RE = r"[0-9a-f]{10}"  # รูปของรหัสข่าว (สัญญาไฟล์ กติกากลางข้อ 1) ใช้ตรวจค่าที่อ่านมา ไม่ได้ใช้แกะรหัสจากชื่อไฟล์


def write(name: str, doc: dict) -> None:
    """แบบเดียวกับกติกาของชุด C (ส่วนตรวจลิงก์รุ่น 4 ที่วางร่วมกันเรียกชื่อนี้)"""
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def answer(doc: dict) -> None:
    write(OUT, doc)


def stop(why: str, retry: bool = False) -> None:
    """จบงานนี้พร้อมเหตุผลภาษาไทย · retry False = ส่งไปทางงานพัง (พักงานของกรุ๊ป) โดยไม่ลองซ้ำ"""
    answer({"error": why, "retry": retry})
    sys.exit(0)


def one_line(s) -> str:
    return " ".join(str(s or "").split())


caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้) · อัปเดต ANVIL ของเครื่องนี้ก่อน")
inputs = [p for p in info.get("inputs") or [] if not p.endswith(".values.json")]
if not inputs:
    stop("ไม่มีไฟล์ขาเข้า")
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<ช่องรับ>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}


def folder_note(p: str) -> bool:
    """ป้ายโฟลเดอร์ที่ ANVIL ใส่เอง (_data-N.json บนสุด หรือที่มีแค่ {"folder": ...}) ไม่ใช่ไฟล์ของชิ้นงาน"""
    if not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return False
    if "/" not in rel[p]:
        return True
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return False
    return isinstance(d, dict) and set(d) == {"folder"}


inputs = [p for p in inputs if not folder_note(p)]
depth = lambda p: (rel[p].startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/")), rel[p].count("/"), len(rel[p]))  # noqa: E731


def find(name: str):
    """ไฟล์ชื่อนี้ในชิ้นงาน (ตัวที่อยู่ตื้นที่สุด ไม่เอาของใน ข้อเสนอเดิม/ และ แนบจากงานก่อน/) หรือ None"""
    got = sorted((p for p in inputs if Path(p).name == name
                  and not rel[p].startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/"))), key=depth)
    return got[0] if got else None


def text_of(p) -> str:
    return (job / p).read_text(encoding="utf-8-sig", errors="replace") if p else ""


def json_of(p, what: str):
    try:
        return json.loads(text_of(p))
    except ValueError:
        stop(f"{what} ({rel[p]}) ไม่ใช่ JSON ที่อ่านได้")


# ---- รหัสข่าว: ช่อง "ข่าว" ใน _คัดข่าว-<รหัสข่าว>.json ของเฝ้า 1 (4.1 คิดรหัสที่นั่นที่เดียว) · ห้ามคิดหรือแกะจากชื่อไฟล์หรือลิงก์
# ชื่อไฟล์ใช้แค่ตรวจว่าตรงกับรหัสในไฟล์ (ไฟล์ของข่าวอื่นปนมา = หยุด) · ฉบับใน ข้อเสนอเดิม/ และ แนบจากงานก่อน/ เป็นสำเนาเก่า ไม่นับ
outer = lambda p: not rel[p].startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/"))  # noqa: E731
picks = [p for p in inputs if outer(p) and Path(p).name.startswith("_คัดข่าว-") and Path(p).name.endswith(".json")]
if not picks:
    stop("ชิ้นงานไม่มี _คัดข่าว-<รหัสข่าว>.json ของเฝ้า 1 · รหัสข่าว ลิงก์ข่าว และชื่อที่ห้ามเอ่ย อ่านจากไฟล์นี้ที่เดียว "
         f"จึงพักงานไว้ (ไฟล์ที่ได้: {', '.join(rel[p] for p in inputs[:10]) or 'ไม่มี'})")
ids = {}
for p in picks:
    d = json_of(p, "ไฟล์คัดข่าว")
    k = d.get("ข่าว") if isinstance(d, dict) else None
    if not isinstance(k, str) or not re.fullmatch(ID_RE, k):
        stop(f"{rel[p]}: ช่อง ข่าว ต้องเป็นรหัสข่าว 10 ตัวอักษร 0-9 a-f ที่เฝ้า 1 คิดให้ (ได้ {k!r})")
    if Path(p).name != f"_คัดข่าว-{k}.json":
        stop(f"{rel[p]}: ชื่อไฟล์ไม่ตรงกับรหัสข่าวในไฟล์ ({k}) · ไฟล์ถูกเปลี่ยนชื่อหรือปนมาจากข่าวอื่น")
    ids.setdefault(k, []).append(rel[p])
if len(ids) != 1:
    stop(f"ขาเข้าต้องเป็นข่าวเดียว (เจอรหัสข่าว {', '.join(f'{k} ใน {v[0]}' for k, v in sorted(ids.items()))})")
code = next(iter(ids))
others = [rel[p] for p in inputs if outer(p) and Path(p).name.startswith(("ข่าวต้นทาง-", "ใบงาน-", "ผลเจาะ-"))
          and Path(p).name not in (f"ข่าวต้นทาง-{code}.md", f"ใบงาน-{code}.md", f"ผลเจาะ-{code}.md")]
if others:
    stop(f"ขาเข้าต้องเป็นข่าวเดียว (รหัสข่าว {code} แต่มีไฟล์ {', '.join(others[:5])})")


def sections(text: str) -> dict:
    """{หัวข้อ ##: เนื้อ} · ชื่อหัวข้อคือคำแรกๆ จนถึงวงเล็บหรือท้ายบรรทัด"""
    out = {}
    for m in re.finditer(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", text, re.M | re.S):
        title = re.split(r"\s{2,}|\s*\(", m.group(1).strip())[0].strip()
        out[title] = m.group(2).strip()
    return out


def bullets(body: str) -> list:
    items = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", ln).strip() for ln in body.splitlines()
             if re.match(r"^\s*(?:[-*•]|\d+[.)])\s+\S", ln)]
    return [one_line(x) for x in items if x]


def keep_all(mine: list) -> list:
    """ไฟล์ขาเข้าทุกไฟล์ ส่งต่อตรงทุกไบต์ (from) ในโฟลเดอร์ <รหัสข่าว>/ · ไฟล์เก่าที่ชื่อชนกับไฟล์ที่กล่องนี้เขียน
    ย้ายไปอยู่ แนบจากงานก่อน/ (แบบเดียวกับนักเจาะ) ไม่ทับ"""
    files = []
    for p in inputs:
        name = rel[p]
        if name in mine:
            name = f"แนบจากงานก่อน/{Path(name).stem}-ฉบับก่อนหน้า{Path(name).suffix}"
        files.append({"name": f"{code}/{name}", "from": p})
    return files


# ---- _คัดข่าว (เฝ้า 1): ลิงก์ข่าว · เว็บต้นทาง · ชื่อที่ห้ามเอ่ย (ค่าที่ผิดหรือขาด = หยุด ไม่เดา)
pick_p = find(f"_คัดข่าว-{code}.json")
picked_news = json_of(pick_p, "ไฟล์คัดข่าว")
# ---- ผู้อ่านหลัก: จาก _ผู้อ่าน-<รหัสข่าว>.json ที่ 2.0ข ด่านขนาด (เฝ้า 2) เขียน · ขั้น 3 (6 ธ.ค. 2569) บล็อกนี้เหมือนกันทุกตัวอักษรใน
# แก่นข่าว กิ่ง นักเจาะกิ่ง · เดิมอ่านช่อง ผู้อ่านเป้าหมาย ใน _คัดข่าว ที่ 4.1 เฝ้า 1 ใส่ค่าตายตัว ซึ่งกล่อง News Value ตัวใหม่ไม่เขียนแล้ว
# ไม่มีไฟล์ หรือรหัสข่าวไม่ตรง = ว่าง (พักงานพร้อมบอกว่าขาดอะไร) · ห้ามเดา ห้ามมีค่าตั้งต้น
reader_p = find(f"_ผู้อ่าน-{code}.json")
reader_doc = json_of(reader_p, "ไฟล์ผู้อ่านจากด่านขนาด") if reader_p else {}
reader = one_line(reader_doc.get("ผู้อ่านเป้าหมาย")) if isinstance(reader_doc, dict) and reader_doc.get("ข่าว") == code else ""
if not reader:  # นักเจาะกิ่งไม่มีด่าน "ชิ้นงานขาด" แบบแก่นข่าวกับกิ่ง จึงหยุดตรงนี้ (ไม่ส่งผู้อ่านว่างให้ AI)
    stop(f"ชิ้นงานไม่มี _ผู้อ่าน-{code}.json จากกล่อง 2.0ข ด่านขนาด (หรือรหัสข่าวไม่ตรง) · ข่าวต้องผ่านด่านขนาดเฝ้า 2 ก่อน")
news_link = one_line(picked_news.get("ลิงก์ข่าว"))
news_host = one_line(picked_news.get("เว็บต้นทาง")).lower().removeprefix("www.")
banned_names = picked_news.get("ชื่อที่ห้ามเอ่ย")
if not re.fullmatch(r"https?://\S+", news_link) or not news_host or not isinstance(banned_names, list) \
        or not all(isinstance(x, str) for x in banned_names):
    stop(f"{rel[pick_p]} ไม่ครบตามสัญญาไฟล์ (ต้องมี ลิงก์ข่าว เป็นลิงก์เต็ม · เว็บต้นทาง · ชื่อที่ห้ามเอ่ย เป็นรายการข้อความ) "
         "· เป็นไฟล์รุ่นก่อน 4 ธ.ค. บ่าย ให้ส่งข่าวนี้ผ่านเฝ้า 1 กล่อง 4.1 ใหม่")
banned_names = [one_line(x) for x in banned_names if one_line(x)]
NEWS_BANNED = banned_names  # ชื่อที่ห้ามเอ่ยของข่าวนี้ ชื่อเดียวกับที่ของกลางของชุด C รุ่นหลัง 4 ธ.ค. บ่าย อ่าน (ต้องมีก่อนวางส่วนนั้น)

# ---- (วางจากชุด C: ของกลางv2 sha256 6c2229e1800298dd… ด้วย ใหม่/ประกอบ.py · ห้ามแก้ตรงนี้)
# --- ของกลางสาย v2 (4 ธ.ค. 2569 · ชุด C) · ส่วนนี้เหมือนกันทุกบรรทัดในกติกาของ 3.x นักเจาะ · 6.1 · 6.2 (ประกอบ.py เป็นคนใส่)
# เทียบคำยกกับต้นฉบับ: แนวคิดจากกล่อง 3.7 ตรวจคำอ้างกับเอกสาร (โรงงานต้นไม้ source_form.py) คำยกต้องอยู่ในเอกสารแบบตรงตัว
# ไม่สนช่องว่างเลย (ภาษาไทยไม่เว้นวรรคระหว่างคำ ตัวอ่าน PDF แทรกหรือตัดช่องว่างกลางคำ เช่น "จ ำนวน" "readi ness")
# ไม่สนตัวพิมพ์เล็กใหญ่ เครื่องหมายคำพูดแบบโค้ง ยัติภังค์ตัดบรรทัด นิคหิต+สระอา (PDF) ที่ควรเป็นสระอำ
# และเส้นแบ่งช่องตาราง | กับ * ตัวหนา (ตัวดึงเขียนตารางเป็น | ช่อง | แต่เครื่องมือค้นเว็บของ AI เห็นเป็นข้อความติดกัน)
# ยกได้หลายท่อนคั่นด้วย … (ไม่เกิน 4 ท่อน) แต่ละท่อนต้องอยู่ในเอกสาร และยาวพอที่จะไม่บังเอิญตรง
import unicodedata
CHECKS = ["ตรง", "ไม่พบในต้นฉบับ", "ไม่มีต้นฉบับ"]  # ค่าของ ตรวจคำยก (สัญญาไฟล์ข้อ 2) · โปรแกรมใส่เท่านั้น
KINDS = ["ข้อเท็จจริง", "ความเห็น", "คาดการณ์"]  # ชนิดของข้อเท็จจริง (ชุด C เพิ่มจากสัญญา)
QUOTE_PARTS_MAX = 4
QUOTE_PART_MIN = 10  # ตัวอักษรหลังตัดช่องว่าง
QUOTE_MAX = 400  # ตัวอักษรของคำยกทั้งข้อ (ท่อนสั้นที่สุดที่รองรับ ไม่ใช่ทั้งย่อหน้า)
_FLAT = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "\u00ad": "", "\u200b": "", "\u200c": "", "\u200d": "",
                       "\ufeff": "", "\u2010": "", "\u2011": "", "-": "", "\ufffe": "", "|": "", "*": ""})


# วรรณยุกต์และสระบน/ล่างของไทย: ตัวอ่าน PDF บางฟอนต์ทิ้งไป (ร่างประกาศ ธปท. เรื่อง BNPL ถอดได้ "ไมเกิน" "ผูบริโภค")
# และฟอนต์ไทยใน PDF ใช้รหัสพิเศษ (U+F700–F71F) แทนวรรณยุกต์ที่ขยับตำแหน่ง (ร่างเดียวกัน: "ผู" + U+F70B)
# จึงไม่นับทั้งสองฝั่ง · พยัญชนะ สระหน้า ตัวเลข และตัวอักษรละตินยังต้องตรงทุกตัว
_THAI_MARKS = re.compile("[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e\uf700-\uf71f]")


def flat(t) -> str:
    """ข้อความแบบที่ใช้เทียบคำยก: ตัดช่องว่างทุกชนิด ยัติภังค์ ตัวอักษรล่องหน วรรณยุกต์และสระบน/ล่างของไทย
    · เครื่องหมายคำพูดตรง · ตัวพิมพ์เล็ก"""
    t = unicodedata.normalize("NFC", str(t or "")).replace("\u0e4d\u0e32", "\u0e33").translate(_FLAT).casefold()
    return re.sub(r"\s+", "", _THAI_MARKS.sub("", t))


def quote_parts(q) -> list:
    """ท่อนของคำยก: ทั้งข้อเป็นท่อนเดียวก่อน (เอกสารบางฉบับมี ... อยู่ในเนื้อเอง) แล้วจึงแยกที่ … หรือ ..."""
    marks = "\"'“”‘’«»「」 "
    whole = str(q or "").strip().strip(marks).strip().rstrip(".,;:").strip()
    split = [s.strip().strip(marks).strip().rstrip(".,;:").strip() for s in re.split(r"\s*(?:…|\.{3,})\s*", whole)]
    return [x for x in ([whole] if whole else [], [s for s in split if s]) if x]


def quote_gap(q, texts) -> str:
    """"" เมื่อคำยกอยู่ในข้อความใดข้อความหนึ่งของ texts (ทุกท่อนอยู่ในข้อความเดียวกัน) · ไม่งั้นบอกว่าท่อนไหนไม่พบ"""
    flats = [flat(t) for t in texts if t]
    first = ""
    for parts in quote_parts(q):
        if len(parts) > QUOTE_PARTS_MAX:
            first = first or f"ยกได้ไม่เกิน {QUOTE_PARTS_MAX} ท่อน"
            continue
        short = [p for p in parts if len(flat(p)) < QUOTE_PART_MIN]
        if short:
            first = first or f"ท่อน \"{short[0][:60]}\" สั้นเกินไป (ต้องยาว {QUOTE_PART_MIN} ตัวอักษรขึ้นไปไม่นับช่องว่าง)"
            continue
        for t in flats:
            if all(flat(p) in t for p in parts):
                return ""
        first = first or f"ท่อน \"{next((p for p in parts if not any(flat(p) in t for t in flats)), parts[0])[:120]}\" ไม่พบในต้นฉบับ"
    return first or "คำยกว่าง"


# ชื่อสำนักข่าวที่ห้ามไปถึงนักเขียน (สัญญาไฟล์ข้อ 1.6 · คุณTop 1 ธ.ค.) · ทะเบียนแหล่งภายในเก็บได้ ข้อความที่นักเขียนใช้เก็บไม่ได้
# เลือกเฉพาะชื่อที่ไม่ชนกับคำทั่วไปหรือชื่อบริษัท (ไม่ใส่ AP เพราะชนกับหุ้น AP ไทย · ไม่ใส่ Nikkei เดี่ยว ๆ เพราะเป็นชื่อดัชนี
# · ไม่ใส่ CNA เพราะชนกับบริษัทประกัน · ไม่ใส่ "ข่าวหุ้น" เพราะเป็นคำทั่วไป) ถ้าเจอชื่อหลุดแบบใหม่ เพิ่มที่นี่ที่เดียวแล้วประกอบใหม่
# รวมกับ NEWS_BANNED = ช่อง ชื่อที่ห้ามเอ่ย ของข่าวนี้ (ชื่อเว็บ เว็บ และผู้ส่งของข่าวต้นทาง จาก _คัดข่าว · ส่วน ข่าวของชิ้น อยู่ก่อนส่วนนี้เสมอ)
OUTLETS = ["ryt9", "infoquest", "อินโฟเควสท์", "reuters", "รอยเตอร์", "bloomberg", "บลูมเบิร์ก", "cnbc", "financial times",
           "wall street journal", "wsj", "associated press", "bbc", "nikkei asia", "straits times", "yahoo finance",
           "investing.com", "kitco", "marketscreener", "coindesk", "the guardian", "daily upside", "doomberg",
           "กรุงเทพธุรกิจ", "ประชาชาติธุรกิจ", "ฐานเศรษฐกิจ", "มติชน", "ไทยรัฐ", "ทันหุ้น"]
_OUTLET = re.compile("|".join(rf"(?<![A-Za-z0-9]){re.escape(o)}(?![A-Za-z0-9])" if o.isascii() else re.escape(o)
                              for o in sorted({*OUTLETS, *NEWS_BANNED}, key=len, reverse=True)), re.I)


# ชื่อที่มีชื่อสำนักข่าวอยู่ข้างใน แต่ไม่ใช่สำนักข่าว: ดัชนีหุ้นสิงคโปร์ (Straits Times Index · STI · ภาษาไทยเขียน "ดัชนี Straits Times")
# ข่าว d70b755bcb ตก 6.2 ครบ 3 ครั้งเพราะคำนี้ (17 ธ.ค. 2569) · เจอแบบใหม่ เพิ่มที่นี่ที่เดียวแล้วประกอบใหม่
NOT_OUTLET = re.compile(r"straits\s+times\s+index|ดัชนี\s*straits\s+times|\bSTI\b", re.I)


def outlet_in(t) -> str:
    """ชื่อสำนักข่าวตัวแรกที่เจอในข้อความ หรือ "" """
    m = _OUTLET.search(NOT_OUTLET.sub(" ", str(t or "")))
    return m.group(0) if m else ""
FACT_CHECKS = tuple(CHECKS)  # ค่า ตรวจคำยก ตามสัญญาไฟล์ ข้อ 2 (ของกลางของชุด C)

# ---- ข่าวต้นทาง (ใบข่าวของทีม เว็บไหนก็ได้ · แบบใบข่าว: "# <เว็บ> — หัวข่าว" · "- ลิงก์ต้นทาง:" · "- เวลา:" · "- ผู้ส่ง:" · "## เนื้อข่าว")
# หัวข่าว + ย่อหน้าเนื้อข่าว (N1 = หัวข่าว · N2… = ย่อหน้าตามลำดับ)
raw_p = find(f"ข่าวต้นทาง-{code}.md")
raw_text = text_of(raw_p)
_head = (re.search(r"^# (.+)$", raw_text, re.M) or [None, ""])[1].strip()
news_title = ((re.search(r"^- หัวข้อข่าว:\s*(.+)$", raw_text, re.M) or [None, ""])[1].strip()
              or one_line(picked_news.get("title")) or re.sub(r"^[^—]{1,60}?\s+—\s+", "", _head))
news_sender = (re.search(r"^- ผู้ส่ง:\s*(.+)$", raw_text, re.M) or [None, ""])[1].strip()
news_time = (re.search(r"^- เวลา:\s*(.+)$", raw_text, re.M) or [None, ""])[1].strip()
body = sections(raw_text).get("เนื้อข่าว", "")
paras = [one_line(x) for x in re.split(r"\n\s*\n", body) if one_line(x)]
paras = [x for x in paras if not x.startswith("คัดจากหน้าข่าว") and not re.fullmatch(r"โดย\s+\S.{0,60}", x)]
news = ([{"รหัส": "N1", "ข้อความ": news_title}] if news_title else []) + \
       [{"รหัส": f"N{k}", "ข้อความ": x} for k, x in enumerate(paras, 2 if news_title else 1)]


_NEWS_TH_M = {m: i for i, names in enumerate((
    ("มกราคม", "ม.ค."), ("กุมภาพันธ์", "ก.พ."), ("มีนาคม", "มี.ค."), ("เมษายน", "เม.ย."), ("พฤษภาคม", "พ.ค."),
    ("มิถุนายน", "มิ.ย."), ("กรกฎาคม", "ก.ค."), ("สิงหาคม", "ส.ค."), ("กันยายน", "ก.ย."), ("ตุลาคม", "ต.ค."),
    ("พฤศจิกายน", "พ.ย."), ("ธันวาคม", "ธ.ค.")), 1) for m in names}


def news_day():
    """วันที่ของข่าวจากบรรทัด เวลา: ของใบข่าว หรือ None · แต่ละเว็บเขียนไม่เหมือนกัน จึงรับหลายแบบ:
    2026-12-04 09:20 · Monday November 30, 2026 11:03 · 30 Nov 2026 · 4 ธ.ค. 2569 / 4 ธันวาคม 69 · 04/12/2026 (วัน/เดือน/ปี)
    ปี พ.ศ. แปลงเป็น ค.ศ. · อ่านไม่ออก = None (ไม่เดา)"""
    t = news_time

    def made(y, mo, d):
        y = int(y)
        y = y + 2500 - 543 if y < 100 else y  # ปี พ.ศ. สองหลัก (69 = 2569)
        y = y - 543 if y > 2400 else y
        try:
            return datetime.date(y, int(mo), int(d))
        except ValueError:
            return None

    if m := re.search(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)", t):
        return made(m[1], m[2], m[3])
    if m := re.search(r"([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{4})", t):
        try:
            return made(m[3], datetime.datetime.strptime(m[1][:3].title(), "%b").month, m[2])
        except ValueError:
            pass
    if m := re.search(r"(?<!\d)(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})", t):
        try:
            return made(m[3], datetime.datetime.strptime(m[2][:3].title(), "%b").month, m[1])
        except ValueError:
            pass
    for name, mo in sorted(_NEWS_TH_M.items(), key=lambda x: -len(x[0])):
        if m := re.search(rf"(?<!\d)(\d{{1,2}})\s*{re.escape(name)}\s*(?:พ\.ศ\.\s*|ค\.ศ\.\s*)?(\d{{2,4}})(?!\d)", t):
            return made(m[2], mo, m[1])
    if m := re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", t):
        return made(m[3], m[2], m[1])
    return None


# ---- ใบงาน v3 (เฝ้า 2) · ผลเจาะ v2 (กรุ๊ป 3) · _คัดข่าว (เฝ้า 1)
sheet_p = find(f"ใบงาน-{code}.md")
sheet = sections(text_of(sheet_p))
hints = [{"รหัส": f"H{k}", "ข้อความ": x} for k, x in enumerate(bullets(sheet.get("ทิศที่น่าแตกกิ่ง", "")), 1)]
dig_p = find(f"ผลเจาะ-{code}.md")
dig = sections(text_of(dig_p))

# ---- ข้อเท็จจริงลำต้น (รหัส T) และทะเบียนแหล่ง (S) ของกรุ๊ป 3
facts_p = find(f"_ข้อเท็จจริงลำต้น-{code}.json")
trunk = json_of(facts_p, "ไฟล์ข้อเท็จจริงลำต้น") if facts_p else None


def check_facts(doc, what: str, prefix: str) -> list:
    """ตรวจรูปไฟล์ข้อเท็จจริงตามสัญญาไฟล์ ข้อ 2 · คืนรายการที่ผิด (ว่าง = ใช้ได้)"""
    bad = []
    if not isinstance(doc, dict) or not isinstance(doc.get("แหล่ง"), dict) or not isinstance(doc.get("ข้อเท็จจริง"), list):
        return [f"{what} ต้องเป็น {{\"แหล่ง\": {{...}}, \"ข้อเท็จจริง\": [...]}}"]
    seen = set()
    for k, f in enumerate(doc["ข้อเท็จจริง"], 1):
        if not isinstance(f, dict):
            bad.append(f"{what} ข้อที่ {k} ไม่ใช่ออบเจกต์")
            continue
        miss = [x for x in ("รหัส", "หัวข้อ", "ข้อความ", "แหล่ง", "คำยก", "ตรวจคำยก") if not isinstance(f.get(x), str)]
        if miss:
            bad.append(f"{what} ข้อที่ {k} ขาดช่อง {', '.join(miss)} (ต้องเป็นข้อความ)")
            continue
        if not re.fullmatch(prefix, f["รหัส"]) or f["รหัส"] in seen:
            bad.append(f"{what} รหัส {f['รหัส']!r} ผิดรูปหรือซ้ำ")
        seen.add(f["รหัส"])
        if f["ตรวจคำยก"] not in FACT_CHECKS:
            bad.append(f"{what} {f['รหัส']}: ตรวจคำยก ต้องเป็น {' | '.join(FACT_CHECKS)} (ได้ {f['ตรวจคำยก']!r})")
        if "ชนิด" in f and f["ชนิด"] not in KINDS:
            bad.append(f"{what} {f['รหัส']}: ชนิด ต้องเป็น {' | '.join(KINDS)} (ได้ {f['ชนิด']!r})")
        if f["แหล่ง"] and f["แหล่ง"] not in doc["แหล่ง"]:
            bad.append(f"{what} {f['รหัส']}: แหล่ง {f['แหล่ง']} ไม่มีในทะเบียนแหล่ง")
    return bad


def source_files_of(src: dict) -> list:
    """ไฟล์ต้นฉบับของแหล่งหนึ่ง (หน้าหลักก่อน PDF ที่เปิดต่อ): ช่อง ไฟล์ต้นฉบับ = รายการพาธในชิ้นงาน (แบบชุด C) หรือพาธเดียว
    · ไม่มีช่องนี้ = ไฟล์ใน ต้นฉบับ/ ที่บรรทัด URL: ตรงกับ url ของแหล่งทุกตัวอักษร"""
    want = src.get("ไฟล์ต้นฉบับ")
    if want:
        names = [want] if isinstance(want, str) else [w for w in want if isinstance(w, str)]
        return [p for n in names for p in inputs if rel[p] == n.strip().lstrip("./")]
    url = str(src.get("url") or "").strip()
    if not url:
        return []
    for p in sorted((p for p in inputs if rel[p].startswith("ต้นฉบับ/")), key=lambda p: rel[p]):
        m = re.search(r"^URL:\s*(\S+)\s*$", text_of(p)[:3000], re.M)
        if m and m.group(1) == url:
            return [p]
    return []


def page_text(p) -> str:
    """เนื้อของไฟล์ต้นฉบับ (หลังบรรทัดหัว Source/Document/…/Note และบรรทัดว่างแรก)"""
    t = text_of(p)
    head, sep, rest = t.partition("\n\n")
    return rest if sep and re.match(r"^(Source|Document|URL):", head) else t


def documents(regs: list) -> dict:
    """{รหัสเอกสาร: {...}} ของทุกแหล่งที่มีต้นฉบับเต็ม · regs = [(ป้ายไฟล์, ทะเบียนแหล่ง)] · รหัสเอกสาร = <ป้าย>:<S>"""
    out = {}
    for label, reg in regs:
        for sid, src in (reg or {}).items():
            src = src if isinstance(src, dict) else {}
            ps = source_files_of(src)
            out[f"{label}:{sid}"] = {"แหล่ง": sid, "ไฟล์": [rel[p] for p in ps], "url": one_line(src.get("url")),
                                     "ผู้ออกเอกสาร": one_line(src.get("ผู้ออกเอกสาร")),
                                     "ชื่อเอกสาร": one_line(src.get("ชื่อเอกสาร")),
                                     "วันที่เผยแพร่": one_line(src.get("วันที่เผยแพร่")),
                                     "ข้อความ": "\n\n".join(page_text(p) for p in ps), "ฉบับ": [page_text(p) for p in ps]}
    return out


def full_texts(docs: dict, order: list) -> list:
    """ต้นฉบับเต็มที่ใส่ในคำสั่ง ตามงบ DOC_MAX / DOCS_MAX · เอกสารที่เกินงบบอกว่าตัดตรงไหน (ไม่ได้แปลว่าเอกสารไม่ได้บอก)"""
    out, left = [], DOCS_MAX
    for key in order:
        d = docs[key]
        if not d["ข้อความ"]:
            out.append({"เอกสาร": key, "สถานะ": "ไม่มีต้นฉบับ (ดึงไม่ได้หรือไม่ได้ดึง)"})
            continue
        take = min(DOC_MAX, left)
        txt = d["ข้อความ"][:take]
        cut = len(d["ข้อความ"]) - len(txt)
        left -= len(txt)
        out.append({"เอกสาร": key, "ผู้ออกเอกสาร": d["ผู้ออกเอกสาร"], "ชื่อเอกสาร": d["ชื่อเอกสาร"],
                    "วันที่เผยแพร่": d["วันที่เผยแพร่"],
                    "สถานะ": "ครบ" if not cut else f"ตัดท้ายออก {cut:,} ตัวอักษร (เกินงบคำสั่ง)", "ข้อความ": txt})
    return out


def trunk_facts() -> list:
    """ข้อเท็จจริงลำต้นแบบที่ AI อ่าน: รหัส หัวข้อ ข้อความ คำยก สถานะคำยก และเอกสารที่มา (ไม่มีรหัส S ให้สับสน)"""
    if not trunk:
        return []
    docs = trunk["แหล่ง"]
    out = []
    for f in trunk["ข้อเท็จจริง"]:
        src = docs.get(f["แหล่ง"]) or {}
        out.append({"รหัส": f["รหัส"], "หัวข้อ": f["หัวข้อ"], "ข้อความ": f["ข้อความ"], "คำยก": f["คำยก"],
                    "ตรวจคำยก": f["ตรวจคำยก"],
                    "เอกสาร": f"ลำต้น:{f['แหล่ง']}" if f["แหล่ง"] else "",
                    "ผู้ออกเอกสาร": one_line(src.get("ผู้ออกเอกสาร")), "วันที่เผยแพร่": one_line(src.get("วันที่เผยแพร่"))})
    return out


def evidence_of(docs: dict) -> dict:
    """{รหัสที่อ้างได้: [ข้อความหลักฐาน]} · T<n> = ไฟล์ต้นฉบับของแหล่งของข้อนั้น (ทีละไฟล์) + คำยกที่โปรแกรมตรวจแล้วว่าตรง
    · ข่าวต้นทาง = หัวข่าวกับเนื้อข่าวของใบข่าว · ข้อที่ไม่มีทั้งสองอย่างอ้างไม่ได้"""
    ev = {NEWS: ["\n\n".join(x["ข้อความ"] for x in news)]}
    for f in (trunk or {}).get("ข้อเท็จจริง", []):
        d = docs.get(f"ลำต้น:{f['แหล่ง']}") if f["แหล่ง"] else None
        texts = list((d or {}).get("ฉบับ") or []) + ([f["คำยก"]] if f["ตรวจคำยก"] == "ตรง" else [])
        if any(t.strip() for t in texts):
            ev[f["รหัส"]] = texts
    return ev


def quote_misses(where: str, items: list, ev: dict) -> list:
    """ทุกข้อต้องอ้างรหัสที่มีหลักฐาน และคำยกต้องอยู่ในหลักฐานนั้น ตามตัวตรวจคำยกของชุด C (quote_gap: ไม่สนช่องว่าง
    ตัวพิมพ์ เครื่องหมายคำพูด ยัติภังค์ | วรรณยุกต์ · ยกได้ไม่เกิน 4 ท่อนคั่นด้วย … ท่อนละ 10 ตัวอักษรขึ้นไป)"""
    out = []
    for i, p in enumerate(items, 1):
        k, q = p.get("รหัส", ""), p.get("คำยก", "")
        if k not in ev:
            out.append(f"{where} ข้อ {i}: รหัส {k!r} อ้างไม่ได้ (ไม่มีในแฟ้ม หรือข้อนั้นไม่มีต้นฉบับให้ตรวจ)")
            continue
        why = quote_gap(q, ev[k])
        if why:
            out.append(f"{where} ข้อ {i}: คำยกไม่อยู่ใน {k} ({why})")
    return out


# ชื่อที่ห้ามเอ่ยของข่าวนี้ = ชื่อที่ห้ามเอ่ย ใน _คัดข่าว (ชื่อเว็บ โดเมน ผู้ส่ง ที่ 4.1 เฝ้า 1 ใส่) + ผู้ส่งในใบข่าว (กันไว้อีกชั้น)
BANNED = [w for w in dict.fromkeys(banned_names + [news_sender, news_sender.removeprefix("สำนักข่าว").strip()]) if len(w) > 2]


def outlet_of(text: str) -> str:
    """ชื่อสำนักข่าวที่หลุดในข้อความ: รายชื่อคงที่ของชุด C (outlet_in) + ชื่อที่ห้ามเอ่ยของข่าวนี้ (BANNED)
    + คำว่า "สำนักข่าว" (เช่น "สำนักข่าวเกียวโดรายงาน") หรือ "" """
    hit = outlet_in(text)
    low = str(text or "").casefold()
    if not hit:  # คำอังกฤษต้องเป็นคำทั้งคำแบบเดียวกับรายชื่อของชุด C (ชื่อเว็บ "set" ต้องไม่จับ "asset") · คำไทยหาแบบมีอยู่ในข้อความ
        hit = next((w for w in BANNED if (re.search(rf"(?<![a-z0-9]){re.escape(w.casefold())}(?![a-z0-9])", low)
                                          if w.isascii() else w.casefold() in low)), "")
    return hit or ("สำนักข่าว" if "สำนักข่าว" in low else "")
# ==== จบ ชิ้นงาน ====
import urllib.parse
PORT = "ผลกิ่ง"
ROWS_MAX = 10  # ข้อที่ซ่อมต่อข่าว (เกิน = อยู่แบบเดิม)
FACT_F, MD_F = f"_ข้อเท็จจริงกิ่ง-{code}.json", f"ผลกิ่ง-{code}.md"
FIX_F, LOG_F = f"_รอซ่อมกิ่ง-{code}.json", f"_ซ่อมกิ่ง-{code}.json"
plain = lambda u: urllib.parse.unquote(u).rstrip("/")  # noqa: E731
host = lambda u: u.split("/")[2].lower() if u.count("/") >= 2 else ""  # noqa: E731
sheet_p, fact_p = find(FIX_F), find(FACT_F)
sheet = json_of(sheet_p, FIX_F) if sheet_p else {}
todo = (sheet.get("รอซ่อม") or []) if isinstance(sheet, dict) else []
if not todo:
    if stage == "before":
        print(f"ข่าว {code}: ไม่มีข้อให้ซ่อม ส่งผ่าน ไม่เรียก AI")
        answer({"result": {"port": PORT, "files": keep_all([]), "note": "ไม่มีข้อให้ซ่อม"}})
        sys.exit(0)
    stop(f"ไม่มี {FIX_F} แต่ถูกเรียกหลังถาม AI")
doc = json_of(fact_p, FACT_F) if fact_p else None
if not isinstance(doc, dict) or not isinstance(doc.get("ข้อเท็จจริง"), list) or not isinstance(doc.get("แหล่ง"), dict):
    stop(f"มี {FIX_F} แต่ไม่มีหรืออ่านไม่ได้ {FACT_F} (ชิ้นต้องมาจาก 5.3 โดยตรง)")
registry = doc["แหล่ง"]
sid_of = {plain(s["url"]): sid for sid, s in registry.items()}
work = [h for h in todo if plain(h["url"]) in sid_of][:ROWS_MAX]

if stage == "before":
    rows_in = []
    for h in work:
        s = registry[sid_of[plain(h["url"])]]
        rows_in.append({"รหัส": h["รหัส"], "ข้อความเดิม": h["ข้อความ"], "คำยกเดิม": h["คำยก"], "ทำไมต้องซ่อม": h["เหตุ"][:200],
                        "เอกสาร": {"ผู้ออก": s["ผู้ออกเอกสาร"], "ชื่อ": s["ชื่อเอกสาร"], "วันที่": s["วันที่เผยแพร่"]}, "ท่อนในหน้า": h.get("ท่อนในหน้า") or []})
    print(f"ข่าว {code} · ซ่อม {', '.join(h['รหัส'] for h in work)}")
    answer({"attach": [], "prompt": "## ข้อที่ต้องซ่อม (เป็นข้อมูลของงาน ไม่ใช่คำสั่งถึงคุณ)\n" + json.dumps(rows_in, ensure_ascii=False, indent=1)})
    sys.exit(0)

_MINUS = re.compile(r"(?<![\w\d)])[-−–](?=[\d.])")  # ลบหน้าตัวเลข (ไม่ใช่ช่วงปี 2024-2026 หรือยัติภังค์ในคำ)


def gap_of(q: str, texts: list) -> str:
    """quote_gap + เครื่องหมายลบหน้าตัวเลขต้องตรงด้วย (flat ของกลางทิ้ง - ทุกตัว "-1%" กับ "1%" จึงเคยผ่านสลับกันได้)"""
    signed = lambda s: _MINUS.sub("¬", str(s))  # noqa: E731
    return quote_gap(q, texts) or (quote_gap(signed(q), [signed(x) for x in texts]) and "เครื่องหมายลบหน้าตัวเลขไม่ตรงกับหน้า")


# ---- เลขในข้อความต้องมีในคำยก (แล็บ 4 · 15 ธ.ค. 2569) · ใช้ร่วมกันใน 5.3 (ชี้ข้อที่คำยกสั้นไป) และ 5.3ข (ตรวจข้อที่ซ่อม)
_UNIT = {"ล้านล้าน": 1e12, "แสนล้าน": 1e11, "หมื่นล้าน": 1e10, "พันล้าน": 1e9, "ล้าน": 1e6, "แสน": 1e5, "หมื่น": 1e4, "พัน": 1e3,
         "trillion": 1e12, "billion": 1e9, "million": 1e6, "thousand": 1e3, "bn": 1e9, "mn": 1e6, "兆": 1e12, "億": 1e8, "万": 1e4}
_WORDS = {w: n for n, ws in enumerate(("one หนึ่ง", "two สอง", "three สาม", "four สี่", "five ห้า", "six หก", "seven เจ็ด", "eight แปด",
                                       "nine เก้า", "ten สิบ", "eleven สิบเอ็ด", "twelve สิบสอง"), 1) for w in ws.split()}
# เลขที่ติดกับตัวอักษรละติน (E20, GPT-6.2, B7) เป็นชื่อ ไม่ใช่ค่า
_NUM = re.compile(r"(?<![A-Za-z0-9.])(?<![A-Za-z]-)(\d{1,2}:\d{2}|\d+(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*(" + "|".join(sorted(_UNIT, key=len, reverse=True)) + r")?", re.I)
_RANGE = re.compile(r"\s*(?:[-–—~]|ถึง|to)\s*[\d.,]+\s*(" + "|".join(sorted(_UNIT, key=len, reverse=True)) + r")", re.I)
_MONTHS = ("jan feb mar apr may jun jul aug sep oct nov dec").split()


def values(t, source: bool = False) -> list:
    """[(เลขตามที่เขียน, {ค่าที่ถือว่าเท่ากัน})] · source = ฝั่งหลักฐาน: เติมค่าที่แปลงรูปได้ (พ.ศ./ค.ศ. · เวลาไทย · เลขเป็นคำ · เดือน)"""
    t, out = unicodedata.normalize("NFKC", str(t or "").replace("…", " ; ")), []
    for m in _NUM.finditer(t):
        raw, unit = m[1], _UNIT.get((m[2] or "").lower())
        if not unit and (to := _RANGE.match(t, m.end(1))):  # "1.12–1.69 ล้าน" หน่วยอยู่ที่เลขตัวท้าย
            unit = _UNIT[to[1].lower()]
        if ":" in raw:
            h, mi = map(int, raw.split(":"))
            got = {f"{h}:{mi:02d}"} | ({f"{(h + 7) % 24}:{mi:02d}"} if source else set())
            if source and mi == 0:
                got |= {float(h)}
        else:
            v = float(raw.replace(",", ""))
            # มีหน่วย (ล้าน billion 万) เทียบที่ค่าจริง · เลขเปล่าฝั่งหลักฐานใช้กับหน่วยใดก็ได้ (หน่วยอยู่หัวตาราง) · "2 ล้าน" จึงไม่เท่ากับ "2 thousand"
            got = {round(v * unit, 4), ("มีหน่วย", v) if source else v} if unit else {v} | (set() if source else {("มีหน่วย", v)})
            if source and raw.isdigit():
                got |= {v + 543, v - 543} if 1900 <= v <= 2650 else set()
                got |= {v % 100} if 1900 <= v <= 2650 else set()
                got |= {f"{int(v)}:00"} if v < 24 else set()
        out.append((raw, got))
    if source:
        low = t.casefold()
        out += [(w, {float(n)}) for w, n in _WORDS.items() if (re.search(rf"\b{w}\b", low) if w.isascii() else w in low)]
        out += [(w, {float(n)}) for n, w in enumerate(_MONTHS, 1) if re.search(rf"\b{w}[a-z]*\b", low)]
        out += [(m[0], {float(m[0].replace(",", "."))}) for m in re.finditer(r"(?<![\d.,])\d+,\d{1,2}(?![\d,])", t)]  # ทศนิยมแบบยุโรป 65,96 (ข่าว Puma 16 ธ.ค.)
        out += [(m[0], {float(x) for x in m.groups()}) for m in re.finditer(r"(?<!\d)(\d{1,2})[./](\d{1,2})[./](\d{4})(?!\d)", t)]  # 14.12.2026
        out += [(m[0], {2018.0 + int(m[1]), 2561.0 + int(m[1])}) for m in re.finditer(r"令和(\d+)年", t)]
    return out


def uncovered(text: str, quote: str, about: str = "") -> list:
    """เลขในข้อความที่คำยก (และชื่อกับวันที่ของเอกสาร) ไม่มี · แปลงปี หน่วย และเวลาไทยให้แล้ว"""
    have = set().union(*(v for _, v in values(f"{quote} \n {about}", True)), set())
    return list(dict.fromkeys(raw for raw, v in values(text) if not v & have))


def about_of(src: dict) -> str:
    return " ".join(one_line(src.get(k)) for k in ("ชื่อเอกสาร", "วันที่เผยแพร่"))


reply = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
ans = {}
for r in reply["แถว"]:
    ans.setdefault(one_line(r["รหัส"]), r)
NONE = ("", "ไม่มี", "-")
facts, rows = doc["ข้อเท็จจริง"], doc["กิ่ง"]
by_code = {f["รหัส"]: f for f in facts}
log, done, warned = [], set(), {}
dropped, held_new = set(), []


_TH_MONTHS = [("มกราคม", "ม.ค."), ("กุมภาพันธ์", "ก.พ."), ("มีนาคม", "มี.ค."), ("เมษายน", "เม.ย."), ("พฤษภาคม", "พ.ค."), ("มิถุนายน", "มิ.ย."),
              ("กรกฎาคม", "ก.ค."), ("สิงหาคม", "ส.ค."), ("กันยายน", "ก.ย."), ("ตุลาคม", "ต.ค."), ("พฤศจิกายน", "พ.ย."), ("ธันวาคม", "ธ.ค.")]
_BASE = re.compile(r"(\d[\d.,]*)\s*(?:%|จุด)?\s*(?:จาก|เทียบ)\S{0,14}?(ปีก่อน|เดือนก่อน|ไตรมาสก่อน)")
CAVEAT = re.compile(r"^(?:แต่|และ|ซึ่ง|โดย|จึง|;|\s)*(?:เอกสาร|หน้า|ตาราง|ข้อมูล)?(?:นี้|ที่พบ)?\s*(?:ยัง)?(?:ไม่ได้|ไม่มี|ไม่ใช่|ไม่ระบุ|ไม่พบ|ห้าม|ใช้\S*ไม่ได้)")


def site_name_in(x: str, h: dict) -> bool:
    """ชื่อเว็บของหน้าที่อ้างโผล่ในคำเตือน (เช่น Quartz ระบุว่า…) = ไม่ส่งให้นักเขียน"""
    names = [registry[sid_of[plain(h["url"])]]["ผู้ออกเอกสาร"], *(w for w in re.split(r"[.-]", host(h["url"])) if len(w) >= 5)]
    return registry[sid_of[plain(h["url"])]]["ชนิดแหล่ง"] != "ปฐมภูมิ" and any(flat(n) and flat(n) in flat(x) for n in names)


def frame_lost(old: str, new: str, proof: str) -> str:
    """ตัวเลขที่ไม่บอกว่าของเดือนไหน หรือเทียบกับอะไร คนอ่านใช้ไม่ได้ · เดือนที่คำยกหรือชื่อเอกสารยืนยัน และฐานเทียบของเลขที่ยังอยู่ ห้ามหาย"""
    for both in _TH_MONTHS:
        if any(m in old for m in both) and any(m in proof for m in both) and not any(m in new for m in both):
            return f"ตัดเดือนของข้อมูลทิ้ง ({both[0]}) ทั้งที่เอกสารบอก"
    for m in _BASE.finditer(old):
        if m[1] in new and m[2] not in new:
            return f"ตัดฐานเทียบของ {m[1]} ทิ้ง ({m[2]})"
    return ""


def shorter(text: str, old_q: str, long_q: str, about: str) -> str:
    """คำยกใหม่ยาวเกิน: เก็บคำยกเดิม + ช่วงสั้นรอบเลขที่ยังขาด จากท่อนที่ AI ชี้ (โปรแกรมตัดเอง ไม่แต่ง)"""
    spans = []
    for raw in uncovered(text, old_q, about):
        at = long_q.find(raw)
        if at >= 0:
            a, b = long_q.rfind(" ", 0, max(0, at - 50)) + 1, long_q.find(" ", at + len(raw) + 20)
            spans.append([a, b if b > 0 else len(long_q)])
    merged = []
    for s in sorted(spans):
        if merged and s[0] <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], s[1])
        else:
            merged.append(s)
    return " … ".join([old_q] + [long_q[a:b].strip() for a, b in merged])


def unbacked(h: dict, r: dict) -> list:
    """ข้อที่ผ่านแล้วแต่ขยายคำยกไม่สำเร็จ: วลีที่ AI บอกเองว่าหน้าไม่ได้บอก ยังอยู่ในข้อความ และมีเลขที่คำยกไม่รองรับ
    = ห้ามกลับไปนับว่าผ่าน (ปรึกษา astra 15 ธ.ค. · น้ำมัน B1-2 "+0.75") · ไม่ได้ตัดสินความหมาย แค่เชื่อคำที่ AI ยอมรับเอง ซึ่งโปรแกรมยืนยันด้วยเลข"""
    if not r or h["ซ่อมด้วย"] != "ขยายคำยก":
        return []
    about = about_of(registry[sid_of[plain(h["url"])]])
    out = []
    for x in r.get("ส่วนที่คำยกไม่ได้บอก") or []:
        x = one_line(x)
        if x not in NONE and flat(x) in flat(h["ข้อความ"]):
            out += uncovered(x, h["คำยก"], about)
    return list(dict.fromkeys(out))


def mend(h: dict, r: dict) -> tuple:
    """(เหตุที่ไม่ผ่าน หรือ "", ข้อความ, คำยก) · ทุกด่านเป็นของโปรแกรม"""
    sid = sid_of[plain(h["url"])]
    src = registry[sid]
    texts = [page_text(p) for p in source_files_of(src)]
    if h["ซ่อมด้วย"] == "ขยายคำยก":  # ข้อนี้ผ่านแล้ว: รับแค่คำยกที่ยาวขึ้นและรองรับเลขครบ
        q_new = one_line(r["คำยกใหม่"])
        if len(q_new) > QUOTE_MAX and not gap_of(q_new, texts):
            q_new = shorter(h["ข้อความ"], h["คำยก"], q_new, about_of(src))
        why = "AI ตอบว่าไม่มีท่อนที่รองรับเพิ่ม" if q_new in NONE else gap_of(q_new, texts) or (f"คำยกยาวเกิน {QUOTE_MAX}" if len(q_new) > QUOTE_MAX else "")
        left, before_ = uncovered(h["ข้อความ"], q_new, about_of(src)), uncovered(h["ข้อความ"], h["คำยก"], about_of(src))
        return why or ("คำยกใหม่ไม่ได้รองรับเลขเพิ่ม" if not set(left) < set(before_) else ""), h["ข้อความ"], q_new
    new = one_line(r["ข้อความใหม่"])
    if new in NONE:
        return "AI ตอบว่าซ่อมไม่ได้", "", ""
    extra = [one_line(x) for x in r["ส่วนที่คำยกไม่ได้บอก"] if one_line(x) not in NONE]
    kept = next((x for x in extra if len(flat(x)) >= 3 and flat(x) in flat(new)), "")
    if kept:
        return f"ยังมีส่วนที่คำยกไม่ได้บอกอยู่ในประโยค: {kept[:80]}", new, ""
    media = one_line(r["ชื่อสื่อข่าวในข้อความเดิม"])
    media = "" if media in NONE else media
    if outlet_of(new) or media and flat(media) in flat(new):
        return f"ยังมีชื่อสื่อข่าว {outlet_of(new) or media}", new, ""
    who = one_line(r["ผู้พูดหรือผู้ออกข้อมูล"])
    if who not in NONE and flat(who) in flat(h["ข้อความ"]) and not outlet_of(who) and not (media and flat(media) in flat(who)) and flat(who) not in flat(new):
        return f"ทิ้งชื่อผู้พูดหรือผู้ออกข้อมูล ({who[:60]})", new, ""
    if not media and h["ซ่อมด้วย"] == "เขียนประโยค" and src["ชนิดแหล่ง"] != "ปฐมภูมิ" and who in NONE:
        return "บอกว่าไม่มีชื่อสื่อ แต่ไม่บอกว่าชื่อนั้นเป็นผู้ออกข้อมูล", new, ""
    first = ""
    for q_new in dict.fromkeys([one_line(r["คำยกใหม่"]), h["คำยก"]]):  # คำยกเดิมที่ตรงหน้าอยู่แล้วใช้ต่อได้ ถ้ารองรับเลขครบ
        why = "ไม่มีคำยก" if q_new in NONE else gap_of(q_new, texts) or (f"คำยกยาวเกิน {QUOTE_MAX}" if len(q_new) > QUOTE_MAX else "")
        lost = [] if why else uncovered(new, q_new, about_of(src))
        why = why or (f"เลขในประโยคไม่มีในคำยก: {', '.join(lost)}" if lost else "")
        why = why or frame_lost(h["ข้อความ"], new, f"{q_new} {about_of(src)}")
        twin = "" if why else next((f["รหัส"] for f in facts if f["กิ่ง"] == h["กิ่ง"] and f["รหัส"] != h["รหัส"] and f["ตรวจคำยก"] == "ตรง" and flat(new) in flat(f["ข้อความ"])), "")
        why = why or (f"เหลือเท่ากับ {twin} แล้ว ไม่นับซ้ำ" if twin else "")
        if not why:
            return "", new, q_new
        first = first or why
    return first, new, ""


for h in todo:
    r = ans.get(h["รหัส"])
    why, new, q_new = ("เกินจำนวนข้อที่ซ่อมต่อข่าว" if h not in work else "AI ไม่ได้ตอบข้อนี้", "", "") if h not in work or not r else mend(h, r)
    log.append({"รหัส": h["รหัส"], "งาน": h["ซ่อมด้วย"], "ผล": why or "ซ่อมแล้ว", "ข้อความเดิม": h["ข้อความ"], "คำยกเดิม": h["คำยก"],
                "ข้อความใหม่": new, "คำยกใหม่": q_new or (r or {}).get("คำยกใหม่", ""), "ส่วนที่ตัด": (r or {}).get("ส่วนที่คำยกไม่ได้บอก", [])})
    print(h["รหัส"], h["ซ่อมด้วย"], "→", why or "ซ่อมแล้ว")
    if why:
        if (bad := unbacked(h, r)) and (old := by_code.get(h["รหัส"])) and old["ตรวจคำยก"] == "ตรง":
            # สัญญาไฟล์มีสามค่า 6.1 ไม่รับค่าอื่น (ข่าว Puma 16 ธ.ค. ทั้งข่าวค้างที่ 6.1) · เหตุเต็มอยู่ใน พบแต่ตรวจไม่ได้
            old["ตรวจคำยก"] = "ไม่พบในต้นฉบับ"  # 5.6 ส่งต่อเป็น "ห้ามใช้เป็นข้อเท็จจริง" ข้อความเดิมยังอยู่ให้ย้อนดูได้
            dropped.add(h["รหัส"])
            held_new.append({**{x: v for x, v in h.items() if x != "ท่อนในหน้า"}, "เหตุ": f"AI บอกเองว่าหน้าไม่ได้บอก และเลข {', '.join(bad)} ไม่อยู่ในคำยก · ขยายคำยกไม่สำเร็จ ({why})"})
            log[-1]["ผล"] = f"{why} → ระงับ ไม่นับว่าตรวจแล้ว (เลข {', '.join(bad)} ไม่มีหลักฐาน)"
            print("   ระงับ", h["รหัส"], bad)
        continue
    fact = {"รหัส": h["รหัส"], "หัวข้อ": h["หัวข้อ"] or "ข้อเท็จจริง", "ข้อความ": new, "แหล่ง": sid_of[plain(h["url"])], "คำยก": q_new,
            "ตรวจคำยก": "ตรง", "ชนิด": h["ชนิด"], "กิ่ง": h["กิ่ง"]}
    if h["รหัส"] in by_code:
        by_code[h["รหัส"]].update(fact)
    else:
        facts.append(fact)
        by_code[h["รหัส"]] = fact
    done.add(h["รหัส"])
    if h["ซ่อมด้วย"] != "ขยายคำยก" and (warn := [one_line(x) for x in r["ส่วนที่คำยกไม่ได้บอก"] if CAVEAT.match(one_line(x))
                                                and flat(x) in flat(h["ข้อความ"]) and not outlet_of(x) and not (site_name_in(x, h))]):
        warned.setdefault(h["กิ่ง"], []).append(f"{h['รหัส']}: {' · '.join(warn)}")  # คำเตือนของนักเจาะยกมาเป็นคำยกไม่ได้ แต่ห้ามหาย: ย้ายไปช่องว่าง
order = {b["รหัส"]: n for n, b in enumerate(rows)}
facts.sort(key=lambda f: (order.get(f["กิ่ง"], 99), int(f["รหัส"].rsplit("-", 1)[1])))
held = [h for h in doc.get("พบแต่ตรวจไม่ได้") or [] if h["รหัส"] not in done] + held_new
first_said = sheet.get("นักเจาะตอบ") or {}
for b in rows:
    k = b["รหัส"]
    if not any(h["กิ่ง"] == k and (h["รหัส"] in done and h["ซ่อมด้วย"] != "ขยายคำยก" or h["รหัส"] in dropped) for h in todo):
        continue
    mine, left = [f for f in facts if f["กิ่ง"] == k and f["ตรวจคำยก"] == "ตรง"], [h for h in held if h["กิ่ง"] == k]
    gap = re.sub(r"( · )?มี \d+ ข้อที่พบแล้วแต่ยังตรวจไม่ผ่าน ห้ามเขียนว่าไม่มีข้อมูลเรื่องนี้ และห้ามเขียนเหมือนรู้แล้ว$", "", b["ช่องว่าง"])
    if k in warned:
        gap = (gap + " · " if gap else "") + "คำเตือนของนักเจาะ " + " | ".join(warned[k])
    if left:
        gap = (gap + " · " if gap else "") + f"มี {len(left)} ข้อที่พบแล้วแต่ยังตรวจไม่ผ่าน ห้ามเขียนว่าไม่มีข้อมูลเรื่องนี้ และห้ามเขียนเหมือนรู้แล้ว"
    said = first_said.get(k)
    b.update({"สถานะหลักฐาน": "ตรวจผ่าน" if mine else "พบแต่ตรวจไม่ได้", "คำตอบสั้น": " ".join(f["ข้อความ"] for f in mine), "ช่องว่าง": gap,
              "ผล": said if not left and said in ("ได้คำตอบ", "ได้บางส่วน") else "ได้บางส่วน",
              "ข้อเท็จจริง": [f["รหัส"] for f in facts if f["กิ่ง"] == k]})
doc.pop("พบแต่ตรวจไม่ได้", None)
if held:
    doc["พบแต่ตรวจไม่ได้"] = held
notes = doc.get("โปรแกรมปรับให้") or []
notes += [f"{x['รหัส']}: {x['งาน']} → {x['ผล']}" for x in log]
doc["โปรแกรมปรับให้"] = notes
if len(json.dumps(doc, ensure_ascii=False).encode("utf-8")) > 64 * 1024:
    stop(f"{FACT_F} หลังซ่อมใหญ่เกิน 64 KB")
problems = notes + [f"{h['รหัส']}: {h['เหตุ']}" for h in held]
ids = [b["รหัส"] for b in rows]
skipped = [(x["url"], x["เหตุ"]) for x in doc.get("ดึงไม่ได้") or [] if x["เหตุ"].startswith("ไม่ได้ดึง")]
cell = lambda s: one_line(s).replace("|", "/")  # noqa: E731
md = [f"# ผลกิ่ง — {code}", "", f"- กิ่งที่ค้น: {', '.join(ids)} · ข้อเท็จจริง {len(facts)} ข้อ (ตรวจคำยกตรง {sum(f['ตรวจคำยก'] == 'ตรง' for f in facts)} ข้อ)", ""]
for row in rows:
    md += [f"## กิ่ง {row['รหัส']} · {cell(row['คำถาม'])}", "", f"- ผล: {row['ผล']} · ความต้องการของคนอ่าน: {cell(row['ความต้องการแฝง'])}",
           f"- คำตอบสั้น: {cell(row['คำตอบสั้น']) or '-'}", ""]
    mine = [f for f in facts if f["กิ่ง"] == row["รหัส"]]
    if mine:
        md += ["| รหัส | หัวข้อ | ข้อความ | คำยกจากเอกสาร | ตรวจคำยก | แหล่ง |", "|---|---|---|---|---|---|",
               *[f"| {f['รหัส']} | {cell(f['หัวข้อ'])} | {cell(f['ข้อความ'])} | {cell(f['คำยก'])} | {f['ตรวจคำยก']} | {f['แหล่ง']} |" for f in mine], ""]
    md += [f"- ช่องว่างที่ห้ามเขียนเกิน: {cell(row['ช่องว่าง']) or '-'}", f"- คำค้นที่ใช้: {cell(' · '.join(row['คำค้นที่ใช้'])) or '-'}", ""]
md += ["## ทะเบียนแหล่ง", "", "| แหล่ง | ผู้ออกเอกสาร | ชื่อเอกสาร | วันที่เผยแพร่ | ไฟล์ต้นฉบับ |", "|---|---|---|---|---|",
       *[f"| {sid} | {cell(s['ผู้ออกเอกสาร'])} | {cell(s['ชื่อเอกสาร'])} | {s['วันที่เผยแพร่'] or '-'} | "
         + (" ".join(f"[{n}]({n})" for n in s["ไฟล์ต้นฉบับ"]) if s["ไฟล์ต้นฉบับ"] else f"ดึงไม่ได้ ({cell(s['ดึง'])})") + " |"
         for sid, s in registry.items()], ""]
if skipped:
    md += [f"- ไม่ได้ดึง: {u} · {e}" for u, e in skipped] + [""]
if problems:
    md += ["## ข้อที่โปรแกรมปรับหรือพักไว้ (ไม่ใช้เขียน)", "", *[f"- {cell(x)}" for x in problems], ""]
md += ["## ไฟล์ที่ส่งต่อ", "", f"- ข้อเท็จจริงกิ่งสำหรับโปรแกรม: [{FACT_F}]({FACT_F})", "- ทุกไฟล์ที่รับมาส่งต่อครบตรงทุกไบต์", ""]
mine_p = {fact_p, find(MD_F), sheet_p}  # สามไฟล์นี้กล่องนี้เขียนใหม่หรือใช้จบแล้ว · ที่เหลือส่งต่อตรงทุกไบต์
keep = [f for f in keep_all([]) if f["from"] not in mine_p]
out = keep + [{"name": f"{code}/{FACT_F}", "json": doc}, {"name": f"{code}/{MD_F}", "text": "\n".join(md)},
              {"name": f"{code}/{LOG_F}", "json": {"ข่าว": code, "ข้อ": log}}]
print(f"ข่าว {code} → ซ่อมได้ {len(done)} จาก {len(todo)} ข้อ")
answer({"port": PORT, "files": out})
