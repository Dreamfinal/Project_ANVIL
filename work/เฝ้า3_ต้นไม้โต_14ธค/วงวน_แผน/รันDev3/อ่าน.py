import json, sys  # noqa: E401
from pathlib import Path
C = sys.argv[1]; R = Path("ผล")  # noqa: E702
last = sorted(R.glob("53grow-*"), key=lambda p: int(p.name.split("-")[1]))[-1]
b = json.loads(next(last.glob("_ต้นไม้*")).read_text(encoding="utf-8")); print(last.name, "\n  " + "\n  ".join(b["บันทึก"]))  # noqa: E702
print("5.2:", *[(x["รหัส"], x["ทาง"], x.get("แม่"), x["คำถาม"]) for x in b["เลือก"]["กิ่ง"]], sep="\n  ")
for x in b["แถว"]:
    print("\n##", x["รหัส"], x["ผล"], "|", x["คำถาม"], "| ขาด:", x["ช่องว่าง"][:350])
    for f in b["ข้อเท็จจริง"]:
        if f["กิ่ง"] == x["รหัส"]:
            print("  ", f["รหัส"], "รอบ", f.get("รอบ"), f["ตรวจคำยก"], f.get("คัดลอกจาก", ""), "|", f["ข้อความ"], "\n       ", b["แหล่ง"][f["แหล่ง"]]["url"][:130])
for t in b.get("ตัดแล้ว", []):
    print("ตัด", t["กิ่ง"], t["เหตุ"], "|", t["คำถาม"], [f["ข้อความ"][:200] for f in t["ข้อเท็จจริง"]])
for h in b["พักไว้"]:
    print("พัก", h["กิ่ง"], "รอบ", h.get("รอบ"), h["เหตุ"][:200], "|", h["ข้อความ"][:150])
q = next((R / "61-1-out").rglob(f"_QC-{C}.json.เดิม"), None) if (R / "61-1-out").exists() else None
if q:
    for k, v in json.loads(q.read_text(encoding="utf-8")).items():
        print(" 6.1", k, v["ตัดสิน"], v["เหตุ"][:300])
print("6.2:", [p.name for p in R.glob("62-*")])
