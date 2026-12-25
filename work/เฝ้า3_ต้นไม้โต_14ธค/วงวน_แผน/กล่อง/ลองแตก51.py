"""แตกกิ่งในกิ่งแบบ 5.1 กับกิ่งที่เจาะได้จริง · python ลองแตก51.py [--go]"""
import importlib.util, json, sys  # noqa: E401
from pathlib import Path
import เดินปลอม as W
H = Path(__file__).resolve().parent
O, LAB = H.parent / "แตกแบบ51", H.parent / "แล็บเจาะ/ผล"
sp = importlib.util.spec_from_file_location("step1", H.parent / "ขั้น1_ตัดกิ่งอ่อน/ถาม.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)  # noqa: E702
C = A.C
C.H, C.BOOK, C.HALT = O, O / "บัญชีโทเคน.jsonl", 230_000
guide, schema = (H / "ใหม่/แตก.AGENTS.md").read_text(encoding="utf-8"), json.loads((H / "ใหม่/แตก.schema.json").read_text(encoding="utf-8"))
tree = lambda d: {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file()}  # noqa: E731


def result_files(job):
    out = {}
    for x in json.loads((job / "_form_result.json").read_text(encoding="utf-8"))["files"]:
        out[x["name"].split("/", 1)[1]] = x["text"].encode() if "text" in x else json.dumps(x["json"], ensure_ascii=False).encode() if "json" in x else (job / x["from"]).read_bytes()
    return out


for name in [a for a in sys.argv[1:] if not a.startswith("--")] or ("OpenAI", "SET", "ไข่ไก่", "โซลาร์"):
    files = result_files(W.W / "โซลาร์-เปิดPDF") if name == "โซลาร์" else tree(LAB / f"{name} สำรอง-53k")
    if name == "OpenAI":
        n = next(k for k in files if k.startswith("_ข้อเท็จจริงกิ่ง-"))
        d = json.loads(files[n])
        d["ข้อเท็จจริง"] = [f for f in d["ข้อเท็จจริง"] if f["รหัส"] not in ("B2-2", "B2-3")]
        for r in d["กิ่ง"]:
            if r["รหัส"] == "B2":
                r["คำตอบสั้น"] = next(f["ข้อความ"] for f in d["ข้อเท็จจริง"] if f["รหัส"] == "B2-1")
        files[n] = json.dumps(d, ensure_ascii=False).encode()
    print(f"\n######## {name}")
    port, files, _, err = W.box("ตัด", files, f"แตก51-{name}-ตัด", lambda p, f: W.cut_rows(p, []))
    assert port == "ตัดแล้ว", err

    def luna(prompt, _f, name=name):
        (O / f"{name}.คำสั่ง.md").write_text(prompt, encoding="utf-8")
        print("   คำสั่ง", len(guide) + len(prompt), "ตัวอักษร ·", prompt.splitlines()[-1])
        if "--go" not in sys.argv:
            raise KeyError
        if C.spent() + 30_000 > C.HALT:
            sys.exit(f"หยุด ใกล้เส้น {C.spent():,}")
        a = C.ask(name, guide + "\n\n---\n" + prompt, schema, "gpt-6-luna")
        (O / f"{name}.ตอบ.json").write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding="utf-8")
        return a
    try:
        port, out, _, err = W.box("แตก", files, f"แตก51-{name}", luna)
    except KeyError:
        continue
    b = W.J(out, "_ต้นไม้-")
    a = json.loads((O / f"{name}.ตอบ.json").read_text(encoding="utf-8"))
    a = a.get("record", a)["แถว"]
    print("→", port, err, "· แถว", len(a), "มีคำถาม", sum(bool(r["คำถาม"].strip()) for r in a))
    print("  " + "\n  ".join(x for x in b["บันทึก"] if f"รอบ {b['รอบ']} · " in x and ("หยิบ" in x or "ไม่ตาม" in x)))
    for i, q in enumerate(b["กำลังเจาะ"] + b["คิว"]):
        if q["ชนิด"] == "ลูก":
            print("  ", "▶" if i < len(b["กำลังเจาะ"]) else " ", q["รหัส"], "←", q["แม่"], f"[{q['ทิศ']}]", q["คำถาม"], "\n        ได้:", q["ความต้องการแฝง"], "| เอกสาร:", q["ใบค้น"]["ต้นทางแบบไหน"])
    print("   token รวม", f"{C.spent():,}", flush=True)
