"""ลองแห้ง: ถาม Luna high กับเรื่องที่โปรแกรมส่งต่อให้ AI (ไม่แตะโรงงาน ไม่แตะกล่อง)
  python ลองลูน่า.py <รอบ> [เลข,เลข…]    คำตอบเก็บตาม รอบ + ลายนิ้วมือของคำถาม เปลี่ยนคำถามแล้วถามใหม่เสมอ รอบใหม่ไม่อ่านของรอบเก่า
ตอบผิดแบบหรือพัง = จดเป็น "พัง" ไม่ถามซ้ำ"""
import hashlib
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "server"))
import ชุดถาม as Q  # noqa: E402
import โปรแกรม as P  # noqa: E402
from anvil.worker import NO_TOOLS, _codex_machine, codex_extras_args, codex_tokens, find_cli, schema_errors  # noqa: E402
from อ่านข่าว import load119  # noqa: E402

EXE = find_cli("codex")
FEATURES, SERVERS = _codex_machine(EXE)
MODEL, PAR = "gpt-6-luna", 8


def ask(rnd: str, name: str, prompt: str, schema: dict) -> dict:
    tag = hashlib.sha256((prompt + json.dumps(schema, ensure_ascii=False)).encode()).hexdigest()[:8]
    d = H / "ผลลูน่า" / rnd / f"{name}-{tag}"
    d.mkdir(parents=True, exist_ok=True)
    meta = d / "meta.json"
    if meta.exists():
        return json.loads(meta.read_text(encoding="utf-8"))
    (d / "schema.json").write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")
    (d / "prompt.txt").write_text(prompt, encoding="utf-8")
    off = [a for f in NO_TOOLS if FEATURES is None or f in FEATURES for a in ("--disable", f)]
    cmd = [EXE, "exec", *codex_extras_args([], FEATURES, SERVERS), *off, "--skip-git-repo-check", "--ephemeral", "--color", "never", "-s", "read-only",
           "-C", str(d), "--output-schema", str(d / "schema.json"), "-o", str(d / "answer.json"), "-m", MODEL, "-c", 'model_reasoning_effort="high"', "-"]
    t, out = time.time(), {}
    try:
        r = subprocess.run(cmd, input=prompt.encode(), capture_output=True, timeout=900)
        log = (r.stdout + r.stderr).decode("utf-8", "replace")
        (d / "log.txt").write_text(log, encoding="utf-8")
        out["tokens"] = codex_tokens(log) or 0
        ans = json.loads((d / "answer.json").read_text(encoding="utf-8-sig"))
        bad = schema_errors(ans, schema)
        out.update({"พัง": str(bad)[:300]} if bad else {"ตอบ": ans})
    except Exception as e:  # noqa: BLE001  ของลองแห้งเท่านั้น: ข่าวเดียวพังต้องไม่ล้มทั้งรอบ นับเป็นพังแทน
        out["พัง"] = repr(e)[:300]
    out["วินาที"] = round(time.time() - t, 1)
    meta.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def one(rnd: str, n: dict, st: dict) -> dict:
    only = st.get("ย่อหน้า") if st["ทาง"] == "เรื่องย่อย" else None
    pcs = P.pieces(n["หัว"], n["ย่อหน้า"], only)
    s, key = Q.Story(n, pcs), f"{n['เลข']:03d}" + (f".{only}" if only else "")
    row = {"รหัส": key, "หัว": n["หัว"] if not only else n["ย่อหน้า"][only - 1][:80], "tokens": 0, "วินาที": 0}

    def go(stage, text, form):
        r = ask(rnd, f"{key}-{stage}", Q.HEAD + text + Q.show(pcs), form)
        row["tokens"] += r.get("tokens", 0)
        row["วินาที"] += r["วินาที"]
        row[stage] = r.get("ตอบ")
        if "พัง" in r:
            row.update({"ผล": "พัง", "เหตุ": r["พัง"]})
        return r.get("ตอบ")
    if st["ทาง"] == "IPO":
        a = go("ipo", Q.SIPO, Q.FIPO)
        return {**row, **Q.judge_ipo(s, a)} if a else row
    a = go("รอบแรก", Q.S1, Q.F1)
    if not a:
        return row
    j = Q.judge1(s, a)
    row["โปรแกรม"] = j
    if j["ผล"] == "ตก":
        return {**row, "ผล": "ตก", "เหตุ": j["เหตุ"]}
    b = go("รอบสอง", Q.S2.format(main=a["ประโยคหลัก"], role=Q.ROLES[a["บทบาท"]["เลือก"]]), Q.F2)
    return {**row, **Q.judge2(s, j, b)} if b else row


if __name__ == "__main__":
    rnd, pick = sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else None
    news = {x["เลข"]: x for x in load119()}
    res = json.loads((H / "ผลโปรแกรม119.json").read_text(encoding="utf-8"))
    todo = [(news[int(k)], st) for k, v in res.items() for st in v["เรื่อง"] if st["ผล"] == "ถาม AI"]
    if pick:
        todo = [(n, st) for n, st in todo if (f"{n['เลข']}.{st['ย่อหน้า']}" if st["ทาง"] == "เรื่องย่อย" else str(n["เลข"])) in pick]
    t = time.time()
    with ThreadPoolExecutor(PAR) as ex:
        rows = sorted(ex.map(lambda x: one(rnd, *x), todo), key=lambda r: r["รหัส"])
    if rnd != "นำร่อง":
        (H / f"ผลลูน่า_{rnd}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        print(f"{r['รหัส']} {r['ผล']} · {r['หัว'][:48]} · {r['เหตุ'][:80]} · {r['tokens']:,}")
    print(f"{len(rows)} เรื่อง · รวม {sum(r['tokens'] for r in rows):,} โทเคน · พัง {sum(r['ผล'] == 'พัง' for r in rows)} · {time.time() - t:.0f} วินาที")
