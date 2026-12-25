"""กติกาของกล่อง "4.1ค เทียบเรื่องซ้ำ" (เฝ้า 1 เฝ้าคู่แข่ง · กรุ๊ป 4 · คัดข่าว v2 · AI คิดอย่างเดียว ไม่ออกเน็ต)

แผนป้ายข่าว (work/v2/A_คัดข่าว/แผน_ป้ายข่าว.md · คุณTop 5 ธ.ค. 2569 "ทำเลย 48ชมก็ได้"): 4.1ก อ่านข่าว ติดป้าย (รุมได้)
ส่งข่าวพร้อม _ป้ายข่าว-<รหัส>.json มาที่นี่ · โต๊ะนี้ดึงเฉพาะข่าวใน Note ที่ป้ายหรือคำตรงกัน (ตัวดึงในส่วน "ป้ายกลาง") ให้ AI
เทียบว่าเรื่องเดียวกันไหม แทนการให้ AI อ่านรายการทั้งหมด · กล่องทำทีละงาน (ข่าวถัดไปจึงเห็นข่าวก่อนหน้าใน Note เสมอ)
ชิ้นที่ส่งต่อเหมือน 4.1ก เช็กเรื่องซ้ำ เดิมทุกช่อง (4.1ข ไม่ต้องแก้): ไฟล์ขาเข้าเดิม + _เช็กซ้ำ-<รหัส>.json + ใบเช็กซ้ำ-<รหัส>.md

ANVIL รัน `python เทียบซ้ำ.rules.py before|after <โฟลเดอร์งาน>`
before: ตรวจขาเข้า (ใบข่าว 1 ไฟล์ + _ป้ายข่าว ของข่าวเดียวกัน) · ลิงก์เดียวกันผ่านไปแล้ว = ส่งทาง "ซ้ำ" เลย ไม่เรียก AI
        (ANVIL ข้อ 267 · เครื่องรุ่นก่อนนั้น = หยุดลงพักงาน) · ดึงบรรทัดที่เกี่ยว
after:  ตรวจคำตอบ (เรื่องเดียวกับ ต้องเป็นรหัสจากบรรทัดที่ยื่นให้ · ตรงกับเหตุการณ์ข้อ ต้องเป็นเลขข้อที่ข่าวนั้นมีจริง)
        ซ้ำ → ทาง "ซ้ำ" · นอกนั้น → "ไม่ซ้ำ" ไป 4.1ข
        ข่าวที่ไม่ซ้ำจดลง Note ทันที พร้อมป้าย · ข่าวเก่ากว่า KEEP_HOURS ถูกลบออก · ข่าวซ้ำจดลงตาราง "ผลคัดข่าว v2"

รุ่น 2 (7 ธ.ค. 2569 · คุณTop "ลงมือตามที่นายเสนอ" · แผน work/เฝ้า1_ด่านประตู_6ธค/แผน_แก้ข่าวซ้ำ_4.1ค.md):
AI บอกเลขข้อเหตุการณ์ของข่าวเดิมที่ตรงกับเรื่องหลักของข่าวนี้ กติกาตัดสินเอง: ตรงข้อ 1 (เรื่องหลักของข่าวเดิม) = เรื่องเดียวกัน
แบบเดิม · ตรงข้อ 2 ขึ้นไป = ข่าวเดิมแค่เอ่ยถึงเป็นเรื่องรอง ไม่นับซ้ำ (3 รอบเต็มชุด 147: ของดีหลุดรอบละ 2–3 ข่าว เพราะข่าวสรุปตลาด
ที่เอ่ยถึงมาก่อน แล้วข่าวสรุปเองถูก 4.1ข ทิ้ง) · ส่งต่อแบบไม่ซ้ำทุกช่อง (เรื่องเดียวกับ "") + ช่อง เจอในเรื่องรองของ

รุ่น 3 (7 ธ.ค. 2569 · คุณTop "ลงมือทำตามแผนได้เลย" · แผน work/เฝ้า1_ด่านประตู_6ธค/แผน_ย้ายเช็กซ้ำหลังด่าน.md):
กล่องนี้ย้ายไปอยู่หลัง 4.1ข (ข่าวเข้าทีละมาก โต๊ะที่ทำทีละงานต้องเห็นเฉพาะข่าวที่ได้บัตรคิว) · คำถามและคู่มือของ AI เท่ารุ่น 2
ขาเข้า: ชิ้นจาก 4.1ข ทาง คิวก คิวข คิวรอ = ข่าวต้นทาง-<รหัส>.md + ใบคะแนนข่าว + _คัดข่าว + _ป้ายข่าว (+ _data)
ขาออก ไม่ซ้ำ: ชิ้นของ 4.1ข ตรงทุกไบต์ ไม่มี _ป้ายข่าว (= ชิ้นที่เข้าตู้ในรุ่น 2.6) · ข่าวต่อเนื่อง: เติม เรื่องเดียวกับ มีอะไรใหม่
ในใบคัดข่าวแทน 4.1ข · ขาออก ซ้ำ: ชิ้นเดียวกันที่เติมแล้ว + _เช็กซ้ำ + ใบเช็กซ้ำ · ค่าติดชิ้นงาน (รวม คิว ที่ตู้ใช้เรียง) ของ 4.1ข ส่งต่อตามเดิม
Note ข่าวที่ส่งต่อแล้ว v2 จึงมีเฉพาะข่าวที่ได้บัตรคิว · รุ่น 2 อยู่ที่ ../รุ่น2.6_ก่อนย้าย/4.1ค เทียบซ้ำ/

รุ่น 4 (19 ธ.ค. 2569 · คุณTop "เริ่มเลย" · work/เฝ้า1_แก้ก้าว1-2_19ธค/): ความจำหลายแผ่น · เดิมแผ่นเดียวเต็ม 200,000 ตัวอักษรแล้ว ANVIL ตัดท้ายทิ้งเงียบๆ
(17 ธ.ค. 22:43: ข่าวที่ผ่านหลังจากนั้น 343 ข่าวไม่ถูกจำเลย) · ตอนนี้จดลงแผ่นที่ว่างสุด ตัดข่าวเกิน 48 ชม.เอง ถ้าเต็มทุกแผ่นทิ้งข่าวเก่าสุดก่อนและบอกในสถานะ
· จดเฉพาะคิวก/ข (คิวรอไม่มีใครทำ จึงไม่มีสิทธิ์กันข่าวอื่น) · ขาเข้ามาจากโต๊ะติดป้าย · คำถามที่ถาม AI ไม่เปลี่ยน
"""
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ---- ค่าที่ตั้งได้ ----------------------------------------------------------------------------------------------
SENT_NOTE = "ข่าวที่ส่งต่อแล้ว v2"  # Note ที่ติดแบบให้โปรแกรมอ่านและเขียน: รายการข่าวที่ผ่านเช็กซ้ำ (กติกาเขียนเอง)
SENT_MORE = tuple(f"{SENT_NOTE} · {n}" for n in (2, 3, 4))  # แผ่นต่อ (ติดกี่แผ่นก็ได้ · แผ่นแรกต้องมี)
NOTE_CAP = 180_000             # ตัวอักษรต่อแผ่น · ANVIL เก็บได้ 200,000 (server/anvil/notes.py MAX_TEXT) เกินแล้วตัดท้ายทิ้งไม่เตือน
REMEMBER = ("คิวก", "คิวข")     # บัตรคิวที่จดลงความจำ
KEEP_HOURS = 48                # ข่าวที่จดนานกว่านี้ไม่นับว่าซ้ำแล้ว · คุณTop 5 ธ.ค. 2569 "ทำเลย 48ชมก็ได้" (ตัวดึงทำให้ไม่เปลืองตามความยาว)
RESULT_NOTE = "ผลคัดข่าว v2"   # Note ให้คนอ่าน (ไม่บังคับ) · โต๊ะนี้จดข่าวซ้ำ · 4.1ข จดข่าวผ่าน/ตก
OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")
# ---------------------------------------------------------------------------------------------------------------

# ==== ป้ายกลาง: ต้องตรงกันทุกตัวอักษรใน 4.1ก ติดป้าย.rules.py และ 4.1ค เทียบซ้ำ.rules.py (เทสต์เช็ก) ====
TOPICS = ("ราคาทองและโลหะมีค่า", "ภาวะตลาดหุ้น", "ค่าเงินและตลาดเงิน", "ราคาน้ำมันและพลังงาน", "คริปโต", "ผลประกอบการบริษัท",
          "ธุรกรรมหุ้นของบริษัท", "แผนธุรกิจของบริษัท", "นโยบายการเงินและดอกเบี้ย", "ตัวเลขเศรษฐกิจ", "นโยบายและมาตรการรัฐ",
          "กฎเกณฑ์และหน่วยงานกำกับ", "การเมืองและความขัดแย้ง", "การค้าระหว่างประเทศ", "เทคโนโลยีและ AI", "อื่นๆ")
# ชื่อมาตรฐาน → ชื่ออื่นที่ข่าวใช้ (เพิ่มได้เรื่อยๆ จากที่เจอจริง · ชื่อเทียบแบบตัดช่องว่าง จุด ขีด และคำ บริษัท/จำกัด/มหาชน/บมจ.)
NAMES = {
    "ธปท.": ("แบงก์ชาติ", "ธนาคารแห่งประเทศไทย", "BOT", "Bank of Thailand"),
    "ก.ล.ต.": ("สำนักงาน ก.ล.ต.", "สำนักงานคณะกรรมการกำกับหลักทรัพย์และตลาดหลักทรัพย์", "คณะกรรมการกำกับหลักทรัพย์และตลาดหลักทรัพย์", "SEC Thailand"),
    "ตลท.": ("ตลาดหลักทรัพย์แห่งประเทศไทย", "ตลาดหลักทรัพย์ฯ", "SET Exchange", "Stock Exchange of Thailand"),
    "กระทรวงการคลัง": ("คลัง", "กระทรวงคลัง", "Ministry of Finance"),
    "TTB": ("ทีทีบี", "ทหารไทยธนชาต", "ธนาคารทหารไทยธนชาต", "ttb"),
    "PTT": ("ปตท.", "ปตท"),
    "Fed": ("เฟด", "ธนาคารกลางสหรัฐ", "ธนาคารกลางสหรัฐฯ", "Federal Reserve", "FOMC"),
    "Nikkei": ("นิกเกอิ", "Nikkei 225", "ดัชนีนิกเกอิ"),
    "Nasdaq": ("แนสแด็ก", "แนสแดค", "ดัชนี Nasdaq"),
    "KOSPI": ("คอสปี", "ดัชนี KOSPI"),
    "Dow Jones": ("ดาวโจนส์", "ดัชนีดาวโจนส์", "Dow"),
    "S&P 500": ("เอสแอนด์พี 500", "S&P500"),
    "SET": ("ดัชนี SET", "ดัชนีหุ้นไทย", "SET Index"),
    "สหรัฐ": ("สหรัฐฯ", "สหรัฐอเมริกา", "อเมริกา", "US", "USA", "United States"),
    "เกาหลีใต้": ("เกาหลี", "South Korea"),
    "ญี่ปุ่น": ("Japan",),
    "จีน": ("China",),
    "ทองคำ": ("ทอง", "ทองคำแท่ง", "ราคาทอง", "Gold"),
    "น้ำมันดิบ": ("น้ำมันดิบ WTI", "น้ำมันดิบเบรนท์", "WTI", "Brent", "crude oil"),
    "บิตคอยน์": ("Bitcoin", "BTC", "บิทคอยน์"),
    "OpenAI": ("โอเพนเอไอ", "Open AI"),
    "Nvidia": ("เอ็นวิเดีย", "NVIDIA"),
    "IMF": ("กองทุนการเงินระหว่างประเทศ",),
    "OPEC": ("โอเปก", "โอเปค", "OPEC+"),
    "EIA": ("สำนักงานสารสนเทศด้านพลังงานสหรัฐ", "Energy Information Administration"),
}
DROP_TH = ("บริษัท", "จำกัด", "มหาชน", "บมจ.")  # คำไทยตัดทุกที่ที่เจอ · คำอังกฤษตัดเฉพาะทั้งคำ (Princeton ไม่โดนตัด inc)
DROP_EN = re.compile(r"\b(co\.?,?\s*ltd|plc|inc|corp|corporation|company|limited)\b\.?")
SMALL = 10  # ตัวเลขที่ไม่มีทศนิยมและน้อยกว่านี้ไม่ใช้จับคู่ (1 2 3 อยู่ในข่าวแทบทุกข่าว)


def name_key(s: str) -> str:
    """ชื่อแบบเทียบได้: ตัวเล็ก ไม่มีช่องว่าง จุด ขีด วงเล็บ และคำ บริษัท/จำกัด/มหาชน"""
    t = DROP_EN.sub("", unicodedata.normalize("NFC", s).casefold())
    for w in DROP_TH:
        t = t.replace(w, "")
    return "".join(ch for ch in t if unicodedata.category(ch)[0] not in "PZ")


ALIAS = {name_key(k): k for k in NAMES}
ALIAS.update({name_key(a): k for k, al in NAMES.items() for a in al})


def name_std(s: str) -> str:
    """ชื่อมาตรฐาน: ตามตาราง NAMES ถ้ามี ไม่มีก็ชื่อเดิมตัดช่องว่างซ้ำ"""
    return ALIAS.get(name_key(s), " ".join(s.split()))


def num_std(s: str) -> str | None:
    """ตัวเลขแบบเทียบได้: ตัดคอมม่า ศูนย์ท้ายทศนิยม เครื่องหมาย · None = ไม่ใช่ตัวเลข หรือเล็กพื้นๆ หรือเป็นปี"""
    t = s.strip().replace(",", "").lstrip("+-").rstrip("%")
    if not re.fullmatch(r"\d+(\.\d+)?", t):
        return None
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    if "." not in t and (int(t) < SMALL or 1900 <= int(t) <= 2100 or 2400 <= int(t) <= 2700):
        return None
    return t


def nums_std(s: str) -> list:
    """ตัวเลขหลักหนึ่งช่อง → ตัวเลขแบบเทียบได้ (ช่วง เช่น 6-8 ได้สองตัว แล้วตัดตัวที่เล็กพื้นๆ)"""
    parts = re.split(r"\s*[-–]\s*(?=\d)", s.strip().lstrip("+"), maxsplit=1) if re.match(r"^[+-]?\d", s.strip()) else [s]
    return [n for n in (num_std(x) for x in parts) if n]


def word_key(s: str) -> str:
    return name_key(s)


# บรรทัดใน Note: "- <เวลา> [<รหัส>] <หัวข่าว> :: <เรื่องโดยย่อ> :: เหตุการณ์: <…> ; <…> :: ป้าย: ใคร=A,B | เรื่อง=X | เลข=1.61 | คำ=K | วัน=YYYY-MM-DD"
# (บรรทัดก่อนแผนป้ายข่าวไม่มีส่วน ป้าย: ตัวดึงส่งบรรทัดพวกนั้นไปทั้งหมดจนหมดอายุ)
TAG_KEYS = (("ใคร", "ใคร"), ("เรื่อง", "เรื่องอะไร"), ("เลข", "ตัวเลขหลัก"), ("คำ", "คำหลัก"))


def tag_text(t: dict) -> str:
    return " | ".join([*(f"{s}={','.join(t[k])}" for s, k in TAG_KEYS), f"วัน={t['วันที่เหตุการณ์']}"])


def tag_parse(s: str) -> dict | None:
    out: dict = {}
    for part in s.split(" | "):
        k, _, v = part.partition("=")
        out[k.strip()] = v.strip()
    if not all(s_ in out for s_, _ in TAG_KEYS) or "วัน" not in out:
        return None
    return {**{k: [x for x in out[s_].split(",") if x] for s_, k in TAG_KEYS}, "วันที่เหตุการณ์": out["วัน"]}


PICK_MAX = 40      # บรรทัดที่ป้ายหรือคำตรงกัน ส่งให้ AI ไม่เกินเท่านี้ (เรียงตามจำนวนข้อที่ตรง แล้วตามเวลาล่าสุด)
TOPIC_LATEST = 10  # ข่าวเรื่องอะไรเดียวกัน (เรื่องหลัก) ล่าสุดเท่านี้ข่าว ส่งไปเสมอ แม้ไม่มีข้อไหนตรง (ตาข่ายข่าวรวมหลายเรื่อง)
WORD_MIN = 3       # คำหลัก/ชื่อที่สั้นกว่านี้ (หลังตัดช่องว่างและเครื่องหมาย) ไม่ใช้หาในข้อความ (สั้นไปจะเจอทุกที่)


def pick(mine: dict, mine_text: str, lines: list) -> tuple[list, dict, bool]:
    """ตัวดึง: mine = ป้ายแบบกลางของข่าวนี้ · mine_text = หัวข่าว เรื่องโดยย่อ เหตุการณ์ของข่าวนี้ · lines = [(รหัส, เวลา, ป้าย|None,
    ข้อความ)] ในช่วงที่เก็บ เรียงเก่าไปใหม่ · คืน (รหัสที่ส่งให้ AI เรียงตามลำดับใน Note, {รหัส: เหตุที่ดึง}, ส่งทั้งหมดไหม)
    ดึงเมื่อเข้าข้อใดข้อหนึ่ง: ใครตรง · ตัวเลขตรง · คำหลักตรง · ชื่อ/คำหลักของข่าวหนึ่งอยู่ในข้อความของอีกข่าว ·
    เรื่องอะไรตรงและวันที่เหตุการณ์ตรง · บรรทัดไม่มีป้าย · ข่าวเรื่องหลักเดียวกันล่าสุด TOPIC_LATEST ข่าว
    ไม่มีข้อไหนตรงเลยแต่ Note มีข่าวเรื่องหลักเดียวกัน = ผิดสังเกต ส่งทั้งหมด"""
    def keys(xs):
        return {k for k in (name_key(x) for x in xs) if k}
    my_who, my_words = keys(mine["ใคร"]), keys(mine["คำหลัก"])
    my_nums, my_topics = set(mine["ตัวเลขหลัก"]), set(mine["เรื่องอะไร"])
    my_flat = name_key(mine_text)
    hits: dict = {}
    for code, at, t, text in lines:
        why = []
        if t is None:
            why.append("บรรทัดเก่าไม่มีป้าย")
        else:
            if my_who & keys(t["ใคร"]):
                why.append("ใครตรง")
            if my_nums & set(t["ตัวเลขหลัก"]):
                why.append("ตัวเลขตรง")
            if my_words & keys(t["คำหลัก"]):
                why.append("คำหลักตรง")
            if my_topics & set(t["เรื่องอะไร"]) and mine["วันที่เหตุการณ์"] == t["วันที่เหตุการณ์"]:
                why.append("เรื่องและวันตรง")
            flat = name_key(text)
            if any(len(k) >= WORD_MIN and k in flat for k in my_who | my_words):
                why.append("คำของข่าวนี้อยู่ในข่าวนั้น")
            if any(len(k) >= WORD_MIN and k in my_flat for k in keys(t["ใคร"]) | keys(t["คำหลัก"])):
                why.append("คำของข่าวนั้นอยู่ในข่าวนี้")
        if why:
            hits[code] = (len(why), at, why)
    ranked = sorted(hits, key=lambda c: (hits[c][0], hits[c][1]), reverse=True)[:PICK_MAX]
    main = mine["เรื่องอะไร"][0]
    same_topic = [code for code, at, t, _ in lines if t is not None and t["เรื่องอะไร"] and t["เรื่องอะไร"][0] == main]
    real = [c for c in ranked if hits[c][2] != ["บรรทัดเก่าไม่มีป้าย"]]
    if not real and same_topic:
        return [c for c, _, _, _ in lines], {c: ["ผิดสังเกต: ไม่มีข้อไหนตรง ส่งทั้งหมด"] for c, _, _, _ in lines}, True
    why_of = {c: hits[c][2] for c in ranked}
    for c in same_topic[-TOPIC_LATEST:]:
        why_of.setdefault(c, ["ข่าวเรื่องเดียวกันล่าสุด"])
    order = [c for c, _, _, _ in lines if c in why_of]
    return order, why_of, False
# ==== จบป้ายกลาง ====

# ==== ลายข่าว: ต้องตรงกันทุกตัวอักษรในโต๊ะ News Value และโต๊ะเทียบเรื่องซ้ำ (เทสต์เช็ก) ====
PRINT_KEY, PRINT_N, PRINT_SAME = " :: ลาย: ", 32, 28  # เลขย่อ 32 ตัวต่อข่าว ตรงกัน ≥ 28 = เนื้อเหมือนกันราว 88% ขึ้นไป
SALT = [(2 * k + 1) * 0x9E3779B97F4A7C15 % (1 << 61) for k in range(1, PRINT_N + 1)]


def news_print(head: str, when: str, lines: list) -> str:
    """"<วันที่ข่าว>.<ลายหัวข่าว>.<ลายตัวเลข>.<ลายเนื้อ>" · ตัวเลขในหัวและ 3 บรรทัดแรกต่าง (ตาย 33 → 42) = คนละลายตัวเลข ไม่ใช่สำเนา"""
    h8 = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()[:8]  # noqa: E731
    m = re.search(r"\d{4}-\d{2}-\d{2}", when)
    for fmt in ("%A %B %d, %Y",):
        if not m:
            try:
                m = re.search(r"\S+", datetime.strptime(re.sub(r"\s+\d{1,2}:\d{2}.*$", "", when).strip(), fmt).strftime("%Y-%m-%d"))
            except ValueError:
                m = None
    flat = re.sub(r"[\W_]+", "", head.casefold())
    nums = sorted(set(re.findall(r"\d[\d,]*(?:\.\d+)?", " ".join([head, *lines[:3]]))))
    words = re.findall(r"[a-z0-9]+|[\u0e00-\u0e7f]+", " ".join(lines).casefold())
    text = "".join(words)
    thai = sum("\u0e00" <= ch <= "\u0e7f" for ch in text) * 2 > len(text)
    grams = {text[i:i + 25] for i in range(0, max(0, len(text) - 24), 3)} if thai else {" ".join(words[i:i + 6]) for i in range(len(words) - 5)}
    base = [int.from_bytes(hashlib.blake2b(g.encode("utf-8"), digest_size=7).digest(), "big") for g in grams]
    body = "".join(f"{min(b * s % ((1 << 61) - 1) for b in base) & 0xFFF:03x}" for s in SALT) if len(base) >= 30 else "-"
    return f"{m.group(0) if m else '-'}.{h8(flat)}.{h8(' '.join(nums))}.{body}"


def same_print(a: str, b: str) -> str:
    """"" = ไม่ใช่สำเนา · ไม่งั้นบอกเหตุ"""
    (da, ta, na, ba), (db, tb, nb, bb) = a.split("."), b.split(".")
    if ta == tb and da == db != "-":
        return "หัวข่าวเหมือนกันทุกตัวอักษรในวันเดียวกัน"
    if na == nb and "-" not in (ba, bb) and sum(ba[i:i + 3] == bb[i:i + 3] for i in range(0, 3 * PRINT_N, 3)) >= PRINT_SAME:
        return "เนื้อข่าวเหมือนกัน"
    return ""
# ==== จบลายข่าว ====

PORT_NEW, PORT_DUP = "ไม่ซ้ำ", "ซ้ำ"
MADE_HERE = ("_เช็กซ้ำ-", "ใบเช็กซ้ำ-")
TAGS_FILE = "_ป้ายข่าว-"
JUDGED, SHEET, NEWS = "_คัดข่าว-", "ใบคะแนนข่าว-", "ข่าวต้นทาง-"  # ไฟล์ของ 4.1ข (สัญญาไฟล์ v2)
KEPT = ("คิวก", "คิวข", "คิวรอ")  # บัตรคิวที่ 4.1ข ส่งมาโต๊ะนี้ (ทิ้ง ไปตกรอบ ไม่ผ่านโต๊ะนี้)
SHEET_DUP_LINE = "- ข่าวซ้ำ: ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว"  # บรรทัดในใบคะแนนข่าว (ตรงกับโต๊ะ News Value ทุกตัวอักษร)
TH = timezone(timedelta(hours=7))

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str, retry: bool) -> None:
    write("_form_before.json" if stage == "before" else "_form_result.json", {"error": why, "retry": retry})
    sys.exit(0)


caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", False)
ports = info.get("ports_out") or []
if not all(x in ports for x in (PORT_NEW, PORT_DUP)):
    stop(f"กล่องนี้ต้องมีทางออกชื่อ \"{PORT_NEW}\" และ \"{PORT_DUP}\" (ตอนนี้มี {', '.join(ports) or 'ไม่มี'})", False)

# ---- ตรวจขาเข้า: ชิ้นจาก 4.1ข = ข่าวต้นทาง + ใบคะแนนข่าว + _คัดข่าว + _ป้ายข่าว (+ _data ที่เครื่องรับงานเขียน) ------------
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
done_before = [p for p in inputs if Path(p).name.startswith(MADE_HERE)]
if done_before:
    stop(f"ข่าวนี้ผ่านการเช็กซ้ำมาแล้ว (มี {', '.join(Path(p).name for p in done_before)}) · ไม่เช็กซ้ำอีก", False)


def one_file(prefix: str, ext: str, what: str) -> str:
    got = [p for p in inputs if Path(p).name.startswith(prefix) and p.endswith(ext)]
    if len(got) != 1:
        stop(f"ขาเข้าต้องมี{what} ({prefix}<รหัส>{ext}) จากโต๊ะ News Value 1 ไฟล์ (ได้ {len(got)}) · "
             "ต่อท่อจากโต๊ะติดป้าย ทาง ติดป้ายแล้ว", False)
    return got[0]


judged_rel, sheet_rel, raw_rel = one_file(JUDGED, ".json", "ผลคัดข่าว"), one_file(SHEET, ".md", "ใบคะแนนข่าว"), \
    one_file(NEWS, ".md", "ใบข่าว")
try:
    judged = json.loads((job / judged_rel).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{Path(judged_rel).name} ไม่ใช่ JSON ที่อ่านได้", False)
if not isinstance(judged, dict) or judged.get("ผ่าน") is not True or judged.get("บัตรคิว") not in KEPT:
    stop(f"{Path(judged_rel).name} ไม่ใช่ข่าวที่ได้บัตรคิว ({' '.join(KEPT)}) · ข่าวที่ News Value ให้ทิ้งไม่มาที่โต๊ะนี้", False)
sheet_text = (job / sheet_rel).read_text(encoding="utf-8-sig")
if sheet_text.count(SHEET_DUP_LINE) != 1:
    stop(f"{Path(sheet_rel).name} ไม่มีบรรทัด \"{SHEET_DUP_LINE}\" 1 บรรทัด · โต๊ะ News Value กับโต๊ะนี้ต้องใช้บรรทัดเดียวกันทุกตัวอักษร", False)


def worker_side(p: str) -> bool:
    """_data ที่เครื่องรับงานเขียนจากค่าของชิ้นโฟลเดอร์ ({"folder", "values"}) ไม่ใช่ไฟล์ของข่าว: ไม่ส่งต่อ"""
    if not re.fullmatch(r"_data(-\d+)?b?\.json", Path(p).name):
        return False
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and "folder" in d


tag_files = [p for p in inputs if Path(p).name.startswith(TAGS_FILE)]
if len(tag_files) != 1:
    stop(f"ขาเข้าต้องมีไฟล์ {TAGS_FILE}<รหัส>.json จากโต๊ะติดป้าย 1 ไฟล์ (ได้ {len(tag_files)}) · "
         "ต่อท่อจากโต๊ะติดป้าย ทาง ติดป้ายแล้ว", False)
try:
    tagged = json.loads((job / tag_files[0]).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{Path(tag_files[0]).name} ไม่ใช่ JSON ที่อ่านได้", False)
carry = [p for p in inputs if p not in tag_files and not worker_side(p)]  # = ชิ้นที่ 4.1ข เคยส่งเข้าตู้ในรุ่น 2.6
names_in = [Path(p).name for p in carry]
if len(set(names_in)) != len(names_in):
    stop(f"ขาเข้ามีไฟล์ชื่อซ้ำกัน ({', '.join(sorted({n for n in names_in if names_in.count(n) > 1}))})", False)
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", raw_text, re.M)
    return m.group(1).strip() if m else ""


# ค่าติดชิ้นงานของ 4.1ข (มี คิว ที่ 🗂 ตู้เรียง) = _data ที่เครื่องรับงานเขียนจากชิ้นโฟลเดอร์ ({"folder", "values"}) · ส่งต่อตามเดิม
# (ไม่ใช่ _data-1.json ที่ติดมาตั้งแต่ทางเข้า ซึ่งยังไม่มี คิว)
sides = [p for p in inputs if worker_side(p)]
if len(sides) != 1:
    stop(f"ขาเข้าต้องมีค่าติดชิ้นงานจากโต๊ะติดป้าย 1 ชุด (ได้ {len(sides)})", False)
values = json.loads((job / sides[0]).read_text(encoding="utf-8-sig")).get("values")
if not isinstance(values, dict) or not values.get("คิว"):
    stop("ค่าติดชิ้นงานไม่มีช่อง คิว · 🗂 ตู้เอกสารเรียงข่าวไม่ได้", False)
values = dict(values)
link =str(values.get("url") or field("ลิงก์ต้นทาง")).strip().strip("<>").strip()
if not re.fullmatch(r"https?://[^\s/]+\.[^\s/]+(/\S*)?", link):
    stop(f"หาลิงก์ข่าวไม่เจอ (ไม่มีช่อง url ที่ติดมากับชิ้นงาน และบรรทัด \"- ลิงก์ต้นทาง:\" ในใบข่าวไม่ใช่ลิงก์: {link or 'ไม่มี'})", False)
code = hashlib.sha256(link.encode("utf-8")).hexdigest()[:10]
if judged.get("ข่าว") != code:
    stop(f"{Path(judged_rel).name} เป็นของข่าวอื่น (รหัสในไฟล์ {judged.get('ข่าว')} · รหัสจากลิงก์ {code})", False)
mine = tagged.get("ป้าย") if isinstance(tagged, dict) else None
need = ("ข่าว", "title", "เรื่องโดยย่อ", "เหตุการณ์ในข่าว", "ป้าย", "ชื่อที่ห้ามเอ่ย", "เว็บต้นทาง")
if not isinstance(tagged, dict) or any(k not in tagged for k in need) or tagged["ข่าว"] != code \
        or not isinstance(mine, dict) or any(k not in mine for k in ("ใคร", "เรื่องอะไร", "ตัวเลขหลัก", "คำหลัก", "วันที่เหตุการณ์")):
    stop(f"{Path(tag_files[0]).name} ไม่ครบ หรือเป็นของข่าวอื่น (รหัสข่าวจากลิงก์ {code}) · ส่งข่าวกลับไปติดป้ายใหม่", False)
summary, events, banned, host = tagged["เรื่องโดยย่อ"], tagged["เหตุการณ์ในข่าว"], tagged["ชื่อที่ห้ามเอ่ย"], tagged["เว็บต้นทาง"]
title = " ".join(str(values.get("title") or tagged["title"]).split())
if not str(values.get("title") or "").strip():
    values["title"] = title
values.setdefault("url", link)

# ---- Note "ข่าวที่ส่งต่อแล้ว v2" ---------------------------------------------------------------------------------
SENT_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \[([0-9a-f]{10})\] (.*)$")
try:
    pj = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    pj = {}
sent_note = (pj.get("notes") or {}).get(SENT_NOTE)
if not isinstance(sent_note, dict) or not sent_note.get("file") or not sent_note.get("editable"):
    stop(f"กล่องนี้ยังไม่ได้ติด Note \"{SENT_NOTE}\" แบบให้โปรแกรมอ่านและเขียน · ไม่มี Note นี้ก็เช็กข่าวซ้ำไม่ได้", False)
STATUS = "สถานะความจำ: "  # บรรทัดเดียวในแผ่นแรก
sheets = []  # [{"path", "head": [บรรทัดหัวกระดาษ], "rows": [(เวลา, รหัส, บรรทัด)], "was": ข้อความเดิม}]
NOW = datetime.now(TH)
for name in (SENT_NOTE, *SENT_MORE):
    n = (pj.get("notes") or {}).get(name)
    if n is None and name != SENT_NOTE:
        continue
    if not isinstance(n, dict) or not n.get("file") or not n.get("editable"):
        stop(f"Note \"{name}\" ติดอยู่แต่ไม่ใช่แบบให้โปรแกรมอ่านและเขียน · จดความจำไม่ได้", False)
    was = (job / n["file"]).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    head, rows = [], []
    for ln in was.splitlines():
        mm = SENT_LINE.match(ln)
        if not mm:
            head.append(ln)
        elif NOW - datetime.strptime(mm.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=TH) <= timedelta(hours=KEEP_HOURS):
            rows.append((mm.group(1), mm.group(2), ln))
    sheets.append({"path": job / n["file"], "head": head, "rows": rows, "was": was})
recent: dict = {}  # รหัส → (เวลา, ป้าย|None, ข้อความที่ AI อ่าน: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์) · เรียงเก่าไปใหม่ข้ามทุกแผ่น
prints: dict = {}  # รหัส → ลายข่าว (บรรทัดก่อน 19 ธ.ค. 2569 ไม่มี)
for at_, code_, ln in sorted((r for s in sheets for r in s["rows"]), key=lambda r: r[0]):
    text, _, mark = SENT_LINE.match(ln).group(3).partition(PRINT_KEY)
    if mark:
        prints[code_] = mark.strip()
    text, _, tag_s = text.partition(" :: ป้าย: ")
    recent[code_] = (at_, tag_parse(tag_s) if tag_s else None, text)


def sheet_size(s: dict) -> int:
    return sum(len(x) + 1 for x in s["head"]) + sum(len(r[2]) + 1 for r in s["rows"])


def remember(line: str) -> str:
    """จดข่าวหนึ่งบรรทัดลงแผ่นที่ว่างสุด · คืนข้อความเตือนเมื่อต้องทิ้งข่าวที่ยังไม่ครบ KEEP_HOURS ("" = ไม่ได้ทิ้ง)"""
    old = next((x for x in sheets[0]["head"] if x.startswith(STATUS)), "")
    m = re.search(r"ทิ้งก่อนเวลาสะสม (\d+) ข่าว", old)
    total, lost = int(m.group(1)) if m else 0, 0
    sheets[0]["head"] = [x for x in sheets[0]["head"] if not x.startswith(STATUS)]
    room = NOTE_CAP - len(line) - 1 - 300  # 300 = ที่ของบรรทัดสถานะ
    while True:
        s = min(sheets, key=sheet_size)
        if sheet_size(s) <= room:
            break
        full = [x for x in sheets if x["rows"]]
        if not full:  # หัวกระดาษอย่างเดียวก็เต็ม: มีคนวางข้อความยาวไว้
            stop(f"Note ความจำข่าวซ้ำเต็มด้วยข้อความที่ไม่ใช่ข่าว ({len(sheets)} แผ่น) · ลบข้อความที่วางไว้ก่อน", False)
        oldest = min(full, key=lambda x: x["rows"][0][0])
        oldest["rows"].pop(0)
        lost += 1
    s["rows"].append((f"{NOW:%Y-%m-%d %H:%M}", code, line))
    rows = [r for x in sheets for r in x["rows"]]
    sheets[0]["head"] = [*[x for x in sheets[0]["head"]], f"{STATUS}จำได้ {len(rows)} ข่าว ตั้งแต่ {min(r[0] for r in rows)} · {len(sheets)} แผ่น เต็มสุด "
                         f"{max(map(sheet_size, sheets)) * 100 // NOTE_CAP}% · ทิ้งก่อนเวลาสะสม {total + lost} ข่าว"]
    for x in sheets:
        text = "\n".join([*x["head"], *(r[2] for r in x["rows"])]).rstrip("\n") + "\n"
        if text != x["was"]:
            x["path"].write_text(text, encoding="utf-8")
    return f"ความจำข่าวซ้ำเต็ม ต้องทิ้งข่าวเก่าสุด {lost} ข่าวก่อนครบ {KEEP_HOURS} ชั่วโมง · ติด Note เพิ่มหนึ่งแผ่น" if lost else ""


# ---- ส่งผล (กติกาตัดสิน) · ใช้ทั้งทางปกติ (after) และข่าวลิงก์เดียวกันที่จบเองตั้งแต่ before · ชิ้นที่ส่งต่อเหมือน 4.1ก เช็กเรื่องซ้ำ เดิมทุกช่อง
RESULT_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (✅ ผ่าน|❌ ตก|🔁 ซ้ำ) ")
RESULT_ANCHOR = "แต่ละบรรทัด: เวลา ผล บัตรคิว | หัวข่าว | มี (✓) หรือไม่มี (·) รายข้อ | รหัสข่าว · ข่าวล่าสุดอยู่บนสุด"
RESULT_HEAD = [f"# {RESULT_NOTE}", "",
               f"โต๊ะเทียบเรื่องซ้ำ (ข่าวซ้ำ) และโต๊ะ News Value (ผ่าน/ตก) เขียนเองทุกข่าว · เก็บ {KEEP_HOURS} ชั่วโมง · แก้ในแผ่นนี้ไม่มีผลกับการคัด", "",
               RESULT_ANCHOR]


def events_of(text: str) -> list:
    """เหตุการณ์ของบรรทัดใน Note ("หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์: a ; b") ตามลำดับ ข้อแรกคือเรื่องหลัก ·
    บรรทัดเก่าที่ไม่มีส่วนเหตุการณ์ = หัวข่าวกับเรื่องโดยย่อเป็นข้อ 1 ข้อเดียว · ตัวแบ่งเดียวกับที่ยื่นให้ AI (เลขข้อตรงกันเสมอ)"""
    head, _, evs = text.partition(" :: เหตุการณ์: ")
    got = [e.strip() for e in evs.split(" ; ") if e.strip()] if evs else []
    return got or [head]


def numbered(text: str) -> str:
    """บรรทัดที่ยื่นให้ AI: เหตุการณ์มีเลขข้อ (1) (2) … ให้ตอบ ตรงกับเหตุการณ์ข้อ"""
    head, _, evs = text.partition(" :: เหตุการณ์: ")
    if not evs:
        return f"{head} :: เหตุการณ์: (1) หัวข่าวและเรื่องโดยย่อข้างหน้า (บรรทัดเก่าไม่มีรายการเหตุการณ์)"
    return f"{head} :: เหตุการณ์: " + " ; ".join(f"({k}) {e}" for k, e in enumerate(events_of(text), 1))


def send(same: str, what_new: str, asked: str | None, by_link: bool = False, side: tuple | None = None) -> None:
    """ตัดสินจากสองช่อง (เรื่องเดียวกับ / มีอะไรใหม่) แล้วเขียนผลและจบ · by_link = ลิงก์เดียวกับข่าวที่ผ่านแล้ว
    ไม่ได้ถาม AI: ผลไปใน _form_before.json {"result": …} (ANVIL ข้อ 267) ไม่ใช่ _form_result.json
    side = (รหัส, ข้อ) เมื่อ AI เจอเรื่องหลักของข่าวนี้แค่ในเรื่องรองของข่าวเดิม: ส่งแบบไม่ซ้ำ (same "" ตั้งแต่ผู้เรียก)"""
    dup = bool(same) and not what_new
    port = PORT_DUP if dup else PORT_NEW
    was = recent[same][2].split(" :: ")[0] if same else ""
    side_info = {"เจอในเรื่องรองของ": {"ข่าว": side[0], "ข้อ": side[1], "หัวข่าว": recent[side[0]][2].split(" :: ")[0]}} if side else {}
    check = {"ข่าว": code, "ลิงก์ข่าว": link, "เว็บต้นทาง": host, "title": values["title"], "ซ้ำ": dup,
             "เรื่องโดยย่อ": summary, "เหตุการณ์ในข่าว": events, "เรื่องเดียวกับ": same, "ข่าวเดิม": was, "มีอะไรใหม่": what_new,
             "ชื่อที่ห้ามเอ่ย": banned, "เวลาเช็ก": f"{NOW:%Y-%m-%d %H:%M}", **({"ลิงก์เดียวกัน": True} if by_link else {}), **side_info}
    verdict = (f"{by_link if isinstance(by_link, str) else 'ลิงก์เดียวกัน'}กับข่าว {same} ({was}) ที่ผ่านเช็กไปแล้ว → ซ้ำ ไม่ไปต่อ (ไม่ได้ถาม AI)" if by_link else
               (f"เรื่องหลักของข่าวนี้ตรงกับเหตุการณ์ข้อ {side[1]} ของข่าว {side[0]} ({side_info['เจอในเรื่องรองของ']['หัวข่าว']}) "
                "ซึ่งเป็นแค่เรื่องรองของข่าวนั้น → ไม่นับซ้ำ ไปให้คะแนน") if side else
               "ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว" if not same else
               f"เรื่องเดียวกับข่าว {same} ({was}) · " + (f"มีอะไรใหม่: {what_new} → ข่าวต่อเนื่อง ไปให้คะแนน" if what_new
                                                         else "ไม่มีอะไรใหม่ → ซ้ำ ไม่ไปต่อ"))
    sheet = [f"# ใบเช็กซ้ำ — {code}", "",
             f"- หัวข่าว: {values['title']}",
             f"- ผล: **{port}** · {verdict}",
             *(["- โต๊ะเช็กซ้ำเห็นว่า: ไม่ได้ถาม (ลิงก์เดียวกัน)"] if by_link else [
                 f"- โต๊ะเช็กซ้ำเห็นว่า: {asked}" + ("" if asked == port else " (ไม่ตรงกับผลจากช่องเรื่องเดียวกับ/มีอะไรใหม่ · กติกาตัดสินจากสองช่องนั้น)"),
                 f"- ข่าวที่ยื่นให้เทียบ: {len(shown)} จาก {len(recent)} ข่าว" + (" (ทั้งหมด: ผิดสังเกต)" if full else " (ป้ายหรือคำตรงกัน)")]),
             f"- เรื่องโดยย่อ: {summary}",
             "- เหตุการณ์ในข่าว (ข้อแรกคือเรื่องหลัก):", *[f"  {k}. {ev}" for k, ev in enumerate(events, 1)],
             f"- ป้าย: {tag_text(mine)}", ""]
    # ชิ้นของ 4.1ข ทุกไฟล์ ชื่อเดิม ตรงทุกไบต์ (ไม่มี _ป้ายข่าว) · ข่าวซ้ำหรือข่าวต่อเนื่อง: เติมสองช่องในผลคัดข่าว และแทนบรรทัด
    # ข่าวซ้ำในใบคะแนนข่าว (รูปบรรทัดข่าวต่อเนื่องเหมือนที่ 4.1ข รุ่น 2.6 เขียนเอง)
    patched: dict = {}
    if same:
        line = (f"- ข่าวซ้ำ: เรื่องเดียวกับข่าว {same} ({was}) · มีอะไรใหม่: {what_new}" if what_new
                else f"- ข่าวซ้ำ: {verdict}")
        patched = {judged_rel: {"json": {**judged, "เรื่องเดียวกับ": same, "มีอะไรใหม่": what_new}},
                   sheet_rel: {"text": sheet_text.replace(SHEET_DUP_LINE, line, 1)}}
    files = [{"name": f"{code}/{Path(p).name}", **patched.get(p, {"from": p})} for p in carry]
    if dup:  # ใบเช็กซ้ำไว้ให้คนเปิดดูในช่องข่าวซ้ำ · ข่าวที่ไม่ซ้ำเข้าตู้แบบรุ่น 2.6 (ไม่มีไฟล์ของโต๊ะนี้)
        files += [{"name": f"{code}/_เช็กซ้ำ-{code}.json", "json": check}, {"name": f"{code}/ใบเช็กซ้ำ-{code}.md", "text": "\n".join(sheet)}]
    full_note = ""
    if not dup and judged["บัตรคิว"] in REMEMBER:  # จดทันที พร้อมป้าย · worker ส่ง Note ที่เปลี่ยนกลับ Server
        full_note = remember(f"- {NOW:%Y-%m-%d %H:%M} [{code}] {' '.join(values['title'].split())} :: {summary} :: เหตุการณ์: {' ; '.join(events)}"
                             f" :: ป้าย: {tag_text(mine)}{PRINT_KEY}{my_print}")
    # Note "ผลคัดข่าว v2" (ตารางให้คนอ่าน): หัวกระดาษคงที่ตรงกับ 4.1ข ทุกตัวอักษร · ข่าวซ้ำจดที่นี่
    result_note = (pj.get("notes") or {}).get(RESULT_NOTE)
    if dup and isinstance(result_note, dict) and result_note.get("file") and result_note.get("editable"):
        result_path = job / result_note["file"]
        rows = [ln for ln in result_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").splitlines()
                if RESULT_LINE.match(ln) and NOW - datetime.strptime(RESULT_LINE.match(ln).group(1), "%Y-%m-%d %H:%M")
                .replace(tzinfo=TH) <= timedelta(hours=KEEP_HOURS)]
        rows.insert(0, f"- {NOW:%Y-%m-%d %H:%M} 🔁 ซ้ำ - | {' '.join(values['title'].split())} | "
                       + (f"{by_link if isinstance(by_link, str) else 'ลิงก์เดียวกัน'}กับ {same}" if by_link else f"เรื่องเดียวกับ {same} ไม่มีอะไรใหม่") + f" | {code}")
        result_path.write_text("\n".join([*RESULT_HEAD, *rows]) + "\n", encoding="utf-8")
    elif dup:
        print(f"ไม่ได้แปะ Note \"{RESULT_NOTE}\" แบบให้โปรแกรมอ่านและเขียน · ข้ามการจดตารางผล (การเช็กไม่เปลี่ยน)")
    print(f"ข่าว {code}: {port} · {verdict}" + ("" if by_link else f" · AI เห็นว่า {asked} · ยื่นให้เทียบ {len(shown)}/{len(recent)}"))
    why = " · ".join(x for x in (full_note, verdict if by_link else (f"{verdict} จึงส่งทาง {port}" if asked != port else "")) if x)
    result = {"port": port, "files": files, "values": values, **({"note": why} if why else {})}
    if by_link:
        write("_form_before.json", {"result": result})
    else:
        write("_form_result.json", result)
    sys.exit(0)


_body = raw_text.partition("## เนื้อข่าว")[2]
my_print = news_print(title, field("เวลา"), [x for x in _body.strip().splitlines() if x.strip() and not x.startswith("คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม")])
if code in recent:
    # ลิงก์เดียวกับข่าวที่ผ่านเช็กแล้ว (เช่น ถังจำถูกล้าง แล้ว 1.4 ทำข่าวเดิมออกมาอีก · 4–5 ธ.ค. 2569 พักงาน 7 งาน):
    # ส่งทาง "ซ้ำ" เลย ไม่ถาม AI (ANVIL ข้อ 267 · คุณTop "แก้ ANVIL") · เครื่องรับงานรุ่นก่อนนั้นทำไม่ได้ = หยุดลงพักงานแบบเดิม
    if stage == "before" and caps.get("form_before_result"):
        send(code, "", None, by_link=True)
    stop(f"ข่าวนี้ (รหัส {code} ลิงก์เดียวกัน) ผ่านเช็กซ้ำไปแล้วเมื่อไม่เกิน {KEEP_HOURS} ชั่วโมงก่อน · ไม่เช็กอีก", False)
if stage == "before" and caps.get("form_before_result"):  # สำเนาของข่าวที่รับแล้ว (หลุดจาก News Value เพราะทำพร้อมกัน) จบที่นี่ ไม่ถาม AI
    for c_, mark in prints.items():
        if c_ in recent and same_print(my_print, mark):
            send(c_, "", None, by_link=same_print(my_print, mark))
mine_text = f"{title} :: {summary} :: {' ; '.join(events)}"
shown, why_of, full = pick(mine, mine_text, [(c, at, t, text) for c, (at, t, text) in recent.items()])

if stage == "before":
    when = field("เวลา")
    prompt = "\n".join([
        "ข้อมูลจากกติกาของกล่อง (ใช้ประกอบคู่มือ):",
        f"- เวลาตอนนี้ (เวลาไทย): {NOW:%Y-%m-%d %H:%M}",
        f"- เวลาของข่าวตามไฟล์: {when or 'ไม่มี'} (ถือว่าเป็นเวลาไทย · ใช้แยกเหตุการณ์คนละวัน)",
        f"- เรื่องโดยย่อของข่าวนี้ (จากโต๊ะอ่านข่าว): {summary}",
        "- เหตุการณ์ในข่าวนี้ (ข้อแรกคือเรื่องหลัก): " + " ; ".join(events),
        (f"- ข่าวที่ผ่านเช็กซ้ำไปแล้วใน {KEEP_HOURS} ชั่วโมงล่าสุด ทั้งหมด {len(recent)} ข่าว" if full else
         f"- ข่าวที่ผ่านเช็กซ้ำไปแล้วใน {KEEP_HOURS} ชั่วโมงล่าสุด เฉพาะ {len(shown)} ข่าวที่ชื่อ ตัวเลข คำหลัก หรือเรื่องและวันตรงกับข่าวนี้ "
         f"(จากทั้งหมด {len(recent)} ข่าว)")
        + " (รหัส: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์ทุกเรื่องในข่าวนั้นพร้อมเลขข้อ ข้อ (1) คือเรื่องหลักของข่าวนั้น) · "
        "ใช้ตอบ \"เรื่องเดียวกับ\" \"ตรงกับเหตุการณ์ข้อ\" และ \"มีอะไรใหม่\" · เทียบเหตุการณ์หลักของข่าวนี้กับทุกเหตุการณ์ของทุกข่าว:",
        *(["  " + f"{c}: {numbered(recent[c][2])}" for c in shown]
          or ["  (ไม่มี: ตอบ \"เรื่องเดียวกับ\" และ \"มีอะไรใหม่\" เป็น \"\" และ \"ตรงกับเหตุการณ์ข้อ\" เป็น 0)"]),
    ])
    print(f"ข่าว {code} ({host}) · รายการ {len(recent)} ข่าว · ยื่นให้ AI {len(shown)} ข่าว" + (" (ส่งทั้งหมด: ผิดสังเกต)" if full else ""))
    write("_form_before.json", {"attach": [raw_rel], "prompt": prompt})
    sys.exit(0)

# ---- after: ตรวจคำตอบ ----------------------------------------------------------------------------------------
try:
    answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    stop("คำตอบไม่ใช่ JSON", True)
r = answer.get("record") if isinstance(answer, dict) else None
asked = answer.get("port") if isinstance(answer, dict) else None
if not isinstance(r, dict):
    stop("คำตอบต้องมี record เป็นแบบฟอร์มตาม schema", True)
problems = []
if asked not in (PORT_NEW, PORT_DUP):
    problems.append(f"port ต้องเป็น \"{PORT_NEW}\" หรือ \"{PORT_DUP}\" (ได้ {asked!r})")
LINK = re.compile(r"https?://|www\.", re.I)


def line_of(v) -> str:
    return " ".join(v.split()) if isinstance(v, str) else ""


same = line_of(r.get("เรื่องเดียวกับ"))
what_new = line_of(r.get("มีอะไรใหม่"))
if not isinstance(r.get("เรื่องเดียวกับ"), str) or not isinstance(r.get("มีอะไรใหม่"), str):
    problems.append("เรื่องเดียวกับ และ มีอะไรใหม่ ต้องเป็นข้อความ (\"\" ถ้าไม่ซ้ำข่าวไหน)")
elif same and same not in shown:
    problems.append(f"เรื่องเดียวกับ ต้องเป็นรหัสจากรายการที่ยื่นให้ (ได้ {same!r})"
                    + (f" · รหัสที่มี: {', '.join(shown[:30])}" if shown else " · รายการว่าง ต้องตอบ \"\""))
elif not same and what_new:
    problems.append("ไม่ได้บอกว่าเรื่องเดียวกับข่าวไหน แต่ใส่ มีอะไรใหม่ · ข่าวที่ไม่ซ้ำให้ มีอะไรใหม่ เป็น \"\"")
elif what_new and not 4 <= len(what_new) <= 300:
    problems.append("มีอะไรใหม่ ต้องยาว 4–300 ตัวอักษร (บอกข้อเท็จจริงใหม่ที่ข่าวเดิมไม่มี)")
at = r.get("ตรงกับเหตุการณ์ข้อ")
if not isinstance(at, int) or isinstance(at, bool):
    problems.append("ตรงกับเหตุการณ์ข้อ ต้องเป็นเลขจำนวนเต็ม (0 ถ้าไม่ซ้ำข่าวไหน)")
elif not same and at != 0:
    problems.append("ไม่ได้บอกว่าเรื่องเดียวกับข่าวไหน ตรงกับเหตุการณ์ข้อ ต้องเป็น 0")
elif same in shown and not 1 <= at <= len(events_of(recent[same][2])):
    problems.append(f"ตรงกับเหตุการณ์ข้อ ต้องเป็นเลขข้อที่ข่าว {same} มีจริง (1–{len(events_of(recent[same][2]))}) ได้ {at}")
if what_new:
    if LINK.search(what_new):
        problems.append("มีอะไรใหม่ มีลิงก์ · กล่องนี้ไม่เขียนลิงก์")
    hit = [w for w in banned if w.lower() in what_new.lower()]
    if hit:
        problems.append(f"มีอะไรใหม่ เอ่ยชื่อสำนักข่าว ({', '.join(hit)}) · ให้พูดถึงตัวข่าวหรือคนพูดจริงแทน")
if problems:
    stop(" · ".join(problems), True)

# ---- ตัดสิน (กติกาทำ) ----------------------------------------------------------------------------------------
if same and at >= 2:  # เรื่องหลักของข่าวนี้เป็นแค่เรื่องรองของข่าวเดิม: ทีมยังไม่มีเรื่องนี้เป็นเรื่องหลัก → ไม่นับซ้ำ
    send("", "", asked, side=(same, at))
send(same, what_new, asked)
