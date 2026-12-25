import pickle,json,re,random
from collections import Counter
rows,B=pickle.load(open("bk2/rows.pkl","rb"))
def F(r,pre):
    for n,s in r["ไฟล์"].items():
        if n.split("/")[-1].startswith(pre):
            t=B[s].decode("utf8","replace"); return json.loads(t) if n.endswith(".json") else t
T="2026-12-17 22:15"
t15={r["ข่าว"]:r for r in rows if r["กล่อง"]=="1.5" and r["ทาง"]=="p_v2w2_22ok" and r["เวลา"]>=T}
t14={r["ข่าว"]:r for r in rows if r["กล่อง"]=="1.4"}
r=next(iter(t15.values())); print(F(r,"ใบงาน-")[:5200]); print("\n=======1.4\n",F(t14[r["ข่าว"]],"ใบงานผู้อ่าน-")[:4200])
print("พักงาน 1.5:"); [print("  ",x["หัวข่าว"],"|",(F(x,"พักงาน-") or "")[:500].replace("\n"," ")) for x in rows if x["กล่อง"]=="1.5" and x["ทาง"]=="p_v2w2_22park" and x["สถานะ"]=="DONE"]
