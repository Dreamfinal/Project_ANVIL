"""กติกาของกล่อง "4.1ก อ่านข่าว ติดป้าย" (เฝ้า 1 เฝ้าคู่แข่ง · กรุ๊ป 4 · คัดข่าว v2 · AI คิดอย่างเดียว ไม่ออกเน็ต)

แผนป้ายข่าว (work/v2/A_คัดข่าว/แผน_ป้ายข่าว.md · คุณTop 5 ธ.ค. 2569 "ทำเลย 48ชมก็ได้"): Note ข่าวที่ผ่านเช็กซ้ำยาวขึ้น
ตามจำนวนข่าว และ AI ต้องอ่านทั้งหมดทุกข่าว → แยกเป็นสองโต๊ะ: โต๊ะนี้อ่านข่าวเต็ม เขียนเหตุการณ์กับป้าย (ใคร เรื่องอะไร
ตัวเลขหลัก คำหลัก วันที่) โดยไม่ดูรายการเลย จึงรุมทำพร้อมกันได้ · โต๊ะถัดไป "4.1ค เทียบเรื่องซ้ำ" ดึงเฉพาะข่าวที่ป้ายตรงมาเทียบ

ANVIL รัน `python ติดป้าย.rules.py before|after <โฟลเดอร์งาน>`
before: หาใบข่าว (ไฟล์ .md 1 ไฟล์ที่ไม่ขึ้นต้นด้วย _ · เว็บไหนก็ได้ ต้องมีเนื้อข่าว) คิดรหัสข่าวจากลิงก์ · ยื่นเวลา รายการเรื่องอะไร
        และตารางชื่อมาตรฐานให้ AI
after:  ตรวจคำตอบ · ทำป้ายให้เป็นแบบกลาง (ชื่อตามตารางชื่อมาตรฐาน · ตัวเลขตัดคอมม่า) · ชิ้นงานออกเป็นโฟลเดอร์ <รหัสข่าว>/ :
        ไฟล์ขาเข้าทุกไฟล์ตรงทุกไบต์ชื่อเดิม (from) + _ป้ายข่าว-<รหัส>.json (ให้ 4.1ค) · ค่าติดชิ้นงาน (values) = ค่าที่ 1.4 ติดมา
19 ธ.ค. 2569 (คุณTop "เริ่มเลย" · work/เฝ้า1_แก้ก้าว1-2_19ธค/): ย้ายมาอยู่หลังโต๊ะ News Value ติดป้ายเฉพาะข่าวที่ได้บัตรคิว
  ขาเข้า = ชิ้นของ News Value (ข่าวต้นทาง + ใบคะแนนข่าว + _คัดข่าว + _data) · ส่งต่อทุกไฟล์ เติมเรื่องโดยย่อในใบคะแนนข่าว + _ป้ายข่าว · คำถามที่ถาม AI ไม่เปลี่ยน
คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดตรงไหน · ขาเข้าผิด = หยุด ไม่เรียก AI
"""
import hashlib
import json
import re
import sys
import unicodedata
from decimal import Decimal
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

# ---- ค่าที่ตั้งได้ ----------------------------------------------------------------------------------------------
SUMMARY_LINE = "- เรื่องโดยย่อ: (รอโต๊ะติดป้ายเติม)"  # บรรทัดในใบคะแนนข่าว ที่โต๊ะติดป้ายแทนด้วยเรื่องจริง (ตรงกันสองกล่อง)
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


PORT = "ติดป้ายแล้ว"
MADE_HERE = ("_ป้ายข่าว-",)
MADE_LATER = ("_เช็กซ้ำ-", "ใบเช็กซ้ำ-")  # มีแล้ว = ข่าวนี้ผ่านโต๊ะหลังไปแล้ว
JUDGED, SHEET, NEWS = "_คัดข่าว-", "ใบคะแนนข่าว-", "ข่าวต้นทาง-"  # ไฟล์ของโต๊ะ News Value (สัญญาไฟล์ v2)
KEPT = ("คิวก", "คิวข", "คิวรอ")
TH = timezone(timedelta(hours=7))
EVENTS_MAX = 6
GENERIC = {word_key(w) for w in ("ตลาด", "หุ้น", "เศรษฐกิจ", "บริษัท", "นักลงทุน", "ข่าว", "ราคา", "ธุรกิจ", "การลงทุน", "ประเทศ")}

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str, retry: bool) -> None:
    """เขียนเหตุผลภาษาไทยแล้วจบ · retry True = ให้ AI ตอบใหม่ · False = งานนี้ทำต่อไม่ได้ (ไปทางงานพัง)"""
    write("_form_before.json" if stage == "before" else "_form_result.json", {"error": why, "retry": retry})
    sys.exit(0)


caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", False)
if PORT not in (info.get("ports_out") or []):
    stop(f"กล่องนี้ต้องมีทางออกชื่อ \"{PORT}\" (ตอนนี้มี {', '.join(info.get('ports_out') or []) or 'ไม่มี'})", False)

# ---- ตรวจขาเข้า: ชิ้นของโต๊ะ News Value ที่ได้บัตรคิว และยังไม่เคยผ่านโต๊ะนี้หรือโต๊ะหลัง ---------
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
done_before = [p for p in inputs if Path(p).name.startswith(MADE_HERE + MADE_LATER)]
if done_before:
    stop(f"ข่าวนี้ผ่านการติดป้ายหรือการคัดมาแล้ว (มี {', '.join(Path(p).name for p in done_before)}) · ไม่ทำอีก", False)


def worker_side(p: str) -> bool:
    """_data ที่เครื่องรับงานเขียนจากค่าของชิ้นโฟลเดอร์ ({"folder", "values"}) ไม่ใช่ไฟล์ของข่าว: ไม่ส่งต่อ"""
    if not re.fullmatch(r"_data(-\d+)?b?\.json", Path(p).name):
        return False
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and "folder" in d


def one_file(prefix: str, ext: str, what: str) -> str:
    got = [p for p in inputs if Path(p).name.startswith(prefix) and p.endswith(ext)]
    if len(got) != 1:
        stop(f"ขาเข้าต้องมี{what} ({prefix}<รหัส>{ext}) จากโต๊ะ News Value 1 ไฟล์ (ได้ {len(got)}) · "
             "ต่อท่อจากโต๊ะ News Value ทาง คิวก คิวข", False)
    return got[0]


judged_rel, sheet_rel, news_rel = one_file(JUDGED, ".json", "ผลคัดข่าว"), one_file(SHEET, ".md", "ใบคะแนนข่าว"), one_file(NEWS, ".md", "ใบข่าว")
try:
    judged = json.loads((job / judged_rel).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{Path(judged_rel).name} ไม่ใช่ JSON ที่อ่านได้", False)
if not isinstance(judged, dict) or judged.get("ผ่าน") is not True or judged.get("บัตรคิว") not in KEPT:
    stop(f"{Path(judged_rel).name} ไม่ใช่ข่าวที่ได้บัตรคิว ({' '.join(KEPT)}) · ข่าวที่ให้ทิ้งไม่ต้องติดป้าย", False)
if not isinstance(judged.get("ชื่อที่ห้ามเอ่ย"), list) or not judged["ชื่อที่ห้ามเอ่ย"]:
    stop(f"{Path(judged_rel).name} ไม่มีรายชื่อที่ห้ามเอ่ย", False)
sheet_text = (job / sheet_rel).read_text(encoding="utf-8-sig")
if sheet_text.count(SUMMARY_LINE) != 1:
    stop(f"{Path(sheet_rel).name} ไม่มีบรรทัด \"{SUMMARY_LINE}\" 1 บรรทัด · โต๊ะ News Value ต้องเป็นรุ่น 2.12 ขึ้นไป", False)
carry = [p for p in inputs if not worker_side(p)]
sides = [p for p in inputs if worker_side(p)]
if len(sides) != 1:
    stop(f"ขาเข้าต้องมีค่าติดชิ้นงานจากโต๊ะ News Value 1 ชุด (ได้ {len(sides)})", False)
raws = [news_rel]
names_in = [Path(p).name for p in carry]
if len(set(names_in)) != len(names_in):
    stop(f"ขาเข้ามีไฟล์ชื่อซ้ำกัน ({', '.join(sorted({n for n in names_in if names_in.count(n) > 1}))}) · "
         "ส่งต่อในโฟลเดอร์เดียวไม่ได้", False)
raw_rel = raws[0]
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", raw_text, re.M)
    return m.group(1).strip() if m else ""


i = raw_text.find("## เนื้อข่าว")
body = raw_text[i + len("## เนื้อข่าว"):].strip() if i >= 0 else ""
if not [x for x in body.splitlines() if x.strip() and not x.startswith("คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม")]:
    stop(f"ใบข่าว {Path(raw_rel).name} ไม่มีเนื้อข่าว (หัวข้อ \"## เนื้อข่าว\" ว่างหรือไม่มี) · ติดป้ายจากหัวข้ออย่างเดียวไม่ได้", False)

values = json.loads((job / sides[0]).read_text(encoding="utf-8-sig")).get("values")
if not isinstance(values, dict) or not values.get("คิว"):
    stop("ค่าติดชิ้นงานจากโต๊ะ News Value ไม่มีช่อง คิว · 🗂 ตู้เอกสารเรียงข่าวไม่ได้", False)
values = dict(values)
link = str(values.get("url") or field("ลิงก์ต้นทาง")).strip().strip("<>").strip()
if not re.fullmatch(r"https?://[^\s/]+\.[^\s/]+(/\S*)?", link):
    stop(f"หาลิงก์ข่าวไม่เจอ (ไม่มีช่อง url ที่ติดมากับชิ้นงาน และบรรทัด \"- ลิงก์ต้นทาง:\" ในใบข่าวไม่ใช่ลิงก์: {link or 'ไม่มี'})", False)
code = hashlib.sha256(link.encode("utf-8")).hexdigest()[:10]  # รหัสข่าว (สัญญาไฟล์ข้อ 1)
if judged.get("ข่าว") != code:
    stop(f"{Path(judged_rel).name} เป็นของข่าวอื่น (รหัสในไฟล์ {judged.get('ข่าว')} · รหัสจากลิงก์ {code})", False)
host = re.sub(r"^www\.", "", link.split("/")[2].split("@")[-1].split(":")[0].lower())
banned = [str(w) for w in judged["ชื่อที่ห้ามเอ่ย"]]  # โต๊ะ News Value คิดไว้ที่เดียว (กติกากลางข้อ 6)
title = " ".join(str(values.get("title") or field("หัวข้อข่าว")).split())
if not title:
    stop("หาหัวข่าวไม่เจอ (ไม่มีช่อง title ที่ติดมากับชิ้นงาน และไม่มีบรรทัด \"- หัวข้อข่าว:\" ในใบข่าว)", False)
if not str(values.get("title") or "").strip():
    values["title"] = title
values.setdefault("url", link)
NOW = datetime.now(TH)

if stage == "before":
    when = field("เวลา")
    prompt = "\n".join([
        "ข้อมูลจากกติกาของกล่อง (ใช้ประกอบคู่มือ):",
        f"- เวลาตอนนี้ (เวลาไทย): {NOW:%Y-%m-%d %H:%M}",
        f"- เวลาของข่าวตามไฟล์: {when or 'ไม่มี'} (ถือว่าเป็นเวลาไทย · ใช้ตอบวันที่เหตุการณ์)",
        "- เรื่องอะไร เลือกได้จากรายการนี้เท่านั้น (ตามตัวอักษรทุกตัว): " + " · ".join(TOPICS),
        "- ตารางชื่อมาตรฐาน (ข่าวเขียนแบบไหนก็ตาม ให้เขียนชื่อในช่อง ใคร ตามชื่อหน้าเครื่องหมาย ←):",
        *[f"  {k} ← {', '.join(al)}" for k, al in NAMES.items()],
    ])
    print(f"ข่าว {code} ({host}) · ขาเข้า {len(inputs)} ไฟล์")
    write("_form_before.json", {"attach": [raw_rel], "prompt": prompt})
    sys.exit(0)

# ---- after: ตรวจคำตอบ ----------------------------------------------------------------------------------------
try:
    answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    stop("คำตอบไม่ใช่ JSON", True)
r = answer.get("record") if isinstance(answer, dict) else None
if not isinstance(r, dict):
    stop("คำตอบต้องมี record เป็นแบบฟอร์มตาม schema", True)
problems = []
if answer.get("port") != PORT:
    problems.append(f"port ต้องเป็น \"{PORT}\" (ได้ {answer.get('port')!r})")
LINK = re.compile(r"https?://|www\.", re.I)
SEPS = (";", "::", "|", "=", ",")  # ตัวคั่นในบรรทัดของ Note (ป้ายคั่นรายการด้วย ,)


def line_of(v) -> str:
    return " ".join(v.split()) if isinstance(v, str) else ""


def bad_words(label: str, text: str) -> None:
    if LINK.search(text):
        problems.append(f"{label} มีลิงก์ · กล่องนี้ไม่เขียนลิงก์ ให้เขียนเป็นคำพูดธรรมดา")
    hit = [w for w in banned if w.lower() in text.lower()]
    if hit:
        problems.append(f"{label} เอ่ยชื่อสำนักข่าว ({', '.join(hit)}) · ห้ามเอ่ยชื่อสำนักข่าว ให้พูดถึงตัวข่าวหรือคนพูดจริงแทน")


# ---- ซ่อมรูปแบบ (14 ธ.ค. 2569) ------------------------------------------------------------------------------------
# เรื่องรูปแบบล้วนๆ โปรแกรมแก้ให้เอง ไม่ตีกลับ: AI ไม่เห็นคำตอบเดิมตอนตอบใหม่ จึงเขียนใหม่ทั้งใบแล้วไปผิดที่อื่นแทน
# เนื้อหาที่ขาดหรือผิดกติกา (ไม่มีเหตุการณ์ มีลิงก์ เอ่ยชื่อสำนักข่าว วันที่ผิด) ยังตีกลับเหมือนเดิม
EVENT_LONG = 240  # บอก AI ว่า 160 · เกินเล็กน้อยรับไว้ ไม่ตัดท้าย เพราะท้ายประโยคมักเป็นตัวเลข
WORD_LONG = 60
NUM_OK = re.compile(r"[+-]?\d[\d,]*(\.\d+)?%?(\s*[-–]\s*\d[\d,]*(\.\d+)?%?)?")
NUM_UNIT = re.compile(r"([+-]?\d[\d,]*(?:\.\d+)?)(?:\s*[-–]\s*(\d[\d,]*(?:\.\d+)?))?\s*(.*)")
# หน่วยเงินก้อนใหญ่ → หน่วยล้าน (แบบเดียวกับตัวอย่างในคู่มือ: 12,079.20 ล้านบาท = 12079.20) · ยาวก่อนสั้น
MILLIONS = (("ล้านล้าน", 1_000_000), ("แสนล้าน", 100_000), ("หมื่นล้าน", 10_000), ("พันล้าน", 1_000),
            ("trillion", 1_000_000), ("billion", 1_000), ("bn", 1_000))


def fix_seps(text: str) -> str:
    """ตัวคั่นของ Note ในประโยคเหตุการณ์ → จุลภาค (ไม่แยกข้อ เพราะเลขข้อต้องนิ่ง)"""
    return re.sub(r"\s*(?:::|;)\s*", ", ", text).strip(" ,")


def fix_name(text: str) -> str:
    return " ".join(re.sub(r"::|[;|=,]", " ", text).split())


def fix_num(x: str) -> list[str]:
    """ตัวเลขที่ AI เขียนหน่วยติดมา → ตัวเลขตามข่าว และค่าหน่วยล้านถ้าเป็นเงินก้อนใหญ่ · ไม่ได้ขึ้นต้นด้วยตัวเลข (Type 25) = ไม่ใช่ตัวเลขหลัก"""
    if NUM_OK.fullmatch(x):
        return [x]
    m = NUM_UNIT.fullmatch(x)
    if not m:
        return []
    nums = [n.replace(",", "") for n in m.group(1, 2) if n]
    unit = m.group(3).strip().casefold()
    times = next((v for w, v in MILLIONS if unit.startswith(w)), None)
    big = [format((Decimal(n) * times).normalize(), "f") for n in nums] if times else []
    return ["-".join(nums), *big]


def str_list(v, label: str) -> list[str]:
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        problems.append(f"{label} ต้องเป็นรายการข้อความ")
        return []
    return [line_of(x) for x in v]


summary = line_of(r.get("เรื่องโดยย่อ"))
if not 10 <= len(summary) <= 400:
    problems.append("เรื่องโดยย่อ ต้องเป็นประโยคเดียว ยาว 10–400 ตัวอักษร")
elif "::" in summary:
    problems.append("เรื่องโดยย่อ ห้ามมี :: (ใช้เป็นตัวคั่นใน Note)")
bad_words("เรื่องโดยย่อ", summary)
events = str_list(r.get("เหตุการณ์ในข่าว"), "เหตุการณ์ในข่าว")
if not 1 <= len(events) <= EVENTS_MAX:
    problems.append(f"เหตุการณ์ในข่าว ต้องมี 1–{EVENTS_MAX} ข้อ (ได้ {len(events)}) · ข่าวรวมหลายเรื่องให้เลือกเรื่องที่มีตัวเลขหรือการตัดสินใจ")
events = [fix_seps(ev) for ev in events]
for k, ev in enumerate(events, 1):
    if not 8 <= len(ev) <= EVENT_LONG:
        problems.append(f"เหตุการณ์ในข่าว ข้อ {k} ต้องยาว 8–160 ตัวอักษร (ใคร ทำอะไร เมื่อไร ตัวเลขหลัก)")
    bad_words(f"เหตุการณ์ในข่าว ข้อ {k}", ev)

tag = r.get("ป้าย") if isinstance(r.get("ป้าย"), dict) else None
if tag is None:
    stop("คำตอบต้องมี ป้าย ตาม schema", True)
who = str_list(tag.get("ใคร"), "ป้าย.ใคร")
who = [x for x in map(fix_name, who) if x][:10]
for x in who:
    if not 1 <= len(x) <= 60 or any(s in x for s in SEPS):
        problems.append(f"ป้าย.ใคร \"{x}\" ต้องยาว 1–60 ตัวอักษร ไม่มี ; :: | = ,")
    bad_words("ป้าย.ใคร", x)
topics = str_list(tag.get("เรื่องอะไร"), "ป้าย.เรื่องอะไร")
topics_raw, topics = topics, list(dict.fromkeys(t for t in topics if t in TOPICS))[:2]  # คู่มือ: อย่างแรกคือเรื่องหลัก
if not topics:
    problems.append(f"ป้าย.เรื่องอะไร ต้องมี 1–2 อย่าง จากรายการตามตัวอักษรทุกตัว (ได้ {topics_raw})")
nums_raw = str_list(tag.get("ตัวเลขหลัก"), "ป้าย.ตัวเลขหลัก")
nums_fixed = [n for x in nums_raw[:8] for n in fix_num(x)]
words = str_list(tag.get("คำหลัก"), "ป้าย.คำหลัก")
words_raw = words  # คำที่ใช้ไม่ได้ (กว้างหรือยาวเกิน) ตัดทิ้ง ขอแค่เหลือคำที่ใช้ได้อย่างน้อยหนึ่งคำ
words = [x for x in map(fix_name, words) if 2 <= len(x) <= WORD_LONG and word_key(x) not in GENERIC][:6]
if not words:
    problems.append(f"ป้าย.คำหลัก ต้องมีคำเฉพาะเรื่องนี้ 1–6 คำ ยาว 2–40 ตัวอักษร ไม่ใช่คำกว้าง (ได้ {words_raw})")
for x in words:
    bad_words("ป้าย.คำหลัก", x)
day = line_of(tag.get("วันที่เหตุการณ์"))
try:
    d0 = date.fromisoformat(day)
    if not NOW.date() - timedelta(days=400) <= d0 <= NOW.date() + timedelta(days=1):
        problems.append(f"ป้าย.วันที่เหตุการณ์ {day} ห่างจากวันนี้เกินไป · ใช้ปี ค.ศ. แบบ YYYY-MM-DD")
except ValueError:
    problems.append(f"ป้าย.วันที่เหตุการณ์ ต้องเป็น YYYY-MM-DD ปี ค.ศ. (ได้ {day!r})")
if problems:
    stop(" · ".join(problems), True)

# ---- ป้ายแบบกลาง (4.1ค เทียบด้วยตัวนี้) --------------------------------------------------------------------------
std = {"ใคร": list(dict.fromkeys(name_std(x) for x in who)),
       "เรื่องอะไร": list(dict.fromkeys(topics)),
       "ตัวเลขหลัก": list(dict.fromkeys(n for x in nums_fixed for n in nums_std(x))),
       "คำหลัก": list(dict.fromkeys(words)),
       "วันที่เหตุการณ์": day}
tagged = {"ข่าว": code, "ลิงก์ข่าว": link, "เว็บต้นทาง": host, "title": values["title"], "เรื่องโดยย่อ": summary,
          "เหตุการณ์ในข่าว": events, "ป้าย": std, "ป้ายที่ AI เขียน": {"ใคร": who, "ตัวเลขหลัก": nums_raw},
          "ชื่อที่ห้ามเอ่ย": banned, "เวลาอ่าน": f"{NOW:%Y-%m-%d %H:%M}"}
files = [{"name": f"{code}/{Path(p).name}", **({"text": sheet_text.replace(SUMMARY_LINE, f"- เรื่องโดยย่อ: {summary}", 1)} if p == sheet_rel else {"from": p})}
         for p in carry]  # ไฟล์ของโต๊ะ News Value ชื่อเดิม ตรงทุกไบต์ ยกเว้นใบคะแนนข่าวที่เติมเรื่องโดยย่อ
files.append({"name": f"{code}/_ป้ายข่าว-{code}.json", "json": tagged})
print(f"ข่าว {code}: ใคร {', '.join(std['ใคร'])} · เรื่อง {', '.join(std['เรื่องอะไร'])} · เลข {', '.join(std['ตัวเลขหลัก']) or '-'}"
      f" · คำ {', '.join(std['คำหลัก'])} · วัน {day}")
write("_form_result.json", {"port": PORT, "files": files, "values": values})
