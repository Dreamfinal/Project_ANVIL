"""ถาม Luna จริงเฉพาะกล่องแตกกิ่ง · python ลองแตก.py [--go] · ใช้โค้ด before/after จริงของกล่อง"""
import json, sys  # noqa: E401
from pathlib import Path
import เดินปลอม as W
import importlib.util
H = Path(__file__).resolve().parent
O = H.parent / "ลองแตก"
sp = importlib.util.spec_from_file_location("step1", H.parent / "ขั้น1_ตัดกิ่งอ่อน/ถาม.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)  # noqa: E702
C = A.C
C.H, C.BOOK, C.HALT = O, O / "บัญชีโทเคน.jsonl", 143_000
GO = "--go" in sys.argv
P = H.parent / "รันDev/ผล/53cut-1-out"
guide, schema = (H / "ใหม่/แตก.AGENTS.md").read_text(encoding="utf-8"), json.loads((H / "ใหม่/แตก.schema.json").read_text(encoding="utf-8"))
NEWS = {"Puma": "49d3db1fa8", "SET": "471a880b57", "โซลาร์": "7596b36dd5", "ไข่ไก่": "fd3bc9c100"}
keep = {}


def state(name, nid):
    """ชิ้นหลังกล่องตัดกิ่งอ่อน · Puma ของจริงจาก Dev · ที่เหลือเจาะจริงจากแล็บ 4 ตัดด้วยคำตอบปลอม (เก็บหมด)"""
    if name == "Puma":
        f = {p.relative_to(P).as_posix(): p.read_bytes() for p in P.rglob("*") if p.is_file()}
        return {n.split("/", 1)[1] if n.startswith(nid + "/") else n: t for n, t in f.items()}
    d = W.W / f"แตก{name}-1-แตก/in/รับ"
    if not d.exists():
        W.walk(nid, f"แตก{name}", {}, {})
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file()}


for name, nid in NEWS.items():
    files = state(name, nid)

    def luna(prompt, _f, name=name):
        (O / f"{name}.คำสั่ง.md").write_text(prompt, encoding="utf-8")
        print("   คำสั่ง", len(guide) + len(prompt), "ตัวอักษร")
        if not GO:
            raise SystemExit if False else KeyError("ดูก่อน")
        if C.spent() + 30_000 > C.HALT:
            sys.exit(f"หยุด ใกล้เส้น {C.spent():,}")
        a = C.ask(name, guide + "\n\n---\n" + prompt, schema, "gpt-6-luna")
        (O / f"{name}.ตอบ.json").write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding="utf-8")
        return a
    print(f"\n######## {name}")
    try:
        port, out, _, err = W.box("แตก", files, f"ลองแตก-{name}", luna)
    except KeyError:
        continue
    b = W.J(out, "_ต้นไม้-")
    print("→", port, err, "\n  " + "\n  ".join(b["บันทึก"]))
    for q in b["กำลังเจาะ"] + b["คิว"]:
        print("   คิว", q["รหัส"], q["ชนิด"], "←", q["แม่"], "|", q["คำถาม"], "| ต้นทาง:", q["ใบค้น"]["ต้นทางแบบไหน"], "| ค้น:", q["ใบค้น"]["คำค้น"])
    print("   token รวม", f"{C.spent():,}", flush=True)
