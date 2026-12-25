"""ขั้น 2 ของ แผน_วัดและแช่แข็งเฝ้า2.md (7 ธ.ค. 2569 ดึก · คุณTop: "ตกลง เริ่มได้"): ชุดตั้งต้นของเฝ้า 2 จากผลเฝ้า 1 รุ่น 2.7 (แช่แข็ง)

- ไม่รันเฝ้า 1 ซ้ำ: อ่านฐานข้อมูล "แล็บผัง เฝ้า 1" อย่างเดียว หยิบชิ้นที่ 4.1ค ส่งทาง "ไม่ซ้ำ" (p_v2w1_41c_new) เข้าตู้ ของรอบ v27-3 → v27-2 → v27-1
  ข่าวละ 1 ชิ้น จากรอบล่าสุดที่ส่งข่าวนั้น · ในฐานข้อมูลมีข่าวละ 2 ชิ้นต่อรอบ (ชิ้นที่ออกจากกล่อง + สำเนาที่ตู้เก็บ · ไฟล์ตรงกัน) สคริปต์เช็กว่าตรงกันจริง
- เซฟ: ชุด41/pieces.json (รูปเดียวกับ ไม้บรรทัด_รอบ1/สคริปต์/pieces.json ใช้กับ /inbox/import ได้เลย)
       ชุด41/ชิ้น/<รหัสข่าว>/<ไฟล์> (สำเนาไฟล์ · เช็ก sha ทุกไฟล์)
       ชุด41/เฉลย.json (รหัสข่าว → น่าทำ true/false · จาก key() ของ นับ147.py ไม่ตัดสินใหม่)
python ชุด41.py
"""
import gzip
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
W1LAB = H.parent.parent / "เฝ้า1_ด่านประตู_6ธค" / "แล็บ"
S147 = W1LAB / "ชุด147"
OUT = H / "ชุด41"
ROUNDS = ("v27-3", "v27-2", "v27-1")  # ล่าสุดก่อน
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บผัง เฝ้า 1"})["db"]]


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha, f"ไฟล์ {sha[:10]} ที่ได้ไม่ตรงรหัส"
    return b


def files_of(p):
    return sorted((i["name"], i["sha256"]) for i in p["items"])


picked = {}
for rnd in ROUNDS:
    rid = (S147 / f"รอบ{rnd}" / "run.txt").read_text(encoding="utf-8").strip().split()[0]
    by_news = {}
    for p in db.packets.find({"run_id": rid, "origin.box": "b_v2w1_41c", "origin.port": "p_v2w1_41c_new"}):
        by_news.setdefault(p["data"]["folder"], []).append(p)
    for k, ps in by_news.items():
        if len({json.dumps(files_of(x)) for x in ps}) != 1:
            sys.exit(f"รอบ {rnd} ข่าว {k}: ชิ้นที่ออกจาก 4.1ค ไฟล์ไม่ตรงกัน หยุดดูก่อน")
        picked.setdefault(k, (rnd, ps[0]))
    print(f"รอบ {rnd} ({rid}): ส่งเข้าตู้ {len(by_news)} ข่าว")

if len(picked) != 41:
    sys.exit(f"ได้ {len(picked)} ข่าว ไม่ใช่ 41 ตามที่นับไว้ หยุดดูก่อน")

# เฉลย: ใช้ key() ของ นับ147.py ตัวเดียวกัน (โหลดฟังก์ชันจากไฟล์ ไม่รันส่วนนับ)
src = (W1LAB / "นับ147.py").read_text(encoding="utf-8")
head = src[: src.index("\nrounds = sys.argv[1:]")]
spec_ns = {"__file__": str(W1LAB / "นับ147.py"), "__name__": "นับ147_key"}
exec(compile(head, str(W1LAB / "นับ147.py"), "exec"), spec_ns)
_, _, ans = spec_ns["key"]()
missing = [k for k in picked if k not in ans]
if missing:
    sys.exit(f"ข่าวไม่มีเฉลย: {missing}")

pieces, key = [], {}
for k, (rnd, p) in sorted(picked.items()):
    d = OUT / "ชิ้น" / k
    d.mkdir(parents=True, exist_ok=True)
    for name, sha in files_of(p):
        (d / name).write_bytes(blob(sha))
    pieces.append({"items": [{"name": i["name"], "sha256": i["sha256"], "size": i["size"]} for i in p["items"]],
                   "data": p["data"], "จากรอบ": rnd})
    key[k] = ans[k]
for x in pieces:  # /inbox/import รับแค่ items + data
    x.pop("จากรอบ")
(OUT / "pieces.json").write_text(json.dumps(pieces, ensure_ascii=False, indent=1), encoding="utf-8")
(OUT / "เฉลย.json").write_text(json.dumps({"ที่มา": "key() ของ เฝ้า1_ด่านประตู_6ธค/แล็บ/นับ147.py (กรรมการ A B + ผมตัดสิน + นโยบายคุณTop) · true = น่าทำ",
                                           "เฉลย": key, "จากรอบ": {k: r for k, (r, _) in picked.items()}},
                                          ensure_ascii=False, indent=1), encoding="utf-8")
n_files = sum(len(x["items"]) for x in pieces)
print(f"ได้ {len(pieces)} ข่าว · {n_files} ไฟล์ (เช็ก sha ครบ) · น่าทำ {sum(key.values())} · ไม่ทำ {len(key) - sum(key.values())}")
print("จากรอบ:", {r: sum(1 for x in picked.values() if x[0] == r) for r in ROUNDS})
