"""กติกาของกล่อง "5.1 บก.ประเมิน New Value" (เฝ้า 1 เฝ้าคู่แข่ง · กรุ๊ป 5 · New Value · AI คิดอย่างเดียว ไม่ออกเน็ต)

คุณBig 4 ธ.ค. 2569: AI อ่านและตีความว่าข่าวมีแรงพอติดเทรนด์ไหม (ไม่ใช่จับคำแบบ 3.2) ฐานจาก 04 ให้คะแนน News Values
· คัดทุกข่าว (3.2 ส่งทุกข่าวเข้ากล่องนี้) · ส่งต่อตั้งแต่ระดับ B · ไม่ติดเทรนด์ยังเขียนตามปกติ (ท้ายคิว)
ผัง: 3.2 ติดป้ายเทรนด์ → 5.0 🛢 เช็กซ้ำก่อนประเมิน (ถังจำ: ลิงก์ตรง / หัวข่าวคล้าย 85% · 2 วัน)
     → [5.1] ─ ส่งต่อ (S A B) → 🗂 ตู้เอกสาร → เฝ้า 2
             ├ ตัดออก (C, ต่ำกว่า C) → 5.3 ข่าวตัดออก (คนเปิดดูและปล่อยต่อได้)
             └ พักงาน (จัดระดับไม่ได้ / งานพัง) → 5.2 พักงาน
กันซ้ำ: เหลือแค่ถังจำ 5.0 (ลิงก์ตรง / หัวข่าวคล้าย 85%) · คุณBig 9 ธ.ค. ทาง 2 ตัดการกันซ้ำชั้น AI ออกจากกล่องนี้
(เดิม 4 ธ.ค.: AI เทียบกับ Note "ข่าวที่ส่งต่อแล้ว · New Value" แล้วส่งทาง "ซ้ำ") · กล่องนี้ไม่อ่าน/ไม่เขียน Note นั้นแล้ว
· ทางออก "ซ้ำ" ยังอยู่บน ANVIL ได้ แต่กติกาไม่ส่งไปทางนั้นและไม่บังคับให้มี · ไม่ต้องตั้งทำทีละงานเพื่อกันซ้ำแล้ว
ความเป็นกระแส (คุณBig 9 ธ.ค. ทาง ก): AI วัดจากหลักฐานในข่าว + รายการ "เรื่องที่ตลาดตามเสมอ" ในคู่มือ ไม่อ้าง Note
"คะแนนเทรนด์" ของ 3.1 แล้ว (รายการของ 3.1 บาง: Fed / CPI / ทอง ไม่ผ่านเกณฑ์คะแนน ทำให้ 192/201 ข่าวได้ "ต่ำ")
· กล่องนี้ไม่อ่าน Note ไหนแล้วนอกจาก "ตลาด · New Value" (ไม่บังคับ) · ตัดช่อง เทรนด์ที่เกี่ยว
ตั้งกล่องบน ANVIL: on_fail = พักงาน · ทางออกที่ต้องมี ส่งต่อ ตัดออก พักงาน

ANVIL รัน `python ประเมินข่าว.rules.py before|after <โฟลเดอร์งาน>`
before: หาไฟล์ข่าว .md 1 ไฟล์ในขาเข้า แล้วบอก AI ว่าผู้อ่านของเว็บคือใคร มีตลาดอะไรให้เลือก และตอนนี้กี่โมง
ตลาดที่ได้ผล (คุณBig 9 ธ.ค. ทาง ก · แทน "ผู้อ่านตามหัวข้อ" ของ 4 ธ.ค.): ผู้อ่านคงที่ = READER (นักลงทุนและเทรดเดอร์ทั่วโลก)
        AI ไม่เลือกกลุ่มคนแล้ว แต่ตอบว่า "ตลาดไหนขยับ": ตลาดหลัก 1 ตลาด (หรือ NO_MARKET) + ตลาดอื่นที่ได้ผล
        จากรายชื่อใน Note "ตลาด · New Value" (แปะแบบ code · ไม่แปะ = DEFAULT_MARKETS) · เหตุ: กลุ่มสำรอง "นักลงทุนไทยทั่วไป"
        ทำให้ข่าวระดับโลกตกเยอะ (รัน 9 ธ.ค.: 43/52 ข่าวในกลุ่มนี้ตัดออก)
        · ไม่บังคับในกติกา (คู่มือบอกเท่านั้น) · log จดไว้นับ: "⚠ S ตลาดอื่นไม่ถึง 2" และ "⚠ ไม่มีตลาดได้ผลแต่ระดับ …"
        รอบ 4 แก้ 1 (คุณBig 9 ธ.ค.): เพิ่มตลาด โบรกเกอร์และกฎการเทรด · การเงินในประเทศ · ดีลและการลงทุนนอกตลาด
        · ช่อง ประเทศที่เกี่ยว (ชื่อประเทศ หรือ "ทั่วโลก") ทุกข่าว → ป้ายและ values["ประเทศ"]
        · บังคับ (ให้ AI ตอบใหม่): ตลาดใน MARKET_CAP ระดับไม่เกินที่ตั้ง (ดีลนอกตลาด ≤ B) · ตลาดใน NEEDS_COUNTRY ห้ามตอบ "ทั่วโลก"
after:  ตรวจคำตอบ แล้วกติกาตัดสินทางจากระดับ (ไม่ใช่ port ที่ AI ขอ) · เขียนป้ายใหม่ในหัวไฟล์ข่าว
        (แทนป้าย 2 บรรทัดของ 3.2 · เนื้อข่าวไม่ถูกแตะ) · ไฟล์อื่นในชิ้นงานคัดลอกตรงทุกไบต์
        · values เดิมทุกช่อง (url / title ที่ถังจำใช้) + ช่อง "nv" ให้ตู้เอกสารเรียงคิว:
          S → "NVS" · A → "NVA" · อื่น → "" (ตู้ตั้ง field = nv และ Note ลำดับมี "1 ระดับ S: NVS" "2 ระดับ A: NVA"
          ข่าวที่ไม่ตรงเรื่องไหนไปท้ายคิว = ไม่ติดเทรนด์ท้ายคิว ตามที่คุณBig ตกลง)
คำตอบผิด = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดตรงไหน · ขาเข้าผิด = หยุด ไม่เรียก AI
ต้องตั้งกล่องบน ANVIL: ทางของงานพัง (on_fail) = พักงาน (CC M2) ไม่งั้นงานพังค้างแดง ไม่ไหลไป 5.2
หมายเหตุ (CC O1): ไฟล์ข่าวเขียนผ่าน "text" → worker เขียนทั้งไฟล์เป็นปลายบรรทัด Windows (CRLF) และไม่มี BOM
  (เฝ้า 2 อ่านด้วย read_text จึงไม่กระทบ) · ไฟล์อื่นคัดลอกตรงทุกไบต์
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ---- ค่าที่ตั้งได้ (ตั้งที่นี่ที่เดียว) ---------------------------------------------------------------------------
# คุณBig 9 ธ.ค. (ทาง ก): ผู้อ่านของเว็บมีแบบเดียว · AI ตอบว่าตลาดไหนขยับ ไม่เลือกกลุ่มคน · ไม่มีตลาดไหนผูกกับประเทศเดียว
READER = "นักลงทุนและเทรดเดอร์ทั่วโลก"     # ผู้อ่านของเว็บ (คงที่ ไม่ให้ AI เลือก)
MARKET_NOTE = "ตลาด · New Value"         # Note แปะแบบให้โปรแกรมอ่าน (code) บรรทัดละตลาด "- ชื่อตลาด — สิ่งที่อยู่ในตลาดนี้"
DEFAULT_MARKETS = [                     # ใช้เมื่อไม่ได้แปะ Note หรือ Note ไม่มีตลาด
    ("ทองคำ", "XAUUSD ทองแท่ง โลหะมีค่า"),
    ("ค่าเงิน FX", "ดอลลาร์ ยูโร เยน หยวน บาท และคู่เงินหลัก"),
    ("น้ำมันและพลังงาน", "น้ำมันดิบ ก๊าซ และหุ้นหรือสัญญาพลังงาน"),
    ("หุ้นสหรัฐฯ และดัชนีโลก", "หุ้นรายตัวสหรัฐฯ S&P 500 Nasdaq Dow หุ้นยุโรป และบริษัทข้ามชาติ"),
    ("หุ้นเอเชีย", "หุ้นและดัชนีญี่ปุ่น จีน ฮ่องกง เกาหลี ไต้หวัน ไทย และเอเชียอื่น"),
    ("คริปโต", "บิตคอยน์ อีเธอเรียม เหรียญดิจิทัล กระดานเทรดคริปโต"),
    ("ดอกเบี้ยและพันธบัตร", "ดอกเบี้ยนโยบายของธนาคารกลาง บอนด์ยีลด์ พันธบัตรรัฐบาล"),
    ("สินค้าโภคภัณฑ์อื่น", "โลหะอุตสาหกรรม สินค้าเกษตร"),
    ("โบรกเกอร์และกฎการเทรด", "ใบอนุญาตโบรกเกอร์ กฎของผู้กำกับดูแล Prop firm แพลตฟอร์มเทรด"),
    ("การเงินในประเทศ", "ดอกเบี้ยเงินฝากและเงินกู้ ภาษี มาตรการรัฐ ค่าครองชีพ ของประเทศที่ข่าวพูดถึง"),
    ("ดีลและการลงทุนนอกตลาด", "ซื้อกิจการหรือถือหุ้นบริษัทที่ไม่ได้จดทะเบียน กองทุนรัฐ นักลงทุนรายใหญ่"),
]
DEAL_MARKET = "ดีลและการลงทุนนอกตลาด"
MARKET_CAP = {DEAL_MARKET: "B"}           # คุณBig 9 ธ.ค. ทาง ก: ดีลนอกตลาดได้สูงสุด B (ไม่แซงข่าวที่ตลาดขยับจริง)
NEEDS_COUNTRY = ("การเงินในประเทศ",)      # ตลาดที่ต้องบอกประเทศ (ห้ามตอบ "ทั่วโลก")
WORLD = "ทั่วโลก"                          # ช่อง ประเทศที่เกี่ยว เมื่อข่าวไม่ได้เป็นของประเทศเดียว
NO_MARKET = "ไม่มีตลาดไหนได้ผล"           # ตอบได้ในช่อง ตลาดหลัก เมื่อข่าวไม่ทำให้ตลาดไหนได้ผลทั้ง 3 แบบ ก ข ค (ไม่ต้องฝืนเลือก)
MARKETS_MAX = 30                        # ตลาดใน Note ที่ใช้สูงสุด
SEND_LEVELS = ("S", "A", "B")           # คุณBig 4 ธ.ค.: ส่งต่อตั้งแต่ B · C ลงไปตัดออก
HOT_LEVELS = ("S", "A")                 # ติดเทรนด์ = หัวคิว
QUEUE_FIELD = "nv"                      # ช่องใน values ที่ 🗂 ตู้เอกสาร ค้นคำ (ตั้งตู้: field = nv)
QUEUE_WORD = {"S": "NVS", "A": "NVA"}   # คำที่ Note ลำดับของตู้ใช้ ("1 ระดับ S: NVS" / "2 ระดับ A: NVA")
# ---------------------------------------------------------------------------------------------------------------

VALUES = ["ผลกระทบ", "ความทันเวลา", "ความโดดเด่น", "ความขัดแย้ง", "ความไม่คาดคิด", "ความสนใจของคน", "ความเป็นกระแส"]
LEVELS = ["S", "A", "B", "C", "ต่ำกว่า C", "จัดระดับไม่ได้"]
GRADES = ["สูง", "ปานกลาง", "ต่ำ", "ประเมินไม่ได้"]
PORT_SEND, PORT_CUT, PORT_HOLD = "ส่งต่อ", "ตัดออก", "พักงาน"
TH = timezone(timedelta(hours=7))

# ป้ายในหัวไฟล์ · 2 บรรทัดแรกชื่อเดียวกับของ 3.2 (เขียนทับ) · 3 บรรทัดหลังของกล่องนี้ (ตลาด / ประเมิน / คุณค่าข่าว)
L1, L2 = "- เทรนด์: ", "- สาเหตุการติดเทรนด์: "
L3, L4, L5 = "- ประเมิน New Value: ", "- คุณค่าข่าว: ", "- ตลาดที่ได้ผล: "
OLD_L5 = "- ผู้อ่านเป้าหมาย: "              # ป้ายของรุ่น 4 ธ.ค. · ข่าวที่ผ่านกล่องนี้มาก่อนแล้ว ลบทิ้งให้เหลือป้ายใหม่ชุดเดียว
OURS = (L1, L2, L3, L4, L5, OLD_L5)
HOT, COLD = "🔥 ติดเทรนด์", "ไม่ติดเทรนด์"

LINK = re.compile(r"https?://|www\.", re.I)
MARKS = re.compile(r"[`<>{}\[\]|\*_#~]")


def write(job: Path, name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


class Stop(Exception):
    def __init__(self, why: str, retry: bool):
        super().__init__(why)
        self.why, self.retry = why, retry


def one_line(s, limit=400) -> str:
    """ข้อความบรรทัดเดียว ไม่มีเครื่องหมาย markdown (ข้อความจาก AI ลงหัวไฟล์ที่ AI กล่องหลังอ่าน)"""
    return " ".join(MARKS.sub("", str(s or "")).split())[:limit]


# ---- Note "ตลาด · New Value" --------------------------------------------------------------------------------------
ITEM = re.compile(r"^\s*(?:[-*•]|\d{1,3}[.)])\s+(.+)$")               # "- " "* " "• " "1. " "1) "
ITEM_SPLIT = re.compile(r"\s*[—–]\s*|\s+-\s+|\s*[:：]\s*")            # CC R3-S1: — – " - " : แยกชื่อกับคำอธิบาย


def read_markets(text: str) -> list[tuple[str, str]]:
    """บรรทัดรายการ "- ชื่อตลาด — คำอธิบาย" (หรือ "- ชื่อตลาด") → [(ชื่อ, คำอธิบาย)]
    · ขีดยาว ขีดกลาง " - " หรือ ":" ใช้แยกได้ · รายการแบบ * • 1. ก็นับ · บรรทัดหมายเหตุ / หัวข้อ / ข้อความธรรมดาไม่นับ
    · ชื่อ NO_MARKET ไม่นับเป็นตลาด (กติกาใส่ให้เองเสมอ)"""
    out, seen = [], set()
    for ln in (text or "").splitlines():
        m = ITEM.match(ln)
        if not m:
            continue
        name, desc = (ITEM_SPLIT.split(m.group(1), maxsplit=1) + [""])[:2]
        name = one_line(name, 60)
        if name.startswith("หมายเหตุ") or name == NO_MARKET:
            continue
        if name and name not in seen:
            seen.add(name)
            out.append((name, one_line(desc, 200)))
        if len(out) >= MARKETS_MAX:
            break
    return out


def note_markets(job: Path) -> tuple[list[tuple[str, str]], str]:
    """(ตลาด, ที่มา) · ไม่ได้แปะ Note / Note ไม่มีตลาด = รายชื่อตั้งต้นในกติกา"""
    try:
        pj = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
        note = (pj.get("notes") or {}).get(MARKET_NOTE)
        if isinstance(note, dict) and note.get("file"):
            got = read_markets((job / note["file"]).read_text(encoding="utf-8-sig", errors="replace"))
            if got:
                return got, f"Note \"{MARKET_NOTE}\""
            print(f"⚠ Note \"{MARKET_NOTE}\" ไม่มีบรรทัดตลาดที่อ่านได้ (เขียนบรรทัดละ \"- ชื่อตลาด — คำอธิบาย\") · ใช้รายชื่อตั้งต้นในกติกา")
    except (OSError, ValueError, AttributeError):
        pass
    return list(DEFAULT_MARKETS), "รายชื่อตั้งต้นในกติกา"


# ---- ชิ้นงานขาเข้า --------------------------------------------------------------------------------------------
def is_anvil_data(path: str) -> bool:
    """บันทึกของ ANVIL (_data-N.json) อยู่ชั้น in/<พอร์ต>/ เท่านั้น · ไฟล์ชื่อนี้ที่อยู่ในโฟลเดอร์ของชิ้นงานเป็นของข่าว (CC O3)"""
    return len(Path(path).parts) == 3 and bool(re.fullmatch(r"_data(-\d+)?b?\.json", Path(path).name))


def is_record(path: str) -> bool:
    """ไม่ส่งต่อ: บันทึกของ ANVIL และ *.values.json (worker ไม่รับชื่อนี้ในผลของแบบฟอร์ม)"""
    return is_anvil_data(path) or path.endswith(".values.json")


def read_piece(job: Path, info: dict) -> dict:
    """{news, files, values, folder, md} · news = พาธไฟล์ข่าว (ตามที่ worker ให้) · files = ไฟล์อื่นที่ส่งต่อ"""
    inputs = [p for p in info.get("inputs") or [] if isinstance(p, str)]
    values, folder = {}, ""
    for p in inputs:
        if is_anvil_data(p):
            try:
                d = json.loads((job / p).read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                raise Stop(f"{Path(p).name} ในขาเข้าไม่ใช่ JSON ที่อ่านได้", False)
            if isinstance(d, dict):
                if isinstance(d.get("values"), dict) and not values:
                    values = dict(d["values"])
                if isinstance(d.get("folder"), str) and d["folder"].strip() and not folder:
                    folder = d["folder"].strip()
    files = [p for p in inputs if not is_record(p)]
    news = [p for p in files if p.lower().endswith(".md") and not Path(p).name.startswith("_")]
    if len(news) != 1:
        raise Stop(f"ขาเข้าต้องมีไฟล์ข่าว .md 1 ไฟล์ (ได้ {len(news)}: {', '.join(Path(p).name for p in news[:5]) or 'ไม่มี'})"
                   " · กล่องนี้ประเมินทีละข่าว", False)
    if not folder and len(files) > 1:
        raise Stop(f"ชิ้นงานมีหลายไฟล์ ({len(files)}) แต่ไม่ได้มาเป็นโฟลเดอร์ · ส่งต่อแบบเดิมไม่ได้", False)
    try:
        md = (job / news[0]).read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError):
        raise Stop(f"อ่านไฟล์ข่าว {Path(news[0]).name} เป็นข้อความ UTF-8 ไม่ได้", False)
    return {"news": news[0], "files": files, "values": values, "folder": folder, "md": md}


def field(md: str, label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:[ \t]*(.*)$", md, re.M)
    return m.group(1).strip() if m else ""


def title_of(md: str, values: dict) -> str:
    t = values.get("title")
    if isinstance(t, str) and t.strip():
        return " ".join(t.split())
    t = field(md, "หัวข้อข่าว")
    if t:
        return t
    h = re.search(r"^# (.+)$", md, re.M)
    return h.group(1).split(" — ", 1)[-1].strip() if h else ""


def has_body(md: str) -> bool:
    i = md.find("## เนื้อข่าว")
    if i < 0:
        return False
    body = [x for x in md[i + len("## เนื้อข่าว"):].splitlines()
            if x.strip() and not x.startswith("คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม")]
    return bool(body)


def rel_out(path: str) -> str:
    """in/<พอร์ต>/<ส่วนที่เหลือ> → <ส่วนที่เหลือ> (ชิ้นที่มาเป็นโฟลเดอร์ ไฟล์ข้างในมาโดยไม่มีชื่อโฟลเดอร์)"""
    parts = Path(path).parts
    return Path(*parts[2:]).as_posix() if len(parts) > 2 else Path(path).name


# ---- รหัสข่าว (ส่งต่อใน values) -------------------------------------------------------------------------------------
def news_link(md: str, values: dict) -> str:
    u = values.get("url")
    return (u.strip() if isinstance(u, str) and u.strip() else field(md, "ลิงก์ต้นทาง").strip("<> "))


def news_code(md: str, values: dict) -> str:
    """รหัสข่าว = 10 ตัวแรกของ sha256 ของลิงก์ข่าว (แบบกรุ๊ป 4) · ไม่มีลิงก์ใช้หัวข่าวแทน"""
    import hashlib
    key = news_link(md, values) or "title:" + title_of(md, values)
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:10]


# ---- หัวไฟล์ (แบบเดียวกับ 3.2 ติดป้ายเทรนด์: put_label / head_end) ----------------------------------------------
def head_end(lines: list[str]) -> int:
    n, bullets = 0, False
    for line in lines:
        t = line.rstrip("\r\n")
        if t.startswith("## "):
            break
        if t.startswith("- "):
            bullets = True
        elif bullets or not (t == "" or t.startswith("# ")):
            break
        n += 1
    return n


def put_label(md: str, new: list[str]) -> str:
    """md ที่มีบรรทัดป้ายของเราในหัวไฟล์: แทนที่ป้ายเดิม (ของ 3.2 / ของรอบก่อน) ที่ตำแหน่งเดิม ถ้าไม่มีวางใต้ "- แท็ก:"
    หรือใต้บรรทัด "- …" สุดท้ายของหัวไฟล์ · ไม่แตะอะไรนอกหัวไฟล์ (เนื้อข่าว) · ปลายบรรทัดเป็น \\n"""
    lines = md.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    end = head_end([x + "\n" for x in lines])
    head, rest = lines[:end], lines[end:]
    at = next((i for i, x in enumerate(head) if x.startswith(OURS)), None)
    head = [x for x in head if not x.startswith(OURS)]
    if at is None:
        at = next((i + 1 for i, x in enumerate(head) if x.startswith("- แท็ก:")), None)
    if at is None:
        bullets = [i for i, x in enumerate(head) if x.startswith("- ")]
        titles = [i for i, x in enumerate(head) if x.startswith("# ")]
        at = bullets[-1] + 1 if bullets else titles[0] + 1 if titles else 0
    if at == 0 and lines and lines[0].strip():
        new = new + [""]
    head[at:at] = new
    return "\n".join(head + rest)


# ---- before -------------------------------------------------------------------------------------------------
def before(job: Path, info: dict) -> dict:
    piece = read_piece(job, info)
    md, values = piece["md"], piece["values"]
    title = title_of(md, values)
    if not title:
        raise Stop("หาหัวข่าวไม่เจอ (ไม่มีช่อง title ที่ติดมากับชิ้นงาน ไม่มี \"- หัวข้อข่าว:\" และไม่มีบรรทัด \"# …\")", False)
    now = datetime.now(TH)
    code = news_code(md, values)
    body = has_body(md)
    markets, source = note_markets(job)
    prompt = "\n".join([
        "ข้อมูลจากกติกาของกล่อง (ใช้ประกอบคู่มือ):",
        f"- ผู้อ่านของเว็บ: {READER} (คงที่ ไม่ต้องเลือก)",
        f"- ตลาด (จาก{source}) · ช่อง ตลาดหลัก และ ตลาดอื่นที่ได้ผล ใช้ชื่อตลาดตามนี้ทุกตัวอักษร:",
        *[f"  - {n}" + (f" — {d}" if d else "") for n, d in markets],
        f"  (ข่าวที่ไม่ทำให้ตลาดไหนขยับ ไม่เปลี่ยนกฎ เงื่อนไข หรือทางเลือกของคนลงทุนในตลาดไหน และไม่ใช่ข้อมูลที่คนเทรดตลาดไหนใช้ตัดสินใจ (กลุ่ม ค1–ค7 ในคู่มือ): ตอบ ตลาดหลัก เป็น \"{NO_MARKET}\" และ ตลาดอื่นที่ได้ผล เป็น [])",
        *[f"  (ตลาดหลัก \"{m}\" ได้ระดับสูงสุด {c})" for m, c in MARKET_CAP.items() if m in {n for n, _ in markets}],
        f"- ประเทศที่เกี่ยว: ชื่อประเทศที่ข่าวเป็นเรื่องของ (ภาษาไทย ชื่อสั้นที่ใช้ทั่วไป) หรือ \"{WORLD}\" ถ้าไม่ใช่ของประเทศเดียว",
        f"- เวลาตอนนี้ (เวลาไทย): {now:%Y-%m-%d %H:%M}",
        f"- เวลาของข่าวตามไฟล์: {one_line(field(md, 'เวลา'), 80) or 'ไม่มี'}",  # CC O2
        "- ไฟล์นี้" + ("มีเนื้อข่าว" if body else "ไม่มีเนื้อข่าว มีแค่หัวข่าวและรายละเอียดหัวไฟล์ ให้ประเมินจากเท่าที่มี"),
    ])
    print(f"ข่าว {Path(piece['news']).name} [{code}] · หัวข่าว: {title[:80]} · เนื้อข่าว: {'มี' if body else 'ไม่มี'} · "
          f"ตลาด {len(markets)} ({source}: {', '.join(n for n, _ in markets)})")
    return {"attach": [piece["news"]], "prompt": prompt}


# ---- after --------------------------------------------------------------------------------------------------
def check_answer(answer, markets: list[str]) -> tuple[dict, str]:
    """(record ที่สะอาด, port ที่ AI ขอ) หรือ Stop(retry) พร้อมทุกจุดที่ผิด"""
    r = answer.get("record") if isinstance(answer, dict) else None
    asked = answer.get("port") if isinstance(answer, dict) else None
    if not isinstance(r, dict):
        raise Stop("คำตอบต้องมี record เป็นแบบฟอร์มตาม schema", True)
    problems = []
    if asked not in (PORT_SEND, PORT_CUT):
        problems.append(f"port ต้องเป็น \"{PORT_SEND}\" หรือ \"{PORT_CUT}\" (ได้ {asked!r})")

    def text(label, v, lo, hi):
        s = " ".join(v.split()) if isinstance(v, str) else ""
        if not lo <= len(s) <= hi:
            problems.append(f"{label} ต้องเป็นข้อความบรรทัดเดียว ยาว {lo}–{hi} ตัวอักษร")
        elif LINK.search(s):
            problems.append(f"{label} มีลิงก์ · ห้ามใส่ลิงก์")
        return s

    clean = {"เรื่องโดยย่อ": text("เรื่องโดยย่อ", r.get("เรื่องโดยย่อ"), 10, 400)}
    # ---- ตลาดที่ได้ผล (คุณBig 9 ธ.ค. ทาง ก) ----
    main = " ".join(r.get("ตลาดหลัก").split()) if isinstance(r.get("ตลาดหลัก"), str) else ""
    if main not in markets and main != NO_MARKET:
        problems.append(f"ตลาดหลัก ต้องเป็นชื่อตลาดจากรายการทุกตัวอักษร: {', '.join(markets)} หรือ \"{NO_MARKET}\" (ได้ {main!r})")
    clean["ตลาดหลัก"] = main
    clean["เหตุผลตลาด"] = text("เหตุผลตลาด", r.get("เหตุผลตลาด"), 4, 300)
    others = r.get("ตลาดอื่นที่ได้ผล")
    if not isinstance(others, list) or not all(isinstance(x, str) for x in others):
        problems.append("ตลาดอื่นที่ได้ผล ต้องเป็นรายการชื่อตลาด ([] ถ้าไม่มีตลาดอื่น)")
        others = []
    others = [" ".join(x.split()) for x in others]
    bad = [x for x in others if x not in markets]
    if bad:
        problems.append(f"ตลาดอื่นที่ได้ผล มีชื่อที่ไม่อยู่ในรายการตลาด: {', '.join(bad[:5]) or '(ว่าง)'}")
    if main and main in others:
        problems.append("ตลาดอื่นที่ได้ผล ห้ามมีตลาดเดียวกับตลาดหลัก")
    if main == NO_MARKET and others:
        problems.append(f"ตลาดหลัก เป็น \"{NO_MARKET}\" แต่ใส่ตลาดอื่นที่ได้ผล · ถ้ามีตลาดได้ผล ให้ใส่ตลาดที่ได้ผลตรงที่สุดเป็นตลาดหลัก")
    clean["ตลาดอื่นที่ได้ผล"] = [g for g in markets if g in set(others) and g != main]
    country = text("ประเทศที่เกี่ยว", r.get("ประเทศที่เกี่ยว"), 2, 60)
    if main in NEEDS_COUNTRY and main in markets and country == WORLD:
        problems.append(f"ตลาดหลัก \"{main}\" ต้องบอกประเทศใน ประเทศที่เกี่ยว ไม่ใช่ \"{WORLD}\"")
    clean["ประเทศที่เกี่ยว"] = country
    vals = r.get("คุณค่าข่าว")
    if not isinstance(vals, dict):
        problems.append(f"คุณค่าข่าว ต้องเป็นแบบฟอร์มที่มีครบ {len(VALUES)} ข้อ")
        vals = {}
    extra = [k for k in vals if k not in VALUES]
    if extra:
        problems.append(f"คุณค่าข่าวมีข้อที่ไม่รู้จัก: {', '.join(map(str, extra))} (มีได้แค่ {', '.join(VALUES)})")
    clean["คุณค่าข่าว"] = {}
    for v in VALUES:
        item = vals.get(v)
        if not isinstance(item, dict):
            problems.append(f"คุณค่าข่าวขาดข้อ {v}")
            continue
        g = item.get("ระดับ")
        if g not in GRADES:
            problems.append(f"{v}: ระดับต้องเป็น {' / '.join(GRADES)} (ได้ {g!r})")
            continue
        clean["คุณค่าข่าว"][v] = {"ระดับ": g, "เหตุผล": text(f"เหตุผลข้อ {v}", item.get("เหตุผล"), 4, 300)}
    top = r.get("ข้อที่เด่น")
    if not isinstance(top, list) or len(top) > 2 or not all(x in VALUES for x in top):
        problems.append(f"ข้อที่เด่น ต้องเป็นรายการ 0–2 ข้อ จากชื่อ {', '.join(VALUES)}")
        top = []
    clean["ข้อที่เด่น"] = list(dict.fromkeys(top))
    level = r.get("ระดับ")
    if level not in LEVELS:
        problems.append(f"ระดับ ต้องเป็น {' / '.join(LEVELS)} (ได้ {level!r})")
    clean["ระดับ"] = level
    cap = MARKET_CAP.get(main) if main in markets else None
    if cap and level in LEVELS and LEVELS.index(level) < LEVELS.index(cap):
        problems.append(f"ตลาดหลัก \"{main}\" ได้ระดับสูงสุด {cap} (ได้ {level}) · ถ้ามีตลาดอื่นขยับจริง ให้ใช้ตลาดนั้นเป็นตลาดหลัก")
    clean["เหตุผลระดับ"] = text("เหตุผลระดับ", r.get("เหตุผลระดับ"), 10, 400)
    if problems:
        raise Stop(" · ".join(problems), True)
    return clean, asked


def labels(rec: dict) -> list[str]:
    level = rec["ระดับ"]
    if level in HOT_LEVELS:
        first = f"{L1}{HOT} · ระดับ {level}"
        why = f"{L2}{one_line(rec['เหตุผลระดับ'])}"
    elif level == "จัดระดับไม่ได้":
        first, why = f"{L1}⚠ จัดระดับไม่ได้", f"{L2}{one_line(rec['เหตุผลระดับ'])}"
    else:
        first, why = f"{L1}{COLD} · ระดับ {level}", f"{L2}{COLD}"
    top = ", ".join(rec["ข้อที่เด่น"]) or "ไม่มีข้อเด่น"
    # ข่าวติดเทรนด์มีเหตุผลอยู่บรรทัดสาเหตุแล้ว ไม่เขียนซ้ำ
    third = f"{L3}ระดับ {level} · ข้อเด่น: {top}" + ("" if level in HOT_LEVELS else f" · {one_line(rec['เหตุผลระดับ'])}")
    fourth = L4 + " · ".join(f"{v} {rec['คุณค่าข่าว'][v]['ระดับ']}" for v in VALUES)
    market = (f"{L5}{rec['ตลาดหลัก']}"
              + (f" (ขยับด้วย: {', '.join(rec['ตลาดอื่นที่ได้ผล'])})" if rec["ตลาดอื่นที่ได้ผล"] else "")
              + f" · ประเทศ: {one_line(rec['ประเทศที่เกี่ยว'], 60)}"
              + f" · {one_line(rec['เหตุผลตลาด'], 300)}")
    return [first, why, market, third, fourth]


def decide(level: str) -> str:
    if level in SEND_LEVELS:
        return PORT_SEND
    if level == "จัดระดับไม่ได้":
        return PORT_HOLD
    return PORT_CUT


def after(job: Path, info: dict) -> dict:
    piece = read_piece(job, info)
    try:
        answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        raise Stop("คำตอบไม่ใช่ JSON", True)
    code = news_code(piece["md"], piece["values"])
    markets = [n for n, _ in note_markets(job)[0]]
    rec, asked = check_answer(answer, markets)
    port = decide(rec["ระดับ"])
    md = put_label(piece["md"], labels(rec))
    prefix = f"{piece['folder']}/" if piece["folder"] else ""
    news_name = prefix + rel_out(piece["news"])
    out = [{"name": news_name, "text": md}]  # ไฟล์ข่าวต้องมาก่อน: worker วาง values ข้างชื่อแรก
    out += [{"name": prefix + rel_out(p), "from": p} for p in piece["files"] if p != piece["news"]]
    values = dict(piece["values"])
    if not str(values.get("title") or "").strip():
        values["title"] = title_of(piece["md"], {})  # ถังจำ / ตู้เดิมใช้ช่องนี้
    values[QUEUE_FIELD] = QUEUE_WORD.get(rec["ระดับ"], "")
    values["ระดับข่าว"] = rec["ระดับ"]
    values["รหัสข่าว"] = code
    values["ตลาด"] = rec["ตลาดหลัก"]
    values["ประเทศ"] = rec["ประเทศที่เกี่ยว"]
    values["ผู้อ่าน"] = READER  # ช่องเดิมของรุ่น 4 ธ.ค. คงไว้ (เผื่อมีที่อ่าน) · ค่าคงที่แล้ว
    print(f"{Path(piece['news']).name} [{code}]: ระดับ {rec['ระดับ']} → {port} · AI ขอ {asked} · "
          f"ตลาด: {rec['ตลาดหลัก']} (+{len(rec['ตลาดอื่นที่ได้ผล'])} ตลาด) · ประเทศ: {rec['ประเทศที่เกี่ยว']} · "
          f"เด่น: {', '.join(rec['ข้อที่เด่น']) or '-'} · กระแส: {rec['คุณค่าข่าว']['ความเป็นกระแส']['ระดับ']}"
          # ไม่บังคับในกติกา · จดไว้ให้นับหลังรัน แล้วค่อยตัดสินใจว่าจะบังคับไหม (คุณBig 4 ธ.ค. / 9 ธ.ค.)
          + (" · ⚠ S ตลาดอื่นไม่ถึง 2" if rec["ระดับ"] == "S" and len(rec["ตลาดอื่นที่ได้ผล"]) < 2 else "")
          + (f" · ⚠ ไม่มีตลาดได้ผลแต่ระดับ {rec['ระดับ']}"
             if rec["ตลาดหลัก"] == NO_MARKET and rec["ระดับ"] in SEND_LEVELS else ""))
    result = {"port": port, "files": out, "values": values}
    if asked != port:
        result["note"] = f"ระดับ {rec['ระดับ']} ส่งทาง {port} ตามเกณฑ์ (ส่งต่อตั้งแต่ {SEND_LEVELS[-1]})"
    return result


def main(stage: str, job: Path) -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows console cp874: '·' และไทยบางตัวพิมพ์ไม่ได้
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    out_name = "_form_before.json" if stage == "before" else "_form_result.json"
    try:
        info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
        caps = info.get("capabilities") or {}
        if not (caps.get("form_result_folders") and caps.get("form_result_from")):
            raise Stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นเก่า ส่งชิ้นงานเป็นโฟลเดอร์หรือคัดลอกไฟล์ตรงทุกไบต์ไม่ได้ · อัปเดต ANVIL ก่อน", False)
        ports = info.get("ports_out") or []
        missing = [p for p in (PORT_SEND, PORT_CUT, PORT_HOLD) if p not in ports]
        if missing:
            raise Stop(f"กล่องนี้ต้องมีทางออกชื่อ {', '.join(missing)} (ตอนนี้มี {', '.join(ports) or 'ไม่มี'})", False)
        doc = before(job, info) if stage == "before" else after(job, info)
    except Stop as e:
        print(e.why)
        doc = {"error": e.why, "retry": e.retry}
    write(job, out_name, doc)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], Path(sys.argv[2])))
