"""แล็บกล่อง "4.1ข News Value · บก.ตัดสิน" กับ Luna จริง ก่อนลงโรงงานแล็บ (6 ธ.ค. 2569)

ข่าว: 60 ข่าวชุดพิสูจน์ (work/เฝ้า123_วางทฤษฎี_5ธค/ห้องทดลอง_ผู้อ่าน/ผล_พิสูจน์/<รหัส>/ข่าวต้นทาง.md · สุ่มจากเฝ้า 1 จริง)
ทำแบบกล่องจริง: กติกาตัวจริงรัน before → Luna high ได้ AGENTS.md + prompt ของกติกา + ใบข่าว ตอบตาม schema → กติการัน after
(ตอบผิดให้ตอบใหม่พร้อมเหตุผล ไม่เกิน 3 ครั้ง เหมือน retry ของกล่อง)
เวลาในใบข่าวถูกเปลี่ยนเป็น "1 ชั่วโมงก่อน" ทุกข่าว (ในโรงงานจริงข่าวมาถึงสด · ข่าวชุดนี้เก็บมาหลายวันแล้ว)
Note ลำดับเทรนด์ = ของจริงตอนนี้ (อ่านอย่างเดียว)
รัน: cd work/เฝ้า1_ด่านประตู_6ธค/แล็บ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ลองด่าน.py [ชุด]
  ชุด147:<ชื่อรอบ> = ข่าวในชุด147/ลองเร็ว/<ชื่อรอบ>/เลือก.txt → ที่เดียวกัน/<รหัส>/
  ชุด: (ไม่ใส่) = รุ่น 1 กับข่าวชุดแรก → ผล/ · รุ่น2ชุด1 = รุ่น 2 กับข่าวชุดแรก → ผล_รุ่น2/ · ชุด2 = รุ่น 2 กับข่าวชุดใหม่ → ชุด2/ผล/ · ชุด3 = รุ่น 2.1 กับข่าว 37 ข่าวสุดท้าย → ชุด3/ผล/
"""
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
BOX = H.parent / "ใหม่" / "4.1ข News Value"
PROOF = ROOT / "work" / "เฝ้า123_วางทฤษฎี_5ธค" / "ห้องทดลอง_ผู้อ่าน"
sys.path.insert(0, str(PROOF))
sys.path.insert(0, str(ROOT / "work" / "v2" / "A_คัดข่าว" / "ทดสอบ"))
from ลอง import LUNA, ask  # noqa: E402  ตัวเรียก codex exec (cache คำตอบต่อชื่อ)
from ทดสอบ_2โต๊ะ import Job, as_folder_piece  # noqa: E402  โฟลเดอร์งานแบบ worker จริง

SETS = {"": (PROOF / "ผล_พิสูจน์", H / "ผล"), "รุ่น2ชุด1": (PROOF / "ผล_พิสูจน์", H / "ผล_รุ่น2"),
        "ชุด2": (H / "ชุด2" / "ข่าว", H / "ชุด2" / "ผล"), "ชุด3": (H / "ชุด3" / "ข่าว", H / "ชุด3" / "ผล")}
# 7 ธ.ค.: ลองเร็วบางข่าวของชุด 147 · ชุด147:<ชื่อรอบ> = ข่าวตามรายชื่อใน ชุด147/ลองเร็ว/<ชื่อรอบ>/เลือก.txt
ARG = sys.argv[1] if len(sys.argv) > 1 else ""
PICK = None
if ARG.startswith("ชุด147:"):
    OUT_147 = H / "ชุด147" / "ลองเร็ว" / ARG.split(":", 1)[1]
    SETS[ARG] = (H / "ชุด147" / "ข่าว", OUT_147)
    PICK = (OUT_147 / "เลือก.txt").read_text(encoding="utf-8").split()
NEWS, OUT = SETS[ARG]
TH = timezone(timedelta(hours=7))
PORTS = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง", "พักงาน"]
RULES = BOX / "ด่านประตู.rules.py"
SCHEMA = json.loads((BOX / "ด่านประตู.schema.json").read_text(encoding="utf-8"))
MANUAL = (BOX / "AGENTS.md").read_text(encoding="utf-8")


def trend_note() -> str:
    q = urllib.parse.quote("เฝ้า 1 เฝ้าคู่แข่ง")
    notes = json.load(urllib.request.urlopen(f"http://127.0.0.1:8790/api/flows/{q}/notes", timeout=30))["notes"]
    return next(n["text"] for n in notes if n["id"] == "nt_d43335ecc3254f3a")


def piece(text: str) -> tuple[dict[str, bytes], str]:
    link = re.search(r"^- ลิงก์ต้นทาง:\s*<?([^>\s]+)>?", text, re.M).group(1)
    title = re.search(r"^- หัวข้อข่าว:\s*(.*)$", text, re.M).group(1).strip()
    now = datetime.now(TH) - timedelta(hours=1)
    text = re.sub(r"^- เวลา:.*$", f"- เวลา: {now:%Y-%m-%d %H:%M}", text, count=1, flags=re.M)
    nid = hashlib.sha256(link.encode("utf-8")).hexdigest()[:10]
    chk = {"ข่าว": nid, "ซ้ำ": False, "เรื่องโดยย่อ": title, "เรื่องเดียวกับ": "", "ข่าวเดิม": "", "มีอะไรใหม่": "",
           "เหตุการณ์ในข่าว": [title]}
    made = {f"ข่าว-{nid}.md": text.encode("utf-8"), f"_เช็กซ้ำ-{nid}.json": json.dumps(chk, ensure_ascii=False).encode("utf-8")}
    return as_folder_piece(made, {"folder": nid, "values": {"url": link, "title": title}}), nid


def one(fid: str, trend: str) -> dict:
    d = OUT / fid
    d.mkdir(parents=True, exist_ok=True)
    text = (NEWS / fid / "ข่าวต้นทาง.md").read_text(encoding="utf-8")
    files, nid = piece(text)
    j = Job(RULES, PORTS, files, {"ลำดับเทรนด์": (trend, False)})
    try:
        before = j.run("before")
        assert "error" not in before, before
        news = (j.dir / before["attach"][0]).read_text(encoding="utf-8")
        base = MANUAL + "\n\n" + before["prompt"] + "\n\n----- ไฟล์ข่าว -----\n" + news + "\n----- จบไฟล์ -----\n"
        prompt, tries = base, []
        for k in range(1, 4):
            ans, tok, sec = ask(d, f"ด่าน-{k}", prompt, SCHEMA, LUNA)
            res = j.run("after", ans)
            tries.append({"tokens": tok, "sec": sec, "error": res.get("error")})
            if "error" not in res:
                break
            prompt = base + f"\n\nคำตอบรอบก่อนผิด: {res['error']}\nตอบใหม่ทั้งแบบฟอร์มให้ถูก\n"
        out = {"fid": fid, "nid": nid, "title": json.loads(files["_data-1.json"])["values"]["title"], "tries": tries}
        if "error" in res:
            out["card"] = "พักงาน"
            out["why"] = res["error"]
        else:
            made, data = j.deliver(res)
            rec = json.loads(made[f"_คัดข่าว-{nid}.json"])
            out.update(card=res["port"], why=rec["เหตุผลบัตรคิว"], nv=rec["News Value"], source=rec["มีที่มา"])
            (d / "ใบคัดข่าว.md").write_bytes(made[f"ใบคะแนนข่าว-{nid}.md"])
        (d / "ผล.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print("เสร็จ", fid, out["card"], out["title"][:50], flush=True)
        return out
    finally:
        j.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    trend = trend_note()
    (OUT / "_ลำดับเทรนด์ตอนรัน.md").write_text(trend, encoding="utf-8")
    fids = sorted(p.name for p in NEWS.iterdir() if (p / "ข่าวต้นทาง.md").exists() and (PICK is None or p.name in PICK))
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(lambda f: one(f, trend), fids))
    (OUT / "ทั้งหมด.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print(Counter(r["card"] for r in rows))
    print("token", sum(t["tokens"] or 0 for r in rows for t in r["tries"]), "· ตอบใหม่", sum(len(r["tries"]) - 1 for r in rows))
