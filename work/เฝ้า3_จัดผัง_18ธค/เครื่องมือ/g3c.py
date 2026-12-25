from design import *
g="g_v2w3_trunk"; k=int(sys.argv[1]); V=k%2
P=json.load(open(f"g3_{V}.json"))[1]; P={i:p for i,p in P.items() if i!=g}
if k in(2,3): # กล่องพักสองที่คนละคอลัมน์ ขยับคนยกคำขึ้นบน
    for i in("b_v2w3_quote","b_v2w3_write"): P[i]["y"]=TOP+(300 if k==2 else 700)
if k in(4,5): P["t_v2w3_unconf"]["y"]-=600 if k==4 else 1100
digs=tuple(i for i in N if i.startswith("b_v2w3_dig_"))
free=[("b_v2w3_quote","b_v2w3_write"),"t_v2w3_unconf","t_v2w3_hold3","b_v2w3_write","t_v2w3_cat",("b_v2w3_quote","b_v2w3_write","t_v2w3_unconf","t_v2w3_hold3")]
rnd=random.Random(k); d=sub(g); s,L,R,Q=ev(g,P,d); c=cost(s); t=time.time(); n=0
while time.time()-t<55:
    n+=1; Q={i:dict(p) for i,p in P.items()}; grp=rnd.choice(free); grp=grp if isinstance(grp,tuple) else(grp,); ax=rnd.choice("xyy"); v=rnd.choice((40,80,160,320,700))*rnd.choice((1,-1))
    for i in grp: Q[i][ax]+=v
    if not ok(Q,g): continue
    if max(Q[i]["y"]+Z[i][1] for i in Q)>max(Q[i]["y"]+232 for i in digs)+10: continue
    s2,L2,R2,F=ev(g,Q,d); c2=cost(s2)
    if c2<c: P,c,s,L,R=Q,c2,s2,L2,R2
print(k,n,s,{i:(P[i]["x"],P[i]["y"]) for i in P if "dig" not in i}); json.dump([c,{**P,g:size(g,P)}],open(f"g3c_{k}.json","w"))
pic.pic(L,R,{i:n["label"] for i,n in N.items()},f"g3c_{k}.svg",3)
