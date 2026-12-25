# full structure + per-port packet counts, only for nodes with activity
from pymongo import MongoClient
from collections import Counter,defaultdict
import sys
c=MongoClient("mongodb://localhost:27027",directConnection=True);cen=c.anvil
want=sys.argv[1]
f=cen.factory_dbs.find_one({"deleted_at":{"$exists":False},"name":want})
d=c[f["db"]]
fl=d.flow_versions.find_one(sort=[("created_at",-1)])["flow"]
N={n["id"]:n for n in fl["nodes"]}
pname={}
for n in fl["nodes"]:
    for p in (n.get("inputs")or[])+(n.get("outputs")or[]): pname[(n["id"],p["id"])]=p.get("name")
jc=defaultdict(Counter); jtr=defaultdict(set)
for j in d.jobs.find({},{"box":1,"status":1,"trace":1}): jc[j["box"]][j["status"]]+=1; jtr[j["box"]].add(j["trace"])
pc=Counter(); pt=defaultdict(set); other=Counter(); sent=Counter()
for p in d.packets.find({},{"origin":1,"trace":1,"sent_to":1,"held":1,"at":1}):
    o=p.get("origin")or{}
    if o.get("box"): pc[(o["box"],o.get("port"))]+=1; pt[(o["box"],o.get("port"))].add(p["trace"])
    else: other[str({k:(v if k!="from" else v.get("flow")) for k,v in o.items() if k in("from","input","gate","node")})]+=1
    if p.get("sent_to"): sent[p["sent_to"].get("flow")]+=1
print("other origins",other.most_common(8),"sent",sent)
edges=defaultdict(list)
for e in fl["edges"]:
    edges[(e.get("from",{}).get("node") if isinstance(e.get("from"),dict) else e.get("source"),e.get("from",{}).get("port") if isinstance(e.get("from"),dict) else e.get("sourceHandle"))].append(e)
print("edge ex",fl["edges"][0])
for n in fl["nodes"]:
    if n["kind"]=="group": continue
    act=bool(jc.get(n["id"]))
    if not act and n["kind"]!="gate" : continue
    g=N.get(n.get("parent"),{}).get("label","")
    ex={k:v for k,v in n.items() if k not in("inputs","outputs","x","y","w","h","id","label","parent","kind","detail","agent","prompt")}
    print(f'\n[{n["id"]}] {g} > {n["label"]} ({n["kind"]}) jobs={dict(jc.get(n["id"],{}))} traces={len(jtr.get(n["id"],()))}', str(ex)[:260] if n["kind"]=="gate" else "")
    for p in n.get("outputs") or []:
        k=(n["id"],p["id"]); print(f'     -> {p.get("name")} : {pc[k]} ชิ้น {len(pt[k])} trace')
