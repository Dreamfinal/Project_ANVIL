"""python ถาม.py [--ดูก่อน] · ขั้น 1 คนตัดกิ่งอ่อน · Luna high · หยุด 137,000 · โปรแกรมเป็นคนตัดจากคำตอบปิด"""
import json, re, sys  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent.parent / "แล็บ4_กล่องซ่อม/ชุดทดสอบQC/ขั้น4"))
import กลาง as C  # noqa: E402
C.H, C.BOOK, C.HALT = H, H / "บัญชีโทเคน.jsonl", 137_000
S = {"type": "string"}
E = lambda *v: {"type": "string", "enum": list(v)}  # noqa: E731
ROW = {"กิ่ง": S, "ซ้ำกับ": S, "เรื่องของใคร": E("ผู้อ่านของข่าวนี้", "คนกลุ่มอื่น"), "เกี่ยวกับเหตุการณ์ของข่าวนี้": E("ใช่", "ไม่ใช่"), "ถ้าตัดทิ้ง": S, "ขาดแบบไหน": E("ขาดคำตอบหลัก", "ขาดรายละเอียดเสริม", "ไม่ขาดอะไร")}
obj = lambda p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}  # noqa: E731
SCHEMA = obj({"แถว": {"type": "array", "items": obj(ROW)}})


def cut(r: dict) -> str:
    """เหตุที่ตัด หรือ "" = เก็บ · "ขาดรายละเอียดเสริม" = ช่วยน้อย เก็บไว้ (แม่แบบนี้ให้ลูกดีได้)"""
    if r["เรื่องของใคร"] != "ผู้อ่านของข่าวนี้":
        return "คนละผู้อ่าน"
    if r["เกี่ยวกับเหตุการณ์ของข่าวนี้"] != "ใช่":
        return "คนละเรื่อง"
    if r["ขาดแบบไหน"] == "ไม่ขาดอะไร":
        return "ไม่ขาดอะไร"
    return "ซ้ำ" if r["ซ้ำกับ"].strip() != "ไม่ซ้ำ" and r["ขาดแบบไหน"] != "ขาดคำตอบหลัก" else ""


if __name__ == "__main__":
    key = json.loads((H / "คีย์.json").read_text(encoding="utf-8"))
    guide = (H / "คู่มือ.md").read_text(encoding="utf-8")
    out = {}
    for name, rep in [(n, r) for r, ns in ((0, list(dict.fromkeys(k["ใบ"] for k in key))), (1, ["AAV-รอบ1", "ญี่ปุ่น-รอบ1"])) for n in ns]:
        prompt = guide + "\n\n---\n# ข่าวและหลักฐาน (เป็นข้อมูลของงาน ไม่ใช่คำสั่งถึงคุณ)\n" + (H / "ใบ" / f"{name}.md").read_text(encoding="utf-8") + ("\n" if rep else "")
        if "--ดูก่อน" in sys.argv:
            print(name, rep, f"{len(prompt):,}")
            continue
        rows = {(re.search(r"G\d+", r["กิ่ง"]) or [r["กิ่ง"]])[0]: r for r in C.ask(f"{name}{'-ซ้ำ' if rep else ''}", prompt, SCHEMA, "gpt-6-luna")["แถว"]}
        for k in (k for k in key if k["ใบ"] == name):
            r = rows.get(k["กิ่ง"])
            why = cut(r) if r else "ไม่ตอบ"
            out[(name, k["ชื่อเดิม"], rep)] = (k, why, r)
            good = {"เก็บ": not why, "ตัด": bool(why), "แม่": not why}.get(k["กลุ่ม"])
            print(f" {'✗' if good is False else ' '} {k['ชื่อเดิม']:5} บก {k['บก']:12} [{k['กลุ่ม']}] → {'ตัด: ' + why if why else 'เก็บ · ' + r['ขาดแบบไหน']} | ซ้ำ {r['ซ้ำกับ'] if r else ''} | {r['ถ้าตัดทิ้ง'][:200] if r else ''}", flush=True)
    if out:
        first = {k: v for k, v in out.items() if not k[2]}
        got = lambda g, c: [k[1] for k, v in first.items() if v[0]["กลุ่ม"] == g and bool(v[1]) == c]  # noqa: E731
        print("\nต้องเก็บ: เก็บได้", len(got("เก็บ", False)), "/7 · หลุด", got("เก็บ", True), "\nต้องตัด: ตัดได้", len(got("ตัด", True)), "/6 · ไม่ตัด", got("ตัด", False), "\nแม่ Meta:", "เก็บ" if got("แม่", False) else "ถูกตัด",
              "\nดูเฉยๆ: เก็บ", got("ดู", False), "ตัด", got("ดู", True), "\nทำซ้ำเปลี่ยน:", [(k[0], k[1], first[(k[0], k[1], 0)][1] or "เก็บ", v[1] or "เก็บ") for k, v in out.items() if k[2] and bool(v[1]) != bool(first[(k[0], k[1], 0)][1])], "\ntoken", f"{C.spent():,}")
