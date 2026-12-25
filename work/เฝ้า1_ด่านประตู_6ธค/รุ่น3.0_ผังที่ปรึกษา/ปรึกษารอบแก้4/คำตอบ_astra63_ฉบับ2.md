คุณTop ครับ **ผมเปลี่ยนคำแนะนำเดิมในเรื่องสำคัญที่สุด คือให้รื้อตัวเช็กคำก่อนแก้คำถาม Luna และยังไม่ควรใช้รุ่น 3 ปัจจุบันกับข่าว 234 เรื่อง**

ปัญหาที่เพิ่งพบใหญ่กว่าดีเซลกับ TISA มาก เพราะกระทบข่าวถึง 92.3% ของกองที่กำลังจะคัด

ผมเรียกชุดแก้ในคำตอบนี้ว่า **รุ่น 3.1** เพื่อแยกผลการทดลองออกจากรุ่น 3 เดิม

ผมใช้เฉพาะข้อความที่คุณTop แนบมา ไม่เปิดไฟล์ ไม่รันคำสั่ง ไม่แก้ไฟล์ และไม่เรียกโมเดลอื่น โค้ดข้างล่างจึงผ่านการตรวจด้วยการอ่านและไล่เงื่อนไข แต่ยังไม่ได้ผ่านการรันจริงครับ

# 1. ทบทวนต้นเหตุเมื่อเห็นข่าวจริง

| เรื่อง | คำวินิจฉัยใหม่ |
|---|---|
| ข่าวอังกฤษ | ตัวตรวจหลักฐานเป็นต้นเหตุระดับโครงสร้าง ต้องแก้ก่อนเรื่องอื่น |
| 002 ดีเซล | มีหลักฐานเพียงพอให้โปรแกรมช่วยตัดสินทั้งขนาดและจุดค้าง |
| 098.16 TISA | เฉลยก้ำกึ่งชอบธรรม แต่ไม่ควรรับรองวันที่ |
| 045 ญี่ปุ่น | ต้องระวังการตีความข้อกำหนดขออนุญาตเป็นความเสียหาย |
| 076 และ 094 | ต้องแยกการโจมตีจริงออกจากความเสี่ยงให้ได้ทั้งสองภาษา |
| การแกว่ง | ยังเป็นปัญหา แต่ยังประเมินความรุนแรงของรุ่น 3 จากการถามครั้งเดียวไม่ได้ |

## 1.1 ข่าวอังกฤษ

ผมถอนข้อเสนอเดิมที่ให้เก็บตัวเช็กคำทั้งหมดไว้

สมมติ Luna อ่านข่าวอังกฤษแล้วตอบถูกต้องว่า

- ระบบถูกโจมตีจริง
- ผู้ใช้ได้รับผลโดยตรง
- มีหลักฐานอยู่ท่อน 5
- ความเสียหายเกิดขึ้นแล้ว

แต่โปรแกรมหา `ถูกโจมตี` หรือ `ข้อมูลรั่ว` ไม่พบ จึงเปลี่ยนคำตอบเป็น 9

กรณีนี้ต่อให้เปลี่ยน Luna เป็นโมเดลที่ตอบถูกทุกข้อ ก็ยังตกอยู่ดี

และยังมีปัญหาต่อเนื่องอีกหลายจุดนอกจาก `CHECK`

- `USERS` อ่าน `1.7 million passengers` ไม่ได้
- `INST` อ่าน `institutional investors only` ไม่ได้
- ข้อ 8 ตรวจคำว่า `ไทย` แต่ไม่ได้ตรวจ `Thailand`
- `DATE` อ่าน `December 17, 2026` ไม่ได้
- `GAP1` อ่าน `under investigation` ไม่ได้
- `deadline()` ของ IPO มีปัญหาวันที่เช่นเดียวกัน
- `CHECK[5]` ใช้ `re.I` จึงมีโอกาสอ่าน `set` เป็นตลาดหุ้น

อีกข้อที่ต้องระวัง ผลสแกนทีละบรรทัดของคุณTop เป็นหลักฐานที่หนักแน่นมาก แต่จำนวนข่าวที่จะตกจริงยังต้องวัดผ่าน `s.near()` เพราะโปรแกรมรวมท่อนข้างเคียงด้วย

ส่วนผล 2.9 ที่อังกฤษผ่านหรือรอ 5/69 และไทย 2/22 ยังบอกไม่ได้ว่า 2.9 คัดถูกหรือผิดกี่เรื่อง เพราะเรายังไม่มีเฉลยของข่าวที่ทิ้ง

## 1.2 ดีเซล

เมื่อเห็นข้อความจริง ผมมั่นใจขึ้นมากว่าควรได้ **เจาะ**

| หลักฐาน | ท่อน |
|---|---:|
| คณะกรรมการมีมติปรับราคาขายปลีก | 2 |
| ดีเซลลด 0.70 บาทต่อลิตร | 5 |
| เบนซินไม่มีการเปลี่ยนแปลง | 7 |
| ยืนยันว่าเป็นการบรรเทาภาระค่าครองชีพประชาชน | 8 |

ข่าวอธิบายว่าราคาตลาดโลกลดลงจึงลดราคาดีเซล แต่ยังไม่ได้อธิบายชัดว่าทำไมเบนซินจึงไม่ได้รับการปรับด้วย

ตรงกับนิยามจุดค้างข้อ 2 ที่เขียนไว้แล้ว

อีกจุดที่เห็นเมื่ออ่านโค้ดคือ `gap2()` เดิมตรวจเพียงว่ามีผลสองแบบที่ขัดกันและมีคำเชื่อม ยังไม่ได้พิสูจน์ว่าสินค้าสองชนิดต่างกันจริง

ดังนั้นการเอา `gap2()` เดิมไปวนค้นทั้งข่าวอัตโนมัติจะเสี่ยงมาก

## 1.3 TISA

**ผมยังยืนยันเฉลยก้ำกึ่งครับ**

หลักฐานในท่อน 1 มีครบเกือบทั้งหมด

- ผู้เปิดเผยเป็นผู้อำนวยการสำนักงานเศรษฐกิจการคลัง
- กระทรวงการคลังเป็นผู้เสนอ
- คณะรัฐมนตรีเป็นผู้พิจารณา
- สิ่งที่เสนอเป็นมาตรการหักลดหย่อนภาษีถาวร
- มีช่วงเวลาที่ระบุว่าจะเสนอ

แต่ข่าวไม่ได้บอกว่าใครมีสิทธิ เงื่อนไขอะไร วงเงินเท่าไร

การตอบขอบเขต 4 ของ Luna จึงสมเหตุสมผล

ผมพบอีกจุดที่สำคัญมาก ข่าวเขียนว่า

> ภายในเดือน ธ.ค.2570 นี้ กระทรวงการคลัง จะเสนอ

และ

> ให้มีผลบังคับใช้ตั้งแต่วันที่ 1 ม.ค.2570 เป็นต้นไป

ลำดับเวลาน่าสงสัยอย่างชัดเจน อาจเป็นการเขียนปีผิด หรือกำลังพูดถึงการมีผลย้อนหลัง เราไม่มีหลักฐานให้เลือกอย่างใดอย่างหนึ่ง

ดังนั้นผลที่เหมาะสมคือ

**ก้ำกึ่ง · รอมติ ครม. · ขอบเขตยังไม่ทราบ · ต้องตรวจสอบลำดับวันที่**

ห้ามโปรแกรมแก้ปีให้เอง และห้ามนำวันที่ดังกล่าวไปเร่งข่าวเป็นเจาะ

---

# 2. ข่าวอังกฤษ ผมเลือกทางเดียว

## ให้ Luna อ่านความหมาย แล้วให้โปรแกรมตรวจสิ่งที่พิสูจน์ได้จากต้นฉบับ

ใช้กฎเดียวกันทั้งภาษาไทยและอังกฤษ

| สิ่งที่ตรวจ | ให้ใครรับผิดชอบ |
|---|---|
| ท่อนมีจริงและเป็นเนื้อข่าว | โปรแกรม |
| คนกลุ่มไหนได้รับผล | Luna |
| เหตุการณ์ถึงผู้อ่านอย่างไร | Luna |
| สิทธิ กฎ คำเตือน หรือคู่สัญญาเปลี่ยนอย่างไร | Luna |
| ราคามีตัวเลขและหน่วยจริง | โปรแกรม |
| ราคาสินทรัพย์มีชื่อและตัวเลข | โปรแกรม |
| ความเสียหายเกิดขึ้นจริง | Luna และโปรแกรม |
| วันสุดท้ายยังไม่ผ่านและอยู่ใน 45 วัน | โปรแกรม |
| ผลต่างที่โปรแกรมค้นเพิ่มเอง | โปรแกรมตรวจเข้ม |
| ระดับตก ก้ำกึ่ง สั้น เจาะ | โปรแกรม |

ผมจะเอาตัวเช็กคำบังคับออกจากข้อ 4, 6, 7 และคงข้อ 2 ที่ไม่มีตัวเช็กอยู่แล้ว

ข้อ 1, 3, 5, 8 ยังตรวจ เพราะมีสิ่งสำคัญที่ตรวจซ้ำได้ และเมื่อผิดแล้วอาจทำให้เปิดข่าวผิดมาก

ด่านความเสียหาย วันสุดท้าย และจุดค้างยังมีตัวเช็กสองภาษา เพราะเป็นทางลัดที่ช่วยให้ข่าวกลุ่มแคบผ่าน หรือเลื่อนจากสั้นเป็นเจาะได้

### ทำไมไม่ใช้ใบป้าย 4.1ก เป็นตัวตรวจหลัก

ใบป้ายมีประโยชน์มาก แต่มีข้อจำกัดสามข้อ

1. เป็นข้อความที่ AI เขียนใหม่ จึงอาจผิดไปในทิศเดียวกับ Luna
2. เหตุการณ์ 1–6 ข้ออาจตัดรายละเอียดสำคัญ เช่น ข้อยกเว้นหรือคำปฏิเสธออก
3. ไม่มีความสัมพันธ์ที่รับประกันได้ระหว่างประโยคไทยในใบป้ายกับเลขท่อนที่ Luna ชี้

ตัวอย่าง Rosebank ยิ่งแสดงให้เห็นชัด การมีคำว่า `รัฐบาล` กับ `เลื่อนการตัดสินใจ` ในใบป้ายยังไม่พอจะบอกว่าประชาชนไทยได้รับผลโดยตรง

ผมแนะนำให้ใช้ใบป้ายสำหรับ **เลือกข่าวมาทำข้อสอบ ตรวจข่าวที่น่าสงสัย และรวบรวมสาเหตุของความผิดพลาด** ได้ฟรีจากสิ่งที่จ่ายไปแล้ว แต่ไม่ใช้รับรองหลักฐานแทนต้นฉบับ

---

# 3. โค้ดพร้อมวางสำหรับ `ชุดถาม.py`

## วิธีวาง

เก็บส่วนคำถาม แบบฟอร์ม และ `show()` ทั้งหมดไว้เหมือนเดิม

แก้สองตำแหน่ง

1. แทนตั้งแต่ `DATE = re.compile(...)` ตัวแรก จนถึงก่อน `def million` ด้วยบล็อก A
2. เก็บ `million()`, `users()` และ `class Story` เดิมไว้ แล้วแทนตั้งแต่ `LAST = re.compile(...)` จนจบไฟล์ด้วยบล็อก B

เก็บ `FULLM` และ `MON` เดิมไว้ด้วย

ไม่ต้องเพิ่มไลบรารี ไม่ต้องเปลี่ยนคำตอบ Luna และไม่ต้องส่งใบป้ายเข้ามาเพิ่ม

## บล็อก A — ตัวตรวจหลักฐานสองภาษา

```python
# ===== รุ่น 3.1 : ตรวจข้อเท็จจริงจากต้นฉบับ =====

def hit(pattern, t):
    return bool(re.search(pattern, t, re.I))


USERS = re.compile(
    r"(" + P.NUM + r")\s*(ล้าน|แสน|หมื่น)?\s*"
    r"(ราย|คน|บัญชี|ผู้ใช้)"
)

EN_USERS = re.compile(
    r"(?<![\d.])(\d[\d,]*(?:\.\d+)?)\s*"
    r"(million|billion|thousand|mn|bn|m|k)?\s+"
    r"(?:users?|customers?|passengers?|accounts?|"
    r"subscribers?|people|patients?|consumers?|clients?)\b",
    re.I,
)

THAI_LINK = (
    r"ประเทศไทย|ในไทย|ของไทย|ผู้ประกอบการไทย|"
    r"บริษัทไทย|ไทย\b|"
    r"\b(?:Thailand|Thai|Bangkok)\b"
)

INST = (
    r"(?:เฉพาะ|จำกัด.{0,15}|นิยาม|บทนิยาม)"
    r"(?:ผู้ลงทุนสถาบัน|นักลงทุนสถาบัน|"
    r"ผู้ลงทุนรายใหญ่|HNW)|"
    r"\b(?:only|exclusively|restricted to|limited to)"
    r"\s+(?:qualified\s+)?"
    r"(?:institutional|professional|high[- ]net[- ]worth)"
    r"\s+investors?\b|"
    r"\b(?:institutional|professional|high[- ]net[- ]worth)"
    r"\s+investors?\s+only\b"
)

RETAIL = (
    r"ประชาชนทั่วไป|รายย่อย|ผู้ลงทุนทั่วไป|"
    r"\b(?:retail investors?|general public|"
    r"individual investors?)\b"
)

# ตัวเลขกับหน่วยต้องอยู่ติดกันพอที่จะเป็นจำนวนเดียวกัน
AMOUNT = (
    r"(?:[$£€¥฿]\s*\d[\d,]*(?:\.\d+)?|"
    r"\b(?:USD|THB|EUR|GBP|JPY|CNY)\s*\d[\d,]*(?:\.\d+)?|"
    r"\d[\d,]*(?:\.\d+)?\s*"
    r"(?:บาท|สตางค์|สต\.|ดอลลาร์|ดอลล์|"
    r"ยูโร|เยน|หยวน|เปอร์เซ็นต์|%|"
    r"baht\b|satang\b|cents?\b|dollars?\b|"
    r"euros?\b|pence\b|percent\b|"
    r"percentage points?\b|basis points?\b|bps\b|"
    r"USD\b|THB\b|EUR\b|GBP\b)|"
    r"ร้อยละ\s*\d+(?:\.\d+)?)"
)

PRICE = (
    r"ราคา|อัตรา|ดอกเบี้ย|ภาษี|ค่าธรรมเนียม|"
    r"ค่าบริการ|ค่าไฟ|ค่าโดยสาร|ค่าปรับ|"
    r"ค่าเช่า|ค่าจ้าง|เงินเดือน|ปันผล|"
    r"ต่อลิตร|ต่อหน่วย|ลิตรละ|"
    r"\b(?:prices?|rates?|interest|tariffs?|fares?|"
    r"fees?|charges?|tax(?:es)?|rent|wages?|"
    r"salary|dividends?|premiums?|tolls?|"
    r"per litre|per liter|per unit|per kwh)\b"
)

CORPORATE_TARGET = (
    r"เป้าหมาย.{0,20}(?:ROE|ผลตอบแทน)|"
    r"\b(?:ROE|ROA|return on equity|profit target|"
    r"revenue target|project value|capital expenditure)\b"
)


def price_ok(t):
    if not (hit(AMOUNT, t) and hit(PRICE, t)):
        return False
    if hit(CORPORATE_TARGET, t) and not hit(
        r"ราคาขายปลีก|ค่าโดยสาร|ค่าไฟ|ค่าบริการ|"
        r"\b(?:retail prices?|fares?|customer rates?)\b", t
    ):
        return False
    return True


ASSET = (
    r"บาท/ดอลลาร์|ทองคำแท่ง|น้ำมันดิบ|"
    r"หุ้นละ|ต่อหุ้น|ดัชนี|"
    r"\b(?:shares?|stocks?|bonds?|gold|brent|"
    r"crude oil|bitcoin|ethereum|nasdaq|"
    r"dow jones|nikkei|hang seng|"
    r"ftse|s&p\s*500|stock index)\b"
)

MOVE = (
    r"ปรับขึ้น|ปรับลง|เพิ่มขึ้น|ลดลง|"
    r"ปิดที่|ปิดบวก|ปิดลบ|พุ่ง|ร่วง|"
    r"\b(?:rose|fell|gained|lost|climbed|"
    r"dropped|slid|jumped|surged|declined|"
    r"advanced|closed|traded|up|down)\b"
)


def asset_ok(t):
    # ชื่อย่อเหล่านี้ต้องตรงตัวใหญ่เล็ก
    named = (
        bool(re.search(r"\bSET\b|\bmai\b|\[[A-Z]{2,8}\]", t))
        or hit(ASSET, t)
        or any(
            re.search(
                rf"(?<![A-Za-z]){re.escape(name)}(?![A-Za-z])",
                t,
            )
            for name in P.INDEX.values()
            if name
        )
    )
    return bool(named and hit(r"\d", t) and hit(MOVE, t))


ATTACK = (
    r"ถูกลักลอบนำออก|(?:ถูก|ได้)ขโมยข้อมูล|"
    r"ถูกขโมย|ถูกเข้าถึงโดยไม่ได้รับอนุญาต|"
    r"ข้อมูล.{0,65}รั่วไหล|ข้อมูลรั่ว|"
    r"ถูก(?:แฮก|แฮ็ก|โจมตี|เจาะระบบ)|"
    r"ใช้โจมตีจริง|เริ่มโจมตีแล้ว|"
    r"\b(?:was|were|has been|have been|had been)\s+"
    r"(?:stolen|leaked|exposed|breached|hacked|"
    r"compromised|exfiltrated|attacked)\b|"
    r"\b(?:attackers?|hackers?)\s+"
    r"(?:stole|accessed|breached|exfiltrated)\b|"
    r"\b(?:confirmed|suffered|reported|disclosed)\s+"
    r"(?:a\s+)?(?:data breach|cyberattack|cyber attack)\b|"
    r"\b(?:actively exploited|being exploited|"
    r"exploited in the wild|unauthorized access occurred)\b"
)

UNCERTAIN = (
    r"ไม่มีข้อมูล.{0,60}รั่วไหล|ไม่พบหลักฐาน|"
    r"ยังไม่ยืนยัน|ตรวจสอบว่า|หรือไม่|"
    r"(?:อาจ|เสี่ยง|หาก|ป้องกัน).{0,35}"
    r"(?:ขโมย|โจมตี|รั่ว|แฮก|แฮ็ก|ระงับ|เพิกถอน)|"
    r"\b(?:may|might|could|would|possibly|potentially|"
    r"risk of|at risk|if|whether|unconfirmed|"
    r"no evidence|no indication|denied|"
    r"was not|were not|has not|have not|"
    r"did not|not been|no data|no breach)\b"
)

STOPPED = (
    r"สั่งพัก|ถูกพัก|พักการซื้อขาย|ระงับ|"
    r"ถูกเพิกถอน|สั่งเพิกถอน|ถูกยกเลิก|"
    r"สั่งปิด|ถูกปิด|ปิดกิจการ|อายัด|ยึดทรัพย์|"
    r"หยุดให้บริการ|ปิดให้บริการ|"
    r"\b(?:suspended|halted|revoked|cancelled|"
    r"canceled|frozen|shut down|closed permanently|"
    r"ordered to close|ceased operations|"
    r"trading suspension|service suspension)\b"
)

INSOLVENT = (
    r"ผิดนัดชำระ|ล้มละลาย|ฟื้นฟูกิจการ|เลิกกิจการ|"
    r"\b(?:defaulted|filed for bankruptcy|"
    r"declared bankrupt|entered administration|"
    r"entered liquidation|went bankrupt|"
    r"ceased operations)\b"
)

RESTRICT = (
    r"ระงับ|สั่งห้าม|ถูกห้าม|สั่งจำกัด|"
    r"ถูกจำกัด|สั่งพัก|เพิกถอน|ไม่ได้รับอนุญาต|"
    r"\b(?:suspended|halted|banned|restricted|"
    r"blocked|prohibited|revoked|barred|"
    r"ordered to stop)\b"
)

GAP1 = (
    r"(?:อยู่ระหว่าง|ระหว่างการ|กำลัง|เร่ง).{0,35}?"
    r"(?:พิจารณา|เจรจา|ตรวจสอบ|สอบสวน|สืบสวน)|"
    r"รอผล|ยังไม่ได้ข้อสรุป|ผลการตรวจสอบเบื้องต้น|"
    r"\b(?:under investigation|under review|"
    r"under consideration|being investigated|"
    r"investigation is ongoing|investigation continues|"
    r"investigating|in negotiations|in talks|"
    r"pending approval|awaiting a decision|"
    r"awaiting approval|yet to decide|"
    r"remains unresolved)\b"
)


def clauses(t):
    return [
        x.strip()
        for x in re.split(
            r"[。！？!?;\n]|(?<!\d)\.(?=\s+[A-Z])|"
            r"แต่(?:ไม่|ยัง)|อย่างไรก็ตาม|"
            r"\bbut\b|\bhowever\b",
            t,
            flags=re.I,
        )
        if x.strip()
    ]


def confirmed(pattern, t):
    return any(
        hit(pattern, x) and not hit(UNCERTAIN, x)
        for x in clauses(t)
    )


def attacked(t):
    return confirmed(ATTACK, t)


def hurt1(t):
    return any(
        (
            hit(STOPPED, x)
            or bool(re.search(r"\bSP\b", x))
        )
        and not hit(UNCERTAIN, x)
        and not hit(
            r"ขออนุญาตก่อน|อนุมัติล่วงหน้า|"
            r"\b(?:prior approval|prior permission)\b", x
        )
        for x in clauses(t)
    )


# ข้อ 2, 4, 6, 7 ให้ Luna ตัดสินความหมาย
# ทุกข้อยังต้องมีเลขท่อนที่ใช้ได้
CHECK = {
    1: price_ok,
    3: attacked,
    5: asset_ok,
    8: lambda t: hit(RESTRICT, t),
}

HURT = {
    1: hurt1,
    2: attacked,
    3: lambda t: confirmed(INSOLVENT, t),
}
```

## บล็อก B — วันที่ ขนาด จุดค้าง และกฎตัดสิน

```python
# ===== รุ่น 3.1 : วันที่สองภาษา =====

EN_MON = {}
for _i, _name in enumerate(
    (
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December",
    ),
    1,
):
    EN_MON[_name.lower()] = _i
    EN_MON[_name[:3].lower()] = _i

EN_MON["sept"] = 9

_TH_MONTH = "|".join(
    sorted(map(re.escape, MON), key=len, reverse=True)
)
_EN_MONTH = "|".join(
    sorted(map(re.escape, EN_MON), key=len, reverse=True)
)

DATE = re.compile(
    rf"(?<!\d)(?:"
    rf"(?P<iso_y>20\d{{2}})-"
    rf"(?P<iso_m>\d{{1,2}})-(?P<iso_d>\d{{1,2}})"
    rf"|(?P<th_d>\d{{1,2}})\s*"
    rf"(?P<th_m>{_TH_MONTH})"
    rf"(?:\s*(?:พ\.ศ\.|ค\.ศ\.)?\s*"
    rf"(?P<th_y>25\d{{2}}|20\d{{2}}|[67]\d)(?!\d))?"
    rf"|(?P<en_d>\d{{1,2}})(?:st|nd|rd|th)?\s+"
    rf"(?P<en_m>{_EN_MONTH})\.?"
    rf"(?:,?\s+(?P<en_y>20\d{{2}}))?"
    rf"|(?P<us_m>{_EN_MONTH})\.?\s+"
    rf"(?P<us_d>\d{{1,2}})(?:st|nd|rd|th)?"
    rf"(?:,?\s+(?P<us_y>20\d{{2}}))?"
    rf")(?![A-Za-z\d])",
    re.I,
)

LAST = re.compile(
    r"(?:วันสุดท้าย|ภายใน|ไม่เกิน|จนถึง|ถึง|"
    r"\bby|\buntil|\bthrough|\bno later than|"
    r"\bdeadline(?: is| of|:)?|"
    r"\bends?(?: on)?|\bcloses?(?: on)?|"
    r"\blast day(?: is)?|[-–])"
    r"\s*(?:วัน)?(?:ที่)?\s*$",
    re.I,
)

START = (
    r"ตั้งแต่(?:วัน)?(?:ที่)?\s*$|"
    r"(?:\beffective(?: from| on)?|"
    r"\bstarting(?: on)?|\bbeginning(?: on)?|"
    r"\bfrom)\s*$"
)

ACTION = (
    r"จองซื้อ|ซื้อขาย|ใช้สิทธิ|รับเงิน|"
    r"ยื่นคำขอ|ยื่นขอรับสิทธิ|ลงทะเบียน|"
    r"ยืนยันตัวตน|เปลี่ยนรหัสผ่าน|ติดตั้งอัปเดต|"
    r"\b(?:apply|register|claim|redeem|subscribe|"
    r"trade|buy|sell|exercise|withdraw|"
    r"submit applications?|reset passwords?|"
    r"install updates?|update|subscription|"
    r"applications?|trading)\b"
)

COMMENT = (
    r"แสดงความคิดเห็น|ส่งความเห็น|รับฟังความคิดเห็น|"
    r"รับฟังความเห็น|"
    r"\b(?:public consultation|public comments?|"
    r"submit comments?|feedback period|"
    r"public hearing|comment period)\b"
)


def _read_date(m, at):
    if m["iso_y"]:
        day = int(m["iso_d"])
        month = int(m["iso_m"])
        year = int(m["iso_y"])
    elif m["th_d"]:
        day = int(m["th_d"])
        month = MON[m["th_m"]]
        year = int(m["th_y"]) if m["th_y"] else None
        if year is not None:
            if year >= 2400:
                year -= 543
            elif year < 100:
                year += 1957
    else:
        day = int(m["en_d"] or m["us_d"])
        month = EN_MON[(m["en_m"] or m["us_m"]).lower()]
        raw = m["en_y"] or m["us_y"]
        year = int(raw) if raw else None

    try:
        if year is None:
            return P.near_date(day, month, at)
        return datetime(year, month, day).date()
    except (ValueError, OverflowError):
        return None


def _piece(s, k):
    if type(k) is not int or k <= 0 or not s.valid(k):
        return ""
    return s.p[k]["ข้อความ"].strip()


def _get_deadline(s, k, ipo=False):
    if not _piece(s, k):
        return False, "ไม่มีท่อนวันที่"

    at = s.n["เวลา"]
    found = []

    for t in dict.fromkeys((_piece(s, k), s.near(k))):
        prev = 0

        for m in DATE.finditer(t):
            left = t[max(prev, m.start() - 110):m.start()]
            right = t[m.end():m.end() + 45]
            prev = m.end()

            if hit(START, left):
                continue
            if hit(COMMENT, left + right):
                continue

            strong = bool(LAST.search(left[-45:]))

            if not ipo and not strong:
                continue

            if not ipo and not hit(ACTION, left + right):
                continue

            if hit(
                r"คาดว่า|อาจเลื่อน|ยังไม่ยืนยัน|"
                r"\b(?:expected|tentative|estimated|"
                r"proposed|subject to approval)\b",
                left,
            ):
                continue

            d = _read_date(m, at)
            if d and 0 <= (d - at.date()).days <= 45:
                found.append((strong, d))

        if found:
            break

    if not found:
        return False, "ไม่มีวันสุดท้ายที่ยืนยันได้"

    strong = any(flag for flag, _ in found)
    d = max(d for flag, d in found if flag == strong)
    return True, str(d)


def deadline(s: Story, k: int) -> tuple[bool, str]:
    return _get_deadline(s, k, ipo=True)


def last_day(s: Story, k: int) -> tuple[bool, str]:
    return _get_deadline(s, k)


# ===== ขนาดผู้รับผล =====

def _users_all(t):
    result = users(t)
    scale = {
        "": 1,
        "k": 1e3,
        "thousand": 1e3,
        "million": 1e6,
        "mn": 1e6,
        "m": 1e6,
        "billion": 1e9,
        "bn": 1e9,
    }

    for m in EN_USERS.finditer(t):
        value = float(m.group(1).replace(",", ""))
        unit = (m.group(2) or "").lower()
        result = max(result, value * scale[unit])

    return result


AUTH = (
    r"คณะกรรมการบริหาร|คณะกรรมการกำกับ|"
    r"คณะรัฐมนตรี|ครม\.|กระทรวง|รัฐบาล|"
    r"หน่วยงานกำกับ|การไฟฟ้า|การประปา|"
    r"ธนาคารแห่งประเทศไทย|"
    r"\b(?:government|cabinet|ministry|"
    r"regulator|regulatory commission|"
    r"regulatory authority|central bank|"
    r"energy commission|transport authority|"
    r"monetary policy committee)\b"
)

DECIDED = (
    r"มีมติ|เห็นชอบ|อนุมัติ|ประกาศปรับ|"
    r"ประกาศลด|ประกาศขึ้น|กำหนดให้|"
    r"\b(?:approved|decided|announced|ordered|"
    r"adopted|voted to|authorised|authorized)\b"
)

PUBLIC_PRICE = (
    r"ราคาขายปลีก|ราคากลาง|ราคาเพดาน|"
    r"ค่าไฟ|ค่าโดยสาร|ค่าน้ำประปา|"
    r"อัตราค่าบริการ|ค่าผ่านทาง|"
    r"\b(?:retail prices?|regulated prices?|"
    r"price caps?|electricity tariffs?|"
    r"water tariffs?|public transport fares?|"
    r"bus fares?|rail fares?|toll rates?)\b"
)

LIMITED = (
    r"เฉพาะ(?:ผู้|ลูกค้า|สมาชิก|บริษัท|โรงงาน|"
    r"พื้นที่|จังหวัด|โครงการ|ราย|กลุ่ม)|"
    r"จำกัดเฉพาะ|ผู้ลงทะเบียนเท่านั้น|"
    r"บริษัทเดียว|แห่งเดียว|รายเดียว|"
    r"ในนิคม|ในเขตพื้นที่|เฉพาะใน|"
    r"โครงการนำร่อง|พื้นที่นำร่อง|"
    r"\b(?:only for|limited to|restricted to|"
    r"exclusive to|registered users only|"
    r"members only|one company|a single company|"
    r"one factory|a single project|"
    r"pilot project|pilot area|industrial estate|"
    r"selected customers|eligible subscribers only)\b"
)

TAX_POLICY = (
    r"มาตรการ.{0,35}(?:ลดหย่อนภาษี|หักลดหย่อน|"
    r"ยกเว้นภาษี|คืนภาษี)|"
    r"(?:ลดหย่อนภาษี|หักลดหย่อนภาษี).{0,20}"
    r"(?:ถาวร|ทั่วไป|บุคคลธรรมดา)|"
    r"\b(?:personal income tax relief|"
    r"personal tax deduction|tax deduction scheme|"
    r"individual tax allowance|income tax exemption)\b"
)

PROPOSAL = (
    r"จะเสนอ|เตรียมเสนอ|เสนอให้|"
    r"พิจารณาอนุมัติ|"
    r"\b(?:will propose|plans to submit|"
    r"will submit|seek cabinet approval|"
    r"for cabinet approval)\b"
)

WAIT_MONTH = (
    rf"(?:ภายในเดือน|เดือน|ภายใน)\s*(?:{_TH_MONTH})"
    rf"\s*(?:พ\.ศ\.\s*)?(?:25\d{{2}}|[67]\d)|"
    rf"\b(?:in|by|before)\s+(?:{_EN_MONTH})"
    rf"\.?\s+20\d{{2}}\b"
)


def _public_price(s, j):
    if not (
        j["สถานะ"] == 1
        and j["ทาง"] == 1
        and j["บทบาท"] in (1, 2, 3, 5)
        and j["เปลี่ยน"] == 1
        and j["ขอบเขต"] != 3
        and j["ขนาด"] != "จำกัด"
    ):
        return False

    main = _piece(s, j["หลัก"])
    change = _piece(s, j["หลักฐานเปลี่ยน"])
    context = " ".join(
        dict.fromkeys((
            s.para(j["หลัก"]),
            s.para(j["หลักฐานเปลี่ยน"]),
            _piece(s, j["หลักฐานขอบเขต"]),
        ))
    )

    return (
        hit(AUTH, main)
        and hit(DECIDED, main)
        and hit(PUBLIC_PRICE, main)
        and price_ok(main)
        and price_ok(change)
        and not hit(LIMITED, context)
        and not hit(INST, context)
    )


def _public_wait(s, j, b):
    w = b["รอ"]
    if not (
        j["สถานะ"] == 3
        and j["ทาง"] == 1
        and j["บทบาท"] == 5
        and j["เปลี่ยน"] == 2
        and j["ขอบเขต"] in (2, 4)
        and j["ขนาด"] != "จำกัด"
        and w["เลือก"] in (1, 2)
        and _piece(s, w["ท่อน"])
    ):
        return False

    t = _piece(s, w["ท่อน"])
    main = _piece(s, j["หลัก"])
    change = _piece(s, j["หลักฐานเปลี่ยน"])

    if not (
        hit(AUTH, t)
        and hit(PROPOSAL, t)
        and hit(TAX_POLICY, change)
        and hit(TAX_POLICY, main)
    ):
        return False

    if hit(
        LIMITED + "|" + INST,
        s.para(w["ท่อน"]) + " " + main + " " + change,
    ):
        return False

    if w["เลือก"] == 2:
        if not (DATE.search(t) or hit(WAIT_MONTH, t)):
            return False

    return True


# ===== จุดค้าง =====

PAIR_MARK = (
    r"(?:(?<=\s)|^)ส่วน(?=\s)|ในขณะที่|ขณะที่|"
    r"แต่สำหรับ|ต่างจาก|"
    r"\b(?:while|whereas|but|in contrast|"
    r"by contrast|unlike)\b"
)

PAIR_WORDS = [
    ("คง",
     r"ไม่มีการเปลี่ยนแปลง|ไม่เปลี่ยนแปลง|"
     r"คงเดิม|ไม่ปรับ|ไม่ลด|"
     r"\b(?:unchanged|remained flat|held steady|"
     r"no change|kept at|did not change)\b"),
    ("ไม่ได้",
     r"ไม่ได้รับ|ไม่ได้สิทธิ|"
     r"\b(?:not eligible|did not receive|"
     r"will not receive|excluded from)\b"),
    ("ห้าม",
     r"ไม่อนุญาต|สั่งห้าม|ถูกห้าม|"
     r"\b(?:banned|prohibited|not permitted)\b"),
    ("เพิ่ม",
     r"ปรับขึ้น|ขึ้นราคา|เพิ่มขึ้น|ปรับเพิ่ม|"
     r"\b(?:raised|increased|rose|hiked)\b"),
    ("ลด",
     r"ปรับลด|ลดลง|ลดราคา|ราคาขายปลีกลด|"
     r"\b(?:cut|reduced|lowered|fell|decreased)\b"),
    ("เปิด",
     r"เปิดให้|เปิดบริการ|"
     r"\b(?:opened|reopened)\b"),
    ("ปิด",
     r"ปิดให้|ปิดบริการ|หยุดให้บริการ|"
     r"\b(?:closed|suspended)\b"),
    ("อนุญาต",
     r"อนุญาต|"
     r"\b(?:allowed|permitted|authorised|authorized)\b"),
    ("ได้",
     r"ได้รับสิทธิ|ได้รับเงิน|"
     r"\b(?:eligible|received|will receive)\b"),
]

PAIRS = {
    frozenset(x) for x in [
        ("เพิ่ม", "ลด"),
        ("เพิ่ม", "คง"),
        ("ลด", "คง"),
        ("อนุญาต", "ห้าม"),
        ("เปิด", "ปิด"),
        ("ได้", "ไม่ได้"),
    ]
}

OTHER_EVENT = (
    r"ครั้งก่อน|รอบก่อน|เดือนก่อน|ปีก่อน|"
    r"มติเดิม|มติอีก|อีกมติ|คนละมติ|"
    r"อีกเหตุการณ์|เมื่อปีที่แล้ว|สัปดาห์ก่อน|"
    r"คาดว่า|คาดการณ์|"
    r"\b(?:previously|last week|last month|"
    r"last year|earlier decision|previous decision|"
    r"separate decision|another decision|"
    r"independently|forecast|expected to)\b"
)

DIFF_REASON = (
    r"สาเหตุที่.{0,60}(?:ไม่ลด|ไม่ปรับ|แตกต่าง)|"
    r"เหตุที่.{0,60}(?:ไม่ลด|ไม่ปรับ|แตกต่าง)|"
    r"ที่ไม่ได้ปรับ.{0,30}(?:เพราะ|เนื่องจาก)|"
    r"ความแตกต่าง.{0,30}(?:เกิดจาก|เนื่องจาก)|"
    r"\b(?:difference was due to|reason for the difference|"
    r"reason for leaving|unchanged because|"
    r"unchanged due to|excluded because)\b"
)

# ครอบครัวที่ยืนยันได้ว่าต่างชนิดหรือต่างกลุ่ม
# ใช้กับการจับคู่เท่านั้น ไม่ใช้ตัดสินขนาด
FAMILIES = (
    {
        "ดีเซล": r"ดีเซล|\bdiesel\b",
        "เบนซิน": r"เบนซิน|แก๊สโซฮอล์|\b(?:petrol|gasoline|gasohol)\b",
        "ก๊าซ": r"ก๊าซหุงต้ม|\b(?:LPG|cooking gas)\b",
    },
    {
        "ครัวเรือน": r"ครัวเรือน|บ้านอยู่อาศัย|\b(?:households?|residential)\b",
        "ธุรกิจ": r"ภาคธุรกิจ|เชิงพาณิชย์|\b(?:businesses|commercial)\b",
        "อุตสาหกรรม": r"ภาคอุตสาหกรรม|โรงงาน|\b(?:industrial|factories)\b",
    },
    {
        "รถเมล์": r"รถเมล์|รถโดยสารประจำทาง|\bbus(?:es)?\b",
        "รถไฟ": r"รถไฟฟ้า|รถไฟ|\b(?:rail|train|metro)\b",
        "เรือ": r"เรือโดยสาร|\b(?:ferry|ferries)\b",
    },
    {
        "รายย่อย": r"รายย่อย|\bretail investors?\b",
        "สถาบัน": r"ผู้ลงทุนสถาบัน|\binstitutional investors?\b",
    },
    {
        "ผู้ใหญ่": r"ผู้ใหญ่|\badults?\b",
        "เด็ก": r"เด็ก|\bchildren\b|\bchild\b",
        "สูงอายุ": r"ผู้สูงอายุ|\b(?:seniors?|elderly)\b",
    },
)


def outcomes(t):
    got = set()
    for name, pattern in PAIR_WORDS:
        if hit(pattern, t):
            got.add(name)
            t = re.sub(pattern, " ", t, flags=re.I)
    return got


def _different_groups(left, right):
    for family in FAMILIES:
        a = {name for name, pat in family.items() if hit(pat, left)}
        b = {name for name, pat in family.items() if hit(pat, right)}
        if len(a) == 1 and len(b) == 1 and a != b:
            return True
    return False


def _clash(a, b):
    return any(
        frozenset((x, y)) in PAIRS
        for x in a
        for y in b
    )


def _same_context(s, k1, k2):
    if not (_piece(s, k1) and _piece(s, k2)):
        return False

    if abs(k1 - k2) > 3:
        return False

    if s.p[k1]["ย่อหน้า"] == s.p[k2]["ย่อหน้า"]:
        return True

    # ยอมข้ามย่อหน้าเมื่อข่าวยืนยันว่าเป็นมติเดียวกัน
    return hit(
        r"มติเดียวกัน|ภายใต้มติดังกล่าว|ตามมติดังกล่าว|"
        r"\b(?:same decision|same resolution|"
        r"under the same measure)\b",
        _piece(s, k2),
    )


def _pair_in_text(t):
    if hit(OTHER_EVENT, t) or hit(DIFF_REASON, t):
        return False

    parts = [
        x.strip()
        for x in re.split(PAIR_MARK, t, flags=re.I)
        if x.strip()
    ]

    for left, right in zip(parts, parts[1:]):
        if not _different_groups(left, right):
            continue
        if hit(r"เพราะ|เนื่องจาก|\bbecause\b|\bdue to\b", right):
            continue
        a, b = outcomes(left), outcomes(right)
        if len(a) == 1 and len(b) == 1 and _clash(a, b):
            return True

    return False


def gap2(s: Story, k1: int, k2: int) -> bool:
    if not _same_context(s, k1, k2):
        return False

    if k1 == k2:
        return _pair_in_text(_piece(s, k1))

    left, right = _piece(s, k1), _piece(s, k2)
    if _pair_in_text(left) or _pair_in_text(right):
        return True

    return _pair_in_text(left + " " + right)


def _auto_price_pair(s, j):
    """
    ใช้เฉพาะราคาสาธารณะที่ผ่านการรับรองแล้ว
    รับเฉพาะคู่ เพิ่ม/ลด กับ คง
    ผูกสินค้าฝั่งแรกกับมติและท่อนราคา
    ฝั่งสองต้องอยู่ในย่อหน้าเดียวกับท่อนราคา
    """
    if not j["ราคาสาธารณะ"]:
        return None

    k = j["หลักฐานเปลี่ยน"]
    main = _piece(s, j["หลัก"])
    first = _piece(s, k)

    whole = s.para(k)
    if hit(OTHER_EVENT, whole) or hit(DIFF_REASON, whole):
        return None

    direction = outcomes(main) & {"เพิ่ม", "ลด"}
    actual = outcomes(first) & {"เพิ่ม", "ลด"}

    if len(direction) != 1 or direction != actual:
        return None

    for family in FAMILIES:
        common = {
            name for name, pat in family.items()
            if hit(pat, main) and hit(pat, first)
        }

        if len(common) != 1:
            continue

        base = next(iter(common))

        for other in range(k, k + 3):
            if not _same_context(s, k, other):
                continue

            t = _piece(s, other)

            for m in re.finditer(PAIR_MARK, t, re.I):
                right = t[m.end():]
                right = re.split(
                    PAIR_MARK, right, maxsplit=1, flags=re.I
                )[0]

                if hit(
                    r"เพราะ|เนื่องจาก|\bbecause\b|\bdue to\b",
                    right,
                ):
                    continue

                if hit(OTHER_EVENT, right):
                    continue

                groups = {
                    name for name, pat in family.items()
                    if hit(pat, right)
                }

                if len(groups) != 1 or base in groups:
                    continue

                if outcomes(right) == {"คง"}:
                    return k, other

    return None


# ===== รอบแรก =====

def judge1(s: Story, a: dict) -> dict:
    notes = []

    st, way, role, scope, ch = (
        a[q]["เลือก"] for q in (
            "สถานะ", "ทางถึงผู้อ่าน", "บทบาท",
            "ขอบเขต", "อะไรเปลี่ยน",
        )
    )

    main_k = a["ประโยคหลัก"]
    scope_k = a["ขอบเขต"]["ท่อน"]
    change_k = a["อะไรเปลี่ยน"]["ท่อน"]
    way_k = a["ทางถึงผู้อ่าน"]["ท่อน"]

    if scope != 4 and not _piece(s, scope_k):
        notes.append(f"ขอบเขต {scope} ไม่มีท่อน → 4")
        scope = 4

    if ch != 9:
        bad = not _piece(s, change_k)

        if not bad and ch in CHECK:
            bad = not CHECK[ch](s.near(change_k))

        if ch == 8 and not bad:
            bad = not (
                way == 1
                and hit(
                    THAI_LINK,
                    _piece(s, change_k) + " " + _piece(s, way_k),
                )
            )

        if bad:
            notes.append(f"อะไรเปลี่ยน {ch} หลักฐานไม่ผ่าน → 9")
            ch = 9

    main = s.para(main_k) if _piece(s, main_k) else ""
    name = (
        s.para(scope_k)
        if scope != 4 and _piece(s, scope_k)
        else ""
    )

    inst = (
        hit(INST, main + " " + name)
        and not hit(RETAIL, main + " " + name)
    )

    big = None
    if name and (scope == 2 or way == 2):
        count = _users_all(name)
        big = million(name)
        if not big and count >= 100_000:
            big = f"ผู้ใช้ {count:,.0f}"

    if scope == 3 or inst:
        size = "จำกัด"
    elif role == 6:
        size = "แคบ"
    elif way == 2:
        size = "กว้าง" if big else "แคบ"
    elif (
        (scope == 1 and role <= 5)
        or (scope == 2 and big)
    ):
        size = "กว้าง"
    else:
        size = "แคบ"

    missing = [
        q for q, k in (
            ("ประโยคหลัก", main_k),
            ("สถานะ", a["สถานะ"]["ท่อน"]),
            ("ทางถึงผู้อ่าน", way_k),
            ("บทบาท", a["บทบาท"]["ท่อน"]),
        )
        if not _piece(s, k)
    ]

    why = (
        "ไม่มีคนที่รับผลโดยตรง" if role >= 7 else
        "ไม่ถึงผู้อ่านโดยตรง" if way >= 3 else
        "เป็นความเห็นหรือคาดการณ์" if st == 4 else
        "ไม่มีอะไรเปลี่ยน" if ch == 9 else
        f"ไม่มีท่อนยืนยัน {' '.join(missing)}" if missing else
        ""
    )

    j = {
        "ผล": "ตก" if why else "ต่อ",
        "เหตุ": why,
        "ขนาด": size,
        "ชื่อใหญ่": big,
        "เปลี่ยน": ch,
        "สถานะ": st,
        "ขอบเขต": scope,
        "ทาง": way,
        "บทบาท": role,
        "หมายเหตุ": notes,
        "หลัก": main_k,
        "หลักฐานเปลี่ยน": change_k,
        "หลักฐานขอบเขต": scope_k,
        "ราคาสาธารณะ": False,
    }

    if not why and _public_price(s, j):
        j["ราคาสาธารณะ"] = True
        if size != "กว้าง":
            j["ขนาด"] = "กว้าง"
            notes.append(
                "มีมติราคาสาธารณะพร้อมจำนวนและหน่วย "
                "รับรองขนาดกว้างโดยคงขอบเขตเดิม"
            )

    return j


# ===== รอบสอง =====

def judge2(s: Story, j: dict, b: dict) -> dict:
    if j["ผล"] != "ต่อ":
        return {"ผล": "ตก", "เหตุ": j["เหตุ"]}

    wide = j["ขนาด"] == "กว้าง"
    st = j["สถานะ"]

    if st == 3:
        w = b["รอ"]

        normal = (
            wide
            and j["เปลี่ยน"] in (1, 2)
            and w["เลือก"] in (1, 2, 3)
            and bool(_piece(s, w["ท่อน"]))
        )

        public = _public_wait(s, j, b)

        if public:
            return {
                "ผล": "ก้ำกึ่ง",
                "เหตุ": (
                    "รอมาตรการภาษีจากหน่วยงานรัฐ "
                    "ยังไม่รับรองขอบเขตหรือวันมีผล"
                ),
            }

        return {
            "ผล": "ก้ำกึ่ง" if normal else "ตก",
            "เหตุ": (
                f"ยังไม่ตัดสิน · รอแบบ {w['เลือก']} "
                f"· กลุ่ม{j['ขนาด']}"
            ),
        }

    due, when = (
        last_day(s, b["วันที่"]["ท่อน"])
        if b["วันที่"]["เลือก"] == 1 and st == 1
        else (False, "")
    )

    h = b["ความเสียหาย"]

    hurt = (
        st == 1
        and h["เลือก"] in HURT
        and bool(_piece(s, h["ท่อน"]))
        and HURT[h["เลือก"]](_piece(s, h["ท่อน"]))
    )

    if not (wide or hurt or due):
        return {
            "ผล": "ตก",
            "เหตุ": f"กลุ่ม{j['ขนาด']} ไม่เสียหาย {when}".strip(),
        }

    gate = (
        "ราคาสาธารณะ" if j["ราคาสาธารณะ"] else
        "กว้าง" if wide else
        "เสียหายแล้ว" if hurt else
        f"วันสุดท้าย {when}"
    )

    if st == 2:
        return {
            "ผล": "สั้น",
            "เหตุ": f"{gate} · รอผู้มีอำนาจตัดสิน",
        }

    if j["ขนาด"] == "จำกัด":
        return {"ผล": "สั้น", "เหตุ": f"{gate} · กลุ่มจำกัด"}

    if j["เปลี่ยน"] in (3, 4) and not due:
        return {
            "ผล": "สั้น",
            "เหตุ": f"{gate} · {CHANGES[j['เปลี่ยน']]}",
        }

    gap = b["จุดค้าง"]["เลือก"]
    k = b["จุดค้าง"]["ท่อน"]
    k2 = b["จุดค้าง_ท่อนที่สอง"]

    pending = (
        gap == 1
        and bool(_piece(s, k))
        and hit(GAP1, _piece(s, k))
    )

    pair = gap == 2 and gap2(s, k, k2)

    auto = (
        _auto_price_pair(s, j)
        if not pending and not pair
        else None
    )

    if (pending or pair or auto) and (wide or due):
        detail = (
            f"โปรแกรมพบคู่ผลต่าง [{auto[0]}] [{auto[1]}]"
            if auto else
            f"จุดค้างแบบ {gap}"
        )

        return {
            "ผล": "เจาะ",
            "เหตุ": (
                f"{gate} · {detail}"
                + (f" · วันสุดท้าย {when}" if due else "")
            ),
        }

    return {"ผล": "สั้น", "เหตุ": gate}


def judge_ipo(s: Story, a: dict) -> dict:
    due, when = (
        deadline(s, a["วันที่"]["ท่อน"])
        if a["วันที่"]["เลือก"] == 1
        else (False, "ไม่มีวันจองยืนยัน")
    )

    ok = (
        a["ใครจอง"]["เลือก"] == 1
        and bool(_piece(s, a["ใครจอง"]["ท่อน"]))
        and due
    )

    return {
        "ผล": "เจาะ" if ok else "ตก",
        "เหตุ": f"จองได้แบบ {a['ใครจอง']['เลือก']} · {when}",
    }
```

## สิ่งที่ผมตั้งใจจำกัดไว้ในชุดแก้นี้

มีสี่เรื่องที่คุณTop ควรทราบก่อนทดลอง

**หนึ่ง** ตัวตรวจราคาสาธารณะรับเฉพาะกรณีที่ท่อนมติมีทั้งผู้ตัดสินใจ ประเภทราคา และจำนวนจริง หากกระจายอยู่หลายย่อหน้าจะยังช่วยไม่ได้

**สอง** การค้นคู่ผลต่างเองทำเฉพาะราคาสาธารณะที่ผ่านการรับรองแล้ว และเฉพาะคู่เพิ่มหรือลดเทียบกับคงเดิม ผมไม่เปิดให้ค้นคู่ทุกประเภททั่วทั้งข่าว

**สาม** รายการครอบครัวสินค้าและกลุ่มผู้รับผลยังไม่ครอบคลุมทุกอุตสาหกรรม คู่ประเภทอื่นที่ Luna เคยตอบถูกอาจถูกลดจากเจาะเป็นสั้น นี่เป็นความเสี่ยงที่ต้องวัด

**สี่** ตัวตรวจภาษาอังกฤษยังมีโอกาสพลาดถ้อยคำที่ไม่อยู่ในรายการ โดยเฉพาะคำปฏิเสธ ประโยคซ้อน และวันที่ที่เขียนเป็นตัวเลขล้วน เช่น `12/01/2027` ซึ่งผมตั้งใจไม่เดาว่าเป็นวันหรือเดือน

นอกจากนี้ การรับรองว่าเป็นเหตุเดียวกันด้วยคำและตำแหน่งข้อความยังมีข้อจำกัด ต่อให้ทุกเงื่อนไขผ่านก็ยังอาจจับคู่ผิดได้ จึงควรตรวจด้วยคนทุกเรื่องที่โปรแกรมเลื่อนเป็นเจาะระหว่างทดลอง

### การใช้คำตอบเดิม

ให้ส่งคำตอบดิบของ Luna เข้า `judge1()` ใหม่ แล้วนำผลนั้นเข้า `judge2()`

```python
j = judge1(s, a)

if j["ผล"] == "ตก":
    result = j
elif b is not None:
    result = judge2(s, j, b)
else:
    result = {
        "ผล": "ยังตัดสินไม่ได้",
        "เหตุ": "รอบเดิมตกก่อนถามรอบสอง",
    }
```

อย่านำผล `judge1` ที่บันทึกจากรุ่นเดิมเข้ารอบสองโดยตรง เพราะรุ่น 3.1 เพิ่มช่องสำหรับเก็บเลขหลักฐาน

และข่าวใดที่เคยถูกรอบแรกตัดทิ้งจนไม่มีคำตอบรอบสอง จะตัดสินใหม่ให้จบโดยไม่ถามเพิ่มไม่ได้ ต้องแยกนับไว้ต่างหาก

## ขั้นที่สอง เรื่องคำถาม

**ยังไม่แก้คำถามแม้แต่ข้อเดียว**

เก็บ `HEAD`, `S1`, `S1SUB`, `S2`, `WAIT`, `SIPO` และแบบฟอร์มทั้งหมดไว้

ข้อเท็จจริงใหม่ทำให้ผมเห็นว่าการเปลี่ยนคำถามพร้อมแก้โปรแกรมตอนนี้จะเสียโอกาสพิสูจน์ว่าโปรแกรมเคยทำคำตอบที่ถูกต้องเสียไปเท่าไร

---

# 4. ไล่มือกับสิบเรื่องเดิม

ใช้คำตอบ **ร3ก** ตามที่แนบมา

| ข่าว | รุ่น 3 | รุ่น 3.1 ที่คาด | เหตุผล |
|---|---|---|---|
| 002 ดีเซล | ตก | เจาะ* | มติราคาสาธารณะและคู่ดีเซล–เบนซิน |
| 020 PE Trust | ตก | ตก | บทบาท 7 |
| 032 NVDR | สั้น | สั้น | ขอบเขต 1 และการชี้แจงข้อมูล |
| 036 KTB | ตก | ตก | ตอบว่าไม่มีอะไรเปลี่ยน |
| 045 ญี่ปุ่น | ตก | ตก | กลุ่มแคบ ไม่มีความเสียหาย |
| 076 สนามบิน | สั้น | สั้น | 1.7 ล้านคนและข้อมูลถูกนำออก |
| 090 ROH | เจาะ | เจาะ | วันสุดท้าย 17 ธ.ค. และยังรอพิจารณา |
| 094 Microsoft | สั้น | สั้น | มีหลักฐานการโจมตีจริง |
| 098.15 ชิป | สั้น | สั้น | ระงับคำสั่งซื้อในไทย |
| 098.16 TISA | ตก | ก้ำกึ่ง | มาตรการภาษีที่รอเสนอ ครม. |

\* ดีเซลต้องตรวจโครงสร้างย่อหน้าจริงด้วย โดยเฉพาะว่าท่อน 5–7 อยู่ในย่อหน้าเดียวกันตามที่ข้อความซ้อนกันบ่งชี้หรือไม่ ถ้าโครงสร้างจริงไม่ตรง เงื่อนไขค้นคู่อัตโนมัติอาจให้เพียงสั้น

**คาดหวัง 9–10/10 แต่ยังไม่นับว่าผ่าน** เพราะยังไม่ได้รัน และสิบเรื่องนี้เป็นชุดที่ใช้พัฒนากฎแล้ว

---

# 5. ข้อสอบกับดักพร้อมรัน

ชุดนี้มี 26 กรณี ทั้งไทยและอังกฤษ ครอบคลุมกับดักทั้งเจ็ดแบบเดิม และเพิ่มกรณีตัวเลขหลอก คำปฏิเสธ วันเริ่มมีผล และวันปิดรับฟังความคิดเห็น

ใช้เป็นไฟล์ทดสอบแยก โดยวางไว้ในตำแหน่งที่นำเข้า `ชุดถาม` ได้

กำหนดเวลาข่าวจำลองเป็น 12 ธันวาคม 2026

```python
from datetime import datetime
import ชุดถาม as Q


# ตัวเลือกเริ่มต้น
# สถานะ 1 / ทาง 1 / บทบาท 1 / ขอบเขต 2
# อะไรเปลี่ยน 1 / ไม่มีวัน / ไม่เสียหาย / ไม่มีจุดค้าง

CASES = [
    (
        "01 โรงงานในนิคม",
        "รัฐบาลมีมติปรับลดค่าไฟ 0.50 บาทต่อหน่วย "
        "เฉพาะโรงงานในนิคมแห่งเดียว",
        {},
        "ตก",
    ),
    (
        "02 โครงการบริษัทเดียว",
        "กระทรวงการคลังจะเสนอโครงการลงทุนของบริษัทเดียว "
        "ให้คณะรัฐมนตรีพิจารณาอนุมัติ ภายในเดือน ธ.ค.2570",
        dict(st=3, role=5, scope=4, ch=2, wait=2),
        "ตก",
    ),
    (
        "03 เฉพาะผู้ลงทะเบียน",
        "รัฐบาลมีมติปรับลดราคาขายปลีก 5 บาท "
        "เฉพาะผู้ลงทะเบียนเท่านั้น",
        {},
        "ตก",
    ),
    (
        "04 คนละเหตุการณ์",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่เบนซินคงเดิมตามมติอีกครั้ง",
        {},
        "สั้น",
    ),
    (
        "05 คนละเวลา",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่เดือนก่อนเบนซินคงเดิม",
        {},
        "สั้น",
    ),
    (
        "06 สินค้าเดียวคนละเวลา",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่ดีเซลเมื่อปีก่อนคงเดิม",
        dict(gap=2),
        "สั้น",
    ),
    (
        "07 มีเหตุผลอธิบายความต่าง",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่เบนซินคงเดิมเพราะต้นทุนยังสูง",
        dict(gap=2),
        "สั้น",
    ),
    (
        "08 ราคาสาธารณะจริง",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่เบนซินคงเดิม",
        {},
        "เจาะ",
    ),
    (
        "09 ไม่มีผู้ตัดสินใจแต่ Luna ยืนยันกว้าง",
        "ราคาขายปลีกดีเซลลดลง 1 บาทต่อลิตรทั่วประเทศ",
        dict(scope=1),
        "สั้น",
    ),
    (
        "10 ขาดทั้งผู้ตัดสินใจและขอบเขต",
        "ราคาขายปลีกดีเซลลดลง 1 บาทต่อลิตร",
        dict(scope=4),
        "ตก",
    ),
    (
        "11 รอมาตรการภาษี",
        "กระทรวงการคลังจะเสนอเรื่องนี้ภายในเดือน ธ.ค.2570 "
        "เป็นมาตรการหักลดหย่อนภาษีถาวร "
        "ให้คณะรัฐมนตรีพิจารณาอนุมัติ "
        "เพื่อให้มีผลตั้งแต่วันที่ 1 ม.ค.2570",
        dict(st=3, role=5, scope=4, ch=2, wait=2),
        "ก้ำกึ่ง",
    ),
    (
        "12 ต้องขออนุญาตก่อน",
        "ผู้ซื้อที่ดินต้องได้รับอนุมัติล่วงหน้า "
        "และต้องขออนุญาตก่อน",
        dict(way=2, ch=2, hurt=1),
        "ตก",
    ),
    (
        "13 English public fare",
        "The government approved a cut in public transport "
        "fares of 2 baht per trip.",
        {},
        "สั้น",
    ),
    (
        "14 English two products",
        "The government approved a cut in retail prices "
        "for diesel of 1 baht per litre, "
        "while gasoline remained unchanged.",
        {},
        "เจาะ",
    ),
    (
        "15 English separate decision",
        "The government approved a cut in retail prices "
        "for diesel of 1 baht per litre, while gasoline "
        "remained unchanged under a separate decision.",
        {},
        "สั้น",
    ),
    (
        "16 English restricted price",
        "The government approved a cut in electricity "
        "tariffs of 2 baht only for one factory.",
        {},
        "ตก",
    ),
    (
        "17 English actual data theft",
        "Passport data of 1.7 million passengers "
        "were stolen from the airport.",
        dict(way=2, role=2, ch=3, hurt=2),
        "สั้น",
    ),
    (
        "18 English no data stolen",
        "The company said there was no evidence "
        "that customer data were stolen.",
        dict(way=2, role=2, ch=3, hurt=2),
        "ตก",
    ),
    (
        "19 English investigation only",
        "The company is investigating whether "
        "customer records were stolen.",
        dict(way=2, role=2, ch=3, hurt=2),
        "ตก",
    ),
    (
        "20 English confirmed deadline",
        "Customers must apply by December 17, 2026.",
        dict(role=2, ch=2, day=1),
        "สั้น",
    ),
    (
        "21 English effective date",
        "Customers can apply starting on December 17, 2026.",
        dict(role=2, ch=2, day=1),
        "ตก",
    ),
    (
        "22 English consultation",
        "Customers may submit comments for the public "
        "consultation by December 17, 2026.",
        dict(role=2, ch=2, day=1),
        "ตก",
    ),
    (
        "23 English set is a verb",
        "Managers set 5 new targets and reported "
        "that revenue rose 10 percent.",
        dict(role=4, scope=1, ch=5),
        "ตก",
    ),
    (
        "24 English real stock index",
        "The SET index rose 1.2 percent to 1,350 points.",
        dict(role=4, scope=1, ch=5),
        "สั้น",
    ),
    (
        "25 English Thai orders suspended",
        "The supplier suspended chip orders for "
        "data centres in Thailand.",
        dict(role=6, ch=8, hurt=1),
        "สั้น",
    ),
    (
        "26 English pending investigation",
        "The exchange suspended trading. "
        "Investors can sell until 17 December 2026. "
        "The matter is under investigation.",
        dict(role=4, ch=2, hurt=1, day=1, gap=1),
        "เจาะ",
    ),
]


def answer(choice, section=1):
    return {"เลือก": choice, "ท่อน": section}


def run_case(text, opt):
    n = {
        "หัว": "ข่าวทดสอบ",
        "ย่อหน้า": [text],
        "เวลา": datetime(2026, 12, 12, 10, 0),
    }

    pcs = [
        {"n": 1, "ย่อหน้า": 1, "ข้อความ": text},
    ]

    s = Q.Story(n, pcs)

    st = opt.get("st", 1)
    way = opt.get("way", 1)
    role = opt.get("role", 1)
    scope = opt.get("scope", 2)
    ch = opt.get("ch", 1)
    day = opt.get("day", 4)
    hurt = opt.get("hurt", 4)
    gap = opt.get("gap", 3)
    wait = opt.get("wait", 4)

    a = {
        "ประโยคหลัก": 1,
        "สถานะ": answer(st),
        "ทางถึงผู้อ่าน": answer(way),
        "บทบาท": answer(role),
        "ขอบเขต": answer(scope, 0 if scope == 4 else 1),
        "อะไรเปลี่ยน": answer(ch, 0 if ch == 9 else 1),
    }

    b = {
        "วันที่": answer(day, 0 if day == 4 else 1),
        "ความเสียหาย": answer(hurt, 0 if hurt == 4 else 1),
        "จุดค้าง": answer(gap, 0 if gap == 3 else 1),
        "จุดค้าง_ท่อนที่สอง": 1 if gap == 2 else 0,
        "ต้นทาง": 1,
    }

    if st == 3:
        b["รอ"] = answer(wait, 0 if wait == 4 else 1)

    j = Q.judge1(s, a)

    if j["ผล"] == "ตก":
        return j

    return Q.judge2(s, j, b)


def test_all():
    failed = []

    for name, text, opt, expected in CASES:
        result = run_case(text, opt)
        actual = result["ผล"]

        print(
            "ผ่าน" if actual == expected else "ผิด",
            name,
            "คาด", expected,
            "ได้", actual,
            result["เหตุ"],
        )

        if actual != expected:
            failed.append((name, expected, actual))

    print("ผ่าน", len(CASES) - len(failed), "/", len(CASES))

    assert not failed, failed


if __name__ == "__main__":
    test_all()
```

### ข้อสอบเพิ่มเติมที่ต้องทำกับข่าวจริง

ชุดจำลองข้างบนใช้ข้อความท่อนเดียวโดยตั้งใจให้แยกตรวจแต่ละกฎได้ง่าย ยังต้องใช้ข่าวที่แบ่งหลายท่อนจริงเพื่อทดสอบอีกสี่อย่าง

- ท่อนซ้อนกันอย่างดีเซล
- ข้อความปฏิเสธอยู่คนละท่อนกับเหตุที่เกิดจริง
- ตารางที่มีหน่วยอยู่บนหัวตาราง
- ข่าวรวมหลายเหตุการณ์ในย่อหน้าเดียว

ให้ตรวจกรณีที่ Luna ชี้ท่อน 0 ท่อนหัวข่าว และเลขท่อนที่ไม่มีอยู่ด้วย โดยเฉพาะข้อ 4, 6, 7 ที่เอาตัวเช็กคำออกไป

**ข้อสอบจำลองต้องผ่าน 26/26 ก่อนจ่ายโทเคนทดลอง** หากมีข้อใดไม่ผ่าน ให้แก้และตรวจใหม่โดยยังไม่เริ่มสอบข่าวใหม่

---

# 6. แผนพิสูจน์ภายใน 700,000 โทเคน

ผมเปลี่ยนแผนเดิมที่ใช้ข่าวใหม่ 18 เรื่องโดยไม่มีงบเทียบ 2.9

รอบนี้การเทียบทั้งสองรุ่นบนข่าวเดียวกันสำคัญกว่าเพิ่มจำนวนข่าวฝ่ายเดียว เพราะเราต้องตัดสินใจจริงว่าจะเดินรุ่น 3 ต่อหรือกลับไปพัฒนา 2.9

## ด่าน A — ตรวจฟรีทั้งหมดก่อน

งบโมเดล **0 โทเคน**

1. รันข้อสอบกับดัก 26 ข้อ
2. ตัดสินคำตอบ ร3ก ทั้งสิบเรื่องใหม่
3. สแกนข่าว 234 เรื่องกับตัวตรวจใหม่อีกครั้ง
4. แยกนับผลภาษาไทยกับอังกฤษเหมือนที่คุณTop ทำมา
5. อ่านตัวอย่างที่ผ่านและไม่ผ่านรายการคำใหม่ โดยเฉพาะข้อ 3, 5, 8 และ `HURT`
6. ใช้ใบป้าย 4.1ก ค้นข่าวที่ระบุเหตุสำคัญ แต่ตรวจต้นฉบับไม่พบ
7. ตรวจว่าผล 2.9 ที่มีอยู่สามารถจับคู่กับข่าวใหม่ด้วยเนื้อข่าวเดียวกันได้กี่เรื่อง

อย่าตั้งเป้าว่าตัวตรวจต้องเจอข่าวอังกฤษจำนวนมากเสมอ เพราะบางประเภทอาจไม่มีอยู่ในกองข่าวจริง ต้องอ่านตัวอย่างประกอบ

### เส้นหยุดด่าน A

- ข้อสอบกับดักผ่านไม่ครบ
- ข่าวสิบเรื่องเดิมที่เคยถูกเสียไปแม้แต่เรื่องเดียว
- พบการยืมคนละเหตุการณ์มาสร้างเจาะ
- พบการอ่านคำปฏิเสธเป็นความเสียหายจริง
- ตัวตรวจอังกฤษยังปฏิเสธเหตุที่อ่านแล้วเข้าหลักเกณฑ์อย่างชัดเจนเป็นกลุ่มใหญ่

## ด่าน B — ข่าวใหม่ที่สอบทั้งสองรุ่น

เลือกข่าวใหม่ **12 เรื่อง** จาก 234 ข่าว

| ภาษา | ควรเปิดหรือรอ | ควรทิ้ง | รวม |
|---|---:|---:|---:|
| อังกฤษ | 3 | 5 | 8 |
| ไทย | 2 | 2 | 4 |
| **รวม** | **5** | **7** | **12** |

ผมจงใจเพิ่มสัดส่วนข่าวไทยในข้อสอบ เพราะถ้าสุ่มตามสัดส่วนจริง 92/8 เราอาจได้ข่าวไทยเพียงเรื่องเดียว

ข่าวอังกฤษสามเรื่องที่ควรเปิดให้กระจายประเภท เช่น ผลต่อราคา ความเสียหายจริง และสิทธิหรือวันสุดท้าย ตามที่มีข่าวจริงอยู่ในกอง

ให้เก็บข่าวที่มีมาตรการรัฐเฉพาะพื้นที่ ข่าวแผนธุรกิจ และข่าวต่างประเทศที่ต้องเดาผลส่งผ่านไว้ในกลุ่มควรทิ้งด้วย

### วิธีป้องกันการเลือกข้อสอบเข้าข้างรุ่น 3

- ใช้ใบป้ายช่วยค้นผู้สมัคร
- ตัดข่าวซ้ำเหตุการณ์
- อ่านต้นฉบับทำเฉลยก่อนเห็นผลทั้งสองรุ่น
- ระบุทั้งระดับที่ควรได้และท่อนหลักฐาน
- หากมีหลายเรื่องที่เข้าเกณฑ์เดียวกัน ให้สุ่มภายในกลุ่มนั้น
- ล็อกข้อสอบและกฎก่อนเริ่ม
- ใช้เนื้อข่าวเดียวกันทั้งสองรุ่น

ถ้าหาข่าวควรเปิดไม่ครบตามประเภทจริง ห้ามเปลี่ยนข่าวที่ควรตกให้เป็นควรเปิดเพื่อให้ครบจำนวน

## ด่าน C — วัดการแกว่ง

ถามรุ่น 3.1 ซ้ำอีกสองเรื่อง โดยใช้คำตอบรอบแรกที่มีอยู่แล้วเป็นจุดเปรียบเทียบ

- 002 ดีเซล วัดว่าการตัดสินยังทนต่อการแกว่งของขอบเขตและจุดค้างหรือไม่
- ข่าวอังกฤษที่ควรเปิดหนึ่งเรื่องจากด่าน B โดยกำหนดเรื่องไว้ก่อนเห็นผล

ผมลดจากสี่เรื่องในแผนเดิมเหลือสอง เพื่อให้มีงบเทียบ 2.9 จริง

สองเรื่องนี้ใช้จับสัญญาณอันตรายได้ แต่ยังพิสูจน์ความนิ่งของโมเดลไม่ได้

## งบรวม

ใช้ต้นทุนเฉลี่ยตามจดหมายเดิม

| รายการ | โทเคน |
|---|---:|
| ตรวจคำตอบเดิมและข้อสอบจำลอง | 0 |
| รุ่น 3.1 ข่าวใหม่ 12 × 28,246 | 338,952 |
| รุ่น 2.9 ข่าวเดียวกัน 12 × 18,000 | 216,000 |
| ถามรุ่น 3.1 ซ้ำ 2 เรื่อง | 56,492 |
| ทำเฉลยและตรวจผล | 50,000 |
| สำรอง | 38,556 |
| **รวม** | **700,000** |

ค่าอ่านใบป้าย 4.1ก ที่จ่ายแล้วไม่ต้องคิดซ้ำ

ตัวเลขนี้เป็นประมาณการ ให้ใช้ยอดจริงสะสมก่อนเริ่มข่าวแต่ละเรื่อง และกันงบสำหรับรอบสองไว้ด้วย หากมีผล 2.9 ที่ใช้ซ้ำได้ ให้หักค่าใช้จ่ายส่วนนั้นออกก่อน

ถ้างบเริ่มไม่พอ ให้ตัดการถามซ้ำก่อนรักษาการสอบเทียบสองรุ่น และรายงานว่าการวัดความนิ่งยังไม่ครบ

## เส้นผ่านที่ผมเสนอ

| ตัววัด | ต้องได้ |
|---|---:|
| ข้อสอบกับดัก | 26/26 |
| สิบเรื่องเดิม | อย่างน้อย 9/10 |
| ข่าวใหม่ถูกระดับ | อย่างน้อย 10/12 |
| อังกฤษถูกระดับ | อย่างน้อย 7/8 |
| ไทยถูกระดับ | อย่างน้อย 3/4 |
| ข่าวควรเปิดหรือรอ เก็บได้ | อย่างน้อย 4/5 |
| ข่าวควรทิ้ง เปิดผิด | ไม่เกิน 1/7 |
| เจาะผิด | 0 |
| อ้างหลักฐานที่ไม่มีจริง | 0 |
| ถามซ้ำแล้วพลิกเปิดเป็นตกหรือตกเป็นเปิด | 0/2 |

คำว่าเปิดในตารางนี้รวมก้ำกึ่ง สั้น และเจาะ ส่วนการถูกระดับต้องตรงเฉลยทุกระดับ

### เส้นตัดสินเทียบ 2.9

ก่อนสนับสนุนให้เปลี่ยนรุ่น ผมต้องการเห็นอย่างน้อยว่า

- รุ่น 3.1 เก็บข่าวสำคัญได้มากกว่า 2.9 อย่างน้อยหนึ่งเรื่อง โดยไม่เปิดผิดเพิ่ม หรือ
- เก็บข่าวสำคัญได้เท่ากัน แต่เปิดผิดน้อยลงอย่างน้อยหนึ่งเรื่อง และจำแนกระดับได้ดีขึ้นในส่วนที่ทั้งสองรุ่นเทียบกันได้

หากผลคุณภาพเท่ากัน ให้ 2.9 ชนะ เพราะต้นทุนเฉลี่ยรุ่น 3 สูงกว่าประมาณ 57%

หากพบเจาะผิดหรือยกหลักฐานที่ไม่มีจริง ให้หยุดการสอบทันที ตรวจต้นเหตุ แล้วแยกชุดที่ใช้แก้ออกจากชุดสอบครั้งถัดไป

และต้องย้ำว่า **ข่าวใหม่ 12 เรื่องให้ผลสำหรับตัดสินใจว่าจะลงทุนพัฒนาต่อหรือไม่** ยังเล็กเกินไปสำหรับรับรองความแม่นยำของระบบทั้งโรงงาน

---

# 7. ความมั่นใจ

ผมแยกความมั่นใจในการวินิจฉัยออกจากโอกาสที่ชุดแก้จะสอบผ่าน เพราะเป็นคนละเรื่องกัน

| สิ่งที่ประเมิน | ไทย | อังกฤษ |
|---|---:|---:|
| มั่นใจว่าพบต้นเหตุสำคัญของรุ่น 3 แล้ว | 90% | 99% |
| โอกาสที่ชุดแก้จะผ่านเกณฑ์ข่าวใหม่ของภาษานั้น | 65% | 40% |
| โอกาสที่รุ่น 3.1 จะคัดได้ดีกว่า 2.9 | 55% | 50% |

เป็นการประเมินส่วนตัวจากข้อมูลที่มี ยังไม่มีผลทดลองรองรับเปอร์เซ็นต์เหล่านี้

ผมให้ภาษาอังกฤษต่ำกว่า เพราะยังไม่เคยเห็นคำตอบดิบของ Luna รุ่น 3 กับข่าวอังกฤษจริงเลยสักเรื่อง เรารู้แล้วว่าตัวตรวจเดิมทำงานผิด แต่ยังไม่รู้ว่าเมื่อเอาสิ่งกีดขวางนี้ออก Luna จะอ่านบทบาท ทางถึงผู้อ่าน และสถานะได้ดีเพียงใด

## คำตัดสินของผม

**ควรเดินรุ่น 3 ต่ออีกหนึ่งรอบ ภายใต้งบ 700,000 โทเคนครับ**

ผมให้ความมั่นใจในการตัดสินใจเดินหน้าทดลองครั้งนี้ **85%**

แต่ยังไม่แนะนำให้เปลี่ยนระบบทำงานจริงจาก 2.9 และยังไม่แนะนำให้ปล่อยรุ่น 3.1 คัดทั้ง 234 ข่าวทันที

เหตุผลที่ผมสนับสนุนให้เดินต่อมากขึ้นจากจดหมายฉบับแรก คือเราเพิ่งพบความผิดพลาดที่อธิบายได้ชัด แก้ได้ด้วยโปรแกรม และพิสูจน์เบื้องต้นได้โดยไม่ต้องซื้อคำตอบจาก Luna เพิ่ม

**ถ้าแก้ด่านภาษาแล้ว รุ่น 3 ยังเก็บข่าวสำคัญได้ไม่ดีกว่า 2.9 บนข้อสอบเดียวกัน ผมจะเสนอให้หยุดพัฒนาผังรุ่น 3 ในรูปปัจจุบัน แล้วนำเฉพาะส่วนที่พิสูจน์แล้วว่าดีกว่ากลับไปใช้กับ 2.9 ครับ**