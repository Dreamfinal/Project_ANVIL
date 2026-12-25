import json,collections
from pathlib import Path
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument
from pymongo import MongoClient
from anvil import blobs
from anvil.stock import PARKED
c=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true",tz_aware=True);a=c.anvil
f=c.anvil_f_2b9e62c4
P=json.loads(Path("../data/projects.json").read_text(encoding="utf8"))["projects"]["เฝ้า 4 เขียน"]["path"]+"/ผัง.anvil.json"
fl=json.loads(Path(P).read_text(encoding="utf8"));lab={x["id"]:x for x in fl["nodes"]}
for x in fl["nodes"]:
    if "พี่อรรถ" in str(x.get("label")):
        print("กล่อง",x["id"],x["label"],str(x.get("detail"))[:200],[o for o in x.get("outputs",[])],"ต่อไป",[ (e.get("to") or e.get("target")) for e in fl["edges"] if x["id"] in json.dumps(e.get("from") or e.get("source"))])
q={**PARKED,"sink":True}
for p in ("p_musmdn288","p_2yvehm3df","p_n2dbmi4xg"):
    r=list(f.packets.find({**q,"sink_port":{"$regex":p}},{"created_at":1,"items":1,"data":1,"trace":1}).sort("created_at",1))
    print(p,len(r),r and (str(r[0]["created_at"])[:16],str(r[-1]["created_at"])[:16]),"เรื่องไม่ซ้ำ",len({x.get("trace") for x in r}));print("   ",json.dumps(r[-1],ensure_ascii=False,default=str)[:700])
for h in f.gate_held.find(): print("เกตถือ",lab.get(h.get("gate"),{}).get("label"),json.dumps(h,ensure_ascii=False,default=str)[:350])
size={d["filename"]:d.get("length") or 0 for d in a[blobs.FILES].find({}, {"filename":1,"length":1})};known=set(size)
raw=CodecOptions(document_class=RawBSONDocument);src={}
def add(k,b): blobs._shas_in(b,known,src.setdefault(k,set()))
RUN={"runs","jobs","packets","join_buffers","gate_held","gate_timers","gate_seen","series_locks","series_done","receipts","box_counters","memory_hits","claim_lists","stock_log"}
for d in a.factory_dbs.find({"deleted_at":{"$exists":False}}):
    dev=d["name"].endswith(" Dev")
    for k in c[d["db"]].list_collection_names():
        if k.startswith("system.") or (k in RUN and not dev): continue
        for x in c[d["db"]].get_collection(k,codec_options=raw).find({},batch_size=500): add(("Dev งาน" if k in RUN else k+(" Dev" if dev else "")),x.raw)
devs=[d["name"] for d in a.factory_dbs.find({"name":{"$regex":" Dev$"}})]
for k in a.list_collection_names():
    if k.startswith(("blobs.","system.")):continue
    for x in a.get_collection(k,codec_options=raw).find({},batch_size=500):
        if k=="factory_inbox":
            fr=x.get("from")
            if not(x["flow"] in devs or (fr and fr.get("flow") in devs)):continue
        add("กลาง:"+k,x.raw)
reg=json.loads(Path("../data/projects.json").read_text(encoding="utf8"))["projects"]
for e in reg.values():
    q=Path(e["path"])/"ผัง.anvil.json"
    if q.exists(): add("ผังบนดิสก์",q.read_bytes())
for q in Path("../data/flows").glob("*.json"): add("data/flows",q.read_bytes())
allk=set().union(*src.values());mb=lambda s:round(sum(size[x] for x in s)/1e6)
cnt=collections.Counter(x for s in src.values() for x in s)
for k,s in sorted(src.items(),key=lambda z:-mb(z[1])): print(f"{k}: {len(s)} ไฟล์ {mb(s)} MB · ใช้ที่เดียว {mb({x for x in s if cnt[x]==1})} MB")
print("รวมที่เหลือ",len(allk),mb(allk)); print("💾 จุด",[(d["name"],c[d["db"]].edit_points.count_documents({}),c[d["db"]].edit_points.count_documents({"slot":{"$exists":True}})) for d in a.factory_dbs.find({"deleted_at":{"$exists":False}}) if c[d["db"]].edit_points.estimated_document_count()])
