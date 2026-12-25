"""ลงแผนแก้ลำต้น 1 ฉบับ 2 (บัญชีเว็บดึงไม่ได้) ในแล็บเฝ้า 3: กติกาใหม่ใน 13 กล่องของลำต้น (นักค้น 11 · 3.20 · 3.21 ใช้ไฟล์เดียวกัน)
+ คู่มือนักค้น 11 หมวด (เพิ่มข้อ "เว็บดึงไม่ได้") · ไม่แตะผัง ท่อ หรือกล่องอื่น · ไม่แตะโรงงานจริง

python ลงบัญชีเว็บ.py          ดูอย่างเดียว
python ลงบัญชีเว็บ.py --go     ลงจริง (คุณTop ตกลง 8 ธ.ค. 2569 "ตกลง ทำเลย")
python ลงบัญชีเว็บ.py --คืน --go  คืนกติกาและคู่มือจาก ../สำรอง/ลำต้นย่อย_ก่อนบัญชีเว็บ/
"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
BACK = "--คืน" in sys.argv
SRC = (H.parent / "สำรอง" / "ลำต้นย่อย_ก่อนบัญชีเว็บ") if BACK else (H.parents[1] / "เฝ้า3_ลำต้น_6ธค" / "ใหม่" / "ลำต้นย่อย")
OTHER = (H.parents[1] / "เฝ้า3_ลำต้น_6ธค" / "ใหม่" / "ลำต้นย่อย") if BACK else (H.parent / "สำรอง" / "ลำต้นย่อย_ก่อนบัญชีเว็บ")
API = "http://127.0.0.1:8790"
LAB = "แล็บไม้บรรทัด เฝ้า 3"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"}
RULES = "ลำต้นย่อย.rules.py"
GO = "--go" in sys.argv
q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
assert LAB not in REAL


def call(m, p, b=None, raw=None, ctype="application/json"):
    if m != "GET" and not GO:
        raise SystemExit(f"ดูอย่างเดียว: ไม่ส่ง {m} {p}")
    data = raw if raw is not None else (json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None)
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


rules = (SRC / RULES).read_bytes()
new_sha, old_sha = sha(rules), sha((OTHER / RULES).read_bytes())
manuals = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "คู่มือนักค้น").glob("*.md")}
assert len(manuals) == 11
d = call("GET", f"/api/flows/{q(LAB)}")
boxes = [n for n in d["nodes"] if n["id"].startswith("b_v2w3_dig_") or n["id"] in ("b_v2w3_quote", "b_v2w3_write")]
assert len(boxes) == 13, len(boxes)
todo = []
for n in boxes:
    ex = n["executor"]
    have = ex["form"]["rules"]["sha256"]
    cat = n["id"].split("dig_", 1)[1] if "dig_" in n["id"] else None
    md_ok = cat is None or ex["agents_md"] == manuals[cat]
    if have == new_sha and md_ok:
        print(f"  {n['label']:30} ลงแล้ว")
        continue
    assert have in (new_sha, old_sha), f"{n['label']}: กติกาในแล็บ {have[:10]} ไม่ใช่รุ่นที่รู้จัก ไม่ทับ"
    todo.append((n, cat))
    print(f"  {n['label']:30} กติกา {have[:10]} → {new_sha[:10]}" + (f" · คู่มือ {cat} {len(ex['agents_md']):,} → {len(manuals[cat]):,} ตัวอักษร" if cat else ""))
if not todo:
    sys.exit("ไม่มีอะไรต้องลง")
if not GO:
    sys.exit(f"\nดูอย่างเดียว ไม่ได้เขียนอะไร ({len(todo)} กล่องจะเปลี่ยน · ใส่ --go เพื่อลงจริง)")
call("PUT", f"/api/blobs/{new_sha}", raw=rules, ctype="application/octet-stream")
ref = {"name": RULES, "sha256": new_sha, "size": len(rules)}
ids = sorted({n["executor"]["agent"]["id"] for n, _ in todo})
lib = {a["id"]: a for a in call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": ids})["agents"]}
newex = {}
for aid in ids:
    cur = lib[aid]
    nd = json.loads(json.dumps(cur["def"]))
    nd["form"]["rules"] = ref
    cats = {c for n, c in todo if n["executor"]["agent"]["id"] == aid}
    assert len(cats) == 1, (aid, cats)
    cat = cats.pop()
    if cat:
        nd["agents_md"] = manuals[cat]
    got = call("PUT", f"/api/flows/{q(LAB)}/agents/{aid}", {"def": nd, "base": cur["rev"]})
    ag = got.get("agent", got)
    newex[aid] = {**nd, "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}
    print("Agent ขึ้นรุ่น:", ag["name"], ag["rev"][:10])
d = call("GET", f"/api/flows/{q(LAB)}")  # อ่านใหม่ก่อนเขียน
for n in d["nodes"]:
    if n.get("executor", {}).get("agent", {}).get("id") in newex and (n["id"].startswith("b_v2w3_dig_") or n["id"] in ("b_v2w3_quote", "b_v2w3_write")):
        n["executor"] = newex[n["executor"]["agent"]["id"]]
call("PUT", f"/api/flows/{q(LAB)}", d)
d = call("GET", f"/api/flows/{q(LAB)}")
wrong = [n["label"] for n in d["nodes"] if (n["id"].startswith("b_v2w3_dig_") or n["id"] in ("b_v2w3_quote", "b_v2w3_write"))
         and n["executor"]["form"]["rules"]["sha256"] != new_sha]
assert not wrong, wrong
print(f"ลงแล้ว: กติกา {new_sha[:10]} ทั้ง 13 กล่อง" + (" (คืนรุ่นก่อนบัญชีเว็บ)" if BACK else ""))
