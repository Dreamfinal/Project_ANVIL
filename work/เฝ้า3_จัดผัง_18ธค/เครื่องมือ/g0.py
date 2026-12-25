from design import *
g="g_w3dup"; a=PAD-40; HG=150
x2=a+B+HG; x3=x2+G+HG; x4=x3+B+HG
P={"b_w3dup_label":(a,TOP),"t_w3dup_mem":(x2,TOP+18),"b_w3dup_ai":(x3,TOP),"t_w3dup_dup":(x3+33,TOP+330),"t_w3dup_park":(x3+33,TOP+560)}
for name,ch in {"ล่าง":{}, "ขวา":{"t_w3dup_dup":(x4,TOP+300),"t_w3dup_park":(x3+33,TOP+330)}, "ซ้ำใต้เกต":{"t_w3dup_dup":(x2,TOP+330),"t_w3dup_park":(x3+33,TOP+330)}, "พักซ้าย":{"t_w3dup_dup":(x3+33,TOP+330),"t_w3dup_park":(x2,TOP+480)}}.items():
    Q={i:{"x":x,"y":y} for i,(x,y) in {**P,**ch}.items()}; s,L,R,F=ev(g,Q); print(name,s)
    json.dump([cost(s),F],open(f"g0_{name}.json","w"))
