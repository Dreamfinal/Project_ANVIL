"""แผนแก้ลำต้น 6 ขั้น 1: ป้อนขาเข้าของ 3.20 (คนยกคำ) ทีละใบ ทีละรอบ เข้าแล็บ แล้ว ▶ Luna high (ลอกแบบ สคริปต์/วัดคนเขียน.py)

ขาเข้า = ชิ้นใน ชุดคนเขียน/บัญชีรอบN/<รหัส>/ ลบ _ข้อเท็จจริงคัด ออก (ตัวเดียวกับ ลองขาเข้า.py)
ทางเดิน: 📥 ช่องรับหน้า 3.20 (ชั่วคราว · ไม่เริ่มเอง) → 3.20 → 3.21 → 📥 หยุดหลังลำต้น (ช่องออกปิด)
หนึ่งครั้ง = หนึ่งชิ้นที่มีป้ายของตัวเอง (ใบซ้ำในรอบเดียวกันได้ เพราะนับแยกตามป้ายและเส้นทาง)

python รันขั้น1.py ผัง [--คืน] [--go]          ใส่ (หรือถอด) ช่องรับหน้า 3.20 ในกรุ๊ปลำต้นของแล็บ
python รันขั้น1.py รัน <ใบ>=<ชื่อรอบ> … [--go]  นำเข้าทุกชิ้นที่ช่องรับหน้า 3.20 แล้ว ▶ รอบเดียว → ../ผล/รอบ<ชื่อรอบ>/run.txt
  ใบ: โลก1 โลก3 นิวยอร์ก3 คุมโลก2 คุมโซลาร์2 คุมNvidia1 คุมAirAsia1
  นับผลด้วย ../สคริปต์/นับลำต้น.py <ชื่อรอบ> (ผลเจาะ → ../ผล/รอบ<ชื่อรอบ>/ลำต้น/<รหัส>/) แล้ว ตัวเช็ก.py <ใบ> ผล/รอบ<ชื่อรอบ>/ลำต้น/<รหัส>
"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
W = H.parent
API = "http://127.0.0.1:8790"
LAB = "แล็บไม้บรรทัด เฝ้า 3"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"}
IN_Q, QB, QPORT, TRUNK, EDGE = "t_w3_in_quote", "b_v2w3_quote", "p_v2w3_quote_in", "g_v2w3_trunk", "e_w3_in_quote"
STOP, STOP_EDGE = "t_w3_stoptrunk", "e_v2w3_040"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
CUT = "_ข้อเท็จจริงคัด-{}.json"
TRY = {"โลก1": (1, "767159b5f1"), "โลก3": (3, "767159b5f1"), "นิวยอร์ก3": (3, "e4359b0b98"), "คุมโลก2": (2, "767159b5f1"),
       "คุมโซลาร์2": (2, "7596b36dd5"), "คุมNvidia1": (1, "506213fe06"), "คุมAirAsia1": (1, "8b1e0556de")}
GO = "--go" in sys.argv
q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
NEW_MD = W.parent / "เฝ้า3_ลำต้น_6ธค" / "ใหม่" / "ลำต้นย่อย"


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


def check_flow(doc):
    sends = {(n.get("gate") or {}).get("factory") for n in doc["nodes"] if (n.get("gate") or {}).get("type") == "send"}
    assert not sends & REAL, sends
    sys.path.insert(0, str(W.parents[1] / "server"))
    from anvil.compile import compile_flow
    res = compile_flow(doc)
    out = [(i.get("level"), i.get("code"), i.get("message")) for i in res.get("issues") or []]
    print(f"ตรวจผัง: compile_flow ok={res.get('ok')} · ข้อสังเกต {out or 'ไม่มี'}")
    assert res.get("ok"), out


def layout(back):
    d = call("GET", f"/api/flows/{q(LAB)}")
    N = {n["id"]: n for n in d["nodes"]}
    if back:
        if IN_Q not in N:
            sys.exit("ไม่มีช่องรับหน้า 3.20 อยู่แล้ว")
        d["nodes"] = [n for n in d["nodes"] if n["id"] != IN_Q]
        d["edges"] = [e for e in d["edges"] if e["id"] != EDGE]
        say = "ถอดช่องรับหน้า 3.20"
    else:
        if IN_Q in N:
            sys.exit("มีช่องรับหน้า 3.20 แล้ว")
        b = N[QB]
        d["nodes"].append({"id": IN_Q, "kind": "gate", "parent": TRUNK, "label": "รับ · ขาเข้าคนยกคำ (แล็บแก้ 6)",
                           "detail": "แผนแก้ลำต้น 6 ขั้น 1–2: ป้อนขาเข้าเดิมของ 3.20 ตรง ๆ เพื่อวัดคนยกคำ + คนเขียน · "
                                     "ถอดด้วย แก้6_ขั้น1/รันขั้น1.py ผัง --คืน --go",
                           "x": b["x"] - 330, "y": b["y"] + 160, "inputs": [], "outputs": [{"id": "out", "name": "ออก"}],
                           "gate": {"type": "receive", "autostart": False}})
        d["edges"].append({"id": EDGE, "from": {"node": IN_Q, "port": "out"}, "to": {"node": QB, "port": QPORT}})
        say = "ใส่ช่องรับหน้า 3.20"
    check_flow(d)
    print(say, "(ดูอย่างเดียว)" if not GO else "")
    if GO:
        call("PUT", f"/api/flows/{q(LAB)}", d)
        print("ลงแล้ว")


def piece_of(sheet):
    rnd, code = TRY[sheet]
    p = {x["data"]["folder"]: x for x in json.loads((W / "ชุดคนเขียน" / f"บัญชีรอบ{rnd}.json").read_text(encoding="utf-8"))}[code]
    d = W / "ชุดคนเขียน" / f"บัญชีรอบ{rnd}" / code
    files = {}
    for it in p["items"]:
        b = (d / it["name"]).read_bytes()
        assert sha(b) == it["sha256"], it["name"]
        files[it["name"]] = b
    files.pop(CUT.format(code))
    items = [it for it in p["items"] if it["name"] != CUT.format(code)]
    assert len(items) == len(p["items"]) - 1
    return {"items": [{"name": it["name"], "sha256": it["sha256"], "size": it.get("size")} for it in items], "data": p["data"]}, files


def manuals_live(d):
    N = {n["id"]: n for n in d["nodes"]}
    for box, f in ((QB, "คนยกคำ.AGENTS.md"), ("b_v2w3_write", "คนเขียนลำต้น.AGENTS.md")):
        want = (NEW_MD / f).read_text(encoding="utf-8")
        if N[box]["executor"].get("agents_md") != want:
            sys.exit(f"หยุด: คู่มือของ {box} ในแล็บไม่ตรงกับ {f} (ลง ลงลำต้น.py --go ก่อน)")


def run(pairs):
    """pairs = [(ใบ, ชื่อรอบ)] · นำเข้าทุกชิ้นก่อน แล้ว ▶ รอบเดียว (รอบที่กำลังเดินจะรับชิ้นที่นำเข้าทีหลังทันที
    · 9 ธ.ค. ทองโลก ร1 นำเข้า-▶ ทีละครั้ง ชิ้นที่ 2–3 จึงเข้ารอบแรก และรอบที่ 2–3 ว่าง) · แต่ละชิ้นมีป้ายของตัวเอง
    นับลำต้น.py แยกตามป้าย ทุกชื่อรอบจึงชี้ run เดียวกันได้"""
    if not pairs or any(sh not in TRY for sh, _ in pairs) or len({nm for _, nm in pairs}) != len(pairs):
        sys.exit(f"ใบไม่รู้จักหรือชื่อรอบซ้ำ: {pairs}")
    for _, name in pairs:
        if (W / "ผล" / f"รอบ{name}" / "run.txt").exists():
            sys.exit(f"รอบ {name} รันไปแล้ว ใช้ชื่อใหม่")
    d = call("GET", f"/api/flows/{q(LAB)}")
    N = {n["id"]: n for n in d["nodes"]}
    sends = {(n.get("gate") or {}).get("factory") for n in d["nodes"] if (n.get("gate") or {}).get("type") == "send"}
    if sends & REAL:
        sys.exit(f"หยุด: แล็บมีทางส่งไปโรงงานจริง {sends}")
    if IN_Q not in N or N[IN_Q]["gate"].get("autostart"):
        sys.exit("หยุด: ไม่มีช่องรับหน้า 3.20 หรือเปิดเริ่มเองอยู่")
    if not any(e["id"] == STOP_EDGE and e["to"]["node"] == STOP for e in d["edges"]) or N[STOP]["gate"].get("open") is not False:
        sys.exit("หยุด: ทางออกลำต้นไม่ได้ไปที่ 📥 หยุดหลังลำต้น (ช่องออกปิด)")
    manuals_live(d)
    going = [r["run_id"] for r in call("GET", "/api/runs?limit=50") if r.get("name") == LAB and not r.get("cancelled")
             and call("GET", f"/api/runs/{r['run_id']}").get("state") != "finished"]
    if going:
        sys.exit(f"หยุด: แล็บมีรอบที่กำลังเดิน {going} (ชิ้นที่นำเข้าจะเข้ารอบนั้น)")
    waiting = call("GET", f"/api/flows/{q(LAB)}/inbox")["waiting"]
    if waiting:
        sys.exit(f"หยุด: ช่องรับของแล็บมีของรออยู่ {waiting}")
    print(f"{len(pairs)} ชิ้น: {pairs} · ส่งไป {sends or 'ไม่มี'}")
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    labels = []
    for sheet, name in pairs:
        piece, files = piece_of(sheet)
        for b in files.values():
            call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
        label = f"แก้6 ขั้น1 {sheet} {name}"
        r = call("POST", f"/api/flows/{q(LAB)}/inbox/import", {"inbox": IN_Q, "pieces": [piece], "label": label})
        if r.get("taken"):
            sys.exit(f"หยุด: ชิ้น {name} ถูกรอบอื่นรับไป {r}")
        labels.append((name, label))
    r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA})
    rid = r.get("run_id") or r.get("id")
    for name, label in labels:
        out = W / "ผล" / f"รอบ{name}"
        out.mkdir(parents=True, exist_ok=True)
        (out / "run.txt").write_text(f"{rid} {label}\n", encoding="utf-8")
    left = call("GET", f"/api/flows/{q(LAB)}/inbox")["waiting"]
    print("▶", LAB, rid, "· ช่องรับยังมีของรอ" if left else "· ช่องรับว่างแล้ว", left or "")


args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit(__doc__)
cmd, rest = args[0], args[1:]
if cmd == "ผัง":
    layout("--คืน" in sys.argv)
elif cmd == "รัน" and rest and all("=" in a for a in rest):
    run([tuple(a.split("=", 1)) for a in rest])
else:
    sys.exit(__doc__)
