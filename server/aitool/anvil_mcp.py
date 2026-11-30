"""🧰 ANVIL for the team's AI (phase 7 item 189): an MCP server (stdio) that lets Claude or Codex edit a factory on
the owner's ANVIL Server instead of dragging boxes on the team web (owner 21 Nov 2026: "มันทำงานผิด และช้ามาก").

One file, Python's standard library only (the team's machines have Python from the worker installer). Every check
is on the Server (server/anvil/toolchange.py): this file only remembers what was read and tried, so the AI never
has to carry a base, a scope or a request id itself.

    python anvil_mcp.py --setup <unzipped folder>             the zip's installer (step 5): key, files, the apps
    python anvil_mcp.py --uninstall                           takes it all off this machine again
    python anvil_mcp.py --join <ticket> --server <address>   only the key (tests, the owner's pilot)
    python anvil_mcp.py                                       the MCP server (Claude / Codex start it themselves)

The key is kept in <home>/settings.json (DPAPI on Windows, readable by this user only elsewhere); home is
%LOCALAPPDATA%\\ANVIL-AI (Windows), ~/Library/Application Support/ANVIL-AI (Mac), ~/.anvil-ai, or ANVIL_AI_HOME
(the apps start the tool with it). The AI never types or sees it.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

VERSION = "0.5.0"  # toolchange.TOOL_LATEST on the Server says which one the team web gives now
# The name Cloudflare in front of the owner's address lets through (phase 7 item 86: workers were refused, error
# 1010, until the team's dev let this name in); which tool it is goes in X-Anvil-Tool.
USER_AGENT = "ANVIL-worker/1"
PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
RETRIES = 4  # a change whose answer was lost on the way is sent again with the same request id

INSTRUCTIONS = (
    "ANVIL: โรงงานงาน AI แบบกล่องต่อท่อ บน Server ของหัวหน้า · ใช้เครื่องมือเหล่านี้แทนการคุมหน้าจอเว็บทีมเสมอ · "
    "ดูผัง: read_flow (กล่อง เกต กรุ๊ป และท่อทุกเส้น) · check_flow (ข้อผิดของผัง) · history · list_runs / read_run · "
    "ชิ้นงานหนึ่งผ่านสถานีไหนมาบ้าง (ข้ามโรงงานด้วย): read_path · "
    "แก้คำสั่งกล่อง: read_box ก่อน → try_edit_text (ลอง ไม่เปลี่ยนอะไร) → apply_edit_text (ส่งจริง พร้อมเหตุผล) · "
    "กล่องที่ Agent ใช้หลายกล่อง (read_box บอก agent.shared) ต้องบอก agent: this_box = แยกสำเนาให้กล่องนี้ · "
    "all_boxes = แก้ทุกกล่องที่ใช้ · ถามเจ้าของงานก่อนถ้าไม่แน่ใจว่าแบบไหน · "
    "agent.counted เป็น false (ยังนับไม่ครบว่าใช้กี่กล่อง) = ตอนนี้ได้แค่ this_box หรือรอแล้วอ่านใหม่ · "
    "เพิ่ม/ลบกล่อง เพิ่มเกต เพิ่มช่อง ต่อ/ถอดท่อ: try_changes → apply_changes (ชุดเดียวกัน ทั้งชุดหรือไม่เลย · "
    "กล่องที่ลบต้อง read_box ก่อน) · "
    "แก้ไฟล์ของกล่อง (AGENTS.md ทั้งไฟล์ ไฟล์ตัวอย่าง สคริปต์ แบบฟอร์ม ตัวตรวจ): pull_box ลงโฟลเดอร์ว่างในเครื่อง → แก้ไฟล์ในโฟลเดอร์นั้น → "
    "push_box (ส่งเฉพาะที่เปลี่ยน ลองแล้วส่งจริงในครั้งเดียว · try_only=true = ลองอย่างเดียว) · ดึงวันนี้ แก้วันนี้ ส่งวันนี้ "
    "ถ้ากล่องถูกแก้หลังดึง Server จะไม่รับ ให้ดึงใหม่ · "
    "ถ้า Server ไม่รับ ให้อ่านข้อความภาษาไทยที่ตอบมา อ่านใหม่ แล้วค่อยลองใหม่ ห้ามฝืนหรือเดา · "
    "กดรัน สร้างโรงงาน สร้างกรุ๊ป และลบของที่คาอยู่ ทำผ่านเครื่องมือนี้ไม่ได้ ให้บอกเจ้าของงานทำเอง · "
    "ไม่แน่ใจเรื่องกล่อง ท่อ เกต หรือกติกา ให้อ่านคู่มือ-AI.md (anvil_status บอกที่อยู่ของไฟล์)")


# ---------------------------------------------------------------- the key on this machine

def home() -> Path:
    """Where the installer puts the tool, its key and its guide (the apps start the tool with ANVIL_AI_HOME)."""
    if os.environ.get("ANVIL_AI_HOME"):
        return Path(os.environ["ANVIL_AI_HOME"])
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "ANVIL-AI"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "ANVIL-AI"
    return Path.home() / ".anvil-ai"


def _dpapi(data: bytes, protect: bool) -> bytes:
    """Windows: only this user on this machine can open it (copied from server/anvil/secretbox.py: the zip carries
    this one file)."""
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    src, out = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
    crypt = ctypes.windll.crypt32
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    if not fn(ctypes.byref(src), "ANVIL AI tool" if protect else None, None, None, None, 0x1, ctypes.byref(out)):
        raise OSError(ctypes.GetLastError(), "DPAPI ใช้ไม่ได้")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def save_settings(server: str, key: str, at: Path | None = None, **more: Any) -> Path:
    """server, the key (sealed), and what the installer knows: server_id + sheet (to find a new address), key_id,
    member, member_id. Older settings have only server and key: they still work, without finding a new address.
    at: another folder than home (the installer's new set, checked before it goes in: setup)."""
    sealed = ({"dpapi": base64.b64encode(_dpapi(key.encode(), True)).decode()} if os.name == "nt" else {"plain": key})
    p = (at or home()) / "settings.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name("settings.json.part")
    tmp.write_text(json.dumps({"server": server, "key": sealed, **more}, ensure_ascii=False, indent=2), encoding="utf-8")
    if os.name != "nt":
        os.chmod(tmp, 0o600)
    os.replace(tmp, p)
    return p


def load_doc(at: Path | None = None) -> dict[str, Any]:
    """settings.json with the key opened · server without the last /."""
    p = (at or home()) / "settings.json"
    if not p.exists():
        raise ToolFail("ยังไม่ได้ติดตั้งกุญแจของเครื่องมือ AI · ให้เจ้าของเครื่องรันตัวติดตั้งจากชุดที่โหลดจากเว็บทีม")
    doc = json.loads(p.read_text(encoding="utf-8"))
    k = doc["key"]
    key = _dpapi(base64.b64decode(k["dpapi"]), False).decode() if "dpapi" in k else k["plain"]
    return {**doc, "server": doc["server"].rstrip("/"), "key": key}


def load_settings() -> tuple[str, str]:
    doc = load_doc()
    return doc["server"], doc["key"]


def keep_doc(doc: dict[str, Any], at: Path | None = None) -> Path:
    return save_settings(doc["server"], doc["key"], at, **{k: v for k, v in doc.items() if k not in ("server", "key")})


# ---------------------------------------------------------------- the Server

class ToolFail(Exception):
    """A refusal or a problem, in Thai, as the AI should read it."""

    def __init__(self, text: str, status: int = 0, code: str = "", detail: Any = None):
        super().__init__(text)
        self.text, self.status, self.code, self.detail = text, status, code, detail


class Unreachable(OSError):
    """No ANVIL answered at that address: nothing there, or a page that is not ANVIL's (a tunnel closed since).
    An OSError: a change whose answer is lost this way is sent again with the same request id (Tools._send)."""


def call(server: str, key: str | None, method: str, path: str, body: Any = None) -> Any:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    raw = call_raw(server, key, method, path, data, "application/json", "application/json")
    try:
        return json.loads(raw or b"null")
    except ValueError:
        raise Unreachable(f"{server} ตอบ แต่ไม่ใช่ ANVIL") from None


def call_raw(server: str, key: str | None, method: str, path: str, data: bytes | None = None,
             kind: str = "application/octet-stream", accept: str = "application/octet-stream") -> bytes:
    """The bytes of an answer (a box's file, step 2ค) · a refusal as call() says it."""
    headers = {"Accept": accept, "User-Agent": USER_AGENT, "X-Anvil-Tool": VERSION}
    if key:
        headers["X-Anvil-Tool-Key"] = key
    if data is not None:
        headers["Content-Type"] = kind
    req = urllib.request.Request(server + urllib.parse.quote(path, safe="/?&=:%"), data=data, method=method, headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=120) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        try:
            got = json.loads(e.read() or b"null") or {}
        except ValueError:  # an error page that is not ANVIL's (Cloudflare's, for a tunnel closed since)
            raise Unreachable(f"{server} ตอบ {e.code} แต่ไม่ใช่ ANVIL") from None
        if not isinstance(got, dict):
            raise Unreachable(f"{server} ตอบ {e.code} แต่ไม่ใช่ ANVIL") from None
        raise ToolFail(str(got.get("detail") or f"Server ตอบ {e.code}"), e.code, str(got.get("code") or ""),
                       got.get("issues") if "issues" in got else got.get("info")) from None
    except OSError as e:  # URLError too: nothing answered
        raise Unreachable(f"ต่อ {server} ไม่ได้ ({getattr(e, 'reason', e)})") from None
    return raw


def health(server: str) -> dict[str, Any] | None:
    """/api/health of an ANVIL Server there, or None (only ANVIL's own answer counts, as in the worker installer)."""
    try:
        got = call(server.rstrip("/"), None, "GET", "/api/health")
    except (ToolFail, OSError):
        return None
    return got if isinstance(got, dict) and got.get("service") == "anvil" else None


def find_new_address(server_id: str, finder: Path) -> str | None:
    """The owner's address now, from the signed Google Sheet: the finder of the worker installer (it checks the
    row's signature, and that /api/health is this Server), checked here again (same server_id). None = not found."""
    if not server_id or not finder.is_file():
        return None
    try:
        r = subprocess.run([sys.executable, str(finder), server_id], capture_output=True, text=True, timeout=180,
                           encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return None
    lines = [x.strip() for x in (r.stdout or "").splitlines() if x.strip()]
    if r.returncode or not lines:
        return None
    new = lines[-1].rstrip("/")
    h = health(new)
    return new if h and h.get("server_id") == server_id else None


def request(method: str, path: str, body: Any = None) -> Any:
    """A call with this machine's key. The owner's address stopped answering and the installer said to look in the
    Sheet (sheet): the new one, checked (server_id) before the key goes there, then kept (Codex 22 Nov 2026). A
    refusal (suspended, view only …) is ANVIL answering: said at once, no new address looked for."""
    return _keyed(lambda server, key: call(server, key, method, path, body))


def request_raw(method: str, path: str, data: bytes | None = None) -> bytes:
    """request() for a file's bytes (step 2ค: pull_box reads them, push_box uploads them)."""
    return _keyed(lambda server, key: call_raw(server, key, method, path, data))


def _keyed(fn: Any) -> Any:
    doc = load_doc()
    try:
        return fn(doc["server"], doc["key"])
    except Unreachable:
        new = find_new_address(doc.get("server_id") or "", home() / "finder.zip") if doc.get("sheet") else None
        if not new or new == doc["server"]:
            raise
        keep_doc({**doc, "server": new})
        return fn(new, doc["key"])


def q(s: str) -> str:
    return urllib.parse.quote(s, safe="")


# ---------------------------------------------------------------- the tools

class Tools:
    def __init__(self) -> None:
        self.bases: dict[tuple[str, str], dict[str, Any]] = {}  # (factory, box) → base of the last read_box
        self.tried: dict[str, dict[str, Any]] = {}  # what was tried → {base, scope}
        self.unknown: dict[str, str] = {}  # a change sent whose answer never came → its request_id (sent again: the same)

    def anvil_status(self) -> Any:
        me = request("GET", "/api/team/tool/me")
        v = me["versions"]  # this machine's (yours = the version this tool sends)
        me["say"] = (f"เครื่องนี้ใช้รุ่น {v['yours']} · มีรุ่นใหม่ {v['latest']} ให้โหลดชุดใหม่จากเว็บทีม" if v["update"]
                     else f"เครื่องนี้ใช้รุ่น {v['yours']} ซึ่งเป็นรุ่นล่าสุด")
        guide = home() / "คู่มือ-AI.md"
        return {**me, "server": load_settings()[0], **({"guide": str(guide)} if guide.is_file() else {})}

    def list_factories(self) -> Any:
        return request("GET", "/api/team/tool/flows")

    def read_box(self, factory: str, box: str) -> Any:
        got = request("GET", f"/api/team/tool/flows/{q(factory)}/boxes/{q(box)}")
        self.bases[(factory, box)] = got.pop("base")
        return got

    def read_flow(self, factory: str) -> Any:
        return request("GET", f"/api/team/tool/flows/{q(factory)}")

    def check_flow(self, factory: str) -> Any:
        return request("GET", f"/api/team/tool/flows/{q(factory)}/check")

    def history(self, factory: str) -> Any:
        return request("GET", f"/api/team/tool/flows/{q(factory)}/history")

    def list_runs(self, factory: str, limit: int = 20) -> Any:
        return request("GET", f"/api/team/tool/flows/{q(factory)}/runs?limit={int(limit)}")

    def read_run(self, run_id: str, box: str = "") -> Any:
        return request("GET", f"/api/team/tool/runs/{q(run_id)}" + (f"?box={q(box)}" if box else ""))

    def read_path(self, run_id: str, packet: str) -> Any:
        return request("GET", f"/api/team/tool/runs/{q(run_id)}/path?packet={q(packet)}")

    def _changes(self, factory: str, changes: list[Any]) -> tuple[str, dict[str, Any]]:
        """The base of every box whose words change or that goes (as read_box read it), kept here for the AI."""
        need = [c.get("box") for c in changes if isinstance(c, dict) and c.get("do") in ("edit_text", "set_files", "remove_box")]
        base = {}
        for b in dict.fromkeys(need):
            got = self.bases.get((factory, b))
            if got is None:
                raise ToolFail(f"ยังไม่ได้อ่านกล่อง {b} ของโรงงาน {factory} · เรียก read_box ก่อน (กล่องที่แก้คำสั่งหรือจะลบ)")
            base[b] = got
        body = {"base": base, "changes": changes}
        return json.dumps([factory, body], ensure_ascii=False, sort_keys=True), body

    def try_changes(self, factory: str, changes: list[Any]) -> Any:
        k, body = self._changes(factory, changes)
        got = request("POST", f"/api/team/tool/flows/{q(factory)}/changes/try", body)
        if got.get("ok"):
            self.tried[k] = {"scope": got["scope"]}
        return got

    def apply_changes(self, factory: str, changes: list[Any], why: str, rollback: list[Any] | None = None) -> Any:
        k, body = self._changes(factory, changes)
        got = self._send(factory, k, body, why, list(rollback or []), "try_changes")
        for fb in [fb for fb in self.bases if fb[0] == factory]:  # boxes and pipes changed: read again first
            self.bases.pop(fb, None)
        return got

    def _what(self, factory: str, box: str, old: str, new: str, agent: str = "") -> tuple[str, dict[str, Any]]:
        base = self.bases.get((factory, box))
        if base is None:
            raise ToolFail(f"ยังไม่ได้อ่านกล่อง {box} ของโรงงาน {factory} · เรียก read_box ก่อน")
        change = {"do": "edit_text", "box": box, "old": old, "new": new, **({"agent": agent} if agent else {})}
        body = {"base": {box: base}, "changes": [change]}
        return json.dumps([factory, body], ensure_ascii=False, sort_keys=True), body

    def try_edit_text(self, factory: str, box: str, old: str, new: str, agent: str = "") -> Any:
        k, body = self._what(factory, box, old, new, agent)
        got = request("POST", f"/api/team/tool/flows/{q(factory)}/changes/try", body)
        if got.get("ok"):
            self.tried[k] = {"scope": got["scope"]}
        return got

    def apply_edit_text(self, factory: str, box: str, old: str, new: str, why: str, rollback: bool = False, agent: str = "") -> Any:
        k, body = self._what(factory, box, old, new, agent)
        got = self._send(factory, k, body, why, [box] if rollback else [], "try_edit_text")
        self.bases.pop((factory, box), None)  # the box changed: read it again before the next change
        return got

    # ---- the box's files in a folder of this machine (step 2ค)

    def pull_box(self, factory: str, box: str, folder: str) -> Any:
        """The box's AGENTS.md and files into the folder, with what was read (BOX_FILE): push_box sends what changed.
        A draft is never written over: the folder is looked at again right before anything in it is replaced
        (Codex 23 Nov 2026: a file saved while the box was downloading was lost)."""
        at = _folder(folder)
        mark = _mark_of(at)
        self._clean(at, mark, factory, box)
        got = self.read_box(factory, box)
        base = self.bases[(factory, box)]
        want = _wanted(got)
        data = {}
        for rel, sha in want.items():  # every file first: a lost connection writes nothing
            _inside(at, rel)
            data[rel] = (_md_bytes(got["agents_md"]) if rel == AGENTS_MD else
                         request_raw("GET", f"/api/team/tool/flows/{q(factory)}/boxes/{q(box)}/files/{sha}"))
            if _sha(data[rel]) != sha:
                raise ToolFail(f"ไฟล์ {rel} ที่ได้มาไม่ตรงกับในกล่อง (ระหว่างทางเสีย) · ดึงใหม่อีกครั้ง")
        self._clean(at, mark, factory, box)  # again: someone may have saved a file meanwhile
        for rel in (mark or {}).get("files") or {}:
            _inside(at, rel).unlink(missing_ok=True)
        for rel, raw in data.items():
            p = _inside(at, rel)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
        _write_mark(at, {"factory": factory, "box": box, "label": got.get("label"), "type": got.get("type"),
                         "base": base, "places": got.get("places") or {}, "files": want})
        return {"folder": str(at), "label": got.get("label"), "type": got.get("type"), "files": sorted(want),
                "say": "แก้ไฟล์ในโฟลเดอร์นี้ได้เลย แล้วส่งกลับด้วย push_box (ส่งเฉพาะที่เปลี่ยน) · ห้ามแก้ " + BOX_FILE
                       + " · เพิ่ม/ลบไฟล์ได้ใน examples/ กับ scripts/ · form/ กับ check/ แก้ได้แค่เนื้อ"
                       + (" · " + got["agent"]["say"] if (got.get("agent") or {}).get("say") else "")}

    @staticmethod
    def _clean(at: Path, mark: dict[str, Any] | None, factory: str, box: str) -> None:
        """Nothing in the folder that pull_box would lose: a folder of this box with every file as last pulled or
        sent, or an empty one."""
        if mark is not None:
            if (mark.get("factory"), mark.get("box")) != (factory, box):
                raise ToolFail(f"โฟลเดอร์ {at} ดึงกล่อง {mark.get('box')} ของโรงงาน {mark.get('factory')} มาแล้ว · ใช้โฟลเดอร์อื่น")
            if mark.get("sending"):
                raise ToolFail("การส่งครั้งก่อนจากโฟลเดอร์นี้ยังไม่รู้ผล · เรียก push_box อีกครั้ง (ส่งเลขคำขอเดิม งานเกิดครั้งเดียว) ก่อนดึงใหม่")
            changed = _local_changes(at, mark)
            if changed:
                raise ToolFail(f"ในโฟลเดอร์ {at} มีไฟล์ที่แก้แล้วยังไม่ได้ส่ง: {', '.join(changed)} · ส่งก่อนด้วย push_box "
                               "หรือย้ายไปไว้ที่อื่น แล้วค่อยดึงใหม่")
        elif at.exists() and any(not p.name.startswith(".") for p in at.iterdir()):
            raise ToolFail(f"โฟลเดอร์ {at} มีของอยู่แล้ว · ใช้โฟลเดอร์ว่าง (หรือยังไม่มี) ไม่เขียนทับของที่ไม่ได้ดึงมาจากกล่องนี้")

    def push_box(self, factory: str, box: str, folder: str, why: str, agent: str = "", rollback: bool = False,
                 try_only: bool = False) -> Any:
        """ส่งจริง goes with the scope the member was shown (try_only), or, never shown, with what ลอง says now; a
        send whose answer never came is sent again first, with its request id (both kept in the folder's mark, so a
        restart of the app keeps them too · Codex 23 Nov 2026)."""
        at = _folder(folder)
        mark = _mark_of(at)
        if mark is None or (mark.get("factory"), mark.get("box")) != (factory, box):
            raise ToolFail(f"โฟลเดอร์ {at} ไม่ได้ดึงมาจากกล่อง {box} ของโรงงาน {factory} · ดึงด้วย pull_box ก่อน")
        if mark.get("sending"):
            s = mark["sending"]
            got = self._post(factory, at, mark, s)
            return self._after(factory, box, at, {**mark, "sending": None}, got, s["files"], "ส่งครั้งก่อนที่ยังไม่รู้ผล: ")
        if not mark.get("base"):
            raise ToolFail("กล่องนี้มีคนแก้ต่อหลังจากที่คุณส่งครั้งก่อน · ดึงใหม่ด้วย pull_box (ไฟล์ที่ส่งแล้วจะเป็นรุ่นล่าสุดของกล่อง "
                           "ไฟล์ที่แก้หลังส่ง ต้องย้ายออกก่อน) แล้วค่อยแก้ต่อ")
        local = _read_local(at)
        change, uploads = _set_files_of(local, mark, box, agent)
        if change is None:
            return {"nothing": True, "say": "ไม่มีอะไรเปลี่ยน (ไฟล์ในโฟลเดอร์ตรงกับที่ดึงหรือส่งล่าสุดทุกไฟล์) · ไม่ได้ส่งอะไร"}
        for raw in uploads.values():
            request_raw("PUT", f"/api/team/tool/blobs/{_sha(raw)}", raw)
        body = {"base": {box: mark["base"]}, "changes": [change]}
        shown = mark.get("shown") if (mark.get("shown") or {}).get("agent", "") == agent else None
        if try_only or shown is None:
            tried = request("POST", f"/api/team/tool/flows/{q(factory)}/changes/try", body)
            if try_only or not tried.get("ok"):
                if try_only and tried.get("ok"):  # what the member saw: ส่งจริง goes with it, or says what changed
                    _write_mark(at, {**mark, "shown": {"scope": tried["scope"], "touches": tried.get("touches"), "agent": agent}})
                return {**tried, "sent": False, "files_sent": sorted(uploads),
                        **({"say": tried.get("say", "") + " · นี่คือการลองอย่างเดียว ส่งจริงด้วย push_box โดยไม่ใส่ try_only "
                            "(ถ้าสิ่งที่กระทบเปลี่ยนก่อนส่ง Server จะไม่รับ และบอกรายชื่อใหม่)"} if try_only and tried.get("ok") else {})}
            scope = tried["scope"]
        else:
            scope = shown["scope"]
        s = {"request_id": uuid.uuid4().hex, "body": {**body, "why": why, "scope": scope, "rollback": [box] if rollback else []},
             "files": _shas(local)}
        mark = {**mark, "sending": s}
        _write_mark(at, mark)  # before it goes: an answer lost, or the app closed, sends this one again
        try:
            got = self._post(factory, at, mark, s)
        except ToolFail as e:
            if e.code == "SCOPE_CHANGED" and isinstance(e.detail, dict):
                _write_mark(at, {**mark, "sending": None, "shown": {"scope": e.detail.get("scope"), "touches": e.detail.get("touches"), "agent": agent}})
                raise ToolFail("ไม่ได้ส่ง: สิ่งที่การแก้นี้กระทบไม่เหมือนตอนลองแล้ว · ตอนนี้กระทบ "
                               + ", ".join(e.detail.get("touches") or []) + " · บอกเจ้าของงานให้ดูรายชื่อนี้ก่อน "
                               "ถ้ายืนยันแล้วให้เรียก push_box อีกครั้ง (จะส่งตามรายชื่อนี้)", e.status, e.code, e.detail) from None
            raise
        return self._after(factory, box, at, {**mark, "sending": None, "shown": None}, got, s["files"], "")

    def _post(self, factory: str, at: Path, mark: dict[str, Any], s: dict[str, Any]) -> Any:
        """One send of the folder's request (the same id every time until an answer comes): a refusal clears it."""
        path = f"/api/team/tool/flows/{q(factory)}/changes"
        body = {**s["body"], "request_id": s["request_id"]}
        for n in range(RETRIES + 1):
            try:
                return request("POST", path, body)
            except ToolFail as e:
                if e.status != 503 or n == RETRIES:
                    if e.status != 503:  # refused: nothing was done, the folder may send again
                        _write_mark(at, {**mark, "sending": None})
                    raise
            except (urllib.error.URLError, OSError):  # the answer lost on the way: the same id is done once
                if n == RETRIES:
                    raise ToolFail("ต่อ Server ไม่ได้ ส่งซ้ำแล้วก็ไม่ได้ · ยังไม่รู้ว่าแก้แล้วหรือยัง · เรียก push_box อีกครั้ง "
                                   "(ส่งเลขคำขอเดิม งานเกิดครั้งเดียว) · ห้ามดึงใหม่หรือแก้ไฟล์จนกว่าจะรู้ผล") from None
            time.sleep(2 * (n + 1))
        raise AssertionError("unreachable")

    def _after(self, factory: str, box: str, at: Path, mark: dict[str, Any], got: Any, sent: dict[str, str], said: str) -> Any:
        """Sent: the mark keeps the files sent (a pull may go on from them; what was typed after stays a draft) and
        the new base when the box is what was sent (someone wrote it right after: none, pull again first)."""
        self.bases.pop((factory, box), None)
        now = self.read_box(factory, box)
        later = [r for r in _local_changes(at, {"files": sent})]
        if _wanted(now) == sent:
            _write_mark(at, {**mark, "base": self.bases[(factory, box)], "places": now.get("places") or {}, "files": sent})
            say = "ตรงกับกล่องแล้ว แก้ต่อแล้วส่งได้เลย"
        else:
            _write_mark(at, {**mark, "base": None, "files": sent})
            say = "มีคนแก้กล่องนี้ต่อจากคุณทันที · ดึงใหม่ด้วย pull_box ก่อนแก้ต่อ"
        if later:
            say += f" · ไฟล์ที่แก้หลังจากส่ง ยังไม่ได้ส่ง: {', '.join(later)}"
        return {**got, "folder": said + say}

    def _send(self, factory: str, k: str, body: dict[str, Any], why: str, rollback: list[Any], try_name: str) -> Any:
        """ส่งจริง what was tried, with its scope; an answer lost on the way: the same request id again (done once)."""
        tried = self.tried.get(k)
        if tried is None:
            raise ToolFail(f"ยังไม่ได้ลองการแก้นี้ · เรียก {try_name} ด้วยค่าเดียวกันทุกตัวก่อน แล้วดูผลก่อนส่งจริง")
        body = {**body, "why": why, "scope": tried["scope"], "rollback": rollback}
        sent = json.dumps([k, body], ensure_ascii=False, sort_keys=True)
        body["request_id"] = self.unknown.get(sent) or uuid.uuid4().hex  # the same change again: the same id, done once
        path = f"/api/team/tool/flows/{q(factory)}/changes"
        for n in range(RETRIES + 1):
            try:
                got = request("POST", path, body)
                break
            except ToolFail as e:
                if e.status != 503 or n == RETRIES:
                    if e.status == 503:
                        self.unknown[sent] = body["request_id"]
                    else:
                        self.unknown.pop(sent, None)
                    raise
            except (urllib.error.URLError, OSError):  # the answer lost on the way: the same id is done once
                if n == RETRIES:
                    self.unknown[sent] = body["request_id"]
                    raise ToolFail("ต่อ Server ไม่ได้ ส่งซ้ำแล้วก็ไม่ได้ · ยังไม่รู้ว่าแก้แล้วหรือยัง · เรียกเครื่องมือส่งจริงตัวเดิม "
                                   "ด้วยค่าเดิมทุกตัวอีกครั้ง (ส่งเลขคำขอเดิม แก้ได้ครั้งเดียว) อย่าลองใหม่ด้วยค่าอื่น") from None
            time.sleep(2 * (n + 1))
        self.unknown.pop(sent, None)
        self.tried.pop(k, None)
        return got


# ---- the folder of pull_box / push_box (step 2ค)
AGENTS_MD = "AGENTS.md"
BOX_FILE = ".anvil-box.json"  # what was pulled: the box, its base then, its files (sha256): the AI never edits it
PLACES = ("examples", "scripts", "form", "check")  # a folder each; form/ holds the form's schema and its rules
SINGLES = {"form_schema": "form", "form_rules": "form", "check": "check"}  # set_files' key → its folder


def _sha(raw: bytes) -> str:
    import hashlib
    return hashlib.sha256(raw).hexdigest()


def _md_bytes(text: str) -> bytes:
    """AGENTS.md as the box keeps it (a file written on Windows may carry CRLF: the Server's past.text_sha too)."""
    return text.replace("\r\n", "\n").encode("utf-8")


def _md(p: Path) -> bytes:
    return _md_bytes(p.read_bytes().decode("utf-8"))


def _folder(folder: str) -> Path:
    p = Path(os.path.expanduser(folder))
    if not p.is_absolute():
        raise ToolFail("folder ต้องเป็นที่อยู่เต็มของโฟลเดอร์ในเครื่องนี้ เช่น C:\\Users\\ชื่อ\\Documents\\กล่อง หรือ ~/Documents/กล่อง")
    return p


def _rel_ok(rel: Any) -> bool:
    """A path a box's file may have in the folder: AGENTS.md, or <place>/<name> (one name, no way out of it)."""
    if not isinstance(rel, str):
        return False
    parts = rel.split("/")
    if parts == [AGENTS_MD]:
        return True
    return (len(parts) == 2 and parts[0] in PLACES and bool(parts[1]) and parts[1] not in (".", "..")
            and not any(c in parts[1] for c in '\\:<>"|?*\x00'))


def _inside(at: Path, rel: str) -> Path:
    """The file of this path, inside the folder chosen and nowhere else (a changed mark, a link: Codex 23 Nov 2026)."""
    p = at / rel
    if not _rel_ok(rel) or not p.resolve().is_relative_to(at.resolve()):
        raise ToolFail(f"ไฟล์ {rel} อยู่นอกโฟลเดอร์ {at} หรือชื่อไม่ถูก · ไม่ได้แตะอะไร · ดึงกล่องใหม่ลงโฟลเดอร์ว่าง")
    return p


def _mark_of(at: Path) -> dict[str, Any] | None:
    p = at / BOX_FILE
    if not p.is_file():
        return None
    try:
        mark = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(mark, dict) or not isinstance(mark.get("files"), dict) or not all(_rel_ok(r) for r in mark["files"]):
            raise ValueError
        return mark
    except ValueError:
        raise ToolFail(f"ไฟล์ {BOX_FILE} ในโฟลเดอร์ {at} เสีย (ห้ามแก้ไฟล์นี้) · ดึงกล่องใหม่ลงโฟลเดอร์ว่าง") from None


def _write_mark(at: Path, mark: dict[str, Any]) -> None:
    p = at / BOX_FILE
    tmp = p.with_name(BOX_FILE + ".part")
    tmp.write_text(json.dumps(mark, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def _wanted(got: dict[str, Any]) -> dict[str, str]:
    """read_box's files as the folder has them: {path in the folder: sha256}."""
    out: dict[str, str] = {}
    if isinstance(got.get("agents_md"), str):
        out[AGENTS_MD] = _sha(_md_bytes(got["agents_md"]))
    pl = got.get("places") or {}
    for key in ("examples", "scripts"):
        for f in pl.get(key) or []:
            out[f"{key}/{f['name']}"] = f["sha256"]
    for key, place in SINGLES.items():
        if isinstance(pl.get(key), dict):
            out[f"{place}/{pl[key]['name']}"] = pl[key]["sha256"]
    return out


def _scan(at: Path) -> tuple[dict[str, Path], list[str]]:
    """The folder's files that can be sent, and those in no place that can (a name starting with . is not looked at:
    the mark, .DS_Store of a Mac · a link, or a file that is not inside the folder, is in no place)."""
    files, bad = {}, []
    if not at.exists():
        return files, bad
    root = at.resolve()
    for p in sorted(at.rglob("*")):
        rel = p.relative_to(at).parts
        if any(x.startswith(".") for x in rel) or (p.is_dir() and not p.is_symlink()):
            continue
        name = "/".join(rel)
        if _rel_ok(name) and not p.is_symlink() and p.resolve().is_relative_to(root):
            files[name] = p
        else:
            bad.append(name)
    return files, bad


def _read_local(at: Path) -> dict[str, bytes]:
    """Every file to send, read once (AGENTS.md as the box keeps it)."""
    files, bad = _scan(at)
    if bad:
        raise ToolFail(f"ไฟล์เหล่านี้อยู่ผิดที่ ส่งไม่ได้: {', '.join(bad)} · ที่ที่ส่งได้: AGENTS.md, examples/, scripts/, form/, check/ "
                       "(ไฟล์หรือโฟลเดอร์ที่ชื่อขึ้นต้นด้วย . ไม่ถูกส่ง · ลิงก์ไม่ถูกส่ง) · ย้ายออกไปไว้นอกโฟลเดอร์นี้")
    return {rel: (_md(p) if rel == AGENTS_MD else p.read_bytes()) for rel, p in files.items()}


def _shas(local: dict[str, bytes]) -> dict[str, str]:
    return {rel: _sha(raw) for rel, raw in local.items()}


def _local_changes(at: Path, mark: dict[str, Any]) -> list[str]:
    files, bad = _scan(at)
    local = {rel: _sha(_md(p) if rel == AGENTS_MD else p.read_bytes()) for rel, p in files.items()}
    old = mark["files"]
    return sorted({*bad, *(r for r in set(local) | set(old) if local.get(r) != old.get(r))})


def _set_files_of(raw: dict[str, bytes], mark: dict[str, Any], box: str, agent: str) -> tuple[dict[str, Any] | None, dict[str, bytes]]:
    """The folder (read once) against what was pulled or last sent: the set_files change of what differs (None:
    nothing does), and the files with a content the box did not have then, uploaded first. The AGENTS.md is text,
    not a stored file: an example with its very bytes is uploaded too (Codex 23 Nov 2026)."""
    local, old, places = _shas(raw), mark["files"], mark.get("places") or {}
    if local == old:
        return None, {}
    change: dict[str, Any] = {"do": "set_files", "box": box}
    if (AGENTS_MD in old) != (AGENTS_MD in local):
        raise ToolFail("ลบ AGENTS.md ไม่ได้ (แก้เนื้อได้)" if AGENTS_MD in old else f"กล่องนี้ (แบบ {mark.get('type')}) ไม่มี AGENTS.md · เอาไฟล์นั้นออก")
    if local.get(AGENTS_MD) != old.get(AGENTS_MD):
        change["agents_md"] = raw[AGENTS_MD].decode("utf-8")
    sets: dict[str, Any] = {}
    part = lambda m, key: {r.split("/", 1)[1]: s for r, s in m.items() if r.startswith(key + "/")}  # noqa: E731
    for key in ("examples", "scripts"):
        o, n = part(old, key), part(local, key)
        if o == n:
            continue
        if key not in places:
            raise ToolFail(f"กล่องนี้ (แบบ {mark.get('type')}) ไม่มี {key}/ · เอาโฟลเดอร์นั้นออก")
        order = [f["name"] for f in places[key]]
        names = [x for x in order if x in n] + sorted(x for x in n if x not in order)
        sets[key] = [{"name": x, "sha256": n[x]} for x in names]
    for place in ("form", "check"):
        o, n = part(old, place), part(local, place)
        if o == n:
            continue
        if set(o) != set(n):
            raise ToolFail(f"{place}/ เพิ่ม ลบ หรือเปลี่ยนชื่อไฟล์ไม่ได้ (แก้ได้แค่เนื้อ) · ไฟล์ที่ควรมี: {', '.join(sorted(o)) or 'ไม่มี'}")
        for key, pl in SINGLES.items():
            name = (places.get(key) or {}).get("name")
            if pl == place and name in n and n[name] != o[name]:
                sets[key] = {"name": name, "sha256": n[name]}
    if sets:
        change["files"] = sets
    elif "agents_md" not in change:
        return None, {}
    if agent:
        change["agent"] = agent
    had = {s for r, s in old.items() if r != AGENTS_MD}  # the box's stored files then
    uploads = {rel: raw[rel] for rel, s in local.items() if rel != AGENTS_MD and s not in had}
    return change, uploads


AGENT_ARG = {"type": "string", "enum": ["this_box", "all_boxes"],
             "description": "ใส่เฉพาะเมื่อ read_box บอกว่า Agent ใช้หลายกล่อง (agent.shared): this_box = แยกสำเนาให้กล่องนี้แล้วแก้ที่สำเนา "
                            "(กล่องอื่นไม่เปลี่ยน) · all_boxes = แก้ Agent ตัวนี้ ทุกกล่องที่ใช้เปลี่ยนตาม · Agent ใช้กล่องเดียว = ไม่ต้องใส่ "
                            "· agent.counted เป็น false = ใส่ได้แค่ this_box"}

TOOLS = [
    {"name": "anvil_status", "description": "ฉันคือใคร สิทธิ์อะไร และเครื่องมือรุ่นนี้ยังใช้ได้ไหม (เรียกก่อนเริ่มงาน)",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "list_factories", "description": "โรงงานที่หัวหน้าเปิดให้ทีม (แก้ได้แค่โรงงานเหล่านี้)",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "read_box", "description": "อ่านกล่อง: คำสั่ง AGENTS.md ไฟล์ ช่องเข้าออก Agent ที่ใช้ และใครกำลังแก้อยู่ · ต้องอ่านก่อนแก้ทุกครั้ง",
     "inputSchema": {"type": "object", "properties": {
         "factory": {"type": "string", "description": "ชื่อโรงงาน ตรงตาม list_factories"},
         "box": {"type": "string", "description": "รหัสกล่อง (id) ไม่ใช่ชื่อที่เห็นบนจอ"}},
         "required": ["factory", "box"], "additionalProperties": False}},
    {"name": "try_edit_text", "description": "ลองแก้ AGENTS.md ของกล่อง: คำเดิม (ต้องเจอที่เดียวพอดี) เป็นคำใหม่ · ไม่เปลี่ยนอะไร บอกว่าจะกระทบอะไร มีข้อผิดใหม่ไหม",
     "inputSchema": {"type": "object", "properties": {
         "factory": {"type": "string"}, "box": {"type": "string"},
         "old": {"type": "string", "description": "คำเดิม ลอกจาก read_box ให้ตรงทุกตัวอักษร"},
         "new": {"type": "string", "description": "คำใหม่"},
         "agent": AGENT_ARG},
         "required": ["factory", "box", "old", "new"], "additionalProperties": False}},
    {"name": "apply_edit_text", "description": "ส่งการแก้ที่ลองแล้วจริง (ค่าเดียวกับ try_edit_text ทุกตัว) พร้อมเหตุผลที่ลงประวัติ · rollback=true เฉพาะเมื่อเจ้าของงานสั่งให้ย้อนกลับไปรุ่นเก่า",
     "inputSchema": {"type": "object", "properties": {
         "factory": {"type": "string"}, "box": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"},
         "why": {"type": "string", "description": "แก้เพราะอะไร (ภาษาไทย สั้นๆ)"},
         "rollback": {"type": "boolean", "description": "ตั้งใจย้อนรุ่น (ค่าปกติ false)"},
         "agent": AGENT_ARG},
         "required": ["factory", "box", "old", "new", "why"], "additionalProperties": False}},
    {"name": "read_flow", "description": "อ่านผังแบบย่อ: กรุ๊ป กล่อง เกต (รหัส ชื่อ ช่องเข้าออก ใครถือ) และท่อทุกเส้นแบบ ต้นทาง → ปลายทาง · อ่านก่อนเพิ่ม/ลบ/ต่อท่อ",
     "inputSchema": {"type": "object", "properties": {"factory": {"type": "string"}}, "required": ["factory"], "additionalProperties": False}},
    {"name": "check_flow", "description": "ตรวจผังตอนนี้ (ตัวตรวจเดียวกับจอหัวหน้า): ข้อผิด คำเตือน",
     "inputSchema": {"type": "object", "properties": {"factory": {"type": "string"}}, "required": ["factory"], "additionalProperties": False}},
    {"name": "history", "description": "ใครแก้อะไรในโรงงานนี้ล่าสุด 50 รายการ",
     "inputSchema": {"type": "object", "properties": {"factory": {"type": "string"}}, "required": ["factory"], "additionalProperties": False}},
    {"name": "list_runs", "description": "รอบรันล่าสุดของโรงงานนี้ (อ่านอย่างเดียว กดรันไม่ได้)",
     "inputSchema": {"type": "object", "properties": {"factory": {"type": "string"},
                                                      "limit": {"type": "integer", "description": "กี่รอบ (1–50 ปกติ 20)"}},
                     "required": ["factory"], "additionalProperties": False}},
    {"name": "read_run", "description": "รอบรันหนึ่ง: สถานะ จำนวนงานต่อกล่อง ข้อผิด · ใส่ box = ของที่กล่องนั้นทำในรอบนี้ (ข้อความยาวถูกตัด)",
     "inputSchema": {"type": "object", "properties": {"run_id": {"type": "string"}, "box": {"type": "string", "description": "รหัสกล่อง (ไม่ใส่ก็ได้)"}},
                     "required": ["run_id"], "additionalProperties": False}},
    {"name": "read_path", "description": (
        "🧭 เส้นทางของชิ้นงานหนึ่ง เรียงจากต้นทางถึงชิ้นนี้ ข้ามโรงงานด้วย: แต่ละสถานีทำออกมาเป็นไฟล์อะไร (sha256) ข้อมูล รอบที่ผ่านกล่องนั้น "
        "ลองกี่ครั้ง เวลา token · packet = รหัสชิ้น (pk_…) จาก read_run box=…"),
     "inputSchema": {"type": "object", "properties": {"run_id": {"type": "string"}, "packet": {"type": "string", "description": "รหัสชิ้นงาน pk_…"}},
                     "required": ["run_id", "packet"], "additionalProperties": False}},
    {"name": "try_changes", "description": (
        "ลองแก้ผังหลายอย่างในชุดเดียว ไม่เปลี่ยนอะไร บอกว่าจะเพิ่ม/ลบอะไร มีข้อผิดใหม่ไหม · changes = รายการ object ตาม do: "
        "{do:add_box, key, label, group(รหัสกรุ๊ป หรือ null=ชั้นบนสุด), inputs:[ชื่อช่อง], outputs:[ชื่อช่อง], agents_md(คำสั่ง หรือ null=กล่องเปล่า)} · "
        "{do:add_gate, key, gate(receive|send|or|xor|and|filter|memory|store|delay|timeout|buffer|valve), label, group, config:{}} · "
        "{do:remove_box, box} (read_box ก่อน) · {do:add_port, box, side(in|out), name} · "
        "{do:connect, from:{box, port}, to:{box, port}, max_hops(ใส่เมื่อท่อวน)} · {do:disconnect, from:{box, port}, to:{box, port}} · "
        "{do:edit_text, box, old, new, agent(this_box|all_boxes เฉพาะ Agent ที่ใช้หลายกล่อง)} · "
        "จัดผัง: {do:add_group, key, label, detail, group(null=ชั้นบนสุด), x, y, w, h (x y ไม่ใส่ = วางให้)} · "
        "{do:move_into, box(กล่อง เกต หรือกรุ๊ป), group(null=ชั้นบนสุด), x, y} (ท่อของมันไปที่เดิมทุกเส้น Server วางท่อผ่านขอบกรุ๊ปให้) · "
        "{do:rename, box, label, detail} · {do:rename_port, box, side(in|out), port, name} · {do:remove_port, box, side, port} (ถอดท่อก่อนในชุดเดียวกัน) · "
        "{do:set_fail_port, box, port(ช่องส่ง หรือ null)} · {do:place, items:[{box, x, y, w, h}]} (w h เฉพาะกรุ๊ป/สติกเกอร์) · "
        "add_port ใช้กับกรุ๊ปได้ · group ของ add_box/add_gate ใช้ key ของกรุ๊ปที่เพิ่มในชุดนี้ได้ · "
        "box = รหัสกล่อง หรือ key ของกล่องที่เพิ่มก่อนหน้าในชุดนี้ · port = ชื่อช่อง (ถ้าซ้ำใช้รหัสช่อง) · ทั้งชุดเข้าพร้อมกัน ไม่ต้องให้ใครออกจากผัง"),
     "inputSchema": {"type": "object", "properties": {"factory": {"type": "string"},
                                                      "changes": {"type": "array", "items": {"type": "object"}}},
                     "required": ["factory", "changes"], "additionalProperties": False}},
    {"name": "apply_changes", "description": "ส่งชุดที่ลองแล้วจริง (changes เดียวกับ try_changes ทุกตัว) พร้อมเหตุผลที่ลงประวัติ · ทั้งชุดหรือไม่เลย · คำตอบบอกรหัสของกล่องใหม่ (made)",
     "inputSchema": {"type": "object", "properties": {"factory": {"type": "string"},
                                                      "changes": {"type": "array", "items": {"type": "object"}},
                                                      "why": {"type": "string", "description": "แก้เพราะอะไร (ภาษาไทย สั้นๆ)"},
                                                      "rollback": {"type": "array", "items": {"type": "string"},
                                                                   "description": "รหัสกล่องที่ตั้งใจย้อนรุ่น (ปกติไม่ใส่)"}},
                     "required": ["factory", "changes", "why"], "additionalProperties": False}},
    {"name": "pull_box", "description": (
        "ดึงไฟล์ของกล่องลงโฟลเดอร์ในเครื่องนี้: AGENTS.md · examples/ (ไฟล์ตัวอย่าง) · scripts/ (สคริปต์ .py) · form/ (แบบฟอร์ม) · "
        "check/ (ตัวตรวจหลังงาน) · ใช้โฟลเดอร์ว่างหรือที่ยังไม่มี (ดึงซ้ำลงโฟลเดอร์เดิมได้ ถ้ายังไม่ได้แก้อะไร)"),
     "inputSchema": {"type": "object", "properties": {
         "factory": {"type": "string"}, "box": {"type": "string", "description": "รหัสกล่อง (id)"},
         "folder": {"type": "string", "description": "ที่อยู่เต็มของโฟลเดอร์ในเครื่องนี้ (สร้างให้ถ้ายังไม่มี)"}},
         "required": ["factory", "box", "folder"], "additionalProperties": False}},
    {"name": "push_box", "description": (
        "ส่งไฟล์ที่แก้ในโฟลเดอร์ของ pull_box กลับเข้ากล่อง: เทียบกับที่ดึงมา ส่งเฉพาะที่เปลี่ยน ลองก่อนแล้วส่งจริง (ทั้งหมดหรือไม่เลย) · "
        "เพิ่ม/ลบไฟล์ได้ใน examples/ กับ scripts/ · form/ กับ check/ แก้ได้แค่เนื้อ · ไม่มีอะไรเปลี่ยน = ไม่ส่ง"),
     "inputSchema": {"type": "object", "properties": {
         "factory": {"type": "string"}, "box": {"type": "string"}, "folder": {"type": "string"},
         "why": {"type": "string", "description": "แก้เพราะอะไร (ภาษาไทย สั้นๆ)"},
         "agent": AGENT_ARG,
         "rollback": {"type": "boolean", "description": "ตั้งใจย้อนกลับไปรุ่นเก่า (ค่าปกติ false)"},
         "try_only": {"type": "boolean", "description": "true = ลองอย่างเดียว บอกผลโดยไม่ส่งจริง"}},
         "required": ["factory", "box", "folder", "why"], "additionalProperties": False}},
]


# ---------------------------------------------------------------- MCP over stdio

def args_wrong(tool: dict[str, Any], args: Any) -> str | None:
    """The arguments as the tool's inputSchema says, exactly (a "false" that is a string is not false: rollback)."""
    if not isinstance(args, dict):
        return "arguments ต้องเป็น object"
    props, need = tool["inputSchema"]["properties"], tool["inputSchema"].get("required") or []
    kinds = {"string": str, "boolean": bool, "integer": int, "array": list}
    for k in need:
        if k not in args:
            return f"ขาด {k}"
    for k, v in args.items():
        if k not in props:
            return f"ไม่รู้จัก {k}"
        if type(v) is not kinds[props[k]["type"]]:
            return f"{k} ต้องเป็น {props[k]['type']} (ได้ {type(v).__name__}: {json.dumps(v, ensure_ascii=False)[:40]})"
    return None


def handle(tools: Tools, msg: dict[str, Any]) -> dict[str, Any] | None:
    mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if mid is None:
        return None  # a notification (initialized, cancelled): nothing to answer
    if method == "initialize":
        want = params.get("protocolVersion")
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": want if want in PROTOCOLS else PROTOCOLS[0], "capabilities": {"tools": {}},
            "serverInfo": {"name": "anvil", "version": VERSION}, "instructions": INSTRUCTIONS}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        tool = next((t for t in TOOLS if t["name"] == name), None)
        if tool is None:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"ไม่มีเครื่องมือ {name}"}}
        wrong = args_wrong(tool, args)
        try:
            if wrong:
                raise ToolFail(f"ค่าที่ส่งมาไม่ถูก: {wrong}")
            out, bad = getattr(tools, name)(**args), False
        except ToolFail as e:
            out, bad = {"refused": e.text, "code": e.code, **({"detail": e.detail} if e.detail else {})}, True
        except TypeError as e:
            out, bad = {"refused": f"ค่าที่ส่งมาไม่ครบหรือเกิน: {e}"}, True
        except OSError as e:  # Unreachable too: the tool goes on (it stopped on the first one before 0.3.0)
            out, bad = {"refused": f"ต่อ Server ของหัวหน้าไม่ได้: {e} · เครื่องหัวหน้าอาจปิดอยู่ รอสักครู่แล้วลองใหม่ "
                                   "ถ้ายังไม่ได้ให้บอกเจ้าของงาน", "code": "UNREACHABLE"}, True
        text = json.dumps(out, ensure_ascii=False, indent=1)
        return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": text}], "isError": bad}}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"ไม่รู้จัก {method}"}}


def serve() -> None:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    tools = Tools()
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "อ่านข้อความไม่ได้"}}
        else:
            out = handle(tools, msg) if isinstance(msg, dict) else None
        if out is not None:
            sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def join(ticket: str, server: str) -> None:
    server = server.rstrip("/")
    got = call(server, None, "POST", "/api/team/tool/join", {"ticket": ticket})
    p = save_settings(server, got["key"])
    print(f"ติดตั้งกุญแจเครื่องมือ AI ของ {got['member']} แล้ว ({p})")


# ---------------------------------------------------------------- install on this machine (item 189 step 5)
# The zip's scripts (ติดตั้ง / ถอนการติดตั้ง, Windows and Mac) only find Python, then come here: one way for both
# systems. Plan: data/เครื่องมือAIทีม/แผนขั้น5.md, with Codex's answers (22 Nov 2026):
#   - which app can take the tool is known before the ticket is used (Python 3.10 has no tomllib: see _codex_plan)
#   - an app's settings: a copy first (<name>.ก่อนANVIL, once), the rest kept as it is, only our "anvil" touched;
#     an "anvil" that is not ours, or a file that cannot be read = not touched, the member is told what to put in
#   - ours = its ANVIL_AI_HOME is this home (and, in Codex's config.toml written by hand, between our two marks)
#   - the same machine again: the key it has goes on when it still works for the same Server and the same member
#     (member_id: a kit of B never goes on with A's key), and the kit's ticket is taken back; the new set is checked
#     (anvil_status through the tool, as the apps start it) beside home before home or an app changes, then the old
#     key is taken back · the end says each app as it is (ready, to be put in by hand, not chosen)
#   - uninstall takes back only this machine's key; the Server not reached = said, and that the key still works

AUTO = bool(os.environ.get("ANVIL_INSTALL_YES"))  # tests: answer yes to every question
START_FILE = "เริ่ม.json"
COPIED = ("anvil_mcp.py", "คู่มือ-AI.md", "finder.zip")
BACKUP = ".ก่อนANVIL"
MARK_START = "# >>> ANVIL เครื่องมือ AI (ตัวติดตั้งดูแลส่วนนี้ ตั้งแต่บรรทัดนี้ถึงบรรทัดปิด)"
MARK_END = "# <<< ANVIL เครื่องมือ AI"


class SetupFail(Exception):
    """The installer stops here, with this reason for the member (Thai)."""


def say(text: str = "") -> None:
    print(text, flush=True)


def ask(text: str) -> bool:
    if AUTO:
        return True
    try:
        a = input(f"\n{text}\nพิมพ์ y แล้วกด Enter = ใช่ · กด Enter เฉยๆ = ไม่: ")
    except EOFError:
        return False
    return a.strip().lower() in ("y", "yes")


def _same_path(a: Any, b: Path) -> bool:
    try:
        return os.path.normcase(os.path.normpath(str(a))) == os.path.normcase(os.path.normpath(str(b)))
    except (TypeError, ValueError):
        return False


def _ours(entry: Any) -> bool:
    """An app's "anvil" entry that this installer made: somewhere in it, env ANVIL_AI_HOME = this home."""
    if isinstance(entry, dict):
        env = entry.get("env")
        if isinstance(env, dict) and _same_path(env.get("ANVIL_AI_HOME"), home()):
            return True
        return any(_ours(v) for v in entry.values())
    if isinstance(entry, list):
        return any(_ours(v) for v in entry)
    return False


def _entry(at: Path | None = None) -> dict[str, Any]:
    """How an app starts the tool: this Python, the tool in home, ANVIL_AI_HOME (at: the new set, for its check)."""
    at = at or home()
    return {"command": sys.executable, "args": [str(at / "anvil_mcp.py")], "env": {"ANVIL_AI_HOME": str(at)}}


def _read(path: Path) -> str | None:
    """The file as it is, byte for byte (its line ends too: uninstall puts back exactly what was there)."""
    return path.read_bytes().decode("utf-8") if path.exists() else None


def _write(path: Path, text: str) -> None:
    backup = path.with_name(path.name + BACKUP)
    if path.exists() and not backup.exists():
        shutil.copy2(path, backup)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(text.encode("utf-8"))
    os.replace(tmp, path)


# ---- the Claude app (Codex 22 Nov 2026: its chat and its Code tab both read claude_desktop_config.json)

def claude_configs() -> list[Path]:
    """claude_desktop_config.json of every Claude app folder on this machine ([] = no Claude app). Codex 22 Nov 2026:
    the Microsoft Store app's folder in its package is a fallback only (not seen on a real Store app yet), and when
    both are there, the one the app opens (Settings → Developer → Edit Config) is the one: told, never guessed."""
    if os.environ.get("ANVIL_CLAUDE_CONFIG"):  # tests: files of their own (os.pathsep between · no folder = no app)
        found = [Path(x) for x in os.environ["ANVIL_CLAUDE_CONFIG"].split(os.pathsep) if x]
        return [p for p in found if p.parent.is_dir()]
    if os.name == "nt":
        roaming = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "Claude"
        local = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Packages"
        store = [d / "LocalCache" / "Roaming" / "Claude" for d in (sorted(local.glob("Claude_*")) if local.is_dir() else [])]
        return [d / "claude_desktop_config.json" for d in (roaming, *store) if d.is_dir()]
    d = (Path.home() / "Library" / "Application Support" / "Claude" if sys.platform == "darwin"
         else Path.home() / ".config" / "Claude")
    return [d / "claude_desktop_config.json"] if d.is_dir() else []


def _claude_doc(path: Path) -> dict[str, Any]:
    text = _read(path)
    if text is None or not text.strip():
        return {}
    doc = json.loads(text.lstrip("﻿"))
    if not isinstance(doc, dict) or not isinstance(doc.get("mcpServers", {}), dict):
        raise ValueError("ไม่ใช่ไฟล์ตั้งค่าแบบที่แอป Claude ใช้")
    return doc


def _claude_plan() -> dict[str, Any]:
    paths = claude_configs()
    if not paths:
        return {"app": "Claude", "how": "absent"}
    if len(paths) > 1:
        return {"app": "Claude", "how": "manual", "path": " หรือ ".join(map(str, paths)),
                "why": "เครื่องนี้มีไฟล์ตั้งค่าของแอป Claude มากกว่าหนึ่งที่ จึงไม่เดาว่าแอปใช้ไฟล์ไหน · "
                       "เปิดแอป Claude → Settings → Developer → Edit Config ไฟล์ที่เปิดขึ้นมาคือไฟล์ที่ใช้"}
    path = paths[0]
    try:
        doc = _claude_doc(path)
    except (OSError, ValueError) as e:
        return {"app": "Claude", "how": "manual", "path": path, "why": f"อ่านไฟล์ตั้งค่าของแอป Claude ไม่ออก ({e})"}
    have = doc.get("mcpServers", {}).get("anvil")
    if have is not None and not _ours(have):
        return {"app": "Claude", "how": "manual", "path": path, "why": "แอป Claude มีรายการชื่อ anvil ที่ไม่ได้มาจากตัวติดตั้งนี้อยู่แล้ว"}
    return {"app": "Claude", "how": "file", "path": path}


def _claude_put(plan: dict[str, Any]) -> str:
    doc = _claude_doc(plan["path"])
    doc["mcpServers"] = {**doc.get("mcpServers", {}), "anvil": _entry()}
    _write(plan["path"], json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
    return f"แอป Claude: ลงแล้ว ({plan['path']})"


def _claude_take() -> str:
    return "\n".join(x for x in map(_claude_take_from, claude_configs()) if x)


def _claude_take_from(path: Path) -> str:
    if not path.exists():
        return ""
    try:
        doc = _claude_doc(path)
    except (OSError, ValueError) as e:
        return f"แอป Claude: อ่านไฟล์ตั้งค่าไม่ออก ไม่ได้แตะ ({e}) · ถ้ามีรายการ anvil ให้ลบเองในไฟล์ {path}"
    have = doc.get("mcpServers", {}).get("anvil")
    if have is None:
        return ""
    if not _ours(have):
        return "แอป Claude: รายการ anvil ที่มีไม่ได้มาจากตัวติดตั้งนี้ ไม่ได้แตะ"
    servers = {k: v for k, v in doc["mcpServers"].items() if k != "anvil"}
    rest = {k: v for k, v in doc.items() if k != "mcpServers"}
    _write(path, json.dumps({**rest, **({"mcpServers": servers} if servers else {})}, ensure_ascii=False, indent=2) + "\n")
    return "แอป Claude: เอารายการ anvil ออกแล้ว"


# ---- the Codex app and Codex CLI (one settings: CODEX_HOME/config.toml · Codex 22 Nov 2026: the CLI first)

def codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def codex_cli() -> str | None:
    """The codex command, or None. ANVIL_CODEX_CLI (tests): a command to use, or "none"."""
    given = os.environ.get("ANVIL_CODEX_CLI")
    if given:
        return None if given == "none" else given
    return shutil.which("codex")


def _tomllib() -> Any:
    """tomllib (Python 3.11+), or None. ANVIL_AI_NO_TOMLLIB (tests only): as on a machine with Python 3.10."""
    if os.environ.get("ANVIL_AI_NO_TOMLLIB"):
        return None
    try:
        import tomllib  # type: ignore[import-not-found]
        return tomllib
    except ImportError:
        return None


_ANVIL_TABLE = re.compile(r'^\s*\[\s*mcp_servers\s*\.\s*(anvil|"anvil"|\'anvil\')\s*[\].]', re.M)
_ANVIL_KEY = re.compile(r'^\s*(anvil|"anvil")\s*=', re.M)


def _without_block(text: str) -> tuple[str, bool]:
    """config.toml without our marked part, and whether it was there."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, x in enumerate(lines) if x.rstrip("\r\n") == MARK_START), None)
    if start is None:
        return text, False
    end = next((i for i in range(start, len(lines)) if lines[i].rstrip("\r\n") == MARK_END), None)
    if end is None:
        raise ValueError("ส่วนของ ANVIL ใน config.toml ไม่มีบรรทัดปิด (มีคนแก้ไฟล์)")
    return "".join(lines[:start] + lines[end + 1:]), True


def _block() -> str:
    e = _entry()
    t = lambda s: json.dumps(s, ensure_ascii=False)  # noqa: E731 - a JSON string is a TOML basic string
    return (f"{MARK_START}\n[mcp_servers.anvil]\ncommand = {t(e['command'])}\nargs = [{t(e['args'][0])}]\n\n"
            f"[mcp_servers.anvil.env]\nANVIL_AI_HOME = {t(e['env']['ANVIL_AI_HOME'])}\n{MARK_END}\n")


def _cli(cli: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([cli, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)


def _cli_get(cli: str) -> Any:
    """codex mcp get anvil --json: the entry, None = not there · ValueError = this codex cannot say."""
    r = _cli(cli, "mcp", "get", "anvil", "--json")
    if r.returncode:
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        raise ValueError("codex mcp get ตอบแบบที่อ่านไม่ได้") from None


def _codex_plan() -> dict[str, Any]:
    cli, cfg = codex_cli(), codex_home() / "config.toml"
    if not cli and not codex_home().is_dir():
        return {"app": "Codex", "how": "absent"}
    try:
        text = _read(cfg)
        rest, _mine = _without_block(text or "")
    except (OSError, UnicodeDecodeError, ValueError) as e:
        return {"app": "Codex", "how": "manual", "path": cfg, "why": f"อ่าน {cfg} ไม่ออก ({e})"}
    named = bool(_ANVIL_TABLE.search(rest) or (re.search(r"^\s*\[\s*mcp_servers\s*\]", rest, re.M) and _ANVIL_KEY.search(rest)))
    if cli:
        try:
            have = _cli_get(cli)
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            return {"app": "Codex", "how": "manual", "path": cfg, "why": f"ถามคำสั่ง codex ไม่ได้ ({e})"}
        if have is not None and not _ours(have):
            return {"app": "Codex", "how": "manual", "path": cfg, "why": "Codex มีรายการชื่อ anvil ที่ไม่ได้มาจากตัวติดตั้งนี้อยู่แล้ว"}
        if have is None and named:  # in the file, yet codex does not show it: which one it is cannot be told
            return {"app": "Codex", "how": "manual", "path": cfg, "why": f"{cfg} มีรายการ anvil ที่คำสั่ง codex อ่านไม่ได้"}
        return {"app": "Codex", "how": "cli", "cli": cli, "path": cfg}
    if named:
        return {"app": "Codex", "how": "manual", "path": cfg, "why": "Codex มีรายการชื่อ anvil ที่ไม่ได้มาจากตัวติดตั้งนี้อยู่แล้ว"}
    if text is not None and text.strip() and _tomllib() is None:
        # Codex 22 Nov 2026: tomllib came with Python 3.11; on 3.10 a settings file already there is not checked
        # after writing, so it is not written at all (an empty or missing one is written whole, by us)
        return {"app": "Codex", "how": "manual", "path": cfg,
                "why": "Python ของเครื่องนี้เก่ากว่า 3.11 จึงตรวจไฟล์ตั้งค่าของ Codex หลังแก้ไม่ได้ และเครื่องนี้ไม่มีคำสั่ง codex"}
    return {"app": "Codex", "how": "file", "path": cfg}


def _codex_put(plan: dict[str, Any]) -> str:
    if plan["how"] == "cli":
        cli = plan["cli"]
        if _cli_get(cli) is not None:
            _cli(cli, "mcp", "remove", "anvil")
        e = _entry()
        r = _cli(cli, "mcp", "add", "anvil", "--env", f"ANVIL_AI_HOME={e['env']['ANVIL_AI_HOME']}", "--", e["command"], *e["args"])
        got = _cli_get(cli) if r.returncode == 0 else None
        if not _ours(got) or e["args"][0] not in json.dumps(got, ensure_ascii=False).replace("\\\\", "\\"):
            if got is not None:
                _cli(cli, "mcp", "remove", "anvil")
            raise SetupFail(f"codex mcp add ไม่สำเร็จ ({(r.stderr or r.stdout).strip()[:300]})")
        return "แอป Codex: ลงแล้ว (ผ่านคำสั่ง codex)"
    cfg = plan["path"]
    text = _read(cfg) or ""
    rest, _ = _without_block(text)
    new = rest + ("\n" if rest and not rest.endswith("\n") else "") + _block()
    toml = _tomllib()
    if toml is not None:
        try:
            got = toml.loads(new)["mcp_servers"]["anvil"]
            if not _ours(got):
                raise ValueError("อ่านกลับแล้วไม่ใช่ของเรา")
        except (ValueError, KeyError, TypeError) as e:
            raise SetupFail(f"แก้ {cfg} แล้วอ่านกลับไม่ได้ จึงไม่ได้เขียน ({e})") from None
    _write(cfg, new)
    return f"แอป Codex: ลงแล้ว ({cfg})"


def _codex_take() -> str:
    cli, cfg = codex_cli(), codex_home() / "config.toml"
    said = []
    try:
        text = _read(cfg)
        if text is not None:
            rest, mine = _without_block(text)
            if mine:
                if rest.strip():
                    _write(cfg, rest)
                else:
                    cfg.unlink()
                said.append("แอป Codex: เอาส่วนของ ANVIL ออกจาก config.toml แล้ว")
    except (OSError, ValueError) as e:
        said.append(f"แอป Codex: อ่าน {cfg} ไม่ออก ไม่ได้แตะ ({e})")
    if cli:
        try:
            have = _cli_get(cli)
            if have is not None and _ours(have):
                _cli(cli, "mcp", "remove", "anvil")
                said.append("แอป Codex: เอารายการ anvil ออกแล้ว (ผ่านคำสั่ง codex)")
            elif have is not None:
                said.append("แอป Codex: รายการ anvil ที่มีไม่ได้มาจากตัวติดตั้งนี้ ไม่ได้แตะ")
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            said.append(f"แอป Codex: ถามคำสั่ง codex ไม่ได้ ({e})")
    return "\n".join(said)


def _by_hand(plan: dict[str, Any]) -> str:
    """What the member puts in an app themselves, when the installer may not."""
    e = _entry()
    if plan["app"] == "Claude":
        snippet = json.dumps({"mcpServers": {"anvil": e}}, ensure_ascii=False, indent=2)
        return (f"แอป Claude: ไม่ได้ลงให้ เพราะ{plan['why']}\n  ให้เปิดไฟล์ {plan['path']} แล้วใส่รายการ anvil นี้ใน mcpServers "
                f"(หรือส่งข้อความนี้ให้หัวหน้าช่วย):\n{snippet}")
    return (f"แอป Codex: ไม่ได้ลงให้ เพราะ{plan['why']}\n  ให้เพิ่ม MCP server ในแอป Codex เอง: ชื่อ anvil · คำสั่ง {e['command']} · "
            f"อาร์กิวเมนต์ {e['args'][0]} · ตัวแปร ANVIL_AI_HOME = {e['env']['ANVIL_AI_HOME']}\n  หรือใส่ส่วนนี้ท้าย {plan['path']}:\n{_block()}")


# ---- the key and the check through the tool itself

def _status_through_tool(at: Path | None = None) -> dict[str, Any]:
    """anvil_status as an app runs it: the tool in home (or the new set at), started with the app's command, over
    stdio."""
    e = _entry(at)
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": PROTOCOLS[1], "capabilities": {},
                                                                           "clientInfo": {"name": "anvil-setup", "version": VERSION}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "anvil_status", "arguments": {}}}]
    r = subprocess.run([e["command"], *e["args"]], input="".join(json.dumps(m) + "\n" for m in msgs), capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=300, env={**os.environ, **e["env"]})
    for line in (r.stdout or "").splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if m.get("id") == 2:
            res = m.get("result") or {}
            got = json.loads(res["content"][0]["text"])
            if res.get("isError"):
                raise ToolFail(got.get("refused") or "ลองเรียกเครื่องมือแล้วไม่ผ่าน", 0, got.get("code") or "")
            return got
    raise ToolFail(f"ลองเรียกเครื่องมือแล้วไม่ตอบ ({(r.stderr or '').strip()[-300:]})")


def _address(start: dict[str, Any], kit: Path) -> str:
    """The owner's address, checked before a ticket or a key goes there (same server_id)."""
    server, sid = str(start["server"]).rstrip("/"), str(start["server_id"])
    h = health(server)
    if not h and start.get("sheet"):
        say(f"ที่อยู่ในชุดนี้ ({server}) ต่อไม่ได้แล้ว · กำลังหาที่อยู่ใหม่ของเครื่องหัวหน้า …")
        new = find_new_address(sid, kit / "finder.zip")
        if new:
            server, h = new, health(new)
            say(f"เจอที่อยู่ใหม่: {server}")
    if not h:
        raise SetupFail(f"ต่อเครื่องหัวหน้าไม่ได้ ({server}) · เครื่องหัวหน้าปิดอยู่ หรือยังไม่ได้เปิดทางเข้าจากบ้านอื่น "
                        "ให้หัวหน้าเปิดเครื่อง แล้วรันตัวติดตั้งนี้อีกครั้ง")
    if h.get("server_id") != sid:
        raise SetupFail(f"ที่อยู่ {server} ไม่ใช่เครื่อง ANVIL ของหัวหน้าคนนี้ ไม่ทำต่อ")
    return server


def _doc_at(at: Path) -> dict[str, Any] | None:
    try:
        return load_doc(at)
    except (ToolFail, OSError, ValueError, KeyError):
        return None


def new_set() -> Path:
    """The new set while it is checked (setup), beside home: the set in home goes on working until this one passed
    (Codex 22 Nov 2026) · left there when the check did not pass, so the next run goes on with its key."""
    return home().with_name(home().name + ".ใหม่")


OURS = (*COPIED, "settings.json")  # the files the installer looks after, in home and in the new set


def _clear(folder: Path) -> list[str]:
    """Only the files the installer looks after (and their .part), then the folder if nothing else is left in it
    (Codex 22 Nov 2026: a folder is never taken by its name alone)."""
    gone = []
    for name in OURS:
        for f in (folder / name, folder / (name + ".part")):
            if f.is_file():
                f.unlink()
                gone.append(f.name)
    try:
        folder.rmdir()
    except OSError:
        pass
    return gone


def _key_for(server: str, start: dict[str, Any], doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """doc, when its key still works on this Server for the member of the kit (member_id, which never changes ·
    Codex 22 Nov 2026: a kit of B on a machine with A's key went on as A, with A's rights) · that member suspended =
    said at once."""
    if not doc or doc.get("server_id") != start["server_id"] or not doc.get("key"):
        return None
    try:
        me = call(server, doc["key"], "GET", "/api/team/tool/me")
    except ToolFail as e:
        if e.status == 403 and doc.get("member_id") == start["member_id"]:
            raise SetupFail(e.text) from None
        return None
    except OSError as e:
        raise SetupFail(f"ต่อเครื่องหัวหน้าไม่ได้ระหว่างติดตั้ง ({e}) · ยังไม่ได้เปลี่ยนอะไร รันตัวติดตั้งนี้อีกครั้ง") from None
    return doc if isinstance(me, dict) and me.get("member_id") == start["member_id"] else None


def _without_ticket(start_path: Path, start: dict[str, Any]) -> None:
    """The unzipped copy only (the zip itself is no use once the Server took or dropped its ticket)."""
    try:
        start_path.write_text(json.dumps({k: v for k, v in start.items() if k != "ticket"}, ensure_ascii=False, indent=2),
                              encoding="utf-8")
    except OSError:
        pass


def setup(kit: Path) -> int:
    start_path = kit / START_FILE
    try:
        start = json.loads(start_path.read_text(encoding="utf-8"))
        for k in ("server", "server_id", "sheet", "member", "member_id"):
            start[k]
    except (OSError, ValueError, KeyError, TypeError):
        raise SetupFail(f"อ่าน {start_path} ไม่ได้ · แตก zip ทั้งโฟลเดอร์ก่อน แล้วรันตัวติดตั้งในโฟลเดอร์นั้น") from None
    say(f"ติดตั้งเครื่องมือ AI ของ ANVIL ให้ {start['member']}")
    say(f"ที่ลง: {home()}")

    # 1. which apps (before the ticket: Codex 22 Nov 2026)
    chosen, by_hand, declined = [], [], []
    for p in (_claude_plan(), _codex_plan()):
        if p["how"] == "absent":
            say(f"ไม่เจอแอป {p['app']} ในเครื่องนี้")
        elif p["how"] == "manual":
            by_hand.append(p)
            say(f"แอป {p['app']}: ลงให้เองไม่ได้ ({p['why']}) · จะบอกวิธีใส่เองตอนท้าย")
        elif ask(f"ลงเครื่องมือ ANVIL ให้แอป {p['app']} ไหม?"):
            chosen.append(p)
        else:
            declined.append(p)
    if not chosen and not by_hand:
        raise SetupFail("ไม่ได้ลงให้แอปไหนเลย จึงยังไม่ได้ใช้ตั๋ว · ลงแอป Claude หรือแอป Codex ก่อน แล้วรันตัวติดตั้งนี้อีกครั้ง")

    # 2. the owner's machine, then the key: one this machine has for the same member (a new set a run before left,
    #    whose key the ticket already gave, then the set in home), else the ticket
    server = _address(start, kit)
    old, left = _doc_at(home()), _doc_at(new_set())
    have = _key_for(server, start, left) or _key_for(server, start, old)
    if have is not None:
        say("ใช้กุญแจเดิมของเครื่องนี้ต่อ")
    else:
        if not start.get("ticket"):
            raise SetupFail("ตั๋วในชุดนี้ใช้ไปแล้ว · โหลดชุดใหม่จากเว็บทีม แล้วรันตัวติดตั้งของชุดใหม่")
        try:
            have = call(server, None, "POST", "/api/team/tool/join", {"ticket": start["ticket"]})
        except ToolFail as e:
            raise SetupFail(e.text) from None
        except OSError as e:
            raise SetupFail(f"ต่อเครื่องหัวหน้าไม่ได้ตอนใช้ตั๋ว ({e}) · รันตัวติดตั้งนี้อีกครั้ง") from None
    doc = {"server": server, "key": have["key"], "server_id": start["server_id"], "sheet": bool(start["sheet"]),
           "key_id": have.get("key_id"), "member": start["member"], "member_id": start["member_id"]}

    # 3. the new set beside home, its key first (a key the ticket gave is never lost: a run that stops after this
    #    goes on with it), then asked through the tool as an app runs it, before home or an app changes
    ns = new_set()
    ns.mkdir(parents=True, exist_ok=True)
    keep_doc(doc, ns)  # .part, then in place at once: a key a run before left there stays until this one is written
    joined = have is not left and have is not old
    if joined:
        _without_ticket(start_path, start)  # the Server took it
    for name in COPIED:
        tmp = ns / (name + ".part")
        shutil.copyfile(kit / name, tmp)
        os.replace(tmp, ns / name)
    try:
        me = _status_through_tool(ns)
    except (ToolFail, OSError, subprocess.SubprocessError) as e:
        text = e.text if isinstance(e, ToolFail) else str(e)
        raise SetupFail(f"ลองเรียกเครื่องมือชุดใหม่แล้วไม่ผ่าน: {text}\n  ยังไม่ได้แตะแอปไหน"
                        + (" และชุดเดิมของเครื่องนี้ยังใช้ได้เหมือนเดิม" if old else "")
                        + " · กุญแจเก็บไว้แล้ว รันตัวติดตั้งนี้อีกครั้งเมื่อพร้อม ไม่ต้องโหลดชุดใหม่") from None
    if me.get("member_id") != start["member_id"]:
        # not expected (the key's member_id was asked before): stopped before an app changes · the key this run got
        # is taken back, one a set here uses is kept (Codex 22 Nov 2026)
        note = ""
        if joined:
            try:
                call(server, doc["key"], "POST", "/api/team/tool/key/drop")
                _clear(ns)
                note = " · ถอนกุญแจที่เพิ่งได้คืนแล้ว"
            except (ToolFail, OSError):
                note = " · ยังถอนกุญแจที่เพิ่งได้ที่ Server ไม่สำเร็จ ให้หัวหน้าระงับ"
        raise SetupFail(f"เครื่องมือตอบว่าเป็น {me.get('name')} ไม่ใช่ {start['member']} เจ้าของชุดนี้ จึงไม่ติดตั้ง"
                        f"{note} · บอกหัวหน้า")

    # 4. the new set in home, then the apps
    home().mkdir(parents=True, exist_ok=True)
    for name in (*COPIED, "settings.json"):
        os.replace(ns / name, home() / name)
    _clear(ns)
    ready = []
    for p in chosen:
        try:
            say((_claude_put if p["app"] == "Claude" else _codex_put)(p))
            ready.append(p["app"])
        except (SetupFail, OSError, ValueError, subprocess.SubprocessError) as e:
            by_hand.append({**p, "why": str(e)})

    # 5. what is no use now: this machine's other keys (only those), and the kit's ticket when a key went on
    for d in {d["key"]: d for d in (old, left) if d and d.get("key") and d["key"] != doc["key"]}.values():
        try:
            call(server if d.get("server_id") == start["server_id"] else d["server"], d["key"], "POST", "/api/team/tool/key/drop")
        except ToolFail as e:
            if e.status != 401:  # 401: gone already
                say(f"ถอนกุญแจเก่าของเครื่องนี้ที่ Server ไม่ได้ ({e.text})")
        except OSError:
            say("ถอนกุญแจเก่าของเครื่องนี้ที่ Server ไม่ได้ (ต่อไม่ได้) · ยังใช้ได้อยู่จนหัวหน้าระงับ")
    if (have is left or have is old) and start.get("ticket"):
        try:
            call(server, doc["key"], "POST", "/api/team/tool/ticket/drop", {"ticket": start["ticket"]})
            _without_ticket(start_path, start)
        except (ToolFail, OSError):
            say("ยกเลิกตั๋วของชุดนี้ที่ Server ไม่ได้ · ตั๋วจะหมดอายุเองใน 7 วัน อย่าส่ง zip นี้ให้ใคร")

    # 6. each app as it is now (Codex 22 Nov 2026: "Claude พร้อมใช้ · Codex รอตั้งค่าเอง")
    for p in by_hand:
        say()
        say(_by_hand(p))
    say()
    say(f"กุญแจของ {me.get('name')} ({me.get('role_label') or me.get('role')}) ใช้ได้ · {me.get('say')}")
    say("แต่ละแอป: " + " · ".join([f"{a} พร้อมใช้" for a in ready] + [f"{p['app']} รอตั้งค่าเอง" for p in by_hand]
                                   + [f"{p['app']} ไม่ได้ลง (เลือกไม่ลง)" for p in declined]))
    ask_ai = "พิมพ์ถาม AI ว่า \"เช็กเครื่องมือ ANVIL\""
    if ready:
        say(f"ปิดแอป {' / '.join(ready)} แล้วเปิดใหม่ จากนั้น{ask_ai}")
    if by_hand:
        names = " / ".join(p["app"] for p in by_hand)
        say(("ยังไม่มีแอปไหนพร้อมใช้ · " if not ready else "")
            + f"ขั้นที่ต้องทำเอง: ใส่รายการ anvil ให้แอป {names} ตามข้างบน (หรือส่งข้อความนี้ให้หัวหน้าช่วย) "
            f"แล้วปิดแอปนั้นแล้วเปิดใหม่ จากนั้น{ask_ai}")
    return 0


def uninstall() -> int:
    said = [x for x in (_claude_take(), _codex_take()) if x]
    old, left = _doc_at(home()), _doc_at(new_set())  # left: a new set a run that stopped left · its key goes too
    not_dropped = "ยังถอนกุญแจที่ Server ไม่สำเร็จ สิทธิ์ของกุญแจนั้นยังอยู่ · บอกหัวหน้าให้ระงับ ถ้าไม่ใช้แล้ว"
    for d, what in ((left, "ของชุดที่ค้าง"), (old, "ของเครื่องนี้")):
        if not d or (d is left and old and left["key"] == old["key"]):
            continue
        try:
            call(d["server"], d["key"], "POST", "/api/team/tool/key/drop")
            said.append(f"ถอนกุญแจ{what}ที่ Server แล้ว")
        except ToolFail as e:
            said.append(f"กุญแจ{what}ใช้ไม่ได้อยู่แล้ว" if e.status == 401 else f"{not_dropped} ({e.text})")
        except OSError:
            said.append(f"ต่อ Server ของหัวหน้าไม่ได้ · {not_dropped}")
    _clear(new_set())
    removed = _clear(home())
    said.append(f"ลบไฟล์ในเครื่องแล้ว: {', '.join(removed) or 'ไม่มี'} ({home()})")
    for line in said:
        say(line)
    return 0


USAGE = ("ใช้: python anvil_mcp.py --setup <โฟลเดอร์ที่แตก zip> · --uninstall · --join <ตั๋ว> --server <ที่อยู่>  "
         "หรือ  python anvil_mcp.py")

if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--join" and sys.argv[3] == "--server":
        try:
            join(sys.argv[2], sys.argv[4])
        except ToolFail as e:
            sys.exit(f"ไม่สำเร็จ: {e.text}")
    elif len(sys.argv) in (2, 3) and sys.argv[1] in ("--setup", "--uninstall"):
        if sys.argv[1] == "--setup" and len(sys.argv) != 3:
            sys.exit(USAGE)
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
        try:
            sys.exit(setup(Path(sys.argv[2]).resolve()) if sys.argv[1] == "--setup" else uninstall())
        except SetupFail as e:
            sys.exit(f"\nX ไม่สำเร็จ: {e}")
    elif len(sys.argv) == 1:
        serve()
    else:
        sys.exit(USAGE)
