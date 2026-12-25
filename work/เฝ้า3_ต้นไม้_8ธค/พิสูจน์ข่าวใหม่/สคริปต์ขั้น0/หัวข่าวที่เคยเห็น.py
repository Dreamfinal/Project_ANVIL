"""ขั้น 0 (10 ธ.ค. 2569): รวมหัวข่าวของทุกข่าวที่เคยเห็น (ไฟล์ ข่าวต้นทาง*.md ใน work/ + zip ของเก่า · ไม่อ่าน พิสูจน์ข่าวใหม่/)
ใช้คู่กับ เทียบหัวข่าว.py เป็นตัวตัดซ้ำชั้น 2 · python หัวข่าวที่เคยเห็น.py <work> <ไฟล์ออก>"""
import json, re, sys, zipfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
W, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
rx_t = re.compile(r"^- หัวข้อข่าว:\s*(.+)$", re.M); rx_u = re.compile(r"^- ลิงก์ต้นทาง:\s*<?([^>\s]+)>?", re.M); rx_d = re.compile(r"^- เวลา:\s*(.+)$", re.M)
seen = {}
def eat(text):
    t, u = rx_t.search(text), rx_u.search(text)
    if t and u:
        d = rx_d.search(text)
        seen.setdefault(u[1], {"หัวข่าว": t[1].strip(), "เวลา": d[1].strip()[:40] if d else ""})
for p in W.rglob("ข่าวต้นทาง*.md"):
    if "พิสูจน์ข่าวใหม่" in p.parts: continue
    eat(p.read_text(encoding="utf-8", errors="ignore"))
with zipfile.ZipFile(W / "_คลังเก่า_ถึง3ธค.zip") as zf:
    for i in zf.infolist():
        if Path(i.filename).name.startswith("ข่าวต้นทาง") and i.filename.endswith(".md"):
            eat(zf.read(i).decode("utf-8", "ignore"))
OUT.write_text(json.dumps(seen, ensure_ascii=False, indent=0), encoding="utf-8")
print("หัวข่าวที่เคยเห็น", len(seen))
