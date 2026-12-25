"""สอบ 4.1ข รุ่น 2.10 ในโรงงานแล็บ "แล็บ 4.1ข รุ่น 2.8" · ไม่แตะโรงงานจริง (อ่าน Note เทรนด์อย่างเดียว)
  สอบ.py ล็อก | เตรียม | รัน <ชุด> <รหัส,รหัส…> | นับ <ชุด>"""
import hashlib, json, re, sys, time, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent; G = H.parent
sys.argv, av = [sys.argv[0], "-"], sys.argv
src = (G.parent / "รุ่น3.0_ผังที่ปรึกษา/สอบ12/สอบ29.py").read_text(encoding="utf-8"); exec(src[:src.index("mode, GO =")])  # ตัวต่อ API ชุดเดียวกับรอบก่อน
H = Path(av[0]).resolve().parent
BOXD = G / "เฝ้า1/4.1ข News Value"; N = "4.1ข News Value รุ่น 2.10 (สอบ 14 ธ.ค.)"; J = lambda p: json.loads(p.read_text(encoding="utf-8")); sha = lambda b: hashlib.sha256(b).hexdigest()
files = {n: (BOXD / n).read_bytes() for n in ("ด่านประตู.schema.json", "ด่านประตู.rules.py")}; md = (BOXD / "AGENTS.md").read_text(encoding="utf-8")
fp = {"AGENTS.md": sha(md.encode()), **{n: sha(b) for n, b in files.items()}}
def put(b): s = sha(b); urllib.request.urlopen(urllib.request.Request(f"{API}/api/blobs/{s}", method="PUT", data=b, headers={"Content-Type": "application/octet-stream"}), timeout=60).read(); return s
def note(f): return next(x for x in call("GET", f"/api/flows/{q(f)}/notes")["notes"] if x["name"] == "ลำดับเทรนด์")
same29 = lambda a, b: a["agents_md"] == b["agents_md"] and all(a["form"][k]["sha256"] == b["form"][k]["sha256"] for k in ("schema", "rules"))
cmd = av[1]; LDB = DB(LAB)
if cmd == "ล็อก":
    if (H / "ล็อก.json").exists(): sys.exit("ล็อกแล้ว")
    X = J(H / "ชุดสอบ.json")
    (H / "ล็อก.json").write_text(json.dumps({"เวลา": time.strftime("%Y-%m-%d %H:%M"), "ไฟล์กล่อง": fp, "เฉลย": {c: [v["เฉลย"], v["กลุ่ม"], v["หัว"]] for c, v in X.items()},
      "นับ": "เปิด = คิวก หรือ คิวข · คิวรอ = ไม่ผ่านด่าน นับเป็นทิ้ง", "ผ่าน": "บริการล่ม เปิดถูก ≥4/5 · คล้ายบริการล่ม เปิดผิด ≤1/5 · ของเดิม 7/7 · 2% ถูก 2/2 · ถามซ้ำไม่พลิก 2/2",
      "ถามซ้ำ": ["038c0e8079", "8fbb6e63ad"], "โทเคน": "21 งาน ประมาณ 567,000 · ชุดละ 6 · เกิน 30% ของประมาณสะสม = หยุด"}, ensure_ascii=False, indent=1), encoding="utf-8"); print("ล็อก", fp)
elif cmd == "เตรียม":
    assert J(H / "ล็อก.json")["ไฟล์กล่อง"] == fp, "ไฟล์กล่องเปลี่ยนหลังล็อก"
    for b in files.values(): put(b)
    ref = {n: {"name": n, "sha256": sha(b), "size": len(b)} for n, b in files.items()}
    adef = {"type": "agent", "provider": "codex", "agents_md": md, "extras": [], "answer": "form", "internet": False, "form": {"schema": ref["ด่านประตู.schema.json"], "rules": ref["ด่านประตู.rules.py"]}}
    ag = call("POST", f"/api/flows/{q(LAB)}/agents", {"name": N, "category": "", "total": 1, "def": adef}); ag = ag.get("agent", ag); d = flow(LAB)
    box(d).update({"label": "4.1ข News Value รุ่น 2.10 (สอบ)", "detail": "บริการล่มหรือข้อมูลรั่ว + เกณฑ์ 2%", "executor": {**adef, "agent": {k: ag[k] for k in ("id", "name", "rev")}}})
    call("PUT", f"/api/flows/{q(LAB)}", d); e = box(flow(LAB))["executor"]
    real, lab = note(REAL), note(LAB); call("PUT", f"/api/flows/{q(LAB)}/notes/{lab['id']}", {"text": real["text"]})
    print("กล่องแล็บตรงกับไฟล์", e["agents_md"] == md and {k: v["sha256"] for k, v in e["form"].items()} == {"schema": fp["ด่านประตู.schema.json"], "rules": fp["ด่านประตู.rules.py"]},
          "· Note ตรงโรงงานจริง", note(LAB)["text"] == real["text"], "· ตรวจผัง", call("POST", "/api/compile", flow(LAB)).get("ok"))
elif cmd == "รัน":
    name, ids = av[2], av[3].split(","); X = J(H / "ชุดสอบ.json"); pcs = []
    if (H / f"run_{name}.txt").exists(): sys.exit("รันไปแล้ว")
    if "--29" in av: assert same29(box(flow(REAL))["executor"], box(flow(LAB))["executor"])  # วินิจฉัย: ถามตัวเดิม 2.9
    else: assert box(flow(LAB))["executor"]["form"]["rules"]["sha256"] == fp["ด่านประตู.rules.py"]
    for c in ids:
        t = X[c]["ใบ"]; u = re.search(r"^- ลิงก์ต้นทาง:\s*<?(\S+?)>?\s*$", t, re.M).group(1); assert sha(u.encode())[:10] == c
        its = {f"ใบข่าว-{c}.md": t.encode(), f"_ป้ายข่าว-{c}.json": json.dumps({"ข่าว": c, "title": X[c]["หัว"], "เรื่องโดยย่อ": X[c]["หัว"], "เหตุการณ์ในข่าว": []}, ensure_ascii=False).encode()}
        pcs.append({"items": [{"name": n, "sha256": put(b), "size": len(b)} for n, b in its.items()], "data": {"folder": c, "values": {"url": u, "title": X[c]["หัว"]}}})
    if call("GET", f"/api/flows/{q(LAB)}/inbox")["waiting"]: sys.exit("ช่องรับแล็บมีของรอ")
    call("POST", f"/api/flows/{q(LAB)}/inbox/import", {"inbox": IN, "pieces": pcs, "label": f"สอบ 2.10 {name}"})
    r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA}); (H / f"run_{name}.txt").write_text(r["run_id"]); print(r["run_id"], len(pcs))
if cmd in ("รัน", "นับ"):
    name = av[2]; rid = (H / f"run_{name}.txt").read_text().strip(); db = LDB; t0 = time.time()
    while time.time() - t0 < 560:
        js = list(db.jobs.find({"run_id": rid}))
        if js and all(j["status"] in ("DONE", "FAILED", "PARKED", "CANCELLED", "DEAD") for j in js) and (cmd == "นับ" or len(js) >= len(ids)): break
        time.sleep(5)
    K = J(H / "ล็อก.json")["เฉลย"]; out = {}
    for p in db.packets.find({"run_id": rid, "origin.box": BOX}):
        it = next((i for i in p["items"] if i["name"].split("/")[-1].startswith("_คัดข่าว-")), None)
        if it: r = json.loads(blob(it["sha256"])); out[r["ข่าว"]] = r
    tok = sum(int((j.get("metrics") or {}).get("tokens") or 0) for j in js)
    (H / f"ผล_{name}.json").write_text(json.dumps({"run": rid, "tokens": tok, "ผล": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(name, dict(Counter(j["status"] for j in js)), f"{tok:,}")
    for c, r in out.items():
        g = "เปิด" if r["บัตรคิว"] in ("คิวก", "คิวข") else "ทิ้ง"; po = r["นโยบาย"]
        print("✓" if g == K[c][0] else "✗", c, r["บัตรคิว"], "| เฉลย", K[c][0], K[c][1], "|", K[c][2][:45], "|", po["ชนิด"][:22], "|", po.get("เหตุกับผู้ใช้", {}).get("เกิดอะไร"), "/", po.get("เหตุกับผู้ใช้", {}).get("ผู้ใช้คือใคร"), "|", r["เหตุผลบัตรคิว"][:130])
