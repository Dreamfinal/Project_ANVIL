"""เฝ้า 2 · ทำ ผังหลัง.json กับ เพิ่ม.json (ไม่แตะ Server · อ่านแค่ไฟล์ในเครื่อง)

ผังหลัง.json = ผังจริงล่าสุด (work/v2/_ของจริง_20261204_ก่อนติดตั้ง/เฝ้า 2 ตั้งประเด็น/ผัง.json) + กรุ๊ป "2 · ตั้งประเด็น v3"
เพิ่ม.json   = รหัสของใหม่ทั้งหมด (หน้าภาพผังใช้ทำสี · ติดตั้ง.py กับ ย้อนกลับ.py ใช้เป็นรายการของที่ใส่/เอาออก)

ของที่ใส่มาจากชุด B (work/v2/B_ตั้งประเด็น/กล่อง.json + ใหม่/) · ถ้าชุด B แก้ไฟล์ใน ใหม่/ ให้รันไฟล์นี้ใหม่ก่อนติดตั้ง
(ติดตั้ง.py เทียบ sha256 ของไฟล์ใน ใหม่/ กับผังหลังทุกครั้ง ไม่ตรง = ไม่ติดตั้ง)
รัน: PYTHONIOENCODING=utf-8 server/.venv/Scripts/python.exe "work/v2/ติดตั้ง/เฝ้า2/ทำผังหลัง.py"
"""
import copy
import hashlib
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
V2 = H.parents[1]
F = "เฝ้า 2 ตั้งประเด็น"
SNAP = V2 / "_ของจริง_20261204_ก่อนติดตั้ง" / F / "ผัง.json"
NEW = V2 / "B_ตั้งประเด็น" / "ใหม่"
SETB = json.loads((V2 / "B_ตั้งประเด็น" / "กล่อง.json").read_text(encoding="utf-8"))

# ---- รหัสตายตัว (กติกาเตรียมติดตั้ง.md) และรหัสใหม่ของเฝ้า 2 (ขึ้นต้น g_v2w2_ b_v2w2_ t_v2w2_ e_v2w2_)
RECV, SEND = "t_v2_in_w2", "t_v2_send_w2"
GRP, B21, B22, PARK = "g_v2w2_g", "b_v2w2_21", "b_v2w2_22", "t_v2w2_park"
INBOX_W3 = "t_v2_in_w3"  # เกตรับของเฝ้า 3 (ตายตัว)
GROUP_LABEL = "2 · ตั้งประเด็น v3"
AGENT_NAME = {B21: "2.1 บก.กลุ่มผู้อ่าน v3", B22: "2.2 บก.ตั้งประเด็น v3"}  # ห้ามชนของเดิม "2.1 บก.กลุ่มผู้อ่าน" ฯลฯ
FOLDER = {B21: "2.1 บก.กลุ่มผู้อ่าน", B22: "2.2 บก.ตั้งประเด็น"}
SETB_BOX = {B21: "@b21", B22: "@b22"}

BOX_W, GATE_W = 231, 165  # editor/src/model.ts
GATE_H, BOX_H = 82, 124   # สูงประมาณ (หัว + แถวพอร์ต 1–2 แถว)
GAP = 150                  # ระยะห่างจากของทีมด้านล่างสุด

sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def ref(path: Path) -> dict:
    b = path.read_bytes()
    return {"name": path.name, "sha256": sha(b), "size": len(b)}


def agent_def(nid: str) -> dict:
    """Agent ของกล่อง (แบบเดียวกับ 1.1 / 1.2 v2 ของทีม: Codex · AI คิดอย่างเดียว · ไม่ออกเน็ต · ไม่มีเครื่องมือเสริม)"""
    d = NEW / FOLDER[nid]
    sb = next(b for b in SETB["กล่อง"] if b["รหัส"] == SETB_BOX[nid])
    form = sb["executor"]["form"]
    out = {"type": "agent", "provider": "codex",
           "agents_md": (d / "AGENTS.md").read_bytes().decode("utf-8"),
           "extras": [], "answer": "form",
           "form": {"schema": ref(d / form["schema"]["name"]), "rules": ref(d / form["rules"]["name"])}}
    for f in sb["ไฟล์"]:  # sha ในกล่อง.json ของชุด B ต้องตรงกับไฟล์ตอนนี้
        got = sha((V2 / "B_ตั้งประเด็น" / f["ไฟล์"]).read_bytes())
        assert got == f["sha256"], f"{f['ไฟล์']} ไม่ตรง sha ใน กล่อง.json ของชุด B"
    return out


def size_of(n: dict) -> tuple[int, int]:
    k = n.get("kind")
    if k == "group":
        return int(n.get("w") or 400), int(n.get("h") or 260)
    if k == "gate":
        return GATE_W, GATE_H
    if k == "box":
        return BOX_W, BOX_H
    return 60, 60


def frame(n: dict) -> tuple[int, int, int, int]:
    w, h = size_of(n)
    return int(n.get("x") or 0), int(n.get("y") or 0), w, h


def overlap(a, b) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def build(snap: dict) -> tuple[dict, dict]:
    top = [n for n in snap["nodes"] if not n.get("parent")]
    bottom = max(f[1] + f[3] for f in map(frame, top))
    team_recv = next(n for n in top if n["id"] == "t_azq13y07b")
    team_grp = next(n for n in top if n["id"] == "g__0462ahb2a")
    team_send = next(n for n in top if n["id"] == "t_n88c9w047")
    y0 = (bottom + GAP + 9) // 10 * 10
    p = {"gin": "p_v2w2_gin", "gout": "p_v2w2_gout", "21in": "p_v2w2_21in", "21ok": "p_v2w2_21ok", "21park": "p_v2w2_21park",
         "22in": "p_v2w2_22in", "22ok": "p_v2w2_22ok", "22park": "p_v2w2_22park"}
    sb = {b["รหัส"]: b for b in SETB["กล่อง"]}
    gates = {g["รหัส"]: g for g in SETB["เกต"]}
    nodes = [
        {"id": RECV, "kind": "gate", "parent": None, "label": "รับ · ข่าวคัดแล้ว v2",
         "detail": gates["@recv"]["รายละเอียด"],
         "inputs": [], "outputs": [{"id": "out", "name": "ออก"}],
         "gate": {"type": "receive", "autostart": False}, "x": team_recv["x"], "y": y0 + 32},
        {"id": GRP, "kind": "group", "parent": None, "label": GROUP_LABEL, "detail": SETB["กรุ๊ป"]["รายละเอียด"],
         "x": team_grp["x"], "y": y0, "w": 1227, "h": 460, "collapsed": False,
         "inputs": [{"id": p["gin"], "name": "ข่าวคัดแล้ว"}], "outputs": [{"id": p["gout"], "name": "ใบงาน"}]},
        {"id": B21, "kind": "box", "parent": GRP, "label": sb["@b21"]["ป้าย"], "detail": sb["@b21"]["รายละเอียด"],
         "inputs": [{"id": p["21in"], "name": "ข้อเสนอข่าว", "required": True}],
         "outputs": [{"id": p["21ok"], "name": "ข้อเสนอพร้อมคำถามผู้อ่าน"}, {"id": p["21park"], "name": "พักงาน"}],
         "on_fail": p["21park"],
         "executor": {**agent_def(B21), "agent": {"id": "(สร้างตอนติดตั้ง)", "name": AGENT_NAME[B21]}},
         "trigger": "each", "concurrency": None, "requires": [], "x": 203, "y": 104},
        {"id": B22, "kind": "box", "parent": GRP, "label": sb["@b22"]["ป้าย"], "detail": sb["@b22"]["รายละเอียด"],
         "inputs": [{"id": p["22in"], "name": "ข้อเสนอ", "required": True}],
         "outputs": [{"id": p["22ok"], "name": "ใบงาน"}, {"id": p["22park"], "name": "พักงาน"}],
         "on_fail": p["22park"],
         "executor": {**agent_def(B22), "agent": {"id": "(สร้างตอนติดตั้ง)", "name": AGENT_NAME[B22]}},
         "trigger": "each", "concurrency": None, "requires": [], "x": 519, "y": 104},
        {"id": PARK, "kind": "gate", "parent": GRP, "label": gates["@park"]["ป้าย"], "detail": gates["@park"]["รายละเอียด"],
         "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
         "gate": {"type": "store", "color": "#3d3b36", "open": False}, "x": 837, "y": 300},
        {"id": SEND, "kind": "gate", "parent": None, "label": "ส่งไป เฝ้า 3 · ใบงาน v2", "detail": gates["@send"]["รายละเอียด"],
         "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [],
         "gate": {"type": "send", "factory": "เฝ้า 3 เจาะข้อมูล", "inbox": INBOX_W3}, "x": team_send["x"], "y": y0 + 100},
    ]
    E = lambda i, a, ap, b, bp: {"id": f"e_v2w2_{i}", "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}  # noqa: E731
    edges = [E(1, RECV, "out", GRP, p["gin"]),
             E(2, GRP, p["gin"], B21, p["21in"]),
             E(3, B21, p["21ok"], B22, p["22in"]),
             E(4, B21, p["21park"], PARK, "in"),
             E(5, B22, p["22ok"], GRP, p["gout"]),
             E(6, B22, p["22park"], PARK, "in"),
             E(7, GRP, p["gout"], SEND, "in")]
    # ไม่ทับของทีม: กรอบของ node ระดับบนทุกตัว
    have = {n["id"] for n in snap["nodes"]} | {e["id"] for e in snap["edges"]}
    clash = [x["id"] for x in nodes + edges if x["id"] in have]
    assert not clash, f"รหัสซ้ำกับผังจริง: {clash}"
    for n in nodes:
        if n["parent"] is None:
            hit = [t["id"] for t in top if overlap(frame(n), frame(t))]
            assert not hit, f"{n['label']} ทับ {hit}"
    after = copy.deepcopy(snap)
    after["nodes"] += nodes
    after["edges"] += edges
    add = {
        "_อธิบาย": "ของที่ ติดตั้ง.py ใส่ในเฝ้า 2 ตั้งประเด็น (ทำโดย ทำผังหลัง.py) · ย้อนกลับ.py เอาออกเฉพาะรหัสในไฟล์นี้",
        "โรงงาน": F,
        "nodes": [n["id"] for n in nodes],
        "edges": [e["id"] for e in edges],
        "แตะของทีม": [],
        "วาล์ว": [{"รหัส": PARK, "ป้าย": gates["@park"]["ป้าย"], "เปิด": False,
                   "เหตุผล": "ช่องออกของกล่องพักงานปิดไว้ ของที่พักรอคนมาดู ไม่ไหลต่อเอง (แบบเดียวกับ 1.3 พักงานของทีม)"}],
        "ข้ามเฝ้า": [{"รหัส": RECV, "ชนิด": "รับ", "ปลาย": "เฝ้า 1 เฝ้าคู่แข่ง · t_v2_send_w1 (ส่งไป เฝ้า 2 · ข่าวคัดแล้ว v2)",
                      "เริ่มเอง": False},
                     {"รหัส": SEND, "ชนิด": "ส่ง", "ปลาย": f"เฝ้า 3 เจาะข้อมูล · {INBOX_W3} (รับ · ใบงาน v2)"}],
        "Agent ที่จะสร้าง": [{"กล่อง": nid, "ชื่อ": AGENT_NAME[nid], "กลุ่มในคลัง": GROUP_LABEL} for nid in (B21, B22)],
        "ตำแหน่ง": {"บนสุดของกรุ๊ปใหม่": y0, "ล่างสุดของของทีม": bottom},
    }
    return after, add


if __name__ == "__main__":
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    after, add = build(snap)
    (H / "ผังหลัง.json").write_text(json.dumps(after, ensure_ascii=False, indent=1), encoding="utf-8")
    (H / "เพิ่ม.json").write_text(json.dumps(add, ensure_ascii=False, indent=1), encoding="utf-8")
    print("เขียน ผังหลัง.json และ เพิ่ม.json แล้ว · ของใหม่", len(add["nodes"]), "โหนด", len(add["edges"]), "ท่อ")
