"""พิมพ์ท่อนในหน้ารอบๆ คำยก · python ท่อน.py <เลขข้อใน _ดิบ.json> [กว้าง]"""
import json, re, sys  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
R = json.loads((H / "_ดิบ.json").read_text(encoding="utf-8"))
flat = lambda s: re.sub(r"[\s|\"'“”‘’…*_#็-๎-]+", "", s).casefold()  # noqa: E731
wide = int(sys.argv[2]) if len(sys.argv) > 2 else 4
for k in sys.argv[1].split(","):
    o = R[int(k)]
    L = (H.parent.parent / o["หน้า"][0]).read_text(encoding="utf-8", errors="replace").splitlines()
    keep = set(range(0, 6))
    for q in re.split(r"…|\.\.\.", o["คำยก"]):
        q = flat(q)
        if len(q) < 4:
            continue
        j = "".join(flat(x) for x in L)
        at, pos = j.find(q), 0
        for i, x in enumerate(L):
            n = len(flat(x))
            if at >= 0 and pos + n > at and pos < at + len(q):
                keep |= set(range(max(0, i - wide), min(len(L), i + wide + 1)))
            pos += n
    print(f"\n===== [{k}] {o['ข่าว']} {o['รหัส']} ({len(L)} บรรทัด)\nข: {o['ข้อความ']}\nย: {o['คำยก'][:300]}")
    last = -1
    for i in sorted(keep):
        if i != last + 1:
            print("   ⋯")
        if L[i].strip():
            print(f"{i+1}: {L[i][:900]}")
        last = i
