import re,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
p=next(Path("งาน/c_b06a6a389e-1/out").rglob("กิ่ง-B7-1-*")); t=re.sub(r"\s+"," ",p.read_text(encoding="utf-8"))
i=t.find("3.3.1 In order"); print(t[i:i+3300]); 
for q in("extraordinary","1.4"):
    for m in list(re.finditer(q,t))[:4]: print("\n>>",q,t[max(0,m.start()-250):m.end()+450])
print("\n== หน้าเดียวกันถูกดึงในรอบแรกไหม")
for f in (Path("ข่าว/b06a6a389e/จบรอบแรก/ต้นฉบับ")).iterdir():
    s=re.sub(r"\s+"," ",f.read_text(encoding="utf-8",errors="replace")); print(f.name,len(s),"3.3.2" in s,"INR 10,000" in s, "two weeks" in s)
import json
for x in ["_กิ่งทั้งหมด","_หลักฐาน"]:
    s=Path(f"ข่าว/b06a6a389e/จบรอบแรก/{x}-b06a6a389e.json").read_text(encoding="utf-8"); print(x,"ชดเชย" in s)
