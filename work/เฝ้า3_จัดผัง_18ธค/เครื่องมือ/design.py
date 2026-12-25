import sys,json,subprocess,random,time; sys.stdout.reconfigure(encoding="utf-8")
import prep,build,score,pic
D,LD=prep.laid(); D=prep.only(D,prep.low(D)); N={n["id"]:n for n in D["nodes"]}; Z={n["id"]:n["n"][2:4] for n in LD["nodes"]}
class Lay:
    def __init__(s): s.p=subprocess.Popen(["node","many.mjs"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,encoding="utf-8")
    def __call__(s,L): s.p.stdin.write(json.dumps(L)+"\n"); s.p.stdin.flush(); return json.loads(s.p.stdout.readline())
lay=Lay()
B,G=231,165; PAD,TOP,BOT=290,150,90
CLEAR=[e["id"] for e in D["edges"] if e.get("lane")]
def sub(g):
    ids={g}|{n["id"] for n in D["nodes"] if n.get("parent")==g}; return prep.only(D,ids)
def size(g,P,padr=PAD):
    k=[i for i in P if i!=g]; return {"w":max(P[i]["x"]+Z[i][0] for i in k)+padr,"h":max(P[i]["y"]+Z[i][1] for i in k)+BOT}
def ev(g,P,d=None):
    P={**P,g:{**size(g,P)}}; L=build.build(d or sub(g),LD,P,("all",)); R=lay(L); s=score.score(L,R)
    return s,L,R,P
def cost(s): return s["จุดตัด"]*250+s["ท่อทับท่อ(px)"]*2+s["ท่อผ่านกล่อง"]*5000+s["วางไม่ได้"]*9000+s["ยาวรวม"]*.12
def ok(P,g,gap=55):
    k=[i for i in P if i!=g]
    for a in range(len(k)):
        x,y=P[k[a]]["x"],P[k[a]]["y"]; w,h=Z[k[a]]
        if x<PAD-80 or y<TOP-20: return False
        for b in k[a+1:]:
            X,Y=P[b]["x"],P[b]["y"]; W,H=Z[b]
            if x<X+W+gap and X<x+w+gap and y<Y+H+gap and Y<y+h+gap: return False
    return True
def climb(g,P,free,steps,seed=1,dx=(-160,-80,-40,40,80,160),dy=(-160,-80,-40,40,80,160)):
    rnd=random.Random(seed); d=sub(g); s=ev(g,P,d)[0]; c=cost(s); t=time.time()
    for k in range(steps):
        Q={i:dict(p) for i,p in P.items()}; grp=rnd.choice(free); grp=grp if isinstance(grp,tuple) else (grp,)
        ax=rnd.choice("xy"); v=rnd.choice(dx if ax=="x" else dy)
        for i in grp: Q[i][ax]+=v
        if not ok(Q,g): continue
        s2=ev(g,Q,d)[0]; c2=cost(s2)
        if c2<c: P,c,s=Q,c2,s2
    print(g,"ลอง",steps,round(time.time()-t),"วิ",s); return P
