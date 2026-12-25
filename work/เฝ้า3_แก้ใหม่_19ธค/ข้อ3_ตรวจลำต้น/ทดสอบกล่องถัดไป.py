"""ชิ้นที่ออกจาก 2.15 เดินผ่านกล่องที่เหลือได้ไหม (ขั้น before 0 token): 4.1 4.2 4.4 4.6 4.11 5.2 ตัวที่จะใช้จริง ไม่หยุดเพราะไฟล์ใหม่"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "วง")); from ทดสอบ import *
BOX.update({"4.1": "แตกกิ่ง", "4.2": "ตัดแต่งกิ่ง", "4.4": "นักเจาะกิ่ง", "4.11": "เลือกหุ้นก่อนดูราคา", "5.2": "บก.คัดหลักฐาน"}); CAP.update({"form_web_search": True, "form_web_pages": True, "form_ways": True})
def go(code):
    with zipfile.ZipFile(QZ) as z: qc = json.loads(z.read(f"{code}/ก่อน__QC"))
    f = piece(code); trunk = {k: v for k, v in f.items() if not k.startswith(BR)}; x, out, _ = job("2.15", code, trunk, "before", ed=Y)
    if "prompt" in x: x, out, _ = job("2.15", code, trunk, "after", say(asked(x), qc), attempt=2, ed=Y)
    extra = {k: v for k, v in out.items() if k not in trunk}; s = start(code); R = {}
    core = {k: v for k, v in s.items() if k.startswith(("_แก่นข่าว", "ใบแก่นข่าว", "_ห้อง"))}; full = {**s, **out}; pick = {k: v for k, v in full.items() if not k.startswith(("_ข้อเท็จจริงกิ่ง", "ผลกิ่ง"))}
    for no, files, ed, notes in (("4.1", {**out, **core}, DEV, 1), ("4.2", {k: v for k, v in pick.items() if not k.startswith(("_กิ่งที่เลือก", "ตัดแต่งกิ่ง"))}, DEV, 1), ("4.4", pick, None, 0), ("4.6", full, None, 0), ("4.11", full, DEV, 0)):
        y = job(no, code, files, "before", ed=ed, notes={N: "# x\n"} if notes else None)[0]; base = job(no, code, {k: v for k, v in files.items() if k not in extra}, "before", ed=ed, notes={N: "# x\n"} if notes else None)[0]; R[no] = "ผ่าน" if "error" not in y else "หยุดเหมือนเดิม" if "error" in base else "หยุดเพราะไฟล์ใหม่: " + y["error"][:160]
    y, o5, _ = job("5.1", code, full, "before", ed=Y)
    if "prompt" in y: ids = asked(y); y, o5, _ = job("5.1", code, full, "after", say(ids, qc), attempt=2, ed=Y)
    if "error" not in y: z = job("5.2", code, o5, "before", ed=DEV)[0]; R["5.2"] = "ผ่าน" if "error" not in z else z["error"][:160]
    else: R["5.2"] = "5.1 คำตอบเก่าไม่ครบ"
    return R
def sg(c):
    try: return go(c)
    except Exception as e: return {"พัง": f"{c} {type(e).__name__} {str(e)[:300]}"}  # noqa: BLE001
if __name__ == "__main__":
    with zipfile.ZipFile(QZ) as z: have = {x.split("/")[0] for x in z.namelist() if x.endswith("/ก่อน__QC")}
    S = Counter()
    with ProcessPoolExecutor(8) as ex:
        for r in ex.map(sg, [c for c in CODES if c in have][:int(sys.argv[1])]): S.update(r.items())
    for k, v in sorted(S.items()): print(k, v)
