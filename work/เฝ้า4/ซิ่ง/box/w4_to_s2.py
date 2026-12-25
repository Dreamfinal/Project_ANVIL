"""3.1 แปลงแพ็กเป็นแฟ้มสูตร2 (กล่อง Python ไม่มี AI) · เฝ้า 4 ทางเทียบ: นักเขียนสูตร2 (คุณTop 29 พ.ย. 2569:
"ให้มี บก วางโครงให้ก่อน แล้วค่อยต่อนักเรียนสุตร 2 + เกลา")

รับ: โฟลเดอร์ที่ 1.1 บก.วางโครงส่ง (แผนข่าว + แพ็กหลักฐานของเฝ้า 3 ทุกไฟล์)
ส่ง: <รหัส>.json แฟ้มข่าวแบบที่นักเขียนสูตร2 อ่าน (intern_desk_w4.py):
- history[0] = บัตรข้อเท็จจริงขั้น "5.5" สถานะ PASS: ข้อ "ผ่าน" และ "ใช้โดยมีเงื่อนไข" ของผลคัดหลักฐาน 2.2 เฝ้า 3 เป็น
  allowed (C1, C2 …) ถ้อยคำที่ใช้ได้ = phrase, เงื่อนไข = condition, ลิงก์ในหลักฐาน = เอกสาร (D…)
  บัตรรอบนี้เป็นถ้อยคำไทยของ 2.2 ไม่ใช่คำของแหล่งเอง (ไม่มี quote) นักเขียนจึงเห็น "ความหมายที่ตรวจแล้ว"
- ข้อ "ยังไม่ยืนยัน" และ "ข้อที่ตัด" → news_assignment.wide.gaps (ข้อที่ค้นแล้วยังไม่มีคำตอบ)
- sources: D1 ข่าวต้นทาง · D2 ผลเจาะ · D3 ผลตรวจตัวเลข · D4… ลิงก์ในหลักฐาน · full_text: ข้อความเต็มของ D1–D3
- plan = แผนข่าวของ 1.1 · w4 = รหัส หมวด วันที่ tags (กรรมการใช้ทำหัวไฟล์ เพราะสูตร2 ส่งต่อแค่แฟ้มนี้)
พักงาน (out/พักงาน/<รหัส>.md) เมื่อไม่มีแผนข่าว ผลคัดหลักฐาน หรือไม่มีข้อที่ใช้เขียนได้เลย
"""
import json
import re
import sys
from pathlib import Path

IN, OUT, HOLD = "แผนข่าว", "แฟ้ม", "พักงาน"
URL = re.compile(r"https?://[^\s)\]>\"'，、]+")
MONTHS = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน",
          "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]
ENGLISH = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]
THAI = re.compile(r"[฀-๿]")


# Long links that spell Thai in %E0%B8%… come bent out of an AI's copy (29 Nov: 12860013's ผลคัดหลักฐาน had two, so
# the สูตร2 writer could cite them). Same test and match as fix_links in w4_desk.py (the boxes' rules, a copy here
# because this box runs this one file): a bent link becomes the evidence link it was copied from, or no link at all.
def bent(u: str) -> bool:
    return bool(re.search(r"%(?![0-9A-Fa-f]{2})", u) or (THAI.search(u) and re.search(r"%E0%B[89]", u, re.I)))


def mend(u: str, good: set[str]) -> str | None:
    """the link as the evidence spells it · None = bent and no clear match (better no link than a dead one)"""
    if u in good:
        return u
    longer = [g for g in good if g.startswith(u) and len(g) > len(u)]
    if len(longer) == 1 and not bent(u) and u.split("://", 1)[-1].strip("/").count("/"):
        return longer[0]
    if not bent(u):
        return u
    import difflib
    head = u.split("?", 1)[0]
    near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in good
                   if g.split("?", 1)[0] == head), reverse=True)
    if near and near[0][0] >= 0.8 and (len(near) == 1 or near[0][0] - near[1][0] >= 0.05):
        return near[0][1]
    return None


def clean(text: str, good: set[str]) -> str:
    """bent links in any text of the file (29 Nov: 12860013's full text D3, the number check of เฝ้า 3, still spelled
    one after the sources were mended): the evidence link it was copied from, else the link's words alone
    ([words](bent) → words; a bare bent link goes). Links that are not bent stay as the evidence wrote them."""
    def fix(u: str) -> str | None:
        return u if not bent(u) else mend(u, good)
    def md(m):
        u = fix(m.group(2))
        return f"[{m.group(1)}]({u})" if u else m.group(1)
    text = re.sub(r"\[([^\]\n]*)\]\((https?://[^)\s]+)\)", md, text)
    return URL.sub(lambda m: fix(m.group(0)) or "", text)


def cleaned(x, good: set[str]):
    if isinstance(x, str):
        return clean(x, good)
    if isinstance(x, list):
        return [cleaned(v, good) for v in x]
    if isinstance(x, dict):
        return {k: cleaned(v, good) for k, v in x.items()}
    return x


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig")


def field(text: str, key: str) -> str:
    m = re.search(rf"^- {re.escape(key)}:\s*(.*)$", text, re.M)
    return m.group(1).strip() if m else ""


def section(text: str, title: str) -> str:
    m = re.search(rf"^## {re.escape(title)}\s*\n+(.+?)(?=\n## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def iso(text: str) -> str:
    m = re.search(r"(\d{1,2})\s*(" + "|".join(MONTHS) + r")\s*(\d{4})(?:\s*เวลา\s*(\d{1,2}):(\d{2}))?", text or "")
    if m:
        y, mo, d, hh, mm = int(m.group(3)), MONTHS.index(m.group(2)) + 1, int(m.group(1)), m.group(4), m.group(5)
    else:  # an English page's own date: "Saturday November 28, 2026 10:25" (3 of 10 work sheets on 29 Nov)
        m = re.search(r"\b(" + "|".join(ENGLISH) + r")\s+(\d{1,2}),?\s+(\d{4})(?:,?\s+(\d{1,2}):(\d{2}))?", text or "", re.I)
        if not m:
            return ""
        y, mo, d, hh, mm = int(m.group(3)), ENGLISH.index(m.group(1).lower()) + 1, int(m.group(2)), m.group(4), m.group(5)
    y -= 543 if y > 2400 else 0
    return f"{y:04d}-{mo:02d}-{d:02d}" + (f"T{int(hh):02d}:{mm}:00+07:00" if hh else "")


def items(text: str, status: str) -> list[dict]:
    """the numbered claims under ### <status> of ผลคัดหลักฐาน: {title, ถ้อยคำที่ใช้ได้, หลักฐาน, เงื่อนไขหรือข้อจำกัด …}"""
    m = re.search(rf"^### {re.escape(status)}\s*\n(.+?)(?=\n### |\n## |\Z)", text, re.M | re.S)
    if not m:
        return []
    out = []
    for block in re.split(r"\n(?=\d+\. \*\*)", "\n" + m.group(1).strip()):
        block = block.strip()
        t = re.match(r"\d+\. \*\*(.+?)\*\*", block)
        if not t:
            continue
        x = {"title": t.group(1).strip()}
        for k, v in re.findall(r"^\s+- ([^:\n]+):\s*(.+?)(?=\n\s+- [^:\n]+:|\Z)", block, re.M | re.S):
            x[k.strip()] = " ".join(v.split())
        out.append(x)
    return out


def cut_items(text: str) -> list[tuple[str, str]]:
    body = section(text, "ข้อที่ตัดและเหตุผล")
    return [(a.strip(), b.strip()) for a, b in re.findall(r"^- (.+?) — (.+)$", body, re.M)]


def run(job: Path) -> dict:
    ports = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
    src, outs = job / ports["inputs"][IN], ports["outputs"]
    files = [p for p in src.rglob("*") if p.is_file()]
    pick = lambda pat: next(iter(sorted((p for p in files if re.fullmatch(pat, p.name)),
                                        key=lambda p: ("ข้อเสนอเดิม" in p.parts, len(p.parts)))), None)
    plan = pick(r"แผนข่าว-(.+)\.md")
    code = re.fullmatch(r"แผนข่าว-(.+)\.md", plan.name).group(1) if plan else None
    pick_file = pick(rf"ผลคัดหลักฐาน-{re.escape(code)}\.md") if code else None
    problems = [*([] if plan else ["ไม่มีแผนข่าวจาก บก.วางโครง"]), *([] if pick_file or not code else ["ไม่มีผลคัดหลักฐาน"])]
    if not problems:
        pick_text = read(pick_file)
        usable = [(s, x) for s in ("ผ่าน", "ใช้โดยมีเงื่อนไข") for x in items(pick_text, s)]
        if not usable:
            problems.append("ผลคัดหลักฐานไม่มีข้อที่ผ่านหรือใช้โดยมีเงื่อนไขเลย")
    if problems:
        hold = job / outs[HOLD]
        hold.mkdir(parents=True, exist_ok=True)
        (hold / f"{code or 'ไม่มีรหัส'}.md").write_text("# พักงาน: แปลงเป็นแฟ้มสูตร2 ไม่ได้\n\n" + "\n".join(f"- {x}" for x in problems) + "\n",
                                                       encoding="utf-8")
        print(json.dumps({"พักงาน": problems}, ensure_ascii=False))
        return {"hold": problems}
    sheet = pick(rf"ใบงาน-{re.escape(code)}\.md")
    raw = pick(rf"ryt9-{re.escape(code)}\.md")
    dig, nums = pick(rf"ผลเจาะ-{re.escape(code)}\.md"), pick(rf"ผลตรวจตัวเลข-{re.escape(code)}\.md")
    sheet_text = read(sheet) if sheet else pick_text
    when = field(sheet_text, "วันที่ข่าว")
    main_src = field(sheet_text, "แหล่งหลัก")
    sources, full = {}, {}
    def add(title, issuer=None, url=None, text=None, when=None):
        sid = f"D{len(sources) + 1}"
        sources[sid] = {k: v for k, v in (("title", title), ("issuer", issuer), ("url", url), ("published_at", when)) if v}
        if text is not None:
            full[sid] = {"ชื่อ": title, "สถานะ": "ข้อความเต็ม", "ข้อความ": text}
        return sid
    m = URL.search(main_src)
    add("ข่าวต้นทาง " + (main_src.split(",")[0].strip() or "RYT9"), main_src.split(",")[0].strip() or None,
        m.group(0) if m else None, read(raw) if raw else None, iso(when) or None)
    add("ผลเจาะของเฝ้า 3 (นักเจาะค้นจากเอกสารต้นทาง)", "เฝ้า 3 นักเจาะ", None, read(dig) if dig else None)
    add("ผลตรวจตัวเลขของเฝ้า 3", "เฝ้า 3 นักตรวจตัวเลข", None, read(nums) if nums else None)
    good = {u.rstrip(".,;:") for p in files if p.suffix in (".md", ".txt", ".json")
            for u in URL.findall(read(p)) if not bent(u.rstrip(".,;:"))}
    by_url = {}
    def doc_ids(evidence: str) -> list[str]:
        """one document per link · its name = the words just before the link (after the link before it)"""
        ids, end = [], 0
        for m in URL.finditer(evidence or ""):
            u = m.group(0).rstrip(".,;")
            words = re.sub(r"^(?:และ|และที่|;|,|:|\s)+|(?:;|,|:|และ|\s)+$", "", evidence[end:m.start()]).strip()
            words = re.split(r";\s*", words)[-1].strip(" :,")
            end = m.end()
            u = mend(u, good)
            if u is None:
                continue
            if u not in by_url:
                host = re.sub(r"^https?://(?:www\.)?", "", u).split("/")[0]
                name = words if words and "%" not in words else f"เอกสารจาก {host}"
                by_url[u] = add(name[-140:], host, u)
            ids.append(by_url[u])
        return list(dict.fromkeys(ids))
    cards = []
    for n, (status, x) in enumerate(usable, 1):
        refs = doc_ids(x.get("หลักฐาน", "")) or ["D2"]
        cards.append({"id": f"C{n}", "owner": (re.split(r"https?://", x.get("หลักฐาน", ""))[0].strip(" :;,") or None),
                      "kind": status, "source_id": refs[0], "refs": refs, "quote": "",
                      "phrase": x.get("ถ้อยคำที่ใช้ได้") or x["title"], "applies_to": x["title"],
                      "condition": x.get("เงื่อนไขหรือข้อจำกัด") or ""})
    gaps = [{"question": x["title"], "limit": " · ".join(v for v in (x.get("ถ้อยคำที่ใช้ได้"), x.get("เงื่อนไขหรือข้อจำกัด")) if v)}
            for x in items(pick_text, "ยังไม่ยืนยัน")]
    gaps += [{"question": a, "limit": "ตัดออกที่ 2.2 คัดหลักฐาน: " + b} for a, b in cut_items(pick_text)]
    run_id = f"w4-{code}"
    dossier = {
        "event_key": code, "active_case": "A",
        "run": {"id": run_id, "as_of": iso(when) or "", "timezone": "Asia/Bangkok"},
        "sources": sources, "full_text": full,
        "news_assignment": {"reader_question": field(pick_text, "คำถามผู้อ่าน") or section(sheet_text, "คำถามหลัก"),
                            "investor": field(pick_text, "ผู้อ่านหลัก") or section(sheet_text, "ผู้อ่านหลัก"),
                            "wide": {"gaps": gaps, "answered": []}},
        "plan": read(plan),
        "w4": {"code": code, "category": field(sheet_text, "category"), "subcat": field(sheet_text, "subcat"),
               "date": (iso(when) or "")[:10], "tags": [t.strip() for t in field(sheet_text, "tags").split(",") if t.strip()],
               "date_text": when},
        "history": [{"run_id": run_id, "step": "5.5", "revision": 1, "status": "PASS", "next": "6.1",
                     "rows": [{"case": "A", "allowed": cards, "writing_scope": {"claim_ids": []}, "omit": [],
                               "headline_condition": None}], "issues": []}],
    }
    dossier = cleaned(dossier, good)
    dest = job / outs[OUT]
    dest.mkdir(parents=True, exist_ok=True)
    (dest / f"{code}.json").write_text(json.dumps(dossier, ensure_ascii=False, indent=1), encoding="utf-8")
    result = {"แฟ้ม": f"{code}.json", "บัตร": len(cards), "เอกสาร": len(sources), "ข้อที่ยังไม่มีคำตอบ": len(gaps),
              "ต้นฉบับเต็ม": {k: len(v["ข้อความ"]) for k, v in full.items()}}
    print(json.dumps(result, ensure_ascii=False))
    return result


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        run(Path.cwd())
        return 0
    except Exception as error:  # noqa: BLE001
        print(f"ผิดพลาด: {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
