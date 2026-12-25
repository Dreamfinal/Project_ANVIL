"""ดึงราคาจากฟีดโดยตรงแล้วคำนวณ 3 ช่วง (รายวัน รายสัปดาห์ ระหว่างวัน) ด้วยโค้ด ไม่ผ่าน AI
เขียนไฟล์ผลงานสำเร็จรูป: หัวแหล่งที่มา 5 บรรทัด + ตารางผลคำนวณ + ตารางราคาดิบจากฟีด

ใช้:
  python เครื่องมือ/fetch_price.py <สัญลักษณ์ Yahoo> <ไฟล์ปลายทาง.md>
      ดัชนี หุ้น หรือสัญญาที่มีรอบซื้อขายของตลาด เช่น ^GSPC หรือ GCG27.CMX
  python เครื่องมือ/fetch_price.py --fx <สัญลักษณ์ Yahoo> <ไฟล์ปลายทาง.md>
      คู่เงิน ตัดรอบวันที่ 17:00 น. นิวยอร์ก เช่น JPY=X
  python เครื่องมือ/fetch_price.py --contract <ราก> <ตลาดต่อท้าย> <เดือนในรอบ หรือ ALL> <บวกก่อนวันที่ 15> <บวกตั้งแต่วันที่ 15> <ไฟล์ปลายทาง.md>
      ฟิวเจอร์ส เลือกเดือนสัญญาตามกฎตายตัว เช่น --contract GC .CMX GJMQVZ 1 2
  python เครื่องมือ/fetch_price.py --binance <คู่ Spot> <ไฟล์ปลายทาง.md>
      คริปโต Spot จาก Binance ตัดรอบวันที่ 00:00 UTC เช่น BTCUSDT
  python เครื่องมือ/fetch_price.py --send <ไฟล์ราคาที่สคริปต์เขียน> <โฟลเดอร์ส่งงาน>
      คัดลอกไฟล์ราคาไปโฟลเดอร์ส่งงานแบบทุกไบต์ (ใช้หลังตรวจ Note แล้วว่าไม่ซ้ำ)
ชื่อไฟล์ปลายทางใส่ตัวแทนได้ สคริปต์เติมให้เอง: {symbol} = รหัสสินทรัพย์ตัวพิมพ์เล็ก (เช่น gcg27, gspc, usdjpy, btcusdt)
{session} = วันของรอบซื้อขายล่าสุดที่จบแล้ว YYYYMMDD · {today} = วันนี้ตามเวลาไทย YYYYMMDD
พิมพ์บรรทัดเดียว: OK ... หรือ ERROR ... (ERROR = ไม่ได้ไฟล์ ห้ามพิมพ์ตัวเลขเอง)
"""
import datetime as dt
import json
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request
from decimal import ROUND_HALF_EVEN, Decimal

UTC = dt.timezone.utc
ICT = dt.timezone(dt.timedelta(hours=7))
MONTH_CODES = "FGHJKMNQUVXZ"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept": "application/json,*/*"}


class Fail(Exception):
    pass


def get_json(urls):
    problem = ""
    for url in urls:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as res:
                return url, json.loads(res.read().decode("utf-8"), parse_float=Decimal)
        except urllib.error.HTTPError as e:
            problem = f"http={e.code} url={url}"
        except Exception as e:  # noqa: BLE001
            problem = f"{type(e).__name__}: {e} url={url}"
    raise Fail(problem)


def nth_sunday(year, month, n):
    d = dt.date(year, month, 1)
    d += dt.timedelta(days=(6 - d.weekday()) % 7)
    return d + dt.timedelta(weeks=n - 1)


def ny_offset(ts):
    """ชั่วโมงต่างจาก UTC ของนิวยอร์ก ณ เวลา ts (กฎ DST สหรัฐฯ ตั้งแต่ปี 2007)"""
    u = dt.datetime.fromtimestamp(ts, UTC)
    start = dt.datetime.combine(nth_sunday(u.year, 3, 2), dt.time(7), UTC)   # 02:00 EST
    end = dt.datetime.combine(nth_sunday(u.year, 11, 1), dt.time(6), UTC)    # 02:00 EDT
    return -4 if start <= u < end else -5


def ny(ts):
    off = ny_offset(ts)
    return dt.datetime.fromtimestamp(ts, dt.timezone(dt.timedelta(hours=off), "EDT" if off == -4 else "EST"))


def fmt_time(ts, tz=None):
    """เวลาท้องถิ่นของตลาด (ถ้ามี) และเวลาไทย"""
    ict = dt.datetime.fromtimestamp(ts, ICT).strftime("%Y-%m-%d %H:%M ICT")
    if tz is None:
        return ict
    loc = tz(ts) if callable(tz) else dt.datetime.fromtimestamp(ts, tz)
    return f"{loc.strftime('%Y-%m-%d %H:%M')} {loc.tzname()} / {ict}"


class Bar:
    __slots__ = ("ts", "o", "h", "l", "c")

    def __init__(self, ts, o, h, l, c):
        self.ts, self.o, self.h, self.l, self.c = int(ts), Decimal(str(o)), Decimal(str(h)), Decimal(str(l)), Decimal(str(c))


def yahoo(symbol, interval, rng):
    path = f"/v8/finance/chart/{urllib.parse.quote(symbol, safe='')}?interval={interval}&range={rng}"
    url, doc = get_json([f"https://query1.finance.yahoo.com{path}", f"https://query2.finance.yahoo.com{path}"])
    chart = doc.get("chart") or {}
    if chart.get("error") or not chart.get("result"):
        raise Fail(f"feed error={chart.get('error')} url={url}")
    res = chart["result"][0]
    meta = res["meta"]
    got = str(meta.get("symbol") or "")
    if symbol not in got and got not in symbol:
        raise Fail(f"symbol mismatch asked={symbol} got={got}")
    q = (res.get("indicators") or {}).get("quote") or [{}]
    q = q[0]
    bars, empty = [], []
    for i, ts in enumerate(res.get("timestamp") or []):
        vals = [(q.get(k) or [None] * (i + 1))[i] for k in ("open", "high", "low", "close")]
        if None in vals:
            empty.append(int(ts))  # แถวที่ราคาเป็น null: ไม่ใช้เป็นแท่ง แต่จดเวลาไว้ (แท่งรายวันว่างต้องประกอบใหม่)
            continue
        bars.append(Bar(ts, *vals))
    meta["_empty_ts"] = empty
    return url, meta, bars


def binance(symbol, interval, limit):
    path = f"/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    url, doc = get_json([f"https://api.binance.com{path}", f"https://data-api.binance.vision{path}"])
    if not isinstance(doc, list) or not doc:
        raise Fail(f"feed error={doc} url={url}")
    return url, [(Bar(k[0] // 1000, k[1], k[2], k[3], k[4]), k[6] // 1000) for k in doc]


def contract_symbol(root, suffix, months, add_early, add_late, now_ts):
    n = ny(now_ts)
    cycle = MONTH_CODES if months.upper() == "ALL" else months.upper()
    if any(c not in MONTH_CODES for c in cycle):
        raise Fail(f"bad month codes={months}")
    idx = n.year * 12 + (n.month - 1) + (add_early if n.day < 15 else add_late)
    for step in range(13):
        y, m = divmod(idx + step, 12)
        if MONTH_CODES[m] in cycle:
            return f"{root}{MONTH_CODES[m]}{y % 100:02d}{suffix}", f"{y}-{m + 1:02d}", n
    raise Fail("no contract month")


class Session:
    def __init__(self, key, bars, done):
        self.key, self.done = key, done            # key = วันของรอบซื้อขาย (date)
        self.o, self.c = bars[0].o, bars[-1].c
        self.h, self.l = max(b.h for b in bars), min(b.l for b in bars)
        self.first_ts, self.last_ts = bars[0].ts, bars[-1].ts


def week(d):
    return d.isocalendar()[:2]


def build(mode, args, now_ts):
    info = {"notes": [], "urls": []}
    if mode == "binance":
        symbol = args[0].upper()
        u1, daily = binance(symbol, "1d", 40)
        u2, intra_raw = binance(symbol, "5m", 1000)
        info["urls"] += [u1, u2]
        intra = [b for b, _ in intra_raw]
        sessions = [Session(dt.datetime.fromtimestamp(b.ts, UTC).date(), [b], close_ts < now_ts) for b, close_ts in daily]
        info.update(source="Binance Spot (api.binance.com) kline feed", name=f"{symbol} Spot", symbol=symbol,
                    market_tz=UTC, unit="quote asset of the pair", places=None,
                    latest=(intra[-1].c, min(intra[-1].ts + 300, int(now_ts))), session_rule="Daily session = 00:00-24:00 UTC (Binance 1d kline)",
                    intra_step="5m")
        return info, sessions, intra
    if mode == "contract":
        root, suffix, months = args[0].upper(), args[1].upper(), "".join(args[2:-2]).replace(" ", "").replace(",", "")
        try:
            a1, a2 = int(args[-2].lstrip("+")), int(args[-1].lstrip("+"))
        except ValueError:
            raise Fail(f"bad month offsets: {args[-2]} {args[-1]}") from None
        symbol, month, n = contract_symbol(root, suffix, months, a1, a2, now_ts)
        info["notes"].append(f"Contract month chosen by fixed rule: New York date {n.strftime('%Y-%m-%d')}, "
                             f"add {a1 if n.day < 15 else a2} month(s), cycle {months.upper()} -> {symbol} (delivery month {month})")
    else:
        symbol = args[0]
    if mode == "fx":
        u, meta, intra = yahoo(symbol, "5m", "1mo")
        if str(meta.get("instrumentType") or "").upper() != "CURRENCY":
            raise Fail(f"--fx is for currency pairs only, feed says {meta.get('instrumentType')} for {symbol}")
        info["urls"].append(u)
        groups = {}
        for b in intra:
            key = (ny(b.ts) + dt.timedelta(hours=7)).date()      # รอบวัน = 17:00 ถึง 17:00 น. นิวยอร์ก
            groups.setdefault(key, []).append(b)
        sessions = []
        for key in sorted(groups):
            if key.weekday() >= 5:
                continue
            end = dt.datetime.combine(key, dt.time(17), dt.timezone(dt.timedelta(hours=ny_offset(groups[key][-1].ts))))
            sessions.append(Session(key, groups[key], end.timestamp() <= now_ts))
        info.update(market_tz=ny, session_rule="Daily session = 17:00 New York to 17:00 New York (label = New York date of the session end); built by this script from 5-minute bars",
                    intra_step="5m")
    else:
        u1, meta, daily = yahoo(symbol, "1d", "3mo")
        u2, _, intra = yahoo(symbol, "5m", "5d")
        info["urls"] += [u1, u2]
        mtz = dt.timezone(dt.timedelta(seconds=int(meta.get("gmtoffset") or 0)), str(meta.get("timezone") or "LOCAL"))
        reg = ((meta.get("currentTradingPeriod") or {}).get("regular")) or {}
        live_from = int(reg.get("start") or 0)
        live = live_from <= now_ts < int(reg.get("end") or 0)
        tzname = str(meta.get("exchangeTimezoneName") or "")

        def local_date(ts):
            """วันท้องถิ่นของตลาด ณ เวลา ts (ฟีดให้ค่าต่างเวลาปัจจุบันค่าเดียว จึงต้องกันวันเลื่อนช่วงเปลี่ยนเวลาออมแสง)"""
            if tzname == "America/New_York":
                return ny(ts).date()
            if tzname == "America/Chicago":
                return (ny(ts) - dt.timedelta(hours=1)).date()
            loc = dt.datetime.fromtimestamp(ts, mtz)
            if loc.hour == 23:      # แท่งที่เริ่ม 00:00 ท้องถิ่นแต่ค่าต่างเวลาคลาด 1 ชั่วโมง
                loc += dt.timedelta(hours=1)
            return loc.date()

        sessions = []
        for b in daily:
            key = local_date(b.ts)
            if sessions and sessions[-1].key == key:      # ฟีดซ้ำแท่งของวันเดียวกัน ใช้แท่งหลังสุด
                sessions.pop()
            sessions.append(Session(key, [b], not (live and b.ts >= live_from)))
        rule = f"Daily session = exchange session as delivered by the feed's 1d bars (exchange time zone {meta.get('exchangeTimezoneName')})"
        if len(sessions) < 3:       # ฟีดรายวันของบางตลาดไม่มีประวัติ ให้ประกอบรอบวันจากแท่ง 5 นาทีแทน
            u3, _, month = yahoo(symbol, "5m", "1mo")
            info["urls"].append(u3)
            groups = {}
            for b in month:
                groups.setdefault(local_date(b.ts), []).append(b)
            sessions = [Session(k, groups[k], not (live and groups[k][-1].ts >= live_from)) for k in sorted(groups)]
            rule = f"Daily session = exchange-local calendar day, built by this script from 5-minute bars because the feed's 1d bars had no history (exchange time zone {meta.get('exchangeTimezoneName')})"
        else:
            # ฟีดรายวันบางครั้งมีแถวของรอบล่าสุดแต่ราคาว่าง (null) ทั้งแถว ถ้าข้ามไปเฉย ๆ รอบนั้นหายทั้งวัน
            # หุ้น/ดัชนี/ETF: วันปฏิทินท้องถิ่น = รอบซื้อขาย จึงประกอบรอบนั้นจากแท่ง 5 นาทีของวันเดียวกันได้
            # ชนิดอื่น (เช่น ฟิวเจอร์สที่รอบข้ามเที่ยงคืน) ไม่ประกอบ แต่บอกในไฟล์ว่ารอบนั้นหายจากฟีด
            # เฉพาะแถวว่างที่ใหม่กว่ารอบล่าสุดที่มีราคา (แถวว่างเก่า ๆ มักเป็นวันหยุด ไม่ใช่รอบที่หาย)
            have = {s.key for s in sessions}
            last_have = max(have) if have else None
            today_local = local_date(now_ts)
            missing = sorted(k for k in {local_date(t) for t in meta.get("_empty_ts") or []} - have
                             if last_have is None or k > last_have)
            if missing:
                groups = {}
                for b in intra:
                    groups.setdefault(local_date(b.ts), []).append(b)
                kind = str(meta.get("instrumentType") or "").upper()
                for key in missing:
                    if not groups.get(key) and key >= today_local:
                        continue    # แถวจองของวันนี้ก่อนตลาดเปิด ยังไม่มีการซื้อขาย ไม่ใช่รอบที่หาย
                    if kind in ("EQUITY", "INDEX", "ETF") and groups.get(key):
                        g = groups[key]
                        sessions.append(Session(key, g, not (live and g[-1].ts >= live_from)))
                        info["notes"].append(f"Session {key}: the feed's 1d bar was empty, so this session was built by this script "
                                             f"from {len(g)} 5-minute bars of that exchange-local day")
                    else:
                        info["notes"].append(f"Session {key}: the feed's 1d bar was empty and could not be rebuilt from 5-minute bars; "
                                             f"this session is missing from the tables below")
                sessions.sort(key=lambda s: s.key)
        info.update(market_tz=mtz, session_rule=rule, intra_step="5m")
    places = meta.get("priceHint")
    info.update(source="Yahoo Finance (finance.yahoo.com) chart feed", symbol=symbol,
                name=str(meta.get("longName") or meta.get("shortName") or symbol),
                unit=str(meta.get("currency") or "not stated by feed"), places=int(places) if places is not None else None,
                exchange=str(meta.get("fullExchangeName") or meta.get("exchangeName") or ""),
                kind=str(meta.get("instrumentType") or ""))
    if meta.get("regularMarketPrice") is not None and meta.get("regularMarketTime"):
        info["latest"] = (Decimal(str(meta["regularMarketPrice"])), int(meta["regularMarketTime"]))
    elif intra:
        info["latest"] = (intra[-1].c, intra[-1].ts)
    else:
        raise Fail("no latest price in feed")
    return info, sessions, intra


def render(info, sessions, intra, now_ts):
    places = info["places"]

    def px(v):
        if places is None:
            s = format(v.normalize(), "f")
            return s
        return format(v.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_EVEN), "f")

    def chg(ref, end):
        ref, end = Decimal(px(ref)), Decimal(px(end))      # คำนวณจากราคาที่แสดงในตาราง เพื่อให้ตรวจทานด้วยมือได้ตรงกัน
        pct = ((end / ref - 1) * 100).quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)
        diff = end - ref
        return ("+" if diff > 0 else "") + format(diff, "f"), ("+" if pct > 0 else "") + format(pct, "f") + "%"

    tz = info["market_tz"]
    done = [s for s in sessions if s.done]
    rows = []
    # รายวัน
    if len(done) >= 2:
        a, b = done[-2], done[-1]
        d, p = chg(a.c, b.c)
        rows.append(("Daily", f"{px(a.c)} (close of session {a.key})", f"{px(b.c)} (close of session {b.key})", d, p, px(b.l), px(b.h),
                     f"range of session {b.key}"))
    else:
        rows.append(("Daily", "cannot compute", "cannot compute", "-", "-", "-", "-", "feed has fewer than two completed sessions"))
    # รายสัปดาห์
    latest_px, latest_ts = info["latest"]
    cur_key = sessions[-1].key if sessions else None
    prev = [s for s in done if cur_key and week(s.key) < week(cur_key)] if sessions else []
    this = [s for s in sessions if cur_key and week(s.key) == week(cur_key)]
    if prev and this and latest_ts > prev[-1].last_ts:
        ref = prev[-1]
        if this[-1].done:       # ไม่มีรอบที่กำลังซื้อขาย ใช้ราคาปิดของรอบล่าสุดที่จบแล้ว ไม่ใช้ราคาหลังจุดตัดรอบ
            end_px, end_txt = this[-1].c, f"{px(this[-1].c)} (close of session {this[-1].key}, no session in progress)"
            lo, hi = min(s.l for s in this), max(s.h for s in this)
        else:
            end_px, end_txt = latest_px, f"{px(latest_px)} (latest price {fmt_time(latest_ts, tz)})"
            lo, hi = min([s.l for s in this] + [latest_px]), max([s.h for s in this] + [latest_px])
        d, p = chg(ref.c, end_px)
        rows.append(("Weekly", f"{px(ref.c)} (close of session {ref.key}, last session of previous week)",
                     end_txt, d, p, px(lo), px(hi), f"range since session {this[0].key}"))
    else:
        rows.append(("Weekly", "cannot compute", "cannot compute", "-", "-", "-", "-",
                     "feed has no completed session of a previous week before the latest price"))
    # ระหว่างวัน (ตั้งแต่ 00:00 น. เวลาไทยของวันนี้)
    midnight = dt.datetime.fromtimestamp(now_ts, ICT).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    today = [b for b in intra if b.ts >= midnight]
    if today:
        d, p = chg(today[0].o, today[-1].c)
        rows.append(("Intraday", f"{px(today[0].o)} (open of first bar {fmt_time(today[0].ts)})",
                     f"{px(today[-1].c)} (close of last bar starting {fmt_time(today[-1].ts)})", d, p,
                     px(min(b.l for b in today)), px(max(b.h for b in today)), f"{len(today)} bars of {info['intra_step']} since 00:00 ICT today"))
    else:
        rows.append(("Intraday", "no trading yet today (ICT)", "no trading yet today (ICT)", "-", "-", "-", "-",
                     "no intraday bar starting on or after 00:00 ICT today"))
    out = [
        f"Source: {info['source']}",
        f"Document: {info['name']} ({info['symbol']}) price bars and computed changes",
        f"Published: latest price in feed at {fmt_time(latest_ts, tz)}",
        f"URL: {' ; '.join(info['urls'])}",
        f"Retrieved: {dt.datetime.fromtimestamp(now_ts, ICT).strftime('%Y-%m-%d %H:%M ICT')}",
        "",
        f"# {info['name']} ({info['symbol']}) price data",
        "",
        "All numbers below were read from the feed and computed by script (no manual typing).",
        f"- Instrument: {info['name']} | symbol {info['symbol']}" + (f" | {info.get('kind')} | {info.get('exchange')}" if info.get("exchange") else ""),
        f"- Price unit as stated by feed: {info['unit']}",
        f"- Latest price in feed: {px(latest_px)} at {fmt_time(latest_ts, tz)}",
        f"- {info['session_rule']}",
        "- Prices are closing prices from the feed, not official exchange settlement prices.",
        "- Formula: change % = (end price / reference price - 1) x 100" + (f"; prices shown to {places} decimals (feed priceHint)" if places is not None else ""),
    ]
    out += [f"- {n}" for n in info["notes"]]
    out += ["", "## Computed changes", "", "| Window | Reference price | End price | Change | Change % | Low | High | Note |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    out += ["", "## Daily sessions from feed (latest 15)", "", "| Session | Open | High | Low | Close | Status |", "| --- | --- | --- | --- | --- | --- |"]
    out += [f"| {s.key} | {px(s.o)} | {px(s.h)} | {px(s.l)} | {px(s.c)} | {'completed' if s.done else 'in progress'} |" for s in sessions[-15:]]
    out += ["", f"## Intraday bars from feed since 00:00 ICT today ({info['intra_step']})", ""]
    if today:
        out += ["| Bar start (ICT) | Open | High | Low | Close |", "| --- | --- | --- | --- | --- |"]
        out += [f"| {dt.datetime.fromtimestamp(b.ts, ICT).strftime('%Y-%m-%d %H:%M')} | {px(b.o)} | {px(b.h)} | {px(b.l)} | {px(b.c)} |" for b in today]
    else:
        out.append("No intraday bar starting on or after 00:00 ICT today.")
    return "\n".join(out) + "\n", rows


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "--send":
        try:
            src, folder = pathlib.Path(a[1]), pathlib.Path(a[2])
            data = src.read_bytes()
            if not data.startswith(b"Source: "):
                print(f"ERROR not a price file written by this script: {src}")
                return 1
            folder.mkdir(parents=True, exist_ok=True)
            (folder / src.name).write_bytes(data)       # คัดลอกทุกไบต์ ไม่แก้เนื้อไฟล์
        except Exception as e:  # noqa: BLE001
            print(f"ERROR {type(e).__name__}: {e}")
            return 1
        print(f"OK sent={(folder / src.name).as_posix()} bytes={len(data)}")
        return 0
    if len(a) == 3 and a[0] in ("--fx", "--binance"):
        mode, args, out = a[0][2:], a[1:2], a[2]
    elif len(a) >= 7 and a[0] == "--contract":
        mode, args, out = "contract", a[1:-1], a[-1]
    elif len(a) == 2 and not a[0].startswith("--"):
        mode, args, out = "market", a[:1], a[1]
    else:
        print("ERROR usage: python fetch_price.py [--fx SYMBOL | --binance PAIR | --contract ROOT SUFFIX MONTHS ADD1 ADD2 | SYMBOL] <output.md>  or  --send <file> <folder>")
        return 2
    now_ts = dt.datetime.now(UTC).timestamp()
    try:
        info, sessions, intra = build(mode, args, now_ts)
        text, rows = render(info, sessions, intra, now_ts)
    except Fail as e:
        print(f"ERROR {e}")
        return 1
    except Exception as e:  # noqa: BLE001
        print(f"ERROR {type(e).__name__}: {e}")
        return 1
    sym = info["symbol"]
    if mode == "fx":
        code = "".join(ch for ch in info["name"].lower() if ch.isalnum()) or sym
    elif mode == "contract":
        code = sym.split(".")[0]
    else:
        code = sym
    code = "".join(ch for ch in code.lower() if ch.isalnum())
    done = [s for s in sessions if s.done]
    out = out.replace("{symbol}", code).replace("{today}", dt.datetime.fromtimestamp(now_ts, ICT).strftime("%Y%m%d"))
    out = out.replace("{session}", done[-1].key.strftime("%Y%m%d") if done else "nosession")
    ok = ",".join(r[0].lower() for r in rows if r[4] != "-")
    if not ok:
        print(f"ERROR symbol={info['symbol']} computed=none (feed has no usable sessions); no file written")
        return 1
    try:
        path = pathlib.Path(out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    except Exception as e:  # noqa: BLE001
        print(f"ERROR cannot write {out}: {type(e).__name__}: {e}")
        return 1
    when = dt.datetime.fromtimestamp(now_ts, ICT).strftime("%Y-%m-%d %H:%M ICT")
    last = done[-1].key.isoformat() if done else "none"
    print(f"OK symbol={info['symbol']} computed={ok} last_session={last} retrieved=\"{when}\" saved={path.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
