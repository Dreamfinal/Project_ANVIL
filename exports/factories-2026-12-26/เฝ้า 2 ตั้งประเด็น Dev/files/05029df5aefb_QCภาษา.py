"""กล่อง 2.4 QC ภาษา (เฝ้า 2 · กรุ๊ป 2 · ตั้งประเด็น v3): สคริปต์ ไม่ใช้ AI ไม่ใช้ token

คุณTop 5 ธ.ค. 2569: "กลับไปแก้ 2.2 เพิ่มกล่อง QC ตรวจภาษา ถ้ามีอะไรแบบนี้อีกต้องส่งย้อนไปแก้ ก่อนจะปล่อยมา เฝ้า3"
(ใบงาน 8b943917b3 มีคำฮีบรู "מספר" หลุดมาในหัวข้อ ข้อจำกัดและสถานะ)

ตรวจใบงาน-<รหัสข่าว>.md ที่ 2.2 เขียน: มีตัวอักษรภาษาอื่นที่ไม่ใช่ไทยหรืออังกฤษไหม (ฮีบรู จีน รัสเซีย อาหรับ … และตัว �)
- ไม่ดูในลิงก์ · คำที่มีในข่าวต้นทาง (ข้อมูลดิบ/ข่าวต้นทาง-<รหัสข่าว>.md) ใช้ได้ เช่น ชื่อบริษัทจีนที่ข่าวเขียนเป็นตัวจีน
- วิธีตรวจตรงกับ odd_words ในกติกาของ 2.2 (บก.ตั้งประเด็น.rules.py) ทุกบรรทัด · แก้ที่หนึ่งต้องแก้อีกที่ (เทสต์ชุด B ข้อ 11 เทียบ)

ทางออก (ANVIL_OUT/<ชื่อพอร์ต>/<รหัสข่าว>/ = หนึ่งชิ้น)
- ผ่าน        ไฟล์ที่ได้รับทุกไฟล์ตรงทุกไบต์ (ไม่เพิ่มไม่ลด) → ส่งไป เฝ้า 3
- ส่งกลับแก้  กลับไป 2.2 (ท่อวนกลับ): ไฟล์ของ 2.1 ที่อยู่ใน ข้อเสนอเดิม/ ย้ายขึ้นมาชั้นบน (ชิ้นหน้าตาเหมือนที่ 2.1 ส่งมา)
              + ใบงานที่ต้องแก้-<รหัสข่าว>.md (ใบงานที่เจอคำ) + _QCภาษา-<รหัสข่าว>.json {"ข่าว", "ส่งกลับ": ครั้งที่, "เจอ": [...]}
              · บันทึก/ใบงานของรอบก่อนที่ติดมาใน ข้อเสนอเดิม/ ไม่ส่งซ้ำ
- พักงาน      ส่งกลับแก้ครบ MAX_BACK ครั้งแล้วยังเจอ หรือชิ้นที่ได้รับไม่ใช่ใบงานของ 2.2 → 2.3 พักงาน พร้อม พักงาน-QCภาษา-<รหัสข่าว>.md
ครั้งที่ส่งกลับ อ่านจาก ข้อเสนอเดิม/_QCภาษา-<รหัสข่าว>.json ที่ 2.2 ส่งต่อมา (ไม่มี = ยังไม่เคยส่งกลับ)
รหัสข่าวอ่านจาก ข้อมูลดิบ/_คัดข่าว-<รหัส>.json ช่อง ข่าว (สัญญาไฟล์ กติกากลางข้อ 1 · ไม่แกะจากชื่อไฟล์)
"""
import json
import os
import re
import shutil
import sys
import unicodedata
from pathlib import Path

IN_PORT, PASS, BACK, PARK = "ใบงาน", "ผ่าน", "ส่งกลับแก้", "พักงาน"
MAX_BACK = 2  # ส่งกลับ 2.2 ได้ 2 ครั้ง ครั้งที่ 3 ยังเจอ = พักงาน (ท่อวนกลับตั้งเพดาน 3 รอบไว้กันอีกชั้น)
QC_NOTE = "_QCภาษา-{}.json"
REDO = "ใบงานที่ต้องแก้-{}.md"
OLD = "ข้อเสนอเดิม/"
NEWS_ID = re.compile(r"[0-9a-f]{10}")
ANVIL_NOTE = re.compile(r"_data(-\d+b?)?\.json")  # บันทึกโฟลเดอร์ที่เครื่องรับงานเขียนเองชั้นบนสุด ({"folder": ...}) ไม่ใช่ไฟล์ของชิ้น

# --- ตัวอักษรภาษาอื่น (ตรงกับกติกาของ 2.2 ทุกบรรทัด · แก้ที่หนึ่งต้องแก้อีกที่)
ODD_LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")
SCRIPT_TH = {"HEBREW": "ฮีบรู", "ARABIC": "อาหรับ", "CYRILLIC": "รัสเซีย (ซีริลลิก)", "GREEK": "กรีก", "CJK": "จีน",
             "HIRAGANA": "ญี่ปุ่น", "KATAKANA": "ญี่ปุ่น", "HANGUL": "เกาหลี", "DEVANAGARI": "ฮินดี", "LAO": "ลาว",
             "KHMER": "เขมร", "MYANMAR": "พม่า", "REPLACEMENT": "ตัวที่ถอดรหัสไม่ได้"}


def odd_char(ch: str) -> bool:
    o = ord(ch)
    if o == 0xFFFD:
        return True
    if 0x0E00 <= o <= 0x0E7F or o < 0x0250 or 0x1E00 <= o <= 0x1EFF:  # ไทย · อังกฤษและละติน (é ü ñ)
        return False
    cat = unicodedata.category(ch)
    return cat[0] in "LM" or cat == "Nd"


def odd_words(text: str, known: str) -> list:
    """[(คำ, ภาษา)] ของตัวอักษรภาษาอื่นในข้อความ ไม่นับในลิงก์ และไม่นับคำที่มีในข่าวต้นทาง (known)"""
    found = []
    for m in re.finditer(r"\S+", ODD_LINK.sub(" ", text)):
        run = "".join(ch if odd_char(ch) else " " for ch in m.group()).split()
        for w in run:
            if w not in known and w not in [x for x, _ in found]:
                name = unicodedata.name(w[0], "")
                found.append((w, SCRIPT_TH.get(name.split(" ")[0], name.split(" ")[0] or "ไม่ทราบ")))
    return found
# --- จบส่วนที่ตรงกับกติกาของ 2.2


def where(text: str, word: str) -> tuple[str, str]:
    """(หัวข้อ ## ที่คำนั้นอยู่, ข้อความรอบคำ) ของที่แรกที่เจอ"""
    i = text.find(word)
    heads = re.findall(r"^## (.+?)\s*$", text[:i], re.M)
    line = text[text.rfind("\n", 0, i) + 1:]
    line = line.split("\n", 1)[0].strip()
    k = line.find(word)
    return (heads[-1] if heads else "หัวเรื่อง"), line[max(0, k - 40):k + len(word) + 40]


def read_files(root: Path) -> dict[str, Path]:
    """ชื่อในชิ้น (โฟลเดอร์ย่อยคั่นด้วย /) → ไฟล์ · ไม่นับบันทึกโฟลเดอร์ของเครื่องรับงานชั้นบนสุด"""
    files = {}
    for f in sorted(root.rglob("*")):
        if f.is_file():
            rel = f.relative_to(root).as_posix()
            if "/" not in rel and ANVIL_NOTE.fullmatch(rel):
                continue
            files[rel] = f
    return files


def put(out: Path, port: str, folder: str, files: dict[str, Path], extra: dict[str, bytes]) -> Path:
    d = out / port / folder
    for rel, src in files.items():
        t = d.joinpath(*rel.split("/"))
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, t)
    for rel, data in extra.items():
        t = d.joinpath(*rel.split("/"))
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(data)
    return d


def park(out: Path, folder: str, files: dict[str, Path], why: str, code: str = "") -> str:
    put(out, PARK, folder, files, {f"พักงาน-QCภาษา-{code or folder}.md":
                                   f"# พักงาน — 2.4 QC ภาษา — ข่าว {code or folder}\n\n{why}\n".encode("utf-8")})
    return f"พักงาน: {why}"


def check(in_dir: Path, out_dir: Path) -> str:
    root = in_dir / IN_PORT
    files = read_files(root)
    picks = sorted(rel for rel in files if re.fullmatch(r"ข้อมูลดิบ/_คัดข่าว-[^/]+\.json", rel))
    code = ""
    if len(picks) == 1:
        try:
            code = json.loads(files[picks[0]].read_text(encoding="utf-8-sig")).get("ข่าว") or ""
        except (ValueError, AttributeError):
            code = ""
    if not isinstance(code, str) or not NEWS_ID.fullmatch(code):
        return park(out_dir, "ไม่ทราบรหัส", files,
                    f"ชิ้นนี้ไม่มี ข้อมูลดิบ/_คัดข่าว-<รหัสข่าว>.json ที่มีช่อง ข่าว ถูกต้องหนึ่งไฟล์ (ได้ {', '.join(picks) or 'ไม่มี'}) "
                    "· กล่องนี้ตรวจเฉพาะใบงานที่ 2.2 บก.ตั้งประเด็น ส่งมา")
    sheet, news = f"ใบงาน-{code}.md", f"ข้อมูลดิบ/ข่าวต้นทาง-{code}.md"
    if sheet not in files or news not in files:
        return park(out_dir, code, files, f"ชิ้นนี้ไม่มี {sheet if sheet not in files else news} ชั้นที่ 2.2 เขียน "
                                           f"· ไฟล์ที่ได้รับ: {', '.join(list(files)[:12])}", code)
    text = files[sheet].read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    known = files[news].read_text(encoding="utf-8-sig")
    odd = odd_words(text, known)
    if not odd:
        put(out_dir, PASS, code, files, {})
        return f"ผ่าน: ใบงาน {code} ไม่มีตัวอักษรภาษาอื่น"
    found = []
    for w, lang in odd:
        head, around = where(text, w)
        found.append({"หัวข้อ": head, "คำ": w, "ภาษา": lang, "ข้อความรอบคำ": around})
    said = " · ".join(f"หัวข้อ {x['หัวข้อ']} มีคำ \"{x['คำ']}\" ({x['ภาษา']})" for x in found[:10])
    before = 0
    note_rel = OLD + QC_NOTE.format(code)
    if note_rel in files:
        try:
            before = int(json.loads(files[note_rel].read_text(encoding="utf-8-sig")).get("ส่งกลับ") or 0)
        except (ValueError, TypeError, AttributeError):
            return park(out_dir, code, files, f"อ่าน {note_rel} ไม่ได้ (ต้องเป็น JSON ที่มีช่อง ส่งกลับ เป็นตัวเลข) · เจอ: {said}", code)
    n = before + 1
    if n > MAX_BACK:
        return park(out_dir, code, files, f"ส่งกลับ 2.2 แก้ไปแล้ว {before} ครั้ง ใบงานยังมีตัวอักษรภาษาอื่น: {said} "
                                           "· ดูใบงานในชิ้นนี้ แล้วตัดสินว่าจะแก้มือหรือรัน 2.2 ใหม่", code)
    # ส่งกลับ: ชิ้นของ 2.1 (ใน ข้อเสนอเดิม/) ขึ้นชั้นบน · บันทึกกับใบงานของรอบก่อนไม่ติดไปซ้ำ
    back = {rel[len(OLD):]: f for rel, f in files.items() if rel.startswith(OLD)}
    for k in (QC_NOTE.format(code), REDO.format(code)):
        back.pop(k, None)
    if not back:
        return park(out_dir, code, files, f"ชิ้นนี้ไม่มี {OLD} (ไฟล์ของ 2.1) จึงส่งกลับ 2.2 ไม่ได้ · เจอ: {said}", code)
    note = {"ข่าว": code, "ส่งกลับ": n, "เจอ": found}
    put(out_dir, BACK, code, back, {REDO.format(code): files[sheet].read_bytes(),
                                    QC_NOTE.format(code): json.dumps(note, ensure_ascii=False, indent=1).encode("utf-8")})
    return f"ส่งกลับแก้ ครั้งที่ {n}: {said}"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(check(Path(os.environ["ANVIL_IN"]), Path(os.environ["ANVIL_OUT"])))
