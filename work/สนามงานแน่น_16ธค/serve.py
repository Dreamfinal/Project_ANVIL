"""the real Server code on the bench data, every route timed: calls, wall, CPU of its own thread, database commands"""
import os,sys,pathlib,time,threading,collections
B=pathlib.Path(__file__).parent
os.environ.update(ANVIL_MONGO_URI="mongodb://127.0.0.1:27028/?directConnection=true",ANVIL_DATA_DIR=str(B/'data'),ANVIL_PROJECTS_DIR=str(B/'projects'),
    ANVIL_PORT="18790",ANVIL_BACKUP_HOURS="0",ANVIL_JOIN_TOKEN="bench-join",ANVIL_ADMIN_TOKEN="bench-admin")
sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else r"C:/Users/win11/Desktop/ANVIL/server")
from pymongo import monitoring
T=threading.local(); L=threading.Lock(); ST=collections.defaultdict(lambda:[0,0.0,0.0,0,0.0,0.0]) # n wall cpu cmds dbwall max
QS=collections.defaultdict(lambda:[0,0.0,0.0])
class M(monitoring.CommandListener):
    def started(self,e):
        if e.command_name in('find','aggregate','count','distinct','findAndModify','update','insert','delete'):
            T.q=(getattr(T,'name','-'),e.command_name,str(e.command.get(e.command_name)),",".join(sorted((e.command.get('filter') or e.command.get('query') or {}).keys()))[:70])
        else: T.q=(getattr(T,'name','-'),e.command_name,'','')
    def _end(self,e):
        s=e.duration_micros/1e6; T.c=getattr(T,'c',0)+1; T.d=getattr(T,'d',0.0)+s
        q=getattr(T,'q',None)
        if q:
            with L: x=QS[q]; x[0]+=1; x[1]+=s; x[2]=max(x[2],s)
    succeeded=failed=_end
monitoring.register(M())
import functools
def wrap(name,fn):
    @functools.wraps(fn)
    def go(*a,**k):
        old=getattr(T,'name',None); T.name=name; c0,d0=getattr(T,'c',0),getattr(T,'d',0.0); w,u=time.perf_counter(),time.thread_time()
        try: return fn(*a,**k)
        finally:
            w,u=time.perf_counter()-w,time.thread_time()-u; T.name=old
            with L: s=ST[name]; s[0]+=1; s[1]+=w; s[2]+=u; s[3]+=T.__dict__.get('c',0)-c0; s[4]+=T.__dict__.get('d',0.0)-d0; s[5]=max(s[5],w)
    return go
from anvil import api, queue as q, gates, live, cabinet, factories, store
import inspect
for n in('reap_expired','tick_series','tick_loops','feed_waiting','settle'): setattr(q,n,wrap('LOOP '+n,getattr(q,n)))
gates.tick=wrap('LOOP gates',gates.tick); live.tick=wrap('LOOP live',live.tick); cabinet.tick=wrap('LOOP cabinet',cabinet.tick); factories.autostart=wrap('LOOP autostart',factories.autostart)
q.authenticate=wrap('AUTH worker',q.authenticate)
for r in api.app.routes:
    d=getattr(r,'dependant',None)
    if d is not None and d.call and not inspect.iscoroutinefunction(d.call): d.call=wrap(sorted(r.methods)[0]+' '+r.path,d.call)
from fastapi import Response
import json
T0=[time.time(),time.process_time()]
async def stats(reset:int=0):
    with L:
        o={'wall':time.time()-T0[0],'cpu':time.process_time()-T0[1],'routes':{k:list(v) for k,v in ST.items()},'q':sorted(([*k,*v] for k,v in QS.items()),key=lambda x:-x[5])[:60]}
        if reset: ST.clear(); QS.clear(); T0[:]=[time.time(),time.process_time()]
    return Response(json.dumps(o),media_type='application/json')
api.app.add_api_route('/bench/stats',stats)
async def ping(): return {}
api.app.add_api_route('/bench/ping',ping)
api.main()
