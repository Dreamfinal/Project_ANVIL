"""ข่าวที่เฝ้า 1 ฉบับจบให้ผ่าน (คำตอบจริงของ Luna) + คำตอบเดิมของเฝ้า 2 v2 → ด่านโปรแกรมของ 1.1–1.5 เฝ้า 2 Dev รับได้ไหม และหัวหน้าตัดสินอย่างไร (0 token)
python ต่อทุกกล่อง.py <โฟลเดอร์กติกา f2> <ทะเบียน.md> <rows.pkl>"""
import sys, os; A = sys.argv[1:]; R0 = os.path.abspath("."); sys.path[:0] = [R0]; sys.argv = [sys.argv[0], "จบ"]
from สอบ6 import *
import pickle, glob; from collections import Counter
F2, NOTE = A[0], open(A[1], encoding="utf8").read(); rows, B = pickle.load(open(A[2], "rb"))
code = lambda b: (lambda p: compile(open(p, encoding="utf8").read(), p, "exec"))(glob.glob(f"{F2}/{b}/*.rules.py")[0])
CO = {b: code(b) for b in ("1.1", "1.2", "1.3", "1.4", "1.5")}; OUT = {}
for r in rows:
    if r["สถานะ"] == "DONE": OUT.setdefault(r["ข่าว"], {})[r["กล่อง"]] = r
def kept(c, b, *pre): return {n: B[s] for n, s in OUT.get(c, {}).get(b, {"ไฟล์": {}})["ไฟล์"].items() if n.split("/")[-1].startswith(pre)}
def go(b, files, now, ans=None):
    k = Job("2.3", "จบ", ["x"], files, {"ทะเบียนผู้อ่าน": NOTE}, now); k.code = CO[b]
    for n in files:
        if "/" in n: pass
    x = k.run("before")
    if ans is not None and "prompt" in x: x = k.answer(ans)
    k.close(); return x
def say(x): return "รับ" if "prompt" in x or "attach" in x else ("ทาง " + x["result"]["port"] if "result" in x else "ทาง " + x["port"] if "port" in x else "หยุด: " + str(x.get("error"))[:140])
_i = Job.__init__
def init(self, box, ed, ports, files, notes, now):  # ไฟล์ในโฟลเดอร์ย่อยต้องสร้างโฟลเดอร์ก่อน
    flat = {n: t for n, t in files.items() if "/" not in n}; _i(self, box, ed, ports, flat, notes, now)
    for n, t in files.items():
        if "/" in n: p = self.dir / "in/ข่าว" / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t if isinstance(t, bytes) else t.encode("utf-8"))
    f = self.dir / "_form_job.json"; d = json.loads(f.read_text(encoding="utf-8")); d["inputs"] = [f"in/ข่าว/{n}" for n in files]; f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
Job.__init__ = init
TAGS = {n.split("/")[1][:10]: n for n in z.namelist() if n.startswith("2.3ป้าย/")}; R, tok, _ = run_all(list(dict.fromkeys([*RAND, *(c for v in TW for c in v)]))); assert tok == 0
n = Counter(); ver = []
for c in [c for c in R if R[c]["port"] in OK]:
    j = job(c, 2); b = j.run("before"); r = b.get("result") or j.answer({"record": R[c]["a"], "port": "ทิ้ง"}); t = Job("2.3", "จบ", ["ติดป้ายแล้ว"], j.folder(r), {}, j.now); t.run("before"); r2 = t.answer(tag_answer(json.loads(z.read(TAGS[c])))); d = Job("2.5", "จบ", ["ไม่ซ้ำ", "ซ้ำ"], t.folder(r2), {"ข่าวที่ส่งต่อแล้ว v2": "# x\n"}, j.now); fs = d.folder(d.run("before")["result"])
    n["1.1", say(go("1.1", fs, j.now))] += 1; g = kept(c, "1.1", "_กลุ่มผู้อ่าน-")
    if not g or "1.2" not in OUT[c]: n["ไม่มีคำตอบเดิมของเฝ้า 2 (เฝ้า 1 เดิมไม่ได้ส่ง หรือ 1.1 จอด)"] += 1; continue
    n["1.2", say(go("1.2", {**fs, **g}, j.now))] += 1; f3 = {**fs, **g, **kept(c, "1.2", "_ผู้อ่าน-", "ใบด่านขนาด-")}; h = kept(c, "1.3", "_หัวหน้า-")
    if not h: n["1.3 ไม่มีคำตอบเดิม"] += 1; continue
    H0 = json.loads(next(iter(h.values()))); x = go("1.3", f3, j.now, {"record": H0["คำตอบ"], "port": "ไปเจาะ"}); n["1.3", say(x)] += 1; ver.append((x.get("port") or "หยุด", H0["คำสั่ง"], V[c]["หัวข่าว"][:95]))
    f4 = {**f3, **h}; n["1.4", say(go("1.4", f4, j.now))] += 1; q = kept(c, "1.4", "ใบงานผู้อ่าน-")
    if q: n["1.5", say(go("1.5", {**{f"ข้อมูลดิบ/{a}": v for a, v in f4.items()}, **q}, j.now))] += 1
for x in sorted(n.items(), key=str): print(x)
print("หัวหน้าพักข่าวที่เฝ้า 1 ฉบับจบให้ผ่าน:"); [print("  ", v[2]) for v in ver if v[0] == "หัวหน้าพัก"]
