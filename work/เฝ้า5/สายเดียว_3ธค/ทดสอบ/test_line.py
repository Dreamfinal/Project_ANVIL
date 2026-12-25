"""ลองผังสายเดียวของเฝ้า 5 (3 ธ.ค. 2569) ทั้งสายกับข่าวจริง โดยไม่เรียก AI และไม่ต่อ Server
รับจาก เฝ้า 4 → 1.1 (คำตอบปลอม) → 2.1 (คำตอบปลอม) → 2.2 (คำตอบปลอม) → 2.3 (ของจริง ไม่ต่อเน็ต) · 2.5 (ของจริง กับรูปเดิม)
→ 2.5ข หยิบใบสั่งแปล (เส้นทางปลอม) → 2.6 (คำตอบปลอม) → 1.1ข → นักแปลอังกฤษสากล (คำตอบปลอม) + ไทย → 3.2 → 3.3 → ตัวตรวจของเว็บ
  python test_line.py <แพ็ก: <รหัส>/บทความ/*.md + รูป/*.webp + รูป/ข้อมูลภาพ.md> [--keep]
ไฟล์ที่ลอง: ../ใหม่/ (ของใหม่) + ../box/ (ของทีมที่ไม่ได้แก้)"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

H = Path(__file__).resolve().parent
NEW, TEAM = H.parent / "ใหม่", H.parent / "box"
BOX = Path(tempfile.mkdtemp(prefix="w5box_"))  # ของที่กล่องจะมีจริง: ของทีม แล้วทับด้วยของใหม่
for src in (TEAM, NEW):
    for p in src.iterdir():
        if p.is_file():
            shutil.copy(p, BOX / p.name)
sys.path.insert(0, str(BOX))
import w5_desk as W  # noqa: E402
import web_check_formula1 as WC  # noqa: E402
import formula1_reference_images as F1  # noqa: E402
import หยิบใบสั่งแปล as P  # noqa: E402

PY = sys.executable
PACKS = Path(sys.argv[1])
ok = bad = 0
made: list[Path] = [BOX]


def case(name, cond, info=""):
    global ok, bad
    print(("  ผ่าน " if cond else "  ไม่ผ่าน ") + name + ("" if cond else f" · {str(info)[:500]}"))
    ok, bad = ok + bool(cond), bad + (not cond)


def tmp(prefix: str) -> Path:
    d = Path(tempfile.mkdtemp(prefix=prefix))
    made.append(d)
    return d


def form_job(inputs: dict, ports: list[str], label: str) -> Path:
    job = tmp("w5f_")
    for name, src in inputs.items():
        p = job / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(src if isinstance(src, bytes) else src.read_bytes())
    (job / "_form_job.json").write_text(json.dumps({"box_id": "x", "box_label": label, "ports_out": ports,
                                                    "inputs": list(inputs)}, ensure_ascii=False), encoding="utf-8")
    return job


def rules(job: Path, stage: str, answer: dict | None = None) -> dict:
    if answer is not None:
        (job / "_form_answer.json").write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([PY, "-X", "utf8", str(BOX / "w5_desk.py"), stage, str(job)], capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return json.loads((job / ("_form_before.json" if stage == "before" else "_form_result.json")).read_text(encoding="utf-8"))


def materialize(job: Path, result: dict, into: Path) -> None:
    """what the worker does with _form_result.json: files into out/<port>/"""
    for f in result["files"]:
        t = into / f["name"]
        t.parent.mkdir(parents=True, exist_ok=True)
        if "from" in f:
            shutil.copyfile(job / f["from"], t)
        elif "json" in f:
            t.write_text(json.dumps(f["json"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            t.write_bytes(f["text"].encode("utf-8"))


def flat(folder: Path, port: str, story: str | None = None) -> dict:
    """a folder piece as the worker lays it out: its files straight in in/<port>/ (sub-folders kept), the folder's
    name in _data-1.json"""
    got = {f"in/{port}/{p.relative_to(folder).as_posix()}": p for p in folder.rglob("*") if p.is_file()}
    if story:
        got[f"in/{port}/_data-1.json"] = json.dumps({"folder": story}).encode()
    return got


def python_box(script: list[Path], ins: dict[str, Path], outs: list[str]) -> Path:
    job = tmp("w5p_")
    tools = job / "เครื่องมือ"
    tools.mkdir()
    for s in script:
        shutil.copy(s, tools)
    ports = {"inputs": {}, "outputs": {}}
    for k, src in ins.items():
        shutil.copytree(src, job / "in" / k)
        ports["inputs"][k] = f"in/{k}"
    for k in outs:
        ports["outputs"][k] = f"out/{k}"
    (job / "ports.json").write_text(json.dumps(ports, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([PY, "-X", "utf8", f"เครื่องมือ/{script[0].name}"], cwd=job, capture_output=True)
    assert r.returncode == 0, (r.stdout + r.stderr).decode("utf-8", "replace")
    return job


def pick_box(ins: Path, fetch, story: str) -> Path:
    """2.5ข in-process: its ask() swapped for a made-up 🧭 way"""
    job = tmp("w5k_")
    shutil.copytree(ins, job / "in" / "รับ")
    (job / "in" / "รับ" / "_data-1.json").write_text(json.dumps({"folder": story}), encoding="utf-8")
    (job / "ports.json").write_text(json.dumps({"inputs": {"รับ": "in/รับ"}, "outputs": {"รูปกับใบสั่งแปล": "out/รูปกับใบสั่งแปล",
                                                                                       "พักงาน": "out/พักงาน"}},
                                               ensure_ascii=False), encoding="utf-8")
    assert P.main(fetch=fetch, root=job) == 0
    return job


def way(steps: list[list[tuple[str, bytes]]]):
    """a made-up 🧭 way: stations (first first), each with the files that came out of it · fetch() as the Server answers"""
    blobs = {}
    st = []
    for i, items in enumerate(steps):
        its = []
        for name, data in items:
            sha = hashlib.sha256(data).hexdigest()
            blobs[sha] = data
            its.append({"name": name, "sha256": sha, "size": len(data)})
        st.append({"kind": "box", "label": f"สถานี {i}", "items": its})
    asked = []

    def fetch(tail=""):
        asked.append(tail)
        if not tail:
            return json.dumps({"pieces": [{"packet": "pk_x", "port": "รับ", "steps": st}]}).encode()
        return blobs[tail.rsplit("/", 1)[1]]
    fetch.asked = asked
    return fetch


THAI = re.compile(W.SCRIPTS["thai"] + "+")
SAMPLE = {"thai": "ภาพประกอบแผนที่สองฝั่งช่องแคบกับแสงสีฟ้าและสีอำพัน", "latin": "Concept illustration of a map with blue and amber light"}
CHOSEN = ("ไทย", "อังกฤษสากล")


def fake_en(s: str) -> str:
    return THAI.sub(lambda m: "a" * len(m.group(0)), s).replace("—", "-")


def desk_answer() -> dict:
    w = {"slug": "test-story", "tags": [], "excerpt": "สรุปข่าวหนึ่งประโยค", "impact": ["วลีแรก", "วลีที่สอง"],
         "verdict": "ประโยคฟันธงของข่าว", "cover_caption": "คำใต้ภาพของข่าว"}
    return {"port": "ใบสั่งแปล", "record": {"ฉบับที่เลือก": [{"พอร์ต": p, "เหตุผล": "ข่าวนี้กระทบผู้อ่านของฉบับนี้โดยตรง"} for p in CHOSEN],
                                            "ประเทศที่ได้รับผลกระทบ": "ไทย", "ผลกระทบที่เกิดขึ้นแล้ว": "ตามบทความ",
                                            "ประเทศที่กล่าวถึงเป็นบริบท": "ไม่มี", "เหตุผลและหลักฐาน": "บทความระบุ",
                                            "ผู้แปลหรือข้อมูลที่ขาด": "ไม่มี", "หัวเว็บ": w, "เหตุผลที่พักงาน": "",
                                            "category": "economy", "subcat": "thailand-economy"}}


def alt_answer() -> dict:
    return {"port": W.ALT_PORT, "record": {"คำบรรยาย": [{"ฉบับ": e[0], "cover_alt": SAMPLE[e[4]]} for e in W.EDITIONS if e[0] in CHOSEN],
                                           "เหตุผลที่พักงาน": ""}}


ONE = "ผู้ส่งออกไทยเร่งปรับราคาหลังค่าเงินบาทแข็งค่าขึ้นต่อเนื่องในเดือนนี้ตามรายงานของธนาคารกลาง"
GUIDE = "จุดเด่นคือเงินบาทที่แข็งค่าขึ้น องค์ประกอบรองคือตู้คอนเทนเนอร์ส่งออก ความสัมพันธ์: เงินบาทแข็งกดราคาส่งออก ไม่ใส่ตัวเลข"


def brief(one=ONE, guide=GUIDE, find=("โลโก้ธนาคารแห่งประเทศไทย", "ท่าเรือแหลมฉบัง"), port="บรีฟภาพ", why=""):
    return {"port": port, "record": {"One-line News Sentence": one, "แนวทางภาพ": guide, "ภาพที่ต้องค้นหา": list(find),
                                     "เหตุผลที่พักงาน": why}}


def dig(images=(), advice="", missing=(), port="รายการภาพให้ดาวน์โหลด", why=""):
    return {"port": port, "record": {"ภาพ": [{"page_url": "", "image_url": "", "caption": "", "alt": "", "credit": "", "license": "", **x}
                                            for x in images], "สิ่งที่ให้วาด": advice, "ภาพที่หาไม่พบ": list(missing),
                                     "เหตุผลที่พักงาน": why}}


# ---------------------------------------------------------------- the forms and the rules read the same fields
sb = json.loads((BOX / "บรีฟภาพ.schema.json").read_text(encoding="utf-8"))["properties"]["record"]
case("แบบฟอร์ม 2.1 = สามส่วนของคู่มือใหม่", sb["required"] == ["One-line News Sentence", "แนวทางภาพ", "ภาพที่ต้องค้นหา", "เหตุผลที่พักงาน"], sb["required"])
sd = json.loads((BOX / "นักเจาะภาพ.schema.json").read_text(encoding="utf-8"))["properties"]["record"]
case("แบบฟอร์ม 2.2 มี สิ่งที่ให้วาด + ภาพที่หาไม่พบ ไม่มี คำแนะนำภาพแนวคิด", "สิ่งที่ให้วาด" in sd["required"]
     and "ภาพที่หาไม่พบ" in sd["required"] and "คำแนะนำภาพแนวคิด" not in sd["properties"], sd["required"])
m21 = (NEW / "2.1.md").read_text(encoding="utf-8")
case("คู่มือ 2.1 บอกช่องแบบฟอร์มทั้งสาม", all(k in m21.split("\n")[2] for k in ("One-line News Sentence", "แนวทางภาพ", "ภาพที่ต้องค้นหา")))
m22 = (NEW / "2.2.md").read_text(encoding="utf-8")
case("คู่มือ 2.2 ไม่สั่งรันสคริปต์ แต่ใช้ชื่อช่องของแบบฟอร์ม", "download_images.py" not in m22 and all(f'"{k}"' in m22 for k in ("ภาพ", "สิ่งที่ให้วาด", "ภาพที่หาไม่พบ", "เหตุผลที่พักงาน")))
m24 = (NEW / "2.4.md").read_text(encoding="utf-8")
case("คู่มือ 2.4 ส่งเข้าพอร์ตจริง (ต้นฉบับภาพที่สร้าง) ไม่มี out/รูป/ · ไม่ขอ บก.ชี้แจง", "out/ต้นฉบับภาพที่สร้าง/" in m24
     and "out/รูป/" not in m24 and "ขอ บก.ทำรูปชี้แจง" not in m24)

# ---------------------------------------------------------------- the headline without "# "
plain = "**รหัสข่าว:** 12860144\n\nFORTH จ่อขายหุ้นเพิ่มทุน PPO หุ้นละ 12 บาท\nบริษัท ฟอร์ท เตรียมเสนอขายหุ้นเพิ่มทุน\n\nประเด็นสำคัญ\n- ข้อแรก\n"
u = W.article_units(plain)
case("บทความพาดหัวไม่มี # → พาดหัว = บรรทัดแรก · บรรทัดถัดไปเป็นย่อหน้า", u["title"] == "FORTH จ่อขายหุ้นเพิ่มทุน PPO หุ้นละ 12 บาท"
     and u["units"][0]["text"] == "บริษัท ฟอร์ท เตรียมเสนอขายหุ้นเพิ่มทุน", u)
case("บทความที่มี # อยู่แล้ว ไม่เปลี่ยน", W.article_units("# หัว\n\nย่อหน้า\n")["title"] == "หัว")
case("บรรทัดแรกเป็นรายการ ไม่เดาพาดหัว", W.article_units("- ข้อแรก\n- ข้อสอง\n")["title"] is None)
real = Path(__file__).resolve().parents[2] / "ตรวจ2.1_3ธค" / "บทความ_12860144.md"
if real.is_file():
    ur = W.article_units(real.read_text(encoding="utf-8"))
    case("ข่าวทดสอบของทีม 12860144 (พาดหัวไม่มี #) ได้พาดหัว", ur["title"] and ur["title"].startswith("FORTH จ่อขายหุ้นเพิ่มทุน"), ur["title"])

for pack in sorted(p for p in PACKS.iterdir() if p.is_dir()):
    art = next((pack / "บทความ").glob("*.md"))
    sid = pack.name
    print(f"ข่าว {sid}")
    # ---------------- 1.1 บก.แปล (ข่าวเข้ามาทางเดียว)
    job = form_job({f"in/ผ่าน/{art.name}": art}, ["ใบสั่งแปล", "พักงาน"], "1.1 บก.แปล")
    r = rules(job, "after", desk_answer())
    case("1.1 → ใบสั่งแปล", r.get("port") == "ใบสั่งแปล", r)
    o11 = tmp("w5o_")
    materialize(job, r, o11)
    sheet_b = (o11 / sid / "ใบสั่งแปล.json").read_bytes()

    # ---------------- 2.1 บก.ทำรูป รับชิ้นของ 1.1 (ใบสั่งแปล + บทความ/)
    bj = form_job(flat(o11 / sid, "ผ่าน", sid), ["บรีฟภาพ", "พักงาน"], "2.1 บก.ทำรูป")
    b = rules(bj, "before")
    case("2.1 แนบบทความจากชิ้นของ 1.1", b.get("attach") == [f"in/ผ่าน/บทความ/{art.name}"], b)
    for name, ans, want in (("ประโยคสั้นเกิน", brief(one="บาทแข็ง"), "ตัวอักษร"),
                            ("ประโยคสองบรรทัด", brief(one=ONE + "\nบรรทัดสอง"), "บรรทัดเดียว"),
                            ("แนวทางภาพสั้นเกิน", brief(guide="บาทแข็ง"), "แนวทางภาพ ยาว"),
                            ("ภาพที่ต้องค้นหาเกิน 8", brief(find=[f"ภาพที่ {i}" for i in range(9)]), "ไม่เกิน 8"),
                            ("ภาพที่ต้องค้นหาซ้ำ", brief(find=("ท่าเรือ", "ท่าเรือ")), "ซ้ำ"),
                            ("ลิงก์ในแนวทางภาพ", brief(guide=GUIDE + " https://www.bot.or.th/x"), "มีลิงก์"),
                            ("พักทั้งที่บทความมีเนื้อข่าว", brief(port="พักงาน", why="ข้อมูลขัดกันจนสรุปไม่ได้โดยไม่เดาเลย"), "ทุกข่าวต้องมีรูป")):
        r = rules(bj, "after", ans)
        case(f"2.1 จับ {name}", r.get("retry") and want in r.get("error", ""), r)
    r = rules(bj, "after", brief())
    btext = r["files"][0]["text"] if r.get("port") == "บรีฟภาพ" else ""
    case("2.1 คำตอบถูก → บรีฟสามส่วนแบบใหม่", r.get("port") == "บรีฟภาพ" and f"**รหัสข่าว:** {sid}" in btext
         and f"## One-line News Sentence\n{ONE}\n" in btext and f"## แนวทางภาพ\n{GUIDE}\n" in btext
         and "## ภาพที่ต้องค้นหา\n- โลโก้ธนาคารแห่งประเทศไทย\n- ท่าเรือแหลมฉบัง\n" in btext, r)
    r0 = rules(bj, "after", brief(find=()))
    case("2.1 ไม่มีภาพที่ต้องค้นหา → ยังได้บรีฟ (ไปทางภาพแนวคิด)", r0.get("port") == "บรีฟภาพ" and "- ไม่มี" in r0["files"][0]["text"], r0)
    ro = rules(bj, "after", {"port": "บรีฟภาพ", "record": {"One-line News Sentence": ONE, "Main Subject": ["เงินบาท"],
                                                           "Support Idea": ["ผู้ส่งออกไทย", "ธนาคารกลาง"], "เหตุผลที่พักงาน": ""}})
    case("2.1 คำตอบแบบฟอร์มเดิม (Main Subject) → ยังได้บรีฟแบบใหม่", ro.get("port") == "บรีฟภาพ"
         and "## แนวทางภาพ\nจุดเด่น: เงินบาท · องค์ประกอบรอง: ผู้ส่งออกไทย / ธนาคารกลาง" in ro["files"][0]["text"], ro)
    ej = form_job({f"in/ผ่าน/บทความ/{sid}.md": f"# หัวข่าว\n\n**รหัสข่าว:** {sid}\n\nสั้น\n".encode()}, ["บรีฟภาพ", "พักงาน"], "2.1 บก.ทำรูป")
    r = rules(ej, "after", brief(port="พักงาน", why="บทความไม่มีเนื้อข่าว มีแค่พาดหัวกับคำเดียว"))
    case("2.1 บทความไม่มีเนื้อข่าว → พักได้", r.get("port") == "พักงาน", r)

    # ---------------- 2.2 นักเจาะภาพ
    page = "https://www.bot.or.th/th/news-and-media/news/news-20261130.html"
    web = {"pages": [{"url": page, "title": "x", "seen": "เปิดอ่าน", "query": "q"}]}
    dj = form_job({f"in/บรีฟภาพ/{sid}.md": btext.encode(), "_form_web.json": json.dumps(web).encode()},
                  ["ภาพอ้างอิง", "พักงาน", "รายการภาพให้ดาวน์โหลด"], "2.2 นักเจาะภาพ")
    r = rules(dj, "after", dig(port="พักงาน", why="หาภาพจริงที่ใช้ได้ไม่เจอเลยสักภาพในเว็บที่โหลดได้"))
    case("2.2 พักงานเพราะหาภาพไม่เจอ (บรีฟแบบใหม่ครบ) → ไม่รับ ให้ไปภาพแนวคิด", r.get("retry") and "ภาพแนวคิด" in r.get("error", ""), r)
    old_brief = (f"# บรีฟภาพ\n\n**รหัสข่าว:** {sid}\n\nOne-line News Sentence: {ONE}\n\nMain Subject:\n- เงินบาท\n\n"
                 "Support Idea:\n- ผู้ส่งออกไทย\n- ธนาคารกลาง\n")
    oj = form_job({f"in/บรีฟภาพ/{sid}.md": old_brief.encode(), "_form_web.json": json.dumps(web).encode()},
                  ["ภาพอ้างอิง", "พักงาน", "รายการภาพให้ดาวน์โหลด"], "2.2 นักเจาะภาพ")
    r = rules(oj, "after", dig(port="พักงาน", why="หาภาพจริงที่ใช้ได้ไม่เจอเลยสักภาพในเว็บที่โหลดได้"))
    case("2.2 บรีฟแบบเดิมที่ค้างอยู่ → ยังกันพักงานเหมือนเดิม", r.get("retry") and "ภาพแนวคิด" in r.get("error", ""), r)
    for s in ("หาภาพจริงของผู้บริหาร FORTH ไม่ได้ ให้ใช้ภาพแนวคิดใบหุ้นกับเครื่องบินแทน",
              "ภาพจริงของโลโก้ FORTH ไม่พบในเว็บที่ดาวน์โหลดได้ ใช้ภาพแนวคิดแทน",
              "รายการที่ขาด: ภาพจริงของอาคาร FORTH (หาไม่พบ) · เสนอวาดใบหุ้นกับเครื่องบิน"):
        r = rules(dj, "after", dig(port="ภาพอ้างอิง", advice=s))
        case(f"2.2 ภาพแนวคิดที่พูดถึงภาพจริง ผ่าน ({s[:24]}…)", r.get("port") == "ภาพอ้างอิง", r)
    r = rules(dj, "after", dig(port="ภาพอ้างอิง", advice="วาดตู้คอนเทนเนอร์ส่งออกกับเหรียญบาทที่ใหญ่ขึ้น ไม่มีบุคคล",
                               missing=("โลโก้ธนาคารแห่งประเทศไทย: ไม่มีในเว็บที่โหลดได้",)))
    advice = next((f["text"] for f in r.get("files") or [] if f["name"].endswith("_คำแนะนำภาพ.md")), "")
    case("2.2 ภาพแนวคิด → บรีฟ + คำแนะนำ มีบรรทัดตายตัว + สิ่งที่ให้วาด · ภาพที่หาไม่พบอยู่ในหมายเหตุ ไม่อยู่ในไฟล์",
         r.get("port") == "ภาพอ้างอิง" and W.CONCEPT_LINE in advice and "## สิ่งที่ให้วาด\nวาดตู้คอนเทนเนอร์" in advice
         and "โลโก้ธนาคาร" not in advice and "หาไม่พบ: โลโก้ธนาคาร" in r.get("note", "")
         and sorted(f["name"] for f in r["files"]) == sorted([f"{sid}/{sid}.md", f"{sid}/{sid}_คำแนะนำภาพ.md"]), r)
    for name, ans, want in (("ภาพแนวคิดไม่บอกสิ่งที่ให้วาด", dig(port="ภาพอ้างอิง"), "สิ่งที่ให้วาด"),
                            ("ลิงก์ในสิ่งที่ให้วาด", dig(port="ภาพอ้างอิง", advice="วาดตามภาพนี้ https://www.bot.or.th/x.jpg ได้เลยนะ"), "ลิงก์"),
                            ("ลิงก์ที่พิมพ์เอง", dig([{"page_url": page.replace("news-20", "news-2"), "caption": "ภาพธนาคาร"}]), "ไม่ใช่หน้าที่เครื่องมือค้นเว็บเจอ")):
        r = rules(dj, "after", ans)
        case(f"2.2 จับ {name}", r.get("retry") and want in r.get("error", ""), r)
    r = rules(dj, "after", {"port": "ภาพอ้างอิง", "record": {"ภาพ": [], "คำแนะนำภาพแนวคิด": "วาดตู้คอนเทนเนอร์กับเหรียญบาทที่ใหญ่ขึ้น",
                                                           "เหตุผลที่พักงาน": ""}})
    case("2.2 คำตอบแบบฟอร์มเดิม (คำแนะนำภาพแนวคิด) → ยังใช้ได้", r.get("port") == "ภาพอ้างอิง", r)
    r = rules(dj, "after", dig([{"page_url": page, "caption": "อาคารธนาคารแห่งประเทศไทย", "image_url": "https://www.bot.or.th/x.jpg"}],
                               missing=("ท่าเรือแหลมฉบัง: ไม่มีในเว็บที่โหลดได้",)))
    doc = r["files"][0]["json"] if r.get("port") == "รายการภาพให้ดาวน์โหลด" else {}
    case("2.2 ทางลิงก์ → JSON มีบรีฟเต็ม + ภาพที่หาไม่พบ", doc.get("brief") == btext and doc.get("missing") == ["ท่าเรือแหลมฉบัง: ไม่มีในเว็บที่โหลดได้"], r)
    jdir = tmp("w5j_")
    (jdir / f"{sid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    F1.read_public = lambda *a, **k: (_ for _ in ()).throw(ValueError("ไม่ต่อเน็ตในเทสต์"))
    st = tmp("w5s_")
    (st / "out" / "ภาพอ้างอิง").mkdir(parents=True)
    F1.package(jdir / f"{sid}.json", st / "out", st)
    desc = (st / "out" / "ภาพอ้างอิง" / sid / "คำอธิบายภาพ.md").read_text(encoding="utf-8")
    case("2.3 โหลดไม่ได้ → ยังส่งบรีฟต่อพร้อมบอกให้ทำภาพแนวคิด และรายการที่ขาด", "แนวคิด" in desc and "ท่าเรือแหลมฉบัง" in desc
         and "One-line News Sentence" in desc, desc[:300])

    # ---------------- 2.5 (ของจริง) → 2.5ข หยิบใบสั่งแปล
    raw = tmp("w5r_")
    shutil.copy(pack / "รูป" / f"{sid}.webp", raw / f"{sid}.webp")
    shutil.copy(pack / "รูป" / "ข้อมูลภาพ.md", raw / "ข้อมูลภาพ.md")
    f25 = python_box([BOX / "finish_news_image.py", BOX / "wcb_export_webp.py", BOX / "wcb_resize_reframe.py"], {"รับ": raw}, ["รูป", "พักงาน"])
    pic = f25 / "out" / "รูป" / sid
    art_b = art.read_bytes()
    stations = [[(f"{sid}/ใบสั่งแปล.json", sheet_b), (f"{sid}/บทความ/{art.name}", art_b)],  # 1.1
                [(f"{sid}.md", btext.encode())],  # 2.1
                [(f"{sid}/{sid}.md", btext.encode()), (f"{sid}/{sid}_คำแนะนำภาพ.md", advice.encode())],  # 2.2
                [(f"{sid}/{sid}.png", b"png")],  # 2.4
                [(f"{sid}/{p.name}", p.read_bytes()) for p in pic.iterdir()]]  # 2.5
    f = way(stations)
    kj = pick_box(pic, f, sid)
    got = kj / "out" / "รูปกับใบสั่งแปล" / sid
    case("2.5ข หยิบใบสั่งแปล + บทความจากเส้นทาง · ชุดรูปเดิมทุกไบต์", (got / "ใบสั่งแปล.json").read_bytes() == sheet_b
         and (got / "บทความ" / art.name).read_bytes() == art_b and (got / f"{sid}.webp").read_bytes() == (pic / f"{sid}.webp").read_bytes()
         and (got / W.PREVIEW).is_file() and (got / "ข้อมูลภาพ.md").is_file(), list(got.rglob("*")) if got.is_dir() else "ไม่มี")
    other = json.loads(sheet_b)
    k2 = pick_box(pic, way([[(f"x/ใบสั่งแปล.json", json.dumps({**other, "รหัสข่าว": "99999999"}).encode())]] + stations[1:]), sid)
    h2 = [p.read_text(encoding="utf-8") for p in (k2 / "out" / "พักงาน").glob("*.md")]
    case("2.5ข ใบสั่งแปลบนทางเป็นของข่าวอื่น → พักงาน ไม่ส่ง", h2 and "ข่าว 99999999" in h2[0]
         and not (k2 / "out" / "รูปกับใบสั่งแปล").exists(), h2)
    k3 = pick_box(pic, way(stations[1:]), sid)
    h3 = [p.read_text(encoding="utf-8") for p in (k3 / "out" / "พักงาน").glob("*.md")]
    case("2.5ข ข่าวที่ไม่ได้ผ่าน 1.1 → พักงาน บอกให้ใส่ที่ รับจาก เฝ้า 4", h3 and "รับจาก เฝ้า 4" in h3[0], h3)
    both = tmp("w5w_")
    shutil.copytree(pic, both / "p")
    (both / "p" / "ใบสั่งแปล.json").write_bytes(sheet_b)

    def no_way(tail=""):
        raise AssertionError("ไม่ควรถามเส้นทาง")
    k4 = pick_box(both / "p", no_way, sid)
    case("2.5ข ใบสั่งแปลมากับรูปแล้ว → ใช้เลย ไม่ถามเส้นทาง", (k4 / "out" / "รูปกับใบสั่งแปล" / sid / "ใบสั่งแปล.json").is_file())

    # ---------------- 2.6 คำบรรยายรูป (ขาเข้าเดียว) → ส่งใบสั่งแปล + บทความต่อ
    aj = form_job(flat(got, "รับ", sid), [W.ALT_PORT, "พักงาน"], "2.6 คำบรรยายรูป")
    b = rules(aj, "before")
    case("2.6 ขาเข้าเดียว: แนบข้อมูลภาพ ดูรูป · บอก 2 ฉบับที่เลือก", b.get("attach") == ["in/รับ/ข้อมูลภาพ.md"]
         and "- อังกฤษสากล" in b.get("prompt", "") and "เกาหลี" not in b.get("prompt", ""), b)
    r = rules(aj, "after", alt_answer())
    names = sorted(f["name"] for f in r.get("files") or [])
    case("2.6 ส่งรูป + ข้อมูลภาพ + คำบรรยาย + ใบสั่งแปล + บทความ", names == sorted(
        f"{sid}/{n}" for n in (f"{sid}.webp", "ข้อมูลภาพ.md", W.ALT_FILE, "ใบสั่งแปล.json", f"บทความ/{art.name}")), names)
    o26 = tmp("w5a_")
    materialize(aj, r, o26)

    # ---------------- 1.1ข แจกใบมอบหมาย: ส่งรูปเข้า 3.1 ทางพอร์ต รูป
    eds = [e[0] for e in W.EDITIONS]
    hand = python_box([BOX / "w5_desk.py"], {"ใบสั่งแปล": o26 / sid}, eds + ["พักงาน", "รูป"])
    rp = hand / "out" / "รูป" / sid
    case("1.1ข ส่งรูป (webp ข้อมูลภาพ คำบรรยาย) ทางพอร์ต รูป · ใบมอบหมาย 2 ฉบับ", sorted(p.name for p in rp.iterdir()) == sorted(
        [f"{sid}.webp", "ข้อมูลภาพ.md", W.ALT_FILE]) and (hand / "out" / "อังกฤษสากล" / sid / f"{sid}_ชิ้นแปล.json").is_file()
         and (hand / "out" / "ไทย" / sid).is_dir() and not list((hand / "out" / "พักงาน").glob("*.md")) if rp.is_dir() else False,
         [p.read_text(encoding="utf-8") for p in (hand / "out" / "พักงาน").glob("*.md")])
    hr = python_box([BOX / "w5_desk.py"], {"รูป + ใบสั่งแปล (จาก 2.6)": o26 / sid}, eds + ["พักงาน", "รูป"])
    case("1.1ข ช่องรับถูกเปลี่ยนชื่อ → ยังรู้ว่าเป็น 1.1ข และแจกงานได้ (รอบทดลอง 3 ธ.ค. หยุดตรงนี้)",
         (hr / "out" / "รูป" / sid / f"{sid}.webp").is_file() and (hr / "out" / "ไทย" / sid).is_dir())
    nop = tmp("w5n_")
    shutil.copy(o26 / sid / "ใบสั่งแปล.json", nop / "ใบสั่งแปล.json")
    shutil.copytree(o26 / sid / "บทความ", nop / "บทความ")
    h5 = python_box([BOX / "w5_desk.py"], {"ใบสั่งแปล": nop}, eds + ["พักงาน", "รูป"])
    hh = [p.read_text(encoding="utf-8") for p in (h5 / "out" / "พักงาน").glob("*.md")]
    case("1.1ข ไม่มีรูปมากับใบสั่งแปล → พักงาน ไม่แจกงานแปล", hh and "ไม่มีรูป" in hh[0] and not (h5 / "out" / "ไทย").exists(), hh)
    h6 = python_box([BOX / "w5_desk.py"], {"ใบสั่งแปล": nop}, eds + ["พักงาน"])
    case("1.1ข ผังเดิม (ไม่มีพอร์ต รูป) → แจกงานแปลเหมือนเดิม", (h6 / "out" / "ไทย" / sid).is_dir())

    # ---------------- นักแปล → 3.2 → 3.3
    gl, th = hand / "out" / "อังกฤษสากล" / sid, hand / "out" / "ไทย" / sid
    tj = form_job({f"in/งานแปล/{sid}/{p.relative_to(gl).as_posix()}": p for p in gl.rglob("*") if p.is_file()},
                  ["บทแปล", "พักงาน"], "1.16 นักแปล · อังกฤษสากล (Global)")
    s = json.loads((gl / f"{sid}_ชิ้นแปล.json").read_text(encoding="utf-8"))
    units = {"T": s["พาดหัว"], **{u["id"]: u["text"] for u in s["ชิ้น"] if u["id"]}}
    webh = {"excerpt": "One line summary.", "impact": ["first phrase", "second phrase"], "verdict": "A clear verdict.",
            "cover_caption": "The caption under it"}
    r = rules(tj, "after", {"port": "บทแปล", "record": {"แปล": [{"รหัส": k, "ข้อความ": fake_en(v)} for k, v in units.items()],
                                                        "หัวเว็บ": webh, "เหตุผลที่พักงาน": ""}})
    gl_text = r["files"][0]["text"] if r.get("files") else ""
    thj = python_box([BOX / "w5_desk.py"], {"งานแปล": th.parent}, ["บทแปล", "พักงาน"])
    tr = tmp("w5t_")
    (tr / f"{sid}.GL.md").write_text(gl_text, encoding="utf-8")
    shutil.copy(thj / "out" / "บทแปล" / f"{sid}.TH.md", tr / f"{sid}.TH.md")
    pair = python_box([BOX / "pair.py"], {"บทแปล": tr, "รูป": hand / "out" / "รูป"}, ["ชุดพร้อม", "พักงาน"])
    sets = pair / "out" / "ชุดพร้อม"
    case("3.2 รูปจาก 1.1ข + บทแปล → 2 ชุด", len(list(sets.iterdir())) == 2,
         [p.read_text(encoding="utf-8")[:200] for p in (pair / "out" / "พักงาน").glob("*.md")])
    packj = python_box([BOX / "w5_desk.py", BOX / "web_check_formula1.py"], {"ชุดงาน": sets}, ["output", "web-news", "พักงาน"])
    webs = list((packj / "out" / "web-news").glob("*/*.md"))
    holds = [h.read_text(encoding="utf-8")[:300] for h in (packj / "out" / "พักงาน").glob("*.md")]
    case("3.3 ประกอบได้ 2 ฉบับ ไม่มีพักงาน", len(webs) == 2 and not holds, holds)
    for wf in webs:
        fr, body = WC.front(wf.read_text(encoding="utf-8"))
        ed = wf.stem.split("--")[0]
        rulesd = {**WC.NEWS, "fixed": {}, "empty_country": WC.WATCH_EDITIONS[ed][1] == ""}
        probs, _ = WC.problems(rulesd, fr, body, {p.name for p in wf.parent.iterdir()})
        case(f"ตัวตรวจของโรงงานอัพขึ้นเว็บผ่าน ({wf.parent.name})", not probs, probs)

# ---------------------------------------------------------------- ข่าวพาดหัวไม่มี # ทั้งสายแปล (1.1 → 1.1ข → ไทย)
pack = sorted(p for p in PACKS.iterdir() if p.is_dir())[0]
art = next((pack / "บทความ").glob("*.md"))
sid = pack.name
nohash = re.sub(r"^#\s+", "", art.read_text(encoding="utf-8"), count=1, flags=re.M).encode("utf-8")
job = form_job({f"in/ผ่าน/{art.name}": nohash}, ["ใบสั่งแปล", "พักงาน"], "1.1 บก.แปล")
o = tmp("w5h_")
materialize(job, rules(job, "after", desk_answer()), o)
shutil.copy(pack / "รูป" / f"{sid}.webp", o / sid / f"{sid}.webp")
(o / sid / W.ALT_FILE).write_text(json.dumps({"รหัสข่าว": sid, "cover_alt": {"th": SAMPLE["thai"], "gl": SAMPLE["latin"]}}), encoding="utf-8")
hand = python_box([BOX / "w5_desk.py"], {"ใบสั่งแปล": o / sid}, [e[0] for e in W.EDITIONS] + ["พักงาน", "รูป"])
s = json.loads((hand / "out" / "ไทย" / sid / f"{sid}_ชิ้นแปล.json").read_text(encoding="utf-8")) if (hand / "out" / "ไทย" / sid).is_dir() else {}
case("ข่าวพาดหัวไม่มี # → 1.1ข แจกงานได้ พาดหัวมาจากบรรทัดแรก", bool(s.get("พาดหัว")) and not list((hand / "out" / "พักงาน").glob("*.md")),
     [p.read_text(encoding="utf-8") for p in (hand / "out" / "พักงาน").glob("*.md")])

if "--keep" not in sys.argv:
    for d in made:
        shutil.rmtree(d, ignore_errors=True)
print(f"\nผ่าน {ok} · ไม่ผ่าน {bad}")
