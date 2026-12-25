"""Ruler: what the lab line made, per news and per box (time, tokens, where it stopped), and the judge's verdicts."""
import json, sys, urllib.request
from collections import Counter, defaultdict
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
reg = {d["name"]: d["db"] for d in c["anvil"].factory_dbs.find({"name": {"$regex": "^แล็บไม้บรรทัด"}})}

def blob(sha):
    return urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read().decode("utf-8", "replace")

def news_id(p):
    for it in p.get("items") or []:
        n = it["name"].split("/")[-1]
        if n.startswith("ข่าวต้นทาง-"):
            return n[len("ข่าวต้นทาง-"):-3]
    return (p.get("data") or {}).get("folder") or "?"

per_box = defaultdict(lambda: {"jobs": 0, "done": 0, "failed": 0, "tokens": 0, "sec": 0.0})
for name, dbn in sorted(reg.items()):
    db = c[dbn]
    for j in db.jobs.find({}, {"box": 1, "status": 1, "metrics": 1}):
        b = per_box[(name[-6:], j["box"])]
        b["jobs"] += 1
        b["done"] += j["status"] == "DONE"
        b["failed"] += j["status"] in ("FAILED", "DEAD")
        m = j.get("metrics") or {}
        b["tokens"] += int(m.get("tokens") or 0)
        b["sec"] += float(m.get("seconds") or 0)
print("== per box")
for (f, box), b in sorted(per_box.items()):
    print(f"  {f} {box:<26} jobs {b['jobs']:>3} done {b['done']:>3} fail {b['failed']:>2}  tokens {b['tokens']:>9,}  min {b['sec']/60:6.1f}")
print("  total tokens", f"{sum(b['tokens'] for b in per_box.values()):,}")
print("== where each news ended")
ends = defaultdict(list)
for name, dbn in sorted(reg.items()):
    db = c[dbn]
    for p in db.packets.find({"sink": True, "deleted": {"$ne": True}}, {"items": 1, "data": 1, "sink_port": 1}):
        ends[news_id(p)].append(f"{name[-6:]}:{p['sink_port']}")
for k, v in sorted(ends.items()):
    print(" ", k, Counter(v))
print("== judge")
db3 = c[reg["แล็บไม้บรรทัด เฝ้า 3"]]
rows = []
for p in db3.packets.find({"sink": True, "sink_port": "t_ruler_judged:out", "deleted": {"$ne": True}}):
    for it in p.get("items") or []:
        if it["name"].split("/")[-1].startswith("ruler-") and it["name"].endswith(".json"):
            try:
                rows.append(json.loads(blob(it["sha256"])))
            except Exception as e:
                print("  bad json", it["name"], e)
for r in rows:
    l1 = Counter(v.get("ผล") for v in (r.get("ชั้น1") or {}).values())
    l2 = Counter(v.get("ผล") for v in (r.get("ชั้น2") or {}).values())
    print(f"  {r.get('รหัสข่าว')}: รวม {r.get('คะแนนรวม')}/10 · {r.get('ส่งให้นักเขียนไหม')} · ชั้น1 {dict(l1)} · ชั้น2 {dict(l2)} · "
          f"ข้อเทียบ {len(r.get('ชั้น3') or [])} · ผู้อ่าน {(r.get('ผู้อ่านได้อะไร') or {}).get('คะแนน')}/3 · ทางเงิน {len(r.get('ทางเงิน') or [])} · "
          f"แก่น {(r.get('แก่นกับลำต้น') or {}).get('ผล')}")
json.dump(rows, open("judge_rows.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
