import json,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8"); H=Path(__file__).resolve().parent
for n,t in {"48adbd75bb":"Nvidia","44adf374bf":"MGC","b06a6a389e":"IndiGo","2400c1ad09":"PCC"}.items():
    for a in "ขค":
        p=H/"เจาะ"/n/a/"ผล.json"
        if not p.exists(): print("##",t,a,"ไม่มีผล"); continue
        d=json.loads(p.read_text(encoding="utf-8"))
        for b in d["กิ่ง"]: print(f"\n## {t} {a} {b['รหัส']} {b['ผล']} · {b['คำถาม']}\n ตอบ: {b.get('คำตอบสั้น')}\n ช่องว่าง: {b.get('ช่องว่าง')}")
        for f in d["ข้อเท็จจริง"]: print(f"  - {f['รหัส']} [{f['ตรวจคำยก']}] {f['ข้อความ']}\n      “{f['คำยก']}” {d['แหล่ง'][f['แหล่ง']]['url']}")
