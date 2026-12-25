"""เฝ้า 4: กลุ่ม "5 · ทำรีพอท" (คุณTop 29 พ.ย. 2569 "นายเพิ่มกล่อง "ทำรีพอท" เลย … งานอะไรที่ไหลเข้ากล่องนี้ มันจะกลายเป็น
รีพอท html ให้ export ไปอ่านได้" → "วางเลย") · ANVIL เฟส 7 ข้อ 222 (กล่องขอ piece-path) + ข้อ 223 (เกต AND ไม่ค้าง)

เป็นทางแยกออกมาอ่านเท่านั้น: ทางเดิมทุกเส้นต้องเหมือนเดิม (ไปทำรูป ไปกล่องเก็บ) มีแค่ทางใหม่เพิ่มเข้ากลุ่ม 5
  1 · ผ่าน (กรรมการ 1.4)  ─┐
                            ├→ 5.1 AND ครบทุกชิ้น → 5.2 ทำรีพอท → 5.3 รีพอท (กล่องเก็บ ให้ดาวน์โหลด)
  3.5 ผ่าน (สูตร 2) ───────┘                       └→ 5.4 พักงาน · ทำรีพอท
สำรองก่อน · ลองบนสำเนาก่อน (compile + เทียบเส้นทาง) · ไม่ใส่ --go = ดูอย่างเดียว"""
import hashlib
import json
import sys
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path

H = Path(__file__).resolve().parent
API = "http://127.0.0.1:8790"
F = "เฝ้า 4 เขียนและรูป"
QF = urllib.parse.quote(F)
G1, G3, JUDGE2 = "g_m884yuohm", "g_w4s2lane", "b_w4judge2"
G5, AND, BOX, STORE, HOLD = "g_w4report", "t_w4r_and", "b_w4r_report", "t_w4r_store", "t_w4r_hold"
LEG1, LEG2 = "ฉบับนักเขียนคนแรก", "ฉบับสูตร 2"  # = LANES ใน ทำรีพอท.py


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def upload(name):
    data = (H / name).read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    call("PUT", f"/api/blobs/{sha}", raw=data, ctype="application/octet-stream")
    return {"name": name, "sha256": sha, "size": len(data)}


go = "--go" in sys.argv
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน")
rs = call("GET", f"/api/flows/{QF}/runs")
rs = rs if isinstance(rs, list) else rs["runs"]
for x in rs[:10]:
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")
r0 = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-report", "ops": [], "selected": [], "want": []})
if r0["locks"]:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
d = r0["doc"]
N = {n["id"]: n for n in d["nodes"]}
E = {e["id"]: e for e in d["edges"]}
assert G5 not in N, "มีกลุ่ม 5 แล้ว"
port = lambda nid, name, side="outputs": next(p["id"] for p in N[nid][side] if p["name"] == name)  # noqa: E731
G1_PASS, J2_PASS = port(G1, "ผ่าน"), port(JUDGE2, "ผ่าน")
assert not N[G3]["outputs"], "กลุ่ม 3 มีช่องออกแล้ว: ดูผังก่อน"
(H / "สำรอง_ก่อนวางกลุ่ม5.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

# a box takes .py files only: the page goes in as a string of report_page.py, made fresh from template.html
(H / "report_page.py").write_text('"""หน้าตารีพอท: ทำจาก template.html โดย install.py · อย่าแก้ไฟล์นี้ แก้ template.html"""\nHTML = '
                                  + repr((H / "template.html").read_text(encoding="utf-8")) + "\n", encoding="utf-8")
scripts = [upload("ทำรีพอท.py"), upload("report_page.py")]
agent_def = {"type": "python", "scripts": scripts, "main": "ทำรีพอท.py", "packages": []}
ex = dict(agent_def)
if go:
    a = call("POST", f"/api/flows/{QF}/agents", {"name": "5.2 ทำรีพอท", "category": "5 · ทำรีพอท", "total": 1, "def": agent_def})
    ex = {**a["def"], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}
    print("Agent", a["id"], a["name"])

gx, gy = 900, 784  # below group 2 (ends y 689), right of group 3 (ends x 725)
ops = []
add = lambda nid, **s: ops.append({"k": "node", "id": nid, "set": {"id": nid, **s}, "new": True})  # noqa: E731
edge = lambda eid, a, ap, b, bp: ops.append({"k": "edge", "id": eid, "v": {"from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}})  # noqa: E731
ops.append({"k": "node", "id": G3, "set": {"outputs": [{"id": "p_g3pass", "name": "ผ่าน · สูตร2 → รีพอท"}]}})
add(G5, kind="group", parent=None, label="5 · ทำรีพอท", x=gx, y=gy, w=1300, h=360, collapsed=False,
    inputs=[{"id": "p_g5w1", "name": LEG1}, {"id": "p_g5w2", "name": LEG2}], outputs=[],
    detail="ให้บอสอ่าน: ฉบับที่ผ่านกรรมการของทั้งสองสายนักเขียน รวมเป็นรีพอท HTML ข่าวละไฟล์ (ต้นข่าว ข้อมูลที่โรงงานเจาะเพิ่ม คะแนน "
           "ใบประเมิน และ 🧭 เส้นทางทุกสถานี) · ดาวน์โหลดได้ที่ 5.3 · เป็นทางแยก ไม่เปลี่ยนทางไปทำรูป · ไม่ใช้ AI")
add(AND, kind="gate", parent=G5, label="5.1 รวมสองสายของข่าวเดียวกัน", x=60, y=110, gate={"type": "and", "mode": "all"},
    inputs=[{"id": "in_w1", "name": LEG1}, {"id": "in_w2", "name": LEG2}], outputs=[{"id": "out", "name": "ออก"}],
    detail="รอจนทั้งสองสายของข่าวนี้ในรอบรันเดียวกันเงียบแล้วจึงปล่อย · สายที่ไม่มาถึง (พักงาน ยังไม่ได้รัน) รีพอทบอกสถานีล่าสุดที่ไปถึง")
add(BOX, kind="box", parent=G5, label="5.2 ทำรีพอท", x=420, y=100, trigger="each", concurrency=None, requires=["piece-path"],
    inputs=[{"id": "p_r_in", "name": "รับ", "required": True}],
    outputs=[{"id": "p_r_out", "name": "รีพอท"}, {"id": "p_r_hold", "name": "พักงาน"}], on_fail="p_r_hold", executor=ex,
    detail="สคริปต์ ไม่ใช้ AI: ขอ 🧭 เส้นทางของชิ้นที่ได้รับจาก Server (piece-path) แล้วทำรีพอท HTML ข่าวละไฟล์ ฝังไฟล์ทุกไฟล์บนทาง เปิดอ่านนอกเครื่องได้ · "
           "ต้องใช้เครื่องรับงานรุ่นที่มีข้อ 222")
add(STORE, kind="gate", parent=G5, label="5.3 รีพอท · ให้บอสดาวน์โหลด", x=860, y=60, gate={"type": "store", "color": "#2e9d5b"},
    inputs=[{"id": "in", "name": "เข้า"}], outputs=[{"id": "out", "name": "ออก"}])
add(HOLD, kind="gate", parent=G5, label="5.4 พักงาน · ทำรีพอท", x=860, y=220, gate={"type": "store", "color": "#3d3b36"},
    inputs=[{"id": "in", "name": "เข้า"}], outputs=[{"id": "out", "name": "ออก"}])
edge("e_w4r_g1", G1, G1_PASS, G5, "p_g5w1")
edge("e_w4r_leg1", G5, "p_g5w1", AND, "in_w1")
edge("e_w4r_j2", JUDGE2, J2_PASS, G3, "p_g3pass")
edge("e_w4r_g3", G3, "p_g3pass", G5, "p_g5w2")
edge("e_w4r_leg2", G5, "p_g5w2", AND, "in_w2")
edge("e_w4r_and", AND, "out", BOX, "p_r_in")
edge("e_w4r_out", BOX, "p_r_out", STORE, "in")
edge("e_w4r_hold", BOX, "p_r_hold", HOLD, "in")

nd = {n["id"]: dict(n) for n in d["nodes"]}
ne = dict(E)
for o in ops:
    if o["k"] == "edge":
        ne[o["id"]] = {**o["v"], "id": o["id"]}
    elif o.get("new"):
        nd[o["id"]] = dict(o["set"])
    else:
        nd[o["id"]] = {**nd[o["id"]], **o["set"]}
trial = {"schema": "anvil-flow/1", "name": F, **d, "nodes": list(nd.values()), "edges": list(ne.values())}
c = call("POST", "/api/compile", trial)
bad = [(i["level"], i["code"], i["message"][:200]) for i in c["issues"] if i["level"] != "info"]
was = call("POST", "/api/compile", {"schema": "anvil-flow/1", "name": F, **d})
old_bad = {(i["level"], i["code"], i["message"][:200]) for i in was["issues"] if i["level"] != "info"}
new_bad = [b for b in bad if b not in old_bad]
print("ข้อผิดพลาด/คำเตือนใหม่ (ลองบนสำเนา):", new_bad or "ไม่มี", "· ที่มีอยู่เดิม", len(old_bad))
key = lambda cc: {k: sorted((x["box"], x["port"]) for x in v) for k, v in cc["routes"].items()}  # noqa: E731
kw, kc = key(was), key(c)
lost = {k: sorted(set(map(tuple, kw[k])) - set(map(tuple, kc.get(k, [])))) for k in kw}
lost = {k: v for k, v in lost.items() if v}
added = {k: sorted(set(map(tuple, kc[k])) - set(map(tuple, kw.get(k, [])))) for k in kc}
added = {k: v for k, v in added.items() if v}
print("เส้นทางเดิมที่หายหรือเปลี่ยน:", lost or "ไม่มี")
print("เส้นทางที่เพิ่ม:", json.dumps(added, ensure_ascii=False))
if new_bad or lost or any(not k.startswith((G1, "b_q4ump70e4", JUDGE2, AND, BOX)) for k in added):
    sys.exit("ไม่แก้: ผังใหม่มีข้อผิดพลาดใหม่ หรือเส้นทางเดิมเปลี่ยน หรือมีทางเพิ่มที่ไม่ได้ตั้งใจ")
if not go:
    print("ดูอย่างเดียว (ใส่ --go เพื่อวางจริง)")
    sys.exit()
r = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-report", "epoch": r0["epoch"], "since": r0["rev"], "ops": ops, "selected": [], "want": []})
print("ที่ห้องไม่รับ:", r.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
