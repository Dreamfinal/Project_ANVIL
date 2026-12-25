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
    4 ประกอบ: 4.1 AND ครบทุกชิ้น · 4.2 จับคู่ · 4.3 ประกอบ · 4.4 ผลงานสุดท้าย · 4.5 พักงาน (เดิม 3.1 … 3.5)
  นักแปลรู้ว่าตัวเองเป็นฉบับไหนจากชื่อภาษาในชื่อกล่อง (หลัง "·") ไม่ใช่จากเลข
"""
import datetime
import hashlib
import io
import ipaddress
import json
import re
import shutil
import socket
import sys
import threading
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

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
DIGIT_COMMA = re.compile(r"(?<=\d)[,٬](?=\d{3}(?!\d))")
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
            title = re.sub(r"^#\s+", "", first).strip()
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


def plain_digits(s: str) -> str:
    return CODE.sub(" ", s).translate(NATIVE)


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
        out.append((tok, keys))
    return out


def target_numbers(s: str) -> set[str]:
    return {key(m.group(0)) for m in NUM.finditer(plain_digits(s))}


def number_problems(src: str, dst: str, allowed: set[str]) -> list[str]:
    have = target_numbers(dst)
    missing = [tok for tok, keys in source_numbers(src) if not keys & have]
    extra = sorted(k for k in have if k not in allowed and not (len(k) <= 2 and int(k) <= 12))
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
        bad += [f"impact «{x}» ยาวเกิน 60 ตัวอักษร" for x in imp if len(x.strip()) > 60]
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
BRIEF_FIND_MAX = 8  # ภาพที่ต้องค้นหา · 2.2 ส่งลิงก์ได้ไม่เกิน DIG_MAX ภาพ ที่เหลือนักทำรูปวาดเป็นภาพแนวคิด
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
        bad.append(f"แนวทางภาพ ยาว {len(guide)} ตัวอักษร (30–1500): บอกการจัดวาง ว่าอะไรเป็นตัวเอก อะไรอยู่ด้านหลัง และวัตถุใดแทนเรื่อง")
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
# 14 ธ.ค. 2569 (คุณBig "ใช้ 6 ภาพ"): เดิม 4 · ข่าวที่มีสองตัวหลักได้ภาพไม่ครบช่อง (คน สัญลักษณ์ สถานที่ วัตถุของเรื่อง) ·
# กล่อง 2.3 ตัดรายการที่เกินเลขเดียวกันนี้ (formula1_reference_images.py: IMAGE_MAX) ถ้าแก้ที่นี่ต้องแก้ที่นั่น
DIG_MAX = 6
FORM_WEB = "_form_web.json"
# 15 ธ.ค. 2569 (คุณBig "ค้นหาไปทุกเว็บเพื่อได้ภาพมา"): เลิกรายชื่อเว็บ 2.3 โหลดได้ทุกเว็บ HTTPS
# (formula1_reference_images.py ของกล่อง 2.3 กันที่อยู่ภายในเครื่อง/วงแลนเอง) · ที่นี่ตรวจแค่ว่าเป็นลิงก์ https


def downloadable(url: str) -> bool:
    return bool(re.match(r"^https://[^/:?#@\s]+(?::443)?(?:[/?#]|$)", url))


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
            or re.search(r"^##[ \t]*(?:แนวทางภาพ|โจทย์ภาพ)[ \t]*\n(?:[ \t]*\n)*[ \t]*[^#\s]", text, re.M))
    return bool(one and core)


# 3 ธ.ค. 2569: ทางภาพแนวคิดบอกนักทำรูปด้วยบรรทัดตายตัวนี้ (กติกาเขียนเอง) แทนการไล่ตีกลับคำว่า "ภาพจริง" ในคำแนะนำของ AI
# (ลองประโยคที่ AI น่าจะเขียน 5 ประโยค ถูกตีกลับ 3 ทั้งที่แค่บอกว่าหาภาพจริงไม่เจอ) · ภาพที่หาไม่พบอยู่ในหมายเหตุของชิ้นงาน
# ไม่ใส่ในโฟลเดอร์ของ 2.4 เพื่อไม่ให้นักทำรูปเข้าใจว่าต้องหาหรือรอภาพจริง (ข่าว PTG 1 ธ.ค.)
CONCEPT_LINE = "งานนี้ไม่มีไฟล์ภาพจริงมาด้วย วาดเป็นภาพแนวคิดจากแกนข่าวในบรีฟ ไม่ต้องหาหรือรอภาพจริง"


# 17 ธ.ค. 2569 (สาย C · คุณBig "ให้ทำตาม list ได้ทั้งหมด"): ทุกรายการใน "ภาพที่ต้องค้นหา" ต้องมีคำตอบ ·
# อยู่ในช่อง ภาพ หรือ ภาพที่หาไม่พบ ห้ามข้ามเงียบ (ข่าว 128628670133: รายการขาดไปโดยไม่มีใครบอก)
NO_FIND_LINE = "ไม่มี (วาดภาพแนวคิด"  # ต้นบรรทัดที่ brief_text ของ 2.1 เขียนเมื่อไม่มีภาพที่ต้องค้น (…ตามโจทย์ภาพ) / (…ตามแนวทางภาพ) ฉบับเก่า (CC 17 ธ.ค.)


def brief_items(text: str) -> list[str]:
    """the lines under ## ภาพที่ต้องค้นหา of a brief · none (old brief, or [] from 2.1) = []"""
    m = re.search(r"^##[ \t]*ภาพที่ต้องค้นหา[ \t]*\n(.*?)(?=^#|\Z)", text, re.M | re.S)
    if not m:
        return []
    items = [s.strip()[1:].strip() for s in m.group(1).splitlines() if s.strip().startswith(("-", "*"))]
    return [x for x in items if x and not x.startswith(NO_FIND_LINE) and x != "[]"]


def counted(missing: list[str]) -> int:
    """ภาพที่หาไม่พบ ที่นับได้: ไม่ซ้ำ (casefold) และยาวพอเป็นชื่อรายการ ไม่ใช่ \"-\" (CC 17 ธ.ค.)"""
    return len({m.casefold() for m in missing if len(m) >= 5})


def unanswered(text: str, found: int, missing: int) -> str:
    """Refuse text when the answer covers fewer items than the brief asked for · "" = every item answered"""
    want = brief_items(text)
    if found + missing >= len(want):
        return ""
    return (f"บรีฟขอภาพ {len(want)} รายการ แต่คำตอบมีภาพ {found} + หาไม่พบ {missing} = {found + missing} รายการ · "
            "ทุกรายการในภาพที่ต้องค้นหาต้องอยู่ในช่อง ภาพ (หาเจอ) หรือช่อง ภาพที่หาไม่พบ (หาไม่เจอ พร้อมสาเหตุ) ห้ามข้าม · "
            "ช่องเดียวกันมีหลายรายการได้ถ้าเป็นคนละสิ่ง เช่น วัตถุของเรื่อง สองรายการ ต้องค้นทั้งสอง · "
            "ภาพที่หาไม่พบ เขียนบรรทัดละหนึ่งรายการ ขึ้นต้นด้วยชื่อรายการ บรรทัดที่ซ้ำกันหรือสั้นกว่า 5 ตัวอักษรไม่นับ")


# 17 ธ.ค. 2569 (สาย C · คุณBig "แตกงานรายการละงาน"): บรีฟที่ 2.1C แตกมารายการละใบมีบรรทัดนี้ · ผลทุกแบบออกพอร์ตเดียว
# (รายการภาพให้ดาวน์โหลด) ไปกล่องรวมภาพ ซึ่งรอครบทุกใบแล้วเลือกเองว่าไปทางภาพจริงหรือภาพแนวคิด
SUB_JOB = re.compile(r"^\*\*งานย่อย:\*\* (\d+)/(\d+) · ชุด ([0-9a-f]{12})[ \t]*$", re.M)
PERSON = re.compile(r"[—–-]\s*คน(?:หลัก|รอง)\s*$")  # รายการบุคคล: ผิดคนแล้วไม่มีกล่องไหนจับได้ เกณฑ์จึงเข้มกว่าสิ่งของ (CC)
# รายการสถานที่ใช้เกณฑ์เข้มแบบเดียวกัน (คุณBig ทาง ก 17 ธ.ค. 2569: หน้าข่าวย้ายศาลมีภาพหลักเป็นประกาศ ไม่ใช่อาคาร)
PLACE = re.compile(r"[—–-]\s*สถานที่(?:รอง)?\s*$")
# ภาพหลักของหน้าหน่วยงานมักเป็นตรา/โลโก้ (CC: Wikipedia ศาลรัฐธรรมนูญ กระทรวงดิจิทัลฯ ธปท. ได้ตราทั้งหมด) · ไม่ตัด ศาลอาญาคดีทุจริต.jpg
SEAL = re.compile(r"(?:^|[/_.\- (])(?:seal|logo|emblem)(?:[/_.\- )]|$)|\.svg|ตรา(?!ด)|โลโก้", re.I)


def strict_pages(item: str) -> str:
    """the pages a person or place item may come from (AI in this box cannot see pictures) · "" for other items"""
    if PERSON.search(item):
        return "หน้า Wikipedia หรือ Commons ของคนนี้ หรือหน้าข่าวที่พาดหัวหรือคำบรรยายรูปบอกว่ารูปเป็นคนนี้"
    if PLACE.search(item):
        return ("หน้าไฟล์ Commons ที่เป็นรูปอาคาร หรือหน้า Wikipedia ของตัวอาคาร หรือหน้าข่าวที่พาดหัวหรือคำบรรยายรูปบอกว่ารูปเป็นตัวอาคารหรือสถานที่นี้ "
                "· หน้า Wikipedia หรือเว็บทางการของหน่วยงานมีภาพหลักเป็นตรา ใช้ได้เมื่อคัด alt ของรูปอาคารในหน้านั้นมาใส่ช่อง alt ตรงทุกตัวอักษร "
                "(ข่าวย้ายที่ทำการ ประกาศ หรือคำสั่ง มักมีภาพหลักเป็นเอกสาร ไม่ใช่อาคาร)")
    return ""
DIG_TRIES = 2  # หาไม่พบในครั้งแรก = ตีกลับให้ค้นใหม่ 1 ครั้ง · ครั้งที่ 2 ยอมรับ (งานหนึ่งทำได้ 3 ครั้ง เหลือ 1 ครั้งไว้แก้คำตอบผิดรูป)
JOB_TRIES = 3  # ANVIL ทำงานหนึ่งไม่เกิน 3 ครั้ง · ครั้งสุดท้ายไม่ตีกลับเพราะโหลดไม่ได้ ส่งเป็นหาไม่พบพร้อมเหตุ
SPARES = 3  # หน้าที่ AI เสนอได้ต่อหนึ่งภาพ: ลองโหลดตามลำดับ ใช้หน้าแรกที่ได้ไฟล์ภาพจริง
TRY_SECONDS = 85  # ลองทุกหน้าพร้อมกัน รอได้รวมไม่เกินนี้ (ANVIL ให้กติกาทำงานไม่เกิน 120 วินาที)
PIXELS_MAX = 40_000_000  # เท่ากับ convert_png ของ 2.3C: ใหญ่กว่านี้ 2.3C ไม่รับ


# ===== ส่วนโหลดภาพ: คัดจาก formula1_reference_images.py ของ 2.3C คำต่อคำ (test_split2.py เทียบให้) แก้ที่นั่นแล้วต้องแก้ที่นี่ =====
FILE_LIMIT = 12 * 1024 * 1024
READ_SECONDS = 25  # เพดานเวลารวมของการโหลดหนึ่งไฟล์
PNG_LIMIT = 5_000_000
USER_AGENT = 'Mozilla/5.0 (compatible; ANVIL-NewsImage/1.0)'
NAT64 = ipaddress.ip_network('64:ff9b::/96')
# ภาพแชร์กลางทั้งเว็บ (CC 15 ธ.ค.: jpx.co.jp ให้ ogp.png ป้ายชื่อเว็บ ไม่ใช่ตึก) · ไม่กรองคำว่า logo เพราะรายการ "โลโก้ X" ต้องการภาพนั้น
GENERIC_SHARE = re.compile(r'(?:^|[/_.-])(ogp?|og-?image|default|share|social|noimage|no-image|placeholder)(?:[-_.\d][^/]*)?\.(?:png|jpe?g|gif|webp)$', re.I)


def public_host(host):
    """every address the name resolves to is on the public internet"""
    if not host or host == 'localhost' or host.endswith(('.localhost', '.local', '.internal')):
        return False
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except (OSError, UnicodeError):
        return False
    addrs = {ipaddress.ip_address(i[4][0].split('%')[0]) for i in infos}

    def inner(a):  # NAT64 64:ff9b::/96 = ที่อยู่ IPv4 ข้างใน (CC 15 ธ.ค.)
        if a.version == 6 and a in NAT64:
            return ipaddress.IPv4Address(int(a) & 0xffffffff)
        return a
    return bool(addrs) and all(inner(a).is_global and not a.is_multicast for a in addrs)


def approved(url):
    p = urlsplit(url)
    host = (p.hostname or '').lower()
    if (p.scheme != 'https' or p.username is not None or p.password is not None
            or p.port not in (None, 443) or not public_host(host)):
        raise ValueError('URL ไม่ใช่ HTTPS บนอินเทอร์เน็ตสาธารณะ')
    return url


# 17 ธ.ค. 2569 (คุณBig · CC): เว็บไทยที่ใช้ WordPress ตั้งชื่อไฟล์ภาพเป็นภาษาไทย (มติชน .../ศาลอาญาคดีทุจริต.jpg) ·
# urllib ส่งได้แต่ ASCII จึงล้ม 'ascii' codec can't encode · แปลงเฉพาะตอนส่งคำขอ ไม่แตะ URL ที่ใช้เทียบหาภาพในหน้า ·
# เก็บ % ไว้ URL ที่เข้ารหัสมาแล้วจึงไม่ถูกเข้ารหัสซ้ำ
URL_SAFE = ":/?#[]@!$&'()*+,;=%~"


def ascii_url(url):
    return quote(url, safe=URL_SAFE)


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, ascii_url(approved(newurl)))


def read_public(url, accept, limit, referer=None):
    headers = {'User-Agent': USER_AGENT, 'Accept': accept}
    if referer:  # บางเว็บไม่ให้โหลดไฟล์ภาพถ้าไม่ได้มาจากหน้าของเว็บเอง
        headers['Referer'] = ascii_url(referer)  # หัว HTTP รับแค่ latin-1
    request = Request(ascii_url(approved(url)), headers=headers)
    with build_opener(PublicRedirect).open(request, timeout=15) as response:
        # timeout=15 นับแค่ช่วงที่เว็บเงียบ เว็บที่ส่งทีละน้อยค้างได้ไม่จำกัด จึงอ่านทีละก้อนแล้วตัดตามเวลารวม (CC 17 ธ.ค.)
        end, data = time.monotonic() + READ_SECONDS, bytearray()
        while len(data) <= limit:
            if time.monotonic() > end:
                raise TimeoutError(f'เว็บส่งไฟล์ช้าเกิน {READ_SECONDS} วินาที')
            chunk = response.read1(65536)
            if not chunk:
                break
            data += chunk
        if len(data) > limit:
            raise ValueError('ไฟล์ต้นทางใหญ่เกินกำหนด')
        size = response.headers.get('Content-Length', '')
        if size.isdigit() and len(data) < int(size):  # เน็ตหลุดกลางทาง: read ไม่แจ้ง error ได้ไฟล์ขาดเงียบ ๆ
            raise ValueError('ไฟล์มาไม่ครบ')
        return response.geturl(), bytes(data), response.headers.get_content_type()


class PageImages(HTMLParser):
    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.page = page
        self.images = {}
        self.links = set()
        self.main = []  # ภาพหลักที่หน้าเว็บประกาศไว้ (og:image / twitter:image) ตามลำดับที่เจอ

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'base' and a.get('href'):
            self.page = urljoin(self.page, a['href'])
        if tag == 'a' and a.get('href'):
            self.links.add(urljoin(self.page, a['href']))
        if tag in ('img', 'source'):
            values = [a.get('src'), a.get('data-src')]
            values.extend(s.strip().split()[0] for s in (a.get('srcset') or '').split(',') if s.strip())
            for v in filter(None, values):
                self.images[urljoin(self.page, v)] = a.get('alt') or ''
        key = (a.get('property') or a.get('name') or '').lower()
        if tag == 'meta' and key in ('og:image', 'og:image:url', 'og:image:secure_url', 'twitter:image') and a.get('content'):
            u = urljoin(self.page, a['content'])
            self.images.setdefault(u, '')
            if u not in self.main:
                self.main.append(u)


def commons_thumbnail(page, wanted, published):
    """Use a size-limited preview of the exact original linked by Commons."""
    original = urlsplit(wanted)
    source_page = urlsplit(page)
    if source_page.hostname != 'commons.wikimedia.org' or original.hostname not in {'commons.wikimedia.org', 'upload.wikimedia.org'}:
        return None
    approved(wanted)
    path = unquote(original.path)
    if original.hostname == 'commons.wikimedia.org':
        alias = re.fullmatch(r'/wiki/Special:Redirect/file/([^/]+)', path)
        if not alias or unquote(source_page.path) != '/wiki/File:' + alias[1]:
            return None
        paths = {unquote(urlsplit(u).path) for u in published if urlsplit(u).hostname == 'upload.wikimedia.org'}
        paths = {p for p in paths if re.fullmatch(r'/wikipedia/commons/[0-9a-f]/[0-9a-f]{2}/' + re.escape(alias[1]), p)}
        if len(paths) != 1:
            return None
        path = paths.pop()
    match = re.fullmatch(r'/wikipedia/commons/([0-9a-f]/[0-9a-f]{2}/([^/]+\.(svg|jpe?g|png)))', path, re.I)
    if not match:
        return None
    if not any(urlsplit(u).hostname == 'upload.wikimedia.org' and unquote(urlsplit(u).path) == path for u in published):
        return None
    preview_path = '/wikipedia/commons/thumb/' + match[1] + '/'
    preview_name = match[2] + ('.png' if match[3].lower() == 'svg' else '')
    choices = []
    for url in published:
        parts = urlsplit(url)
        if parts.hostname not in {'thumb.wikimedia.org', 'upload.wikimedia.org'}:
            continue
        size = re.fullmatch(re.escape(preview_path) + r'(\d+)px-' + re.escape(preview_name), unquote(parts.path))
        if size and 24 <= int(size[1]) <= 1600:
            choices.append((int(size[1]), url))
    return approved(max(choices)[1]) if choices else None


# 17 ธ.ค. 2569 (คุณBig ทาง ก · CC): รายการโลโก้ถูกตัดสองชั้น (aipass.go.th: og:image = logo-og.jpg ถูก GENERIC_SHARE ตัด แล้ว
# ทางสำรองตัดทุกภาพที่มีคำ logo) · รายการที่ caption/alt บอกว่าเป็นโลโก้ ตรา สัญลักษณ์: ไม่กรองภาพแชร์ ไม่ตัดคำ logo/seal
# และถ้าเหลือหลายภาพ เลือกภาพโลโก้ภาพแรกในหน้า · รายการคน/สถานที่ใช้ทางเดิมทุกอย่าง
LOGO_WORDS = re.compile(r'โลโก้|ตราสัญลักษณ์|ตราประจำ|สัญลักษณ์|logo|emblem|seal', re.I)  # ไม่ใช้ "ตรา" ลอย ๆ เพราะชนคำว่า อัตรา
SKIP_ALWAYS = r'banner|bullet|icon|button|pixel|masthead|social|navigation'


def raster(url, raw, mime):
    """(url, raw, mime) of a picture file · anything else raises"""
    if mime in ('text/html','image/svg+xml') or raw.lstrip().startswith(b'<'):
        raise ValueError('ต้นทางตอบเอกสารแทนไฟล์ภาพ raster')
    return url, raw, mime


def select_image(item):
    caption = str(item.get('caption') or '').strip()
    is_logo = (not re.match(r'(?:คน|สถานที่)', caption)  # ช่องคน/สถานที่ ใช้ทางเดิมแม้ caption มีคำโลโก้ (CC)
               and bool(LOGO_WORDS.search(f"{caption} {item.get('alt') or ''}")))
    page, raw, mime = read_public(item['page_url'], 'text/html,image/*', 3_000_000)
    if mime.startswith('image/'):
        return page, page
    parser = PageImages(page)
    parser.feed(raw.decode('utf-8', 'replace'))
    wanted = item.get('image_url')
    if wanted:
        resolved = urljoin(parser.page, wanted)
        published = parser.images.keys() | parser.links
        rendered = commons_thumbnail(page, resolved, published)
        if rendered:
            return page, rendered
        if resolved in published:
            return page, approved(resolved)
    def words(value):
        return ' '.join(re.findall(r'\w+', str(value or '').casefold()))
    alt = words(item.get('alt'))
    candidates = [u for u, a in parser.images.items() if len(alt) >= 5 and alt in words(a)]
    if not candidates and alt:
        # A search result may append the institution to the original image label.
        # Keep only unique, complete and descriptive source labels.
        for u, label in parser.images.items():
            phrase = re.sub(r'^(?:image|photo|picture|photograph) (?:of )?', '', words(label))
            if len(phrase.split()) >= 4 and len(phrase) >= 20 and f' {phrase} ' in f' {alt} ':
                candidates.append(u)
    if is_logo and len(candidates) != 1:
        # โลโก้: ภาพที่ alt เป็นชื่อสิ่งที่ caption ระบุ ดีกว่าภาพแชร์ของหน้า (aipass: alt "TH-AI Passport" = โลโก้โครงการตัวจริง
        # ส่วน og:image เป็นโลโก้แอป AiPASS) · หลายภาพเอาภาพแรกในหน้า
        cap = f" {words(item.get('caption'))} "
        named = [u for u, a in parser.images.items() if len(words(a)) >= 5 and f" {words(a)} " in cap]
        if named:
            return page, approved(named[0])
    if len(candidates) != 1:
        # 15 ธ.ค. 2569: เปิดทุกเว็บแล้ว หน้าข่าว/บทความทั่วไปมีหลายภาพ · ใช้ภาพหลักที่หน้าประกาศไว้ (ภาพที่ขึ้นเวลาแชร์ลิงก์)
        main = [u for u in parser.main if urlsplit(u).scheme == 'https' and (is_logo or not GENERIC_SHARE.search(unquote(urlsplit(u).path)))]
        if main:
            return page, approved(main[0])
    if not candidates and not wanted and not alt:
        skip = SKIP_ALWAYS if is_logo else SKIP_ALWAYS + '|logo|seal'
        candidates = [u for u, a in parser.images.items() if len(a.strip()) >= 8 and not re.search(skip, u+' '+a, re.I)]
    if is_logo and len(candidates) > 1:
        logos = [u for u in candidates if LOGO_WORDS.search(u + ' ' + parser.images.get(u, ''))]
        if logos:  # ไม่มีภาพโลโก้เลย = ไม่เดาภาพแรกของหน้า ให้ลงรายการที่ยังขาด (CC)
            candidates = logos[:1]
    if len(candidates) != 1:
        raise ValueError('ยืนยัน URL ภาพจากหน้าแหล่งไม่ได้ หรือพบหลายภาพ กรุณาระบุ URL ไฟล์หรือ alt ให้เจาะจง')
    return page, approved(candidates[0])
# ===== จบส่วนโหลดภาพ =====


def tried(item: dict) -> dict:
    """the item with the address of its picture file, after downloading that file once · raises when it cannot be used"""
    page, url = select_image(item)
    if str(item.get("caption") or "").startswith("สถานที่") and SEAL.search(unquote(url)):
        raise ValueError("ภาพหลักของหน้าเป็นตราหรือโลโก้ ไม่ใช่อาคาร")
    url, raw, _ = raster(*read_public(url, "image/*", FILE_LIMIT, referer=page))
    try:
        from PIL import Image
    except ImportError:  # เครื่องไม่มี Pillow: ดูหัวไฟล์แทน
        if not raw.startswith((b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"BM")) and raw[8:12] != b"WEBP":
            raise ValueError("ไฟล์ไม่ใช่ภาพที่รู้จัก") from None
    else:
        with Image.open(io.BytesIO(raw), formats=("PNG", "JPEG", "WEBP", "GIF", "BMP")) as im:
            if min(im.size) < 24 or im.width * im.height > PIXELS_MAX:  # ตรวจเท่ากับที่ 2.3C ใช้จริง (CC 17 ธ.ค.)
                raise ValueError(f"ขนาดภาพ {im.width}×{im.height} อยู่นอกช่วงที่ใช้ได้")
            im.load()  # ถอดภาพเต็ม: ไฟล์ขาดกลางทางล้มที่นี่ ไม่ไปล้มที่ 2.3C
    return {**item, "file_url": url, "file_page": page}


def first_that_loads(images: list[dict]) -> tuple[dict | None, list[str]]:
    """(the first page in order whose picture downloads, why the ones before it did not)
    All pages are tried at once, in daemon threads: a page that hangs is left behind when the rules end (CC 17 ธ.ค.)"""
    pages = images[:SPARES]
    results: list = [None] * len(pages)
    ready = [threading.Event() for _ in pages]

    def run(i: int, item: dict) -> None:
        try:
            results[i] = tried(item)
        except Exception as e:  # noqa: BLE001 - any page of the web can fail in any way; the next page is used
            results[i] = f"{urlsplit(item['page_url']).hostname}: {type(e).__name__ if not str(e) else str(e)[:120]}"
        finally:
            ready[i].set()

    for i, item in enumerate(pages):
        threading.Thread(target=run, args=(i, item), daemon=True).start()
    end, why = time.monotonic() + TRY_SECONDS, []
    for i, item in enumerate(pages):
        if not ready[i].wait(max(0.0, end - time.monotonic())):
            why.append(f"{urlsplit(item['page_url']).hostname}: ช้าเกิน {TRY_SECONDS} วินาที")
        elif isinstance(results[i], dict):
            return results[i], why
        else:
            why.append(results[i])
    return None, why


def not_found(job: Job, sid: str, brief: str, missing: list[str], advice: str) -> dict:
    """a split job that found no page: asked once more, then passed on as ภาพที่หาไม่พบ of this one item"""
    text = read(job.dir / brief)
    item = (brief_items(text) or ["ภาพ"])[0]
    attempt = job.info.get("attempt")
    if not isinstance(attempt, int) or attempt < DIG_TRIES:
        try:
            pages = read_json(job.dir / FORM_WEB).get("pages") or []
        except (OSError, ValueError, AttributeError):
            pages = []
        opened = [str(p.get("title") or "").strip()[:90] for p in pages if p.get("seen") == "เปิดอ่าน" and str(p.get("title") or "").strip()]
        raise Refuse(f"ยังหา «{item}» ไม่พบ ให้ค้นอีกครั้งด้วยคำค้นชุดใหม่ (ชื่อไทย ชื่ออังกฤษ ชื่อ + คำว่า ภาพ/โลโก้/อาคาร เว็บทางการ หน้าข่าว) · "
                     + (strict_pages(item) or "หน้าทางการหรือหน้าข่าวที่พูดถึงสิ่งนี้และมีรูปประกอบ ส่งได้เลย ไม่ต้องยืนยันว่าภาพหลักเป็นสิ่งนี้")
                     + (" · ครั้งก่อนเปิดหน้าเหล่านี้แล้ว ถ้ามีหน้าที่ตรง ให้ค้นแล้วส่งหน้านั้น: " + " | ".join(opened[:8]) if opened else ""))
    why = missing[0] if missing else f"{item}: ค้นแล้วไม่เจอหน้าที่ใช้ได้"
    doc = {"story_id": sid, "brief": text, "images": [], "missing": [why]}
    if advice and not LINK.search(advice):
        doc["concept_advice"] = advice
    return {"port": DIG_LIST, "note": f"ข่าว {sid} · หาไม่พบ: {why}"[:400], "files": [{"name": f"{sid}.json", "json": doc}]}


def dig_before(job: Job) -> dict:
    brief, _ = the_brief(job)
    return {"attach": [brief],
            "prompt": "กล่อง 2.3 ดาวน์โหลดภาพได้จากทุกเว็บที่เป็น https"}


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
    split = bool(SUB_JOB.search(read(job.dir / brief)))
    if split and not r.get("ภาพ"):
        return not_found(job, sid, brief, missing, advice)
    if port == DIG_REF and not split:  # ทาง 3: ไม่มีภาพที่ใช้ได้ นักทำรูปสร้างภาพแนวคิดจากบรีฟ
        if len(advice) < 20:
            raise Refuse("ทางภาพแนวคิดต้องบอกสิ่งที่ให้วาดสั้น ๆ ให้นักทำรูป (ช่อง สิ่งที่ให้วาด)")
        if LINK.search(advice):
            raise Refuse("สิ่งที่ให้วาดห้ามมีลิงก์")
        gap = unanswered(read(job.dir / brief), 0, counted(missing))
        if gap:
            raise Refuse(gap + " · ทางภาพแนวคิดใช้ได้เมื่อค้นครบทุกรายการแล้วไม่เจอ ให้ใส่ทุกรายการในภาพที่หาไม่พบ")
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
            bad.append(f"page_url {page[:120]} ต้องเป็นลิงก์ https")
            continue
        if any(i["page_url"] == page for i in images):  # CC 17 ธ.ค.: หน้าซ้ำทำให้ครบจำนวนแต่ 2.3 ทิ้งเป็นภาพซ้ำ
            bad.append(f"page_url {page[:120]} ซ้ำ: หน้าเดียวกันใส่ได้ครั้งเดียว หนึ่งหน้าต่อหนึ่งรายการ (รายการที่สองหาหน้าอื่น ถ้าไม่มีใส่ในภาพที่หาไม่พบ)")
            continue
        caption = str(x.get("caption") or "").strip()
        if len(caption) < 5:
            bad.append(f"ภาพจาก {page[:80]} ต้องมี caption บอกว่าเป็นภาพอะไร เกี่ยวกับข่าวอย่างไร")
            continue
        item = {"page_url": page, "caption": caption}
        # ไฟล์ภาพตรง: 2.3 ใช้ก็ต่อเมื่อไฟล์นั้นอยู่บนหน้า page_url จริง (select_image) พิมพ์ผิดจึงได้แค่โหลดไม่ได้ ไม่ได้ภาพผิด
        # (รอบทดลอง 1 · 30 พ.ย.: ตัดทิ้งเมื่อไม่อยู่ในผลค้น ทำให้ 2.3 เลือกภาพไม่ได้ทั้ง 3 ข่าว) · ไม่ใช่ https = ตัด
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
    if len(images) > DIG_MAX:
        bad.append(f"ภาพได้ไม่เกิน {DIG_MAX} รายการ (ได้ {len(images)}): เก็บภาพแรกของทุกตัวหลักไว้ก่อน แล้วตัดภาพที่ทำหน้าที่ซ้ำกัน")
    if not bad:
        gap = unanswered(read(job.dir / brief), len(images), counted(missing))
        if gap:
            bad.append(gap)
    if bad and not (split and images):  # แตกงาน: มีหน้าที่ใช้ได้อย่างน้อยหนึ่งหน้าก็ไปต่อ
        raise Refuse(" · ".join(bad[:8]))
    if split:  # งานละหนึ่งภาพ: ลองโหลดจริงที่นี่ โหลดไม่ได้ให้ AI หาหน้าอื่น (เดิม 2.3 เพิ่งรู้ตอนท้าย ภาพจึงหายไปเลย)
        got, why = first_that_loads(images)
        if not got:
            item = brief_items(read(job.dir / brief))[0]
            attempt = job.info.get("attempt")
            if not isinstance(attempt, int) or attempt < JOB_TRIES:
                raise Refuse(f"หน้าที่ส่งมาโหลดภาพ «{item}» ไม่ได้: " + " | ".join(why) + " · ให้ค้นหน้าจากเว็บอื่นที่มีภาพเดียวกันนี้ อย่าส่งหน้าเดิม"
                             + (" · รายการนี้ใช้ได้เฉพาะ " + strict_pages(item) if strict_pages(item) else ""))
            return not_found(job, sid, brief, [f"{item}: เจอหน้าแต่โหลดภาพไม่ได้ ({' | '.join(why)})"], advice)
        images, missing = [got], []
    doc = {"story_id": sid, "brief": read(job.dir / brief), "images": images}
    if advice:
        doc["concept_advice"] = advice
    if missing:  # 2.3 lists them under "รายการที่ยังขาด" in คำอธิบายภาพ.md, for 2.4 to draw something else instead
        doc["missing"] = missing
    return {"port": DIG_LIST, "note": f"ข่าว {sid} · {len(images)} ภาพ", "files": [{"name": f"{sid}.json", "json": doc}]}


# 2.6 คำบรรยายรูป
ALT_PORT = "รูปพร้อมคำบรรยาย"


PIC_CODE = re.compile(r"^\*\*รหัสข่าว:\*\*\s*`?([A-Za-z0-9._-]+)", re.M)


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


def translate_before(job: Job) -> dict:
    sheet, s = assignment(job)
    letter = job.find(lambda p: p.endswith("_ใบมอบหมาย.md"))
    if len(letter) != 1:
        raise Stop("งานแปลต้องมีใบมอบหมาย 1 ไฟล์")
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
            got[k] = str(x.get("ข้อความ") or "").strip()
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
        bad += [f"ชิ้น {k}: {p}" for p in number_problems(src, t, allowed)]
        if script == "latin":
            miss = [n for n in names_of(src) if n not in t]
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
    bad += web_problems(wr, script)
    if not bad:
        thai_w = s["หัวเว็บไทย"]
        for k in ("excerpt", "verdict"):
            bad += [f"หัวเว็บ {k}: {p}" for p in number_problems(thai_w[k], wr[k], allowed)]
    if bad:
        raise Refuse(" · ".join(bad[:15]))
    links = s["ลิงก์"]
    text = build_translation(s, {k: put_links(v, links) for k, v in got.items()},
                             {k: (v.strip() if isinstance(v, str) else [x.strip() for x in v]) for k, v in wr.items()})
    return {"port": "บทแปล", "files": [{"name": name, "text": text}],
            "note": f"{len(want)} ชิ้น · ลิงก์ {len(links)}"}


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
        if "รูป" in outs:
            # 3 Dec 2026, one line (owner: every story has a picture): the picture with its captions came from 2.6 with
            # the sheet · it goes on to 3.1 by port รูป, with this story's translations (same trace, no pairing) · none:
            # the story is not translated (no tokens on a story that cannot go to the web)
            pics = [p for p in files if p.parent == sp.parent and (p.suffix.lower() == ".webp" or p.name in (IMAGE_NOTE, ALT_FILE))]
            if not any(p.suffix.lower() == ".webp" for p in pics) or not any(p.name == ALT_FILE for p in pics):
                hold(outs, f"ไม่มีรูป-{sid}", f"# พักงาน: 3.1 แจกใบมอบหมาย · ข่าว {sid}\n\nไม่มีรูปพร้อมคำบรรยาย (.webp กับ "
                     f"{ALT_FILE}) จาก 2.6 มากับใบสั่งแปล · ทุกข่าวต้องมีรูปก่อนแปล ดูที่ 2.7 พักงาน · ทำรูป แล้วกด ↻ ที่นั่น\n")
                continue
            d = outs["รูป"] / sid
            d.mkdir(parents=True, exist_ok=True)
            for p in pics:
                shutil.copyfile(p, d / p.name)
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
        d = outs["บทแปล"]
        d.mkdir(parents=True, exist_ok=True)
        save(d / f"{sid}.TH.md", build_translation(s2, got, web))
        print(f"ข่าว {sid}: ฉบับไทย {len(got)} ชิ้น")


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
        title = re.sub(r"^\[[0-9.]+\]\s*", "", m.group(1)).strip() if m else ""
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
