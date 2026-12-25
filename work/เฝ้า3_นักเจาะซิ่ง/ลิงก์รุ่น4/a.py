import json, sys, urllib.parse, urllib.request, urllib.error
API = "http://127.0.0.1:8790"
def q(s): return urllib.parse.quote(s)
def call(m, p, b=None, ok404=False):
    req = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8','replace')[:2000]}")
def doc(flow):
    return call("POST", f"/api/live/{q(flow)}/sync", {"cid": "claude-v2", "ops": [], "selected": [], "want": []})
def J(x, n=4000): print(json.dumps(x, ensure_ascii=False)[:n])
