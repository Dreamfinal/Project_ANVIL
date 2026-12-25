"""กติกาของกล่อง "5.3 นักเจาะกิ่ง" (กรุ๊ป 5 · กิ่ง v2 · เฝ้า 3 · ชุด D · 4 ธ.ค. 2569) · AI คิดอย่างเดียว + ค้นเว็บอิสระ
งานเดียวค้นทุกกิ่งที่ 5.2 ตัดแต่งกิ่งให้ "ค้นเอกสาร" (ไม่เกิน 2 กิ่ง · งบรายกิ่ง: ค้นราว 6 ครั้ง อ้างหน้าเว็บไม่เกิน 3 หน้า)
แทน 6.3 ส่งกิ่งไปค้นทีละกิ่ง + ทีมค้น (กรุ๊ป 3) ของต้นไม้ ซึ่งต้องวนกลับและจับคู่ · ที่นี่เป็นเส้นตรง ไม่มีประตูจับคู่
before: ทำคำสั่งจากกิ่งที่เลือก + ลำต้นสั้นๆ (กันค้นซ้ำ) · ไม่มีกิ่งค้นเอกสาร = บอก AI ให้ตอบว่างโดยไม่ค้น
after:  ตรวจลิงก์ทุกลิงก์ด้วยด่านตรวจลิงก์รุ่น 4 ของนักเจาะ (ลอกฟังก์ชันมาตรงตัว ดูหัวข้อ "วางจากนักเจาะ") · ดึงทุกหน้าในช่อง
        ต้นฉบับ มาเขียน <id>/ต้นฉบับ/กิ่ง-<กิ่ง>-<n>-<เว็บ>.md เอง ไม่ผ่าน AI (ตัวดึงฝังของนักเจาะ fetch_text.py) · หาคำยกทุกข้อ
        ในหน้าที่ดึงมา (ไม่สนช่องว่าง) ใส่ ตรวจคำยก · ใส่รหัส B<กิ่ง>-<n> และทะเบียนแหล่ง S ของไฟล์นี้
        → ผลกิ่ง-<id>.md + _ข้อเท็จจริงกิ่ง-<id>.json · ไม่มีกิ่งค้นเอกสาร = ส่งผ่าน (ไม่เพิ่มไฟล์)
ผิดครั้งแรก = ให้ AI ตอบใหม่พร้อมเหตุผล · ครั้งที่สองขึ้นไป: ลิงก์ที่ยังผิดยังตีกลับ (แบบนักเจาะ) ส่วนข้ออื่นปรับเป็นทางที่อ้างน้อยกว่า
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
import base64
import html.parser
import os
import tempfile
import threading
import time
import types
import urllib.parse
import zlib

PORT = "ผลกิ่ง"
PER_BRANCH, SRC_MAX = 4, 8  # หน้าเว็บที่อ้างได้ต่อกิ่ง · ทั้งงาน (เพดาน 8 หน้าเท่านักเจาะลำต้นของชุด C)
SRC_KINDS = ["ปฐมภูมิ", "ทุติยภูมิ", "ตติยภูมิ"]  # = ชุด C
KINDS_OK = ["ข้อเท็จจริง", "ความเห็น", "คาดการณ์"]
RESULTS = ("ได้คำตอบ", "ได้บางส่วน", "ไม่พบ")
PICK_F, CARD_F = f"_กิ่งที่เลือก-{code}.json", f"_แก่นข่าว-{code}.json"
FACT_F, MD_F = f"_ข้อเท็จจริงกิ่ง-{code}.json", f"ผลกิ่ง-{code}.md"
card_p, pick_p = find(CARD_F), find(PICK_F)
missing = [what for what, p in ((f"ข่าวต้นทาง (ข่าวต้นทาง-{code}.md)", raw_p), ("ผลเจาะ", dig_p), ("ข้อเท็จจริงลำต้น", facts_p),
                                ("ใบแก่นข่าว", card_p), ("กิ่งที่เลือก (5.2)", pick_p)) if not p]
if missing:
    stop(f"ข่าว {code}: ชิ้นงานขาด {', '.join(missing)} · นักเจาะกิ่งต้องได้ชิ้นงานที่ผ่าน 5.2 แล้ว จึงพักงานไว้")
if not (caps.get("form_web_search") and caps.get("form_web_pages")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ค้นเว็บในโหมดแบบฟอร์มหรือส่งรายการหน้าเว็บไม่ได้) · อัปเดต ANVIL ก่อน")
picked = json_of(pick_p, PICK_F)
card = json_of(card_p, CARD_F)
chosen = [b for b in picked.get("กิ่ง") or [] if b.get("ทาง") == "ค้นเอกสาร" and b.get("ใบค้น")]
if picked.get("ทางค้นเอกสาร") not in ("ค้น", "ข้าม") or (picked["ทางค้นเอกสาร"] == "ค้น") != bool(chosen):
    stop(f"{PICK_F}: ช่อง ทางค้นเอกสาร ไม่ตรงกับกิ่งที่เลือก (ได้ {picked.get('ทางค้นเอกสาร')!r} · กิ่งค้นเอกสาร {len(chosen)} กิ่ง)")

host = lambda u: u.split("/")[2].lower() if u.count("/") >= 2 else ""  # noqa: E731
# ---- บัญชีเว็บดึงไม่ได้ (แผนแก้ลำต้น 1 ฉบับ 2 · 8 ธ.ค. 2569 · คุณTop "ลองเข้าดูก่อน ถ้าดึงไม่ได้ก็บันทึกใส่ blacklist จะได้ไม่เข้าซ้ำ") ----
# ไฟล์บนเครื่องรับงานแต่ละเครื่อง (เว็บปฏิเสธตามเครื่องและเน็ตของเครื่องนั้น) · โปรแกรมจดและตัดสินเองทั้งหมด AI แค่เห็นรายชื่อ
#   จด: ทุกงานของนักค้นจดผลดึงของแต่ละเว็บ (เว็บเดียวกันหลายหน้าในงานเดียว = 1 ผล: ได้สักหน้า = ได้)
#   เข้าบัญชี: ไม่เคยเข้าได้ใน BLOCK_DAYS วัน และ (ปฏิเสธตรง http 401/403/451 · หรือล้มชั่วคราวติดกัน 2 งาน)
#             หรือล้มติดกัน 3 งาน (เว็บที่เคยเข้าได้แล้วเลิกให้เข้า) · เว็บที่ได้บ้างไม่ได้บ้างจึงไม่เข้าบัญชี
#   ใช้: ก่อนค้นแนบรายชื่อให้นักค้น · หลังค้นตัดแหล่งของเว็บในบัญชีก่อนดึง (ไม่เข้าซ้ำ)
#   ออก: ครบ BLOCK_DAYS วันนับจากวันเข้าบัญชี ไม่ตัดแล้ว (ให้ลองใหม่) · เข้าได้ = ออก · ล้มอีก = เข้าบัญชีใหม่อีก BLOCK_DAYS วัน
# ข้อยกเว้น: ไม่ใช่ของ ANVIL (ไฟล์ข้างนอกระบบ ไม่เห็นบนจอ) เพราะคุณTop เลือก "เก็บเป็นไฟล์บนเครื่องรับงาน" (8 ธ.ค.) ·
#   ดูบัญชี: work/เฝ้า3_ต้นไม้_8ธค/สคริปต์/ดูบัญชีเว็บ.py · ANVIL_BLOCKED_SITES = ที่อยู่ไฟล์อื่น (ใช้ในเทสต์เท่านั้น)
import os
import time

BLOCK_FILE = Path(os.environ.get("ANVIL_BLOCKED_SITES") or Path.home() / ".anvil" / "ลำต้น_เว็บดึงไม่ได้.json")
BLOCK_DAYS = 7
BLOCK_SHOW = 80  # รายชื่อที่แนบให้นักค้นไม่เกินเท่านี้ (ล้มบ่อยก่อน)
HARD = re.compile(r"http=(401|403|451)\b")
SOFT = ("ดึงไม่ได้ (", "ดึงไม่เสร็จใน", "หน้านี้ไม่มีข้อความ")  # เหตุที่เป็นเรื่องของเว็บ · PDF อ่านไม่ได้ ไม่ใช่หน้า HTML ฯลฯ ไม่จด
# บัญชีตั้งต้น: ล้ม ≥ 3 ครั้งและไม่เคยเข้าได้ในการวัดลำต้น 3 รอบ (ผล/นับเว็บดึงไม่ได้.out.txt) · เครื่องที่มีไฟล์แล้วใช้ของไฟล์
SEED_DAY = "2026-12-08T00:00:00+07:00"
SEED = {"sec.gov": "ดึงไม่ได้ (http=403)", "sec.or.th": "ดึงไม่ได้ (http=403)", "investing.com": "ดึงไม่ได้ (http=403)",
        "marketscreener.com": "ดึงไม่ได้ (http=403)", "bls.gov": "ดึงไม่ได้ (http=403)", "cmegroup.com": "ดึงไม่เสร็จใน 80 วินาที"}
ICT = datetime.timezone(datetime.timedelta(hours=7))


def site_of(u: str) -> str:
    return host(u).rpartition("@")[2].split(":")[0].removeprefix("www.")


def block_read() -> dict:
    """บัญชีทั้งเล่ม {เว็บ: บันทึก} · ไม่มีไฟล์หรือไฟล์เสีย = บัญชีตั้งต้น · เว็บตั้งต้นที่ไฟล์ยังไม่มี เติมให้"""
    book = {}
    for _ in range(5):
        try:
            book = json.loads(BLOCK_FILE.read_text(encoding="utf-8")).get("เว็บ") or {}
            break
        except FileNotFoundError:
            break
        except (OSError, ValueError, AttributeError):  # อีกงานกำลังเขียนทับ หรือไฟล์เสีย
            time.sleep(0.2)
    for k, why in SEED.items():
        book.setdefault(k, {"เข้าบัญชี": SEED_DAY, "เหตุล่าสุด": why, "ล้มติดกัน": 3, "ล้มรวม": 3, "ได้รวม": 0,
                            "ที่มา": "บัญชีตั้งต้น (วัดลำต้น 3 รอบ 8 ธ.ค. 2569)"})
    return book


def block_listed(book: dict, now: datetime.datetime) -> dict:
    """เว็บที่อยู่ในบัญชีตอนนี้ (ยังไม่ครบ BLOCK_DAYS วันนับจากวันเข้าบัญชี)"""
    out = {}
    for k, e in book.items():
        try:
            since = datetime.datetime.fromisoformat(e["เข้าบัญชี"]) if e.get("เข้าบัญชี") else None
        except (TypeError, ValueError):
            since = None
        if since and now - since < datetime.timedelta(days=BLOCK_DAYS):
            out[k] = e
    return out


def block_mark(e: dict, err: str | None, url: str, now: datetime.datetime) -> bool:
    """จดผลดึง 1 ครั้งของเว็บหนึ่งลงบันทึก e · คืน True ถ้าเว็บนี้เพิ่งเข้าบัญชี"""
    stamp = now.isoformat(timespec="seconds")
    if err is None:
        e.update({"ได้รวม": int(e.get("ได้รวม") or 0) + 1, "เข้าได้ล่าสุด": stamp, "ล้มติดกัน": 0, "เข้าบัญชี": None})
        return False
    streak = int(e.get("ล้มติดกัน") or 0) + 1
    e.update({"ล้มรวม": int(e.get("ล้มรวม") or 0) + 1, "ล้มติดกัน": streak, "ล้มล่าสุด": stamp, "เหตุล่าสุด": err[:200],
              "ลิงก์ล่าสุด": url[:300]})
    try:
        last_ok = datetime.datetime.fromisoformat(e["เข้าได้ล่าสุด"]) if e.get("เข้าได้ล่าสุด") else None
    except (TypeError, ValueError):
        last_ok = None
    fresh_ok = bool(last_ok and now - last_ok < datetime.timedelta(days=BLOCK_DAYS))
    if (not fresh_ok and (HARD.search(err) or streak >= 2)) or streak >= 3:
        e["เข้าบัญชี"] = stamp
        return True
    return False


def block_write(results: dict, now: datetime.datetime) -> list:
    """จดผลของงานนี้ {เว็บ: (เหตุ หรือ None ถ้าเข้าได้, ลิงก์)} ลงไฟล์ (ล็อกด้วยโฟลเดอร์ · งานพร้อมกันหลายงานไม่ทับกัน)
    คืนรายชื่อเว็บที่เพิ่งเข้าบัญชี · เขียนไม่ได้ = ยกเว้นขึ้นไปให้ผู้เรียกจดเป็นหมายเหตุ (งานไม่พัง)"""
    BLOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    lock = BLOCK_FILE.with_name(BLOCK_FILE.name + ".lock")
    t0 = time.monotonic()
    while True:
        try:
            os.mkdir(lock)
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > 60:  # งานที่ถือล็อกตายไปแล้ว
                    os.rmdir(lock)
                    continue
            except OSError:
                pass
            if time.monotonic() - t0 > 30:
                raise TimeoutError("รอล็อกของบัญชีเว็บเกิน 30 วินาที")
            time.sleep(0.1)
    try:
        book = block_read()
        new = [k for k, (err, url) in sorted(results.items()) if block_mark(book.setdefault(k, {}), err, url, now)]
        tmp = BLOCK_FILE.with_name(f"{BLOCK_FILE.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps({"รุ่น": 1, "เว็บ": book}, ensure_ascii=False, indent=1), encoding="utf-8")
        for k in range(50):  # Windows: แทนที่ไม่ได้ขณะอีกงานเปิดอ่าน รอแล้วลองใหม่
            try:
                os.replace(tmp, BLOCK_FILE)
                break
            except PermissionError:
                if k == 49:
                    raise
                time.sleep(0.1)
        return new
    finally:
        os.rmdir(lock)


if stage == "before":
    if not chosen:
        answer({"attach": [], "prompt": "## ไม่มีกิ่งให้ค้น\nบก.กิ่งไม่ได้เลือกกิ่งค้นเอกสารสำหรับข่าวนี้ ให้ตอบ กิ่ง เป็น [] และ ต้นฉบับ เป็น [] "
                                       "โดยไม่ต้องค้นเว็บ กติกาจะส่งชิ้นงานผ่านไปเอง"})
        sys.exit(0)
    body = {"วันที่ข่าว": news_time, "ผู้อ่าน": reader,
            "กิ่งที่ต้องค้น": [{"รหัส": b["รหัส"], "คำถาม": b.get("คำถาม"), "ความต้องการแฝง": b.get("ความต้องการแฝง"),
                               "ทิศ": b.get("ทิศ"), "ใบค้น": b["ใบค้น"]} for b in chosen],
            "แก่นข่าว": {"แก่น": card.get("แก่น"), "ยังไม่รู้": card.get("ยังไม่รู้")},
            "ลำต้นสั้นๆ": {"ข่าวต้นทาง": news, "ข้อเท็จจริงลำต้น": [{"รหัส": f["รหัส"], "ข้อความ": f["ข้อความ"]}
                                                                    for f in (trunk or {}).get("ข้อเท็จจริง", [])],
                          "คำตอบสั้นของนักเจาะ": dig.get("คำตอบสั้น", "")}}
    print(f"ข่าว {code} · กิ่งที่ต้องค้น {', '.join(b['รหัส'] for b in chosen)}")
    listed = block_listed(block_read(), datetime.datetime.now(ICT))
    tip = ("\n\n## เว็บที่ตัวดึงหน้าของเครื่องนี้เข้าไม่ได้\n" + ", ".join(sorted(listed, key=lambda k: (-int(listed[k].get("ล้มรวม") or 0), k))[:BLOCK_SHOW])
           + "\nหน้าบนเว็บเหล่านี้อ้างแล้วเสียเปล่า ให้หาหน้าอื่นที่ลงข้อเท็จจริงเดียวกัน เช่น หน้าของหน่วยงานหรือบริษัทเจ้าของเรื่อง") if listed else ""
    answer({"attach": [], "prompt": "## งานของรอบนี้\n" + json.dumps(body, ensure_ascii=False) + tip})
    sys.exit(0)

reply = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
r = reply["record"]
if not chosen:
    print(f"ข่าว {code}: ไม่มีกิ่งค้นเอกสาร ส่งผ่าน")
    answer({"port": PORT, "files": keep_all([])})
    sys.exit(0)
last = int(info.get("attempt") or 1) >= 2

# ==== ด่านตรวจลิงก์รุ่น 4: ส่วนเดียวกับนักเจาะลำต้นของชุด C ทุกตัวอักษร (ตรวจลิงก์รุ่น4.py.part · ใส่ r = คำตอบ ตีกลับเองเมื่อผิด) ====
WEB_LINKS = True
# ---- (วางจากชุด C: ตรวจลิงก์รุ่น4 sha256 8e9d23f2848f8c0a… ด้วย ใหม่/ประกอบ.py · ห้ามแก้ตรงนี้)
# --- links (29 Nov 2026, คุณTop "กลับไปเฝ้า 3 2.1"): an AI does not copy a link, it types it again, and long links that
# spell Thai in %E0%B8%.. come out bent (12860013: 2.1 typed the report's download link with Thai letters inside the
# code, 2.2 typed it again bent another way, and every box after carried it to the articles). So every link in the
# answer is checked here, where it is born. WEB_LINKS False (a box with no internet): a link must be in its files.
# Round 2 (29 Nov 2026 evening, คุณTop "อนุญาต เริ่มเลย", phase 7 item 224): 2.1 then typed 4 links of 3 news with
# letters missing and the code still whole (12860055 "เปิดประวัต" → "ปิดประวัต", 12860053 "responds+to+Taiwan" →
# "responds+Taiwan"), which round 1 could not see. A worker with item 224 writes _form_web.json, the pages its search
# tool found or opened, with the addresses the tool gave: a link of the answer must be one of those or of the files.
# Mended without asking: the same page written decoded or without the last /, a link cut short, a link with letters
# (not digits: Q2 / Q3 are other papers) left out, a bent one close to one link. No clear match = answer again.
# A worker before item 224 (no list): a link that is not bent passes, as in round 1.
import difflib
import urllib.parse
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")
THAI = re.compile(r"[฀-๿]")
bent = lambda u: bool(re.search(r"%(?![0-9A-Fa-f]{2})", u) or (THAI.search(u) and re.search(r"%E0%B[89]", u, re.I)))
plain = lambda u: urllib.parse.unquote(u).rstrip("/")
host = lambda u: u.split("/")[2].lower() if u.count("/") >= 2 else ""
good = {u.rstrip(".,;:") for p in inputs if p.endswith((".md", ".txt", ".json"))
        for u in LINK.findall((job / p).read_text(encoding="utf-8-sig", errors="replace")) if not bent(u.rstrip(".,;:"))}
web, pages = None, []
if WEB_LINKS and (job / "_form_web.json").exists():
    try:
        pages = [p for p in json.loads((job / "_form_web.json").read_text(encoding="utf-8")).get("pages") or []
                 if isinstance(p, dict) and isinstance(p.get("url"), str) and not bent(p["url"])]
        web = [p["url"] for p in pages]
    except (ValueError, AttributeError):
        web, pages = None, []
known = good | set(web or [])
by_plain = {}
for g in known:
    by_plain.setdefault(plain(g), set()).add(g)


def dropped(u: str, g: str) -> bool:
    """u = g with a few letters left out (not digits), same site."""
    a, b = plain(u), plain(g)
    if host(u) != host(g) or not 0 < len(b) - len(a) <= 12:
        return False
    ops = difflib.SequenceMatcher(None, b, a, autojunk=False).get_opcodes()
    return all(o[0] in ("equal", "delete") for o in ops) and \
        not any(ch.isdigit() for o in ops if o[0] == "delete" for ch in b[o[1]:o[2]])


def mend(u: str) -> str | None:
    if u in known:
        return u
    same = by_plain.get(plain(u)) or set()
    if len(same) == 1:
        return next(iter(same))
    # before "cut short": a clean address of a page the tool gave with ?trk= is that page, kept clean (round 3)
    g = same_page(u)
    if g:
        return g
    longer = [g for g in known if g.startswith(u) and len(g) > len(u)]
    # cut short, maybe inside a %XX (then only that last bit is bent)
    if len(longer) == 1 and not bent(re.sub(r"%[0-9A-Fa-f]?$", "", u)) and u.split("://", 1)[-1].strip("/").count("/"):
        return longer[0]
    twins = [g for g in known if dropped(u, g)]
    if len(twins) == 1:
        return twins[0]
    # Round 3 (30 Nov 2026, คุณTop "ช่วยแก้ปัญหานี้ด้วย"): 7 news of the day were lost after 3 tries each, and 17 of the
    # 21 tries had opened the very page they cited but wrote its address another way than the tool gave it: AP's
    # address with the story's words before its id (tool: apnews.com/article/<id>), CME's page as .html (tool: the
    # same page with ?videoId=…), Nikkei's /en/ page of the same day, a Kiplinger address with 4 words left out, and
    # 1,100–1,400-letter Thai addresses of bangchak.co.th / sermsang.com typed again with a letter or two wrong (the
    # old near match below fits only a link bent after its ?). Each of these mends to the tool's address of that
    # page, and only when exactly one page fits.
    # Round 4 (1 Dec 2026, the team via คุณTop, "ทำตามแผน"): 2.1 lost 12859681 and 12860076 after 3 tries each. The
    # tool's StreetInsider address is "as%C2%A0rifts%2Bemerge" (a no-break space and plus signs between words in the
    # site's own address); the AI typed it right once and as "rifts%C2%A0emerge" in the same answer, 6 tries of 6.
    # Nothing in ANVIL changed it. same_words mends it to the tool's address, letter for letter.
    for g in [same_words(u), same_id(u), same_stem(u), fewer_words(u)]:
        if g:
            return g
    if bent(u):
        # bent only after the ? (round 1: PCD's file link with its Thai name in &n=…): the close one of that address
        near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in known
                       if g.split("?", 1)[0] == u.split("?", 1)[0]), reverse=True)
        if near and near[0][0] >= 0.8 and (len(near) == 1 or near[0][0] - near[1][0] >= 0.05):
            return near[0][1]
        return None
    if not WEB_LINKS or web is not None:
        return None
    return u


def parts(u: str) -> tuple[str, str, str]:
    """(site without www., path without .html/.htm/.aspx/.php and the last /, query) of a link, decoded"""
    s = urllib.parse.urlsplit(urllib.parse.unquote(u))
    return (s.netloc.lower().removeprefix("www."), re.sub(r"\.(html?|aspx|php)$", "", s.path.rstrip("/"), flags=re.I),
            s.query)


def only(found: list[str]) -> str | None:
    found = list(dict.fromkeys(found))
    return found[0] if len(found) == 1 else None


def same_page(u: str) -> str | None:
    """the page written with or without www., .html, the last /, a 2-letter language folder (/en/), or (when the
    answer has none) the tool's ?query: the tool's address of it"""
    h, p, q = parts(u)
    lang = lambda path: re.sub(r"^/[a-z]{2}(?=/)", "", path)  # noqa: E731
    g = only([g for g in known if parts(g)[0] == h and parts(g)[1] == p and (not q or parts(g)[2] == q)])
    if g and not q:
        # the answer's own address had no ?query: the tool's without its ?trk= / ?videoId= / ?fresh= add-on
        return urllib.parse.urlsplit(g)._replace(query="", fragment="").geturl()
    return g or only([g for g in known if parts(g)[0] == h and lang(parts(g)[1]) == lang(p) and parts(g)[2] == q])


def same_id(u: str) -> str | None:
    """the page's own id (16+ hex letters with digits, as AP's) in one known address of the site"""
    h, p, _ = parts(u)
    ids = [t for t in re.findall(r"(?<![0-9a-z])[0-9a-f]{16,}(?![0-9a-z])", p.lower())
           if re.search(r"\d", t) and re.search(r"[a-f]", t)]
    return only([g for t in ids for g in known if parts(g)[0] == h and t in parts(g)[1].lower()])


SEP = re.compile(r"[+\s ​]+")
words = lambda u: SEP.sub(" ", urllib.parse.unquote(u)).strip().rstrip("/")  # noqa: E731


def same_words(u: str) -> str | None:
    """the same address with other marks between its words (+ · %2B · %20 · %C2%A0 no-break space · a space): the one
    known address it fits, as the tool or the file wrote it. The answer's own way is never kept, so a "+" and a space
    that lead to two pages on some site can't send a reader to a page nobody opened."""
    w = words(u)
    return only([g for g in known if parts(g)[0] == parts(u)[0] and words(g) == w])


def nearest(u: str) -> str | None:
    """the known address of the same site closest to u (for the message only, never to mend)"""
    near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in known
                   if parts(g)[0] == parts(u)[0]), reverse=True)
    return near[0][1] if near and near[0][0] >= 0.8 else None


def where_apart(u: str, g: str) -> str:
    """ "from letter N: sent `…` · in the file `…`": the part that differs, with a few letters around it"""
    i = next((k for k, (a, b) in enumerate(zip(u, g)) if a != b), min(len(u), len(g)))
    j = 0
    while j < min(len(u), len(g)) - i and u[-1 - j] == g[-1 - j]:
        j += 1
    cut = lambda s: s[max(0, i - 8):len(s) - max(0, j - 8)]  # noqa: E731
    return (f"ต่างกันตั้งแต่ตัวที่ {i + 1}: ลิงก์ที่ส่งมาตรวจ `{cut(u)}` · "
            f"{'ลิงก์ในไฟล์ที่แนบ' if g in good else 'ลิงก์ที่เครื่องมือให้'} `{cut(g)}` (ทั้งเส้น: {g[:300]})")


def same_stem(u: str) -> str | None:
    """a long address typed again wrong after its last folder with a number (…/bangchak-news/2062/, …/206843/): the
    one known address of the site that starts with that"""
    h, p, _ = parts(u)
    m = re.match(r"^(.*/[^/]*\d[^/]*)/[^/]{20,}$", p)
    return only([g for g in known if m and parts(g)[0] == h and parts(g)[1].startswith(m.group(1) + "/")])


def fewer_words(u: str) -> str | None:
    """the last folder with up to 6 words (no numbers) left out of a known one: same site and folders before it"""
    h, p, q = parts(u)
    head, _, last = p.rpartition("/")
    mine = last.lower().split("-")

    def fits(g: str) -> bool:
        gh, gp, gq = parts(g)
        ghead, _, glast = gp.rpartition("/")
        theirs = glast.lower().split("-")
        if gh != h or ghead != head or gq != q or not 0 < len(theirs) - len(mine) <= 6 or len(mine) < 3:
            return False
        it = iter(theirs)
        if not all(w in it for w in mine):
            return False
        left = list(theirs)
        for w in mine:
            left.remove(w)
        return not any(ch.isdigit() for w in left for ch in w)
    return only([g for g in known if fits(g)])


def tool_pages_of(u: str) -> list[str]:
    """what the tool gave of this site, for the message: opened pages first, short ones first"""
    h = parts(u)[0]
    seen = {p["url"]: p.get("seen") for p in pages} if pages else {}
    mine = [g for g in known if parts(g)[0] == h]
    return sorted(mine, key=lambda g: (seen.get(g) != "เปิดอ่าน", len(g)))[:5]


wrong = []


def mended(x):
    if isinstance(x, str):
        def one(m):
            u = m.group(0).rstrip(".,;:")
            g = mend(u)
            if g is None:
                wrong.append(u)
                return m.group(0)
            return g + m.group(0)[len(u):]
        return LINK.sub(one, x)
    if isinstance(x, list):
        return [mended(v) for v in x]
    if isinstance(x, dict):
        return {k: mended(v) for k, v in x.items()}
    return x


r = mended(r)
# ซ่อมรายข้อ (15 ธ.ค. 2569): ลิงก์ที่ไม่ใช่ของที่เครื่องมือให้มา ทำให้เสียเฉพาะข้อที่อ้างลิงก์นั้น · สั่งใหม่ทั้งงานเมื่อไม่มีข้อไหนใช้ลิงก์ที่ถูกเลย
BAD_LINKS = set(wrong)
good_rows = sum(" ".join(f["url"].split()) not in BAD_LINKS for b in r["กิ่ง"] for f in b["ข้อเท็จจริง"])
if wrong and not last and not good_rows:
    u = wrong[0]
    why = ("ลิงก์นี้เพี้ยน (ตัวอักษรไทยหรือ % แทรกในรหัสลิงก์) และไม่ตรงกับลิงก์ใดในไฟล์ที่แนบหรือหน้าที่ค้นเจอ" if bent(u) else
           "ลิงก์นี้ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา (ทั้งในผลค้นหาและหน้าที่เปิดได้) และไม่มีในไฟล์ที่แนบ" if WEB_LINKS else
           "กล่องนี้ไม่ได้เปิดเว็บ ลิงก์ต้องคัดจากไฟล์ที่แนบ แต่ลิงก์นี้ไม่มีในไฟล์ใดเลย")
    write("_form_result.json", {"error": f"{why}: {u[:300]} · คัดลอกลิงก์จากไฟล์ที่แนบหรือจากผลค้นหาทุกตัวอักษร"
                                         + (" ลิงก์ที่เห็นในเนื้อหน้า (เช่นลิงก์ดาวน์โหลดยาวๆ) ให้อ้างหน้าที่เปิดอ่านซึ่งมีลิงก์นั้นแทน"
                                            " ห้ามแต่งหรือเดาลิงก์" if WEB_LINKS else
                                            " ถ้าหาไม่เจอ ให้อ้างชื่อไฟล์หรือหน้าที่มีอยู่แทน ห้ามพิมพ์ลิงก์ขึ้นเอง")
                                         + (f" (มีลิงก์แบบนี้ {len(set(wrong))} ลิงก์)" if len(set(wrong)) > 1 else "")
                                         # round 4: a close known address, and where the two part (6 tries of 6 sent
                                         # the same address back: the list below had the right one, the AI could
                                         # not see the 3 letters that differ)
                                         + (f" · {where_apart(u, nearest(u))}" if nearest(u) else "")
                                         # what the tool gave of that site (round 3: the AI typed AP's same address 3
                                         # times, not knowing which the tool had)
                                         + ((" · ที่อยู่ของเว็บนี้ที่เครื่องมือให้มา (เลือกหน้าที่ใช้จริงแล้วคัดลอกทั้งที่อยู่): "
                                             + " | ".join(g[:300] for g in tool_pages_of(u))) if tool_pages_of(u) else
                                            f" · เครื่องมือไม่ได้ให้หน้าใดของ {parts(u)[0]} เลย (หน้าที่เปิดไม่ได้ไม่มีที่อยู่) อ้างหน้าอื่นที่เปิดได้แทน"
                                            if WEB_LINKS and web is not None else ""),
                                "retry": True})
    sys.exit(0)

# ---- ตรวจคำตอบทีละข้อ (15 ธ.ค. 2569 · แล็บ 3): ข้อที่ผิดเสียเฉพาะข้อนั้น ไม่ล้มทั้งงาน
# เดิมผิดข้อเดียว = ให้ AI ค้นและตอบใหม่ทั้งงาน ซึ่งคือการสุ่มใหม่: ข่าว Meta 14 ธ.ค. เสีย 4 ข้อที่คำยกตรงทุกข้อ เพราะประโยคเดียวมีชื่อสำนักข่าว
ids = [b["รหัส"] for b in chosen]
got, notes, held = {}, [], []  # notes = สิ่งที่โปรแกรมปรับเอง · held = ข้อที่พบแต่ยังใช้ไม่ได้ พร้อมเหตุและวิธีซ่อม
for b in r["กิ่ง"]:
    if b["รหัส"] not in ids:
        notes.append(f"กิ่ง {b['รหัส']} ไม่ได้อยู่ในกิ่งที่ต้องค้น ไม่ใช้")
    elif b["รหัส"] in got:
        notes.append(f"กิ่ง {b['รหัส']} ตอบซ้ำ ใช้คำตอบแรก")
    else:
        got[b["รหัส"]] = b
unanswered = [k for k in ids if k not in got]
for k in unanswered:
    got[k] = {"รหัส": k, "ผล": "ไม่พบ", "คำตอบสั้น": "", "ข้อเท็จจริง": [], "คำค้นที่ใช้": [],
              "ช่องว่าง": "นักเจาะกิ่งยังไม่ได้ตอบกิ่งนี้ · ห้ามเขียนเหมือนรู้คำตอบ"}


def is_news(u: str) -> bool:
    """เว็บข่าวต้นทาง (อ่านจาก _คัดข่าว) อยู่ในแฟ้มแล้ว ไม่ใช่เอกสารของกิ่ง"""
    return plain(u) == plain(news_link) or host(u).removeprefix("www.") == news_host


titles = {plain(p["url"]): one_line(p.get("title")) for p in pages}
src_by_url = {}


def add_source(x: dict) -> None:
    u = one_line(x["url"])
    if not re.fullmatch(r"https?://\S+", u) or u in BAD_LINKS or is_news(u):
        notes.append(f"ไม่ใช้หน้า {u[:200]}: " + ("เป็นเว็บข่าวต้นทางที่อยู่ในแฟ้มแล้ว" if u and is_news(u) else "ลิงก์ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา"))
    elif plain(u) not in src_by_url:  # ลิงก์ซ้ำ = รวมเป็นหน้าเดียว
        src_by_url[plain(u)] = {**x, "url": u, "แหล่ง": one_line(x["แหล่ง"]) or host(u), "ชื่อเอกสาร": one_line(x["ชื่อเอกสาร"]) or titles.get(plain(u)) or host(u)}


for x in r["ต้นฉบับ"]:
    if x["กิ่ง"] in ids:
        add_source(x)
used = {}  # {กิ่ง: [หน้าที่ข้อเท็จจริงของกิ่งนั้นอ้าง ตามลำดับ]}
live = {k: [] for k in ids}  # [(ลำดับเดิม, ข้อเท็จจริง)] ที่จะไปตรวจกับหน้า


def hold(k: str, i: int, f: dict, why: str, fix: str = "") -> None:
    """fix: เขียนประโยค / หาคำยก = AI ซ่อมเฉพาะข้อได้ · ว่าง = ซ่อมไม่ได้ในกล่องนี้"""
    held.append({"รหัส": f"B{k[1:]}-{i}", "กิ่ง": k, "หัวข้อ": one_line(f["หัวข้อ"]), "ข้อความ": one_line(f["ข้อความ"]), "คำยก": one_line(f["คำยก"]),
                 "ชนิด": f["ชนิด"], "url": one_line(f["url"]), "เหตุ": why, "ซ่อมด้วย": fix})


for k in ids:
    for i, f in enumerate(got[k]["ข้อเท็จจริง"], 1):
        u = one_line(f["url"])
        if is_news(u):
            hold(k, i, f, "อ้างเว็บข่าวต้นทางที่อยู่ในแฟ้มแล้ว ไม่ใช่เอกสารของกิ่ง")
        elif not re.fullmatch(r"https?://\S+", u) or u in BAD_LINKS:
            hold(k, i, f, "ลิงก์ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา")
        else:
            if plain(u) not in src_by_url:  # อ้างหน้าที่เครื่องมือให้มาจริง แต่ไม่ได้ใส่ในรายการ: โปรแกรมเติมรายการให้ แล้วตรวจหน้ากับคำยกตามปกติ
                if web is not None and u not in known:
                    hold(k, i, f, "ลิงก์ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา")
                    continue
                notes.append(f"กิ่ง {k} ข้อ {i}: โปรแกรมเติมหน้าในรายการให้ ({u[:150]})")
                add_source({"กิ่ง": k, "url": u, "แหล่ง": "", "ชื่อเอกสาร": "", "วันที่เผยแพร่": "", "ชนิดแหล่ง": "ทุติยภูมิ", "คำขึ้นต้น": "", "คำปิดท้าย": ""})
            live[k].append((i, f))
            if plain(u) not in used.setdefault(k, []):
                used[k].append(plain(u))
# หน้าที่ข้อเท็จจริงอ้างมาก่อน แล้วจึงหน้าที่แค่ใส่ไว้ในรายการ · เกินงบ = ไม่ดึง (บอกไว้ ไม่เงียบ)
srcs, skipped = [], []
for k in ids:
    mine_u = used.get(k, []) + [p for p, x in src_by_url.items() if x["กิ่ง"] == k and p not in used.get(k, [])]
    mine_u = [p for p in mine_u if p not in {plain(x["url"]) for x in srcs}]
    srcs += [src_by_url[p] for p in mine_u[:PER_BRANCH]]
    skipped += [(src_by_url[p]["url"], f"ไม่ได้ดึง (เกิน {PER_BRANCH} หน้าของกิ่ง {k})") for p in mine_u[PER_BRANCH:]]
skipped += [(x["url"], f"ไม่ได้ดึง (เกิน {SRC_MAX} หน้าของงาน)") for x in srcs[SRC_MAX:]]
srcs = srcs[:SRC_MAX]

# ==== ตัวดึงหน้าเว็บ: ค่าตั้งและส่วนเนื้อหาหลักของหน้าเท่านักเจาะลำต้นของชุด C (เนื้อหาหลักของหน้า.py.part · ตัวดึงฝังของคุณBig) ====
FETCH_BUDGET = 80
SUB_MAX = 2  # PDF ที่เปิดดึงเนื้อต่อจากหน้าสารบัญหนึ่งหน้า
SUB_DAYS = 31  # "เดือนที่ผ่านมา": วันที่ในชื่อไฟล์ไม่เก่ากว่านี้
SUB_TOTAL = 300_000  # ไบต์ (UTF-8) รวมของเนื้อ PDF ที่เปิดต่อทั้งงาน เกินแล้วไม่เก็บ ไม่ตัดครึ่ง
SUB_STOP = 10  # วินาทีท้ายงบที่ไม่เริ่มเปิด PDF ใหม่แล้ว
DATE_IN_NAME = re.compile(r"(?<!\d)(20\d\d)[-_]?(0[1-9]|1[0-2])[-_]?(0[1-9]|[12]\d|3[01])(?!\d)")
MAIN_MIN = 200  # เนื้อหาหลักสั้นกว่านี้ = สงสัยว่าเลือกผิดกรอบ เก็บทั้งหน้าแทน
# ---- (วางจากชุด C: เนื้อหาหลักของหน้า sha256 04b52e22a816373a… ด้วย ใหม่/ประกอบ.py · ห้ามแก้ตรงนี้)
# เนื้อหาหลักของหน้า HTML (2 ธ.ค. 2569 คุณBig "เอาแต่เนื้อข่าว ไม่เอาปุ่มกดข้างนอก" + "ส่วนด้านข้างด้วย" + "ทำทาง ก"):
# 1) กรอบ <article> 2) กรอบ <main>/role=main 3) หน้าไม่มีกรอบ (เช่น เว็บข่าวบางเว็บ) = กล่องที่มีย่อหน้า <p> มากที่สุด
# ในกรอบที่ได้ ทิ้งส่วนย่อยที่เป็นเมนู ส่วนด้านข้าง ปุ่มแชร์ โฆษณา แท็ก ข่าวอื่น หาไม่ได้ = เก็บทั้งหน้าเหมือนเดิม ข้อความที่เหลือตรงตัวจากหน้าเว็บ
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
SIDE_TAGS = {"nav", "aside", "footer", "form", "button", "script", "style", "noscript", "template", "svg", "iframe"}
SIDE_ROLES = {"navigation", "complementary", "search", "banner", "contentinfo"}
SIDE_WORDS = re.compile(r"(?:^|[\s_-])(breadcrumbs?|share\w*|social\w*|sidebar|side-?nav|related\w*|toolbar|ads?|advert\w*|slot|"
                        r"tags?(?!-\d)|tag-?list|newsletter|subscribe\w*|recommend\w*|popular|latest|comments?|cookies?|consent\w*)(?:$|[\s_-])", re.I)
BLOCK_SHARE = 0.5  # กล่องที่เลือกต้องมีข้อความย่อหน้าอย่างน้อยครึ่งหนึ่งของทั้งหน้า ไม่งั้นเนื้ออาจกระจายหลายกล่อง เก็บทั้งหน้าแทน


class MainPart(html.parser.HTMLParser):
    """เก็บ HTML ของกรอบแรกที่ pick(tag, attrs) เลือก โดยทิ้งส่วนย่อยที่ไม่ใช่เนื้อ
    แท็กปิดที่ไม่มีแท็กเปิดคู่กัน (เช่น </p> เกินในหน้าข่าวบางเว็บ) ไม่นับ ไม่งั้นกรอบจบก่อนเนื้อข่าวหมด"""

    def __init__(self, pick):
        super().__init__(convert_charrefs=False)
        self.pick = pick
        self.out, self.stack, self.drop, self.found, self.done = [], [], 0, False, False  # stack: [(แท็ก, ทิ้งไหม)]

    @property
    def depth(self) -> int:
        return len(self.stack)

    def keep(self) -> bool:
        return self.depth > 0 and not self.drop and not self.done

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if self.done:
            return
        if not self.depth:
            if tag not in VOID_TAGS and self.pick(tag, a):
                self.stack, self.found = [(tag, False)], True
            return
        if tag in VOID_TAGS:
            if self.keep():
                self.out.append(self.get_starttag_text())
            return
        side = not self.drop and (tag in SIDE_TAGS or a.get("role") in SIDE_ROLES
                                  or bool(SIDE_WORDS.search(f"{a.get('class', '')} {a.get('id', '')}")))
        if not self.drop and not side:
            self.out.append(self.get_starttag_text())
        self.stack.append((tag, side))
        self.drop += side

    def handle_startendtag(self, tag, attrs):
        if not self.depth and not self.done and tag not in VOID_TAGS:
            self.pick(tag, {k: (v or "") for k, v in attrs})  # นับแท็กให้ตรงกับ Blocks (กล่องว่างแบบ <x/> ไม่ถูกเลือก)
        if self.keep():
            self.out.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        if not self.depth or self.done or tag in VOID_TAGS:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                break
        else:
            return  # ไม่มีแท็กเปิดคู่กัน
        while len(self.stack) > i:
            t, side = self.stack.pop()
            if not self.stack:
                self.done = True
            elif side:
                self.drop -= 1
            elif not self.drop:
                self.out.append(f"</{t}>")

    def handle_data(self, data):
        if self.keep():
            self.out.append(data)

    def handle_entityref(self, name):
        if self.keep():
            self.out.append(f"&{name};")

    def handle_charref(self, name):
        if self.keep():
            self.out.append(f"&#{name};")


class Blocks(html.parser.HTMLParser):
    """นับข้อความใน <p> ที่เป็นลูกตรงของแต่ละกล่อง แล้วจำกล่องที่มีมากที่สุด (ลำดับกล่องตามแท็กเปิด)"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.count, self.score, self.total, self.skip = [], 0, {}, 0, 0

    def handle_starttag(self, tag, attrs):
        if tag in VOID_TAGS:
            return
        a = {k: (v or "") for k, v in attrs}
        side = tag in SIDE_TAGS or a.get("role") in SIDE_ROLES or bool(SIDE_WORDS.search(f"{a.get('class', '')} {a.get('id', '')}"))
        self.count += 1
        self.stack.append((tag, self.count, side))
        self.skip += side

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                for _, _, side in self.stack[i:]:
                    self.skip -= side
                del self.stack[i:]
                return

    def handle_data(self, data):
        n = len(data.strip())
        if not n or self.skip:
            return
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i][0] == "p":
                self.score[self.stack[i - 1][1]] = self.score.get(self.stack[i - 1][1], 0) + n
                self.total += n
                return


# ตัดรายการลิงก์ล้วน (2 ธ.ค. 2569 คุณBig "ทำทาง ข" หลังหน้า bls.gov ติดเมนูซ้ายและเมนูบนมาในกรอบ main):
# ไม่ดูชื่อกล่อง ดูหน้าตา: กล่องที่มีลิงก์ตั้งแต่ LINK_MIN อันและข้อความเกือบทั้งหมด (LINK_SHARE) อยู่ในลิงก์ = เมนู ตัดทิ้ง
# กล่องที่ไม่เหลือตัวอักษรเลย (เช่น ตารางจัดหน้าที่ว่างหลังตัดเมนู) ก็ตัดทิ้ง ข้อความที่เหลือยังตรงตัวจากหน้าเว็บ
LINK_MIN = 5
LINK_SHARE = 0.75  # การ์ดข่าวอื่น (หัวข้อเป็นลิงก์ + เวลา) ลิงก์ราว 85–90% ของข้อความ · เนื้อข่าวที่มีลิงก์แทรกต่ำกว่านี้มาก
INLINE_TAGS = {"a", "abbr", "b", "bdi", "bdo", "cite", "code", "data", "dfn", "em", "i", "kbd", "label", "mark", "q", "s", "samp",
               "small", "span", "strong", "sub", "sup", "time", "u", "var", "font"}
LAYOUT_SIGNS = {"table", "ul", "ol", "dl", "section", "article", "h1", "h2", "h3", "blockquote"}  # ช่องที่มีของพวกนี้ = ตารางจัดหน้า (ย่อหน้า <p> ในช่องยังเป็นตารางข้อมูลได้)
TABLE_PARTS = {"table", "thead", "tbody", "tfoot", "tr", "td", "th"}


class Tree(html.parser.HTMLParser):
    """แปลง HTML ของกรอบเนื้อหาเป็นต้นไม้ [แท็ก, แท็กเปิดเดิม, ลูก] เพื่อนับข้อความในลิงก์ทีละกล่อง"""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.root = ["", "", [], {}]
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = [tag, self.get_starttag_text(), [], {k: (v or "") for k, v in attrs}]
        self.stack[-1][2].append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1][2].append(self.get_starttag_text())

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1][2].append(data)

    def handle_entityref(self, name):
        self.stack[-1][2].append(f"&{name};")

    def handle_charref(self, name):
        self.stack[-1][2].append(f"&#{name};")


def cut_links(fragment: str, side: bool = False) -> str:
    """HTML ของกรอบเนื้อหาที่ตัดกล่องลิงก์ล้วนและกล่องว่างออกแล้ว · side=True ตัดเมนู/ส่วนด้านข้างตามชื่อแท็กด้วย (ใช้กับทั้งหน้า)"""
    try:
        t = Tree()
        t.feed(fragment)
        t.close()
    except Exception:  # noqa: BLE001  โครงเสีย = ใช้ของเดิม
        return fragment

    def size(s: str) -> int:
        return len(html.unescape(s).strip())

    def has_block(node) -> bool:
        """ตารางนี้มีกล่องใหญ่ (ย่อหน้า รายการ ตารางซ้อน) อยู่ในช่อง = ตารางจัดหน้า ไม่ใช่ตารางข้อมูล"""
        return any(not isinstance(k, str) and (k[0] in LAYOUT_SIGNS or k[0] not in {"table"} and has_block(k)) for k in node[2])

    def walk(node, in_a: bool, layout: bool) -> tuple:
        """(HTML ที่เหลือ, ตัวอักษรทั้งหมด, ตัวอักษรในลิงก์, จำนวนลิงก์ที่มีตัวอักษร) นับจากของเดิมก่อนตัด เพื่อให้กล่องแม่ของเมนูถูกตัดทั้งก้อน"""
        tag, start, kids, a = node
        if side and tag not in {"", "html", "body"} and (tag in SIDE_TAGS or a.get("role") in SIDE_ROLES
                             or SIDE_WORDS.search(f"{a.get('class', '')} {a.get('id', '')}")):
            return "", 0, 0, 0
        here_a = in_a or tag == "a"
        if tag == "table":
            layout = has_block(node)
        out, total, inlink, links = [], 0, 0, 0
        for k in kids:
            if isinstance(k, str):
                n = size(k) if not k.startswith("<") else 0
                total += n
                inlink += n if here_a else 0
                out.append(k)
                continue
            h, n, m, c = walk(k, here_a, layout and k[0] != "table")
            total, inlink, links = total + n, inlink + m, links + c
            out.append(h)
        if tag == "a" and not in_a and total:
            links += 1
        if tag and tag not in VOID_TAGS:
            kept = "".join(out)
            if tag not in INLINE_TAGS and (links >= LINK_MIN and inlink >= LINK_SHARE * total
                                           or not size(re.sub(r"<[^>]*>", "", kept)) and tag not in {"td", "th"} and "<img" not in kept):
                return "", total, inlink, links
            if layout and tag in TABLE_PARTS:  # ตารางจัดหน้า: เก็บแต่ของข้างใน ไม่ให้กลายเป็นตาราง | | ว่าง ๆ
                return f"<div>{kept}</div>", total, inlink, links
            return f"{start}{kept}</{tag}>", total, inlink, links
        return (start if tag else "") + "".join(out), total, inlink, links

    return walk(t.root, False, False)[0]


def decode_page(raw: bytes, kind: str) -> str:
    """ถอดรหัสหน้าเว็บแบบเดียวกับ fetch_text.html_text"""
    m = re.search(r"charset=([\w-]+)", kind, re.I) or re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", raw[:4000], re.I)
    enc = (m.group(1).decode() if isinstance(m.group(1), bytes) else m.group(1)) if m else None
    try:
        return raw.decode(enc or "utf-8")
    except (LookupError, UnicodeDecodeError):
        return raw.decode("utf-8", "replace")


def part_text(page: str, pick) -> str:
    try:
        p = MainPart(pick)
        p.feed(page)
        p.close()
    except Exception:  # noqa: BLE001  หน้าเว็บโครงเสีย
        return ""
    if not p.found:
        return ""
    kept = "".join(p.out)
    text = ft.html_text(cut_links(kept).encode("utf-8"), "text/html; charset=utf-8").strip()
    if len(text) < MAIN_MIN:  # ตัดลิงก์แล้วแทบไม่เหลือ = หน้ารวมลิงก์ข่าว (เช่น หน้าหมวดข่าว) ใช้กรอบเดิมแบบไม่ตัดลิงก์
        text = ft.html_text(kept.encode("utf-8"), "text/html; charset=utf-8").strip()
    return text if len(text) >= MAIN_MIN else ""


def densest_box(page: str):
    """ตัวเลือกกล่องที่มีย่อหน้ามากที่สุด หรือ None"""
    try:
        b = Blocks()
        b.feed(page)
        b.close()
    except Exception:  # noqa: BLE001
        return None
    if not b.score:
        return None
    best, n = max(b.score.items(), key=lambda kv: kv[1])
    if n < MAIN_MIN or n < BLOCK_SHARE * b.total:
        return None
    seen = [0]

    def pick(tag, attrs):
        seen[0] += 1
        return seen[0] == best
    return pick


LOCKED = re.compile(r"\"isAccessibleForFree\"\s*:\s*\"?false", re.I)  # หน้าประกาศเองว่าเนื้อส่วนหนึ่งเป็นของสมาชิก
ALT_MARK = "[คำบรรยายภาพในหน้า]"
ALT_MIN = 20  # คำบรรยายภาพสั้นกว่านี้เป็นชื่อไฟล์หรือโลโก้


def without_hidden(page: str) -> str:
    """หน้าที่ประกาศว่าเนื้อเป็นของสมาชิก: ทิ้งกล่องที่เว็บซ่อนไว้ (hidden) · ไม่อ่านของที่เว็บล็อก"""
    tree = Tree()
    tree.feed(page)
    tree.close()

    def walk(node) -> str:
        tag, start, kids, a = node
        if "hidden" in a:
            return ""
        body_ = "".join(k if isinstance(k, str) else walk(k) for k in kids)
        return f"{start}{body_}</{tag}>" if tag and tag not in VOID_TAGS else start + body_
    return walk(tree.root)


def alt_lines(page: str) -> list:
    """คำบรรยายภาพ (alt) ในกรอบเนื้อหาหลัก เช่น กราฟที่เว็บราชการเขียนตัวเลขไว้ให้คนมองไม่เห็นภาพอ่าน ตรงตัวจากหน้าเว็บ"""
    for pick in (lambda tag, a: tag == "article", lambda tag, a: tag == "main" or a.get("role") == "main"):
        try:
            p = MainPart(pick)
            p.feed(page)
            p.close()
        except Exception:  # noqa: BLE001  หน้าเว็บโครงเสีย
            continue
        if p.found:
            alts = [one_line(html.unescape(m[2])) for m in re.finditer(r"<img\b[^>]*?\balt=([\"'])(.*?)\1", cut_links("".join(p.out)), re.I | re.S)]
            return list(dict.fromkeys(x for x in alts if len(x) >= ALT_MIN))
    return []


def main_text(page: str) -> tuple:
    """(ข้อความของกรอบเนื้อหาหลัก, วิธีที่ใช้) หรือ ("", "") ถ้าหาไม่ได้หรือสั้นเกินไป"""
    text, how = part_text(page, lambda tag, a: tag == "article"), "กรอบ article"
    if not text:
        text, how = part_text(page, lambda tag, a: tag == "main" or a.get("role") == "main"), "กรอบ main"
    if not text:
        pick = densest_box(page)
        text, how = (part_text(page, pick), "กล่องที่มีย่อหน้ามากที่สุด") if pick else ("", "")
    if not text:  # หาไม่เจอทั้ง 3 แบบ (เช่น เว็บข่าวบางเว็บ: <article> เป็นแค่การ์ดข่าวล่าสุด เนื้อข่าวไม่อยู่ใน <p>) = ทั้งหน้า แต่ตัดเมนู ส่วนด้านข้าง และรายการลิงก์
        text, how = ft.html_text(cut_links(page, side=True).encode("utf-8"), "text/html; charset=utf-8").strip(), "ทั้งหน้า"
        text = text if len(text) >= MAIN_MIN else ""
    if not text:
        return "", ""
    # หัวข่าวบางเว็บอยู่นอกกรอบเนื้อหาหลัก (เช่น drt.go.th): ใส่ชื่อหน้า (<title>) ไว้บรรทัดแรก ตรงตัวจากหน้าเว็บ
    m = re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S)
    title = ft.html_text(m.group(1).encode("utf-8"), "text/html; charset=utf-8").strip() if m else ""
    flat = lambda s: " ".join(s.split())
    return (f"{title}\n\n{text}" if title and flat(title) not in flat(text) else text), how  # ชื่อหน้าคงช่องว่างตามหน้าเว็บ


FT_SHA = "38d1f3cabeb1ad304690c5f753723a88d83a6c35186a2a1bd9308e83807a0ba1"
FT_B64 = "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"
ft_src = zlib.decompress(base64.b64decode(FT_B64)).decode("utf-8")
if hashlib.sha256(ft_src.encode("utf-8")).hexdigest() != FT_SHA:
    stop("ตัวดึงหน้าเว็บที่ฝังในกติกาเสีย (sha ไม่ตรง) ต้องให้ผู้ดูแลกล่องแก้")
ft = types.ModuleType("fetch_text")
exec(compile(ft_src, "fetch_text.py", "exec"), ft.__dict__)
asked = {plain(x["url"]) for x in srcs}
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).date()
# ---- (วางจากชุด C: read / pick_pdfs ของนักเจาะ.rules.py sha256 e67703efa57a8a74… ด้วย ใหม่/ประกอบ.py · ห้ามแก้ตรงนี้)
def read(url: str) -> tuple:
    """(ข้อความ หรือ None, เหตุที่ดึงไม่ได้, ชนิด, [(ข้อความลิงก์, ที่อยู่เต็ม)] ของลิงก์เอกสารบนหน้า HTML)"""
    try:
        raw_b, kind, problem = ft.download(url)
        if raw_b is None:
            return None, f"ดึงไม่ได้ ({problem or 'ไม่ทราบเหตุ'})", "", []
        found_docs = []
        if raw_b[:5] != b"%PDF-" and ft.is_html(raw_b, kind):
            found_l, seen_l = [], set()
            text, what = ft.html_text(raw_b, kind, found_l), "หน้า HTML"
            page_h = decode_page(raw_b, kind)
            if LOCKED.search(page_h):  # ส่วนที่เว็บล็อกไว้ให้สมาชิกไม่อ่าน แม้อยู่ในไฟล์ที่ส่งมา
                page_h = without_hidden(page_h)
                text, what = ft.html_text(page_h.encode("utf-8"), "text/html; charset=utf-8"), "หน้า HTML"
                locked.add(plain(url))
            core, how_core = main_text(page_h)
            if core and len(core) < len(text):
                text, what = core, f"หน้า HTML เฉพาะเนื้อหาหลัก ({how_core} · ตัดเมนู ส่วนด้านข้าง ปุ่ม โฆษณา และข่าวอื่นของเว็บ)"
            if plain(url) in locked:
                what += " · เว็บล็อกเนื้อบางส่วนไว้ให้สมาชิก เก็บเฉพาะส่วนที่เปิดให้อ่าน"
            if alts := alt_lines(page_h):
                text += f"\n\n{ALT_MARK}\n" + "\n".join(alts)
            for nm, href in found_l:
                try:
                    full = urllib.parse.urljoin(url, href)
                except ValueError:
                    continue
                if full not in seen_l:
                    seen_l.add(full)
                    found_docs.append((nm[:150], full))
        elif raw_b[:5] == b"%PDF-":
            fd, tmp = tempfile.mkstemp(suffix=".pdf")
            os.close(fd)
            try:
                Path(tmp).write_bytes(raw_b)
                try:
                    pages_p, bad = ft.pdf_pages(tmp)
                except Exception:  # noqa: BLE001  เช่น PDF เข้ารหัส AES ที่ใครก็เปิดอ่านได้ แต่ pypdf ต้องมีโมดูล cryptography: ใช้ pypdfium2 ทั้งฉบับ
                    import pypdfium2
                    n_pages = len(pypdfium2.PdfDocument(tmp))
                    pages_p = [ft.other_reader_page(tmp, n) for n in range(n_pages)]
                    bad = [n for n, x in enumerate(pages_p, 1) if x is None]
            finally:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            if bad:
                return None, f"PDF อ่านไม่ได้ {len(bad)} จาก {len(pages_p)} หน้า (หน้า {', '.join(map(str, bad[:10]))})", "", []
            text, what = "\n\n".join(ft.clean_pdf(p.replace("\x00", "")) for p in pages_p if p), f"PDF {len(pages_p)} หน้า"
        else:
            return None, f"ไม่ใช่หน้า HTML หรือ PDF (ชนิด {kind or 'ไม่ทราบ'})", "", []
        if not text.strip():
            return None, "หน้านี้ไม่มีข้อความ (อาจต้องรัน JavaScript หรือต้องล็อกอิน)", "", found_docs
        return text.strip(), "", what, found_docs
    except ModuleNotFoundError as e:
        return None, f"เครื่องที่รันไม่มีโมดูล {e.name} สำหรับอ่าน PDF (ติดตั้ง pypdf)", "", []
    except Exception as e:  # noqa: BLE001
        return None, f"ดึงไม่ได้ ({type(e).__name__}: {str(e)[:200]})", "", []


def pick_pdfs(listed_docs: list) -> tuple:
    """เลือก PDF ที่จะเปิดต่อ: ตามวันที่ในชื่อไฟล์ (ภายใน SUB_DAYS วัน ใหม่สุดก่อน ไม่มี = วันล่าสุดที่มี) ชื่อไฟล์ไม่มีวันที่ = ตามลำดับบนหน้า"""
    pdfs = [(nm, u) for nm, u in listed_docs if re.search(r"\.pdf(?:[?#]|$)", u, re.I) and plain(u) not in asked]
    if not pdfs:
        return [], ""
    dated = []
    for nm, u in pdfs:
        m = DATE_IN_NAME.search(urllib.parse.urlsplit(u).path.rsplit("/", 1)[-1])
        if m:
            try:
                d = datetime.date(int(m[1]), int(m[2]), int(m[3]))
            except ValueError:
                continue
            if d <= today:
                dated.append((d, nm, u))
    if dated:
        recent = [x for x in dated if (today - x[0]).days <= SUB_DAYS]
        if recent:
            chosen = sorted(recent, key=lambda x: x[0], reverse=True)[:SUB_MAX]
            how = f"เลือก PDF ที่วันที่ในชื่อไฟล์อยู่ภายใน {SUB_DAYS} วันก่อนวันดึง"
        else:
            top = max(x[0] for x in dated)
            chosen = [x for x in dated if x[0] == top][:SUB_MAX]
            how = f"ไม่มี PDF ภายใน {SUB_DAYS} วัน จึงเลือกฉบับล่าสุดตามวันที่ในชื่อไฟล์ ({top.isoformat()})"
        return [(k, d.isoformat(), nm, u) for k, (d, nm, u) in enumerate(chosen, 1)], how
    undated = [(nm, u) for nm, u in pdfs if not DATE_IN_NAME.search(urllib.parse.urlsplit(u).path.rsplit("/", 1)[-1])]
    if not undated:
        return [], ""
    return [(k, "", nm, u) for k, (nm, u) in enumerate(undated[:SUB_MAX], 1)], "ชื่อไฟล์ไม่มีวันที่ จึงเลือกตามลำดับบนหน้าเว็บ"

threads, got_page, sub, picks = [], {}, {}, {}
locked = set()  # หน้าที่เว็บล็อกเนื้อบางส่วนไว้ให้สมาชิก


def grab_sub(n: int, k: int, url: str) -> None:
    sub[(n, k)] = read(url)


def real_doc(url: str) -> str:
    """หน้าเปิดอ่าน PDF (…/viewer.html?file=<ไฟล์>) มีแต่กรอบเปล่า ตัวเอกสารอยู่ที่ file= · เฉพาะไฟล์บนเว็บเดียวกัน (โซลาร์ 16 ธ.ค.)"""
    p = urllib.parse.urlsplit(url)
    f = urllib.parse.parse_qs(p.query).get("file", [""])[0] if p.path.lower().endswith("viewer.html") else ""
    u = urllib.parse.urljoin(url, f) if f else url
    return u if urllib.parse.urlsplit(u)[:2] == p[:2] else url


_one, _one_lock = {}, threading.Lock()


def read_once(url: str) -> tuple:
    """เอกสารเดียวกันที่อ้างหลายหน้า (…pdf#page=6 กับ #page=98) โหลดและอ่านครั้งเดียว · TSMC 16 ธ.ค. PDF 178 หน้าถูกอ่านซ้ำพร้อมกันจนเกินเวลา"""
    u = urllib.parse.urldefrag(real_doc(url))[0]
    with _one_lock:
        mine = u not in _one
        if mine:
            _one[u] = [threading.Event(), None]
    if mine:
        try:
            _one[u][1] = read(u)
        finally:
            _one[u][0].set()
    _one[u][0].wait()
    if plain(u) in locked:
        locked.add(plain(url))
    return _one[u][1] or (None, "ดึงไม่ได้", "", [])


def grab(n: int, url: str) -> None:
    got_page[n] = read_once(url)
    found_docs = got_page[n][3]
    if got_page[n][0] is None or not found_docs or time.monotonic() - started > FETCH_BUDGET - SUB_STOP:
        return
    chosen_pdfs, how = pick_pdfs(found_docs)
    picks[n] = (chosen_pdfs, how)
    for k, _, _, u in chosen_pdfs:
        t = threading.Thread(target=grab_sub, args=(n, k, u), daemon=True)
        t.start()
        threads.append(t)


started = time.monotonic()
for n, x in enumerate(srcs, 1):
    t = threading.Thread(target=grab, args=(n, x["url"]), daemon=True)
    t.start()
    threads.append(t)
for t in threads:
    t.join(max(0.0, FETCH_BUDGET - (time.monotonic() - started)))
when = ft.now_ict()
files, registry, page_of, fail = [], {}, {}, []
sub_left = SUB_TOTAL
count = {}
for n, x in enumerate(srcs, 1):
    url, br = x["url"], x["กิ่ง"]
    count[br] = count.get(br, 0) + 1
    sid = f"S{len(registry) + 1}"
    entry = {"url": url, "ผู้ออกเอกสาร": one_line(x["แหล่ง"]), "ชื่อเอกสาร": one_line(x["ชื่อเอกสาร"]),
             "วันที่เผยแพร่": one_line(x["วันที่เผยแพร่"]), "ชนิดแหล่ง": x["ชนิดแหล่ง"], "ไฟล์ต้นฉบับ": [], "ดึง": "", "กิ่ง": br}
    registry[sid] = entry
    page_of[plain(url)] = (sid, [])
    text, err, what, _ = got_page.get(n) or (None, f"ดึงไม่เสร็จใน {FETCH_BUDGET} วินาที", "", [])
    if text is None:
        fail.append((url, err))
        entry["ดึง"] = err
        continue
    start, end = one_line(x["คำขึ้นต้น"]), one_line(x["คำปิดท้าย"])
    text, _, alt_part = text.partition(f"\n\n{ALT_MARK}\n")
    a_, b_, cut = 0, len(text), []
    hits = ft.find_all(text, start) if start else []
    if hits:
        a_ = hits[0].start(); cut.append("เริ่มที่คำขึ้นต้น")
    elif start:
        cut.append("ไม่พบคำขึ้นต้น จึงเก็บตั้งแต่ต้นหน้า")
    hits = [h for h in ft.find_all(text, end) if h.start() >= a_] if end else []
    if hits:
        b_ = hits[-1].end(); cut.append("จบที่คำปิดท้าย")
    elif end:
        cut.append("ไม่พบคำปิดท้าย จึงเก็บถึงท้ายหน้า")
    part = text[a_:b_].strip()
    if len(part) < 200 and len(text) > len(part):
        part, cut = text, ["จุดตัดเหลือข้อความน้อยเกินไป จึงเก็บทั้งหน้า"]
    # คำยกที่อยู่ในเนื้อหน้าแต่นอกจุดตัดของ AI: เก็บทั้งหน้าแทนจุดตัด (จุดตัดเป็นแค่ความสะดวก ไม่ใช่เหตุให้ข้อที่จริงตก)
    if part != text and any(quote_gap(f["คำยก"], [part]) and not quote_gap(f["คำยก"], [text])
                            for k in ids for _, f in live[k] if plain(one_line(f["url"])) == plain(url)):
        part, cut = text, ["คำยกอยู่นอกจุดตัด จึงเก็บทั้งหน้า"]
    if alt_part:
        part += f"\n\n{ALT_MARK}\n{alt_part}"
    site = re.sub(r"[^A-Za-z0-9.-]+", "-", host(url)).strip("-.") or "web"
    name = f"ต้นฉบับ/กิ่ง-{br}-{count[br]}-{site}.md"
    note = " · ".join(["ดึงโดยสคริปต์ของกล่อง ไม่ผ่าน AI", what, *(cut or ["เก็บทั้งหน้า"]), f"{len(part):,} ตัวอักษร"])
    head = [f"Source: {entry['ผู้ออกเอกสาร']}", f"Document: {entry['ชื่อเอกสาร']}", f"Published: {entry['วันที่เผยแพร่'] or 'ไม่ระบุ'}",
            f"URL: {url}", f"Retrieved: {when}", f"Note: {note}"]
    files.append({"name": f"{code}/{name}", "text": "\n".join(head) + "\n\n" + part + "\n"})
    entry["ไฟล์ต้นฉบับ"].append(name)
    entry["ดึง"] = "ได้"
    page_of[plain(url)][1].append(part)
    chosen_pdfs, how = picks.get(n) or ([], "")
    for k, day, nm, u in chosen_pdfs:
        stext, serr, swhat, _ = sub.get((n, k)) or (None, f"ดึงไม่เสร็จใน {FETCH_BUDGET} วินาที", "", [])
        size = len(stext.encode("utf-8")) if stext is not None else 0
        if stext is not None and size > sub_left:
            stext, serr = None, f"ขนาด {size:,} ไบต์ เกินงบเนื้อ PDF ที่เหลือ ({sub_left:,} จาก {SUB_TOTAL:,} ไบต์)"
        if stext is None:
            fail.append((u, f"PDF บนหน้า {url}: {serr}"))
            continue
        sub_left -= size
        stem = re.sub(r"[^A-Za-z0-9.-]+", "-", urllib.parse.unquote(urllib.parse.urlsplit(u).path.rsplit("/", 1)[-1]))
        stem = re.sub(r"\.pdf$", "", stem, flags=re.I).strip("-.")[:60] or "pdf"
        sname = f"ต้นฉบับ/กิ่ง-{br}-{count[br]}-{k}-{stem}.md"
        shead = [f"Source: {entry['ผู้ออกเอกสาร']}", f"Document: {nm or 'PDF'} · {stem} (เอกสารบนหน้า {entry['ชื่อเอกสาร']})",
                 f"Published: {day + ' (จากวันที่ในชื่อไฟล์)' if day else 'ไม่ระบุ'}", f"URL: {u}", f"Retrieved: {when}",
                 f"Note: ดึงโดยสคริปต์ของกล่อง ไม่ผ่าน AI · {swhat} · เปิดจากลิงก์บนหน้า {url} · {how}"]
        files.append({"name": f"{code}/{sname}", "text": "\n".join(shead) + "\n\n" + stext + "\n"})
        entry["ไฟล์ต้นฉบับ"].append(sname)  # PDF ที่เปิดต่อเป็นไฟล์ต้นฉบับของแหล่งเดียวกัน (แบบชุด C)
        page_of[plain(url)][1].append(stext)
# ---- บัญชีเว็บดึงไม่ได้: จดผลดึงของงานนี้ทีละเว็บ (เว็บเดียวกันหลายหน้า: ได้สักหน้า = ได้) · จดไม่ได้ไม่ทำให้งานพัง
block_seen = {}
for x in registry.values():
    err, k = (None if x["ดึง"] == "ได้" else x["ดึง"]), site_of(x["url"])
    if k and (err is None or err.startswith(SOFT)) and (k not in block_seen or (block_seen[k][0] is not None and (err is None or HARD.search(err)))):
        block_seen[k] = (err, x["url"])
try:
    if block_seen:
        block_write(block_seen, datetime.datetime.now(ICT))
except Exception as e:  # noqa: BLE001
    print(f"จดบัญชีเว็บดึงไม่ได้ไม่สำเร็จ ({type(e).__name__}: {str(e)[:150]})")
# ---- ข้อเท็จจริงกิ่ง (รหัส B<กิ่ง>-<n>) · ตรวจคำยกด้วยตัวตรวจของชุด C (quote_gap) ในไฟล์ต้นฉบับของหน้านั้น


def near(f: dict, texts: list) -> list:
    """ท่อนในหน้าที่น่าจะเป็นที่มาของข้อนี้ (ให้ AI หาคำยกใหม่): ย่อหน้าที่มีตัวเลขหรือคำของข้อนี้มากที่สุด ไม่เกิน 4 ท่อน"""
    want = set(re.findall(r"\d[\d.,]*\d|\d", f["คำยก"] + " " + f["ข้อความ"])) | {w.casefold() for w in re.findall(r"[^\W\d_]{4,}", f["คำยก"])}
    blocks = [one_line(x) for t in texts for x in re.split(r"\n\s*\n", t)]
    blocks = [b[i:i + 900] for b in blocks for i in range(0, len(b), 700)]
    score = [(sum(w in b.casefold() for w in want), -n, b) for n, b in enumerate(blocks)]
    return [b for s, _, b in sorted(score, reverse=True)[:4] if s >= 2]


_MINUS = re.compile(r"(?<![\w\d)])[-−–](?=[\d.])")  # ลบหน้าตัวเลข (ไม่ใช่ช่วงปี 2024-2026 หรือยัติภังค์ในคำ)


def gap_of(q: str, texts: list) -> str:
    """quote_gap + เครื่องหมายลบหน้าตัวเลขต้องตรงด้วย (flat ของกลางทิ้ง - ทุกตัว "-1%" กับ "1%" จึงเคยผ่านสลับกันได้)"""
    signed = lambda s: _MINUS.sub("¬", str(s))  # noqa: E731
    return quote_gap(q, texts) or (quote_gap(signed(q), [signed(x) for x in texts]) and "เครื่องหมายลบหน้าตัวเลขไม่ตรงกับหน้า")


def site_name(f: dict, sid: str) -> str:
    """ชื่อเว็บของหน้าที่อ้าง โผล่ในข้อความ และหน้านั้นไม่ใช่เอกสารต้นตอ = อาจเป็นชื่อสื่อที่ไม่อยู่ในรายชื่อห้ามเอ่ย (เช่น เว็บข่าวท้องถิ่น)"""
    if registry[sid]["ชนิดแหล่ง"] == "ปฐมภูมิ":
        return ""
    labels = [x for x in re.split(r"[.-]", host(registry[sid]["url"])) if len(x) >= 5 and x not in ("status", "online", "media")]
    text_ = f["ข้อความ"].casefold()
    return next((w for x in labels for w in (x, x.removeprefix("the")) if len(w) >= 5 and w in re.sub(r"\s+", "", text_)), "")


def pass_on(k: str, i: int, f: dict, sid: str, status: str) -> None:
    """ส่งข้อนี้ต่อ · ข้อที่ยังไม่ ตรง ไปให้ 6.1 อ่านต้นฉบับหาคำยกเอง (14 ธ.ค. 6.1 ยืนยันได้ 4 จาก 8 ข้อแบบนี้) · ชื่อสื่อในข้อความ = ไม่ส่ง"""
    if status != "ตรง" and (outlet_of(f["ข้อความ"]) or site_name(f, sid)):
        return
    facts.append({"รหัส": f"B{k[1:]}-{i}", "หัวข้อ": one_line(f["หัวข้อ"]) or "ข้อเท็จจริง", "ข้อความ": one_line(f["ข้อความ"]), "แหล่ง": sid,
                  "คำยก": one_line(f["คำยก"]), "ตรวจคำยก": status, "ชนิด": f["ชนิด"], "กิ่ง": k})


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


# ---- ประโยคที่ต่อท้ายด้วยการเทียบกับลำต้น "… +2.52% สูงกว่ากลุ่มธนาคารที่ลดลง 0.23% [T2]" (ข่าว Puma 16 ธ.ค. 2569)
# ตัวเลขท้ายมาจากข้อ T ที่อ้างไว้เอง ไม่ใช่จากหน้านี้ หน้านี้จึงยืนยันไม่ได้ และข้อดีทั้งข้อถูกระงับ → เก็บเฉพาะส่วนของหน้านี้
# นักเขียนมีข้อ T อยู่แล้ว เทียบเองได้ · ตัดเฉพาะเมื่อเลขทุกตัวในหางอยู่ในข้อ T นั้นจริง
_HANG = re.compile(r"\s+(?:(?:ซึ่ง|โดย|แต่|และ)\s*)?(?:(?:เมื่อ)?เทียบกับ|สูงกว่า|ต่ำกว่า|ดีกว่า|แย่กว่า|มากกว่า|น้อยกว่า|ขณะที่)")


def own_part(text: str) -> str:
    cite = re.search(r"\s*\[(T\d+)\]\s*\.?\s*$", text)
    if not cite:
        return text
    body = text[:cite.start()]
    base = next((f["ข้อความ"] for f in (trunk or {}).get("ข้อเท็จจริง", []) if f["รหัส"] == cite[1]), "")
    for m in reversed(list(_HANG.finditer(body))):
        head, tail = body[:m.start()].strip(), body[m.start():]
        if len(head) >= 30 and re.search(r"\d", tail):
            return head if base and not uncovered(tail, base) else text
    return text


# ---- ชื่อบริษัทผิดตัว: ลิงก์เป็นงบของ Cerebras แต่ข้อความบอกว่า CoreWeave คำยกตรงจึงผ่าน (OpenAI 16 ธ.ค. 2569)
# ชื่อที่ข้อความขึ้นต้น มีอยู่ในหน้า แต่ไม่อยู่ต้นหน้าและไม่อยู่ใกล้คำยก = หน้านี้เอ่ยถึงเขาเฉยๆ ไม่ใช่เจ้าของข้อมูล
# จับเฉพาะเอกสารยาวที่เอ่ยชื่อนั้นไม่เกิน 2 ครั้ง: ลองกับ 166 ข้อจริง จับ CoreWeave ได้ ไม่โดนข้อที่ถูก (ตัวอย่างผิดมีตัวเดียว ยังไม่ใช่ตัวจับทุกกรณี)
# ชื่อที่ไม่มีในหน้าเลย โปรแกรมบอกไม่ได้ (งบบางหน้าไม่เขียนชื่อบริษัท) ปล่อยให้ 6.1 ตรวจความหมาย
_NAME = re.compile(r"[A-Z][A-Za-z&.-]{3,}(?:\s+[A-Z][A-Za-z&.-]+)*")
HEAD_PART, NEAR_PART, LONG_DOC = 4000, 1500, 150_000


def stray_name(text: str, quote: str, texts: list) -> str:
    m = _NAME.search(one_line(text)[:60])
    if not m:
        return ""
    name = m[0].casefold()
    for t in texts:
        low = t.casefold()
        if name not in low:
            continue
        if len(t) < LONG_DOC or low.count(name) > 2:
            return ""
        if name in low[:HEAD_PART]:
            return ""
        first = max((p for p in re.split(r"…|\.\.\.", quote) if p.strip()), key=len, default="").strip()
        k = re.search(r"\s*".join(re.escape(c) for c in re.sub(r"\s", "", first)[:60]), t) if first else None
        if not k or name in low[max(0, k.start() - NEAR_PART):k.end() + NEAR_PART]:
            return ""
        return m[0]
    return ""


facts, rows, widen = [], [], []
for k in ids:
    b, mine = got[k], []
    for i, f in live[k]:
        sid, texts = page_of.get(plain(one_line(f["url"])), ("", []))
        if (cut_ := own_part(one_line(f["ข้อความ"]))) != one_line(f["ข้อความ"]):
            notes.append(f"B{k[1:]}-{i}: ตัดท่อนท้ายที่เทียบกับลำต้นออก: {one_line(f['ข้อความ'])[len(cut_):]}")
            f["ข้อความ"] = cut_
        if not texts:
            hold(k, i, f, "ดึงหน้าไม่ได้: " + (registry[sid]["ดึง"] if sid else "เกินงบหน้าของงาน"))
            if sid:
                pass_on(k, i, f, sid, "ไม่มีต้นฉบับ")
            continue
        why = gap_of(f["คำยก"], texts)
        if why and plain(one_line(f["url"])) in locked:
            hold(k, i, f, "เว็บล็อกเนื้อส่วนนี้ไว้ให้สมาชิก โปรแกรมจึงตรวจคำยกไม่ได้")
        elif why:
            hold(k, i, f, f"คำยกไม่พบในหน้าที่ดึงมา ({why})", "หาคำยก" if near(f, texts) else "")
            held[-1]["ท่อนในหน้า"] = near(f, texts)
            pass_on(k, i, f, sid, "ไม่พบในต้นฉบับ")
        elif outlet_of(f["ข้อความ"]):
            hold(k, i, f, f"ข้อความมีชื่อสำนักข่าว ({outlet_of(f['ข้อความ'])}) แต่คำยกตรงแล้ว", "เขียนประโยค")
            held[-1]["ท่อนในหน้า"] = near(f, texts)
        elif site_name(f, sid):
            hold(k, i, f, f"ข้อความมีชื่อเว็บที่อ้าง ({site_name(f, sid)}) ซึ่งอาจเป็นสื่อข่าว แต่คำยกตรงแล้ว", "เขียนประโยค")
            held[-1]["ท่อนในหน้า"] = near(f, texts)
        elif stray := stray_name(f["ข้อความ"], f["คำยก"], texts):
            hold(k, i, f, f"ข้อความอ้าง {stray} แต่เอกสารนี้แค่เอ่ยถึงชื่อนั้น อาจเป็นเอกสารของบริษัทอื่น")
        else:
            pass_on(k, i, f, sid, "ตรง")
            mine.append(f"B{k[1:]}-{i}")
            if short_ := uncovered(f["ข้อความ"], f["คำยก"], about_of(registry[sid])):
                widen.append({"รหัส": f"B{k[1:]}-{i}", "กิ่ง": k, "หัวข้อ": one_line(f["หัวข้อ"]), "ข้อความ": one_line(f["ข้อความ"]), "คำยก": one_line(f["คำยก"]),
                              "ชนิด": f["ชนิด"], "url": one_line(f["url"]), "เหตุ": f"คำยกตรงแล้ว แต่ยังไม่มีเลขในข้อความ: {', '.join(short_)}", "ซ่อมด้วย": "ขยายคำยก",
                              "ท่อนในหน้า": near(f, texts)})
    out_k = [h for h in held if h["กิ่ง"] == k]
    state = ("ตรวจผ่าน" if mine else "พบแต่ตรวจไม่ได้" if out_k else "ยังไม่ได้ตอบ" if k in unanswered
             else "ค้นแล้วไม่พบ" if b["ผล"] == "ไม่พบ" else "ตอบโดยไม่มีหลักฐาน")
    # คำตอบสั้นของ AI พูดรวมข้อที่ยังใช้ไม่ได้ด้วย จึงใช้ต่อเมื่อทุกข้อผ่าน ไม่งั้นเรียงจากข้อที่ผ่านเท่านั้น
    short = one_line(b["คำตอบสั้น"]) if mine and not out_k or state == "ค้นแล้วไม่พบ" else " ".join(f["ข้อความ"] for f in facts if f["รหัส"] in mine)
    if outlet_of(short) or any(site_name({"ข้อความ": short}, page_of[plain(one_line(f["url"]))][0]) for _, f in live[k] if plain(one_line(f["url"])) in page_of):
        short = " ".join(f["ข้อความ"] for f in facts if f["รหัส"] in mine)
    result = b["ผล"] if not out_k else ("ได้บางส่วน" if mine else "ไม่พบ")
    if any(f["กิ่ง"] == k for f in facts) and b["ผล"] != "ไม่พบ":
        result = b["ผล"] if not out_k else "ได้บางส่วน"
    elif not mine:
        result = "ไม่พบ"  # สัญญาไฟล์มี 3 ค่า กล่องหลังจึงไม่เขียนเกิน · ความจริงว่าพบหรือไม่พบ อ่านที่ สถานะหลักฐาน
    gap = one_line(b["ช่องว่าง"])
    if out_k:
        gap = (gap + " · " if gap else "") + f"มี {len(out_k)} ข้อที่พบแล้วแต่ยังตรวจไม่ผ่าน ห้ามเขียนว่าไม่มีข้อมูลเรื่องนี้ และห้ามเขียนเหมือนรู้แล้ว"
    q = next(x for x in chosen if x["รหัส"] == k)
    rows.append({"รหัส": k, "คำถาม": q.get("คำถาม"), "ความต้องการแฝง": q.get("ความต้องการแฝง"), "ผล": result, "สถานะหลักฐาน": state,
                 "คำตอบสั้น": short, "ข้อเท็จจริง": [f["รหัส"] for f in facts if f["กิ่ง"] == k], "คำค้นที่ใช้": b["คำค้นที่ใช้"],
                 "ช่องว่าง": gap, "ตอบแล้วเมื่อ": (q.get("ใบค้น") or {}).get("ตอบแล้วเมื่อ")})
# สั่งใหม่ทั้งงานเหลือกรณีเดียว: ไม่มีข้อไหนผ่าน ไม่มีข้อไหนซ่อมรายข้อได้ และ AI ไม่ได้บอกตรงๆ ว่าค้นแล้วไม่พบ
fixable = [h for h in held if h["ซ่อมด้วย"]]
honest = all(x["สถานะหลักฐาน"] == "ค้นแล้วไม่พบ" and x["คำค้นที่ใช้"] and len(x["ช่องว่าง"]) >= 10 for x in rows)
if not last and not any(f["ตรวจคำยก"] == "ตรง" for f in facts) and not fixable and not honest:
    stop("ยังไม่มีข้อเท็จจริงที่ใช้ได้สักข้อ: " + (" | ".join(f"{h['รหัส']}: {h['เหตุ'][:200]}" for h in held[:6]) or "ไม่มีหลักฐานในคำตอบ")
         + " · ให้หาเอกสารต้นตอที่เปิดอ่านได้ (เว็บทางการ หน่วยงาน หรือบริษัทเจ้าของเรื่อง) หรือตอบว่าไม่พบพร้อมบอกช่องว่าง", retry=True)
notes += [f"{h['รหัส']}: {h['เหตุ']}" for h in widen]
problems = notes + [f"{h['รหัส']}: {h['เหตุ']}" for h in held]
doc = {"ข่าว": code, "หมวด": (trunk or {}).get("หมวด", ""), "แหล่ง": registry, "ข้อเท็จจริง": facts, "กิ่ง": rows,
       "ดึงไม่ได้": [{"url": u, "เหตุ": e} for u, e in fail + skipped],
       **({"โปรแกรมปรับให้": notes} if notes else {}),
       **({"พบแต่ตรวจไม่ได้": [{x: v for x, v in h.items() if x != "ท่อนในหน้า"} for h in held]} if held else {})}
FIX_F = f"_รอซ่อมกิ่ง-{code}.json"  # ใบงานของกล่องซ่อมรายข้อ (มีเฉพาะเมื่อมีข้อที่ซ่อมได้)
if len(json.dumps(doc, ensure_ascii=False).encode("utf-8")) > 64 * 1024:
    stop(f"{FACT_F} ใหญ่เกิน 64 KB (สัญญาไฟล์ ข้อ 3) · ให้เขียนข้อเท็จจริงสั้นลงและคำยกท่อนเดียว", retry=not last)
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
mine_names = [FACT_F, MD_F, FIX_F] + [f["name"][len(code) + 1:] for f in files]
out = keep_all(mine_names) + files + [{"name": f"{code}/{FACT_F}", "json": doc}, {"name": f"{code}/{MD_F}", "text": "\n".join(md)}]
out += [{"name": f"{code}/{FIX_F}", "json": {"ข่าว": code, "รอซ่อม": fixable + widen, "นักเจาะตอบ": {k: got[k]["ผล"] for k in ids}}}] if fixable else []
print(f"ข่าว {code} → ผลกิ่ง · {len(facts)} ข้อ · ดึงได้ {sum(1 for x in registry.values() if x['ไฟล์ต้นฉบับ'])} หน้า · ดึงไม่ได้ {len(fail)}")
answer({"port": PORT, "files": out})
sys.stdout.flush()
if any(t.is_alive() for t in threads):
    os._exit(0)
