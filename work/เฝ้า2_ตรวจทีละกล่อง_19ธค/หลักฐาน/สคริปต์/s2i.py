import sys,json,pickle,collections
sys.path.insert(0,"C:/Users/win11/Desktop/ANVIL/work/เฝ้า1_แก้ก้าว3-6_19ธค")
import importlib; M=importlib.import_module("เล่นย้อน45")
from เล่นย้อน45 import *
one=M.one
if __name__=="__main__":
    S="C:/Users/win11/AppData/Local/Temp/claude/s/673676184554/scratchpad"; BK=S+"/bk"
    z,V,D,card=load(); f=lambda d: REAL.fromtimestamp(int(d["$date"]["$numberLong"])/1000,TH) if isinstance(d["$date"],dict) else REAL.fromisoformat(d["$date"].replace("Z","+00:00"))
    L=[json.loads(l) for n in("note_hist","notes") for l in open(f"{BK}/da093f01_{n}.jsonl",encoding="utf8")];tr=sorted((f(h["at"]),h["text"]) for h in L if (h.get("note") or h["_id"])=="nt_84632fb3e1004554" and h.get("at"))
    rows,B=pickle.load(open(S+"/bk2/rows.pkl","rb")); T3="2026-12-17 23:20"
    ch={r["ข่าว"]:r for r in rows if r["กล่อง"]=="1.3" and r["เวลา"]>=T3 and r["สถานะ"]=="DONE"}; rd={r["ข่าว"]:r for r in rows if r["กล่อง"]=="1.1" and r["เวลา"]>="2026-12-17 22:15"}
    A=[(c,t["เวลา"],json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")),z.read(card[c]),([x for x in tr if x[0]<=when(t["เวลา"])] or tr[:1])[-1][1]) for c,t in V.items() if c in rd]
    with ProcessPoolExecutor(12) as ex: R={r["ข่าว"]:r for r in ex.map(one,A,chunksize=6)}
    OK=("คิวก","คิวข"); new={c for c,r in R.items() if r["ใหม่"] in OK}
    print("ข่าวที่เข้าเฝ้า 2 รุ่นปัจจุบัน",len(rd),"เฝ้า 1 ใหม่ยังเก็บ",len(new),collections.Counter(r["ใหม่"] for r in R.values()))
    print("ใน new → 1.1",collections.Counter(rd[c]["ทาง"] for c in new),"1.3",collections.Counter(ch[c]["ทาง"] for c in new if c in ch))
    P=[c for c in new if c in ch and ch[c]["ทาง"]=="p_20c_stop"]; json.dump({"new":sorted(new),"parked":P,"why":{c:R[c].get("ใหม่_why") for c in new}},open(S+"/bk2/new.json","w",encoding="utf8"),ensure_ascii=False)
    for c in P: print("  ",c[:4],V[c]["หัวข่าว"][:100])
    print("1.1 จอด ใน new"); [print("  ",V[c]["หัวข่าว"][:100]) for c in new if rd[c]["ทาง"]=="p_20a_stop"]
