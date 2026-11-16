"""A small example of a form box's rules (phase 7 item 80), used by the tests. Not the rules of any real box.

python form_rules_example.py before <job folder>  →  _form_before.json {prompt, attach, facts}
python form_rules_example.py after <job folder>   →  _form_result.json {port, files, values, note}

The input is one JSON file {"rows": [{"id": ...}, ...], "history": [...], "rework_used": bool}. Every row must get one
assessment; "กลับแก้" a second time goes to "พัก" instead; the record is added to the input's history.
"""

import json
import sys
from pathlib import Path

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
mains = [p for p in info["inputs"] if p.endswith(".json") and not p.endswith(".values.json")]


def write(name, doc):
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


if len(mains) != 1:
    write("_form_before.json" if stage == "before" else "_form_result.json",
          {"error": f"ต้องมีแฟ้มหลัก 1 ชิ้น ได้ {len(mains)}", "retry": False})
    sys.exit(0)
main = job / mains[0]
try:
    doc = json.loads(main.read_text(encoding="utf-8-sig"))
except ValueError:
    write("_form_before.json", {"error": "แฟ้มหลักไม่ใช่ JSON", "retry": False})
    sys.exit(0)
ids = [str(r["id"]) for r in doc.get("rows", [])]

if stage == "before":
    print("กติกาตัวอย่าง: พบ", len(ids), "แถว")  # goes to the log only
    write("_form_before.json", {
        "prompt": "แถวที่ต้องประเมิน (ตอบทุกแถว แถวละหนึ่งผล):\n" + "\n".join(f"ROW:{i}" for i in ids)
                  + ("\nสิทธิกลับแก้: ใช้ไปแล้ว" if doc.get("rework_used") else "\nสิทธิกลับแก้: ยังเหลือ 1 ครั้ง"),
        "attach": [mains[0]],
        "facts": {"ids": ids},
    })
    sys.exit(0)

answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8"))
got = [str(a.get("input_row_id")) for a in answer["record"].get("assessments", [])]
missing = [i for i in ids if i not in got]
twice = sorted({i for i in got if got.count(i) > 1})
if missing or twice:
    write("_form_result.json", {"error": "ตอบไม่ครบ: " + (f"ขาด {', '.join(missing)}" if missing else "")
                                + (f" ซ้ำ {', '.join(twice)}" if twice else ""), "retry": True})
    sys.exit(0)
port, note = answer["port"], None
if port == "กลับแก้" and doc.get("rework_used"):
    port, note = "พัก", "ใช้สิทธิกลับแก้ไปแล้ว"
doc.setdefault("history", []).append({"step": info["box_label"], "status": port, **answer["record"]})
write("_form_result.json", {"port": port, "note": note,
                            "files": [{"name": Path(mains[0]).stem.replace("_data-1", "แฟ้ม") + "-ผล.json", "json": doc}],
                            "values": {"score": sum(a.get("score", 0) for a in answer["record"]["assessments"])}})
