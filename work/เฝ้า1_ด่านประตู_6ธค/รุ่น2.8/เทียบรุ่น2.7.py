"""รุ่น 2.8 ต้องให้ผลเท่ารุ่น 2.7 เมื่อข่าวไม่ตรงชนิดใหม่ (12 ธ.ค. 2569 · 0 token · ไม่เรียก AI)

เอาคำตอบ AI จริงของกล่อง 4.1ข ที่ฐานข้อมูลแล็บเก็บไว้ (log ของงาน) มาให้กติกาทั้งสองรุ่นตัดสินใหม่บนโฟลเดอร์งานเดียวกัน:
  - รอบ v27-1 v27-2 v27-3 ของชุด 147 และรอบชุด 1 (ข่าวใหม่ 10 ธ.ค.)
  - รุ่น 2.7: คำตอบเดิมทุกตัวอักษร
  - รุ่น 2.8: คำตอบเดิม ลบคำถามเดิม 2 ข้อ แล้วเติมช่องใหม่แบบ "ไม่เปลี่ยนผล":
      ชนิดเดิมที่ AI ตอบว่าเป็นเรื่องหลัก → ชนิดตามนโยบายที่ตรงกัน (ขั้น ทำแล้ว) · นอกนั้น → ไม่ตรงชนิดไหน
  - ต้องได้ บัตรคิว คิว เหตุผล และ ผลกระทบ เท่ากันทุกงาน
Note ลำดับเทรนด์ใช้ฉบับปัจจุบันของแล็บกับทั้งสองรุ่น (เทียบรุ่นกับรุ่น ไม่ได้เทียบกับผลในฐานข้อมูล)

รัน: cd work/เฝ้า1_ด่านประตู_6ธค/รุ่น2.8 && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe เทียบรุ่น2.7.py
"""
import gzip
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
W1 = H.parent
sys.path.insert(0, str(W1.parents[0] / "v2" / "A_คัดข่าว" / "ทดสอบ"))
from ทดสอบ_2โต๊ะ import Job  # noqa: E402  โฟลเดอร์งานแบบ worker จริง

OLD = W1 / "แช่แข็ง_v2.7" / "4.1ข News Value" / "ด่านประตู.rules.py"
NEW = W1 / "ใหม่" / "4.1ข News Value" / "ด่านประตู.rules.py"
PORTS = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง", "พักงาน"]
LAB = "แล็บผัง เฝ้า 1"
LEGACY = {"กฎหรือบทลงโทษตลาดหุ้นไทย": "ก.ล.ต. หรือตลาดหลักทรัพย์ไทยลงโทษ ออกกฎ หรือเปิดรับฟังร่างเกณฑ์", "บริษัทเทคระดับโลก": "บริษัทเทคระดับโลก"}
ROUNDS = {r: (W1 / "แล็บ" / "ชุด147" / f"รอบ{r}" / "run.txt").read_text(encoding="utf-8").strip().split()[0] for r in ("v27-1", "v27-2", "v27-3")}
ROUNDS["ชุด1"] = (W1.parents[0] / "เฝ้า3_ต้นไม้_8ธค" / "พิสูจน์ข่าวใหม่" / "ชุด1" / "เฝ้า1" / "run.txt").read_text(encoding="utf-8").strip()

c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": LAB})["db"]]
API = "http://127.0.0.1:8790"
notes = {n["name"]: n["text"] for n in json.load(urllib.request.urlopen(f"{API}/api/flows/{urllib.parse.quote(LAB)}/notes"))["notes"]}
TREND = notes["ลำดับเทรนด์"]
_blob = {}


def blob(sha: str) -> bytes:
    if sha not in _blob:
        b = urllib.request.urlopen(f"{API}/api/blobs/{sha}", timeout=60).read()
        b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
        assert hashlib.sha256(b).hexdigest() == sha
        _blob[sha] = b
    return _blob[sha]


def answer_of(job: dict) -> dict | None:
    """คำตอบสุดท้ายของ AI ใน log งาน (บรรทัด JSON ที่ขึ้นต้นด้วย {"record" ตัวท้ายสุด)"""
    logs = [x for x in (job.get("logs") or []) if x.get("ok")]
    if not logs:
        return None
    text = blob(logs[-1]["sha256"]).decode("utf-8", "replace")
    lines = text.splitlines()
    dec = json.JSONDecoder()
    for i in reversed([n for n, ln in enumerate(lines) if ln.startswith('{"record"')]):
        try:  # คำตอบอาจยาวหลายบรรทัด · อ่าน JSON ตัวแรกจากบรรทัดนี้
            return dec.raw_decode("\n".join(lines[i:]))[0]
        except ValueError:
            continue
    return None


def to_v28(a: dict, title: str) -> dict:
    rec = dict(a["record"])
    ptype, quote = "ไม่ตรงชนิดไหน", ""
    for k, t in LEGACY.items():
        v = rec.pop(k, None) or {}
        if v.get("มี") and v.get("เป็นเรื่องหลักของข่าว") and ptype == "ไม่ตรงชนิดไหน":
            ptype, quote = t, v.get("ยกคำ") or ""
    rec.update({"เรื่องหลัก": {"ยกคำ": quote or title, "ขั้น": "ทำแล้วหรือประกาศผลแล้ว"}, "ชนิดตามนโยบาย": ptype,
                "ยกคำชนิด": quote, "วงเงิน": {"มี": False, "ยกคำ": ""}, "สินทรัพย์หลักคือทองคำ": False})
    return {"record": rec, "port": a.get("port", "คิวรอ")}


def card(rules: Path, files: dict, ans: dict) -> dict:
    j = Job(rules, PORTS, files, {"ลำดับเทรนด์": (TREND, False)})
    try:
        r = j.run("after", ans)
        if r.get("error"):
            return {"error": r["error"][:200]}
        made, data = j.deliver(r)
        rec = json.loads(next(v for k, v in made.items() if k.startswith("_คัดข่าว-")))
        return {"port": r["port"], "บัตรคิว": rec["บัตรคิว"], "คิว": rec["คิว"], "เหตุผล": rec["เหตุผลบัตรคิว"],
                "ผลกระทบ": rec["News Value"]["ผลกระทบ"]["มี"],
                "เก็บ": sorted(k for k, v in rec["News Value"]["ผลกระทบ"]["ชนิดที่เก็บ"].items() if v["มี"] and v["เป็นเรื่องหลักของข่าว"])}
    finally:
        j.close()


def task(rnd: str, job: dict):
    ans = answer_of(job)
    if ans is None:
        return rnd, job["_id"], "ไม่มีคำตอบ", None, None
    pid = next(iter(next(iter((job.get("inputs") or {}).values()), [])), None)
    p = db.packets.find_one({"_id": pid}, {"items": 1, "data": 1})
    files = {it["name"].split("/")[-1]: blob(it["sha256"]) for it in p["items"]}
    files["_data-1b.json" if "_data-1.json" in files else "_data-1.json"] = json.dumps(
        {"folder": p["data"].get("folder"), "values": p["data"].get("values")}, ensure_ascii=False).encode("utf-8")
    title = (p["data"].get("values") or {}).get("title") or ""
    return rnd, p["data"].get("folder"), "", card(OLD, files, ans), card(NEW, files, to_v28(ans, title))


jobs = [(rnd, j) for rnd, rid in ROUNDS.items() for j in db.jobs.find({"run_id": rid, "box": "b_v2w1_41b", "status": "DONE"})]
print(f"งาน 4.1ข ที่จะเทียบ {len(jobs)} งาน ({dict(Counter(r for r, _ in jobs))})")
with ThreadPoolExecutor(12) as ex:
    res = list(ex.map(lambda x: task(*x), jobs))
same, diff, skip = 0, [], []
for rnd, k, why, a, b in res:
    if why:
        skip.append((rnd, k, why))
    elif a == b:
        same += 1
    else:
        diff.append((rnd, k, a, b))
print(f"ตรงกัน {same} · ต่างกัน {len(diff)} · ข้าม {len(skip)}")
for d in diff[:20]:
    print("ต่าง", json.dumps(d, ensure_ascii=False)[:600])
for s in skip[:10]:
    print("ข้าม", s)
(H / "เทียบรุ่น2.7.out.json").write_text(json.dumps({"ตรงกัน": same, "ต่าง": diff, "ข้าม": skip}, ensure_ascii=False, indent=1), encoding="utf-8")
