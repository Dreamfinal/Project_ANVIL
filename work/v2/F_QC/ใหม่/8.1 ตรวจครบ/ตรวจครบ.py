"""กล่อง 8.1 ตรวจครบ (เฝ้า 4 · กรุ๊ป 8 · QC): ไม่ใช้ AI ไม่ใช้ token

ตรวจข่าวที่เขียนเสร็จแล้วหนึ่งชิ้นว่า "ของมาครบไหม" โดยดู 🧭 เส้นทางของชิ้น (กล่องต้องมี "piece-path" ในเครื่องที่กล่องต้องการ
แบบกล่อง 5.2 ทำรีพอท · ANVIL เฟส 7 ข้อ 222) แล้วเขียน _QCครบ-<id>-<สาย>.json ให้กรรมการ 8.2 และหน้าผลตรวจ 8.3

ทำอะไรบ้าง
1. หาไฟล์ของทุกขั้นบนเส้นทาง: ใบข่าวต้นทาง · ใบงาน · ผลเจาะ · ผลตรวจตัวเลข · ผลคัดหลักฐาน · แผนข่าว (ทีม) · ของ v2 (ใบแก่นข่าว
   รวมผลกิ่ง ราคา ไฟล์รหัสข้อเท็จจริง) · บทความ แล้วบอกขั้นที่ขาด
2. แพ็กแบบ v2 (มีรหัสข้อเท็จจริง T B P R ตามสัญญาไฟล์ข้อ 2): ตามทีละรหัสว่าไปถึงบทความไหม (เทียบตัวเลขและชื่อในข้อความ)
   แพ็กแบบทีม (ไม่มีรหัส): เทียบตัวเลขและชื่อเฉพาะที่นักเจาะหามาได้ใหม่ (มีในผลเจาะ ไม่มีในข่าวต้นทาง) ว่าไปหายที่ขั้นไหน
3. ตัวเลขจากข่าวต้นทางอยู่ในบทความกี่ตัว · ชื่อสำนักข่าวหลุดเข้าบทความไหม (รายชื่อคงที่อยู่บนสุดของไฟล์นี้ + ชื่อที่ห้ามเอ่ย
   ของข่าวนี้) · จำนวนคำโดยประมาณ
4. บทความมาจากสายไหน (กล่องสุดท้ายบนเส้นทาง เทียบกับ qc_lanes.py ที่ทำจากผัง) · token ที่ใช้ตามสถานีบนเส้นทาง

ส่งต่อ: ไฟล์ที่ได้รับทุกไฟล์ตรงทุกไบต์ + ไฟล์ของขั้นก่อนหน้าที่อยู่บนเส้นทางแต่ไม่ได้ติดมากับชิ้น (โฟลเดอร์ ทางเดิน/ ตรงทุกไบต์
ตามที่อยู่ในคลัง) + _QCครบ · ไม่มีบทความในชิ้น = พักงาน พร้อมเหตุผล

ข่าวมาจากเว็บไหนก็ได้ (สัญญาไฟล์ กติกากลางข้อ 1 · 4 ธ.ค. 2569) จึงไม่มีชื่อเว็บหรือรูปชื่อไฟล์ของเว็บใดในไฟล์นี้
(ยกเว้นรายชื่อสำนักข่าวที่ห้ามเอ่ย) · รหัสข่าว = 10 ตัวอักษร 0-9a-f:
- ชิ้นที่มี _คัดข่าว-<รหัส>.json บนเส้นทาง (สาย v2) อ่านรหัส ลิงก์ และชื่อที่ห้ามเอ่ยจากไฟล์นั้น
- ชิ้นที่ไม่มี (สายทีม ใบข่าวยังชื่อตามเว็บ) หาใบข่าวจากเนื้อไฟล์ (บรรทัด "- ลิงก์ต้นทาง:" + หัวข้อ "## เนื้อข่าว")
  แล้วคิดรหัสจากลิงก์ด้วยสูตรเดียวกับ 4.1 เฝ้า 1 (ข้อยกเว้นของ QC ในสัญญาไฟล์) ข่าวเดียวกันทุกสายจึงได้รหัสเดียวกัน
- ไฟล์ของขั้นต่าง ๆ ในแพ็กยังตั้งชื่อตาม "รหัสไฟล์" ของสายนั้น (ชื่อบทความ <รหัสไฟล์>.md) ซึ่งสาย v2 = รหัสข่าว
  สายทีม = เลขที่ทีมตั้งเอง

ข้อจำกัดที่ต้องรู้: การเทียบเป็นแบบหาตัวเลขและชื่อที่ตรงกันเท่านั้น นักเขียนที่เขียนตัวเลขต่างรูป (1,200 ล้าน กับ 1.2 พันล้าน)
หรือแปลชื่อเป็นไทย จะนับว่าไม่ถึง · ข้อเท็จจริงที่ไม่มีตัวเลขหรือชื่อเลย โปรแกรมตัดสินไม่ได้ ให้กรรมการ 8.2 ดู
"""

import hashlib
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import NamedTuple

# ----------------------------------------------------------------------------------------------- ชื่อสำนักข่าว
# ห้ามเอ่ยชื่อสำนักข่าวในบทความ (สัญญาไฟล์ข้อ 1.6) · (ชื่อที่แสดง, รูปที่หา) · แรง = เจอแล้วนับว่าหลุดแน่ ·
# อ่อน = คำนี้อาจเป็นอย่างอื่นได้ (ชื่อบริษัท คำทั่วไป) ให้คนดูเอง
# 18 เว็บคู่แข่งของเฝ้า 1 (กล่อง 2.1–2.18) + เว็บข่าวที่ทีมดึงข่าวมาวันนี้ + สำนักข่าวที่แพ็กพามาบ่อย + สำนักข่าวไทยที่รู้จักกันทั่วไป
# รายการนี้คงที่ · ชื่อเว็บและผู้ส่งของข่าวแต่ละข่าว (เว็บไหนก็ได้) เพิ่มทีหลังตอนตรวจ จาก _คัดข่าว หรือใบข่าว (ชื่อที่ห้ามเอ่ย)
OUTLETS_STRONG = [
    # เว็บคู่แข่ง 18 เว็บของเฝ้า 1
    ("AP", r"Associated\s+Press|AP\s+News|apnews"),
    ("BBC", r"BBC|บีบีซี"),
    ("Bloomberg", r"Bloomberg|บลูมเบิร์ก"),
    ("CNA", r"Channel\s*News\s*Asia|CNA\s+(?:News|รายงาน)|ซีเอ็นเอ"),
    ("CNBC", r"CNBC|ซีเอ็นบีซี"),
    ("CoinDesk", r"CoinDesk|คอยน์เดสก์"),
    ("Daily Upside", r"Daily\s+Upside"),
    ("Doomberg", r"Doomberg"),
    ("FTM", r"Follow\s+the\s+Money|ftm\.eu"),
    ("Financial Times", r"Financial\s+Times|ไฟแนนเชียล\s*ไทม์ส"),
    ("Guardian", r"Guardian|การ์เดียน"),
    ("Investing.com", r"Investing\.com|อินเวสติ้ง\s*ดอท\s*คอม"),
    ("Kitco", r"Kitco|คิทโค"),
    ("MarketScreener", r"MarketScreener|Market\s+Screener"),
    ("Nikkei Asia", r"Nikkei|นิกเคอิ|นิเคอิ"),
    ("Straits Times", r"Straits\s+Times|สเตรตส์\s*ไทมส์"),
    ("WSJ", r"Wall\s+Street\s+Journal|WSJ|วอลล์\s*สตรีท\s*เจอร์นัล"),
    ("Yahoo Finance", r"Yahoo(?:\s+Finance)?|ยาฮู"),
    # เว็บข่าวที่ทีมดึงข่าวมาวันนี้ (ห้ามเอ่ยเหมือนสำนักข่าวอื่น)
    ("ryt9", r"ryt\s*9(?:\.com)?|อาร์วายที\s*(?:9|ไนน์)"),
    ("อินโฟเควสท์", r"InfoQuest|อินโฟเควส(?:ท์|ท)?"),
    # สำนักข่าวต่างประเทศที่แพ็กพามาบ่อย
    ("Reuters", r"Reuters|รอยเตอร์(?:ส)?"),
    ("CNN", r"CNN|ซีเอ็นเอ็น"),
    ("AFP", r"AFP|เอเอฟพี"),
    ("Kyodo", r"Kyodo|เกียวโด"),
    ("Xinhua", r"Xinhua|ซินหัว"),
    ("Yonhap", r"Yonhap|ยอนฮัป"),
    ("Seoul Economic Daily", r"Seoul\s+Economic\s+Daily"),
    ("NHK", r"NHK|เอ็นเอชเค"),
    ("Dow Jones", r"Dow\s+Jones\s+Newswires|Barron'?s|MarketWatch"),
    ("Newsquawk", r"Newsquawk"),
    ("Forbes", r"Forbes|ฟอร์บส์"),
    ("Business Insider", r"Business\s+Insider"),
    ("Fortune", r"Fortune\s+(?:magazine|รายงาน)|นิตยสารฟอร์จูน"),
    ("South China Morning Post", r"South\s+China\s+Morning\s+Post|SCMP"),
    ("Caixin", r"Caixin|ไฉซิน"),
    ("The Economist", r"The\s+Economist|ดิ\s*อีโคโนมิสต์"),
    ("Al Jazeera", r"Al\s+Jazeera|อัลจาซีรา"),
    ("Fox Business", r"Fox\s+(?:Business|News)"),
    ("New York Times", r"New\s+York\s+Times|นิวยอร์ก\s*ไทมส์"),
    ("Washington Post", r"Washington\s+Post|วอชิงตัน\s*โพสต์"),
    # สำนักข่าวไทย
    ("ประชาชาติธุรกิจ", r"ประชาชาติธุรกิจ|prachachat"),
    ("กรุงเทพธุรกิจ", r"กรุงเทพธุรกิจ|bangkokbiznews"),
    ("ฐานเศรษฐกิจ (เว็บ)", r"thansettakij"),
    ("ข่าวหุ้นธุรกิจ", r"ข่าวหุ้นธุรกิจ|kaohoon"),
    ("ทันหุ้น", r"ทันหุ้น|thunhoon"),
    ("มติชน", r"มติชน|matichon"),
    ("ไทยรัฐ", r"ไทยรัฐ|thairath"),
    ("เดลินิวส์", r"เดลินิวส์|dailynews\.co\.th"),
    ("ข่าวสด", r"ข่าวสดออนไลน์|khaosod"),
    ("โพสต์ทูเดย์", r"โพสต์ทูเดย์|posttoday"),
    ("ผู้จัดการออนไลน์", r"ผู้จัดการออนไลน์|MGR\s*Online|mgronline"),
    ("Bangkok Post", r"Bangkok\s*Post|บางกอกโพสต์"),
    ("The Nation", r"The\s+Nation\s+Thailand|nationthailand|เนชั่นทีวี|เครือเนชั่น"),
    ("Thai PBS", r"Thai\s*PBS|ไทยพีบีเอส"),
    ("สำนักข่าวไทย อสมท", r"สำนักข่าวไทย|อสมท"),
    ("Spring News", r"Spring\s*News|สปริงนิวส์"),
    ("Brand Inside", r"Brand\s*Inside|แบรนด์อินไซด์"),
    ("efinanceThai", r"efinance\s*thai|อีไฟแนนซ์ไทย"),
    ("Workpoint", r"Workpoint\s*(?:Today|News)|เวิร์คพอยท์"),
    ("PPTV", r"PPTV"),
    ("Sanook", r"sanook|สนุกดอทคอม"),
]
OUTLETS_WEAK = [  # อาจเป็นคำอื่น: ให้คนดูเอง ไม่นับเป็นหลุดแน่
    ("AP (อาจเป็นชื่อบริษัท AP)", r"(?<![A-Za-z])AP(?![A-Za-z])|เอพี"),
    ("FT", r"(?<![A-Za-z])FT(?![A-Za-z])"),
    ("ฐานเศรษฐกิจ (อาจเป็นคำทั่วไป)", r"ฐานเศรษฐกิจ"),
    ("The Standard (อาจเป็นคำทั่วไป)", r"THE\s+STANDARD|เดอะสแตนดาร์ด"),
    ("ข่าวสด (อาจเป็นคำทั่วไป)", r"ข่าวสด"),
    ("คำว่า สำนักข่าว / สื่อ…รายงาน", r"สำนักข่าว|สื่อ(?:ต่างประเทศ|หลายสำนัก)?\s*(?:รายงาน|ระบุ|เปิดเผย)"),
]
# โดเมนของสำนักข่าว: ลิงก์ในบทความชี้ไปที่นี่ = หลุด (สัญญาไฟล์ข้อ 1.6 ห้ามทั้งชื่อและลิงก์)
OUTLET_DOMAINS = [
    "ryt9.com", "infoquest.co.th", "apnews.com", "bbc.co.uk", "bbc.com", "bloomberg.com", "channelnewsasia.com",
    "cnbc.com", "coindesk.com", "thedailyupside.com", "doomberg.com", "ftm.eu", "ft.com", "theguardian.com",
    "investing.com", "kitco.com", "marketscreener.com", "nikkei.com", "straitstimes.com", "wsj.com",
    "finance.yahoo.com", "yahoo.com", "reuters.com", "cnn.com", "afp.com", "kyodonews.net", "xinhuanet.com",
    "sedaily.com", "marketwatch.com", "barrons.com", "forbes.com", "businessinsider.com", "scmp.com", "caixin",
    "economist.com", "aljazeera.com", "nytimes.com", "washingtonpost.com", "prachachat.net", "bangkokbiznews.com",
    "thansettakij.com", "kaohoon.com", "thunhoon.com", "matichon.co.th", "thairath.co.th", "dailynews.co.th",
    "khaosod.co.th", "posttoday.com", "mgronline.com", "bangkokpost.com", "nationthailand.com", "thaipbs.or.th",
    "mcot.net", "springnews.co.th", "brandinside.asia", "efinancethai.com", "workpointtoday.com", "pptvhd36.com",
    "sanook.com", "thestandard.co",
]

# ----------------------------------------------------------------------------------------------- ขั้นบนเส้นทาง
# ใบข่าวต้นทาง: หาจากเนื้อไฟล์ ไม่ใช่จากชื่อ (สายทีมยังตั้งชื่อตามเว็บ · สาย v2 = ข่าวต้นทาง-<รหัส>.md) · ดู find_card
CARD = ("ข่าวต้นทาง", "ใบข่าวต้นทาง", {"ทีม", "v2"})
CARD_LINK = re.compile(r"^- ลิงก์ต้นทาง:\s*(\S.*)$", re.M)
CARD_BODY = re.compile(r"^## เนื้อข่าว\s*$", re.M)
V2_CARD = "ข่าวต้นทาง-"  # ชื่อที่ 4.1 เฝ้า 1 ตั้งให้ใบข่าวของสาย v2 (มี = เลือกก่อน)
NOT_CARD = ("รายละเอียดข่าว-",)  # 2.1 บก.กลุ่มผู้อ่าน คัดเนื้อข่าวทั้งก้อนมาไว้ในไฟล์นี้ด้วย: มีลิงก์และเนื้อข่าวเหมือนใบข่าว แต่ไม่ใช่ใบข่าว
NEWS_ID = re.compile(r"[0-9a-f]{10}")  # รหัสข่าวตามสัญญาไฟล์ข้อ 1
# (รหัสขั้น, ชื่อภาษาคน, รูปชื่อไฟล์ ({id} = รหัสไฟล์ของสายนั้น), แพ็กที่ต้องมี: "ทีม" "v2" · ว่าง = ไม่บังคับ)
STAGES = [
    ("คัดข่าว", "ใบคัดข่าว (เฝ้า 1 v2)", r"_คัดข่าว-{id}\.json", {"v2"}),
    ("ใบงาน", "ใบงานตั้งประเด็น", r"ใบงาน-{id}\.md", {"ทีม", "v2"}),
    ("ผลเจาะ", "ผลเจาะ (นักเจาะ)", r"ผลเจาะ-{id}\.md", {"ทีม", "v2"}),
    ("ข้อเท็จจริงลำต้น", "รหัสข้อเท็จจริงลำต้น (T)", r"_ข้อเท็จจริงลำต้น-{id}\.json", {"v2"}),
    ("ใบแก่นข่าว", "ใบแก่นข่าว", r"ใบแก่นข่าว-{id}\.md", {"v2"}),
    ("แก่นข่าว", "แก่นข่าว (ไฟล์โปรแกรม)", r"_แก่นข่าว-{id}\.json", {"v2"}),
    ("กิ่งทั้งหมด", "กิ่งทั้งหมด", r"_กิ่งทั้งหมด-{id}\.json", {"v2"}),
    ("กิ่งที่เลือก", "กิ่งที่เลือก (ตัดแต่งกิ่ง)", r"_กิ่งที่เลือก-{id}\.json", {"v2"}),
    ("ผลกิ่ง", "ผลกิ่ง (นักเจาะกิ่ง)", r"ผลกิ่ง-{id}\.md", set()),
    ("ข้อเท็จจริงกิ่ง", "รหัสข้อเท็จจริงกิ่ง (B)", r"_ข้อเท็จจริงกิ่ง-{id}\.json", set()),
    ("ราคา", "ราคาจริง", r"ราคา-{id}\.md", set()),
    ("ราคาjson", "รหัสราคา (P)", r"_ราคา-{id}\.json", set()),
    ("รวมผลกิ่ง", "รวมผลกิ่ง", r"รวมผลกิ่ง-{id}\.md", {"v2"}),
    ("ผลตรวจตัวเลข", "ผลตรวจตัวเลข", r"ผลตรวจตัวเลข-{id}\.md", {"ทีม", "v2"}),
    ("ผลตรวจตัวเลขjson", "ผลตรวจตัวเลข (ไฟล์โปรแกรม)", r"_ผลตรวจตัวเลข-{id}\.json", {"v2"}),
    ("ผลคัดหลักฐาน", "ผลคัดหลักฐาน (บก.คัดหลักฐาน)", r"ผลคัดหลักฐาน-{id}\.md", {"ทีม", "v2"}),
    ("หลักฐาน", "กองหลักฐานตามรหัส", r"_หลักฐาน-{id}\.json", {"v2"}),
    # รหัส R ที่ 6.2 เขียนเป็นไฟล์รูปเดียวกับไฟล์ข้อเท็จจริงอื่น (ชุด C) · ไม่มีก็ได้: อ่านบรรทัด R ใน ผลคัดหลักฐาน แทน
    ("ข้อเท็จจริงข่าวต้นทาง", "รหัสข่าวต้นทาง (R)", r"_ข้อเท็จจริงข่าวต้นทาง-{id}\.json", set()),
    ("แผนข่าว", "แผนข่าว (บก.วางโครง ของทีม)", r"แผนข่าว-{id}\.md", set()),
]
V2_MARK = ("ข้อเท็จจริงลำต้น", "หลักฐาน")  # มีไฟล์พวกนี้ = แพ็กแบบ v2
# บทความ = <รหัสไฟล์>.md ชั้นบนสุดหรือใน บทความ/ (chatbox ตั้งชื่อตามโฟลเดอร์ของชิ้น) · หน้าชื่ออาจมี [คะแนน] ท้ายชื่ออาจมี -s2
# รหัสไฟล์ = ตัวอักษรอังกฤษ/ตัวเลข (สาย v2 = รหัสข่าว 10 ตัว · สายทีม = เลขที่ทีมตั้ง) · ใบข่าวที่บังเอิญเข้ารูปนี้ถูกตัดออกด้วยเนื้อไฟล์
ARTICLE = re.compile(r"^(?:\[\d+(?:\.\d+)?\])?([A-Za-z0-9_]+)(?:-[a-z][a-z0-9]*)?\.md$")
TEXT_MAX = 400_000
THAI_CHARS_PER_WORD = 5.0  # ภาษาไทยไม่มีช่องว่างระหว่างคำ: จำนวนคำ = ตัวอักษรไทย ÷ ค่านี้ + คำอังกฤษ/ตัวเลข (ประมาณ)
JSON_MAX = 60_000  # _QCครบ ต้องเล็กกว่า 64 KB (สัญญาไฟล์ข้อ 1.3)
OUT_PORT, HOLD_PORT = "ตรวจแล้ว", "พักงาน"
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

# ----------------------------------------------------------------------------------------------- ขอเส้นทางจาก Server


def ask(tail: str = "") -> bytes:
    url, token = os.environ.get("ANVIL_PATH_URL"), os.environ.get("ANVIL_JOB_TOKEN")
    if not url or not token:
        sys.exit("กล่องนี้ยังไม่ได้เปิดใช้ดูเส้นทาง: ใส่ piece-path ในเครื่องที่กล่องต้องการ (และเครื่องรับงานต้องเป็นรุ่นที่มีข้อ 222)")
    req = urllib.request.Request(url + tail, headers={"X-Anvil-Job-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"Server ไม่ให้ข้อมูลเส้นทาง ({e.code}): {e.read(500).decode('utf-8', 'replace')}")


# ----------------------------------------------------------------------------------------------- ตัวเลขและชื่อ
THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")
NUM = re.compile(r"(?<![0-9A-Za-z.,:/])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![0-9A-Za-z]|:\d|/\d)")
URL = re.compile(r"https?://\S+|www\.\S+|<[^>\s]+>|\]\([^)]*\)")
LATIN = re.compile(r"(?<![A-Za-z0-9])([A-Z][A-Za-z0-9&]*[A-Za-z0-9]|[A-Z]{2,})(?![A-Za-z0-9])")
THAI_PERSON = re.compile(r"(?:นางสาว|นาย|นาง|ดร\.|น\.ส\.)\s*([ก-ฮ][฀-๿]{1,24})")
# คำหลัง "บริษัท" ที่เป็นกริยาหรือคำเชื่อม ไม่ใช่ชื่อ ("บริษัทจะไม่เสนอขาย…" เคยถูกนับเป็นชื่อ แล้วข้อนั้นถูกตัดสินว่าไม่ถึงบทความ)
NOT_NAME = r"(?!จะ|ได้|ไม่|มี|ยัง|ก็|ที่|ซึ่ง|ใน|ของ|และ|หรือ|แจ้ง|ระบุ|คาด|ต้อง|อาจ|เป็น|ให้|ลูก|แม่|ย่อย|ร่วม|เดิม|นี้|ดังกล่าว|ฯ)"
THAI_ORG = re.compile(r"(?:บมจ\.|บริษัท|ธนาคาร|กระทรวง|สำนักงาน|กองทุน)\s?" + NOT_NAME + r"([ก-ฮ][฀-๿]{2,24})")
STOP = {"The", "And", "For", "With", "From", "That", "This", "Of", "In", "On", "At", "As", "By", "To", "Is", "It",
        "UTC", "GMT", "PDF", "URL", "HTML", "ID", "Ref", "No", "Mr", "Ms", "Mrs", "Dr", "CEO", "CFO", "Q1", "Q2", "Q3",
        "Q4", "H1", "H2", "YoY", "MoM", "QoQ", "OK", "TH", "EN", "PM", "AM", "News", "Daily", "Times",
        "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
        "November", "December", "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep", "Sept", "Oct", "Nov", "Dec",
        "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "As", "Research", "Team"}
_OUT_ANY = re.compile("|".join(f"(?:{p})" for _, p in OUTLETS_STRONG), re.I)


def norm_num(raw: str) -> str:
    s = raw.replace(",", "")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s.lstrip("0") or "0"


COMPACT_DATE = re.compile(r"(?:19|20|24|25)\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])")  # 20261130 = วันที่ ไม่ใช่ตัวเลขของข่าว


def strong(n: str) -> bool:
    """ตัวเลขที่ใช้บอกว่าข้อมูลไปถึงไหม: ทศนิยม หรือจำนวนเต็มตั้งแต่ 32 ที่ไม่ใช่ปีหรือวันที่ (วันที่ 1–31 และปี ซ้ำกันง่ายเกินไป)
    · รหัสข่าวและรหัสไฟล์ของชิ้น (เช่น ในบรรทัด **รหัสข่าว:**) ไม่นับ: ตัดที่ Ignore.nums ของชิ้นนั้น ไม่ใช่ด้วยจำนวนหลัก"""
    if "." in n:
        return True
    v = int(n)
    return v >= 32 and not (1900 <= v <= 2100 or 2400 <= v <= 2700) and not COMPACT_DATE.fullmatch(n)


class Ignore(NamedTuple):
    """คำที่ไม่นับเป็นข้อมูลของข่าวนี้: รหัสข่าวและรหัสไฟล์ (ตัวเลข) · ชื่อที่ห้ามเอ่ย เช่น ชื่อเว็บต้นทางและผู้ส่ง (ชื่อ)"""
    nums: frozenset = frozenset()
    names: re.Pattern | None = None


NO_IGNORE = Ignore()


def clean(text: str) -> str:
    return URL.sub(" ", (text or "").translate(THAI_DIGITS))


SHORT_YEAR = re.compile(r"(?:ปี|พ\.ศ\.|ค\.ศ\.|[ก-ฮ]{1,2}\.[ก-ฮ]{1,2}\.)\s*$")  # "8 ธ.ค. 69" "ปี 70" = ปี พ.ศ. ย่อ ไม่ใช่ตัวเลขของข่าว


def numbers(text: str, ig: Ignore = NO_IGNORE) -> dict[str, str]:
    """ตัวเลขที่แรงพอ (ค่าที่ปรับรูปแล้ว → รูปที่เขียนครั้งแรก) · ปีย่อสองหลักไม่นับ (บทความมักเขียนเต็ม 2569 ซึ่งไม่นับอยู่แล้ว)"""
    got: dict[str, str] = {}
    t = clean(text)
    for m in NUM.finditer(t):
        if len(m.group(1)) == 2 and SHORT_YEAR.search(t[max(0, m.start() - 12):m.start()]):
            continue
        n = norm_num(m.group(1))
        if strong(n) and n not in ig.nums:
            got.setdefault(n, m.group(1))
    return got


def entities(text: str, ig: Ignore = NO_IGNORE) -> dict[str, str]:
    """ชื่อเฉพาะ: คำอังกฤษตัวใหญ่ (บริษัท ตัวย่อ คน) ชื่อคนไทยหลังคำนำหน้า ชื่อหน่วยงานไทย · ไม่นับชื่อสำนักข่าว
    (รายชื่อคงที่ + ชื่อที่ห้ามเอ่ยของข่าวนี้)"""
    t = _OUT_ANY.sub(" ", clean(text))  # ชื่อสำนักข่าวหลายคำ (เช่น Seoul Economic Daily) ไม่ให้แตกเป็นชื่อเฉพาะทีละคำ
    got: dict[str, str] = {}
    for m in LATIN.finditer(t):
        w = m.group(1)
        # รหัสข้อเท็จจริงและรหัสแหล่ง (T1 S2 B1 P3 R4 H1) ไม่ใช่ชื่อ: แพ็ก v2 อ้างรหัสพวกนี้ทุกบรรทัด (ชุด G 4 ธ.ค. 2569)
        if w not in STOP and not _OUT_ANY.fullmatch(w) and not w.isdigit() and not re.fullmatch(r"[TBPRSH]\d+", w) \
                and not (ig.names and ig.names.fullmatch(w)) and norm_num(w) not in ig.nums:
            got.setdefault(w, w)
    for rx in (THAI_PERSON, THAI_ORG):
        for m in rx.finditer(t):
            w = (m.group(1) if rx is THAI_PERSON else m.group(0)).replace(" ", "")
            if not _OUT_ANY.search(w) and not (ig.names and ig.names.search(w)):
                got.setdefault(w, w)
    return got


def has_entity(text: str, e: str) -> bool:
    if re.fullmatch(r"[A-Za-z0-9&]+", e):
        return re.search(rf"(?<![A-Za-z0-9]){re.escape(e)}(?![A-Za-z0-9])", text) is not None
    return e in text.replace(" ", "")


def sections(md: str) -> list[tuple[str, str]]:
    """(หัวข้อ, เนื้อ) ทีละหัวข้อ ## หรือ ### · ก่อนหัวข้อแรก = ''"""
    out, head, buf = [], "", []
    for line in (md or "").splitlines():
        m = re.match(r"^#{2,3}\s+(.*)", line)
        if m:
            out.append((head, "\n".join(buf)))
            head, buf = m.group(1).strip(), []
        else:
            buf.append(line)
    out.append((head, "\n".join(buf)))
    return out


def body_of(key: str, md: str | None) -> tuple[str, str]:
    """(เนื้อที่นับว่าเก็บไว้, เนื้อที่นับว่าตัดทิ้ง) ของไฟล์แต่ละขั้น: ตัดส่วนรายชื่อไฟล์/ทะเบียนแหล่ง/หัวไฟล์ออก"""
    if not md:
        return "", ""
    if key == "ข่าวต้นทาง":  # ใบข่าว: เฉพาะใต้หัวข้อ ## เนื้อข่าว (หัวไฟล์มีชื่อเว็บ ลิงก์ ผู้ส่ง)
        m = CARD_BODY.search(md)
        return (md[m.start():] if m else md), ""
    keep, cut = [], []
    for head, text in sections(md):
        h = head
        if not h:  # หัวไฟล์ (รหัส หมวด วันที่ แหล่งหลัก) ไม่ใช่เนื้อ
            continue
        if re.search(r"ไฟล์ที่ส่งต่อ|ไฟล์ในแพ็ก|ทะเบียนแหล่ง", h):
            continue
        if key == "ผลคัดหลักฐาน" and re.search(r"ข้อที่ตัด|ตัดเพราะผิด|ช่องว่าง|ข้อจำกัด", h):
            cut.append(text)
            continue
        if key == "แผนข่าว" and re.search(r"ขอบเขตที่ยังสรุปไม่ได้", h):
            cut.append(text)
            continue
        keep.append(head + "\n" + text)
    return "\n".join(keep), "\n".join(cut)


def article_parts(md: str) -> dict:
    """พาดหัว เนื้อ (ไม่มีส่วนหัวโปรแกรมและที่มา) และจำนวนคำโดยประมาณ"""
    t = md or ""
    if t.startswith("---"):
        e = t.find("\n---", 3)
        if e > 0:
            t = t[t.find("\n", e + 1) + 1:]
    head = next((ln[2:].strip() for ln in t.splitlines() if ln.startswith("# ")), "")
    i = re.search(r"^##\s*(?:ที่มา|แหล่งข้อมูล|แหล่งอ้างอิง|อ้างอิง|ข้อที่ไม่ได้ใช้).*$", t, re.M)
    body = t[:i.start()] if i else t
    body = re.sub(r"^\*\*รหัสข่าว:\*\*.*$", "", body, flags=re.M)
    plain = re.sub(r"[#*_>`|\[\]()-]", " ", URL.sub(" ", body))
    thai = len(re.findall(r"[฀-๿]", plain))
    latin = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9.,%&'/-]*", plain))
    return {"พาดหัว": head, "ตัวอักษร": len(re.sub(r"\s", "", plain)),
            "จำนวนคำโดยประมาณ": round(thai / THAI_CHARS_PER_WORD + latin)}


def outlet_leaks(md: str, banned: list[str] = ()) -> list[dict]:
    """ชื่อหรือลิงก์ของสำนักข่าวในบทความ (ทั้งบทความ รวมที่มา) · ความแรง: แน่ หรือ ต้องดูเอง
    · banned = ชื่อที่ห้ามเอ่ยของข่าวนี้ (ชื่อเว็บต้นทาง โดเมน ผู้ส่ง) นอกจากรายชื่อคงที่ · โดเมนในนั้นตรวจทั้งชื่อและลิงก์"""
    t = (md or "").translate(THAI_DIGITS)
    found, seen, spans = [], set(), []

    def add(name: str, m: re.Match, sure: bool) -> None:
        key = (name, m.group(0).lower())
        if key in seen:
            return
        seen.add(key)
        spans.append(m.span())
        a, b = max(0, m.start() - 40), min(len(t), m.end() + 40)
        found.append({"ชื่อ": name, "คำที่เจอ": m.group(0), "ความแรง": "แน่" if sure else "ต้องดูเอง",
                      "ข้อความรอบ ๆ": t[a:b].replace("\n", " ").strip()})
    for name, p in OUTLETS_STRONG:
        for m in re.finditer(rf"(?<![A-Za-z0-9])(?:{p})(?![A-Za-z0-9])", t, re.I):
            add(name, m, True)
    hosts = [w.lower() for w in banned if re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", w.lower())]
    for d in OUTLET_DOMAINS + [h for h in hosts if h not in OUTLET_DOMAINS]:
        for m in re.finditer(rf"https?://(?:[a-z0-9-]+\.)*{re.escape(d)}[^\s)]*", t, re.I):
            add(f"ลิงก์ {d}", m, True)
    # ชื่อที่ห้ามเอ่ยของข่าวนี้: ข้ามคำที่ทับกับที่เจอแล้ว (เช่น "สำนักข่าว…" ที่มีชื่อในรายการคงที่อยู่ข้างใน) · ไม่หาในลิงก์
    # (ชื่อเว็บสั้น ๆ อย่าง example อยู่ในโดเมนของแหล่งอื่นได้ เช่น gold.example.org · ลิงก์ไปเว็บต้นทางจับด้วยโดเมนข้างบนแล้ว)
    bare = re.sub(r"https?://\S+|www\.\S+", lambda m: " " * len(m.group(0)), t)
    for w in sorted({w for w in banned if len(w) >= 3}, key=len, reverse=True):
        for m in re.finditer(rf"(?<![A-Za-z0-9]){re.escape(w)}(?![A-Za-z0-9])", bare, re.I):
            if not any(a < m.end() and m.start() < b for a, b in spans):
                add(f"{w} (ชื่อที่ห้ามเอ่ยของข่าวนี้)", m, True)
    for name, p in OUTLETS_WEAK:
        for m in re.finditer(p, t):
            if not any(m.start() >= 0 and m.group(0) in f["คำที่เจอ"] for f in found if f["ความแรง"] == "แน่"):
                add(name, m, False)
    return found[:30]


# ----------------------------------------------------------------------------------------------- สายของบทความ


def load_lanes():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from qc_lanes import LANES, POLISHERS
    return LANES, POLISHERS


def lane_of(steps: list[dict], flow: str, lanes, polishers, pack: str) -> dict:
    """สายของบทความ: เดินย้อนจากสถานีสุดท้ายในโรงงานนี้ · ผ่านนักเกลาที่รับหลายสาย = สายนักเขียน + "-เกลา"
    · กล่องที่ไม่อยู่ในรายชื่อแต่ชื่อมีคำว่า v2 = สาย v2 (ชุด E ยังไม่ได้ใส่รหัสกรุ๊ปใน qc_lanes.py)"""
    by_box = {b: L for L in lanes for b in L["กล่อง"]}
    pol_box = {b: P for P in polishers for b in P["กล่อง"]}
    mine = [s for s in steps if s.get("kind") == "box" and s.get("flow") == flow]
    polished, writer, last = None, None, None
    for s in reversed(mine):
        b, label = s.get("box") or "", s.get("label") or ""
        last = last or label
        if b in pol_box or (b not in by_box and re.search(r"v2", label, re.I) and "เกลา" in label):
            polished = polished or pol_box.get(b, {"ชื่อ": label, "v2": True})
            continue
        if b in by_box:
            writer = by_box[b]
            break
        if re.search(r"v2", label, re.I):
            writer = {"สาย": "v2", "ชื่อ": "v2 · " + label}
            break
    if writer is None and polished and polished.get("v2"):
        writer = {"สาย": "v2", "ชื่อ": "v2 · " + polished["ชื่อ"]}
    if writer is None:
        return {"สาย": "อื่น", "ชื่อ": f"ไม่ตรงสายไหน (สถานีสุดท้าย {last or 'ไม่มี'})", "ผ่านนักเกลา": None}
    key = writer["สาย"]
    name = writer["ชื่อ"]
    if polished and not key.startswith("v2"):
        key, name = key + "-เกลา", name + " → " + polished["ชื่อ"]
    if key.startswith("v2") and pack == "ทีม":
        key, name = "v2-แพ็กทีม", name + " (ใช้ผลเจาะแบบทีม)"
    return {"สาย": key, "ชื่อ": name, "ผ่านนักเกลา": polished["ชื่อ"] if polished else None}


# ----------------------------------------------------------------------------------------------- ตามข้อมูล


def facts_of(doc, prefix: str) -> list[dict]:
    """ข้อเท็จจริงที่มีรหัส จากไฟล์ JSON ของขั้นนั้น ({"ข้อเท็จจริง": [...]} หรือรายการ หรือ dict ที่มีรายการข้างใน)"""
    if isinstance(doc, dict):
        for k in ("ข้อเท็จจริง", "ราคา", "facts"):
            if isinstance(doc.get(k), list):
                doc = doc[k]
                break
        else:
            doc = next((v for v in doc.values() if isinstance(v, list) and v and isinstance(v[0], dict)), [])
    out = []
    for x in doc if isinstance(doc, list) else []:
        if isinstance(x, dict) and isinstance(x.get("รหัส"), str) and x["รหัส"].startswith(prefix):
            out.append(x)
    return out


def r_facts(md: str | None) -> list[dict]:
    """R = สิ่งที่ข่าวต้นทางรายงาน: อยู่ใน ผลคัดหลักฐาน หัวข้อ "ข่าวต้นทางรายงาน" เป็นบรรทัดที่ขึ้นต้นด้วยรหัส R"""
    out = []
    for head, text in sections(md or ""):
        if "ข่าวต้นทางรายงาน" not in head:
            continue
        for line in text.splitlines():
            m = re.match(r"^\s*(?:[-*]|\d+\.)?\s*\**\s*\[?(R\d+)\]?\**\s*[:：.)\-–—]?\s*(.+)", line)
            if m:
                out.append({"รหัส": m.group(1), "ข้อความ": m.group(2).strip(" *")})
    return out


def match_fact(text: str, art: str, quote: str = "", ig: Ignore = NO_IGNORE) -> dict:
    nums = numbers(text, ig) or numbers(quote, ig)
    ents = entities(text, ig)
    art_n = numbers(art, ig)
    n_hit = [v for k, v in nums.items() if k in art_n]
    n_miss = [v for k, v in nums.items() if k not in art_n]
    e_hit = [e for e in ents if has_entity(art, e)]
    e_miss = [e for e in ents if not has_entity(art, e)]
    if not nums and not ents:
        res = "ตรวจด้วยโปรแกรมไม่ได้"
    elif nums:
        res = "ถึง" if not n_miss else "บางส่วน" if n_hit else "ไม่ถึง"
    else:
        res = "บางส่วน" if e_hit else "ไม่ถึง"  # ชื่ออย่างเดียวพิสูจน์ไม่ได้ว่าใช้ข้อนี้: สูงสุดแค่บางส่วน
    return {"ผล": res, "เจอ": (n_hit + e_hit)[:8], "ไม่เจอ": (n_miss + e_miss)[:8]}


def trace_ids(texts: dict[str, str | None], art: str, unused: dict | None = None, ig: Ignore = NO_IGNORE) -> dict:
    """แพ็ก v2: ทุกรหัสข้อเท็จจริง → กองใน _หลักฐาน → ถึงบทความไหม"""
    load = lambda k: json.loads(texts[k]) if texts.get(k) else None  # noqa: E731
    piles = load("หลักฐาน") or {}
    if not isinstance(piles, dict):
        piles = {}
    rows = []
    for key, prefix in (("ข้อเท็จจริงลำต้น", "T"), ("ข้อเท็จจริงกิ่ง", "B"), ("ราคาjson", "P")):
        try:
            rows += [(x, key) for x in facts_of(load(key), prefix)]
        except ValueError:
            pass
    # R: ไฟล์ _ข้อเท็จจริงข่าวต้นทาง ของ 6.2 ก่อน (ทุก R ทุกกอง มีคำยก) · บรรทัด R ใน ผลคัดหลักฐาน อ่านได้แค่กอง ข่าวต้นทางรายงาน
    # (เทสต์ทั้งสาย ชุด G 4 ธ.ค. 2569: R ที่เป็นคาดการณ์อยู่กอง ใช้โดยมีเงื่อนไข จึงหายจากการตามรหัส)
    try:
        rows += [(x, "ข้อเท็จจริงข่าวต้นทาง") for x in facts_of(load("ข้อเท็จจริงข่าวต้นทาง"), "R")]
    except ValueError:
        pass
    rows += [(x, "ผลคัดหลักฐาน") for x in r_facts(texts.get("ผลคัดหลักฐาน"))]
    merged = texts.get("รวมผลกิ่ง") or ""
    out, seen = [], set()
    for x, src in rows:
        rid = x["รหัส"]
        if rid in seen:
            continue
        seen.add(rid)
        pile = piles.get(rid)
        pile = pile if isinstance(pile, str) else (pile or {}).get("กอง") if isinstance(pile, dict) else None
        m = match_fact(str(x.get("ข้อความ") or ""), art, str(x.get("คำยก") or ""), ig)
        if pile == "ตัดเพราะผิด":
            res = "ใช้ทั้งที่ถูกตัดเพราะผิด" if m["ผล"] == "ถึง" else "ตัดตามผลตรวจ (ถูกแล้ว)"
            lost = None
        elif pile is None:
            res, lost = ("ถึง (แต่ไม่มีกอง)" if m["ผล"] == "ถึง" else "ไม่มีกอง"), ("บก.คัดหลักฐาน" if m["ผล"] != "ถึง" else None)
        else:
            res = m["ผล"]
            lost = None if res in ("ถึง", "ตรวจด้วยโปรแกรมไม่ได้") else "นักเขียน/นักเกลา"
            if rid.startswith("B") and merged and rid not in merged and res == "ไม่ถึง":
                lost = "รวมผลกิ่ง"
        said = next((u for u in (unused or {}).get("รายการ") or [] if rid in u["รหัส"]), None)
        if said and lost:
            lost = "นักเขียน (บอกเหตุผลไว้)"
        out.append({"รหัส": rid, "ที่มา": src, **({"นักเขียนบอกว่า": said["เหตุผล"]} if said else {}), "กอง": pile or "ไม่มีกอง", "ข้อความ": str(x.get("ข้อความ") or "")[:160],
                    "ตรวจคำยก": x.get("ตรวจคำยก"), "ผล": res, "หายที่": lost, "เจอ": m["เจอ"], "ไม่เจอ": m["ไม่เจอ"]})
    orphan = sorted(k for k in piles if k not in seen)
    count = lambda pred: sum(1 for r in out if pred(r))  # noqa: E731
    new = [r for r in out if not r["รหัส"].startswith("R")]
    losses: dict[str, int] = {}
    for r in out:
        if r["หายที่"]:
            losses[r["หายที่"]] = losses.get(r["หายที่"], 0) + 1
    core = None
    try:
        k = load("แก่นข่าว")
        if isinstance(k, dict):
            ids = [p.get("รหัส") for p in k.get("ส่วนประกอบ") or [] if isinstance(p, dict) and p.get("รหัส")]
            got = {r["รหัส"]: r["ผล"] for r in out}
            core = {"แก่น": str(k.get("แก่น") or "")[:300], "ผิดจากที่คาด": (k.get("ผิดจากที่คาด") or {}).get("สถานะ"),
                    "รหัสส่วนประกอบ": ids, "ส่วนประกอบที่ถึงบทความ": [i for i in ids if got.get(i, "").startswith("ถึง")]}
    except ValueError:
        pass
    return {"มี": True, "ทั้งหมด": len(out), "ข้อมูลใหม่ (T B P)": len(new),
            "ข้อมูลใหม่ที่ถึงบทความ": count(lambda r: not r["รหัส"].startswith("R") and r["ผล"].startswith("ถึง")),
            "ข้อมูลใหม่ที่ถึงบางส่วน": count(lambda r: not r["รหัส"].startswith("R") and r["ผล"] == "บางส่วน"),
            "R ที่ถึงบทความ": count(lambda r: r["รหัส"].startswith("R") and r["ผล"].startswith("ถึง")),
            "R ทั้งหมด": count(lambda r: r["รหัส"].startswith("R")),
            "ตรวจด้วยโปรแกรมไม่ได้": count(lambda r: r["ผล"] == "ตรวจด้วยโปรแกรมไม่ได้"),
            "หายที่": losses, "รหัสในกองที่ไม่มีที่มา": orphan[:30], "แก่นข่าว": core, "รายการ": out[:120]}


UNUSED_HEAD = re.compile(r"^##\s*ข้อที่ไม่ได้ใช้.*$", re.M)  # ส่วนท้ายร่างของนักเขียน v2 ที่นักเกลาต้องตัดออก (ชุด E)


def unused_section(md: str | None) -> tuple[str, str]:
    """(บทความไม่รวมส่วน "ข้อที่ไม่ได้ใช้", เนื้อส่วนนั้น) · ส่วนนี้จบที่หัวข้อ ## ถัดไปหรือท้ายไฟล์"""
    t = md or ""
    m = UNUSED_HEAD.search(t)
    if not m:
        return t, ""
    nxt = re.search(r"^##\s", t[m.end():], re.M)
    end = m.end() + nxt.start() if nxt else len(t)
    return t[:m.start()] + t[end:], t[m.end():end]


def unused_items(section: str) -> list[dict]:
    """รายการในส่วน "ข้อที่ไม่ได้ใช้": ข้อความ รหัส (ถ้ามี) และเหตุผล (หลังขีด —)"""
    out = []
    for line in section.splitlines():
        m = re.match(r"^\s*[-*]\s+(.*)", line)
        if not m:
            continue
        body = m.group(1).strip()
        what, _, why = body.partition(" — ")
        out.append({"ข้อ": what.strip()[:200], "เหตุผล": why.strip()[:200],
                    "รหัส": re.findall(r"(?<![A-Za-z0-9])([TBPR]\d+(?:-\d+)?)(?![A-Za-z0-9])", what)})
    return out[:60]


LINK = re.compile(r"https?://[^\s)\]>\"'`]+")


def norm_link(u: str) -> str:
    u = u.rstrip(".,;:!?").split("#", 1)[0]
    m = re.match(r"(https?)://([^/]+)(.*)", u, re.I)
    return (m.group(2).lower().removeprefix("www.") + (m.group(3).rstrip("/") or "")) if m else u


def unknown_links(art: str, pack_texts: list[str]) -> dict:
    """ลิงก์ในบทความที่ไม่มีในไฟล์ใดของแพ็กเลย (สาย ChatGPT ไม่มีด่านตรวจลิงก์: ลิงก์ที่ AI แต่งเองจะโผล่ที่นี่)"""
    known = {norm_link(u) for t in pack_texts for u in LINK.findall(t or "")}
    links = list(dict.fromkeys(LINK.findall(art or "")))
    bad = [u for u in links if norm_link(u) not in known]
    return {"ลิงก์ในบทความ": len(links), "ไม่มีในแพ็ก": bad[:30]}


# ขั้นที่ข้อมูลผ่าน (ตามลำดับ) → ใครเป็นคนทำหายถ้าหายที่ขั้นนี้ · มีร่างแรกบนทาง = แยกนักเขียนกับขั้นหลังเขียน (นักเกลา รอบแก้)
FUNNEL = [("ผลคัดหลักฐาน", "บก.คัดหลักฐาน"), ("แผนข่าว", "บก.วางโครง"), ("ร่างแรก", "นักเขียน"), ("บทความ", "นักเขียน/นักเกลา")]


def funnel(texts: dict[str, str | None], art: str, pack: str, ig: Ignore = NO_IGNORE) -> dict:
    """ข้อมูลใหม่ที่นักเจาะหามาได้ (ตัวเลขและชื่อที่มีในผลเจาะ ผลกิ่ง ราคา แต่ไม่มีในข่าวต้นทาง) ไปหายที่ขั้นไหน
    · ใช้ได้ทั้งแพ็กทีมและ v2 จึงเทียบสองสายได้ตรงกัน"""
    raw = body_of("ข่าวต้นทาง", texts.get("ข่าวต้นทาง"))[0]
    raw_n, raw_e = numbers(raw, ig), entities(raw, ig)
    srcs = [("ผลเจาะ", body_of("ผลเจาะ", texts.get("ผลเจาะ"))[0])]
    if pack == "v2":
        srcs += [("ผลกิ่ง", body_of("ผลกิ่ง", texts.get("ผลกิ่ง"))[0]), ("ราคา", body_of("ราคา", texts.get("ราคา"))[0])]
    stages = []
    for key, who in FUNNEL:
        if key == "บทความ":
            stages.append((key, "นักเกลา/รอบแก้หลังเขียน" if texts.get("ร่างแรก") else who, unused_section(art)[0], ""))
        elif key == "ร่างแรก" and texts.get(key):
            keep, cut = unused_section(texts[key])
            stages.append((key, who, keep, cut))
        elif texts.get(key):
            keep, cut = body_of(key, texts[key])
            stages.append((key, who, keep, cut))
    items: dict[tuple[str, str], dict] = {}
    for src, text in srcs:
        for k, v in numbers(text, ig).items():
            if k not in raw_n:
                items.setdefault(("ตัวเลข", k), {"ค่า": v, "ชนิด": "ตัวเลข", "มาจาก": src})
        for e in entities(text, ig):
            if e not in raw_e and not has_entity(raw, e):
                items.setdefault(("ชื่อ", e), {"ค่า": e, "ชนิด": "ชื่อ", "มาจาก": src})
    rows, losses = [], {}
    for (kind, k), it in items.items():
        path, last, cut_by = [], None, None
        for key, who, keep, cut in stages:
            here = (k in numbers(keep, ig)) if kind == "ตัวเลข" else has_entity(keep, k)
            if here:
                path.append(key)
                last = key
            elif cut and ((k in numbers(cut, ig)) if kind == "ตัวเลข" else has_entity(cut, k)) and cut_by is None:
                cut_by = f"{who} (บอกเหตุผลไว้)" if key == "ร่างแรก" else f"{who} (ตัดพร้อมเหตุผล)"
        reached = "บทความ" in path
        lost = None
        if not reached:
            names = [s[0] for s in stages]
            nxt = names[names.index(last) + 1] if last else names[0]
            lost = cut_by or dict((s[0], s[1]) for s in stages)[nxt]
            losses[lost] = losses.get(lost, 0) + 1
        rows.append({**it, "ผ่าน": path, "ถึงบทความ": reached, "หายที่": lost})
    rows.sort(key=lambda r: (not r["ถึงบทความ"], r["ชนิด"] != "ตัวเลข", r["มาจาก"]))
    art = unused_section(art)[0]
    art_n = numbers(art, ig)
    src = {"ตัวเลขทั้งหมด": len(raw_n), "ตัวเลขในบทความ": sum(1 for k in raw_n if k in art_n),
            "ตัวเลขที่ไม่อยู่ในบทความ": [v for k, v in raw_n.items() if k not in art_n][:20],
            "ชื่อทั้งหมด": len(raw_e), "ชื่อในบทความ": sum(1 for e in raw_e if has_entity(art, e))}
    nums = [r for r in rows if r["ชนิด"] == "ตัวเลข"]
    return {"วิธี": "เทียบตัวเลขและชื่อเฉพาะ (มีในผลเจาะแต่ไม่มีในข่าวต้นทาง = ข้อมูลใหม่)",
            "ขั้นที่ตรวจ": [s[0] for s in stages], "ข้อมูลใหม่ทั้งหมด": len(rows),
            "ข้อมูลใหม่ที่ถึงบทความ": sum(1 for r in rows if r["ถึงบทความ"]),
            "ตัวเลขใหม่": len(nums), "ตัวเลขใหม่ที่ถึงบทความ": sum(1 for r in nums if r["ถึงบทความ"]),
            "หายที่": losses, "ข่าวต้นทาง": src, "รายการ": rows[:150]}


# ----------------------------------------------------------------------------------------------- งานหลัก


def base(name: str) -> str:
    return name.replace("\\", "/").split("/")[-1]


def is_article(name: str) -> bool:
    parts = name.replace("\\", "/").split("/")
    return bool(ARTICLE.match(parts[-1])) and (len(parts) == 1 or parts[-2] == "บทความ")


def pick_article(items: list[dict], have: dict[str, list[Path]]) -> dict | None:
    """บทความของชิ้น (ไฟล์ที่ได้รับ ซึ่งอยู่ในเครื่องแล้ว) · ใบข่าวที่ชื่อบังเอิญเข้ารูปบทความ ไม่นับ"""
    def card(it: dict) -> bool:
        f = local_of(it, have)
        return bool(f and card_link(f.read_bytes().decode("utf-8", "replace")))
    arts = [it for it in items if is_article(it["name"]) and not card(it)]
    arts.sort(key=lambda it: (not it["name"].startswith("บทความ/"), it["name"]))
    return arts[0] if arts else None


def index_inputs(in_dir: Path) -> dict[str, list[Path]]:
    got: dict[str, list[Path]] = {}
    for f in sorted(in_dir.rglob("*")):
        if f.is_file():
            got.setdefault(hashlib.sha256(f.read_bytes()).hexdigest(), []).append(f)
    return got


def local_of(it: dict, have: dict[str, list[Path]]) -> Path | None:
    paths = have.get(it.get("sha256") or "") or []
    want = it["name"].replace("\\", "/")
    return next((p for p in paths if p.as_posix().endswith(want)), paths[0] if paths else None)


class Held(Exception):
    """ชิ้นนี้ตรวจต่อไม่ได้ (เหตุผลภาษาไทยอยู่ใน args[0]) → พักงาน · ไม่เดารหัสข่าว"""


def card_link(text: str | None) -> str | None:
    """ลิงก์ข่าวของใบข่าว (ไฟล์ที่มีบรรทัด "- ลิงก์ต้นทาง:" และหัวข้อ "## เนื้อข่าว") · ไม่ใช่ใบข่าว = None"""
    if not text or not CARD_BODY.search(text):
        return None
    m = CARD_LINK.search(text)
    link = m.group(1).strip().strip("<>").strip() if m else ""
    return link if re.fullmatch(r"https?://[^\s/]+\.[^\s/]+(/\S*)?", link) else None


def news_id(link: str) -> str:
    """รหัสข่าว = 10 ตัวแรกของ sha256 ของลิงก์ข่าว · สูตรเดียวกับ 4.1 บก.คัดข่าว เฝ้า 1 (สัญญาไฟล์ข้อ 1)
    ใช้เฉพาะชิ้นที่ไม่มี _คัดข่าว (สายทีม) ตามข้อยกเว้นของ QC · ชิ้นที่มี _คัดข่าว อ่านรหัสจากไฟล์นั้น"""
    return hashlib.sha256(link.encode("utf-8")).hexdigest()[:10]


def card_banned(link: str, text: str) -> tuple[str, list[str]]:
    """(โดเมน, ชื่อที่ห้ามเอ่ย) ของใบข่าวที่ไม่มี _คัดข่าว: ชื่อเว็บ (ส่วนแรกของโดเมน) + โดเมน + ผู้ส่ง · แบบ 4.1 เฝ้า 1
    (รายชื่อสำนักข่าวคงที่อยู่บนสุดของไฟล์นี้แล้ว จึงไม่ใส่ซ้ำ)"""
    host = re.sub(r"^www\.", "", link.split("/")[2].split("@")[-1].split(":")[0].lower())
    m = re.search(r"^- ผู้ส่ง:\s*(.*)$", text, re.M)
    sender = " ".join((m.group(1) if m else "").split())
    labels = host.split(".")[:-1]  # ตัดส่วนท้าย (.com .th) · news.example.co.th → example
    if len(labels) > 1 and labels[-1] in ("co", "or", "go", "ac", "in", "com", "net", "org"):
        labels = labels[:-1]
    out: list[str] = []
    for w in (labels[-1] if labels else host, host, sender, re.sub(r"^สำนักข่าว\s*", "", sender)):
        if len(w) >= 3 and w.lower() not in [b.lower() for b in out]:
            out.append(w)
    return host, out


def check_one(fid: str, items: list[dict], steps: list[dict], total: dict, cut: bool, flow: str,
              fetch, have: dict[str, list[Path]], lanes, polishers) -> tuple[dict, list[tuple[str, bytes]]]:
    """ข่าวหนึ่งข่าวของสายหนึ่ง → (_QCครบ, ไฟล์ของขั้นก่อนหน้าที่ต้องติดไปด้วย [(ชื่อ, ไบต์)]) · หารหัสข่าวไม่ได้ = Held
    fid = รหัสไฟล์ (ชื่อบทความ) ที่ไฟล์ของขั้นต่าง ๆ ในแพ็กของสายนี้ใช้ต่อท้ายชื่อ"""
    own = {it["sha256"] for it in items}
    cache: dict[str, bytes | None] = {}

    def read(d: dict, limit: bool = True) -> bytes | None:
        """ไบต์ของไฟล์บนทาง: จากเครื่องก่อน แล้วขอ Server (ไฟล์ใหญ่เกิน TEXT_MAX ไม่ขอ ถ้า limit) · ไม่อยู่ในคลังแล้ว = None"""
        sha = d["sha256"]
        if sha not in cache or (cache[sha] is None and not limit):
            local = next(iter(have.get(sha) or []), None)
            data = local.read_bytes() if local else None
            if data is None and (not limit or (d.get("size") or 0) <= TEXT_MAX):
                try:
                    data = fetch(f"/files/{sha}")
                except SystemExit:
                    data = None
            cache[sha] = data
        return cache[sha]

    def text_of(d: dict) -> str | None:
        data = read(d)
        return data.decode("utf-8", "replace").replace("\r\n", "\n") if data is not None else None
    # ไฟล์บนทาง: ทีละสถานี เก็บว่าไฟล์นี้อยู่ที่สถานีไหนบ้าง (สถานีสุดท้ายที่มีมัน = ฉบับล่าสุด)
    # แยกตาม (sha256, ชื่อไฟล์): สองไฟล์ที่เนื้อตรงกันแต่คนละชื่อ (เช่น _กิ่งทั้งหมด กับ _กิ่งที่เลือก ที่ว่างทั้งคู่) เป็นคนละขั้น
    seen: dict[tuple[str, str], dict] = {}
    for i, s in enumerate(steps):
        where = s.get("label") or s.get("inbox") or s.get("gate") or s.get("kind")
        for it in (s.get("items") or []) + (s.get("got_items") or []) + (s.get("file_items") or []):
            if not it.get("sha256"):
                continue
            d = seen.setdefault((it["sha256"], base(it["name"])), {"name": it["name"], "sha256": it["sha256"], "size": it.get("size"),
                                                "first": where, "flow": s.get("flow"), "i": i})
            d["last_i"] = i
    for it in items:
        seen.setdefault((it["sha256"], base(it["name"])), {"name": it["name"], "sha256": it["sha256"], "size": it.get("size"),
                                                           "first": "ชิ้นที่ส่งมา", "flow": flow, "i": len(steps), "last_i": len(steps)})
    stage_rows, texts, extra, found = [], {}, [], {}
    for key, label, pat, need in STAGES:
        rx = re.compile("^" + pat.format(id=re.escape(fid)) + "$")
        cands = [d for d in seen.values() if rx.match(base(d["name"]))]
        # ฉบับที่ติดมากับชิ้นก่อน แล้วฉบับล่าสุดบนทาง (ไฟล์ที่ซ้ำใน ข้อเสนอเดิม/ เป็นไฟล์เดียวกัน)
        cands.sort(key=lambda d: (d["sha256"] not in own, -d["last_i"], d["name"].count("/")))
        found[key] = cands[0] if cands else None
    # ใบข่าวต้นทาง: หาจากเนื้อไฟล์ (เว็บไหนก็ได้ ชื่อไฟล์อะไรก็ได้) · ข่าวต้นทาง-*.md ก่อน แล้วไฟล์ที่ลงท้ายด้วยรหัสไฟล์ของสายนี้
    cards = [d for d in seen.values() if base(d["name"]).lower().endswith(".md") and not base(d["name"]).startswith("_")
             and card_link(text_of(d))]
    cards.sort(key=lambda d: (not base(d["name"]).startswith(V2_CARD), not base(d["name"]).endswith(f"-{fid}.md"),
                              base(d["name"]).startswith(NOT_CARD), d["sha256"] not in own, -d["last_i"], d["name"].count("/")))
    found[CARD[0]] = cards[0] if cards else None
    pack = "v2" if any(found[k] for k in V2_MARK) else "ทีม"
    for key, label, need in [CARD] + [(k, lab, need) for k, lab, _, need in STAGES]:
        d = found[key]
        text = None
        if d:
            text = text_of(d)
            if text is not None and d["sha256"] not in own and d["sha256"] not in have:
                extra.append((f"ทางเดิน/{base(d['name'])}", read(d)))
        texts[key] = text
        must = pack in need
        state = ("พบ" if text is not None else "พบแต่เปิดไม่ได้") if d else ("ขาด" if must else "ไม่มี (ไม่บังคับ)")
        stage_rows.append({"ขั้น": key, "ชื่อ": label, "สถานะ": state, "ต้องมี": must,
                           "ไฟล์": d["name"] if d else None, "sha256": d["sha256"] if d else None,
                           "เกิดที่สถานี": d["first"] if d else None, "ติดมากับชิ้น": bool(d and d["sha256"] in own)})
    # กิ่งที่ 5.2 สั่งค้นเอกสาร/วัดราคา แต่ไม่มีผล = ขาด (ไม่มีกิ่งแบบนั้น = ไม่บังคับ)
    chosen = texts.get("กิ่งที่เลือก") or ""
    for need_word, keys in (("ค้นเอกสาร", ("ผลกิ่ง", "ข้อเท็จจริงกิ่ง")), ("วัดราคา", ("ราคา", "ราคาjson"))):
        if need_word in chosen:
            for r in stage_rows:
                if r["ขั้น"] in keys and r["สถานะ"].startswith("ไม่มี"):
                    r["สถานะ"], r["ต้องมี"] = "ขาด", True
                    r["ชื่อ"] += f" (5.2 สั่ง{need_word})"
    # รหัสข่าว: _คัดข่าว ก่อน (สาย v2 · ห้ามคิดเอง) · ไม่มี = คิดจากลิงก์ในใบข่าว (สายทีม · ข้อยกเว้นของ QC) · ไม่มีทั้งคู่ = พักงาน
    if texts.get("คัดข่าว") is not None:
        name = base(found["คัดข่าว"]["name"])
        try:
            kd = json.loads(texts["คัดข่าว"])
        except ValueError:
            raise Held(f"{name} ไม่ใช่ JSON ที่อ่านได้ จึงไม่รู้รหัสข่าว")
        kd = kd if isinstance(kd, dict) else {}
        nid, link, bans = kd.get("ข่าว"), kd.get("ลิงก์ข่าว"), kd.get("ชื่อที่ห้ามเอ่ย")
        if not (isinstance(nid, str) and NEWS_ID.fullmatch(nid)):
            raise Held(f"ช่อง ข่าว ใน {name} ไม่ใช่รหัสข่าว 10 ตัวอักษร 0-9a-f (ได้ {nid!r}) · 4.1 เฝ้า 1 ต้องเป็นรุ่นที่คิดรหัสจากลิงก์")
        if not (isinstance(link, str) and link.startswith(("http://", "https://"))):
            raise Held(f"ช่อง ลิงก์ข่าว ใน {name} ไม่ใช่ลิงก์ (ได้ {link!r})")
        if not (isinstance(bans, list) and all(isinstance(b, str) for b in bans)):
            raise Held(f"ช่อง ชื่อที่ห้ามเอ่ย ใน {name} ต้องเป็นรายการข้อความ (ได้ {bans!r})")
        site, how = str(kd.get("เว็บต้นทาง") or ""), f"อ่านจาก {name}"
    elif texts.get(CARD[0]) is not None:
        link = card_link(texts[CARD[0]])
        nid = news_id(link)
        site, bans = card_banned(link, texts[CARD[0]])
        how = f"คิดจากลิงก์ในใบข่าว {base(found[CARD[0]]['name'])} (สูตรเดียวกับ 4.1 เฝ้า 1 · ชิ้นนี้ไม่มี _คัดข่าว)"
    else:
        raise Held("หาใบข่าวต้นทางไม่เจอบนเส้นทาง 🧭 (ไฟล์ .md ที่มีบรรทัด \"- ลิงก์ต้นทาง:\" และหัวข้อ \"## เนื้อข่าว\") "
                   f"และไม่มี _คัดข่าว-{fid}.json จึงไม่รู้รหัสข่าว · อาจเป็นเพราะทางถูกตัด (โรงงานก่อนหน้าไม่ได้เปิดให้ดู) "
                   "หรืองานของสถานีก่อนหน้าถูกลบไปแล้ว")
    bans = [b for b in dict.fromkeys(b.strip() for b in bans) if len(b) >= 3]
    ig = Ignore(frozenset(norm_num(x) for x in (fid, nid) if x.isdigit()),
                re.compile("|".join(re.escape(b) for b in sorted(bans, key=len, reverse=True)), re.I) if bans else None)
    art_it = pick_article(items, have)
    art_bytes = local_of(art_it, have).read_bytes()
    art = art_bytes.decode("utf-8", "replace").replace("\r\n", "\n")
    parts = article_parts(art)
    stage_rows.append({"ขั้น": "บทความ", "ชื่อ": "บทความ", "สถานะ": "พบ", "ต้องมี": True, "ไฟล์": art_it["name"],
                       "sha256": art_it["sha256"], "เกิดที่สถานี": next((s.get("label") for s in reversed(steps)
                                                                         if s.get("kind") == "box"), None),
                       "ติดมากับชิ้น": True})
    # ร่างแรก = บทความฉบับแรกบนทางที่ไม่ใช่ฉบับสุดท้าย (ร่างของนักเขียนก่อนเกลา/ก่อนรอบแก้) · ส่วน "ข้อที่ไม่ได้ใช้" อ่านจากร่างที่มีส่วนนี้
    versions = [d for d in sorted(seen.values(), key=lambda d: d["i"]) if is_article(d["name"])
                and ARTICLE.match(base(d["name"])).group(1) == fid and d["sha256"] != art_it["sha256"]]
    drafts = [(d, data) for d in versions if (data := read(d, limit=False)) is not None]
    if drafts:
        d0, data0 = drafts[0]
        texts["ร่างแรก"] = data0.decode("utf-8", "replace").replace("\r\n", "\n")
        extra.append((f"ทางเดิน/ร่างแรก-{nid}.md", data0))
        stage_rows.insert(len(stage_rows) - 1, {"ขั้น": "ร่างแรก", "ชื่อ": "ร่างแรกของนักเขียน (ก่อนเกลา/ก่อนรอบแก้)", "สถานะ": "พบ",
                          "ต้องมี": False, "ไฟล์": d0["name"], "sha256": d0["sha256"], "เกิดที่สถานี": d0["first"], "ติดมากับชิ้น": False})
    unused_src = next(((d, t) for d, t in ((d, x.decode("utf-8", "replace")) for d, x in drafts) if UNUSED_HEAD.search(t)), None)
    left_in = bool(UNUSED_HEAD.search(art))
    unused = {"ส่วนนี้หลุดในบทความ": left_in,
              "อ่านจาก": "บทความ" if left_in else (unused_src[0]["first"] if unused_src else None),
              "รายการ": unused_items(unused_section(art)[1] if left_in else unused_section(unused_src[1])[1] if unused_src else "")}
    # ลิงก์ในบทความเทียบกับลิงก์ในไฟล์ทุกไฟล์ของแพ็ก (ไฟล์ข้อความบนทาง ยกเว้นบทความทุกฉบับ)
    pack_texts = []
    art_shas = {art_it["sha256"], *(d["sha256"] for d in versions)}
    for d in seen.values():
        if d["sha256"] in art_shas or not re.search(r"\.(md|json|txt)$", d["name"]) or (d.get("size") or 0) > TEXT_MAX:
            continue
        if (t := text_of(d)) is not None:
            pack_texts.append(t)
    links = unknown_links(art, pack_texts)
    lane = lane_of(steps, flow, lanes, polishers, pack)
    # token ตามสถานีบนทาง (Server ให้มากับเส้นทาง: metrics.tokens ของงานแต่ละสถานี)
    per = [{"สถานี": s.get("label"), "โรงงาน": s.get("flow"), "รอบ": s.get("round"),
            "โทเคน": int((s.get("metrics") or {}).get("tokens") or 0),
            "วินาที": float((s.get("metrics") or {}).get("seconds") or 0)} for s in steps if s.get("kind") == "box"]
    by_flow: dict[str, int] = {}
    for p in per:
        by_flow[p["โรงงาน"] or "?"] = by_flow.get(p["โรงงาน"] or "?", 0) + p["โทเคน"]
    hidden = [s.get("from_flow") or s.get("flow") for s in steps if s.get("kind") == "cross" and (s.get("hidden") or not s.get("found"))]
    tokens = {"ทั้งทางที่เห็น": sum(p["โทเคน"] for p in per), "ตามโรงงาน": by_flow,
              "สถานีที่ไม่มีตัวเลข": [p["สถานี"] for p in per if not p["โทเคน"]][:20],
              "ต่อสถานี": per[:60],
              "หมายเหตุ": "นับเฉพาะสถานีบนทางของชิ้นนี้ (รวมกล่องที่ใช้ร่วมหลายสาย เช่น 0.1) · กล่องก๊อปวาง ChatGPT ไม่มีตัวเลข token"
                          + (f" · ทางถูกตัดที่ {', '.join(h for h in hidden if h)} จึงไม่เห็น token ก่อนหน้านั้น" if hidden else "")
                          + (" · ทางยาวเกินจนถูกตัด" if cut else "")}
    report = {
        "ข่าว": nid, "รหัสไฟล์": fid, "รหัสข่าวมาจาก": how, "ลิงก์ข่าว": link, "เว็บต้นทาง": site, "ชื่อที่ห้ามเอ่ย": bans,
        "สาย": lane["สาย"], "ชื่อสาย": lane["ชื่อ"], "ผ่านนักเกลา": lane["ผ่านนักเกลา"], "แพ็ก": pack,
        "โรงงาน": flow, "พาดหัว": parts["พาดหัว"],
        "บทความ": {"ไฟล์": art_it["name"], "sha256": art_it["sha256"], **{k: parts[k] for k in ("ตัวอักษร", "จำนวนคำโดยประมาณ")}},
        "ขั้น": stage_rows, "ขั้นที่ขาด": [r["ชื่อ"] for r in stage_rows if r["ต้องมี"] and r["สถานะ"] != "พบ"],
        "ข้อมูลใหม่": funnel(texts, art, pack, ig),  # บทความไม่รวมส่วนข้อที่ไม่ได้ใช้ (funnel ตัดเอง)
        "รหัสข้อเท็จจริง": trace_ids(texts, unused_section(art)[0], unused, ig) if pack == "v2" else {"มี": False, "เหตุ": "แพ็กแบบทีมไม่มีรหัสข้อเท็จจริง ใช้การเทียบตัวเลขและชื่อแทน"},
        "ชื่อสำนักข่าวหลุด": outlet_leaks(art, bans),
        "ข้อที่ไม่ได้ใช้": unused, "ลิงก์": links,
        "โทเคน": tokens, "จำนวนสถานี": (total or {}).get("stations"), "ทางถูกตัด": bool(cut),
    }
    report["สรุปสั้น"] = summary(report)
    return shrink(report), extra


def summary(r: dict) -> str:
    f = r["ข้อมูลใหม่"]
    # แพ็ก v2: ที่หายตัดสินจากรหัสข้อเท็จจริง (กองของ 6.2 บอกตรง ๆ ว่าตัดหรือไม่) · การเทียบคำของแพ็ก v2 นับคำอังกฤษในคำยก
    # และถ้อยคำที่ 6.2 เขียนใหม่เป็น "หายที่ บก.คัดหลักฐาน" ทั้งที่ไม่ได้ตัด (เทสต์ทั้งสาย ชุด G 4 ธ.ค. 2569)
    ids = r["รหัสข้อเท็จจริง"]
    lost = ids.get("หายที่") if ids.get("มี") else f["หายที่"]
    worst = max(lost.items(), key=lambda kv: kv[1])[0] if lost else "ไม่หาย"
    leaks = [x for x in r["ชื่อสำนักข่าวหลุด"] if x["ความแรง"] == "แน่"]
    s = (f"ข้อมูลใหม่ {f['ข้อมูลใหม่ที่ถึงบทความ']}/{f['ข้อมูลใหม่ทั้งหมด']} ถึงบทความ · หายมากสุดที่ {worst} · "
         f"ตัวเลขจากข่าวต้นทางในบทความ {f['ข่าวต้นทาง']['ตัวเลขในบทความ']}/{f['ข่าวต้นทาง']['ตัวเลขทั้งหมด']} · "
         f"ราว {r['บทความ']['จำนวนคำโดยประมาณ']} คำ · ชื่อสำนักข่าวหลุด {len(leaks)}")
    if r["รหัสข้อเท็จจริง"].get("มี"):
        t = r["รหัสข้อเท็จจริง"]
        s += f" · รหัส T/B/P ถึงบทความ {t['ข้อมูลใหม่ที่ถึงบทความ']}/{t['ข้อมูลใหม่ (T B P)']}"
    if r["ข้อที่ไม่ได้ใช้"]["ส่วนนี้หลุดในบทความ"]:
        s += " · ส่วน 'ข้อที่ไม่ได้ใช้' ยังอยู่ในบทความ (นักเกลาต้องตัด)"
    if r["ลิงก์"]["ไม่มีในแพ็ก"]:
        s += f" · ลิงก์ที่ไม่มีในแพ็ก {len(r['ลิงก์']['ไม่มีในแพ็ก'])}"
    if r["ขั้นที่ขาด"]:
        s += " · ขาด " + ", ".join(r["ขั้นที่ขาด"])
    return s


def shrink(r: dict) -> dict:
    """ให้ JSON เล็กกว่า 64 KB: ตัดรายการยาวลงทีละครึ่งจนพอ"""
    lists = [(r["ข้อมูลใหม่"], "รายการ"), (r["รหัสข้อเท็จจริง"], "รายการ"), (r["โทเคน"], "ต่อสถานี")]
    while len(json.dumps(r, ensure_ascii=False).encode("utf-8")) > JSON_MAX:
        longest = max(lists, key=lambda x: len(x[0].get(x[1]) or []))
        n = len(longest[0].get(longest[1]) or [])
        if n <= 5:
            break
        longest[0][longest[1]] = longest[0][longest[1]][: n // 2]
        longest[0]["ตัดรายการเหลือ"] = n // 2
    return r


def held_name(items: list[dict], have: dict[str, list[Path]], fid: str = "") -> str:
    """ชื่อโฟลเดอร์ของชิ้นที่พักงาน: รหัสข่าวจาก _คัดข่าว หรือใบข่าวที่ติดมากับชิ้น · ไม่มี = "ไม่ทราบรหัส" (ไม่เดาจากชื่อไฟล์)"""
    for it in items:
        f = local_of(it, have)
        if not f:
            continue
        text = f.read_bytes().decode("utf-8", "replace")
        if base(it["name"]).startswith("_คัดข่าว-") and base(it["name"]).endswith(".json"):
            try:
                nid = json.loads(text).get("ข่าว")
            except (ValueError, AttributeError):
                nid = None
            if isinstance(nid, str) and NEWS_ID.fullmatch(nid):
                return nid
        elif (link := card_link(text)):
            return news_id(link)
    return "ไม่ทราบรหัส" + (f"-{fid}" if fid else "")


def main(fetch=ask, in_dir: Path | None = None, out_dir: Path | None = None) -> list[Path]:
    got = json.loads(fetch())
    flow = got.get("flow") or ""
    lanes, polishers = load_lanes()
    in_dir = in_dir or Path(os.environ["ANVIL_IN"])
    out_dir = out_dir or Path(os.environ["ANVIL_OUT"])
    have = index_inputs(in_dir)
    groups: dict[str, dict] = {}
    held: list[tuple[str, list[dict], str]] = []
    for pc in got.get("pieces") or []:
        if pc.get("missing"):
            continue
        items = list(pc.get("items") or [])
        art = pick_article(items, have)
        if art is None:
            held.append((held_name(items, have), items,
                         "ชิ้นนี้ไม่มีบทความ (ไฟล์ชื่อ <รหัส>.md หรือ บทความ/<รหัส>.md) จึงตรวจไม่ได้ · "
                         "อาจเป็นใบประเมินที่กล่องก่อนหน้าแยกส่งมาเป็นอีกชิ้น ไฟล์ที่ได้รับ: "
                         + ", ".join(it["name"] for it in items[:12])))
            continue
        fid = ARTICLE.match(base(art["name"])).group(1)
        steps = pc.get("steps") or []
        if not any(s.get("kind") == "box" for s in steps) and any(s.get("kind") == "start" and s.get("gate") for s in steps):
            # คำตอบที่คนวางในเกต 📝 วางคำตอบ ก่อน ANVIL ข้อ 258 (4 ธ.ค. 2569) ไม่ได้จดว่ามาจากชิ้นไหน เส้นทาง 🧭 จึงจบที่เกตนั้น
            # ไม่รู้ว่ามาจากสายไหน แพ็กไหน · ตรวจต่อจะได้รายงานที่ผิด (ทุกขั้นขาด ลิงก์ไม่มีในแพ็ก) จึงพักงานพร้อมเหตุผล (ชุด G 4 ธ.ค. 2569)
            # คำตอบที่วางหลังข้อ 258 มีขั้น "paste" แล้วเดินต่อถึงกล่อง 📋 และขั้นก่อนหน้า จึงไม่เข้าทางนี้
            gate = next(s.get("gate") for s in steps if s.get("kind") == "start" and s.get("gate"))
            held.append((held_name(items, have, fid), items, f"เส้นทาง 🧭 ของบทความนี้จบที่เกต {gate}: คำตอบนี้วางก่อน Server รุ่นที่จดว่าคำตอบมาจากชิ้นไหน "
                                     "(ANVIL ข้อ 258) จึงไม่รู้ว่ามาจากแพ็กผลเจาะไหน ตรวจครบไม่ได้ · "
                                     "คำตอบที่วางหลังเปิด Server รุ่นใหม่ตรวจได้ตามปกติ"))
            continue
        g = groups.setdefault(fid + "|" + str(len(groups)), {"fid": fid, "items": [], "steps": pc.get("steps") or [],
                                                             "total": pc.get("total"), "cut": pc.get("cut")})
        g["items"] += [it for it in items if it not in g["items"]]
    written = []
    used_folders: set[str] = set()
    for g in groups.values():
        try:
            report, extra = check_one(g["fid"], g["items"], g["steps"], g["total"], g["cut"], flow, fetch, have, lanes, polishers)
        except Held as e:
            held.append((held_name(g["items"], have, g["fid"]), g["items"], e.args[0]))
            continue
        nid = report["ข่าว"]
        folder = nid if nid not in used_folders else f"{nid}-{report['สาย']}"
        used_folders.add(folder)
        d = out_dir / OUT_PORT / folder
        copy_items(g["items"], have, d)
        for name, data in extra:
            (d / name).parent.mkdir(parents=True, exist_ok=True)
            (d / name).write_bytes(data)
        f = d / UNSAFE.sub("-", f"_QCครบ-{nid}-{report['สาย']}.json")
        f.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        written.append(f)
        print("ตรวจครบ:", f.name, "·", report["สรุปสั้น"])
    for nid, items, why in held:
        folder = UNSAFE.sub("-", nid)
        folder = folder if folder not in used_folders else f"{folder}-{len(used_folders)}"
        used_folders.add(folder)
        d = out_dir / HOLD_PORT / folder
        copy_items(items, have, d)
        (d / f"พักงาน-QC-{nid}.md").write_text(f"# พักงาน — 8.1 ตรวจครบ — ข่าว {nid}\n\n{why}\n", encoding="utf-8")
        written.append(d)
        print("พักงาน:", nid, "·", why[:200])
    if not written:
        sys.exit("ไม่มีชิ้นงานที่อ่านเส้นทางได้ (ชิ้นที่ได้รับถูกลบไปแล้วทั้งหมด)")
    return written


def copy_items(items: list[dict], have: dict[str, list[Path]], d: Path) -> None:
    """ไฟล์ที่ได้รับ → โฟลเดอร์ของชิ้น ตรงทุกไบต์ ชื่อเดิม (รวมโฟลเดอร์ย่อย)"""
    for it in items:
        src = local_of(it, have)
        if src is None:
            sys.exit(f"หาไฟล์ที่ได้รับไม่เจอในเครื่อง: {it['name']} (sha256 {it.get('sha256')})")
        dest = d.joinpath(*[UNSAFE.sub("_", p) for p in it["name"].replace("\\", "/").split("/") if p])
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)


if __name__ == "__main__":
    main()
