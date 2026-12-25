"""แล็บเล็กลอง 4.1ข รุ่น 2.8 กับข้อความจริง (12 ธ.ค. 2569 · คุณTop "ลอง 23 ข่าว (~0.4 ล้าน)" · แผน work/แผนย้ายขึ้นของจริง_12ธค.md ขั้น 2)

  python แล็บ4.1ข.py สร้าง [--go]   ก๊อป "แล็บผัง เฝ้า 1" (แล็บ ไม่ใช่ของจริง) → "แล็บ 4.1ข รุ่น 2.8" แล้วตัดเหลือกล่อง 4.1ข กล่องเดียว
      ช่องรับ → 4.1ข รุ่น 2.8 → คิวก คิวข คิวรอ ไป 📥 ผ่าน · ทิ้ง ไป 📥 4.3 · พักงาน ไป 📥 4.4 · ไม่มีเกตส่ง ไม่มีถังจำ
      Note ลำดับเทรนด์ = ฉบับเดียวกับแล็บเฝ้า 1 ตอนนี้ · ผลคัดข่าว v2 = หัวกระดาษ · Agent ใหม่จาก ../ใหม่/4.1ข News Value/
  python แล็บ4.1ข.py รัน [--go]     นำเข้าชิ้นที่ 4.1ก ส่งให้ 4.1ข จริง (ฐานข้อมูลแล็บเฝ้า 1 · อ่านอย่างเดียว) 23 ข่าว แล้ว ▶ Luna high
      13 ข่าวจากรอบชุด 1 + 10 ข่าวจากรอบ v27-3 ของชุด 147 (รายชื่อใน คาดผล_13ข่าว.json ที่ล็อกก่อนรัน)
  python แล็บ4.1ข.py นับ            เทียบบัตรคิวกับที่คาดไว้ + token
รัน: cd work/เฝ้า1_ด่านประตู_6ธค/รุ่น2.8 && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe แล็บ4.1ข.py …
"""
import gzip
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
W1 = H.parent
BOXF = W1 / "ใหม่" / "4.1ข News Value"
API = "http://127.0.0.1:8790"
SRC, LAB = "แล็บผัง เฝ้า 1", "แล็บ 4.1ข รุ่น 2.8"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล", "โรงงานอัพขึ้นเว็บ", "เฝ้า 3.1 ต้นไม้"}
BOX, BOX_IN, CUT, PARK = "b_v2w1_41b", "p_v2w1_41b_in", "t_v2w1_cut", "t_v2w1_park"
IN, PASS = "t_m28_in", "t_m28_pass"
AGENT_NAME = "4.1ข News Value รุ่น 2.8 (แล็บเล็ก)"
SCHEMA, RULES = "ด่านประตู.schema.json", "ด่านประตู.rules.py"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def flow(name):
    d = call("GET", f"/api/flows/{q(name)}")
    return d.get("flow", d)


mode = sys.argv[1] if len(sys.argv) > 1 else ""
GO = "--go" in sys.argv

if mode == "สร้าง":
    have = {p["name"] for p in call("GET", "/api/projects").get("projects", [])}
    blobs = {n: (BOXF / n).read_bytes() for n in (SCHEMA, RULES)}
    md = (BOXF / "AGENTS.md").read_text(encoding="utf-8")
    print("แล็บมีอยู่แล้ว" if LAB in have else f"จะก๊อป {SRC} → {LAB}", "· ไฟล์", {n: sha(b)[:10] for n, b in blobs.items()}, "· คู่มือ", sha(md.encode())[:10])
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    if LAB not in have:
        print("ก๊อป", call("POST", "/api/projects", {"name": LAB, "copy_from": SRC}))
    d = flow(LAB)
    N = {n["id"]: n for n in d["nodes"]}
    assert BOX in N and CUT in N and PARK in N, "ผังที่ก๊อปมาไม่มีกล่อง 4.1ข หรือที่พัก"
    keep = {BOX, CUT, PARK}
    d["nodes"] = [n for n in d["nodes"] if n["id"] in keep]
    for n in d["nodes"]:
        n["parent"] = None
    x, y = N[BOX].get("x", 0), N[BOX].get("y", 0)
    d["nodes"] += [
        {"id": IN, "kind": "gate", "parent": None, "label": "รับ · ชิ้นจาก 4.1ก (แล็บเล็ก)", "detail": "ชิ้นที่ 4.1ก ติดป้ายส่งให้ 4.1ข จริงในแล็บเฝ้า 1 นำเข้าด้วยสคริปต์",
         "x": x - 400, "y": y, "inputs": [], "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "receive", "autostart": False}},
        {"id": PASS, "kind": "gate", "parent": None, "label": "ผ่าน · คิวก คิวข คิวรอ", "detail": "ข่าวที่ได้บัตรคิว (แล็บเล็ก · ไม่ไปไหนต่อ)",
         "x": x + 400, "y": y - 150, "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "store", "open": False}}]
    pipe = lambda i, a, ap, b, bp: {"id": i, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}  # noqa: E731
    d["edges"] = [pipe("e_m28_in", IN, "out", BOX, BOX_IN), pipe("e_m28_a", BOX, "p_nv_a", PASS, "in"), pipe("e_m28_b", BOX, "p_nv_b", PASS, "in"),
                  pipe("e_m28_w", BOX, "p_nv_w", PASS, "in"), pipe("e_m28_cut", BOX, "p_nv_cut", CUT, "in"), pipe("e_m28_park", BOX, "p_nv_park", PARK, "in")]
    # Note: ตัวก๊อปของ ANVIL ไม่ก๊อป Note · สร้างชื่อเดียวกันในแล็บเล็ก แล้วผูกรหัสใหม่
    src_notes = {n["id"]: n for n in call("GET", f"/api/flows/{q(SRC)}/notes")["notes"]}
    mine = {n["name"]: n for n in call("GET", f"/api/flows/{q(LAB)}/notes")["notes"]}
    head_only = lambda t: "\n".join(ln for ln in t.splitlines() if not ln.startswith("- ")).rstrip() + "\n"  # noqa: E731
    new_refs = []
    for ref in N[BOX].get("notes") or []:
        s = src_notes[ref["id"]]
        text = s["text"] if s["name"] == "ลำดับเทรนด์" else head_only(s["text"])
        if s["name"] in mine:
            call("PUT", f"/api/flows/{q(LAB)}/notes/{mine[s['name']]['id']}", {"text": text})
            nid = mine[s["name"]]["id"]
        else:
            r = call("POST", f"/api/flows/{q(LAB)}/notes", {"name": s["name"], "text": text})
            nid = r.get("note", r)["id"]
        new_refs.append({**ref, "id": nid})
        print("Note", s["name"], nid, ref.get("mode"))
    N[BOX]["notes"] = new_refs
    for n, b in blobs.items():
        call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
    ref = {n: {"name": n, "sha256": sha(b), "size": len(b)} for n, b in blobs.items()}
    adef = {"type": "agent", "provider": "codex", "agents_md": md, "extras": [], "answer": "form", "internet": False,
            "form": {"schema": ref[SCHEMA], "rules": ref[RULES]}}
    lib = {a["name"]: a for a in call("GET", f"/api/flows/{q(LAB)}/agents")["agents"]}
    if AGENT_NAME in lib:
        cur = call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": [lib[AGENT_NAME]["id"]]})["agents"][0]
        ag = call("PUT", f"/api/flows/{q(LAB)}/agents/{cur['id']}", {"def": adef, "base": cur["rev"]})
    else:
        ag = call("POST", f"/api/flows/{q(LAB)}/agents", {"name": AGENT_NAME, "category": "", "total": 1, "def": adef})
    ag = ag.get("agent", ag)
    N[BOX].update({"label": "4.1ข News Value รุ่น 2.8", "detail": "รุ่น 2.8 (ทาง ก): เรื่องหลัก + ชนิดตามนโยบาย · โปรแกรมเทียบนโยบายเอง · แล็บเล็กลองกับข้อความจริง",
                   "executor": {**adef, "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}})
    d["name"] = LAB
    call("PUT", f"/api/flows/{q(LAB)}", d)
    d = flow(LAB)
    sends = [n for n in d["nodes"] if (n.get("gate") or {}).get("type") == "send"]
    chk = call("POST", "/api/compile", d)
    print(LAB, len(d["nodes"]), "กล่อง/เกต ·", len(d["edges"]), "ท่อ · เกตส่ง", len(sends), "· ตรวจผัง ok =", chk.get("ok"),
          [i.get("message", "")[:120] for i in chk.get("issues", []) if i.get("level") == "error"])
    if sends:
        sys.exit("หยุด: แล็บเล็กต้องไม่มีเกตส่ง")

elif mode == "รัน":
    exp = J(H / "คาดผล_13ข่าว.json")
    want13 = [x["รหัส"] for x in exp["ข่าว"]]
    want10 = [x["รหัส"] for x in exp["ข่าวเช็กไม่แย่ลง_ชุด147"]["ข่าว"]]
    r1 = (W1.parent / "เฝ้า3_ต้นไม้_8ธค" / "พิสูจน์ข่าวใหม่" / "ชุด1" / "เฝ้า1" / "run.txt").read_text(encoding="utf-8").strip()
    r147 = (W1 / "แล็บ" / "ชุด147" / "รอบv27-3" / "run.txt").read_text(encoding="utf-8").strip().split()[0]
    c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
    db = c[c["anvil"].factory_dbs.find_one({"name": SRC})["db"]]
    pieces = []
    for rid, ids in ((r1, want13), (r147, want10)):
        got = {}
        for p in db.packets.find({"run_id": rid, "origin.box": "b_v2w1_41", "origin.port": "p_v2w1_41_tag", "data.folder": {"$in": ids}}):
            got.setdefault(p["data"]["folder"], p)
        missing = [k for k in ids if k not in got]
        if missing:
            sys.exit(f"หาชิ้นจาก 4.1ก ไม่เจอ: {missing}")
        pieces += [{"items": [{"name": i["name"], "sha256": i["sha256"], "size": i["size"]} for i in got[k]["items"]], "data": got[k]["data"]} for k in ids]
    d = flow(LAB)
    if any((n.get("gate") or {}).get("type") == "send" for n in d["nodes"]):
        sys.exit("หยุด: แล็บเล็กมีเกตส่ง")
    if call("GET", f"/api/flows/{q(LAB)}/inbox")["waiting"]:
        sys.exit("หยุด: ช่องรับแล็บเล็กมีของรออยู่")
    if (H / "run.txt").exists():
        sys.exit(f"รันไปแล้ว ({(H / 'run.txt').read_text(encoding='utf-8').strip()})")
    print(f"{len(pieces)} ชิ้น → {LAB}")
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    print("นำเข้า", call("POST", f"/api/flows/{q(LAB)}/inbox/import", {"inbox": IN, "pieces": pieces, "label": "ลอง 23 ข่าว"}))
    r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA})
    (H / "run.txt").write_text(str(r.get("run_id")), encoding="utf-8")
    print("▶", r.get("run_id"))

elif mode == "นับ":
    exp = J(H / "คาดผล_13ข่าว.json")
    rows = exp["ข่าว"] + exp["ข่าวเช็กไม่แย่ลง_ชุด147"]["ข่าว"]
    rid = (H / "run.txt").read_text(encoding="utf-8").strip()
    c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
    db = c[c["anvil"].factory_dbs.find_one({"name": LAB})["db"]]
    out = {}
    for p in db.packets.find({"run_id": rid, "origin.box": BOX}):
        it = next((i for i in p["items"] if i["name"].split("/")[-1].startswith("_คัดข่าว-")), None)
        if it:
            b = urllib.request.urlopen(f"{API}/api/blobs/{it['sha256']}", timeout=60).read()
            out[p["data"]["folder"]] = json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
    jobs = list(db.jobs.find({"run_id": rid}))
    tok = sum(int((j.get("metrics") or {}).get("tokens") or 0) for j in jobs)
    print(f"รอบ {rid} · งาน {len(jobs)} {dict(Counter(j['status'] for j in jobs))} · token {tok:,}")
    hit = 0
    print("| รหัส | ข่าว | คาด | ได้ | ชนิดที่ AI ตอบ · ขั้น | ตรง |\n|---|---|---|---|---|---|")
    for x in rows:
        rec = out.get(x["รหัส"])
        got = rec["บัตรคิว"] if rec else "ไม่มีผล"
        pol = rec.get("นโยบาย", {}) if rec else {}
        want = x["คาดบัตรคิว"]
        ok = (got in ("คิวก", "คิวข") and want.startswith("ก/ข")) or (got in ("ทิ้ง", "คิวรอ") and want.startswith("ทิ้ง"))
        hit += ok
        print(f"| {x['รหัส']} | {x['ข่าว'][:40]} | {want} | {got} | {pol.get('ชนิด', '')} · {pol.get('เรื่องหลัก', {}).get('ขั้น', '')} | {'✓' if ok else '✗'} |")
    print(f"\nตรงกับที่คาด {hit}/{len(rows)}")
    (H / "ผลลอง.json").write_text(json.dumps({"run": rid, "token": tok, "ผล": out}, ensure_ascii=False, indent=1), encoding="utf-8")
else:
    sys.exit(__doc__)
