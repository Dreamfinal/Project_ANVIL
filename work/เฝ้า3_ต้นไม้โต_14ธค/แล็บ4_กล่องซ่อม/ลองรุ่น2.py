"""ใบรอซ่อมจริงของ 3 ข่าวในโรงงานแล็บ · 0 token: คำตอบเดิมของ Luna ผ่านด่านรุ่น 2 · --จริง [ชื่อข่าว]: ถาม Luna ใหม่ 1 ข่าว (ค่าเริ่ม ไข่ · 15 ธ.ค. น้ำมัน)"""
import importlib.util, json, sys  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
load = lambda n, p: (lambda s: (lambda m: (s.loader.exec_module(m), m)[1])(importlib.util.module_from_spec(s)))(importlib.util.spec_from_file_location(n, p))  # noqa: E731
O = load("off", H / "ลองออฟไลน์.py")
code = {"น้ำมัน": "a3d0f8a69d", "ไข่": "fd3bc9c100", "OpenAI": "7b46369d8f"}


def piece(nid):
    """ชิ้นที่ 5.3 ส่งออกจริง เป็นผลของกติกา (ให้ lay วางเป็นขาเข้าของ 5.3ข)"""
    src = H / "ผลรัน" / nid / "b_v2w3_53-out"
    (src / "_form_job.json").write_text((H / "งานดิบ" / f"{nid}-1/_form_job.json").read_text(encoding="utf-8-sig"), encoding="utf-8")
    return src, {"files": [{"name": f"{nid}/{p.relative_to(src).as_posix()}", "from": p.relative_to(src).as_posix()}
                           for p in sorted(src.rglob("*")) if p.is_file() and p.name not in ("_form_job.json", "_data-1.json")]}


def show(name, nid, how, d):
    print(f"\n== {name}\n{how}")
    for x in json.loads(next((H / "ออฟไลน์/56" / d / "in/รับ").glob("_ซ่อมกิ่ง-*.json")).read_text(encoding="utf-8"))["ข้อ"]:
        print(f"  {x['รหัส']} {x['งาน']} → {x['ผล']}\n     เดิม: {x['ข้อความเดิม']}\n     ใหม่: {x['ข้อความใหม่']}\n     ยกใหม่ ({len(x['คำยกใหม่'])}): {x['คำยกใหม่']}\n     ตัด: {x['ส่วนที่ตัด']}")


if "--จริง" not in sys.argv:
    WHO = {"OpenAI": ("ไม่มี", "Quartz"), "ไข่": ("สำนักงานนโยบายและยุทธศาสตร์การค้า", "ไม่มี"), "น้ำมัน": ("สำนักงานนโยบายและแผนพลังงาน", "ไม่มี")}
    for name, nid in code.items():
        src, res = piece(nid)
        log = {x["รหัส"]: x for x in json.loads(next((H / "ผลรัน" / nid / "b_lab_53k-out").glob("_ซ่อมกิ่ง-*.json")).read_text(encoding="utf-8"))["ข้อ"]}
        who, media = WHO[name]
        rep = lambda sheet: [{"รหัส": h["รหัส"], "คำยกใหม่": log[h["รหัส"]]["คำยกใหม่"], "ส่วนที่คำยกไม่ได้บอก": log[h["รหัส"]]["ส่วนที่ตัด"], "ผู้พูดหรือผู้ออกข้อมูล": who,  # noqa: E731
                              "ชื่อสื่อข่าวในข้อความเดิม": media, "ข้อความใหม่": log[h["รหัส"]]["ข้อความใหม่"] or "ไม่มี"} for h in sheet]
        _, b4, af, six, how = O.run5b(src, nid, res, f"รุ่น2-{nid}", rep)
        show(name, nid, how, f"รุ่น2-{nid}")
        for b in af["กิ่ง"]:
            print("  กิ่ง", b["รหัส"], b["ผล"], b["สถานะหลักฐาน"], "| ช่องว่าง:", b["ช่องว่าง"][-420:])
else:
    L = load("lab1", H.parent / "แล็บ1/แล็บ.py")
    L.H, L.LEDGER = H, H / "บัญชีโทเคน.jsonl"
    name = next((a for a in sys.argv[1:] if a in code), "ไข่")
    nid, run = code[name], "รุ่น2จริง" if name == "ไข่" else f"รุ่น2จริง-{name}"
    src, res = piece(nid)
    ask = lambda sheet: L.luna(f"รุ่น2-{name}", (H / "ใหม่/53ข.AGENTS.md").read_text(encoding="utf-8") + "\n\n" + (H / "ออฟไลน์/53ข" / run / "_prompt.txt").read_text(encoding="utf-8"),  # noqa: E731
                               json.loads((H / "ใหม่/53ข.schema.json").read_text(encoding="utf-8")))["record"]["แถว"]
    if "--ดูก่อน" in sys.argv:
        ask = lambda sheet: sys.exit(f"{name}: จะถาม Luna {len(sheet)} ข้อ " + str([(h["รหัส"], h["ซ่อมด้วย"]) for h in sheet]) + f" · คำสั่ง {len((H / 'ออฟไลน์/53ข' / run / '_prompt.txt').read_text(encoding='utf-8')):,} ตัวอักษร")  # noqa: E731
    _, b4, af, six, how = O.run5b(src, nid, res, run, ask)
    show(f"{name} (ถามใหม่)", nid, how, run)
    for b in af["กิ่ง"]:
        print("  กิ่ง", b["รหัส"], b["ผล"], b["สถานะหลักฐาน"], b["ข้อเท็จจริง"], "| ช่องว่าง:", b["ช่องว่าง"][-420:])
    print("token ในบัญชีสคริปต์", L.spent())
