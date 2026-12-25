"""กติกาของลำต้นย่อย (ขั้น 3.5 · 7 ธ.ค. 2569 · แบบ: work/เฝ้า3_ลำต้น_6ธค/แบบขั้น3.5_ย่อยนักเจาะ.md) · ไฟล์เดียวใช้ 3 ขั้น 13 กล่อง
ย่อยนักเจาะลำต้นที่ทำทุกอย่างในครั้งเดียว (ค้นเว็บ + อ่าน + ยกคำ + เขียน 6 ส่วน + ทะเบียนแหล่ง) เป็น 3 ขั้น ตามหลัก "หายาก ตรวจง่าย"
(work/เฝ้า123_วางทฤษฎี_5ธค/แผนลงผัง.md): AI หา โปรแกรมตรวจและตัดสิน · ผิดแบบกลไก โปรแกรมตัดเอง ไม่ตีกลับให้ตอบใหม่ทั้งก้อน

ขั้นของกล่องอ่านจากชื่อกล่อง (คำใดคำหนึ่งต้องอยู่ในชื่อ):
  ก. "3.x นักค้น · <หมวด>" (11 กล่อง · ค้นเว็บได้ · คู่มือของหมวด) AI ตอบแค่ subcat + แหล่ง ≤ 8 + สมุดคิดสั้นๆ
     โปรแกรม: ตรวจ/ซ่อมลิงก์ (ของเดิมของนักเจาะ) · ตัดแหล่งที่เป็นตัวข่าวเอง ซ้ำ หรือเกินเพดาน (ตัดเอง ไม่ตีกลับ)
     · ดึงทุกหน้าด้วยตัวดึงเดิมของนักเจาะ เขียน <id>/ต้นฉบับ/... · หน้าที่ดึงไม่ได้ตัดทิ้งตรงนี้ AI ขั้นต่อไปไม่เคยเห็น
     · ดึงได้ 0 หน้า: ครั้งแรก = ให้ AI ค้นใหม่ (บอกว่าหน้าไหนเปิดไม่ได้เพราะอะไร) · ครั้งที่ 2 ขึ้นไป = ทาง ยืนยันไม่ได้
     · รอบค้นเพิ่ม (ชิ้นมี _ค้นเพิ่ม-<id>.json จากด่านยืนยันเหตุการณ์): ≤ MORE_SRC_MAX แหล่งใหม่ เลข S ต่อจากของเดิม ไม่รับลิงก์ที่มีแล้ว
       ของเดิมอยู่ในชิ้นครบ โปรแกรมรวมทะเบียนเอง (แหล่งใหม่ติด "รอบ": 2) · ดึงหน้าใหม่ไม่ได้เลย = ไปต่อด้วยของเดิม ไม่ถามซ้ำ ไม่จอด
     ทางออก: ผลค้น · ยืนยันไม่ได้ · พักงาน
  ข. "3.20 คนยกคำ" (กล่องเดียวทุกหมวด · ไม่ออกเน็ต) อ่านหน้าที่ขั้น ก ดึงมา (แนบเป็นไฟล์) แล้วตอบข้อเท็จจริง T พร้อมคำยก
     โปรแกรม: หาคำยกในหน้าที่แนบให้ AI เห็นจริงของแหล่งนั้น (quote_gap ของกลางสาย v2) · ไม่พบ ชื่อสำนักข่าว ยาวเกิน ฯลฯ = ตัดข้อนั้น
     ไม่ตีกลับ · ด่านกลาง: เหลือ 0 ข้อ = ทาง ยืนยันไม่ได้ (ทาง ก) · ทาง ข (มีข้อ "เกิดอะไรขึ้น" ที่ผ่าน) จดไว้ใน note
     ทางออก: ยกคำแล้ว · ยืนยันไม่ได้ · พักงาน
  ข2. "3.22 ด่านยืนยันเหตุการณ์" (กล่องเดียวทุกหมวด · ไม่ออกเน็ต · แผนแก้ลำต้น 4) AI ตอบคำถามปิดข้อเดียว: ข้อเท็จจริงข้อไหนยืนยัน
     เหตุการณ์หลักของข่าว (หัวข่าว + ข้อ 1 ของ "สิ่งที่ต้องยืนยันจากต้นทาง" ในใบงาน) · โปรแกรมตัดสินทาง: มี = ไปเขียน
     · ไม่มี ครั้งแรก = ค้นเพิ่ม (ท่อย้อนไป ⑂ แยกหมวด → นักค้นหมวดเดิม · ใบสั่ง _ค้นเพิ่ม-<id>.json) · ไม่มี หลังค้นเพิ่มแล้ว = ไปเขียนพร้อมบันทึก
     รอบค้นเพิ่ม: นักค้นหาเฉพาะหน้าที่ยืนยันเหตุการณ์ (≤ 3 แหล่ง เลข S ต่อจากของเดิม) · คนยกคำอ่านเฉพาะหน้าใหม่ · โปรแกรมรวมของเดิมเอง
     ทางออก: ไปเขียน · ค้นเพิ่ม · พักงาน
  ค. "3.21 คนเขียนลำต้น" (กล่องเดียวทุกหมวด · ไม่ออกเน็ต) เห็นแค่ใบงาน ข่าวต้นทาง และรายการข้อเท็จจริงที่ผ่านแล้ว
     โปรแกรม: ข้ออ้างที่พิงรหัสที่ไม่มี = ตัด (drop_claims) · ชื่อสำนักข่าว = ตัดท่อน (cut_outlets) · ส่วนที่สั้นเกิน = ข้อความแจ้ง ไม่ตีกลับ
     แล้วเขียน ผลเจาะ-<id>.md + _ข้อเท็จจริงลำต้น-<id>.json ตามสัญญาไฟล์เดิมของนักเจาะทุกตัวอักษร (กล่องหลังลำต้นไม่ต้องแก้)
     ข้อเท็จจริงที่เนื้อหาไม่ได้อ้าง เก็บไว้ในไฟล์ (ไม่ตัด) · แหล่งที่ไม่มีข้อเท็จจริงเหลือ ไม่ส่งต่อ (เหมือนนักเจาะเดิม)
     ทางออก: ผลเจาะ · พักงาน

ไฟล์ระหว่างขั้น (อยู่ในชิ้นงานเดียวกัน <id>/ · ขั้น ค ไม่ส่งต่อ ชิ้นที่ออกจากลำต้นจึงมีไฟล์ชุดเดิมของนักเจาะ):
  _แหล่งลำต้น-<id>.json     (ขั้น ก) หมวด subcat แหล่งที่ดึงได้ + ไฟล์ต้นฉบับ · แหล่งที่ดึงไม่ได้ + เหตุ · สมุดคิด · สิ่งที่ซ่อม
  _ข้อเท็จจริงคัด-<id>.json  (ขั้น ข) ข้อเท็จจริงที่คำยกตรง (รหัส T) · ข้อที่ตัดพร้อมเหตุ · คำยกที่โปรแกรมซ่อม (เดิม/ใหม่) · ผลด่านกลาง
  _ด่านเหตุการณ์-<id>.json  (ขั้น ข2) ผลด่าน: ข้อที่ยืนยัน หรือยังขาดอะไร · ส่งไปค้นเพิ่มไหม
  _ค้นเพิ่ม-<id>.json       (ขั้น ข2 ครั้งแรกที่ไม่มีข้อยืนยัน) ใบสั่งค้นเพิ่ม · มีไฟล์นี้ = ค้นเพิ่มไปแล้ว ด่านไม่ส่งกลับอีก
ทำไมไฟล์เดียว: ของกลางสาย v2 (ตรวจคำยก ชื่อสำนักข่าว) รหัสข่าว ตัดข้ออ้าง และตัวเขียนไฟล์ ใช้ร่วมกันทั้ง 3 ขั้น
  แยกไฟล์ = ต้องลอกของกลางไป 3 ที่ แก้ที่เดียวแล้วอีกสองที่ไม่ตาม · ตัวดึงหน้าและตรวจลิงก์ใช้แค่ขั้น ก แต่อยู่ในไฟล์เดียวได้ไม่เสียอะไร
ส่วนที่ลอกจากนักเจาะ (../นักเจาะ/นักเจาะ.rules.py) ทุกบรรทัด: รหัสข่าวของชิ้น · ตรวจ/ซ่อมลิงก์ · ของกลางสาย v2 · ตัดข้ออ้าง
  · ตัวดึงหน้าเว็บ (FT_B64 · ดึงพร้อมกันใน FETCH_BUDGET วินาที) · ส่วนที่เขียนผลเจาะใหม่แต่คงหัวข้อและช่อง JSON เดิม
ANVIL รัน `python ลำต้นย่อย.rules.py before|after <โฟลเดอร์งาน>` (after มีเวลา 120 วินาที)
"""
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

PASS, PARK = "ผลเจาะ", "พักงาน"
UNCONFIRMED = "ยืนยันไม่ได้"  # ด่านกลาง (ขั้น 3 · 6 ธ.ค. 2569) → 📥 3.13 จอด · ยืนยันไม่ได้
FOUND, QUOTED = "ผลค้น", "ยกคำแล้ว"  # ทางออกของขั้น ก และ ข
TO_WRITE, ASK_MORE = "ไปเขียน", "ค้นเพิ่ม"  # ทางออกของขั้น ข2 (ด่านยืนยันเหตุการณ์ · แผนแก้ลำต้น 4)
SEARCH, QUOTE, WRITE, GATE = "นักค้น", "คนยกคำ", "คนเขียนลำต้น", "ด่านยืนยันเหตุการณ์"  # คำในชื่อกล่องที่บอกขั้น
PORTS = {SEARCH: [FOUND, UNCONFIRMED, PARK], QUOTE: [QUOTED, UNCONFIRMED, PARK], WRITE: [PASS, PARK], GATE: [TO_WRITE, ASK_MORE, PARK]}
MORE_SRC_MAX = 3  # แหล่งใหม่ของรอบค้นเพิ่ม (หาเฉพาะหน้าที่ยืนยันเหตุการณ์หลัก)
MORE_FACTS_MIN = 8  # ข้อใหม่ที่รอบค้นเพิ่มเก็บได้อย่างน้อย แม้ข้อเดิมเต็ม FACTS_MAX แล้ว (ข้อใหม่คือข้อที่ต้องการ)
CATS = {
    "central-bank": ["fed", "fomc", "fed-chair", "ecb", "boj", "boe", "pboc", "bot", "rba", "central-banks", "interest-rate"],
    "commodity": ["gold", "silver", "oil", "natural-gas", "opec", "copper", "agriculture", "energy"],
    "crypto": ["crypto", "bitcoin", "ethereum", "solana", "xrp", "altcoin", "usdt", "defi", "crypto-regulation"],
    "economic-data": ["cpi", "pce", "inflation", "gdp", "non-farm", "unemployment", "pmi", "retail-sales", "consumer-confidence", "trade-balance"],
    "economy": ["global-economy", "us-economy", "china-economy", "europe-economy", "japan-economy", "thailand-economy", "india-economy", "emerging-markets", "recession", "us-debt"],
    "forex": ["usd", "eur", "jpy", "gbp", "chf", "cad", "aud", "nzd", "thb", "cny", "sgd", "krw", "inr", "forex-market", "currency-war", "fx-intervention", "reserves"],
    "geopolitics": ["war", "trade-war", "us", "international"],
    "investment": ["investing", "funds", "etf", "bond", "forex-cfd"],
    "people": ["trump", "warren-buffett", "elon-musk", "jensen-huang", "sam-altman", "jamie-dimon", "larry-fink", "ray-dalio", "cathie-wood", "michael-saylor"],
    "stock-market": ["indices", "us-stocks", "nasdaq", "dow-jones", "sp500", "china-stocks", "hang-seng", "japan-stocks", "europe-stocks", "thai-stocks-news", "set-index", "india-stocks"],
    "stocks": ["earnings", "ipo", "mna", "dividend", "ai", "tech-stocks", "semiconductor", "ev", "energy-stocks", "banking-stocks"],
}
# ส่วนของผลเจาะ: ช่องในแบบฟอร์ม → หัวข้อในไฟล์ (สัญญาไฟล์ "กรุ๊ป 3" ทุกตัวอักษร) · หัวข้อของข้อเท็จจริง = ชื่อช่อง 5 ช่องหลังคำตอบสั้น
SECTIONS = {"คำตอบสั้น": "## คำตอบสั้น", "เกิดอะไรขึ้น": "## เกิดอะไรขึ้น (ยืนยันจากต้นทาง)", "ทำไม": "## ทำไม / เบื้องหลัง",
            "ตัวเลขเทียบ": "## ตัวเลขเทียบ", "ใครได้ใครเสีย": "## ใครได้ใครเสีย", "ต่อไปต้องจับตา": "## ต่อไปต้องจับตา"}
TOPICS = list(SECTIONS)[1:]
RUNG_FIELDS = ["รู้แล้ว", "จะถามต่อ", "เพราะ", "ไปดู", "เจอ"]
SRC_KINDS = ["ปฐมภูมิ", "ทุติยภูมิ", "ตติยภูมิ"]
FACTS_MAX = 25  # ข้อเท็จจริงที่ขั้น ข เก็บได้ (ข้อที่เกินตัดทิ้ง ไม่ตีกลับ)
SRC_MAX = 8  # แหล่งที่ดึงต้นฉบับได้ต่องาน (สัญญาไฟล์ "เพดานประมาณ 8 หน้า") · ขั้น ก เก็บ 8 แหล่งแรกที่ใช้ได้
SECTION_MIN = 40  # ตัวอักษรของแต่ละส่วน (ไม่รวมช่องว่าง) · สั้นกว่านี้ = ขั้น ค ใส่ข้อความแจ้งแทน (ไม่ตีกลับ)
FACTS_JSON_MAX = 64_000  # สัญญาไฟล์ข้อ 1.3: JSON เล็กกว่า 64 KB · ขั้น ข ตัดข้อท้าย ๆ จนพอดี
ELLIPSIS = re.compile(r"…|\.{3,}")  # ที่ตัดท่อนของคำยก (ท่อนของ quote_gap ใช้ตัวเดียวกัน)
# งบเนื้อหน้าเว็บที่ขั้น ข อ่าน (7 ธ.ค. 2569 · ใหม่ของลำต้นย่อย): ขั้น ข ต้องเห็นหน้าทั้งไฟล์ (คำยกตรวจกับสิ่งที่ AI เห็นจริง)
# แต่งบแนบของโหมดแบบฟอร์มคือ 600 KB และหน้า PDF ยาว ๆ กิน token มาก จึงตัดเนื้อแต่ละไฟล์ต้นฉบับที่ขั้น ก เขียน ให้รวมกันไม่เกิน
# PAGE_TOTAL (แบ่งกันแบบไฟล์เล็กได้ครบ ไฟล์ใหญ่ได้ส่วนที่เหลือเท่า ๆ กัน ไม่เกิน PAGE_MAX ต่อไฟล์) · ตัดที่ท้ายบรรทัด เนื้อที่เหลือยังตรงตัว
# ข้อที่อยู่ในส่วนที่ตัดทิ้ง = ขั้น ข ไม่เห็น ยกไม่ได้ (เสียข้อ ไม่ใช่เสียความถูก) · บรรทัด Note: ของไฟล์บอกว่าตัดไว้เท่าไร
PAGE_TOTAL = 420_000  # ไบต์ (UTF-8) ของเนื้อต้นฉบับทุกไฟล์ในชิ้น
PAGE_MAX = 90_000  # ไบต์ต่อไฟล์
QUOTE_ATTACH = 560_000  # ไบต์ที่ขั้น ข แนบรวม (ใบงาน ข่าวต้นทาง ต้นฉบับ) · ต่ำกว่างบ 600 KB ของ worker (ตัวอย่างและคู่มือไม่นับในงบนี้)
SHORT_NOTE = "นักเขียนลำต้นไม่ได้เขียนส่วนนี้ (ว่างหรือสั้นเกินไป) ดูข้อเท็จจริงที่ตรวจแล้วของส่วนนี้ด้านล่าง ถ้ามี"
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}
attempt = int(info.get("attempt") or 1)


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


OUT = "_form_before.json" if stage == "before" else "_form_result.json"
LABEL = str(info.get("box_label") or "")
_modes = [m for m in (SEARCH, QUOTE, WRITE, GATE) if m in LABEL]
if len(_modes) != 1:
    write(OUT, {"error": f"ชื่อกล่อง {LABEL!r} ต้องมีคำเดียวใน {SEARCH} · {QUOTE} · {GATE} · {WRITE} (บอกว่าเป็นขั้นไหนของลำต้นย่อย)",
                "retry": False})
    sys.exit(0)
MODE = _modes[0]
if not (caps.get("form_result_folders") and caps.get("form_result_from") and (MODE != SEARCH or caps.get("form_web_search"))):
    write(OUT, {"error": "เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ค้นเว็บในโหมดนี้หรือส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้) "
                         "· อัปเดต ANVIL ของเครื่องนี้ก่อน หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", "retry": False})
    sys.exit(0)
CAT = ""  # ขั้น ก: จากชื่อกล่อง · ขั้น ข ค: จาก _แหล่งลำต้น (อ่านหลังรู้รหัสข่าว)
if MODE == SEARCH:
    found = [t.strip() for t in LABEL.split("·") if t.strip() in CATS]
    if len(found) != 1:
        write(OUT, {"error": f"ชื่อกล่อง {LABEL!r} ต้องมีหมวดเดียวหลัง · จาก {', '.join(CATS)}", "retry": False})
        sys.exit(0)
    CAT = found[0]
# ---- ลอกจาก ../นักเจาะ/นักเจาะ.rules.py บรรทัด 87–164 ทุกตัวอักษร (6 ธ.ค. 2569) ----------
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
depth = lambda p: (rel[p].startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/")), rel[p].count("/"), len(rel[p]))  # noqa: E731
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
sheet = pick(rf"(?:ใบงาน|ใบงานตั้งประเด็น|ใบงาน-ตั้งประเด็น)-{code}\.md")
label_file = pick(rf"_หมวดเจาะ-{code}\.json")
missing = not raw and not sheet
sheet_text = (job / sheet).read_text(encoding="utf-8-sig") if sheet else ""
raw_text = (job / raw).read_text(encoding="utf-8-sig") if raw else ""
v3 = bool(re.search(r"^## คำถามลำต้น", sheet_text, re.M))


def section(text: str, title: str) -> str:
    m = re.search(rf"^## {re.escape(title)}[^\n]*\n+(.+?)(?=\n## |\Z)", text, re.M | re.S)
    return " ".join(m.group(1).split()) if m else ""
# ---- จบส่วนที่ลอก (บรรทัด 87–164) ----------


# ---- ของกล่องนี้ (ลำต้นย่อย) · ชื่อไฟล์ระหว่างขั้น
REG_NAME = f"_แหล่งลำต้น-{code}.json"
CUT_NAME = f"_ข้อเท็จจริงคัด-{code}.json"
DIG_NAME, FACTS_NAME = f"ผลเจาะ-{code}.md", f"_ข้อเท็จจริงลำต้น-{code}.json"
GATE_NAME, ASK_NAME = f"_ด่านเหตุการณ์-{code}.json", f"_ค้นเพิ่ม-{code}.json"
MINE = {SEARCH: [REG_NAME, f"{UNCONFIRMED}-{code}.md", f"{PARK}-{code}.md"],
        QUOTE: [CUT_NAME, f"{UNCONFIRMED}-{code}.md", f"{PARK}-{code}.md"],
        GATE: [GATE_NAME, f"{PARK}-{code}.md"],
        WRITE: [DIG_NAME, FACTS_NAME, f"{PARK}-{code}.md"]}[MODE]
STEP = {SEARCH: "ขั้น ก นักค้น", QUOTE: "ขั้น ข คนยกคำ", GATE: "ขั้น ข2 ด่านยืนยันเหตุการณ์", WRITE: "ขั้น ค คนเขียนลำต้น"}[MODE]
# ---- ลอกจาก ../นักเจาะ/นักเจาะ.rules.py บรรทัด 187–394 ทุกตัวอักษร (6 ธ.ค. 2569) ----------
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


# ---- จบส่วนที่ลอก (บรรทัด 187–394) ----------
# ---- ลอกจาก ../นักเจาะ/นักเจาะ.rules.py บรรทัด 418–494 ทุกตัวอักษร (6 ธ.ค. 2569) ----------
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


# ---- ซ่อมคำยก (แผนแก้ลำต้น 3 ส่วน 3ก · 8 ธ.ค. 2569 · คุณTop "ok แก้ตามแผน 3 นี่ได้เลย") -----------------------------
# เดิมคำยกที่ไม่ตรงหน้าเว็บทุกตัวอักษรถูกตัดทั้งข้อ วัดรอบแก้ 1 ตัด 25 จาก 239 ข้อ และ 16 ข้อเป็นของดี
# (MVP ทั้ง 3 รอบ: AI พิมพ์ตกวงเล็บ 1 ตัว หรือย่อชื่อบริษัท ข้อเรื่องหลักจึงหายทุกรอบ)
# ตอนนี้โปรแกรมซ่อมก่อนตัด · คำยกที่เก็บหลังซ่อมเป็นข้อความจริงจากหน้าเว็บเสมอ ไม่ใช่ข้อความที่ AI พิมพ์ · ไม่ถาม AI ซ้ำ
#   ก. ต่างจากหน้าเว็บแค่เครื่องหมาย วรรคตอน → ท่อนจริงจากหน้าเว็บ
#   ข. AI ข้ามคำสั้น ๆ กลางท่อน → ท่อนจริงทั้งท่อน เมื่อ (1) ตัวอักษรของคำยกเจอในหน้าเว็บตามลำดับ ≥ 85% (2) ตัวเลขทุกตัวอยู่ในท่อนจริง
#      (3) ท่อนจริงไม่ยาวกว่าคำยกเกิน 1.4 เท่า + 40 (4) ส่วนที่ AI ข้ามไม่มีคำปฏิเสธ (คำพวกนี้พลิกความหมายได้)
#   ค. ท่อนสั้นเกิน (< 10 ตัวอักษร) ที่ไม่มีตัวเลข → ทิ้งเฉพาะท่อนนั้น (มีตัวเลข = ซ่อมไม่ได้)
# ทุกท่อนต้องมาจากหน้าเดียวกัน (เหมือน quote_gap) · คำยกที่ตรงอยู่แล้วเก็บได้ถึง QUOTE_LONG_MAX (คู่มือยังสั่ง ≤ QUOTE_MAX)
# พิสูจน์ย้อนหลังกับคำตอบจริง 45 งาน: เฝ้า3_ต้นไม้_8ธค/สคริปต์/ลองซ่อมคำยก.py (ตัดส่วนนี้จากไฟล์นี้ไปใช้ตรง ๆ)
import difflib
from collections import Counter
QUOTE_LONG_MAX = 800
MEND_COVER = 0.85
_NEG = re.compile(r"ไม่|มิได้|มิใช่|ห้าม|ยกเว้น|เว้นแต่|ปฏิเสธ|ยกเลิก"
                  r"|\b(?:not|no|never|without|except|unless|neither|nor|cannot)\b|n't", re.I)
_NUMS = re.compile(r"\d+(?:[.,]\d+)*")


def _norm(t) -> str:
    return unicodedata.normalize("NFC", str(t or "")).replace("ํา", "ำ")


def _loose_map(t0: str) -> tuple:
    """(ข้อความแบบหลวม: flat แล้วเหลือแต่ตัวอักษร ตัวเลข และ . , ระหว่างตัวเลข, ตำแหน่งของแต่ละตัวในข้อความเดิม)"""
    chars, pos = [], []
    for i, ch in enumerate(t0):
        for f in flat(ch):
            chars.append(f)
            pos.append(i)
    keep = [k for k, f in enumerate(chars)
            if f.isalnum() or (f in ".," and 0 < k < len(chars) - 1 and chars[k - 1].isdigit() and chars[k + 1].isdigit())]
    return "".join(chars[k] for k in keep), [pos[k] for k in keep]


def _in_order(need: list, have: list) -> bool:
    it = iter(have)
    return all(x in it for x in need)


def _mend_part(part: str, t0: str, lt: str, pos: list) -> tuple:
    """(ท่อนจริงจากหน้าเว็บ, แบบที่ซ่อม) หรือ ("", เหตุที่ซ่อมไม่ได้) · t0 = หน้าเว็บ · lt, pos = _loose_map(t0)"""
    q, _ = _loose_map(_norm(part))
    if not q:
        return "", "ไม่มีในหน้าเว็บ"
    i = lt.find(q)
    if i >= 0:
        return " ".join(t0[pos[i]:pos[i + len(q) - 1] + 1].split()), "ต่างแค่เครื่องหมาย"
    hits = Counter()  # ช่วงของหน้าเว็บที่มีชิ้น 12 ตัวอักษรของคำยกตกอยู่มากที่สุด
    for a in range(0, max(1, len(q) - 11), 4):
        j = lt.find(q[a:a + 12])
        while j >= 0:
            hits[(j - a) // 40] += 1
            j = lt.find(q[a:a + 12], j + 1)
    why = "ไม่มีในหน้าเว็บ"
    for bucket, _n in hits.most_common(3):
        w0 = max(0, bucket * 40 - len(q) // 2)
        win = lt[w0:w0 + len(q) * 2 + 80]
        blocks = [b for b in difflib.SequenceMatcher(None, win, q, autojunk=False).get_matching_blocks() if b.size >= 3]
        while len(blocks) > 1 and blocks[0].size < 8 and blocks[1].a - blocks[0].a - blocks[0].size > 3 * blocks[0].size:
            blocks = blocks[1:]  # ชิ้นเล็กที่หัว/ท้ายอยู่ห่างจากก้อนหลัก = บังเอิญตรง
        while len(blocks) > 1 and blocks[-1].size < 8 and blocks[-1].a - blocks[-2].a - blocks[-2].size > 3 * blocks[-1].size:
            blocks = blocks[:-1]
        if not blocks:
            continue
        same = sum(b.size for b in blocks)
        a0, a1 = w0 + blocks[0].a, w0 + blocks[-1].a + blocks[-1].size
        if same < MEND_COVER * len(q):
            w = f"ตรงกับหน้าเว็บแค่ {same * 100 // len(q)}%"
        elif a1 - a0 > 1.4 * len(q) + 40:
            w = "AI ข้ามข้อความในหน้าเว็บยาวเกินไป"
        elif not _in_order(_NUMS.findall(q), _NUMS.findall(lt[a0:a1])):
            w = "ตัวเลขในคำยกไม่ตรงกับหน้าเว็บ"
        elif _NEG.search(" ".join(t0[pos[w0 + x.a + x.size - 1] + 1:pos[w0 + y.a]] for x, y in zip(blocks, blocks[1:]))):
            w = "ส่วนที่ AI ข้ามมีคำปฏิเสธ"
        else:
            return " ".join(t0[pos[a0]:pos[a1 - 1] + 1].split()), "AI ข้ามคำ เอาท่อนจริงทั้งท่อน"
        why = why if why != "ไม่มีในหน้าเว็บ" else w
    return "", why


def mend_quote(q, texts) -> tuple:
    """(คำยกหลังซ่อม, แบบที่ซ่อม) หรือ ("", เหตุที่ซ่อมไม่ได้) · ใช้เมื่อ quote_gap(q, texts) ไม่ว่างเท่านั้น
    · คำยกหลังซ่อมผ่าน quote_gap กับ texts เสมอ (ตรวจซ้ำในตัว)"""
    parts = quote_parts(q)[-1] if quote_parts(q) else []
    keep = [p for p in parts if len(_loose_map(_norm(p))[0]) >= QUOTE_PART_MIN]
    dropped = [p for p in parts if p not in keep]
    if not keep:
        return "", "คำยกว่างหรือสั้นเกินไป"
    if len(keep) > QUOTE_PARTS_MAX:
        return "", f"ยกเกิน {QUOTE_PARTS_MAX} ท่อน"
    if any(_NUMS.search(p) for p in dropped):
        return "", "ท่อนสั้นเกินไปและมีตัวเลข"
    last = "ไม่มีในหน้าเว็บ"
    for t in texts:
        if not t:
            continue
        t0 = _norm(t)
        lt, pos = _loose_map(t0)
        got = [_mend_part(p, t0, lt, pos) for p in keep]
        if all(g[0] for g in got):
            fixed = " … ".join(g[0] for g in got)
            if quote_gap(fixed, texts):
                last = "ซ่อมแล้วยังไม่ตรง"
                continue
            return fixed, " + ".join(sorted({g[1] for g in got} | ({"ทิ้งท่อนสั้น"} if dropped else set())))
        bad = next(g[1] for g in got if not g[0])
        last = bad if last == "ไม่มีในหน้าเว็บ" else last
    return "", last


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
s = lambda x: " ".join(str(x or "").split())  # noqa: E731
size = lambda x: len(re.sub(r"\s+", "", str(x or "")))  # noqa: E731
# ข่าวต้นทางอยู่ในแฟ้มแล้ว: สิ่งที่ข่าวต้นทางรายงาน 6.2 ดึงเป็นรหัส R เอง ลำต้นไม่ใส่เป็นแหล่ง
# ตัวข่าว = ลิงก์ข่าว (จาก _คัดข่าว) + ลิงก์ในใบข่าว · ทั้งเว็บต้นทาง (ช่อง เว็บต้นทาง) ก็ไม่ใช่เอกสารต้นตอ
story = {plain(u) for u in LINK.findall(raw_text)} | {plain(NEWS_LINK)}
# ---- จบส่วนที่ลอก (บรรทัด 418–494) ----------

# ---- ลอกจาก ../นักเจาะ/นักเจาะ.rules.py บรรทัด 496–560 ทุกตัวอักษร (6 ธ.ค. 2569) ----------
# --- โปรแกรมซ่อมเอง (แล็บ 6 ธ.ค. 2569 · แผนข้อ 24.1 ชั้น 1 · คุณTop "ok") · ยังเป็นของแล็บ ยังไม่ลงต้นแบบ _ต้นแบบ/นักเจาะ.rules.py
# ไม้บรรทัดรอบ 1: นักเจาะ 3 ใน 10 ข่าวพังเพราะถูกตีกลับครบ 3 ครั้ง และแต่ละครั้งพังคนละข้อ (ตอนตีกลับ Luna เขียนใหม่ทั้งฉบับ
# แก้ข้อเก่าได้แต่ทำข้อใหม่พัง) · ข้อที่เป็นกลไก โปรแกรมจึงซ่อมเองแล้วไปต่อ ตีกลับเฉพาะสิ่งที่ต้องใช้ความคิด
# ซ่อมด้วยการ "ตัดออก" และ "รวม" เท่านั้น ไม่เติมไม่แต่งข้อความ (คุณTop 5 ธ.ค. "ดึงไม่ได้ให้ข้าม อย่าเมค")
IDREF = re.compile(r"(?<![A-Za-z0-9])([TS]\d+)(?!\d)")
BRACKET = re.compile(r"\[[^\[\]\n]*\]")
BULLET_ONLY = re.compile(r"\s*(?:[-*•]|\d+\.)?[\s.,:;·]*")
repaired = []  # สิ่งที่โปรแกรมซ่อม (พิมพ์ลง log และหัวไฟล์ผลเจาะ)
CUT_NOTE = "ไม่พบเอกสารที่ตรวจได้สำหรับส่วนนี้ ข้อที่เคยเขียนไว้พิงแหล่งที่ตรวจไม่ได้ โปรแกรมจึงตัดออก"


def drop_claims(text, bad: set) -> str:
    """ตัดข้ออ้างที่พิงรหัสที่ใช้ไม่ได้ · วงเล็บที่อ้างแต่รหัสเสีย = ตัดท่อนจากจุดจบวงเล็บก่อนหน้า (หรือต้นบรรทัด) ถึงวงเล็บนั้น
    · วงเล็บที่มีรหัสดีปน = เอาแค่รหัสเสียออก (ข้ออ้างยังมีหลักฐาน) · รหัสเสียที่ไม่อยู่ในวงเล็บ = เอาแค่รหัสออก"""
    if not bad:
        return str(text or "")
    out = []
    for line in str(text or "").split("\n"):
        for _ in range(200):
            hit = next((m for m in BRACKET.finditer(line) if set(IDREF.findall(m.group(0))) & bad), None)
            if not hit:
                break
            toks = [t for t in re.split(r"[\s,،·;]+", hit.group(0)[1:-1]) if t]
            keep = [t for t in toks if t not in bad]
            if any(IDREF.fullmatch(t) for t in keep):
                line = line[:hit.start()] + "[" + ", ".join(keep) + "]" + line[hit.end():]
                continue
            prev = max((m.end() for m in BRACKET.finditer(line[:hit.start()])), default=0)
            lead = re.match(r"\s*(?:[-*•]|\d+\.)\s+", line) if prev == 0 else None
            start = lead.end() if lead else prev
            line = line[:start] + line[hit.end():].lstrip(" ")
        line = IDREF.sub(lambda m: "" if m.group(1) in bad else m.group(1), line)
        out.append(line)
    return "\n".join(ln for ln in out if not ln.strip() or not BULLET_ONLY.fullmatch(ln))


def cut_outlets(text) -> str:
    """ประโยคในเนื้อหาที่เอ่ยชื่อสำนักข่าว: ตัดท่อนนั้นทั้งท่อน (ท่อน = ระหว่างวงเล็บอ้างรหัสหรือขึ้นบรรทัด) ไม่เปลี่ยนคำเอง"""
    out = []
    for line in str(text or "").split("\n"):
        for _ in range(50):
            name = outlet_in(line)
            if not name:
                break
            at = line.find(name)
            if at < 0:
                at = line.lower().find(name.lower())
            if at < 0:
                break
            prev = max((m.end() for m in BRACKET.finditer(line[:at])), default=0)
            nxt = next((m.end() for m in BRACKET.finditer(line, at)), len(line))
            line = line[:prev] + line[nxt:].lstrip(" ")
        out.append(line)
    return "\n".join(ln for ln in out if not ln.strip() or not BULLET_ONLY.fullmatch(ln))


def renumber(x, table: dict):
    if isinstance(x, str):
        return IDREF.sub(lambda m: table.get(m.group(1), m.group(1)), x)
    if isinstance(x, list):
        return [renumber(v, table) for v in x]
    if isinstance(x, dict):
        return {k: renumber(v, table) for k, v in x.items()}
    return x

# ---- จบส่วนที่ลอก (บรรทัด 496–560) ----------


def carry(skip=()) -> list:
    """ทุกไฟล์ขาเข้าเป็นไฟล์ของชิ้นงาน <id>/<ชื่อเดิม> ตรงทุกไบต์ (from) · ไฟล์ชื่อเดียวกับที่ขั้นนี้เขียนเก็บไว้อีกชื่อ · skip = ชื่อที่ไม่ส่งต่อ"""
    out = []
    for p in inputs:
        name = rel[p]
        if name in skip:
            continue
        if name in MINE:  # ไฟล์เก่าชื่อเดียวกับที่กล่องนี้เขียน: เก็บไบต์เดิมไว้อีกชื่อ (แบบนักเจาะเดิม)
            name = f"แนบจากงานก่อน/{Path(name).stem}-ฉบับก่อนหน้า{Path(name).suffix}"
        out.append({"name": f"{code}/{name}", "from": p})
    return out


def head_lines() -> list:
    news_date = (re.search(r"^- เวลา:\s*(.+)$", raw_text, re.M) or [None, "ไม่ระบุในข่าวต้นทาง"])[1].strip()
    return [f"- รหัสข่าว: {code}", f"- หมวด: {CAT or 'ไม่ทราบ'}", f"- ขั้น: {STEP} ({LABEL})", f"- วันที่ข่าว: {news_date}",
            f"- วันที่ทำ: {datetime.date.today().isoformat()}"]


def stop_piece(port: str, why: str, extra: list | None = None, note: str = "") -> dict:
    """ผลแบบจอด (ยืนยันไม่ได้) หรือพักงาน: ส่งทุกไฟล์ขาเข้าต่อ + ใบบอกเหตุผล <ทาง>-<id>.md"""
    title, why_head = ("พักงาน", "พักงาน") if port == PARK else ("จอด · ยืนยันไม่ได้", "จอด")
    files = carry() + list(extra or [])
    text = "\n".join([f"# {title} — ข่าว {code}", "", *head_lines(), "", f"## เหตุผลที่{why_head}", "", why, "",
                      "## ไฟล์ที่ส่งต่อ", "", f"- ทุกไฟล์ที่รับมา ({len(inputs)} ไฟล์) ตรงทุกไบต์"
                      + (f" · ต้นฉบับจากเว็บที่ดึงได้ {len(extra or [])} ไฟล์ ในโฟลเดอร์ ต้นฉบับ/" if extra else ""), ""])
    files.append({"name": f"{code}/{port}-{code}.md", "text": text})
    print(f"ข่าว {code} · {STEP} → {port} · ส่ง {len(files)} ไฟล์")
    return {"port": port, "files": files, **({"note": note} if note else {})}


MISSING_WHY = (f"ขาเข้าไม่มีทั้งข่าวต้นทาง ({NEWS_FILE.format(code)}) และใบงาน ลำต้นจึงทำต่อไม่ได้ "
               "ต้องส่งไฟล์ที่ขาดมาก่อน (กด ↻ หลังใส่ไฟล์ที่ขาด)")


def page_text(p) -> str:
    """เนื้อของไฟล์ต้นฉบับ (หลังบรรทัดหัว Source/Document/…/Note และบรรทัดว่างแรก) · แบบเดียวกับแก่นข่าว"""
    t = (job / p).read_text(encoding="utf-8-sig", errors="replace")
    head, sep, rest = t.partition("\n\n")
    return rest if sep and re.match(r"^(Source|Document|URL):", head) else t


def read_json(name: str, what: str):
    """JSON ของขั้นก่อน (ตัวที่อยู่ตื้นที่สุด) · ไม่มีหรืออ่านไม่ได้ = หยุดไม่ลองซ้ำ (ทำซ้ำก็ไม่ดีขึ้น ต้องผ่านขั้นก่อนมาใหม่)"""
    p = pick(re.escape(name))
    if not p:
        write(OUT, {"error": f"ชิ้นนี้ไม่มี {name} ของ{what} · {STEP} ต้องรับชิ้นที่ผ่าน{what}มาก่อน (ต่อท่อผิดหรือชิ้นมาจากที่อื่น)",
                    "retry": False})
        sys.exit(0)
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        d = None
    if not isinstance(d, dict) or d.get("ข่าว") != code:
        write(OUT, {"error": f"{rel[p]} ผิดรูป (ต้องเป็น JSON ของข่าว {code}) · ต้องแก้ที่{what}", "retry": False})
        sys.exit(0)
    return d


def registry() -> dict:
    """_แหล่งลำต้น ของขั้น ก: {S: {..., ไฟล์ต้นฉบับ: [ชื่อในชิ้น], พาธ: [พาธขาเข้า]}} · ตั้ง CAT ของชิ้น"""
    global CAT
    d = read_json(REG_NAME, "นักค้น (3.1–3.11)")
    if d.get("หมวด") not in CATS or not isinstance(d.get("แหล่ง"), dict):
        write(OUT, {"error": f"{REG_NAME}: ช่อง หมวด ต้องเป็นหนึ่งใน {', '.join(CATS)} และ แหล่ง ต้องเป็นออบเจกต์", "retry": False})
        sys.exit(0)
    CAT = d["หมวด"]
    out = {}
    for k, x in d["แหล่ง"].items():
        if not (re.fullmatch(r"S\d+", k) and isinstance(x, dict)):
            continue
        names = [n for n in x.get("ไฟล์ต้นฉบับ") or [] if isinstance(n, str)]
        out[k] = {**x, "พาธ": [p for n in names for p in inputs if rel[p] == n]}
    return {**d, "แหล่ง": out}


# ---- ด่านยืนยันเหตุการณ์และรอบค้นเพิ่ม (แผนแก้ลำต้น 4 · 8 ธ.ค. 2569 · คุณTop "ตกลง ทำตามแผน") -----------------------------
# ใบตก 7 จาก 9 ใบของรอบแก้ 3: ลำต้นไม่มีข้อที่ยืนยันเหตุการณ์หลัก ทั้งที่ 6 ใบมีข้อที่ AI ติดป้าย "เกิดอะไรขึ้น" (เป็นเอกสารเรื่องข้างเคียง)
# จึงถามคำถามปิดหลังคนยกคำ แล้วโปรแกรมตัดสินทาง · ส่งกลับไปค้นเพิ่มได้ครั้งเดียว (มี _ค้นเพิ่ม แล้ว = ไม่ส่งอีก)
# ของเดิม (หน้า ข้อเท็จจริง) อยู่ในชิ้นงานตลอด โปรแกรมรวมเอง ไม่ฝาก AI คงไว้ (บทเรียน 3ข: นักค้นทิ้งแถลงของ ING ที่ได้แล้ว)
def ask_doc():
    """ใบสั่งค้นเพิ่มของด่าน (None = ยังไม่เคยส่งไปค้นเพิ่ม) · อ่านไม่ได้ = ถือว่าส่งไปแล้ว (กันวน)"""
    p = pick(re.escape(ASK_NAME))
    if not p:
        return None
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        d = None
    return d if isinstance(d, dict) and d.get("ข่าว") == code else {"ข่าว": code, "อ่านไม่ได้": rel[p]}


def event_target() -> tuple:
    """(หัวข่าว, ข้อ 1 ของ "สิ่งที่ต้องยืนยันจากต้นทาง" ในใบงาน) · ใบงานไม่มีหัวข้อนั้น = ใช้ "1. เกิดอะไรขึ้น:" ของคำถามลำต้น"""
    head = (re.search(r"^- หัวข้อข่าว:\s*(.+)$", raw_text, re.M) or [None, ""])[1].strip()
    m = re.search(r"^## สิ่งที่ต้องยืนยันจากต้นทาง[^\n]*\n(.*?)(?=^## |\Z)", sheet_text, re.M | re.S)
    item = (re.search(r"^\s*1\.\s*(.+)$", m.group(1), re.M) or [None, ""])[1].strip() if m else ""
    if not item:
        item = (re.search(r"^1\. เกิดอะไรขึ้น:\s*(.+)$", sheet_text, re.M) or [None, ""])[1].strip()
    return head[:400], item[:800]


def fair_caps(sizes: list) -> list:
    """เพดานไบต์ของแต่ละไฟล์ให้รวมไม่เกิน PAGE_TOTAL: ไฟล์เล็กได้ครบ ไฟล์ใหญ่แบ่งที่เหลือเท่า ๆ กัน (ไม่เกิน PAGE_MAX)"""
    caps_, left = [0] * len(sizes), PAGE_TOTAL
    order = sorted(range(len(sizes)), key=lambda i: sizes[i])
    for k, i in enumerate(order):
        share = min(PAGE_MAX, left // (len(order) - k))
        caps_[i] = min(sizes[i], share)
        left -= caps_[i]
    return caps_


def cut_bytes(text: str, cap: int) -> str:
    """ข้อความต้นฉบับ cap ไบต์แรก ตัดที่ท้ายบรรทัด (ถ้าบรรทัดสุดท้ายไม่ยาวเกินครึ่ง) · ไม่แก้ตัวอักษรใด"""
    part = text.encode("utf-8")[:cap].decode("utf-8", "ignore")
    nl = part.rfind("\n")
    return part[:nl] if nl > len(part) // 2 else part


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


if stage == "before" and MODE == SEARCH:
    if missing and caps.get("form_before_result"):  # ANVIL ข้อ 267: จบงานเองตั้งแต่ before ไม่เรียก AI (ไม่เสีย token)
        write(OUT, {"result": stop_piece(PARK, MISSING_WHY)})
        sys.exit(0)
    seen, attach = set(), []
    for p in sorted(inputs, key=depth):
        if p.endswith((".md", ".json", ".txt")) and sha[p] not in seen:
            seen.add(sha[p]); attach.append(p)
    print(f"ข่าว {code} · {STEP} · หมวด {CAT} · ขาเข้า {len(inputs)} ไฟล์ · แนบให้ AI ไฟล์ที่ไม่ซ้ำ"
          + (" · ใบงาน v3" if v3 else " · ใบงานแบบเดิม" if sheet else "")
          + (" · ไม่มีทั้งข่าวต้นทางและใบงาน (จะพักงาน)" if missing else ""))
    ask = ask_doc()
    more_order = ask if ask is not None and pick(re.escape(REG_NAME)) else None
    if more_order is not None:  # รอบค้นเพิ่ม: แนบแค่ไฟล์ของใบงานเดิม (ไม่แนบต้นฉบับและไฟล์ระหว่างขั้น)
        attach = [p for p in attach if not rel[p].startswith(("ต้นฉบับ/", "แนบจากงานก่อน/"))
                  and Path(p).name not in {REG_NAME, CUT_NAME, GATE_NAME, ASK_NAME}]
    before = {"attach": attach}
    if more_order is not None:
        o = more_order
        before["prompt"] = (
            "## รอบค้นเพิ่ม (ด่านยืนยันเหตุการณ์ส่งข่าวนี้กลับมา 1 ครั้ง)\n"
            "ข้อเท็จจริงจากหน้าที่หามารอบแรกยังไม่มีข้อไหนยืนยันเหตุการณ์หลักของข่าวนี้\n"
            + (f"- หัวข่าว: {s(o.get('หัวข่าว'))}\n" if s(o.get("หัวข่าว")) else "")
            + (f"- ข้อที่ต้องยืนยัน: {s(o.get('ข้อที่ต้องยืนยัน'))}\n" if s(o.get("ข้อที่ต้องยืนยัน")) else "")
            + (f"- ด่านบอกว่ายังขาด: {s(o.get('ด่านบอกว่ายังขาด'))}\n" if s(o.get("ด่านบอกว่ายังขาด")) else "")
            + f"\nงานรอบนี้: หาเฉพาะหน้าที่ยืนยันเหตุการณ์นี้ตรง ๆ ไม่เกิน {MORE_SRC_MAX} แหล่ง ติดป้าย \"เกิดอะไรขึ้น\" ทุกแหล่ง ไม่ต้องหาเรื่องอื่น "
            "· หน้าที่ต้องการ เช่น ประกาศหรือแถลงของคนที่ทำเหตุการณ์ หน่วยงานกำกับ ตลาดหลักทรัพย์ หรือตารางราคาของวันและเวลาที่ข่าวพูดถึง "
            "· ถ้าเอกสารหลักเป็น PDF ที่อ่านไม่ได้ ให้หาฉบับหน้าเว็บ (HTML) หรือหน้าอื่นที่ลงเรื่องเดียวกัน (หน้าข่าวของเว็บอื่นที่ไม่ใช่เว็บต้นทางได้) "
            "· ช่อง สมุดคิด ตอบเฉพาะขั้น เกิดอะไรขึ้น\n"
            + "\n## หน้าที่มีแล้ว (โปรแกรมเก็บไว้แล้ว ห้ามใส่ซ้ำ)\n"
            + ("\n".join(f"- {s(x.get('แหล่ง'))} {s(x.get('url'))[:200]} · {s(x.get('ผู้ออกเอกสาร'))} · {s(x.get('ชื่อเอกสาร'))[:150]}"
                         for x in o.get("หน้าที่มีแล้ว") or [] if isinstance(x, dict)) or "- ไม่มี")
            + "\n\n## หน้าที่ดึงไม่ได้แล้ว (ห้ามใส่ซ้ำ)\n"
            + ("\n".join(f"- {s(x.get('url'))[:200]} → {s(x.get('เหตุ'))[:160]}" for x in o.get("หน้าที่ดึงไม่ได้") or [] if isinstance(x, dict))
               or "- ไม่มี")
            + "\n\n## ข้อที่ได้แล้วแต่ยังไม่ยืนยันเหตุการณ์หลัก\n"
            + ("\n".join(f"- {s(x)}" for x in o.get("ข้อที่ได้แล้วแต่ยังไม่ยืนยันเหตุการณ์") or []) or "- ไม่มี"))
    if missing:
        before["prompt"] = (f"ขาเข้าไม่มีทั้งข่าวต้นทาง ({NEWS_FILE.format(code)}) และใบงาน กติกาของกล่องจะพักงานข่าวนี้เอง ไม่ต้องค้นเว็บ "
                            "ให้ตอบแบบฟอร์มสั้น ๆ ช่องข้อความใส่ \"\" และรายการใส่ []")
    elif sheet and not v3 and more_order is None:
        before["prompt"] = ("ใบงานของข่าวนี้เป็นแบบเดิม (ไม่มีหัวข้อ คำถามลำต้น) ให้ใช้ \"คำถามหลัก\" และ \"สิ่งที่นักเจาะต้องตรวจ\" "
                            "ของใบงานเป็นคำถามลำต้นแทน แล้วหาแหล่งตามแบบฟอร์ม")
    listed = {} if missing else block_listed(block_read(), datetime.datetime.now(ICT))
    if listed:  # บัญชีเว็บดึงไม่ได้ (ข้างบน): บอกล่วงหน้า นักค้นจะได้หาหน้าอื่นแทน ไม่เสียแหล่งไปเปล่า ๆ
        show = sorted(listed, key=lambda k: (-int(listed[k].get("ล้มรวม") or 0), k))[:BLOCK_SHOW]
        tip = ("เว็บที่ตัวดึงหน้าของเครื่องนี้เข้าไม่ได้ (โปรแกรมจดจากงานก่อน ๆ · แหล่งจากเว็บเหล่านี้โปรแกรมตัดทิ้งก่อนดึง "
               "ใส่มาก็เสียช่องแหล่งเปล่า ๆ): " + ", ".join(show) + "\n"
               "ถ้าเอกสารหลักของเรื่องอยู่บนเว็บเหล่านี้ ให้หาอีกหน้าหนึ่งบนเว็บอื่นที่ลงข้อเท็จจริงเดียวกัน เช่น ประกาศบนเว็บตลาดหลักทรัพย์ "
               "หน้าของหน่วยงานหรือบริษัทเจ้าของเรื่อง หรือหน้าข่าวของเว็บอื่นที่ไม่ใช่เว็บต้นทาง")
        before["prompt"] = (str(before.get("prompt") or "") + "\n\n" + tip).strip()
        print(f"บัญชีเว็บดึงไม่ได้: แนบรายชื่อ {len(show)} จาก {len(listed)} เว็บ")
    write(OUT, before)
    sys.exit(0)


# ======================================================================================================================
# ขั้น ข · คนยกคำ
# ======================================================================================================================
def quote_view(reg: dict, only: set | None = None) -> tuple:
    """(ไฟล์ที่แนบ, {S: [พาธต้นฉบับที่แนบ]}) · เลือกแบบเดิมทุกครั้ง (before กับ after ได้ชุดเดียวกัน ไม่ต้องจำไว้ที่ไหน)
    ใบงานกับข่าวต้นทางก่อน แล้วต้นฉบับตามลำดับแหล่ง S1.. (หน้าหลักก่อน PDF ของหน้านั้น) จนเต็มงบ QUOTE_ATTACH · ไฟล์ที่ไม่พอดีงบไม่แนบ
    คำยกของแหล่งตรวจกับเนื้อไฟล์ที่แนบเท่านั้น (สิ่งที่ AI เห็นจริง) · only = แหล่งที่ให้อ่าน (รอบค้นเพิ่ม: เฉพาะแหล่งใหม่)"""
    base_files = [p for p in (sheet, raw) if p]
    left = QUOTE_ATTACH - sum((job / p).stat().st_size for p in base_files)
    shown = {}
    for k in sorted((k for k in reg["แหล่ง"] if only is None or k in only), key=lambda k: int(k[1:])):
        for p in reg["แหล่ง"][k]["พาธ"]:
            b = (job / p).stat().st_size
            if b <= left:
                shown.setdefault(k, []).append(p)
                left -= b
    return base_files + [p for k in shown for p in shown[k]], shown


def src_line(k: str, x: dict) -> str:
    return (f"{k} · {s(x.get('ผู้ออกเอกสาร'))} · {s(x.get('ชื่อเอกสาร'))} · วันที่เผยแพร่ {s(x.get('วันที่เผยแพร่')) or 'ไม่ระบุ'}"
            f" · {x.get('ชนิดแหล่ง') or '-'}")


def quote_more(reg: dict) -> set | None:
    """รอบค้นเพิ่ม: แหล่งใหม่ของนักค้นรอบสอง (None = รอบปกติ)"""
    if ask_doc() is None or "ค้นเพิ่ม" not in reg:
        return None
    return {k for k, x in reg["แหล่ง"].items() if x.get("รอบ") == 2}


def quote_keep_old(why: str) -> dict:
    """รอบค้นเพิ่มที่ไม่มีหน้าใหม่ให้อ่าน: ส่งข้อเท็จจริงชุดเดิมต่อ ไม่เรียก AI · จดว่าค้นเพิ่มแล้วไม่ได้ข้อใหม่"""
    old = read_json(CUT_NAME, "คนยกคำ (3.20) รอบแรก")
    doc = {**old, "ค้นเพิ่ม": {"ข้อใหม่": [], "เหตุ": why}}
    files = carry({CUT_NAME}) + [{"name": f"{code}/{CUT_NAME}", "text": json.dumps(doc, ensure_ascii=False, indent=1) + "\n"}]
    print(f"ข่าว {code} · {STEP} · รอบค้นเพิ่ม: {why} → {QUOTED}")
    return {"port": QUOTED, "files": files, "note": f"รอบค้นเพิ่ม: {why}"}


if stage == "before" and MODE == QUOTE:
    if missing and caps.get("form_before_result"):
        write(OUT, {"result": stop_piece(PARK, MISSING_WHY)})
        sys.exit(0)
    reg = registry()
    more = quote_more(reg)
    attach, shown = quote_view(reg, more)
    if more is not None and not shown and caps.get("form_before_result"):
        write(OUT, {"result": quote_keep_old("นักค้นรอบค้นเพิ่มไม่ได้หน้าใหม่ที่ดึงได้ (หรือหน้าใหม่ยาวเกินงบแนบ) จึงไม่เรียกคนยกคำ")})
        sys.exit(0)
    if not shown and caps.get("form_before_result"):  # ไม่มีหน้าให้อ่านเลย (นักค้นควรจอดไปแล้ว): ยืนยันไม่ได้ ไม่เรียก AI
        write(OUT, {"result": stop_piece(UNCONFIRMED, "ด่านกลาง: ไม่มีหน้าเว็บที่ดึงได้ให้คนยกคำอ่านเลย จึงยืนยันเหตุการณ์ไม่ได้",
                                         note="ด่านกลาง: คำยกตรง 0 ข้อ · ทาง ก จอด · ทาง ข (ข้อเกิดอะไรขึ้นที่คำยกตรง) จอด")})
        sys.exit(0)
    lines = []
    for k, x in reg["แหล่ง"].items():
        if k in shown:
            lines.append(f"- {src_line(k, x)} · ใช้ตอบหัวข้อ: {', '.join(x.get('ใช้ตอบหัวข้อ') or []) or '-'}"
                         f" · ไฟล์: {', '.join(shown[k])}")
    skipped = [k for k in reg["แหล่ง"] if k not in shown and (more is None or k in more)]
    _, item = event_target()
    prompt = ("## แหล่งที่ดึงหน้ามาแล้ว (ยกคำได้จากไฟล์ของแหล่งเหล่านี้เท่านั้น)\n" + "\n".join(lines)
              + (f"\n\nแหล่ง {', '.join(skipped)} ยาวเกินงบแนบจึงไม่ได้แนบ ห้ามใช้" if skipped else "")
              + ("\n\n## รอบค้นเพิ่ม\nด่านยืนยันเหตุการณ์ส่งข่าวนี้กลับไปค้นเพิ่ม เพราะข้อเท็จจริงรอบแรกยังไม่มีข้อไหนยืนยันเหตุการณ์หลัก"
                 + (f": {item}" if item else "") + "\nแหล่งข้างบนคือหน้าที่นักค้นหามาเพิ่ม ให้จดข้อที่ยืนยันเหตุการณ์นี้ก่อน (หัวข้อ เกิดอะไรขึ้น) "
                 "แล้วค่อยข้ออื่นที่หน้าใหม่ให้ · ข้อจากรอบแรกโปรแกรมเก็บไว้แล้ว ไม่ต้องจดซ้ำ · ถ้าหน้าใหม่ไม่ได้ยืนยันเหตุการณ์ ห้ามเขียนเหมือนว่ายืนยัน"
                 if more is not None else "")
              + (f"\n\nชื่อที่ห้ามเอ่ยในช่อง ข้อความ: {', '.join(NEWS_BANNED)} และชื่อสำนักข่าวทุกแห่ง" if NEWS_BANNED else "")
              + ("\n\nใบงานของข่าวนี้เป็นแบบเดิม (ไม่มีหัวข้อ คำถามลำต้น) ให้ใช้ \"คำถามหลัก\" และ \"สิ่งที่นักเจาะต้องตรวจ\" แทน"
                 if sheet and not v3 else ""))
    print(f"ข่าว {code} · {STEP} · หมวด {CAT} · แหล่งที่แนบ {len(shown)} จาก {len(reg['แหล่ง'])} · แนบ {len(attach)} ไฟล์ "
          f"({sum((job / p).stat().st_size for p in attach) / 1024:.0f} KB)")
    write(OUT, {"attach": attach, "prompt": prompt})
    sys.exit(0)


# ======================================================================================================================
# ขั้น ค · คนเขียนลำต้น
# ======================================================================================================================
def fact_list(facts: list, reg: dict) -> str:
    out = []
    for f in facts:
        x = reg["แหล่ง"].get(f.get("แหล่ง"), {})
        out.append(f"- {f['รหัส']} · หัวข้อ {f.get('หัวข้อ')} · {f.get('ชนิด')} · {s(f.get('ข้อความ'))} "
                   f"· เอกสาร: {s(x.get('ผู้ออกเอกสาร'))} · {s(x.get('ชื่อเอกสาร'))} ({s(x.get('วันที่เผยแพร่')) or 'ไม่ระบุวันที่'})"
                   f" · คำยก: “{s(f.get('คำยก'))}”")
    return "\n".join(out)


if stage == "before" and MODE == WRITE:
    if missing and caps.get("form_before_result"):
        write(OUT, {"result": stop_piece(PARK, MISSING_WHY)})
        sys.exit(0)
    reg = registry()
    cut_doc = read_json(CUT_NAME, "คนยกคำ (3.20)")
    facts = [f for f in cut_doc.get("ข้อเท็จจริง") or [] if isinstance(f, dict) and re.fullmatch(r"T\d+", str(f.get("รหัส")))]
    if not facts:
        write(OUT, {"error": f"{CUT_NAME} ไม่มีข้อเท็จจริงเลย (คนยกคำควรส่งทาง ยืนยันไม่ได้) · ต้องแก้ที่ 3.20 คนยกคำ", "retry": False})
        sys.exit(0)
    attach = [p for p in (sheet, raw) if p]
    prompt = ("## ข้อเท็จจริงที่ตรวจคำยกกับหน้าเว็บแล้ว (อ้างได้เฉพาะรหัสเหล่านี้ ในวงเล็บ เช่น [T1])\n" + fact_list(facts, reg)
              + (f"\n\nชื่อที่ห้ามเอ่ย: {', '.join(NEWS_BANNED)} และชื่อสำนักข่าวทุกแห่ง (เรียกว่า \"ข่าวต้นทาง\" แทน)" if NEWS_BANNED else "")
              + ("\n\nใบงานของข่าวนี้เป็นแบบเดิม (ไม่มีหัวข้อ คำถามลำต้น) ให้ใช้ \"คำถามหลัก\" และ \"สิ่งที่นักเจาะต้องตรวจ\" แทน"
                 if sheet and not v3 else ""))
    print(f"ข่าว {code} · {STEP} · หมวด {CAT} · ข้อเท็จจริง {len(facts)} ข้อ · แนบ {len(attach)} ไฟล์")
    write(OUT, {"attach": attach, "prompt": prompt})
    sys.exit(0)

# ======================================================================================================================
# ขั้น ข2 · ด่านยืนยันเหตุการณ์ (แผนแก้ลำต้น 4)
# ======================================================================================================================
def gate_inputs() -> dict:
    reg = registry()
    cut_doc = read_json(CUT_NAME, "คนยกคำ (3.20)")
    facts = [f for f in cut_doc.get("ข้อเท็จจริง") or [] if isinstance(f, dict) and re.fullmatch(r"T\d+", str(f.get("รหัส")))]
    if not facts:
        write(OUT, {"error": f"{CUT_NAME} ไม่มีข้อเท็จจริงเลย (คนยกคำควรส่งทาง ยืนยันไม่ได้) · ต้องแก้ที่ 3.20 คนยกคำ", "retry": False})
        sys.exit(0)
    ask = ask_doc()
    head, item = event_target()
    skip = ("ใบงานและข่าวต้นทางไม่บอกเหตุการณ์หลัก (ไม่มีหัวข่าวและข้อ 1 ของ สิ่งที่ต้องยืนยันจากต้นทาง) จึงไม่ได้ถาม" if not (head or item) else
            "ค้นเพิ่มแล้ว 1 รอบ แต่ไม่ได้ข้อเท็จจริงใหม่ ข้อชุดเดิมด่านตัดสินแล้วว่ายังไม่ยืนยันเหตุการณ์หลัก"
            if ask is not None and not (cut_doc.get("ค้นเพิ่ม") or {}).get("ข้อใหม่") else "")
    return {"reg": reg, "cut": cut_doc, "facts": facts, "ask": ask, "head": head, "item": item, "skip": skip}


def gate_result(g: dict, confirmed, ids: list, lack: str, how: str) -> dict:
    """confirmed: True มีข้อยืนยัน · False ไม่มี · None ไม่ได้ถาม AI (ดู how) · ไม่มี + ยังไม่เคยค้นเพิ่ม = ส่งกลับไปค้นเพิ่ม (ครั้งเดียว)"""
    asked = g["ask"] is not None
    if confirmed is None and asked:
        confirmed = False  # ค้นเพิ่มแล้วไม่ได้ข้อใหม่: ผลเท่าครั้งก่อน
    back = confirmed is False and not asked
    result = "ยืนยันแล้ว" if confirmed else "ไม่ได้ถาม" if confirmed is None else "ยังไม่มีข้อยืนยัน"
    old_p = pick(re.escape(GATE_NAME))
    try:
        old = json.loads((job / old_p).read_text(encoding="utf-8-sig")) if old_p else None
    except ValueError:
        old = None
    doc = {"ข่าว": code, "ผล": result, "ข้อที่ยืนยัน": ids, "ขาดอะไร": lack, "เหตุ": how, "หัวข่าว": g["head"], "ข้อที่ต้องยืนยัน": g["item"],
           "ข้อเท็จจริงที่ตรวจ": len(g["facts"]), "ค้นเพิ่มมาแล้ว": asked, "ส่งไปค้นเพิ่ม": back,
           **({"ตรวจครั้งก่อน": old} if isinstance(old, dict) else {})}
    files = carry({GATE_NAME}) + [{"name": f"{code}/{GATE_NAME}", "text": json.dumps(doc, ensure_ascii=False, indent=1) + "\n"}]
    reg = g["reg"]
    if back:
        lost = ([{"url": s(x.get("url")), "เหตุ": s(x.get("เหตุ"))[:300]} for x in (reg.get("ดึงไม่ได้") or {}).values() if isinstance(x, dict)]
                + [{"url": s(x.get("url")), "เหตุ": s(x.get("เหตุ"))[:300]} for x in reg.get("ตัดก่อนดึง") or [] if isinstance(x, dict)])
        order = {"ข่าว": code, "หัวข่าว": g["head"], "ข้อที่ต้องยืนยัน": g["item"], "ด่านบอกว่ายังขาด": lack,
                 "หน้าที่มีแล้ว": [{"แหล่ง": k, "url": s(x.get("url")), "ผู้ออกเอกสาร": s(x.get("ผู้ออกเอกสาร")),
                                   "ชื่อเอกสาร": s(x.get("ชื่อเอกสาร"))} for k, x in reg["แหล่ง"].items()],
                 "หน้าที่ดึงไม่ได้": [x for x in lost if x["url"]],
                 "ข้อที่ได้แล้วแต่ยังไม่ยืนยันเหตุการณ์": [f"{f['รหัส']} {s(f.get('ข้อความ'))[:200]}" for f in g["facts"]][:12]}
        files.append({"name": f"{code}/{ASK_NAME}", "text": json.dumps(order, ensure_ascii=False, indent=1) + "\n"})
    note = (f"ด่านยืนยันเหตุการณ์: {result}" + (f" ({', '.join(ids)})" if ids else "")
            + (" → ส่งกลับไปค้นเพิ่ม 1 รอบ" if back else " หลังค้นเพิ่มแล้ว 1 รอบ" if asked else "") + (f" · {how}" if how else ""))
    print(f"ข่าว {code} · {STEP} · {note}")
    return {"port": ASK_MORE if back else TO_WRITE, "files": files, "note": note[:900]}


if stage == "before" and MODE == GATE:
    if missing and caps.get("form_before_result"):
        write(OUT, {"result": stop_piece(PARK, MISSING_WHY)})
        sys.exit(0)
    g = gate_inputs()
    if g["skip"] and caps.get("form_before_result"):
        write(OUT, {"result": gate_result(g, None, [], "", g["skip"])})
        sys.exit(0)
    prompt = ("## เรื่องหลักของข่าวนี้\n" + (f"- หัวข่าว: {g['head']}\n" if g["head"] else "")
              + (f"- สิ่งที่บรรณาธิการอยากให้ยืนยัน (ข้อ 1 ของใบงาน · ใช้ดูว่าเรื่องหลักคืออะไร ไม่ใช่รายการที่ต้องครบ): {g['item']}\n" if g["item"] else "")
              + "\n## ข้อเท็จจริงที่คำยกตรงกับหน้าเว็บแล้ว (ชี้ได้เฉพาะรหัสเหล่านี้)\n" + fact_list(g["facts"], g["reg"])
              + ("\n\nข่าวนี้ค้นเพิ่มมาแล้ว 1 รอบ (ข้อท้าย ๆ คือข้อจากหน้าที่หามาเพิ่ม)" if g["ask"] is not None else ""))
    print(f"ข่าว {code} · {STEP} · ข้อเท็จจริง {len(g['facts'])} ข้อ" + (" · หลังค้นเพิ่ม" if g["ask"] is not None else ""))
    write(OUT, {"attach": [raw] if raw else [], "prompt": prompt})
    sys.exit(0)

answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
r = answer.get("record") if isinstance(answer, dict) and isinstance(answer.get("record"), dict) else {}
if missing:  # worker ก่อน ANVIL ข้อ 267 (before จบงานเองไม่ได้): AI ตอบสั้น ๆ แล้วพักงานตรงนี้
    write(OUT, stop_piece(PARK, MISSING_WHY))
    sys.exit(0)

if MODE == QUOTE:
    reg = registry()
    more = quote_more(reg)
    _, shown = quote_view(reg, more)
    if more is not None and not shown:  # worker ที่ before จบงานเองไม่ได้
        write(OUT, quote_keep_old("นักค้นรอบค้นเพิ่มไม่ได้หน้าใหม่ที่ดึงได้ (หรือหน้าใหม่ยาวเกินงบแนบ)"))
        sys.exit(0)
    old_doc = read_json(CUT_NAME, "คนยกคำ (3.20) รอบแรก") if more is not None else {}
    old_facts = [f for f in old_doc.get("ข้อเท็จจริง") or [] if isinstance(f, dict) and re.fullmatch(r"T\d+", str(f.get("รหัส")))]
    facts_cap = max(FACTS_MAX - len(old_facts), MORE_FACTS_MIN) if more is not None else FACTS_MAX
    texts = {k: [page_text(p) for p in ps] for k, ps in shown.items()}
    kept, cut, mended = [], [], []
    seen_q = {(f.get("แหล่ง"), flat(f.get("คำยก")), flat(f.get("ข้อความ"))) for f in old_facts}
    for x in [x for x in (r.get("ข้อเท็จจริง") or []) if isinstance(x, dict)]:
        k, q, t = s(x.get("แหล่ง")), s(x.get("คำยก")), s(x.get("ข้อความ"))
        fix = None
        why = ("อ้างแหล่งที่ไม่ได้แนบให้อ่าน" if k not in shown else
               "ข้อความยาวเกิน 300 ตัวอักษร" if len(t) > 300 else
               "ข้อความสั้นเกินไป" if size(t) < 10 else
               f"ข้อความเอ่ยชื่อสำนักข่าว \"{outlet_in(t)}\"" if outlet_in(t) else
               "ข้อความมีลิงก์" if LINK.search(t) else
               "คำพูดของคนถูกตัดด้วย … (ท่อนที่ตัดทิ้งอาจพลิกความหมาย)" if x.get("ชนิด") == "ความเห็น" and ELLIPSIS.search(q) else "")
        if not why:
            gap = quote_gap(q, texts[k])
            if gap:  # แผนแก้ลำต้น 3 ส่วน 3ก: ซ่อมเป็นท่อนจริงจากหน้าเว็บก่อน ซ่อมไม่ได้จึงตัด
                fixed, how = mend_quote(q, texts[k])
                if fixed:
                    fix = {"รหัสที่ตอบ": s(x.get("รหัส")), "แหล่ง": k, "แบบ": how, "คำยกเดิม": q, "คำยกใหม่": fixed}
                    q = fixed
                else:
                    why = f"คำยกไม่พบในหน้าที่แนบ: {gap} (ซ่อมไม่ได้: {how})"
        if not why and len(q) > QUOTE_LONG_MAX:
            why = f"คำยกยาวเกิน {QUOTE_LONG_MAX} ตัวอักษร"
        if not why and (k, flat(q), flat(t)) in seen_q:
            why = "ซ้ำกับข้อก่อนหน้า"
        if not why and len(kept) >= facts_cap:
            why = f"เกิน {facts_cap} ข้อ"
        if why:
            cut.append({"รหัสที่ตอบ": s(x.get("รหัส")), "แหล่ง": k, "ข้อความ": t[:300], "เหตุ": why[:300]})
            continue
        seen_q.add((k, flat(q), flat(t)))
        kept.append({"รหัส": "", "หัวข้อ": x.get("หัวข้อ"), "ข้อความ": t, "แหล่ง": k, "คำยก": q, "ตรวจคำยก": "ตรง",
                     "ชนิด": x.get("ชนิด"), "_ซ่อม": fix})
    # สัญญาไฟล์ข้อ 1.3 (ไฟล์ข้อเท็จจริงลำต้น < 64 KB): ตัดข้อท้าย ๆ จนพอดี ขั้น ค จึงไม่มีทางเกินเพดาน
    while kept and len(json.dumps({"แหล่ง": reg["แหล่ง"], "ข้อเท็จจริง": old_facts + [{k: v for k, v in f.items() if k != "_ซ่อม"} for f in kept]}, ensure_ascii=False, indent=1).encode("utf-8")) > FACTS_JSON_MAX:
        x = kept.pop()
        cut.append({"รหัสที่ตอบ": "", "แหล่ง": x["แหล่ง"], "ข้อความ": x["ข้อความ"], "เหตุ": f"ไฟล์ข้อเท็จจริงเกิน {FACTS_JSON_MAX // 1000} KB"})
    for n, x in enumerate(kept, len(old_facts) + 1):  # รอบค้นเพิ่ม: ข้อใหม่ต่อเลขจากข้อเดิม (ข้อเดิมคงรหัสเดิม)
        x["รหัส"] = f"T{n}"
        fix = x.pop("_ซ่อม")
        if fix:
            mended.append({"รหัส": x["รหัส"], **fix})
    if mended:
        print("โปรแกรมซ่อมคำยก: " + " | ".join(f"{m['รหัส']}←{m['รหัสที่ตอบ'] or '-'} ({m['แหล่ง']}): {m['แบบ']}" for m in mended))
    if cut:
        print("โปรแกรมตัดเอง: " + " | ".join(f"{c['รหัสที่ตอบ'] or '-'} ({c['แหล่ง']}): {c['เหตุ'][:120]}" for c in cut))
    # --- ด่านกลาง (แผนลงผัง ขั้น 3 · คุณTop 6 ธ.ค. 2569 เลือกทาง ก): ยืนยันไม่ได้ = ไม่ไปต่อ (ไม่เสียค่าเขียน แก่นข่าว และกิ่ง)
    # ทาง ก = มีข้อเท็จจริงอย่างน้อย 1 ข้อที่คำยกตรงกับหน้าที่ AI เห็นจริง · ทาง ข (เข้มกว่า: ต้องมีข้อ "เกิดอะไรขึ้น") จดไว้ ไม่ใช้ตัดสิน
    if more is not None:  # รอบค้นเพิ่ม: ข้อเดิมอยู่หน้า ข้อใหม่ต่อท้าย · ข้อเดิมมีอยู่แล้ว จึงไม่มีทางจอดที่ด่านกลาง
        new_ids = [x["รหัส"] for x in kept]
        cut = [*(old_doc.get("ตัดทิ้ง") or []), *[{**c, "รอบ": 2} for c in cut]]
        mended = [*(old_doc.get("ซ่อมคำยก") or []), *mended]
        kept = old_facts + kept
        print(f"รอบค้นเพิ่ม: ข้อเดิม {len(old_facts)} · ข้อใหม่ {len(new_ids)} ({', '.join(new_ids) or '-'})")
    n_ok = len(kept)
    event_ok = any(x["หัวข้อ"] == "เกิดอะไรขึ้น" for x in kept)
    gate_note = (f"ด่านกลาง: คำยกตรง {n_ok} ข้อ · ทาง ก {'ผ่าน' if n_ok else 'จอด'}"
                 f" · ทาง ข (ข้อเกิดอะไรขึ้นที่คำยกตรง) {'ผ่าน' if event_ok else 'จอด'}")
    print(gate_note)
    if not n_ok:
        why = (f"ด่านกลาง: คนยกคำยกคำจากหน้าเว็บที่ดึงมาได้ไม่ได้เลยสักข้อ จึงยืนยันเหตุการณ์ไม่ได้ และไม่ส่งต่อไปเขียนลำต้น แก่นข่าว และกิ่ง "
               f"(ตอบมา {len(cut)} ข้อ ตัดทุกข้อ"
               + (": " + " | ".join(f"{c['รหัสที่ตอบ'] or '-'} ({c['แหล่ง']}): {c['เหตุ'][:160]}" for c in cut[:8]) if cut else "")
               + ") · ดูหน้าที่ดึงมาในโฟลเดอร์ ต้นฉบับ/ ถ้าเห็นว่ายืนยันได้ ปล่อยต่อเองได้")
        write(OUT, stop_piece(UNCONFIRMED, why, note=gate_note))
        sys.exit(0)
    doc = {"ข่าว": code, "หมวด": CAT, "ข้อเท็จจริง": kept, "ตัดทิ้ง": cut, "ซ่อมคำยก": mended,
           "ด่านกลาง": {"คำยกตรง": n_ok, "ทาง ก": "ผ่าน", "ทาง ข": "ผ่าน" if event_ok else "จอด"},
           "แหล่งที่แนบให้อ่าน": sorted(shown, key=lambda k: int(k[1:]))}
    if more is not None:
        doc["แหล่งที่แนบให้อ่าน"] = [*(old_doc.get("แหล่งที่แนบให้อ่าน") or []), *doc["แหล่งที่แนบให้อ่าน"]]
        doc["ค้นเพิ่ม"] = {"ข้อใหม่": new_ids, "แหล่งที่แนบให้อ่าน": sorted(shown, key=lambda k: int(k[1:]))}
        gate_note = f"รอบค้นเพิ่ม: ข้อใหม่ {len(new_ids)} ข้อ · " + gate_note
    files = carry({CUT_NAME} if more is not None else ()) + [{"name": f"{code}/{CUT_NAME}", "text": json.dumps(doc, ensure_ascii=False, indent=1) + "\n"}]
    print(f"ข่าว {code} → {QUOTED} · ข้อเท็จจริงที่คำยกตรง {n_ok} · ตัด {len(cut)} · ส่ง {len(files)} ไฟล์")
    write(OUT, {"port": QUOTED, "files": files, "note": gate_note})
    sys.exit(0)

if MODE == GATE:
    g = gate_inputs()
    if g["skip"]:  # worker ที่ before จบงานเองไม่ได้
        write(OUT, gate_result(g, None, [], "", g["skip"]))
        sys.exit(0)
    said = r.get("คำตอบ")
    known_ids = {f["รหัส"] for f in g["facts"]}
    ids = [i for i in dict.fromkeys(s(x) for x in r.get("รหัสข้อ") or []) if i in known_ids]
    if said not in ("มี", "ไม่มี"):
        write(OUT, {"error": f"ช่อง คำตอบ ต้องเป็น มี หรือ ไม่มี (ได้ {said!r})", "retry": True})
        sys.exit(0)
    if said == "มี" and not ids:
        write(OUT, {"error": f"ตอบ มี แต่ไม่ได้ชี้รหัสข้อที่มีจริง (ได้ {r.get('รหัสข้อ')!r} · รหัสที่มี: {', '.join(sorted(known_ids, key=lambda k: int(k[1:])))}) "
                             "· ให้ชี้รหัส T ของข้อที่ยืนยันเหตุการณ์หลัก หรือตอบ ไม่มี", "retry": True})
        sys.exit(0)
    write(OUT, gate_result(g, said == "มี", ids if said == "มี" else [], "" if said == "มี" else s(r.get("ขาดอะไร"))[:600], ""))
    sys.exit(0)

# ---- คำตอบสั้นที่โปรแกรมประกอบ (แผนแก้ลำต้น 2 · 8 ธ.ค. 2569 · คุณTop "ตกลง ทำเลย") ---------------------------------------
# เดิม AI เขียน "คำตอบสั้น" เป็นข้อความอิสระ แล้วชอบประกาศว่า "ตอบไม่ได้" ทั้งที่มีตัวเลขคู่เทียบในข้อเท็จจริง (5 ใบในการวัด)
# ตอนนี้ AI ตอบ 3 ช่องปิด: ตัวเลขคู่เทียบ (≤ 3 คู่ · รหัส ค่า เมื่อ ของก่อนและหลัง) · ตอบได้เพิ่ม · ยังตอบไม่ได้
# โปรแกรม: คู่ที่รหัสไม่มีหรือค่าไม่อยู่ในข้อความของข้อนั้น = ตัดคู่นั้น (ไม่ถามใหม่) · คิดส่วนต่างและร้อยละเอง
#          ประกอบคำตอบสั้น: คู่ที่ผ่านขึ้นก่อน → ตอบได้เพิ่ม (ต้องอ้าง [T..]) → ยังตอบไม่ได้ · ไฟล์ผลเจาะยังมีหัวข้อคำตอบสั้นเหมือนเดิม
NUM = re.compile(r"(?<![\d.])-?\d[\d,]*(?:\.\d+)?")
PAIR_MAX = 3


def num_of(t: str):
    """ค่าตัวเลขเดียวจากข้อความที่ AI ตอบ (ตัดจุลภาคและช่องว่าง) · ไม่ใช่ตัวเลขเดียว = None"""
    found = NUM.findall(str(t or "").replace(" ", ""))
    if len(found) != 1:
        return None
    try:
        return float(found[0].replace(",", ""))
    except ValueError:
        return None


def nums_in(t: str) -> set:
    out = set()
    for x in NUM.findall(str(t or "")):
        try:
            out.add(float(x.replace(",", "")))
        except ValueError:
            pass
    return out


def fmt(v: float, like: list) -> str:
    """ตัวเลขแบบมีจุลภาค ทศนิยมเท่าตัวเลขต้นทางที่มากที่สุด"""
    dp = max((len(x.split(".")[1]) if "." in x else 0) for x in like)
    return f"{v:,.{dp}f}"


def short_answer(rec: dict, by_id: dict, notes: list) -> tuple:
    """(คำตอบสั้นที่ประกอบแล้ว, ข้อความสรุปของคู่ตัวเลข) · notes = รายการ "โปรแกรมซ่อมเอง" ของงานนี้"""
    lines, kept = [], 0
    pairs = [p for p in (rec.get("ตัวเลขคู่เทียบ") or []) if isinstance(p, dict)]
    for i, p in enumerate(pairs[:PAIR_MAX], 1):
        a, b = p.get("ก่อน") or {}, p.get("หลัง") or {}
        ka, kb = s(a.get("รหัส")), s(b.get("รหัส"))
        va, vb = num_of(a.get("ค่า")), num_of(b.get("ค่า"))
        why = ("รหัสที่ไม่มีในรายการ" if ka not in by_id or kb not in by_id else
               "ค่าไม่ใช่ตัวเลขเดียว" if va is None or vb is None else
               f"ค่า {s(a.get('ค่า'))} ไม่อยู่ในข้อความของ {ka}" if va not in nums_in(by_id[ka].get("ข้อความ")) | nums_in(by_id[ka].get("คำยก")) else
               f"ค่า {s(b.get('ค่า'))} ไม่อยู่ในข้อความของ {kb}" if vb not in nums_in(by_id[kb].get("ข้อความ")) | nums_in(by_id[kb].get("คำยก")) else
               "ก่อนกับหลังเป็นค่าเดียวกันจากข้อเดียวกัน" if ka == kb and s(a.get("เมื่อ")) == s(b.get("เมื่อ")) and va == vb else "")
        if why:
            notes.append(f"คำตอบสั้น: ตัดคู่ตัวเลขที่ {i} ({why})")
            continue
        unit, what = s(p.get("หน่วย")), s(p.get("วัดอะไร")) or "ตัวเลข"
        raw = [str(NUM.findall(str(a.get("ค่า")).replace(" ", ""))[0]), str(NUM.findall(str(b.get("ค่า")).replace(" ", ""))[0])]
        d = vb - va
        move = "เท่าเดิม" if d == 0 else ("เพิ่มขึ้น" if d > 0 else "ลดลง")
        if d == 0:
            change = move
        elif "%" in unit or "เปอร์เซ็นต์" in unit:
            change = f"{move} {fmt(abs(d), raw)} จุด"
        else:
            change = f"{move} {fmt(abs(d), raw)} {unit}".rstrip() + (f" หรือ {abs(d) / abs(va) * 100:,.2f}%" if va else "")
        when = f" ({s(a.get('เมื่อ')) or 'ก่อน'} → {s(b.get('เมื่อ')) or 'หลัง'})"
        cite = f"[{ka}]" + (f" [{kb}]" if kb != ka else "")
        lines.append(f"{what}: {fmt(va, raw[:1])} → {fmt(vb, raw[1:])} {unit}".rstrip() + f"{when} {change} (โปรแกรมคำนวณ) {cite}")
        kept += 1
    if len(pairs) > PAIR_MAX:
        notes.append(f"คำตอบสั้น: เก็บตัวเลขคู่ {PAIR_MAX} คู่แรก ตัด {len(pairs) - PAIR_MAX} คู่")
    for t in [s(x) for x in (rec.get("ตอบได้เพิ่ม") or []) if s(x)]:
        if IDREF.search(t):
            lines.append(t)
        else:
            notes.append(f"คำตอบสั้น: ตัดข้อตอบได้เพิ่มที่ไม่อ้างรหัสข้อเท็จจริง ({t[:60]})")
    left = [s(x) for x in (rec.get("ยังตอบไม่ได้") or []) if s(x)]
    if left:
        lines.append("ยังตอบไม่ได้: " + " · ".join(left))
    return "\n".join(lines), f"ตัวเลขคู่ผ่าน {kept} จาก {len(pairs)}"


if MODE == WRITE:
    reg = registry()
    cut_doc = read_json(CUT_NAME, "คนยกคำ (3.20)")
    facts = [f for f in cut_doc.get("ข้อเท็จจริง") or [] if isinstance(f, dict) and re.fullmatch(r"T\d+", str(f.get("รหัส")))]
    used_s = list(dict.fromkeys(f["แหล่ง"] for f in facts if f.get("แหล่ง") in reg["แหล่ง"]))
    facts = [f for f in facts if f.get("แหล่ง") in reg["แหล่ง"]]
    if not facts:
        write(OUT, {"error": f"{CUT_NAME} ไม่มีข้อเท็จจริงที่อ้างแหล่งใน {REG_NAME} · ต้องแก้ที่ 3.20 คนยกคำ", "retry": False})
        sys.exit(0)
    known = {f["รหัส"] for f in facts} | set(used_s)
    r["คำตอบสั้น"], pair_note = short_answer(r, {f["รหัส"]: f for f in facts}, repaired)
    # --- โปรแกรมซ่อมเอง (ไม่ตีกลับ): ตัดออกเท่านั้น ไม่เติมไม่แต่งเนื้อ (คุณTop 5 ธ.ค. "ดึงไม่ได้ให้ข้าม อย่าเมค")
    for f in SECTIONS:
        orig = str(r.get(f) or "")
        t = re.sub(r"^(\s*)#{1,2}(?=\s)", r"\1###", orig, flags=re.M)  # กติกาเขียนหัวข้อ ## เอง: หัวข้อของ AI ลดเป็น ###
        if t != orig:
            repaired.append(f"ส่วน {f}: หัวข้อ # หรือ ## ลดเป็น ###")
        if LINK.search(t):
            t = LINK.sub("", t)
            repaired.append(f"ส่วน {f}: ตัดลิงก์ในเนื้อหา (ลิงก์อยู่ในทะเบียนแหล่ง)")
        bad = set(IDREF.findall(t)) - known
        if bad:
            t = drop_claims(t, bad)
            repaired.append(f"ส่วน {f}: ตัดข้ออ้างที่พิงรหัสที่ไม่มี {', '.join(sorted(bad))}")
        if outlet_in(t):
            t = cut_outlets(t)
            repaired.append(f"ส่วน {f}: ตัดท่อนที่เอ่ยชื่อสำนักข่าว")
        if size(t) < SECTION_MIN:
            t = CUT_NOTE if size(orig) >= SECTION_MIN else SHORT_NOTE
            repaired.append(f"ส่วน {f}: สั้นเกินไป ใส่ข้อความแจ้งแทน")
        r[f] = t
    gaps = []
    for g in [str(x) for x in (r.get("ช่องว่างและข้อขัดกัน") or []) if s(x)]:
        g = LINK.sub("", g)
        bad = set(IDREF.findall(g)) - known
        g = drop_claims(g, bad) if bad else g
        g = cut_outlets(g) if outlet_in(g) else g
        if s(g):
            gaps.append(s(g))
    if len(gaps) != len([x for x in (r.get("ช่องว่างและข้อขัดกัน") or []) if s(x)]):
        repaired.append("ช่องว่างและข้อขัดกัน: ตัดข้อที่เหลือแต่ชื่อสำนักข่าวหรือรหัสที่ไม่มี")
    if repaired:
        print("โปรแกรมซ่อมเอง: " + " | ".join(repaired))
    # --- ไฟล์ของกล่องนี้ (ชุดเดิมของนักเจาะ): ไฟล์ขาเข้าทุกไฟล์ ยกเว้นไฟล์ระหว่างขั้นและต้นฉบับของแหล่งที่ไม่มีข้อเท็จจริงเหลือ
    srcs = [{"รหัส": k, **reg["แหล่ง"][k]} for k in sorted(used_s, key=lambda k: int(k[1:]))]
    drop_src = [k for k in reg["แหล่ง"] if k not in used_s]
    skip = {REG_NAME, CUT_NAME, GATE_NAME, ASK_NAME} | {n for k in drop_src for n in reg["แหล่ง"][k].get("ไฟล์ต้นฉบับ") or []}
    files = carry(skip)
    notes = [x for x in reg.get("สมุดคิด") or [] if isinstance(x, dict)]
    sub_fail = [(x.get("url", ""), x.get("เหตุ", ""), x.get("หน้าแม่", "")) for x in reg.get("PDF ที่เปิดไม่ได้") or []
                if isinstance(x, dict) and x.get("หน้าแม่") in {s(v.get("url")) for v in srcs}]
    src_fail = {}  # แหล่งที่ดึงไม่ได้ถูกตัดตั้งแต่ขั้น ก (AI ขั้น ข ค ไม่เคยเห็น) จึงไม่มีในทะเบียนแหล่ง · บันทึกไว้ในหัวไฟล์แทน
    cell = lambda x: s(x).replace("|", "/") or "-"  # noqa: E731
    news_date = (re.search(r"^- เวลา:\s*(.+)$", raw_text, re.M) or [None, "ไม่ระบุในข่าวต้นทาง"])[1].strip()
    reader = section(sheet_text, "ผู้อ่านหลัก") or "ไม่ระบุในใบงาน"
    try:
        label = json.loads((job / label_file).read_text(encoding="utf-8-sig")).get("หมวดเจาะ") if label_file else None
    except ValueError:
        label = None
    SUBCATS = CATS[CAT]
    subcat = s(reg.get("subcat")) if s(reg.get("subcat")) in SUBCATS else ""
    sheet_sub = (re.search(r"^- subcat:\s*(\S+)", sheet_text, re.M) or [None, ""])[1]
    fetched_fail = reg.get("ดึงไม่ได้") or {}
    _gp = pick(re.escape(GATE_NAME))
    try:
        gate_seen = json.loads((job / _gp).read_text(encoding="utf-8-sig")) if _gp else {}
    except ValueError:
        gate_seen = {}
    gate_seen = gate_seen if isinstance(gate_seen, dict) else {}
    steps = (f"- ลำต้นย่อย (ขั้น 3.5): นักค้นได้แหล่งที่ดึงหน้าได้ {len(reg['แหล่ง'])} แหล่ง"
             + (f" (ดึงไม่ได้และตัดทิ้ง {len(fetched_fail)}: {', '.join(fetched_fail)})" if fetched_fail else "")
             + f" · คนยกคำผ่าน {len(facts)} ข้อ ตัด {len(cut_doc.get('ตัดทิ้ง') or [])} ข้อ"
             + (f" (โปรแกรมซ่อมคำยก {len(cut_doc['ซ่อมคำยก'])} ข้อ)" if cut_doc.get("ซ่อมคำยก") else "")
             + (f" · ค้นเพิ่ม 1 รอบ ได้แหล่งใหม่ {len(more_s)} แหล่ง ({', '.join(more_s) or '-'})"
                if (more_s := (reg.get("ค้นเพิ่ม") or {}).get("แหล่งใหม่")) is not None else "")
             + (f" · ด่านยืนยันเหตุการณ์: {gate_seen.get('ผล')}" + (f" ({', '.join(gate_seen.get('ข้อที่ยืนยัน') or [])})" if gate_seen.get("ข้อที่ยืนยัน") else "")
                + (": ยังไม่มีข้อที่ยืนยันเหตุการณ์หลักของข่าว" if gate_seen.get("ผล") == "ยังไม่มีข้อยืนยัน" else "") if gate_seen else "")
             + (f" · แหล่งที่ไม่มีข้อเท็จจริงเหลือไม่ส่งต่อ {', '.join(drop_src)}" if drop_src else "")
             + (f" · คนเขียนซ่อม {len(repaired)} จุด" if repaired else ""))
    head = [f"- รหัสข่าว: {code}",
            f"- หมวด: {CAT}" + (f" (ชิ้นนี้ติดป้ายหมวด {label} แต่มาเข้ากล่องหมวด {CAT})" if label and label != CAT else ""),
            f"- subcat: {subcat or sheet_sub or 'ไม่ระบุ'}" + (f" (ใบงานระบุ {sheet_sub})" if subcat and sheet_sub and subcat != sheet_sub else ""), f"- วันที่ข่าว: {news_date}", f"- ผู้อ่านหลัก: {reader[:300]}",
            f"- วันที่เจาะ: {datetime.date.today().isoformat()}", steps[:1500]]
    n_src_files = sum(len(x.get("ไฟล์ต้นฉบับ") or []) for x in srcs)
    links = ["## ไฟล์ที่ส่งต่อ", "",
             *([f"- ข่าวต้นทาง: [{rel[raw]}]({rel[raw]})"] if raw else ["- ข่าวต้นทาง: ไม่มีในขาเข้า"]),
             f"- ข้อมูลคัดข่าว (รหัส ลิงก์ข่าว ชื่อที่ห้ามเอ่ย): [{rel[sort_file]}]({rel[sort_file]})",
             *([f"- ใบงาน: [{rel[sheet]}]({rel[sheet]})"] if sheet else ["- ใบงาน: ไม่มีในขาเข้า"]),
             f"- ข้อเท็จจริงลำต้นสำหรับโปรแกรม: [{FACTS_NAME}]({FACTS_NAME})",
             *(["- ข้อเสนอเดิม: [ข้อเสนอเดิม/](ข้อเสนอเดิม/)"] if any(rel[p].startswith("ข้อเสนอเดิม/") for p in inputs) else []),
             *(["- ไฟล์จากงานก่อน: [แนบจากงานก่อน/](แนบจากงานก่อน/)"] if any(f["name"].startswith(f"{code}/แนบจากงานก่อน/") for f in files) else []),
             *([f"- ต้นฉบับจากเว็บ (สคริปต์ดึงมาเก็บตรงตัว ไม่ผ่าน AI): [ต้นฉบับ/](ต้นฉบับ/) {n_src_files} ไฟล์"] if n_src_files else []), ""]
    marks = {f["รหัส"]: ("ตรง", "") for f in facts}  # ขั้น ข ตัดข้อที่ไม่ตรงทิ้งแล้ว ทุกข้อที่เหลือคำยกตรงกับหน้าที่ดึงได้
    tally = {m: sum(1 for v, _ in marks.values() if v == m) for m in CHECKS}
    src_by = {x["รหัส"]: x for x in srcs}

    def fact_line(x: dict) -> str:
        k = s(x.get("รหัส"))
        mark, why = marks[k]
        sx = src_by.get(s(x.get("แหล่ง")), {})
        return (f"- **{k}** {s(x.get('ข้อความ'))} · {x.get('ชนิด')} · แหล่ง {s(x.get('แหล่ง'))} {s(sx.get('ชื่อเอกสาร'))[:120]}"
                f" · คำยก: “{s(x.get('คำยก'))}” · ตรวจคำยก: {mark}" + (f" ({why[:160]})" if mark != "ตรง" else ""))

    body = [f"# ผลเจาะ v2 — {code}", "", *head,
            f"- ตรวจคำยก (โปรแกรม): ตรง {tally['ตรง']} · ไม่พบในต้นฉบับ {tally['ไม่พบในต้นฉบับ']} · ไม่มีต้นฉบับ {tally['ไม่มีต้นฉบับ']} ข้อ", ""]
    for f, h in SECTIONS.items():
        body += [h, "", str(r.get(f) or "").strip(), ""]
        mine_facts = [x for x in facts if x.get("หัวข้อ") == f]
        if mine_facts:
            body += ["ข้อเท็จจริงในส่วนนี้:", "", *[fact_line(x) for x in mine_facts], ""]
    body += ["## สมุดคิด", "", "บันไดคิดของนักเจาะ: รู้อะไรแล้ว → จะถามอะไรต่อ → เพราะอะไร → ไปดูที่ไหน → เจออะไร", ""]
    body += [f"{k}. **ขั้น {x.get('ขั้น')}** · รู้แล้ว: {s(x.get('รู้แล้ว'))} · จะถามต่อ: {s(x.get('จะถามต่อ'))} · เพราะ: {s(x.get('เพราะ'))}"
             f" · ไปดู: {s(x.get('ไปดู'))} · เจอ: {s(x.get('เจอ'))}" for k, x in enumerate(notes, 1)]
    body += ["", "## ช่องว่างและข้อขัดกัน", "", *([f"- {g}" for g in gaps] or ["- นักเจาะไม่ได้บันทึกช่องว่าง"])]
    if src_fail or sub_fail:
        body += [*[f"- แหล่ง {k} ยังไม่มีต้นฉบับให้ตรวจ: {e}" for k, e in src_fail.items()],
                 *[f"- PDF บนหน้าของแหล่งที่เปิดไม่ได้: {u} · {e}" for u, e, _ in sub_fail]]
    body += ["", "## ทะเบียนแหล่ง", "", "| แหล่ง | ผู้ออกเอกสาร | ชื่อเอกสาร | วันที่เผยแพร่ | ชนิด | ต้นฉบับ | ลิงก์ |", "|---|---|---|---|---|---|---|"]
    src_json = {}
    for x in srcs:
        k = s(x.get("รหัส"))
        names = [n for n in x.get("ไฟล์ต้นฉบับ") or [] if isinstance(n, str)]
        body.append(f"| {k} | {cell(x.get('ผู้ออกเอกสาร'))} | {cell(x.get('ชื่อเอกสาร'))} | {cell(x.get('วันที่เผยแพร่'))} | "
                    f"{cell(x.get('ชนิดแหล่ง'))} | {cell(' '.join(names) or src_fail.get(k, 'ไม่ได้ดึง'))} | {s(x.get('url'))} |")
        src_json[k] = {"url": s(x.get("url")), "ผู้ออกเอกสาร": s(x.get("ผู้ออกเอกสาร")), "ชื่อเอกสาร": s(x.get("ชื่อเอกสาร")),
                       "วันที่เผยแพร่": s(x.get("วันที่เผยแพร่")), "ชนิดแหล่ง": x.get("ชนิดแหล่ง"), "ไฟล์ต้นฉบับ": names,
                       "ดึง": "ได้" if names else src_fail.get(k, "ไม่ได้ดึง")}
    body += ["", *links]
    facts_doc = {"ข่าว": code, "หมวด": CAT, "แหล่ง": src_json,
                 "ข้อเท็จจริง": [{"รหัส": s(x.get("รหัส")), "หัวข้อ": x.get("หัวข้อ"), "ข้อความ": s(x.get("ข้อความ")),
                                 "แหล่ง": s(x.get("แหล่ง")), "คำยก": s(x.get("คำยก")), "ตรวจคำยก": marks[s(x.get("รหัส"))][0],
                                 "ชนิด": x.get("ชนิด")} for x in facts]}
    blob = json.dumps(facts_doc, ensure_ascii=False, indent=1)
    files.append({"name": f"{code}/{DIG_NAME}", "text": "\n".join(body) + "\n"})
    files.append({"name": f"{code}/{FACTS_NAME}", "text": blob + "\n"})
    gate = cut_doc.get("ด่านกลาง") or {}
    gate_note = (f"ด่านกลาง: คำยกตรง {len(facts)} ข้อ · ทาง ก ผ่าน · ทาง ข (ข้อเกิดอะไรขึ้นที่คำยกตรง) {gate.get('ทาง ข', '-')}"
                 + f" · {pair_note}" + (f" · ซ่อม {len(repaired)} จุด" if repaired else ""))
    print(f"ข่าว {code} → {PASS} · แหล่ง {len(srcs)} · ข้อเท็จจริง {len(facts)} (คำยกตรงทุกข้อ) · ส่ง {len(files)} ไฟล์")
    write(OUT, {"port": PASS, "files": files, "note": gate_note})
    sys.exit(0)


# ======================================================================================================================
# ขั้น ก · นักค้น (after): ตรวจแหล่ง → ดึงหน้า → ส่งต่อ
# ======================================================================================================================
SUBCATS = CATS[CAT]
cut_before = []  # [(แหล่งตามที่ AI ตอบ, เหตุที่ตัดก่อนดึง)]
NOW = datetime.datetime.now(ICT)
BLOCKED = block_listed(block_read(), NOW)  # บัญชีเว็บดึงไม่ได้ ณ ตอนตรวจแหล่ง
block_cut = []  # เว็บที่ตัดเพราะอยู่ในบัญชี
# รอบค้นเพิ่ม (แผนแก้ลำต้น 4): ทะเบียนเดิมอยู่ในชิ้น · ลิงก์ที่มีแล้ว (ดึงได้ ดึงไม่ได้ หรือตัดไปแล้ว) ไม่รับซ้ำ · เลข S ต่อจากของเดิม
more = ask_doc() is not None and pick(re.escape(REG_NAME)) is not None
old_reg = read_json(REG_NAME, "นักค้นรอบแรก") if more else {}
old_urls = ({plain(s(x.get("url"))) for x in (old_reg.get("แหล่ง") or {}).values() if isinstance(x, dict)}
            | {plain(s(x.get("url"))) for x in (old_reg.get("ดึงไม่ได้") or {}).values() if isinstance(x, dict)}
            | {plain(s(x.get("url"))) for x in old_reg.get("ตัดก่อนดึง") or [] if isinstance(x, dict)}) - {""}
S0 = 1 + max([int(k[1:]) for k in [*(old_reg.get("แหล่ง") or {}), *(old_reg.get("ดึงไม่ได้") or {})] if re.fullmatch(r"S\d+", k)] or [0])


def link_why(u: str) -> str:
    """เหตุที่ลิงก์ใช้ไม่ได้ ข้อความเดียวกับที่นักเจาะเดิมตีกลับ (ใช้บอก AI ตอนให้ค้นใหม่)"""
    why = ("ลิงก์นี้เพี้ยน (ตัวอักษรไทยหรือ % แทรกในรหัสลิงก์) และไม่ตรงกับลิงก์ใดในไฟล์ที่แนบหรือหน้าที่ค้นเจอ" if bent(u) else
           "ลิงก์นี้ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา (ทั้งในผลค้นหาและหน้าที่เปิดได้) และไม่มีในไฟล์ที่แนบ")
    g = nearest(u)
    return why + (f" · {where_apart(u, g)}" if g else "")


kept = []
for x in [x for x in (r.get("แหล่ง") or []) if isinstance(x, dict)]:
    u = s(x.get("url"))
    n = len(wrong)
    g = mended(u) if u else u
    if not re.fullmatch(r"https?://\S+", g or ""):
        cut_before.append((x, "url ต้องเป็นลิงก์เต็มที่ขึ้นต้นด้วย http หรือ https"))
    elif len(wrong) > n:
        cut_before.append((x, link_why(u)))
    elif plain(g) in story or host(g).removeprefix("www.") == NEWS_HOST:
        cut_before.append((x, "เป็นข่าวต้นทางเองหรือหน้าอื่นของเว็บต้นทาง (อยู่ในแฟ้มแล้ว 6.2 ดึงเป็นรหัส R เอง)"))
    elif site_of(g) in BLOCKED:
        cut_before.append((x, f"เว็บ {site_of(g)} อยู่ในบัญชีเว็บดึงไม่ได้ของเครื่องนี้ ({s(BLOCKED[site_of(g)].get('เหตุล่าสุด'))[:80]}) "
                              "โปรแกรมไม่เข้าซ้ำ · ใช้หน้าอื่นที่ลงข้อเท็จจริงเดียวกันแทน"))
        block_cut.append(site_of(g))
    elif plain(g) in {plain(s(v.get("url"))) for v in kept}:
        cut_before.append((x, "ลิงก์ซ้ำกับแหล่งก่อนหน้า"))
    elif plain(g) in old_urls:
        cut_before.append((x, "มีแล้วจากรอบแรก (ดึงได้ ดึงไม่ได้ หรือตัดไปแล้ว) โปรแกรมเก็บผลเดิมไว้ ไม่ต้องใส่ซ้ำ"))
    elif not (s(x.get("ผู้ออกเอกสาร")) and s(x.get("ชื่อเอกสาร"))):
        cut_before.append((x, "ช่อง ผู้ออกเอกสาร หรือ ชื่อเอกสาร ว่าง (ไม่รู้ว่าเป็นเอกสารของใคร)"))
    elif len(kept) >= (MORE_SRC_MAX if more else SRC_MAX):
        cut_before.append((x, f"เกิน {MORE_SRC_MAX if more else SRC_MAX} แหล่ง" + (" (รอบค้นเพิ่ม)" if more else "")))
    else:
        kept.append({**x, "url": g})
for x, why in cut_before:
    repaired.append(f"ตัดแหล่ง {s(x.get('รหัส')) or '-'} ก่อนดึง: {why[:200]}")
srcs = []
for n, x in enumerate(kept, S0):
    srcs.append({"รหัส": f"S{n}", "url": s(x.get("url")), "ผู้ออกเอกสาร": s(x.get("ผู้ออกเอกสาร")), "ชื่อเอกสาร": s(x.get("ชื่อเอกสาร")),
                 "วันที่เผยแพร่": s(x.get("วันที่เผยแพร่")), "ชนิดแหล่ง": x.get("ชนิดแหล่ง") if x.get("ชนิดแหล่ง") in SRC_KINDS else "",
                 "ใช้ตอบหัวข้อ": [t for t in dict.fromkeys(x.get("ใช้ตอบหัวข้อ") or []) if t in TOPICS]})
sheet_sub = (re.search(r"^- subcat:\s*(\S+)", sheet_text, re.M) or [None, ""])[1]
subcat = s(r.get("subcat"))
if subcat not in SUBCATS:
    repaired.append(f"subcat {subcat or 'ว่าง'} ไม่อยู่ในรายการของหมวด {CAT}: ใช้ " + (sheet_sub if sheet_sub in SUBCATS else "ไม่ระบุ"))
    subcat = sheet_sub if sheet_sub in SUBCATS else ""
# สมุดคิด: ลิงก์ที่ตรวจไม่ผ่านกับชื่อสำนักข่าว ตัดท่อนนั้น (สมุดคิดไปถึงผลเจาะ) · ขั้นที่ไม่อยู่ในบันไดไม่เก็บ
notes = []
for x in [x for x in (r.get("สมุดคิด") or []) if isinstance(x, dict) and x.get("ขั้น") in TOPICS]:
    rung = {"ขั้น": x["ขั้น"]}
    for f in RUNG_FIELDS:
        t = str(x.get(f) or "")
        n = len(wrong)
        t2 = mended(t)
        t = LINK.sub("", t) if len(wrong) > n else t2
        t = (cut_outlets(t) or "ดูเอกสารต้นตอ") if outlet_in(t) else t
        rung[f] = s(t)
    notes.append(rung)
fetch = srcs
files = carry({REG_NAME} if more else ())  # รอบค้นเพิ่ม: ทะเบียนเดิมรวมเข้าทะเบียนใหม่ข้างล่าง (ไม่เก็บสองฉบับ)
# ---- ลอกจาก ../นักเจาะ/นักเจาะ.rules.py บรรทัด 795–1266 ทุกตัวอักษร (6 ธ.ค. 2569) ----------
import base64
import html.parser
import os
import tempfile
import threading
import time
import types
import urllib.parse
import zlib

FETCH_BUDGET = 80
SUB_MAX = 2  # PDF ที่เปิดดึงเนื้อต่อจากหน้าสารบัญหนึ่งหน้า
SUB_DAYS = 31  # "เดือนที่ผ่านมา": วันที่ในชื่อไฟล์ไม่เก่ากว่านี้
SUB_TOTAL = 300_000  # ไบต์ (UTF-8) รวมของเนื้อ PDF ที่เปิดต่อทั้งงาน เกินแล้วไม่เก็บ ไม่ตัดครึ่ง
SUB_STOP = 10  # วินาทีท้ายงบที่ไม่เริ่มเปิด PDF ใหม่แล้ว
DATE_IN_NAME = re.compile(r"(?<!\d)(20\d\d)[-_]?(0[1-9]|1[0-2])[-_]?(0[1-9]|[12]\d|3[01])(?!\d)")
MAIN_MIN = 200  # เนื้อหาหลักสั้นกว่านี้ = สงสัยว่าเลือกผิดกรอบ เก็บทั้งหน้าแทน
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


FT_SHA = "627b2c5defdd2b513832b110d2acbfb2f73faba6a8f4d66147cb3ab18f785ed2"
FT_B64 = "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"
threads = []
src_text = {}  # รหัสแหล่ง → [(ชื่อไฟล์ในชิ้น, ข้อความที่เก็บ)]
src_fail, sub_fail = {}, []  # รหัสแหล่ง → เหตุที่ดึงไม่ได้ · [(ที่อยู่ PDF, เหตุ, หน้าแม่)]
if fetch:
    ft_src = zlib.decompress(base64.b64decode(FT_B64)).decode("utf-8")
    if hashlib.sha256(ft_src.encode("utf-8")).hexdigest() != FT_SHA:
        write("_form_result.json", {"error": "ตัวดึงหน้าเว็บที่ฝังในกติกาเสีย (sha ไม่ตรง) ต้องให้ผู้ดูแลกล่องแก้", "retry": False})
        sys.exit(0)
    ft = types.ModuleType("fetch_text")
    exec(compile(ft_src, "fetch_text.py", "exec"), ft.__dict__)
    got, sub = {}, {}  # ลำดับหน้า → ผลดึง · (ลำดับหน้า, ลำดับ PDF) → ผลดึง
    docs, picks = {}, {}  # ลำดับหน้า → [(ข้อความลิงก์, ที่อยู่เต็ม)] · ลำดับหน้า → ([(ลำดับ, วันที่, ข้อความลิงก์, ที่อยู่)], วิธีเลือก)
    asked = {plain(s(x.get("url"))) for x in srcs}  # PDF ที่ AI ใส่เป็นแหล่งเองแล้ว ไม่ต้องเปิดซ้ำ
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).date()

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
                core, how_core = main_text(decode_page(raw_b, kind))
                if core and len(core) < len(text):
                    text, what = core, f"หน้า HTML เฉพาะเนื้อหาหลัก ({how_core} · ตัดเมนู ส่วนด้านข้าง ปุ่ม โฆษณา และข่าวอื่นของเว็บ)"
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
                    pages_p, bad = ft.pdf_pages(tmp)
                finally:
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
                if bad:
                    return None, f"PDF อ่านไม่ได้ {len(bad)} จาก {len(pages_p)} หน้า (หน้า {', '.join(map(str, bad[:10]))})", "", []
                text, what = "\n\n".join(ft.clean_pdf(p) for p in pages_p if p), f"PDF {len(pages_p)} หน้า"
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

    def grab_sub(n: int, k: int, url: str) -> None:
        sub[(n, k)] = read(url)

    def grab(n: int, url: str) -> None:
        got[n] = read(url)
        docs[n] = got[n][3]
        if got[n][0] is None or not docs[n] or time.monotonic() - started > FETCH_BUDGET - SUB_STOP:
            return
        chosen, how = pick_pdfs(docs[n])
        picks[n] = (chosen, how)
        for k, _, _, u in chosen:  # เพิ่มเธรดก่อนจบ grab: ตัวหลักที่ join เธรดนี้เสร็จแล้วจะเห็นเธรดลูกในรายการเสมอ
            t = threading.Thread(target=grab_sub, args=(n, k, u), daemon=True)
            t.start()
            threads.append(t)

    started = time.monotonic()
    for x in fetch:
        t = threading.Thread(target=grab, args=(int(s(x.get("รหัส"))[1:]), s(x.get("url"))), daemon=True)
        t.start()
        threads.append(t)
    for t in threads:  # รายการยาวขึ้นได้ระหว่างวน (เธรดเปิด PDF ต่อ)
        t.join(max(0.0, FETCH_BUDGET - (time.monotonic() - started)))
    when = ft.now_ict()
    taken = {f["name"] for f in files}
    sub_left = SUB_TOTAL

    def free_name(name: str) -> str:
        while name in taken:
            name = name[:-3] + "-ใหม่.md"
        taken.add(name)
        return name

    for x in fetch:
        sid, url = s(x.get("รหัส")), s(x.get("url"))
        n = int(sid[1:])
        text, err, what, _ = got.get(n) or (None, f"ดึงไม่เสร็จใน {FETCH_BUDGET} วินาที", "", [])
        if text is None:
            src_fail[sid] = err; continue
        start, end = s(x.get("คำขึ้นต้น")), s(x.get("คำปิดท้าย"))
        a, b, cut = 0, len(text), []
        hits = ft.find_all(text, start) if start else []
        if hits:
            a = hits[0].start(); cut.append("เริ่มที่คำขึ้นต้น")
        elif start:
            cut.append("ไม่พบคำขึ้นต้น จึงเก็บตั้งแต่ต้นหน้า")
        hits = [h for h in ft.find_all(text, end) if h.start() >= a] if end else []
        if hits:
            b = hits[-1].end(); cut.append("จบที่คำปิดท้าย")
        elif end:
            cut.append("ไม่พบคำปิดท้าย จึงเก็บถึงท้ายหน้า")
        part = text[a:b].strip()
        if len(part) < 200 and len(text) > len(part):  # จุดตัดผิดจนเหลือน้อย: เก็บทั้งหน้าแทน
            part, cut = text, ["จุดตัดเหลือข้อความน้อยเกินไป จึงเก็บทั้งหน้า"]
        site = re.sub(r"[^A-Za-z0-9.-]+", "-", host(url)).strip("-.") or "web"
        name = free_name(f"{code}/ต้นฉบับ/ต้นฉบับ-{n}-{site}.md")
        chosen, how = picks.get(n) or ([], "")
        made, kept = {}, []
        for k, day, nm, u in chosen:
            stext, serr, swhat, _ = sub.get((n, k)) or (None, f"ดึงไม่เสร็จใน {FETCH_BUDGET} วินาที", "", [])
            sz = len(stext.encode("utf-8")) if stext is not None else 0
            if stext is not None and sz > sub_left:
                stext, serr = None, f"ขนาด {sz:,} ไบต์ เกินงบเนื้อ PDF ที่เหลือของงานนี้ ({sub_left:,} จาก {SUB_TOTAL:,} ไบต์) จึงไม่ได้เก็บ"
            if stext is None:
                sub_fail.append((u, serr, url)); continue
            sub_left -= sz
            stem = re.sub(r"[^A-Za-z0-9.-]+", "-", urllib.parse.unquote(urllib.parse.urlsplit(u).path.rsplit("/", 1)[-1]))
            stem = re.sub(r"\.pdf$", "", stem, flags=re.I).strip("-.")[:60] or "pdf"
            sname = free_name(f"{code}/ต้นฉบับ/ต้นฉบับ-{n}-{k}-{stem}.md")
            snote = " · ".join(["ดึงโดยสคริปต์ของกล่อง ไม่ผ่าน AI", swhat, f"เปิดจากลิงก์บนหน้า {url}", how, f"{len(stext):,} ตัวอักษร"])
            shead = [f"Source: {s(x.get('ผู้ออกเอกสาร'))}", f"Document: {nm or 'PDF'} · {stem} (เอกสารบนหน้า {s(x.get('ชื่อเอกสาร'))})",
                     f"Published: {day + ' (จากวันที่ในชื่อไฟล์)' if day else 'ไม่ระบุ'}", f"URL: {u}", f"Retrieved: {when}",
                     f"Note: {snote}", f"แหล่ง: {sid}"]
            files.append({"name": sname, "text": "\n".join(shead) + "\n\n" + stext + "\n"})
            made[u] = sname[len(code) + len("/ต้นฉบับ/"):]
            kept.append((sname[len(code) + 1:], stext))
        whole = "เก็บทั้งกรอบเนื้อหาหลัก" if "เฉพาะเนื้อหาหลัก" in what else "เก็บทั้งหน้า"
        note = " · ".join(["ดึงโดยสคริปต์ของกล่อง ไม่ผ่าน AI", what, *(cut or [whole]), f"{len(part):,} ตัวอักษร"]
                          + ([f"เปิด PDF บนหน้านี้แล้ว {len(made)} ไฟล์ ({how}): {', '.join(made.values())}"] if made else [])
                          + (["ข้อความน้อย อาจเป็นหน้าที่ต้องรัน JavaScript หรือต้องล็อกอิน"] if len(part) < 300 else []))
        head_lines = [f"Source: {s(x.get('ผู้ออกเอกสาร'))}", f"Document: {s(x.get('ชื่อเอกสาร'))}",
                      f"Published: {s(x.get('วันที่เผยแพร่')) or 'ไม่ระบุ'}", f"URL: {url}", f"Retrieved: {when}", f"Note: {note}",
                      f"แหล่ง: {sid}"]
        files.append({"name": name, "text": "\n".join(head_lines) + "\n\n" + part + "\n"})
        src_text[sid] = [(name[len(code) + 1:], part)] + kept  # หน้าหลักก่อน PDF ของหน้านั้น
# ---- จบส่วนที่ลอก (บรรทัด 795–1266) ----------
# ---- (ลำต้นย่อย) งบเนื้อต้นฉบับ: ตัดแต่ละไฟล์ให้รวมไม่เกิน PAGE_TOTAL (เหตุผลที่ PAGE_TOTAL ข้างบน) · ไฟล์ที่ตัดบอกไว้ในบรรทัด Note:
_own = [f for f in files if "text" in f and f["name"].startswith(f"{code}/ต้นฉบับ/")]
_bodies = [f["text"].partition("\n\n") for f in _own]
for f, (h, _, b), cap in zip(_own, _bodies, fair_caps([len(b.encode("utf-8")) for _, _, b in _bodies])):
    if len(b.encode("utf-8")) <= cap:
        continue
    kept_b = cut_bytes(b.rstrip("\n"), cap)
    h = re.sub(r"^(Note: .*)$", lambda m: m.group(1) + f" · ลำต้นย่อยเก็บ {len(kept_b):,} ตัวอักษรแรกจาก {len(b.rstrip()):,}"
               f" (งบเนื้อต้นฉบับรวม {PAGE_TOTAL // 1000} KB ต่อข่าว)", h, count=1, flags=re.M)
    f["text"] = h + "\n\n" + kept_b + "\n"
    short = f["name"][len(code) + 1:]
    for sid, got_l in src_text.items():
        src_text[sid] = [(nm, kept_b if nm == short else t) for nm, t in got_l]
    repaired.append(f"ต้นฉบับ {short}: ยาวเกินงบ เก็บ {len(kept_b):,} ตัวอักษรแรก")
src_fail.update({s(x.get("รหัส")): "ไม่ได้ดึง" for x in srcs if s(x.get("รหัส")) not in src_text and s(x.get("รหัส")) not in src_fail})
ok = [x for x in srcs if s(x.get("รหัส")) in src_text]
# บัญชีเว็บดึงไม่ได้: จดผลดึงของงานนี้ทีละเว็บ (เว็บเดียวกันหลายหน้า: ได้สักหน้า = ได้ · ล้มทุกหน้า = เหตุแรกที่เป็นการปฏิเสธตรง)
block_seen = {}
for x in fetch:
    sid, url = s(x.get("รหัส")), s(x.get("url"))
    err = None if sid in src_text else src_fail.get(sid, "")
    if err is not None and not err.startswith(SOFT):
        continue  # PDF อ่านไม่ได้ ไม่ใช่หน้า HTML ฯลฯ: ไม่ใช่เรื่องที่เว็บไม่ให้เข้า ไม่จด
    k = site_of(url)
    if k and (k not in block_seen or (block_seen[k][0] is not None and (err is None or (HARD.search(err) and not HARD.search(block_seen[k][0]))))):
        block_seen[k] = (err, url)
block_new, block_err = [], ""
try:
    block_new = block_write(block_seen, NOW) if block_seen else []
except Exception as e:  # noqa: BLE001  จดบัญชีไม่ได้ไม่ทำให้งานพัง
    block_err = f"{type(e).__name__}: {str(e)[:150]}"
    repaired.append(f"จดบัญชีเว็บดึงไม่ได้ไม่สำเร็จ ({block_err})")
told = ([f"{s(x.get('รหัส'))} {s(x.get('url'))[:200]} → {src_fail.get(s(x.get('รหัส')), 'ไม่ได้ดึง')}" for x in srcs if x not in ok]
        + [f"{s(x.get('url'))[:200] or '(ไม่มีลิงก์)'} → {why[:300]}" for x, why in cut_before])
if repaired:
    print("โปรแกรมซ่อมเอง: " + " | ".join(repaired))
if not ok and attempt <= 1 and not more:  # ดึงได้ 0 หน้า ครั้งแรก: ให้ค้นใหม่หนึ่งครั้ง (คุณTop เลือก · แบบขั้น 3.5 ข้อ 2)
    write(OUT, {"error": ("สคริปต์ดึงหน้าของแหล่งไม่ได้เลยสักหน้า: " if srcs else "ไม่มีแหล่งที่ใช้ได้เลย: ")
                         + (" | ".join(told[:8]) or "ไม่ได้ใส่แหล่ง")
                         + " · ให้เลือกหน้าเอกสารต้นตอที่เปิดได้แทน (เว็บทางการ หน่วยงาน หรือบริษัทเจ้าของเรื่องมักเปิดได้ "
                           "เว็บข่าวที่ต้องสมัครสมาชิกหรือหน้าที่ต้องรัน JavaScript มักเปิดไม่ได้) คัดลอกลิงก์จากผลค้นทุกตัวอักษร",
                "retry": True})
    sys.stdout.flush()
    os._exit(0)
# ---- หน้าเรื่องหลัก (แผนแก้ลำต้น 3 ส่วน 3ข · จดอย่างเดียว) ------------------------------------------------------------------
# 3ข เดิมถามนักค้นใหม่เมื่อแหล่งแรกที่ติดป้าย "เกิดอะไรขึ้น" ดึงไม่ได้ · ลองจริงแล้วนักค้นทิ้งหน้าที่ได้แล้ว (TTB) และป้ายนี้ไม่ได้บอกว่า
# มีข้อยืนยันเหตุการณ์จริงไหม · แผนแก้ลำต้น 4 ถอดการถามใหม่ออก ด่านยืนยันเหตุการณ์ (3.22) ตัดสินจากข้อเท็จจริงแทน · ที่นี่จดไว้ดูอย่างเดียว
EVENT = "เกิดอะไรขึ้น"
main_src = next((x for x in srcs if EVENT in x["ใช้ตอบหัวข้อ"]), None)
main_lost = main_src is not None and main_src not in ok
main_doc = ({"แหล่ง": main_src["รหัส"], "url": main_src["url"], "ดึง": "ได้" if not main_lost else "ไม่ได้",
             **({"เหตุ": src_fail.get(main_src["รหัส"], "ไม่ได้ดึง"),
                 "หมายเหตุ": "ด่านยืนยันเหตุการณ์ (3.22) ตัดสินจากข้อเท็จจริงว่าต้องค้นเพิ่มไหม"} if main_lost else {})}
            if main_src else {"แหล่ง": "", "ดึง": f"ไม่มีแหล่งที่ติดป้าย {EVENT}"})
fail_doc = {s(x.get("รหัส")): {**{k: v for k, v in x.items() if k != "รหัส"}, "เหตุ": src_fail.get(s(x.get("รหัส")), "ไม่ได้ดึง")}
            for x in srcs if x not in ok}
reg_doc = {"ข่าว": code, "หมวด": CAT, "subcat": subcat, "กล่อง": LABEL, "ครั้งที่": attempt,
           "แหล่ง": {s(x.get("รหัส")): {**{k: v for k, v in x.items() if k != "รหัส"},
                                       "ไฟล์ต้นฉบับ": [nm for nm, _ in src_text[s(x.get("รหัส"))]], "ดึง": "ได้"} for x in ok},
           "ดึงไม่ได้": fail_doc, "หน้าเรื่องหลัก": main_doc,
           "ตัดก่อนดึง": [{"url": s(x.get("url")), "ผู้ออกเอกสาร": s(x.get("ผู้ออกเอกสาร")), "เหตุ": why} for x, why in cut_before],
           "PDF ที่เปิดไม่ได้": [{"url": u, "เหตุ": e, "หน้าแม่": p} for u, e, p in sub_fail],
           "บัญชีเว็บ": {"ตัดเพราะอยู่ในบัญชี": block_cut, "อยู่ในบัญชีตอนตรวจ": len(BLOCKED),
                        "จดผล": {k: ("ได้" if e is None else e) for k, e in ((k, v[0]) for k, v in block_seen.items())},
                        "เข้าบัญชีใหม่": block_new, **({"จดไม่สำเร็จ": block_err} if block_err else {})},
           "สมุดคิด": notes, "ซ่อม": repaired}
if more:  # รอบค้นเพิ่ม: รวมทะเบียน (ของเดิมก่อน · ของใหม่ติด "รอบ": 2) · หน้าเรื่องหลักคงของรอบแรก
    reg_doc = {**old_reg,
               "แหล่ง": {**(old_reg.get("แหล่ง") or {}), **{k: {**v, "รอบ": 2} for k, v in reg_doc["แหล่ง"].items()}},
               "ดึงไม่ได้": {**(old_reg.get("ดึงไม่ได้") or {}), **{k: {**v, "รอบ": 2} for k, v in fail_doc.items()}},
               "ตัดก่อนดึง": [*(old_reg.get("ตัดก่อนดึง") or []), *[{**c, "รอบ": 2} for c in reg_doc["ตัดก่อนดึง"]]],
               "PDF ที่เปิดไม่ได้": [*(old_reg.get("PDF ที่เปิดไม่ได้") or []), *reg_doc["PDF ที่เปิดไม่ได้"]],
               "สมุดคิด": [*(old_reg.get("สมุดคิด") or []), *notes],
               "ค้นเพิ่ม": {"กล่อง": LABEL, "ครั้งที่": attempt, "แหล่งใหม่": [s(x.get("รหัส")) for x in ok],
                            "ใส่มา": len(srcs), "ตัดก่อนดึง": len(cut_before), "บัญชีเว็บ": reg_doc["บัญชีเว็บ"], "ซ่อม": repaired}}
made = [f for f in files if "text" in f and f["name"].startswith(f"{code}/ต้นฉบับ/")]
if not ok and not more:  # ครั้งที่ 2 ขึ้นไปยังดึงไม่ได้สักหน้า: จอด ยืนยันไม่ได้ (ด่านกลางเร็วขึ้น · ไม่เสียค่ายกคำ เขียน แก่นข่าว และกิ่ง)
    why = (f"ด่านกลาง: นักค้นตอบครบ {attempt} ครั้งแล้ว ยังไม่มีหน้าเว็บของแหล่งไหนที่สคริปต์ดึงมาได้ จึงยืนยันเหตุการณ์ไม่ได้ "
           "และไม่ส่งต่อไปยกคำ เขียนลำต้น แก่นข่าว และกิ่ง: " + (" | ".join(told[:8]) or "ไม่มีแหล่ง")
           + " · ทำต่อได้ด้วยการกด ↻ ส่งข่าวนี้เข้านักค้นใหม่ หรือปล่อยข่าวนี้ไว้")
    res = stop_piece(UNCONFIRMED, why, made, note="ด่านกลาง: ดึงหน้าได้ 0 แหล่ง · ทาง ก จอด")
    res["files"].append({"name": f"{code}/{REG_NAME}", "text": json.dumps(reg_doc, ensure_ascii=False, indent=1) + "\n"})
    write(OUT, res)
    sys.stdout.flush()
    os._exit(0)
files.append({"name": f"{code}/{REG_NAME}", "text": json.dumps(reg_doc, ensure_ascii=False, indent=1) + "\n"})
note = (f"นักค้น: ดึงหน้าได้ {len(ok)} จาก {len(srcs)} แหล่ง" + (f" · ตัดก่อนดึง {len(cut_before)}" if cut_before else "")
        + (f" (อยู่ในบัญชีเว็บดึงไม่ได้ {len(block_cut)})" if block_cut else "")
        + (f" · เว็บเข้าบัญชีใหม่: {', '.join(block_new)}" if block_new else "")
        + (f" · หน้าเรื่องหลัก {main_src['รหัส']} ดึงไม่ได้" if main_lost and not more else ""))
if more:
    note = "รอบค้นเพิ่ม · " + note.replace("ดึงหน้าได้", "ดึงหน้าใหม่ได้", 1) + (" · ไปต่อด้วยของเดิม" if not ok else "")
print(f"ข่าว {code} → {FOUND} · {note} · ไฟล์ต้นฉบับ {len(made)} · ส่ง {len(files)} ไฟล์")
write(OUT, {"port": FOUND, "files": files, "note": note})
if any(t.is_alive() for t in threads):  # หน้าที่ยังดึงไม่เสร็จหลังหมดเวลา: ไม่รอ ผลเขียนแล้ว
    sys.stdout.flush()
    os._exit(0)
