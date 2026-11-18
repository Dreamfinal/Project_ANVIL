"""🛢 ถังจำ: what a memory gate's settings may be (phase 7 item 130).

Only rules, no database: compile.py checks a flow with them, and the team web runs compile.py in the browser
(editor/src/team/py.worker.ts bundles this file), where pymongo and the queue are not there. A lazy
`from .memory import ...` inside compile.py used to break every check there of a flow with a memory gate
("ต่อ Server ไม่ได้" on ▶ รัน). memory.py, which runs the gate on the Server, takes its limits from here, so the check
and the gate never disagree.
"""

from __future__ import annotations

import re
from typing import Any

MAX_KEYS = 5
MAX_NEAR = 10
FROMS = ("value", "first_line", "file")
NAME_RE = re.compile(r"^[^\x00-\x1f/\\]{1,60}$")


def config_problem(cfg: dict[str, Any]) -> str | None:
    b = cfg.get("bucket")
    if not (isinstance(b, str) and b.strip()):
        return "ยังไม่ได้เลือกถัง"
    if not NAME_RE.match(b.strip()):
        return "ชื่อถังยาวไม่เกิน 60 ตัวอักษร และห้ามมี / หรือ \\"
    keys = cfg.get("keys")
    if not isinstance(keys, list) or not keys:
        return "ต้องเลือกอย่างน้อย 1 อย่างที่ใช้ดูว่าซ้ำ"
    if len(keys) > MAX_KEYS:
        return f"ดูซ้ำได้ไม่เกิน {MAX_KEYS} อย่าง"
    for k in keys:
        if not isinstance(k, dict) or k.get("from", "value") not in FROMS:
            return "สิ่งที่ใช้ดูว่าซ้ำไม่ถูกต้อง"
        if k.get("from", "value") == "value" and not str(k.get("field") or "").strip():
            return "ต้องใส่ชื่อค่าที่ใช้ดูว่าซ้ำ (เช่น url หรือ title)"
        if k.get("match", "exact") not in ("exact", "similar"):
            return "แบบเทียบต้องเป็น ตรงกัน หรือ คล้ายกัน"
        if k.get("match") == "similar":
            p = k.get("percent", 85)
            if not (isinstance(p, int) and not isinstance(p, bool) and 50 <= p <= 100):
                return "คล้ายกันกี่ % ต้องเป็นเลข 50–100"
    days = cfg.get("within_days", 30)
    if not (isinstance(days, int) and not isinstance(days, bool) and 0 <= days <= 36500):
        return "นับย้อนหลังกี่วัน ต้องเป็นเลข 0 ขึ้นไป (0 = ตลอด)"
    if not isinstance(cfg.get("record", True), bool):
        return "จดลงถังต้องเป็นเปิดหรือปิด"
    near = cfg.get("near", 3)
    if not (isinstance(near, int) and not isinstance(near, bool) and 0 <= near <= MAX_NEAR):
        return f"แนบของเก่าที่ใกล้เคียงได้ 0–{MAX_NEAR} ชิ้น"
    return None
