"""เฝ้า 5 รูป-แปล Dev · เรียงเลขกรุ๊ปและกล่องใหม่ (คุณTop 19 ธ.ค. 2569 "เฝ้า 5 dev จัดชื่อเรียงเลขใหม่ด้วย")
แก้แค่ชื่อ คำอธิบาย ชื่อช่องของกรุ๊ป และชื่อ/หมวดของ Agent · ท่อ ตำแหน่ง การตั้งค่า สคริปต์ ไม่แตะ
ชื่อกล่องนักแปล 3.2–3.27 ไม่เปลี่ยน: w5_desk.py หาฉบับจากชื่อกล่อง
  python เรียงเลข.py [--go] [--คืน --go]   ไม่ใส่ --go = ดูอย่างเดียว · --คืน = กลับเป็นชื่อเดิมจาก ของเดิม.json"""
import json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; SAVE = H / "ของเดิม.json"; CID = "claude-names"
q = urllib.parse.quote("เฝ้า 5 รูป-แปล Dev", safe=""); GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
G = {1: "1 · บก.แปล สั่งงาน", 2: "2 · ทำรูป", 3: "3 · แปล", 4: "4 · ประกอบ"}
STEP = ["บก.ทำรูป", "นักเจาะภาพ", "ดาวน์โหลดและตรวจภาพอ้างอิง", "นักทำรูป", "จัดกรอบและส่ง WebP", "วางโลโก้เว็บ", "หยิบใบสั่งแปล", "คำบรรยายรูป", "พักงาน · ทำรูป"]
LANE = {"A": ["b_irzehbwok", "b_gyqwo326b", "b_l69bj826b", "b_05bq8826b", "b_tfuw2726b", "b_7m89ri181", "b_w5pick", "b_w5alt", "t_p83zns26b"],
 "B": ["b_zurh4cawu", "b_wt7o9wdj8", "b_j6nle83uz", "b_ceavles52", "b_7qwv6g6l3", "b_ccctvr181", "b_hy6jnftvg", "b_eft6sxrgx", "t_igjed1e1a"],
 "C": ["b_5md1zpp14", "b_kmfjtqp4a", "b_zwzhitzvs", "b_xnppipk0c", "b_b5sxlqoab", "b_i8ozpgkfh", "b_ycqhfcgyg", "b_9yg8sg61q", "t_3sdic2dtt"]}
ROWS = {  # กรุ๊ป 1, 3, 4 เลขเดิมเรียงอยู่แล้ว เปลี่ยนเฉพาะกรุ๊ป 2 (สามสายทำเหมือนกัน)
 2: ("g_8zhy8lv78", [("b_pn9fko5c9", "แจกคิว · ทำรูป"), *[(i, f"{nm} · สาย {k}") for k, ids in LANE.items() for i, nm in zip(ids, STEP)], ("t_edrp0be1a", "พักงาน · แจกคิวทำรูป")])}
VALVE = {"t_hbx3avoi1": "b_odqh9tde4", "t_eqpd6djk7": "b_3uzxwna19", "t_2wc85ni6s": "b_qhvdiva19", "t_wzu53wmh2": "b_k5m017de6", "t_7ep1mekcn": "b_goobxqbe1", "t_znauquqje": "b_xr08du6b4", "t_lxem0frvz": "b_5vgpy26b5"}
NAME = {"g_w5order": G[1], "g_rn8zl1oy1": G[3], "g_0vjbud09q": G[4], "g_v5eg8qup8": "ภาษาบนรูป (4.2–4.4)"}
PLAIN = {}
for g, (gid, rows) in ROWS.items():
    NAME[gid] = G[g]
    for i, (nid, nm) in enumerate(rows, 1): NAME[nid] = f"{g}.{i} {nm}"; PLAIN[nid] = (nm, G[g])
PICK = {k: NAME[ids[7]].split(" ")[0] for k, ids in LANE.items()}  # กล่องคำบรรยายรูปของสายนั้น
TEXT = {**{LANE[k][6]: [("มาใส่ชิ้นเดียวกับรูปให้ 2.7", "มาใส่ชิ้นเดียวกับรูปให้ " + PICK[k])] for k in LANE},
 "g_8zhy8lv78": [("2.1 บรีฟจากใบสั่งแปลของ 1.1 → 2.2 เจาะภาพ → 2.3 ดาวน์โหลด → 2.4 วาด → 2.5 WebP → 2.6 หยิบใบสั่งแปลจาก 🧭 เส้นทาง → 2.7 คำบรรยายรูป",
   "2.1 แจกคิวให้ 3 สายที่ทำเหมือนกัน (A 2.2–2.10 · B 2.11–2.19 · C 2.20–2.28) · แต่ละสาย: บรีฟจากใบสั่งแปลของ 1.1 → เจาะภาพ → ดาวน์โหลด → วาด → WebP → วางโลโก้ → หยิบใบสั่งแปลจาก 🧭 เส้นทาง → คำบรรยายรูป")]}
PORT = {"tp_4bgswa0f1": "2.1 แจกคิว · ใบสั่งแปล (จาก 1.1)"}
NUM = re.compile(r"(?<![\d.,])(2\.\d{1,2}[A-C]?(?:-2)?)(?![\d%])")
def call(m, p, b=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=60).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")
sync = lambda ops=(), r=None: call("POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
r = sync(); doc = r["doc"]; cur = {n["id"]: n for n in doc["nodes"]}
who = [p.get("name") for p in r.get("people") or [] if not str(p.get("cid")).startswith("claude")]
going = call("GET", f"/api/flows/{q}/going")["runs"]
if set(NAME) - set(cur): sys.exit(f"หยุด: ของในผังไม่ตรงกับแผน {set(NAME) - set(cur)}")
for i, n in cur.items():  # ของที่ไม่ได้อยู่ในแผน = ชื่อเดิม
    if n["kind"] == "group" and i not in NAME: sys.exit(f"หยุด: มีกรุ๊ปใหม่ {n['label']}")
pipes = {(e["from"]["node"], e["to"]["node"]) for e in doc["edges"]}
for k, ids in LANE.items():
    if ("b_pn9fko5c9", ids[0]) not in pipes or any((a, b) not in pipes for a, b in zip(ids[:8], ids[1:8])): sys.exit(f"หยุด: ท่อของสาย {k} ไม่ตรงกับแผน")
for v, b in VALVE.items():
    if (v, b) not in pipes: sys.exit(f"หยุด: วาล์ว {v} ไม่ได้ไปนักแปลที่คิดไว้")
    NAME[v] = "วาล์ว → " + cur[b]["label"].replace("นักแปล · ", "")
if {i for i, n in cur.items() if n.get("parent") == "g_8zhy8lv78"} != {i for i, _ in ROWS[2][1]}: sys.exit("หยุด: ของในกรุ๊ป 2 ไม่ตรงกับแผน")
top = {"g_w5order": G[1], "g_rn8zl1oy1": G[3], "g_0vjbud09q": G[4], "g_v5eg8qup8": G[4]}
for i, n in cur.items():
    if i not in NAME: NAME[i] = n["label"]
    if n["kind"] == "box" and i not in PLAIN: PLAIN[i] = (re.sub(r"^\d+\.\d+ ", "", n["label"]), top[n["parent"]])
AGENT = {n["executor"]["agent"]["id"]: PLAIN[i] for i, n in cur.items() if n["kind"] == "box" and (n.get("executor") or {}).get("agent")}
ags = {a["id"]: a for a in call("POST", f"/api/flows/{q}/agents/full", {"ids": list(AGENT)})["agents"]}
if BACK:
    old = json.loads(SAVE.read_text(encoding="utf-8")); sets, names = old["nodes"], old["agents"]
else:
    sets, names = {}, AGENT
    for i, n in cur.items():
        d = n.get("detail") or ""
        for a, b in TEXT.get(i, []):
            if d.count(a) != 1: sys.exit(f"หยุด: {n['label']} หาข้อความนี้ไม่เจอครั้งเดียว: {a}")
            d = d.replace(a, b)
        s = {"label": NAME[i]}
        if d != (n.get("detail") or ""): s["detail"] = d
        for side in ("inputs", "outputs"):
            new = [{**p, "name": PORT.get(p["id"], p.get("name"))} for p in n.get(side) or []]
            if n["kind"] == "group" and new != (n.get(side) or []): s[side] = new
        sets[i] = s
for i in NAME:
    if cur[i]["label"] != sets[i]["label"] or len(sets[i]) > 1: print(f"{cur[i]['label']}  →  {sets[i]['label']}" + ("   | คำอธิบาย: " + sets[i]["detail"] if "detail" in sets[i] else "") + ("   | ช่อง: " + str([p["name"] for k in ("inputs", "outputs") for p in sets[i].get(k, [])]) if {"inputs", "outputs"} & set(sets[i]) else ""))
print("เลขในคำอธิบายที่เหลือ:", [(sets[i]["label"], m) for i, n in cur.items() for m in NUM.findall(sets[i].get("detail", n.get("detail") or ""))])
print("Agent:", [(ags[i]["name"], v[0]) for i, v in names.items()]); print("คนในห้อง", who or "ไม่มี", "· ล็อก", r.get("locks") or "ไม่มี", "· รอบที่วิ่ง", len(going))
if not GO: sys.exit("ดูอย่างเดียว")
if who or r.get("locks"): sys.exit("ไม่ทำ: มีคนเปิดหน้านี้อยู่")
if not BACK:
    if SAVE.exists(): sys.exit("มี ของเดิม.json แล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({"nodes": {i: {k: cur[i].get(k) for k in s} for i, s in sets.items()}, "agents": {i: (a["name"], a.get("category") or "") for i, a in ags.items()}}, ensure_ascii=False, indent=1), encoding="utf-8")
s = sync([{"k": "node", "id": i, "set": v} for i, v in sets.items()], r); print("ห้องไม่รับ:", s.get("fix") or "ไม่มี")
call("POST", f"/api/live/{q}/flush", {})
for i, (nm, cat) in names.items(): call("PUT", f"/api/flows/{q}/agents/{i}", {"name": nm, "category": cat, "base": ags[i]["rev"]})
call("POST", f"/api/live/{q}/flush", {})
a = call("GET", f"/api/flows/{q}"); an = {n["id"]: n for n in a["nodes"]}
def bare(n, i): return {k: ({x: y for x, y in v.items() if x != "agent"} if k == "executor" and isinstance(v, dict) else v) for k, v in n.items() if k not in sets[i]}
print("ชื่อตรงแผน:", all(an[i].get(k) == v for i, s in sets.items() for k, v in s.items()), "· อย่างอื่นเหมือนเดิม:", all(bare(an[i], i) == bare(cur[i], i) for i in cur),
      "· ท่อเหมือนเดิม:", sorted(a["edges"], key=lambda e: e["id"]) == sorted(doc["edges"], key=lambda e: e["id"]))
now = {x["id"]: x for x in call("POST", f"/api/flows/{q}/agents/full", {"ids": list(AGENT)})["agents"]}
print("Agent ตั้งค่าเหมือนเดิม:", all(now[i]["def"] == ags[i]["def"] for i in now), [x["name"] for x in now.values()]); print("ตรวจผัง", call("GET", f"/api/flows/{q}/check")["counts"])
