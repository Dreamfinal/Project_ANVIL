"""เทสต์เดิมของเฝ้า 2 ทั้งชุด บน 2.0ก 2.0ข ตัวใหม่ ต่อจาก 4.1ข รุ่น 2.10"""
import unittest
import ทดสอบ_210 as t
import ทดสอบ_เฝ้า2 as w2
for k, d in (("a", "2.0ก คิดผู้อ่าน"), ("b", "2.0ข ด่านขนาด")): w2.RULES[k] = next((t.G / "เฝ้า2" / d).glob("*.rules.py"))
assert w2.nv is t.nv
if __name__ == "__main__":
    unittest.main(module=w2, verbosity=1)
