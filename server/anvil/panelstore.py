"""Control panels on the server: read the two panel blobs, build "AGENTS.md ที่ใช้จริง" (one place for
both the preview and publishing, so they always match), and attach it to a published flow version."""

from __future__ import annotations

import hashlib
import json
import threading
from collections import OrderedDict
from typing import Any

from .compile import AGENTS_MD_LONG
from .panel import MAX_BYTES, Builder, PanelError, check_panel

BUILT_SCHEMA = "anvil-built/1"
_cache: "OrderedDict[str, dict[str, Any]]" = OrderedDict()  # a few recent builds: compile runs on every edit
_cache_lock = threading.Lock()
CACHE_SIZE = 16


def read_blob(db, digest: str) -> bytes:
    import gridfs
    try:
        stream = gridfs.GridFSBucket(db, bucket_name="blobs").open_download_stream_by_name(digest)
    except gridfs.errors.NoFile:
        raise PanelError("ยังไม่ได้อัปโหลดไฟล์ของแผงควบคุม") from None
    if stream.length > MAX_BYTES:
        raise PanelError(f"แผงใหญ่ {stream.length / 1024 / 1024:.1f} MB เกินเพดาน {MAX_BYTES // 1024 // 1024} MB ต่อกล่อง")
    return stream.read()


def put_blob(db, data: bytes) -> dict[str, Any]:
    import gridfs
    digest = hashlib.sha256(data).hexdigest()
    if not db["blobs.files"].find_one({"filename": digest}, {"_id": 1}):
        gridfs.GridFSBucket(db, bucket_name="blobs").upload_from_stream(digest, data)
    return {"sha256": digest, "size": len(data)}


def load_json(db, ref: dict[str, Any]) -> Any:
    try:
        return json.loads(read_blob(db, ref["sha256"]).decode("utf-8"))
    except ValueError:
        raise PanelError("ไฟล์ของแผงควบคุมไม่ใช่ JSON ที่ถูกต้อง") from None


_checked_cache: "OrderedDict[str, tuple[dict[str, Any], dict[str, Any]]]" = OrderedDict()


def _checked(db, ref: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """A controls file, read and checked once (by sha256) and kept for the next builds of that panel."""
    with _cache_lock:
        if ref["sha256"] in _checked_cache:
            _checked_cache.move_to_end(ref["sha256"])
            return _checked_cache[ref["sha256"]]
    doc = load_json(db, ref)
    item = (doc, check_panel(doc))
    with _cache_lock:
        _checked_cache[ref["sha256"]] = item
        while len(_checked_cache) > 4:
            _checked_cache.popitem(last=False)
    return item


_builders: "OrderedDict[str, Builder]" = OrderedDict()


def _builder(db, agents_md: str, ref: dict[str, Any]) -> Builder:
    """One Builder per original + controls file, kept: turning a knob only redoes that control's text."""
    key = hashlib.sha256(agents_md.encode("utf-8")).hexdigest() + "|" + ref["sha256"]
    with _cache_lock:
        if key in _builders:
            _builders.move_to_end(key)
            return _builders[key]
    controls, checked = _checked(db, ref)
    b = Builder(agents_md, controls, checked)
    with _cache_lock:
        b = _builders.setdefault(key, b)
        while len(_builders) > 4:
            _builders.popitem(last=False)
    return b


def build_box(db, agents_md: str, panel: dict[str, Any], values_doc: dict[str, Any] | None = None,
              summary: bool = False) -> dict[str, Any]:
    """Build for a box. values_doc (not saved yet, from the editor) overrides the saved values blob.
    summary = problems and sizes only, no text (panel.build summary)."""
    key_values = hashlib.sha256(json.dumps(values_doc, sort_keys=True, ensure_ascii=False).encode()).hexdigest() \
        if values_doc is not None else panel["values"]["sha256"]
    key = "|".join([hashlib.sha256(agents_md.encode("utf-8")).hexdigest(), panel["controls"]["sha256"], key_values,
                    "s" if summary else "t"])
    with _cache_lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    values = values_doc if values_doc is not None else load_json(db, panel["values"])
    result = _builder(db, agents_md, panel["controls"]).build(values, summary=summary)
    with _cache_lock:
        _cache[key] = result
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    return result


def _panel_boxes(flow: dict[str, Any]):
    for n in flow.get("nodes") or []:
        ex = n.get("executor") or {}
        if n.get("kind") == "box" and ex.get("type") in ("agent", "agent-python") and isinstance(ex.get("panel"), dict):
            yield n, ex


def _issues_for(label: str, nid: str, b: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    def add(level, code, message):
        out.append({"level": level, "code": code, "message": message, "node": nid, "edge": None})
    if b["problems"]:
        add("warning", "PANEL_CONTROLS", f"แผงควบคุมของกล่อง {label}: {len(b['problems']):,} ปุ่มใช้ไม่ได้ "
                                         f"(เช่น {next(iter(b['problems'].values()))}) ปุ่มเหล่านี้ไม่ถูกใส่ใน AGENTS.md")
    if b["unsupported"]:
        add("info", "PANEL_UNSUPPORTED", f"แผงควบคุมของกล่อง {label}: {len(b['unsupported']):,} ปุ่มเป็นชนิดที่ยังไม่รองรับ")
    if b["chars"] > AGENTS_MD_LONG:
        add("warning", "AGENTS_MD_LONG", f"AGENTS.md ที่ใช้จริงของกล่อง {label} ยาว {b['chars']:,} ตัวอักษร "
                                         "AI อาจลืมช่วงกลาง ลองลดปุ่มหรือตัดต้นฉบับให้สั้นลง")
    return out


def panel_issues(db, flow: dict[str, Any]) -> list[dict[str, Any]]:
    """Problems of every panel in a flow, for the flow check (needs the stored panel files)."""
    out = []
    for n, ex in _panel_boxes(flow):
        label = n.get("label") or n.get("id")
        try:
            out += _issues_for(label, n.get("id"), build_box(db, ex.get("agents_md") or "", ex["panel"]))
        except (PanelError, KeyError, TypeError) as e:
            out.append({"level": "error", "code": "PANEL_BROKEN", "message": f"แผงควบคุมของกล่อง {label} ใช้ไม่ได้: {e}",
                        "node": n.get("id"), "edge": None})
    return out


def attach_built(db, flow: dict[str, Any], compiled: dict[str, Any]) -> None:
    """At publish: build every panel box once, store the result by sha256 (workers fetch and cache it),
    and point the box's executor at it. Raises PanelError when a panel cannot be used."""
    for n, ex in _panel_boxes(flow):
        label = n.get("label") or n.get("id")
        try:
            b = build_box(db, ex.get("agents_md") or "", ex["panel"])
        except (KeyError, TypeError) as e:
            raise PanelError(f"กล่อง {label}: แผงควบคุมใช้ไม่ได้ ({e})") from None
        except PanelError as e:
            raise PanelError(f"กล่อง {label}: {e}") from None
        # values: what each control is set to, for ค่าตั้ง.json (Agent + Python scripts read it)
        doc = {"schema": BUILT_SCHEMA, "text": b["text"], "slots": b["slots"], "marks": b["marks"], "values": b["values"]}
        ref = put_blob(db, json.dumps(doc, ensure_ascii=False).encode("utf-8"))
        box = compiled["boxes"][n["id"]]
        box["executor"] = {**box["executor"], "built": ref}
        box["files"]["AGENTS.md (ใช้จริง)"] = ref["sha256"]
        box["panel"] = {"count": b["count"], "usable": b["usable"], "problems": len(b["problems"]),
                        "random": len(b["slots"]), "chars": b["chars"]}
        compiled["issues"] += _issues_for(label, n["id"], b)
