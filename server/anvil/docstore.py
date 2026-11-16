"""📄 คลังเอกสาร, the document store (phase 7 item 81).

Boxes ask for documents by URL (`document_requests[]` in the file they pass on). A 📄 box (code only, no AI) looks the
URL up here first and fetches it only when it is not here yet. Every original is kept by sha256; when the same URL
gives other bytes later, that is a new version and the old one stays. The text of each version is read once, page by
page ("[หน้า N]"), so every box quotes the same words and can point back to the page of the original.

A site that turns automated clients away (a bot-check page, 403, 429) is not worked around: the request is noted as
wanted, and someone on the team opens it in a browser and drops the file into the store.

One store for every factory: the same SET announcement is the same document wherever it is used.
"""

from __future__ import annotations

import hashlib
import io
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from typing import Any

TH = timezone(timedelta(hours=7))
FETCH_MAX = 40 * 1024 * 1024  # bytes of one document
FETCH_TIMEOUT = 30
USER_AGENT = "ANVIL-documents/1.0 (news research; one request per document)"
TEXT_MAX = 3_000_000  # characters kept from one document
# how the text was read; a stored document read by an older way is read again the next time it is looked up
# 2 (15 Nov 2026, Codex on FMT): a page the layout reading gives nothing for is read the plain way
READER = 2

# --------------------------------------------------------------------------------------------- Thai text

# Thai PDFs often store the shifted forms of vowels and tone marks in the Private Use Area (the Adobe/Microsoft
# Thai PUA): read as they are, the words come out with missing or odd marks. Map them back to the plain letters.
THAI_PUA = {
    0xF700: 0x0E10, 0xF701: 0x0E34, 0xF702: 0x0E35, 0xF703: 0x0E36, 0xF704: 0x0E37,
    0xF705: 0x0E48, 0xF706: 0x0E49, 0xF707: 0x0E4A, 0xF708: 0x0E4B, 0xF709: 0x0E4C,
    0xF70A: 0x0E48, 0xF70B: 0x0E49, 0xF70C: 0x0E4A, 0xF70D: 0x0E4B, 0xF70E: 0x0E4C,
    0xF70F: 0x0E0D, 0xF710: 0x0E31, 0xF711: 0x0E4D, 0xF712: 0x0E47, 0xF713: 0x0E48,
    0xF714: 0x0E49, 0xF715: 0x0E4A, 0xF716: 0x0E4B, 0xF717: 0x0E4C, 0xF718: 0x0E38,
    0xF719: 0x0E39, 0xF71A: 0x0E3A,
}
THAI = re.compile(r"[฀-๿]")
# marks that sit above or below a letter: they never start a word
MARK = "ัิ-ฺ็-๎"
MARK_ALONE = re.compile(rf"(?:^|(?<=[^฀-๿]))[{MARK}]", re.M)  # a mark right after a non-Thai character
MARK_TWICE = re.compile(r"[่-๋]{2,}")
MOJIBAKE = re.compile(r"à¸|à¹")  # UTF-8 Thai read as Latin-1


def fix_thai(text: str) -> tuple[str, int]:
    """(text with the PUA forms mapped back and sara am joined, how many characters were changed)"""
    n = sum(text.count(chr(k)) for k in THAI_PUA)
    if n:
        text = text.translate(THAI_PUA)
    # sara am written as nikhahit + sara aa, sometimes with the tone mark between: ก ํ ่ า → ก ่ ำ
    joined = re.subn(r"ํ([่-๋]?)า", lambda m: m.group(1) + "ำ", text)
    text, n2 = joined
    return text, n + n2


def text_quality(text: str, pages: int) -> dict[str, Any]:
    """อ่านได้ / สระเพี้ยน / ไม่มีข้อความ, with the counts it was judged on (so a reader can see why)."""
    body = re.sub(r"\[(?:หน้า|ส่วน) \d+\]", "", text)
    words = len(body.split())
    thai = len(THAI.findall(body))
    odd = len(MARK_ALONE.findall(body)) + len(MARK_TWICE.findall(body)) + body.count("�") \
        + len(MOJIBAKE.findall(body)) + sum(1 for c in body if 0xF700 <= ord(c) <= 0xF8FF)
    out: dict[str, Any] = {"words": words, "thai_chars": thai, "odd_marks": odd}
    if words < max(5, 20 * max(pages, 1)) and len(body.strip()) < 200 * max(pages, 1):
        out.update(status="no_text", note="แทบไม่มีข้อความ อาจเป็นภาพสแกน ต้องเปิดต้นฉบับอ่านเอง")
    elif thai and odd / thai > 0.01:
        out.update(status="garbled", note="สระหรือวรรณยุกต์ไทยเพี้ยนบางจุด ตัวเลขและคำสำคัญต้องเทียบกับต้นฉบับ")
    else:
        out.update(status="ok", note="")
    return out


# --------------------------------------------------------------------------------------------- reading text

class _Heard:
    """What pypdf says while it reads (e.g. "Rotated text discovered"), kept for the reader instead of printed."""
    def __init__(self) -> None:
        import logging
        self.lines: list[str] = []
        self.log = logging.getLogger("pypdf")
        self.h = logging.Handler()
        self.h.emit = lambda r: self.lines.append(r.getMessage())  # type: ignore[method-assign]

    def __enter__(self):
        self.old = self.log.propagate
        self.log.addHandler(self.h)
        self.log.propagate = False
        return self

    def __exit__(self, *a):
        self.log.removeHandler(self.h)
        self.log.propagate = self.old


def pdf_pages(data: bytes) -> tuple[list[str], dict[str, Any]]:
    """(text of each page, the PDF's own info); raises ValueError for a file that is not a readable PDF."""
    with _Heard() as heard:
        pages, info = _pdf_pages(data)
    if any("Rotated text" in m for m in heard.lines):
        info["rotated"] = True  # sideways text (chart labels, stamps) is left out of the text
    return pages, info


def _pdf_pages(data: bytes) -> tuple[list[str], dict[str, Any]]:
    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
    except ImportError:  # pragma: no cover - listed in requirements.txt
        raise ValueError("Server ยังไม่ได้ติดตั้ง pypdf (pip install -r server/requirements.txt)") from None
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                raise ValueError("PDF นี้ใส่รหัสผ่านไว้ อ่านไม่ได้") from None
        pages, plain = [], 0
        for page in reader.pages:
            try:
                # layout keeps the columns of a table apart, so a figure stays on the line of its heading
                t = page.extract_text(extraction_mode="layout") or ""
            except Exception:
                t = ""
            if not t.strip():
                # some PDFs give nothing the layout way and all their words the plain way (FMT's 268-page
                # IFA opinion, 15 Nov 2026): a page is only called empty when neither way finds text
                try:
                    t = page.extract_text() or ""
                except Exception:
                    t = ""
                plain += bool(t.strip())
            pages.append("\n".join(line.rstrip() for line in t.splitlines()).strip("\n"))
        info: dict[str, Any] = {"plain_pages": plain} if plain else {}
        try:
            meta = reader.metadata or {}
            for k in ("/CreationDate", "/ModDate", "/Title", "/Producer"):
                if meta.get(k):
                    info[k[1:]] = str(meta.get(k))
        except Exception:
            pass
        return pages, info
    except (PdfReadError, KeyError, TypeError, ValueError) as e:
        if isinstance(e, ValueError) and "รหัสผ่าน" in str(e):
            raise
        raise ValueError(f"เปิดไฟล์ PDF ไม่ได้ ({type(e).__name__})") from None


class _Html(HTMLParser):
    """Headings, paragraphs, list items and table rows of a page; scripts, styles and menus left out."""
    SKIP = {"script", "style", "noscript", "nav", "footer", "header", "svg", "form"}
    BLOCK = {"p", "div", "li", "br", "tr", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6", "table", "dd", "dt"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0
        self.cell = False
        self.title = ""
        self._in_title = False
        self.meta: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self.skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "meta" and (a.get("property") or a.get("name")) and a.get("content"):
            self.meta[(a.get("property") or a.get("name") or "").lower()] = a["content"]
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") and not self.skip:
            self.parts.append("\n\n## ")
        elif tag in ("td", "th") and not self.skip:
            self.parts.append(" | " if self.cell else "")
            self.cell = True
        elif tag in self.BLOCK and not self.skip:
            self.parts.append("\n")
            if tag == "tr":
                self.cell = False

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in self.BLOCK and not self.skip:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self.skip:
            self.parts.append(data)


def html_sections(data: bytes, charset: str | None) -> tuple[list[str], dict[str, Any]]:
    """(text of each section, page info): a section starts at each heading, so "[ส่วน N]" points somewhere."""
    for enc in [charset, "utf-8", "cp874", "latin-1"]:
        if not enc:
            continue
        try:
            text = data.decode(enc)
            break
        except (LookupError, UnicodeDecodeError):
            continue
    p = _Html()
    p.feed(text)
    raw = re.sub(r"[ \t\r\f\v]+", " ", "".join(p.parts))
    raw = re.sub(r"\n\s*\n\s*\n+", "\n\n", "\n".join(line.strip() for line in raw.splitlines())).strip()
    sections, cur = [], []
    for line in raw.splitlines():
        if line.startswith("## ") and cur:
            sections.append("\n".join(cur).strip())
            cur = []
        cur.append(line)
    if cur:
        sections.append("\n".join(cur).strip())
    info = {k: v for k, v in (("title", p.title.strip()),
                              ("published", p.meta.get("article:published_time") or p.meta.get("date") or "")) if v}
    return [s for s in sections if s], info


def read_text(data: bytes, content_type: str, url: str) -> dict[str, Any]:
    """{kind, text, pages, info, fixed, quality}; text is "[หน้า N]" (PDF) or "[ส่วน N]" (web page) blocks."""
    ct = (content_type or "").lower()
    head = data[:1024].lstrip()
    if head.startswith(b"%PDF") or "pdf" in ct:
        parts, info = pdf_pages(data)
        kind, tag = "pdf", "หน้า"
    elif "html" in ct or head[:1].startswith(b"<"):
        m = re.search(r"charset=([\w-]+)", ct)
        parts, info = html_sections(data, m.group(1) if m else None)
        kind, tag = "html", "ส่วน"
    elif ct.startswith("text/") or "json" in ct:
        parts, info = [data.decode("utf-8", "replace")], {}
        kind, tag = "text", "ส่วน"
    else:
        raise ValueError(f"ยังอ่านไฟล์ชนิดนี้ไม่ได้ ({content_type or 'ไม่บอกชนิด'})")
    fixed = 0
    blocks = []
    for i, t in enumerate(parts, 1):
        t, n = fix_thai(t)
        fixed += n
        blocks.append(f"[{tag} {i}]\n{t}\n")
    text = "\n".join(blocks)
    if len(text) > TEXT_MAX:
        text = text[:TEXT_MAX] + "\n(ข้อความยาวเกิน ตัดไว้แค่นี้ ต้นฉบับยังครบในคลัง)\n"
    q = text_quality(text, len(parts))
    if fixed:
        q["thai_fixed"] = fixed
    plain = info.pop("plain_pages", 0)
    if plain:
        q["plain_pages"] = plain
        q["note"] = (q["note"] + " · " if q["note"] else "") + \
            f"{plain} หน้าอ่านแบบธรรมดา ตัวเลขในตารางอาจไม่ตรงคอลัมน์ เทียบกับต้นฉบับก่อนอ้าง"
    if info.pop("rotated", False):
        q["note"] = (q["note"] + " · " if q["note"] else "") + "มีข้อความแนวตั้งบางส่วน (เช่น ป้ายในกราฟ) ที่ไม่ได้อยู่ในข้อความ"
    return {"kind": kind, "text": text, "pages": len(parts), "info": info, "quality": q}


# --------------------------------------------------------------------------------------------- when published

SET_NAME = re.compile(r"NWS(\d{2})(\d{2})(\d{4})(\d{2})(\d{2})(\d{2})")
PDF_DATE = re.compile(r"D:(\d{4})(\d{2})(\d{2})(\d{2})?(\d{2})?(\d{2})?(?:([+-])(\d{2})'?(\d{2})?)?")


def published(url: str, info: dict[str, Any], last_modified: str | None) -> list[dict[str, str]]:
    """Every hint of when the document came out, each with where it came from; the first is the one used.
    None of them is proof that it was out before a cut-off: the box reading it decides that."""
    out = []
    m = SET_NAME.search(urllib.parse.unquote(url or ""))
    if m:
        d, mo, y, h, mi, s = (int(x) for x in m.groups())
        try:
            out.append({"at": datetime(y, mo, d, h, mi, s, tzinfo=TH).isoformat(), "from": "เลขเวลาในชื่อไฟล์ SET (เวลาไทย)"})
        except ValueError:
            pass
    for key, label in (("published", "วันที่ที่หน้าเว็บระบุ"), ("CreationDate", "วันสร้างที่บันทึกใน PDF")):
        v = info.get(key)
        if not v:
            continue
        pm = PDF_DATE.search(v)
        if pm:
            y, mo, d = int(pm.group(1)), int(pm.group(2)), int(pm.group(3))
            h, mi, s = (int(pm.group(i) or 0) for i in (4, 5, 6))
            tz = TH
            if pm.group(7):
                off = timedelta(hours=int(pm.group(8)), minutes=int(pm.group(9) or 0))
                tz = timezone(off if pm.group(7) == "+" else -off)
            try:
                out.append({"at": datetime(y, mo, d, h, mi, s, tzinfo=tz).isoformat(), "from": label})
            except ValueError:
                pass
        else:
            out.append({"at": str(v)[:40], "from": label})
    if last_modified:
        try:
            from email.utils import parsedate_to_datetime
            out.append({"at": parsedate_to_datetime(last_modified).isoformat(), "from": "Last-Modified ที่เว็บตอบมา"})
        except (TypeError, ValueError):
            pass
    return out


# --------------------------------------------------------------------------------------------- fetching

BOT_SIGNS = ((b"_incapsula_resource", "Incapsula"), (b"cf-chl", "Cloudflare"), (b"challenge-platform", "Cloudflare"),
             (b"cf-browser-verification", "Cloudflare"), (b"g-recaptcha", "CAPTCHA"), (b"hcaptcha", "CAPTCHA"),
             (b"perimeterx", "PerimeterX"), (b"datadome", "DataDome"))


def turned_away(status: int, content_type: str, body: bytes, url: str) -> str | None:
    """Why the site did not give the document to a program, or None when it did."""
    if status in (401, 403, 407, 429, 451):
        return f"เว็บไม่ให้โปรแกรมโหลด (ตอบ {status})"
    if status >= 400:
        return None  # an ordinary failure (404, 500): not a bot check
    looks_html = "html" in (content_type or "").lower() or body[:200].lstrip()[:1] == b"<"
    if looks_html:
        low = body[:30000].lower()
        for sign, name in BOT_SIGNS:
            if sign in low:
                return f"เว็บส่งหน้ากันโปรแกรมอัตโนมัติ ({name}) แทนเอกสาร"
        if urllib.parse.urlparse(url).path.lower().endswith(".pdf") and len(body) < 4096:
            return "ขอ PDF แต่ได้หน้าเว็บสั้นๆ แทน (น่าจะเป็นหน้ากันโปรแกรมอัตโนมัติ)"
    return None


def fetch(url: str, timeout: float = FETCH_TIMEOUT) -> dict[str, Any]:
    """One plain GET under ANVIL's own name: {status, final_url, content_type, last_modified, body}.
    No cookies kept, no scripts run: a site that asks for a browser gets an honest "no" back."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/pdf,text/html;q=0.9,*/*;q=0.5"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        status = r.status
    except urllib.error.HTTPError as e:
        r, status = e, e.code
    with r:
        body = r.read(FETCH_MAX + 1)
        if len(body) > FETCH_MAX:
            raise ValueError(f"เอกสารใหญ่เกิน {FETCH_MAX // 1024 // 1024} MB")
        return {"status": status, "final_url": r.geturl() if hasattr(r, "geturl") else url,
                "content_type": r.headers.get("Content-Type") or "", "last_modified": r.headers.get("Last-Modified"),
                "body": body}


# --------------------------------------------------------------------------------------------- the store

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _blob(db, data: bytes) -> str:
    import gridfs
    digest = hashlib.sha256(data).hexdigest()
    if not db["blobs.files"].find_one({"filename": digest}, {"_id": 1}):
        gridfs.GridFSBucket(db, bucket_name="blobs").upload_from_stream(digest, data)
    return digest


def _read_blob(db, digest: str) -> bytes:
    import gridfs
    return gridfs.GridFSBucket(db, bucket_name="blobs").open_download_stream_by_name(digest).read()


def public(doc: dict[str, Any], version: dict[str, Any] | None = None) -> dict[str, Any]:
    """What a box gets back about one stored version."""
    v = version or {}
    cap = v.get("captured_at") or doc.get("first_captured_at")
    if isinstance(cap, datetime) and cap.tzinfo is None:
        cap = cap.replace(tzinfo=timezone.utc)  # Mongo gives back UTC without saying so
    return {
        "sha256": doc["_id"], "kind": doc.get("kind"), "content_type": doc.get("content_type"), "size": doc.get("size"),
        "pages": doc.get("pages"), "text_sha256": doc.get("text_sha256"), "text_quality": doc.get("quality"),
        "published_at": (doc.get("published") or [{}])[0].get("at"),
        "published_from": (doc.get("published") or [{}])[0].get("from"),
        "published_hints": doc.get("published") or [],
        "captured_at": cap.isoformat() if isinstance(cap, datetime) else None,
        "final_url": v.get("final_url"), "source": v.get("source"), "by": v.get("by"),
        "version": v.get("n"), "error": doc.get("error"),
    }


def record(db, url: str, digest: str, content_type: str = "", final_url: str | None = None,
           last_modified: str | None = None, source: str = "fetch", by: str = "") -> dict[str, Any]:
    """Keep the original already uploaded as blob `digest` as the newest version of `url` (unless it already is),
    reading its text the first time these bytes are seen."""
    url = url.strip()
    doc = db.doc_store.find_one({"_id": digest})
    now = _now()
    if not doc:
        data = _read_blob(db, digest)
        doc = {"_id": digest, "size": len(data), "content_type": content_type, "first_captured_at": now}
        try:
            got = read_text(data, content_type, final_url or url)
            text_sha = _blob(db, got["text"].encode("utf-8"))
            doc.update(kind=got["kind"], pages=got["pages"], info=got["info"], quality=got["quality"], text_sha256=text_sha,
                       published=published(final_url or url, got["info"], last_modified), reader=READER)
        except ValueError as e:
            doc.update(kind="other", pages=0, quality={"status": "unreadable", "note": str(e)},
                       published=published(final_url or url, {}, last_modified), error=str(e))
        db.doc_store.update_one({"_id": digest}, {"$setOnInsert": doc}, upsert=True)
        doc = db.doc_store.find_one({"_id": digest})
    doc = _read_again(db, doc)
    entry = db.doc_urls.find_one({"_id": url}) or {"versions": []}
    versions = entry["versions"]
    if versions and versions[-1]["sha256"] == digest:
        version = versions[-1]
    else:
        version = {"n": len(versions) + 1, "sha256": digest, "captured_at": now, "source": source, "by": by,
                   "final_url": final_url or url}
        db.doc_urls.update_one({"_id": url}, {"$push": {"versions": version}, "$set": {"updated_at": now}}, upsert=True)
    if (doc.get("quality") or {}).get("status") != "unreadable":
        db.doc_wanted.update_one({"_id": url, "filled": {"$ne": digest}}, {"$set": {"filled": digest, "filled_at": now}})
    return public(doc, version)


def _read_again(db, doc: dict[str, Any]) -> dict[str, Any]:
    """A document read by an older way than READER whose text was not good is read again now (once): the original
    is kept, so a better reader helps the documents already in the store too."""
    if doc.get("reader", 1) >= READER or doc.get("kind") != "pdf" or (doc.get("quality") or {}).get("status") == "ok":
        return doc
    try:
        got = read_text(_read_blob(db, doc["_id"]), doc.get("content_type") or "application/pdf", "")
    except ValueError:
        db.doc_store.update_one({"_id": doc["_id"]}, {"$set": {"reader": READER}})
        return {**doc, "reader": READER}
    new = {"pages": got["pages"], "quality": got["quality"], "text_sha256": _blob(db, got["text"].encode("utf-8")),
           "reader": READER, "read_again_at": _now()}
    db.doc_store.update_one({"_id": doc["_id"]}, {"$set": new})
    return {**doc, **new}


def lookup(db, url: str) -> dict[str, Any] | None:
    """The newest version kept for `url`, or None."""
    entry = db.doc_urls.find_one({"_id": url.strip()})
    if not entry or not entry.get("versions"):
        return None
    version = entry["versions"][-1]
    doc = db.doc_store.find_one({"_id": version["sha256"]})
    return public(_read_again(db, doc), version) if doc else None


def want(db, url: str, status: str, note: str, request: dict[str, Any], flow: str = "", run: str = "", box: str = "") -> None:
    """A document a box asked for and could not get: listed for the team to bring in by hand."""
    now = _now()
    ask = {k: request.get(k) for k in ("request_id", "reason", "case_id", "event_ids", "source_id") if request.get(k)}
    db.doc_wanted.update_one({"_id": url.strip()}, {
        "$set": {"status": status, "note": note, "last_at": now},
        "$setOnInsert": {"first_at": now},
        "$unset": {"filled": "", "filled_at": ""},
        "$push": {"asks": {"$each": [{**ask, "flow": flow, "run": run, "box": box, "at": now}], "$slice": -20}},
    }, upsert=True)


def wanted(db, include_filled: bool = False, limit: int = 200) -> list[dict[str, Any]]:
    q = {} if include_filled else {"filled": {"$exists": False}}
    out = []
    for w in db.doc_wanted.find(q).sort("last_at", -1).limit(limit):
        last = (w.get("asks") or [{}])[-1]
        out.append({"url": w["_id"], "status": w.get("status"), "note": w.get("note"), "filled": w.get("filled"),
                    "last_at": w["last_at"].isoformat() if isinstance(w.get("last_at"), datetime) else None,
                    "asks": len(w.get("asks") or []), "reason": last.get("reason"), "flow": last.get("flow"),
                    "box": last.get("box")})
    return out


def upload(db, url: str, data: bytes, content_type: str, by: str) -> dict[str, Any]:
    """A file someone on the team opened in their browser and dropped into the store for `url`."""
    if not re.match(r"^https?://", url.strip(), re.I):
        raise ValueError("ต้องบอก URL ของเอกสาร (ขึ้นต้นด้วย http:// หรือ https://)")
    if not data:
        raise ValueError("ไฟล์ว่าง")
    if len(data) > FETCH_MAX:
        raise ValueError(f"ไฟล์ใหญ่เกิน {FETCH_MAX // 1024 // 1024} MB")
    if not content_type or content_type == "application/octet-stream":
        content_type = "application/pdf" if data[:4] == b"%PDF" else "text/html" if data.lstrip()[:1] == b"<" else content_type
    digest = _blob(db, data)
    return record(db, url, digest, content_type, url, None, "upload", by)
