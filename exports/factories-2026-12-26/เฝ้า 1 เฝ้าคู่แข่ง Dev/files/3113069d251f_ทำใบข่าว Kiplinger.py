"""ทำใบข่าว Kiplinger: ข่าวหนึ่งข่าวที่ได้คิว → เปิดหน้าข่าวนั้นหน้าเดียว ครั้งเดียว → คัดเนื้อข่าวตามต้นฉบับทุกส่วน · ไม่ใช้ AI
ทำแบบกล่อง 1.4 ทำใบข่าว ryt9 (คุณTop 13 ธ.ค. 2569 "ทำแบบ ryt9 นี่ละ แต่จะเป็นกรุ๊ป BBC กรุ๊ป AP กรุ๊ป XXX แยกไป")
หัวใบข่าวและเหตุพักงานมาจากกล่อง 6.4 ของคุณBig (8 ธ.ค. 2569)

· 1 ย่อหน้า = 1 ข้อ = 1 แถวตาราง = 1 บรรทัด เพราะกล่องถัดไปอ่านทีละบรรทัด · ข้อขึ้นต้น "• " หรือเลขข้อ ไม่ใช้ "- " (หัวใบข่าวใช้)
· หัวข้อย่อยเป็นบรรทัดธรรมดา ไม่ใช้ "##" · ตารางขึ้นต้นด้วย "(ตาราง N แถว ช่องคั่นด้วย | )"
· เก็บเฉพาะในกล่องเนื้อข่าวของหน้า (ROOT) ตัดกรอบโฆษณา สมัครจดหมายข่าว ข่าวแนะนำ และคำบรรยายภาพ (DROP) กับบรรทัดชวนสมัคร (NOISE)
ลงพักงาน ไม่ส่งข่าวครึ่งๆ กลางๆ: เปิดไม่ได้ (429/403 = เว็บกันหรือเปิดถี่ไป) · รายงานสด วิดีโอ · ข่าวสำหรับสมาชิก (isAccessibleForFree = false)
· หาเนื้อข่าวไม่เจอ หรือสั้นกว่า MIN_LINES บรรทัด / MIN_CHARS ตัวอักษร

ไฟล์นี้สร้างจากแม่แบบ work/เฝ้า1_กรุ๊ปรายเว็บ_14ธค/แม่แบบ/ ส่วนที่ต่างกันต่อเว็บอยู่ในช่วง "ของเว็บนี้" """
import hashlib
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

SLUG, NAME = "kiplinger", "Kiplinger"
IN = Path(os.environ.get("ANVIL_IN", "in")) / "ข่าว"
OUT = Path(os.environ.get("ANVIL_OUT", "out"))
NEWS, PARK = OUT / "ข่าว", OUT / "พักงาน"
TH = timezone(timedelta(hours=7))
MIN_LINES, MIN_CHARS = 1, 400  # 19 ธ.ค. 2569: เดิม 3 บรรทัด พักข่าวเนื้อครบ (4,346 ตัวอักษรในบรรทัดเดียว)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
           "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en,th;q=0.8"}
ARTICLE_TYPES = {"NewsArticle", "Article", "ReportageNewsArticle", "AnalysisNewsArticle", "BlogPosting"}
NOT_NEWS_TYPES = {"LiveBlogPosting", "VideoObject", "AudioObject", "PodcastEpisode"}

for _s in (sys.stdout, sys.stderr):  # the Windows console is cp874: a title with £ € ’ would crash the print
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# ---- ของเว็บนี้ ------------------------------------------------------------------------------------------------------
cls = lambda a, *names: set(names) <= set(a.get("class", "").split())  # noqa: E731  (มีทุกคำใน class ไหม)
NOISE_BASE = r"Sign up\b|Subscribe\b|Advertisement$|Copyright ©|©\s*\d{4}|Join our\b|Download the\b|Follow us\b|Read more:?$|Read also:?$|Join us\b|Top image credit:|Listen to .{0,60} on BBC Sounds|BBC InDepth is the home|Tips on stories\?|Join [\d,]+\+ readers|This story was originally featured on|Follow .{0,60} on X\b|Follow BBC\b|Get our .*newsletter"
PROMO_BASE = r"More on this topic$|Must Read$|Most Read from\b|Related:?$|Recommended reading|What to read next"

HOSTS = ["kiplinger.com"]
ROOT = lambda tag, a: a.get("id") == "article-body"  # noqa: E731
DROP = lambda tag, a: cls(a, "newsletter-form") or cls(a, "hawk-nest") or tag == "aside"  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"Profit and prosper with the best of|Sign up for Kiplinger|(?:Facebook|X|Newsletter|Share this article|Print|Join the conversation|Email|LinkedIn|Flipboard)$|Track all markets on TradingView|Add us as a preferred source on Google"
PROMO = PROMO_BASE + r"|" + r"Related Content$"
END = r"TOPICS$"
# ----------------------------------------------------------------------------------------------------------------------


class Body(HTMLParser):
    """The page → the lines of the story in page order: a paragraph, a list item, a sub-heading or a table row each.
    Text counts only inside an element ROOT says yes to; a DROP element in it is left out with all it holds.
    The table and list parts are those of 1.4 ทำใบข่าว ryt9."""
    BLOCK = {"p", "div", "figure", "blockquote", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "pre", "dl", "dt", "dd"}
    SKIP = {"script", "style", "noscript", "template", "svg", "button", "form", "nav", "aside", "iframe", "figcaption"}
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open = []  # (tag, "root" / "drop" / "") of every open element
        self.lines, self.buf = [], []
        self.lists, self.mark = [], ""   # open lists: None (•) or the next number · the mark the next line starts with
        self.rows, self.cell, self.spans, self.row_open = None, None, {}, False  # as in 1.4

    def live(self):
        kinds = [k for _, k in self.open]
        return "root" in kinds and "drop" not in kinds

    def flush(self):
        if self.cell is not None:
            self.buf.append(" ")
            return
        t = " ".join("".join(self.buf).replace("\xa0", " ").split())
        self.buf = []
        if t:
            self.lines.append(self.mark + t)
            self.mark = ""

    def end_cell(self):
        if self.cell is None:
            return
        t = " ".join("".join(self.buf).replace("\xa0", " ").split()).replace("|", "/")  # | parts the cells
        self.buf, (cols, rows) = [], self.cell
        self.cell = None
        row = self.rows[-1]
        while self.spans.get(len(row), 0) > 0:  # a cell of a row above still covers this column
            row.append("")
        for k in range(cols):
            if rows > 1:
                self.spans[len(row)] = rows
            row.append(t if k == 0 else "")

    def end_row(self):
        self.end_cell()
        if self.row_open:  # once per row: </tr> and the next <tr> both come here
            self.spans = {c: n - 1 for c, n in self.spans.items() if n > 1}
        self.row_open = False

    def end_table(self):
        self.end_row()
        rows = [r for r in self.rows if any(r)]
        self.rows, self.spans = None, {}
        if rows:
            self.lines.append(f"(ตาราง {len(rows)} แถว ช่องคั่นด้วย | )")
            for r in rows:
                while r and not r[-1]:
                    r.pop()
                self.lines.append(" | ".join(r))

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag not in self.VOID:
            if tag in ("p", "li") and self.open and self.open[-1][0] == tag == "p":  # a <p> the page did not close
                self.handle_endtag("p")
            kind = ""
            if tag in self.SKIP or DROP(tag, a):
                kind = "drop"
            elif not self.live() and ROOT(tag, a):
                kind = "root"
                self.flush()
            self.open.append((tag, kind))
        if not self.live():
            return
        if tag == "br":
            self.flush() if self.lists and self.rows is None else self.buf.append(" ")
        elif tag == "table" and self.rows is None:
            self.flush()
            self.rows, self.spans = [], {}
        elif tag == "tr" and self.rows is not None:
            self.end_row()
            self.rows.append([])
            self.row_open = True
        elif tag in ("td", "th") and self.rows is not None:
            self.end_cell()
            if not self.row_open:
                self.rows.append([])
                self.row_open = True
            n = lambda k: max(1, min(50, int(a[k]))) if a.get(k, "").strip().isdigit() else 1  # noqa: E731
            self.cell = (n("colspan"), n("rowspan"))
        elif tag == "li":
            self.flush()
            if self.lists and self.lists[-1] is not None:  # 1.4's numbering; body_lines drops it when the page wrote its own
                self.mark, self.lists[-1] = f"{self.lists[-1]}. ", self.lists[-1] + 1
            else:
                self.mark = "• "
        elif tag in self.BLOCK:
            self.flush()
            if tag in ("ul", "ol"):
                self.lists.append(None if tag == "ul" else int(a["start"]) if a.get("start", "").isdigit() else 1)

    def handle_endtag(self, tag):
        at = next((i for i in range(len(self.open) - 1, -1, -1) if self.open[i][0] == tag), None)
        if at is None:
            return
        if self.live():
            if tag == "table" and self.rows is not None:
                self.end_table()
            elif tag == "tr" and self.rows:
                self.end_row()
            elif tag in ("td", "th"):
                self.end_cell()
            elif tag == "li":
                self.flush()
                self.mark = ""
            elif tag in self.BLOCK:
                self.flush()
                if tag in ("ul", "ol") and self.lists:
                    self.lists.pop()
        del self.open[at:]

    def handle_data(self, data):
        if not self.live():
            return
        if self.rows is not None and self.cell is None:
            t = " ".join(data.split())
            if t:
                self.lines.append(t)
            return
        self.buf.append(data)


def body_lines(page):
    b = Body()
    b.feed(page)
    b.close()
    if b.rows is not None:
        b.end_table()
    b.flush()
    out, promo = [], False
    for x in b.lines:
        if END and re.match(END, x, re.I):
            break
        promo = bool(re.match(PROMO, x, re.I)) or (promo and x.startswith("• "))  # its heading, then the links under it
        if promo:
            continue
        x = re.sub(r"^\d+\. (?=\d+[.)] )", "", x)
        if not re.match(NOISE, re.sub(r"^• ", "", x), re.I) and not re.fullmatch(r"[\W_]*", x):
            out.append(x)
    return out


def text(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", s or "")).replace("\xa0", " ").split())


def clean(s):
    return " ".join(str(s or "").split()) or "ไม่พบข้อมูล"


def ld_article(page):
    """the article's JSON-LD as one dict, {} when none · a live blog wins (not a normal news), then an article type,
    and a video/audio block counts only when the page has no article"""
    found = []
    for s in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            d = json.loads(s.strip())
        except ValueError:
            continue
        for it in d if isinstance(d, list) else (d.get("@graph") or [d]) if isinstance(d, dict) else []:
            if isinstance(it, dict):
                t = it.get("@type")
                found.append({**it, "_types": set(t) if isinstance(t, list) else {t}})
    for want in ({"LiveBlogPosting"}, ARTICLE_TYPES, NOT_NEWS_TYPES):
        hit = next((it for it in found if it["_types"] & want), None)
        if hit:
            return hit
    return {}


def names(x):
    """author / section / keywords of JSON-LD as one readable line"""
    if isinstance(x, list):
        return ", ".join(filter(None, (names(i) for i in x)))
    if isinstance(x, dict):
        return text(str(x.get("name"))) if x.get("name") else ""
    return text(str(x or ""))


def thai_time(raw):
    """"YYYY-MM-DD HH:MM (เวลาไทย · เผยแพร่)" (4.1ข reads exactly this) from an ISO time with its zone · "" when it has none"""
    s = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", str(raw or "").strip().replace("Z", "+00:00"))  # CNBC: +0000 with no colon
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return ""
    return "" if t.tzinfo is None else t.astimezone(TH).strftime("%Y-%m-%d %H:%M") + " (เวลาไทย · เผยแพร่)"


def read(url, listed):
    """the article as a dict, or the reason it cannot be a full news card"""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
            page = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return f"เว็บตอบรหัส HTTP {e.code}" + (" (เว็บจำกัดการเปิดถี่หรือกันโปรแกรม · กดรันใหม่ทีหลัง)" if e.code in (403, 429) else "")
    except Exception as e:  # noqa: BLE001 - network down, timeout …: say what happened, no retry
        return f"เปิดหน้าข่าวไม่ได้ ({type(e).__name__}: {e})"
    ld = ld_article(page)
    kinds = ld.get("_types", set())
    if kinds & NOT_NEWS_TYPES:
        return f"ไม่ใช่ข่าวปกติ ({', '.join(sorted(kinds & NOT_NEWS_TYPES))}) · ไม่ทำใบข่าว"
    if str(ld.get("isAccessibleForFree", "")).strip().lower() == "false":
        return "ข่าวสำหรับสมาชิก (หน้าข่าวบอก isAccessibleForFree = false) · คัดเนื้อข่าวเต็มไม่ได้"
    lines = body_lines(page)
    size = sum(map(len, lines))
    if len(lines) < MIN_LINES or size < MIN_CHARS:
        return (f"เปิดหน้าได้ ({len(page)} ตัวอักษร) แต่ได้เนื้อข่าวแค่ {len(lines)} บรรทัด {size} ตัวอักษร "
                f"(ต้องอย่างน้อย {MIN_LINES} บรรทัด {MIN_CHARS} ตัวอักษร) · อาจเป็นข่าวสมาชิก หรือหน้าเว็บเปลี่ยนแบบ")
    # the page's headline: the <h1> closest to the title in the list (CNBC's first one may be the name of the show) ·
    # none close = the title of the list (main() puts it in)
    near = [(SequenceMatcher(None, t.lower(), listed.lower()).ratio(), t) for t in map(text, re.findall(r"<h1\b[^>]*>(.*?)</h1>", page, re.S)) if t]
    return {"title": max(near)[1] if near and max(near)[0] >= 0.5 else "", "หมวด": names(ld.get("articleSection")),
            "เวลา": thai_time(ld.get("datePublished")), "ผู้ส่ง": names(ld.get("author")), "แท็ก": names(ld.get("keywords")), "lines": lines}


def park(name, title, url, why):
    PARK.mkdir(parents=True, exist_ok=True)
    (PARK / name).write_text(f"# พักงาน — ทำใบข่าว {NAME}\n\n- หัวข้อข่าว: {clean(title)}\n- ลิงก์ต้นทาง: <{url or 'ไม่มี'}>\n- เหตุผล: {why}\n",
                             encoding="utf-8")
    print(f"{NAME}: พักงาน · {why[:120]}")


def main():
    pieces = sorted(IN.rglob("_data*.json"))
    if not pieces:
        raise SystemExit("ไม่มีข่าวเข้า (ไม่พบ _data*.json ใน in/ข่าว)")
    for f in pieces:
        d = json.loads(f.read_text(encoding="utf-8-sig"))
        v = d.get("values") if isinstance(d.get("values"), dict) else d
        url = str(v.get("url") or "").strip()
        code = hashlib.sha256(url.encode("utf-8")).hexdigest()[:10]
        if not url.startswith("https://") or re.sub(r"^www\.", "", urlsplit(url).netloc.lower()) not in HOSTS:
            park(f"kiplinger-ลิงก์ใช้ไม่ได้-{code}.md", v.get("title"), url, f"ลิงก์ไม่ใช่ข่าวของ {NAME} ({', '.join(sorted(HOSTS))})")
            continue
        got = read(url, clean(v.get("title")))
        if isinstance(got, str):
            park(f"kiplinger-{code}-อ่านไม่ได้.md", v.get("title"), url, got)
            continue
        title = clean(got["title"] or v.get("title"))
        listed = f"{clean(v.get('วันที่'))} {clean(v.get('เวลา'))} (เวลาไทยจากรายการข่าว ยังไม่ยืนยันว่าเผยแพร่หรืออัปเดต)"
        NEWS.mkdir(parents=True, exist_ok=True)
        name = f"kiplinger-{code}.md"
        (NEWS / name).write_text(
            f"# {NAME} — {title}\n\n"
            f"- หัวข้อข่าว: {title}\n"
            f"- หมวดหมู่: {clean(got['หมวด'] or v.get('หมวด'))}\n"
            f"- ลิงก์ต้นทาง: <{url}>\n"
            f"- เวลา: {got['เวลา'] or listed}\n"
            f"- ผู้ส่ง: {clean(got['ผู้ส่ง'] or NAME)}\n"
            f"- แท็ก: {clean(got['แท็ก'])}\n\n"
            f"## เนื้อข่าว\n\n"
            f"คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม ทุกย่อหน้า รายการข้อ และตาราง ตามลำดับเดิม ไม่ย่อ ไม่แปล ไม่เรียบเรียงใหม่\n\n"
            + "\n\n".join(got["lines"]) + "\n", encoding="utf-8")
        (NEWS / f"{name}.values.json").write_text(json.dumps({"url": url, "title": title}, ensure_ascii=False), encoding="utf-8")
        print(f"{name}: {len(got['lines'])} บรรทัด · {title[:80]}")


if __name__ == "__main__":
    main()
