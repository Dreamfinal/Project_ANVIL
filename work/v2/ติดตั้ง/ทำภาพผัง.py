# -*- coding: utf-8 -*-
"""ทำภาพผัง "ก่อน / หลัง" ติดตั้งสาย v2 ของเฝ้า 1–4 เป็นหน้าเว็บไฟล์เดียว (เปิดได้ไม่ต้องต่อเน็ต)

อ่านอย่างเดียว: ไม่เรียก Server ไม่แตะโรงงาน
  ก่อน  = work/v2/_ของจริง_20261204_ก่อนติดตั้ง/<โรงงาน>/ผัง.json
  หลัง  = work/v2/ติดตั้ง/เฝ้าN/ผังหลัง.json + เพิ่ม.json   (ยังไม่มี = แท็บบอก "ยังไม่มีผังหลัง")
  ออก   = work/v2/ติดตั้ง/ภาพผัง_v2.html

รัน (จากรากโปรเจกต์):
  set PYTHONIOENCODING=utf-8
  server\\.venv\\Scripts\\python.exe work\\v2\\ติดตั้ง\\ทำภาพผัง.py

ตัวเลือก (ใช้ตอนทดสอบ): --ติดตั้ง <โฟลเดอร์ที่มี เฝ้า1..เฝ้า4> · --ก่อน <โฟลเดอร์ผังก่อน> · --ออก <ไฟล์ html>

ตำแหน่งบนภาพลอกจากหน้าจอ ANVIL (editor/src/model.ts, BoxNode.tsx, GateNode.tsx, GroupNode.tsx):
x, y ของ node นับจากมุมกรุ๊ปแม่ · กล่องกว้าง 231 · เกตกว้าง 165 · กรุ๊ปพับกว้าง 230 · พอร์ตห่างกันแถวละ 24
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = HERE.parent
BEFORE_ROOT = V2 / "_ของจริง_20261204_ก่อนติดตั้ง"
WATCHES = [(1, "เฝ้า 1 เฝ้าคู่แข่ง"), (2, "เฝ้า 2 ตั้งประเด็น"), (3, "เฝ้า 3 เจาะข้อมูล"), (4, "เฝ้า 4 เขียน")]
W5 = (5, "เฝ้า 5 รูป-แปล")
NAME_TO_N = {name: n for n, name in WATCHES + [W5]}


# ---------- อ่านไฟล์ ----------
def load(path: Path):
    """(ข้อมูล, ข้อความผิด) · ไม่มีไฟล์ = (None, None)"""
    if not path.is_file():
        return None, None
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except Exception as e:  # ไฟล์ที่ผู้ช่วยยังเขียนไม่จบ: แท็บบอกว่าอ่านไม่ได้ ไม่ล้มทั้งหน้า
        return None, f"อ่าน {path.name} ไม่ได้: {e}"


def helper_dir(root: Path, n: int, name: str) -> Path | None:
    for cand in (root / f"เฝ้า{n}", root / f"เฝ้า {n}", root / name):
        if cand.is_dir():
            return cand
    return None


def short(v, limit=220) -> str:
    if v is None:
        return ""
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return s if len(s) <= limit else s[: limit - 1] + "…"


def slim_port(p: dict) -> dict:
    o = {"id": p.get("id"), "name": str(p.get("name", ""))}
    if p.get("required") is False:
        o["required"] = False
    if p.get("format"):
        o["format"] = p["format"]
    return o


def slim_node(n: dict) -> dict:
    o = {"id": n.get("id"), "kind": n.get("kind", "box"), "parent": n.get("parent"),
         "label": str(n.get("label", "")), "x": n.get("x") or 0, "y": n.get("y") or 0,
         "inputs": [slim_port(p) for p in n.get("inputs") or []],
         "outputs": [slim_port(p) for p in n.get("outputs") or []]}
    for k in ("w", "h", "collapsed"):
        if k in n:
            o[k] = n[k]
    if n.get("notes"):
        o["notes"] = len(n["notes"])
    if n.get("detail"):
        o["detail"] = short(str(n["detail"]), 600)
    if o["kind"] == "gate":
        g = dict(n.get("gate") or {})
        if isinstance(g.get("text"), str):
            g["text"] = short(g["text"], 160)
        o["gate"] = g
    elif o["kind"] == "box":
        ex = n.get("executor") or {}
        o["ex"] = {"type": ex.get("type", "none"), "internet": bool(ex.get("internet")),
                   "agent": (ex.get("agent") or {}).get("name") if isinstance(ex.get("agent"), dict) else None,
                   "model": ex.get("model"), "role": ex.get("role")}
    elif o["kind"] == "sticker":
        o["sticker"] = n.get("sticker") or {}
    return o


def slim_edge(e: dict) -> dict:
    o = {"id": e.get("id"), "from": e.get("from") or {}, "to": e.get("to") or {}}
    if e.get("maxHops"):
        o["maxHops"] = e["maxHops"]
    return o


def slim_flow(f: dict | None) -> dict | None:
    if not isinstance(f, dict):
        return None
    return {"nodes": [slim_node(n) for n in f.get("nodes") or [] if isinstance(n, dict)],
            "edges": [slim_edge(e) for e in f.get("edges") or [] if isinstance(e, dict)]}


# ---------- เทียบก่อน/หลัง ----------
def edge_text(e: dict, labels: dict) -> str:
    a = labels.get((e.get("from") or {}).get("node"), (e.get("from") or {}).get("node"))
    b = labels.get((e.get("to") or {}).get("node"), (e.get("to") or {}).get("node"))
    return f"ท่อ {a} → {b}"


def descendants(nodes: dict, gid: str) -> list:
    kids, todo = [], [gid]
    while todo:
        p = todo.pop()
        for n in nodes.values():
            if n.get("parent") == p:
                kids.append(n)
                if n.get("kind") == "group":
                    todo.append(n["id"])
    return kids


def watch_data(n: int, name: str, before_root: Path, inst_root: Path) -> dict:
    before_raw, before_err = load(before_root / name / "ผัง.json")
    d = helper_dir(inst_root, n, name)
    after_raw, after_err = load(d / "ผังหลัง.json") if d else (None, None)
    add_raw, add_err = load(d / "เพิ่ม.json") if d else (None, None)
    add = add_raw if isinstance(add_raw, dict) else {}
    warnings: list[str] = []
    if before_err:
        warnings.append(before_err)
    if before_raw is None and not before_err:
        warnings.append(f"ไม่เจอผังก่อน: {before_root / name / 'ผัง.json'}")
    if after_err:
        warnings.append(after_err)
    if add_err:
        warnings.append(add_err)

    bn = {x["id"]: x for x in (before_raw or {}).get("nodes", []) if isinstance(x, dict) and "id" in x}
    be = {x["id"]: x for x in (before_raw or {}).get("edges", []) if isinstance(x, dict) and "id" in x}
    an = {x["id"]: x for x in (after_raw or {}).get("nodes", []) if isinstance(x, dict) and "id" in x}
    ae = {x["id"]: x for x in (after_raw or {}).get("edges", []) if isinstance(x, dict) and "id" in x}
    labels = {k: v.get("label", k) for k, v in {**bn, **an}.items()}
    has_after = after_raw is not None

    st_nodes: dict[str, str] = {}
    st_edges: dict[str, str] = {}
    gone_nodes: list[str] = []
    gone_edges: list[str] = []
    touches: list[dict] = []
    valves: list[dict] = []
    valve_state: dict[str, bool] = {}
    groups: list[dict] = []
    cross: list[dict] = []

    if has_after:
        if add_raw is None and not add_err:
            warnings.append("ยังไม่มี เพิ่ม.json · สีของใหม่และของทีมที่แตะมาจากการเทียบผังเองอย่างเดียว")
        decl_n = {str(x) for x in add.get("nodes") or []}
        decl_e = {str(x) for x in add.get("edges") or []}
        touch_list = [t for t in add.get("แตะของทีม") or [] if isinstance(t, dict)]
        # รหัสแบบ "<node>:<พอร์ต>" = แตะพอร์ตของ node นั้น → ระบายสีทั้ง node
        decl_t = {str(t.get("รหัส")).split(":")[0] for t in touch_list}
        auto_new_n = set(an) - set(bn)
        auto_new_e = set(ae) - set(be)
        changed_n = {k for k in set(an) & set(bn) if an[k] != bn[k]}
        changed_e = {k for k in set(ae) & set(be) if ae[k] != be[k]}
        gone_nodes = sorted(set(bn) - set(an))
        gone_edges = sorted(set(be) - set(ae))

        for k in an:
            if k in decl_n or k in auto_new_n:
                st_nodes[k] = "new"
            elif k in decl_t or k in changed_n:
                st_nodes[k] = "touch"
        for k in ae:
            if k in decl_e or k in auto_new_e:
                st_edges[k] = "new"
            elif k in decl_t or k in changed_e:
                st_edges[k] = "touch"

        # ข้อที่ไม่ตรงกันระหว่างที่แจ้งไว้กับผังจริง
        for k in sorted(auto_new_n - decl_n):
            warnings.append(f"มีในผังหลังแต่ไม่ได้แจ้งใน เพิ่ม.json: {labels.get(k, k)} ({k})")
        for k in sorted(auto_new_e - decl_e):
            warnings.append(f"ท่อใหม่ที่ไม่ได้แจ้งใน เพิ่ม.json: {edge_text(ae[k], labels)} ({k})")
        for k in sorted((decl_n | decl_e) & (set(bn) | set(be))):
            warnings.append(f"แจ้งว่าเป็นของใหม่ แต่รหัสนี้มีอยู่แล้วในผังจริง: {labels.get(k, k)} ({k})")
        for k in sorted(decl_n - set(an)):
            warnings.append(f"แจ้งว่าเพิ่ม แต่ไม่เจอในผังหลัง: {k}")
        for k in sorted(decl_e - set(ae)):
            warnings.append(f"แจ้งว่าเพิ่มท่อ แต่ไม่เจอในผังหลัง: {k}")
        for k in sorted((changed_n | changed_e) - decl_t):
            what = labels.get(k, k) if k in an else edge_text(ae[k], labels)
            warnings.append(f"ของทีมถูกแก้ แต่ไม่ได้แจ้งใน แตะของทีม: {what} ({k})")
        for k in gone_nodes:
            if k not in decl_t:
                warnings.append(f"หายไปจากผังหลัง (ไม่ได้แจ้ง): {labels.get(k, k)} ({k})")
        for k in gone_edges:
            if k not in decl_t:
                warnings.append(f"ท่อของทีมหายไปจากผังหลัง (ไม่ได้แจ้ง): {edge_text(be[k], labels)} ({k})")

        # แตะของทีม: ที่แจ้ง + ที่เทียบเจอแต่ไม่ได้แจ้ง
        for t in touch_list:
            full = str(t.get("รหัส"))
            k = full.split(":")[0]
            if k in an or k in bn:
                what = labels.get(k, k) + (f" · พอร์ต {full.split(':', 1)[1]}" if ":" in full else "")
            elif k in ae or k in be:
                what = edge_text(ae.get(k) or be.get(k), labels)
            else:
                what = full
            if t.get("ป้าย"):
                what = str(t["ป้าย"])
            touches.append({"id": k, "label": what, "kind": short(t.get("ชนิด"), 80), "why": short(t.get("เหตุผล"), 300),
                            "before": short(t.get("ก่อน")), "after": short(t.get("หลัง")),
                            "declared": True, "found": k in an or k in ae or k in bn or k in be})
        for k in sorted((changed_n | changed_e | set(gone_nodes) | set(gone_edges)) - decl_t):
            what = labels.get(k, k) if (k in an or k in bn) else edge_text(ae.get(k) or be.get(k), labels)
            touches.append({"id": k, "label": what, "before": "", "after": "หายไป" if k in gone_nodes or k in gone_edges else "ถูกแก้",
                            "declared": False, "found": True})

        # วาล์ว: ที่แจ้ง (มีเหตุผล) + วาล์วใหม่ที่ไม่ได้แจ้ง
        seen = set()
        for v in add.get("วาล์ว") or []:
            if not isinstance(v, dict):
                continue
            k = str(v.get("รหัส"))
            node = an.get(k)
            is_open = v.get("เปิด")
            if isinstance(is_open, bool):
                valve_state[k] = is_open
            valves.append({"id": k, "label": str(v.get("ป้าย") or labels.get(k, k)), "open": is_open if isinstance(is_open, bool) else None,
                           "reason": str(v.get("เหตุผล") or ""), "declared": True, "found": node is not None,
                           "type": ((node or {}).get("gate") or {}).get("type")})
            seen.add(k)
            if not isinstance(is_open, bool):
                warnings.append(f"วาล์ว {k}: ช่อง เปิด ต้องเป็น true หรือ false")
            if node is None:
                warnings.append(f"วาล์วที่แจ้งไว้ไม่เจอในผังหลัง: {k}")
        for k, node in an.items():
            if st_nodes.get(k) == "new" and node.get("kind") == "gate" and (node.get("gate") or {}).get("type") == "valve" and k not in seen:
                op = (node.get("gate") or {}).get("open", True)
                valves.append({"id": k, "label": node.get("label", k), "open": bool(op), "reason": "", "declared": False,
                               "found": True, "type": "valve"})
                warnings.append(f"วาล์วใหม่ที่ไม่ได้แจ้งเหตุผลใน เพิ่ม.json: {node.get('label', k)} ({k})")

        # กรุ๊ปใหม่ (ชั้นบนสุดของของใหม่)
        for k, node in an.items():
            if st_nodes.get(k) == "new" and node.get("kind") == "group" and st_nodes.get(node.get("parent")) != "new":
                inside = descendants(an, k)
                groups.append({"id": k, "label": node.get("label", k),
                               "boxes": sum(1 for x in inside if x.get("kind") == "box"),
                               "gates": sum(1 for x in inside if x.get("kind") == "gate"),
                               "where": f"x {node.get('x')} · y {node.get('y')} · กว้าง {node.get('w')} · สูง {node.get('h')}"
                                        + (f" · อยู่ในกรุ๊ป {labels.get(node.get('parent'))}" if node.get("parent") else "")})

        # ข้ามเฝ้า: ที่แจ้ง + เกตส่ง/รับใหม่ที่ไม่ได้แจ้ง
        seen = set()
        for c in add.get("ข้ามเฝ้า") or []:
            if not isinstance(c, dict):
                continue
            k = str(c.get("รหัส"))
            seen.add(k)
            kind = "send" if str(c.get("ชนิด", "")).strip() in ("ส่ง", "send") else "receive" if str(c.get("ชนิด", "")).strip() in ("รับ", "receive") else "?"
            cross.append({"id": k, "kind": kind, "end": short(c.get("ปลาย", ""), 160), "declared": True})
        for k, node in an.items():
            t = (node.get("gate") or {}).get("type") if node.get("kind") == "gate" else None
            if st_nodes.get(k) == "new" and t in ("send", "receive") and k not in seen:
                cross.append({"id": k, "kind": t, "end": "", "declared": False})
                warnings.append(f"เกต{'ส่ง' if t == 'send' else 'รับ'}ใหม่ที่ไม่ได้แจ้งใน ข้ามเฝ้า: {node.get('label', k)} ({k})")
        for c in cross:
            node = an.get(c["id"])
            c["label"] = (node or {}).get("label", c["id"])
            g = (node or {}).get("gate") or {}
            c["found"] = node is not None
            c["gtype"] = g.get("type")
            c["factory"] = g.get("factory")
            c["inbox"] = g.get("inbox")
            c["autostart"] = g.get("autostart")
            if node is None:
                warnings.append(f"เกตข้ามเฝ้าที่แจ้งไว้ไม่เจอในผังหลัง: {c['id']}")
            elif c["kind"] == "send" and g.get("type") != "send":
                warnings.append(f"แจ้งว่าเป็นเกตส่ง แต่ในผังหลังเป็นชนิด {g.get('type')}: {c['id']}")
            elif c["kind"] == "receive" and g.get("type") != "receive":
                warnings.append(f"แจ้งว่าเป็นเกตรับ แต่ในผังหลังเป็นชนิด {g.get('type')}: {c['id']}")
            if c["kind"] == "receive" and g.get("autostart") is True:
                warnings.append(f"เกตรับ {c['label']} ตั้งให้เริ่มรันเอง (กติกา: เกตรับไม่เริ่มเอง)")
    return {"n": n, "name": name, "dir": str(d) if d else None,
            "before": slim_flow(before_raw), "after": slim_flow(after_raw), "hasAfter": has_after,
            "hasAdd": add_raw is not None,
            "st": {"nodes": st_nodes, "edges": st_edges}, "gone": {"nodes": gone_nodes, "edges": gone_edges},
            "valveState": valve_state,
            "lists": {"groups": groups, "valves": valves, "cross": cross, "touches": touches},
            "warnings": warnings}


# ---------- ภาพรวมทั้งสาย ----------
def overview(watches: list[dict]) -> dict:
    by_n = {w["n"]: w for w in watches}

    def find(n: int, gid: str):
        w = by_n.get(n)
        if not w:
            return None, None
        for src in ("after", "before"):
            f = w.get(src)
            if f:
                for node in f["nodes"]:
                    if node["id"] == gid:
                        return node, src
                if src == "after":  # มีผังหลังแล้ว: ต้องเจอในผังหลังเท่านั้น
                    return None, "after"
        return None, None

    cols = []
    links = []
    targets: dict[tuple, list] = {}
    for w in watches:
        sends, recvs = [], []
        for c in w["lists"]["cross"]:
            (sends if c["kind"] == "send" else recvs).append(c)
        cols.append({"n": w["n"], "name": w["name"], "hasAfter": w["hasAfter"], "receives": [], "sends": []})
        for c in sends:
            link = {"from": w["n"], "sendId": c["id"], "sendLabel": c["label"], "factory": c.get("factory"),
                    "inbox": c.get("inbox"), "to": None, "recvLabel": None, "status": "bad", "reason": ""}
            if not c.get("found"):
                link["reason"] = f"ไม่เจอเกตส่ง {c['id']} ในผังหลังของเฝ้า {w['n']}"
            elif c.get("gtype") != "send":
                link["reason"] = f"{c['id']} ไม่ใช่เกตส่ง (เป็น {c.get('gtype')})"
            elif c.get("factory") not in NAME_TO_N:
                link["reason"] = f"ไม่รู้จักโรงงานปลายทาง \"{c.get('factory')}\""
            else:
                tn = NAME_TO_N[c["factory"]]
                link["to"] = tn
                if tn == 5:
                    link["status"] = "wait"
                    link["reason"] = "ชี้ไปเฝ้า 5 ซึ่งรอบนี้ปิดไว้ ไม่แตะ"
                elif not c.get("inbox"):
                    link["reason"] = "เกตส่งยังไม่ได้เลือกช่องรับ (inbox ว่าง)"
                else:
                    node, src = find(tn, c["inbox"])
                    tw = by_n.get(tn)
                    if node is None and src == "after":
                        link["reason"] = f"ไม่เจอเกตรับ {c['inbox']} ในผังหลังของเฝ้า {tn}"
                    elif node is None:
                        link["status"] = "wait"
                        link["reason"] = f"เฝ้า {tn} ยังไม่มีผังหลัง และผังจริงตอนนี้ยังไม่มีเกตรับ {c['inbox']} · รอผู้ช่วยเฝ้า {tn}"
                    elif node.get("kind") != "gate" or (node.get("gate") or {}).get("type") != "receive":
                        link["reason"] = f"{c['inbox']} ในเฝ้า {tn} ไม่ใช่เกตรับ"
                    else:
                        link["status"] = "ok" if src == "after" else "wait"
                        link["recvLabel"] = node.get("label")
                        link["reason"] = "ตรงกัน" if src == "after" else f"เจอในผังจริงตอนนี้ (เฝ้า {tn} ยังไม่มีผังหลัง)"
                        targets.setdefault((tn, c["inbox"]), []).append(link)
                    if tw is None:
                        link["reason"] += " (ไม่รู้จักเฝ้านี้)"
            links.append(link)
    for col, w in zip(cols, watches):
        ids = []
        for c in w["lists"]["cross"]:
            if c["kind"] == "receive":
                ids.append((c["id"], c["label"], c.get("autostart")))
        for (tn, gid), _ in targets.items():
            if tn == w["n"] and gid not in [i[0] for i in ids]:
                node, _src = find(tn, gid)
                ids.append((gid, (node or {}).get("label", gid), ((node or {}).get("gate") or {}).get("autostart")))
        for gid, label, auto in ids:
            inc = targets.get((w["n"], gid), [])
            prev = by_n.get(w["n"] - 1)
            if inc:
                status, reason = "ok", "มีเกตส่งชี้มา"
            elif prev and prev["hasAfter"]:
                status, reason = "bad", f"ไม่มีเกตส่งของเฝ้า {w['n'] - 1} ชี้มาที่นี่"
            else:
                status, reason = "wait", f"รอผังหลังของเฝ้า {w['n'] - 1}" if prev else "ไม่มีเฝ้าก่อนหน้า"
            col["receives"].append({"id": gid, "label": label, "status": status, "reason": reason, "autostart": auto})
        col["sends"] = [l for l in links if l["from"] == w["n"]]
    cols.append({"n": 5, "name": W5[1], "hasAfter": False, "closed": True, "receives": [], "sends": []})
    return {"cols": cols, "links": links}


# ---------- หน้าเว็บ ----------
CSS = r"""
*{box-sizing:border-box}
html,body{margin:0;height:100%;font-family:"Leelawadee UI","Segoe UI","Noto Sans Thai",Tahoma,sans-serif;color:#2b2a26;background:#efede7}
body{display:flex;flex-direction:column}
header{padding:8px 14px;background:#2b2a26;color:#fff;display:flex;gap:14px;align-items:baseline;flex-wrap:wrap}
header h1{font-size:18px;margin:0}
header .meta{font-size:12px;opacity:.75}
#ov{background:#fff;border-bottom:1px solid #d8d5cc}
#ov>summary{cursor:pointer;padding:6px 14px;font-weight:700;font-size:14px}
#ov .ovbody{padding:0 14px 8px;max-height:330px;overflow:auto}
#ov svg{display:block}
#ov ul{margin:4px 0 0;padding-left:20px;font-size:13px}
#tabs{display:flex;gap:4px;padding:6px 14px 0;background:#e3e0d8}
#tabs button{border:1px solid #c9c5ba;border-bottom:none;background:#f3f1eb;padding:6px 14px;border-radius:8px 8px 0 0;font:inherit;font-size:14px;cursor:pointer}
#tabs button.on{background:#fff;font-weight:700}
#tabs button .dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-left:6px;vertical-align:middle}
main{flex:1;min-height:380px;display:flex;background:#fff}
.tab{flex:1;display:none;min-width:0}
.tab.on{display:flex}
.work{flex:1;display:flex;flex-direction:column;min-width:0}
.bar{display:flex;gap:6px;align-items:center;padding:6px 10px;border-bottom:1px solid #e2dfd6;flex-wrap:wrap;font-size:13px}
.bar button{font:inherit;font-size:13px;padding:4px 10px;border:1px solid #c9c5ba;background:#f7f6f2;border-radius:6px;cursor:pointer}
.bar button.on{background:#2b2a26;color:#fff;border-color:#2b2a26}
.bar button:disabled{opacity:.4;cursor:not-allowed}
.bar .sep{width:1px;height:20px;background:#d8d5cc;margin:0 4px}
.banner{padding:6px 10px;background:#fff4d6;border-bottom:1px solid #ecd9a0;font-size:13px}
.panes{flex:1;display:flex;min-height:0}
.pane{flex:1;position:relative;min-width:0;border-right:1px solid #e2dfd6;background:#fbfaf7}
.pane:last-child{border-right:none}
.pane .cap{position:absolute;left:8px;top:6px;font-weight:700;font-size:15px;background:rgba(255,255,255,.9);padding:2px 10px;border-radius:6px;border:1px solid #d8d5cc;pointer-events:none;z-index:2}
.pane svg{width:100%;height:100%;display:block;cursor:grab;user-select:none}
.pane svg.drag{cursor:grabbing}
.side{width:350px;flex:none;border-left:1px solid #e2dfd6;overflow:auto;padding:8px 12px;font-size:13px;background:#fff}
.side h3{font-size:14px;margin:12px 0 4px}
.side ul{margin:0;padding-left:18px}
.side li{margin:3px 0}
.side li.go{cursor:pointer}
.side li.go:hover{text-decoration:underline}
.lg{display:flex;align-items:center;gap:6px;margin:3px 0}
.sw{width:22px;height:14px;border-radius:3px;border:2px solid;flex:none}
.pill{display:inline-block;white-space:nowrap;padding:0 7px;border-radius:9px;color:#fff;font-size:12px;font-weight:700}
.p-open{background:#1f9d55}.p-shut{background:#d1342f}.p-unk{background:#888}
.p-ok{background:#1f9d55}.p-bad{background:#d1342f}.p-wait{background:#d98a00}
.warn{color:#a3261f}
.muted{color:#77746b}
#tip{position:fixed;pointer-events:none;background:#2b2a26;color:#fff;font-size:12px;padding:6px 9px;border-radius:6px;max-width:420px;white-space:pre-wrap;z-index:50;display:none;line-height:1.45}
/* ภาพผัง */
text{font-family:inherit}
.lb{font-weight:700;fill:#2b2a26}
.sub{fill:#6d6a61}
.pt{fill:#5f5d55}
.gl{font-weight:800;fill:#3a382f;paint-order:stroke;stroke:#fbfaf7;stroke-linejoin:round}
.far .pt,.far .sub,.far .gp,.far .pd{display:none}
.vfar .lb{display:none}
.nd .body{fill:#f6f5f1;stroke:#a9a69c;stroke-width:1.5}
.nd .head{fill:#e9e7e0}
.grp .frame{fill:#8d8a80;fill-opacity:.05;stroke:#a9a69c;stroke-width:2}
.grp .ghead{fill:#e3e0d8;fill-opacity:.8}
.v-after .st-old .body,.v-after .st-old .frame{stroke:#c9c6bd}
.v-after .st-old .lb,.v-after .st-old .gl{fill:#8a877e}
.v-after .st-old .head{fill:#efeee9}
.st-new .body{fill:#fdf0fe;stroke:#c026d3;stroke-width:4}
.st-new .head,.st-new .ghead{fill:#f5c6fa}
.st-new .frame{fill:#c026d3;fill-opacity:.06;stroke:#c026d3;stroke-width:6}
.st-new .lb,.st-new .gl{fill:#7a1088}
.st-touch .body{fill:#fff3e0;stroke:#e07b00;stroke-width:4}
.st-touch .head,.st-touch .ghead{fill:#ffd9a3}
.st-touch .frame{stroke:#e07b00;stroke-width:6;stroke-dasharray:18 8}
.st-gone .body,.st-gone .frame{stroke:#d1342f;stroke-width:4;stroke-dasharray:12 6;fill:#fdecec}
.st-willtouch .body,.st-willtouch .frame{stroke:#e07b00;stroke-width:3;stroke-dasharray:10 6}
.inside-new .frame{stroke:#c026d3;stroke-width:5}
.e{fill:none;stroke:#a9a69c;stroke-width:1.6}
.v-after .e.e-old{stroke:#cfccc3}
.e.e-new{stroke:#c026d3;stroke-width:4}
.e.e-touch{stroke:#e07b00;stroke-width:4}
.e.e-gone{stroke:#d1342f;stroke-width:3;stroke-dasharray:10 6}
.e.e-shut{stroke-dasharray:6 6;opacity:.45}
.e.e-broken{stroke:#d1342f;stroke-dasharray:2 5;stroke-width:3}
.pd{fill:#7d7b72;stroke:#fff;stroke-width:1.5}
.st-new .pd{fill:#c026d3}
.vpill rect{stroke:none}
.flash .body,.flash .frame{animation:fl 1.2s ease-in-out 3}
@keyframes fl{50%{stroke:#0a84ff;stroke-width:10}}
.stk{fill:#fff6b0;stroke:#d6c460;opacity:.7}
"""

JS = r"""
"use strict";
// ---------- ข้อมูล ----------
var DATA = (typeof window !== "undefined" && window.__ANVIL_DATA__) ||
  JSON.parse(document.getElementById("anvil-data").textContent);

// ขนาดเดียวกับหน้าจอ ANVIL (editor/src/model.ts)
var K = { BOX_W: 231, BOX_HEAD: 46, ROW: 24, GROUP_HEAD: 56, COLLAPSED_W: 230, PORT_HEAD: 20, NOTE_ROW: 26,
  GATE_W: 165, GATE_HEAD: 52, GPORT_MAX: 180, GPORT_EDGE: 22, GPORT_GAP: 14 };

// ความกว้างตัวหนังสือโดยประมาณ (สระบน/ล่าง วรรณยุกต์ ไม่กินที่)
var COMB = /[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E\u0300-\u036F\uFE0F\u200D]/;
function tw(s, px) {
  var w = 0;
  for (var ch of String(s)) {
    if (COMB.test(ch)) continue;
    var c = ch.codePointAt(0);
    if (c >= 0x1F000 || (c >= 0x2190 && c <= 0x2BFF)) w += 1.15;
    else if (c < 128) w += /[A-Z0-9mwMW@%]/.test(ch) ? 0.64 : (/[ .,:;'|il!]/.test(ch) ? 0.3 : 0.52);
    else w += 0.56;
  }
  return w * px;
}
function fit(s, maxw, px) {
  s = String(s == null ? "" : s);
  if (tw(s, px) <= maxw) return s;
  var a = Array.from(s), lo = 0, hi = a.length;
  while (lo < hi) { var m = (lo + hi + 1) >> 1; if (tw(a.slice(0, m).join("") + "…", px) <= maxw) lo = m; else hi = m - 1; }
  while (lo > 0 && COMB.test(a[lo] || "")) lo--;
  if (lo < 2) return "";
  return a.slice(0, lo).join("").replace(/\s+$/, "") + "…";
}
function esc(s) {
  return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function portW(p, extra) {
  var w = tw((extra || "") + p.name, 12) + (p.required === false ? tw(" (ไม่บังคับ)", 12) : 0);
  if (p.format) w += tw("." + p.format, 10) + 12;
  return w;
}
function portRows(ins, outs, width, extra) {
  var room = width - 34, n = Math.max(ins.length, outs.length), ok = true;
  for (var i = 0; i < n && ok; i++) {
    var a = ins[i] ? portW(ins[i]) : 0, b = outs[i] ? portW(outs[i], extra) : 0;
    if (a && b && a + b > room) ok = false;
  }
  if (ok) return { rows: Math.max(n, 1), inRow: function (i) { return i; }, outRow: function (i) { return i; } };
  return { rows: ins.length + outs.length, inRow: function (i) { return i; }, outRow: function (i) { return ins.length + i; } };
}
function gcolW(list, head) {
  if (!list.length) return 0;
  var t = Math.max.apply(null, list.map(function (p) { return tw(p.name, 12) + (p.format ? tw("." + p.format, 10) + 12 : 0); }));
  return Math.ceil(Math.max(tw("▸", 12) + 4 + Math.min(K.GPORT_MAX, t + 2), tw(head, 11) * 1.1)) + K.GPORT_GAP;
}

// ---------- วางตำแหน่ง ----------
// x, y นับจากมุมกรุ๊ปแม่ (docs/flow-format.md) · กรุ๊ปที่พับ: ของข้างในไม่แสดง เหมือนหน้าจอ
function valveOpenOf(n, vstate) {
  var g = n.gate || {};
  if (vstate && Object.prototype.hasOwnProperty.call(vstate, n.id)) return !!vstate[n.id];
  if (g.type === "valve") return g.open !== false;
  if (g.type === "store") return g.open === true;
  return true;
}
function layout(flow, expandAll, vstate) {
  var byId = new Map(), L = new Map();
  flow.nodes.forEach(function (n) { byId.set(n.id, n); });
  function depth(n) { var d = 0, p = n.parent; while (p && byId.has(p) && d < 60) { d++; p = byId.get(p).parent; } return d; }
  var order = flow.nodes.slice().sort(function (a, b) { return depth(a) - depth(b); });
  order.forEach(function (n) {
    var e = { n: n, ax: +n.x || 0, ay: +n.y || 0, hidden: false, pin: {}, pout: {}, pinI: {}, poutI: {} };
    var p = n.parent && L.get(n.parent);
    if (p) {
      e.ax += p.ax; e.ay += p.ay;
      e.hidden = p.hidden || (p.collapsed && n.kind !== "sticker");
      if (n.kind === "sticker") e.hidden = false;
    }
    var ins = n.inputs || [], outs = n.outputs || [];
    if (n.kind === "group") {
      e.collapsed = !!n.collapsed && !expandAll;
      if (e.collapsed) { e.w = K.COLLAPSED_W; e.h = K.GROUP_HEAD + K.PORT_HEAD + Math.max(ins.length, outs.length, 1) * K.ROW + 12; }
      else { e.w = n.w || 420; e.h = n.h || 260; }
      e.colIn = e.collapsed ? 0 : gcolW(ins, "ขาเข้า (input)");
      e.colOut = e.collapsed ? 0 : gcolW(outs, "ขาออก (output)");
      var top = function (i) { return e.ay + K.GROUP_HEAD + 8 + K.PORT_HEAD + i * K.ROW + K.ROW / 2; };
      ins.forEach(function (q, i) { e.pin[q.id] = { x: e.ax, y: top(i) }; if (!e.collapsed) e.pinI[q.id] = { x: e.ax + K.GPORT_EDGE + e.colIn, y: top(i) }; });
      outs.forEach(function (q, i) { e.pout[q.id] = { x: e.ax + e.w, y: top(i) }; if (!e.collapsed) e.poutI[q.id] = { x: e.ax + e.w - K.GPORT_EDGE - e.colOut, y: top(i) }; });
    } else if (n.kind === "gate") {
      var g = n.gate || {}, sw = (g.type === "valve" || g.type === "store") ? 30 : 0;
      e.open = valveOpenOf(n, vstate);
      var pr = portRows(ins, outs, K.GATE_W, g.type === "store" && !e.open ? "🔒 " : "");
      e.w = K.GATE_W; e.h = K.GATE_HEAD + sw + pr.rows * K.ROW + 6; e.pr = pr; e.sw = sw;
      ins.forEach(function (q, i) { e.pin[q.id] = { x: e.ax, y: e.ay + K.GATE_HEAD + sw + pr.inRow(i) * K.ROW + K.ROW / 2 }; });
      outs.forEach(function (q, i) { e.pout[q.id] = { x: e.ax + e.w, y: e.ay + K.GATE_HEAD + sw + pr.outRow(i) * K.ROW + K.ROW / 2 }; });
    } else if (n.kind === "sticker") {
      var s = n.sticker || {};
      if (s.mark === "note") { e.w = s.width || 180; e.h = s.size || 130; } else { e.h = s.size || 40; e.w = Math.max(e.h, tw(n.label, e.h * 0.5) + 20); }
    } else {
      var pr2 = portRows(ins, outs, K.BOX_W), noteH = n.notes ? K.NOTE_ROW : 0;
      e.w = K.BOX_W; e.h = K.BOX_HEAD + noteH + K.PORT_HEAD + pr2.rows * K.ROW + 10; e.pr = pr2; e.noteH = noteH;
      var pt = K.BOX_HEAD + 5 + K.PORT_HEAD + noteH;
      ins.forEach(function (q, i) { e.pin[q.id] = { x: e.ax, y: e.ay + pt + pr2.inRow(i) * K.ROW + K.ROW / 2 }; });
      outs.forEach(function (q, i) { e.pout[q.id] = { x: e.ax + e.w, y: e.ay + pt + pr2.outRow(i) * K.ROW + K.ROW / 2 }; });
    }
    e.depth = depth(n);
    L.set(n.id, e);
  });
  return L;
}
// ปลายท่อ: กรุ๊ปมีพอร์ตสองหน้า (นอก/ใน) ดูตารางใน docs/flow-format.md
function endPoint(L, end, side) {
  var e = L.get(end.node);
  if (!e) return null;
  var n = e.n, pt = null;
  if (n.kind === "group") {
    var isIn = (n.inputs || []).some(function (p) { return p.id === end.port; });
    if (side === "from") pt = isIn ? e.pinI[end.port] : e.pout[end.port];
    else pt = isIn ? e.pin[end.port] : e.poutI[end.port];
    if (!pt && !e.collapsed) return { x: side === "from" ? e.ax + e.w : e.ax, y: e.ay + 40, broken: true, e: e };
    if (!pt) return { hiddenEnd: true, e: e };
  } else {
    pt = side === "from" ? e.pout[end.port] : e.pin[end.port];
    if (!pt) return { x: side === "from" ? e.ax + e.w : e.ax, y: e.ay + 24, broken: true, e: e };
  }
  return { x: pt.x, y: pt.y, e: e };
}
function curve(a, b) {
  var dx = Math.max(40, Math.abs(b.x - a.x) / 2);
  if (b.x < a.x) dx = Math.max(80, Math.min(260, Math.abs(b.x - a.x) / 3 + 60));
  return "M" + a.x.toFixed(1) + " " + a.y.toFixed(1) + " C" + (a.x + dx).toFixed(1) + " " + a.y.toFixed(1) + " " +
    (b.x - dx).toFixed(1) + " " + b.y.toFixed(1) + " " + b.x.toFixed(1) + " " + b.y.toFixed(1);
}

// ---------- ป้ายและไอคอน ----------
var GATE_ICON = { valve: "⊘", store: "📥", send: "📤", receive: "📨", backup: "🗄", memory: "🛢", claim: "🎫", clock: "⏰",
  delay: "⏳", filter: "IF", "switch": "⑂", and: "AND", or: "OR", xor: "XOR", timeout: "⏱", not: "NOT", paste: "📝", buffer: "⧉" };
var GATE_NAME = { valve: "วาล์ว", store: "กล่องเก็บของ", send: "ส่งไปโรงงานอื่น", receive: "รับจากโรงงานอื่น", backup: "กล่อง Backup",
  memory: "ถังจำ (เช็กซ้ำ)", claim: "จองคิว", clock: "นาฬิกา", delay: "หน่วงเวลา", filter: "IF ถ้า…", "switch": "แยกทาง ตามป้าย",
  and: "AND และ", or: "OR หรือ", xor: "XOR มาก่อนได้ทำก่อน", timeout: "จับเวลา", not: "NOT", paste: "ก๊อปวาง ChatGPT", buffer: "Buffer สะสม" };
var EX_ICON = { agent: "🤖", python: "🐍", "agent-python": "🤖", api: "🔌", combine: "📋", docs: "📄", none: "▫", passthrough: "▫", script: "▫", "llm-cli": "🤖" };
var EX_NAME = { agent: "AI (Agent)", python: "โปรแกรม Python", "agent-python": "AI + Python", api: "ส่ง API (ChatGPT)", combine: "รวมโจทย์",
  docs: "เอกสาร", none: "ยังไม่แปะอะไร", passthrough: "ส่งผ่าน", script: "คำสั่ง", "llm-cli": "AI" };
function gateIcon(g) { return g.type === "store" && g.mode === "cabinet" ? "🗂" : (GATE_ICON[g.type] || "◇"); }
function gateSub(g, open) {
  switch (g.type) {
    case "valve": return "วาล์ว · " + (open ? "เปิด" : "ปิด");
    case "store": return g.mode === "cabinet" ? "ตู้เอกสาร · ส่งเองตามลำดับ" : "เก็บของไว้ข้ามรอบ";
    case "send": return "ส่งไป → " + (g.factory || "(ยังไม่เลือก)");
    case "receive": return g.autostart ? "รับของ · เริ่มรันเอง" : "รับของ · ต้องกดเริ่มเอง";
    case "backup": return "สำเนาไว้ดู";
    case "memory": return "ถัง " + (g.bucket || "");
    case "claim": return "ถัง " + (g.bucket || "");
    case "clock": return g.daily ? "ทุกวัน " + g.daily : g.every_minutes ? "ทุก " + g.every_minutes + " นาที" : "นาฬิกา";
    case "switch": return "ดูป้าย " + (g.field || "");
    case "filter": return (g.field || "") + " " + (g.op || "") + " " + (g.value == null ? "" : g.value);
    case "paste": return g.mode === "prompt" ? "โจทย์ให้ก๊อปไปวาง" : "วางคำตอบกลับ";
    default: return GATE_NAME[g.type] || g.type || "";
  }
}
var ST_NAME = { "new": "ของใหม่ (v2)", touch: "ของทีมที่แตะ", gone: "หายไปในผังหลัง", willtouch: "จะถูกแตะตอนติดตั้ง" };
function tipFor(e, st) {
  var n = e.n, lines = [];
  if (st && ST_NAME[st]) lines.push("● " + ST_NAME[st]);
  if (n.kind === "group") lines.push("กรุ๊ป: " + n.label + (e.collapsed ? " (พับอยู่)" : ""));
  else if (n.kind === "gate") { var g = n.gate || {}; lines.push((GATE_NAME[g.type] || "เกต") + ": " + n.label); lines.push(gateSub(g, e.open));
    if (g.type === "send" && g.inbox) lines.push("ช่องรับปลายทาง: " + g.inbox);
    if (g.type === "store" && g.mode !== "cabinet") lines.push("ช่องออก: " + (e.open ? "เปิด" : "ปิด")); }
  else if (n.kind === "sticker") lines.push("สติ๊กเกอร์: " + ((n.sticker || {}).text || n.label));
  else { var x = n.ex || {}; lines.push("กล่อง: " + n.label); lines.push((EX_NAME[x.type] || x.type) + (x.internet ? " · ออกเน็ตได้" : "") + (x.agent ? " · Agent " + x.agent : ""));
    if ((n.inputs || []).length) lines.push("ขาเข้า: " + n.inputs.map(function (p) { return p.name; }).join(", "));
    if ((n.outputs || []).length) lines.push("ขาออก: " + n.outputs.map(function (p) { return p.name; }).join(", ")); }
  if (n.detail) lines.push("💬 " + n.detail);
  lines.push("รหัส " + n.id);
  return lines.join("\n");
}

// ---------- วาดภาพผังเป็น SVG (ข้อความ) ----------
// ป้ายทุกอันมี data-f (เต็ม) data-w (กว้างสุด) data-b (ขนาดปกติ) data-m (ขนาดเล็กสุดบนจอ) data-x (ขยายได้กี่เท่า)
function T(cls, x, y, full, maxw, base, minPx, mul, extra) {
  return '<text class="' + cls + '" x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" font-size="' + base + '" data-f="' + esc(full) +
    '" data-w="' + maxw.toFixed(0) + '" data-b="' + base + '" data-m="' + minPx + '" data-x="' + mul + '"' + (extra || "") + '>' +
    esc(fit(full, maxw, base)) + '</text>';
}
function nodeStatus(view, w, id) {
  if (view === "after") return (w.st.nodes[id]) || "old";
  if (w.gone.nodes.indexOf(id) >= 0) return "gone";
  if ((w.lists.touches || []).some(function (t) { return t.id === id; })) return "willtouch";
  return "old";
}
function edgeStatus(view, w, id) {
  if (view === "after") return (w.st.edges[id]) || "old";
  if (w.gone.edges.indexOf(id) >= 0) return "gone";
  if ((w.lists.touches || []).some(function (t) { return t.id === id; })) return "touch";
  return "old";
}
function buildSvg(w, view, expandAll) {
  var flow = view === "after" ? w.after : w.before;
  if (!flow) return { svg: "", L: new Map(), bbox: null };
  var vstate = view === "after" ? w.valveState : null;
  var L = layout(flow, expandAll, vstate), tips = {};
  var groups = [], edgesOld = [], edgesHi = [], nodes = [], stickers = [];
  var newInside = {};
  if (view === "after") {
    L.forEach(function (e, id) {
      var st = w.st.nodes[id];
      if (!st || !e.hidden) return;
      for (var p = e.n.parent; p; p = (L.get(p) || { n: {} }).n.parent) { var pe = L.get(p); if (pe && pe.collapsed && !pe.hidden) { newInside[p] = (newInside[p] || 0) + 1; break; } }
    });
  }
  var minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  var sorted = Array.from(L.values()).sort(function (a, b) { return a.depth - b.depth; });
  sorted.forEach(function (e) {
    if (e.hidden) return;
    var n = e.n, st = nodeStatus(view, w, n.id), x = e.ax, y = e.ay;
    minX = Math.min(minX, x); minY = Math.min(minY, y - 30); maxX = Math.max(maxX, x + e.w); maxY = Math.max(maxY, y + e.h);
    tips[n.id] = tipFor(e, st);
    var s = "";
    if (n.kind === "group") {
      var cls = "grp st-" + st + (newInside[n.id] ? " inside-new" : "");
      s += '<g class="' + cls + '" data-id="' + esc(n.id) + '">';
      s += '<rect class="frame" x="' + x + '" y="' + y + '" width="' + e.w + '" height="' + e.h + '" rx="10"/>';
      s += '<rect class="ghead" x="' + x + '" y="' + y + '" width="' + e.w + '" height="' + K.GROUP_HEAD + '" rx="10"/>';
      var gl = (e.collapsed ? "▸ " : "") + n.label;
      s += T("gl", x + 14, y + 36, gl, e.w - 28, 20, 14, 14, ' data-gy="' + (y + 36) + '" data-gt="' + y + '" stroke-width="0"');
      if (e.collapsed) {
        s += T("sub", x + 14, y + e.h - 8, "พับอยู่" + (newInside[n.id] ? " · มีของใหม่ข้างใน " + newInside[n.id] + " ชิ้น" : ""), e.w - 28, 11, 9, 1);
      }
      var ins = n.inputs || [], outs = n.outputs || [], cy = y + K.GROUP_HEAD + 8;
      if (ins.length) s += T("pt gp", x + (e.collapsed ? 12 : 22), cy + 14, "ขาเข้า (input)", 140, 11, 8, 1, ' font-weight="600"');
      if (outs.length) s += T("pt gp", x + e.w - (e.collapsed ? 12 : 22), cy + 14, "ขาออก (output)", 140, 11, 8, 1, ' font-weight="600" text-anchor="end"');
      var colMax = e.collapsed ? e.w / 2 - 16 : K.GPORT_MAX;
      ins.forEach(function (p, i) { var yy = cy + K.PORT_HEAD + i * K.ROW + 16; s += T("pt gp", x + (e.collapsed ? 12 : 22), yy, (e.collapsed ? "" : "▸ ") + p.name, colMax, 12, 8, 1); });
      outs.forEach(function (p, i) { var yy = cy + K.PORT_HEAD + i * K.ROW + 16; s += T("pt gp", x + e.w - (e.collapsed ? 12 : 22), yy, p.name + (e.collapsed ? "" : " ▸"), colMax, 12, 8, 1, ' text-anchor="end"'); });
      Object.keys(e.pin).forEach(function (k) { s += '<circle class="pd" cx="' + e.pin[k].x + '" cy="' + e.pin[k].y + '" r="5"/>'; });
      Object.keys(e.pout).forEach(function (k) { s += '<circle class="pd" cx="' + e.pout[k].x + '" cy="' + e.pout[k].y + '" r="5"/>'; });
      s += "</g>";
      groups.push(s);
      return;
    }
    if (n.kind === "sticker") {
      var sk = n.sticker || {};
      var MARK = { check: "✓", cross: "✕", good: "ดี", normal: "กลางๆ", bad: "แย่", pass: "ผ่าน!" };
      s += '<g class="sk" data-id="' + esc(n.id) + '">';
      if (sk.mark === "note") {
        s += '<rect class="stk" x="' + x + '" y="' + y + '" width="' + e.w + '" height="' + e.h + '" rx="4"/>';
        s += T("sub", x + 8, y + 20, (sk.text || "").replace(/\n/g, " "), e.w - 16, 13, 9, 2);
      } else {
        s += '<text x="' + x + '" y="' + (y + e.h * 0.8) + '" font-size="' + (e.h * 0.8).toFixed(0) + '" font-weight="800" fill="' + esc(sk.color || "#c23b30") + '" opacity=".35">' + esc(MARK[sk.mark] || sk.mark || n.label) + '</text>';
      }
      s += "</g>";
      stickers.push(s);
      return;
    }
    s += '<g class="nd st-' + st + '" data-id="' + esc(n.id) + '">';
    s += '<rect class="body" x="' + x + '" y="' + y + '" width="' + e.w + '" height="' + e.h + '" rx="7"/>';
    var headH = n.kind === "gate" ? K.GATE_HEAD : K.BOX_HEAD;
    s += '<rect class="head" x="' + (x + 1) + '" y="' + (y + 1) + '" width="' + (e.w - 2) + '" height="' + (headH - 1) + '" rx="6"/>';
    var icon, sub;
    if (n.kind === "gate") {
      var g = n.gate || {};
      icon = gateIcon(g); sub = gateSub(g, e.open);
      if (g.color && /^#[0-9a-fA-F]{6}$/.test(g.color)) s += '<rect x="' + x + '" y="' + y + '" width="6" height="' + e.h + '" rx="3" fill="' + g.color + '"/>';
      if (g.type === "valve") {
        var vc = e.open ? "#1f9d55" : "#d1342f";
        s += '<circle cx="' + (x + 20) + '" cy="' + (y + 24) + '" r="15" fill="' + vc + '"/>';
        s += '<text x="' + (x + 20) + '" y="' + (y + 31) + '" font-size="20" text-anchor="middle" fill="#fff" font-weight="700">⊘</text>';
        s += '<g class="vpill"><rect x="' + (x + 8) + '" y="' + (y + K.GATE_HEAD + 2) + '" width="' + (e.w - 16) + '" height="24" rx="12" fill="' + vc + '"/>';
        s += '<text x="' + (x + e.w / 2) + '" y="' + (y + K.GATE_HEAD + 19) + '" font-size="14" text-anchor="middle" fill="#fff" font-weight="800">' + (e.open ? "เปิดอยู่" : "ปิดอยู่") + '</text></g>';
        icon = "";
      } else if (g.type === "store") {
        s += '<rect x="' + (x + 8) + '" y="' + (y + K.GATE_HEAD + 3) + '" width="' + (e.w - 16) + '" height="22" rx="11" fill="' + (e.open ? "#dff3e7" : "#f1efe9") + '" stroke="' + (e.open ? "#1f9d55" : "#b9b6ac") + '"/>';
        s += '<text class="sub" x="' + (x + e.w / 2) + '" y="' + (y + K.GATE_HEAD + 18) + '" font-size="12" text-anchor="middle">' +
          (g.mode === "cabinet" ? (e.open ? "🔓 ส่งเองอยู่" : "🔒 หยุดส่งอยู่") : (e.open ? "🔓 ช่องออกเปิด" : "🔒 ช่องออกปิด")) + '</text>';
      }
    } else {
      var ex = n.ex || {};
      icon = EX_ICON[ex.type] || "▫";
      sub = (EX_NAME[ex.type] || ex.type) + (ex.internet ? " · 🌐 ออกเน็ต" : "") + (ex.role === "qc" ? " · ให้คะแนน" : "");
    }
    var lx = x + (icon ? 34 : 40);
    if (icon) s += '<text x="' + (x + 8) + '" y="' + (y + 26) + '" font-size="' + (icon.length > 2 ? 11 : 18) + '" font-weight="800" fill="#4b4940">' + esc(icon) + '</text>';
    s += T("lb", lx, y + 19, n.label, x + e.w - 6 - lx, 13, 11, 2.6, ' data-ly="' + (y + 19) + '"');
    s += T("sub", lx, y + 37, sub, x + e.w - 6 - lx, 11, 9, 1);
    var ins2 = n.inputs || [], outs2 = n.outputs || [];
    if (e.pr) {
      ins2.forEach(function (p, i) { var pt = e.pin[p.id]; s += T("pt", x + 12, pt.y + 4, p.name + (p.required === false ? " (ไม่บังคับ)" : ""), e.w / (outs2[i] && e.pr.inRow(i) === e.pr.outRow(i) ? 2 : 1) - 18, 12, 8, 1); });
      outs2.forEach(function (p, i) { var pt = e.pout[p.id]; s += T("pt", x + e.w - 12, pt.y + 4, (n.kind === "gate" && (n.gate || {}).type === "store" && !e.open ? "🔒 " : "") + p.name, e.w / (ins2[i] && e.pr.inRow(i) === e.pr.outRow(i) ? 2 : 1) - 18, 12, 8, 1, ' text-anchor="end"'); });
    }
    Object.keys(e.pin).forEach(function (k) { s += '<circle class="pd" cx="' + e.pin[k].x + '" cy="' + e.pin[k].y + '" r="5"/>'; });
    Object.keys(e.pout).forEach(function (k) { s += '<circle class="pd" cx="' + e.pout[k].x + '" cy="' + e.pout[k].y + '" r="5"/>'; });
    s += "</g>";
    nodes.push(s);
  });
  flow.edges.forEach(function (ed) {
    var a = endPoint(L, ed.from || {}, "from"), b = endPoint(L, ed.to || {}, "to");
    if (!a || !b || a.hiddenEnd || b.hiddenEnd || a.e.hidden || b.e.hidden) return;
    var st = edgeStatus(view, w, ed.id);
    var cls = "e e-" + st;
    if (a.broken || b.broken) cls += " e-broken";
    var src = a.e.n;
    if (src.kind === "gate" && (src.gate || {}).type === "valve" && !a.e.open) cls += " e-shut";
    var mk = st === "new" ? "mN" : st === "touch" ? "mT" : st === "gone" ? "mG" : "mO";
    var p = '<path class="' + cls + '" d="' + curve(a, b) + '" marker-end="url(#' + mk + ')" data-eid="' + esc(ed.id) + '"/>';
    (st === "old" ? edgesOld : edgesHi).push(p);
  });
  var defs = '<defs>' + [["mO", "#a9a69c"], ["mN", "#c026d3"], ["mT", "#e07b00"], ["mG", "#d1342f"]].map(function (m) {
    return '<marker id="' + m[0] + '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="' + m[1] + '"/></marker>';
  }).join("") + '</defs>';
  var bbox = isFinite(minX) ? { x: minX, y: minY, w: maxX - minX, h: maxY - minY } : null;
  return { svg: defs + '<g class="world">' + groups.join("") + edgesOld.join("") + edgesHi.join("") + nodes.join("") + stickers.join("") + '</g>', L: L, bbox: bbox, tips: tips };
}

// ---------- ภาพรวมทั้งสาย ----------
function buildOverview(ov) {
  var colW = 250, gap = 60, pillH = 30, top = 58, n = ov.cols.length;
  var rows = Math.max(1, Math.max.apply(null, ov.cols.map(function (c) { return Math.max(c.receives.length, c.sends.length); })));
  var H = top + rows * (pillH + 10) + 30, W = n * colW + (n - 1) * gap + 20;
  var s = '<svg xmlns="http://www.w3.org/2000/svg" width="100%" style="max-width:' + W + 'px;min-width:900px" viewBox="0 0 ' + W + " " + H + '">';
  s += '<defs><marker id="oa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="context-stroke"/></marker></defs>';
  var pos = {}, COL = { ok: "#1f9d55", bad: "#d1342f", wait: "#d98a00" };
  ov.cols.forEach(function (c, i) {
    var x = 10 + i * (colW + gap);
    pos[c.n] = { x: x, recv: {}, send: {} };
    var fill = c.closed ? "#ecebe6" : "#fff", stroke = c.closed ? "#bdbab0" : (c.hasAfter ? "#2b2a26" : "#d98a00");
    s += '<rect x="' + x + '" y="6" width="' + colW + '" height="' + (H - 12) + '" rx="10" fill="' + fill + '" stroke="' + stroke + '" stroke-width="2"' + (c.closed ? ' stroke-dasharray="8 5"' : "") + '/>';
    s += '<text x="' + (x + 12) + '" y="28" font-size="15" font-weight="800" fill="#2b2a26">' + esc(fit(c.name, colW - 24, 15)) + '</text>';
    s += '<text x="' + (x + 12) + '" y="46" font-size="12" fill="' + (c.closed ? "#77746b" : c.hasAfter ? "#1f9d55" : "#b06f00") + '">' +
      esc(c.closed ? "ปิด · ไม่แตะในรอบนี้" : c.hasAfter ? "มีผังหลังแล้ว" : "ยังไม่มีผังหลัง") + '</text>';
    c.receives.forEach(function (r, k) {
      var y = top + k * (pillH + 10);
      pos[c.n].recv[r.id] = { x: x + 6, y: y + pillH / 2 };
      s += '<g><title>' + esc("เกตรับ " + r.label + " (" + r.id + ")\n" + r.reason + (r.autostart ? "\n⚠ ตั้งให้เริ่มรันเอง" : "")) + '</title>';
      s += '<rect x="' + (x + 6) + '" y="' + y + '" width="' + (colW / 2 - 9) + '" height="' + pillH + '" rx="8" fill="#fff" stroke="' + COL[r.status] + '" stroke-width="2.5"/>';
      s += '<text x="' + (x + 12) + '" y="' + (y + 20) + '" font-size="12" fill="#2b2a26">' + esc(fit("📨 " + r.label, colW / 2 - 20, 12)) + '</text></g>';
    });
    c.sends.forEach(function (l, k) {
      var y = top + k * (pillH + 10), px = x + colW / 2 + 3;
      pos[c.n].send[l.sendId] = { x: px + colW / 2 - 9, y: y + pillH / 2 };
      s += '<g><title>' + esc("เกตส่ง " + l.sendLabel + " (" + l.sendId + ")\nไป " + (l.factory || "?") + " · ช่องรับ " + (l.inbox || "?") + "\n" + l.reason) + '</title>';
      s += '<rect x="' + px + '" y="' + y + '" width="' + (colW / 2 - 9) + '" height="' + pillH + '" rx="8" fill="#fff" stroke="' + COL[l.status] + '" stroke-width="2.5"/>';
      s += '<text x="' + (px + 6) + '" y="' + (y + 20) + '" font-size="12" fill="#2b2a26">' + esc(fit("📤 " + l.sendLabel, colW / 2 - 20, 12)) + '</text></g>';
    });
    if (!c.receives.length && !c.sends.length && !c.closed)
      s += '<text x="' + (x + 12) + '" y="' + (top + 18) + '" font-size="12" fill="#77746b">' + esc(c.hasAfter ? "ไม่มีเกตข้ามเฝ้าใน เพิ่ม.json" : "รอผู้ช่วยทำผังหลัง") + '</text>';
  });
  // เส้นต่อระหว่างเฝ้า
  ov.links.forEach(function (l) {
    var a = pos[l.from] && pos[l.from].send[l.sendId];
    if (!a) return;
    var b = null;
    if (l.to && pos[l.to]) b = pos[l.to].recv[l.inbox] || { x: pos[l.to].x, y: a.y, miss: true };
    var col = COL[l.status];
    if (!b) { s += '<text x="' + (a.x + 6) + '" y="' + (a.y + 4) + '" font-size="18" fill="' + col + '">✕</text>'; return; }
    var dx = Math.max(40, (b.x - a.x) / 2);
    s += '<path d="M' + a.x + " " + a.y + " C" + (a.x + dx) + " " + a.y + " " + (b.x - dx) + " " + b.y + " " + b.x + " " + b.y + '" fill="none" stroke="' + col + '" stroke-width="3"' +
      (l.status === "ok" ? "" : ' stroke-dasharray="7 5"') + ' marker-end="url(#oa)"><title>' + esc(l.reason) + '</title></path>';
    if (b.miss && l.status === "bad") s +='<text x="' + (b.x - 22) + '" y="' + (b.y - 6) + '" font-size="20" font-weight="800" fill="' + col + '">✕</text>';
  });
  // เส้นจางระหว่างหัวเฝ้า = ลำดับของสาย
  for (var i = 0; i + 1 < n; i++) {
    var x1 = 10 + i * (colW + gap) + colW, x2 = x1 + gap;
    s += '<text x="' + ((x1 + x2) / 2) + '" y="30" font-size="22" text-anchor="middle" fill="#c9c6bd">→</text>';
  }
  return s + "</svg>";
}
function overviewList(ov) {
  if (!ov.links.length) return '<p class="muted">ยังไม่มีเกตส่งข้ามเฝ้าใน เพิ่ม.json ของผู้ช่วยคนไหนเลย · กลับมารันใหม่เมื่อผู้ช่วยทำเสร็จ</p>';
  var P = { ok: '<span class="pill p-ok">ตรงกัน</span>', bad: '<span class="pill p-bad">ไม่ตรง</span>', wait: '<span class="pill p-wait">รอ</span>' };
  return "<ul>" + ov.links.map(function (l) {
    var to = l.to ? "เฝ้า " + l.to : (l.factory || "?");
    return "<li>" + P[l.status] + " เฝ้า " + l.from + " " + esc(l.sendLabel) + " → " + esc(l.recvLabel || ("ช่องรับ " + (l.inbox || "?") + " ใน " + to)) +
      ' <span class="' + (l.status === "bad" ? "warn" : "muted") + '">· ' + esc(l.reason) + "</span></li>";
  }).join("") + "</ul>";
}

// ---------- แผงข้าง ----------
function sideHtml(w) {
  var h = "";
  h += '<h3>สีบนภาพ</h3>';
  h += '<div class="lg"><span class="sw" style="border-color:#c026d3;background:#fdf0fe"></span>ของใหม่ v2 (จาก เพิ่ม.json)</div>';
  h += '<div class="lg"><span class="sw" style="border-color:#e07b00;background:#fff3e0"></span>ของทีมที่ถูกแตะ</div>';
  h += '<div class="lg"><span class="sw" style="border-color:#c9c6bd;background:#f6f5f1"></span>ของเดิม ไม่เปลี่ยน (สีเทา)</div>';
  h += '<div class="lg"><span class="sw" style="border-color:#d1342f;border-style:dashed;background:#fdecec"></span>หายไปในผังหลัง (ดูในภาพ "ก่อน")</div>';
  h += '<div class="lg"><span class="pill p-open">⊘ เปิดอยู่</span><span class="pill p-shut">⊘ ปิดอยู่</span> วาล์ว · ท่อหลังวาล์วปิดเป็นเส้นประจาง</div>';
  h += '<div class="lg muted">🤖 AI · 🐍 โปรแกรม · 🌐 ออกเน็ต · 📥 กล่องเก็บของ · 🗂 ตู้เอกสาร · 📤 ส่งไปเฝ้าอื่น · 📨 รับจากเฝ้าอื่น · 🔌 ส่ง API · 📝 ก๊อปวาง · ⑂ แยกทาง · 🗄 Backup</div>';
  h += '<div class="lg muted">ชี้เมาส์ที่กล่องเพื่อดูชื่อเต็มและรายละเอียด · ลากเพื่อเลื่อน · หมุนลูกกลิ้งเพื่อซูม</div>';
  if (!w.hasAfter) {
    h += '<h3>ผังหลัง</h3><p class="warn">ยังไม่มีผังหลัง' + (w.dir ? "" : " (ยังไม่มีโฟลเดอร์ของผู้ช่วยเฝ้านี้)") + ' · ตอนนี้ดูได้แค่ผังก่อน</p>';
  }
  var L = w.lists;
  if (w.hasAfter) {
    h += '<h3>กรุ๊ปใหม่ (' + L.groups.length + ')</h3>';
    h += L.groups.length ? "<ul>" + L.groups.map(function (g) { return '<li class="go" data-go="' + esc(g.id) + '"><b>' + esc(g.label) + "</b> · กล่อง " + g.boxes + " · เกต " + g.gates + '<br><span class="muted">' + esc(g.where) + "</span></li>"; }).join("") + "</ul>" : '<p class="muted">ไม่มี</p>';
    h += '<h3>วาล์ว (' + L.valves.length + ')</h3>';
    h += L.valves.length ? "<ul>" + L.valves.map(function (v) {
      var p = v.open === true ? '<span class="pill p-open">เปิด</span>' : v.open === false ? '<span class="pill p-shut">ปิด</span>' : '<span class="pill p-unk">?</span>';
      return '<li class="go" data-go="' + esc(v.id) + '">' + p + " " + esc(v.label) + (v.type === "store" ? ' <span class="muted">(ช่องออกกล่องเก็บของ)</span>' : "") +
        (v.reason ? '<br><span class="muted">เพราะ ' + esc(v.reason) + "</span>" : '<br><span class="warn">ไม่ได้บอกเหตุผล</span>') + (v.found ? "" : ' <span class="warn">· ไม่เจอในผังหลัง</span>') + "</li>";
    }).join("") + "</ul>" : '<p class="muted">ไม่มี</p>';
    h += '<h3>ทางเข้า-ออกข้ามเฝ้า (' + L.cross.length + ')</h3>';
    h += L.cross.length ? "<ul>" + L.cross.map(function (c) {
      var t;
      if (c.kind === "send") t = "เฝ้า " + w.n + " " + c.label + " → " + (c.factory || "?") + " · ช่องรับ " + (c.inbox || "?");
      else t = "เฝ้า " + w.n + " " + c.label + (c.autostart ? ' <span class="warn">(เริ่มรันเอง!)</span>' : " (ต้องกดเริ่มเอง)");
      return '<li class="go" data-go="' + esc(c.id) + '">' + (c.kind === "send" ? "📤 " : "📨 ") + (c.kind === "send" ? esc(t) : t) + (c.found ? "" : ' <span class="warn">· ไม่เจอในผังหลัง</span>') + "</li>";
    }).join("") + "</ul>" : '<p class="muted">ไม่มี</p>';
    h += '<h3>แตะของทีม (' + L.touches.length + ')</h3>';
    h += L.touches.length ? "<ul>" + L.touches.map(function (t) {
      return '<li class="go" data-go="' + esc(t.id) + '"><b>' + esc(t.label) + "</b>" + (t.declared ? "" : ' <span class="warn">(ไม่ได้แจ้ง)</span>') +
        (t.kind ? ' <span class="muted">· ' + esc(t.kind) + "</span>" : "") + (t.found ? "" : ' <span class="muted">(ไม่ใช่ของบนผัง เช่น Note)</span>') +
        (t.why ? '<br><span class="muted">เพราะ ' + esc(t.why) + "</span>" : "") +
        (t.before || t.after ? '<br><span class="muted">ก่อน: ' + esc(t.before || "-") + "<br>หลัง: " + esc(t.after || "-") + "</span>" : "") + "</li>";
    }).join("") + "</ul>" : '<p>ไม่แตะของทีม</p>';
  }
  if (w.warnings.length) h += '<h3 class="warn">ข้อควรดู (' + w.warnings.length + ')</h3><ul>' + w.warnings.map(function (x) { return '<li class="warn">' + esc(x) + "</li>"; }).join("") + "</ul>";
  else if (w.hasAfter) h += '<h3>ข้อควรดู</h3><p class="muted">ไม่มี · ของที่แจ้งใน เพิ่ม.json ตรงกับที่เทียบผังเจอ</p>';
  return h;
}

// ---------- หน้าจอ (ซูม เลื่อน แท็บ) ----------
var TABS = [];
var LOC = (typeof window !== "undefined" && window.location) || { hash: "" };
function labelUpdate(root, k) {
  var far = k < 0.45, vfar = k < 0.12;
  root.querySelectorAll("svg.flow").forEach(function (svg) {
    svg.classList.toggle("far", far); svg.classList.toggle("vfar", vfar);
    svg.querySelectorAll("text[data-f]").forEach(function (t) {
      var base = +t.getAttribute("data-b"), minPx = +t.getAttribute("data-m"), mul = +t.getAttribute("data-x");
      var fs = Math.min(base * mul, Math.max(base, minPx / k));
      fs = Math.round(fs * 2) / 2;
      if (+t.getAttribute("font-size") === fs && t.getAttribute("data-k") === "1") return;
      t.setAttribute("font-size", fs); t.setAttribute("data-k", "1");
      var full = t.getAttribute("data-f"), maxw = +t.getAttribute("data-w");
      t.textContent = fit(full, maxw, fs);
      var gy = t.getAttribute("data-gy");
      if (gy != null) { // ชื่อกรุ๊ปใหญ่กว่าหัวกรุ๊ป: ขึ้นไปยืนเหนือกรอบ เหมือนหน้าจอ ANVIL ตอนซูมออกไกล
        t.setAttribute("y", fs > 34 ? (+t.getAttribute("data-gt") - fs * 0.25) : gy);
        t.setAttribute("stroke-width", fs > 34 ? fs * 0.18 : 0);
      }
    });
  });
}
function makeTab(w, idx, host, barHost) {
  var tab = { w: w, idx: idx, view: w.hasAfter ? "after" : "before", expand: false, k: 0.3, x: 0, y: 0, built: null, fitted: false };
  var el = document.createElement("section");
  el.className = "tab"; el.setAttribute("data-tab", idx);
  el.innerHTML = '<div class="work"><div class="bar">' +
    '<button data-v="before">ก่อน</button><button data-v="after">หลัง</button><button data-v="both">ก่อน | หลัง คู่กัน</button>' +
    '<span class="sep"></span><button data-a="fit">⤢ พอดีจอ</button><button data-a="new">★ ดูเฉพาะของใหม่</button>' +
    '<span class="sep"></span><button data-a="expand">▾ กางกรุ๊ปที่พับ</button>' +
    '<span class="sep"></span><span class="muted">' + esc(w.name) + "</span></div>" +
    (w.hasAfter ? "" : '<div class="banner">ยังไม่มีผังหลัง · ผู้ช่วยเฝ้านี้ยังทำไม่เสร็จ (หรือยังไม่มีไฟล์ ผังหลัง.json) · ตอนนี้แสดงผังก่อนติดตั้งอย่างเดียว · รัน ทำภาพผัง.py ใหม่เมื่อผู้ช่วยเสร็จ</div>') +
    '<div class="panes"></div></div><aside class="side"></aside>';
  host.appendChild(el);
  tab.el = el;
  el.querySelector(".side").innerHTML = sideHtml(w);
  var btn = document.createElement("button");
  btn.innerHTML = esc("เฝ้า " + w.n) + '<span class="dot" style="background:' + (!w.hasAfter ? "#d98a00" : w.warnings.length ? "#d1342f" : "#1f9d55") + '"></span>';
  btn.title = !w.hasAfter ? "ยังไม่มีผังหลัง" : w.warnings.length ? "มีข้อควรดู " + w.warnings.length + " ข้อ" : "ไม่มีข้อควรดู";
  btn.addEventListener("click", function () { showTab(idx); });
  barHost.appendChild(btn);
  tab.btn = btn;
  el.querySelectorAll("[data-v]").forEach(function (b) {
    var v = b.getAttribute("data-v");
    if (v !== "before" && !w.hasAfter) b.disabled = true;
    b.addEventListener("click", function () { tab.view = v; render(tab); });
  });
  el.querySelector('[data-a="fit"]').addEventListener("click", function () { fitTo(tab, null); });
  var nb = el.querySelector('[data-a="new"]');
  if (!w.hasAfter) nb.disabled = true;
  nb.addEventListener("click", function () { focusNew(tab); });
  el.querySelector('[data-a="expand"]').addEventListener("click", function (ev) {
    tab.expand = !tab.expand; ev.currentTarget.classList.toggle("on", tab.expand); render(tab);
  });
  el.querySelector(".side").addEventListener("click", function (ev) {
    var li = ev.target.closest ? ev.target.closest("[data-go]") : null;
    if (li) goTo(tab, li.getAttribute("data-go"));
  });
  return tab;
}
function render(tab) {
  var w = tab.w, panes = tab.el.querySelector(".panes");
  tab.el.querySelectorAll("[data-v]").forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-v") === tab.view); });
  var views = tab.view === "both" ? ["before", "after"] : [tab.view];
  tab.built = {};
  panes.innerHTML = views.map(function (v) {
    return '<div class="pane" data-pv="' + v + '"><div class="cap">' + (v === "after" ? "หลังติดตั้ง" : "ก่อนติดตั้ง (ผังจริง 4 ธ.ค.)") + '</div><svg class="flow v-' + v + '" xmlns="http://www.w3.org/2000/svg"></svg></div>';
  }).join("");
  views.forEach(function (v) {
    var b = buildSvg(w, v, tab.expand);
    tab.built[v] = b;
    var svg = panes.querySelector('[data-pv="' + v + '"] svg');
    svg.innerHTML = b.svg || '<text x="20" y="40" font-size="16">ไม่มีผัง</text>';
    hookSvg(tab, svg, b);
  });
  if (!tab.fitted) { tab.fitted = true; fitTo(tab, null); } else apply(tab);
}
function apply(tab) {
  tab.el.querySelectorAll("svg.flow .world").forEach(function (g) {
    g.setAttribute("transform", "translate(" + tab.x.toFixed(1) + " " + tab.y.toFixed(1) + ") scale(" + tab.k.toFixed(5) + ")");
  });
  var q = Math.round(Math.log2(tab.k) * 10);
  if (tab.q !== q) { tab.q = q; labelUpdate(tab.el, tab.k); }
}
function paneSize(tab) {
  var svg = tab.el.querySelector("svg.flow");
  var r = svg ? svg.getBoundingClientRect() : { width: 800, height: 600 };
  return { w: r.width || 800, h: r.height || 600 };
}
function fitTo(tab, box) {
  if (!box) {
    var bs = Object.keys(tab.built || {}).map(function (v) { return tab.built[v].bbox; }).filter(Boolean);
    if (!bs.length) return;
    var x0 = Math.min.apply(null, bs.map(function (b) { return b.x; })), y0 = Math.min.apply(null, bs.map(function (b) { return b.y; }));
    var x1 = Math.max.apply(null, bs.map(function (b) { return b.x + b.w; })), y1 = Math.max.apply(null, bs.map(function (b) { return b.y + b.h; }));
    box = { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
  }
  tab.lastBox = box; tab.userMoved = false;
  var s = paneSize(tab), pad = 40;
  var k = Math.min((s.w - pad * 2) / Math.max(box.w, 50), (s.h - pad * 2 - 30) / Math.max(box.h, 50));
  tab.k = Math.max(0.02, Math.min(1.6, k));
  tab.x = (s.w - box.w * tab.k) / 2 - box.x * tab.k;
  tab.y = (s.h - box.h * tab.k) / 2 - box.y * tab.k + 14;
  apply(tab);
}
function rectOf(L, id) {
  var e = L.get(id);
  if (!e) return null;
  while (e.hidden && e.n.parent && L.get(e.n.parent)) e = L.get(e.n.parent);
  return { x: e.ax, y: e.ay, w: e.w, h: e.h, id: e.n.id };
}
// กดครั้งแรก = กรุ๊ปใหม่ทั้งหมด · กดต่อ = ทีละกรุ๊ป วนไป (ไม่มีกรุ๊ปใหม่ = ของใหม่ทุกชิ้น)
function focusNew(tab) {
  var w = tab.w;
  if (tab.view === "before") { tab.view = "after"; render(tab); }
  var L = tab.built.after.L, rs = [];
  var gs = (w.lists.groups || []).map(function (g) { return rectOf(L, g.id); }).filter(Boolean);
  if (gs.length) {
    var steps = gs.length > 1 ? gs.length + 1 : 1;
    var i = tab.newStep == null ? 0 : (tab.newStep + 1) % steps;
    tab.newStep = i;
    rs = i === 0 ? gs : [gs[i - 1]];
    var nb = tab.el.querySelector('[data-a="new"]');
    if (nb) nb.textContent = steps > 1 ? "★ ของใหม่ " + (i === 0 ? "ทั้งหมด" : i + "/" + gs.length) + " · กดต่อ" : "★ ดูเฉพาะของใหม่";
  } else {
    Object.keys(w.st.nodes).forEach(function (id) { if (w.st.nodes[id] === "new") { var r = rectOf(L, id); if (r) rs.push(r); } });
  }
  if (!rs.length) { alert("ไม่มีของใหม่ในผังหลังของ " + w.name); return; }
  var x0 = Math.min.apply(null, rs.map(function (r) { return r.x; })), y0 = Math.min.apply(null, rs.map(function (r) { return r.y; }));
  var x1 = Math.max.apply(null, rs.map(function (r) { return r.x + r.w; })), y1 = Math.max.apply(null, rs.map(function (r) { return r.y + r.h; }));
  fitTo(tab, { x: x0 - 40, y: y0 - 60, w: x1 - x0 + 80, h: y1 - y0 + 100 });
}
function goTo(tab, id) {
  var v = tab.view === "before" && tab.w.hasAfter ? "after" : tab.view;
  if (v !== tab.view) { tab.view = v; render(tab); }
  var b = tab.built.after || tab.built.before, r = rectOf(b.L, id);
  if (!r) {
    var ed = ((tab.w.after || tab.w.before || { edges: [] }).edges || []).filter(function (e) { return e.id === id; })[0];
    if (ed) r = rectOf(b.L, ed.from.node);
  }
  if (!r) return;
  fitTo(tab, { x: r.x - 300, y: r.y - 200, w: r.w + 600, h: r.h + 400 });
  tab.el.querySelectorAll('[data-id="' + r.id + '"]').forEach(function (g) {
    g.classList.remove("flash"); void g.getBoundingClientRect(); g.classList.add("flash");
  });
}
var TIP = null;
function hookSvg(tab, svg, built) {
  svg.addEventListener("wheel", function (ev) {
    ev.preventDefault();
    var r = svg.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top;
    var k2 = Math.max(0.02, Math.min(4, tab.k * Math.exp(-ev.deltaY * 0.0015)));
    tab.x = mx - (mx - tab.x) * (k2 / tab.k); tab.y = my - (my - tab.y) * (k2 / tab.k); tab.k = k2; tab.userMoved = true;
    apply(tab);
  }, { passive: false });
  var drag = null;
  svg.addEventListener("pointerdown", function (ev) {
    if (ev.button !== 0) return;
    drag = { x: ev.clientX, y: ev.clientY, tx: tab.x, ty: tab.y };
    svg.setPointerCapture(ev.pointerId); svg.classList.add("drag");
  });
  svg.addEventListener("pointermove", function (ev) {
    if (drag) { tab.userMoved = true; tab.x = drag.tx + ev.clientX - drag.x; tab.y = drag.ty + ev.clientY - drag.y; apply(tab); if (TIP) TIP.style.display = "none"; return; }
    var t = ev.target, g = t && t.closest ? t.closest("[data-id]") : null;
    if (g && built.tips[g.getAttribute("data-id")]) {
      TIP.textContent = built.tips[g.getAttribute("data-id")];
      TIP.style.display = "block";
      TIP.style.left = Math.min(ev.clientX + 14, window.innerWidth - 430) + "px";
      TIP.style.top = (ev.clientY + 14) + "px";
    } else TIP.style.display = "none";
  });
  var end = function () { drag = null; svg.classList.remove("drag"); };
  svg.addEventListener("pointerup", end); svg.addEventListener("pointercancel", end);
  svg.addEventListener("pointerleave", function () { if (TIP) TIP.style.display = "none"; });
}
function showTab(i) {
  TABS.forEach(function (t, j) { t.el.classList.toggle("on", i === j); t.btn.classList.toggle("on", i === j); });
  var t = TABS[i];
  if (!t.built) render(t); else if (!t.fitted2) { t.fitted2 = true; fitTo(t, null); }
}
function boot() {
  TIP = document.getElementById("tip");
  var ov = document.getElementById("ovpic");
  ov.innerHTML = buildOverview(DATA.overview);
  document.getElementById("ovlist").innerHTML = overviewList(DATA.overview);
  var host = document.getElementById("main"), bar = document.getElementById("tabs");
  DATA.watches.forEach(function (w, i) { var t = makeTab(w, i, host, bar); TABS.push(t); });
  // ลิงก์เปิดตรงจุดได้: #w=2&v=both&new=1&x=1 (เฝ้า · ก่อน/หลัง/คู่กัน · ดูเฉพาะของใหม่ · กางกรุ๊ปที่พับ)
  var h = {};
  String(LOC.hash || "").replace(/^#/, "").split("&").forEach(function (kv) { var p = kv.split("="); if (p[0]) h[decodeURIComponent(p[0])] = decodeURIComponent(p[1] || ""); });
  var first = Math.max(0, Math.min(TABS.length - 1, (+h.w || 1) - 1));
  var t0 = TABS[first];
  if (h.x === "1") { t0.expand = true; t0.el.querySelector('[data-a="expand"]').classList.add("on"); }
  if ((h.v === "before" || h.v === "after" || h.v === "both") && (h.v === "before" || t0.w.hasAfter)) t0.view = h.v;
  showTab(first);
  t0.fitted2 = true;
  if (h["new"] === "1" && t0.w.hasAfter) focusNew(t0);
  // จอเปลี่ยนขนาด: พอดีกับกรอบเดิมที่ดูอยู่ (ถ้ายังไม่ได้ลาก/ซูมเอง)
  window.addEventListener("resize", function () { TABS.forEach(function (t) { if (t.el.classList.contains("on") && !t.userMoved) fitTo(t, t.lastBox); }); });
  document.body.setAttribute("data-ok", "1");
}
if (typeof module !== "undefined" && module.exports) {
  module.exports = { DATA: DATA, layout: layout, buildSvg: buildSvg, buildOverview: buildOverview, overviewList: overviewList, sideHtml: sideHtml, fit: fit, tw: tw, boot: boot, TABS: TABS };
} else {
  window.addEventListener("error", function (e) { document.body.setAttribute("data-err", String(e.message)); });
  try { boot(); } catch (e) { document.body.setAttribute("data-err", String(e && e.stack || e)); throw e; }
}
"""

PAGE = """<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ภาพผังสาย v2 · ก่อน / หลังติดตั้ง</title>
<style>__CSS__</style></head>
<body>
<header><h1>ภาพผังสาย v2 · ก่อน / หลังติดตั้ง (ดูอย่างเดียว)</h1>
<span class="meta">ทำเมื่อ __WHEN__ · ผังก่อน = ของจริงที่ดึงไว้ 4 ธ.ค. · ผังหลัง = ของที่ผู้ช่วยเตรียม · สถานะวาล์วมาจากไฟล์ (ของจริงบน Server อาจต่าง)</span></header>
<details id="ov" open><summary>ภาพรวมทั้งสาย v2 · เฝ้า 1 → 2 → 3 → 4 (→ 5 ปิด) · เส้นเขียว = เกตส่งชี้ถูกเกตรับ · แดง = ไม่ตรง · ส้ม = รอผู้ช่วย</summary>
<div class="ovbody"><div id="ovpic"></div><div id="ovlist"></div></div></details>
<nav id="tabs"></nav>
<main id="main"></main>
<div id="tip"></div>
<script type="application/json" id="anvil-data">__DATA__</script>
<script>__JS__</script>
</body></html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="ทำภาพผังก่อน/หลังติดตั้งสาย v2 (ดูอย่างเดียว)")
    ap.add_argument("--ติดตั้ง", dest="inst", default=str(HERE), help="โฟลเดอร์ที่มี เฝ้า1..เฝ้า4 (ค่าปกติ: โฟลเดอร์นี้)")
    ap.add_argument("--ก่อน", dest="before", default=str(BEFORE_ROOT), help="โฟลเดอร์ผังก่อนติดตั้ง")
    ap.add_argument("--ออก", dest="out", default=str(HERE / "ภาพผัง_v2.html"), help="ไฟล์ html ที่จะเขียน")
    a = ap.parse_args()
    inst, before, out = Path(a.inst), Path(a.before), Path(a.out)

    watches = [watch_data(n, name, before, inst) for n, name in WATCHES]
    data = {"watches": watches, "overview": overview(watches)}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    when = _dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    page = (PAGE.replace("__CSS__", CSS).replace("__WHEN__", when)
            .replace("__JS__", JS.replace("</script", "<\\/script")).replace("__DATA__", blob))
    out.write_text(page, encoding="utf-8")

    print(f"เขียน {out} ({len(page.encode('utf-8')) // 1024} KB)")
    for w in watches:
        st = list(w["st"]["nodes"].values())
        if not w["hasAfter"]:
            print(f"- {w['name']}: ยังไม่มีผังหลัง" + (f" · {w['warnings'][0]}" if w["warnings"] else ""))
            continue
        print(f"- {w['name']}: ของใหม่ {st.count('new')} · แตะของทีม {st.count('touch')} · วาล์ว {len(w['lists']['valves'])} · "
              f"ข้ามเฝ้า {len(w['lists']['cross'])} · ข้อควรดู {len(w['warnings'])}")
        for x in w["warnings"]:
            print(f"    ! {x}")
    for l in data["overview"]["links"]:
        mark = {"ok": "ตรงกัน", "bad": "ไม่ตรง", "wait": "รอ"}[l["status"]]
        print(f"  [{mark}] เฝ้า {l['from']} {l['sendLabel']} → {l.get('factory')} / {l.get('inbox')} · {l['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
