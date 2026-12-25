"""ดึงหน้าเว็บทางการแล้วแปลงเป็นข้อความตรงต้นฉบับ (ไม่ผ่าน AI)
ดูหน้า: python เครื่องมือ/fetch_text.py <URL> <ไฟล์ปลายทาง.txt>
หน้า HTML = แปลงเป็นข้อความ (ตารางเป็นแถว Markdown ช่องคั่นด้วย " | ") ท้ายไฟล์มีรายการลิงก์ไฟล์เอกสาร (PDF/Excel/Word/CSV) ของหน้า พิมพ์ doc_links= จำนวน · PDF = ถอดข้อความทีละหน้า (พิมพ์ OK_PDF) และเก็บไฟล์ดิบไว้ข้างกัน · ชนิดอื่น = บันทึกไฟล์ดิบ (พิมพ์ NOT_HTML)
พิมพ์: ขนาดที่ดาวน์โหลด จำนวนตัวอักษรของข้อความที่ได้ และ retrieved= เวลาที่ดึงตามเวลาไทย

เขียนไฟล์ผลงานเอง (หัวแหล่งที่มา 5 บรรทัด + เนื้อเอกสารที่ดึงมา ไม่ผ่าน AI):
  python เครื่องมือ/fetch_text.py --make <ไฟล์ผลงาน.md> [--page <URL หน้าหลัก>] --url <URL> [--url <URL หน้าต่อ>] --source "..." --document "..." --published "..." [--start "คำขึ้นต้นเนื้อเอกสาร"] [--end "คำปิดท้ายเนื้อเอกสาร"] [--attach <URL ไฟล์แนบ>]
--page = หน้าเว็บหลักที่ประกาศฉบับนี้ (หน้า HTML) ใช้เป็นบรรทัด URL: ของหัวไฟล์ ไม่ใส่ = ใช้ --url แรก ซึ่งต้องเป็นหน้า HTML (ถ้า --url แรกเป็น PDF ต้องใส่ --page)
  สคริปต์ดึง --page มาตรวจว่าเป็นหน้า HTML และใช้ข้อความลิงก์บนหน้านั้นตั้งชื่อแต่ละส่วน แต่ไม่นำเนื้อหน้านั้นลงไฟล์ (ถ้าต้องการเนื้อให้ใส่เป็น --url ด้วย)
--attach = ไฟล์แนบของฉบับ (เช่น ตารางแนบ ภาคผนวก PDF) ต่อท้ายเนื้อเอกสารทั้งไฟล์ หลังตัด --start/--end แล้ว ใส่ซ้ำได้ตามลำดับ
ใต้หัว 5 บรรทัดมีรายการ "ส่วนของเอกสาร" (ส่วนที่ 1, 2, 3 … ชื่อ และลิงก์) และในเนื้อมีหัวคั่น "=== ส่วนที่ N · <ชื่อ> · <URL> ===" ก่อนทุกส่วน
ข้อความจาก PDF: ซ่อมสระอำที่แตกเป็นช่องว่าง (เช่น "ต ่า" → "ต่ำ") และรวมบรรทัดที่มีตัวเลขตัวเดียวที่เรียงลงมาตั้งแต่ 3 บรรทัด (ตัวเลขแกนกราฟ แถวตารางที่มีหลายตัวเลขคงบรรทัดเดิม) เป็นบรรทัดเดียวคั่นด้วย " · " ตัวเลขไม่เปลี่ยน
--start / --end = ข้อความสั้น ๆ จากหน้าเว็บ ใช้เป็นจุดตัดเมนูและส่วนหัวท้ายเว็บ (เก็บตั้งแต่ --start ตัวแรก ถึง --end ตัวสุดท้าย) ไม่ใส่ = เก็บทั้งหน้า
--cover = ไฟล์ใบปะหน้าที่ AI เขียน (บรรทัด เหตุที่เลือก: / ข้อเท็จจริง: + อ้าง: 1–5 คู่ / สิ่งที่เปลี่ยน: [+ อ้าง:] หรือ "เอกสารไม่ได้ระบุ" / วันติดตามข่าว:) สคริปต์ตรวจว่าทุกบรรทัด อ้าง: อยู่ในเนื้อเอกสารตามตัวอักษรแบบเต็มคำ (ไม่นับช่องว่างและขีดแบ่งคำระหว่างตัวอักษร ขีดและช่องว่างที่ติดตัวเลขนับ) แล้ววางใบปะหน้าเหนือเนื้อเอกสาร ไม่ผ่าน = ERROR ไม่เขียนไฟล์ · ไม่ใส่ --cover = ไฟล์เหมือนเดิมทุกตัวอักษร
สำเร็จพิมพ์ OK_MADE พร้อม body_chars= และบรรทัด first: / last: · ไม่สำเร็จพิมพ์ ERROR ไม่เขียนไฟล์ และลบไฟล์ผลงานชื่อเดียวกันที่ค้างจากรอบก่อน
"""
import datetime
import html.parser
import importlib
import logging
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

SKIP = ("script", "style", "nav", "header", "footer")
BREAK = ("p", "div", "br", "tr", "h1", "h2", "h3", "h4", "h5", "li", "table")
BROWSER = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en,th;q=0.8,ja;q=0.7,zh;q=0.6",
}
PLAIN = {"User-Agent": "curl/8.5.0", "Accept": "*/*"}
# บอกตรง ๆ ว่าเป็นโปรแกรมอ่านเอกสารทางการ: บางเว็บราชการ (เช่น bls.gov) ปฏิเสธโปรแกรมที่ทำตัวเป็นเบราว์เซอร์ แต่รับโปรแกรมที่บอกตัวตน
DOC_LINK = re.compile(r"\.(pdf|xlsx?|csv|docx?)(?:[?#]|$)", re.I)
BOT = {"User-Agent": "newsdesk-reader/1.0 (automated reader of official releases)", "Accept": "text/html,application/pdf,*/*"}


class Text(html.parser.HTMLParser):
    """HTML → ข้อความ · แถวตารางข้อมูล (tr ที่ไม่มีตารางซ้อน) รวมเป็นบรรทัดเดียว ช่องคั่นด้วย " | " """

    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0
        self.depth = 0   # จำนวนตารางที่เปิดอยู่
        self.rows = []   # แถวที่เปิดอยู่: [ชิ้นข้อความ, มีตารางซ้อน, ระดับตาราง]
        self.lists = []  # รายการที่เปิดอยู่: เลขข้อล่าสุดของ ol หรือ None ของ ul
        self.links = []  # ลิงก์ไปไฟล์เอกสารในเนื้อหน้า: [ข้อความลิงก์, href]
        self.link = None

    def emit(self, s):
        (self.rows[-1][0] if self.rows else self.parts).append(s)

    def close_row(self):
        parts, layout, _ = self.rows.pop()
        text = "".join(parts)
        if not layout and parts.count(" | ") <= 1:
            # แถวที่มีช่องเดียวคือกรอบจัดหน้า (เช่น เนื้อข่าวทั้งเรื่องอยู่ในช่องเดียว) ไม่ใช่ตารางข้อมูล: คงย่อหน้าไว้ ไม่ใส่ขีดคั่น
            parts = [p for p in parts if p != " | "]
            text = "".join(parts)
        elif not layout:
            text = re.sub(r"\s*\n\s*", " ", text)
        self.emit("\n" + text + "\n")

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        if tag == "table":
            for row in self.rows:
                row[1] = True
            self.depth += 1
        if tag == "tr":
            while self.rows and self.rows[-1][2] >= self.depth:  # แถวก่อนหน้าไม่มีแท็กปิด
                self.close_row()
            self.rows.append([[], False, self.depth])
            return
        if tag in ("ol", "ul"):
            self.lists.append(0 if tag == "ol" else None)
        if tag in BREAK:
            self.emit("\n")
        if tag == "li" and self.lists and self.lists[-1] is not None:  # เลขข้อของรายการเรียงลำดับ ตามที่หน้าเว็บแสดง
            self.lists[-1] += 1
            self.emit(f"{self.lists[-1]}. ")
        if tag in ("td", "th"):
            self.emit(" | ")
        if tag == "a" and not self.skip:
            href = (dict(attrs).get("href") or "").strip()
            if DOC_LINK.search(href):
                self.link = [[], href]

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            self.links.append([" ".join("".join(self.link[0]).split()), self.link[1]])
            self.link = None
        if tag in SKIP and self.skip:
            self.skip -= 1
        if tag in ("ol", "ul") and self.lists:
            self.lists.pop()
        if tag == "tr" and self.rows and self.rows[-1][2] >= self.depth:
            self.close_row()
        if tag == "table" and self.depth:
            while self.rows and self.rows[-1][2] >= self.depth:
                self.close_row()
            self.depth -= 1

    def handle_data(self, data):
        if not self.skip:
            self.emit(data)
            if self.link:
                self.link[0].append(data)

    def close(self):
        super().close()
        while self.rows:
            self.close_row()


def now_ict():
    ict = datetime.timezone(datetime.timedelta(hours=7))
    return datetime.datetime.now(ict).strftime("%Y-%m-%d %H:%M ICT")


def download(url):
    """คืน (raw, content-type, ปัญหา) · raw เป็น None เมื่อดึงไม่ได้"""
    problem = ""
    for headers in (BROWSER, PLAIN, BOT):  # บางเว็บปฏิเสธแบบแรก (403) แต่รับแบบถัดไป
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as res:
                return res.read(), res.headers.get("Content-Type", ""), ""
        except urllib.error.HTTPError as e:
            problem = f"http={e.code}"
            if e.code not in (401, 403, 406, 429):
                break
        except Exception as e:  # noqa: BLE001
            problem = f"{type(e).__name__}: {e}"
            if "CERTIFICATE_VERIFY_FAILED" in problem:
                # เครื่องนี้ยังไม่มีใบรับรองต้นทางของเว็บ (พบกับเว็บราชการบางประเทศ) Python อ่านได้เฉพาะใบที่ Windows มีอยู่แล้ว
                # ส่วน curl ของ Windows ให้ระบบตรวจและโหลดใบรับรองเอง จึงยังตรวจใบรับรองตามปกติ ไม่ได้ปิดการตรวจ
                got = curl_download(url)
                if got:
                    return got[0], got[1], ""
                problem += " (curl ก็ดึงไม่ได้)"
            break
    return None, "", problem


def curl_download(url):
    system = pathlib.Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "curl.exe"  # ตัวของ Windows ใช้คลังใบรับรองของระบบ
    exe = str(system) if system.is_file() else shutil.which("curl")
    if not exe:
        return None
    fd, tmp = tempfile.mkstemp(suffix=".bin")
    os.close(fd)
    try:
        run = subprocess.run(
            [exe, "-sS", "-L", "--fail", "-m", "120", "-A", BROWSER["User-Agent"], "-H", "Accept-Language: " + BROWSER["Accept-Language"],
             "-o", tmp, "-w", "%{content_type}", url],
            capture_output=True, timeout=150)
        if run.returncode != 0:
            return None
        raw = pathlib.Path(tmp).read_bytes()
        return (raw, run.stdout.decode("utf-8", "replace").strip()) if raw else None
    except Exception:  # noqa: BLE001
        return None
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def is_html(raw, kind):
    return "html" in kind or raw.lstrip()[:15].lower().startswith((b"<!doctype", b"<html"))


def html_text(raw, kind, links=None):
    enc = None
    m = re.search(r"charset=([\w-]+)", kind, re.I) or re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", raw[:4000], re.I)
    if m:
        enc = m.group(1).decode() if isinstance(m.group(1), bytes) else m.group(1)
    try:
        page = raw.decode(enc or "utf-8")
    except (LookupError, UnicodeDecodeError):
        page = raw.decode("utf-8", "replace")
    parser = Text()
    parser.feed(page)
    parser.close()
    if links is not None:
        links.extend(parser.links)
    lines = [re.sub(r"[ \t\r\f\v]+", " ", ln).strip() for ln in "".join(parser.parts).split("\n")]
    return table_rows(re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip())


def pdf_pages(pdf_path):
    # ใช้ตัวอ่าน PDF ถ้าเครื่องมี (โหลดแบบนี้เพื่อไม่บังคับให้ทุกเครื่องต้องติดตั้ง)
    # คืน (ข้อความรายหน้า, เลขหน้าที่อ่านไม่ได้)
    pypdf = importlib.import_module("pypdf")
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)  # คำเตือนเรื่องฟอนต์ของไฟล์ ไม่เกี่ยวกับข้อความ
    reader = pypdf.PdfReader(str(pdf_path))
    pages, bad = [], []
    for n in range(len(reader.pages)):
        text = None
        try:
            text = reader.pages[n].extract_text()
        except Exception:  # noqa: BLE001
            # บางไฟล์ (พบกับรายงาน PBOC) อ่านต่อเนื่องแล้วสะดุดที่ฟอนต์ของบางหน้า: เปิดไฟล์ใหม่แล้วอ่านเฉพาะหน้านั้น
            for strip in (False, True):
                try:
                    page = pypdf.PdfReader(str(pdf_path)).pages[n]
                    if strip:
                        drop_font_files(page)
                    text = page.extract_text()
                    break
                except Exception:  # noqa: BLE001
                    continue
            reader = pypdf.PdfReader(str(pdf_path))  # ตัวอ่านเดิมค้างสถานะผิดพลาด ใช้ตัวใหม่กับหน้าถัดไป
        from_pypdf = text is not None  # ใช้เทียบตัวเลขกับวิธีใหม่ได้เฉพาะข้อความจากตัวอ่านเดิม (pypdf)
        if text is None:
            text = other_reader_page(pdf_path, n)
        if text is None:
            bad.append(n + 1)
            text = ""
        table_text = grid_table_page(pdf_path, n, len(reader.pages), text) if from_pypdf else None
        if table_text is not None:
            text = table_text  # หน้าตารางเส้นครบที่ผ่านเงื่อนไขเข้มทุกข้อ: เรียงตามตำแหน่งบนหน้าและคงตารางเป็นแถว
        pages.append(text.strip())
    return pages, bad


_MUPDF = {}


def mupdf_doc(pdf_path):
    """เปิดไฟล์ด้วย pymupdf ถ้าเครื่องมี (ไม่มี = คืน None แล้วใช้ตัวอ่านเดิม)"""
    key = str(pdf_path)
    if key not in _MUPDF:
        doc = None
        for name in ("pymupdf", "fitz"):
            try:
                mod = importlib.import_module(name)
                doc = (mod, mod.open(key))
                break
            except Exception:  # noqa: BLE001
                continue
        _MUPDF[key] = doc
    return _MUPDF[key]


GLUED = re.compile(r"\S {3,}\S")                          # ช่องว่างยาวกลางช่อง = หลายคอลัมน์ถูกรวมกัน
NUMBER = re.compile(r"(?<!\S)[-+(]?\d[\d.,]*[)%]?(?!\S)")  # ตัวเลขที่ยืนเดี่ยวคั่นด้วยช่องว่าง


DIGITS = re.compile(r"\d[\d.,]*")                         # ตัวเลขทุกชุดบนหน้า ใช้เทียบกับตัวอ่านเดิม


GRID_MAX_PAGES = 10  # ใช้วิธีอ่านตารางแบบใหม่เฉพาะ PDF ไม่เกิน 10 หน้า (ประกาศ หนังสือเวียน) ไฟล์ยาวกว่านี้ใช้ตัวอ่านเดิมทั้งไฟล์


class NotGrid(Exception):
    """หน้านี้ไม่เข้าเงื่อนไขเข้ม → ใช้ข้อความของตัวอ่านเดิมทั้งหน้า"""


def nonspace(s):
    counts = {}
    for ch in s:
        if not ch.isspace():
            counts[ch] = counts.get(ch, 0) + 1
    return counts


def inside(r, box, tol=1.0):
    return r[0] >= box[0] - tol and r[1] >= box[1] - tol and r[2] <= box[2] + tol and r[3] <= box[3] + tol


def overlaps(r, box):
    return r[0] < box[2] and box[0] < r[2] and r[1] < box[3] and box[1] < r[3]


def grid_table_page(pdf_path, n, page_count, old_text):
    """หน้าที่มีตารางแบบเส้นครบ: เขียนตารางเป็นแถว Markdown และข้อความอื่นเรียงบนลงล่าง
    (ตัวอ่านเดิมถอดตามลำดับในไฟล์ ซึ่งบางไฟล์ เช่น ประกาศ JPX เอาชื่อเรื่องและคอลัมน์ในตารางไปไว้ท้ายหน้า)
    ใช้ก็ต่อเมื่อผ่านทุกข้อ ไม่ผ่านข้อใดข้อหนึ่ง = คืน None แล้วใช้ข้อความของตัวอ่านเดิมทั้งหน้า:
    เครื่องมี pymupdf และนับหน้าได้เท่ากับตัวอ่านเดิม · หน้าไม่หมุนและข้อความทุกบรรทัดเป็นแนวนอน ·
    ตารางหาจากเส้นที่วาดจริง ทุกช่องมีกรอบของตัวเอง (ไม่มีช่องรวม) · ข้อความในตารางทุกบรรทัดอยู่ในช่องเดียว ช่องละไม่เกินหนึ่งบรรทัด
    ไม่มีช่องว่างยาวกลางช่อง และไม่มีตัวเลขเกินหนึ่งค่าต่อช่อง · ข้อความนอกตารางไม่แตะกรอบตาราง ไม่อยู่ข้างตาราง
    และไม่มีสองบรรทัดวางเคียงกันในระดับเดียวกัน (ไม่ต้องเดาลำดับซ้าย–ขวา) ·
    ข้อความนอกตารางอยู่ในคอลัมน์เดียว (ทุกบรรทัดซ้อนกันในแนวนอน) ·
    ตัวอักษรที่ไม่ใช่ช่องว่างตรงกับข้อความทั้งหน้าทุกตัว ไม่ขาดและไม่เกิน ·
    ตัวเลขทุกชุดตรงกับข้อความของตัวอ่านเดิมทุกชุด (กันตัวเลขสองค่าถูกต่อเป็นค่าเดียว)"""
    if page_count > GRID_MAX_PAGES:
        return None  # รายงานยาว: หาตารางช้ามาก (ราว 0.2–0.5 วินาทีต่อหน้า) และตารางในรายงานแทบไม่เคยผ่านเงื่อนไขเข้ม
    opened = mupdf_doc(pdf_path)
    if opened is None:
        return None
    mod, doc = opened
    try:
        if len(doc) != page_count:
            raise NotGrid("page count")
        page = doc[n]
        if page.rotation:
            raise NotGrid("rotated page")
        ruling = sum(1 for d in page.get_drawings() for it in d["items"] if it[0] in ("l", "re", "qu"))
        if ruling < 4:
            return None  # ไม่มีเส้นตาราง ไม่ต้องหาตาราง (เร็วขึ้นในหน้าข้อความล้วน)
        try:
            found = page.find_tables(strategy="lines", use_layout=False)  # ตารางจากเส้นที่วาดจริงเท่านั้น ไม่ใช้โมเดลเดาตาราง
        except TypeError:
            found = page.find_tables(strategy="lines")  # pymupdf รุ่นที่ไม่มีโมเดลเดาตาราง
        tabs = [t for t in found.tables if t.row_count >= 2 and t.col_count >= 2]
        if not tabs:
            return None
        grids = []
        for t in tabs:
            rows = [list(r.cells) for r in t.rows]
            if any(len(r) != t.col_count or any(c is None for c in r) for r in rows):
                raise NotGrid("merged cells")
            grids.append((tuple(t.bbox), rows, [[[] for _ in r] for r in rows]))
        outside = []
        raw = page.get_text("rawdict")
        for block in raw["blocks"]:
            for line in block.get("lines", []):
                text = "".join(ch["c"] for span in line["spans"] for ch in span["chars"])
                if not text.strip():
                    continue
                if tuple(round(v, 3) for v in line["dir"]) != (1.0, 0.0):
                    raise NotGrid("text not horizontal")
                box = tuple(line["bbox"])
                home = None
                for tb, rows, texts in grids:
                    if not overlaps(box, tb):
                        continue
                    if home is not None:
                        raise NotGrid("line touches two tables")
                    homes = [texts[i][j] for i, r in enumerate(rows) for j, c in enumerate(r) if inside(box, c)]
                    if len(homes) != 1:
                        raise NotGrid("line crosses cells or table border")
                    home = homes[0]
                if home is not None:
                    home.append(text)
                else:
                    outside.append((box, text))
        pieces, seen = [], []
        for tb, rows, texts in grids:
            out_rows = []
            for r in texts:
                cells = []
                for c in r:
                    if len(c) > 1:
                        raise NotGrid("cell has more than one line")
                    v = c[0].strip() if c else ""
                    if GLUED.search(v) or len(NUMBER.findall(v)) > 1:
                        raise NotGrid("several values in one cell")
                    seen.append(v)
                    cells.append(v.replace("|", "\\|"))
                out_rows.append(cells)
            lines = ["| " + " | ".join(out_rows[0]) + " |", "|" + "---|" * len(out_rows[0])]
            lines += ["| " + " | ".join(r) + " |" for r in out_rows[1:]]
            pieces.append((tb[1], tb[3], "\n".join(lines)))
        for box, text in outside:
            for tb, _, _ in grids:
                if box[1] < tb[3] and tb[1] < box[3]:
                    raise NotGrid("text beside a table")
            seen.append(text)
            pieces.append((box[1], box[3], text.strip()))
        apart = lambda a, b: a[2] <= b[0] or b[2] <= a[0]  # noqa: E731 — ไม่ซ้อนกันในแนวนอน
        # ข้อความนอกตารางต้องเป็นคอลัมน์เดียว: แบ่งบรรทัดเป็นแถบแนวนอนตามการซ้อนกัน
        # (ไม่นับบรรทัดกว้างที่พาดข้ามสองแถบ) ถ้ามีมากกว่าหนึ่งแถบที่มีหลายบรรทัด = หลายคอลัมน์ → ใช้ตัวอ่านเดิม
        # แถบที่มีบรรทัดเดียว เช่น วันที่ชิดขวาใต้ชื่อเรื่อง ไม่นับเป็นคอลัมน์
        boxes = [box for box, _ in outside]
        narrow = []
        for x in boxes:
            near = [d for d in boxes if not apart(x, d)]
            if min(d[2] for d in near) > max(d[0] for d in near):  # ทุกบรรทัดที่ซ้อนกับ x ก็ซ้อนกันเอง = x ไม่พาดข้ามแถบ
                narrow.append(x)
        bands = []
        for x in narrow:
            joined = [b for b in bands if any(not apart(x, y) for y in b)]
            for b in joined:
                bands.remove(b)
            bands.append(sum(joined, []) + [x])
        if sum(1 for b in bands if len(b) > 1) > 1:
            raise NotGrid("text outside tables in more than one column")
        pieces.sort(key=lambda p: (p[0], p[1]))
        for a, b in zip(pieces, pieces[1:]):
            if b[0] < a[1] - 0.25 * min(a[1] - a[0], b[1] - b[0]):
                raise NotGrid("two pieces side by side")
        if nonspace("".join(seen)) != nonspace(page.get_text()):
            raise NotGrid("characters differ from the whole page")
        result = "\n".join(p[2] for p in pieces)
        if sorted(DIGITS.findall(result)) != sorted(DIGITS.findall(old_text or "")):
            raise NotGrid("numbers differ from the old reader")
        return result
    except Exception as e:  # noqa: BLE001
        if os.environ.get("FETCH_TEXT_DEBUG"):
            print(f"grid page {n + 1}: old reader ({type(e).__name__}: {e})", file=sys.stderr)
        return None


def drop_font_files(page):
    """ตัดไฟล์ฟอนต์ที่ฝังมา (ใช้วาดตัวอักษร ไม่ใช้ตอนถอดข้อความ) ออกจากหน้าที่อ่านสะดุด"""
    res = page.get("/Resources")
    fonts = res.get_object().get("/Font") if res is not None else None
    if fonts is None:
        return
    fonts = fonts.get_object()
    for name in list(fonts):
        font = fonts[name].get_object()
        for f in [font] + [d.get_object() for d in font.get("/DescendantFonts", [])]:
            desc = f.get("/FontDescriptor")
            if desc is None:
                continue
            desc = desc.get_object()
            for key in ("/FontFile", "/FontFile2", "/FontFile3"):
                if key in desc:
                    del desc[key]


def other_reader_page(pdf_path, n):
    """ตัวอ่าน PDF ตัวอื่น ถ้าเครื่องมี"""
    try:
        doc = importlib.import_module("pymupdf").open(str(pdf_path))
        return doc[n].get_text()
    except Exception:  # noqa: BLE001
        pass
    try:
        doc = importlib.import_module("pypdfium2").PdfDocument(str(pdf_path))
        return doc[n].get_textpage().get_text_range()
    except Exception:  # noqa: BLE001
        return None


def table_rows(text):
    """แถวตารางจากหน้าเว็บ ("| a | b") → แถวตาราง Markdown พร้อมเส้นคั่นใต้แถวแรก · ไม่แตะตัวอักษรในช่อง"""
    out, in_table = [], False
    for ln in text.split("\n"):
        if ln.startswith("| ") or ln == "|":
            out.append(ln + " |")
            if not in_table:
                out.append("|" + "---|" * (ln.count(" | ") + 1))
            in_table = True
        else:
            if ln.strip():
                if in_table:
                    out.append("")
                in_table = False
            elif in_table:
                continue  # บรรทัดว่างคั่นระหว่างแถวของตารางเดียวกัน
            out.append(ln)
    return "\n".join(out)


def find_all(text, mark):
    words = mark.split()
    if not words:
        return []
    return list(re.finditer(r"\s*".join(re.escape(w) for w in words), text))


# สระอำที่ตัวอ่าน PDF ถอดแตกเป็น "ช่องว่าง + า" (เช่น "ต ่า" "ค านวณ" "น ้ามัน") · คำไทยไม่มีคำที่ขึ้นต้นด้วย า จึงซ่อมได้โดยไม่กระทบคำอื่น
BROKEN_AM = re.compile("([ก-ฮ])([่-๋]?) ([่-๋]?)า")
# บรรทัดที่มีแต่ตัวเลข (เช่น ตัวเลขแกนกราฟในสไลด์) · ตัวเลขติดลบ ทศนิยม คั่นหลักพัน วงเล็บ และ % ได้
NUM = r"[-+]?\(?\d[\d.,]*\)?%?"
NUM_LINE = re.compile(rf"^\s*{NUM}\s*$")  # บรรทัดละหนึ่งตัวเลขเท่านั้น แถวตารางที่มีหลายตัวเลขคงบรรทัดเดิม


def clean_pdf(text):
    """ข้อความจาก PDF ให้อ่านง่ายขึ้น โดยไม่เปลี่ยนตัวเลขหรือคำ: ซ่อมสระอำ และรวมบรรทัดที่มีตัวเลขตัวเดียวที่เรียงลงมาตั้งแต่ 3 บรรทัดเป็นบรรทัดเดียว"""
    text = BROKEN_AM.sub(lambda m: m.group(1) + m.group(2) + m.group(3) + "ำ", text)
    out, run = [], []

    def flush():
        if len(run) >= 3:
            out.append(" · ".join(run))
        else:
            out.extend(run)
        run.clear()

    for ln in text.split("\n"):
        if NUM_LINE.match(ln):
            run.append(ln.strip())
        else:
            flush()
            out.append(ln)
    flush()
    return "\n".join(out)


COVER_KEYS = ("เหตุที่เลือก", "ข้อเท็จจริง", "อ้าง", "สิ่งที่เปลี่ยน", "วันติดตามข่าว")
COVER_LINE = re.compile(r"^(เหตุที่เลือก|ข้อเท็จจริง|อ้าง|สิ่งที่เปลี่ยน|วันติดตามข่าว)(?:\s*\d+)?\s*[:：]\s*(.*)$")
NOT_STATED = "เอกสารไม่ได้ระบุ"
QUOTE_MIN, QUOTE_MAX, FACTS_MAX = 12, 400, 5
SAME_CHAR = {"‘": "'", "’": "'", "“": '"', "”": '"', "—": "-", "–": "-", "―": "-", "−": "-", "‐": "-", "‑": "-", "　": " "}
SAME_CHAR.update({chr(c): chr(c - 0xFEE0) for c in range(0xFF01, 0xFF5F)})  # ตัวอักษรเต็มความกว้าง (๐–๙ ญี่ปุ่น เช่น ０．７５％) = ตัวปกติ
SAME_CHAR.update({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"})
SAME_CHAR["－"] = "-"
HYPHEN = "-‐‑−－"  # ขีดคำ/เครื่องหมายลบตัวจริง (ไม่รวมขีดยาว — – ที่ใช้เป็นวรรคตอน) · ▲ △ คือลบในเอกสารญี่ปุ่น
DASH = "–—"        # ขีดยาว: เป็นเครื่องหมายลบหรือช่วงตัวเลขเฉพาะเมื่อติดตัวเลขและอีกด้านเป็นช่องว่าง | ( ต้นบรรทัด หรือตัวเลข


def same(c):
    """ตัวอักษรหนึ่งตัวในแบบที่ใช้เทียบ (อาจได้มากกว่าหนึ่งตัว เช่น ﬁ → fi)"""
    return SAME_CHAR.get(c, c)


def wordy(c):
    """ตัวอักษรของภาษาที่เว้นวรรคระหว่างคำ หรือตัวเลข (ใช้ตรวจว่าประโยคที่ยกไม่ตัดกลางคำหรือกลางตัวเลข) ไทย จีน ญี่ปุ่นไม่นับ"""
    return c.isdigit() or (c.isalpha() and ord(c) < 0x0E00)


def squeeze(text):
    """ย่อข้อความสำหรับเทียบประโยคที่ยกมา คืน (ข้อความย่อ, ตำแหน่งเดิมของแต่ละตัว)
    เทียบเป็นตัวเดียวกัน: เครื่องหมายคำพูดโค้ง/ตรง · ขีดทุกแบบ · ตัวอักษรเต็มความกว้าง · ตัวอักษรควบ (ﬁ) · สระอำที่แยกเป็นนิคหิต + า
    ตัด: ช่องว่าง (ยกเว้นระหว่างตัวเลขสองตัว เหลือหนึ่งช่อง) · ขีดที่อยู่ระหว่างตัวอักษรสองตัว (รอยขึ้นบรรทัดของ PDF เช่น mod-estly) · อักขระที่มองไม่เห็น
    คง: ขีดที่ติดตัวเลข (เครื่องหมายลบ ช่วงตัวเลข) และตัวอักษรอื่นทุกตัว"""
    chars = []
    for i, c in enumerate(text):
        if unicodedata.category(c) == "Cf":
            continue
        if c == "า" and chars and chars[-1][0] == "ํ":
            chars[-1] = ("ำ", chars[-1][1])
            continue
        chars.extend((x, i) for x in same(c))
    out, where, k, n = [], [], 0, len(chars)
    while k < n:
        c, i = chars[k]
        if c.isspace() or c == "-":
            j, dash = k, False
            while j < n and (chars[j][0].isspace() or chars[j][0] == "-"):
                dash = dash or chars[j][0] == "-"
                j += 1
            left = out[-1] if out else ""
            right = chars[j][0] if j < n else ""
            if dash:
                if not (left.isalpha() and right.isalpha()):
                    for c2, i2 in chars[k:j]:  # ขีดที่ติดตัวเลขหรือสัญลักษณ์: คงขีดไว้ ตัดเฉพาะช่องว่าง
                        if c2 == "-":
                            out.append("-")
                            where.append(i2)
            elif left.isdigit() and right.isdigit():
                out.append(" ")
                where.append(i)
            k = j
            continue
        out.append(c)
        where.append(i)
        k += 1
    return "".join(out), where


def whole_words(text, a, b):
    """ช่วง text[a:b+1] ที่พบ ไม่ตัดกลางคำหรือกลางตัวเลข (รวมเครื่องหมายลบและทศนิยมที่ติดตัวเลข)"""
    def at(k):
        return same(text[k])[0] if 0 <= k < len(text) else " "

    def skip(k, step):  # ข้ามช่องว่างและอักขระที่มองไม่เห็น
        while 0 <= k < len(text) and (text[k].isspace() or unicodedata.category(text[k]) == "Cf"):
            k += step
        return k

    first, last = at(a), at(b)
    before, after = at(a - 1), at(b + 1)
    before2, after2 = at(a - 2), at(b + 2)
    # คำติดกันจาก PDF ถือว่าเป็นขอบคำ: ตัวเล็กติดตัวใหญ่ ("ActivityEight") ตัวเลขติดตัวใหญ่ ("2026The") ตัวเล็กติดเลขเชิงอรรถ ("report1")
    glued_start = (before.islower() or before.isdigit()) and first.isupper()
    glued_end = (last.islower() and (after.isupper() or after.isdigit()))
    if wordy(first) and wordy(before) and not glued_start:
        return False
    if wordy(last) and wordy(after) and not glued_end:
        return False
    raw_before = text[a - 1] if a else " "  # ตัวจริงในเอกสาร: ขีดยาว — – เป็นเครื่องหมายวรรคตอน ไม่ใช่ขีดคำหรือเครื่องหมายลบ
    raw_after = text[b + 1] if b + 1 < len(text) else " "
    if wordy(first) and raw_before in HYPHEN and wordy(before2):  # "non-oil" ยกแค่ "oil"
        return False
    if wordy(last) and raw_after in HYPHEN and wordy(after2):
        return False
    raw_before2 = text[a - 2] if a > 1 else "\n"
    if first.isdigit():
        if raw_before in HYPHEN or raw_before in "▲△(+":
            return False  # ตัดเครื่องหมายลบ ▲ บวก หรือวงเล็บที่ติดหน้าตัวเลขทิ้ง
        if raw_before in DASH and (raw_before2 in " \t\n|(" or raw_before2.isdigit()):
            return False  # ขีดยาวที่ใช้เป็นเครื่องหมายลบ ("–0.5" หลังช่องว่างหรือในตาราง) หรือช่วง ("3–4") ตัดทิ้งไม่ได้
        if before in ".," and before2.isdigit():
            return False  # ตัดหน้าทศนิยมหรือหลักพัน
        if before.isspace() and at(skip(a - 1, -1)).isdigit() and re.match(r"\d{3}(?!\d)", text[a:a + 4]):
            return False  # หลักพันคั่นด้วยช่องว่าง "1 234" ยกแค่ "234"
    if last.isdigit():
        if after in ".," and after2.isdigit():
            return False  # ตัดทศนิยมหรือหลักพัน
        if after == "%" or (raw_after == " " and after2 == "%") or (raw_after in "/" + HYPHEN + DASH and after2.isdigit()):
            return False  # ตัด % หรือส่วนหลังของ 1/4, 3-4
        n = skip(b + 1, 1)
        if after.isspace() and re.match(r"\d{3}(?!\d)", "".join(same(c) for c in text[n:n + 4])):
            return False  # หลักพันคั่นด้วยช่องว่าง "EUR 3 234" ยกแค่ "EUR 3"
    return True


def find_quote(quote, body, squeezed, where):
    """None = พบในเนื้อเอกสารแบบเต็มคำ · ข้อความ = เหตุที่ไม่ผ่าน"""
    q, _ = squeeze(quote)
    at, seen = squeezed.find(q), False
    while at >= 0:
        seen = True
        if whole_words(body, where[at], where[at + len(q) - 1]):
            return None
        at = squeezed.find(q, at + 1)
    if seen:
        return "quote starts or ends in the middle of a word or number of the document (copy whole words and whole numbers, with their minus sign and decimals, exactly as in the fetched text)"
    return "quote not found in the document text (copy the sentence exactly as in the fetched text, do not translate or reword)"


def read_cover(path, body):
    """อ่านไฟล์ใบปะหน้าที่ AI เขียน ตรวจรูปแบบ และตรวจว่าทุกบรรทัด อ้าง: อยู่ในเนื้อเอกสารจริง
    คืน (ข้อความใบปะหน้าที่จะเขียนลงไฟล์, None, คำเตือน) หรือ (None, ข้อความ ERROR, [])"""
    try:
        raw = pathlib.Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        return None, f"ERROR cover file cannot be read: {path} ({type(e).__name__}) (write it as UTF-8 text before running --make)", []
    rows = []
    for n, line in enumerate(raw.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        m = COVER_LINE.match(line)
        if not m:
            return None, f"ERROR cover line {n} must start with one of: {', '.join(k + ':' for k in COVER_KEYS)}", []
        key, val = m.group(1), m.group(2).strip()
        if not val:
            return None, f"ERROR cover line {n} has no text after {key}:", []
        rows.append((n, key, val))
    for key in ("เหตุที่เลือก", "สิ่งที่เปลี่ยน", "วันติดตามข่าว"):
        if sum(1 for _, k, _ in rows if k == key) != 1:
            return None, f"ERROR cover needs exactly one line {key}:", []
    facts = sum(1 for _, k, _ in rows if k == "ข้อเท็จจริง")
    if not 1 <= facts <= FACTS_MAX:
        return None, f"ERROR cover needs 1 to {FACTS_MAX} lines ข้อเท็จจริง: (found {facts})", []
    squeezed, where = squeeze(body)
    lines, count, used, warns = [], 0, set(), []
    for i, (n, key, val) in enumerate(rows):
        before = rows[i - 1][1] if i else None
        after = rows[i + 1][1] if i + 1 < len(rows) else None
        if key == "อ้าง":
            claim = rows[i - 1] if i else None
            if before not in ("ข้อเท็จจริง", "สิ่งที่เปลี่ยน") or (before == "สิ่งที่เปลี่ยน" and claim[2] == NOT_STATED):
                return None, f"ERROR cover line {n}: อ้าง: must come right after a ข้อเท็จจริง: line or a สิ่งที่เปลี่ยน: line that states a change", []
            quote = val.strip("\"'“”‘’ ")
            small = squeeze(quote)[0]
            if not QUOTE_MIN <= len(small) <= QUOTE_MAX:
                return None, f"ERROR cover line {n}: quote must be {QUOTE_MIN} to {QUOTE_MAX} characters, spaces not counted (found {len(small)})", []
            if small in used:
                return None, f"ERROR cover line {n}: this quote is already used by another line (each ข้อเท็จจริง: needs its own sentence from the document)", []
            used.add(small)
            problem = find_quote(quote, body, squeezed, where)
            if problem:
                return None, f"ERROR cover line {n}: {problem}", []
            missing = [d for d in DIGITS.findall(claim[2]) if d.strip(".,") not in {x.strip(".,") for x in DIGITS.findall(quote)}]
            if missing:
                warns.append(f"WARN cover line {claim[0]}: number {', '.join(missing)} is not in its quote on line {n} (numbers in a {claim[1]}: line must come from its quote; fix the cover and run again unless the quote spells the number in words)")
            lines.append(f'  อ้าง: "{quote}"')
            continue
        needs_quote = key == "ข้อเท็จจริง" or (key == "สิ่งที่เปลี่ยน" and val != NOT_STATED)
        if needs_quote and after != "อ้าง":
            hint = f" (or write exactly: {key}: {NOT_STATED})" if key == "สิ่งที่เปลี่ยน" else ""
            return None, f"ERROR cover line {n}: {key}: must be followed by one อ้าง: line{hint}", []
        if key == "ข้อเท็จจริง":
            count += 1
            lines.append(f"ข้อเท็จจริง {count}: {val}")
        else:
            lines.append(f"{key}: {val}")
    title = "=== ใบปะหน้า (AI เขียน ไม่ใช่ข้อความของต้นทาง · สคริปต์ตรวจเฉพาะว่าประโยคในบรรทัด อ้าง: อยู่ในเนื้อเอกสารด้านล่าง บรรทัดอื่นเป็นคำอธิบายของ AI ให้เทียบกับประโยคที่อ้างก่อนใช้) ==="
    return title + "\n" + "\n".join(lines), None, warns


def make(argv):
    """เขียนไฟล์ผลงาน · ถ้าไม่สำเร็จ ลบไฟล์ผลงานชื่อเดียวกันที่ค้างจากรอบก่อน (ERROR = ไม่มีไฟล์)"""
    code = make_file(argv)
    if code and argv:
        old = pathlib.Path(argv[0])
        try:  # ลบเฉพาะไฟล์ผลงานที่สคริปต์นี้เขียน (บรรทัดแรกขึ้นต้นด้วย Source:) ไฟล์อื่นไม่แตะ
            ours = old.suffix.lower() == ".md" and old.is_file() and old.open(encoding="utf-8", errors="replace").readline().startswith("Source: ")
        except OSError:
            ours = False
        if ours:
            try:
                old.unlink()
                print(f"removed earlier file {old.as_posix()} (no output file exists now)")
            except OSError as e:
                print(f"ERROR earlier file is still there and could not be removed: {old.as_posix()} ({type(e).__name__})")
    return code


def make_file(argv):
    opts = {"--url": [], "--source": [], "--document": [], "--published": [], "--start": [], "--end": [], "--attach": [], "--page": [], "--cover": []}
    if len(argv) < 1 or len(argv) % 2 != 1:
        print("ERROR usage: --make <output.md> [--page <URL>] --url <URL> --source ... --document ... --published ... [--start ...] [--end ...] [--attach <URL>] [--cover <cover.txt>]")
        return 2
    out = pathlib.Path(argv[0])
    for key, val in zip(argv[1::2], argv[2::2]):
        if key not in opts:
            print(f"ERROR unknown option {key}")
            return 2
        opts[key].append(val.strip())
    for key in ("--url", "--source", "--document", "--published"):
        if not opts[key] or not all(opts[key]):
            print(f"ERROR missing {key}")
            return 2
    for key in ("--source", "--document", "--published", "--start", "--end", "--page", "--cover"):
        if len(opts[key]) > 1:
            print(f"ERROR {key} given more than once")
            return 2
    if opts["--page"] and not opts["--page"][0]:
        print("ERROR missing --page")
        return 2
    for key in ("--source", "--document", "--published"):
        if "\n" in opts[key][0]:
            print(f"ERROR {key} must be one line")
            return 2
    when = now_ict()
    work = pathlib.Path("งาน")
    page_links = []  # (ข้อความลิงก์, ที่อยู่เต็ม) จากหน้า HTML ที่ดึง ใช้ตั้งชื่อแต่ละส่วน

    def fetch(url, tag):
        """คืน (ข้อความ, None, เป็นหน้า HTML) หรือ (None, ข้อความ ERROR, None)"""
        raw, kind, problem = download(url)
        if raw is None:
            return None, f"ERROR {problem} url={url}", None
        if raw[:5] != b"%PDF-" and is_html(raw, kind):  # PDF บางเว็บส่งชนิดเป็น html
            found = []
            text = html_text(raw, kind, found)
            page_links.extend((name, urllib.parse.urljoin(url, href)) for name, href in found)
            html = True
        elif raw[:5] == b"%PDF-":
            try:
                work.mkdir(parents=True, exist_ok=True)
                pdf_path = work / f"_make_{tag}.pdf"
                pdf_path.write_bytes(raw)
                pages, bad = pdf_pages(pdf_path)
            except Exception as e:  # noqa: BLE001
                return None, f"ERROR pdf text not readable ({type(e).__name__}) url={url}", None
            if bad:
                return None, f"ERROR pdf pages not readable: {bad} of {len(pages)} url={url}", None
            text = "\n\n".join(clean_pdf(p) for p in pages if p)
            html = False
        else:
            return None, f"ERROR not html or pdf type={kind} url={url}", None
        if not text.strip():
            return None, f"ERROR no text url={url}", None
        return text, None, html

    main_page = opts["--page"][0] if opts["--page"] else None
    if main_page:
        raw, kind, problem = download(main_page)
        if raw is None:
            print(f"ERROR {problem} url={main_page} (หน้าหลัก --page)")
            return 1
        if raw[:5] == b"%PDF-" or not is_html(raw, kind):
            print(f"ERROR --page must be the HTML page that announces this document, got type={kind or 'not html'} url={main_page}")
            return 1
        found = []
        html_text(raw, kind, found)
        page_links.extend((name, urllib.parse.urljoin(main_page, href)) for name, href in found)

    parts = []  # (URL, ข้อความ)
    for n, url in enumerate(opts["--url"], 1):
        text, err, html = fetch(url, n)
        if err:
            print(err)
            return 1
        if n == 1 and not main_page:
            if not html:
                print("ERROR first --url is not an HTML page: add --page \"<URL of the HTML page that announces this document>\"")
                return 1
            main_page = url
        parts.append((url, text))
    attached = []
    for n, url in enumerate(opts["--attach"], 1):
        text, err, _ = fetch(url, f"attach_{n}")
        if err:
            print(err + " (ไฟล์แนบ --attach)")
            return 1
        attached.append((url, text.strip()))

    def bare(u):
        return u.split("#")[0].strip()

    def label(url):
        if bare(url) == bare(main_page):
            return "หน้าหลัก"
        tail = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1])
        for name, full in page_links:
            if name and bare(full) == bare(url):
                # ข้อความลิงก์บางหน้าเป็นคำกลาง ๆ (เช่น "เอกสารในรูปแบบ PDF") จึงต่อชื่อไฟล์ไว้ด้วย
                return f"{name} ({tail})" if tail and tail not in name else name
        return tail or url

    # ตัด --start/--end บนข้อความทุกส่วนต่อกัน แล้วแบ่งคืนเป็นรายส่วน เพื่อใส่หัวคั่นก่อนแต่ละส่วนที่ยังมีเนื้อ
    page = "\n\n".join(text for _, text in parts)
    spans, pos = [], 0
    for _, text in parts:
        spans.append((pos, pos + len(text)))
        pos += len(text) + 2
    s, e = 0, len(page)
    if opts["--start"]:
        hits = find_all(page, opts["--start"][0])
        if not hits:
            print("ERROR --start text not found in page (copy a short phrase exactly as in the fetched text)")
            return 1
        s = hits[0].start()
    if opts["--end"]:
        hits = [h for h in find_all(page, opts["--end"][0]) if h.start() >= s]
        if not hits:
            print("ERROR --end text not found after --start (copy a short phrase exactly as in the fetched text)")
            return 1
        e = hits[-1].end()
    kept, skipped = [], []
    for (url, _), (a, b) in zip(parts, spans):
        seg = page[max(a, s):min(b, e)].strip()
        (kept if seg else skipped).append((url, seg))
    main_chars = sum(len(seg) for _, seg in kept)
    if main_chars < 200:
        print(f"ERROR body too short body_chars={main_chars} (check --start/--end)")
        return 1
    sections = [(label(url), url, seg) for url, seg in kept]
    sections += [("ไฟล์แนบ · " + label(url), url, text) for url, text in attached]
    listing = "\n".join(f"- ส่วนที่ {k} · {name} · {url}" for k, (name, url, _) in enumerate(sections, 1))
    body = "\n\n".join(f"=== ส่วนที่ {k} · {name} · {url} ===\n\n{text}" for k, (name, url, text) in enumerate(sections, 1))
    head = "\n".join((
        f"Source: {opts['--source'][0]}",
        f"Document: {opts['--document'][0]}",
        f"Published: {opts['--published'][0]}",
        f"URL: {main_page}",
        f"Retrieved: {when}",
    ))
    cover, cover_warns = "", []
    if opts["--cover"]:
        if not opts["--cover"][0]:
            print("ERROR missing --cover")
            return 2
        text, problem, cover_warns = read_cover(opts["--cover"][0], "\n\n".join(text for _, _, text in sections))
        if problem:
            print(problem)
            return 1
        cover = text + "\n\n"
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(head + "\n\nส่วนของเอกสาร (เรียงตามลำดับในไฟล์นี้):\n" + listing + "\n\n" + cover + body + "\n")
    except OSError as e:
        print(f"ERROR cannot write {out} ({type(e).__name__})")
        return 1

    def one(x):
        return re.sub(r"\s+", " ", x).strip()

    linked = {bare(full) for name, full in page_links}
    for name, url, _ in sections:
        if bare(url) != bare(main_page) and bare(url) not in linked:
            print(f"WARN main page has no link to this part (check --page is the page that announces this document): {url}")
    for url, _ in skipped:
        print(f"WARN --url has no text between --start and --end, left out of the file: {url}")
    print(f"OK_MADE urls={len(opts['--url'])} attachments={len(attached)} parts={len(sections)} page_chars={len(page)} main_chars={main_chars} body_chars={len(body)} retrieved=\"{when}\" saved={out.as_posix()}")
    for warn in cover_warns:
        print(warn)
    if cover:
        print(f"cover: facts={cover.count(chr(10) + 'ข้อเท็จจริง ')} quotes={cover.count('  อ้าง: ')} all quotes found in document")
    print(f"main_page: {main_page}")
    for k, (name, url, _) in enumerate(sections, 1):
        print(f"part {k}: {name} · {url}")
    print("first: " + one(sections[0][2][:160]))
    print("last: " + one(body[-160:]))
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if len(sys.argv) > 1 and sys.argv[1] == "--make":
        return make(sys.argv[2:])
    if len(sys.argv) != 3:
        print("usage: python fetch_text.py <URL> <output file>")
        return 2
    url, out = sys.argv[1], pathlib.Path(sys.argv[2])
    when = now_ict()
    out.parent.mkdir(parents=True, exist_ok=True)
    raw, kind, problem = download(url)
    if raw is None:
        print(f"ERROR {problem} url={url}")
        return 1
    if not is_html(raw, kind):
        if raw[:5] == b"%PDF-":
            pdf_path = out.with_name(out.name + ".pdf")
            pdf_path.write_bytes(raw)
            try:
                pages, bad = pdf_pages(pdf_path)
                text = "\n\n".join(f"[page {n}]\n{clean_pdf(tx)}" for n, tx in enumerate(pages, 1))
                out.write_text(text, encoding="utf-8")
                warn = f" unreadable_pages={bad}" if bad else ""
                print(f"OK_PDF bytes={len(raw)} pages={len(pages)} text_chars={len(text)}{warn} retrieved=\"{when}\" saved={out} raw={pdf_path}")
                return 0
            except Exception as e:  # noqa: BLE001
                print(f"NOT_HTML type=pdf bytes={len(raw)} saved={pdf_path} (no text: {type(e).__name__})")
                return 0
        out.write_bytes(raw)
        print(f"NOT_HTML type={kind} bytes={len(raw)} saved={out}")
        return 0
    links = []
    text = html_text(raw, kind, links)
    seen, listed = set(), []
    for name, href in links:
        full = urllib.parse.urljoin(url, href)
        if full not in seen:
            seen.add(full)
            listed.append(f"- {name or '(ไม่มีข้อความลิงก์)'} → {full}")
    if listed:
        # ข้อความลิงก์ในเนื้อหน้า (เช่น "ตารางแนบ 1") ไม่บอกว่าไฟล์อยู่ที่ไหน จึงแสดงที่อยู่ไฟล์ท้ายไฟล์ดูหน้า (ไม่ไปอยู่ในไฟล์ผลงาน --make)
        text += "\n\n=== ลิงก์ไฟล์เอกสารในหน้านี้ (ข้อความลิงก์ → ที่อยู่ไฟล์) ===\n" + "\n".join(listed)
    out.write_text(text, encoding="utf-8")
    print(f"OK bytes={len(raw)} text_chars={len(text)} doc_links={len(listed)} retrieved=\"{when}\" saved={out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
