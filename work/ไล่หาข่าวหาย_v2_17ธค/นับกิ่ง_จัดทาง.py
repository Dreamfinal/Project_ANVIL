from lib import *
CUT=dt.datetime(2026,12,17,1,0)
D=DB[3]
first=D.packets.find_one({"origin.box":"b_v2w3_52"})
R1=Counter();ways=Counter();why=defaultdict(Counter);N=[];doc=[];spare=0
for p in uniq(D,"b_v2w3_52",[o["id"] for x in D.flow_versions.find_one(sort=[("created_at",-1)])["flow"]["nodes"] if x["id"]=="b_v2w3_52" for o in x["outputs"] if o["name"]=="ส่งค้นกิ่ง"][0]):
    if p["created_at"]>CUT: continue
    f=files(p,r"^_กิ่งทั้งหมด|^_กิ่งที่เลือก"); a=json.loads([v for k,v in f.items() if "ทั้งหมด" in k][0]); b=json.loads([v for k,v in f.items() if "เลือก" in k][0])
    N.append(len(a["กิ่ง"])); c_=Counter(x["ทาง"] for x in b["กิ่ง"]); ways+=c_; doc.append(c_["ค้นเอกสาร"])
    for x in b["กิ่ง"]: why[x["ทาง"]][(x.get("เหตุตัด") or x.get("ตัดเพราะ") or x.get("เหตุผล") or "")[:130]]+=1
print("ข่าว",len(N),"กิ่งจาก 5.1 รวม",sum(N),"เฉลี่ย",round(sum(N)/len(N),1),"น้อย/มาก",min(N),max(N)); print("5.2 จัดทาง",ways,"ค้นเอกสารต่อข่าว",Counter(doc))
print("ช่องของกิ่ง",list(b["กิ่ง"][0].keys()))
for w in("ตัด","สำรอง","ใช้ข้อมูลที่มี","รอวันข้อมูลออก"): print("\n",w,[ (k,n) for k,n in why[w].most_common(7)])
# final books
print("\n===== สมุดต้นไม้สุดท้าย"); end=Counter();rounds=Counter();log=Counter();q=[];tot=Counter();per=[]; ex=[]
seen=set()
for p in DB[4].packets.find({"origin.box":"t_v2_in_w4","created_at":{"$lt":CUT}}).sort("created_at",1):
    if p["trace"] in seen: continue
    seen.add(p["trace"]); f=files(p,r"_ต้นไม้-.*เดิม$")
    if not f: print("ไม่มีสมุด",p["data"]); continue
    b=json.loads([v for k,v in f.items() if not k.startswith("ก่อนตรวจ")][0] if any(not k.startswith("ก่อนตรวจ") for k in f) else list(f.values())[0])
    rounds[b["รอบ"]]+=1; q.append(len(b["คิว"])); tot["ข้อเท็จจริง"]+=len(b["ข้อเท็จจริง"]); alive={x["กิ่ง"] for x in b["ข้อเท็จจริง"]}; per.append(len(alive))
    for l in b["บันทึก"]:
        m=re.match(r"จบหลังรอบ \d+: ([^·]+)",l)
        if m: end[re.sub(r"\d+","N",m.group(1)).strip()[:90]]+=1
        elif "· ตัด " in l: log["ตัดกิ่งอ่อน"]+=1; ex.append(l[:200])
        elif "ไม่ตามคำถาม" in l: log["ไม่ตามคำถาม: "+re.search(r"\(([^)]*)\)",l).group(1)[:60]]+=1
        elif "ไม่หยิบ" in l: log["ไม่หยิบ: "+re.search(r"\(([^)]*)\)",l).group(1)[:50]]+=1
        elif "] ได้" in l: log["กิ่งที่เจาะ"]+=1; log["เจาะแล้วคำยกตรง 0" if "คำยกตรง 0" in l else "เจาะแล้วได้ของ"]+=1
print("ข่าว",len(seen),"รอบเจาะ",sorted(rounds.items()),"คิวที่ยังค้างตอนจบ รวม",sum(q),"ข่าวที่มีคิวค้าง",sum(1 for x in q if x)); print("เหตุที่จบ",end); print("บันทึก",log.most_common(25)); print("กิ่งที่มีข้อเท็จจริงเหลือต่อข่าว",sorted(Counter(per).items()),sum(per)); [print("  ",x) for x in ex[:14]]
