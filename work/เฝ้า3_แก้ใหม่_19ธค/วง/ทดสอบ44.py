"""4.4 ใหม่: ใบคำสั่งเหมือนเดิมทุกตัว ต่อท้ายด้วยรายชื่อเว็บที่ดึงไม่ได้ · ใช้บัญชีชั่วคราว ไม่แตะบัญชีจริง"""
from ห้องวง import *; import os
tmp = Path(tempfile.mkdtemp()); os.environ["ANVIL_BLOCKED_SITES"] = str(tmp / "b.json"); import datetime; (tmp / "b.json").write_text(json.dumps({"เว็บ": {"sec.gov": {"เข้าบัญชี": datetime.datetime.now(datetime.timezone.utc).isoformat(), "ล้มรวม": 5}}}), encoding="utf-8"); CAP.update({"form_web_search": True, "form_web_pages": True}); n = 0
for c in CODES[:8]:
    f = start(c); f.pop(f"_ข้อเท็จจริงกิ่ง-{c}.json"); f.pop(f"ผลกิ่ง-{c}.md"); sh = J(f, "_กิ่งที่เลือก-")
    if not any(b.get("ทาง") == "ค้นเอกสาร" and b.get("ใบค้น") for b in sh["กิ่ง"]): continue
    sh["ทางค้นเอกสาร"] = "ค้น"; f[f"_กิ่งที่เลือก-{c}.json"] = dump(sh)
    a, b = job("4.4", c, f, "before", ed=DEV)[0], job("4.4", c, f, "before")[0]; assert b["prompt"].startswith(a["prompt"]) and "sec.gov" in b["prompt"][len(a["prompt"]):] and a["attach"] == b["attach"]; n += 1
print("ผ่าน", n, "ใบ"); shutil.rmtree(tmp)
