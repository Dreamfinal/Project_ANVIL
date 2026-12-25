from lib import *
d=DB[2]
fl=d.flow_versions.find_one(sort=[("created_at",-1)])["flow"]
ports={(n["id"],o["name"]):o["id"] for n in fl["nodes"] for o in n.get("outputs") or []}
for b,nm,pat in (("b_v2w2_20a","จอด","ใบจอด"),("b_v2w2_20c","เขียนสั้น","^_หัวหน้า"),("b_v2w2_20c","หัวหน้าพัก","^_หัวหน้า")):
    print("\n=====",nm); C=Counter()
    for p in uniq(d,b,ports[(b,nm)]):
        if not files(p,pat): print("NOFILE",[i["name"] for i in p["items"]], [x[:700] for x in files(p,"ใบ|_ผู้อ่าน").values()][:2]); continue
        v=list(files(p,pat).values())[0]; t=p["data"]
        kh=json.loads(list(files(p,"^_คัดข่าว").values())[0])
        if pat=="ใบจอด":
            r=[l for l in v.split("\n") if "จอดเพราะ" in l][0]
        else: r=json.loads(v)["เหตุผล"]
        print("-",kh["title"][:100],"|",kh["คิว"],"|",r[:230])
    print([ (e["from"],e["to"]) for e in fl["edges"] if e["from"]["node"] in("t_v2w2_short","t_v2w2_stop","t_v2w2_chiefpark")])
# WCB
A=[];
for p in uniq(DB[6],"post_news","out"):
    r=json.loads(list(files(p,"ผลจากเว็บ").values())[0]); a=json.loads(r["answer"]); A.append((a,r["status"],p["created_at"]))
print("\nWCB",len(A),Counter(s for _,s,_ in A),Counter((a.get("created"),a.get("status"),a.get("needsReview")) for a,_,_ in A),"ids",len({a["id"] for a,_,_ in A}),"slugs",len({a["slug"] for a,_,_ in A}),Counter(a["language"]+"/"+a["country"] for a,_,_ in A), "warn",Counter(len(a["warnings"]) for a,_,_ in A))
print(Counter(w[:90] for a,_,_ in A for w in map(str,a["warnings"])).most_common(5))
print("\n--- F2 14 no file"); 
print("\n--- F4")
d=DB[4]
F=[j for j in d.jobs.find({"box":"b_9fa9rffrk","status":"FAILED"})]
e=F[0].get("error") or F[0]["history"][-1]["error"]; print(e[-500:])
ok=Counter(j["trace"] for j in d.jobs.find({"box":"b_9fa9rffrk","status":"DONE"})); bad=Counter(j["trace"] for j in F)
print("traces ok",len(ok),"bad",len(bad),"lost whole story",set(bad)-set(ok)); print("attempts",Counter(j["attempt"] for j in F),Counter((j.get("outcome") or j.get("routed_to") or "") for j in F))
print(Counter((j.get("error")or"").split(":")[1][:60] for j in F))
def rootsize(j): return sum(i["size"] for pid in sum(j["inputs"].values(),[]) for i in d.packets.find_one({"_id":pid})["items"])
print("size bad",sorted(rootsize(j) for j in F)); print("size ok",sorted(rootsize(j) for j in d.jobs.find({"box":"b_9fa9rffrk","status":"DONE"}))[-30:])
n=Counter(); 
for t in ok: n[ok[t]+bad[t]]+=1
print("articles per story",sorted(n.items()))
print("writers: 135 planned ->", {b:d.jobs.count_documents({"box":b}) for b in("b_yr4egu3df","b_7nb2pi288","b_uwxpfy1yq","b_glp_api")})
print(Counter(p.get("sent_to",{}).get("flow") for p in d.packets.find({"sent_to":{"$exists":True}})))
print(F[0]["created_at"],F[-1]["created_at"])
