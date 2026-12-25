"""ข้อ 2: ท่อไหนอยู่ในวง หรือรับงานที่วงส่งออก (คำนวณจากผังจริง ไม่พิมพ์รายชื่อเอง) → ต้องตั้ง maxHops 1000 · ดูอย่างเดียว"""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; f = json.loads((H.parent / "เฝ้า3_ตรวจทีละกล่อง_19ธค/หลักฐาน/ผังDev_19ธค.json").read_text(encoding="utf-8")); N = {n["id"]: n.get("label") for n in f["nodes"]}; E = f["edges"]
EXTRA = [("b_v2w3_53pick", "b_v2w3_53grow", "แตกต่อ"), ("b_v2w3_53end", "b_v2w3_53pick", "โตต่อ")]


def loop_edges(E):
    """กลุ่มมีช่องเข้ากับช่องออกคนละช่อง งานที่เข้าช่องหนึ่งไม่ได้โผล่อีกช่องเอง จึงนับช่องของกลุ่มแยกกัน"""
    at = lambda p: (p["node"], p["port"]) if p["node"].startswith("g_") else (p["node"], "")  # noqa: E731
    out = {}
    for a, b in [(at(e["from"]), at(e["to"])) for e in E] + [((x[0], ""), (x[1], "")) for x in EXTRA]: out.setdefault(a, set()).add(b)
    def reach(a):
        seen, todo = set(), [a]
        while todo:
            for y in out.get(todo.pop(), ()):
                if y not in seen: seen.add(y); todo.append(y)
        return seen
    R = {a: reach(a) for a in out}; ring = {a for a in out if a in R[a]}
    return {a for a, _ in ring}, [e for e in E if at(e["from"]) in ring]


if __name__ == "__main__":
    ring, es = loop_edges(E); print("กล่องในวง", sorted(N[x] for x in ring)); [print(e["id"], N[e["from"]["node"]], "→", N[e["to"]["node"]], "| เดิม", e.get("maxHops") or "10 (ค่าเริ่มต้น)") for e in es]
