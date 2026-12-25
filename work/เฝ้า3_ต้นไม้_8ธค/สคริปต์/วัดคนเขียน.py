"""แผนแก้ลำต้น 2 ข้อ 4: วัดเฉพาะกล่อง 3.21 คนเขียนลำต้น บนของที่ 3.20 คนยกคำส่งออกจริง (ชุดแช่แข็ง · ไม่รันนักค้นซ้ำ)

python วัดคนเขียน.py เก็บ <รอบ> …            เก็บชิ้นที่ 3.20 ส่งออก (ยกคำแล้ว) ของรอบลำต้นที่บอก → ../ชุดคนเขียน/<รอบ>.json + ไฟล์จริง
python วัดคนเขียน.py ลองก่อน <รอบ> …          ชิ้นทุกชิ้นผ่าน before ของคนเขียน (กติกาในเครื่อง) ไม่เรียก AI
python วัดคนเขียน.py ผัง [--คืน] [--go]        ใส่ (หรือถอด) 📥 ช่องรับหน้า 3.21 ในกรุ๊ปลำต้นของแล็บ (ไม่เริ่มเอง)
python วัดคนเขียน.py รัน <รอบ> <ชื่อ> [--ข่าว=a,b] [--go]   นำเข้าชิ้นของรอบนั้นที่ช่องรับหน้า 3.21 แล้ว ▶ Luna high
  ผลรอบ → ../ผล/รอบ<ชื่อ>/run.txt (นับด้วย นับลำต้น.py <ชื่อ> ได้เหมือนรอบลำต้น)
"""
import gzip
import hashlib
import importlib.util
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
SET = H.parent / "ชุดคนเขียน"
API = "http://127.0.0.1:8790"
LAB = "แล็บไม้บรรทัด เฝ้า 3"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"}
IN_W, WB, WPORT, TRUNK = "t_w3_in_write", "b_v2w3_write", "p_v2w3_write_in", "g_v2w3_trunk"
EDGE = "e_w3_in_write"
STOP, STOP_EDGE, MAIN_IN = "t_w3_stoptrunk", "e_v2w3_040", "t_v2_in_w3"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
GO = "--go" in sys.argv
q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None, ctype="application/json"):
    if m != "GET" and not GO:
        raise SystemExit(f"ดูอย่างเดียว: ไม่ส่ง {m} {p} (ใส่ --go)")
    data = raw if raw is not None else (json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None)
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def blob(s):
    b = urllib.request.urlopen(f"{API}/api/blobs/{s}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert sha(b) == s
    return b


def keep(rounds):
    from pymongo import MongoClient
    c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
    db = c[c["anvil"].factory_dbs.find_one({"name": LAB})["db"]]
    for rnd in rounds:
        rid = (H.parent / "ผล" / f"รอบ{rnd}" / "run.txt").read_text(encoding="utf-8").split()[0]
        ps = list(db.packets.find({"run_id": rid, "origin.box": "b_v2w3_quote", "origin.port": "p_v2w3_quote_out"}))
        codes = [p["data"]["folder"] for p in ps]
        assert len(codes) == len(set(codes)) == 15, (rnd, len(codes), len(set(codes)))
        pieces = []
        for p in sorted(ps, key=lambda p: p["data"]["folder"]):
            d = SET / rnd / p["data"]["folder"]
            for it in p["items"]:
                f = d / it["name"]
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(blob(it["sha256"]))
            pieces.append({"items": [{"name": it["name"], "sha256": it["sha256"], "size": it.get("size")} for it in p["items"]],
                           "data": p["data"]})
        (SET / f"{rnd}.json").write_text(json.dumps(pieces, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{rnd}: {len(pieces)} ชิ้น · {sum(len(p['items']) for p in pieces)} ไฟล์ → {SET / rnd}")


def pieces_of(rnd):
    return json.loads((SET / f"{rnd}.json").read_text(encoding="utf-8"))


def files_of(rnd, p):
    d = SET / rnd / p["data"]["folder"]
    out = {}
    for it in p["items"]:
        b = (d / it["name"]).read_bytes()
        assert sha(b) == it["sha256"], it["name"]
        out[it["name"]] = b
    return out


def dry(rounds):
    spec = importlib.util.spec_from_file_location("t35", H.parents[1] / "เฝ้า3_ลำต้น_6ธค" / "ทดสอบ" / "ทดสอบ_ลำต้นย่อย.py")
    t35 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t35)
    bad = 0
    for rnd in rounds:
        for p in pieces_of(rnd):
            j = t35.Job(t35.RULES, "3.21 คนเขียนลำต้น", "ยกคำแล้ว", t35.PORTS["คนเขียนลำต้น"], files_of(rnd, p), data=p["data"])
            r = j.run("before")
            j.close()
            ok = "error" not in r and "result" not in r and bool(r.get("attach")) and "## ข้อเท็จจริงที่ตรวจคำยก" in (r.get("prompt") or "")
            bad += not ok
            print(rnd, p["data"]["folder"], "ผ่าน" if ok else f"หยุด: {r.get('error') or r.get('result')}",
                  f"· คำสั่ง {len(r.get('prompt') or ''):,} ตัวอักษร · แนบ {len(r.get('attach') or [])}")
    print("หยุด", bad, "ชิ้น")


def check_flow(doc):
    sends = {(n.get("gate") or {}).get("factory") for n in doc["nodes"] if (n.get("gate") or {}).get("type") == "send"}
    assert not sends & REAL, sends
    sys.path.insert(0, str(H.parents[2] / "server"))
    from anvil.compile import compile_flow
    res = compile_flow(doc)
    out = [(i.get("level"), i.get("code"), i.get("message")) for i in res.get("issues") or []]
    print(f"ตรวจผัง: compile_flow ok={res.get('ok')} · ข้อสังเกต {out or 'ไม่มี'}")
    assert res.get("ok"), out


def layout(back):
    d = call("GET", f"/api/flows/{q(LAB)}")
    N = {n["id"]: n for n in d["nodes"]}
    if back:
        d["nodes"] = [n for n in d["nodes"] if n["id"] != IN_W]
        d["edges"] = [e for e in d["edges"] if e["id"] != EDGE]
        say = "ถอดช่องรับหน้า 3.21"
    else:
        if IN_W in N:
            sys.exit("มีช่องรับหน้า 3.21 แล้ว")
        w = N[WB]
        d["nodes"].append({"id": IN_W, "kind": "gate", "parent": TRUNK, "label": "รับ · ยกคำแล้ว (แล็บวัดคนเขียน)",
                           "detail": "แผนแก้ลำต้น 2: ป้อนชิ้นที่ 3.20 ส่งออกจริงเข้า 3.21 ตรง ๆ เพื่อวัดคนเขียนอย่างเดียว · ถอดด้วย วัดคนเขียน.py ผัง --คืน --go",
                           "x": w["x"] - 330, "y": w["y"] + 160, "inputs": [], "outputs": [{"id": "out", "name": "ออก"}],
                           "gate": {"type": "receive", "autostart": False}})
        d["edges"].append({"id": EDGE, "from": {"node": IN_W, "port": "out"}, "to": {"node": WB, "port": WPORT}})
        say = "ใส่ช่องรับหน้า 3.21"
    check_flow(d)
    print(say, "(ดูอย่างเดียว)" if not GO else "")
    if GO:
        call("PUT", f"/api/flows/{q(LAB)}", d)
        print("ลงแล้ว")


def run(rnd, name):
    out = H.parent / "ผล" / f"รอบ{name}"
    if (out / "run.txt").exists():
        sys.exit(f"รอบ {name} รันไปแล้ว ใช้ชื่อใหม่")
    pieces = pieces_of(rnd)
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--ข่าว=")), None)
    if only is not None:
        unknown = set(only) - {p["data"]["folder"] for p in pieces}
        if unknown or not only:
            sys.exit(f"รหัสข่าวไม่อยู่ในชุด: {unknown or 'ว่าง'}")
        pieces = [p for p in pieces if p["data"]["folder"] in only]
    d = call("GET", f"/api/flows/{q(LAB)}")
    N = {n["id"]: n for n in d["nodes"]}
    sends = {(n.get("gate") or {}).get("factory") for n in d["nodes"] if (n.get("gate") or {}).get("type") == "send"}
    if sends & REAL:
        sys.exit(f"หยุด: แล็บมีทางส่งไปโรงงานจริง {sends}")
    if IN_W not in N or N[IN_W]["gate"].get("autostart"):
        sys.exit("หยุด: ไม่มีช่องรับหน้า 3.21 หรือเปิดเริ่มเองอยู่")
    if not any(e["id"] == STOP_EDGE and e["to"]["node"] == STOP for e in d["edges"]) or N[STOP]["gate"].get("open") is not False:
        sys.exit("หยุด: ทางออกลำต้นไม่ได้ไปที่ 📥 หยุดหลังลำต้น (ช่องออกปิด)")
    waiting = call("GET", f"/api/flows/{q(LAB)}/inbox")["waiting"]
    if waiting:
        sys.exit(f"หยุด: ช่องรับของแล็บมีของรออยู่ {waiting}")
    print(f"รอบ {name}: {len(pieces)} ชิ้นจาก {rnd} · ส่งไป {sends or 'ไม่มี'}")
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    for p in pieces:
        for nm, b in files_of(rnd, p).items():
            call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
    label = f"ชุดคนเขียน {rnd} {name}"
    print("นำเข้า", call("POST", f"/api/flows/{q(LAB)}/inbox/import", {"inbox": IN_W, "pieces": pieces, "label": label}))
    r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA})
    rid = r.get("run_id") or r.get("id")
    out.mkdir(parents=True, exist_ok=True)
    (out / "run.txt").write_text(f"{rid} {label}\n", encoding="utf-8")
    print("▶", LAB, rid)


args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit(__doc__)
cmd, rest = args[0], args[1:]
if cmd == "เก็บ":
    keep(rest)
elif cmd == "ลองก่อน":
    dry(rest)
elif cmd == "ผัง":
    layout("--คืน" in sys.argv)
elif cmd == "รัน" and len(rest) == 2:
    run(*rest)
else:
    sys.exit(__doc__)
