"""แก้ลำต้น 6 · ฉบับแก้ด้วยมือ ทองโลก รอบ 1 (กฎ: กฎล็อก.md)

ส่วนที่ผมเขียนแทน AI: คนยกคำ_มือ.json (ข้อเท็จจริงใหม่จากหน้าที่ถึงลำต้นแล้ว) · คนเขียน_มือ.json (คู่ตัวเลข ตอบได้เพิ่ม ยังตอบไม่ได้ ช่องว่าง)
ส่วนที่โปรแกรมทำ (ฟังก์ชันจากกติกา 0b6df2cd24 = สำรอง/ลำต้นย่อย_ก่อนแก้5 ไม่แก้): quote_gap() ตรวจคำยก · short_answer() ประกอบคำตอบสั้น
ไม่แตะชุดแช่แข็ง: สำเนาไปที่ แก้6_มือ/ฉบับแก้/<รหัส>/ · ไม่ใช้ AI
ใช้: python สร้างฉบับแก้.py                      (ทองโลก ร1 · ไฟล์มือที่ แก้6_มือ/)
     python สร้างฉบับแก้.py <รอบ> <รหัส> <โฟลเดอร์มือ>  (เช่น 3 e4359b0b98 ทองนิวยอร์ก_ร3)
คนยกคำ_มือ.json: รหัสที่มีอยู่แล้ว = แทนข้อเดิม (3.20 เขียนใหม่) · รหัสใหม่ = ต่อท้าย · ทุกข้อผ่าน quote_gap + กฎ 2
"""
import ast
import json
import re
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
W = H.parent
ARGS = sys.argv[1:]
RND, K, HAND = (int(ARGS[0]), ARGS[1], H / ARGS[2]) if ARGS else (1, "767159b5f1", H)
SRC = W / "ชุดแช่แข็ง_ลำต้น" / f"รอบ{RND}" / K
DST = H / ("ฉบับแก้" if RND == 1 else f"ฉบับแก้_ร{RND}") / K
RULES = W / "สำรอง" / "ลำต้นย่อย_ก่อนแก้5" / "ลำต้นย่อย.rules.py"
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731

# ---- ดึงฟังก์ชันของกติกาจริงมาใช้ตรง ๆ (ไฟล์กติการันงานทันทีตอน import จึงหยิบเฉพาะนิยาม) ----
NEED_F = {"flat", "quote_parts", "quote_gap", "num_of", "nums_in", "fmt", "short_answer"}
NEED_V = {"CHECKS", "KINDS", "QUOTE_PARTS_MAX", "QUOTE_PART_MIN", "QUOTE_MAX", "_FLAT", "_THAI_MARKS", "s", "IDREF", "NUM", "PAIR_MAX"}
tree = ast.parse(RULES.read_text(encoding="utf-8"))
keep = []
for n in tree.body:
    if isinstance(n, ast.FunctionDef) and n.name in NEED_F:
        keep.append(n)
    elif isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in NEED_V for t in n.targets):
        keep.append(n)
G = {"re": re, "unicodedata": __import__("unicodedata")}
exec(compile(ast.Module(body=keep, type_ignores=[]), str(RULES), "exec"), G)
missing = (NEED_F | NEED_V) - set(G)
if missing:
    sys.exit(f"หาไม่เจอในกติกา: {missing}")

# ---- สำเนา ----
if DST.exists():
    shutil.rmtree(DST)
shutil.copytree(SRC, DST)
facts_p = DST / f"_ข้อเท็จจริงลำต้น-{K}.json"
facts = J(facts_p)
src = facts["แหล่ง"]

# ---- 3.20 คนยกคำ (มือ) → โปรแกรมตรวจคำยก + กฎ 2 (ตัวเลขในคำอธิบายต้องอยู่ในคำยก) ----
cut = J(HAND / "คนยกคำ_มือ.json")
ok = True
for f in cut:
    pages = [(DST / x).read_text(encoding="utf-8") for x in src[f["แหล่ง"]]["ไฟล์ต้นฉบับ"]]
    gap = G["quote_gap"](f["คำยก"], pages)
    extra = sorted(G["nums_in"](f["ข้อความ"]) - G["nums_in"](f["คำยก"]))
    print(f"{f['รหัส']}: quote_gap={'ตรง' if not gap else gap} · ตัวเลขในคำอธิบายที่ไม่อยู่ในคำยก={extra or 'ไม่มี'} · ยาว {len(f['คำยก'])}")
    if gap or extra or len(f["คำยก"]) > G["QUOTE_MAX"]:
        ok = False
    f["ตรวจคำยก"] = "ตรง" if not gap else "ไม่พบในต้นฉบับ"
if not ok:
    sys.exit("ข้อเท็จจริงใหม่ไม่ผ่านตัวตรวจ → แก้คนยกคำ_มือ.json ก่อน (ไม่ส่งกรรมการ)")
old = {f["รหัส"]: i for i, f in enumerate(facts["ข้อเท็จจริง"])}
for f in cut:
    if f["รหัส"] in old:
        facts["ข้อเท็จจริง"][old[f["รหัส"]]] = f
        print(f"{f['รหัส']}: แทนข้อเดิม (3.20 เขียนใหม่)")
    else:
        facts["ข้อเท็จจริง"].append(f)
facts_p.write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")

# ---- 3.21 คนเขียน (มือ) → โปรแกรมประกอบคำตอบสั้น ----
rec = J(HAND / "คนเขียน_มือ.json")
notes = []
by_id = {f["รหัส"]: f for f in facts["ข้อเท็จจริง"]}
short, pair_note = G["short_answer"](rec, by_id, notes)
print(pair_note, "· โปรแกรมตัด:", notes or "ไม่มี")
gaps = "\n".join(f"- {x}" for x in rec["ช่องว่างและข้อขัดกัน"])

md_p = DST / f"ผลเจาะ-{K}.md"
md = md_p.read_text(encoding="utf-8")


def put(text, head, body):
    new, n = re.subn(rf"(^## {re.escape(head)}\n)(.*?)(?=^## |\Z)", lambda m: m.group(1) + "\n" + body + "\n\n", text, flags=re.S | re.M)
    if n != 1:
        sys.exit(f"หาหัวข้อ {head} ไม่เจอ")
    return new


md = put(md, "คำตอบสั้น", short)
md = put(md, "ช่องว่างและข้อขัดกัน", gaps)
n = len(facts["ข้อเท็จจริง"])
md = re.sub(r"คนยกคำผ่าน \d+ ข้อ", f"คนยกคำผ่าน {n} ข้อ", md, count=1)
md = re.sub(r"ตรวจคำยก \(โปรแกรม\): ตรง \d+", f"ตรวจคำยก (โปรแกรม): ตรง {n}", md, count=1)
add = "\n".join(f"- **{f['รหัส']}** {f['ข้อความ']} · {f['ชนิด']} · แหล่ง {f['แหล่ง']} · คำยก: “{f['คำยก']}” · ตรวจคำยก: {f['ตรวจคำยก']}"
                for f in cut if f["หัวข้อ"] == "เกิดอะไรขึ้น" and f["รหัส"] not in old)
md = md.replace("## ทำไม / เบื้องหลัง", add + "\n\n## ทำไม / เบื้องหลัง", 1)
md = md.replace("# ผลเจาะ v2", "<!-- แก้6 ฉบับมือ: คำตอบสั้น · เกิดอะไรขึ้น (เพิ่มข้อ) · ช่องว่างและข้อขัดกัน · ส่วนอื่นคงเดิม (ข้อที่ 3.20 เขียนใหม่ยังเป็นข้อความเดิมในส่วนอื่น) -->\n# ผลเจาะ v2", 1)
md_p.write_text(md, encoding="utf-8")
print("\n## คำตอบสั้น (โปรแกรมประกอบ)\n" + short + "\n\n## ช่องว่างและข้อขัดกัน\n" + gaps)
print(f"\n→ {DST}")
