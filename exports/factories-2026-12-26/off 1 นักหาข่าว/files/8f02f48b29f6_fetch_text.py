"""ดึงหน้าเว็บทางการแล้วแปลงเป็นข้อความตรงต้นฉบับ (ไม่ผ่าน AI)
ดูหน้า: python เครื่องมือ/fetch_text.py <URL> <ไฟล์ปลายทาง.txt>
หน้า HTML = แปลงเป็นข้อความ (ตารางเป็นแถว Markdown ช่องคั่นด้วย " | ") · PDF = ถอดข้อความทีละหน้า (พิมพ์ OK_PDF) และเก็บไฟล์ดิบไว้ข้างกัน · ชนิดอื่น = บันทึกไฟล์ดิบ (พิมพ์ NOT_HTML)
พิมพ์: ขนาดที่ดาวน์โหลด จำนวนตัวอักษรของข้อความที่ได้ และ retrieved= เวลาที่ดึงตามเวลาไทย

เขียนไฟล์ผลงานเอง (หัวแหล่งที่มา 5 บรรทัด + เนื้อเอกสารที่ดึงมา ไม่ผ่าน AI):
  python เครื่องมือ/fetch_text.py --make <ไฟล์ผลงาน.md> --url <URL> [--url <URL หน้าต่อ>] --source "..." --document "..." --published "..." [--start "คำขึ้นต้นเนื้อเอกสาร"] [--end "คำปิดท้ายเนื้อเอกสาร"]
--start / --end = ข้อความสั้น ๆ จากหน้าเว็บ ใช้เป็นจุดตัดเมนูและส่วนหัวท้ายเว็บ (เก็บตั้งแต่ --start ตัวแรก ถึง --end ตัวสุดท้าย) ไม่ใส่ = เก็บทั้งหน้า
สำเร็จพิมพ์ OK_MADE พร้อม body_chars= และบรรทัด first: / last: · ไม่สำเร็จพิมพ์ ERROR และไม่เขียนไฟล์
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
import urllib.error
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

    def handle_endtag(self, tag):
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


def html_text(raw, kind):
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
        if text is None:
            text = other_reader_page(pdf_path, n)
        if text is None:
            bad.append(n + 1)
            text = ""
        pages.append(text.strip())
    return pages, bad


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


def make(argv):
    opts = {"--url": [], "--source": [], "--document": [], "--published": [], "--start": [], "--end": []}
    if len(argv) < 1 or len(argv) % 2 != 1:
        print("ERROR usage: --make <output.md> --url <URL> --source ... --document ... --published ... [--start ...] [--end ...]")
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
    for key in ("--source", "--document", "--published", "--start", "--end"):
        if len(opts[key]) > 1:
            print(f"ERROR {key} given more than once")
            return 2
    for key in ("--source", "--document", "--published"):
        if "\n" in opts[key][0]:
            print(f"ERROR {key} must be one line")
            return 2
    when = now_ict()
    work = pathlib.Path("งาน")
    parts = []
    for n, url in enumerate(opts["--url"], 1):
        raw, kind, problem = download(url)
        if raw is None:
            print(f"ERROR {problem} url={url}")
            return 1
        if is_html(raw, kind):
            parts.append(html_text(raw, kind))
        elif raw[:5] == b"%PDF-":
            try:
                work.mkdir(parents=True, exist_ok=True)
                pdf_path = work / f"_make_{n}.pdf"
                pdf_path.write_bytes(raw)
                pages, bad = pdf_pages(pdf_path)
            except Exception as e:  # noqa: BLE001
                print(f"ERROR pdf text not readable ({type(e).__name__}) url={url}")
                return 1
            if bad:
                print(f"ERROR pdf pages not readable: {bad} of {len(pages)} url={url}")
                return 1
            parts.append("\n\n".join(p for p in pages if p))
        else:
            print(f"ERROR not html or pdf type={kind} url={url}")
            return 1
        if not parts[-1].strip():
            print(f"ERROR no text url={url}")
            return 1
    page = "\n\n".join(parts)
    body = page
    if opts["--start"]:
        hits = find_all(body, opts["--start"][0])
        if not hits:
            print("ERROR --start text not found in page (copy a short phrase exactly as in the fetched text)")
            return 1
        body = body[hits[0].start():]
    if opts["--end"]:
        hits = find_all(body, opts["--end"][0])
        if not hits:
            print("ERROR --end text not found after --start (copy a short phrase exactly as in the fetched text)")
            return 1
        body = body[:hits[-1].end()]
    body = body.strip()
    if len(body) < 200:
        print(f"ERROR body too short body_chars={len(body)} (check --start/--end)")
        return 1
    head = "\n".join((
        f"Source: {opts['--source'][0]}",
        f"Document: {opts['--document'][0]}",
        f"Published: {opts['--published'][0]}",
        f"URL: {' ; '.join(opts['--url'])}",
        f"Retrieved: {when}",
    ))
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(head + "\n\n" + body + "\n")
    except OSError as e:
        print(f"ERROR cannot write {out} ({type(e).__name__})")
        return 1

    def one(s):
        return re.sub(r"\s+", " ", s).strip()

    print(f"OK_MADE urls={len(opts['--url'])} page_chars={len(page)} body_chars={len(body)} retrieved=\"{when}\" saved={out.as_posix()}")
    print("first: " + one(body[:160]))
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
                text = "\n\n".join(f"[page {n}]\n{tx}" for n, tx in enumerate(pages, 1))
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
    text = html_text(raw, kind)
    out.write_text(text, encoding="utf-8")
    print(f"OK bytes={len(raw)} text_chars={len(text)} retrieved=\"{when}\" saved={out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
