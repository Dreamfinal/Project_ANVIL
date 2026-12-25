"""ทำใบข่าว ryt9: ข่าวหนึ่งข่าวที่ได้คิว (ลิงก์ หัวข้อ หมวด เวลา ที่ติดมากับชิ้นงาน) → เปิดหน้าข่าวนั้นหน้าเดียว ครั้งเดียว
แล้วคัดเนื้อข่าวตามต้นฉบับทุกส่วนต่อท้ายไฟล์ข่าว 4 ช่องแบบกรุ๊ปเฝ้าคู่แข่งเดิม · ไม่ใช้ AI

เนื้อข่าว = ข้อความทุกตัวในกล่องเนื้อข่าวของหน้า ตามลำดับเดิม (คุณTop 13 ธ.ค. 2569 "แก้ไขเรื่องนี้หน่อย": เดิมเก็บแค่ย่อหน้ากับ
คำบรรยายภาพ ตาราง รายการข้อ และหัวข้อย่อยหายเงียบ 43 จาก 119 ข่าว เช่น ราคาปิดน้ำมัน WTI ใน 12862724)
· กล่องถัดไปอ่านทีละบรรทัด (4.1ข แบ่งท่อน) จึงให้ 1 ย่อหน้า = 1 ข้อ = 1 แถวตาราง = 1 บรรทัด
· รายการข้อขึ้นต้น "• " หรือเลขข้อ ไม่ใช้ "- " เพราะหัวใบข่าวใช้ "- ชื่อช่อง: ค่า" · หัวข้อย่อยเป็นบรรทัดธรรมดา ไม่ใช้ "##"
· ตารางขึ้นต้นด้วยบรรทัด "(ตาราง N แถว ช่องคั่นด้วย | )" ช่องที่กินหลายคอลัมน์หรือหลายแถวเว้นว่างช่องที่เหลือ คอลัมน์จึงตรงกัน
· ข้อความที่อยู่นอกแท็กที่รู้จักก็เก็บเป็นบรรทัดธรรมดา ไม่มีอะไรหายโดยไม่บอก (ยกเว้นสคริปต์และสไตล์ของหน้า)

ทำไมต้องคัดเนื้อข่าวมาให้: เครื่องมือเว็บของ Codex ในเฝ้า 2 (บก.กลุ่มผู้อ่าน) เปิดหน้าข่าว ryt9 ที่เพิ่งออกไม่ได้
("เข้าถึง URL ไม่ได้") ทั้งที่เว็บเปิดให้ทุกคน (robots.txt อนุญาตทั้งหมด) · เฝ้า 2 จึงอ่านจากหัวข้อ "เนื้อข่าว" ในไฟล์นี้ที่เดียว"""
import html
import json
import os
import re
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

IN = Path(os.environ.get("ANVIL_IN", "in")) / "ข่าว"
OUT = Path(os.environ.get("ANVIL_OUT", "out"))
news, park = OUT / "ข่าว", OUT / "พักงาน"
news.mkdir(parents=True, exist_ok=True)
park.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
           "Accept": "text/html,application/xhtml+xml", "Accept-Language": "th,en;q=0.8"}


def clean(s):
    return " ".join(str(s or "").split()) or "ไม่พบข้อมูล"


def text(s):
    """HTML → plain text in one line: tags out (a linked word stays in its sentence), entities decoded."""
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").split())


class Body(HTMLParser):
    """The article body → lines in page order: a paragraph, a list item, a sub-heading, a picture caption or a table row each.
    Every text node goes somewhere (text outside the known tags is a line of its own), so nothing is dropped in silence."""
    BLOCK = {"p", "div", "figure", "blockquote", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "pre", "dl", "dt", "dd"}
    SKIP = {"script", "style", "noscript"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.buf, self.skip = [], [], 0
        self.lists, self.mark = [], ""   # open lists: None (•) or the next number · the mark the next line starts with
        self.caption = False
        # the open table: its rows, the open cell, {column: rows still covered}, is a row open
        self.rows, self.cell, self.spans, self.row_open = None, None, {}, False

    def flush(self):
        """the text so far is one line (in a table it stays in its cell)"""
        if self.cell is not None:
            self.buf.append(" ")
            return
        t = " ".join("".join(self.buf).replace("\xa0", " ").split())
        self.buf = []
        if t:
            self.lines.append(f"(คำบรรยายภาพ: {t})" if self.caption else self.mark + t)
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
                self.spans[len(row)] = rows  # counted down when this row ends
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
        if tag in self.SKIP:
            self.skip += 1
        elif tag == "br":
            # a list item with lines of its own ("แกน …:<br>• …<br>• …") keeps them · in a paragraph it stays a space, as before
            self.flush() if self.lists and self.rows is None else self.buf.append(" ")
        elif tag == "table" and self.rows is None:  # a table inside a cell: its text stays in that cell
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
            a = dict(attrs)
            n = lambda k: max(1, min(50, int(a[k]))) if str(a.get(k) or "").strip().isdigit() else 1  # noqa: E731
            self.cell = (n("colspan"), n("rowspan"))
        elif tag == "figcaption":
            self.flush()
            self.caption = True
        elif tag == "li":
            self.flush()
            if self.lists and self.lists[-1] is not None:
                self.mark, self.lists[-1] = f"{self.lists[-1]}. ", self.lists[-1] + 1
            else:
                self.mark = "• "
        elif tag in self.BLOCK:
            self.flush()
            if tag in ("ul", "ol"):
                start = str(dict(attrs).get("start") or "1")
                self.lists.append(None if tag == "ul" else int(start) if start.isdigit() else 1)

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag == "table" and self.rows is not None:
            self.end_table()
        elif tag == "tr" and self.rows:
            self.end_row()
        elif tag in ("td", "th"):
            self.end_cell()
        elif tag == "figcaption":
            self.flush()
            self.caption = False
        elif tag == "li":
            self.flush()
            self.mark = ""
        elif tag in self.BLOCK:
            self.flush()
            if tag in ("ul", "ol") and self.lists:
                self.lists.pop()

    def handle_data(self, data):
        if self.skip:
            return
        if self.rows is not None and self.cell is None:  # text in a table but in no cell (a <caption>): a line before the table
            t = " ".join(data.replace("\xa0", " ").split())
            if t:
                self.lines.append(t)
            return
        self.buf.append(data)


def body_lines(fragment):
    b = Body()
    b.feed(fragment)
    b.close()
    if b.rows is not None:
        b.end_table()
    b.flush()
    return b.lines


def read(url):
    """The article page: (title, category, time, sender, body lines, tags) or a reason it could not be read."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
            page = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return f"เว็บตอบรหัส HTTP {e.code}"
    except Exception as e:  # noqa: BLE001 - network down, timeout …: say what happened, no retry
        return f"เปิดหน้าข่าวไม่ได้ ({type(e).__name__}: {e})"
    h1 = re.search(r'<h1[^>]*class="title"[^>]*>(.*?)</h1>', page, re.S)
    dt = re.search(r'<p class="date-time">(.*?)</p>', page, re.S)
    body = re.search(r'<div class="content"><!-- body text -->(.*?)<hr\s*/?>', page, re.S)
    if not body:
        return f"เปิดหน้าได้ ({len(page)} ตัวอักษร) แต่หาเนื้อข่าวในหน้าไม่เจอ หน้าเว็บอาจเปลี่ยนแบบ"
    paras = body_lines(body.group(1))
    if not paras:
        return "เปิดหน้าได้ แต่ไม่มีข้อความในเนื้อข่าว"
    cat = when = sender = ""
    if dt:
        a = re.search(r"<strong>(.*?)</strong>", dt.group(1), re.S)
        cat = text(a.group(1)) if a else ""
        rest = text(re.sub(r"<strong>.*?</strong>", "", dt.group(1), flags=re.S))
        when, _, sender = (x.strip() for x in rest.partition("—"))
    tags = [text(t) for t in re.findall(r'<a class="tag is-light[^"]*"[^>]*>(.*?)</a>', page[body.end():], re.S)]
    return text(h1.group(1)) if h1 else "", cat, when, sender, paras, tags


for f in sorted(IN.rglob("_data*.json")):
    d = json.loads(f.read_text(encoding="utf-8-sig"))
    v = d.get("values") if isinstance(d.get("values"), dict) else d
    url = str(v.get("url") or "").strip()
    m = re.fullmatch(r"https://www\.ryt9\.com/s/iq/(\d+)", url)
    if not m:
        (park / f"ryt9-ลิงก์ใช้ไม่ได้-{f.stem}.md").write_text(
            f"# พักงาน — ทำใบข่าว ryt9\n\n- เหตุผล: ลิงก์ข่าวไม่ใช่แบบ https://www.ryt9.com/s/iq/<เลขข่าว>\n- ลิงก์ที่ได้: {url or 'ไม่มี'}\n",
            encoding="utf-8")
        continue
    got = read(url)
    if isinstance(got, str):
        (park / f"ryt9-{m.group(1)}-อ่านไม่ได้.md").write_text(
            f"# พักงาน — ทำใบข่าว ryt9\n\n- หัวข้อข่าว: {clean(v.get('title'))}\n- ลิงก์ต้นทาง: <{url}>\n- เหตุผล: {got}\n",
            encoding="utf-8")
        continue
    title, cat, when, sender, paras, tags = got
    title = clean(title or v.get("title"))
    name = f"ryt9-{m.group(1)}.md"
    (news / name).write_text(
        f"# RYT9 — {title}\n\n"
        f"- หัวข้อข่าว: {title}\n"
        f"- หมวดหมู่: {clean(cat or v.get('หมวด'))}\n"
        f"- ลิงก์ต้นทาง: <{url}>\n"
        f"- เวลา: {clean(when or v.get('เวลา'))} (เวลาตามหน้าข่าว ไม่ระบุเขตเวลา)\n"
        f"- ผู้ส่ง: {clean(sender)}\n"
        f"- แท็ก: {', '.join(tags) or 'ไม่พบข้อมูล'}\n\n"
        f"## เนื้อข่าว\n\n"
        f"คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม ทุกย่อหน้า รายการข้อ และตาราง ตามลำดับเดิม ไม่ย่อ ไม่เรียบเรียงใหม่\n\n"
        + "\n\n".join(paras) + "\n",
        encoding="utf-8")
    (news / f"{name}.values.json").write_text(json.dumps({"url": url, "title": title}, ensure_ascii=False), encoding="utf-8")
