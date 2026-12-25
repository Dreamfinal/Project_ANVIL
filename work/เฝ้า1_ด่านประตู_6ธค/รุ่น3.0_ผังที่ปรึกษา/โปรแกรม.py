"""ส่วนโปรแกรมของผังฉบับ 2 (ขั้น 0 · ร1 · ร2 · ร3–ร6) · 13 ธ.ค. 2569 · ไม่ใช้ AI · ยังไม่ใช่กล่องในโรงงาน

ต่างจากตัวหนังสือในผัง 2 จุด (ตั้งใจ):
1. ข่าวเข้าทีละชิ้นตามเวลา ชิ้นแรกที่เข้าเกณฑ์เปิดเรื่อง ชิ้นหลังเป็นประกอบ · ผังบางข้อเขียนเหมือนเห็นข่าวทั้งวันพร้อมกัน ("ใช้ชิ้นล่าสุด")
   แต่ 4.1ข ตัดสินทีละข่าว สิ่งที่จำได้มีแค่ทะเบียน
2. AI ชี้เลขท่อน โปรแกรมคัดข้อความเอง (แบบรุ่น 2.9) ไม่ใช่ให้ AI พิมพ์คำยก · รุ่น 2.8 ให้พิมพ์แล้วเสียโทเคนทำใหม่ 37%
ตัวเลขที่อ่านไม่ออก: ได้ผลที่น้อยกว่า (ประกอบ) และจดไว้ใน "อ่านไม่ออก" · ไม่เติมจากหัวข่าว
"""
import re
from datetime import date, datetime, timedelta

# ================= บัญชี 6 ชุด =================
REPORTS = ["BIG LOT", "สรุปปริมาณการซื้อขาย", "รายงานการซื้อขายหุ้นผ่าน NVDR", "แบบรายงานการเปลี่ยนแปลงการถือหลักทรัพย์", "แบบรายงานการถือหลักทรัพย์ของผู้บริหาร",
           "ปฏิทินหุ้น", "ปฏิทินเศรษฐกิจ", "World Economic Calendar", "กลยุทธ์การลงทุน", "ANALYST PICKS", "รายงานหุ้นถูกชอร์ตเซล", "โบรกเกอร์มาร์เก็ตแชร์",
           "สรุปข่าวต่างประเทศวันนี้", "TFEX สรุป"]
FOREIGN = r"(?!\s*(?:สหรัฐ|อังกฤษ|ญี่ปุ่น|จีน|ออสเตรเลีย|เยอรมนี|ฝรั่งเศส|เกาหลี|อินเดีย|สิงคโปร์|มาเลเซีย|เวียดนาม))"
# รายงานตัวเลขประจำวัน (คุณTop 13 ธ.ค.: เอาออก) = บัญชีข้างบน ยกเว้นสรุปข่าวต่างประเทศซึ่งเป็นข่าวรวม ไม่ใช่ตัวเลข
DAILY = [r for r in REPORTS if r != "สรุปข่าวต่างประเทศวันนี้"] + ["อัตราดอกเบี้ยเงินฝากของธนาคารพาณิชย์", "อัตราดอกเบี้ยเงินกู้ของธนาคารพาณิชย์", "IPO Fund"]
DAILY_MARK = re.compile(r"ประจำวันที่|วันที่\s*\d|วันนี้|เช้านี้|รอบเช้า|รอบบ่าย|รายสัปดาห์|รายกลุ่ม|\d{1,2}\s*(?:ม\.ค|ก\.พ|มี\.ค|เม\.ย|พ\.ค|มิ\.ย|ก\.ค|ส\.ค|ก\.ย|ต\.ค|พ\.ย|ธ\.ค)")
AGENCY = re.compile(r"ธปท\.|แบงก์ชาติ(?!อังกฤษ|ญี่ปุ่น)|ธนาคารแห่งประเทศไทย|กระทรวงการคลัง" + FOREIGN + r"|สศค\.|ครม\.|คณะรัฐมนตรี(?!ญี่ปุ่น|อิสราเอล)|ก\.ล\.ต\.|ตลท\.|กนอ\.|บีโอไอ|BOI\b"
                    r"|(?<!ธนาคาร)พาณิชย์" + FOREIGN + r"|กบน\.|กกพ\.|สรรพากร|ประกันสังคม|ธนาคารโลก")
# กิจการที่คนไทยใช้เกินล้านราย · ร่าง 13 ธ.ค. ตั้งจากประเภทกิจการ (ธนาคารใหญ่ ค่ายมือถือ สาธารณูปโภค ขนส่งมวลชน ร้านค้าทั่วประเทศ แพลตฟอร์มที่ใช้ทั่วไป)
# ล็อกก่อนรัน ไม่ได้เลือกตามข่าว 119 ชิ้น · ยังไม่ได้ตรวจจำนวนผู้ใช้ทีละชื่อ คุณTopต้องดูก่อนใช้จริง · ชื่อที่ไม่อยู่ = กลุ่มแคบ
MILLION = {
    "ธนาคาร": ["กรุงไทย", "KTB", "กสิกรไทย", "KBANK", "ไทยพาณิชย์", "SCB", "ธนาคารกรุงเทพ", "BBL", "กรุงศรีอยุธยา", "BAY", "ทหารไทยธนชาต", "ทีทีบี", "TTB", "ออมสิน", "ธ.ก.ส.",
               "อาคารสงเคราะห์", "ธอส."],
    "สื่อสาร": ["เอไอเอส", "AIS", "ADVANC", "ทรู คอร์ปอเรชั่น", "TRUE", "ดีแทค"],
    "สาธารณูปโภคและรัฐ": ["การไฟฟ้านครหลวง", "การไฟฟ้าส่วนภูมิภาค", "กฟน.", "กฟภ.", "การประปา", "ไปรษณีย์ไทย", "ประกันสังคม", "เป๋าตัง", "พร้อมเพย์", "บัตรทอง", "สปสช."],
    "เดินทาง": ["รถไฟฟ้า", "BTS", "BEM", "การรถไฟแห่งประเทศไทย", "ขสมก.", "ท่าอากาศยานไทย", "AOT", "การบินไทย", "ไทยแอร์เอเชีย"],
    "ร้านค้าและพลังงาน": ["เซเว่น", "7-Eleven", "CPALL", "ซีพี ออลล์", "โลตัส", "Lotus", "บิ๊กซี", "Big C", "แม็คโคร", "ปตท.", "PTT", "บางจาก", "BCP"],
    "แพลตฟอร์ม": ["LINE", "ไลน์", "Facebook", "เฟซบุ๊ก", "Instagram", "YouTube", "ยูทูบ", "TikTok", "Google", "กูเกิล", "Windows", "Android", "iPhone", "Shopee", "ช้อปปี้", "Lazada", "Grab"],
}
BANKS = {"เฟด": r"เฟด|ธนาคารกลางสหรัฐ|FOMC|Federal Reserve", "ยุโรป": r"ธนาคารกลางยุโรป|ECB", "ญี่ปุ่น": r"ธนาคารกลางญี่ปุ่น|แบงก์ชาติญี่ปุ่น|BO[Jj]|BoJ",
         "อังกฤษ": r"ธนาคารกลางอังกฤษ|แบงก์ชาติอังกฤษ|BoE|BOE", "จีน": r"ธนาคารกลางจีน|แบงก์ชาติจีน|PBOC|PBoC"}
INDEX = {"S&P 500": r"S&P\s?500|SP500\.X", "Nasdaq": r"Nasdaq|NASDAQ|แนสแด[กค]", "Dow Jones": r"ดาวโจนส์|DJIA|DJI\.X", "Nikkei 225": r"นิก?เกอิ|นิกเกอิ|NIKKEI|Nikkei",
         "Hang Seng": r"ฮั่งเส็ง|HSI\.X", "Shanghai": r"เซี่ยงไฮ้คอมโพสิต|SSE\.X", "STOXX 600": r"STOXX\s?600|STOXX\.X"}

# ================= เกณฑ์ =================
DAY_MOVE = 2.0  # คุณTop 13 ธ.ค.: ตัวเลขประจำวันทุกชนิดเกณฑ์เดียว ขยับ "เกิน" 2% ในวันเดียว → เจาะหาสาเหตุ · ไม่เกิน → ไม่เป็นข่าว (เก็บเป็นประกอบ 24 ชม.)
CB_DAYS = 3
MONTHS = {m: i for i, m in enumerate(["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."], 1)}
WEEKDAY = {"จันทร์": 0, "อังคาร": 1, "พุธ": 2, "พฤหัสบดี": 3, "ศุกร์": 4, "เสาร์": 5, "อาทิตย์": 6}
NUM = r"[\d,]+(?:\.\d+)?"
DASH = re.compile(r"^\s*[*]?\s*[-–]")  # ไม่นับ "•": กล่อง 1.4 ตั้งแต่ 13 ธ.ค. ใช้ขึ้นต้นรายการข้อของข่าวชิ้นเดียว (ข่าวกรุงไทยมี 7 ข้อ) ไม่ใช่ข่าวรวม
FOOT = re.compile(r"^\s*[*]?\s*(โดย\s|ที่มา\s*[:：]|หมายเหตุ|หน่วย\s*[:：])")

num = lambda s: float(s.replace(",", ""))  # noqa: E731


def near_date(d: int, mon: int, at: datetime) -> date | None:
    """วัน/เดือนที่ข่าวเขียนไม่มีปี → ปีที่ใกล้วันข่าวที่สุด"""
    c = []
    for y in (at.year - 1, at.year, at.year + 1):
        try:
            c.append(date(y, mon, d))
        except ValueError:
            pass
    return min(c, key=lambda x: abs((x - at.date()).days)) if c else None


# ================= ขั้น 0.1 ท่อน (คัดจากรุ่น 2.9 ด่านประตู.rules.py split_line ให้เป็นตัวเดียวกัน) =================
PIECE_MAX, PIECE_STEP = 300, 120
UNITS = ("ล้าน", "พัน", "หมื่น", "แสน", "บาท", "ลบ.", "ดอลลาร์", "ดอลล์", "เหรียญ", "ยูโร", "เยน", "หยวน", "ปอนด์", "%", "จุด",
         "คน", "ราย", "หุ้น", "ตัน", "ลิตร", "บาร์เรล", "วัตต์", "เมกะวัตต์", "กิโล", "ครั้ง", "เท่า", "USD", "US$")


def cut_ok(left: str, right: str) -> bool:
    return not (right[:1].isdigit() or right[:1] in "%)" or left[-1:] in "(" or (left[-1:].isdigit() and right.startswith(UNITS)))


def split_line(line: str) -> list[str]:
    line = line.strip()
    if len(line) <= PIECE_MAX:
        return [line]
    spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", line)]
    starts = [i for i in range(1, len(spans)) if cut_ok(line[:spans[i][0]].rstrip(), line[spans[i][0]:])]
    out, s = [], 0
    while True:
        a, e = spans[s][0], s
        for k in range(s, len(spans)):
            if spans[k][1] - a > PIECE_MAX:
                break
            if k == len(spans) - 1 or cut_ok(line[:spans[k][1]], line[spans[k + 1][0]:]):
                e = k
        out.append(line[a:a + PIECE_MAX] if e == s and spans[s][1] - a > PIECE_MAX else line[a:spans[e][1]])
        if e == len(spans) - 1:
            break
        nxt = [i for i in starts if i > s and spans[i][0] >= a + PIECE_STEP]
        s = min(nxt[0], e + 1) if nxt else e + 1
    return out


def pieces(title: str, paras: list[str], only: int | None = None) -> list[dict]:
    """[{n, ย่อหน้า, ข้อความ}] · n = เลขที่ AI ชี้ · ย่อหน้า 0 = หัวข่าว · only = เรื่องย่อย เห็นและชี้ได้แค่ย่อหน้าของตัวเอง"""
    src = [(only, paras[only - 1])] if only else [(0, title), *[(i, p) for i, p in enumerate(paras, 1) if not FOOT.match(p)]]
    out = []
    for i, p in src:
        out += [{"n": len(out) + k + 1, "ย่อหน้า": i, "ข้อความ": t} for k, t in enumerate(split_line(p))]
    return out


# ================= ขั้น 0.2 เนื้อหลุด =================
def lost(title: str, paras: list[str]) -> tuple[str, str]:
    """('ดึงใหม่' | 'บางส่วน' | '', เหตุ)"""
    content = [p for p in paras if not FOOT.match(p)]
    table = sum(1 for p in content if len(re.findall(NUM, p)) >= 3 and len(p) < 160) >= 4
    hit = "สรุปข่าวต่างประเทศวันนี้" if "สรุปข่าวต่างประเทศวันนี้" in title else None  # รายงานตัวเลขประจำวันถูกตัดไปก่อนแล้วที่ daily_report
    if hit and not table and len(content) < 3:  # มีรายการข่าวอยู่ในเนื้อแล้วไม่ต้องดึงใหม่
        return "ดึงใหม่", f"หัวข่าวเป็นรายงานตาราง ({hit}) แต่เนื้อไม่มีตาราง"
    if len(content) <= 1 and sum(map(len, content)) < 200:  # ผังเขียนแค่ "ไม่เกิน 1 ย่อหน้า" · ข่าวสั้นย่อหน้าเดียวที่ครบความมีจริง (NCL ขายหุ่นยนต์ 3 ธ.ค.)
        return "ดึงใหม่", "เหลือเนื้อไม่เกิน 1 ย่อหน้าสั้นๆ"
    for i, p in enumerate(content[:-1]):
        if re.search(r"(ดังนี้|ได้แก่|คือ)\s*[:：]?$", p) and not re.match(r"^\s*[*]?\s*([-–•]|\(?\d{1,2}[.)])", content[i + 1]):
            return "บางส่วน", f"“…{p[-40:]}” แต่ไม่มีรายการตามมา"
    if re.search(r"(ดังนี้|ได้แก่)\s*[:：]?$", content[-1]):
        return "บางส่วน", "จบที่ 'ดังนี้' ไม่มีรายการ"
    return "", ""


# ================= ขั้น 0.3 แตกเรื่อง =================
def substories(paras: list[str]) -> list[int]:
    rows = [i for i, p in enumerate(paras, 1) if DASH.match(p)]
    return [i for i in rows if AGENCY.search(paras[i - 1])] if len(rows) >= 4 else []


# ================= ขั้น 0.3ข มติธนาคารกลาง =================
DECIDED = re.compile(r"(มีมติ|ลงมติ|ประกาศ|มติเอกฉันท์)")
ACT = re.compile(r"(ปรับขึ้น|ขึ้น|ปรับลด|ลด|ตรึง|คง)\s*(?:อัตรา)?\s*ดอกเบี้ย[^%]{0,70}?(?:(" + NUM + r")\s*(%|bps|จุด)[^%\d]{0,20})?(?:สู่|ที่|เป็น|ไว้ที่)\s*(?:ระดับ|กรอบ)?\s*(" + NUM + r")(?:(?:\s*[-–]\s*|\s)(" + NUM + r"))?\s*%")


def meeting_date(text: str, at: datetime) -> date | None:
    m = re.search(r"\((\d{1,2})\s*(" + "|".join(map(re.escape, MONTHS)) + r")", text)
    if m:
        return near_date(int(m.group(1)), MONTHS[m.group(2)], at)
    m = re.search(r"ประชุม[^.]{0,25}?วัน(" + "|".join(WEEKDAY) + ")", text)
    if m:
        back = (at.weekday() - WEEKDAY[m.group(1)]) % 7
        return at.date() - timedelta(days=back)
    return None


def decisions(paras: list[str], at: datetime) -> list[dict]:
    """มติที่ตัดสินแล้วในข่าว · มติเก่าที่ยกมาเทียบ (เช่น 'ในเดือนก.ย.') ไม่นับ"""
    out = []
    for i, p in enumerate(paras, 1):
        for a in ACT.finditer(p):
            before = p[max(0, a.start() - 110):a.start()]
            after = p[a.end():a.end() + 25]
            dm = list(DECIDED.finditer(before))
            if not dm or re.search(r"คาด|แนวโน้ม|โอกาส|อาจ", before[dm[-1].end():]):
                continue
            old = re.match(r"\s*ในเดือน\s*(" + "|".join(map(re.escape, MONTHS)) + ")", after)
            if old and MONTHS[old.group(1)] != at.month:
                continue
            bank = [b for b, pat in BANKS.items() if re.search(pat, before)] or [b for b, pat in BANKS.items() if re.search(pat, p[:a.end()])]
            if bank:
                rate = a.group(4) + (f"-{a.group(5)}" if a.group(5) else "")
                out.append({"ย่อหน้า": i, "ธนาคาร": bank[-1], "ทำ": a.group(1), "อัตรา": rate, "ประชุม": meeting_date(p, at)})
    return out


# ================= ขั้น 0.4 จัดทาง =================
ANALYSIS = re.compile(r"แนวโน้มดัชนี|กลยุทธ์|แนวรับ|แนวต้าน|โบรก|ชี้ยุค|แนะจัดพอร์ต|HILITE|STOCK FOCUS")
MOVE = r"(ปิด|เปิด|บวก|ลบ|ร่วง|พุ่ง|ดิ่ง|ทรุด|อ่อนค่า|แข็งค่า|ขยับ|ดีดตัว|ฟื้น|ปรับขึ้น|ปรับลง|ลดลง|เพิ่มขึ้น|ฟิวเจอร์)"
ROUTES = [  # (ทาง, แบบหัวข่าว) ไล่ตามลำดับ ใช้ข้อแรกที่เข้า
    ("ทองไทย", r"ราคาทอง\S*ในประเทศ|ทองไทย|ราคาทองคำ?วันนี้"),
    ("ทั่วไป", r"ราคาขายปลีกน้ำมัน"),
    ("บาท", r"ภาวะตลาดเงินบาท|(?:เงินบาท|ค่าเงินบาท).{0,20}" + MOVE),
    ("ตราสารหนี้ไทย", r"ภาวะตลาดตราสารหนี้"),
    ("หุ้นไทย", r"ภาวะตลาดหุ้นไทย|ดัชนี SET|^SET\b|หุ้นไทย.{0,15}" + MOVE),
    ("คริปโต", r"(?:บิตคอยน์|Bitcoin|BTC|อีเธอร์|Ethereum).{0,30}" + MOVE),
    ("น้ำมันดิบ", r"ภาวะตลาดน้ำมัน|(?:ราคาน้ำมันโลก|น้ำมันดิบ|น้ำมัน WTI|WTI|BRENT|เบรนท์).{0,25}" + MOVE),
    ("หุ้นต่างประเทศ", r"ภาวะตลาดหุ้น(?!ไทย)|Asia Markets|World Markets|ตลาดหุ้น(?:ยุโรป|เอเชีย|นิวยอร์ก|สหรัฐ|โตเกียว|จีน|ฮ่องกง).{0,15}" + MOVE + r"|(?:ดาวโจนส์|S&P ?500|Nasdaq|นิกเกอิ|ฮั่งเส็ง).{0,30}" + MOVE),
    ("ต่างประเทศอื่น", r"ภาวะตลาด(?:เงิน|ทองคำ|ทองแดง|สินค้าโภคภัณฑ์|อนุพันธ์)|^(?:ราคา)?ทอง\S{0,6}.{0,15}" + MOVE + r"|^ดอลลาร์.{0,15}" + MOVE + r"|บอนด์ยีลด์.{0,10}" + MOVE + r"|ค่ากลางเงินหยวน"),
]
OFFER_BOND = re.compile(r"หุ้นกู้")
OFFER_VERB = re.compile(r"เสนอขาย|ออกหุ้นกู้|จอง|เปิดขาย|ขาย IPO|ไฟลิ่ง|เคาะราคา|ชูดอกเบี้ย")
HOLDER = re.compile(r"ผิดนัด|เลื่อนจ่าย|เลื่อนชำระ|ยืดหนี้|ขยายเวลา|ประชุมผู้ถือหุ้นกู้|ฟื้นฟู")


def route(title: str) -> str:
    if OFFER_BOND.search(title) and OFFER_VERB.search(title) and not HOLDER.search(title):
        return "หุ้นกู้"
    if re.search(r"\bIPO\b|ไฟลิ่ง", title) and OFFER_VERB.search(title):
        return "IPO"
    return next((r for r, pat in ROUTES if re.search(pat, title)), "ทั่วไป")


# ================= ร1 อ่านราคาปิด =================
CLOSE = re.compile(r"ปิด(?!ภาคเช้า|เช้า|ภาคบ่าย|ช่อง|ฉาก)(?:ตลาด|ล่าสุด|วันนี้|ร่วง\S{0,10}|ลบ\S{0,10}|บวก\S{0,10})?\s*(?:\([^)]*\)\s*)?(?:ที่|อยู่ที่)?\s*(?:ระดับ)?\s*(" + NUM + r")(?:\s*จุด)?\s*"
                   r"(?:ลดลง|เพิ่มขึ้น|บวก|ลบ|ร่วงลง|พุ่งขึ้น)\s*" + NUM + r"\s*จุด\s*(?:หรือ|,)?\s*\(?\s*([+-–-]?)\s*(" + NUM + r")\s*%")
OVER = re.compile(r"ปิด(?:ร่วง|ลบ|บวก|พุ่ง|ลดลง|เพิ่มขึ้น)\S{0,10}?กว่า\s*(" + NUM + r")\s*%")
WTI_CLOSE = re.compile(r"(WTI|เบรนท์|BRENT|เวสต์เท็กซัส).{0,60}?(?:ลดลง|เพิ่มขึ้น|ร่วงลง|พุ่งขึ้น|ลบ|บวก).{0,30}?(?:หรือ\s*)-?(" + NUM + r")%\s*ปิดที่\s*(" + NUM + ")")


def index_closes(paras: list[str]) -> list[dict]:
    """ราคาปิดเต็มวันของดัชนี 7 ตัว เทียบปิดรอบก่อน · ไม่รับรายสัปดาห์ ภาคเช้า ราคาเปิด"""
    out = []
    for i, p in enumerate(paras, 1):
        for m in CLOSE.finditer(p):
            left = p[max(0, m.start() - 70):m.start()]
            hit = [(x.start(), k) for k, pat in INDEX.items() for x in re.finditer(pat, left)]
            if hit:
                out.append({"ย่อหน้า": i, "ดัชนี": max(hit)[1], "เปลี่ยน": num(m.group(3)), "แบบ": "ตัวเลขปิด"})
        for m in OVER.finditer(p):
            left = p[max(0, m.start() - 45):m.start()]
            if re.search(r"สัปดาห์|ภาคเช้า|เช้านี้", left + p[m.end():m.end() + 25]):
                continue
            for k, pat in INDEX.items():
                if re.search(pat, left):
                    out.append({"ย่อหน้า": i, "ดัชนี": k, "เปลี่ยน": num(m.group(1)), "แบบ": "ปิด…กว่า"})
    return out


def trade_day(para: str, lead: str, idx: str, at: datetime) -> date:
    """วันซื้อขายของราคาปิด: วันที่ในวงเล็บที่ข่าวเขียน ไม่มีให้คิดจากเวลาไทย (ตลาดตะวันตกปิดหลังเที่ยงคืนไทย ข่าวเช้า = ของวันก่อน)"""
    pat = r"\((\d{1,2})\s*(" + "|".join(map(re.escape, MONTHS)) + r")\s*\)"
    m = re.search(pat, para) or re.search(pat, lead)
    if m:
        return near_date(int(m.group(1)), MONTHS[m.group(2)], at)
    west = idx in ("S&P 500", "Nasdaq", "Dow Jones", "STOXX 600")
    return at.date() - timedelta(days=1 if west and at.hour < 18 else 0)


def set_close(paras: list[str]) -> float | None:
    for p in paras:
        for m in CLOSE.finditer(p):
            if re.search(r"\bSET\b", p[max(0, m.start() - 60):m.start()]) and "เช้า" not in p[max(0, m.start() - 10):m.end()]:
                return num(m.group(3))
    return None


# ================= ทะเบียน =================
class Book:
    """สิ่งที่จำข้ามข่าว · ทำงานขนานกันแล้วสองข่าวอาจเปิดกุญแจเดียวกันพร้อมกัน ต้องกันตอนต่อเป็นกล่องจริง"""

    def __init__(self):
        self.day, self.cb, self.cb_wait, self.baht, self.bonds, self.notes, self.closes = {}, {}, [], {}, {}, [], {}

    def once(self, key: tuple, nid) -> bool:
        if key in self.day:
            return False
        self.day[key] = nid
        return True


def res(story, out, why, **k):
    return {"เรื่อง": story, "ผล": out, "เหตุ": why, **k}


def central_bank(n: dict, book: Book) -> list[dict]:
    out, seen = [], set()
    for d in decisions(n["ย่อหน้า"], n["เวลา"]):
        sig = (d["ธนาคาร"], d["อัตรา"])
        if sig in seen:
            continue
        seen.add(sig)
        story = f"มติ{d['ธนาคาร']} {d['อัตรา']}%"
        if d["ประชุม"]:
            key = (d["ธนาคาร"], d["ประชุม"])
            if key in book.cb:
                ok = book.cb[key][0] == d["อัตรา"]
                out.append(res(story, "ประกอบ" if ok else "พัก", "มติเดิม" if ok else f"ตัวเลขขัดกับทะเบียน {book.cb[key]}", ย่อหน้า=d["ย่อหน้า"]))
            elif (n["เวลา"].date() - d["ประชุม"]).days <= CB_DAYS:
                book.cb[key] = (d["อัตรา"], n["เลข"])
                out.append(res(story, "สั้น", f"มติใหม่ ประชุม {d['ประชุม']}", ย่อหน้า=d["ย่อหน้า"]))
            else:
                out.append(res(story, "ประกอบ", "ประชุมเกิน 3 วันแล้ว", ย่อหน้า=d["ย่อหน้า"]))
        elif any(k[0] == d["ธนาคาร"] and v[0] == d["อัตรา"] for k, v in book.cb.items()):
            out.append(res(story, "ประกอบ", "มติเดิม (จับคู่จากธนาคารและอัตรา)", ย่อหน้า=d["ย่อหน้า"]))
        else:
            book.cb_wait.append((n["เลข"], *sig))
            out.append(res(story, "พัก", "มีมติและอัตรา แต่ข่าวไม่บอกวันประชุม", ย่อหน้า=d["ย่อหน้า"]))
    return out


def daily_report(title: str) -> str | None:
    """ชื่อรายงานตัวเลขประจำวันในหัวข่าว · ต้องขึ้นต้นด้วยชื่อรายงาน หรือมีคำบอกวัน กันข่าวจริงที่แค่เอ่ยชื่อรายงาน"""
    return next((d for d in DAILY if d in title and (title.startswith(d) or DAILY_MARK.search(title))), None)


UP, DOWN = r"บวก|พุ่ง|ขึ้น|ทะยาน", r"ลบ|ร่วง|ดิ่ง|ทรุด|ลดลง|ปรับลง|รูด"
HEAD_PCT = re.compile(r"(" + UP + "|" + DOWN + r")\S{0,6}?\s*(กว่า|เกือบ|เกิน|ราว)?\s*(" + NUM + r")\s*%(?!\s*(?:ใน|รอบ|ช่วง)*\s*(?:สัปดาห์|เดือน|ปี|ตั้งแต่))")


def lost_number(title: str, paras: list[str], asset: str) -> bool:
    """หัวข่าวปิดตลาดบอกว่าขยับเกิน 2% และเนื้อยืนยันว่าปิดทิศเดียวกัน แต่ตัวเลขรายวันหลุดจากเนื้อ → ดึงใหม่
    ไม่ใช้เลขในหัวข่าวเปิดงานเจาะเอง เพราะเนื้ออาจมีแต่ยอดรายสัปดาห์ (ข่าวน้ำมัน 11 ธ.ค.)"""
    if not (title.startswith("ภาวะตลาด") or re.search(r"ปิด(?!เช้า|ภาคเช้า)", title)) or not re.search(asset, title):
        return False
    way = lambda t: {d for d, pat in (("ขึ้น", UP), ("ลง", DOWN)) if re.search(pat, t)}  # noqa: E731
    for m in HEAD_PCT.finditer(title):
        v = num(m.group(3))
        if v > DAY_MOVE or (m.group(2) in ("กว่า", "เกิน") and v >= DAY_MOVE):
            return any(re.search(asset, p) and re.search(r"ปิด(?!เช้า|ภาคเช้า)", p) and way(m.group(1)) & way(p) for p in paras[:2])
    return False


def by_move(asset: str, pct: float, what: str, n: dict, book: Book, over: bool = False) -> dict:
    """เกณฑ์เดียวของตัวเลขประจำวัน · over = ข่าวเขียนว่า "กว่า x%" ค่าจริงจึงเกิน x อยู่แล้ว"""
    if not (pct > DAY_MOVE or (over and pct >= DAY_MOVE)):
        return res("เรื่องหลัก", "ประกอบ", f"{what} ไม่เกิน 2%")
    if not book.once((asset, n["เวลา"].date()), n["เลข"]):
        return res("เรื่องหลัก", "ประกอบ", f"{what} · รวมเข้าเรื่อง{asset}ของวันนี้")
    return res("เรื่องหลัก", "เจาะ", f"{what} เกิน 2% → เจาะหาสาเหตุ")


def market(n: dict, r: str, book: Book) -> dict:
    t, ps, at = n["หัว"], n["ย่อหน้า"], n["เวลา"]
    day = at.date()
    story = "เรื่องหลัก"
    if ANALYSIS.search(t) and not re.search(r"ภาวะตลาดหุ้นไทยปิด(?!เช้า)", t):  # ข่าวปิดตลาดที่หัวข่าวพูดถึง "แนวรับ" ยังเป็นข่าวราคาปิด (ข่าว 33)
        return res(story, "ตก", "บทวิเคราะห์ แนวรับแนวต้าน หรือกลยุทธ์ (ร1 ข้อ 9)")
    if r == "ทองไทย":
        body = " ".join(ps)
        step = re.search(r"(ขึ้น|ลง|ลด|เพิ่ม)\S{0,6}?\s*บาททองคำละ\s*(" + NUM + ")", body)
        sell = re.search(r"ทองคำแท่ง.{0,60}?ขายออก\s*บาททองคำละ\s*(" + NUM + ")", body)
        if not (("สมาคมค้าทองคำ" in body or "สมาคมฯ" in body) and step and sell):
            book.notes.append((n["เลข"], "ทองไทย: อ่านราคาประกาศของสมาคมหรือส่วนต่างไม่ออก"))
            return res(story, "ประกอบ", "อ่านราคาประกาศของสมาคมหรือส่วนต่างไม่ออก")
        d, now = num(step.group(2)), num(sell.group(1))
        pct = d / (now - d if step.group(1) in ("ขึ้น", "เพิ่ม") else now + d) * 100
        return by_move("ทองไทย", pct, f"ทองไทยขยับ {pct:.2f}%", n, book)
    if r == "หุ้นไทย":
        c = set_close(ps) if re.search(r"ปิด", t) and not re.search(r"ปิดเช้า|ภาคเช้า|เปิด", t) else None
        if c is None:
            if lost_number(t, ps, r"SET|หุ้นไทย"):
                return res(story, "ดึงใหม่", "ขาดเปอร์เซ็นต์ปิดรายวัน หัวข่าวบอกว่าขยับเกิน 2%")
            if re.search(r"ภาวะตลาดหุ้นไทยปิด(?!เช้า)", t):
                book.notes.append((n["เลข"], "หุ้นไทย: ข่าวปิดตลาดแต่อ่านเปอร์เซ็นต์ไม่ออก"))
            return res(story, "ประกอบ", "ไม่ใช่ข่าวปิดตลาดทั้งวัน หรืออ่านราคาปิดไม่ออก")
        return by_move("หุ้นไทย", c, f"SET ปิดขยับ {c}%", n, book)
    if r == "บาท":
        m = re.search(r"ปิดตลาด[^\d]{0,30}?(" + NUM + r")\s*บาท/ดอลลาร์", " ".join(ps[:2]))
        prev = re.search(r"จาก(?:เย็น)?วัน(" + "|".join(WEEKDAY) + r")\S{0,8}ที่ปิดตลาดที่ระดับ\s*(" + NUM + ")", " ".join(ps[:2]))
        if prev:  # ข่าวเปิดตลาดบอกปิดรอบก่อน → ลงทะเบียนเป็นฐานเทียบ
            d0 = day - timedelta(days=(at.weekday() - WEEKDAY[prev.group(1)]) % 7 or 7)
            book.baht.setdefault(d0, num(prev.group(2)))
            return res(story, "ประกอบ", f"ราคาเปิด (จดปิดวันก่อน {prev.group(2)} ไว้เป็นฐาน)")
        if not m or "ปิด" not in t:
            return res(story, "ประกอบ", "ราคาเปิดหรือระหว่างวัน")
        now = num(m.group(1))
        past = sorted(d for d in book.baht if d < day)
        book.baht[day] = now
        if not past or (day - past[-1]).days > 5:
            return res(story, "ประกอบ", "หาฐานเทียบไม่ได้")
        one = abs(now / book.baht[past[-1]] - 1) * 100
        return by_move("เงินบาท", one, f"บาทปิด {now} ขยับ {one:.2f}%", n, book)
    if r == "ตราสารหนี้ไทย":
        return res(story, "ประกอบ", "ตราสารหนี้ไทยรายวัน")
    if r == "คริปโต":
        coin = r"(?:บิตคอยน์|Bitcoin|BTC|อีเธอร์)"
        hit = [p for p in ps[:3] if re.search(coin + r".{0,90}?" + NUM + r"\s*(ดอลลาร์|บาท|USDT)", p) and re.search(r"เวลา\s*\d{1,2}[.:]\d{2}", p)]
        # รับเฉพาะเปอร์เซ็นต์ที่ข่าวบอกว่าเป็นของวันนี้หรือ 24 ชั่วโมง · รายสัปดาห์และตั้งแต่ต้นปีไม่นับ
        m = next((m for p in hit if (m := re.search(coin + r".{0,60}?(" + NUM + r")\s*%\s*(?:ใน|ภายใน|ช่วง)?\s*(?:รอบ\s*)?(?:วันนี้|24\s*ชั่วโมง)", p))), None)
        if not m:
            return res(story, "ประกอบ", "ไม่มีราคา เวลา และเปอร์เซ็นต์ของวันนี้ครบ")
        return by_move("คริปโต", num(m.group(1)), f"คริปโตขยับ {m.group(1)}% · กล่องเขียนต้องตรวจราคาล่าสุดก่อนลง", n, book)
    if r == "น้ำมันดิบ":
        got = [(m.group(1), num(m.group(2))) for p in ps for m in WTI_CLOSE.finditer(p)]
        if not got:
            if lost_number(t, ps, r"WTI|เวสต์เท็กซัส|เบรนท์|BRENT|น้ำมันดิบ"):
                return res(story, "ดึงใหม่", "ขาดเปอร์เซ็นต์ปิดรายวัน หัวข่าวบอกว่าขยับเกิน 2%")
            if "ภาวะตลาดน้ำมัน" in t:
                book.notes.append((n["เลข"], "น้ำมันดิบ: ข่าวปิดตลาดแต่เนื้อไม่มีราคาปิดรายวัน (มีแต่หัวข่าว)"))
            return res(story, "ประกอบ", "ไม่มีราคาปิดรายวันในเนื้อข่าว")
        top = max(got, key=lambda x: x[1])
        return by_move("น้ำมันดิบ", top[1], f"{top[0]} ปิดขยับ {top[1]}%", n, book)
    if r == "หุ้นต่างประเทศ":
        big = [c for c in index_closes(ps) if c["เปลี่ยน"] > DAY_MOVE or (c["แบบ"] == "ปิด…กว่า" and c["เปลี่ยน"] >= DAY_MOVE)]
        # ข่าววันหลังยกราคาปิดของวันก่อนมาเล่าซ้ำ ต้องไม่เปิดเรื่องใหม่ · กุญแจ = ดัชนี + วันซื้อขาย
        for c in big:
            c["วันซื้อขาย"] = trade_day(ps[c["ย่อหน้า"] - 1], ps[0], c["ดัชนี"], at)
        fresh = [c for c in big if book.closes.get((c["ดัชนี"], c["วันซื้อขาย"]), day) == day]
        for c in big:
            book.closes.setdefault((c["ดัชนี"], c["วันซื้อขาย"]), day)
        if big and not fresh:
            return res(story, "ประกอบ", "ราคาปิดของวันก่อนที่เปิดเรื่องไปแล้ว")
        if big:
            b = max(fresh, key=lambda c: c["เปลี่ยน"])  # ราคาปิดของวันก่อนที่ข่าวยกมาเล่าซ้ำ ห้ามแย่งเป็นเหตุของงานใหม่
            return by_move("หุ้นต่างประเทศ", b["เปลี่ยน"], f"{b['ดัชนี']} ปิดขยับ {b['เปลี่ยน']}% ({b['แบบ']})", n, book, over=b["แบบ"] == "ปิด…กว่า")
        if re.search(r"ปิด(?!เช้า)", t) and not index_closes(ps) and any(re.search(pat, t) for pat in INDEX.values()):
            if any(lost_number(t, ps, pat) for pat in INDEX.values()):
                return res(story, "ดึงใหม่", "ขาดเปอร์เซ็นต์ปิดรายวัน หัวข่าวบอกว่าขยับเกิน 2%")
            book.notes.append((n["เลข"], "หุ้นต่างประเทศ: ข่าวปิดตลาดของดัชนีในบัญชี แต่เนื้อไม่มีเปอร์เซ็นต์ปิดรายวัน"))
        return res(story, "ประกอบ", "ไม่มีดัชนีในบัญชีปิดขยับเกิน 2%")
    return res(story, "ประกอบ", "ราคาต่างประเทศอื่น (ร1 ข้อ 10ค)")


# ================= ร2 =================
def bond(n: dict, book: Book, part: str) -> dict:
    ps = [p for p in n["ย่อหน้า"] if not FOOT.match(p)]
    rate = [m.group(1) for p in ps for m in re.finditer(r"(?:ดอกเบี้ย|ผลตอบแทน)[^%]{0,40}?(" + NUM + r")\s*%", p)]
    codes = sorted({c for p in ps for c in re.findall(r"\b[A-Z]{2,8}\d{2}[0-9OND][A-Z]\b", p)})
    if part == "บางส่วน" and not rate:
        return res("เรื่องหลัก", "ดึงใหม่", "รายการรุ่นหุ้นกู้หลุดจากเนื้อข่าว อัตรามีแต่ในหัวข่าว")
    if not rate:
        return res("เรื่องหลัก", "ตก", "เนื้อครบแต่ไม่มีอัตราดอกเบี้ย")
    who = (re.search(r"\[([A-Z]{2,8})\]", " ".join(ps)) or [None, n["หัว"].split()[0]])[1]
    key = (who, tuple(codes) or tuple(sorted(set(rate))))
    if key in book.bonds:
        return res("เรื่องหลัก", "ประกอบ", "รุ่นนี้เคยเจาะแล้ว")
    book.bonds[key] = n["เลข"]
    return res("เรื่องหลัก", "เจาะ", f"หุ้นกู้ออกใหม่ {who} {' '.join(codes)} ดอกเบี้ย {'/'.join(dict.fromkeys(rate))}% (รวมเป็นงานตารางเทียบเดียวต่อรอบ)")


# ================= ต่อทั้งหมด =================
def stage0(n: dict, book: Book) -> list[dict]:
    """ข่าวหนึ่งชิ้น → เรื่อง [{เรื่อง, ผล, เหตุ, ทาง}] · ผล 'ถาม AI' = ต้องถามโมเดลเล็กต่อ"""
    rep = daily_report(n["หัว"])
    if rep:
        return [res("เรื่องหลัก", "ตก", f"รายงานตัวเลขประจำวัน ({rep})", ทาง="รายงานประจำวัน")]
    part, why = lost(n["หัว"], n["ย่อหน้า"])
    if part == "ดึงใหม่":
        return [res("เรื่องหลัก", "ดึงใหม่", why, ทาง="เนื้อหลุด")]
    r = route(n["หัว"])
    if r == "หุ้นกู้":
        main = bond(n, book, part)
    elif r == "IPO":
        fund = re.search(r"กองทุน|REIT|ทรัสต์", n["หัว"])
        main = res("เรื่องหลัก", "ตก", "กองทุนเปิดใหม่ ไม่ใช่หุ้นสามัญ") if fund else res("เรื่องหลัก", "ถาม AI", "หุ้น IPO")
    elif r == "ทั่วไป":
        main = res("เรื่องหลัก", "ถาม AI", "")
    else:
        main = market(n, r, book)
    main["ทาง"] = r
    if part:
        main["ป้าย"] = f"รายการหลุดบางส่วน: {why}"
    out = [main]
    out += [{**c, "ทาง": "มติธนาคารกลาง"} for c in central_bank(n, book)]
    out += [res(f"ย่อหน้า {i}", "ถาม AI", n["ย่อหน้า"][i - 1][:90], ทาง="เรื่องย่อย", ย่อหน้า=i) for i in substories(n["ย่อหน้า"])]
    return out
