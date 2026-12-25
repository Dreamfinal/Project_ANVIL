"""ถาม Luna จริงด้วยคำสั่งของ 2.0ก ฉบับใหม่ กับข่าวที่ 4.1ข เคยทิ้งเพราะไม่ถึงคนไทย (สุ่ม 8 ข่าว)"""
import json, random, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; W = H.parents[1]
sys.path[:0] = [str(W / "ไล่หาข่าวหาย_v2_17ธค"), str(W / "เฝ้า3_ต้นไม้โต_14ธค/แล็บ4_กล่องซ่อม/ชุดทดสอบQC/ขั้น4")]
import กลาง as C
from lib import DB, blob, g
C.H, C.BOOK, C.HALT = H, H / "บัญชีโทเคน.jsonl", 250_000; T = Path(sys.argv[1]) / "r20"
e = next(x for x in DB[2].flow_versions.find_one(sort=[("created_at", -1)])["flow"]["nodes"] if x["id"] == "b_v2w2_20a")["executor"]; schema = json.loads(blob(e["form"]["schema"]["sha256"]))
guide = (H.parent / "ใหม่/20ก.AGENTS.md").read_text(encoding="utf-8"); note = DB[2].notes.find_one({"name": "ทะเบียนผู้อ่าน"})["text"]
L = [x for x in json.load(open(Path(sys.argv[1]) / "reach.json", encoding="utf-8")) if x[0].startswith("คนหรือหน่วยงาน")]; random.seed(11)


def one(x):
    _, title, pid, c = x; d = T / c; shutil.rmtree(d, ignore_errors=True); p = DB[1].packets.find_one({"_id": pid})
    for i in p["items"]:
        if i["name"].startswith("_ป้าย"): continue
        b = g.open_download_stream_by_name(i["sha256"]).read()
        if i["name"].startswith("_คัดข่าว"): k = json.loads(b); k.update({"ผ่าน": True, "บัตรคิว": "คิวข", "คิว": "QB2 · คิวข"}); b = json.dumps(k, ensure_ascii=False).encode()
        q = d / "in/ข่าว" / i["name"]; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(b)
    (d / "n.md").write_text(note, encoding="utf-8"); (d / "ports.json").write_text(json.dumps({"notes": {"ทะเบียนผู้อ่าน": {"file": "n.md", "editable": False}}}, ensure_ascii=False), encoding="utf-8")
    ins = [q.relative_to(d).as_posix() for q in (d / "in").rglob("*") if q.is_file()]
    (d / "_form_job.json").write_text(json.dumps({"box_id": "x", "box_label": "2.0ก คิดผู้อ่าน", "inputs": ins, "attempt": 1, "capabilities": {"form_result_folders": True, "form_result_from": True}}, ensure_ascii=False), encoding="utf-8")
    run = lambda s: subprocess.run([sys.executable, str(H.parent / "ใหม่/20ก.rules.py"), s, str(d)], capture_output=True, text=True, encoding="utf-8")
    r = run("before"); bf = json.loads((d / "_form_before.json").read_text(encoding="utf-8"))
    if "prompt" not in bf: return title, bf
    said = guide + "\n\n---\n" + bf["prompt"] + "\n\n" + "\n\n".join(f"### {a}\n" + next((d / i).read_text(encoding="utf-8") for i in ins if i == a or i.endswith(a)) for a in bf.get("attach", []))
    ans = C.ask(c, said, schema, "gpt-6-luna"); (d / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8"); r = run("after"); o = json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
    rec = next(iter(v for v in ans["record"].values() if isinstance(v, list))); return title, o.get("port") or o, [(x["กลุ่มคน"], x["เส้น"]) for x in rec]


with ThreadPoolExecutor(4) as ex:
    for r in ex.map(one, random.sample(L, 8)): print("-", r[0][:95], "→", str(r[1])[:160], *[f"\n     {a}" for a in (r[2] if len(r) > 2 else [])])
print(C.spent())
