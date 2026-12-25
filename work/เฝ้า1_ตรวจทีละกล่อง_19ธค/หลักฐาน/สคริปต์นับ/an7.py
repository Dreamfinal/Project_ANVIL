import json,sys,collections,pickle,re,datetime as dt,zipfile,unicodedata
S=sys.argv[1];C=collections.Counter
J,P=pickle.load(open(S+"/bk/da093f01.pkl","rb"));R=pickle.load(open(S+"/bk/R.pkl","rb"))
z=zipfile.ZipFile("../data/backups/anvil-auto-20261219-002133.zip")
tok={j["_id"]:(j.get("metrics")or{}).get("tokens") or 0 for j in J}
seen={};first=None;sizes=[]
Ls={}
for p in P:
    o=p.get("origin")or{}
    if o.get("box")=="b_all_p85y4w63d":
        for it in p["items"]:
            if it["name"].endswith("รายการข่าว.md"): Ls[o["job"]]=(p["created_at"],it["sha256"])
for at,sha in sorted(Ls.values()):
    t=z.read("blobs/"+sha).decode("utf8");n=0
    for m in re.finditer(r"^\d+\. (.+?) · (\d{4}-\d\d-\d\d|ไม่พบข้อมูล) .*? — (https?://\S+)$",t,re.M):
        n+=1; u=m.group(3);s=seen.get(u);seen[u]=(s[0] if s else at,at,m.group(1),m.group(2))
    sizes.append((at.strftime("%d %H:%M"),n))
print("lists",sizes[::9])
cards={}
for p in P:
    o=p.get("origin")or{}
    if o.get("box")=="b_all_xu84tk63d":
        v=(p.get("data")or{});v=v.get("values") or v
        t=z.read("blobs/"+p["items"][0]["sha256"]).decode("utf8","replace") if p["items"] and o["port"]=="p_all_wbulxt63d" else ""
        m=re.search(r"https?://[^\s<>]+",t)
        cards[o["job"]]=(o["port"],v.get("url") or (m.group(0) if m else None))
pk={u for _,u in cards.values()}
print("listed",len(seen),"picked",len(pk))
A=C();Bk=C();bd=C()
for u,(f,l,s,d) in seen.items():
    A[s]+=1
    if u in pk:Bk[s]+=1
    else: bd[d]+=1
print("not picked by news date",bd)
print({s:(n,Bk[s]) for s,n in A.most_common()})
B={};D={};T={}
for b,port,job,tr,at,nm,d in R:
    if b=="b_v2w1_41b" and nm.startswith("_คัดข"):B[d["ข่าว"]]=(port,at,d,tok[job])
    if b=="b_v2w1_41":T[d["ข่าว"]]=(tok[job],d)
    if b=="b_v2w1_41c" and nm.startswith("_คัดข"):D[d["ข่าว"]]=(port,at,d,tok[job])
w=[c for c in D if B[c][0]=="คิวรอ"];print("คิวรอ through dup box",len(w),"tokens there",sum(D[c][3] for c in w),"whole path",sum(D[c][3]+B[c][3]+T[c][0] for c in w))
bl=[(d[2]["title"],B[c][0],B[d[2]["เรื่องเดียวกับ"]][2]["title"]) for c,d in D.items() if d[0]=="ซ้ำ" and B.get(d[2].get("เรื่องเดียวกับ"),("",))[0]=="คิวรอ"]
print("cut as duplicate of a คิวรอ story",len(bl));[print("   ",b,"|",a[:90],"| เพราะ",c[:90]) for a,b,c in bl]
# exact same headline numbers, both passing
norm=lambda s:"".join(ch for ch in unicodedata.normalize("NFKC",s).casefold() if unicodedata.category(ch)[0] in "LN")
last={};ex=[]
for c,(p,at,d,tk) in sorted(B.items(),key=lambda t:t[1][1]):
    k=norm(d["title"])
    if k in last and at-last[k][0]<dt.timedelta(hours=36): ex.append((c,last[k][1]))
    else:last[k]=(at,c)
OK=("คิวก","คิวข")
print("same headline repeats",len(ex),"tokens",sum(B[c][3]+T[c][0]+(D[c][3] if c in D else 0) for c,_ in ex),"verdict differs",sum((B[c][0] in OK)!=(B[o][0] in OK) for c,o in ex),
 "both went on to factory 2",sum(c in D and o in D and D[c][0]=="ไม่ซ้ำ" and D[o][0]=="ไม่ซ้ำ" for c,o in ex))
print("per site verdict");g=collections.defaultdict(C)
for p,at,d,tk in B.values(): g[d["เว็บต้นทาง"]][p]+=1
for s,c in sorted(g.items(),key=lambda t:-sum(t[1].values())): print("  ",s,sum(c.values()),"ok",c["คิวก"]+c["คิวข"],"รอ",c["คิวรอ"])
F=dt.datetime(2026,12,17,22,44,tzinfo=dt.timezone(dt.timedelta(hours=7)))
g=[c for c,v in D.items() if v[0]=="ไม่ซ้ำ" and v[1]>=F and B[c][0] in OK];print("after freeze passed ก/ข",len(g))
print("tok per story avg tag",sum(v[0] for v in T.values())/len(T),"nv",sum(v[3] for v in B.values())/len(B))
fails=[j for j in J if j["status"]=="FAILED"];print([ (j["box"],str(j.get("error"))[:200]) for j in fails])
pickle.dump((seen,pk,ex),open(S+"/bk/list.pkl","wb"))
