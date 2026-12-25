"""0 token · ตัวดึงเดิม vs ที่แก้ · หน้า OR + หน้า HTML ทุกหน้าในคลังแล็บ 3 · บรรทัดนอกตารางต้องเหมือนเดิม"""
import glob, pickle, sys, types  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import แก้ตาราง  # noqa: E402
old_src = (H / "เดิม_fetch_text.py").read_text(encoding="utf-8")


def mod(src):
    m = types.ModuleType("fetch_text")
    exec(compile(src, "fetch_text.py", "exec"), m.__dict__)
    return m


A, B = mod(old_src), mod(แก้ตาราง.patch(old_src))
pages = [("OR", Path(sys.argv[1]).read_bytes(), "text/html; charset=utf-8")] if len(sys.argv) > 1 else []
for f in sorted(glob.glob(str(H.parent.parent / "แล็บ3_ซ่อม/หน้าเว็บ/*.pkl"))):
    url, got = pickle.loads(Path(f).read_bytes())
    raw, kind = got[0], got[1]
    if raw and raw[:5] != b"%PDF-" and A.is_html(raw, kind):
        pages.append((url[:90], raw, kind))
same = 0
for name, raw, kind in pages:
    a, b = A.html_text(raw, kind), B.html_text(raw, kind)
    if a == b:
        same += 1
        continue
    la, lb = a.split("\n"), b.split("\n")
    plain_a = [x for x in la if not x.startswith("|")]
    plain_b = [x for x in lb if not x.startswith("|")]
    print(f"\n== {name} · บรรทัดนอกตารางเหมือนเดิม: {plain_a == plain_b} · แถวตาราง {sum(x.startswith('|') for x in la)} → {sum(x.startswith('|') for x in lb)}")
    diff = [(x, y) for x, y in zip([x for x in la if x.startswith("|")], [y for y in lb if y.startswith("|")]) if x != y]
    for x, y in diff[:4]:
        print("  เดิม:", x[:230], "\n  ใหม่:", y[:230])
    if name == "OR":
        for y in lb:
            if "วัน - เวลา" in y or "03-12-2569" in y:
                print("  >>", y[:400])
print(f"\nหน้า HTML {len(pages)} · เหมือนเดิมทุกตัวอักษร {same}")
