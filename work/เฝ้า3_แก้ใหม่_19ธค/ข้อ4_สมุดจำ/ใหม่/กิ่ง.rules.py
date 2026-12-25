"""กติกาของ 3 กล่อง AI คิดอย่างเดียวในกรุ๊ป "5 · กิ่ง v2" (เฝ้า 3 · สาย v2 · ชุด D · 4 ธ.ค. 2569) ไฟล์เดียวใช้ 3 กล่อง
บอกกล่องจากชื่อกล่อง:
    "...แตกกิ่ง..."      5.1 คิดกิ่งให้ครบ (คำถามที่คนอ่านยังค้าง · ทิศ · ความต้องการแฝง · อนุมาน/มีเสียงผู้อ่าน)
                         → _กิ่งทั้งหมด-<id>.json + กิ่งทั้งหมด-<id>.md
    "...ตัดแต่งกิ่ง..."   5.2 เรียงแล้วเลือก 1–2 กิ่งไปค้น (ข้อเสนอท้ายแล็บ T1) · ค้นเอกสาร ≤ 2 · วัดราคา ≤ 1
                         → _กิ่งที่เลือก-<id>.json + ตัดแต่งกิ่ง-<id>.md
    "...เลือกหุ้น..."     5.4 ล็อกตราสาร ตัวเทียบ และช่วงเวลา ก่อนเห็นราคา (โต๊ะตลาด 4.1 ของต้นไม้, price_lock.py)
                         → _ล็อกราคา-<id>.json · ไม่มีกิ่งราคา = ส่งผ่าน
ที่มา: โรงงานต้นไม้ 6.1 wide_w1 (คำสั่งรอบแก้ของแล็บ T1 ที่เจอทิศของนักข่าว 94%) · 6.2 wide_w2 + ข้อเสนอ "เรียงแล้วเลือก"
· 4.1 team_market · อ่านไฟล์ตามสัญญาไฟล์ v2 แทนแฟ้ม JSON ของต้นไม้ · ทุกกล่องส่งต่อทุกไฟล์ที่ได้รับตรงทุกไบต์
17 ธ.ค. 2569: ไฟล์หัวหน้าบอก เจาะลำต้น → 5.1 5.2 ตอบข่าวสั้นไม่มีกิ่งเอง ไม่เรียก AI (คุณTop ทาง ก)
คำตอบที่ผิดครั้งแรก = ให้ AI ตอบใหม่พร้อมเหตุผล · ครั้งที่สองที่ยังผิด: 5.1 ใช้ได้พร้อมจดข้อที่ผิด · 5.2 ปรับเป็นทางที่ทำน้อยกว่า
(กิ่งที่เกินงบหรือไม่มีใบค้นเป็นสำรอง) แล้วจดไว้ · 5.4 ตราสารที่ล็อกไม่ครบไม่ถูกวัด (แบบต้นไม้)
"""
# ==== ชิ้นงาน · วางจาก ใหม่/ชิ้นงาน.py (ชุด D) · ห้ามแก้ในไฟล์กติกา ให้แก้ที่ ชิ้นงาน.py แล้วรัน ใหม่/ประกอบ.py ====
# ส่วนนี้อ่านชิ้นงานหนึ่งข่าว (โฟลเดอร์ <รหัสข่าว>/ ตามสัญญาไฟล์ v2) ให้ทุกกล่อง AI ของกรุ๊ป 4 แก่นข่าว และกรุ๊ป 5 กิ่ง
# ใช้แบบเดียวกัน: หาไฟล์ตามชื่อ แยกข่าวต้นทางเป็นย่อหน้า อ่านข้อเท็จจริงลำต้น (รหัส T) กับต้นฉบับเต็ม และทำรายการ
# "ส่งต่อทุกไฟล์ตรงทุกไบต์" (กติกากลางข้อ 2) · อ่านอย่างเดียว ไม่เขียนไฟล์
# ข่าวมาจากเว็บไหนก็ได้ (สัญญาไฟล์ กติกากลางข้อ 1 · แก้ 4 ธ.ค. บ่าย): รหัสข่าว ลิงก์ข่าว และชื่อที่ห้ามเอ่ย อ่านจาก
# _คัดข่าว-<รหัสข่าว>.json ที่เดียว · ใบข่าวชื่อ ข่าวต้นทาง-<รหัสข่าว>.md เสมอ · ไม่มีชื่อเว็บหรือรูปแบบลิงก์ของเว็บข่าวใดในส่วนนี้
import datetime
import difflib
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
                       "\ufeff": "", "\u2060": "", "\u2010": "", "\u2011": "", "-": "", "\ufffe": "", "|": "", "*": ""})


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
from datetime import date, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROLES = {"แตกกิ่ง": "sprout", "ตัดแต่งกิ่ง": "prune", "เลือกหุ้น": "market"}
DIRS = ["ขั้นถัดไปและเงื่อนไขอนาคต", "ผลต่างระหว่างคนที่ได้รับผล", "กรณีเทียบหรือฐานอ้างอิงอื่น", "ฐานเดิมและอดีต",
        "กติกา สิทธิ และผู้รับผิดชอบ", "ทางเลือกที่ผู้อ่านลงมือได้", "ธุรกิจและกลไกส่งผ่าน",
        "มุมของอีกฝ่ายหรืออีกคำอธิบาย", "ราคาและตลาดทุน"]  # = 6.1 wide_w1 ของต้นไม้ (สะกดตามตารางในคู่มือ)
SIGNALS = [f"S{i}" for i in range(1, 16)]
ROUTES = ["ใช้ข้อมูลที่มี", "ค้นเอกสาร", "วัดราคา", "รอวันข้อมูลออก", "สำรอง", "ตัด"]  # = สัญญาไฟล์ 5.2
CUTS = ["ไม่มีสัญญาณในลำต้น", "เดาอนาคตหรือราคาในอนาคต", "กว้างเกินจนตอบไม่ได้", "ตั้งธงก่อนโดยไม่มีหลักฐาน",
        "กระโดดข้ามห่วงโซ่", "คำแนะนำเฉพาะรายบุคคล", "ต้องลงพื้นที่หรือตามเส้นเงิน",
        "ไม่เปลี่ยนการตัดสินใจของคนอ่านกลุ่มนี้", "ซ้ำกับคำถามอื่นหรือซ้ำกับลำต้น"]
MAX_DOC, MAX_PRICE = 2, 1  # งบของสถานีกว้าง (ต้นไม้ 6.2: ค้นเอกสารใบละ ~67k token · ราคา ~21k)
ALL_F, PICK_F, LOCK_F = f"_กิ่งทั้งหมด-{code}.json", f"_กิ่งที่เลือก-{code}.json", f"_ล็อกราคา-{code}.json"
ALL_MD, PICK_MD = f"กิ่งทั้งหมด-{code}.md", f"ตัดแต่งกิ่ง-{code}.md"
BRANCH_F, CARD_F, VOICE_F = f"_ข้อเท็จจริงกิ่ง-{code}.json", f"_แก่นข่าว-{code}.json", f"_เสียงผู้อ่าน-{code}.json"

found = [r for k, r in ROLES.items() if k in str(info.get("box_label") or "")]
if len(found) != 1:
    stop(f"ชื่อกล่อง {info.get('box_label')!r} ต้องมีคำใดคำหนึ่ง: {', '.join(ROLES)} (กติกานี้ใช้กับ 5.1 5.2 5.4 ของกรุ๊ปกิ่ง)")
role = found[0]
card_p = find(CARD_F)
missing = [what for what, p in ((f"ข่าวต้นทาง (ข่าวต้นทาง-{code}.md)", raw_p), ("ใบงาน", sheet_p), ("ผลเจาะ", dig_p),
                                ("ข้อเท็จจริงลำต้น", facts_p), ("ผู้อ่านหลัก (_ผู้อ่าน จากด่านขนาด)", reader),
                                ("ใบแก่นข่าว (_แก่นข่าว)", card_p)) if not p]
if missing:
    stop(f"ข่าว {code}: ชิ้นงานขาด {', '.join(missing)} · กรุ๊ปกิ่งต้องได้ชิ้นงานที่ผ่านลำต้นและแก่นข่าวแล้ว จึงพักงานไว้")
bad = check_facts(trunk, "ข้อเท็จจริงลำต้น", r"T\d+")
if bad:
    stop("ไฟล์ข้อเท็จจริงลำต้นผิดรูป: " + " · ".join(bad[:8]))
card = json_of(card_p, CARD_F)
SKIP_DIG = ("สมุดคิด", "ทะเบียนแหล่ง", "ไฟล์ที่ส่งต่อ")
paras = news + [{"รหัส": f["รหัส"], "ข้อความ": f"{f['ข้อความ']} · คำยก: {f['คำยก']}"} for f in trunk["ข้อเท็จจริง"]] + \
    [{"รหัส": f"J{k}", "หัวข้อ": t, "ข้อความ": one_line(v)} for k, (t, v) in
     enumerate(((t, v) for t, v in dig.items() if not t.startswith(SKIP_DIG)), 1)] + \
    [{"รหัส": "C1", "หัวข้อ": "แก่นข่าว", "ข้อความ": one_line(card.get("แก่น"))},
     {"รหัส": "C2", "หัวข้อ": "ยังไม่รู้", "ข้อความ": one_line(card.get("ยังไม่รู้"))},
     {"รหัส": "C3", "หัวข้อ": "ถ้าเจอสิ่งนี้ต้องแก้แก่น", "ข้อความ": one_line(card.get("ถ้าเจอสิ่งนี้ต้องแก้แก่น"))}]
paras = [p for p in paras if p["ข้อความ"]]
para_text = {p["รหัส"]: flat(p["ข้อความ"]) for p in paras}
voices = []
if find(VOICE_F):
    v = json_of(find(VOICE_F), VOICE_F)
    voices = [x for x in (v.get("เสียง") if isinstance(v, dict) else None) or []
              if isinstance(x, dict) and re.fullmatch(r"V\d+", str(x.get("รหัส")))]
wide_in = {"ผู้อ่าน": reader, "วันที่ข่าว": news_time, "ลำต้น": paras, "คำใบ้จากใบงาน": hints,
           "ลำต้นถามไปแล้ว": dig.get("สมุดคิด", "")[:6000], "เสียงผู้อ่าน": voices}


def in_para(where: str, quote: str) -> bool:
    return where in para_text and len(flat(quote)) >= 2 and flat(quote) in para_text[where]


cell = lambda s: one_line(s).replace("|", "/")  # noqa: E731


def done(name: str, doc, md_name: str = "", md: str = "", port: str = "") -> None:
    files = keep_all([name] + ([md_name] if md_name else [])) + [{"name": f"{code}/{name}", "json": doc}]
    if md_name:
        files.append({"name": f"{code}/{md_name}", "text": md})
    answer({"port": port, "files": files})
    sys.exit(0)


last = int(info.get("attempt") or 1) >= 2
# ==== ซ่อมรูปแบบคำตอบ 5.1 5.2 โดยไม่ถาม AI ใหม่ (16 ธ.ค. 2569 · ใน Dev ถูกตีกลับ 6 จาก 8 งาน ครั้งละราว 40,000 token)
# ซ่อมเฉพาะสิ่งที่คำนวณได้จากคำตอบเอง · คำตอบที่ขาดเนื้อ (ไม่มีใบค้น ไม่บอกเหตุผลข่าวสั้น สองทางขัดกัน) ยังถามใหม่
def quote_home(where: str, quote: str) -> tuple:
    """(ย่อหน้า, คำยก) ที่ตรงตัวจริง หรือ ("", "") · คำยกอยู่ย่อหน้าอื่น = แก้รหัส · พิมพ์เพี้ยนเล็กน้อย = ใช้ท่อนที่ตรงยาวที่สุด (อย่างน้อยครึ่งหนึ่ง)"""
    if in_para(where, quote):
        return where, quote
    if len(flat(quote)) >= 8:
        for p in paras:
            if flat(quote) in para_text[p["รหัส"]]:
                return p["รหัส"], quote
    src = next((p["ข้อความ"] for p in paras if p["รหัส"] == where), "")
    m = difflib.SequenceMatcher(None, quote, src, autojunk=False).find_longest_match(0, len(quote), 0, len(src))
    part = src[m.b:m.b + m.size].strip()
    return (where, part) if len(flat(part)) >= max(12, len(flat(quote)) / 2) and in_para(where, part) else ("", "")


def tidy_sprout(a: dict) -> list:
    """5.1: ตารางสัญญาณ ทิศ และคำใบ้ คำนวณจากตัวกิ่งได้ · คืนรายการที่ซ่อม"""
    did, hint_ids, voice_ids = [], [h["รหัส"] for h in hints], {v["รหัส"] for v in voices}
    sig = {}
    for s in a["สัญญาณ"]:
        sig.setdefault(s["รหัส"], s)
    for k in SIGNALS:
        sig.setdefault(k, {"รหัส": k, "พบ": False, "คำยก": "", "ที่": "", "หมายเหตุ": "ไม่ได้ตอบ"})
    a["สัญญาณ"] = [sig[k] for k in SIGNALS]
    for s in a["สัญญาณ"]:
        if s["พบ"] and not in_para(s["ที่"], s["คำยก"]):
            at, q = quote_home(s["ที่"], s["คำยก"])
            s.update({"ที่": at, "คำยก": q} if at else {"พบ": False, "คำยก": "", "ที่": ""})
            did.append(f"{s['รหัส']}: " + ("แก้คำยก" if at else "คำยกไม่ตรง นับว่าไม่พบ"))
    ids = [b["รหัส"] for b in a["กิ่ง"]]
    for b in a["กิ่ง"]:
        k = b["รหัส"]
        if not in_para(b["ที่"], b["คำจากลำต้น"]):
            at, q = quote_home(b["ที่"], b["คำจากลำต้น"])
            if at:
                b.update({"ที่": at, "คำจากลำต้น": q})
                did.append(f"{k}: แก้คำจากลำต้น")
        if b["ฐาน"] == "มีเสียงผู้อ่าน" and b["เสียงผู้อ่าน"] not in voice_ids or b["ฐาน"] == "อนุมาน" and b["เสียงผู้อ่าน"]:
            b.update({"ฐาน": "อนุมาน", "เสียงผู้อ่าน": ""})
            did.append(f"{k}: ฐานเป็นอนุมาน")
        if b["คำใบ้"] and b["คำใบ้"] not in hint_ids:
            b["คำใบ้"] = ""
            did.append(f"{k}: ลบคำใบ้ที่ไม่มีในใบงาน")
        if b["ข้อเท็จจริงเดียวกับ"] is not None and (b["ข้อเท็จจริงเดียวกับ"] not in ids or b["ข้อเท็จจริงเดียวกับ"] == k):
            b["ข้อเท็จจริงเดียวกับ"] = None
            did.append(f"{k}: ลบข้อเท็จจริงเดียวกับที่ไม่มี")
    main = {b["ทิศ"] for b in a["กิ่ง"]}
    used = main | {x for b in a["กิ่ง"] for x in b["ทิศรอง"]}
    why = {d["ทิศ"]: one_line(d["เหตุผล"]) for d in a["ทิศที่ปิด"]}
    opened = [d for d in DIRS if d in main or d in used and d in a["ทิศที่เปิด"]]
    if set(opened) != set(a["ทิศที่เปิด"]) or set(why) != set(DIRS) - set(opened) or len(why) != len(a["ทิศที่ปิด"]):
        a["ทิศที่เปิด"] = opened
        a["ทิศที่ปิด"] = [{"ทิศ": d, "เหตุผล": why.get(d) or "ไม่มีกิ่งในทิศนี้"} for d in DIRS if d not in opened]
        did.append("ทิศที่เปิด/ปิด: จัดตามกิ่งที่มีจริง")
    old = {h["รหัส"]: h for h in reversed(a["คำใบ้"])}
    new = []
    for h in hint_ids:
        r = old.get(h) or {"กิ่ง": [], "เหตุผลที่ไม่แตก": ""}
        kids = list(dict.fromkeys([x for x in r["กิ่ง"] if x in ids] + [b["รหัส"] for b in a["กิ่ง"] if b["คำใบ้"] == h]))
        new.append({"รหัส": h, "กิ่ง": kids, "เหตุผลที่ไม่แตก": "" if kids else one_line(r["เหตุผลที่ไม่แตก"]) or "5.1 ไม่ได้บอกเหตุผล"})
    if new != a["คำใบ้"]:
        a["คำใบ้"] = new
        did.append("คำใบ้: จัดตามกิ่งที่อ้างถึง")
    return did


def tidy_prune(a: dict) -> list:
    """5.2: แถวซ้ำที่ทางเดียวกัน ลำดับ และช่องที่ต้องว่าง · ไม่เปลี่ยนว่ากิ่งไหนได้เจาะ"""
    did, route = [], {}
    for r in a["ทาง"]:
        if r["กิ่ง"] in route and route[r["กิ่ง"]]["ทาง"] == r["ทาง"]:
            did.append(f"{r['กิ่ง']}: แถวซ้ำ ใช้แถวแรก")
            continue
        if r["กิ่ง"] in route:  # สองทางขัดกัน โปรแกรมไม่เลือกให้
            return []
        route[r["กิ่ง"]] = r
    a["ทาง"] = list(route.values())
    for k, r in route.items():
        if r["ทาง"] != "ตัด" and r["เหตุตัด"]:
            r["เหตุตัด"] = ""
            did.append(f"{k}: ไม่ได้ตัด ลบเหตุตัด")
    way = lambda k: route[k]["ทาง"]  # noqa: E731
    alive = [k for k in dict.fromkeys(a["ลำดับ"]) if k in route and way(k) != "ตัด"]
    alive += [k for k in route if k not in alive and way(k) != "ตัด"]
    slots = [i for i, k in enumerate(alive) if way(k) in ("ค้นเอกสาร", "สำรอง")]
    for i, k in zip(slots, sorted([alive[i] for i in slots], key=lambda k: way(k) == "สำรอง")):
        alive[i] = k
    if alive != a["ลำดับ"]:
        a["ลำดับ"] = alive
        did.append("ลำดับ: จัดให้ครบและกิ่งที่ค้นอยู่ก่อนสำรอง")
    for sheet, want in (("ใบค้น", "ค้นเอกสาร"), ("ใบราคา", "วัดราคา")):
        one = {t["กิ่ง"]: t for t in reversed(a[sheet]) if t["กิ่ง"] in route and way(t["กิ่ง"]) == want}
        if len(one) != len(a[sheet]):
            a[sheet] = [one[k] for k in route if k in one]
            did.append(f"{sheet}: ลบใบที่เกิน")
    docs_ = any(r["ทาง"] == "ค้นเอกสาร" for r in route.values())
    kind = "มีกิ่ง" if docs_ or any(r["ทาง"] == "วัดราคา" for r in route.values()) else "ข่าวสั้น"
    if docs_ and any(one_line(x) for x in a["เหตุผลข่าวสั้น"].values()):
        a["เหตุผลข่าวสั้น"] = {k: "" for k in a["เหตุผลข่าวสั้น"]}
        did.append("เหตุผลข่าวสั้น: มีกิ่งค้นเอกสาร จึงว่าง")
    if a["ชนิดข่าว"] != kind:
        a["ชนิดข่าว"] = kind
        did.append(f"ชนิดข่าว: {kind}")
    return did


# ==== เจาะลำต้นอย่างเดียว (17 ธ.ค. 2569 · คุณTop ทาง ก) =====================================================================
# หัวหน้าเฝ้า 2 (2.0ค) สั่ง "เจาะลำต้น": ข่าวชนิดที่สั่งเก็บ ไม่มีตัวเลขเงินของผู้อ่านให้เจาะต่อ และตัวข่าวตอบเองได้
# 5.1 และ 5.2 ตอบข่าวสั้นไม่มีกิ่งเอง (ไม่เรียก AI) → ทางแยกอ่าน "ข้าม" → 5.6 → ตรวจหลักฐาน เหมือนข่าวสั้นที่ AI ตัดสิน
# เครื่องรับงานรุ่นก่อน ANVIL ข้อ 267 จบงานเองตั้งแต่ before ไม่ได้ → ข่าวนั้นแตกกิ่งด้วย AI ตามปกติ (ทำมากกว่า แต่ไม่พัง)
_head = find(f"_หัวหน้า-{code}.json")
_head_doc = json_of(_head, "ไฟล์หัวหน้า (_หัวหน้า จากเฝ้า 2)") if _head else {}
if not isinstance(_head_doc, dict):
    stop(f"ไฟล์หัวหน้า {rel[_head]} ต้องเป็นออบเจกต์ JSON")
TRUNK_ONLY = _head_doc.get("เจาะลำต้น") is True and bool((info.get("capabilities") or {}).get("form_before_result"))
TRUNK_WHY = "หัวหน้าข่าวเฝ้า 2 สั่งเจาะแค่ลำต้น: ข่าวชนิดที่สั่งเก็บ ไม่มีตัวเลขเงินของผู้อ่านให้เจาะต่อ และตัวข่าวตอบเองได้ ≥ 2 ใน 3 ข้อ"


def done_now(name: str, doc, md_name: str, md: str, port: str) -> None:
    """จบงานตั้งแต่ before โดยไม่เรียก AI (ANVIL ข้อ 267: ผลอยู่ใน _form_before.json {"result": …})"""
    files = keep_all([name, md_name]) + [{"name": f"{code}/{name}", "json": doc}, {"name": f"{code}/{md_name}", "text": md}]
    write("_form_before.json", {"result": {"port": port, "files": files, "note": f"เจาะแค่ลำต้น: {TRUNK_WHY}"[:500]}})
    print(f"ข่าว {code}: เจาะแค่ลำต้น · ไม่แตกกิ่ง (ไม่เรียก AI)")
    sys.exit(0)


if TRUNK_ONLY and role == "sprout" and stage == "before":
    done_now(ALL_F, {"ข่าว": code, "ผู้อ่าน": reader, "กิ่ง": [], "สัญญาณ": [], "ทิศที่เปิด": [],
                     "ทิศที่ปิด": [{"ทิศ": d, "เหตุผล": TRUNK_WHY} for d in DIRS], "คำใบ้": [], "จำนวนกิ่ง": 0, "เจาะลำต้น": True},
             ALL_MD, "\n".join([f"# กิ่งทั้งหมด — {code}", "", f"ผู้อ่าน: {reader} · 0 กิ่ง · เจาะแค่ลำต้น", "", f"- {TRUNK_WHY}", ""]),
             "ส่งตัดแต่งกิ่ง")

# ============================================================ 5.1 แตกกิ่ง
if role == "sprout":
    if stage == "before":
        answer({"attach": [], "prompt": "## แฟ้มของงานนี้\n" + json.dumps(wide_in, ensure_ascii=False)})
        sys.exit(0)
    a = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
    if fixed := tidy_sprout(a):
        print("ซ่อมรูปแบบ:", " · ".join(fixed))
    miss = []
    got = [s.get("รหัส") for s in a["สัญญาณ"]]
    if sorted(got, key=lambda x: (len(str(x)), str(x))) != SIGNALS:
        miss.append(f"สัญญาณ ต้องมี S1–S15 ข้อละครั้ง (ได้ {', '.join(map(str, got))})")
    for s in a["สัญญาณ"]:
        if s["พบ"] and not in_para(s["ที่"], s["คำยก"]):
            miss.append(f"{s['รหัส']}: คำยก ต้องคัดจากย่อหน้า {s['ที่'] or '(ว่าง)'} ของลำต้นตรงตัว")
    ids = [b["รหัส"] for b in a["กิ่ง"]]
    if len(set(ids)) != len(ids) or not all(re.fullmatch(r"B\d+", i) for i in ids):
        miss.append("รหัสกิ่ง ต้องเป็น B1, B2, … ไม่ซ้ำกัน")
    hint_ids, voice_ids = {h["รหัส"] for h in hints}, {v["รหัส"] for v in voices}
    for b in a["กิ่ง"]:
        k = b["รหัส"]
        if b["ทิศ"] not in DIRS or any(x not in DIRS for x in b["ทิศรอง"]):
            miss.append(f"{k}: ทิศ และ ทิศรอง ต้องเป็นทิศในตาราง สะกดตรงตัว")
        if not in_para(b["ที่"], b["คำจากลำต้น"]):
            miss.append(f"{k}: คำจากลำต้น ต้องคัดจากย่อหน้า {b['ที่'] or '(ว่าง)'} ตรงตัว")
        if len(one_line(b["ความต้องการแฝง"])) < 6 or len(one_line(b["ใช้ทำอะไร"])) < 6:
            miss.append(f"{k}: ต้องบอก ความต้องการแฝง และ ใช้ทำอะไร")
        if b["ฐาน"] == "มีเสียงผู้อ่าน" and b["เสียงผู้อ่าน"] not in voice_ids:
            miss.append(f"{k}: ฐาน มีเสียงผู้อ่าน ต้องอ้างรหัส V ที่มีในแฟ้ม (แฟ้มนี้มี {', '.join(sorted(voice_ids)) or 'ไม่มีเสียงผู้อ่าน'}) "
                        "ไม่มีให้ใช้ อนุมาน")
        if b["ฐาน"] == "อนุมาน" and b["เสียงผู้อ่าน"]:
            miss.append(f"{k}: ฐาน อนุมาน ต้องให้ เสียงผู้อ่าน เป็น \"\"")
        if b["คำใบ้"] and b["คำใบ้"] not in hint_ids:
            miss.append(f"{k}: คำใบ้ {b['คำใบ้']} ไม่มีในใบงาน")
        if b["ข้อเท็จจริงเดียวกับ"] is not None and (b["ข้อเท็จจริงเดียวกับ"] not in ids or b["ข้อเท็จจริงเดียวกับ"] == k):
            miss.append(f"{k}: ข้อเท็จจริงเดียวกับ ชี้กิ่งที่ไม่มี")
    opened, closed = set(a["ทิศที่เปิด"]), {d["ทิศ"] for d in a["ทิศที่ปิด"]}
    if opened & closed or (opened | closed) != set(DIRS) or len(a["ทิศที่ปิด"]) != len(closed):
        miss.append("ทั้ง 9 ทิศต้องอยู่ใน ทิศที่เปิด หรือ ทิศที่ปิด อย่างใดอย่างหนึ่ง ไม่ซ้ำกัน")
    used = {b["ทิศ"] for b in a["กิ่ง"]} | {x for b in a["กิ่ง"] for x in b["ทิศรอง"]}
    if opened - used:
        miss.append(f"ทิศที่เปิดต้องมีกิ่งอย่างน้อยหนึ่งกิ่ง (ไม่มีกิ่ง: {', '.join(sorted(opened - used))})")
    if {b["ทิศ"] for b in a["กิ่ง"]} & closed:
        miss.append("ทิศหลักของกิ่งต้องอยู่ใน ทิศที่เปิด")
    rows = {h["รหัส"]: h for h in a["คำใบ้"]}
    if sorted(rows) != sorted(hint_ids) or len(rows) != len(a["คำใบ้"]):
        miss.append(f"คำใบ้ ต้องมีทุกข้อจากใบงานข้อละครั้ง ({', '.join(sorted(hint_ids)) or 'ใบงานไม่มีคำใบ้'})")
    for h in a["คำใบ้"]:
        if any(x not in ids for x in h["กิ่ง"]) or bool(h["กิ่ง"]) == bool(one_line(h["เหตุผลที่ไม่แตก"])):
            miss.append(f"คำใบ้ {h['รหัส']}: บอกรหัสกิ่งที่แตก หรือเหตุผลที่ไม่แตก อย่างใดอย่างหนึ่ง")
    for b in a["กิ่ง"]:
        if b["คำใบ้"] in rows and b["รหัส"] not in rows[b["คำใบ้"]]["กิ่ง"]:
            miss.append(f"{b['รหัส']} บอกว่ามาจาก {b['คำใบ้']} แต่แถวคำใบ้นั้นไม่มีกิ่งนี้")
    if miss and not last:
        stop("คำตอบไม่ผ่านการตรวจ: " + " · ".join(miss[:12]), retry=True)
    doc = {"ข่าว": code, "ผู้อ่าน": reader, "กิ่ง": a["กิ่ง"], "สัญญาณ": a["สัญญาณ"], "ทิศที่เปิด": a["ทิศที่เปิด"],
           "ทิศที่ปิด": a["ทิศที่ปิด"], "คำใบ้": a["คำใบ้"], "จำนวนกิ่ง": len(a["กิ่ง"]),
           **({"ข้อที่ตรวจไม่ผ่าน": miss} if miss else {})}
    hint_text = {h["รหัส"]: h["ข้อความ"] for h in hints}
    md = [f"# กิ่งทั้งหมด — {code}", "", f"ผู้อ่าน: {reader} · {len(a['กิ่ง'])} กิ่ง · ทิศที่เปิด {len(opened)} จาก 9", "",
          "## กิ่ง (คำถามที่คนอ่านยังค้าง)", "", "| กิ่ง | คำถาม | ทิศ | ความต้องการแฝง | ฐาน | ชี้จากลำต้น |", "|---|---|---|---|---|---|",
          *[f"| {b['รหัส']} | {cell(b['คำถาม'])} | {b['ทิศ']} | {cell(b['ความต้องการแฝง'])} | {b['ฐาน']} | {b['ที่']} \"{cell(b['คำจากลำต้น'])}\" |"
            for b in a["กิ่ง"]], "", "## ทิศที่ไม่เปิด", "", *[f"- {d['ทิศ']}: {cell(d['เหตุผล'])}" for d in a["ทิศที่ปิด"]], "",
          "## คำใบ้จากใบงาน", "", *[f"- {h['รหัส']} {cell(hint_text.get(h['รหัส']))} → "
                                     + (", ".join(h["กิ่ง"]) if h["กิ่ง"] else f"ไม่แตก: {cell(h['เหตุผลที่ไม่แตก'])}") for h in a["คำใบ้"]],
          *([] if hints else ["- ใบงานไม่มีคำใบ้"]), "",
          *(["## ข้อที่ตรวจไม่ผ่านหลังตอบสองครั้ง", "", *[f"- {cell(x)}" for x in miss], ""] if miss else [])]
    done(ALL_F, doc, ALL_MD, "\n".join(md), "ส่งตัดแต่งกิ่ง")

all_p = find(ALL_F)
if not all_p:
    stop(f"ข่าว {code}: ยังไม่ผ่าน 5.1 แตกกิ่ง (ไม่มี {ALL_F})")
sprout = json_of(all_p, ALL_F)
branches = {b["รหัส"]: b for b in sprout.get("กิ่ง") or []}

# ==== เคยทำข่าวแล้ว (18 ธ.ค. 2569 · คุณTop "ถ้าซ้ำก็ไม่ต้องเสียโทเคนไปแตกกิ่ง") =========================================
# 5.2 เห็นข่าวที่ทีมทำไปแล้ว (Note ที่ 5.3ฉ จดตอนส่งกิ่งไปเขียน) เฉพาะที่ตัวอักษรคล้ายกิ่งของข่าวนี้ · AI บอกรหัส W
# ในช่อง ทำข่าวแล้วใน · โปรแกรมตัดกิ่งนั้นเอง ก่อนส่งไปขุด (กิ่งรอบหลัง 5.3ฉ เช็กอยู่แล้ว)
DONE_NOTE, DONE_DAYS, DONE_FROM, DONE_EACH, DONE_SHOW = "ข่าวกิ่งที่ทำแล้ว v2", 7, 0.5, 3, 20
DONE_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \[([^\]]+)\] (.*)$")


def pairs(s: str) -> set:
    """คู่ตัวอักษรติดกัน (แบบเดียวกับเกต 🛢 memory.likeness: ภาษาไทยไม่มีช่องว่างระหว่างคำ)"""
    s = "".join(str(s or "").lower().split())
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


def alike(ga: set, b: str) -> float:
    gb = pairs(b)
    return 2 * len(ga & gb) / (len(ga) + len(gb)) if ga and gb else 0.0


done_shown = {}  # {"W1": (เวลา, รหัสข่าว, คำถาม)}
if role == "prune":
    try:
        _notes = json.loads((job / "ports.json").read_text(encoding="utf-8-sig")).get("notes") or {}
    except (OSError, ValueError):
        _notes = {}
    if not (_notes.get(DONE_NOTE) or {}).get("file"):
        stop(f"กล่อง 5.2 ยังไม่ได้ติด Note \"{DONE_NOTE}\" (แบบให้โปรแกรมอ่าน) · ไม่มี Note นี้ก็เช็กข่าวที่เคยทำไม่ได้")
    _now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).replace(tzinfo=None)
    _past = []
    _book = [_notes[_n]["file"] for _n in (DONE_NOTE, *(f"{DONE_NOTE} · {_i}" for _i in (2, 3, 4))) if (_notes.get(_n) or {}).get("file")]  # ทุกแผ่นที่ 4.8 จด
    for _ln in "\n".join((job / _f).read_text(encoding="utf-8-sig").replace("\r\n", "\n") for _f in _book).splitlines():
        _m = DONE_LINE.match(_ln)
        if _m and _m[2].split("-")[0] != code and \
                _now - datetime.datetime.strptime(_m[1], "%Y-%m-%d %H:%M") <= datetime.timedelta(days=DONE_DAYS):
            _past.append((_m[1], _m[2], one_line(_m[3].split(" :: ")[0])))
    _pick = []
    for _b in branches.values():
        _ga = pairs(_b.get("คำถาม"))
        _best = sorted(((alike(_ga, t), i) for i, (_, _, t) in enumerate(_past)), reverse=True)[:DONE_EACH]
        _pick += [i for s, i in _best if s >= DONE_FROM]
    done_shown = {f"W{n}": _past[i] for n, i in enumerate(list(dict.fromkeys(_pick))[:DONE_SHOW], 1)}


# ============================================================ 5.2 ตัดแต่งกิ่ง
def prune_misses(a) -> list:
    out = []
    routed = [r["กิ่ง"] for r in a["ทาง"]]
    if sorted(routed) != sorted(branches):
        out.append(f"ทาง ต้องมีทุกกิ่งของ 5.1 กิ่งละครั้ง (5.1 มี {', '.join(branches) or 'ไม่มี'} · ได้ {', '.join(routed) or 'ไม่มี'})")
    route = {r["กิ่ง"]: r for r in a["ทาง"]}
    for r in a["ทาง"]:
        k = r["กิ่ง"]
        if r["ทาง"] == "ใช้ข้อมูลที่มี" and (not r["ใช้ข้อมูล"] or any(x not in para_text for x in r["ใช้ข้อมูล"])):
            out.append(f"{k}: ใช้ข้อมูลที่มี ต้องบอกรหัสย่อหน้าที่ตอบ (T… N… J… ที่มีในลำต้น)")
        if r["ทาง"] == "ตัด" and r["เหตุตัด"] not in CUTS:
            out.append(f"{k}: ตัด ต้องมี เหตุตัด จากรายการ")
        if r["ทาง"] != "ตัด" and r["เหตุตัด"]:
            out.append(f"{k}: ไม่ได้ตัด แต่มี เหตุตัด ให้ใส่ \"\"")
        if r["ทาง"] == "รอวันข้อมูลออก" and not (one_line(r["รออะไร"]) and one_line(r["รู้ได้เมื่อ"])):
            out.append(f"{k}: รอวันข้อมูลออก ต้องบอก รออะไร และ รู้ได้เมื่อ")
        if len(one_line(r["เหตุผล"])) < 4:
            out.append(f"{k}: ต้องมีเหตุผล")
    alive = {k for k, r in route.items() if r["ทาง"] != "ตัด"}
    if sorted(a["ลำดับ"]) != sorted(alive) or len(set(a["ลำดับ"])) != len(a["ลำดับ"]):
        out.append("ลำดับ ต้องมีทุกกิ่งที่ไม่ได้ตัด กิ่งละครั้ง เรียงจากที่ช่วยคนอ่านมากที่สุด")
    rank = {k: i for i, k in enumerate(a["ลำดับ"])}
    docs_ = [k for k in a["ลำดับ"] if route.get(k, {}).get("ทาง") == "ค้นเอกสาร"]
    spare = [k for k in a["ลำดับ"] if route.get(k, {}).get("ทาง") == "สำรอง"]
    if docs_ and spare and max(rank[k] for k in docs_) > min(rank[k] for k in spare):
        out.append("กิ่งที่ค้นเอกสารทุกกิ่งต้องอยู่อันดับสูงกว่ากิ่งสำรองทุกกิ่ง (เรียงแล้วเลือกจากอันดับต้น)")
    prices = [k for k, r in route.items() if r["ทาง"] == "วัดราคา"]
    if len(docs_) > MAX_DOC or len(prices) > MAX_PRICE:
        out.append(f"เกินงบ: ค้นเอกสาร {len(docs_)} กิ่ง (ได้ไม่เกิน {MAX_DOC}) · วัดราคา {len(prices)} กิ่ง (ได้ไม่เกิน {MAX_PRICE})")
    tk = [t["กิ่ง"] for t in a["ใบค้น"]]
    if sorted(tk) != sorted(k for k, r in route.items() if r["ทาง"] == "ค้นเอกสาร"):
        out.append("ใบค้น ต้องมีใบเดียวพอดีต่อกิ่งที่ค้นเอกสาร และไม่มีใบของกิ่งอื่น")
    for t in a["ใบค้น"]:
        if not all(one_line(t[x]) for x in ("หาอะไร", "คำค้น", "ตอบแล้วเมื่อ")):
            out.append(f"ใบค้น {t['กิ่ง']}: ต้องมี หาอะไร คำค้น และ ตอบแล้วเมื่อ")
    pk = [t["กิ่ง"] for t in a["ใบราคา"]]
    if sorted(pk) != sorted(prices):
        out.append("ใบราคา ต้องมีใบเดียวพอดีต่อกิ่งที่วัดราคา และไม่มีใบของกิ่งอื่น")
    for t in a["ใบราคา"]:
        if not one_line(t["คำถามราคา"]):
            out.append(f"ใบราคา {t['กิ่ง']}: ต้องมี คำถามราคา")
    short = a["เหตุผลข่าวสั้น"]
    if not docs_ and not (one_line(short["ลำต้นครบในตัว"]) and one_line(short["ที่เหลือเป็นรายละเอียด"])):
        out.append("ไม่ค้นเอกสารเลย = ข่าวสั้น ต้องเขียน เหตุผลข่าวสั้น ทั้งสองข้อ (ลำต้นครบในตัวตรงไหน · ทำไมกิ่งที่เหลือเป็นแค่รายละเอียด)")
    if docs_ and (one_line(short["ลำต้นครบในตัว"]) or one_line(short["ที่เหลือเป็นรายละเอียด"])):
        out.append("มีกิ่งค้นเอกสาร ต้องให้ เหตุผลข่าวสั้น เป็น \"\" ทั้งสองช่อง")
    if a["ชนิดข่าว"] != ("มีกิ่ง" if docs_ or prices else "ข่าวสั้น"):
        out.append("ชนิดข่าว ต้องเป็น มีกิ่ง เมื่อมีกิ่งค้นเอกสารหรือวัดราคา และ ข่าวสั้น เมื่อไม่มีเลย")
    return out


def made_safe(a) -> dict:
    """คำตอบครั้งที่สองที่ยังผิด: ใช้ทางที่ทำน้อยกว่า (กิ่งที่ขาดทาง เกินงบ หรือไม่มีใบ = สำรอง) ไม่เคยเพิ่มการค้น"""
    route = {}
    for r in a["ทาง"]:
        if r["กิ่ง"] in branches and r["กิ่ง"] not in route:
            route[r["กิ่ง"]] = dict(r)
    for k in branches:
        route.setdefault(k, {"กิ่ง": k, "ทาง": "สำรอง", "เหตุผล": "5.2 ไม่ได้จัดทางให้กิ่งนี้ (ระบบใส่สำรอง)", "ใช้ข้อมูล": [],
                             "เหตุตัด": "", "รออะไร": "", "รู้ได้เมื่อ": ""})
    order = [k for k in dict.fromkeys(a["ลำดับ"]) if k in route and route[k]["ทาง"] != "ตัด"]
    order += [k for k in branches if k not in order and route[k]["ทาง"] != "ตัด"]
    tickets = {t["กิ่ง"]: t for t in a["ใบค้น"] if all(one_line(t[x]) for x in ("หาอะไร", "คำค้น", "ตอบแล้วเมื่อ"))}
    pricing = {t["กิ่ง"]: t for t in a["ใบราคา"] if one_line(t["คำถามราคา"])}
    n_doc = n_price = 0
    for k in order:
        r = route[k]
        if r["ทาง"] == "ค้นเอกสาร":
            if k in tickets and n_doc < MAX_DOC:
                n_doc += 1
            else:
                r.update(ทาง="สำรอง", เหตุผล=r["เหตุผล"] + " (ระบบย้ายเป็นสำรอง: ไม่มีใบค้นที่ใช้ได้ หรือเกินงบ)")
        elif r["ทาง"] == "วัดราคา":
            if k in pricing and n_price < MAX_PRICE:
                n_price += 1
            else:
                r.update(ทาง="สำรอง", เหตุผล=r["เหตุผล"] + " (ระบบย้ายเป็นสำรอง: ไม่มีใบราคาที่ใช้ได้ หรือเกินงบ)")
        elif r["ทาง"] == "ใช้ข้อมูลที่มี" and not [x for x in r["ใช้ข้อมูล"] if x in para_text]:
            r.update(ทาง="สำรอง", เหตุผล=r["เหตุผล"] + " (ระบบย้ายเป็นสำรอง: ไม่ได้บอกย่อหน้าที่ตอบ)")
    docs_ = [k for k in order if route[k]["ทาง"] == "ค้นเอกสาร"]
    short = dict(a["เหตุผลข่าวสั้น"])
    if not docs_:
        short = {"ลำต้นครบในตัว": one_line(short.get("ลำต้นครบในตัว")) or "ระบบตัดสิน: ไม่มีกิ่งค้นเอกสารที่ใช้ได้หลังตรวจ",
                 "ที่เหลือเป็นรายละเอียด": one_line(short.get("ที่เหลือเป็นรายละเอียด")) or "ระบบตัดสิน: ไม่มีกิ่งค้นเอกสารที่ใช้ได้หลังตรวจ"}
    else:
        short = {"ลำต้นครบในตัว": "", "ที่เหลือเป็นรายละเอียด": ""}
    prices = [k for k in order if route[k]["ทาง"] == "วัดราคา"]
    return {**a, "ทาง": [route[k] for k in branches], "ลำดับ": order, "ใบค้น": [tickets[k] for k in docs_],
            "ใบราคา": [pricing[k] for k in prices], "เหตุผลข่าวสั้น": short,
            "ชนิดข่าว": "มีกิ่ง" if docs_ or prices else "ข่าวสั้น"}


if TRUNK_ONLY and role == "prune" and stage == "before":  # เจาะลำต้นอย่างเดียว (17 ธ.ค. 2569): ข่าวสั้น ไม่ค้นเอกสาร ไม่วัดราคา
    short = {"ลำต้นครบในตัว": TRUNK_WHY, "ที่เหลือเป็นรายละเอียด": "ไม่แตกกิ่งตามคำสั่งหัวหน้า · ลำต้นค้นเอกสารต้นตอและผ่านการตรวจหลักฐานตามปกติ"}
    done_now(PICK_F, {"ข่าว": code, "ชนิดข่าว": "ข่าวสั้น", "ลำดับ": [], "กิ่ง": [], "ทางค้นเอกสาร": "ข้าม", "ทางวัดราคา": "ข้าม",
                      "เหตุผลข่าวสั้น": short, "ตกหล่น": [], "เจาะลำต้น": True},
             PICK_MD, "\n".join([f"# ตัดแต่งกิ่ง — {code}", "", "ชนิดข่าว: ข่าวสั้น · ค้นเอกสาร 0 กิ่ง · วัดราคา 0 กิ่ง · เจาะแค่ลำต้น", "",
                                 "## ทำไมไม่ค้นเอกสาร", "", f"- ลำต้นครบในตัว: {short['ลำต้นครบในตัว']}",
                                 f"- ที่เหลือเป็นรายละเอียด: {short['ที่เหลือเป็นรายละเอียด']}", ""]),
             "ส่งค้นกิ่ง")

if role == "prune":
    if stage == "before":
        answer({"attach": [], "prompt": "## แฟ้มของงานนี้\n" + json.dumps(
            {**wide_in, "กิ่งจาก51": {k: sprout.get(k) for k in ("กิ่ง", "ทิศที่เปิด", "ทิศที่ปิด", "คำใบ้")},
             "ข่าวที่เว็บเราทำไปแล้ว": [{"รหัส": w, "ข่าว": q, "ส่งเมื่อ": at[:10]} for w, (at, _, q) in done_shown.items()]}, ensure_ascii=False)})
        sys.exit(0)
    a = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
    if fixed := tidy_prune(a):
        print("ซ่อมรูปแบบ:", " · ".join(fixed))
    miss = prune_misses(a)
    miss += [f"{r['กิ่ง']}: ทำข่าวแล้วใน ต้องเป็นรหัส W ในรายการ ข่าวที่เว็บเราทำไปแล้ว หรือ \"\""
             for r in a["ทาง"] if str(r.get("ทำข่าวแล้วใน") or "").strip() not in ("", *done_shown)]
    if miss and not last:
        stop("คำตอบไม่ผ่านการตรวจ: " + " · ".join(miss[:12]), retry=True)
    if miss:
        a = made_safe(a)
    # เคยทำข่าวแล้ว: AI บอกรหัส W ที่อยู่ในรายการ → โปรแกรมตัดกิ่ง เอาใบค้น ใบราคา และลำดับของกิ่งนั้นออก
    done_cut = {r["กิ่ง"]: w for r in a["ทาง"] if (w := str(r.get("ทำข่าวแล้วใน") or "").strip()) in done_shown and r["ทาง"] != "ตัด"}
    for r in a["ทาง"]:
        if r["กิ่ง"] in done_cut:
            _at, _ref, _q = done_shown[done_cut[r["กิ่ง"]]]
            r.update(ทาง="ตัด", เหตุตัด="เคยทำข่าวแล้ว", เหตุผล=f"เคยทำข่าวแล้ว ({_ref} · {_at[:10]}): {_q[:200]} · {r['เหตุผล']}")
    if done_cut:
        a["ใบค้น"] = [t for t in a["ใบค้น"] if t["กิ่ง"] not in done_cut]
        a["ใบราคา"] = [t for t in a["ใบราคา"] if t["กิ่ง"] not in done_cut]
        a["ลำดับ"] = [k for k in a["ลำดับ"] if k not in done_cut]
        if not a["ใบค้น"] and not a["ใบราคา"]:
            a["ชนิดข่าว"] = "ข่าวสั้น"
            if not one_line((a.get("เหตุผลข่าวสั้น") or {}).get("ลำต้นครบในตัว")):
                a["เหตุผลข่าวสั้น"] = {"ลำต้นครบในตัว": "ระบบตัดสิน: กิ่งที่จะค้นหรือวัดราคา ทีมเคยทำข่าวแล้วทุกกิ่ง",
                                     "ที่เหลือเป็นรายละเอียด": "ระบบตัดสิน: ไม่มีกิ่งใหม่ให้ค้น"}
        print(f"ข่าว {code}: ตัดกิ่งที่เคยทำข่าวแล้ว " + " · ".join(f"{k}={done_shown[w][1]}" for k, w in done_cut.items()))
    route = {r["กิ่ง"]: r for r in a["ทาง"]}
    tickets, pricing = {t["กิ่ง"]: t for t in a["ใบค้น"]}, {t["กิ่ง"]: t for t in a["ใบราคา"]}
    rows = []
    for k, b in branches.items():
        r = route[k]
        rows.append({"รหัส": k, "คำถาม": b.get("คำถาม"), "ทิศ": b.get("ทิศ"), "ความต้องการแฝง": b.get("ความต้องการแฝง"),
                     "ฐาน": b.get("ฐาน"), "ทาง": r["ทาง"], "เหตุผล": r["เหตุผล"],
                     "อันดับ": (a["ลำดับ"].index(k) + 1) if k in a["ลำดับ"] else None,
                     **({"ใช้ข้อมูล": r["ใช้ข้อมูล"]} if r["ทาง"] == "ใช้ข้อมูลที่มี" else {}),
                     **({"เหตุตัด": r["เหตุตัด"]} if r["ทาง"] == "ตัด" else {}),
                     **({"รออะไร": r["รออะไร"], "รู้ได้เมื่อ": r["รู้ได้เมื่อ"]} if r["ทาง"] == "รอวันข้อมูลออก" else {}),
                     **({"ใบค้น": {x: v for x, v in tickets[k].items() if x != "กิ่ง"}} if k in tickets else {}),
                     **({"ใบราคา": {x: v for x, v in pricing[k].items() if x != "กิ่ง"}} if k in pricing else {})})
    doc = {"ข่าว": code, "ชนิดข่าว": a["ชนิดข่าว"], "ลำดับ": a["ลำดับ"], "กิ่ง": rows,
           "ทางค้นเอกสาร": "ค้น" if tickets else "ข้าม", "ทางวัดราคา": "วัด" if pricing else "ข้าม",
           "เหตุผลข่าวสั้น": a["เหตุผลข่าวสั้น"], "ตกหล่น": a["ตกหล่น"], **({"ข้อที่ตรวจไม่ผ่าน": miss} if miss else {}),
           **({"ตัดเพราะเคยทำข่าวแล้ว": {k: done_shown[w][1] for k, w in done_cut.items()}} if done_cut else {})}
    md = [f"# ตัดแต่งกิ่ง — {code}", "", f"ชนิดข่าว: {a['ชนิดข่าว']} · ค้นเอกสาร {len(tickets)} กิ่ง · วัดราคา {len(pricing)} กิ่ง", "",
          "| อันดับ | กิ่ง | คำถาม | ทาง | เหตุผล |", "|---|---|---|---|---|",
          *[f"| {x['อันดับ'] or '-'} | {x['รหัส']} | {cell(x['คำถาม'])} | {x['ทาง']}{(' · ' + x['เหตุตัด']) if x.get('เหตุตัด') else ''} | {cell(x['เหตุผล'])} |"
            for x in sorted(rows, key=lambda x: (x["อันดับ"] is None, x["อันดับ"] or 0))], ""]
    for k, t in tickets.items():
        md += [f"## ใบค้น {k}", "", f"- หาอะไร: {cell(t['หาอะไร'])}", f"- คำค้น: {cell(t['คำค้น'])} · สำรอง: {cell(t['คำค้นสำรอง'])}",
               f"- ตอบแล้วเมื่อ: {cell(t['ตอบแล้วเมื่อ'])}", f"- ต้นทางแบบไหน: {cell(t['ต้นทางแบบไหน'])}", ""]
    for k, t in pricing.items():
        md += [f"## ใบราคา {k}", "", f"- คำถามราคา: {cell(t['คำถามราคา'])}", f"- ทำไมต้องวัด: {cell(t['ทำไมต้องวัด'])}", ""]
    if not tickets:
        md += ["## ทำไมไม่ค้นเอกสาร", "", f"- ลำต้นครบในตัว: {cell(a['เหตุผลข่าวสั้น']['ลำต้นครบในตัว'])}",
               f"- ที่เหลือเป็นรายละเอียด: {cell(a['เหตุผลข่าวสั้น']['ที่เหลือเป็นรายละเอียด'])}", ""]
    if miss:
        md += ["## ข้อที่ตรวจไม่ผ่านหลังตอบสองครั้ง (ระบบปรับเป็นทางที่ทำน้อยกว่าแล้ว)", "", *[f"- {cell(x)}" for x in miss], ""]
    done(PICK_F, doc, PICK_MD, "\n".join(md), "ส่งค้นกิ่ง")

# ============================================================ 5.4 เลือกหุ้นก่อนดูราคา (ลอกโต๊ะตลาด 4.1 ของต้นไม้)
pick_p = find(PICK_F)
if not pick_p:
    stop(f"ข่าว {code}: ยังไม่ผ่าน 5.2 ตัดแต่งกิ่ง (ไม่มี {PICK_F})")
picked = json_of(pick_p, PICK_F)
price_rows = [x for x in picked.get("กิ่ง") or [] if x.get("ทาง") == "วัดราคา" and x.get("ใบราคา")]
if stage == "before" and not price_rows:
    answer({"attach": [], "prompt": "## ไม่มีกิ่งราคา\nบก.กิ่งไม่ได้เลือกกิ่งวัดราคาสำหรับข่าวนี้ ให้ตอบ measure เป็น false universe เป็น [] "
                                   "และช่องข้อความอื่นเป็น \"\" กติกาจะส่งชิ้นงานผ่านไปเอง"})
    sys.exit(0)
if stage == "after" and not price_rows:
    print(f"ข่าว {code}: ไม่มีกิ่งราคา ส่งผ่าน")
    answer({"port": "ล็อกรายชื่อ", "files": keep_all([])})
    sys.exit(0)
# ต้นฉบับ D1… ที่โต๊ะตลาดอ่าน: ข่าวต้นทาง · เอกสารของลำต้น · เอกสารของกิ่ง (ถ้า 5.3 ดึงมา) · ตัดตามงบเดียวกับแก่นข่าว
branch = None
if find(BRANCH_F):
    branch = json_of(find(BRANCH_F), BRANCH_F)
    if check_facts(branch, "ข้อเท็จจริงกิ่ง", r"B\d+-\d+"):
        branch = None
docs = documents([("ลำต้น", trunk["แหล่ง"])] + ([("กิ่ง", branch["แหล่ง"])] if branch else []))
day = news_day()
sources, where = {}, {}
sources["D1"] = {"title": news_title, "issuer": "ข่าวต้นทาง (รายงานข่าว)", "published_at": day.isoformat() if day else None,
                 "excerpt": "\n\n".join(x["ข้อความ"] for x in news[1:])}
where["D1"] = {"ไฟล์": rel[raw_p], "แหล่ง": NEWS}
left = DOCS_MAX
for key, d in docs.items():
    if not d["ข้อความ"]:
        continue
    k = f"D{len(sources) + 1}"
    take = d["ข้อความ"][:min(DOC_MAX, max(0, left))]
    left -= len(take)
    pub = d["วันที่เผยแพร่"]
    sources[k] = {"title": d["ชื่อเอกสาร"], "issuer": d["ผู้ออกเอกสาร"],
                  "published_at": pub if re.fullmatch(r"\d{4}-\d{2}-\d{2}([T ].*)?", pub) else None,
                  **({"date_precision": "ไม่ครบวัน"} if pub and not re.fullmatch(r"\d{4}-\d{2}-\d{2}([T ].*)?", pub) else {}),
                  "text": take}
    where[k] = {"ไฟล์": d["ไฟล์"], "แหล่ง": d["แหล่ง"], "ชุด": key.split(":")[0]}
ticket = {**price_rows[0]["ใบราคา"], "กิ่ง": price_rows[0]["รหัส"], "คำถามของคนอ่าน": price_rows[0]["คำถาม"]}
now = datetime.datetime.now(timezone.utc)
if stage == "before":
    answer({"attach": [], "prompt": "## แฟ้มของงานนี้\n" + json.dumps(
        {"ใบราคา": ticket, "ต้นฉบับ": sources, "ตัดข้อมูล": now.isoformat()}, ensure_ascii=False)})
    sys.exit(0)

# ---- ตรวจใบล็อก: ลอกจาก price_lock.py ของต้นไม้ (รอบ 4 และ 6 ของการทดสอบบันไดคิด) ทุกตัวอักษรของหลักตรวจ
normal = lambda v: " ".join(str(v).casefold().split())  # noqa: E731
DAY_KINDS = ("daily_close", "daily_yield")
MONTHS = {m: i for i, names in enumerate((
    ("january", "jan"), ("february", "feb"), ("march", "mar"), ("april", "apr"), ("may",), ("june", "jun"),
    ("july", "jul"), ("august", "aug"), ("september", "sep", "sept"), ("october", "oct"), ("november", "nov"),
    ("december", "dec")), 1) for m in names}
THAI_M = {m: i for i, names in enumerate((
    ("มกราคม", "ม.ค."), ("กุมภาพันธ์", "ก.พ."), ("มีนาคม", "มี.ค."), ("เมษายน", "เม.ย."), ("พฤษภาคม", "พ.ค."),
    ("มิถุนายน", "มิ.ย."), ("กรกฎาคม", "ก.ค."), ("สิงหาคม", "ส.ค."), ("กันยายน", "ก.ย."), ("ตุลาคม", "ต.ค."),
    ("พฤศจิกายน", "พ.ย."), ("ธันวาคม", "ธ.ค.")), 1) for m in names}


def says_day(text, d):
    t = normal(text)
    if d.isoformat() in t:
        return True
    for m, n in MONTHS.items():
        if n == d.month and re.search(rf"\b{m}\.?\s+0?{d.day}\b|\b0?{d.day}(st|nd|rd|th)?\s+(of\s+)?{m}\b", t):
            return True
    return any(n == d.month and re.search(rf"(?<!\d)0?{d.day}\s*{re.escape(m)}", t) for m, n in THAI_M.items())


def day_only(s):
    v = str(s.get("published_at") or "")
    if s.get("date_precision") or not re.fullmatch(r"\d{4}-\d{2}-\d{2}([T ].*)?", v):
        return None
    return date.fromisoformat(v[:10])


def event_gaps(a):
    try:
        event = date.fromisoformat(a["event_date"])
    except ValueError:
        return None, [f"event_date ต้องเป็น YYYY-MM-DD ได้ {a['event_date']!r}"]
    k, line = a["date_source"].strip(), a["date_quote"].strip()
    if k not in sources:
        return event, [f"date_source ต้องเป็นรหัสต้นฉบับรหัสเดียวที่บอกวันเกิดเหตุ ({', '.join(sources)}) ได้ {k!r}"]
    pub = day_only(sources[k])
    if not line:
        if pub is None:
            return event, [f"ต้นฉบับ {k} ไม่มีวันเผยแพร่ที่ครบวัน ใช้วันเผยแพร่เป็นวันเกิดเหตุไม่ได้ ให้ยก date_quote ท่อนที่บอกวันเกิดเหตุ"]
        if pub != event:
            return event, [f"event_date {event} ไม่ตรงกับวันเผยแพร่ของ {k} ({pub}) ถ้าวันเกิดเหตุมาจากเนื้อความ ให้ยก date_quote ท่อนที่บอกวันนั้น"]
        return event, []
    if len(normal(line)) < 8 or not any(normal(line) in normal(v) for v in sources[k].values()):
        return event, [f"หา date_quote ในต้นฉบับ {k} ไม่ได้ (คัดตรงตัวท่อนเดียว ไม่ใส่เครื่องหมายคำพูดครอบ)"]
    if not says_day(line, event):
        return event, [f"date_quote ไม่ได้บอกวันที่ {event} (ต้องมีวันกับเดือน เช่น October 8 หรือ 8 ต.ค.)"]
    if pub and event > pub:
        return event, [f"วันเกิดเหตุ {event} อยู่หลังวันเผยแพร่ของ {k} ({pub})"]
    return event, []


def zone_of(w):
    try:
        return ZoneInfo(str(w["zone"]).strip())
    except (ZoneInfoNotFoundError, ValueError):
        return None


def locked_window(u, event):
    w = dict(u["window"])
    sym = u["symbol"]
    unit = str(w["unit"]).strip()
    gaps = []
    if (u["feed"] == "chart" and not re.fullmatch(r"[A-Z]{3}", unit)) or (u["feed"] == "fred_yield" and unit != "PERCENT"):
        gaps.append(f"unit ของ {sym} ต้องเป็นสกุลเงินของใบเสนอราคา 3 ตัวอักษร เช่น USD CAD EUR (yield ใช้ PERCENT) ได้ {unit!r}")
    if not all(str(w[k]).strip() for k in ("zone", "unit", "basis")):
        gaps.append(f"window ของ {sym} ต้องมี zone unit และ basis")
    zone = zone_of(w)
    if zone is None:
        return w, gaps + [f"zone ของ {sym} ต้องเป็นชื่อเขตเวลา IANA ของตลาด เช่น America/New_York Asia/Bangkok ได้ {w['zone']!r} "
                          "(ถ้าชื่อถูกแล้ว เครื่องรับงานนี้อาจไม่มีแพ็กเกจ tzdata)"]
    dk = w["kind"] in DAY_KINDS
    ats = []
    for k in ("before_at", "after_at"):
        v = str(w[k]).strip()
        try:
            if dk and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                at = datetime.datetime.combine(date.fromisoformat(v), time(23, 59, 59), zone)
            else:
                at = datetime.datetime.fromisoformat(v.replace("Z", "+00:00"))
                if at.tzinfo is None or (w["kind"] == "minute_close" and (at.second or at.microsecond)):
                    raise ValueError
                if dk:
                    at = datetime.datetime.combine(at.astimezone(zone).date(), time(23, 59, 59), zone)
            w[k] = at.isoformat()
            ats.append(at)
        except (ValueError, TypeError):
            gaps.append(f"{k} ของ {sym} ใช้ไม่ได้ {v!r} (ราคาปิดรายวันใส่วันซื้อขาย YYYY-MM-DD · ราคารายนาทีใส่เวลา ISO 8601 มี UTC offset)")
    if len(ats) == 2:
        days = [x.astimezone(zone).date() for x in ats]
        if not ats[0] < ats[1] or (dk and days[0] == days[1]):
            gaps.append(f"วันเวลาก่อนกับหลังของ {sym} ต้องเรียงกัน (ราคาปิดรายวันต้องเป็นคนละวัน)")
        elif event and (not days[0] < event < days[1] if dk else w["kind"] == "minute_close" and not days[0] <= event <= days[1]):
            gaps.append(f"ช่วง {days[0]} → {days[1]} ไม่ครอบวันเกิดเหตุ {event}")
    return w, gaps


def pair_of(t, c):
    return (t["window"]["kind"] == c["window"]["kind"] and str(t["window"]["unit"]).strip() == str(c["window"]["unit"]).strip()
            and all(datetime.datetime.fromisoformat(t["window"][k].replace("Z", "+00:00")) ==
                    datetime.datetime.fromisoformat(c["window"][k].replace("Z", "+00:00")) for k in ("before_at", "after_at")))


a = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
src = sources.get(a["source"], {})
quote = normal(a["quote"])
whole, gaps = [], []
if a["measure"]:
    if a["source"] not in sources:
        whole.append(f"source ต้องเป็นรหัสต้นฉบับรหัสเดียว ({', '.join(sources)}) ได้ {a['source']!r}")
    elif len(quote) < 8 or not any(quote in normal(v) for v in src.values()):
        whole.append(f"หาเนื้อความที่ใช้อ้างเหตุในต้นฉบับ {a['source']} ไม่ได้ (quote คัดตรงตัวท่อนเดียว ไม่ใส่เครื่องหมายคำพูดครอบ)")
    event, why = event_gaps(a)
    whole += why
    event = None if why else event
    roles = [u["role"] for u in a["universe"]]
    keys = [(u["feed"], u["symbol"].upper().strip()) for u in a["universe"]]
    if set(roles) != {"target", "control"} or len(keys) != len(set(keys)):
        whole.append("รายชื่อซ้ำหรือขาดตัวศึกษาหรือตัวเปรียบเทียบ")
    outside = []
    for u in a["universe"]:
        u["window"], mine = locked_window(u, event)
        if mine:
            u["lock_gaps"] = mine
        gaps += [g for g in mine if "ไม่ครอบวันเกิดเหตุ" not in g]
        outside += [u["symbol"]] if any("ไม่ครอบวันเกิดเหตุ" in g for g in mine) else []
    if outside:
        gaps.insert(0, f"ช่วงของ {', '.join(outside)} ไม่ครอบวันเกิดเหตุ {event}: ใช้ราคาปิดของวันซื้อขายก่อนวันเกิดเหตุ "
                       "และของวันซื้อขายหลังวันเกิดเหตุ (ไม่รู้ชั่วโมงที่ประกาศ ข่าวที่ออกหลังตลาดปิดจะไม่อยู่ในราคาปิดของวันนั้น)")
    good = [u for u in a["universe"] if not u.get("lock_gaps")]
    for t in good:
        if t["role"] == "target" and not any(c["role"] == "control" and pair_of(t, c) for c in good):
            gaps.append(f"{t['symbol']} ({t['window']['unit']}) ไม่มีตัวเปรียบเทียบที่ชนิดราคา สกุลเงิน และวันเวลาตรงกัน "
                        "เพิ่มตัวเทียบของตลาดเดียวกัน เช่น ดัชนีหลักหรือกองทุนดัชนีของตลาดนั้น")
            t["unpaired"] = True
if (whole or gaps) and not last:
    stop("ใบล็อกยังใช้ไม่ได้: " + " · ".join((whole + gaps)[:6]), retry=True)
a["published_at"] = src.get("published_at")
a["window_rule"] = "exact-window/1"
a["lock_sha256"] = hashlib.sha256(json.dumps(a, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
a["locked_at"] = now.isoformat()
lock = {"ข่าว": code, "กิ่ง": ticket["กิ่ง"], "ใบราคา": ticket, "แผน": a, "ปัญหาทั้งใบ": whole, "ปัญหารายตัว": gaps,
        "เอกสาร": {k: where[k] for k in sources}}
print(f"ข่าว {code} → ล็อกราคา {len(a['universe'])} ตัว · วัด {a['measure']} · ปัญหาทั้งใบ {len(whole)} · รายตัว {len(gaps)}")
done(LOCK_F, lock, port="ล็อกรายชื่อ")
