"""กล่อง "ตัวกรอง · แตกข่าว" (เฝ้า 4 เขียน · ก่อนกรุ๊ป 0 วางโครงข่าว) · สคริปต์ ไม่ใช้ AI

คุณBig 14 ธ.ค. 2569: ผลเจาะ v2 หนึ่งชุดมีหลายมุมตามกิ่ง (B1 B2 B3 ใน _กิ่งที่เลือก) ให้แตกเป็นข่าวแยก
ข่าวละเรื่อง ขึ้นเว็บแยกกัน ไม่ใช่เขียนทุกมุมในข่าวเดียว · ทาง รับ · ผลเจาะ v2 → กล่องนี้ → บก วางโครง

กติกาที่เจ้าของงานเลือก (14 ธ.ค.)
- หน่วยที่แตก = กิ่งที่เฝ้า 3 ค้นแล้ว · ลำต้นเป็นข่าวหนึ่งเสมอ ใช้รหัสเดิม · กิ่งที่ผ่านได้รหัส <รหัส>-B2
- (แก้ 15 ธ.ค. คุณBig เลือก ข) แตกทุกกิ่งที่มีข้อมูลใช้ได้อย่างน้อย 1 ข้อ (ตรวจแล้ว หรือ ใช้โดยมีเงื่อนไข · ข้อที่ตัดเพราะผิดไม่นับ)
  นับทั้งข้อที่กิ่งค้นเอง (B… จาก _ข้อเท็จจริงกิ่ง · P… จาก _ราคา) และข้อในลำต้นที่กิ่งบอกว่าใช้ (ช่อง ใช้ข้อมูล ของกิ่งทาง
  "ใช้ข้อมูลที่มี" ใน _กิ่งที่เลือก / ตอบจากลำต้น ใน _รวมผลกิ่ง) · รหัส T ตรงกับข้อใน _ข้อเท็จจริงลำต้น · รหัส N คือย่อหน้าของ
  ข่าวต้นทาง (N1 หัวข่าว · N2… ย่อหน้า สูตรเดียวกับเฝ้า 3) จับคู่เป็นข้อ R ที่คำยกอยู่ในย่อหน้านั้น · รหัสอื่น (J C) ไม่นับ
  สถานะอ่านจาก _หลักฐาน-<รหัส>.json · กิ่งเปล่า (สำรอง ค้นไม่พบ ราคายังไม่ถึงวัน) ไม่แยก
- กิ่งที่ไม่แยก ข้อมูลรวมอยู่ในข่าวลำต้น (ไม่ทิ้ง) · ไม่มีกิ่งไหนแยก = ส่งชุดเดิมทุกไบต์เป็นข่าวเดียว
- (แก้ 15 ธ.ค. คุณBig: "ให้แค่ข้อมูลหลัก กับข้อมูลของกิ่งนั้น") ข่าวกิ่งได้แค่แก่นข่าวหลัก (ช่อง แก่น ของ _แก่นข่าว ไว้เล่าที่มา)
  กับข้อเท็จจริงของกิ่งนั้น · ไม่ได้ข้อเท็จจริงอื่นของลำต้น และไม่ได้ข่าวต้นทางทั้งฉบับ
- ข้อลำต้นที่กิ่งใช้ ยังอยู่ในข่าวลำต้นด้วย (ใช้ร่วมกันได้) · ย้ายออกจากลำต้นเฉพาะข้อที่กิ่งค้นเอง
- ตัดสินจากข้อมูลพอเขียนอย่างเดียว ไม่กรองว่าคนอ่านไทยใช้ได้ไหม

ข่าวกิ่ง: ข้อมูลดิบ/เรื่อง-<รหัสใหม่>.md เป็นข่าวหลักของงาน (บก วางโครงตั้งแกนจาก ข้อมูลดิบ/ อยู่แล้ว)
· เขียน ใบงาน ผลคัดหลักฐาน ผลเจาะ ชื่อรหัสใหม่
ให้กติกา บก วางโครง (w4_desk.py) อ่านได้โดยไม่ต้องแก้ · ข่าวลำต้น: ชุดเดิมที่ตัดของกิ่งที่แยกออกไป
ผิดพลาด (หารหัสไม่ได้ หลายข่าวในงานเดียว) = exit 2 ไม่เดา · ข้อเท็จจริงหายระหว่างแตก (ตรวจทีละข่าว) = ส่งชุดเดิมเป็นข่าวเดียว
"""
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path

OUT_PORT = "ข่าว"
MIN_FACTS = 1
DATA = re.compile(r"_data(-\d+b?)?\.json")
CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
NAMED = re.compile(r"(?:ใบงาน|ผลคัดหลักฐาน|ผลเจาะ)-([A-Za-z0-9][A-Za-z0-9._-]*)\.md")
SPLIT = re.compile(r".+-B\d+")                      # a story this box made already: never split twice
FACT = re.compile(r"(B\d+)-\d+")
OK = {"ผ่าน", "จากกิ่ง", "ข่าวต้นทางรายงาน"}
COND = {"ใช้โดยมีเงื่อนไข"}
OLD = "ข้อเสนอเดิม/"
SHEETS = ("ใบคะแนนข่าว-", "ใบด่านขนาด-", "ใบหัวหน้า-")      # เฝ้า 1/2 cards: not news
DROP = ("ผลตรวจตัวเลข-", "รวมผลกิ่ง-", "ผลกิ่ง-", "กิ่งทั้งหมด-", "ตัดแต่งกิ่ง-")  # branch workings, all branches mixed


def read_json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, TypeError):
        return None


def dump(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))


def inputs(job: Path, ports: dict):
    """(rel, path) of the piece's files and its folder name (ANVIL's _data note is not a file of the piece)"""
    files, folder = [], None
    for sub in ports["inputs"].values():
        base = job / sub
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.name.endswith(".values.json"):
                continue
            rel = p.relative_to(base).as_posix()
            if DATA.fullmatch(p.name):
                d = read_json(p)
                if "/" not in rel:
                    folder = folder or (d or {}).get("folder")
                    continue
                if isinstance(d, dict) and set(d) == {"folder"}:
                    continue
            files.append((rel, p))
    return files, folder


def story_code(files, folder) -> str:
    codes = {m.group(1) for rel, _ in files if not rel.startswith(OLD)
             for m in [NAMED.fullmatch(Path(rel).name)] if m}
    if len(codes) > 1:
        raise RuntimeError(f"มีหลายข่าวในงานเดียว ({sorted(codes)})")
    if codes:
        return codes.pop()
    top = re.sub(r"^\[[0-9.]+\]", "", str(folder or ""))
    if CODE.fullmatch(top):
        return top
    raise RuntimeError("หารหัสข่าวไม่ได้ (ไม่มี ใบงาน/ผลคัดหลักฐาน/ผลเจาะ-<รหัส>.md และไม่รู้ชื่อโฟลเดอร์ของงาน)")


def find(files, name: str):
    """the shallowest file called name, never one under ข้อเสนอเดิม/"""
    hits = sorted((rel.count("/"), rel, p) for rel, p in files if Path(rel).name == name and not rel.startswith(OLD))
    return hits[0][2] if hits else None


def one(s) -> str:
    return " ".join(str(s or "").split())


def src_line(src: dict) -> str:
    parts = [one(src.get("ผู้ออกเอกสาร")), one(src.get("ชื่อเอกสาร"))]
    when = one(src.get("วันที่เผยแพร่"))
    text = " — ".join(x for x in parts if x) + (f" ({when})" if when else "")
    return f"{text} · {src['url']}" if src.get("url") else text


def fact_line(f: dict, srcs: dict, checked: dict) -> str:
    code = f["รหัส"]
    line = f"- **{code}** {one(f.get('ถ้อยคำที่ใช้ได้') or f.get('ข้อความ'))}"
    if f.get("ผู้พูด"):
        line += f" · ผู้พูด: {one(f['ผู้พูด'])}"
    if f.get("ชนิด") and f["ชนิด"] != "ข้อเท็จจริง":
        line += f" · ชนิด: {one(f['ชนิด'])}"
    c = checked.get(code) or {}
    if c.get("ผล") and c["ผล"] != "ตรง" and c.get("ค่าที่ถูก"):
        line += f" · ผลตรวจ: {one(c['ผล'])} ใช้ค่าที่ตรวจแล้ว: {one(c['ค่าที่ถูก'])}"
    if f.get("คำยก"):
        line += f" · คำยก: “{one(f['คำยก']).strip('“”')}”"
    src = srcs.get(f.get("แหล่ง")) or {}
    if src:
        line += f" · แหล่ง: {src_line(src)}"
    if f.get("ตรวจคำยก"):
        line += f" · ตรวจคำยก: {one(f['ตรวจคำยก'])}"
    return line


def sheet_value(text: str, key: str) -> str:
    m = re.search(rf"^- {re.escape(key)}:\s*(.*)$", text, re.M)
    return m.group(1).strip() if m else ""


def section(text: str, title: str) -> str:
    m = re.search(rf"^## {re.escape(title)}\s*\n+(.+?)(?=\n## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def links_ok(line: str, keep: set) -> bool:
    """a list line that links to a file of the pack stays only when that file stays"""
    targets = [t for t in re.findall(r"\]\(([^)]+)\)", line) if not t.startswith(("http://", "https://"))]
    return all(t in keep or any(k.startswith(t.rstrip("/") + "/") for k in keep) for t in targets)


def trunk_sheet(text: str, gone: list, keep: set, code: str, branches: dict, owner: dict) -> str:
    """ผลคัดหลักฐาน of the trunk story: every line of a branch that left becomes its own story is cut"""
    # ตัดเฉพาะบรรทัดที่ขึ้นต้นด้วยรหัสข้อของกิ่งที่แยกไป (- **B2-1** … และข้อราคา - **P1** … ของกิ่งวัดราคา) บล็อก "กิ่ง 2:"
    # และช่องว่างแบบ "- กิ่ง B2: …" · ไม่ค้นคำ B2 ทั้งบรรทัด (CC 14 ธ.ค.: "B2B" ในข้อ T) · บรรทัดข้อเท็จจริงไม่ถูกตัดเพราะลิงก์
    # หัวบล็อกทุกแบบ ("กิ่ง 4:" "ราคา:") ปิดบล็อกก่อนหน้า (งาน 48adbd75bb: ข้อ P ใต้ "ราคา:" ถูกนับเป็นบล็อก "กิ่ง 4:" แล้วหาย)
    out, skip_head = [], False
    for line in text.replace("\r\n", "\n").split("\n"):
        head = re.fullmatch(r"กิ่ง (\d+):\s*", line)
        if head:
            skip_head = f"B{head.group(1)}" in gone
            if skip_head:
                continue
        elif line.strip() and not line.lstrip().startswith(("- ", ">")):
            skip_head = False  # หัวข้อ ## หรือหัวบล็อกอื่น เช่น "ราคา:"
        if skip_head and line.startswith("- "):
            continue
        fact = re.match(r"\s*- \*\*([A-Z]+\d+(?:-\d+)?)\*\*", line)
        if fact and owner.get(fact.group(1)) in gone:
            continue
        gap = re.match(r"\s*- กิ่ง (B\d+):", line)
        if gap and gap.group(1) in gone:
            continue
        if line.startswith("- ") and not re.match(r"- \*\*[A-Z]+\d", line) and not links_ok(line, keep):
            continue
        out.append(line)
    # หัวบล็อก "xxx:" ที่ไม่เหลือรายการใต้มันแล้ว ตัดทิ้ง
    out = [x for i, x in enumerate(out)
           if not (re.fullmatch(r"[^\s#>\-].*:\s*", x)
                   and not next((y for y in out[i + 1:] if y.strip()), "").lstrip().startswith("- "))]
    note = ["", "> แตกข่าว (ตัวกรอง เฝ้า 4): คำถามต่อไปนี้แยกเป็นข่าวของตัวเองแล้ว ข่าวนี้ไม่ต้องตอบคำถามเหล่านั้น "
                "ข้อเท็จจริงที่ยังอยู่ในแพ็กนี้เป็นของข่าวนี้ เขียนได้ตามปกติ (CC r4 ข้อ 17)",
            *[f"> - {code}-{b}: {one(branches[b].get('คำถาม'))}" for b in gone], ""]
    first = out.index(next(x for x in out if x.startswith("# "))) + 1 if any(x.startswith("# ") for x in out) else 0
    return "\n".join(out[:first] + note + out[first:]).rstrip("\n") + "\n"


_THAI_MARKS = re.compile("[ัิ-ฺ็-๎-]")


def flat(t) -> str:
    """ข้อความแบบที่ใช้เทียบคำยก (แบบเดียวกับเฝ้า 3 แบบย่อ): ไม่นับช่องว่าง เครื่องหมายคำพูด วรรณยุกต์และสระบน/ล่าง ตัวพิมพ์"""
    t = unicodedata.normalize("NFC", str(t or "")).replace("ํา", "ำ").casefold()
    t = re.sub("[\"'“”‘’«»]", "", t)
    return re.sub(r"\s+", "", _THAI_MARKS.sub("", t))


def news_paras(text: str) -> dict:
    """รหัส N ของข่าวต้นทาง สูตรเดียวกับเฝ้า 3 (5.1 แตกกิ่ง): N1 = หัวข่าว · N2… = ย่อหน้าใต้ ## เนื้อข่าว ตามลำดับ
    ไม่นับย่อหน้า "คัดจากหน้าข่าว…" และบรรทัด "โดย <ชื่อ>" · ไม่มีหัวข่าว = ย่อหน้าแรกเป็น N1"""
    text = text.replace("\r\n", "\n")
    head = (re.search(r"^# (.+)$", text, re.M) or [None, ""])[1].strip()
    title = ((re.search(r"^- หัวข้อข่าว:\s*(.+)$", text, re.M) or [None, ""])[1].strip()
             or re.sub(r"^[^—]{1,60}?\s+—\s+", "", head))
    m = re.search(r"^## เนื้อข่าว\b[^\n]*\n+(.*?)(?=\n## |\Z)", text, re.M | re.S)  # CC r4 ข้อ 20: "## เนื้อข่าว (…)" ก็ได้
    body = m.group(1) if m else ""
    paras = [one(x) for x in re.split(r"\n\s*\n", body) if one(x)]
    paras = [x for x in paras if not x.startswith("คัดจากหน้าข่าว") and not re.fullmatch(r"โดย\s+\S.{0,60}", x)]
    out = {"N1": title} if title else {}
    out.update({f"N{k}": x for k, x in enumerate(paras, 2 if title else 1)})
    return out


def quote_in(quote, para: str) -> bool:
    """คำยกอยู่ในย่อหน้านี้ (คำยกหลายท่อนคั่นด้วย … ต้องอยู่ครบทุกท่อน)"""
    parts = [flat(p) for p in re.split(r"\s*(?:…|\.{3,})\s*", str(quote or "")) if flat(p)]
    whole = flat(para)
    return bool(parts) and all(p in whole for p in parts)


COND_KEYS = r"(?:แหล่ง|คำยก[^:·]*|ต้นฉบับ|ตรวจ[^:·]*|ผู้พูด|ชนิด)"


def conditions(text: str) -> dict:
    """เงื่อนไขของแต่ละข้อ อยู่ใน ผลคัดหลักฐาน ของข่าวแม่ที่เดียว (JSON ไม่มี · CC r4 ข้อ 16): "- **T1** … · เงื่อนไข: …" """
    out = {}
    for line in text.replace("\r\n", "\n").split("\n"):
        m = re.match(r"\s*- \*\*([A-Z]+\d+(?:-\d+)?)\*\*", line)
        c = m and re.search(rf"· เงื่อนไข:\s*(.+?)(?=\s·\s{COND_KEYS}:|$)", line)
        if c and c.group(1).strip():
            out.setdefault(m.group(1), c.group(1).strip())
    return out


def as_list(v) -> list:
    """ช่อง ใช้ข้อมูล ที่ควรเป็นรายการ: ข้อความเดี่ยว = รายการเดียว · แบบอื่นไม่นับ (CC r4 ข้อ 19)"""
    return [v] if isinstance(v, str) else [x for x in v if isinstance(x, str)] if isinstance(v, list) else []


def bkey(b) -> tuple:
    """B2 ก่อน B10 · รหัสกิ่งรูปแปลกไปท้าย ไม่ล้ม"""
    m = re.fullmatch(r"B(\d+)", str(b))
    return (0, int(m.group(1)), "") if m else (1, 0, str(b))


def run(job: Path) -> dict:
    ports = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
    if OUT_PORT not in ports["outputs"]:
        raise RuntimeError(f"กล่องนี้ต้องมีพอร์ตส่ง {OUT_PORT} (มี {sorted(ports['outputs'])})")
    out = job / ports["outputs"][OUT_PORT]
    files, folder = inputs(job, ports)
    if not files:
        raise RuntimeError("ไม่มีไฟล์ขาเข้า")
    code = story_code(files, folder)

    # ต้นไม้ของเฝ้า 3 โตเป็นชุด (คุณTop 17 ธ.ค. 2569 ไม่จำกัดจำนวนกิ่ง): ชุดที่ 1 มีลำต้น · ชุดหลังมีแต่กิ่งใหม่ ลำต้นขึ้นเว็บไปแล้ว ห้ามออกซ้ำ
    batch = int((read_json(find(files, f"_ต้นไม้-{code}.เดิม")) or {}).get("ชุด") or 1)

    def whole(reason: str, each: list = ()) -> dict:
        if batch > 1 and not SPLIT.fullmatch(code):
            result = {"ข่าว": code, "ชุดที่": batch, "แตก": 0, "เรื่อง": [], "เหตุ": f"{reason} · ลำต้นออกไปแล้วในชุดแรก จึงไม่มีข่าวใหม่", "รายกิ่ง": list(each)}
            print(json.dumps(result, ensure_ascii=False))
            return result
        for rel, p in files:
            dest = out / code / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dest)
        result = {"ข่าว": code, "แตก": 1, "เรื่อง": [code], "เหตุ": reason, "รายกิ่ง": list(each)}
        dump(out / code / f"_แตกข่าว-{code}.json", result)  # เปิดดูบนเว็บได้ว่าทำไมไม่แตก
        print(json.dumps(result, ensure_ascii=False))
        return result

    if SPLIT.fullmatch(code):
        return whole("แตกมาแล้ว ไม่แตกซ้ำ")
    kb = read_json(find(files, f"_ข้อเท็จจริงกิ่ง-{code}.json")) or {}
    px = read_json(find(files, f"_ราคา-{code}.json")) or {}  # กิ่งวัดราคา: ข้อ P อยู่ไฟล์นี้ ไม่อยู่ใน _ข้อเท็จจริงกิ่ง
    chosen = read_json(find(files, f"_กิ่งที่เลือก-{code}.json")) or {}
    merged = read_json(find(files, f"_รวมผลกิ่ง-{code}.json")) or {}
    status = read_json(find(files, f"_หลักฐาน-{code}.json")) or {}
    checked = read_json(find(files, f"_ผลตรวจตัวเลข-{code}.json")) or {}
    trunk = read_json(find(files, f"_ข้อเท็จจริงลำต้น-{code}.json")) or {}
    raw = read_json(find(files, f"_ข้อเท็จจริงข่าวต้นทาง-{code}.json")) or {}
    # ข้อเท็จจริงของกิ่งทุกแบบ: ค้นเอกสาร (B…) จาก _ข้อเท็จจริงกิ่ง · วัดราคา (P…) จาก _ราคา ที่วัดแล้ว
    # owner = รหัสข้อ → กิ่งเจ้าของ · src_of = รหัสข้อ → แหล่งของมัน (สองไฟล์ใช้ S1 S2 ซ้ำกันได้)
    facts, owner, src_of = {}, {}, {}
    for f in kb.get("ข้อเท็จจริง") or []:
        if isinstance(f, dict) and f.get("รหัส"):
            c, m = f["รหัส"], FACT.fullmatch(f["รหัส"])
            facts[c], owner[c] = f, str(f.get("กิ่ง") or (m.group(1) if m else ""))
            src_of[c] = (kb.get("แหล่ง") or {}).get(f.get("แหล่ง")) or {}
    price_branch = str(px.get("กิ่ง") or "")
    if re.fullmatch(r"B\d+", price_branch):
        for f in px.get("ข้อเท็จจริง") or []:
            if isinstance(f, dict) and f.get("รหัส") and f["รหัส"] not in facts:
                c = f["รหัส"]
                facts[c], owner[c] = f, price_branch
                src_of[c] = (px.get("แหล่ง") or {}).get(f.get("แหล่ง")) or {}
    picked = {b.get("รหัส"): b for b in chosen.get("กิ่ง") or [] if isinstance(b, dict) and b.get("รหัส")}
    gaps: dict = {}
    for g in merged.get("ช่องว่างที่ห้ามเขียนเกิน") or []:
        if isinstance(g, dict) and g.get("กิ่ง"):
            gaps.setdefault(g["กิ่ง"], []).append(one(g.get("ห้ามเขียนเกิน")))
    branches = {b["รหัส"]: dict(b) for b in kb.get("กิ่ง") or [] if isinstance(b, dict) and b.get("รหัส")}
    for b in sorted(({x for x in owner.values() if x} | set(picked)) - set(branches), key=bkey):
        p = picked.get(b) or {}
        branches[b] = {"รหัส": b, "คำถาม": p.get("คำถาม") or (px.get("คำถามราคา") if b == price_branch else ""),
                       "ความต้องการแฝง": p.get("ความต้องการแฝง") or "",
                       "ช่องว่าง": " · ".join(gaps.get(b) or []) or (one(px.get("ขอบเขต")) if b == price_branch else "")}
    grade = lambda c: "ok" if status.get(c) in OK else "cond" if status.get(c, "ใช้โดยมีเงื่อนไข") in COND else "cut"

    # ข้อในลำต้นที่กิ่งใช้ได้: T จาก _ข้อเท็จจริงลำต้น · R จาก _ข้อเท็จจริงข่าวต้นทาง (แหล่งของแต่ละไฟล์ใช้ S1 S2 ซ้ำกันได้)
    pool = {}
    for doc in (trunk, raw):
        for f in doc.get("ข้อเท็จจริง") or []:
            if isinstance(f, dict) and f.get("รหัส") and f["รหัส"] not in facts:
                pool[f["รหัส"]] = f
                src_of[f["รหัส"]] = (doc.get("แหล่ง") or {}).get(f.get("แหล่ง")) or {}
    news_p = find(files, f"ข่าวต้นทาง-{code}.md")
    paras = news_paras(news_p.read_text(encoding="utf-8-sig")) if news_p else {}
    r_of = {n: [c for c, f in pool.items() if c.startswith("R") and quote_in(f.get("คำยก"), t)] for n, t in paras.items()}

    def uses(b: str):
        """ข้อลำต้นที่กิ่ง b บอกว่าใช้ → (รหัสข้อในแพ็ก, รหัสที่จับคู่ไม่ได้)"""
        said = as_list((picked.get(b) or {}).get("ใช้ข้อมูล"))
        for x in merged.get("ตอบจากลำต้น") or []:
            if isinstance(x, dict) and x.get("กิ่ง") == b:
                said += as_list(x.get("ใช้ข้อมูล"))
        got, miss = [], []
        for c in dict.fromkeys(str(s).strip() for s in said if str(s).strip()):
            hit = [h for h in ([c] if c in pool else r_of.get(c) or []) if h in status]  # CC r4 ข้อ 21: ข้อยืมต้องมีสถานะจริง
            got += [h for h in hit if h not in got]
            if not hit:
                miss.append(c)
        return got, miss

    plan, why, used_of = {}, [], {}
    for b in sorted(set(branches) | set(picked), key=bkey):
        own = [c for c in facts if owner.get(c) == b]
        own += [c for c in (branches.get(b) or {}).get("ข้อเท็จจริง") or [] if c in facts and c not in own]
        used, miss = uses(b)
        used_of[b] = used
        every = own + [c for c in used if c not in own]
        ok = [c for c in every if grade(c) == "ok"]
        cond = [c for c in every if grade(c) == "cond"]
        way = str((picked.get(b) or {}).get("ทาง") or ("วัดราคา" if b == price_branch else "ค้นเอกสาร"))
        tell = f"ข้อที่ค้นเอง {len([c for c in own if grade(c) != 'cut'])} · ใช้จากลำต้น {len([c for c in used if grade(c) != 'cut'])}"
        tell += f" · ตรวจแล้ว {len(ok)} · มีเงื่อนไข {len(cond)}"
        if miss:
            tell += f" · อ้าง {', '.join(miss)} แต่หาข้อในแพ็กไม่เจอ"
        if len(ok) + len(cond) >= MIN_FACTS:
            plan[b] = (ok, cond)
            why.append(f"{b} {way}: แยกเป็นข่าว ({tell})")
        else:
            wait = " · ราคายังไม่ถึงเวลา (รอดูเมื่อถึงวัน)" if b == price_branch and px.get("สถานะ") == "waiting" else ""
            why.append(f"{b} {way}: ไม่แยก ไม่มีข้อมูลที่ใช้ได้ ({tell}){wait}")
    if not plan:
        return whole("ไม่มีกิ่งไหนมีข้อมูลที่ใช้ได้" if branches else "ไม่มีกิ่ง", why)

    gone = sorted(plan, key=bkey)
    sheet_p = find(files, f"ใบงาน-{code}.md")
    sheet = sheet_p.read_text(encoding="utf-8-sig") if sheet_p else ""

    # ---- trunk story: the pack as it came, less internal workings and the branches that left
    def stays(rel: str) -> bool:
        name = Path(rel).name
        if rel.startswith(OLD) or name.startswith("_") or name.startswith(DROP):
            return False
        if rel.startswith("ข้อมูลดิบ/") and (name.startswith(SHEETS) or not rel.endswith(".md")):
            return False
        m = re.match(r"กิ่ง-(B\d+)-", name)
        if rel.startswith("ต้นฉบับ/") and m and m.group(1) in gone:
            return False
        if price_branch in gone and (name == f"ราคา-{code}.md" or rel in price_files):
            return False  # หน้าราคาไปกับข่าวกิ่งวัดราคา
        return True

    # ไฟล์ต้นฉบับของข้อราคา: ไปกับกิ่งวัดราคาเมื่อกิ่งนั้นแยก (ไม่เหลือในลำต้นถ้าไม่มีข้ออื่นใช้)
    used_by = {}
    for c, s_ in src_of.items():
        for x in s_.get("ไฟล์ต้นฉบับ") or []:
            used_by.setdefault(x, set()).add(owner.get(c))
    price_files = {x for x, bs in used_by.items() if bs == {price_branch}}

    keep = {rel for rel, _ in files if stays(rel)}
    for rel, p in files:
        if rel not in keep:
            continue
        dest = out / code / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if Path(rel).name == f"ผลคัดหลักฐาน-{code}.md":
            dest.write_bytes(trunk_sheet(p.read_text(encoding="utf-8-sig"), gone, keep, code, branches, owner).encode("utf-8"))
        else:
            shutil.copyfile(p, dest)
    # QC 8.1 ตามรหัสข้อเท็จจริงจากกองล่าสุดบนทาง: ลำต้นได้กองที่ไม่มีรหัสของกิ่งที่แยกไป (ไม่นับว่าข้อของข่าวอื่นหาย)
    of_gone = lambda c: owner.get(c, (FACT.fullmatch(c).group(1) if FACT.fullmatch(c) else None)) in gone
    dump(out / code / f"_หลักฐาน-{code}.json", {c: v for c, v in status.items() if not of_gone(c)})
    if kb:
        dump(out / code / f"_ข้อเท็จจริงกิ่ง-{code}.json",
             {**kb, "ข้อเท็จจริง": [f for f in kb.get("ข้อเท็จจริง") or [] if not of_gone(f.get("รหัส", ""))],
              "กิ่ง": [x for x in kb.get("กิ่ง") or [] if x.get("รหัส") not in gone]})
    if px and price_branch in gone:  # 8.1 ตามข้อ P จาก _ราคา ล่าสุดบนทาง: ลำต้นไม่มีข้อราคาแล้ว
        dump(out / code / f"_ราคา-{code}.json", {**px, "ข้อเท็จจริง": []})

    # ---- one story per branch that passed: แก่นข่าวหลัก (เล่าที่มา) + ข้อเท็จจริงของกิ่งนั้นเท่านั้น (คุณBig 15 ธ.ค.)
    core = one((read_json(find(files, f"_แก่นข่าว-{code}.json")) or {}).get("แก่น"))
    if not core:
        ev_p = find(files, f"ผลคัดหลักฐาน-{code}.md")
        core = sheet_value(ev_p.read_text(encoding="utf-8-sig"), "แก่น") if ev_p else ""
    bsrcs = kb.get("แหล่ง") or {}
    every = {**pool, **facts}
    # ข้อ R: แหล่งคือข่าวต้นทางเอง ไม่ใส่ชื่อเว็บและลิงก์ของสำนักข่าวให้นักเขียน (ห้ามเอ่ยชื่อสำนักข่าว)
    ev_parent = find(files, f"ผลคัดหลักฐาน-{code}.md")
    conds = conditions(ev_parent.read_text(encoding="utf-8-sig")) if ev_parent else {}
    line_of = lambda f: fact_line({**f, "แหล่ง": "_"}, {"_": {} if f["รหัส"].startswith("R") else src_of.get(f["รหัส"]) or {}},
                                  checked) + (f" · เงื่อนไข: {conds[f['รหัส']]}" if f["รหัส"] in conds else "")
    made = []
    for b in gone:
        ok, cond = plan[b]
        info, sc = branches[b], f"{code}-{b}"
        home = out / sc
        mine = [every[c] for c in ok]
        maybe = [every[c] for c in cond]
        said = [f for f in mine if f["รหัส"].startswith("R")]   # สิ่งที่ข่าวต้นทางรายงาน (8.1 อ่านกองนี้แยก)
        known = [f for f in mine if not f["รหัส"].startswith("R")]
        srcfiles = []
        for f in mine + maybe:
            for x in (src_of.get(f["รหัส"]) or {}).get("ไฟล์ต้นฉบับ") or []:
                # เฉพาะหน้าเอกสารใน ต้นฉบับ/ · ข่าวต้นทางทั้งฉบับไม่ตามไป (มีเรื่องอื่นของข่าวหลักปน)
                if x.startswith("ต้นฉบับ/") and x not in srcfiles and any(rel == x for rel, _ in files):
                    srcfiles.append(x)
        gap = one(info.get("ช่องว่าง"))
        quote_rule = ["อ้างคนพูดจริงตามช่อง ผู้พูด ห้ามเอ่ยชื่อสำนักข่าว", ""] if any(f["รหัส"].startswith("R") for f in mine + maybe) else []
        cond_head = "## ใช้โดยมีเงื่อนไข (เป็นแกนไม่ได้)" if mine else "## ใช้โดยมีเงื่อนไข (เขียนได้เฉพาะตามเงื่อนไขของแต่ละข้อ)"
        story = "\n".join([
            f"# เรื่อง {sc} — แยกจากข่าว {code} กิ่ง {b}", "",
            f"ข่าวนี้แตกจากข่าว {code} ใช้คำถามของกิ่ง {b} เป็นแกนของข่าว ข้อเท็จจริงในไฟล์นี้คือข้อมูลทั้งหมดของเรื่องนี้ "
            f"ห้ามเติมข้อมูลอื่น · แก่นข่าวหลักด้านล่างใช้เล่าที่มาได้สั้น ๆ เท่านั้น ห้ามขยายเป็นเนื้อข่าวหรือพาดหัว "
            f"(ข่าว {code} เล่าเรื่องนั้นแล้ว)", "",
            "## คำถามของเรื่องนี้", "", one(info.get("คำถาม")), "",
            f"## แก่นข่าวหลัก (ข่าว {code} · ใช้เล่าที่มาเท่านั้น)", "", core or "ไม่มี", "",
            *(["## สิ่งที่ค้นได้", "", one(info.get("คำตอบสั้น")) + (f" (ผลค้น: {one(info['ผล'])})" if info.get("ผล") else ""), ""]
              if info.get("คำตอบสั้น") else []),
            "## ข้อเท็จจริงของเรื่องนี้ (ตรวจแล้ว)", "", *quote_rule, *([line_of(f) for f in mine] or ["- ไม่มี"]), "",
            *([cond_head, "", *[line_of(f) for f in maybe], ""] if maybe else []),
            *(["ราคาที่ขยับยืนยันแค่ว่าราคาขยับ ไม่ยืนยันว่าข่าวเป็นสาเหตุ", ""] if b == price_branch else []),
            "## ช่องว่างที่ห้ามเขียนเกิน", "", f"- {gap}" if gap else "- ไม่มี", ""])
        evidence = "\n".join([
            f"# ผลคัดหลักฐาน — {sc}", "",
            f"> แตกข่าว (ตัวกรอง เฝ้า 4): ข่าวนี้คือกิ่ง {b} ของข่าว {code} แกนต้องมาจาก ข้อมูลดิบ/เรื่อง-{sc}.md "
            "ใช้เฉพาะข้อเท็จจริงในไฟล์นี้", "",
            "## แก่นข่าว", "", f"- แก่น: {one(info.get('คำถาม'))}", f"- ข้อเท็จจริงแกน: {', '.join(ok or cond)}",
            f"- ที่มา (แก่นข่าวหลัก {code}): {core or 'ไม่มี'}", "",
            "## ผ่าน", "", *([line_of(f) for f in known] or ["- ไม่มี"]), "",
            *(["## ข่าวต้นทางรายงาน", "", *quote_rule, *[line_of(f) for f in said], ""] if said else []),
            "## ใช้โดยมีเงื่อนไข", "", *([line_of(f) for f in maybe] or ["- ไม่มี"]), "",
            "## ตัดเพราะผิด", "", "- ไม่มี", "",
            "## ช่องว่างที่ห้ามเขียนเกิน", "", f"- {gap}" if gap else "- ไม่มี", "",
            "## ไฟล์ในแพ็ก", "", f"- เรื่องนี้: [ข้อมูลดิบ/เรื่อง-{sc}.md](ข้อมูลดิบ/เรื่อง-{sc}.md)",
            f"- ผลเจาะ: [ผลเจาะ-{sc}.md](ผลเจาะ-{sc}.md)", *[f"- ต้นฉบับ: [{x}]({x})" for x in srcfiles], ""])
        research = "\n".join([
            f"# ผลเจาะ — {sc}", "", f"- รหัสข่าว: {sc}", f"- แยกจาก: ข่าว {code} · กิ่ง {b}",
            f"- คำถาม: {one(info.get('คำถาม'))}", *([f"- ผลค้น: {one(info['ผล'])}"] if info.get("ผล") else []), "",
            "## คำตอบสั้น", "", one(info.get("คำตอบสั้น")) or "ไม่มี", "",
            "## ข้อเท็จจริงที่ใช้", "", *[f"- {c}" for c in ok + cond], "",
            "## ช่องว่างและข้อขัดกัน", "", f"- {gap}" if gap else "- ไม่มี", "",
            "## คำค้นที่ใช้", "", *([f"- {one(q)}" for q in info.get("คำค้นที่ใช้") or []] or ["- ไม่มี"]), ""])
        reader = section(sheet, "ผู้อ่านหลัก").split("\n\n")[0].strip() if sheet else ""
        work = "\n".join([
            f"# ใบงาน — {sc}", "", "## หมวด", "",
            f"- category: {sheet_value(sheet, 'category')}", f"- subcat: {sheet_value(sheet, 'subcat')}",
            f"- tags: {sheet_value(sheet, 'tags')}", "",
            "## ผู้อ่านหลัก", "", reader or "ไม่ระบุ", "",
            "## คำถามหลัก", "", one(info.get("คำถาม")), "",
            *(["ความต้องการของผู้อ่าน: " + one(info["ความต้องการแฝง"]), ""] if info.get("ความต้องการแฝง") else []),
            "## ข้อมูลตั้งต้นจากข่าว", "", f"- รหัสข่าว: {sc}", f"- แยกจากข่าว: {code} (กิ่ง {b})",
            f"- วันที่ข่าว: {sheet_value(sheet, 'วันที่ข่าว')}", f"- ข่าวต้นทาง: {sheet_value(sheet, 'ข่าวต้นทาง')}", ""])
        texts = {f"ข้อมูลดิบ/เรื่อง-{sc}.md": story, f"ผลคัดหลักฐาน-{sc}.md": evidence,
                 f"ผลเจาะ-{sc}.md": research, f"ใบงาน-{sc}.md": work}
        for name, text in texts.items():
            dest = home / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(text.encode("utf-8"))
        # ไฟล์โปรแกรมชื่อรหัสกิ่ง ให้ QC 8.1 ตามรหัสข้อเท็จจริงเฉพาะของเรื่องนี้ (ไม่มีข้ออื่นของลำต้นแล้ว)
        # ข่าวกิ่งทุกข่าวมีไฟล์โปรแกรมชื่อตัวเองเสมอ (CC รอบ 2): ไม่อย่างนั้น 8.1 ไปหยิบฉบับเดิมของข่าวแม่ แล้วนับข้อของข่าวอื่นว่าหาย
        mine_codes = set(ok + cond)
        dump(home / f"_หลักฐาน-{sc}.json", {c: v for c, v in status.items() if c in mine_codes})
        doc_facts = [f for f in mine + maybe if f in (kb.get("ข้อเท็จจริง") or [])]
        if kb:
            dump(home / f"_ข้อเท็จจริงกิ่ง-{sc}.json",
                 {**kb, "ข่าว": sc, "ข้อเท็จจริง": doc_facts, "กิ่ง": [info],
                  "แหล่ง": {k: v for k, v in bsrcs.items() if k in {f.get("แหล่ง") for f in doc_facts}}})
        if px:
            dump(home / f"_ราคา-{sc}.json", {**px, "ข่าว": sc, **({} if b == price_branch else {"ข้อเท็จจริง": []})})
        if b == price_branch:
            pp = find(files, f"ราคา-{code}.md")
            if pp:
                (home / f"ราคา-{sc}.md").write_bytes(pp.read_bytes())
        for doc, name in ((trunk, "_ข้อเท็จจริงลำต้น"), (raw, "_ข้อเท็จจริงข่าวต้นทาง")):
            if doc:
                keep_f = [f for f in doc.get("ข้อเท็จจริง") or [] if isinstance(f, dict) and f.get("รหัส") in mine_codes]
                dump(home / f"{name}-{sc}.json",
                     {**doc, "ข่าว": sc, "ข้อเท็จจริง": keep_f,
                      "แหล่ง": {k: v for k, v in (doc.get("แหล่ง") or {}).items() if k in {f.get("แหล่ง") for f in keep_f}}})
        for x in srcfiles:
            dest = home / x
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dict(files)[x], dest)
        made.append(sc)

    # ---- no fact may vanish, checked story by story (CC 14 ธ.ค.): the trunk keeps every coded fact that is not a
    # split branch's own · each branch story keeps its own facts · anything missing = send the pack whole, unsplit
    def has(story: str, codes) -> list:
        sheet = (out / story / f"ผลคัดหลักฐาน-{story}.md")
        t = sheet.read_text(encoding="utf-8-sig") if sheet.exists() else ""
        return [c for c in codes if not re.search(rf"\*\*{re.escape(c)}\*\*", t)]
    has_sheet = find(files, f"ผลคัดหลักฐาน-{code}.md") is not None
    lost = has(code, [c for c in status if status[c] in OK | COND and not of_gone(c)]) if has_sheet else []
    if batch > 1:  # ข้อของลำต้นไม่เกี่ยวกับชุดนี้
        lost = []
    for b in gone:
        lost += [f"{c} ({code}-{b})" for c in has(f"{code}-{b}", plan[b][0] + plan[b][1])]
    if lost and batch == 1:
        shutil.rmtree(out, ignore_errors=True)
        return whole(f"ข้อเท็จจริงหายระหว่างแตกข่าว ({', '.join(lost)}) จึงส่งชุดเดิมเป็นข่าวเดียว", why)
    if batch > 1:
        shutil.rmtree(out / code, ignore_errors=True)
        result = {"ข่าว": code, "ชุดที่": batch, "แตก": len(made), "เรื่อง": made, "รายกิ่ง": why, **({"ข้อที่หาไม่เจอในข่าวกิ่ง": lost} if lost else {})}
        dump(out / made[0] / f"_แตกข่าว-{code}.json", result)
        print(json.dumps(result, ensure_ascii=False))
        return result
    result = {"ข่าว": code, "แตก": 1 + len(made), "เรื่อง": [code, *made],
              "ไม่แยก": sorted(set(branches) - set(plan), key=bkey), "รายกิ่ง": why}
    dump(out / code / f"_แตกข่าว-{code}.json", result)  # เปิดดูบนเว็บได้ว่าแตกอย่างไร
    print(json.dumps(result, ensure_ascii=False))
    return result


# ---------------------------------------------------------------- ย่อเอกสารเล่มใหญ่ (คุณTop 17 ธ.ค. 2569 "ลงมือเลย")
# กล่อง บก วางโครง รับแฟ้มได้ 600 KB · กิ่งที่อ้างเอกสารทั้งเล่ม (งบ SEC · SGX เล่มละ 200–1,200 KB) จึงล้มก่อนถึง AI
# 16–17 ธ.ค. หายเงียบ 27 จาก 162 มุม · ชุดที่ไม่เกิน SLIM_OVER ส่งเหมือนเดิมทุกไบต์
# ชุดที่เกิน: ย่อไฟล์ใน ต้นฉบับ/ ทีละเล่มจากเล่มใหญ่สุด เหลือหัวไฟล์ (ผู้ออก ลิงก์) ช่วงต้นเล่ม และท่อนรอบคำยกที่ข่าวนี้ใช้จริง
SLIM_OVER = 560 * 1024    # 600 KB ลบไฟล์ตัวอย่างของ บก วางโครง (30 KB) และที่เผื่อ
SLIM_TO = 300 * 1024      # ย่อจนทั้งชุดเหลือไม่เกินเท่านี้ (หรือจนไม่มีเล่มใหญ่เหลือ)
SLIM_DOC = 60 * 1024      # เล่มที่เล็กกว่านี้ไม่ย่อ · เล่มที่ย่อแล้วยาวไม่เกินเท่านี้
SLIM_HEAD, SLIM_AROUND = 4000, 1200  # ตัวอักษร: ช่วงต้นเล่ม · รอบคำยกข้างละ
READ_TYPES = {".md", ".txt", ".json"}  # ชนิดไฟล์ที่ บก วางโครง แนบให้ AI (evidence_paths ใน w4_desk.py)


def letters(s: str) -> str:
    """เทียบคำยกด้วยตัวอักษรและตัวเลขล้วน ไม่สนช่องว่าง เครื่องหมาย และตัวพิมพ์ (คำยกของเฝ้า 3 ต่างจากเล่มตรงขีดและอัญประกาศ)"""
    return "".join(ch for ch in s if ch.isalnum()).lower()


def quotes_of(home: Path) -> list:
    """[(คำยกหนึ่งท่อน, ชื่อไฟล์ต้นฉบับที่ข้อนั้นอ้าง)] ของทุกข้อเท็จจริงในข่าวนี้ · คำยกหลายท่อนคั่นด้วย …"""
    out = []
    for p in sorted(home.rglob("*.json")):
        d = {} if p.relative_to(home).as_posix().startswith(OLD) else read_json(p)
        facts = d.get("ข้อเท็จจริง") if isinstance(d, dict) else None
        for f in facts if isinstance(facts, list) else []:
            if not isinstance(f, dict):
                continue
            src = d.get("แหล่ง") if isinstance(d.get("แหล่ง"), dict) else {}
            cited = tuple((src.get(f.get("แหล่ง")) or {}).get("ไฟล์ต้นฉบับ") or [])
            out += [(letters(q), cited) for q in re.split(r"\s*(?:…|\.{3,})\s*", str(f.get("คำยก") or "")) if len(letters(q)) >= 6]
    return list(dict.fromkeys(out))


def excerpt(text: str, quotes: list, rel: str) -> tuple:
    """(ฉบับย่อ, จำนวนคำยกที่อ้างเล่มนี้, ในนั้นเจอกี่ท่อน) · คำยกเดียวอยู่หลายที่ในเล่ม เก็บ 3 ที่แรก"""
    text = text.replace("\r\n", "\n")
    low = [(i, c) for i, ch in enumerate(text) if ch.isalnum() for c in ch.lower() if c.isalnum()]
    at, body = [i for i, _ in low], "".join(c for _, c in low)
    head_end = text.find("\n\n")
    spans, cites, hit = [(0, min(len(text), max(head_end, 0) + SLIM_HEAD))], 0, 0
    for q, cited in quotes:
        k, times = body.find(q), 0
        cites += rel in cited
        hit += rel in cited and k >= 0
        while k >= 0 and times < 3:
            spans.append((max(0, at[k] - SLIM_AROUND), min(len(text), at[k + len(q) - 1] + SLIM_AROUND)))
            k, times = body.find(q, k + len(q)), times + 1
    spans.sort()
    joined = [list(spans[0])]
    for a, b in spans[1:]:
        if a <= joined[-1][1]:
            joined[-1][1] = max(joined[-1][1], b)
        else:
            joined.append([a, b])
    note = ("Note: ฉบับย่อโดยโปรแกรมของกล่อง แตกข่าว เพราะเอกสารทั้งเล่มใหญ่เกินที่ส่งให้ AI ได้ · เก็บหัวไฟล์ ช่วงต้นเล่ม "
            "และท่อนรอบคำยกที่ข่าวนี้ใช้ คัดตรงตัว ไม่ได้เรียบเรียง · เล่มเต็มอยู่ที่ URL ข้างบน · ห้ามสรุปว่าเอกสารไม่มีเรื่องใดจากฉบับย่อนี้")
    parts = [text[a:b].strip("\n") for a, b in joined]
    first = parts[0]
    cut = first.find("\n\n")
    parts[0] = (first[:cut] + "\n" + note + first[cut:]) if cut >= 0 else note + "\n\n" + first
    return "\n\n[… ข้ามส่วนที่ข่าวนี้ไม่ได้ใช้ …]\n\n".join(parts) + "\n", cites, hit


def read_size(home: Path) -> int:
    """ขนาดที่ บก วางโครง จะแนบ: เนื้อซ้ำนับครั้งเดียว"""
    return sum(len(b) for b in {p.read_bytes() for p in home.rglob("*") if p.is_file() and p.suffix.lower() in READ_TYPES})


def slim(home: Path) -> list:
    if read_size(home) <= SLIM_OVER:
        return []
    quotes, did = quotes_of(home), []
    docs = sorted((p for p in (home / "ต้นฉบับ").rglob("*") if p.is_file() and p.suffix.lower() in READ_TYPES),
                  key=lambda p: (-p.stat().st_size, p.name)) if (home / "ต้นฉบับ").is_dir() else []
    for p in docs:
        was = p.stat().st_size
        if was <= SLIM_DOC or read_size(home) <= SLIM_TO:
            break
        rel = p.relative_to(home).as_posix()
        short, cites, hit = excerpt(p.read_text(encoding="utf-8-sig"), quotes, rel)
        data = short.encode("utf-8")
        if len(data) > SLIM_DOC * 2 or len(data) >= was:  # คำยกกระจายทั้งเล่ม ย่อไม่คุ้ม: เก็บเล่มเดิม
            continue
        p.write_bytes(data)
        did.append({"ไฟล์": rel, "เดิม KB": round(was / 1024), "เหลือ KB": round(len(data) / 1024), "คำยกที่อ้างเล่มนี้": cites, "เจอ": hit})
    return did


def slim_all(out: Path) -> None:
    """หลังแตกข่าวเสร็จ: ย่อเฉพาะข่าวที่ใหญ่เกิน และจดไว้ใน _แตกข่าว ของข่าวหลัก"""
    done = {home.name: did for home in sorted(out.iterdir()) if home.is_dir() for did in [slim(home)] if did}
    if not done:
        return
    for p in out.glob("*/_แตกข่าว-*.json"):
        dump(p, {**(read_json(p) or {}), "ย่อเอกสาร": done})
    print(json.dumps({"ย่อเอกสาร": done}, ensure_ascii=False))


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        run(Path.cwd())
        ports = json.loads(Path("ports.json").read_text(encoding="utf-8-sig"))
        slim_all(Path.cwd() / ports["outputs"][OUT_PORT])
        return 0
    except Exception as error:  # noqa: BLE001
        print(f"ผิดพลาด: {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
