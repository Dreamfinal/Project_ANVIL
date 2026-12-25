import re,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
def show(job,pats):
    fs=[p for p in Path("งาน").glob(job+"-*/out/**/ต้นฉบับ/*กิ่ง-*") if p.is_file()]
    print("##",job,[(p.parts[1],p.name,p.stat().st_size) for p in fs])
    for p in fs:
        t=re.sub(r"\s+"," ",p.read_text(encoding="utf-8",errors="replace"))
        for q in pats:
            for m in list(re.finditer(q,t))[:2]: print("  ",p.name[:40],"|",q,"→",t[max(0,m.start()-160):m.end()+260])
show("c_44adf374bf",["QR","หลักฐานการ"])
show("b_b06a6a389e",["24604283","24632987","24x7|24X7|24×7|round the clock"])
show("c_b06a6a389e",[r"3\.3\.1","two weeks|24 hours"])
show("b_48adbd75bb",[r"\$32 billion",r"\$390 billion"])
show("c_48adbd75bb",["less than 1% of total revenue","November 19"])
