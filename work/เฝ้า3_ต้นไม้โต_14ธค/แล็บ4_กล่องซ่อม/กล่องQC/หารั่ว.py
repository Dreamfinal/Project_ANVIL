"""0 token · หาเนื้อข้อเท็จจริงที่ไฟล์อื่นเล่าซ้ำด้วยคำอื่น (ไม่มีรหัส ไม่ตรงตัว) · ลองระงับทีละข้อ ครบทุกข้อของ 10 ข่าวจริง + ชิ้นขั้น 4
คะแนน = ส่วนของคำ 5 ตัวอักษรของข้อนั้นที่ไม่ซ้ำกับข้ออื่นและข่าวต้นทาง ซึ่งพบในบรรทัดเดียว"""
import collections, json, re, sys  # noqa: E401
from pathlib import Path
from ทดสอบ61 import H, flat, rule  # noqa: E402
sys.stdout.reconfigure(encoding="utf-8")
src = (H / "ทดสอบจริง.py").read_text(encoding="utf-8")
g = {"__file__": str(H / "ทดสอบจริง.py")}
exec(compile(src[:src.index("\nbad = []")], "ทดสอบจริง", "exec"), g)
gram = lambda t: {t[k:k + 5] for k in range(len(t) - 4)}  # noqa: E731
sets = [(d.name, d / "in") for d in sorted((H / "งานจริง").iterdir())] + [("48adbd75bb", H / "ขั้น4/ชิ้น")]
where, ex, n = collections.Counter(), {}, 0
for code, d in sets:
    files = {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file()}
    facts = {f["รหัส"]: f["ข้อความ"] for k in ("ลำต้น", "กิ่ง") if f"_ข้อเท็จจริง{k}-{code}.json" in files for f in json.loads(files[f"_ข้อเท็จจริง{k}-{code}.json"].decode("utf-8-sig"))["ข้อเท็จจริง"]}
    news = gram(flat(files[f"ข้อมูลดิบ/ข่าวต้นทาง-{code}.md"].decode("utf-8-sig")))
    for bad in facts:
        n += 1
        job = g["lay"](files, "ผลกิ่ง", "รั่ว", code)
        rule(job, "before")
        P = lambda a, r: {"ท่อน": a, "บรรทัด": [], "คำในหน้า": "", "ผล": r, "เหตุผล": "ปลอม"}  # noqa: E731
        (job / "_form_answer.json").write_text(json.dumps({"port": "ตรวจแล้ว", "record": {"ข้อ": [{"รหัส": k, "ส่วน": [P(t, "หน้าบอกต่างไป" if k == bad else "หน้าบอก")]} for k, t in facts.items()]}}, ensure_ascii=False), encoding="utf-8")
        _, r = rule(job, "after") if (b := json.loads((job / "_form_before.json").read_text(encoding="utf-8"))) and "result" not in b else (0, b["result"])
        if "error" in r:
            print("✗", code, bad, r["error"]); continue  # noqa: E702
        qc = json.loads(next(x["text"] for x in r["files"] if "/_QC-" in x["name"]))
        others = news | {y for k, t in facts.items() if qc[k]["ตัดสิน"] != "ระงับ" for y in gram(flat(t))}
        own = gram(flat(facts[bad])) - others
        if len(own) < 12:
            continue
        for x in r["files"]:
            name = x["name"].split("/", 1)[1]
            if not name.endswith((".md", ".json", ".txt")) or name.startswith(("ต้นฉบับ/", "ข้อเสนอเดิม/", "ข้อมูลดิบ/")):
                continue
            t = x["text"] if "text" in x else (job / x["from"]).read_text(encoding="utf-8-sig", errors="replace")
            for ln in t.splitlines():
                if len(own & gram(flat(ln))) >= .35 * len(own):
                    lab = re.sub(r"[-_]?[0-9a-f]{10}", "", name) + " | " + (re.match(r'\s*(?:[-*#|]\s*)*"?([^:"|·]{1,28})', ln) or [0, ""])[1].strip()
                    where[lab] += 1
                    ex.setdefault(lab, f"{code} {bad} {len(own & gram(flat(ln))) / len(own):.0%} | {facts[bad][:140]}\n        ↳ {ln.strip()[:260]}")
print(f"ลองระงับ {n} ข้อ · บรรทัดที่ยังเล่าเนื้อ {sum(where.values())}")
for k, v in where.most_common(60):
    print(f"{v:4} {k}\n        {ex[k]}")
