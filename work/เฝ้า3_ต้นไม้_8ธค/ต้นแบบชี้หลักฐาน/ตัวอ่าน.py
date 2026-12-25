"""ต้นแบบตัวอ่านค่า (แผนต้นแบบชี้หลักฐาน ขั้น 0ค) · ไม่เรียก AI · ไม่แตะแล็บ

ผู้ชี้ (ในงานจริงคือ AI ตอบคำถามปิด · ขั้น 0–1 คือผม) บอกแค่ตำแหน่งและสิ่งที่เชื่อว่าเป็น:
    {"หน้า": <ไฟล์>, "บรรทัด": n, "ค่า": "3,630.69", "บทบาท": "ต่ำสุด", "สินทรัพย์": [คำ...], "วัน": "2026-12-04"}
โปรแกรมอ่านจากหน้าเอง แล้ว **รับ** (คืนค่า บทบาทที่ตรวจเจอ วันเวลาและที่มาของวัน หน่วย) หรือ **ปฏิเสธ** พร้อมเหตุผล
ห้ามเดา: หาหลักฐานของบทบาท สินทรัพย์ หรือวันไม่เจอ = ปฏิเสธ · ไม่มีชื่อเว็บ รหัสข่าว วันที่ หรือราคาที่คาดไว้ในโค้ด
คำศัพท์ข้างล่างเป็นคำทั่วไปของข่าวการเงิน (ไทย/อังกฤษ) ไม่ใช่ของเว็บใดเว็บหนึ่ง
"""
import re
from datetime import date
from pathlib import Path

ROLE = {  # บทบาทที่ผู้ชี้บอก → คำที่ต้องเจอในหัวช่อง ป้ายแถว หรือใกล้ตัวเลข
    "เปิด": ["เปิด", "open"], "ปิด": ["ปิด", "close", "closed", "closing", "last"], "สูงสุด": ["สูงสุด", "สูง", "high", "highest"],
    "ต่ำสุด": ["ต่ำสุด", "ต่ำ", "low", "lowest"], "รับซื้อ": ["รับซื้อ", "buying", "bid"], "ขายออก": ["ขายออก", "ขาย", "selling", "sold at", "sell", "ask"],
    "ราคา ณ เวลา": ["ราคา", "price", "at ", "to $", "trades at", "is at", "อยู่ที่", "spot"],
    "เดิม": ["เดิม", "from", "จาก"], "เปลี่ยน": ["change", "เปลี่ยน", "ขึ้น", "ลด", "%"],
}
NOT_PRICE = ["แนวรับ", "แนวต้าน", "support", "resistance", "pivot", "s1", "s2", "s3", "r1", "r2", "r3", "sma", "ma5", "ma10",
             "moving average", "เส้นค่าเฉลี่ย"]
FORECAST = ["could", "may ", "might", "expected", "expect", "estimat", "forecast", "target", "mark", "คาด", "อาจ", "ประมาณการ", "เป้า"]
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
TH_MONTHS = {m: i for i, m in enumerate(["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."], 1)}
TH_FULL = {m: i for i, m in enumerate(["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม",
                                       "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"], 1)}
NUM = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
TIME_GLUE = re.compile(r"(\d)(\d{2}:\d{2})")  # 3,742.5000:00 → 3,742.50 00:00 (ตัวเลขติดกับเวลา)
LABEL_GLUE = re.compile(r"([A-Za-z]{3,})(\d)")  # Pivot3,719.51 → Pivot 3,719.51 (ป้ายติดกับตัวเลข)
PREV_DAY = ["previous day", "prior-day", "prior day", "yesterday", "ปิดวันก่อน", "เมื่อวาน", "วันก่อน"]


def num(s: str) -> float:
    return float(s.replace(",", ""))


def year(y: int) -> int:
    y = y + 2000 if y < 100 else y
    return y - 543 if y > 2400 else y


def dates_in(s: str, default_year: int = 0) -> list:
    """วันที่ทุกแบบที่หาเจอในข้อความ → [date]"""
    s = re.sub(r"(?i)\b(since|ตั้งแต่|นับจาก)\s+[^,.;|]{0,30}", " ", s)
    if re.fullmatch(r"\s*[A-Za-z]{3}\s+\d{2}\s*", s):
        return []
    out, low = [], s.lower()
    for d, m, y in re.findall(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b", s):
        out.append((year(int(y)), int(m), int(d)))
    for y, m, d in re.findall(r"\b(20\d\d)-(\d{2})-(\d{2})\b", s):
        out.append((int(y), int(m), int(d)))
    for d, mo, y in re.findall(r"\b(\d{1,2})\s+([a-z]{3})[a-z]*\.?,?\s+(\d{2,4})\b", low):
        if mo in MONTHS:
            out.append((year(int(y)), MONTHS[mo], int(d)))
    for mo, d, y in re.findall(r"\b([a-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})\b", low):
        if mo in MONTHS:
            out.append((int(y), MONTHS[mo], int(d)))
    for d, mo, y in re.findall(r"(\d{1,2})\s*(" + "|".join(map(re.escape, TH_MONTHS)) + r")\s*(\d{2,4})", s):
        out.append((year(int(y)), TH_MONTHS[mo], int(d)))
    for d, mo, y in re.findall(r"(\d{1,2})\s*(" + "|".join(TH_FULL) + r")\s*(?:พ\.ศ\.\s*)?(\d{4})", s):
        out.append((year(int(y)), TH_FULL[mo], int(d)))
    for mo, d in re.findall(r"\b([a-z]{3})[a-z]*\.?\s+(\d{1,2})\b(?!,?\s*\d{4})(?!:)", low):
        if mo in MONTHS and default_year:
            out.append((default_year, MONTHS[mo], int(d)))
    res = []
    for y, m, d in out:
        try:
            res.append(date(y, m, d))
        except ValueError:
            pass
    return res


class Page:
    def __init__(self, path: Path):
        self.path = path
        self.lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        meta = {ln.split(":", 1)[0]: ln.split(":", 1)[1].strip() for ln in self.lines[:8] if ":" in ln}
        self.published = dates_in(meta.get("Published", ""))
        self.title = meta.get("Document", "") + " " + " ".join(ln for ln in self.lines[8:14] if not ln.startswith("|"))
        if not self.published:
            self.published = dates_in(self.title)
            self.published_src = "วันที่ในชื่อหน้า"
        else:
            self.published_src = "วันที่ของหน้า"

    def cells(self, i: int) -> list:
        return [c.strip() for c in self.lines[i - 1].strip().strip("|").split("|")]

    def table_of(self, i: int):
        """แถวตารางที่บรรทัด i → (หัว: list ของแถวหัว, ป้ายแถว) หรือ None ถ้าไม่ใช่แถวตาราง"""
        if not self.lines[i - 1].lstrip().startswith("|"):
            return None
        top = i
        while top > 1 and self.lines[top - 2].lstrip().startswith("|"):
            top -= 1
        self.top = top
        heads = []
        for j in range(top, i):
            cs = self.cells(j)
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cs if c):
                continue
            numeric = sum(bool(NUM.fullmatch(c.replace("฿", "").replace("$", "").replace("บาท", "").strip())) for c in cs)
            if numeric * 2 < max(1, len(cs)):  # แถวที่ตัวเลขไม่ถึงครึ่ง = แถวหัว
                heads.append(cs)
            else:
                break
        return heads


def find_value(line: str, want: str):
    """ตำแหน่งของค่าที่ผู้ชี้บอกในบรรทัด (แยกตัวเลขที่ติดกับเวลาก่อน) · ไม่เจอ = None"""
    fixed = LABEL_GLUE.sub(r"\1 \2", TIME_GLUE.sub(r"\1 \2", line))
    target = num(want)
    for m in NUM.finditer(fixed):
        try:
            if abs(num(m.group()) - target) < 1e-9:
                return fixed, m.start(), m.end()
        except ValueError:
            continue
    return None


def near(text: str, a: int, b: int, words: list, width: int = 70) -> list:
    seg = text[max(0, a - width): b + width].lower()
    return [w for w in words if w.lower() in seg]


def sentence(text: str, a: int, b: int) -> str:
    """ประโยคที่มีตัวเลข (ตัดที่ ". " หรือ "? " หรือขึ้นบรรทัดใหม่)"""
    starts = [m.end() for m in re.finditer(r"[.?!]\s+(?=[A-Z฀-๿\"'“])", text[:a])]
    s0 = starts[-1] if starts else 0
    m = re.search(r"[.?!]\s+(?=[A-Z฀-๿\"'“])", text[b:])
    return text[s0: b + (m.start() + 1 if m else len(text) - b)]


def has_word(seg: str, w: str) -> bool:
    if re.fullmatch(r"[a-z ]+", w.strip()):  # คำเต็ม ("mark" ไม่ติด "market") · คำที่ตัดท้าย เช่น estimat ให้ต่อท้ายได้
        tail = "" if w.strip() in ("estimat", "expect", "forecast") else "(?![a-z])"
        return re.search(r"(?<![a-z])" + re.escape(w.strip()) + tail, seg) is not None
    return w in seg


# ---- รอบ 2: ผูกคำบทบาทกับตัวเลข (แก้ "รับบทบาทผิด" ในประโยคหลายค่า) --------------------------------------------
# คำของบทบาทเฉพาะ (กลุ่มเปิด/ปิด/สูง/ต่ำ และกลุ่มรับซื้อ/ขายออก) · คำอังกฤษต้องเป็นคำเต็ม · "ปิด" ต้องไม่ใช่ส่วนของ "เปิด"
EXCL = {
    "เปิด": r"เปิด|(?<![a-z])open(?:ed|ing|s)?(?![a-z])",
    "ปิด": r"(?<!เ)ปิด|(?<![a-z])(?:close[sd]?|closing|last)(?![a-z])",
    "สูงสุด": r"สูงสุด|สูง|(?<![a-z])high(?:est|s)?(?![a-z])",
    "ต่ำสุด": r"ต่ำสุด|ต่ำ|(?<![a-z])low(?:est|s)?(?![a-z])",
    "รับซื้อ": r"รับซื้อ|(?<![a-z])(?:buying|bid)(?![a-z])",
    "ขายออก": r"ขายออก|(?<!รับซื้อ)ขาย|(?<![a-z])(?:selling|sold|sell|ask)(?![a-z])",
}
GROUP = {"เปิด": 0, "ปิด": 0, "สูงสุด": 0, "ต่ำสุด": 0, "รับซื้อ": 1, "ขายออก": 1}
QUICK = re.compile(r"[\s:：\-–(（)）฿$€£¥]*(?:rm|usd|thb|us\$)?[\s$฿]*", re.I)


def bind(text: str) -> dict:
    """คำบทบาทแต่ละคำผูกกับตัวเลขหนึ่งตัว: ตัวเลขที่ตามหลังทันที (คั่นแค่ช่องว่าง : ( ) สกุลเงิน) ก่อน ·
    ไม่อย่างนั้นตัวเลขที่ใกล้ที่สุดซ้ายหรือขวา (ไม่มีตัวเลขอื่นคั่น) · คืน {(เริ่ม, จบ) ของตัวเลข: {บทบาท}}"""
    low = text.lower()
    # ตัวเลขที่เป็นส่วนของวันที่หรือเวลา ไม่ใช่ค่า (December 07, 2026 · 11:00 · 04/12/2569)
    skip = set()
    mon = "|".join(MONTHS) + "|" + "|".join(map(re.escape, TH_MONTHS)) + "|" + "|".join(TH_FULL)
    for m in re.finditer(r"(?:(?:" + mon + r")[a-z]*\.?\s*\d{1,2}(?:,?\s*\d{4})?|\d{1,2}\s*(?:" + mon + r")[a-z]*\.?(?:,?\s*\d{2,4})?"
                         r"|\d{1,2}:\d{2}(?::\d{2})?|\d{1,2}/\d{1,2}/\d{2,4}|(?<![\d,.])(?:19|20|25)\d\d(?![\d,.]))", low):
        skip.add((m.start(), m.end()))
    nums = [(m.start(), m.end()) for m in NUM.finditer(text)
            if not any(a <= m.start() and m.end() <= b for a, b in skip)]
    # ส่วนของข้อความ: คำบทบาทผูกข้ามตัวคั่น | ; · • หรือจบประโยค ไม่ได้
    cuts = [m.start() for m in re.finditer(r"[|;·•]|[.?!]\s", text)]
    seg = lambda i: sum(c < i for c in cuts)  # noqa: E731
    out = {}
    for role, pat in EXCL.items():
        for m in re.finditer(pat, low):
            after = [n for n in nums if n[0] >= m.end() and seg(n[0]) == seg(m.start())]
            before = [n for n in nums if n[1] <= m.start() and seg(n[0]) == seg(m.start())]
            target = None
            if after and QUICK.fullmatch(low[m.end():after[0][0]]):
                target = after[0]
            else:
                da = after[0][0] - m.end() if after else 10 ** 9
                db = m.start() - before[-1][1] if before else 10 ** 9
                if min(da, db) < 10 ** 9:
                    target = after[0] if da <= db else before[-1]
            if target:
                # "ขึ้น 2,100 เป็น 60,950" / "jumped THB 2,100 to THB 60,950": บทบาทย้ายไปที่ค่าหลังคำว่า เป็น/to
                nxt = re.match(r"\s*(?:บาท|baht|thb|usd|ดอลลาร์)?\s*(?:to|เป็น|มาอยู่ที่|เหลือ)\s*(?:thb|usd|us\$|\$|฿)?\s*", low[target[1]:])
                verb = re.search(r"(?:jump|rose|rise|fell|fall|drop|gain|climb|up|down|by|ขึ้น|ลด|เพิ่ม|ปรับ)[a-zเ-๙]*\W*(?:thb|usd|\$|฿)?\s*$",
                                 low[max(0, target[0] - 30):target[0]])
                if nxt and verb:  # เฉพาะเมื่อค่าแรกเป็นส่วนเปลี่ยน (หลังคำว่า ขึ้น/ลด/jumped …) · "X to Y" เฉย ๆ คือช่วง ใช้ป้ายทั้งสองค่า
                    later = [n for n in nums if n[0] == target[1] + nxt.end()]
                    if later:
                        target = later[0]
                elif nxt:
                    later = [n for n in nums if n[0] == target[1] + nxt.end()]
                    if later:
                        out.setdefault(later[0], set()).add(role)
                out.setdefault(target, set()).add(role)
    return out


def when_of(pg: Page, i: int, row_label: str, seg: str = "", top: int = 0):
    """วันของค่า + ที่มา: ป้ายแถว > บรรทัดนั้น > หัวข้อสั้นเหนือขึ้นไป (≤ 3 บรรทัด) > วันที่ของหน้า
    คำว่า "วันก่อน/previous day" ใกล้ตัวเลข = ลบ 1 วันจากวันที่ได้"""
    from datetime import timedelta
    yr = pg.published[0].year if pg.published else 0
    back = 1 if any(w in seg.lower() for w in PREV_DAY) else 0
    def out(d, src):
        return (d - timedelta(days=back), src + (" −1 วัน (คำว่าวันก่อน)" if back else ""))
    # ในตาราง: วันมาจากป้ายแถว หรือหัวข้อเหนือตาราง (ไม่อ่านวันจากช่องอื่นของแถว เช่น รหัสเดือนสัญญา)
    srcs = (("ป้ายแถว", row_label),) if top else (("ป้ายแถว", row_label), ("บรรทัด", pg.lines[i - 1]))
    for src, text in srcs:
        ds = dates_in(text, yr)
        if ds:
            return (ds[0], src) if src == "ป้ายแถว" else out(ds[0], src)
    start = top or i
    for j in range(start - 1, max(0, start - 4), -1):
        t = pg.lines[j - 1].strip()
        if len(t) <= 80:
            ds = dates_in(t, yr)
            if ds:
                return out(ds[0], f"หัวข้อบรรทัด {j}")
    if pg.published:
        return out(pg.published[0], pg.published_src)
    return None, "ไม่มี"


def read(ptr: dict, root: Path, page: "Page" = None) -> dict:
    """ตรวจตำแหน่งที่ผู้ชี้บอก → {"รับ": True, ...} หรือ {"รับ": False, "เหตุ": ...} · page = หน้าที่เปิดไว้แล้ว (ไม่ต้องอ่านไฟล์ซ้ำ)"""
    pg = page or Page(root / ptr["หน้า"])
    i = ptr["บรรทัด"]
    if not 1 <= i <= len(pg.lines):
        return {"รับ": False, "เหตุ": "ไม่มีบรรทัดนี้"}
    hit = find_value(pg.lines[i - 1], str(ptr["ค่า"]))
    if not hit:
        return {"รับ": False, "เหตุ": f"ไม่พบค่า {ptr['ค่า']} ในบรรทัด {i}"}
    line, a, b = hit
    role, assets = ptr["บทบาท"], [w.lower() for w in ptr["สินทรัพย์"]]
    heads = pg.table_of(i)
    row_label, col_label, ctx = "", "", line
    if heads is None and re.fullmatch(r"[\s$฿€¥£RM]*[\d,.]+\s*(?:บาท|USD)?\s*", pg.lines[i - 1]):
        prev = [pg.lines[j - 1].strip() for j in range(i - 1, max(0, i - 4), -1) if pg.lines[j - 1].strip()]
        row_label = prev[0] if prev else ""
        line = row_label + " : " + line
        hit = find_value(line, str(ptr["ค่า"]))
        line, a, b = hit
    if heads is not None:
        cs = pg.cells(i)
        col = next((k for k, c in enumerate(cs) if find_value(c, str(ptr["ค่า"]))), None)
        row_label = cs[0]
        width = len(cs)
        # หัวช่องของคอลัมน์นี้: ใช้เฉพาะแถวหัวที่มีจำนวนช่องเท่าแถวข้อมูล (แถวหัวที่คลุมหลายช่องจับคู่ตามตำแหน่งไม่ได้)
        full = [h for h in heads if len(h) == width]
        span = [h for h in heads if len(h) != width]
        col_label = " ".join(h[col] for h in full if col is not None and col < len(h))
        role_words = [w for ws in ROLE.values() for w in ws if w.strip()]
        for h in reversed(span):  # ล่างสุดก่อน: แถวที่ใกล้ข้อมูลที่สุดชนะ
            if col is not None and col < len(h) and any(w.lower() in h[col].lower() for w in role_words):
                col_label = h[col] + " " + col_label
                break
        if col == 0:
            return {"รับ": False, "เหตุ": "ค่าอยู่ในช่องป้ายแถว"}
        if not full and not col_label and width > 2:
            return {"รับ": False, "เหตุ": "ตารางไม่มีแถวหัวที่จับคู่กับช่องได้"}
        # ตารางรายวันแบบ เปิด/สูง/ต่ำ/ปิด: ค่าในแถวต้องสอดคล้องกัน ไม่อย่างนั้นข้อมูลเสีย
        lab = [c.lower() for c in (full[-1] if full else [])]
        idx = {r: next((k for k, c in enumerate(lab) if any(w == c or c.startswith(w) for w in ROLE[r][:3])), None)
               for r in ("เปิด", "สูงสุด", "ต่ำสุด", "ปิด")}
        if all(v is not None for v in idx.values()):
            try:
                o, h, lo, c = (num(cs[idx[r]]) for r in ("เปิด", "สูงสุด", "ต่ำสุด", "ปิด"))
                if not (lo <= min(o, c) and max(o, c) <= h and h <= lo * 1.3):
                    return {"รับ": False, "เหตุ": f"แถวนี้ข้อมูลไม่สอดคล้อง (เปิด {o} สูง {h} ต่ำ {lo} ปิด {c}) ตารางเสีย"}
            except (ValueError, IndexError):
                pass
        ctx = " ".join([" ".join(" ".join(h) for h in heads), row_label, col_label])
        span_txt = " ".join(" ".join(h) for h in span)
    else:
        span_txt = ""
    low_ctx = (ctx + " " + line[max(0, a - 80): b + 80]).lower()
    # ไม่ใช่ราคา: ระดับเทคนิค หรือคำคาดการณ์
    bad = [w for w in NOT_PRICE if re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", (row_label + " " + line[max(0, a - 40): b + 10]).lower())]
    if bad and role not in ("แนวรับ", "แนวต้าน"):
        return {"รับ": False, "เหตุ": f"เป็นระดับเทคนิค ไม่ใช่ราคา ({bad[0]})"}
    sent = sentence(line, a, b).lower()
    fc = [w for w in FORECAST if has_word(sent, w)]
    if fc:
        return {"รับ": False, "เหตุ": f"เป็นคำคาดการณ์ ({fc[0]})"}
    # บทบาท: ต้องเจอคำของบทบาทในหัวช่อง/ป้ายแถว (ตาราง) หรือใกล้ตัวเลข (ประโยค)
    words = ROLE.get(role)
    if words is None:
        return {"รับ": False, "เหตุ": f"ไม่รู้จักบทบาท {role}"}
    found = [w for w in words if w.lower() in ((col_label + " " + row_label).lower() if heads is not None and col_label else
                                                  low_ctx if heads is None else (row_label + " " + col_label).lower())]
    if heads is None and (role in EXCL or role == "ราคา ณ เวลา"):
        roles = bind(line).get((a, b), set())
        if role in EXCL:
            same = {r for r in roles if GROUP[r] == GROUP[role]}
            if same != {role}:
                return {"รับ": False, "เหตุ": f"คำบทบาทที่ผูกกับตัวเลขนี้คือ {sorted(roles) or 'ไม่มี'} ไม่ใช่ '{role}' อย่างเดียว"}
            found = [role]
        elif roles & {"เปิด", "ปิด", "สูงสุด", "ต่ำสุด"}:
            return {"รับ": False, "เหตุ": f"ตัวเลขนี้มีบทบาทเฉพาะ {sorted(roles)} ไม่ใช่ราคา ณ เวลาทั่วไป"}
    if heads is not None and not col_label:  # ตาราง 2 ช่องแบบ ป้าย | ค่า
        found = [w for w in words if w.lower() in row_label.lower()]
    if not found and role == "ราคา ณ เวลา":
        before = line[max(0, a - 12):a].lower()
        found = [w for w in assets if w and w in before] or [w for w in ("per ounce", "ต่อออนซ์", "spot") if w in row_label.lower()]
    if not found:
        return {"รับ": False, "เหตุ": f"ไม่พบคำของบทบาท '{role}' ที่ช่อง/ป้ายแถว/ใกล้ตัวเลข"}
    # สินทรัพย์: ต้องเจอในแถว หัว ชื่อหน้า หรือใกล้ตัวเลข
    asset_txt = (low_ctx + " " + span_txt + " " + pg.title + " " + row_label).lower()
    if not any(w in asset_txt for w in assets):
        return {"รับ": False, "เหตุ": f"ไม่พบสินทรัพย์ {ptr['สินทรัพย์']} ที่แถว หัว ชื่อหน้า หรือใกล้ตัวเลข"}
    d, src = when_of(pg, i, row_label, line[max(0, a - 40): b + 10], pg.top if heads is not None else 0)
    if d is None:
        return {"รับ": False, "เหตุ": "หาวันของค่านี้ไม่ได้"}
    if ptr.get("วัน") and d.isoformat() != ptr["วัน"]:
        return {"รับ": False, "เหตุ": f"วันที่อ่านได้ {d} ({src}) ไม่ตรงกับที่ผู้ชี้บอก {ptr['วัน']}"}
    return {"รับ": True, "ค่า": num(line[a:b]), "บทบาท": role, "คำที่เจอ": found, "วัน": d.isoformat(), "ที่มาของวัน": src}
