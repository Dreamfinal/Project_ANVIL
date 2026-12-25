"""เขียน work/v2/C_ลำต้นและตรวจ/กล่อง.json: กล่องและเกตที่ Claude หลักต้องวางในเฝ้า 3 (กรุ๊ป 3 และ 6 ของสาย v2)
รหัส (id) ในไฟล์เป็นรหัสที่เสนอ ตั้งให้อ่านง่าย ตอนวางจริงจะได้รหัสใหม่ก็ได้ · ⑂ แยกหมวด จับทางด้วย "ชื่อทาง" ไม่ใช่รหัส
ค่าตั้งของกล่องลอกจากกล่องจริงของเฝ้า 3 (1.x นักเจาะ · 2.1 · 2.2 ใน เดิม/) + โมเดลตามสัญญาไฟล์ข้อ 1.4
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SET = HERE.parent.parent
NEW = HERE.parent
ORDER = ["central-bank", "economic-data", "economy", "forex", "commodity", "stock-market", "stocks", "crypto", "investment",
         "geopolitics", "people"]
TH = {"central-bank": "ธนาคารกลางและดอกเบี้ย", "economic-data": "ตัวเลขเศรษฐกิจ", "economy": "เศรษฐกิจรายประเทศ", "forex": "ค่าเงิน",
      "commodity": "สินค้าโภคภัณฑ์และพลังงาน", "stock-market": "ตลาดหุ้นและดัชนี", "stocks": "หุ้นรายตัวและกลุ่ม", "crypto": "คริปโต",
      "investment": "กองทุนและผลิตภัณฑ์ลงทุน", "geopolitics": "การเมืองและภูมิรัฐศาสตร์", "people": "บุคคลในแวดวงการเงิน"}


def files_of(d: Path) -> list:
    out = []
    for f in sorted(d.rglob("*")):
        if f.is_file():
            role = ("คู่มือ (agents_md)" if f.name == "AGENTS.md" else "form.schema" if f.name.endswith(".schema.json") else
                    "form.rules" if f.name.endswith(".rules.py") else "examples")
            out.append({"ไฟล์": f.relative_to(SET).as_posix(), "ใช้เป็น": role, "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
                        "ขนาด": f.stat().st_size})
    return out


def agent(label: str, schema: str, rules: str, internet: bool) -> dict:
    return {"type": "agent", "provider": "codex", "model": "gpt-6-luna", "effort": "high", "internet": internet, "answer": "form",
            "form": {"schema": schema, "rules": rules}}


HOLD = {"type": "store", "color": "#3d3b36"}
nodes, pipes = [], []
groups = [
    {"id": "g_v2_trunk", "kind": "group", "label": "3 · ลำต้น v2 · นักเจาะ 11 หมวด",
     "detail": "ลำต้นของข่าว: นักเจาะของหมวดค้นเอกสารต้นทางตอบคำถามลำต้นในใบงาน (เกิดอะไรขึ้น · ทำไม · ตัวเลขเทียบ · ใครได้ใครเสีย · ต่อไปต้องจับตา) "
               "ทุกข้อเท็จจริงมีรหัส T และคำยกจากเอกสาร ที่โปรแกรมตรวจกับหน้าเว็บที่ดึงมาเก็บแล้ว",
     "inputs": [{"id": "p_v2t_in", "name": "ใบงาน"}], "outputs": [{"id": "p_v2t_out", "name": "ผลเจาะ"}]},
    {"id": "g_v2_check", "kind": "group", "label": "6 · ตรวจตัวเลขและหลักฐาน v2",
     "detail": "ตรวจทุกรหัสข้อเท็จจริง (ลำต้น T · กิ่ง B · ราคา P) กับต้นฉบับ แล้ว บก. จัดทุกรหัสลงกองที่นักเขียนใช้ได้ "
               "พร้อมดึงสิ่งที่ข่าวต้นทางรายงานเป็นรหัส R · ตัดเฉพาะข้อที่ผลตรวจยืนยันว่าผิด",
     "inputs": [{"id": "p_v2c_in", "name": "ผลกิ่ง"}], "outputs": [{"id": "p_v2c_out", "name": "หลักฐาน"}]},
]
nodes.append({"id": "v2_in", "kind": "gate", "parent": None, "label": "รับ · ใบงาน v2", "gate": {"type": "receive", "autostart": False},
              "inputs": [], "outputs": [{"id": "out", "name": "ออก"}],
              "detail": "รับใบงาน v3 จากเฝ้า 2 (ประตู \"ส่งไป เฝ้า 3 · ใบงาน v2\") ข่าวละหนึ่งชิ้น · ไม่เริ่มรอบเอง ชิ้นรอจนกว่าจะกด ▶"})
ways = [{"id": f"w_{c}", "name": c, "when": f"ใบงานหมวด {c} ({TH[c]}) · ไป 3.{k} นักเจาะ · {c}"} for k, c in enumerate(ORDER, 1)]
nodes.append({"id": "v2_switch", "kind": "gate", "parent": "g_v2_trunk", "label": "⑂ แยกหมวด", "gate": {"type": "switch", "field": "หมวดเจาะ"},
              "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [*ways, {"id": "other", "name": "ไม่ตรงทางไหน"}],
              "detail": "อ่านช่อง หมวดเจาะ ในไฟล์ _หมวดเจาะ-<รหัส>.json ของชิ้น (ไฟล์เดียวที่มีช่องนี้) แล้วส่งไปนักเจาะของหมวดนั้น "
                        "· ไม่มีช่องนี้ มีสองค่าที่ไม่ตรงกัน หรือค่าไม่ตรงชื่อทางไหน → 3.12 พักงาน"})
pipes.append({"จาก": ["v2_in", "out"], "ไป": ["g_v2_trunk", "p_v2t_in"]})
pipes.append({"จาก": ["g_v2_trunk", "p_v2t_in"], "ไป": ["v2_switch", "in"], "หมายเหตุ": "ขาเข้ากรุ๊ปต่อเข้า ⑂ ข้างใน"})
for k, c in enumerate(ORDER, 1):
    label = f"3.{k} นักเจาะ · {c}"
    bid = f"v2_dig_{c}"
    nodes.append({"id": bid, "kind": "box", "parent": "g_v2_trunk", "label": label,
                  "detail": f"นักเจาะลำต้นหมวด {c} ({TH[c]}) · ค้นเว็บอิสระ เดินบันได 5 ขั้น · ทุกข้อเท็จจริงมีรหัส T คำยก และแหล่ง S (ไม่เกิน 8 แหล่ง) "
                            "โปรแกรมดึงทุกแหล่งมาเก็บใน ต้นฉบับ/ แล้วตรวจคำยก · ส่ง ผลเจาะ-<id>.md + _ข้อเท็จจริงลำต้น-<id>.json",
                  "inputs": [{"id": "p_in", "name": "ใบงาน", "required": True}],
                  "outputs": [{"id": "p_out", "name": "ผลเจาะ"}, {"id": "p_park", "name": "พักงาน"}],
                  "executor": agent(label, "นักเจาะ.schema.json", "นักเจาะ.rules.py", True), "trigger": "each", "concurrency": None,
                  "requires": ["web-pages"], "on_fail": "p_park", "ไฟล์": files_of(NEW / label)})
    pipes.append({"จาก": ["v2_switch", f"w_{c}"], "ไป": [bid, "p_in"]})
    pipes.append({"จาก": [bid, "p_out"], "ไป": ["g_v2_trunk", "p_v2t_out"]})
    pipes.append({"จาก": [bid, "p_park"], "ไป": ["v2_hold3", "in"]})
nodes.append({"id": "v2_hold3", "kind": "gate", "parent": "g_v2_trunk", "label": "3.12 พักงาน · ลำต้น v2", "gate": HOLD,
              "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
              "detail": "รับชิ้นที่ไม่มีเนื้อข่าวและใบงาน ชิ้นที่ไม่มี _คัดข่าว (ไม่รู้รหัสข่าว) ชิ้นที่หมวดไม่ตรงทางไหน และชิ้นที่ลองครบ 3 ครั้งแล้วยังพัง (⚠ งานพัง พร้อมเหตุผล) "
                        "· กด ↻ ทำใหม่ แล้วงานจะกลับไปที่กล่องเดิม"})
pipes.append({"จาก": ["v2_switch", "other"], "ไป": ["v2_hold3", "in"]})
nodes.append({"id": "v2_bk3", "kind": "gate", "parent": "g_v2_trunk", "label": "🗄 แบ็กอัป · กรุ๊ป 3", "gate": {"type": "backup"},
              "inputs": [], "outputs": [], "detail": "เก็บสำเนาของที่กรุ๊ปนี้ทำเสร็จ · ↩ คืนที่เดิม แล้วรันต่อจากกรุ๊ปถัดไปได้เลย ไม่ต้องเริ่มจากกรุ๊ปแรก · ไม่ต้องต่อท่อ"})
pipes.append({"จาก": ["g_v2_trunk", "p_v2t_out"], "ไป": ["<กรุ๊ป 4 · แก่นข่าว v2 ของชุด D>", "<ขาเข้า>"], "หมายเหตุ": "ชุด D วาง"})
pipes.append({"จาก": ["<กรุ๊ป 5 · กิ่ง v2 ของชุด D>", "<ขาออก>"], "ไป": ["g_v2_check", "p_v2c_in"], "หมายเหตุ": "ชุด D วาง"})
for label, bid, stem, internet, req, inn, out, detail in [
        ("6.1 นักตรวจตัวเลข", "v2_numcheck", "นักตรวจตัวเลข", True, ["web-pages"], "ผลกิ่ง", "ตรวจแล้ว",
         "ตรวจทุกรหัส T B P กับไฟล์ ต้นฉบับ/ ก่อน แล้วค่อยเปิดเว็บ · ข้อที่บอกว่าไม่ตรงต้องคัดคำยกต้นทาง โปรแกรมตรวจคำยกนั้นเอง "
         "ยืนยันไม่ได้ = ตรวจไม่ได้ · ส่ง ผลตรวจตัวเลข-<id>.md + _ผลตรวจตัวเลข-<id>.json · ไม่มีไฟล์กิ่งหรือราคาก็ทำงานได้"),
        ("6.2 บก.คัดหลักฐาน", "v2_evidence", "บก.คัดหลักฐาน", False, [], "ตรวจแล้ว", "หลักฐาน",
         "ไม่เปิดเว็บ · จัดทุกรหัสลงกอง ผ่าน · ข่าวต้นทางรายงาน (R) · ใช้โดยมีเงื่อนไข · จากกิ่ง · ตัดเพราะผิด (เฉพาะที่ผลตรวจยืนยันว่าผิด) "
         "พร้อมถ้อยคำที่นักเขียนใช้ได้ · ส่ง ผลคัดหลักฐาน-<id>.md + _หลักฐาน-<id>.json + _ข้อเท็จจริงข่าวต้นทาง-<id>.json")]:
    nodes.append({"id": bid, "kind": "box", "parent": "g_v2_check", "label": label, "detail": detail,
                  "inputs": [{"id": "p_in", "name": inn, "required": True}],
                  "outputs": [{"id": "p_out", "name": out}, {"id": "p_park", "name": "พักงาน"}],
                  "executor": agent(label, f"{stem}.schema.json", f"{stem}.rules.py", internet), "trigger": "each", "concurrency": None,
                  "requires": req, "on_fail": "p_park", "ไฟล์": files_of(NEW / label)})
    pipes.append({"จาก": [bid, "p_park"], "ไป": ["v2_hold6", "in"]})
pipes.append({"จาก": ["g_v2_check", "p_v2c_in"], "ไป": ["v2_numcheck", "p_in"]})
pipes.append({"จาก": ["v2_numcheck", "p_out"], "ไป": ["v2_evidence", "p_in"]})
pipes.append({"จาก": ["v2_evidence", "p_out"], "ไป": ["g_v2_check", "p_v2c_out"]})
pipes.append({"จาก": ["g_v2_check", "p_v2c_out"], "ไป": ["v2_send4", "in"]})
nodes.append({"id": "v2_hold6", "kind": "gate", "parent": "g_v2_check", "label": "6.3 พักงาน · ตรวจ v2", "gate": HOLD,
              "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
              "detail": "รับชิ้นที่ขาดไฟล์ (ผลเจาะ ข้อเท็จจริงลำต้น ผลตรวจตัวเลข ข่าวต้นทาง _คัดข่าว) ชิ้นที่ไฟล์ข้อเท็จจริงผิดรูป และชิ้นที่ลองครบ 3 ครั้งแล้วยังพัง "
                        "(⚠ งานพัง พร้อมเหตุผล) · กด ↻ ทำใหม่ แล้วงานจะกลับไปที่กล่องเดิม"})
nodes.append({"id": "v2_bk6", "kind": "gate", "parent": "g_v2_check", "label": "🗄 แบ็กอัป · กรุ๊ป 6", "gate": {"type": "backup"},
              "inputs": [], "outputs": [], "detail": "เก็บสำเนาของที่กรุ๊ปนี้ทำเสร็จ · ↩ คืนที่เดิม แล้วรันต่อจากกรุ๊ปถัดไปได้เลย · ไม่ต้องต่อท่อ"})
nodes.append({"id": "v2_send4", "kind": "gate", "parent": None, "label": "ส่งไป เฝ้า 4 · ผลเจาะ v2",
              "gate": {"type": "send", "factory": "เฝ้า 4 เขียน", "inbox": "<รหัสของ \"รับ · ผลเจาะ v2\" ในเฝ้า 4 หลังวาง>"},
              "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [],
              "detail": "ส่งชิ้นที่คัดหลักฐานแล้วไปเฝ้า 4 เขียน ช่อง \"รับ · ผลเจาะ v2\" (นักเขียนสาย v2 ของชุด E)"})
doc = {
    "ชุด": "C · ลำต้นและตรวจ", "โรงงาน": "เฝ้า 3 เจาะข้อมูล", "วันที่": "2026-12-04",
    "อ่านก่อน": ["รหัส (id) ทุกตัวเป็นรหัสที่เสนอ ตอนวางจริงได้รหัสใหม่ก็ได้ แต่ต้องแก้ท่อและ on_fail ให้ตรง",
                "⑂ แยกหมวด จับทางด้วยชื่อทาง (ต้องสะกดตรงกับหมวดทุกตัวอักษร) ทาง other → 3.12",
                "ประตูส่งไป เฝ้า 4 ต้องใส่รหัสของ \"รับ · ผลเจาะ v2\" หลังวางช่องนั้นในเฝ้า 4 (ชุด E)",
                "ท่อระหว่างกรุ๊ป 3 → 4 และ 5 → 6 ชุด D เป็นคนบอกชื่อขาเข้าขาออกของกรุ๊ป 4 และ 5",
                "executor.model/effort: กล่องจริงของเฝ้า 3 ไม่ได้ตั้ง (ใช้ค่าเริ่มต้นของเครื่อง) ชุด C ตั้ง gpt-6-luna high ตามสัญญาไฟล์ข้อ 1.4 ให้ Claude หลักยืนยัน",
                "ไฟล์ในช่อง ไฟล์ = ที่อยู่ในชุด C พร้อม sha256 · ตัวอย่าง (examples) ของนักเจาะใช้สองไฟล์เดียวกันทั้ง 11 กล่อง"],
    "กรุ๊ป": groups, "ชิ้น": nodes, "ท่อ": pipes,
    "เฝ้า 4 เขียน (ชุด E วาง)": [{"label": "รับ · ผลเจาะ v2", "gate": {"type": "receive", "autostart": False},
                                 "detail": "รับชิ้นที่คัดหลักฐานแล้วจากเฝ้า 3 สาย v2 · ไม่เริ่มรอบเอง"}],
}
(SET / "กล่อง.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("เขียน", SET / "กล่อง.json", "·", len(nodes), "ชิ้น", len(pipes), "ท่อ")
