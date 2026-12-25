"""ทดสอบ ทำรีพอท.py แบบใครส่งมาก็ทำรีพอทเลย (คุณTop 1 ธ.ค. 2569) โดยไม่สร้างงาน ไม่เรียก Server (อ่านฐานข้อมูลอย่างเดียว)
เอาชิ้นจริงของงาน 5.2 ข่าว 12860311 (4 สายครบ) มาแยกทีละชิ้น ลบชื่อขาออก (ไม่มีเกต AND แล้ว) → ต้องได้รีพอท 1 ไฟล์ต่อชิ้น
ของสายที่ถูกต้อง (ดูจากกล่องสุดท้าย) และสายอื่นเป็น "ยังไม่ส่ง"
ใช้: server/.venv/Scripts/python.exe test_ทีละชิ้น.py <โฟลเดอร์ผล>"""
import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, r"C:\Users\win11\Desktop\ANVIL\server")
from pymongo import MongoClient  # noqa: E402
from anvil import store, lineage, blobs  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
db = store.guarded(MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)["anvil"])
f = store.for_flow(db, "เฝ้า 4 เขียน", create=False)
job = next(j for j in f.jobs.find({"box": "b_w4r_report"}).sort("created_at", -1) if len(j["inputs"]["p_r_in"]) == 4)
real = lineage.job_paths(db, job["_id"], lambda fl: True)
spec = importlib.util.spec_from_file_location("report", H / "ทำรีพอท.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
bad = 0
for pc in real["pieces"]:
    want = pc["leg"]
    g = copy.deepcopy(real)
    one = copy.deepcopy(pc)
    one.pop("leg", None)
    g["pieces"], g["story"] = [one], []
    got = json.dumps(g, ensure_ascii=False, default=str).encode()
    fetch = lambda tail="", got=got: blobs.read(db, tail.split("/")[-1]) if tail.startswith("/files/") else got  # noqa: E731
    [w] = m.main(fetch=fetch, out_dir=out)
    d = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', w.read_text(encoding="utf-8"), re.S).group(1))
    lanes = d["news"][0]["lanes"]
    arrived = [L["leg"] for L in lanes if L["state"] == "arrived"]
    ok = arrived == [want] and len(lanes) == 4 and all(L["why_kind"] == "wait" for L in lanes if L["state"] != "arrived")
    bad += not ok
    print("ผ่าน" if ok else "ไม่ผ่าน!", want, "→", w.name, "·", [(L["key"], L["leg"], L["state"]) for L in lanes])
print("ไม่ผ่าน", bad, "ชิ้น" if bad else "· ครบทุกชิ้น")
sys.exit(1 if bad else 0)
