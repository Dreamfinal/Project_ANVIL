import socket,ipaddress,json
from urllib.parse import urlsplit
from angle_common import take,send
def permitted(url):
 a=urlsplit(url)
 try:return a.scheme=='https' and not a.username and not a.password and a.port in (None,443) and a.hostname and all(ipaddress.ip_address(i[4][0]).is_global for i in socket.getaddrinfo(a.hostname,443,type=socket.SOCK_STREAM))
 except (OSError,ValueError):return False
p,_=take();t=p['evidence_team']
# round 2 of the ladder test (20 Nov 2026): 11.9's first pick and its alternates go to the library together (TE1, TE2, TE3);
# 11.9.3 takes the first that has text, as 11.10 does on a test run
picks=[c for c in [t.get('chosen') or {}]+list(t.get('alternates') or []) if c.get('url') and permitted(c['url'])]
if p.get('run_kind')!='live' or not picks:
 if p.get('run_kind')=='live':t['chosen']={};t.pop('alternates',None)
 send('อ่านรอบทดสอบหรือผลว่าง',p)
else:
 send('ใช้คลังเอกสาร',{'original_packet':json.dumps(p,ensure_ascii=False),
                     'document_requests':[{'request_id':f'TE{i+1}','url':c['url']} for i,c in enumerate(picks[:3])]})
