"""ย้อนกลับให้กรรมการแต่ละสายใช้ไฟล์กติกาเดิมของตัวเอง (ใส่ เดิม/ กลับ) · ไม่ใส่ --go = ดูอย่างเดียว"""
import subprocess
import sys
from pathlib import Path

sys.exit(subprocess.call([sys.executable, str(Path(__file__).resolve().parent / "ติดตั้ง.py"), "--back", *sys.argv[1:]]))
