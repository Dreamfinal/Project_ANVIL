"""จัดกลุ่ม "3 · แปล" ของเฝ้า 5 ให้โปร่ง (3 ธ.ค. 2569 · คุณTop: "กลุ่มแปล ด้วยแน่นเกิน ปรับที")

เดิม: นักแปล 26 กล่องห่างกันแค่ 30 · ระหว่าง 3.1 กับแถววาล์วมีที่ 110 ให้ท่อ 28 เส้น · ขวาของนักแปลมีที่ 120
ให้ท่อราว 52 เส้น (บทแปล 26 ขึ้นไปพอร์ตออก + พักงาน 26 ไป 3.28) หน้าจอวางท่อทีละเส้นห่างกัน 10 จึงเบียดกันหมด

ใหม่ (ซ้ายไปขวา): 3.1 แจกใบมอบหมาย · ทางท่อ 340 · วาล์ว (ตรงแถวนักแปลของมัน) · นักแปลเรียงตามลำดับพอร์ตของ 3.1
ห่างกัน 60 · ทางท่อ 560 · 3.28 พักงาน กึ่งกลางความสูง
กลุ่ม 4 และประตูส่งเว็บเลื่อนขวาตามความกว้างที่เพิ่ม · แก้แค่ตำแหน่ง ไม่แตะท่อ
ไม่ใส่ --go = ดูอย่างเดียว · --go เก็บ สำรอง_ก่อนจัดกลุ่ม3.json ก่อนแก้ · ย้อนกลับ: ย้อนจัดกลุ่ม3.py --go"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from api import QF, call, doc  # noqa: E402

H = Path(__file__).resolve().parent
G = "g_rn8zl1oy1"
HAND, PARK = "b_w5hand", "t_675rjc89e"

# ขนาดตามหน้าจอ (editor/src/model.ts): กล่องกว้าง 231 · ประตูกว้าง 165 สูง 82
LEFT, TOP, BOX_W, GATE_W, GATE_H = 290, 96, 231, 165, 82
HAND_LANE, VALVE_GAP, RIGHT_LANE, GAP_Y = 340, 120, 560, 60
EDGE, PAD = 40, 30

r0 = doc()
if r0["locks"]:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
d = r0["doc"]
N = {n["id"]: n for n in d["nodes"]}


def box_h(n):
    rows = max(len(n.get("inputs", [])), len(n.get("outputs", [])), 1)
    return 46 + (26 if n.get("notes") else 0) + 20 + rows * 24 + 10


hand_ports = [p["id"] for p in N[HAND]["outputs"]]
feeds = {}  # นักแปล -> (ลำดับพอร์ตบน 3.1, วาล์วหรือ None)
for e in d["edges"]:
    if e["from"]["node"] != HAND:
        continue
    to = N[e["to"]["node"]]
    i = hand_ports.index(e["from"]["port"])
    if to.get("kind") == "gate" and (to.get("gate") or {}).get("type") == "valve":
        nxt = [x for x in d["edges"] if x["from"]["node"] == to["id"]]
        feeds[nxt[0]["to"]["node"]] = (i, to["id"])
    elif to.get("kind") == "box" and to.get("parent") == G:
        feeds[to["id"]] = (i, None)
men = sorted(feeds, key=lambda t: feeds[t][0])
assert len(men) == 26, len(men)
kids = {n["id"] for n in d["nodes"] if n.get("parent") == G}
valves = {v for _, v in feeds.values() if v}
assert kids == {HAND, PARK, *men, *valves}, kids - {HAND, PARK, *men, *valves}

x_valve = LEFT + BOX_W + HAND_LANE
x_man = x_valve + GATE_W + VALVE_GAP
pos = {HAND: (LEFT, TOP)}
y = TOP
for t in men:
    pos[t] = (x_man, y)
    v = feeds[t][1]
    if v:  # ช่องเข้าของวาล์วตรงช่องเข้าของนักแปล (หัวกล่อง 46 + โน้ต 26 + หัวพอร์ต 20 · หัวประตู 52)
        pos[v] = (x_valve, y + 46 + (26 if N[t].get("notes") else 0) + 20 - 52)
    y += box_h(N[t]) + GAP_Y
bottom = y - GAP_Y
x_park = x_man + BOX_W + RIGHT_LANE
pos[PARK] = (x_park, (TOP + bottom) // 2 - GATE_H // 2)

g = N[G]
w = x_park + GATE_W + EDGE + 200   # พอร์ตออกของกลุ่มอยู่มุมขวาบน เว้นที่ให้ชื่อพอร์ตกับทางท่อเข้าพอร์ต
h = bottom + PAD
shift = w - g["w"]
right_of = [n for n in d["nodes"] if not n.get("parent") and n["x"] >= g["x"] + g["w"]]

ops = [{"k": "node", "id": i, "set": {"x": x, "y": y}} for i, (x, y) in pos.items()]
ops.append({"k": "node", "id": G, "set": {"w": w, "h": h}})
ops += [{"k": "node", "id": n["id"], "set": {"x": n["x"] + shift, "y": n["y"]}} for n in right_of]

print(f"กลุ่ม 3: {g['w']}×{g['h']} → {w}×{h} · เลื่อนขวา {shift:+}: {[n['label'] for n in right_of]} · การแก้ {len(ops)} ข้อ")
for i, (x, y) in sorted(pos.items(), key=lambda kv: (kv[1][0], kv[1][1])):
    print(f"  {N[i]['label']:<40} ({N[i]['x']},{N[i]['y']}) → ({x},{y})")
if "--go" not in sys.argv:
    sys.exit(0)

(H / "สำรอง_ก่อนจัดกลุ่ม3.json").write_text(json.dumps({"rev": r0["rev"], "doc": d}, ensure_ascii=False), encoding="utf-8")
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-w5tidy3", "epoch": r0["epoch"], "since": r0["rev"], "ops": ops,
                                          "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
N2 = {n["id"]: n for n in doc()["doc"]["nodes"]}
bad = [N[i]["label"] for i, (x, y) in pos.items() if (N2[i]["x"], N2[i]["y"]) != (x, y)]
bad += [g["label"]] if (N2[G]["w"], N2[G]["h"]) != (w, h) else []
print("ตำแหน่งที่ไม่ตรง:", bad or "ไม่มี")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
