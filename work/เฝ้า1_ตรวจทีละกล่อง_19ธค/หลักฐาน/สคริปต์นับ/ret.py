# 0 token: can a compact register find the true old story? and how many stories have no candidate at all?
import zipfile,json,re,collections,math,unicodedata,datetime as dt
z=zipfile.ZipFile("C:/Users/win11/Desktop/ANVIL/work/เฝ้า1_ตรวจทีละกล่อง_19ธค/หลักฐาน/ผลจริง_v2_16-18ธค.zip")
T=[json.loads(l) for l in z.read("ตาราง.jsonl").decode("utf8").splitlines()]
V={t["ข่าว"]:t for t in T if t["กล่อง"]=="2.4ตัดสิน"};D={t["ข่าว"]:t for t in T if t["กล่อง"]=="2.5เทียบซ้ำ"}
tag={}
for n in z.namelist():
    if n.startswith("2.3ป้าย/"): d=json.loads(z.read(n));tag[d["ข่าว"]]=d
nk=lambda s:"".join(c for c in unicodedata.normalize("NFKC",s).casefold() if unicodedata.category(c)[0] in "LNM")
def keys(c):
    t=tag[c]["ป้าย"];return {("w",nk(x)) for x in t["ใคร"]}|{("n",x) for x in t["ตัวเลขหลัก"]}|{("k",nk(x)) for x in t["คำหลัก"]}
K={c:keys(c) for c in D};df=collections.Counter(k for s in K.values() for k in s);N=len(K)
idf=lambda k:math.log((N+1)/(df[k]+.5))
tm=lambda c:dt.datetime.fromisoformat(D[c]["เวลา"])
acc=sorted([c for c in D if D[c]["ทางออก"]=="ไม่ซ้ำ"],key=tm)
def txt(c): return nk(tag[c]["เรื่องโดยย่อ"]+" ".join(tag[c]["เหตุการณ์ในข่าว"][:1])+tag[c]["title"])
TX={c:txt(c) for c in D};g3=lambda s:{s[i:i+3] for i in range(len(s)-2)};G={c:g3(TX[c]) for c in D}
def score(a,b):
    s=sum(idf(k) for k in K[a]&K[b]);j=len(G[a]&G[b])/max(1,min(len(G[a]),len(G[b])));return s,j
rank=[];tops=[];miss=[]
for c in D:
    old=[o for o in acc if tm(o)<=tm(c) and o!=c]
    if not old: continue
    R=sorted(((s+12*j,s,j,o) for o in old for s,j in [score(c,o)]),reverse=True)
    tr=D[c]["เรื่องเดียวกับ"]
    top=R[0];tops.append((c,top[0],bool(tr)))
    if tr in D and tr in [r[3] for r in R]:
        i=[r[3] for r in R].index(tr)+1;rank.append((i,R[i-1][0],D[c]["ทางออก"],c,tr))
print("true matches",len(rank),{k:sum(r[0]<=k for r in rank) for k in(1,3,5,8,12,20)})
print("duplicates only",len([r for r in rank if r[2]=="ซ้ำ"]),{k:sum(r[0]<=k for r in rank if r[2]=="ซ้ำ") for k in(1,3,5,8,12)})
for th in(4,6,8,10,12,14):
    called=sum(t[1]>=th for t in tops);kept=sum(r[1]>=th for r in rank);print("threshold",th,"AI calls",called,"of",len(tops),"true kept",kept,"of",len(rank))
L=[len(tag[c]["title"])+len(tag[c]["เรื่องโดยย่อ"])+sum(map(len,tag[c]["เหตุการณ์ในข่าว"])) for c in acc]
tl=[sum(len(x) for k in("ใคร","ตัวเลขหลัก","คำหลัก") for x in tag[c]["ป้าย"][k])+30 for c in acc];e1=[len(tag[c]["เหตุการณ์ในข่าว"][0]) for c in acc]
print("avg chars: full text",sum(L)//len(L),"tags",sum(tl)//len(tl),"event1",sum(e1)//len(e1),"→ compact line (code+time+event1+tags)",(sum(tl)+sum(e1))//len(tl)+25)
F=[c for c in acc if V[c]["ทางออก"] in("คิวก","คิวข") and D[c]["เวลา"]>="2026-12-17 22:44"];print("PASSED after freeze",len(F))
for c in sorted(F,key=lambda c:(tag[c]["ป้าย"]["เรื่องอะไร"][0],(tag[c]["ป้าย"]["ใคร"] or [""])[0])): print(c[:4],"|",(tag[c]["ป้าย"]["ใคร"] or ["-"])[0][:14],"|",V[c]["หัวข่าว"][:88])
