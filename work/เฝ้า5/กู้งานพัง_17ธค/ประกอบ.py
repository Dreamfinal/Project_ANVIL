"""1.1 บก.แปล: หมวดย่อยที่อยู่ใต้หมวดเดียว → ใช้หมวดนั้นเอง (คุณTop 17 ธ.ค. 2569 "กู้งานพัง") · เดิม/dfda9f36_w5_desk.py → ใหม่/w5_desk.py
เฉพาะไฟล์ของกล่อง 1.1 (ไฟล์ w5_desk.py ในเฝ้า 5 แยกเป็นหลายรุ่นอยู่ก่อนแล้ว · desk_head ทำงานเฉพาะใน 1.1)"""
from pathlib import Path
H = Path(__file__).resolve().parent
raw = (H / "เดิม/dfda9f36_w5_desk.py").read_bytes().decode("utf-8"); nl = "\r\n" if "\r\n" in raw else "\n"; t = raw.replace("\r\n", "\n")
old = '''        cat, sub = str(r.get("category") or "").strip(), str(r.get("subcat") or "").strip()
        if cat not in WEB_NEWS_TREE:'''
new = '''        cat, sub = str(r.get("category") or "").strip(), str(r.get("subcat") or "").strip()
        home = [c for c, subs in WEB_NEWS_TREE.items() if sub in subs]
        if (cat not in WEB_NEWS_TREE or sub not in WEB_NEWS_TREE[cat]) and len(home) == 1:
            cat = home[0]  # หมวดย่อยอยู่ใต้หมวดเดียว ใช้หมวดนั้นเอง ไม่ต้องตอบใหม่ (17 ธ.ค. 2569: ai กับ ipo อยู่ใต้ stocks AI เลือกหมวดผิด 3 ครั้งจน 3 ข่าวพัก)
        if cat not in WEB_NEWS_TREE:'''
assert t.count(old) == 1
t = t.replace(old, new)
(H / "ใหม่").mkdir(exist_ok=True); (H / "ใหม่/w5_desk.py").write_bytes(t.replace("\n", nl).encode("utf-8")); print("ประกอบแล้ว")
