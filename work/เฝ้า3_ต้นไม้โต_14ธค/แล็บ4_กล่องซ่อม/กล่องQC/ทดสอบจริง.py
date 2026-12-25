"""0 token · เดินเส้น 6.1 → 6.2 ฉบับแล็บ กับชิ้นงานจริง 10 ข่าว ด้วยคำตอบปลอม
ปลอม 6.1: ทุกข้อผ่าน (ก) หรือข้อแรกของทุกชุดเสีย: T1 ระงับ · B ตัวแรกตัดท้าย (ข) · ปลอม 6.2: ตอบถูกรูป แต่แอบเขียนถ้อยคำใหม่และพยายามเติม"""
import json, re, shutil, sys  # noqa: E401
from pathlib import Path
from ทดสอบ61 import H, flat, rule  # noqa: E402
sys.stdout.reconfigure(encoding="utf-8")
_p = (H / "61.ส่วนใหม่.py.part").read_text(encoding="utf-8")
CLAUSE = eval(next(ln.split(" = ", 1)[1] for ln in _p.splitlines() if ln.startswith("_CLAUSE = ")))  # ตัดท้ายได้เฉพาะอนุประโยคใหม่
NEWS = "แอบแต่งเพิ่มว่ากำไรจะโต 99.9 เท่า"


def fake62(job, b, code):
    """คำตอบ 6.2: ใช้กองที่กติกาบอก · รหัส R จากไฟล์คำตอบจริงเดิม"""
    base = next((job / "in").iterdir())
    ids = [f["รหัส"] for n in ("_ข้อเท็จจริงลำต้น", "_ข้อเท็จจริงกิ่ง", "_ราคา") for p in base.glob(f"{n}-{code}.json") for f in json.loads(p.read_text(encoding="utf-8-sig"))["ข้อเท็จจริง"]]
    old = json.loads(next((H / "งานจริง" / code / "ออก62").glob("_ข้อเท็จจริงข่าวต้นทาง*")).read_text(encoding="utf-8-sig"))["ข้อเท็จจริง"]
    core = any(base.glob("_แก่นข่าว-*.json"))
    return {"port": "หลักฐาน", "record": {"แก่นข่าวสำรอง": "" if core else "แก่นข่าวที่เขียนแทนจากข้อที่ผ่านแล้วในชิ้นนี้",
            "คัด": [{"รหัส": k, "กอง": "ผ่าน", "ถ้อยคำที่ใช้ได้": NEWS, "เงื่อนไข": "", "เหตุผล": ""} for k in ids],
            "ข่าวต้นทาง": [{**{a: x.get(a, "") for a in ("รหัส", "ข้อความ", "ผู้พูด", "คำยก", "ชนิด")}, "กอง": "ข่าวต้นทางรายงาน", "ถ้อยคำที่ใช้ได้": x["ถ้อยคำที่ใช้ได้"], "เงื่อนไข": ""} for x in old],
            "ช่องว่างที่ห้ามเขียนเกิน": []}}


def lay(src: dict, port: str, name: str, code: str):
    job = H / "งาน" / name
    shutil.rmtree(job, ignore_errors=True)
    for n, t in src.items():
        (job / "in" / port / n).parent.mkdir(parents=True, exist_ok=True)
        (job / "in" / port / n).write_bytes(t)
    (job / "_form_job.json").write_text(json.dumps({"ports_out": [], "attempt": 1, "inputs": sorted(p.relative_to(job).as_posix() for p in (job / "in").rglob("*") if p.is_file()),
                                                    "capabilities": {"form_result_folders": True, "form_result_from": True, "form_before_result": True}}, ensure_ascii=False), encoding="utf-8")
    return job


bad = []
for d in sorted((H / "งานจริง").iterdir()):
    code = d.name
    src = {p.relative_to(d / "in").as_posix(): p.read_bytes() for p in (d / "in").rglob("*") if p.is_file()}
    for mode in "กข":
        job = lay(src, "ผลกิ่ง", f"จริง61-{code}-{mode}", code)
        out, b = rule(job, "before")
        facts = {f["รหัส"]: f for n in ("ลำต้น", "กิ่ง") for p in (job / "in/ผลกิ่ง").glob(f"_ข้อเท็จจริง{n}-{code}.json") for f in json.loads(p.read_text(encoding="utf-8-sig"))["ข้อเท็จจริง"]}
        asked = re.findall(r"^- รหัส (\S+) · หน้า", b.get("prompt", ""), re.M)
        if mode == "ก":
            print(out)
        ans, want = [], {}
        for k in asked:
            t = facts[k]["ข้อความ"]
            P = lambda a, r: {"ท่อน": a, "บรรทัด": [], "คำในหน้า": "", "ผล": r, "เหตุผล": "ปลอม"}  # noqa: E731
            cut = t.rfind(" ", 0, int(len(t) * .75))
            if mode == "ข" and k.startswith("T") and not any(x.startswith("T") for x in want):
                ans.append({"รหัส": k, "ส่วน": [P(t, "หน้าบอกต่างไป")]}); want[k] = "ระงับ"  # noqa: E702
            elif mode == "ข" and k.startswith("B") and not any(x.startswith("B") for x in want) and cut > 30:
                ans.append({"รหัส": k, "ส่วน": [P(t[:cut], "หน้าบอก"), P(t[cut:], "หน้าไม่ได้บอก")]}); want[k] = "ตัดท้าย" if len(flat(t[:cut])) >= .5 * len(flat(t)) and CLAUSE.search(t[cut:]) else "ระงับ"  # noqa: E702 · เหลือไม่ถึงครึ่ง = ระงับ (แก้ 5 จุด)
            else:
                ans.append({"รหัส": k, "ส่วน": [P(t, "หน้าบอก")]}); want[k] = "ใช้ได้"  # noqa: E702
        if "result" in b:
            res = b["result"]
        else:
            (job / "_form_answer.json").write_text(json.dumps({"port": "ตรวจแล้ว", "record": {"ข้อ": ans}}, ensure_ascii=False), encoding="utf-8")
            out, res = rule(job, "after")
        if "error" in res:
            bad.append((code, mode, "6.1", res["error"][:200])); continue  # noqa: E702
        nxt = {x["name"].split("/", 1)[1]: x["text"].encode() if "text" in x else (job / x["from"]).read_bytes() for x in res["files"]}
        qc = json.loads(nxt[f"ก่อนตรวจ/_QC-{code}.json.เดิม"])
        for k, v in want.items():
            if qc[k]["ตัดสิน"] != v and not (v in ("ตัดท้าย", "ระงับ") and k.startswith("B") and qc[k]["ตัดสิน"] in ("หมายเหตุ", "ใช้ได้") and re.search("ไม่ได้|ไม่พบ|ไม่ปรากฏ", qc[k]["เดิม"])):
                bad.append((code, mode, k, "ตัดสิน", qc[k]["ตัดสิน"], "ต้องการ", v))
        job2 = lay(nxt, "ตรวจแล้ว", f"จริง62-{code}-{mode}", code)
        out2, b2 = rule(job2, "before", "62")
        if "error" in b2:
            bad.append((code, mode, "6.2 before", b2["error"][:300])); continue  # noqa: E702
        (job2 / "_form_answer.json").write_text(json.dumps(fake62(job2, b2, code), ensure_ascii=False), encoding="utf-8")
        out3, r2 = rule(job2, "after", "62")
        if "error" in r2:
            bad.append((code, mode, "6.2 after", r2["error"][:400])); continue  # noqa: E702
        fin = {x["name"].split("/", 1)[1]: x["text"] if "text" in x else (job2 / x["from"]).read_text(encoding="utf-8-sig", errors="replace") for x in r2["files"]}
        seen = {n: t for n, t in fin.items() if n.endswith((".md", ".txt", ".json")) and not n.startswith(("ต้นฉบับ/", "ข้อมูลดิบ/", "ข้อเสนอเดิม/"))}
        md = fin[f"ผลคัดหลักฐาน-{code}.md"]
        for k, q in qc.items():
            if q["ตัดสิน"] == "ระงับ" or q["ตัดสิน"] == "ตัดท้าย":
                at = [n for n, t in seen.items() if flat(q["เดิม"]) in flat(t)]
                if at:
                    bad.append((code, mode, k, q["ตัดสิน"], "ประโยคเดิมยังอยู่ใน", at))
            if q["ตัดสิน"] == "ระงับ" and (f"**{k}**" in md or f"({k}): พบแล้วแต่ยังยืนยัน" not in md):
                bad.append((code, mode, k, "ระงับแต่ 6.2 แสดงผิด"))
            if q["ตัดสิน"] != "ระงับ" and flat(f"**{k}** {q['ประโยค']}") not in flat(md):
                bad.append((code, mode, k, "ประโยคใน ผลคัดหลักฐาน ไม่ตรงกับที่ตรวจ"))
        if flat(NEWS) in "".join(flat(t) for t in seen.values()):
            bad.append((code, mode, "ถ้อยคำที่ 6.2 แอบแต่งหลุดออกมา"))
        need = {n for n in src if not n.startswith("ข้อเสนอเดิม")} - set(fin)
        print(f"  {mode} {out.split('→')[-1].strip()[:230]} || 6.2 {out3.split('→')[-1].strip()[:110]}" + (f" || ไฟล์ที่ไม่ส่งต่อ {sorted(need)}" if need else ""))
print("\nผิด", len(bad))
for x in bad:
    print("  ✗", *x)
