from lib import *
import random
CUT=dt.datetime(2026,12,17,0,45)   # same cut as the first report
seen={};Q=Counter();per=[];cut=Counter();dug=0;surv=0;ends=Counter();qs=[];B=[]
for p in DB[4].packets.find({"origin.box":"t_v2_in_w4","created_at":{"$lt":CUT}}).sort("created_at",1):
    if p["trace"] in seen: continue
    seen[p["trace"]]=p["data"]["folder"]; f={k:v for k,v in files(p,r"_ต้นไม้-.*เดิม$").items() if not k.startswith("ก่อนตรวจ")}
    if not f: ends["ไม่มีกิ่งค้นเอกสาร"]+=1; continue
    b=json.loads(list(f.values())[0]); B.append((p["data"]["folder"],b)); e=[l for l in b["บันทึก"] if l.startswith("จบหลังรอบ")]
    ends[re.sub(r"\d+","N",re.match(r"จบหลังรอบ \d+: ([^·]+)",e[-1]).group(1)).strip() if e else "?"]+=1
    for x in b["คิว"]: Q[(x["ชนิด"],"อ้อม" if x.get("อ้อม") else "ตรงข่าว")]+=1; qs.append((p["data"]["folder"],x))
    dug+=sum("] ได้" in l for l in b["บันทึก"]); surv+=len({x["กิ่ง"] for x in b["ข้อเท็จจริง"]})
    for l in b["บันทึก"]:
        m=re.search(r"· ตัด B\d+: (.*)",l)
        if m: cut[re.sub(r"\(.*","",m.group(1)).strip()[:60]]+=1
print("ข่าว",len(seen),ends); print("กิ่งที่เจาะ",dug,"รอด",surv,"ตัด",sum(cut.values()),cut); print("คิวค้าง",sum(Q.values()),Q)
random.seed(2); 
for c_,x in random.sample([q for q in qs if q[1]["ชนิด"]!="สำรอง" and not q[1].get("อ้อม")],14): print("  ",c_,x["ชนิด"],x.get("แม่"),x["คำถาม"][:170])
# F4 split
t=Counter(); arts=[];nos=Counter()
seen2=set()
for p in DB[4].packets.find({"origin.box":"b_ja9wjj6e9","created_at":{"$lt":CUT}}):
    f=files(p,r"^_แตกข่าว-")
    if not f or p["trace"] in seen2: continue
    seen2.add(p["trace"]); r=json.loads(list(f.values())[0]); arts.append(r["แตก"]); 
    for w in r.get("รายกิ่ง") or []: nos["แยกเป็นข่าว" if "แยกเป็นข่าว" in w else "ไม่แยก: ไม่มีข้อมูลใช้ได้"]+=1; nos["  ทาง "+w.split(":")[0].split(" ",1)[1]+(" แยก" if "แยกเป็นข่าว" in w else " ไม่แยก")]+=1
print("\nแตกข่าว",len(arts),"รวม",sum(arts),"เฉลี่ย",sum(arts)/len(arts),sorted(Counter(arts).items())); print(nos)
