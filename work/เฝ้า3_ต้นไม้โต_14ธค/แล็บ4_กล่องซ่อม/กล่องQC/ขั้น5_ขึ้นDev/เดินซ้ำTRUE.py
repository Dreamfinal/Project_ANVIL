"""0 token · ข่าว TRUE ซ้ำด้วยคำตอบจริงของ Terra และ 6.2 กับกติกาหลังแก้ 5 จุด"""
import json, sys  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
import ทดสอบ61 as T  # noqa: E402
src = (H.parent / "ทดสอบจริง.py").read_text(encoding="utf-8")
g = {"__file__": str(H.parent / "ทดสอบจริง.py")}
exec(compile(src[:src.index("\nbad = []")], "ทดสอบจริง", "exec"), g)
C, A = "95dffecc72", H / "ผล"
rd = lambda d: {p.relative_to(A / d).as_posix(): p.read_bytes() for p in (A / d).rglob("*") if p.is_file()}  # noqa: E731
job = g["lay"](rd("p_v2w3_56_out"), "ผลกิ่ง", "TRUE61", C)
print(T.rule(job, "before")[0])
pr = json.loads((job / "_form_before.json").read_text(encoding="utf-8"))["prompt"]
asked = __import__("re").findall(r"^- รหัส (\S+) · หน้า (\S+)", pr, __import__("re").M)
print("ถาม", asked)
old = json.loads((A / f"p_v2w3_61_out/ก่อนตรวจ/_QC-{C}.json.เดิม").read_text(encoding="utf-8"))
ans = [{"รหัส": k, "ส่วน": q["ส่วน"] or [{"ท่อน": q["เดิม"], "บรรทัด": [], "คำในหน้า": "", "ผล": "หน้าบอก", "เหตุผล": "สมมติ"}]} for k, q in old.items() if not k.startswith("P")]
(job / "_form_answer.json").write_text(json.dumps({"port": "ตรวจแล้ว", "record": {"ข้อ": ans}}, ensure_ascii=False), encoding="utf-8")
out, r = T.rule(job, "after")
print(out, r.get("error", ""))
nxt = {x["name"].split("/", 1)[1]: x["text"].encode() if "text" in x else (job / x["from"]).read_bytes() for x in r["files"]}
qc = json.loads(nxt[f"ก่อนตรวจ/_QC-{C}.json.เดิม"])
for k, q in qc.items():
    print(f"  {k:5}{old[k]['ตัดสิน']} → {q['ตัดสิน']}", ("| หน้าว่า: " + q["หน้าว่า"]) if q["หน้าว่า"] else "", "|", q["ประโยค"][:90])
job2 = g["lay"](nxt, "ตรวจแล้ว", "TRUE62", C)
print(T.rule(job2, "before", "62")[0])
a = {"port": "หลักฐาน", "record": {"แก่นข่าวสำรอง": "" if f"_แก่นข่าว-{C}.json" in nxt else "แก่นข่าวที่เขียนแทนจากข้อที่ผ่านแล้วในชิ้นนี้",
     "คัด": [{"รหัส": k, "กอง": "ผ่าน", "ถ้อยคำที่ใช้ได้": "", "เงื่อนไข": "", "เหตุผล": ""} for k, q in qc.items() if q["ตัดสิน"] != "ระงับ"],
     "ข่าวต้นทาง": [{**{f: x.get(f, "") for f in ("รหัส", "ข้อความ", "ผู้พูด", "คำยก", "ชนิด", "ถ้อยคำที่ใช้ได้", "เงื่อนไข")}, "กอง": "ข่าวต้นทางรายงาน"} for x in json.loads((A / f"p_v2w3_62_out/_ข้อเท็จจริงข่าวต้นทาง-{C}.json").read_text(encoding="utf-8"))["ข้อเท็จจริง"]],
     "ช่องว่างที่ห้ามเขียนเกิน": []}}
(job2 / "_form_answer.json").write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
out, r2 = T.rule(job2, "after", "62")
print(out, r2.get("error", ""))
fin = {x["name"].split("/", 1)[1]: x["text"] if "text" in x else (job2 / x["from"]).read_text(encoding="utf-8-sig", errors="replace") for x in r2["files"]}
print("\n".join(x[:520] for x in fin[f"ผลคัดหลักฐาน-{C}.md"].splitlines() if x.startswith(("- **R", "- **B", "- หัวข้อ", "## "))))
print("ป้ายไม่พบในต้นฉบับ:", [(n, t.count("ไม่พบในต้นฉบับ")) for n, t in fin.items() if "ไม่พบในต้นฉบับ" in t and not n.startswith(("ต้นฉบับ", "ข้อเสนอเดิม")) and not n.endswith(".เดิม")])
left = [(n, ln.strip()[:120]) for n, x in fin.items() if n.endswith((".md", ".json")) and not n.startswith(("ต้นฉบับ", "ข้อเสนอเดิม")) for ln in x.splitlines() if ("ห้ามใช้เป็นข้อเท็จจริง" in ln or "ไม่พบในต้นฉบับ" in ln) and ("B7-1" in ln or "B7-2" in ln)]
print("B7-1 B7-2 ยังถูกห้ามใช้:", left or "ไม่มี", "· ผิด", len(left))
