import json,sys,re,html,urllib.request,urllib.parse,os
sys.stdout.reconfigure(encoding="utf-8"); S=sys.argv[1]
norm=lambda s:re.sub(r"\s+","",s)
txt=lambda s:html.unescape(re.sub(r"<[^>]+>"," ",re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->"," ",s,flags=re.S))).replace("\xa0"," ")
rows=json.load(open(S+"/rows.json",encoding="utf-8")); L=[r for r in rows if r[2]>0]
conf=0; kind={"table":0,"list":0,"other":0}; empt=[]
tail=0
for r in rows:
    pg=open(f"{S}/pages/{r[0]}.html",encoding="utf-8",errors="replace").read(); md=norm(html.unescape(open(f"{S}/md/{r[0]}.md",encoding="utf-8").read()))
    m=re.search(r'<div class="content"><!-- body text -->(.*?)<hr\s*/?>',pg,re.S); b=m.group(1)
    # every bare paragraph present now must be in md: page unchanged since the run
    ps=[norm(txt(x)) for x in re.findall(r"<p\b[^>]*>(.*?)</p>",b,re.S)]; chg=[p for p in ps if p and p not in md]
    cells=[norm(txt(x)) for x in re.findall(r"<(?:td|li|th|h2|h4)\b[^>]*>(.*?)</(?:td|li|th|h2|h4)>",b,re.S)]
    miss=[c for c in cells if len(c)>6 and c not in md]
    if chg: print("page changed?",r[0],len(chg),chg[0][:80])
    if r[2]>0:
        if miss: conf+=1
        kind["table" if "table" in r[1] else "list" if "li" in r[1].split(",") else "other"]+=1
        if r[2]>=r[3]: empt.append((r[0],r[2],r[3],r[4][:60]))
    aft=pg[m.end():m.end()+20000]; aft=aft.split("tag is-light")[0]
    x=len(re.findall(r"<p\b",aft)); tail+=x>3
print(len(rows),"lost",len(L),"confirmed cells missing",conf,kind,"lost>=kept",len(empt)); [print(" ",e) for e in empt]
print("pages with many <p> after the hr:",tail)
A="http://127.0.0.1:8790"; Q=urllib.parse.quote("เฝ้า 1 เฝ้าคู่แข่ง"); get=lambda p:json.load(urllib.request.urlopen(A+p,timeout=60))
j=json.load(open("work/เฝ้า1_ด่านประตู_6ธค/รุ่น2.9/รอบจริง12ธค/ผล119ข่าว.json",encoding="utf-8")); print(type(j),len(j)); print(json.dumps(j[0] if isinstance(j,list) else list(j.items())[0],ensure_ascii=False)[:900])
n=get(f"/api/flows/{Q}/notes"); n=n if isinstance(n,list) else n.get("notes",n)
for x in n:
    if x.get("id")=="nt_143e45eaf5cd4203": t=json.dumps(x,ensure_ascii=False); print("NOTE",x.get("name"),t.count("https://"),t[:200])
