"""ย้อนกลับเป็นกรรมการที่พักงานต่ำกว่า 60 (ใส่ เดิม/ กลับ) · ไม่ใส่ --go = ดูอย่างเดียว"""
import subprocess
import sys
from pathlib import Path

sys.exit(subprocess.call([sys.executable, str(Path(__file__).resolve().parent / "ติดตั้ง.py"), "--back", *sys.argv[1:]]))
