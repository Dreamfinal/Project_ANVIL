"""เฝ้า 5 แปลข่าว · โหมดซิ่ง (คุณTop 29 พ.ย. 2569 "วางแผนซิ่ง + แผนที่ทำให้ไม่เพี้ยนอีก" → "เริ่มตามแผน")
แผน: work/เฝ้า5/แผนซิ่ง_เฝ้า5_29พย.md

หลัก: AI เขียนแค่ถ้อยคำ ส่วนที่ต้องตรงทุกตัวอักษร (ลิงก์ รหัสข่าว ชื่อไฟล์ หัวไฟล์ วันที่ หมวด) ไฟล์นี้ทำเองและตรวจก่อนส่ง

ไฟล์เดียวใช้กับ 5 แบบกล่อง (ตารางฉบับ ตัวเทียบตัวเลข ตัวจัดลิงก์ชุดเดียวกัน ไม่ให้ต่างกันเอง):
  กล่องแบบฟอร์ม   python w5_desk.py before|after <งาน>   (รู้ว่ากล่องไหนจากพอร์ตส่ง)
    1.1 บก.แปล      พอร์ต ใบสั่งแปล|พักงาน · AI เลือกฉบับ + เหตุผล + ช่องหัวเว็บภาษาไทยหนึ่งชุด
    นักแปล 23 ภาษา   พอร์ต บทแปล|พักงาน · AI แปลทีละชิ้นตามรหัส ⟦T⟧ ⟦B1⟧ … ลิงก์เป็นรหัส ⟦L1⟧ …
  กล่อง Python     python w5_desk.py   (โฟลเดอร์งาน = ที่ทำงาน · รู้ว่ากล่องไหนจาก ports.json)
    1.1ข แจกใบมอบหมาย  รับ ใบสั่งแปล → พอร์ตของฉบับที่เลือก (ชิ้นละโฟลเดอร์ <รหัส>/) + พักงาน
    1.4 นักแปล · ไทย   รับ งานแปล → บทแปล <รหัส>.TH.md (คัดบทความเดิม ไม่ใช้ AI)
    3.3 ประกอบ (เดิม 2.3 ทีมประกอบ)         รับ ชุดงาน → output + web-news (17 ช่อง ตรวจด้วย web_check_formula1.py ของโรงงานอัพขึ้นเว็บ)

30 พ.ย. 2569 (คุณTop "ให้รูปไปอยู่เฝ้า 5 และประกอบไปอยู่ที่เฝ้า 5" · "ก เพิ่มกล่องคำบรรยาย" · แผน
work/เฝ้า5/แผนย้ายรูปมาเฝ้า5_30พย.md): บทความมาจากเฝ้า 4 ตรงๆ ไม่มีแพ็ก · รูปทำพร้อมกับการแปล ตอน บก.แปล ทำงาน
ยังไม่มีรูป จึงไม่เขียน cover_alt · กล่อง 2.6 คำบรรยายรูป เขียน cover_alt ทุกฉบับจากรูปจริงไว้ใน คำบรรยายรูป.json
ข้างรูป · 3.3 ประกอบ หยิบของฉบับตัวเอง
    2.6 คำบรรยายรูป (แบบฟอร์ม) พอร์ต รูปพร้อมคำบรรยาย|พักงาน · AI ดูรูปจริง เขียน cover_alt ทั้ง 24 ฉบับในงานเดียว

3 ธ.ค. 2569 (คุณTop "อยากให้การแก้ไขเราเป็นแบบ USB type C ที่ไม่ว่าจะเสียบด้านไหน มันก็ใช้ได้" · แผน
work/เฝ้า5/ตรวจ2.1_3ธค/แผนทำให้แข็งแรง_3ธค.md ทาง ข): สายเดียว ทำรูปก่อนแล้วค่อยแปล
    รับจาก เฝ้า 4 → 1.1 บก.แปล → 2.1 … 2.5 → 2.5ข หยิบใบสั่งแปล (🧭 เส้นทาง) → 2.6 → 1.1ข → นักแปล → 3.1 → 3.2 → 3.3
  · รูปเดินไปกับข่าว: 2.6 ส่งใบสั่งแปลและบทความต่อพร้อมรูป · 1.1ข ส่งรูปเข้า 3.1 ทางพอร์ต รูป คู่กับบทแปลของเรื่องเดียวกัน
  · ทุกข่าวต้องมีรูป: 2.1 พักได้เฉพาะบทความที่ไม่มีเนื้อข่าว · 2.2 ภาพจริงไม่ได้ = ภาพแนวคิด (ไม่ตีกลับเพราะคำว่า "ภาพจริง" แล้ว)
  · บรีฟสามส่วนแบบใหม่ของทีม (One-line · แนวทางภาพ · ภาพที่ต้องค้นหา) · 2.2 อ่านบรีฟแบบเดิมได้ด้วย
  · บทความที่พาดหัวไม่มี "# " ใช้บรรทัดข้อความแรกเป็นพาดหัว

3 ธ.ค. 2569 (คุณTop "รื้อไปเลย และเขียนตัวเลขใหม่ด้วย"): เลขกล่องเรียงใหม่ตามลำดับงาน เลขข้างบนเป็นเลขเดิม
    1 บก.แปล สั่งงาน: 1.1 บก.แปล · 1.2 พักงาน
    2 ทำรูป: 2.1 … 2.5 (เลขเดิม) · 2.6 หยิบใบสั่งแปล (เดิม 2.5ข) · 2.7 คำบรรยายรูป (เดิม 2.6) · 2.8 พักงาน
    3 แปล: 3.1 แจกใบมอบหมาย (เดิม 1.1ข) · 3.2 … 3.27 นักแปล (เดิม 1.2 … 1.25 · 1.28 · 1.29) · 3.28 พักงาน
    4 ประกอบ: 4.1 AND ครบทุกชิ้น (ถอดออก 15 ธ.ค. 2569 ดูข้างล่าง) · 4.2 จับคู่ · 4.3 ประกอบ · 4.4 ผลงานสุดท้าย · 4.5 พักงาน (เดิม 3.1 … 3.5)
  นักแปลรู้ว่าตัวเองเป็นฉบับไหนจากชื่อภาษาในชื่อกล่อง (หลัง "·") ไม่ใช่จากเลข

15 ธ.ค. 2569 (คุณBig ทาง ข "รูปเดินไปกับใบมอบหมาย"): รัน Auto ทีละกล่อง 4.1 AND ครบทุกชิ้น รู้ไม่ได้ว่านักแปลเสร็จครบหรือยัง
รูปจึงไปจับคู่ผิดข่าว · ตอนนี้ 3.1 ใส่รูป + ข้อมูลภาพ.md + คำบรรยายรูป.json ลงโฟลเดอร์ของทุกฉบับ (ไม่ส่งพอร์ต รูป แล้ว) ·
นักแปลทุกภาษา (รวม 3.4 ไทย) ส่งรูปออกไปพร้อมบทแปลในโฟลเดอร์ <รหัส>/ เดียวกัน · 4.1 ถอดออก · 4.2 ตรวจว่ารูปกับบทแปล
ในโฟลเดอร์เดียวกันเป็นข่าวเดียวกัน · ภาษาไหนเสร็จก็ไปประกอบได้เลย ไม่รอภาษาอื่น
"""
import datetime
import hashlib
import json
import re
import shutil
import sys
from decimal import Decimal
from pathlib import Path

# one file for every box of เฝ้า 5 that uses it, word for word (owner 1 Dec 2026 evening: after 3 versions ran side by side)
# ---------------------------------------------------------------- the 21 open editions (ตารางของ บก.แปล + ทะเบียนของเว็บ)
# port name, edition, language, country on the web, script
EDITIONS = [
    ("ไทย", "th", "th", "thailand", "thai"),
    ("อังกฤษสากล", "gl", "en", "global", "latin"),
    ("เกาหลี", "kr", "ko", "south-korea", "hangul"),
    ("ตุรกี", "tr", "tr", "turkiye", "latin"),
    ("เบงกาลี", "bd", "bn", "bangladesh", "bengali"),
    ("โปรตุเกสบราซิล", "br", "pt", "brazil", "latin"),
    ("ฟิลิปิโน", "ph", "fil", "philippines", "latin"),
    ("มลายูมาเลเซีย", "my", "ms", "malaysia", "latin"),
    ("รัสเซีย", "ru", "ru", "russia", "cyrillic"),
    ("สเปนโคลอมเบีย", "co", "es", "colombia", "latin"),
    ("สเปนเม็กซิโก", "mx", "es", "mexico", "latin"),
    ("ฮินดี", "in", "hi", "india", "devanagari"),
    ("อาหรับอียิปต์", "eg", "ar", "egypt", "arabic"),
    ("อูรดู", "pk", "ur", "pakistan", "arabic"),
    ("อาหรับซาอุดี", "sa", "ar", "saudi-arabia", "arabic"),
    ("อังกฤษไนจีเรีย", "ng", "en", "nigeria", "latin"),
    ("อาหรับยูเออี", "ae", "ar", "united-arab-emirates", "arabic"),
    ("อังกฤษแอฟริกาใต้", "za", "en", "south-africa", "latin"),
    ("สเปนริโอปลาตาอาร์เจนตินา", "ar", "es", "argentina", "latin"),
    ("อังกฤษเคนยา", "ke", "en", "kenya", "latin"),
    ("อังกฤษสิงคโปร์", "sg", "en", "singapore", "latin"),
]
BY_PORT = {e[0]: e for e in EDITIONS}
BY_ED = {e[1]: e for e in EDITIONS}
SCRIPTS = {
    "thai": r"[฀-๿]", "latin": r"[A-Za-zÀ-ɏ]", "hangul": r"[가-힯ᄀ-ᇿ㄰-㆏]",
    "han": r"[一-鿿]", "kana": r"[぀-ヿ一-鿿]", "cyrillic": r"[Ѐ-ӿ]",
    "devanagari": r"[ऀ-ॿ]", "bengali": r"[ঀ-৿]",
    "arabic": r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]", "ethiopic": r"[ሀ-᎟]",
}
ANY_LETTER = re.compile("|".join(SCRIPTS.values()))
AUTHOR, SOURCE = "Worldclassbroker Team", "WCB Newsroom"  # 2.3 คู่มือ: ค่าที่ผู้ใช้กำหนดสำหรับโรงงานข่าวนี้
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")
CODE = re.compile(r"⟦\s*L\s*(\d+)\s*⟧")
UNIT = re.compile(r"^⟦(T|B\d+)⟧")
EM_DASH = "—"
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
COMMAS = re.compile(r"[,،、，;]")
# a thousands mark inside a number (15,947 · ١٥٬٩٤٧) is not a list comma: the web keeps it whole in a quoted item
DIGIT_COMMA = re.compile(r"(?<=\d)[,٬٫](?=\d)")  # 15,947 · 2,5 млрд (16 Dec 2026: decimals too)
MAX_WEBP = 200_000
TH_TIME = datetime.timezone(datetime.timedelta(hours=7))
KP_HEAD = re.compile(r"^\s*(?:#+\s*|\*\*\s*)?KEY\s*POINTS\s*(?:\*\*)?\s*:?\s*$", re.I)
ID_LINE = re.compile(r"^\*\*รหัสข่าว:\*\*\s*(\S+)\s*$")
BOX_DIR = Path(__file__).resolve().parent
# asset:/broker: ที่เว็บรู้จัก 89 + 150 (ถอดจาก "ภาคผนวก — ทะเบียน tag" ของคู่มือ 2.3 ทีมประกอบเดิม 29 พ.ย. 2569)
TAGS = frozenset(['asset:aapl', 'asset:ada', 'asset:amzn', 'asset:arkk', 'asset:asx200', 'asset:audusd', 'asset:bnb', 'asset:brent', 'asset:btc', 'asset:cac40', 'asset:cn10y', 'asset:copper', 'asset:csi300', 'asset:dax40', 'asset:de10y', 'asset:delta', 'asset:doge', 'asset:dowjones', 'asset:dxy', 'asset:eth', 'asset:eurjpy', 'asset:eurthb', 'asset:eurusd', 'asset:fixedincome', 'asset:ftse100', 'asset:gb10y', 'asset:gbpjpy', 'asset:gbpusd', 'asset:gld', 'asset:globalequity', 'asset:goldfund', 'asset:goldth', 'asset:googl', 'asset:hangseng', 'asset:ibit', 'asset:jp10y', 'asset:jpythb', 'asset:kbank', 'asset:kospi', 'asset:kub', 'asset:meta', 'asset:moneymarket', 'asset:msft', 'asset:nasdaq100', 'asset:natgas', 'asset:nifty50', 'asset:nikkei225', 'asset:nvda', 'asset:palmoil', 'asset:ptt', 'asset:qqq', 'asset:reitfund', 'asset:rmf', 'asset:rubber', 'asset:savingsbond', 'asset:set', 'asset:set50', 'asset:shib', 'asset:smh', 'asset:sol', 'asset:sp500', 'asset:spy', 'asset:ssf', 'asset:sti', 'asset:stoxx50', 'asset:sugar', 'asset:taiex', 'asset:tdex', 'asset:th02y', 'asset:th10y', 'asset:thaiequity', 'asset:thaiesg', 'asset:thaiesgx', 'asset:tlt', 'asset:tsla', 'asset:us02y', 'asset:us10y', 'asset:us30y', 'asset:usdchf', 'asset:usdjpy', 'asset:usdt', 'asset:usdthb', 'asset:vn30', 'asset:voo', 'asset:vti', 'asset:wti', 'asset:xagusd', 'asset:xauusd', 'asset:xrp', 'broker:activtrades', 'broker:acy', 'broker:admiral', 'broker:aetos', 'broker:afterprime', 'broker:alpari', 'broker:alpforex', 'broker:amarkets', 'broker:amegafx', 'broker:atfx', 'broker:avatrade', 'broker:axi', 'broker:axiory', 'broker:bdswiss', 'broker:belleofx', 'broker:binance', 'broker:binanceth', 'broker:bitazza', 'broker:bitget', 'broker:bitkub', 'broker:blackbull', 'broker:bls', 'broker:bybit', 'broker:capex', 'broker:capitalcom', 'broker:cmcmarkets', 'broker:coinbase', 'broker:coinsth', 'broker:cryptocom', 'broker:cxm', 'broker:daol', 'broker:dcfx', 'broker:dnamarkets', 'broker:dooprime', 'broker:doto', 'broker:dukascopy', 'broker:easymarkets', 'broker:ebc', 'broker:eightcap', 'broker:errante', 'broker:eterwealth', 'broker:etoro', 'broker:exclusive', 'broker:exness', 'broker:fairmarkets', 'broker:fbs', 'broker:firstrade', 'broker:forex4you', 'broker:forexcom', 'broker:fpmarkets', 'broker:freshforex', 'broker:fss', 'broker:fullerton', 'broker:fusionmarkets', 'broker:fxcc', 'broker:fxchoice', 'broker:fxcl', 'broker:fxcm', 'broker:fxdd', 'broker:fxgt', 'broker:fxnovus', 'broker:fxopen', 'broker:fxpig', 'broker:fxpremax', 'broker:fxprimus', 'broker:fxpro', 'broker:fxtm', 'broker:fxview', 'broker:gate', 'broker:gmimarkets', 'broker:gofx', 'broker:gomarkets', 'broker:grandcapital', 'broker:hantec', 'broker:headway', 'broker:hfm', 'broker:htfx', 'broker:ibkr', 'broker:icmarkets', 'broker:ig', 'broker:infinitas', 'broker:infinox', 'broker:instaforex', 'broker:invx', 'broker:ironfx', 'broker:iux', 'broker:just2trade', 'broker:justmarkets', 'broker:kkps', 'broker:kraken', 'broker:ks', 'broker:kss', 'broker:kucointh', 'broker:landfx', 'broker:lib', 'broker:lirunex', 'broker:litefinance', 'broker:marketscom', 'broker:maxbit', 'broker:mexc', 'broker:mitrade', 'broker:moneta', 'broker:moomoo', 'broker:mtrading', 'broker:multibank', 'broker:murrentrade', 'broker:naga', 'broker:neotrades', 'broker:nixse', 'broker:nordfx', 'broker:oanda', 'broker:octafx', 'broker:okx', 'broker:oqtima', 'broker:orbex', 'broker:orbix', 'broker:paxforex', 'broker:pepperstone', 'broker:puprime', 'broker:richsmart', 'broker:roboforex', 'broker:saxo', 'broker:schwab', 'broker:squared', 'broker:startrader', 'broker:swissquote', 'broker:t212', 'broker:t4trade', 'broker:thinkmarkets', 'broker:tickmill', 'broker:tiger', 'broker:tmgm', 'broker:topfx', 'broker:tradingpro', 'broker:upbit', 'broker:upbitth', 'broker:vantage', 'broker:voyafx', 'broker:vtmarkets', 'broker:webull', 'broker:weltrade', 'broker:windsor', 'broker:worldforex', 'broker:xchief', 'broker:xm', 'broker:xspring', 'broker:xtb', 'broker:yuanta', 'broker:zeromarkets', 'broker:zfx'])
# หมวดข่าวของเว็บ (2 ธ.ค. 2569 คุณBig ทาง ข: ข่าวสายใหม่จากเฝ้า 4 มาไม่มีหัวไฟล์ category subcat date · 1.1 บก.แปล เลือก
# หมวดครั้งเดียวต่อข่าว date = วันที่ 1.1 รัน) · คัดตรงจาก NEWS_TREE ของ web_check_formula1.py ตัวตรวจของ 3.3 ต้องตรงกันทุกตัว
WEB_NEWS_TREE = {"central-bank": ["boe", "boj", "bot", "central-banks", "ecb", "fed", "fed-chair", "fomc", "interest-rate", "pboc", "rba"], "economic-data": ["consumer-confidence", "cpi", "gdp", "inflation", "non-farm", "pce", "pmi", "retail-sales", "trade-balance", "unemployment"], "economy": ["china-economy", "emerging-markets", "europe-economy", "global-economy", "india-economy", "japan-economy", "recession", "thailand-economy", "us-debt", "us-economy"], "forex": ["aud", "cad", "chf", "cny", "currency-war", "eur", "forex-market", "fx-intervention", "gbp", "inr", "jpy", "krw", "nzd", "reserves", "sgd", "thb", "usd"], "commodity": ["agriculture", "copper", "energy", "gold", "natural-gas", "oil", "opec", "silver"], "stock-market": ["china-stocks", "dow-jones", "europe-stocks", "hang-seng", "india-stocks", "indices", "japan-stocks", "nasdaq", "set-index", "sp500", "thai-stocks-news", "us-stocks"], "stocks": ["ai", "banking-stocks", "dividend", "earnings", "energy-stocks", "ev", "ipo", "mna", "semiconductor", "tech-stocks"], "crypto": ["altcoin", "bitcoin", "crypto", "crypto-regulation", "defi", "ethereum", "solana", "usdt", "xrp"], "investment": ["bond", "etf", "forex-cfd", "funds", "investing"], "geopolitics": ["international", "trade-war", "us", "war"], "people": ["cathie-wood", "elon-musk", "jamie-dimon", "jensen-huang", "larry-fink", "michael-saylor", "ray-dalio", "sam-altman", "trump", "warren-buffett"]}



class Refuse(Exception):
    """The AI's answer cannot be used: it answers again, told why (retry)."""


class Stop(Exception):
    """The job itself cannot go on (wrong inputs): no retry."""


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def read(p: Path) -> str:
    """as text with LF line ends: a file the worker wrote for a form box has Windows line ends (CRLF)"""
    return p.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")


def save(p: Path, text: str) -> None:
    """as bytes: text mode on Windows would turn LF into CRLF (and CRLF into CR CR LF)"""
    p.write_bytes(text.encode("utf-8"))


# ---------------------------------------------------------------- the article
def split_front(md: str) -> tuple[dict, list[str], str]:
    """({key: value} of the article's front matter, its raw lines, the body after it)"""
    m = re.match(r"^﻿?---\r?\n(.*?)\r?\n---\r?\n(.*)$", md, re.S)
    if not m:
        return {}, [], md
    fields, key = {}, None
    for line in m.group(1).splitlines():
        if re.match(r"^\s+-\s+", line) and key:  # YAML list item of the key above
            fields.setdefault(key, [])
            if isinstance(fields[key], list):
                fields[key].append(line.split("-", 1)[1].strip().strip("\"'"))
            continue
        k, sep, v = line.partition(":")
        if sep and not line.startswith(" "):
            key = k.strip()
            fields[key] = v.strip().strip("\"'") if v.strip() else []
    return fields, m.group(1).splitlines(), m.group(2)


HEADLINE_MAX = 200  # letters: a longer first line is a paragraph, not a headline written without "# "


def plain_title(s: str) -> str:
    """a headline without bold marks: 15 Dec 2026 the เฝ้า 4 article came as "# **พาดหัว**" and the web showed the
    ** in the title · removes every ** and a __ that wraps the whole headline"""
    s = re.sub(r"\*\*", "", s).strip()
    m = re.fullmatch(r"__(.+)__", s)
    return (m.group(1) if m else s).strip()


def plain_headline(body: str) -> str:
    """the body with its headline marked "# " when it has none (3 Dec 2026: the test story 12860144 came with its
    headline as plain text, and 1.1ข parked it "บทความไม่มีพาดหัว"): the first line of text after the code line, a
    paragraph of its own · a first line that looks like a list, a table or a long paragraph is left as it is"""
    lines = body.replace("\r\n", "\n").split("\n")
    if any(re.match(r"^\s*#\s+\S", x) for x in lines):
        return body
    for i, x in enumerate(lines):
        s = x.strip()
        if not s or ID_LINE.match(s):
            continue
        if re.match(r"^(?:[-*+|>]|\d+[.)])\s", s) or s.startswith("|") or len(s) > HEADLINE_MAX:
            return body
        lines[i:i + 1] = ["# " + s.strip("*").strip(), ""]
        return "\n".join(lines)
    return body


def article_units(md: str) -> dict:
    """The article in pieces to translate: T = headline, B1.. = paragraphs, list items, headings, tables, in order.
    {front, title, units: [{id, kind, prefix, text, group}], kp_group}. Links stay as they are here (code_links)."""
    front, _, body = split_front(md)
    body = plain_headline(body)
    paras, cur = [], []
    for line in body.replace("\r\n", "\n").split("\n"):
        if line.strip():
            cur.append(line.rstrip())
        elif cur:
            paras.append(cur)
            cur = []
    if cur:
        paras.append(cur)
    title, units, n = None, [], 0
    for g, lines in enumerate(paras):
        first = lines[0].strip()
        if title is None and re.match(r"^#\s+\S", first):
            title = plain_title(re.sub(r"^#\s+", "", first))
            if len(lines) > 1:  # text right under the H1 with no blank line: a paragraph of its own
                lines = lines[1:]
                first = lines[0].strip()
            else:
                continue
        if ID_LINE.match(first) and len(lines) == 1:
            continue
        if KP_HEAD.match(first) and len(lines) == 1:
            units.append({"id": None, "kind": "kp", "prefix": "", "text": "**KEY POINTS**", "group": g})
            continue
        if all(re.match(r"^\s*\|", x) for x in lines):
            n += 1
            units.append({"id": f"B{n}", "kind": "ตาราง", "prefix": "", "text": "\n".join(lines), "group": g})
            continue
        if all(re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", x) for x in lines):
            for x in lines:
                m = re.match(r"^(\s*(?:[-*+]|\d+[.)])\s+)(.*)$", x)
                n += 1
                units.append({"id": f"B{n}", "kind": "ข้อในรายการ", "prefix": m.group(1), "text": m.group(2), "group": g})
            continue
        m = re.match(r"^(#{1,6}\s+)(.*)$", first)
        if m and len(lines) == 1:
            n += 1
            units.append({"id": f"B{n}", "kind": "หัวข้อย่อย", "prefix": m.group(1), "text": m.group(2), "group": g})
            continue
        n += 1
        units.append({"id": f"B{n}", "kind": "ย่อหน้า", "prefix": "", "text": "\n".join(x.strip() for x in lines), "group": g})
    return {"front": front, "title": title, "units": units}


def code_links(art: dict) -> dict:
    """links → ⟦L1⟧ ⟦L2⟧ … (one code per link, the same link the same code): the AI never types a link"""
    links: dict[str, str] = {}

    def one(m: re.Match) -> str:
        u = m.group(0).rstrip(".,;:")
        code = links.setdefault(u, f"L{len(links) + 1}")
        return f"⟦{code}⟧" + m.group(0)[len(u):]
    art = dict(art)
    art["title"] = LINK.sub(one, art["title"] or "")
    art["units"] = [{**u, "text": LINK.sub(one, u["text"])} if u["id"] else u for u in art["units"]]
    art["links"] = {c: u for u, c in links.items()}
    return art


def codes_of(s: str) -> list[str]:
    return sorted(f"L{m}" for m in CODE.findall(s))


def put_links(s: str, links: dict[str, str]) -> str:
    return CODE.sub(lambda m: links.get(f"L{m.group(1)}", m.group(0)), s)


# ---------------------------------------------------------------- numbers
NATIVE = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹०१२३४५६७८९০১২৩৪৫৬৭৮৯๐๑๒๓๔๕๖๗๘๙", "0123456789" * 5)
NUM = re.compile(r"\d+(?:(?:[.,٫٬'’]|[    ](?=\d{3}(?!\d)))\d+)*")
THAI_YEAR_SHORT = re.compile(r"(?:ปี|พ\.ศ\.|[ก-ฮ]\.[ก-ฮ]\.)\s*$")


def key(token: str) -> str:
    """the digits of a number, no separators, no zeros at the ends: 46.02 = 46,02 · 120,000 ล้าน = 120 billion"""
    return re.sub(r"\D", "", token).strip("0") or "0"


CLOCK = re.compile(r"(?<![\d:])(\d{1,2})[:h](\d{2})(?![\d:])")  # 8:30 · 23h25
CLOCK_KO = re.compile(r"(\d{1,2})\s?[시時点點]\s?(\d{1,2})\s?[분分]")  # 10시 41분 · 10時41分
WORDS = {w: str(n) for n, w in enumerate("thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(), 13)} | {
    "thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80", "ninety": "90",  # "Twenty ETFs paid …"
    "noon": "12", "midday": "12", "midnight": "0", "العشرين": "20", "العشرون": "20", r"двадцатк\w*": "20"}  # مجموعة العشرين · «Двадцатка» = G20
BIG_UNITS = {"조": 10**12, "兆": 10**12, "억": 10**8, "億": 10**8, "亿": 10**8, "만": 10**4, "萬": 10**4, "万": 10**4}
BIG = re.compile(r"(?:\d[\d,.]*\s?[조兆억億亿만萬万]\s?)+(?:\d[\d,]*)?")


def big_number(m: re.Match) -> str:
    """143억 2,800만 → 14328000000: one number written in steps (Korean, Chinese, Japanese), compared as one"""
    total = Decimal(0)
    for n, u in re.findall(r"(\d[\d,.]*)\s?([조兆억億亿만萬万]?)", m.group(0)):
        try:
            total += Decimal(n.replace(",", "").rstrip(".")) * BIG_UNITS.get(u, 1)
        except ArithmeticError:
            return m.group(0)
    return f"{total:f} " if total == total.to_integral_value() else m.group(0)


def plain_digits(s: str) -> str:
    """16 Dec 2026: 8:30 is the same time as 08.30 · 143억 2,800만 is one number"""
    s = CLOCK_KO.sub(lambda m: f"{m.group(1)}.{int(m.group(2)):02d}", CODE.sub(" ", s).translate(NATIVE))
    return BIG.sub(big_number, CLOCK.sub(r"\1.\2", s))


def source_numbers(s: str) -> list[tuple[str, set[str]]]:
    """(the number as written, the keys a translation may write it as): พ.ศ. → ค.ศ. · 69 after ปี/ธ.ค. → 2026 ·
    21.00 น. → 9 (pm) · small whole numbers (≤ 12) are not listed: a translation may write them as words"""
    s = plain_digits(s)
    out = []
    for m in NUM.finditer(s):
        tok = m.group(0)
        if re.fullmatch(r"\d{1,2}", tok) and int(tok) <= 12:
            continue
        keys = {key(tok)}
        if re.fullmatch(r"\d{4}", tok) and 2400 <= int(tok) <= 2700:
            keys.add(key(str(int(tok) - 543)))
        if re.fullmatch(r"\d{2}", tok) and THAI_YEAR_SHORT.search(s[:m.start()]):
            keys |= {key(str(2500 + int(tok) - 543)), key(str(2500 + int(tok) - 543)[2:])}
        t = re.fullmatch(r"(\d{1,2})[.:](\d{2})", tok)
        if t and 13 <= int(t.group(1)) <= 23:
            keys.add(key(f"{int(t.group(1)) - 12}{t.group(2)}"))
        if t and int(t.group(1)) == 0:  # 00.01 น. = 12:01 a.m.
            keys.add(key(f"12{t.group(2)}"))
        out.append((tok, keys))
    return out


def target_tokens(s: str) -> list[tuple[str, list[str]]]:
    """(the key, the keys of its parts) of each number: a space may join the digits of one number (14 328) or stand
    between two (2026 401(k) · 20 777-9), 16 Dec 2026"""
    return [(key(m.group(0)), [key(x) for x in re.split(r"\s", m.group(0))]) for m in NUM.finditer(plain_digits(s))]


def target_numbers(s: str) -> set[str]:
    return {k for whole, parts in target_tokens(s) for k in (whole, *parts)}


def number_problems(src: str, dst: str, allowed: set[str], year: str = "") -> list[str]:
    """year: the article's own year (2026): "on December 15" without it is not a number lost (16 Dec 2026)"""
    have = target_numbers(dst) | {key(n) for w, n in WORDS.items() if re.search(rf"\b{w}\b", dst.lower())}
    missing = [tok for tok, keys in source_numbers(src) if not keys & have and not (year and re.fullmatch(r"\d{4}", tok) and key(year) in keys)]

    def known(k: str) -> bool:
        return k in allowed or (len(k) <= 2 and int(k) <= 12)
    extra = sorted({whole for whole, parts in target_tokens(dst) if not known(whole) and not (len(parts) > 1 and all(map(known, parts)))})
    bad = []
    if missing:
        bad.append("ตัวเลขในต้นฉบับหายไป: " + ", ".join(dict.fromkeys(missing)))
    if extra:
        bad.append("มีตัวเลขที่ต้นฉบับไม่มี: " + ", ".join(extra))
    return bad


def all_keys(texts: list[str]) -> set[str]:
    keys = set()
    for s in texts:
        for _, k in source_numbers(s):
            keys |= k
        keys |= target_numbers(s)
    return keys


LATIN_NAME = re.compile(r"\b(?:[A-Z][a-z][A-Za-z0-9]*|[A-Za-z]*[a-z][A-Z][A-Za-z0-9]*)\b")


def names_of(s: str) -> list[str]:
    """names written in Latin letters in a Thai article (Samsung, VietQR, College Board): a Latin-script edition keeps them"""
    return list(dict.fromkeys(LATIN_NAME.findall(CODE.sub(" ", s))))


def has_name(name: str, text: str) -> bool:
    """16 Dec 2026: capitals do not decide. Thai articles write common words with a capital (AI Agent, Basis Points, Cost
    Basis), English writes "AI agents", "basis points", and good translations were refused for it"""
    return re.search(r"(?<![a-z])" + re.escape(name.lower().replace("centre", "center")), text.lower().replace("centre", "center")) is not None


# English words a Thai article writes with a capital but no name: an edition in another language translates them (Data Center
# → veri merkezi), so they are asked for only in the English ones (16 Dec 2026)
COMMON = set("""account agency agent agents agreement agreements alternative applications arms ask audit auto backlog balance bank bill bond bonds
    breakout bubble budget business call capacity capital carbon case cash center chief cloud committee commodity communications consensus contract
    core cost credit crypto currency cyber data date deal debt declaration deficit demand digital disclosure discount dividend dot drone duty
    earnings economy energy equity exchange executive export federal finance fiscal fixed flow flows forecast foreign free fund funds future futures
    gain gap general global gold goods governance government gross growth guidance holdings hybrid import income index industry inference inflation
    information infrastructure interest interim investment joint labor leverage license liquidation liquidity loan long margin market markets
    memorandum merger minister mission mode monetary money mortgage net obligations office offer officer operations option options order outlook
    over overweight par performance plan platform plot point points policy portfolio post power premium press price prime privacy private processing
    product production profit program project proposed protocol public quantitative quantum quarter rally rate rating real rebound recession
    reciprocal refinancing reform release remote report reports research reserve resolution return revenue review risk rule rules safe safety sales
    section sector security sell sentiment server service services session share shares short sideway sideways slippage solar spot spread stablecoin
    stake standard state statement stock stocks storage strategic strategy sub summit supply support swap system tanker target tariff tariffs tax tech
    technology tender term test tightening token trade trading training transaction transfer treasury underweight union unit update upside value vehicle
    volatility volume warning wealth yield yields""".split())


MONTHS = ("January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec"
          "|Enero|Pebrero|Marso|Abril|Mayo|Hunyo|Hulyo|Agosto|Setyembre|Oktubre|Nobyembre|Disyembre")
DATE_MDY = re.compile(rf"\b((?:{MONTHS})\.?) (\d{{1,2}}), (\d{{4}})\b")
DATE_DMY = re.compile(r"(\d{1,2} [^\s\d,]+)[,،] (\d{4})(?!\d)")


def tidy(t: str) -> str:
    """what a program puts right itself, so the AI is not asked to translate the whole story again (16 Dec 2026): the long
    dash → the short one (as the Thai edition does) · [source]([L1]) → [source](⟦L1⟧)"""
    t = re.sub(r"[ \t]*" + EM_DASH + r"[ \t]*", " – ", t)
    return re.sub(r"\]\(\s*[\[⟦]?\s*L\s*(\d+)\s*[\]⟧]?\s*\)", r"](⟦L\1⟧)", t).strip()


THAI_YEAR = re.compile(r"(?<![\d.,])(25[4-9]\d|260\d)(?![\d.,]*\d)")  # a bare 2569 in a Thai article is a year (an amount is 2,569)


def west_years(t: str, src: str) -> str:
    """the Buddhist years of the Thai text left as they are in a translation: November 2569 → November 2026 (16 Dec 2026)"""
    thai = set(THAI_YEAR.findall(plain_digits(src)))
    if not thai or not THAI_YEAR.search(t):
        return t
    t = THAI_YEAR.sub(lambda m: str(int(m.group(1)) - 543) if m.group(1) in thai else m.group(0), t)
    return re.sub(r"(\d{4}[년年]?)\s*[(（]\1[)）]", r"\1", t)  # 2026년(2569년) → 2026년


def tidy_phrase(x: str) -> str:
    """an impact phrase takes no comma (the manual also asks for dates as "November 26, 2026"): January 10, 2027 → 10 January
    2027 · 10 जनवरी, 2027 → 10 जनवरी 2027 · ; → –"""
    x = DATE_DMY.sub(r"\1 \2", DATE_MDY.sub(r"\2 \1 \3", tidy(x)))
    x = re.sub(r"\s*;\s*", " – ", x).strip()
    bare = DIGIT_COMMA.sub("", x)
    if len(COMMAS.findall(bare)) == 1:  # one clause after another: "대만, 150억 달러 펀드 가동" · a list (two commas) goes back to the AI
        x = re.sub(r"(?<!\d)\s*[,،、，]\s*|\s*[,،、，](?!\d)\s*", " – ", x, count=1).strip()
    return x


def script_problem(text: str, script: str) -> str | None:
    letters = ANY_LETTER.findall(text)
    if not letters:
        return "ไม่มีตัวอักษรเลย"
    thai = re.findall(SCRIPTS["thai"], text)
    if script != "thai" and thai:
        i = re.search(SCRIPTS["thai"], text).start()
        return f"ยังมีตัวอักษรไทยหลงอยู่: «{text[max(0, i - 20):i + 30]}»"
    mine = len(re.findall(SCRIPTS[script], text))
    need = 0.9 if script == "latin" else 0.5
    if mine / len(letters) < need:
        return f"ตัวอักษรของภาษานี้มีแค่ {mine * 100 // len(letters)}% ของทั้งหมด (ต้องเขียนเป็นภาษาของฉบับนี้)"
    return None


# ---------------------------------------------------------------- ช่องหัวเว็บ
WEB_TEXT = ("excerpt", "verdict", "cover_caption")  # cover_alt: กล่อง 2.6 คำบรรยายรูป (ALT_MIN / ALT_MAX)
ALT_FILE = "คำบรรยายรูป.json"
ALT_MIN, ALT_MAX = 15, 250  # ตัวอักษร: สั้นกว่านี้ไม่ได้บรรยาย ยาวกว่านี้ Google ตัด
IMAGE_NOTE = "ข้อมูลภาพ.md"


IMPACT_MAX = {"thai": 60}  # a translation runs longer than the Thai phrase: the manual still asks for 60, 80 is refused (16 Dec 2026)


def web_problems(w: dict, script: str) -> list[str]:
    bad = []
    for k in WEB_TEXT:
        v = w.get(k)
        if not isinstance(v, str) or not v.strip():
            bad.append(f"{k} ว่าง")
        elif "\n" in v.strip():
            bad.append(f"{k} ต้องเป็นบรรทัดเดียว")
    imp = w.get("impact")
    if not isinstance(imp, list) or not 2 <= len(imp) <= 4 or not all(isinstance(x, str) and x.strip() for x in imp):
        bad.append("impact ต้องมี 2–4 วลี")
    else:
        bad += [f"impact «{x}» มีจุลภาค (ใช้คำเชื่อมแทน)" for x in imp if COMMAS.search(DIGIT_COMMA.sub("", x))]
        most = IMPACT_MAX.get(script, 80)
        bad += [f"impact «{x}» ยาวเกิน (ให้ไม่เกิน 60 ตัวอักษร)" for x in imp if len(x.strip()) > most]
    if not bad:
        if w["excerpt"].strip() == w["verdict"].strip():
            bad.append("verdict ซ้ำกับ excerpt")
        text = " ".join([*(w[k] for k in WEB_TEXT), *imp])
        if EM_DASH in text:
            bad.append("ห้ามใช้ขีดยาว (—) ในข้อความที่ขึ้นเว็บ")
        odd = script_problem(text, script)
        if odd:
            bad.append(f"ช่องหัวเว็บ: {odd}")
    return bad


def fm_value(v) -> str:
    if isinstance(v, list):
        return "[" + ", ".join(json.dumps(str(x).replace('"', "”"), ensure_ascii=False) for x in v) + "]"
    return str(v).replace("\n", " ").strip()


def front_text(fields: dict) -> str:
    return "---\n" + "".join(f"{k}: {fm_value(v)}\n" for k, v in fields.items()) + "---\n"


# ---------------------------------------------------------------- form boxes
class Job:
    def __init__(self, root: Path):
        self.dir = root
        self.info = read_json(root / "_form_job.json")
        self.ports = list(self.info.get("ports_out") or [])
        self.files = [p for p in self.info["inputs"] if not p.endswith(".values.json")
                      and not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name)]
        self.role = ("desk" if "ใบสั่งแปล" in self.ports else "translate" if "บทแปล" in self.ports
                     else "alt" if ALT_PORT in self.ports else "brief" if BRIEF_PORT in self.ports
                     else "dig" if DIG_LIST in self.ports else None)
        if not self.role:
            raise Stop("กติกานี้ใช้กับ 1.1 บก.แปล นักแปล 2.1 บก.ทำรูป 2.2 นักเจาะภาพ และ 2.6 คำบรรยายรูป ของเฝ้า 5 เท่านั้น "
                       f"(พอร์ตส่ง {self.ports})")

    def find(self, test) -> list[str]:
        return [p for p in self.files if test(p)]


def the_article(job: Job) -> str:
    """the article: in บทความ/ (a pack, as before 30 Nov 2026) or the one .md that came straight from เฝ้า 4"""
    md = lambda p: p.lower().endswith(".md") and not Path(p).name.startswith("_") and Path(p).name != IMAGE_NOTE  # noqa: E731
    arts = job.find(lambda p: md(p) and "/บทความ/" in "/" + p) or job.find(md)
    if len(arts) != 1:
        raise Stop(f"งานต้องมีบทความ 1 ไฟล์ (.md) (ได้ {len(arts)}: {arts[:5]})")
    return arts[0]


def story_of(name: str, text: str) -> str:
    m = re.search(r"^\*\*รหัสข่าว:\*\*\s*(\S+)\s*$", text, re.M)
    code = m.group(1) if m else re.sub(r"^\[[0-9.]+\]", "", Path(name).stem)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", code):
        raise Stop(f"หารหัสข่าวไม่ได้ ({code!r})")
    return code


# 1.1 บก.แปล
def desk_before(job: Job) -> dict:
    art = the_article(job)
    pics = job.find(lambda p: Path(p).name == "ข้อมูลภาพ.md")
    return {"attach": [art, *pics[:1]]}


def plain(v) -> str:
    """a front-matter value as text: split_front gives [] for an empty key (category: ), not \"\""""
    return v.strip() if isinstance(v, str) else ""


def desk_head(front: dict, r: dict, bad: list[str]) -> dict:
    """category subcat date for every edition (2 ธ.ค. 2569 คุณBig ทาง ข · "วันที่1.1 รัน"): the article's own front
    matter when it has them (สายเดิม), else what the AI chose (category subcat, checked against the web's register) and
    today in Thai time (date) · 1.1ข puts these into every assignment, so all editions say the same"""
    head = {"category": plain(front.get("category")), "subcat": plain(front.get("subcat")), "date": plain(front.get("date"))}
    if head["subcat"] not in WEB_NEWS_TREE.get(head["category"], ()):  # ขาด หรือไม่อยู่ในทะเบียน: ใช้คู่ของ AI (CC หมายเหตุ 1)
        cat, sub = str(r.get("category") or "").strip(), str(r.get("subcat") or "").strip()
        if cat not in WEB_NEWS_TREE:
            bad.append(f"category «{cat}» ไม่อยู่ในทะเบียนหมวดของเว็บ ({', '.join(WEB_NEWS_TREE)})")
        elif sub not in WEB_NEWS_TREE[cat]:
            bad.append(f"subcat «{sub}» ไม่ใช่หมวดย่อยของ {cat} ({', '.join(WEB_NEWS_TREE[cat])})")
        head["category"], head["subcat"] = cat, sub
    if not head["date"]:
        head["date"] = datetime.datetime.now(TH_TIME).date().isoformat()
    return head


def desk_after(job: Job, a: dict) -> dict:
    r, port = a["record"], a["port"]
    art = the_article(job)
    text = read(job.dir / art)
    sid = story_of(art, text)
    body = split_front(text)[2]
    if port == "พักงาน":
        if len(re.sub(r"\s", "", body)) > 200:
            raise Refuse("บทความมีเนื้อข่าว ห้ามพักงาน ถ้าระบุขอบเขตผลกระทบไม่ได้ ให้เลือกอย่างน้อยฉบับ ไทย")
        why = str(r.get("เหตุผลที่พักงาน") or "").strip() or "บทความว่างหรือไม่มีเนื้อข่าว"
        return {"port": "พักงาน", "files": [{"name": f"{sid}/พักงาน-{sid}.md", "text": f"# พักงาน — บก.แปล — ข่าว {sid}\n\n{why}\n"},
                                            {"name": f"{sid}/บทความ/{Path(art).name}", "from": art}]}
    bad = []
    chosen = r.get("ฉบับที่เลือก") or []
    names = [c.get("พอร์ต") for c in chosen]
    if not chosen:
        bad.append("ยังไม่ได้เลือกฉบับ")
    bad += [f"ไม่มีฉบับชื่อ {n!r} (ใช้ชื่อพอร์ตจากตารางตรงทุกตัวอักษร)" for n in names if n not in BY_PORT]
    bad += [f"เลือกฉบับ {n} ซ้ำ" for n in sorted({n for n in names if names.count(n) > 1})]
    if "ไทย" not in names:
        bad.append("ทุกข่าวต้องมีฉบับ ไทย")
    bad += [f"ฉบับ {c.get('พอร์ต')}: เหตุผลสั้นเกินไป" for c in chosen if len(str(c.get("เหตุผล") or "").strip()) < 10]
    for k in ("ประเทศที่ได้รับผลกระทบ", "ผลกระทบที่เกิดขึ้นแล้ว", "เหตุผลและหลักฐาน"):
        if not str(r.get(k) or "").strip():
            bad.append(f"{k} ว่าง")
    w = r.get("หัวเว็บ") or {}
    bad += web_problems(w, "thai")
    slug = str(w.get("slug") or "")
    if not SLUG.match(slug) or not 3 <= len(slug) <= 90:
        bad.append(f"slug «{slug}» ต้องเป็นภาษาอังกฤษตัวเล็ก ตัวเลข คั่นด้วยขีดกลาง ยาว 3–90 ตัว")
    tags = w.get("tags") or []
    bad += [f"tag «{t}» ไม่อยู่ในทะเบียน (asset:<slug> หรือ broker:<slug> ตามภาคผนวก)" for t in tags if t not in TAGS]
    if len(set(tags)) != len(tags):
        bad.append("tags ซ้ำกัน")
    head = desk_head(split_front(text)[0], r, bad)
    if bad:
        raise Refuse(" · ".join(bad))
    order = [e[0] for e in EDITIONS]
    chosen = sorted(chosen, key=lambda c: order.index(c["พอร์ต"]))
    sheet = {"รหัสข่าว": sid, "บทความ": Path(art).name,
             "ฉบับ": [{"พอร์ต": c["พอร์ต"], "เหตุผล": c["เหตุผล"].strip()} for c in chosen],
             "ขอบเขต": {k: str(r.get(k) or "").strip() for k in
                        ("ประเทศที่ได้รับผลกระทบ", "ผลกระทบที่เกิดขึ้นแล้ว", "ประเทศที่กล่าวถึงเป็นบริบท", "เหตุผลและหลักฐาน")},
             "ผู้แปลหรือข้อมูลที่ขาด": str(r.get("ผู้แปลหรือข้อมูลที่ขาด") or "").strip(), "หัวไฟล์": head,
             "หัวเว็บ": {"slug": slug, "tags": tags, "excerpt": w["excerpt"].strip(), "impact": [x.strip() for x in w["impact"]],
                         "verdict": w["verdict"].strip(), "cover_caption": w["cover_caption"].strip()}}
    return {"port": "ใบสั่งแปล", "note": f"{len(chosen)} ฉบับ: {', '.join(c['พอร์ต'] for c in chosen)}",
            "files": [{"name": f"{sid}/ใบสั่งแปล.json", "json": sheet}, {"name": f"{sid}/บทความ/{Path(art).name}", "from": art}]}


# 2.1 บก.ทำรูป (ซิ่ง 30 พ.ย. 2569 · คุณTop "อย่าลืมทำให้มันซิ่งด้วยอะ"): AI ตอบบรีฟ 3 ส่วน · กติกาเขียนไฟล์บรีฟ
# 3 ธ.ค. 2569 (คุณTop "ทำให้สิ่งที่ทีมตั้งใจเปลี่ยนให้เกิดขึ้นจริง"): สามส่วนตามคู่มือใหม่ของทีม One-line News Sentence ·
# แนวทางภาพ · ภาพที่ต้องค้นหา (เดิม Main Subject · Support Idea ซึ่งแบบฟอร์มยังบังคับอยู่ คู่มือใหม่จึงไม่มีผล) ·
# คำตอบแบบเดิมยังรับได้ (ถ้าใครเปลี่ยนแบบฟอร์มกลับ) · ทุกข่าวต้องมีรูป: พักได้เฉพาะบทความที่ไม่มีเนื้อข่าว
BRIEF_PORT = "บรีฟภาพ"
BRIEF_HEAD = "# บรีฟภาพ"
BRIEF_FIND_MAX = 8  # ภาพที่ต้องค้นหา · 2.2 ส่งลิงก์ได้ไม่เกิน 4 ภาพ ที่เหลือนักทำรูปวาดเป็นภาพแนวคิด
NEWS_MIN = 200  # ตัวอักษร (ไม่นับช่องว่าง) ของเนื้อข่าว: น้อยกว่านี้คือบทความว่าง พักได้


def brief_text(sid: str, one: str, guide: str, find: list[str]) -> str:
    """the brief in the three parts of the 2.1 manual (team, 3 Dec 2026), under its code line"""
    look = "".join(f"- {x}\n" for x in find) or "- ไม่มี (วาดภาพแนวคิดตามแนวทางภาพ)\n"
    return (f"{BRIEF_HEAD}\n\n**รหัสข่าว:** {sid}\n\n## One-line News Sentence\n{one}\n\n## แนวทางภาพ\n{guide}\n\n"
            f"## ภาพที่ต้องค้นหา\n{look}")


def news_chars(text: str) -> int:
    """letters of news in an article (no spaces): without its front matter, code line and headline"""
    body = split_front(text)[2]
    return len(re.sub(r"\s", "", "\n".join(x for x in body.split("\n")
                                           if not ID_LINE.match(x.strip()) and not re.match(r"^\s*#\s", x))))


def brief_before(job: Job) -> dict:
    return {"attach": [the_article(job)]}


def brief_parts(r: dict) -> tuple[str, str, list[str]]:
    """(one-line, แนวทางภาพ, ภาพที่ต้องค้นหา) of the answer · an answer in the form before 3 Dec 2026 (Main Subject ·
    Support Idea) is turned into the same three parts, so a form put back the old way still makes a brief 2.2 reads"""
    one = str(r.get("One-line News Sentence") or "").strip()
    items = lambda k: [str(x).strip() for x in r.get(k) or [] if str(x).strip()]  # noqa: E731
    if "แนวทางภาพ" in r or "ภาพที่ต้องค้นหา" in r:
        return one, str(r.get("แนวทางภาพ") or "").strip(), items("ภาพที่ต้องค้นหา")
    main, support = items("Main Subject"), items("Support Idea")
    guide = (f"จุดเด่น: {' / '.join(main)}" if main else "") + (f" · องค์ประกอบรอง: {' / '.join(support)}" if support else "")
    return one, guide.strip(" ·"), main


def brief_after(job: Job, a: dict) -> dict:
    art = the_article(job)
    text = read(job.dir / art)
    sid = story_of(art, text)
    r = a["record"]
    if a["port"] == "พักงาน":
        why = str(r.get("เหตุผลที่พักงาน") or "").strip()
        if len(why) < 20:
            raise Refuse("พักงานต้องบอกเหตุผล (พักได้เฉพาะเมื่อบทความไม่มีเนื้อข่าว)")
        if news_chars(text) >= NEWS_MIN:
            # 3 Dec 2026 (owner: "มันจะต้องมีรูปทุกอัน"): a story with news in it always gets a brief
            raise Refuse("บทความนี้มีเนื้อข่าว จึงพักงานไม่ได้ ทุกข่าวต้องมีรูป · ถ้าประเด็นไม่ชัดหรือข้อมูลขัดกัน ให้เขียนบรีฟจากส่วนที่ชัด "
                         "(พาดหัวกับย่อหน้าแรก) แล้วบอกจุดที่ต้องระวังไว้ในแนวทางภาพ")
        return {"port": "พักงาน", "files": [{"name": f"{sid}.md", "text": f"# พักงาน: 2.1 บก.ทำรูป · ข่าว {sid}\n\n{why}\n"}]}
    one, guide, find = brief_parts(r)
    bad = []
    if not one or "\n" in one:
        bad.append("One-line News Sentence ต้องเป็นประโยคเดียว บรรทัดเดียว")
    elif not 30 <= len(one) <= 260:
        bad.append(f"One-line News Sentence ยาว {len(one)} ตัวอักษร (15–23 คำ ราว 30–260 ตัวอักษร)")
    if not 30 <= len(guide) <= 1500:
        bad.append(f"แนวทางภาพ ยาว {len(guide)} ตัวอักษร (30–1500): บอกจุดเด่น องค์ประกอบรอง ความสัมพันธ์ และข้อควรระวัง")
    if len(find) > BRIEF_FIND_MAX:
        bad.append(f"ภาพที่ต้องค้นหา {len(find)} รายการ (ไม่เกิน {BRIEF_FIND_MAX}): เลือกเฉพาะภาพจริงที่ช่วยระบุตัวตนหรือเล่าเรื่อง")
    words = [w.casefold() for w in find]
    bad += [f"ภาพที่ต้องค้นหา «{w}» ซ้ำ" for w in sorted({w for w in words if words.count(w) > 1})]
    bad += [f"ภาพที่ต้องค้นหา «{x[:60]}…» ยาวเกิน 120 ตัวอักษร (บอกชื่อสิ่งที่ต้องค้นให้ชัด ไม่ต้องอธิบาย)" for x in find if len(x) > 120]
    bad += [f"«{x[:60]}» มีลิงก์ (บรีฟไม่ใส่ลิงก์ นักเจาะภาพค้นเอง)" for x in [one, guide, *find] if LINK.search(x)]
    if bad:
        raise Refuse(" · ".join(bad))
    return {"port": BRIEF_PORT, "note": f"ข่าว {sid} · ภาพที่ต้องค้นหา {len(find)}",
            "files": [{"name": f"{sid}.md", "text": brief_text(sid, one, guide, find)}]}


# 2.2 นักเจาะภาพ (ซิ่ง · ออกเน็ต): AI ตอบทางที่เลือกกับหน้าที่เจอ · ลิงก์ต้องเป็นหน้าที่เครื่องมือค้นเว็บเจอจริง (_form_web.json)
DIG_LIST, DIG_REF = "รายการภาพให้ดาวน์โหลด", "ภาพอ้างอิง"
FORM_WEB = "_form_web.json"
# หน้าที่ 2.3 ดาวน์โหลดได้: ชุดเดียวกับ PUBLISHERS + EXACT_PUBLISHERS ของ formula1_reference_images.py (กล่อง 2.3) ·
# เทสต์ ย้ายรูป/test_new.py เทียบว่าตรงกัน ถ้าแก้ที่นั่นต้องแก้ที่นี่
PUBLISHERS = frozenset("""
federalreserve.gov treasury.gov bea.gov bls.gov census.gov eia.gov usda.gov
sec.gov usmint.gov uscurrency.gov fred.stlouisfed.org nasa.gov energy.gov
boj.or.jp stat.go.jp mof.go.jp ecb.europa.eu europa.eu bankofengland.co.uk
bot.or.th nso.go.th set.or.th mof.go.th imf.org worldbank.org bis.org
oecd.org wto.org iea.org opec.org eia.gov un.org gold.org lbma.org.uk
bankofcanada.ca rba.gov.au rbnz.govt.nz snb.ch bundesbank.de
pboc.gov.cn stats.gov.cn rbi.org.in bi.go.id bcb.gov.br resbank.co.za
bankofkorea.or.kr bok.or.kr mas.gov.sg bnm.gov.my bsp.gov.ph
nyse.com nasdaq.com cmegroup.com ice.com euronext.com eia.gov
commons.wikimedia.org upload.wikimedia.org
""".split())
EXACT_PUBLISHERS = frozenset({'www.amd.com', 'www.bis.gov', 'www.gjsteel.co.th', 'www.hafen-hamburg.de', 'www.nvidia.com', 'thumb.wikimedia.org'})


def downloadable(url: str) -> bool:
    m = re.match(r"^https://([^/:?#@]+)(?::443)?(?:[/?#]|$)", url)
    h = m.group(1).lower() if m else ""
    return bool(h) and (h in EXACT_PUBLISHERS or any(h == d or h.endswith("." + d) for d in PUBLISHERS))


def commons_file(page: str) -> str:
    """https://commons.wikimedia.org/wiki/File:X → .../wiki/Special:Redirect/file/X (the address 2.3's commons_thumbnail
    accepts for the file of that very page) · รอบทดลอง 2 (30 พ.ย.): 2.2 ซิ่งไม่เห็น HTML ของหน้า จึงไม่รู้ลิงก์ไฟล์ภาพ
    และ 2.3 เลือกภาพจากหน้าไฟล์ของ Commons เองไม่ได้ · ไม่ใช่หน้าไฟล์ = \"\""""
    m = re.match(r"^https://commons\.wikimedia\.org/wiki/File(?::|%3A)([^/?#]+)$", page, re.I)
    return f"https://commons.wikimedia.org/wiki/Special:Redirect/file/{m.group(1)}" if m else ""


def the_brief(job: Job) -> tuple[str, str]:
    """the brief from 2.1 · more than one .md came (someone put the article in too): the one that is a brief"""
    briefs = job.find(lambda p: p.lower().endswith(".md") and not Path(p).name.startswith("_"))
    if len(briefs) > 1:
        briefs = [p for p in briefs if read(job.dir / p).lstrip().startswith(BRIEF_HEAD)] or briefs
    if len(briefs) != 1:
        raise Stop(f"งานต้องมีบรีฟภาพ 1 ไฟล์จาก 2.1 (ได้ {len(briefs)}: {briefs[:5]})")
    return briefs[0], story_of(briefs[0], read(job.dir / briefs[0]))


def brief_has_core(text: str) -> bool:
    """the brief has its one-line news sentence and what the picture is to show: in the parts 2.1 writes since
    3 Dec 2026 (## One-line News Sentence · ## แนวทางภาพ) or before (One-line News Sentence: · Main Subject: - …)"""
    one = (re.search(r"^One-line News Sentence:[ \t]*(\S.*)$", text, re.M)
           or re.search(r"^##[ \t]*One-line News Sentence[ \t]*\n(?:[ \t]*\n)*[ \t]*[^#\s]", text, re.M))
    core = (re.search(r"^Main Subject:[ \t]*\n(?:[ \t]*\n)*[ \t]*-[ \t]*\S", text, re.M)
            or re.search(r"^##[ \t]*แนวทางภาพ[ \t]*\n(?:[ \t]*\n)*[ \t]*[^#\s]", text, re.M))
    return bool(one and core)


# 3 ธ.ค. 2569: ทางภาพแนวคิดบอกนักทำรูปด้วยบรรทัดตายตัวนี้ (กติกาเขียนเอง) แทนการไล่ตีกลับคำว่า "ภาพจริง" ในคำแนะนำของ AI
# (ลองประโยคที่ AI น่าจะเขียน 5 ประโยค ถูกตีกลับ 3 ทั้งที่แค่บอกว่าหาภาพจริงไม่เจอ) · ภาพที่หาไม่พบอยู่ในหมายเหตุของชิ้นงาน
# ไม่ใส่ในโฟลเดอร์ของ 2.4 เพื่อไม่ให้นักทำรูปเข้าใจว่าต้องหาหรือรอภาพจริง (ข่าว PTG 1 ธ.ค.)
CONCEPT_LINE = "งานนี้ไม่มีไฟล์ภาพจริงมาด้วย วาดเป็นภาพแนวคิดจากแกนข่าวในบรีฟ ไม่ต้องหาหรือรอภาพจริง"


def dig_before(job: Job) -> dict:
    brief, _ = the_brief(job)
    hosts = sorted(PUBLISHERS | EXACT_PUBLISHERS)
    return {"attach": [brief],
            "prompt": "เว็บที่กล่อง 2.3 ดาวน์โหลดภาพได้ (https เท่านั้น รวมโดเมนย่อย): " + " ".join(hosts)}


def dig_after(job: Job, a: dict) -> dict:
    brief, sid = the_brief(job)
    r, port = a["record"], a["port"]
    if port == "พักงาน":
        why = str(r.get("เหตุผลที่พักงาน") or "").strip()
        if len(why) < 20:
            raise Refuse("พักงานต้องบอกเหตุผล (พักได้เฉพาะเมื่อบรีฟไม่มีประเด็นข่าวจริง)")
        if brief_has_core(read(job.dir / brief)):
            # 1 Dec 2026: 4 of 9 stories parked here as "no real picture found" though the brief was whole; the manual
            # says that case goes the concept way, and 2.4 draws it from the brief alone
            raise Refuse("บรีฟนี้มีประโยคข่าวและแนวทางภาพครบ จึงพักงานไม่ได้ ทุกข่าวต้องมีรูป · หาภาพจริงที่ใช้ได้ไม่เจอ "
                         "ให้เลือกทางภาพแนวคิด (พอร์ต ภาพอ้างอิง) แล้วบอกสิ่งที่ให้วาดจากบรีฟ")
        return {"port": "พักงาน", "files": [{"name": f"{sid}.md", "text": f"# พักงาน: 2.2 นักเจาะภาพ · ข่าว {sid}\n\n{why}\n"}]}
    # "สิ่งที่ให้วาด" since 3 Dec 2026 (was "คำแนะนำภาพแนวคิด": a form put back the old way still works)
    advice = str(r.get("สิ่งที่ให้วาด") or r.get("คำแนะนำภาพแนวคิด") or "").strip()
    missing = [str(x).strip() for x in r.get("ภาพที่หาไม่พบ") or [] if str(x).strip()]
    if port == DIG_REF:  # ทาง 3: ไม่มีภาพที่ใช้ได้ นักทำรูปสร้างภาพแนวคิดจากบรีฟ
        if len(advice) < 20:
            raise Refuse("ทางภาพแนวคิดต้องบอกสิ่งที่ให้วาดสั้น ๆ ให้นักทำรูป (ช่อง สิ่งที่ให้วาด)")
        if LINK.search(advice):
            raise Refuse("สิ่งที่ให้วาดห้ามมีลิงก์")
        gone = f" · หาไม่พบ: {'; '.join(missing)}"[:400] if missing else ""
        return {"port": DIG_REF, "note": f"ข่าว {sid} · ภาพแนวคิด{gone}",
                "files": [{"name": f"{sid}/{Path(brief).name}", "from": brief},
                          {"name": f"{sid}/{sid}_คำแนะนำภาพ.md",
                           "text": f"# คำแนะนำภาพ\n\n**รหัสข่าว:** {sid}\n\n{CONCEPT_LINE}\n\n## สิ่งที่ให้วาด\n{advice}\n"}]}
    try:  # ทาง 2: ลิงก์หน้าที่มีภาพ
        web = read_json(job.dir / FORM_WEB)
        seen = {str(p.get("url")) for p in web.get("pages") or []}
    except (OSError, ValueError):
        raise Refuse("กล่องนี้ไม่มีรายการหน้าที่ค้นเจอ (_form_web.json) จึงส่งลิงก์ไม่ได้ ให้เลือกทางภาพแนวคิด (พอร์ต ภาพอ้างอิง)") from None
    images, bad = [], []
    for x in r.get("ภาพ") or []:
        page, img = str(x.get("page_url") or "").strip(), str(x.get("image_url") or "").strip()
        if page not in seen:
            bad.append(f"page_url {page[:120]} ไม่ใช่หน้าที่เครื่องมือค้นเว็บเจอในงานนี้ (คัดลิงก์จากผลค้นตรงทุกตัวอักษร ห้ามพิมพ์เอง)")
            continue
        if not downloadable(page):
            bad.append(f"page_url {page[:120]} อยู่นอกเว็บที่ 2.3 ดาวน์โหลดได้ (ดูรายชื่อในคำสั่ง)")
            continue
        caption = str(x.get("caption") or "").strip()
        if len(caption) < 5:
            bad.append(f"ภาพจาก {page[:80]} ต้องมี caption บอกว่าเป็นภาพอะไร เกี่ยวกับข่าวอย่างไร")
            continue
        item = {"page_url": page, "caption": caption}
        # ไฟล์ภาพตรง: 2.3 ใช้ก็ต่อเมื่อไฟล์นั้นอยู่บนหน้า page_url จริง (select_image) พิมพ์ผิดจึงได้แค่โหลดไม่ได้ ไม่ได้ภาพผิด
        # (รอบทดลอง 1 · 30 พ.ย.: ตัดทิ้งเมื่อไม่อยู่ในผลค้น ทำให้ 2.3 เลือกภาพไม่ได้ทั้ง 3 ข่าว) · นอกเว็บที่โหลดได้ = ตัด
        if img and downloadable(img):
            item["image_url"] = img
        elif commons_file(page):  # หน้าไฟล์ของ Wikimedia Commons: ไฟล์ภาพตรงได้จากชื่อไฟล์ในลิงก์เอง (2.3 รู้จักทางนี้)
            item["image_url"] = commons_file(page)
        for k in ("alt", "credit", "license"):
            if str(x.get(k) or "").strip():
                item[k] = str(x[k]).strip()
        images.append(item)
    if not images and not bad:
        bad.append("ทางลิงก์ต้องมีภาพอย่างน้อย 1 รายการ ถ้าไม่มีหน้าที่ใช้ได้ให้เลือกทางภาพแนวคิด (พอร์ต ภาพอ้างอิง)")
    if len(images) > 4:
        bad.append("ภาพได้ไม่เกิน 4 รายการ")
    if bad:
        raise Refuse(" · ".join(bad[:8]))
    doc = {"story_id": sid, "brief": read(job.dir / brief), "images": images}
    if advice:
        doc["concept_advice"] = advice
    if missing:  # 2.3 lists them under "รายการที่ยังขาด" in คำอธิบายภาพ.md, for 2.4 to draw something else instead
        doc["missing"] = missing
    return {"port": DIG_LIST, "note": f"ข่าว {sid} · {len(images)} ภาพ", "files": [{"name": f"{sid}.json", "json": doc}]}


# 2.6 คำบรรยายรูป
ALT_PORT = "รูปพร้อมคำบรรยาย"


PIC_CODE = re.compile(r"^\*\*รหัสข่าว:\*\*\s*`?([A-Za-z0-9._-]+)", re.M)


def picture_problem(webps: list, notes: list, alts: list, note_text: str, sid: str) -> str:
    """15 Dec 2026 (ทาง ข · CC m1/m3): ONE rule for 3.1 แจกใบมอบหมาย, every translator and 4.2 (pair.py, same rule):
    exactly one <sid>.webp (2.5 names it so), one ข้อมูลภาพ.md whose รหัสข่าว is sid, one คำบรรยายรูป.json · "" = fine"""
    bad = []
    if len(webps) != 1:
        bad.append(f"รูป .webp ต้องมี 1 ไฟล์ (ได้ {len(webps)})")
    elif Path(str(webps[0])).stem != sid:
        bad.append(f"ชื่อรูป {Path(str(webps[0])).name} ไม่ใช่ {sid}.webp")
    if len(notes) != 1:
        bad.append(f"{IMAGE_NOTE} ต้องมี 1 ไฟล์ (ได้ {len(notes)})")
    else:
        m = PIC_CODE.search(note_text)
        if not m or m.group(1) != sid:
            bad.append(f"{IMAGE_NOTE} เป็นของข่าว {m.group(1) if m else '(ไม่มีรหัสข่าว)'} ไม่ใช่ {sid}")
    if len(alts) != 1:
        bad.append(f"{ALT_FILE} ต้องมี 1 ไฟล์ (ได้ {len(alts)})")
    return " · ".join(bad)


def the_picture(job: Job) -> tuple[str, str, str]:
    """(the .webp from 2.5, its ข้อมูลภาพ.md, the story code in it)
    No "**รหัสข่าว:**" line in the note (1 Dec 2026: 2.4 sent a PNG alone and 2.5 wrote "รหัสข่าว X", fixed in 2.5 the
    same day; a picture made before that comes back with ↻): the code 2.5 itself named the picture and its folder
    out/รูป/<code>/<code>.webp after. The folder arrives as the piece's {"folder": …} (in _data-N.json beside the
    picture) or as a sub-folder. Names written by 2.5's code, not by an AI; both must agree, else stop."""
    webps = job.find(lambda p: p.lower().endswith(".webp") and not Path(p).name.startswith("_"))
    notes = job.find(lambda p: Path(p).name == IMAGE_NOTE)
    if len(webps) != 1 or len(notes) != 1:
        raise Stop(f"งานต้องมีรูป .webp 1 ไฟล์กับ {IMAGE_NOTE} 1 ไฟล์จาก 2.5 (ได้รูป {len(webps)} · ข้อมูลภาพ {len(notes)})")
    m = PIC_CODE.search(read(job.dir / notes[0]))
    if m:
        return webps[0], notes[0], m.group(1)
    w = Path(webps[0])
    folders = {w.parent.name}
    for side in (job.dir / w.parent).glob("_data*.json"):
        try:
            folders.add(str(read_json(side).get("folder") or ""))
        except (ValueError, AttributeError):
            continue
    if w.stem in folders and re.fullmatch(r"[A-Za-z0-9._-]+", w.stem):
        return webps[0], notes[0], w.stem
    raise Stop(f"{IMAGE_NOTE} ไม่มีบรรทัด **รหัสข่าว:** และชื่อรูปกับชื่อโฟลเดอร์ของ 2.5 ไม่บอกรหัสข่าว ({webps[0]})")


def note_out(job: Job, note: str, sid: str) -> dict:
    """ข้อมูลภาพ.md as 2.6 sends it on: with the "**รหัสข่าว:**" line 3.2 จับคู่ reads (added when it has none)"""
    text = read(job.dir / note)
    if PIC_CODE.search(text):
        return {"name": f"{sid}/{IMAGE_NOTE}", "from": note}
    return {"name": f"{sid}/{IMAGE_NOTE}", "text": f"**รหัสข่าว:** {sid}\n\n{text.strip()}\n"}


PREVIEW = "ดูรูป.jpg"  # 2.5 writes it beside the .webp: a form box attaches .jpg / .png only


def the_sheet(job: Job, sid: str) -> dict:
    """the ใบสั่งแปล.json of 1.1 บก.แปล for this story, which 2.5ข หยิบใบสั่งแปล brought with the picture (before 3 Dec 2026: the 2.6ก gate)"""
    sheets = job.find(lambda p: Path(p).name == "ใบสั่งแปล.json")
    if len(sheets) != 1:
        raise Stop(f"ไม่มีใบสั่งแปลจาก 1.1 บก.แปล 1 ใบ (ได้ {len(sheets)}) · ถ้า 1.1 พักงานข่าวนี้ ข่าวนี้ไม่ได้แปล จึงไม่ต้องมีคำบรรยาย")
    s = read_json(job.dir / sheets[0])
    if str(s.get("รหัสข่าว")) != sid:
        raise Stop(f"ใบสั่งแปลเป็นของข่าว {s.get('รหัสข่าว')} แต่รูปเป็นของข่าว {sid}")
    return s


def chosen_editions(job: Job, sid: str) -> list[tuple]:
    """the editions 1.1 บก.แปล chose for this story (its ใบสั่งแปล.json) · คุณTop 30 พ.ย. 2569 "แปลเท่าที่ต้องใช้": no
    cover_alt for an edition nobody translates"""
    s = the_sheet(job, sid)
    ports = {c.get("พอร์ต") for c in s.get("ฉบับ") or []}
    eds = [e for e in EDITIONS if e[0] in ports]
    if not eds:
        raise Stop(f"ใบสั่งแปลของข่าว {sid} ไม่มีฉบับที่รู้จัก")
    return eds


def story_line(job: Job, sid: str) -> str:
    """the story in one sentence, for 2.6 to know what the picture is for (คุณTop 1 ธ.ค. 2569 "ทำด้วย": 2.4 may send
    no ข้อมูลภาพ.md saying what it meant): the excerpt 1.1 บก.แปล wrote, already in this job with the ใบสั่งแปล"""
    s = the_sheet(job, sid)
    return str((s.get("หัวเว็บ") or {}).get("excerpt") or "").strip()


def alt_missing(job: Job) -> tuple[str, str] | None:
    """(story code, why) when one leg came alone (the 2.6ก AND gate before 3 Dec 2026, a hand-put piece since), else None · the gate was "ครบทุกชิ้น": once
    the other leg goes quiet it lets what it has go (1 Dec 2026: 5 sheets came alone because 2.2 / 2.4 parked their
    pictures, and 2.6 stopped red on each)"""
    webps = job.find(lambda p: p.lower().endswith(".webp") and not Path(p).name.startswith("_"))
    sheets = job.find(lambda p: Path(p).name == "ใบสั่งแปล.json")
    if not webps and len(sheets) == 1:
        sid = str(read_json(job.dir / sheets[0]).get("รหัสข่าว") or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9._-]+", sid):
            raise Stop(f"ใบสั่งแปลไม่มีรหัสข่าว ({sheets[0]})")
        return sid, (f"รูปของข่าว {sid} ไม่มาถึง 2.6 มีแต่ใบสั่งแปล · รูปน่าจะถูกพักที่กลุ่ม 2 ทำรูป ดูที่ 2.7 พักงาน · ทำรูป "
                     "แล้วกด ↻ ที่นั่น (ข่าวนี้ยังไม่ได้แปล จะแปลหลังได้รูป)")
    if len(webps) == 1 and not sheets:
        _, _, sid = the_picture(job)
        return sid, (f"รูปของข่าว {sid} มาถึง 2.6 โดยไม่มีใบสั่งแปล · ข่าวต้องเข้าทาง รับจาก เฝ้า 4 → 1.1 บก.แปล ก่อนทำรูป "
                     "(ถ้าใส่ข่าวเข้า 2.1 ตรง ๆ จะไม่มีใบสั่งแปล) ให้ใส่ข่าวที่ รับจาก เฝ้า 4 แล้วรันใหม่")
    return None


def alt_before(job: Job) -> dict:
    gone = alt_missing(job)
    if gone:
        return {"attach": [], "prompt": f"งานนี้ไม่มีรูปให้บรรยาย: {gone[1]}\nให้ตอบพอร์ต พักงาน · คำบรรยาย [] · "
                                         "เหตุผลที่พักงาน ใส่ประโยคนี้"}
    webp, note, sid = the_picture(job)
    eds = chosen_editions(job, sid)
    look = [p for p in job.find(lambda p: Path(p).name == PREVIEW) if Path(p).parent == Path(webp).parent]
    if len(look) != 1:
        raise Stop(f"ไม่มี {PREVIEW} ข้างรูป {webp} (2.5 จัดกรอบและส่ง WebP ทำให้) จึงให้ AI ดูรูปไม่ได้")
    data = (job.dir / look[0]).read_bytes()
    line = story_line(job, sid)
    return {"attach": [note],
            "images": [{"source_id": "รูปปก", "page": 1, "path": look[0], "sha256": hashlib.sha256(data).hexdigest()}],
            "prompt": (f"ข่าวที่รูปนี้ประกอบ (สรุปหนึ่งประโยคจาก บก.แปล ใช้รู้ว่ารูปตั้งใจสื่อเรื่องอะไร แต่บรรยายเฉพาะที่เห็นในรูป): {line}\n\n"
                       if line else "")
                      + f"ฉบับที่ต้องเขียน {len(eds)} ฉบับ (ใส่ในช่อง ฉบับ ตรงทุกตัวอักษร ครบทุกฉบับ ฉบับละหนึ่งรายการ ไม่เขียนฉบับอื่น):\n"
                      + "\n".join(f"- {e[0]} · ภาษา {e[2]}" for e in eds)}


def alt_after(job: Job, a: dict) -> dict:
    gone = alt_missing(job)
    if gone:  # whatever the AI answered: this is the gate's doing, said by the rules
        sid, why = gone
        return {"port": "พักงาน", "note": f"ข่าว {sid} · ขาดคู่", "files": [
            {"name": f"พักงาน-{sid}-คำบรรยายรูป.md", "text": f"# พักงาน: 2.6 คำบรรยายรูป · ข่าว {sid}\n\n{why}\n"}]}
    webp, note, sid = the_picture(job)
    eds = chosen_editions(job, sid)
    want = {e[0] for e in eds}
    r = a["record"]
    if a["port"] == "พักงาน":
        why = str(r.get("เหตุผลที่พักงาน") or "").strip()
        if len(why) < 20:
            raise Refuse("พักงานต้องบอกเหตุผล (พักได้เฉพาะเมื่อรูปเปิดไม่ได้หรือไม่ใช่รูปข่าว)")
        return {"port": "พักงาน", "files": [{"name": f"พักงาน-{sid}-คำบรรยายรูป.md",
                                            "text": f"# พักงาน: 2.6 คำบรรยายรูป · ข่าว {sid}\n\n{why}\n"}]}
    got: dict[str, str] = {}
    bad = []
    for x in r.get("คำบรรยาย") or []:
        port, alt = str(x.get("ฉบับ") or "").strip(), str(x.get("cover_alt") or "").strip()
        if port not in BY_PORT:
            bad.append(f"ไม่มีฉบับชื่อ {port!r}")
        elif port not in want:
            bad.append(f"ฉบับ {port} ไม่ได้อยู่ในรายการที่ต้องเขียน (บก.แปล ไม่ได้เลือก)")
        elif port in got:
            bad.append(f"ฉบับ {port} ตอบซ้ำ")
        else:
            got[port] = alt
    bad += [f"ยังไม่ได้เขียนฉบับ {e[0]}" for e in eds if e[0] not in got]
    for port, alt in got.items():
        script = BY_PORT[port][4]
        if not ALT_MIN <= len(alt) <= ALT_MAX or "\n" in alt:
            bad.append(f"ฉบับ {port}: ต้องเป็นบรรทัดเดียว ยาว {ALT_MIN}–{ALT_MAX} ตัวอักษร (ได้ {len(alt)})")
        if EM_DASH in alt:
            bad.append(f"ฉบับ {port}: ห้ามใช้ขีดยาว (—)")
        odd = script_problem(alt, script)
        if odd:
            bad.append(f"ฉบับ {port}: {odd}")
    if bad:
        raise Refuse(" · ".join(bad[:15]))
    alts = {e[1]: got[e[0]] for e in eds}  # by edition code (th gl kr …), as 3.3 reads them
    return {"port": ALT_PORT, "note": f"ข่าว {sid} · {len(alts)} ฉบับ",
            "files": [{"name": f"{sid}/{Path(webp).name}", "from": webp}, note_out(job, note, sid),
                      {"name": f"{sid}/{ALT_FILE}", "json": {"รหัสข่าว": sid, "cover_alt": alts}}, *carried(job)]}


def carried(job: Job) -> list[dict]:
    """the ใบสั่งแปล and the article, sent on with the picture (3 Dec 2026, one line: 2.6 → 1.1ข makes the assignments
    from them) · named as 1.1 บก.แปล wrote them, <code>/ใบสั่งแปล.json · <code>/บทความ/<file>"""
    sheets = job.find(lambda p: Path(p).name == "ใบสั่งแปล.json")
    arts = job.find(lambda p: p.lower().endswith(".md") and "/บทความ/" in "/" + p)
    if len(sheets) != 1:
        return []
    sid = str(read_json(job.dir / sheets[0]).get("รหัสข่าว"))
    return ([{"name": f"{sid}/ใบสั่งแปล.json", "from": sheets[0]}]
            + ([{"name": f"{sid}/บทความ/{Path(arts[0]).name}", "from": arts[0]}] if len(arts) == 1 else []))


# นักแปล
def assignment(job: Job) -> tuple[str, dict]:
    sheets = job.find(lambda p: p.endswith("_ชิ้นแปล.json"))
    if len(sheets) != 1:
        raise Stop(f"งานแปลต้องมีไฟล์ _ชิ้นแปล.json 1 ไฟล์จาก 3.1 แจกใบมอบหมาย (ได้ {len(sheets)})")
    s = read_json(job.dir / sheets[0])
    label = str(job.info.get("box_label") or "")
    mine = sorted((e for e in EDITIONS if e[0] in label), key=lambda e: -len(e[0]))
    if s["พอร์ต"] in BY_PORT and (s.get("language"), s.get("country")) != BY_PORT[s["พอร์ต"]][2:4]:
        # Some older ES/AR assignment sheets omitted country. Their port still uniquely identifies the edition.
        if not (s["พอร์ต"] in {"สเปนโคลอมเบีย", "อาหรับซาอุดี", "สเปนริโอปลาตาอาร์เจนตินา"} and not s.get("country") and s.get("language") == BY_PORT[s["พอร์ต"]][2]):
            raise Stop("คู่ประเทศและภาษาในใบมอบหมายไม่ตรงฉบับ")
    if not mine or mine[0][0] != s["พอร์ต"]:
        raise Stop(f"ใบมอบหมายนี้เป็นของฉบับ {s['พอร์ต']} แต่กล่องนี้คือ {label}")
    return sheets[0], s


def picture_of(job: Job, sid: str) -> list[dict]:
    """15 Dec 2026 (คุณBig ทาง ข): the story's picture came in with the assignment (3.1 puts it in every edition) and goes
    out with the translation, so 4.2 gets one translation + its own picture per job. Checked before the AI is called:
    one .webp, its ข้อมูลภาพ.md of THIS story, its คำบรรยายรูป.json · sent as <code>/<name>, the folder of the translation"""
    webps = job.find(lambda p: p.lower().endswith(".webp") and not Path(p).name.startswith("_"))
    notes = job.find(lambda p: Path(p).name == IMAGE_NOTE)
    alts = job.find(lambda p: Path(p).name == ALT_FILE)
    bad = picture_problem(webps, notes, alts, read(job.dir / notes[0]) if len(notes) == 1 else "", sid)
    if bad:
        raise Stop(f"งานแปลต้องมีรูปของข่าว {sid} มาด้วย: {bad} · 3.1 แจกใบมอบหมาย ใส่รูปให้ทุกฉบับ "
                   "ถ้าไม่มี ให้ส่งข่าวเข้า 3.1 ใหม่จากงานที่มีรูป")
    return [{"name": f"{sid}/{Path(p).name}", "from": p} for p in (webps[0], notes[0], alts[0])]


def translate_before(job: Job) -> dict:
    sheet, s = assignment(job)
    letter = job.find(lambda p: p.endswith("_ใบมอบหมาย.md"))
    if len(letter) != 1:
        raise Stop("งานแปลต้องมีใบมอบหมาย 1 ไฟล์")
    picture_of(job, s["รหัสข่าว"])  # no picture: stop before the AI spends tokens
    return {"attach": letter}


def translate_after(job: Job, a: dict) -> dict:
    _, s = assignment(job)
    port, ed, lang, country, script = BY_PORT[s["พอร์ต"]]
    sid, r = s["รหัสข่าว"], a["record"]
    name = f"{sid}.{ed.upper()}.md"
    if a["port"] == "พักงาน":
        why = str(r.get("เหตุผลที่พักงาน") or "").strip()
        if len(why) < 20:
            raise Refuse("พักงานต้องบอกเหตุผล (พักได้เฉพาะเมื่อไม่มีบทความต้นฉบับให้แปล)")
        return {"port": "พักงาน", "files": [{"name": f"พักงาน-{sid}.{ed.upper()}.md",
                                            "text": f"# พักงาน: นักแปล {port} · ข่าว {sid}\n\n{why}\n"}]}
    want = {"T": {"text": s["พาดหัว"], "kind": "พาดหัว"}, **{u["id"]: u for u in s["ชิ้น"] if u["id"]}}
    got: dict[str, str] = {}
    bad = []
    for x in r.get("แปล") or []:
        k = str(x.get("รหัส") or "").strip().strip("⟦⟧")
        if k not in want:
            bad.append(f"รหัส {k!r} ไม่มีในต้นฉบับ")
        elif k in got:
            bad.append(f"ชิ้น {k} ตอบซ้ำ")
        else:
            got[k] = west_years(tidy(str(x.get("ข้อความ") or "")), want[k]["text"])
    bad += [f"ชิ้น {k} ยังไม่ได้แปล" for k in want if not got.get(k)]
    if bad:
        raise Refuse(" · ".join(bad[:12]))
    allowed = all_keys([w["text"] for w in want.values()] + [json.dumps(s["หัวเว็บไทย"], ensure_ascii=False)])
    for k, w in want.items():
        t, src = got[k], w["text"]
        if codes_of(t) != codes_of(src):
            bad.append(f"ชิ้น {k}: รหัสลิงก์ต้องเป็น {' '.join('⟦' + c + '⟧' for c in codes_of(src)) or 'ไม่มี'} "
                       f"(ได้ {' '.join('⟦' + c + '⟧' for c in codes_of(t)) or 'ไม่มี'})")
        if re.search(r"https?://", t):
            bad.append(f"ชิ้น {k}: ห้ามพิมพ์ลิงก์เอง ให้ใช้รหัส ⟦L…⟧ ตามต้นฉบับ")
        bad += [f"ชิ้น {k}: {p}" for p in number_problems(src, t, allowed, str(s["หัวไฟล์"].get("date", ""))[:4])]
        if script == "latin":
            miss = [n for n in names_of(src) if not has_name(n, t) and (lang == "en" or n.lower() not in COMMON)]
            if miss:
                bad.append(f"ชิ้น {k}: ชื่อเฉพาะหายไป {', '.join(miss)} (คงชื่อตามต้นฉบับ แปลกำกับในวงเล็บได้)")
        if w.get("kind") == "ตาราง" and [ln.count("|") for ln in t.split("\n")] != [ln.count("|") for ln in src.split("\n")]:
            bad.append(f"ชิ้น {k}: ตารางต้องมีแถวและช่องเท่าต้นฉบับ")
        if EM_DASH in t:
            bad.append(f"ชิ้น {k}: ห้ามใช้ขีดยาว (—)")
    whole = "\n".join(got.values())
    odd = script_problem(whole, script)
    if odd:
        bad.append(odd)
    src_len = len(ANY_LETTER.findall("\n".join(w["text"] for w in want.values())))
    if len(ANY_LETTER.findall(whole)) < src_len * 0.2:
        bad.append("บทแปลสั้นผิดปกติเมื่อเทียบกับต้นฉบับ (แปลให้ครบทุกชิ้น)")
    wr = r.get("หัวเว็บ") or {}
    thai_web = json.dumps(s["หัวเว็บไทย"], ensure_ascii=False) + "\n".join(w["text"] for w in want.values())
    wr = {k: west_years(tidy(v), thai_web) if isinstance(v, str) else [west_years(tidy_phrase(x), thai_web) if isinstance(x, str) else x for x in v] if k == "impact" and isinstance(v, list) else v
          for k, v in wr.items()}
    bad += web_problems(wr, script)
    if not bad:
        thai_w = s["หัวเว็บไทย"]
        for k in ("excerpt", "verdict"):
            bad += [f"หัวเว็บ {k}: {p}" for p in number_problems(thai_w[k], wr[k], allowed, str(s["หัวไฟล์"].get("date", ""))[:4])]
    if bad:
        raise Refuse(" · ".join(bad[:15]))
    links = s["ลิงก์"]
    text = build_translation(s, {k: put_links(v, links) for k, v in got.items()},
                             {k: (v.strip() if isinstance(v, str) else [x.strip() for x in v]) for k, v in wr.items()})
    return {"port": "บทแปล", "files": [{"name": f"{sid}/{name}", "text": text}, *picture_of(job, sid)],
            "note": f"{len(want)} ชิ้น · ลิงก์ {len(links)} · รูปไปด้วย"}


def build_translation(s: dict, got: dict[str, str], web: dict) -> str:
    """the translation file: front matter (the article's category subcat date + ช่องหัวเว็บ) · H1 · the code line · the
    pieces in the article's order with the article's own marks (## - | **KEY POINTS**)"""
    f = s["หัวไฟล์"]
    fields = {"id": s["รหัสข่าว"], "country": BY_PORT[s["พอร์ต"]][3], "language": BY_PORT[s["พอร์ต"]][2], "category": f.get("category", ""), "subcat": f.get("subcat", ""), "date": f.get("date", ""),
              "slug": s["หัวเว็บไทย"]["slug"], "tags": s["หัวเว็บไทย"]["tags"],
              **{k: web[k] for k in ("excerpt", "impact", "verdict", "cover_caption")}}
    parts, group = [], None
    for u in s["ชิ้น"]:
        line = u["text"] if not u["id"] else u["prefix"] + got[u["id"]]
        if group is not None and u["group"] == group:
            parts[-1] += "\n" + line
        else:
            parts.append(line)
        group = u["group"]
    return front_text(fields) + f"# {got['T']}\n\n**รหัสข่าว:** {s['รหัสข่าว']}\n\n" + "\n\n".join(parts) + "\n"


STEPS = {"desk": (desk_before, desk_after), "translate": (translate_before, translate_after), "alt": (alt_before, alt_after),
         "brief": (brief_before, brief_after), "dig": (dig_before, dig_after)}


def form_main(stage: str, root: Path) -> None:
    out = root / ("_form_before.json" if stage == "before" else "_form_result.json")
    try:
        job = Job(root)
        before, after = STEPS[job.role]
        if stage == "before":
            result = before(job)
            print(f"{job.role} · แนบ {len(result.get('attach') or [])} ไฟล์")
        else:
            result = after(job, read_json(root / "_form_answer.json"))
            print(f"{job.role} → {result['port']} · {len(result['files'])} ไฟล์ · {result.get('note', '')}")
    except Refuse as e:
        result = {"error": str(e), "retry": True}
    except Stop as e:
        result = {"error": str(e), "retry": False}
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        result = {"error": f"{type(e).__name__}: {e}", "retry": stage == "after"}
    out.write_text(json.dumps(result, ensure_ascii=False, default=str), encoding="utf-8")


# ---------------------------------------------------------------- Python boxes
def real_files(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.rglob("*") if p.is_file() and not p.name.startswith("_") and not p.name.endswith(".values.json"))


def hold(outs: dict, name: str, text: str) -> None:
    d = outs["พักงาน"]
    d.mkdir(parents=True, exist_ok=True)
    save(d / (UNSAFE.sub("_", name)[:80] + ".md"), text)


def letter_text(s: dict, edition: tuple) -> str:
    port, ed, lang, country, _ = edition
    lines = [f"# ใบมอบหมายงานแปล · ข่าว {s['รหัสข่าว']} · ฉบับ {port} ({lang}/{country or '-'})", "",
             "## ขอบเขตผลกระทบและหลักฐาน (จาก บก.แปล)", ""]
    for k, v in s["ขอบเขต"].items():
        lines.append(f"- {k}: {v or 'ไม่มี'}")
    lines += [f"- เหตุผลที่เลือกฉบับนี้: {s['เหตุผล']}", "",
              "## บทความต้นฉบับ (แบ่งเป็นชิ้น แปลทุกชิ้นตามรหัส)", "", f"⟦T⟧ พาดหัว", s["พาดหัว"], ""]
    for u in s["ชิ้น"]:
        if u["id"]:
            lines += [f"⟦{u['id']}⟧ {u['kind']}", u["text"], ""]
        else:
            lines += ["(ตรงนี้ในต้นฉบับมีหัว **KEY POINTS** กติกาของกล่องใส่ให้เอง ไม่ต้องแปล)", ""]
    w = s["หัวเว็บไทย"]
    lines += ["## ช่องหัวเว็บต้นฉบับภาษาไทย (แปลเป็นภาษาของฉบับนี้ ตอบในช่อง หัวเว็บ)", "",
              f"- excerpt: {w['excerpt']}", f"- impact: {' | '.join(w['impact'])}", f"- verdict: {w['verdict']}",
              f"- cover_caption: {w['cover_caption']}", ""]
    return "\n".join(lines)


def hand_out(root: Path, ins: dict, outs: dict) -> None:
    """1.1ข แจกใบมอบหมาย: one folder <รหัส>/ per edition the desk chose, into that edition's port"""
    files = real_files(ins.get("ใบสั่งแปล") or next(iter(ins.values())))
    sheets = [p for p in files if p.name == "ใบสั่งแปล.json"]
    for sp in sheets:
        sheet = read_json(sp)
        sid = sheet["รหัสข่าว"]
        arts = [p for p in files if p.parent.name == "บทความ" and p.parent.parent == sp.parent and p.suffix == ".md"]
        if len(arts) != 1:
            hold(outs, f"แจกไม่ได้-{sid}", f"# พักงาน: 3.1 แจกใบมอบหมาย · ข่าว {sid}\n\nไม่พบบทความ 1 ไฟล์คู่กับใบสั่งแปล\n")
            continue
        md = read(arts[0])
        art = article_units(md)
        if not art["title"] or not [u for u in art["units"] if u["id"]]:
            hold(outs, f"แจกไม่ได้-{sid}", f"# พักงาน: 3.1 แจกใบมอบหมาย · ข่าว {sid}\n\nบทความไม่มีพาดหัว (# …) หรือไม่มีเนื้อข่าว\n")
            continue
        # 3 Dec 2026 (owner: every story has a picture) · none: the story is not translated (no tokens on a story that
        # cannot go to the web). 15 Dec 2026 (คุณBig ทาง ข): in Auto every box runs in its own run, so "4.1 AND ครบทุกชิ้น"
        # could not tell when the translators were done and the picture went with the wrong story. Now the picture with
        # its captions goes INTO every edition's folder and the translator sends it on with its translation: 4.2 gets one
        # translation + its own picture per job. Nothing goes to port รูป any more.
        here = [p for p in files if p.parent == sp.parent]
        webps = [p for p in here if p.suffix.lower() == ".webp"]
        notes = [p for p in here if p.name == IMAGE_NOTE]
        alts = [p for p in here if p.name == ALT_FILE]
        bad = picture_problem(webps, notes, alts, read(notes[0]) if len(notes) == 1 else "", sid)
        if bad:  # same rule as the translators (CC m1): hold once here, not 26 times downstream
            hold(outs, f"ไม่มีรูป-{sid}", f"# พักงาน: 3.1 แจกใบมอบหมาย · ข่าว {sid}\n\nรูปพร้อมคำบรรยายจาก 2.7 ไม่ครบหรือไม่ตรงข่าว "
                 f"({bad}) · ทุกข่าวต้องมีรูปก่อนแปล ดูที่ 2.8 พักงาน · ทำรูป แล้วกด ↻ ที่นั่น\n")
            continue
        pics = [webps[0], notes[0], alts[0]]
        coded = code_links(art)
        front = {k: v for k, v in art["front"].items() if k in ("category", "subcat", "date")}
        head = sheet.get("หัวไฟล์") or {}
        if head:  # 1.1 เลือกคู่หมวดแล้ว (บทความมาก่อนเสมอ) · ใช้เป็นคู่ ไม่ผสมกับบทความ (2 ธ.ค. 2569 ทาง ข · CC รอบ 1)
            front["category"], front["subcat"] = head.get("category", ""), head.get("subcat", "")
            if not plain(front.get("date")):
                front["date"] = head.get("date", "")
        missing = [c["พอร์ต"] for c in sheet["ฉบับ"] if c["พอร์ต"] not in outs or c["พอร์ต"] not in BY_PORT]
        if missing:
            hold(outs, f"ไม่มีพอร์ต-{sid}", f"# พักงาน: 3.1 แจกใบมอบหมาย · ข่าว {sid}\n\nกล่องนี้ไม่มีพอร์ตของฉบับ {', '.join(missing)}\n")
        for c in sheet["ฉบับ"]:
            if c["พอร์ต"] not in outs or c["พอร์ต"] not in BY_PORT:
                continue
            e = BY_PORT[c["พอร์ต"]]
            s = {"รหัสข่าว": sid, "พอร์ต": e[0], "ฉบับ": e[1], "language": e[2], "country": e[3], "เหตุผล": c["เหตุผล"],
                 "ขอบเขต": sheet["ขอบเขต"], "หัวไฟล์": front, "หัวเว็บไทย": sheet["หัวเว็บ"], "พาดหัว": coded["title"],
                 "ชิ้น": coded["units"], "ลิงก์": coded["links"]}
            d = outs[e[0]] / sid
            (d / "ต้นฉบับ").mkdir(parents=True, exist_ok=True)
            save(d / f"{sid}_ชิ้นแปล.json", json.dumps(s, ensure_ascii=False, indent=1))
            save(d / f"{sid}_ใบมอบหมาย.md", letter_text(s, e))
            shutil.copyfile(arts[0], d / "ต้นฉบับ" / arts[0].name)
            for p in pics:  # 15 Dec 2026: the picture travels with every edition (see above)
                shutil.copyfile(p, d / p.name)
        print(f"ข่าว {sid}: {len(sheet['ฉบับ'])} ฉบับ · {len([u for u in art['units'] if u['id']])} ชิ้น · ลิงก์ {len(coded['links'])}")
    if not sheets:
        hold(outs, "ไม่มีใบสั่งแปล", "# พักงาน: 3.1 แจกใบมอบหมาย\n\nขาเข้าไม่มีไฟล์ ใบสั่งแปล.json จาก 1.1 บก.แปล\n")


def thai_copy(root: Path, ins: dict, outs: dict) -> None:
    """1.4 นักแปล · ไทย: the Thai article is the Thai edition, word for word (ขีดยาว → ขีดสั้น: เว็บไม่รับขีดยาว)"""
    files = real_files(ins["งานแปล"])
    for sp in [p for p in files if p.name.endswith("_ชิ้นแปล.json")]:
        s = read_json(sp)
        sid = s["รหัสข่าว"]
        if s["พอร์ต"] != "ไทย":
            hold(outs, f"ผิดฉบับ-{sid}", f"# พักงาน: 1.4 ไทย · ข่าว {sid}\n\nใบมอบหมายเป็นของฉบับ {s['พอร์ต']}\n")
            continue
        orig = [p for p in files if p.parent.name == "ต้นฉบับ" and p.parent.parent == sp.parent]
        if len(orig) != 1:
            hold(outs, f"ไม่มีต้นฉบับ-{sid}", f"# พักงาน: 1.4 ไทย · ข่าว {sid}\n\nไม่พบบทความต้นฉบับ 1 ไฟล์\n")
            continue
        art = article_units(read(orig[0]))
        got = {"T": art["title"], **{u["id"]: u["text"] for u in art["units"] if u["id"]}}
        dash = lambda t: re.sub(r"\s*—\s*", " - ", t)
        got = {k: dash(v) for k, v in got.items()}
        s2 = {**s, "ชิ้น": [{**u, "text": dash(u["text"])} for u in art["units"]]}
        web = {k: s["หัวเว็บไทย"][k] for k in ("excerpt", "impact", "verdict", "cover_caption")}
        # 15 Dec 2026 (คุณBig ทาง ข): the story's picture came with the assignment and goes out with the translation,
        # all in one folder <code>/ (one piece), so 4.2 gets one translation + its own picture per job
        here = [p for p in files if p.parent == sp.parent]
        webps = [p for p in here if p.suffix.lower() == ".webp"]
        notes = [p for p in here if p.name == IMAGE_NOTE]
        alts = [p for p in here if p.name == ALT_FILE]
        bad = picture_problem(webps, notes, alts, read(notes[0]) if len(notes) == 1 else "", sid)
        if bad:
            hold(outs, f"ไม่มีรูป-{sid}", f"# พักงาน: 3.4 ไทย · ข่าว {sid}\n\nงานแปลต้องมีรูปของข่าวนี้มาด้วย: {bad} · "
                 "3.1 แจกใบมอบหมาย ใส่รูปให้ทุกฉบับ\n")
            continue
        d = outs["บทแปล"] / sid
        d.mkdir(parents=True, exist_ok=True)
        save(d / f"{sid}.TH.md", build_translation(s2, got, web))
        for p in (webps[0], notes[0], alts[0]):
            shutil.copyfile(p, d / p.name)
        print(f"ข่าว {sid}: ฉบับไทย {len(got)} ชิ้น · รูปไปด้วย")


def pack(root: Path, ins: dict, outs: dict) -> None:
    """3.3 ประกอบ: each set (one translation + the story's picture) → output/<language>/<edition>/<slug>/ and
    web-news/<edition>--<slug>/ · checked with the web factory's own checker before it goes"""
    sys.path.insert(0, str(BOX_DIR))
    import web_check_formula1 as W
    now = datetime.datetime.now(TH_TIME)
    for tr in [p for p in real_files(ins["ชุดงาน"]) if re.search(r"\.[A-Z]{2}\.md$", p.name) and p.parent.name == "บทแปล"]:
        sdir = tr.parent.parent
        ed = tr.name.rsplit(".", 2)[1].lower()
        webps = [p for p in real_files(sdir / "รูป") if p.suffix.lower() == ".webp"]
        alt_files = [p for p in real_files(sdir / "รูป") if p.name == ALT_FILE]
        why = []
        if ed not in BY_ED:
            why.append(f"ไม่รู้จักฉบับ {ed}")
        if len(webps) != 1:
            why.append(f"ชุดต้องมีรูป .webp 1 ไฟล์ (ได้ {len(webps)})")
        alt = str(((read_json(alt_files[0]).get("cover_alt") or {}) if len(alt_files) == 1 else {}).get(ed) or "").strip()
        if not alt:
            why.append(f"ไม่มีคำบรรยายรูป (cover_alt) ของฉบับ {ed} ใน {ALT_FILE} จาก 2.6 คำบรรยายรูป")
        try:
            f, body = W.front(read(tr))
        except ValueError as e:
            f, body = {}, ""
            why.append(f"อ่านหัวไฟล์บทแปลไม่ได้: {e}")
        # 1 Dec 2026 (Rex + เบน): KE was Swahili before; a .KE.md must say kenya/en itself, checked before the hold
        # decision so a wrong one never reaches output / web-news
        if ed == "ke" and (f.get("country"), f.get("language")) != ("kenya", "en"):
            why.append(f"ไฟล์ KE ต้องระบุ country: kenya และ language: en (ได้ {f.get('country') or '-'}/{f.get('language') or '-'}) "
                       "อาจเป็นบทแปลสวาฮีลีเก่า")
        if why:
            hold(outs, f"{tr.stem}", "# พักงาน: 2.3 ทีมประกอบ\n\n" + "\n".join(f"- {w}" for w in why) + "\n")
            continue
        port, _, lang, country, _ = BY_ED[ed]
        m = re.match(r"^\s*#\s+(.+?)\s*\n(.*)$", body, re.S)
        title = plain_title(re.sub(r"^\[[0-9.]+\]\s*", "", m.group(1))) if m else ""
        rest = re.sub(r"^\s*\*\*รหัสข่าว:\*\*[^\n]*\n", "", m.group(2) if m else body).lstrip("\n")
        slug = f.get("slug", "")
        pic = webps[0].read_bytes()
        filled = [f"time: {now:%H:%M} (เวลาไทยตอนประกอบ ต้นฉบับไม่มีเวลา)", f"author: {AUTHOR} · source: {SOURCE} (ค่าที่ผู้ใช้กำหนด)"]
        fields = {"country": country, "language": lang, "title": title, "category": f.get("category", ""),
                  "subcat": f.get("subcat", ""), "slug": slug, "excerpt": f.get("excerpt", ""), "date": f.get("date", ""),
                  "time": f"{now:%H:%M}", "tags": f.get("tags") or [], "source": SOURCE, "author": AUTHOR,
                  "cover": f"{slug}.webp", "cover_alt": alt, "cover_caption": f.get("cover_caption", ""),
                  "impact": f.get("impact") or [], "verdict": f.get("verdict", "")}
        text = front_text(fields) + "\n" + rest
        got_f, got_body = W.front(text)
        rules = {**W.NEWS, "fixed": {}, "empty_country": country == ""}
        bad, _ = W.problems(rules, got_f, got_body, {fields["cover"]})
        if W.WATCH_EDITIONS.get(ed) != (lang, country):
            bad.append(f"ภาษาและประเทศไม่ตรงทะเบียนทีมแปลของเว็บสำหรับฉบับ {ed}")
        if len(pic) > MAX_WEBP or pic[:4] != b"RIFF" or pic[8:12] != b"WEBP":
            bad.append(f"รูปต้องเป็น WebP จริง ไม่เกิน 200 KB (ได้ {len(pic):,} ไบต์)")
        if EM_DASH in text:
            bad.append("มีขีดยาว (—) ในข้อความที่ขึ้นเว็บ")
        if alt == fields["cover_caption"].strip():
            bad.append("cover_alt ซ้ำกับ cover_caption")
        if bad:
            hold(outs, f"{ed}--{slug or tr.stem}", f"# พักงาน: 2.3 ทีมประกอบ · ฉบับ {ed} · {tr.name}\n\n"
                 + "\n".join(f"- {b}" for b in bad) + "\n")
            continue
        # 15 Dec 2026: Dev 5 4.3 had its "output" port removed (web goes from web-news) -> skip when the box has no such port
        if "output" in outs:
            o = outs["output"] / lang / ed / slug
            o.mkdir(parents=True, exist_ok=True)
            save(o / f"{slug}.md", text)
            (o / f"{slug}.webp").write_bytes(pic)
            save(o / "รายการรอยืนยัน.md", f"# รายการรอยืนยัน · {ed} · {slug}\n\n" + "\n".join(f"- {x}" for x in filled) + "\n")
        w = outs["web-news"] / f"{ed}--{slug}"
        w.mkdir(parents=True, exist_ok=True)
        save(w / f"{ed}--{slug}.md", text)
        (w / f"{slug}.webp").write_bytes(pic)
        print(f"ประกอบ {ed} · {slug} · {hashlib.sha256(text.encode()).hexdigest()[:8]}")


def python_main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    root = Path.cwd()
    ports = read_json(root / "ports.json")
    ins = {k: root / v for k, v in (ports.get("inputs") or {}).items()}
    outs = {k: root / v for k, v in (ports.get("outputs") or {}).items()}
    try:
        # which box: by its in-port, or by its out-ports when someone renamed the in-port (3 Dec 2026: the lab's 1.1ข
        # with in-port "รูป + ใบสั่งแปล (จาก 2.6)" stopped "ไม่รู้ว่ากล่องนี้คือกล่องไหน") · one in-port only
        if "ใบสั่งแปล" in ins or (len(ins) == 1 and any(e[0] in outs for e in EDITIONS)):
            hand_out(root, ins, outs)
        elif "งานแปล" in ins:
            thai_copy(root, ins, outs)
        elif "ชุดงาน" in ins:
            pack(root, ins, outs)
        else:
            raise RuntimeError(f"ไม่รู้ว่ากล่องนี้คือกล่องไหน (พอร์ตรับ {list(ins)})")
        return 0
    except Exception as e:  # noqa: BLE001 - the box's on_fail takes the job to พักงาน
        print(f"ผิดพลาด: {type(e).__name__}: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] in ("before", "after"):
        form_main(sys.argv[1], Path(sys.argv[2]).resolve())
    else:
        sys.exit(python_main())
