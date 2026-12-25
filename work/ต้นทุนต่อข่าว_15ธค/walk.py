# Read-only: walk back from each packet that เฝ้า 5 sent to WCB, through jobs' inputs and factory hand-offs.
import json, sys
from collections import defaultdict
from pymongo import MongoClient
c = MongoClient("mongodb://localhost:27027", directConnection=True)
cen = c["anvil"]
name2db = {f["name"]: c[f["db"]] for f in cen.factory_dbs.find({"deleted_at": {"$exists": False}})}
db2name = {v.name: k for k, v in name2db.items()}
W5 = name2db["เฝ้า 5 รูป-แปล"]; WCB = name2db["โรงงานอัพขึ้นเว็บ WCB"]

pk_cache, job_cache, nout_cache = {}, {}, {}
def pk(d, pid):
    k = (d.name, pid)
    if k not in pk_cache: pk_cache[k] = d.packets.find_one({"_id": pid}, {"origin": 1, "trace": 1, "run_id": 1, "created_at": 1, "data": 1, "items.name": 1})
    return pk_cache[k]
def job(d, jid):
    k = (d.name, jid)
    if k not in job_cache: job_cache[k] = d.jobs.find_one({"_id": jid}, {"box": 1, "inputs": 1, "took": 1, "metrics": 1, "wasted": 1, "run_id": 1, "trace": 1, "created_at": 1, "finished_at": 1, "status": 1, "attempt": 1})
    return job_cache[k]
def nout(d, jid):
    k = (d.name, jid)
    if k not in nout_cache: nout_cache[k] = d.packets.count_documents({"origin.job": jid})
    return nout_cache[k]

def walk(d, pid, jobs, roots, missing, seen):
    if (d.name, pid) in seen: return
    seen.add((d.name, pid))
    p = pk(d, pid)
    if p is None: missing.append((db2name[d.name], pid)); return
    o = p.get("origin") or {}
    if o.get("job"):
        j = job(d, o["job"])
        if j is None: missing.append((db2name[d.name], "job " + o["job"])); return
        jobs[(d.name, j["_id"])] = j
        for lst in (j.get("inputs") or {}).values():
            for q in lst: walk(d, q, jobs, roots, missing, seen)
    elif o.get("from"):
        od = name2db.get(o["from"]["flow"])
        if od is None: missing.append(("flow?", o["from"]["flow"])); return
        walk(od, o["from"]["packet"], jobs, roots, missing, seen)
    elif o.get("packet"):
        walk(d, o["packet"], jobs, roots, missing, seen)
    else:
        roots.append((db2name[d.name], pid, p.get("created_at")))

out = []
for p in WCB.packets.find({"origin.from.flow": "เฝ้า 5 รูป-แปล"}).sort("created_at", 1):
    jobs, roots, missing = {}, [], []
    walk(W5, p["origin"]["from"]["packet"], jobs, roots, missing, set())
    out.append({"wcb_pk": p["_id"], "at": p["created_at"], "folder": (p.get("data") or {}).get("folder"),
                "jobs": [(k[0], k[1]) for k in jobs], "roots": roots, "missing": missing})
    print(p["created_at"], (p.get("data") or {}).get("folder"), "jobs", len(jobs), "roots", [(r[0], str(r[2])[:16]) for r in roots], "missing", missing[:3])
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, default=str)
