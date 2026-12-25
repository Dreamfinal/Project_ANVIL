import json,sys,os,hashlib
from pymongo import MongoClient
import gridfs
S=sys.argv[1];f=json.load(open(S+"/f1dev.json",encoding="utf8"))
c=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true");d=c.anvil
b=gridfs.GridFSBucket(d,"blobs")
print(d["blobs.files"].find_one())
def get(sha):
    for q in ({"_id":sha},{"filename":sha},{"metadata.sha256":sha}):
        r=d["blobs.files"].find_one(q)
        if r: return b.open_download_stream(r["_id"]).read()
for x in f["nodes"]:
    ex=x.get("executor")
    if not ex: continue
    D=S+"/f1/"+x["id"];os.makedirs(D,exist_ok=True)
    if ex.get("agents_md"): open(D+"/AGENTS.md","w",encoding="utf8").write(ex["agents_md"])
    L=list(ex.get("scripts") or [])
    if ex.get("form"): L+=[ex["form"]["schema"],ex["form"]["rules"]]
    for s in L:
        v=get(s["sha256"]); open(D+"/"+s["name"],"wb").write(v); assert hashlib.sha256(v).hexdigest()==s["sha256"]
    print(x["id"],x["label"],len(L))
print([n for n in c.list_database_names()])
for r in d.factory_dbs.find(): print({k:v for k,v in r.items()})
