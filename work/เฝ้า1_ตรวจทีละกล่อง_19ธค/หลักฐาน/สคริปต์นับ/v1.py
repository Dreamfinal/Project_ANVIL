import json,sys,collections,pickle,re,datetime as dt,unicodedata,zipfile,urllib.request,urllib.parse
S=sys.argv[1];C=collections.Counter
a=json.load(open(S+"/f1dev.json",encoding="utf8"));b=json.load(open(S+"/f1v2.json",encoding="utf8"))
A={x["id"]:x for x in a["nodes"]};Bn={x["id"]:x for x in b["nodes"]}
for i in A:
    e=A[i].get("executor")
    if e and i in Bn:
        f=Bn[i]["executor"];s=lambda e:{(x["name"],x["sha256"]) for x in (e.get("scripts") or [])+([e["form"]["rules"],e["form"]["schema"]] if e.get("form") else [])}
        print(A[i]["label"],"same files",s(e)==s(f),"same guide",e.get("agents_md")==f.get("agents_md"))
R=pickle.load(open(S+"/bk/R.pkl","rb"));J,P=pickle.load(open(S+"/bk/da093f01.pkl","rb"))
z=zipfile.ZipFile("../data/backups/anvil-auto-20261219-002133.zip")
V={}
card={}
for b_,port,job,tr,at,nm,d in R:
    if b_=="b_v2w1_41b" and nm.startswith("_คัดข"):V.setdefault(d["ข่าว"],(port,at,d))
for p in P:
    o=p.get("origin")or{}
    if o.get("box")=="b_v2w1_41b":
        for it in p["items"]:
            if it["name"].endswith(".md") and not it["name"].startswith(("ใบคะแนน","_")): 
                fo=(p.get("data")or{}).get("folder"); card[fo]=it["sha256"]
def txt(c): return z.read("blobs/"+card[c]).decode("utf8","replace")
body=lambda t:t.split("## เนื้อข่าว",1)[-1]
norm=lambda s:"".join(ch for ch in unicodedata.normalize("NFKC",s).casefold() if unicodedata.category(ch)[0] in "LN")
g=collections.defaultdict(list)
for c,(p,at,d) in V.items():
    if d["เว็บต้นทาง"]!="ryt9.com": g[norm(d["title"])].append(c)
from difflib import SequenceMatcher
OK=("คิวก","คิวข")
for cs in g.values():
    if len(cs)>1 and 0<sum(V[c][0] in OK for c in cs)<len(cs):
        B=[body(txt(c)) for c in cs];w=[set(re.findall(r"\w+",x.lower())) for x in B]
        print("split:",V[cs[0]][2]["title"][:70],[ (V[c][2]["เว็บต้นทาง"][:10],V[c][0],len(x)) for c,x in zip(cs,B)],"word overlap",round(len(w[0]&w[1])/max(1,len(w[0]|w[1])),2))
# fresh per site
NEW=dt.datetime(2026,12,17,22,15,tzinfo=dt.timezone(dt.timedelta(hours=7)))
f=collections.defaultdict(C);nt=collections.defaultdict(C)
for p,at,d in V.values():
    t=d["News Value"]["ทันเวลา"];f[d["เว็บต้นทาง"]][t["มี"]]+=1
    ok=bool(re.match(r"(\d{4}-\d\d-\d\d[ T]\d\d:\d\d|[A-Z][a-z]+day )",(t["เวลาข่าว"]or"").split(" (")[0].strip()));nt[d["เว็บต้นทาง"]][ok]+=1
print("time unreadable by site",{h:(c[False],sum(c.values())) for h,c in nt.items() if c[False]})
ex=[(h,next(v[2]["News Value"]["ทันเวลา"]["เวลาข่าว"] for v in V.values() if v[2]["เว็บต้นทาง"]==h and not re.match(r"(\d{4}-\d\d-\d\d[ T]\d\d:\d\d|[A-Z][a-z]+day )",(v[2]["News Value"]["ทันเวลา"]["เวลาข่าว"]or"")))) for h,c in nt.items() if c[False]];print(ex)
kf=[v for v in V.values() if v[0]=="คิวข" and v[2]["นโยบาย"]["ผล"]=="เก็บ" and not v[2]["News Value"]["ทันเวลา"]["มี"]]
def others(d): return sum(d["News Value"][k]["มี"] for k in("โดดเด่น","ขัดแย้ง","ผิดจากที่มีคนคาดไว้","ความสนใจของคน"))
print("kept by policy, คิวข, not fresh",len(kf),"would be คิวก if fresh",sum(others(v[2])==2 for v in kf),"no moves",sum(not v[2]["News Value"]["ผลกระทบ"]["การขยับ"] for v in kf),"time ok",sum(bool(re.match(r"\d{4}|[A-Z]",v[2]["News Value"]["ทันเวลา"]["เวลาข่าว"]or"")) for v in kf))
# no-source cuts: sourcing in banned piece?
ns=[c for c,v in V.items() if v[0]=="ทิ้ง" and v[2]["News Value"]["ผลกระทบ"]["มี"] and not v[2]["มีที่มา"]["มี"]]
for c in ns:
    d=V[c][2];L=[l for l in body(txt(c)).splitlines() if l.strip()];bn=d["ชื่อที่ห้ามเอ่ย"]
    hid=[l for l in L if re.search(r"https?://|www\.",l) or any(x.lower() in l.lower() for x in bn)]
    said=[l for l in L if re.search(r"\b(said|says|according to|told|reported)\b|กล่าว|ระบุ|รายงาน|เปิดเผย",l)]
    print("  nosrc",d["title"][:70],"lines",len(L),"hidden",len(hid),"attributed lines",len(said),"of which hidden",sum(l in hid for l in said))
print("decided by program among them",sum(bool((V[c][2]["นโยบาย"].get("โปรแกรมตัดสินเอง") or "")) for c in ns))
# stats below 2%
st=[v for v in V.values() if v[1]>=NEW and v[0] in("ทิ้ง","คิวรอ") and not v[2]["News Value"]["ผลกระทบ"]["มี"] and any("ตัวเลขเศรษฐกิจ" in m["ไม่นับเพราะ"] and m.get("ตรงหัวข่าว") for m in v[2]["News Value"]["ผลกระทบ"]["การขยับ"])]
print("economic stat under line (2.11)",len(st));[print("   ",v[2]["title"][:95],[m["ไม่นับเพราะ"][:60] for m in v[2]["News Value"]["ผลกระทบ"]["การขยับ"] if "ตัวเลขเศรษฐกิจ" in m["ไม่นับเพราะ"]][:1]) for v in st[:24]]
# lists note harm: hidden pieces overall
hp=C()
for c,(p,at,d) in V.items():
    if d["เว็บต้นทาง"] in("mining.com","gold.org","kitco.com","decrypt.co","oilprice.com"):
        L=[d["title"]]+[l for l in body(txt(c)).splitlines() if l.strip()];n=sum(any(x.lower() in l.lower() for x in d["ชื่อที่ห้ามเอ่ย"]) for l in L);hp[d["เว็บต้นทาง"],"hid"]+=n;hp[d["เว็บต้นทาง"],"all"]+=len(L)
print(hp)
