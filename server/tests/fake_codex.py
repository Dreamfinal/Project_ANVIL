"""Stand-in for `codex exec` used by the tests: reads the prompt from stdin and writes one file.

It answers like a well-behaved agent: if the prompt contains the word FAIL it writes to the
second output port (e.g. "ไม่ผ่าน"), otherwise to the first one, echoing what it read.
"""

import json
import sys
from pathlib import Path

args = sys.argv[1:]
work = Path(args[args.index("-C") + 1])
prompt = sys.stdin.buffer.read().decode("utf-8")
ports = json.loads((work / "ports.json").read_text(encoding="utf-8"))
outs = list(ports["outputs"].values())
target = work / (outs[1] if "FAIL" in prompt and len(outs) > 1 else outs[0])
seen = sorted(p.read_text(encoding="utf-8") for p in (work / "in").rglob("*") if p.is_file() and p.suffix in (".txt", ".md"))
target.mkdir(parents=True, exist_ok=True)
paths = sorted(str(p.relative_to(work / "in")).replace("\\", "/") for p in (work / "in").rglob("*") if p.is_file())
(target / "answer.md").write_text(
    "ตอบจาก fake codex\n" + "\n".join(seen) + f"\nprompt-has-task={'TASK:' in prompt}\nfiles={paths}\n", encoding="utf-8")
if "VALUES" in prompt:  # behave like an agent asked to score its output
    (target / "answer.md.values.json").write_text('{"คะแนน": 8}', encoding="utf-8")
(work / "_last_message.txt").write_text("done", encoding="utf-8")
