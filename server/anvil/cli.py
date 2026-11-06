"""ANVIL command line (run on the Server machine).

    python server/anvil_cli.py publish "ตัวอย่าง"
    python server/anvil_cli.py run "ตัวอย่าง" --input "หาข่าว:โจทย์=@C:\\path\\brief.txt" --input "หาข่าว:โจทย์=ข่าวทองคำ"
    python server/anvil_cli.py run "ตัวอย่าง" --input "หาข่าว:โจทย์" --count 100      # 100 test packets {"n": i}
    python server/anvil_cli.py status run_xxx --watch
    python server/anvil_cli.py results run_xxx
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .worker import Client


def _parse_input(c: Client, spec: str, count: int) -> list[dict]:
    target, _, value = spec.partition("=")
    box, _, port = target.rpartition(":")
    if not box:
        raise SystemExit(f"--input ต้องเป็น กล่อง:พอร์ต=ค่า  (ได้ {spec!r})")
    if value.startswith("@"):
        item = c.put_file(Path(value[1:]))
        return [{"box": box, "port": port, "items": [item], "data": None}]
    if value:
        return [{"box": box, "port": port, "items": [], "data": {"text": value}}]
    return [{"box": box, "port": port, "items": [], "data": {"n": i}} for i in range(count)]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="anvil")
    ap.add_argument("--server", default="http://127.0.0.1:8790")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("publish"); p.add_argument("flow")
    r = sub.add_parser("run"); r.add_argument("flow"); r.add_argument("--input", action="append", default=[])
    r.add_argument("--count", type=int, default=1); r.add_argument("--lease", type=int); r.add_argument("--attempts", type=int)
    s = sub.add_parser("status"); s.add_argument("run_id"); s.add_argument("--watch", action="store_true")
    o = sub.add_parser("results"); o.add_argument("run_id")
    a = ap.parse_args(argv)
    c = Client(a.server)

    if a.cmd == "publish":
        print(json.dumps(c.json("POST", f"/api/flows/{a.flow}/publish"), ensure_ascii=False, indent=2))
    elif a.cmd == "run":
        inputs = [x for spec in a.input for x in _parse_input(c, spec, a.count)]
        v = c.json("POST", f"/api/flows/{a.flow}/publish")
        body = {"version_id": v["version_id"], "inputs": inputs}
        if a.lease:
            body["lease_seconds"] = a.lease
        if a.attempts:
            body["max_attempts"] = a.attempts
        res = c.json("POST", "/api/runs", body)
        print(f"เริ่มรอบ {res['run_id']} ใส่ของ {res['inputs']} ซอง (ผังเวอร์ชัน {v['version_id']})")
    elif a.cmd == "status":
        while True:
            st = c.json("GET", f"/api/runs/{a.run_id}")
            j = st["jobs"]
            print(f"{st['state']:9} รอ {j.get('READY', 0):4}  กำลังทำ {j.get('CLAIMED', 0):3}  เสร็จ {j.get('DONE', 0):5}  "
                  f"พัง {j.get('FAILED', 0) + j.get('DEAD', 0):3}  ผลลัพธ์ {st['results']}  ทิ้งเพราะวนเกิน {st['dropped']}")
            if not a.watch or st["state"] == "finished":
                break
            time.sleep(1)
    elif a.cmd == "results":
        print(json.dumps(c.json("GET", f"/api/runs/{a.run_id}/results"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
