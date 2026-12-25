"""0 token · คำตอบดิบครั้งแรกของ 3 ข่าวใหม่ เดินผ่านกติกา 5.3 เดิมตัวจริง · ครั้งแรก = สั่งใหม่ไหม · ครั้งที่สอง = ถ้ารับคำตอบนี้เลยเหลือกี่ข้อ"""
import importlib.util, json, shutil  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location("walk", H.parent / "แล็บ3_ซ่อม/เดินซ้ำ.py")
W = importlib.util.module_from_spec(s); s.loader.exec_module(W)
W.OUT = H / "ออฟไลน์/เทียบเดิม"
old, new = W.rules(H.parent / "แล็บ2/53.rules", "เดิมจริง"), W.rules(H / "ใหม่/53.rules.py", "แล็บ4")
import sys
for j in sorted(x for x in (H / "งานดิบ").iterdir() if len(sys.argv) < 2 or x.name.startswith(sys.argv[1])):
    fake = H / "ออฟไลน์/ดิบ" / "x" / j.name   # W.run ใช้ชื่อโฟลเดอร์แม่สองชั้น
    if not fake.exists():
        shutil.copytree(j, fake)
    for what, r, a in (("เดิม ครั้งแรก", old, 1), ("เดิม ถ้ารับเลย", old, 2), ("ซ่อม (ก่อน 5.3ข)", new, 1)):
        _, o = W.run((fake, r, what.replace(" ", "_"), a))
        if "สั่งใหม่" in o or "พัง" in o:
            print(j.name, what, "→", "สั่งใหม่ทั้งงาน:", str(o.get("สั่งใหม่") or o)[:500])
        else:
            d = o["_ข้อเท็จจริงกิ่ง"]
            print(j.name, what, "→", [(f["รหัส"], f["ตรวจคำยก"], "มีชื่อสื่อ" if any(x in f["ข้อความ"] for x in ("WSJ", "Quartz", "BBC")) else "") for f in d["ข้อเท็จจริง"]], "ปรับ", (d.get("ตรวจไม่ผ่านหลังตอบสองครั้ง") or [])[:3])
