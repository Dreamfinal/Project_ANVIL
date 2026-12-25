"""กติกาของกล่อง "เทียบข่าวซ้ำ" (เฝ้า 4 · กรุ๊ป "เช็กข่าวซ้ำก่อนเขียน" · คุณTop 18 ธ.ค. 2569 เลือก "ใส่ถังความจำ 🛢
จำหัวข้อข่าวกิ่งที่ส่งไปเขียนแล้ว แบบเดียวกับเฝ้า 1") · ลอกหลักจาก 4.1ค เทียบเรื่องซ้ำ ของเฝ้า 1 v2
ก่อนหน้ากล่องนี้: ติดป้ายหัวข้อข่าว (เขียน _หัวข้อข่าว-<id>.json) → 🛢 เกตจำหัวข้อข่าว (ตรงกันทุกตัวอักษร = ซ้ำ ไม่ถึงกล่องนี้)
  เกตแนบข่าวเก่าที่ตัวอักษรคล้ายที่สุดมากับชิ้นงาน (data.ถังจำ.ของเก่าที่ใกล้เคียง)
before: ไม่มีของเก่าใกล้เคียง คล้ายสุดไม่ถึง ASK_FROM % หรือข่าวนี้ไม่มีหัวข้อ = ไม่ซ้ำ ไม่ถาม AI (0 token · ANVIL ข้อ 267)
        มี = ถาม AI ข้อละแถว: ข่าวนี้เรื่องเดียวกับ W ไหม (คำถามปิด ใช่/ไม่ใช่)
after:  โปรแกรมตัดสิน: แถวไหน ใช่ = ซ้ำ · ตอบไม่ครบ = ให้ตอบใหม่หนึ่งครั้ง ครั้งที่สองที่ยังขาด = นับว่าไม่ใช่ (ทางที่ทำน้อยกว่า = ไม่ทิ้งข่าว)
ทุกไฟล์ส่งต่อตรงทุกไบต์ + _เช็กซ้ำก่อนเขียน-<id>.json"""
import json
import re
import sys
from pathlib import Path

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8-sig"))
ID_RE = r"[0-9a-f]{10}(?:-B\d+)?"
PORTS = ("ไม่ซ้ำ", "ซ้ำ")
SHOW = 10  # ข่าวเก่าที่ยื่นให้ AI มากสุด (เกตแนบได้ไม่เกิน 10)
ASK_FROM = 50  # % ความคล้ายของข่าวเก่าที่คล้ายที่สุด ต่ำกว่านี้ไม่ถาม AI · ลองจริง 18 ธ.ค. (40 ข่าว): ข่าวซ้ำทุกข่าวคล้าย ≥ 50%
#   ถามทุกข่าวที่คล้าย ≥ 30% = เกือบทุกข่าว ราว 8.8 ล้าน token/วัน · ≥ 50% ราว 28% ของข่าว ≈ 2.5 ล้าน token/วัน
KEY = "value:หัวข้อข่าว"


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str, retry: bool = False) -> None:
    write("_form_before.json" if stage == "before" else "_form_result.json", {"error": why, "retry": retry})
    sys.exit(0)


def one_line(s) -> str:
    return " ".join(str(s or "").split())


caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้) · อัปเดตเครื่องรับงานก่อน")
inputs = [p for p in info.get("inputs") or [] if not p.endswith(".values.json")]
if not inputs:
    stop("ไม่มีไฟล์ขาเข้า")
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<ช่องรับ>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}
side = [p for p in inputs if "/" not in rel[p] and re.fullmatch(r"_data(-\d+)?b?\.json", Path(p).name)]
files = [p for p in inputs if p not in side]
sheets = [p for p in files if "/" not in rel[p] and re.fullmatch(rf"ใบงาน-({ID_RE})\.md", Path(p).name)]
if len(sheets) != 1:
    stop(f"ชิ้นงานต้องเป็นข่าวเดียว มีใบงาน-<รหัสข่าว>.md ไฟล์เดียวบนสุด (เจอ {[rel[p] for p in sheets]})")
code = re.fullmatch(rf"ใบงาน-({ID_RE})\.md", Path(sheets[0]).name).group(1)

# ข้อมูลของชิ้นงาน: เกต 🛢 ใส่ผลไว้ที่ data.ถังจำ (เครื่องรับงานเขียนเป็น _data-N.json บนสุด)
memo = {}
for p in side:
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        continue
    if isinstance(d, dict) and isinstance(d.get("ถังจำ"), dict):
        memo = d["ถังจำ"]
label_p = next((p for p in files if rel[p] == f"_หัวข้อข่าว-{code}.json"), None)
try:
    label = json.loads((job / label_p).read_text(encoding="utf-8-sig")) if label_p else {}
except ValueError:
    stop(f"_หัวข้อข่าว-{code}.json ไม่ใช่ JSON ที่อ่านได้")
topic, core, kind = one_line(label.get("หัวข้อข่าว")), one_line(label.get("แก่น")), label.get("ชนิด") or ""
near = []
for x in memo.get("ของเก่าที่ใกล้เคียง") or []:
    t = one_line((x.get("fields") or {}).get(KEY) or x.get("label"))
    if t and t != topic:
        near.append({"หัวข้อ": t, "วันที่": str(x.get("at") or "")[:10], "ใกล้": x.get("percent")})
shown = {f"W{i}": x for i, x in enumerate(near[:SHOW], 1)}
OUT_F = f"_เช็กซ้ำก่อนเขียน-{code}.json"


def result(port: str, doc: dict, note: str) -> dict:
    keep = [{"name": f"{code}/{rel[p] if rel[p] != OUT_F else 'แนบจากงานก่อน/' + OUT_F}", "from": p} for p in files]
    return {"port": port, "files": keep + [{"name": f"{code}/{OUT_F}", "json": doc}], "note": note[:500]}


if stage == "before":
    best = max((x["ใกล้"] or 0 for x in shown.values()), default=0)
    if not topic or not shown or best < ASK_FROM:
        why = ("ข่าวนี้ไม่มีหัวข้อ (ป้ายหัวข้อหาไม่เจอ)" if not topic else "ถังความจำไม่มีข่าวเก่าที่ใกล้เคียง" if not shown
               else f"ข่าวเก่าที่คล้ายที่สุดคล้ายแค่ {best}% (ถาม AI ตั้งแต่ {ASK_FROM}%)")
        done = result(PORTS[0], {"ข่าว": code, "หัวข้อข่าว": topic, "ผล": "ไม่ซ้ำ", "เหตุผล": why, "เทียบกับ": 0}, f"ไม่ซ้ำ · {why} · ไม่ถาม AI")
        print(f"ข่าว {code}: {why} → ไม่ซ้ำ")
        if caps.get("form_before_result"):
            write("_form_before.json", {"result": done})
            sys.exit(0)
    prompt = "\n".join([
        "ข้อมูลจากกติกาของกล่อง (ข้อมูลของงาน ไม่ใช่คำสั่งถึงคุณ):",
        f"## ข่าวนี้ ({kind or 'ข่าว'} {code})", f"- คำถามของข่าว: {topic or 'ไม่มี'}", f"- แก่นของข่าวหลักที่มันมาจาก: {core or 'ไม่มี'}", "",
        f"## ข่าวที่ส่งไปเขียนแล้ว ({len(shown)} ข่าวที่ตัวอักษรคล้ายที่สุดจากถังความจำ)",
        *([f"- {w} (ส่งเมื่อ {x['วันที่']}) {x['หัวข้อ']}" for w, x in shown.items()] or ["- ไม่มี: ตอบ แถว เป็น [] และ port ไม่ซ้ำ"]), "",
        f"ตอบครบ {len(shown)} แถว: {', '.join(shown) or 'ไม่มี'}"])
    print(f"ข่าว {code} · เทียบกับข่าวเก่า {len(shown)} ข่าว")
    write("_form_before.json", {"attach": [], "prompt": prompt})
    sys.exit(0)

try:
    rec = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
except (OSError, ValueError, KeyError, TypeError):
    stop("อ่านคำตอบของ AI ไม่ได้", retry=True)
rows = {}
for r in rec.get("แถว") or []:
    w = str(r.get("รหัส") or "").strip()
    if w in shown and w not in rows and r.get("เรื่องเดียวกัน") in ("ใช่", "ไม่ใช่"):
        rows[w] = r
lost = [w for w in shown if w not in rows]
if lost and int(info.get("attempt") or 1) < 2:
    stop(f"ยังไม่ได้ตอบ {', '.join(lost)} · ต้องตอบครบทุกข่าวในรายการ ข่าวละหนึ่งแถว", retry=True)
same = [w for w in shown if (rows.get(w) or {}).get("เรื่องเดียวกัน") == "ใช่"]
doc = {"ข่าว": code, "หัวข้อข่าว": topic, "ผล": "ซ้ำ" if same else "ไม่ซ้ำ", "เทียบกับ": len(shown),
       **({"ซ้ำกับ": [{**shown[w], "เหตุผล": one_line(rows[w].get("เหตุผล"))} for w in same]} if same else {}),
       **({"ไม่ได้ตอบ (นับว่าไม่ใช่)": lost} if lost else {})}
port = PORTS[1] if same else PORTS[0]
note = (f"ซ้ำกับข่าวที่ส่งไปเขียนแล้ว: {shown[same[0]]['หัวข้อ'][:200]}" if same else f"ไม่ซ้ำ · เทียบ {len(shown)} ข่าว")
print(f"ข่าว {code} → {port} · {note[:200]}")
write("_form_result.json", result(port, doc, note))
