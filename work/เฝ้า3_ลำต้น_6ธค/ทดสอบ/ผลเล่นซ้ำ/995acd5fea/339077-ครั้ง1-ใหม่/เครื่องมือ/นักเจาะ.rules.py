"""กติกาของกล่องนักเจาะลำต้น 11 หมวด "3.x นักเจาะ · <หมวด>" (เฝ้า 3 · กรุ๊ป 3 · ลำต้น v2 · AI คิดอย่างเดียว · ค้นเว็บได้อิสระ)
ไฟล์เดียวใช้ทุกหมวด: หมวดของกล่องอ่านจากชื่อกล่อง (คำหลัง "·") · subcat ของแต่ละหมวดตรงกับคู่มือของหมวดนั้น
สาย v2 (4 ธ.ค. 2569 · ชุด C) ทำตาม work/v2/สัญญาไฟล์.md ข้อ 2 และ "กรุ๊ป 3 · ลำต้น v2"

ANVIL รัน `python นักเจาะ.rules.py before|after <โฟลเดอร์งาน>`
before: หาไฟล์ของข่าวในขาเข้า (ใบงาน v3 จากเฝ้า 2) แนบไฟล์ข้อความที่ไม่ซ้ำกันทุกไฟล์ให้ AI อ่าน · การค้นเว็บเป็นของ AI ทั้งหมด
    ข่าวมาจากเว็บไหนก็ได้: รหัสข่าว ลิงก์ข่าว เว็บต้นทาง ชื่อที่ห้ามเอ่ย อ่านจาก _คัดข่าว-<id>.json · ใบข่าว = ข่าวต้นทาง-<id>.md
after:  ตรวจคำตอบ แล้วทำชิ้นงานหนึ่งชิ้นเป็นโฟลเดอร์ <id>/ ส่งทาง ผลเจาะ (ไปกรุ๊ป 4 แก่นข่าว) หรือ พักงาน (ไป 3.12)
    <id>/<ทุกไฟล์ขาเข้า>                     ชื่อ โฟลเดอร์ และเนื้อหาเดิมทุกไบต์ (from)
    <id>/ต้นฉบับ/ต้นฉบับ-<n>-<เว็บ>.md       หน้าเว็บของแหล่ง S<n> ที่สคริปต์นี้ดึงมาเอง ตรงตัว ไม่ผ่าน AI (ไม่เกิน SRC_MAX แหล่ง)
    <id>/ผลเจาะ-<id>.md                    หัวข้อตามสัญญาทุกตัวอักษร (กติกาเขียนหัวข้อเอง AI ตอบเป็นช่อง)
    <id>/_ข้อเท็จจริงลำต้น-<id>.json         {"แหล่ง": {"S1": {...}}, "ข้อเท็จจริง": [รหัส T ...]} · ตรวจคำยก ใส่โดยกติกานี้
    พักงาน: <id>/พักงาน-<id>.md แทนสองไฟล์ข้างบน
ตรวจคำยก: หาคำยกของแต่ละข้อในไฟล์ต้นฉบับของแหล่งนั้นแบบไม่สนช่องว่าง → ตรง | ไม่พบในต้นฉบับ | ไม่มีต้นฉบับ (ดึงหน้าไม่ได้)
    ครั้งแรกของงาน ถ้าหาไม่พบเกิน 1 ใน 3 ของข้อที่มีต้นฉบับ (และอย่างน้อย 2 ข้อ) = ให้ AI ตอบใหม่หนึ่งครั้ง · ครั้งถัดไปติดป้ายแล้วส่งต่อ
    ข้อที่ไม่มีต้นฉบับ (สคริปต์ดึงหน้าของแหล่งไม่ได้) อยู่ในผลเจาะไม่ได้เลย = ก่อนครั้งสุดท้ายให้ AI ตอบใหม่ (เอาออก หรือใช้หน้าที่ดึงได้)
    ครั้งสุดท้าย (LAST) ยังมี = พักงาน ไม่ส่งต่อ (คุณTop 5 ธ.ค. 2569: "ถ้าดึงไม่ได้ อย่าให้มันมั่ว ให้มันข้ามไป")
    คำยกของข้อชนิด ความเห็น (คำพูดของคน) ตัดด้วย … ไม่ได้ = ให้ AI ตอบใหม่ (ครั้งที่ 3 ขึ้นไปปล่อยผ่าน) · ทั้งสองข้อเพิ่ม 5 ธ.ค. 2569
    (เหตุผลอยู่ใน README ของชุด C: หาไม่พบทีละข้อมักเป็นเพราะ PDF ถอดตารางเพี้ยน ส่งต่อให้ 6.1 ตรวจดีกว่าเสียรอบค้นเว็บใหม่ทั้งงาน
     แต่หาไม่พบเป็นส่วนใหญ่ = AI แปลหรือเรียบเรียงคำยกเอง ต้องถามใหม่)
พักงาน: กติกาพักเองเฉพาะเมื่อขาเข้าไม่มีทั้งข่าวต้นทางและใบงาน · AI เลือกพักไม่ได้ (แบบฟอร์มมีทางเดียวคือ ผลเจาะ)
    ไม่มี _คัดข่าว (หรือผิดรูป) = หยุดไม่ลองซ้ำ (ไปทางงานพัง 3.12) เพราะไม่รู้รหัสข่าว
    Claude หลัก 4 ธ.ค. 2569: ข้อเท็จจริงหลักที่ขัดกันใส่ใน "ช่องว่างและข้อขัดกัน" ไม่ใช่เหตุพัก (สัญญาไฟล์ข้อ 1.7)
คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไรเป็นภาษาไทย
ขั้น 3 (6 ธ.ค. 2569 · work/เฝ้า3_ลำต้น_6ธค/แผนขั้น3.md):
    ชั้น 1 โปรแกรมซ่อมเอง (self_repair · แล็บ 24.5): ตัดออกและรวมเท่านั้น ไม่เติมไม่แต่ง แทนการตีกลับเรื่องกลไก
    ด่านกลาง: หลังซ่อมแล้วไม่มีข้อเท็จจริงข้อไหนที่คำยกตรงกับหน้าที่ดึงได้ = ทาง ยืนยันไม่ได้ (📥 3.13 จอด) ไม่ไปแก่นข่าว
    ของเดิมก่อนขั้น 3: ../../ของจริง/นักเจาะ.rules.py
"""
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

PASS, PARK = "ผลเจาะ", "พักงาน"
UNCONFIRMED = "ยืนยันไม่ได้"  # ด่านกลาง (ขั้น 3 · 6 ธ.ค. 2569) → 📥 3.13 จอด · ยืนยันไม่ได้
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
FACTS_MIN, FACTS_MAX = 3, 25
SRC_MAX = 8  # แหล่งที่ดึงต้นฉบับได้ต่องาน (เดิม 5 · สัญญาไฟล์ "เพดานประมาณ 8 หน้า")
NOTE_MIN = 3  # สมุดคิดอย่างน้อยกี่ขั้น
SECTION_MIN = 40  # ตัวอักษรของแต่ละส่วน (ไม่รวมช่องว่าง) · ส่วนที่ค้นแล้วไม่พบ ให้เขียนว่าไม่พบอะไรและค้นที่ไหน
FACTS_JSON_MAX = 64_000  # สัญญาไฟล์ข้อ 1.3: JSON เล็กกว่า 64 KB
ELLIPSIS = re.compile(r"…|\.{3,}")  # ที่ตัดท่อนของคำยก (ท่อนของ quote_gap ใช้ตัวเดียวกัน)
LAST = 3  # ครั้งสุดท้ายของงาน: max_attempts ของรอบ (ค่าตั้งต้น 3 · กติกาไม่เห็นค่านี้ จึงเขียนไว้ที่นี่ · รอบที่ตั้งน้อยกว่านี้
# ตีกลับครั้งสุดท้ายแล้วงานพัง ชิ้นไปทางงานพังของกล่อง (on_fail = พักงาน เหมือนกัน แต่เป็นสีแดงพร้อมข้อความตีกลับ)
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}
attempt = int(info.get("attempt") or 1)


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


OUT = "_form_before.json" if stage == "before" else "_form_result.json"
if not (caps.get("form_result_folders") and caps.get("form_result_from") and caps.get("form_web_search")):
    write(OUT, {"error": "เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ค้นเว็บในโหมดนี้หรือส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้) "
                         "· อัปเดต ANVIL ของเครื่องนี้ก่อน หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", "retry": False})
    sys.exit(0)
found = [t.strip() for t in str(info.get("box_label") or "").split("·") if t.strip() in CATS]
if len(found) != 1:
    write(OUT, {"error": f"ชื่อกล่อง {info.get('box_label')!r} ต้องมีหมวดเดียวหลัง · จาก {', '.join(CATS)}", "retry": False})
    sys.exit(0)
CAT = found[0]
SUBCATS = CATS[CAT]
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


if stage == "before":
    seen, attach = set(), []
    for p in sorted(inputs, key=depth):
        if p.endswith((".md", ".json", ".txt")) and sha[p] not in seen:
            seen.add(sha[p]); attach.append(p)
    print(f"ข่าว {code} · หมวด {CAT} · ขาเข้า {len(inputs)} ไฟล์ · แนบให้ AI {len(attach)} ไฟล์ที่ไม่ซ้ำ"
          + (" · ใบงาน v3" if v3 else " · ใบงานแบบเดิม" if sheet else "")
          + (" · ไม่มีทั้งข่าวต้นทางและใบงาน (จะพักงาน)" if missing else ""))
    before = {"attach": attach}
    if missing:
        before["prompt"] = (f"ขาเข้าไม่มีทั้งข่าวต้นทาง ({NEWS_FILE.format(code)}) และใบงาน กติกาของกล่องจะพักงานข่าวนี้เอง ไม่ต้องค้นเว็บ "
                            "ให้ตอบแบบฟอร์มสั้น ๆ ช่องข้อความใส่ \"\" และรายการใส่ []")
    elif sheet and not v3:
        before["prompt"] = ("ใบงานของข่าวนี้เป็นแบบเดิม (ไม่มีหัวข้อ คำถามลำต้น) ให้ใช้ \"คำถามหลัก\" และ \"สิ่งที่นักเจาะต้องตรวจ\" "
                            "ของใบงานเป็นคำถามลำต้นแทน แล้วตอบตามแบบฟอร์มเดิมทุกช่อง")
    write("_form_before.json", before)
    sys.exit(0)

answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
port, r = answer["port"], answer["record"]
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
s = lambda x: " ".join(str(x or "").split())  # noqa: E731
size = lambda x: len(re.sub(r"\s+", "", str(x or "")))  # noqa: E731
# ข่าวต้นทางอยู่ในแฟ้มแล้ว: สิ่งที่ข่าวต้นทางรายงาน 6.2 ดึงเป็นรหัส R เอง ลำต้นไม่ใส่เป็นแหล่ง
# ตัวข่าว = ลิงก์ข่าว (จาก _คัดข่าว) + ลิงก์ในใบข่าว · ทั้งเว็บต้นทาง (ช่อง เว็บต้นทาง) ก็ไม่ใช่เอกสารต้นตอ
story = {plain(u) for u in LINK.findall(raw_text)} | {plain(NEWS_LINK)}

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


def self_repair(r: dict) -> dict:
    srcs = [x for x in (r.get("แหล่ง") or []) if isinstance(x, dict)]
    facts = [x for x in (r.get("ข้อเท็จจริง") or []) if isinstance(x, dict)]
    if not srcs and not facts:
        return r
    # 1. ลิงก์ซ้ำ: รวมเป็นแหล่งแรก ข้อเท็จจริงของแหล่งซ้ำย้ายไปอ้างแหล่งแรก
    first, alias, kept = {}, {}, []
    for x in srcs:
        k, u = s(x.get("รหัส")), plain(s(x.get("url")))
        if u in first:
            alias[k] = first[u]
            repaired.append(f"แหล่ง {k} ลิงก์ซ้ำกับ {first[u]}: รวมเป็นแหล่งเดียว")
        else:
            first[u] = k
            kept.append(x)
    for f in facts:
        f["แหล่ง"] = alias.get(s(f.get("แหล่ง")), s(f.get("แหล่ง")))
    srcs = kept
    # 2. แหล่งที่เป็นตัวข่าวต้นทางเอง (6.2 ดึงข่าวต้นทางเป็นรหัส R อยู่แล้ว) · 3. แหล่งเกินเพดาน: เก็บแหล่งที่มีข้อเท็จจริงมากที่สุด
    bad_s = set()
    for x in srcs:
        u = s(x.get("url"))
        if re.fullmatch(r"https?://\S+", u) and (plain(u) in story or host(u).removeprefix("www.") == NEWS_HOST):
            bad_s.add(s(x.get("รหัส")))
            repaired.append(f"แหล่ง {s(x.get('รหัส'))} เป็นตัวข่าวต้นทางเอง: ตัดออกพร้อมข้อเท็จจริงของแหล่งนี้")
    live = [x for x in srcs if s(x.get("รหัส")) not in bad_s]
    if len(live) > SRC_MAX:
        count = {s(x.get("รหัส")): sum(1 for f in facts if s(f.get("แหล่ง")) == s(x.get("รหัส"))) for x in live}
        top = set(sorted(count, key=lambda k: -count[k])[:SRC_MAX])
        over = [s(x.get("รหัส")) for x in live if s(x.get("รหัส")) not in top]
        bad_s |= set(over)
        repaired.append(f"แหล่งเกิน {SRC_MAX}: ตัด {', '.join(over)} (มีข้อเท็จจริงน้อยที่สุด) พร้อมข้อเท็จจริงของแหล่งนั้น")
    src_ids = {s(x.get("รหัส")) for x in srcs} - bad_s
    # 4. ข้อเท็จจริงที่มีตำหนิแบบกลไก: ตัดข้อนั้น (และข้ออ้างที่พิงมันในเนื้อหา) แทนการให้เขียนใหม่ทั้งฉบับ
    bad_t = {}
    for f in facts:
        k, q, t = s(f.get("รหัส")), s(f.get("คำยก")), s(f.get("ข้อความ"))
        why = ("แหล่งถูกตัด" if s(f.get("แหล่ง")) in bad_s else
               "อ้างแหล่งที่ไม่มีในทะเบียน" if s(f.get("แหล่ง")) not in src_ids else
               "ข้อความยาวเกิน 300 ตัวอักษร" if len(t) > 300 else
               "ข้อความสั้นเกินไป" if size(t) < 10 else
               f"คำยกยาวเกิน {QUOTE_MAX} หรือสั้นเกินไป" if size(q) < QUOTE_PART_MIN or len(q) > QUOTE_MAX else
               "ข้อความเอ่ยชื่อสำนักข่าว" if outlet_in(t) else
               "คำพูดของคนถูกตัดด้วย …" if f.get("ชนิด") == "ความเห็น" and ELLIPSIS.search(q) else "")
        if why:
            bad_t[k] = why
    if bad_t:
        repaired.append("ตัดข้อเท็จจริง " + " · ".join(f"{k} ({w})" for k, w in bad_t.items()))
    # 5. ข้อเท็จจริงที่เนื้อหาไม่ได้อ้าง: ตัดทิ้ง (ไม่มีข้อความไหนพิงอยู่ จึงไม่เสียอะไร)
    bad = set(bad_t) | bad_s
    for f in SECTIONS:
        if bad:
            before_cut = str(r.get(f) or "")
            r[f] = drop_claims(before_cut, bad)
            if size(r[f]) < SECTION_MIN <= size(before_cut):
                r[f] = CUT_NOTE
        if outlet_in(r.get(f)):
            r[f] = cut_outlets(r[f])
            repaired.append(f"ส่วน {f}: ตัดท่อนที่เอ่ยชื่อสำนักข่าว")
            if size(r[f]) < SECTION_MIN:
                r[f] = CUT_NOTE
    prose = " ".join(str(r.get(f) or "") for f in SECTIONS)
    cited = set(IDREF.findall(prose))
    idle_t = [s(f.get("รหัส")) for f in facts if s(f.get("รหัส")) not in bad and s(f.get("รหัส")) not in cited]
    if idle_t:
        repaired.append(f"ตัดข้อเท็จจริงที่เนื้อหาไม่ได้อ้าง {', '.join(idle_t)}")
    facts = [f for f in facts if s(f.get("รหัส")) not in bad and s(f.get("รหัส")) not in idle_t]
    # 6. แหล่งที่ไม่เหลือข้อเท็จจริงอ้าง: ตัดออก (เนื้อหาที่อ้างรหัสแหล่งนั้นตรงๆ ก็ตัดรหัสออก)
    used = {s(f.get("แหล่ง")) for f in facts}
    idle_s = [s(x.get("รหัส")) for x in srcs if s(x.get("รหัส")) not in bad_s and s(x.get("รหัส")) not in used]
    if idle_s:
        repaired.append(f"ตัดแหล่งที่ไม่มีข้อเท็จจริงอ้าง {', '.join(idle_s)}")
        for f in SECTIONS:
            r[f] = drop_claims(r.get(f), set(idle_s))
    srcs = [x for x in srcs if s(x.get("รหัส")) not in bad_s and s(x.get("รหัส")) not in idle_s]
    # 7. เรียงรหัสใหม่ S1.. T1.. แล้วเปลี่ยนรหัสในทุกช่องของคำตอบตาม
    table = {s(x.get("รหัส")): f"S{n}" for n, x in enumerate(srcs, 1)}
    table.update({s(f.get("รหัส")): f"T{n}" for n, f in enumerate(facts, 1)})
    # เปลี่ยนเฉพาะช่องที่เป็นรหัสหรือเนื้อหาที่อ้างรหัส ไม่แตะลิงก์ คำยก หรือชื่อเอกสาร (อาจมีตัวอักษรอย่าง S1 อยู่จริง)
    for x in srcs:
        x["รหัส"] = table[s(x.get("รหัส"))]
    for f in facts:
        f["รหัส"], f["แหล่ง"] = table[s(f.get("รหัส"))], table.get(s(f.get("แหล่ง")), s(f.get("แหล่ง")))
    r["แหล่ง"], r["ข้อเท็จจริง"] = srcs, facts
    for f in [*SECTIONS, "สมุดคิด", "ช่องว่างและข้อขัดกัน"]:
        if f in r:
            r[f] = renumber(r[f], table)
    # ชื่อสำนักข่าวในสมุดคิดและช่องว่าง: ตัดท่อนนั้น (สมุดคิดถึงมือนักเขียนด้วย)
    for x in r.get("สมุดคิด") or []:
        for f in RUNG_FIELDS:
            if isinstance(x, dict) and outlet_in(x.get(f)):
                x[f] = cut_outlets(x[f]) or "ดูเอกสารต้นตอ"
                repaired.append("สมุดคิด: ตัดท่อนที่เอ่ยชื่อสำนักข่าว")
    if isinstance(r.get("ช่องว่างและข้อขัดกัน"), list):
        r["ช่องว่างและข้อขัดกัน"] = [g for g in (cut_outlets(v) if outlet_in(v) else v for v in r["ช่องว่างและข้อขัดกัน"]) if s(g)]
    return r


if not missing and port == PASS and isinstance(r, dict):
    r = self_repair(r)
problems = []
srcs, facts, notes, gaps = [], [], [], []
if missing:
    port = PARK
elif port != PASS:  # แบบฟอร์มมีทางเดียว: กันไว้เผื่อคำตอบผ่าน schema มาแบบอื่น
    problems.append(f"port ต้องเป็น {PASS} เท่านั้น ข่าวที่มาถึงต้องทำ ข้อที่ขัดกันให้ใส่ในช่อง ช่องว่างและข้อขัดกัน")
else:
    subcat = s(r.get("subcat"))
    if subcat not in SUBCATS:
        problems.append(f"subcat ต้องเป็นค่าหนึ่งใน {', '.join(SUBCATS)} (ได้ {subcat or 'ว่าง'})")
    for f, h in SECTIONS.items():
        t = str(r.get(f) or "")
        if size(t) < SECTION_MIN:
            problems.append(f"ส่วน \"{h[3:]}\" (ช่อง {f}) ว่างหรือสั้นเกินไป ถ้าค้นแล้วไม่พบ ให้เขียนว่าไม่พบอะไร ค้นที่ไหน และอะไรยังต้องรอ")
        if re.search(r"^\s*#{1,2}\s", t, re.M):
            problems.append(f"ช่อง {f} มีบรรทัดหัวข้อ # หรือ ## เอง (กติกาเขียนหัวข้อให้) ใช้ ### ถ้าต้องแบ่งย่อย")
        if LINK.search(t):
            problems.append(f"ช่อง {f} มีลิงก์ในเนื้อหา ลิงก์ใส่ในช่อง แหล่ง เท่านั้น ในเนื้อหาให้อ้างรหัส เช่น [S2] [T3]")
        if outlet_in(t):
            problems.append(f"ช่อง {f} เอ่ยชื่อสำนักข่าว \"{outlet_in(t)}\" ให้อ้างคนพูดจริงหรือผู้ออกเอกสารแทน")
    # แหล่ง S1..Sn
    srcs = [x for x in (r.get("แหล่ง") or []) if isinstance(x, dict)]
    ids = [s(x.get("รหัส")) for x in srcs]
    if ids != [f"S{k}" for k in range(1, len(srcs) + 1)]:
        problems.append(f"รหัสแหล่งต้องเรียง S1, S2, S3 … ไม่ข้ามไม่ซ้ำ (ได้ {', '.join(ids) or 'ไม่มี'})")
    listed = []
    for x in srcs:
        k, u = s(x.get("รหัส")), s(x.get("url"))
        if not re.fullmatch(r"https?://\S+", u):
            problems.append(f"แหล่ง {k}: url ต้องเป็นลิงก์เต็มที่ขึ้นต้นด้วย http หรือ https")
        elif plain(u) in story or host(u).removeprefix("www.") == NEWS_HOST:
            problems.append(f"แหล่ง {k}: เป็นข่าวต้นทางที่อยู่ในแฟ้มแล้ว ไม่ต้องใส่เป็นแหล่ง (สิ่งที่ข่าวต้นทางรายงาน 6.2 ดึงเป็นรหัส R เอง) "
                            "ลำต้นใช้เฉพาะเอกสารที่ค้นเพิ่ม")
        elif plain(u) in {plain(v) for v in listed}:
            problems.append(f"แหล่ง {k}: ลิงก์ซ้ำกับแหล่งก่อนหน้า ({u[:200]})")
        else:
            listed.append(u)
        for f in ("ผู้ออกเอกสาร", "ชื่อเอกสาร"):
            if not s(x.get(f)):
                problems.append(f"แหล่ง {k}: ช่อง {f} ว่าง")
        if x.get("ชนิดแหล่ง") not in SRC_KINDS:
            problems.append(f"แหล่ง {k}: ชนิดแหล่ง ต้องเป็น {' | '.join(SRC_KINDS)}")
    if len(srcs) > SRC_MAX and attempt < 3:
        problems.append(f"ใส่แหล่ง {len(srcs)} แหล่ง เกิน {SRC_MAX} แหล่ง · เก็บเฉพาะเอกสารต้นตอที่ใช้จริงไม่เกิน {SRC_MAX} แหล่ง "
                        "แล้วเอาข้อเท็จจริงที่อ้างแหล่งที่ตัดออกไปด้วย")
    # ข้อเท็จจริง T1..Tn
    facts = [x for x in (r.get("ข้อเท็จจริง") or []) if isinstance(x, dict)]
    fids = [s(x.get("รหัส")) for x in facts]
    if fids != [f"T{k}" for k in range(1, len(facts) + 1)]:
        problems.append(f"รหัสข้อเท็จจริงต้องเรียง T1, T2, T3 … ไม่ข้ามไม่ซ้ำ (ได้ {', '.join(fids[:12]) or 'ไม่มี'})")
    if not FACTS_MIN <= len(facts) <= FACTS_MAX:
        problems.append(f"ข้อเท็จจริงต้องมี {FACTS_MIN}–{FACTS_MAX} ข้อ (ได้ {len(facts)}) · หนึ่งข้อ = เรื่องเดียวที่ยกจากเอกสารได้")
    src_ids = set(ids)
    for x in facts:
        k = s(x.get("รหัส"))
        if x.get("หัวข้อ") not in TOPICS:
            problems.append(f"{k}: หัวข้อ ต้องเป็นหนึ่งใน {' | '.join(TOPICS)}")
        if x.get("ชนิด") not in KINDS:
            problems.append(f"{k}: ชนิด ต้องเป็นหนึ่งใน {' | '.join(KINDS)}")
        if size(x.get("ข้อความ")) < 10 or len(s(x.get("ข้อความ"))) > 300:
            problems.append(f"{k}: ข้อความ ต้องยาว 10–300 ตัวอักษร (ได้ {len(s(x.get('ข้อความ')))})")
        if outlet_in(x.get("ข้อความ")):
            problems.append(f"{k}: ข้อความ เอ่ยชื่อสำนักข่าว \"{outlet_in(x.get('ข้อความ'))}\" ให้เขียนว่าใครพูดหรือเอกสารใครระบุ")
        if s(x.get("แหล่ง")) not in src_ids:
            problems.append(f"{k}: แหล่ง ต้องเป็นรหัสในช่อง แหล่ง (ได้ {s(x.get('แหล่ง')) or 'ว่าง'})")
        q = s(x.get("คำยก"))
        if size(q) < QUOTE_PART_MIN or len(q) > QUOTE_MAX:
            problems.append(f"{k}: คำยก ต้องคัดจากเอกสารตรงตัว ยาว {QUOTE_PART_MIN}–{QUOTE_MAX} ตัวอักษร (ได้ {len(q)})")
        # คำพูดของคนตัดด้วย … ไม่ได้ (3.7 stocks 8b943917b3, 5 ธ.ค. 2569: "I did not believe … I want to get to the bottom of this"
        # ตัดท่อนกลางทิ้ง เหลือเหมือนคนพูดปฏิเสธ) · ครั้งที่ 3 ขึ้นไปปล่อยผ่าน เผื่อเอกสารมี … อยู่ในคำพูดเอง
        if x.get("ชนิด") == "ความเห็น" and ELLIPSIS.search(q) and attempt < 3:
            problems.append(f"{k}: เป็นคำพูดหรือความเห็นของคน คำยกต้องเป็นท่อนเดียวต่อเนื่องตามเอกสาร ห้ามตัดด้วย … "
                            "เพราะท่อนที่ตัดทิ้งอาจพลิกความหมาย (เช่น \"ตอนนั้นไม่เชื่อ … แต่ตอนนี้\") · ยกทั้งประโยค "
                            f"หรือแยกเป็นหลายข้อ (คำยกยาวได้ถึง {QUOTE_MAX} ตัวอักษร)")
    # แล็บ 6 ธ.ค. (แผนข้อ 24.1): ไม่ตีกลับแล้ว ข่าวดอลลาร์พังครั้งที่ 3 เพราะข้อนี้ข้อเดียว · เรื่องที่เกิดยืนยันจากข่าวต้นทางได้
    # (6.2 ดึงข่าวต้นทางเป็นรหัส R) ข้อเท็จจริงที่ค้นเพิ่มไม่จำเป็นต้องมีหัวข้อนี้
    if facts and not any(x.get("หัวข้อ") == "เกิดอะไรขึ้น" for x in facts):
        repaired.append("ไม่มีข้อเท็จจริงหัวข้อ เกิดอะไรขึ้น จากเอกสารที่ค้นเพิ่ม: เรื่องที่เกิดใช้ข่าวต้นทาง (รหัส R ของ 6.2)")
    used = {s(x.get("แหล่ง")) for x in facts}
    idle = [k for k in ids if k not in used]
    if idle and attempt < 3:
        problems.append(f"แหล่ง {', '.join(idle)} ไม่มีข้อเท็จจริงข้อไหนอ้างเลย ถ้าไม่ได้ใช้ ให้เอาออก (กติกาดึงทุกแหล่งมาเก็บ)")
    prose = " ".join(str(r.get(f) or "") for f in SECTIONS)
    named = set(re.findall(r"(?<![A-Za-z0-9])(T\d+)(?!\d)", prose))
    unknown = sorted(named - set(fids), key=lambda t: int(t[1:]))
    if unknown:
        problems.append(f"เนื้อหาอ้างรหัส {', '.join(unknown[:8])} ที่ไม่มีในช่อง ข้อเท็จจริง")
    unused = [k for k in fids if k not in named]
    if unused:
        problems.append(f"ข้อเท็จจริง {', '.join(unused[:8])} ไม่ถูกอ้างในเนื้อหาส่วนใดเลย ใส่ [รหัส] ในประโยคที่ใช้ข้อนั้น หรือเอาข้อนั้นออก")
    snamed = set(re.findall(r"(?<![A-Za-z0-9])(S\d+)(?!\d)", prose))
    if snamed - src_ids:
        problems.append(f"เนื้อหาอ้างแหล่ง {', '.join(sorted(snamed - src_ids))} ที่ไม่มีในช่อง แหล่ง")
    # สมุดคิด
    notes = [x for x in (r.get("สมุดคิด") or []) if isinstance(x, dict)]
    if len(notes) < NOTE_MIN:
        problems.append(f"สมุดคิดต้องมีอย่างน้อย {NOTE_MIN} ขั้น (ได้ {len(notes)}) · แต่ละขั้น: รู้แล้ว → จะถามต่อ → เพราะ → ไปดู → เจอ")
    for k, x in enumerate(notes, 1):
        if x.get("ขั้น") not in TOPICS:
            problems.append(f"สมุดคิดข้อ {k}: ขั้น ต้องเป็นหนึ่งใน {' | '.join(TOPICS)}")
        empty = [f for f in RUNG_FIELDS if size(x.get(f)) < 4]
        if empty:
            problems.append(f"สมุดคิดข้อ {k}: ช่องว่าง {', '.join(empty)}")
        if any(outlet_in(x.get(f)) for f in RUNG_FIELDS):
            problems.append(f"สมุดคิดข้อ {k}: เอ่ยชื่อสำนักข่าว ให้เขียนว่าใครพูดหรือเอกสารใครระบุ")
    gaps = [s(x) for x in (r.get("ช่องว่างและข้อขัดกัน") or []) if s(x)]
    if any(outlet_in(x) for x in gaps):
        problems.append("ช่องว่างและข้อขัดกัน เอ่ยชื่อสำนักข่าว ให้เขียนว่าใครพูดหรือเอกสารใครระบุ")
if problems:
    write("_form_result.json", {"error": " · ".join(problems[:12]) + (f" (และอีก {len(problems) - 12} ข้อ)" if len(problems) > 12 else ""),
                                "retry": True})
    sys.exit(0)

mine = f"ผลเจาะ-{code}.md" if port == PASS else f"พักงาน-{code}.md"
facts_name = f"_ข้อเท็จจริงลำต้น-{code}.json"
files = []
for p in inputs:
    name = rel[p]
    if name in (mine, facts_name):  # ไฟล์เก่าชื่อเดียวกับที่กล่องนี้เขียน: เก็บไบต์เดิมไว้อีกชื่อ
        name = f"แนบจากงานก่อน/{Path(name).stem}-ฉบับก่อนหน้า{Path(name).suffix}"
    files.append({"name": f"{code}/{name}", "from": p})
src_skip = {}  # รหัสแหล่ง → เหตุที่ไม่ได้ดึง
if port == PASS and len(srcs) > SRC_MAX:  # ครั้งที่ 3 (CC N1): ไม่ให้งานตกเพราะแหล่งเกิน ดึง SRC_MAX แหล่งแรก ที่เหลือบันทึกไว้
    src_skip.update({s(x.get("รหัส")): f"ไม่ได้ดึง (เกิน {SRC_MAX} แหล่ง)" for x in srcs[SRC_MAX:]})
fetch = [x for x in srcs if s(x.get("รหัส")) not in src_skip] if port == PASS else []
# --- ต้นฉบับ: ดึงทุกแหล่งในช่อง แหล่ง แล้วเขียน <id>/ต้นฉบับ/ต้นฉบับ-<n>-<เว็บ>.md เอง (ไม่ผ่าน AI) · n = เลขของรหัส S
# ตัวดึงคือ fetch_text.py ของ off 1 (ฝังไว้ข้างล่าง เหมือนของเดิมทุกตัวอักษร) · ANVIL ให้ขั้น after 120 วินาที (FORM_RULES_TIMEOUT)
# จึงดึงพร้อมกันทุกหน้าและตัดที่ FETCH_BUDGET วินาที · หน้าที่ดึงไม่ได้ = ข้อเท็จจริงของแหล่งนั้นไม่มีต้นฉบับ ห้ามอยู่ในผลเจาะ (ข้างล่าง · 5 ธ.ค.)
# ดึงไม่ได้เลยสักหน้าในครั้งแรก = ให้ AI ตอบใหม่หนึ่งครั้งพร้อมบอกว่าหน้าไหนดึงไม่ได้ (ครั้ง 2–3 ส่งต่อพร้อมบันทึก)
# หน้า HTML ที่เป็นสารบัญมีลิงก์ PDF: เปิด PDF ฉบับล่าสุดตามวันที่ในชื่อไฟล์ ไม่เกิน SUB_MAX ไฟล์ต่อหน้า (2 ธ.ค. 2569 คุณBig "เอาทาง ก")
# v2 (ชุด C): แหล่งได้ถึง 8 (เดิม 5) · งบเวลา 80 วินาที (เดิม 75: ดึงพร้อมกันอยู่แล้ว หน้าเพิ่มไม่ทำให้นานขึ้นมาก
# ส่วนที่เหลือ 40 วินาทีพอสำหรับตรวจลิงก์ ตรวจคำยก และเขียนไฟล์) · PDF ต่อหน้าสารบัญเหลือ 2 (เดิม 3: แหล่งตรงมีมากขึ้นแล้ว)
# งบเนื้อ PDF ที่เปิดต่อรวม 300 KB เท่าเดิม (กันชิ้นใหญ่เกินงบแนบ 600 KB ของกรุ๊ป 4 และ 6.1)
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
    if not src_text and attempt <= 1:
        write("_form_result.json", {
            "error": "สคริปต์ดึงหน้าของแหล่งไม่ได้เลยสักหน้า: "
                     + " | ".join(f"{k} {next((s(x.get('url')) for x in srcs if s(x.get('รหัส')) == k), '')[:200]} → {e}"
                                  for k, e in list(src_fail.items())[:5])
                     + " · ให้เลือกหน้าเอกสารต้นตอที่เปิดได้แทน (เว็บทางการ หน่วยงาน หรือบริษัทเจ้าของเรื่องมักเปิดได้ "
                       "เว็บข่าวที่ต้องสมัครสมาชิกหรือหน้าที่ต้องรัน JavaScript มักเปิดไม่ได้) หรือเอาแหล่งนั้นและข้อเท็จจริงของแหล่งนั้นออก",
            "retry": True})
        sys.stdout.flush()
        os._exit(0)
src_fail.update(src_skip)

# --- ตรวจคำยก (v2): คำยกของแต่ละข้อต้องอยู่ในไฟล์ต้นฉบับของแหล่งนั้น · AI ใส่ช่องนี้ไม่ได้ กติกาใส่เอง
checked = []
for x in facts if port == PASS else []:
    sid = s(x.get("แหล่ง"))
    texts = [t for _, t in src_text.get(sid, [])]
    if not texts:
        mark, why = "ไม่มีต้นฉบับ", src_fail.get(sid, "ไม่ได้ดึง")
    else:
        why = quote_gap(x.get("คำยก"), texts)
        mark = "ตรง" if not why else "ไม่พบในต้นฉบับ"
    checked.append((x, mark, why))
lost = [(x, why) for x, mark, why in checked if mark == "ไม่พบในต้นฉบับ"]
checkable = sum(1 for _, mark, _ in checked if mark != "ไม่มีต้นฉบับ")
# --- ข้อที่ไม่มีต้นฉบับ (สคริปต์ดึงหน้าของแหล่งไม่ได้: 403 ล็อกอิน JavaScript หมดเวลา เกินเพดานแหล่ง) อยู่ในผลเจาะไม่ได้เลย
# 3.7 stocks 8b943917b3 (5 ธ.ค. 2569): คำให้การที่ดึงไม่ได้ (403) ถูกยกเป็นข้อสรุปแรกของคำตอบสั้นและแปลผิดกาล ไม่มีใครตรวจได้
# คุณTop 5 ธ.ค. 2569: "ถ้าเว็บมันบลอคไม่ให้เข้าไปดึงไฟล์ ก็ให้ข้ามการตรวจตรงนี้ไปเลย อย่าเมคขึ้นมา" · "ไม่ต้องให้มันเติม ถ้าดึงไม่ได้
# อย่าให้มันมั่ว ให้มันข้ามไป เพราะปรัชญาในการออกแบบนักเจาะคือ ถ้าเจาะออกมาแล้วได้ขยะ หรือไม่มีประโยชน์ ไม่ต้องเจาะ"
# ครั้งก่อนครั้งสุดท้าย = ให้ AI ตอบใหม่ (เอาข้อและแหล่งนั้นออก หรือใช้เอกสารเดียวกันจากหน้าที่ดึงได้) · ครั้งสุดท้ายยังมี = พักงาน
# แหล่งที่ดึงไม่ได้แต่ไม่มีข้อเท็จจริงและเนื้อหาไม่อ้าง (ครั้งที่ 3 ผ่านด่าน "แหล่งที่ไม่มีข้อไหนอ้าง" มาได้) = เอาออกจากทะเบียนเงียบ ๆ
cited_s = set(re.findall(r"(?<![A-Za-z0-9])(S\d+)(?!\d)", " ".join(str(r.get(f) or "") for f in SECTIONS)))
blocked = [(x, why) for x, mark, why in checked if mark == "ไม่มีต้นฉบับ"]
blocked_src = {**{s(x.get("แหล่ง")): why for x, why in blocked}, **{k: e for k, e in src_fail.items() if k in cited_s}}
unused_fail = [k for k in src_fail if k not in blocked_src]
for k in unused_fail:
    del src_fail[k]
srcs = [x for x in srcs if s(x.get("รหัส")) not in unused_fail]
blocked_say = (" | ".join(f"แหล่ง {k} ({next((s(x.get('url'))[:160] for x in srcs if s(x.get('รหัส')) == k), '')}): {e}"
                          for k, e in blocked_src.items())
               + (f" · ข้อเท็จจริงจากแหล่งเหล่านี้: {', '.join(s(x.get('รหัส')) for x, _ in blocked)}" if blocked else ""))
retry_why = []
if attempt <= 1 and len(lost) >= 2 and len(lost) * 3 > checkable:
    retry_why.append(f"คำยก {len(lost)} จาก {checkable} ข้อที่มีต้นฉบับ หาไม่พบในหน้าที่สคริปต์ดึงมา (คำยกต้องคัดจากเอกสารตรงตัว "
                     "ในภาษาของเอกสาร ไม่แปล ไม่เรียบเรียง ท่อนสั้นที่สุดที่รองรับข้อความ ถ้าต้องหลายท่อนคั่นด้วย …): "
                     + " | ".join(f"{s(x.get('รหัส'))} ({s(x.get('แหล่ง'))}): {why}" for x, why in lost[:6])
                     + " · ถ้าหน้านั้นไม่มีข้อความนี้ ให้หาแหล่งที่มีข้อความนี้จริง หรือเอาข้อนั้นออก")
# แล็บ 6 ธ.ค. (แผนข้อ 24.1 ชั้น 1): ไม่ตีกลับเรื่องหน้าที่ดึงไม่ได้แล้ว โปรแกรมตัดข้อเท็จจริงของแหล่งนั้นกับข้ออ้างที่พิงมันออกเอง
# ตีกลับ (หรือพักงานครั้งสุดท้าย) เฉพาะเมื่อตัดแล้วไม่เหลือข้อเท็จจริงเลย
if blocked_src:
    gone = {s(x.get("รหัส")) for x, _ in blocked} | set(blocked_src)
    repaired.append(f"แหล่งที่สคริปต์ดึงหน้าไม่ได้ {', '.join(blocked_src)}: ตัดข้อเท็จจริง "
                    f"{', '.join(s(x.get('รหัส')) for x, _ in blocked) or '-'} และข้ออ้างที่พิงแหล่งนั้นออก")
    for f in SECTIONS:
        before_cut = str(r.get(f) or "")
        r[f] = drop_claims(before_cut, gone)
        if size(r[f]) < SECTION_MIN <= size(before_cut):
            r[f] = CUT_NOTE
    facts = [x for x in facts if s(x.get("รหัส")) not in gone]
    checked = [c for c in checked if s(c[0].get("รหัส")) not in gone]
    srcs = [x for x in srcs if s(x.get("รหัส")) not in blocked_src]
    cut_src_fail = {k: src_fail.pop(k) for k in list(src_fail) if k in blocked_src}
    if facts:
        blocked_src = {}
    else:
        blocked_src = cut_src_fail
if blocked_src and attempt < LAST:
    retry_why.append("สคริปต์ของกล่องดึงหน้าของแหล่งเหล่านี้ไม่ได้ จึงไม่มีใครตรวจได้ว่าเอกสารเขียนอะไร: " + blocked_say
                     + " · ห้ามใช้แหล่งและข้อเท็จจริงเหล่านี้ในผลเจาะทุกช่อง (ไม่ติดป้าย ไม่เขียนว่ายังตรวจไม่ได้): เอาออก "
                       "แล้วเขียนส่วนที่เคยอ้างข้อเหล่านั้นใหม่โดยไม่ใช้มัน หรือหาเอกสารฉบับเดียวกันจากหน้าที่สคริปต์ดึงได้ "
                       "(ฉบับ HTML บนเว็บของผู้ออกเอกสารเอง) แล้วยกคำจากหน้านั้น · ห้ามเขียนจากความจำหรือจากข้อความย่อในผลค้นที่ไม่ได้เปิดอ่าน "
                       "· ถ้าเหลือข้อเท็จจริงไม่พอจะตอบคำถาม ให้เขียนว่าไม่พบอะไร ค้นที่ไหน")
if retry_why:
    write("_form_result.json", {"error": " · ".join(retry_why), "retry": True})
    sys.stdout.flush()
    os._exit(0)
park_why = ""
if blocked_src:  # ครั้งสุดท้ายยังใช้ข้อที่ตรวจไม่ได้: เจาะได้ขยะ ไม่ส่งต่อ
    port, mine = PARK, f"พักงาน-{code}.md"
    park_why = (f"นักเจาะตอบครบ {attempt} ครั้งแล้ว ยังใช้ข้อเท็จจริงจากหน้าที่สคริปต์ของกล่องดึงไม่ได้ ผลเจาะนี้จึงตรวจไม่ได้ "
                f"และไม่ส่งต่อ (คุณTop 5 ธ.ค. 2569: เจาะได้ขยะ ไม่ต้องเจาะ): {blocked_say} · "
                "ทำต่อได้ด้วยการกด ↻ ส่งข่าวนี้เข้านักเจาะใหม่ หรือปล่อยข่าวนี้ไว้")

# --- ด่านกลาง (แผนลงผัง ขั้น 3 · คุณTop 6 ธ.ค. 2569 เลือกทาง ก): ยืนยันไม่ได้ = ไม่ไปต่อ (ไม่เสียค่าแก่นข่าวและกิ่ง)
# ยืนยันได้ = มีข้อเท็จจริงอย่างน้อย 1 ข้อที่คำยกตรงกับหน้าเว็บที่สคริปต์ดึงมาได้จริง (หลังโปรแกรมซ่อมตัดข้อที่ตรวจไม่ได้แล้ว)
# ทาง ข (เข้มกว่า: ต้องมีข้อ "เกิดอะไรขึ้น" ที่คำยกตรง) ยังไม่ใช้ตัดสิน จดไว้ในโน้ตของงาน เพื่อดูว่าถ้าเข้มขึ้นจะเสียข่าวไหน
n_ok = sum(1 for _, mark, _ in checked if mark == "ตรง")
event_ok = any(mark == "ตรง" and x.get("หัวข้อ") == "เกิดอะไรขึ้น" for x, mark, _ in checked)
gate_note = (f"ด่านกลาง: คำยกตรง {n_ok} ข้อ · ทาง ก {'ผ่าน' if n_ok else 'จอด'}"
             f" · ทาง ข (ข้อเกิดอะไรขึ้นที่คำยกตรง) {'ผ่าน' if event_ok else 'จอด'}")
if port == PASS:
    print(gate_note)
if port == PASS and not n_ok:
    port, mine = UNCONFIRMED, f"ยืนยันไม่ได้-{code}.md"
    park_why = (f"ด่านกลาง: นักเจาะค้นแล้วไม่มีข้อเท็จจริงข้อไหนที่คำยกตรงกับหน้าเว็บที่ดึงมาได้ จึงยืนยันเหตุการณ์ไม่ได้ "
                f"และไม่ส่งต่อไปแก่นข่าวกับกิ่ง (ข้อเท็จจริงที่เหลือ {len(checked)} ข้อ ตรวจคำยกไม่พบทุกข้อ) · "
                "ดูต้นฉบับที่ดึงมาในโฟลเดอร์ ต้นฉบับ/ ถ้าเห็นว่ายืนยันได้ ปล่อยต่อเองได้")

# --- ไฟล์ของกล่องนี้
cell = lambda x: s(x).replace("|", "/") or "-"  # noqa: E731
news_date = (re.search(r"^- เวลา:\s*(.+)$", raw_text, re.M) or [None, "ไม่ระบุในข่าวต้นทาง"])[1].strip()
reader = section(sheet_text, "ผู้อ่านหลัก") or "ไม่ระบุในใบงาน"
try:
    label = json.loads((job / label_file).read_text(encoding="utf-8-sig")).get("หมวดเจาะ") if label_file else None
except ValueError:
    label = None
subcat = s(r.get("subcat")) if s(r.get("subcat")) in SUBCATS else ""
sheet_sub = (re.search(r"^- subcat:\s*(\S+)", sheet_text, re.M) or [None, ""])[1]
head = [f"- รหัสข่าว: {code}",
        f"- หมวด: {CAT}" + (f" (ชิ้นนี้ติดป้ายหมวด {label} แต่มาเข้ากล่องหมวด {CAT})" if label and label != CAT else ""),
        f"- subcat: {subcat or sheet_sub or 'ไม่ระบุ'}" + (f" (ใบงานระบุ {sheet_sub})" if subcat and sheet_sub and subcat != sheet_sub else ""), f"- วันที่ข่าว: {news_date}", f"- ผู้อ่านหลัก: {reader[:300]}",
        f"- วันที่เจาะ: {datetime.date.today().isoformat()}"]
if repaired:  # แล็บ 6 ธ.ค.: สิ่งที่โปรแกรมซ่อมเองแทนการตีกลับ (คนตรวจย้อนได้ว่าตัดอะไรไป)
    print("โปรแกรมซ่อมเอง: " + " | ".join(repaired))
links = ["## ไฟล์ที่ส่งต่อ", "",
         *([f"- ข่าวต้นทาง: [{rel[raw]}]({rel[raw]})"] if raw else ["- ข่าวต้นทาง: ไม่มีในขาเข้า"]),
         f"- ข้อมูลคัดข่าว (รหัส ลิงก์ข่าว ชื่อที่ห้ามเอ่ย): [{rel[sort_file]}]({rel[sort_file]})",
         *([f"- ใบงาน: [{rel[sheet]}]({rel[sheet]})"] if sheet else ["- ใบงาน: ไม่มีในขาเข้า"]),
         *([f"- ข้อเท็จจริงลำต้นสำหรับโปรแกรม: [{facts_name}]({facts_name})"] if port == PASS else []),
         *(["- ข้อเสนอเดิม: [ข้อเสนอเดิม/](ข้อเสนอเดิม/)"] if any(rel[p].startswith("ข้อเสนอเดิม/") for p in inputs) else []),
         *(["- ไฟล์จากงานก่อน: [แนบจากงานก่อน/](แนบจากงานก่อน/)"] if any(f["name"].startswith(f"{code}/แนบจากงานก่อน/") for f in files) else []),
         *([f"- ต้นฉบับจากเว็บ (สคริปต์ดึงมาเก็บตรงตัว ไม่ผ่าน AI): [ต้นฉบับ/](ต้นฉบับ/) {sum(len(v) for v in src_text.values())} ไฟล์"]
           if src_text else []), ""]
if port in (PARK, UNCONFIRMED):
    why = park_why or (f"ขาเข้าไม่มีทั้งข่าวต้นทาง ({NEWS_FILE.format(code)}) และใบงาน นักเจาะจึงเจาะไม่ได้ "
                       "ต้องส่งไฟล์ที่ขาดมาก่อน (กด ↻ หลังใส่ไฟล์ที่ขาด)")
    title, why_head = ("พักงาน", "พักงาน") if port == PARK else ("จอด · ยืนยันไม่ได้", "จอด")
    text = "\n".join([f"# {title} — ข่าว {code}", "", *head, "", f"## เหตุผลที่{why_head}", "", why, "", *links])
    files.append({"name": f"{code}/{mine}", "text": text})
    print(f"ข่าว {code} → {port} · ส่ง {len(files)} ไฟล์")
    write("_form_result.json", {"port": port, "files": files, **({"note": gate_note} if port == UNCONFIRMED else {})})
    sys.exit(0)

marks = {s(x.get("รหัส")): (mark, why) for x, mark, why in checked}
tally = {m: sum(1 for v, _ in marks.values() if v == m) for m in CHECKS}
src_by = {s(x.get("รหัส")): x for x in srcs}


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
    names = [n for n, _ in src_text.get(k, [])]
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
if len(blob.encode("utf-8")) > FACTS_JSON_MAX:
    write("_form_result.json", {"error": f"ข้อเท็จจริงรวมยาวเกิน {FACTS_JSON_MAX // 1000} KB ({len(blob.encode('utf-8')):,} ไบต์) "
                                         "ให้ย่อข้อความและคำยกให้สั้นลง หรือรวมข้อที่ซ้ำกัน", "retry": True})
    sys.stdout.flush()
    os._exit(0)
files.append({"name": f"{code}/{mine}", "text": "\n".join(body) + "\n"})
files.append({"name": f"{code}/{facts_name}", "text": blob + "\n"})
print(f"ข่าว {code} → ผลเจาะ · แหล่ง {len(srcs)} (ดึงได้ {len(src_text)}) · ข้อเท็จจริง {len(facts)} "
      f"(คำยกตรง {tally['ตรง']} · ไม่พบ {tally['ไม่พบในต้นฉบับ']} · ไม่มีต้นฉบับ {tally['ไม่มีต้นฉบับ']}) · ส่ง {len(files)} ไฟล์")
write("_form_result.json", {"port": PASS, "files": files, "note": gate_note})
if any(t.is_alive() for t in threads):  # หน้าที่ยังดึงไม่เสร็จหลังหมดเวลา: ไม่รอ ผลเขียนแล้ว
    sys.stdout.flush()
    os._exit(0)
