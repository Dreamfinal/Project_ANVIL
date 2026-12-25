"""กติกาของกล่องนักเจาะ 11 หมวด "1.x นักเจาะ · <category>" (เฝ้า 3 เจาะข้อมูล · AI คิดอย่างเดียว · ค้นเว็บได้อิสระ)
ไฟล์เดียวใช้ทุกหมวด: หมวดของกล่องอ่านจากชื่อกล่อง (คำหลัง "·") · subcat ของแต่ละหมวดตรงกับ AGENTS.md ของหมวดนั้น

ANVIL รัน `python นักเจาะ.rules.py before|after <โฟลเดอร์งาน>`
before: หาไฟล์ของข่าวในขาเข้า (ใบงานจากเฝ้า 2) แนบไฟล์ข้อความที่ไม่ซ้ำกันทุกไฟล์ให้ AI อ่าน
        กติกาไม่บอก AI ว่าต้องค้นอะไรหรือกี่ครั้ง การค้นเว็บเป็นของ AI ทั้งหมด (AGENTS.md "การค้นเว็บ")
after:  ตรวจคำตอบ แล้วทำชิ้นงานหนึ่งชิ้นเป็นโฟลเดอร์ <เลขข่าว>/ ส่งทาง ผลเจาะ (ไป 2.1) หรือ พักงาน
    <เลขข่าว>/ต้นฉบับ/ต้นฉบับ-<n>-<เว็บ>.md  หน้าเว็บในช่อง ต้นฉบับ ที่สคริปต์นี้ดึงมาเอง ตรงตัว ไม่ผ่าน AI (2 ธ.ค. 2569)
    <เลขข่าว>/ต้นฉบับ/ราคา-<n>-<รหัส>.md    ราคาจริงของตราสารในช่อง ราคา ที่สคริปต์นี้ดึงจากข้อมูลตลาดเอง ไม่ผ่าน AI (8 ธ.ค. 2569)
    <เลขข่าว>/<ทุกไฟล์ขาเข้า>          ชื่อ โฟลเดอร์ และเนื้อหาเดิมทุกไบต์ (from)
    <เลขข่าว>/ผลเจาะ-<เลขข่าว>.md      หัวไฟล์จากใบงาน + ผลเจาะของ AI + รายการไฟล์ (พักงาน: พักงาน-<เลขข่าว>.md)
สิ่งที่ 2.1 นักตรวจตัวเลขต้องได้: ข้อมูลดิบ ryt9-<เลขข่าว>.md (หรือ <เว็บคู่แข่ง>-<รหัสข่าว>.md) · ผลเจาะ-<เลขข่าว>.md · ใบงาน · ข้อเสนอเดิม/
ขาเข้าไม่มีทั้งข้อมูลดิบและใบงาน = กติกาพักงานเอง · คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไร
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
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}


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


# ชื่อโฟลเดอร์ของชิ้นงาน (ANVIL ส่งมาใน _data-*.json {"folder": ...} ไม่ได้อยู่ในชื่อไฟล์) ใช้ตั้งรหัสใบด้านล่าง
data_folders = set()
for p in inputs:
    if folder_note(p):
        try:
            d = json.loads((job / p).read_text(encoding="utf-8-sig"))
        except ValueError:
            continue
        if isinstance(d, dict) and isinstance(d.get("folder"), str):
            data_folders.add(d["folder"].strip())
inputs = [p for p in inputs if not folder_note(p)]
sha = {p: hashlib.sha256((job / p).read_bytes()).hexdigest() for p in inputs}
depth = lambda p: (rel[p].startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/")), rel[p].count("/"), len(rel[p]))
# เลขข่าว (9 ธ.ค. 2569 คุณBig อนุมัติ): ข่าว ryt9 ใช้เลขล้วน · ข่าวเว็บคู่แข่ง 7 เว็บ (เฝ้า 1 กรุ๊ป 7 เว็บ) ใช้รหัส 10 ตัว 0-9a-f
# และไฟล์ข้อมูลดิบชื่อ <เว็บ>-<รหัส>.md (bbc cna cnbc dailyupside guardian kitco straitstimes) · รหัสใบ = รหัสข่าว + 4 หลัก
RAW_SITES = "ryt9|bbc|cna|cnbc|dailyupside|guardian|kitco|straitstimes"
NID = r"\d+|[0-9a-f]{10}(?:\d{4})?"
codes = {m.group(1) for p in inputs
         for m in [re.fullmatch(rf"(?:{RAW_SITES}|ใบงาน|ใบงานผู้อ่าน|รายละเอียดข่าว)-({NID})\.md", Path(p).name)] if m}
if len(codes) != 1:
    write(OUT, {"error": f"ขาเข้าต้องเป็นข่าวเดียว (เจอเลขข่าว {sorted(codes) or 'ไม่มี'} ใน {', '.join(rel[p] for p in inputs[:10])})",
                "retry": False})
    sys.exit(0)
code = codes.pop()
pick = lambda pat: next(iter(sorted((p for p in inputs if re.fullmatch(pat, Path(p).name)), key=depth)), None)
raw = pick(rf"(?:{RAW_SITES})-{code}\.md")
sheet = pick(rf"(?:ใบงาน|ใบงานตั้งประเด็น|ใบงาน-ตั้งประเด็น)-{code}\.md")
missing = not raw and not sheet
# --- รหัสใบ (9 ธ.ค. 2569 คุณBig "ทาง 1 Rex แก้เอง"): เฝ้า 2 แตกข่าวหนึ่งข่าวเป็นหลายใบ (ข่าวรวมหลายเรื่อง และมุมผู้อ่าน)
# แต่ละใบมาในโฟลเดอร์ <ชื่อไฟล์ข่าว>-<เลขเรื่อง>[-<รหัสมุม>] เช่น ryt9-12862110-1-06 โดยไฟล์ข้างในยังชื่อ ryt9-12862110.md เหมือนกันทุกใบ
# ถ้าใช้เลขข่าวต่อ ใบของข่าวเดียวกันจะชื่อซ้ำกันตั้งแต่ที่นี่ไปจนถึงเว็บ (ไฟล์บทความ รีพอท หน้า QC slug ทับกัน)
# จึงให้รหัสใบ = เลขข่าว + เลขเรื่อง 2 หลัก + รหัสมุม 2 หลัก (ไม่มีรหัสมุม = 00) เช่น 128621100106 · ข่าวคู่แข่ง 839cd8f7410101
# แล้วเปลี่ยนชื่อไฟล์ที่มีเลขข่าวท้ายชื่อเป็นรหัสใบตอนส่งออก กล่องถัดไปทุกกล่องอ่านรหัสจากชื่อไฟล์ จึงได้รหัสใบไปเองโดยไม่ต้องแก้
# ขาเข้าที่ไม่มีโฟลเดอร์แบบนี้ (ข่าวเดียวใบเดียวแบบเดิม) ใช้เลขข่าวเหมือนเดิม
src_id = code
# โฟลเดอร์ใบชั้นบนทุกโฟลเดอร์ของข่าวนี้ · กล่อง 2 เป็น AI ชื่อเพี้ยนได้ จึงไม่ใช้เลขข่าวแทนแบบเงียบ ๆ (CC N1 9 ธ.ค. 2569)
tops = {rel[p].split("/")[0] for p in inputs if "/" in rel[p]} | data_folders
tops = {t for t in tops if re.fullmatch(rf".+-{re.escape(src_id)}-.*", t)}
if len(tops) > 1:
    write(OUT, {"error": f"ขาเข้าต้องเป็นใบเดียว (เจอโฟลเดอร์ใบ {sorted(tops)}) · ข่าวเดียวกันคนละใบต้องเป็นคนละงาน", "retry": False})
    sys.exit(0)
if tops:
    top = tops.pop()
    m = re.fullmatch(rf".+-{re.escape(src_id)}-(\d{{1,2}})(?:-(\d{{2}}))?", top)
    if not m:
        write(OUT, {"error": f"ชื่อโฟลเดอร์ใบ {top!r} ไม่ตรงแบบ <ชื่อไฟล์ข่าว>-<เลขเรื่อง>-<รหัสมุม 2 หลัก> จึงตั้งรหัสใบไม่ได้ "
                             "(ถ้าใช้เลขข่าวแทน ใบของข่าวเดียวกันจะชื่อซ้ำกันไปจนถึงเว็บ) · แก้ชื่อโฟลเดอร์ที่ บก.ตั้งประเด็น เฝ้า 2", "retry": False})
        sys.exit(0)
    code = f"{src_id}{int(m.group(1)):02d}{m.group(2) or '00'}"
ID_FILE = re.compile(rf"(.+)-{re.escape(src_id)}(\.(?:md|json))")


def out_name(name: str) -> str:
    """ชื่อไฟล์ตอนส่งออก: ไฟล์ที่ท้ายชื่อเป็นเลขข่าว (ryt9-<เลข>.md ใบงาน-<เลข>.md _คัดข่าว-<เลข>.json ...) เปลี่ยนเป็นรหัสใบ"""
    if code == src_id:
        return name
    head, _, last = name.rpartition("/")
    m = ID_FILE.fullmatch(last)
    if m:
        last = f"{m.group(1)}-{code}{m.group(2)}"
    return f"{head}/{last}" if head else last

# --- ราคา (8 ธ.ค. 2569 คุณBig "อนุมัติ เริ่มเลย"): ข่าว 12861355 (1.8) ใบงานสั่งหาราคา BTC หุ้น และทอง แต่ผลเจาะเขียนว่า
# "ยังไม่ได้ตรวจเทียบกับข้อมูลตลาด" เพราะหน้าราคาต้องรัน JavaScript (ตัวดึงหน้าเว็บดึงไม่ได้) และช่อง ต้นฉบับ 5 หน้าเต็มไปกับเอกสาร
# AI จึงแค่บอกในช่อง ราคา ว่าข่าวหลักพูดถึงตราสารไหน เวลาไหน แล้วสคริปต์นี้ดึงราคาจริงจากช่องข้อมูลของ Yahoo Finance เอง (ไม่เปิดหน้าเว็บ)
# สคริปต์ไม่ตัดสินว่าข่าวถูกหรือผิด: ตัวเลขในข่าวอ้างคนละเวลากันได้ (ข่าวนี้ BTC "ลด 14%" ตรงกับจุดต่ำสุดของวัน ไม่ใช่เวลา 22.45 น.)
# เขียนแค่ตารางข้อเท็จจริงให้ 2.1 นักตรวจตัวเลขอ่าน · ดึงไม่ได้ = จดไว้ในผลเจาะ งานเดินต่อ (ส่วนราคาไม่ทำให้งานตก)
PRICE_MAX = 10
PRICE_BUDGET = 25  # วินาทีที่รอราคา · เริ่มดึงก่อนหน้าเว็บ จึงไม่เพิ่มเวลารวมของขั้น after (ANVIL ให้ 120 วินาที)
PRICE_SYM = re.compile(r"[A-Za-z0-9^=.\-]{1,20}")
# ข่าวหลักมีตัวเลขราคาตลาดไหม (ดูหยาบ ๆ): ใช้เตือน AI ในขั้น before และให้ตอบใหม่หนึ่งครั้งถ้าช่อง ราคา ว่าง
PRICE_HINT = re.compile(
    r"ดอลลาร์\s*(?:ต่อ|/)\s*(?:ออนซ์|บาร์เรล)|บาท\s*(?:ต่อ|/)\s*ดอลลาร์"
    r"|(?:บิตคอยน์|Bitcoin|BTC|อีเธอร์|Ethereum)[^\n]{0,80}?\d[\d,.]*\s*(?:%|ดอลลาร์)"
    r"|(?:WTI|เบรนท์|Brent)[^\n]{0,60}?\d[\d,.]*\s*(?:%|ดอลลาร์)"
    r"|ปิด(?:ตลาด)?ที่(?:ระดับ)?\s*[\d,]+(?:\.\d+)?\s*(?:จุด|บาท|ดอลลาร์)"  # ไม่จับ "ดัชนี…อยู่ที่" (CPI PMI ความเชื่อมั่น ไม่ใช่ราคาตลาด · CC ข้อ 3)
    r"|หุ้น[^\n]{0,40}?(?:ร่วง|ลดลง|ดิ่ง|พุ่ง|เพิ่มขึ้น|บวก|ลบ|ลง|ขึ้น)\s*[\d.]+\s*%", re.I)


def raw_text() -> str:
    return (job / raw).read_text(encoding="utf-8-sig", errors="replace") if raw else ""


def price_when(v):
    """ช่อง เวลา → (เวลาที่มีเขตเวลา, None) หรือ (None, วันที่) เมื่อข่าวไม่บอกเวลา · รูปผิด = ValueError"""
    v = " ".join(str(v or "").split())
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        d = datetime.date.fromisoformat(v)
        at = None
    else:
        at = datetime.datetime.fromisoformat(v.replace("Z", "+00:00"))
        if at.tzinfo is None:
            raise ValueError("เวลาไม่มีเขตเวลา")
        d = None
    if not 2000 <= (at or d).year <= 2100:
        raise ValueError("ปีต้องเป็น ค.ศ.")
    return at, d


if stage == "before":
    seen, attach = set(), []
    for p in sorted(inputs, key=depth):
        if p.endswith((".md", ".json", ".txt")) and sha[p] not in seen:
            seen.add(sha[p]); attach.append(p)
    print(f"ข่าว {code} · ขาเข้า {len(inputs)} ไฟล์ · แนบให้ AI {len(attach)} ไฟล์ที่ไม่ซ้ำ"
          + (" · ไม่มีทั้งข้อมูลดิบและใบงาน (จะพักงาน)" if missing else ""))
    before = {"attach": attach}
    if missing:
        before["prompt"] = "ขาเข้าไม่มีทั้งข้อมูลดิบ (ryt9 หรือเว็บคู่แข่ง) และใบงาน กติกาของกล่องจะพักงานข่าวนี้เอง ให้ตอบแบบฟอร์มสั้น ๆ ไม่ต้องค้นเว็บ"
    elif raw and PRICE_HINT.search(raw_text()):
        before["prompt"] = ("ข่าวหลัก (ข้อมูลดิบ) มีตัวเลขราคาตลาด ให้ใส่ตราสารที่ข่าวหลักให้ราคาหรือเปอร์เซ็นต์ไว้ทุกตัวในช่อง ราคา "
                            "(AGENTS.md หัวข้อ \"ราคาตลาด\") กติกาของกล่องจะดึงราคาจริงมาเอง ไม่ต้องหาหน้าเว็บราคา")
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
s = lambda x: " ".join(str(x or "").split())
sheet_text = (job / sheet).read_text(encoding="utf-8-sig") if sheet else ""


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", sheet_text, re.M)
    return m.group(1).strip() if m else "ไม่ระบุในใบงาน"


def section(title: str) -> str:
    m = re.search(rf"^## {re.escape(title)}\s*\n+(.+?)(?=\n## |\Z)", sheet_text, re.M | re.S)
    return " ".join(m.group(1).split()) if m else "ไม่ระบุในใบงาน"


body = (r.get("ผลเจาะ") or "").strip()
body = re.sub(r"\A#(?!#)[^\n]*\n+", "", body)  # a title line of its own: the rules write the title
subcat = s(r.get("subcat"))
problems = []
if missing:
    port = PARK
elif port == PARK:
    if len(s(r.get("เหตุผลที่พักงาน"))) < 20:
        problems.append("พักงาน ต้องบอกเหตุผลและสิ่งที่ขาดในช่อง เหตุผลที่พักงาน")
else:
    if subcat not in SUBCATS:
        problems.append(f"subcat ต้องเป็นค่าหนึ่งใน {', '.join(SUBCATS)} (ได้ {subcat or 'ว่าง'})")
    if len(body) < 600:
        problems.append(f"ผลเจาะสั้นเกินไป ({len(body)} ตัวอักษร) ต้องมีคำตอบ รายละเอียด ทะเบียนแหล่ง และช่องว่างครบตามที่ค้นได้")
    for h in ("## คำตอบสั้น", "## ทะเบียนแหล่ง", "## จุดขัดแย้งและช่องว่าง"):
        if h not in body:
            problems.append(f"ผลเจาะขาดหัวข้อ {h}")
    if not re.search(r"https?://", body):
        problems.append("ผลเจาะไม่มี URL ของแหล่งเลย ใส่ลิงก์ของทุกแหล่งในทะเบียนแหล่ง")
    if s(r.get("เหตุผลที่พักงาน")):
        problems.append("ไม่ได้พักงาน แต่ช่อง เหตุผลที่พักงาน มีข้อความ ให้ใส่ \"\" หรือเลือก port พักงาน")
# --- ต้นฉบับ (2 ธ.ค. 2569 คุณBig "เอาทาง ข"): ทุกหน้าเว็บที่ผลเจาะอ้าง AI ใส่ในช่อง ต้นฉบับ แล้วสคริปต์นี้ดึงหน้านั้นมา
# เขียนไฟล์ ต้นฉบับ/ เองตรงตัว ไม่ผ่าน AI (AI พิมพ์เนื้อเอกสารเองไม่ได้ จึงไม่ตรง 1:1) ส่วนนี้ตรวจว่าช่องครบก่อนดึง
SRC_MAX = 5
srcs = [x for x in (r.get("ต้นฉบับ") or []) if isinstance(x, dict)] if port == PASS and not missing else []
src_skip = []  # ลิงก์ที่รอบสุดท้ายไม่ได้ดึง: (ลิงก์, เหตุ)
if port == PASS and not missing:
    own = {plain(u) for u in good}  # ลิงก์ที่อยู่ในไฟล์ขาเข้าแล้ว (เช่น ข่าว ryt9) มีต้นฉบับในงานอยู่แล้ว
    web_in_body = []
    for u in LINK.findall(body):
        u = u.rstrip(".,;:")
        if plain(u) not in own and plain(u) not in {plain(v) for v in web_in_body}:
            web_in_body.append(u)
    listed = []
    for k, x in enumerate(srcs, 1):
        u = s(x.get("url"))
        if not re.fullmatch(r"https?://\S+", u):
            problems.append(f"ต้นฉบับข้อ {k}: url ต้องเป็นลิงก์เต็มที่ขึ้นต้นด้วย http หรือ https")
        elif plain(u) in {plain(v) for v in listed}:
            problems.append(f"ต้นฉบับข้อ {k}: ลิงก์ซ้ำกับข้อก่อนหน้า ({u[:200]})")
        else:
            listed.append(u)
        for f in ("แหล่ง", "ชื่อเอกสาร"):
            if not s(x.get(f)):
                problems.append(f"ต้นฉบับข้อ {k}: ช่อง {f} ว่าง")
    last = int(info.get("attempt") or 1) >= 3  # รอบสุดท้าย (CC N1): ไม่ให้งานตกเพราะลิงก์เกินหรือขาด ส่งต่อพร้อมบันทึกแทน
    if last:
        src_skip += [(u, f"ไม่ได้ดึง (เกิน {SRC_MAX} หน้า)") for u in listed[SRC_MAX:]]
        srcs = [x for x in srcs if s(x.get("url")) in listed[:SRC_MAX]]
        src_skip += [(u, "ไม่ได้ดึง (ไม่อยู่ในช่อง ต้นฉบับ)") for u in web_in_body if plain(u) not in {plain(v) for v in listed}]
    elif len(web_in_body) > SRC_MAX:
        problems.append(f"ผลเจาะอ้างหน้าเว็บ {len(web_in_body)} หน้า เกิน {SRC_MAX} หน้า · ใช้เฉพาะเอกสารต้นตอที่ใช้จริงไม่เกิน {SRC_MAX} หน้า "
                        "แล้วเอาลิงก์และข้อมูลจากหน้าที่ตัดออกจากผลเจาะ")
    elif len(srcs) > SRC_MAX:
        problems.append(f"ช่อง ต้นฉบับ มี {len(srcs)} ข้อ เกิน {SRC_MAX} ข้อ")
    not_listed = [u for u in web_in_body if plain(u) not in {plain(v) for v in listed}]
    if not_listed and len(web_in_body) <= SRC_MAX and not last:
        problems.append("ทุกลิงก์เว็บที่ผลเจาะอ้างต้องอยู่ในช่อง ต้นฉบับ ด้วย (สคริปต์จะดึงหน้านั้นมาเก็บตรงตัว) ยังขาด: "
                        + " | ".join(u[:200] for u in not_listed[:5]))
# --- ราคา: ตรวจช่อง ราคา ก่อนดึง · รอบสุดท้าย (รอบ 3) ข้อที่ผิดรูปถูกข้ามพร้อมบันทึก งานไม่ตกเพราะช่องนี้
ATTEMPT = int(info.get("attempt") or 1)
prices, price_skip = [], []  # price_skip: (รหัส, เหตุ) ข้อที่ไม่ได้ดึง
if port == PASS and not missing:
    asked = [x for x in (r.get("ราคา") if isinstance(r.get("ราคา"), list) else []) if isinstance(x, dict)]
    if len(asked) > PRICE_MAX:
        if ATTEMPT >= 3:
            price_skip += [(s(x.get("รหัส")) or "ไม่ระบุรหัส", f"ไม่ได้ดึง (เกิน {PRICE_MAX} ข้อ)") for x in asked[PRICE_MAX:]]
        else:
            problems.append(f"ช่อง ราคา มี {len(asked)} ข้อ เกิน {PRICE_MAX} ข้อ เลือกตราสารที่สำคัญต่อข่าวหลักที่สุด")
    for k, x in enumerate(asked[:PRICE_MAX], 1):
        sym, why = s(x.get("รหัส")), ""
        if not PRICE_SYM.fullmatch(sym):
            why = f"รหัส ต้องเป็นรหัสตราสารตามตลาดการเงิน เช่น BTC-USD GC=F COIN PTT.BK (ได้ {sym[:40] or 'ว่าง'})"
        else:
            try:
                price_when(x.get("เวลา"))
            except (ValueError, TypeError):
                why = ("เวลา ต้องเป็น ค.ศ. แบบ 2026-12-03T22:45:00+07:00 (มีเขตเวลา) หรือ 2026-12-03 เมื่อข่าวไม่บอกเวลา "
                       f"(ได้ {s(x.get('เวลา'))[:40] or 'ว่าง'})")
        if not why:
            prices.append(x)
        elif ATTEMPT >= 3:
            price_skip.append((sym[:40] or f"ข้อ {k}", "ไม่ได้ดึง (" + why + ")"))
        else:
            problems.append(f"ราคาข้อ {k}: {why}")
    if not asked and ATTEMPT <= 1:
        hint = PRICE_HINT.search(raw_text())
        if hint:
            problems.append("ข่าวหลักมีตัวเลขราคาตลาด (เช่น \"" + s(hint.group(0))[:80] + "\") แต่ช่อง ราคา ว่าง "
                            "ให้ใส่ตราสารที่ข่าวหลักให้ราคาหรือเปอร์เซ็นต์ไว้ทุกตัว (ไม่เกิน "
                            f"{PRICE_MAX} ข้อ) กติกาของกล่องจะดึงราคาจริงเอง · ถ้าตัวเลขนั้นไม่ใช่ราคาของสินทรัพย์ที่ซื้อขายในตลาด ให้ตอบ [] เหมือนเดิมได้")
# --- ติดตามต่อ (8 ธ.ค. 2569 คุณBig): ใบงานบอก "ติดตามต่อ: ต้อง" แต่ผลเจาะไม่มีหัวข้อ ขอแก้รอบแรกเท่านั้น งานไม่ตกเพราะข้อนี้
FOLLOW = field("ติดตามต่อ")
if port == PASS and not missing and ATTEMPT <= 1 and FOLLOW.lstrip('*"“ ').startswith("ต้อง") and "## สิ่งที่ต้องติดตามต่อ" not in body:
    problems.append("ใบงานระบุ ติดตามต่อ: ต้อง แต่ผลเจาะไม่มีหัวข้อ ## สิ่งที่ต้องติดตามต่อ ให้ค้นชุดติดตามต่อแล้วเขียนหัวข้อนี้ "
                    "ถ้าค้นแล้วไม่พบข้อที่มีวันที่หรือที่มา ให้เขียนใต้หัวข้อว่า ไม่พบข้อมูลติดตามต่อที่มีวันที่หรือที่มา "
                    "· หน้าเว็บที่อ้างทั้งผลเจาะรวมกันต้องไม่เกิน 5 หน้า ถ้าเต็มแล้ว ให้ใช้ข้อมูลจากข่าวหลักหรือหน้าที่อ้างอยู่แล้ว หรือเขียนว่าไม่พบ")
if problems:
    write("_form_result.json", {"error": " · ".join(problems[:12]), "retry": True})
    sys.exit(0)

mine = f"ผลเจาะ-{code}.md" if port == PASS else f"พักงาน-{code}.md"
files = []
for p in inputs:
    name = rel[p]
    name = out_name(name)
    if name == mine:  # an older file with the name this box writes keeps its bytes under another name
        name = f"แนบจากงานก่อน/{Path(mine).stem}-ฉบับก่อนหน้า.md"
    files.append({"name": f"{code}/{name}", "from": p})
sub_sheet = field("subcat")
if subcat not in SUBCATS:  # a park (not checked above) with a wrong subcat: the sheet's value
    subcat = ""
head = [f"- รหัสข่าว: {code}", *([f"- เลขข่าวต้นทาง: {src_id}"] if code != src_id else []), f"- category: {CAT}" + (f" (ใบงานระบุ {field('category')})" if field("category") not in (CAT, "ไม่ระบุในใบงาน") else ""),
        f"- subcat: {subcat or sub_sheet}" + (f" (ใบงานระบุ {sub_sheet})" if subcat and subcat != sub_sheet else ""),
        f"- วันที่ข่าว: {field('วันที่ข่าว')}", f"- แหล่งหลัก: {field('แหล่งหลัก')}", f"- tags: {field('tags')}",
        f"- คำถามผู้อ่าน: {section('คำถามหลัก')}", *([f"- ติดตามต่อ: {FOLLOW}"] if FOLLOW not in ("ไม่ระบุในใบงาน", "", '""') else []), f"- วันที่เจาะ: {datetime.date.today().isoformat()}", ""]
links = ["## ไฟล์ที่ส่งต่อ", "",
         *([f"- ข้อมูลดิบฉบับเต็ม: [{out_name(rel[raw])}]({out_name(rel[raw])})"] if raw else ["- ข้อมูลดิบ: ไม่มีในขาเข้า"]),
         *([f"- ใบงาน: [{out_name(rel[sheet])}]({out_name(rel[sheet])})"] if sheet else ["- ใบงาน: ไม่มีในขาเข้า"]),
         *(["- ข้อเสนอและเอกสารต้นฉบับ: [ข้อเสนอเดิม/](ข้อเสนอเดิม/)"] if any(rel[p].startswith("ข้อเสนอเดิม/") for p in inputs) else []),
         *(["- ไฟล์จากงานก่อน: [แนบจากงานก่อน/](แนบจากงานก่อน/)"] if any(f["name"].startswith(f"{code}/แนบจากงานก่อน/") for f in files) else []), ""]
# --- ต้นฉบับ: ดึงทุกหน้าในช่อง ต้นฉบับ แล้วเขียน <เลขข่าว>/ต้นฉบับ/ต้นฉบับ-<ลำดับ>-<เว็บ>.md เอง (ไม่ผ่าน AI)
# ตัวดึงคือ fetch_text.py ของ off 1 (ฝังไว้ข้างล่าง เพราะกล่องโหมดซิ่งไม่วางสคริปต์ของกล่องให้) · ANVIL ให้ขั้น after 120 วินาที
# จึงดึงพร้อมกันทุกหน้าและตัดที่ FETCH_BUDGET วินาที หน้าที่ดึงไม่ได้ = บอกในผลเจาะว่ายังไม่มีต้นฉบับ (ไม่ให้ AI พิมพ์แทน)
# ดึงไม่ได้เลยสักหน้าในรอบแรก = ให้ AI ตอบใหม่หนึ่งครั้งพร้อมบอกว่าหน้าไหนดึงไม่ได้ (รอบ 2–3 ส่งต่อพร้อมบันทึก)
# หน้า HTML ที่เป็นสารบัญ (เช่น ปฏิทินประชุม FOMC) มีลิงก์ PDF: สคริปต์เปิด PDF ฉบับล่าสุดตามวันที่ในชื่อไฟล์ (ภายใน SUB_DAYS วัน
# ถ้าไม่มีเอาฉบับล่าสุด) ไม่เกิน SUB_MAX ไฟล์ต่อหน้า แล้วเก็บเนื้อเป็นไฟล์ต้นฉบับแยก (2 ธ.ค. 2569 คุณBig "เอาทาง ก")
import base64
import html.parser
import os
import tempfile
import threading
import time
import types
import urllib.parse
import zlib

FETCH_BUDGET = 75
SUB_MAX = 3  # PDF ที่เปิดดึงเนื้อต่อจากหน้าสารบัญหนึ่งหน้า
SUB_DAYS = 31  # "เดือนที่ผ่านมา": วันที่ในชื่อไฟล์ไม่เก่ากว่านี้
SUB_TOTAL = 300_000  # ไบต์ (UTF-8) รวมของเนื้อ PDF ที่เปิดต่อทั้งงาน (กันไฟล์ส่งต่อใหญ่เกินงบแนบ 600 KB ของกล่องถัดไป) เกินแล้วไม่เก็บ ไม่ตัดครึ่ง
SUB_STOP = 10  # วินาทีท้ายงบที่ไม่เริ่มเปิด PDF ใหม่แล้ว
# PDF ยาว (4 ธ.ค. 2569 คุณBig "ทำ 1-4 เลย"): ข่าว 12861426 (1.7) อ้างรายงานประจำปี NVIDIA #page=150 แต่ได้ทั้ง 175 หน้า (648 KB)
# PDF ที่ข้อความยาวเกิน PDF_BIG เก็บเฉพาะหน้าที่ใช้: 1) #page=N ในลิงก์ = หน้า N ±PAGE_PAD 2) ไม่มี #page รอบแรก = ให้ AI ตอบใหม่ใส่ #page
# 3) ยังไม่มี = หาหน้าที่มีคำ/ตัวเลขจากบรรทัดในผลเจาะที่อ้างลิงก์นั้น 4) หาไม่เจอ = ทั้งไฟล์ พร้อมบอกในหัวไฟล์ · PDF สั้นเก็บทั้งไฟล์เหมือนเดิม
PDF_BIG = 100_000  # ไบต์ (UTF-8) ของข้อความ PDF ทั้งไฟล์
PAGE_PAD = 1  # หน้าก่อนและหลังหน้าที่ใช้ (เนื้อความต่อข้ามหน้า)
FIND_TOP = 3  # หน้าที่คะแนนคำตรงสูงสุดที่เก็บในขั้น 3
FIND_COMMON = 0.2  # คำที่พบเกินสัดส่วนนี้ของจำนวนหน้า (เช่น ชื่อบริษัท ปี) ไม่ใช้ชี้หน้า
# หน้าเว็บยาว (4 ธ.ค. 2569 คุณBig "ทำ HTML ก่อน"): Wikipedia 139 KB, SEC 10-K 222 KB ยังเก็บทั้งหน้า
# เนื้อหาหลักที่ยาวเกิน HTML_BIG เก็บเฉพาะย่อหน้าที่มีคำ/ตัวเลขจากผลเจาะ (วิธีเดียวกับขั้น 3 ของ PDF) หาไม่เจอ = ทั้งหน้า พร้อมบอกในหัวไฟล์
HTML_BIG = 100_000  # ไบต์ (UTF-8) ของเนื้อหาหลัก
HTML_TOP = 6  # ย่อหน้าคะแนนสูงสุดที่เก็บ
HTML_PAD = 1  # ย่อหน้าก่อนและหลัง
HTML_KEEP = 60_000  # ไบต์รวมของย่อหน้าที่เก็บ (เต็มแล้วไม่เพิ่ม ย่อหน้าแรกเก็บเสมอ)
DATE_IN_NAME = re.compile(r"(?<!\d)(20\d\d)[-_]?(0[1-9]|1[0-2])[-_]?(0[1-9]|[12]\d|3[01])(?!\d)")
MAIN_MIN = 200  # เนื้อหาหลักสั้นกว่านี้ = สงสัยว่าเลือกผิดกรอบ เก็บทั้งหน้าแทน
# เนื้อหาหลักของหน้า HTML (2 ธ.ค. 2569 คุณBig "เอาแต่เนื้อข่าว ไม่เอาปุ่มกดข้างนอก" + "ส่วนด้านข้างด้วย" + "ทำทาง ก"):
# 1) กรอบ <article> 2) กรอบ <main>/role=main 3) หน้าไม่มีกรอบ (เช่น ryt9) = กล่องที่มีย่อหน้า <p> มากที่สุด
# ในกรอบที่ได้ ทิ้งส่วนย่อยที่เป็นเมนู ส่วนด้านข้าง ปุ่มแชร์ โฆษณา แท็ก ข่าวอื่น หาไม่ได้ = เก็บทั้งหน้าเหมือนเดิม ข้อความที่เหลือตรงตัวจากหน้าเว็บ
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
SIDE_TAGS = {"nav", "aside", "footer", "form", "button", "script", "style", "noscript", "template", "svg", "iframe"}
SIDE_ROLES = {"navigation", "complementary", "search", "banner", "contentinfo"}
SIDE_WORDS = re.compile(r"(?:^|[\s_-])(breadcrumbs?|share\w*|social\w*|sidebar|side-?nav|related\w*|toolbar|ads?|advert\w*|slot|"
                        r"tags?(?!-\d)|tag-?list|newsletter|subscribe\w*|recommend\w*|popular|latest|comments?|cookies?|consent\w*)(?:$|[\s_-])", re.I)
BLOCK_SHARE = 0.5  # กล่องที่เลือกต้องมีข้อความย่อหน้าอย่างน้อยครึ่งหนึ่งของทั้งหน้า ไม่งั้นเนื้ออาจกระจายหลายกล่อง เก็บทั้งหน้าแทน


class MainPart(html.parser.HTMLParser):
    """เก็บ HTML ของกรอบแรกที่ pick(tag, attrs) เลือก โดยทิ้งส่วนย่อยที่ไม่ใช่เนื้อ
    แท็กปิดที่ไม่มีแท็กเปิดคู่กัน (เช่น </p> เกินใน infoquest) ไม่นับ ไม่งั้นกรอบจบก่อนเนื้อข่าวหมด"""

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
    if not text:  # หาไม่เจอทั้ง 3 แบบ (เช่น infoquest: <article> เป็นแค่การ์ดข่าวล่าสุด เนื้อข่าวไม่อยู่ใน <p>) = ทั้งหน้า แต่ตัดเมนู ส่วนด้านข้าง และรายการลิงก์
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
FT_B64 = "eNrVPWuPE1eW3yPxH24qg6gKbveDJDPjiUGEkA0KAQRkopHbY1Xb5XZN21VOVRmaNC0FgoZkMquVdmFYyGxmAWWZJWKVd5qv+0ta80v2nHPfVbfcDfuQNkTu8q37OPfcc8/7Xnuet7tza3fnx92dm7s7X+3u3N19+unuzre7Tz/a3Xm0+xQK7+3u3MESrHCNHh7uPoWHL6nmI3r+HL9CBWz1ObW6u7tznSo82d25gdWw4f3dndvYHLu6TW+h2qc0xDfwyfzdpzew1tNPdnf+TJ/Q6C47fio48AKB+dSEscWmV4pRmjAa9gZ1/BO1ekIj3MevO08Wh1HRH/WKaLNoTq+w1987f/ooe51G+gvN4o8SfhjsgZpss9gsjuKwekD29sV3T7M2e6Ypw6Rw0oQ2jkWzBfb0J6jL3g2zjUF6GSaz8wdjDjcQM/j1Ls6fI3znAfPYVeYFDIHlywWAWxOCuf8gR3yg1w1B/l6sJFQzmyBUT6jmY16Z+efefGvx5GY/Gi++n2aDxRMXfo1DXpewGYjZ3fmCOr6PD0//yAZpvzeOk40ckLUD0H9HE3iEi/mfPzHoF7GIE39Cy+qklDs0BQD4a2sovzzW2Xd60GHABFFCdZzKNUG7FlZuUUNe+Ij6uy7xx4n7GwEhLgJC/D21eSLp6i6Bzan1LkH4I43kGKMK55mzF3tIQETL1qsWx+pdAuSWmDmOd4tKHtHkYYWuEyJgirfKWCUS+4aen9ADzOXfacHVatXjGEbCGSB5aSSyLCqyOLoUDdpMMAOxRUzofhRbmXdnVsMeoeaDAy/AdPHFdVrOBzQXE19/FvuItrqkwpuIvq/ElBAkmjcOetMA4D7Sw6t8RR7S/3eoyS12mMN8lxaOpl0hb9dEqMNaHtQ68AJ7LpazsDAJN6Iyz7Em3pwMjrLOwsI0XI+IRTGLG4t1x4U92oX+ZtlYMLKO/lJqcpvDRfXzdJb1I+Y1m00PvsL2nE2ipFAF09naOM5H0UCUQK95EWZQgWb5HS3fj5JjS9a9F4q9LnYUJQPdzedyT5mMa1/dhEUR9kdiohbjukbN7x3tHnhBILDN6mWZxqRBAZ/TSn4tGeVfTalEvf+Am8OvCAPkOh8Tx/7UFgQVigSwWyXmyYlbz8SgPOz0MTyQsBEDiGWn+ULH16C3z2hRPjHk6ZOKSCqLLx/5Lv9e6tBsRzza7lSCxHEc4GagJeK74HtC4m3JAnE/iZqM7ysp+h8R63okdtZcUA2OLpHsZmO2VBNLZu6FuyRGP9WcEp9vEpeX2xfH4luGi5zH9EwiS7/TrOEuknOJcmuH5IqCsdJ6ESwca/2qtCU+xr6RxsQiWEslltHQDwLcCWLDtN27xSBFWwH7SCogd1lFcRFt4cW/UtEN4mJcBl1jXApLvvNMW1zsE74q1pbQ+/WmFHK3mOBOi5y5mNoo0yiC3YFF3ynhpgUV9vgd0SnOGgXUx3IdxL50ipU6tQrZmyYXjdkqJ8OFN2sKBsSWG2ylwY6wv330b8ykSmML2EQelDZHhRkLUCWbMRRJ5rXbbeaG4wwqP6+bEBylEhI10MxjNDxfX95uR0xQdobajXOTcklKZNIi3iW6uU/o4ez3Ca2L0kpo29mMyVaPJRshhcEkXViR24y/9Njffv+PVEDfv/NM3AmOdN+12Kae8YPWsHCYL2mRzZJbUr15ZMD/EXXIy29Kca+YoaJ3wV1g/R2Cw3eMjC34XrwmqfEvTNkS5W1bnshXhrFTndQNalLBhpgjKq0Bmy/rKvioNWKAtDzmmp+Sgx9JQ4tP4AERmFROFhlnAG1WQ3KPFQ8GkH/PFA3WaQd10vwTIvNbigHR2/v06qlBS+aOUhuvxAXlSL5lpTjJQU7TQJAW/X9SMpZYoNb/H0tY9cBBnWZhQmAwYAM7uJsfS1H3kOp+4jDA3j3+5kluBD5U/IetpYMrvf4ozPK2ueMqFD6Ms7xowWqOQ/yL5peWs3sNfvL8+bPnTWZoko7b5jjwgud5B16IJ9MUsDsIi6iIJ5EqGBWTcXMKUEeZKuN/xvGaKhmn6+txsq6+p7l6nIbFyKya6b7z0ayIx/rrbG2apf0o143zK/q5iCbTYTzWzUHOQ8fNKMvSrFxIEJcLs+iDWZQXaIRdeOfUOVh038v7WTwtvAbz8uLKOMKHJLyEf0ZROIgyfBqmaQFPoEe8cf7k8Xeo3RRfDGKquUa1CvocLdPnCn0eoc9X6PNV/BzHVDNcg5Gou7PvXzh5HjrcQgWSMe89wPPC8XWwRrwW895NP4zH43Dx1eYS89+Pk0F6OWdnLrLlpebSrxgUvPbKr9jma68E7Ph0Oo7ej9beiYvFV4/8vHnkNea/g2pjg41jsLb+LupvpAE7McrSSbS4vPIa9HghHIZZLKp7DQHB8X4/mtLoaLAt4vo3Qug97odFnCaLm1hyeLNcOhn/6oP2UvOXjZcXX6anX5R6XDgdJusz0ICx6yhpFCNerfG7kB5+3viQlxAo2wdeOHf6+KkziJoSUvqwmou/aAJOEJcaXBjYg2YvcbHBNQ3hXxP8zqVmoxvhc+nE4wzlPilln9g2eEk7sxyALT6kcmcp64rLnD9o1cgWy2vjvLmeXkI1EUD4B9zJ+BrG+ecauJTsukOqgSkq1IQ+MoZ+JH1Zn9EkHnK7Sun2D4VNt8dgJjq/kSIVJM+bZ0/0Tp86gxsii5r9dDKF7eln3mrTnw6GVzfH+eaxq/380lWwsDePBf6xVufYS92rPwtg4aAB+jHfOHvRscRJdDkfRPnGQkZ7cHEZ6T+cFekE2NOA8VKWDuH/YdyPwzEUjaMwj/LApgk3CQNwDUEt+K8PnDZnF6Gqb3C7Ju6ec/TIfR1AyZ5HlhhqUG7vJnHrOsXjuqGMPgXmy/wiY7bX6b6tYZmtP5Ot7yK9SEXtWVSPZ3CmMpIJfNaDaMh6vTiJi17Pz6PxUKID/8tn0yjzg6aqEBjvoC4is8hhiTvd0ot8I55C+VKpeAArh2baEhS85HTsuXQ5oRkpB+UDUkU+KfWdIftEUHjfeqH26KbFOrSLv5cWrGPpG2zPdWswqdjfkr4Uq24ZQ+M4LyS8LzGX/3pPuA1NVsH8peRtSjcSFhpLx9zCfMj9duxMmkTaS8Nm4wqAyYYJYNWd/vl8p3qNsWYGNTr7cXI02CiLhl0HeAAdzsKk5WgSF0THDZabpOwrGuksLHc7S10WDw26icZ5ZJB00ASOAsqmnwdm5/1xmkc9aFDZKdQKpHF4JZ0VDdYDyFTnzWk6NXcOsi1473nN36Vx4vMB9WuAK0kL0RULQeOlGsCBZ0nhi2jI6222bAzP6mheUK3BGRwGy09y4R7Swz3al9wutIIRlr+kvKzXJeE9sh0cH1Ucx5qEBYXUg1fW5nnFPTgvCmxu2T2Q/ZomkIiHOOwEqUTfMtmnjWTF8KZsmGZsyuJElMGyTdmLbc5hu3arPVY8Gltr3nI2BpEKKjTK3/zl1QQ+UBYy+MD3Zb5Mu8BbTTx2mLc/zPCbRcwjIK1x1CO7qwjXxaaBpwYLiyKzdg/ABy9wsqhalwDUDP8wUGWlUbstdeJSO0Qg7A/sVe2VUhX8D4o7y13AwMVsFjlG5jKlfuisPO7lESgyxt7HLWZzh5UuO9o2em+VdpfpFiqRliHjn5LX/SnXJAUDr06PRtGMJXDMkJiIYEidTrfB3gqBXTUMALulZllUzLLEtX6+l46RcmZjL3CtI4klOdiSiUhox9kkstzA1TfZT65OFTkGziUCu0kvApeL9ldcFBbntEdwdLEeVemn/LwVaerwT2mvKDPcpYpz1gRVnnIBBy1v1qGPwLUJ0kbF0Nuya283mRe4l6sYkFE5ci8XxyzJBCdqQ45ZRJzapqV+ULii0TuI+4XPd35zPYJe8QWIGtilnhc08wJM6TJ5wkjSTGjmUZj1Rz62Clo1dC6ENhGxEOoVhgSEZ7EjBx8yZqa6dRMzqDBq5wC35PxX8mFVB9QBmCCYEIUfBA3dFvhON6jpV+kebh6pgXOgXHPMBRfbKm3T0mao37UlPcNmgjab2w/Tc4zj5FMVPq87d3X0HOz3ubgmlwscwRUiG4RFKEgMH0s0Nm+76G1HDSv7oY4gLeIBgpNkKXopKZm1phh/awxbQueeq4b/cJgkvdzDHS8HgWcgaekhbOLHh0DfvlUyiMaAt1E6y/L2zwMBBRc2uql6gCF86JZ4xxBLfO/gbxYOThYODtjBt1sH32WnTlz0DJgwKWichgN/lo0Ns1wqqXeZn4WXG6yfJkWUFAvFlWnU4O4V4OJ/Tyz72wDNdKhmOe6FsSNc2UoZlckQWhMU4TMykEnfy1Kg6Akpb7wEtRbuPMxpowovX4ORR6vB3jh7MeDyye01qvqCrlH5Pe3x9l9ZOhI4PTmyKuoh3AeAZphhWmRXyrsthk1ge0ib8DUF2vNLxef5XyxuyCm2xV/giriAoJ22l1eWgCXlsOxObY0TA7xsoiPHDxr0LLrhguWEWL+LsH7I5LygodBL+vAmengsD3Dz7YsXz53EJxw6Kg2sV2nojYpi2t5Ch9Ug2vYq25O/oB2Oq/fK0nKDAbrx4zX4WPmlS3atwVQ2KvCdpD9xmnCQcM2T9IOwxd44fXJpabkexC0kXD9Cv0oSTqJeb7vFtlzAeidOnr946q1TJ45fPNn79cnzp976Te+t46dOn3zTI8OD9+kA+KW6pB2R3kFa0DcW6Qud9WPpaPpGPjyxUxjvaLNLW2w60oMhi3syv+zefIep3iEqKQXrwwh/Ddg5kXxkeWtldBurfUpjfSujwvd0ZFf60qX1axqcOnzuxJqZCtHnqQbSQaJ6VRkKwt9zTzp7ZMaHDtDoLLZazKosMLK6fxR2q04CUJ3Wr4zQXD+XXtzvWZWjGS4khX3dexUX6ymKA0RBz+LK1ZpAp1DZQYQGO4AKIPIa9He5a+/28g45jDa0L5DPQ3a1fDoo9WNsVDEyMn4cryH719KmOjkxifxKXtBWFdGt5jn466d5M0ouxVmacC52gWqdT1OML2XeidaqoBAvCNgiE++PrHj4BcdqRpugGxGVKVe7k7h49s8NnQxSu/amvSMokU8BhkIXVJH5fDIBqSb02IzzHkba/EB4vShO1wQ9ArR3AlTaEkITgr6M1TXwKgTiAGTDBL29MobXnGzgQFM/nw2H8Wbba67FyvYDNHIdZjgQJbbQymYJQq6ihU0o8O1V7gBEsKYL+QWUHgun6XNhGMakMi9M8BOkFH05Dp9CRHfMOAQS4cLbOp6gAlgthk4T1aQc3uo2SpTrLaQeIQA7vIwdHtwSCkoP+fw2FAFOy+364RTwGPVAok5BqKJvwxCxry7Z+jXgoMkRT9LrxTZbarks/pJJgmpQiYoB0IAkc2/tShHlpiYpuuA6Fo6YFwOABhRpHNT3ZsVw4Rc4wSyajsN+pI1Coi4cTPkHJBXagnKOjKySVZyE47FJGVXlJkUlY5JeimhaFQF99gJpDGVlIcQQtGQCsBkwLMQnvQG7UDIBAZCHb0na4ks0hqFmcywm3mktv9ptjtPLpJuTKy1Hjcv317zXXxyk/YKrOPCN+gkMZRcLKG1Wj43hXEwkJw+LgCNK+papORG+QG5tZx4lHURF2++sXl7oHsYQGe+KYnAEsK4NcEyiIuz89mj3sGzYWfUOdY8ZzQGcTuuVpSVk2CKQJ8jQVDU4XJPmepbOpv5yIMmEaCHO4wSwkfQjX9cANCDJCbajy11cQKS2Iq5FvzgeuiI4FQYWgfmn03RjNqXVbrD3khhbvEntqCyY27ODsIXyT/FB9DziKlmFzWEUDXyVHKqKLfMMEMGDKKbrSkPCvRPQNZqBoj2ViebwHJGvWbl+O2y1WM1Wh6uXuoel+3ecqG1Itsk4QWI1XM3YrQhqcBcHOeK6FpWT3Y4WYu5rP3OydaSB3AueoAX9Fb0SZIHe/pqop4NhD7GS+/ypGEncv2TKNiODX2Wd8yzcPxkuN2fO+Q8YiDD1KmUTSd0Wm35hJLsqDfeeVKtuSO1UaXIyuc89rJm2eluqUTqNKVAz1IZqTWBL+SW1d7FhejLNrFrliSxpwLYGJMjvCuAbaEUl7zT5U2+SDmYg6z2qIAlbJPSgHnMaHoF5yffAKYrT0aVo7Ms6J86fuggGyOlATZDnKN2WcaO7rhjPX6R7nGdJK1vBnQFOuVk67e2Rth9cWJSUS2kCbT715rnB8DyV+Kj0KOJTuxNIEvhPOKCAZkMFrHHH0IbJQMBH/hisYt5xk5oEJucQgRhbxFaFkorX6G46SRf3eRb2C87xg3pjcg870vIr2FnWtuWlSe2m3GBvnD0R2AaVSmDW0TwViDOOvaGjgge2d+xs0Zpl1nadGey1AtlW5Ji2oaAFc9hSoo5h8dWkn1cDTMSiyNQXQRPUtFw2fnUhSxJjPp2phXb3gdo3QlIzBPn+snTaG4LmSNp5bgqXCqycxLBGLV3N8V88J+kp1RVgjJNyLG6f+7Fk/5RW+JbMd7xhnFV7TO4uvs5fUxY+Z8BfyNzeWy7RYhKV3hQm2dT40NCdjfgFoV0S2Abq02IUZT0+ZxJ4aooNlgT77Qz4kXQDJ2B0LAc1YWNbe1ERDTpzpWWwIc81vzOcqy76Mp2stw18qJNbpR2udv6/SFl6X+QGqAV4JI/2uY/pVSP6fNH4KPOOSXLeJVIVXNnNTolp8y7l2M1ItaIdRNb84vmIHxzLpZBEVOXEyMlt2UvXfhehv1zUfwtee9zwiSwNr2wEQQ3eVZUGzDCtHI7+WgMakiqcRMjLMNzjU0WTk2GB7KCDVbuObmRXQ+yng3W7QHmdgVWVagywBlYQE34zyvtAdWFS4NRzD4Vo0C1R9AAqIQwGkrAdZuGmmVeNllB99+aoZzViEPxTM0M5y43oCo+mESRvxTwFWH1Zsb4d8VxyAYAUveB4Nfx7EI3pdQeqdvWWm88lqnvPpRCbu+gndVhpbzVZUbot2MAmna8mTmZcEaQIgUuXMkM+aR9VG1wDU/w8g1zhxvhzgAlQxbPJCgAKkuZNccbzGeGlFQnU1x7XAYP/nu9Crr1hUlGGjrHatTmkex3Z8L2rLGRX2RowHkpTrenJPGFvnVMQUSfhyjdyRNWhMNWjikZZZxTEMaWvaw9hVzK6FB1SYlyc9AgxQg0nnUzzN267crGmTVU7NjtOTD+LR9lwvCkGoK+Wk33QgSXE5RhlrMeuOtgQDwdx0Bxb3OgERsBeFhYW4OFlBp3aiXkoxcv96znbKUwoKFoVWGiCJNPd3GgOnGVYPZe7XkNjYN9KRZszgmTIyhApnSPTh9TsFOSHUmk3KmjivW7HMszLI8xURXFpwZwFtrUg7bCASoaTYhgng144HtPGbLAJbBaJ68tpNkApjGUyI8RyhlOFqju8Y/tTSEBnURNHigtQgiltTwAD5SAqwmnkX+aSllLgqONApPMJYHlAynlecK4LhetQriOFeDaw5lDhYUYHCOecLcRAPJNqFYz8T1SEuaCfSv8Gro8X8GslbsgDqXfklR1mAvwNezquM/dm4jq/eUNFyIwTlTooeJ3IxRzqmkTeHSJWPqYWpHRG552TZ3rH37VPOXh+Bxov7O78RzeAx6efLOw+/ax7LGDmF8RJoI6kzD1QqUP55fN/rmPIex+AlGz2Mc2V+8H+KNDuPLvJLaYvea7bHTr1z6/8eIAHG+y9at4a8IW4J4RW4aboU54flNdnHGRqEQ68cOY9wqXXWTjcPbbqH1sddFYHzUb35dXg2MFjHlXAhLGTpXMlQ++3sEW24O02/P2ZF9SxGOOWFPNGgDLWKJCsrQB9NvL/6OSoEWccR2HSA7WkogjseXjYDDabNs1N+fzA3DnMsQVcp0pdE9IHA/g2mXts+f/ToeJnOkSjlWZueiv2QD7xcThZG4Rs0jKCF8A25ZcV88sR/OLhEWwrQ5uUIB7ilG5Infk1HM/ykV/Wd9AlOUsCTIk7Uq/c8APGQsBA9WCumoENReABK1vR1ybSa+arnLT9KmZyXzcnYdEfoTAuhyihbyWpS36LGjgFRvaW+FbFPcQ/XlDjh9n6JQlgOiXLe8uj2yW8Fi2NJ2+S0d/lVTK6RN0lYzRC5VR/BSj1F35NhdGcH5jsdLd1wAiWm2Bjr7NlUmxVwUG2gpFf89zHNItR9eQHg2c5ha/lDTw8sly5bKd0p466L6fZbJq35fCv+q4c/K5uyoEv6rob+WzcWXO061VtrxW1AcohaZwdZuBqcgMrusEuhWMkug+BSqjGcqu1Amij5xV8LtEfWukirQsXtJIihpgaSlQlGwmaRynP39qCttueM4dewi3phCx8SX4AYomOLacDJyeTlGwyKpGQIwlVjYiUgAWotarCYO4cJ3Gex8n6fiZXgno/wBq0ruhc07SDh2mo2dHK2SUbcoKYrceXooRN0ixixSiEtUp0ZNY9DRiJRpFQdFXuu10MxFa3hyTS5DzqyPg5MFbCCZ3OEbRKeLGhqsPKZJYXbC1i6GjEMOx8jFweRShqVK6vMnI2ypvQU3Eiz4iZ9exDgP7+jutZjlidekdBQ5TD5Ml1+DrETUiVy8oq7v1nudHIErB4VRnPby0dLLCzjGvOgPJcsrn3OAX2GUtfNHEeJ6Zl5b0GnunkN/JBdNpoTRaeSLxxu1CtHDhFR6LPbUxLam/BBwb5K2cZKAvk1S5KnDXvIOiiCzyv35Ewg6TBTU9nxvNjqaQb9wyaJil2V3bdzpJB6VixoZU5M2eoTVBO9ZEkLLUdH/3iDeseCUyHJi2B5z3j8ZVAedt5AfeEV/tHQBxeHQN7bY29ciDJGW/ErdmcbAziDFM3gIvkIjUs2ozzopdu0FeHW0d6PQEc2t6LsN49VAR6W0Dq20106ta3al7O4iISKWEAu2sAM4TuSPMo+ZGeI0W6lmIxtYGWHlk5etPJf+VX06iDOSQtyBrgbz3DsDRJa9wW24I+tvF+gi2UazxPYHuPkWUoj1JpuFKqzcJpYB4mxQHxMKmb1ko+O4fO7JwLzoB6wHEQnYC69hbunD3YADY044z7G4zPt75jmXZE/jfemHMBkeMWxklPhN0rotsh5qsRN9VDa79sVbXYL3MtSWebq6retu2bFE3virxdsEaELzvZscFQpE5Ym8LohlTYAlKRKEYRl7tUCpoWnjlPgNn1gQ6LEcxdKjSUvm1QDo5/SBLWocrE956Wi83vi7c/G19XIO2Du6tkPuNuBh9MmhoZbsZmaXTsK0oAXVlYRL4kUzQDwHRZLmcTAVvPsobc2oZ2UkohgFrOJYXy/dAOhUaWlTLs2hvGbkdoWq70fENNpmushB0pQt+goSsyarFwMJCEturRPabAL/dPakdXnbGL6uzK3AIAKl3KIG01ofYJ7zq+5hZrZFLgXgspDPg5a9mzF3Lo8Sa9rWTb2/eiUpzKd95lySQQ+2AbcoJVFCir1Tp5uAYahz8LqtGNmfT6vOQFeHRRnQXWbcfhWjQ2D1EoeYt9QjFxLvyiGa1blnh1/NLQX4owHvPVNrZ78sEsLSK/zAM46AhCk1SdjEPvLXoBPPN5LXq4onj4tJQmwbnEcDYeS+HM+Y5j62BuBm4xmiS20FMuocXM5dvnHa/fuu6sV0YIj2tckx5rfiNWOZBTdz8LGitPqTORSYu6vBeY0RZ1zekf7LRaRZzqjnEdsandvUNvC3G1jQocLON24PETxLCiiD56EH4cwikJd3yqqg9YFRaJNr3Owa25OVWkCNfdDV6+29OYtbwsvfJTAPekZSMsR3tVVAKmdb1uKTlZXT3iuL3Uumii3sI1DOYHRlbWD6UrWrRVX1JESVdDYu81RLKauNNE7IV8Giag+U/TXHitlzSzLDcxTyxjM8V6oDXv4jB5gzgfNkU6vmrrd1BP+DCgHUK81GBS3Q4q7h7uiDL9J6OYZ1PJUC+X/6X62utoyr+4xnmo9CfuBFUWCVdjBHtgfj+dXmEhy0d0P+IoC4F8o82wX4yvoBWEfnSQgyQjQPbQZPdm5TgXBIxzXxjeryIBXXAOFHRG/MwyqTludFBLRAZ2N5ID0CH87nPgB7dbCTvhsIgyhbr/HRxFEkfAxptIdKLFBpigDYZH+aeRK/+bi8Ve0GB+CAZuIL3O4k4nomPrKH60LlIHO5NwE9vA6wlspDWg1KBbvSnDRwj43QDr4swdByawJTO8lluChCSd0KHDcBPKTMf3ctdhV3goCXoObKuHt3qdrSwtVbyc0gbA60pZkaZiBYzbS7d0H8ChAf39DZuRBg6nqFiEPOqjrU9E52uFgPQpPjuCXn6T8HdLrQ9jc8+t/dAtuodZpXPOM1TvkidJDagrT9TkBXp320ZsaOgt1FwQvbWxjeMJaYVPZMty3y8QizI5kHhsfVHOpaGzgQjlNuMdzrmd2j043kuNHWzhBN2gcEzsBQ2ex7fQYByxHHoXyJ3dYlvEIA5J//Yh5BHbXsOsKlPvjMpSiXdVPyfd4UZ95SJ3NaDfEjCtSuvtefnDHVAHfd3qdeA8VYaRQ+5WeyYfG92hQPmQFL718JRnhCcxgZba6vRYEl1Gh3ybQqPIxYblYCb3svmE+8OcEvZ5mbpQ5sxYuPt+d3nnnpnCLc5FBS1+H5jcBAICLCLaVFeEVU9Qlu9csJlJH424gtHkYFVnxbbTN+fmG9qCwMtGNh3Gh3HxmTr0thmUbRDUyom7bxn69zwNfttOq5Ybmd9GxvdLnSXzYsWS0Yo/VRDqK4epxhnz/vHzZ4hhc7VhFKIZTU2AMXNreMplpeDBVC3OSTLuaUAHLcGtDA+FMUEufhwrSlBxu15ARKx0LSouR1GiBDhOl6QBKmXDgqK6wsDHwwWlwWXn8vJsNMraWyooeIjGO9QNtgW/ntCepAqSgcM7Ese8VC4QlcKCCtGl9MNtQxLaEs2UdFgdv0N1/QNAqx5nJKsey0Ms2KJ0g7wHCmq86QeVSWlvCnM4v55RVjhWhIgApEGrIogsQDxxszhuZ9xJslfgqJ2Vbqe1/Bqod3YLfgW5bICYAM3ptaVWt3SYZMlMnQBRIaEUx6uicEJh0PxKLk6MN5h4Rv/U3APcvHkzi/ppMozXZxmd8y0xVroAJm+XT+c6k7RdR72NIDTCxZMpjgqHmCyhKwbbGLHFoIlXZUOUNaJqr7S6QU3PL9p5OgLZIjlD/KSS82faeMIGbaCj9ZFnoiGeRWHA3rCjuRpOCaY7EvwcAnG/wcla3/lcv7lJ2FUFU2Zqz3N47yv4ZkTLEAUo4ElOoYBvktcBpGHTODH7jAEzd3Dv2UJoNWGjodch7r+VbHdBETSSCzcDoREmoAVu2kxGDF3JTZdEwKdDfnfhzCxtQ0e7y2GW0H1GbJbI6BifUptCZJ6It3GTx33lixIMGD8mbHK+jCjlzN3g68jv6aCGwcBJ3d3eQlj2ZOPbSBntLYnv7Tku5qX/mXCmnKD8PTwePcEAXGWuAkwFHMgMLnyB8c9XpupB1yvrIlQ3cCIoWAcfotGxQZe0FmbeBz4vYG9edZCDctEgzZR0uDwq8OIwyytvhWvKPlhS79p7hfUtJkFNhKKGw1cuzouSZjgYcE3SfsfhlLY7GpAkmike5lcS3ff28AaHtuk4zxaOte2Zt0fgQAZk+/QY73XxtiPJ3/3jV8ueeQOz/qkA9VsLpp1h5PpY195/xRPIpTfZuEC1JlHI7LTuRz/LP5Bq/p4qv5u8es90/U8SiqTJ8iXdhwXr5Wb6M/yeqHStl06py1/W23sJxa8Q7IGegPsDPGG7ycs5kGgMAb9f3q65cXX3u9mu8dunVCqG3psRe04NM8afIuAcjnSxXo8U6p6n7+VqgkpS+FwNhT7+C8TXdB8="
# --- ราคา: ดึงราคาจริงของทุกข้อในช่อง ราคา พร้อมกัน (เริ่มก่อนหน้าเว็บ) · หนึ่งข้อ = ราคารายวันถึงวันที่ระบุ + ราคารายนาทีเมื่อข่าวบอกเวลา
import urllib.error
import urllib.request

price_got, price_threads = {}, []
price_started = time.monotonic()


def price_get(url: str) -> bytes:
    err = None
    for host in ("query1", "query2"):
        try:
            req = urllib.request.Request(url.replace("//query1.", f"//{host}.", 1), headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise ValueError("ไม่พบรหัสตราสารนี้ในข้อมูลตลาด") from None
            err = e
        except Exception as e:  # เน็ตล่ม หมดเวลา: ลองอีกเครื่องหนึ่งของผู้ให้ข้อมูล
            err = e
    raise err


def price_one(n: int, x: dict) -> None:
    sym = s(x.get("รหัส"))
    out = {"sym": sym, "raw": [], "err": "", "note": [], "days": [], "bars": [], "minute": None}
    try:
        utc = datetime.timezone.utc
        at, day = price_when(x.get("เวลา"))
        ref = int((at or datetime.datetime(day.year, day.month, day.day, 12, tzinfo=utc)).timestamp())
        base_url = "https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(sym, safe="")
        u = f"{base_url}?period1={ref - 12 * 86400}&period2={ref + 2 * 86400}&interval=1d&includePrePost=false"
        got_raw = price_get(u)
        res = json.loads(got_raw)["chart"]["result"][0]
        out["raw"].append((u, got_raw))
        meta = res.get("meta") or {}
        off = int(meta.get("gmtoffset") or 0)
        q = ((res.get("indicators") or {}).get("quote") or [{}])[0]
        rows = []
        for t, o, h, l, c in zip(res.get("timestamp") or [], q.get("open") or [], q.get("high") or [], q.get("low") or [], q.get("close") or []):
            if c is not None:
                rows.append((datetime.datetime.fromtimestamp(t + off, utc).date(), o, h, l, c))
        target = datetime.datetime.fromtimestamp(int(at.timestamp()) + off, utc).date() if at else day
        out.update(name=s(meta.get("longName") or meta.get("shortName")), cur=s(meta.get("currency")), kind=s(meta.get("instrumentType")),
                   tz=s(meta.get("exchangeTimezoneName")), target=target, at=at,
                   today=datetime.datetime.fromtimestamp(time.time() + off, utc).date())
        out["days"] = [row for row in rows if row[0] <= target][-3:]
        if not out["days"]:
            raise ValueError("ข้อมูลตลาดไม่มีราคาของตราสารนี้ในช่วงวันที่ระบุ")
        if at:
            # ผลรายวันเก็บไว้ก่อน: ถ้ารายนาทีช้าจนหมดงบ ข้อนี้ยังมีราคารายวัน (CC ข้อ 1b) · เป็นสำเนา เธรดนี้ไม่แก้ต่อ
            price_got[n] = dict(out, raw=list(out["raw"]), note=["ดึงราคารายนาทีไม่เสร็จในเวลาที่กำหนด"])
            try:
                a = int(at.timestamp())
                u2 = f"{base_url}?period1={a - 900}&period2={a + 300}&interval=1m&includePrePost=false"
                got2 = price_get(u2)
                res2 = json.loads(got2)["chart"]["result"][0]
                out["raw"].append((u2, got2))
                q2 = ((res2.get("indicators") or {}).get("quote") or [{}])[0]
                out["bars"] = [(t, c) for t, c in zip(res2.get("timestamp") or [], q2.get("close") or []) if c is not None]
                near = [b for b in out["bars"] if b[0] <= a]
                if near and a - near[-1][0] <= 300:
                    out["minute"] = near[-1]
                else:
                    out["note"].append("ไม่มีราคารายนาทีใกล้เวลาที่ระบุ (ตลาดปิดอยู่ หรือเป็นช่วงที่ไม่มีการซื้อขาย)")
            except Exception as e:
                out["note"].append("ดึงราคารายนาทีไม่ได้ (ข้อมูลรายนาทีย้อนหลังได้ราว 30 วัน หรือผู้ให้ข้อมูลไม่ตอบ: "
                                   f"{type(e).__name__})")
    except Exception as e:
        out["err"] = (str(e) if isinstance(e, ValueError) and str(e) else f"ผู้ให้ข้อมูลตลาดไม่ตอบหรือตอบผิดรูป ({type(e).__name__})")[:200]
    price_got[n] = out


for n, x in enumerate(prices, 1):
    t = threading.Thread(target=price_one, args=(n, x), daemon=True)
    t.start()
    price_threads.append(t)
threads = []
src_files, src_fail, sub_fail = [], [], []
if srcs:
    ft_src = zlib.decompress(base64.b64decode(FT_B64)).decode("utf-8")
    if hashlib.sha256(ft_src.encode("utf-8")).hexdigest() != FT_SHA:
        write("_form_result.json", {"error": "ตัวดึงหน้าเว็บที่ฝังในกติกาเสีย (sha ไม่ตรง) ต้องให้ผู้ดูแลกล่องแก้", "retry": False})
        sys.exit(0)
    ft = types.ModuleType("fetch_text")
    exec(compile(ft_src, "fetch_text.py", "exec"), ft.__dict__)
    got, sub, pdf_of = {}, {}, {}  # ลำดับหน้า → ผลดึง · (ลำดับหน้า, ลำดับ PDF) → ผลดึง · ที่อยู่ PDF → ข้อความรายหน้า
    docs, picks = {}, {}  # ลำดับหน้า → [(ข้อความลิงก์, ที่อยู่เต็ม)] · ลำดับหน้า → ([(ลำดับ, วันที่, ข้อความลิงก์, ที่อยู่)], วิธีเลือก)
    asked = {plain(s(x.get("url"))) for x in srcs}  # PDF ที่ AI ใส่ในช่องเองแล้ว ไม่ต้องเปิดซ้ำ
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).date()

    def read(url: str) -> tuple:
        """(ข้อความ หรือ None, เหตุที่ดึงไม่ได้, ชนิด, [(ข้อความลิงก์, ที่อยู่เต็ม)] ของลิงก์เอกสารบนหน้า HTML)"""
        try:
            raw, kind, problem = ft.download(url)
            if raw is None:
                return None, f"ดึงไม่ได้ ({problem or 'ไม่ทราบเหตุ'})", "", []
            found_docs = []
            if raw[:5] != b"%PDF-" and ft.is_html(raw, kind):
                found, seen = [], set()
                text, what = ft.html_text(raw, kind, found), "หน้า HTML"
                core, how_core = main_text(decode_page(raw, kind))
                if core and len(core) < len(text):
                    text, what = core, f"หน้า HTML เฉพาะเนื้อหาหลัก ({how_core} · ตัดเมนู ส่วนด้านข้าง ปุ่ม โฆษณา และข่าวอื่นของเว็บ)"
                for nm, href in found:  # หน้าสารบัญแปลงเป็นข้อความแล้วเหลือแค่คำว่า "PDF": เก็บที่อยู่ไฟล์ไว้
                    try:
                        full = urllib.parse.urljoin(url, href)
                    except ValueError:  # ลิงก์ผิดรูป (CC R1): ข้ามลิงก์นั้น เนื้อหน้ายังเก็บ
                        continue
                    if full not in seen:
                        seen.add(full)
                        found_docs.append((nm[:150], full))
            elif raw[:5] == b"%PDF-":
                fd, tmp = tempfile.mkstemp(suffix=".pdf")
                os.close(fd)
                try:
                    Path(tmp).write_bytes(raw)
                    pages, bad = ft.pdf_pages(tmp)
                finally:
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
                if bad:
                    return None, f"PDF อ่านไม่ได้ {len(bad)} จาก {len(pages)} หน้า (หน้า {', '.join(map(str, bad[:10]))})", "", []
                pdf_of[url] = [ft.clean_pdf(p) if p else "" for p in pages]  # ข้อความรายหน้า ใช้เลือกหน้าของ PDF ยาว
                text, what = "\n\n".join(p for p in pdf_of[url] if p), f"PDF {len(pages)} หน้า"
            else:
                return None, f"ไม่ใช่หน้า HTML หรือ PDF (ชนิด {kind or 'ไม่ทราบ'})", "", []
            if not text.strip():
                return None, "หน้านี้ไม่มีข้อความ (อาจต้องรัน JavaScript หรือต้องล็อกอิน)", "", found_docs
            return text.strip(), "", what, found_docs
        except ModuleNotFoundError as e:
            return None, f"เครื่องที่รันไม่มีโมดูล {e.name} สำหรับอ่าน PDF (ติดตั้ง pypdf)", "", []
        except Exception as e:  # noqa: BLE001
            return None, f"ดึงไม่ได้ ({type(e).__name__}: {str(e)[:200]})", "", []

    def pick(listed: list) -> tuple:
        """เลือก PDF ที่จะเปิดต่อ: ตามวันที่ในชื่อไฟล์ (ภายใน SUB_DAYS วัน ใหม่สุดก่อน ไม่มี = วันล่าสุดที่มี) ชื่อไฟล์ไม่มีวันที่ = ตามลำดับบนหน้า"""
        pdfs = [(nm, u) for nm, u in listed if re.search(r"\.pdf(?:[?#]|$)", u, re.I) and plain(u) not in asked]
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
        undated = [(nm, u) for nm, u in pdfs if not DATE_IN_NAME.search(urllib.parse.urlsplit(u).path.rsplit("/", 1)[-1])]  # ไม่เอาไฟล์วันอนาคต (CC S2)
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
        chosen, how = pick(docs[n])
        picks[n] = (chosen, how)
        for k, _, _, u in chosen:  # เพิ่มเธรดก่อนจบ grab: ตัวหลักที่ join เธรดนี้เสร็จแล้วจะเห็นเธรดลูกในรายการเสมอ
            t = threading.Thread(target=grab_sub, args=(n, k, u), daemon=True)
            t.start()
            threads.append(t)

    started = time.monotonic()
    for n, x in enumerate(srcs, 1):
        t = threading.Thread(target=grab, args=(n, s(x.get("url"))), daemon=True)
        t.start()
        threads.append(t)
    for t in threads:  # รายการยาวขึ้นได้ระหว่างวน (เธรดเปิด PDF ต่อ) ตัววนของ list เห็นของที่เพิ่มท้ายรายการ
        t.join(max(0.0, FETCH_BUDGET - (time.monotonic() - started)))

    def frag_page(url: str):
        """เลขหน้าจาก #page=N ท้ายลิงก์ (แบบที่โปรแกรมอ่าน PDF ใช้) ไม่มี = None"""
        m = re.search(r"(?:^|[&#])page=(\d+)", urllib.parse.urlsplit(url).fragment)
        return int(m.group(1)) if m else None

    def is_big(url: str) -> bool:
        return url in pdf_of and len("\n\n".join(p for p in pdf_of[url] if p).encode("utf-8")) > PDF_BIG

    def word_in(w: str, page: str) -> bool:
        return bool(re.search(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])", page))

    def find_pages(url: str, x: dict) -> tuple:
        """ขั้น 3 ของ PDF: คืน ([เลขหน้า เริ่ม 1 เรียงตามหน้า], [คำที่ใช้ชี้])"""
        ranked, used = find_parts(pdf_of[url], url, x)
        return sorted(ranked[:FIND_TOP]), used

    def find_parts(pages: list, url: str, x: dict) -> tuple:
        """ส่วน (หน้า PDF หรือย่อหน้า HTML) ที่มีคำอังกฤษ/ตัวเลขจากบรรทัดในผลเจาะที่อ้างลิงก์นี้ (และคำขึ้นต้น/คำปิดท้าย)
        คำที่พบเกือบทุกส่วนไม่นับ · คืน ([เลขส่วน เริ่ม 1 เรียงจากคะแนนสูง], [คำที่ใช้ชี้])"""
        base = plain(url.split("#", 1)[0])
        words = set()
        for ln in body.splitlines():
            if base not in plain(ln):
                continue
            ln = LINK.sub(" ", ln)
            words |= {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9&-]{2,}", ln)}
            words |= set(re.findall(r"\d[\d,.]*\d", ln))  # ตัวเลขอย่างน้อย 2 หลัก (ตัวเดียวพบทุกหน้า)
        low = [p.lower() for p in pages]
        df = {w: sum(1 for p in low if word_in(w, p)) for w in words}
        common = max(3, int(len(pages) * FIND_COMMON))
        use = {w: 1 / d for w, d in df.items() if 0 < d <= common}
        marks = [m for m in (s(x.get("คำขึ้นต้น")), s(x.get("คำปิดท้าย"))) if m]
        score = []
        for i, p in enumerate(low):
            sc = sum(v for w, v in use.items() if word_in(w, p))
            sc += sum(5 for m in marks if ft.find_all(pages[i], m))  # วลีที่ AI คัดตรงตัว: พบหน้าไหน = หน้านั้นใช่แน่
            if sc > 0:
                score.append((sc, -i))
        return [-i + 1 for _, i in sorted(score, reverse=True)], sorted(use, key=lambda w: df[w])[:8]

    # ขั้น 2: รอบแรก PDF ยาวที่ลิงก์ไม่บอกหน้า = ให้ AI ตอบใหม่ใส่ #page (ระบบตอบใหม่เดียวกับตอนดึงไม่ได้เลย)
    if int(info.get("attempt") or 1) <= 1:
        nopage = [(s(x.get("url")), len(pdf_of[s(x.get("url"))])) for x in srcs
                  if is_big(s(x.get("url"))) and frag_page(s(x.get("url"))) is None]
        if nopage:
            write("_form_result.json", {
                "error": "PDF ในช่อง ต้นฉบับ ยาวมาก สคริปต์จะเก็บเฉพาะหน้าที่ผลเจาะใช้ แต่ลิงก์ไม่บอกหน้า: "
                         + " | ".join(f"{u[:200]} ({k} หน้า)" for u, k in nopage)
                         + " · ให้ตอบใหม่โดยต่อท้ายลิงก์ PDF ด้วย #page=<เลขหน้าในไฟล์ PDF ที่มีข้อมูลที่ใช้> ทั้งในช่อง ต้นฉบับ และในผลเจาะ "
                           "(ลิงก์สองที่ต้องตรงกันทุกตัวอักษร) ถ้าใช้ข้อมูลจากหลายหน้าที่อยู่ห่างกัน ใส่ลิงก์เดียวกันเป็นหลายข้อ เปลี่ยนแค่ #page",
                "retry": True})
            sys.stdout.flush()
            os._exit(0)
    when = ft.now_ict()
    taken = {f["name"] for f in files}
    sub_left = SUB_TOTAL

    def free_name(name: str) -> str:
        while name in taken:
            name = name[:-3] + "-ใหม่.md"
        taken.add(name)
        return name

    for n, x in enumerate(srcs, 1):
        url = s(x.get("url"))
        text, err, what, _ = got.get(n) or (None, f"ดึงไม่เสร็จใน {FETCH_BUDGET} วินาที", "", [])
        if text is None:
            src_fail.append((url, err)); continue
        page_how = ""
        if is_big(url):  # ขั้น 1 / 3 / 4: PDF ยาว เก็บเฉพาะหน้าที่ใช้
            pages = pdf_of[url]
            n_pg, at = len(pages), frag_page(url)
            if at and 1 <= at <= n_pg:
                keep = list(range(max(1, at - PAGE_PAD), min(n_pg, at + PAGE_PAD) + 1))
                page_how = f"PDF ยาว เก็บหน้า {keep[0]}–{keep[-1]} จาก {n_pg} หน้า ตาม #page={at} ในลิงก์"
            else:
                hit, used = find_pages(url, x)
                keep = sorted({k for h in hit for k in range(max(1, h - PAGE_PAD), min(n_pg, h + PAGE_PAD) + 1)})
                if keep:
                    page_how = (f"PDF ยาว {'#page=' + str(at) + ' เกินจำนวนหน้า' if at else 'ลิงก์ไม่บอกหน้า'} · "
                                f"เก็บหน้า {', '.join(map(str, hit))} (±{PAGE_PAD} หน้า) จาก {n_pg} หน้า ที่พบคำจากผลเจาะ: {', '.join(used)}")
                else:
                    page_how = f"ไฟล์ใหญ่ หาหน้าที่ใช้ไม่ได้ (ลิงก์ไม่บอกหน้า และไม่พบคำจากผลเจาะ) จึงเก็บทั้งไฟล์ {n_pg} หน้า"
            picked = "\n\n".join(f"[หน้า {k} จาก {n_pg}]\n{pages[k - 1]}" for k in keep if pages[k - 1])
            if picked.strip():
                text = picked
            elif keep:  # หน้าที่เลือกไม่มีข้อความ (เช่น หน้ารูปภาพ) = เก็บทั้งไฟล์ตามเดิม
                page_how += " · หน้าที่เลือกไม่มีข้อความ จึงเก็บทั้งไฟล์"
        elif what.startswith("หน้า HTML") and len(text.encode("utf-8")) > HTML_BIG:  # หน้าเว็บยาว: เก็บเฉพาะย่อหน้าที่ใช้
            blocks = text.split("\n\n")
            ranked, used = find_parts(blocks, url, x)
            keep, size = set(), 0
            for h in ranked[:HTML_TOP]:  # ย่อหน้าคะแนนสูงก่อน จนครบ HTML_TOP หรือเต็ม HTML_KEEP (ย่อหน้าแรกเก็บเสมอ)
                win = set(range(max(1, h - HTML_PAD), min(len(blocks), h + HTML_PAD) + 1)) - keep
                add = sum(len(blocks[k - 1].encode("utf-8")) + 2 for k in win)
                if keep and size + add > HTML_KEEP:
                    break
                keep |= win
                size += add
            if keep:
                if len(blocks[0]) <= 300:  # บรรทัดแรก = ชื่อหน้า (<title>) เก็บไว้บอกว่าเป็นหน้าอะไร
                    keep.add(1)
                out, prev = [], 0
                for k in sorted(keep):
                    if prev and k != prev + 1:
                        out.append("[… ตัดย่อหน้าที่ไม่เกี่ยวกับผลเจาะออก …]")
                    out.append(blocks[k - 1])
                    prev = k
                text = "\n\n".join(out)
                page_how = (f"หน้าเว็บยาว เก็บ {len(keep)} จาก {len(blocks)} ย่อหน้า ที่พบคำจากผลเจาะ: {', '.join(used)} "
                            f"(±{HTML_PAD} ย่อหน้า · ข้อความตรงตัว ส่วนที่ตัดมีเครื่องหมาย […])")
            else:
                page_how = f"หน้าเว็บยาว หาย่อหน้าที่ใช้ไม่ได้ (ไม่พบคำจากผลเจาะ) จึงเก็บทั้งหน้า {len(blocks)} ย่อหน้า"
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
        # PDF ที่เปิดต่อจากหน้านี้: เขียนเป็นไฟล์ต้นฉบับแยก เนื้อทั้งไฟล์ตรงตัว
        chosen, how = picks.get(n) or ([], "")
        made = {}  # ที่อยู่ PDF → ชื่อไฟล์ต้นฉบับที่เขียน
        for k, day, nm, u in chosen:
            stext, serr, swhat, _ = sub.get((n, k)) or (None, f"ดึงไม่เสร็จใน {FETCH_BUDGET} วินาที", "", [])
            size = len(stext.encode("utf-8")) if stext is not None else 0  # นับเป็นไบต์เหมือนงบแนบของ 2.1/2.2 (CC S1)
            if stext is not None and size > sub_left:
                stext, serr = None, f"ขนาด {size:,} ไบต์ เกินงบเนื้อ PDF ที่เหลือของงานนี้ ({sub_left:,} จาก {SUB_TOTAL:,} ไบต์) จึงไม่ได้เก็บ"
            if stext is None:
                sub_fail.append((u, serr, url)); continue
            sub_left -= size
            stem = re.sub(r"[^A-Za-z0-9.-]+", "-", urllib.parse.unquote(urllib.parse.urlsplit(u).path.rsplit("/", 1)[-1]))
            stem = re.sub(r"\.pdf$", "", stem, flags=re.I).strip("-.")[:60] or "pdf"
            sname = free_name(f"{code}/ต้นฉบับ/ต้นฉบับ-{n}-{k}-{stem}.md")
            snote = " · ".join(["ดึงโดยสคริปต์ของกล่อง ไม่ผ่าน AI", swhat, f"เปิดจากลิงก์บนหน้า {url}", how, f"{len(stext):,} ตัวอักษร"])
            shead = [f"Source: {s(x.get('แหล่ง'))}", f"Document: {nm or 'PDF'} · {stem} (เอกสารบนหน้า {s(x.get('ชื่อเอกสาร'))})",
                     f"Published: {day + ' (จากวันที่ในชื่อไฟล์)' if day else 'ไม่ระบุ'}", f"URL: {u}", f"Retrieved: {when}", f"Note: {snote}"]
            files.append({"name": sname, "text": "\n".join(shead) + "\n\n" + stext + "\n"})
            made[u] = sname[len(code) + len("/ต้นฉบับ/"):]
            src_files.append((sname[len(code) + 1:], s(x.get("แหล่ง")), u, len(stext)))
        # รายการลิงก์ท้ายไฟล์เอาออกแล้ว (2 ธ.ค. 2569 คุณBig "ไม่จำเป็นแล้ว"): เนื้อ PDF ฉบับล่าสุดอยู่ในไฟล์ต้นฉบับแยก หัวไฟล์บอกชื่อไฟล์เหล่านั้น
        whole = "เก็บทั้งกรอบเนื้อหาหลัก" if "เฉพาะเนื้อหาหลัก" in what else "เก็บทั้งหน้า"
        note = " · ".join([f"ดึงโดยสคริปต์ของกล่อง ไม่ผ่าน AI", what, *([page_how] if page_how else []), *(cut or ([] if page_how else [whole])), f"{len(part):,} ตัวอักษร"]
                          + ([f"เปิด PDF บนหน้านี้แล้ว {len(made)} ไฟล์ ({how}): {', '.join(made.values())}"] if made else [])
                          + (["ข้อความน้อย อาจเป็นหน้าที่ต้องรัน JavaScript หรือต้องล็อกอิน"] if len(part) < 300 else []))
        head_lines = [f"Source: {s(x.get('แหล่ง'))}", f"Document: {s(x.get('ชื่อเอกสาร'))}",
                      f"Published: {s(x.get('วันที่เผยแพร่')) or 'ไม่ระบุ'}", f"URL: {url}", f"Retrieved: {when}", f"Note: {note}"]
        files.append({"name": name, "text": "\n".join(head_lines) + "\n\n" + part + "\n"})
        src_files.insert(len(src_files) - len(made), (name[len(code) + 1:], s(x.get("แหล่ง")), url, len(part)))  # หน้าหลักก่อน PDF ของหน้านั้น
    if not src_files and int(info.get("attempt") or 1) <= 1:
        write("_form_result.json", {
            "error": "สคริปต์ดึงหน้าในช่อง ต้นฉบับ ไม่ได้เลยสักหน้า: "
                     + " | ".join(f"{u[:200]} → {e}" for u, e in src_fail[:5])
                     + " · ให้เลือกหน้าเอกสารต้นตอที่เปิดได้แทน (เว็บทางการ หน่วยงาน หรือบริษัทเจ้าของเรื่องมักเปิดได้ "
                       "เว็บข่าวที่ต้องสมัครสมาชิกหรือหน้าที่ต้องรัน JavaScript มักเปิดไม่ได้) หรือเอาลิงก์นั้นและข้อมูลจากลิงก์นั้นออกจากผลเจาะ",
            "retry": True})
        sys.stdout.flush()
        os._exit(0)
src_fail += src_skip
# --- ราคา: รอผลเท่าที่งบเหลือ แล้วเขียนไฟล์ ต้นฉบับ/ราคา-<n>-<รหัส>.md กับหัวข้อ "ราคาจริงจากข้อมูลตลาด" ท้ายผลเจาะ
price_md = []
if prices or price_skip:
    for t in price_threads:
        t.join(max(0.0, PRICE_BUDGET - (time.monotonic() - price_started)))
    when_p = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    num = lambda v: "ไม่มี" if v is None else (f"{v:,.2f}" if abs(v) >= 100 or round(v, 2) == round(v, 4) else f"{v:,.4f}".rstrip("0"))
    pct = lambda v, b: f"{(v / b - 1) * 100:+.2f}%"
    cellp = lambda v: s(v).replace("|", "/") or "ไม่ระบุ"
    squeeze = lambda v: re.sub(r"\s+", "", v)
    news, taken = squeeze(raw_text()), {f["name"] for f in files}
    table, price_fail, price_files = [], list(price_skip), 0
    for n, x in enumerate(prices, 1):
        g = price_got.get(n)  # เธรดที่ยังไม่จบ: ได้สำเนาผลรายวันถ้าดึงรายวันเสร็จแล้ว ไม่งั้นไม่มี
        if not g or g["err"]:
            price_fail.append((s(x.get("รหัส")), g["err"] if g else f"ดึงไม่เสร็จใน {PRICE_BUDGET} วินาที"))
            continue
        try:
            sym, days, at, target = g["sym"], g["days"], g["at"], g["target"]
            cur_day = days[-1] if days[-1][0] == target else None
            prev = (days[-2] if len(days) >= 2 else None) if cur_day else days[-1]
            notes = list(g["note"])
            if not cur_day:
                notes.append(f"ไม่มีราคาของวันที่ {target.isoformat()} (วันหยุด หรือตลาดยังไม่เปิด) วันซื้อขายล่าสุดก่อนหน้าคือ {days[-1][0].isoformat()}")
            elif target >= g["today"]:
                notes.append("วันที่ระบุคือวันนี้ตามเวลาตลาด ตลาดอาจยังไม่ปิด ค่าของวันอาจเปลี่ยน")
            quote = s(x.get("ข้อความจากข่าว"))
            if news and quote and squeeze(quote) not in news:
                notes.append("ข้อความจากข่าวที่กรอกมาไม่ตรงตัวกับข่าวหลัก")
            zone = at.tzinfo if at else None
            clock = lambda t: datetime.datetime.fromtimestamp(t, zone).strftime("%H:%M")
            versus = []
            if prev:
                if g["minute"]:
                    versus.append(f"ณ เวลาที่ระบุ {pct(g['minute'][1], prev[4])}")
                if cur_day:
                    versus += [f"ต่ำสุด {pct(cur_day[3], prev[4])}" if cur_day[3] is not None else "",
                               f"สูงสุด {pct(cur_day[2], prev[4])}" if cur_day[2] is not None else "", f"ปิด {pct(cur_day[4], prev[4])}"]
            safe = re.sub(r"[^A-Za-z0-9.-]+", "-", sym).strip("-.") or "x"
            name = f"{code}/ต้นฉบับ/ราคา-{n}-{safe}.md"
            while name in taken:
                name = name[:-3] + "-ใหม่.md"
            taken.add(name)
            doc = [f"Source: Yahoo Finance", f"Document: {g['name'] or sym} ({sym}) · ราคารายวัน" + (" และรายนาที" if g["bars"] else ""),
                   "Published: ไม่ระบุ", f"URL: {g['raw'][0][0]}", f"Retrieved: {when_p}",
                   "Note: ดึงโดยสคริปต์ของกล่อง ไม่ผ่าน AI · ตารางข้างล่างสคริปต์อ่านจากคำตอบดิบท้ายไฟล์ · "
                   f"ชนิด {g['kind'] or 'ไม่ระบุ'} · หน่วย {g['cur'] or 'ไม่ระบุ'} · วันที่ตามเวลาตลาด {g['tz'] or 'ไม่ระบุ'}", "",
                   "## ราคารายวัน", "", "| วันที่ | เปิด | สูงสุด | ต่ำสุด | ปิด |", "|---|---|---|---|---|",
                   *[f"| {d.isoformat()} | {num(o)} | {num(h)} | {num(l)} | {num(c)} |" for d, o, h, l, c in days], ""]
            if g["bars"]:
                doc += ["## ราคารายนาที (ราคาปิดของแท่งนาที · เวลาคือเวลาเริ่มแท่ง)", "",
                        f"| เวลา UTC | เวลาตามเขตเวลาที่ข่าวระบุ ({at.strftime('%z')}) | ราคา |", "|---|---|---|",
                        *[f"| {datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M')} | {clock(t)} | {num(c)} |"
                          for t, c in g["bars"]], ""]
            doc += ["## คำตอบดิบของผู้ให้ข้อมูล", ""]
            for u, body_raw in g["raw"]:
                doc += [f"URL: {u}", "", body_raw.decode("utf-8", "replace"), ""]
            table.append("| " + " | ".join([
                str(n), cellp(f"{sym} · {g['name']}" + (f" ({g['kind']} · {g['cur']})" if g["kind"] or g["cur"] else "")),
                cellp(x.get("ค่าที่ข่าวเขียน")), cellp(x.get("เวลา")),
                f"{num(prev[4])} ({prev[0].isoformat()})" if prev else "ไม่มี",
                f"{num(g['minute'][1])} (แท่งนาที {clock(g['minute'][0])})" if g["minute"] else "ไม่มี",
                f"{num(cur_day[3])}–{num(cur_day[2])}" if cur_day else "ไม่มี",
                f"{num(cur_day[4])} ({cur_day[0].isoformat()})" if cur_day else "ไม่มี",
                " · ".join(v for v in versus if v) or "ไม่มี", cellp(" · ".join(notes)) if notes else "-",
                f"[{name[len(code) + 1:]}]({name[len(code) + 1:]})"]) + " |")
            files.append({"name": name, "text": "\n".join(doc) + "\n"})
            price_files += 1
        except Exception as e:  # ส่วนราคาพังต้องไม่ลากงานพัง: จดไว้แล้วไปข้อต่อไป
            price_fail.append((s(x.get("รหัส")), f"สคริปต์อ่านคำตอบไม่ได้ ({type(e).__name__})"))
    price_md = ["## ราคาจริงจากข้อมูลตลาด", "",
                "สคริปต์ของกล่องดึงมาเอง ไม่ผ่าน AI ตามรายการในช่อง ราคา ตารางนี้เป็นข้อเท็จจริงจากข้อมูลตลาด ไม่ได้ตัดสินว่าข่าวถูกหรือผิด "
                "ตัวเลขในข่าวอาจอ้างเวลาหรือฐานต่างกัน (เช่น จุดต่ำสุดระหว่างวัน) วันที่ในตารางเป็นวันตามเวลาของตลาดนั้น "
                f"เปอร์เซ็นต์เทียบกับราคาปิดของวันซื้อขายก่อนหน้า ดึงเมื่อ {when_p}", ""]
    if table:
        price_md += ["| # | ตราสาร | ข่าวเขียน | เวลาที่ข่าวระบุ | ปิดวันก่อน | ณ เวลาที่ระบุ | ต่ำสุด–สูงสุดของวัน | ปิดของวัน | เทียบกับปิดวันก่อน | หมายเหตุ | ไฟล์ |",
                     "|---|---|---|---|---|---|---|---|---|---|---|", *table, ""]
    if price_fail:
        price_md += [f"- ดึงไม่ได้: {cellp(sym)} · {why} · ตัวเลขนี้ยังไม่มีข้อมูลตลาดให้เทียบ" for sym, why in price_fail] + [""]
    print(f"ราคา: ขอ {len(prices) + len(price_skip)} ข้อ · ได้ {price_files} ไฟล์ · ดึงไม่ได้ {len(price_fail)} ข้อ")
if src_files or src_fail or sub_fail:
    links[-1:-1] = (["- ต้นฉบับจากเว็บ (สคริปต์ดึงมาเก็บตรงตัว ไม่ผ่าน AI ภาษาตามต้นทาง):"]
                    + [f"  - [{n}]({n}) · {src} · {u} · {k:,} ตัวอักษร" for n, src, u, k in src_files]
                    + [f"  - ดึงไม่ได้: {u} · {e} · ข้อมูลจากลิงก์นี้ยังไม่มีต้นฉบับให้ตรวจ" for u, e in src_fail]
                    + [f"  - PDF บนหน้า {p} ที่เปิดไม่ได้: {u} · {e}" for u, e, p in sub_fail])
if port == PARK:
    why = ("ขาเข้าไม่มีทั้งข้อมูลดิบ (ryt9 หรือเว็บคู่แข่ง) และใบงาน นักเจาะจึงเจาะไม่ได้ ต้องส่งไฟล์ที่ขาดมาก่อน" if missing
           else (r.get("เหตุผลที่พักงาน") or "").strip())
    text = "\n".join([f"# พักงาน — ข่าว {code}", "", *head, "## เหตุผลที่พักงาน", "", why, "",
                      *(["## สิ่งที่ค้นได้ก่อนพักงาน", "", body, ""] if not missing and body else []), *links])
else:
    text = "\n".join([f"# ผลเจาะ — ข่าว {code}", "", *head, body, "", *price_md, *links])
files.append({"name": f"{code}/{mine}", "text": text})
urls = len(set(re.findall(r"https?://[^\s)\]>\"']+", body)))
print(f"ข่าว {code} → {port} · ผลเจาะ {len(body):,} ตัวอักษร · ลิงก์ {urls} แห่ง · ส่ง {len(files)} ไฟล์")
write("_form_result.json", {"port": port, "files": files})
if any(t.is_alive() for t in threads + price_threads):  # หน้าที่ยังดึงไม่เสร็จหลังหมดเวลา: ไม่รอ ผลเขียนแล้ว
    sys.stdout.flush()
    os._exit(0)
