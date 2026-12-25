"""กติกาของ 3 กล่อง AI ในกรุ๊ป "4 · แก่นข่าว v2" (เฝ้า 3 · สาย v2 · ชุด D · 4 ธ.ค. 2569) ไฟล์เดียวใช้ทั้ง 3 กล่อง
บอกกล่องจากชื่อกล่อง:
    "...บอกแก่นข่าว..."         4.1 ห้องถามตรง: แก่นชั่วคราวหนึ่งประโยค ทุกส่วนคัดคำจากเอกสารตรงตัว
    "...ผิดจากที่คาด..."         4.2 ห้องความคาดหมาย: เทียบสิ่งที่มีคนคาดไว้ก่อนกับผลจริง · งดตอบได้เมื่อไม่มีหลักฐาน
    "...ชั่งน้ำหนักแก่นข่าว..."   4.3 บก.: เลือกแก่นจากสองห้อง ให้เอกสารตัดสินคำ → ใบแก่นข่าว-<id>.md + _แก่นข่าว-<id>.json
ที่มา: โรงงานต้นไม้ กรุ๊ป 5 (5.4 core_direct · 5.5 core_expect · 5.6 core_editor, core_form.py) ปรับให้อ่านไฟล์ตามสัญญาไฟล์ v2
แทนแฟ้ม JSON ของต้นไม้ · ห้องแยกกันจริง (ตรวจได้ตั้งแต่รอบแรก):
  · 4.2 ทำคำสั่งจากไฟล์ของลำต้นเท่านั้น ไม่เคยอ่าน _ห้องแก่น-<id>.json ของ 4.1 (ไฟล์นั้นติดชิ้นงานไปด้วยตามกติกากลางข้อ 2
    แต่ AI ไม่เห็น เพราะกติกาไม่แนบไฟล์ใดเลย attach = [] แล้วเขียนคำสั่งเอง)
  · ห้องละรหัสห้อง (canary) จากเลขงาน ต้องตอบกลับมาตรงตัว · บก. เห็นคำตอบของห้องโดยตัดรหัสห้องออก และสลับลำดับตามรหัสข่าว
before: ทำคำสั่ง (แฟ้มข่าว: ผู้อ่าน · ข่าวต้นทาง N# · ข้อเท็จจริงลำต้น T# · ต้นฉบับเต็ม · บทสรุปของนักเจาะ)
after:  ตรวจคำตอบ (คำยกตรงตัวในเอกสารของรหัสที่อ้าง · กฎของห้อง · ห้ามชื่อสำนักข่าวในแก่น) · ผิดครั้งแรก = ให้ AI ตอบใหม่
        พร้อมเหตุผล · ครั้งที่สองที่ยังผิด = ใช้ได้แต่จดข้อที่ผิดไว้ และส่วนของแก่นที่พิสูจน์ไม่ได้ถูกย้ายออกจากส่วนประกอบ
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

ROLES = {"บอกแก่นข่าว": "core", "ผิดจากที่คาด": "expect", "ชั่งน้ำหนักแก่นข่าว": "editor"}
STAGES = ["มีคนเสนอหรือคาดการณ์", "ประกาศหรือตัดสินแล้ว", "เริ่มใช้หรือลงมือแล้ว", "เกิดผลที่วัดได้แล้ว"]
EXPECT = ["เกินคาด", "ต่ำกว่าคาด", "ตามคาด", "งดตอบ"]
BEAT = re.compile(r"(เกิน|ดีกว่า|ต่ำกว่า|สูงกว่า|แย่กว่า|น้อยกว่า|มากกว่า)(ที่)?(ตลาด)?(คาด|ความคาดหมาย|ความคาดหวัง)")
SAID = re.compile(r"(ระบุว่า|รายงานว่า|กล่าวว่า|ระบุ|ชี้แจงว่า|ตามที่)")
ROOM_FILE = {"core": f"_ห้องแก่น-{code}.json", "expect": f"_ห้องคาดหมาย-{code}.json"}
CARD_MD, CARD_JSON = f"ใบแก่นข่าว-{code}.md", f"_แก่นข่าว-{code}.json"

found = [r for k, r in ROLES.items() if k in str(info.get("box_label") or "")]
if len(found) != 1:
    stop(f"ชื่อกล่อง {info.get('box_label')!r} ต้องมีคำใดคำหนึ่ง: {', '.join(ROLES)} (กติกานี้ใช้กับ 4.1–4.3 ของกรุ๊ปแก่นข่าว)")
role = found[0]
missing = [what for what, p in ((f"ข่าวต้นทาง (ข่าวต้นทาง-{code}.md)", raw_p), ("ใบงาน", sheet_p), ("ผลเจาะ", dig_p),
                                ("ข้อเท็จจริงลำต้น", facts_p), ("ผู้อ่านหลัก (_ผู้อ่าน จากด่านขนาด)", reader)) if not p]
if missing:
    stop(f"ข่าว {code}: ชิ้นงานขาด {', '.join(missing)} · แก่นข่าวต้องอ่านลำต้นที่ครบ จึงพักงานไว้ (ส่งไฟล์ที่ขาดมาก่อน)")
bad = check_facts(trunk, "ข้อเท็จจริงลำต้น", r"T\d+")
if bad:
    stop("ไฟล์ข้อเท็จจริงลำต้นผิดรูป: " + " · ".join(bad[:8]))
docs = documents([("ลำต้น", trunk["แหล่ง"])])
order = list(dict.fromkeys(f"ลำต้น:{f['แหล่ง']}" for f in trunk["ข้อเท็จจริง"] if f["แหล่ง"])) + \
    [k for k in docs if k not in {f"ลำต้น:{f['แหล่ง']}" for f in trunk["ข้อเท็จจริง"]}]
ev = evidence_of(docs)
DIG_PARTS = ("คำตอบสั้น", "เกิดอะไรขึ้น", "ทำไม / เบื้องหลัง", "ตัวเลขเทียบ", "ใครได้ใครเสีย", "ต่อไปต้องจับตา", "ช่องว่างและข้อขัดกัน")
file_in = {
    "ผู้อ่าน": reader,
    "ผู้อ่านหลักในใบงาน": one_line(sheet.get("ผู้อ่านหลัก")),
    "วันที่ข่าว": news_time,
    "ข่าวต้นทาง": news,
    "คำถามลำต้น": sheet.get("คำถามลำต้น", ""),
    "บทสรุปของนักเจาะ": {k: v for k, v in dig.items() if k.startswith(DIG_PARTS)},
    "ข้อเท็จจริงลำต้น": trunk_facts(),
    "ต้นฉบับเต็ม": full_texts(docs, order),
}


def canary(r: str) -> str:
    return f"{r}-" + hashlib.sha256(f"{info.get('box_id')}|{job}|{code}".encode()).hexdigest()[:8]


def room(r: str) -> dict:
    p = find(ROOM_FILE[r])
    if not p:
        stop(f"ข่าว {code}: ยังไม่มีคำตอบของ {'4.1 ห้องถามตรง' if r == 'core' else '4.2 ห้องความคาดหมาย'} ({ROOM_FILE[r]}) "
             "· บก. ต้องได้ชิ้นงานที่ผ่านทั้งสองห้องก่อน")
    d = json_of(p, ROOM_FILE[r])
    a = dict(d.get("คำตอบ") or {})
    a.pop("รหัสห้อง", None)
    if d.get("ข้อที่ตรวจไม่ผ่าน"):
        a["ข้อที่ระบบตรวจไม่ผ่าน"] = d["ข้อที่ตรวจไม่ผ่าน"]
    if d.get("ลดเป็นงดตอบ"):  # ห้องความคาดหมายที่ตรวจไม่ผ่านสองครั้ง: บก. เห็นเป็นงดตอบ (ทางที่อ้างน้อยกว่า)
        a.update(สถานะ="งดตอบ", แก่น="", ส่วนประกอบ=[], หมายเหตุระบบ=d["ลดเป็นงดตอบ"])
    return a


def shown_rooms() -> list:
    """สองห้องแบบที่ บก. เห็น: ไม่มีรหัสห้อง · ลำดับสลับตามรหัสข่าว (ห้อง 1 ไม่จำเป็นต้องเป็นห้องถามตรง)"""
    rooms = [room("core"), room("expect")]
    if int(hashlib.sha256(code.encode()).hexdigest(), 16) % 2:
        rooms.reverse()
    return [{"ห้อง": f"ห้อง {k}", "ข้อเสนอ": a} for k, a in enumerate(rooms, 1)]


if stage == "before":
    if role == "editor":
        rooms = shown_rooms()
        voters = [r["ห้อง"] for r in rooms if r["ข้อเสนอ"].get("แก่น")]
        prompt = "## แฟ้มข่าวและข้อเสนอของห้อง\n" + json.dumps(
            {"แฟ้ม": file_in, "ห้อง": rooms, "คู่ที่ต้องตัดสิน": [{"ก": a, "ข": b} for i, a in enumerate(voters) for b in voters[i + 1:]]},
            ensure_ascii=False)
    else:
        prompt = f"## รหัสห้อง\n{canary(role)}\n\n## แฟ้มของงานนี้\n" + json.dumps(file_in, ensure_ascii=False)
    print(f"ข่าว {code} · {role} · คำสั่ง {len(prompt):,} ตัวอักษร · ต้นฉบับเต็ม {sum(1 for x in file_in['ต้นฉบับเต็ม'] if x.get('ข้อความ'))} ฉบับ")
    answer({"attach": [], "prompt": prompt})
    sys.exit(0)

reply = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
port, a = reply["port"], reply["record"]
last = int(info.get("attempt") or 1) >= 2  # ครั้งที่สองขึ้นไป: คำตอบใช้ได้พร้อมจดข้อที่ผิด (แบบต้นไม้)


def parts_check(items: list, where: str) -> tuple:
    """(ส่วนที่ผ่าน, ส่วนที่ไม่ผ่าน พร้อมเหตุ) · ใส่ ตรวจคำยก ให้ทุกส่วน (โปรแกรมเป็นคนใส่ AI ใส่ไม่ได้)"""
    ok, out = [], []
    for i, p in enumerate(items, 1):
        why = quote_misses(f"{where}", [p], ev)
        status = "ตรง" if not why else ("ไม่มีต้นฉบับ" if p.get("รหัส") not in ev else "ไม่พบในต้นฉบับ")
        q = {**p, "ตรวจคำยก": status}
        (out if why else ok).append({**q, "เหตุ": why[0].replace(f"{where} ข้อ 1", f"{where} ข้อ {i}")} if why else q)
    return ok, out


def finish(name: str, doc: dict, extra: list = ()) -> None:
    files = keep_all([name, *[x["name"] for x in extra]]) + [{"name": f"{code}/{name}", "json": doc}] + \
        [{"name": f"{code}/{x['name']}", **{k: v for k, v in x.items() if k != "name"}} for x in extra]
    answer({"port": port, "files": files})
    sys.exit(0)


problems = []
if role in ("core", "expect"):
    if a.get("รหัสห้อง") != canary(role):
        problems.append(f"รหัสห้อง ต้องคัดจากหัวข้อ \"รหัสห้อง\" ตรงตัว ({canary(role)})")
    good, failed = parts_check(a.get("ส่วนประกอบ") or [], "ส่วนประกอบ")
    _, extra_bad = parts_check(a.get("ข้อเท็จจริงเสริม") or [], "ข้อเท็จจริงเสริม")
    problems += [x["เหตุ"] for x in failed + extra_bad]
    if outlet_of(a.get("แก่น")):
        problems.append(f"แก่นมีชื่อสำนักข่าว ({outlet_of(a.get('แก่น'))}) ให้อ้างคนพูดจริงหรือผู้ออกเอกสารแทน")
    if role == "core":
        if not one_line(a.get("แก่น")):
            problems.append("ไม่มีแก่น")
        elif not a.get("ส่วนประกอบ"):
            problems.append("มีแก่นแต่ไม่มีส่วนประกอบ")
    else:
        abstain = a.get("สถานะ") == "งดตอบ"
        if abstain:
            if one_line(a.get("แก่น")) or a.get("ส่วนประกอบ") or any(one_line(a.get(k)) for k in ("ใครคาด", "คาดอะไร", "คำยกฝั่งคาด")):
                problems.append("งดตอบ ต้องตอบ แก่น เป็น \"\" ส่วนประกอบ เป็น [] และ ใครคาด คาดอะไร คำยกฝั่งคาด เป็น \"\" "
                                "(เขียนสิ่งที่ต้องหาไว้ใน ยังไม่รู้)")
            if len(one_line(a.get("ยังไม่รู้"))) < 10:
                problems.append("งดตอบ ต้องบอกใน ยังไม่รู้ ว่าขาดหลักฐานอะไร และต้องหาเอกสารแบบไหน")
        else:
            for k in ("ใครคาด", "คาดเมื่อไร", "คาดอะไร", "ผลจริง", "เทียบกันได้ไหม", "แก่น"):
                if not one_line(a.get(k)):
                    problems.append(f"สถานะ {a.get('สถานะ')} ต้องมี {k} (ถ้าขาดข้อใด ให้งดตอบ)")
            sides = [{"รหัส": a.get("รหัสฝั่งคาด", ""), "คำยก": a.get("คำยกฝั่งคาด", "")},
                     {"รหัส": a.get("รหัสฝั่งจริง", ""), "คำยก": a.get("คำยกฝั่งจริง", "")}]
            problems += [m.replace("ข้อ 1", "ฝั่งคาด").replace("ข้อ 2", "ฝั่งจริง") for m in quote_misses("ความคาดหมาย", sides, ev)]
            if not a.get("ส่วนประกอบ"):
                problems.append("มีแก่นแต่ไม่มีส่วนประกอบ")
    if problems and not last:
        stop("คำตอบไม่ผ่านการตรวจ: " + " · ".join(problems[:12]), retry=True)
    doc = {"ข่าว": code, "ห้อง": "ถามตรง" if role == "core" else "ความคาดหมาย", "รหัสห้อง": canary(role), "คำตอบ": a,
           **({"ข้อที่ตรวจไม่ผ่าน": problems} if problems else {})}
    if role == "expect" and problems and a.get("สถานะ") != "งดตอบ":
        doc["ลดเป็นงดตอบ"] = "ครั้งที่สองยังตรวจไม่ผ่าน ระบบจึงถือว่างดตอบ (ทางที่อ้างน้อยกว่า)"
    port = "ส่งต่อ"
    finish(ROOM_FILE[role], doc)

# ---- 4.3 บก.ชั่งน้ำหนักแก่นข่าว
rooms = shown_rooms()
expect_doc = json_of(find(ROOM_FILE["expect"]), ROOM_FILE["expect"])
ex = expect_doc.get("คำตอบ") or {}
abstained = ex.get("สถานะ") == "งดตอบ" or bool(expect_doc.get("ลดเป็นงดตอบ"))
if port != "แก่นข่าว":
    stop("4.3 ส่งได้ทางเดียวคือ แก่นข่าว (สาย v2 ไม่พักข่าวเพราะหลักฐานน้อยหรือข้อเท็จจริงขัดกัน: ให้เขียนแก่นที่สั้นแต่จริง "
         "แล้วบอกจุดขัดใน จุดขัดกัน และ ยังไม่รู้)", retry=True)
core = one_line(a.get("แก่น"))
good, failed = parts_check(a.get("ส่วนประกอบ") or [], "ส่วนประกอบ")
problems += [x["เหตุ"] for x in failed]
for where in ("แก่นรอง", "ข้อที่ห้องส่วนน้อยเห็น"):
    _, b2 = parts_check(a.get(where) or [], where)
    problems += [x["เหตุ"] for x in b2]
if not core:
    problems.append("ไม่มีแก่น")
elif not a.get("ส่วนประกอบ"):
    problems.append("มีแก่นแต่ไม่มีส่วนประกอบ")
if outlet_of(core):
    problems.append(f"แก่นมีชื่อสำนักข่าว ({outlet_of(core)}) ให้อ้างคนพูดจริงหรือผู้ออกเอกสารแทน")
if abstained and BEAT.search(core) and not SAID.search(core):
    problems.append("ห้องความคาดหมายงดตอบ: ห้ามเขียนว่าเกินคาด/ต่ำกว่าคาดเป็นข้อเท็จจริง ให้บอกว่าใครเป็นคนพูด หรือตัดออก")
voters = [r["ห้อง"] for r in rooms if r["ข้อเสนอ"].get("แก่น")]
if len(voters) == 2 and not a.get("คู่ที่ตัดสิน"):
    problems.append("ต้องตัดสินคู่ ห้อง 1 กับ ห้อง 2")
if any(s not in voters for s in a.get("ห้องที่หนุน") or []):
    problems.append(f"ห้องที่หนุน ต้องเป็นห้องที่เสนอแก่น ({', '.join(voters) or 'ไม่มี'})")
if problems and not last:
    stop("คำตอบไม่ผ่านการตรวจ: " + " · ".join(problems[:12]), retry=True)


def expectation() -> dict:
    """ผิดจากที่คาด ตามสัญญาไฟล์: จากห้องความคาดหมาย (ห้องที่ไม่เห็นแก่นของห้องอื่น) · แหล่ง = S ของรหัสฝั่งคาด"""
    if abstained:
        return {"สถานะ": "งดตอบ", "ใครคาด": "", "คาดอะไร": "", "ผลจริง": "", "แหล่ง": "", "รหัส": "",
                "เหตุ": one_line(ex.get("ยังไม่รู้")) or one_line(expect_doc.get("ลดเป็นงดตอบ"))}
    k = ex.get("รหัสฝั่งคาด", "")
    f = next((x for x in trunk["ข้อเท็จจริง"] if x["รหัส"] == k), None)
    return {"สถานะ": ex.get("สถานะ"), "ใครคาด": one_line(ex.get("ใครคาด")), "คาดเมื่อไร": one_line(ex.get("คาดเมื่อไร")),
            "คาดอะไร": one_line(ex.get("คาดอะไร")), "ผลจริง": one_line(ex.get("ผลจริง")),
            "แหล่ง": f["แหล่ง"] if f else (NEWS if k == NEWS else ""), "รหัส": k, "คำยก": ex.get("คำยกฝั่งคาด", "")}


part = lambda p: {"ส่วน": p.get("ส่วน", ""), "ข้อความ": p.get("ข้อความ", ""), "รหัส": p.get("รหัส", ""),  # noqa: E731
                  "คำยก": p.get("คำยก", ""), "ตรวจคำยก": p["ตรวจคำยก"]}
exp = expectation()
card = {
    "ข่าว": code, "แก่น": core, "เปลี่ยนอะไร": one_line(a.get("เปลี่ยนอะไร")), "ให้ใคร": one_line(a.get("ให้ใคร")),
    "ขั้นของเหตุการณ์": a.get("ขั้น"), "ณ เมื่อไร": one_line(a.get("ณเมื่อไร")), "เทียบกับ": one_line(a.get("เทียบกับ")),
    "ส่วนประกอบ": [part(p) for p in good],
    "ส่วนที่ตรวจไม่ผ่าน": [{**part(p), "เหตุ": p["เหตุ"]} for p in failed],
    "แก่นผ่านตรวจครบ": not failed and not problems,
    "ผิดจากที่คาด": exp,
    "ยังไม่รู้": one_line(a.get("ยังไม่รู้")), "ถ้าเจอสิ่งนี้ต้องแก้แก่น": one_line(a.get("ถ้าเจอต้องเปลี่ยน")),
    "ตัดออกจากแก่น": one_line(a.get("ตัดออกจากแก่น")), "คำอธิบายอื่นที่ยังตัดไม่ได้": one_line(a.get("คำอธิบายอื่นที่ยังตัดไม่ได้")),
    "แก่นรอง": a.get("แก่นรอง") or [], "ข้อที่ห้องส่วนน้อยเห็น": a.get("ข้อที่ห้องส่วนน้อยเห็น") or [],
    "คำถามชวนอ่าน": one_line(a.get("คำถามชวนอ่าน")), "ฉากเปิด": one_line(a.get("ฉากเปิด")),
    "ห้องที่หนุน": a.get("ห้องที่หนุน") or [], "ที่มาร่วม": one_line(a.get("ที่มาร่วม")),
    **({"ข้อที่ตรวจไม่ผ่าน": problems} if problems else {}),
}
cell = lambda s: one_line(s).replace("|", "/")  # noqa: E731
lines = [f"# ใบแก่นข่าว — {code}", "", "## แก่นข่าว", "", core or "(ไม่มีแก่น)", "",
         f"- เปลี่ยนอะไร: {card['เปลี่ยนอะไร'] or '-'}", f"- ให้ใคร: {card['ให้ใคร'] or '-'}",
         f"- ขั้นของเหตุการณ์: {card['ขั้นของเหตุการณ์'] or '-'} · ณ: {card['ณ เมื่อไร'] or '-'} · เทียบกับ: {card['เทียบกับ'] or '-'}",
         *(["- ⚠ แก่นนี้มีส่วนที่ตรวจกับเอกสารไม่ผ่าน (ดูหัวข้อ ส่วนที่ตรวจไม่ผ่าน) ใช้ได้เฉพาะส่วนที่ผ่าน"] if failed else []), "",
         "## ส่วนประกอบและหลักฐาน", "", "| ส่วน | ข้อความ | รหัส | คำยกจากเอกสาร | ตรวจคำยก |", "|---|---|---|---|---|",
         *[f"| {cell(p['ส่วน'])} | {cell(p['ข้อความ'])} | {p['รหัส']} | {cell(p['คำยก'])} | {p['ตรวจคำยก']} |" for p in card["ส่วนประกอบ"]], ""]
if failed:
    lines += ["## ส่วนที่ตรวจไม่ผ่าน (ห้ามใช้เป็นข้อเท็จจริง)", "",
              *[f"- {cell(p['ข้อความ'])} · {p['รหัส']} · {p['เหตุ']}" for p in card["ส่วนที่ตรวจไม่ผ่าน"]], ""]
lines += ["## ผิดจากที่คาดไหม", "",
          (f"- งดตอบ: ไม่มีหลักฐานว่าใครคาดอะไรไว้ก่อน · ห้ามเขียนว่าเกินคาดหรือต่ำกว่าคาดเป็นข้อเท็จจริง · {exp['เหตุ']}"
           if exp["สถานะ"] == "งดตอบ" else
           f"- {exp['สถานะ']}: {exp['ใครคาด']} คาด {exp['คาดอะไร']} ({exp.get('คาดเมื่อไร') or '-'}) · ผลจริง {exp['ผลจริง']} · {exp['รหัส']}"), "",
          "## ยังไม่รู้ (ห้ามเขียนเกิน)", "", card["ยังไม่รู้"] or "-", "",
          "## ถ้าค้นต่อแล้วเจอสิ่งนี้ ต้องแก้แก่น", "", card["ถ้าเจอสิ่งนี้ต้องแก้แก่น"] or "-", "",
          "## ตัดออกจากแก่น", "", card["ตัดออกจากแก่น"] or "-", "",
          "## คำอธิบายอื่นที่ยังตัดไม่ได้", "", card["คำอธิบายอื่นที่ยังตัดไม่ได้"] or "-", ""]
if card["แก่นรอง"]:
    lines += ["## แก่นรอง", "", *[f"- {cell(x.get('แก่น'))} · {x.get('รหัส')} \"{cell(x.get('คำยก'))}\"" for x in card["แก่นรอง"]], ""]
if card["ข้อที่ห้องส่วนน้อยเห็น"]:
    lines += ["## ข้อเท็จจริงที่ห้องส่วนน้อยเห็น", "",
              *[f"- {cell(x.get('ข้อเท็จจริง'))} · {x.get('รหัส')} · ใช้ในแก่นไหม: {cell(x.get('ใช้ไหม'))}" for x in card["ข้อที่ห้องส่วนน้อยเห็น"]], ""]
lines += ["## ข้อเสนอเปิดเรื่อง", "", f"- คำถามชวนอ่าน: {card['คำถามชวนอ่าน'] or '-'}", f"- ฉากเปิด: {card['ฉากเปิด'] or '-'}", "",
          "## ห้องที่เห็นด้วยและจุดขัดกัน", "", f"- ห้องที่หนุนแก่นนี้: {', '.join(card['ห้องที่หนุน']) or 'ไม่มี'}",
          *[f"- {x.get('ก')} กับ {x.get('ข')}: {x.get('ความสัมพันธ์')} ({cell(x.get('คำที่ชี้'))})" for x in a.get("คู่ที่ตัดสิน") or []],
          *[f"- ขัดกันเรื่อง {cell(x.get('เรื่อง'))}: เอกสาร {x.get('รหัส')} บอกว่า \"{cell(x.get('คำยก'))}\" → {cell(x.get('ตัดสิน'))}"
            for x in a.get("จุดขัดกัน") or []], ""]
if problems:
    lines += ["## ข้อที่ตรวจไม่ผ่านหลังตอบสองครั้ง", "", *[f"- {cell(x)}" for x in problems], ""]
lines += ["## ไฟล์ที่ส่งต่อ", "", f"- ใบแก่นข่าวสำหรับโปรแกรม: [{CARD_JSON}]({CARD_JSON})",
          f"- คำตอบของสองห้อง: [{ROOM_FILE['core']}]({ROOM_FILE['core']}) · [{ROOM_FILE['expect']}]({ROOM_FILE['expect']})",
          f"- ผลเจาะ: [ผลเจาะ-{code}.md](ผลเจาะ-{code}.md) · ทุกไฟล์ที่รับมาส่งต่อครบตรงทุกไบต์", ""]
print(f"ข่าว {code} → แก่นข่าว · ส่วนประกอบ {len(good)} ผ่าน / {len(failed)} ไม่ผ่าน · ความคาดหมาย {exp['สถานะ']}")
port = "แก่นข่าว"
finish(CARD_JSON, card, [{"name": CARD_MD, "text": "\n".join(lines)}])
