"""ทำคู่มือ 11 หมวดและไฟล์ตัวอย่างของนักค้น (ลำต้นย่อย ขั้น ก · 7 ธ.ค. 2569) จากของนักเจาะในแล็บ · อ่านอย่างเดียว (GET) ไม่แก้แล็บ

คู่มือ = นักค้น.แม่แบบ.md + 3 ส่วนที่ลอกจากคู่มือนักเจาะของหมวดนั้นทุกตัวอักษร:
  "## ความรู้ของหมวด <หมวด>" (รวมบรรทัด subcat) · "## วิธีคิด: บันได 5 ขั้น" · "## การค้นเว็บ"
  ส่วนตอบ/เขียน (แหล่ง ข้อเท็จจริง คำยก เทียบกับข่าว เขียนแต่ละส่วน ไม่มีการพักงาน คำตอบในแบบฟอร์ม) ใช้ของแม่แบบแทน: นักค้นตอบแค่แหล่ง
ตัวอย่าง = ไฟล์ตัวอย่าง 2 ไฟล์ของนักเจาะ ตัดเหลือส่วนที่นักค้นตอบ (subcat · สมุดคิด · แหล่ง + ใช้ตอบหัวข้อ จากหัวข้อของข้อเท็จจริงที่อ้างแหล่งนั้น)
ผล: คู่มือนักค้น/<หมวด>.md · ตัวอย่างนักค้น/<ชื่อเดิม>.md (สร้างแล็บเฝ้า3_ขั้น35.py ใช้สองโฟลเดอร์นี้)
รัน: cd work/เฝ้า3_ลำต้น_6ธค/ใหม่/ลำต้นย่อย && PYTHONIOENCODING=utf-8 ../../../../server/.venv/Scripts/python.exe ทำคู่มือนักค้น.py
"""
import gzip
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API = "http://127.0.0.1:8790"
LAB = "แล็บไม้บรรทัด เฝ้า 3"
KEEP = {"ความรู้ของหมวด": "{ความรู้ของหมวด}", "วิธีคิด": "{วิธีคิด}", "การค้นเว็บ": "{การค้นเว็บ}"}
FIELDS = ("รหัส", "url", "ผู้ออกเอกสาร", "ชื่อเอกสาร", "วันที่เผยแพร่", "ชนิดแหล่ง")


def get(p: str) -> bytes:
    b = urllib.request.urlopen(API + p, timeout=60).read()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def parts(md: str) -> dict:
    """{คำแรกของหัวข้อ ##: ทั้งส่วนตั้งแต่บรรทัดหัวข้อถึงก่อนหัวข้อ ## ถัดไป}"""
    out = {}
    for m in re.finditer(r"^## ([^\n]+)\n.*?(?=^## |\Z)", md, re.M | re.S):
        for k in KEEP:
            if m.group(1).startswith(k):
                out[k] = m.group(0).rstrip("\n")
    return out


def manual(cat: str, md: str) -> str:
    got = parts(md)
    assert set(got) == set(KEEP), (cat, sorted(got))
    assert got["ความรู้ของหมวด"].startswith(f"## ความรู้ของหมวด {cat}\n"), cat
    text = (H / "นักค้น.แม่แบบ.md").read_text(encoding="utf-8").replace("{หมวด}", cat)
    for k, mark in KEEP.items():
        text = text.replace(mark, got[k])
    return text


def example(src: str) -> str:
    """ตัวอย่างของนักเจาะ → ตัวอย่างของนักค้น: หัวเรื่องเดิม + บทเรียนที่ไม่ใช่เรื่องคำยก + คำตอบเฉพาะส่วนที่นักค้นตอบ"""
    head = src.split("\n## ", 1)[0].rstrip()
    lesson = re.search(r"^## สิ่งที่ตัวอย่างนี้สอน\n(.*?)(?=^## )", src, re.M | re.S).group(1)
    bullets = [b for b in lesson.splitlines() if b.startswith("- ") and "คำยก" not in b and "รหัส R" not in b]
    rec = json.loads(re.search(r"```json\n(.*?)\n```", src, re.S).group(1))["record"]
    topics = lambda k: list(dict.fromkeys(f["หัวข้อ"] for f in rec["ข้อเท็จจริง"] if f["แหล่ง"] == k))  # noqa: E731
    notes = [{k: re.sub(r"\s*\[[TS]\d+(?:,\s*[TS]\d+)*\]", "", v) if isinstance(v, str) else v for k, v in x.items()}
             for x in rec["สมุดคิด"]]
    ans = {"port": "ผลค้น", "record": {"subcat": rec["subcat"], "สมุดคิด": notes,
                                       "แหล่ง": [{**{k: x[k] for k in FIELDS}, "ใช้ตอบหัวข้อ": topics(x["รหัส"])} for x in rec["แหล่ง"]]}}
    return "\n".join([
        head.replace("ของนักเจาะลำต้น", "ของนักค้น (ลำต้นย่อย ขั้น ก)"), "",
        "> ตัดมาจากตัวอย่างเต็มของนักเจาะเดิม เหลือแค่ส่วนที่นักค้นตอบ: subcat · สมุดคิด · แหล่ง (พร้อมหัวข้อที่แหล่งนั้นตอบ)",
        "> คำยกและเนื้อหาเป็นงานของคนยกคำและคนเขียนลำต้น (ขั้นถัดไป) ไม่ใช่ของนักค้น", "",
        "## สิ่งที่ตัวอย่างนี้สอน", *bullets, "", "## คำตอบในแบบฟอร์ม", "", "```json",
        json.dumps(ans, ensure_ascii=False, indent=2), "```", ""])


flow = json.loads(get(f"/api/flows/{urllib.parse.quote(LAB)}"))
diggers = [n for n in flow["nodes"] if n["id"].startswith("b_v2w3_dig_")]
assert len(diggers) == 11, len(diggers)
(H / "คู่มือนักค้น").mkdir(exist_ok=True)
(H / "ตัวอย่างนักค้น").mkdir(exist_ok=True)
for n in diggers:
    cat = n["id"].split("dig_", 1)[1]
    text = manual(cat, n["executor"]["agents_md"])
    (H / "คู่มือนักค้น" / f"{cat}.md").write_text(text, encoding="utf-8")
    print(f"คู่มือ {cat}: {len(text):,} ตัวอักษร (เดิม {len(n['executor']['agents_md']):,})")
seen = set()
for n in diggers:
    for ex in n["executor"].get("examples") or []:
        if ex["sha256"] in seen:
            continue
        seen.add(ex["sha256"])
        text = example(get(f"/api/blobs/{ex['sha256']}").decode("utf-8").replace("\r\n", "\n"))
        (H / "ตัวอย่างนักค้น" / ex["name"]).write_text(text, encoding="utf-8")
        print(f"ตัวอย่าง {ex['name']}: {len(text):,} ตัวอักษร (เดิม {ex['size']:,} ไบต์)")
