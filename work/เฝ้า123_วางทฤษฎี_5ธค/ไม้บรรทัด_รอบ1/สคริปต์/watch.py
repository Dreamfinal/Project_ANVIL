import json, sys, time
from collections import Counter
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
reg = {d["name"]: d["db"] for d in c["anvil"].factory_dbs.find({"name": {"$regex": "^แล็บไม้บรรทัด"}})}
last = None
idle = 0
while True:
    parts, active = [], 0
    for name in sorted(reg):
        db = c[reg[name]]
        cnt = Counter((j["box"].replace("b_v2w", ""), j["status"]) for j in db.jobs.find({}, {"box": 1, "status": 1}))
        active += sum(v for (b, s), v in cnt.items() if s in ("READY", "CLAIMED", "HELD"))
        sinks = Counter(p.get("sink_port", "").split(":")[0] for p in db.packets.find({"sink": True, "deleted": {"$ne": True}}, {"sink_port": 1}))
        parts.append(name[-6:] + " " + " ".join(f"{b}:{s[:2]}{v}" for (b, s), v in sorted(cnt.items())) + " | sink " + " ".join(f"{k}:{v}" for k, v in sinks.items()))
    line = " ‖ ".join(parts)
    if line != last:
        print(time.strftime("%H:%M"), line, flush=True)
        last = line
    if any(s in line for s in ("FA",)) and "FA" in line:
        pass
    idle = idle + 1 if active == 0 else 0
    if idle >= 20:  # nothing going for ~10 minutes
        print("IDLE: nothing waiting or running", flush=True)
        break
    time.sleep(30)
