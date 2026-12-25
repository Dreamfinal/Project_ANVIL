"""ทดสอบกติกา 3.4 ใหม่โดยไม่เรียก AI: แฟ้มจริงของข่าวที่วนหลายรอบ (29 พ.ย. run …92cbd012 · trace …3bc04a15b702)
ตัดประวัติแล้วต่อบันทึกตามแต่ละกรณี · เทียบกติกาเดิม (เดิม/) กับใหม่ (ใหม่/)"""
import copy, json, subprocess, sys, tempfile, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent
SHA = "9bbee7a7056bb1a9463c893ea609da11020d35f3441418993adc330e5957dcc8"
src = H / "ชิ้นทดสอบ_packet.json"
if not src.exists():
    src.write_bytes(urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{SHA}").read())
d0 = json.loads(src.read_text(encoding="utf-8"))
hist = d0["history"]
first = lambda step, st=None: next(h for h in hist if str(h.get("step")) == step and (st is None or h.get("status") == st))
i62 = next(i for i, h in enumerate(hist) if str(h.get("step")) == "6.2" and h.get("status") == "PASS")
base = hist[:i62 + 1]
R62, R63P, R64 = first("6.2", "PASS"), first("6.3", "PASS"), first("6.4", "REWORK")
def r63(status):
    r = copy.deepcopy(R63P); r["status"] = status
    r["rows"][0]["mismatches"] = [{"paragraph": 1, "text": "x", "file_says": "y"}] if status == "REWORK" else []
    return r
fixround = lambda n: sum(([r63("REWORK"), copy.deepcopy(R62)] for _ in range(n)), [])
para = R62["rows"][0]["body"][0]
FIX = {"port": "แก้ตัวเลข", "record": {"mismatches": [{"paragraph": 1, "text": para[:12], "file_says": "แฟ้มว่าอีกแบบ"}], "reason": "ตัวเลขไม่ตรง"}}
PASS = {"port": "ผ่าน", "record": {"mismatches": [], "reason": "ตรงแฟ้มทุกจุด"}}
judged = base + fixround(3) + [r63("PASS"), copy.deepcopy(R64), copy.deepcopy(R62)]
CASES = [  # (ชื่อ, ประวัติ, คำตอบ AI, ช่องที่ควรออก)
    ("ตรวจครั้งแรก เจอผิด", base, FIX, "แก้ตัวเลข"),
    ("ส่งกลับไปแล้ว 2 ครั้ง เจอผิดอีก", base + fixround(2), FIX, "แก้ตัวเลข"),
    ("ส่งกลับไปแล้ว 3 ครั้ง เจอผิดอีก", base + fixround(3), FIX, "พักงาน"),
    ("กรรมการตีกลับ (รอบก่อนใช้ครบ 3) เจอผิด", judged, FIX, "แก้ตัวเลข"),
    ("หลังกรรมการตีกลับ ส่งกลับแล้ว 3 ครั้ง เจอผิดอีก", judged + fixround(3), FIX, "พักงาน"),
    ("หลังกรรมการตีกลับ ตรวจผ่าน", judged, PASS, None),
    ("กรรมการตีกลับ 2 ครั้ง รอบละ 3 แล้วรอบใหม่เจอผิด", judged + fixround(3) + [r63("PASS"), copy.deepcopy(R64), copy.deepcopy(R62)], FIX, "แก้ตัวเลข"),
]
def run(rules: Path, history, answer, phase="after", box="s6_editor"):
    with tempfile.TemporaryDirectory() as t:
        root = Path(t); (root / "in" / "in").mkdir(parents=True)
        (root / "in" / "in" / "packet.json").write_text(json.dumps({**d0, "history": history}, ensure_ascii=False), encoding="utf-8")
        (root / "_form_job.json").write_text(json.dumps({"box_id": box, "inputs": ["in/in/packet.json"], "attempt": 1}), encoding="utf-8")
        (root / "_form_answer.json").write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
        subprocess.run([sys.executable, str(rules), phase, str(root)], check=True)
        return json.loads((root / ("_form_result.json" if phase == "after" else "_form_before.json")).read_text(encoding="utf-8"))
bad = 0
for name, h, ans, want in CASES:
    out = {}
    for v in ("เดิม", "ใหม่"):
        r = run(H / v / "intern_desk_w4.py", h, ans)
        if "error" in r:
            out[v] = ("ผิดพลาด", r["error"][:120]); continue
        last = r["files"][0]["json"]["history"][-1]
        out[v] = (r["port"], last["status"], (last.get("issues") or [""])[0][:110])
    want_port = want or out["ใหม่"][0]
    ok = out["ใหม่"][0] == want_port
    bad += not ok
    print(("ผ่าน " if ok else "ไม่ผ่าน ") + name, "| คาด", want_port, "\n   เดิม:", out["เดิม"], "\n   ใหม่:", out["ใหม่"])
# ข้อความที่ 3.3 อ่านเมื่อถูกส่งกลับ
b = run(H / "ใหม่" / "intern_desk_w4.py", base + [r63("REWORK")], {}, "before", "s5_2")
print("3.3 อ่าน:", [k for k in json.loads(b["prompt"].split("\n\nฉบับที่เกลาแล้ว")[0]) if "ใบแก้" in k or "งานรอบนี้" in k],
      "·", json.loads(b["prompt"].split("\n\nฉบับที่เกลาแล้ว")[0])["งานรอบนี้"][:60])
b = run(H / "ใหม่" / "intern_desk_w4.py", base, {}, "before", "s5_1")
print("3.2 before ok:", "error" not in b, "· Part 1 ในข้อความ:", "Part 1" in b.get("prompt", ""), "· 6.3 ตรวจบัตร:", "ตรวจบัตร" in b.get("prompt", ""))
print("กรณีไม่ผ่าน", bad)
