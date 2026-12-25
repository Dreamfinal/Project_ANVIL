import json,sys,re,time,urllib.request,html,os,collections
sys.stdout.reconfigure(encoding="utf-8")
S=sys.argv[1]; A="http://127.0.0.1:8790"
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36","Accept":"text/html,application/xhtml+xml","Accept-Language":"th,en;q=0.8"}
P=json.load(open(S+"/stock14.json",encoding="utf-8"))["pieces"]
txt=lambda s:" ".join(html.unescape(re.sub(r"<[^>]+>"," ",re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->"," ",s,flags=re.S))).replace("\xa0"," ").split())
rows=[];tagc=collections.Counter()
for p in P:
    u=p["data"]["values"]["url"]; i=u.rsplit("/",1)[1]; m=f"{S}/md/{i}.md"; g=f"{S}/pages/{i}.html"
    if not os.path.exists(m):
        sh=next(x["sha256"] for x in p["items"] if x["name"].endswith(".md"))
        open(m,"wb").write(urllib.request.urlopen(A+"/api/blobs/"+sh,timeout=60).read())
    if not os.path.exists(g):
        try: b=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read()
        except Exception as e: print("ERR",i,e); continue
        open(g,"wb").write(b); time.sleep(.4)
    pg=open(g,encoding="utf-8",errors="replace").read()
    b=re.search(r'<div class="content"><!-- body text -->(.*?)<hr\s*/?>',pg,re.S)
    if not b: rows.append((i,"NOBODY",0,0,p["data"]["values"]["title"],"")); continue
    full=b.group(1)
    rest=re.sub(r"<p\b[^>]*>.*?</p>|<figcaption\b[^>]*>.*?</figcaption>"," ",full,flags=re.S)
    lost=txt(rest); ts=[t for t in re.findall(r"<(table|pre|ul|ol|li|blockquote|h[1-6]|div|br|iframe|img|figure)\b",rest)]
    tagc.update(set(ts))
    md=open(m,encoding="utf-8").read().split("ไม่เรียบเรียงใหม่",1)[-1].strip()
    rows.append((i,",".join(sorted(set(ts))),len(lost),len(md),p["data"]["values"]["title"],lost[:160]))
json.dump(rows,open(S+"/rows.json","w",encoding="utf-8"),ensure_ascii=False)
print(len(rows),tagc)
for r in sorted(rows,key=lambda r:-r[2]):
    if r[2] or r[1]=="NOBODY": print(r)
