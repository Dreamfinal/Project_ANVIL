"""สอบ 4.1ข รุ่น 3.1ข นอกโรงงาน
  python สอบ31.py <รอบ> --cap N [รหัส,รหัส] [--dry]     กฎจาก ../ปรึกษารอบแก้4/ลอง3.1ข · ตัวถาม Luna จาก ../ลองลูน่า.py (high · 8 งานพร้อมกัน)
ผลของข่าว = ระดับสูงสุดในเรื่องของข่าวนั้น (เจาะ > สั้น > ก้ำกึ่ง > ตก) · ใบข่าวอังกฤษใช้รูปเวลาอีกแบบ ตัวอ่านเดิมอ่านไม่ออก จึงอ่านที่นี่"""
import argparse, json, re, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
H = Path(__file__).resolve().parent; R = H.parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "ปรึกษารอบแก้4" / "ลอง3.1ข"))
import ชุดถาม as Q, โปรแกรม as P
assert "ลอง3.1ข" in Q.__file__ and "ลอง3.1ข" in P.__file__
import ลองลูน่า as L
assert L.Q is Q and L.P is P
from อ่านข่าว import fields
ap = argparse.ArgumentParser(); ap.add_argument("rnd"); ap.add_argument("pick", nargs="?"); ap.add_argument("--cap", type=int, required=True); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
X = {x["รหัส"]: x["ใบ"] for x in json.loads((H / "ผู้สมัคร.json").read_text(encoding="utf-8"))}
ids = a.pick.split(",") if a.pick else list(json.loads((H / "ข้อสอบ_ล็อก.json").read_text(encoding="utf-8"))["ข้อสอบ"])
def news(k):
    n = {"เลข": k, "รหัส": k, **fields(X[k])}
    if n["เวลา"] is None:
        n["เวลา"] = datetime.strptime(re.search(r"^- เวลา:\s*(\d{4}-\d\d-\d\d \d\d:\d\d)", X[k], re.M).group(1), "%Y-%m-%d %H:%M")
    return n
N = {k: news(k) for k in ids}; book = P.Book(); S = {k: P.stage0(N[k], book) for k in ids}
for k in ids: print(k, N[k]["หัว"][:50], [(s["ทาง"], s["ผล"], str(s.get("เหตุ", ""))[:70], s.get("ย่อหน้า")) for s in S[k]])
if a.dry: sys.exit()
todo = [(k, s) for k in ids for s in S[k] if s["ผล"] == "ถาม AI"]
def run(x):
    if L.USED["รวม"] >= a.cap: return {"รหัส": x[0], "ผล": "ไม่ได้ถาม", "เหตุ": "ถึงเส้นหยุด", "tokens": 0}
    return {"ข่าว": x[0], **L.one(a.rnd, N[x[0]], x[1])}
with ThreadPoolExecutor(L.PAR) as ex: rows = list(ex.map(run, todo))
RANK = ["ตก", "ก้ำกึ่ง", "สั้น", "เจาะ"]; out = {}
for k in ids:
    rs = [r for r in rows if r.get("ข่าว", r["รหัส"]) == k]; lv = [r["ผล"] for r in rs] + [s["ผล"] if s["ผล"] in RANK else "ตก" for s in S[k] if s["ผล"] != "ถาม AI"]
    bad = [x for x in lv if x not in RANK]
    out[k] = {"หัว": N[k]["หัว"], "ผล": bad[0] if bad else max(lv, key=RANK.index), "เรื่อง": rs, "โปรแกรม": [{x: str(y) for x, y in s.items()} for s in S[k]], "tokens": sum(r["tokens"] for r in rs)}
(H / f"ผล31_{a.rnd}.json").write_text(json.dumps({"จ่ายจริง": L.USED, "ผล": out}, ensure_ascii=False, indent=1), encoding="utf-8")
for k, v in out.items(): print(k, v["ผล"], "|", v["หัว"][:60], "|", [r["เหตุ"][:100] for r in v["เรื่อง"]], f"{v['tokens']:,}")
print(L.USED)
