import json,sys,collections,statistics as st,datetime as dt
S=sys.argv[1]
def un(o):
    if isinstance(o,dict):
        if len(o)==1:
            k,v=next(iter(o.items()))
            if k in("$numberInt","$numberLong"): return int(v)
            if k=="$numberDouble": return float(v)
            if k=="$date": return dt.datetime.fromtimestamp(un(v)/1000,dt.timezone(dt.timedelta(hours=7))) if not isinstance(v,str) else v
        return {k:un(v) for k,v in o.items()}
    if isinstance(o,list): return [un(x) for x in o]
    return o
for k,fl in(("da093f01","f1v2"),("3a9475c3","f1dev")):
    J=[un(json.loads(l)) for l in open(f"{S}/bk/{k}_jobs.jsonl",encoding="utf8")]
    P=[un(json.loads(l)) for l in open(f"{S}/bk/{k}_packets.jsonl",encoding="utf8")]
    import pickle;pickle.dump((J,P),open(f"{S}/bk/{k}.pkl","wb"))
    lab={x["id"]:x["label"] for x in json.load(open(f"{S}/{fl}.json",encoding="utf8"))["nodes"]}
    port={p["id"]:p["name"] for x in json.load(open(f"{S}/{fl}.json",encoding="utf8"))["nodes"] for p in x.get("outputs",[])}
    print("=====",k,min(j["created_at"] for j in J),max(j["created_at"] for j in J))
    g=collections.defaultdict(list)
    for j in J:g[j["box"]].append(j)
    for b,L in sorted(g.items(),key=lambda t:-len(t[1])):
        tk=[(j.get("metrics")or{}).get("tokens") or 0 for j in L]
        at=[j["attempt"] for j in L]
        sec=[(j.get("metrics")or{}).get("seconds") or 0 for j in L]
        print(b,lab.get(b,"?"),"jobs",len(L),dict(collections.Counter(j["status"] for j in L)),"tok",sum(tk),"avg",sum(tk)//len(L),"retry",sum(a>1 for a in at),"sec med",round(st.median(sec),1),"max",round(max(sec),1))
    c=collections.Counter((p["origin"].get("box") or p["origin"].get("gate") or "?",p["origin"].get("port")) for p in P)
    for (b,o),n in sorted(c.items(),key=lambda t:str(t)): print("   out",lab.get(b,b),"|",port.get(o,o),n)
