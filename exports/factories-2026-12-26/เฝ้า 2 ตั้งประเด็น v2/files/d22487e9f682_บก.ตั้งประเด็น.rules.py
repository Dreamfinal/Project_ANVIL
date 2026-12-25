"""กติกาของกล่อง "บก ตั้งประเด็น" (เฝ้า 2 ตั้งประเด็น · กรุ๊ป 1 · บก.ตั้งประเด็น v2 · AI คิดอย่างเดียว · ไม่ออกเน็ต)
ทำ 14 ธ.ค. 2569 (คุณBig): หัวหน้าเห็นว่ากล่องนี้อ่านไฟล์ตัวอย่างไม่ครบ → เปลี่ยนเป็นโหมดซิ่ง ANVIL แนบตัวอย่างทุกไฟล์ในคำสั่งเอง
ชิ้นงานออกเหมือนกล่องเดิม: นักเจาะเฝ้า 3 (form/นักเจาะ.rules.py) อ่านใบงานจากชื่อ ใบงาน-<เลขข่าว>.md และบรรทัด
- category / - subcat / - วันที่ข่าว / - แหล่งหลัก / - tags / - ติดตามต่อ กับหัวข้อ ## คำถามหลัก · กติกานี้เขียนชื่อเหล่านี้เอง

ANVIL รัน `python บก.ตั้งประเด็น.rules.py before|after <โฟลเดอร์งาน>`
before: ขาเข้า = ไฟล์ข่าว <เว็บ>-<เลขข่าว>.md + ข้อเสนอผู้อ่าน.md (การ์ดหนึ่งใบจาก บก กลุ่มเป้าหมาย) + _data-*.json
        ({"folder": "<ชื่อไฟล์ข่าวตัดนามสกุล>-<เลขเรื่อง>-<รหัสมุม>"} ที่ ANVIL เขียนเอง) · แนบข่าวกับการ์ดให้ AI อ่าน
after:  ตรวจคำตอบ แล้วทำชิ้นงาน <ชื่อโฟลเดอร์ขาเข้า>/ ในพอร์ตหมวดที่ตอบ (หรือ พักงาน)
    <โฟลเดอร์>/ใบงาน-<เลขข่าว>.md       กติกาเขียนจากคำตอบ (หัวใบงาน มุมผู้อ่าน แหล่งหลัก ผลตัดสิน กติกาใส่เอง)
    <โฟลเดอร์>/<ไฟล์ขาเข้าทุกไฟล์>      คัดลอกตรงต้นฉบับทุกไบต์ (from) ยกเว้น _data-*.json
คำตอบผิดกติกา = ให้ AI ตอบใหม่ (retry) · ขาเข้าผิด = หยุดก่อนเรียก AI (retry False)
"""
import json
import re
import sys
from pathlib import Path

HOLD = "พักงาน"
CARD_FILE = "ข้อเสนอผู้อ่าน.md"
SUBCATS = {
    "central-bank": "fed, fomc, fed-chair, ecb, boj, boe, pboc, bot, rba, central-banks, interest-rate",
    "economic-data": "cpi, pce, inflation, gdp, non-farm, unemployment, pmi, retail-sales, consumer-confidence, trade-balance",
    "economy": "global-economy, us-economy, china-economy, europe-economy, japan-economy, thailand-economy, india-economy, "
               "emerging-markets, recession, us-debt",
    "forex": "usd, eur, jpy, gbp, chf, cad, aud, nzd, thb, cny, sgd, krw, inr, forex-market, currency-war, fx-intervention, reserves",
    "commodity": "gold, silver, oil, natural-gas, opec, copper, agriculture, energy",
    "stock-market": "indices, us-stocks, nasdaq, dow-jones, sp500, china-stocks, hang-seng, japan-stocks, europe-stocks, "
                    "thai-stocks-news, set-index, india-stocks",
    "stocks": "earnings, ipo, mna, dividend, ai, tech-stocks, semiconductor, ev, energy-stocks, banking-stocks",
    "crypto": "crypto, bitcoin, ethereum, solana, xrp, altcoin, usdt, defi, crypto-regulation",
    "investment": "investing, funds, etf, bond, forex-cfd",
    "geopolitics": "war, trade-war, us, international",
    "people": "trump, warren-buffett, elon-musk, jensen-huang, sam-altman, jamie-dimon, larry-fink, ray-dalio, cathie-wood, "
              "michael-saylor",
}
SUBCATS = {k: [x.strip() for x in v.split(",")] for k, v in SUBCATS.items()}

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}
OUT = "_form_before.json" if stage == "before" else "_form_result.json"


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str) -> None:
    write(OUT, {"error": why, "retry": False})
    sys.exit(0)


if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว")

inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]


DATA = re.compile(r"_data(-\d+b?)?\.json")  # บันทึกที่ ANVIL เขียนเอง ไม่ใช่ไฟล์ของข่าว · ตัดออกตามชื่อไฟล์ (แบบ ref-22 ของหัวหน้า)


def folder_of(p: str):
    """ชื่อโฟลเดอร์จากช่อง folder ของ _data-*.json (มีช่องอื่นด้วยก็อ่านได้) · ไม่มี = None"""
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return None
    f = d.get("folder") if isinstance(d, dict) else None
    return f.strip() if isinstance(f, str) and f.strip() else None


datas = [p for p in inputs if DATA.fullmatch(Path(p).name)]
folders = {f for f in (folder_of(p) for p in datas) if f}
inputs = [p for p in inputs if p not in datas]
cards = [p for p in inputs if Path(p).name == CARD_FILE]
sheets = [p for p in inputs if Path(p).name.startswith("ใบงาน-")]
if sheets:
    stop(f"ขาเข้ามี {Path(sheets[0]).name} อยู่แล้ว · การ์ดนี้ผ่าน บก ตั้งประเด็นไปแล้ว ส่งการ์ดจาก บก กลุ่มเป้าหมายใหม่")
news = [p for p in inputs if p.lower().endswith(".md") and Path(p).name != CARD_FILE]
if len(cards) != 1 or len(news) != 1:
    stop(f"ขาเข้าต้องมีไฟล์ข่าว 1 ไฟล์และ {CARD_FILE} 1 ไฟล์ (ได้ข่าว {len(news)} การ์ด {len(cards)}: "
         f"{', '.join(Path(p).name for p in inputs[:8])}) · หนึ่งงานคือการ์ดหนึ่งใบจาก บก กลุ่มเป้าหมาย")
CARD, NEWS = cards[0], news[0]
NEWS_NAME = Path(NEWS).name
m = re.fullmatch(r"[A-Za-z0-9]+-([0-9A-Za-z]+)", Path(NEWS).stem)
if not m:
    stop(f"ชื่อไฟล์ข่าว {NEWS_NAME} ต้องเป็นแบบ <เว็บ>-<เลขข่าว>.md เช่น ryt9-12861426.md · ใช้ตั้งชื่อใบงาน")
NID = m.group(1)
SHEET = f"ใบงาน-{NID}.md"
if len(folders) > 1:
    stop(f"ขาเข้ามีชื่อโฟลเดอร์หลายชื่อ ({', '.join(sorted(folders))}) · หนึ่งงานต้องเป็นการ์ดใบเดียว")
FOLDER = next(iter(folders)) if folders else Path(NEWS).stem
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", FOLDER):
    stop(f"ชื่อโฟลเดอร์ขาเข้า {FOLDER!r} ใช้เป็นชื่อโฟลเดอร์ชิ้นงานไม่ได้")

card_text = (job / CARD).read_text(encoding="utf-8-sig", errors="replace")
hm = re.search(r"^## ใบ (\d+)-(\d\d):", card_text, re.M)
am = re.search(r"^\*\*มุม:\*\*\s*(\d\d)\s*(.*)$", card_text, re.M)
if not hm or not am:
    stop(f"{CARD_FILE} ต้องมีหัว ## ใบ <เลขเรื่อง>-<รหัสมุม>: และบรรทัด **มุม:** <รหัส> <ชื่อมุม> · การ์ดผิดรูปแบบจาก บก กลุ่มเป้าหมาย")
CODE = am.group(1)
ANGLE = f"{am.group(1)} {am.group(2).strip()}".strip()
if hm.group(2) != CODE:
    stop(f"{CARD_FILE} หัวใบ {hm.group(1)}-{hm.group(2)} ไม่ตรงกับบรรทัด **มุม:** {CODE}")
qm = re.search(r"^\*\*อยากรู้ต่อ:\*\*\s*(.*)$", card_text, re.M)
CARD_ASKS = (qm.group(1) if qm else "").count("?") + (qm.group(1) if qm else "").count("？")

if stage == "before":
    print(f"ข่าว {NEWS_NAME} · การ์ด {hm.group(1)}-{CODE} · โฟลเดอร์ {FOLDER} · คำถามในการ์ด {CARD_ASKS}")
    write("_form_before.json", {
        "attach": [NEWS, CARD],
        "prompt": f"ไฟล์ข่าวของชิ้นนี้: {NEWS_NAME} · การ์ด: {CARD_FILE} (ใบ {hm.group(1)}-{CODE} มุม {ANGLE})\n"
                  f"การ์ดนี้มีคำถามใน “อยากรู้ต่อ” {CARD_ASKS} ข้อ (นับตามเครื่องหมาย ?)\n"
                  f"กติกาของกล่องจะเขียน {SHEET} ใส่บรรทัด แหล่งหลัก มุมผู้อ่าน และผลตัดสินให้เอง และคัดลอกไฟล์ข่าวกับการ์ดไปกับใบงาน"})
    sys.exit(0)

# ---------------- after ----------------
answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
port, r = answer["port"], answer["record"]
one = lambda v: " ".join(str(v).split()) if isinstance(v, str) else ""  # noqa: E731
cat, sub = one(r.get("category")), one(r.get("subcat"))
follow = one(r.get("ติดตามต่อ"))
sets = r.get("สิ่งที่นักเจาะต้องตรวจ") or []
crit = [one(x) for x in r.get("เกณฑ์ตอบคำถาม") or [] if one(x)]
ask = one(r.get("คำถามหลัก"))
problems = []

if CODE == "00" and port != HOLD:
    problems.append("การ์ดรหัส 00 ต้องพักงานทันที (port พักงาน) โดยไม่ต้องตรวจ (ก)–(ค)")
if port == HOLD:
    if cat or sub:
        problems.append("พักงาน ต้องใส่ category และ subcat เป็น \"\"")
    if len(one(r.get("เหตุผลที่พักงาน"))) < 5:
        problems.append("พักงาน ต้องบอกเหตุผลที่พักงาน")
    if CODE == "00":
        if ask:
            problems.append("การ์ดรหัส 00 ใส่ คำถามหลัก เป็น \"\"")
        if "00" not in one(r.get("เหตุผลที่พักงาน")):
            problems.append("การ์ดรหัส 00 เขียนเหตุผลที่พักว่า “การ์ดรหัส 00” ตามด้วยสิ่งที่การ์ดบอกว่าต้องได้เพิ่ม")
else:
    if cat != port:
        problems.append(f"category ({cat or 'ว่าง'}) ต้องตรงกับ port ที่ส่ง ({port})")
    elif sub not in SUBCATS[cat]:
        problems.append(f"subcat ของ {cat} ต้องเป็นค่าหนึ่งใน {', '.join(SUBCATS[cat])} (ได้ {sub or 'ว่าง'})")
    if not re.match(r"^(ต้อง|ไม่ต้อง)\s*—\s*\S", follow):
        problems.append("ติดตามต่อ ต้องขึ้นต้นด้วย ต้อง หรือ ไม่ต้อง ตามด้วย — และเหตุผลสั้น ๆ")
    if not ask or not ask.rstrip("”\"' ").endswith(("?", "？")):
        problems.append("คำถามหลัก ต้องเป็นคำถามแรกของการ์ด ลงท้ายด้วย ?")
    if not sets:
        problems.append("สิ่งที่นักเจาะต้องตรวจ ต้องมีอย่างน้อยหนึ่งชุดต่อหนึ่งคำถามในการ์ด")
    for i, s in enumerate(sets, 1):
        if len(one(s.get("ชื่อชุด"))) < 3 or len(one(s.get("คำถาม"))) < 5:
            problems.append(f"ชุดที่ {i} ต้องมีชื่อชุดและคำถามที่ชุดนี้ตอบ")
        if not [x for x in s.get("สิ่งที่ต้องหา") or [] if len(one(x)) >= 5]:
            problems.append(f"ชุดที่ {i} ({one(s.get('ชื่อชุด'))[:40]}) ต้องมีสิ่งที่ต้องหาเป็นข้อย่อยอย่างน้อย 1 ข้อ")
        if len(one(s.get("หาไปทำไม"))) < 5:
            problems.append(f"ชุดที่ {i} ({one(s.get('ชื่อชุด'))[:40]}) ต้องปิดด้วย หาไปทำไม")
    nums = [s.get("คำถามข้อ") for s in sets]
    if nums != sorted(nums):
        problems.append(f"เรียงชุดตามลำดับคำถามในการ์ด (ได้คำถามข้อ {nums})")
    same = one(r.get("ผู้อ่านและคำถาม")).startswith("ตามการ์ด")
    if same and CARD_ASKS:
        miss = [k for k in range(1, CARD_ASKS + 1) if k not in nums]
        if miss and not (follow.startswith("ไม่ต้อง") and miss == [CARD_ASKS]):
            problems.append(f"การ์ดมีคำถาม {CARD_ASKS} ข้อ แต่ยังไม่มีชุดของคำถามข้อ {', '.join(map(str, miss))} · ห้ามข้ามคำถามข้อใด")
    if follow.startswith("ต้อง") and not (sets and "ติดตามต่อ" in one(sets[-1].get("ชื่อชุด"))):
        problems.append("ติดตามต่อ: ต้อง ต้องมีชุดสุดท้ายชื่อ ชุดติดตามต่อ")
    if not crit:
        problems.append("เกณฑ์ตอบคำถาม ต้องมีอย่างน้อย 1 ข้อ")
if problems:
    write(OUT, {"error": " · ".join(problems), "retry": True})
    sys.exit(0)

quote = lambda v: v.strip() if isinstance(v, str) and v.strip() else '""'  # noqa: E731
NUM = re.compile(r"^[0-9]+[.)]\s*")  # เลขข้อที่ AI พิมพ์มาเอง กติกาใส่เลขให้ใหม่


def render_set(s: dict) -> list:
    why = re.sub(r"^\s*หาไปทำไม\s*:\s*", "", (s.get("หาไปทำไม") or "").strip())
    steps = [one(x) for x in s.get("สิ่งที่ต้องหา") or [] if one(x)]
    return [f"- **{one(s['ชื่อชุด']).strip('*')}** (คำถาม {s['คำถามข้อ']}: {one(s['คำถาม'])})",
            f"  {one(s.get('ต้นทางบอก')) or 'ต้นทางยังไม่บอกเรื่องนี้'}",
            *[f"  {k}. {NUM.sub('', t)}" for k, t in enumerate(steps, 1)],
            "", f"  หาไปทำไม: {one(why)}", ""]


body = [f"- category: {cat if port != HOLD else chr(34) * 2}",
        f"- subcat: {sub if port != HOLD else chr(34) * 2}",
        f"- วันที่ข่าว: {quote(one(r.get('วันที่ข่าว')))}",
        f"- แหล่งหลัก: {NEWS_NAME}",
        f"- tags: {quote(one(r.get('tags')))}",
        f"- มุมผู้อ่าน: {ANGLE}",
        f"- ติดตามต่อ: {follow if port != HOLD and follow else chr(34) * 2}",
        "", "## คำถามหลัก", quote(ask),
        "", "## ผู้อ่านและคำถาม", quote(r.get("ผู้อ่านและคำถาม")),
        "", "## สิ่งที่นักเจาะต้องตรวจ", ""]
for s in sets:
    body += render_set(s)
if not sets:
    body += ['""', ""]
body += ["## เกณฑ์ตอบคำถาม", *([f"{k}. {NUM.sub('', t)}" for k, t in enumerate(crit, 1)] or ['""']),
         "", "## ข้อจำกัดและสถานะ", quote(r.get("ข้อจำกัดและสถานะ")),
         "", "## ผลตัดสิน", "พักงาน" if port == HOLD else f"ส่งเจาะ ช่อง {port}",
         "", "## เหตุผลที่พักงาน", quote(r.get("เหตุผลที่พักงาน")) if port == HOLD else '""', ""]

files = [{"name": f"{FOLDER}/{SHEET}", "text": "\n".join(body)}]
files += [{"name": f"{FOLDER}/{Path(p).name}", "from": p} for p in inputs]
print(f"การ์ด {FOLDER}: {port} · {len(sets)} ชุด")
write("_form_result.json", {"port": port, "files": files})
