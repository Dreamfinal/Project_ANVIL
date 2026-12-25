import json,sys,collections,pickle,re,datetime as dt
S=sys.argv[1];C=collections.Counter
J,P=pickle.load(open(S+"/bk/da093f01.pkl","rb"));R=pickle.load(open(S+"/bk/R.pkl","rb"))
TZ=dt.timezone(dt.timedelta(hours=7))
D={};T={}
for b,port,job,tr,at,nm,doc in R:
    if b=="b_v2w1_41": T[doc["ข่าว"]]=doc
    if b=="b_v2w1_41c":D.setdefault(job,[port,at,None,None]);D[job][2 if nm.startswith("_คัดข") else 3]=doc
L=sorted(D.values(),key=lambda v:v[1])
notes=[json.loads(l) for l in open(S+"/bk/da093f01_notes.jsonl",encoding="utf8")]
sent=next(n for n in notes if n["name"]=="ข่าวที่ส่งต่อแล้ว v2")["text"]
inn=re.findall(r"^- (\S+ \S+) \[([0-9a-f]{10})\]",sent,re.M)
print("note len",len(sent),"lines",len(inn),"first",inn[0],"last",inn[-1],"tail:",repr(sent[-160:]))
codes={c for _,c in inn}
F=dt.datetime(2026,12,17,22,44,tzinfo=TZ)
def kind(v):
    d=v[2]
    return "ซ้ำ" if v[0]=="ซ้ำ" else "ต่อเนื่อง" if d.get("เรื่องเดียวกับ") else "ไม่ซ้ำ"
a=[v for v in L if v[1]<F];b=[v for v in L if v[1]>=F]
for nm,x in(("before freeze",a),("after freeze",b)):
    print(nm,len(x),C(kind(v) for v in x))
lost=[v for v in b if v[0]=="ไม่ซ้ำ" and v[2]["ข่าว"] not in codes]
print("passed after freeze and NOT remembered:",len(lost),"of",len([v for v in b if v[0]=="ไม่ซ้ำ"]))
print("hourly");h=C((v[1].strftime("%d %H"),kind(v)) for v in L)
for k in sorted({k[0] for k in h}): print("  ",k,{x:h[(k,x)] for x in("ไม่ซ้ำ","ต่อเนื่อง","ซ้ำ")})
# find probable same-story pairs among lost, by tags
def keyset(c):
    t=T[c]["ป้าย"];return set(t["ใคร"]),set(t["ตัวเลขหลัก"]),set(t["คำหลัก"]),t["วันที่เหตุการณ์"],(t["เรื่องอะไร"] or [""])[0]
K=[(v,keyset(v[2]["ข่าว"])) for v in lost if v[2]["ข่าว"] in T]
pairs=[]
for i in range(len(K)):
    for j in range(i+1,len(K)):
        w=K[i][1][0]&K[j][1][0];n=K[i][1][1]&K[j][1][1];k=K[i][1][2]&K[j][1][2]
        s=len(w)+2*len(n)+2*len(k)
        if len(w)>=1 and (len(n)>=1 or len(k)>=1) and s>=4: pairs.append((s,K[i][0],K[j][0]))
pairs.sort(key=lambda p:-p[0]);print("likely same-story pairs",len(pairs))
for s,x,y in pairs[:45]: print("  ",s,x[1].strftime("%d %H:%M"),x[2]["title"][:85],"||",y[1].strftime("%d %H:%M"),y[2]["title"][:85])
pickle.dump((L,lost,pairs),open(S+"/bk/dup.pkl","wb"))
