"""ประกอบผัง "โรงงานหาข่าว" จาก "ผังการหาข่าวที่ดี" (12 ขั้น + พักเรื่อง): 1 ขั้น = 1 สถานี

สายพานเดินหน้าอย่างเดียว (บอสของเจ้าของโปรเจคไม่เอาการวนกลับมาแก้): ไม่มีท่อย้อนกลับเลย
ทุกสถานียกเว้นสถานี 1 เป็นกล่องตรวจ (QC): ตรวจงานของสถานีก่อนหน้าก่อน ผิด = ส่งทิ้งทางพอร์ต "งานเสีย"
คะแนน 0 · ผ่าน = คะแนน 100 ระบบนับเป็นเฟลเรท (⛔ เสีย x%) ของสถานีก่อนหน้า

หน้าผัง: เรียงเป็นแถวเดียวซ้ายไปขวาแบบเวิร์กโฟลว์ · 5 กรอบตาม 5 ช่วง สถานีในกรอบเรียงซ้ายไปขวาระดับเดียวกัน
ท่อหลักเป็นเส้นตรง ทางแยก (พัก ข้ามไปตัดสิน งานเสีย) เดินเป็นรางใต้สถานี · ท้ายแถวเป็นกรอบสำเร็จ (ส่งต่อโรงงานอื่น)
กล่องเสีย (รวมงานเสียและงานที่หยุดกลางทางทุกสถานี) อยู่ท้ายแถวด้านล่าง
ยุบกรอบ (▾ บนหัวกรอบ) = เห็นภาพรวม 5 ช่วง

    server\\.venv\\Scripts\\python examples\\โรงงานหาข่าว\\สร้างผัง.py           # ตรวจผังอย่างเดียว
    server\\.venv\\Scripts\\python examples\\โรงงานหาข่าว\\สร้างผัง.py --save    # สร้าง/เขียนโปรเจกต์ใน Documents\\ANVIL

AGENTS.md ของแต่ละสถานี = ไฟล์ NN-*.md + _กติกากลาง.md
"""

import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "โรงงานหาข่าว"
API = "http://127.0.0.1:8790"
COMMON = (HERE / "_กติกากลาง.md").read_text(encoding="utf-8")
F, BAD = "แฟ้มเรื่อง", "งานเสีย"


def md(n: str) -> str:
    return next(HERE.glob(f"{n}-*.md")).read_text(encoding="utf-8").rstrip() + "\n\n---\n\n" + COMMON


NUM = {}  # station id → its number ("01" …), to find its AGENTS.md part and its panel in แผง/


def station(nid, n, label, ins, outs, parent=None, internet=True, check=True):
    """check = a QC station: checks the previous station's work first, wrong work leaves on "งานเสีย"."""
    NUM[nid] = n
    outs = [*outs, BAD] if check else outs
    # every file that moves through the factory is one markdown file (แฟ้มเรื่อง / ใบงานเสีย)
    return {"id": nid, "kind": "box", "parent": parent, "label": label, "x": 0, "y": 0,
            "inputs": [{"id": f"i{k}", "name": p, "required": True, "format": "md"} for k, p in enumerate(ins)],
            "outputs": [{"id": f"o{k}", "name": p, "format": "md"} for k, p in enumerate(outs)],
            "executor": {"type": "agent", "provider": "codex", "agents_md": md(n), "internet": internet,
                         "role": "qc" if check else "work", "effort": "medium"},
            "trigger": "each", "concurrency": None, "requires": []}


def empty(nid, label, ins, outs, parent=None):
    """A box with nothing attached: it passes what it gets through to its one way out (no AI, no token).
    The owner attaches an Agent or Python later if the box should do more."""
    return {"id": nid, "kind": "box", "parent": parent, "label": label, "x": 0, "y": 0,
            "inputs": [{"id": f"i{k}", "name": p, "required": True, "format": "md"} for k, p in enumerate(ins)],
            "outputs": [{"id": f"o{k}", "name": p, "format": "md"} for k, p in enumerate(outs)],
            "executor": {"type": "none"}, "trigger": "each", "concurrency": None, "requires": []}


def frame(gid, label, ins, outs):
    return {"id": gid, "kind": "group", "parent": None, "label": label, "x": 0, "y": 0, "w": 0, "h": 0, "collapsed": False,
            "inputs": [{"id": f"gi{k}", "name": p} for k, p in enumerate(ins)],
            "outputs": [{"id": f"go{k}", "name": p} for k, p in enumerate(outs)]}


# ---- the 5 phases (frames) and their stations, top to bottom
PHASES = [
    (frame("g1", "ช่วงที่ 1 · ตั้งประเด็น", [], ["ไปวางแผนและค้น", "หยุดกลางทาง", BAD]), [
        station("s1", "01", "1 บันทึกเบาะแส", ["เบาะแส"], ["มีร่องรอยให้ตาม", "ตามต้นทางไม่ได้"], "g1", check=False),
        station("s2", "02", "2 เลือกคนอ่านและผลที่มีต่อเขา", [F], ["เห็นผลต่อผู้อ่าน", "ยังไม่เห็นผล"], "g1", internet=False),
        station("s3", "03", "3 ตั้งคำถามที่คำตอบเปลี่ยนได้", [F], ["ทดสอบได้", "ไม่มีช่องว่างใหม่"], "g1"),
    ]),
    (frame("g2", "ช่วงที่ 2 · วางแผนและค้น", [F], ["ได้หลักฐานใหม่", "ไปตัดสิน", "หยุดกลางทาง", BAD]), [
        station("s4", "04", "4 เลือกหลักฐานชิ้นถัดไป", [F], ["ค้นจากระยะไกลได้", "ต้องใช้คนหรือหลักฐานเฉพาะ", "ไม่มีทางตรวจ"], "g2"),
        station("s5", "05", "5 ค้นการทำงานจริงจากระยะไกล", [F], ["ได้หลักฐานใหม่", "หาไม่พบหรือเข้าไม่ถึง"], "g2"),
    ]),
    (frame("g3", "ช่วงที่ 3 · ตรวจสิ่งที่พบ", ["หลักฐาน"], ["ไปตัดสิน", BAD]), [
        station("s6", "06", "6 ตรวจหลักฐานก่อนนำมาเชื่อม", [F], ["ตรงกรณี", "กันหลักฐานชิ้นนี้ออก"], "g3"),
        station("s7", "07", "7 เทียบสิ่งที่พบกับคำอธิบายอื่น", [F], ["รู้ว่าส่วนใดใช้ได้", "ข้อขัดแย้งยังค้าง"], "g3"),
        station("s8", "08", "8 เติมบริบทที่เปลี่ยนความหมาย", [F], ["ขอบเขตชัด"], "g3"),
    ]),
    (frame("g4", "ช่วงที่ 4 · ตัดสินทีละประโยค", [F], ["พร้อมส่ง", "หยุดกลางทาง", BAD]), [
        station("s9", "09", "9 เลือกประโยคที่หลักฐานพอรองรับ", [F], ["เขียนตามเดิม", "ลดขอบเขต", "พักข้อนี้"], "g4", internet=False),
        station("s10", "10", "10 ลองอ่านพาดหัวแล้วทวนความหมาย", [F], ["เข้าใจตรงกัน"], "g4", internet=False),
    ]),
    (frame("g5", "ช่วงที่ 5 · ส่งต่อและติดตาม", [F], ["จบรอบงาน", "พบเหตุเปิดตรวจ", "หยุดกลางทาง", BAD]), [
        station("s11", "11", "11 ส่งแฟ้มให้คนเขียนและผู้ตรวจ", [F], ["รับแฟ้ม", "มีข้อมูลใหม่กระทบข้อสรุป"], "g5"),
        station("s12", "12", "12 ติดตามเมื่อข้อมูลเปลี่ยน", [F], ["จบรอบงาน", "พบเหตุเปิดตรวจ"], "g5"),
    ]),
]
# owner 9 Nov 2026: the first station needs nothing put in (no lead = the agent finds one itself)
PHASES[0][1][0]["inputs"][0]["required"] = False
PHASES[0][1][0]["inputs"][0].pop("format")  # a lead can be any kind of file (text, a picture, a PDF)
# owner 9 Nov 2026: the parking station is an empty box (the station that parks a story writes its own note)
# owner 9 Nov 2026: a story that stops halfway (no way on, evidence not enough) is wrong work too: it goes to the
# box for wrong work, on its own port, so there is one place for everything that did not get through
FORCE_EMPTY = {"sp"}  # the old parking station (an Agent box, then an empty one): gone
# owner 9 Nov 2026: one box that gathers the wrong work of every station, and a "success" frame at the end
# of the line whose open ports will lead to the next factories. Empty boxes for now (they pass work through);
# an empty box has one way out, so the success frame holds two: ready to go on / waiting for a person
DONE = frame("g6", "สำเร็จ · ส่งต่อโรงงานอื่น", ["พร้อมส่งต่อ", "รอคนตัดสิน"], [])
DONE_BOXES = [empty("ok", "พร้อมส่งต่อ", [F], ["ส่งต่อโรงงานถัดไป"], "g6"),
              empty("hold", "รอคนตัดสินก่อนส่งต่อ", [F], ["รอคนตัดสิน"], "g6")]
TRASH = empty("bad", "กล่องเสีย · งานเสียและงานที่หยุดกลางทาง", [BAD, "หยุดกลางทาง"], ["ใบงานเสีย"])
for _p in TRASH["inputs"]:
    _p["required"] = False  # either port alone starts the box

# ---- layout: one line left to right like a workflow. Frames side by side, the same height; stations in
# a row inside, all at the same height, so the main pipe is one straight line. Side exits (พัก, ข้าม)
# run on rails under the stations / under the frames (the editor draws them: editor/src/route.ts)
BOX_W, GAP_IN = 210, 120        # a station is 210 wide; 120 between stations (room for the turns)
# inside a frame: room for the column of in-port names (the pipes start right of it), and for the column of
# out-port names plus the rails rising left of it (9 Nov 2026: pipes no longer run over the names)
PAD_L, PAD_R = 190, 250
TOP = 130                       # under the frame's title
FRAME_H = TOP + 210 + 90        # tallest station + room for 2 rails
FRAME_GAP = 160                 # between frames: room for the rails dropping and rising
nodes = []
x = 0
for g, inner in PHASES:
    w = PAD_L + len(inner) * BOX_W + (len(inner) - 1) * GAP_IN + PAD_R
    g.update(x=x, y=0, w=w, h=FRAME_H)
    nodes.append(g)
    for k, s in enumerate(inner):
        s.update(x=PAD_L + k * (BOX_W + GAP_IN), y=TOP)
        nodes.append(s)
    x += w + FRAME_GAP
# the success frame ends the line: "ready to go on" level with the stations, "waiting for a person" under it
EMPTY_H, EMPTY_GAP = 165, 40    # an empty box is about 165 tall
DONE.update(x=x, y=0, w=PAD_L + BOX_W + PAD_R, h=TOP + 2 * EMPTY_H + EMPTY_GAP + 40)
nodes.append(DONE)
for k, b in enumerate(DONE_BOXES):
    b.update(x=PAD_L, y=TOP + k * (EMPTY_H + EMPTY_GAP))
    nodes.append(b)
# the parking station and the box for wrong work sit under the end of the line, side by side:
# the พัก and งานเสีย rails run under all the frames into them
UNDER_Y = DONE["h"] + 60
TRASH.update(x=x - FRAME_GAP + 120, y=UNDER_Y)
nodes += [TRASH]

by_id = {n["id"]: n for n in nodes}
E = []


def port(nid, side, name):
    return next(p["id"] for p in by_id[nid][side] if p["name"] == name)


def pipe(a, out_name, b, in_name=F):
    """a's output named out_name → b's input named in_name (a frame's ports are its inputs/outputs too:
    inside a frame, the frame's input port is where a pipe starts, its output port where one ends)."""
    a_side = "inputs" if by_id[a]["kind"] == "group" and by_id[b].get("parent") == a else "outputs"
    b_side = "outputs" if by_id[b]["kind"] == "group" and by_id[a].get("parent") == b else "inputs"
    E.append({"id": f"e{len(E) + 1}", "from": {"node": a, "port": port(a, a_side, out_name)},
              "to": {"node": b, "port": port(b, b_side, in_name)}})


# ช่วงที่ 1
pipe("s1", "มีร่องรอยให้ตาม", "s2")
pipe("s2", "เห็นผลต่อผู้อ่าน", "s3")
pipe("s3", "ทดสอบได้", "g1", "ไปวางแผนและค้น")
for s, o in (("s1", "ตามต้นทางไม่ได้"), ("s2", "ยังไม่เห็นผล"), ("s3", "ไม่มีช่องว่างใหม่")):
    pipe(s, o, "g1", "หยุดกลางทาง")
# ช่วงที่ 2
pipe("g1", "ไปวางแผนและค้น", "g2")
pipe("g2", F, "s4")
pipe("s4", "ค้นจากระยะไกลได้", "s5")
pipe("s5", "ได้หลักฐานใหม่", "g2", "ได้หลักฐานใหม่")
pipe("s4", "ต้องใช้คนหรือหลักฐานเฉพาะ", "g2", "ไปตัดสิน")
pipe("s5", "หาไม่พบหรือเข้าไม่ถึง", "g2", "ไปตัดสิน")
pipe("s4", "ไม่มีทางตรวจ", "g2", "หยุดกลางทาง")
# ช่วงที่ 3
pipe("g2", "ได้หลักฐานใหม่", "g3", "หลักฐาน")
pipe("g3", "หลักฐาน", "s6")
pipe("s6", "ตรงกรณี", "s7")
pipe("s7", "รู้ว่าส่วนใดใช้ได้", "s8")
for s, o in (("s6", "กันหลักฐานชิ้นนี้ออก"), ("s7", "ข้อขัดแย้งยังค้าง"), ("s8", "ขอบเขตชัด")):
    pipe(s, o, "g3", "ไปตัดสิน")
# ช่วงที่ 4
pipe("g2", "ไปตัดสิน", "g4")
pipe("g3", "ไปตัดสิน", "g4")
pipe("g4", F, "s9")
pipe("s9", "เขียนตามเดิม", "s10")
pipe("s9", "ลดขอบเขต", "s10")
pipe("s10", "เข้าใจตรงกัน", "g4", "พร้อมส่ง")
pipe("s9", "พักข้อนี้", "g4", "หยุดกลางทาง")
# ช่วงที่ 5
pipe("g4", "พร้อมส่ง", "g5")
pipe("g5", F, "s11")
pipe("s11", "รับแฟ้ม", "s12")
pipe("s11", "มีข้อมูลใหม่กระทบข้อสรุป", "g5", "หยุดกลางทาง")
pipe("s12", "จบรอบงาน", "g5", "จบรอบงาน")
pipe("s12", "พบเหตุเปิดตรวจ", "g5", "พบเหตุเปิดตรวจ")
# หยุดกลางทาง: ไปกล่องเสีย ทางพอร์ตของตัวเอง
for g in ("g1", "g2", "g4", "g5"):
    pipe(g, "หยุดกลางทาง", "bad", "หยุดกลางทาง")
# สำเร็จ: แฟ้มพร้อมส่งต่อ กับแฟ้มที่ต้องให้คนตัดสินก่อน แยกกล่องกัน
pipe("g5", "จบรอบงาน", "g6", "พร้อมส่งต่อ")
pipe("g5", "พบเหตุเปิดตรวจ", "g6", "รอคนตัดสิน")
pipe("g6", "พร้อมส่งต่อ", "ok")
pipe("g6", "รอคนตัดสิน", "hold")
# งานเสีย: ทุกสถานีที่ตรวจงาน (2–12) ส่งใบงานเสียเข้ากล่องเสียกล่องเดียว ผ่านพอร์ตงานเสียของกรอบ
for g, inner in PHASES:
    for s in inner:
        if any(p["name"] == BAD for p in s["outputs"]):
            pipe(s["id"], BAD, g["id"], BAD)
    pipe(g["id"], BAD, "bad", BAD)
# "ส่งต่อโรงงานถัดไป" "รอคนตัดสิน" ของกรอบสำเร็จ และ "ใบงานเสีย" ของกล่องเสีย
# ไม่ต่อท่อ = ผลงานที่ออกจากโรงงาน (ดูในหน้า "ดูผลลัพธ์") · ท่อไปโรงงานอื่นต่อที่ "ส่งต่อโรงงานถัดไป" ภายหลัง

flow = {"schema": "anvil-flow/1", "name": NAME, "nodes": nodes, "edges": E}


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


def blob(data: bytes) -> dict:
    """Store a file on the server; the ref a box keeps for it."""
    digest = hashlib.sha256(data).hexdigest()
    req = urllib.request.Request(f"{API}/api/blobs/{digest}", method="PUT", data=data,
                                 headers={"Content-Type": "application/octet-stream"})
    with urllib.request.urlopen(req):
        pass
    return {"sha256": digest, "size": len(data)}


s, r = call("POST", "/api/compile", flow)
boxes = [n for n in nodes if n["kind"] == "box"]
print("กล่อง", len(boxes), "· กรอบ", sum(n["kind"] == "group" for n in nodes), "· ท่อ", len(E), "· ตรวจผัง:", "ผ่าน" if r["ok"] else "มีจุดผิด")
for i in r.get("issues", []):
    print(f"  {i['level']}: {i['message']}")
print("จุดเริ่ม:", r.get("entry_ports"), "· ปลายทาง:", len(r.get("sinks", [])), "พอร์ต")
if "--save" in sys.argv:
    if not r["ok"]:
        sys.exit("ผังยังมีจุดผิด ไม่บันทึก")
    q = urllib.parse.quote(NAME)
    s, p = call("GET", "/api/projects")
    if not any(x["name"] == NAME for x in p["projects"]):
        s, c = call("POST", "/api/projects", {"name": NAME})
        if s != 200:
            sys.exit(f"สร้างโปรเจกต์ไม่ได้: {c}")
    # boxes keep the library Agents the project already gave them (same box = same Agent), and their control
    # panels: a panel written by hand in แผง/NN-*.json replaces the box's panel (the values set are kept);
    # without one, the panel the box has stays
    s, old = call("GET", f"/api/flows/{q}")
    old_ex = {n["id"]: (n.get("executor") or {}) for n in (old.get("nodes") or [])} if s == 200 else {}
    had = {k: ex.get("agent") for k, ex in old_ex.items()}
    for n in boxes:
        if n["id"] not in NUM:  # an empty box: keeps whatever the owner attached to it in the editor
            if n["id"] not in FORCE_EMPTY and old_ex.get(n["id"], {}).get("type", "none") != "none":
                n["executor"] = old_ex[n["id"]]
            continue
        before = old_ex.get(n["id"], {}).get("panel")
        src = next((HERE / "แผง").glob(f"{NUM[n['id']]}-*.json"), None)
        if src:
            doc = json.loads(src.read_text(encoding="utf-8"))
            empty = {"schema": "anvil-panel-values/1", "values": {}, "presets": [], "preset": None}
            n["executor"]["panel"] = {
                "controls": blob(src.read_bytes()),
                "values": (before or {}).get("values") or blob(json.dumps(empty, ensure_ascii=False).encode("utf-8")),
                "count": len(doc["controls"]), "preset": (before or {}).get("preset")}
            print(f"แผง {n['label']}: {len(doc['controls'])} ปุ่ม จาก {src.name}")
        elif before:
            n["executor"]["panel"] = before
        if had.get(n["id"]):
            n["executor"]["agent"] = had[n["id"]]
            # the factory's own library (ANVIL phase 7 item 203), from the version it has now (base, item 189)
            aid = had[n["id"]]["id"]
            s, full = call("POST", f"/api/flows/{q}/agents/full", {"ids": [aid]})
            base = full["agents"][0]["rev"] if s == 200 and full.get("agents") else None
            s, _ = call("PUT", f"/api/flows/{q}/agents/{aid}",
                        {"name": n["label"], "def": {k: v for k, v in n["executor"].items() if k != "agent"}, **({"base": base} if base else {})})
    s, w = call("PUT", f"/api/flows/{q}", flow)
    if s != 200:
        sys.exit(f"บันทึกไม่ได้: {w}")
    print("บันทึกลงโฟลเดอร์แล้ว:", w["path"])
