"""แผนแก้ลำต้น 6 ขั้น 0: ขาเข้าของ 3.20 ทั้ง 7 ใบของขั้น 1 ผ่าน before ของคนยกคำได้ไหม (ไม่เรียก AI ไม่แตะแล็บ)

ขาเข้า = ชิ้นใน ชุดคนเขียน/บัญชีรอบN/<รหัส>/ ลบ _ข้อเท็จจริงคัด ออก (ตัวเดียวกับที่ ซ่อมชุดคนเขียน.py ใช้)
เช็ก: before ได้คำสั่ง (ไม่ใช่จอดหรือหยุด) · ไม่ใช่รอบค้นเพิ่ม · หน้าเว็บที่แนบให้ AI อ่าน = หน้าในชุดแช่แข็งของใบนั้นทุกไบต์
ใช้ตัวจำลองงานแบบ worker (Job) และกติกาในเครื่อง (ใหม่/ลำต้นย่อย · sha 0b6df2cd24) จากเทสต์ลำต้นย่อย

python ลองขาเข้า.py
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
W = H.parent
spec = importlib.util.spec_from_file_location("t35", W.parent / "เฝ้า3_ลำต้น_6ธค" / "ทดสอบ" / "ทดสอบ_ลำต้นย่อย.py")
t35 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t35)
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
assert sha(t35.RULES.read_bytes()).startswith("0b6df2cd24"), "กติกาในเครื่องไม่ใช่รุ่น 0b6df2cd24"
CUT = "_ข้อเท็จจริงคัด-{}.json"
TRY = [("โลก1", 1, "767159b5f1"), ("โลก3", 3, "767159b5f1"), ("นิวยอร์ก3", 3, "e4359b0b98"), ("คุมโลก2", 2, "767159b5f1"),
       ("คุมโซลาร์2", 2, "7596b36dd5"), ("คุมNvidia1", 1, "506213fe06"), ("คุมAirAsia1", 1, "8b1e0556de")]

bad = 0
for name, rnd, code in TRY:
    pieces = {p["data"]["folder"]: p for p in json.loads((W / "ชุดคนเขียน" / f"บัญชีรอบ{rnd}.json").read_text(encoding="utf-8"))}
    p = pieces[code]
    d = W / "ชุดคนเขียน" / f"บัญชีรอบ{rnd}" / code
    files = {it["name"]: (d / it["name"]).read_bytes() for it in p["items"]}
    assert all(sha(files[it["name"]]) == it["sha256"] for it in p["items"]), f"{name}: ไฟล์ขาเข้าไม่ตรง sha ในรายการ"
    files.pop(CUT.format(code))
    j = t35.Job(t35.RULES, t35.LABELS["คนยกคำ"], t35.IN_PORT["คนยกคำ"], t35.PORTS["คนยกคำ"], files, data=p["data"])
    try:
        b = j.run("before")
    finally:
        j.close()
    prompt, attach = b.get("prompt") or "", b.get("attach") or []
    pages = sorted(a for a in attach if "ต้นฉบับ/" in a)
    frozen = W / "ชุดแช่แข็ง_ลำต้น" / f"รอบ{rnd}" / code / "ต้นฉบับ"
    # ชุดแช่แข็ง = ขาออกของคนเขียน เก็บเฉพาะหน้าที่ข้อเท็จจริงอ้าง · หน้าที่ไม่ได้อ้างจึงไม่มีในชุดแช่แข็ง (ไม่ใช่ความต่าง)
    shown = {a.split("ต้นฉบับ/", 1)[1]: files[next(k for k in files if k.endswith("ต้นฉบับ/" + a.split("ต้นฉบับ/", 1)[1]))]
             for a in pages}
    kept = {f.name: f.read_bytes() for f in frozen.iterdir()} if frozen.exists() else {}
    diff = [n for n in kept if n in shown and sha(kept[n]) != sha(shown[n])]
    unshown = [n for n in kept if n not in shown]
    more = "ค้นเพิ่ม" in prompt and "หน้าที่นักค้นหามาเพิ่ม" in prompt
    ok = bool(prompt) and "error" not in b and "result" not in b and not more and not diff and not unshown and bool(pages)
    bad += not ok
    print(f"{name} (รอบ {rnd} · {code}): {'ผ่าน' if ok else 'หยุด'} · แนบ {len(attach)} ไฟล์ (หน้าเว็บ {len(pages)})"
          f" · หน้าในชุดแช่แข็ง {len(kept)} หน้า แนบครบ {not unshown} ตรงทุกไบต์ {not diff}"
          + (f" ไม่ตรง {diff}" if diff else "") + (f" ไม่ได้แนบ {unshown}" if unshown else "")
          + f" · รอบค้นเพิ่ม {more} · คำสั่ง {len(prompt):,} ตัวอักษร"
          + (f" · {b.get('error') or b.get('result')}" if not prompt else ""))
print(f"หยุด {bad} ใบ")
sys.exit(1 if bad else 0)
