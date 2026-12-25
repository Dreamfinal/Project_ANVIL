"""ถาม Luna จริงด้วยคำสั่งของกล่อง 5.3ฉ เอง (Note ตั้งต้นจริง) หนึ่งข่าว"""
import json, sys  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent; W = H.parents[1]; sys.argv = ["x", sys.argv[1]]
sys.path[:0] = [str(H.parent), str(W / "เฝ้า3_ต้นไม้โต_14ธค/แล็บ4_กล่องซ่อม/ชุดทดสอบQC/ขั้น4")]
import กลาง as C, ทดสอบวง as V  # noqa: E402,E401
C.H, C.BOOK, C.HALT = H, H / "บัญชีโทเคน.jsonl", 600_000
guide, schema = (H.parent / "กล่อง/คัด.AGENTS.md").read_text(encoding="utf-8"), json.loads((H.parent / "กล่อง/คัด.schema.json").read_text(encoding="utf-8"))
V.NOTE[0] = (H.parent / "Noteตั้งต้น.md").read_text(encoding="utf-8"); code = "4853e4aee7"; f = V.last_input(code)
b = V.J(f, "_ต้นไม้-"); b["ส่งแล้ว"], b["ชุด"] = [x["รหัส"] for x in b["แถว"]], 1; f[f"_ต้นไม้-{code}.เดิม"] = json.dumps(b, ensure_ascii=False).encode()
_, f, _ = V.box("แตก", "5.3ง แตกกิ่งในกิ่ง", f, lambda s: {"port": "ยังโต", "record": {"ตัดกิ่ง": [], "อ่านเพิ่ม": [], "แถว": []}})
port, out, said = V.box("คัด", "5.3ฉ คัดคำถาม", f, lambda s: C.ask("กล่องจริง", guide + "\n\n---\n" + s, schema, "gpt-6-luna"))
i = said.index("## ข่าวที่เว็บเราทำไปแล้ว"); print(said[i:i + 1800]); b = V.J(out, "_ต้นไม้-"); print("→", port, "เจาะต่อ", [x["คำถาม"] for x in b["กำลังเจาะ"]], "คิว", len(b["คิว"])); print("\n".join(x for x in b["บันทึก"] if "ไม่เจาะ" in x))
