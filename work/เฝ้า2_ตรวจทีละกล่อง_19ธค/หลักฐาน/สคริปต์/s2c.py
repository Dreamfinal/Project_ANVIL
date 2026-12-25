import pickle,json,zipfile,re,os
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
W="C:/Users/win11/Desktop/ANVIL/work/เฝ้า2_ตรวจทีละกล่อง_19ธค/หลักฐาน"; os.makedirs(W,exist_ok=True)
J,P,R=pickle.load(open("bk2/1af28754.pkl","rb"))
Z="C:/Users/win11/Desktop/ANVIL/data/backups/anvil-auto-20261219-002133.zip"; z=zipfile.ZipFile(Z); have=set(z.namelist())
PK={p["_id"]:p for p in P}; by=defaultdict(dict)
for p in P:
    o=p["origin"]
    if o.get("job"): by[o["job"]].setdefault(o["port"],p)
NAME={"b_v2w2_20a":"1.1","b_v2w2_20b":"1.2","b_v2w2_20c":"1.3","b_v2w2_21":"1.4","b_v2w2_22":"1.5","b_v2w2_24":"1.6","b_v2w2_20d":"1.7"}
KEEP=re.compile(r"(_คัดข่าว-|_กลุ่มผู้อ่าน-|_ผู้อ่าน-|_หัวหน้า-|ข่าวต้นทาง-|ใบงาน-|ใบงานผู้อ่าน-|พักงาน-|_หมวดเจาะ-|ใบจอดเฝ้า2-|ใบด่านขนาด-)[^/]*$")
rows=[];need={}
for j in J:
    if j["status"] not in("DONE","FAILED"): continue
    inp=[PK[i] for v in j["inputs"].values() for i in v if i in PK]
    names=[i["name"] for p in inp for i in p["items"]]
    m=next((re.search(r"ข่าวต้นทาง-([0-9a-f]{10})",n) for n in names if "ข่าวต้นทาง-" in n),None)
    code=m.group(1) if m else (inp[0].get("data") or {}).get("folder") if inp else None
    outs=by.get(j["_id"],{})
    port=next(iter(outs),None); p=outs.get(port)
    r={"กล่อง":NAME[j["box"]],"ข่าว":code,"ทาง":port,"เวลา":str(j["created_at"])[:19],"จบ":str(j.get("finished_at"))[:19],"token":(j.get("metrics") or {}).get("tokens",0),"วิ":(j.get("metrics") or {}).get("seconds",0),"ครั้ง":j["attempt"],"trace":j["trace"],"สถานะ":j["status"],"หัวข่าว":(((inp[0].get("data") or {}).get("values") or {}).get("title") if inp else None),"คิว":(((inp[0].get("data") or {}).get("values") or {}).get("คิว") if inp else None),
       "ผิดครั้งก่อน":[h.get("error","") for h in (j.get("history") or []) if h.get("error")],"note":j.get("note") or (j.get("result") or {}).get("note") if not isinstance(j.get("result"),str) else None,"ไฟล์":{}}
    for i in (p["items"] if p else []):
        if KEEP.search(i["name"]): r["ไฟล์"][i["name"]]=i["sha256"]; need[i["sha256"]]=1
    rows.append(r)
print(len(rows),"ไฟล์ต่างกัน",len(need),"หาไม่เจอ",sum(1 for s in need if "blobs/"+s not in have))
B={s:z.read("blobs/"+s) for s in need if "blobs/"+s in have}
pickle.dump((rows,B),open("bk2/rows.pkl","wb"))
with zipfile.ZipFile(W+"/ผลจริง_เฝ้า2v2_16-18ธค.zip","w",zipfile.ZIP_DEFLATED) as o:
    o.writestr("ตาราง.jsonl","\n".join(json.dumps(r,ensure_ascii=False) for r in rows)); [o.writestr("ไฟล์/"+s,b) for s,b in B.items()]
print(os.path.getsize(W+"/ผลจริง_เฝ้า2v2_16-18ธค.zip")); print(Counter((r["กล่อง"],r["ทาง"],r["สถานะ"]) for r in rows)); print(rows[300]); print({k:str(v)[:200] for k,v in J[300].items()})
