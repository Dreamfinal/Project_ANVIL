"""สร้าง กล่อง.json ของชุด E (ไม่แตะ Server ไม่เรียก AI) · รันใหม่ทุกครั้งที่แก้โจทย์หรือไฟล์ตัวอย่าง
เพื่อให้ sha และขนาดในรายการตรงกับไฟล์จริงเสมอ

รัน: PYTHONIOENCODING=utf-8 python สร้างกล่อง.py
"""
import hashlib
import json
from pathlib import Path

E = Path(__file__).resolve().parent.parent
NEW = E / "ใหม่"
EX = NEW / "ตัวอย่าง"

WRITER_PROMPT = NEW / "โจทย์นักเขียน v2.md"
POLISH_PROMPT = NEW / "โจทย์นักเกลา v2.md"
WRITER_EXAMPLES = ["ตัวอย่างร่าง-หุ้นอินเดีย-12860189.md", "ตัวอย่างร่าง-FORTH-12860144.md"]
POLISH_EXAMPLES = ["ตัวอย่างร่าง-FORTH-12860144.md", "ตัวอย่างเกลา-FORTH-12860144-ฉบับเกลา.md"]

TEAM_RECEIVE = "t_819hwg0e4"   # รับ · ผลเจาะ · เฝ้า 3 (ของทีม มีอยู่แล้ว)
SEND_TO_5 = "t_nreud6561"      # ส่งไป เฝ้า 5 · บทความผ่านตรวจ (มีอยู่แล้ว)
QC_IN = {"node": "<ชุด F: กรุ๊ป 8 · QC>", "port": "<ช่องรับของกรุ๊ป 8 · QC>"}  # ชุด F เป็นคนสร้าง


def ref(name: str) -> dict:
    b = (EX / name).read_bytes()
    return {"name": name, "sha256": hashlib.sha256(b).hexdigest(), "size": len(b), "_ไฟล์": f"ใหม่/ตัวอย่าง/{name}"}


def valve(i, parent, label, x, y, open_, detail):
    return {"id": i, "kind": "gate", "parent": parent, "label": label, "x": x, "y": y,
            "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
            "gate": {"type": "valve", "open": open_}, "detail": detail}


def store(i, parent, label, x, y, color, detail):
    return {"id": i, "kind": "gate", "parent": parent, "label": label, "x": x, "y": y,
            "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
            "gate": {"type": "store", "open": False, "color": color}, "detail": detail}


def lane(g, p, word, in_name, prompt_file, examples, who):
    """กรุ๊ปหนึ่งแบบเดียวกับกรุ๊ป ChatGPT ของทีม (ตำแหน่งในกรุ๊ปเท่าของทีม)"""
    nodes = [
        valve(f"{p}_open_api", g, f"{word}.1 ⊘ เปิดทาง · API", 144, 68, False,
              "เปิดเมื่อจะให้ข่าวเข้าทาง API (ใช้เงินจริงทุกข่าว · เจ้าของต้องกด 💰 อนุญาตที่กล่อง API ก่อน)"),
        valve(f"{p}_open_hand", g, f"{word}.2 ⊘ เปิดทาง · ก๊อปวาง", 144, 622, True,
              "ทางทดสอบ: ข่าวไปรวมเป็น zip แล้วรอคนวางคำตอบ · เปิดแล้วรอบรันจะรอจนคนวางคำตอบครบทุกข่าว"),
        {"id": f"{p}_api", "kind": "box", "parent": g, "label": f"{word}.3 🔌 ChatGPT API · {who} v2", "x": 399, "y": 80,
         "inputs": [{"id": "in", "name": in_name}, {"id": "brief", "name": "โจทย์"}],
         "outputs": [{"id": "out", "name": "ผลงาน"}, {"id": "rest", "name": "พักงาน"}],
         "executor": {"type": "api", "provider": "openai", "model": "chat-latest"}, "on_fail": "rest",
         "detail": f"Server ยิง OpenAI เอง (โจทย์จาก 📝 โจทย์{who} v2 + ไฟล์ของข่าว) · รันได้เฉพาะหัวหน้าและแอดมิน · เจ้าของกด 💰 อนุญาต ก่อนใช้"},
        {"id": f"{p}_brief", "kind": "gate", "parent": g, "label": f"{word}.4 📝 โจทย์{who} v2", "x": 144, "y": 355,
         "inputs": [], "outputs": [{"id": "out", "name": "โจทย์"}],
         "gate": {"type": "paste", "mode": "prompt", "text": prompt_file.read_text(encoding="utf-8"),
                  "examples": [ref(n) for n in examples]},
         "detail": f"โจทย์{who}ของเราเอง (ทีม Claude จูน) + ไฟล์ตัวอย่าง · ป้อนทั้งกล่อง API และกล่องรวมโจทย์ · ต้นฉบับอยู่ที่ work/v2/E_นักเขียนGPT/ใหม่/"},
        {"id": f"{p}_hand", "kind": "box", "parent": g, "label": f"{word}.5 📋 รวมโจทย์ · {who} v2", "x": 399, "y": 634,
         "inputs": [{"id": "in", "name": in_name}, {"id": "brief", "name": "โจทย์"}],
         "outputs": [{"id": "out", "name": "โจทย์"}], "executor": {"type": "combine"},
         "detail": f"สคริปต์ของ Server ใส่ โจทย์.md (จาก 📝 โจทย์{who} v2) + ตัวอย่าง + ทุกไฟล์ของข่าว ลง zip เดียว ครบทุกคำ (ไม่ใช้ AI ไม่เสียเงิน) แล้วส่งไปรอที่ 📝 วางคำตอบ"},
        {"id": f"{p}_paste", "kind": "gate", "parent": g, "label": f"{word}.6 📝 วางคำตอบ · {who} v2", "x": 720, "y": 652,
         "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "คำตอบ"}],
         "gate": {"type": "paste", "mode": "answer"},
         "detail": "กดเกต → 📝 เปิดข่าวที่รอ → ⬇ ดาวน์โหลด zip → ลาก zip ใส่ ChatGPT → วางคำตอบกลับ → ส่งคำตอบ"},
    ]
    return nodes


def build() -> dict:
    gw, gp = "g_v2w", "g_v2p"
    groups = [
        {"id": gw, "kind": "group", "parent": None, "label": "6 · นักเขียน GPT v2", "x": -2350, "y": -2400, "w": 1368, "h": 938,
         "collapsed": False, "inputs": [{"id": "p_v2w_in", "name": "ผลเจาะ"}], "outputs": [{"id": "p_v2w_out", "name": "ส่งไป นักเกลา v2"}],
         "detail": "สำเนากรุ๊ป นักเขียน ChatGPT ของทีม แต่ใช้โจทย์ของเราเอง · รับผลเจาะ v2 (และผลเจาะแบบทีมเมื่อเปิดวาล์ว) · "
                   "🔌 ทาง API ปิดไว้ (ใช้เงินจริง) · 📋 ทางก๊อปวางคือทางทดสอบ · คำตอบออกเป็น บทความ/<รหัส>.md"},
        {"id": gp, "kind": "group", "parent": None, "label": "7 · นักเกลา GPT v2", "x": -741, "y": -2400, "w": 1296, "h": 942,
         "collapsed": False, "inputs": [{"id": "p_v2p_in", "name": "ร่าง"}],
         "outputs": [{"id": "p_v2p_out5", "name": "ส่งไป เฝ้า 5"}, {"id": "p_v2p_outqc", "name": "ส่งไป QC"}],
         "detail": "สำเนากรุ๊ป นักเกลา ChatGPT ของทีม แต่ใช้โจทย์ของเราเอง · เกลาภาษาอย่างเดียว ไม่เพิ่มข้อเท็จจริง ไม่ตัดแกนข่าว · "
                   "ตัดส่วน 'ข้อที่ไม่ได้ใช้' ท้ายร่างออก · ขาออก: ⊘ v2 → เฝ้า 5 (ปิด) และ ⊘ ส่ง QC (เปิด)"},
    ]
    top = [
        {"id": "t_v2_recv", "kind": "gate", "parent": None, "label": "รับ · ผลเจาะ v2", "x": -2716, "y": -2200,
         "inputs": [], "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "receive", "autostart": False},
         "detail": "รับแพ็กผลเจาะ v2 จากเฝ้า 3 (เกต 'ส่งไป เฝ้า 4 · ผลเจาะ v2' ของชุด C) · ไม่เริ่มเอง รอคนกด ▶"},
        valve("t_v2_team_in", None, "⊘ ผลเจาะทีม → นักเขียน v2", -2716, -400, False,
              "เปิดเมื่อจะให้ผลเจาะแบบทีม (จาก 'รับ · ผลเจาะ · เฝ้า 3') เข้านักเขียน GPT v2 ด้วย · โจทย์ v2 อ่านแพ็กแบบทีมได้"),
    ]
    w = lane(gw, "v2w", "6", "หลักฐาน", WRITER_PROMPT, WRITER_EXAMPLES, "นักเขียน")
    w += [
        store("v2w_done_api", gw, "6.7 📥 ร่าง · API v2", 731, 233, "#2f6fdb", "สำเนาร่างทาง API (ไม่ส่งต่อ)"),
        store("v2w_rest", gw, "6.8 📥 พักงาน · นักเขียน v2", 720, 421, "#3d3b36", "งานที่ทาง API พัง (OpenAI ตอบไม่ได้ / ตอบไม่ครบ)"),
        store("v2w_done_hand", gw, "6.9 📥 ร่าง · ก๊อปวาง v2", 974, 621, "#2f6fdb", "สำเนาร่างทางก๊อปวาง (ไม่ส่งต่อ)"),
        valve("v2w_to_p_api", gw, "6.10 ⊘ ร่าง API → นักเกลา v2", 731, 68, False, "เปิดเมื่อจะให้ร่างทาง API ไปนักเกลา v2"),
        valve("v2w_to_p_hand", gw, "6.11 ⊘ ร่าง ก๊อปวาง → นักเกลา v2", 974, 144, True, "ร่างทางก๊อปวางไปนักเกลา v2 (ทางทดสอบ)"),
    ]
    p = lane(gp, "v2p", "7", "ร่าง", POLISH_PROMPT, POLISH_EXAMPLES, "นักเกลา")
    p += [
        store("v2p_done", gp, "7.7 📥 v2 · เกลาแล้ว", 974, 578, "#2f6fdb", "บทความเกลาแล้วของสาย v2 ทุกข่าว (ทั้งสองทาง)"),
        store("v2p_rest", gp, "7.8 📥 พักงาน · นักเกลา v2", 720, 421, "#3d3b36", "งานที่ทาง API พัง"),
        valve("v2p_to5", gp, "7.9 ⊘ v2 → เฝ้า 5", 731, 80, False,
              "เปิดเมื่อคุณTop ให้สาย v2 ส่งข่าวไปเฝ้า 5 · อย่าเปิดพร้อมสายอื่น (ข่าวเดียวกันจะไปสองฉบับ)"),
        valve("v2p_toqc", gp, "7.10 ⊘ ส่ง QC", 974, 156, True, "บทความเกลาแล้วไปกรุ๊ป 8 · QC (ชุด F)"),
    ]
    nodes = groups + top + w + p

    edges = []

    def e(a, ap, b, bp, note=None):
        x = {"id": f"e_v2_{len(edges) + 1:02d}", "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}
        if note:
            x["_หมายเหตุ"] = note
        edges.append(x)

    e("t_v2_recv", "out", gw, "p_v2w_in")
    e(TEAM_RECEIVE, "out", "t_v2_team_in", "in", "ท่อใหม่จากเกตรับของทีม (ท่อเดิมไป 0 และ นักเขียน ChatGPT ไม่แตะ)")
    e("t_v2_team_in", "out", gw, "p_v2w_in")
    for g, pre, gin, gouts in ((gw, "v2w", "p_v2w_in", None), (gp, "v2p", "p_v2p_in", None)):
        e(g, gin, f"{pre}_open_api", "in")
        e(g, gin, f"{pre}_open_hand", "in")
        e(f"{pre}_open_api", "out", f"{pre}_api", "in")
        e(f"{pre}_open_hand", "out", f"{pre}_hand", "in")
        e(f"{pre}_brief", "out", f"{pre}_api", "brief")
        e(f"{pre}_brief", "out", f"{pre}_hand", "brief")
        e(f"{pre}_hand", "out", f"{pre}_paste", "in")
        e(f"{pre}_api", "rest", f"{pre}_rest", "in")
    # นักเขียน: ผลงาน → สำเนา + วาล์วไปนักเกลา
    e("v2w_api", "out", "v2w_done_api", "in")
    e("v2w_api", "out", "v2w_to_p_api", "in")
    e("v2w_paste", "out", "v2w_done_hand", "in")
    e("v2w_paste", "out", "v2w_to_p_hand", "in")
    e("v2w_to_p_api", "out", gw, "p_v2w_out")
    e("v2w_to_p_hand", "out", gw, "p_v2w_out")
    e(gw, "p_v2w_out", gp, "p_v2p_in")
    # นักเกลา: ทั้งสองทาง → 📥 v2 · เกลาแล้ว + ⊘ v2 → เฝ้า 5 + ⊘ ส่ง QC
    for src in ("v2p_api", "v2p_paste"):
        e(src, "out", "v2p_done", "in")
        e(src, "out", "v2p_to5", "in")
        e(src, "out", "v2p_toqc", "in")
    e("v2p_to5", "out", gp, "p_v2p_out5")
    e("v2p_toqc", "out", gp, "p_v2p_outqc")
    e(gp, "p_v2p_out5", SEND_TO_5, "in", "เกตส่งไปเฝ้า 5 ของเดิม")
    e(gp, "p_v2p_outqc", QC_IN["node"], QC_IN["port"], "ชุด F สร้างกรุ๊ป 8 · QC · ใส่รหัสจริงตอนติดตั้ง")

    labels = {n["id"]: n["label"] for n in nodes}
    labels.update({TEAM_RECEIVE: "รับ · ผลเจาะ · เฝ้า 3 (เดิม)", SEND_TO_5: "ส่งไป เฝ้า 5 · บทความผ่านตรวจ (เดิม)", QC_IN["node"]: "8 · QC (ชุด F)"})
    kinds = {"valve": "วาล์ว ⊘", "store": "กล่องเก็บ 📥", "paste": "เกตแปะ 📝", "receive": "เกตรับ", "api": "กล่อง 🔌 API", "combine": "กล่อง 📋 รวมโจทย์"}
    listing = []
    for n in nodes:
        kind = "กรุ๊ป" if n["kind"] == "group" else kinds[(n.get("gate") or n.get("executor"))["type"]]
        setting = {}
        if n.get("gate", {}).get("type") == "valve":
            setting["เปิด"] = n["gate"]["open"]
        if n.get("gate", {}).get("type") == "receive":
            setting["เริ่มเอง"] = n["gate"]["autostart"]
        if n.get("executor", {}).get("type") == "api":
            setting.update({"ผู้ให้บริการ": "openai", "โมเดล": "chat-latest", "ใช้เงินจริง": True, "ออกเน็ต": "Server ยิงเอง"})
        if n.get("executor", {}).get("type") == "combine":
            setting.update({"ใช้เครื่อง": False, "ใช้ AI": False})
        files = []
        if n.get("gate", {}).get("mode") == "prompt":
            files = [str((WRITER_PROMPT if n["id"].startswith("v2w") else POLISH_PROMPT).relative_to(E))] + [x["_ไฟล์"] for x in n["gate"]["examples"]]
        listing.append({"ป้าย": n["label"], "รหัสที่เสนอ": n["id"], "ชนิด": kind, "อยู่ในกรุ๊ป": labels.get(n["parent"]) if n["parent"] else None,
                        "รายละเอียด": n.get("detail", ""),
                        "ทางเข้า": [f"{labels[x['from']['node']]} ({x['from']['port']})" for x in edges if x["to"]["node"] == n["id"]],
                        "ทางออก": [f"{labels[x['to']['node']]} ({x['to']['port']})" for x in edges if x["from"]["node"] == n["id"]],
                        "ตั้งค่า": setting, "ไฟล์": files})

    return {
        "ชุด": "E · นักเขียนและนักเกลา GPT v2",
        "โรงงาน": "เฝ้า 4 เขียน",
        "สรุป": "สำเนากรุ๊ป นักเขียน ChatGPT (g_gpt) และ นักเกลา ChatGPT (g_bh8xdtilk) ของทีม โครงเดียวกันทุกชิ้น แต่ใช้โจทย์และตัวอย่างของเราเอง "
                "· ไม่แก้กรุ๊ปของทีม เพิ่มแค่ท่อใหม่หนึ่งเส้นจากเกตรับของทีมไปวาล์วที่ปิดอยู่",
        "ขั้นที่เจ้าของต้องทำเอง": [
            "กด 💰 อนุญาต ที่กล่อง 6.3 🔌 ChatGPT API · นักเขียน v2 และ 7.3 🔌 ChatGPT API · นักเกลา v2 ก่อนใช้ทาง API (Claude กดแทนไม่ได้ · ใช้เงินจริงจากงบเดือนเดียวกับกล่อง API ของทีม)",
            "ถ้าจะใช้ทาง API: เปิดวาล์ว 6.1 / 7.1 และ 6.10 เอง",
        ],
        "รายการ": listing,
        "ผัง": {"nodes": nodes, "edges": edges,
                "_หมายเหตุ": "รูปแบบเดียวกับ ผัง.json ของโรงงาน · ช่องที่ขึ้นต้นด้วย _ เป็นหมายเหตุ ต้องตัดออกก่อนใส่ · "
                             "examples ของเกต 📝 ต้องอัปโหลดไฟล์เข้าคลังก่อน (sha ในนี้คือ sha256 ของไฟล์ในใหม่/ตัวอย่าง/)"},
    }


if __name__ == "__main__":
    out = build()
    (E / "กล่อง.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("เขียน", E / "กล่อง.json", "·", len(out["ผัง"]["nodes"]), "ชิ้น", len(out["ผัง"]["edges"]), "ท่อ")
