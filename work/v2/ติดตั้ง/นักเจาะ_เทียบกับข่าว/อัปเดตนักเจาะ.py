"""อัปเดตคู่มือและกติกาของนักเจาะ 11 หมวดในเฝ้า 3 (3.1–3.11 นักเจาะ · <หมวด> · กรุ๊ป 3 ลำต้น v2) · 5 ธ.ค. 2569

ทำไม: 3.7 นักเจาะ · stocks ข่าว 8b943917b3 แปลคำให้การ "I did not believe … I want to get to the bottom of this" เป็นปัจจุบัน
(เหมือนปฏิเสธ) ขัดกับคำพูดในข่าวต้นทางโดยไม่จดไว้ และคำให้การนั้นสคริปต์ดึงไม่ได้ (403) · คุณTop "ทำตามแผนทั้งสองเรื่อง"
เปลี่ยน (ต้นแบบ work/v2/C_ลำต้นและตรวจ/ใหม่/_ต้นแบบ/ ประกอบด้วย ประกอบ.py):
- คู่มือ: หัวข้อ "เทียบกับข่าว" · แปลคงเวลาตามต้นฉบับ · คำพูดของคนห้ามตัดด้วย … · หน้าที่สคริปต์ดึงไม่ได้ ให้ข้าม
- กติกา: ความเห็นที่คำยกมี … = ตอบใหม่ (ครั้งที่ 3 ปล่อย) · ข้อจากหน้าที่ดึงไม่ได้อยู่ในผลเจาะไม่ได้เลย: ก่อนครั้งสุดท้ายตอบใหม่
  ครั้งสุดท้าย (3) ยังมี = พักงาน (คุณTop 5 ธ.ค. "ถ้าดึงไม่ได้ อย่าให้มันมั่ว ให้มันข้ามไป" · รุ่นแรกเช้านี้ให้ติดป้ายแทน ติดตั้ง ~06:50)

ใช้: python อัปเดตนักเจาะ.py [--go]   ·   ย้อนกลับ: python อัปเดตนักเจาะ.py --คืน [--go]
- แตะเฉพาะ 11 กล่องที่ป้ายเป็น "3.N นักเจาะ · <หมวด>" ในเพิ่ม.json ของเฝ้า 3 (6.1 6.2 และชุด D ไม่แตะ แม้ไฟล์ในชุดจะต่าง)
- แก้ที่ Agent ในคลังของโรงงาน (PUT agents/<id> พร้อม base = rev เดิม) · ห้องผังรับ Agent ใหม่ให้กล่องเอง · ไม่แตะท่อ ตำแหน่ง ของทีม
  ไฟล์ที่แก้: AGENTS.md และ form.rules / form.schema (ตามชื่อไฟล์ที่กล่องอ้าง) · ตัวอย่างไม่เปลี่ยน
- ไม่ใส่ --go = ดูอย่างเดียว · --go: ไม่มีรอบค้าง ไม่มีคนเปิดกล่อง ไฟล์ทั้ง 11 กล่องตรงกัน → สำรอง def เดิม (สำรอง_ก่อนอัปเดต.json
  ไม่ทับถ้ามีแล้ว) → อัปไฟล์ → อัป Agent → ตรวจว่ากล่องในผังได้ Agent รุ่นใหม่ → ตรวจผังไม่มี error ใหม่
- --คืน: เอา def ใน สำรอง_ก่อนอัปเดต.json กลับ (ไฟล์เดิมยังอยู่ในคลังไฟล์) · ลอกจาก ติดตั้ง/ชื่อกลาง_ข่าวซ้ำ/อัปเดตกล่อง.py
  (ตัวนั้นแตะทุกกล่อง v2 ของเฝ้า 3 และสำรองฉบับ 4 ธ.ค. ไว้แล้ว จึงไม่ใช้ตัวนั้นตรงๆ)
"""
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
V2 = H.parents[1]
SRC = V2 / "C_ลำต้นและตรวจ" / "ใหม่"
API = "http://127.0.0.1:8790"
F = "เฝ้า 3 เจาะข้อมูล"
QF = urllib.parse.quote(F)
CID = "claude-v2-dig-news-compare"
BAK = H / "สำรอง_ก่อนอัปเดต.json"
DIG = re.compile(r"^3\.(\d+) นักเจาะ · ([a-z-]+)$")
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv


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


def new_def(old: dict, folder: Path) -> tuple[dict, dict[str, bytes], list[str]]:
    """def ใหม่ = def เดิม แต่คู่มือ กติกา แบบฟอร์ม เป็นไฟล์ในโฟลเดอร์ · คืน (def, ไฟล์ที่ต้องอัป, รายการที่เปลี่ยน)"""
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
    if not isinstance(d.get("agents_md"), str):
        sys.exit(f"{folder.name}: Agent ไม่มีคู่มือ (agents_md) · หยุด")
    md = (folder / "AGENTS.md").read_text(encoding="utf-8")
    if md != d["agents_md"]:
        changed.append("AGENTS.md")
        d["agents_md"] = md
    form = d.get("form") or {}
    for k in ("rules", "schema"):
        if not isinstance(form.get(k), dict):
            sys.exit(f"{folder.name}: Agent ไม่มี form.{k} · หยุด")
        form[k] = ref(form[k])
    return d, blobs, changed


print(f"== {F} · นักเจาะ 11 หมวด: เทียบกับข่าว ==")
busy = running()
r0 = doc()
nodes = {n["id"]: n for n in r0["doc"]["nodes"]}
v2 = json.loads((V2 / "ติดตั้ง" / "เฝ้า3" / "เพิ่ม.json").read_text(encoding="utf-8"))["nodes"]
mine = sorted((i for i in v2 if (nodes.get(i) or {}).get("kind") == "box" and DIG.match(nodes[i].get("label") or "")),
              key=lambda i: int(DIG.match(nodes[i]["label"]).group(1)))
if len(mine) != 11:
    sys.exit(f"หากล่องนักเจาะได้ {len(mine)} กล่อง ไม่ใช่ 11: {[nodes[i]['label'] for i in mine]} · หยุด")
aids = {i: ((nodes[i].get("executor") or {}).get("agent") or {}).get("id") for i in mine}
if not all(aids.values()):
    sys.exit(f"กล่องที่ไม่มี Agent: {[nodes[i]['label'] for i, a in aids.items() if not a]} · หยุด")
lib = {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": sorted(set(aids.values()))})["agents"]}
locks = [lk for lk in r0.get("locks", []) if lk.get("key") in mine]
before = call("GET", f"/api/flows/{QF}/check")
print("รอบค้าง:", busy or "ไม่มี", "· คนเปิดกล่องนักเจาะ:", locks or "ไม่มี", "· ตรวจผัง:", before.get("counts"))

if BACK:
    if not BAK.exists():
        sys.exit(f"ไม่มี {BAK.name} (ยังไม่เคยอัป) · ไม่มีอะไรให้คืน")
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    plan = [(i, a, bak["defs"][a]) for i, a in aids.items() if a in bak["defs"] and lib[a]["def"] != bak["defs"][a]]
    for i, a, _ in plan:
        print("· คืน", nodes[i]["label"])
    if not GO:
        sys.exit(f"\nดูอย่างเดียว ({len(plan)} กล่อง) · ใส่ --go เพื่อคืน")
    if busy or locks:
        sys.exit("ไม่คืน: มีรอบค้างหรือมีคนเปิดกล่อง")
    for i, a, d in plan:
        print("คืน", nodes[i]["label"], call("PUT", f"/api/flows/{QF}/agents/{a}", {"def": d, "base": lib[a]["rev"]}).get("agent", {}).get("rev"))
    call("POST", f"/api/live/{QF}/flush", {})
    sys.exit("คืนแล้ว")

# ไฟล์ของ 11 กล่องในชุดต้องเหมือนกัน (กติกาและแบบฟอร์มทุกไบต์ · คู่มือต่างกันแค่ส่วนของหมวด) ถ้าไม่ = ยังไม่ได้รัน ประกอบ.py
rules_sha = {sha((SRC / nodes[i]["label"] / "นักเจาะ.rules.py").read_bytes()) for i in mine}
schema_sha = {sha((SRC / nodes[i]["label"] / "นักเจาะ.schema.json").read_bytes()) for i in mine}
if len(rules_sha) != 1 or len(schema_sha) != 1:
    sys.exit("กติกาหรือแบบฟอร์มของ 11 กล่องในชุดไม่เหมือนกัน · รัน ใหม่/_ต้นแบบ/ประกอบ.py ก่อน · หยุด")
print("กติกาในชุด sha", next(iter(rules_sha))[:12], "· แบบฟอร์ม sha", next(iter(schema_sha))[:12])
plan, blobs = [], {}
for i in mine:
    label, a = nodes[i]["label"], aids[i]
    d, b, changed = new_def(lib[a]["def"], SRC / label)
    if changed:
        plan.append((i, a, d, changed))
        blobs.update(b)
print(f"\n== แผน: {len(plan)} กล่อง · อัปไฟล์ {len(blobs)} ไฟล์ ==")
for i, a, d, ch in plan:
    print(f"· {nodes[i]['label']} (Agent {a} rev {lib[a]['rev'][:10]}): {', '.join(ch)}")
print("ไม่แตะ (ไฟล์ตรงแล้ว):", len(mine) - len(plan))
if not GO:
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำจริง)" + (" · ตอนนี้ --go จะหยุด: มีรอบค้างหรือมีคนเปิดกล่อง" if busy or locks else ""))
if busy or locks:
    sys.exit("ไม่ทำ: มีรอบค้างหรือมีคนเปิดกล่อง")
if not plan:
    sys.exit("ไม่มีอะไรต้องอัป")
old_bak = json.loads(BAK.read_text(encoding="utf-8")) if BAK.exists() else {}
BAK.write_text(json.dumps({"defs": {**{a: lib[a]["def"] for _, a, _, _ in plan}, **old_bak.get("defs", {})},
                           "revs": {**{a: lib[a]["rev"] for _, a, _, _ in plan}, **old_bak.get("revs", {})},
                           "check": old_bak.get("check", before)}, ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว:", BAK.name, "(เก็บฉบับแรกของ Agent ที่เคยสำรอง)" if old_bak else "")
for s_, b in blobs.items():
    call("PUT", f"/api/blobs/{s_}", raw=b, ctype="application/octet-stream")
print("อัปไฟล์แล้ว", len(blobs))
revs = {}
for i, a, d, _ in plan:
    got = call("PUT", f"/api/flows/{QF}/agents/{a}", {"def": d, "base": lib[a]["rev"]})
    revs[i] = (got.get("agent", got))["rev"]
    print("Agent", nodes[i]["label"], revs[i][:10])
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
    sys.exit("หยุด: ไม่ครบหรือมี error ใหม่ · คืนได้ด้วย: python อัปเดตนักเจาะ.py --คืน --go")
print("เสร็จ")
