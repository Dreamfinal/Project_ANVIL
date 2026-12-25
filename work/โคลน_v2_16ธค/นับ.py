import json, re, urllib.parse, urllib.request
from pymongo import MongoClient
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True); a = c.anvil
def call(p): return json.load(urllib.request.urlopen("http://127.0.0.1:8790" + p, timeout=120))
reg = {d["name"]: d for d in a.factory_dbs.find({"deleted_at": {"$exists": False}})}
for n in sorted(x for x in reg if x.startswith("เฝ้า") and x.endswith((" v2", " Dev"))):
    d = c[reg[n]["db"]]
    print("==", n, reg[n]["_id"], "off" if reg[n].get("off") else "on", "· วิ่งอยู่", [(r.get("by"), r.get("run_id")) for r in call(f"/api/flows/{urllib.parse.quote(n)}/going")["runs"]])
    print("   ", {k: m for k in sorted(d.list_collection_names()) if (m := d[k].count_documents({})) and k not in ("about", "agents")})
    print("    ช่องรับ", {s: a.factory_inbox.count_documents({"flow": n, "status": s}) for s in a.factory_inbox.distinct("status", {"flow": n})}, "· runs", [(r["_id"][-6:], str(r["created_at"])[:16], r.get("member")) for r in d.runs.find().sort("created_at", -1).limit(4)])
for b in a.memory_buckets.find({"_id": {"$regex": "^โรงงาน v2 · "}}): print(b["_id"], a.memory_entries.count_documents({"bucket": b["_id"]}))
