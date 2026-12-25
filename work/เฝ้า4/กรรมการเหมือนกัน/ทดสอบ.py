"""ทดสอบกรรมการไม่ตีตกงานคะแนนต่ำ โดยไม่เรียก AI (คุณTop 1 ธ.ค. 2569 เย็น: "ได้กี่คะแนนก็ตีผ่านหมด" แต่ยังส่งกลับให้แก้ 1 รอบ
แล้วเลือกรอบที่คะแนนสูงสุด) · คนเขียนใช้ไฟล์ที่อยู่ในโรงงานตอนนี้ (../กรรมการ2รอบ/ใหม่/) · กล่องคัดฉบับดีสุดใช้ ใหม่/keep/
ชิ้นทดสอบชุดเดิมของ ../กรรมการวน3รอบ/ (ข่าวจริง 12860053 + แฟ้มสูตร2 จริง · คำตอบกรรมการแม่แบบ ตั้งคะแนนเอง)
สายหลักวนจริง 1.4 → 1.3 → 1.4 · Big: Big 1.4 → Big 1.3 (คำบอกงาน) → Big 1.4 · Nu: Nu กรรมการ → นักเขียน Nu (คำบอกงาน) → Nu กรรมการ
สูตร2: 3.5 → 3.3 (คำบอกงาน) → 3.5"""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

H = Path(__file__).resolve().parent.parent / "กรรมการส่งทุกคะแนน"  # its fixtures and keep box
R = Path(__file__).resolve().parent.parent / "RYT9_ผ่อน"  # its สูตร2 rules
ONE = Path(__file__).resolve().parent / "ใหม่" / "w4_desk.py"  # the one judge file
OLD3 = H.parent / "กรรมการวน3รอบ"
LIVE2 = H.parent / "กรรมการ2รอบ" / "ใหม่"  # the writers' files, unchanged
NEW = ONE.parent  # the one judge file, also the rules of 1.2 / 1.3
FIX = OLD3 / "ชิ้นทดสอบ"
PACKET = H.parent / "สูตร2_โควตาและเลขกล่อง" / "ชิ้นทดสอบ_packet.json"
CODE = "12860053"
BAD = []
KEPT = []
BASE = json.loads((FIX / "คำตอบกรรมการ_แม่แบบ.json").read_text(encoding="utf-8"))


def check(ok, what):
    print(("  ✔ " if ok else "  ✘ ") + what)
    if not ok:
        BAD.append(what)


def judge_answer(score: int) -> dict:
    """every criterion at one level: 4 = 80 · 3 = 60 · 2 = 40 · 68 = 3 + A1 A5 A6 B1 B2 at 4 (68.4)"""
    a = copy.deepcopy(BASE)
    lv = {80: 4, 60: 3, 40: 2, 68: 3}[score]
    for cid, c in a["record"]["คะแนน"].items():
        c["raw_level"] = lv
        if score == 68 and cid in ("A1", "A5", "A6", "B1", "B2"):
            c["raw_level"] = 4
    a["port"] = "ผ่าน"
    return a


def form(box, rules: Path, port, files, answer, phase="after"):
    root = Path(tempfile.mkdtemp(prefix="w4j2_"))
    rels = []
    for rel, src in files.items():
        f = root / "in" / port / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, f) if isinstance(src, Path) else f.write_text(src, encoding="utf-8")
        rels.append(f"in/{port}/{rel}")
    (root / "_form_job.json").write_text(json.dumps({"box_id": box, "inputs": rels, "attempt": 1}, ensure_ascii=False), encoding="utf-8")
    if answer is not None:
        (root / "_form_answer.json").write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
    p = subprocess.run([sys.executable, str(rules), phase, str(root)], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    out = json.loads((root / ("_form_result.json" if phase == "after" else "_form_before.json")).read_text(encoding="utf-8"))
    out["_root"] = root
    return out


def piece(result):
    root, items, folder = result["_root"], {}, None
    for it in result["files"]:
        name = it["name"]
        if "/" in name:
            folder, name = name.split("/", 1)
        items[name] = (root / it["from"]) if "from" in it else json.dumps(it["json"], ensure_ascii=False) if "json" in it else it["text"]
    if folder:
        items["_data-1.json"] = json.dumps({"folder": folder}, ensure_ascii=False)
    return folder, items


def keeper(files) -> list[str]:
    """box คัดฉบับดีสุดก่อนพัก (new) → the ways it used · KEPT gets the files that came out"""
    root = Path(tempfile.mkdtemp(prefix="w4k2_"))
    for rel, src in files.items():
        f = root / "in" / "p_in" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, f) if isinstance(src, Path) else f.write_text(src, encoding="utf-8")
    for s in ("p_pass", "p_hold"):
        (root / "out" / s).mkdir(parents=True)
    (root / "ports.json").write_text(json.dumps({"inputs": {"รับงานที่จะพัก": "in/p_in"},
                                                 "outputs": {"ปล่อยฉบับดีสุด": "out/p_pass", "พักงาน": "out/p_hold"}},
                                                ensure_ascii=False), encoding="utf-8")
    box = Path(tempfile.mkdtemp(prefix="w4kb_"))  # the box's two files as they sit in the box
    shutil.copyfile(H / "ใหม่" / "keep" / "คัดฉบับดีสุด.py", box / "คัดฉบับดีสุด.py")
    shutil.copyfile(H / "เดิม" / "keep" / "w4_desk_ข้างกล่องคัด.py", box / "w4_desk.py")
    r = subprocess.run([sys.executable, str(box / "คัดฉบับดีสุด.py")], cwd=root, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    KEPT.append(sorted(p.relative_to(root / "out").as_posix() for p in (root / "out").rglob("*") if p.is_file()))
    return [w for w, s in (("ปล่อยฉบับดีสุด", "p_pass"), ("พักงาน", "p_hold")) if any((root / "out" / s).iterdir())]


W4 = NEW / "w4_desk.py"
start = {p.relative_to(FIX / CODE).as_posix(): p for p in (FIX / CODE).rglob("*") if p.is_file()}
start["_data-1.json"] = json.dumps({"folder": CODE})
sys.path.insert(0, str(NEW))
import w4_desk as W  # noqa: E402
import re  # noqa: E402

# the fixture of 30 Nov still names RYT9 and Focus Taiwan/CNA, which the new rules refuse: the loop tests use it
# cleaned, and the refusal itself is tested at the end
RAW = (FIX / CODE / f"{CODE}.md").read_text(encoding="utf-8")
CLEAN = re.sub(r"\s*\[[^\]]*\]\(https://(?:www\.)?(?:ryt9\.com|focustaiwan\.tw)[^)]*\)", "", RAW)
CLEAN = CLEAN.replace("RYT9 รายงานว่า ", "").replace("RYT9 รายงานเมื่อวันที่ 29 พฤศจิกายนว่า ", "เมื่อวันที่ 29 พฤศจิกายน ")
CLEAN = CLEAN.replace("Focus Taiwan ซึ่งเป็นบริการข่าวภาษาอังกฤษของสำนักข่าวกลางไต้หวัน (CNA) รายงานว่า ", "").replace("ที่ RYT9 รายงานในวันถัดมา", "ในวันถัดมา")
CLEAN = CLEAN.replace("- RYT9 รายงานถ้อยแถลงของจีน แต่ไม่มี", "- ถ้อยแถลงของจีนไม่มี")
assert not re.search(r"RYT9|Focus Taiwan|สำนักข่าว|ryt9|focustaiwan", CLEAN), re.findall(r".{0,40}(?:RYT9|Focus Taiwan|สำนักข่าว|ryt9|focustaiwan).{0,40}", CLEAN)
start[f"{CODE}.md"] = CLEAN
NOLINK = re.compile(r"\s*\[[^\]]*\]\(https?://[^)]*\)")

title0, _, rest0 = W.article_body(CLEAN).partition("\n")

LANES = {  # judge box, judge rules, polisher box, polisher rules, words the polisher must hear
    "สายหลัก 1.4 ↔ 1.3": ("b_q4ump70e4", W4, "b_0czvf90e4", W4, "กรรมการส่งกลับมาให้ทำคะแนนเพิ่ม"),
    "Big 1.4 ↔ Big 1.3": ("b_wkp89cgqf", ONE, "b_ieigvzgqf", LIVE2 / "bigdesk" / "w4_desk.py",
                          "จาก 2 (ไฟล์"),
    "Nu กรรมการ ↔ นักเขียน Nu": ("b_nujudge", ONE, "b_2tneb19f1", LIVE2 / "nudesk" / "nu_desk.py",
                                 "รอบที่ 1 จาก 2"),
}


def story(lane, scores):
    jb, jr, pb, pr, _ = LANES[lane]
    steps, items = [], dict(start)
    for n, s in enumerate(scores, 1):
        j = form(jb, jr, "ฉบับเกลา", items, judge_answer(s))
        steps.append(j)
        if j["port"] != "ตกQC":
            break
        _, back = piece(j)
        b = form(pb, pr, "แก้ตามกรรมการ", back, None, "before")
        steps.append(b)
        if lane.startswith("สายหลัก"):
            a = form(pb, pr, "แก้ตามกรรมการ", back, {"port": "ฉบับเกลา", "record": {
                "บทความ": f"{title0} (เขียนใหม่ครั้งที่ {n + 1})\n{rest0}", "ข้อมูลประกอบ": "แก้ตามใบคะแนน", "เหตุผลที่พักงาน": ""}})
            _, items = piece(a)
        else:  # Big 1.3 and Nu's writers answer in their own forms: hand back what the judge sent, with a marked headline
            items = dict(back)
            src = items[f"{CODE}.md"]
            t = src.read_text(encoding="utf-8") if isinstance(src, Path) else src
            items[f"{CODE}.md"] = t.replace(title0, f"{title0} (เขียนใหม่ครั้งที่ {n + 1})", 1)
    return steps



def park_answer():
    a = copy.deepcopy(BASE)
    a["port"] = "พักงาน"
    a["record"]["เหตุผลที่พักงาน"] = "ทดสอบ: บทความนี้อยู่นอกขอบเขตของเกณฑ์ข่าวเศรษฐกิจ ประเมินไม่ได้"
    return a


HELD13 = {"port": "พักงาน", "record": {"บทความ": "", "ข้อมูลประกอบ": "", "เหตุผลที่พักงาน": "ทดสอบ: หลักฐานขัดกันเองในย่อหน้า 3 ตรวจไม่ได้"}}

for lane, (jb, jr, pb, pr, words) in LANES.items():
    print(f"{lane} · 80 → 40: ครั้งแรกได้ 80 ก็ส่งกลับ · ครั้งที่ 2 ได้ 40 → ส่งฉบับครั้งแรก [80] (เหมือนเดิม)")
    st = story(lane, [80, 40])
    check([x.get("port") for x in st[::2]] == ["ตกQC", "ผ่าน"], f"ทางออกของกรรมการ: {[x.get('port') for x in st[::2]]}")
    check(words in st[1]["prompt"], "คนเขียนได้ยินเลข 2")
    check(st[-1]["files"][0]["name"] == f"[80]{CODE}/[80]{CODE}.md" and st[-1]["note"].endswith("ได้ 80"),
          f"ออก {st[-1]['files'][0]['name']} · {st[-1]['note']}")

    print(f"{lane} · 40 → 68: ส่งฉบับที่เขียนใหม่ [68.4] (เหมือนเดิม)")
    st = story(lane, [40, 68])
    check(st[-1]["port"] == "ผ่าน" and st[-1]["files"][0]["name"].startswith("[68.4]")
          and "(เขียนใหม่ครั้งที่ 2)" in st[-1]["files"][0]["text"], f"ออก {st[-1]['files'][0]['name']}")

    print(f"{lane} · 40 → 40: ไม่ถึง 60 ทั้งสองครั้ง → ใหม่: ส่งออก (เท่ากันเอาครั้งหลัง)")
    st = story(lane, [40, 40])
    last = st[-1]
    check([x.get("port") for x in st[::2]] == ["ตกQC", "ผ่าน"], f"ทางออกของกรรมการ: {[x.get('port') for x in st[::2]]}")
    check(last["files"][0]["name"] == f"[40]{CODE}/[40]{CODE}.md" and "(เขียนใหม่ครั้งที่ 2)" in last["files"][0]["text"],
          f"ออกฉบับครั้งที่ 2: {last['files'][0]['name']}")
    check(not any("พักงาน-" in f["name"] for f in last["files"]), "ไม่มีไฟล์พักงานติดไป")
    check(sum("_ผลประเมิน-รอบ" in f["name"] for f in last["files"]) == 2, "ใบคะแนนทั้ง 2 ครั้งติดไป")
    check("ต่ำกว่า 60" in last["note"] and last["values"]["release_score"] == 40.0, f"บันทึก: {last['note']}")
    sheet2 = next(i["text"] for i in last["files"] if "_ผลประเมิน-รอบ2" in i["name"])
    check("ยังไม่ถึง 60" in sheet2, "ใบคะแนนยังบอกว่ายังไม่ถึง 60")

    print(f"{lane} · กรรมการบอกว่าประเมินไม่ได้ (นอกขอบเขต) ครั้งแรก → ยังพักงาน (ไม่ใช่เรื่องคะแนน)")
    j = form(jb, jr, "ฉบับเกลา", dict(start), park_answer())
    check(j["port"] == "พักงาน", f"ทางออก {j['port']}")
    check(keeper(piece(j)[1]) == ["พักงาน"], "กล่องคัดฉบับดีสุด: ยังไม่เคยมีคะแนน → พักต่อ")

print("สายหลัก · ได้ 40 แล้ว 1.3 พักกลางทาง → กล่องคัดฉบับดีสุดใหม่ปล่อย [40]")
j = form("b_q4ump70e4", W4, "ฉบับเกลา", dict(start), judge_answer(40))
h = form("b_0czvf90e4", W4, "แก้ตามกรรมการ", piece(j)[1], HELD13)
check(keeper(piece(h)[1]) == ["ปล่อยฉบับดีสุด"], "กล่องคัดฉบับดีสุด: ปล่อยฉบับ 40")
check(f"p_pass/[40]{CODE}/[40]{CODE}.md" in KEPT[-1] and f"p_pass/[40]{CODE}/_ปล่อยก่อนพัก-{CODE}.md" in KEPT[-1], f"ไฟล์ที่ออก: {KEPT[-1][:4]}")
print("สายหลัก · ได้ 80 แล้ว 1.3 พักกลางทาง → ปล่อย [80] (เหมือนเดิม)")
j = form("b_q4ump70e4", W4, "ฉบับเกลา", dict(start), judge_answer(80))
h = form("b_0czvf90e4", W4, "แก้ตามกรรมการ", piece(j)[1], HELD13)
check(keeper(piece(h)[1]) == ["ปล่อยฉบับดีสุด"] and f"p_pass/[80]{CODE}/[80]{CODE}.md" in KEPT[-1], "กล่องคัดฉบับดีสุด: ปล่อยฉบับ 80")
print("งานที่ยังไม่เคยผ่านกรรมการ เข้ากล่องคัดฉบับดีสุด → พักต่อ")
check(keeper(dict(start)) == ["พักงาน"], "พักงานเหมือนเดิม")

# ------------------------------------------------------------------ สูตร2 3.5 ↔ 3.3
INTERN = R / "ใหม่" / "intern" / "intern_desk_w4.py"
d0 = json.loads(PACKET.read_text(encoding="utf-8"))
d0 = {**d0, "history": d0["history"][:next(i for i, x in enumerate(d0["history"]) if str(x.get("step")) == "6.4")]}
R63 = next(x for x in reversed(d0["history"]) if str(x.get("step")) == "6.3" and x.get("status") == "PASS")
R62 = next(x for x in reversed(d0["history"]) if str(x.get("step")) == "6.2" and x.get("status") == "PASS")
SID = f"{d0['w4']['code']}-s2"


def s2_story(scores):
    steps, d = [], d0
    for n, s in enumerate(scores, 1):
        j = form("b_w4judge2", W4, "แฟ้มสูตร2", {"packet.json": json.dumps(d, ensure_ascii=False)}, judge_answer(s))
        steps.append(j)
        if j["port"] != "ตกQC":
            break
        d = j["files"][0]["json"]
        steps.append(form("s5_2", INTERN, "รับแฟ้ม", {"packet.json": json.dumps(d, ensure_ascii=False)}, None, "before"))
        r62, r63 = copy.deepcopy(R62), copy.deepcopy(R63)
        r62["rows"][0]["headline"] += f" (เขียนใหม่ครั้งที่ {n + 1})"
        r63["rows"][0]["accepted_story"]["headline"] += f" (เขียนใหม่ครั้งที่ {n + 1})"
        d = {**d, "history": [*d["history"], r62, r63]}
    return steps



print("สูตร2 · 80 → 40 → ส่งฉบับครั้งแรก [80] (เหมือนเดิม)")
st = s2_story([80, 40])
check([x.get("port") for x in st[::2]] == ["ตกQC", "ผ่าน"] and st[-1]["files"][0]["name"] == f"[80]{SID}/[80]{SID}.md", st[-1]["files"][0]["name"])
print("สูตร2 · 40 → 40 → ใหม่: ส่งออกฉบับครั้งที่ 2 [40]")
st = s2_story([40, 40])
last = st[-1]
check([x.get("port") for x in st[::2]] == ["ตกQC", "ผ่าน"], f"ทางออก 3.5: {[x.get('port') for x in st[::2]]}")
check(last["files"][0]["name"] == f"[40]{SID}/[40]{SID}.md" and "(เขียนใหม่ครั้งที่ 2)" in last["files"][0]["text"], last["files"][0]["name"])
hist = last["files"][-1]["json"]["history"]
check([x["status"] for x in hist if str(x.get("step")) == "6.4"] == ["REWORK", "PASS"] and hist[-1]["rows"][0].get("chosen_round") == 2,
      "แฟ้มสูตร2 บันทึก 6.4 REWORK แล้ว PASS เลือกรอบ 2")
print("สูตร2 · ได้ 40 แล้ว 3.3 พักกลางทาง → กล่องคัดฉบับดีสุดปล่อย [40]")
j = form("b_w4judge2", W4, "แฟ้มสูตร2", {"packet.json": json.dumps(d0, ensure_ascii=False)}, judge_answer(40))
check(keeper({"packet.json": json.dumps(j["files"][0]["json"], ensure_ascii=False)}) == ["ปล่อยฉบับดีสุด"]
      and f"p_pass/[40]{SID}/[40]{SID}.md" in KEPT[-1], "ปล่อยฉบับ 40")

print("กติกาใหม่เรื่องสำนักข่าว (คุณTop 1 ธ.ค. 2569 เย็น)")
j = form("b_q4ump70e4", W4, "ฉบับเกลา", dict(start), judge_answer(40))
back = piece(j)[1]


def polish(items, body):
    return form("b_0czvf90e4", W4, "แก้ตามกรรมการ", items, {"port": "ฉบับเกลา", "record": {
        "บทความ": body, "ข้อมูลประกอบ": "ทดสอบ: แก้ตามใบคะแนนรอบที่ 1", "เหตุผลที่พักงาน": ""}})


h = polish(back, W.article_body(RAW))
check("error" in h and "ลิงก์ของสำนักข่าว" in h["error"] and "เอ่ยถึงสำนักข่าว" in h["error"],
      f"1.3 ตีกลับบทความที่เอ่ยชื่อและลิงก์สื่อ: {h.get('error', '')[:150]}")
h = polish(back, NOLINK.sub("", W.article_body(CLEAN)))
check("error" in h and "ไม่มีลิงก์แหล่งสาธารณะ" in h["error"], "หลักฐานมีเอกสารที่ไม่ใช่เว็บข่าว แต่บทความไม่มีลิงก์เลย → ตีกลับ")
h = polish(back, W.article_body(CLEAN))
check(h.get("port") == "ฉบับเกลา", f"ฉบับที่ไม่เอ่ยสื่อและมีลิงก์เอกสารราชการ → ผ่าน: {h.get('port') or h.get('error', '')[:150]}")
gov = re.compile(r"https?://(?!(?:www\.)?(?:ryt9\.com|focustaiwan\.tw))[^\s)\]\"'<>|]+")
text_of = lambda v: v.read_text(encoding="utf-8") if isinstance(v, Path) else v  # noqa: E731
only_news = {k: (gov.sub("", text_of(v)) if k.endswith((".md", ".json", ".txt")) else v) for k, v in back.items()}
left = [u for k, v in only_news.items() if k.endswith((".md", ".json", ".txt")) for u in W.URL.findall(v) if not W.news_site(u)]
check(not left, f"ชิ้นทดสอบที่หลักฐานมีแต่เว็บข่าว {left[:2]}")
h = polish(only_news, NOLINK.sub("", W.article_body(CLEAN)))
check(h.get("port") == "ฉบับเกลา", f"หลักฐานมีแต่เว็บข่าว บทความไม่มีลิงก์ → ผ่าน: {h.get('port') or h.get('error', '')[:150]}")
art = W.s2_article(d0)
srcs = art[art.find("**แหล่งที่ตรวจ**"):]  # the story itself is the fixture's of 30 Nov: only the list the rules write is checked
check("**แหล่งที่ตรวจ**" in art and not re.search(r"ryt9|focustaiwan|RYT9|Focus Taiwan|อินโฟเควสท์", srcs) and "mnd.gov.tw" in srcs,
      "สูตร2: แหล่งที่ตรวจท้ายข่าวมีเอกสารราชการ ไม่มีสำนักข่าว · " + srcs[:220].replace("\n", " | "))

print("\nไม่ผ่าน", len(BAD), "ข้อ" + (": " + " · ".join(BAD) if BAD else ""))
sys.exit(1 if BAD else 0)
