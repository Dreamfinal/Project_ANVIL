import json,re,pickle,sys
from collections import Counter,defaultdict
from datetime import datetime,timedelta
def U(x):
    if isinstance(x,dict):
        if len(x)==1:
            k,v=next(iter(x.items()))
            if k in("$numberInt","$numberLong"):return int(v)
            if k=="$numberDouble":return float(v)
            if k=="$date":return (datetime(1970,1,1)+timedelta(milliseconds=U(v),hours=7)) if not isinstance(v,str) else v
        return {a:U(b) for a,b in x.items()}
    return [U(a) for a in x] if isinstance(x,list) else x
def L(k,t): return [U(json.loads(l)) for l in open(f"bk2/{k}_{t}.jsonl",encoding="utf8")]
if __name__=="__main__":
    for k in("1af28754","a398c36c"):
        J=L(k,"jobs");P=L(k,"packets");R=L(k,"receipts");pickle.dump((J,P,R),open(f"bk2/{k}.pkl","wb"))
        tok=defaultdict(list);sec=defaultdict(list);att=Counter()
        for j in J:
            m=j.get("metrics") or {}; tok[j["box"]].append(m.get("tokens",0));sec[j["box"]].append(m.get("seconds",0)); 
            if j["attempt"]>1: att[j["box"]]+=1
        print(k,"เวลา",min(j["created_at"] for j in J),max(j["created_at"] for j in J))
        for b in tok: print(b,"n",len(tok[b]),"tok รวม",sum(tok[b]),"เฉลี่ย",sum(tok[b])//max(1,sum(1 for x in tok[b] if x)),"0token",sum(1 for x in tok[b] if not x),"วิ",round(sum(sec[b])/len(sec[b])),"ทำซ้ำ",att[b])
        c=Counter((p["origin"].get("box"),p["origin"].get("port")) for p in P)
        for x,n in sorted(c.items(),key=str): print("  ",x,n)
        print({a:str(b)[:200] for a,b in R[-1].items()})
        fl=[j for j in J if j["status"]=="FAILED"]
        for j in fl: print("FAILED",j["box"],str(j.get("error"))[:300],str(j.get("history"))[:400])
