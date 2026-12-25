import json,urllib.request,urllib.parse,statistics as st,sys
from concurrent.futures import ThreadPoolExecutor
G={"ดัชนี":"^GSPC ^IXIC ^DJI ^N225 ^HSI ^STOXX ^FTSE ^GDAXI ^NSEI ^KS11 ^SET.BK","ทอง":"GC=F","น้ำมัน":"CL=F BZ=F","คริปโต":"BTC-USD ETH-USD",
"ใหญ่ระดับโลก":"AAPL MSFT NVDA AMZN GOOGL META TSLA NFLX AVGO ORCL JPM V WMT KO MCD NKE DIS XOM JNJ PG BA COST PFE IBM INTC TSM ASML NVO SHEL TM SONY BABA 005930.KS 0700.HK MC.PA SIE.DE STLA SBUX UBER MU",
"ไทยใหญ่":"PTT.BK AOT.BK CPALL.BK KBANK.BK DELTA.BK ADVANC.BK SCB.BK MINT.BK IVL.BK BDMS.BK TRUE.BK TTB.BK CPN.BK SCC.BK",
"อินเดียใหญ่":"RELIANCE.NS TCS.NS INFY.NS HDFCBANK.NS INDIGO.NS SUNPHARMA.NS ITC.NS SBIN.NS",
"เล็กหรือผันผวน":"POONAWALLA.NS ZYDUSLIFE.NS ADANIGREEN.NS NFL.NS SADHNANIQ.NS BBOX.NS SHAILY.NS INOXINDIA.NS PATANJALI.NS BSE.NS PREMIERENE.NS WAAREEENER.NS CLSK MSTR COIN SNDK BB SMCI PLTR CRCL"}
def get(s):
    try:
        r=urllib.request.Request("https://query1.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(s)+"?range=2y&interval=1d",headers={"User-Agent":"Mozilla/5.0"})
        d=json.load(urllib.request.urlopen(r,timeout=20))["chart"]["result"][0]
        c=[x for x in (d["indicators"].get("adjclose",[{}])[0].get("adjclose") or d["indicators"]["quote"][0]["close"]) if x]
        return s,[(b/a-1)*100 for a,b in zip(c,c[1:]) if a>0]
    except Exception as e: return s,str(e)[:80]
A=[s for v in G.values() for s in v.split()]
with ThreadPoolExecutor(8) as ex: R=dict(ex.map(get,A))
bad={s:r for s,r in R.items() if isinstance(r,str) or len(r)<100};print("failed/short",{s:(r if isinstance(r,str) else len(r)) for s,r in bad.items()})
R={s:r for s,r in R.items() if s not in bad};json.dump(R,open(sys.argv[1]+"/vol.json","w"))
def q(x,p): x=sorted(x);return x[min(len(x)-1,int(len(x)*p))]
TH=(2,3,4,5,6,7,8,10)
print("%-16s n  medσ  days/yr a name moves more than:"%"group",TH)
for g,v in G.items():
    L=[R[s] for s in v.split() if s in R]
    if L: print("%-16s"%g,len(L),round(st.median(st.pstdev(r) for r in L),2),[round(st.mean(sum(abs(x)>t for x in r)/len(r) for r in L)*252,1) for t in TH])
ix=[R[s] for s in G["ดัชนี"].split() if s in R];p=st.mean(sum(abs(x)>2 for x in r)/len(r) for r in ix);print("index >2% rarity per day",round(p*100,2),"%")
for g in("ใหญ่ระดับโลก","ไทยใหญ่","อินเดียใหญ่","เล็กหรือผันผวน","ทอง","น้ำมัน","คริปโต"):
    L=[abs(x) for s in G[g].split() if s in R for x in R[s]]
    if L: print(g,"equal rarity threshold",round(q(L,1-p),1),"| 2.5% of days",round(q(L,.975),1),"| 1%",round(q(L,.99),1))
