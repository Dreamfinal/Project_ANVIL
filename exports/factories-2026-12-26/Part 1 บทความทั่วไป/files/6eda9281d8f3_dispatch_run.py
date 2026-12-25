"""02-0ข ออกใบสั่งงาน: ANVIL Python-mode entry (no AI), the second half of 02-0 in โหมดซิ่ง.

Owner คุณBig 1 Dec 2026: 02-0 ตัวแจกงาน thinks in form mode and sends one piece per article to this box
(port แผนแจกงาน): a folder <code>/ holding แผนแจกงาน.json and the Brief. A form box can send to one port only,
so this box does what `box.py dispatch generate` did inside the old 02-0, with the same programs, unchanged:
  1. a view folder with the Brief alone → `box.py dispatch probe` → the Brief's place and sha256 in the
     dispatcher's layout (the `source` and `source_sha256` of the plan, which the AI never types now)
  2. `box.py dispatch generate --plan … --brief-port=` → one work order per category into ใบสั่งงานหมวด N
     (each with its registry line), exactly as before
A piece that cannot be dispatched gets one hold note in พักงาน; the other pieces of the job still go.

ANVIL's Python box runs `python -X utf8 เครื่องมือ/dispatch_run.py` with no arguments in the job folder and
fails the job (tries again) on any exit code other than 0. A broken piece is held, not failed: running it again
gives the same result. Exit 2 only when nothing could be written at all.
"""
import datetime
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN_NAME = "แผนแจกงาน.json"
HOLD_PORT = "พักงาน"
WORK = "งาน02ข"  # private folder of this job, beside in/ and out/


def run_box(job, args):
    """`box.py <args>` in the job folder: (exit code, its JSON answer)."""
    r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "box.py"), *args], cwd=job, capture_output=True)
    text = r.stdout.decode("utf-8", "replace").strip()
    try:
        return r.returncode, json.loads(text)
    except ValueError:
        return 2, {"status": "error", "error": (text + " " + r.stderr.decode("utf-8", "replace")).strip()[-1500:]}


def pieces(job):
    """[(folder, plan file, Brief file or None, problem or None)] for every plan that arrived."""
    found = []
    for plan in sorted((job / "in").rglob(PLAN_NAME)):
        briefs = [p for p in plan.parent.iterdir() if p.is_file() and p.suffix.lower() == ".md"]
        problem = None if len(briefs) == 1 else f"ต้องมี Brief .md หนึ่งไฟล์คู่กับ {PLAN_NAME} (ได้ {len(briefs)})"
        found.append((plan.parent, plan, briefs[0] if len(briefs) == 1 else None, problem))
    return found


def dispatch(job, plan_path, brief, tag):
    """Probe, fill source/sha256, generate. Returns (sent files, problem or None)."""
    work = job / WORK / tag
    view = work / "in"
    shutil.rmtree(work, ignore_errors=True)
    view.mkdir(parents=True)
    shutil.copyfile(brief, view / brief.name)
    code, probe = run_box(job, ["--read-dir", str(work / "อ่าน"), "dispatch", "probe", "--in", str(view)])
    if code != 0 or probe.get("status") != "ready":
        return [], f"dispatch probe: {probe.get('error') or probe.get('message') or probe}"
    row = next((r for r in probe.get("completed") or [] if r.get("source") == probe["plan_source"].get(brief.name)), None)
    if row is None:
        return [], "dispatch probe ไม่ได้บอกที่อยู่ของ Brief"
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    plan["source"], plan["source_sha256"] = row["source"], row["source_sha256"]
    filled = work / "แผน.json"
    filled.write_text(json.dumps([plan], ensure_ascii=False, indent=1), encoding="utf-8")
    code, got = run_box(job, ["--read-dir", str(work / "อ่าน"), "dispatch", "generate", "--in", str(view), "--out", "out",
                              "--plan", str(filled), "--brief-port="])
    if code != 0 or got.get("status") != "sent":
        return [], f"dispatch generate: {got.get('error') or got.get('message') or got}"
    return [s for item in got.get("completed") or [] for s in item.get("sent") or []], None


def hold_note(job, lines):
    ports = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
    folder = job / ports["outputs"][HOLD_PORT]
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7)))
    text = "\n".join(["# พักงาน", "", "- กล่อง: 02-0ข ออกใบสั่งงาน", f"- เวลา: {now.strftime('%Y-%m-%d %H:%M:%S')}", "",
                      "## ชิ้นที่ออกใบสั่งงานไม่ได้", "", *lines, ""])
    (folder / f"พักงาน_02-0ข_{now.strftime('%Y%m%d-%H%M%S')}.md").write_text(text, encoding="utf-8")


def main(job=None):
    job = Path(job or Path.cwd()).resolve()
    held, report = [], []
    found = pieces(job)
    if not found:
        held.append(f"- ไม่มี {PLAN_NAME} ในของที่เข้ามา")
    for index, (folder, plan, brief, problem) in enumerate(found, 1):
        name = folder.relative_to(job / "in").as_posix()
        if problem is None:
            try:
                sent, problem = dispatch(job, plan, brief, f"{index}")
            except (OSError, ValueError, KeyError, TypeError) as error:
                sent, problem = [], f"{type(error).__name__}: {error}"
        if problem:
            held.append(f"- `{name}`: {problem}")
        else:
            report.append({"piece": name, "sent": sent})
    if held:
        hold_note(job, held)
    shutil.rmtree(job / WORK, ignore_errors=True)
    print(json.dumps({"sent": report, "held": held}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as error:  # nothing could be written (no ports.json, no hold port)
        print(json.dumps({"status": "error", "error": str(error)}, ensure_ascii=False))
        raise SystemExit(2)
