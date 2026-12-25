"""ลองกติกา 4.1ก ก่อนแก้/หลังแก้ กับคำตอบจริงของ AI ทุกครั้งที่เก็บไว้ในประวัติรัน (อ่านฐานข้อมูลอย่างเดียว ไม่เรียก AI)
รัน: server/.venv/Scripts/python.exe ลองกับคำตอบจริง.py"""
import json, re, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
import gridfs
from pymongo import MongoClient

HERE = Path(__file__).parent
OLD, NEW = HERE / "ติดป้าย.rules.ก่อนแก้.py", HERE / "ติดป้าย.rules.py"
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", serverSelectionTimeoutMS=5000)
files, bucket = c["anvil"]["blobs.files"], gridfs.GridFSBucket(c["anvil"], bucket_name="blobs")
db = c["anvil_f_06852e59"]


def blob(sha):
    f = files.find_one({"$or": [{"filename": sha}, {"_id": sha}, {"metadata.sha256": sha}]})
    return bucket.open_download_stream(f["_id"]).read()


def answer(log):
    best = None
    for m in re.finditer(r'\{\s*"record"', log):
        try:
            best, _ = json.JSONDecoder().raw_decode(log[m.start():])
        except ValueError:
            pass
    return best


def run(rules, packet, ans):
    with tempfile.TemporaryDirectory() as t:
        d, ins = Path(t), []
        for it in packet["items"]:
            p = d / "in" / "ข่าว" / it["name"]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(blob(it["sha256"]))
            ins.append(p.relative_to(d).as_posix())
        (d / "in/ข่าว/_data-1.json").write_text(json.dumps(packet["data"], ensure_ascii=False, default=str), encoding="utf-8")
        (d / "_form_job.json").write_text(json.dumps({"inputs": [*ins, "in/ข่าว/_data-1.json"], "ports_out": ["ติดป้ายแล้ว", "พักงาน"],
            "capabilities": {"form_result_folders": True, "form_result_from": True}}, ensure_ascii=False), encoding="utf-8")
        (d / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, str(rules), "after", str(d)], capture_output=True, text=True, encoding="utf-8",
                           env={**__import__("os").environ, "PYTHONUTF8": "1"})
        if r.returncode:
            return {"crash": r.stderr[-600:]}
        out = json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
        if "error" in out:
            return {"error": out["error"]}
        tag = next(f["json"] for f in out["files"] if "json" in f)
        tag.pop("เวลาอ่าน")
        return {"tag": tag}


if __name__ == "__main__":
    n = Counter()
    for j in db.jobs.find({"box": "b_v2w1_41", "logs.0": {"$exists": True}}):
        packet = db.packets.find_one({"_id": j["inputs"]["p_v2w1_41_in"][0]})
        for l in j["logs"]:
            ans = answer(blob(l["sha256"]).decode("utf-8", "replace"))
            if not ans or not packet:
                n["อ่านคำตอบไม่ได้"] += 1
                continue
            a, b = run(OLD, packet, ans), run(NEW, packet, ans)
            if l["ok"]:
                same = a == b and "tag" in a
                n["ผ่านอยู่แล้ว · ผลเหมือนเดิม" if same else "ผ่านอยู่แล้ว · ผลเปลี่ยน"] += 1
                if not same:
                    print("!! เปลี่ยน", j["_id"], a, b, sep="\n")
                continue
            ok = "tag" in b
            n["เคยพัง · ตัวเก่ายังพัง" if "error" in a else "เคยพัง · ตัวเก่ากลับผ่าน"] += 1
            n["เคยพัง · ตัวใหม่ผ่าน" if ok else "เคยพัง · ตัวใหม่ไม่ผ่าน"] += 1
            print(f"-- {j['_id'][-6:]} ครั้งที่ {l['attempt']}\n   เดิม: {a.get('error') or a}")
            print("   ใหม่:", json.dumps(b["tag"]["ป้าย"], ensure_ascii=False) if ok else b)
            if ok and b["tag"]["เหตุการณ์ในข่าว"] != ans["record"]["เหตุการณ์ในข่าว"]:
                print("   ประโยคที่ซ่อม:", [e for e in b["tag"]["เหตุการณ์ในข่าว"] if e not in ans["record"]["เหตุการณ์ในข่าว"]])
    for k, v in n.items():
        print(v, k)
