import pickle,json,zipfile,re
from collections import Counter,defaultdict
J,P,R=pickle.load(open("bk2/1af28754.pkl","rb"))
z=zipfile.ZipFile("C:/Users/win11/Desktop/ANVIL/data/backups/anvil-auto-20261219-002133.zip")
names=z.namelist(); bl=[n for n in names if "blob" in n][:3]; print(len(names),bl)
PK={p["_id"]:p for p in P}
# ผลต่องาน
byjob=defaultdict(list)
for p in P:
    o=p["origin"]
    if o.get("job"): byjob[o["job"]].append(p)
print(Counter(len(v) for v in byjob.values()))
for v in byjob.values():
    if len(v)>1: print([ (p["origin"]["port"],p.get("sink"),p.get("sink_port"),p.get("to"),p.get("status")) for p in v]); break
print({a:str(b)[:700] for a,b in P[1500].items()})
V=[json.loads(l) for l in open("bk2/1af28754_flow_versions.jsonl",encoding="utf8")]
print(V[-1].keys())
dev=json.load(open("f2/flow_now.json",encoding="utf8"))
def sh(f): 
    o={}
    for n in f["nodes"]:
        e=n.get("executor") or {}
        if e.get("form"): o[n["id"]]=(e["form"]["rules"]["sha256"][:8],e["form"]["schema"]["sha256"][:8],hash(e.get("agents_md"))%10**8,n["label"])
        elif e.get("scripts"): o[n["id"]]=(e["scripts"][0]["sha256"][:8],"","",n["label"])
    return o
print("DEV",sh(dev))
last=None
for v in V:
    f=v.get("flow") or v.get("doc") or v.get("definition") or v
    if "nodes" not in f: print(str(v)[:300]); break
    s=sh(f)
    if s!=last: print(v["_id"],v.get("created_at"),{k:x[:3] for k,x in s.items() if not last or last.get(k)!=x})
    last=s
