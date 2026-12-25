"""ทดสอบเจาะลำต้นนอกโรงงาน (อ่านฐานข้อมูลอย่างเดียว · ไม่เรียก AI · 0 token)
ก. 2.0ค: คำตอบจริงของ AI ใน 48 ชม. → กติกาเดิม กับ กติกาใหม่ · เขียนสั้น ต้องกลายเป็น ไปเจาะ + เจาะลำต้น ทุกข่าว · ที่เหลือเหมือนเดิม
ข. กรุ๊ปกิ่ง: ชุดจริงที่เคยเข้า 5.1 ติด เจาะลำต้น → 5.1 → 5.2 (ไม่เรียก AI) → 5.6 รวมผลกิ่ง (สคริปต์จริง) ต้องไม่หยุด
   → 6.1 ขั้น before ต้องได้คำสั่งถาม AI (ไม่หยุด) · → แตกข่าว (เฝ้า 4) ต้องได้ 1 ข่าว "ไม่มีกิ่ง"
   เครื่องรับงานรุ่นก่อน ANVIL ข้อ 267 (ไม่มี form_before_result) + ติด → 5.1 ถาม AI แตกกิ่งตามปกติ (คำสั่งเหมือนไม่ติด)
   สคริปต์ 5.6 6.1 แตกข่าว ที่ใช้อยู่ตอนนี้ เก็บไว้ที่ เดิม/อ้างอิง/
   และชุดเดิมที่ไม่ติด → คำสั่งที่ส่ง AI ของ 5.1 5.2 ต้องเหมือนกติกาเดิมทุกตัวอักษร
python ทดสอบ.py"""
import collections, json, shutil, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
import gridfs  # noqa: E402
from pymongo import MongoClient  # noqa: E402
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)
g = gridfs.GridFSBucket(c.anvil, bucket_name="blobs"); D2, D3 = c.anvil_f_1af28754, c.anvil_f_e9daadbf
blob = lambda s: g.open_download_stream_by_name(s).read()  # noqa: E731
CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True, "form_result_from": True,
        "form_web_pages": True, "form_ways": True, "form_before_result": True}
SINCE = datetime(2026, 12, 16, 12, 40, tzinfo=timezone.utc)
C2 = ("เฝ้า 2/2.0ค หัวหน้าประเมิน", "หัวหน้าประเมิน.rules.py"); BR = ("เฝ้า 3/5.1 แตกกิ่ง", "กิ่ง.rules.py")
P20C = {"p_20c_dig": "ไปเจาะ", "p_20c_short": "เขียนสั้น", "p_20c_stop": "หัวหน้าพัก", "p_20c_park": "พักงาน"}


def files_of(pkt):
    f = {i["name"]: blob(i["sha256"]) for i in pkt["items"]}
    f["_data-1b.json" if "_data-1.json" in f else "_data-1.json"] = json.dumps(pkt.get("data") or {}, ensure_ascii=False).encode()
    return f


def run(rules: Path, label: str, inport: str, outs: list, files: dict, stage: str, ans=None, caps=CAPS):
    d = Path(tempfile.mkdtemp(prefix="trunk_"))
    try:
        for rel, b in files.items():
            p = d / "in" / inport / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
        for o in outs: (d / "out" / o).mkdir(parents=True)
        (d / "ports.json").write_text(json.dumps({"notes": {}, "inputs": {inport: f"in/{inport}"}, "outputs": {o: f"out/{o}" for o in outs}}, ensure_ascii=False), encoding="utf-8")
        ins = [p.relative_to(d).as_posix() for p in sorted((d / "in").rglob("*")) if p.is_file()]
        (d / "_form_job.json").write_text(json.dumps({"box_id": "b_test", "box_label": label, "ports_out": outs, "inputs": ins, "ways": {},
                                                       "agents_md_sha256": "-", "attempt": 1, "capabilities": caps}, ensure_ascii=False), encoding="utf-8")
        (d / "เครื่องมือ").mkdir(); shutil.copy(rules, d / "เครื่องมือ" / rules.name)
        if ans is not None: (d / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", f"เครื่องมือ/{rules.name}", stage, str(d)], cwd=d, capture_output=True, timeout=120)
        out = d / ("_form_before.json" if stage == "before" else "_form_result.json")
        res = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"error": (r.stdout + r.stderr).decode("utf-8", "replace")[-600:]}
        got = {}
        body = res.get("result", res)
        for it in body.get("files") or []:
            name = it["name"].split("/", 1)[1]
            got[name] = (d / it["from"]).read_bytes() if "from" in it else (json.dumps(it["json"], ensure_ascii=False).encode() if "json" in it else it["text"].encode())
        return res, got
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_chief():
    S = collections.Counter(); odd = []
    for j in D2.jobs.find({"box": "b_v2w2_20c", "status": "DONE", "created_at": {"$gte": SINCE}}):
        p = D2.packets.find_one({"_id": j["took"][0]}); log = blob(j["logs"][-1]["sha256"]).decode("utf-8", "replace"); i = log.rfind('{"record"')
        if i < 0: S["ไม่มีคำตอบ AI"] += 1; continue
        ans = json.JSONDecoder().raw_decode(log[i:])[0]; f = files_of(p)
        res = {}
        for side in ("เดิม", "ใหม่"):
            r, got = run(H / side / "v2" / C2[0] / C2[1], "2.0ค หัวหน้าประเมิน", "ผ่านด่านขนาด", list(P20C.values()), f, "after", ans)
            head = next((json.loads(v) for k, v in got.items() if Path(k).name.startswith("_หัวหน้า-")), {})
            res[side] = (r.get("port") or "หยุด: " + str(r.get("error"))[:120], head.get("เจาะลำต้น"))
        o, n = res["เดิม"], res["ใหม่"]
        key = f"{o[0]} → {n[0]}" + (" + เจาะลำต้น" if n[1] else "")
        S[key] += 1
        if (o[0] == "เขียนสั้น") != (n[0] == "ไปเจาะ" and n[1] is True) or (o[0] != "เขียนสั้น" and o[0] != n[0]): odd.append((p["data"]["folder"], o, n))
    print("ก. 2.0ค", dict(S)); print("   ผิดคาด", odd or "ไม่มี")
    return not odd


def script(main: str, scripts: list, inport: str, outs: list, files: dict):
    """กล่องโปรแกรม: วางไฟล์ใน in/<ช่อง>/ รัน แล้วคืน {ทาง: {ไฟล์: ไบต์}}"""
    d = Path(tempfile.mkdtemp(prefix="trunkpy_"))
    try:
        for rel, bb in files.items():
            q = d / "in" / inport / rel; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(bb)
        for o in outs: (d / "out" / o).mkdir(parents=True)
        (d / "ports.json").write_text(json.dumps({"inputs": {inport: f"in/{inport}"}, "outputs": {o: f"out/{o}" for o in outs}}, ensure_ascii=False), encoding="utf-8")
        for s in scripts: shutil.copy(H / "เดิม/อ้างอิง" / s, d / s)
        r = subprocess.run([sys.executable, "-X", "utf8", main], cwd=d, capture_output=True, timeout=120)
        got = {o: {q.relative_to(d / "out" / o).as_posix().split("/", 1)[-1]: q.read_bytes() for q in (d / "out" / o).rglob("*") if q.is_file()} for o in outs}
        return got, r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_branch(n=6):
    ok = True; seen = 0
    for j in D3.jobs.find({"box": "b_v2w3_51", "status": "DONE"}).sort("created_at", -1):
        if seen >= n: break
        f0 = files_of(D3.packets.find_one({"_id": j["took"][0]}))
        hk = next((k for k in f0 if Path(k).name.startswith("_หัวหน้า-") and not k.startswith("ข้อเสนอเดิม/")), None)
        if not hk: continue
        seen += 1; code = Path(hk).stem.split("-", 1)[1]
        # ข้างล่าง: ชุดเดิม (ไม่ติด) → คำสั่งที่ส่ง AI ต้องเหมือนกติกาเดิม
        a, _ = run(H / "เดิม/v2" / BR[0] / BR[1], "5.1 แตกกิ่ง", "แก่นข่าว", ["ส่งตัดแต่งกิ่ง", "พักงาน"], f0, "before")
        b, _ = run(H / "ใหม่/v2" / BR[0] / BR[1], "5.1 แตกกิ่ง", "แก่นข่าว", ["ส่งตัดแต่งกิ่ง", "พักงาน"], f0, "before")
        same = a == b
        # ติด เจาะลำต้น
        f = dict(f0); h = json.loads(f[hk]); h["เจาะลำต้น"] = True; f[hk] = json.dumps(h, ensure_ascii=False).encode()
        r1, g1 = run(H / "ใหม่/v2" / BR[0] / BR[1], "5.1 แตกกิ่ง", "แก่นข่าว", ["ส่งตัดแต่งกิ่ง", "พักงาน"], f, "before")
        p1 = (r1.get("result") or {}).get("port")
        r2, g2 = run(H / "ใหม่/v2" / "เฝ้า 3/5.2 ตัดแต่งกิ่ง" / BR[1], "5.2 ตัดแต่งกิ่ง", "รับ", ["ส่งค้นกิ่ง", "พักงาน"], {**g1, "_data-1.json": f["_data-1.json"]} if "_data-1.json" in f else g1, "before")
        p2 = (r2.get("result") or {}).get("port")
        pick = json.loads(g2.get(f"_กิ่งที่เลือก-{code}.json", b"{}"))
        # 5.6 รวมผลกิ่ง (สคริปต์จริง)
        o56, rc, log = script("รวมผลกิ่ง.py", ["รวมผลกิ่ง.py", "ชิ้นงาน_โปรแกรม.py"], "รับ", ["รวมผลกิ่ง", "พักงาน"], g2)
        to56 = "รวมผลกิ่ง" if o56["รวมผลกิ่ง"] else ("พักงาน" if o56["พักงาน"] else f"ล้ม {rc} {log[-200:]}")
        # 6.1 ผู้ตรวจความหมาย ขั้น before: ต้องได้คำสั่งถาม AI
        r61, _ = run(H / "เดิม/อ้างอิง/ผู้ตรวจความหมาย.rules.py", "6.1 ผู้ตรวจความหมาย", "ผลกิ่ง", ["ตรวจแล้ว", "พักงาน"], o56["รวมผลกิ่ง"], "before")
        to61 = "ถาม AI" if r61.get("prompt") else f"หยุด {str(r61.get('error') or r61)[:160]}"
        # แตกข่าว (เฝ้า 4) บนชุดเดียวกัน: ต้องได้ 1 ข่าว
        o4, rc4, log4 = script("แตกข่าว.py", ["แตกข่าว.py"], "รับ", ["ข่าว"], o56["รวมผลกิ่ง"])
        sp = next((json.loads(v) for k, v in o4["ข่าว"].items() if Path(k).name.startswith("_แตกข่าว-")), {})
        to4 = f"แตก {sp.get('แตก')} · {sp.get('เหตุ')}" if sp else f"ล้ม {rc4} {log4[-200:]}"
        # เครื่องรับงานรุ่นเก่า + ติด → ถาม AI ตามปกติ
        old, _ = run(H / "ใหม่/v2" / BR[0] / BR[1], "5.1 แตกกิ่ง", "แก่นข่าว", ["ส่งตัดแต่งกิ่ง", "พักงาน"], f, "before",
                     caps={k: v for k, v in CAPS.items() if k != "form_before_result"})
        old_ok = bool(old.get("prompt")) and old.get("prompt") == a.get("prompt")
        good = same and p1 == "ส่งตัดแต่งกิ่ง" and p2 == "ส่งค้นกิ่ง" and pick.get("ชนิดข่าว") == "ข่าวสั้น" and pick.get("ทางค้นเอกสาร") == "ข้าม" == pick.get("ทางวัดราคา") and to56 == "รวมผลกิ่ง" and to61 == "ถาม AI" and sp.get("แตก") == 1 and old_ok
        ok &= good
        print(f"ข. {code} · ไม่ติด: คำสั่ง AI เหมือนเดิม {same} · ติด: 5.1 {p1 or r1.get('error')} · 5.2 {p2 or r2.get('error')} · "
              f"ชนิด {pick.get('ชนิดข่าว')} ค้น {pick.get('ทางค้นเอกสาร')} วัด {pick.get('ทางวัดราคา')} · 5.6 {to56} · 6.1 {to61} · แตกข่าว {to4} · "
              f"เครื่องเก่า: ถาม AI เหมือนไม่ติด {old_ok} · {'ผ่าน' if good else 'ไม่ผ่าน'}")
    return ok


if __name__ == "__main__":
    a = test_chief(); b = test_branch()
    print("สรุป", "ผ่านทั้งหมด" if a and b else "มีข้อไม่ผ่าน")
