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
"""
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

PASS, PARK = "ผลเจาะ", "พักงาน"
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
# @@ข่าวของชิ้น@@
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
# @@ตรวจลิงก์รุ่น4@@
# @@ของกลางv2@@
s = lambda x: " ".join(str(x or "").split())  # noqa: E731
size = lambda x: len(re.sub(r"\s+", "", str(x or "")))  # noqa: E731
# ข่าวต้นทางอยู่ในแฟ้มแล้ว: สิ่งที่ข่าวต้นทางรายงาน 6.2 ดึงเป็นรหัส R เอง ลำต้นไม่ใส่เป็นแหล่ง
# ตัวข่าว = ลิงก์ข่าว (จาก _คัดข่าว) + ลิงก์ในใบข่าว · ทั้งเว็บต้นทาง (ช่อง เว็บต้นทาง) ก็ไม่ใช่เอกสารต้นตอ
story = {plain(u) for u in LINK.findall(raw_text)} | {plain(NEWS_LINK)}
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
    if facts and not any(x.get("หัวข้อ") == "เกิดอะไรขึ้น" for x in facts):
        problems.append("ต้องมีข้อเท็จจริงหัวข้อ เกิดอะไรขึ้น อย่างน้อยหนึ่งข้อ (สิ่งที่ยืนยันจากต้นทางว่าเกิดอะไรขึ้นจริง)")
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
# @@เนื้อหาหลักของหน้า@@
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
links = ["## ไฟล์ที่ส่งต่อ", "",
         *([f"- ข่าวต้นทาง: [{rel[raw]}]({rel[raw]})"] if raw else ["- ข่าวต้นทาง: ไม่มีในขาเข้า"]),
         f"- ข้อมูลคัดข่าว (รหัส ลิงก์ข่าว ชื่อที่ห้ามเอ่ย): [{rel[sort_file]}]({rel[sort_file]})",
         *([f"- ใบงาน: [{rel[sheet]}]({rel[sheet]})"] if sheet else ["- ใบงาน: ไม่มีในขาเข้า"]),
         *([f"- ข้อเท็จจริงลำต้นสำหรับโปรแกรม: [{facts_name}]({facts_name})"] if port == PASS else []),
         *(["- ข้อเสนอเดิม: [ข้อเสนอเดิม/](ข้อเสนอเดิม/)"] if any(rel[p].startswith("ข้อเสนอเดิม/") for p in inputs) else []),
         *(["- ไฟล์จากงานก่อน: [แนบจากงานก่อน/](แนบจากงานก่อน/)"] if any(f["name"].startswith(f"{code}/แนบจากงานก่อน/") for f in files) else []),
         *([f"- ต้นฉบับจากเว็บ (สคริปต์ดึงมาเก็บตรงตัว ไม่ผ่าน AI): [ต้นฉบับ/](ต้นฉบับ/) {sum(len(v) for v in src_text.values())} ไฟล์"]
           if src_text else []), ""]
if port == PARK:
    why = park_why or (f"ขาเข้าไม่มีทั้งข่าวต้นทาง ({NEWS_FILE.format(code)}) และใบงาน นักเจาะจึงเจาะไม่ได้ "
                       "ต้องส่งไฟล์ที่ขาดมาก่อน (กด ↻ หลังใส่ไฟล์ที่ขาด)")
    text = "\n".join([f"# พักงาน — ข่าว {code}", "", *head, "", "## เหตุผลที่พักงาน", "", why, "", *links])
    files.append({"name": f"{code}/{mine}", "text": text})
    print(f"ข่าว {code} → พักงาน · ส่ง {len(files)} ไฟล์")
    write("_form_result.json", {"port": PARK, "files": files})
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
write("_form_result.json", {"port": PASS, "files": files})
if any(t.is_alive() for t in threads):  # หน้าที่ยังดึงไม่เสร็จหลังหมดเวลา: ไม่รอ ผลเขียนแล้ว
    sys.stdout.flush()
    os._exit(0)
