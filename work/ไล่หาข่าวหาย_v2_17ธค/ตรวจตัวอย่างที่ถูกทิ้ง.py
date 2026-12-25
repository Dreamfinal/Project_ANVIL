from lib import *
d=DB[1]
print(Counter((h["gate"],h.get("out")) for h in d.memory_hits.find()))
pats=["หุ้นโซลปิดร่วงกว่า 2%","ทองแดงปิดลบ 2.85","Micron-Apple","ราคาทองฟิวเจอร์ร่วงกว่า 2","ราคาน้ำมันโลกพุ่งกว่า 2","charge foreign tourists","data centre REITs fall","OpenAI's Skydive kicks","China, US agree to cooperate on chips"]
for p in uniq(d,"b_v2w1_41b","p_nv_cut"):
    t=p["data"]["values"]["title"]
    if not any(x in t for x in pats): continue
    f=files(p,"^_คัดข่าว|ต้นทาง"); j=json.loads([v for k,v in f.items() if k.startswith("_คัด")][0]); s=[v for k,v in f.items() if "ต้นทาง" in k][0]
    print("\n=====",t,"\nเหตุ:",j["เหตุผลบัตรคิว"]); print("ที่มา:",j["มีที่มา"]); n=j["นโยบาย"]; print("นโยบาย:",n["ชนิด"],n["เรื่องหลัก"],n["โปรแกรมตัดสินเอง"],n["ผล"])
    nv=j["News Value"]["ผลกระทบ"]; print("ขยับ:",json.dumps(nv["การขยับ"],ensure_ascii=False)[:900])
    i=s.find("## เนื้อข่าว"); print("ข่าว:",s[i:i+1300].replace("\r\n"," "))
W=defaultdict(list)
for p in uniq(DB[6],"post_news","out"):
    a=json.loads(json.loads(list(files(p,"ผลจากเว็บ").values())[0])["answer"]); W[a["id"]].append((p["created_at"],a["title"],a["slug"],a["created"]))
print()
for k,v in W.items():
    if len(v)>1: print(k,[(str(x[0])[11:16],x[1],x[3]) for x in v],v[0][2])
