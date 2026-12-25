"""เฝ้า 1 · 4.0 🛢 เช็กซ้ำก่อนคัด เช็กแค่ลิงก์ซ้ำ + ส่งข่าวที่ถูกตัดผิดกลับไปรอหน้า 4.1 (4 ธ.ค. 2569)

ที่มา: รอบ 14:28 (1.4 ทำ 197 ข่าว) 4.0 ตัด 18 ข่าวว่าซ้ำ ทุกข่าวเพราะ "title คล้ายกัน ≥85%" ไม่มีข่าวไหนลิงก์ซ้ำ
17 ข่าวเป็นรายงานประจำวันคนละวัน/คนละรอบ (ปฏิทินหุ้น 3 ธ.ค. กับ 4 ธ.ค. · กลยุทธ์รอบเช้า/บ่าย · World Today ทุกวัน)
ซึ่งคุณTop ตัดสินไว้แล้ว 1 ธ.ค. ว่า "แบบนี้มันไม่ถือว่าซ้ำดิ มันรายงานประจำวันอะ" (1.1 จึงเลิกใช้คล้าย 85%) · ข่าวเดียวที่ซ้ำจริง
คือ BIG LOT เช้านี้/วันนี้ TTB 12,079.20 ลบ. (12861206) → คุณTop "แก้เลย"

ทำ:
  1. 4.0 เทียบแค่ช่อง url ตรงกัน (ตัด title คล้าย 85%) · หัวข่าวคล้ายกันแต่อาจคนละเรื่อง ให้ 4.1 (AI อ่านเนื้อ เทียบเหตุการณ์) ตัดสิน
  2. ต่อท่อ 4.5 ข่าวซ้ำ (ช่องออก) → 4.1 · 4.5 ยังปิดช่องออกเหมือนเดิม ไม่มีอะไรไหลเอง · ใช้ "ย้ายไปกล่อง" ทีละชิ้นได้
     เมื่อเห็นว่าตัดผิด (ไม่เริ่มรอบรัน ไม่ใช้ AI · ชิ้นไปรอหน้า 4.1 ให้กด ▶)
  3. ย้าย 17 ข่าวที่ตัดผิดจาก 4.5 ไปรอหน้า 4.1 (เปิดช่องออก 4.5 ชั่วคราวระหว่างย้าย แล้วปิดคืน) · 12861206 อยู่ใน 4.5 ต่อ

ใช้: python แก้.py (ดูอย่างเดียว) · --go · --ย้าย (ทำแค่ข้อ 3) · --คืน (คืน 4.0 กับคำอธิบาย ถอดท่อ · ชิ้นที่ย้ายไปแล้วยังรอหน้า 4.1)
"""
import copy
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
ROOT = H.parents[3]
sys.path.insert(0, str(ROOT / "server"))
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
FDB = "anvil_f_06852e59"  # ฐานข้อมูลของเฝ้า 1 (อ่านอย่างเดียว: หาชิ้นใน 4.5 และฉบับผังล่าสุด)
CID = "claude-fix-w1-40"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BAK = H / "สำรอง_ก่อนแก้.json"

MEM, DUP, B41 = "t_v2w1_mem", "t_v2w1_dup", "b_v2w1_41"
EDGE = {"id": "e_v2w1_dup_back", "from": {"node": DUP, "port": "out"}, "to": {"node": B41, "port": "p_v2w1_41_in"},
        "maxHops": 1}  # ข่าวหนึ่งกลับไปคัดใหม่ได้ครั้งเดียว (4.1 → 4.5 → 4.1 เป็นวงวน)
OLD_GATE = {"type": "memory", "bucket": "สาย v2 · ข่าวเข้าคัด",
            "keys": [{"from": "value", "field": "url", "match": "exact"}, {"from": "value", "field": "title", "match": "similar", "percent": 85}],
            "within_days": 2, "record": True, "near": 3}
NEW_GATE = {**OLD_GATE, "keys": [{"from": "value", "field": "url", "match": "exact"}]}
SETS = {
    MEM: {"gate": NEW_GATE,
          "detail": "ชั้นที่ 1 (ไม่ใช้ AI): ลิงก์เดียวกันกับข่าวที่เข้ามาใน 2 วัน → ไปถัง 4.5 ข่าวซ้ำ ไม่เสีย AI · ถังจำ \"สาย v2 · ข่าวเข้าคัด\" "
                    "· ไม่เทียบหัวข่าวคล้ายกันแล้ว (4 ธ.ค. ตัดรายงานประจำวันคนละวันผิด 17 ข่าว) ข่าวหัวคล้ายให้ 4.1 อ่านเนื้อแล้วตัดสิน"},
    DUP: {"detail": "📥 ข่าวซ้ำจาก 2 ชั้น: 4.0 (ลิงก์เดียวกัน) และ 4.1 (เรื่องเดียวกับข่าวที่ส่งต่อแล้ว ไม่มีอะไรใหม่ · ดูใบคะแนน) "
                    "· เก็บไว้ดูว่าจับซ้ำถูกไหม · ช่องออกปิด ไม่ไหลเอง · เห็นว่าตัดผิด: เลือกชิ้นใน 📦 แล้วย้ายไป 4.1 (ต้องเปิดช่องออกก่อน)"},
}
WRONG = ["12861412", "12861329", "12861316", "12861207", "12861226", "12861152", "12861144", "12861132", "12861107",
         "12861105", "12861106", "12861114", "12861102", "12861100", "12861104", "12861101", "12861095"]  # 17 ข่าวที่ตัดผิด
KEEP = "12861206"  # BIG LOT TTB: ซ้ำจริงกับ 12861315


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/json"})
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


def send(r0, ops):
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
    print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("flush", call("POST", f"/api/live/{QF}/flush", {}))
    return s


fdb = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)[FDB]


def kept_in_dup() -> dict[str, str]:
    """ข่าว → รหัสชิ้นที่อยู่ใน 4.5 ตอนนี้ (ยังไม่ถูกลบ ไม่ถูกย้าย)"""
    from anvil.stock import PARKED
    out = {}
    for p in fdb.packets.find({**PARKED, "sink": True, "sink_port": f"{DUP}:out", "moved_to": {"$exists": False}}):
        url = (((p.get("data") or {}).get("values") or {}).get("url") or "")
        out[url.rsplit("/", 1)[-1]] = p["_id"]
    return out


def move_17() -> None:
    """เหมือนหน้าจอ (App.tsx toStore): ทำผังที่บันทึกแล้วเป็นฉบับก่อน (ไม่เริ่มรอบรัน) แล้วย้ายตามท่อ · เปิดช่องออก 4.5 ชั่วคราว
    (ครั้งแรก 4 ธ.ค. ใช้ฉบับผังล่าสุดในฐานข้อมูล ซึ่งยังไม่มีท่อใหม่ เพราะฉบับเกิดตอนรันหรือตอนย้ายเท่านั้น → STORE_NOT_CONNECTED)"""
    kept = kept_in_dup()
    ids = [kept[w] for w in WRONG if w in kept]
    if not ids:
        print("17 ข่าวไม่อยู่ใน 4.5 แล้ว (ย้ายไปแล้ว?)")
        return
    saved = call("GET", f"/api/flows/{QF}")
    vid = call("POST", f"/api/flows/{QF}/publish", saved)["version_id"]
    print("ฉบับผัง", vid, "· ย้าย", len(ids), "ชิ้น")
    print("เปิดช่องออก 4.5", call("POST", "/api/valves", {"flow": F, "gate": DUP, "open": True}))
    try:
        r = call("POST", f"/api/flows/{QF}/stock/to-store", {"version_id": vid, "node": DUP, "store": B41, "ids": ids, "move": True})
        print("ย้าย:", json.dumps(r, ensure_ascii=False)[:600])
    finally:
        print("ปิดช่องออก 4.5", call("POST", "/api/valves", {"flow": F, "gate": DUP, "open": False}))
    left = kept_in_dup()
    print("เหลือใน 4.5:", sorted(left), "· 17 ข่าวออกครบ:", not (set(WRONG) & set(left)))


if "--ย้าย" in sys.argv:
    if busy := running():
        sys.exit(f"ไม่ย้าย: {busy}")
    move_17()
    sys.exit(0)

if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    if busy := running():
        sys.exit(f"ไม่คืน: {busy}")
    r0 = room()
    ops = [{"k": "node", "id": nid, "set": {k: old[k] for k in SETS[nid]}} for nid, old in bak["nodes"].items()]
    ops.append({"k": "edge", "id": EDGE["id"], "v": None})
    send(r0, ops)
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
    sys.exit("คืนแล้ว")

print("== เช็ก ==")
from anvil.compile import compile_flow  # noqa: E402
busy = running()
r0 = room()
d = r0["doc"]
N, E = {n["id"]: n for n in d["nodes"]}, {e["id"]: e for e in d["edges"]}
after = copy.deepcopy(d)
for n in after["nodes"]:
    n.update(copy.deepcopy(SETS.get(n["id"], {})))
after["edges"].append(copy.deepcopy(EDGE))
key = lambda i: (i["level"], i["code"], i["message"])  # noqa: E731
cmp = lambda doc: compile_flow({"schema": "anvil-flow/1", "name": F, "nodes": doc["nodes"], "edges": doc["edges"]})  # noqa: E731
fresh = [i for i in cmp(after)["issues"] if key(i) not in {key(j) for j in cmp(d)["issues"]}]
kept = kept_in_dup()
locks = [lk for lk in r0["locks"] if lk.get("key") in {MEM, DUP, B41}]
checks = {
    "ไม่มีรอบรันค้าง": busy is None,
    "ไม่มีคนเปิดตั้งค่า 4.0 / 4.5 / 4.1": not locks,
    "4.0 ตั้งค่าตามเดิม (url + title คล้าย 85%)": (N.get(MEM) or {}).get("gate") == OLD_GATE,
    "ยังไม่มีท่อ 4.5 → 4.1": EDGE["id"] not in E,
    f"17 ข่าวที่ตัดผิดอยู่ใน 4.5 ครบ (ทั้งหมด {len(kept)})": all(w in kept for w in WRONG),
    "ผังใหม่ (ลองบนสำเนา) ไม่มี error/warning ใหม่": not [i for i in fresh if i["level"] in ("error", "warning")],
}
for k, v in checks.items():
    print(("  ✓ " if v else "  ✗ ") + k)
if busy:
    print("   ", busy)
print("    ข้อใหม่ในผังที่ลอง:", [(i["level"], i["code"], i["message"][:140]) for i in fresh] or "ไม่มี")
print("    ใน 4.5 นอกจาก 17 ข่าว:", sorted(set(kept) - set(WRONG)))
before = call("GET", f"/api/flows/{QF}/check")
print("  ตรวจผังของ Server ตอนนี้:", before.get("counts"))
if not GO:
    stop = [k for k, v in checks.items() if not v]
    sys.exit("\nดูอย่างเดียว (ใส่ --go)" + (f" · ตอนนี้ --go จะหยุดเพราะ: {' · '.join(stop)}" if stop else ""))
if not all(checks.values()):
    sys.exit("ไม่แก้: เช็กไม่ผ่านข้างบน")

BAK.write_text(json.dumps({"nodes": {k: N[k] for k in SETS}, "check": before}, ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว:", BAK.name)
s = send(r0, [{"k": "node", "id": k, "set": copy.deepcopy(v)} for k, v in SETS.items()]
         + [{"k": "edge", "id": EDGE["id"], "v": {k: v for k, v in EDGE.items() if k != "id"}}])
g = room()["doc"]
GN, GE = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
miss = [k for k, v in SETS.items() if any(GN[k].get(x) != y for x, y in v.items())]
miss += [] if {k: GE.get(EDGE["id"], {}).get(k) for k in ("from", "to", "maxHops")} == {k: EDGE[k] for k in ("from", "to", "maxHops")} else ["ท่อ"]
aft = call("GET", f"/api/flows/{QF}/check")
was = {(i.get("level"), i.get("code"), i.get("message")) for i in before.get("issues", [])}
new_i = [i for i in aft.get("issues", []) if (i.get("level"), i.get("code"), i.get("message")) not in was]
print("ไม่ตรงที่ตั้งใจ:", miss or "ไม่มี", "· ตรวจผัง", aft.get("counts"), "· ข้อใหม่:", new_i or "ไม่มี")
if miss or s.get("fix") or any(i.get("level") == "error" for i in new_i):
    sys.exit("หยุด: แก้ไม่ครบหรือมี error ใหม่ · ยังไม่ได้ย้ายข่าว · ดูแล้วรัน แก้.py --คืน")

# ย้าย 17 ข่าว ไปตามท่อใหม่
move_17()
