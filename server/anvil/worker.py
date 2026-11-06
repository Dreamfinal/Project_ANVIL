"""ANVIL Worker — runs on any machine (any home) and helps run boxes.

Standard library only, so a helper machine needs nothing but Python.

    python server/run_worker.py --server http://HOST:8790 --join-token XXXX --name pc-home2 --tags codex --slots 2

The first start registers the machine and keeps its key in ~/.anvil/worker-<host>.json.

Contract for every executor:
    read   in/<input port name>/      (files of the packets that arrived)
    write  out/<output port name>/    (each file, or each sub-folder, becomes one packet on that port)
Only files placed under an output port flow along that port's pipes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

SAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class ApiError(Exception):
    def __init__(self, status: int, body: Any):
        super().__init__(f"{status}: {body}")
        self.status, self.body = status, body

    @property
    def code(self) -> str:
        return (self.body or {}).get("code", "") if isinstance(self.body, dict) else ""


class Client:
    def __init__(self, server: str, key: str | None = None, timeout: float = 60):
        self.server = server.rstrip("/")
        self.key = key
        self.timeout = timeout

    def _req(self, method: str, path: str, body: Any = None, raw: bytes | None = None,
             headers: dict[str, str] | None = None):
        h = {"Accept": "application/json", **(headers or {})}
        if self.key:
            h["Authorization"] = f"Bearer {self.key}"
        data = raw
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            h["Content-Type"] = "application/json"
        # flow names may be Thai: percent-encode the path but keep its structure
        req = urllib.request.Request(self.server + urllib.parse.quote(path, safe="/?&=:%"),
                                     data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            try:
                payload = json.loads(e.read().decode("utf-8"))
            except Exception:
                payload = None
            raise ApiError(e.code, payload) from None

    def json(self, method: str, path: str, body: Any = None, headers: dict[str, str] | None = None) -> Any:
        return json.loads(self._req(method, path, body=body, headers=headers).decode("utf-8"))

    def put_file(self, path: Path) -> dict[str, Any]:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        digest = h.hexdigest()
        self._req("PUT", f"/api/blobs/{digest}", raw=path.read_bytes(),
                  headers={"Content-Type": "application/octet-stream"})
        return {"name": path.name, "sha256": digest, "size": path.stat().st_size}

    def get_file(self, digest: str, dest: Path) -> None:
        data = self._req("GET", f"/api/blobs/{digest}")
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f"ไฟล์ {digest} เพี้ยนระหว่างทาง")
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        tmp.write_bytes(data)
        os.replace(tmp, dest)


def port_dir(name: str, pid: str, used: set[str]) -> str:
    d = SAFE.sub("_", name).strip(" .") or pid
    if d.lower() in used:
        d = f"{d}_{pid}"
    used.add(d.lower())
    return d


class Job:
    def __init__(self, client: Client, job: dict[str, Any], workdir: Path, log):
        self.c, self.j, self.log = client, job, log
        self.dir = workdir / f"{job['job_id']}-{job['attempt']}"
        self.lost = threading.Event()
        self.done = threading.Event()

    # -- lease keeping
    def _beat(self) -> None:
        every = max(1.0, self.j["lease_seconds"] / 3)
        while not self.done.wait(every):
            try:
                self.c.json("POST", f"/api/worker/jobs/{self.j['job_id']}/heartbeat", {"token": self.j["token"]})
            except ApiError as e:
                if e.code == "LEASE_LOST":
                    self.lost.set()
                    return
            except Exception:
                pass  # network blip: try again next beat, the lease still has time

    def _send(self, op: str, body: dict[str, Any]) -> dict[str, Any] | None:
        body = {**body, "token": self.j["token"], "request_id": f"{self.j['job_id']}:{self.j['attempt']}:{op}:{uuid.uuid4().hex}"}
        for k in range(8):  # same request_id on every retry, so the server never applies it twice
            try:
                return self.c.json("POST", f"/api/worker/jobs/{self.j['job_id']}/{op}", body)
            except ApiError as e:
                if e.code == "LEASE_LOST":
                    self.log(f"  ! {self.j['box']['label']}: ใบจองหลุด ผลนี้ไม่ถูกนับ (เครื่องอื่นจะทำแทน)")
                    return None
                if e.status < 500:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                pass
            time.sleep(min(2 ** k, 20))
        return None

    def run(self) -> None:
        box = self.j["box"]
        beat = threading.Thread(target=self._beat, daemon=True)
        beat.start()
        try:
            outputs = self.execute(box)
            if self.lost.is_set():
                return
            r = self._send("complete", {"outputs": outputs})
            if r:
                self.log(f"  ✓ {box['label']} → {sum(len(v) for v in outputs.values())} ซอง")
        except Exception as e:
            if not self.lost.is_set():
                self._send("fail", {"error": f"{type(e).__name__}: {e}", "retryable": True})
                self.log(f"  ✗ {box['label']}: {e}")
        finally:
            self.done.set()
            shutil.rmtree(self.dir, ignore_errors=True)

    # -- executors
    def execute(self, box: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        ex = box.get("executor") or {"type": "passthrough"}
        if ex.get("type", "passthrough") == "passthrough":
            return self._passthrough(box, ex)
        in_dirs, out_dirs = self._prepare(box)
        if ex["type"] == "script":
            cmd = ex.get("command") or ""
            if not cmd.strip():
                raise RuntimeError("กล่องสคริปต์ยังไม่มีคำสั่ง")
            self._run_process(cmd, shell=True, timeout=ex.get("timeout") or 1800)
        elif ex["type"] == "llm-cli":
            self._run_llm(box, ex, in_dirs, out_dirs)
        else:
            raise RuntimeError(f"ไม่รู้จักตัวทำงาน {ex['type']}")
        return self._collect(out_dirs)

    def _passthrough(self, box: dict[str, Any], ex: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        if not box["outputs"]:
            return {}
        want = ex.get("port")
        port = next((p["id"] for p in box["outputs"] if want in (p["id"], p["name"])), box["outputs"][0]["id"])
        delay = float(ex.get("delay") or 0)
        if delay:
            time.sleep(delay)
        return {port: [{"items": pk["items"], "data": pk["data"]} for pkts in self.j["inputs"].values() for pk in pkts]}

    def _prepare(self, box: dict[str, Any]):
        (self.dir / "in").mkdir(parents=True, exist_ok=True)
        (self.dir / "out").mkdir(parents=True, exist_ok=True)
        used: set[str] = set()
        in_dirs = {p["id"]: self.dir / "in" / port_dir(p["name"], p["id"], used) for p in box["inputs"]}
        used = set()
        out_dirs = {p["id"]: self.dir / "out" / port_dir(p["name"], p["id"], used) for p in box["outputs"]}
        for d in [*in_dirs.values(), *out_dirs.values()]:
            d.mkdir(parents=True, exist_ok=True)
        for port, pkts in self.j["inputs"].items():
            base = in_dirs.get(port) or (self.dir / "in" / port)
            datas = []
            for i, pk in enumerate(pkts):
                for it in pk["items"]:
                    name = SAFE.sub("_", it.get("name") or it["sha256"][:12])
                    dest = base / name
                    if dest.exists():
                        dest = base / f"{i}-{name}"
                    self.c.get_file(it["sha256"], dest)
                if pk.get("data") is not None:
                    datas.append(pk["data"])
            if datas:
                (base / "_data.json").write_text(json.dumps(datas, ensure_ascii=False, indent=2), encoding="utf-8")
        (self.dir / "ports.json").write_text(json.dumps({
            "inputs": {p["name"]: str(in_dirs[p["id"]].relative_to(self.dir)) for p in box["inputs"]},
            "outputs": {p["name"]: str(out_dirs[p["id"]].relative_to(self.dir)) for p in box["outputs"]},
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        return in_dirs, out_dirs

    def _run_process(self, cmd, shell: bool, timeout: float, stdin: str | None = None) -> None:
        env = {**os.environ, "ANVIL_IN": str(self.dir / "in"), "ANVIL_OUT": str(self.dir / "out"),
               "ANVIL_JOB": self.j["job_id"], "ANVIL_TRACE": self.j["trace"], "PYTHONIOENCODING": "utf-8"}
        p = subprocess.Popen(cmd, shell=shell, cwd=self.dir, env=env, stdin=subprocess.PIPE if stdin else None,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if stdin:
            p.stdin.write(stdin.encode("utf-8"))
            p.stdin.close()
        start = time.time()
        while p.poll() is None:
            if self.lost.is_set() or time.time() - start > timeout:
                p.kill()
                p.wait()
                raise RuntimeError("หมดเวลา" if not self.lost.is_set() else "ใบจองหลุด หยุดงาน")
            time.sleep(0.1)
        out = (p.stdout.read() or b"").decode("utf-8", "replace")
        (self.dir / "log.txt").write_text(out, encoding="utf-8")
        if p.returncode != 0:
            raise RuntimeError(f"คำสั่งจบด้วยรหัส {p.returncode}: {out[-800:]}")

    def _run_llm(self, box, ex, in_dirs, out_dirs) -> None:
        guide = (
            f"คุณคือกล่อง '{box['label']}' ในสายงาน ANVIL\n"
            f"ของที่ได้รับอยู่ในโฟลเดอร์ in/ (แยกตามพอร์ตรับ) ดู ports.json สำหรับชื่อพอร์ต\n"
            f"เขียนผลลงโฟลเดอร์ out/<ชื่อพอร์ตส่ง>/ หนึ่งไฟล์ต่อหนึ่งชิ้นงาน "
            f"พอร์ตส่งที่มี: {', '.join(p['name'] for p in box['outputs'])}\n"
            f"ห้ามแก้ไฟล์นอกโฟลเดอร์นี้\n\nงานของกล่อง:\n{ex.get('prompt') or ''}\n"
        )
        provider = ex.get("provider") or "codex"
        if provider == "claude":
            cmd = ["claude", "-p", guide, "--permission-mode", "acceptEdits"]
            self._run_process(cmd, shell=False, timeout=ex.get("timeout") or 1800)
        else:
            cmd = ["codex", "exec", "--skip-git-repo-check", "--full-auto", "-"]
            self._run_process(cmd, shell=False, timeout=ex.get("timeout") or 1800, stdin=guide)

    def _collect(self, out_dirs: dict[str, Path]) -> dict[str, list[dict[str, Any]]]:
        outputs: dict[str, list[dict[str, Any]]] = {}
        for port, d in out_dirs.items():
            packets = []
            for entry in sorted(d.iterdir(), key=lambda p: p.name):
                if entry.is_file():
                    packets.append({"items": [self.c.put_file(entry)], "data": None})
                elif entry.is_dir():
                    items = [self.c.put_file(f) for f in sorted(entry.rglob("*")) if f.is_file()]
                    for it, f in zip(items, [f for f in sorted(entry.rglob("*")) if f.is_file()]):
                        it["name"] = str(f.relative_to(entry)).replace("\\", "/")
                    packets.append({"items": items, "data": {"folder": entry.name}})
            if packets:
                outputs[port] = packets
        return outputs


def process_alive(pid: int) -> bool:
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def load_or_register(server: str, name: str, tags: list[str], slots: int, join_token: str | None,
                     key_file: Path) -> tuple[str, str]:
    if key_file.exists():
        k = json.loads(key_file.read_text(encoding="utf-8"))
        if k.get("server") == server:
            return k["worker_id"], k["key"]
    if not join_token:
        raise SystemExit("เครื่องนี้ยังไม่ได้ลงทะเบียน ใส่ --join-token (ดูไฟล์ data/join_token.txt บนเครื่อง Server)")
    r = Client(server).json("POST", "/api/workers/register", {"name": name, "tags": tags, "slots": slots},
                            headers={"X-Join-Token": join_token})
    key_file.parent.mkdir(parents=True, exist_ok=True)
    key_file.write_text(json.dumps({"server": server, **r}, indent=2), encoding="utf-8")
    return r["worker_id"], r["key"]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="ANVIL worker")
    ap.add_argument("--server", default=os.environ.get("ANVIL_SERVER", "http://127.0.0.1:8790"))
    ap.add_argument("--name", default=os.environ.get("COMPUTERNAME", "worker"))
    ap.add_argument("--tags", default="", help="comma list, e.g. codex,gpu")
    ap.add_argument("--slots", type=int, default=1, help="jobs at the same time")
    ap.add_argument("--join-token", default=os.environ.get("ANVIL_JOIN_TOKEN"))
    ap.add_argument("--key-file", default=None)
    ap.add_argument("--workdir", default=None)
    ap.add_argument("--idle-exit", type=float, default=0, help="exit after N seconds without work (tests)")
    ap.add_argument("--parent-pid", type=int, default=0, help="exit when this process ends (used by the server)")
    a = ap.parse_args(argv)

    tags = [t.strip() for t in a.tags.split(",") if t.strip()]
    host = urllib.parse.urlparse(a.server).netloc.replace(":", "_")
    key_file = Path(a.key_file) if a.key_file else Path.home() / ".anvil" / f"worker-{host}-{a.name}.json"
    wid, key = load_or_register(a.server, a.name, tags, a.slots, a.join_token, key_file)
    c = Client(a.server, key)
    workdir = Path(a.workdir) if a.workdir else Path(tempfile.gettempdir()) / "anvil-work" / wid
    workdir.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    def log(msg: str) -> None:
        with lock:
            print(msg, flush=True)

    log(f"ANVIL worker {a.name} ({wid}) → {a.server}  ช่องงาน {a.slots}  แท็ก {tags or '-'}")
    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    running: list[threading.Thread] = []
    idle_since = time.time()
    backoff = 0.2
    last_parent_check = 0.0
    while not stop.is_set():
        if a.parent_pid and time.time() - last_parent_check > 2:
            last_parent_check = time.time()
            if not process_alive(a.parent_pid):
                log("Server ที่เปิด Worker นี้ปิดไปแล้ว หยุดทำงาน")
                break
        running = [t for t in running if t.is_alive()]
        if len(running) >= a.slots:
            time.sleep(0.05)
            continue
        try:
            job = c.json("POST", "/api/worker/claim", {"tags": tags})["job"]
        except Exception as e:
            log(f"  ต่อ Server ไม่ได้: {e}")
            time.sleep(min(backoff, 10))
            backoff = min(backoff * 2, 10)
            continue
        if not job:
            if a.idle_exit and not running and time.time() - idle_since > a.idle_exit:
                break
            time.sleep(min(backoff, 2))
            backoff = min(backoff * 1.5, 2)
            continue
        backoff = 0.2
        idle_since = time.time()
        t = threading.Thread(target=Job(c, job, workdir, log).run, daemon=True)
        t.start()
        running.append(t)
    for t in running:
        t.join(timeout=30)


if __name__ == "__main__":
    main(sys.argv[1:])
