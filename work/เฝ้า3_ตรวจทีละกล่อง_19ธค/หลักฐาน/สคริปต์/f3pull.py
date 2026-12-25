import json,urllib.request,urllib.parse
A='http://127.0.0.1:8790'
def g(p): return json.load(urllib.request.urlopen(A+urllib.parse.quote(p,safe='/?=&')))
for n,f in (('เฝ้า 3 เจาะข้อมูล Dev','f3dev.json'),('เฝ้า 3 เจาะข้อมูล v2','f3v2.json')):
    try:
        d=g('/api/flows/'+n); json.dump(d,open(f,'w',encoding='utf8'),ensure_ascii=False); print(n,list(d)[:20])
        fl=d.get('flow') or d
        print(len(fl['nodes']),len(fl['edges']))
    except Exception as e: print(n,e, getattr(e,'read',lambda:b'')()[:300])
