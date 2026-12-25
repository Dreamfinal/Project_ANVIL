"""แผนแก้ลำต้น 4 ขั้น 2: before ของด่านยืนยันเหตุการณ์ (กติกาในเครื่อง) บน 42 ชิ้นแช่แข็งที่กรรมการตัดสินแล้ว · ไม่เรียก AI
ชุด = สภาพหลังแก้ 3ก: ชิ้นที่ 3ก เปลี่ยนใช้ ชุดคนเขียน/ซ่อมบัญชีรอบN ที่เหลือใช้ บัญชีรอบN (เฉพาะข่าวที่มีใบกรรมการ)
python ลองด่านก่อนรัน.py  → พิมพ์ต่อชิ้น: เป้าที่ถาม (หัวข่าว/ข้อ 1) · จำนวนข้อ · ขนาดคำสั่ง"""
import importlib.util
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
SET = H.parent / "ชุดคนเขียน"
spec = importlib.util.spec_from_file_location("t35", H.parents[1] / "เฝ้า3_ลำต้น_6ธค" / "ทดสอบ" / "ทดสอบ_ลำต้นย่อย.py")
t35 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t35)


def gate_set():
    """[(รอบ 1-3, ข่าว, ชุดที่ใช้, ชิ้น)] 42 ชิ้น"""
    judged = json.loads((H.parent / "กรรมการ_เขียน" / "ผล.json").read_text(encoding="utf-8"))
    out = []
    for n in (1, 2, 3):
        fixed = {p["data"]["folder"]: p for p in json.loads((SET / f"ซ่อมบัญชีรอบ{n}.json").read_text(encoding="utf-8"))}
        base = {p["data"]["folder"]: p for p in json.loads((SET / f"บัญชีรอบ{n}.json").read_text(encoding="utf-8"))}
        codes = sorted({v["ข่าว"] for v in judged.values() if v["รอบ"] == f"เขียนรอบ{n}"})
        for c in codes:
            name = f"ซ่อมบัญชีรอบ{n}" if c in fixed else f"บัญชีรอบ{n}"
            out.append((n, c, name, (fixed if c in fixed else base)[c]))
    return out


def files_of(name, p):
    d = SET / name / p["data"]["folder"]
    return {it["name"]: (d / it["name"]).read_bytes() for it in p["items"]}


if __name__ == "__main__":
    bad = 0
    for n, c, name, p in gate_set():
        j = t35.Job(t35.RULES, "3.22 ด่านยืนยันเหตุการณ์", "ยกคำแล้ว", t35.PORTS["ด่านยืนยันเหตุการณ์"], files_of(name, p), data=p["data"])
        r = j.run("before")
        j.close()
        ok = "prompt" in r and "## เรื่องหลักของข่าวนี้" in r["prompt"] and "- สิ่งที่บรรณาธิการอยากให้ยืนยัน" in r["prompt"]
        bad += not ok
        item = next((ln for ln in (r.get("prompt") or "").splitlines() if ln.startswith("- สิ่งที่บรรณาธิการ")), "")
        print(n, c, name, "ผ่าน" if ok else f"หยุด: {r.get('error') or r.get('result', {}).get('note')}",
              f"· ข้อ {r.get('prompt', '').count(chr(10) + '- T')} · คำสั่ง {len(r.get('prompt') or ''):,} ตัวอักษร · {item[:90]}")
    print("ชิ้นที่ไม่ได้คำสั่งครบ", bad)
