"""5.5 ดึงราคาจริง (โปรแกรม ไม่ใช้ AI · กรุ๊ป 5 กิ่ง v2 · ชุด D · 4 ธ.ค. 2569)
ดึงราคาตามที่ 5.4 ล็อกไว้ (_ล็อกราคา-<id>.json) จาก Yahoo Finance / FRED ด้วยตัวดึงของโต๊ะตลาดต้นไม้ 4.2 ที่ลอกมาตรงตัว
(exact_prices.py · verify_prices.py · angle_common.py: ใช้แค่ฟังก์ชัน measure / verify / compatible / normal)
→ ราคา-<id>.md + _ราคา-<id>.json (รหัส P) + ต้นฉบับ/ราคา-<n>-<รหัสตราสาร>.md (คำตอบดิบของผู้ให้ข้อมูลตรงตัว)
ไม่มีกิ่งราคา (ไม่มี _ล็อกราคา หรือ 5.4 ตอบ measure false) = ส่งผ่านทางหลักโดยไม่เพิ่มไฟล์
ราคาที่ยังไม่ถึงเวลา ดึงไม่ได้ หรือเน็ตล่ม = จดไว้ในไฟล์ แล้วส่งต่อทางหลัก (กิ่งที่ไม่ได้ผลถูกตัด ข่าวเดินต่อ)
งานพังจริง (ไฟล์ผิดรูป) = จบด้วยข้อความ ANVIL ส่งไปทางงานพัง"""
import datetime
import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import exact_prices
from verify_prices import compatible, normal, verify
from quote_check import quote_gap  # ชื่อโมดูลเป็นอังกฤษ: Python แปลงชื่อ import ภาษาไทยที่มีสระอำ (NFKC) แล้วหาไฟล์ไม่เจอ
from ชิ้นงาน_โปรแกรม import Broken, Piece, cell

PORT = "ราคา"
RAW = {}  # ที่อยู่ → คำตอบดิบ (bytes) ที่ผู้ให้ข้อมูลส่งมา: เก็บเป็นต้นฉบับ ให้นักตรวจตัวเลขเทียบได้
_download = exact_prices.download


def keep_raw(url):
    raw = _download(url)
    RAW[url] = raw
    return raw


exact_prices.download = keep_raw  # chart_pair / yield_pair เรียกผ่านชื่อนี้ในโมดูล: ได้คำตอบดิบโดยไม่แก้ exact_prices.py


def found(raw: bytes, v) -> str:
    """ค่าตัวเลขนี้อยู่ในคำตอบดิบตรงตัวไหม: คืนข้อความของค่าตามที่ผู้ให้ข้อมูลเขียน หรือ "" """
    text = raw.decode("utf-8", "replace")
    for s in dict.fromkeys([repr(v), str(v), f"{v:.2f}", f"{v:g}"]):
        if re.search(rf"(?<![\d.]){re.escape(s)}(?![\d])", text):
            return s
    return ""


def main() -> None:
    piece = Piece()
    code = piece.code
    lock = piece.json_of(f"_ล็อกราคา-{code}.json")
    if lock is None:
        print(f"ข่าว {code}: ไม่มีกิ่งราคา ส่งผ่าน")
        piece.send(PORT, {})
        return
    plan = lock.get("แผน")
    if not isinstance(plan, dict) or not isinstance(plan.get("universe"), list) or "measure" not in plan:
        raise Broken(f"_ล็อกราคา-{code}.json ผิดรูป (ต้องมี แผน.measure และ แผน.universe)")
    signed = {k: v for k, v in plan.items() if k not in ("lock_sha256", "locked_at")}
    errors = list(lock.get("ปัญหาทั้งใบ") or [])
    if plan.get("window_rule") != "exact-window/1" or plan.get("lock_sha256") != hashlib.sha256(
            json.dumps(signed, ensure_ascii=False, sort_keys=True).encode()).hexdigest():
        errors.append("ใบล็อกถูกแก้หลังล็อก (sha ไม่ตรง) จึงไม่วัด")
    if not plan["measure"]:
        print(f"ข่าว {code}: 5.4 ไม่วัดราคา ({plan.get('reason')}) ส่งผ่าน")
    cutoff = datetime.datetime.now(datetime.timezone.utc)
    rows = []
    if plan["measure"] and not errors:
        def one(u):
            return dict(u, state="not_locked", gap=" · ".join(u["lock_gaps"])) if u.get("lock_gaps") else verify(u, cutoff)
        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(one, plan["universe"]))
    valid = [r for r in rows if r["state"] == "matched"]
    matches = [dict(target=r["symbol"], control=c["symbol"], difference=round(r["delta"] - c["delta"], 4),
                    unit="bp" if r["delta_unit"] == "bp" else "percentage points")
               for r in valid if r["role"] == "target" for c in valid if c["role"] == "control" and compatible(r, c)]
    evidence = {}
    for m in matches:
        got = normal(m, {r["symbol"]: r for r in valid})
        if got:
            evidence[got[0]] = got[1]
    targets = [r for r in rows if r["role"] == "target"]
    paired = {m["target"] for m in matches}
    queue = {}
    for r in rows:
        queue.setdefault(r["state"], []).append(r["symbol"])
    if errors:
        status = "relock"
    elif not plan["measure"]:
        status = "pass"
    elif len(valid) == len(rows) and targets and all(r["symbol"] in paired for r in targets):
        status = "compared"
    elif valid:
        status = "partial"
    elif len(queue) == 1:
        status = next(iter(queue))
    else:
        status = "mixed"

    # ---- ต้นฉบับ แหล่ง และข้อเท็จจริง P (รูปเดียวกับไฟล์ข้อเท็จจริงของชุด C)
    # ต้นฉบับ/ราคา-<n>-<ตราสาร>.md = คำตอบดิบของผู้ให้ข้อมูลตรงตัว · ต้นฉบับ/ราคา-ตาราง.md = ตารางที่โปรแกรมอ่านออกจากคำตอบดิบ
    # (ราคาก่อน/หลังต่อตราสาร และส่วนต่างที่คำนวณ) · คำยกของ P คัดแถวจากตาราง แล้วตรวจด้วยตัวตรวจคำยกของชุด C เหมือน T และ B
    mine, registry, facts, p_of, rows_md = {}, {}, [], {}, []
    TABLE = "ต้นฉบับ/ราคา-ตาราง.md"
    for r in valid:
        url, raw = r["url"], RAW.get(r["url"], b"")
        safe = re.sub(r"[^A-Za-z0-9.-]+", "-", r["symbol"]).strip("-.") or "x"
        name = f"ต้นฉบับ/ราคา-{len(registry) + 1}-{safe}.md"
        issuer = "FRED" if r["feed"] == "fred_yield" else "Yahoo Finance"
        head = [f"Source: {issuer}", f"Document: {r['name']} ({r['symbol']}) · {r['window']['kind']}", "Published: ไม่ระบุ",
                f"URL: {url}", f"Retrieved: {r['observed_at']}",
                f"Note: ดึงโดยโปรแกรม 5.5 ไม่ผ่าน AI · คำตอบดิบของผู้ให้ข้อมูลตรงตัว · sha256 {r['sha256']}"]
        mine[name] = "\n".join(head) + "\n\n" + raw.decode("utf-8", "replace") + "\n"
        sid = f"S{len(registry) + 1}"
        # ชื่อที่ไปถึงนักเขียน (รวมผลกิ่ง · ผลคัดหลักฐาน) ไม่เอ่ยชื่อเว็บผู้ให้ราคา: Yahoo Finance อยู่ในรายชื่อสำนักข่าวของชุด C และ QC
        # (สัญญาไฟล์ข้อ 6) · ชื่อจริงอยู่ในหัวไฟล์ต้นฉบับดิบและ url ของทะเบียนแหล่ง (เทสต์ทั้งสาย ชุด G 4 ธ.ค. 2569)
        shown = issuer if issuer == "FRED" else "ราคาตลาดที่โปรแกรม 5.5 ดึงมา (ไม่เอ่ยชื่อเว็บผู้ให้ราคา)"
        registry[sid] = {"url": url, "ผู้ออกเอกสาร": shown, "ชื่อเอกสาร": f"{r['name']} ({r['symbol']})", "วันที่เผยแพร่": "",
                         "ชนิดแหล่ง": "ปฐมภูมิ", "ไฟล์ต้นฉบับ": [TABLE, name], "ดึง": "ได้", "sha256": r["sha256"]}
        b, c = r["before"], r["after"]
        day = r["window"]["kind"] in ("daily_close", "daily_yield")
        when = (lambda x: "ปิด " + x["day"]) if day else (lambda x: x["at"])
        raw_ok = all(found(raw, x["close"]) for x in (b, c))  # ค่าในตารางต้องอยู่ในคำตอบดิบจริง (ราคาปรับก็อยู่ในช่อง adjclose)
        row = (f"| {r['symbol']} | {r['name']} | {r['window']['kind']} | {when(b)} | {b['close']} | {when(c)} | {c['close']} | "
               f"{r['unit']} | {r['delta']:+} {r['delta_unit']} |")
        rows_md.append(row)
        pid = f"P{len(facts) + 1}"
        p_of[r["symbol"]] = pid
        facts.append({"รหัส": pid, "หัวข้อ": "ตัวเลขเทียบ", "แหล่ง": sid, "ชนิด": "ข้อเท็จจริง",
                      "ข้อความ": f"{r['name']} ({r['symbol']}) {r['window']['kind']}: {when(b)} = {b['close']} → {when(c)} = {c['close']} "
                                 f"{r['unit']} ({r['delta']:+} {r['delta_unit']})" + (" · ราคาปรับปันผลหรือแตกหุ้นแล้ว" if c.get("adjusted") else ""),
                      "คำยก": row, "_ดิบตรง": raw_ok, "บทบาท": "ตัวศึกษา" if r["role"] == "target" else "ตัวเทียบ"})
    comp_rows = []
    if matches:
        sid = f"S{len(registry) + 1}"
        registry[sid] = {"url": "", "ผู้ออกเอกสาร": "โปรแกรม 5.5 (คำนวณจากราคาที่ดึงมา)", "ชื่อเอกสาร": "ส่วนต่างเทียบตัวเทียบ",
                         "วันที่เผยแพร่": "", "ชนิดแหล่ง": "ทุติยภูมิ", "ไฟล์ต้นฉบับ": [TABLE], "ดึง": "ได้"}
        for m in matches:
            z = f"{m['typical']} | {m['z']} | {'ผิดปกติ' if m.get('unusual') else 'ไม่ผิดปกติ'}" if "z" in m else "- | - | คำนวณไม่ได้ (ประวัติราคาไม่พอ)"
            row = f"| {m['target']} เทียบ {m['control']} | {m['difference']:+} {m['unit']} | {z} |"
            comp_rows.append(row)
            facts.append({"รหัส": f"P{len(facts) + 1}", "หัวข้อ": "ตัวเลขเทียบ", "แหล่ง": sid, "ชนิด": "ข้อเท็จจริง",
                          "ข้อความ": f"{m['target']} ขยับต่างจาก {m['control']} {m['difference']:+} {m['unit']}"
                                     + (f" · ปกติต่างกันราว {m['typical']} · z {m['z']} · " + ("ผิดปกติ" if m.get("unusual") else "ไม่ผิดปกติ") if "z" in m else ""),
                          "คำยก": row, "_ดิบตรง": True, "คำนวณจาก": [p_of[m["target"]], p_of[m["control"]]],
                          **({"ผิดปกติ": m["unusual"], "z": m["z"]} if "z" in m else {})})
    if facts:
        mine[TABLE] = "\n".join([
            "Source: โปรแกรม 5.5 ดึงราคาจริง", f"Document: ตารางราคาตามใบล็อก ({lock.get('กิ่ง')})", "Published: ไม่ระบุ", "URL: ",
            f"Retrieved: {cutoff.isoformat()}", "Note: ค่าที่โปรแกรมอ่านออกจากคำตอบดิบในไฟล์ ต้นฉบับ/ราคา-<n>-… (ไม่ผ่าน AI) · ส่วนต่าง = ร้อยละที่ขยับของตัวศึกษา ลบ ของตัวเทียบ",
            "", "| ตราสาร | ชื่อ | ชนิดราคา | ก่อน | ราคาก่อน | หลัง | ราคาหลัง | หน่วย | เปลี่ยน |", "|---|---|---|---|---|---|---|---|---|",
            *rows_md, "", "| คู่เทียบ | ส่วนต่าง | ปกติต่างกันราว | z | อ่านว่า |", "|---|---|---|---|---|", *comp_rows, ""])
        p_ok = set()
        for f in facts:  # ตรวจคำยกแบบเดียวกับ T/B: แถวต้องอยู่ในตาราง · และค่าในตารางต้องอยู่ในคำตอบดิบ · ส่วนต่างต้องมาจาก P ที่ตรง
            raw_ok = f.pop("_ดิบตรง")
            ok = raw_ok and not quote_gap(f["คำยก"], [mine[TABLE]]) and set(f.get("คำนวณจาก") or []) <= p_ok
            f["ตรวจคำยก"] = "ตรง" if ok else "ไม่พบในต้นฉบับ"
            if ok:
                p_ok.add(f["รหัส"])
    waiting = [{"ตราสาร": r["symbol"], "ชื่อ": r.get("name"), "รอถึง": r.get("due_at"), "เหตุ": r.get("gap")}
               for r in rows if r["state"] == "waiting"]
    failed = [{"ตราสาร": r["symbol"], "สถานะ": r["state"], "เหตุ": r.get("gap")}
              for r in rows if r["state"] not in ("matched", "waiting")]
    doc = {"ข่าว": code, "กิ่ง": lock.get("กิ่ง"), "คำถามราคา": (lock.get("ใบราคา") or {}).get("คำถามราคา"),
           "สถานะ": status, "ตัดข้อมูล": cutoff.isoformat(), "วัด": plan["measure"], "เหตุผลของรายชื่อ": plan.get("reason"),
           "คาดว่าจะเห็น": plan.get("expected"), "ผลที่ทำให้ต้องทบทวน": plan.get("falsifier"), "เหตุอื่นที่ต้องตรวจ": plan.get("alternative"),
           "หมวด": (piece.json_of(f"_ข้อเท็จจริงลำต้น-{code}.json") or {}).get("หมวด", ""), "แหล่ง": registry, "ข้อเท็จจริง": facts, "รอเวลา": waiting, "ดึงไม่ได้": failed, "ปัญหาใบล็อก": errors,
           "ขอบเขต": "เทียบเฉพาะค่าตามวัน เวลา ชนิดข้อมูลและหน่วยในใบล็อก · การเคลื่อนไหวของราคาไม่ได้ยืนยันสาเหตุ · "
                     "z = ส่วนต่างครั้งนี้หารด้วยส่วนต่างที่ปกติเกิดในช่วงยาวเท่ากัน (60 ช่วงก่อนหน้า) · |z| ตั้งแต่ 2 = ผิดปกติ"}
    if evidence:
        ev = json.dumps(evidence, ensure_ascii=False)
        if len(ev.encode("utf-8")) < 40_000:
            doc["หลักฐาน_z"] = evidence
        else:
            mine["ต้นฉบับ/ราคา-หลักฐานz.json.md"] = "Source: โปรแกรม 5.5\nNote: ราคาปิดที่ใช้คำนวณ z\n\n" + ev + "\n"
    md = [f"# ราคา — {code}", "", f"- คำถามราคา: {cell(doc['คำถามราคา'])}", f"- สถานะ: {status} · ตัดข้อมูล {doc['ตัดข้อมูล']}",
          f"- เหตุผลของรายชื่อ (ล็อกก่อนเห็นราคา): {cell(plan.get('reason')) or '-'}", ""]
    if facts:
        md += ["| รหัส | ข้อความ | ตรวจคำยก |", "|---|---|---|", *[f"| {f['รหัส']} | {cell(f['ข้อความ'])} | {f['ตรวจคำยก']} |" for f in facts], "",
               f"ตารางที่ใช้ยก: [{TABLE}]({TABLE}) · คำตอบดิบ: " + " · ".join(f"[{n}]({n})" for n in mine if n != TABLE), ""]
    if waiting:
        md += ["## รอเวลา", "", *[f"- {w['ตราสาร']}: รอถึง {w['รอถึง']}" for w in waiting], ""]
    if failed or errors:
        md += ["## ดึงไม่ได้หรือไม่ได้วัด (ห้ามเขียนเหมือนรู้ราคา)", "", *[f"- {x['ตราสาร']}: {x['สถานะ']} · {cell(x['เหตุ'])}" for x in failed],
               *[f"- ใบล็อก: {cell(e)}" for e in errors], ""]
    md += ["## ขอบเขต", "", doc["ขอบเขต"], ""]
    mine[f"_ราคา-{code}.json"] = doc
    mine[f"ราคา-{code}.md"] = "\n".join(md)
    print(f"ข่าว {code} → ราคา {status} · วัดได้ {len(valid)} จาก {len(rows)} · รอ {len(waiting)} · ดึงไม่ได้ {len(failed)}")
    piece.send(PORT, mine)


if __name__ == "__main__":
    try:
        main()
    except Broken as e:
        sys.exit(f"งานพัง: {e}")
