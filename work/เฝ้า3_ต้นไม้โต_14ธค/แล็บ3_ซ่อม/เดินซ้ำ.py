"""เดินคำตอบดิบของแล็บ 1 และ 2 ซ้ำผ่านกติกาเดิมและกติกาซ่อม · 0 token · หน้าเว็บเก็บครั้งเดียวใช้ทั้งสองกติกา
  python เดินซ้ำ.py [คำในชื่องาน]"""
import json, pickle, hashlib, re, shutil, subprocess, sys  # noqa: E401
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent
WEB, OUT = H / "หน้าเว็บ", H / "เดินซ้ำ"
WEB.mkdir(exist_ok=True)
HOOK = '''
_dl = ft.download
def _cached_dl(url):
    import pickle, hashlib
    p = Path(r"%s") / (hashlib.sha1(url.split("#")[0].encode()).hexdigest() + ".pkl")
    if not p.exists():
        p.write_bytes(pickle.dumps((url, _dl(url))))
    return pickle.loads(p.read_bytes())[1]
ft.download = _cached_dl
''' % WEB
MARK = 'exec(compile(ft_src, "fetch_text.py", "exec"), ft.__dict__)\n'


def rules(src: Path, name: str) -> Path:
    t = src.read_text(encoding="utf-8")
    assert t.count(MARK) == 1
    (H / "_ลอง").mkdir(exist_ok=True)
    p = H / "_ลอง" / f"{name}.py"
    p.write_text(t.replace(MARK, MARK + HOOK), encoding="utf-8")
    return p


def run(args):
    job, rule, name, attempt = args
    d = OUT / name / f"{job.parent.parent.name[:4]}_{job.name}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    shutil.copytree(job / "in", d / "in")
    for f in ("_form_answer.json", "_form_web.json", "_form_job.json"):
        if (job / f).exists():
            shutil.copy(job / f, d / f)
    i = json.loads((d / "_form_job.json").read_text(encoding="utf-8-sig"))
    i["attempt"] = attempt
    (d / "_form_job.json").write_text(json.dumps(i, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", str(rule), "after", str(d)], cwd=d, capture_output=True, timeout=300)
    (d / "log.txt").write_bytes(r.stdout + r.stderr)
    if not (d / "_form_result.json").exists():
        return d, {"พัง": r.stderr.decode("utf8", "replace")[-900:]}
    res = json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
    if "error" in res:
        return d, {"สั่งใหม่": res["error"], "retry": res["retry"]}
    out = {Path(f["name"]).name.split("-")[0]: f["json"] for f in res["files"] if "json" in f}
    for f in res["files"]:
        if "text" in f:
            p = d / "out" / f["name"]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(f["text"], encoding="utf-8")
    (d / "ผล.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return d, out


if __name__ == "__main__":
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    jobs = [p.parent for k in ("แล็บ1", "แล็บ2") for p in sorted((H.parent / k / "งาน").glob("*/_form_answer.json")) if want in str(p)]
    old, new = rules(H.parent / "แล็บ2/53.rules.แล็บ", "เดิม"), rules(H / "53.rules.ซ่อม", "ซ่อม")
    real = lambda j: int(j.name[-1])  # noqa: E731
    run((jobs[0], old, "เดิม", 2))
    with ThreadPoolExecutor(1) as ex:  # ทีละงาน: หน้าเดียวกันหลายงานใช้ที่เก็บเดียวกัน
        O = dict(zip(jobs, ex.map(run, [(j, old, "เดิม", real(j)) for j in jobs])))
        O2 = dict(zip(jobs, ex.map(run, [(j, old, "เดิม_รับเลย", 2) for j in jobs])))
        N = dict(zip(jobs, ex.map(run, [(j, new, "ซ่อม", real(j)) for j in jobs])))
    def ok(o):
        d = o.get("_ข้อเท็จจริงกิ่ง")
        return {f["รหัส"]: f for f in d["ข้อเท็จจริง"] if f["ตรวจคำยก"] == "ตรง"} if d else {}
    tot = [0, 0, 0, 0]
    for j in jobs:
        ans = json.loads((j / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
        n = sum(len(b["ข้อเท็จจริง"]) for b in ans["กิ่ง"])
        a, b2, c = O[j][1], O2[j][1], N[j][1]
        tot = [x + y for x, y in zip(tot, (n, len(ok(a)), len(ok(c)), 0))]
        gone = [k for k in ok(b2) if k not in ok(c)]
        print(f"\n== {j.parent.parent.name} {j.name} · AI ให้ {n} · เดิมผ่าน {len(ok(a))}{' (สั่งใหม่ทั้งงาน)' if 'สั่งใหม่' in a else ''} · ซ่อมผ่าน {len(ok(c))}{' (สั่งใหม่ทั้งงาน)' if 'สั่งใหม่' in c else ''}" + (f" · หายจากเดิม {gone}" if gone else ""))
        for x in (a, b2, c):
            if "พัง" in x:
                print("   พัง", x["พัง"])
        if "สั่งใหม่" in c:
            print("   เหตุ", c["สั่งใหม่"][:400])
            continue
        d = c.get("_ข้อเท็จจริงกิ่ง") or {}
        for r in d.get("กิ่ง", []):
            print("  ", r["รหัส"], r["ผล"], "|", r["สถานะหลักฐาน"], "|", r["ข้อเท็จจริง"], "|", r["คำตอบสั้น"][:110])
        for h in d.get("พบแต่ตรวจไม่ได้", []):
            print("   รอ", h["รหัส"], h["ซ่อมด้วย"] or "-", h["เหตุ"][:170])
        for x in d.get("โปรแกรมปรับให้", []):
            print("   ปรับ", x[:150])
    print("\nรวม AI ให้", tot[0], "เดิมผ่าน", tot[1], "ซ่อมผ่าน", tot[2], "· สั่งใหม่ทั้งงาน เดิม", sum("สั่งใหม่" in O[j][1] for j in jobs), "ซ่อม", sum("สั่งใหม่" in N[j][1] for j in jobs))
