"""python รัน.py รัน | เฝ้า | ตรวจ · ข่าว TRUE 6.1 → 6.2 ใน แล็บซ่อมกิ่ง เฝ้า 3 (คุณTop "เปิดแล้วรัน" 15 ธ.ค. 2569) · อัปกล่องด้วย ขั้น4/โรงงาน.py สร้าง"""
import json, sys, time  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
mode, sys.argv = sys.argv[1], ["x"]
sys.path.insert(0, str(H.parent / "ขั้น4"))
import โรงงาน as O  # noqa: E402
C, SRC = "95dffecc72", H.parent / "ขั้น5_ขึ้นDev/ผล/p_v2w3_56_out"
jobs = lambda: list(O.db().jobs.find({"run_id": (H / "run.txt").read_text(encoding="utf-8").strip()}).sort("created_at", 1))  # noqa: E731
power = lambda on: print("เปิด" if on else "ปิด", O.call("POST", f"/api/projects/{O.urllib.parse.quote(O.LAB)}/power", {"on": on}), flush=True)  # noqa: E731
if mode == "รัน":
    assert not (H / "run.txt").exists(), "รันไปแล้ว"
    flow = {n["id"]: n for n in O.call("GET", O.F)["nodes"]}
    for b, f in (("b_v2w3_61", "61"), ("b_v2w3_62", "62")):  # 15 ธ.ค. 20:28 Server หลุดตอนอัป แล้วรอบแรกวิ่งด้วยกล่องเก่า
        e, new = flow[b]["executor"], H.parent / "ใหม่"
        assert e["form"]["rules"]["sha256"] == O.sha((new / f"{f}.rules.py").read_bytes()) and e["agents_md"].strip() == (new / f"{f}.AGENTS.md").read_text(encoding="utf-8").strip(), f"{b} ในแล็บไม่ใช่ฉบับล่าสุด ไม่รัน"
    print("กล่องในแล็บตรงกับฉบับล่าสุด")
    assert not O.call("GET", O.F + "/inbox")["waiting"], "ช่องรับมีของรออยู่"
    items = [O.up(p.relative_to(SRC).as_posix(), p.read_bytes()) for p in sorted(SRC.rglob("*")) if p.is_file()]
    power(True)
    print(len(items), "ไฟล์", O.call("POST", O.F + "/inbox/import", {"inbox": "t_qc_in", "pieces": [{"items": items, "data": {"folder": C}}], "label": "TRUE หลังแก้ 5 จุด"}))
    r = O.call("POST", "/api/runs", {"flow": O.LAB, "inbox": True, "ai": O.LUNA, "workers": [O.ME], "max_attempts": 2, "limits": {"at_once": 1, "feed": {"all": True}, "stop": {"tokens": 130_000}, "how": "finish"}})
    (H / "run.txt").write_text(r["run_id"], encoding="utf-8")
    print("▶", r["run_id"])
elif mode == "เฝ้า":
    seen, calm = {}, 0
    while calm < 4:
        js = jobs()
        for j in js:
            k = (j["status"], j["attempt"], O.tok(j))
            if seen.get(j["_id"]) != k:
                seen[j["_id"]] = k
                print(time.strftime("%H:%M:%S"), j["box"], *k, str(j.get("error") or "")[:400], flush=True)
        held = (O.db().runs.find_one({"_id": (H / "run.txt").read_text(encoding="utf-8").strip()}) or {}).get("held") and not any(j["status"] == "CLAIMED" for j in js)
        calm = calm + 1 if js and (held or all(j["status"] in ("DONE", "FAILED", "DEAD", "CANCELLED") for j in js)) else 0
        time.sleep(5)
    print("จบ · token", f"{sum(map(O.tok, js)):,}")
    power(False)
else:
    fs = O.gridfs.GridFSBucket(O.mongo["anvil"], bucket_name="blobs")
    fin = {}
    for j in jobs():
        print(j["box"], j["status"], "ครั้งที่", j["attempt"], f"{O.tok(j):,}", "ล็อก", (j.get("ai_lock") or {}).get("model"))
        for p in O.db().packets.find({"origin.job": j["_id"], "sink": {"$ne": True}}):
            for i in p["items"]:
                t = H / "ผล" / p["origin"]["port"] / i["name"]
                t.parent.mkdir(parents=True, exist_ok=True)
                t.write_bytes(fs.open_download_stream_by_name(i["sha256"]).read())
                fin.setdefault(p["origin"]["port"], {})[i["name"]] = t.read_text(encoding="utf-8-sig", errors="replace")
    qc, out = json.loads(fin["p_v2w3_61_out"][f"ก่อนตรวจ/_QC-{C}.json.เดิม"]), fin["p_v2w3_62_out"]
    seen = {n: O.flat(t) for n, t in out.items() if n.endswith((".md", ".json", ".txt")) and not n.startswith(("ต้นฉบับ/", "ข้อเสนอเดิม/"))}
    md = out[f"ผลคัดหลักฐาน-{C}.md"]
    for k, q in qc.items():
        bad = [n for n, t in seen.items() if O.flat(q["เดิม"]) in t] if q["ตัดสิน"] in ("ระงับ", "ตัดท้าย") else []
        same = q["ตัดสิน"] == "ระงับ" or O.flat(f"**{k}** {q['ประโยค']}") in O.flat(md)
        print(f"  {k:5}{q['ตัดสิน']} {'' if same else '✗ ไม่ตรงตัว'} {'✗ ยังอยู่ใน ' + str(bad) if bad else ''} {q['ประโยค'][:100] or q['เดิม'][:100]}" + (f"\n        เหตุ: {q['เหตุ'][:260]}" if q["เหตุ"] else ""))
    print("A+ ในใบ", "A+" in md, "· 100,000", "100,000" in md)
    print(md[:md.index("## ไฟล์ในแพ็ก")])
