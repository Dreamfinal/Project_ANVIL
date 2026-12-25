import zipfile,json,re,collections,sys,datetime as dt
z=zipfile.ZipFile("C:/Users/win11/Desktop/ANVIL/work/เฝ้า1_ตรวจทีละกล่อง_19ธค/หลักฐาน/ผลจริง_v2_16-18ธค.zip")
T=[json.loads(l) for l in z.read("ตาราง.jsonl").decode("utf8").splitlines()]
V={t["ข่าว"]:t for t in T if t["กล่อง"]=="2.4ตัดสิน"};D={t["ข่าว"]:t for t in T if t["กล่อง"]=="2.5เทียบซ้ำ"}
body={}
for n in z.namelist():
    if n.startswith("ใบข่าว/"):
        c=re.search(r"([0-9a-f]{10})",n).group(1);t=z.read(n).decode("utf8","replace").split("## เนื้อข่าว",1)[-1].lower()
        w=re.findall(r"[a-z0-9]+|[\u0e00-\u0e7f]+",t)
        if sum(len(x) for x in w if x[0]>"\u0e00")>400: s="".join(w);sh={hash(s[i:i+25]) for i in range(0,len(s)-25)}
        else: sh={hash(" ".join(w[i:i+6])) for i in range(len(w)-5)}
        # fixed sample so it is quick: keep 1 in 8 by hash
        body[c]={h for h in sh if h%8==0}
inv=collections.defaultdict(list)
for c,s in body.items():
    for h in s: inv[h].append(c)
cnt=collections.Counter()
for L in inv.values():
    if 1<len(L)<40:
        for i in range(len(L)):
            for j in range(i): cnt[tuple(sorted((L[i],L[j])))]+=1
OK=("คิวก","คิวข");ti=lambda c:dt.datetime.fromisoformat(V[c]["เวลา"]);pairs=[]
for (a,b),n in cnt.items():
    if a in V and b in V and abs(ti(a)-ti(b))<dt.timedelta(hours=48):
        m=min(len(body[a]),len(body[b]))
        if m>=8 and n/m>=.5: pairs.append((n/m,n/len(body[a]|body[b]),a,b))
for lo in(.5,.6,.7,.8,.9):
    P=[p for p in pairs if p[0]>=lo];X=[p for p in P if V[p[2]]["เว็บ"]!=V[p[3]]["เว็บ"]]
    later={max((p[2],p[3]),key=ti) for p in X}
    ps=[p for p in X if V[p[2]]["ทางออก"] in OK or V[p[3]]["ทางออก"] in OK]
    print("contain>=",lo,"pairs",len(P),"cross-site",len(X),"later stories",len(later),"tokens",sum(V[c]["token"]+9687+(D[c]["token"] if c in D else 0) for c in later),"| with a pass",len(ps),"verdict split",sum((V[p[2]]["ทางออก"] in OK)!=(V[p[3]]["ทางออก"] in OK) for p in ps))
print("cross-site different headline, 0.5-0.8");
for p in sorted([p for p in pairs if V[p[2]]["เว็บ"]!=V[p[3]]["เว็บ"] and p[0]<.8 and V[p[2]]["หัวข่าว"].lower()!=V[p[3]]["หัวข่าว"].lower()])[:22]: print("  ",round(p[0],2),V[p[2]]["หัวข่าว"][:75],"||",V[p[3]]["หัวข่าว"][:75])
print("same site high");S2=[p for p in pairs if V[p[2]]["เว็บ"]==V[p[3]]["เว็บ"] and p[0]>=.7];print(len(S2))
for p in S2[:14]: print("  ",round(p[0],2),V[p[2]]["เว็บ"],V[p[2]]["หัวข่าว"][:70],"||",V[p[3]]["หัวข่าว"][:70])
hd=collections.defaultdict(list)
print("=====ALL cross-site >=0.8 different headline")
nn=lambda s:re.sub(r"\W","",s.lower())
for p in sorted([p for p in pairs if p[0]>=.75 and V[p[2]]["เว็บ"]!=V[p[3]]["เว็บ"] and nn(V[p[2]]["หัวข่าว"])!=nn(V[p[3]]["หัวข่าว"])]):
    print("  ",round(p[0],2),round(p[1],2),len(body[p[2]]),len(body[p[3]]),V[p[2]]["หัวข่าว"][:85],"||",V[p[3]]["หัวข่าว"][:85],"|",V[p[2]]["ทางออก"],V[p[3]]["ทางออก"])
