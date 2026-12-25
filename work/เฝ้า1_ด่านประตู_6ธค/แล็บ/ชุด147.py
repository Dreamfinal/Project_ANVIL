"""ชุด 147: ข่าวที่คุณTop รันค้างไว้ในกล่อง 1.4 ทำใบข่าว ryt9 ของเฝ้า 1 จริง (5 ธ.ค. 2569) ใช้วัดแล็บผัง เฝ้า 1 (7 ธ.ค. 2569)

คุณTop: "ฉันรันข่าวคาไว้ในกล่อง 147ข่าว เอามาใช้ในแล๊ปสิ ว่าตอนคัดกรอง 147 มันจะคัดออกไปได้ดีแค่ไหน"
เกณฑ์ (คุณTop 7 ธ.ค.): ตัดสินถูก 80% ขึ้นไป 3 รอบติด จึงแช่แข็งเฝ้า 1 · เฉลย = กรรมการภายนอก 2 ตัวปิดตา (ผมตัดสินข้อที่เห็นต่าง)

  python ชุด147.py ดึง           อ่านเฝ้า 1 จริงอย่างเดียว → ชุด147/pieces.json · ข่าว/<รหัส>/ข่าวต้นทาง.md · รายชื่อ
  python ชุด147.py รัน <รอบ> [--go]   ล้างความจำของแล็บ (ถัง + 2 Note) · ปิดช่องออกตู้ · นำเข้า 147 ชิ้น · ▶ Luna high
รัน: cd work/เฝ้า1_ด่านประตู_6ธค/แล็บ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ชุด147.py …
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
OUT = H / "ชุด147"
PROOF = H.parents[1] / "เฝ้า123_วางทฤษฎี_5ธค" / "ห้องทดลอง_ผู้อ่าน"
API = "http://127.0.0.1:8790"
REAL, LAB = "เฝ้า 1 เฝ้าคู่แข่ง", "แล็บผัง เฝ้า 1"
SRC_NODE = "b_xu84tk63d"  # 1.4 ทำใบข่าว ryt9
IN1, CAB = "t_lab1_in", "t_v2w1_cab"
BUCKET = "แล็บ · สาย v2 ข่าวเข้าคัด"
LAB_NOTES = ("ข่าวที่ส่งต่อแล้ว v2", "ผลคัดข่าว v2")
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
q = urllib.parse.quote


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:400]}")


def blob(sha):
    with urllib.request.urlopen(f"{API}/api/blobs/{sha}", timeout=60) as r:
        return r.read()


def nid(url):
    return hashlib.sha256(url.strip().strip("<>").strip().encode("utf-8")).hexdigest()[:10]


def used_before():
    sys.path.insert(0, str(PROOF))
    from ลอง import RULER, WIDE  # noqa: PLC0415
    used = {p.name for p in (PROOF / "ผล_พิสูจน์").iterdir() if p.is_dir()} | set(RULER) | set(WIDE)
    for s in ("ชุด2", "ชุด3"):
        used |= {p.name for p in (H / s / "ข่าว").iterdir()}
    return used


mode = sys.argv[1] if len(sys.argv) > 1 else ""
if mode == "ดึง":
    st = call("GET", f"/api/flows/{q(REAL)}/stock/{SRC_NODE}")
    assert not st.get("more"), "ชิ้นในกล่องมากกว่าที่อ่านได้ในครั้งเดียว"
    used = used_before()
    pieces, listing = [], []
    for p in st["pieces"]:
        url, title = p["data"]["values"]["url"], p["data"]["values"]["title"]
        fid = nid(url)
        (it,) = p["items"]
        text = blob(it["sha256"])
        assert hashlib.sha256(text).hexdigest() == it["sha256"]
        d = OUT / "ข่าว" / fid
        d.mkdir(parents=True, exist_ok=True)
        (d / "ข่าวต้นทาง.md").write_bytes(text)
        pieces.append({"รหัส": fid, "ใช้แล้ว": fid in used, "items": p["items"], "data": p["data"]})
        listing.append(f"- {fid} · {title[:120]}")
    assert len({x["รหัส"] for x in pieces}) == len(pieces), "รหัสข่าวซ้ำ"
    (OUT / "pieces.json").write_text(json.dumps(pieces, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "กรรมการ").mkdir(exist_ok=True)
    listing.sort()
    (OUT / "กรรมการ" / "รายชื่อข่าว.md").write_text("\n".join(listing) + "\n", encoding="utf-8")
    for i in range(3):  # กรรมการหนึ่งตัวอ่านทีละ 49 ข่าว (147 ข่าวยาวเกินอ่านรอบเดียว)
        (OUT / "กรรมการ" / f"รายชื่อข่าว-{i + 1}.md").write_text("\n".join(listing[i::3]) + "\n", encoding="utf-8")
    print(f"ดึง {len(pieces)} ข่าว · เคยใช้ทดสอบ {sum(x['ใช้แล้ว'] for x in pieces)} · ใหม่ {sum(not x['ใช้แล้ว'] for x in pieces)}")

elif mode == "รัน":
    rnd = sys.argv[2]
    pieces = json.loads((OUT / "pieces.json").read_text(encoding="utf-8"))
    print(f"รอบ {rnd}: {len(pieces)} ข่าว → {LAB}")
    if "--go" not in sys.argv:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    print("ล้างถัง", BUCKET, call("POST", f"/api/memory/{q(BUCKET)}/delete", {"all": True}))
    notes = {n["name"]: n for n in call("GET", f"/api/flows/{q(LAB)}/notes")["notes"]}
    for name in LAB_NOTES:
        n = notes[name]
        head = "\n".join(ln for ln in n["text"].splitlines() if not ln.startswith("- ")).rstrip() + "\n"
        call("PUT", f"/api/flows/{q(LAB)}/notes/{n['id']}", {"text": head})
        print("ล้าง Note", name)
    d = call("GET", f"/api/flows/{q(LAB)}")
    cab = next(n for n in d["nodes"] if n["id"] == CAB)
    if cab["gate"].get("open") is not False:
        cab["gate"]["open"] = False  # วัดเฝ้า 1 อย่างเดียว ไม่ส่งต่อแล็บเฝ้า 2
        call("PUT", f"/api/flows/{q(LAB)}", d)
        print("ปิดช่องออกของตู้ในแล็บเฝ้า 1")
    items = [{"items": p["items"], "data": p["data"]} for p in pieces]
    print("นำเข้า", call("POST", f"/api/flows/{q(LAB)}/inbox/import", {"inbox": IN1, "pieces": items, "label": f"ชุด147 รอบ {rnd}"}))
    r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA})
    rid = r.get("run_id")
    (OUT / f"รอบ{rnd}").mkdir(exist_ok=True)
    (OUT / f"รอบ{rnd}" / "run.txt").write_text(str(rid), encoding="utf-8")
    print("▶", LAB, rid)
else:
    sys.exit(__doc__)
