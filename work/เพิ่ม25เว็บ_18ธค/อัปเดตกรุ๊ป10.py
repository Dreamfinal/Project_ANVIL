"""เฝ้า 1 · เติม 25 เว็บเข้ากรุ๊ป "10 · เฝ้าคู่แข่ง รวมทุกเว็บ" (คุณTop 18 ธ.ค. 2569 "อย่าแยก…กรุ๊ป ทำใส่กรุ๊ปรวมเลย")
แก้ 4 อย่าง ไม่แตะท่อ เกต ถังความจำ หรือกรุ๊ปอื่น:
  1. Agent ของกล่อง 10.1 / 10.4 = ไฟล์ชุด 35 เว็บจาก สร้างไฟล์.py (กล่อง/รายชื่อ/ กล่อง/ใบข่าว/)
  2. Note "เว็บที่เปิด" เติมบรรทัดของ 25 เว็บต่อท้าย (บรรทัดเดิมไม่แตะ · Morningstar เริ่มเป็น ปิด)
  3. คำอธิบายกรุ๊ป 10 และกล่อง 10.4 ให้ตรงกับ 35 เว็บ
  python อัปเดตกรุ๊ป10.py Dev|v2              ดูอย่างเดียว
  python อัปเดตกรุ๊ป10.py Dev|v2 --go         สำรองของเดิมไว้ใน สำรอง_<Dev|v2>.json ก่อน แล้วใส่
  python อัปเดตกรุ๊ป10.py Dev|v2 --คืน --go   ย้อนกลับจากไฟล์สำรอง
ไม่หยุดรอบของใคร: รอบที่วิ่งอยู่ใช้ผังเดิมจนเปิดรอบใหม่ · หยุดเองถ้าของในโรงงานไม่ใช่ฉบับที่คาด (มีคนแก้ระหว่างนี้)"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
from สร้างไฟล์ import CARD_BOX, LIST_BOX, SIDES, SITES, build, note_lines  # noqa: E402

SIDE = sys.argv[1] if len(sys.argv) > 1 else ""
if SIDE not in SIDES:
    sys.exit("บอกโรงงาน: Dev หรือ v2")
API, F, CID = "http://127.0.0.1:8790", SIDES[SIDE], "claude-25-sites"
QF, SAVE = urllib.parse.quote(SIDES[SIDE], safe=""), H / f"สำรอง_{SIDE}.json"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
GROUP, PICK = "g_all_337ha563d", "เว็บที่เปิด"
OLD_TEN = "ryt9, BBC, CNA, CNBC, Daily Upside, Guardian, Kitco, Straits Times, Yahoo Finance, CoinDesk"
DETAIL = {  # (ข้อความเดิม, ข้อความใหม่) แทนทีละจุด ต้องเจอครั้งเดียวพอดี
    GROUP: [(f"10 เว็บในกรุ๊ปเดียว: {OLD_TEN}", f"35 เว็บในกรุ๊ปเดียว: {OLD_TEN}, {', '.join(SITES)}"),
            ("กรุ๊ปรายเว็บมีไว้ลองหรือซ่อมทีละเว็บ", "กรุ๊ปรายเว็บมีไว้ลองหรือซ่อมทีละเว็บ (25 เว็บที่เพิ่ม 18 ธ.ค. ไม่มีกรุ๊ปรายเว็บ อยู่ในกรุ๊ปนี้ที่เดียว)")],
    CARD_BOX: [("(ชุดเดียวกับกรุ๊ปรายเว็บ)", "(10 เว็บเดิมชุดเดียวกับกรุ๊ปรายเว็บ · 25 เว็บที่เพิ่ม 18 ธ.ค. มาจากข้อเสนอของทีม)")],
}


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def scripts_of(files, main):
    return {"scripts": [{"name": f, "sha256": sha(b), "size": len(b)} for f, b in files.items()], "main": main}


def fp(ex):
    """ลายนิ้วมือของไฟล์ในกล่องโปรแกรม (ไม่สนลำดับ)"""
    return sorted((s["name"], s["sha256"]) for s in ex.get("scripts") or []), ex.get("main")


def main():
    files = build()
    want = {LIST_BOX: scripts_of(files["รายชื่อ"], "ดูรายชื่อรวม.py"), CARD_BOX: scripts_of(files["ใบข่าว"], "ทำใบข่าวรวม.py")}
    going = call("GET", f"/api/flows/{QF}/going")["runs"]
    print(f"{F} · รอบที่วิ่งอยู่ {len(going)} (ไม่หยุด · ใช้ผังเดิมจนเปิดรอบใหม่)")
    doc = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})["doc"]
    by = {n["id"]: n for n in doc["nodes"]}
    saved = json.loads(SAVE.read_text(encoding="utf-8")) if BACK else None
    if BACK and not SAVE.exists():
        sys.exit(f"ไม่มี {SAVE.name}")

    plan = []
    for box in (LIST_BOX, CARD_BOX):
        aid = by[box]["executor"]["agent"]["id"]
        ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
        users = [x["id"] for x in doc["nodes"] if ((x.get("executor") or {}).get("agent") or {}).get("id") == aid]
        new = {**ag["def"], **want[box]}
        old = saved["agents"][aid]["def"] if BACK else None
        state = "ใหม่แล้ว" if fp(ag["def"]) == fp(new) else "เดิม"
        print(f"{by[box]['label']} | Agent {ag['name']} | ใช้ {len(users)} กล่อง | ตอนนี้ {state} | {len(ag['def'].get('scripts') or [])} → {len(new['scripts'])} ไฟล์")
        if not BACK and state == "เดิม" and len(ag["def"].get("scripts") or []) != 11:
            sys.exit("ไม่แก้: Agent ไม่ใช่ฉบับ 10 เว็บที่คาด (มีคนแก้) · ดูก่อน")
        plan.append((box, ag, users, old if BACK else new, state))

    nt = next(x for x in call("GET", f"/api/flows/{QF}/notes")["notes"] if x["name"] == PICK)
    add = note_lines()
    have_new = any(line.split(":")[0] in SITES for line in nt["text"].splitlines())
    note_new = nt["text"] if have_new else nt["text"].rstrip("\n") + "\n" + add
    print("Note เว็บที่เปิด:", "มีบรรทัดเว็บใหม่แล้ว" if have_new else f"จะเติม {len(SITES)} บรรทัด")

    det = {}
    for nid, pairs in DETAIL.items():
        d = by[nid].get("detail") or ""
        if BACK:
            det[nid] = saved["detail"][nid]
            continue
        for a, b in pairs:
            if b in d:
                continue
            if d.count(a) != 1:
                sys.exit(f"ไม่แก้: คำอธิบาย {by[nid]['label']} ไม่ใช่ฉบับที่คาด (หา {a[:40]!r} ไม่เจอครั้งเดียว)")
            d = d.replace(a, b)
        det[nid] = d
    for nid, d in det.items():
        print(f"คำอธิบาย {by[nid]['label']}:", "ไม่เปลี่ยน" if d == by[nid].get("detail") else f"→ {d[:220]}")
    if not GO:
        return print("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")

    if not BACK:
        if SAVE.exists():
            sys.exit(f"มี {SAVE.name} อยู่แล้ว ไม่เขียนทับ (ใส่ไปแล้ว? ดูด้วยคำสั่งไม่ใส่ --go)")
        SAVE.write_text(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "agents": {ag["id"]: ag for _, ag, _, _, _ in plan},
                                    "note": {"id": nt["id"], "text": nt["text"]}, "detail": {k: by[k].get("detail") for k in DETAIL}},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
        print("สำรองแล้ว", SAVE.name)
        for kind in files.values():
            for b in kind.values():
                call("PUT", f"/api/blobs/{sha(b)}", raw=b)
    for box, ag, users, df, state in plan:
        if not BACK and state == "ใหม่แล้ว":
            continue
        call("PUT", f"/api/flows/{QF}/agents/{ag['id']}", {"def": df, "base": ag["rev"]})
        left = users
        for _ in range(30):  # ห้องผังส่ง Agent ใหม่ให้กล่องที่ใช้เอง ไม่ทันที
            call("POST", f"/api/live/{QF}/flush", {})
            now = {n["id"]: n for n in call("GET", f"/api/flows/{QF}")["nodes"]}
            left = [u for u in users if fp(now[u]["executor"]) != fp(df)]
            if not left:
                break
            time.sleep(1.5)
        print(by[box]["label"], "| Agent", "คืนแล้ว" if BACK else "ใส่แล้ว", "| กล่องที่ยังไม่ได้", left or "ไม่มี")
        if left:
            sys.exit("หยุด: กล่องยังไม่ได้ของใหม่ · ย้อนกลับด้วย --คืน --go")
    text = saved["note"]["text"] if BACK else note_new
    if nt["text"] != text:
        call("PUT", f"/api/flows/{QF}/notes/{nt['id']}", {"text": text})
        print("Note เว็บที่เปิด", "คืนแล้ว" if BACK else "เติมแล้ว")
    r0 = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})
    ops = [{"k": "node", "id": k, "set": {"detail": d}} for k, d in det.items() if d != {n["id"]: n for n in r0["doc"]["nodes"]}[k].get("detail")]
    if ops:
        s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
        call("POST", f"/api/live/{QF}/flush", {})
        print("คำอธิบาย", "คืนแล้ว" if BACK else "แก้แล้ว", "· ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])


if __name__ == "__main__":
    main()
