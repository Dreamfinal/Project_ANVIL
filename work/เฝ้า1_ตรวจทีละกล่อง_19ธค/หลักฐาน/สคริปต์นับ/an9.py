import json,sys,collections,pickle,re,datetime as dt,random
S=sys.argv[1];C=collections.Counter
R=pickle.load(open(S+"/bk/R.pkl","rb"));NEW=dt.datetime(2026,12,17,22,15,tzinfo=dt.timezone(dt.timedelta(hours=7)))
u={}
for b,port,job,tr,at,nm,d in R:
    if b=="b_v2w1_41b" and nm.startswith("_คัดข") and at>=NEW:u.setdefault(d["ข่าว"],(port,d))
random.seed(7)
nm=[d["title"] for p,d in u.values() if p=="ทิ้ง" and d["นโยบาย"]["ผล"]!="ทิ้ง" and not d["News Value"]["ผลกระทบ"]["การขยับ"]]
print("NO MOVES",len(nm));[print(" -",t[:105]) for t in random.sample(nm,75)]
sd=[(d["title"],[(m["ไม่นับเพราะ"][:34],m.get("ขนาด %")) for m in d["News Value"]["ผลกระทบ"]["การขยับ"]][:1]) for p,d in u.values() if p=="ทิ้ง" and d["นโยบาย"]["ผล"]!="ทิ้ง" and d["News Value"]["ผลกระทบ"]["การขยับ"]]
print("NOT COUNTED",len(sd));[print(" -",t[:100],w) for t,w in random.sample(sd,55)]
fc=[d["title"] for p,d in u.values() if p=="ทิ้ง" and d["นโยบาย"]["ชนิด"]=="คาดการณ์"]
print("FORECAST",len(fc));[print(" -",t[:105]) for t in random.sample(fc,30)]
