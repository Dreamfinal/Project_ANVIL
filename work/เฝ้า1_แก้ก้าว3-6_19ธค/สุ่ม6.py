import json, random, re, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "เฝ้า1_แก้ก้าว1-2_19ธค")); from โกดัง import load
z, V, D, card = load(); N = [c for c, t in V.items() if t["เวลา"] >= "2026-12-17 22:20" and not re.search(r"Chinese car|China car|Woolworths|Blizzard|Epstein|hacking prison", t["หัวข่าว"])]
random.Random(61).shuffle(N); S = N[:70]
if __name__ == "__main__":
    for c in S:
        L = [" ".join(x.split()) for x in z.read(card[c]).decode("utf8", "replace").partition("## เนื้อข่าว")[2].strip().splitlines() if x.strip() and not x.startswith("คัดจากหน้า")]
        print(c[:5], V[c]["หัวข่าว"][:120], "|", L[0][:130])
