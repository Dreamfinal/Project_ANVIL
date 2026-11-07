"""Fake control panels for measuring speed (phase 4, section 7): n controls of every type, in every place
(replace a line of the original, under a heading, the end section), spread over many groups."""

from __future__ import annotations

import random
from typing import Any

from .panel import SCHEMA, TYPES, VALUES_SCHEMA


def generate(n: int, seed: int = 7, groups: int = 40, headings: int = 30) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """(original AGENTS.md, controls doc, values doc) with n controls."""
    rng = random.Random(seed)
    replace_lines = []
    controls: list[dict[str, Any]] = []
    for i in range(n):
        t = TYPES[i % len(TYPES)]
        cid = f"c{i:05d}"
        c: dict[str, Any] = {"id": cid, "type": t, "name": f"ปุ่ม {i} ({t})", "group": f"หมวด {i % groups:02d}",
                             "help": f"คำอธิบายของปุ่ม {i}"}
        opts = [{"label": f"แบบ {k}", "text": f"ปุ่ม {i} ทำแบบ {k}"} for k in range(rng.randint(2, 6))]
        if t == "switch":
            c.update(off={"text": f"ปุ่ม {i} ปิด"}, on={"text": f"ปุ่ม {i} เปิด"}, default=bool(i % 2))
        elif t in ("steps", "select"):
            c.update(options=opts, default=opts[0]["label"])
        elif t == "number":
            c.update(min=1, max=100, step=1, unit="ชิ้น", text=f"ปุ่ม {i} ใช้ {{ค่า}} ชิ้น", default=10)
        elif t == "chance":
            c.update(hit={"text": f"ปุ่ม {i} ติด"}, miss={"text": "" if i % 3 else f"ปุ่ม {i} ไม่ติด"}, default=30)
        elif t == "weighted":
            c.update(options=[{**o, "weight": k + 1} for k, o in enumerate(opts)])
        elif t == "multi":
            c.update(options=opts, default=[opts[0]["label"]])
        elif t == "text":
            c.update(text=f"ปุ่ม {i} เน้น {{ค่า}}", default="")
        where = i % 3
        if where == 0 and t not in ("chance", "weighted", "text"):
            line = f"ข้อความเดิมของปุ่ม {i}"
            replace_lines.append((i % headings, line))
            c["place"] = {"replace": line}
        elif where == 1:
            c["place"] = {"under": f"หัวข้อ {i % headings:02d}"}
        controls.append(c)
    body = {h: [] for h in range(headings)}
    for h, line in replace_lines:
        body[h].append(line)
    md = "\n".join(f"# หัวข้อ {h:02d}\nเนื้อหาของหัวข้อ {h}\n" + "\n".join(body[h]) + "\n" for h in range(headings))
    values = {"schema": VALUES_SCHEMA, "values": {c["id"]: v for c in controls[::7] if (v := _other(c, rng)) is not None},
              "presets": [], "preset": None}
    return md, {"schema": SCHEMA, "controls": controls}, values


def _other(c: dict[str, Any], rng: random.Random) -> Any:
    t = c["type"]
    if t == "switch":
        return not c["default"]
    if t in ("steps", "select"):
        return c["options"][-1]["label"]
    if t == "number":
        return rng.randint(1, 100)
    if t == "chance":
        return rng.randint(0, 100)
    if t == "multi":
        return [o["label"] for o in c["options"][:2]]
    if t == "text":
        return "ทองคำ"
    return None
