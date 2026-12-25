from design import *
g="g_v2w3_trunk"; d=sub(g); out=[]
for k in (4,0):
    base={i:p for i,p in json.load(open(f"g3c_{k}.json"))[1].items() if i!=g}
    s,L,R,F=ev(g,base,d); out.append((s["จุดตัด"],k,"ตามที่หาได้",F))
    for qy in (None,1660,1500):
      for wx in (None,1520,1560,1600):
        for ux in (None,1136,1176,1209):
          for hx in (None,1519,1560,1633):
            Q={i:dict(p) for i,p in base.items()}
            if qy: Q["b_v2w3_quote"]["y"]=Q["b_v2w3_write"]["y"]=qy
            if wx: Q["b_v2w3_write"]["x"]=wx
            if ux: Q["t_v2w3_unconf"]["x"]=ux
            if hx: Q["t_v2w3_hold3"]["x"]=hx
            if not ok(Q,g,60) or (k==0 and not ux): continue
            s,L,R,F=ev(g,Q,d); out.append((s["จุดตัด"],k,(qy,wx,ux,hx),F))
    if k==4 and len(out)>190: break
out.sort(key=lambda t:t[0])
for o in out[:14]: print(o[:3],[(i[7:],p["x"],p["y"]) for i,p in o[3].items() if i in("b_v2w3_quote","b_v2w3_write","t_v2w3_unconf","t_v2w3_hold3")])
json.dump([o[3] for o in out[:14]],open("g3v.json","w")); print(len(out))
