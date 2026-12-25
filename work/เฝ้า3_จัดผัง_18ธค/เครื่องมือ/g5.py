from design import *
g="g_v2w3_branch"; HG=190
X=[PAD]
def col(w):
    x=X[0]; X[0]+=w+HG; return x
c51,c52,cd=col(B),col(B),col(G)
t=[col(B) for _ in range(5)]          # 5.3 ข ค ง ฉ
cp=col(G); c54,c55,c56=col(B),col(B),col(B)
r0,r1=TOP,TOP+330; r2=r1+460
P={"b_v2w3_51":(c51,r0),"b_v2w3_52":(c52,r0),"t_v2w3_docway":(cd,r0),"b_v2w3_53":(t[0],r1),"b_v2w3_53k":(t[1],r1),"b_v2w3_53cut":(t[2],r1),
 "b_v2w3_53grow":(t[3],r1),"b_v2w3_53pick":(t[4],r1),"t_v2w3_rescue":(t[2]+30,r2-80),"b_v2w3_53end":(t[4],r2),"t_v2w3_treedone":(cp,r1+200),
 "t_v2w3_priceway":(cp,r0),"b_v2w3_54":(c54,r1),"b_v2w3_55":(c55,r1),"b_v2w3_56":(c56,r0),"t_v2w3_hold5":(c55,r2+60)}
P={i:{"x":x,"y":y} for i,(x,y) in P.items()}
s,L,R,Q=ev(g,P); print("แบบร่าง",s); lab={i:n["label"] for i,n in N.items()}
pic.pic(L,R,lab,"g5a.svg",2)
free=["t_v2w3_rescue","b_v2w3_53end","t_v2w3_treedone","t_v2w3_hold5","t_v2w3_priceway",("b_v2w3_54","b_v2w3_55"),"b_v2w3_56",("b_v2w3_53","b_v2w3_53k","b_v2w3_53cut","b_v2w3_53grow","b_v2w3_53pick"),"b_v2w3_53pick"]
best=min((climb(g,P,free,160,k) for k in range(3)),key=lambda p:cost(ev(g,p)[0]))
s,L,R,Q=ev(g,best); print("ดีสุด",s); pic.pic(L,R,lab,"g5b.svg",2); json.dump(Q,open("g5.json","w"))
