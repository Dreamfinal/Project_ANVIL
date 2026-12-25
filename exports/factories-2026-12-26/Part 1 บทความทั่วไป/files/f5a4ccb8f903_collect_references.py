"""รวมลิงก์แหล่งอ้างอิงท้ายร่างบทความของ 03-2 นักเขียน

แทนสคริปต์ PowerShell เดิมที่เลิกใช้แล้ว ทำงานด้วยไลบรารีมาตรฐานของ Python 3.8+ เท่านั้น
ไม่ต้องติดตั้งแพ็กเกจเพิ่ม

    python tools/collect_references.py --draft <ร่างที่เขียนเสร็จ> --output <ไฟล์ใหม่สำหรับส่ง>

- อ่านเฉพาะตัวบทระหว่าง `<!-- เริ่มบทความ -->` กับ `<!-- จบบทความ -->`
- เก็บลิงก์ http(s) แบบ Markdown ในตัวบท (ตั้งแต่ H1 ถึงก่อน `## แหล่งอ้างอิง`) ไม่นับลิงก์รูป
  ลิงก์ในโค้ด และหมายเหตุภายในนอกตัวบท
- เรียงตามลำดับที่พบ ตัด URL ซ้ำ ชื่อรายการใช้ title ของลิงก์ ลิงก์ที่ไม่มี title เป็น error
  (ข้อความบนลิงก์เป็นคำเนื้อหา ไม่ใช่ชื่อเอกสาร 2026-11-20) ลิงก์ http ที่อ่านไม่ออกเป็น error ไม่ข้ามเงียบ
- เขียนรายการใหม่ใต้ `## แหล่งอ้างอิง` ลงไฟล์ใหม่ (ห้ามมีไฟล์อยู่ก่อน) ไม่แก้ไฟล์ร่างเดิม
- พบปัญหาให้จบด้วยรหัส 1 และข้อความ error ห้ามส่งร่างต่อ
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import OrderedDict

START_RE = re.compile(r"^<!-- เริ่มบทความ -->[ \t]*\r?$", re.M)
END_RE = re.compile(r"^<!-- จบบทความ -->[ \t]*\r?$", re.M)
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
ATX_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*\r?$")
HTTP_RE = re.compile(r"^[Hh][Tt][Tt][Pp][Ss]?://")
LABEL_ESCAPE_RE = re.compile(r"[\\`*_\[\]<>~&]")
EMPHASIS_RE = re.compile(r"(\*\*|__|\*|_)(?=\S)(.+?)(?<=\S)\1")
REFS_HEADING = "## แหล่งอ้างอิง"


class DraftError(Exception):
    pass


def lines_with_offsets(text: str):
    pos = 0
    for line in text.splitlines(keepends=True):
        yield pos, line
        pos += len(line)


def headings(text: str):
    """ATX headings นอก fenced code: (level, start, end_of_line_incl_newline, raw_line_stripped)."""
    fence = None
    for start, line in lines_with_offsets(text):
        m = FENCE_RE.match(line)
        if fence is None and m:
            fence = m.group(1)[0] * 3
            continue
        if fence is not None:
            if line.lstrip(" ").startswith(fence):
                fence = None
            continue
        h = ATX_RE.match(line)
        if h:
            yield len(h.group(1)), start, start + len(line), line.strip()


def mask_code(text: str) -> str:
    """แทนเนื้อใน fenced code และ inline code ด้วยช่องว่าง (คงตำแหน่งเดิม) เพื่อไม่ให้นับลิงก์ในโค้ด"""
    out = list(text)
    fence = None
    for start, line in lines_with_offsets(text):
        m = FENCE_RE.match(line)
        if fence is None and m:
            fence = m.group(1)[0] * 3
            inside = True
        elif fence is not None:
            inside = True
            if line.lstrip(" ").startswith(fence):
                fence = None
        else:
            inside = False
        if inside:
            for i in range(start, start + len(line)):
                if out[i] not in "\r\n":
                    out[i] = " "
    masked = "".join(out)
    for m in re.finditer(r"(`+)(.+?)\1", masked, re.S):
        for i in range(m.start(), m.end()):
            if out[i] not in "\r\n":
                out[i] = " "
    return "".join(out)


def find_bracket_end(text: str, i: int) -> int:
    """text[i] == '[' คืนตำแหน่ง ']' ที่จับคู่ (รองรับวงเล็บซ้อนและ backslash escape) หรือ -1"""
    depth = 0
    j = i
    while j < len(text):
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return j
        elif c == "\n" and j + 1 < len(text) and text[j + 1] in "\r\n":
            return -1  # ข้ามย่อหน้าไม่ได้
        j += 1
    return -1


def parse_destination(text: str, i: int):
    """text[i] == '(' คืน (url, title, end_index) หรือ None"""
    j = i + 1
    n = len(text)
    while j < n and text[j] in " \t\n\r":
        j += 1
    if j < n and text[j] == "<":
        k = text.find(">", j + 1)
        if k < 0 or "\n" in text[j + 1:k]:
            return None
        url = text[j + 1:k]
        j = k + 1
    else:
        depth = 0
        k = j
        while k < n:
            c = text[k]
            if c == "\\" and k + 1 < n:
                k += 2
                continue
            if c in " \t\r\n":
                break
            if c == "(":
                depth += 1
            elif c == ")":
                if depth == 0:
                    break
                depth -= 1
            k += 1
        url = text[j:k]
        j = k
    while j < n and text[j] in " \t\n\r":
        j += 1
    title = ""
    if j < n and text[j] in "\"'(":
        # ผ่อนจาก CommonMark: ตัวปิด title คือเครื่องหมายเดียวกับตัวเปิดที่ตามด้วย ")" (เว้นวรรคได้)
        # ชื่อเอกสารจริงจึงมี ' หรือ " ข้างในได้ เช่น 'isn't' และ title แบบ ( ) รองรับวงเล็บซ้อน
        opener = text[j]
        k = j + 1
        depth = 0
        while k < n:
            c = text[k]
            if c == "\\" and k + 1 < n:
                k += 2
                continue
            if c == "\n" and k + 1 < n and text[k + 1] in "\r\n":
                return None  # ข้ามย่อหน้าไม่ได้
            if opener == "(":
                if c == "(":
                    depth += 1
                elif c == ")":
                    if depth == 0:
                        break
                    depth -= 1
            elif c == opener:
                m = k + 1
                while m < n and text[m] in " \t":
                    m += 1
                if m < n and text[m] == ")":
                    break
            k += 1
        if k >= n:
            return None
        title = re.sub(r"\\(.)", r"\1", text[j + 1:k])
        if re.search(r"\]\(\s*<?[Hh][Tt][Tt][Pp][Ss]?://", title):
            return None  # title ไม่ปิดจนกลืนลิงก์ถัดไป ให้แจ้ง error แทนการทำลิงก์หาย
        j = k + 1
        while j < n and text[j] in " \t\n\r":
            j += 1
    if j >= n or text[j] != ")":
        return None
    return url, title.strip(), j + 1


def label_text(raw: str) -> str:
    """ข้อความบนลิงก์แบบตัวอักษรล้วน ตัดรูปภาพในลิงก์ ตัดเครื่องหมายเน้น และ escape"""
    raw = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", raw)
    prev = None
    while prev != raw:
        prev = raw
        raw = EMPHASIS_RE.sub(r"\2", raw)
    raw = raw.replace("`", "")
    raw = re.sub(r"\\(.)", r"\1", raw)
    return raw.strip()


def source_links(text: str):
    """คืนลิงก์ http(s) ตามลำดับ: dict(url, label, title)"""
    masked = mask_code(text)
    i = 0
    n = len(masked)
    while i < n:
        c = masked[i]
        if c == "\\":
            i += 2
            continue
        if c == "<":
            # autolink <https://...> ไม่นับ (สคริปต์เดิมข้ามเพราะไม่มีข้อความบนลิงก์)
            m = re.match(r"<[Hh][Tt][Tt][Pp][Ss]?://[^\s<>]+>", masked[i:])
            if m:
                i += m.end()
                continue
        if c == "[":
            is_image = i > 0 and masked[i - 1] == "!" and (i < 2 or masked[i - 2] != "\\")
            end = find_bracket_end(masked, i)
            if end > 0 and end + 1 < n and masked[end + 1] == "(":
                dest = parse_destination(text, end + 1)
                if dest is None and not is_image and HTTP_RE.match(masked[end + 2:end + 40].lstrip(" \t\r\n<")):
                    near = re.sub(r"\s+", " ", text[i:end + 80])
                    raise DraftError(f"Unparsable source link near: {near}")
                if dest:
                    url, title, after = dest
                    if not is_image and HTTP_RE.match(url):
                        if re.search(r"[\s<>\\]", url):
                            raise DraftError(f"Unsupported citation URL: {url}")
                        label = label_text(text[i + 1:end])
                        if label:
                            yield {"url": url, "label": label, "title": title}
                    i = after
                    continue
        i += 1


def build(draft: str):
    starts = list(START_RE.finditer(draft))
    ends = list(END_RE.finditer(draft))
    if len(starts) != 1 or len(ends) != 1 or starts[0].start() >= ends[0].start():
        raise DraftError("Expected one pair of draft article markers.")
    article_start = starts[0].end()
    article_end = ends[0].start()
    article = draft[article_start:article_end]

    hs = list(headings(article))
    titles = [h for h in hs if h[0] == 1]
    refs = [h for h in hs if h[0] == 2 and h[3] == REFS_HEADING]
    if len(titles) != 1 or len(refs) != 1 or hs[-1] is not refs[0] or titles[0][1] >= refs[0][1]:
        raise DraftError("Expected one article title and one final references heading.")
    ref_line_start, ref_line_end = refs[0][1], refs[0][2]
    ref_line = article[ref_line_start:ref_line_end]
    if not ref_line.endswith("\n"):
        raise DraftError("Expected a newline after the references heading.")
    newline = "\r\n" if ref_line.endswith("\r\n") else "\n"

    list_start = article_start + ref_line_end
    old_list = draft[list_start:article_end]
    old_names = {}
    for line in old_list.splitlines():
        if not line.strip():
            continue
        m = re.match(r"^ {0,3}[-*+][ \t]+(.*)$", line)
        if not m:
            raise DraftError("References section must be empty or contain a list of source links.")
        item = m.group(1).strip()
        links = list(source_links(item))
        if len(links) != 1 or not re.fullmatch(r"\[.*\]\(.*\)", item, re.S):
            raise DraftError("Each existing references entry must be a single source link.")
        old_names.setdefault(links[0]["url"], links[0]["label"])

    body = article[titles[0][1]:ref_line_start]
    entries: "OrderedDict[str, str]" = OrderedDict()
    untitled = []
    for link in source_links(body):
        if link["url"] in entries:
            continue
        if not link["title"]:
            # ข้อความบนลิงก์เป็นคำเนื้อหา (ไม่เอ่ยชื่อแหล่ง หัวหน้ากำหนด 2026-11-20) จึงใช้เป็นชื่อรายการไม่ได้
            untitled.append(link["url"])
            continue
        entries[link["url"]] = link["title"]
    if untitled:
        raise DraftError(
            "Link has no document title: " + ", ".join(untitled)
            + ' . Add [text](URL "document title") using the exact title from the research file.')
    if not entries:
        raise DraftError("No article citations found. Check the draft link format before staging.")

    lines = []
    for url, label in entries.items():
        safe = re.sub(r"\s+", " ", LABEL_ESCAPE_RE.sub(lambda m: "\\" + m.group(0), label))
        lines.append(f"- [{safe}](<{url}>)")
    new_list = newline + newline.join(lines) + newline + newline
    staged = draft[:list_start] + new_list + draft[article_end:]
    added = sum(1 for u in entries if u not in old_names)
    removed = sum(1 for u in old_names if u not in entries)
    return staged, len(entries), added, removed


def main(argv=None) -> int:
    t0 = time.perf_counter()
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # ข้อความ ERROR ที่ยกตัวบทไทยไม่เพี้ยนบน Windows console
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--draft", "-DraftPath", dest="draft", required=True)
    ap.add_argument("--output", "-OutputPath", dest="output", required=True)
    args = ap.parse_args(argv)
    try:
        src = os.path.abspath(args.draft)
        dst = os.path.abspath(args.output)
        if os.path.exists(dst):
            raise DraftError("Output already exists. Use a new staging path.")
        with open(src, "rb") as f:
            raw = f.read()
        has_bom = raw.startswith(b"\xef\xbb\xbf")
        try:
            draft = raw[3 if has_bom else 0:].decode("utf-8", errors="strict")
        except UnicodeDecodeError as e:
            raise DraftError(f"Draft is not valid UTF-8: {e}")
        staged, sources, added, removed = build(draft)
        data = (b"\xef\xbb\xbf" if has_bom else b"") + staged.encode("utf-8")
        with open(dst, "xb") as f:
            f.write(data)
    except (DraftError, OSError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print(json.dumps({
        "Sources": sources, "Added": added, "Removed": removed,
        "ElapsedMs": round((time.perf_counter() - t0) * 1000, 3), "Output": dst,
    }, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
