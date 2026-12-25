"""เฝ้า 1 · อัปเดตกรุ๊ป "4 · คัดข่าว v2": ข่าวจากเว็บไหนก็ได้ + เช็กข่าวซ้ำ 2 ชั้น (4 ธ.ค. 2569 บ่าย)

คุณTop: "ในอนาคตมันจะไม่ได้มีแค่ข่าวที่มาจาก ryt9" · "ถ้ามันมาจากหลายๆเว็บ มันจะต้องมีตัวที่คอยตรวจหรือคัดด้วยนะว่าข่าวมันซ้ำ"
· "ทำทั้ง 2 ชั้น"

ไม่ใส่ --go = เช็กแล้วพิมพ์แผนอย่างเดียว · --go = ทำจริง:
  สำรอง (สำรอง_เฝ้า1.json: ผังตอนนี้ + Agent 4.1 + สวิตช์) → สร้างถังจำ + Note → อัปไฟล์กติกา/แบบฟอร์ม → อัป Agent 4.1
  → แก้ผังในห้อง (เกตถังจำก่อน 4.1 · ช่องออก "ซ้ำ" · ถัง 4.5 ข่าวซ้ำ · 4.1 ทำทีละงาน + ติด Note ใหม่ · ขยับตำแหน่งในกรุ๊ป)
  → flush → ตรวจผัง → ปิดช่องออกถัง 4.5
หยุดเองถ้า: มีรอบรันค้าง · มีคนเปิดของในกรุ๊ป v2 · ของในกรุ๊ป v2 ไม่ตรงกับที่ติดตั้งไว้ · รหัส/ชื่อใหม่มีอยู่แล้ว · มี error ใหม่
ไม่แตะของทีมเลย (ไม่มีรหัสของทีมใน ops) · สติกเกอร์ "แก้อยู่!" ที่แปะบนกรุ๊ปไม่แตะ
"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
ROOT = H.parents[3]
SRC = ROOT / "work" / "v2" / "A_คัดข่าว" / "ใหม่" / "4.1 บก.คัดข่าว"
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-v2-update-w1"
GO = "--go" in sys.argv

G4 = "g_v2w1_cut"
VALVE, BOX, CAB, CUT, PARK, SEND = "t_v2w1_valve", "b_v2w1_41", "t_v2w1_cab", "t_v2w1_cut", "t_v2w1_park", "t_v2_send_w1"
MEM, DUP = "t_v2w1_mem", "t_v2w1_dup"                      # ใหม่
P_IN, P_DUP = "p_v2w1_41_in", "p_v2w1_41_dup"               # P_DUP ใหม่
E_VALVE = "e_v2w1_valve"                                    # แก้ปลาย: วาล์ว → ถังจำ (เดิม วาล์ว → 4.1)
E_NEW = ["e_v2w1_mem_new", "e_v2w1_mem_dup", "e_v2w1_dup"]  # ใหม่
TREND_NOTE = "nt_d43335ecc3254f3a"
AGENT_ID = "ag_fc82e8ae707d94f3"
WAS_RULES = "ed88115abddab5c011a3fbbb175f9c5e1dae2b4de6421420b68e2be39b66040f"  # กติกา 4.1 ที่ติดตั้งเมื่อเช้า
BUCKET = "สาย v2 · ข่าวเข้าคัด"
SENT_NOTE = "ข่าวที่ส่งต่อแล้ว v2"
SENT_HEAD = ("# ข่าวที่ส่งต่อแล้ว v2\n\nกล่อง 4.1 บก.คัดข่าว เขียนเอง ใช้เช็กข่าวซ้ำ: หนึ่งบรรทัดต่อข่าวที่ผ่าน "
             "(เวลา [รหัสข่าว] หัวข่าว :: เรื่องโดยย่อ) · ข่าวเก่ากว่า 48 ชั่วโมงถูกลบออกเอง · ห้ามแก้มือ\n\n")
MEM_CFG = {"type": "memory", "bucket": BUCKET,
           "keys": [{"from": "value", "field": "url", "match": "exact"},
                    {"from": "value", "field": "title", "match": "similar", "percent": 85}],
           "within_days": 2, "record": True, "near": 3}
# ตำแหน่งในกรุ๊ป (คอลัมน์ห่าง 170 แบบ จัดระเบียบ.py · ขอบซ้ายขวา 290)
POS = {VALVE: (290, 322), MEM: (625, 310), BOX: (960, 291), CAB: (1361, 150), CUT: (1361, 322), DUP: (1361, 494),
       PARK: (1361, 666), SEND: (1696, 337)}
GROUP_WH = {"w": 1696 + 165 + 290, "h": 666 + 112 + 80}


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
        if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
            return f"รอบ {x['run_id']} ยัง {st['state']}"
    return None


def box_files():
    md = (SRC / "AGENTS.md").read_text(encoding="utf-8")
    return md, {n: (SRC / n).read_bytes() for n in ("คัดข่าว.schema.json", "คัดข่าว.rules.py")}


def agent_def(md, blobs):
    ref = {n: {"name": n, "sha256": sha(b), "size": len(b)} for n, b in blobs.items()}
    return {"type": "agent", "provider": "codex", "agents_md": md, "extras": [], "answer": "form", "internet": False,
            "form": {"schema": ref["คัดข่าว.schema.json"], "rules": ref["คัดข่าว.rules.py"]}}


def gate(i, label, x, y, g, detail, outs):
    return {"id": i, "kind": "gate", "parent": G4, "label": label, "detail": detail, "x": x, "y": y,
            "inputs": [{"id": "in", "name": "เข้า"}], "outputs": outs, "gate": g}


def plan_ops(d, note_id, executor):
    N = {n["id"]: n for n in d["nodes"]}
    box = N[BOX]
    outs = [p for p in box["outputs"] if p["id"] != P_DUP]
    outs.insert(2, {"id": P_DUP, "name": "ซ้ำ"})
    ops = [{"k": "node", "id": BOX, "set": {
        "outputs": outs, "concurrency": 1, "notes": [{"id": TREND_NOTE, "mode": "code"}, {"id": note_id, "mode": "code_rw"}],
        "detail": "AI อ่านข่าว (เว็บไหนก็ได้) ให้คะแนนคุณค่าข่าว 8 ข้อ และดูว่าเป็นเรื่องเดียวกับข่าวที่ส่งต่อแล้วใน 48 ชั่วโมงไหม · "
                  "กติการวมคะแนนแล้วตัดสิน ผ่าน/ตกรอบ · เรื่องเดียวกันที่ไม่มีอะไรใหม่ → ซ้ำ · ทำทีละงาน (ข่าวถัดไปจึงเห็นข่าวก่อนหน้า) · "
                  "AI คิดอย่างเดียว ไม่ออกเน็ต",
        "x": POS[BOX][0], "y": POS[BOX][1], **({"executor": executor} if executor else {})}}]
    for i in (VALVE, CAB, CUT, PARK, SEND):
        ops.append({"k": "node", "id": i, "set": {"x": POS[i][0], "y": POS[i][1]}})
    ops.append({"k": "node", "id": G4, "set": dict(GROUP_WH)})
    ops.append({"k": "node", "id": MEM, "new": True, "set": {k: v for k, v in gate(
        MEM, "4.0 🛢 เช็กซ้ำก่อนคัด", *POS[MEM], MEM_CFG,
        "ชั้นที่ 1 (ไม่ใช้ AI): ลิงก์เดียวกัน หรือหัวข่าวคล้ายกัน 85% ขึ้นไป กับข่าวที่เข้ามาใน 2 วัน → ไปถัง 4.5 ข่าวซ้ำ ไม่เสีย AI · "
        "ถังจำ \"" + BUCKET + "\"",
        [{"id": "new", "name": "ใหม่"}, {"id": "dup", "name": "ซ้ำ"}]).items() if k != "id"}})
    ops.append({"k": "node", "id": DUP, "new": True, "set": {k: v for k, v in gate(
        DUP, "4.5 ข่าวซ้ำ", *POS[DUP], {"type": "store", "color": "#3d3b36", "open": False},
        "📥 ข่าวซ้ำจาก 2 ชั้น: 4.0 (ลิงก์เดียวกัน/หัวข่าวคล้ายกัน) และ 4.1 (เรื่องเดียวกับข่าวที่ส่งต่อแล้ว ไม่มีอะไรใหม่ · ดูใบคะแนน) · "
        "เก็บไว้ดูว่าจับซ้ำถูกไหม ไม่ไปไหนต่อ",
        [{"id": "out", "name": "ออก"}]).items() if k != "id"}})
    ops.append({"k": "edge", "id": E_VALVE, "v": {"from": {"node": VALVE, "port": "out"}, "to": {"node": MEM, "port": "in"}}})
    ops.append({"k": "edge", "id": "e_v2w1_mem_new", "v": {"from": {"node": MEM, "port": "new"}, "to": {"node": BOX, "port": P_IN}}})
    ops.append({"k": "edge", "id": "e_v2w1_mem_dup", "v": {"from": {"node": MEM, "port": "dup"}, "to": {"node": DUP, "port": "in"}}})
    ops.append({"k": "edge", "id": "e_v2w1_dup", "v": {"from": {"node": BOX, "port": P_DUP}, "to": {"node": DUP, "port": "in"}}})
    return ops


print("== เช็ก ==")
busy = running()
r0 = doc()
d = r0["doc"]
N, E = {n["id"]: n for n in d["nodes"]}, {e["id"]: e for e in d["edges"]}
lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [AGENT_ID]})
agent = next((a for a in lib.get("agents", []) if a.get("id") == AGENT_ID), None)
notes = call("GET", f"/api/flows/{QF}/notes")["notes"]
buckets = call("GET", "/api/memory")["buckets"]
valves = call("GET", f"/api/valves?flow={QF}")
mine = {G4, VALVE, BOX, CAB, CUT, PARK, SEND, MEM, DUP}
locks = [lk for lk in r0.get("locks", []) if lk.get("key") in mine]
md, blobs = box_files()
newdef = agent_def(md, blobs)
checks = {
    "ไม่มีรอบรันค้างในเฝ้า 1": busy is None,
    "ไม่มีคนเปิดของในกรุ๊ป v2": not locks,
    "4.1 ยังใช้กติกาที่ติดตั้งเมื่อเช้า": ((N.get(BOX) or {}).get("executor") or {}).get("form", {}).get("rules", {}).get("sha256") == WAS_RULES,
    "ท่อ วาล์ว → 4.1 ยังเหมือนเดิม": (E.get(E_VALVE) or {}).get("to") == {"node": BOX, "port": P_IN},
    "รหัสใหม่ยังไม่มีในผัง": not ({MEM, DUP, *E_NEW} & (set(N) | set(E))),
    "Agent 4.1 อยู่ในคลัง": agent is not None,
    f"ยังไม่มี Note \"{SENT_NOTE}\"": all(n["name"] != SENT_NOTE for n in notes),
    f"ยังไม่มีถังจำ \"{BUCKET}\"": all((b.get("name") or b.get("_id")) != BUCKET for b in buckets),
}
for k, v in checks.items():
    print(("  ✓ " if v else "  ✗ ") + k)
if busy:
    print("   ", busy)
before = call("GET", f"/api/flows/{QF}/check")
print("  ตรวจผังตอนนี้:", before.get("counts"))
print("  สวิตช์ตอนนี้:", {k: v for k, v in valves.items() if "v2" in k})

print("\n== แผน ==")
for line in [
    f"สร้างถังจำ \"{BUCKET}\" · สร้าง Note \"{SENT_NOTE}\" (ว่าง มีหัวอธิบาย)",
    "อัปไฟล์ " + ", ".join(f"{n} ({sha(b)[:10]}…)" for n, b in blobs.items()),
    f"อัป Agent \"4.1 บก.คัดข่าว v2\" (คู่มือ {len(md):,} ตัวอักษร: เพิ่มเรื่องข่าวซ้ำ + ข่าวจากเว็บไหนก็ได้)",
    "เพิ่มเกต 4.0 🛢 เช็กซ้ำก่อนคัด ระหว่างวาล์วกับ 4.1 (ลิงก์ตรงกัน / หัวข่าวคล้าย 85% ใน 2 วัน)",
    "4.1: เพิ่มช่องออก \"ซ้ำ\" · ติด Note ข่าวที่ส่งต่อแล้ว v2 แบบโปรแกรมอ่าน+เขียน · ทำพร้อมกันไม่เกิน 1 งาน",
    "เพิ่มถัง 4.5 ข่าวซ้ำ (ช่องออกปิด ไม่ไปไหนต่อ) รับจากทั้ง 4.0 และ 4.1",
    f"ขยับตำแหน่งในกรุ๊ป + ขยายกรุ๊ปเป็น {GROUP_WH['w']}×{GROUP_WH['h']} · สวิตช์ ⊘ และตู้ 4.2 คงตามที่เปิดปิดอยู่",
]:
    print("· " + line)
if not GO:
    bad = [k for k, v in checks.items() if not v]
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำจริง)" + (f" · ตอนนี้ --go จะหยุดเพราะ: {' · '.join(bad)}" if bad else ""))
if not all(checks.values()):
    sys.exit("ไม่ทำ: เช็กไม่ผ่านข้างบน")

(H / "สำรอง_เฝ้า1.json").write_text(json.dumps({"epoch": r0["epoch"], "rev": r0["rev"],
                                                 "doc": {"nodes": d["nodes"], "edges": d["edges"]},
                                                 "agent": agent, "valves": valves, "check": before},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว: สำรอง_เฝ้า1.json")
print("ถังจำ", call("POST", "/api/memory", {"name": BUCKET}))
nt = call("POST", f"/api/flows/{QF}/notes", {"name": SENT_NOTE, "text": SENT_HEAD})
nt = nt.get("note", nt)
print("Note", nt.get("id"), nt.get("name"))
for n, b in blobs.items():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
    print("อัปไฟล์", n)
a = call("PUT", f"/api/flows/{QF}/agents/{AGENT_ID}", {"def": newdef, "base": agent["rev"]})
a = a.get("agent", a)
ref = {"id": a["id"], "name": a["name"], "rev": a["rev"]}
print("Agent", ref)
(H / "ทำแล้ว_เฝ้า1.json").write_text(json.dumps({"note": nt.get("id"), "bucket": BUCKET, "agent": ref, "agent_before": agent["rev"]},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
r1 = doc()
ops = plan_ops(r1["doc"], nt["id"], {**a["def"], "agent": ref})
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r1["epoch"], "since": r1["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
g = doc()["doc"]
GN, GE = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
miss = []
for op in ops:
    if op["k"] == "node":
        cur = GN.get(op["id"]) or {}
        miss += [f"{op['id']}.{k}" for k, v in op["set"].items() if cur.get(k) != v]
    else:
        cur = GE.get(op["id"]) or {}
        miss += [op["id"]] if (cur.get("from"), cur.get("to")) != (op["v"]["from"], op["v"]["to"]) else []
print("ไม่ตรงที่ตั้งใจ:", miss or "ไม่มี")
after = call("GET", f"/api/flows/{QF}/check")
key = lambda i: (i.get("level"), i.get("code"), i.get("message"))  # noqa: E731
was = {key(i) for i in before.get("issues", [])}
fresh = [i for i in after.get("issues", []) if key(i) not in was]
print("ตรวจผัง", after.get("counts"), "· ข้อใหม่:", fresh or "ไม่มี")
print("ปิดช่องออกถัง 4.5", call("POST", "/api/valves", {"flow": F, "gate": DUP, "open": False}))
if miss or s.get("fix") or any(i.get("level") == "error" for i in fresh):
    sys.exit("หยุด: ไม่ครบหรือมี error ใหม่ · ดูแล้วรัน ย้อนกลับ_เฝ้า1.py --go")
print("เสร็จ")
