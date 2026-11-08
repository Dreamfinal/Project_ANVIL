"""ประกอบผัง "โรงงานหาข่าว" จาก AGENTS.md ทั้ง 9 ไฟล์ในโฟลเดอร์นี้ เป็นไฟล์ผัง examples/โรงงานหาข่าว.json

    server\\.venv\\Scripts\\python examples\\โรงงานหาข่าว\\สร้างผัง.py            # เขียนไฟล์ผังอย่างเดียว
    server\\.venv\\Scripts\\python examples\\โรงงานหาข่าว\\สร้างผัง.py --save     # และบันทึกเข้า Server (data/flows)

แก้ AGENTS.md ของกล่องไหนในโฟลเดอร์นี้แล้วรันใหม่ได้เลย (หรือแก้ในแผงขวาของกล่องบนหน้าจอโดยตรง)
"""

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "โรงงานหาข่าว"


def md(n: str) -> str:
    return next(HERE.glob(f"{n}-*.md")).read_text(encoding="utf-8")


def box(nid, n, label, x, y, ins, outs, internet=True, role="work", effort="medium"):
    return {"id": nid, "kind": "box", "parent": None, "label": label, "x": x, "y": y,
            "inputs": [{"id": f"i{k}", "name": p, "required": True} for k, p in enumerate(ins)],
            "outputs": [{"id": f"o{k}", "name": p} for k, p in enumerate(outs)],
            "executor": {"type": "agent", "provider": "codex", "agents_md": md(n), "internet": internet,
                         "role": role, "effort": effort},
            "trigger": "each", "concurrency": None, "requires": []}


nodes = [
    box("b1", "01", "1 คัดประเด็น", 0, 220, ["โจทย์"], ["ประเด็นที่จะหา", "ไม่หาต่อ"]),
    box("b2", "02", "2 วางแผนคำถาม", 340, 220, ["ประเด็น"], ["แผนหาข่าว"]),
    box("b3", "03", "3 แหล่งข่าว", 700, 20, ["แผน"], ["แหล่งข่าว"]),
    box("b4", "04", "4 เอกสารและหลักฐาน", 700, 220, ["แผน"], ["เอกสาร"]),
    box("b5", "05", "5 ร่องรอยการทำงานจริง", 700, 420, ["แผน"], ["ร่องรอย"]),
    {"id": "g_and", "kind": "gate", "parent": None, "label": "รวมทีม (รอครบ 4 อย่าง)", "x": 1060, "y": 200,
     "gate": {"type": "and", "mode": "pair"},
     "inputs": [{"id": "l1", "name": "แผน"}, {"id": "l2", "name": "แหล่งข่าว"}, {"id": "l3", "name": "เอกสาร"},
                {"id": "l4", "name": "ร่องรอย"}],
     "outputs": [{"id": "out", "name": "ออก"}]},
    box("b6", "06", "6 รวมแฟ้มและเติมบริบท", 1300, 220, ["ของจากทีม"], ["แฟ้มหลักฐาน"]),
    box("b7", "07", "7 ตรวจความพอของหลักฐาน", 1660, 220, ["แฟ้มหลักฐาน"], ["พอแล้ว", "หาเพิ่ม"], internet=False, role="qc"),
    box("b8", "08", "8 ค้นเพิ่มเจาะจง", 1660, 480, ["งานค้นเพิ่ม"], ["แฟ้มหลักฐาน"]),
    box("b9", "09", "9 สรุปแฟ้มข่าว", 2020, 220, ["แฟ้มหลักฐาน"], ["แฟ้มข่าว"], internet=False),
]
E = []


def edge(a, ap, b, bp, **kw):
    E.append({"id": f"e{len(E) + 1}", "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}, **kw})


edge("b1", "o0", "b2", "i0")
for b in ("b3", "b4", "b5"):
    edge("b2", "o0", b, "i0")
edge("b2", "o0", "g_and", "l1")
edge("b3", "o0", "g_and", "l2")
edge("b4", "o0", "g_and", "l3")
edge("b5", "o0", "g_and", "l4")
edge("g_and", "out", "b6", "i0")
edge("b6", "o0", "b7", "i0")
edge("b7", "o0", "b9", "i0")
edge("b7", "o1", "b8", "i0", maxHops=3)  # QC ส่งกลับไปค้นเพิ่มได้ไม่เกิน 2 รอบ (นับใน AGENTS.md) — 3 คือกันวนไม่จบ
edge("b8", "o0", "b7", "i0")

flow = {"schema": "anvil-flow/1", "name": NAME, "nodes": nodes, "edges": E}
out = HERE.parent / f"{NAME}.json"
out.write_text(json.dumps(flow, ensure_ascii=False, indent=2), encoding="utf-8")
print("เขียน", out, "กล่อง", sum(1 for n in nodes if n["kind"] == "box"))

if "--save" in sys.argv:
    req = urllib.request.Request("http://127.0.0.1:8790/api/flows/" + urllib.parse.quote(NAME), method="PUT",
                                 data=json.dumps(flow, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req).read()
    req = urllib.request.Request("http://127.0.0.1:8790/api/compile", method="POST",
                                 data=json.dumps(flow, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    r = json.loads(urllib.request.urlopen(req).read())
    print("บันทึกเข้า Server แล้ว · ตรวจผัง:", "ผ่าน" if r["ok"] else "มีจุดผิด",
          [f"{i['level']}: {i['message']}" for i in r.get("issues", [])])
