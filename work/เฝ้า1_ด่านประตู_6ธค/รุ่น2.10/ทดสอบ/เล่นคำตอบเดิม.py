"""คำตอบเดิมของ 2.9 (119 + 91 + สอบ 12) ผ่านกติกา 2.10 · 0 โทเคน · ช่องใหม่ที่ไม่มีคำตอบ: ช่วงเวลา = วันเดียว (เอื้อให้ผ่านที่สุด) · เหตุกับผู้ใช้ = ไม่มี"""
import json, re, sys, gzip, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; G = H.parent; W1 = G.parent; S = Path(sys.argv[1]); OLD = "--old" in sys.argv
sys.path[:0] = [str(H), str(W1 / "รุ่น3.0_ผังที่ปรึกษา")]
import ทดสอบ_210 as t; nv = t.nv
RULES = W1 / "ใหม่" / "4.1ข News Value" / "ด่านประตู.rules.py" if OLD else nv.RULES
from อ่านข่าว import load119, HEAD, F119
def blob(s): b = urllib.request.urlopen("http://127.0.0.1:8790/api/blobs/" + s).read(); return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
T = F119.read_text(encoding="utf-8"); ms = list(HEAD.finditer(T)); md119 = {m.group(2): T[m.end():(ms[i+1].start() if i+1 < len(ms) else len(T))] for i, m in enumerate(ms)}
A = [(x["rec"]["ข่าว"], "119", x["rec"], None) for x in json.loads((W1/"รุ่น2.9/รอบจริง12ธค/ผล119ข่าว.json").read_text(encoding="utf-8"))]
def recs(x):
    if isinstance(x, dict):
        if "บัตรคิว" in x and "News Value" in x: yield x; return
        for v in x.values(): yield from recs(v)
    elif isinstance(x, list):
        for v in x: yield from recs(v)
R14 = {r["title"]: r for r in json.loads((S/"รอบ14/rows.json").read_text(encoding="utf-8"))}
md14 = lambda r: blob(next(s for n, s in r["items"].items() if n.endswith(".md") and not n.startswith("_"))).decode()
A += [(x["ข่าว"], "91", x, None) for x in recs(json.loads((S/"รอบ14/ตัดสิน91.json").read_text(encoding="utf-8")))]
X = {x["รหัส"]: x["ใบ"] for x in json.loads((W1/"รุ่น3.0_ผังที่ปรึกษา/สอบ12/ผู้สมัคร.json").read_text(encoding="utf-8"))}
A += [(k, "สอบ", v, X[k]) for k, v in json.loads((W1/"รุ่น3.0_ผังที่ปรึกษา/สอบ12/ผล29.json").read_text(encoding="utf-8"))["ผล"].items()]
flat = lambda s: re.sub(r"\s+", "", s)
def one(x):
    code, src, rec, md = x
    md = md or (md119[code] if src == "119" else md14(R14[rec["title"]]))
    tag = {"ข่าว": code, "title": rec["title"], "เรื่องโดยย่อ": "-", "เหตุการณ์ในข่าว": []}
    f = nv.as_folder_piece({rec["ไฟล์เดิม"]: md.encode(), f"_ป้ายข่าว-{code}.json": json.dumps(tag, ensure_ascii=False).encode()}, {"folder": code, "values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"]}})
    j = nv.Job(RULES, nv.PORTS, f, {"ลำดับเทรนด์": ("# ลำดับเทรนด์\n\n" + "".join(f"{i} {w}\n" for i, w in enumerate(rec["News Value"]["กระแส"]["เรื่อง"], 1)), False)})
    try:
        b = j.run("before")
        if "error" in b: return (code, src, rec, "พัง", b["error"], "")
        ai = "result" not in b
        if ai:
            pc = nv.pieces_of(b["prompt"]); N = lambda q, none=0: next((k for k, v in pc.items() if flat(v) == flat(q)), None) or next((k for k, v in pc.items() if flat(q)[:60] in flat(v)), none) if q else 0
            v, po = rec["News Value"], rec["นโยบาย"]
            mv = [{**{k: m[k] for k in m if k not in ("ยกคำ", "สถานะ", "ขนาด %", "ไม่นับเพราะ")}, "ท่อน": N(m["ยกคำ"], 1), **({} if OLD else {"ช่วงเวลา": "วันเดียว"})} for m in v["ผลกระทบ"]["การขยับ"]]
            r = {"การขยับ": mv, **{k: N(v[k]["ยกคำ"]) for k in ("โดดเด่น", "ขัดแย้ง", "ผิดจากที่มีคนคาดไว้", "ความสนใจของคน")}, "มีที่มา": N(rec["มีที่มา"]["ยกคำ"]),
                 "เรื่องหลัก": {"ท่อน": N(po["เรื่องหลัก"]["ยกคำ"], 1) or 1, "ขั้น": po["เรื่องหลัก"]["ขั้น"]}, "ชนิดตามนโยบาย": po["ชนิด"], "ท่อนชนิด": N(po["ยกคำ"]), "ท่อนวงเงิน": N(po["วงเงิน"]["ยกคำ"]), "สินทรัพย์หลักคือทองคำ": po["ทองคำ"]}
            if not OLD: r["เหตุกับผู้ใช้"] = dict(t.NOPE)
            b = {"result": j.run("after", {"record": r, "port": "คิวรอ"})}
            if "error" in b["result"]: return (code, src, rec, "พัง", b["result"]["error"], ai)
        made, _ = j.deliver(b["result"]); new = json.loads(next(y for k, y in made.items() if k.startswith("_คัดข่าว-")))
        return (code, src, rec, new["บัตรคิว"], new["เหตุผลบัตรคิว"], ai)
    finally: j.close()
with ThreadPoolExecutor(8) as ex: out = list(ex.map(one, A))
op = lambda q: q != "ทิ้ง"
print(len(out), "ไม่เรียก AI", sum(x[5] is False for x in out), "พัง", [x[:2] + (x[4][:120],) for x in out if x[3] == "พัง"])
print(Counter((x[1], x[2]["บัตรคิว"], x[3]) for x in out if x[2]["บัตรคิว"] != x[3]))
for code, src, rec, q, why, ai in out:
    if op(rec["บัตรคิว"]) != op(q): print(src, rec["บัตรคิว"], "→", q, "AI" if ai else "โปรแกรม", "|", rec["title"][:75], "|", why[:170])
