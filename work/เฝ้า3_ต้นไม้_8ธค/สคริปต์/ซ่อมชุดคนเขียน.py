"""แผนแก้ลำต้น 3 ขั้น 3 (วัดส่วน 3ก): ป้อนคำตอบจริงของคนยกคำ (3.20) 45 งานเข้ากติกาใหม่ในเครื่อง ไม่เรียก AI ไม่แตะแล็บ
แล้วเก็บเฉพาะชิ้นที่ข้อเท็จจริงเปลี่ยน เป็นชุดใหม่ให้ วัดคนเขียน.py รันคนเขียน (3.21) ต่อ

python ซ่อมชุดคนเขียน.py บัญชีรอบ1 บัญชีรอบ2 บัญชีรอบ3
  ชิ้นขาเข้าของ 3.20 = ชิ้นขาออกเดิม (../ชุดคนเขียน/<รอบ>/) ลบ _ข้อเท็จจริงคัด ออก (ขาออก = ไฟล์ขาเข้าทุกไบต์ + _ข้อเท็จจริงคัด)
  คำตอบของ AI = คำตอบดิบใน log ของงาน 3.20 ในรอบนั้น (ตัวเดียวกับที่ ลองซ่อมคำยก.py ใช้)
  ผล: ../ชุดคนเขียน/ซ่อม<รอบ>.json + ../ชุดคนเขียน/ซ่อม<รอบ>/<รหัส>/ (เฉพาะชิ้นที่เปลี่ยน) · ตารางเทียบ → ../ผล/ซ่อมชุดคนเขียน.out.txt
"""
import gzip
import hashlib
import importlib.util
import json
import re
import sys
import urllib.request
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
SET, R = H.parent / "ชุดคนเขียน", H.parent / "ผล"
CUT = "_ข้อเท็จจริงคัด-{}.json"
spec = importlib.util.spec_from_file_location("t35", H.parents[1] / "เฝ้า3_ลำต้น_6ธค" / "ทดสอบ" / "ทดสอบ_ลำต้นย่อย.py")
t35 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t35)  # ตัวจำลองงานแบบ worker (Job) + กติกาในเครื่อง (รุ่นใหม่) + schema ตัวจริง
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 3"})["db"]]
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def blob(s):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{s}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert sha(b) == s
    return b


def answers(rnd: str) -> dict:
    """{รหัสข่าว: คำตอบดิบของ 3.20}"""
    rid = (R / f"รอบ{rnd}" / "run.txt").read_text(encoding="utf-8").split()[0]
    out = {}
    for j in db.jobs.find({"run_id": rid, "box": "b_v2w3_quote", "status": "DONE"}):
        log = blob(j["logs"][-1]["sha256"]).decode("utf-8", "replace")
        m = re.search(r"ข่าว ([0-9a-f]{10}) → ", log)
        i = log.rfind('{"port":"ยกคำแล้ว"')
        assert m and i >= 0, j["_id"]
        out[m.group(1)], _ = json.JSONDecoder().raw_decode(log[i:])
    return out


lines = []
say = lambda t="": (print(t), lines.append(t))  # noqa: E731
for rnd in sys.argv[1:]:
    ans = answers(rnd)
    pieces = json.loads((SET / f"{rnd}.json").read_text(encoding="utf-8"))
    assert len(pieces) == len(ans) == 15, (rnd, len(pieces), len(ans))
    out_dir, changed = SET / f"ซ่อม{rnd}", []
    say(f"## {rnd}")
    for p in pieces:
        code = p["data"]["folder"]
        d = SET / rnd / code
        files = {it["name"]: (d / it["name"]).read_bytes() for it in p["items"]}
        old = json.loads(files.pop(CUT.format(code)))
        j = t35.Job(t35.RULES, t35.LABELS["คนยกคำ"], t35.IN_PORT["คนยกคำ"], t35.PORTS["คนยกคำ"], files, data=p["data"])
        try:
            b = j.run("before")
            assert "attach" in b, b
            r = j.run("after", ans[code], t35.SCHEMA["คนยกคำ"])
            assert r.get("port") == "ยกคำแล้ว", (code, r.get("port"), r.get("error"))
            _, made, _ = j.deliver(r)
        finally:
            j.close()
        new = json.loads(made[CUT.format(code)])
        assert set(made) - {CUT.format(code)} == set(files), code  # ไฟล์อื่นเหมือนเดิมทุกชื่อ
        assert all(made[n] == files[n] for n in files), code  # และทุกไบต์
        key = lambda f: (f["หัวข้อ"], f["แหล่ง"], f["ข้อความ"])  # noqa: E731
        gained = [f for f in new["ข้อเท็จจริง"] if key(f) not in {key(g) for g in old["ข้อเท็จจริง"]}]
        lost = [f for f in old["ข้อเท็จจริง"] if key(f) not in {key(g) for g in new["ข้อเท็จจริง"]}]
        ev = lambda x: "ผ่าน" if any(f["หัวข้อ"] == "เกิดอะไรขึ้น" for f in x["ข้อเท็จจริง"]) else "จอด"  # noqa: E731
        say(f"- {code}: ข้อเท็จจริง {len(old['ข้อเท็จจริง'])} → {len(new['ข้อเท็จจริง'])} · ตัด {len(old['ตัดทิ้ง'])} → {len(new['ตัดทิ้ง'])}"
            f" · ซ่อม {len(new['ซ่อมคำยก'])} · ได้เพิ่ม {len(gained)} · หาย {len(lost)} · ทาง ข {ev(old)} → {ev(new)}")
        for f in gained:
            say(f"    + [{f['หัวข้อ']}] {f['แหล่ง']} {f['ข้อความ'][:160]}")
        for f in lost:
            say(f"    - [{f['หัวข้อ']}] {f['แหล่ง']} {f['ข้อความ'][:160]}")
        if not gained and not lost:
            continue
        for n, bts in made.items():
            f = out_dir / code / n
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(bts)
        changed.append({"items": [{"name": n, "sha256": sha(bts), "size": len(bts)} for n, bts in sorted(made.items())],
                        "data": p["data"]})
    (SET / f"ซ่อม{rnd}.json").write_text(json.dumps(changed, ensure_ascii=False, indent=1), encoding="utf-8")
    say(f"{rnd}: ชิ้นที่ข้อเท็จจริงเปลี่ยน {len(changed)} ชิ้น → ซ่อม{rnd}.json · {', '.join(x['data']['folder'] for x in changed)}")
    say()
(R / "ซ่อมชุดคนเขียน.out.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
