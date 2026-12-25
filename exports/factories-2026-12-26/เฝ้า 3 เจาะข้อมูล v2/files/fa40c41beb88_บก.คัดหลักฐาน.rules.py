"""กติกาของกล่อง "6.2 บก.คัดหลักฐาน" (เฝ้า 3 · กรุ๊ป 6 · ตรวจตัวเลขและหลักฐาน v2 · AI คิดอย่างเดียว · ไม่เปิดเว็บ)
สาย v2 (4 ธ.ค. 2569 · ชุด C) ทำตาม work/v2/สัญญาไฟล์.md ข้อ 2 และ "กรุ๊ป 6"

ANVIL รัน `python บก.คัดหลักฐาน.rules.py before|after <โฟลเดอร์งาน>`
before: แนบไฟล์ข้อความที่ไม่ซ้ำกันให้ AI อ่าน (ต้นฉบับ/ แนบเท่าที่พองบ) และบอกทุกรหัสพร้อมกองที่ใช้ได้ของแต่ละรหัส
after:  ตรวจคำตอบ แล้วทำชิ้นงานเป็นโฟลเดอร์ <id>/ ส่งทาง หลักฐาน (ไปเฝ้า 4 · ผลเจาะ v2) หรือ พักงาน (ไป 6.3)
    <id>/<ทุกไฟล์ขาเข้า>                       ชื่อ โฟลเดอร์ และเนื้อหาเดิมทุกไบต์ (from)
    <id>/ผลคัดหลักฐาน-<id>.md                  หัวข้อตามสัญญาทุกตัวอักษร (กติกาเขียนหัวข้อและรายการเอง จากการตัดสินของ AI)
    <id>/_หลักฐาน-<id>.json                    {"T3": "ผ่าน", "R1": "ข่าวต้นทางรายงาน", "B1-2": "ใช้โดยมีเงื่อนไข", ...} ทุกรหัสมีกอง
    <id>/_ข้อเท็จจริงข่าวต้นทาง-<id>.json        รหัส R ที่ดึงจากข่าวต้นทาง รูปเดียวกับไฟล์ข้อเท็จจริงอื่น (ชุด C เพิ่ม ให้ QC ตามรหัส R ได้)
กอง: ผ่าน (T) · จากกิ่ง (B และ P ที่ผ่าน) · ข่าวต้นทางรายงาน (R) · ใช้โดยมีเงื่อนไข (ทุกชุด) · ตัดเพราะผิด (T B P ที่ 6.1 ยืนยันว่าไม่ตรงเท่านั้น)
    AI เลือก ผ่าน / ใช้โดยมีเงื่อนไข / ตัดเพราะผิด · กติกาเป็นคนวาง B และ P ที่ผ่านลงกอง จากกิ่ง
กติกา (ไม่ใช่ AI) ตัดสินว่าข้อไหนผ่านได้: คำยกตรงต้นฉบับ หรือ 6.1 ตรง (ยืนยันคำยกได้) · ไม่ใช่ความเห็น/คาดการณ์ · 6.1 ไม่ได้บอกว่าไม่ตรง
    AI ใส่ ผ่าน ให้ข้อที่ผ่านไม่ได้ = กติกาย้ายไป ใช้โดยมีเงื่อนไข เอง พร้อมเหตุ (ทางที่ทำน้อยกว่า ไม่ต้องตอบใหม่)
    AI ตัดข้อที่ 6.1 ไม่ได้ยืนยันว่าผิด = ตีกลับ · ข้อที่ 6.1 ยืนยันว่าไม่ตรงแล้วจะใช้ต่อ ต้องใช้ค่าที่ถูกในถ้อยคำ (ไม่ใช้ค่าที่ผิดแทนเงียบ ๆ)
รหัส R: คำยกต้องอยู่ในข่าวต้นทาง (ข่าวต้นทาง-<id>.md) ตรงตัว (ไม่สนช่องว่าง) · ผู้พูดต้องเป็นคนพูดจริงหรือผู้ออกเอกสาร ห้ามเป็นสำนักข่าว
    ข่าวมาจากเว็บไหนก็ได้: รหัสข่าว ลิงก์ข่าว ชื่อที่ห้ามเอ่ย อ่านจาก _คัดข่าว-<id>.json (ไม่มีหรือผิดรูป = หยุด ไม่ลองซ้ำ)
พักงานเฉพาะเมื่อขาดผลเจาะ ไฟล์ข้อเท็จจริงลำต้น ผลตรวจตัวเลข หรือข่าวต้นทาง (กติกาตัดสินเอง) · AI เลือกพักไม่ได้
    (Claude หลัก 4 ธ.ค. 2569 ตัดสินแบบนี้ให้นักเจาะ ชุด C ใช้แบบเดียวกันที่ 6.2: ข้อขัดกันใส่ใน ช่องว่างที่ห้ามเขียนเกิน)
ไม่มีไฟล์กิ่ง ราคา แก่นข่าว หรือรวมผลกิ่ง = ยังทำงานได้ (แก่นข่าวให้ AI เขียนแทนในช่อง แก่นข่าวสำรอง)
คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไรเป็นภาษาไทย
ซ่อมจุดเล็กเองโดยไม่ให้ตอบใหม่ (คุณTop 17 ธ.ค. 2569 "แก้เลย"): รหัสซ้ำในช่อง คัด · ลืมคัดไม่เกิน 3 รหัส · คำยก R ไม่ตรงต้นฉบับ
    · ชื่อสำนักข่าวในข้อความ → ดูส่วน "ซ่อมจุดเล็กเอง" ก่อนตรวจคำตอบ
"""
import hashlib
import json
import re
import sys
from pathlib import Path

PASS, PARK = "หลักฐาน", "พักงาน"
CHOICES = ["ผ่าน", "ใช้โดยมีเงื่อนไข", "ตัดเพราะผิด"]
R_CHOICES = ["ข่าวต้นทางรายงาน", "ใช้โดยมีเงื่อนไข"]
PILES = ["ผ่าน", "ข่าวต้นทางรายงาน", "ใช้โดยมีเงื่อนไข", "จากกิ่ง", "ตัดเพราะผิด"]
R_MAX = 15
SRC_ATTACH_MAX = 450_000  # เหมือน 6.1
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


OUT = "_form_before.json" if stage == "before" else "_form_result.json"
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    write(OUT, {"error": "เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้) · อัปเดต ANVIL ของเครื่องนี้ก่อน", "retry": False})
    sys.exit(0)
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
if not inputs:
    write(OUT, {"error": "ไม่มีไฟล์ขาเข้า", "retry": False}); sys.exit(0)
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<port>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}


def folder_note(p: str) -> bool:
    """ANVIL's own folder note: _data-*.json at the top, or one an earlier AI copied deeper ({"folder": ...} only)."""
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
sha = {p: hashlib.sha256((job / p).read_bytes()).hexdigest() for p in inputs}
in_old = lambda p: rel[p].startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/"))  # noqa: E731
in_src = lambda p: rel[p].startswith("ต้นฉบับ/")  # noqa: E731
depth = lambda p: (in_old(p), rel[p].count("/"), len(rel[p]))  # noqa: E731
pick = lambda pat: next(iter(sorted((p for p in inputs if re.fullmatch(pat, Path(p).name)), key=depth)), None)  # noqa: E731
# --- ข่าวของชิ้น (สาย v2 · 4 ธ.ค. 2569 บ่าย · ชุด C) · เหมือนกันทุกบรรทัดในกติกาของ 3.x นักเจาะ · 6.1 · 6.2 (ประกอบ.py เป็นคนใส่)
# ข่าวมาจากเว็บไหนก็ได้ (สัญญาไฟล์ กติกากลางข้อ 1 · คุณTop 4 ธ.ค. "ในอนาคตมันจะไม่ได้มีแค่ข่าวจากเว็บเดียว")
# รหัสข่าว ลิงก์ข่าว เว็บต้นทาง และชื่อที่ห้ามเอ่ย อ่านจาก _คัดข่าว-<รหัส>.json ที่ 4.1 บก.คัดข่าว (เฝ้า 1) เขียน
# 4.1 เป็นประตูเดียวที่คิดรหัส · กล่องนี้ห้ามคิดรหัสหรือแกะเลขจากชื่อไฟล์หรือลิงก์เอง · ใบข่าวหาด้วยชื่อกลาง ข่าวต้นทาง-<รหัส>.md
# ไม่มี _คัดข่าว หรือ _คัดข่าว ผิดรูป = ไม่รู้ว่าชิ้นนี้ข่าวอะไร หยุดเลยไม่ลองซ้ำ (ทำซ้ำก็ไม่ดีขึ้น ANVIL ส่งชิ้นออกทางงานพัง)
NEWS_ID = re.compile(r"[0-9a-f]{10}")
SORT_FILE = "_คัดข่าว-{}.json"  # ไฟล์ของ 4.1 (สัญญาไฟล์ "เฝ้า 1 · กรุ๊ป 4")
NEWS_FILE = "ข่าวต้นทาง-{}.md"  # ใบข่าวที่ 4.1 เปลี่ยนชื่อ เนื้อตรงทุกไบต์ (หัวข่าว ลิงก์ต้นทาง เวลา ผู้ส่ง ## เนื้อข่าว)
_sorts, _sort_bad = {}, []
for _p in sorted(inputs, key=depth):
    _n = Path(_p).name
    if not (_n.startswith(SORT_FILE.split("{")[0]) and _n.endswith(".json")):
        continue
    try:
        _d = json.loads((job / _p).read_text(encoding="utf-8-sig"))
    except ValueError:
        _sort_bad.append(f"{rel[_p]} ไม่ใช่ JSON ที่อ่านได้"); continue
    _k = _d.get("ข่าว") if isinstance(_d, dict) else None
    if not (isinstance(_k, str) and NEWS_ID.fullmatch(_k)):
        _sort_bad.append(f"{rel[_p]}: ช่อง ข่าว ต้องเป็นรหัสข่าว 10 ตัวอักษร 0-9 a-f (ได้ {_k!r})"); continue
    if _n != SORT_FILE.format(_k):
        _sort_bad.append(f"{rel[_p]}: ชื่อไฟล์ไม่ตรงกับรหัสข่าวในไฟล์ ({_k})"); continue
    _link, _host, _ban = _d.get("ลิงก์ข่าว"), _d.get("เว็บต้นทาง"), _d.get("ชื่อที่ห้ามเอ่ย")
    if not (isinstance(_link, str) and re.fullmatch(r"https?://[^\s/]+\S*", _link.strip())):
        _sort_bad.append(f"{rel[_p]}: ช่อง ลิงก์ข่าว ต้องเป็นลิงก์เต็ม (ได้ {_link!r})"); continue
    if not (isinstance(_host, str) and _host.strip()):
        _sort_bad.append(f"{rel[_p]}: ช่อง เว็บต้นทาง ว่าง"); continue
    if not (isinstance(_ban, list) and all(isinstance(w, str) for w in _ban)):
        _sort_bad.append(f"{rel[_p]}: ช่อง ชื่อที่ห้ามเอ่ย ต้องเป็นรายการคำ"); continue
    _sorts.setdefault(_k, (_p, _d))
if _sort_bad or len(_sorts) != 1:
    write(OUT, {"error": ("ไฟล์ _คัดข่าว ของชิ้นผิดรูป (ต้องแก้ที่ 4.1 บก.คัดข่าว ไม่ใช่ให้ AI ตอบใหม่): " + " · ".join(_sort_bad[:5])) if _sort_bad
                else (f"ขาเข้าต้องเป็นข่าวเดียว (เจอรหัสข่าว {', '.join(sorted(_sorts))} ใน _คัดข่าว หลายไฟล์)" if _sorts
                      else "ขาเข้าไม่มี _คัดข่าว-<รหัสข่าว>.json (ไฟล์ของ 4.1 บก.คัดข่าว ที่บอกรหัสข่าว ลิงก์ข่าว และชื่อที่ห้ามเอ่ย) "
                           "กล่องนี้จึงไม่รู้ว่าชิ้นนี้เป็นข่าวอะไร · ชิ้นต้องผ่าน 4.1 บก.คัดข่าว ของเฝ้า 1 มาก่อน "
                           f"(ได้ {', '.join(rel[p] for p in inputs[:10]) or 'ไม่มีไฟล์'})"),
                "retry": False})
    sys.exit(0)
code, (sort_file, _sort) = next(iter(_sorts.items()))
NEWS_LINK = _sort["ลิงก์ข่าว"].strip()  # ลิงก์ของตัวข่าวเอง (ข่าวต้นทาง ไม่ใช่แหล่งที่เจาะเพิ่ม)
NEWS_HOST = _sort["เว็บต้นทาง"].strip().lower().removeprefix("www.")  # เว็บของข่าวต้นทาง: ทั้งเว็บไม่ใช่แหล่งของลำต้น
NEWS_BANNED = [" ".join(w.split()) for w in _sort["ชื่อที่ห้ามเอ่ย"] if len(" ".join(w.split())) >= 3]  # รวมกับ OUTLETS ใน ของกลางv2
raw = pick(re.escape(NEWS_FILE.format(code)))
dig = pick(rf"ผลเจาะ-{code}\.md")
check_file = pick(rf"_ผลตรวจตัวเลข-{code}\.json")
core_file = pick(rf"_แก่นข่าว-{code}\.json")
merge_file = pick(rf"รวมผลกิ่ง-{code}\.md")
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
# --- อ่านรหัสข้อเท็จจริงของชิ้น (สาย v2 · 4 ธ.ค. 2569 · ชุด C) · เหมือนกันทุกบรรทัดใน 6.1 และ 6.2 (ประกอบ.py เป็นคนใส่)
# ลำต้น _ข้อเท็จจริงลำต้น-<id>.json (รหัส T, ต้องมี) · กิ่ง _ข้อเท็จจริงกิ่ง-<id>.json (รหัส B<กิ่ง>-<n>) · ราคา _ราคา-<id>.json (รหัส P)
# ไฟล์กิ่งและราคาไม่มีก็ได้ (กรุ๊ป 5 ส่งผ่านเมื่อไม่มีกิ่งให้ค้น) · มีแต่ผิดรูป = หยุดพร้อมเหตุผล ไม่เดาว่าตั้งใจเขียนอะไร
# ทุกไฟล์รูปเดียวกัน: {"แหล่ง": {"S1": {url, ผู้ออกเอกสาร, ชื่อเอกสาร, วันที่เผยแพร่, ไฟล์ต้นฉบับ: [...]}}, "ข้อเท็จจริง": [...]}
# แหล่ง S ของแต่ละไฟล์นับแยกกัน (S1 ของลำต้นกับ S1 ของกิ่งเป็นคนละแหล่ง) จึงเรียกเป็น "ลำต้น S1" "กิ่ง S1" "ราคา S1"
FACT_FILES = [("ลำต้น", "_ข้อเท็จจริงลำต้น", r"T\d+"), ("กิ่ง", "_ข้อเท็จจริงกิ่ง", r"B\d+-\d+"), ("ราคา", "_ราคา", r"P\d+")]


def read_facts(code: str, pick_file) -> tuple:
    """(ข้อเท็จจริงทั้งหมดตามลำดับ [{รหัส, ชุด, ...ช่องในไฟล์, _แหล่ง: {...}}], ไฟล์ที่พบ {ชุด: พาธ}, ปัญหา [ข้อความ])"""
    facts, found, bad, seen = [], {}, [], set()
    for part, stem, pat in FACT_FILES:
        p = pick_file(rf"{re.escape(stem)}-{code}\.json")
        if not p:
            continue
        found[part] = p
        try:
            doc = json.loads((job / p).read_text(encoding="utf-8-sig"))
        except ValueError as e:
            bad.append(f"{rel[p]} ไม่ใช่ JSON ({e})"); continue
        if not isinstance(doc, dict) or not isinstance(doc.get("ข้อเท็จจริง"), list) \
                or not isinstance(doc.get("แหล่ง", {}), dict):
            bad.append(f"{rel[p]} ต้องเป็น {{\"แหล่ง\": {{...}}, \"ข้อเท็จจริง\": [...]}}"); continue
        srcs = doc.get("แหล่ง") or {}
        for k, f in enumerate(doc["ข้อเท็จจริง"], 1):
            if not isinstance(f, dict) or not isinstance(f.get("รหัส"), str) or not re.fullmatch(pat, f["รหัส"]):
                bad.append(f"{rel[p]} ข้อ {k}: รหัสต้องเป็นแบบ {pat} (ได้ {f.get('รหัส') if isinstance(f, dict) else f!r})"); continue
            if f["รหัส"] in seen:
                bad.append(f"{rel[p]}: รหัส {f['รหัส']} ซ้ำ"); continue
            if not isinstance(f.get("ข้อความ"), str) or not f["ข้อความ"].strip():
                bad.append(f"{rel[p]} {f['รหัส']}: ช่อง ข้อความ ว่าง"); continue
            if f.get("ตรวจคำยก") not in CHECKS:
                bad.append(f"{rel[p]} {f['รหัส']}: ตรวจคำยก ต้องเป็นหนึ่งใน {' | '.join(CHECKS)} (ได้ {f.get('ตรวจคำยก')!r})"); continue
            if "ชนิด" in f and f["ชนิด"] not in KINDS:
                bad.append(f"{rel[p]} {f['รหัส']}: ชนิด ต้องเป็นหนึ่งใน {' | '.join(KINDS)} (ได้ {f.get('ชนิด')!r})"); continue
            s_id = f.get("แหล่ง") or ""
            src = srcs.get(s_id) if isinstance(srcs.get(s_id), dict) else {}
            if s_id and not src:
                bad.append(f"{rel[p]} {f['รหัส']}: แหล่ง {s_id} ไม่มีในทะเบียนแหล่งของไฟล์นี้"); continue
            seen.add(f["รหัส"])
            facts.append({**f, "ชุด": part, "_แหล่ง": {**src, "รหัส": s_id, "ชุด": part}})
    return facts, found, bad


def source_files(src: dict) -> list:
    """พาธขาเข้าของไฟล์ต้นฉบับของแหล่งหนึ่ง (ไฟล์ต้นฉบับ: ชื่อในชิ้น เช่น ต้นฉบับ/ต้นฉบับ-2-www.set.or.th.md)"""
    names = src.get("ไฟล์ต้นฉบับ") or []
    names = [names] if isinstance(names, str) else names
    return [p for n in names if isinstance(n, str) for p in inputs if rel[p] == n]


def src_name(f: dict) -> str:
    """ชื่อแหล่งแบบที่คนอ่านเข้าใจ: ชุด + รหัส + ผู้ออกเอกสาร (ถ้าเป็นชื่อสำนักข่าว ไม่เอ่ยชื่อ)"""
    s = f.get("_แหล่ง") or {}
    who = " ".join(str(s.get("ผู้ออกเอกสาร") or "").split())
    who = "เว็บข่าว (อ้างคนพูดจริงตามถ้อยคำ)" if outlet_in(who) else who
    return " · ".join(x for x in [f"{s.get('ชุด', '')} {s.get('รหัส', '')}".strip(), who] if x) or "ไม่ระบุแหล่ง"
facts, fact_files, fact_bad = read_facts(code, pick)
bad = list(fact_bad)
checks = {}
if check_file:
    try:
        checks = json.loads((job / check_file).read_text(encoding="utf-8-sig"))
        if not isinstance(checks, dict) or not all(isinstance(v, dict) for v in checks.values()):
            bad.append(f"{rel[check_file]} ต้องเป็น {{\"T1\": {{\"ผล\": …}}, …}}")
    except ValueError as e:
        bad.append(f"{rel[check_file]} ไม่ใช่ JSON ({e})")
core = None
if core_file:
    try:
        core = json.loads((job / core_file).read_text(encoding="utf-8-sig"))
        if not isinstance(core, dict) or not isinstance(core.get("แก่น"), str) or not core["แก่น"].strip():
            bad.append(f"{rel[core_file]} ต้องมีช่อง แก่น เป็นข้อความ")
    except ValueError as e:
        bad.append(f"{rel[core_file]} ไม่ใช่ JSON ({e})")
if bad:
    write(OUT, {"error": "ไฟล์ของชิ้นผิดรูป (ต้องแก้ที่กล่องที่เขียนไฟล์นั้น ไม่ใช่ให้ AI ตอบใหม่): " + " · ".join(bad[:8]), "retry": False})
    sys.exit(0)
missing = ([f"ผลเจาะ-{code}.md"] if not dig else []) + ([f"_ข้อเท็จจริงลำต้น-{code}.json"] if "ลำต้น" not in fact_files else []) \
    + ([f"_ผลตรวจตัวเลข-{code}.json"] if not check_file else []) + ([f"{NEWS_FILE.format(code)} (ข่าวต้นทาง)"] if not raw else [])
ids = [f["รหัส"] for f in facts]
by_id = {f["รหัส"]: f for f in facts}
raw_text = (job / raw).read_text(encoding="utf-8-sig") if raw else ""
NO_CHECK = {"ผล": "ตรวจไม่ได้", "ค่าที่ถูก": "", "คำยกต้นทาง": "", "ยืนยันคำยก": "ไม่ยืนยัน", "กติกาย้าย": "ผลตรวจตัวเลขไม่มีรหัสนี้"}
verdict = lambda k: {**NO_CHECK, **checks[k]} if k in checks else NO_CHECK  # noqa: E731


def why_not_pass(k: str) -> str:
    """"" เมื่อข้อนี้ลงกองที่ผ่านได้ · ไม่งั้นเหตุที่ต้องเป็น ใช้โดยมีเงื่อนไข"""
    f, v = by_id[k], verdict(k)
    if f.get("ชนิด", "ข้อเท็จจริง") != "ข้อเท็จจริง":
        return f"เป็น{f['ชนิด']} ต้องบอกว่าใครคิดหรือใครคาด"
    if v["ผล"] == "ไม่ตรง":
        return ""  # ใช้ค่าที่ถูกได้ (ผลตรวจยืนยันด้วยคำยกต้นทางแล้ว) ตรวจถ้อยคำแยกต่างหาก
    if v.get("ตัดสิน") == "หมายเหตุ":  # 6.1 ผู้ตรวจความหมาย (15 ธ.ค. 2569)
        return v.get("หมายเหตุ") or "อ่านต้นฉบับได้บางส่วน"
    if v["ผล"] == "ตรง" and v["ยืนยันคำยก"] != "ไม่ยืนยัน":  # คำยกตรงอย่างเดียวไม่พอ ต้องผ่านผู้ตรวจด้วย
        return ""
    return (f"คำยกเดิม {f['ตรวจคำยก']} และผลตรวจตัวเลข {v['ผล']}" + (f" ({v['กติกาย้าย']})" if v.get("กติกาย้าย") else "")
            + " จึงยังยืนยันกับต้นฉบับไม่ได้")


def src_url(p: str) -> str:
    m = re.search(r"^URL:\s*(\S+)", (job / p).read_text(encoding="utf-8-sig", errors="replace")[:3000], re.M)
    return m.group(1) if m else "ไม่ระบุ"


if stage == "before":
    seen, attach, big, used = set(), [], [], 0
    for p in sorted(inputs, key=lambda p: (in_src(p), in_old(p), rel[p].count("/"), len(rel[p]))):
        if p.endswith((".md", ".json", ".txt")) and sha[p] not in seen:
            seen.add(sha[p])
            size = (job / p).stat().st_size
            if in_src(p) and used + size > SRC_ATTACH_MAX:
                big.append(p); continue
            used += size; attach.append(p)
    print(f"ข่าว {code} · แนบให้ AI {len(attach)} ไฟล์ · รหัส {len(ids)} ({', '.join(fact_files) or 'ไม่มี'})"
          + (" · มีแก่นข่าว" if core else " · ไม่มีแก่นข่าว") + (f" · ขาด {', '.join(missing)} (จะพักงาน)" if missing else ""))
    lines = []
    for f in facts:
        v = verdict(f["รหัส"])
        why = why_not_pass(f["รหัส"])
        can = ("ตัดเพราะผิด หรือใช้ต่อด้วยค่าที่ถูก " + v["ค่าที่ถูก"]) if v["ผล"] == "ไม่ตรง" else \
            ("ใช้โดยมีเงื่อนไข เท่านั้น (" + why + ")") if why else ("ผ่าน หรือ ใช้โดยมีเงื่อนไข")
        lines.append(f"- {f['รหัส']} ({f['ชุด']}) · ชนิด {f.get('ชนิด', 'ไม่ระบุ')} · คำยกเดิม {f['ตรวจคำยก']} · ผลตรวจตัวเลข {v['ผล']} "
                     f"({v['ยืนยันคำยก']}) · กองที่ใช้ได้: {can}")
    prompt = ("ทุกรหัสต้องมีหนึ่งรายการในช่อง คัด กองที่ใช้ได้ของแต่ละรหัสตามกติกา:\n" + "\n".join(lines)) if facts else ""
    prompt += ("\nชิ้นนี้มีใบแก่นข่าวแล้ว: ช่อง แก่นข่าวสำรอง ใส่ \"\"" if core else
               "\nชิ้นนี้ไม่มีใบแก่นข่าว: เขียนแก่นข่าวหนึ่งถึงสองประโยคในช่อง แก่นข่าวสำรอง")
    if missing:
        prompt = (f"ขาเข้าขาด {', '.join(missing)} กติกาของกล่องจะพักงานข่าวนี้เอง ให้ตอบแบบฟอร์มสั้น ๆ "
                  "ช่องข้อความใส่ \"\" และรายการใส่ []")
    if big:
        prompt += ("\nไฟล์ต้นฉบับต่อไปนี้ยาวเกินงบแนบจึงไม่ได้แนบมา (กล่องนี้ไม่เปิดเว็บ ใช้ผลตรวจตัวเลขแทน): "
                   + " | ".join(f"{rel[p]} (URL {src_url(p)})" for p in big))
    write("_form_before.json", {"attach": attach, **({"prompt": prompt.strip()} if prompt.strip() else {})})
    sys.exit(0)

answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
r = answer["record"]
WEB_LINKS = False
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
if wrong:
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
s = lambda x: " ".join(str(x or "").split())  # noqa: E731
r_full, r_note, r_unquoted = [], {}, {}
r_nums = lambda t: {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", t)}  # noqa: E731


def thin(words: str, full: str) -> bool:
    """ถ้อยคำที่ให้นักเขียนใช้ ขาดเนื้อจากช่อง ข้อความ: เลขหาย สั้นกว่าครึ่ง หรือจบที่คำนำ"""
    return bool(r_nums(full) - r_nums(words)) or size(words) < .5 * size(full) or bool(re.search(r"(?:…|\.{3}|ว่า|ระบุ|รายงาน|กล่าว)$", words))


def twisted(x: dict) -> str:
    """R ที่เล่าเรื่องซึ่งผู้ตรวจ (6.1) พบว่าหน้าต้นทางบอกต่างไป → คำในหน้าต้นทาง · เทียบด้วยเนื้อเฉพาะของข้อที่ระงับ ไม่นับเนื้อที่ข้อผ่านมีอยู่แล้ว"""
    gram = lambda t: {t[k:k + 5] for k in range(len(t) - 4)}  # noqa: E731
    told = gram(flat(s(x.get("ข้อความ")) + s(x.get("ถ้อยคำที่ใช้ได้")))) | gram(flat(s(x.get("คำยก"))))
    kept = set().union(*(gram(flat(q["ประโยค"])) for q in qc.values()))
    for q in qc.values():
        own = gram(flat(q["เดิม"])) - kept if q.get("หน้าว่า") else set()
        if len(own) >= 12 and len(own & told) >= .35 * len(own):
            return q["หน้าว่า"]
    return ""


_qc = next((p for p in inputs if Path(p).name == f"_QC-{code}.json.เดิม"), None)
qc = json.loads((job / _qc).read_text(encoding="utf-8")) if _qc else {}  # นักเขียนไม่อ่านไฟล์นี้ (นามสกุล .เดิม)
size = lambda x: len(re.sub(r"\s+", "", str(x or "")))  # noqa: E731
nums = lambda x: re.findall(r"\d+(?:\.\d+)?", str(x or "").replace(",", ""))  # noqa: E731
problems = []
# --- ซ่อมจุดเล็กเอง (คุณTop 17 ธ.ค. 2569 "แก้เลย") · ส่วนนี้เฉพาะ 6.2 ไม่อยู่ในของกลางสาย v2
# เดิมพลาดจุดเดียว = ทิ้งทั้งคำตอบให้ AI ทำใหม่ทั้งหมด แล้ว AI ไปพลาดจุดอื่น ครบ 3 ครั้งพักงาน (4 ข่าวใน 6.3 · 12 ครั้ง · ราว 370,000 token
# ต่อข่าว) · ต้นไม้ยิ่งโต คำตอบยิ่งยาว ยิ่งพลาดสักจุด · จุดที่โปรแกรมตัดสินแทนได้โดยไม่ต้องเดา ให้โปรแกรมซ่อม ที่เหลือยังให้ตอบใหม่เหมือนเดิม
INDEX_NAMES = NOT_OUTLET  # ของกลาง (เดิมเขียนรายการเองที่นี่ เช้า 17 ธ.ค.)
LACK_MAX = 3  # ลืมคัดเกินนี้ = AI ข้ามงานจริง ให้ตอบใหม่
mend_log = []


def no_outlet(t):
    """ชื่อสำนักข่าวในข้อความ → ข่าวต้นทาง (เว้นชื่อดัชนี)"""
    keep = []
    t = INDEX_NAMES.sub(lambda m: keep.append(m.group(0)) or f"\x00{len(keep) - 1}\x00", str(t))
    t = _OUTLET.sub("ข่าวต้นทาง", t)
    return re.sub("\x00(\\d+)\x00", lambda m: keep[int(m.group(1))], t)


def outlet_name(t) -> str:
    return outlet_in(INDEX_NAMES.sub(" ", str(t or "")))


_named = 0
if isinstance(r.get("แก่นข่าวสำรอง"), str) and outlet_name(r["แก่นข่าวสำรอง"]):
    r["แก่นข่าวสำรอง"] = no_outlet(r["แก่นข่าวสำรอง"]); _named += 1
for _x, _flds in [(x, ("ถ้อยคำที่ใช้ได้", "เงื่อนไข", "เหตุผล")) for x in (r.get("คัด") or []) if isinstance(x, dict)] + \
        [(x, ("ข้อความ", "ผู้พูด", "ถ้อยคำที่ใช้ได้", "เงื่อนไข")) for x in (r.get("ข่าวต้นทาง") or []) if isinstance(x, dict)]:
    for _f in _flds:
        if isinstance(_x.get(_f), str) and outlet_name(_x[_f]):
            _x[_f] = no_outlet(_x[_f]); _named += 1
if isinstance(r.get("ช่องว่างที่ห้ามเขียนเกิน"), list):
    for _i, _g in enumerate(r["ช่องว่างที่ห้ามเขียนเกิน"]):
        if isinstance(_g, str) and outlet_name(_g):
            r["ช่องว่างที่ห้ามเขียนเกิน"][_i] = no_outlet(_g); _named += 1
if _named:
    mend_log.append(f"ชื่อสำนักข่าว → ข่าวต้นทาง {_named} ช่อง")
# --- จบส่วนซ่อม (ส่วนรหัสซ้ำ ลืมคัด และคำยก R อยู่ตรงที่ตรวจแต่ละเรื่อง)
picks = [x for x in (r.get("คัด") or []) if isinstance(x, dict)]
news = [x for x in (r.get("ข่าวต้นทาง") or []) if isinstance(x, dict)]
gaps = [s(x) for x in (r.get("ช่องว่างที่ห้ามเขียนเกิน") or []) if s(x)]
decided = {}  # รหัส → (กอง, ถ้อยคำ, เงื่อนไข, เหตุผล, เหตุที่กติกาย้าย)
if not missing:
    if answer.get("port") != PASS:
        problems.append(f"port ต้องเป็น {PASS} ข่าวที่มาถึงต้องทำ ข้อที่ขัดกันใส่ในช่อง ช่องว่างที่ห้ามเขียนเกิน")
    # รหัสซ้ำ (ซ่อมเอง): เก็บรายการที่ระวังกว่า ตัดเพราะผิด > ใช้โดยมีเงื่อนไข > ผ่าน · ข่าว 99485b4731 ต้นไม้ 40 รหัส AI เขียนกลุ่มกิ่งซ้ำ 8–17 รหัส
    careful = {"ตัดเพราะผิด": 0, "ใช้โดยมีเงื่อนไข": 1, "ผ่าน": 2}
    got = [s(x.get("รหัส")) for x in picks]
    dup = sorted({k for k in got if got.count(k) > 1})
    one = {}
    for x in picks:
        k = s(x.get("รหัส"))
        if k not in one or careful.get(x.get("กอง"), 3) < careful.get(one[k].get("กอง"), 3):
            one[k] = x
    picks = list(one.values())
    if dup:
        mend_log.append(f"รหัสซ้ำ {len(dup)} รหัส เก็บรายการที่ระวังกว่า")
    got = [s(x.get("รหัส")) for x in picks]
    lack = [k for k in ids if k not in got]
    if len(lack) > LACK_MAX:
        problems.append(f"ยังไม่ได้คัดรหัส {', '.join(lack[:12])} ทุกรหัสต้องมีกอง")
    elif lack:  # ลืมไม่กี่รหัส (ซ่อมเอง): ไม่ปล่อยผ่านเงียบ ๆ · ผลตรวจตัวเลขบอกว่าผิด = ตัด · ที่เหลือ = ใช้โดยมีเงื่อนไข ติดป้ายว่า บก. ไม่ได้ตัดสิน
        for k in lack:
            v = verdict(k)
            note = "บก.คัดหลักฐานไม่ได้ตัดสินข้อนี้ (โปรแกรมใส่) ใช้เฉพาะเมื่อจำเป็น และบอกที่มาให้ชัด"
            picks.append({"รหัส": k, "กอง": "ตัดเพราะผิด", "ถ้อยคำที่ใช้ได้": "", "เงื่อนไข": "",
                          "เหตุผล": f"ผลตรวจตัวเลขยืนยันว่าไม่ตรง ค่าที่ถูก {v['ค่าที่ถูก']} (โปรแกรมใส่ บก.คัดหลักฐานไม่ได้คัดข้อนี้)"}
                         if v["ผล"] == "ไม่ตรง" else {"รหัส": k, "กอง": "ใช้โดยมีเงื่อนไข", "ถ้อยคำที่ใช้ได้": "", "เงื่อนไข": note, "เหตุผล": note})
        mend_log.append(f"ลืมคัด {', '.join(lack)} โปรแกรมใส่กองให้")
    extra = [k for k in got if k not in by_id]
    if extra:
        problems.append(f"รหัส {', '.join(extra[:8])} ไม่มีในไฟล์ข้อเท็จจริง (รหัส R ใส่ในช่อง ข่าวต้นทาง)")
    for x in picks:
        k, pile = s(x.get("รหัส")), x.get("กอง")
        if k not in by_id:
            continue
        v, words, cond, reason = verdict(k), s(x.get("ถ้อยคำที่ใช้ได้")), s(x.get("เงื่อนไข")), s(x.get("เหตุผล"))
        if pile not in CHOICES:
            problems.append(f"{k}: กอง ต้องเป็นหนึ่งใน {' | '.join(CHOICES)}"); continue
        if pile == "ตัดเพราะผิด":
            if v["ผล"] != "ไม่ตรง":
                problems.append(f"{k}: ตัดได้เฉพาะข้อที่ผลตรวจตัวเลขยืนยันว่าไม่ตรง (ข้อนี้ผลตรวจ {v['ผล']}) "
                                "ให้จัดเป็น ใช้โดยมีเงื่อนไข พร้อมถ้อยคำที่ใช้ได้และเงื่อนไข")
            if size(reason) < 10:
                problems.append(f"{k}: ตัดเพราะผิด ต้องบอกเหตุผล (ผิดอะไร ค่าที่ถูกคืออะไร)")
            decided[k] = (pile, words, cond, reason, "")
            continue
        words = s(by_id[k]["ข้อความ"])  # ประโยคที่ 6.1 ตรวจแล้วคำต่อคำ · เดิม AI เขียนใหม่ทับ 53 จาก 59 ข้อ โดยไม่มีใครตรวจซ้ำ (15 ธ.ค. 2569)
        if size(words) < 10:
            problems.append(f"{k}: ถ้อยคำที่ใช้ได้ ว่างหรือสั้นเกินไป (เขียนประโยคที่นักเขียนใช้ได้ พร้อมคนพูดหรือผู้ออกเอกสาร)")
        if v["ผล"] == "ไม่ตรง" and [n for n in nums(v["ค่าที่ถูก"]) if n not in nums(words)]:
            problems.append(f"{k}: ผลตรวจตัวเลขยืนยันว่าค่าที่ถูกคือ {v['ค่าที่ถูก']} ถ้าจะใช้ต่อ ถ้อยคำต้องใช้ค่าที่ถูก ไม่งั้นให้ ตัดเพราะผิด")
        moved = ""
        if pile == "ผ่าน" and why_not_pass(k):
            pile, moved = "ใช้โดยมีเงื่อนไข", why_not_pass(k)
        elif pile == "ใช้โดยมีเงื่อนไข" and size(cond) < 5:
            problems.append(f"{k}: ใช้โดยมีเงื่อนไข ต้องบอกเงื่อนไข (สิ่งที่ผู้อ่านต้องรู้เมื่อใช้ข้อนี้)")
        if pile == "ผ่าน" and by_id[k]["ชุด"] != "ลำต้น":
            pile = "จากกิ่ง"
        decided[k] = (pile, words, cond, reason, moved)
    # รหัส R
    rids = [s(x.get("รหัส")) for x in news]
    if rids != [f"R{k}" for k in range(1, len(news) + 1)]:
        problems.append(f"รหัสในช่อง ข่าวต้นทาง ต้องเรียง R1, R2, R3 … ไม่ข้ามไม่ซ้ำ (ได้ {', '.join(rids) or 'ไม่มี'})")
    if not 1 <= len(news) <= R_MAX:
        problems.append(f"ช่อง ข่าวต้นทาง ต้องมี 1–{R_MAX} ข้อ (แกนข่าวจากข่าวต้นทาง: เกิดอะไรขึ้น ใครพูด ตัวเลขหลัก)")
    for x in news:
        k = s(x.get("รหัส"))
        if size(x.get("ข้อความ")) >= 10 and thin(s(x.get("ถ้อยคำที่ใช้ได้")), s(x["ข้อความ"])):
            x["ถ้อยคำที่ใช้ได้"] = s(x["ข้อความ"])
            r_full.append(k)
        if x.get("กอง") not in R_CHOICES:
            problems.append(f"{k}: กอง ต้องเป็น {' | '.join(R_CHOICES)}")
        if x.get("ชนิด") not in KINDS:
            problems.append(f"{k}: ชนิด ต้องเป็น {' | '.join(KINDS)}")
        for fld in ("ข้อความ", "ถ้อยคำที่ใช้ได้"):
            if size(x.get(fld)) < 10:
                problems.append(f"{k}: ช่อง {fld} ว่างหรือสั้นเกินไป")
        if size(x.get("ผู้พูด")) < 2 and x.get("ชนิด") == "ข้อเท็จจริง":
            x["ผู้พูด"] = "ข่าวต้นทางรายงาน (ไม่ได้ระบุคนพูด)"
        if size(x.get("ผู้พูด")) < 2:
            problems.append(f"{k}: ต้องบอกผู้พูด (คนพูดจริงหรือผู้ออกเอกสารที่ข่าวอ้าง)")
        gap = quote_gap(x.get("คำยก"), [raw_text])
        if gap and not quote_gap(x.get("คำยก"), [_OUTLET.sub(" ", raw_text)]):
            gap = ""  # ต่างจากต้นฉบับแค่ชื่อสำนักข่าวที่ AI ตัดออกเพราะกฎห้ามเอ่ย (ข่าว 9f63febc8d) = ตรง
        if gap:  # ซ่อมเอง: ตัดเฉพาะคำยก ข้อเท็จจริงยังอยู่แต่ลดเป็น ใช้โดยมีเงื่อนไข · ข้อเท็จจริงจากข่าวต้นทางยังต้องเหลือหนึ่งข้อ (ตรวจข้างล่าง)
            r_unquoted[k] = gap
            x["คำยก"] = ""
            x["กอง"] = "ใช้โดยมีเงื่อนไข"
            x["เงื่อนไข"] = "ประโยคที่ยกมาไม่ตรงข่าวต้นทาง (โปรแกรมตัดออก) เทียบกับข่าวต้นทางก่อนใช้" + (f" · {s(x.get('เงื่อนไข'))}" if s(x.get("เงื่อนไข")) else "")
            mend_log.append(f"{k} คำยกไม่ตรงต้นฉบับ ตัดคำยก ลดเป็นใช้โดยมีเงื่อนไข")
        if x.get("กอง") == "ใช้โดยมีเงื่อนไข" and size(x.get("เงื่อนไข")) < 5:
            problems.append(f"{k}: ใช้โดยมีเงื่อนไข ต้องบอกเงื่อนไข")
    # นับหลังกติกาย้ายความเห็นและคาดการณ์ไป ใช้โดยมีเงื่อนไข (r_pile ข้างล่าง): ถ้านับก่อนย้าย ข่าวที่ R ทุกข้อเป็นเป้าหรือคำคาดของผู้บริหาร
    # จะผ่านไปโดยหัวข้อ ข่าวต้นทางรายงาน ว่าง (เทสต์ทั้งสาย ชุด G 4 ธ.ค. 2569 ข่าว 12860144)
    if not any(x.get("กอง") == "ข่าวต้นทางรายงาน" and x.get("ชนิด") == "ข้อเท็จจริง" for x in news) and news:
        problems.append("ต้องมีรหัส R ชนิด ข้อเท็จจริง ในกอง ข่าวต้นทางรายงาน อย่างน้อยหนึ่งข้อ (ข่าวต้องมีแกนว่าเกิดอะไรขึ้นจากข่าวต้นทาง"
                        " · ความเห็นและคาดการณ์ กติกาย้ายไป ใช้โดยมีเงื่อนไข เสมอ จึงนับไม่ได้)")
    # ชื่อสำนักข่าว: ทุกอย่างที่ไปถึงนักเขียน
    for where, t in ([("แก่นข่าวสำรอง", r.get("แก่นข่าวสำรอง"))]
                     + [(f"{s(x.get('รหัส'))} {fld}", x.get(fld)) for x in picks for fld in ("ถ้อยคำที่ใช้ได้", "เงื่อนไข", "เหตุผล")]
                     + [(f"{s(x.get('รหัส'))} {fld}", x.get(fld)) for x in news for fld in ("ข้อความ", "ผู้พูด", "ถ้อยคำที่ใช้ได้", "เงื่อนไข")]
                     + [("ช่องว่างที่ห้ามเขียนเกิน", g) for g in gaps]):
        if outlet_name(t):
            problems.append(f"{where}: เอ่ยชื่อสำนักข่าว \"{outlet_name(t)}\" ให้อ้างคนพูดจริงหรือผู้ออกเอกสาร (ข่าวต้นทางเรียกว่า ข่าวต้นทาง)")
            break
    if core and s(r.get("แก่นข่าวสำรอง")):
        problems.append("ชิ้นนี้มีใบแก่นข่าวแล้ว ช่อง แก่นข่าวสำรอง ต้องเป็น \"\" (กติกาคัดแก่นข่าวจากใบแก่นข่าวเอง)")
    if not core and size(r.get("แก่นข่าวสำรอง")) < 20:
        problems.append("ชิ้นนี้ไม่มีใบแก่นข่าว ต้องเขียนแก่นข่าวหนึ่งถึงสองประโยคในช่อง แก่นข่าวสำรอง")
if problems:
    write("_form_result.json", {"error": " · ".join(problems[:12]) + (f" (และอีก {len(problems) - 12} ข้อ)" if len(problems) > 12 else ""),
                                "retry": True})
    sys.exit(0)

mine = f"ผลคัดหลักฐาน-{code}.md" if not missing else f"พักงาน-{code}.md"
piles_name, r_name = f"_หลักฐาน-{code}.json", f"_ข้อเท็จจริงข่าวต้นทาง-{code}.json"
files = []
for p in inputs:
    name = rel[p]
    if name in (mine, piles_name, r_name):
        name = f"แนบจากงานก่อน/{Path(name).stem}-ฉบับก่อนหน้า{Path(name).suffix}"
    files.append({"name": f"{code}/{name}", "from": p})
links = ["## ไฟล์ในแพ็ก", "",
         *([f"- ข่าวต้นทาง: [{rel[raw]}]({rel[raw]})"] if raw else []),
         *([f"- ผลเจาะ (ลำต้น): [{rel[dig]}]({rel[dig]})"] if dig else []),
         *([f"- ผลตรวจตัวเลข: [{rel[p]}]({rel[p]})" for p in [pick(rf"ผลตรวจตัวเลข-{code}\.md")] if p]),
         *([f"- ใบแก่นข่าว: [{rel[p]}]({rel[p]})" for p in [pick(rf"ใบแก่นข่าว-{code}\.md")] if p]),
         *([f"- รวมผลกิ่ง: [{rel[merge_file]}]({rel[merge_file]})"] if merge_file else []),
         *[f"- ข้อเท็จจริง{k} (โปรแกรมอ่าน): [{rel[p]}]({rel[p]})" for k, p in fact_files.items()],
         *([f"- กองของทุกรหัส (โปรแกรมอ่าน): [{piles_name}]({piles_name})", f"- รหัส R จากข่าวต้นทาง (โปรแกรมอ่าน): [{r_name}]({r_name})"]
           if not missing else []),
         *(["- ต้นฉบับจากเว็บ (ดึงตรงตัว ไม่ผ่าน AI): [ต้นฉบับ/](ต้นฉบับ/)"] if any(in_src(p) for p in inputs) else []), ""]
if missing:
    text = "\n".join([f"# พักงาน — {code}", "", "## เหตุผลที่พักงาน", "",
                      f"ขาเข้าขาด {', '.join(missing)} บก.คัดหลักฐานจึงคัดไม่ได้ ต้องส่งไฟล์ที่ขาดมาก่อน (กด ↻ หลังใส่ไฟล์ที่ขาด)", "", *links])
    files.append({"name": f"{code}/{mine}", "text": text})
    print(f"ข่าว {code} → พักงาน · ขาด {', '.join(missing)}")
    write("_form_result.json", {"port": PARK, "files": files})
    sys.exit(0)


def where_from(k: str) -> str:
    f, v = by_id[k], verdict(k)
    names = [rel[p] for p in source_files(f["_แหล่ง"])]
    return (f" · แหล่ง: {src_name(f)}" + (f" · ต้นฉบับ: {', '.join(names)}" if names else "")
            + f" · ตรวจ: คำยก{f['ตรวจคำยก']} / ตัวเลข{v['ผล']}" + (" (ใช้ค่าที่ถูกจากผลตรวจตัวเลข)" if v["ผล"] == "ไม่ตรง" else ""))


def line(k: str) -> str:
    pile, words, cond, reason, moved = decided[k]
    return (f"- **{k}** {words}" + (f" · เงื่อนไข: {cond}" if cond and pile == "ใช้โดยมีเงื่อนไข" else "")
            + (f" · เงื่อนไข (กติกาย้ายจากผ่าน): {moved}" if moved else "") + where_from(k))


def r_line(x: dict) -> str:
    return (f"- **{s(x.get('รหัส'))}** {s(x.get('ถ้อยคำที่ใช้ได้'))} · ผู้พูด: {s(x.get('ผู้พูด'))}"
            + (f" · เงื่อนไข: {s(x.get('เงื่อนไข'))}" if x.get("กอง") == "ใช้โดยมีเงื่อนไข" else "")
            + (f" · คำยกจากข่าวต้นทาง: “{s(x.get('คำยก'))}”" if s(x.get("คำยก")) else " · ไม่มีคำยก (ประโยคที่ยกมาไม่ตรงข่าวต้นทาง)"))


of = lambda pile: [k for k in ids if decided[k][0] == pile]  # noqa: E731
r_pile = {s(x.get("รหัส")): (x.get("กอง") if x.get("ชนิด") == "ข้อเท็จจริง" else "ใช้โดยมีเงื่อนไข") for x in news}
r_moved = {s(x.get("รหัส")) for x in news if x.get("ชนิด") != "ข้อเท็จจริง" and x.get("กอง") != "ใช้โดยมีเงื่อนไข"}
for x in news:  # เรื่องที่ระงับกลับเข้ามาทางข่าวต้นทางได้ แต่ต้องบอกว่าเอกสารเขียนอย่างไร (ข่าว TRUE: สิทธิไถ่ถอนมีเฉพาะชุด 10 ปี ข่าวเขียนเหมือนทุกชุด)
    says = twisted(x)
    if says:
        k = s(x.get("รหัส"))
        r_note[k], r_pile[k] = says, "ใช้โดยมีเงื่อนไข"
        x["กอง"] = "ใช้โดยมีเงื่อนไข"
        x["เงื่อนไข"] = f"เอกสารต้นทางเขียนต่างจากข่าว ใช้ตามเอกสาร: “{says}”" + (f" · {s(x.get('เงื่อนไข'))}" if s(x.get("เงื่อนไข")) else "")
if core:
    exp = core.get("ผิดจากที่คาด") if isinstance(core.get("ผิดจากที่คาด"), dict) else {}
    core_lines = [f"- แก่น: {s(core['แก่น'])}", *([f"- เปลี่ยนอะไร: {s(core['เปลี่ยนอะไร'])}"] if s(core.get("เปลี่ยนอะไร")) else []),
                  *([f"- ให้ใคร: {s(core['ให้ใคร'])}"] if s(core.get("ให้ใคร")) else []),
                  *([f"- ผิดจากที่คาด: {s(exp.get('สถานะ'))}" + (" · ไม่มีหลักฐานว่าใครคาดอะไร ห้ามเขียนว่าเกินคาดหรือต่ำกว่าคาด"
                                                               if s(exp.get("สถานะ")) == "งดตอบ" else
                                                               f" · ใครคาด: {s(exp.get('ใครคาด'))} · คาดอะไร: {s(exp.get('คาดอะไร'))}")]
                    if s(exp.get("สถานะ")) else []),
                  f"- ที่มา: [{rel[core_file]}]({rel[core_file]})"]
else:
    core_lines = [f"- แก่น: {s(r.get('แก่นข่าวสำรอง'))}", "- ที่มา: ไม่มีใบแก่นข่าวในชิ้นนี้ บก.คัดหลักฐานเขียนแทน"]
branch_gaps = [f"- หัวข้อ {s(v.get('หัวข้อ')) or 'ไม่ระบุ'} ({k}): พบแล้วแต่ยังยืนยันกับหน้าต้นทางไม่ได้ ห้ามเขียนเป็นข้อเท็จจริง"
               for k, v in checks.items() if v.get("ตัดสิน") == "ระงับ"]
if merge_file:
    mt = (job / merge_file).read_text(encoding="utf-8-sig", errors="replace")
    for title in ("ช่องว่างที่ห้ามเขียนเกิน", "รอดูเมื่อถึงวัน"):
        m = re.search(rf"^#+[^\n]*{title}[^\n]*\n(.*?)(?=^#|\Z)", mt, re.M | re.S)
        branch_gaps += [f"{ln.strip()} (จากรวมผลกิ่ง · {title})" for ln in (m.group(1).splitlines() if m else []) if ln.strip().startswith("- ")]
groups = {}
for k in of("จากกิ่ง"):
    m = re.match(r"B(\d+)-", k)
    groups.setdefault(f"กิ่ง {m.group(1)}" if m else "ราคา", []).append(k)
cut_lines = [f"- **{k}** ข้อเท็จจริงเขียน \"{s(by_id[k]['ข้อความ'])[:200]}\" · ค่าที่ถูก: {verdict(k)['ค่าที่ถูก']} · คำยกต้นทาง: "
             f"“{s(verdict(k)['คำยกต้นทาง'])[:300]}” ({verdict(k)['ยืนยันคำยก']}) · เหตุผล: {decided[k][3]}" for k in of("ตัดเพราะผิด")]
cond = [line(k) for k in of("ใช้โดยมีเงื่อนไข")] + [r_line(x) + (" · (กติกาย้าย: เป็นความเห็นหรือคาดการณ์)" if s(x.get("รหัส")) in r_moved else "")
                                                   for x in news if r_pile[s(x.get("รหัส"))] == "ใช้โดยมีเงื่อนไข"]
text = "\n".join([f"# ผลคัดหลักฐาน v2 — {code}", "",
                  "## แก่นข่าว", "", *core_lines, "",
                  "## ผ่าน", "", *([line(k) for k in of("ผ่าน")] or ["- ไม่มีข้อจากลำต้นที่ผ่านโดยไม่มีเงื่อนไข"]), "",
                  "## ข่าวต้นทางรายงาน", "", "อ้างคนพูดจริงตามช่อง ผู้พูด ห้ามเอ่ยชื่อสำนักข่าว", "",
                  *([r_line(x) for x in news if r_pile[s(x.get("รหัส"))] == "ข่าวต้นทางรายงาน"]), "",
                  "## ใช้โดยมีเงื่อนไข", "", *(cond or ["- ไม่มี"]), "",
                  "## จากกิ่ง", "", *([y for g, ks in groups.items() for y in [f"{g}:", *[line(k) for k in ks]]]
                                      or ["- ไม่มีข้อเท็จจริงใหม่จากกิ่งที่ผ่าน (กิ่งไม่ได้ค้นเพิ่ม หรือไม่มีไฟล์กิ่ง)"]), "",
                  "## ตัดเพราะผิด", "", *(cut_lines or ["- ไม่มี"]), "",
                  "## ช่องว่างที่ห้ามเขียนเกิน", "", *([f"- {g}" for g in gaps] + branch_gaps or ["- ไม่ได้บันทึกช่องว่าง"]), "",
                  *links])
piles = {**{k: decided[k][0] for k in ids}, **r_pile}
assert all(v in PILES for v in piles.values())
r_doc = {"ข่าว": code, "แหล่ง": {"S1": {"url": NEWS_LINK,
                                       "ผู้ออกเอกสาร": "ข่าวต้นทาง (ไม่เอ่ยชื่อ)", "ชื่อเอกสาร": s((re.search(r"^- หัวข้อข่าว:\s*(.+)$", raw_text, re.M) or [None, ""])[1]),
                                       "วันที่เผยแพร่": s((re.search(r"^- เวลา:\s*(.+)$", raw_text, re.M) or [None, ""])[1]),
                                       "ไฟล์ต้นฉบับ": [rel[raw]]}},
         "ข้อเท็จจริง": [{"รหัส": s(x.get("รหัส")), "หัวข้อ": "เกิดอะไรขึ้น", "ข้อความ": s(x.get("ข้อความ")), "ผู้พูด": s(x.get("ผู้พูด")),
                         "แหล่ง": "S1", "คำยก": s(x.get("คำยก")), "ตรวจคำยก": "ไม่พบในต้นฉบับ" if s(x.get("รหัส")) in r_unquoted else "ตรง", "ชนิด": x.get("ชนิด"),
                         "ถ้อยคำที่ใช้ได้": s(x.get("ถ้อยคำที่ใช้ได้"))} for x in news]}
files.append({"name": f"{code}/{mine}", "text": text + "\n"})
files.append({"name": f"{code}/{piles_name}", "text": json.dumps(piles, ensure_ascii=False, indent=1) + "\n"})
files.append({"name": f"{code}/{r_name}", "text": json.dumps(r_doc, ensure_ascii=False, indent=1) + "\n"})
count = {p: sum(1 for v in piles.values() if v == p) for p in PILES}
print(f"ข่าว {code} → หลักฐาน · " + " · ".join(f"{p} {n}" for p, n in count.items())
      + f" · กติกาย้าย {sum(1 for k in ids if decided[k][4]) + len(r_moved)} · ถ้อยคำ R ที่เติมจากช่อง ข้อความ {len(r_full)} · R ที่เอกสารเขียนต่าง {len(r_note)} · ส่ง {len(files)} ไฟล์"
      + (f" · โปรแกรมซ่อมเอง: {' · '.join(mend_log)}" if mend_log else ""))
write("_form_result.json", {"port": PASS, "files": files})
