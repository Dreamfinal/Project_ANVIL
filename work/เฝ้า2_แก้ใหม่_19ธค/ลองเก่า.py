"""ข่าวเก่าที่รู้ปัญหาแล้ว 20 ใบ (ใช้แต่งคู่มือ ไม่นับในข้อสอบ) · python ลองเก่า.py [ครั้งที่]"""
from ห้องลอง import *
KNOWN = ["6f30", "83ae", "1dba", "9fd2", "ade5", "7696", "492a", "f7cd", "c3a2", "d1d4", "6558", "605b", "bb53", "aa6c", "762b", "5e55", "939d", "f9ab", "2b28", "68f9"]
CODES = [next(c for c in IN if c.startswith(k)) for k in KNOWN]
if __name__ == "__main__":
    X = many(CODES, again=int(sys.argv[1]) if len(sys.argv) > 1 else 0, n=20); [show(x) for x in X]
    ok = [x for x in X if "b" in x and "พัง" not in x["b"]]; print("\nสำเร็จ", len(ok), "/", len(X), "token", sum(x["token"] for x in X), "เฉลี่ย", sum(x["token"] for x in ok) // max(1, len(ok)), "ถามซ้ำ", sum(x["a"]["ครั้ง"] + x["b"]["ครั้ง"] - 2 for x in ok))
