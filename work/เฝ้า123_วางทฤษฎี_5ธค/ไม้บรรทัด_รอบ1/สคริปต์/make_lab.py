"""Make the two ruler lab factories as copies of เฝ้า 2 / เฝ้า 3 (ANVIL's own copy: flow + own Agents), then cut them
down to our lower line only. Nothing in them may send to a real factory."""
import json, sys, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
API = "http://127.0.0.1:8790"
L2, L3 = "แล็บไม้บรรทัด เฝ้า 2", "แล็บไม้บรรทัด เฝ้า 3"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"}

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read() or b"null")

def flow(name):
    return call("GET", "/api/flows/" + urllib.parse.quote(name))

def cut(d, keep_top):
    """keep only the nodes in keep_top (ids) and everything inside them; pipes between kept nodes only"""
    kids = {}
    for n in d["nodes"]:
        kids.setdefault(n.get("parent"), []).append(n["id"])
    keep = set()
    def add(i):
        keep.add(i)
        for c in kids.get(i, []):
            add(c)
    for i in keep_top:
        add(i)
    d["nodes"] = [n for n in d["nodes"] if n["id"] in keep]
    d["edges"] = [e for e in d["edges"] if e["from"]["node"] in keep and e["to"]["node"] in keep]
    return d

if "--go" not in sys.argv:
    print("look only: add --go"); sys.exit()
have = {p["name"] for p in call("GET", "/api/projects").get("projects", [])} if True else set()
for name, src in ((L2, "เฝ้า 2 ตั้งประเด็น"), (L3, "เฝ้า 3 เจาะข้อมูล")):
    if name not in have:
        print("copy", src, "->", name, call("POST", "/api/projects", {"name": name, "copy_from": src}))
# เฝ้า 2 lab: v3 group + its receive + send (to the lab เฝ้า 3)
d = cut(flow(L2), ["g_v2w2_g", "t_v2_in_w2", "t_v2_send_w2"])
for n in d["nodes"]:
    if n["id"] == "t_v2_send_w2":
        n["gate"]["factory"] = L3
        n["label"] = "ส่งไป แล็บไม้บรรทัด เฝ้า 3 · ใบงาน v2"
d["name"] = L2
call("PUT", "/api/flows/" + urllib.parse.quote(L2), d)
# เฝ้า 3 lab: groups 3-6 + receive; the send to เฝ้า 4 becomes a store that keeps the packs (ผลไม้บรรทัด)
d = cut(flow(L3), ["g_v2w3_trunk", "g_v2w3_core", "g_v2w3_branch", "g_v2w3_check", "t_v2_in_w3", "t_v2_send_w3"])
for n in d["nodes"]:
    if n["id"] == "t_v2_send_w3":
        n["gate"] = {"type": "store", "color": "#2f6f4f"}
        n["label"] = "ผลไม้บรรทัด · ชุดวัตถุดิบที่ออกจากเฝ้า 3"
        n["outputs"] = [{"id": "out", "name": "ออก"}]
d["name"] = L3
call("PUT", "/api/flows/" + urllib.parse.quote(L3), d)
for name in (L2, L3):
    d = flow(name)
    sends = [(n["label"], n["gate"].get("factory")) for n in d["nodes"] if (n.get("gate") or {}).get("type") == "send"]
    bad = [s for s in sends if s[1] in REAL]
    print(name, len(d["nodes"]), "nodes", len(d["edges"]), "pipes · sends:", sends, "· TO A REAL FACTORY:" if bad else "· none to a real factory", bad or "")
