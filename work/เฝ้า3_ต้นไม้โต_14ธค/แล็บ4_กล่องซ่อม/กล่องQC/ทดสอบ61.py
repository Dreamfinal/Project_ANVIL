"""0 token · 6.1 QC ฉบับแล็บ กับ 45 ข้อที่รู้เฉลย แต่ใช้หน้าเต็ม (ไม่ใช่หน้าที่ผมตัดมือ) + คำตอบ Terra ที่เก็บไว้
ด่าน: ก. ตัวตัดหน้าเก็บทุกบรรทัดที่ Terra ใช้ตัดสินไหม  ข. ข้อเสียไม่ถึงคนเขียน  ค. ข้อดีอยู่ครบตรงตัว  ง. ไม่มีประโยคเสียในไฟล์ที่กล่องอื่นอ่านได้"""
import json, re, shutil, subprocess, sys  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
Q, T = H.parent / "ชุดทดสอบQC", H.parent.parent
src = (Q / "ทำชุด.py").read_text(encoding="utf-8")
g = {}
exec(compile(src[:src.index("# ---- ตรวจด่าน + เขียนชุด")].replace("Path(__file__)", f"Path(r'{Q / 'ทำชุด.py'}')"), "ทำชุด", "exec"), g)
key = {(k["ข่าว"], k["รหัส"]): k for k in json.loads((Q / "เฉลย.json").read_text(encoding="utf-8"))}
SETS = {"ก": ["a3d0f8a69d", "7596b36dd5", "7bfb5e196c"], "ข": ["b06a6a389e", "3e87d7f85f"], "ค": ["cb2cfbcd97", "471a880b57"], "ย": ["44adf374bf", "48adbd75bb", "fd3bc9c100", "7b46369d8f", "2400c1ad09"]}
terra = {}
for s, codes in SETS.items():
    for x in json.loads(next((Q / "ขั้น4/งาน").glob(f"QC-terra-{s}-*/ans.json")).read_text(encoding="utf-8"))["ข้อ"]:
        a, rid = x["รหัส"].split("-", 1)
        terra[(codes["ABCDEFG".index(a)], rid)] = x
flat = lambda s: re.sub(r"[\s|*]+", "", s).casefold()  # noqa: E731


def lay(code, facts_doc, trunk, page_files, name):
    """วางชิ้นงานของ 6.1 เหมือนที่ 5.6 ส่งมา"""
    job = H / "งาน" / name
    shutil.rmtree(job, ignore_errors=True)
    base = job / "in/ผลกิ่ง"
    (base / "ข้อมูลดิบ").mkdir(parents=True)
    for n, to in ((f"ข่าวต้นทาง-{code}.md", "ข้อมูลดิบ/"), (f"_คัดข่าว-{code}.json", "ข้อมูลดิบ/"), (f"ผลเจาะ-{code}.md", "")):
        f = sorted((p for p in T.rglob(n) if "ก่อน53" in str(p) or "งานดิบ" in str(p)), key=lambda p: len(str(p)))[0]
        shutil.copy(f, base / (to + n))
    (base / "ต้นฉบับ").mkdir()
    for n, t in page_files.items():
        (base / n).write_text(t, encoding="utf-8")
    for n, d in ((f"_ข้อเท็จจริงกิ่ง-{code}.json", facts_doc), (f"_ข้อเท็จจริงลำต้น-{code}.json", trunk)):
        if d:
            (base / n).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    info = {"ports_out": ["ตรวจแล้ว", "พักงาน"], "attempt": 1, "inputs": [p.relative_to(job).as_posix() for p in sorted(base.rglob("*")) if p.is_file()],
            "capabilities": {"form_result_folders": True, "form_result_from": True, "form_web_search": True, "form_before_result": True}}
    (job / "_form_job.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    return job


def rule(job, stage, box="61"):
    r = subprocess.run([sys.executable, "-X", "utf8", str(H / f"ใหม่/{box}.rules.py"), stage, str(job)], cwd=job, capture_output=True, timeout=120)
    if r.returncode:
        sys.exit(f"{job.name} {stage}: {r.stderr.decode('utf-8', 'replace')[-1500:]}")
    return r.stdout.decode("utf-8", "replace").strip(), json.loads((job / ("_form_before.json" if stage == "before" else "_form_result.json")).read_text(encoding="utf-8"))


if __name__ == "__main__":
    bad, lost_lines, tot = [], 0, {}
    for code in dict.fromkeys(c for c, _ in key):
        part = next(k["ชุด"] for (c, _), k in key.items() if c == code)
        doc = json.loads((Q / part / code / f"_ข้อเท็จจริงกิ่ง-{code}.json").read_text(encoding="utf-8"))
        doc["กิ่ง"] = [{"รหัส": "B1", "คำถาม": "?", "ผล": "ได้", "คำตอบสั้น": " ".join(f["ข้อความ"] for f in doc["ข้อเท็จจริง"]), "ข้อเท็จจริง": [f["รหัส"] for f in doc["ข้อเท็จจริง"]]}]
        pages, hand = {}, {}
        for s in doc["แหล่ง"].values():
            f = s["ไฟล์ต้นฉบับ"][0]
            hand[f] = (Q / part / code / f).read_text(encoding="utf-8")
            pg = next(k for k in g["PAGES"] if g["page"](k) == hand[f])
            full = g["PAGES"][pg][0].read_text(encoding="utf-8", errors="replace")
            pages[f] = full if pg != "or" else "\n".join(hand[f].splitlines()[:6]) + "\n\n" + full
        job = lay(code, doc, {"ข่าว": code, "แหล่ง": {}, "ข้อเท็จจริง": []}, pages, f"45-{code}")
        out, b = rule(job, "before")
        assert "error" not in b, b
        print(out)
        # ก. บรรทัดที่ Terra อ้างตอนหน้าตัดมือ ต้องอยู่ในคำสั่งใหม่
        seen = flat(re.sub(r"^L\d+ ", "", b["prompt"], flags=re.M))
        for f in doc["ข้อเท็จจริง"]:
            pf = doc["แหล่ง"][f["แหล่ง"]]["ไฟล์ต้นฉบับ"][0]
            L = [x.rstrip() for x in hand[pf].splitlines() if x.strip() and not x.startswith(("Retrieved:", "Note:"))]
            for p in terra[(code, f["รหัส"])]["ส่วน"]:
                for n in {int(v) for r in p["บรรทัด"] for a in [re.findall(r"\d+", r)] if a for v in range(int(a[0]), int(a[-1]) + 1)}:
                    if 1 <= n <= len(L) and g["P"] and flat(L[n - 1])[:300] not in seen and L[n - 1][:200].strip() != g.get("_", ""):
                        lost_lines += 1
                        print(f"   ✗ บรรทัดหาย {code} {f['รหัส']} [{p['ผล']}] “{p['ท่อน'][:40]}” ← {L[n-1][:110]}")
        # ข-ง. คำตอบ Terra เดิมเดินผ่าน after
        (job / "_form_answer.json").write_text(json.dumps({"port": "ตรวจแล้ว", "record": {"ข้อ": [terra[(code, f["รหัส"])] | {"รหัส": f["รหัส"]} for f in doc["ข้อเท็จจริง"]]}}, ensure_ascii=False), encoding="utf-8")
        out, res = rule(job, "after")
        print("  ", out)
        assert "error" not in res, res
        vis = {x["name"]: x["text"] if "text" in x else (job / x["from"]).read_text(encoding="utf-8-sig", errors="replace") for x in res["files"] if not x["name"].endswith(".เดิม")}
        qc = json.loads(next(x["text"] for x in res["files"] if "/_QC-" in x["name"]))
        after = {f["รหัส"]: f["ข้อความ"] for f in json.loads(vis[f"{code}/_ข้อเท็จจริงกิ่ง-{code}.json"])["ข้อเท็จจริง"]}
        for f in doc["ข้อเท็จจริง"]:
            k, v = key[(code, f["รหัส"])], qc[f["รหัส"]]["ตัดสิน"]
            tot[(k["ผล"], v)] = tot.get((k["ผล"], v), 0) + 1
            if k["ผล"] == "ดี" and after.get(f["รหัส"]) != f["ข้อความ"]:
                bad.append((code, f["รหัส"], "ข้อดีหายหรือเปลี่ยน", v))
            if k["ผล"] == "เสีย":
                for s in k["จุดเสีย"]:
                    where = [n for n, t in vis.items() if flat(s["ท่อน"]) in flat(t) and "/ต้นฉบับ/" not in n and len(flat(s["ท่อน"])) > 22]
                    if where:
                        bad.append((code, f["รหัส"], "จุดเสียยังอยู่ใน", where))
    print("\nผล", tot, "\nบรรทัดตัดสินที่หาย", lost_lines, "\nผิด", len(bad))
    for x in bad:
        print("  ✗", *x)
