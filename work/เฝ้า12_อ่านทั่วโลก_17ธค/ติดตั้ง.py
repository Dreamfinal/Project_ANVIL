"""python ติดตั้ง.py v2|Dev [--go] [--คืน] · ดู ประกอบ.py ว่าแก้อะไร · รอบที่เปิดอยู่ใช้รุ่นเดิมจนเริ่มใหม่"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
H = Path(__file__).resolve().parent; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv; SET = next((a for a in sys.argv if a in ("v2", "Dev")), None) or sys.exit("บอกชุด: v2 หรือ Dev")
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
JOBS = {f"เฝ้า 1 เฝ้าคู่แข่ง {SET}": {"b_v2w1_41b": ("41ข", False)}, f"เฝ้า 2 ตั้งประเด็น {SET}": {"b_v2w2_20a": ("20ก", True), "b_v2w2_20b": ("20ข", False)}}


def call(m, p, b=None, raw=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try: t = urllib.request.urlopen(r, timeout=300).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")


plans = []
for name, boxes in JOBS.items():
    F = "/api/flows/" + urllib.parse.quote(name); base, ch = {}, []
    for b, (k, guide) in boxes.items():
        x = call("GET", f"{F}/boxes/{b}"); old, new = ((H / d / f"{k}.rules.py").read_bytes() for d in (("ใหม่", "เดิม") if BACK else ("เดิม", "ใหม่")))
        r = x["places"]["form_rules"]; r = r[0] if isinstance(r, list) else r
        if x["locked_by"] or r["sha256"] != sha(old): sys.exit(f"ไม่ทำ: {name} {x['label']} มีคนเปิดอยู่หรือไม่ใช่รุ่นที่คาด")
        call("PUT", f"/api/tool/blobs/{sha(new)}", raw=new); base[b] = x["base"]
        c = {"do": "set_files", "box": b, "files": {"form_rules": {"name": r["name"], "sha256": sha(new)}}}
        if guide: c["agents_md"] = (H / ("เดิม" if BACK else "ใหม่") / f"{k}.AGENTS.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
        ch.append(c)
    req = {"base": base, "changes": ch}; t = call("POST", F + "/changes/try", req); print(name, "· ข้อผิดใหม่", t["new_errors"])
    if t["new_errors"]: sys.exit("ไม่ทำ")
    plans.append((name, F, req, t))
if not GO: sys.exit("ดูอย่างเดียว")
for name, F, req, t in plans:
    call("POST", F + "/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": list(req["base"]) if BACK else [], "why": "เอาเงื่อนไขต้องถึงคนไทยออก (คุณTop 17 ธ.ค.)"})
    time.sleep(1.5); call("POST", f"/api/live/{F.rsplit('/', 1)[1]}/flush", {}); print(name, "ลงแล้ว · ตรวจผัง", call("GET", F + "/check")["counts"])
