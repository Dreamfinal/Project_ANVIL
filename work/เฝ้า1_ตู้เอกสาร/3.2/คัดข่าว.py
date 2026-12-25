"""3.2 คัดข่าว ติดเทรนด์ / ไม่ติดเทรนด์ (โรงงาน เฝ้า 1 เฝ้าคู่แข่ง · กลุ่ม "Google Trends")

คุณBig 3 ธ.ค. 2569: ข่าวจาก 1.4 ทำใบข่าว ryt9 และ 2.20 วาล์ว (นักเฝ้า 18 เว็บ) เข้ากล่องนี้ทีละข่าว
· ข่าวตรงกับคำใน Note "คำกรองเทรนด์" (กล่อง 3.1 จด · คุณBig 3 ธ.ค. รอบ 4: Note เดียว ไม่มีคำแปล) → ช่อง "ติดเทรนด์" → ส่งไป เฝ้า 2 ทันที
· ไม่ตรง → ช่อง "ไม่ติดเทรนด์" → ประตูหน่วงเวลา 30 นาที → ส่งไป เฝ้า 2 (ข่าวติดเทรนด์จึงถึงก่อน)
· ไฟล์ข่าวส่งต่อแบบเดิมทุกไบต์ ชื่อเดิม (เฝ้า 2 รับเฉพาะชื่อ ryt9-<เลข>.md) และพก values เดิม (url / title ที่ถังจำใช้)
· ตัดสินด้วย Python (คุณBig เลือก 3 ธ.ค. ไม่ใช้ AI): เทียบหัวข่าว แท็ก และเนื้อข่าว กับรายการ 4 ป้าย
  [ค้น] คำที่คนค้น: คำเดียว ต้องอยู่ในหัวข่าว และไม่ใช่คำทั่วไป (test, market, japan …)
        หลายคำ: ทั้งวลีอยู่ในข่าว หรือคำสำคัญอยู่ในข่าวอย่างน้อย 2 ใน 3 (warren buffett เสียชีวิต ↔ Warren Buffett dies)
  [ข่าว] หัวข่าว Google News หมวดธุรกิจ: หัวข่าวคล้ายกันอย่างน้อยครึ่งหนึ่ง (ภาษาที่ไม่เว้นวรรค เช่น ไทย เทียบทีละ 3 ตัวอักษร)
  [หุ้น] ชื่อบริษัท (ตัด Inc / Corp ฯลฯ) หรือตัวย่อหุ้นแบบ $NVDA (NVDA) NASDAQ: NVDA
  [คริปโต] ชื่อหรือตัวย่อเหรียญ และข่าวต้องพูดเรื่องคริปโต (กัน River / Sui ไปตรงคำทั่วไป)
  [ปฏิทิน] (คุณBig 3 ธ.ค. ทาง ข) ตัวเลขเศรษฐกิจของ Forex Factory ที่ประกาศไปไม่เกิน 12 ชม. หรือจะประกาศใน 24 ชม.:
        หัวข่าวต้องพูดเรื่องเดียวกับตัวเลข (เช่น Non-Farm ↔ จ้างงาน/payrolls) และข่าวต้องเป็นของประเทศนั้น
        (หัวข่าวบอกประเทศ: ต้องเป็นประเทศของตัวเลข · หัวข่าวไม่บอก: หาในแท็ก/เนื้อข่าว) · OPEC (ALL) ไม่ต้องดูประเทศ
  รูปแบบบรรทัดใน Note: "12. คำ (ค้น 3 ประเทศ)" · "(ข่าว)" · "(หุ้น NVDA)" · "(คริปโต BTC)" · "(ปฏิทิน USD 5 ธ.ค. 20:30)"
  (วงเล็บท้ายบรรทัดบอกชนิด ตัวย่อ และเวลาประกาศเวลาไทย · ลำดับในรายการไม่มีผลกับการตัดสิน)
  คุณBig 3 ธ.ค. รอบ 4: เลิกแปลคำ เทียบด้วยคำตามที่ดึงมาเท่านั้น (คำค้นภาษาอื่นจึงไม่ค่อยตรงข่าวไทย/อังกฤษ)
· Note ว่าง อ่านไม่ได้ หรือไม่มีรายการ → ข่าวทุกข่าวไป "ไม่ติดเทรนด์" (ข่าวไม่หาย แค่ช้า 30 นาที)
· ช่อง "พักงาน": ชิ้นงานที่ไม่มีไฟล์ข่าว .md เลย
ทำไม Python ไม่ใช่ AI: ข่าวเข้าทีละข่าวหลายร้อยข่าวต่อรอบ AI ช้าและเสีย token ทุกข่าว"""
import json
import math
import os
import re
import shutil
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

NOTE_NAME = "คำกรองเทรนด์"   # คุณBig 3 ธ.ค. รอบ 4: Note เดียว (คนอ่านด้วย) · 3.1 จด
ITEM = re.compile(r"^\d+\. (.+) \((ค้น|ข่าว)(?: \d+ ประเทศ)?\)$")
SYM_ITEM = re.compile(r"^\d+\. (.+) \((หุ้น|คริปโต) ([A-Z0-9][A-Z0-9.\-]{0,11})\)$")
THAI_MONTH = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
CAL_ITEM = re.compile(r"^\d+\. (.+) \(ปฏิทิน ([A-Z]{3}) (\d{1,2}) (" + "|".join(re.escape(m) for m in THAI_MONTH)
                      + r") (\d{2}):(\d{2})\)$")
TH = timezone(timedelta(hours=7))
CAL_BEFORE, CAL_AHEAD = 12, 24   # ชม.: ตัวเลขที่ประกาศไปไม่เกิน 12 ชม. (ข่าวตามผล) หรือจะประกาศใน 24 ชม. (ข่าวรอ)
# ชื่อตัวเลขของ Forex Factory → คำในข่าว (อังกฤษ + ไทย เพราะข่าวเข้ามาจาก ryt9 ภาษาไทย และ 18 เว็บภาษาอังกฤษ)
# คำในข่าวต้องอยู่ในหัวข่าว · ชื่อที่ไม่เข้ากลุ่มใดไม่ใช้ตัดสิน
CAL_TOPICS = [
    (r"non-farm|employment change|unemployment|jobless|claimant|jolts|job openings|\badp\b|hourly earnings|payroll",
     r"non-?farm|payrolls?|jobs? (?:report|data|growth)|job openings|jolts|unemployment|jobless|hiring|labou?r market|"
     r"การจ้างงาน|จ้างงาน|ว่างงาน|ตลาดแรงงาน|นอนฟาร์ม"),
    (r"\bcpi\b|inflation|\bpce\b|\bhicp\b|consumer price",
     r"\bcpi\b|inflation|consumer prices?|\bpce\b|เงินเฟ้อ|ดัชนีราคาผู้บริโภค"),
    (r"\bppi\b|producer price", r"\bppi\b|producer prices?|ดัชนีราคาผู้ผลิต"),
    (r"\bpmi\b|\bism\b", r"\bpmi\b|\bism\b|purchasing managers|ดัชนีผู้จัดการฝ่ายจัดซื้อ"),
    (r"\bgdp\b", r"\bgdp\b|economic growth|economy (?:grew|shrank|contracted|expanded)|จีดีพี|ผลิตภัณฑ์มวลรวม|"
                 r"เศรษฐกิจขยายตัว|เศรษฐกิจหดตัว"),
    (r"rate statement|rate decision|funds rate|cash rate|bank rate|policy rate|refinancing rate|deposit rate|"
     r"monetary policy|\bfomc\b|\bmpc\b|press conference|minutes|speaks|testifies",
     r"rate (?:decision|cut|hike)s?|interest rates?|monetary policy|\bfomc\b|central bank|"
     r"ดอกเบี้ย|นโยบายการเงิน|ธนาคารกลาง"),
    (r"retail sales", r"retail sales|consumer spending|ยอดค้าปลีก"),
    (r"trade balance|current account", r"trade (?:balance|deficit|surplus)|current account|ดุลการค้า|ดุลบัญชีเดินสะพัด"),
    (r"consumer confidence|consumer sentiment|\bzew\b|\bifo\b|business confidence",
     r"consumer (?:confidence|sentiment)|business confidence|\bzew\b|\bifo\b|ความเชื่อมั่น"),
    (r"crude oil inventories|natural gas storage", r"(?:crude|oil|gas) (?:inventor(?:y|ies)|stocks|stockpiles?|storage)|"
                                                  r"สต็อกน้ำมัน|น้ำมันดิบคงคลัง"),
    (r"\bopec\b", r"\bopec\+?|โอเปก"),
    (r"industrial production|factory orders|durable goods|manufacturing production",
     r"industrial (?:production|output)|factory (?:orders|output)|durable goods|ผลผลิตภาคอุตสาหกรรม|ดัชนีผลผลิตอุตสาหกรรม"),
    (r"housing|building permits|home sales|building approvals|\bhpi\b",
     r"housing (?:starts|market)|home sales|building permits|ราคาบ้าน|ที่อยู่อาศัย"),
]
# ประเทศของสกุลเงิน (US / UK ต้องเป็นตัวใหญ่ กัน "tell us")
CAL_COUNTRY = {
    # CC A1: "america" ตรง Bank of America / Latin America → นับเฉพาะ American(s) ที่ไม่ใช่ Latin/South/Central/North
    "USD": r"(?-i:\bU\.?S\.?(?![\w]))|united states|(?<!latin )(?<!south )(?<!central )(?<!north )\bamericans?\b|"
           r"\bfed\b|federal reserve|\bfomc\b|powell|wall street|สหรัฐ|อเมริกา|เฟด",
    "EUR": r"euro ?zone|euro area|\becb\b|lagarde|german|france|french|ital(?:y|ian)|spain|spanish|"
           r"ยูโรโซน|ยุโรป|อีซีบี|เยอรมนี|ฝรั่งเศส|อิตาลี|สเปน",
    "GBP": r"(?-i:\bUK\b)|britain|british|england|\bboe\b|sterling|อังกฤษ|สหราชอาณาจักร|ปอนด์",
    "JPY": r"japan|\bboj\b|\byen\b|ญี่ปุ่น|เยน|บีโอเจ",
    "CNY": r"china|chinese|\bpboc\b|yuan|จีน|หยวน",
    "AUD": r"australia|aussie|\brba\b|ออสเตรเลีย",
    "CAD": r"canada|canadian|loonie|แคนาดา",
    "CHF": r"swiss|switzerland|\bsnb\b|สวิส|สวิตเซอร์แลนด์",
    "NZD": r"new zealand|\bkiwi\b|\brbnz\b|นิวซีแลนด์",
    # ไม่มีตัวเลขใน Forex Factory แต่ใช้บอกว่าหัวข่าวเป็นของประเทศอื่น ("เงินเฟ้อไทย" ไม่ใช่ CPI สหรัฐ แม้เนื้อข่าวพูดถึงสหรัฐ)
    # CC A1: ข่าว ryt9 มักขึ้นหัวด้วยหน่วยงานไทย ไม่ใช่คำว่า "ไทย" (ไม่ใส่ "คลัง" เปล่า ๆ เพราะอยู่ใน "น้ำมันคงคลัง")
    "THB": r"thailand|\bthai\b|ไทย|แบงก์ชาติ|ธปท|กนง|พาณิชย์|สนค|สศช|สภาพัฒน์|กระทรวงการคลัง|รมว\.?คลัง|ก\.คลัง|"
           r"ก\.?ล\.?ต|ตลท|ตลาดหลักทรัพย์แห่งประเทศไทย|เงินบาท|ค่าบาท",
    # CC A1: ประเทศอื่นที่ไม่มีตัวเลขใน Forex Factory (หัวข่าว Brazil inflation ไม่ใช่ CPI สหรัฐ)
    "OTHER": r"brazil|\bindian?\b|indonesia|mexic|korea|turkey|türkiye|russia|south africa|nigeria|kenya|malaysia|"
             r"singapore|philippine|argentin|colombia|saudi|egypt|pakistan|bangladesh|\buae\b|emirates|vietnam|"
             r"บราซิล|อินเดีย|อินโดนีเซีย|เม็กซิโก|เกาหลี|ตุรกี|รัสเซีย|แอฟริกาใต้|ไนจีเรีย|เคนยา|มาเลเซีย|สิงคโปร์|"
             r"ฟิลิปปินส์|อาร์เจนตินา|โคลอมเบีย|ซาอุ|อียิปต์|ปากีสถาน|บังกลาเทศ|ยูเออี|เวียดนาม",
}
# CC A3: ตัวเลขที่เป็นของสหรัฐแน่นอน หัวข่าวไม่ต้องบอกประเทศ
US_ONLY = re.compile(r"non-?farm|payrolls?|\bjolts\b|\bism\b|\bfomc\b|นอนฟาร์ม", re.I)
# CC A2: นามสกุลผู้พูดซ้ำคำทั่วไป (Cook, Lane, Mann…) ต้องมีคำธนาคารกลาง/ดอกเบี้ยในหัวข่าวด้วย
CB_CONTEXT = re.compile(r"\bfed\b|\becb\b|\bboe\b|\bboj\b|\brba\b|\bsnb\b|\bboc\b|\brbnz\b|\bpboc\b|central bank|"
                        r"\brates?\b|policy|inflation|ดอกเบี้ย|ธนาคารกลาง|เฟด|นโยบาย|เงินเฟ้อ", re.I)
CAL_COUNTRY_RX = {k: re.compile(v, re.I) for k, v in CAL_COUNTRY.items()}
CAL_TOPICS_RX = [(re.compile(a, re.I), re.compile(b, re.I)) for a, b in CAL_TOPICS]
LATIN = re.compile(r"^[a-z0-9&.'\-\s\u00c0-\u024f]+$")
WORD = re.compile(r"[a-z0-9\u00c0-\u024f]+(?:['.&\-][a-z0-9\u00c0-\u024f]+)*")
# คำทั่วไปภาษาอังกฤษ/ละติน: ไม่นับเป็นคำสำคัญ และคำค้นคำเดียวที่เป็นคำเหล่านี้ไม่ใช้ตัดสิน
# (ลองจริง 3 ธ.ค.: Google ใส่ test, market, wind, truck, bell, cloud, robot, japan, mundo ในหมวดการเงิน)
COMMON = set("""
a an the of to in on for at by with from and or but not no yes is are was were be been has have had do does did
will would can could should may might must new news today now live latest update updates video photos says said
how what why when where who which this that these those it its he she they we you i his her their our your
after before over under up down out off into than then more most less very just also only about as all any
vs v x f test market markets stock stocks price prices rate rates bank banks money business economy world japan china
india usa us uk europe africa asia america wind truck farmer bell cloud robot mundo brasileira decreto crédito
justice airline electricity tunnel cherry nio mu f1 game games day week month year time first last best top big
el la los las de del en y que un una por con para es o al lo se su sus da do das dos em um uma o e na no ao
le les des du et à au pour sur par est sont il elle ils dans ce cette qui
south north east west new old good bad high low man woman people city state government president minister police
""".split())
UPPER_STOP = set("CEO CFO USA GDP IPO ETF FED ECB IMF CPI EU UK US AI NOW ALL ARE THE AND FOR NEW NYSE SEC FDA OPEC "
                 "LIVE UPDATE BREAKING NEWS USD EUR JPY CNY THB".split())
CO_SUFFIX = re.compile(r"(?:,?\s+(?:inc|incorporated|corp|corporation|co|company|ltd|limited|plc|llc|lp|sa|ag|nv|se|"
                       r"holdings?|group|class [a-c]|common stock|ordinary shares|the|& co|adr|ads|fund))+\.?$")
COIN_SUFFIX = re.compile(r"\s+(?:protocol|network|coin|token|finance|chain|labs?)$")
# CC O2 3 Dec: headline words every market story shares ("Yen gains against dollar" ↔ "Naira gains against dollar")
HEADLINE_COMMON = set("""
gain gains gained falls fall fell rise rises rose against dollar dollars shares share stocks investors investor amid
record higher lower percent cent edges edge slips slip jumps jump surges surge drops drop climbs climb rally rallies
trading trade early session weekly ahead data report reports amid over sees seen hits hit near says amid
""".split())
# CC O1 3 Dec: short broad words in non-Latin scripts ("ทอง" ↔ ทองหล่อ, "หุ้น" ↔ every stock story)
BROAD = set("""
หุ้น ทอง ทองคำ น้ำมัน เงิน บาท ดอลลาร์ ราคา ตลาด ตลาดหุ้น ค่าเงิน 주식 금 금리 환율 유가 증시 코스피
акции золото нефть рубль доллар курс биржа altın borsa dolar सोना शेयर बाजार الذهب الدولار البورصة النفط
""".split())
# CC S3 3 Dec: everyday words in other scripts are never key words ("اليوم" = today matched a football story)
OTHER_COMMON = set("""
اليوم سعر أسعار في من على عن إلى مع هل ما
วันนี้ ล่าสุด ราคา ของ และ ที่
сегодня цена цены на в и
आज का की के में
আজ এর ও
""".split())
THAI = re.compile(r"[฀-๿]")
# CC R1 3 Dec: a one-word company name (Target, Visa, Shell) counts only next to a stock word in the headline
STOCK_CONTEXT = re.compile(r"(?<![\w])(?:shares?|share price|stocks?|earnings|results|revenue|sales|profits?|loss|"
                           r"quarter(?:ly)?|q[1-4]|guidance|forecasts?|outlook|investors?|analysts?|ceo|ipo|dividends?|"
                           r"buybacks?|deal|merger|acquir\w*|takeover|layoffs?|market cap|valuation|upgrades?|"
                           r"downgrades?|beats?|miss(?:es)?|listing|nasdaq|nyse)(?![\w])|หุ้น|주가|주식|акци|hisse",
                           re.I)
CJK = re.compile(r"[ᄀ-ᇿ぀-ヿ㐀-鿿가-힯]")
CRYPTO_WORDS = re.compile(r"crypto|bitcoin|blockchain|stablecoin|altcoin|memecoin|defi|\btoken|\bcoin\b|\bcoins\b|"
                          r"คริปโต|บิตคอยน์|เหรียญ|โทเคน|코인|가상자산|암호화폐|крипто|биткоин|kripto|cripto|"
                          r"عملة رقمية|العملات المشفرة|بيتكوين", re.I)


class BoxError(Exception):
    pass


def norm(s):
    s = unicodedata.normalize("NFKC", str(s or "")).casefold()
    return " ".join(s.replace("’", "'").replace("‘", "'").split())


# found 3 Dec while fixing CC G1: norm() turns Thai "ำ" into "ํ" + "า" (NFKC), so raw words like ทองคำ / น้ำมัน in these
# lists never matched a normalized token · keep every list in the same form as the text it is compared with
BROAD = {norm(x) for x in BROAD}
DAILY = re.compile("|".join(re.escape(norm(w)) for w in ("ประจำวันที่", "วันนี้", "ล่าสุด")))  # CC H2: same NFKC form as s
OTHER_COMMON = {norm(x) for x in OTHER_COMMON}


def latin(s):
    return bool(LATIN.match(s))


def has(text, phrase):
    """phrase in text: Latin = whole words · other scripts (Thai, Korean, Arabic …) = anywhere, spaces ignored"""
    if not phrase:
        return False
    if latin(phrase):
        return re.search(r"(?<![\w])" + re.escape(phrase) + r"(?![\w])", text) is not None
    return phrase.replace(" ", "") in text.replace(" ", "")


def strong(tok):
    if tok.isdigit():
        return len(tok) >= 5           # เลขหุ้นเกาหลี 009150 ได้ · ปี 2026 ไม่ได้
    if tok in BROAD or tok in OTHER_COMMON:   # CC O1 / S3 (BROAD first so altın, borsa, dolar count too)
        return False
    if latin(tok):
        return len(tok) >= 4 and tok not in COMMON
    if CJK.search(tok):
        return len(tok) >= 2                  # Korean/Chinese/Japanese: 2 letters carry a word (테슬라)
    if THAI.search(tok):
        return len(tok) >= 3                  # CC S1: ปตท ธปท กลต ทอท · broad Thai words are in BROAD
    return len(tok) >= 4                      # Arabic, Russian, Hindi …


def content_tokens(term):
    out = []
    for t in term.split():
        if t.isdigit() and len(t) < 5:
            continue
        if latin(t) and (len(t) < 3 or t in COMMON):
            continue
        if not latin(t) and len(t) < 2:
            continue
        out.append(t)
    return out


def match_search(term, title, full):
    """[ค้น] one search term · title / full = normalized text"""
    toks = content_tokens(term)
    if not toks:
        return False
    if len(term.split()) == 1:                    # คำเดียว: ต้องอยู่ในหัวข่าว และเป็นคำสำคัญ
        return strong(toks[0]) and has(title, toks[0])
    if len(toks) == 1:                            # หลายคำแต่เหลือคำสำคัญคำเดียว (business school): ต้องมาทั้งวลี
        return strong(toks[0]) and has(full, term)
    if has(title, term) and len(term.replace(" ", "")) >= 6:   # CC S2: whole phrase in headline (سعر الذهب)
        return True
    if has(full, term) and any(strong(t) for t in toks):
        return True
    found = [t for t in toks if has(full, t)]
    need = len(toks) if len(toks) <= 2 else math.ceil(len(toks) * 2 / 3)
    return len(found) >= max(need, 1) and any(strong(t) for t in found)


def latin_text(s):
    """a sentence written mostly in Latin letters (punctuation and numbers do not count)"""
    letters = [c for c in s if c.isalpha()]
    return bool(letters) and sum(c.isascii() or "À" <= c <= "ɏ" for c in letters) / len(letters) >= 0.8


def grams(s):
    """compare set: Latin = words (≥3 letters, not common) · other scripts = every 3 letters"""
    if latin_text(s):
        return {w for w in WORD.findall(s) if len(w) >= 3 and w not in COMMON and w not in HEADLINE_COMMON}, 3
    s = DAILY.sub("", s)   # คำหัวข่าวประจำวัน: ลองจริง 3 ธ.ค. "ปฏิทินหุ้น ประจำวันที่ 3 ธ.ค." ไปตรงข่าวค่าเงิน
    s = re.sub(r"[\W\d_]+", "", s)
    return {s[i:i + 3] for i in range(len(s) - 2)}, 12


def match_headline(headline, title):
    """[ข่าว] same story: at least half of the shorter title is shared"""
    a, need_a = grams(headline)
    b, _ = grams(title)
    if not a or not b or latin_text(headline) != latin_text(title):
        return False
    shared = len(a & b)
    return shared >= need_a and shared / min(len(a), len(b)) >= 0.5


def symbol_hit(sym, raw):
    """ticker written as a ticker: $NVDA (NVDA) NASDAQ: NVDA · bare NVDA in a title that is not all capitals"""
    s = re.escape(sym)
    if re.search(rf"\${s}\b|\({s}\)|\b(?:NYSE|NASDAQ|Nasdaq|AMEX|NYSEARCA|OTC)\s*:\s*{s}\b", raw):
        return True
    letters = [c for c in raw if c.isalpha()]
    caps = sum(c.isupper() for c in letters) / len(letters) if letters else 1
    return (len(sym) >= 3 and sym not in UPPER_STOP and caps < 0.6
            and re.search(rf"(?<![A-Za-z0-9$]){s}(?![A-Za-z0-9])", raw) is not None)


def core_name(name, suffix):
    n = norm(name).strip(" .,")
    for _ in range(3):
        n = suffix.sub("", n).strip(" .,")
    n = re.sub(r"^the\s+", "", n)
    return n


def proper_in_title(core, raw_title):
    """one-word company name: must be in the headline, written as a name (capital first letter, not visa-free)
    CC M1 3 Dec: Target / Strategy / Block / Shell / Visa matched plain words in the news body"""
    raw = raw_title.replace("’", "'")
    if not latin(core):
        return has(norm(raw), core)
    for m in re.finditer(rf"(?<![\w]){re.escape(core)}(?![\w-])", raw, re.I):
        if m.group(0)[0].isupper():
            return True
    return False


def match_stock(name, sym, raw_title, full):
    core = core_name(name, CO_SUFFIX)
    if core and core != norm(sym) and core not in COMMON:
        if " " in core and has(full, core):                       # many words (bank of america): anywhere
            return True
        if (" " not in core and len(core) >= 4 and proper_in_title(core, raw_title)
                and STOCK_CONTEXT.search(raw_title)):                # CC R1: Target inflation ≠ Target shares
            return True
    return symbol_hit(sym, raw_title)


def match_coin(name, sym, raw_title, full):
    if not CRYPTO_WORDS.search(full):
        return False
    core = core_name(name, COIN_SUFFIX)
    if core and len(core) >= 4 and core not in COMMON:
        if " " in core and has(full, core):
            return True
        if " " not in core and has(norm(raw_title), core) and CRYPTO_WORDS.search(raw_title):   # one word (river): headline + crypto word in headline
            return True
    return symbol_hit(sym, raw_title)


def countries_in(raw):
    return {cur for cur, rx in CAL_COUNTRY_RX.items() if rx.search(raw)}


def match_event(cur, name, when, raw_title, raw_full, now):
    """[ปฏิทิน] news about an economic number of that country, released in the last 12 h or due in 24 h"""
    if not now - timedelta(hours=CAL_BEFORE) <= when <= now + timedelta(hours=CAL_AHEAD):
        return False
    news_rx = [b for a, b in CAL_TOPICS_RX if a.search(name)]
    speaker = re.search(r"([A-Z][a-z]+)\s+(?:Speaks|Testifies)\b", name)   # BOJ Gov Ueda Speaks → Ueda
    if not news_rx and not speaker:
        return False
    if (speaker and re.search(rf"(?<![\w]){speaker.group(1)}(?![\w])", raw_title)
            and (CB_CONTEXT.search(raw_title) or cur in countries_in(raw_title))):
        return True                                     # the speaker's name (+ central-bank word) tells the country
    if not any(rx.search(raw_title) for rx in news_rx):
        return False
    if cur not in CAL_COUNTRY_RX:                       # ALL (OPEC): any country
        return True
    named = countries_in(raw_title)
    if cur == "USD" and US_ONLY.search(raw_title):     # CC A3
        named.add("USD")
    return cur in named if named else cur in countries_in(raw_full)


def cal_time(day, month, hh, mm, now):
    """Thai day/month/time without a year → UTC · the year that puts it closest to now (Dec → Jan works)"""
    best = None
    for y in (now.year - 1, now.year, now.year + 1):
        try:
            t = datetime(y, month, day, hh, mm, tzinfo=TH).astimezone(timezone.utc)
        except ValueError:
            continue
        if best is None or abs(t - now) < abs(best - now):
            best = t
    return best


def read_trends(text, now=None):
    """[(tag, where, term, extra)] from Note "คำกรองเทรนด์" · where = "" for [ค้น]/[ข่าว] (not used to judge)
    [หุ้น]/[คริปโต]: extra = symbol · [ปฏิทิน]: where = currency, extra = release time UTC"""
    now = now or datetime.now(timezone.utc)
    out = []
    for line in (text or "").splitlines():
        line = line.strip()
        m = ITEM.match(line)
        if m:
            out.append((m.group(2), "", m.group(1).strip(), ""))
            continue
        m = SYM_ITEM.match(line)
        if m:
            out.append((m.group(2), "", m.group(1).strip(), m.group(3)))
            continue
        c = CAL_ITEM.match(line)
        if c:
            try:
                when = cal_time(int(c.group(3)), THAI_MONTH.index(c.group(4)) + 1, int(c.group(5)), int(c.group(6)), now)
            except (ValueError, OverflowError):
                when = None
            if when is not None:
                out.append(("ปฏิทิน", c.group(2), c.group(1).strip(), when))
    return out


def news_parts(md):
    """(raw title, normalized title, normalized everything to search)"""
    title = ""
    m = re.search(r"^- หัวข้อข่าว:\s*(.+)$", md, re.M)
    if m:
        title = m.group(1).strip()
    else:
        h = re.search(r"^# (.+)$", md, re.M)
        title = h.group(1).split(" — ", 1)[-1].strip() if h else ""
    tags = " ".join(re.findall(r"^- แท็ก:\s*(.+)$", md, re.M))
    body = md.split("## เนื้อข่าว", 1)[1][:4000] if "## เนื้อข่าว" in md else ""
    return title, norm(title), norm(" ".join((title, tags, body))), " ".join((title, tags, body))


def judge(md, trends, now=None):
    """reasons this news is trending ([] = not trending) · at most 3 reasons"""
    raw, title, full, raw_full = news_parts(md)
    if not title and not full:
        return []
    now = now or datetime.now(timezone.utc)
    why = []
    for tag, where, term, extra in trends:
        if tag == "ปฏิทิน":
            if title and match_event(where, term, extra, raw, raw_full, now):
                why.append(f"[ปฏิทิน] {where} {term} ({extra.astimezone(TH):%Y-%m-%d %H:%M})")
                if len(why) == 3:
                    break
            continue
        if tag in ("ค้น", "ข่าว"):
            if match_search(norm(term), title, full) if tag == "ค้น" else bool(title) and match_headline(norm(term), title):
                why.append(f"[{tag}] {term}")
                if len(why) == 3:
                    break
            continue
        if tag == "หุ้น":
            hit = match_stock(term, extra, raw, full)
        else:
            hit = match_coin(term, extra, raw, full)
        if hit:
            why.append(f"[{tag}] {term} ({extra})")
            if len(why) == 3:
                break
    return why


def read_note(root):
    """(text, path) of Note "คำกรองเทรนด์" · not attached = BoxError · empty / unreadable = "" (all news not trending)"""
    try:
        notes = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))["notes"]
        meta = notes[NOTE_NAME]
        path = root / meta["file"]
    except (OSError, ValueError, KeyError, TypeError):
        raise BoxError(f"กล่องนี้ต้องแปะ Note ชื่อ \"{NOTE_NAME}\" (ให้โปรแกรมอ่าน)")
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace") if path.exists() else ""
    except OSError:
        text = ""
    return text, path


def values_for(src_dir, md_files):
    """values of the one news item from _data-N.json (url / title for the dedupe buckets) · None = leave as is"""
    if len(md_files) != 1:
        return None
    for f in sorted(src_dir.glob("_data*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and isinstance(d.get("values"), dict) and d["values"]:
            return d["values"]
    return None


def run(root, inp, out):
    text, _ = read_note(root)
    trends = read_trends(text)
    print(f"อ่าน Note \"{NOTE_NAME}\": {len(trends)} คำ")
    src = inp / "ข่าว"
    files = sorted(p for p in src.rglob("*") if p.is_file()) if src.exists() else []
    mds = [p for p in files if p.suffix.lower() == ".md" and not p.name.startswith("_")]
    if not mds:
        park = out / "พักงาน"
        park.mkdir(parents=True, exist_ok=True)
        names = ", ".join(p.name for p in files) or "ไม่มีไฟล์"
        (park / "คัดข่าว-ไม่มีไฟล์ข่าว.md").write_text(
            f"# พักงาน — 3.2 คัดข่าว\n\n- เหตุผล: ชิ้นงานไม่มีไฟล์ข่าว .md\n- ไฟล์ที่ได้: {names}\n", encoding="utf-8")
        return [], len(trends)
    vals = values_for(src, mds)
    done = []
    for md in mds:
        text = md.read_text(encoding="utf-8-sig", errors="replace")
        try:
            why = judge(text, trends) if trends else []
        except Exception as e:                                   # CC O3: never lose news → not trending
            print(f"⚠ ตัดสิน {md.name} ไม่ได้ ({type(e).__name__}) → ไม่ติดเทรนด์")
            why = []
        port = out / ("ติดเทรนด์" if why else "ไม่ติดเทรนด์")
        port.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(md, port / md.name)                      # same bytes, same name
        side = md.with_name(md.name + ".values.json")
        if side.exists():
            shutil.copyfile(side, port / side.name)
        elif vals is not None:
            (port / side.name).write_text(json.dumps(vals, ensure_ascii=False), encoding="utf-8")
        done.append((md.name, why))
    return done, len(trends)


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    root = Path.cwd()
    try:
        got = run(root, Path(os.environ.get("ANVIL_IN", "in")), Path(os.environ.get("ANVIL_OUT", "out")))
    except BoxError as e:
        print(e, file=sys.stderr)
        return 1
    done, n = got
    if not done:
        print("ไม่มีไฟล์ข่าว: ลงพักงาน")
        return 0
    if not n:
        print(f"⚠ Note \"{NOTE_NAME}\" ไม่มีรายการเทรนด์: ส่งทุกข่าวไปไม่ติดเทรนด์")
    for name, why in done:
        print(f"{name}: " + ("ติดเทรนด์ ← " + "; ".join(why) if why else "ไม่ติดเทรนด์"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
