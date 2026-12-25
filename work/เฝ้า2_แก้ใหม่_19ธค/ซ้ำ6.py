"""6 ใบที่กรรมการทั้งคู่ให้ตกข้อเท็จจริงในชุด 1 ทำใหม่ด้วยฉบับ สอบ2 (ผมอ่านเอง ไม่ส่งกรรมการ)"""
from ห้องลอง import *
X = many([next(c for c in IN if c.startswith(k)) for k in ("9e12", "39ae", "2d26", "638d", "1f36", "d150")], "สอบ2", n=6); print("token", sum(x["token"] for x in X))
for x in X: s = x["b"]["files"][f"ใบงาน-{x['ข่าว']}.md"].decode(); print("\n■", HEAD[x["ข่าว"]][:100]); print("\n".join(l for l in s.splitlines() if re.match(r"(คำถามหลัก|ทำไมผู้อ่าน|\d\. |- .*: |- เรื่องหลัก)", l) and "รหัสข่าว" not in l and "http" not in l and "category" not in l and "subcat" not in l)[:2600])
