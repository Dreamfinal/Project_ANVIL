"""พิมพ์บัญชีเว็บดึงไม่ได้ของเครื่องนี้ (กติกานักค้นลำต้น · แผนแก้ลำต้น_1_ฉบับ2.md) · อ่านอย่างเดียว

python ดูบัญชีเว็บ.py [ไฟล์บัญชี]   (ไม่ใส่ = ~/.anvil/ลำต้น_เว็บดึงไม่ได้.json ไฟล์ที่เครื่องรับงานของเครื่องนี้ใช้)
"""
import datetime
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
F = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".anvil" / "ลำต้น_เว็บดึงไม่ได้.json"
DAYS = 7
if not F.exists():
    sys.exit(f"ยังไม่มีไฟล์ {F} (เครื่องนี้ใช้บัญชีตั้งต้น 6 เว็บที่ฝังในกติกา)")
book = json.loads(F.read_text(encoding="utf-8"))["เว็บ"]
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7)))


def since(e):
    try:
        return datetime.datetime.fromisoformat(e["เข้าบัญชี"]) if e.get("เข้าบัญชี") else None
    except ValueError:
        return None


on = {k: e for k, e in book.items() if since(e) and now - since(e) < datetime.timedelta(days=DAYS)}
print(f"ไฟล์ {F} · จดไว้ {len(book)} เว็บ · อยู่ในบัญชีตอนนี้ {len(on)} เว็บ\n")
print("| เว็บ | ในบัญชี | ล้ม/ได้ | ล้มติดกัน | เหตุล่าสุด | เข้าบัญชีเมื่อ |\n|---|---|---|---|---|---|")
for k, e in sorted(book.items(), key=lambda kv: (kv[0] not in on, -int(kv[1].get("ล้มรวม") or 0), kv[0])):
    print(f"| {k} | {'ใช่' if k in on else '-'} | {e.get('ล้มรวม', 0)}/{e.get('ได้รวม', 0)} | {e.get('ล้มติดกัน', 0)} | "
          f"{str(e.get('เหตุล่าสุด') or '')[:60]} | {str(e.get('เข้าบัญชี') or '')[:16]} |")
