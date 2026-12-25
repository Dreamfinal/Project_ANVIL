"""เฝ้า 4 กลุ่ม 5: ใครส่งมาก็ขึ้นลิงก์อ่านเลย ไม่รอสายอื่น (คุณTop 1 ธ.ค. 2569: "ถ้ามีคนอัพข่าว 1 อันมาปุ๊บ ก็ขึ้นเว็บไปเลย …
พอคนที่ 2 อัพขึ้นมาข่าวเดียวกัน ก็จะมาเติมในช่องคน2" → "เริ่มเลย")
- เอาเกต 5.1 (AND รวมสาย) ออก · ท่อจากกลุ่มทั้ง 4 ขา (สายนักเขียนคน1–4) ต่อตรงเข้า 5.2 ทำรีพอท ช่อง "รับ"
- กล่อง 5.2 ได้ ทำรีพอท.py ฉบับทีละชิ้น + report_page.py ใหม่ (lanes.py เดิม)
- แก้ผ่านห้องแก้ผังสด หน้าที่เปิดผังอยู่เห็นทันที · หยุดเองถ้ามีรอบรันยังไม่จบ มีคนเปิดตั้งค่ากล่องในกลุ่ม 5 หรือมีของค้างที่ 5.1
- สำรองผังกับกล่อง 5.2 ก่อนแก้ (สำรอง_ก่อนทีละชิ้น.json) · ไม่ใส่ --go = ดูอย่างเดียว
หมายเหตุ: lanes.py ทำจากขาของเกต 5.1 (make_lanes.py) · หลังจากนี้ไม่มีเกตแล้ว ถ้าเพิ่มสายนักเขียน ต้องแก้ lanes.py
(หรือ make_lanes.py) ให้รู้จักสายใหม่ ไม่ใช่รัน ติดตั้ง_4สาย.py"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

H = Path(__file__).resolve().parent
API = "http://127.0.0.1:8790"
F = "เฝ้า 4 เขียน"
QF = urllib.parse.quote(F)
AND, BOX, GROUP = "t_w4r_and", "b_w4r_report", "g_w4report"
SCRIPTS = ["ทำรีพอท.py", "report_page.py", "lanes.py"]
GO = "--go" in sys.argv
CID = "claude-readlink"
sys.stdout.reconfigure(encoding="utf-8")
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode("utf-8"))
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def up(name):
    data = (H / name).read_bytes()
    call("PUT", f"/api/blobs/{sha(data)}", raw=data, ctype="application/octet-stream")
    return {"name": name, "sha256": sha(data), "size": len(data)}


def room():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


# 1. nothing running, nobody editing group 5, nothing waiting at 5.1
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน")
rs = call("GET", f"/api/flows/{QF}/runs")
for x in (rs if isinstance(rs, list) else rs["runs"])[:30]:
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")
stock = call("GET", f"/api/flows/{QF}/stock")["boxes"]
for g in (AND, BOX):
    s = stock.get(g) or {}
    if s.get("here") or s.get("held") or s.get("ready"):
        sys.exit(f"มีของค้างที่ {g}: {s}")
r0 = room()
d = r0["doc"]
N = {n["id"]: n for n in d["nodes"]}
in5 = {i for i, n in N.items() if n.get("parent") == GROUP} | {GROUP}
if any(i in json.dumps(lk) for lk in r0["locks"] for i in in5):
    sys.exit(f"มีคนเปิดตั้งค่ากล่องในกลุ่ม 5 อยู่ {r0['locks']}")
if AND not in N:
    sys.exit("ไม่มีเกต 5.1 แล้ว (เปลี่ยนไปแล้ว?)")

# 2. the pipes: every leg into 5.1 now goes into 5.2 รับ; 5.1 and its pipe out go
legs = [e for e in d["edges"] if e["to"]["node"] == AND]
outs = [e for e in d["edges"] if e["from"]["node"] == AND]
assert len(legs) == 4 and all(e["from"]["node"] == GROUP for e in legs), legs
assert len(outs) == 1 and outs[0]["to"] == {"node": BOX, "port": "p_r_in"}, outs
leg_name = {p["id"]: p["name"] for p in N[AND]["inputs"]}
new_edges = [{"id": "e_w4r_direct" + str(k + 1), "from": e["from"], "to": {"node": BOX, "port": "p_r_in"}} for k, e in enumerate(legs)]
for e, ne in zip(legs, new_edges):
    print("ท่อ", leg_name.get(e["to"]["port"]), ":", e["id"], "→", ne["id"], "(กลุ่ม 5 ขา", e["from"]["port"], "→ 5.2 รับ)")
detail = ("สคริปต์ ไม่ใช้ AI: นักเขียนคนไหนส่งงานมาก็ทำรีพอทของคนนั้นทันที ไม่รอคนอื่น (หนึ่งชิ้น = หนึ่งนักเขียนของหนึ่งข่าว) · "
          "🔗 ลิงก์อ่านของ 5.3 รวมรีพอทของข่าวเดียวกันเป็นข่าวเดียว คนที่ส่งตามมาเติมในแท็บของตัวเอง · ขอ 🧭 เส้นทางของชิ้นจาก Server "
          "(piece-path) ฝังไฟล์ทุกไฟล์บนทาง เปิดอ่านนอกเครื่องได้")

# a dry compile of the new layout first
d2 = {**d, "nodes": [n for n in d["nodes"] if n["id"] != AND],
      "edges": [e for e in d["edges"] if e not in legs and e not in outs] + new_edges}
plain = lambda n: {**n, "executor": {k: v for k, v in n["executor"].items() if k != "agent"}} if isinstance(n.get("executor"), dict) else n  # noqa: E731
call("POST", "/api/compile", {**d2, "schema": "anvil-flow/1", "name": F, "nodes": [plain(n) for n in d2["nodes"]]})
print("ผังใหม่ compile ผ่าน ·", len(d["nodes"]), "→", len(d2["nodes"]), "กล่อง ·", len(d["edges"]), "→", len(d2["edges"]), "ท่อ")

# 3. 5.2's scripts
ex = N[BOX]["executor"]
ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [ex["agent"]["id"]]})["agents"][0]
have = {s["name"]: s["sha256"] for s in ag["def"].get("scripts") or []}
mine = {name: sha((H / name).read_bytes()) for name in SCRIPTS}
installed = {"ทำรีพอท.py": sha((H / "สำรอง_ทำรีพอท_ก่อนทีละชิ้น.py").read_bytes()),
             "report_page.py": sha((H / "สำรอง_report_page_ก่อนทีละชิ้น.py").read_bytes()), "lanes.py": mine["lanes.py"]}
print("5.2 ตอนนี้", {k: v[:10] for k, v in have.items()}, "· ใหม่", {k: v[:10] for k, v in mine.items()})
if ex["agent"]["rev"] != ag["rev"] or have != installed or ag["def"].get("main") != "ทำรีพอท.py":
    sys.exit("กล่อง 5.2 ไม่ใช่ฉบับที่ติดตั้งไว้ (มีคนแก้ไป) · ไม่แก้")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อแก้)")

(H / "สำรอง_ก่อนทีละชิ้น.json").write_text(json.dumps({"doc": d, "agent": ag}, ensure_ascii=False, indent=1), encoding="utf-8")
new = {**ag["def"], "scripts": [up(name) for name in SCRIPTS]}
r = call("PUT", f"/api/flows/{QF}/agents/{ag['id']}", {"def": new, "base": ag["rev"]})
r = r.get("agent", r)
ops = ([{"k": "edge", "id": e["id"], "v": None} for e in legs + outs]
       + [{"k": "edge", "id": e["id"], "v": {"from": e["from"], "to": e["to"]}} for e in new_edges]
       + [{"k": "node", "id": AND, "del": True},
          {"k": "node", "id": BOX, "set": {"detail": detail, "executor": {**r["def"], "agent": {"id": r["id"], "name": r["name"], "rev": r["rev"]}}}}])
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
d3 = room()["doc"]
N3 = {n["id"]: n for n in d3["nodes"]}
into = sorted(e["id"] for e in d3["edges"] if e["to"] == {"node": BOX, "port": "p_r_in"})
now = {x["name"]: x["sha256"] for x in N3[BOX]["executor"].get("scripts") or []}
print("5.1 หายแล้ว" if AND not in N3 else "5.1 ยังอยู่!", "· ท่อเข้า 5.2:", into, "· สคริปต์ 5.2", "ตรง" if now == mine else "ไม่ตรง!",
      "·", len(d3["nodes"]), "กล่อง", len(d3["edges"]), "ท่อ · ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
