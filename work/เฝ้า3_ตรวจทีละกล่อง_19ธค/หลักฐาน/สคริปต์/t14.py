import json,difflib,re,hashlib
a=json.load(open('f3dev.json',encoding='utf8'));b=json.load(open('f3v2.json',encoding='utf8'))
A={x['id']:x for x in a['nodes']};B={x['id']:x for x in b['nodes']}
for i,x in A.items():
    y=B.get(i)
    if not y: print('มีใน Dev อย่างเดียว',i,x['label']); continue
    ea,eb=x.get('executor') or {},y.get('executor') or {}
    for k in set(ea)|set(eb):
        if ea.get(k)!=eb.get(k): 
            print(x['label'],'|',k,'ต่าง',len(str(ea.get(k))),len(str(eb.get(k))), '' if k!='agents_md' else [l for l in difflib.unified_diff(eb[k].splitlines(),ea[k].splitlines(),lineterm='',n=0)][2:8], '' if k!='form' else (ea[k],eb[k]) )
    for k in('concurrency','requires','notes','on_fail','ai_lock','gate'):
        if x.get(k)!=y.get(k): print(x['label'],'|',k,str(x.get(k))[:160],'<>',str(y.get(k))[:160])
print('v2 อย่างเดียว',[y['label'] for i,y in B.items() if i not in A])
