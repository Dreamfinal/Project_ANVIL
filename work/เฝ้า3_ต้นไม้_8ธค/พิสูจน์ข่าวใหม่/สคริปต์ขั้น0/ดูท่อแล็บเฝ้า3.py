import json, sys, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/flows/" + urllib.parse.quote("แล็บไม้บรรทัด เฝ้า 3")))
f = d.get("flow", d)
lab = {}
for k in ("nodes", "gates", "ports", "groups", "stores", "valves", "notes"):
    for x in f.get(k, []) or []:
        if isinstance(x, dict) and "id" in x: lab[x["id"]] = x.get("label") or x.get("name") or k
print("top keys:", list(f.keys()))
for e in f.get("edges", []):
    s, t = e.get("source") or e.get("from"), e.get("target") or e.get("to")
    if isinstance(s, dict): s = s.get("node") or s.get("id")
    if isinstance(t, dict): t = t.get("node") or t.get("id")
    txt = f"{e.get('id')}: {s} ({lab.get(s,'?')}) -> {t} ({lab.get(t,'?')}) {e.get('sourceHandle','') or ''}"
    if any(k in str(s)+str(t) for k in ("v2w3", "stop", "w3")): print(txt)
