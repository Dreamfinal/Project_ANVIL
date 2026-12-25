"""0 token · เดินขั้น 4 ซ้ำด้วยคำตอบจริงของ Terra และ 6.2 ที่เก็บไว้ กับกติกาหลังแก้ 3 จุด
แบบ 1 คำตอบเดิมทุกข้อ (B4-2 ยังระงับ) · แบบ 2 สมมติ Terra เห็นบรรทัดวันมีผลแล้วให้ B4-2 ผ่าน · 6.2 แกล้งเว้นผู้พูด 8 ข้อแบบที่เกิดจริง"""
import json, sys  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent)]
sys.argv = ["x"]
import โรงงาน as O  # noqa: E402
import ทดสอบ61 as T  # noqa: E402
src = (H.parent / "ทดสอบจริง.py").read_text(encoding="utf-8")
g = {"__file__": str(H.parent / "ทดสอบจริง.py")}
exec(compile(src[:src.index("\nbad = []")], "ทดสอบจริง", "exec"), g)
C = O.CODE
files = {p.relative_to(H / "ชิ้น").as_posix(): p.read_bytes() for p in (H / "ชิ้น").rglob("*") if p.is_file()}
qc0 = json.loads((H / f"ผล/p_v2w3_61_out/ก่อนตรวจ/_QC-{C}.json.เดิม").read_text(encoding="utf-8"))
old = H / "ผล/p_v2w3_62_out"
R = json.loads((old / f"_ข้อเท็จจริงข่าวต้นทาง-{C}.json").read_text(encoding="utf-8"))["ข้อเท็จจริง"]
for mode in (1, 2):
    print(f"\n===== แบบ {mode}")
    job = g["lay"](files, "ผลกิ่ง", f"เดินซ้ำ61-{mode}", C)
    print(T.rule(job, "before")[0])
    pr = json.loads((job / "_form_before.json").read_text(encoding="utf-8"))["prompt"]
    print("มีบรรทัดวันมีผล November 19, 2026:", [x for x in pr.splitlines() if "November 19, 2026" in x or "This rule is effective" in x][:4])
    ans = []
    for k, q in qc0.items():
        if q["ส่วน"]:
            S = [{**p, "ผล": "หน้าบอก"} for p in q["ส่วน"]] if mode == 2 and k == "B4-2" else q["ส่วน"]
            ans.append({"รหัส": k, "ส่วน": S})
    (job / "_form_answer.json").write_text(json.dumps({"port": "ตรวจแล้ว", "record": {"ข้อ": ans}}, ensure_ascii=False), encoding="utf-8")
    out, r = T.rule(job, "after")
    print(out)
    nxt = {x["name"].split("/", 1)[1]: x["text"].encode() if "text" in x else (job / x["from"]).read_bytes() for x in r["files"]}
    job2 = g["lay"](nxt, "ตรวจแล้ว", f"เดินซ้ำ62-{mode}", C)
    T.rule(job2, "before", "62")
    a = g["fake62"](job2, None, C)
    a["record"]["ข่าวต้นทาง"] = [{**{f: x.get(f, "") for f in ("รหัส", "ข้อความ", "ผู้พูด", "คำยก", "ชนิด", "ถ้อยคำที่ใช้ได้", "เงื่อนไข")}, "กอง": "ข่าวต้นทางรายงาน"} for x in R]
    for x in a["record"]["ข่าวต้นทาง"]:
        if x["รหัส"] in ("R1", "R2", "R5", "R6", "R8", "R10", "R12"):
            x["ผู้พูด"] = ""
    (job2 / "_form_answer.json").write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
    out, r2 = T.rule(job2, "after", "62")
    print(out, "ผิด:", r2.get("error"))
    fin = {x["name"].split("/", 1)[1]: x["text"] if "text" in x else (job2 / x["from"]).read_text(encoding="utf-8-sig", errors="replace") for x in r2["files"]}
    O.check(json.loads(nxt[f"ก่อนตรวจ/_QC-{C}.json.เดิม"]), fin)
    for word in ("กำลังประมวลผลจากศูนย์ข้อมูล", "ยอดขายชิปในจีน", "ประกาศว่าจะขึ้นดอกเบี้ยอีก", "อินโดนีเซีย"):
        print("  คำ", word, "อยู่ใน", [n for n, t in fin.items() if word in t and n.endswith((".md", ".json")) and not n.startswith(("ต้นฉบับ/", "ข้อเสนอเดิม/"))])
    print("\n".join(x[:260] for x in fin[f"ผลกิ่ง-{C}.md"].splitlines() if "คำตอบสั้น" in x or x.startswith("| B")))
    print([x[:150] for x in fin[f"ผลคัดหลักฐาน-{C}.md"].splitlines() if x.startswith(("- **R1**", "- **R5**"))])
# R ที่เป็นความเห็นแต่ไม่บอกคนพูด ต้องยังถูกตีกลับ
x = next(x for x in a["record"]["ข่าวต้นทาง"] if x["ชนิด"] != "ข้อเท็จจริง"); x["ผู้พูด"] = ""  # noqa: E702
(job2 / "_form_answer.json").write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
print("\nความเห็นไม่มีคนพูด →", T.rule(job2, "after", "62")[1].get("error"))
