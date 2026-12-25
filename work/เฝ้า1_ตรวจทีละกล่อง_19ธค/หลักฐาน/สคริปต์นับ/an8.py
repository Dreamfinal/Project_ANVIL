import json,sys,collections,pickle,re,datetime as dt,zipfile,unicodedata
S=sys.argv[1];C=collections.Counter
J,P=pickle.load(open(S+"/bk/da093f01.pkl","rb"));R=pickle.load(open(S+"/bk/R.pkl","rb"))
z=zipfile.ZipFile("../data/backups/anvil-auto-20261219-002133.zip")
seen={};Ls={}
for p in P:
    o=p.get("origin")or{}
    if o.get("box")=="b_all_p85y4w63d":
        for it in p["items"]:
            if it["name"].endswith("รายการข่าว.md"): Ls[o["job"]]=(p["created_at"],it["sha256"])
sz=[]
for at,sha in sorted(Ls.values()):
    n=0
    for l in z.read("blobs/"+sha).decode("utf8").splitlines():
        m=re.match(r"^\d+\. (.+?) · (\d{4}-\d\d-\d\d|ไม่พบข้อมูล) .* — (https?://\S+)\s*$",l)
        if m: n+=1;u=m.group(3);s=seen.get(u);seen[u]=(s[0] if s else at,at,m.group(1),m.group(2),l[:150])
    sz.append((at.strftime("%d %H:%M"),n))
print(sz[::8],sz[-3:])
cl=[json.loads(l) for l in open(S+"/bk/da093f01_claim_lists.jsonl",encoding="utf8")][0];print("claim list keys",list(cl),len(cl["items"]))
# picked = card jobs, via input value packets
pid={p["_id"]:p for p in P}
pk={}
for j in J:
    if j["box"]=="b_all_xu84tk63d":
        for k in sum(j["inputs"].values(),[]):
            d=(pid.get(k,{}).get("data")or{});d=d.get("values") or d
            if d.get("url"): pk[d["url"]]=j["created_at"]
print("listed",len(seen),"picked",len(pk),"not picked",len([u for u in seen if u not in pk]))
bd=C();A=C();Bk=C();LASTAT=max(v[1] for v in seen.values());gone=0
for u,(f,l,s,d,t) in seen.items():
    A[s]+=1;Bk[s]+=u in pk
    if u not in pk:
        bd[d]+=1
        if l<LASTAT: gone+=1
print("not picked by news date",sorted(bd.items()),"already off the list",gone)
print({s:(n,Bk[s]) for s,n in A.most_common()})
w=[(pk[u]-seen[u][0]).total_seconds()/3600 for u in pk if u in seen];w.sort();print("wait first listed→picked h median",round(w[len(w)//2],2),"p90",round(w[int(len(w)*.9)],2))
# parks: enough text but few lines
n=C();ex=[]
seenj=set()
for p in P:
    o=p.get("origin")or{}
    if o.get("box")=="b_all_xu84tk63d" and o["port"]=="p_all_wbulxt63d" and o["job"] not in seenj and p["items"]:
        seenj.add(o["job"]);t=z.read("blobs/"+p["items"][0]["sha256"]).decode("utf8","replace")
        m=re.search(r"แค่ (\d+) บรรทัด ([\d,]+) ตัวอักษร",t)
        if m:
            a,b=int(m.group(1)),int(m.group(2).replace(",",""));k="lines<3 but chars>=400" if b>=400 else "short<400" if a+b else "zero"
            n[k]+=1
            if b>=400: ex.append((a,b,re.search(r"https?://[^\s<>]+",t).group(0)[:90]))
        else: n[re.search(r"เหตุผล: (.*)",t).group(1)[:50]]+=1
print("parks",sum(n.values()),n);print(ex)
# verdict flips
norm=lambda s:"".join(ch for ch in unicodedata.normalize("NFKC",s).casefold() if unicodedata.category(ch)[0] in "LN")
B=sorted([(at,port,d) for b,port,job,tr,at,nm,d in R if b=="b_v2w1_41b" and nm.startswith("_คัดข") ],key=lambda t:t[0])
uniq={};[uniq.setdefault(d["ข่าว"],(at,p,d)) for at,p,d in B]
g=collections.defaultdict(list)
for at,p,d in uniq.values():
    if d["เว็บต้นทาง"]!="ryt9.com": g[norm(d["title"])].append((at,p,d))
g=[v for v in g.values() if len(v)>1];OK=("คิวก","คิวข")
print("cross-site same headline groups",len(g),"all pass",sum(all(x[1] in OK for x in v) for v in g),"none pass",sum(not any(x[1] in OK for x in v) for v in g),"split",sum(0<sum(x[1] in OK for x in v)<len(v) for v in g))
for v in g:
    if 0<sum(x[1] in OK for x in v)<len(v):
        print("  *",v[0][2]["title"][:90]);[print("       ",x[2]["เว็บต้นทาง"],x[1],x[2]["เหตุผลบัตรคิว"][:170]) for x in v]
# banned words that are common words
bw=C()
for at,p,d in uniq.values():
    h=d["เว็บต้นทาง"]
    for b in d["ชื่อที่ห้ามเอ่ย"]:
        bw[(h,b)]+=1
print("banned per site",sorted({(h,b) for (h,b),_ in bw.items() if b not in("ryt9","อินโฟเควสท์","infoquest") and "." not in b}))
hh=[(x["error"] if isinstance(x,dict) and "error" in x else x) for j in J if j["box"]=="b_v2w1_41" for x in (j.get("history") or [])]
print("tag retries",len(hh),C(("mining" if "(mining" in str(x) else "outlet" if "สำนักข่าว" in str(x) else str(x)[:90]) for x in hh).most_common(12))
print("ตัวอย่าง dropped พร้อมใช้"); 
