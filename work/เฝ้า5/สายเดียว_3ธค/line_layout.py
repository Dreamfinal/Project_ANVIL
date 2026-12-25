"""ผังสายเดียวของเฝ้า 5 (3 ธ.ค. 2569 · แผน ../ตรวจ2.1_3ธค/แผนทำให้แข็งแรง_3ธค.md ทาง ข) · ใช้ร่วมกันโดย ลองผัง.py lab.py และ ติดตั้ง.py

รับจาก เฝ้า 4 → 1.1 บก.แปล → 2.1 … 2.5 → 2.5ข หยิบใบสั่งแปล → 2.6 คำบรรยายรูป → 1.1ข แจกใบมอบหมาย → นักแปล → 3.1 → 3.2 → 3.3
  ตัด: รับจาก เฝ้า 4 → 2.1 · 1.1 → 1.1ข · ประตู 2.6ก AND จับคู่ (และขาใบสั่งแปลของ 2.6) · 2.6 → 3 · ประกอบ
  เพิ่ม: 1.1 → 2.1 (ทางเดิมของใบสั่งแปลข้ามกลุ่ม) · 2.5 → 2.5ข → 2.6 · 2.6 → 1.1ข · 1.1ข พอร์ต รูป → 3.1 ขารูป
ไฟล์ของกล่อง: ใหม่/ (w5_desk.py ทุกกล่องที่ใช้ · แบบฟอร์ม 2.1 2.2 · คู่มือ 2.1 2.2 2.4 · หยิบใบสั่งแปล.py)"""
import copy
import hashlib
import json
from pathlib import Path

H = Path(__file__).resolve().parent
NEW = H / "ใหม่"
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def ref(data: bytes, name: str) -> dict:
    return {"name": name, "sha256": sha(data), "size": len(data)}


RULES = (NEW / "w5_desk.py").read_bytes()
PICK = (NEW / "หยิบใบสั่งแปล.py").read_bytes()
SCHEMA = {"b_irzehbwok": ("บรีฟภาพ.schema.json", (NEW / "บรีฟภาพ.schema.json").read_bytes()),
          "b_gyqwo326b": ("นักเจาะภาพ.schema.json", (NEW / "นักเจาะภาพ.schema.json").read_bytes())}
MANUAL = {"b_irzehbwok": "2.1.md", "b_gyqwo326b": "2.2.md", "b_05bq8826b": "2.4.md"}
BLOBS = {sha(b): b for b in [RULES, PICK, *(x[1] for x in SCHEMA.values())]}

# ids in เฝ้า 5 (ผังวันที่ 3 ธ.ค. 2569 rev 9)
INBOX, G1, G2, G3 = "t_5d593289e", "g_rn8zl1oy1", "g_8zhy8lv78", "g_0vjbud09q"
DESK, HAND, BRIEF, FRAME, ALT, WAIT, HOLD2 = ("b_fnssc089e", "b_w5hand", "b_irzehbwok", "b_tfuw2726b", "b_w5alt",
                                              "t_w5altwait", "t_p83zns26b")
PICKBOX = "b_w5pick"


def new_def(df: dict, nid: str) -> dict:
    """the box's Agent def with the one new rules file (every box that uses w5_desk.py) and its new form / manual"""
    df = copy.deepcopy(df)
    rules = (df.get("form") or {}).get("rules")
    if rules and rules.get("name") == "w5_desk.py":
        df["form"]["rules"] = ref(RULES, "w5_desk.py")
    if any(s["name"] == "w5_desk.py" for s in df.get("scripts") or []):
        df["scripts"] = [ref(RULES, "w5_desk.py") if s["name"] == "w5_desk.py" else s for s in df["scripts"]]
    if nid in SCHEMA:
        name, data = SCHEMA[nid]
        assert df["form"]["schema"]["name"] == name, (nid, df["form"]["schema"])
        df["form"]["schema"] = ref(data, name)
    if nid in MANUAL:
        df["agents_md"] = (NEW / MANUAL[nid]).read_text(encoding="utf-8")
    return df


PICK_DEF = {"type": "python", "scripts": [ref(PICK, "หยิบใบสั่งแปล.py")], "main": "หยิบใบสั่งแปล.py", "packages": []}


def layout_ops(d: dict, pick_executor: dict) -> list[dict]:
    """the sync ops that turn เฝ้า 5 (as read) into the one line · stops if the canvas is not the one this was made for"""
    N = {n["id"]: n for n in d["nodes"]}
    E = {e["id"]: e for e in d["edges"]}
    for nid in (INBOX, G1, G2, G3, DESK, HAND, BRIEF, FRAME, ALT, WAIT, HOLD2):
        assert nid in N, f"ไม่พบ {nid} ในผัง"
    assert PICKBOX not in N, "มี 2.5ข แล้ว"
    gone = ["e_w5in_g2", "e_rbxrezz2w", "e_w5sheet", "e_w5g2sheet_wait", "e_w5_25_26", "e_w5wait_26", "e_w5wait_26s", "e_dkxlgsme9"]
    for eid in gone:
        assert eid in E, f"ไม่พบท่อ {eid}"
    left = [e["id"] for e in d["edges"] if WAIT in (e["from"]["node"], e["to"]["node"]) and e["id"] not in gone]
    assert not left, f"ประตู 2.6ก ยังมีท่ออื่น {left}"
    ops = [{"k": "edge", "id": eid, "v": None} for eid in gone]
    ops.append({"k": "node", "id": WAIT, "del": True})
    ports = lambda nid, side: copy.deepcopy(N[nid].get(side) or [])  # noqa: E731

    def rename(nid, side, pid, name, drop=False):
        ps = [p for p in ports(nid, side) if not (drop and p["id"] == pid)]
        for p in ps:
            if p["id"] == pid:
                p["name"] = name
        return ps
    # groups: ports that say the new way
    g1_out = rename(G1, "outputs", "tp_w5g1_sheet", "ใบสั่งแปล → 2 · ทำรูป (2.1)") + [
        {"id": "tp_w5g1_pic", "name": "รูปพร้อมคำบรรยาย → 3 · ประกอบ"}]
    g1_in = ports(G1, "inputs") + [{"id": "tp_w5g1_picin", "name": "รูป + ใบสั่งแปล (จาก 2.6)"}]
    g2_in = [p for p in ports(G2, "inputs") if p["id"] != "p_1wmztiv78"]
    g2_out = rename(G2, "outputs", "p_ckyp7av78", "รูป + คำบรรยาย + ใบสั่งแปล → 1.1ข")
    g3_in = rename(G3, "inputs", "tp_tidyi875f", "รูปพร้อมคำบรรยาย (จาก 1.1ข)")
    ops += [{"k": "node", "id": G1, "set": {"inputs": g1_in, "outputs": g1_out}},
            {"k": "node", "id": G2, "set": {"inputs": g2_in, "outputs": g2_out, "detail": (
                "ทำรูปปกก่อนแปล (สายเดียว 3 ธ.ค. 2569) · 2.1 บรีฟจากใบสั่งแปลของ 1.1 → 2.2 เจาะภาพ → 2.3 → 2.4 → 2.5 → 2.5ข หยิบ"
                "ใบสั่งแปลจาก 🧭 เส้นทาง → 2.6 คำบรรยายรูป → ส่งรูปพร้อมใบสั่งแปลไป 1.1ข · ทุกข่าวต้องมีรูป ภาพจริงไม่ได้ใช้ภาพแนวคิด")}},
            {"k": "node", "id": G3, "set": {"inputs": g3_in}}]
    # boxes
    ops += [{"k": "node", "id": BRIEF, "set": {"inputs": rename(BRIEF, "inputs", "p_pbb1uyb9b", "ใบสั่งแปล (จาก 1.1)"),
                                                "outputs": [
                                                    {**p, "when": (
                                                        "อ่านบทความ แล้วส่งบรีฟสามส่วน: One-line News Sentence · แนวทางภาพ · ภาพที่ต้องค้นหา "
                                                        "ทุกข่าวต้องได้บรีฟ ประเด็นไม่ชัดให้เขียนจากส่วนที่ชัดและบอกข้อควรระวังในแนวทางภาพ")
                                                       if p["name"] == "บรีฟภาพ" else
                                                       "พักได้เฉพาะบทความที่ไม่มีเนื้อข่าว (กติกาของกล่องตรวจเอง)"}
                                                    for p in ports(BRIEF, "outputs")]}},
            {"k": "node", "id": ALT, "set": {"inputs": [p for p in ports(ALT, "inputs") if p["id"] != "p_w5alt_sheet"]}},
            {"k": "node", "id": HAND, "set": {"outputs": ports(HAND, "outputs") + [{"id": "p_w5hand_pic", "name": "รูป"}]}}]
    f = N[FRAME]
    ops.append({"k": "node", "id": PICKBOX, "new": True, "set": {
        "id": PICKBOX, "kind": "box", "parent": G2, "label": "2.5ข หยิบใบสั่งแปล", "x": N[WAIT]["x"], "y": N[WAIT]["y"],
        "trigger": "each", "concurrency": None, "requires": ["piece-path"],
        "inputs": [{"id": "p_w5pick_in", "name": "รับ", "required": True}],
        "outputs": [{"id": "p_w5pick_out", "name": "รูปกับใบสั่งแปล"}, {"id": "p_w5pick_hold", "name": "พักงาน"}],
        "on_fail": "p_w5pick_hold", "executor": pick_executor,
        "detail": ("Python ไม่ใช้ AI · หยิบใบสั่งแปลกับบทความที่ 1.1 บก.แปล ทำไว้ จาก 🧭 เส้นทางของรูป มาใส่ชิ้นเดียวกับรูปให้ 2.6 · "
                   "ไม่มีประตูรอคู่ จึงไม่ค้างและรูปไปผิดข่าวไม่ได้ · ต้องใช้เครื่องรับงานที่มี piece-path")}})
    edge = lambda eid, a, ap, b, bp: ops.append({"k": "edge", "id": eid, "v": {"from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}})  # noqa: E731
    edge("e_w5l_g2_21", G2, "tp_w5g2_sheet", BRIEF, "p_pbb1uyb9b")
    edge("e_w5l_25_pick", FRAME, "p_oebo1y26b", PICKBOX, "p_w5pick_in")
    edge("e_w5l_pick_26", PICKBOX, "p_w5pick_out", ALT, "p_w5alt_in")
    edge("e_w5l_pick_hold", PICKBOX, "p_w5pick_hold", HOLD2, "in")
    edge("e_w5l_g2_g1", G2, "p_ckyp7av78", G1, "tp_w5g1_picin")
    edge("e_w5l_g1_hand", G1, "tp_w5g1_picin", HAND, "p_w5hand_in")
    edge("e_w5l_hand_pic", HAND, "p_w5hand_pic", G1, "tp_w5g1_pic")
    edge("e_w5l_g1_g3", G1, "tp_w5g1_pic", G3, "tp_tidyi875f")
    return ops


def apply(d: dict, ops: list[dict]) -> dict:
    """the canvas after the ops, as the room would keep it (to check with /api/compile before sending)"""
    nd = {n["id"]: copy.deepcopy(n) for n in d["nodes"]}
    ne = {e["id"]: copy.deepcopy(e) for e in d["edges"]}
    for o in ops:
        if o["k"] == "edge":
            if o["v"] is None:
                ne.pop(o["id"], None)
            else:
                ne[o["id"]] = {**o["v"], "id": o["id"]}
        elif o.get("del"):
            nd.pop(o["id"], None)
        elif o.get("new"):
            nd[o["id"]] = copy.deepcopy(o["set"])
        else:
            nd[o["id"]] = {**nd[o["id"]], **copy.deepcopy(o["set"])}
    return {**d, "nodes": list(nd.values()), "edges": list(ne.values())}
