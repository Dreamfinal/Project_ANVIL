"""📄 เฝ้าแหล่งแล้วเทียบฉบับ (phase 7 item 140): what changed between two originals of one source, the way a watch
request asks. Code only, no AI. Built with Claude's trial comparer and Codex's known-answer cases (18 Nov 2026): the
sheet it writes is `anvil-watch/0`, the format the two agreed for the box that sorts the ways after it.

  article: the text blocks of the page, without blocks that are mostly link text (related news, tags, menus)
           and with "3 hours ago" style times taken out; a change is pointed at by the heading above it and the
           text just before it, never by a section number. PDFs: the same, line by line, with the page in each version.
  listing: the links of the page: name, where it goes, and the heading and row it sits in (so two "ดาวน์โหลด" links
           are told apart): new, gone, and the same link that now goes somewhere else.
  table:   the cells of each table (HTML <table>, the rows of a JSON data file, or the part of an Excel sheet the
           request names): which table, row, column, old, new, and for Excel the cell of each version.

Both originals are read again every time by the reader of now, so two versions are never compared through two
readers. A "replay" request brings both originals in the piece (a past pair, owner 18 Nov 2026: "แทนที่จะรออนาคต
เพื่อเทส ให้ทำ backtest แทน"): nothing is fetched and nothing is written to the store or to any watch history.
"""
from __future__ import annotations

import difflib
import gzip
import hashlib
import io
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urljoin, urldefrag

SKIP = {"script", "style", "noscript", "nav", "footer", "header", "svg", "form"}
BLOCK = {"p", "div", "li", "br", "tr", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6", "table", "dd", "dt"}
HEAD = {"h1", "h2", "h3", "h4", "h5", "h6"}
RELATIVE = re.compile(r"\b\d+\s*(?:วินาที|นาที|ชั่วโมง|ชม\.|วัน|สัปดาห์|เดือน)ที่แล้ว|"
                      r"\b\d+\s*(?:seconds?|minutes?|mins?|hours?|hrs?|days?|weeks?)\s+ago\b|\bjust now\b|เมื่อสักครู่", re.I)
NUMERIC = re.compile(r"^[\s\d.,%+\-–()*/]*$")


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


class Page(HTMLParser):
    """In page order: text blocks (text, share of letters inside links, heading?), links with the heading and block
    they sit in, and tables as rows of cells."""

    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.skip, self.link = base, 0, None
        self.blocks, self.links, self.tables = [], [], []
        self.cur, self.cur_link, self.cur_head = [], 0, False
        self.title, self.in_title, self.last_head = "", False, ""
        self.tstack = []  # open tables: {"rows": [[cell, ...]], "row": [..] | None, "cell": [..] | None, "heading": str}

    def flush(self):
        t = clean("".join(self.cur))
        if t:
            letters = len(re.sub(r"\s", "", t)) or 1
            self.blocks.append((t, min(1.0, self.cur_link / letters), self.cur_head))
            if self.cur_head:
                self.last_head = t
        self.cur, self.cur_link = [], 0

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag in SKIP:
            self.skip += 1
        if self.skip:
            return
        if tag == "table":
            self.tstack.append({"rows": [], "row": None, "cell": None, "heading": self.last_head})
        elif tag == "tr" and self.tstack:
            self.tstack[-1]["row"] = []
        elif tag in ("td", "th") and self.tstack and self.tstack[-1]["row"] is not None:
            self.tstack[-1]["cell"] = []
            if self.cur and clean("".join(self.cur)):
                self.cur.append(" | ")
        if tag in BLOCK:
            self.flush()
            self.cur_head = tag in HEAD
        if tag == "a":
            href = dict(attrs).get("href")
            if href and not href.startswith(("javascript:", "mailto:", "tel:", "#")):
                self.link = [urldefrag(urljoin(self.base, href.strip()))[0], []]

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag in SKIP and self.skip:
            self.skip -= 1
            return
        if self.skip:
            return
        if tag == "a" and self.link:
            text = clean("".join(self.link[1]))
            if text:
                # the block this link ends up in is the one being built now: its index is len(self.blocks)
                self.links.append({"text": text, "href": self.link[0], "heading": self.last_head,
                                   "block": len(self.blocks)})
            self.link = None
        t = self.tstack[-1] if self.tstack else None
        if t is not None:
            if tag in ("td", "th") and t["cell"] is not None and t["row"] is not None:
                t["row"].append(clean("".join(t["cell"])))
                t["cell"] = None
            elif tag == "tr" and t["row"] is not None:
                if any(t["row"]):
                    t["rows"].append(t["row"])
                t["row"] = None
            elif tag == "table":
                self.tables.append(self.tstack.pop())
        if tag in BLOCK:
            self.flush()
            self.cur_head = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
            return
        if self.skip:
            return
        self.cur.append(data)
        if self.tstack and self.tstack[-1]["cell"] is not None:
            self.tstack[-1]["cell"].append(data)
        if self.link is not None:
            self.link[1].append(data)
            self.cur_link += len(re.sub(r"\s", "", data))

    def close(self):
        super().close()
        self.flush()
        while self.tstack:
            self.tables.append(self.tstack.pop())
        for ln in self.links:
            # the row a link sits in (its block without the link's own words), and the block just before it, which
            # tells apart links that share a name: the news title above "ดูเพิ่มเติม", the issue title above a summary
            k = ln["block"]
            row = self.blocks[k][0] if k < len(self.blocks) else ""
            ln["row"] = clean(row.replace(ln["text"], " … ")) if row != ln["text"] else ""
            ln["near"] = self.blocks[k - 1][0][-100:] if 0 < k <= len(self.blocks) else ""


def decode(data, content_type):
    m = re.search(r"charset=([\w-]+)", content_type or "", re.I)
    for enc in [m.group(1) if m else None, "utf-8", "cp874", "latin-1"]:
        if enc:
            try:
                return data.decode(enc)
            except (LookupError, UnicodeDecodeError):
                pass
    return data.decode("utf-8", "replace")


def parse(data, content_type, url):
    p = Page(url)
    p.feed(decode(data, content_type))
    p.close()
    return p


# ------------------------------------------------------------------------------------------------ article

def article_blocks(p):
    """[(heading above, text)] for blocks that are not mostly link text; times like '3 hours ago' removed."""
    out, heading = [], "(ชื่อหน้า) " + clean(p.title)
    for text, link_share, is_head in p.blocks:
        if link_share >= 0.5:
            continue
        text = RELATIVE.sub("", text).strip(" ·|-")
        if not text:
            continue
        if is_head:
            heading = text
        out.append({"heading": heading, "text": text})
    return out


def anchor(blocks, i):
    """Where a change is: the heading above it, up to 80 letters of the block before it, and the page for a PDF."""
    if not blocks:
        return {"heading": "", "after": ""}
    i = max(0, min(i, len(blocks)))
    at = blocks[i] if i < len(blocks) else blocks[-1]
    out = {"heading": at.get("heading", ""), "after": blocks[i - 1]["text"][-80:] if i > 0 else ""}
    if "page" in at:
        out = {"page": at["page"], "after": out["after"]}
    return out


def word_pairs(a, b):
    """The pieces that differ inside one edited paragraph, as old -> new pairs; a table row cell by cell."""
    ca, cb = a.split(" | "), b.split(" | ")
    if len(ca) > 1 and len(ca) == len(cb):
        return [{"old": o, "new": n, "cell_no": k} for k, (o, n) in enumerate(zip(ca, cb), 1) if o != n][:10]
    ta, tb =re.findall(r"\d[\d,.]*|\w+|\S", a), re.findall(r"\d[\d,.]*|\w+|\S", b)
    pairs = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op != "equal":
            pairs.append({"old": "".join(ta[i1:i2]), "new": "".join(tb[j1:j2])})
    return pairs[:10]


def diff_blocks(xa, xb):
    ta, tb = [x["text"] for x in xa], [x["text"] for x in xb]
    changes = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        old, new = ta[i1:i2], tb[j1:j2]
        if op == "replace" and len(old) == len(new):
            for k, (o, n) in enumerate(zip(old, new)):
                changes.append({"kind": "edited", "where_before": anchor(xa, i1 + k), "where_after": anchor(xb, j1 + k),
                                "old": o, "new": n, "pieces": word_pairs(o, n)})
            continue
        changes.append({"kind": {"insert": "added", "delete": "removed"}.get(op, "rewritten"),
                        "where_before": anchor(xa, i1), "where_after": anchor(xb, j1),
                        "old": "\n".join(old), "new": "\n".join(new)})
    return changes


def compare_article(a, b):
    xa, xb = article_blocks(a), article_blocks(b)
    if sum(len(x["text"]) for x in xa) < 200 or sum(len(x["text"]) for x in xb) < 200:
        return {"status": "cannot_compare", "why": "ข้อความที่อ่านได้น้อยเกินไป อาจเป็นหน้าที่ต้องใช้สคริปต์หรือภาพสแกน"}, []
    changes = diff_blocks(xa, xb)
    set_aside = sum(1 for _, s, _ in b.blocks if s >= 0.5)
    return {"status": "changed" if changes else "unchanged",
            "compared": {"blocks_old": len(xa), "blocks_new": len(xb), "link_blocks_set_aside_new": set_aside}}, changes


def pdf_blocks(data, url):
    """Lines of a PDF with the page each is on, read by ANVIL's own reader (the one 📄 คลังเอกสาร keeps)."""
    from . import docstore
    t = docstore.read_text(data, "application/pdf", url)
    out, page = [], 0
    for line in t["text"].splitlines():
        m = re.fullmatch(r"\[หน้า (\d+)\]", line.strip())
        if m:
            page = int(m.group(1))
        elif clean(line):
            out.append({"page": page, "text": clean(line)})
    return out, t["quality"]


def compare_pdf(old, new, url):
    xa, qa = pdf_blocks(old, url)
    xb, qb = pdf_blocks(new, url)
    if qa["status"] == "no_text" or qb["status"] == "no_text":
        return {"status": "cannot_compare", "why": "PDF ไม่มีข้อความให้เทียบ อาจเป็นภาพสแกน"}, []
    changes = diff_blocks(xa, xb)
    pages_a, pages_b = max((x["page"] for x in xa), default=0), max((x["page"] for x in xb), default=0)
    return {"status": "changed" if changes else "unchanged",
            "compared": {"lines_old": len(xa), "lines_new": len(xb), "pages_old": pages_a, "pages_new": pages_b}}, changes


# ------------------------------------------------------------------------------------------------ listing

def compare_listing(a, b):
    def keyed(links):
        """name + heading + row + the block before; links still alike after that get their order among themselves."""
        g, seen = {}, {}
        for ln in links:
            k = (ln["text"], ln["heading"], ln["row"], ln["near"])
            seen[k] = seen.get(k, 0) + 1
            g.setdefault(k + (seen[k],), []).append(ln)
        return g

    ga, gb = keyed(a.links), keyed(b.links)
    if not ga or not gb:
        return {"status": "cannot_compare", "why": "ไม่พบลิงก์ในหน้า"}, []
    old_hrefs, new_hrefs = {ln["href"] for ln in a.links}, {ln["href"] for ln in b.links}

    def where(ln):
        return {"heading": ln["heading"], "row": ln["row"][:160], "near": ln["near"]}

    changes, lone_new, lone_old = [], [], []
    for k, lns in gb.items():
        hb = sorted({ln["href"] for ln in lns})
        if k in ga:
            ha = sorted({ln["href"] for ln in ga[k]})
            if ha != hb:
                changes.append({"kind": "link_moved", "text": k[0], "where": where(lns[0]), "old": ha, "new": hb})
        elif not set(hb) & old_hrefs:
            lone_new.append(lns[0])
    for k, lns in ga.items():
        if k not in gb and not {ln["href"] for ln in lns} & new_hrefs:
            lone_old.append(lns[0])
    # same name, row changed too: one old and one new with that name is the same link moved, not one gone + one new
    for ln in list(lone_new):
        same = [o for o in lone_old if o["text"] == ln["text"]]
        if len(same) == 1 and sum(1 for n in lone_new if n["text"] == ln["text"]) == 1:
            changes.append({"kind": "link_moved", "text": ln["text"], "where": where(ln),
                            "where_before": where(same[0]), "old": [same[0]["href"]], "new": [ln["href"]]})
            lone_new.remove(ln)
            lone_old.remove(same[0])
    changes += [{"kind": "link_added", "text": ln["text"], "where": where(ln), "new": [ln["href"]]} for ln in lone_new]
    changes += [{"kind": "link_removed", "text": ln["text"], "where": where(ln), "old": [ln["href"]]} for ln in lone_old]
    return {"status": "changed" if changes else "unchanged",
            "compared": {"links_old": len(a.links), "links_new": len(b.links)}}, changes


# ------------------------------------------------------------------------------------------------ table

def html_tables(p):
    """[{name, columns: [label per column], rows: {row label: [cells]}}]; a column's label is the last text that is
    not a number above it in the table, a row's label is its first cell."""
    out = []
    for k, t in enumerate(p.tables, 1):
        labels, rows, seen = [], {}, {}
        width = max((len(r) for r in t["rows"]), default=0)
        for r in t["rows"]:
            data_row = len(r) > 1 and all(NUMERIC.match(c) for c in r[1:] if c)
            # a short row ("Diesel | DIESEL") names a group of rows, not the columns
            if not data_row and len(r) >= max(2, 0.6 * width):
                labels = [c if c and not NUMERIC.match(c) else (labels[j] if j < len(labels) else "")
                          for j, c in enumerate(r)] + labels[len(r):]
            name = r[0] or "(แถวไม่มีชื่อ)"
            seen[name] = seen.get(name, 0) + 1
            rows[name if seen[name] == 1 else f"{name} #{seen[name]}"] = {"cells": r, "labels": list(labels)}
        out.append({"name": f"ตาราง {k}" + (f" ใต้หัวข้อ «{t['heading'][:60]}»" if t["heading"] else ""), "rows": rows})
    return out


def json_tables(data):
    """The lists of rows in a JSON data file, read the same way; column names from a {label, key} list if there is one."""
    try:
        d = json.loads(data)
    except ValueError as e:
        raise Unreadable(f"อ่านไฟล์ JSON ไม่ได้ ({str(e)[:120]})") from None
    names = {}
    for v in (d.values() if isinstance(d, dict) else []):
        if isinstance(v, list) and v and all(isinstance(x, dict) and {"label", "key"} <= set(x) for x in v):
            names.update({str(x["key"]): clean(str(x["label"])) for x in v})
    out = []
    for k, v in (d.items() if isinstance(d, dict) else [("data", d)]):
        if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and not all({"label", "key"} <= set(x) for x in v):
            # every key any row has (not only the first row's), and a key a row lacks is None: "no cell", which is
            # not the same as a cell left blank ("")
            keys = list(dict.fromkeys(k for x in v for k in x))
            rows, seen = {}, {}
            for x in v:
                name = clean(str(x.get(keys[0], ""))) or "(แถวไม่มีชื่อ)"
                seen[name] = seen.get(name, 0) + 1
                rows[name if seen[name] == 1 else f"{name} #{seen[name]}"] = {
                    "cells": [clean(str(x[c])) if c in x else None for c in keys],
                    "labels": [names.get(str(c), str(c)) for c in keys]}
            out.append({"name": k, "rows": rows})
    fields = {k: v for k, v in (d.items() if isinstance(d, dict) else []) if not isinstance(v, (list, dict))}
    return out, fields


# ---- Excel (.xlsx): read with the standard library only, nothing in the file is run. Where the table is in the
# sheet is said by the request, never guessed (EPPO's daily price file, 18 Nov 2026: the table is B6:N16 under a
# title, a date in B4 and the unit in the corner cell B6, with notes below it).

XLSX_PART_MAX = 50 * 1024 * 1024  # bytes of one part of the file after unzipping (a sheet, the shared words)
NS_M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NS_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
CELL = re.compile(r"^([A-Z]{1,3})([1-9]\d{0,6})$")
UNIT_PREFIX = re.compile(r"^\s*(?:UNIT|หน่วย)\s*[:：]\s*", re.I)


def col_no(letters: str) -> int:
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def col_letters(n: int) -> str:
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def is_xlsx(data: bytes, content_type: str) -> bool:
    ct = (content_type or "").lower()
    return "spreadsheetml" in ct or "ms-excel" in ct or (data[:4] == b"PK\x03\x04" and "pdf" not in ct)


def _part(z: zipfile.ZipFile, name: str) -> ET.Element:
    try:
        info = z.getinfo(name)
    except KeyError:
        raise Unreadable(f"ไฟล์ Excel ไม่มีส่วน {name}") from None
    if info.file_size > XLSX_PART_MAX:
        raise Unreadable(f"ส่วน {name} ของไฟล์ Excel ใหญ่เกิน {XLSX_PART_MAX // 1024 // 1024} MB")
    try:
        with z.open(info) as f:
            raw = f.read(XLSX_PART_MAX + 1)
    except (zipfile.BadZipFile, EOFError, OSError, ValueError) as e:  # a damaged part (CRC), an unknown packing
        raise Unreadable(f"ส่วน {name} ของไฟล์ Excel เสีย ({str(e)[:100]})") from None
    if len(raw) > XLSX_PART_MAX:
        raise Unreadable(f"ส่วน {name} ของไฟล์ Excel ใหญ่เกิน {XLSX_PART_MAX // 1024 // 1024} MB")
    if b"<!DOCTYPE" in raw[:4096].upper():  # a DOCTYPE can make the XML reader expand words without end
        raise Unreadable(f"ส่วน {name} ของไฟล์ Excel มี DOCTYPE จึงไม่อ่าน")
    try:
        return ET.fromstring(raw)
    except ET.ParseError as e:
        raise Unreadable(f"ส่วน {name} ของไฟล์ Excel เสีย ({e})") from None


def _number(raw: str) -> str:
    """A number the way Excel shows it, without what floating point adds (38.840000000000003 -> 38.84)."""
    try:
        f = float(raw)
    except ValueError:
        return raw
    return str(int(f)) if f.is_integer() and abs(f) < 1e15 else format(f, ".15g")


def xlsx_cells(data: bytes, sheet: str) -> tuple[dict[str, tuple[str, str]], bool]:
    """{cell address: (shown, as stored in the file)} of one sheet, and whether its dates count from 1904."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise Unreadable("ไฟล์ Excel เสีย หรือไม่ใช่ไฟล์ .xlsx (ไฟล์ .xls แบบเก่ายังอ่านไม่ได้)") from None
    with z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in _part(z, "xl/sharedStrings.xml").iter(f"{NS_M}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{NS_M}t")))
        book = _part(z, "xl/workbook.xml")
        pr = book.find(f"{NS_M}workbookPr")
        d1904 = pr is not None and (pr.get("date1904") or "").lower() in ("1", "true")
        rels = {r.get("Id"): r.get("Target") or "" for r in _part(z, "xl/_rels/workbook.xml.rels")}
        names = [s.get("name") for s in book.iter(f"{NS_M}sheet")]
        hit = next((s for s in book.iter(f"{NS_M}sheet") if s.get("name") == sheet), None)
        if hit is None:
            raise Unreadable(f"ไม่พบชีต «{sheet}» ในไฟล์ (มี: {', '.join(f'«{n}»' for n in names[:10])})")
        target = rels.get(hit.get(f"{NS_R}id"), "").lstrip("/")
        cells: dict[str, tuple[str, str]] = {}
        for c in _part(z, target if target.startswith("xl/") else "xl/" + target).iter(f"{NS_M}c"):
            ref, t, v = c.get("r") or "", c.get("t"), c.find(f"{NS_M}v")
            if t == "inlineStr":
                raw = shown = "".join(x.text or "" for x in c.iter(f"{NS_M}t"))
            elif v is None or v.text is None:
                continue
            elif t == "s":
                k = int(v.text) if v.text.isdigit() else -1
                if not 0 <= k < len(shared):
                    raise Unreadable(f"เซลล์ {ref} ชี้ไปที่ข้อความที่ไม่มีในไฟล์")
                raw = shown = shared[k]
            elif t in ("str", "e"):
                raw = shown = v.text
            elif t == "b":
                raw, shown = v.text, "TRUE" if v.text == "1" else "FALSE"
            else:
                raw, shown = v.text, _number(v.text)
            cells[ref] = (clean(shown), raw)
    return cells, d1904


def excel_date(raw: str, d1904: bool) -> str | None:
    """A date cell as yyyy-mm-dd (Excel keeps a date as a count of days); None when the cell is not a number."""
    try:
        days = float(raw)
    except ValueError:
        return None
    if not 0 < days < 200000:
        return None
    base = date(1904, 1, 1) if d1904 else date(1899, 12, 30)
    return (base + timedelta(days=int(days))).isoformat()


def check_table_spec(spec: Any) -> str | None:
    """What is wrong with where a request says the table is, in Thai; None when it is complete."""
    need = {"sheet", "header_row", "label_column", "rows", "columns"}
    if not isinstance(spec, dict):
        return "ช่อง table ต้องบอก sheet header_row label_column rows columns"
    unknown = set(spec) - need - {"data_date_cell", "unit_cell"}
    if unknown:
        return f"ช่อง table มีชื่อที่ไม่รู้จัก: {', '.join(sorted(unknown))}"
    missing = sorted(need - set(spec))
    if missing:
        return f"ช่อง table ขาด {', '.join(missing)}"
    if not isinstance(spec["sheet"], str) or not spec["sheet"].strip():
        return "table.sheet ต้องเป็นชื่อชีต"
    if not isinstance(spec["header_row"], int) or isinstance(spec["header_row"], bool) or spec["header_row"] < 1:
        return "table.header_row ต้องเป็นเลขแถว เช่น 6"
    if not isinstance(spec["label_column"], str) or not re.fullmatch(r"[A-Z]{1,3}", spec["label_column"]):
        return "table.label_column ต้องเป็นตัวอักษรคอลัมน์ เช่น B"
    m = re.fullmatch(r"([1-9]\d{0,6})-([1-9]\d{0,6})", spec["rows"]) if isinstance(spec["rows"], str) else None
    if not m or int(m.group(1)) > int(m.group(2)) or int(m.group(1)) <= spec["header_row"]:
        return "table.rows ต้องเป็นช่วงแถวใต้หัวตาราง เช่น \"7-16\""
    m = re.fullmatch(r"([A-Z]{1,3})-([A-Z]{1,3})", spec["columns"]) if isinstance(spec["columns"], str) else None
    if not m or col_no(m.group(1)) > col_no(m.group(2)):
        return "table.columns ต้องเป็นช่วงคอลัมน์ เช่น \"C-N\""
    for k in ("data_date_cell", "unit_cell"):
        if k in spec and not (isinstance(spec[k], str) and CELL.fullmatch(spec[k])):
            return f"table.{k} ต้องเป็นที่อยู่เซลล์ เช่น B4"
    return None


def xlsx_tables(data: bytes, spec: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The part of the sheet the request names, as one table shaped like the HTML and JSON ones (+ where each cell is),
    and the date and the unit the file states in the cells the request names."""
    sheet = spec["sheet"]
    cells, d1904 = xlsx_cells(data, sheet)
    r1, r2 = (int(x) for x in spec["rows"].split("-"))
    c1, c2 = (col_no(x) for x in spec["columns"].split("-"))
    cols = [col_letters(n) for n in range(c1, c2 + 1)]
    # a column without a header, or with the header of another, is named by its letter too: one blank header must not
    # turn the whole table to pairing by place (the named columns still pair by name, wherever they move)
    heads = [cells.get(f"{c}{spec['header_row']}", ("", ""))[0] for c in cols]
    labels = [f"{h} ({c})" if h and heads.count(h) > 1 else h or f"(คอลัมน์ {c})" for h, c in zip(heads, cols)]
    rows, seen = {}, {}
    for r in range(r1, r2 + 1):
        at = [f"{c}{r}" for c in cols]
        vals = [cells.get(a, ("", ""))[0] for a in at]  # an empty cell of the table is blank, not "no cell"
        name = cells.get(f"{spec['label_column']}{r}", ("", ""))[0]
        if not name and not any(vals):
            continue
        name = name or "(แถวไม่มีชื่อ)"
        seen[name] = seen.get(name, 0) + 1
        rows[name if seen[name] == 1 else f"{name} #{seen[name]}"] = {
            "cells": vals, "labels": list(labels), "at": at, "raw": [cells.get(a, ("", ""))[1] for a in at]}
    meta: dict[str, Any] = {"data_date": None, "unit": None}
    if spec.get("data_date_cell"):
        shown, raw = cells.get(spec["data_date_cell"], ("", ""))
        if shown:
            meta["data_date"] = {"value": excel_date(raw, d1904) or shown, "field": "cell",
                                 "cell": f"{sheet}!{spec['data_date_cell']}", "raw": raw}
    if spec.get("unit_cell"):
        shown = cells.get(spec["unit_cell"], ("", ""))[0]
        if shown:
            meta["unit"] = {"unit": UNIT_PREFIX.sub("", shown), "stated_in": f"{sheet}!{spec['unit_cell']}", "text": shown}
    return [{"name": f"ชีต «{sheet}»", "sheet": sheet, "rows": rows}], meta


def by_column(r):
    """{column name: value} for a row, using the column's label when every label is there and none repeats;
    otherwise the column's place ("คอลัมน์ 3"), so a renamed or inserted column is not paired with the wrong one."""
    labels = [x for x in r["labels"][:len(r["cells"])]]
    named = len(labels) == len(r["cells"]) and all(labels) and len(set(labels)) == len(labels)
    return {(labels[j] if named else f"คอลัมน์ {j + 1}"): (j + 1, v) for j, v in enumerate(r["cells"])
            if v is not None}, named


def same_layout(a, b):
    """Both versions of a row have the same number of cells under the same header (blanks and repeats included), so
    pairing by place is pairing the same cell."""
    return len(a["cells"]) == len(b["cells"]) and a["labels"][:len(a["cells"])] == b["labels"][:len(b["cells"])]


ADDED_VALUES_MAX = 50  # rows of a new column copied into the sheet


def diff_tables(ta, tb):
    changes = []
    for i, tb_ in enumerate(tb):
        t_old = ta[i] if i < len(ta) else {"rows": {}}
        gone_cols, new_cols, unsure, new_vals = set(), set(), [], {}
        for row, r in tb_["rows"].items():
            if row not in t_old["rows"]:
                changes.append({"kind": "row_added", "table": tb_["name"], "row": row, "new": r["cells"]})
                continue
            (o, o_named), (n, n_named) = by_column(t_old["rows"][row]), by_column(r)
            by_place = not (o_named and n_named)
            sure = not by_place or same_layout(t_old["rows"][row], r)
            if not sure:
                unsure.append(row)
            gone_cols |= set(o) - set(n)
            new_cols |= set(n) - set(o)
            for col in set(n) - set(o):
                new_vals.setdefault(col, {})[row] = n[col][1]
            for col in [c for c in n if c in o]:
                if o[col][1] != n[col][1]:
                    c = {"kind": "cell_changed", "table": tb_["name"], "row": row, "column": col,
                         "column_no": n[col][0], "old": o[col][1], "new": n[col][1],
                         "paired_by": "name" if not by_place else "position" if sure else "position_unconfirmed"}
                    ro, rn = t_old["rows"][row], r
                    if "at" in rn and "at" in ro:  # Excel: the cell of each version, and what the file stores there
                        jo, jn = o[col][0] - 1, n[col][0] - 1
                        c["cell_before"], c["cell_after"] = f"{tb_['sheet']}!{ro['at'][jo]}", f"{tb_['sheet']}!{rn['at'][jn]}"
                        if (ro["raw"][jo], rn["raw"][jn]) != (o[col][1], n[col][1]):
                            c["stored_old"], c["stored_new"] = ro["raw"][jo], rn["raw"][jn]
                    changes.append(c)
        if gone_cols or new_cols:
            changes.append({"kind": "columns_changed", "table": tb_["name"],
                            "gone": sorted(gone_cols), "added": sorted(new_cols),
                            # what a new column holds in each row, so a watch question can be judged without the file;
                            # the counts say whether a row missing here is missing from the table or only cut off
                            "added_values": {c: dict(list(new_vals.get(c, {}).items())[:ADDED_VALUES_MAX])
                                             for c in sorted(new_cols)},
                            "added_values_count": {c: {"table_rows": len(tb_["rows"]),
                                                       "rows_with_column": len(new_vals.get(c, {})),
                                                       "attached": min(len(new_vals.get(c, {})), ADDED_VALUES_MAX),
                                                       "complete": len(new_vals.get(c, {})) <= ADDED_VALUES_MAX,
                                                       "rows_not_attached": list(new_vals.get(c, {}))[ADDED_VALUES_MAX:][:500],
                                                       # rows that are in the table but have no cell under this column
                                                       "rows_without_column": [
                                                           x for x in tb_["rows"] if x in t_old["rows"]
                                                           and x not in new_vals.get(c, {})][:500],
                                                       "new_rows_see_row_added": sum(
                                                           1 for x in tb_["rows"] if x not in t_old["rows"])}
                                                   for c in sorted(new_cols)}})
        if unsure:
            # labels missing or repeated, so cells were paired by place, and the header or the cell count differs
            # between the two versions: equal figures here do not prove the watched cells kept their value
            changes.append({"kind": "columns_unconfirmed", "table": tb_["name"], "rows": unsure[:20],
                            "rows_count": len(unsure),
                            "why": "ชื่อคอลัมน์ขาดหรือซ้ำ จึงต้องจับคู่ช่องด้วยลำดับ และหัวตารางหรือจำนวนช่องของสองฉบับ"
                                   "ไม่ตรงกัน จึงยืนยันไม่ได้ว่าช่องที่เทียบเป็นช่องเดียวกัน"})
        for row, r in t_old["rows"].items():
            if row not in tb_["rows"]:
                changes.append({"kind": "row_removed", "table": tb_["name"], "row": row, "old": r["cells"]})
    for t in ta[len(tb):]:
        changes.append({"kind": "table_removed", "table": t["name"]})
    return changes


AS_OF_FIELDS = ("as_of", "date", "data_date", "effective_date", "last_updated", "updated", "period")
TITLE_FIELDS = ("post_title", "title", "name")
UNIT = re.compile(r"\(([^()]*(?:BAHT|บาท|ลิตร|LIT(?:RE|ER)|KILOGRAM|KG|กก|TON|ตัน|%|USD|ดอลลาร์)[^()]*)\)", re.I)


def unit_of(*labels):
    """The unit a row or column label states, e.g. 'LPG (BAHT/KILOGRAM)'; None when the source says none."""
    for s in labels:
        m = UNIT.search(s or "")
        if m:
            return {"unit": clean(m.group(1)), "stated_in": clean(s)}
    return None


def as_of(fields):
    """The date the data is for, only from a field of the file itself (never the time it was fetched)."""
    for k in AS_OF_FIELDS:
        if fields.get(k):
            return {"value": str(fields[k]), "field": k}
    return None


def reading(change_type, cells, broken, changes, watched=False):
    """How a writer may put it. A new date alone is not a figure change; a different figure for the same date is
    "changed between two checks", not "corrected", until the source says so; "stayed the same" is said only when every
    old row and column was found again; what was added is said too, so the finding is not lost."""
    added_cols = sorted({x for c in changes if c["kind"] == "columns_changed" for x in c["added"]})
    added_rows = [c["row"] for c in changes if c["kind"] == "row_added"]
    lead = "มีตารางงวดใหม่ " if change_type == "new_period" else ""
    if broken:
        doubt = sum(1 for c in changes if c.get("paired_by") == "position_unconfirmed")
        text = lead + ("ยังบอกไม่ได้ว่าตัวเลขของรายการเดิมที่เฝ้าคงเดิมหรือไม่ เพราะแถวหรือคอลัมน์เดิมหายหรือจับคู่ไม่ได้ "
                       "(ดู structure_issues)")
        if cells - doubt:
            text += f" ส่วนช่องที่จับคู่ได้แน่ต่างกัน {cells - doubt} ช่อง"
        if doubt:
            text += f" · อีก {doubt} ช่องที่ดูเหมือนต่างกันอาจเป็นการเทียบผิดช่อง ห้ามรายงานเป็นตัวเลขที่เปลี่ยน"
    elif cells:
        text = {"new_period": f"มีตารางงวดใหม่ ตัวเลขต่างจากงวดก่อน {cells} ช่อง",
                "revision_same_date": f"ตัวเลขของวันเดิมต่างกัน {cells} ช่องระหว่างสองครั้งที่ตรวจ "
                                      "(จะเรียกว่าต้นทางแก้ตัวเลขผิดได้เมื่อมีคำชี้แจงจากต้นทาง)"
                }.get(change_type, f"ตัวเลขต่างกัน {cells} ช่อง")
    elif change_type == "new_period":
        text = "มีตารางงวดใหม่ " + ("ตัวเลขของรายการเดิมที่เฝ้าเท่างวดก่อน" if added_cols or added_rows
                                     else "ตัวเลขทุกช่องที่เฝ้าเท่างวดก่อน" if watched else "ตัวเลขทุกช่องเท่างวดก่อน")
    else:
        text = "ตัวเลขของรายการเดิมที่เฝ้าคงเดิม"
    if added_cols:
        text += f" และมีคอลัมน์ใหม่ {len(added_cols)} คอลัมน์ ({', '.join(added_cols[:5])})"
    if added_rows:
        text += f" และมีแถวใหม่ {len(added_rows)} แถว ({', '.join(added_rows[:5])})"
    if change_type == "unknown":
        text += " · ต้นทางไม่ระบุวันที่ของข้อมูล"
    return text


def narrow(changes, only, ta, tb):
    """Only what the request watches (`only`: row names and/or column names). A watched row or column that is not in
    a version is a structure issue of its own: "the watched price stayed the same" cannot be said without it."""
    rows, cols = set(only.get("rows") or []), set(only.get("columns") or [])
    kept = []
    for c in changes:
        k = c["kind"]
        if k == "cell_changed":
            if (not rows or c["row"] in rows) and (not cols or c["column"] in cols):
                kept.append(c)
        elif k in ("row_added", "row_removed"):
            if not rows or c["row"] in rows:
                kept.append(c)
        elif k == "columns_changed":
            gone = [x for x in c["gone"] if not cols or x in cols]
            added = [] if cols else c["added"]  # a column the request does not name is not watched
            if gone or added:
                kept.append({**c, "gone": gone, "added": added,
                             "added_values": {x: v for x, v in c["added_values"].items() if x in added},
                             "added_values_count": {x: v for x, v in c["added_values_count"].items() if x in added}})
        elif k == "columns_unconfirmed":
            if not rows or rows & set(c["rows"]) or c["rows_count"] > len(c["rows"]):
                kept.append(c)
        else:
            kept.append(c)
    told_rows = {c["row"] for c in kept if c["kind"] == "row_removed"}
    told_cols = {x for c in kept if c["kind"] == "columns_changed" for x in c["gone"]}
    for side, tables in (("before", ta), ("after", tb)):
        have_rows = {k for t in tables for k in t["rows"]}
        have_cols = {name for t in tables for r in t["rows"].values() for name in by_column(r)[0]}
        miss_rows = sorted(rows - have_rows - (told_rows if side == "after" else set()))
        miss_cols = sorted(cols - have_cols - (told_cols if side == "after" else set()))
        if miss_rows or miss_cols:
            kept.append({"kind": "watched_missing", "version": side, "rows": miss_rows, "columns": miss_cols,
                         "why": f"ไม่พบรายการที่เฝ้าใน{'ฉบับเดิม' if side == 'before' else 'ฉบับใหม่'} "
                                "อาจเปลี่ยนชื่อ ย้ายตำแหน่ง หรือตำแหน่งตารางที่บอกไม่ตรงกับไฟล์"})
    return kept


def compare_table(old, new, content_type, url, table=None, only=None):
    head = {}
    unit_of_file = None
    if is_xlsx(new, content_type):
        if table is None:
            raise ValueError("ไฟล์ Excel ต้องบอกตำแหน่งตารางในช่อง table (sheet header_row label_column rows columns)")
        (ta, ma), (tb, mb) = xlsx_tables(old, table), xlsx_tables(new, table)
        if not any(t["rows"] for t in tb):
            return {"status": "cannot_compare", "why": f"ตำแหน่งตารางที่บอกในชีต «{table['sheet']}» ไม่มีข้อมูล"}, []
        changes = diff_tables(ta, tb)
        da, db = ma["data_date"], mb["data_date"]
        if (da or {}).get("value") != (db or {}).get("value"):
            changes.append({"kind": "field_changed", "field": "data_date", "cell": (db or da)["cell"],
                            "old": (da or {}).get("value"), "new": (db or {}).get("value")})
        head["data_date"] = {"before": da, "after": db, "title_before": None, "title_after": None}
        head["change_type"] = ("unknown" if not (da and db) else "new_period" if da["value"] != db["value"]
                               else "revision_same_date")
        unit_of_file = mb["unit"]
    elif "json" in (content_type or "").lower():
        (ta, fa), (tb, fb) = json_tables(old), json_tables(new)
        changes = diff_tables(ta, tb)
        changes += [{"kind": "field_changed", "field": k, "old": fa.get(k), "new": v} for k, v in fb.items() if fa.get(k) != v]
        da, db = as_of(fa), as_of(fb)
        title = next((k for k in TITLE_FIELDS if fa.get(k) or fb.get(k)), None)
        head["data_date"] = {"before": da, "after": db,
                             "title_before": fa.get(title) if title else None, "title_after": fb.get(title) if title else None}
        # same date on both = a figure already published was corrected; another date = the next period
        head["change_type"] = ("unknown" if not (da and db) else "new_period" if da["value"] != db["value"]
                               else "revision_same_date")
    else:
        ta, tb = html_tables(parse(old, content_type, url)), html_tables(parse(new, content_type, url))
        changes = diff_tables(ta, tb)
        head["data_date"], head["change_type"] = None, "unknown"
    if not tb:
        return {"status": "cannot_compare", "why": "ไม่พบตารางในต้นฉบับ"}, []
    if only:
        changes = narrow(changes, only, ta, tb)
    for c in changes:
        if c["kind"] == "cell_changed":
            # the row's or column's own label first (EPPO's LPG row says BAHT/KILOGRAM), then the unit the file states
            # for the whole table (the corner cell of the Excel sheet), never a unit from another file or another day
            c["unit"] = unit_of(c["row"], c["column"]) or unit_of_file
    cells = sum(1 for c in changes if c["kind"] == "cell_changed")
    head["cells_changed"] = cells
    # every row and column of the old table still found under the same name: only then can "0 cells changed" be
    # read as "the figures stayed the same" (a new row on its own does not spoil that)
    broken = [c for c in changes if c["kind"] in ("row_removed", "table_removed", "columns_unconfirmed", "watched_missing")
              or (c["kind"] == "columns_changed" and c["gone"])]
    head["structure_same"] = not broken
    if broken:
        head["structure_issues"] = [{k: c[k] for k in ("kind", "table", "row", "rows", "rows_count", "gone", "added",
                                                         "version", "columns", "why") if k in c} for c in broken]
    head["reading"] = reading(head.get("change_type"), cells, broken, changes, bool(only)) if changes else None
    if not changes:
        head.pop("change_type", None)
    return {"status": "changed" if changes else "unchanged", **head,
            "compared": {"tables": len(tb), "rows_new": sum(len(t["rows"]) for t in tb),
                         **({"watched": {"rows": len(only.get("rows") or []), "columns": len(only.get("columns") or [])}}
                            if only else {})}}, changes


# ------------------------------------------------------------------------------------------------ entry

class Unreadable(Exception):
    """An original that cannot be read as the request says (a broken file, no such sheet): the sheet says
    cannot_compare and why, so the way after it can send it to the completeness check. Not a wrong request."""


ORIGINAL_MAX = 40 * 1024 * 1024  # bytes of one original, after unzipping (docstore.FETCH_MAX)


def unwrap(data: bytes) -> tuple[bytes, str | None]:
    """The bytes to compare: a file kept gzip-compressed (a web archive keeps some pages so) is opened first.
    Returns (bytes, "gzip" or None); the caller keeps the hash of the file as it came beside the hash compared."""
    if data[:2] != b"\x1f\x8b":
        return data, None
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as g:
            out = g.read(ORIGINAL_MAX + 1)
    except (OSError, EOFError) as e:
        raise Unreadable(f"คลายไฟล์ gzip ไม่ได้ ({e})") from None
    if len(out) > ORIGINAL_MAX:
        raise Unreadable(f"ไฟล์หลังคลาย gzip ใหญ่เกิน {ORIGINAL_MAX // 1024 // 1024} MB")
    return out, "gzip"


def compare(old, new, content_type, url, mode, table=None, only=None):
    """table / only: where an Excel table is, and which rows and columns are watched (table mode only)."""
    sha_a, sha_b = hashlib.sha256(old).hexdigest(), hashlib.sha256(new).hexdigest()
    head = {"url": url, "mode": mode, "old_sha256": sha_a, "new_sha256": sha_b, "same_bytes": sha_a == sha_b}
    if sha_a == sha_b:
        return {**head, "status": "unchanged", "changes": []}
    is_pdf = old[:5] == b"%PDF-" or new[:5] == b"%PDF-" or "pdf" in (content_type or "").lower()
    try:
        if mode == "table":
            res, changes = compare_table(old, new, content_type, url, table, only)
        elif is_pdf:
            res, changes = compare_pdf(old, new, url) if mode == "article" else \
                ({"status": "cannot_compare", "why": "ใบเฝ้า PDF ใช้โหมด article"}, [])
        elif is_xlsx(new, content_type):
            res, changes = {"status": "cannot_compare", "why": "ไฟล์ Excel ใช้โหมด table"}, []
        else:
            a, b = parse(old, content_type, url), parse(new, content_type, url)
            res, changes = (compare_article if mode == "article" else compare_listing)(a, b)
    except Unreadable as e:
        res, changes = {"status": "cannot_compare", "why": str(e)}, []
    return {**head, **res, "changes": changes}


# ------------------------------------------------------------------------------------------------ the request

FORMAT = "anvil-watch/0"  # the sheet agreed with Codex (18 Nov 2026), read by the box that sorts the ways after
MODES = ("article", "listing", "table")
SOURCES = ("live", "replay")
REQUEST_KEYS = {"watch_id", "source", "mode", "url", "found_from", "what", "question", "table", "only", "replay"}
VERSION_KEYS = {"file", "url", "content_type", "seen_at"}
WATCH_ID = re.compile(r"^[\w.\-]{1,80}$")


class BadRequest(ValueError):
    """A watch request that is wrong or not complete: the box stops and says why (it never guesses)."""


def _iso(v: Any, name: str) -> str:
    if not isinstance(v, str):
        raise BadRequest(f"{name} ต้องเป็นวันเวลาแบบ ISO เช่น 2026-11-18T14:22:00+07:00")
    try:
        datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        raise BadRequest(f"{name} ไม่ใช่วันเวลาแบบ ISO ({v[:40]})") from None
    return v


def _inside(base: Path, rel: Any, name: str) -> Path:
    """A file the request names, inside the piece only."""
    if not isinstance(rel, str) or not rel.strip():
        raise BadRequest(f"{name} ต้องเป็นชื่อไฟล์ในชิ้นงาน")
    p = PurePosixPath(rel.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or re.match(r"^[A-Za-z]:", rel):
        raise BadRequest(f"{name} ต้องเป็นไฟล์ในชิ้นงานเดียวกัน ห้ามชี้ออกนอกชิ้นงาน ({rel})")
    path = base.joinpath(*p.parts)
    if not path.resolve().is_relative_to(base.resolve()):
        raise BadRequest(f"{name} ต้องเป็นไฟล์ในชิ้นงานเดียวกัน ({rel})")
    if not path.is_file():
        raise BadRequest(f"ไม่พบไฟล์ {rel} ในชิ้นงาน ({name})")
    size = path.stat().st_size
    if not size:
        raise BadRequest(f"ไฟล์ {rel} ว่าง ({name})")
    if size > ORIGINAL_MAX:
        raise BadRequest(f"ไฟล์ {rel} ใหญ่เกิน {ORIGINAL_MAX // 1024 // 1024} MB ({name})")
    return path


def check_request(req: Any, base: Path) -> dict[str, Any]:
    """A watch request as the box will use it, or BadRequest in Thai. `source` has no default: a request that does
    not say live or replay is refused, so a test pair is never taken for the source as it is now."""
    if not isinstance(req, dict):
        raise BadRequest("รายการใน watch_requests ต้องเป็นแบบ {ชื่อ: ค่า}")
    wid = req.get("watch_id")
    who = f"คำขอเฝ้า {wid}" if isinstance(wid, str) else "คำขอเฝ้า"
    unknown = set(req) - REQUEST_KEYS
    if unknown:
        raise BadRequest(f"{who} มีช่องที่ไม่รู้จัก: {', '.join(sorted(unknown))} (รับ: {', '.join(sorted(REQUEST_KEYS))})")
    if not isinstance(wid, str) or not WATCH_ID.fullmatch(wid):
        raise BadRequest("watch_id ต้องเป็นชื่อสั้น ตัวอักษร ตัวเลข . _ - ไม่เกิน 80 ตัว")
    if req.get("source") not in SOURCES:
        raise BadRequest(f"{who}: source ต้องบอกว่า live (ดึงจากเว็บตอนนี้) หรือ replay (คู่ต้นฉบับที่แนบมา) "
                         f"ได้ {req.get('source')!r}")
    if req.get("mode") not in MODES:
        raise BadRequest(f"{who}: mode ต้องเป็น article listing หรือ table ได้ {req.get('mode')!r}")
    for k in ("url", "found_from"):
        if k in req and req[k] is not None and not (isinstance(req[k], str) and re.match(r"^https?://", req[k], re.I)):
            raise BadRequest(f"{who}: {k} ต้องขึ้นต้นด้วย http:// หรือ https://")
    for k in ("what", "question"):
        if req.get(k) is not None and not isinstance(req[k], str):
            raise BadRequest(f"{who}: {k} ต้องเป็นข้อความ")
    if req.get("table") is not None:
        if req["mode"] != "table":
            raise BadRequest(f"{who}: ช่อง table ใช้กับ mode table เท่านั้น")
        why = check_table_spec(req["table"])
        if why:
            raise BadRequest(f"{who}: {why}")
    if req.get("only") is not None:
        only = req["only"]
        if req["mode"] != "table":
            raise BadRequest(f"{who}: ช่อง only ใช้กับ mode table เท่านั้น")
        if not isinstance(only, dict) or set(only) - {"rows", "columns"} or not only or not all(
                isinstance(v, list) and v and all(isinstance(x, str) and x.strip() for x in v) for v in only.values()):
            raise BadRequest(f"{who}: only ต้องเป็น {{\"rows\": [ชื่อแถว…], \"columns\": [ชื่อคอลัมน์…]}} อย่างน้อยหนึ่งอย่าง")
    out = {k: req.get(k) for k in REQUEST_KEYS}
    if req["source"] == "live":
        if "replay" in req:
            raise BadRequest(f"{who}: source live ไม่รับช่อง replay (คู่ต้นฉบับใช้กับ source replay)")
        if not req.get("url"):
            raise BadRequest(f"{who}: source live ต้องบอก url")
        return out
    rp = req.get("replay")
    if not isinstance(rp, dict) or set(rp) != {"before", "after"}:
        raise BadRequest(f"{who}: source replay ต้องมี replay.before และ replay.after")
    files = {}
    for side in ("before", "after"):
        v = rp[side]
        if not isinstance(v, dict):
            raise BadRequest(f"{who}: replay.{side} ต้องบอก file และ content_type")
        bad = set(v) - VERSION_KEYS
        if bad:
            raise BadRequest(f"{who}: replay.{side} มีช่องที่ไม่รู้จัก: {', '.join(sorted(bad))}")
        if not isinstance(v.get("content_type"), str) or not v["content_type"].strip():
            raise BadRequest(f"{who}: replay.{side}.content_type ต้องบอกชนิดไฟล์ เช่น text/html")
        if v.get("url") is not None and not (isinstance(v["url"], str) and re.match(r"^https?://", v["url"], re.I)):
            raise BadRequest(f"{who}: replay.{side}.url ต้องขึ้นต้นด้วย http:// หรือ https://")
        if v.get("seen_at") is not None:
            _iso(v["seen_at"], f"{who}: replay.{side}.seen_at")
        files[side] = _inside(base, v.get("file"), f"{who}: replay.{side}.file")
    if not (req.get("url") or (rp["before"].get("url") and rp["after"].get("url"))):
        raise BadRequest(f"{who}: ต้องบอก url ของแหล่ง หรือ url ของทั้งสองฉบับ")
    out["_files"] = files
    return out


def sheet_values(sheet: dict[str, Any]) -> dict[str, Any]:
    """What a filter gate reads without opening the file (<piece>.values.json)."""
    return {k: sheet.get(k) for k in ("format", "run_kind", "watch_id", "status", "change_type", "cells_changed",
                                      "structure_same")} | {"mode": sheet["watch"]["mode"], "changes": len(sheet["changes"])}


def replay_sheet(req: dict[str, Any], now: str) -> dict[str, Any]:
    """The anvil-watch/0 sheet of one replay request (checked by check_request): the two attached originals compared,
    nothing fetched, nothing stored. Times the request gives are the feeder's word, never the date of the data."""
    rp, files = req["replay"], req["_files"]
    from . import docstore
    versions, bodies = {}, {}
    why = None
    for side in ("before", "after"):
        v, data = rp[side], files[side].read_bytes()
        fsha = hashlib.sha256(data).hexdigest()
        try:
            body, decoded = unwrap(data)
        except Unreadable as e:
            body, decoded, why = None, None, why or f"ฉบับ {side}: {e}"
        bodies[side] = body
        versions[side] = {"source": "replay", "file": v["file"], "url": v.get("url") or req.get("url"),
                          "content_type": v["content_type"], "seen_at": v.get("seen_at"),
                          "seen_at_basis": "ผู้ป้อนระบุ ไม่ใช่วันที่ของข้อมูล" if v.get("seen_at") else None,
                          "file_sha256": fsha, "sha256": hashlib.sha256(body).hexdigest() if body is not None else None,
                          "decoded": decoded, "reader": docstore.READER}
    url = req.get("url") or rp["after"].get("url")
    if why:
        r = {"status": "cannot_compare", "why": why, "same_bytes": False, "changes": []}
    else:
        r = compare(bodies["before"], bodies["after"], rp["after"]["content_type"], url, req["mode"],
                    req.get("table"), req.get("only"))
    changed = r["status"] == "changed"
    seen = (rp["before"].get("seen_at"), rp["after"].get("seen_at"))
    watch = {"mode": req["mode"], **{k: req[k] for k in ("what", "question", "found_from", "table", "only")
                                     if req.get(k) is not None}}
    sheet = {
        "format": FORMAT, "run_kind": "replay", "watch_id": req["watch_id"], "url": url, "final_url": None,
        "watch": watch, "status": r["status"],
        "checked": {"attempt_at": now, "success_at": now, "previous_success_at": None,
                    "failed_attempts_since_success": 0,
                    "basis": "เวลาที่กล่องเทียบคู่ต้นฉบับที่แนบมา ไม่ได้ดึงจากเว็บ"},
        "change_window": {"from": seen[0], "to": seen[1],
                          "basis": "ฉบับเดิมยังเห็นตอน from · ฉบับใหม่เห็นครั้งแรกตอน to · ผู้ป้อนระบุทั้งสองเวลา"}
        if changed and all(seen) else None,
        "published_at": None,
        "versions": versions, "same_bytes": r.get("same_bytes"),
    }
    for k in ("data_date", "change_type", "cells_changed", "structure_same", "structure_issues", "reading"):
        if k in r:
            sheet[k] = r[k]
    sheet["changes"] = [{"id": f"C{i}", **c} for i, c in enumerate(r["changes"], 1)]
    sheet["compared"] = r.get("compared")
    if r.get("why"):
        sheet["why"] = r["why"]
    return sheet
