"""ทดลองเสียงในหัวหัวหน้า รุ่น 3 (8 ธ.ค. 2569 · คุณTop: "ลองแก้เลย")

ที่มา: แล็บ 3 รอบของกล่อง 2.0ค (แล็บ/ชุด41/รายงาน_หัวหน้า.md) ข่าวดีถูกพักผิด 1/2/2 ครั้งต่อรอบ
  สาเหตุหลัก: หัวหน้าหาตัวเลขเงินใหม่จากศูนย์ ไม่เห็นตัวเลขที่ 2.0ข ด่านขนาดนับว่าขยับแล้ว (เงินเฟ้อ 3 ครั้ง · TTB)
  สาเหตุรอง: ผู้อ่านจาก 2.0ก เปลี่ยนทุกรอบ (Anthropic รอบ 3 ได้ "คนถือกองทุนอิงดัชนี")
แก้ 2 จุด (ตารางเดิม · แบบฟอร์มเพิ่ม 2 ช่องให้นักสืบ):
  1. นักสืบเห็นตัวเลขที่ด่านขนาดนับว่าขยับ (M1 M2 …) แล้วตอบคำถามปิด "ข้อไหนเป็นเงินที่ผู้อ่านหลักจ่าย ได้ หรือถืออยู่เอง"
     เลือกข้อไหน = โปรแกรมนับว่าเจอตัวเลขเงินแล้ว (ไม่มีข้อไหน = ใช้คำตอบเดิมของนักสืบ)
  2. คำถามปิด "ข่าวนี้เป็นเรื่องของหุ้นจดทะเบียนตัวเดียว ที่ผู้อ่านหลักถือหุ้นตัวนั้นอยู่ไหม" · ใช่ = เจอ (ราคาหุ้นดูได้วันนี้)
ขาเข้า: ชิ้นจริงที่ 2.0ข ส่งให้ 2.0ค ในแล็บ 3 รอบ (ชุดจริง/รอบN/<รหัส>/ · ผู้อ่านไม่ซ้ำกันข้ามรอบ) · ถามครั้งเดียวต่อชิ้น
เทียบ: คำสั่งของรุ่นนี้ กับคำสั่งจริงของ 2.0ค รุ่น 2 ในแล็บ ชิ้นเดียวกัน
รัน: cd work/เฝ้า2_ด่านขนาด_6ธค/หัวหน้า && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ลองเสียง3.py
"""
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "server"))
from anvil.worker import NO_TOOLS, _codex_machine, codex_extras_args, codex_tokens, find_cli, schema_errors  # noqa: E402

SRC, OUT = H / "ชุดจริง", H / "ผล3"
BOX = H.parent / "ใหม่" / "2.0ค หัวหน้าประเมิน"
MODEL, PAR = "gpt-6-luna", 8
EXE = find_cli("codex")
FEATURES, SERVERS = _codex_machine(EXE)
HARD = {"275ff1e9f2", "6a51464666", "c5e6c47ca7", "b84d2c7dbf", "6064b568e5"}

base_schema = json.loads(next(BOX.glob("*.schema.json")).read_text(encoding="utf-8"))
SCHEMA = json.loads(json.dumps(base_schema["properties"]["record"], ensure_ascii=False))
det = SCHEMA["properties"]["นักสืบ"]
det["required"] = ["ตัวเลขจากด่านขนาด", "หุ้นตัวเดียวที่ผู้อ่านถือ", "ชื่อหุ้น", *det["required"]]
det["properties"] = {"ตัวเลขจากด่านขนาด": {"type": "string"}, "หุ้นตัวเดียวที่ผู้อ่านถือ": {"type": "boolean"},
                     "ชื่อหุ้น": {"type": "string"}, **det["properties"]}
WHERE = det["properties"]["อยู่ที่"]["enum"]
OWNER = det["properties"]["เป็นเงินของ"]["enum"]
WHEN = SCHEMA["properties"]["คนดูนาฬิกา"]["properties"]["รอ"]["enum"]

ADD = """
## ก่อนข้อ 1: นักสืบตอบ 2 ช่องนี้ก่อน
- `ตัวเลขจากด่านขนาด`: ด่านก่อนหน้าคัดตัวเลขที่ขยับในข่าวไว้ให้แล้ว (รายการ M1 M2 … ในคำสั่ง) ตัวเลขข้อไหนบอกว่า **เงินที่ผู้อ่านหลักจ่าย ได้รับ หรือถืออยู่เอง** เปลี่ยนไป
  - ตอบรหัสข้อเดียว เช่น `M1` · ไม่มีข้อไหน หรือรายการว่าง ตอบ `ไม่มี`
  - สัดส่วนผลสำรวจ สัดส่วนการถือหุ้นของคนอื่น ปริมาณซื้อขายของทั้งตลาด หรือรายได้ของบริษัท ไม่ใช่เงินของผู้อ่านหลัก
- `หุ้นตัวเดียวที่ผู้อ่านถือ` (true/false): เรื่องหลักของข่าวเป็นเรื่องของบริษัทจดทะเบียน **ตัวเดียว** ที่หุ้นซื้อขายในตลาดแล้ว และผู้อ่านหลักคือคนที่ถือหุ้นตัวนั้น
  - false: กฎที่ใช้กับทั้งตลาด บริษัทที่ยังไม่เข้าตลาด หลายบริษัทหรือทั้งอุตสาหกรรม หรือผู้อ่านหลักไม่ได้ถือหุ้นตัวนั้น
  - `ชื่อหุ้น`: ชื่อย่อหรือชื่อบริษัท (false ใส่ "")
แล้วตอบข้อ 1–3 ตามเดิม
"""
AGENTS = (BOX / "AGENTS.md").read_text(encoding="utf-8").replace("\n## 1. นักสืบ", ADD + "\n## 1. นักสืบ", 1)
assert ADD in AGENTS


def flat(t: str) -> str:
    return re.sub(r"\s+", "", t or "")


def quote_ok(q: str, body: str) -> bool:
    return all(flat(x) in body for x in re.split(r"\s*(?:\.\.\.|…)\s*", q) if x.strip())


def moved(rd: dict) -> list[tuple[str, str]]:
    """ตัวเลขที่ด่านขนาดนับว่าขยับ (ทางเงินที่ ขยับแล้ว true) · ยกคำซ้ำกันนับข้อเดียว"""
    out, seen = [], set()
    for g in rd["ทางเงิน"]:
        q = (g.get("ยกคำตัวเลข") or "").strip()
        if g.get("ขยับแล้ว") and q and q not in seen:
            seen.add(q)
            out.append((f"M{len(out) + 1}", q + (f" (ขยับ {g['ขนาด %']}%)" if g.get("ขนาด %") is not None else "")))
    return out


def check(a: dict, body: str, ids: set) -> list[str]:
    bad = []
    d = a["นักสืบ"]
    if d["ตัวเลขจากด่านขนาด"] not in ids | {"ไม่มี"}:
        bad.append("นักสืบ.ตัวเลขจากด่านขนาด (ต้องเป็นรหัสในรายการ หรือ ไม่มี)")
    if d["ยกคำ"].strip() and not quote_ok(d["ยกคำ"], body):
        bad.append("นักสืบ.ยกคำ")
    if a["คนดูนาฬิกา"]["ยกคำ"].strip() and not quote_ok(a["คนดูนาฬิกา"]["ยกคำ"], body):
        bad.append("คนดูนาฬิกา.ยกคำ")
    bad += [f"นักเขียน.{k}.ยกคำ" for k, v in a["นักเขียน"].items() if v["ตอบได้"] and not quote_ok(v["ยกคำ"], body)]
    return bad


def order(a: dict, keep: bool) -> str:
    """ตารางเดิมของ 2.0ค · FOUND เพิ่ม 2 ทาง (รุ่น 3)"""
    d = a["นักสืบ"]
    found = (d["อยู่ที่"] in WHERE[:3] and d["เป็นเงินของ"] == OWNER[0]) or d["ตัวเลขจากด่านขนาด"] != "ไม่มี" \
        or d["หุ้นตัวเดียวที่ผู้อ่านถือ"] is True
    if found:
        return "เจาะ"
    writable = sum(v["ตอบได้"] for v in a["นักเขียน"].values())
    if keep:
        return "สั้น" if writable >= 2 else "เจาะ"
    return "พัก"


def ask(d: Path, name: str, prompt: str) -> tuple[dict, int]:
    d.mkdir(parents=True, exist_ok=True)
    (d / "schema.json").write_text(json.dumps(SCHEMA, ensure_ascii=False), encoding="utf-8")
    ans_f = d / f"{name}.answer.json"
    if ans_f.exists():  # รันซ้ำได้ ไม่เสีย token ซ้ำ
        return json.loads(ans_f.read_text(encoding="utf-8-sig")), json.loads((d / f"{name}.meta.json").read_text(encoding="utf-8"))["tokens"]
    (d / f"{name}.prompt.txt").write_text(prompt, encoding="utf-8")
    off = [x for f in NO_TOOLS if FEATURES is None or f in FEATURES for x in ("--disable", f)]
    cmd = [EXE, "exec", *codex_extras_args([], FEATURES, SERVERS), *off, "--skip-git-repo-check", "--ephemeral", "--color", "never",
           "-s", "read-only", "-C", str(d), "--output-schema", str(d / "schema.json"), "-o", str(ans_f),
           "-m", MODEL, "-c", 'model_reasoning_effort="high"', "-"]
    t = time.time()
    r = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, timeout=1200)
    log = (r.stdout + r.stderr).decode("utf-8", "replace")
    (d / f"{name}.log.txt").write_text(log, encoding="utf-8")
    ans = json.loads(ans_f.read_text(encoding="utf-8-sig"))
    assert not schema_errors(ans, SCHEMA), (d, name)
    tok = codex_tokens(log) or 0
    (d / f"{name}.meta.json").write_text(json.dumps({"tokens": tok, "sec": round(time.time() - t, 1)}), encoding="utf-8")
    return ans, tok


def one(src: Path) -> dict:
    code, rnd = src.name, src.parent.name
    news = (src / f"ข่าวต้นทาง-{code}.md").read_text(encoding="utf-8")
    rd = json.loads((src / f"_ผู้อ่าน-{code}.json").read_text(encoding="utf-8"))
    pick = json.loads((src / f"_คัดข่าว-{code}.json").read_text(encoding="utf-8"))
    keep = any(v.get("มี") and v.get("เป็นเรื่องหลักของข่าว") for v in pick["News Value"]["ผลกระทบ"]["ชนิดที่เก็บ"].values())
    figs = moved(rd)
    body = flat(news)
    lst = "\n".join(f"- {i} · {q}" for i, q in figs) or "- (ว่าง · ด่านขนาดไม่พบตัวเลขที่ขยับ)"
    base = (AGENTS + f"\n----- คำสั่ง -----\nผู้อ่านหลักของข่าวนี้: {rd['ผู้อ่านเป้าหมาย']}\n\nตัวเลขที่ด่านขนาดนับว่าขยับ:\n{lst}\n"
            + "\n----- ไฟล์ข่าว -----\n" + news + "\n----- จบไฟล์ -----\n")
    prompt, tok_all = base, 0
    for n in range(1, 4):
        a, tok = ask(OUT / rnd / code, f"ถาม-{n}", prompt)
        tok_all += tok
        bad = check(a, body, {i for i, _ in figs})
        if not bad:
            break
        prompt = base + f"\n\nคำตอบรอบก่อนผิดที่ {', '.join(bad)} · แก้แล้วตอบใหม่ทั้งแบบฟอร์ม\n"
    return {"รอบ": rnd, "ข่าว": code, "ยาก": code in HARD, "ชนิดเก็บ": keep, "ผู้อ่าน": rd["ผู้อ่านเป้าหมาย"], "ตัวเลข": figs,
            "ตอบ": a, "ผิด": bad, "ครั้ง": n, "token": tok_all, "คำสั่ง": order(a, keep)}


if __name__ == "__main__":
    pieces = sorted(p for r in SRC.iterdir() for p in r.iterdir() if p.is_dir())
    assert len(pieces) == 68, len(pieces)
    with ThreadPoolExecutor(PAR) as ex:
        res = list(ex.map(one, pieces))
    (OUT / "ทั้งหมด.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"เสร็จ {len(res)} งาน · token รวม {sum(r['token'] for r in res):,} · ยังผิดหลัง 3 ครั้ง {sum(bool(r['ผิด']) for r in res)}")
