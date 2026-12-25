"""ขั้น 0ก (วัดเพิ่มตามที่ปรึกษา): บรรทัดหลักฐานในเฉลย ("อ่าน") รอดตัวกรองกี่บรรทัด · ตัวกรองครั้งแรกเทียบครั้งที่สอง · วัดอย่างเดียว ไม่แก้"""
import json
import sys
from datetime import timedelta, date
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
src = (H / "นับตัวเลือก.py").read_text(encoding="utf-8").split("rows = []")[0]
g = {"__file__": str(H / "นับตัวเลือก.py"), "__name__": "x"}
exec(src, g)
R, W, CLS, CUT = g["R"], g["W"], g["CLS"], g["CUT"]
KEY = [k for k in json.loads((H / "0ค_เฉลยมือ.json").read_text(encoding="utf-8")) if k["ผล"] == "อ่าน"]
TECH = list(g["TECH"])
res = {}
for name, tech, use_anc in (("ครั้งแรก", [], False), ("ครั้งที่สอง", TECH, True)):
    g["TECH"][:] = tech
    keep = 0
    lost = []
    cache = {}
    for k in KEY:
        sheet = (k["รอบ"], k["ข่าว"])
        if (sheet, k["หน้า"]) not in cache:
            nd = g["news_date"](k["ข่าว"], k["รอบ"])
            lo = (nd - timedelta(days=2)) if nd else date(2026, 11, 1)
            pg = R.Page(W / "ชุดคนเขียน" / f"บัญชีรอบ{k['รอบ']}" / k["ข่าว"] / "ต้นฉบับ" / k["หน้า"])
            lines = set()
            for part in [c for c in CLS if c["ข่าว"] == k["ข่าว"]]:
                for item in part["ตัวเลข"]:
                    anc = g["anchors"](k["ข่าว"], k["รอบ"], item["คำหา"]) if use_anc else ()
                    lines |= set(g["candidates"](pg, item["คำหา"], lo, CUT, anc))
            cache[(sheet, k["หน้า"])] = lines
        if k["บรรทัด"] in cache[(sheet, k["หน้า"])]:
            keep += 1
        else:
            lost.append((k["รอบ"], k["ข่าว"][:4], k["หน้า"][:30], k["บรรทัด"], k["ค่า"], k["บทบาท"]))
    res[name] = (keep, lost)
    print(f"ตัวกรอง{name}: หลักฐานรอด {keep}/{len(KEY)} = {keep / len(KEY):.0%}")
    for x in lost[:14]:
        print("   หาย:", x)
g["TECH"][:] = TECH
