"""01 ตัวคิดงาน · โหมดซิ่ง (ANVIL form mode, "AI คิดอย่างเดียว"): the rules of the box.

ANVIL runs `python -X utf8 เครื่องมือ/01_brief_rules.py before|after <job folder>`.
Built by build.py from the box's box.py (sha256 e640678780282e1b055829598201589b37162dbb9cc2dee260d0faa12090883d): the code between the two marks is that file's own
Brief check and code register, unchanged.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys

BRIEF_PORT = "Brief"
MODES = ("คิดเองทั้งหมด", "เติมจากโครงของพี่หวาน")
LEVELS = ("beginner", "intermediate", "pro")
MAX_META = 160
MAX_ADDED_H2 = 3  # fill mode: H2 01 may add on top of the request (owner, 18 Nov 2026)
MAX_H3_PER_H2 = 4
MAX_H4_PER_H3 = 3
SECTIONS = ("ก", "ข", "ค", "ง")
OUTLINE = "### โครงหัวข้อโดยย่อ"
# the target is countries only: each lane is one country and the language is the one of that country (owner 26 Nov 2026)
REQUIRED_A = ("รหัสบทความ", "title", "meta description", "category", "subcat", "level", "slug", "ประเทศเป้าหมาย")
OPTIONAL_A = ("tags",)
# Web categories (พี่หวาน, file หมวดหมู่บทความ-WCB-ส่งโรงงาน.md, 18 Nov 2026): category -> its subcats.
# The web import refuses a subcat of another category. Same table in the 05-08 box.py (a test compares them).
CATEGORIES = {
    "basics": ("what-is-forex", "trading-terms", "market-hours", "leverage-margin"),
    "gold": ("start-gold", "gold-drivers", "gold-vs-bullion", "commodities"),
    "market-analysis": ("candlestick-patterns", "indicators", "support-resistance", "smart-money", "economic-news"),
    "strategy-risk": ("price-action", "scalping-swing", "backtest", "risk-sizing", "psychology"),
    "broker-guide": ("regulation-safety", "account-types", "trading-costs", "deposit-withdrawal", "scam-check"),
    "trading-tools": ("metatrader", "tradingview", "vps", "ea", "copy-trade"),
    "stocks-crypto": ("us-stocks-indices", "crypto"),
    "prop-firm": ("prop-basics", "choose-prop-firm"),
    "tax-legal": ("trading-tax", "legality"),
}
REQUIRED_B = ("ผู้อ่าน", "คำถามหลักที่บทต้องตอบ", "คีย์เวิร์ดหลัก")
SHORT_LINE = re.compile(r"^( *)- (H[1-4]): *(.*?)\s*$")
DETAIL_LINE = re.compile(r"^(#{4,6}) (H[1-4]): *(.*?)\s*$")
DETAIL_MARKS = {"H1": "####", "H2": "####", "H3": "#####", "H4": "######"}
REQUEST_HEADING = re.compile(r"^(?:#{1,6} +|\*\*)(H[12])(?: เสนอ)?:(?:\*\*)? *(.+?)(?:\*\*)?\s*$", re.M)
STRAY_HEADING = re.compile(r"^\s*(?:#{1,6}\s*|\*\*)H[1-4]\b")
CODE = re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*")  # same rule as team 02 (revision_guard)
SLUG = re.compile(r"[a-z0-9\u0E00-\u0E7F]+(?:-[a-z0-9\u0E00-\u0E7F]+)*")
TEMPLATE_VALUE = re.compile(r"\[[^\[\]]*\]")
LANES = {  # lane name -> country, from the 05 register (columns ชื่อสาย and พื้นที่); a test compares the names with the 05 manual
    "ไทย": "ไทย", "เกาหลี": "เกาหลีใต้", "จีนตัวย่อ": "จีน",
    "ญี่ปุ่น": "ญี่ปุ่น", "ตุรกี": "Türkiye", "เบงกาลี": "บังกลาเทศ",
    "โปรตุเกสบราซิล": "บราซิล", "ฟิลิปิโน": "ฟิลิปปินส์", "มลายูมาเลเซีย": "มาเลเซีย",
    "รัสเซีย": "รัสเซีย", "สเปนโคลอมเบีย": "โคลอมเบีย", "สเปนเม็กซิโก": "เม็กซิโก",
    "ฮินดี": "อินเดีย", "อาหรับอียิปต์": "อียิปต์", "อูรดู": "ปากีสถาน",
    "อินโดนีเซีย": "อินโดนีเซีย", "สวาฮีลี": "เคนยา", "อาหรับซาอุดี": "ซาอุดีอาระเบีย",
    "อังกฤษไนจีเรีย": "ไนจีเรีย", "อาหรับยูเออี": "สหรัฐอาหรับเอมิเรตส์", "อังกฤษสหรัฐฯ": "สหรัฐอเมริกา",
    "อังกฤษแอฟริกาใต้": "แอฟริกาใต้", "สเปนริโอปลาตาอาร์เจนตินา": "อาร์เจนตินา", "อัมฮาริก": "เอธิโอเปีย",
}


# ----- copied from box.py: arrived · request headings · check_brief -----
def arrived(job):
    """Real files on the input ports. `_data-N.json` is a port that fired without a file."""
    folder = job / "in"
    if not folder.is_dir():
        return []
    return sorted(path for path in folder.rglob("*") if path.is_file() and not re.fullmatch(r"_data-\d+\.json", path.name))


def request_headings(paths):
    """H1/H2 titles the owner wrote in the request, in the forms 02-0 already reads."""
    found = []
    for path in paths:
        if path.suffix.lower() not in (".md", ".txt", ".json"):
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
        if path.suffix.lower() == ".json":
            try:
                found += json_headings(json.loads(text))
                continue
            except ValueError:
                pass  # not real JSON: read it as text
        found += [(level, title.strip()) for level, title in REQUEST_HEADING.findall(text)]
    unique = []
    for item in found:  # two request files may repeat the same outline; an untouched form placeholder is not a heading
        if item not in unique and not TEMPLATE_VALUE.fullmatch(item[1]):
            unique.append(item)
    # a Brief always starts with H1; structured JSON may list h2 before h1
    return [item for item in unique if item[0] == "H1"] + [item for item in unique if item[0] != "H1"]


def json_headings(value):
    """Headings inside a JSON request: Markdown in any string value, or keys h1 / h2 (text or list of texts)."""
    found = []
    if isinstance(value, str):
        found += [(level, title.strip()) for level, title in REQUEST_HEADING.findall(value.replace("\r\n", "\n"))]
    elif isinstance(value, list):
        for item in value:
            found += json_headings(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            level = str(key).strip().upper()
            if level in ("H1", "H2"):
                for title in item if isinstance(item, list) else [item]:
                    title = title.get("title") if isinstance(title, dict) else title
                    if isinstance(title, str) and title.strip():
                        found.append((level, title.strip()))
            else:
                found += json_headings(item)
    return found


def fields(block):
    """`- name: value` lines of a section, first one wins."""
    result = {}
    for line in block.split("\n"):
        match = re.match(r"^- ([^:]+?): *(.*?)\s*$", line)
        if match and match.group(1) not in result:
            result[match.group(1)] = match.group(2)
    return result


def empty(value):
    return value is None or not value.strip() or bool(TEMPLATE_VALUE.fullmatch(value.strip()))


def outline_problems(label, outline):
    problems = []
    if sum(1 for level, _ in outline if level == "H1") != 1:
        problems.append(f"{label} ต้องมี H1 หนึ่งข้อ")
    elif outline[0][0] != "H1":
        problems.append(f"{label} ต้องขึ้นต้นด้วย H1")
    if not any(level == "H2" for level, _ in outline):
        problems.append(f"{label} ต้องมี H2 อย่างน้อยหนึ่งข้อ")
    seen, parent, h3_count, h4_count = set(), None, 0, 0
    for level, title in outline:
        if empty(title):
            problems.append(f"{label} มี {level} ที่ยังไม่มีข้อความ")
        if title in seen:
            problems.append(f"{label} มีหัวข้อซ้ำ: {title}")
        seen.add(title)
        if level == "H1":
            parent = None
        elif level == "H2":
            parent, h3_count, h4_count = "H2", 0, 0
        elif level == "H3":
            if parent is None:
                problems.append(f"{label} H3 `{title}` ไม่มี H2 แม่")
            else:
                parent, h3_count, h4_count = "H3", h3_count + 1, 0
                if h3_count == MAX_H3_PER_H2 + 1:
                    problems.append(f"{label} มี H3 เกิน {MAX_H3_PER_H2} ข้อใต้ H2 เดียว (ที่ `{title}`)")
        elif parent != "H3":
            problems.append(f"{label} H4 `{title}` ไม่มี H3 แม่")
        else:
            h4_count += 1
            if h4_count == MAX_H4_PER_H3 + 1:
                problems.append(f"{label} มี H4 เกิน {MAX_H4_PER_H3} ข้อใต้ H3 เดียว (ที่ `{title}`)")
    return problems


def reordered(request, mine):
    """True when the request's own H1/H2 sit in the Brief in another order (added H2 are not counted)."""
    return [item for item in mine if item in request] != [item for item in request if item in mine]


def check_brief(text, request=()):
    """Return (problems, info). The Brief is good when problems is empty."""
    problems = []
    lines = text.replace("\r\n", "\n").split("\n")
    if not re.match(r"^# Brief: \S", lines[0]):
        problems.append("บรรทัดแรกต้องเป็น `# Brief: [ชื่อเรื่องสั้น]`")
    starts = {}
    for index, line in enumerate(lines):
        match = re.match(r"^## ([ก-ฮ])\. ", line)
        if match and match.group(1) in SECTIONS and match.group(1) not in starts:
            starts[match.group(1)] = index
    missing = [name for name in SECTIONS if name not in starts]
    if missing:
        return problems + [f"ขาดหัวข้อส่วน `## {name}.`" for name in missing], {}
    order = [starts[name] for name in SECTIONS]
    if order != sorted(order):
        return problems + ["ส่วน ก ข ค ง ต้องเรียงตามลำดับ"], {}
    part = {name: "\n".join(lines[starts[name]:(order[i + 1] if i + 1 < len(order) else len(lines))])
            for i, name in enumerate(SECTIONS)}

    a = fields(part["ก"].split(OUTLINE)[0])
    for name in REQUIRED_A:
        if empty(a.get(name)):
            problems.append(f"ส่วน ก ช่อง `{name}` ยังว่างหรือยังเป็นวงเล็บเหลี่ยมของแม่แบบ")
    for name in OPTIONAL_A:
        if name not in a:
            problems.append(f"ส่วน ก ขาดบรรทัด `- {name}:` (เว้นค่าว่างได้ แต่ต้องมีบรรทัด)")
    code = a.get("รหัสบทความ", "")
    if not empty(code) and not CODE.fullmatch(code):
        problems.append("รหัสบทความต้องขึ้นต้นด้วยตัวอังกฤษพิมพ์ใหญ่ ตามด้วยตัวพิมพ์ใหญ่หรือตัวเลข คั่นกลุ่มด้วยขีดกลางเดี่ยว ไม่ลงท้ายด้วยขีด")
    meta = a.get("meta description", "")
    if not empty(meta) and len(meta) > MAX_META:
        problems.append(f"meta description ยาว {len(meta)} ตัวอักษร เกิน {MAX_META}")
    if not empty(a.get("level")) and a["level"] not in LEVELS:
        problems.append("level ต้องเป็น beginner, intermediate หรือ pro")
    category, subcat = a.get("category", ""), a.get("subcat", "")
    if not empty(category) and category not in CATEGORIES:
        problems.append(f"category `{category}` ไม่อยู่ในรายการหมวดของเว็บ ใช้รหัสอังกฤษตามตารางหมวดในคู่มือ (ถ้าเรื่องไม่เข้าหมวดใดให้พักงาน)")
    elif not empty(category) and not empty(subcat) and subcat not in CATEGORIES[category]:
        home = [name for name, subs in CATEGORIES.items() if subcat in subs]
        problems.append(f"subcat `{subcat}` ไม่อยู่ใต้ category `{category}`"
                        + (f" (อยู่ใต้ `{home[0]}`)" if home else " และไม่อยู่ในรายการหมวดของเว็บ") + " เว็บจะตีกลับ")
    slug = a.get("slug", "")
    if not empty(slug) and not SLUG.fullmatch(slug):
        problems.append("slug ใช้ได้เฉพาะตัวอังกฤษเล็ก ตัวเลข หรือตัวไทย คั่นด้วยขีดกลางเดี่ยว ไม่มีช่องว่างหรือเครื่องหมายอื่น")
    elif slug in CATEGORIES:
        problems.append(f"slug `{slug}` ซ้ำกับรหัสหมวดหลัก เว็บไม่รับ ตั้ง slug ใหม่")
    target = a.get("ประเทศเป้าหมาย", "")
    if not empty(target):
        chosen = []
        countries = set(LANES.values())
        for item in (x.strip() for x in target.split(",")):
            if "·" in item:
                problems.append(f"ประเทศเป้าหมาย `{item}` ใส่แค่ชื่อประเทศ ไม่ต้องใส่ภาษา (ภาษาเป็นของประเทศนั้นเอง) หลายประเทศคั่นด้วยจุลภาค")
            elif item in LANES and item not in countries:
                problems.append(f"`{item}` เป็นชื่อสายภาษา ไม่ใช่ประเทศ ใช้ชื่อประเทศ `{LANES[item]}` ตามทะเบียน")
            elif item not in countries:
                problems.append(f"ประเทศ `{item}` ไม่อยู่ในทะเบียน 24 สาย ใช้ชื่อประเทศตามตารางในคู่มือให้ตรงทุกตัวอักษร (ถ้าโจทย์ต้องการประเทศนอกทะเบียนให้พักงาน)")
            elif item in chosen:
                problems.append(f"ประเทศ `{item}` ซ้ำ")
            else:
                chosen.append(item)

    b = fields(part["ข"])
    for name in REQUIRED_B:
        if empty(b.get(name)):
            problems.append(f"ส่วน ข ช่อง `{name}` ยังว่าง")

    short = []
    if OUTLINE not in part["ก"]:
        problems.append(f"ส่วน ก ขาด `{OUTLINE}`")
    else:
        for line in part["ก"].split(OUTLINE, 1)[1].split("\n"):
            match = SHORT_LINE.match(line)
            if match:
                short.append((match.group(2), match.group(3)))
    detail, body = [], {}
    for line in part["ค"].split("\n"):
        match = DETAIL_LINE.match(line)
        if match:
            level, title = match.group(2), match.group(3)
            if match.group(1) != DETAIL_MARKS[level]:
                problems.append(f"ส่วน ค `{level}: {title}` ต้องขึ้นต้นด้วย `{DETAIL_MARKS[level]}`")
            detail.append((level, title))
            body[len(detail) - 1] = []
        elif detail:
            body[len(detail) - 1].append(line)

    for line in part["ค"].split("\n"):
        if STRAY_HEADING.match(line) and not DETAIL_LINE.match(line):
            problems.append(f"ส่วน ค มีบรรทัดหัวข้อผิดรูป: `{line.strip()}` (ใช้ `#### H1:` `#### H2:` `##### H3:` `###### H4:` เท่านั้น)")
    outside = lines[1:starts["ก"]] + part["ก"].split("\n") + part["ข"].split("\n") + part["ง"].split("\n")
    for line in outside:
        if STRAY_HEADING.match(line):
            problems.append(f"มีบรรทัดหัวข้อนอกส่วน ค: `{line.strip()}` (หัวข้อแบบ `#### H2:` อยู่ได้ในส่วน ค เท่านั้น)")
    problems += outline_problems("โครงโดยย่อ (ส่วน ก)", short)
    problems += outline_problems("โครงแบบละเอียด (ส่วน ค)", detail)
    if short != detail:
        only_short = [f"{level}: {title}" for level, title in short if (level, title) not in detail]
        only_detail = [f"{level}: {title}" for level, title in detail if (level, title) not in short]
        if only_short or only_detail:
            problems.append("หัวข้อในส่วน ก กับส่วน ค ไม่ตรงกัน · มีแต่ในส่วน ก: " + (" | ".join(only_short) or "-")
                            + " · มีแต่ในส่วน ค: " + (" | ".join(only_detail) or "-"))
        else:
            problems.append("หัวข้อในส่วน ก กับส่วน ค ครบเท่ากันแต่เรียงลำดับไม่ตรงกัน")
    for index, (level, title) in enumerate(detail):
        if level in ("H1", "H2") and empty(fields("\n".join(body[index])).get("สาระที่ต้องมี")):
            problems.append(f"ส่วน ค `{level}: {title}` ขาด `- สาระที่ต้องมี:`")

    mode = fields(part["ง"]).get("โหมด", "")
    if mode not in MODES:
        problems.append("ส่วน ง ช่อง `โหมด` ต้องเป็น `" + "` หรือ `".join(MODES) + "`")
    elif mode == MODES[1]:
        request = list(request)
        mine = [item for item in detail if item[0] in ("H1", "H2")]
        if not request:
            problems.append("โหมดเติมจากโครงของพี่หวาน แต่โจทย์ที่เข้ามาไม่มีหัวข้อ H1/H2 ให้ใช้โหมด `คิดเองทั้งหมด`")
        else:
            # the request's H1/H2 must sit in the Brief word for word; 01 may add H2 and change the H2 order (owner, 18 Nov 2026)
            lost = [f"{level}: {title}" for level, title in request if (level, title) not in mine]
            added = [item for item in mine if item not in request]
            if lost:
                problems.append("โหมดเติมจากโครงของพี่หวาน ห้ามตัดหรือแก้ถ้อยคำ H1/H2 ของโจทย์ (เพิ่มหรือย้ายลำดับ H2 ได้) · หายไปหรือถูกแก้: "
                                + " | ".join(lost))
            if any(level == "H1" for level, _ in added) and any(level == "H1" for level, _ in request):
                problems.append("โหมดเติมจากโครงของพี่หวาน ใช้ H1 ของโจทย์ ห้ามตั้ง H1 ใหม่")
            if sum(1 for level, _ in added if level == "H2") > MAX_ADDED_H2:
                problems.append(f"โหมดเติมจากโครงของพี่หวาน เพิ่ม H2 ได้ไม่เกิน {MAX_ADDED_H2} ข้อ · ตอนนี้เพิ่ม "
                                + str(sum(1 for level, _ in added if level == "H2")) + " ข้อ ให้เลือกเฉพาะข้อที่สำคัญที่สุด"
                                + ("" if any(level == "H2" for level, _ in request) else " · โจทย์มีแต่ H1 ให้ใช้โหมด `คิดเองทั้งหมด`"))
            changes = fields(part["ง"]).get("สิ่งที่ 01 เพิ่มหรือเปลี่ยนจากโจทย์เดิม", "")
            unexplained = [title for level, title in added if level == "H2"
                           and not re.search(r"H2: " + re.escape(title) + r"(?=\s*(?:[—–\-;|·,(]|$))", changes)]  # the exact title, then its reason or the next item
            if reordered(request, mine) and empty(changes):
                problems.append("ย้ายลำดับ H2 ของโจทย์แล้ว ต้องเขียนในช่อง `สิ่งที่ 01 เพิ่มหรือเปลี่ยนจากโจทย์เดิม` ของส่วน ง ว่าย้ายข้อไหนเพราะอะไร")
            if unexplained:
                problems.append("H2 ที่ 01 เพิ่มต้องเขียนในช่อง `สิ่งที่ 01 เพิ่มหรือเปลี่ยนจากโจทย์เดิม` ของส่วน ง รูป"
                                " `H2: ชื่อหัวข้อ — เหตุผล ลิงก์` คั่นแต่ละข้อด้วย `;` · ยังไม่ได้เขียน: " + " | ".join(unexplained))
    elif any(level == "H2" for level, _ in request):
        problems.append("โจทย์มีโครง H1/H2 มาแล้ว ต้องใช้โหมด `เติมจากโครงของพี่หวาน` ถ้าโครงของโจทย์ใช้ไม่ได้ให้พักงาน")
    elif request and [item for item in detail if item[0] == "H1"] != list(request):
        problems.append("โจทย์ระบุ H1 มาแล้ว ต้องใช้ข้อความ H1 ของโจทย์ตรงทุกตัวอักษร: " + " | ".join(title for _, title in request))
    count = {level: sum(1 for item in detail if item[0] == level) for level in ("H1", "H2", "H3", "H4")}
    added_h2 = [title for level, title in detail if level == "H2" and mode == MODES[1] and ("H2", title) not in list(request)]
    moved = mode == MODES[1] and reordered(list(request), [item for item in detail if item[0] in ("H1", "H2")])
    return problems, {"article_code": code, "category": category, "subcat": subcat, "mode": mode, "headings": count, "added_h2": added_h2, "reordered": moved}


# --------------------------------------------------------------------------- article code register
# Owner, 20 Nov 2026: nothing recorded which number a code had reached, so every run started at 001 again
# and file names collided. The editable ANVIL Note "ทะเบียนรหัสบทความ" keeps one line per code prefix with
# the last number used (`MACD = 003`). This program reads it, gives the next number and writes the line
# back; the agent never counts. ANVIL sends the edited Note back when the job ends. Without the Note
# (a local run, or the Note is not on the box) codes are not numbered here and the result says so.

REGISTER_NOTE = "ทะเบียนรหัสบทความ"
# read loosely (the owner edits the Note by hand: `MACD=3`, `- macd : 003 (ล่าสุด)`), always written back as `MACD = 003`.
# The prefix is all upper or all lower case and only a comment may follow the number, so prose such as
# `Gold: 3 บทค้าง` or `Updated: 20 Nov 2026` is never taken as a register line (and never rewritten).
REGISTER_LINE = re.compile(r"^\s*(?:[-*]\s+)?`?([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-?|[a-z][a-z0-9]*(?:-[a-z0-9]+)*-?)`?"
                           r"[ \t]*[=:][ \t]*([0-9]{1,9})[ \t]*(?:[(#].*)?$")
# a line that starts like a register line (all-upper prefix, `=` or `:`, a digit) but is not read is named, never skipped silently
REGISTER_LIKE = re.compile(r"^\s*(?:[-*]\s+)?`?[A-Z][A-Z0-9-]*`?[ \t]*[=:][ \t]*[0-9]")
NUMBERED = re.compile(r"(.*?)([0-9]+)")
# what the owner typed after `รหัสบทความ` on the SAME line (markup, quotes and a table bar allowed around the colon)
REQUEST_CODE = re.compile(r"รหัสบทความ[ \t\"'*`|]*[:：=|][ \t\"'*`]*([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-?)(?![A-Za-z0-9/-])")
PLACEHOLDERS = {"TBD", "TBA", "NA", "N", "NONE", "AUTO", "X", "XX", "XXX"}


def register_file(job):
    """The editable Note REGISTER_NOTE of this job (a file inside _note/), or None."""
    ports = job / "ports.json"
    if not ports.is_file():
        return None
    data = json.loads(ports.read_text(encoding="utf-8-sig"))
    note = (data.get("notes") or {}).get(REGISTER_NOTE) if isinstance(data, dict) else None
    if not isinstance(note, dict) or not note.get("editable") or not isinstance(note.get("file"), str):
        return None
    path = (job.resolve() / note["file"].replace("\\", "/")).resolve()
    return path if (job.resolve() / "_note") in path.parents and path.is_file() else None


def register_lines(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").split("\n")


def register_read(path):
    """({prefix: last number used}, [lines that look like a register line but cannot be read])."""
    last, odd = {}, []
    for line in register_lines(path):
        found = REGISTER_LINE.match(line)
        if found:
            prefix = found.group(1).upper()
            last[prefix] = max(last.get(prefix, 0), int(found.group(2)))
        elif ("=" in line and re.search(r"[0-9]", line)) or REGISTER_LIKE.match(line):
            odd.append(line.strip()[:80])
    return last, odd


def odd_text(odd):
    return (" · อ่านบรรทัดนี้ของ Note ไม่ได้ (ใช้รูป `MACD = 003`): " + " | ".join(odd[:5])) if odd else ""


def register_write(path, prefix, number):
    """Set the line of `prefix` to `number` (its first line is replaced, later copies dropped, a new prefix goes last)."""
    out, done = [], False
    for line in register_lines(path):
        found = REGISTER_LINE.match(line)
        if found and found.group(1).upper() == prefix:
            if not done:
                out.append(f"{prefix} = {number:03d}")
                done = True
        else:
            out.append(line)
    if not done:
        while out and not out[-1].strip():
            out.pop()
        out += [f"{prefix} = {number:03d}", ""]
    path.write_bytes("\n".join(out).encode("utf-8"))


def split_code(code):
    """('MACD', 7) for MACD007; (code, None) when the code does not end with a number."""
    found = NUMBERED.fullmatch(code)
    return (found.group(1), int(found.group(2))) if found and found.group(1) else (code, None)


def is_full(code):
    """A whole article code: the form the Brief must have (prefix, then at least 3 digits)."""
    return bool(CODE.fullmatch(code) and re.search(r"[^0-9][0-9]{3,}$", code))


def request_codes(paths):
    """What the owner wrote after `รหัสบทความ` in the request, in file order."""
    found = []
    for path in paths:
        if path.suffix.lower() not in (".md", ".txt", ".json"):
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if path.suffix.lower() == ".json":
            try:
                text = json.dumps(json.loads(text), ensure_ascii=False)  # \uXXXX escapes become Thai text
            except ValueError:
                pass
        found += REQUEST_CODE.findall(text)
    return found


def request_choice(paths, last):
    """(full code to use or None, prefix to use or None, note for the result) from the request.
    A full code is used only when it is above the last number of its prefix: a code at or below it is taken
    already and is not used again (no duplicate names). A bare prefix is numbered from the Note. Anything
    else after `รหัสบทความ` (H1, MT5, RSI05, TBD, N/A) is ignored and named in the note."""
    notes = []
    for value in request_codes(paths):
        if is_full(value):
            prefix, number = split_code(value)
            if number > last.get(prefix, 0):
                return value, None, " · ".join(notes)
            notes.append(f"โจทย์มี `{value}` ซึ่งใช้ไปแล้ว (ถึง {last[prefix]:03d}) ไม่ได้ใช้ซ้ำ")
        elif value.upper() not in PLACEHOLDERS and split_code(value)[1] is None and CODE.fullmatch(value + "001"):
            return None, value, " · ".join(notes)
        else:
            notes.append(f"โจทย์มี `{value}` หลังรหัสบทความ แต่ไม่ใช่รูปรหัส ไม่ได้ใช้")
    return None, None, " · ".join(notes)


def cmd_code(job, argv):
    """`code PREFIX`: the next free article code of a prefix, from the register Note. Changes nothing."""
    if len(argv) != 1 or not CODE.fullmatch(argv[0] + "001") or split_code(argv[0])[1] is not None:
        raise ValueError("bad command: use `code PREFIX` with the code's letters only, for example `code MACD`; "
                         "a prefix must not end with a digit: end it with a hyphen instead, for example `code MT5-`")
    path = register_file(job)
    last, odd = register_read(path) if path is not None else ({}, [])
    full, bare, said = request_choice(arrived(job), last)
    said = (said + " · ") if said else ""
    if full:
        return {"status": "ok", "code": full, "source": said + "โจทย์ระบุรหัสมาแล้ว ใช้รหัสนี้" + odd_text(odd)}, 0
    prefix = bare or argv[0]
    said += f"โจทย์ระบุคำย่อ {bare} · " if bare else ""
    if path is None:
        return {"status": "ok", "code": prefix + "001",
                "source": said + f"ไม่มี Note {REGISTER_NOTE} ที่แก้ได้บนกล่องนี้ จึงไม่ได้นับเลขต่อ"}, 0
    return {"status": "ok", "code": f"{prefix}{last.get(prefix, 0) + 1:03d}", "source": said + f"Note {REGISTER_NOTE}" + odd_text(odd)}, 0


def register_check(job, code):
    """(problem or None, what to write to the Note or None, text for the result).
    Without an editable Note (a local run) nothing is numbered and the request is not checked here."""
    prefix, number = split_code(code)
    path = register_file(job)
    if path is None:
        return None, None, f"ไม่มี Note {REGISTER_NOTE} ที่แก้ได้ ไม่ได้จดเลข"
    last, odd = register_read(path)
    full, bare, said = request_choice(arrived(job), last)
    said = (" · " + said) if said else ""
    if full and code == full:  # the owner's own code, above the last number
        return None, (path, prefix, number), f"รหัสจากโจทย์ · จด {prefix} = {number:03d}" + said + odd_text(odd)
    if full:
        return f"โจทย์ระบุรหัสบทความ `{full}` ให้ใช้รหัสนี้ตรงตัว (ตอนนี้ Brief ใช้ `{code}`)", None, ""
    if bare and prefix != bare:
        return f"โจทย์ระบุคำย่อรหัสบทความ `{bare}` ให้สั่ง `code {bare}` แล้วใช้รหัสที่ตอบมา (ตอนนี้ Brief ใช้ `{code}`)", None, ""
    want = f"{prefix}{last.get(prefix, 0) + 1:03d}"
    if number is None:
        return f"รหัสบทความ `{code}` ต้องลงท้ายด้วยเลขสามหลัก สั่ง `code <คำย่อ>` เพื่อรับรหัสถัดไป", None, ""
    if code != want:
        return (f"รหัสบทความ `{code}` ไม่ใช่รหัสถัดไปของ `{prefix}` (ใช้ไปแล้วถึง {last.get(prefix, 0):03d}) "
                f"แก้บรรทัด `- รหัสบทความ:` เป็น `{want}` แล้วสั่งใหม่"), None, ""
    return None, (path, prefix, number), f"จด {prefix} = {number:03d}" + said + odd_text(odd)


# ----- end of the copy from box.py -----
# =========================================================================== โหมดซิ่ง (AI คิดอย่างเดียว)
# Owner คุณBig 1 Dec 2026 ("เริ่มเลย"): station 01 in ANVIL's form mode, after the boss's เฝ้า 4 group 3.
# The AI reads the request (and searches the web when the box's internet switch is on), then answers ONE form
# (01_brief.schema.json). This file runs twice:
#   before  lists what arrived, the request's own H1/H2, the suggested mode and the code register, for the prompt
#   after   numbers the article code from the Note "ทะเบียนรหัสบทความ" (as `code` + `send` did), builds the Brief
#           from the answer in the form of AGENTS.md, checks it with check_brief (the same check `send` made),
#           writes the next number back to the Note, and hands the Brief to port Brief · or a hold note to พักงาน
# Everything above this line is copied unchanged from the box's box.py (the Agent + Python version), so the
# Brief checks and the register rules are the same in both versions.

import datetime

FORM_JOB = "_form_job.json"
FORM_ANSWER = "_form_answer.json"
TRIES = 3  # the box's tries: from this one on, a Brief that still fails the form goes to พักงาน with the list
HOLD_PORT = "พักงาน"
TEXT_TYPES = (".md", ".txt", ".json")  # the request files request_headings reads and the AI is shown (CC 1 Dec 2026)
TAX_SCOPE = "หมวดภาษีและกฎหมาย: ระวังถ้อยคำเป็นพิเศษ ไม่ฟันธงแทนผู้เชี่ยวชาญ บอกกฎ หน่วยงาน และวันที่ของข้อมูลทุกครั้ง"


def one_line(value):
    """A form field is one line of the Brief: newlines and runs of spaces become one space."""
    return " ".join(str(value or "").split())


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def bangkok_now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7)))


def render_brief(rec, code):
    """The Brief file from the answer, in the form of AGENTS.md (the form check_brief reads)."""
    heads = [(h["level"], one_line(h["title"]), one_line(h.get("must_have")), one_line(h.get("image")))
             for h in rec["headings"]]
    scope = one_line(rec["reader"]["scope"])
    if rec["category"] == "tax-legal" and TAX_SCOPE not in scope:
        scope = (scope + " · " if scope else "") + TAX_SCOPE
    r = rec["reader"]
    lines = [f"# Brief: {one_line(rec['short_name'])}", "", "## ก. ข้อมูลบท (ใช้ทำส่วนหัวของเว็บ)",
             f"- รหัสบทความ: {code}", f"- title: {one_line(rec['title'])}",
             f"- meta description: {one_line(rec['meta_description'])}", f"- category: {rec['category']}",
             f"- subcat: {rec['subcat']}", f"- level: {rec['level']}", f"- tags: {one_line(rec['tags'])}",
             f"- slug: {one_line(rec['slug'])}", f"- ประเทศเป้าหมาย: {', '.join(rec['countries'])}", "",
             OUTLINE]
    indent = {"H1": "", "H2": "", "H3": "  ", "H4": "    "}
    lines += [f"{indent[level]}- {level}: {title}" for level, title, _, _ in heads]
    lines += ["", "## ข. ผู้อ่านและเป้าหมาย", f"- ผู้อ่าน: {one_line(r['reader'])}",
              f"- คำถามหลักที่บทต้องตอบ: {one_line(r['main_question'])}", f"- คีย์เวิร์ดหลัก: {one_line(r['keyword_main'])}",
              f"- คีย์เวิร์ดรอง: {one_line(r['keyword_sub'])}", f"- ความต้องการของคนค้นหา: {one_line(r['search_intent'])}",
              f"- ขอบเขตและข้อห้าม: {scope}", f"- แหล่งตั้งต้น: {one_line(r['sources'])}", "",
              "## ค. โครงบทความแบบละเอียด", ""]
    for level, title, must, image in heads:
        if level in ("H1", "H2") and lines[-1] != "":
            lines.append("")  # a blank line before every H1/H2, as in the form
        lines.append(f"{DETAIL_MARKS[level]} {level}: {title}")
        if level in ("H1", "H2"):
            lines += [f"- สาระที่ต้องมี: {must}", f"- แนวภาพ: {image}", ""]
    while lines[-1] == "":
        lines.pop()
    lines += ["", "## ง. ที่มาของ Brief", f"- โหมด: {rec['mode']}",
              f"- สิ่งที่ 01 เพิ่มหรือเปลี่ยนจากโจทย์เดิม: {one_line(rec['changes'])}",
              f"- เหตุผลของ H3/H4 แต่ละข้อ: {one_line(rec['h3h4_reasons'])}", ""]
    return "\n".join(lines)


def hold_result(job, reason, sent=()):
    """The hold note (port พักงาน), the same note `box.py hold` wrote."""
    reason = one_line(reason)[:2000]
    now = bangkok_now()
    files = []
    for path in arrived(job):
        data = path.read_bytes()
        files.append(f"- `{path.relative_to(job).as_posix()}` · {len(data):,} bytes · sha256 {hashlib.sha256(data).hexdigest()[:16]}")
    text = "\n".join(["# พักงาน", "", "- กล่อง: 01-ตัวคิดงาน (โหมดซิ่ง)", f"- เวลา: {now.strftime('%Y-%m-%d %H:%M:%S')}",
                      f"- เหตุผล: {reason}", "", "## ของที่เข้ามา", "", *(files or ["- ไม่มีไฟล์"]), "",
                      "## ส่งออกไปแล้วในรอบนี้", "", *([f"- `{s}`" for s in sent] or ["- ไม่มี"]), ""])
    return {"port": HOLD_PORT, "files": [{"name": f"พักงาน_01-ตัวคิดงาน_{now.strftime('%Y%m%d-%H%M%S')}.md", "text": text}],
            "note": reason[:300]}


def before(job):
    """What the AI reads after AGENTS.md: the request files (attached whole) and what the program read from them."""
    paths = arrived(job)
    if not paths:
        return {"attach": [], "prompt": "ข้อมูลจากโปรแกรม: ยังไม่มีไฟล์โจทย์เข้ามา · ให้ตอบพอร์ต พักงาน และเขียน hold_reason ว่ายังไม่มีโจทย์"}
    unread = [p.relative_to(job).as_posix() for p in paths if p.suffix.lower() not in TEXT_TYPES]
    if len(unread) == len(paths):
        return {"attach": [], "prompt": "ข้อมูลจากโปรแกรม: ไฟล์โจทย์ที่เข้ามาอ่านเป็นข้อความไม่ได้ (" + ", ".join(unread[:10])
                + ") · ให้ตอบพอร์ต พักงาน และเขียน hold_reason ว่าโจทย์ต้องเป็นไฟล์ .md .txt หรือ .json"}
    heads = request_headings(paths)
    path = register_file(job)
    last, odd = register_read(path) if path is not None else ({}, [])
    full, bare, said = request_choice(paths, last)
    if full:
        code_line = f"โจทย์ระบุรหัสบทความ `{full}` มาแล้ว โปรแกรมใช้รหัสนี้ (ช่อง code_prefix ใส่ `{split_code(full)[0]}`)"
    elif bare:
        code_line = f"โจทย์ระบุคำย่อ `{bare}` มาแล้ว โปรแกรมใช้คำย่อนี้นับเลขต่อ (ช่อง code_prefix ใส่ `{bare}`)"
    elif path is None:
        code_line = f"กล่องนี้ไม่มี Note {REGISTER_NOTE} ที่แก้ได้ โปรแกรมจะใช้เลข 001 ต่อท้ายคำย่อในช่อง code_prefix"
    else:
        code_line = ("โปรแกรมนับเลขต่อจากคำย่อในช่อง code_prefix · คำย่อที่มีในทะเบียนแล้ว (ใช้คำเดิมถ้าเรื่องเข้ากัน): "
                     + (", ".join(f"{p} (ถึง {n:03d})" for p, n in sorted(last.items())) or "ยังไม่มี"))
    info = {
        "วันที่และเวลาปัจจุบัน (Asia/Bangkok)": bangkok_now().isoformat(timespec="minutes"),
        "ไฟล์โจทย์ที่เข้ามา (เนื้อไฟล์แนบท้ายคำสั่ง)": [p.relative_to(job).as_posix() for p in paths],
        "หัวข้อ H1/H2 ที่โปรแกรมอ่านได้จากโจทย์ (request_headings · คัดตรงทุกตัวอักษร)": [f"{l}: {t}" for l, t in heads] or "ไม่มี",
        "โหมดที่แนะนำ": MODES[1] if any(l == "H2" for l, _ in heads) else MODES[0],
        "รหัสบทความ": code_line + (" · " + said if said else "") + odd_text(odd),
    }
    if unread:
        info["ไฟล์ที่แนบให้อ่านไม่ได้ (มองไม่เห็นเนื้อไฟล์ ถ้าโจทย์ส่วนสำคัญอยู่ในไฟล์เหล่านี้ให้พักงาน)"] = unread
    prompt = "ข้อมูลจากโปรแกรม (อ่านก่อนตอบ):\n" + json.dumps(info, ensure_ascii=False, indent=1)
    return {"attach": [p.relative_to(job).as_posix() for p in paths if p.suffix.lower() in TEXT_TYPES],
            "prompt": prompt}


def after(job):
    """Check the answer, build and check the Brief, number the code, hand it on (or hold)."""
    job_info = read_json(job / FORM_JOB)
    attempt = int(job_info.get("attempt") or 1)
    answer = read_json(job / FORM_ANSWER)
    rec = answer["record"]
    paths = arrived(job)
    if answer["port"] == HOLD_PORT or not paths:
        reason = one_line(rec.get("hold_reason")) or ("ยังไม่มีโจทย์เข้ามา" if not paths else "")
        if not reason:
            return {"error": "ส่งพักงานต้องบอกเหตุผลในช่อง hold_reason", "retry": True}
        return hold_result(job, reason)
    if not any(p.suffix.lower() in TEXT_TYPES for p in paths):  # the AI saw no request text: never a Brief from a file name
        return hold_result(job, "ไฟล์โจทย์ที่เข้ามาอ่านเป็นข้อความไม่ได้ โจทย์ต้องเป็นไฟล์ .md .txt หรือ .json")
    request = request_headings(paths)
    path = register_file(job)
    last, _ = register_read(path) if path is not None else ({}, [])
    full, bare, _ = request_choice(paths, last)
    problems = []
    if full:
        code = full
    else:
        prefix = bare or one_line(rec.get("code_prefix")).upper()
        if not CODE.fullmatch(prefix + "001") or split_code(prefix)[1] is not None:
            problems.append(f"code_prefix `{prefix}` ใช้ไม่ได้: ใส่ตัวอังกฤษพิมพ์ใหญ่ของเรื่อง เช่น MACD · ห้ามลงท้ายด้วยตัวเลข "
                            "ถ้าจำเป็นให้ลงท้ายด้วยขีด เช่น MT5-")
            prefix = "X"
        code = f"{prefix}{last.get(prefix, 0) + 1:03d}"
    text = render_brief(rec, code)
    found, info = check_brief(text, request)
    problems += found
    record, noted = None, ""
    if not problems:
        problem, record, noted = register_check(job, code)
        problems += [problem] if problem else []
    if problems:
        said = "Brief ที่โปรแกรมประกอบจากคำตอบยังไม่ผ่านฟอร์ม: " + " · ".join(problems)
        if attempt < TRIES:
            return {"error": said + " · แก้ช่องที่เกี่ยวข้องแล้วตอบใหม่ทั้งฟอร์ม", "retry": True}
        return hold_result(job, f"ตอบครบ {TRIES} ครั้งแล้ว {said}")
    if record:
        try:  # the Brief goes out in this job: a Note that cannot be written must not turn it into an error
            register_write(*record)
        except (OSError, ValueError) as error:
            noted = f"จดเลขลง Note ไม่สำเร็จ ({error}) · เลขล่าสุดของ {record[1]} ควรเป็น {record[2]:03d} แก้ Note เอง"
    note = (f"{code} · {info['mode']} · H2 {info['headings']['H2']} H3 {info['headings']['H3']} H4 {info['headings']['H4']}"
            f" · เพิ่ม H2 {len(info['added_h2'])} · ย้ายลำดับ {'ใช่' if info['reordered'] else 'ไม่'}"
            f" · {info['category']}/{info['subcat']} · {noted}")
    return {"port": BRIEF_PORT, "files": [{"name": f"{code}_Brief.md", "text": text}], "note": note}


def main():
    phase, folder = sys.argv[1:3]
    job = Path(folder).resolve()
    out = job / ("_form_before.json" if phase == "before" else "_form_result.json")
    try:
        result = before(job) if phase == "before" else after(job)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
        result = {"error": f"{type(error).__name__}: {error}", "retry": phase == "after"}
    out.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
