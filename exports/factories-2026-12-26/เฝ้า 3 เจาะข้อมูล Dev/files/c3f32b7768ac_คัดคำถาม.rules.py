"""กติกาของกล่อง "คัดคำถาม" (วงวนเจาะกิ่ง แบบ 2 · 19 ธ.ค. 2569) · ประกอบจาก work/เฝ้า3_แก้ใหม่_19ธค/วง/สร้าง.py"""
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

# ==== ต้นไม้ (วงวนเจาะกิ่ง · แบบ 2 · 19 ธ.ค. 2569) · ส่วนนี้ใช้ร่วมกันสี่กล่อง 4.6 4.7 4.8 4.9 · แก้ที่ work/เฝ้า3_แก้ใหม่_19ธค/วง/ส่วน/ต้นไม้.py แล้วรัน สร้าง.py
# คุณTop 14–19 ธ.ค. 2569: เจาะ → หนา → แตกกิ่งในกิ่ง → ตัดกิ่งอ่อน วนจนแตกไม่ได้อีก · ลูกที่เป็นข่าวได้เองเป็นข่าวแยก ไม่รวมกับแม่ · ข้อเล็กที่งอกจากกิ่ง "เติมให้กิ่งแม่หนา"
# แถว ในสมุด = กิ่งที่เป็นข่าวได้เองเท่านั้น · คำถามเล็กมีช่อง เติมให้ = รหัสกิ่งเจ้าของ หรือ TRUNK (ข่าวลำต้น)
# ไม่มีเพดานชั้น รอบ หรือจำนวนกิ่ง · หยุดเมื่อไม่เหลือคำถามที่แข็งแรงและไม่มีกิ่งไหนพร้อมแตก
PER_ROUND = 2  # ขนาดงานของ 4.4 หนึ่งงาน ไม่ใช่เพดานของต้นไม้
FACTS_FULL = 44 * 1024  # ไฟล์ข้อเท็จจริงกิ่งห้ามเกิน 64 KB (สัญญาไฟล์ ข้อ 3) ชุดที่ส่งไปเขียนจึงไม่เกินนี้ ที่เหลือไปชุดถัดไป
TRUNK = "T"
SLOTS = ["เกิดอะไร", "ทำไม", "ฐานเทียบ", "ผลต่อใคร", "ต่อไป"]  # ห้าช่องของข่าวที่อ่านจบแล้วเข้าใจ
NEW, FILLED, SPLIT = "ใหม่", "เติมแล้ว", "แตกแล้ว"  # ขั้นของกิ่ง: ยังไม่ได้ดูว่าขาดช่องไหน → ดูแล้ว → แตกลูกแล้ว
PICK_F, ALL_F, FACT_F, MD_F = f"_กิ่งที่เลือก-{code}.json", f"_กิ่งทั้งหมด-{code}.json", f"_ข้อเท็จจริงกิ่ง-{code}.json", f"ผลกิ่ง-{code}.md"
BOOK_F = f"_ต้นไม้-{code}.เดิม"
MINE = {PICK_F, FACT_F, MD_F, BOOK_F}
num = lambda k: int(str(k)[1:].split("-")[0])  # noqa: E731
root = lambda k: TRUNK if re.fullmatch(r"T\d*", str(k or "")) else str(k or "").split("-")[0]  # noqa: E731  รหัสกิ่งของข้อ (T7 = ลำต้น)
card = json_of(find(f"_แก่นข่าว-{code}.json"), "ใบแก่นข่าว") if find(f"_แก่นข่าว-{code}.json") else {}
t_doc = trunk or {}
_ABSENT = re.compile(r"ไม่ได้ระบุ|ไม่ได้แจกแจง|ไม่ระบุ|ไม่พบ|ไม่ปรากฏ|ไม่ได้บอก|ไม่มีข้อมูล|ไม่แสดง|ยังไม่ทราบ")
_PRICE = re.compile(r"ราคาปิด|ราคาตลาดของ|ข้อมูลปิด")  # กิ่งสำรองที่ตอบด้วยราคาตลาด เป็นงานของ 4.11 4.12 ไม่ใช่ของคนค้นเอกสาร


def ticket(b: dict, t: dict, kind: str, parent: str, fill: str = "") -> dict:
    """คำถามหนึ่งข้อในรูปที่ 4.4 อ่าน (ทาง ค้นเอกสาร + ใบค้น) พร้อมที่มา · fill = เติมให้ใคร ("" = จะเป็นข่าวเอง)"""
    return {"รหัส": b["รหัส"], "คำถาม": one_line(b["คำถาม"]), "ทิศ": b.get("ทิศ", ""), "ความต้องการแฝง": one_line(b.get("ความต้องการแฝง")), "ฐาน": "อนุมาน",
            "ทาง": "ค้นเอกสาร", "เหตุผล": f"{kind}" + (f" ต่อจาก {parent}" if parent else ""), "ใบค้น": t, "ชนิด": kind, "แม่": parent, "เติมให้": fill}


def new_book() -> dict:
    """สมุดเล่มแรก: จาก 4.2 ตัวเต็ม · กิ่ง สำรอง เข้าคิว ไม่ทิ้ง"""
    full = json_of(find(PICK_F), PICK_F)
    born = {b["รหัส"]: b for b in (json_of(find(ALL_F), ALL_F).get("กิ่ง") if find(ALL_F) else []) or []}
    wait = []
    for b in sorted(full.get("กิ่ง") or [], key=lambda b: b.get("อันดับ") or 99):
        s = born.get(b["รหัส"]) or {}
        if b.get("ทาง") == "สำรอง" and one_line(s.get("คำค้น")) and not _PRICE.search(one_line(s.get("ต้นทางที่น่าจะตอบ"))):
            wait.append(ticket(b, {"หาอะไร": b["คำถาม"], "คำค้น": s["คำค้น"], "คำค้นสำรอง": "", "ตอบแล้วเมื่อ": s.get("ใช้ทำอะไร", ""),
                                   "ต้นทางแบบไหน": s.get("ต้นทางที่น่าจะตอบ", ""), "คนอ่านจะทำอะไรต่างไป": s.get("ใช้ทำอะไร", "")}, "สำรอง", "") | {"ชั้น": 1})
    return {"แบบ": 2, "ข่าว": code, "รอบ": 0, "เลือก": full, "แหล่ง": {}, "ข้อเท็จจริง": [], "แถว": [], "ดึงไม่ได้": [], "พักไว้": [], "คิว": wait, "กำลังเจาะ": [],
            "สถานะ": {}, "สาย": {}, "ตัดแล้ว": [], "ลำต้นเพิ่ม": [], "เคยถาม": [b["คำถาม"] for b in born.values()] or [b["คำถาม"] for b in full.get("กิ่ง") or []], "บันทึก": []}


def load_book() -> dict:
    """สมุดแบบเดิม (ก่อน 19 ธ.ค.) เปิดต่อได้: กิ่งที่มีอยู่นับว่าแตกแล้ว คำถามที่ค้างผ่านการคัดแบบใหม่อีกครั้ง"""
    p = find(BOOK_F)
    if not p:
        return new_book()
    book = json_of(p, BOOK_F)
    if book.get("แบบ") != 2:
        kids = {b["รหัส"]: root(b.get("แม่")) for b in [*book["เลือก"]["กิ่ง"], *book["คิว"], *book["กำลังเจาะ"], *({"รหัส": x["กิ่ง"], **x} for x in book.get("ตัดแล้ว") or [])]}
        deep = lambda k, n=1: deep(kids[k], n + 1) if kids.get(k) and n < 99 else n  # noqa: E731
        book.update({"แบบ": 2, "สาย": kids, "ลำต้นเพิ่ม": book.get("ลำต้นเพิ่ม") or [], "ตัดแล้ว": book.get("ตัดแล้ว") or [],
                     "สถานะ": {x["รหัส"]: {"ขั้น": SPLIT, "ช่อง": {}, "ชั้น": deep(x["รหัส"]), "เห็นแล้ว": [f["รหัส"] for f in book["ข้อเท็จจริง"] if f["กิ่ง"] == x["รหัส"]]} for x in book["แถว"]}})
        for b in book["คิว"]:
            b["ชั้น"] = deep(b["รหัส"])
            b.pop("ตรวจแล้ว", None)
    return book


def log(s: str) -> None:
    book["บันทึก"].append(f"รอบ {book['รอบ']} · {s}")


def top_no(book: dict) -> int:
    return max([num(b["รหัส"]) for b in (book["เลือก"].get("กิ่ง") or []) + book["คิว"] + book["กำลังเจาะ"]] + [num(f["รหัส"]) for f in book["ข้อเท็จจริง"]] + [book.get("เลขสูงสุด", 0)])


def add_fact(book: dict, branch: str, f: dict, **more) -> dict:
    n = max([int(x["รหัส"].split("-")[1]) for x in book["ข้อเท็จจริง"] if x["กิ่ง"] == branch] + [0]) + 1
    f = {**f, "รหัส": f"{branch}-{n}", "กิ่ง": branch, **more}
    book["ข้อเท็จจริง"].append(f)
    return f


def same_source(reg: dict, s: dict) -> str:
    """ใส่แหล่งลงทะเบียน (ของกิ่งในสมุด หรือของลำต้น) · หน้าเดียวกันใช้รหัสเดิม"""
    for sid, x in reg.items():
        if x.get("url") == s.get("url") and (x.get("ไฟล์ต้นฉบับ") or []) == (s.get("ไฟล์ต้นฉบับ") or []):
            return sid
    sid = f"S{max([int(k[1:]) for k in reg if re.fullmatch(r'S[0-9]+', k)] + [0]) + 1}"
    reg[sid] = s
    return sid


def fine(k: str) -> list:
    """ข้อที่ใช้ได้ของกิ่ง (คำยกตรง) ไม่นับข้อที่คัดลอกจากแม่มาให้บริบท"""
    return [f for f in book["ข้อเท็จจริง"] if f["กิ่ง"] == k and f.get("ตรวจคำยก") == "ตรง" and not f.get("คัดลอกจาก")]


def unsent() -> list:
    done = set(book.get("ส่งแล้ว") or [])
    return [x["รหัส"] for x in book["แถว"] if x["รหัส"] not in done]


def owners() -> list:
    """ข่าวที่ยังรับของเติมได้: กิ่งที่เป็นข่าวและยังไม่ได้ส่งไปเขียน + ลำต้น (ส่งไปกับชุดแรก หลังจากนั้นเติมไม่ได้)"""
    return ([] if book.get("ชุด") else [TRUNK]) + [k for k in unsent() if fine(k)]


def owner_for(k: str, want: str = "") -> str:
    """เจ้าของที่จะรับของเติมจากกิ่ง k: ที่ AI เลือก (ถ้าอยู่ในรายการ) → แม่ที่ใกล้สุดซึ่งยังรับได้ → ลำต้น → "" (ไม่มีใครรับแล้ว)"""
    can = [x for x in owners() if x != k]
    if want in can:
        return want
    at, seen = book["สาย"].get(k, ""), {k}
    while at and at not in can and at not in seen:
        seen.add(at)
        at = book["สาย"].get(at, "")
    return at if at in can else TRUNK if TRUNK in can else ""


def waiting(k: str) -> list:
    """งานที่ยังค้างและจะกลับมาหาเจ้าของ k: ของเติมของ k และคำถามที่งอกจาก k ซึ่งอาจกลายเป็นของเติม"""
    return [b for b in book["คิว"] + book["กำลังเจาะ"] if (b.get("เติมให้") or root(b.get("แม่")) or TRUNK) == k]


def unseen(k: str) -> list:
    """ข้อที่กิ่งนี้ได้มาหลังจากแตกลูกครั้งก่อน · ลำต้น = ข้อ T ที่เติมในวง (ชุดเดิมของลำต้น 4.1 ใช้แตกไปแล้ว)"""
    if k == TRUNK:
        old = set(book.get("ลำต้นเห็นแล้ว") or [])
        return [{**f, "กิ่ง": TRUNK} for f in t_doc.get("ข้อเท็จจริง") or [] if f["รหัส"] in book["ลำต้นเพิ่ม"] and f["รหัส"] not in old]
    old = set(book["สถานะ"][k].get("เห็นแล้ว") or [])
    return [f for f in fine(k) if f["รหัส"] not in old]


def to_fill() -> list:
    """กิ่งใหม่ที่ยังไม่ได้ดูว่าขาดช่องไหน"""
    return [k for k in unsent() if fine(k) and book["สถานะ"][k]["ขั้น"] == NEW]


def to_split() -> list:
    """กิ่งที่หนาแล้ว พร้อมแตกลูก: ดูช่องครบ ไม่มีงานค้างของตัวเอง และมีข้อที่ยังไม่เคยใช้แตก (ไม่แตกซ้ำจากความรู้ชุดเดิม)"""
    trunk_ready = [TRUNK] if not waiting(TRUNK) and unseen(TRUNK) else []  # ลำต้นที่หนาขึ้นจากของเติม แตกกิ่งชั้นแรกได้อีก
    return trunk_ready + [x["รหัส"] for x in book["แถว"] if fine(x["รหัส"]) and book["สถานะ"][x["รหัส"]]["ขั้น"] != NEW and not book["สถานะ"][x["รหัส"]].get("ขาดบริบท") and not waiting(x["รหัส"]) and unseen(x["รหัส"])]


def close_slot(b: dict, why: str) -> None:
    """ช่องที่ขาดของเจ้าของได้ผลแล้ว (พอ หรือค้นแล้วไม่พบ) จะได้ไม่ถามช่องเดิมด้วยถ้อยคำใหม่ไม่รู้จบ"""
    s = book["สถานะ"].get(b.get("เติมให้"))
    if s and b.get("ช่อง"):
        s["ช่อง"][b["ช่อง"]] = why


def take_in(to: str, facts: list, short: str = "", found: list = ()) -> list:
    """เติมข้อเข้าเจ้าของ: กิ่ง = ข้อของกิ่งนั้น · ลำต้น = ข้อ T ใหม่ในไฟล์ข้อเท็จจริงลำต้น (5.1 5.2 และเฝ้า 4 อ่านไฟล์นั้นอยู่แล้ว) · คืนรหัสใหม่"""
    got = []
    for f in facts:
        if to != TRUNK:
            got.append(add_fact(book, to, {k: v for k, v in f.items() if k not in ("รหัส", "กิ่ง", "รอบ", "คัดลอกจาก")}, รอบ=book["รอบ"], เติมจาก=f["รหัส"])["รหัส"])
            continue
        n = max([int(x["รหัส"][1:]) for x in t_doc["ข้อเท็จจริง"]] + [0]) + 1
        s = {k: v for k, v in (book["แหล่ง"].get(f["แหล่ง"]) or {}).items() if k != "กิ่ง"}
        t_doc["ข้อเท็จจริง"].append({"รหัส": f"T{n}", **{k: f.get(k, "") for k in ("หัวข้อ", "ข้อความ")}, "แหล่ง": same_source(t_doc["แหล่ง"], s) if s else "",
                                     "คำยก": f["คำยก"], "ตรวจคำยก": f["ตรวจคำยก"], "ชนิด": f.get("ชนิด") or "ข้อเท็จจริง"})
        book["ลำต้นเพิ่ม"].append(f"T{n}")
        got.append(f"T{n}")
    row = next((x for x in book["แถว"] if x["รหัส"] == to), None)
    if row and got:
        row["คำตอบสั้น"] = one_line(f"{row.get('คำตอบสั้น') or ''} {short}")
        row["คำค้นที่ใช้"] = [*(row.get("คำค้นที่ใช้") or []), *found]
    return got


def drop_branch(k: str, why: str) -> None:
    """เอากิ่งออกจากสมุด · กิ่งชั้นแรกคงอยู่ในใบที่เลือกเป็น ตัด (กล่องหลังใช้บอกเหตุ)"""
    b = next((x for x in book["เลือก"]["กิ่ง"] if x["รหัส"] == k), None)
    if b and b.get("แม่"):
        book["เลือก"]["กิ่ง"].remove(b)
    elif b:
        b.update({"ทาง": "ตัด", "เหตุผล": why})
        for x in ("ใบค้น", "ใช้ข้อมูล"):
            b.pop(x, None)
    book["แถว"] = [x for x in book["แถว"] if x["รหัส"] != k]
    book["ข้อเท็จจริง"] = [f for f in book["ข้อเท็จจริง"] if f["กิ่ง"] != k]
    book["พักไว้"] = [h for h in book["พักไว้"] if h["กิ่ง"] != k]
    book["สถานะ"].pop(k, None)
    book["เลขสูงสุด"] = max(book.get("เลขสูงสุด", 0), num(k))


def fold_thin() -> None:
    """ก่อนส่ง: กิ่งที่มีเรื่องของตัวเองแต่อ่านเดี่ยวแล้วยังไม่รู้เรื่อง เติมจนหมดทางแล้วก็ยังขาด → ข้อของมันไปเติมเจ้าของ · ไม่มีใครรับ = ตัด ไม่ส่งเป็นข่าว"""
    for k in [k for k in unsent() if book["สถานะ"].get(k, {}).get("ขาดบริบท") and not waiting(k) and k not in to_fill()]:
        to, facts = owner_for(k), fine(k)
        if to:
            row = next(x for x in book["แถว"] if x["รหัส"] == k)
            got = take_in(to, facts, row.get("คำตอบสั้น") or "", row.get("คำค้นที่ใช้") or [])
            log(f"{k} อ่านเดี่ยวไม่รู้เรื่อง เติมให้ {to}: {', '.join(got)}")
        else:
            log(f"ตัด {k}: อ่านเดี่ยวไม่รู้เรื่อง และไม่มีข่าวที่ยังรับของเติมได้")
        book["ตัดแล้ว"].append({"กิ่ง": k, "แม่": book["สาย"].get(k, ""), "เหตุ": f"เติมให้ {to}" if to else "อ่านเดี่ยวไม่รู้เรื่อง", "ข้อเท็จจริง": facts, "เติมแล้ว": bool(to)})
        drop_branch(k, f"เติมให้ {'ลำต้น' if to == TRUNK else to}" if to else "อ่านเดี่ยวไม่รู้เรื่อง")


def final_files(only=None) -> list:
    """สามไฟล์ที่ 4.11 4.13 5.1 5.2 และเฝ้า 4 อ่าน รูปเดิมทุกช่อง · only = เฉพาะกิ่งของชุดนี้ (None = ทุกกิ่งที่ยังไม่ส่ง)"""
    mine = [k for k in unsent() if only is None or k in only]
    rows = [x for x in book["แถว"] if x["รหัส"] in mine]
    facts = [{k: v for k, v in f.items() if k not in ("รอบ", "เติมจาก")} for f in sorted(book["ข้อเท็จจริง"], key=lambda f: (num(f["รหัส"]), int(f["รหัส"].split("-")[1]))) if f["กิ่ง"] in mine]
    used = {f["แหล่ง"] for f in facts}
    reg = {k: s for k, s in book["แหล่ง"].items() if k in used}
    for x in rows:
        x["ข้อเท็จจริง"] = [f["รหัส"] for f in facts if f["กิ่ง"] == x["รหัส"]]
    doc = {"ข่าว": code, "หมวด": t_doc.get("หมวด", ""), "แหล่ง": reg, "ข้อเท็จจริง": facts, "กิ่ง": rows, "ดึงไม่ได้": book["ดึงไม่ได้"]}
    if hold_ := [h for h in book["พักไว้"] if h["กิ่ง"] in mine]:
        doc["พบแต่ตรวจไม่ได้"] = hold_
    cell = lambda s: one_line(s).replace("|", "/")  # noqa: E731
    md = [f"# ผลกิ่ง — {code}", "", f"- กิ่งที่ค้น: {', '.join(x['รหัส'] for x in rows) or 'ไม่มี'} · ข้อเท็จจริง {len(facts)} ข้อ (ตรวจคำยกตรง {sum(f['ตรวจคำยก'] == 'ตรง' for f in facts)} ข้อ)", ""]
    for x in rows:
        of = [f for f in facts if f["กิ่ง"] == x["รหัส"]]
        md += [f"## กิ่ง {x['รหัส']} · {cell(x['คำถาม'])}", "", f"- ผล: {x['ผล']} · ความต้องการของคนอ่าน: {cell(x.get('ความต้องการแฝง'))}", f"- คำตอบสั้น: {cell(x.get('คำตอบสั้น')) or '-'}", ""]
        if of:
            md += ["| รหัส | หัวข้อ | ข้อความ | คำยกจากเอกสาร | ตรวจคำยก | แหล่ง |", "|---|---|---|---|---|---|",
                   *[f"| {f['รหัส']} | {cell(f.get('หัวข้อ'))} | {cell(f['ข้อความ'])} | {cell(f['คำยก'])} | {f['ตรวจคำยก']} | {f['แหล่ง']} |" for f in of], ""]
        md += [f"- ช่องว่างที่ห้ามเขียนเกิน: {cell(x.get('ช่องว่าง')) or '-'}", f"- คำค้นที่ใช้: {cell(' · '.join(x.get('คำค้นที่ใช้') or [])) or '-'}", ""]
    md += ["## ทะเบียนแหล่ง", "", "| แหล่ง | ผู้ออกเอกสาร | ชื่อเอกสาร | วันที่เผยแพร่ | ไฟล์ต้นฉบับ |", "|---|---|---|---|---|",
           *[f"| {k} | {cell(s.get('ผู้ออกเอกสาร'))} | {cell(s.get('ชื่อเอกสาร'))} | {s.get('วันที่เผยแพร่') or '-'} | {' '.join(f'[{n}]({n})' for n in s.get('ไฟล์ต้นฉบับ') or []) or 'ดึงไม่ได้'} |" for k, s in reg.items()], "",
           "## ไฟล์ที่ส่งต่อ", "", f"- ข้อเท็จจริงกิ่งสำหรับโปรแกรม: [{FACT_F}]({FACT_F})", ""]
    later = {x["รหัส"] for x in book["แถว"]} - set(mine)  # ส่งไปแล้ว หรือไปชุดหลัง
    sheet = {**book["เลือก"], "กิ่ง": [b for b in book["เลือก"]["กิ่ง"] if b["รหัส"] not in later]}
    if book.get("ชุด"):  # ชุดที่สองเป็นต้นไป: เฉพาะกิ่งใหม่ · ราคาวัดไปแล้วในชุดแรก
        sheet["กิ่ง"] = [b for b in sheet["กิ่ง"] if b["รหัส"] in mine]
    order = [k for k in book["เลือก"].get("ลำดับ") or [] if any(b["รหัส"] == k and b.get("ทาง") != "ตัด" for b in sheet["กิ่ง"])]
    sheet["ลำดับ"] = order + [k for k in mine if k not in order]
    sheet["ทางค้นเอกสาร"] = "ค้น" if any(b.get("ทาง") == "ค้นเอกสาร" for b in sheet["กิ่ง"]) else "ข้าม"
    if book.get("ชุด"):
        sheet["ทางวัดราคา"] = "ข้าม"
    return [{"name": f"{code}/{PICK_F}", "json": sheet}, {"name": f"{code}/{FACT_F}", "json": doc}, {"name": f"{code}/{MD_F}", "text": "\n".join(md)}]


def rest() -> list:
    """ไฟล์อื่นของชิ้นส่งต่อตรงทุกไบต์ · สามไฟล์ของกิ่ง สมุด ใบซ่อม และสำเนาเก่าของมันไม่ส่งต่อ (ของทุกรอบอยู่ในสมุดแล้ว) · ไฟล์ข้อเท็จจริงลำต้นเขียนใหม่เมื่อมีของเติม"""
    old = re.compile(r"แนบจากงานก่อน/(?:_กิ่งที่เลือก|_ข้อเท็จจริงกิ่ง|ผลกิ่ง)-")
    grown = bool(book["ลำต้นเพิ่ม"]) and facts_p
    keep = [f for f in keep_all([]) if rel[f["from"]] not in MINE and not old.match(rel[f["from"]]) and not Path(f["from"]).name.startswith(("_รอซ่อมกิ่ง-", "_ซ่อมกิ่ง-")) and not (grown and f["from"] == facts_p)]
    return keep + ([{"name": f"{code}/{rel[facts_p]}", "json": t_doc}] if grown else [])


def book_file() -> dict:
    return {"name": f"{code}/{BOOK_F}", "text": json.dumps(book, ensure_ascii=False, indent=1) + "\n"}


def known_lines() -> list:
    return [f"- {f['รหัส']} {one_line(f['ข้อความ'])}" for f in t_doc.get("ข้อเท็จจริง") or []] + [f"- {f['รหัส']} {one_line(f['ข้อความ'])}" for x in book["แถว"] for f in fine(x["รหัส"])]


def owner_lines() -> list:
    """รายการข่าวที่รับของเติมได้ ให้ AI เลือก"""
    q = {x["รหัส"]: x["คำถาม"] for x in book["แถว"]}
    return [f"- T ข่าวหลัก: {one_line(card.get('แก่น'))}" if k == TRUNK else f"- {k} {one_line(q[k])}" for k in owners()]

# ==== กล่อง 4.8 "คัดคำถาม": ตัดคำถามที่อ่อนหรือซ้ำกับข่าวที่เคยทำ ก่อนเสีย token เจาะ → เลือกข้อที่จะเจาะรอบถัดไป → ส่งกิ่งออกเป็นชุด
# คุณTop 17 ธ.ค. 2569: แตกไปเรื่อยๆ ก่อน แล้วค่อยตัดกิ่งที่ไม่แข็งแรง ห้ามจำกัดจำนวนตั้งแต่แรก · เช็กซ้ำกับข่าวที่เคยขึ้นเว็บ ก่อนเจาะ
# ไม่มีเพดาน: หยุดเมื่อคิวว่างและไม่มีกิ่งพร้อมแตก · คำถามทุกข้อถูกจัดเป็น ข่าวใหม่ / เติมให้ใคร / ตัด ก่อนเสีย token เจาะ (คุณTop 18–19 ธ.ค.)
GROW, MORE, SHIP, DONE = "ยังโต", "แตกต่อ", "สุดกิ่ง", "จบแล้ว"  # ไปเจาะ · กลับไป 4.7 (คิวหมดแต่มีกิ่งที่หนาพอจะแตก) · ไปเขียนข่าวและวนกลับมากล่องนี้ · จบต้นไม้
NOTE, KEEP_DAYS, SHOW = "ข่าวกิ่งที่ทำแล้ว v2", 7, 30  # ยื่นให้ AI เทียบเฉพาะข่าวที่คำใกล้กันที่สุด
NOTE_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \[([^\]]+)\] (.*)$")
NOTE_MORE = tuple(f"{NOTE} · {n}" for n in (2, 3, 4))  # แผ่นต่อ ติดกี่แผ่นก็ได้ แผ่นแรกต้องมี
NOTE_CAP = 180_000  # ตัวอักษรต่อแผ่น · ANVIL เก็บได้ 200,000 เกินแล้วตัดท้ายทิ้งไม่เตือน (18 ธ.ค. 05:20 สมุดของ v2 หยุดจำเพราะแบบนี้)
STATUS = "สถานะความจำ: "
BARREN = 2    # กิ่งที่ลูกเจาะแล้วตายครบเท่านี้โดยไม่มีลูกรอด = หมดแรง ลูกที่ยังรอในคิวตกตาม
WARN_EVERY = 15  # รอบ: แค่จดเตือนให้คนเห็นว่าต้นไม้โตนาน ไม่หยุดต้นไม้
if not find(BOOK_F):
    stop(f"ข่าว {code}: ไม่มีสมุดต้นไม้ ({BOOK_F}) กล่องนี้รับต่อจาก 4.7 เท่านั้น")
book = load_book()
try:
    notes_ = json.loads((job / "ports.json").read_text(encoding="utf-8-sig")).get("notes") or {}
except (OSError, ValueError):
    notes_ = {}
if not (notes_.get(NOTE) or {}).get("file"):
    stop(f"กล่องนี้ยังไม่ได้ติด Note \"{NOTE}\" · ไม่มี Note นี้ก็เช็กข่าวที่เคยทำไม่ได้")
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).replace(tzinfo=None)
sheets = []  # [{"path", "head", "rows": [(เวลา, รหัส, ข้อความ, ทั้งบรรทัด)], "was"}] เฉพาะข่าวไม่เกิน KEEP_DAYS วัน
for name_ in (NOTE, *NOTE_MORE):
    if name_ not in notes_:
        continue
    if not notes_[name_].get("file") or not notes_[name_].get("editable"):
        stop(f"Note \"{name_}\" ติดอยู่แต่ไม่ใช่แบบให้โปรแกรมอ่านและเขียน · จดข่าวที่ทำแล้วไม่ได้")
    was = (job / notes_[name_]["file"]).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    s_ = {"path": job / notes_[name_]["file"], "head": [], "rows": [], "was": was}
    for ln in was.splitlines():
        m = NOTE_LINE.match(ln)
        if not m:
            s_["head"].append(ln)
        elif now - datetime.datetime.strptime(m[1], "%Y-%m-%d %H:%M") <= datetime.timedelta(days=KEEP_DAYS):
            s_["rows"].append((m[1], m[2], m[3], ln))
    sheets.append(s_)
past = sorted((r[:3] for s_ in sheets for r in s_["rows"]), key=lambda r: r[0])  # [(เวลา, รหัส, ข้อความ)]


def sheet_size(s: dict) -> int:
    return sum(len(x) + 1 for x in s["head"]) + sum(len(r[3]) + 1 for r in s["rows"])


def remember(lines: list) -> str:
    """จดลงแผ่นที่ว่างสุด · เต็มทุกแผ่น = ทิ้งข่าวเก่าสุดก่อน ไม่ใช่ทิ้งของใหม่ · คืนข้อความเตือนเมื่อต้องทิ้งก่อนครบ KEEP_DAYS ("" = ไม่ได้ทิ้ง)"""
    mark = next((m for x in sheets[0]["head"] if (m := re.search(r"ทิ้งก่อนเวลาสะสม (\d+) เรื่อง", x))), None)
    total, lost = int(mark[1]) if mark else 0, 0
    sheets[0]["head"] = [x for x in sheets[0]["head"] if not x.startswith(STATUS)]
    mine = {NOTE_LINE.match(x)[2] for x in lines}
    for s in sheets:
        s["rows"] = [r for r in s["rows"] if r[1] not in mine]
    add = [(*NOTE_LINE.match(x).groups(), x) for x in lines]
    for s in sheets:  # แผ่นที่ล้นอยู่ก่อน: ยกเรื่องเก่าสุดออกไปวางแผ่นที่ว่าง (ปล่อยไว้ ANVIL ตัดท้ายแผ่นซึ่งเป็นเรื่องใหม่สุด)
        while s["rows"] and sheet_size(s) + 300 > NOTE_CAP:  # 300 = ที่ของบรรทัดสถานะ
            add.append(s["rows"].pop(0))
    for r in sorted(add, key=lambda r: r[0], reverse=True):  # ใหม่ก่อน: ที่ไม่พอ เรื่องเก่าสุดเป็นตัวที่หลุด
        while sheet_size(s := min(sheets, key=sheet_size)) + len(r[3]) + 301 > NOTE_CAP:
            full = [x for x in sheets if x["rows"]]
            if not full:
                stop(f"Note \"{NOTE}\" เต็มด้วยข้อความที่ไม่ใช่รายการข่าว ลบข้อความที่วางไว้ก่อน")
            oldest = min(full, key=lambda x: x["rows"][0][0])
            if oldest["rows"][0][0] >= r[0]:
                s = None
                break
            oldest["rows"].pop(0)
            lost += 1
        if s is None:
            lost += 1
            continue
        s["rows"].append(r)
        s["rows"].sort(key=lambda r: r[0])
    rows = [r for s in sheets for r in s["rows"]]
    if rows:
        sheets[0]["head"].append(f"{STATUS}จำได้ {len(rows)} เรื่อง ตั้งแต่ {min(r[0] for r in rows)} · {len(sheets)} แผ่น เต็มสุด {max(map(sheet_size, sheets)) * 100 // NOTE_CAP}% · ทิ้งก่อนเวลาสะสม {total + lost} เรื่อง")
    for s in sheets:
        text = "\n".join([*s["head"], *(r[3] for r in s["rows"])]).rstrip("\n") + "\n"
        if text != s["was"]:
            s["path"].write_text(text, encoding="utf-8")
    return f"สมุดข่าวที่ทำแล้วเต็ม ทิ้งเรื่องเก่าสุด {lost} เรื่องก่อนครบ {KEEP_DAYS} วัน · ติด Note เพิ่มหนึ่งแผ่น" if lost else ""


def grams(s: str) -> set:
    s = "".join(ch for ch in s if ch.isalnum()).lower()
    return {s[i:i + 4] for i in range(max(1, len(s) - 3))}


def tidy() -> None:
    """ลูกตกตามแม่ · ของเติมอยู่หรือไปตามเจ้าของ · กิ่งที่หมดแรง (ลูกที่ตั้งใจให้เป็นข่าวตายครบ BARREN ไม่มีประโยชน์สักข้อ) ลูกที่เหลือตกตาม"""
    alive = {TRUNK} | {x["รหัส"] for x in book["แถว"]}
    died, lived = {}, {root(b["แม่"]) for b in book["เลือก"]["กิ่ง"] if b.get("แม่")}
    for x in book["ตัดแล้ว"]:
        if x.get("แม่") and x.get("ชนิด") not in ("เติม", "ล้ม"):
            if x.get("เติมแล้ว"):
                lived.add(root(x["แม่"]))
            else:
                died[root(x["แม่"])] = died.get(root(x["แม่"]), 0) + 1
    tired = {k for k, n in died.items() if n >= BARREN and k not in lived}
    keep, can = [], owners()
    for b in book["คิว"]:
        if b["เติมให้"]:
            if b["เติมให้"] not in can:
                b["เติมให้"] = owner_for(b["รหัส"])
            if b["เติมให้"]:
                keep.append(b)
            else:
                log(f"ไม่เจาะ {b['รหัส']} (ไม่มีข่าวที่ยังรับของเติมได้): {b['คำถาม']}")
            continue
        if b["แม่"] and root(b["แม่"]) not in alive:
            log(f"ไม่เจาะ {b['รหัส']} (กิ่งแม่ {root(b['แม่'])} ไม่อยู่แล้ว): {b['คำถาม']}")
            continue
        if b["แม่"] and root(b["แม่"]) in tired:
            log(f"ไม่เจาะ {b['รหัส']} (กิ่งแม่ {root(b['แม่'])} หมดแรง ลูกตาย {died[root(b['แม่'])]}): {b['คำถาม']}")
            continue
        keep.append(b)
    book["คิว"] = keep
    fold_thin()


def weigh(k: str) -> int:
    return len(json.dumps([f for f in book["ข้อเท็จจริง"] if f["กิ่ง"] == k], ensure_ascii=False, indent=2).encode("utf-8"))


def batch(ks: list) -> list:
    """กิ่งของชุดนี้ ไม่เกิน FACTS_FULL · กิ่งเดียวที่ใหญ่กว่านั้นไปคนเดียว"""
    out, size = [], 0
    for k in ks:
        if out and size + weigh(k) > FACTS_FULL:
            break
        out.append(k)
        size += weigh(k)
    return out


def next_dig() -> list:
    """สองที่ต่อรอบ: ที่หนึ่งของเติม อีกที่ของข่าวใหม่หรือกิ่งสำรอง ตื้นก่อนลึก · ฝั่งไหนว่างยกที่ให้อีกฝั่ง"""
    at = {b["รหัส"]: i for i, b in enumerate(book["คิว"])}
    fill = sorted((b for b in book["คิว"] if b["เติมให้"]), key=lambda b: (b["เติมให้"] != TRUNK, b.get("ชั้น", 1), num(b["เติมให้"]) if b["เติมให้"] != TRUNK else 0, at[b["รหัส"]]))
    story = sorted((b for b in book["คิว"] if not b["เติมให้"]), key=lambda b: (b.get("ชั้น", 1), b.get("อ้อม", False), at[b["รหัส"]]))
    half = PER_ROUND // 2
    a = fill[:max(half, PER_ROUND - len(story))]
    return a + story[:PER_ROUND - len(a)]


def decide() -> dict:
    """คิวยังมี = เจาะต่อ · คิวหมดแต่มีกิ่งพร้อมแตก = กลับ 4.7 · ไม่เหลืองาน หรือกิ่งที่โตเสร็จแล้วรวมกันเต็มชุด = ส่งไปเขียนทีละชุด · ไม่เหลืออะไร = จบ"""
    ready = set(to_fill() + to_split())
    ripe = [k for k in unsent() if fine(k) and k not in ready and not waiting(k) and not book["สถานะ"][k].get("ขาดบริบท")]  # โตเสร็จแล้ว ไม่มีอะไรจะกลับมาเติมอีก
    full = sum(map(weigh, ripe)) > FACTS_FULL and (book.get("ชุด") or not waiting(TRUNK))  # ลำต้นไปกับชุดแรก จึงต้องไม่มีของเติมลำต้นค้าง
    if book["คิว"] and not full:
        pick = next_dig()
        book["คิว"] = [b for b in book["คิว"] if b not in pick]
        book["กำลังเจาะ"] = pick
        if book["รอบ"] and book["รอบ"] % WARN_EVERY == 0:
            log(f"เตือน: ต้นไม้โตมา {book['รอบ']} รอบแล้ว ยังเหลือคิว {len(book['คิว'])}")
        facts = [one_line(f["ข้อความ"]) for x in book["แถว"] for f in fine(x["รหัส"])]
        sheet = {**{k: v for k, v in book["เลือก"].items() if k not in ("กิ่ง", "ลำดับ", "ตกหล่น")}, "ทางค้นเอกสาร": "ค้น", "ลำดับ": [b["รหัส"] for b in pick],
                 "กิ่ง": [{**{k: v for k, v in b.items() if k != "ตรวจแล้ว"}, "อันดับ": i, "ใบค้น": {**b["ใบค้น"], "รู้แล้วไม่ต้องค้น": facts}} for i, b in enumerate(pick, 1)]}
        print(f"ข่าว {code} → {GROW} · รอบถัดไปเจาะ " + " · ".join(f"{b['รหัส']}" + (f" (เติม {b['เติมให้']})" if b["เติมให้"] else "") for b in pick) + f" · คิวเหลือ {len(book['คิว'])}")
        return {"port": GROW, "files": rest() + [{"name": f"{code}/{PICK_F}", "json": sheet}, book_file()]}
    if ready and not full:
        print(f"ข่าว {code} → {MORE} · กิ่งที่พร้อม {', '.join(sorted(ready))}")
        return {"port": MORE, "files": rest() + final_files() + [book_file()]}
    has = batch(ripe if full else [k for k in unsent() if fine(k)])
    if has or not book.get("ชุด"):
        first = not book.get("ชุด")
        new = has + ([k for k in unsent() if not fine(k)] if first else [])  # กิ่งชั้นแรกที่เจาะแล้วไม่พบ ไปกับชุดแรก บอกช่องว่าง
        files = rest() + final_files(set(new))
        book["ส่งแล้ว"], book["ชุด"] = (book.get("ส่งแล้ว") or []) + new, (book.get("ชุด") or 0) + 1
        log(f"ส่งชุดที่ {book['ชุด']} ไปเขียน: {', '.join(has) or 'ลำต้นอย่างเดียว'} · คิวเหลือ {len(book['คิว'])}")
        stamp, rows = f"{now:%Y-%m-%d %H:%M}", {x["รหัส"]: x for x in book["แถว"]}
        lines = ([f"- {stamp} [{code}] {one_line(card.get('แก่น'))[:300]}"] if first and one_line(card.get("แก่น")) else []) + \
                [f"- {stamp} [{code}-{k}] {one_line(rows[k]['คำถาม'])} :: {one_line(rows[k].get('คำตอบสั้น'))[:200]}" for k in has]
        if lines and (warn := remember(lines)):
            log(warn)
            print(warn)
        print(f"ข่าว {code} → {SHIP} ชุดที่ {book['ชุด']} · กิ่ง {', '.join(has) or '-'} · ลำต้นได้ของเติม {len(book['ลำต้นเพิ่ม'])} ข้อ · คิวเหลือ {len(book['คิว'])}")
        return {"port": SHIP, "files": files + [book_file()], "note": f"ส่งชุดที่ {book['ชุด']} ไปเขียน · คิวเหลือ {len(book['คิว'])}"}
    log(f"จบต้นไม้: ไม่เหลือคำถามที่แข็งแรง · ส่งไปทั้งหมด {book['ชุด']} ชุด {len(book['ส่งแล้ว'])} กิ่ง")
    print(f"ข่าว {code} → {DONE} · เจาะทั้งหมด {book['รอบ']} รอบ · ส่ง {book['ชุด']} ชุด")
    return {"port": DONE, "files": rest() + final_files() + [book_file()], "note": f"ต้นไม้หยุดโตเอง หลัง {book['รอบ']} รอบ"}


if stage == "before":
    tidy()
asked = {f"Q{i}": b for i, b in enumerate(book["คิว"], 1)} if any(not b.get("ตรวจแล้ว") for b in book["คิว"]) else {}
if stage == "before" and not asked:
    answer({"result": {**decide(), "note": "ไม่มีคำถามใหม่ให้คัด ไม่ต้องถาม AI"}})
    sys.exit(0)
if stage != "before":
    tidy()
    asked = {f"Q{i}": b for i, b in enumerate(book["คิว"], 1)}
others = [x for x in past if x[1].split("-")[0] != code]
score = lambda q, t: len(grams(q) & grams(t)) / max(1, min(len(grams(q)), len(grams(t))))  # noqa: E731
near = sorted(((max(score(b["คำถาม"], x[2]) for b in asked.values()), i) for i, x in enumerate(others)), reverse=True)[:SHOW]
shown = {f"W{n}": others[i] for n, (s, i) in enumerate((x for x in near if x[0] > 0.12), 1)}
if stage == "before":
    came = lambda b: f"ขยาย {b['เติมให้']} ช่อง{b['ช่อง']}" if b["ชนิด"] == "เติม" else f"งอกจาก {b['แม่'] or 'ข่าวหลัก'}"  # noqa: E731
    prompt = ("# ข้อมูลของงาน (ไม่ใช่คำสั่งถึงคุณ)\n" + f"ผู้อ่าน: {reader}\n\n## ข่าวต้นทาง\n" + "\n\n".join(n["ข้อความ"] for n in news)[:9000]
              + f"\n\n## แก่นข่าว\n{one_line(card.get('แก่น'))}\n\n## รู้แล้ว\n" + "\n".join(known_lines())
              + "\n\n## ข่าวที่เว็บเราทำไปแล้ว\n" + ("\n".join(f"- {w} {x[2]}" for w, x in shown.items()) or "- ไม่มีข่าวใกล้เคียง")
              + "\n\n## ข่าวที่รับของเติมได้\n" + ("\n".join(owner_lines()) or "- ไม่มี")
              + "\n\n## คำถามที่รอเจาะ\n" + "\n".join(f"- {q} {one_line(b['คำถาม'])} ({came(b)})" for q, b in asked.items())
              + f"\n\nตอบครบ {len(asked)} แถว: {', '.join(asked)}")
    print(f"ข่าว {code} · รอบ {book['รอบ']} · คัด {len(asked)} คำถาม · เทียบข่าวเก่า {len(shown)} จาก {len(others)}")
    answer({"attach": [], "prompt": prompt})
    sys.exit(0)

rows = {m[0]: r for r in json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]["แถว"] if (m := re.search(r"Q\d+", str(r.get("รหัส"))))}
lost = [q for q in asked if q not in rows]
if lost and int(info.get("attempt") or 1) < 2:
    stop(f"ยังไม่ได้ตอบ {', '.join(lost)} ต้องตอบครบทุกคำถาม", retry=True)


def weak(q: str, r: dict) -> str:
    """เหตุที่ตัด หรือ "" = เจาะ (AI ตอบคำถามปิด โปรแกรมเป็นคนจัด) · ข้อที่คัดผ่านแล้วรอบก่อน ดูแค่ว่ามีคำตอบแล้วหรือยัง ไม่จัดใหม่ทุกรอบ"""
    if re.fullmatch(r"W\d+", w := str(r["ทำข่าวแล้วใน"]).strip()) and w in shown:
        return f"เคยทำข่าวแล้ว {shown[w][1]}"
    if k := ", ".join(re.findall(r"\bT\d+|\bB\d+-\d+", str(r["ตอบแล้วใน"]))):  # ชี้ได้หลายรหัส (T8 และ T9)
        return f"ตอบแล้วใน {k}"
    b = asked[q]
    if b.get("ตรวจแล้ว"):
        return ""
    own = r["มีเรื่องของตัวเอง"] != "ไม่มี" and r["คนไม่ได้อ่านข่าวแม่อยากอ่านไหม"] == "อยากอ่าน"
    if r["เรื่องของข่าวนี้ไหม"] != "ใช่" and not own:  # ข่าวที่ยืนเองได้ไม่ต้องวนกลับมาอธิบายเหตุการณ์เดิม (กิ่งในกิ่งเป็นข่าวของตัวเอง)
        return "คนละเรื่อง"
    if r["มีคำตอบเผยแพร่แล้วไหม"] != "น่าจะมี":
        return "ยังไม่มีใครเปิดเผยคำตอบ"
    if r["ผู้อ่านได้อะไร"] == "แค่รายละเอียดปลีกย่อย":
        return "แค่รายละเอียดปลีกย่อย"
    if b["ชนิด"] == "เติม":  # 4.7 ขอมาเพราะข่าวนั้นขาดช่องนี้ เจ้าของรู้แล้ว
        return ""
    if own:
        b["เติมให้"] = ""
        return ""
    if r["เติมช่อง"] not in SLOTS:
        return "เล็กเกินเป็นข่าว และเติมข่าวไหนก็ไม่ช่วย"
    b["เติมให้"] = owner_for(b["รหัส"], one_line(r["เติมให้"]))
    return "" if b["เติมให้"] else "เล็กเกินเป็นข่าว และไม่มีข่าวที่ยังรับของเติมได้"


for b in book["คิว"]:
    book["สาย"].setdefault(b["รหัส"], root(b["แม่"]).removeprefix(TRUNK))
drop = {q: weak(q, r) for q, r in rows.items() if q in asked}
drop |= {q: "AI ไม่ได้ตัดสิน" for q in asked if q not in rows and not asked[q].get("ตรวจแล้ว")}
twin = {q: m[0] for q, r in rows.items() if q in asked and (m := re.fullmatch(r"Q\d+", str(r["ซ้ำกับ"]).strip())) and m[0] in asked and m[0] != q}
for q in asked:  # ตามสายซ้ำไปจนถึงข้อปลายทาง · วนกลับมาที่เดิม = เก็บข้อเลขน้อยสุดของวง
    if drop.get(q) or q not in twin:
        continue
    path, at = [q], twin[q]
    while at in twin and at not in path and not drop.get(at):
        path.append(at)
        at = twin[at]
    if at in path:
        at = min(path[path.index(at):], key=lambda x: int(x[1:]))
    if at != q:
        drop[q] = f"ซ้ำกับคำถาม {asked[at]['รหัส']}" if not drop.get(at) else drop[at]
for q, b in asked.items():
    if drop.get(q):
        log(f"ไม่เจาะ {b['รหัส']} ({drop[q]}): {b['คำถาม']}")
        close_slot(b, "พอ" if drop[q].startswith(("ตอบแล้ว", "ซ้ำ")) else "ไม่คุ้มค้น")
    elif not b.get("ตรวจแล้ว"):
        log(f"จัด {b['รหัส']} = " + (f"เติม {b['เติมให้']}" if b["เติมให้"] else "ข่าวใหม่") + f": {b['คำถาม']}")
    b["ตรวจแล้ว"] = True
gone = {b["รหัส"] for q, b in asked.items() if drop.get(q)}
book["คิว"] = [b for b in book["คิว"] if b["รหัส"] not in gone]
book["เลขสูงสุด"] = max([book.get("เลขสูงสุด", 0), *map(num, gone)])
print(f"ข่าว {code} · ตัดคำถาม {len(gone)} จาก {len(asked)} · เหลือข่าวใหม่ {sum(not b['เติมให้'] for b in book['คิว'])} เติม {sum(bool(b['เติมให้']) for b in book['คิว'])}")
answer(decide())
