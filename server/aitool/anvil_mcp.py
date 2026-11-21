"""🧰 ANVIL for the team's AI (phase 7 item 189): an MCP server (stdio) that lets Claude or Codex edit a factory on
the owner's ANVIL Server instead of dragging boxes on the team web (owner 21 Nov 2026: "มันทำงานผิด และช้ามาก").

One file, Python's standard library only (the team's machines have Python from the worker installer). Every check
is on the Server (server/anvil/toolchange.py): this file only remembers what was read and tried, so the AI never
has to carry a base, a scope or a request id itself.

    python anvil_mcp.py --join <ticket> --server <address>   once: trade the zip's ticket for this machine's key
    python anvil_mcp.py                                       the MCP server (Claude / Codex start it themselves)

The key is kept in <home>/settings.json (DPAPI on Windows, readable by this user only elsewhere); home is
~/.anvil-ai, or ANVIL_AI_HOME. The AI never types or sees it.
"""

from __future__ import annotations

import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

VERSION = "0.2.1"  # toolchange.TOOL_LATEST on the Server says which one the team web gives now
# The name Cloudflare in front of the owner's address lets through (phase 7 item 86: workers were refused, error
# 1010, until the team's dev let this name in); which tool it is goes in X-Anvil-Tool.
USER_AGENT = "ANVIL-worker/1"
PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
RETRIES = 4  # a change whose answer was lost on the way is sent again with the same request id

INSTRUCTIONS = (
    "ANVIL: โรงงานงาน AI แบบกล่องต่อท่อ บน Server ของหัวหน้า · ใช้เครื่องมือเหล่านี้แทนการคุมหน้าจอเว็บทีมเสมอ · "
    "ดูผัง: read_flow (กล่อง เกต กรุ๊ป และท่อทุกเส้น) · check_flow (ข้อผิดของผัง) · history · list_runs / read_run · "
    "แก้คำสั่งกล่อง: read_box ก่อน → try_edit_text (ลอง ไม่เปลี่ยนอะไร) → apply_edit_text (ส่งจริง พร้อมเหตุผล) · "
    "กล่องที่ Agent ใช้หลายกล่อง (read_box บอก agent.shared) ต้องบอก agent: this_box = แยกสำเนาให้กล่องนี้ · "
    "all_boxes = แก้ทุกกล่องที่ใช้ · ถามเจ้าของงานก่อนถ้าไม่แน่ใจว่าแบบไหน · "
    "agent.counted เป็น false (ยังนับไม่ครบว่าใช้กี่กล่อง) = ตอนนี้ได้แค่ this_box หรือรอแล้วอ่านใหม่ · "
    "เพิ่ม/ลบกล่อง เพิ่มเกต เพิ่มช่อง ต่อ/ถอดท่อ: try_changes → apply_changes (ชุดเดียวกัน ทั้งชุดหรือไม่เลย · "
    "กล่องที่ลบต้อง read_box ก่อน) · "
    "ถ้า Server ไม่รับ ให้อ่านข้อความภาษาไทยที่ตอบมา อ่านใหม่ แล้วค่อยลองใหม่ ห้ามฝืนหรือเดา · "
    "กดรัน สร้างโรงงาน สร้างกรุ๊ป และลบของที่คาอยู่ ทำผ่านเครื่องมือนี้ไม่ได้ ให้บอกเจ้าของงานทำเอง")


# ---------------------------------------------------------------- the key on this machine

def home() -> Path:
    return Path(os.environ.get("ANVIL_AI_HOME") or Path.home() / ".anvil-ai")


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


def save_settings(server: str, key: str) -> Path:
    sealed = ({"dpapi": base64.b64encode(_dpapi(key.encode(), True)).decode()} if os.name == "nt" else {"plain": key})
    p = home() / "settings.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name("settings.json.part")
    tmp.write_text(json.dumps({"server": server, "key": sealed}, indent=2), encoding="utf-8")
    if os.name != "nt":
        os.chmod(tmp, 0o600)
    os.replace(tmp, p)
    return p


def load_settings() -> tuple[str, str]:
    p = home() / "settings.json"
    if not p.exists():
        raise ToolFail("ยังไม่ได้ติดตั้งกุญแจของเครื่องมือ AI · ให้เจ้าของเครื่องรันตัวติดตั้งจากชุดที่โหลดจากเว็บทีม")
    doc = json.loads(p.read_text(encoding="utf-8"))
    k = doc["key"]
    key = _dpapi(base64.b64decode(k["dpapi"]), False).decode() if "dpapi" in k else k["plain"]
    return doc["server"].rstrip("/"), key


# ---------------------------------------------------------------- the Server

class ToolFail(Exception):
    """A refusal or a problem, in Thai, as the AI should read it."""

    def __init__(self, text: str, status: int = 0, code: str = "", detail: Any = None):
        super().__init__(text)
        self.text, self.status, self.code, self.detail = text, status, code, detail


def call(server: str, key: str | None, method: str, path: str, body: Any = None) -> Any:
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT, "X-Anvil-Tool": VERSION}
    if key:
        headers["X-Anvil-Tool-Key"] = key
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(server + urllib.parse.quote(path, safe="/?&=:%"), data=data, method=method, headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=120) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        try:
            got = json.loads(e.read() or b"null") or {}
        except ValueError:
            got = {}
        raise ToolFail(str(got.get("detail") or f"Server ตอบ {e.code}"), e.code, str(got.get("code") or ""),
                       got.get("issues") if "issues" in got else got.get("info")) from None


def q(s: str) -> str:
    return urllib.parse.quote(s, safe="")


# ---------------------------------------------------------------- the tools

class Tools:
    def __init__(self) -> None:
        self.bases: dict[tuple[str, str], dict[str, Any]] = {}  # (factory, box) → base of the last read_box
        self.tried: dict[str, dict[str, Any]] = {}  # what was tried → {base, scope}
        self.unknown: dict[str, str] = {}  # a change sent whose answer never came → its request_id (sent again: the same)

    def _server(self) -> tuple[str, str]:
        return load_settings()

    def anvil_status(self) -> Any:
        server, key = self._server()
        me = call(server, key, "GET", "/api/team/tool/me")
        v = me["versions"]
        me["say"] = (f"มีเครื่องมือรุ่นใหม่ {v['latest']} ให้โหลดชุดใหม่จากเว็บทีม" if v["update"] else "เครื่องมือเป็นรุ่นล่าสุด")
        return {**me, "server": server}

    def list_factories(self) -> Any:
        server, key = self._server()
        return call(server, key, "GET", "/api/team/tool/flows")

    def read_box(self, factory: str, box: str) -> Any:
        server, key = self._server()
        got = call(server, key, "GET", f"/api/team/tool/flows/{q(factory)}/boxes/{q(box)}")
        self.bases[(factory, box)] = got.pop("base")
        return got

    def read_flow(self, factory: str) -> Any:
        server, key = self._server()
        return call(server, key, "GET", f"/api/team/tool/flows/{q(factory)}")

    def check_flow(self, factory: str) -> Any:
        server, key = self._server()
        return call(server, key, "GET", f"/api/team/tool/flows/{q(factory)}/check")

    def history(self, factory: str) -> Any:
        server, key = self._server()
        return call(server, key, "GET", f"/api/team/tool/flows/{q(factory)}/history")

    def list_runs(self, factory: str, limit: int = 20) -> Any:
        server, key = self._server()
        return call(server, key, "GET", f"/api/team/tool/flows/{q(factory)}/runs?limit={int(limit)}")

    def read_run(self, run_id: str, box: str = "") -> Any:
        server, key = self._server()
        return call(server, key, "GET", f"/api/team/tool/runs/{q(run_id)}" + (f"?box={q(box)}" if box else ""))

    def _changes(self, factory: str, changes: list[Any]) -> tuple[str, dict[str, Any]]:
        """The base of every box whose words change or that goes (as read_box read it), kept here for the AI."""
        need = [c.get("box") for c in changes if isinstance(c, dict) and c.get("do") in ("edit_text", "remove_box")]
        base = {}
        for b in dict.fromkeys(need):
            got = self.bases.get((factory, b))
            if got is None:
                raise ToolFail(f"ยังไม่ได้อ่านกล่อง {b} ของโรงงาน {factory} · เรียก read_box ก่อน (กล่องที่แก้คำสั่งหรือจะลบ)")
            base[b] = got
        body = {"base": base, "changes": changes}
        return json.dumps([factory, body], ensure_ascii=False, sort_keys=True), body

    def try_changes(self, factory: str, changes: list[Any]) -> Any:
        server, key = self._server()
        k, body = self._changes(factory, changes)
        got = call(server, key, "POST", f"/api/team/tool/flows/{q(factory)}/changes/try", body)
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
        server, key = self._server()
        k, body = self._what(factory, box, old, new, agent)
        got = call(server, key, "POST", f"/api/team/tool/flows/{q(factory)}/changes/try", body)
        if got.get("ok"):
            self.tried[k] = {"scope": got["scope"]}
        return got

    def apply_edit_text(self, factory: str, box: str, old: str, new: str, why: str, rollback: bool = False, agent: str = "") -> Any:
        k, body = self._what(factory, box, old, new, agent)
        got = self._send(factory, k, body, why, [box] if rollback else [], "try_edit_text")
        self.bases.pop((factory, box), None)  # the box changed: read it again before the next change
        return got

    def _send(self, factory: str, k: str, body: dict[str, Any], why: str, rollback: list[Any], try_name: str) -> Any:
        """ส่งจริง what was tried, with its scope; an answer lost on the way: the same request id again (done once)."""
        server, key = self._server()
        tried = self.tried.get(k)
        if tried is None:
            raise ToolFail(f"ยังไม่ได้ลองการแก้นี้ · เรียก {try_name} ด้วยค่าเดียวกันทุกตัวก่อน แล้วดูผลก่อนส่งจริง")
        body = {**body, "why": why, "scope": tried["scope"], "rollback": rollback}
        sent = json.dumps([k, body], ensure_ascii=False, sort_keys=True)
        body["request_id"] = self.unknown.get(sent) or uuid.uuid4().hex  # the same change again: the same id, done once
        path = f"/api/team/tool/flows/{q(factory)}/changes"
        for n in range(RETRIES + 1):
            try:
                got = call(server, key, "POST", path, body)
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
    {"name": "try_changes", "description": (
        "ลองแก้ผังหลายอย่างในชุดเดียว ไม่เปลี่ยนอะไร บอกว่าจะเพิ่ม/ลบอะไร มีข้อผิดใหม่ไหม · changes = รายการ object ตาม do: "
        "{do:add_box, key, label, group(รหัสกรุ๊ป หรือ null=ชั้นบนสุด), inputs:[ชื่อช่อง], outputs:[ชื่อช่อง], agents_md(คำสั่ง หรือ null=กล่องเปล่า)} · "
        "{do:add_gate, key, gate(receive|send|or|xor|and|filter|memory|store|delay|timeout|buffer|valve), label, group, config:{}} · "
        "{do:remove_box, box} (read_box ก่อน) · {do:add_port, box, side(in|out), name} · "
        "{do:connect, from:{box, port}, to:{box, port}, max_hops(ใส่เมื่อท่อวน)} · {do:disconnect, from:{box, port}, to:{box, port}} · "
        "{do:edit_text, box, old, new, agent(this_box|all_boxes เฉพาะ Agent ที่ใช้หลายกล่อง)} · box = รหัสกล่อง หรือ key ของกล่องที่เพิ่มก่อนหน้าในชุดนี้ · port = ชื่อช่อง (ถ้าซ้ำใช้รหัสช่อง)"),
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


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--join" and sys.argv[3] == "--server":
        try:
            join(sys.argv[2], sys.argv[4])
        except ToolFail as e:
            sys.exit(f"ไม่สำเร็จ: {e.text}")
    elif len(sys.argv) == 1:
        serve()
    else:
        sys.exit("ใช้: python anvil_mcp.py --join <ตั๋ว> --server <ที่อยู่>  หรือ  python anvil_mcp.py")
