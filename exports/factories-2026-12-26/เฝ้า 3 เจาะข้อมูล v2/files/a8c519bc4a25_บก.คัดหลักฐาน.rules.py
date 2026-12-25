"""กติกาของกล่อง "2.2 บก.คัดหลักฐาน" (เฝ้า 3 เจาะข้อมูล · AI คิดอย่างเดียว)

ANVIL รัน `python บก.คัดหลักฐาน.rules.py before|after <โฟลเดอร์งาน>`
before: หาไฟล์ของข่าวในขาเข้า (ชิ้นที่ 2.1 ส่งมา) แนบไฟล์ที่ไม่ซ้ำกันทุกไฟล์ให้ AI อ่าน
after:  ตรวจคำตอบ แล้วทำชิ้นงานหนึ่งชิ้นเป็นโฟลเดอร์ <เลขข่าว>/ ส่งทาง หลักฐาน (ไปเฝ้า 4) หรือ พักงาน
    <เลขข่าว>/<ทุกไฟล์ที่ 2.1 ส่งมา>          ชื่อ โฟลเดอร์ และเนื้อหาเดิมทุกไบต์ (from)
    <เลขข่าว>/ผลคัดหลักฐาน-<เลขข่าว>.md      จากคำตอบของ AI (พักงาน: พักงาน-<เลขข่าว>.md)
สิ่งที่เฝ้า 4 (บก.วางโครง) ต้องได้: ข้อมูลดิบ ผลเจาะ ผลตรวจตัวเลข ผลคัดหลักฐาน ใบงาน (category subcat tags)
ส่งทาง หลักฐาน ได้เมื่อมีข้ออ้างที่ "ผ่าน" อย่างน้อยหนึ่งข้อ · ขาเข้าไม่มีผลเจาะหรือผลตรวจตัวเลข = กติกาพักงานเอง
ไม่เขียนแผนข่าว (เป็นงานของ บก.วางโครง เฝ้า 4) · _data-*.json ระดับบนสุด (ป้ายโฟลเดอร์ของ ANVIL) ไม่ส่งต่อ
คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไร
"""
import hashlib
import json
import re
import sys
from pathlib import Path

PASS, PARK = "หลักฐาน", "พักงาน"
STATUS = ["ผ่าน", "ใช้โดยมีเงื่อนไข", "ยังไม่ยืนยัน"]
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


OUT = "_form_before.json" if stage == "before" else "_form_result.json"
if not (caps.get("form_result_folders") and caps.get("form_result_from")):  # a worker before ANVIL item 211
    write(OUT, {"error": "เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
                         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", "retry": False})
    sys.exit(0)
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
if not inputs:
    write(OUT, {"error": "ไม่มีไฟล์ขาเข้า", "retry": False}); sys.exit(0)
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<port>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}


def folder_note(p: str) -> bool:
    """ANVIL's own folder note: _data-*.json at the top, or one an earlier AI copied deeper ({"folder": ...} only)."""
    if not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return False
    if "/" not in rel[p]:
        return True
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return False
    return isinstance(d, dict) and set(d) == {"folder"}


inputs = [p for p in inputs if not folder_note(p)]
sha = {p: hashlib.sha256((job / p).read_bytes()).hexdigest() for p in inputs}
depth = lambda p: (rel[p].startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/")), rel[p].count("/"), len(rel[p]))
# เลขข่าว (9 ธ.ค. 2569 คุณBig อนุมัติ): ข่าว ryt9 ใช้เลขล้วน · ข่าวเว็บคู่แข่ง 7 เว็บ (เฝ้า 1 กรุ๊ป 7 เว็บ) ใช้รหัส 10 ตัว 0-9a-f
# และไฟล์ข้อมูลดิบชื่อ <เว็บ>-<รหัส>.md (bbc cna cnbc dailyupside guardian kitco straitstimes) · รหัสใบ = รหัสข่าว + 4 หลัก
RAW_SITES = "ryt9|bbc|cna|cnbc|dailyupside|guardian|kitco|straitstimes"
NID = r"\d+|[0-9a-f]{10}(?:\d{4})?"
codes = {m.group(1) for p in inputs for m in [re.fullmatch(rf"(?:{RAW_SITES}|ผลเจาะ|ใบงาน|ผลตรวจตัวเลข)-({NID})\.md", Path(p).name)] if m}
if len(codes) != 1:
    write(OUT, {"error": f"ขาเข้าต้องเป็นข่าวเดียว (เจอเลขข่าว {sorted(codes) or 'ไม่มี'} ใน {', '.join(rel[p] for p in inputs[:10])})",
                "retry": False})
    sys.exit(0)
code = codes.pop()
pick = lambda pat: next(iter(sorted((p for p in inputs if re.fullmatch(pat, Path(p).name)), key=depth)), None)
dig, checked = pick(rf"ผลเจาะ-{code}\.md"), pick(rf"ผลตรวจตัวเลข-{code}\.md")
sheet = pick(rf"(?:ใบงาน|ใบงานตั้งประเด็น|ใบงาน-ตั้งประเด็น)-{code}\.md")
missing = (["ผลเจาะ-" + code + ".md"] if not dig else []) + (["ผลตรวจตัวเลข-" + code + ".md"] if not checked else [])

SRC_ATTACH_MAX = 450_000  # ไบต์รวมของไฟล์ที่แนบ (เหมือน 2.1): ต้นฉบับ/ แนบเท่าที่พอ (งบแนบของโหมดแบบฟอร์มคือ 600 KB เกินแล้วงานตกทันที)


def src_url(p: str) -> str:
    m = re.search(r"^URL:\s*(\S+)", (job / p).read_text(encoding="utf-8-sig", errors="replace")[:3000], re.M)
    return m.group(1) if m else "ไม่ระบุ"


in_src = lambda p: rel[p].startswith("ต้นฉบับ/")  # หน้าเว็บที่สคริปต์ของนักเจาะดึงมาตรงตัว (2 ธ.ค. 2569)
if stage == "before":
    seen, attach, big, used = set(), [], [], 0
    for p in sorted(inputs, key=lambda p: (in_src(p), depth(p))):
        if p.endswith((".md", ".json", ".txt")) and sha[p] not in seen:
            seen.add(sha[p])
            size = (job / p).stat().st_size
            if in_src(p) and used + size > SRC_ATTACH_MAX:
                big.append(p); continue
            used += size; attach.append(p)
    print(f"ข่าว {code} · ขาเข้า {len(inputs)} ไฟล์ · แนบให้ AI {len(attach)} ไฟล์ที่ไม่ซ้ำ"
          + (f" · ขาด {', '.join(missing)} (จะพักงาน)" if missing else ""))
    before = {"attach": attach}
    if missing:
        before["prompt"] = (f"ขาเข้าขาด {', '.join(missing)} กติกาของกล่องจะพักงานข่าวนี้เอง "
                            "ให้ตอบแบบฟอร์มสั้น ๆ จากไฟล์ที่มี")
    if big:
        before["prompt"] = (before.get("prompt", "") + "\n" if before.get("prompt") else "") + (
            "ไฟล์ต้นฉบับต่อไปนี้ยาวเกินงบแนบจึงไม่ได้แนบมา (ยังส่งต่อในแพ็กครบ): "
            + " | ".join(f"{rel[p]} (URL {src_url(p)})" for p in big))
    write("_form_before.json", before)
    sys.exit(0)

answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
port, r = answer["port"], answer["record"]
WEB_LINKS = False
# --- links (29 Nov 2026, คุณTop "กลับไปเฝ้า 3 2.1"): an AI does not copy a link, it types it again, and long links that
# spell Thai in %E0%B8%.. come out bent (12860013: 2.1 typed the report's download link with Thai letters inside the
# code, 2.2 typed it again bent another way, and every box after carried it to the articles). So every link in the
# answer is checked here, where it is born. WEB_LINKS False (a box with no internet): a link must be in its files.
# Round 2 (29 Nov 2026 evening, คุณTop "อนุญาต เริ่มเลย", phase 7 item 224): 2.1 then typed 4 links of 3 news with
# letters missing and the code still whole (12860055 "เปิดประวัต" → "ปิดประวัต", 12860053 "responds+to+Taiwan" →
# "responds+Taiwan"), which round 1 could not see. A worker with item 224 writes _form_web.json, the pages its search
# tool found or opened, with the addresses the tool gave: a link of the answer must be one of those or of the files.
# Mended without asking: the same page written decoded or without the last /, a link cut short, a link with letters
# (not digits: Q2 / Q3 are other papers) left out, a bent one close to one link. No clear match = answer again.
# A worker before item 224 (no list): a link that is not bent passes, as in round 1.
import difflib
import urllib.parse
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")
THAI = re.compile(r"[฀-๿]")
bent = lambda u: bool(re.search(r"%(?![0-9A-Fa-f]{2})", u) or (THAI.search(u) and re.search(r"%E0%B[89]", u, re.I)))
plain = lambda u: urllib.parse.unquote(u).rstrip("/")
host = lambda u: u.split("/")[2].lower() if u.count("/") >= 2 else ""
good = {u.rstrip(".,;:") for p in inputs if p.endswith((".md", ".txt", ".json"))
        for u in LINK.findall((job / p).read_text(encoding="utf-8-sig", errors="replace")) if not bent(u.rstrip(".,;:"))}
web, pages = None, []
if WEB_LINKS and (job / "_form_web.json").exists():
    try:
        pages = [p for p in json.loads((job / "_form_web.json").read_text(encoding="utf-8")).get("pages") or []
                 if isinstance(p, dict) and isinstance(p.get("url"), str) and not bent(p["url"])]
        web = [p["url"] for p in pages]
    except (ValueError, AttributeError):
        web, pages = None, []
known = good | set(web or [])
by_plain = {}
for g in known:
    by_plain.setdefault(plain(g), set()).add(g)


def dropped(u: str, g: str) -> bool:
    """u = g with a few letters left out (not digits), same site."""
    a, b = plain(u), plain(g)
    if host(u) != host(g) or not 0 < len(b) - len(a) <= 12:
        return False
    ops = difflib.SequenceMatcher(None, b, a, autojunk=False).get_opcodes()
    return all(o[0] in ("equal", "delete") for o in ops) and \
        not any(ch.isdigit() for o in ops if o[0] == "delete" for ch in b[o[1]:o[2]])


def file_link(u: str) -> str | None:
    """9 Dec 2026 (คุณBig "แก้ทาง ก"): a researcher names a fetched page ต้นฉบับ/ต้นฉบับ-<n>-<site>.md, and 2.2 typed
    that name back as an address (dailyupside f4392b20180124: "https://www.sec.gov.md/" from ต้นฉบับ-1-www.sec.gov.md,
    the try answered again for it). A link that is only an attached file's name is that file's page: the URL: line the box wrote
    in it, when the files of that name agree on one address."""
    s = urllib.parse.urlsplit(u)
    name = urllib.parse.unquote(s.netloc).lower()
    if s.path.strip("/") or s.query or s.fragment or not name.endswith((".md", ".txt")):
        return None
    urls = set()
    for p in inputs:
        base = p.replace("\\", "/").rsplit("/", 1)[-1].lower()
        if base == name or re.sub(r"^[^-/]+-\d+(?:-\d+)?-", "", base) == name:  # CC N1: the name after ต้นฉบับ-<n>-, not any tail
            m = re.search(r"^URL:\s*(https?://\S+)", (job / p).read_text(encoding="utf-8-sig", errors="replace"), re.M)
            if m:
                urls.add(m.group(1).rstrip(".,;:"))
    return next(iter(urls)) if len(urls) == 1 and next(iter(urls)) in known else None


def mend(u: str) -> str | None:
    if u in known:
        return u
    g = file_link(u)
    if g:
        return g
    same = by_plain.get(plain(u)) or set()
    if len(same) == 1:
        return next(iter(same))
    # before "cut short": a clean address of a page the tool gave with ?trk= is that page, kept clean (round 3)
    g = same_page(u)
    if g:
        return g
    longer = [g for g in known if g.startswith(u) and len(g) > len(u)]
    # cut short, maybe inside a %XX (then only that last bit is bent)
    if len(longer) == 1 and not bent(re.sub(r"%[0-9A-Fa-f]?$", "", u)) and u.split("://", 1)[-1].strip("/").count("/"):
        return longer[0]
    twins = [g for g in known if dropped(u, g)]
    if len(twins) == 1:
        return twins[0]
    # Round 3 (30 Nov 2026, คุณTop "ช่วยแก้ปัญหานี้ด้วย"): 7 news of the day were lost after 3 tries each, and 17 of the
    # 21 tries had opened the very page they cited but wrote its address another way than the tool gave it: AP's
    # address with the story's words before its id (tool: apnews.com/article/<id>), CME's page as .html (tool: the
    # same page with ?videoId=…), Nikkei's /en/ page of the same day, a Kiplinger address with 4 words left out, and
    # 1,100–1,400-letter Thai addresses of bangchak.co.th / sermsang.com typed again with a letter or two wrong (the
    # old near match below fits only a link bent after its ?). Each of these mends to the tool's address of that
    # page, and only when exactly one page fits.
    # Round 4 (1 Dec 2026, the team via คุณTop, "ทำตามแผน"): 2.1 lost 12859681 and 12860076 after 3 tries each. The
    # tool's StreetInsider address is "as%C2%A0rifts%2Bemerge" (a no-break space and plus signs between words in the
    # site's own address); the AI typed it right once and as "rifts%C2%A0emerge" in the same answer, 6 tries of 6.
    # Nothing in ANVIL changed it. same_words mends it to the tool's address, letter for letter.
    for g in [same_words(u), same_id(u), same_stem(u), fewer_words(u)]:
        if g:
            return g
    if bent(u):
        # bent only after the ? (round 1: PCD's file link with its Thai name in &n=…): the close one of that address
        near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in known
                       if g.split("?", 1)[0] == u.split("?", 1)[0]), reverse=True)
        if near and near[0][0] >= 0.8 and (len(near) == 1 or near[0][0] - near[1][0] >= 0.05):
            return near[0][1]
        return None
    if not WEB_LINKS or web is not None:
        return None
    return u


def parts(u: str) -> tuple[str, str, str]:
    """(site without www., path without .html/.htm/.aspx/.php and the last /, query) of a link, decoded"""
    s = urllib.parse.urlsplit(urllib.parse.unquote(u))
    return (s.netloc.lower().removeprefix("www."), re.sub(r"\.(html?|aspx|php)$", "", s.path.rstrip("/"), flags=re.I),
            s.query)


def only(found: list[str]) -> str | None:
    found = list(dict.fromkeys(found))
    return found[0] if len(found) == 1 else None


def same_page(u: str) -> str | None:
    """the page written with or without www., .html, the last /, a 2-letter language folder (/en/), or (when the
    answer has none) the tool's ?query: the tool's address of it"""
    h, p, q = parts(u)
    lang = lambda path: re.sub(r"^/[a-z]{2}(?=/)", "", path)  # noqa: E731
    g = only([g for g in known if parts(g)[0] == h and parts(g)[1] == p and (not q or parts(g)[2] == q)])
    if g and not q:
        # the answer's own address had no ?query: the tool's without its ?trk= / ?videoId= / ?fresh= add-on
        return urllib.parse.urlsplit(g)._replace(query="", fragment="").geturl()
    return g or only([g for g in known if parts(g)[0] == h and lang(parts(g)[1]) == lang(p) and parts(g)[2] == q])


def same_id(u: str) -> str | None:
    """the page's own id (16+ hex letters with digits, as AP's) in one known address of the site"""
    h, p, _ = parts(u)
    ids = [t for t in re.findall(r"(?<![0-9a-z])[0-9a-f]{16,}(?![0-9a-z])", p.lower())
           if re.search(r"\d", t) and re.search(r"[a-f]", t)]
    return only([g for t in ids for g in known if parts(g)[0] == h and t in parts(g)[1].lower()])


SEP = re.compile(r"[+\s ​]+")
words = lambda u: SEP.sub(" ", urllib.parse.unquote(u)).strip().rstrip("/")  # noqa: E731


def same_words(u: str) -> str | None:
    """the same address with other marks between its words (+ · %2B · %20 · %C2%A0 no-break space · a space): the one
    known address it fits, as the tool or the file wrote it. The answer's own way is never kept, so a "+" and a space
    that lead to two pages on some site can't send a reader to a page nobody opened."""
    w = words(u)
    return only([g for g in known if parts(g)[0] == parts(u)[0] and words(g) == w])


def nearest(u: str) -> str | None:
    """the known address of the same site closest to u (for the message only, never to mend)"""
    near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in known
                   if parts(g)[0] == parts(u)[0]), reverse=True)
    return near[0][1] if near and near[0][0] >= 0.8 else None


def where_apart(u: str, g: str) -> str:
    """ "from letter N: sent `…` · in the file `…`": the part that differs, with a few letters around it"""
    i = next((k for k, (a, b) in enumerate(zip(u, g)) if a != b), min(len(u), len(g)))
    j = 0
    while j < min(len(u), len(g)) - i and u[-1 - j] == g[-1 - j]:
        j += 1
    cut = lambda s: s[max(0, i - 8):len(s) - max(0, j - 8)]  # noqa: E731
    return (f"ต่างกันตั้งแต่ตัวที่ {i + 1}: ลิงก์ที่ส่งมาตรวจ `{cut(u)}` · "
            f"{'ลิงก์ในไฟล์ที่แนบ' if g in good else 'ลิงก์ที่เครื่องมือให้'} `{cut(g)}` (ทั้งเส้น: {g[:300]})")


def same_stem(u: str) -> str | None:
    """a long address typed again wrong after its last folder with a number (…/bangchak-news/2062/, …/206843/): the
    one known address of the site that starts with that"""
    h, p, _ = parts(u)
    m = re.match(r"^(.*/[^/]*\d[^/]*)/[^/]{20,}$", p)
    return only([g for g in known if m and parts(g)[0] == h and parts(g)[1].startswith(m.group(1) + "/")])


def fewer_words(u: str) -> str | None:
    """the last folder with up to 6 words (no numbers) left out of a known one: same site and folders before it"""
    h, p, q = parts(u)
    head, _, last = p.rpartition("/")
    mine = last.lower().split("-")

    def fits(g: str) -> bool:
        gh, gp, gq = parts(g)
        ghead, _, glast = gp.rpartition("/")
        theirs = glast.lower().split("-")
        if gh != h or ghead != head or gq != q or not 0 < len(theirs) - len(mine) <= 6 or len(mine) < 3:
            return False
        it = iter(theirs)
        if not all(w in it for w in mine):
            return False
        left = list(theirs)
        for w in mine:
            left.remove(w)
        return not any(ch.isdigit() for w in left for ch in w)
    return only([g for g in known if fits(g)])


def tool_pages_of(u: str) -> list[str]:
    """what the tool gave of this site, for the message: opened pages first, short ones first"""
    h = parts(u)[0]
    seen = {p["url"]: p.get("seen") for p in pages} if pages else {}
    mine = [g for g in known if parts(g)[0] == h]
    return sorted(mine, key=lambda g: (seen.get(g) != "เปิดอ่าน", len(g)))[:5]


wrong = []


def mended(x):
    if isinstance(x, str):
        def one(m):
            u = m.group(0).rstrip(".,;:")
            g = mend(u)
            if g is None:
                wrong.append(u)
                return m.group(0)
            return g + m.group(0)[len(u):]
        return LINK.sub(one, x)
    if isinstance(x, list):
        return [mended(v) for v in x]
    if isinstance(x, dict):
        return {k: mended(v) for k, v in x.items()}
    return x


r = mended(r)
if wrong:
    u = wrong[0]
    why = ("ลิงก์นี้เพี้ยน (ตัวอักษรไทยหรือ % แทรกในรหัสลิงก์) และไม่ตรงกับลิงก์ใดในไฟล์ที่แนบหรือหน้าที่ค้นเจอ" if bent(u) else
           "ลิงก์นี้ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา (ทั้งในผลค้นหาและหน้าที่เปิดได้) และไม่มีในไฟล์ที่แนบ" if WEB_LINKS else
           "กล่องนี้ไม่ได้เปิดเว็บ ลิงก์ต้องคัดจากไฟล์ที่แนบ แต่ลิงก์นี้ไม่มีในไฟล์ใดเลย")
    write("_form_result.json", {"error": f"{why}: {u[:300]} · คัดลอกลิงก์จากไฟล์ที่แนบหรือจากผลค้นหาทุกตัวอักษร"
                                         + (" ลิงก์ที่เห็นในเนื้อหน้า (เช่นลิงก์ดาวน์โหลดยาวๆ) ให้อ้างหน้าที่เปิดอ่านซึ่งมีลิงก์นั้นแทน"
                                            " ห้ามแต่งหรือเดาลิงก์" if WEB_LINKS else
                                            " ถ้าหาไม่เจอ ให้อ้างชื่อไฟล์หรือหน้าที่มีอยู่แทน ห้ามพิมพ์ลิงก์ขึ้นเอง")
                                         + (f" (มีลิงก์แบบนี้ {len(set(wrong))} ลิงก์)" if len(set(wrong)) > 1 else "")
                                         # round 4: a close known address, and where the two part (6 tries of 6 sent
                                         # the same address back: the list below had the right one, the AI could
                                         # not see the 3 letters that differ)
                                         + (f" · {where_apart(u, nearest(u))}" if nearest(u) else "")
                                         # what the tool gave of that site (round 3: the AI typed AP's same address 3
                                         # times, not knowing which the tool had)
                                         + ((" · ที่อยู่ของเว็บนี้ที่เครื่องมือให้มา (เลือกหน้าที่ใช้จริงแล้วคัดลอกทั้งที่อยู่): "
                                             + " | ".join(g[:300] for g in tool_pages_of(u))) if tool_pages_of(u) else
                                            f" · เครื่องมือไม่ได้ให้หน้าใดของ {parts(u)[0]} เลย (หน้าที่เปิดไม่ได้ไม่มีที่อยู่) อ้างหน้าอื่นที่เปิดได้แทน"
                                            if WEB_LINKS and web is not None else ""),
                                "retry": True})
    sys.exit(0)
s = lambda x: " ".join(str(x or "").split())
claims = r.get("ข้ออ้าง") or []
cut = [x for x in r.get("ข้อที่ตัด") or [] if len(s(x.get("ข้ออ้าง"))) >= 5]
problems = []
if missing:
    port = PARK
elif port == PARK:
    if len(s(r.get("เหตุผลที่พักงาน"))) < 20:
        problems.append("พักงาน ต้องบอกเหตุผลและสิ่งที่ขาดในช่อง เหตุผลที่พักงาน")
    elif any(c.get("สถานะ") == "ผ่าน" for c in claims):
        problems.append("มีข้ออ้างที่ผ่านแล้ว จึงพักงานไม่ได้ ให้ส่งทาง หลักฐาน (พักงานเฉพาะเมื่อไม่มีข้อเท็จจริงที่ยืนยันได้เลย "
                        "หรือข้อเท็จจริงหลักขัดกันจนบอกไม่ได้ว่าเกิดอะไรขึ้น ถ้าเป็นกรณีหลัง ให้ปรับสถานะข้ออ้างให้ตรง)")
else:
    for k, c in enumerate(claims, 1):
        empty = [f for f in ("ข้ออ้าง", "หลักฐาน", "ความเป็นอิสระของแหล่ง", "ถ้อยคำที่ใช้ได้") if len(s(c.get(f))) < 3]
        if empty:
            problems.append(f"ข้ออ้าง {k} ช่องว่าง: {', '.join(empty)}")
        if c.get("สถานะ") not in STATUS:
            problems.append(f"ข้ออ้าง {k} สถานะต้องเป็น {' | '.join(STATUS)}")
        if c.get("สถานะ") != "ผ่าน" and len(s(c.get("เงื่อนไขหรือข้อจำกัด"))) < 5:
            problems.append(f"ข้ออ้าง {k} สถานะ {c.get('สถานะ')} ต้องบอกเงื่อนไขหรือข้อจำกัด")
    if not any(c.get("สถานะ") == "ผ่าน" for c in claims):
        problems.append("ส่งทาง หลักฐาน ต้องมีข้ออ้างที่ผ่านอย่างน้อยหนึ่งข้อ ถ้าไม่มีเลย ให้เลือก port พักงาน พร้อมเหตุผล")
    for f, n in (("แกนข่าว", 20), ("คำตอบคำถามผู้อ่าน", 20)):
        if len(s(r.get(f))) < n:
            problems.append(f"{f} ว่างหรือสั้นเกินไป")
    if s(r.get("เหตุผลที่พักงาน")):
        problems.append("ไม่ได้พักงาน แต่ช่อง เหตุผลที่พักงาน มีข้อความ ให้ใส่ \"\" หรือเลือก port พักงาน")
if problems:
    write("_form_result.json", {"error": " · ".join(problems[:12]), "retry": True})
    sys.exit(0)

# --- the piece: everything 2.1 sent, as it was, plus this box's file
mine = f"ผลคัดหลักฐาน-{code}.md" if port == PASS else f"พักงาน-{code}.md"
files = []
for p in inputs:
    name = rel[p]
    if name == mine:  # an older file with the name this box writes keeps its bytes under another name
        name = f"แนบจากงานก่อน/{Path(mine).stem}-ฉบับก่อนหน้า.md"
    files.append({"name": f"{code}/{name}", "from": p})
sheet_text = (job / sheet).read_text(encoding="utf-8-sig") if sheet else ""


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", sheet_text, re.M)
    return m.group(1).strip() if m else "ไม่ระบุในใบงาน"


def section(title: str) -> str:
    m = re.search(rf"^## {re.escape(title)}\s*\n+(.+?)(?=\n## |\Z)", sheet_text, re.M | re.S)
    return " ".join(m.group(1).split()) if m else "ไม่ระบุในใบงาน"


raws = sorted(rel[p] for p in inputs if re.fullmatch(rf"(?:{RAW_SITES})-{code}\.md", Path(p).name))
links = ["## ไฟล์ในแพ็ก", "",
         *[f"- ข้อมูลดิบฉบับเต็ม: [{n}]({n})" for n in raws[:1]],
         *([f"- ผลเจาะฉบับเต็ม: [{rel[dig]}]({rel[dig]})"] if dig else ["- ผลเจาะ: ไม่มีในขาเข้า"]),
         *([f"- ผลตรวจตัวเลข: [{rel[checked]}]({rel[checked]})"] if checked else ["- ผลตรวจตัวเลข: ไม่มีในขาเข้า"]),
         *([f"- ใบงาน: [{rel[sheet]}]({rel[sheet]})"] if sheet else []),
         *(["- ข้อเสนอและเอกสารต้นฉบับ: [ข้อเสนอเดิม/](ข้อเสนอเดิม/)"] if any(rel[p].startswith("ข้อเสนอเดิม/") for p in inputs) else []),
         *(["- ต้นฉบับจากเว็บ (สคริปต์ของนักเจาะดึงมาเก็บตรงตัว): [ต้นฉบับ/](ต้นฉบับ/)"] if any(in_src(p) for p in inputs) else []),
         *(["- ไฟล์จากงานก่อน: [แนบจากงานก่อน/](แนบจากงานก่อน/)"] if any(f["name"].startswith(f"{code}/แนบจากงานก่อน/") for f in files) else []), ""]
head = [f"- รหัสข่าว: {code}", f"- category: {field('category')}", f"- subcat: {field('subcat')}",
        f"- วันที่ข่าว: {field('วันที่ข่าว')}", f"- tags: {field('tags')}", f"- ผู้อ่านหลัก: {section('ผู้อ่านหลัก')}",
        f"- คำถามผู้อ่าน: {section('คำถามหลัก')}", ""]
if port == PARK:
    why = (f"ขาเข้าขาด {', '.join(missing)} บก.คัดหลักฐานจึงคัดไม่ได้ ต้องส่งไฟล์ที่ขาดมาก่อน" if missing
           else (r.get("เหตุผลที่พักงาน") or "").strip())
    text = "\n".join([f"# พักงาน — {code}", "", *head, "## เหตุผลที่พักงาน", "", why, "",
                      *(["## ข้อจำกัด", "", r["ข้อจำกัด"].strip(), ""] if not missing and s(r.get("ข้อจำกัด")) else []), *links])
else:
    body = []
    for st in STATUS:
        group = [c for c in claims if c.get("สถานะ") == st]
        if not group:
            continue
        body += [f"### {st}", ""]
        for k, c in enumerate(group, 1):
            body += [f"{k}. **{s(c['ข้ออ้าง'])}**", f"   - ถ้อยคำที่ใช้ได้: {s(c['ถ้อยคำที่ใช้ได้'])}",
                     f"   - หลักฐาน: {s(c['หลักฐาน'])}", f"   - ความเป็นอิสระของแหล่ง: {s(c['ความเป็นอิสระของแหล่ง'])}"]
            if s(c.get("เงื่อนไขหรือข้อจำกัด")):
                body.append(f"   - เงื่อนไขหรือข้อจำกัด: {s(c['เงื่อนไขหรือข้อจำกัด'])}")
        body.append("")
    text = "\n".join([f"# ผลคัดหลักฐาน — {code}", "", *head,
                      "## แกนข่าว", "", (r.get("แกนข่าว") or "").strip(), "",
                      "## คำตอบคำถามผู้อ่านจากหลักฐาน", "", (r.get("คำตอบคำถามผู้อ่าน") or "").strip(), "",
                      "## ข้ออ้างและสถานะ", "", *body,
                      *(["## ข้อที่ตัดและเหตุผล", "", *[f"- {s(x['ข้ออ้าง'])} — {s(x.get('เหตุผล'))}" for x in cut], ""] if cut else []),
                      "## ข้อจำกัด", "", (r.get("ข้อจำกัด") or "").strip() or "ไม่ได้ระบุ", "", *links])
files.append({"name": f"{code}/{mine}", "text": text})
n = {st: sum(c.get("สถานะ") == st for c in claims) for st in STATUS}
print(f"ข่าว {code} → {port} · " + " · ".join(f"{k} {v}" for k, v in n.items()) + f" · ตัด {len(cut)} · ส่ง {len(files)} ไฟล์")
write("_form_result.json", {"port": port, "files": files})
