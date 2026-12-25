import json,sys,collections,pickle,zipfile,re,datetime as dt
S=sys.argv[1]
J,P=pickle.load(open(S+"/bk/da093f01.pkl","rb"))
nodes=json.load(open(S+"/f1v2.json",encoding="utf8"))["nodes"]
port={p["id"]:p["name"] for x in nodes for p in x.get("outputs",[])};lab={x["id"]:x["label"] for x in nodes}
z=zipfile.ZipFile("../data/backups/anvil-auto-20261219-002133.zip");names=z.namelist()
blob=[n for n in names if "factories/" not in n and not n.startswith("db/")];print(len(blob),blob[:3])
where={n.rsplit("/",1)[-1].split(".")[0]:n for n in blob}
c=collections.Counter((( p.get("origin")or{}).get("box") or (p.get("origin")or{}).get("gate") or "none",(p.get("origin")or{}).get("port")) for p in P)
for (b,o),n in sorted(c.items(),key=lambda t:str(t)): print("   out",lab.get(b,b),"|",port.get(o,o),n)
R=[];miss=0
for p in P:
    o=p.get("origin") or {}
    if o.get("box") in("b_v2w1_41","b_v2w1_41b","b_v2w1_41c"):
        for it in p.get("items",[]):
            if re.match(r"_(คัดข่าว|เช็กซ้ำ|ป้ายข่าว)-",it["name"]) and not(o["box"]!="b_v2w1_41" and it["name"].startswith("_ป้าย")):
                w=where.get(it["sha256"])
                if not w: miss+=1;continue
                try:R.append((o["box"],port.get(o["port"],o["port"]),o["job"],p["trace"],p.get("created_at"),it["name"][:5],json.loads(z.read(w))))
                except Exception as e: miss+=1
print("records",len(R),"missing",miss)
pickle.dump(R,open(S+"/bk/R.pkl","wb"))
