"""Put news into the ruler lab and press ▶ on the lab เฝ้า 2 (Luna high). The lab เฝ้า 3 starts by itself when the
work sheets arrive (its inbox autostart, set here). Only the lab factories are touched.
usage: start.py <news id> [<news id> …] [--go]"""
import json, sys, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
API = "http://127.0.0.1:8790"
L2, L3 = "แล็บไม้บรรทัด เฝ้า 2", "แล็บไม้บรรทัด เฝ้า 3"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read() or b"null")

ids = [a for a in sys.argv[1:] if not a.startswith("--")]
pieces = [p for p in json.load(open("pieces.json", encoding="utf-8")) if p["data"]["folder"] in ids]
assert len(pieces) == len(ids), "unknown news id"
print("news:", [p["data"]["values"]["title"][:50] for p in pieces])
if "--go" not in sys.argv:
    sys.exit("look only: add --go")
d = call("GET", "/api/flows/" + urllib.parse.quote(L3))
for n in d["nodes"]:
    if n["id"] == "t_v2_in_w3" and not n["gate"].get("autostart"):
        n["gate"]["autostart"] = True
        call("PUT", "/api/flows/" + urllib.parse.quote(L3), d)
        print("lab เฝ้า 3: autostart on")
print(call("POST", "/api/flows/" + urllib.parse.quote(L2) + "/inbox/import",
           {"inbox": "t_v2_in_w2", "pieces": pieces, "label": "ข่าวชุดไม้บรรทัด (จากเฝ้า 1 จริง 4–5 ธ.ค.)"}))
r = call("POST", "/api/runs", {"flow": L2, "inbox": True, "ai": LUNA})
print("run", r.get("run_id"), {k: v for k, v in r.items() if k != "run_id"})
