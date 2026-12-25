"""ทำ ผังหลัง.json + เพิ่ม.json + ไฟล์/qc_lanes.py ของเฝ้า 4 (สาย v2 ชุด E และ F) จากผังจริงที่ดึงไว้ · ไม่แตะ Server

ใช้: PYTHONIOENCODING=utf-8 server/.venv/Scripts/python.exe "work/v2/ติดตั้ง/เฝ้า4/ทำผังหลัง.py"
- อ่าน: ผังจริง `_ของจริง_20261204_ก่อนติดตั้ง/เฝ้า 4 เขียน/ผัง.json` · ผังที่เสนอใน `E_นักเขียนGPT/กล่อง.json` และ `F_QC/กล่อง.json`
- เปลี่ยนรหัสที่ชุด E/F เสนอ เป็นรหัสตามกติกาเตรียมติดตั้ง (`t_v2_in_w4` ตายตัว · ที่เหลือ `g_/b_/t_/e_/p_v2w4_…`)
- ใส่สิ่งที่คุณTop อนุญาตในกรุ๊ปของทีม (F_QC/ช่องส่งQC_กรุ๊ปทีม.md): พอร์ตออก "ส่ง QC" + 2 ท่อ ในนักเขียน/นักเกลา ChatGPT
- ทำ qc_lanes.py ใหม่ด้วยรหัสกรุ๊ปจริงของ E (ใช้ F_QC/ใหม่/ทำรายชื่อสาย.py ตัวเดิม) ลง `ไฟล์/qc_lanes.py`
- ตรวจผังด้วย compile_flow ของ Server: ก่อน vs หลัง ต้องไม่มี error/warning ใหม่
ติดตั้ง.py กับ ย้อนกลับ.py อ่านผลของไฟล์นี้ (ผังหลัง.json · เพิ่ม.json) ไม่ได้ import ไฟล์นี้
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
V2 = H.parent.parent
ROOT = V2.parent.parent
SNAP = V2 / "_ของจริง_20261204_ก่อนติดตั้ง" / "เฝ้า 4 เขียน" / "ผัง.json"
E_DIR, F_DIR = V2 / "E_นักเขียนGPT", V2 / "F_QC"
sys.path.insert(0, str(ROOT / "server"))
from anvil.compile import compile_flow  # noqa: E402

sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
AGENT_TODO = "(สร้างตอนติดตั้ง)"

# ---------------------------------------------------------------- รหัสที่ชุด E/F เสนอ → รหัสที่ใช้จริง
REN = {
    # ชุด E · กรุ๊ป 6 นักเขียน GPT v2
    "g_v2w": "g_v2w4_write", "t_v2_recv": "t_v2_in_w4", "t_v2_team_in": "t_v2w4_team_in",
    "v2w_open_api": "t_v2w4_w_open_api", "v2w_open_hand": "t_v2w4_w_open_hand", "v2w_api": "b_v2w4_w_api",
    "v2w_brief": "t_v2w4_w_brief", "v2w_hand": "b_v2w4_w_hand", "v2w_paste": "t_v2w4_w_paste",
    "v2w_done_api": "t_v2w4_w_done_api", "v2w_rest": "t_v2w4_w_rest", "v2w_done_hand": "t_v2w4_w_done_hand",
    "v2w_to_p_api": "t_v2w4_w_to_p_api", "v2w_to_p_hand": "t_v2w4_w_to_p_hand",
    # ชุด E · กรุ๊ป 7 นักเกลา GPT v2
    "g_v2p": "g_v2w4_polish",
    "v2p_open_api": "t_v2w4_p_open_api", "v2p_open_hand": "t_v2w4_p_open_hand", "v2p_api": "b_v2w4_p_api",
    "v2p_brief": "t_v2w4_p_brief", "v2p_hand": "b_v2w4_p_hand", "v2p_paste": "t_v2w4_p_paste",
    "v2p_done": "t_v2w4_p_done", "v2p_rest": "t_v2w4_p_rest", "v2p_to5": "t_v2w4_p_to5", "v2p_toqc": "t_v2w4_p_toqc",
    # ชุด F · กรุ๊ป 8 QC
    "g_qc": "g_v2w4_qc", "b_qc_check": "b_v2w4_qc_check", "b_qc_judge": "b_v2w4_qc_judge", "b_qc_page": "b_v2w4_qc_page",
    "t_qc_store": "t_v2w4_qc_store", "t_qc_hold": "t_v2w4_qc_hold",
    "t_qc_v1": "t_v2w4_qc_v1", "t_qc_v2s": "t_v2w4_qc_v2s", "t_qc_vbig": "t_v2w4_qc_vbig", "t_qc_vnu": "t_v2w4_qc_vnu",
    "t_qc_vnuv2": "t_v2w4_qc_vnuv2", "t_qc_vgpt": "t_v2w4_qc_vgpt", "t_qc_vglp": "t_v2w4_qc_vglp",
}
PORTS = {  # พอร์ตของกรุ๊ปและกล่องใหม่ (พอร์ต in/out ของเกตคงชื่อเดิมตามชนิดเกต)
    "p_v2w_in": "p_v2w4_w_in", "p_v2w_out": "p_v2w4_w_out",
    "p_v2p_in": "p_v2w4_p_in", "p_v2p_out5": "p_v2w4_p_out5", "p_v2p_outqc": "p_v2w4_p_outqc",
    "p_qc_in": "p_v2w4_qc_in",
    "p_qc1_in": "p_v2w4_qc1_in", "p_qc1_ok": "p_v2w4_qc1_ok", "p_qc1_hold": "p_v2w4_qc1_hold",
    "p_qc2_in": "p_v2w4_qc2_in", "p_qc2_ok": "p_v2w4_qc2_ok", "p_qc2_hold": "p_v2w4_qc2_hold",
    "p_qc3_in": "p_v2w4_qc3_in", "p_qc3_ok": "p_v2w4_qc3_ok", "p_qc3_hold": "p_v2w4_qc3_hold",
}
AGENTS = {  # กล่องที่ต้องมี Agent ในคลังของเฝ้า 4 (ชื่อมี v2 ไม่ชนของเดิม) · 🔌/📋 ของชุด E ไม่ใช้ Agent (แบบกรุ๊ปทีม)
    "b_v2w4_qc_check": "8.1 ตรวจครบ · QC v2",
    "b_v2w4_qc_judge": "8.2 กรรมการ QC · v2",
    "b_v2w4_qc_page": "8.3 ทำหน้าผลตรวจ QC · v2",
}
AGENT_CATEGORY = "8 · QC v2"

# ---------------------------------------------------------------- ของทีมที่ต่อด้วย (รหัสจากผังจริง 4 ธ.ค.)
TEAM_RECV, TEAM_SEND5 = "t_819hwg0e4", "t_nreud6561"     # รับ · ผลเจาะ · เฝ้า 3 · ส่งไป เฝ้า 5 · บทความผ่านตรวจ
G_GPT, G_GLP = "g_gpt", "g_bh8xdtilk"                     # นักเขียน ChatGPT · นักเกลา ChatGPT
GPT_QC, GLP_QC = "p_v2w4_gpt_qc", "p_v2w4_glp_qc"         # พอร์ตออกใหม่ "ส่ง QC" (คุณTop อนุญาต 4 ธ.ค.)
LANE_PORTS = {  # วาล์ว QC ของสายทีม ← พอร์ตออกของกรุ๊ปที่มีอยู่แล้ว
    "t_v2w4_qc_v1": ("g_m884yuohm", "p_ge8ym0ohm"),
    "t_v2w4_qc_v2s": ("g_w4s2lane", "p_g3pass"),
    "t_v2w4_qc_vbig": ("g_1wmxkegqf", "p_ge8ym0ohm"),
    "t_v2w4_qc_vnu": ("g_88blqt7ao", "p_wefdjz7ao"),
    "t_v2w4_qc_vnuv2": ("g_4v8ugp8gn", "p_wefdjz7ao"),
    "t_v2w4_qc_vgpt": (G_GPT, GPT_QC),
    "t_v2w4_qc_vglp": (G_GLP, GLP_QC),
}
TEAM_INNER = [  # ท่อใหม่ในกรุ๊ปของทีม (ที่อนุญาต) · ต่อจากกล่องโดยตรง ไม่ผ่านวาล์ว →นักเกลา/→เฝ้า 5 ของทีม
    ("e_v2w4_gptqc_api", ("b_gpt_api", "out"), (G_GPT, GPT_QC)),
    ("e_v2w4_gptqc_hand", ("t_gpt_paste", "out"), (G_GPT, GPT_QC)),
    ("e_v2w4_glpqc_api", ("b_glp_api", "out"), (G_GLP, GLP_QC)),
    ("e_v2w4_glpqc_hand", ("t_glp_paste", "out"), (G_GLP, GLP_QC)),
]
# ตำแหน่งวาล์ว QC ของสายทีม: คอลัมน์ซ้ายของกรุ๊ป 8 · ห่าง 110 (เกตสูง ~82)
VALVE_X, VALVE_Y0, VALVE_DY = 2200, -2400, 110


def strip_notes(v):
    """ช่องที่ขึ้นต้นด้วย _ เป็นหมายเหตุของชุด E/F: ตัดก่อนใส่ผัง"""
    if isinstance(v, dict):
        return {k: strip_notes(x) for k, x in v.items() if not k.startswith("_")}
    if isinstance(v, list):
        return [strip_notes(x) for x in v]
    return v


def node_ids(n: dict) -> dict:
    n = copy.deepcopy(n)
    n["id"] = REN[n["id"]]
    if n.get("parent"):
        n["parent"] = REN[n["parent"]]
    for side in ("inputs", "outputs"):
        for p in n.get(side) or []:
            p["id"] = PORTS.get(p["id"], p["id"])
    if n.get("on_fail"):
        n["on_fail"] = PORTS.get(n["on_fail"], n["on_fail"])
    return n


def end(ref: dict) -> dict:
    return {"node": REN.get(ref["node"], ref["node"]), "port": PORTS.get(ref["port"], ref["port"])}


def load_lanes_maker():
    spec = importlib.util.spec_from_file_location("tham_rai_chue_sai", F_DIR / "ใหม่" / "ทำรายชื่อสาย.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def issues_of(flow: dict) -> list[tuple]:
    r = compile_flow({"schema": "anvil-flow/1", "name": flow.get("name", ""), "nodes": flow["nodes"], "edges": flow["edges"]})
    return sorted({(i["level"], i["code"], i["message"]) for i in r["issues"]})


def main() -> None:
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    E = json.loads((E_DIR / "กล่อง.json").read_text(encoding="utf-8"))
    F = json.loads((F_DIR / "กล่อง.json").read_text(encoding="utf-8"))
    SN = {n["id"]: n for n in snap["nodes"]}
    problems: list[str] = []

    # ---- ไฟล์ของกล่อง: sha ใน กล่อง.json ต้องตรงกับไฟล์ใน ใหม่/ (ไม่ตรง = ชุดแก้ไฟล์หลังทำ กล่อง.json)
    files: dict[str, Path] = {}   # sha → ไฟล์ในเครื่อง (ที่ติดตั้ง.py ต้องอัปโหลด)
    for n in E["ผัง"]["nodes"]:
        g = n.get("gate") or {}
        for f in g.get("examples") or []:
            p = E_DIR / f["_ไฟล์"]
            if sha(p.read_bytes()) != f["sha256"] or p.stat().st_size != f["size"]:
                problems.append(f"ตัวอย่าง {f['name']} ไม่ตรง sha ใน กล่อง.json ของชุด E")
            files[f["sha256"]] = p
    prompts = {"v2w_brief": E_DIR / "ใหม่" / "โจทย์นักเขียน v2.md", "v2p_brief": E_DIR / "ใหม่" / "โจทย์นักเกลา v2.md"}
    for nid, p in prompts.items():
        text = next(n for n in E["ผัง"]["nodes"] if n["id"] == nid)["gate"]["text"]
        if text != p.read_text(encoding="utf-8"):
            problems.append(f"โจทย์ในเกต {nid} ไม่ตรงกับไฟล์ {p.name}")
    for x in F["รายการ"]:
        for f in x.get("ไฟล์") or []:
            if "sha256" not in f:
                continue
            p = ROOT / f["_ไฟล์"]
            if sha(p.read_bytes()) != f["sha256"]:
                problems.append(f"{f['name']} ไม่ตรง sha ใน กล่อง.json ของชุด F")
            if f["name"] not in ("qc_lanes.py", "หน้าอ่าน QC.html"):  # qc_lanes ทำใหม่ · หน้าอ่าน คุณTop เลือกเองบนจอ
                files[f["sha256"]] = p
    agents_md = (F_DIR / "ใหม่" / "8.2 กรรมการ QC" / "AGENTS.md").read_text(encoding="utf-8")

    # ---- ของใหม่
    new_nodes: list[dict] = []
    for n in E["ผัง"]["nodes"] + F["ผัง"]["nodes"]:
        m = node_ids(strip_notes(n))
        if m["id"] in LANE_PORTS:  # วาล์วสายทีม: เรียงคอลัมน์ซ้ายของกรุ๊ป 8
            i = list(LANE_PORTS).index(m["id"])
            m["x"], m["y"] = VALVE_X, VALVE_Y0 + i * VALVE_DY
        g = m.get("gate") or {}
        if g.get("type") == "store" and "open" not in g:
            g["open"] = False  # README ชุด F: ขาออก ปิด (แบบกล่องเก็บของชุด E / ทีม ChatGPT)
        if m["id"] == "b_v2w4_qc_judge":
            m["executor"]["attach_kb"] = 600  # ตั้งค่าใน กล่อง.json ของชุด F (ผังที่เสนอไม่ได้ใส่)
            if m["executor"]["agents_md"] != agents_md:
                problems.append("AGENTS.md ของ 8.2 ใน กล่อง.json ไม่ตรงกับไฟล์")
        if m["id"] in AGENTS:
            m["executor"]["agent"] = {"id": AGENT_TODO, "name": AGENTS[m["id"]]}
        new_nodes.append(m)
    NEW = {n["id"]: n for n in new_nodes}

    new_edges: list[dict] = []
    for e in E["ผัง"]["edges"] + F["ผัง"]["edges"]:
        eid = e["id"]
        if eid == "e_v2_36" or eid == "e_qc_8":  # E → F: ใส่ครั้งเดียว (ทั้งสองชุดเสนอท่อเดียวกัน)
            if eid == "e_qc_8":
                continue
            new_edges.append({"id": "e_v2w4_toqc", "from": {"node": "g_v2w4_polish", "port": "p_v2w4_p_outqc"},
                              "to": {"node": "g_v2w4_qc", "port": "p_v2w4_qc_in"}})
            continue
        if eid.startswith("e_qc_t") and eid.endswith("a"):  # พอร์ตทีม → วาล์ว QC (รหัสพอร์ตจริงจากผัง)
            v = REN[e["to"]["node"]]
            gn, gp = LANE_PORTS[v]
            new_edges.append({"id": "e_v2w4_" + eid[2:], "from": {"node": gn, "port": gp}, "to": {"node": v, "port": "in"}})
            continue
        nid = "e_v2w4_" + (eid[5:] if eid.startswith("e_v2_") else eid[2:])
        new_edges.append({"id": nid, "from": end(e["from"]), "to": end(e["to"])})
    for eid, (fn, fp), (tn, tp) in TEAM_INNER:
        new_edges.append({"id": eid, "from": {"node": fn, "port": fp}, "to": {"node": tn, "port": tp}})

    # ---- กรุ๊ปของทีมที่แตะ: เพิ่มพอร์ตออกอย่างเดียว
    touched = {}
    for g, pid in ((G_GPT, GPT_QC), (G_GLP, GLP_QC)):
        before = SN[g]["outputs"]
        touched[g] = (before, before + [{"id": pid, "name": "ส่ง QC"}])

    after = copy.deepcopy(snap)
    for n in after["nodes"]:
        if n["id"] in touched:
            n["outputs"] = copy.deepcopy(touched[n["id"]][1])
    after["nodes"] += new_nodes
    after["edges"] += new_edges

    # ---- รหัสไม่ชน · ท่อชี้ของที่มีจริง
    old_ids = set(SN) | {e["id"] for e in snap["edges"]}
    clash = [i for i in [*NEW, *(e["id"] for e in new_edges)] if i in old_ids]
    if clash:
        problems.append(f"รหัสชนของเดิม {clash}")
    bad_prefix = [i for i in [*NEW, *(e["id"] for e in new_edges)]
                  if i != "t_v2_in_w4" and not any(i.startswith(p) for p in ("g_v2w4_", "b_v2w4_", "t_v2w4_", "e_v2w4_"))]
    if bad_prefix:
        problems.append(f"รหัสไม่ขึ้นต้นตามกติกา {bad_prefix}")

    # ---- qc_lanes.py ด้วยรหัสกรุ๊ปจริงของ E
    lanes_out = H / "ไฟล์" / "qc_lanes.py"
    lanes_out.parent.mkdir(exist_ok=True)
    tmp = H / "ไฟล์" / "_ผังหลัง_ชั่วคราว.json"
    tmp.write_text(json.dumps(after, ensure_ascii=False), encoding="utf-8")
    load_lanes_maker().main([str(tmp), str(lanes_out), "--v2", "g_v2w4_write", "--v2-polish", "g_v2w4_polish"])
    tmp.unlink()
    lanes = lanes_out.read_bytes()
    for n in after["nodes"]:
        if n["id"] == "b_v2w4_qc_check":
            n["executor"]["scripts"] = [{"name": "qc_lanes.py", "sha256": sha(lanes), "size": len(lanes)} if s["name"] == "qc_lanes.py"
                                        else s for s in n["executor"]["scripts"]]
            NEW["b_v2w4_qc_check"] = n
    files[sha(lanes)] = lanes_out

    # ---- ไม่ทับของเดิม (กรอบของ node ระดับบน)
    def box(n):
        if n["kind"] == "group":
            return (n["x"], n["y"], n.get("w") or 400, n.get("h") or 260)
        if n["kind"] == "gate":
            return (n["x"], n["y"], 165, 110)
        return (n["x"], n["y"], 231, 120)

    def hit(a, b):
        return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
    tops_old = [n for n in snap["nodes"] if not n.get("parent")]
    tops_new = [n for n in new_nodes if not n.get("parent")]
    overlap = [(a["id"], b["id"]) for a in tops_new for b in tops_old if hit(box(a), box(b))]
    overlap += [(a["id"], b["id"]) for i, a in enumerate(tops_new) for b in tops_new[i + 1:] if hit(box(a), box(b))]
    for g in (n for n in new_nodes if n["kind"] == "group"):
        for c in (n for n in new_nodes if n.get("parent") == g["id"]):
            x, y, w, h = box(c)
            if x < 0 or y < 0 or x + w > g["w"] or y + h > g["h"]:
                overlap.append((c["id"], f"ล้นกรอบ {g['id']}"))
    if overlap:
        problems.append(f"วางทับกัน {overlap}")

    # ---- compile_flow ก่อน vs หลัง
    before_i, after_i = issues_of(snap), issues_of(after)
    new_issues = [i for i in after_i if i not in before_i]

    # ---- เขียนไฟล์
    after_out = {k: v for k, v in after.items() if k in ("name", "schema")}
    after_out.update(nodes=after["nodes"], edges=after["edges"])
    (H / "ผังหลัง.json").write_text(json.dumps(after_out, ensure_ascii=False, indent=1), encoding="utf-8")

    labels = {n["id"]: n["label"] for n in after["nodes"]}
    why = {
        "t_v2w4_team_in": "ผลเจาะแบบทีมเข้านักเขียน v2 ด้วย · ปิดไว้ก่อน เปิดเมื่ออยากเทียบแพ็กทีม",
        "t_v2w4_w_open_api": "ทาง API ใช้เงินจริงทุกข่าว · คุณTop กด 💰 อนุญาต แล้วค่อยเปิด",
        "t_v2w4_w_open_hand": "ช่วงทดสอบใช้ทางก๊อปวาง (คุณTop: \"ช่วงเทสเราจะใช้สายล่าง (ก๊อบวาง) ไปก่อน\")",
        "t_v2w4_w_to_p_api": "ร่างทาง API ไปนักเกลา v2 · ปิดตามทาง API",
        "t_v2w4_w_to_p_hand": "ร่างทางก๊อปวางไปนักเกลา v2 · ทางทดสอบ",
        "t_v2w4_p_open_api": "ทาง API ใช้เงินจริง · ปิด",
        "t_v2w4_p_open_hand": "ทางทดสอบ (ก๊อปวาง)",
        "t_v2w4_p_to5": "ยังไม่ส่งเฝ้า 5 จนกว่า QC เห็นว่าตัดส่วน \"ข้อที่ไม่ได้ใช้\" ครบ",
        "t_v2w4_p_toqc": "บทความเกลาแล้วของ v2 เข้า QC ทุกชิ้น",
    }
    valves = []
    for n in new_nodes:
        g = n.get("gate") or {}
        if g.get("type") == "valve":
            w = why.get(n["id"]) or ("สายของทีมเข้า QC · ปิดไว้ก่อน ทีม/คุณTop เปิดเองเมื่ออยากเทียบสายนี้กับ v2"
                                    if n["id"] in LANE_PORTS else "")
            valves.append({"รหัส": n["id"], "ป้าย": n["label"], "เปิด": bool(g.get("open", True)), "เหตุผล": w})
    team_touch = [{"รหัส": g, "ชนิด": "พอร์ตออกของกรุ๊ปทีม", "ป้าย": labels[g], "ก่อน": {"outputs": b}, "หลัง": {"outputs": a},
                   "เหตุผล": "คุณTop อนุญาต 4 ธ.ค. (\"เพิ่มได้\") · F_QC/ช่องส่งQC_กรุ๊ปทีม.md"} for g, (b, a) in touched.items()]
    team_ids = set(SN)
    for e in new_edges:
        ends = [x for x in (e["from"]["node"], e["to"]["node"]) if x in team_ids]
        if ends:
            inner = e["id"] in {x[0] for x in TEAM_INNER}
            team_touch.append({"รหัส": e["id"], "ชนิด": "ท่อใหม่ในกรุ๊ปทีม" if inner else "ท่อใหม่ต่อกับของทีม (ของทีมไม่ได้แก้)",
                               "ก่อน": None, "หลัง": {"from": e["from"], "to": e["to"]},
                               "ป้าย": " → ".join(labels.get(e[k]["node"], e[k]["node"]) for k in ("from", "to"))})
    send5 = SN[TEAM_SEND5]["gate"]
    added = {
        "โรงงาน": "เฝ้า 4 เขียน",
        "nodes": [n["id"] for n in new_nodes],
        "edges": [e["id"] for e in new_edges],
        "แตะของทีม": team_touch,
        "วาล์ว": valves,
        "ข้ามเฝ้า": [
            {"รหัส": "t_v2_in_w4", "ชนิด": "รับ", "ปลาย": "เฝ้า 3 เจาะข้อมูล · t_v2_send_w3 (ส่งไป เฝ้า 4 · ผลเจาะ v2)",
             "ตั้งค่า": NEW["t_v2_in_w4"]["gate"]},
            {"รหัส": TEAM_SEND5, "ชนิด": "ส่ง", "ปลาย": f"{send5['factory']} · {send5['inbox']} (เกตเดิมของทีม · v2 เข้าทางวาล์ว 7.9 ที่ปิด)",
             "ตั้งค่า": send5},
        ],
        "Agent": [{"กล่อง": b, "ชื่อ": a, "หมวด": AGENT_CATEGORY} for b, a in AGENTS.items()],
        "ไฟล์ที่ต้องอัปโหลด": [{"sha256": k, "ไฟล์": str(p.relative_to(ROOT)).replace("\\", "/"), "size": p.stat().st_size}
                               for k, p in files.items()],
        "ตำแหน่ง": {n["id"]: {"x": n["x"], "y": n["y"], **({"w": n["w"], "h": n["h"]} if n["kind"] == "group" else {})}
                    for n in tops_new},
    }
    (H / "เพิ่ม.json").write_text(json.dumps(added, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"ของใหม่ {len(new_nodes)} ชิ้น ({sum(1 for n in new_nodes if n['kind'] == 'group')} กรุ๊ป · "
          f"{sum(1 for n in new_nodes if n['kind'] == 'box')} กล่อง · {sum(1 for n in new_nodes if n['kind'] == 'gate')} เกต) · "
          f"ท่อใหม่ {len(new_edges)} เส้น · วาล์ว {len(valves)} ตัว (เปิด {sum(v['เปิด'] for v in valves)})")
    print(f"ไฟล์ที่ต้องอัปโหลด {len(files)} ไฟล์ · Agent ใหม่ {len(AGENTS)} ตัว")
    print(f"compile_flow ผังก่อน: {len(before_i)} ข้อ ({', '.join(sorted({c for _, c, _ in before_i})) or '-'}) · "
          f"ผังหลัง: {len(after_i)} ข้อ")
    for lv, code, msg in after_i:
        print(f"   [{lv}] {code} {msg}{'   ← ใหม่' if (lv, code, msg) in new_issues else ''}")
    news = [i for i in new_issues if i[0] != "info"]
    print("error/warning ใหม่:", news or "ไม่มี")
    if problems:
        print("ปัญหา:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("ไม่มีปัญหา")


if __name__ == "__main__":
    main()
