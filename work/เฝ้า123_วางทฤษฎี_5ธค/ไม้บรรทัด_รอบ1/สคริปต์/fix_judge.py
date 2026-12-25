import json, sys, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
API="http://127.0.0.1:8790"; L3="แล็บไม้บรรทัด เฝ้า 3"; q=urllib.parse.quote(L3)
def call(m,p,b=None):
    r=urllib.request.Request(API+p,method=m,data=None if b is None else json.dumps(b).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r,timeout=120) as x: return json.loads(x.read() or b"null")
md=open("judge_AGENTS.md",encoding="utf-8").read()
d=call("GET",f"/api/flows/{q}")
n=next(x for x in d["nodes"] if x["id"]=="b_ruler_judge")
aid=n["executor"]["agent"]["id"]
full=call("POST",f"/api/flows/{q}/agents/full",{"ids":[aid]})["agents"][0]
defn={**full["def"],"agents_md":md}
a=call("PUT",f"/api/flows/{q}/agents/{aid}",{"def":defn,"base":full.get("rev")})
a=a.get("agent") or a
n["executor"]={**defn,"agent":{"id":aid,"name":full["name"],"rev":a.get("rev")}}
n["outputs"]=[{"id":"out","name":"result"}]
call("PUT",f"/api/flows/{q}",d)
back=next(x for x in call("GET",f"/api/flows/{q}")["nodes"] if x["id"]=="b_ruler_judge")
print("saved", back["outputs"], back.get("ai_lock"), "apply_patch" in back["executor"]["agents_md"])
