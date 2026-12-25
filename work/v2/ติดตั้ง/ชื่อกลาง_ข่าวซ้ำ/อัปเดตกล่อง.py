"""อัปเดตไฟล์ของกล่อง v2 ในเฝ้า 2–4 ให้ตรงกับไฟล์ใน work/v2/<ชุด>/ใหม่/ (4 ธ.ค. 2569 บ่าย · ข่าวจากเว็บไหนก็ได้)

ใช้: python อัปเดตกล่อง.py เฝ้า1|เฝ้า2|เฝ้า3|เฝ้า4 [--go]   ·   ย้อนกลับ: python อัปเดตกล่อง.py เฝ้าN --คืน [--go]
- เฝ้า1 (เพิ่มเที่ยง 4 ธ.ค.): สร้าง Note ตาม ADD_NOTES ถ้ายังไม่มี แล้วแปะที่ Agent · --คืน ถอดออกจาก Agent แต่ Note ยังอยู่ (ลบเองได้)
- กล่อง v2 = รหัส box ใน ติดตั้ง/<เฝ้าN>/เพิ่ม.json · โฟลเดอร์ไฟล์ = <ชุด>/ใหม่/<ป้ายกล่อง> (ป้ายตรงชื่อโฟลเดอร์ทุกตัวอักษร)
- แก้ที่ Agent ในคลังของโรงงาน (PUT agents/<id> พร้อม base = rev เดิม) เท่านั้น · ห้องผังรับ Agent ใหม่ให้กล่องเอง
  แก้เฉพาะไฟล์ที่กล่องอ้างอยู่แล้ว (คู่มือ AGENTS.md · form.rules/schema · scripts · extras) ตามชื่อไฟล์ · ไม่แตะท่อ ตำแหน่ง ของทีม
- ไม่ใส่ --go = ดูอย่างเดียว · --go: เช็กไม่มีรอบค้าง/ไม่มีคนเปิดกล่อง → สำรอง def เดิม (สำรอง_<เฝ้าN>.json) → อัปไฟล์ → อัป Agent
  → ตรวจว่ากล่องในผังได้ Agent รุ่นใหม่ → ตรวจผังไม่มี error ใหม่
- --คืน: เอา def ใน สำรอง_<เฝ้าN>.json กลับ (ไฟล์เดิมยังอยู่ในคลังไฟล์)
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
V2 = H.parents[1]
API = "http://127.0.0.1:8790"
FACTORY = {"เฝ้า1": ("เฝ้า 1 เฝ้าคู่แข่ง", ["A_คัดข่าว"]),  # เพิ่ม 4 ธ.ค. เที่ยง: 4.1 จดทุกเหตุการณ์ + Note ตารางผล
           "เฝ้า2": ("เฝ้า 2 ตั้งประเด็น", ["B_ตั้งประเด็น"]),
           "เฝ้า3": ("เฝ้า 3 เจาะข้อมูล", ["C_ลำต้นและตรวจ", "D_แก่นและกิ่ง"]),
           "เฝ้า4": ("เฝ้า 4 เขียน", ["F_QC"])}
# Note ที่กล่องต้องแปะเพิ่ม (กล่อง → [(ชื่อ Note, โหมด, ข้อความตั้งต้นถ้ายังไม่มี)]) · สร้าง Note ถ้ายังไม่มี แล้วใส่ใน def.notes ของ Agent
RESULT_HEAD = "# ผลคัดข่าว v2\n\nกล่อง 4.1 บก.คัดข่าว เขียนเองทุกข่าวที่คัด ข่าวล่าสุดอยู่บนสุด · ยังไม่มีข่าว\n"
ADD_NOTES = {"b_v2w1_41": [("ผลคัดข่าว v2", "code_rw", RESULT_HEAD)]}
W = sys.argv[1] if len(sys.argv) > 1 else ""
if W not in FACTORY:
    sys.exit("ใส่ชื่อ: เฝ้า1 | เฝ้า2 | เฝ้า3 | เฝ้า4")
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
# --ยอมรอบ=<id,...>: รอบค้างที่ยอมให้มีได้ (เฉพาะจุด: รอบของคนอื่นที่ค้างรอ chat-api มาตั้งแต่ 3 ธ.ค. ในเฝ้า 4 แบบตอนติดตั้ง)
# ยอมได้ก็ต่อเมื่องานในรอบนั้นแค่รอคิว (READY) และไม่มีงานที่กล่อง v2 · รอบนั้นใช้ผังรุ่นของมันเอง การแก้ Agent ไม่ไปถึง
ALLOW = {x for a in sys.argv if a.startswith("--ยอมรอบ=") for x in a.split("=", 1)[1].split(",") if x}
F, SETS = FACTORY[W]
QF = urllib.parse.quote(F)
CID = f"claude-v2-update-{W}"
BAK = H / (f"สำรอง_{W}.json" if W != "เฝ้า1" else "สำรอง_อัปเดต_เฝ้า1.json")  # สำรอง_เฝ้า1.json เป็นของ เฝ้า1.py (ติดตั้งใหญ่) ห้ามทับ
# คำอธิบายกล่องที่ยังเอ่ยชื่อเว็บข่าว (สแกนผังจริงทั้ง 4 เฝ้า 4 ธ.ค. เจอที่เดียว): แก้ข้อความ ไม่แตะอย่างอื่น
DETAILS = {"b_v2w4_qc_check": [("(ryt9 ใบงาน", "(ข่าวต้นทาง ใบงาน"), ("ตัวเลข ryt9 ในบทความ", "ตัวเลขจากข่าวต้นทางในบทความ")]}


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def doc():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def running():
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    for x in call("GET", f"/api/flows/{QF}/runs?limit=50")["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] in ("stopped", "finished", "cancelled", "failed"):
            continue
        boxes = st.get("boxes") or {}
        only_ready = all(set(v) <= {"label", "READY"} for v in boxes.values())
        if x["run_id"] in ALLOW and only_ready and not (set(boxes) & V2_BOXES):
            print(f"  (ยอมรอบ {x['run_id']}: งานแค่รอคิวที่ {', '.join(v['label'] for v in boxes.values())} ไม่ใช่กล่อง v2)")
            continue
        return f"รอบ {x['run_id']} ยัง {st['state']}"
    return None


def folder_of(label: str) -> Path | None:
    for s in SETS:
        p = V2 / s / "ใหม่" / label
        if p.is_dir():
            return p
    return None


def new_def(old: dict, folder: Path) -> tuple[dict, dict[str, bytes], list[str]]:
    """def ใหม่ = def เดิม แต่ไฟล์ทุกไฟล์ที่อ้าง (ตามชื่อ) เป็นไฟล์ในโฟลเดอร์ · คืน (def, ไฟล์ที่ต้องอัป, รายการที่เปลี่ยน)"""
    d = json.loads(json.dumps(old))
    blobs, changed = {}, []

    def ref(r: dict) -> dict:
        p = folder / r["name"]
        if not p.is_file():
            sys.exit(f"{folder.name}: กล่องอ้างไฟล์ {r['name']} แต่ไม่มีในโฟลเดอร์ · หยุด")
        b = p.read_bytes()
        if sha(b) != r.get("sha256"):
            changed.append(r["name"])
            blobs[sha(b)] = b
        return {**r, "sha256": sha(b), "size": len(b)}
    if isinstance(d.get("agents_md"), str):
        md = (folder / "AGENTS.md").read_text(encoding="utf-8")
        if md != d["agents_md"]:
            changed.append("AGENTS.md")
            d["agents_md"] = md
    form = d.get("form") or {}
    for k in ("rules", "schema"):
        if isinstance(form.get(k), dict):
            form[k] = ref(form[k])
    for k in ("scripts", "extras"):
        if isinstance(d.get(k), list):
            d[k] = [ref(x) if isinstance(x, dict) and x.get("name") else x for x in d[k]]
    return d, blobs, changed


print(f"== {F} ==")
V2_BOXES = set(json.loads((H.parent / W / "เพิ่ม.json").read_text(encoding="utf-8"))["nodes"])
busy = running()
r0 = doc()
nodes = {n["id"]: n for n in r0["doc"]["nodes"]}
mine = [i for i in json.loads((H.parent / W / "เพิ่ม.json").read_text(encoding="utf-8"))["nodes"]
        if (nodes.get(i) or {}).get("kind") == "box"]
aids = {i: ((nodes[i].get("executor") or {}).get("agent") or {}).get("id") for i in mine}
lib = {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": sorted({a for a in aids.values() if a})})["agents"]}
locks = [lk for lk in r0.get("locks", []) if lk.get("key") in mine]
before = call("GET", f"/api/flows/{QF}/check")
print("รอบค้าง:", busy or "ไม่มี", "· คนเปิดกล่อง v2:", locks or "ไม่มี", "· ตรวจผัง:", before.get("counts"))

if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    plan = [(i, a, bak["defs"][a]) for i, a in aids.items() if a in bak["defs"] and lib[a]["def"] != bak["defs"][a]]
    for i, a, _ in plan:
        print("· คืน", nodes[i]["label"])
    names = {n["id"]: n["name"] for n in call("GET", f"/api/flows/{QF}/notes")["notes"]}
    unpin = []  # ถอด Note ที่ ADD_NOTES แปะ ออกจากกล่อง (ตัว Note ยังอยู่)
    for i, adds in ADD_NOTES.items():
        if i in nodes:
            drop = {x[0] for x in adds}
            left = [x for x in nodes[i].get("notes") or [] if names.get(x.get("id")) not in drop]
            if left != (nodes[i].get("notes") or []):
                unpin.append({"k": "node", "id": i, "set": {"notes": left}})
                print("· ถอด Note", ", ".join(sorted(drop)), "ออกจาก", nodes[i]["label"])
    if not GO:
        sys.exit(f"\nดูอย่างเดียว ({len(plan)} กล่อง) · ใส่ --go เพื่อคืน")
    if busy or locks:
        sys.exit("ไม่คืน: มีรอบค้างหรือมีคนเปิดกล่อง")
    for i, a, d in plan:
        print("คืน", nodes[i]["label"], call("PUT", f"/api/flows/{QF}/agents/{a}", {"def": d, "base": lib[a]["rev"]}).get("agent", {}).get("rev"))
    if unpin:
        r1 = doc()
        s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r1["epoch"], "since": r1["rev"], "selected": [], "want": [],
                                                   "ops": unpin})
        call("POST", f"/api/live/{QF}/flush", {})
        print("ถอด Note · ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    sys.exit("คืนแล้ว")

flow_notes = {n["name"]: n for n in call("GET", f"/api/flows/{QF}/notes")["notes"]}
to_create = []  # (ชื่อ, ข้อความ) ของ Note ที่ต้องสร้างก่อนแปะ
note_ops = []  # แปะ Note ที่กล่องในผัง (node.notes) · ไม่ใช่ใน def ของ Agent
plan, skip, blobs = [], [], {}
for i in mine:
    label, a = nodes[i]["label"], aids[i]
    folder = folder_of(label)
    if not folder or a not in lib:
        skip.append(f"{label} ({'ไม่มีโฟลเดอร์ในชุด' if not folder else 'ไม่มี Agent ในคลัง'})")
        continue
    d, b, changed = new_def(lib[a]["def"], folder)
    if "notes" in d:  # เฉพาะจุด: รอบแรกที่อัปเฝ้า 1 (4 ธ.ค. เที่ยง) ใส่ notes ลง def ผิดที่ · Note แปะที่กล่องในผัง ไม่ใช่ที่ Agent
        del d["notes"]
        changed.append("เอา notes ที่ใส่ผิดที่ออกจาก Agent")
    for name, mode, head in ADD_NOTES.get(i, []):
        existing = flow_notes.get(name)
        nid = existing["id"] if existing else f"(Note ใหม่ {name})"  # ที่วางไว้ แทนด้วยรหัสจริงหลังสร้าง Note ตอน --go
        if not existing and (name, head) not in to_create:
            to_create.append((name, head))
        if not any(x.get("id") == nid for x in nodes[i].get("notes") or []):
            note_ops.append({"k": "node", "id": i, "set": {"notes": [*(nodes[i].get("notes") or []), {"id": nid, "mode": mode}]}})
            print(f"· {label}: แปะ Note {name} ({mode}) ที่กล่องในผัง")
    if changed:
        plan.append((i, a, d, changed))
        blobs.update(b)
print(f"\n== แผน: {len(plan)} กล่อง · อัปไฟล์ {len(blobs)} ไฟล์ ==")
for i, a, d, ch in plan:
    print(f"· {nodes[i]['label']}: {', '.join(ch)}")
det_ops = []
for i, pairs in DETAILS.items():
    if i in nodes:
        old = nodes[i].get("detail") or ""
        new = old
        for a_, b_ in pairs:
            new = new.replace(a_, b_)
        if new != old:
            det_ops.append({"k": "node", "id": i, "set": {"detail": new}})
            print(f"· คำอธิบายกล่อง {nodes[i]['label']}: เลิกเอ่ยชื่อเว็บข่าว")
print("ไม่แตะ (ไฟล์ตรงแล้ว หรือไม่ใช่กล่องจากชุด):", len(mine) - len(plan), *(["· " + s for s in skip]))
if not GO:
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำจริง)" + (" · ตอนนี้ --go จะหยุด: มีรอบค้างหรือมีคนเปิดกล่อง" if busy or locks else ""))
if busy or locks:
    sys.exit("ไม่ทำ: มีรอบค้างหรือมีคนเปิดกล่อง")
# สำรองไม่ทับของเดิม: Agent ที่เคยสำรองแล้วเก็บ def ฉบับแรกไว้ · --คืน จึงกลับไปก่อนการอัปครั้งแรกเสมอ
old_bak = json.loads(BAK.read_text(encoding="utf-8")) if BAK.exists() else {}
BAK.write_text(json.dumps({"defs": {**{a: lib[a]["def"] for _, a, _, _ in plan}, **old_bak.get("defs", {})},
                           "revs": {**{a: lib[a]["rev"] for _, a, _, _ in plan}, **old_bak.get("revs", {})},
                           "details": {**{o["id"]: nodes[o["id"]].get("detail") for o in det_ops}, **old_bak.get("details", {})},
                           "check": old_bak.get("check", before)}, ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว:", BAK.name, "(เก็บฉบับแรกของ Agent ที่เคยสำรอง)" if old_bak else "")
for s_, b in blobs.items():
    call("PUT", f"/api/blobs/{s_}", raw=b, ctype="application/octet-stream")
print("อัปไฟล์แล้ว", len(blobs))
for name, head in to_create:
    nt = call("POST", f"/api/flows/{QF}/notes", {"name": name, "text": head})
    nt = nt.get("note", nt)
    print("สร้าง Note", nt["id"], nt.get("name"))
    for o in note_ops:
        o["set"]["notes"] = [{**x, "id": nt["id"]} if x.get("id") == f"(Note ใหม่ {name})" else x for x in o["set"]["notes"]]
revs = {}
for i, a, d, _ in plan:
    got = call("PUT", f"/api/flows/{QF}/agents/{a}", {"def": d, "base": lib[a]["rev"]})
    revs[i] = (got.get("agent", got))["rev"]
    print("Agent", nodes[i]["label"], revs[i][:10])
if det_ops or note_ops:
    r1 = doc()
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r1["epoch"], "since": r1["rev"], "selected": [], "want": [],
                                               "ops": det_ops + note_ops})
    print("คำอธิบาย/Note ของกล่อง · ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
for _ in range(20):  # ห้องผังรับ Agent ใหม่จากคลังให้กล่องเองแต่ไม่ทันที (เจอ 4 ธ.ค. เฝ้า 3: 11 กล่องตามมาภายในไม่กี่วินาที)
    call("POST", f"/api/live/{QF}/flush", {})
    g = {n["id"]: n for n in doc()["doc"]["nodes"]}
    miss = [g[i]["label"] for i, rv in revs.items() if ((g[i].get("executor") or {}).get("agent") or {}).get("rev") != rv]
    if not miss:
        break
    time.sleep(1.5)
print("กล่องที่ยังไม่ได้ Agent รุ่นใหม่:", miss or "ไม่มี")
after = call("GET", f"/api/flows/{QF}/check")
key = lambda x: (x.get("level"), x.get("code"), x.get("message"))  # noqa: E731
fresh = [x for x in after.get("issues", []) if key(x) not in {key(y) for y in before.get("issues", [])}]
print("ตรวจผัง", after.get("counts"), "· ข้อใหม่:", fresh or "ไม่มี")
if miss or any(x.get("level") == "error" for x in fresh):
    sys.exit(f"หยุด: ไม่ครบหรือมี error ใหม่ · คืนได้ด้วย: python อัปเดตกล่อง.py {W} --คืน --go")
print("เสร็จ")
