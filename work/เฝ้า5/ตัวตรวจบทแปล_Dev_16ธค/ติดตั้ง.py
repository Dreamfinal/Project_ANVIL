"""ใส่ตัวตรวจบทแปลรุ่น 16 ธ.ค. 2569 · Dev: 27 กล่องที่ใช้ไฟล์ e864e147 (นักแปลทุกภาษา 3.1 3.4) และ 1.1 บก.แปล
--โปรดักชัน: "เฝ้า 5 รูป-แปล" นักแปล 25 กล่องที่ใช้ไฟล์ fb62bb2f และ 1.1 (คุณTop สั่ง 16 ธ.ค.) ไฟล์ของโปรดักชันเองบวกเฉพาะส่วนที่แก้
python ติดตั้ง.py [--go]  ·  ย้อนกลับ: python ติดตั้ง.py --คืน [--go]  ·  ไม่ใส่ --go = ดูอย่างเดียว
กล่องไหนไม่ใช่ไฟล์ที่คาด (ทีมแก้ไปแล้ว) = ไม่ทำเลยทั้งหมด"""
import hashlib, json, sys, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
PROD = "--โปรดักชัน" in sys.argv
NAME, OLD, NEW, MANY = ("เฝ้า 5 รูป-แปล", "prod_fb62bb2f.py", "w5_desk_แปล_โปรดักชัน.py", 26) if PROD else ("เฝ้า 5 รูป-แปล Dev", "dev_e864e147.py", "w5_desk_แปล.py", 28)
API, F, N = "http://127.0.0.1:8790", "/api/flows/" + urllib.parse.quote(NAME), "w5_desk.py"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
PAIRS = [((H / "เดิม" / OLD).read_bytes(), (H / NEW).read_bytes()), ((H / "เดิม/dev_1a3919b4.py").read_bytes(), (H / "w5_desk_บกแปล.py").read_bytes())]
if BACK: PAIRS = [(b, a) for a, b in PAIRS]
TO = {sha(a): sha(b) for a, b in PAIRS}


def call(path, body=None, raw=None, method=None):
    data = raw if raw is not None else None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(API + path, data=data, method=method, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Server ไม่รับ {path}: {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


going = call(F + "/going")["runs"]
if going: sys.exit(f"ไม่ทำ: มีรอบรันเปิดอยู่ {len(going)} รอบ")
flow = call(F)
base, changes = {}, []
for n in flow["nodes"]:
    e = n.get("executor") or {}
    in_scripts = [s for s in e.get("scripts") or [] if s["name"] == N and s["sha256"] in TO]
    rules = (e.get("form") or {}).get("rules") or {}
    in_rules = rules.get("name") == N and rules.get("sha256") in TO
    if not in_scripts and not in_rules: continue
    x = call(f"{F}/boxes/{n['id']}")
    if x["locked_by"]: sys.exit(f"ไม่ทำ: มีคนเปิดตั้งค่า {x['label']} อยู่ ({x['locked_by']})")
    files = {}
    if in_scripts: files["scripts"] = [{"name": s["name"], "sha256": TO.get(s["sha256"], s["sha256"]) if s["name"] == N else s["sha256"]} for s in x["places"]["scripts"]]
    if in_rules: files["form_rules"] = {"name": N, "sha256": TO[rules["sha256"]]}
    base[n["id"]] = x["base"]; changes.append({"do": "set_files", "box": n["id"], "files": files})
print("กล่องที่จะแก้", len(changes))
if len(changes) != MANY: sys.exit(f"ไม่ทำ: ควรเป็น {MANY} กล่อง ทีมอาจแก้ไปแล้ว")
for _, b in PAIRS: call("/api/tool/blobs/" + sha(b), raw=b, method="PUT")
req = {"base": base, "changes": changes}
t = call(F + "/changes/try", req); print(NAME, "· ข้อผิดใหม่", t["new_errors"], "รุ่นเก่า", t["old_versions"], "เปลี่ยน", len(t["pieces"]["changed"]))
if not GO: sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อทำจริง")
call(F + "/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": list(base) if BACK else [],
                      "why": "ใส่ตัวตรวจบทแปลเดิมกลับ" if BACK else "ตัวตรวจบทแปล: โปรแกรมแก้ขีดยาว จุลภาคในวันที่ ปี พ.ศ. เอง · 8:30 = 08.30 · ไม่นับตัวพิมพ์ใหญ่เล็กของคำ · slug ไม่เกิน 60"})
print("ตรวจผัง", call(F + "/check")["counts"])
