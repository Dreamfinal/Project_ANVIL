"""ติ๊ก "🔗 ไม่ให้ AI พิมพ์ลิงก์ (ANVIL ใส่ลิงก์ให้)" ทุกกล่องในเฝ้า 1–5 ที่ AI เขียนลิงก์ (5 ธ.ค. 2569 · ANVIL ข้อ 268)

คุณTop: "ตรวจโรงงานตั้งแต่เฝ้า1ถึงเฝ้า5 ตรงไหนมีการaiบันทึกลิ้ง ให้ติ๊กฟังค์ชั่นนี้ได้เลย"
รายการกล่อง.json (ทำจากการสำรวจผังตอนนั้น · หลักฐาน_ลิงก์ในคำตอบ.txt = ลิงก์ในคำตอบ AI ของงานล่าสุดแต่ละกล่อง):
- tick: กล่อง 🧠 AI คิดอย่างเดียว ที่ AI เขียนลิงก์ (ค้นเว็บแล้วจดแหล่ง · นักเขียน/บก. ที่เขียนบทความที่มีลิงก์ · นักแปลที่แปลบทความ
  ที่มีลิงก์ · นักเจาะภาพ) · กล่องนักเจาะ v2 11 หมวด และ 5.3 ติ๊กไปแล้วด้วย ../นักเจาะ_ลิงก์รหัส/ติ๊ก.py
- cannot: กล่อง Agent ธรรมดาที่ AI เปิดไฟล์เอง (เช่น เฝ้า 1 · 2.1–2.18 เฝ้าคู่แข่ง) ติ๊กนี้ยังใช้ไม่ได้ (ข้อ 268 ทำแค่โหมดแบบฟอร์ม)
แก้แค่ executor.links = "anvil" ที่ Agent ในคลังของแต่ละโรงงาน (PUT agents/<id> พร้อม base = rev เดิม) · ไม่แตะคู่มือ กติกา ท่อ
หยุดเป็นรายโรงงาน: มีรอบค้าง หรือมีคนเปิดกล่องที่จะแตะ = ข้ามโรงงานนั้น (บอกไว้) · ทำโรงงานอื่นต่อ
ผลข้างเคียง: งานของกล่องที่ติ๊กไปได้เฉพาะเครื่องที่อัป ANVIL รุ่นนี้ (ป้าย link-ids)

ใช้: python ติ๊ก.py (ดูอย่างเดียว) · --go · ย้อนกลับ: python ติ๊ก.py --คืน [--go] (def ก่อนติ๊กใน สำรอง_ก่อนติ๊ก.json)
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API = "http://127.0.0.1:8790"
CID = "claude-links-all"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
# --ยอมรอบ=<id,...>: รอบค้างที่ยอมให้มีได้ (เฉพาะจุด: รอบของคุณนุในเฝ้า 4 ที่ค้างรอ 📝 วางคำตอบ ตั้งแต่ 4 ธ.ค. ·
# รอบที่เริ่มแล้วใช้ผังรุ่นของมันเอง การแก้ Agent ไม่ไปถึง แบบ ../ชื่อกลาง_ข่าวซ้ำ/อัปเดตกล่อง.py)
ALLOW = {x for a in sys.argv if a.startswith("--ยอมรอบ=") for x in a.split("=", 1)[1].split(",") if x}
BAK = H / "สำรอง_ก่อนติ๊ก.json"
LIST = json.loads((H / "รายการกล่อง.json").read_text(encoding="utf-8"))["tick"]


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def room(qf):
    return call("POST", f"/api/live/{qf}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def running(qf) -> str | None:
    if call("GET", f"/api/flows/{qf}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    for x in call("GET", f"/api/flows/{qf}/runs?limit=50")["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] not in ("stopped", "finished", "cancelled", "failed") and x["run_id"] not in ALLOW:
            return f"รอบ {x['run_id']} ยัง {st['state']}"
    return None


bak = json.loads(BAK.read_text(encoding="utf-8")) if BAK.exists() else {"defs": {}, "revs": {}}
flows: dict[str, list] = {}
for x in LIST:
    flows.setdefault(x["flow"], []).append(x)
done_all, skipped = 0, []
for F, boxes in flows.items():
    qf = urllib.parse.quote(F)
    r0 = room(qf)
    nodes = {n["id"]: n for n in r0["doc"]["nodes"]}
    aids = {}
    for b in boxes:
        n = nodes.get(b["id"])
        a = ((n or {}).get("executor") or {}).get("agent", {}).get("id")
        if n is None or n.get("label") != b["label"] or not a:
            skipped.append(f"{F} · {b['label']}: ไม่เจอกล่องนี้ในผังแล้ว หรือไม่มี Agent")
            continue
        aids.setdefault(a, []).append(n["label"])
    lib = {a["id"]: a for a in call("POST", f"/api/flows/{qf}/agents/full", {"ids": sorted(aids)})["agents"]} if aids else {}
    if BACK:
        plan = [a for a in aids if a in bak["defs"] and lib[a]["def"].get("links") != bak["defs"][a].get("links")]
    else:
        plan = [a for a in aids if lib[a]["def"].get("links") != "anvil" and lib[a]["def"].get("answer") == "form"]
    busy = running(qf)
    locks = [f"{lk.get('name')} → {lk.get('key')}" for lk in r0.get("locks") or []
             if lk.get("key") in {b["id"] for b in boxes}]
    print(f"\n== {F}: {len(plan)} Agent ({sum(len(aids[a]) for a in plan)} กล่อง) · รอบค้าง: {busy or 'ไม่มี'} · "
          f"คนเปิดกล่อง: {locks or 'ไม่มี'}")
    for a in plan:
        print(f"  · {' / '.join(aids[a])} ({a} rev {lib[a]['rev'][:10]})")
    if not plan:
        continue
    if not GO:
        if busy or locks:
            print("  ตอนนี้ --go จะข้ามโรงงานนี้: มีรอบค้างหรือมีคนเปิดกล่อง")
        continue
    if busy or locks:
        skipped.append(f"{F}: ข้ามทั้งโรงงาน ({busy or ''} {locks or ''})")
        continue
    before = call("GET", f"/api/flows/{qf}/check")
    if not BACK:  # สำรองไม่ทับ: def ก่อนติ๊กครั้งแรกของแต่ละ Agent
        for a in plan:
            if a not in bak["defs"]:
                bak["defs"][a], bak["revs"][a] = lib[a]["def"], lib[a]["rev"]
        BAK.write_text(json.dumps(bak, ensure_ascii=False, indent=1), encoding="utf-8")
    revs = {}
    for a in plan:
        d = dict(lib[a]["def"])
        if BACK:
            d.pop("links", None)
            if bak["defs"][a].get("links") is not None:
                d["links"] = bak["defs"][a]["links"]
        else:
            d["links"] = "anvil"
        got = call("PUT", f"/api/flows/{qf}/agents/{a}", {"def": d, "base": lib[a]["rev"]})
        revs[a] = (got.get("agent", got))["rev"]
    miss = []
    for _ in range(20):  # ห้องผังรับ Agent ใหม่จากคลังให้กล่องเอง ไม่ทันที
        call("POST", f"/api/live/{qf}/flush", {})
        g = room(qf)["doc"]["nodes"]
        miss = [n["label"] for n in g if ((n.get("executor") or {}).get("agent") or {}).get("id") in revs
                and n["executor"]["agent"].get("rev") != revs[n["executor"]["agent"]["id"]]]
        if not miss:
            break
        time.sleep(1.5)
    after = call("GET", f"/api/flows/{qf}/check")
    key = lambda x: (x.get("level"), x.get("code"), x.get("message"))  # noqa: E731
    fresh = [x for x in after.get("issues", []) if key(x) not in {key(y) for y in before.get("issues", [])}]
    print(f"  อัป Agent {len(revs)} · กล่องที่ยังไม่ได้รุ่นใหม่: {miss or 'ไม่มี'} · ตรวจผัง {after.get('counts')} · ข้อใหม่: {fresh or 'ไม่มี'}")
    done_all += sum(len(aids[a]) for a in revs)
    if miss or any(x.get("level") == "error" for x in fresh):
        skipped.append(f"{F}: ผลไม่ตรง (ดูข้างบน) · คืนได้ด้วย --คืน --go")
print("\nสรุป:", ("ทำแล้ว " + str(done_all) + " กล่อง" if GO else "ดูอย่างเดียว (ใส่ --go เพื่อทำจริง)"),
      "· ข้าม/ปัญหา:", skipped or "ไม่มี")
