"""เฝ้า 2 · เพิ่มกล่อง "2.4 QC ภาษา" ระหว่าง 2.2 บก.ตั้งประเด็น กับเกตส่งไป เฝ้า 3 (5 ธ.ค. 2569)

คุณTop: "กลับไปแก้ 2.2 เพิ่มกล่อง QC ตรวจภาษา ถ้ามีอะไรแบบนี้อีกต้องส่งย้อนไปแก้ ก่อนจะปล่อยมา เฝ้า3" · "ทำตามแผนทั้งสองเรื่อง"
(ใบงาน 8b943917b3 มีคำฮีบรู "מספר" หลุดมาในหัวข้อ ข้อจำกัดและสถานะ)

ก่อน:  2.2 ─ใบงาน→ [ออกกรุ๊ป] → ส่งไป เฝ้า 3
หลัง:  2.2 ─ใบงาน→ 2.4 QC ภาษา ─ผ่าน→ [ออกกรุ๊ป] → ส่งไป เฝ้า 3
                              ─ส่งกลับแก้→ 2.2 (ท่อวนกลับ เพดาน 3 รอบ · สคริปต์เองส่งกลับไม่เกิน 2 ครั้ง)
                              ─พักงาน→ 2.3 พักงาน (งานพังของ 2.4 ก็ไปทางนี้)
กติกาและคู่มือของ 2.2 รุ่นที่รับงานส่งกลับได้ อัปด้วย ../ชื่อกลาง_ข่าวซ้ำ/อัปเดตกล่อง.py เฝ้า2 --go (ทำก่อนสคริปต์นี้ · สคริปต์นี้เช็กให้)
ไม่แตะของทีม · ไม่แตะ 2.1 · ไม่ลบอะไรนอกจากท่อ e_v2w2_5 (2.2 ใบงาน → ออกกรุ๊ป) ที่ถูกแทนด้วยทางผ่าน 2.4

ใช้: python ติดตั้ง.py (ดูอย่างเดียว) · --go · ย้อนกลับ: python ติดตั้ง.py --คืน [--go] (เอา 2.4 กับท่อใหม่ออก ต่อท่อเดิมคืน
     คำอธิบาย 2.2 คืน · กติกา 2.2 คืนด้วย อัปเดตกล่อง.py เฝ้า2 --คืน --go) · ชิ้นที่อยู่ใน 2.4 ตอนคืนต้องย้ายเองก่อน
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
ROOT = V2.parents[1]
API, F = "http://127.0.0.1:8790", "เฝ้า 2 ตั้งประเด็น"
QF = urllib.parse.quote(F)
CID = "claude-v2-w2-qc"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BAK = H / "สำรอง_ก่อนติดตั้ง.json"
QCPY = V2 / "B_ตั้งประเด็น" / "ใหม่" / "2.4 QC ภาษา" / "QCภาษา.py"
RULES22 = V2 / "B_ตั้งประเด็น" / "ใหม่" / "2.2 บก.ตั้งประเด็น" / "บก.ตั้งประเด็น.rules.py"
GROUP, B22, PARK, SEND = "g_v2w2_g", "b_v2w2_22", "t_v2w2_park", "t_v2_send_w2"
B24 = "b_v2w2_24"
OLD_EDGE = {"id": "e_v2w2_5", "from": {"node": B22, "port": "p_v2w2_22ok"}, "to": {"node": GROUP, "port": "p_v2w2_gout"}}
script = QCPY.read_bytes()
SHA = hashlib.sha256(script).hexdigest()
BOX = {"id": B24, "kind": "box", "parent": GROUP, "label": "2.4 QC ภาษา", "x": 1016, "y": 99,
       "detail": "สคริปต์ ไม่ใช้ AI: ตรวจใบงานของ 2.2 ว่ามีตัวอักษรภาษาอื่นที่ไม่ใช่ไทยหรืออังกฤษไหม (ฮีบรู จีน รัสเซีย … ไม่นับในลิงก์ "
                 "และคำที่มีในข่าวต้นทาง) · ไม่เจอ → ผ่าน ไปเฝ้า 3 ไฟล์ตรงทุกไบต์ · เจอ → ส่งกลับ 2.2 พร้อมบอกคำและหัวข้อ "
                 "(ไม่เกิน 2 ครั้ง) · ครั้งที่ 3 ยังเจอ → 2.3 พักงาน",
       "inputs": [{"id": "p_v2w2_24in", "name": "ใบงาน", "required": True}],
       "outputs": [{"id": "p_v2w2_24ok", "name": "ผ่าน"}, {"id": "p_v2w2_24back", "name": "ส่งกลับแก้"},
                   {"id": "p_v2w2_24park", "name": "พักงาน"}],
       "on_fail": "p_v2w2_24park", "trigger": "each", "concurrency": None, "requires": [],
       "executor": {"type": "python", "scripts": [{"name": QCPY.name, "sha256": SHA, "size": len(script)}],
                    "main": QCPY.name, "packages": []}}
EDGES = [
    {"id": "e_v2w2_qc1", "from": {"node": B22, "port": "p_v2w2_22ok"}, "to": {"node": B24, "port": "p_v2w2_24in"}},
    {"id": "e_v2w2_qc2", "from": {"node": B24, "port": "p_v2w2_24ok"}, "to": {"node": GROUP, "port": "p_v2w2_gout"}},
    {"id": "e_v2w2_qc3", "from": {"node": B24, "port": "p_v2w2_24back"}, "to": {"node": B22, "port": "p_v2w2_22in"},
     "maxHops": 3},  # วงวน 2.2 → 2.4 → 2.2: สคริปต์ส่งกลับไม่เกิน 2 ครั้ง เพดานนี้กันอีกชั้น
    {"id": "e_v2w2_qc4", "from": {"node": B24, "port": "p_v2w2_24park"}, "to": {"node": PARK, "port": "in"}},
]
DETAIL22_ADD = " · งานที่ 2.4 QC ภาษาส่งกลับ (มีตัวอักษรภาษาอื่นหลุด) เข้าทางเดียวกัน กติกาบอก AI ว่าคำไหน หัวข้อไหน"


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def room():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def running() -> str | None:
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    for x in call("GET", f"/api/flows/{QF}/runs?limit=50")["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
            return f"รอบ {x['run_id']} ยัง {st['state']}"
    return None


def issues() -> tuple[set, dict]:
    c = call("GET", f"/api/flows/{QF}/check")
    return {(i.get("level"), i.get("code"), (i.get("message") or "")[:200]) for i in c.get("issues", [])
            if i.get("level") in ("error", "warning")}, c.get("counts")


def local_compile(nodes: list, edges: list) -> list:
    sys.path.insert(0, str(ROOT / "server"))
    from anvil.compile import compile_flow
    r = compile_flow({"schema": "anvil-flow/1", "name": F, "nodes": nodes, "edges": edges})
    return sorted({(i["level"], i["code"], i.get("node") or "", i["message"][:200]) for i in r["issues"] if i["level"] != "info"})


def send(r0, ops):
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [],
                                               "ops": ops})
    print("  ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("  flush", call("POST", f"/api/live/{QF}/flush", {}))
    return s.get("fix") or []


busy = running()
r0 = room()
d = r0["doc"]
N = {n["id"]: n for n in d["nodes"]}
E = {e["id"]: e for e in d["edges"]}
locks = [f"{lk.get('name')} → {lk.get('key')}" for lk in r0.get("locks") or [] if lk.get("key") in (B22, B24, GROUP, PARK)]
print("รอบค้าง:", busy or "ไม่มี", "· คนเปิดกล่องที่จะแตะ:", locks or "ไม่มี", "· ห้อง rev", r0["rev"])

if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    print("คืน: เอา 2.4 และท่อ", [e["id"] for e in EDGES], "ออก · ต่อท่อ", OLD_EDGE["id"], "คืน · คำอธิบาย 2.2 คืน")
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อคืนจริง)")
    if busy or locks:
        sys.exit("ไม่คืน: มีรอบค้างหรือมีคนเปิดกล่อง")
    ops = [{"k": "edge", "id": e["id"], "v": None} for e in EDGES]
    ops += [{"k": "edge", "id": OLD_EDGE["id"], "v": {"from": OLD_EDGE["from"], "to": OLD_EDGE["to"]}},
            {"k": "node", "id": B24, "del": True}, {"k": "node", "id": B22, "set": {"detail": bak["detail22"]}}]
    send(r0, ops)
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
    sys.exit("คืนแล้ว · กติกา 2.2: python ../ชื่อกลาง_ข่าวซ้ำ/อัปเดตกล่อง.py เฝ้า2 --คืน --go")

print("\n== เช็ก ==")
stop = []
if B24 in N or any(e["id"] in E for e in EDGES):
    stop.append("ติดตั้งไปแล้ว (มี 2.4 หรือท่อใหม่อยู่แล้ว)")
if E.get(OLD_EDGE["id"], {}).get("from") != OLD_EDGE["from"] or E.get(OLD_EDGE["id"], {}).get("to") != OLD_EDGE["to"]:
    stop.append(f"ท่อ {OLD_EDGE['id']} ไม่ใช่ 2.2 ใบงาน → ออกกรุ๊ป แบบที่วางแผนไว้: {E.get(OLD_EDGE['id'])}")
for nid in (GROUP, B22, PARK, SEND):
    if nid not in N:
        stop.append(f"ไม่มี {nid} ในผัง")
g = N.get(GROUP) or {}
if g and not (BOX["x"] + 231 <= int(g.get("w") or 0) and BOX["y"] + 124 <= int(g.get("h") or 0)):
    stop.append(f"กรุ๊ปเล็กกว่าที่วาง 2.4 (w {g.get('w')} h {g.get('h')})")
kids = [n for n in d["nodes"] if n.get("parent") == GROUP and n["id"] != B24]
hit = [n.get("label") for n in kids if BOX["x"] < int(n["x"]) + (165 if n.get("kind") == "gate" else 231) and int(n["x"]) < BOX["x"] + 231
       and BOX["y"] < int(n["y"]) + (82 if n.get("kind") == "gate" else 124) and int(n["y"]) < BOX["y"] + 124]
if hit:
    stop.append(f"ที่วาง 2.4 ทับ {hit}")
# กติกา 2.2 ในผังต้องเป็นรุ่นที่รับงานส่งกลับได้แล้ว (อัปเดตกล่อง.py เฝ้า2 --go ก่อน)
want_rules = hashlib.sha256(RULES22.read_bytes()).hexdigest()
have_rules = ((N.get(B22) or {}).get("executor") or {}).get("form", {}).get("rules", {}).get("sha256")
print("กติกา 2.2 ในผัง:", (have_rules or "-")[:12], "· ไฟล์ใหม่:", want_rules[:12], "· ตรง" if have_rules == want_rules else "· ยังไม่ตรง")
if have_rules != want_rules:
    stop.append("กติกา 2.2 ในผังยังเป็นรุ่นเก่า: รัน ../ชื่อกลาง_ข่าวซ้ำ/อัปเดตกล่อง.py เฝ้า2 --go ก่อน "
                "(รุ่นเก่าจะหยุดงานที่ 2.4 ส่งกลับ เพราะไม่รู้จักไฟล์บันทึก)")
nodes2 = [n for n in d["nodes"]] + [BOX]
edges2 = [e for e in d["edges"] if e["id"] != OLD_EDGE["id"]] + EDGES
before_c, after_c = local_compile(d["nodes"], d["edges"]), local_compile(nodes2, edges2)
new_c = [i for i in after_c if i not in before_c]
print("ลองประกอบผัง: ข้อใหม่", new_c or "ไม่มี")
if any(i[0] == "error" for i in new_c):
    stop.append("ผังหลังติดตั้งมี error ใหม่")
base_i, base_counts = issues()
print("ตรวจผังของ Server ตอนนี้:", base_counts)
print("\n== แผน ==")
for p in [f"สำรองผัง → {BAK.name}",
          f"อัปสคริปต์ {QCPY.name} ({len(script):,} ไบต์ · {SHA[:12]})",
          f"วางกล่อง {BOX['label']} ในกรุ๊ป 2 · ตั้งประเด็น v3 (x {BOX['x']} y {BOX['y']})",
          f"ถอดท่อ {OLD_EDGE['id']} (2.2 ใบงาน → ออกกรุ๊ป) · ต่อท่อใหม่ 4 เส้น: 2.2→2.4 · 2.4 ผ่าน→ออกกรุ๊ป · "
          "2.4 ส่งกลับแก้→2.2 (เพดาน 3) · 2.4 พักงาน→2.3",
          "คำอธิบาย 2.2 เติมเรื่องงานที่ส่งกลับ",
          "อ่านผังกลับมาเทียบ · ตรวจผังต้องไม่มี error ใหม่"]:
    print("  ·", p)
if stop:
    sys.exit("\nไม่ติดตั้ง: " + " · ".join(stop))
if busy or locks:
    print("\nตอนนี้ --go จะหยุด: มีรอบค้างหรือมีคนเปิดกล่อง")
if not GO:
    sys.exit("\nดูอย่างเดียว ไม่ได้แก้อะไร (ใส่ --go เพื่อติดตั้ง)")
if busy or locks:
    sys.exit("ไม่ติดตั้ง: มีรอบค้างหรือมีคนเปิดกล่อง")

print("\n== ติดตั้ง ==")
# คนที่เปิดผังเฝ้า 2 อยู่ออกก่อน 3 นาที (สคริปต์ที่เปลี่ยนผังส่งคนที่เปิดอยู่ออก · คุณTop 26 พ.ย. 2569) แล้วอ่านห้องใหม่
for p in [p for p in room().get("people") or [] if p.get("cid") != CID]:
    print("  ส่งออก 3 นาที:", p.get("name"), call("POST", f"/api/live/{QF}/kick", {"cid": p["cid"], "minutes": 3}).get("names"))
r0 = room()
d = r0["doc"]
N = {n["id"]: n for n in d["nodes"]}
E = {e["id"]: e for e in d["edges"]}
if B24 in N or OLD_EDGE["id"] not in E:
    sys.exit("ไม่ติดตั้ง: ผังเปลี่ยนระหว่างเช็ก (มี 2.4 แล้ว หรือท่อเดิมหายไป)")
BAK.write_text(json.dumps({"epoch": r0["epoch"], "rev": r0["rev"], "doc": d, "detail22": N[B22].get("detail") or ""},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print("  สำรองแล้ว", BAK.name)
print("  อัปสคริปต์", call("PUT", f"/api/blobs/{SHA}", raw=script, ctype="application/octet-stream"))
ops = [{"k": "node", "id": B24, "set": {k: v for k, v in BOX.items() if k != "id"}, "new": True},
       {"k": "edge", "id": OLD_EDGE["id"], "v": None}]
ops += [{"k": "edge", "id": e["id"], "v": {k: v for k, v in e.items() if k != "id"}} for e in EDGES]
ops.append({"k": "node", "id": B22, "set": {"detail": (N[B22].get("detail") or "") + DETAIL22_ADD}})
fix = send(r0, ops)
time.sleep(1)
g2 = room()["doc"]
GN = {n["id"]: n for n in g2["nodes"]}
GE = {e["id"]: e for e in g2["edges"]}
miss = [] if GN.get(B24) == BOX else [f"กล่อง 2.4 ต่างจากที่ส่ง: {json.dumps(GN.get(B24), ensure_ascii=False)[:300]}"]
miss += [e["id"] for e in EDGES if {k: v for k, v in (GE.get(e["id"]) or {}).items()} != e]
miss += [OLD_EDGE["id"] + " ยังอยู่"] if OLD_EDGE["id"] in GE else []
gone = [k for k in N if k not in GN] + [k for k in E if k not in GE and k != OLD_EDGE["id"]]
print("  ไม่ตรง:", miss or "ไม่มี", "· ของเดิมที่หายไป:", gone or "ไม่มี")
now_i, now_counts = issues()
fresh = sorted(now_i - base_i)
print("  ตรวจผัง", base_counts, "→", now_counts, "· ข้อใหม่:", fresh or "ไม่มี")
if fix or miss or gone or any(i[0] == "error" for i in fresh):
    sys.exit("หยุด: ผลไม่ตรงที่คาด · ดูข้างบน · คืนได้ด้วย python ติดตั้ง.py --คืน --go")
print("\nติดตั้งเสร็จ · รอบที่จะส่งใบงานไปเฝ้า 3 ต้องรันถึง 2.4 (เช่น ทั้งกรุ๊ป หรือ 2.2 ถึง 2.4)")
