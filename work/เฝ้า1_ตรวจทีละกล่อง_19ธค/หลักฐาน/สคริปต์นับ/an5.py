import json,sys,collections,pickle,re,datetime as dt,zipfile,unicodedata
S=sys.argv[1];C=collections.Counter
J,P=pickle.load(open(S+"/bk/da093f01.pkl","rb"));R=pickle.load(open(S+"/bk/R.pkl","rb"))
z=zipfile.ZipFile("../data/backups/anvil-auto-20261219-002133.zip")
H=[json.loads(l) for l in open(S+"/bk/da093f01_memory_hits.jsonl",encoding="utf8")]
print("gate hits",C((h["gate"],h["out"]) for h in H))
# metrics keys
j=next(j for j in J if j["box"]=="b_v2w1_41b" and j["metrics"].get("tokens"));print("metrics",{k:v for k,v in j["metrics"].items()})
# lists
lists={}
for p in P:
    o=p.get("origin")or{}
    if o.get("box")=="b_all_p85y4w63d":
        for it in p["items"]:
            if it["name"].endswith("รายการข่าว.md"): lists[o["job"]]=(p["created_at"],o["port"],it["sha256"],(p.get("data")or{}))
print("lists",len(lists))
L=sorted(lists.values(),key=lambda x:x[0])
seen={};
for at,po,sha,data in L:
    t=z.read("blobs/"+sha).decode("utf8")
    for m in re.finditer(r"^\d+\. (.+?) · (\S+) (\S*).*?— (https?://\S+)$",t,re.M):
        seen.setdefault(m.group(4),(at,m.group(1),m.group(2)))
print("urls listed",len(seen),"first",L[0][0],"last",L[-1][0])
print("last list:",z.read("blobs/"+L[-1][2]).decode("utf8")[:3800])
done=set()
cards={}
for p in P:
    o=p.get("origin")or{}
    if o.get("box")=="b_all_xu84tk63d":
        v=(p.get("data")or{}).get("values") or p.get("data") or {}
        cards[o["job"]]=(o["port"],p["created_at"],v,[i["name"] for i in p["items"]],p["items"][0]["sha256"] if p["items"] else None)
print("card jobs",len(cards),C(c[0] for c in cards.values()))
picked={c[2].get("url") for c in cards.values()}
print("picked urls",len(picked), "listed not picked",len([u for u in seen if u not in picked]))
bd=C();tot=C()
for u,(at,s,d) in seen.items():
    tot[(s)]+=1
    if u not in picked: bd[(d)]+=1
print("not picked by date",bd)
pk=C(seen[u][1] for u in picked if u in seen);print("site listed/picked",{s:(n,pk[s]) for s,n in tot.most_common()})
parks=[c for c in cards.values() if c[0]=="p_all_wbulxt63d"]
for c in parks[:40]:
    t=z.read("blobs/"+c[4]).decode("utf8",'replace'); m=re.search(r"เหตุผล: (.*)",t); u=re.search(r"https?://\S+?(?=>|\s)",t); print("  park",c[1].strftime("%d %H:%M"),(u.group(0) if u else "")[:70],"|",(m.group(1) if m else t)[:150])
pickle.dump((seen,cards),open(S+"/bk/list.pkl","wb"))
