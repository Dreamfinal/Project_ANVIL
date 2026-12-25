import json,urllib.request,urllib.parse,re,pickle
from collections import Counter,defaultdict
g=lambda p: json.load(urllib.request.urlopen('http://127.0.0.1:8790'+urllib.parse.quote(p,safe='/?=&')))
x=g('/api/flows/เฝ้า 3 เจาะข้อมูล v2/notes'); t=x.get('notes',x)[0]; b=t.get('text') or t.get('body')
print(len(b)); L=b.splitlines(); print(L[0][:60],L[-1][:200]); print(sorted(Counter(m[1] for l in L if (m:=re.match(r'- (\d{4}-\d\d-\d\d \d\d)',l))).items())[-6:],len(L))
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'))
sh=[p for p in P if p['origin'].get('port')=='p_pick_ship']; print('ส่งชุดสุดท้าย',max(p['created_at'] for p in sh))
late=sum(1 for p in sh if str(p['created_at'])>'2026-12-18 05:20'); print('ชุดที่ส่งหลัง Note เต็ม',late,'จาก',len(sh))
# ป้าย 62: กองที่กติกาให้ เทียบกับที่ AI ใส่
sel,B=pickle.load(open('bk2/files3.pkl','rb'))
r=[r for r in sel if r['b']=='62'][5]; print([n for n in r['it']])
