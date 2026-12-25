"""busy night, played: N fake jobs at once + open pages. No AI, nothing sent out. usage: load.py seconds jobs owner_pages team_pages"""
import sys,threading,time,json,http.client,urllib.parse,random,hashlib,os,collections,datetime as D
from pymongo import MongoClient
SEC,JOBS,OWN,TEAM=map(int,sys.argv[1:5]); PORT=18790; HOLD=float(os.environ.get('HOLD','25'))
c=MongoClient("mongodb://127.0.0.1:27028/?directConnection=true",tz_aware=True); sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
stop=time.time()+SEC; LAT=collections.defaultdict(list); ERR=collections.Counter(); DONE=[0,0]; LK=threading.Lock()
class H:
    def __init__(s,hd): s.hd=hd; s.c=None
    def __call__(s,m,p,body=None,name=None,raw=None):
        t=time.perf_counter(); name=name or p.split('?')[0]
        try:
            if s.c is None: s.c=http.client.HTTPConnection('127.0.0.1',PORT,timeout=60)
            b=raw if raw is not None else json.dumps(body).encode() if body is not None else None
            s.c.request(m,p,b,{**s.hd,**({'Content-Type':'application/json'} if b and raw is None else {})}); r=s.c.getresponse(); d=r.read(); st=r.status
        except Exception as e:
            s.c=None; st=type(e).__name__; d=b''
        with LK: LAT[name].append(time.perf_counter()-t); ERR[(name,st)]+=st!=200
        if st!=200: return None
        if r.getheader('content-encoding')=='gzip': import gzip; d=gzip.decompress(d)
        try: return json.loads(d)
        except ValueError: return d
wid='w_benchworker00000001'; c.anvil.workers.update_one({'_id':wid},{'$set':{'name':'bench','key_hash':sha('benchkey'),'tags':['codex','chat-api','web-pages','disclosure-cache','link-ids','piece-path'],'slots':2,'approved':True,'member':None,'created_at':D.datetime.now(D.timezone.utc)}},upsert=True)
tags=c.anvil.workers.find_one({'_id':wid})['tags']
WH={'Authorization':'Bearer benchkey'}
held={}; 
def outputs(job):
    f=c['anvil_f_'+job['run_id'].split('_')[1]]
    for j in f.jobs.find({'box':job['box']['id'],'status':'DONE'},{'_id':1}).sort('finished_at',-1).limit(8):
        o={}
        for p in f.packets.find({'origin.job':j['_id']},{'items':1,'data':1,'origin':1}).limit(40):
            n=p['origin'].get('n')
            o.setdefault(p['origin'].get('port'),{})[n]={'items':[{k:i[k] for k in('sha256','name','size') if k in i} for i in p.get('items') or []],'data':p.get('data')}
        o={k:[v[n] for n in sorted(v,key=lambda x:(x is None,x))] for k,v in o.items() if k}
        if o: return o
    return {}
OUTC={}
def work(job):
    h=H(WH); jid=job['job_id']
    for ps in job['inputs'].values():
        for p in ps: 
            for i in p['items'][:3]: h('POST','/api/blobs/missing',{'shas':[i['sha256']]},'W blobs/missing')
    time.sleep(HOLD*random.uniform(.5,1.5))
    for _ in range(3):
        b=os.urandom(6000); d=hashlib.sha256(b).hexdigest(); h('POST','/api/blobs/missing',{'shas':[d]},'W blobs/missing'); h('PUT','/api/blobs/'+d,raw=b,name='W put blob'); h('GET','/api/blobs/'+d,name='W get blob')
    k=(job['run_id'].split('_')[1],job['box']['id'])
    if k not in OUTC: OUTC[k]=outputs(job)
    r=h('POST',f'/api/worker/jobs/{jid}/complete',{'token':job['token'],'request_id':os.urandom(8).hex(),'outputs':OUTC[k],'metrics':{'seconds':20,'tokens':20000}},'W complete')
    with LK:
        held.pop(jid,None); DONE[0 if r else 1]+=1
def claimer():
    h=H(WH); back=.2
    while time.time()<stop:
        room=JOBS-len(held)
        if room<=0: time.sleep(.05); continue
        r=h('POST','/api/worker/claim',{'tags':tags,'n':min(room,64)},'W claim') or {}
        js=r.get('jobs') or []
        for j in js:
            with LK: held[j['job_id']]=j
            threading.Thread(target=work,args=(j,),daemon=True).start()
        if js: back=.2
        else: time.sleep(back); back=min(back*2,2)
def beats():
    h=H(WH); n=0
    while time.time()<stop:
        time.sleep(5); n+=1
        with LK: js=list(held.values())
        if js: h('POST','/api/worker/beat',{'jobs':[{'job_id':j['job_id'],'token':j['token'],'progress':{'model':'gpt-6-luna','effort':'high','steps':n,'last':f'step {n}','quiet':1}} for j in js]},'W beat')
def idle_machines():
    h=H(WH)
    while time.time()<stop: h('POST','/api/worker/claim',{'tags':['none'],'n':1},'W claim idle'); time.sleep(2)
FL=['เฝ้า 5 รูป-แปล','เฝ้า 4 เขียน','เฝ้า 1 เฝ้าคู่แข่ง','เฝ้า 3 เจาะข้อมูล','เฝ้า 2 ตั้งประเด็น','โรงงานอัพขึ้นเว็บ WCB']
def loop(f,every):
    time.sleep(random.random()*every)
    while time.time()<stop:
        t=time.time(); f(); time.sleep(max(.0,every-(time.time()-t)))
def spawn(f,every): threading.Thread(target=loop,args=(f,every),daemon=True).start()
def page(i,team):
    fl=FL[i%len(FL)]; q=urllib.parse.quote(fl); mk=lambda: H({'X-Member-Key':f'mk_benchmember{i}','Accept-Encoding':'gzip','Origin':'http://localhost:5174'} if team else {'Accept-Encoding':'gzip'})
    P='/api/team' if team else '/api'; N='T ' if team else 'O '
    st={'runs':[],'v':'','done':{},'last':''}
    g=mk()
    if team:
        hs=[mk() for _ in range(4)]
        def going(): st['runs']=[x['run_id'] for x in (hs[0]('GET',f'{P}/flows/{q}/going',name=N+'going') or {}).get('runs',[])]
        spawn(going,3); spawn(lambda: hs[1]('GET',f'{P}/flows/{q}/valves',name=N+'valves'),5); spawn(lambda: hs[2]('GET',f'{P}/flows/{q}/inbox',name=N+'inbox'),5)
    else:
        def pulse():
            r=g('GET',f'/api/flows/{q}/pulse?parts=workers,valves,going,inbox&v={st["v"]}',name=N+'pulse')
            if r: st['v']=r['v']; 
            if r and r.get('going'): st['runs']=[x['run_id'] for x in r['going']['runs']]
        s=mk(); o=mk(); spawn(pulse,3); spawn(lambda: s('GET',f'/api/projects/{q}/stamp',name=N+'stamp'),3); spawn(lambda: o('GET','/api/projects/overview',name=N+'overview'),6)
        mm,ww=mk(),mk(); spawn(lambda: ww('GET','/api/workers',name=N+'workers'),5)
    hs2={}
    def one(rid):
        r=hs2.setdefault(rid,mk())('GET',f'{P}/runs/{rid}',name=N+'run status')
        if r: st['done'][rid]=r['jobs'].get('DONE',0)
    def runs():
        ts=[threading.Thread(target=one,args=(x,)) for x in st['runs']]; [t.start() for t in ts]; [t.join() for t in ts]
    spawn(runs,1.5 if False else 1.5)
    n=mk(); sk=mk(); fs=mk()
    spawn(lambda: n('GET',f'{P}/flows/{q}/notes',name=N+'notes'),6); spawn(lambda: sk('GET',f'{P}/flows/{q}/stock',name=N+'stock'),5); spawn(lambda: fs('GET',f'{P}/flows/{q}/stats',name=N+'stats'),10)
    lv=mk(); L={'e':None,'r':0}
    def live():
        b={'cid':f'bench{i}{"t" if team else "o"}','epoch':L['e'],'since':L['r'] if L['e'] else None,'ops':[],'selected':[],'want':[]}
        r=lv('POST',(f'/api/team/live/{q}/sync' if team else f'/api/live/{q}/sync'),b,N+'live')
        if r: L['e']=r.get('epoch'); L['r']=r.get('rev',0)
    spawn(live,1.5)
for i in range(TEAM):
    c.anvil.members.update_one({'_id':f'm_bench{i}'},{'$set':{'name':f'bench{i}','key_hash':sha(f'mk_benchmember{i}'),'status':'approved','code':'b','role':'edit','created_at':D.datetime.now(D.timezone.utc)}},upsert=True)
threading.Thread(target=claimer,daemon=True).start(); threading.Thread(target=beats,daemon=True).start()
for _ in range(2): threading.Thread(target=idle_machines,daemon=True).start()
for i in range(OWN): page(i,False)
for i in range(TEAM): page(i,True)
B=H({})
def ping(): B('GET','/api/health',name='health')
spawn(ping,.25)
import socket,subprocess
NEW=collections.Counter(); NLAT=[]
def fresh():
    t=time.perf_counter()
    try:
        c=http.client.HTTPConnection('127.0.0.1',PORT,timeout=15); c.request('GET','/bench/ping'); c.getresponse().read(); c.close(); NEW['ok']+=1
    except Exception as e: NEW[type(e).__name__]+=1
    NLAT.append(time.perf_counter()-t)
for _ in range(4): spawn(fresh,.5)
hogs=[subprocess.Popen([sys.executable,'-c','while True: pass'],creationflags=0x4000 if os.environ.get('LOW') else 0) for _ in range(int(os.environ.get('HOG','0')))]
def cpus():
    o=subprocess.run(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process | ? {$_.Name -match 'mongod|python'} | % { '{0}|{1}|{2}|{3}' -f $_.ProcessId,$_.Name,(($_.KernelModeTime+$_.UserModeTime)/1e7),$_.CommandLine }"],capture_output=True,text=True,errors='replace').stdout
    r={}
    for l in o.splitlines():
        p=l.split('|',3)
        if len(p)==4: r[p[0]]=(p[1],float(p[2]),'bench-db' if '27028' in p[3] else 'real-db' if '27027' in p[3] else 'bench-server' if 'serve.py' in p[3] else 'load' if 'load.py' in p[3] else 'hog' if 'while True' in p[3] else 'real-server' if 'run_api' in p[3] else 'worker' if 'run_worker' in p[3] else 'other')
    return time.time(),r
WARM=20; time.sleep(WARM); H({})('GET','/bench/stats?reset=1')
with LK: LAT.clear(); ERR.clear(); d0=DONE[0]
NEW.clear(); NLAT.clear(); C0=cpus()
HM=[]
while time.time()<stop-2: time.sleep(5); HM.append(len(held))
C1=cpus(); [h.kill() for h in hogs]
s=H({})('GET','/bench/stats'); w=s['wall']
g=collections.Counter()
for p,(n,c1,k) in C1[1].items(): g[k]+=c1-C0[1].get(p,(0,0,0))[1]
print('cores used:',{k:round(v/(C1[0]-C0[0]),2) for k,v in g.most_common() if v>1})
NL=sorted(NLAT); print('NEW CONNECTIONS',dict(NEW),'p50 %.2f p95 %.2f max %.2f'%(NL[len(NL)//2],NL[int(len(NL)*.95)],NL[-1]))
print(f"wall {w:.0f}s  Server CPU {s['cpu']/w:.2f} cores  jobs done {DONE[0]-d0} ({(DONE[0]-d0)/w*60:.0f}/min) failed sends {DONE[1]}  held avg {sum(HM)/len(HM):.0f}")
tot=sum(v[2] for v in s['routes'].values() ); print(f"CPU inside routes+loops {tot/w:.2f} cores")
print(f"{'route':52}{'n/s':>7}{'cpu%':>7}{'cpu ms':>8}{'wall ms':>8}{'max':>7}{'cmds':>6}{'db ms':>7}")
for k,v in sorted(s['routes'].items(),key=lambda x:-x[1][2])[:26]: print(f"{k[:51]:52}{v[0]/w:7.2f}{v[2]/w*100:7.1f}{v[2]/v[0]*1e3:8.1f}{v[1]/v[0]*1e3:8.0f}{v[5]:7.2f}{v[3]/v[0]:6.1f}{v[4]/v[0]*1e3:7.0f}")
print('\nclient side   n   p50  p95  max'); 
for k,v in sorted(LAT.items(),key=lambda x:-sorted(x[1])[int(len(x[1])*.95)]): v=sorted(v); print(f"{k[:40]:42}{len(v):5}{v[len(v)//2]:7.2f}{v[int(len(v)*.95)]:7.2f}{v[-1]:7.2f}")
print('not 200:',{k:v for k,v in ERR.items() if v})
print('\ndatabase: route cmd coll filter n sum max')
for x in s['q'][:22]: print(f"{str(x[0])[:38]:40}{x[1]:14}{str(x[2])[:16]:17}{x[3][:48]:50}{x[4]:6}{x[5]:8.1f}{x[6]:7.2f}")
