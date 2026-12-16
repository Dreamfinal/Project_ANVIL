"""ใส่ w5_desk.py (ตัด ** ออกจากหัวข้อข่าว) ในกล่อง 4.3 ประกอบ ของ เฝ้า 5 รูป-แปล (15 ธ.ค. 2569)
python ติดตั้ง.py [--go]  ·  ย้อนกลับ: python ติดตั้ง.py --คืน [--go]  ·  ไม่ใส่ --go = ดูอย่างเดียว · แก้แค่ไฟล์นี้ในกล่อง 4.3"""
import hashlib, json, sys, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API, F, B, N = "http://127.0.0.1:8790", "/api/flows/" + urllib.parse.quote("เฝ้า 5 รูป-แปล"), "b_74ltn289e", "w5_desk.py"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
OLD, NEW = (H / "เดิม" / N).read_bytes(), (H / N).read_bytes()
if BACK: OLD, NEW = NEW, OLD


def call(path, body=None, raw=None, method=None):
    data = raw if raw is not None else None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(API + path, data=data, method=method, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Server ไม่รับ {path}: {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


if call(F + "/going")["runs"]: sys.exit("ไม่ทำ: มีรอบรันอยู่")
x = call(f"{F}/boxes/{B}"); have = x["places"]["scripts"]
if [s["sha256"] for s in have if s["name"] == N] != [sha(OLD)] or x["places"]["main"] != N or x["agent"]["shared"] or x["locked_by"]:
    sys.exit(f"ไม่ทำ: กล่อง 4.3 ไม่ใช่อย่างที่ควรเป็น {have} {x['locked_by']}")
call("/api/tool/blobs/" + sha(NEW), raw=NEW, method="PUT")
scripts = [{"name": s["name"], "sha256": sha(NEW) if s["name"] == N else s["sha256"]} for s in have]
req = {"base": {B: x["base"]}, "changes": [{"do": "set_files", "box": B, "files": {"scripts": scripts}}]}
t = call(F + "/changes/try", req); print(t["said"], "ข้อผิดใหม่", t["new_errors"], "รุ่นเก่า", t["old_versions"], "เปลี่ยน", t["pieces"]["changed"])
if not GO: sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อทำจริง")
call(F + "/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": [B] if BACK else [],
                      "why": "ใส่โค้ดประกอบเดิมกลับ" if BACK else "4.3 ประกอบ: ตัด ** ออกจากหัวข้อข่าวก่อนเขียนไฟล์ขึ้นเว็บ"})
print("กล่อง 4.3:", [(s["name"], s["sha256"][:12]) for s in call(f"{F}/boxes/{B}")["places"]["scripts"]], "ต้องเป็น", sha(NEW)[:12], "· ตรวจผัง", call(F + "/check")["counts"])
