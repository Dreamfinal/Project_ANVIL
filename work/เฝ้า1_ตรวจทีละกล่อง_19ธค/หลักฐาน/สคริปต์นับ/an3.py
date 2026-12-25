import json,sys,collections,pickle,re,datetime as dt
S=sys.argv[1]
J,P=pickle.load(open(S+"/bk/da093f01.pkl","rb"));R=pickle.load(open(S+"/bk/R.pkl","rb"))
C=collections.Counter
B={};D={};T={}
for b,port,job,tr,at,nm,doc in R:
    if b=="b_v2w1_41": T[job]=(port,at,doc,tr)
    elif b=="b_v2w1_41b" and nm.startswith("_คัดข"): B[job]=(port,at,doc,tr)
    elif b=="b_v2w1_41c" : D.setdefault(job,[port,at,None,None,tr]);D[job][2 if nm.startswith("_คัดข") else 3]=doc
print("tag",len(T),"nv",len(B),"dup",len(D))
tok={j["_id"]:(j.get("metrics")or{}).get("tokens") or 0 for j in J}
NEW=dt.datetime(2026,12,17,22,15,tzinfo=dt.timezone(dt.timedelta(hours=7)))
for nm,f in(("2.10",lambda a:a<NEW),("2.11",lambda a:a>=NEW)):
    X=[v for k,v in B.items() if f(v[1])]
    print(nm,len(X),C(v[0] for v in X))
X=list(B.items())
pro=[k for k,v in X if (v[2].get("นโยบาย")or{}).get("โปรแกรมตัดสินเอง","").strip() and tok.get(k,0)==0]
print("decided by program, 0 tokens:",len(pro),C(B[k][0] for k in pro),"tag tokens spent on them",sum(tok[t] for t,v in T.items() if v[2]["ข่าว"] in {B[k][2]["ข่าว"] for k in pro}))
cut={v[2]["ข่าว"] for k,v in X if v[0]=="ทิ้ง"}
print("tag tokens total",sum(tok[t] for t in T),"on cut",sum(tok[t] for t,v in T.items() if v[2]["ข่าว"] in cut),len(cut))
# reasons 2.11
L=[v for k,v in X if v[1]>=NEW and v[0]=="ทิ้ง"]
def cat(d):
    r=d["เหตุผลบัตรคิว"]
    return re.split(r" · |:",r)[0][:70]
print("reasons 2.11",C(cat(v[2]) for v in L).most_common(15))
ns=[v for k,v in X if v[0]=="ทิ้ง" and v[2]["News Value"]["ผลกระทบ"]["มี"] and not v[2]["มีที่มา"]["มี"]]
print("impact yes, cut only for no source:",len(ns),C(v[2]["นโยบาย"]["ผล"] for v in ns))
for v in ns[-25:]: print("   ",v[1].strftime("%d %H:%M"),v[2]["title"][:110],"|",v[2]["นโยบาย"]["ชนิด"],v[2]["เว็บต้นทาง"])
# nation/user hit but dropped by policy
hid=[v for k,v in X if v[1]>=NEW and v[0] in("ทิ้ง","คิวรอ") and ((v[2]["นโยบาย"].get("เหตุใหญ่")or{}).get("เป็นเรื่องหลักของข่าว") and (v[2]["นโยบาย"]["เหตุใหญ่"].get("เกิดอะไร")!="ไม่มี") )]
print("big event main but dropped",len(hid))
for v in hid[:30]: print("   ",v[2]["title"][:110],"|",v[2]["นโยบาย"]["ชนิด"],"|",v[2]["นโยบาย"]["เหตุใหญ่"]["เกิดอะไร"][:30],"| src",v[2]["มีที่มา"]["มี"])
# single-reason moves
one=C()
for v in L:
    d=v[2]
    if d["นโยบาย"]["ผล"]!="ทิ้ง" and not d["News Value"]["ผลกระทบ"]["มี"]:
        mv=d["News Value"]["ผลกระทบ"]["การขยับ"]
        one["no moves" if not mv else " + ".join(sorted({re.sub(r"[\d.]+%","N%",m["ไม่นับเพราะ"])[:45] for m in mv}))]+=1
print("not-policy cuts 2.11:");[print("   ",n,k) for k,n in one.most_common(14)]
