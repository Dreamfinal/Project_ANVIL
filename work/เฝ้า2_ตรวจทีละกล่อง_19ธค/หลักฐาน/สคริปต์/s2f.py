import pickle,json,re
from collections import Counter,defaultdict
from s2a import L
rows,B=pickle.load(open("bk2/rows.pkl","rb"))
def F(r,pre):
    for n,s in r["ไฟล์"].items():
        if n.split("/")[-1].startswith(pre):
            t=B[s].decode("utf8","replace"); return json.loads(t) if n.endswith(".json") else t
import sys
out={}
for k in("e9daadbf","8371ccf2"):
    J=L(k,"jobs");P={p["_id"]:p for p in L(k,"packets")}; by=defaultdict(list)
    for p in P.values():
        if p["origin"].get("job"): by[p["origin"]["job"]].append(p["origin"]["port"])
    G=defaultdict(list)
    for j in J:
        c=None
        for v in j["inputs"].values():
            for i in v:
                if i in P:
                    for it in P[i]["items"]:
                        m=re.search(r"(?:ข่าวต้นทาง|ใบงาน|_คัดข่าว)-([0-9a-f]{10})",it["name"]); c=c or (m and m.group(1))
                    f=(P[i].get("data") or {}).get("folder"); c=c or (f if f and re.fullmatch("[0-9a-f]{10}",f) else None)
        G[c].append((str(j["created_at"])[:19],j["box"],sorted(set(by.get(j["_id"],[]))),j["status"],(j.get("metrics") or {}).get("tokens",0)))
    out[k]=G; print(k,len(J),"ข่าว",len(G),"ไม่รู้รหัส",len(G.get(None,[])))
    print(Counter(tuple([sorted(v)[-1][1],",".join(sorted(v)[-1][2]),sorted(v)[-1][3]]) for c,v in G.items() if c).most_common(25))
pickle.dump(out,open("bk2/down.pkl","wb"))
