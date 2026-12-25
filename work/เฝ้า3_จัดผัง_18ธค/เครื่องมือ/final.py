import sys,json; side=sys.argv[1]
import prep; _o=prep.laid; prep.laid=lambda s=None:_o(side)
from design import *
GG,GY,X0=300,3596,-3200
P={}
P.update(json.load(open("g0_ซ้ำใต้เกต.json"))[1])
t=json.load(open("g3c_4.json"))[1]; t["b_v2w3_write"]["x"]=1560; t["t_v2w3_hold3"]["x"]=1519
t["g_v2w3_trunk"]=size("g_v2w3_trunk",t); P.update(t)
P.update(json.load(open("g5.json")))
for g in("g_v2w3_core","g_v2w3_check"):  # สองกรุ๊ปนี้ท่อไม่ตัดกันอยู่แล้ว ข้างในไม่ขยับ
    P[g]={"w":N[g]["w"],"h":N[g]["h"]}
if "t_u4c5zcy30" in N:
    P["t_u4c5zcy30"]={"x":P["b_v2w3_56"]["x"]+33,"y":P["b_v2w3_56"]["y"]+300}
    P["g_v2w3_branch"]=size("g_v2w3_branch",{i:p for i,p in P.items() if N[i].get("parent")=="g_v2w3_branch"})
P["t_v2_in_w3"]={"x":X0,"y":GY+32}; x=X0+165+GG-60
for g in("g_w3dup","g_v2w3_trunk","g_v2w3_core","g_v2w3_branch","g_v2w3_check"):
    P[g]={"x":x,"y":GY,"w":round(P[g]["w"]),"h":round(P[g]["h"])}; x+=P[g]["w"]+GG
P["t_v2_send_w3"]={"x":x-40,"y":GY+32}
P={i:{k:round(v) for k,v in p.items()} for i,p in P.items()}
miss=[N[i]["label"] for i in N if i not in P and N[i].get("parent") not in("g_v2w3_core","g_v2w3_check")]; print(side,"ยังไม่มีที่วาง:",miss or "ไม่มี","· เกินมา:",set(P)-set(N) or "ไม่มี")
bad=[]; par={}
for i,n in N.items():
    if n["kind"]!="group": par.setdefault(n.get("parent"),[]).append(i)
for g,ks in par.items():
    q=lambda i:{**N[i],**P.get(i,{})}
    for a in range(len(ks)):
        A=q(ks[a]); w,h=Z[ks[a]]
        if g and (A["x"]<150 or A["y"]<100 or A["x"]+w>P[g]["w"]-100 or A["y"]+h>P[g]["h"]-40): bad.append(("ล้น",A["label"]))
        for b in ks[a+1:]:
            C=q(b); W,H=Z[b]
            if A["x"]<C["x"]+W+50 and C["x"]<A["x"]+w+50 and A["y"]<C["y"]+H+50 and C["y"]<A["y"]+h+50: bad.append(("ชิด",A["label"],C["label"]))
print("ทับ/ชิด/ล้น:",bad or "ไม่มี")
lab={i:n["label"] for i,n in N.items()}
L0=build.build(D,LD,{},()); print("ก่อน",score.score(L0,lay(L0)))
L=build.build(D,LD,P,("all",)); R=lay(L); print("หลัง",score.score(L,R,True)); pic.pic(L,R,lab,f"final_{side}.svg",4)
json.dump({"pos":P,"clear":CLEAR},open(f"plan_{side}.json","w"),ensure_ascii=False)
