"""จัดกลุ่ม "2 · ทำรูป" ของเฝ้า 5 ให้โปร่ง (3 ธ.ค. 2569 · คุณTop: "ตรงทำรูป นายจัดเรียงให้มันสวยงามหน่อยสิ มันคับแคบ อึดอัดมาก")

เดิม: กล่องห่างกัน 110 · Backup ห่างใต้กล่องแค่ 60 · 2.8 พักงานอยู่ใต้ 2.7 ท่อพักงาน 6 เส้นต้องเบียดผ่านแถว Backup
และท่อพักงานของ 2.7 ต้องวกกลับ

ใหม่ (ซ้ายไปขวา):
  แถวบน   2.1 → 2.2 → 2.3 → 2.4 → 2.5 → 2.6 → 2.7  ห่างกัน 170
  ทางท่อ   ช่องว่างใต้แถวบนสูง 190 ให้ท่อพักงานวิ่งไปทางขวาโดยไม่ทับอะไร
  2.8 พักงาน อยู่ขวาสุดของทางท่อ (ท่อพักงานทุกเส้นไหลไปข้างหน้า ไม่วกกลับ)
  แถวล่าง  Backup ใต้กล่องของมัน (กึ่งกลางตรงกัน)
กลุ่ม 3 4 และประตูส่งเว็บเลื่อนขวาตามความกว้างที่เพิ่ม · ไม่แตะท่อ ไม่แตะกล่องข้างใน (แค่ตำแหน่ง)
ไม่ใส่ --go = ดูอย่างเดียว · --go เก็บ สำรอง_ก่อนจัดกลุ่ม2.json ก่อนแก้ · ย้อนกลับ: ย้อนจัดกลุ่ม2.py --go"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from api import QF, call, doc  # noqa: E402

H = Path(__file__).resolve().parent
G2 = "g_8zhy8lv78"
LINE = ["b_irzehbwok", "b_gyqwo326b", "b_l69bj826b", "b_05bq8826b", "b_tfuw2726b", "b_w5pick", "b_w5alt"]  # 2.1 … 2.7
PARK = "t_p83zns26b"  # 2.8 พักงาน · ทำรูป
BAKS = {"t_weyx9dlw6": "b_irzehbwok", "t_6t1gwdfdr": "b_gyqwo326b", "t_hqxz112gq": "b_05bq8826b", "t_wzh91qyct": "b_tfuw2726b"}

# ขนาดตามหน้าจอ (editor/src/model.ts): กล่องกว้าง 231 · ประตูกว้าง 165 สูง 82 · หัวกลุ่ม+พอร์ตกลุ่มจบที่ y 122
LEFT, TOP, BOX_W, GAP = 290, 96, 231, 170
GATE_W, GATE_H = 165, 82
LANE = 190          # ทางท่อใต้แถวบน
RIGHT_ZONE, EDGE, PAD = 300, 20, 30

r0 = doc()
if r0["locks"]:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
d = r0["doc"]
N = {n["id"]: n for n in d["nodes"]}
kids = [n["id"] for n in d["nodes"] if n.get("parent") == G2]
assert sorted(kids) == sorted(LINE + [PARK] + list(BAKS)), "กลุ่ม 2 มีของไม่ตรงกับที่รู้จัก"
assert [N[i]["label"].split(" ")[0] for i in LINE] == [f"2.{k}" for k in range(1, 8)], [N[i]["label"] for i in LINE]


def box_h(n):
    rows = max(len(n.get("inputs", [])), len(n.get("outputs", [])), 1)
    return 46 + (26 if n.get("notes") else 0) + 20 + rows * 24 + 10


pos = {b: (LEFT + i * (BOX_W + GAP), TOP) for i, b in enumerate(LINE)}
row_bottom = TOP + max(box_h(N[b]) for b in LINE)
bak_y = row_bottom + LANE
for g, b in BAKS.items():
    pos[g] = (pos[b][0] + (BOX_W - GATE_W) // 2, bak_y)
last_right = pos[LINE[-1]][0] + BOX_W
pos[PARK] = (last_right + 130, row_bottom + (LANE - GATE_H) // 2)

g = N[G2]
w = max(last_right + RIGHT_ZONE, pos[PARK][0] + GATE_W + EDGE)
h = bak_y + GATE_H + PAD
shift = w - g["w"]
right_of = [n for n in d["nodes"] if not n.get("parent") and n["x"] >= g["x"] + g["w"]]

ops = [{"k": "node", "id": i, "set": {"x": x, "y": y}} for i, (x, y) in pos.items()]
ops.append({"k": "node", "id": G2, "set": {"w": w, "h": h}})
ops += [{"k": "node", "id": n["id"], "set": {"x": n["x"] + shift, "y": n["y"]}} for n in right_of]

print(f"กลุ่ม 2: {g['w']}×{g['h']} → {w}×{h} · เลื่อนขวา {shift:+}: {[n['label'] for n in right_of]} · การแก้ {len(ops)} ข้อ")
for i, (x, y) in sorted(pos.items(), key=lambda kv: (kv[1][1], kv[1][0])):
    print(f"  {N[i]['label']:<40} ({N[i]['x']},{N[i]['y']}) → ({x},{y})")
if "--go" not in sys.argv:
    sys.exit(0)

(H / "สำรอง_ก่อนจัดกลุ่ม2.json").write_text(json.dumps({"rev": r0["rev"], "doc": d}, ensure_ascii=False), encoding="utf-8")
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-w5tidy2", "epoch": r0["epoch"], "since": r0["rev"], "ops": ops,
                                          "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
N2 = {n["id"]: n for n in doc()["doc"]["nodes"]}
bad = [N[i]["label"] for i, (x, y) in pos.items() if (N2[i]["x"], N2[i]["y"]) != (x, y)]
bad += [N[G2]["label"]] if (N2[G2]["w"], N2[G2]["h"]) != (w, h) else []
print("ตำแหน่งที่ไม่ตรง:", bad or "ไม่มี")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
