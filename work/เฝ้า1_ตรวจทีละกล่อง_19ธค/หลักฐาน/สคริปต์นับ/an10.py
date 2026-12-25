import json,sys,collections,pickle,re,datetime as dt,unicodedata,urllib.request,urllib.parse
S=sys.argv[1];C=collections.Counter
R=pickle.load(open(S+"/bk/R.pkl","rb"));J,P=pickle.load(open(S+"/bk/da093f01.pkl","rb"))
seen,pk,ex=pickle.load(open(S+"/bk/list.pkl","rb"))
B={};D={};T={}
tok={j["_id"]:(j.get("metrics")or{}).get("tokens") or 0 for j in J}
for b,port,job,tr,at,nm,d in R:
    if b=="b_v2w1_41b" and nm.startswith("_คัดข"):B[d["ข่าว"]]=(port,at,d,tok[job])
    if b=="b_v2w1_41c" and nm.startswith("_คัดข"):D[d["ข่าว"]]=(port,at,d)
    if b=="b_v2w1_41":T[d["ข่าว"]]=(d,tok[job])
F=dt.datetime(2026,12,17,22,44,tzinfo=dt.timezone(dt.timedelta(hours=7)))
both=[(c,o) for c,o in ex if c in D and o in D and D[c][0]=="ไม่ซ้ำ" and D[o][0]=="ไม่ซ้ำ"]
print("both passed: before",sum(D[c][1]<F for c,o in both),"after",sum(D[c][1]>=F for c,o in both))
for c,o in both: print("   ",D[c][1].strftime("%d %H:%M"),B[c][2]["title"][:80],"| มีอะไรใหม่:",(D[c][2].get("มีอะไรใหม่")or"-")[:90],B[o][0],B[c][0])
# of exact repeats that both reached dup box, how many caught
r=[(c,o) for c,o in ex if c in D and o in D];print("repeats reaching dup box",len(r),"caught",sum(D[c][0]=="ซ้ำ" for c,o in r),"before",sum(D[c][0]=="ซ้ำ" and D[c][1]<F for c,o in r),"of",sum(D[c][1]<F for c,o in r),"after",sum(D[c][0]=="ซ้ำ" and D[c][1]>=F for c,o in r),"of",sum(D[c][1]>=F for c,o in r))
# bad banned words: how many pieces hidden on mining/gold/oilprice/decrypt
for h in("mining.com","gold.org","oilprice.com","decrypt.co","kitco.com","theblock.co"):
    x=[v for v in B.values() if v[2]["เว็บต้นทาง"]==h];print(h,len(x),"banned",x[0][2]["ชื่อที่ห้ามเอ่ย"][3:6] if x else "", "title has it",sum(any(b.lower() in v[2]["title"].lower() for b in v[2]["ชื่อที่ห้ามเอ่ย"]) for v in x))
# what-new types
wn=[(D[c][1],D[c][2]["มีอะไรใหม่"],D[c][2]["title"]) for c in D if D[c][0]=="ไม่ซ้ำ" and D[c][2].get("เรื่องเดียวกับ")]
print("continuing",len(wn));[print("   -",t[:80],"|",w[:130]) for a,w,t in sorted(wn)[::4]]
tt=sum(v[1] for v in T.values());print("tokens total M",(sum(tok.values()))/1e6,"tags for ก/ข only",sum(T[c][1] for c in B if B[c][0] in("คิวก","คิวข"))/1e6,tt/1e6)
print("final ก/ข after dup",sum(1 for c in D if D[c][0]=="ไม่ซ้ำ" and B[c][0] in("คิวก","คิวข")))
try:
    n="เฝ้า 1 เฝ้าคู่แข่ง Dev"
    f=json.load(open(S+"/f1dev.json",encoding="utf8"))
    q=urllib.request.Request("http://127.0.0.1:8790/api/compile",data=json.dumps(f).encode(),headers={"Content-Type":"application/json"},method="POST")
    print("compile",urllib.request.urlopen(q).read().decode()[:700])
except Exception as e: print("compile",e,getattr(e,"read",lambda:b"")()[:300].decode())
