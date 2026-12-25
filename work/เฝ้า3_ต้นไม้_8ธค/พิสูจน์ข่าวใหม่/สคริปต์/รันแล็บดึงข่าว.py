"""พิสูจน์ข่าวใหม่ (คุณTop 10 ธ.ค. 2569 "สร้างแล็บดึงข่าว"): กด ▶ "แล็บดึงข่าว ryt9" สองจังหวะ ตามวิธีของกรุ๊ปนี้ในเฝ้า 1
  รายชื่อ = รัน 1.1 ครั้งเดียว (ซองเปล่า 1 ซอง ส่งครั้งเดียว) → รายชื่อข่าววันนี้และเมื่อวานไปเก็บไว้ที่เกต 1.2
  แจกงาน = เริ่มรันที่เกต 1.2 (ส่งซ้ำ: ซองละ 1 ข่าว จนรายชื่อหมด รอบหยุดเอง) → 1.3 → 1.4 → 📥 ข่าวใหม่ ryt9 (แล็บ)
python ไม่ใช้ AI ไม่มีค่า token · ทีละ 2 งาน (เว็บเดียว ไม่เร่ง) · รอจนรอบจบแล้วพิมพ์ผล
python รันแล็บดึงข่าว.py รายชื่อ | แจกงาน
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
API = "http://127.0.0.1:8790"
LAB = "แล็บดึงข่าว ryt9"
B11, CLAIM, OUT = "b_p85y4w63d", "t_z4q3r263d", "t_lab_ryt9_out"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}  # ต้องบอก AI ของรอบ · กล่องในแล็บนี้เป็น python ไม่ใช้
q = urllib.parse.quote


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


step = sys.argv[1] if len(sys.argv) > 1 else ""
if step == "รายชื่อ":
    body = {"flow": LAB, "inputs": [{"box": B11, "port": "", "blank": True}], "limits": {"at_once": 1, "feed": {"n": 1}}, "ai": LUNA}
elif step == "แจกงาน":
    cl = call("GET", f"/api/flows/{q(LAB)}/claim-list/{CLAIM}")
    print("รายชื่อที่เกต 1.2:", cl["n"], "ตัว · ว่าง", cl["free"], "· อัปเดต", cl["at"])
    if not cl["free"]:
        sys.exit("ไม่มีข่าวว่างในรายชื่อ: รัน 'รายชื่อ' ก่อน")
    body = {"flow": LAB, "inputs": [{"box": CLAIM, "port": "", "blank": True}], "limits": {"at_once": 2, "feed": {"all": True}}, "ai": LUNA}
else:
    sys.exit("บอกจังหวะ: รายชื่อ หรือ แจกงาน")
r = call("POST", "/api/runs", body)
rid = r["run_id"]
print("เริ่มรอบ", rid, flush=True)
t0 = time.time()
while True:
    time.sleep(20)
    s = call("GET", f"/api/runs/{rid}")
    if s["state"] in ("finished", "stopped", "cancelled"):
        break
    if time.time() - t0 > 2 * 3600:
        sys.exit(f"เกิน 2 ชั่วโมง ยังไม่จบ (state {s['state']}) · ไม่ได้หยุดรอบ")
print("จบ", s["state"], f"{round((time.time() - t0) / 60, 1)} นาที", flush=True)
print(json.dumps({k: s.get(k) for k in ("totals", "boxes", "series")}, ensure_ascii=False)[:1500])
if step == "รายชื่อ":
    cl = call("GET", f"/api/flows/{q(LAB)}/claim-list/{CLAIM}")
    print("รายชื่อที่เกต 1.2:", cl["n"], "ตัว · ว่าง", cl["free"], "· อัปเดต", cl["at"])
else:
    st = call("GET", f"/api/flows/{q(LAB)}/stock/{OUT}")
    print("📥 ข่าวใหม่ ryt9 (แล็บ):", len(st.get("pieces") or []), "ชิ้น · more", st.get("more"))
for park in ("t_94utiq63d", "t_ryt9_make_park"):
    st = call("GET", f"/api/flows/{q(LAB)}/stock/{park}")
    print("พักงาน", park, len(st.get("pieces") or []), "ชิ้น")
