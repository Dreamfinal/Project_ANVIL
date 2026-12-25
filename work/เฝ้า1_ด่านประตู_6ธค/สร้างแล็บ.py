"""ขั้น 0–1 (คุณTop 6 ธ.ค. 2569 "เริ่มขั้น 0–1 ได้เลย"): สร้างโรงงานแล็บ "แล็บผัง เฝ้า 1" จากเฝ้า 1 จริง แล้วใส่กล่อง News Value

- ก๊อปเฝ้า 1 ด้วยตัวก๊อปของ ANVIL (ผัง + คลัง Agent + Note) แล้วตัดเหลือกรุ๊ป "4 · คัดข่าว v2" (สายล่างของเรา) อย่างเดียว
- ทางเข้า: 📥 ช่องรับ "รับ · ข่าวแล็บ" ต่อเข้ากรุ๊ป 4 (แทนท่อจาก 1.4) · วาล์วในกรุ๊ปเปิด
- กล่อง 4.1ข เปลี่ยนเป็น "4.1ข News Value · บก.ตัดสิน" (Agent ใหม่ในคลังของแล็บ · ไฟล์จาก ใหม่/4.1ข News Value/)
  ทางออก คิวก คิวข คิวรอ → 🗂 ตู้ · ทิ้ง → 4.3 ข่าวตกรอบ · พักงาน → 4.4
- 🗂 ตู้: เรียงด้วยช่อง "คิว" ตาม Note ใหม่ "ลำดับคิว" · ช่องออกปิด · ส่งไปได้แค่ "แล็บไม้บรรทัด เฝ้า 2" (ไม่มีทางไปโรงงานจริง)
- Note "ข่าวที่ส่งต่อแล้ว v2" และ "ผลคัดข่าว v2" ของแล็บล้างเหลือหัวกระดาษ (ไม่งั้น 4.1ค จะเห็นข่าวจริงที่ผ่านไปแล้วเป็นข่าวซ้ำ)
- ไม่แตะโรงงานจริง: อ่านเฝ้า 1 อย่างเดียว (ตัวก๊อปของ ANVIL อ่านต้นฉบับ)
- 🛢 4.0 เช็กซ้ำก่อนคัด ใช้ถังของแล็บเอง "แล็บ · สาย v2 ข่าวเข้าคัด" (ถังจำใช้ร่วมกันทุกโรงงานตามชื่อ)

- 7 ธ.ค. 2569 (แผน_ย้ายเช็กซ้ำหลังด่าน.md · คุณTop "ลงมือทำตามแผนได้เลย"): ลำดับใหม่ 4.1ก → 4.1ข → 4.1ค → 🗂 ตู้
  4.1ข คิวก คิวข คิวรอ → 4.1ค · 4.1ค ไม่ซ้ำ → 🗂 ตู้ · ทิ้ง พักงาน ซ้ำ ไปที่เดิม
  --ผังเดิม = ย้อนกลับเป็นรุ่น 2.6 (4.1ก → 4.1ค → 4.1ข → ตู้) พร้อมไฟล์กล่องจาก ใหม่/รุ่น2.6_ก่อนย้าย/

- 7 ธ.ค. 2569 ดึก: **แช่แข็งรุ่น 2.7** (แผน_วัดและแช่แข็งเฝ้า2.md ขั้น 1) · ไฟล์กล่องใน ใหม่/ ต้องตรง แช่แข็ง_v2.7/รหัสไฟล์.json
  ไม่ตรง = หยุด · ปลดด้วย --ปลดแช่แข็ง เมื่อคุณTop สั่งให้กลับมาแก้เฝ้า 1 เท่านั้น

python สร้างแล็บ.py (ดูอย่างเดียว) · --go · --ผังเดิม --go · --ปลดแช่แข็ง
รันซ้ำได้: ลงไฟล์กล่องรุ่นล่าสุดจาก ใหม่/4.1ข News Value/ (Agent เดิม ขึ้นรุ่นใหม่) · Note ของแล็บกลับเป็นหัวกระดาษ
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
H = Path(__file__).resolve().parent
OLD_ORDER = "--ผังเดิม" in sys.argv  # ย้อนกลับเป็นรุ่น 2.6
FILES = H / "ใหม่" / "รุ่น2.6_ก่อนย้าย" if OLD_ORDER else H / "ใหม่"
BOXF = FILES / "4.1ข News Value"
API = "http://127.0.0.1:8790"
SRC, LAB = "เฝ้า 1 เฝ้าคู่แข่ง", "แล็บผัง เฝ้า 1"
NEXT_LAB = "แล็บไม้บรรทัด เฝ้า 2"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล", "โรงงานอัพขึ้นเว็บ"}
GO = "--go" in sys.argv
G4, VALVE, BOX, CAB, CUT, PARK, SEND = "g_v2w1_cut", "t_v2w1_valve", "b_v2w1_41b", "t_v2w1_cab", "t_v2w1_cut", "t_v2w1_park", "t_v2_send_w1"
IN = "t_lab1_in"
MEM, LAB_BUCKET = "t_v2w1_mem", "แล็บ · สาย v2 ข่าวเข้าคัด"  # 🛢 ถังจำใช้ร่วมกันทุกโรงงานตามชื่อ: แล็บต้องมีถังของตัวเอง
AGENT_NAME = "4.1ข News Value · บก.ตัดสิน (แล็บ)"
SCHEMA, RULES = "ด่านประตู.schema.json", "ด่านประตู.rules.py"
PORTS = [("p_nv_a", "คิวก"), ("p_nv_b", "คิวข"), ("p_nv_w", "คิวรอ"), ("p_nv_cut", "ทิ้ง"), ("p_nv_park", "พักงาน")]
QUEUE_NOTE_NAME = "ลำดับคิว"
QUEUE_NOTE = """# ลำดับคิว

🗂 ตู้เอกสาร v2 อ่าน Note นี้ เรียงข่าวตามช่อง "คิว" ที่กล่อง 4.1ข News Value ติดให้ (บัตรคิว + ติดกระแสไหม)
บรรทัดที่ขึ้นต้นด้วยเลขเท่านั้นที่ตู้อ่าน · คำหลัง ":" คือรหัสในช่อง คิว

1 คิวก ติดกระแส: QA1
2 คิวก: QA2
3 คิวข ติดกระแส: QB1
4 คิวข: QB2
5 คิวรอ: QW
"""


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
if not OLD_ORDER and "--ปลดแช่แข็ง" not in sys.argv:  # รุ่น 2.7 แช่แข็งแล้ว: ไฟล์ใน ใหม่/ ห้ามเปลี่ยน
    frozen = json.loads((H / "แช่แข็ง_v2.7" / "รหัสไฟล์.json").read_text(encoding="utf-8"))["ไฟล์กล่อง"]
    moved_files = [k for k, v in frozen.items() if sha((FILES / k).read_bytes()) != v]
    if moved_files:
        sys.exit("เฝ้า 1 แช่แข็งรุ่น 2.7 แล้ว แต่ไฟล์เหล่านี้ใน ใหม่/ ไม่ตรงรุ่นแช่แข็ง: " + ", ".join(moved_files)
                 + " · คืนไฟล์จาก แช่แข็ง_v2.7/ หรือใส่ --ปลดแช่แข็ง ถ้าคุณTop สั่งให้แก้เฝ้า 1")
    print("ไฟล์กล่องตรงรุ่นแช่แข็ง 2.7 ทุกไฟล์")
have = {p["name"] for p in call("GET", "/api/projects").get("projects", [])}
blobs = {n: (BOXF / n).read_bytes() for n in (SCHEMA, RULES)}
md = (BOXF / "AGENTS.md").read_text(encoding="utf-8")
# 7 ธ.ค. 2569: 4.1ค เทียบซ้ำ รุ่น 2 (เลขข้อเหตุการณ์ · แผน_แก้ข่าวซ้ำ_4.1ค.md) ลงจาก ใหม่/4.1ค เทียบซ้ำ/ ด้วย · กล่องเดิม ท่อ Note concurrency คงเดิม
CMPF, CMP, CMP_NAME = FILES / "4.1ค เทียบซ้ำ", "b_v2w1_41c", "4.1ค เทียบซ้ำ (แล็บ)"
TAG, TAG_OUT, CMP_IN, CMP_NEW, BOX_IN = "b_v2w1_41", "p_v2w1_41_tag", "p_v2w1_41c_in", "p_v2w1_41c_new", "p_v2w1_41b_in"
CMP_SCHEMA, CMP_RULES = "เทียบซ้ำ.schema.json", "เทียบซ้ำ.rules.py"
cmp_blobs = {n: (CMPF / n).read_bytes() for n in (CMP_SCHEMA, CMP_RULES)}
cmp_md = (CMPF / "AGENTS.md").read_text(encoding="utf-8")
print("แล็บมีอยู่แล้ว" if LAB in have else f"จะก๊อป {SRC} → {LAB}")
print("ไฟล์:", {n: sha(b)[:10] for n, b in {**blobs, **cmp_blobs}.items()}, "· คู่มือ", len(md), "และ", len(cmp_md), "ตัวอักษร")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")

if LAB not in have:
    print("ก๊อป", call("POST", "/api/projects", {"name": LAB, "copy_from": SRC}))
d = call("GET", f"/api/flows/{q(LAB)}")
N = {n["id"]: n for n in d["nodes"]}
assert G4 in N and BOX in N, "ผังแล็บไม่มีกรุ๊ป 4 หรือกล่อง 4.1ข"

# ---- ตัดเหลือกรุ๊ป 4 -----------------------------------------------------------------------------------------
kids: dict = {}
for n in d["nodes"]:
    kids.setdefault(n.get("parent"), []).append(n["id"])
keep: set = set()


def add(i):
    keep.add(i)
    for c in kids.get(i, []):
        add(c)


add(G4)
d["nodes"] = [n for n in d["nodes"] if n["id"] in keep]
d["edges"] = [e for e in d["edges"] if e["from"]["node"] in keep and e["to"]["node"] in keep]
N = {n["id"]: n for n in d["nodes"]}

# ---- Note: ตัวก๊อปของ ANVIL ไม่ก๊อป Note · สร้างในแล็บแล้วผูกรหัสใหม่แทนรหัสของเฝ้า 1 ---------------------------------
real = {n["id"]: n for n in call("GET", f"/api/flows/{q(SRC)}/notes")["notes"]}
head_only = lambda t: "\n".join(ln for ln in t.splitlines() if not ln.startswith("- ")).rstrip() + "\n"  # noqa: E731
WANT = {"nt_d43335ecc3254f3a": lambda t: t,          # ลำดับเทรนด์: ของจริงตอนนี้
        "nt_c48679e149ef49e2": head_only,            # ข่าวที่ส่งต่อแล้ว v2: ว่าง (ไม่งั้นข่าวทดลองจะซ้ำกับข่าวจริง)
        "nt_f30ba7685bb54b32": head_only}            # ผลคัดข่าว v2: ว่าง
lab_notes = {n["name"]: n for n in call("GET", f"/api/flows/{q(LAB)}/notes")["notes"]}


def put_note(name, text):
    if name in lab_notes:
        call("PUT", f"/api/flows/{q(LAB)}/notes/{lab_notes[name]['id']}", {"text": text})
        return lab_notes[name]["id"]
    r = call("POST", f"/api/flows/{q(LAB)}/notes", {"name": name, "text": text})
    return r.get("note", r)["id"]


remap = {old: put_note(real[old]["name"], f(real[old]["text"])) for old, f in WANT.items()}
qn = {"id": put_note(QUEUE_NOTE_NAME, QUEUE_NOTE)}
print("Note ในแล็บ:", {real[o]["name"]: n for o, n in remap.items()}, "· ลำดับคิว", qn["id"])
for n in d["nodes"]:
    for x in n.get("notes") or []:
        x["id"] = remap.get(x["id"], x["id"])
    left = [x["id"] for x in n.get("notes") or [] if x["id"] not in remap.values()]
    if left:
        n["notes"] = [x for x in n["notes"] if x["id"] in remap.values()]
        print("เอา Note ที่แล็บไม่มีออกจาก", n.get("label"), left)

# ---- Agent ใหม่ในคลังของแล็บ ------------------------------------------------------------------------------------
for n, b in blobs.items():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
ref = {n: {"name": n, "sha256": sha(b), "size": len(b)} for n, b in blobs.items()}
adef = {"type": "agent", "provider": "codex", "agents_md": md, "extras": [], "answer": "form", "internet": False,
        "form": {"schema": ref[SCHEMA], "rules": ref[RULES]}}
lib = {a["name"]: a for a in call("GET", f"/api/flows/{q(LAB)}/agents")["agents"]}
old_ag = (N[BOX]["executor"].get("agent") or {}).get("id")
cat = next((a.get("category") or "" for a in lib.values() if a["id"] == old_ag), "")
if AGENT_NAME in lib:
    cur = call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": [lib[AGENT_NAME]["id"]]})["agents"][0]
    ag = call("PUT", f"/api/flows/{q(LAB)}/agents/{cur['id']}", {"def": adef, "base": cur["rev"]})
else:
    ag = call("POST", f"/api/flows/{q(LAB)}/agents", {"name": AGENT_NAME, "category": cat, "total": 1, "def": adef})
ag = ag.get("agent", ag)
print("Agent", ag["id"], ag["rev"][:10])

for n, b in cmp_blobs.items():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
cref = {n: {"name": n, "sha256": sha(b), "size": len(b)} for n, b in cmp_blobs.items()}
cdef = {"type": "agent", "provider": "codex", "agents_md": cmp_md, "extras": [], "answer": "form", "internet": False,
        "form": {"schema": cref[CMP_SCHEMA], "rules": cref[CMP_RULES]}}
old_cag = (N[CMP]["executor"].get("agent") or {}).get("id")
ccat = next((a.get("category") or "" for a in lib.values() if a["id"] == old_cag), "")
if CMP_NAME in lib:
    cur = call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": [lib[CMP_NAME]["id"]]})["agents"][0]
    cag = call("PUT", f"/api/flows/{q(LAB)}/agents/{cur['id']}", {"def": cdef, "base": cur["rev"]})
else:
    cag = call("POST", f"/api/flows/{q(LAB)}/agents", {"name": CMP_NAME, "category": ccat, "total": 1, "def": cdef})
cag = cag.get("agent", cag)
print("Agent 4.1ค", cag["id"], cag["rev"][:10])
N[CMP].update({"label": "4.1ค เทียบเรื่องซ้ำ",
               "detail": ("รุ่น 2 · " if OLD_ORDER else "รุ่น 3 · อยู่หลัง 4.1ข เห็นเฉพาะข่าวที่ได้บัตรคิว · ")
                         + "AI บอกว่าเรื่องหลักของข่าวนี้ตรงกับเหตุการณ์ข้อไหนของข่าวที่ผ่านไปแล้ว · โปรแกรมตัดสิน: ตรงข้อ 1 "
                         "(เรื่องหลักของข่าวเดิม) = ซ้ำ · ตรงข้อ 2 ขึ้นไป (ข่าวเดิมแค่เอ่ยถึง) = ไม่นับซ้ำ · ทำทีละงาน",
               "executor": {**cdef, "agent": {"id": cag["id"], "name": cag["name"], "rev": cag["rev"]}}})

# ---- กล่อง 4.1ข · ตู้ · ทางเข้า · วาล์ว · ส่ง ----------------------------------------------------------------------
box = N[BOX]
box.update({"label": "4.1ข News Value · บก.ตัดสิน",
            "detail": ("รุ่น 2.6 · " if OLD_ORDER else "รุ่น 2.7 · อยู่ก่อน 4.1ค เทียบซ้ำ · ") + "AI ตอบ News Value ทีละข้อ (ผลกระทบ: อะไรขยับ ตรงหัวข่าวไหม ถึงใคร กี่ % เกิดแล้วไหม ผู้มีอำนาจตัดสินใจทำแล้วไหม · โดดเด่น · ขัดแย้ง · "
                      "ผิดจากที่มีคนคาดไว้ · ความสนใจของคน · มีที่มา) พร้อมยกคำจากข่าว · โปรแกรมดูทันเวลาและกระแส (Note ลำดับเทรนด์) เอง "
                      "แล้วตัดสินบัตรคิว: ผลกระทบ (ตรงหัวข่าว · ถึงคนไทยจำนวนมากหรือนักลงทุนไทย · ราคาตลาดและตัวเลขเศรษฐกิจ ≥ 2%) + มีที่มา = ด่าน · "
                      "ติดกระแสหรือ News Value อื่น ≥ 3 ข้อ = คิวก · ไม่งั้นคิวข · ไม่ผ่านแต่ติดกระแส = คิวรอ · นอกนั้นทิ้ง "
                      "(ไม่บวกคะแนน) · AI คิดอย่างเดียว ไม่ออกเน็ต",
            "outputs": [{"id": i, "name": nm} for i, nm in PORTS], "on_fail": "p_nv_park",
            "executor": {**adef, "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}})
# ท่อของ 3 กล่องตามลำดับ (ท่อที่ไม่ได้ย้าย: 4.1ก พักงาน · 4.1ค ซ้ำ พักงาน · ทางเข้า วาล์ว 🛢 คงเดิม)
moved = {(BOX, None), (TAG, TAG_OUT), (CMP, CMP_NEW)}
d["edges"] = [e for e in d["edges"] if (e["from"]["node"], None) not in moved and (e["from"]["node"], e["from"]["port"]) not in moved]
pipe = lambda i, a, ap, b, bp: {"id": i, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}  # noqa: E731
if OLD_ORDER:  # รุ่น 2.6: 4.1ก → 4.1ค → 4.1ข → ตู้
    first, after_cmp = (CMP, CMP_IN), (BOX, BOX_IN)
    kept_to = (CAB, "in")
else:          # รุ่น 2.7: 4.1ก → 4.1ข → 4.1ค → ตู้
    first, after_cmp = (BOX, BOX_IN), (CAB, "in")
    kept_to = (CMP, CMP_IN)
d["edges"] += [pipe("e_lab1_tag", TAG, TAG_OUT, *first), pipe("e_lab1_cmp_new", CMP, CMP_NEW, *after_cmp)]
to = {"p_nv_a": kept_to, "p_nv_b": kept_to, "p_nv_w": kept_to, "p_nv_cut": (CUT, "in"), "p_nv_park": (PARK, "in")}
d["edges"] += [pipe(f"e_lab1_{p}", BOX, p, *t) for p, t in to.items()]
N[CAB]["gate"] = {**N[CAB]["gate"], "note": qn["id"], "field": "คิว", "open": False}
N[CAB]["detail"] = "ข่าวที่ได้บัตรคิว (ก ข รอ) รอที่นี่ เรียงตาม Note ลำดับคิว: คิวก ติดกระแส → คิวก → คิวข ติดกระแส → คิวข → คิวรอ · ช่องออกปิด (แล็บ)"
N[SEND]["gate"] = {"type": "send", "factory": NEXT_LAB, "inbox": "t_v2_in_w2"}
N[SEND]["label"] = f"ส่งไป {NEXT_LAB} · ข่าวคัดแล้ว v2"
N[CUT]["detail"] = "📥 ข่าวที่ บก.ตัดสิน ให้ทิ้ง พร้อมใบคัดข่าวที่บอกเหตุผล ไว้เปิดดูว่าทิ้งถูกไหม · ไม่ไปไหนต่อ"
if LAB_BUCKET not in {b["name"] for b in call("GET", "/api/memory")["buckets"]}:
    call("POST", "/api/memory", {"name": LAB_BUCKET})
N[MEM]["gate"]["bucket"] = LAB_BUCKET  # ไม่ให้แล็บอ่านหรือเขียนถังของเฝ้า 1 จริง (6 ธ.ค. รันจริงรอบแรกเจอ: ข่าวที่โรงงานจริงเห็นแล้วกลายเป็นข่าวซ้ำ)
if (N[VALVE].get("gate") or {}).get("open") is False:
    N[VALVE]["gate"]["open"] = True
if IN not in N:
    d["nodes"].append({"id": IN, "kind": "gate", "parent": None, "label": "รับ · ข่าวแล็บ", "detail": "ข่าวที่เรานำเข้าเพื่อทดลอง (ไม่มีท่อจากโรงงานจริง)",
                       "x": N[G4]["x"] - 500, "y": N[G4]["y"] + 300, "inputs": [], "outputs": [{"id": "out", "name": "ออก"}],
                       "gate": {"type": "receive", "autostart": False}})
d["edges"] = [e for e in d["edges"] if e.get("id") != "e_lab1_in"]
d["edges"].append({"id": "e_lab1_in", "from": {"node": IN, "port": "out"}, "to": {"node": G4, "port": "tp_v2w1_in"}})
d["name"] = LAB
call("PUT", f"/api/flows/{q(LAB)}", d)
d = call("GET", f"/api/flows/{q(LAB)}")
sends = [((n.get("gate") or {}).get("factory"), n["label"]) for n in d["nodes"] if (n.get("gate") or {}).get("type") == "send"]
bad = [s for s in sends if s[0] in REAL]
chk = call("GET", f"/api/flows/{q(LAB)}/check")
print(LAB, len(d["nodes"]), "กล่อง/เกต ·", len(d["edges"]), "ท่อ · ส่งไป:", sends, "· ไปโรงงานจริง:", bad or "ไม่มี")
print("ตรวจผัง", chk.get("counts"), [(i["level"], i["message"][:120]) for i in chk.get("issues", []) if i["level"] == "error"])
if bad:
    sys.exit("หยุด: มีทางไปโรงงานจริง")
