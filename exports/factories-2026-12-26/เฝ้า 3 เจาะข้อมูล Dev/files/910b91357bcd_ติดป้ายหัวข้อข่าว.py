"""ติดป้ายหัวข้อข่าว (เฝ้า 4 · กรุ๊ป "เช็กข่าวซ้ำก่อนเขียน" · โปรแกรม ไม่ใช้ AI · คุณTop 18 ธ.ค. 2569 เลือก "ใส่ถังความจำ 🛢
จำหัวข้อข่าวกิ่งที่ส่งไปเขียนแล้ว แบบเดียวกับเฝ้า 1")
ชิ้นงานหนึ่งชิ้น = ข่าวหนึ่งข่าวที่กล่องแตกข่าวส่งออกมา (ลำต้น <id> หรือกิ่ง <id>-B<n>)
เขียน _หัวข้อข่าว-<id>.json {"ข่าว", "ชนิด", "หัวข้อข่าว", "แก่น"} ให้เกต 🛢 ถัดไปอ่านช่อง "หัวข้อข่าว" · ส่งต่อทุกไฟล์ตรงทุกไบต์
  กิ่ง:  ข้อมูลดิบ/เรื่อง-<id>.md หัวข้อ "คำถามของเรื่องนี้" (แตกข่าวเขียน) · แก่น = "แก่นข่าวหลัก"
  ลำต้น: ใบงาน-<id>.md หัวข้อ "คำถามลำต้น" บรรทัด "คำถามหลัก:" · แก่น = _แก่นข่าว-<id>.json
หาหัวข้อไม่เจอ = ส่งต่อโดยไม่มีช่อง "หัวข้อข่าว" (เกตปล่อยไปทาง ใหม่ และเตือนว่าไม่ได้จด) ไม่เดาหัวข้อเอง"""
import json
import re
import shutil
import sys
from pathlib import Path

PORT = "ข่าว"
ID_RE = r"[0-9a-f]{10}(?:-B\d+)?"


def one_line(s) -> str:
    return " ".join(str(s or "").split())


def section(text: str, head: str) -> str:
    m = re.search(r"^## " + re.escape(head) + r"\s*\n+(.+?)(?:\n\n|\n## |\Z)", text, re.S | re.M)
    return one_line(m.group(1)) if m else ""


def main() -> None:
    ports = json.loads(Path("ports.json").read_text(encoding="utf-8-sig"))
    ins = list(ports["inputs"].values())
    if len(ins) != 1 or PORT not in ports["outputs"]:
        sys.exit(f"งานพัง: กล่องนี้ต้องมีช่องรับช่องเดียวและช่องส่ง {PORT}")
    root = Path(ins[0])
    files = [f for f in sorted(root.rglob("*")) if f.is_file() and not f.name.endswith(".values.json")]
    rel = lambda f: f.relative_to(root).as_posix()  # noqa: E731
    sheets = [f for f in files if "/" not in rel(f) and re.fullmatch(rf"ใบงาน-({ID_RE})\.md", f.name)]
    if len(sheets) != 1:
        sys.exit(f"งานพัง: ชิ้นงานต้องเป็นข่าวเดียว มีใบงาน-<รหัสข่าว>.md ไฟล์เดียวบนสุด (เจอ {[rel(f) for f in sheets]})")
    code = re.fullmatch(rf"ใบงาน-({ID_RE})\.md", sheets[0].name).group(1)
    read = lambda name: (root / name).read_text(encoding="utf-8-sig", errors="replace") if (root / name).is_file() else ""  # noqa: E731
    if "-B" in code:
        story = read(f"ข้อมูลดิบ/เรื่อง-{code}.md")
        kind, topic, core = "กิ่ง", section(story, "คำถามของเรื่องนี้"), section(story, f"แก่นข่าวหลัก (ข่าว {code.split('-')[0]} · ใช้เล่าที่มาเท่านั้น)")
    else:
        kind = "ลำต้น"
        topic = re.sub(r"^คำถามหลัก:\s*", "", section(read(f"ใบงาน-{code}.md"), "คำถามลำต้น"))
        try:
            core = one_line(json.loads(read(f"_แก่นข่าว-{code}.json") or "{}").get("แก่น"))
        except ValueError:
            core = ""
        if not core:  # ชุดที่แตกข่าวส่งออกมาไม่มี _แก่นข่าว: แก่นอยู่ในใบผลคัดหลักฐาน "- แก่น: …"
            m = re.search(r"^- แก่น:\s*(.+)$", read(f"ผลคัดหลักฐาน-{code}.md"), re.M)
            core = one_line(m.group(1)) if m else ""
        if not core:  # ทางเข้าเฝ้า 3 ยังไม่มีแก่นข่าว: ใช้หัวข่าวต้นทาง (บรรทัด "- หัวข้อข่าว:" ไม่ใช่หัวไฟล์ที่มีชื่อเว็บ)
            m = re.search(r"^- หัวข้อข่าว:\s*(.+)$", read(f"ข้อมูลดิบ/ข่าวต้นทาง-{code}.md"), re.M)
            core = f"หัวข่าวต้นทาง: {one_line(m.group(1))}" if m else ""
    name = f"_หัวข้อข่าว-{code}.json"
    doc = {"ข่าว": code, "ชนิด": kind, **({"หัวข้อข่าว": topic} if topic else {}), "แก่น": core}
    out = Path(ports["outputs"][PORT]) / code
    for f in files:
        r = rel(f)
        if re.fullmatch(r"_data(-\d+)?b?\.json", f.name) and "/" not in r:
            continue  # ป้ายที่เครื่องรับงานเขียนจากข้อมูลของชิ้นงาน ไม่ใช่ไฟล์ของข่าว
        if r == name:
            r = f"แนบจากงานก่อน/_หัวข้อข่าว-{code}-ฉบับก่อนหน้า.json"
        (out / r).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, out / r)
    (out / name).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ข่าว {code} ({kind}) · หัวข้อ: {topic[:150] or 'หาไม่เจอ (เกตจะไม่จด)'}")


if __name__ == "__main__":
    main()
