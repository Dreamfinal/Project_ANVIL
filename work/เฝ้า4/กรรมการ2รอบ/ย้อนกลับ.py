"""ย้อนกลับเป็นกรรมการตัดสินครั้งเดียว (ใส่ เดิม/ คืน) · ไม่ใส่ --go = ดูอย่างเดียว"""
import subprocess, sys
from pathlib import Path
sys.exit(subprocess.call([sys.executable, str(Path(__file__).with_name("ติดตั้ง.py")), "--back", *sys.argv[1:]]))
