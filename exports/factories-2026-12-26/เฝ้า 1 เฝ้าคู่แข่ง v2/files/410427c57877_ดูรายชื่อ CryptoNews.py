"""ดูรายชื่อข่าว CryptoNews: จดรายการข่าว (ลิงก์ หัวข้อ หมวด วันที่ เวลา) เฉพาะข่าวที่ลงวันนี้และเมื่อวาน (เวลาไทย) ไม่เข้าไปอ่านข่าวไหนเลย
· เกตจองคิวถัดไปแจกข่าวทีละข่าว · ทำแบบกล่อง 1.1 ดูหน้ารวมข่าว ryt9 ทุกข้อ ต่างแค่แหล่งข่าว (คุณTop 13 ธ.ค. 2569 "ทำแบบ ryt9 นี่ละ
แต่จะเป็นกรุ๊ป BBC กรุ๊ป AP กรุ๊ป XXX แยกไป") · วิธีอ่านรายชื่อของ 7 เว็บมาจากกล่อง 6.1 ของคุณBig (8 ธ.ค. 2569)

· แหล่ง: ฟีดทางการ: ธุรกิจ หน้าหนึ่ง โลก
· ข้ามหน้าที่ไม่ใช่ข่าวปกติตั้งแต่ลิงก์ (รายงานสด วิดีโอ เสียง …) นับไว้ ไม่ใส่
· ข่าวซ้ำในรายการ: ลิงก์เดียวกัน หรือหัวข้อเดียวกันทุกตัวอักษรในวันเดียวกัน (ไม่นับช่องว่างและเครื่องหมาย) เก็บข่าวที่ลงก่อน
· ช่อง "หัวข้อกับวัน" ให้เกตเช็กซ้ำเทียบแบบตรงกันทุกตัว · เรียงข่าวใหม่ก่อน
· ข่าวเดียวกันอยู่หลายหมวด = นับครั้งเดียว · หน้าไหนเปิดไม่ได้ จดไว้แล้วดูหน้าอื่นต่อ · เปิดไม่ได้สักหน้า = พักงาน · เปิดหน้าละครั้งเดียว ไม่ลองซ้ำ ไม่หาทางเลี่ยงถ้าเว็บกัน
· ไม่มีข่าวใหม่ = พักงาน: Note "ข่าว CryptoNews ที่ส่งในรายการแล้ว" (แปะแบบ code_rw) จดลิงก์ที่เคยส่งรายการไปแล้ว ไม่มีลิงก์ใหม่เลย = ไม่ส่งรายการ
  มีลิงก์ใหม่อย่างน้อย 1 = ส่งรายการเต็ม (เกตเก็บรายชื่อแบบแทนของเดิม) · ไม่มี Note ที่แก้ได้ = งานพัง (ไม่เดาว่าใหม่)

ไฟล์นี้สร้างจากแม่แบบ work/เฝ้า1_กรุ๊ปรายเว็บ_14ธค/แม่แบบ/ ส่วนที่ต่างกันต่อเว็บอยู่ในช่วง "ของเว็บนี้" """
import html
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

SLUG, NAME = "cryptonews", "CryptoNews"
DAYS_BACK = 1  # วันนี้และเมื่อวาน (เหมือน ryt9)
OUT = Path(os.environ.get("ANVIL_OUT", "out"))
LIST, PARK = OUT / "รายการข่าว", OUT / "พักงาน"
SENT_NOTE = "ข่าว CryptoNews ที่ส่งในรายการแล้ว"
SENT_HEAD = (f"# {SENT_NOTE}\n\nกล่องดูรายชื่อข่าว {NAME} เขียนเอง (สคริปต์อ่าน AI ไม่เห็น) · รอบไหนไม่มีลิงก์นอกจากที่จดไว้ = "
             "ลงพักงาน ไม่ส่งรายการ · บรรทัดละข่าว: วันที่ลงข่าว ลิงก์ · บรรทัดที่เก่ากว่าเมื่อวานลบเอง · ล้างให้ว่าง = รอบหน้าส่งรายการเต็มอีกครั้ง\n")
SENT_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}|ไม่พบข้อมูล) (https://\S+)$")
TRACKING = re.compile(r"^(?:utm_.+|at_medium|at_campaign|mod)$", re.I)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
           "Accept": "application/rss+xml,application/xml,text/xml,text/html;q=0.9,*/*;q=0.8", "Accept-Language": "en,th;q=0.8"}
TH = timezone(timedelta(hours=7))
NOW = datetime.now(TH)
CUT = NOW.date() - timedelta(days=DAYS_BACK)

for _s in (sys.stdout, sys.stderr):  # the Windows console is cp874: a title with £ € ’ would crash the print
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def sent_note():
    """(path of the Note, {url: day}) · refuses when the box has no editable Note of that name (no guessing what is new)"""
    pj_path = OUT.parent / "ports.json"
    pj = json.loads(pj_path.read_text(encoding="utf-8-sig")) if pj_path.is_file() else {}
    n = (pj.get("notes") or {}).get(SENT_NOTE)
    if not isinstance(n, dict) or not n.get("file") or not n.get("editable"):
        raise SystemExit(f'กล่องนี้ต้องแปะ Note "{SENT_NOTE}" แบบโปรแกรมอ่าน/เขียน (code_rw) ไว้จดข่าวที่ส่งในรายการแล้ว · ยังไม่ได้แปะ จึงไม่ทำ')
    path = OUT.parent / n["file"]
    lines = (SENT_LINE.match(x.strip()) for x in path.read_text(encoding="utf-8-sig").splitlines())
    return path, {m.group(2): m.group(1) for m in lines if m}


def write_sent(path, seen):
    """the Note again: the head, then one line per link (newest day first), only today and yesterday · undated kept
    only while the list still shows it (the caller passes those in `seen`)"""
    keep = sorted(((d, u) for u, d in seen.items() if d == "ไม่พบข้อมูล" or date.fromisoformat(d) >= CUT), reverse=True)
    path.write_text(SENT_HEAD + "\n" + "".join(f"{d} {u}\n" for d, u in keep), encoding="utf-8")


def text(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", s or "")).replace("\xa0", " ").split())


def norm(s):
    """the title without spaces and marks (punctuation, symbols)"""
    return "".join(ch for ch in unicodedata.normalize("NFC", s.lower()) if unicodedata.category(ch)[0] not in "PSZ")


def clean_url(u):
    """known tracking parameters out, the rest of the link as it is (one news = one link in the queue)"""
    p = urlsplit(u)
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not TRACKING.match(k)]), ""))


def fetch(url):
    """(page, "") or ("", why it could not be opened)"""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
            return r.read().decode("utf-8", "replace"), ""
    except urllib.error.HTTPError as e:
        return "", f"เว็บตอบรหัส HTTP {e.code}" + (" (เว็บจำกัดการเปิดถี่หรือกันโปรแกรม)" if e.code in (403, 429) else "")
    except Exception as e:  # noqa: BLE001 - network down, timeout …: say what happened, no retry
        return "", f"เปิดหน้าไม่ได้ ({type(e).__name__}: {e})"


def when(raw):
    """(day, "HH:MM") in Thai time from an RSS date or an ISO time with its zone · (None, "") when it says neither"""
    raw = (raw or "").strip()
    try:
        t = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        try:
            t = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None, ""
    if t.tzinfo is None:
        return None, ""
    t = t.astimezone(TH)
    return t.date(), t.strftime("%H:%M")


# ---- ของเว็บนี้ ------------------------------------------------------------------------------------------------------
TITLE_SKIP = r""  # ค่าตั้งต้น: ไม่ข้ามหัวข่าวไหน (CryptoNews ตั้งค่าเอง ดูหัวข้อ 6)


def items_rss(page):
    """RSS 2.0 หรือ RDF (RSS 1.0 แบบ DW: แท็กมี namespace และเวลาอยู่ใน <dc:date>) · ไม่ใช่ฟีด = ValueError"""
    try:
        root = ET.fromstring(page.encode("utf-8"))
    except ET.ParseError as e:
        raise ValueError(f"ไม่ใช่ฟีด XML ที่อ่านได้ ({e})") from None
    local = lambda e: e.tag.rsplit("}", 1)[-1]  # noqa: E731
    out = []
    for it in (e for e in root.iter() if local(e) == "item"):
        f = {}
        for c in it:
            f.setdefault(local(c), c.text or "")  # ตัวแรกของแต่ละแท็ก: link, title, pubDate / dc:date
        link, title = f.get("link", "").strip(), text(f.get("title"))
        if not link.startswith("https://") or not title:
            continue
        d, t = when(f.get("pubDate") or f.get("date"))
        cats = [text(c.text) for c in it if local(c) in ("category", "subject") and text(c.text)]
        out.append({"url": link, "title": title, "หมวด": ", ".join(cats[:3]), "day": d, "เวลา": t,
                    "ข้าม": bool(TITLE_SKIP and re.search(TITLE_SKIP, title, re.I))})
    return out


def items_nextdata(page):
    """เว็บเครือเนชั่น (The Nation, ฐานเศรษฐกิจ, กรุงเทพธุรกิจ) ไม่มีฟีด แต่ในหน้ามี JSON __NEXT_DATA__ ที่บอกทุกข่าว
    เป็น {title, link, published_at, subCategory}"""
    hit = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not hit:
        raise ValueError("ไม่พบข้อมูล __NEXT_DATA__ ในหน้า หน้าเว็บอาจเปลี่ยนแบบ")
    base = re.match(r"https://[^/]+", next(iter(PAGES))).group(0)
    found, seen, out = [], set(), []

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("link"), str) and x.get("title") and x.get("published_at"):
                found.append(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(json.loads(hit.group(1)))
    for x in found:
        url = base + x["link"] if x["link"].startswith("/") else x["link"]
        if url in seen:
            continue
        seen.add(url)
        d, t = when(x["published_at"])
        sub = x.get("subCategory") or {}
        out.append({"url": url, "title": text(x["title"]), "หมวด": (sub.get("th") if isinstance(sub, dict) else "") or "",
                    "day": d, "เวลา": t})
    return out


def items_morningstar(page):
    """ลิงก์ /news/<แหล่ง>/<YYYYMMDD…>/<slug> · วันที่อยู่ในลิงก์ ไม่มีเวลา · หัวข้อ = ข้อความลิงก์ที่ยาวที่สุดของข่าวเดียวกัน"""
    best = {}
    for h in re.finditer(r'<a\b[^>]*href="(/news/([a-z-]+)/(\d{4})(\d{2})(\d{2})[^/"]*/[^"#?]+)"[^>]*>(.*?)</a>', page, re.S):
        t = text(h.group(6))
        was = best.get(h.group(1), (None, ""))
        best[h.group(1)] = (date(*map(int, h.group(3, 4, 5))), t if len(t) > len(was[1]) else was[1])
    return [{"url": "https://www.morningstar.com" + p, "title": t, "หมวด": "", "day": d, "เวลา": ""} for p, (d, t) in best.items() if t]


def items_goldorg(page):
    """การ์ดบทความ <article class="m-blog-card"> · ลิงก์มีแค่ปีกับเดือน วันที่จึงคิดจาก "Posted N minutes/hours/days/weeks/months ago"
    (เอาหน่วยแรก เช่น "3 days 10 hours ago" = 3 วัน)"""
    out = []
    for card in re.findall(r'<article class="m-blog-card">(.*?)</article>', page, re.S):
        h = re.search(r'href="(/goldhub/gold-focus/\d{4}/\d{2}/[^"]+)"[^>]*class="m-blog-card__copy"[^>]*>\s*<h3[^>]*>(.*?)</h3>', card, re.S)
        if not h:
            continue
        ago = re.search(r"Posted\s+(\d+|an?|one)\s+(minute|hour|day|week|month)s?\b", card)
        day = None
        if ago:
            n = 1 if ago.group(1) in ("a", "an", "one") else int(ago.group(1))
            day = (NOW - (timedelta(days=30 * n) if ago.group(2) == "month" else timedelta(**{ago.group(2) + "s": n}))).date()
        out.append({"url": "https://www.gold.org" + h.group(1), "title": text(h.group(2)), "หมวด": "", "day": day, "เวลา": ""})
    return out

PAGES = {"https://cryptonews.com/news/feed/": "ข่าว"}
NOT_NEWS = r"/(?:press-releases|sponsored|price-predictions?|cryptocurrency)/"
TITLE_SKIP = r"\bAI Predicts\b|\bPredicts a Monster\b"  # หัวข่าวแบบนี้ไม่ใส่รายการ (นับเป็น "ไม่ใช่ข่าวปกติ")
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
# ----------------------------------------------------------------------------------------------------------------------


def park(name, why, problems):
    PARK.mkdir(parents=True, exist_ok=True)
    (PARK / f"cryptonews-{name}.md").write_text(
        f"# พักงาน — ดูรายชื่อข่าว {NAME}: {name}\n\n- ดูเมื่อ: {NOW:%Y-%m-%d %H:%M} (เวลาไทย)\n- เหตุผล: {why}\n"
        + "".join(f"- {p}\n" for p in problems), encoding="utf-8")
    print(f"{NAME}: {name} → พักงาน")


def main():
    note_path, sent = sent_note()  # first: no Note = nothing fetched
    found, opened, problems, skipped = [], [], [], 0
    for url, section in PAGES.items():
        page, why = fetch(url)
        if not why:
            try:
                got = items(page)
                why = "" if got else f"เปิดได้ ({len(page)} ตัวอักษร) แต่ไม่พบรายการข่าว หน้าเว็บอาจเปลี่ยนแบบ"
            except ValueError as e:
                why = str(e)
        if why:
            problems.append(f"{url}: {why}")
            continue
        n = 0
        for it in got:  # {url, title, หมวด, day, เวลา}
            it["url"] = clean_url(it["url"])
            if re.search(NOT_NEWS, it["url"]) or it.get("ข้าม"):
                skipped += 1
                continue
            it["หมวด"] = it["หมวด"] or section
            found.append(it)
            n += 1
        opened.append(f"{section}: {url} ({n} ข่าว)")
    if not opened:
        return park("เปิดไม่ได้", "เปิดไม่ได้สักหน้า", problems)

    news, seen, keys, old, dup_url, dup_title = [], set(), {}, 0, 0, []
    for n in sorted(found, key=lambda n: (n["day"] or date.min, n["เวลา"])):  # oldest first: of two alike the first one out stays
        if n["url"] in seen:
            dup_url += 1
            continue
        seen.add(n["url"])
        if n["day"] is not None and n["day"] < CUT:
            old += 1
            continue
        day = n["day"].isoformat() if n["day"] else "ไม่พบข้อมูล"
        key = f"{day} · {norm(n['title']) or n['url']}"
        if key in keys:
            dup_title.append(f"{n['title']} — {n['url']} (เหมือน {keys[key]})")
            continue
        keys[key] = n["url"]
        news.append({"url": n["url"], "title": n["title"], "เว็บ": NAME, "หมวด": n["หมวด"] or "ไม่พบข้อมูล", "วันที่": day,
                     "เวลา": n["เวลา"] or "ไม่พบข้อมูล", "หัวข้อกับวัน": key})
    news.reverse()  # the list goes out newest first: the queue takes from the top
    span = f"{CUT.isoformat()} ถึง {NOW.date().isoformat()}"
    if not news:
        return park("ไม่มีข่าวในช่วงวัน", f"ไม่พบข่าวของวันนี้และเมื่อวาน ({span}) · ข่าวเก่ากว่านั้น {old}", problems)
    fresh = [n for n in news if n["url"] not in sent]
    urls = {n["url"] for n in news}
    sent_now = {u: d for u, d in sent.items() if d != "ไม่พบข้อมูล" or u in urls}
    if not fresh:
        write_sent(note_path, sent_now)  # only drops what is too old
        return park("ไม่มีข่าวใหม่", f"รายการตอนนี้มี {len(news)} ข่าว ({span}) ทุกข่าวเคยส่งในรายการแล้ว (Note \"{SENT_NOTE}\") จึงไม่ส่งรายการซ้ำ"
                    f" · ข่าวล่าสุด: {news[0]['วันที่']} {news[0]['เวลา']} · {news[0]['title']}", problems)
    write_sent(note_path, {**sent_now, **{n["url"]: n["วันที่"] for n in news}})
    print(f"{NAME}: ข่าวใหม่ {len(fresh)} จาก {len(news)} ข่าว → ส่งรายการเต็ม")
    LIST.mkdir(parents=True, exist_ok=True)
    lines = [f"# รายการข่าว {NAME}", "", f"- ดูเมื่อ: {NOW:%Y-%m-%d %H:%M} (เวลาไทย)", f"- ช่วงข่าว: {span} (วันนี้และเมื่อวาน)",
             f"- หน้าที่เปิด: {len(opened)} หน้า", *[f"  - {o}" for o in opened],
             f"- จำนวนข่าว: {len(news)} (ตัดข่าวก่อนเมื่อวาน {old} · ลิงก์ซ้ำ {dup_url} · หัวข้อเหมือนกัน {len(dup_title)} · ไม่ใช่ข่าวปกติ {skipped})",
             f"- ข่าวใหม่ (ไม่เคยอยู่ในรายการที่ส่งไปก่อนนี้): {len(fresh)}",
             *([f"- หน้าที่มีปัญหา: {len(problems)}", *[f"  - {p}" for p in problems]] if problems else []), ""]
    lines += [f"{i}. {n['วันที่']} {n['เวลา']} · {n['หมวด']} · {n['title']} — {n['url']}" for i, n in enumerate(news, 1)]
    if dup_title:
        lines += ["", "## หัวข้อเหมือนกัน (ไม่ใส่ในรายการ)", "", *[f"- {d}" for d in dup_title]]
    (LIST / f"cryptonews-รายการข่าว.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (LIST / f"cryptonews-รายการข่าว.md.values.json").write_text(json.dumps({"ข่าว": news}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
