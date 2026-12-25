import pickle
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'))
js={}
for p in P:
    if p['origin'].get('port')=='p_pick_ship': js[p['origin'].get('job')]=str(p['created_at'])
print('ชุดจริง (นับตามงาน)',len(js),'หลัง Note เต็ม',sum(v>'2026-12-18 05:20' for v in js.values()))
