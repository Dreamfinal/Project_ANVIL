import json
d=json.load(open('f3dev.json',encoding='utf8'))
N={x['id']:x for x in d['nodes']}
o=json.load(open('f3now/flow.json',encoding='utf8')); o=o.get('flow',o)
print('same as pulled before', json.dumps(o['nodes'],sort_keys=True)==json.dumps(d['nodes'],sort_keys=True), json.dumps(o['edges'],sort_keys=True)==json.dumps(d['edges'],sort_keys=True))
for x in sorted(d['nodes'],key=lambda x:str(x.get('label'))):
    ex=x.get('executor') or {}
    print(x['id'],'|',x.get('kind') or x.get('type'),'|',x.get('label'),'|',ex.get('type'),ex.get('model'),ex.get('effort') or ex.get('reasoning'),'| par',x.get('parent'),'|',[k for k in x if k not in('id','label','kind','type','executor','position','parent','x','y','w','h')])
print()
for e in d['edges']:
    f,t=e['from'],e['to']
    g=lambda p:(N.get(p.get('node') if isinstance(p,dict) else p.split(':')[0],{}).get('label'), p.get('port') if isinstance(p,dict) else p)
    print(g(f),'->',g(t),{k:v for k,v in e.items() if k not in('from','to','id','points')})
