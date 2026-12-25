from lib import *
import random
CUT=dt.datetime(2026,12,17,0,45)
def fl(n): return DB[n].flow_versions.find_one(sort=[("created_at",-1)])["flow"]
def T(n,box,name):
    pid=[o["id"] for x in fl(n)["nodes"] if x["id"]==box for o in x["outputs"] if o["name"]==name][0]
    return set(DB[n].packets.distinct("trace",{"origin.box":box,"origin.port":pid,"created_at":{"$lt":CUT}}))
def S(n,box): return len(DB[n].jobs.distinct("trace",{"box":box,"status":"DONE","finished_at":{"$lt":CUT}}))
print("F1: sheets",len(T(1,"b_all_xu84tk63d","ข่าว")),"park",len(T(1,"b_all_xu84tk63d","พักงาน")),"judged",S(1,"b_v2w1_41b"))
a={k:T(1,"b_v2w1_41b",k) for k in("คิวก","คิวข","คิวรอ","ทิ้ง")}; print({k:len(v) for k,v in a.items()}, "uniq",len(T(1,"b_v2w1_41c","ไม่ซ้ำ")),"dup",len(T(1,"b_v2w1_41c","ซ้ำ")))
print("F2",{k:len(T(2,b,k)) for b,k in(("b_v2w2_20a","กลุ่มผู้อ่าน"),("b_v2w2_20a","จอด"),("b_v2w2_20c","ไปเจาะ"),("b_v2w2_20c","เขียนสั้น"),("b_v2w2_20c","หัวหน้าพัก"),("b_v2w2_24","ผ่าน"))})
print("F3 ok",len(T(3,"b_v2w3_62","หลักฐาน")),"fail",DB[3].jobs.count_documents({"status":"FAILED"}))
print("live jobs",{n:DB[n].jobs.count_documents({"status":{"$in":["READY","CLAIMED","HELD"]}}) for n in DB})
# categories
d=DB[1]; cat=Counter(); cats=defaultdict(list); site=defaultdict(Counter); tp=Counter()
passed=T(1,"b_v2w1_41c","ไม่ซ้ำ")
for port in("p_nv_cut","p_nv_a","p_nv_b","p_nv_w"):
    for p in uniq(d,"b_v2w1_41b",port):
        if p["created_at"]>=CUT: continue
        j=json.loads(list(files(p,"^_คัดข่าว").values())[0]); r=j["เหตุผลบัตรคิว"]; s=j["เว็บต้นทาง"]
        site[s][port]+=1
        if port!="p_nv_cut": continue
        if r.startswith("ข่าวไม่ได้บอก"): k="1 ไม่มีเงินขยับ"
        elif r.startswith("นโยบาย"): 
            k="2 นโยบาย"; tp[re.sub(r"นโยบายบรรณาธิการไม่ทำข่าวชนิด ","",r).split(" · ")[0]]+=1
        elif r.startswith("การขยับ"):
            k="3 มีเงินขยับแต่ไม่นับ"
        elif r.startswith("ข่าวไม่บอกว่าข้อมูล"): k="4 ไม่บอกที่มา"
        else: k="5 "+r[:60]
        cat[k]+=1; cats[k].append((j["title"],s,r))
print(cat,sum(cat.values())); print(tp)
for s,v in sorted(site.items(),key=lambda x:-sum(x[1].values())): print(s,sum(v.values()),"ก/ข",v["p_nv_a"]+v["p_nv_b"],"รอ",v["p_nv_w"])
random.seed(4)
for k in sorted(cats):
    print("\n##",k); 
    for t,s,r in random.sample(cats[k],min(len(cats[k]),28 if k[0] in "13" else 16)): print(" -",t[:105],"|",r[:170] if k[0]!="1" else "")
print("\n2% cut:")
for k in cats:
    for t,s,r in cats[k]:
        if re.search(r"[2-9](\.\d+)?%|ร่วงกว่า|พุ่ง",t) and "ราคา" in r: print(" -",t[:120],"|",r[-200:])
# stores
for n in(2,3,4,1):
    q=Counter(p["sink_port"] for p in DB[n].packets.find({"sink":True,"kept":True},{"sink_port":1})); lab={x["id"]:x["label"] for x in fl(n)["nodes"]}
    print(n,{lab.get(k.split(":")[0],k):v for k,v in q.items()}, "deletes",[(x["by"],lab.get(x["node"]),x["n"],str(x["at"])) for x in DB[n].stock_log.find({"act":"delete"})][:8])
th=set();nt=Counter()
for p in uniq(DB[6],"post_news","out"):
    a=json.loads(json.loads(list(files(p,"ผลจากเว็บ").values())[0])["answer"]); 
    if a["language"]=="th": th.add(a["id"])
    if not a["created"]: print("updated",a["id"],a["language"],a["title"])
print("thai pages",len(th)); print("last post",max(p["created_at"] for p in DB[6].packets.find({"origin.box":"post_news"})))
