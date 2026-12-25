# 11.10 เปิดต้นฉบับและจดรหัส (no AI): opens the document 11.9 picked and gives 11.11 its text.
# Round 2 of the ladder test (owner 20 Nov 2026 "เริ่มตามแผน"): in round 1 it read 3 of 27 documents.
# - PDF with pypdf, the reader ANVIL's own 📄 คลังเอกสาร uses (server/anvil/docstore.py); the old script asked for
#   PyMuPDF (fitz), which no machine had, and its import sat inside the try, so the machine check never knew
# - up to 40 MB like the library (FETCH_MAX); a long text keeps its first part and the parts that hold the words and
#   numbers of the question, not just the first 80 pages
# - a rule in the Federal Register is read from federalregister.gov's own text instead of the large PDF
# - certificates: Windows' list and certifi's when it is there; the check always stays on (what is read is cited)
# - a document that does not open: the next one 11.9 picked is tried (chosen, then alternates)
# - a site that turns programs away is told so and left; nothing pretends to be a browser
# Round 3 (owner 20 Nov 2026 "ทำมา … และที่นายเสนอ"): round 2 took up to 447 seconds, nearly all of it pypdf taking
# the text out of large PDFs (FCC 26-55, 178 pages: 26.5 s alone, 124 s with 5 others at once; ลองเวลาอ่าน.py)
# - the text comes from pypdfium2 (the PDF reader of Chrome: the same text in 1 s) when the machine has it, else pypdf
#   as before; its import is inside the try on purpose, so a machine without it still takes these jobs
# - a PDF stops at PDF_SECONDS with the pages read so far (said in the text and in pages_read / pages)
# - no next pick is tried once the job is past JOB_SECONDS
# Round 4 (owner 20 Nov 2026 "แก้ ก ข ค เลย"): pdfium gives a hyphen at a line end as U+FFFE (USDA's "year-over￾year"), so
#   a quote copied as "year-over-year" was not found; it is a hyphen again
# Round 5 (owner 20 Nov 2026 "บันทึกเป็นแบล๊กลิสไว้ ai จะได้ไม่เข้าเว็บที่เข้าไม่ได้ซ้ำๆ"): round 4 lost 3 lookups of 28 to
#   sites that answer 403 (investing.com twice, tipranks). A site that answers 401 / 403 / 451 is written on the 📝 note
#   เว็บที่โปรแกรมเปิดไม่ได้ (this box may change it); 11.8 and 11.9 read it and this box tries no page of a site on it.
#   One line stops a site, a government site needs two pages (one refused page of sec.gov must not close the SEC)
import hashlib,io,ipaddress,json,re,socket,ssl,time
from datetime import datetime,timedelta,timezone
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urlsplit,urldefrag
from urllib.request import Request,HTTPRedirectHandler,HTTPSHandler,ProxyHandler,build_opener
from pypdf import PdfReader
from angle_common import take,send
MAX=40*1024*1024;KEEP=88000;HEAD=6000;PART=2500;PDF_SECONDS=90;JOB_SECONDS=300
AGENT='ANVIL-documents/1.0 (news research; one request per document)'
class Content(HTMLParser):
 def __init__(self):
  super().__init__();self.parts=[];self.drop=0
 def handle_starttag(self,t,a):
  if t in ('script','style','noscript','svg'):self.drop+=1
  if t=='meta':
   a=dict(a)
   if (a.get('property') or a.get('name')) in ('article:published_time','date','DC.date','DCTERMS.issued'):self.parts.append('published '+a.get('content',''))
  if t in ('p','div','br','tr','li','h1','h2','h3','h4','section','article'):self.parts.append('\n')
 def handle_endtag(self,t):
  if t in ('script','style','noscript','svg') and self.drop:self.drop-=1
 def handle_data(self,s):
  if not self.drop:self.parts.append(s)
def check(url):
 a=urlsplit(url)
 if a.scheme!='https' or not a.hostname or a.username or a.password or a.port not in (443,None):raise ValueError('ต้องเป็น URL ต้นทางสาธารณะ HTTPS')
 if any(not ipaddress.ip_address(i[4][0]).is_global for i in socket.getaddrinfo(a.hostname,443,type=socket.SOCK_STREAM)):raise ValueError('ปลายทางไม่เป็นสาธารณะ')
class Redirect(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  check(newurl);return super().redirect_request(req,fp,code,msg,headers,newurl)
def context():
 c=ssl.create_default_context()  # Windows' own list of trusted certificates
 try:
  import certifi;c.load_verify_locations(certifi.where())
 except (ImportError,OSError):pass
 return c
OPEN=build_opener(ProxyHandler({}),Redirect(),HTTPSHandler(context=context()))
class Refused(ValueError):
 """the site turns programs away (401 / 403 / 451): it goes on the note"""
 def __init__(self,code):super().__init__(f'เว็บไม่ให้โปรแกรมโหลด (ตอบ {code})');self.code=code
def get(url,accept='application/pdf,text/html;q=0.9,*/*;q=0.5'):
 check(url)
 try:r=OPEN.open(Request(url,headers={'User-Agent':AGENT,'Accept':accept,'Accept-Encoding':'identity'}),timeout=30)
 except HTTPError as e:
  if e.code in (401,403,451):raise Refused(e.code) from None
  if e.code in (407,429):raise ValueError(f'เว็บไม่ให้โปรแกรมโหลด (ตอบ {e.code})') from None
  raise ValueError(f'เปิดไม่ได้ (ตอบ {e.code})') from None
 except ssl.SSLError as e:raise ValueError('ตรวจใบรับรองของเว็บไม่ผ่าน: '+str(e)[:120]) from None
 with r:
  final=r.geturl();check(final);b=r.read(MAX+1)
  if len(b)>MAX:raise ValueError('เอกสารเกิน 40 MB')
  return final,b,r.headers.get_content_type(),r.headers.get_content_charset() or 'utf-8'
def pdf_pages(b):
 """(page count, page i's text): pypdfium2 when the machine has it, else pypdf"""
 try:
  import pypdfium2 as pdfium
 except ImportError:pdfium=None
 if pdfium:
  doc=pdfium.PdfDocument(b)
  def one(i):
   pg=doc[i];tp=pg.get_textpage()
   try:return tp.get_text_range().replace('￾','-')  # pdfium marks a word broken at the line end with U+FFFE
   finally:tp.close();pg.close()
  return len(doc),one
 pages=PdfReader(io.BytesIO(b)).pages
 return len(pages),lambda i:pages[i].extract_text() or ''
def pdf_text(b):
 t0=time.monotonic();n,one=pdf_pages(b);out=[]
 for i in range(n):
  if time.monotonic()-t0>PDF_SECONDS:break
  out.append(f'[หน้า {i+1}] '+one(i))
 read=len(out)
 if read<n:out.append(f'[อ่านถึงหน้า {read} จาก {n} หน้า เพราะเกิน {PDF_SECONDS} วินาที]')
 return '\n'.join(out),{'pages_read':read,'pages':n}
def to_text(b,typ,charset):
 """(the text, a PDF's pages read / pages or None)"""
 if b.startswith(b'%PDF'):return pdf_text(b)
 if typ in ('text/html','application/xhtml+xml') or b'<html' in b[:2000].lower():
  h=Content();h.feed(b.decode(charset,'replace'));return ''.join(h.parts),None
 if typ.startswith('text/') or 'json' in typ:return b.decode(charset,'replace'),None
 raise ValueError('อ่านเนื้อหาเอกสารชนิดนี้ไม่ได้')
FR=[re.compile(r'govinfo\.gov/content/pkg/FR-\d{4}-\d{2}-\d{2}/(?:pdf|html)/(\d{4}-\d{4,6})\.'),
    re.compile(r'federalregister\.gov/(?:d|documents/\d{4}/\d{2}/\d{2})/(\d{4}-\d{4,6})'),
    re.compile(r'public-inspection\.federalregister\.gov/(\d{4}-\d{4,6})\.pdf')]
def federal_register(url):
 """a document of the Federal Register: its text from federalregister.gov (same document, far smaller than the PDF)"""
 num=next((m.group(1) for r in FR for m in [r.search(url)] if m),None)
 if not num:return None
 _,b,_,_=get(f'https://www.federalregister.gov/api/v1/documents/{num}.json?fields[]=raw_text_url&fields[]=body_html_url&fields[]=publication_date&fields[]=title',accept='application/json')
 meta=json.loads(b)
 src=meta.get('raw_text_url') or meta.get('body_html_url')
 if not src:return None
 final,b,typ,cs=get(src,accept='text/plain,text/html;q=0.9')
 return final,b,f"{meta.get('title','')} · Federal Register · published {meta.get('publication_date','')}\n"+to_text(b,typ,cs)[0]
def words(t):
 req=t.get('request',{})
 raw=' '.join([req.get('query',''),req.get('question','')])
 return {w.casefold() for w in re.findall(r'[A-Za-z][A-Za-z\-]{3,}|\d[\d,.]*\d|\d',raw) if w.casefold() not in {'with','from','that','this','what','when','which','2024','2025','2026'}}
def keep(txt,t):
 """the text as 11.11 gets it: all of it when it fits; else its head and the parts with the question's words"""
 if len(txt)<=KEEP:return txt,False
 ws=words(t);parts=[txt[i:i+PART] for i in range(HEAD,len(txt),PART)]
 score=[sum(p.casefold().count(w) for w in ws) for p in parts]
 room=(KEEP-HEAD)//(PART+40);best=sorted(range(len(parts)),key=lambda i:-score[i])[:room]
 picked=[f'[ตอนที่ {i+1}/{len(parts)}] '+parts[i] for i in sorted(best) if score[i]>0]
 return txt[:HEAD]+'\n…\n'+'\n…\n'.join(picked),True
def opened(url,t):
 fr=None;pages=None
 try:fr=federal_register(url)
 except ValueError:fr=None
 if fr:final,b,txt=fr;via='federalregister.gov'
 else:
  final,b,typ,cs=get(url);txt,pages=to_text(b,typ,cs);via=None
 txt=re.sub(r'[ \t\r\f\v]+',' ',txt);txt=re.sub(r'\n\s*\n+','\n',txt).strip()
 if len(txt)<200:raise ValueError('ไม่มีข้อความที่อ่านได้ (อาจเป็นภาพสแกนหรือหน้ากันโปรแกรม)')
 text,cut=keep(txt,t)
 return {'url':final,'sha256':hashlib.sha256(b).hexdigest(),'captured_at':datetime.now(timezone.utc).isoformat(),'text':text,
         'truncated':cut or bool(pages and pages['pages_read']<pages['pages']),'length':len(txt),
         **({'read_from':via} if via else {}),**(pages or {})}
NOTE='เว็บที่โปรแกรมเปิดไม่ได้'
GOV=re.compile(r'(^|\.)(gov|mil|int)(\.[a-z]{2})?$|(^|\.)go\.th$|(^|\.)europa\.eu$')
def note_file():
 """(the note's file, whether this job may change it) or (None, False)"""
 try:n=(json.load(open('ports.json',encoding='utf-8-sig')).get('notes') or {}).get(NOTE)
 except (OSError,ValueError):n=None
 return (n['file'],bool(n.get('editable'))) if n else (None,False)
def site_of(url):return (urlsplit(url).hostname or '').lower().removeprefix('www.')
# the box has the note as "code_rw" (phase 7 item 186): the AI never reads it, this file does and writes it · a line
# older than KEEP_DAYS no longer counts (the site is tried again) and goes when this file next writes the note
KEEP_DAYS=90
def stale(l):
 parts=[x.strip() for x in l.split('·')]
 old=(datetime.now(timezone.utc).date()-timedelta(days=KEEP_DAYS)).isoformat()
 return not l.lstrip().startswith('#') and len(parts)>2 and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}',parts[2])) and parts[2]<old
def blocked_sites(text):
 seen={}
 for l in text.splitlines():
  if not l.strip() or l.lstrip().startswith('#') or stale(l):continue
  parts=[x.strip() for x in l.split('·')]
  d=parts[0].lower().removeprefix('www.')
  if d:seen.setdefault(d,set()).add(parts[3] if len(parts)>3 else l)
 return sorted(d for d,u in seen.items() if len(u)>=(2 if GOV.search(d) else 1))
def is_blocked(url,bl):
 h=site_of(url);return any(h==d or h.endswith('.'+d) for d in bl)
if __name__=='__main__':
 p,_=take();t=p['evidence_team']
 nf,may=note_file()
 try:ntext=open(nf,encoding='utf-8-sig').read() if nf else ''
 except OSError:ntext=''
 bl=blocked_sites(ntext);refused=[]
 have={urldefrag(s.get('url') or '')[0].rstrip('/') for s in p['sources'].values()}
 tries=[];start=time.monotonic()
 for c in [t.get('chosen') or {}]+list(t.get('alternates') or []):
  url=c.get('url')
  if not url:continue
  if urldefrag(url)[0].rstrip('/') in have:tries.append({'url':url,'error':'ต้นฉบับนี้มีในแฟ้มแล้ว'});continue
  if is_blocked(url,bl):tries.append({'url':url,'error':'ไม่ได้ลอง: เว็บนี้อยู่ใน Note เว็บที่โปรแกรมเปิดไม่ได้'});continue
  if tries and time.monotonic()-start>JOB_SECONDS:tries.append({'url':url,'error':f'ไม่ได้ลอง: งานนี้ใช้เวลาเกิน {JOB_SECONDS} วินาทีแล้ว'});continue
  try:
   t['document']=opened(url,t);t['chosen']=c;break
  except Refused as exc:
   tries.append({'url':url,'error':str(exc)[:240]});refused.append((url,exc.code))
  except Exception as exc:tries.append({'url':url,'error':str(exc)[:240]})
 else:
  t['document']={'url':(t.get('chosen') or {}).get('url'),'error':tries[-1]['error'] if tries else 'ไม่มีผลค้นที่เหมาะกับคำถาม'}
 if tries:t['document']['tried']=tries
 t.pop('alternates',None)
 if refused and nf and may:
  day=datetime.now(timezone.utc).date().isoformat()
  have={l.strip() for l in ntext.splitlines()}
  add=[l for l in (f'{site_of(u)} · ตอบ {code} · {day} · {u}' for u,code in refused) if l not in have]
  if add:
   keep='\n'.join(l for l in ntext.rstrip('\n').split('\n') if not stale(l))
   open(nf,'w',encoding='utf-8').write(keep+('\n' if keep.strip() else '')+'\n'.join(add)+'\n')
 send('ออก',p)
