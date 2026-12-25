import json
from pathlib import Path
from angle_common import take,send
wrapper,_=take();p=json.loads(wrapper['original_packet']);t=p['evidence_team']
picks=[c for c in [t.get('chosen') or {}]+list(t.pop('alternates',None) or []) if c.get('url')]
folders=[Path(f) for f in json.loads(Path('ports.json').read_text(encoding='utf8'))['inputs'].values()]
tried=[]
# round 2 of the ladder test (20 Nov 2026): the first of TE1, TE2, TE3 (11.9's picks in order) that has text
for i,c in enumerate(picks[:3]):
 rid=f'TE{i+1}';r=next((x for x in wrapper.get('document_results',[]) if x.get('request_id')==rid),{})
 paths=[q for f in folders for q in f.rglob(rid+'.txt')]
 text=' '.join(paths[0].read_text(encoding='utf-8-sig',errors='replace').split()) if r.get('status')=='ok' and len(paths)==1 and r.get('sha256') else ''
 if text:
  t['chosen']=c
  t['document']={'url':r.get('final_url') or r['url'],'text':text[:88000],'truncated':len(text)>88000,'sha256':r['sha256'],'captured_at':r.get('captured_at'),'from_store':bool(r.get('from_store'))}
  break
 tried.append({'url':c['url'],'error':r.get('note') or ('ฉบับในคลังไม่มีข้อความที่อ่านได้' if r.get('status')=='ok' else 'คลังไม่มีข้อความที่อ่านได้')})
else:
 t['document']={'url':(picks[0]['url'] if picks else None),'error':tried[-1]['error'] if tried else 'คลังไม่มีข้อความที่อ่านได้'}
if tried:t['document']['tried']=tried
send('ออก',p)
