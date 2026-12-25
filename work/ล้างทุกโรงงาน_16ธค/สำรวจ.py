from pymongo import MongoClient
c=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true",tz_aware=True);a=c.anvil
g={}
import json,urllib.request
for x in json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/projects/overview",timeout=60))["groups"]:
    for n in x["projects"]: g[n]=x["name"]
tot={}
for d in sorted(a.factory_dbs.find({"deleted_at":{"$exists":False}}),key=lambda d:(g.get(d["name"],"~ไม่มีกลุ่ม"),d["name"])):
    f=c[d["db"]]; s=c[d["db"]].command("dbstats"); n=d["name"]
    js={x["_id"]:x["n"] for x in f.jobs.aggregate([{"$group":{"_id":"$status","n":{"$sum":1}}}])}
    pk={("ปลายทาง/พัก" if x["_id"]["s"] else "กลางทาง"):x["n"] for x in f.packets.aggregate([{"$match":{"deleted":{"$ne":True}}},{"$group":{"_id":{"s":{"$ifNull":["$sink",False]}},"n":{"$sum":1}}}])}
    ib={x["_id"]:x["n"] for x in a.factory_inbox.aggregate([{"$match":{"flow":n}},{"$group":{"_id":"$status","n":{"$sum":1}}}])}
    last=f.runs.find_one({},sort=[("created_at",-1)])
    print(f"[{g.get(n,'-')[:26]}] {n} {d['_id']} · {s['storageSize']/1e6:.0f}+{s['indexSize']/1e6:.0f}MB · รอบ {f.runs.count_documents({})} ล่าสุด {str(last['created_at'])[:10] if last else '-'} · งาน {js} · ชิ้น {pk} · เกตถือ {f.gate_held.count_documents({})} คู่ {f.join_buffers.count_documents({})} รายชื่อ {f.claim_lists.count_documents({})} · ช่องรับ {ib}")
print("ช่องรับที่โรงงานไม่อยู่แล้ว",list(a.factory_inbox.aggregate([{"$match":{"flow":{"$nin":list(a.factory_dbs.distinct('name',{'deleted_at':{'$exists':False}}))}}},{"$group":{"_id":{"f":"$flow","s":"$status"},"n":{"$sum":1}}}])))
for k in sorted(a.list_collection_names()):
    s=a.command("collstats",k); 
    if s["storageSize"]>2e6: print(k,s["count"],f"{s['storageSize']/1e6:.0f}MB data {s['size']/1e6:.0f}")
print([ (n,round(x["sizeOnDisk"]/1e6)) for x in c.list_databases() if (n:=x["name"]) and x["sizeOnDisk"]>3e7])
