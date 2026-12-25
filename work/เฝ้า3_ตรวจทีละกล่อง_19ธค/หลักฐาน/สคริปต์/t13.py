import json
for f in('f3dev.json','f3v2.json'):
    d=json.load(open(f,encoding='utf8')); print('=====',f)
    for x in d['nodes']:
        if x.get('gate'): print(x['id'],x['label'],json.dumps(x['gate'],ensure_ascii=False)[:420], '|', str(x.get('detail'))[:120])
d=json.load(open('f3dev.json',encoding='utf8'))
for x in d['nodes']:
    ex=x.get('executor') or {}
    if ex: print('\n',x['label'],{k:v for k,v in x.items() if k in('concurrency','requires','on_fail','notes','ai_lock','trigger')},{k:(v if len(str(v))<200 else str(v)[:120]) for k,v in ex.items() if k not in('agents_md',)}, '\n  detail:',str(x.get('detail'))[:260])
