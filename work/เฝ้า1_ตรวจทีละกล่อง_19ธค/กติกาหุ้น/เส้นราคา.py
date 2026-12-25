"""เส้นราคาตามสถิติ (คุณTop 19 ธ.ค. 2569 "ใช้ตามสถิติ"): บอกว่าหัวข่าวราคาพูดถึงอะไร และต้องขยับเกินกี่ %
ดัชนี 2 · ทอง 3 · น้ำมัน คริปโต 5 · หุ้นใหญ่ 5 · หุ้นอื่น 8 · อย่างอื่น (ค่าเงิน โลหะ) 2 ตามเดิม"""
import json, re
from pathlib import Path
B = json.loads((Path(__file__).parent / "รายชื่อหุ้นใหญ่.json").read_text(encoding="utf8"))
EN = re.compile(r"^[\x00-\x7fÀ-ɏ’]+$"); TH = re.compile(r"[\u0e00-\u0e7f]"); ONLY_TH = set(B["ชื่อย่อที่ใช้เฉพาะหัวข่าวไทย"])
def rx(w): return rf"(?<![A-Za-z0-9]){re.escape(w)}(?![A-Za-z0-9])" if EN.match(w) else re.escape(w)
def big_rx(th): return re.compile("|".join(rx(w) for g in ("โลกและแบรนด์", "ไทย") for v in B[g].values() for w in sorted(v, key=len, reverse=True) if th or w not in ONLY_TH))
BIG = {t: big_rx(t) for t in (True, False)}
CRYPTO = re.compile(r"\b(?:bitcoin|btc|ether(?:eum)?|eth|solana|xrp|crypto)\b|บิตคอยน์|อีเธอร์|คริปโต", re.I)
OIL = re.compile(r"\b(?:oil|crude|wti|brent)\b|น้ำมัน", re.I); GOLD = re.compile(r"\b(?:gold|silver)\b|ทองคำ|ราคาทอง|ทองไทย|^ทอง", re.I)
INDEX = re.compile(r"\b(?:dow|nasdaq|s&p 500|wall st(?:reet)?|nikkei|kospi|hang seng|sensex|nifty|stoxx|(?:european|asian|global|us|u\.s\.|japanese|chinese|indian) (?:shares|stocks|equities))\b|^stocks (?:surge|slump|rally|tumble|jump|fall|rise|climb|sink)|ดาวโจนส์|แนสแด|ดัชนี|ตลาดหุ้น|นิกเกอิ|หุ้นไทย(?:ปิด|เปิด|เช้า|บ่าย)", re.I)
STOCK = re.compile(r"\b(?:stock|shares?|ipo listings?|listing)\b|หุ้น|HILITE", re.I)
MONEY = re.compile(r"\b(?:dollar|yen|euro|pound|sterling|yuan|rupee|baht|currenc(?:y|ies)|forex|copper|aluminium|nickel|iron ore|platinum|palladium|natural gas|yields?|bonds?|treasur(?:y|ies)|wheat|corn|coffee|cocoa)\b|ค่าเงิน|เงินบาท|เยน|ดอลลาร์|ทองแดง|ยีลด์|พันธบัตร", re.I)
WHY = re.compile(r"\b(?:on|after|as|amid|with|despite|ahead of|following|because|from)\b|หลัง|รับ|จาก|ท่ามกลาง", re.I)  # หลังคำนี้เป็นสาเหตุ ไม่ใช่ตัวที่ขยับ
LINES = {"ดัชนี": 2, "ทอง": 3, "น้ำมัน": 5, "คริปโต": 5, "หุ้นใหญ่": 5, "หุ้นอื่น": 8, "อื่น": 2}


def subject(head: str) -> str:
    """ดูส่วนหน้าคำเชื่อมสาเหตุก่อน ไม่เจอค่อยดูทั้งหัว · "Oracle stock rises on …" = Oracle"""
    first = WHY.split(head, 1)[0]
    big = BIG[bool(TH.search(head))]
    for part in (first, head):
        if INDEX.search(part): return "ดัชนี"
        if STOCK.search(part) or big.search(part): return "หุ้นใหญ่" if big.search(part) else "หุ้นอื่น"
        for k, r in (("คริปโต", CRYPTO), ("น้ำมัน", OIL), ("ทอง", GOLD)):
            if r.search(part): return k
        if MONEY.search(part): return "อื่น"
    return "หุ้นอื่น"  # ข่าวราคาที่ไม่ใช่ตลาด สินค้า หรือค่าเงิน = หุ้นที่หัวข่าวไม่เขียนคำว่าหุ้น (Zydus surges 8%)
