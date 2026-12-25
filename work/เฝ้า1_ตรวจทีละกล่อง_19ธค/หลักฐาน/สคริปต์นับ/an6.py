import json,sys,collections,pickle,re,datetime as dt,random,unicodedata
S=sys.argv[1];C=collections.Counter
R=pickle.load(open(S+"/bk/R.pkl","rb"));NEW=dt.datetime(2026,12,17,22,15,tzinfo=dt.timezone(dt.timedelta(hours=7)))
B={};T={}
for b,port,job,tr,at,nm,d in R:
    if b=="b_v2w1_41b" and nm.startswith("_คัดข"):B[job]=(port,at,d)
    if b=="b_v2w1_41":T[d["ข่าว"]]=(at,d)
norm=lambda s:"".join(ch for ch in unicodedata.normalize("NFKC",s).casefold() if unicodedata.category(ch)[0] in "LN")
X=sorted(B.values(),key=lambda v:v[1])
# exact same headline across sites, within 24h
last={};ex=[]
for p,at,d in X:
    k=norm(d["title"])
    if k in last and at-last[k][0]<dt.timedelta(hours=36): ex.append((at,d["title"],last[k][1]["เว็บต้นทาง"],d["เว็บต้นทาง"],last[k][2],p))
    else: last[k]=(at,d,p)
print("exact same headline again (after tag+judge):",len(ex));
for e in ex[:60]: print("  ",e[0].strftime("%d %H:%M"),e[1][:90],"|",e[2],"→",e[3],"|",e[4],"→",e[5])
print("same headline, different verdict",sum(e[4]!=e[5] for e in ex))
Y=[v for v in X if v[1]>=NEW]
tr=C();tc=C()
for p,at,d in Y:
    for t in d["News Value"]["กระแส"]["เรื่อง"]: tr[t]+=1;tc[(t,p)]+=1
print("trend topics hit",tr.most_common(40))
print("trend in card",C((p,d["News Value"]["กระแส"]["มี"]) for p,at,d in Y))
print("คิวรอ samples");[print("   ",d["title"][:100],"|",d["News Value"]["กระแส"]["เรื่อง"],"|",d["เหตุผลบัตรคิว"][:110]) for p,at,d in Y if p=="คิวรอ"][:0]
for p,at,d in [v for v in Y if v[0]=="คิวรอ"][:25]: print("   ",d["title"][:95],"|",d["News Value"]["กระแส"]["เรื่อง"],"|",d["เหตุผลบัตรคิว"][:120])
random.seed(7)
nm=[d["title"] for p,at,d in Y if p=="ทิ้ง" and d["นโยบาย"]["ผล"]!="ทิ้ง" and not d["News Value"]["ผลกระทบ"]["การขยับ"]]
print("NO MOVES sample");[print("  -",t[:120]) for t in random.sample(nm,90)]
sd=[(d["title"],[ (m["ไม่นับเพราะ"][:40],m.get("ขนาด %")) for m in d["News Value"]["ผลกระทบ"]["การขยับ"]][:2]) for p,at,d in Y if p=="ทิ้ง" and d["นโยบาย"]["ผล"]!="ทิ้ง" and d["News Value"]["ผลกระทบ"]["การขยับ"]]
print("NOT COUNTED sample");[print("  -",t[:105],w) for t,w in random.sample(sd,60)]
