"""เฝ้า 1 · 4.1ก เช็กเรื่องซ้ำ: ข่าวลิงก์เดียวกับข่าวที่ผ่านแล้ว ส่งทาง "ซ้ำ" เลย ไม่ถาม AI · 5 ธ.ค. 2569

เดิม: กติกาทำได้แค่หยุดงาน → งานพังสีแดง ลงถังพักงาน (4–5 ธ.ค. 7 งาน: ถังจำถูกล้าง แล้ว 1.4 ทำข่าวเดิมออกมาอีก)
คุณTop: "แก้ ANVIL" → ANVIL ข้อ 267 (before ส่ง {"result": …} จบงานเองได้) · กติกาใช้ทางนี้เมื่อเครื่องรับงานรองรับ
อัปที่ Agent ในคลังของกล่องที่เลือก (กติกาจากโฟลเดอร์ใน work/v2/A_คัดข่าว/ใหม่/) · ไม่แตะท่อ ตำแหน่ง Note
ครั้งที่ 1 (5 ธ.ค. ~06:25): 4.1ก เช็กเรื่องซ้ำ เดิม · สำรองใน สำรอง.json
ครั้งที่ 2 (หลังติดตั้งแผนป้ายข่าว): 4.1ค เทียบเรื่องซ้ำ (เลขข้อในคำอธิบายกติกา 264 → 267) · สำรองใน สำรอง_4.1ค.json
python ติดตั้ง.py [4.1ก|4.1ค] (ดูอย่างเดียว) · --go · --คืน --go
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
A = H.parents[1] / "A_คัดข่าว" / "ใหม่"
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-v2-41-samelink"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
WHICH = "4.1ก" if "4.1ก" in sys.argv else "4.1ค"
BAK = H / ("สำรอง.json" if WHICH == "4.1ก" else "สำรอง_4.1ค.json")
BOXES = {"b_v2w1_41": A / "4.1ก เช็กเรื่องซ้ำ"} if WHICH == "4.1ก" else {"b_v2w1_41c": A / "4.1ค เทียบเรื่องซ้ำ"}
G4 = "g_v2w1_cut"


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


def room():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def running(doc) -> str | None:
    """รอบที่ยังวิ่งและแตะกรุ๊ป 4 (แบบเดียวกับ แบ่ง2โต๊ะ_4.1/24ชม.py)"""
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    parent = {n["id"]: n.get("parent") for n in doc["nodes"]}
    g4_label = next((n.get("label") for n in doc["nodes"] if n["id"] == G4), None)
    for x in call("GET", f"/api/flows/{QF}/runs?limit=50")["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] in ("stopped", "finished", "cancelled", "failed"):
            continue
        rng = st.get("range") or {}
        ends = {i for i in (rng.get("from"), rng.get("to")) if i}
        if not rng or {parent.get(i) for i in ends} & {G4} or (rng.get("group") and rng["group"] == g4_label):
            return f"รอบ {x['run_id']} ยัง {st['state']} และแตะกรุ๊ป 4"
        print(f"    (รอบ {x['run_id']} ยัง {st['state']} ที่กล่องอื่น · ไม่แตะกรุ๊ป 4)")
    return None


def new_def(old: dict, folder: Path) -> tuple[dict, dict[str, bytes], list[str]]:
    d = json.loads(json.dumps(old))
    blobs, changed = {}, []
    md = (folder / "AGENTS.md").read_text(encoding="utf-8")
    if md != d.get("agents_md"):
        d["agents_md"] = md
        changed.append("AGENTS.md")
    for k in ("rules", "schema"):
        r = d["form"][k]
        b = (folder / r["name"]).read_bytes()
        if sha(b) != r["sha256"]:
            d["form"][k] = {**r, "sha256": sha(b), "size": len(b)}
            blobs[sha(b)] = b
            changed.append(r["name"])
    return d, blobs, changed


r0 = room()
nodes = {n["id"]: n for n in r0["doc"]["nodes"]}
aids = {b: nodes[b]["executor"]["agent"]["id"] for b in BOXES}
lib = {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": sorted(aids.values())})["agents"]}
busy = running(r0["doc"])
locks = [lk for lk in r0.get("locks", []) if lk.get("key") in BOXES]
before = call("GET", f"/api/flows/{QF}/check")
print("รอบค้าง:", busy or "ไม่มี", "· คนเปิดกล่อง:", locks or "ไม่มี", "· ตรวจผัง:", before.get("counts"))
if busy or locks:
    sys.exit("ไม่ทำ: มีรอบค้างที่แตะกรุ๊ป 4 หรือมีคนเปิดกล่อง")

if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    plan = [(b, aids[b], bak["defs"][aids[b]], ["คืน def เดิม"]) for b in BOXES]
    blobs: dict[str, bytes] = {}
else:
    plan, blobs = [], {}
    for b, folder in BOXES.items():
        d, bl, ch = new_def(lib[aids[b]]["def"], folder)
        if ch:
            plan.append((b, aids[b], d, ch))
            blobs.update(bl)
for b, a, _, ch in plan:
    print(f"· {nodes[b]['label']} (Agent {lib[a]['name']}): {', '.join(ch)}")
if not plan:
    sys.exit("ไม่มีอะไรต้องอัป")
if not GO:
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำจริง)")
if not BACK:
    BAK.write_text(json.dumps({"defs": {a: lib[a]["def"] for _, a, _, _ in plan}}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("สำรองแล้ว:", BAK.name)
for s_, b in blobs.items():
    call("PUT", f"/api/blobs/{s_}", raw=b, ctype="application/octet-stream")
revs = {}
for b, a, d, _ in plan:
    got = call("PUT", f"/api/flows/{QF}/agents/{a}", {"def": d, "base": lib[a]["rev"]})
    revs[b] = got.get("agent", got)["rev"]
    print("Agent", lib[a]["name"], revs[b][:10])
miss = list(revs)
for _ in range(20):  # ห้องผังรับ Agent ใหม่จากคลังให้กล่องเองแต่ไม่ทันที
    call("POST", f"/api/live/{QF}/flush", {})
    g = {n["id"]: n for n in room()["doc"]["nodes"]}
    miss = [g[b]["label"] for b, rv in revs.items() if ((g[b].get("executor") or {}).get("agent") or {}).get("rev") != rv]
    if not miss:
        break
    time.sleep(1.5)
after = call("GET", f"/api/flows/{QF}/check")
key = lambda x: (x.get("level"), x.get("code"), x.get("message"))  # noqa: E731
fresh = [x for x in after.get("issues", []) if key(x) not in {key(y) for y in before.get("issues", [])}]
print("กล่องที่ยังไม่ได้ Agent รุ่นใหม่:", miss or "ไม่มี", "· ตรวจผัง", after.get("counts"), "· ข้อใหม่:", fresh or "ไม่มี")
if miss or any(x.get("level") == "error" for x in fresh):
    sys.exit("หยุด: ไม่ครบหรือมี error ใหม่ · คืนได้ด้วย: python ติดตั้ง.py --คืน --go")
print("เสร็จ")
