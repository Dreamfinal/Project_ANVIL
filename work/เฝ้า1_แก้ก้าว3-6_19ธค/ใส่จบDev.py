"""ใส่ฉบับจบ (ก้าว 3 และ 6 + 1.1) ทับก้าว 1–5 ที่อยู่ใน "เฝ้า 1 เฝ้าคู่แข่ง Dev" · ไม่มีธง = ดูก่อน · --go = ใส่ · --คืน --go = กลับเป็นฉบับก้าว 1–5
(กลับถึงของเดิมก่อนวันนี้: สั่งตัวนี้ --คืน --go แล้วสั่ง ใส่Dev.py --คืน --go)"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; FAC = "เฝ้า 1 เฝ้าคู่แข่ง Dev"; assert FAC.endswith("Dev"); Q = urllib.parse.quote(FAC, safe=""); SAVE = H / "สำรอง_ก่อนจบ_Dev.json"; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BOX = {"b_all_p85y4w63d": ("1.1", H / "เดิม1.1"), "b_v2w1_41b": ("2.4", H / "ใหม่45/2.4"), "b_v2w1_41c": ("2.5", H / "ใหม่45/2.5")}; sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
DETAIL = {"b_v2w1_41b": "รุ่น 3.2 (19 ธ.ค.): กล่อง AI กล่องแรก ตัดสินก่อนจ่ายค่าติดป้าย · สำเนาของข่าวที่รับไปทำแล้ว → 2.9 ข่าวซ้ำ ไม่เรียก AI · AI ตอบข้อเท็จจริงของเหตุหลัก 14 ช่อง โปรแกรมตัดสิน · ตัวเลขเศรษฐกิจทิ้ง ยกเว้นสถิติสูงสุด/ต่ำสุดในรอบ 1 ปีขึ้นไป · ราคาต้องขยับเกิน: ดัชนี 2% ทอง 3% น้ำมัน คริปโต หุ้นใหญ่ 5% หุ้นอื่น 8% · ไม่บอกที่มา = ทิ้ง · คำตอบขัดกันตอนกำลังจะทิ้ง ถามซ้ำหนึ่งครั้ง ยังไม่ชัดให้ผ่าน · คิวก คิวข → 2.4 · คิวรอ กับทิ้ง → 2.8",
          "b_v2w1_41c": "รุ่น 5 (19 ธ.ค.): เทียบเหตุหลักของข่าวนี้กับข่าวที่รับไปทำแล้วใน 48 ชม. ที่ใกล้ที่สุด 12 ข่าว · AI ตอบ 5 ช่อง โปรแกรมตัดสิน: เหตุเดียวกันและเป็นแค่มุมใหม่ = ซ้ำ · เรื่องเดินหน้าจริง หรือไม่แน่ใจ = ผ่าน · ความจำ 4 แผ่น ดูบรรทัด \"สถานะความจำ\" ในแผ่นแรก · จดเฉพาะคิวก/คิวข · ทำทีละงาน"}


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=90).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")


sync = lambda ops=(), r=None: call("POST", f"/api/live/{Q}/sync", {"cid": "claude-final1", "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})  # noqa: E731
agent = lambda i: call("POST", f"/api/flows/{Q}/agents/full", {"ids": [i]})["agents"][0]  # noqa: E731
read = lambda d: {p.name: p.read_bytes() for p in d.iterdir() if p.suffix in (".py", ".json", ".md")}  # noqa: E731
used = lambda df: {**{x["name"]: x["sha256"] for x in (df.get("scripts") or []) + ([df["form"]["schema"], df["form"]["rules"]] if df.get("form") else [])}, **({"AGENTS.md": sha(df["agents_md"].replace("\r\n", "\n").strip().encode())} if df.get("agents_md") else {})}  # noqa: E731
want = lambda F: {n: sha(b.decode("utf-8").replace("\r\n", "\n").strip().encode()) if n == "AGENTS.md" else sha(b) for n, b in F.items()}  # noqa: E731
going = call("GET", f"/api/flows/{Q}/going")["runs"]; doc = sync()["doc"]; was = {n["id"]: n for n in doc["nodes"]}; aid = {b: was[b]["executor"]["agent"]["id"] for b in BOX}; have = {b: agent(i) for b, i in aid.items()}; bad = []
for b, (f, old) in BOX.items():
    u = used(have[b]["def"]); st = "จบ" if u == want(read(H / "จบ" / f)) else "ก้าว 1–5" if u == want(read(old)) else "ไม่รู้จัก"; print(was[b]["label"], "| ตอนนี้", st); bad += [b] if st == "ไม่รู้จัก" else []
NOTE = next(n for n in call("GET", f"/api/flows/{Q}/notes")["notes"] if n["name"] == "เว็บที่เปิด"); text = NOTE["text"].replace("กรุ๊ป 10 · เฝ้าคู่แข่ง รวมทุกเว็บ", "กรุ๊ป 1 · เฝ้าคู่แข่ง รวมทุกเว็บ").replace("(กล่อง 10.1)", "(กล่อง 1.1)")
print("รอบวิ่ง", len(going), "| Note เว็บที่เปิด แก้เลขกล่อง", text != NOTE["text"])
if not GO: sys.exit("ดูอย่างเดียว (--go เพื่อใส่)")
if going or (bad and not BACK): sys.exit(f"หยุด: รอบวิ่ง {len(going)} · ไฟล์ไม่รู้จัก {bad}")
if BACK:
    s = json.loads(SAVE.read_text(encoding="utf-8")); defs = {b: a["def"] for b, a in s["agents"].items()}; det = s["detail"]; text = s["note"]
else:
    if SAVE.exists(): sys.exit("มีไฟล์สำรองอยู่แล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({"agents": have, "detail": {b: was[b]["detail"] for b in DETAIL}, "note": NOTE["text"], "doc": doc}, ensure_ascii=False), encoding="utf-8"); defs, det = {}, DETAIL
    for b, (f, _) in BOX.items():
        F, df = read(H / "จบ" / f), json.loads(json.dumps(have[b]["def"]))
        if "AGENTS.md" in F: df["agents_md"] = F["AGENTS.md"].decode("utf-8")
        for x in (df.get("scripts") or []) + ([df["form"]["schema"], df["form"]["rules"]] if df.get("form") else []):
            raw = F[x["name"]]
            if sha(raw) != x["sha256"]: call("PUT", f"/api/blobs/{sha(raw)}", raw=raw); x.update(sha256=sha(raw), size=len(raw))
        defs[b] = df
for b, df in defs.items(): call("PUT", f"/api/flows/{Q}/agents/{aid[b]}", {"def": df, "base": agent(aid[b])["rev"]})
for _ in range(30):
    call("POST", f"/api/live/{Q}/flush", {}); now = {n["id"]: n for n in call("GET", f"/api/flows/{Q}")["nodes"]}; left = [b for b, df in defs.items() if used(now[b]["executor"]) != used(df)]
    if not left: break
    time.sleep(1)
if left: sys.exit(f"หยุด: ยังไม่ได้ของใหม่ {left} · ย้อนด้วย --คืน --go")
sync([{"k": "node", "id": b, "set": {"detail": d}} for b, d in det.items()], sync()); call("PUT", f"/api/flows/{Q}/notes/{NOTE['id']}", {"text": text}); call("POST", f"/api/live/{Q}/flush", {}); now = call("GET", f"/api/flows/{Q}"); n2 = {n["id"]: n for n in now["nodes"]}
print("กล่องอื่นไม่เปลี่ยน", all(n2[n["id"]] == n for n in doc["nodes"] if n["id"] not in BOX), "| ท่อไม่เปลี่ยน", now["edges"] == doc["edges"], "| ตรวจผัง", call("GET", f"/api/flows/{Q}/check")["counts"], "|", "ย้อนกลับแล้ว" if BACK else "ใส่แล้ว")
