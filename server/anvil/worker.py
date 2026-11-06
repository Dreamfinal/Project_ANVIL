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
import stat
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
TOOLS_DIR = "เครื่องมือ"  # scripts attached to a box, inside the job folder


def agents_md_block(text: str) -> str:
    """AGENTS.md goes into the prompt itself, whole, every line numbered (read check, layer 1):
    the agent cannot skip it by opening only the start of a file."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise RuntimeError("กล่องนี้ยังไม่มี AGENTS.md")
    n = len(lines)
    width = len(str(n))
    body = "\n".join(f"{i:>{width}} | {line}" for i, line in enumerate(lines, 1))
    return (
        f"งานของกล่องนี้อยู่ใน AGENTS.md ด้านล่าง มี {n} บรรทัด ทุกบรรทัดมีเลขกำกับ (เลขและ | ไม่ใช่เนื้อหา)\n"
        f"อ่านให้ครบทุกบรรทัด ตั้งแต่บรรทัด 1 ถึงบรรทัด {n} ก่อนเริ่มงาน แล้วทำตามทุกข้อ "
        "ถ้า AGENTS.md ขัดกับกติกาด้านบนเรื่องที่อ่านของและที่ส่งผล ให้ทำตามกติกาด้านบน\n\n"
        f"===== AGENTS.md เริ่ม =====\n{body}\n===== AGENTS.md จบ (บรรทัด {n} จาก {n}) =====\n"
    )


def remove_tree(path: Path) -> None:
    """Delete a job folder, including the read-only script copies in it."""
    def again(func, p, *_):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=again)
    else:
        shutil.rmtree(path, onerror=again)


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
        tmp = dest.with_name(f"{dest.name}.{uuid.uuid4().hex[:8]}.part")  # unique: two jobs may fetch at once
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

    keep = False  # keep work folders of finished jobs too (--keep-work)
    cache: Path | None = None  # files attached to boxes, by sha256, downloaded once per machine

    def run(self) -> None:
        box = self.j["box"]
        ok = False
        beat = threading.Thread(target=self._beat, daemon=True)
        beat.start()
        try:
            outputs = self.execute(box)
            if self.lost.is_set():
                return
            r = self._send("complete", {"outputs": outputs})
            if r:
                ok = True
                self.log(f"  ✓ {box['label']} → {sum(len(v) for v in outputs.values())} ซอง")
        except Exception as e:
            if not self.lost.is_set():
                self._send("fail", {"error": f"{type(e).__name__}: {e}", "retryable": True})
                self.log(f"  ✗ {box['label']}: {str(e)[:300]}  (เก็บโฟลเดอร์งานไว้ตรวจที่ {self.dir})")
        finally:
            self.done.set()
            if ok and not self.keep:
                remove_tree(self.dir)

    # -- executors
    def execute(self, box: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        ex = box.get("executor") or {"type": "passthrough"}
        t = ex.get("type", "passthrough")
        if t in ("passthrough", "none"):  # "none" = nothing attached yet: pieces just pass through
            return self._passthrough(box, ex)
        in_dirs, out_dirs = self._prepare(box)
        if t == "script":
            cmd = ex.get("command") or ""
            if not cmd.strip():
                raise RuntimeError("กล่องสคริปต์ยังไม่มีคำสั่ง")
            self._run_process(cmd, shell=True, timeout=ex.get("timeout") or 1800)
        elif t == "python":
            tools = self._place_tools(ex)
            main = ex.get("main") or ""
            if main not in tools:
                raise RuntimeError(f"ไม่พบไฟล์หลัก {main}")
            # -X utf8: open() reads/writes UTF-8 by default, so Thai text works on every machine
            self._run_process([sys.executable, "-X", "utf8", str(tools[main].relative_to(self.dir))],
                              shell=False, timeout=ex.get("timeout") or 1800)
        elif t in ("llm-cli", "agent", "agent-python"):
            tools = self._place_tools(ex) if t == "agent-python" else {}
            self._run_llm(box, ex, in_dirs, out_dirs, tools)
        else:
            raise RuntimeError(f"ไม่รู้จักตัวทำงาน {t}")
        return self._collect(out_dirs)

    def _cached(self, ref: dict[str, Any]) -> Path:
        """A box file by sha256: downloaded once, then reused by every job on this machine."""
        digest = ref["sha256"]
        path = (self.cache or self.dir.parent / "_cache") / digest
        if not path.exists():
            try:
                self.c.get_file(digest, path)
            except OSError:
                if not path.exists():  # another job finished the same download first: fine
                    raise
        return path

    def _place_tools(self, ex: dict[str, Any]) -> dict[str, Path]:
        """Copy the box's scripts into <job>/เครื่องมือ/ as read-only files."""
        tools = self.dir / TOOLS_DIR
        tools.mkdir(parents=True, exist_ok=True)
        placed = {}
        for ref in ex.get("scripts") or []:
            name = ref["name"]
            if SAFE.search(name) or name.strip(" .") != name:
                raise RuntimeError(f"ชื่อสคริปต์ไม่ถูกต้อง: {name}")
            dest = tools / name
            shutil.copyfile(self._cached(ref), dest)
            os.chmod(dest, stat.S_IREAD)
            placed[name] = dest
        return placed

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
            root = in_dirs.get(port) or (self.dir / "in" / port)
            many = len(pkts) > 1
            for i, pk in enumerate(pkts):
                # several pieces at once (released by an AND / Buffer gate): one sub-folder per piece,
                # named after where it came from, so the box can tell them apart. Pieces from an AND gate
                # are grouped first by the gate leg they came in on: in/<port>/<leg>/<NN-from box>/
                base = root / SAFE.sub("_", f"{i + 1:02d}-{pk.get('from') or 'ชิ้น'}") if many else root
                if many and pk.get("leg"):
                    base = root / SAFE.sub("_", pk["leg"]) / SAFE.sub("_", f"{i + 1:02d}-{pk.get('from') or 'ชิ้น'}")
                base.mkdir(parents=True, exist_ok=True)
                for it in pk["items"]:
                    name = SAFE.sub("_", it.get("name") or it["sha256"][:12])
                    dest = base / name
                    if dest.exists():
                        dest = base / f"{i}-{name}"
                    self.c.get_file(it["sha256"], dest)
                data = pk.get("data")
                if isinstance(data, dict) and isinstance(data.get("text"), str):
                    # typed text from the run dialog becomes a plain file the box can read
                    (base / ("ข้อความ.txt" if many else f"ข้อความ-{i + 1}.txt")).write_text(data["text"], encoding="utf-8")
                elif data is not None:
                    (base / ("_data.json" if many else f"_data-{i + 1}.json")).write_text(
                        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        (self.dir / "ports.json").write_text(json.dumps({
            "inputs": {p["name"]: str(in_dirs[p["id"]].relative_to(self.dir)) for p in box["inputs"]},
            "outputs": {p["name"]: str(out_dirs[p["id"]].relative_to(self.dir)) for p in box["outputs"]},
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        return in_dirs, out_dirs

    def _run_process(self, cmd, shell: bool, timeout: float, stdin: str | None = None) -> None:
        env = {**os.environ, "ANVIL_IN": str(self.dir / "in"), "ANVIL_OUT": str(self.dir / "out"),
               "ANVIL_JOB": self.j["job_id"], "ANVIL_TRACE": self.j["trace"], "PYTHONIOENCODING": "utf-8"}
        log_path = self.dir / "log.txt"
        # output goes straight to a file: a chatty agent would otherwise fill the pipe and hang
        with open(log_path, "wb") as log:
            p = subprocess.Popen(cmd, shell=shell, cwd=self.dir, env=env, stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
                                 stdout=log, stderr=subprocess.STDOUT)
            if stdin:
                p.stdin.write(stdin.encode("utf-8"))
                p.stdin.close()
            start = time.time()
            while p.poll() is None:
                if self.lost.is_set() or time.time() - start > timeout:
                    p.kill()
                    p.wait()
                    raise RuntimeError("หมดเวลา" if not self.lost.is_set() else "ใบจองหลุด หยุดงาน")
                time.sleep(0.2)
        if p.returncode != 0:
            tail = log_path.read_bytes()[-1500:].decode("utf-8", "replace")
            raise RuntimeError(f"คำสั่งจบด้วยรหัส {p.returncode}: {tail}")

    def _run_llm(self, box, ex, in_dirs, out_dirs, tools: dict[str, Path]) -> None:
        def listing(dirs: dict[str, Path], ports: list[dict[str, Any]]) -> str:
            lines = []
            for p in ports:
                d = dirs[p["id"]]
                files = [str(f.relative_to(self.dir)).replace("\\", "/") for f in sorted(d.rglob("*")) if f.is_file()]
                lines.append(f"- พอร์ต \"{p['name']}\" → โฟลเดอร์ {str(d.relative_to(self.dir)).replace(chr(92), '/')}/"
                             + (f" มีไฟล์: {', '.join(files)}" if files else " (ว่าง)"))
            return "\n".join(lines)

        if ex.get("type") == "llm-cli":  # older boxes: a typed task instead of AGENTS.md
            prompt = (ex.get("prompt") or "").strip()
            if not prompt:
                raise RuntimeError("กล่อง AI ยังไม่มีคำสั่งงาน")
            task = f"งานของกล่องนี้:\n{prompt}\n"
        else:
            task = agents_md_block(ex.get("agents_md") or "")
        provider = ex.get("provider") or "codex"
        if tools:
            # Claude may only run commands it is allowed to (below: python); Codex runs anything in its sandbox
            py = "python" if provider == "claude" else sys.executable
            task += (
                f"\nเครื่องมือของกล่องนี้ (สคริปต์ Python อยู่ในโฟลเดอร์ {TOOLS_DIR}/ อ่านอย่างเดียว ห้ามแก้หรือลบ):\n"
                + "\n".join(f"- {TOOLS_DIR}/{name}" for name in tools)
                + f"\nรันสคริปต์ตามที่ AGENTS.md บอก ด้วยคำสั่ง \"{py}\" -X utf8 {TOOLS_DIR}/<ชื่อไฟล์> <ค่าที่ต้องส่ง> "
                "จากโฟลเดอร์งานนี้ แล้วตรวจผลที่สคริปต์ทำให้ถูกต้องก่อนส่งงาน ถ้าสคริปต์ล้มเหลวให้อ่านข้อความผิดพลาดแล้วแก้ค่าที่ส่ง\n"
            )
        guide = (
            f"คุณคือกล่อง \"{box['label']}\" ในสายงานอัตโนมัติ ANVIL ทำงานในโฟลเดอร์ปัจจุบันเท่านั้น\n\n"
            f"ของที่ได้รับ (อ่านอย่างเดียว):\n{listing(in_dirs, box['inputs'])}\n\n"
            f"ที่ส่งผล (เขียนไฟล์ลงที่นี่):\n{listing(out_dirs, box['outputs'])}\n\n"
            "กติกา:\n"
            "1. หนึ่งไฟล์ในโฟลเดอร์ของพอร์ตส่ง = งานหนึ่งชิ้นที่จะถูกส่งต่อตามท่อของพอร์ตนั้น\n"
            "2. เลือกพอร์ตส่งตามความหมายของงาน ถ้ามีหลายพอร์ต (เช่น ผ่าน / ไม่ผ่าน) ให้เขียนลงพอร์ตที่ถูกเท่านั้น\n"
            "3. ตั้งชื่อไฟล์ให้สื่อความ ใช้ .md หรือ .txt สำหรับข้อความ ไฟล์ทั้งหมดเป็น UTF-8 "
            "(ถ้าอ่านหรือเขียนด้วย PowerShell ให้ใส่ -Encoding UTF8 เสมอ)\n"
            "4. ห้ามแก้หรือสร้างไฟล์นอกโฟลเดอร์ out/ ห้ามลบไฟล์ใน in/\n"
            "5. ถ้าข้อมูลไม่พอจะทำงาน ให้เขียนเหตุผลสั้นๆ ลงไฟล์ในพอร์ตที่เหมาะที่สุด แทนการเดา\n"
            "6. ถ้างานบอกให้ให้คะแนนหรือแนบค่า ให้เขียนไฟล์คู่ชื่อ <ชื่อไฟล์ผลลัพธ์>.values.json ไว้ข้างไฟล์ผลลัพธ์ "
            "เช่น ข่าว1.md คู่กับ ข่าว1.md.values.json ที่มีเนื้อหา {\"คะแนน\": 8}\n"
            "7. ถ้าในพอร์ตรับมีโฟลเดอร์ย่อย แต่ละโฟลเดอร์ที่ขึ้นต้นด้วยเลขคือของหนึ่งชิ้น ชื่อบอกว่ามาจากกล่องไหน "
            "ถ้ามีโฟลเดอร์ชื่อเป็นคำ (เช่น บทความ/ รูป/) คือกลุ่มของตามขาที่ส่งเข้ามา\n\n"
            + task
        )
        (self.dir / "_prompt.txt").write_text(guide, encoding="utf-8")
        exe = find_cli(provider)
        if not exe:
            raise RuntimeError(f"เครื่องนี้ไม่มี {provider} CLI")
        timeout = ex.get("timeout") or 1800
        if provider == "claude":
            cmd = [exe, "-p", "--permission-mode", "acceptEdits", "--output-format", "text"]
            if ex.get("model"):
                cmd += ["--model", ex["model"]]
            if tools:
                cmd += ["--allowedTools", "Bash(python:*)"]
            self._run_process(cmd, shell=False, timeout=timeout, stdin=guide)
        else:
            cmd = [exe, "exec", "--skip-git-repo-check", "--ephemeral", "--color", "never",
                   "-s", "workspace-write", "-C", str(self.dir), "-o", str(self.dir / "_last_message.txt")]
            if ex.get("model"):
                cmd += ["-m", ex["model"]]
            if ex.get("effort"):
                cmd += ["-c", f'model_reasoning_effort="{ex["effort"]}"']
            cmd.append("-")
            self._run_process(cmd, shell=False, timeout=timeout, stdin=guide)

    def _collect(self, out_dirs: dict[str, Path]) -> dict[str, list[dict[str, Any]]]:
        """One file (or one sub-folder) in out/<port>/ = one piece. A side file `<name>.values.json`
        attaches values to the piece `<name>` (read by filter gates); it is not sent as a file."""
        outputs: dict[str, list[dict[str, Any]]] = {}
        for port, d in out_dirs.items():
            packets = []
            entries = sorted(d.iterdir(), key=lambda p: p.name)
            values = {}
            for e in entries:
                if e.is_file() and e.name.endswith(".values.json"):
                    try:
                        values[e.name[: -len(".values.json")]] = json.loads(e.read_text(encoding="utf-8-sig"))
                    except ValueError:
                        raise RuntimeError(f"ไฟล์ค่า {e.name} ไม่ใช่ JSON ที่ถูกต้อง")
            for entry in entries:
                if entry.is_file() and entry.name.endswith(".values.json"):
                    continue
                vals = values.get(entry.name, values.get(entry.stem))
                if entry.is_file():
                    packets.append({"items": [self.c.put_file(entry)], "data": {"values": vals} if vals is not None else None})
                elif entry.is_dir():
                    files = [f for f in sorted(entry.rglob("*")) if f.is_file()]
                    items = [self.c.put_file(f) for f in files]
                    for it, f in zip(items, files):
                        it["name"] = str(f.relative_to(entry)).replace("\\", "/")
                    data: dict[str, Any] = {"folder": entry.name}
                    if vals is not None:
                        data["values"] = vals
                    packets.append({"items": items, "data": data})
            if packets:
                outputs[port] = packets
        return outputs


def find_cli(provider: str) -> str | None:
    """Locate the Codex / Claude command line: ANVIL_CODEX / ANVIL_CLAUDE, then PATH, then (Codex only)
    the copy the Codex desktop app installs. The Claude copy inside the Claude desktop app is internal to
    that app, so Claude must be installed on PATH or pointed to with ANVIL_CLAUDE."""
    env = os.environ.get(f"ANVIL_{provider.upper()}")
    if env and Path(env).exists():
        return env
    found = shutil.which(provider)
    if found:
        return found
    if provider == "codex":
        base = Path(os.environ.get("LOCALAPPDATA", "")) / "OpenAI" / "Codex" / "bin"
        cands = list(base.rglob("codex.exe")) if base.exists() else []
        if cands:
            return str(max(cands, key=lambda p: p.stat().st_mtime))
    return None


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
    ap.add_argument("--keep-work", action="store_true", help="keep work folders of finished jobs for inspection")
    ap.add_argument("--no-auto-tags", action="store_true", help="do not add codex/claude tags automatically")
    a = ap.parse_args(argv)

    tags = [t.strip() for t in a.tags.split(",") if t.strip()]
    if not a.no_auto_tags:
        # boxes that use an AI tool only go to machines that actually have it
        tags += [p for p in ("codex", "claude") if p not in tags and find_cli(p)]
    Job.keep = a.keep_work
    host = urllib.parse.urlparse(a.server).netloc.replace(":", "_")
    key_file = Path(a.key_file) if a.key_file else Path.home() / ".anvil" / f"worker-{host}-{a.name}.json"
    wid, key = load_or_register(a.server, a.name, tags, a.slots, a.join_token, key_file)
    c = Client(a.server, key)
    # absolute: tools are started inside the job folder and get these paths again (codex -C / -o)
    workdir = (Path(a.workdir) if a.workdir else Path(tempfile.gettempdir()) / "anvil-work" / wid).resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    Job.cache = workdir / "_cache"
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
