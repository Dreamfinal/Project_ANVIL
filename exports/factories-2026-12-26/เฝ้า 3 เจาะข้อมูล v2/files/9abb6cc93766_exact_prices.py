"""อ่านค่าเฉพาะช่วงที่โต๊ะตลาดล็อก และเก็บเหตุที่ยังใช้ข้อมูลไม่ได้รายตราสาร"""
import csv
import hashlib
import io
import json
import math
import re
from datetime import date, datetime, time, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC = timezone.utc
DAY = timedelta(days=1)

class DataIssue(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code

def instant(value):
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not d.tzinfo:
        raise ValueError("เวลาขาดเขตเวลา")
    return d

def local_zone(name, d):
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        fixed = {"UTC": 0, "Etc/UTC": 0, "Asia/Bangkok": 7}
        if name in fixed:
            return timezone(timedelta(hours=fixed[name]))
        if name in ("America/New_York", "America/Chicago") and d.year >= 2007:
            mar, nov = date(d.year,3,1), date(d.year,11,1)
            start = mar + timedelta(days=(6-mar.weekday())%7+7)
            end = nov + timedelta(days=(6-nov.weekday())%7)
            offset = -5 if name=="America/New_York" else -6
        elif name=="Europe/London" and d.year>=1996:
            mar, octo = date(d.year,3,31), date(d.year,10,31)
            start = mar-timedelta(days=(mar.weekday()-6)%7)
            end = octo-timedelta(days=(octo.weekday()-6)%7)
            offset = 0
        else:
            raise DataIssue("mismatch", "ยังตรวจเขตเวลาไม่ได้ "+name)
        if d in (start,end):
            raise DataIssue("mismatch","ต้องตรวจเขตเวลาในวันเปลี่ยนนาฬิกา")
        return timezone(timedelta(hours=offset+int(start<d<end)))

def download(url):
    try:
        with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; ANVIL market research)"}),timeout=15) as res:
            data=res.read(2500001)
    except HTTPError as e:
        if e.code in (400,404,422):  # 400: Yahoo's answer for a symbol it has no data for (DENN, MPX in round 1)
            raise DataIssue("unavailable",f"ผู้ให้ข้อมูลไม่มีรหัสหรือช่วงที่ขอ อาจเลิกซื้อขายหรือเปลี่ยนรหัสแล้ว (HTTP {e.code})") from e
        raise
    if len(data)>2500000:
        raise DataIssue("fetch_failed","ผู้ให้ข้อมูลส่งตารางใหญ่เกินอ่านได้ครบ")
    return data

def source_proof(url, raw):
    return dict(url=url,sha256=hashlib.sha256(raw).hexdigest())

def yield_pair(symbol, w, dates):
    if not re.fullmatch(r"DGS[1-9][0-9]?(?:MO)?",symbol) or w["asset"]!="YIELD" or w["unit"].upper()!="PERCENT" or w["zone"]!="America/New_York":
        raise DataIssue("mismatch","ชนิด หน่วย หรือเขตเวลาที่ขอไม่ตรงกับอนุกรมผลตอบแทนสหรัฐ")
    url="https://fred.stlouisfed.org/graph/fredgraph.csv?"+urlencode(dict(id=symbol,cosd=dates[0].date(),coed=dates[1].date()))
    raw=download(url)
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not {"observation_date",symbol}.issubset(reader.fieldnames or []):
        raise DataIssue("fetch_failed","อ่านวันที่หรือหัวคอลัมน์ผลตอบแทนจากคำตอบไม่ได้")
    data={r["observation_date"]:r[symbol] for r in reader}
    rows=[]
    for d in dates:
        if d.time()<time(23,59):
            raise DataIssue("mismatch","อนุกรมรายวันนี้ยืนยันค่าระหว่างวันตามเวลาที่ขอไม่ได้")
        value=data.get(d.date().isoformat())
        if value in (None,"","."):
            raise DataIssue("unavailable","ไม่พบค่ารายวันของ "+d.date().isoformat())
        rows.append(dict(day=d.date().isoformat(),at=d.isoformat(),close=float(value),precision="day"))
    return rows,[source_proof(url,raw)],symbol,"percent","FRED"

def chart_pair(symbol,w,dates):
    minute=w["kind"]=="minute_close"
    interval="1m" if minute else "1d"
    # Cover corporate actions between the two observations with the same response.
    ranges=[(dates[0]-timedelta(minutes=1),dates[1])] if minute else [(dates[0]-2*DAY,dates[1]+DAY)]
    indexed={};actions=set();proof=[];identity=None
    for start,end in ranges:
        params=dict(period1=int(start.timestamp()),period2=int(end.timestamp()),interval=interval,events="div,splits",includePrePost="false")
        url="https://query1.finance.yahoo.com/v8/finance/chart/"+quote(symbol,safe="")+"?"+urlencode(params)
        raw=download(url);root=json.loads(raw)["chart"]
        if not root.get("result"):
            raise DataIssue("unavailable","แหล่งข้อมูลไม่ส่งตารางสำหรับช่วงที่ล็อก")
        chart=root["result"][0];meta=chart["meta"]
        ident=(meta.get("symbol","").upper(),meta.get("instrumentType"),meta.get("currency"),meta.get("exchangeTimezoneName"))
        if ident[:3]!=(symbol,w["asset"],w["unit"].upper()) or meta.get("dataGranularity")!=interval or (identity and ident!=identity):
            raise DataIssue("mismatch","รหัส ชนิดสินทรัพย์ สกุลเงิน หรือความถี่ของข้อมูลต่างจากใบล็อก")
        identity=ident;zone=ident[3];proof.append(source_proof(url,raw))
        if not minute and zone!=w["zone"]:
            raise DataIssue("mismatch","เขตเวลาของวันซื้อขายต่างจากใบล็อก "+str(zone))
        for group in chart.get("events",{}).values():
            for item in group.values():
                ts=datetime.fromtimestamp(item["date"],UTC)
                actions.add(ts.astimezone(local_zone(zone,ts.date())).date())
        times=chart.get("timestamp") or []
        if not times:continue
        values=chart["indicators"]["quote"][0]
        adj=((chart["indicators"].get("adjclose") or [{}])[0].get("adjclose") or [None]*len(times)) if not minute else [None]*len(times)
        for i,t in enumerate(times):
            if values["close"][i] is None:continue
            ts=datetime.fromtimestamp(t,UTC)
            local=ts.astimezone(local_zone(zone,ts.date()))
            key=int(t)+60 if minute else local.date()
            if key in indexed:
                raise DataIssue("mismatch","พบมากกว่าหนึ่งแถวตรงกับช่วงที่ล็อก")
            indexed[key]=dict(close=float(values["close"][i]),timestamp=t,volume=(values.get("volume") or [None]*len(times))[i],adj=adj[i])
    rows=[]
    for d in dates:
        key=int(d.timestamp()) if minute else d.date()
        if key not in indexed:raise DataIssue("unavailable","ไม่มีแถวตรงกับ "+d.isoformat())
        if not minute:
            # A daily bar is labelled by session date. Its opening timestamp is not its close.
            # Use conservative completion bounds; the requested exact instant requires a minute bar.
            bound=time(23,59)
            if w["asset"] in ("INDEX","EQUITY","ETF"):
                bound={"America/New_York":time(16),"Asia/Bangkok":time(17)}.get(w["zone"],bound)
            if d.time()<bound:
                raise DataIssue("mismatch","แท่งรายวันยืนยันราคาภายในเวลาที่ล็อกไม่ได้")
        rows.append(dict(indexed[key],day=d.date().isoformat(),at=d.isoformat(),precision=interval))
    if any(dates[0].astimezone(local_zone(zone,dates[0].date())).date()<d<=dates[1].astimezone(local_zone(zone,dates[1].date())).date() for d in actions):
        # round 2 of the ladder test (20 Nov 2026): a dividend or split in the window is taken out with the source's
        # adjusted close (AT&T and Verizon were left out in round 1); a minute bar has none, so it still stops
        if minute or any(r.get("adj") is None for r in rows):
            raise DataIssue("mismatch","มีรายการแตกหุ้นหรือปันผลในช่วง ต้องตรวจฐานราคา")
        rows=[dict(r,raw_close=r["close"],close=float(r["adj"]),adjusted=True) for r in rows]
    rows=[{k:v for k,v in r.items() if k!="adj"} for r in rows]
    return rows,proof,meta.get("longName") or meta.get("shortName") or symbol,identity[2],meta.get("fullExchangeName") or meta.get("exchangeName")

def daily_history(symbol,w,before,after):
    """adjusted daily closes from ~6 months before the window to its end: what the normal move is measured on
    (round 2 of the ladder test, 20 Nov 2026: a move is news only when it is bigger than the usual one)"""
    params=dict(period1=int((before-200*DAY).timestamp()),period2=int((after+DAY).timestamp()),interval="1d",events="div,splits",includePrePost="false")
    url="https://query1.finance.yahoo.com/v8/finance/chart/"+quote(symbol,safe="")+"?"+urlencode(params)
    chart=json.loads(download(url))["chart"]["result"][0]
    zone=chart["meta"].get("exchangeTimezoneName") or w["zone"]
    closes=(chart["indicators"].get("adjclose") or [{}])[0].get("adjclose") or chart["indicators"]["quote"][0]["close"]
    out={}
    for t,c in zip(chart.get("timestamp") or [],closes):
        if c is None or not math.isfinite(c) or c<=0:continue
        ts=datetime.fromtimestamp(t,UTC);out[ts.astimezone(local_zone(zone,ts.date())).date().isoformat()]=float(c)
    return sorted(out.items())

def measure(u,cutoff):
    w=u["window"];symbol=u["symbol"].strip().upper()
    dates=[instant(w[k]) for k in ("before_at","after_at")]
    if not re.fullmatch(r"[A-Z0-9^.=_-]{1,24}",symbol) or dates[0]>=dates[1]:
        raise DataIssue("mismatch","รหัสหรือช่วงวันที่ไม่ถูกต้อง")
    for d in dates:
        if d.utcoffset()!=d.astimezone(local_zone(w["zone"],d.date())).utcoffset():
            raise DataIssue("mismatch","ส่วนต่าง UTC ไม่ตรงเขตเวลาที่ล็อก")
    kind=w["kind"]
    if kind not in ("daily_close","daily_yield","minute_close") or (kind=="daily_yield")!=(u["feed"]=="fred_yield"):
        raise DataIssue("mismatch","แหล่งข้อมูลไม่รองรับชนิดราคาที่ต้องใช้")
    if kind!="minute_close" and dates[0].date()==dates[1].date():
        raise DataIssue("mismatch","เปรียบเทียบสองเวลาในวันเดียวกันด้วยข้อมูลรายวันไม่ได้")
    if kind=="minute_close" and any(d.second or d.microsecond for d in dates):
        raise DataIssue("mismatch","เวลาที่ต้องการไม่ตรงกับเวลาจบแท่งนาที")
    if dates[1]>cutoff:
        return dict(u,state="waiting",gap="ยังไม่ถึงวันและเวลาของค่าหลังที่ล็อก ณ เวลาตัด",due_at=dates[1].isoformat())
    pair=yield_pair if kind=="daily_yield" else chart_pair
    rows,proof,name,unit,exchange=pair(symbol,w,dates)
    b,c=[r["close"] for r in rows]
    if not all(math.isfinite(v) for v in (b,c)) or (kind!="daily_yield" and b<=0):
        raise DataIssue("mismatch","ค่าเริ่มหรือค่าสุดท้ายใช้คำนวณไม่ได้")
    yld=kind=="daily_yield"
    history=None
    if kind=="daily_close":
        try:history=daily_history(symbol,w,*dates)
        except (DataIssue,OSError,ValueError,KeyError,IndexError,TypeError):history=None
    return dict(u,state="matched",**({"history":history} if history else {}),sources=proof,**proof[0],name=name,unit=unit,exchange=exchange,observed_at=datetime.now(UTC).isoformat(),before=rows[0],after=rows[1],delta=round((c-b)*100 if yld else 100*(c/b-1),4),delta_unit="bp" if yld else "%")
