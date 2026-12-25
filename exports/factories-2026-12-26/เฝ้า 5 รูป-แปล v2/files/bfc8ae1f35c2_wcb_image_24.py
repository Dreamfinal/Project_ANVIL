"""ANVIL 2.4 Dev only. Run the original tools with a matching Python/Pillow pair."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys


TOOLS = {"resize": "wcb_resize_reframe.py", "export": "wcb_export_webp.py"}
HERE = Path(__file__).resolve().parent
FLAGS = ["-I", "-B", "-X", "utf8"]
PROBE = """
import io, json, sys
from PIL import Image, features, __version__
if not features.check("webp"):
    raise RuntimeError("Pillow lacks WebP support")
for fmt in ("PNG", "WEBP"):
    data = io.BytesIO()
    Image.new("RGB", (8, 8)).save(data, format=fmt)
    data.seek(0)
    with Image.open(data) as decoded:
        decoded.load()
        if decoded.format != fmt or decoded.size != (8, 8):
            raise RuntimeError(fmt + " test failed")
print(json.dumps({"python": sys.version.split()[0], "Pillow": __version__, "PNG": True, "WebP": True}))
"""


def choose_python():
    runtime = Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies" / "python"
    fallback = runtime / "python.exe" if sys.platform == "win32" else runtime / "bin" / "python3"
    errors = []
    for label, exe in (("worker", Path(sys.executable)), ("codex", fallback)):
        try:
            check = subprocess.run([str(exe), *FLAGS, "-c", PROBE], capture_output=True,
                                   timeout=20, encoding="utf-8", errors="replace")
            if check.returncode:
                raise RuntimeError(check.stderr.strip().split("\n")[-1] or str(check.returncode))
            details = json.loads(check.stdout)
            return exe, {"runtime": label, **details}
        except (OSError, subprocess.TimeoutExpired, RuntimeError, ValueError) as exc:
            errors.append(f"{label}: {exc}")
    raise RuntimeError(" | ".join(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", *TOOLS])
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.action != "check" and (not args.input or not args.output):
        parser.error("resize/export require --input and --output")
    try:
        for name in TOOLS.values():
            if not (HERE / name).is_file():
                raise RuntimeError(f"Missing tool: {name}")
        exe, details = choose_python()
        if args.action == "check":
            print(json.dumps({"status": "PASS", **details}))
            return 0
        command = [str(exe), *FLAGS, str(HERE / TOOLS[args.action]),
                   "--input", str(args.input), "--output", str(args.output)]
        return subprocess.run(command).returncode
    except (OSError, RuntimeError) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
