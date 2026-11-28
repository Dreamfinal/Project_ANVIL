"""Control panels on the server: read the two panel blobs, build "AGENTS.md ที่ใช้จริง" (one place for
both the preview and publishing, so they always match), and attach it to a published flow version."""

from __future__ import annotations

import hashlib
import json
import threading
from collections import OrderedDict
from typing import Any, Callable

from .compile import AGENTS_MD_LONG
from .panel import MAX_BYTES, SCHEMA, Builder, PanelError, check_panel, order_groups

BUILT_SCHEMA = "anvil-built/1"
# phase 7 10B: the "Main" group, one set of controls every Agent has (owner 9 Nov 2026: "เป็นหมวดที่ทุก
# Agents มีเหมือนกันหมด ใช้ร่วมกันทุกตัว"). Kept once in settings; each box keeps its own values for them.
MAIN_GROUP = "Main"
MAIN_SETTING = "panel_main"


def main_ref(db) -> dict[str, Any] | None:
    """The controls file of the Main group, or None when it has none (the team web replaces this)."""
    try:
        doc = db["settings"].find_one({"_id": MAIN_SETTING})
    except Exception:  # noqa: BLE001 - no database: no Main group
        return None
    ref = (doc or {}).get("controls")
    return ref if isinstance(ref, dict) and ref.get("sha256") and (doc or {}).get("count", 1) else None
_cache: "OrderedDict[str, dict[str, Any]]" = OrderedDict()  # a few recent builds: compile runs on every edit
_cache_lock = threading.Lock()
CACHE_SIZE = 16


def read_blob(db, digest: str) -> bytes:
    """A panel's file, with the panel's size limit and its own words when it is not there.
    Read from the bucket here, not through blobs.read like everywhere else: the team web bundles this file without
    blobs.py (test_compile: the bundled files import only each other) and puts its own read_blob in place. A read
    is safe from the sweep of unused files; storing goes through blobs.py (attach_built's `put`)."""
    import gridfs
    try:
        stream = gridfs.GridFSBucket(db, bucket_name="blobs").open_download_stream_by_name(digest)
    except gridfs.errors.NoFile:
        raise PanelError("ยังไม่ได้อัปโหลดไฟล์ของแผงควบคุม") from None
    if stream.length > MAX_BYTES:
        raise PanelError(f"แผงใหญ่ {stream.length / 1024 / 1024:.1f} MB เกินเพดาน {MAX_BYTES // 1024 // 1024} MB ต่อกล่อง")
    return stream.read()


def load_json(db, ref: dict[str, Any]) -> Any:
    try:
        return json.loads(read_blob(db, ref["sha256"]).decode("utf-8"))
    except ValueError:
        raise PanelError("ไฟล์ของแผงควบคุมไม่ใช่ JSON ที่ถูกต้อง") from None


_checked_cache: "OrderedDict[str, tuple[dict[str, Any], dict[str, Any]]]" = OrderedDict()


def _sha(ref: dict[str, Any] | None) -> str:
    return str((ref or {}).get("sha256") or "")


def _checked(db, ref: dict[str, Any] | None, main: dict[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """A controls file (with the Main group's controls first), read and checked once and kept for the next
    builds of that panel. ref None = a box without its own panel (it still has the Main group)."""
    key = _sha(main) + "|" + _sha(ref)
    with _cache_lock:
        if key in _checked_cache:
            _checked_cache.move_to_end(key)
            return _checked_cache[key]
    doc = load_json(db, ref) if _sha(ref) else {"schema": SCHEMA, "controls": []}
    if _sha(main):
        mdoc = load_json(db, main)
        mine = [c for c in (mdoc.get("controls") or []) if isinstance(c, dict)] if isinstance(mdoc, dict) else []
        ids = {c.get("id") for c in mine}
        own = [c for c in doc.get("controls") or [] if not (isinstance(c, dict) and c.get("id") in ids)] \
            if isinstance(doc, dict) and isinstance(doc.get("controls"), list) else doc.get("controls")
        doc = {**doc, "controls": [{**c, "group": MAIN_GROUP} for c in mine] + (own if isinstance(own, list) else [])}
    doc = order_groups(doc)  # the box's own group order, Main included (Main is first until the box moves it)
    item = (doc, check_panel(doc))
    with _cache_lock:
        _checked_cache[key] = item
        while len(_checked_cache) > 4:
            _checked_cache.popitem(last=False)
    return item


_builders: "OrderedDict[str, Builder]" = OrderedDict()


def _builder(db, agents_md: str, ref: dict[str, Any] | None, main: dict[str, Any] | None = None) -> Builder:
    """One Builder per original + controls file, kept: turning a knob only redoes that control's text."""
    key = hashlib.sha256(agents_md.encode("utf-8")).hexdigest() + "|" + _sha(ref) + "|" + _sha(main)
    with _cache_lock:
        if key in _builders:
            _builders.move_to_end(key)
            return _builders[key]
    controls, checked = _checked(db, ref, main)
    b = Builder(agents_md, controls, checked)
    with _cache_lock:
        b = _builders.setdefault(key, b)
        while len(_builders) > 4:
            _builders.popitem(last=False)
    return b


def build_box(db, agents_md: str, panel: dict[str, Any] | None, values_doc: dict[str, Any] | None = None,
              summary: bool = False) -> dict[str, Any]:
    """Build for a box. values_doc (not saved yet, from the editor) overrides the saved values blob.
    summary = problems and sizes only, no text (panel.build summary). panel None = a box without its own
    panel: only the Main group's controls, at their starting values."""
    panel = panel or {}
    main = main_ref(db)
    key_values = hashlib.sha256(json.dumps(values_doc, sort_keys=True, ensure_ascii=False).encode()).hexdigest() \
        if values_doc is not None else _sha(panel.get("values"))
    key = "|".join([hashlib.sha256(agents_md.encode("utf-8")).hexdigest(), _sha(panel.get("controls")), key_values,
                    _sha(main), "s" if summary else "t"])
    with _cache_lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    values = values_doc if values_doc is not None else (
        load_json(db, panel["values"]) if _sha(panel.get("values")) else {"schema": "anvil-panel-values/1", "values": {}})
    result = _builder(db, agents_md, panel.get("controls"), main).build(values, summary=summary)
    with _cache_lock:
        _cache[key] = result
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    return result


PREVIEW_KEYS = ("problems", "unsupported", "count", "usable", "chars", "paused", "clashes", "clash_problems")


def preview(b: dict[str, Any], with_text: bool) -> dict[str, Any]:
    """What the panel screen gets for a build (POST /api/panels/build, and the team web's bridge.build_json, one answer
    for both). with_text false: only the problems and sizes (the text is about 1 MB for 20,000 controls)."""
    out = {k: b[k] for k in PREVIEW_KEYS + (("text", "marks") if with_text else ())}
    out["random"] = [{"control": s["control"], "name": s["name"], "type": s["type"]} for s in b["slots"] if not s.get("off")]
    return out


def _panel_boxes(flow: dict[str, Any], with_main: bool = False):
    """Agent boxes with a control panel; with_main: every Agent box (they all have the Main group)."""
    for n in flow.get("nodes") or []:
        ex = n.get("executor") or {}
        if n.get("kind") == "box" and ex.get("type") in ("agent", "agent-python") and (with_main or isinstance(ex.get("panel"), dict)):
            yield n, ex


def _box_panel(ex: dict[str, Any]) -> dict[str, Any] | None:
    return ex["panel"] if isinstance(ex.get("panel"), dict) else None


def _issues_for(label: str, nid: str, b: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    def add(level, code, message):
        out.append({"level": level, "code": code, "message": message, "node": nid, "edge": None})
    if b["problems"]:
        add("warning", "PANEL_CONTROLS", f"แผงควบคุมของกล่อง {label}: {len(b['problems']):,} ปุ่มใช้ไม่ได้ "
                                         f"(เช่น {next(iter(b['problems'].values()))}) ปุ่มเหล่านี้ไม่ถูกใส่ใน AGENTS.md")
    if b["unsupported"]:
        add("info", "PANEL_UNSUPPORTED", f"แผงควบคุมของกล่อง {label}: {len(b['unsupported']):,} ปุ่มเป็นชนิดที่ยังไม่รองรับ")
    # phase 7 item 204: two skills giving opposite instructions reach the Agent as they are; the check says so
    if b["clashes"]:
        add("warning", "PANEL_CLASH", f"แผงควบคุมของกล่อง {label}: มีคำสั่งขัดกัน {len(b['clashes']):,} คู่ "
                                      "Agent ถือสกิลที่อยู่อันดับสูงกว่า แต่ได้คำสั่งทั้งสองข้อ เปิดแผงควบคุมเพื่อดูและแก้")
    if b["clash_problems"]:
        k, why = next(iter(b["clash_problems"].items()))
        add("warning", "PANEL_CLASH_RULES", f"แผงควบคุมของกล่อง {label}: กฎคำสั่งขัดกัน {len(b['clash_problems']):,} ข้อใช้ไม่ได้ "
                                            f"(เช่น {k}: {why}) กฎเหล่านี้ไม่ถูกตรวจ")
    if b["chars"] > AGENTS_MD_LONG:
        add("warning", "AGENTS_MD_LONG", f"AGENTS.md ที่ใช้จริงของกล่อง {label} ยาว {b['chars']:,} ตัวอักษร "
                                         "AI อาจลืมช่วงกลาง ลองลดปุ่มหรือตัดต้นฉบับให้สั้นลง")
    return out


def panel_issues(db, flow: dict[str, Any]) -> list[dict[str, Any]]:
    """Problems of every panel in a flow, for the flow check (needs the stored panel files)."""
    out = []
    for n, ex in _panel_boxes(flow, main_ref(db) is not None):
        label = n.get("label") or n.get("id")
        md = ex.get("agents_md")
        if md is not None and not isinstance(md, str):
            # a flow file as it is on disk ({"file": "AGENTS.md"}, not read yet): the flow check already says the box
            # has no AGENTS.md; building its panel would only fail (15 Nov 2026: it was a 500 on the check)
            continue
        try:
            out += _issues_for(label, n.get("id"), build_box(db, md or "", _box_panel(ex)))
        except (PanelError, KeyError, TypeError) as e:
            out.append({"level": "error", "code": "PANEL_BROKEN", "message": f"แผงควบคุมของกล่อง {label} ใช้ไม่ได้: {e}",
                        "node": n.get("id"), "edge": None})
    return out


def attach_built(db, flow: dict[str, Any], compiled: dict[str, Any], put: Callable[[Any, bytes], dict[str, Any]]) -> None:
    """At publish: build every panel box once, store the result by sha256 (workers fetch and cache it),
    and point the box's executor at it. Raises PanelError when a panel cannot be used.
    put = blobs.put, handed in by the caller: the team web bundles this file without blobs.py (it never publishes)."""
    for n, ex in _panel_boxes(flow, main_ref(db) is not None):
        label = n.get("label") or n.get("id")
        if n["id"] not in compiled.get("boxes", {}):
            continue
        try:
            b = build_box(db, ex.get("agents_md") or "", _box_panel(ex))
        except (KeyError, TypeError) as e:
            raise PanelError(f"กล่อง {label}: แผงควบคุมใช้ไม่ได้ ({e})") from None
        except PanelError as e:
            raise PanelError(f"กล่อง {label}: {e}") from None
        # values: what each control is set to, for ค่าตั้ง.json (Agent + Python scripts read it)
        doc = {"schema": BUILT_SCHEMA, "text": b["text"], "slots": b["slots"], "marks": b["marks"], "values": b["values"],
               "off": b["off"]}
        ref = put(db, json.dumps(doc, ensure_ascii=False).encode("utf-8"))
        box = compiled["boxes"][n["id"]]
        box["executor"] = {**box["executor"], "built": ref}
        box.setdefault("files", {})["AGENTS.md (ใช้จริง)"] = ref["sha256"]
        box["panel"] = {"count": b["count"], "usable": b["usable"], "problems": len(b["problems"]),
                        "random": len(b["slots"]), "chars": b["chars"]}
        compiled["issues"] += _issues_for(label, n["id"], b)
