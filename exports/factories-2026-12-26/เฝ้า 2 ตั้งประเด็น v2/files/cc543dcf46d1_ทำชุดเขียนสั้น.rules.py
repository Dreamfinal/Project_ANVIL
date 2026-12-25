"""กติกาของกล่อง "2.0ง ทำชุดเขียนสั้น" (เฝ้า 2 v2 · AI คิดอย่างเดียว · ไม่ออกเน็ต)

17 ธ.ค. 2569 · คุณTop "ลงมือเลย และกู้ข่าวที่ควรผ่านมาด้วย" · ก่อนหน้านี้ 📥 2.0ค รอเขียนสั้น ไม่มีทางออก ข่าวตัน 30 ข่าวในวันแรกของ v2
หัวหน้าสั่ง "เขียนสั้น" = ข่าวชนิดที่นโยบายสั่งเก็บ ข่าวตอบเองได้ ≥ 2 ใน 3 ข้อ แต่ไม่มีตัวเลขเงินของผู้อ่านให้เจาะ → ไม่ผ่านเฝ้า 3 ส่งตรงไปเฝ้า 4
AI ตอบ 4 ช่องสั้นๆ (หมวด subcat คำถามหลัก tags) · โปรแกรมทำแฟ้มที่เฝ้า 4 ต้องใช้จากข่าวต้นทางตรงตัว ไม่แต่งข้อเท็จจริง

ANVIL รัน `python ทำชุดเขียนสั้น.rules.py before|after <โฟลเดอร์งาน>`
ขาเข้า: ชิ้นงานจาก 2.0ค หัวหน้าประเมิน ที่ _หัวหน้า-<รหัส>.json ช่อง คำสั่ง = เขียนสั้น
ขาออก: <รหัส>/ = ข้อมูลดิบ/ข่าวต้นทาง-<รหัส>.md (ตรงทุกไบต์) + ใบงาน + ผลคัดหลักฐาน + ผลเจาะ (ชื่อที่ "แตกข่าว" และ "บก วางโครง" ของเฝ้า 4 อ่าน)
        + ข้อเสนอเดิม/ ไฟล์ขาเข้าอื่นทุกไฟล์
คำตอบผิดทะเบียนหรือเอ่ยชื่อสำนักข่าว = ให้ AI ตอบใหม่ · ขาเข้าผิด = หยุดก่อนเรียก AI
"""
import json
import re
import sys
from pathlib import Path

PORT = "ชุดเขียนสั้น"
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

# ==== ขาเข้าเฝ้า 2 (บล็อกนี้เหมือนกันทุกตัวอักษรใน 2.0ก 2.0ข และ 2.0ค · แก้ต้องแก้พร้อมกัน) ====================
PICK_PREFIX = "_คัดข่าว-"
NEWS_FILE = "ข่าวต้นทาง-{}.md"
NEWS_ID = re.compile(r"[0-9a-f]{10}")
OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")  # ชุดเดียวกับ 4.1 เฝ้า 1 และ 2.1 (สัญญาไฟล์ข้อ 6)
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
OUT = "_form_before.json" if stage == "before" else "_form_result.json"


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str, retry: bool = False) -> None:
    """retry False = ขาเข้าผิด ทำซ้ำก็ไม่ดีขึ้น (ไปทางงานพัง) · True = ให้ AI ตอบใหม่"""
    write(OUT, {"error": why, "retry": retry})
    sys.exit(0)


caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน")
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
if not inputs:
    stop("ไม่มีไฟล์ขาเข้า")
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<port>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}


def piece_data(p: str) -> dict | None:
    """ค่าติดชิ้นที่เครื่องรับงานเขียนเอง (_data-N.json ชั้นบนสุด ที่มีช่อง folder) ไม่ใช่ไฟล์ของข่าว · ไม่ส่งต่อเป็นไฟล์
    (ส่งต่อแค่ values ให้เครื่องรับงานเขียนใหม่ · ถ้าส่งไฟล์ต่อ กล่องถัดไปจะได้ _data-1.json ซ้อน _data-1b.json)"""
    if "/" in rel[p] or not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return None
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return None
    return d if isinstance(d, dict) and "folder" in d else None


datas = sorted((p for p in inputs if piece_data(p) is not None), key=lambda p: Path(p).stem.endswith("b"), reverse=True)
VALUES = (piece_data(datas[0]).get("values") if datas else None) or {}  # ชิ้นที่พกไฟล์ชื่อ _data-1.json เอง เครื่องเขียนของตัวเองเป็น …b
VALUES = VALUES if isinstance(VALUES, dict) else {}
inputs = [p for p in inputs if p not in datas]
picks = [p for p in inputs if Path(p).name.startswith(PICK_PREFIX) and p.lower().endswith(".json")]
if len(picks) != 1:
    stop(f"ขาเข้าต้องมีผลคัดข่าว _คัดข่าว-<รหัสข่าว>.json จากเฝ้า 1 1 ไฟล์ (ได้ {len(picks)})")
pick_rel = picks[0]
try:
    pick = json.loads((job / pick_rel).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{rel[pick_rel]} ไม่ใช่ JSON ที่ถูกต้อง")
code = pick.get("ข่าว") if isinstance(pick, dict) else None
if not isinstance(code, str) or not NEWS_ID.fullmatch(code) or Path(pick_rel).name != f"{PICK_PREFIX}{code}.json":
    stop(f"{rel[pick_rel]} ช่อง ข่าว ต้องเป็นรหัสข่าว 10 ตัวที่ตรงกับชื่อไฟล์ (ได้ {code!r})")
said = pick.get("ชื่อที่ห้ามเอ่ย")
if not isinstance(said, list) or not all(isinstance(w, str) for w in said):
    stop(f"{rel[pick_rel]} ช่อง ชื่อที่ห้ามเอ่ย ต้องเป็นรายการข้อความ (ได้ {said!r})")
BANNED: list = []
for w in (*OUTLET_WORDS, *said):
    w = " ".join(w.split())
    if w and w.lower() not in [b.lower() for b in BANNED]:
        BANNED.append(w)
CHECKED = [w for w in BANNED if len(w) >= (3 if w.isascii() else 5)]  # คำสั้นเกินไปจะไปตรงคำธรรมดา (แบบ 2.1)
raws = [p for p in inputs if Path(p).name == NEWS_FILE.format(code)]
if len(raws) != 1:
    stop(f"ขาเข้าต้องมีไฟล์ข่าว {NEWS_FILE.format(code)} 1 ไฟล์ (ได้ {len(raws)})")
raw_rel = raws[0]
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")
DIR = f"{code}/"  # ชิ้นงานหนึ่งชิ้น = โฟลเดอร์บนสุดโฟลเดอร์เดียว (worker._form_write) · ไฟล์ในชิ้นถึงกล่องถัดไปโดยไม่มีชื่อโฟลเดอร์นี้
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")


def flat(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


BODY = flat(raw_text)


def outlet_names(x, key: str = "") -> list:
    """[(ช่อง, [ชื่อที่เจอ])] ไม่นับในลิงก์ · ชื่ออังกฤษต้องตรงทั้งคำ (แบบ 2.1)"""
    if isinstance(x, dict):
        return [hit for k, v in x.items() for hit in outlet_names(v, f"{key}.{k}" if key else k)]
    if isinstance(x, list):
        return [hit for i, v in enumerate(x, 1) for hit in outlet_names(v, f"{key}[{i}]")]
    if not isinstance(x, str):
        return []
    t = LINK.sub(" ", x).lower()
    found = [w for w in CHECKED if (re.search(rf"(?<![a-z0-9]){re.escape(w.lower())}(?![a-z0-9])", t)
                                   if re.fullmatch(r"[a-z0-9 .\-]+", w.lower()) else w.lower() in t)]
    return [(key, found)] if found else []


carry = [{"name": f"{DIR}{rel[p]}", "from": p} for p in inputs]
# ==== จบบล็อกขาเข้า ===================================================================================================


def only(prefix: str) -> dict:
    """ไฟล์ <prefix><รหัส>.json ของขาเข้า มีไฟล์เดียวพอดีและเป็นของข่าวนี้"""
    hit = [p for p in inputs if Path(p).name == f"{prefix}{code}.json"]
    if len(hit) != 1:
        stop(f"ขาเข้าต้องมี {prefix}{code}.json 1 ไฟล์ (ได้ {len(hit)})")
    try:
        d = json.loads((job / hit[0]).read_text(encoding="utf-8-sig"))
    except ValueError:
        stop(f"{rel[hit[0]]} ไม่ใช่ JSON ที่ถูกต้อง")
    if not isinstance(d, dict) or d.get("ข่าว") != code:
        stop(f"{rel[hit[0]]} ช่อง ข่าว ต้องเป็น {code}")
    return d


chief, rd = only("_หัวหน้า-"), only("_ผู้อ่าน-")
if chief.get("คำสั่ง") != "เขียนสั้น":
    stop(f"กล่องนี้รับเฉพาะข่าวที่หัวหน้าสั่ง เขียนสั้น (ได้ {chief.get('คำสั่ง')!r})")
READER = " ".join(str(rd.get("ผู้อ่านเป้าหมาย") or "").split())
if not READER:
    stop("ไม่มี ผู้อ่านเป้าหมาย จาก 2.0ข ด่านขนาด")


def line_of(key: str) -> str:
    m = re.search(rf"^- {re.escape(key)}:\s*(.+)$", raw_text.replace("\r\n", "\n"), re.M)
    return m.group(1).strip().strip("<>") if m else ""


def paras() -> list:
    """ย่อหน้าใต้ ## เนื้อข่าว ตามลำดับ (สูตรเดียวกับ news_paras ใน แตกข่าว.py ของเฝ้า 4)"""
    m = re.search(r"^## เนื้อข่าว\b[^\n]*\n+(.*?)(?=\n## |\Z)", raw_text.replace("\r\n", "\n"), re.M | re.S)
    ps = [" ".join(x.split()) for x in re.split(r"\n\s*\n", m.group(1) if m else "") if x.strip()]
    return [x for x in ps if not x.startswith("คัดจากหน้าข่าว") and not re.fullmatch(r"โดย\s+\S.{0,60}", x)]


TITLE, WHEN, PARAS = line_of("หัวข้อข่าว"), line_of("เวลา"), paras()
if not TITLE or not WHEN or not PARAS:
    stop(f"{rel[raw_rel]} ต้องมี หัวข้อข่าว เวลา และเนื้อข่าว")

if stage == "before":
    menu = "\n".join(f"- {k}: {', '.join(v)}" for k, v in REGISTRY.items())
    print(f"ข่าว {code} · เขียนสั้น · ผู้อ่านหลัก {READER}")
    write("_form_before.json", {"attach": [raw_rel], "prompt": f"ไฟล์ข่าวของชิ้นนี้: {rel[raw_rel]}\n\nผู้อ่านหลักของข่าวนี้: {READER}"
                                f"\n\nทะเบียนหมวดและ subcat (เลือกได้เฉพาะในนี้ subcat ต้องอยู่ในหมวดที่เลือก):\n{menu}"})
    sys.exit(0)

# ---- after ------------------------------------------------------------------------------------------------------
try:
    answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    stop("คำตอบไม่ใช่ JSON", True)
r = answer.get("record") if isinstance(answer, dict) else None
if not isinstance(r, dict):
    stop("คำตอบต้องมี record", True)
cat, sub = r.get("หมวด"), r.get("subcat")
if cat not in REGISTRY:
    stop(f"หมวด {cat!r} ไม่อยู่ในทะเบียน ({', '.join(REGISTRY)})", True)
if sub not in REGISTRY[cat]:
    stop(f"subcat {sub!r} ไม่ใช่หัวข้อย่อยของ {cat} (ใช้ได้: {', '.join(REGISTRY[cat])})", True)
ask = " ".join(str(r.get("คำถามหลัก") or "").split())
if not 20 <= len(ask) <= 220 or not re.search(r"[ก-๙]", ask):
    stop(f"คำถามหลักต้องเป็นภาษาไทย 20–220 ตัวอักษร (ได้ {len(ask)})", True)
tags = [" ".join(t.split()) for t in r.get("tags") or [] if isinstance(t, str) and t.strip()]
named = outlet_names({"คำถามหลัก": ask, "tags": tags})
if named:
    stop("ห้ามเอ่ยชื่อสำนักข่าว: " + " · ".join(f"{k} {', '.join(v)}" for k, v in named), True)

news = f"ข้อมูลดิบ/{NEWS_FILE.format(code)}"
gap = (f"ข่าวนี้ไม่มีตัวเลขเงินของผู้อ่านหลัก ({READER}) ห้ามคำนวณหรือเดาผลเป็นตัวเงิน และห้ามเขียนเหมือนรู้ · "
       "ไม่ได้ค้นข้อมูลนอกข่าวต้นทาง ห้ามเติมข้อเท็จจริงจากความจำ")
sheet = [f"# ใบงานเขียนสั้น — {code}", "", "## หมวด", "", f"- category: {cat}", f"- subcat: {sub}", f"- tags: {', '.join(tags) or 'ไม่มี'}", "",
         "## ผู้อ่านหลัก", "", READER, "", "## คำถามหลัก", "", ask, "",
         "## วิธีเขียนข่าวนี้", "",
         "ข่าวสั้น: ตอบว่าเกิดอะไรขึ้น ทำไม และเกี่ยวกับผู้อ่านอย่างไร เท่าที่ข่าวต้นทางบอก · สั้นกว่า 400 คำได้ ห้ามยืด ห้ามเขียนซ้ำ", "",
         f"- ห้ามเอ่ยชื่อสำนักข่าว ผู้เขียนข่าว และห้ามใส่ลิงก์ข่าวต้นทาง: {', '.join(BANNED)}",
         "- หัวข้อ ที่มา ท้ายข่าว: เขียนชื่อบริษัท หน่วยงาน หรือคนที่ออกประกาศหรือให้ข้อมูลตามที่ข่าวบอก เป็นข้อความ ไม่ใส่ลิงก์",
         "- ติดตามต่อ: ไม่ต้อง", "", "## ข้อมูลตั้งต้นจากข่าว", "", f"- รหัสข่าว: {code}", f"- วันที่ข่าว: {WHEN}", "- ข่าวต้นทาง: ดูในไฟล์ข่าว (ใช้ภายใน)", "",
         "## ข้อจำกัดและสถานะ", "", gap, ""]
facts = [f"- **R{n}** “{x}”" for n, x in enumerate(PARAS, 1)]
proof = [f"# ผลคัดหลักฐาน — {code}", "", "## แก่นข่าว", "", f"- แก่น: {TITLE}", "- ที่มา: หัวข่าวต้นทาง (ข่าวเขียนสั้น ไม่ผ่านเฝ้า 3)", "",
         "## ผ่าน", "", "- ไม่มี (ไม่ได้ตรวจกับเอกสารอื่น)", "", "## ข่าวต้นทางรายงาน", "",
         "ใช้เขียนได้ทุกข้อ · คัดตรงตัวจากข่าวต้นทางทีละย่อหน้า · อ้างคนพูดจริงหรือผู้ออกประกาศที่อยู่ในคำยก ห้ามเอ่ยชื่อสำนักข่าว", "",
         *facts, "", "## ห้ามเขียนเกิน", "", f"- {gap}", "", "## ไฟล์ในแพ็ก", "", f"- ข่าวต้นทาง: [{news}]({news})", ""]
dig = [f"# ผลเจาะ — {code}", "", f"- รหัสข่าว: {code}", f"- หมวด: {cat}", f"- subcat: {sub}", f"- วันที่ข่าว: {WHEN}", f"- ผู้อ่านหลัก: {READER}", "",
       "## คำตอบสั้น", "", "ข่าวนี้หัวหน้าสั่งเขียนสั้น จึงไม่ได้ส่งนักเจาะค้นข้อมูลเพิ่ม · ใช้ข้อเท็จจริงจากข่าวต้นทางใน ผลคัดหลักฐาน เท่านั้น", "",
       "## สิ่งที่ต้องติดตามต่อ", "", "ไม่พบข้อมูลติดตามต่อ", ""]
text = lambda lines: "\n".join(lines)  # noqa: E731
files = [{"name": f"{DIR}{news}", "from": raw_rel},
         {"name": f"{DIR}ใบงาน-{code}.md", "text": text(sheet)},
         {"name": f"{DIR}ผลคัดหลักฐาน-{code}.md", "text": text(proof)},
         {"name": f"{DIR}ผลเจาะ-{code}.md", "text": text(dig)},
         *[{"name": f"{DIR}ข้อเสนอเดิม/{rel[p]}", "from": p} for p in inputs if p != raw_rel]]
print(f"ข่าว {code}: ชุดเขียนสั้น · {cat}/{sub} · ข้อเท็จจริง {len(facts)} ย่อหน้า")
write("_form_result.json", {"port": PORT, "files": files, "values": VALUES, "note": f"ชุดเขียนสั้น: {cat}/{sub} · {ask}"[:500]})
