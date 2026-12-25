"""Send the packs already in ผลไม้บรรทัด (made before the judge was added) to the judge: a run of the lab เฝ้า 3 that
starts at the judge box. The run asks for Luna high: the judge's 🔒 Terra lock must win (checked after, in the job)."""
import json, sys, urllib.request, urllib.parse
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
L3 = "แล็บไม้บรรทัด เฝ้า 3"
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": L3})["db"]]
judged = set()
for p in db.packets.find({"sink": True, "sink_port": "t_ruler_judged:out"}):
    for it in p.get("items") or []:
        if it["name"].split("/")[-1].startswith("ruler-"):
            judged.add(it["name"].split("ruler-")[1][:10])
inputs = []
for p in db.packets.find({"sink": True, "sink_port": "t_v2_send_w3:out", "deleted": {"$ne": True}}):
    nid = next((it["name"].split("ข่าวต้นทาง-")[1][:10] for it in p["items"] if "ข่าวต้นทาง-" in it["name"]), None)
    if nid in judged:
        continue
    inputs.append({"box": "b_ruler_judge", "port": "in", "items": [{"name": it["name"], "sha256": it["sha256"], "size": it["size"]} for it in p["items"]],
                   "data": p.get("data")})
    print("to judge:", nid, len(p["items"]), "files")
if not inputs or "--go" not in sys.argv:
    sys.exit("nothing sent (add --go)")
body = {"flow": L3, "inputs": inputs, "ai": {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}}
req = urllib.request.Request("http://127.0.0.1:8790/api/runs", data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req, timeout=120).read()))
