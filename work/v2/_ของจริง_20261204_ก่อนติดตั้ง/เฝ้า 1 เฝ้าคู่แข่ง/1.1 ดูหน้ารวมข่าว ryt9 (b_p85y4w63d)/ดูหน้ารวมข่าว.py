"""ดูหน้ารวมข่าว ryt9: จดรายการข่าวอินโฟเควสท์ (ลิงก์ หัวข้อ หมวด วันที่ เวลา) จากหน้ารวมข่าว https://www.ryt9.com/s/iq
และหน้าข่าวล่าสุดของหมวดต่างประเทศ เศรษฐกิจ หุ้น-การเงิน เฉพาะข่าวที่ลงวันนี้และเมื่อวาน (เวลาไทย) ไม่เข้าไปอ่านข่าวไหนเลย
· กล่องจองคิวถัดไปแจกข่าวทีละข่าว

คุณTop 29 พ.ย. 2569: "มันยังมีข่าวในหน้านี้ ryt9.com/world /economy /stock ที่มันเพิ่งลงวันที่ 27 28 ไว้อยู่ ทำไมไม่ดูให้ครบ
… ต้องเชคด้วยนะว่า หัวข้อข่าวมันเขียนเหมือนกันไหม" · "ให้มันรู้ว่าให้ดูข่าววันนี้ แล้วถอยไปอีก 3 วัน ถ้าเจอก็เอาออกมา"
  คุณTop 2 ธ.ค. 2569: "อยากให้เอาตรงถอยหลังไปอีก 3 วันออก เราจะเอาแค่ข่าววันนี้" แล้ว (หลังเที่ยงคืน วันนี้มีแค่ 2 ข่าว) "เอาเป็นวันนี้ และเมื่อวานละกัน" → DAYS_BACK = 1
· หน้ารวมข่าว: หน้าเดียว (20 ข่าวล่าสุดของทุกหมวด แบบเดิม)
· หมวด: หน้า <หมวด>-latest (30 ข่าว) แล้วตามลิงก์ "ข่าว… ก่อน <วันเวลา>" ท้ายหน้า ไปจนกว่าข่าวเก่ากว่าวันตัด หรือครบ MAX_PAGES
· เก็บเฉพาะข่าวอินโฟเควสท์ (/s/iq/<เลข>) เพราะกล่อง 1.4 ทำใบข่าว อ่านแบบนี้ · ข่าวประชาสัมพันธ์ ThaiPR.net (/s/prg/) นับไว้ ไม่ใส่
· ข่าวซ้ำในรายการ: ลิงก์เดียวกัน หรือหัวข้อเดียวกันทุกตัวอักษรในวันเดียวกัน (ไม่นับช่องว่างและเครื่องหมาย) เก็บข่าวที่ลงก่อนไว้ตัวเดียว
  คุณTop 1 ธ.ค. 2569 ("รายงานหุ้น NVDR ประจำวันที่ 27 พ.ย." กับ "…30 พ.ย." ถูกนับว่าซ้ำ): "แบบนี้มันไม่ถือว่าซ้ำดิ
  มันรายงานประจำวันอะ" → หัวข้อคล้ายกันแต่คนละวัน = คนละข่าว (คอลัมน์ประจำวันลงหัวข้อเดิมทุกวัน บางคอลัมน์ไม่มีวันที่ในหัวข้อเลย
  เช่น "World Today: สรุปข่าวต่างประเทศวันนี้" จึงดูวันที่ลงของข่าว ไม่ใช่วันที่ในหัวข้อ)
  ไม่ใช้ "คล้ายกัน 85%" แล้ว (คุณTop 1 ธ.ค. 2569 "นับแยกด้วย"): หัวข้อในวันเดียวกันที่ต่างกันแค่คำเดียวเป็นคนละรายงาน
  เช่น กลยุทธ์การลงทุน รอบเช้า/รอบบ่าย · US/G7 Economic Calendar · BIG LOT เช้านี้/วันนี้ · สรุปรายกลุ่ม (SET)/(SET+MAI)
  ข่าวเดียวกันที่ลงใหม่ต่างกันแค่ช่องว่าง ("…ไซด์เวย์ รอปัจจัยใหม่…" กับ "…ไซด์เวย์รอปัจจัยใหม่…" 12860472/12860484)
  เก็บข่าวที่ลงก่อน (เดิม 29 พ.ย. เก็บข่าวที่ใหม่กว่า): ฉบับที่ลงก่อนอาจถูกจองคิวไปแล้วในรอบก่อน ถ้าส่งฉบับใหม่กว่าเข้าคิว
  ข่าวเดียวกันจะถูกทำสองครั้ง เพราะ 1.3 เช็กซ้ำ เทียบหัวข้อแบบคล้ายกันข้ามวันไม่ได้ (ถังจำเทียบทีละช่อง ไม่มี "คล้ายกันและวันเดียวกัน")
· ช่อง "หัวข้อกับวัน" (วันที่ลง · หัวข้อที่ตัดช่องว่างและเครื่องหมายออก) ให้ 1.3 เช็กซ้ำ เทียบแบบตรงกันทุกตัว
  หัวข้อเดียวกันในวันเดียวกัน = ซ้ำ · คนละวัน หรือต่างกันแม้คำเดียว = ใหม่
· เรียงข่าวใหม่ก่อน (เลขข่าวมากก่อน) · หน้าไหนเปิดไม่ได้ จดไว้แล้วดูหน้าอื่นต่อ · เปิดไม่ได้เลยสักหน้า = พักงาน

ทำไมเป็น python ไม่ใช่ AI: โหมด AI คิดอย่างเดียว เห็นหน้าเว็บเป็นข้อความ ไม่เห็นลิงก์ของแต่ละข่าว และโหมด Agent ปกติ
บนเครื่อง Windows ออกเน็ตจากคำสั่งไม่ได้ (Codex กันไว้) สคริปต์นี้เปิดแต่ละหน้าครั้งเดียว ไม่ลองซ้ำ"""
import html
import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import unicodedata

OVERVIEW = "https://www.ryt9.com/s/iq"
SECTIONS = {"world": "ต่างประเทศ", "economy": "เศรษฐกิจ", "stock": "หุ้น-การเงิน"}
DAYS_BACK = 1  # วันนี้และเมื่อวาน (คุณTop 2 ธ.ค. 2569 · เดิม 3)
MAX_PAGES = 8  # ต่อหมวด (30 ข่าวต่อหน้า) กันวนไม่จบถ้าหน้าเว็บเปลี่ยน
OUT = Path(os.environ.get("ANVIL_OUT", "out"))
LIST, PARK = OUT / "รายการข่าว", OUT / "พักงาน"
TH = timezone(timedelta(hours=7))
NOW = datetime.now(TH)
CUT = NOW.date() - timedelta(days=DAYS_BACK)
MONTHS = {m: i for i, m in enumerate(["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."], 1)}
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
           "Accept": "text/html,application/xhtml+xml", "Accept-Language": "th,en;q=0.8"}


def text(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", s)).split())


def fetch(url):
    """(page, "") or ("", why it could not be opened)"""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
            return r.read().decode("utf-8", "replace"), ""
    except urllib.error.HTTPError as e:
        return "", f"เว็บตอบรหัส HTTP {e.code}"
    except Exception as e:  # noqa: BLE001 - network down, timeout …: say what happened, no retry
        return "", f"เปิดหน้าไม่ได้ ({type(e).__name__}: {e})"


def day_of(s):
    """The date and time a list shows: "28 พ.ย." (this year, or last year for a later month) · "09:15 น." = today."""
    t = re.search(r"(\d{1,2}):(\d{2})\s*น\.", s)
    m = re.search(r"(\d{1,2})\s*(" + "|".join(re.escape(k) for k in MONTHS) + r")\s*(\d{4})?", s)
    if m:
        mon, d = MONTHS[m.group(2)], int(m.group(1))
        y = int(m.group(3)) - 543 if m.group(3) and int(m.group(3)) > 2400 else int(m.group(3)) if m.group(3) else \
            NOW.year - (1 if mon > NOW.month else 0)
        try:
            return date(y, mon, d), t.group(0).replace(" ", "") if t else ""
        except ValueError:
            return None, ""
    if t:
        return NOW.date(), t.group(0).replace(" ", "")
    return None, ""


def items(page, where):
    """the news blocks of a list page: [{url, id, title, หมวด, วันที่, เวลา, หน้า}] · ThaiPR.net counted apart"""
    out, pr = [], 0
    for chunk in re.split(r'(?=<div[^>]*class="[^"]*\bblock list-block\b)', page)[1:]:
        a = re.search(r'<a[^>]*href="(https://www\.ryt9\.com/s/([a-z0-9]+)/(\d+))"[^>]*class="[^"]*\blist-title\b[^"]*"[^>]*>(.*?)</a>', chunk, re.S) \
            or re.search(r'<a[^>]*class="[^"]*\blist-title\b[^"]*"[^>]*href="(https://www\.ryt9\.com/s/([a-z0-9]+)/(\d+))"[^>]*>(.*?)</a>', chunk, re.S)
        if not a:
            continue
        if a.group(2) != "iq":
            pr += 1
            continue
        tag = re.search(r'<span[^>]*class="[^"]*\btag\b[^"]*"[^>]*>(.*?)</span>', chunk, re.S)
        when = re.search(r'<span[^>]*class="[^"]*\bdate-time\b[^"]*"[^>]*>(.*?)</span>', chunk, re.S)
        d, t = day_of(text(when.group(1))) if when else (None, "")
        title, day = text(a.group(4)) or "ไม่พบข้อมูล", d.isoformat() if d else "ไม่พบข้อมูล"
        out.append({"url": a.group(1), "id": int(a.group(3)), "title": title,
                    "หมวด": text(tag.group(1)) if tag and text(tag.group(1)) else "ไม่พบข้อมูล",
                    "วันที่": day, "เวลา": t or "ไม่พบข้อมูล", "หน้า": where, "หัวข้อกับวัน": f"{day} · {norm(title)}"})
    return out, pr


def norm(s):
    """the title without spaces and marks (punctuation, symbols): Thai vowels and tone marks stay, they make the word"""
    return "".join(ch for ch in unicodedata.normalize("NFC", s.lower()) if unicodedata.category(ch)[0] not in "PSZ")


found, opened, problems, pr_skipped = [], [], [], 0
page, why = fetch(OVERVIEW)
if why:
    problems.append(f"{OVERVIEW}: {why}")
else:
    got, pr = items(page, "หน้ารวมข่าว")
    found += got; pr_skipped += pr; opened.append(f"{OVERVIEW} ({len(got)} ข่าว)")
for sec, label in SECTIONS.items():
    url, pages = f"https://www.ryt9.com/{sec}-latest", 0
    while url and pages < MAX_PAGES:
        page, why = fetch(url)
        pages += 1
        if why:
            problems.append(f"{url}: {why}")
            break
        got, pr = items(page, label)
        if not got and not pr:
            problems.append(f"{url}: เปิดได้ ({len(page)} ตัวอักษร) แต่ไม่พบรายการข่าว หน้าเว็บอาจเปลี่ยนแบบ")
            break
        found += got; pr_skipped += pr; opened.append(f"{url} ({len(got)} ข่าว)")
        days = [date.fromisoformat(n["วันที่"]) for n in got if n["วันที่"] != "ไม่พบข้อมูล"]
        older = re.search(rf'<a[^>]*href="(https://www\.ryt9\.com/{sec}/\d{{8}}T\d{{6}})"', page)
        url = older.group(1) if older and days and min(days) >= CUT else None
    else:
        if url:
            problems.append(f"{label}: ครบ {MAX_PAGES} หน้าแล้ว ยังไม่ถึงวันที่ {CUT.isoformat()} จึงหยุดดู")

if not opened:
    PARK.mkdir(parents=True, exist_ok=True)
    (PARK / "ryt9-เปิดไม่ได้.md").write_text(
        f"# พักงาน — ดูหน้ารวมข่าว ryt9\n\n- ดูเมื่อ: {NOW:%Y-%m-%d %H:%M} (เวลาไทย)\n- เหตุผล: เปิดไม่ได้สักหน้า\n"
        + "".join(f"- {p}\n" for p in problems), encoding="utf-8")
    raise SystemExit(0)

news, dropped_old, dup_url, dup_title, keys, seen = [], 0, 0, [], [], set()
for n in sorted(found, key=lambda n: n["id"]):  # oldest first: the one put out first of two alike stays (see the top)
    if n["url"] in seen:  # the same news on two pages (หน้ารวมข่าว and its section): once
        dup_url += 1
        continue
    seen.add(n["url"])
    if n["วันที่"] != "ไม่พบข้อมูล" and date.fromisoformat(n["วันที่"]) < CUT:
        dropped_old += 1
        continue
    t = norm(n["title"])
    like = next((k for k, kt in zip(news, keys) if t and kt == t and k["วันที่"] == n["วันที่"]), None)
    if like:
        dup_title.append(f"{n['title']} — {n['url']} (เหมือน {like['url']})")
        continue
    news.append(n); keys.append(t)
news.sort(key=lambda n: -n["id"])  # the list goes out newest first: 1.2 จองคิว takes from the top
for n in news:
    del n["id"]

if not news:
    PARK.mkdir(parents=True, exist_ok=True)
    (PARK / "ryt9-ไม่มีข่าวในช่วงวัน.md").write_text(
        f"# พักงาน — ดูหน้ารวมข่าว ryt9\n\n- ดูเมื่อ: {NOW:%Y-%m-%d %H:%M} (เวลาไทย)\n"
        f"- เหตุผล: ไม่พบข่าวอินโฟเควสท์ของวันนี้และเมื่อวาน ({CUT.isoformat()} ถึง {NOW.date().isoformat()})\n" + "".join(f"- {p}\n" for p in problems), encoding="utf-8")
    raise SystemExit(0)
LIST.mkdir(parents=True, exist_ok=True)
lines = ["# รายการข่าว RYT9 (อินโฟเควสท์)", "", f"- ดูเมื่อ: {NOW:%Y-%m-%d %H:%M} (เวลาไทย)",
         f"- ช่วงข่าว: {CUT.isoformat()} ถึง {NOW.date().isoformat()} (วันนี้และเมื่อวาน)",
         f"- หน้าที่เปิด: {len(opened)} หน้า", *[f"  - {o}" for o in opened],
         f"- จำนวนข่าว: {len(news)} (ตัดข่าวก่อนเมื่อวาน {dropped_old} · ลิงก์ซ้ำ {dup_url} · หัวข้อเหมือนกัน {len(dup_title)} · "
         f"ข่าวประชาสัมพันธ์ ThaiPR.net ไม่ใส่ {pr_skipped})",
         *([f"- หน้าที่มีปัญหา: {len(problems)}", *[f"  - {p}" for p in problems]] if problems else []), ""]
lines += [f"{i}. {n['วันที่']} {n['เวลา']} · {n['หมวด']} · {n['title']} — {n['url']}" for i, n in enumerate(news, 1)]
if dup_title:
    lines += ["", "## หัวข้อเหมือนกัน (ไม่ใส่ในรายการ)", "", *[f"- {d}" for d in dup_title]]
(LIST / "ryt9-รายการข่าว.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
(LIST / "ryt9-รายการข่าว.md.values.json").write_text(json.dumps({"ข่าว": news}, ensure_ascii=False), encoding="utf-8")
