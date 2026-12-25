"""ลงของกลางฉบับรู้จักชื่อดัชนี ใน เฝ้า 3 (คุณTop 17 ธ.ค. 2569 "แก้เลย") · python ติดตั้ง.py v2|Dev [--go] [--คืน]
ทุกกล่องที่ไฟล์ตรงกับรุ่นใน เดิม/ (ตรวจ sha ก่อน) → ไฟล์เดียวกันใน ใหม่/ · ครั้งเดียวทั้งโรงงาน"""
import hashlib, json, sys, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
H = Path(__file__).resolve().parent; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
SET = next((a for a in sys.argv[1:] if a in ("v2", "Dev")), None) or sys.exit("บอกชุดโรงงาน: v2 หรือ Dev")
F3 = urllib.parse.quote(f"เฝ้า 3 เจาะข้อมูล {SET}")
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
pairs = {}
for f in (H / "เดิม").glob("*.py"):
    o, n = f.read_bytes(), (H / "ใหม่" / f.name).read_bytes()
    pairs[sha(n) if BACK else sha(o)] = (f.name.split("_", 1)[1], o if BACK else n)


def call(m, p, b=None, raw=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                               headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try: t = urllib.request.urlopen(r, timeout=300).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


base, ch, seen, locked = {}, [], [], []
for n in call("GET", f"/api/flows/{F3}")["nodes"]:
    if n.get("kind") != "box": continue
    x = call("GET", f"/api/flows/{F3}/boxes/{n['id']}")
    for kind, v in x["places"].items():
        many = isinstance(v, list); files = v if many else [v] if v else []
        if not any(isinstance(f, dict) and f.get("sha256") in pairs for f in files): continue
        if x["locked_by"]: locked.append(x["label"]); continue
        new = []
        for f in files:
            if isinstance(f, dict) and f.get("sha256") in pairs:
                name, b = pairs[f["sha256"]]; assert name == f["name"], (name, f["name"])
                call("PUT", f"/api/tool/blobs/{sha(b)}", raw=b); new.append({"name": f["name"], "sha256": sha(b)})
            else: new.append({"name": f["name"], "sha256": f["sha256"]})
        base[n["id"]] = x["base"]; ch.append({"do": "set_files", "box": n["id"], "files": {kind: new if many else new[0]}}); seen.append(f"{x['label']} ({kind})")
print(SET, "กล่องที่จะเปลี่ยน", len(seen), "·", " | ".join(seen))
if locked: sys.exit(f"ไม่ทำ: มีคนเปิดกล่อง {locked}")
if len(seen) != 28: sys.exit(f"ไม่ทำ: คาด 28 กล่อง ได้ {len(seen)}")
req = {"base": base, "changes": ch}; t = call("POST", f"/api/flows/{F3}/changes/try", req)
if t["new_errors"]: sys.exit(f"ไม่ทำ: {t['new_errors']}")
if not GO: sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อทำจริง")
c = call("POST", f"/api/flows/{F3}/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": list(base) if BACK else [],
                                               "why": "ของกลางสาย v2: ชื่อดัชนีหุ้นสิงคโปร์ไม่ใช่สำนักข่าว (คุณTop 17 ธ.ค.)"})
print("ลงแล้ว", len(c.get("said", [])), "ข้อ")
v = call("POST", f"/api/flows/{F3}/publish", call("GET", f"/api/flows/{F3}"))["version_id"]
print("เผยแพร่รุ่น", v, "· ตรวจผัง", call("GET", f"/api/flows/{F3}/check")["counts"])
