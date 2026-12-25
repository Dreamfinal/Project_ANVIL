"""เทสต์ชุด E แบบไม่เรียก AI ไม่แตะ Server (อ่านไฟล์ในเครื่องอย่างเดียว)

ทำอะไร
1. สร้าง zip แบบที่กล่อง 📋 รวมโจทย์ จะทำ ให้ข่าวจริง 2 ข่าว (12860189 · 12860144 แพ็กแบบทีม) ด้วยโจทย์ v2 + ตัวอย่าง
   - ทำเองตามโค้ด server/anvil/chatbox.py (make_zip · team_head) และเทียบกับฟังก์ชันจริงของ chatbox
     (เรียกในเครื่องนี้ โดยแทนที่ตัวอ่านคลังไฟล์ด้วยตัวอ่านไฟล์ในโฟลเดอร์นี้ ไม่ต่อฐานข้อมูล) ต้องได้ zip ตรงกันทุกไบต์
   - ทำข้อความที่กล่อง 🔌 API จะส่ง (chatbox.prompt) แล้วดูว่ายาวไม่เกิน PROMPT_MAX
2. ดูว่าโจทย์นักเขียนพูดถึงหัวข้อทุกหัวข้อของไฟล์ขาเข้า: แบบ v2 (จาก work/v2/สัญญาไฟล์.md) และแบบทีม (จากไฟล์จริง 2 ข่าว)
3. ดูว่าโจทย์และตัวอย่างไม่มีชื่อสำนักข่าว
4. ดูรูปแบบตัวอย่าง: หัวข้อครบตามลำดับ · ร่างมีส่วนข้อที่ไม่ได้ใช้ ฉบับเกลาไม่มี · ฉบับเกลาไม่มีตัวเลขที่ร่างไม่มี และไม่ยาวกว่าร่าง
   · ตัวเลขทุกตัวในตัวอย่างมีอยู่ในแพ็กจริงของข่าวนั้น (ไม่แต่งตัวเลข)
5. ดูว่าคำตอบที่วางกลับ (chatbox.answer_file) เฝ้า 5 อ่านได้ (w5_desk.the_article / story_of / article_units)

รัน: cd work/v2/E_นักเขียนGPT/ทดสอบ && PYTHONIOENCODING=utf-8 ../../../../server/.venv/Scripts/python.exe ทดสอบ_zip.py
ผล: ผล/<รหัส>.zip · ผล/โจทย์API-<รหัส>.txt · ผล/ผลทดสอบ.txt
"""
import hashlib
import importlib.util
import io
import json
import re
import sys
import types
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parent
ROOT = E.parent.parent.parent  # ANVIL/
NEW = E / "ใหม่"
EX = NEW / "ตัวอย่าง"
OUT = HERE / "ผล"
STORIES = ["12860189", "12860144"]
CONTRACT = ROOT / "work" / "v2" / "สัญญาไฟล์.md"
CHATBOX = ROOT / "server" / "anvil" / "chatbox.py"
W5 = ROOT / "work" / "เฝ้า5" / "สายเดียว_3ธค" / "ใหม่" / "w5_desk.py"
sys.path.insert(0, str(HERE))
from สร้างกล่อง import POLISH_EXAMPLES, POLISH_PROMPT, WRITER_EXAMPLES, WRITER_PROMPT  # noqa: E402

UNUSED_HEAD = "## ข้อที่ไม่ได้ใช้ (ส่วนนี้นักเกลาตัดออก)"
OUTLETS = ["ryt9", "อินโฟเควสท์", "infoquest", "reuters", "รอยเตอร์", "bloomberg", "บลูมเบิร์ก", "cnbc", "thai pbs",
           "ไทยพีบีเอส", "นิกเคอิ", "nikkei asia", "financial times", "wall street journal", "ประชาชาติ", "กรุงเทพธุรกิจ",
           "ข่าวหุ้น", "ทันหุ้น", "mgr online", "the standard", "efinance", "bangkok post", "the nation", "xinhua", "ซินหัว"]
DODGES = ["สื่อรายงานว่า", "มีรายงานว่า", "ตามรายงานข่าว"]  # โจทย์เขียนคำพวกนี้ไว้ในข้อห้าม จึงเช็กเฉพาะตัวอย่าง

results: list[tuple[bool, str]] = []


def check(ok: bool, what: str) -> bool:
    results.append((bool(ok), what))
    return bool(ok)


def const(name: str) -> int:
    """a number constant of chatbox.py, read from its source (this test never hard-codes the Server's limits)"""
    m = re.search(rf"^{name}\s*=\s*([0-9_]+)", CHATBOX.read_text(encoding="utf-8"), re.M)
    return int(m.group(1).replace("_", ""))


PROMPT_MAX, FILE_MAX, ZIP_MAX = const("PROMPT_MAX"), const("FILE_MAX"), const("ZIP_MAX")
TEXT_EXT = (".md", ".txt", ".json", ".csv", ".tsv", ".html", ".htm", ".xml", ".yaml", ".yml")  # = chatbox.TEXT_EXT (เช็กข้างล่าง)


# ---- ของเข้า: ชิ้นงานจริง (ชื่อไฟล์ + ไบต์ ตามที่เก็บในคลัง) ------------------------------------------------------
def story_piece(sid: str) -> dict:
    man = json.loads((HERE / "ข่าวจริง" / f"_ชิ้น-{sid}.json").read_text(encoding="utf-8"))
    blobs = {}
    for it in man["items"]:
        b = (HERE / "ข่าวจริง" / sid / it["name"]).read_bytes()
        assert hashlib.sha256(b).hexdigest() == it["sha256"], it["name"]
        blobs[it["sha256"]] = b
    return {"items": man["items"], "data": {"folder": sid}, "trace": man["trace"]}, blobs


def example_refs(names: list[str]) -> tuple[list[dict], dict]:
    refs, blobs = [], {}
    for n in names:
        b = (EX / n).read_bytes()
        h = hashlib.sha256(b).hexdigest()
        refs.append({"name": n, "sha256": h, "size": len(b)})
        blobs[h] = b
    return refs, blobs


# ---- ทำเองตาม chatbox.py ----------------------------------------------------------------------------------------
def my_zip(head: list[tuple[str, bytes]], pkts: list[dict], blobs: dict) -> bytes:
    """= chatbox.make_zip: head first, then every file of the pieces under its own name, byte for byte, fixed dates"""
    entries = list(head)
    for p in pkts:
        for it in p.get("items") or []:
            name = str(it.get("name") or "").replace("\\", "/").lstrip("/") or "ไฟล์"
            entries.append((name, blobs[it["sha256"]]))
    assert sum(len(d) for _, d in entries) <= ZIP_MAX
    seen, buf = set(), io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries:
            stem, dot, ext = name.rpartition(".") if "." in name.rsplit("/", 1)[-1] else (name, "", "")
            n, i = name, 1
            while n.lower() in seen:
                i += 1
                n = f"{stem} ({i}){dot}{ext}"
            seen.add(n.lower())
            z.writestr(zipfile.ZipInfo(n, date_time=(2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def my_prompt(team: str, refs: list[dict], pkts: list[dict], blobs: dict) -> str:
    """= chatbox.prompt: the gate's text, the md/txt examples, then every text file with its name"""
    text = team.strip()
    shown = [f"=== ตัวอย่าง: {r['name']} ===\n{blobs[r['sha256']].decode('utf-8-sig', 'replace').strip()}\n"
             for r in refs if r["name"].lower().endswith((".md", ".txt"))]
    if shown:
        text += f"\n\n---\n\n# ตัวอย่าง ({len(shown)} ไฟล์)\n\n" + "\n".join(shown)
    parts, left = [], []
    for p in pkts:
        for it in p["items"]:
            name = it["name"]
            if not name.lower().endswith(TEXT_EXT):
                left.append(f"{name} (ไม่ใช่ไฟล์ข้อความ)")
                continue
            if int(it.get("size") or 0) > FILE_MAX:
                left.append(f"{name} (ใหญ่เกิน {FILE_MAX // 1000} KB)")
                continue
            parts.append(f"=== ไฟล์: {name} ===\n{blobs[it['sha256']].decode('utf-8-sig').strip()}\n")
    text += f"\n\n---\n\n# ของที่ได้รับ ({len(parts)} ไฟล์)\n\n" + "\n".join(parts)
    if left:
        text += "\n(ไฟล์ที่ไม่ได้แนบ: " + " · ".join(left) + ")\n"
    return text


# ---- ฟังก์ชันจริงของ chatbox (แทนที่แค่ตัวอ่านคลัง ไม่ต่อฐานข้อมูล) ---------------------------------------------------
def real_chatbox(blobs: dict):
    """import server/anvil/chatbox.py as it is; its blobs.read reads from `blobs` here · None if it cannot be imported"""
    sys.path.insert(0, str(ROOT / "server"))
    try:
        from anvil import chatbox  # noqa: PLC0415
    except Exception as e:  # noqa: BLE001 - the test goes on with its own copy and says so
        check(False, f"import server/anvil/chatbox.py ไม่ได้ ({e!r}) · ใช้ตัวที่ทำเองอย่างเดียว")
        return None
    fake = types.SimpleNamespace(Missing=KeyError, read=lambda f, sha: blobs[sha])
    chatbox.blobs = fake
    return chatbox


def run_story(sid: str, report: list[str]) -> None:
    piece, blobs = story_piece(sid)
    team = WRITER_PROMPT.read_text(encoding="utf-8")
    refs, exb = example_refs(WRITER_EXAMPLES)
    blobs = {**blobs, **exb}
    head = [("โจทย์.md", team.encode("utf-8"))] + [(f"ตัวอย่าง/{r['name']}", exb[r["sha256"]]) for r in refs]
    zb = my_zip(head, [piece], blobs)
    text = my_prompt(team, refs, [piece], blobs)

    cb = real_chatbox(blobs)
    if cb is not None:
        check(tuple(cb.TEXT_EXT) == TEXT_EXT, "TEXT_EXT ในเทสต์ตรงกับ chatbox.py")
        cfg = {"text": team, "examples": refs}
        cb._team_gate = lambda f, job: cfg
        cb._packets = lambda f, job: [piece]
        real_zip = cb.make_zip(None, [piece], cb.team_head(None, {}))
        check(real_zip == zb, f"{sid}: zip ที่ทำเอง ตรงกับ chatbox.make_zip ทุกไบต์ ({len(zb):,} ไบต์)")
        real_text, story = cb.prompt(None, {"trace": piece["trace"]})
        check(real_text == text, f"{sid}: ข้อความ API ที่ทำเอง ตรงกับ chatbox.prompt ทุกตัวอักษร")
        check(story == sid, f"{sid}: chatbox.story_of ได้รหัสข่าว {story}")

    OUT.mkdir(exist_ok=True)
    (OUT / f"{sid}.zip").write_bytes(zb)
    (OUT / f"โจทย์API-{sid}.txt").write_text(text, encoding="utf-8")

    with zipfile.ZipFile(io.BytesIO(zb)) as z:
        names = z.namelist()
        check(names[0] == "โจทย์.md" and z.read("โจทย์.md") == team.encode("utf-8"), f"{sid}: โจทย์.md อยู่ไฟล์แรก ตรงทุกไบต์")
        check(names[1:1 + len(refs)] == [f"ตัวอย่าง/{r['name']}" for r in refs], f"{sid}: ตัวอย่าง {len(refs)} ไฟล์ตามมา")
        same = all(hashlib.sha256(z.read(it["name"])).hexdigest() == it["sha256"] for it in piece["items"])
        check(same and len(names) == 1 + len(refs) + len(piece["items"]), f"{sid}: ไฟล์ข่าว {len(piece['items'])} ไฟล์ ครบ ตรงทุกไบต์")
    size = len(text.encode("utf-8"))
    check(size <= PROMPT_MAX, f"{sid}: ข้อความ API ยาว {size:,} ไบต์ ไม่เกิน PROMPT_MAX {PROMPT_MAX:,} (เหลือ {PROMPT_MAX - size:,})")
    report.append(f"- {sid}: zip {len(zb):,} ไบต์ · {len(names)} ไฟล์ · ข้อความ API {size:,} ไบต์ "
                  f"(โจทย์ {len(team.encode('utf-8')):,} · ตัวอย่าง {sum(r['size'] for r in refs):,})")


# ---- หัวข้อของไฟล์ขาเข้า -------------------------------------------------------------------------------------------
def contract_headings() -> list[str]:
    """every ## heading of the v2 files the writer reads (ใบงาน v3 · ผลเจาะ v2 · ผลคัดหลักฐาน v2), from the contract"""
    text = CONTRACT.read_text(encoding="utf-8")
    heads = []
    for block in re.findall(r"^```[a-z]*\n(.*?)^```", text, re.S | re.M):
        if not re.search(r"^# (ใบงานตั้งประเด็น v3|ผลเจาะ v2|ผลคัดหลักฐาน v2)", block, re.M):
            continue
        heads.append(re.match(r"^# (.+?) —", block).group(1))
        for line in block.splitlines():
            m = re.match(r"^(##+ .+?)(?:\s{2,}\(.*\))?\s*$", line)
            if m:
                heads.append(m.group(1).strip())
    return heads


CONTRACT_WORDS = ["ผู้อ่านเป้าหมาย", "_คัดข่าว-", "_หลักฐาน-", "_แก่นข่าว-", "แก่น", "เปลี่ยนอะไร", "ให้ใคร", "ส่วนประกอบ",
                  "ผิดจากที่คาด", "งดตอบ", "เกินคาด", "ต่ำกว่าคาด", "ตามคาด", "ใครคาด", "คาดอะไร",
                  "รวมผลกิ่ง-", "ข้อเท็จจริงใหม่ที่ตรวจแล้ว", "รอดูเมื่อถึงวัน", "ช่องว่างที่ห้ามเขียนเกิน",
                  "ราคา-", "ผลกิ่ง-", "ผลตรวจตัวเลข-", "`ตรง`", "`ไม่ตรง`", "`ตรวจไม่ได้`", "ค่าที่ถูก", "ต้นฉบับ/",
                  "ใบแก่นข่าว-", "`T`", "`R`", "`P`", "`B<กิ่ง>-<n>`", "ถ้อยคำที่ใช้ได้"]


def team_headings() -> list[str]:
    """every ## / ### heading of the team's files in the 2 real packs (ข้อมูลดิบ and ข้อเสนอเดิม are not headings the
    writer is told about: the news file's own ## เนื้อข่าว is)"""
    heads = set()
    for sid in STORIES:
        for kind in ("ใบงาน", "ผลเจาะ", "ผลตรวจตัวเลข", "ผลคัดหลักฐาน"):
            for line in (HERE / "ข่าวจริง" / sid / f"{kind}-{sid}.md").read_text(encoding="utf-8").splitlines():
                m = re.match(r"^(##+) (\D.*?)\s*$", line)
                if m and not re.match(r"^\d", m.group(2)) and len(m.group(1)) <= 3:
                    heads.add(f"{m.group(1)} {m.group(2)}")
    # ### หัวข้อย่อยในผลเจาะเป็นของแต่ละข่าว (เช่น ### กระแสเงินทุนแยกตามอุตสาหกรรม) ไม่ใช่หัวข้อของแบบฟอร์ม
    return sorted(h for h in heads if h.startswith("## ") or h in ("### ผ่าน", "### ใช้โดยมีเงื่อนไข", "### ยังไม่ยืนยัน"))


def check_headings() -> None:
    prompt = WRITER_PROMPT.read_text(encoding="utf-8")
    heads = contract_headings()
    check(len(heads) >= 26, f"อ่านหัวข้อ v2 จากสัญญาไฟล์ได้ {len(heads)} หัวข้อ (ใบงาน v3 · ผลเจาะ v2 · ผลคัดหลักฐาน v2)")
    for h in heads:
        check(h in prompt, f"โจทย์นักเขียนพูดถึงหัวข้อ v2: {h}")  # ตรงทั้งเครื่องหมาย ## และชื่อหัวข้อ
    for w in CONTRACT_WORDS:
        check(w in prompt, f"โจทย์นักเขียนพูดถึงช่อง/คำของสัญญา v2: {w}")
    for h in team_headings():
        check(h in prompt, f"โจทย์นักเขียนพูดถึงหัวข้อแบบทีม: {h}")
    check("## เนื้อข่าว" in prompt, "โจทย์นักเขียนชี้ส่วน ## เนื้อข่าว ของไฟล์ข่าวต้นทาง")
    for sid in STORIES:  # หัวข้อที่โจทย์บอกให้ใช้ ต้องมีอยู่จริงในแพ็กแบบทีม
        pick = (HERE / "ข่าวจริง" / sid / f"ผลคัดหลักฐาน-{sid}.md").read_text(encoding="utf-8")
        check(pick.startswith("# ผลคัดหลักฐาน —") and "## ข้ออ้างและสถานะ" in pick, f"{sid}: แพ็กแบบทีม แยกได้ตามกติกาข้อ 1ก ของโจทย์")


# ---- ชื่อสำนักข่าว -----------------------------------------------------------------------------------------------------
def check_outlets() -> None:
    for p in [WRITER_PROMPT, POLISH_PROMPT] + sorted(EX.glob("*.md")):
        low = p.read_text(encoding="utf-8").lower()
        hit = [o for o in OUTLETS + (DODGES if p.parent == EX else []) if o in low]
        check(not hit, f"ไม่มีชื่อสำนักข่าว{'และคำเลี่ยง' if p.parent == EX else ''}ใน {p.name}" + (f" (เจอ {hit})" if hit else ""))


# ---- รูปแบบตัวอย่าง -----------------------------------------------------------------------------------------------------
NUM = re.compile(r"\d+(?:[.,]\d+)*")
# ตัวเลขในตัวอย่างที่ไม่ได้เขียนแบบเดียวกับแพ็ก (แต่ละตัวบอกเหตุผล)
SAME_AS = {
    "12860189": {"10": "อธิบายหน่วย crore (ศัพท์เทคนิค ตามโจทย์ข้อ 8 ของทีม: ต้องอธิบายศัพท์)",
                 "2569": "ปี พ.ศ. ของ 2026 ในแพ็ก", "2568": "ปี พ.ศ. ของ 2025 ในผลตรวจตัวเลข"},
    "12860144": {"1,000": "แพ็กเขียน 1 พันล้านบาท"},
}


def body_of(path: Path) -> str:
    """the article without the example's label line"""
    text = path.read_text(encoding="utf-8")
    check(text.startswith("> ไฟล์ตัวอย่าง:"), f"{path.name}: บรรทัดแรกเป็นป้ายบอกว่าเป็นตัวอย่าง")
    return text.split("\n", 1)[1].lstrip("\n")


def shape(name: str, text: str, draft: bool) -> None:
    lines = text.splitlines()
    heads = [x for x in lines if x.startswith("#")]
    check(len([x for x in heads if re.match(r"^# \S", x)]) == 1 and heads[0].startswith("# "), f"{name}: พาดหัว # หนึ่งบรรทัด อยู่บนสุด")
    check(not heads[0].rstrip().endswith("?"), f"{name}: พาดหัวไม่ลงท้ายด้วยคำถาม")
    h2 = [x for x in heads if x.startswith("## ")]
    want_tail = ["## สรุป", "## แหล่งอ้างอิง"] + ([UNUSED_HEAD] if draft else [])
    check(h2[0] == "## ประเด็นสำคัญ" and h2[-len(want_tail):] == want_tail and len(h2) >= 3 + len(want_tail),
          f"{name}: หัวข้อตามลำดับ ประเด็นสำคัญ → เนื้อข่าว ≥3 → สรุป → แหล่งอ้างอิง" + (" → ข้อที่ไม่ได้ใช้" if draft else ""))
    lead = text.split("\n## ประเด็นสำคัญ", 1)[0].split("\n", 1)[1].strip()
    check(lead and not lead.startswith("#"), f"{name}: มีลีดใต้พาดหัว")
    kp = text.split("## ประเด็นสำคัญ", 1)[1].split("\n## ", 1)[0]
    n_kp = len(re.findall(r"^- ", kp, re.M))
    check(2 <= n_kp <= 3, f"{name}: ประเด็นสำคัญ {n_kp} ข้อ (2–3)")
    refs = text.split("## แหล่งอ้างอิง", 1)[1].split("\n## ", 1)[0]
    links = re.findall(r"^- \[[^\]]+\]\((https?://[^)\s]+)\)$", refs, re.M)
    check(links and len(links) == len(re.findall(r"^- ", refs, re.M)), f"{name}: แหล่งอ้างอิง {len(links)} ลิงก์ แบบ [ข้อความ](URL)")


def numbers(text: str) -> list[str]:
    return [n for n in NUM.findall(text) if n not in {"1", "2", "3", "4", "5"}]


def check_examples() -> None:
    packs = {}
    for sid in STORIES:
        packs[sid] = "\n".join((HERE / "ข่าวจริง" / sid / it["name"]).read_text(encoding="utf-8")
                               for it in json.loads((HERE / "ข่าวจริง" / f"_ชิ้น-{sid}.json").read_text(encoding="utf-8"))["items"])
    drafts = {n: body_of(EX / n) for n in sorted(set(WRITER_EXAMPLES + POLISH_EXAMPLES))}
    for name, text in drafts.items():
        draft = "เกลา" not in name
        shape(name, text, draft)
        sid = re.search(r"(\d{8})", name).group(1)
        flat = packs[sid].replace(",", "")
        odd = []
        for n in numbers(text.split(UNUSED_HEAD)[0].split("## แหล่งอ้างอิง")[0]):
            if n.replace(",", "") in flat or n in SAME_AS[sid]:
                continue
            if re.fullmatch(r"25[67]\d", n) and (str(int(n) - 543) in flat or f"ปี {n[2:]}" in packs[sid] or f"/{n[2:]}" in packs[sid]):
                continue  # ปี พ.ศ. เต็ม ของ "ปี 70" "2/70" หรือ ค.ศ. ในแพ็ก
            odd.append(n)
        check(not odd, f"{name}: ตัวเลขทุกตัวมีในแพ็กจริงของข่าว {sid}" + (f" (ไม่พบ {odd})" if odd else ""))
        for url in re.findall(r"\((https?://[^)\s]+)\)", text):
            check(url in packs[sid], f"{name}: ลิงก์มีในแพ็กจริง {url[:70]}")
        if draft:
            tail = text.split(UNUSED_HEAD, 1)[1]
            check(re.findall(r"^- .+ — .+$", tail, re.M), f"{name}: ส่วนข้อที่ไม่ได้ใช้ มีบรรทัด 'ข้อ — เหตุผล'")
    d = drafts["ตัวอย่างร่าง-FORTH-12860144.md"]
    p = drafts["ตัวอย่างเกลา-FORTH-12860144-ฉบับเกลา.md"]
    d_body = d.split(UNUSED_HEAD)[0]
    check(UNUSED_HEAD not in p, "ฉบับเกลา: ตัดส่วนข้อที่ไม่ได้ใช้ออกแล้ว")
    extra = sorted(set(numbers(p)) - set(numbers(d_body)))
    check(not extra, "ฉบับเกลา: ไม่มีตัวเลขที่ร่างไม่มี" + (f" (เกิน {extra})" if extra else ""))
    lost = sorted(set(numbers(d_body)) - set(numbers(p)))
    check(not lost, "ฉบับเกลา: ตัวเลขของร่างอยู่ครบ (ไม่ตัดแกนข่าว)" + (f" (หาย {lost})" if lost else ""))
    letters = lambda s: len(re.sub(r"\s|[#*\-|>]", "", s))  # noqa: E731
    check(letters(p) <= letters(d_body), f"ฉบับเกลา: ไม่ยาวกว่าร่าง ({letters(p):,} ≤ {letters(d_body):,} ตัวอักษร)")


# ---- เฝ้า 5 อ่านคำตอบได้ --------------------------------------------------------------------------------------------
def check_w5(report: list[str]) -> None:
    spec = importlib.util.spec_from_file_location("w5_desk_test", W5)
    w5 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(w5)
    sys.path.insert(0, str(ROOT / "server"))
    from anvil.chatbox import ANSWER_DIR, answer_file  # noqa: PLC0415
    for name in WRITER_EXAMPLES + ["ตัวอย่างเกลา-FORTH-12860144-ฉบับเกลา.md"]:
        sid = re.search(r"(\d{8})", name).group(1)
        fname, text = answer_file(sid, body_of(EX / name))
        check(fname == f"{ANSWER_DIR}/{sid}.md", f"{name}: คำตอบเก็บเป็น {fname}")
        p = "/" + fname
        check(p.lower().endswith(".md") and "/บทความ/" in p and not Path(fname).name.startswith("_"),
              f"{name}: w5_desk.the_article หยิบไฟล์นี้ได้")
        check(w5.story_of(fname, text) == sid, f"{name}: w5_desk.story_of ได้รหัส {sid}")
        art = w5.article_units(text)
        check(art["title"] and len([u for u in art["units"] if u["id"]]) >= 10,
              f"{name}: w5_desk.article_units ได้พาดหัวและ {len(art['units'])} ชิ้นให้แปล")
        check(w5.news_chars(text) >= w5.NEWS_MIN, f"{name}: เนื้อข่าว {w5.news_chars(text):,} ตัวอักษร ไม่ถูกนับเป็นบทความว่าง")
        report.append(f"- {name}: เนื้อข่าว {w5.news_chars(text):,} ตัวอักษร (ไม่นับช่องว่าง) · {len(art['units'])} ชิ้น")


def main() -> int:
    report = ["# ผลทดสอบชุด E (ไม่เรียก AI)", "", f"PROMPT_MAX {PROMPT_MAX:,} · FILE_MAX {FILE_MAX:,} · ZIP_MAX {ZIP_MAX:,} (อ่านจาก chatbox.py)", ""]
    for sid in STORIES:
        run_story(sid, report)
    check_headings()
    check_outlets()
    check_examples()
    check_w5(report)
    bad = [w for ok, w in results if not ok]
    report += ["", f"ผ่าน {len(results) - len(bad)} / {len(results)} ข้อ", ""]
    report += [("✓ " if ok else "✗ ") + w for ok, w in results]
    OUT.mkdir(exist_ok=True)
    (OUT / "ผลทดสอบ.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report[:12 + len(STORIES) + 3]))
    for w in bad:
        print("✗", w)
    print(f"ผ่าน {len(results) - len(bad)} / {len(results)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
