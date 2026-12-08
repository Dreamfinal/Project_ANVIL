"""Stand-in for `claude -p` used by the tests: reads the prompt from stdin, writes one answer file into the first
output port (in the job folder it is started in), and prints what Claude Code prints: with --output-format
stream-json one event per line (system/init with the model, assistant events with the tools it uses, then the
result with the tokens), else one JSON result. PROGRESS in the prompt: a few tool steps, slowly."""

import json
import re
import sys
import time
from pathlib import Path

args = sys.argv[1:]
prompt = sys.stdin.buffer.read().decode("utf-8")
work = Path.cwd()
pictures: list[str] = []  # media types of the pictures sent with the prompt (--input-format stream-json)
if "--input-format" in args and args[args.index("--input-format") + 1] == "stream-json":
    msg = json.loads(prompt.splitlines()[0])["message"]
    prompt = "".join(c["text"] for c in msg["content"] if c["type"] == "text")
    pictures = [c["source"]["media_type"] for c in msg["content"] if c["type"] == "image"]
stream = "stream-json" in args
model = args[args.index("--model") + 1] if "--model" in args else ""
effort = args[args.index("--effort") + 1] if "--effort" in args else ""


def say(ev):
    sys.stdout.write(json.dumps(ev, ensure_ascii=False) + "\n")
    sys.stdout.flush()


if stream:
    say({"type": "system", "subtype": "init", "model": model or "claude-fake-default", "cwd": str(work)})
if "LOGIN_GONE" in prompt:  # like Claude Code whose login ran out (Top's machine, 10 Nov 2026)
    say({"type": "result", "subtype": "success", "is_error": True,
         "result": "Failed to authenticate: OAuth session expired and could not be refreshed"})
    sys.exit(1)
if "--json-schema" in args:  # the form mode (phase 7 item 105): the answer in the result's structured_output
    schema = json.loads(args[args.index("--json-schema") + 1])
    rows = list(dict.fromkeys(re.findall(r"ROW:(\S+)", prompt)))
    if "FORM_MISS_ONCE" in prompt and "ครั้งก่อนของงานนี้ คำตอบไม่ผ่านการตรวจ" not in prompt:
        rows = rows[:-1]
    m = re.search(r"PORT=(\S+)", prompt)
    # 🔗 ANVIL ใส่ลิงก์ให้ (phase 7 item 268): a file's link by its id, a page it found itself typed (no ids for Claude)
    verdict = "ดู [L1] และ https://found.example/หน้า" if "LINKS_TEST" in prompt else "ใช้ได้"
    say({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "StructuredOutput", "input": {}}]}})
    say({"type": "result", "subtype": "success", "is_error": False, "result": "",
         "structured_output": {
             "port": m.group(1) if m else "ผ่าน",
             "record": {"assessments": [{"input_row_id": r, "verdict": verdict, "score": 10} for r in rows],
                        "saw_input": "----- ไฟล์ in/" in prompt,
                        "link_in_prompt": "https://example.com/" in prompt,
                        "tools": args[args.index("--tools") + 1] if "--tools" in args else None,
                        "strict_mcp": "--strict-mcp-config" in args,
                        "schema_required": schema.get("required"),
                        "retold": "ครั้งก่อนของงานนี้ คำตอบไม่ผ่านการตรวจ" in prompt,
                        "has_receipt": "_ยืนยันการอ่าน.json" in prompt,
                        "pictures": pictures,
                        "image_order_in_prompt": re.findall(r"^ภาพที่ \d+: (.+)$", prompt, re.M)},
             "values": {}},
         "usage": {"input_tokens": 500, "output_tokens": 60}})
    sys.exit(0)
if "PROGRESS" in prompt and stream:  # like the real one while it works: a search, a command, slowly
    say({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "WebSearch", "input": {"query": "ข่าวน้ำท่วม"}}]}})
    time.sleep(3)
    say({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "dir in"}}]}})
    time.sleep(9)
    say({"type": "assistant", "message": {"content": [{"type": "text", "text": "เสร็จแล้ว"}]}})
ports = json.loads((work / "ports.json").read_text(encoding="utf-8"))
target = work / list(ports["outputs"].values())[0]
target.mkdir(parents=True, exist_ok=True)
# the AGENTS.md read receipt, as a well-behaved agent writes it (same as fake_codex)
md = {int(m.group(1)): m.group(2) for m in re.finditer(r"^\s*(\d+) \| (.*)$", prompt, re.M)}
heads = [re.sub(r"^#+\s*", "", t).strip() for _, t in sorted(md.items()) if re.match(r"^#{1,6}\s+\S", t)]
if "_ยืนยันการอ่าน.json" in prompt:
    asked = [int(n) for n in re.findall(r'"(\d+)": "<ข้อความของบรรทัด', prompt)]
    (work / "_ยืนยันการอ่าน.json").write_text(json.dumps({"บรรทัด": {str(n): md[n] for n in asked}, "หัวข้อ": heads},
                                                         ensure_ascii=False), encoding="utf-8")
offered = args[args.index("--tools") + 1] if "--tools" in args else ""
(target / "answer.md").write_text(f"ตอบจาก fake claude\nmodel={model}\neffort={effort}\nprompt-has-box={'ANVIL' in prompt}\n"
                                  f"tools={offered}\nstrict-mcp={'--strict-mcp-config' in args}\nno-skills={'--disable-slash-commands' in args}\n",
                                  encoding="utf-8", newline="\n")
say({"type": "result", "subtype": "success", "result": "done", "usage": {"input_tokens": 300, "output_tokens": 45}})
