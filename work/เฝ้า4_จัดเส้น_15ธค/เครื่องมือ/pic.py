import json
def pic(L, R, labels, path, sc=6, hi=()):
    B = {n["id"]: n for n in L["nodes"]}
    X0 = min(n["x"] for n in B.values()) - 80; Y0 = min(n["y"] for n in B.values()) - 80
    X1 = max(n["x"] + n["w"] for n in B.values()) + 80; Y1 = max(n["y"] + n["h"] for n in B.values()) + 80
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{X0} {Y0} {X1-X0} {Y1-Y0}" width="{int((X1-X0)/sc)}" height="{int((Y1-Y0)/sc)}" font-family="Leelawadee UI,sans-serif">',
         f'<rect x="{X0}" y="{Y0}" width="{X1-X0}" height="{Y1-Y0}" fill="#f6f5f0"/>']
    def depth(i): return 0 if not B[i]["parentId"] else 1 + depth(B[i]["parentId"])
    for i in sorted([i for i in B if B[i]["type"] == "group"], key=depth):
        n = B[i]
        s.append(f'<rect x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" rx="16" fill="#fff" fill-opacity=".85" stroke="#888" stroke-width="4"/><text x="{n["x"]+20}" y="{n["y"]+44}" font-size="34" font-weight="700">{labels[i]}</text>')
    for k, r in R.items():
        if not r: continue
        p = r["pts"]; col = "#d33" if k in hi else "#c86"
        s.append(f'<polyline points="{" ".join(f"{p[j]},{p[j+1]}" for j in range(0,len(p),2))}" fill="none" stroke="{col}" stroke-width="{6 if k in hi else 3.5}" opacity=".8"/>')
    for i, n in B.items():
        if n["type"] != "group":
            c = "#fffaf0" if n["type"] == "gate" else "#fff"
            s.append(f'<rect x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" rx="10" fill="{c}" stroke="#555" stroke-width="2"/><text x="{n["x"]+8}" y="{n["y"]+28}" font-size="20">{labels[i][:20]}</text>')
    open(path, "w", encoding="utf-8").write("\n".join(s + ["</svg>"]))
