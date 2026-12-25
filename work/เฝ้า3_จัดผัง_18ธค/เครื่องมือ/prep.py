"""ขนาดจริง + ขนาดของกรุ๊ปเช็กซ้ำ (เทียบจากกล่องแบบเดียวกัน) + 5.2 ที่เพิ่งติด Note (สูงขึ้น 26) → laid ที่ใช้วางเส้น"""
import json
def laid(side="v2"):
    l=json.load(open("laid_v2.json",encoding="utf8")); d=json.load(open(f"../doc3_{side}.json",encoding="utf8")); N={n["id"]:n for n in d["nodes"]}
    R={n["id"]:n for n in l["nodes"]}
    r=R["b_v2w3_52"]; x,y,w,h,*p=r["n"]
    r["n"]=[x,y,w,max(h+26,234)]+[v if k%2==0 else v+26 for k,v in enumerate(p)]
    tw=lambda n,kin: None
    def mk(i,w,h,outs,ins,ox,oy0,ix,iy0):
        P=[]
        for k in range(len(outs)): P+=[ox,oy0+24*k]
        for k in range(len(ins)): P+=[ix,iy0+24*k]
        s="|".join(["0",N[i].get("parent") or "",",".join(f"out:{o}" for o in outs),",".join(f"in:{o}" for o in ins)])
        R[i]={"id":i,"s":s,"n":[0,0,w,h]+P}
    for i in N:
        if i in R: continue
        n=N[i]; outs=[p["id"] for p in n.get("outputs") or []]; ins=[p["id"] for p in n.get("inputs") or []]
        if n["kind"]=="box": mk(i,231,160+24*len(outs),outs,ins,224.8,78.2,-.8,78.2)
        elif n["kind"]=="gate":
            t=n["gate"]["type"]
            if t in("store","backup"): mk(i,165,143,outs,ins,157.5,90.5,-3.5,90.5)
            else: mk(i,165,160,outs,ins,158.2,59.8,-4.2,59.8)
        else:
            w,h=n["w"],n["h"]
            R[i]={"id":i,"s":f"0||gin:{ins[0]}:inner,gout:{outs[0]}|gout:{outs[0]}:inner,gin:{ins[0]}","n":[0,0,w,h,100.8,92.8,w-6.8,91.8,w-121.8,92.8,-4.2,91.8]}
    return d,{"nodes":[v for k,v in R.items() if k in N],"pipes":l.get("pipes",[])}
def low(d):
    N={n["id"]:n for n in d["nodes"]}
    top=lambda i: i if not N[i].get("parent") else top(N[i]["parent"])
    return {i for i in N if N[top(i)]["y"]>3000}
def only(d,keep):
    return {**d,"nodes":[n for n in d["nodes"] if n["id"] in keep],"edges":[e for e in d["edges"] if e["from"]["node"] in keep and e["to"]["node"] in keep]}
