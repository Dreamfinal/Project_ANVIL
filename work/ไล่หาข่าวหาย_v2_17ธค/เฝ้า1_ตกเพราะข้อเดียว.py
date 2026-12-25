from lib import *
CUT=dt.datetime(2026,12,17,0,45); d=DB[1]; sole=Counter();multi=0;nv=Counter();ex=defaultdict(list);pol=Counter();n411=Counter();ex4=[]
for p in uniq(d,"b_v2w1_41b","p_nv_cut"):
    if p["created_at"]>=CUT: continue
    k=json.loads(list(files(p,"^_คัดข่าว").values())[0]); r=k["เหตุผลบัตรคิว"]; N=k["News Value"]; others=[x for x in("ทันเวลา","โดดเด่น","ขัดแย้ง","ผิดจากที่มีคนคาดไว้","ความสนใจของคน") if N[x]["มี"]]
    if r.startswith("การขยับ"):
        # per move: which reasons; news fails by a single criterion if some move has exactly one reason
        best=None
        for m in N["ผลกระทบ"]["การขยับ"]:
            w=[x.strip() for x in re.sub(r"\(ถึง:[^)]*\)","",m.get("ไม่นับเพราะ") or "").split("·") if x.strip()]
            if w and (best is None or len(w)<len(best)): best=w
        if best and len(best)==1: sole[best[0][:70]]+=1; ex[best[0][:70]].append(k["title"])
        else: multi+=1
    elif r.startswith("ข่าวไม่ได้บอก"):
        n411[len(others)]+=1
        if len(others)>=3: ex4.append((k["title"],others))
print("ตกเพราะข้อเดียว",sole.most_common(),"ตกหลายข้อ",multi)
import random; random.seed(1)
for k,v in ex.items(): print("\n#",k,len(v)); [print("   -",x[:120]) for x in random.sample(v,min(9,len(v)))]
print("\nไม่มีเงินขยับ 411: จำนวน News Value ข้ออื่นที่มี",sorted(n411.items())); [print("   -",a[:110],b) for a,b in random.sample(ex4,min(14,len(ex4)))]
