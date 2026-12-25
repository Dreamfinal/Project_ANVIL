"""0 token: หยิบจากหน้าเดิม · 5.4 และ 6.2 อ่านชิ้นที่มีกิ่งเลขใหม่ ข้อคัดลอกจากแม่ ได้ไหม"""
import json, re  # noqa: E401
import เดินปลอม as W
W.RULE["54"] = W.DEV / "b_v2w3_54.rules.py"
C, Q = "เติมกิ่งเดิม", "กิ่งใหม่"
old = W.grow_rows


def rows(files, plan):
    a = old(files, plan)
    if plan:
        book = W.J(files, "_ต้นไม้-")
        f = next(f for f in book["ข้อเท็จจริง"] if f.get("รอบ") == book["รอบ"] and f["ตรวจคำยก"] == "ตรง")
        page = book["แหล่ง"][f["แหล่ง"]]["ไฟล์ต้นฉบับ"][0]
        quote = next(x.strip() for x in files[page].decode("utf-8-sig").split("\n\n", 1)[1].splitlines() if 60 < len(x.strip()) < 300 and x.strip()[:40] not in f["คำยก"])
        for code in ("P1", "P2", "P3"):  # หน้าไหนก็ได้ที่มีคำยกนี้ โปรแกรมต้องรับแค่แถวที่คำยกอยู่ในหน้านั้นจริง
            a["record"]["แถว"].append({**a["record"]["แถว"][0], "คำถาม": f"คำถามปลอมจากหน้า {code} {hash(code)}", "หาคำตอบจาก": "หน้าในมือ", "หน้า": code, "คำตอบจากหน้า": "คำตอบปลอมจากหน้าเดิม", "คำยกคำตอบ": quote, "คำค้น": "", "ต้นทางที่คาดว่าจะตอบ": "ไม่มี"})
    return a


W.grow_rows = rows
for nid in ("471a880b57", "a3d0f8a69d"):
    port, files, _ = W.walk(nid, "ที่เหลือ" + nid[:3], {1: [C, Q]}, {})
    W.check(files)
    d = W.J(files, "_ข้อเท็จจริงกิ่ง-")
    print("   หยิบ", [(f["รหัส"], f["แหล่ง"], f["คำยก"][:50]) for f in d["ข้อเท็จจริง"] if f["หัวข้อ"] == "อ่านเพิ่มจากหน้าเดิม"], "· คัดลอก", [(f["รหัส"], f["คัดลอกจาก"]) for f in d["ข้อเท็จจริง"] if f.get("คัดลอกจาก")])
    # 5.4: บังคับให้มีกิ่งราคาหนึ่งกิ่ง
    f54 = dict(files)
    n = f"_กิ่งที่เลือก-{nid}.json"
    p = json.loads(f54[n])
    b = next(b for b in p["กิ่ง"] if b["ทาง"] != "ค้นเอกสาร")
    b["ทาง"], p["ทางวัดราคา"] = "วัดราคา", "วัด"
    f54[n] = json.dumps(p, ensure_ascii=False).encode()
    import shutil, subprocess, sys  # noqa: E401
    for k, src in (("54", f54), ("62", W.finish(files, f"ที่เหลือ{nid[:3]}", nid))):
        j = W.W / f"ที่เหลือ{nid[:3]}-{k}"
        shutil.rmtree(j, ignore_errors=True)
        for a, t in src.items():
            (j / "in/รับ" / a).parent.mkdir(parents=True, exist_ok=True)
            (j / "in/รับ" / a).write_bytes(t)
        (j / "_form_job.json").write_text(json.dumps({"box_label": "5.4 เลือกหุ้นก่อนดูราคา", "ports_out": [], "ways": {}, "attempt": 1, "capabilities": W.CAPS, "inputs": sorted(x.relative_to(j).as_posix() for x in (j / "in").rglob("*") if x.is_file())}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", str(W.RULE[k]), "before", str(j)], cwd=j, capture_output=True)
        o = json.loads((j / "_form_before.json").read_text(encoding="utf-8")) if not r.returncode else {"error": r.stderr.decode("utf-8", "replace")[-800:]}
        print("  ", k, "before:", o.get("error") or f"ถาม AI ได้ · คำสั่ง {len(o.get('prompt', ''))} ตัวอักษร · มีรหัสกิ่งใหม่ {sorted(set(re.findall(r'B(?:9|1[0-9])-[0-9]+', o.get('prompt', ''))))}")
