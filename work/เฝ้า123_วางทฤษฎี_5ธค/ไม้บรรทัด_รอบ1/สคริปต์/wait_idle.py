import sys, time
from pymongo import MongoClient
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
reg = {d["name"]: d["db"] for d in c["anvil"].factory_dbs.find({"name": {"$regex": "^แล็บไม้บรรทัด"}})}
end = time.time() + float(sys.argv[1]) * 60
quiet = 0
while time.time() < end:
    n = sum(c[v].jobs.count_documents({"status": {"$in": ["READY", "CLAIMED", "HELD"]}}) for v in reg.values())
    quiet = quiet + 1 if n == 0 else 0
    if quiet >= 3:  # 30 s with nothing waiting or running (a piece between two factories is caught)
        print("idle"); break
    time.sleep(10)
else:
    print("still going", n)
