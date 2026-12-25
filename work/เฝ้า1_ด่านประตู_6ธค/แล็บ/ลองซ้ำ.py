"""ลองเร็วกล่อง 4.1ค เทียบซ้ำ รุ่น 2 (เลขข้อเหตุการณ์) กับ Luna high จริง · 7 ธ.ค. 2569

ข่าว: ทุกข่าวที่รอบเต็ม v2.5 ตัดเป็นซ้ำ + ข่าวคุม (ไม่ซ้ำในรอบนั้นแต่มีรายการยื่นให้เทียบ)
prompt: ของจริงที่กล่องยื่นให้ Luna ในรอบ v2.5 (อ่านจาก log ของงาน) · เปลี่ยนแค่รายการให้มีเลขข้อแบบรุ่น 2 และใช้คู่มือรุ่น 2
ตรวจคำตอบและตัดสินแบบเดียวกับกติการุ่น 2 (เรื่องเดียวกับ ต้องอยู่ในรายการ · เลขข้อต้องมีจริง · ตรงข้อ 1 ไม่มีอะไรใหม่ = ซ้ำ)
ถามข่าวละ 2 รอบ (ก ข) ดูความแกว่ง · คำตอบเก็บไว้ รันซ้ำไม่เสีย token
รัน: cd server && PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe "../work/เฝ้า1_ด่านประตู_6ธค/แล็บ/ลองซ้ำ.py"
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pymongo import MongoClient

from anvil import blobs

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "work" / "เฝ้า123_วางทฤษฎี_5ธค" / "ห้องทดลอง_ผู้อ่าน"))
from ลอง import LUNA, ask  # noqa: E402

BOX = H.parent / "ใหม่" / "4.1ค เทียบซ้ำ"
MANUAL = (BOX / "AGENTS.md").read_text(encoding="utf-8")
SCHEMA = json.loads((BOX / "เทียบซ้ำ.schema.json").read_text(encoding="utf-8"))
S = H / "ชุด147"
OUT = S / "ลองเร็ว" / "ซ้ำv2"
RID = (S / "รอบv25-1" / "run.txt").read_text(encoding="utf-8").strip()
CONTROL = ["87670ac564", "3f0ca69dd8", "463772efe1", "c325f13740", "ec4be7d78c", "82062e014a", "275ff1e9f2", "326c712beb"]
c = MongoClient("mongodb://127.0.0.1:27027")
central, db = c["anvil"], c["anvil_f_c71d17f4"]
LIST_LINE = re.compile(r"^  ([0-9a-f]{10}): (.*)$")


def events_of(text: str) -> list:  # เหมือนกติการุ่น 2
    head, _, evs = text.partition(" :: เหตุการณ์: ")
    got = [e.strip() for e in evs.split(" ; ") if e.strip()] if evs else []
    return got or [head]


def numbered(text: str) -> str:  # เหมือนกติการุ่น 2
    head, _, evs = text.partition(" :: เหตุการณ์: ")
    if not evs:
        return f"{head} :: เหตุการณ์: (1) หัวข่าวและเรื่องโดยย่อข้างหน้า (บรรทัดเก่าไม่มีรายการเหตุการณ์)"
    return f"{head} :: เหตุการณ์: " + " ; ".join(f"({k}) {e}" for k, e in enumerate(events_of(text), 1))


def logged(nid: str) -> tuple[str, dict, str]:
    """prompt ของกติกา (ส่วนข้อมูลจากกติกา) + รายการ {รหัส: ข้อความ} + ผลเดิม จาก log ของงาน 4.1ค ในรอบ v2.5"""
    p = db.packets.find_one({"run_id": RID, "origin.box": "b_v2w1_41c", "data.folder": nid})
    j = db.jobs.find_one({"_id": p["origin"]["job"]})
    log = blobs.read(central, j["logs"][0]["sha256"]).decode("utf-8", "replace")
    start = log.index("ข้อมูลจากกติกาของกล่อง (ใช้ประกอบคู่มือ):", log.index("\nuser\n"))
    lines, shown = [], {}
    for ln in log[start:].splitlines():
        if lines and not (ln.startswith("- ") or ln.startswith("  ")):
            break
        m = LIST_LINE.match(ln)
        if m:
            shown[m.group(1)] = m.group(2)
            ln = f"  {m.group(1)}: {numbered(m.group(2))}"
        lines.append(ln)
    text = "\n".join(lines)
    text = text.replace("(รหัส: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์ทุกเรื่องในข่าวนั้น คั่นด้วย ;) · ใช้ตอบ \"เรื่องเดียวกับ\" และ \"มีอะไรใหม่\" · ",
                        "(รหัส: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์ทุกเรื่องในข่าวนั้นพร้อมเลขข้อ ข้อ (1) คือเรื่องหลักของข่าวนั้น) · "
                        "ใช้ตอบ \"เรื่องเดียวกับ\" \"ตรงกับเหตุการณ์ข้อ\" และ \"มีอะไรใหม่\" · ")
    text = text.replace("(ไม่มี: ตอบ \"เรื่องเดียวกับ\" และ \"มีอะไรใหม่\" เป็น \"\")",
                        "(ไม่มี: ตอบ \"เรื่องเดียวกับ\" และ \"มีอะไรใหม่\" เป็น \"\" และ \"ตรงกับเหตุการณ์ข้อ\" เป็น 0)")
    was = "ซ้ำ" if p["origin"]["port"] == "p_v2w1_41c_dup" else "ไม่ซ้ำ"
    return text, shown, was


def check(a: dict, shown: dict) -> str | None:
    r = a["record"]
    same, at, new = r["เรื่องเดียวกับ"].strip(), r["ตรงกับเหตุการณ์ข้อ"], r["มีอะไรใหม่"].strip()
    if same and same not in shown:
        return f"เรื่องเดียวกับ ต้องเป็นรหัสจากรายการที่ยื่นให้ (ได้ {same!r})"
    if not same and (new or at != 0):
        return "ไม่ได้บอกว่าเรื่องเดียวกับข่าวไหน มีอะไรใหม่ ต้องเป็น \"\" และ ตรงกับเหตุการณ์ข้อ ต้องเป็น 0"
    if same and not 1 <= at <= len(events_of(shown[same])):
        return f"ตรงกับเหตุการณ์ข้อ ต้องเป็นเลขข้อที่ข่าว {same} มีจริง (1–{len(events_of(shown[same]))}) ได้ {at}"
    return None


def one(nid: str) -> dict:
    d = OUT / nid
    rules_text, shown, was = logged(nid)
    news = (S / "ข่าว" / nid / "ข่าวต้นทาง.md").read_text(encoding="utf-8")
    base = MANUAL + "\n\n" + rules_text + "\n\n----- ไฟล์ข่าว -----\n" + news + "\n----- จบไฟล์ -----\n"
    out = {"ข่าว": nid, "เดิม": was, "รอบ": {}}
    for rnd in ("ก", "ข"):
        prompt, tok = base, 0
        for k in range(1, 4):
            a, t, _ = ask(d, f"{rnd}-{k}", prompt, SCHEMA, LUNA)
            tok += t or 0
            bad = check(a, shown)
            if not bad:
                break
            prompt = base + f"\n\nคำตอบรอบก่อนผิด: {bad}\nตอบใหม่ทั้งแบบฟอร์มให้ถูก\n"
        r = a["record"]
        same, at, new = r["เรื่องเดียวกับ"].strip(), r["ตรงกับเหตุการณ์ข้อ"], r["มีอะไรใหม่"].strip()
        res = ("พัก" if bad else "ซ้ำ" if same and at == 1 and not new else "ไม่ซ้ำ(เรื่องรอง)" if same and at >= 2
               else "ไม่ซ้ำ(ต่อเนื่อง)" if same else "ไม่ซ้ำ")
        out["รอบ"][rnd] = {"ผล": res, "เรื่องเดียวกับ": same, "ข้อ": at, "มีอะไรใหม่": new, "token": tok,
                           "ข่าวเดิม": shown.get(same, "")[:80]}
    (d / "ผล.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("เสร็จ", nid, was, "→", out["รอบ"]["ก"]["ผล"], "/", out["รอบ"]["ข"]["ผล"], flush=True)
    return out


if __name__ == "__main__":
    dups = sorted({p["data"]["folder"] for p in db.packets.find({"run_id": RID, "origin.box": "b_v2w1_41c",
                                                                   "origin.port": "p_v2w1_41c_dup"}, {"data.folder": 1})})
    ids = dups + [x for x in CONTROL if x not in dups]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "เลือก.txt").write_text("\n".join(ids) + "\n", encoding="utf-8")
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(one, ids))
    (OUT / "ทั้งหมด.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
