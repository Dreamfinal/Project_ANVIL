"""0 token: (1) ตัวเปิด PDF จริงกับหน้าโซลาร์ที่หลุดในแล็บ (2) ใบรอบสองของกิ่งสำรอง SET · OpenAI · ไข่ไก่"""
import json
import เดินปลอม as W
L = W.H.parent / "แล็บเจาะ/ผล/โซลาร์ รอบสอง-53k"
C = "7596b36dd5"
d = json.loads((L / f"_ข้อเท็จจริงกิ่ง-{C}.json").read_text(encoding="utf-8"))
src = W.H / "งานปลอม/ลองแตก-โซลาร์"
files = {}
for x in json.loads((src / "_form_result.json").read_text(encoding="utf-8"))["files"]:
    files[x["name"].split("/", 1)[1]] = x["text"].encode() if "text" in x else json.dumps(x["json"], ensure_ascii=False).encode() if "json" in x else (src / x["from"]).read_bytes()
ans = {"port": "ผลกิ่ง", "record": {"กิ่ง": [{"รหัส": r["รหัส"], "ผล": r["ผล"], "คำตอบสั้น": r["คำตอบสั้น"] or "-", "คำค้นที่ใช้": r["คำค้นที่ใช้"], "ช่องว่าง": "ยังขาดรายละเอียดบางส่วนตามที่ค้น",
        "ข้อเท็จจริง": [{"หัวข้อ": f["หัวข้อ"], "ข้อความ": f["ข้อความ"], "url": d["แหล่ง"][f["แหล่ง"]]["url"], "คำยก": f["คำยก"], "ชนิด": f["ชนิด"]} for f in d["ข้อเท็จจริง"] if f["กิ่ง"] == r["รหัส"]]} for r in d["กิ่ง"]],
       "ต้นฉบับ": [{"กิ่ง": s["กิ่ง"], "url": s["url"], "แหล่ง": s["ผู้ออกเอกสาร"], "ชื่อเอกสาร": s["ชื่อเอกสาร"], "วันที่เผยแพร่": s["วันที่เผยแพร่"], "ชนิดแหล่ง": s["ชนิดแหล่ง"], "คำขึ้นต้น": "", "คำปิดท้าย": ""} for s in d["แหล่ง"].values()]}}
web = json.dumps({"pages": [{"url": s["url"]} for s in d["แหล่ง"].values()]}).encode()
port, out, _, err = W.box("53", files, "โซลาร์-เปิดPDF", lambda p, f: ans, web)
print("โซลาร์", port, err, [(f["รหัส"], f["ตรวจคำยก"]) for f in W.J(out, "_ข้อเท็จจริงกิ่ง-")["ข้อเท็จจริง"]] if not err else "")
for name, nid in (("สำรองSET", "471a880b57"), ("สำรองOpenAI", "7b46369d8f"), ("สำรองไข่ไก่", "fd3bc9c100")):
    W.walk(nid, name, {}, {})
    job = W.W / f"{name}-1-แตก"
    r = json.loads((job / "_form_result.json").read_text(encoding="utf-8")) if (job / "_form_result.json").exists() else json.loads((job / "_form_before.json").read_text(encoding="utf-8"))["result"]
    (job / "_form_result.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    s = next(x["json"] for x in r["files"] if "_กิ่งที่เลือก" in x["name"])
    print("@@", name, r["port"], *[f"\n   {b['รหัส']} {b['คำถาม']} | {b['ใบค้น']['ต้นทางแบบไหน']}" for b in s["กิ่ง"]])
