"""ของใช้ร่วมของขั้น 4: ถาม codex ในโฟลเดอร์ว่างนอกโปรเจกต์ (ไม่เห็นเฉลย) · จดบัญชี token · หยุดเมื่อถึงเส้น"""
import hashlib, json, subprocess, sys, tempfile, time  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
Q = H.parent
sys.path.insert(0, str(H.parents[4] / "server"))
from anvil import worker as W  # noqa: E402
BOOK, HALT = H / "บัญชีโทเคน.jsonl", 300_000


def spent() -> int:
    return sum(json.loads(x)["tokens"] or 0 for x in BOOK.read_text(encoding="utf-8").splitlines()) if BOOK.exists() else 0


def ask(name: str, prompt: str, schema: dict, model: str, web: bool = False) -> dict:
    d = H / "งาน" / f"{name}-{hashlib.sha256((model + prompt + json.dumps(schema)).encode()).hexdigest()[:8]}"
    if (d / "ans.json").exists():
        return json.loads((d / "ans.json").read_text(encoding="utf-8-sig"))
    assert "เฉลย" not in prompt and "แต่งเสีย" not in prompt and "ชุดทดสอบ" not in prompt
    if spent() >= HALT:
        sys.exit(f"ถึงเส้นหยุด {spent():,}")
    d.mkdir(parents=True, exist_ok=True)
    (d / "prompt.txt").write_text(prompt, encoding="utf-8")
    (d / "schema.json").write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")
    exe = W.find_cli("codex")
    feats, servers = W._codex_machine(exe)
    off = [a for f in W.NO_TOOLS if feats is None or f in feats for a in ("--disable", f)]
    t = time.time()
    with tempfile.TemporaryDirectory(prefix="qc_") as cwd:
        (Path(cwd) / "schema.json").write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([exe, *(["--search"] if web else []), "exec", *W.codex_extras_args([], feats, servers), *off, "--skip-git-repo-check", "--ephemeral", "--color", "never",
                            "-s", "read-only", "-C", cwd, "--output-schema", str(Path(cwd) / "schema.json"), "-o", str(Path(cwd) / "ans.json"), "-m", model,
                            "-c", 'model_reasoning_effort="high"', "-"], input=prompt.encode(), capture_output=True, timeout=1500)
        log = (r.stdout + r.stderr).decode("utf-8", "replace")
        (d / "log.txt").write_text(log, encoding="utf-8")
        tok = W.codex_tokens(log)
        with BOOK.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"งาน": name, "model": model, "tokens": tok, "วินาที": round(time.time() - t)}, ensure_ascii=False) + "\n")
        if not (Path(cwd) / "ans.json").exists():
            sys.exit(f"{name}: ไม่มีคำตอบ · {log[-800:]}")
        raw = (Path(cwd) / "ans.json").read_text(encoding="utf-8-sig")
    ans = json.loads(raw)
    if bad := W.schema_errors(ans, schema):
        sys.exit(f"{name}: {bad}")
    (d / "ans.json").write_text(json.dumps(ans, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{name} · {model} · {tok:,} token · {time.time() - t:.0f} วินาที · รวม {spent():,}")
    return ans
