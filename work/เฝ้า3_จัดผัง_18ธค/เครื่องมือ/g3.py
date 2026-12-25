from design import *
import itertools
g="g_v2w3_trunk"; V=int(sys.argv[1])
digs=sorted([i for i in N if i.startswith("b_v2w3_dig_")],key=lambda i:int(N[i]["label"].split()[0].split(".")[1]))
step=302; colh=step*10+232; c0=PAD; c1=c0+G+240; c2=c1+B+330; c3=c2+B+200
P={i:{"x":c1,"y":TOP+k*step} for k,i in enumerate(digs)}; P["t_v2w3_cat"]={"x":c0,"y":TOP+(colh-401)//2}
mid=TOP+colh//2-116; top=TOP; bot=TOP+colh-143
# ที่วาง: คนยกคำ/คนเขียน · ยืนยันไม่ได้ · พักงาน
plans=[(top,bot-330,bot),(top,mid+300,bot),(mid,bot-330,bot),(mid,top,bot),(top,bot,bot-330),(mid,bot,top),(top+300,bot-330,bot),(top+900,bot-330,bot)]
best=None
for k,(q,u,h) in enumerate(plans):
    if k%2!=V: continue
    for ux,hx in ((c2+33,c2+33),(c2+33,c3+33),(c3+33,c2+33)):
        Q={**P,"b_v2w3_quote":{"x":c2,"y":q},"b_v2w3_write":{"x":c3,"y":q},"t_v2w3_unconf":{"x":ux,"y":u},"t_v2w3_hold3":{"x":hx,"y":h}}
        s,L,R,F=ev(g,Q)
        print(k,ux-c2,hx-c2,s["จุดตัด"],s["ท่อทับท่อ(px)"],s["ยาวรวม"],s["ท่อผ่านกล่อง"])
        if not best or cost(s)<cost(best[0]): best=(s,F,L,R)
print("ดีสุด",best[0]); json.dump([cost(best[0]),best[1]],open(f"g3_{V}.json","w")); pic.pic(best[2],best[3],{i:n["label"] for i,n in N.items()},f"g3_{V}.svg",3)
