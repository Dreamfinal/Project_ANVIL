import collections
from pymongo import MongoClient
from anvil.stock import PARKED
c=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true",tz_aware=True);a=c.anvil
f=c.anvil_f_2b9e62c4; w=c.anvil_f_f54679a7
posted=set(w.packets.distinct("trace"))|set(a.factory_inbox.distinct("trace",{"flow":"โรงงานอัพขึ้นเว็บ WCB"}))
to5=set()
print("inbox keys",list(a.factory_inbox.find_one({"flow":"เฝ้า 5 รูป-แปล"})))
for x in a.factory_inbox.find({"flow":{"$regex":"^เฝ้า 5"}},{"trace":1,"traces":1}): to5|={x.get("trace"),*(x.get("traces") or [])}
for k in ("p_musmdn288","p_2yvehm3df","p_n2dbmi4xg"):
    t=collections.Counter(); days=collections.Counter()
    for x in f.packets.find({**PARKED,"sink":True,"sink_port":{"$regex":k}},{"trace":1,"traces":1,"created_at":1}):
        T={x.get("trace"),*(x.get("traces") or [])}-{None}; s="ขึ้นเว็บแล้ว" if T&posted else "ส่งเฝ้า 5 แล้ว" if T&to5 else "ยังไม่พบว่าขึ้นเว็บ"
        t[s]+=1; days[str(x["created_at"])[:10]]+=1
    print(k,dict(t),dict(days))
for h in f.gate_held.find(): print("เกตถือ",str(h["at"])[:10],"ขึ้นเว็บ",h["trace"] in posted,"ส่งเฝ้า5",h["trace"] in to5)
S=collections.Counter();bk=collections.Counter()
for d in a.factory_dbs.find({"deleted_at":{"$exists":False}}):
    if d["name"].endswith(" Dev"):continue
    q=c[d["db"]]
    for k in ("runs","jobs","packets","claim_lists","gate_held","receipts","gate_seen","memory_hits","series_done","series_locks","join_buffers","gate_timers"): S[k]+=q[k].count_documents({})
    v=q.flow_versions.find_one({},sort=[("created_at",-1)]) or {}
    live={g for g,s in ((v.get("compiled") or {}).get("gates") or {}).items() if s.get("type")=="backup"}
    S["active"]+=q.jobs.count_documents({"status":{"$in":["READY","CLAIMED"]}})
    S["parked"]+=q.packets.count_documents({**PARKED,"sink":True})
print(dict(S)); print("รายชื่อค้าง เฝ้า 1 old",[ (x["_id"],len(x["items"])) for x in c.anvil_f_06852e59.claim_lists.find()])
for x in a.factory_inbox.find({"status":"waiting"},{"flow":1,"at":1,"from":1}): 
    if not x["flow"].endswith(" Dev"): print("รอ",x["flow"],str(x["at"])[:10],(x.get("from") or {}).get("flow"))
print("Dev รับมาจาก",list(a.factory_inbox.aggregate([{"$match":{"flow":{"$regex":" Dev$"}}},{"$group":{"_id":{"to":"$flow","from":"$from.flow","s":"$status"},"n":{"$sum":1}}}])))
