"""python แล็บ.py เตรียม | รัน | เฝ้า | ดู · 5.3 ฉบับล่าสุด + คู่มือใหม่ → 5.3ข ใน แล็บซ่อมกิ่ง เฝ้า 3 (เครื่องนี้เท่านั้น)"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request  # noqa: E401
from pathlib import Path
import gridfs, pymongo  # noqa: E401
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
W, L4 = H.parent, H.parents[1] / "แล็บ4_กล่องซ่อม/ใหม่"
API, LAB, ME, STOP = "http://127.0.0.1:8790", "แล็บซ่อมกิ่ง เฝ้า 3", "w_dfda652ba408494a9e69", 260_000
Q = urllib.parse.quote(LAB)
M = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
D, FS = M[M.anvil.factory_dbs.find_one({"name": LAB})["db"]], gridfs.GridFSBucket(M.anvil, bucket_name="blobs")
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
tok = lambda j: int((j.get("metrics") or {}).get("tokens") or 0) + int((j.get("wasted") or {}).get("tokens") or 0)  # noqa: E731
BOX = {"b_v2w3_53": ("53", W / "กล่อง/ใหม่/53.AGENTS.md"), "b_lab_53k": ("53ข", L4 / "53ข.AGENTS.md")}
JOBS = {f"{k} สำรอง": (c, W / f"กล่อง/งานปลอม/สำรอง{k}-1-แตก") for k, c in (("SET", "471a880b57"), ("OpenAI", "7b46369d8f"), ("ไข่ไก่", "fd3bc9c100"))}


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        return json.loads(urllib.request.urlopen(r, timeout=180).read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:900]}")


def up(b):
    call("PUT", f"/api/blobs/{sha(b)}", raw=b)
    return {"sha256": sha(b), "size": len(b)}


power = lambda on: print("เปิด" if on else "ปิด", call("POST", f"/api/projects/{Q}/power", {"on": on}), flush=True)  # noqa: E731
nodes = lambda: {n["id"]: n for n in call("GET", f"/api/flows/{Q}")["nodes"]}  # noqa: E731


def fresh_boxes() -> bool:
    g = nodes()
    return all(g[i]["executor"]["form"]["rules"]["sha256"] == sha((L4 / f"{k}.rules.py").read_bytes()) and g[i]["executor"]["agents_md"].strip() == a.read_text(encoding="utf-8").strip() for i, (k, a) in BOX.items())


def piece(code, src):
    if (src / "_form_result.json").exists():  # ชิ้น "ยังโต" ที่ Luna แตกไว้จริงใน ลองแตก
        files = {}
        for x in json.loads((src / "_form_result.json").read_text(encoding="utf-8"))["files"]:
            files[x["name"].split("/", 1)[1]] = x["text"].encode() if "text" in x else json.dumps(x["json"], ensure_ascii=False).encode() if "json" in x else (src / x["from"]).read_bytes()
    else:
        files = {p.relative_to(src).as_posix().removeprefix(code + "/"): p.read_bytes() for p in src.rglob("*") if p.is_file()}
    return {"items": [{"name": n, **up(t)} for n, t in sorted(files.items())], "data": {"folder": code}}


mode = sys.argv[1]
if mode == "เตรียม":
    for i, (k, guide) in BOX.items():
        ag = nodes()[i]["executor"]["agent"]["id"]
        a = call("POST", f"/api/flows/{Q}/agents/full", {"ids": [ag]})["agents"][0]
        r = (L4 / f"{k}.rules.py").read_bytes()
        assert "งานดิบ" not in r.decode("utf-8")
        call("PUT", f"/api/flows/{Q}/agents/{ag}", {"base": a["rev"], "def": {**a["def"], "agents_md": guide.read_text(encoding="utf-8"), "form": {**a["def"]["form"], "rules": {"name": a["def"]["form"]["rules"]["name"], **up(r)}}}})
    if not fresh_boxes():  # แล็บไม่ได้เปิดให้ทีม จึงไม่มีห้องผังสด: เขียนฉบับใหม่ของ Agent ลงผังเอง
        d = call("GET", f"/api/flows/{Q}")
        for n in d["nodes"]:
            if n["id"] in BOX:
                a = call("POST", f"/api/flows/{Q}/agents/full", {"ids": [n["executor"]["agent"]["id"]]})["agents"][0]
                n["executor"] = {**n["executor"], **a["def"], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}
        call("PUT", f"/api/flows/{Q}", d)
    print("กล่องแล็บเป็นฉบับล่าสุด", fresh_boxes())
elif mode == "รัน":
    assert fresh_boxes(), "กล่องแล็บไม่ใช่ฉบับล่าสุด"
    W_ = call("GET", f"/api/flows/{Q}/inbox")["waiting"]
    assert not W_ or W_ == {"t_lab_in": len(JOBS)}, f"ช่องรับมีของอื่นรออยู่ {W_}"
    P = [piece(*v) for v in JOBS.values()]
    W_ or print([len(p["items"]) for p in P], call("POST", f"/api/flows/{Q}/inbox/import", {"inbox": "t_lab_in", "pieces": P, "label": "ลองเจาะกิ่งสำรอง 16 ธ.ค."}))
    power(True)
    try:
        r = call("POST", "/api/runs", {"flow": LAB, "range": {"boxes": list(BOX), "label": "ลองเจาะกิ่งสำรอง"}, "take": "first", "ai": {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}, "workers": [ME], "max_attempts": 2,
                                       "limits": {"at_once": 2, "feed": {"n": len(JOBS)}, "stop": {"tokens": STOP}, "how": "finish"}})
    except SystemExit:
        power(False)
        raise
    (H / "run.txt").write_text(r["run_id"], encoding="utf-8")
    time.sleep(6)
    print("▶", r["run_id"], [(j["box"], j["status"]) for j in D.jobs.find({"run_id": r["run_id"]})])
elif mode == "เฝ้า":
    rids, seen, calm, js = (H / "run.txt").read_text(encoding="utf-8").split(), {}, 0, []
    while True:
        js = list(D.jobs.find({"run_id": {"$in": rids}}).sort("created_at", 1))
        for j in js:
            k = (j["status"], j["attempt"], tok(j))
            if seen.get(j["_id"]) != k:
                seen[j["_id"]] = k
                print(time.strftime("%H:%M:%S"), j["box"], *k, "รวม", f"{sum(map(tok, js)):,}", str(j.get("error") or "")[:300], flush=True)
        calm = calm + 1 if js and all(j["status"] in ("DONE", "FAILED", "DEAD", "CANCELLED") for j in js) else 0
        if calm >= 5:
            break
        if sum(map(tok, js)) >= STOP:
            print("ถึงเส้นหยุด", [call("POST", f"/api/runs/{x}/stop", {"how": "finish"}) for x in rids], flush=True)
        time.sleep(6)
    print("จบ · token", f"{sum(map(tok, js)):,}", flush=True)
    power(False)
elif mode == "ดู":
    rids = (H / "run.txt").read_text(encoding="utf-8").split()
    for p in D.packets.find({"run_id": {"$in": rids}, "origin.box": {"$in": list(BOX)}}).sort("created_at", 1):
        name = next((n for n, v in JOBS.items() if v[0] == p["data"]["folder"]), "?")
        o = H / "ผล" / f"{name}-{p['origin']['box'][-3:]}"
        for i in p["items"]:
            t = o / i["name"]
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(FS.open_download_stream_by_name(i["sha256"]).read())
        if p["origin"]["box"] != "b_lab_53k":
            continue
        d = json.loads((o / f"_ข้อเท็จจริงกิ่ง-{p['data']['folder']}.json").read_text(encoding="utf-8"))
        print("\n########", name)
        for x in d["กิ่ง"]:
            print("##", x["รหัส"], x["ผล"], "|", x["คำถาม"], "\n   สั้น:", x["คำตอบสั้น"][:500], "\n   ขาด:", x["ช่องว่าง"][:400])
        for f in d["ข้อเท็จจริง"]:
            print("  ", f["รหัส"], f["ตรวจคำยก"], "|", f["ข้อความ"], "\n       “" + f["คำยก"][:260] + "”\n       ", d["แหล่ง"][f["แหล่ง"]]["url"][:140])
        print("   พัก:", [(h["รหัส"], h["ข้อความ"][:130], h["เหตุ"][:160]) for h in d.get("พบแต่ตรวจไม่ได้", [])], "\n   ปรับ:", [x[:170] for x in d.get("โปรแกรมปรับให้") or []], "\n   ดึงไม่ได้:", [(x["url"][:90], x["เหตุ"][:80]) for x in d.get("ดึงไม่ได้") or []])
