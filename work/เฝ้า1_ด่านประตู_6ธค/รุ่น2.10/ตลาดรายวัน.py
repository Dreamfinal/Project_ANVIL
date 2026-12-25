# ---- รุ่น 2.10: ตัวเลขตลาดรายวันที่โปรแกรมตัดสินเอง ไม่เรียก AI (คัดจาก รุ่น3.0_ผังที่ปรึกษา/โปรแกรม.py ที่นับกับข่าวเก่า 514 ใบแล้ว) ---------
# คุณTop 13 ธ.ค.: ตัวเลขประจำวันเอาออก ถ้าวันเดียวขยับเกิน 2% ค่อยเจาะหาสาเหตุ · นับเฉพาะราคาปิดทั้งวันที่หัวข่าวพูดถึง
# อ่านแต่หัวข่าวไทย · ไม่แน่ใจ = คืน None ให้ AI ตัดสินตามปกติ · ไม่จำข้ามข่าว เหตุการณ์เดียวกันหลายใบ 4.1ค จับซ้ำเอง
NUM = r"[\d,]+(?:\.\d+)?"
DAILY = ["BIG LOT", "สรุปปริมาณการซื้อขาย", "รายงานการซื้อขายหุ้นผ่าน NVDR", "แบบรายงานการเปลี่ยนแปลงการถือหลักทรัพย์",
         "แบบรายงานการถือหลักทรัพย์ของผู้บริหาร", "ปฏิทินหุ้น", "ปฏิทินเศรษฐกิจ", "World Economic Calendar", "กลยุทธ์การลงทุน",
         "ANALYST PICKS", "รายงานหุ้นถูกชอร์ตเซล", "โบรกเกอร์มาร์เก็ตแชร์", "TFEX สรุป", "อัตราดอกเบี้ยเงินฝากของธนาคารพาณิชย์",
         "อัตราดอกเบี้ยเงินกู้ของธนาคารพาณิชย์", "IPO Fund"]
DAILY_MARK = re.compile(r"ประจำวันที่|วันที่\s*\d|วันนี้|เช้านี้|รอบเช้า|รอบบ่าย|รายสัปดาห์|รายกลุ่ม|\d{1,2}\s*(?:ม\.ค|ก\.พ|มี\.ค|เม\.ย|พ\.ค|มิ\.ย|ก\.ค|ส\.ค|ก\.ย|ต\.ค|พ\.ย|ธ\.ค)")
INDEX = {"S&P 500": r"S&P\s?500|SP500\.X", "Nasdaq": r"Nasdaq|NASDAQ|แนสแด[กค]", "Dow Jones": r"ดาวโจนส์|DJIA|DJI\.X",
         "Nikkei 225": r"นิก?เกอิ|นิกเกอิ|NIKKEI|Nikkei", "Hang Seng": r"ฮั่งเส็ง|HSI\.X", "Shanghai": r"เซี่ยงไฮ้คอมโพสิต|SSE\.X",
         "STOXX 600": r"STOXX\s?600|STOXX\.X"}
US = ("S&P 500", "Nasdaq", "Dow Jones")
ANALYSIS = re.compile(r"แนวโน้มดัชนี|กลยุทธ์|แนวรับ|แนวต้าน|โบรก|ชี้ยุค|แนะจัดพอร์ต|HILITE|STOCK FOCUS")
MOVED = r"(?:ปิด|เปิด|บวก|ลบ|ร่วง|พุ่ง|ดิ่ง|ทรุด|อ่อนค่า|แข็งค่า|ขยับ|ดีดตัว|ฟื้น|ปรับขึ้น|ปรับลง|ลดลง|เพิ่มขึ้น|ฟิวเจอร์)"
OFFER = re.compile(r"หุ้นกู้|\bIPO\b|ไฟลิ่ง")  # ไม่ใช่ข่าวราคา ไปทาง AI
ROUTES = [("ทองไทย", r"ราคาทอง\S*ในประเทศ|ทองไทย|ราคาทองคำ?วันนี้"), ("", r"ราคาขายปลีกน้ำมัน"),
          ("บาท", r"ภาวะตลาดเงินบาท|(?:เงินบาท|ค่าเงินบาท).{0,20}" + MOVED), ("ตราสารหนี้ไทย", r"ภาวะตลาดตราสารหนี้"),
          ("หุ้นไทย", r"ภาวะตลาดหุ้นไทย|ดัชนี SET|^SET\b|หุ้นไทย.{0,15}" + MOVED),
          ("คริปโต", r"(?:บิตคอยน์|Bitcoin|BTC|อีเธอร์|Ethereum).{0,30}" + MOVED),
          ("น้ำมันดิบ", r"ภาวะตลาดน้ำมัน|(?:ราคาน้ำมันโลก|น้ำมันดิบ|น้ำมัน WTI|WTI|BRENT|เบรนท์).{0,25}" + MOVED),
          ("หุ้นต่างประเทศ", r"ภาวะตลาดหุ้น(?!ไทย)|Asia Markets|World Markets|ตลาดหุ้น(?:ยุโรป|เอเชีย|นิวยอร์ก|สหรัฐ|โตเกียว|จีน|ฮ่องกง).{0,15}" + MOVED
           + r"|(?:ดาวโจนส์|S&P ?500|Nasdaq|นิกเกอิ|ฮั่งเส็ง).{0,30}" + MOVED),
          ("ราคาต่างประเทศอื่น", r"ภาวะตลาด(?:เงิน|ทองคำ|ทองแดง|สินค้าโภคภัณฑ์|อนุพันธ์)|^(?:ราคา)?ทอง\S{0,6}.{0,15}" + MOVED + r"|^ดอลลาร์.{0,15}" + MOVED
           + r"|บอนด์ยีลด์.{0,10}" + MOVED + r"|ค่ากลางเงินหยวน")]
CLOSE = re.compile(r"(?<!เ)ปิด(?!ภาคเช้า|เช้า|ภาคบ่าย|ช่อง|ฉาก)(?:ตลาด|ล่าสุด|วันนี้|ร่วง\S{0,10}|ลบ\S{0,10}|บวก\S{0,10})?\s*(?:\([^)]*\)\s*)?(?:ที่|อยู่ที่)?\s*(?:ระดับ)?\s*(?:" + NUM + r")(?:\s*จุด)?\s*"
                   r"(?:ลดลง|เพิ่มขึ้น|บวก|ลบ|ร่วงลง|พุ่งขึ้น)\s*" + NUM + r"\s*จุด\s*(?:หรือ|,)?\s*\(?\s*[+-–-]?\s*(" + NUM + r")\s*%")
OIL_CLOSE = re.compile(r"(?:WTI|เบรนท์|BRENT|เวสต์เท็กซัส).{0,60}?(?:ลดลง|เพิ่มขึ้น|ร่วงลง|พุ่งขึ้น|ลบ|บวก).{0,30}?(?:หรือ\s*)-?(" + NUM + r")%\s*ปิดที่\s*" + NUM)
COIN = r"(?:บิตคอยน์|Bitcoin|BTC|อีเธอร์)"
COIN_DAY = re.compile(COIN + r".{0,60}?(" + NUM + r")\s*%\s*(?:ใน|ภายใน|ช่วง)?\s*(?:รอบ\s*)?(?:วันนี้|24\s*ชั่วโมง)")
UP, DOWN = r"บวก|พุ่ง|ขึ้น|ทะยาน", r"ลบ|ร่วง|ดิ่ง|ทรุด|ลดลง|ปรับลง|รูด"
HEAD_PCT = re.compile(r"(?:" + UP + "|" + DOWN + r")\S{0,6}?\s*(กว่า|เกือบ|เกิน|ราว)?\s*(" + NUM + r")\s*%(?!\s*(?:ใน|รอบ|ช่วง)*\s*(?:สัปดาห์|เดือน|ปี|ตั้งแต่))")
FULL_CLOSE = re.compile(r"(?<!เ)ปิด(?!เช้า|ภาคเช้า)")  # (?<!เ) กันคำว่า "เปิด"


def daily_market(head: str, lines: list[str]) -> dict | None:
    """หัวข่าวตลาดหรือรายงานประจำวัน → {"ผ่าน", "เหตุ", "ทาง", "%", "บรรทัด"} · None = ไม่ใช่ หรือโปรแกรมไม่แน่ใจ ให้ AI ตัดสิน"""
    n = lambda s: float(s.replace(",", ""))  # noqa: E731
    no = lambda way, why: {"ผ่าน": False, "เหตุ": why, "ทาง": way, "%": None, "บรรทัด": ""}  # noqa: E731
    rep = next((d for d in DAILY if d in head and (head.startswith(d) or DAILY_MARK.search(head))), None)
    if rep:
        return no("รายงานประจำวัน", f"รายงานตัวเลขประจำวัน ({rep})")
    way = None if OFFER.search(head) else next((r for r, pat in ROUTES if re.search(pat, head)), None)
    if not way:
        return None
    if ANALYSIS.search(head) and not re.search(r"ภาวะตลาดหุ้นไทยปิด(?!เช้า)", head):
        return no(way, "บทวิเคราะห์ แนวรับแนวต้าน หรือกลยุทธ์")
    if re.search(r"Asia Markets|World Markets|สรุปภาวะตลาด", head):
        return no(way, "ข่าวสรุปหลายตลาด · ตลาดที่ขยับแรงมีข่าวปิดตลาดของตัวเอง")
    got = []  # (%, บรรทัด) ราคาปิดวันเดียวของสิ่งที่หัวข่าวพูดถึง
    if way == "ทองไทย":
        body = " ".join(lines)
        step = re.search(r"(ขึ้น|ลง|ลด|เพิ่ม)\S{0,6}?\s*บาททองคำละ\s*(" + NUM + ")", body)
        sell = next((ln for ln in lines if re.search(r"ทองคำแท่ง.{0,60}?ขายออก\s*บาททองคำละ\s*" + NUM, ln)), "")
        if step and sell and ("สมาคมค้าทองคำ" in body or "สมาคมฯ" in body):
            d, now = n(step.group(2)), n(re.search(r"ขายออก\s*บาททองคำละ\s*(" + NUM + ")", sell).group(1))
            got = [(d / (now - d if step.group(1) in ("ขึ้น", "เพิ่ม") else now + d) * 100, sell)]
    elif way == "หุ้นไทย" and FULL_CLOSE.search(head) and not re.search(r"เปิด|ภาคเช้า", head):
        got = [(n(m.group(1)), ln) for ln in lines for m in CLOSE.finditer(ln) if re.search(r"\bSET\b", ln[max(0, m.start() - 60):m.start()])][:1]
    elif way == "หุ้นต่างประเทศ" and FULL_CLOSE.search(head):
        mine = {k for k, pat in INDEX.items() if re.search(pat, head)}
        if mine & set(US) or "นิวยอร์ก" in head:
            mine |= set(US)
        for ln in lines:
            for m in CLOSE.finditer(ln):
                left = [(x.start(), k) for k, pat in INDEX.items() for x in re.finditer(pat, ln[max(0, m.start() - 70):m.start()])]
                if left and max(left)[1] in mine:
                    got.append((n(m.group(1)), ln))
    elif way == "น้ำมันดิบ" and FULL_CLOSE.search(head + " ".join(lines[:2])):
        got = [(n(m.group(1)), ln) for ln in lines for m in OIL_CLOSE.finditer(ln)]
    elif way == "คริปโต":
        got = [(n(m.group(1)), ln) for ln in lines[:3] if re.search(r"เวลา\s*\d{1,2}[.:]\d{2}", ln) and (m := COIN_DAY.search(ln))]
    if got:
        pct, ln = max(got)
        if pct > LINE:
            return {"ผ่าน": True, "เหตุ": f"{way}ขยับ {pct:.2f}% ในวันเดียว เกิน {LINE:g}%", "ทาง": way, "%": pct, "บรรทัด": ln}
        return no(way, f"{way}ขยับ {pct:.2f}% ไม่เกิน {LINE:g}%")
    big = lambda s: any(n(m.group(2)) > LINE or (m.group(1) in ("กว่า", "เกิน") and n(m.group(2)) >= LINE) for m in HEAD_PCT.finditer(s))  # noqa: E731
    if way != "ตราสารหนี้ไทย" and FULL_CLOSE.search(head + " ".join(lines[:2])) and not re.search(r"เปิด(?!เผย)|เช้า", head) \
            and (big(head) or any(big(ln) or any(n(m.group(1)) > LINE for m in CLOSE.finditer(ln)) for ln in lines[:2])):
        return None  # ปิดตลาดและมี % เกินเส้นในหัวข่าวหรือสองบรรทัดแรก แต่โปรแกรมไม่รู้จักตัวเลขนี้ (ดัชนีอื่น ทองโลก บาท) → ให้ AI อ่าน
    return no(way, f"{way} · ไม่ใช่ราคาปิดทั้งวัน หรือข่าวไม่บอกว่าขยับกี่ % ในวันเดียว")


