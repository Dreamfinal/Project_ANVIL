import json,collections,sys
from pathlib import Path
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument
from pymongo import MongoClient
from anvil import blobs
from anvil.stock import PARKED
c=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true",tz_aware=True);a=c.anvil
RUN={"runs","jobs","packets","join_buffers","gate_held","gate_timers","gate_seen","series_locks","series_done","receipts","box_counters","memory_hits","claim_lists","stock_log"}
raw=CodecOptions(document_class=RawBSONDocument)
size={d["filename"]:d.get("length") or 0 for d in a[blobs.FILES].find({}, {"filename":1,"length":1})};known=set(size)
reg=json.loads(Path("../data/projects.json").read_text(encoding="utf8"))["projects"]
keep=set();go=set();per={}
for d in a.factory_dbs.find({"deleted_at":{"$exists":False}}):
    n=d["name"];f=c[d["db"]];dev=n.endswith(" Dev");mine=set()
    for k in f.list_collection_names():
        if k.startswith("system."):continue
        t=mine if (k in RUN and not dev) else keep
        for x in f.get_collection(k,codec_options=raw).find({},batch_size=500): blobs._shas_in(x.raw,known,t)
    go|=mine;per[n]=mine
    if dev: continue
    lab={}
    p=Path(reg.get(n,{}).get("path","x"))/"ผัง.anvil.json"
    if p.exists():
        for x in json.loads(p.read_text(encoding="utf8"))["nodes"]: lab[x["id"]]=(x.get("label"),(x.get("gate") or {}).get("type") or "กล่อง")
    r=collections.Counter()
    for x in f.packets.find({**PARKED,"sink":True},{"sink_port":1}): 
        q=str(x.get("sink_port") or "?"); b,_,o=q.partition(":"); l=lab.get(b,("(ไม่มีในผังแล้ว)","?")); r[f"{l[1]}|{l[0]}:{o}"]+=1
    if r or f.gate_held.count_documents({}): print("==",n,sum(r.values()),"เกตถือ",f.gate_held.count_documents({}));[print("    ",m,k) for k,m in r.most_common(14)]
devs=[d["name"] for d in a.factory_dbs.find({"name":{"$regex":" Dev$"},"deleted_at":{"$exists":False}})]
ibk={"$or":[{"flow":{"$in":devs}},{"from.flow":{"$in":devs}}]}
print("inbox เก็บ (เกี่ยวกับ Dev)",a.factory_inbox.count_documents(ibk),"ลบได้",a.factory_inbox.count_documents({"$nor":[ibk]}))
for k in a.list_collection_names():
    if k.startswith("blobs.") or k.startswith("system."):continue
    for x in a.get_collection(k,codec_options=raw).find({},batch_size=500):
        t=keep
        if k=="factory_inbox":
            fr=x.get("from"); 
            if not (x["flow"] in devs or (fr and fr.get("flow") in devs)): t=go
        blobs._shas_in(x.raw,known,t)
places=[Path("../data/flows")]+[Path(e["path"]) for e in reg.values() if isinstance(e,dict) and e.get("path")]
for p in places:
    for q in (p.rglob("*") if p.exists() else []):
        if q.is_file() and q.suffix in(".json",) : blobs._shas_in(q.read_bytes(),known,keep)
        
free=go-keep
mb=lambda s:round(sum(size[x] for x in s)/1e6)
print("ไฟล์ทั้งหมด",len(known),mb(known),"MB · ของงานที่จะลบ",len(go),mb(go),"· หลุดจริง",len(free),mb(free),"· ไม่มีใครใช้อยู่แล้ว",len(known-go-keep),mb(known-go-keep),"· เหลือ",len(keep),mb(keep))
for n,s in sorted(per.items(),key=lambda z:-mb(z[1]-keep))[:8]: print("  ",n,mb(s-keep),"MB")
