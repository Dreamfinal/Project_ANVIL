"""ใส่ web_post.py (เข้าสู่ระบบครั้งเดียว ใช้ cookie ซ้ำ) ในกล่องยิงทั้ง 6 ช่องของ โรงงานอัพขึ้นเว็บ WCB (15 ธ.ค. 2569)

python ติดตั้ง.py          ดูอย่างเดียว (ให้ Server ลองตรวจ ไม่เขียนอะไรในผัง)
python ติดตั้ง.py --go     ใส่จริง
python ติดตั้ง.py --คืน [--go]   ใส่โค้ดเดิม (เดิม/web_post.py) กลับทั้ง 6 ช่อง · ท่อ วาล์ว และกล่องอื่นไม่ถูกแตะ
ทำทั้ง 6 ช่องในคำสั่งเดียว (ได้ครบหรือไม่ได้เลย) แก้ทั้งกล่องในผังและ Agent ในคลัง · ไม่ทำถ้ามีรอบรันค้าง
หรือกล่องไม่ได้ใช้โค้ดรุ่นที่ควรเป็น"""
import hashlib, json, sys, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API, F = "http://127.0.0.1:8790", "/api/flows/" + urllib.parse.quote("โรงงานอัพขึ้นเว็บ WCB")
BOXES = ["post_news", "post_article", "post_forex", "post_stock", "post_crypto", "post_analysis"]
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
OLD, NEW = (H / "เดิม/web_post.py").read_bytes(), (H / "web_post.py").read_bytes()
KNOWN = {sha(OLD), sha((H / "เดิม/web_post_รอบแรก15ธค.py").read_bytes()), sha(NEW)}  # ในโรงงานต้องเป็นหนึ่งในรุ่นที่รู้จัก
if BACK: NEW = OLD


def call(path, body=None, raw=None, method=None):
    data = raw if raw is not None else None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Server ไม่รับ {path}: {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def going():
    runs = call(F + "/going")["runs"]
    if runs: sys.exit(f"ไม่ทำ: มีรอบรันอยู่ {json.dumps(runs, ensure_ascii=False)[:400]}")


going()
base = {}
for b in BOXES:
    x = call(f"{F}/boxes/{b}")
    has = [(s["name"], s["sha256"]) for s in x["places"]["scripts"]]
    if len(has) != 1 or has[0][0] != "web_post.py" or has[0][1] not in KNOWN or x["places"]["main"] != "web_post.py" or x["agent"]["shared"] or x["locked_by"]:
        sys.exit(f"ไม่ทำ: กล่อง {x['label']} ไม่ใช่อย่างที่ควรเป็น {has} shared={x['agent']['shared']} locked={x['locked_by']}")
    base[b] = x["base"]
call("/api/tool/blobs/" + sha(NEW), raw=NEW, method="PUT")
req = {"base": base, "changes": [{"do": "set_files", "box": b, "files": {"scripts": [{"name": "web_post.py", "sha256": sha(NEW)}]}} for b in BOXES]}
tried = call(F + "/changes/try", req)
print(json.dumps(tried, ensure_ascii=False, indent=1)[:3500])
if not GO: sys.exit("\nดูอย่างเดียว · ใส่ --go เพื่อทำจริง")
going()
done = call(F + "/changes", {**req, "request_id": uuid.uuid4().hex, "scope": tried["scope"], "rollback": BOXES if BACK else [],
                             "why": "ใส่โค้ดยิงเดิมกลับ" if BACK else "ยิงขึ้นเว็บ: เข้าสู่ระบบครั้งเดียว ใช้ cookie ซ้ำ ไม่ให้เว็บบล็อก 429"})
print("ผล:", json.dumps(done, ensure_ascii=False)[:800])
for b in BOXES:
    x = call(f"{F}/boxes/{b}")
    print(x["label"], "ใช้โค้ดใหม่แล้ว" if [s["sha256"] for s in x["places"]["scripts"]] == [sha(NEW)] else "ยังไม่ตรง!")
print("ตรวจผัง:", call(F + "/check")["counts"])
