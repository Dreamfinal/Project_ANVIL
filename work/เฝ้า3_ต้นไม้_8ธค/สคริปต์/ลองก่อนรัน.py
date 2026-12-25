"""ขั้น ก ก่อนรัน (แผนวัดเฝ้า3.md): ชิ้นจากชุดตั้งต้นผ่าน before ของนักค้นได้ไหม (ไม่เรียก AI)
- กติกาที่ใช้ = ไฟล์ที่อยู่ในกล่องนักค้นของแล็บจริง (เช็ก sha กับ ใหม่/ลำต้นย่อย/ลำต้นย่อย.rules.py ก่อน)
- ใช้ Job ของเทสต์ลำต้นย่อย (โฟลเดอร์งานแบบเครื่องรับงาน)
รัน: cd work/เฝ้า3_ต้นไม้_8ธค/สคริปต์ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ลองก่อนรัน.py
"""
import hashlib
import importlib.util
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
SET = H.parent / "ชุดตั้งต้น"
OLD = H.parents[1] / "เฝ้า3_ลำต้น_6ธค"
spec = importlib.util.spec_from_file_location("t35", OLD / "ทดสอบ" / "ทดสอบ_ลำต้นย่อย.py")
t35 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t35)

flow = json.loads(urllib.request.urlopen("http://127.0.0.1:8790/api/flows/" + urllib.parse.quote("แล็บไม้บรรทัด เฝ้า 3")).read())
local = hashlib.sha256(t35.RULES.read_bytes()).hexdigest()
lab = {n["label"]: n["executor"].get("form", {}).get("rules", {}).get("sha256") for n in flow["nodes"]
       if n.get("kind") == "box" and "นักค้น" in (n.get("label") or "")}
print("กติกาในเครื่อง", local[:10], "· ในแล็บ", set(v[:10] for v in lab.values()), f"({len(lab)} กล่อง)")
if set(lab.values()) != {local}:
    sys.exit("กติกานักค้นในแล็บไม่ตรงกับไฟล์ในเครื่อง · หยุด")
bad = 0
REAL = SET / "_ชิ้นจริง"  # ชิ้นตามที่ 2.4 ส่งออกจริง (มีโฟลเดอร์ย่อย) · ชุดตั้งต้น/<รหัส>/ เป็นสำเนาแบนไว้อ่าน
for piece in json.loads((SET / "_ชิ้น.json").read_text(encoding="utf-8")):
    d = REAL / piece["data"]["folder"]
    cat = json.loads((d / f"_หมวดเจาะ-{d.name}.json").read_text(encoding="utf-8"))
    data = piece["data"]
    files = {it["name"]: (d / it["name"]).read_bytes() for it in piece["items"]}
    c = cat["หมวดเจาะ"]
    j = t35.Job(t35.RULES, f"3.x นักค้น · {c}", "ใบงาน", t35.PORTS["นักค้น"], files, data=data)
    r = j.run("before")
    ok = "error" not in r and bool(r.get("attach"))
    bad += not ok
    print(d.name, c, "ผ่าน" if ok else f"หยุด: {r.get('error')}", f"· คำสั่ง {len(r.get('prompt') or '')} ตัวอักษร · แนบ {len(r.get('attach') or [])}")
print("หยุด", bad, "จาก 15")
