import json,urllib.request,urllib.parse,sys
from pymongo import MongoClient
import gridfs
m=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true");d=m.anvil;b=gridfs.GridFSBucket(d,"blobs")
for n in("เฝ้า 2 ตั้งประเด็น Dev","เฝ้า 3 เจาะข้อมูล Dev","เฝ้า 4 เขียน Dev"):
    f=json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/flows/"+urllib.parse.quote(n)))
    for x in f["nodes"]:
        ex=x.get("executor") or {}
        T=[("guide",ex.get("agents_md") or "")]
        for s in (ex.get("scripts") or [])+([ex["form"]["rules"]] if ex.get("form") else []):
            r=d["blobs.files"].find_one({"filename":s["sha256"]}); 
            if r and s["name"].endswith(".py"): T.append((s["name"],b.open_download_stream(r["_id"]).read().decode("utf8","replace")))
        for nm,t in T:
            h=[(i+1,l.strip()[:170]) for i,l in enumerate(t.splitlines()) if "ใบคะแนนข่าว" in l or "_ป้ายข่าว" in l]
            if h: print(n[:6],x["label"],"|",nm,len(h),h[:3])
print("presets",[(p.get("name"),(p.get("settings")or{}).get("from") or (p.get("settings")or{}).get("group")) for p in d.run_presets.find({"$or":[{"flow":"เฝ้า 1 เฝ้าคู่แข่ง Dev"},{"factory":"เฝ้า 1 เฝ้าคู่แข่ง Dev"}]})], d.run_presets.find_one() and list(d.run_presets.find_one()))
