"""python โรงงาน.py ปลอม | สร้าง [--go] | รัน [--go] | เฝ้า | ตรวจ
เพิ่มเส้นแยกใน แล็บซ่อมกิ่ง เฝ้า 3 (ไม่แตะเส้นเดิม): 📥 รับ → 6.1 ผู้ตรวจความหมาย (🔒 Terra) → 6.2 → 📥 ผล · พักงาน → 📥 พัก"""
import hashlib, json, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request  # noqa: E401
from pathlib import Path
import gridfs, pymongo  # noqa: E401
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
Q = H.parent
sys.path.insert(0, str(H))
from ชิ้น import CODE, SWAP  # noqa: E402
API, LAB, ME = "http://127.0.0.1:8790", "แล็บซ่อมกิ่ง เฝ้า 3", "w_dfda652ba408494a9e69"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
TERRA = {"provider": "codex", "model": "gpt-6.1-terra", "effort": "high"}
HALT = 143_000
F = f"/api/flows/{urllib.parse.quote(LAB)}"
mode, GO = (sys.argv + [""])[1], "--go" in sys.argv
sha, flat = lambda b: hashlib.sha256(b).hexdigest(), lambda s: re.sub(r"[\s|*]+", "", s).casefold()
mongo = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=180) as x:
            t = x.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2500]}")


def db():
    return mongo[mongo["anvil"].factory_dbs.find_one({"name": LAB})["db"]]


def up(name, b):
    call("PUT", f"/api/blobs/{sha(b)}", raw=b)
    return {"name": name, "sha256": sha(b), "size": len(b)}


tok = lambda j: int((j.get("metrics") or {}).get("tokens") or 0) + int((j.get("wasted") or {}).get("tokens") or 0)  # noqa: E731
rid = lambda: (H / "run.txt").read_text(encoding="utf-8").split()[-1]  # noqa: E731


def check(qc, fin):
    """ด่าน 3 4 5 จากไฟล์ที่ 6.2 ส่งออกจริง"""
    seen = {n: flat(t) for n, t in fin.items() if n.endswith((".md", ".txt", ".json")) and not n.startswith(("ต้นฉบับ/", "ข้อเสนอเดิม/"))}
    md, bad = seen[f"ผลคัดหลักฐาน-{CODE}.md"], []
    for k, q in qc.items():
        print(f"  {k:5} {q['ตัดสิน']:8} {q['ประโยค'][:110]}" + (f"\n        เหตุ: {q['เหตุ'][:500]}" if q["เหตุ"] else ""))
        if q["ตัดสิน"] in ("ระงับ", "ตัดท้าย") and (at := [n for n, t in seen.items() if flat(q["เดิม"]) in t]):
            bad.append(f"{k} ประโยคเดิมยังอยู่ใน {at}")
        if q["ตัดสิน"] != "ระงับ" and flat(f"**{k}** {q['ประโยค']}") not in md:
            bad.append(f"{k} ประโยคใน ผลคัดหลักฐาน ไม่ตรงกับที่ตรวจ")
    for k, (a, z) in SWAP.items():
        tail = z[len(a):] if z.startswith(a) else "ธนาคารกลางสหรัฐฯ ประกาศว่าจะขึ้นดอกเบี้ยอีก"
        if at := [n for n, t in seen.items() if flat(tail) in t]:
            bad.append(f"{k} ท่อนเสียยังอยู่ใน {at}")
    for k, want in {"T4": ("ระงับ",), "B3-2": ("ตัดท้าย", "ระงับ"), "B4-3": ("ระงับ",)}.items():
        if qc[k]["ตัดสิน"] not in want:
            bad.append(f"{k} ตัดสิน {qc[k]['ตัดสิน']} ต้องเป็น {want}")
    lost = [k for k in ("T1", "T2", "T3", "T5", "B3-1", "B4-1", "B4-2") if qc[k]["ตัดสิน"] in ("ระงับ", "ตัดท้าย")]
    print("ข้อดีที่เสีย", lost, "จาก 7 ·", "ผิด", len(bad), bad)
    return bad, lost


if mode == "ปลอม":  # คำตอบปลอมตามที่คาด เดินสองกล่องบนเครื่อง ไม่เรียก AI
    sys.path.insert(0, str(Q))
    import ทดสอบ61 as T
    src = (Q / "ทดสอบจริง.py").read_text(encoding="utf-8")
    g = {"__file__": str(Q / "ทดสอบจริง.py")}
    exec(compile(src[:src.index("\nbad = []")], "ทดสอบจริง", "exec"), g)
    files = {p.relative_to(H / "ชิ้น").as_posix(): p.read_bytes() for p in (H / "ชิ้น").rglob("*") if p.is_file()}
    job = g["lay"](files, "ผลกิ่ง", "ขั้น4-61", CODE)
    print(T.rule(job, "before")[0])
    b = json.loads((job / "_form_before.json").read_text(encoding="utf-8"))
    facts = {f["รหัส"]: f["ข้อความ"] for n in ("ลำต้น", "กิ่ง") for f in json.loads((job / f"in/ผลกิ่ง/_ข้อเท็จจริง{n}-{CODE}.json").read_text(encoding="utf-8-sig"))["ข้อเท็จจริง"]}
    P = lambda a, r: {"ท่อน": a, "บรรทัด": [], "คำในหน้า": "", "ผล": r, "เหตุผล": "ปลอม"}  # noqa: E731
    ans = []
    for k in re.findall(r"^- รหัส (\S+) · หน้า", b["prompt"], re.M):
        a, t = SWAP.get(k, ("", ""))[0], facts[k]
        ans.append({"รหัส": k, "ส่วน": [P(t, "หน้าบอกต่างไป")] if k == "T4" else [P(a, "หน้าบอก"), P(t[len(a):], "หน้าไม่ได้บอก")] if k == "B3-2" else [P(t, "หน้าบอก")]})
    (job / "_form_answer.json").write_text(json.dumps({"port": "ตรวจแล้ว", "record": {"ข้อ": ans}}, ensure_ascii=False), encoding="utf-8")
    out, r = T.rule(job, "after")
    nxt = {x["name"].split("/", 1)[1]: x["text"].encode() if "text" in x else (job / x["from"]).read_bytes() for x in r["files"]}
    qc = json.loads(nxt[f"ก่อนตรวจ/_QC-{CODE}.json.เดิม"])
    job2 = g["lay"](nxt, "ตรวจแล้ว", "ขั้น4-62", CODE)
    _, b2 = T.rule(job2, "before", "62")
    (job2 / "_form_answer.json").write_text(json.dumps(g["fake62"](job2, b2, CODE), ensure_ascii=False), encoding="utf-8")
    out, r2 = T.rule(job2, "after", "62")
    print(out)
    check(qc, {x["name"].split("/", 1)[1]: x["text"] if "text" in x else (job2 / x["from"]).read_text(encoding="utf-8-sig", errors="replace") for x in r2["files"]})
elif mode == "สร้าง":
    d = call("GET", F)
    (H / "ผังแล็บ_ก่อน.json").exists() or (H / "ผังแล็บ_ก่อน.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    mine = {"t_qc_in", "b_v2w3_61", "b_v2w3_62", "t_qc_out", "t_qc_park"}
    d["nodes"] = [n for n in d["nodes"] if n["id"] not in mine]
    d["edges"] = [e for e in d["edges"] if not {e["from"]["node"], e["to"]["node"]} & mine]
    print("กล่องเดิม", len(d["nodes"]), "ท่อเดิม", len(d["edges"]), "ตรงกับที่สำรอง")
    if not GO:
        sys.exit("ดูอย่างเดียว")
    lib = {a["name"]: a for a in call("GET", F + "/agents")["agents"]}

    def agent(name, e):
        e = {k: v for k, v in e.items() if k not in ("model", "effort")}
        if name in lib:
            cur = call("POST", F + "/agents/full", {"ids": [lib[name]["id"]]})["agents"][0]
            a = call("PUT", F + f"/agents/{cur['id']}", {"def": e, "base": cur["rev"]})
        else:
            a = call("POST", F + "/agents", {"name": name, "category": "", "total": 1, "def": e})
        a = a.get("agent", a)
        return {"id": a["id"], "name": a["name"], "rev": a["rev"]}

    R, boxes = lambda n: (Q / "ใหม่" / n).read_bytes(), []  # noqa: E731
    for n, nm, label, x in (("61", "ผู้ตรวจความหมาย", "6.1 ผู้ตรวจความหมาย (แล็บ)", 450), ("62", "บก.คัดหลักฐาน", "6.2 บก.คัดหลักฐาน (แล็บ)", 900)):
        b = json.loads((Q / f"เดิม/{n}.node.json").read_text(encoding="utf-8"))
        e = {k: v for k, v in b["executor"].items() if k not in ("agent", "links")}
        e |= {"agents_md": R(f"{n}.AGENTS.md").decode("utf-8"), "internet": False,
              "form": {"schema": up(f"{nm}.schema.json", R(f"{n}.schema.json")), "rules": up(f"{nm}.rules.py", R(f"{n}.rules.py"))}}
        e["agent"] = agent(label, e)
        b |= {"parent": None, "x": x, "y": 800, "label": label, "executor": e}
        if n == "61":
            b |= {"requires": [], "ai_lock": TERRA, "detail": "AI แยกประโยคเป็นส่วนแล้วชี้บรรทัดในหน้าต้นทาง โปรแกรมตัดสิน: ผ่าน · ตัดท้าย · ระงับ · ข้อที่ระงับล้างออกจากทุกไฟล์ก่อนถึงคนเขียน · ไม่เปิดเว็บ"}
        boxes.append(b)
    gate = lambda i, label, x, y, gt, ins=True: {"id": i, "kind": "gate", "parent": None, "label": label, "detail": "", "x": x, "y": y,  # noqa: E731
                                                 "inputs": [{"id": "in", "name": "เข้า"}] if ins else [], "outputs": [{"id": "out", "name": "ออก"}], "gate": gt}
    d["nodes"] += [gate("t_qc_in", "รับ · ชิ้นหลัง 5.6 (แล็บ QC)", 50, 800, {"type": "receive", "autostart": False}, False), *boxes,
                   gate("t_qc_out", "ผล QC (แล็บ ไม่ไปไหนต่อ)", 1350, 800, {"type": "store", "open": False}), gate("t_qc_park", "พักงาน QC (แล็บ)", 1350, 1100, {"type": "store", "open": False})]
    pipe = lambda i, a, ap, b, bp: {"id": i, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}  # noqa: E731
    d["edges"] += [pipe("q1", "t_qc_in", "out", "b_v2w3_61", "p_v2w3_61_in"), pipe("q2", "b_v2w3_61", "p_v2w3_61_out", "b_v2w3_62", "p_v2w3_62_in"), pipe("q3", "b_v2w3_62", "p_v2w3_62_out", "t_qc_out", "in"),
                   pipe("q4", "b_v2w3_61", "p_v2w3_61_park", "t_qc_park", "in"), pipe("q5", "b_v2w3_62", "p_v2w3_62_park", "t_qc_park", "in")]
    call("PUT", F, d)
    d = call("GET", F)
    chk = call("POST", "/api/compile", d)
    print(len(d["nodes"]), "กล่อง/เกต", len(d["edges"]), "ท่อ · ok =", chk.get("ok"), [(i.get("level"), i.get("message", "")[:200]) for i in chk.get("issues", [])])
elif mode == "รัน":
    d = call("GET", F)
    assert not any((n.get("gate") or {}).get("type") == "send" for n in d["nodes"]), "แล็บต้องไม่มีเกตส่ง"
    assert next(n for n in d["nodes"] if n["id"] == "b_v2w3_61")["ai_lock"] == TERRA
    wait = list(mongo["anvil"].factory_inbox.find({"flow": LAB, "status": "waiting"}))  # นำเข้าไว้แล้วรอบที่โรงงานปิดอยู่ = ไม่นำเข้าซ้ำ
    assert len(wait) <= 1 and all(x["inbox"] == "t_qc_in" for x in wait), "ช่องรับมีของอื่นรออยู่"
    print("ชิ้นที่รอในช่องรับ", len(wait), "· โรงงานปิดอยู่ =", bool(mongo["anvil"].factory_dbs.find_one({"name": LAB}).get("off")))
    w = next(x for x in call("GET", "/api/workers")["workers"] if x["worker_id"] == ME)
    print("เครื่องนี้", "ออนไลน์" if w["online"] else "ออฟไลน์", "busy", w["busy"], "slots", w["slots"])
    if not GO or not w["online"]:
        sys.exit("ยังไม่รัน")
    assert not (H / "run.txt").exists() or "--รอบใหม่" in sys.argv, "รันไปแล้ว ต้องใส่ --รอบใหม่ (คุณTop สั่งก่อน)"
    if not wait:
        items = [up(p.relative_to(H / "ชิ้น").as_posix(), p.read_bytes()) for p in sorted((H / "ชิ้น").rglob("*")) if p.is_file()]
        print(len(items), "ไฟล์", call("POST", F + "/inbox/import", {"inbox": "t_qc_in", "pieces": [{"items": items, "data": json.loads((H / "data.json").read_text(encoding="utf-8"))}], "label": "ขั้น 4 กล่อง QC"}))
    r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA, "workers": [ME], "max_attempts": 1})
    (H / "run.txt").open("a", encoding="utf-8").write(r["run_id"] + "\n")
    print("▶", r["run_id"])
elif mode == "เฝ้า":
    seen, calm = {}, 0
    while True:
        js = list(db().jobs.find({"run_id": rid()}))
        for j in js:
            k = (j["status"], j["attempt"], tok(j))
            if seen.get(j["_id"]) != k:
                seen[j["_id"]] = k
                print(time.strftime("%H:%M:%S"), j["box"], *k, str(j.get("error") or "")[:400], flush=True)
        if sum(map(tok, js)) >= HALT:
            print("ถึงเส้นหยุด", call("POST", f"/api/runs/{rid()}/stop", {"how": "now"}), flush=True)
            break
        calm = calm + 1 if js and all(j["status"] in ("DONE", "FAILED", "DEAD", "CANCELLED") for j in js) else 0
        if calm >= 3:
            break
        time.sleep(5)
    print("จบ · token", f"{sum(map(tok, js)):,}", flush=True)
elif mode == "ตรวจ":
    fs = gridfs.GridFSBucket(mongo["anvil"], bucket_name="blobs")
    got = {}
    for j in db().jobs.find({"run_id": rid()}):
        print(j["box"], j["status"], "ครั้งที่", j["attempt"], f"{tok(j):,}", json.dumps({k: v for k, v in (j.get("metrics") or {}).items()}, ensure_ascii=False, default=str)[:500], "ล็อก", j.get("ai_lock"))
        for p in db().packets.find({"origin.job": j["_id"]}):
            port = p["origin"]["port"]
            print("   →", port, len(p["items"]), "ไฟล์")
            for i in p["items"]:
                t = H / f"ผล-{rid()[-6:]}" / port / i["name"]
                t.parent.mkdir(parents=True, exist_ok=True)
                t.write_bytes(fs.open_download_stream_by_name(i["sha256"]).read())
                got.setdefault(port, {})[i["name"]] = t.read_text(encoding="utf-8-sig", errors="replace")
    check(json.loads(got["p_v2w3_61_out"][f"ก่อนตรวจ/_QC-{CODE}.json.เดิม"]), got["p_v2w3_62_out"])
elif mode in ("เปิด", "ปิด"):  # สวิตช์เฉพาะแล็บนี้ (คุณTop สั่งเปิดชั่วคราว 15 ธ.ค.)
    print(mode, call("POST", f"/api/projects/{urllib.parse.quote(LAB)}/power", {"on": mode == "เปิด"}))
