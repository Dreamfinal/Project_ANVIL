"""กติกาของกล่อง "2.2 บก.ตั้งประเด็น" (เฝ้า 2 ตั้งประเด็น · กรุ๊ป 2 · ตั้งประเด็น v3 · AI คิดอย่างเดียว · ไม่ออกเน็ต)
รอบแก้ 2 (7 ธ.ค. 2569 · ../../แผนแก้_2.md): AI ตอบ ขอบเขตข่าว · ตัวเลขเงินของผู้อ่าน · ตัวเลขนี้รู้ได้เมื่อไร ก่อน · โปรแกรมตรวจว่าคำถามหลักมีชื่อตัวเลขเงิน ไม่ถามสาเหตุ และข่าวบริษัทเดียวไม่ใช้หมวด stock-market · รุ่นก่อน ../../สำรอง/ก่อนรอบแก้2/
ลอกจาก "1.2 บก.ตั้งประเด็น v2" (b__ilms20b2b, ของจริง 4 ธ.ค. 2569 ที่คู่มือถูกแก้ 2 ธ.ค.) แล้วเปลี่ยนตามสัญญาไฟล์สาย v2

ANVIL รัน `python บก.ตั้งประเด็น.rules.py before|after <โฟลเดอร์งาน>`
before: หาผลคัดข่าว _คัดข่าว-<รหัสข่าว>.json (2.1 ส่งต่อใน ข้อมูลดิบ/) อ่านรหัสข่าว ลิงก์ข่าว และชื่อที่ห้ามเอ่ย
        ผู้อ่านหลักและทางเงินอ่านจาก _ผู้อ่าน-<รหัสข่าว>.json ที่ 2.0ข ด่านขนาดเขียน (แก้ 6 ธ.ค. 2569 เดิมอ่านจาก _คัดข่าว)
        แล้วหาไฟล์ข่าวด้วยชื่อ ข่าวต้นทาง-<รหัสข่าว>.md · แนบไฟล์ข้อความที่ไม่ซ้ำกันให้ AI อ่าน
        ข่าวมาจากเว็บไหนก็ได้ (สัญญาไฟล์ กติกากลางข้อ 1): กล่องนี้ไม่คิดรหัสข่าวเอง ไม่แกะเลขจากชื่อไฟล์หรือลิงก์
after:  ตรวจคำตอบ (หมวดกับหัวข้อย่อยต้องอยู่ในทะเบียน 11 หมวด) แล้วทำชิ้นงานหนึ่งชิ้นเป็นโฟลเดอร์ <รหัสข่าว>/ ส่งทาง ใบงาน ทางเดียว
        (แทน 11 ทางของเดิม · ⑂ แยกหมวดของเฝ้า 3 เลือกนักเจาะจาก _หมวดเจาะ) หรือ พักงาน
    <รหัสข่าว>/ข้อมูลดิบ/<ไฟล์ข้อมูลดิบ>      ไฟล์ใน ข้อมูลดิบ/ ของ 2.1 ตรงต้นฉบับทุกไบต์ (from)
    <รหัสข่าว>/ข้อเสนอเดิม/<ไฟล์ขาเข้าทุกไฟล์>  ทุกไฟล์ที่ 2.1 ส่งมา ชื่อ โฟลเดอร์ และเนื้อหาเดิม (from)
    <รหัสข่าว>/ใบงาน-<รหัสข่าว>.md               หัวข้อใบงานตั้งประเด็น v3 ตามสัญญาไฟล์ทุกตัวอักษร (พักงาน: พักงาน-<รหัสข่าว>.md)
    <รหัสข่าว>/_หมวดเจาะ-<รหัสข่าว>.json         {"หมวดเจาะ": "<หมวด>"} ไฟล์เดียวในชิ้นที่มีช่องนี้ (พักงาน: ไม่มีไฟล์นี้)
คำตอบใช้ไม่ได้ หรือเอ่ยชื่อสำนักข่าว = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไร
คำตอบมีตัวอักษรภาษาอื่นที่ไม่ใช่ไทยหรืออังกฤษ (เช่น ฮีบรู "מספר" ในใบงาน 8b943917b3 5 ธ.ค. 2569) และคำนั้นไม่มีในข่าวต้นทาง
    = ให้ AI ตอบใหม่เหมือนกัน · ตรวจแบบเดียวกับกล่อง 2.4 QC ภาษา (QCภาษา.py · ฟังก์ชัน odd_words สองไฟล์ต้องแก้คู่กัน)
งานที่ 2.4 QC ภาษาส่งกลับมาแก้ (คุณTop 5 ธ.ค. 2569 "ถ้ามีอะไรแบบนี้อีกต้องส่งย้อนไปแก้ ก่อนจะปล่อยมาเฝ้า 3"):
    ชิ้นมีไฟล์ของ 2.1 ครบเหมือนเดิม + _QCภาษา-<รหัสข่าว>.json (ครั้งที่ส่งกลับ และคำที่เจอ) + ใบงานที่ต้องแก้-<รหัสข่าว>.md
    before บอก AI ว่าเจอคำไหน ในหัวข้อไหน · after ไม่ส่ง ใบงานที่ต้องแก้ ต่อ (ใบงานที่มีคำผิดไม่ไปถึงเฝ้า 3) แต่ส่ง _QCภาษา ต่อใน
    ข้อเสนอเดิม/ ให้ 2.4 นับครั้ง
ขาเข้าผิด (ไม่มีไฟล์ข่าว ไม่มี _คัดข่าว _คัดข่าว รุ่นเก่าหรือช่องผิด มีใบข่าวอีกข่าว มีไฟล์ที่มีช่อง หมวดเจาะ อยู่แล้ว)
    = หยุดก่อนเรียก AI ไม่ทำซ้ำ (retry False) ชิ้นงานออกทาง ⚠ งานพัง ไป 2.3 พักงาน พร้อมเหตุผล
"""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

REGISTRY = {
    "central-bank": "fed, fomc, fed-chair, ecb, boj, boe, pboc, bot, rba, central-banks, interest-rate",
    "economic-data": "cpi, pce, inflation, gdp, non-farm, unemployment, pmi, retail-sales, consumer-confidence, trade-balance",
    "economy": "global-economy, us-economy, china-economy, europe-economy, japan-economy, thailand-economy, india-economy, emerging-markets, recession, us-debt",
    "forex": "usd, eur, jpy, gbp, chf, cad, aud, nzd, thb, cny, sgd, krw, inr, forex-market, currency-war, fx-intervention, reserves",
    "commodity": "gold, silver, oil, natural-gas, opec, copper, agriculture, energy",
    "stock-market": "indices, us-stocks, nasdaq, dow-jones, sp500, china-stocks, hang-seng, japan-stocks, europe-stocks, thai-stocks-news, set-index, india-stocks",
    "stocks": "earnings, ipo, mna, dividend, ai, tech-stocks, semiconductor, ev, energy-stocks, banking-stocks",
    "crypto": "crypto, bitcoin, ethereum, solana, xrp, altcoin, usdt, defi, crypto-regulation",
    "investment": "investing, funds, etf, bond, forex-cfd",
    "geopolitics": "war, trade-war, us, international",
    "people": "trump, warren-buffett, elon-musk, jensen-huang, sam-altman, jamie-dimon, larry-fink, ray-dalio, cathie-wood, michael-saylor",
}
REGISTRY = {k: [s.strip() for s in v.split(",")] for k, v in REGISTRY.items()}
PASS, PARK = "ใบงาน", "พักงาน"
PICK_PREFIX = "_คัดข่าว-"         # ผลคัดข่าวของ 4.1 เฝ้า 1: _คัดข่าว-<รหัสข่าว>.json (ชื่อตามสัญญาไฟล์ ไม่ใช่ชื่อของเว็บข่าว)
NEWS_FILE = "ข่าวต้นทาง-{}.md"    # ใบข่าวที่ 4.1 เปลี่ยนชื่อให้ (เนื้อตรงทุกไบต์ · เว็บไหนก็ได้) · หาด้วยชื่อนี้เท่านั้น
NEWS_ID = re.compile(r"[0-9a-f]{10}")  # รหัสข่าวตามสัญญาไฟล์ข้อ 1 · 4.1 คิดที่เดียว กล่องนี้แค่ตรวจรูปของค่าที่อ่านจาก _คัดข่าว
# ชื่อสำนักข่าวที่ห้ามโผล่ในคำตอบ (สัญญาไฟล์ข้อ 6) · รายการคงที่ชุดเดียวกับ 4.1 เฝ้า 1 รวมกับ ชื่อที่ห้ามเอ่ย ของแต่ละข่าว
OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")
NOT_TEXT = ("หมวดเจาะ", "subcat")  # ช่องที่เป็นค่าจากทะเบียน ไม่ใช่ข้อความ ไม่ตรวจชื่อที่ห้ามเอ่ย (เช่น subcat bot)
CAT_KEY = "หมวดเจาะ"  # ⑂ แยกหมวดของเฝ้า 3 อ่านช่องนี้จากไฟล์ .json เล็กทุกไฟล์ของชิ้น · สองค่าที่ไม่ตรงกัน = ทาง other
FOUR = ("เกิดอะไรขึ้น", "ทำไม", "ใครได้ใครเสีย", "ต่อไปต้องจับตาอะไร")
HINTS = (2, 5)  # ทิศที่น่าแตกกิ่ง 2–5 ข้อ (สัญญาไฟล์)
# คำถามบริการส่วนตัว (ผลตรวจข่าว 6 ชิ้น 4 ธ.ค.: "สัญญา BNPL ที่ฉันใช้อยู่จะเปลี่ยนอย่างไร?") · ฉันท์ = ฉันทามติ ใช้ได้
FIRST_PERSON = re.compile(r"ฉัน(?!ท)|ของผม|ผมจะ|ผมควร|ผมต้อง|ผมได้|ผมมี|ถ้าผม")
WHY_WORDS = re.compile(r"ทำไม|เพราะอะไร|สาเหตุ")  # รอบแก้ 2: คำถามหลักถามเงิน ไม่ถามสาเหตุ (สาเหตุอยู่ในคำถามลำต้นข้อ ทำไม)


def flat(t: str) -> str:
    """ไม่นับช่องว่าง (รอบแก้ 2: เทียบชื่อตัวเลขเงินกับคำถามหลัก)"""
    return re.sub(r"\s+", "", t or "")
# ทิศที่น่าแตกกิ่งเป็นคำใบ้ ไม่ใช่คำสั่งค้น (5.1 แตกกิ่งเป็นคนตัดสินว่าจะค้นอะไร)
SEARCH_ORDER = re.compile(r"^\s*(?:\d+[.)]\s*)?(?:ให้)?(?:ค้น|หา(?!ร)|เสิร์ช|กูเกิล|เปิดดู|เปิดเว็บ|ดึง|search|google)", re.I)
QC_NOTE = "_QCภาษา-{}.json"         # บันทึกของ 2.4 QC ภาษา ในงานที่ส่งกลับมาแก้: {"ข่าว", "ส่งกลับ": ครั้งที่, "เจอ": [...]}
REDO = "ใบงานที่ต้องแก้-{}.md"      # ใบงานฉบับที่ 2.4 ส่งกลับ (AI อ่านเป็นฐาน · ไม่ส่งต่อ)

# --- ตัวอักษรภาษาอื่น (ตรงกับ odd_words ใน 2.4 QC ภาษา/QCภาษา.py ทุกบรรทัด · แก้ที่หนึ่งต้องแก้อีกที่)
# ใบงานเขียนภาษาไทย ชื่อเฉพาะเป็นอังกฤษได้ ตัวอักษรอื่น (ฮีบรู จีน รัสเซีย …) คือ AI เผลอหลุดภาษา เว้นแต่คำนั้นมีในข่าวต้นทาง
# (ชื่อบริษัทจีนที่ข่าวเขียนเป็นตัวจีน) · ไม่ดูในลิงก์ · ตัว � (ถอดรหัสไม่ได้) นับเป็นตัวแปลกด้วย
ODD_LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")
SCRIPT_TH = {"HEBREW": "ฮีบรู", "ARABIC": "อาหรับ", "CYRILLIC": "รัสเซีย (ซีริลลิก)", "GREEK": "กรีก", "CJK": "จีน",
             "HIRAGANA": "ญี่ปุ่น", "KATAKANA": "ญี่ปุ่น", "HANGUL": "เกาหลี", "DEVANAGARI": "ฮินดี", "LAO": "ลาว",
             "KHMER": "เขมร", "MYANMAR": "พม่า", "REPLACEMENT": "ตัวที่ถอดรหัสไม่ได้"}


def odd_char(ch: str) -> bool:
    o = ord(ch)
    if o == 0xFFFD:
        return True
    if 0x0E00 <= o <= 0x0E7F or o < 0x0250 or 0x1E00 <= o <= 0x1EFF:  # ไทย · อังกฤษและละติน (é ü ñ)
        return False
    cat = unicodedata.category(ch)
    return cat[0] in "LM" or cat == "Nd"


def odd_words(text: str, known: str) -> list:
    """[(คำ, ภาษา)] ของตัวอักษรภาษาอื่นในข้อความ ไม่นับในลิงก์ และไม่นับคำที่มีในข่าวต้นทาง (known)"""
    found = []
    for m in re.finditer(r"\S+", ODD_LINK.sub(" ", text)):
        run = "".join(ch if odd_char(ch) else " " for ch in m.group()).split()
        for w in run:
            if w not in known and w not in [x for x, _ in found]:
                name = unicodedata.name(w[0], "")
                found.append((w, SCRIPT_TH.get(name.split(" ")[0], name.split(" ")[0] or "ไม่ทราบ")))
    return found


stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}
OUT = "_form_before.json" if stage == "before" else "_form_result.json"


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str) -> None:
    """ขาเข้าผิด: ทำซ้ำก็ไม่ดีขึ้น ไม่เรียก AI (before) หรือไม่ทำไฟล์ (after)"""
    write(OUT, {"error": why, "retry": False})
    sys.exit(0)


# --- ด่านเครื่อง (ของเดิม): เครื่องรับงานก่อน ANVIL ข้อ 211 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว")
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
if not inputs:
    stop("ไม่มีไฟล์ขาเข้า")
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<port>


def rel_in(p: str) -> str:
    """The path inside the piece, without in/<port>/."""
    return p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name


# บันทึกโฟลเดอร์ของชิ้นที่ ANVIL เขียนเอง (_data-*.json ชั้นบนสุด) ไม่ใช่ไฟล์ของข่าว ไม่ส่งต่อ (ของเดิม 1.2 v2)
inputs = [p for p in inputs if not re.fullmatch(r"_data(-\d+b?)?\.json", rel_in(p))]
depth = lambda p: ("ข้อมูลดิบ/" not in rel_in(p), rel_in(p).count("/"), len(p))  # noqa: E731  สำเนาใน ข้อมูลดิบ/ ก่อน
sha = {p: hashlib.sha256((job / p).read_bytes()).hexdigest() for p in inputs}

# --- ผลคัดข่าว: _คัดข่าว-<รหัสข่าว>.json ของข่าวเดียวฉบับเดียว (สำเนาซ้ำในโฟลเดอร์ย่อยได้ ถ้าเนื้อตรงกันทุกไบต์)
# รหัสข่าว ลิงก์ข่าว ผู้อ่านเป้าหมาย ชื่อที่ห้ามเอ่ย อ่านจากไฟล์นี้ (สัญญาไฟล์ กติกากลางข้อ 1: ห้ามคิดรหัสหรือแกะเลขจากชื่อไฟล์เอง)
picks = [p for p in inputs if Path(p).name.startswith(PICK_PREFIX) and p.lower().endswith(".json")]
if not picks or len({Path(p).name for p in picks}) != 1 or len({sha[p] for p in picks}) != 1:
    stop(f"ขาเข้าต้องมีผลคัดข่าว _คัดข่าว-<รหัสข่าว>.json ของข่าวเดียวฉบับเดียว (ได้ {', '.join(rel_in(p) for p in picks) or 'ไม่มี'}) "
         "· ชิ้นงานต้องมาจาก 2.1 ซึ่งคัดลอกไฟล์นี้จากเฝ้า 1 ไว้ใน ข้อมูลดิบ/")
pick_rel = sorted(picks, key=depth)[0]
try:
    pick = json.loads((job / pick_rel).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{rel_in(pick_rel)} ไม่ใช่ JSON ที่ถูกต้อง")
if not isinstance(pick, dict):
    stop(f"{rel_in(pick_rel)} ต้องเป็น JSON แบบ {{...}}")
code = pick.get("ข่าว")
if not isinstance(code, str) or not NEWS_ID.fullmatch(code):
    stop(f"{rel_in(pick_rel)} ช่อง ข่าว ต้องเป็นรหัสข่าว 10 ตัว (0-9 กับ a-f) ที่ 4.1 เฝ้า 1 คิดให้ (ได้ {code!r}) "
         "· ผลคัดข่าวรุ่นก่อน 4 ธ.ค. 2569 บ่ายใช้เลขข่าวของเว็บเดียว ส่งข่าวผ่าน 4.1 รุ่นใหม่ก่อน")
if Path(pick_rel).name != f"{PICK_PREFIX}{code}.json":
    stop(f"ชื่อไฟล์ {rel_in(pick_rel)} ไม่ตรงกับช่อง ข่าว ในไฟล์ ({code}) · ผลคัดข่าวของข่าวนี้ต้องชื่อ {PICK_PREFIX}{code}.json")
link = pick.get("ลิงก์ข่าว")
if not isinstance(link, str) or not re.fullmatch(r"https?://[^\s/]+\.[^\s/]+(/\S*)?", link.strip()):
    stop(f"{rel_in(pick_rel)} ช่อง ลิงก์ข่าว ต้องเป็นลิงก์ของข่าว (ได้ {link!r}) · ลิงก์ข่าวอ่านจากช่องนี้ที่เดียว")
link = link.strip()
said = pick.get("ชื่อที่ห้ามเอ่ย")
if not isinstance(said, list) or not all(isinstance(w, str) for w in said):
    stop(f"{rel_in(pick_rel)} ช่อง ชื่อที่ห้ามเอ่ย ต้องเป็นรายการข้อความ (ได้ {said!r}) · 4.1 เฝ้า 1 รุ่นใหม่ใส่ชื่อเว็บและผู้ส่งข่าวไว้ที่นี่")
BANNED: list = []
for w in (*OUTLET_WORDS, *said):
    w = " ".join(w.split())
    if w and w.lower() not in [b.lower() for b in BANNED]:
        BANNED.append(w)
# คำที่ใช้ตรวจคำตอบ: คำสั้นเกินไปไม่ตรวจ เพราะจะไปตรงกับคำธรรมดา (เช่น ผู้ส่ง "สำนักข่าวไทย" ตัดคำนำหน้าแล้วเหลือ "ไทย"
# ซึ่งอยู่ในผู้อ่านเป้าหมายเอง) · ชื่อเต็มยังตรวจ · ทุกคำยังอยู่ในคำสั่งที่บอก AI
CHECKED = [w for w in BANNED if len(w) >= (3 if w.isascii() else 5)]

# --- ด่านไฟล์ข่าว: ข่าวต้นทาง-<รหัสข่าว>.md (สำเนาซ้ำในโฟลเดอร์ย่อยได้ ถ้าเนื้อตรงกันทุกไบต์) · หาด้วยชื่อ เว็บไหนก็ได้
news_name = NEWS_FILE.format(code)
raws = [p for p in inputs if Path(p).name == news_name]
if not raws or len({sha[p] for p in raws}) != 1:
    stop(f"ขาเข้าต้องมีไฟล์ข่าว {news_name} ฉบับเดียว (ได้ {len(raws)}: {', '.join(rel_in(p) for p in inputs[:8])}) "
         "· 4.1 เฝ้า 1 ส่งใบข่าวในชื่อนี้ และ 2.1 คัดลอกไว้ใน ข้อมูลดิบ/")
raw_rel = sorted(raws, key=depth)[0]
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")


def card_like(p: str) -> bool:
    """ไฟล์ .md ที่หน้าตาเป็นใบข่าวของทีม (บรรทัด - ลิงก์ต้นทาง: และหัวข้อ ## เนื้อข่าว) ไม่ว่าชื่ออะไร"""
    if not p.lower().endswith(".md"):
        return False
    t = (job / p).read_text(encoding="utf-8-sig", errors="replace")
    return bool(re.search(r"^- ลิงก์ต้นทาง:", t, re.M) and re.search(r"^## เนื้อข่าว", t, re.M))


# ใบข่าวอีกไฟล์ (ข่าวอื่น หรือใบข่าวชื่อเดิมที่ 4.1 ไม่ส่งต่อแล้ว) = เนื้อข่าวสองชุดในชิ้นเดียว · รายละเอียดข่าวของ 2.1 ไม่นับ
mine = {news_name, f"รายละเอียดข่าว-{code}.md"}
others = [rel_in(p) for p in inputs if Path(p).name not in mine and (Path(p).name.startswith("ข่าวต้นทาง-") or card_like(p))]
if others:
    stop(f"ขาเข้ามีใบข่าวอีกไฟล์นอกจาก {news_name} ({', '.join(others[:5])}) · ชิ้นงานหนึ่งชิ้นต้องมีข่าวเดียว "
         "และ 4.1 เฝ้า 1 ไม่ส่งใบข่าวชื่อเดิมต่อ (สัญญาไฟล์ กติกากลางข้อ 1)")

# ---- ผู้อ่านหลัก: จาก _ผู้อ่าน-<รหัสข่าว>.json ที่ 2.0ข ด่านขนาดเขียน (6 ธ.ค. 2569 · บล็อกนี้เหมือนกันทุกตัวอักษรใน 2.1 และ 2.2)
# เดิมอ่านช่อง ผู้อ่านเป้าหมาย ใน _คัดข่าว ที่ 4.1 เฝ้า 1 ใส่ค่าตายตัว · กล่อง News Value ตัวใหม่ไม่เขียนช่องนั้น เฝ้า 2 คิดผู้อ่านเอง
# ห้ามเดา ห้ามมีค่าตั้งต้น · สำเนาซ้ำในโฟลเดอร์ย่อยได้ถ้าเนื้อตรงกันทุกไบต์
import hashlib as _hl
READER_PREFIX = "_ผู้อ่าน-"
_rd = [p for p in inputs if Path(p).name == f"{READER_PREFIX}{code}.json"]
if not _rd or len({_hl.sha256((job / p).read_bytes()).hexdigest() for p in _rd}) != 1:
    stop(f"ขาเข้าต้องมี {READER_PREFIX}{code}.json จากกล่อง 2.0ข ด่านขนาด ฉบับเดียว (ได้ {len(_rd)} ไฟล์) "
         "· ข่าวต้องผ่าน 2.0ก คิดผู้อ่าน และ 2.0ข ด่านขนาด ก่อน")
try:
    _rdoc = json.loads((job / _rd[0]).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{Path(_rd[0]).name} ไม่ใช่ JSON ที่ถูกต้อง")
READER = _rdoc.get("ผู้อ่านเป้าหมาย") if isinstance(_rdoc, dict) and _rdoc.get("ข่าว") == code else None
if not isinstance(READER, str) or not READER.strip() or len(READER.strip()) > 100:
    stop(f"{Path(_rd[0]).name} ต้องมี ข่าว = {code} และ ผู้อ่านเป้าหมาย เป็นข้อความไม่ว่าง ไม่เกิน 100 ตัวอักษร (ได้ {READER!r})")
READER = " ".join(READER.split())
PATHS = [g for g in (_rdoc.get("ทางเงิน") or []) if isinstance(g, dict) and g.get("กลุ่มคน")]
if not PATHS:
    stop(f"{Path(_rd[0]).name} ไม่มีทางเงิน · 2.0ข ด่านขนาดต้องใส่อย่างน้อย 1 ทาง")
# รอบแก้ 1 (7 ธ.ค.): ด่านขนาดไม่จอดแล้ว · ทางที่ข่าวยังไม่บอกตัวเลขที่ขยับ ติด ขยับแล้ว false · ทุกทางต้องมีช่องนี้ ห้ามเดา
if not all(isinstance(g.get("ขยับแล้ว"), bool) for g in PATHS):
    stop(f"{Path(_rd[0]).name} ทางเงินทุกทางต้องมีช่อง ขยับแล้ว เป็น true/false · ต้องเป็นผลของ 2.0ข รอบแก้ 1 ขึ้นไป")
PATH_LINES = [f"- {g.get('กลุ่มคน')} · เส้น{g.get('เส้น')} · {g.get('ทิศ')} · ทาง: {g.get('ทาง')}"
              + (f" · ขยับ {g['ขนาด %']}%" if g.get("ขนาด %") is not None else "")
              + ("" if g["ขยับแล้ว"] else " · ข่าวยังไม่บอกตัวเลขที่ขยับ") + f" · วัดด้วย: {g.get('ตัวเลขที่วัดได้')}"
              for g in PATHS]
READER_SAID = (f"ผู้อ่านหลักของข่าวนี้ (กติกาของกล่องอ่านจาก {Path(_rd[0]).name} ที่ด่านขนาดเลือกไว้ ไม่ต้องเลือกเอง): {READER}\n"
               "ทางเงินของข่าวนี้ (กลุ่มแรกคือผู้อ่านหลัก · กลุ่มอื่นใช้เป็นมุมเสริมหรือกิ่งได้):\n" + "\n".join(PATH_LINES) + "\n")

# --- งานที่ 2.4 QC ภาษาส่งกลับมาแก้: _QCภาษา-<รหัสข่าว>.json ชั้นบนสุด + ใบงานที่ต้องแก้-<รหัสข่าว>.md
qc_rel = next((p for p in inputs if rel_in(p) == QC_NOTE.format(code)), None)
redo_rel = next((p for p in inputs if rel_in(p) == REDO.format(code)), None)
QC_SAID = ""
if qc_rel or redo_rel:
    try:
        qc = json.loads((job / qc_rel).read_text(encoding="utf-8-sig")) if qc_rel else None
    except ValueError:
        qc = None
    found = qc.get("เจอ") if isinstance(qc, dict) else None
    if not (qc_rel and redo_rel and isinstance(qc, dict) and qc.get("ข่าว") == code and isinstance(qc.get("ส่งกลับ"), int)
            and qc["ส่งกลับ"] >= 1 and isinstance(found, list) and found
            and all(isinstance(x, dict) and isinstance(x.get("คำ"), str) for x in found)):
        stop(f"งานที่ 2.4 QC ภาษาส่งกลับต้องมีทั้ง {QC_NOTE.format(code)} (ช่อง ข่าว = {code} · ส่งกลับ = ครั้งที่ · เจอ = รายการคำ) "
             f"และ {REDO.format(code)} · ได้ {rel_in(qc_rel) if qc_rel else 'ไม่มีบันทึก QC'} / "
             f"{rel_in(redo_rel) if redo_rel else 'ไม่มีใบงานที่ต้องแก้'}")
    QC_SAID = (f"ใบงานฉบับก่อนของข่าวนี้ถูก 2.4 QC ภาษาส่งกลับมาแก้ (ครั้งที่ {qc['ส่งกลับ']}) เพราะมีตัวอักษรภาษาอื่นหลุดมา: "
               + " · ".join(f"หัวข้อ {x.get('หัวข้อ') or '-'} มีคำ \"{x['คำ']}\" ({x.get('ภาษา') or 'ภาษาอื่น'})" for x in found[:10])
               + f"\nใบงานฉบับนั้นอยู่ในไฟล์ {rel_in(redo_rel)} ใช้เป็นฐานได้ แต่ต้องตอบแบบฟอร์มใหม่ทุกช่อง "
                 "และเขียนเป็นภาษาไทย (ชื่อเฉพาะภาษาอังกฤษได้) คำที่หลุดมาให้เขียนเป็นคำไทยที่ตรงความหมาย")


# --- ช่อง หมวดเจาะ ต้องมีไฟล์เดียวในชิ้น คือไฟล์ที่กล่องนี้เขียน (ไฟล์ _data-*.json ของใบข่าวมีแค่ values: url, title หรือ folder)
def has_cat(p: str) -> bool:
    if not p.lower().endswith(".json"):
        return False
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return False
    return isinstance(d, dict) and (CAT_KEY in d or (isinstance(d.get("values"), dict) and CAT_KEY in d["values"]))


dup = [rel_in(p) for p in inputs if has_cat(p)]
if dup:
    stop(f"ขาเข้ามีไฟล์ที่มีช่อง \"{CAT_KEY}\" อยู่แล้ว ({', '.join(dup[:5])}) · ถ้าเขียนอีกไฟล์ ชิ้นงานจะมีสองไฟล์ "
         "และ ⑂ แยกหมวดของเฝ้า 3 อาจส่งข่าวไปทาง other · ส่งข่าวจากเฝ้า 1 ใหม่ (ชิ้นที่ยังไม่ผ่านกรุ๊ปนี้)")

if stage == "before":
    seen, attach = set(), []
    for p in sorted(inputs, key=depth):
        if p.endswith((".md", ".json", ".txt")) and sha[p] not in seen:
            seen.add(sha[p])
            attach.append(p)
    print(f"ข่าว {code} · ขาเข้า {len(inputs)} ไฟล์ · แนบให้ AI {len(attach)} ไฟล์ที่ไม่ซ้ำ · ผู้อ่านหลัก {READER}")
    write("_form_before.json", {
        "attach": attach,
        "prompt": READER_SAID + f"ไฟล์ข่าวของชิ้นนี้: {rel_in(raw_rel)}\n"
                  f"ชื่อที่ห้ามเอ่ยในคำตอบ (ชื่อสำนักข่าว ชื่อเว็บ และผู้ส่งข่าว · อยู่ในลิงก์ได้): {', '.join(BANNED)}"
                  + (f"\n{QC_SAID}" if QC_SAID else "")})
    sys.exit(0)


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", raw_text, re.M)
    return m.group(1).strip() if m else ""


answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
port, r = answer["port"], answer["record"]
WEB_LINKS = False
# --- links: ด่านตรวจลิงก์รุ่น 4 (ลอกจากกติกานักเจาะ 11 หมวดของเฝ้า 3, 1 ธ.ค. 2569 · สัญญาไฟล์ข้อ 1.10) แบบกล่องที่ไม่ออกเน็ต
# an AI does not copy a link, it types it again: long links that spell Thai in %E0%B8%.. come out bent, cut short, with
# letters left out, or with other marks between the words (12860013, 12859681, 12860076). Every link in the answer is
# checked here, where it is born, against the links in this job's files: a link that fits exactly one of them becomes
# that link, letter for letter; no clear match = answer again, with the nearest known link and where the two part.
import difflib
import urllib.parse
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")
THAI = re.compile(r"[฀-๿]")
bent = lambda u: bool(re.search(r"%(?![0-9A-Fa-f]{2})", u) or (THAI.search(u) and re.search(r"%E0%B[89]", u, re.I)))  # noqa: E731
plain = lambda u: urllib.parse.unquote(u).rstrip("/")  # noqa: E731
host = lambda u: u.split("/")[2].lower() if u.count("/") >= 2 else ""  # noqa: E731
good = {u.rstrip(".,;:") for p in inputs if p.endswith((".md", ".txt", ".json"))
        for u in LINK.findall((job / p).read_text(encoding="utf-8-sig", errors="replace")) if not bent(u.rstrip(".,;:"))}
known = set(good)
by_plain = {}
for g in known:
    by_plain.setdefault(plain(g), set()).add(g)


def parts(u: str) -> tuple:
    """(site without www., path without .html/.htm/.aspx/.php and the last /, query) of a link, decoded"""
    s = urllib.parse.urlsplit(urllib.parse.unquote(u))
    return (s.netloc.lower().removeprefix("www."), re.sub(r"\.(html?|aspx|php)$", "", s.path.rstrip("/"), flags=re.I),
            s.query)


def only(found: list):
    found = list(dict.fromkeys(found))
    return found[0] if len(found) == 1 else None


def dropped(u: str, g: str) -> bool:
    """u = g with a few letters left out (not digits), same site."""
    a, b = plain(u), plain(g)
    if host(u) != host(g) or not 0 < len(b) - len(a) <= 12:
        return False
    ops = difflib.SequenceMatcher(None, b, a, autojunk=False).get_opcodes()
    return all(o[0] in ("equal", "delete") for o in ops) and \
        not any(ch.isdigit() for o in ops if o[0] == "delete" for ch in b[o[1]:o[2]])


def same_page(u: str):
    """the page written with or without www., .html, the last /, a 2-letter language folder (/en/): the known address"""
    h, p, q = parts(u)
    lang = lambda path: re.sub(r"^/[a-z]{2}(?=/)", "", path)  # noqa: E731
    g = only([g for g in known if parts(g)[0] == h and parts(g)[1] == p and (not q or parts(g)[2] == q)])
    # no ?query in the answer: the known address whole (this box has no web tool: the query of a file link is part of
    # the page, e.g. a report's ?file=…&n=…, so it is never cut off as the digger's ?trk= is)
    return g or only([g for g in known if parts(g)[0] == h and lang(parts(g)[1]) == lang(p) and parts(g)[2] == q])


def same_id(u: str):
    """the page's own id (16+ hex letters with digits) in one known address of the site"""
    h, p, _ = parts(u)
    ids = [t for t in re.findall(r"(?<![0-9a-z])[0-9a-f]{16,}(?![0-9a-z])", p.lower())
           if re.search(r"\d", t) and re.search(r"[a-f]", t)]
    return only([g for t in ids for g in known if parts(g)[0] == h and t in parts(g)[1].lower()])


SEP = re.compile(r"[+\s ​]+")
words = lambda u: SEP.sub(" ", urllib.parse.unquote(u)).strip().rstrip("/")  # noqa: E731


def same_words(u: str):
    """the same address with other marks between its words (+ · %2B · %20 · %C2%A0 · a space): the one known address"""
    w = words(u)
    return only([g for g in known if parts(g)[0] == parts(u)[0] and words(g) == w])


def same_stem(u: str):
    """a long address typed again wrong after its last folder with a number: the one known address that starts so"""
    h, p, _ = parts(u)
    m = re.match(r"^(.*/[^/]*\d[^/]*)/[^/]{20,}$", p)
    return only([g for g in known if m and parts(g)[0] == h and parts(g)[1].startswith(m.group(1) + "/")])


def fewer_words(u: str):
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


def mend(u: str):
    if u in known:
        return u
    same = by_plain.get(plain(u)) or set()
    if len(same) == 1:
        return next(iter(same))
    g = same_page(u)
    if g:
        return g
    longer = [g for g in known if g.startswith(u) and len(g) > len(u)]
    if len(longer) == 1 and not bent(re.sub(r"%[0-9A-Fa-f]?$", "", u)) and u.split("://", 1)[-1].strip("/").count("/"):
        return longer[0]
    twins = [g for g in known if dropped(u, g)]
    if len(twins) == 1:
        return twins[0]
    for g in [same_words(u), same_id(u), same_stem(u), fewer_words(u)]:
        if g:
            return g
    if bent(u):
        near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in known
                       if g.split("?", 1)[0] == u.split("?", 1)[0]), reverse=True)
        if near and near[0][0] >= 0.8 and (len(near) == 1 or near[0][0] - near[1][0] >= 0.05):
            return near[0][1]
        return None
    return u if WEB_LINKS else None


def nearest(u: str):
    """the known address of the same site closest to u (for the message only, never to mend)"""
    near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in known
                   if parts(g)[0] == parts(u)[0]), reverse=True)
    return near[0][1] if near and near[0][0] >= 0.8 else None


def where_apart(u: str, g: str) -> str:
    i = next((k for k, (a, b) in enumerate(zip(u, g)) if a != b), min(len(u), len(g)))
    j = 0
    while j < min(len(u), len(g)) - i and u[-1 - j] == g[-1 - j]:
        j += 1
    cut = lambda s: s[max(0, i - 8):len(s) - max(0, j - 8)]  # noqa: E731
    return f"ต่างกันตั้งแต่ตัวที่ {i + 1}: ลิงก์ที่ส่งมาตรวจ `{cut(u)}` · ลิงก์ในไฟล์ที่แนบ `{cut(g)}` (ทั้งเส้น: {g[:300]})"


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
    why = ("ลิงก์นี้เพี้ยน (ตัวอักษรไทยหรือ % แทรกในรหัสลิงก์) และไม่ตรงกับลิงก์ใดในไฟล์ที่แนบ" if bent(u) else
           "กล่องนี้ไม่ได้เปิดเว็บ ลิงก์ต้องคัดจากไฟล์ที่แนบ แต่ลิงก์นี้ไม่มีในไฟล์ใดเลย")
    write("_form_result.json", {"error": f"{why}: {u[:300]} · คัดลอกลิงก์จากไฟล์ที่แนบทุกตัวอักษร"
                                         " ถ้าหาไม่เจอ ให้อ้างชื่อไฟล์หรือหน้าที่มีอยู่แทน ห้ามพิมพ์ลิงก์ขึ้นเอง"
                                         + (f" (มีลิงก์แบบนี้ {len(set(wrong))} ลิงก์)" if len(set(wrong)) > 1 else "")
                                         + (f" · {where_apart(u, nearest(u))}" if nearest(u) else ""),
                                "retry": True})
    sys.exit(0)


# --- ตรวจคำตอบ
def outlet_names(x, key: str = "") -> list:
    """[(ช่อง, [ชื่อที่ห้ามเอ่ยที่เจอ])] ในข้อความทุกช่องของคำตอบ ไม่นับในลิงก์ (ลิงก์ข่าวต้นทางเป็นไฟล์ภายใน สัญญาไฟล์ข้อ 6)
    ชื่ออังกฤษหรือโดเมนต้องเป็นคำเต็ม (example ใน example-… เจอ · bot ใน robot ไม่เจอ) · ชื่อภาษาไทยหาแบบคำย่อยในประโยค"""
    if isinstance(x, dict):
        return [hit for k, v in x.items() if k not in NOT_TEXT for hit in outlet_names(v, f"{key}.{k}" if key else k)]
    if isinstance(x, list):
        return [hit for v in x for hit in outlet_names(v, key)]
    if not isinstance(x, str):
        return []
    t = LINK.sub(" ", x).lower()
    found = [w for w in CHECKED if (re.search(rf"(?<![a-z0-9]){re.escape(w.lower())}(?![a-z0-9])", t)
                                   if re.fullmatch(r"[a-z0-9 .\-]+", w.lower()) else w.lower() in t)]
    return [(key, found)] if found else []


s = lambda v: " ".join(v.split()) if isinstance(v, str) else ""  # noqa: E731
items = lambda k: [s(x) for x in r.get(k) or [] if len(s(x)) >= 10]  # noqa: E731
cat = r.get("หมวดเจาะ")
four = {k: s((r.get("คำถามลำต้น") or {}).get(k)) for k in FOUR}
problems = []
if cat not in ("", *REGISTRY):
    problems.append(f"หมวดเจาะ {cat!r} ไม่อยู่ในทะเบียน ใช้ได้เฉพาะ: {', '.join(REGISTRY)}")
elif port == PARK:
    if len(s(r.get("เหตุผลที่พักงาน"))) < 20:
        problems.append("พักงาน ต้องบอกเหตุผลและสิ่งที่ขาดในช่อง เหตุผลที่พักงาน")
else:
    if not cat:
        problems.append(f"ส่ง ใบงาน ต้องเลือก หมวดเจาะ หนึ่งหมวดจากทะเบียน ({', '.join(REGISTRY)}) ถ้าไม่มีมุมที่เข้าหมวด ให้เลือก port พักงาน")
    elif r.get("subcat") not in REGISTRY[cat]:
        problems.append(f"subcat {r.get('subcat')!r} ไม่ใช่หัวข้อย่อยของ {cat} (ใช้ได้: {', '.join(REGISTRY[cat])})")
    # รอบแก้ 2 (7 ธ.ค. 2569 · แผน ../../แผนแก้_2.md): AI ตอบ 3 ช่องปิดก่อน โปรแกรมตรวจคำถามหลักกับหมวดจากคำตอบนั้น
    # กรรมการรอบแก้ 1: คำถามหลักถามทำไม/ทายอนาคต 20 ใบจาก 57 · ข่าวบริษัทเดียวใส่หมวด stock-market 5 ใบ
    if r.get("ขอบเขตข่าว") == "บริษัทเดียว" and cat == "stock-market":
        problems.append("ขอบเขตข่าว = บริษัทเดียว แต่หมวดเจาะเป็น stock-market (ภาพรวมทั้งตลาด) · ข่าวที่พูดถึงบริษัทจดทะเบียนบริษัทเดียวเป็นหลัก "
                        "ใช้หมวด stocks · ถ้าข่าวเป็นเรื่องทั้งตลาดจริง ให้แก้ช่อง ขอบเขตข่าว")
    money = s(r.get("ตัวเลขเงินของผู้อ่าน"))
    if len(money) < 4:
        problems.append("ช่อง ตัวเลขเงินของผู้อ่าน ต้องบอกชื่อตัวเลขที่บอกผู้อ่านหลักว่าเงินของเขาเปลี่ยนเท่าไร เช่น ราคาหุ้น WELL · ค่างวดต่อเดือน")
    elif flat(money) not in flat(r.get("คำถามหลัก") or ""):
        problems.append(f"คำถามหลักต้องถามถึง ตัวเลขเงินของผู้อ่าน ที่ตอบไว้ โดยมีคำ \"{money}\" อยู่ในคำถามตรงตัว "
                        "(หรือแก้ช่อง ตัวเลขเงินของผู้อ่าน ให้ตรงกับที่คำถามหลักถาม)")
    if WHY_WORDS.search(r.get("คำถามหลัก") or ""):
        problems.append("คำถามหลักถามว่าเงินของผู้อ่านหลักเปลี่ยนเท่าไร ไม่ถามสาเหตุ (มีคำว่า ทำไม/เพราะอะไร/สาเหตุ) "
                        "· สาเหตุอยู่ในคำถามลำต้นข้อ ทำไม")
    short = [k for k, n in (("ทำไมผู้อ่านหลักต้องรู้", 20), ("คำถามหลัก", 10), ("ข้อมูลตั้งต้นจากข่าว", 20), ("วันที่ข่าว", 4))
             if len(s(r.get(k))) < n] + [f"คำถามลำต้น.{k}" for k in FOUR if len(four[k]) < 10]
    if short:
        problems.append("ช่องที่ว่างหรือสั้นเกินไป: " + ", ".join(short))
    asks = [("คำถามหลัก", s(r.get("คำถามหลัก")))] + [(f"คำถามลำต้น.{k}", four[k]) for k in FOUR]
    not_q = [k for k, q in asks if q and not q.rstrip("”\"' ").endswith("?")]
    if not_q:
        problems.append("ต้องเป็นคำถามลงท้ายด้วย ?: " + ", ".join(not_q))
    mine = [k for k, q in asks if FIRST_PERSON.search(q)]
    if mine:
        problems.append("คำถามต้องถามเรื่องตัวข่าวแทนผู้อ่านหลัก ไม่ใช่คำถามบริการส่วนตัวที่มีคำว่า ฉัน/ผม (" + ", ".join(mine) + ")")
    if not items("สิ่งที่ต้องยืนยันจากต้นทาง"):
        problems.append("สิ่งที่ต้องยืนยันจากต้นทาง ต้องมีอย่างน้อย 1 ข้อ ข้อละหนึ่งเรื่อง")
    hints = [s(x) for x in r.get("ทิศที่น่าแตกกิ่ง") or [] if s(x)]
    if not HINTS[0] <= len(hints) <= HINTS[1]:
        problems.append(f"ทิศที่น่าแตกกิ่ง ต้องมี {HINTS[0]}–{HINTS[1]} ข้อ (ได้ {len(hints)})")
    if any(len(h) < 15 for h in hints):
        problems.append("ทิศที่น่าแตกกิ่ง แต่ละข้อต้องบอกทิศและเหตุผลที่ผู้อ่านอยากรู้ อย่างน้อย 15 ตัวอักษร")
    orders = [h for h in hints if SEARCH_ORDER.search(h)]
    if orders:
        problems.append("ทิศที่น่าแตกกิ่ง เป็นคำใบ้ว่าเรื่องไหนน่าขยาย ไม่ใช่คำสั่งค้น ห้ามขึ้นต้นด้วย ค้น/หา/ดึง/เปิดดู: "
                        + " | ".join(h[:80] for h in orders[:3]))
    if s(r.get("เหตุผลที่พักงาน")):
        problems.append("ไม่ได้พักงาน แต่ช่อง เหตุผลที่พักงาน มีข้อความ ให้ใส่ \"\" หรือเลือก port พักงาน")
said_out = outlet_names(r)
if said_out:
    problems.append("ห้ามเอ่ยชื่อสำนักข่าว ชื่อเว็บข่าว หรือผู้ส่งข่าว (สัญญาไฟล์ข้อ 6): "
                    + " · ".join(f"{k} มีคำว่า {', '.join(ws)}" for k, ws in said_out[:5])
                    + " · ให้อ้างคนพูดจริงหรือผู้ออกเอกสารแทน ส่วนลิงก์ข่าวใช้ได้ตามเดิม")

def odd_in(x, key: str = "") -> list:
    """[(ช่อง, คำ, ภาษา)] ตัวอักษรภาษาอื่นในทุกช่องข้อความของคำตอบ ที่ไม่มีในข่าวต้นทาง"""
    if isinstance(x, dict):
        return [hit for k, v in x.items() for hit in odd_in(v, f"{key}.{k}" if key else k)]
    if isinstance(x, list):
        return [hit for v in x for hit in odd_in(v, key)]
    return [(key, w, lang) for w, lang in odd_words(x, raw_text)] if isinstance(x, str) else []


odd = odd_in(r)
if odd:
    problems.append("มีตัวอักษรภาษาอื่นที่ไม่ใช่ไทยหรืออังกฤษ และไม่มีในข่าวต้นทาง: "
                    + " · ".join(f"{k} มีคำ \"{w}\" ({lang})" for k, w, lang in odd[:8])
                    + " · เขียนเป็นภาษาไทย (ชื่อเฉพาะภาษาอังกฤษได้)")
# --- ปี พ.ศ. (5 ธ.ค. 2569 คุณTop ตรวจ 2.1: ใบงานเขียน "4 ธ.ค. 2026" คู่กับ "ปี 2593" ในใบเดียว เพราะเวลาเผยแพร่บนหัวใบข่าว
# เป็น ค.ศ. ภาษาอังกฤษ "December 5, 2026") · บล็อกนี้เหมือนกันทุกตัวอักษรในกติกา 2.1 และ 2.2
# ปี 20xx ที่ต่อจากชื่อเดือนไทย คำว่า ปี หรือ ค.ศ. = ตอบใหม่ · เว้นปีที่เนื้อข่าว (ใต้ ## เนื้อข่าว) เขียนไว้เอง เช่น "Vision 2030"
# ไม่นับหัวใบข่าว (ที่มาของปีผิด) และไม่นับในลิงก์ · ปีที่อยู่เดี่ยว ๆ ไม่จับ เพราะเป็นชื่อแผนหรือรุ่นได้
CE_YEAR = re.compile(r"(?:(?:ม\.ค|ก\.พ|มี\.ค|เม\.ย|พ\.ค|มิ\.ย|ก\.ค|ส\.ค|ก\.ย|ต\.ค|พ\.ย|ธ\.ค)\.?|มกราคม|กุมภาพันธ์|มีนาคม"
                     r"|เมษายน|พฤษภาคม|มิถุนายน|กรกฎาคม|สิงหาคม|กันยายน|ตุลาคม|พฤศจิกายน|ธันวาคม|ปี|ค\.ศ\.)\s*(20\d\d)(?!\d)")
_at = raw_text.find("## เนื้อข่าว")
BODY_YEARS = set(re.findall(r"(?<!\d)20\d\d(?!\d)", raw_text[_at:] if _at >= 0 else ""))


def ce_years(x, key: str = "") -> list:
    """[(ช่อง, ข้อความ)] ปี ค.ศ. ในทุกช่องข้อความของคำตอบ ที่เนื้อข่าวไม่ได้เขียนไว้เอง"""
    if isinstance(x, dict):
        return [hit for k, v in x.items() for hit in ce_years(v, f"{key}.{k}" if key else k)]
    if isinstance(x, list):
        return [hit for v in x for hit in ce_years(v, key)]
    if not isinstance(x, str):
        return []
    return [(key, m.group(0)) for m in CE_YEAR.finditer(LINK.sub(" ", x)) if m.group(1) not in BODY_YEARS]


ce = ce_years(r)
if ce:
    problems.append("ปีต้องเขียนเป็น พ.ศ. (ค.ศ. + 543 เช่น 4 ธ.ค. 2569): "
                    + " · ".join(f"{k} มี \"{t}\"" for k, t in ce[:8])
                    + " · ถ้าเนื้อข่าวไม่บอกปี ใช้ปีของเวลาเผยแพร่แล้วแปลงเป็น พ.ศ.")
if problems:
    write("_form_result.json", {"error": " · ".join(problems), "retry": True})
    sys.exit(0)

# --- ทำไฟล์
raw_files = [p for p in inputs if rel_in(p).startswith("ข้อมูลดิบ/")] or raws
reader_sheet = next((rel_in(p) for p in sorted(inputs, key=depth) if Path(p).name == f"ใบงานผู้อ่าน-{code}.md"), None)
score_sheet = next((p for p in sorted(inputs, key=depth) if Path(p).name == f"ใบคะแนนข่าว-{code}.md"), None)
# ที่อยู่ของแต่ละไฟล์ในชิ้นที่ส่งออก: ข้อมูลดิบ/ ของ 2.1 คงไว้ที่เดิม · ทุกไฟล์ขาเข้าไปอยู่ใน ข้อเสนอเดิม/ อีกชุด (ของเดิม 1.2 v2)
raw_dest = {p: rel_in(p) if rel_in(p).startswith("ข้อมูลดิบ/") else f"ข้อมูลดิบ/{Path(p).name}" for p in raw_files}
pick_dest = raw_dest.get(pick_rel) or f"ข้อเสนอเดิม/{rel_in(pick_rel)}"
_rd_first = sorted(_rd, key=depth)[0]
reader_dest = raw_dest.get(_rd_first) or f"ข้อเสนอเดิม/{rel_in(_rd_first)}"
score_dest = (raw_dest.get(score_sheet) or f"ข้อเสนอเดิม/{rel_in(score_sheet)}") if score_sheet else None
cat_name = f"_หมวดเจาะ-{code}.json"
links = ["## ไฟล์ที่ส่งต่อ", "",
         *([f"- ไฟล์ที่ ⑂ แยกหมวดของเฝ้า 3 อ่าน: [{cat_name}]({cat_name})"] if port == PASS else []),
         *[f"- ข้อมูลดิบฉบับเต็ม: [{d}]({d})" for d in raw_dest.values()],
         f"- ผลคัดข่าวของเฝ้า 1: [{pick_dest}]({pick_dest})",
         f"- ผู้อ่านหลักและทางเงินของข่าวนี้: [{reader_dest}]({reader_dest})",
         *([f"- ใบคะแนนข่าวของเฝ้า 1: [{score_dest}]({score_dest})"] if score_dest else []),
         "- ข้อเสนอและเอกสารต้นฉบับ: [ข้อเสนอเดิม/](ข้อเสนอเดิม/)",
         *([f"- ใบงานผู้อ่านเดิม: [ข้อเสนอเดิม/{reader_sheet}](ข้อเสนอเดิม/{reader_sheet})"] if reader_sheet
           else ["- ใบงานผู้อ่านเดิม: ไม่มีในชุดรับเข้า"]),
         "- ผลเจาะ: ยังไม่ถึงขั้นผลิต", ""]
if port == PARK:
    name = f"พักงาน-{code}.md"
    text = "\n".join([f"# พักงาน — {code}", "", f"- รหัสข่าว: {code}", f"- ข่าวต้นทาง: {link}", f"- ผู้อ่านหลัก: {READER}", "",
                      "## เหตุผลที่พักงาน", "", (r.get("เหตุผลที่พักงาน") or "").strip(), "",
                      *(["## ข้อจำกัดและสถานะ", "", r["ข้อจำกัดและสถานะ"].strip(), ""] if s(r.get("ข้อจำกัดและสถานะ")) else []),
                      *links])
else:
    name = f"ใบงาน-{code}.md"
    lines = [f"# ใบงานตั้งประเด็น v3 — {code}", "",
             "## หมวด", "",
             f"- category: {cat}", f"- subcat: {r['subcat']}",
             f"- tags: {', '.join(t.strip() for t in r.get('tags') or [] if isinstance(t, str) and t.strip()) or 'ไม่มี'}", "",
             "## ผู้อ่านหลัก", "", READER, "",
             f"(กติกาของกล่องอ่านจาก [{reader_dest}]({reader_dest}) ที่ 2.0ข ด่านขนาดเขียน)", "",
             f"ทำไมผู้อ่านหลักต้องรู้: {s(r.get('ทำไมผู้อ่านหลักต้องรู้'))}", "",
             "## คำถามลำต้น", "",
             f"คำถามหลัก: {s(r.get('คำถามหลัก'))}", "",
             f"ตัวเลขเงินของผู้อ่าน: {s(r.get('ตัวเลขเงินของผู้อ่าน'))} ({r.get('ตัวเลขนี้รู้ได้เมื่อไร')})", "",
             *[f"{k}. {q}: {four[q]}" for k, q in enumerate(FOUR, 1)], ""]
    if s(r.get("เหตุผลที่ปรับคำถามจากใบงานผู้อ่าน")):
        lines += [f"ปรับจากใบงานผู้อ่านเพราะ: {s(r.get('เหตุผลที่ปรับคำถามจากใบงานผู้อ่าน'))}", ""]
    lines += ["## สิ่งที่ต้องยืนยันจากต้นทาง", "", *[f"{k}. {t}" for k, t in enumerate(items("สิ่งที่ต้องยืนยันจากต้นทาง"), 1)], "",
              "## ทิศที่น่าแตกกิ่ง", "",
              "คำใบ้ให้ 5.1 แตกกิ่ง ไม่ใช่คำสั่งค้น", "",
              *[f"- {h}" for h in hints], "",
              "## ข้อมูลตั้งต้นจากข่าว", "",
              f"- รหัสข่าว: {code}", f"- วันที่ข่าว: {s(r.get('วันที่ข่าว'))}", f"- ข่าวต้นทาง: {link}",
              f"- หลักฐานที่ใช้ตั้งประเด็น: {s(r.get('หลักฐานที่ใช้ตั้งประเด็น'))}", "",
              r["ข้อมูลตั้งต้นจากข่าว"].strip(), "",
              "## ข้อจำกัดและสถานะ", "", (r.get("ข้อจำกัดและสถานะ") or "").strip() or "ไม่ได้ระบุ", "", *links]
    text = "\n".join(lines)
files = [{"name": f"{code}/{d}", "from": p} for p, d in raw_dest.items()]
# ใบงานที่ 2.4 ส่งกลับ (มีคำที่หลุดภาษา) ไม่ส่งต่อ · _QCภาษา ส่งต่อใน ข้อเสนอเดิม/ ให้ 2.4 นับครั้งที่ส่งกลับ
files += [{"name": f"{code}/ข้อเสนอเดิม/{rel_in(p)}", "from": p} for p in inputs if p != redo_rel]
files.append({"name": f"{code}/{name}", "text": text})
if port == PASS:
    files.append({"name": f"{code}/{cat_name}", "json": {CAT_KEY: cat}})
# ไฟล์ที่มีช่อง หมวดเจาะ ในชิ้นที่ส่งออก ต้องมีไฟล์เดียวพอดี (ส่งใบงาน) หรือไม่มีเลย (พักงาน)
carried = [f["name"] for f in files if "from" in f and has_cat(f["from"])] + \
          [f["name"] for f in files if isinstance(f.get("json"), dict) and CAT_KEY in f["json"]]
if len(carried) != (1 if port == PASS else 0):
    stop(f"ชิ้นงานที่จะส่งมีไฟล์ที่มีช่อง {CAT_KEY} {len(carried)} ไฟล์ ({', '.join(carried)}) ต้องมี {1 if port == PASS else 0} ไฟล์")
print(f"ข่าว {code} → {port}" + (f" · หมวดเจาะ {cat} / {r.get('subcat')}" if port == PASS else ""))
write("_form_result.json", {"port": port, "files": files})
