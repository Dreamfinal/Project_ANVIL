"""build.py doc.json routes.json out_layout.json [moves.json] [--nolane id,id|all]
Layout สำหรับ routeCore.layRoutes: ขนาด/ตำแหน่งพอร์ตจากที่จอวัดไว้ (routes) · ตำแหน่งจากผัง (+ที่ขยับ)"""
import json, sys
def build(doc, laid, moves=None, nolane=()):
    moves = moves or {}
    N = {n["id"]: dict(n, **moves.get(n["id"], {})) for n in doc["nodes"]}
    R = {n["id"]: n for n in laid["nodes"]}
    ab = {}
    def at(i):
        if i in ab: return ab[i]
        n = N[i]; p = n.get("parent")
        o = at(p) if p else (0, 0)
        ab[i] = (o[0] + (n.get("x") or 0), o[1] + (n.get("y") or 0)); return ab[i]
    H = {}   # handle id -> (relx, rely, size)
    nodes = []
    for i, n in N.items():
        if n["kind"] == "sticker" or i not in R: continue
        r = R[i]; hid, par, srcs, tgts = r["s"].split("|")
        ids = [h for h in srcs.split(",") if h] + [h for h in tgts.split(",") if h]
        ow, oh = r["n"][2], r["n"][3]
        w = n.get("w") if n["kind"] == "group" and n.get("w") else ow
        h = n.get("h") if n["kind"] == "group" and n.get("h") else oh
        xy = r["n"][4:]
        hs = {}
        for k, hid_ in enumerate(ids):
            hx, hy = xy[2*k], xy[2*k+1]
            if n["kind"] == "group" and hx > ow / 2: hx += w - ow
            hs[hid_] = (hx, hy, 9 if hid_.endswith(":inner") else 11, hid_ in srcs.split(","))
        H[i] = hs
        x, y = at(i)
        src = [h for h in srcs.split(",") if h]; tg = [h for h in tgts.split(",") if h]
        cen = lambda h: [x + hs[h][0] + hs[h][2] / 2, y + hs[h][1] + hs[h][2] / 2]
        nodes.append({"id": i, "type": n["kind"], "hidden": hid == "1", "parentId": n.get("parent"), "x": x, "y": y, "w": w, "h": h,
                      "innerIn": [v for hh in src if hh.endswith(":inner") for v in cen(hh)] if n["kind"] == "group" else [],
                      "innerOut": [v for hh in tg if hh.endswith(":inner") for v in cen(hh)] if n["kind"] == "group" else [],
                      "outs": [] if n["kind"] == "group" else [hh for hh, _ in sorted(((hh, hs[hh][1]) for hh in src if not hh.endswith(":inner")), key=lambda t: t[1])]})
    def anc(i, g):
        while i:
            i = N[i].get("parent")
            if i == g: return True
        return False
    edges = []
    for e in doc["edges"]:
        a, b = e["from"]["node"], e["to"]["node"]; pa, pb = e["from"]["port"], e["to"]["port"]
        if N[a]["kind"] == "group": sh = f"gin:{pa}:inner" if anc(b, a) else f"gout:{pa}"
        else: sh = f"out:{pa}"
        if N[b]["kind"] == "group": th = f"gout:{pb}:inner" if anc(a, b) else f"gin:{pb}"
        else: th = f"in:{pb}"
        ha, hb = H[a].get(sh), H[b].get(th)
        pos = None
        if ha and hb:
            (ax, ay), (bx, by) = ab[a], ab[b]
            pos = {"sx": ax + ha[0] + ha[2], "sy": ay + ha[1] + ha[2] / 2, "tx": bx + hb[0], "ty": by + hb[1] + hb[2] / 2}
        home = (a if sh.endswith(":inner") else N[a].get("parent")) or (b if th.endswith(":inner") else N[b].get("parent"))
        lane = None if ("all" in nolane or e["id"] in nolane) else e.get("lane")
        edges.append({"id": e["id"], "hidden": False, "source": a, "target": b, "sourceHandle": sh, "targetHandle": th,
                      "lane": lane, "under": e.get("maxHops") is not None, "pos": pos, "home": home if pos else None})
    return {"nodes": nodes, "edges": edges}
if __name__ == "__main__":
    d = json.load(open(sys.argv[1], encoding="utf-8")); d = d.get("doc", d)
    laid = json.load(open(sys.argv[2], encoding="utf-8"))["laid"]
    mv = json.load(open(sys.argv[4], encoding="utf-8")) if len(sys.argv) > 4 and not sys.argv[4].startswith("--") else {}
    nl = ()
    if "--nolane" in sys.argv: nl = tuple(sys.argv[sys.argv.index("--nolane") + 1].split(","))
    json.dump(build(d, laid, mv, nl), open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False)
