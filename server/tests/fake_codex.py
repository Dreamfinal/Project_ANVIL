"""Stand-in for `codex exec` used by the tests: reads the prompt from stdin and writes one file.

It answers like a well-behaved agent: if the prompt contains the word FAIL it writes to the
second output port (e.g. "ไม่ผ่าน"), otherwise to the first one, echoing what it read.
When the box has AGENTS.md, the whole prompt is copied into the answer so tests can check it.
When the prompt says RUN_TOOL, it runs every script in เครื่องมือ/ and copies what they print.
It writes the AGENTS.md read receipt it is asked for: correctly, or wrong when AGENTS.md says
WRONG_RECEIPT, or not at all with NO_RECEIPT. A read test ("ทดสอบอ่าน") gets a heading summary.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

args = sys.argv[1:]
if args[:2] == ["features", "list"]:  # like `codex features list` (0.167): the worker asks which switches exist
    for name in ("apps", "goals", "hooks", "image_generation", "multi_agent", "plugins", "shell_tool"):
        sys.stdout.write(f"{name:<40} stable             true\n")
    sys.exit(0)
if args[:1] == ["sandbox"]:  # like `codex sandbox -c … -- cmd /c exit 0` (item 210): the worker readies the folder
    import os as _os
    Path("_sandbox_ready.txt").write_text(" ".join(args) + "\nTEMP=" + _os.environ.get("TEMP", ""), encoding="utf-8")
    sys.exit(0)
work = Path(args[args.index("-C") + 1])
# like the real Codex: the session id near the start of its output (pictures go to generated_images/<id>/)
import os
import uuid
session = str(uuid.uuid4())
JSON = "--json" in args  # `codex exec --json` (phase 7 item 224, a form box with 🌐): events only, no text header
if not JSON:
    sys.stdout.write(f"session id: {session}\n")
    sys.stdout.flush()
prompt = sys.stdin.buffer.read().decode("utf-8")
if "MODEL_REFUSED" in prompt:  # like Codex on a ChatGPT account that may not use the model (10 Nov 2026)
    sys.stdout.write("warning: Model metadata for `gpt-6-luna` not found.\n"
                     'ERROR: {"type":"error","status":400,"error":{"type":"invalid_request_error","message":"The '
                     "'gpt-6-luna' model is not supported when using Codex with a ChatGPT account.\",\"code\":\"model_not_found\"}}\n")
    sys.exit(1)
if "PROGRESS" in prompt:  # like the real Codex while it works: its header, a search, a command, slowly
    import time
    sys.stdout.write("--------\nmodel: gpt-fake-luna\nprovider: openai\nreasoning effort: high\n--------\n")
    sys.stdout.write("web search: ข่าวน้ำท่วม\n")
    sys.stdout.flush()
    time.sleep(3)
    sys.stdout.write("exec\n\"powershell\" -Command Get-ChildItem in\n in C:\\work\n")
    sys.stdout.flush()
    time.sleep(9)
if "--output-schema" in args:  # the form mode (phase 7 item 80): one JSON answer into the -o file, no files of its own
    rows = list(dict.fromkeys(re.findall(r"ROW:(\S+)", prompt)))
    if "FORM_MISS_ONCE" in prompt and "ครั้งก่อนของงานนี้ คำตอบไม่ผ่านการตรวจ" not in prompt:
        rows = rows[:-1]  # the first try leaves out the last row
    if "FORM_TOOL" in prompt:  # an agent that runs a command anyway
        sys.stdout.write("exec\n\"powershell\" -Command Get-Content in\n succeeded in 200ms:\nok\n")
    m = re.search(r"PORT=(\S+)", prompt)
    envelope = {"port": "ไม่มีพอร์ตนี้" if "FORM_BAD_PORT" in prompt else (m.group(1) if m else "ผ่าน"),
                "record": {"assessments": [{"input_row_id": r, "verdict": "ใช้ได้", "score": 10} for r in rows],
                           "saw_input": "----- ไฟล์ in/" in prompt,
                           "sandbox": args[args.index("-s") + 1],
                           # web search with the internet switch (phase 7 item 183): a top-level option, before exec
                           "search": "--search" in args[:args.index("exec")],
                           "told_search_only": "เครื่องมือเดียวที่ใช้ได้คือค้นเว็บ" in prompt,
                           "disabled": [args[i + 1] for i, x in enumerate(args) if x == "--disable"],
                           "retold": "ครั้งก่อนของงานนี้ คำตอบไม่ผ่านการตรวจ" in prompt,
                           "has_receipt": "_ยืนยันการอ่าน.json" in prompt,
                           # 📝 which notes the AI was given (phase 7 item 186: a code / code_rw note never)
                           "note_marks": re.findall(r"NOTE_MARK_\w+", prompt),
                           "images": [Path(args[i + 1]).name for i, x in enumerate(args) if x in ("--image", "-i")],
                           "image_order_in_prompt": re.findall(r"^ภาพที่ \d+: (.+)$", prompt, re.M),
                           # the box's example files (phase 7 item 125): which, and before the input's text
                           "examples_in_prompt": re.findall(r"^----- ตัวอย่าง (.+) -----$", prompt, re.M),
                           "example_texts": [w for w in ("EXAMPLE_MD", "EXAMPLE_PDF") if w in prompt],
                           "examples_before_input": -1 < prompt.find("----- ตัวอย่าง ") < prompt.find("----- ไฟล์ in/")},
                "values": {}}
    if "FORM_NOT_SCHEMA" in prompt:
        envelope["extra"] = 1
    if "LINKS_TEST" in prompt:  # 🔗 ANVIL ใส่ลิงก์ให้ (phase 7 item 268): cite ids, or type a bent link the first time
        first = "ครั้งก่อนของงานนี้ คำตอบไม่ผ่านการตรวจ" not in prompt
        for a in envelope["record"]["assessments"]:
            a["verdict"] = ("พิมพ์เอง https://example.org/เปด" if "LINKS_TYPED_ONCE" in prompt and first
                            else "ดู [turn1view0] 【turn0search0†L1】 และ [L1].")
        envelope["record"]["link_rule_told"] = "🔗 ลิงก์ (ANVIL ใส่ให้)" in prompt
        envelope["record"]["link_in_prompt"] = "https://example.com/" in prompt
        envelope["record"]["link_table"] = re.findall(r"^\[L\d+\] = .+$", prompt, re.M)
    text = json.dumps(envelope, ensure_ascii=False)
    if JSON:  # like 0.167: a search with its results, a page it opened, one it could not open, the answer, the usage
        def ev(d):
            sys.stdout.write(json.dumps(d, ensure_ascii=False) + "\n")
        ev({"type": "thread.started", "thread_id": session})
        ev({"type": "item.completed", "item": {"id": "w1", "type": "web_search", "query": "ข่าวทดสอบ", "action": {"type": "search"},
            "results": [{"type": "text_result", "ref_id": "turn0search0", "title": "หน้าผลค้น", "url": "https://example.org/ค้น/%E0%B8%81"}]}})
        ev({"type": "item.completed", "item": {"id": "w2", "type": "web_search", "query": "", "action": {"type": "other"},
            "results": [{"type": "text_result", "ref_id": "turn1view0", "title": "หน้าที่เปิด", "url": "https://example.org/เปิด"},
                        {"type": "text_result", "ref_id": "turn1view1", "title": "Internal Error"}]}})
        sys.stdout.write("warning: a line that is not an event\n")
        ev({"type": "item.completed", "item": {"id": "m1", "type": "agent_message", "text": text}})
        ev({"type": "turn.completed", "usage": {"input_tokens": 1500, "cached_input_tokens": 300, "output_tokens": 34}})
    else:
        sys.stdout.write(f"codex\n{text}\ntokens used\n1,234\n")
    Path(args[args.index("-o") + 1]).write_text(text, encoding="utf-8")
    sys.exit(0)
if "TIMED" in prompt:  # like the real Codex log: a step header, a command and how long it took, a pause for the model
    import time
    for ms in (300, 700):
        time.sleep(1)
        sys.stdout.write(f"codex\nดูของก่อน\nexec\n\"powershell\" -Command Get-ChildItem in\n succeeded in {ms}ms:\nok\n")
        sys.stdout.flush()
ports = json.loads((work / "ports.json").read_text(encoding="utf-8"))
outs = list(ports["outputs"].values())
target = work / (outs[1] if "FAIL" in prompt and len(outs) > 1 else outs[0])
seen = sorted(p.read_text(encoding="utf-8") for p in (work / "in").rglob("*") if p.is_file() and p.suffix in (".txt", ".md"))
target.mkdir(parents=True, exist_ok=True)
paths = sorted(str(p.relative_to(work / "in")).replace("\\", "/") for p in (work / "in").rglob("*") if p.is_file())
# this box's AGENTS.md lines: the first "N | …" of each number. A prompt can carry more numbered lines further down:
# a QC box is shown the piece before it, and this fake copies its whole prompt into what it writes, so the work
# box's "1 | …" comes again inside the piece (s1 failed on that line 1 from 17 Nov 2026)
md: dict[int, str] = {}
for m in re.finditer(r"^\s*(\d+) \| (.*)$", prompt, re.M):
    md.setdefault(int(m.group(1)), m.group(2))
heads = [re.sub(r"^#+\s*", "", t).strip() for _, t in sorted(md.items()) if re.match(r"^#{1,6}\s+\S", t)]
if "ตรวจทานแผงควบคุมทั้งแผง" in prompt:  # the review step: keep everything but the ข้อห้าม controls, one group per heading
    src = next((work / "in").rglob("รายการปุ่ม.json"))
    panel = json.loads(src.read_text(encoding="utf-8"))
    first_bad = "BAD_PANEL_ONCE" in prompt and work.name.endswith("-1")  # first try: a negative name, refused
    review = []
    for c in panel["controls"]:
        if c["group"] == "ข้อห้าม":
            review.append({"id": c["id"], "action": "remove", "why": "กติกาความซื่อตรง ปรับแล้วงานหย่อน"})
        else:
            review.append({"id": c["id"], "action": "keep", "name": ("ห้าม" if first_bad else "") + c["name"],
                           "group": "หมวด " + c["group"],
                           "help": "เปิด = เข้มขึ้น · ปิด = ตามต้นฉบับ" if c["type"] == "switch" else "ค่ามากขึ้น = ละเอียดขึ้น"})
    out_dir = re.search(r"เขียนผลเป็นไฟล์ (\S+)/ผลตรวจทาน\.json", prompt).group(1)
    (work / out_dir).mkdir(parents=True, exist_ok=True)
    (work / out_dir / "ผลตรวจทาน.json").write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")
    sys.stdout.write("tokens used\n700\n")
    sys.exit(0)
if "เติมชื่อ คำอธิบาย และตัวอย่างผลงาน" in prompt:  # "ปรับปรุงแผง" step 2: write exactly what each control needs
    chunk = json.loads(next((work / "in").rglob("ปุ่มที่ต้องเติม.json")).read_text(encoding="utf-8"))
    first_bad = "BAD_PANEL_ONCE" in prompt and work.name.endswith("-1")  # first try: an example line starting with #
    answers = []
    for c in chunk["controls"]:
        need, r = chunk["needs"][c["id"]], {"id": c["id"]}
        for k in need:
            ex = ("# " if first_bad else "") + f"ตัวอย่าง {c['id']} {k}"
            if k == "name":
                r["name"] = f"ปุ่ม {c['id']}"
            elif k == "help":
                r["help"] = "เปิด = เข้มขึ้น · ปิด = ตามต้นฉบับ" if c["type"] == "switch" else "ค่ามากขึ้น = ละเอียดขึ้น"
            elif k.startswith("option:"):
                r.setdefault("options", {})[k[7:]] = ex
            elif k == "examples":
                r["examples"] = [{"at": c["min"], "text": ex + " ต่ำ"}, {"at": c["max"], "text": ex + " สูง"}]
            else:
                r[k] = ex
        answers.append(r)
    out_dir = re.search(r"เขียนผลเป็นไฟล์ (\S+)/ผลเติม\.json", prompt).group(1)
    (work / out_dir).mkdir(parents=True, exist_ok=True)
    (work / out_dir / "ผลเติม.json").write_text(json.dumps(answers, ensure_ascii=False), encoding="utf-8")
    sys.stdout.write("tokens used\n600\n")
    sys.exit(0)
if "เพื่อสร้างแผงควบคุม" in prompt:  # "ให้ AI วิเคราะห์": one switch per content line under a heading in the part
    a, b = (int(x) for x in re.search(r"ดูเฉพาะบรรทัด (\d+) ถึง (\d+)", prompt).groups())
    controls, heading = [], None
    for n in range(a, b + 1):
        t = md.get(n, "")
        if re.match(r"^#{1,6}\s+\S", t):
            heading = re.sub(r"^#+\s*", "", t).strip()
        elif t.strip() and heading and not t.startswith(("TASK", "BAD_PANEL")):
            bad = "BAD_PANEL_ONCE" in prompt and work.name.endswith("-1")  # first try wrong, the retry right
            controls.append({"id": f"c-{n}", "type": "switch", "name": f"{heading}: {t[:20]}", "group": heading,
                             "help": "เปิด = เข้มขึ้น · ปิด = ตามต้นฉบับ",
                             "default": False, "off": {"text": t, "example": "งานแบบเดิม"},
                             "on": {"text": t + " (เข้มขึ้น)", "example": "งานแบบเข้ม"},
                             "place": {"replace": ("ไม่มีในต้นฉบับ " if bad else "") + t}})
    out_dir = re.search(r"เขียนผลเป็นไฟล์ (\S+)/แผงควบคุม\.json", prompt).group(1)
    (work / out_dir).mkdir(parents=True, exist_ok=True)
    (work / out_dir / "แผงควบคุม.json").write_text(json.dumps({"schema": "anvil-panel/1", "controls": controls},
                                                            ensure_ascii=False), encoding="utf-8")
    sys.stdout.write("tokens used\n500\n")
    sys.exit(0)
if "นี่คือการทดสอบอ่าน" in prompt:  # the "ทดสอบอ่าน" button: summarise, do no real work
    (target / "สรุปการอ่าน.md").write_text("หัวข้อ\n" + "\n".join(f"- {h}: สรุป" for h in heads) + "\nจะทำงานอย่างไร: ทดสอบ\n",
                                         encoding="utf-8")
    sys.exit(0)
live_seen = []  # LIVE_*: what the worker said of the receipt while this agent worked


def live_result(after: int) -> str:
    """Wait for the worker's result file to answer receipt number `after` (or say there is none)."""
    import time
    path = work / "_ผลตรวจใบยืนยัน.txt"
    for _ in range(100):
        try:
            text = path.read_text(encoding="utf-8") if path.exists() else ""
        except PermissionError:  # Windows: the worker is putting a new result in its place right now; look again
            text = ""
        m = re.match(r"^(ผ่าน|ไม่ผ่าน) \(ครั้งที่ (\d+)\)", text)
        if (after == 0 and text.startswith("ยังไม่ได้รับ")) or (m and int(m.group(2)) >= after):
            live_seen.append(text.splitlines()[0])
            return text
        time.sleep(0.1)
    live_seen.append("ไม่มีผลตรวจ")
    return ""


if "TOOLS_BROKE" in prompt:  # like 29 Nov 2026 (item 210): the sandbox would not let it write in its own folder
    sys.stdout.write("exec\n\"powershell\" -Command Set-Content\nSet-Content : Access to the path "
                     f"'{work / '_ยืนยันการอ่าน.json'}' is denied.\n")
    sys.stdout.write("TEMP=" + os.environ.get("TEMP", "") + "\n")
if "_ยืนยันการอ่าน.json" in prompt and "NO_RECEIPT" not in prompt and "TOOLS_BROKE" not in prompt:
    asked = [int(n) for n in re.findall(r'"(\d+)": "<ข้อความของบรรทัด', prompt)]
    lines = {str(n): ("ผิด" if "WRONG_RECEIPT" in prompt else md[n]) for n in asked}
    receipt = work / "_ยืนยันการอ่าน.json"
    if "LIVE_MISSING_ONCE" in prompt:  # like 12 Nov 2026: the command that should write it failed; it reads the result
        live_result(0)
    tries = 0
    if "LIVE_WRONG_ONCE" in prompt:  # like 12 Nov 2026: one line copied wrong ("D4" for "D5"); fix the line it names
        bad = dict(lines)
        bad[str(asked[-1])] = md[asked[-1]].replace("D5", "D4") if "D5" in md[asked[-1]] else "D4"
        receipt.write_text(json.dumps({"บรรทัด": bad, "หัวข้อ": heads}, ensure_ascii=False), encoding="utf-8")
        tries += 1
        said = live_result(tries)
        wrong = [int(n) for n in re.findall(r"บรรทัด (\d+) ที่คุณเขียนมา", said)]
        live_seen.append(f"แก้บรรทัด {wrong}")
    if "LIVE_SHORT_ONCE" in prompt:  # like 14 Nov 2026: a line copied wrong; the result names the file and line.
        # That day it was a "-" put in front, but since 27 Nov 2026 a list dash is forgiven (check_receipt.loose),
        # so the copy here drops the line's last word, which still fails
        bad = dict(lines)
        bad[str(asked[1])] = md[asked[1]].rsplit(" ", 1)[0]
        receipt.write_text(json.dumps({"บรรทัด": bad, "หัวข้อ": heads}, ensure_ascii=False), encoding="utf-8")
        tries += 1
        said = live_result(tries)
        m = re.search(r"เปิดไฟล์ (.+?) แล้วดูบรรทัด ([\d, ]+)", said)
        guide = Path(m.group(1)) if m else None
        if guide and guide.is_file():  # open the file it names, take the line from there
            nums = [int(n) for n in re.findall(r"\d+", m.group(2))]
            text = guide.read_text(encoding="utf-8").split("\n")
            lines = {**lines, **{str(n): text[n - 1] for n in nums}}
            live_seen.append(f"เปิด {guide.name} บรรทัด {nums}")
        else:
            live_seen.append(f"ไม่พบไฟล์ที่บอก: {said[:200]}")
    receipt.write_text(json.dumps({"บรรทัด": lines, "หัวข้อ": heads}, ensure_ascii=False), encoding="utf-8")
    if "LIVE" in prompt:
        live_result(tries + 1)
if "LIVE" in prompt:
    sys.stdout.write("web search: ประกาศ SET\n")  # the paid work starts only now
    sys.stdout.flush()
if "BIG_LOG" in prompt:  # a long job: far more than 200 KB of output after the receipt passed
    sys.stdout.write(("ข่าว" * 30 + "\n") * 1500)
    sys.stdout.flush()
answer = "ตอบจาก fake codex\n" + "\n".join(seen) + f"\nprompt-has-task={'TASK:' in prompt}\nfiles={paths}\n"
answer += "".join(f"live: {s}\n" for s in live_seen)
if "SHOW_ARGS" in prompt:  # the options the worker gave (phase 7 item 73: the extras a box did not tick)
    answer += "args=" + " ".join(args[:args.index("-C")]) + "\n"
if "RUN_TOOL" in prompt:
    # use the Python the prompt names (on Windows: the worker's copy that the Codex sandbox may run)
    m = re.search(r'"([^"]+python[^"]*\.exe)" -X utf8', prompt) or re.search(r'"([^"]*python[^"]*)" -X utf8', prompt)
    py = m.group(1) if m else sys.executable
    answer += f"tool python={py}\n"
    for tool in sorted((work / "เครื่องมือ").glob("*.py")):
        r = subprocess.run([py, "-X", "utf8", str(tool.relative_to(work))], cwd=work,
                           capture_output=True, text=True, encoding="utf-8")
        answer += f"tool {tool.name} exit={r.returncode} said={r.stdout.strip()}\n"
if "EXAMPLES" in prompt:
    # report the example files it was given (sha256, read-only or not) and the pictures sent with --image
    import hashlib
    import os
    import time
    if "SLOW" in prompt:
        time.sleep(1)  # long enough that the second machine picks up work too
    for p in sorted((work / "ตัวอย่าง").glob("*")):
        answer += f"example {p.name} sha={hashlib.sha256(p.read_bytes()).hexdigest()} writable={os.access(p, os.W_OK)}\n"
    images = [Path(args[i + 1]).name for i, a in enumerate(args) if a in ("--image", "-i")]
    answer += f"images={images}\n"
    pdf_text = sorted((work / "ตัวอย่าง").glob("*.pdf.txt"))
    if pdf_text:
        answer += "pdf-text=" + pdf_text[0].read_text(encoding="utf-8").replace("\n", " ") + "\n"
if "ARGS" in prompt:  # report the model / effort Codex was started with
    m = args[args.index("-m") + 1] if "-m" in args else ""
    e = next((a.split("=", 1)[1].strip('"') for a in args if a.startswith("model_reasoning_effort=")), "")
    answer += f"model={m} effort={e}\n"
if "NET" in prompt:  # report the internet switch as Codex saw it
    answer += f"search={'--search' in args[:args.index('exec')]} network={'sandbox_workspace_write.network_access=true' in args}\n"
if "SOURCES" in prompt:  # an internet box listing the links it used
    (work / "_แหล่งที่มา.md").write_text("https://example.com/ข่าว ใช้ตัวเลขยอดขาย\n", encoding="utf-8")
if "MAKE_IMAGE" in prompt:  # the image tool keeps the picture in generated_images/<session>/; the agent copies it to out/
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    pic = home / "generated_images" / session / "ig_1.png"
    pic.parent.mkdir(parents=True, exist_ok=True)
    pic.write_bytes(b"\x89PNG\r\n\x1a\nfake-picture")
    (target / "รูป.png").write_bytes(pic.read_bytes())
    answer += f"picture-made={pic.parent.name}\n"
if "AGENTS.md เริ่ม" in prompt:
    answer += "---prompt---\n" + prompt
(target / "answer.md").write_text(answer, encoding="utf-8")
if "VALUES" in prompt:  # behave like an agent asked to score its output
    (target / "answer.md.values.json").write_text('{"คะแนน": 8}', encoding="utf-8")
if "QC_SCORE" in prompt:  # a QC box: the score comes from "score=N" in what it got (70 if none)
    m = re.search(r"score=(\d+(?:\.\d+)?)", " ".join(seen))
    (target / "answer.md.values.json").write_text(json.dumps({"score": float(m.group(1)) if m else 70}), encoding="utf-8")
if "QC_TEXT" in prompt:  # a QC box whose score is not a number
    (target / "answer.md.values.json").write_text('{"score": "ดี"}', encoding="utf-8")
(work / "_last_message.txt").write_text("done", encoding="utf-8")
# like the real Codex: the total at the end of its output (TOKENS=N in this box's AGENTS.md sets it, not one in a
# piece it was given)
t = re.search(r"TOKENS=(\d+)", "\n".join(md.values()) if md else prompt)
sys.stdout.write(f"tokens used\n{int(t.group(1)) if t else 1234:,}\n")
