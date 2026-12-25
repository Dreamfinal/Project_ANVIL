"""ข่าวชุดใหม่ 60 ข่าวไว้พิสูจน์กล่อง News Value รุ่น 2 (6 ธ.ค. 2569 · คุณTop: "แก้แล้วพิสูจน์ใหม่")

รุ่น 2 ถูกแก้โดยดูข่าวชุดแรก จึงต้องพิสูจน์กับข่าวที่ไม่เคยเห็น
- อ่านอย่างเดียวจากฐานข้อมูลเฝ้า 1 จริง: ข่าวที่ผ่านกล่องเดิม "4.1ข บก.คัดข่าว · ให้คะแนน" ไปแล้ว (มี _คัดข่าว-<รหัส>.json)
  จะได้ทั้งใบข่าวและผลของกล่องเดิมจากข่าวเดียวกัน
- ตัดข่าวชุดแรก 60 ข่าว และข่าวที่ห้องทดลองผู้อ่านเคยใช้ · สุ่มด้วย seed คงที่จากข่าว 400 ข่าวล่าสุด (ไม่เลือกเอง)
ออก: ชุด2/ข่าว/<รหัส>/ข่าวต้นทาง.md · ชุด2/_กล่องเดิม.json · ชุด2/กรรมการ/รายชื่อข่าว.md
รัน: cd work/เฝ้า123_วางทฤษฎี_5ธค/ห้องทดลอง_ผู้อ่าน && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ../../เฝ้า1_ด่านประตู_6ธค/แล็บ/ชุด2.py [ชุด2|ชุด3]
"""
import json
import random
import re
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
PROOF = H.parents[1] / "เฝ้า123_วางทฤษฎี_5ธค" / "ห้องทดลอง_ผู้อ่าน"
sys.path.insert(0, str(PROOF))
from ลอง import RULER, WIDE, blob, cl  # noqa: E402

SET = sys.argv[1] if len(sys.argv) > 1 else "ชุด2"  # ชุด3 = ตัดชุด 2 ออกด้วย (พิสูจน์รุ่น 2.1)
OUT = H / SET
N = 60
SEED = {"ชุด2": 20261207, "ชุด3": 20261208}[SET]
RECENT = 400

db = cl[cl["anvil"].factory_dbs.find_one({"name": "เฝ้า 1 เฝ้าคู่แข่ง"})["db"]]
rec_pat = re.compile(r"(?:^|/)_คัดข่าว-([0-9a-f]{10})\.json$")
first = {p.name for p in (PROOF / "ผล_พิสูจน์").iterdir() if p.is_dir()}
skip = first | set(RULER) | set(WIDE)
if SET == "ชุด3":
    skip |= {p.name for p in (H / "ชุด2" / "ข่าว").iterdir()}
found: dict[str, dict] = {}
for p in db.packets.find({"items.name": {"$regex": r"_คัดข่าว-[0-9a-f]{10}[.]json$"}},
                         {"items": 1, "created_at": 1}).sort("created_at", -1).limit(20000):
    names = {i["name"]: i for i in p["items"]}
    for name, it in names.items():
        m = rec_pat.search(name)
        if not m or m.group(1) in found or m.group(1) in skip:
            continue
        fid = m.group(1)
        raw = next((i for n, i in names.items() if n.endswith(f"ข่าวต้นทาง-{fid}.md")), None)
        if raw:
            found[fid] = {"rec": it["sha256"], "raw": raw["sha256"], "at": str(p.get("created_at"))}
    if len(found) >= RECENT:
        break
pool = sorted(found)
pick = random.Random(SEED).sample(pool, min(N, len(pool)))
old, listing = {}, [f"# รายชื่อข่าว {SET} ({len(pick)} ข่าว)", ""]
for fid in sorted(pick):
    d = OUT / "ข่าว" / fid
    d.mkdir(parents=True, exist_ok=True)
    text = blob(found[fid]["raw"]).decode("utf-8")
    (d / "ข่าวต้นทาง.md").write_text(text, encoding="utf-8")
    rec = json.loads(blob(found[fid]["rec"]))
    old[fid] = {"ผ่าน": rec.get("ผ่าน"), "คะแนนรวม": rec.get("คะแนนรวม"), "เกณฑ์": rec.get("เกณฑ์ผ่าน"), "เมื่อ": found[fid]["at"]}
    title = re.search(r"^- หัวข้อข่าว:\s*(.*)$", text, re.M)
    listing.append(f"- {fid} · {(title.group(1) if title else text.splitlines()[0])[:120]}")
(OUT / "_กล่องเดิม.json").write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
(OUT / "กรรมการ").mkdir(exist_ok=True)
(OUT / "กรรมการ" / "รายชื่อข่าว.md").write_text("\n".join(listing) + "\n", encoding="utf-8")
from collections import Counter  # noqa: E402
print(len(pool), "ข่าวในกอง ·", Counter(v["ผ่าน"] for v in old.values()), "·", min(v["เมื่อ"] for v in old.values()), "→", max(v["เมื่อ"] for v in old.values()))
