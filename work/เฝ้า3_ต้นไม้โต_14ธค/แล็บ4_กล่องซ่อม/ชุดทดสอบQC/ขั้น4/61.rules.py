"""กติกาของกล่อง "6.1 นักตรวจตัวเลข" (เฝ้า 3 · กรุ๊ป 6 · ตรวจตัวเลขและหลักฐาน v2 · AI คิดอย่างเดียว · เปิดเว็บได้)
สาย v2 (4 ธ.ค. 2569 · ชุด C) ทำตาม work/v2/สัญญาไฟล์.md ข้อ 2 และ "กรุ๊ป 6"

ANVIL รัน `python นักตรวจตัวเลข.rules.py before|after <โฟลเดอร์งาน>`
before: หาไฟล์ของข่าว (ชิ้นจากกรุ๊ป 5 กิ่ง) แนบไฟล์ข้อความที่ไม่ซ้ำกันให้ AI อ่าน (ต้นฉบับ/ แนบเท่าที่พองบ) และบอกรหัสที่ต้องตรวจ
after:  ตรวจคำตอบ แล้วทำชิ้นงานเป็นโฟลเดอร์ <id>/ ส่งทาง ตรวจแล้ว (ไป 6.2) หรือ พักงาน (ไป 6.3)
    <id>/<ทุกไฟล์ขาเข้า>                 ชื่อ โฟลเดอร์ และเนื้อหาเดิมทุกไบต์ (from) · ไม่จัดโฟลเดอร์ใหม่ (สัญญาไฟล์ข้อ 1.2)
    <id>/ผลตรวจตัวเลข-<id>.md            ตารางผลตรวจรายรหัส (คนอ่าน)
    <id>/_ผลตรวจตัวเลข-<id>.json         {"T3": {"ผล", "ค่าที่ถูก", "คำยกต้นทาง", "ตำแหน่งต้นทาง", "ยืนยันคำยก", "กติกาย้าย"}, ...}
รหัสที่ตรวจ: ทุกรหัสใน _ข้อเท็จจริงลำต้น (T) _ข้อเท็จจริงกิ่ง (B) _ราคา (P) · ไฟล์กิ่งและราคาไม่มีก็ได้ (ไม่มีกิ่งให้ค้น)
ยืนยันคำยก (กติกาใส่เอง): คำยกต้นทางที่ AI คัดมา อยู่ในไฟล์ ต้นฉบับ/ ของชิ้น (พบในไฟล์) · หรือ AI อ้างหน้าเว็บที่เครื่องมือ
    เปิดอ่านจริง (หน้าเว็บที่เปิด) · ไม่งั้น ไม่ยืนยัน
กติกาย้ายผล (ไม่ให้ 6.2 ตัดข้อที่ไม่ได้ผิดจริง และไม่ให้ค่าผิดกลายเป็นค่าที่ใช้):
    "ไม่ตรง" ที่คำยกต้นทางไม่ยืนยัน · ที่อ้างหน้าเว็บเดียวกับแหล่งของข้อนั้นโดยไม่มีในไฟล์ · หรือค่าที่ถูกไม่อยู่ในคำยกต้นทาง → "ตรวจไม่ได้"
    "ตรง" ของข้อที่คำยกเดิมไม่พบในต้นฉบับ แต่คำยกต้นทางของ 6.1 ก็ยืนยันไม่ได้ → "ตรวจไม่ได้"
พักงานเฉพาะเมื่อไม่มีผลเจาะหรือ _ข้อเท็จจริงลำต้น หรือไม่มีข่าวต้นทาง (กติกาตัดสินเอง) · ไฟล์ข้อเท็จจริงผิดรูป = หยุด ไม่ลองซ้ำ
ข่าวมาจากเว็บไหนก็ได้: รหัสข่าวอ่านจาก _คัดข่าว-<id>.json (ไม่มีหรือผิดรูป = หยุด ไม่ลองซ้ำ) · ใบข่าว = ข่าวต้นทาง-<id>.md
คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไรเป็นภาษาไทย
"""
import hashlib
import json
import re
import sys
from pathlib import Path

PASS, PARK = "ตรวจแล้ว", "พักงาน"
RESULTS = ["ตรง", "ไม่ตรง", "ตรวจไม่ได้"]
SRC_ATTACH_MAX = 450_000  # ไบต์รวมของไฟล์ที่แนบ: ต้นฉบับ/ แนบเท่าที่พอ (งบแนบของโหมดแบบฟอร์มคือ 600 KB เกินแล้วงานตกทันที)
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


OUT = "_form_before.json" if stage == "before" else "_form_result.json"
if not (caps.get("form_result_folders") and caps.get("form_result_from") and caps.get("form_web_search")):
    write(OUT, {"error": "เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ค้นเว็บในโหมดนี้หรือส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้) · อัปเดต ANVIL ของเครื่องนี้ก่อน "
                         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", "retry": False})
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


def outlet_in(t) -> str:
    """ชื่อสำนักข่าวตัวแรกที่เจอในข้อความ หรือ "" """
    m = _OUTLET.search(str(t or ""))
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
if fact_bad:
    write(OUT, {"error": "ไฟล์ข้อเท็จจริงของชิ้นผิดรูป (ต้องแก้ที่กล่องที่เขียนไฟล์นั้น ไม่ใช่ให้ AI ตอบใหม่): " + " · ".join(fact_bad[:8]),
                "retry": False})
    sys.exit(0)
missing = ([f"ผลเจาะ-{code}.md"] if not dig else []) + ([f"_ข้อเท็จจริงลำต้น-{code}.json"] if "ลำต้น" not in fact_files else []) \
    + ([f"{NEWS_FILE.format(code)} (ข่าวต้นทาง)"] if not raw else [])
ids = [f["รหัส"] for f in facts]
by_id = {f["รหัส"]: f for f in facts}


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
    print(f"ข่าว {code} · ขาเข้า {len(inputs)} ไฟล์ · แนบให้ AI {len(attach)} ไฟล์ · รหัสที่ต้องตรวจ {len(ids)} ({', '.join(fact_files) or 'ไม่มีไฟล์ข้อเท็จจริง'})"
          + (f" · ขาด {', '.join(missing)} (จะพักงาน)" if missing else ""))
    lines = []
    for f in facts:
        files = [rel[p] for p in source_files(f["_แหล่ง"])]
        lines.append(f"- {f['รหัส']} · ตรวจคำยกเดิม: {f['ตรวจคำยก']} · แหล่ง: {src_name(f)} · ต้นฉบับ: {', '.join(files) or 'ไม่มี'}"
                     f" · {' '.join(f['ข้อความ'].split())[:160]}")
    prompt = ("รหัสที่ต้องตรวจ ตอบหนึ่งแถวต่อหนึ่งรหัส ครบทุกรหัส ไม่เพิ่มรหัสใหม่ (ตรวจกับไฟล์ต้นฉบับก่อน ข้อที่ตรวจคำยกเดิมไม่ใช่ ตรง ต้องคัดคำยกต้นทางเอง):\n"
              + "\n".join(lines)) if facts else ""
    if missing:
        prompt = (f"ขาเข้าขาด {', '.join(missing)} กติกาของกล่องจะพักงานข่าวนี้เอง ให้ตอบแบบฟอร์มสั้น ๆ ไม่ต้องค้นเว็บ "
                  "ผลตรวจใส่ [] ข้อสรุปเขียนว่าขาดอะไร")
    if big:
        prompt += ("\nไฟล์ต้นฉบับต่อไปนี้ยาวเกินงบแนบจึงไม่ได้แนบมา ถ้าต้องใช้ ให้เปิดหน้าเว็บตาม URL แทน: "
                   + " | ".join(f"{rel[p]} (URL {src_url(p)})" for p in big))
    write("_form_before.json", {"attach": attach, **({"prompt": prompt} if prompt else {})})
    sys.exit(0)

answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
r = answer["record"]
WEB_LINKS = True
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
size = lambda x: len(re.sub(r"\s+", "", str(x or "")))  # noqa: E731
nums = lambda x: re.findall(r"\d+(?:\.\d+)?", str(x or "").replace(",", ""))  # noqa: E731
opened = {plain(p["url"]) for p in pages if p.get("seen") == "เปิดอ่าน"}
src_texts = {rel[p]: (job / p).read_text(encoding="utf-8-sig", errors="replace") for p in inputs if in_src(p) and p.endswith((".md", ".txt"))}
rows = [x for x in (r.get("ผลตรวจ") or []) if isinstance(x, dict)]
problems = []
if not missing:
    got = [s(x.get("รหัส")) for x in rows]
    dup = sorted({k for k in got if got.count(k) > 1})
    if dup:
        problems.append(f"รหัส {', '.join(dup)} ตอบซ้ำ ตอบรหัสละหนึ่งแถว")
    lack = [k for k in ids if k not in got]
    if lack:
        problems.append(f"ยังไม่ได้ตรวจรหัส {', '.join(lack[:12])} ต้องตอบครบทุกรหัส (ตรวจไม่ได้ก็ตอบ ตรวจไม่ได้ พร้อมเหตุผล)")
    extra = [k for k in got if k not in by_id]
    if extra:
        problems.append(f"รหัส {', '.join(extra[:8])} ไม่มีในไฟล์ข้อเท็จจริง ห้ามเพิ่มรหัสใหม่")
    for x in rows:
        k, res = s(x.get("รหัส")), x.get("ผล")
        if res not in RESULTS:
            problems.append(f"{k}: ผล ต้องเป็นหนึ่งใน {' | '.join(RESULTS)}"); continue
        if res in ("ตรง", "ไม่ตรง"):
            if size(x.get("คำยกต้นทาง")) < QUOTE_PART_MIN:
                problems.append(f"{k}: ผล {res} ต้องคัดคำยกต้นทางตรงตัวอย่างน้อย {QUOTE_PART_MIN} ตัวอักษร")
            if size(x.get("ตำแหน่งต้นทาง")) < 3:
                problems.append(f"{k}: ต้องบอกตำแหน่งต้นทาง (ไฟล์ ต้นฉบับ/… หรือ URL ที่เปิดจริง พร้อมหัวข้อ แถว หรือหน้า)")
        if res == "ไม่ตรง" and size(x.get("ค่าที่ถูก")) < 1:
            problems.append(f"{k}: ผล ไม่ตรง ต้องบอกค่าที่ถูกตามต้นทาง")
        if res == "ตรวจไม่ได้" and size(x.get("หมายเหตุ")) < 5:
            problems.append(f"{k}: ผล ตรวจไม่ได้ ต้องบอกในหมายเหตุว่าขาดอะไรหรือเปิดหน้าไหนไม่ได้")
    if size(r.get("ข้อสรุป")) < 20:
        problems.append("ข้อสรุป ว่างหรือสั้นเกินไป")
if problems:
    write("_form_result.json", {"error": " · ".join(problems[:12]) + (f" (และอีก {len(problems) - 12} ข้อ)" if len(problems) > 12 else ""),
                                "retry": True})
    sys.exit(0)


def judge(x: dict) -> dict:
    """ผลของรหัสหนึ่งหลังกติกาตรวจคำยกต้นทาง: ผลที่ใช้ได้ + ยืนยันคำยก + เหตุที่ย้าย"""
    k, res = s(x.get("รหัส")), x.get("ผล")
    f = by_id[k]
    quote, where = s(x.get("คำยกต้นทาง")), s(x.get("ตำแหน่งต้นทาง"))
    own = {plain(s(f["_แหล่ง"].get("url")))} - {""}
    urls = [plain(u.rstrip(".,;:")) for u in LINK.findall(where)]
    proof = ""
    if quote and src_texts and not quote_gap(quote, list(src_texts.values())):
        proof = "พบในไฟล์"
    elif any(u in opened and u not in own for u in urls):
        proof = "หน้าเว็บที่เปิด"
    moved = ""
    if res == "ไม่ตรง":
        if not proof:
            moved = ("อ้างหน้าเดียวกับแหล่งของข้อนี้ แต่คำยกต้นทางไม่อยู่ในไฟล์ต้นฉบับ (อ่านหน้าเดียวกันได้ไม่ตรงกัน)"
                     if any(u in own for u in urls) else "คำยกต้นทางไม่พบในไฟล์ต้นฉบับ และไม่ได้อ้างหน้าเว็บที่เครื่องมือเปิดอ่าน")
        elif [n for n in nums(x.get("ค่าที่ถูก")) if n not in nums(quote)]:
            moved = "ค่าที่ถูกไม่อยู่ในคำยกต้นทางที่คัดมา"
    elif res == "ตรง" and f["ตรวจคำยก"] != "ตรง" and not proof:
        moved = f"คำยกเดิมของข้อนี้ {f['ตรวจคำยก']} และคำยกต้นทางที่ 6.1 คัดมาก็ยืนยันไม่ได้"
    return {"ผล": "ตรวจไม่ได้" if moved else res, "ค่าที่ถูก": s(x.get("ค่าที่ถูก")), "คำยกต้นทาง": quote, "ตำแหน่งต้นทาง": where,
            "ยืนยันคำยก": proof or "ไม่ยืนยัน", "ผลของ AI": res, "กติกาย้าย": moved, "วิธีตรวจ": s(x.get("วิธีตรวจ")),
            "หมายเหตุ": s(x.get("หมายเหตุ"))}


verdict = {s(x.get("รหัส")): judge(x) for x in rows} if not missing else {}
mine = f"ผลตรวจตัวเลข-{code}.md" if not missing else f"พักงาน-{code}.md"
json_name = f"_ผลตรวจตัวเลข-{code}.json"
files = []
for p in inputs:
    name = rel[p]
    if name in (mine, json_name):
        name = f"แนบจากงานก่อน/{Path(name).stem}-ฉบับก่อนหน้า{Path(name).suffix}"
    files.append({"name": f"{code}/{name}", "from": p})
cell = lambda x: s(x).replace("|", "/") or "-"  # noqa: E731
links = ["## ไฟล์ในแพ็ก", "",
         *([f"- ข่าวต้นทาง: [{rel[raw]}]({rel[raw]})"] if raw else []),
         *([f"- ผลเจาะ: [{rel[dig]}]({rel[dig]})"] if dig else []),
         *[f"- ข้อเท็จจริง{k}: [{rel[p]}]({rel[p]})" for k, p in fact_files.items()],
         *([f"- ผลตรวจรายรหัสสำหรับโปรแกรม: [{json_name}]({json_name})"] if not missing else []),
         *(["- ต้นฉบับจากเว็บ (ดึงตรงตัว ไม่ผ่าน AI): [ต้นฉบับ/](ต้นฉบับ/)"] if src_texts else []), ""]
if missing:
    text = "\n".join([f"# พักงาน — {code}", "", "## เหตุผลที่พักงาน", "",
                      f"ขาเข้าขาด {', '.join(missing)} นักตรวจตัวเลขจึงตรวจไม่ได้ ต้องส่งไฟล์ที่ขาดมาก่อน (กด ↻ หลังใส่ไฟล์ที่ขาด)", "", *links])
    files.append({"name": f"{code}/{mine}", "text": text})
    print(f"ข่าว {code} → พักงาน · ขาด {', '.join(missing)}")
    write("_form_result.json", {"port": PARK, "files": files})
    sys.exit(0)
tally = {k: sum(1 for v in verdict.values() if v["ผล"] == k) for k in RESULTS}
table = ["| รหัส | ข้อความ | ตรวจคำยกเดิม | ผล | ค่าที่ถูก | ตำแหน่งต้นทาง | ยืนยันคำยก | หมายเหตุ |", "|---|---|---|---|---|---|---|---|"]
for k in ids:
    v, f = verdict[k], by_id[k]
    note = " · ".join(x for x in [v["หมายเหตุ"], f"กติกาย้ายจาก {v['ผลของ AI']}: {v['กติกาย้าย']}" if v["กติกาย้าย"] else ""] if x)
    table.append(f"| {k} | {cell(f['ข้อความ'])[:200]} | {f['ตรวจคำยก']} | {v['ผล']} | {cell(v['ค่าที่ถูก'])} | {cell(v['ตำแหน่งต้นทาง'])[:200]} | "
                 f"{v['ยืนยันคำยก']} | {cell(note)} |")
wrong = [k for k in ids if verdict[k]["ผล"] == "ไม่ตรง"]
per_part = ", ".join(f"{part} {sum(1 for f in facts if f['ชุด'] == part)}" for part in fact_files)
moved = [k for k in ids if verdict[k]["กติกาย้าย"]]
text = "\n".join([f"# ผลตรวจตัวเลข v2 — {code}", "",
                  f"- รหัสข่าว: {code}", f"- ตรวจ {len(ids)} รหัส ({per_part})",
                  f"- ผล: ตรง {tally['ตรง']} · ไม่ตรง {tally['ไม่ตรง']} · ตรวจไม่ได้ {tally['ตรวจไม่ได้']} · กติกาย้าย {len(moved)}", "",
                  "## ผลตรวจรายรหัส", "", *table, "",
                  "## ข้อที่ไม่ตรง (ยืนยันด้วยคำยกต้นทาง)", "",
                  *([f"- {k}: ข้อเท็จจริงเขียน \"{s(by_id[k]['ข้อความ'])[:160]}\" · ค่าที่ถูก {verdict[k]['ค่าที่ถูก']} · {verdict[k]['ตำแหน่งต้นทาง'][:200]}"
                     f" · คำยกต้นทาง: “{verdict[k]['คำยกต้นทาง'][:300]}” ({verdict[k]['ยืนยันคำยก']})" for k in wrong] or ["- ไม่มี"]), "",
                  "## ข้อที่ตรวจไม่ได้", "",
                  *([f"- {k}: {verdict[k]['หมายเหตุ'] or verdict[k]['กติกาย้าย']}" + (f" (กติกาย้ายจาก {verdict[k]['ผลของ AI']}: {verdict[k]['กติกาย้าย']})"
                                                                                   if verdict[k]["กติกาย้าย"] else "")
                     for k in ids if verdict[k]["ผล"] == "ตรวจไม่ได้"] or ["- ไม่มี"]), "",
                  "## ข้อสรุป", "", (r.get("ข้อสรุป") or "").strip(), "", *links])
doc = {k: {f: verdict[k][f] for f in ("ผล", "ค่าที่ถูก", "คำยกต้นทาง", "ตำแหน่งต้นทาง", "ยืนยันคำยก", "กติกาย้าย")} for k in ids}
files.append({"name": f"{code}/{mine}", "text": text + "\n"})
files.append({"name": f"{code}/{json_name}", "text": json.dumps(doc, ensure_ascii=False, indent=1) + "\n"})
print(f"ข่าว {code} → ตรวจแล้ว · {len(ids)} รหัส · ตรง {tally['ตรง']} · ไม่ตรง {tally['ไม่ตรง']} · ตรวจไม่ได้ {tally['ตรวจไม่ได้']} "
      f"(กติกาย้าย {len(moved)}) · ส่ง {len(files)} ไฟล์")
write("_form_result.json", {"port": PASS, "files": files})
