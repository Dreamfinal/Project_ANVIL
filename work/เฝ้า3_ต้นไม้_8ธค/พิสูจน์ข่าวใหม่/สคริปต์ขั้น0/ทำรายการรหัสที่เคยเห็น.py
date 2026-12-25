"""ขั้น 0 พิสูจน์ข่าวใหม่ (10 ธ.ค. 2569): ทำรายการรหัสข่าวที่เคยเห็นแล้ว = ตัวตัดชั้น 1 ของกติกาข้อ ก3
อ่าน work/ ทุกไฟล์ข้อความ (ยกเว้นโฟลเดอร์ พิสูจน์ข่าวใหม่/ เอง) + work/_คลังเก่า_ถึง3ธค.zip
เก็บ: เลขข่าว ryt9 (จากลิงก์หรือชื่อไฟล์ ryt9-<เลข>) และรหัสข่าว 10 ตัว (sha256 ของลิงก์ 10 ตัวแรก)
python ทำรายการรหัสที่เคยเห็น.py <work> <ไฟล์ออก>   (อ่านอย่างเดียว · ไม่เรียก AI)
"""
import json, re, sys, zipfile, datetime
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
W, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
SKIP = "พิสูจน์ข่าวใหม่"
EXT = (".md", ".json", ".txt", ".py", ".jsonl", ".csv", ".html")
rx_num = re.compile(r"ryt9(?:\.com/s/\w+/|-)(\d{6,9})"); rx_hex = re.compile(r"\b[0-9a-f]{10}\b")
nums, hexes, files = set(), set(), 0
def eat(name, text):
    for part in re.split(r"[\\/]", name):
        if rx_hex.fullmatch(part): hexes.add(part)
    if text is not None:
        nums.update(rx_num.findall(text)); hexes.update(rx_hex.findall(text))
for p in W.rglob("*"):
    if SKIP in p.parts: continue
    if p.is_dir(): eat(p.name, None); continue
    if p.suffix.lower() not in EXT or p.stat().st_size > 30_000_000: continue
    files += 1; eat(p.name, p.read_text(encoding="utf-8", errors="ignore"))
z = W / "_คลังเก่า_ถึง3ธค.zip"
with zipfile.ZipFile(z) as zf:
    for i in zf.infolist():
        txt = zf.read(i).decode("utf-8", "ignore") if i.filename.lower().endswith(EXT) and i.file_size <= 30_000_000 else None
        eat(i.filename, txt); files += 1
OUT.write_text(json.dumps({"ทำเมื่อ": datetime.datetime.now().isoformat(timespec="seconds"), "ไฟล์ที่อ่าน": files,
    "เลขข่าว_ryt9": sorted(nums), "รหัสข่าว": sorted(hexes)}, ensure_ascii=False, indent=0), encoding="utf-8")
print("ไฟล์", files, "เลข ryt9", len(nums), "รหัส", len(hexes))
