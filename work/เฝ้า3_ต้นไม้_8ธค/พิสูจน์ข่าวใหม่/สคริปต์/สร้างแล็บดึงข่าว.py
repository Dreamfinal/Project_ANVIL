"""พิสูจน์ข่าวใหม่ ชุด 1 (คุณTop 10 ธ.ค. 2569 "สร้างแล็บดึงข่าว"): สร้างโรงงานแล็บ "แล็บดึงข่าว ryt9"

ทำไม: สายของเรา (v2.7) อยู่ในแล็บเท่านั้น เฝ้า 1 จริงยังส่งข่าวไปทางของทีม (5.1 New Value → ตู้เอกสาร → เฝ้า 2 จริง)
คุณTopจึงกด ▶ เฝ้า 1 จริงเพื่อเอาข่าวใหม่ให้เราไม่ได้ → ก๊อปเฉพาะกรุ๊ปดึงข่าวมาไว้ในแล็บของเราเอง

- ก๊อปเฝ้า 1 ด้วยตัวก๊อปของ ANVIL (อ่านต้นฉบับอย่างเดียว) แล้วตัดเหลือกรุ๊ป "1 · เฝ้าคู่แข่ง v2 ryt9"
  (1.1 ดูหน้ารวมข่าว → 🎫 1.2 จองคิว → 🛢 1.3 เช็กซ้ำ → 1.4 ทำใบข่าว · python ล้วน ไม่ใช้ AI ไม่มีค่า token)
- 🛢 ถังจำใช้ร่วมกันทุกโรงงานตามชื่อ → 1.2 กับ 1.3 ใช้ถังของแล็บเอง (ไม่งั้นข่าวที่แล็บจอง เฝ้า 1 จริงจะข้ามไม่หยิบ)
  ถังของแล็บไม่ล้างระหว่างชุด: ชุดถัดไปจะไม่ได้ข่าวที่ชุดก่อนได้ไปแล้ว
- Note "ข่าว ryt9 ที่ส่งในรายการแล้ว" (1.1 ต้องมี แบบ code_rw ไม่งั้นงานพัง): ตัวก๊อปไม่ก๊อป Note → สร้างของแล็บเอง เริ่มจากหัวกระดาษ
- ปลายกรุ๊ป → 📥 "ข่าวใหม่ ryt9 (แล็บ)" ช่องออกปิด · ไม่มีเกตส่งหรือรับ จึงไม่มีทางไปโรงงานไหน · เอาเกตสำรอง 1.4 ออก
- ไม่แตะเฝ้า 1 จริง: ก่อนและหลังจดรายชื่อที่เกต 1.2 จริงกับจำนวนในถังจริง ไว้พิสูจน์

python สร้างแล็บดึงข่าว.py (ดูอย่างเดียว) · --go
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
API = "http://127.0.0.1:8790"
SRC, LAB = "เฝ้า 1 เฝ้าคู่แข่ง", "แล็บดึงข่าว ryt9"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล", "โรงงานอัพขึ้นเว็บ WCB"}
GO = "--go" in sys.argv
G1, G1_OUT, BACKUP = "g_337ha563d", "tp_5sp6te398", "t_y9kxwi4y0"
B11, CLAIM, MEM = "b_p85y4w63d", "t_z4q3r263d", "t_vo5weh63d"
OUT = "t_lab_ryt9_out"
REAL_BUCKETS = {CLAIM: "v2 · ข่าว ryt9 ที่จองแล้ว", MEM: "v2 · หัวข้อข่าว ryt9"}
LAB_BUCKETS = {CLAIM: "แล็บดึงข่าว · ryt9 ที่จองแล้ว", MEM: "แล็บดึงข่าว · หัวข้อ ryt9"}
SENT_NOTE = "ข่าว ryt9 ที่ส่งในรายการแล้ว"


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


q = urllib.parse.quote


def real_side():
    """สิ่งที่ต้องไม่เปลี่ยนในเฝ้า 1 จริง: รายชื่อที่เกต 1.2 เก็บไว้ และจำนวนในถังจริงทั้งสอง"""
    cl = call("GET", f"/api/flows/{q(SRC)}/claim-list/{CLAIM}")
    b = {x["name"]: (x["count"], x.get("last")) for x in call("GET", "/api/memory")["buckets"]}
    return {"รายชื่อ 1.2": (cl["n"], cl["free"], cl["at"]), **{n: b.get(n) for n in REAL_BUCKETS.values()}}


before = real_side()
print("เฝ้า 1 จริงก่อนทำ:", before)
have = {p["name"] for p in call("GET", "/api/projects").get("projects", [])}
print("แล็บมีอยู่แล้ว" if LAB in have else f"จะก๊อป {SRC} → {LAB} แล้วตัดเหลือกรุ๊ปดึงข่าว")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")

if LAB not in have:
    print("ก๊อป", call("POST", "/api/projects", {"name": LAB, "copy_from": SRC}))
d = call("GET", f"/api/flows/{q(LAB)}")
N = {n["id"]: n for n in d["nodes"]}
assert G1 in N and B11 in N and CLAIM in N and MEM in N, "ผังที่ก๊อปมาไม่มีกรุ๊ปดึงข่าว ryt9"

# ---- ตัดเหลือกรุ๊ป 1 (ไม่เอาเกตสำรอง) -------------------------------------------------------------------------------
kids: dict = {}
for n in d["nodes"]:
    kids.setdefault(n.get("parent"), []).append(n["id"])
keep: set = set()


def add(i):
    keep.add(i)
    for c in kids.get(i, []):
        add(c)


add(G1)
keep.discard(BACKUP)
if OUT in N:
    keep.add(OUT)
d["nodes"] = [n for n in d["nodes"] if n["id"] in keep]
d["edges"] = [e for e in d["edges"] if e["from"]["node"] in keep and e["to"]["node"] in keep]
N = {n["id"]: n for n in d["nodes"]}

# ---- ถังจำของแล็บ ---------------------------------------------------------------------------------------------------
names = {b["name"] for b in call("GET", "/api/memory")["buckets"]}
for gid, name in LAB_BUCKETS.items():
    if name not in names:
        call("POST", "/api/memory", {"name": name})
    N[gid]["gate"]["bucket"] = name

# ---- Note ของ 1.1 ---------------------------------------------------------------------------------------------------
real_note = next(n for n in call("GET", f"/api/flows/{q(SRC)}/notes")["notes"] if n["name"] == SENT_NOTE)
head = real_note["text"].split("\n\n20")[0].rstrip() + "\n"  # หัวกระดาษ ไม่เอาบรรทัดลิงก์ของเฝ้า 1 จริง
assert "https://" not in head, "ตัดหัวกระดาษของ Note ไม่ออก"
lab_notes = {n["name"]: n for n in call("GET", f"/api/flows/{q(LAB)}/notes")["notes"]}
if SENT_NOTE in lab_notes:
    nid = lab_notes[SENT_NOTE]["id"]
    print("Note ของแล็บมีอยู่แล้ว ไม่ล้าง (จดข่าวที่ส่งในรายการแล้ว ใช้กันส่งรายการซ้ำ)")
else:
    r = call("POST", f"/api/flows/{q(LAB)}/notes", {"name": SENT_NOTE, "text": head})
    nid = r.get("note", r)["id"]
N[B11]["notes"] = [{"id": nid, "mode": "code_rw"}]

# ---- ปลายทาง: 📥 ช่องออกปิด ---------------------------------------------------------------------------------------
g = N[G1]
g["label"] = "1 · ดึงข่าว ryt9 (แล็บ)"
g["detail"] = ("ก๊อปจากเฝ้า 1 จริง 10 ธ.ค. 2569 · ซ้าย 1ก อัปเดตรายชื่อ (รัน 1.1 ครั้งเดียว) · ขวา 1ข ทำใบข่าว (▶ แจกงาน ที่เกต 1.2) · "
               "ถังจำของแล็บเอง · ข่าวไปรอที่ 📥 ข่าวใหม่ ryt9 (แล็บ) ไม่ไปโรงงานไหน")
if OUT not in N:
    d["nodes"].append({"id": OUT, "kind": "gate", "parent": None, "label": "ข่าวใหม่ ryt9 (แล็บ)",
                       "detail": "ใบข่าวจาก 1.4 รอตรงนี้ · ช่องออกปิด · สคริปต์ ดึงชุดใหม่.py อ่านจากที่นี่ (อ่านอย่างเดียว)",
                       "x": g["x"] + g.get("w", 2000) + 200, "y": g["y"] + 300,
                       "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
                       "gate": {"type": "store", "color": "#3d3b36", "open": False}})
d["edges"] = [e for e in d["edges"] if e.get("id") != "e_lab_ryt9_out"]
d["edges"].append({"id": "e_lab_ryt9_out", "from": {"node": G1, "port": G1_OUT}, "to": {"node": OUT, "port": "in"}})
d["name"] = LAB
call("PUT", f"/api/flows/{q(LAB)}", d)

# ---- ตรวจ ---------------------------------------------------------------------------------------------------------
d = call("GET", f"/api/flows/{q(LAB)}")
gates = [(n["id"], n["label"], n.get("gate") or {}) for n in d["nodes"] if n["kind"] == "gate"]
bad_way = [(i, lb, gt["type"]) for i, lb, gt in gates if gt.get("type") in ("send", "receive")]
buckets = {i: gt.get("bucket") for i, lb, gt in gates if gt.get("bucket")}
bad_bucket = {i: b for i, b in buckets.items() if b not in LAB_BUCKETS.values()}
chk = call("POST", "/api/compile", d)  # /flows/<ชื่อ>/check ใช้ได้เฉพาะโรงงานที่เปิดให้ทีม แล็บนี้ไม่เปิด
sched = call("GET", f"/api/flows/{q(LAB)}/schedule")
presets = call("GET", f"/api/flows/{q(LAB)}/run-presets")
print(LAB, len(d["nodes"]), "กล่อง/เกต ·", len(d["edges"]), "ท่อ")
for n in d["nodes"]:
    print("  ", n["id"], n["kind"], n["label"], (n.get("gate") or {}).get("type", ""), n.get("notes") or "")
print("เกตส่ง/รับ:", bad_way or "ไม่มี", "· ถังจำ:", buckets, "· ถังที่ไม่ใช่ของแล็บ:", bad_bucket or "ไม่มี")
print("ตรวจผัง ok =", chk.get("ok"), [(i.get("level"), str(i.get("message"))[:160]) for i in chk.get("issues") or []])
print("ตั้งเวลา:", json.dumps(sched, ensure_ascii=False)[:300], "· แบบการรัน:", json.dumps(presets, ensure_ascii=False)[:300])
after = real_side()
print("เฝ้า 1 จริงหลังทำ:", after, "· เหมือนเดิม" if after == before else "· ⚠ เปลี่ยน!")
if bad_way or bad_bucket or after != before:
    sys.exit("หยุด: แล็บมีทางออกไปข้างนอก หรือใช้ถังของจริง หรือของจริงเปลี่ยน")
