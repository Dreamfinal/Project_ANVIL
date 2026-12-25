"""เฝ้า 3 เจาะข้อมูล · ติดตั้งสาย v2 (ชุด C + ชุด D) ข้างของทีม · เตรียม 4 ธ.ค. 2569 (คุณTop: "เริ่มได้เลยทั้งหมดนั่นอะ ฉันจะได้ตรวจว่านายต่อถูกไหม")

สาย v2 ของเฝ้านี้ (เริ่มที่เกตรับของตัวเอง ไม่ต่อท่อกับของทีมเลย):
  รับ · ใบงาน v2 (t_v2_in_w3, ไม่เริ่มเอง)
   → กรุ๊ป 3 · ลำต้น v2: ⑂ แยกหมวด (ช่อง หมวดเจาะ, 11 ทาง + ไม่ตรงทางไหน → 3.12 พักงาน) → 3.1–3.11 นักเจาะ
   → กรุ๊ป 4 · แก่นข่าว v2: 4.1 → 4.2 → 4.3
   → กรุ๊ป 5 · กิ่ง v2: 5.1 → 5.2 → ⑂ มีกิ่งค้นเอกสารไหม → 5.3 → ⑂ มีกิ่งวัดราคาไหม → 5.4 → 5.5 → 5.6
   → กรุ๊ป 6 · ตรวจตัวเลขและหลักฐาน v2: 6.1 → 6.2
   → ส่งไป เฝ้า 4 · ผลเจาะ v2 (t_v2_send_w3 → เฝ้า 4 เขียน ช่อง t_v2_in_w4)
  ทุกกล่องมีทางงานพังไปพักงานของกรุ๊ป · ทุกกรุ๊ปมี 🗄 แบ็กอัป

วิธีใช้ (Python ของโปรเจกต์ · PYTHONIOENCODING=utf-8):
  python ติดตั้ง.py --ทำผัง   ประกอบ ผังหลัง.json + เพิ่ม.json จากไฟล์ชุด C/D กับผังจริงที่ดึงไว้ (ไม่แตะ Server)
  python ติดตั้ง.py           ดูอย่างเดียว: เช็กทุกอย่างกับ Server (GET กับ sync อ่านอย่างเดียว) แล้วพิมพ์แผน
  python ติดตั้ง.py --go      ติดตั้งจริง: สำรอง → อัปไฟล์ → สร้าง Agent → ops ในห้อง → flush → ตรวจผัง
หยุดเองถ้า: มีรอบรันค้าง · ผังจริงต่างจาก _ของจริง_20261204_ก่อนติดตั้ง ตรงที่จะแตะ (รหัส/พื้นที่ที่จะวาง) · มีคนเปิดกล่องที่จะแตะ
  · รหัสหรือชื่อ Agent ที่จะสร้างมีอยู่แล้ว · ไฟล์ชุด C/D เปลี่ยนหลังทำ ผังหลัง.json · ผังใหม่มี error ใหม่ · เฝ้า 4 ยังไม่มีช่อง t_v2_in_w4 (เฉพาะ --go)
ย้อนกลับ: ย้อนกลับ.py (อ่าน เพิ่ม.json + ติดตั้งแล้ว.json + สำรอง_ก่อนติดตั้ง.json)
"""
import copy
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

API, F = "http://127.0.0.1:8790", "เฝ้า 3 เจาะข้อมูล"
QF = urllib.parse.quote(F)
F4 = "เฝ้า 4 เขียน"
CID_READ = "claude-v2-read-w3"   # อ่านอย่างเดียว (ops ว่าง)
CID = "claude-v2-w3"             # ตอน --go
H = Path(__file__).resolve().parent
V2 = H.parents[1]                                   # work/v2
ROOT = V2.parents[1]                                # โฟลเดอร์ ANVIL
C, D = V2 / "C_ลำต้นและตรวจ", V2 / "D_แก่นและกิ่ง"
SNAP = V2 / "_ของจริง_20261204_ก่อนติดตั้ง" / F / "ผัง.json"
AFTER, ADDED = H / "ผังหลัง.json", H / "เพิ่ม.json"
BACKUP, DONE = H / "สำรอง_ก่อนติดตั้ง.json", H / "ติดตั้งแล้ว.json"
GO, MAKE = "--go" in sys.argv, "--ทำผัง" in sys.argv
PLACEHOLDER = "(สร้างตอนติดตั้ง)"

# ---------------------------------------------------------------- รหัสตายตัว (กติกาเตรียมติดตั้ง.md) และรหัสใหม่
IN_W3, SEND_W3, INBOX_W4 = "t_v2_in_w3", "t_v2_send_w3", "t_v2_in_w4"
G3, G4, G5, G6 = "g_v2w3_trunk", "g_v2w3_core", "g_v2w3_branch", "g_v2w3_check"
CAT_SW, DOC_SW, PRICE_SW = "t_v2w3_cat", "t_v2w3_docway", "t_v2w3_priceway"
HOLD = {G3: "t_v2w3_hold3", G4: "t_v2w3_hold4", G5: "t_v2w3_hold5", G6: "t_v2w3_hold6"}
BK = {G3: "t_v2w3_bk3", G4: "t_v2w3_bk4", G5: "t_v2w3_bk5", G6: "t_v2w3_bk6"}
# ⑂ ทางลัดในกรุ๊ป 5 (ชุด D README ข้อ 4 ให้เลือก): True = วาง ⑂ สองตัว ข้าม 5.3 / 5.4+5.5 เมื่อ 5.2 ไม่เลือกกิ่งแบบนั้น
# (ไม่เรียก AI เปล่า) · False = เส้นตรง 5.1→…→5.6 กล่องที่ไม่มีงานเรียก AI สั้นๆ แล้วส่งผ่านเอง · เปลี่ยนแล้วต้องรัน --ทำผัง ใหม่
SKIPS = True
CATS = ["central-bank", "economic-data", "economy", "forex", "commodity", "stock-market", "stocks", "crypto", "investment",
        "geopolitics", "people"]  # = สัญญาไฟล์ ข้อ 2.2 · ชื่อทางของ ⑂ ต้องสะกดตรงทุกตัวอักษร
GP = {  # ช่องของกรุ๊ป (ขาเข้า, ขาออก)
    G3: (("p_v2w3_g3_in", "ใบงาน"), ("p_v2w3_g3_out", "ผลเจาะ")),
    G4: (("p_v2w3_g4_in", "ผลเจาะ"), ("p_v2w3_g4_out", "แก่นข่าว")),
    G5: (("p_v2w3_g5_in", "แก่นข่าว"), ("p_v2w3_g5_out", "รวมผลกิ่ง")),
    G6: (("p_v2w3_g6_in", "รวมผลกิ่ง"), ("p_v2w3_g6_out", "หลักฐาน")),
}

# ตำแหน่ง: ใต้ของทีมทั้งหมด (ของทีมสุดที่ y = 2996) · x ของกรุ๊ป 3 / กรุ๊ป 4–6 ตรงกับกรุ๊ป 1 / กรุ๊ป 2 ของทีม
TOP = {IN_W3: (-1688, 3290), G3: (-1273, 3250), G4: (-174, 3250), G5: (-174, 3790), G6: (-174, 4410), SEND_W3: (891, 4450)}
BOX_W, GATE_W = 231, 165  # editor/src/model.ts


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def ref(path: Path) -> dict:
    b = path.read_bytes()
    return {"name": path.name, "sha256": sha(b), "size": len(b)}


# ---------------------------------------------------------------- ประกอบของใหม่จากไฟล์ชุด C/D
def build() -> tuple[list[dict], list[dict], dict, dict]:
    """(nodes ใหม่, edges ใหม่, {sha: path ของไฟล์ที่ต้องอัป}, {box id: (ชื่อ Agent, หมวดในคลัง, def)})"""
    cj = json.loads((C / "กล่อง.json").read_text(encoding="utf-8"))
    dj = json.loads((D / "กล่อง.json").read_text(encoding="utf-8"))
    cn = {n["id"]: n for n in cj["ชิ้น"]}
    dbox = {b["ป้าย"]: b for b in dj["กล่อง"]}
    dgate = {(g["กรุ๊ป"], g["ชนิด"]): g for g in dj["เกต"]}
    dgroup = {g["ป้าย"]: g for g in dj["กรุ๊ป"]}
    cgroup = {g["id"]: g for g in cj["กรุ๊ป"]}
    blobs: dict[str, Path] = {}
    agents: dict[str, tuple[str, str, dict]] = {}
    nodes: list[dict] = []
    edges: list[dict] = []

    def keep(path: Path, want_sha: str | None = None, upload: bool = True) -> dict:
        """ไฟล์ของกล่อง (อ้างด้วย sha256) · want_sha = sha ที่ กล่อง.json ของชุดจดไว้ ต้องตรง · AGENTS.md อยู่ในกล่องเป็นข้อความ ไม่ต้องอัป"""
        r = ref(path)
        if want_sha and r["sha256"] != want_sha:
            sys.exit(f"ไฟล์ {path} ไม่ตรง sha ใน กล่อง.json ของชุด (ชุดแก้ไฟล์แล้วไม่ได้ทำ กล่อง.json ใหม่) · หยุด")
        if upload:
            blobs[r["sha256"]] = path
        return r

    def box(bid, parent, label, detail, x, y, inp, outs, executor, requires, agent_name, category):
        ins = [{"id": f"p_{bid[2:]}_in", "name": inp, "required": True}]
        o = [{"id": f"p_{bid[2:]}_{k}", "name": name} for k, name in outs]
        agents[bid] = (agent_name, category, executor)
        nodes.append({"id": bid, "kind": "box", "parent": parent, "label": label, "detail": detail, "x": x, "y": y,
                      "inputs": ins, "outputs": o, "trigger": "each", "concurrency": None, "requires": requires,
                      "on_fail": f"p_{bid[2:]}_park",
                      "executor": {**executor, "agent": {"id": PLACEHOLDER, "name": agent_name}}})

    def gate(gid, parent, label, detail, x, y, cfg, ins, outs):
        nodes.append({"id": gid, "kind": "gate", "parent": parent, "label": label, "detail": detail, "x": x, "y": y,
                      "inputs": ins, "outputs": outs, "gate": cfg})

    def group(gid, label, detail, w, h):
        (pi, ni), (po, no) = GP[gid]
        x, y = TOP[gid]
        nodes.append({"id": gid, "kind": "group", "parent": None, "label": label, "detail": detail, "x": x, "y": y,
                      "w": w, "h": h, "collapsed": False, "inputs": [{"id": pi, "name": ni}], "outputs": [{"id": po, "name": no}]})

    def pipe(a, ap, b, bp):
        edges.append({"id": f"e_v2w3_{len(edges) + 1:03d}", "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}})

    store = {"type": "store", "color": "#3d3b36"}
    io1 = ([{"id": "in", "name": "เข้า"}], [{"id": "out", "name": "ออก"}])

    def hold_and_backup(g, hold_label, hold_detail, bk_label, bk_detail, hx, hy, bx, by):
        gate(HOLD[g], g, hold_label, hold_detail, hx, hy, store, *copy.deepcopy(io1))
        gate(BK[g], g, bk_label, bk_detail, bx, by, {"type": "backup"}, [], [])

    # ---- เกตรับ (รหัสตายตัว)
    gate(IN_W3, None, "รับ · ใบงาน v2", cn["v2_in"]["detail"], *TOP[IN_W3], {"type": "receive", "autostart": False},
         [], [{"id": "out", "name": "ออก"}])

    # ---- กรุ๊ป 3 · ลำต้น v2 (ชุด C)
    group(G3, cgroup["g_v2_trunk"]["label"], cgroup["g_v2_trunk"]["detail"], 930, 1960)
    sw = cn["v2_switch"]
    gate(CAT_SW, G3, "⑂ แยกหมวด v2", sw["detail"], 90, 90, {"type": "switch", "field": "หมวดเจาะ"},
         [{"id": "in", "name": "เข้า"}], copy.deepcopy(sw["outputs"]))
    assert [p["name"] for p in sw["outputs"][:-1]] == CATS and sw["outputs"][-1]["id"] == "other"
    for i, cat in enumerate(CATS):
        src = cn[f"v2_dig_{cat}"]
        files = {f["ใช้เป็น"]: f for f in src["ไฟล์"] if f["ใช้เป็น"] != "examples"}
        ex = src["executor"]
        md = C / files["คู่มือ (agents_md)"]["ไฟล์"]
        keep(md, files["คู่มือ (agents_md)"]["sha256"], upload=False)
        executor = {"type": "agent", "provider": ex["provider"], "model": ex["model"], "effort": ex["effort"],
                    "agents_md": md.read_text(encoding="utf-8"), "internet": ex["internet"], "answer": "form",
                    "form": {"schema": keep(C / files["form.schema"]["ไฟล์"], files["form.schema"]["sha256"]),
                             "rules": keep(C / files["form.rules"]["ไฟล์"], files["form.rules"]["sha256"])},
                    "examples": [keep(C / f["ไฟล์"], f["sha256"]) for f in src["ไฟล์"] if f["ใช้เป็น"] == "examples"]}
        bid = f"b_v2w3_dig_{cat}"
        box(bid, G3, src["label"], src["detail"], 360, 90 + 170 * i, "ใบงาน", [("out", "ผลเจาะ"), ("park", "พักงาน")],
            executor, ["web-pages", "py:pypdf"], f"v2 · {src['label']}", "v2 · 3 ลำต้น")
        pipe(CAT_SW, sw["outputs"][i]["id"], bid, f"p_{bid[2:]}_in")
        pipe(bid, f"p_{bid[2:]}_out", G3, GP[G3][1][0])
        pipe(bid, f"p_{bid[2:]}_park", HOLD[G3], "in")
    hold_and_backup(G3, cn["v2_hold3"]["label"], cn["v2_hold3"]["detail"], "🗄 แบ็กอัป · กรุ๊ป 3 v2", cn["v2_bk3"]["detail"],
                    700, 90, 700, 260)
    pipe(IN_W3, "out", G3, GP[G3][0][0])
    pipe(G3, GP[G3][0][0], CAT_SW, "in")
    pipe(CAT_SW, "other", HOLD[G3], "in")

    # ---- กรุ๊ป 4 · แก่นข่าว v2 และ กรุ๊ป 5 · กิ่ง v2 (ชุด D)
    def dexec(b) -> dict:
        s = b["ตั้งค่า"]
        if s.get("type") == "python":
            scripts = [keep(D / p) for p in b["ไฟล์"]]
            return {"type": "python", "scripts": scripts, "main": s["main"],
                    "packages": ["tzdata"] if s["main"] == "ดึงราคา.py" else []}  # 5.5 ใช้ zoneinfo: Windows ต้องมี tzdata
        put = b["วางไฟล์"]
        md = D / put["agents_md"]
        keep(md, upload=False)
        return {"type": "agent", "provider": s["provider"], "model": s["model"], "effort": s["effort"],
                "agents_md": md.read_text(encoding="utf-8"), "internet": s["internet"], "answer": "form",
                "form": {"schema": keep(D / put["form.schema"]), "rules": keep(D / put["form.rules"])}}

    def dbx(bid, g, label, x, y, inp, outs, requires):
        b = dbox[label]
        assert [o for o in b["ทางออก"]] == [n for _, n in outs], (label, b["ทางออก"])
        cat = "v2 · 4 แก่นข่าว" if g == G4 else "v2 · 5 กิ่ง"
        box(bid, g, label, b["รายละเอียด"], x, y, inp, outs, dexec(b), requires, f"v2 · {label}", cat)
        pipe(bid, f"p_{bid[2:]}_park", HOLD[g], "in")

    gl4, gl5 = "4 · แก่นข่าว v2", "5 · กิ่ง v2"
    group(G4, gl4, dgroup[gl4]["รายละเอียด"], 970, 450)
    dbx("b_v2w3_41", G4, "4.1 นักข่าวบอกแก่นข่าว", 90, 90, "ผลเจาะ", [("out", "ส่งต่อ"), ("park", "พักงาน")], [])
    dbx("b_v2w3_42", G4, "4.2 ผิดจากที่คาดไหม", 380, 90, "รับ", [("out", "ส่งต่อ"), ("park", "พักงาน")], [])
    dbx("b_v2w3_43", G4, "4.3 บก.ชั่งน้ำหนักแก่นข่าว", 670, 90, "รับ", [("out", "แก่นข่าว"), ("park", "พักงาน")], [])
    hold_and_backup(G4, "4.4 พักงาน · แก่นข่าว v2", dgate[(gl4, "store")]["รายละเอียด"],
                    "🗄 แบ็กอัป · กรุ๊ป 4 v2", dgate[(gl4, "backup")]["รายละเอียด"], 380, 290, 670, 290)
    pipe(G3, GP[G3][1][0], G4, GP[G4][0][0])
    pipe(G4, GP[G4][0][0], "b_v2w3_41", "p_v2w3_41_in")
    pipe("b_v2w3_41", "p_v2w3_41_out", "b_v2w3_42", "p_v2w3_42_in")
    pipe("b_v2w3_42", "p_v2w3_42_out", "b_v2w3_43", "p_v2w3_43_in")
    pipe("b_v2w3_43", "p_v2w3_43_out", G4, GP[G4][1][0])

    group(G5, gl5, dgroup[gl5]["รายละเอียด"] + (" · ⑂ สองตัวข้ามกล่อง AI ที่ไม่มีงาน (ไม่เรียก AI เปล่า)" if SKIPS else ""),
          1430, 530)
    dbx("b_v2w3_51", G5, "5.1 แตกกิ่ง", 90, 90, "แก่นข่าว", [("out", "ส่งตัดแต่งกิ่ง"), ("park", "พักงาน")], [])
    dbx("b_v2w3_52", G5, "5.2 ตัดแต่งกิ่ง", 380, 90, "รับ", [("out", "ส่งค้นกิ่ง"), ("park", "พักงาน")], [])
    dbx("b_v2w3_53", G5, "5.3 นักเจาะกิ่ง", 900, 90, "รับ", [("out", "ผลกิ่ง"), ("park", "พักงาน")], ["web-pages", "py:pypdf"])
    dbx("b_v2w3_54", G5, "5.4 เลือกหุ้นก่อนดูราคา", 330, 330, "รับ", [("out", "ล็อกรายชื่อ"), ("park", "พักงาน")], ["py:tzdata"])
    dbx("b_v2w3_55", G5, "5.5 ดึงราคาจริง", 620, 330, "รับ", [("out", "ราคา"), ("park", "พักงาน")], [])
    dbx("b_v2w3_56", G5, "5.6 รวมผลกิ่ง", 910, 330, "รับ", [("out", "รวมผลกิ่ง"), ("park", "พักงาน")], [])
    if SKIPS:
        gate(DOC_SW, G5, "⑂ มีกิ่งค้นเอกสารไหม",
             "อ่านช่อง ทางค้นเอกสาร ใน _กิ่งที่เลือก-<รหัส>.json ที่ 5.2 เขียน (ไฟล์เดียวที่มีช่องนี้) · ค้น → 5.3 นักเจาะกิ่ง · "
             "ข้าม → ไม่เรียก AI ของ 5.3 (ชิ้นเหมือน 5.3 ส่งผ่านทุกไบต์) · ไม่มีค่าหรือค่าแปลก → 5.3 ซึ่งตรวจไฟล์เองแล้วพักงานพร้อมเหตุผล",
             670, 90, {"type": "switch", "field": "ทางค้นเอกสาร"}, [{"id": "in", "name": "เข้า"}],
             [{"id": "w_search", "name": "ค้น", "when": "5.2 เลือกกิ่งไปค้นเอกสารอย่างน้อย 1 กิ่ง · ไป 5.3 นักเจาะกิ่ง"},
              {"id": "w_skip", "name": "ข้าม", "when": "ไม่มีกิ่งค้นเอกสาร · ข้าม 5.3 ไปดูว่ามีกิ่งวัดราคาไหม"},
              {"id": "other", "name": "ไม่ตรงทางไหน"}])
        gate(PRICE_SW, G5, "⑂ มีกิ่งวัดราคาไหม",
             "อ่านช่อง ทางวัดราคา ใน _กิ่งที่เลือก-<รหัส>.json ที่ 5.2 เขียน · วัด → 5.4 เลือกหุ้นก่อนดูราคา → 5.5 ดึงราคาจริง · "
             "ข้าม → 5.6 รวมผลกิ่ง (ไม่เรียก AI ของ 5.4 · ชิ้นเหมือน 5.4 และ 5.5 ส่งผ่าน) · ไม่มีค่าหรือค่าแปลก → 5.4 ซึ่งตรวจเอง",
             90, 330, {"type": "switch", "field": "ทางวัดราคา"}, [{"id": "in", "name": "เข้า"}],
             [{"id": "w_price", "name": "วัด", "when": "5.2 เลือกกิ่งวัดราคา 1 กิ่ง · ไป 5.4 เลือกหุ้นก่อนดูราคา"},
              {"id": "w_skip", "name": "ข้าม", "when": "ไม่มีกิ่งวัดราคา · ข้ามไป 5.6 รวมผลกิ่ง"},
              {"id": "other", "name": "ไม่ตรงทางไหน"}])
    hold_and_backup(G5, "5.7 พักงาน · กิ่ง v2", dgate[(gl5, "store")]["รายละเอียด"],
                    "🗄 แบ็กอัป · กรุ๊ป 5 v2", dgate[(gl5, "backup")]["รายละเอียด"], 1200, 90, 1200, 290)
    pipe(G4, GP[G4][1][0], G5, GP[G5][0][0])
    pipe(G5, GP[G5][0][0], "b_v2w3_51", "p_v2w3_51_in")
    pipe("b_v2w3_51", "p_v2w3_51_out", "b_v2w3_52", "p_v2w3_52_in")
    if SKIPS:
        pipe("b_v2w3_52", "p_v2w3_52_out", DOC_SW, "in")
        pipe(DOC_SW, "w_search", "b_v2w3_53", "p_v2w3_53_in")
        pipe(DOC_SW, "other", "b_v2w3_53", "p_v2w3_53_in")  # ค่าแปลก: 5.3 ตรวจไฟล์เองแล้วพักพร้อมเหตุผล (ไม่เดาทาง)
        pipe(DOC_SW, "w_skip", PRICE_SW, "in")
        pipe("b_v2w3_53", "p_v2w3_53_out", PRICE_SW, "in")
        pipe(PRICE_SW, "w_price", "b_v2w3_54", "p_v2w3_54_in")
        pipe(PRICE_SW, "other", "b_v2w3_54", "p_v2w3_54_in")
        pipe(PRICE_SW, "w_skip", "b_v2w3_56", "p_v2w3_56_in")
    else:
        pipe("b_v2w3_52", "p_v2w3_52_out", "b_v2w3_53", "p_v2w3_53_in")
        pipe("b_v2w3_53", "p_v2w3_53_out", "b_v2w3_54", "p_v2w3_54_in")
    pipe("b_v2w3_54", "p_v2w3_54_out", "b_v2w3_55", "p_v2w3_55_in")
    pipe("b_v2w3_55", "p_v2w3_55_out", "b_v2w3_56", "p_v2w3_56_in")
    pipe("b_v2w3_56", "p_v2w3_56_out", G5, GP[G5][1][0])

    # ---- กรุ๊ป 6 · ตรวจตัวเลขและหลักฐาน v2 (ชุด C)
    group(G6, cgroup["g_v2_check"]["label"], cgroup["g_v2_check"]["detail"], 900, 420)
    for bid, key, x, inp, out, req in (("b_v2w3_61", "v2_numcheck", 90, "ผลกิ่ง", "ตรวจแล้ว", ["web-pages"]),
                                       ("b_v2w3_62", "v2_evidence", 380, "ตรวจแล้ว", "หลักฐาน", [])):
        src = cn[key]
        files = {f["ใช้เป็น"]: f for f in src["ไฟล์"]}
        ex = src["executor"]
        md = C / files["คู่มือ (agents_md)"]["ไฟล์"]
        keep(md, files["คู่มือ (agents_md)"]["sha256"], upload=False)
        executor = {"type": "agent", "provider": ex["provider"], "model": ex["model"], "effort": ex["effort"],
                    "agents_md": md.read_text(encoding="utf-8"), "internet": ex["internet"], "answer": "form",
                    "form": {"schema": keep(C / files["form.schema"]["ไฟล์"], files["form.schema"]["sha256"]),
                             "rules": keep(C / files["form.rules"]["ไฟล์"], files["form.rules"]["sha256"])}}
        assert src["requires"] == req, (key, src["requires"])
        box(bid, G6, src["label"], src["detail"], x, 90, inp, [("out", out), ("park", "พักงาน")], executor, req,
            f"v2 · {src['label']}", "v2 · 6 ตรวจ")
        pipe(bid, f"p_{bid[2:]}_park", HOLD[G6], "in")
    hold_and_backup(G6, cn["v2_hold6"]["label"], cn["v2_hold6"]["detail"], "🗄 แบ็กอัป · กรุ๊ป 6 v2", cn["v2_bk6"]["detail"],
                    670, 90, 670, 260)
    pipe(G5, GP[G5][1][0], G6, GP[G6][0][0])
    pipe(G6, GP[G6][0][0], "b_v2w3_61", "p_v2w3_61_in")
    pipe("b_v2w3_61", "p_v2w3_61_out", "b_v2w3_62", "p_v2w3_62_in")
    pipe("b_v2w3_62", "p_v2w3_62_out", G6, GP[G6][1][0])

    # ---- เกตส่ง (รหัสตายตัว)
    gate(SEND_W3, None, "ส่งไป เฝ้า 4 · ผลเจาะ v2", cn["v2_send4"]["detail"], *TOP[SEND_W3],
         {"type": "send", "factory": F4, "inbox": INBOX_W4}, [{"id": "in", "name": "เข้า"}], [])
    pipe(G6, GP[G6][1][0], SEND_W3, "in")
    return nodes, edges, blobs, agents


# ---------------------------------------------------------------- พื้นที่บนผัง (กรอบ x y w h ของ node ระดับบน)
def frame(n: dict) -> tuple[float, float, float, float]:
    if n.get("kind") == "group":
        return n["x"], n["y"], n.get("w") or 600, n.get("h") or 300
    rows = max(len(n.get("inputs") or []), len(n.get("outputs") or []), 1)
    if n.get("kind") == "gate":
        return n["x"], n["y"], GATE_W, 52 + 20 + rows * 24 + 10
    return n["x"], n["y"], BOX_W, 46 + 20 + rows * 24 + 10


def overlaps(team: list[dict], mine: list[dict]) -> list[str]:
    def hit(a, b):
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah
    top_team = [n for n in team if n.get("parent") is None and n.get("x") is not None]
    top_mine = [n for n in mine if n.get("parent") is None]
    return [f"{m['label']} ทับ {t['label']}" for m in top_mine for t in top_team if hit(frame(m), frame(t))]


def compile_issues(doc: dict) -> list[tuple]:
    sys.path.insert(0, str(ROOT / "server"))
    from anvil.compile import compile_flow
    r = compile_flow({"schema": "anvil-flow/1", "name": F, "nodes": doc["nodes"], "edges": doc["edges"]})
    return sorted({(i["level"], i["code"], i["message"]) for i in r["issues"] if i["level"] in ("error", "warning")})


# ---------------------------------------------------------------- --ทำผัง (ไม่แตะ Server)
if MAKE:
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    nodes, edges, blobs, agents = build()
    clash = sorted({n["id"] for n in nodes} & {n["id"] for n in snap["nodes"]} | {e["id"] for e in edges} & {e["id"] for e in snap["edges"]})
    if clash:
        sys.exit(f"รหัสซ้ำกับผังจริง: {clash}")
    after = {**snap, "nodes": snap["nodes"] + nodes, "edges": snap["edges"] + edges}
    AFTER.write_text(json.dumps(after, ensure_ascii=False, indent=1), encoding="utf-8")
    ADDED.write_text(json.dumps({
        "โรงงาน": F,
        "nodes": [n["id"] for n in nodes], "edges": [e["id"] for e in edges],
        "แตะของทีม": [],
        "วาล์ว": [],
        "ข้ามเฝ้า": [{"รหัส": IN_W3, "ชนิด": "รับ", "ปลาย": "เฝ้า 2 ตั้งประเด็น · t_v2_send_w2 (ส่งไป เฝ้า 3 · ใบงาน v2)"},
                    {"รหัส": SEND_W3, "ชนิด": "ส่ง", "ปลาย": f"{F4} · {INBOX_W4} (รับ · ผลเจาะ v2)"}],
        "Agent": {bid: name for bid, (name, _, _) in agents.items()},
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    before, now = compile_issues(snap), compile_issues(after)
    new = [i for i in now if i not in before]
    print(f"ผังหลัง.json: ของเดิม {len(snap['nodes'])} node {len(snap['edges'])} ท่อ + ใหม่ {len(nodes)} node {len(edges)} ท่อ")
    print(f"ไฟล์ที่ต้องอัป {len(blobs)} ไฟล์ · Agent ที่ต้องสร้าง {len(agents)} ตัว")
    print("compile_flow ผังก่อน:", before or "ไม่มี error/warning")
    print("compile_flow ผังหลัง (ใหม่):", new or "ไม่มี error/warning ใหม่")
    print("ทับของทีม:", overlaps(snap["nodes"], nodes) or "ไม่ทับ")
    sys.exit(0)


# ---------------------------------------------------------------- คุยกับ Server
def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def doc(flow=F, cid=CID_READ):
    return call("POST", f"/api/live/{urllib.parse.quote(flow)}/sync", {"cid": cid, "ops": [], "selected": [], "want": []})


def step(t):
    print(f"\n== {t}")


nodes, edges, blobs, agents = build()
saved = json.loads(AFTER.read_text(encoding="utf-8"))
added = json.loads(ADDED.read_text(encoding="utf-8"))
snap = json.loads(SNAP.read_text(encoding="utf-8"))
mine_n, mine_e = {n["id"] for n in nodes}, {e["id"] for e in edges}
step("1) ไฟล์ที่เตรียมไว้ตรงกับไฟล์ชุด C/D ตอนนี้")
want_after = {**snap, "nodes": snap["nodes"] + nodes, "edges": snap["edges"] + edges}
if json.dumps(want_after, ensure_ascii=False, sort_keys=True) != json.dumps(saved, ensure_ascii=False, sort_keys=True) \
        or set(added["nodes"]) != mine_n or set(added["edges"]) != mine_e:
    sys.exit("ไม่ตรง: ไฟล์ชุด C/D หรือผังจริงที่ดึงไว้เปลี่ยนหลังทำ ผังหลัง.json · รัน --ทำผัง ใหม่แล้วให้คุณTop ดูอีกรอบ")
print(f"ตรง · ใหม่ {len(nodes)} node {len(edges)} ท่อ · ไฟล์ {len(blobs)} · Agent {len(agents)}")

step("2) ไม่มีรอบรันค้าง")
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน · รอให้จบก่อน")
rs = call("GET", f"/api/flows/{QF}/runs?limit=50")
for x in (rs if isinstance(rs, list) else rs["runs"]):
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")
print("ไม่มี")

step("3) ผังจริงตอนนี้เทียบกับผังที่ดึงไว้ก่อนติดตั้ง")
r0 = doc()
live = r0["doc"]
ln, le = {n["id"]: n for n in live["nodes"]}, {e["id"]: e for e in live["edges"]}
sn, se = {n["id"]: n for n in snap["nodes"]}, {e["id"]: e for e in snap["edges"]}
same = ln == sn and le == se
print("เหมือนทุกอย่าง" if same else
      f"ต่างจากที่ดึงไว้ (ไม่ใช่ที่จะแตะ ไม่หยุด แต่ดูไว้): node เพิ่ม {sorted(set(ln) - set(sn))} หาย {sorted(set(sn) - set(ln))} "
      f"แก้ {sorted(k for k in ln if k in sn and ln[k] != sn[k])} · ท่อเพิ่ม {sorted(set(le) - set(se))} หาย {sorted(set(se) - set(le))}")
problems = []
taken = sorted((mine_n & set(ln)) | (mine_e & set(le)))
if taken:
    problems.append(f"รหัสที่จะสร้างมีในผังแล้ว: {taken}")
hit = overlaps(live["nodes"], nodes)
if hit:
    problems.append(f"ที่ที่จะวางมีของอยู่แล้ว: {hit}")
locks = [lk for lk in r0["locks"] if lk.get("key") in mine_n]
if locks:
    problems.append(f"มีคนเปิดกล่องที่จะแตะ: {locks}")
print("คนที่เปิดผังอยู่:", [p.get("name") for p in r0.get("people") or []] or "ไม่มี", "· ล็อก:", r0["locks"] or "ไม่มี")
lib = call("GET", f"/api/flows/{QF}/agents")["agents"]
names = {a["name"] for a in lib}
dup = sorted(n for n, _, _ in agents.values() if n in names)
if dup:
    problems.append(f"ชื่อ Agent มีในคลังแล้ว: {dup}")
print(f"คลัง Agent ของโรงงานมี {len(lib)} ตัว · ชื่อใหม่ซ้ำ: {dup or 'ไม่มี'}")

step("4) ตรวจผังหลังติดตั้ง (compile_flow ของ Server บนสำเนา ไม่ส่งอะไรไป Server)")
trial = {**live, "nodes": live["nodes"] + nodes, "edges": live["edges"] + edges}
before, now = compile_issues(live), compile_issues(trial)
new_issues = [i for i in now if i not in before]
print("ผังตอนนี้:", before or "ไม่มี error/warning")
print("ของใหม่:", new_issues or "ไม่มี error/warning ใหม่")
if any(i[0] == "error" for i in new_issues):
    problems.append("ผังใหม่มี error ใหม่")
chk = call("GET", f"/api/flows/{QF}/check")
print("ตรวจผังของ Server (ตอนนี้):", chk.get("counts"))

step("5) ปลายทางข้ามเฝ้า")
d4 = doc(F4)["doc"]
inbox = next((n for n in d4["nodes"] if n["id"] == INBOX_W4), None)
if inbox and (inbox.get("gate") or {}).get("type") == "receive":
    print(f"{F4} มีช่อง {INBOX_W4} '{inbox['label']}' แล้ว (autostart={inbox['gate'].get('autostart')})")
else:
    print(f"{F4} ยังไม่มีช่อง {INBOX_W4} · ต้องติดตั้งเฝ้า 4 ก่อน (ลำดับ 4 → 3)")
    if GO:
        problems.append(f"{F4} ยังไม่มีช่องรับ {INBOX_W4}")
ws = call("GET", "/api/workers")["workers"]
for need in ("py:pypdf", "py:tzdata"):
    have = [w["name"] for w in ws if need[3:] in (w.get("py") or [])]
    print(f"เครื่องที่มี {need[3:]}: {have or 'ไม่มีเลย'}")
    if not have:
        problems.append(f"ไม่มีเครื่องไหนมี {need[3:]} · งานของกล่องที่ต้องใช้จะไม่มีใครรับ")

step("แผน")
by_group = {}
for n in nodes:
    by_group.setdefault(n.get("parent") or "(ระดับบน)", []).append(n["label"])
for g, labels in by_group.items():
    print(f"· {ln.get(g, {}).get('label') or next((n['label'] for n in nodes if n['id'] == g), g)}: {' · '.join(labels)}")
print(f"· อัปไฟล์ {len(blobs)} ไฟล์ (PUT /api/blobs) · สร้าง Agent {len(agents)} ตัวในคลังของ {F} (ชื่อขึ้นต้น 'v2 · ')")
print(f"· ops ในห้อง: node ใหม่ {len(nodes)} · ท่อใหม่ {len(edges)} · ไม่แก้/ไม่ลบของทีม · ไม่มีวาล์วต้องตั้ง")
if problems:
    sys.exit("หยุด: " + " | ".join(problems))
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อติดตั้ง)")

# ================================================================ --go
step("สำรอง")
BACKUP.write_text(json.dumps({"rev": r0["rev"], "epoch": r0["epoch"], "doc": live,
                              "agents": [{"id": a["id"], "name": a["name"], "rev": a.get("rev")} for a in lib],
                              "valves": call("GET", f"/api/valves?flow={QF}")}, ensure_ascii=False, indent=1), encoding="utf-8")
print(BACKUP.name, "(ผังทั้งหมด + รายชื่อคลัง Agent · ไม่แก้ Agent เดิมตัวไหน จึงไม่ต้องสำรองเนื้อ Agent)")

step("อัปไฟล์")
for digest, path in blobs.items():
    data = path.read_bytes()
    assert sha(data) == digest, path
    call("PUT", f"/api/blobs/{digest}", raw=data, ctype="application/octet-stream")
print(f"อัปแล้ว {len(blobs)} ไฟล์")

step("สร้าง Agent")
made = {}
for bid, (name, category, df) in agents.items():
    a = call("POST", f"/api/flows/{QF}/agents", {"name": name, "category": category, "total": 1, "def": df})
    a = a.get("agent", a)
    made[bid] = {"id": a["id"], "name": a["name"], "rev": a["rev"], "def": a["def"]}
    DONE.write_text(json.dumps({"agents": {k: {"id": v["id"], "name": v["name"]} for k, v in made.items()}},
                               ensure_ascii=False, indent=1), encoding="utf-8")  # เขียนทุกตัว: พังกลางทาง ย้อนกลับ.py ยังรู้ว่าสร้างอะไรไปแล้ว
    print("·", a["id"], a["name"])

step("ops ในห้อง")
ops = []
for n in nodes:
    n = copy.deepcopy(n)
    if n["id"] in made:
        m = made[n["id"]]
        n["executor"] = {**m["def"], "agent": {"id": m["id"], "name": m["name"], "rev": m["rev"]}}
    ops.append({"k": "node", "id": n["id"], "set": n, "new": True})
ops += [{"k": "edge", "id": e["id"], "v": {"from": e["from"], "to": e["to"]}} for e in edges]
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

step("ตรวจของที่ห้องเก็บ")
g = doc(cid=CID)["doc"]
gn, ge = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
miss = [n["label"] for n in nodes if n["id"] not in gn or gn[n["id"]].get("parent") != n["parent"]
        or gn[n["id"]].get("inputs") != n["inputs"] or gn[n["id"]].get("outputs") != n["outputs"]]
miss += [f"Agent ของ {n['label']}" for n in nodes if n["id"] in made and (gn.get(n["id"], {}).get("executor") or {}).get("agent", {}).get("id") != made[n["id"]]["id"]]
miss += [f"ท่อ {e['id']}" for e in edges if ge.get(e["id"], {}).get("from") != e["from"] or ge.get(e["id"], {}).get("to") != e["to"]]
team_changed = [k for k in ln if gn.get(k) != ln[k]] + [k for k in le if ge.get(k) != le[k]]
print("ของใหม่ที่ไม่ตรง:", miss or "ไม่มี")
print("ของทีมที่เปลี่ยน:", team_changed or "ไม่มี")
chk = call("GET", f"/api/flows/{QF}/check")
print("ตรวจผังของ Server:", chk.get("counts"))
mine = [i for i in chk.get("issues", []) if i.get("level") in ("error", "warning") and (i.get("node") in mine_n or i.get("edge") in mine_e)]
for i in mine:
    print("  ", i.get("level"), i.get("code"), i.get("message"))
print("วาล์ว: ไม่มีวาล์วต้องตั้ง (เกตรับไม่เริ่มเอง · ข่าวเข้าสาย v2 ได้ทางเดียวคือเฝ้า 2 ส่งมาแล้วคนกด ▶)")
if miss or any(i.get("level") == "error" for i in mine):
    sys.exit("มีที่ไม่ตรงหรือ error · ดูข้างบน (ย้อนกลับ: ย้อนกลับ.py --go)")
print("\nเสร็จ")
