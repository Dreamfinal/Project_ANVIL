import pickle,csv,sys
W=sys.argv[1]; J,P,lab=pickle.load(open('bk2/w3.pkl','rb'))
with open(W+'/งานทั้งหมด.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f); w.writerow(['งาน','กล่อง','ข่าว(trace)','สถานะ','ครั้งที่','token','วินาที','token ที่เสีย','เริ่ม'])
    for j in J: m=j.get('metrics')or{}; w.writerow([j['_id'],lab.get(j['box'],j['box']),j['trace'],j['status'],j['attempt'],m.get('tokens',0),m.get('seconds',0),(j.get('wasted')or{}).get('tokens',0),j['created_at']])
with open(W+'/ชนเพดาน10รอบ.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f); w.writerow(['trace','ข่าว','เมื่อ','เหตุ'])
    for p in P:
        d=p.get('data')or{}
        if str(p['origin'].get('port')).endswith('_park') and 'วนครบ' in str(d.get('failed')): w.writerow([p['trace'],d.get('folder'),p['created_at'],d['failed']['error']])
