"""นับว่าเกณฑ์ราคาของผังจะเปิดเรื่องบ่อยแค่ไหน จากราคาปิดรายวันจริง (อ่านจากเว็บราคาตลาด ไม่เก็บไฟล์ ไม่ใช้ AI)"""
import json
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

IDX = {"S&P 500": "^GSPC", "Nasdaq": "^IXIC", "Dow": "^DJI", "Nikkei": "^N225", "Hang Seng": "^HSI", "Shanghai": "000001.SS", "STOXX 600": "^STOXX"}
MORE = {"FTSE": "^FTSE", "KOSPI": "^KS11", "ASX 200": "^AXJO", "Nifty": "^NSEI"}
OTHER = {"SET": "^SET.BK", "บาท": "THB=X", "WTI": "CL=F", "เบรนท์": "BZ=F"}


def hist(sym: str) -> dict:
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=2y&interval=1d"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40))["chart"]["result"][0]
    off = timezone(timedelta(seconds=r["meta"]["gmtoffset"]))
    return {datetime.fromtimestamp(t, off).date(): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}


def moves(h: dict, back: int = 1) -> dict:
    d = sorted(h)
    return {d[i]: (h[d[i]] / h[d[i - back]] - 1) * 100 for i in range(back, len(d))}


H, bad = {}, {}
for k, s in {**IDX, **MORE, **OTHER}.items():
    try:
        H[k] = hist(s)
    except Exception as e:  # noqa: BLE001
        bad[k] = repr(e)[:90]
print("ดึงไม่ได้:", bad)
for k, h in H.items():
    print(f"{k}: {len(h)} วัน {min(h)} ถึง {max(h)}")
end = max(H["S&P 500"])
for label, since in (("1 ปีล่าสุด", end - timedelta(days=365)), ("2 ปีล่าสุด", min(H["S&P 500"]))):
    print(f"\n== {label} (ตั้งแต่ {since})")
    for line in (1.5, 2.0, 2.5, 3.0):
        for name, group in (("7 ดัชนี", IDX), ("11 ดัชนี", {**IDX, **MORE})):
            days, who = defaultdict(list), Counter()
            for k in group:
                for d, m in moves(H.get(k, {})).items() if k in H else []:
                    if abs(m) >= line and d >= since:
                        days[d + timedelta(days=1 if k in ("S&P 500", "Nasdaq", "Dow", "STOXX 600", "FTSE") else 0)].append(k)  # วันที่ข่าวลงไทย
                        who[k] += 1
            print(f"ต่างประเทศ ≥{line}% {name}: {len(days)} วันข่าว · {dict(who)}")
    for k, lines in (("SET", (0.75, 1.0, 1.5, 2.0)), ("WTI", (2.0, 3.0, 4.0)), ("เบรนท์", (2.0, 3.0, 4.0)), ("บาท", (0.75, 1.0, 1.5, 2.0))):
        if k in H:
            m = {d: abs(v) for d, v in moves(H[k]).items() if d >= since}
            print(k, {f"≥{x}%": sum(v >= x for v in m.values()) for x in lines}, f"จาก {len(m)} วัน")
    if "บาท" in H:
        m5 = {d: abs(v) for d, v in moves(H["บาท"], 5).items() if d >= since}
        hit = sorted(d for d, v in m5.items() if v >= 2)
        runs = sum(1 for i, d in enumerate(hit) if i == 0 or (d - hit[i - 1]).days > 5)
        print(f"บาท 5 วันทำการ ≥2%: {len(hit)} วัน เป็น {runs} ช่วง")
    if "WTI" in H and "เบรนท์" in H:
        w, b = moves(H["WTI"]), moves(H["เบรนท์"])
        print("น้ำมัน WTI หรือเบรนท์ ≥2%:", sum(1 for d in set(w) | set(b) if d >= since and max(abs(w.get(d, 0)), abs(b.get(d, 0))) >= 2))
print("\n== เสริม: น้ำมันที่เกณฑ์สูงขึ้น · หุ้นไทยผ่านตัวแทน (กองทุน ETF ที่ตามดัชนี SET50 เพราะเว็บนี้ไม่มีประวัติ SET)")
since = end - timedelta(days=365)
w, b = moves(H["WTI"]), moves(H["เบรนท์"])
for x in (2, 3, 4, 5, 6):
    hit = [d for d in set(w) | set(b) if d >= since and max(abs(w.get(d, 0)), abs(b.get(d, 0))) >= x]
    print(f"น้ำมัน ≥{x}%: {len(hit)} วันต่อปี")
for s in ("TDEX.BK", "1DIV.BK"):
    try:
        m = {d: abs(v) for d, v in moves(hist(s)).items() if d >= since}
        print(s, {f"≥{x}%": sum(v >= x for v in m.values()) for x in (0.75, 1.0, 1.5, 2.0)}, f"จาก {len(m)} วัน")
    except Exception as e:  # noqa: BLE001
        print(s, repr(e)[:80])
