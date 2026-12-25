import json,sys,re
from pathlib import Path
stage,folder=sys.argv[1:3];root=Path(folder)
def read(n):return json.loads((root/n).read_text(encoding='utf-8-sig'))
job=read('_form_job.json')
name,=[x for x in job['inputs'] if x.endswith('.json') and not Path(x).name.startswith('_') and not x.endswith('.values.json')]
p=read(name);t=p['evidence_team'];select=job['box_id']=='team_select'
def norm(s):return ' '.join(s.casefold().split())
# Round 4 of the ladder test (owner 20 Nov 2026 "แก้ ก ข ค เลย"): round 3 (Luna) verified 4 lookups of 24 against
# round 2's 12 (Astra). The documents answered; the quotes were not one copied run of text: two passages joined with
# "...", the AI's own quote marks round each, a full stop after a sentence it cut short, a word the PDF broke at the
# line end (ผลตรวจรอบ3.md, ต้นเหตุ ก). Each passage must still be in the document word for word.
MARKS='“”"‘’\'«»'
def flat(s):return norm(s.replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"').replace('￾','-').replace('­','-'))
def split_parts(parts):
 out=[]
 for part in parts:
  for s in re.split(r'\s*(?:…|\.{3,})\s*',part):
   s=s.strip().strip(MARKS).strip().rstrip('.,;:').strip()
   if s:out.append(s)
 return out
def numbers(s):
 """the figures a text states, as written without thousands commas · a year (1900–2099) and a lone digit (ไตรมาส 3 is
 "third quarter" in the document) are no figures here"""
 return {x.replace(',','') for x in re.findall(r'\d+(?:[.,]\d+)*',s) if not re.fullmatch(r'(19|20|25)\d\d|\d',x.replace(',',''))}
# (25xx: a Thai year, พ.ศ. 2564, is a year as 2021 is · Codex letter 58's Thai PBS case, 26 Nov 2026)
def names(s):
 """the names a text states in Latin letters (company, person, product, place), as words starting with a capital"""
 return set(re.findall(r'\b[A-Z][A-Za-z0-9&-]+',s))
def readings(q):
 """the passages the AI took: the quote as written split at an ellipsis, then what is inside its own quote marks.
 Round 5 (owner 20 Nov 2026 "แก้ไขหน่อย"): round 4 read only the marks when there were some, and SpaceX's quote of
 FCC's own “Service” came down to the one word (ผลตรวจรอบ4.md, ต้นเหตุ ง)
 The quote as one passage comes first (Codex letter 58, 26 Nov 2026: Thai PBS wrote a draft law's name "พ.ศ. ...
 วาระแรก", the student copied the run word for word and the split at "..." left "วาระแรก", too short to pass)"""
 inner=re.findall(r'[“"]([^“”"]+)[”"]',q)
 whole=q.strip().strip(MARKS).strip().rstrip('.,;:').strip()
 return ([[whole]] if whole else [])+[split_parts([q])]+([split_parts(inner)] if inner else [])
def texts(t):
 """the document as the check reads it, and with a word a PDF broke at the line end put back (both ways)"""
 t=flat(t);t2=re.sub(r'(\w)- (\w)',r'\1-\2',t);return [t,t2,re.sub(r'(\w)-(\w)',r'\1\2',t2)]
def gap_of(ps,ts):
 if not ps or len(ps)>4:return 'ยกได้ 1–4 ท่อน'
 for s in ps:
  if len(s)<12:return f'ท่อน "{s}" สั้นเกินไป (ต้องยาว 12 ตัวอักษรขึ้นไป)'
  if not any(flat(s) in t for t in ts):return f'ท่อน "{s[:160]}" ไม่มีในเอกสารแบบตรงตัว'
 return ''
def matched(q,ts):
 """(the passages found word for word, '') with the first reading that has them all; else ([], what is not there)"""
 first=''
 for ps in readings(q):
  why=gap_of(ps,ts)
  if not why:return ps,''
  first=first or why
 return [],first
# a date as the document gives it (round 5, owner 20 Nov 2026: "ถ้ามันมีแค่นั้นก็ควรปล่อยผ่านได้นะ … นักเขียนอาจเอาไปเขียน
# แล้วบอกว่า ตัวต้นทางไม่ได้ระบุวันที่"): NOAA's report says only "July 2022", so 2022-07 is its date, never a guessed day
# a month is 01–12 and a day 01–31 (closing round 7: "2025-13" passed as a month)
M=r'(0[1-9]|1[0-2])'
DATES={'day':r'\d{4}-'+M+r'-(0[1-9]|[12]\d|3[01])','month':r'\d{4}-'+M,'year':r'\d{4}'}
def precision(d):return next((k for k,r in DATES.items() if re.fullmatch(r,d)),None)
# Closing round 7 (owner 20 Nov 2026 "เริ่มปิดรอบ 7", with Codex): a year-only date passed when it was the cut-off's own
# year, and the date was a copyright line or the end of a fiscal year, not the day the document came out (OPEC
# "© 2025 JSC NC «KazMunayGas»" with a cut-off in May 2025 · eggs "For The Fiscal Year Ended June 1, 2024" · ผลตรวจรอบ7.md).
# Such a document, and one with no date at all, is a lead: the ladder may follow it, it is never evidence.
NOT_PUBLISHED=re.compile(r'©|\(c\)\s*\d{4}|copyright|all rights reserved|fiscal\s+(year|quarter|period)|(year|quarter|period|months|weeks)\s+ended|ปีงบ|ลิขสิทธิ์|สิ้นสุดวันที่',re.I)
def undated(date,dp,anchor,cut):
 """why the date does not show the document came out before the cut-off ('' when it does or is after it)"""
 if not date:return 'ต้นทางไม่บอกวันเผยแพร่'
 if dp and NOT_PUBLISHED.search(anchor):return 'วันที่ในเอกสารเป็นปีลิขสิทธิ์หรือรอบบัญชี ไม่ใช่วันเผยแพร่'
 if dp in ('month','year') and date==cut[:len(date)]:return 'ต้นทางระบุแค่ช่วงเดียวกับวันตัดข้อมูล ไม่รู้ว่าออกก่อนหรือหลังวันตัด'
 return ''
# 📝 เว็บที่โปรแกรมเปิดไม่ได้ (round 5, owner 20 Nov 2026 "บันทึกเป็นแบล๊กลิสไว้ ai จะได้ไม่เข้าเว็บที่เข้าไม่ได้ซ้ำๆ"):
# 11.10 writes a line each time a site turns its program away; one line stops a site, a government site needs two pages
NOTE='เว็บที่โปรแกรมเปิดไม่ได้'
GOV=re.compile(r'(^|\.)(gov|mil|int)(\.[a-z]{2})?$|(^|\.)go\.th$|(^|\.)europa\.eu$')
# the box has the note as "code" (phase 7 item 186): the AI never reads it, this file leaves the hits out · a line older
# than KEEP_DAYS no longer counts (the site is tried again)
KEEP_DAYS=90
def blocked_sites():
 from datetime import date,timedelta
 try:note=(read('ports.json').get('notes') or {}).get(NOTE)
 except (OSError,ValueError):note=None
 if not note:return []
 seen={};old=(date.today()-timedelta(days=KEEP_DAYS)).isoformat()
 for l in (root/note['file']).read_text(encoding='utf-8-sig').splitlines():
  if not l.strip() or l.lstrip().startswith('#'):continue
  parts=[x.strip() for x in l.split('·')]
  d=parts[0].lower().removeprefix('www.')
  if len(parts)>2 and re.fullmatch(r'\d{4}-\d{2}-\d{2}',parts[2]) and parts[2]<old:continue
  if d:seen.setdefault(d,set()).add(parts[3] if len(parts)>3 else l)
 return sorted(d for d,u in seen.items() if len(u)>=(2 if GOV.search(d) else 1))
def site_of(url):
 from urllib.parse import urlsplit
 return (urlsplit(url).hostname or '').lower().removeprefix('www.')
def is_blocked(url,bl):
 h=site_of(url);return any(h==d or h.endswith('.'+d) for d in bl)
if select:
 # a site on the note is not offered (the same list in both stages of the job: the index the AI answers counts in it)
 bl=blocked_sites();hits=[h for h in t.get('hits',[]) if not is_blocked(h.get('url',''),bl)]
 if len(hits)<len(t.get('hits',[])):t['hits_blocked']=[h['url'] for h in t.get('hits',[]) if is_blocked(h.get('url',''),bl)]
if stage=='before':
 # 🪜 บันไดคิด (phase 7 item 174): its lookups may use a trustworthy report as a lead when no original answers
 reports=t['request'].get('desk')=='follow_lead'
 visible={'request':t['request'],'cutoff':t.get('cutoff') or p['run']['as_of'][:10],'reports_ok':reports}
 if select:visible.update(hits=hits,already=[s.get('url') for s in p['sources'].values()])
 else:visible.update(document=t.get('document',{}),title=t.get('chosen',{}).get('title'),url=t.get('chosen',{}).get('url'))
 result={'attach':[],'prompt':json.dumps(visible,ensure_ascii=False)}
else:
 a=read('_form_answer.json')['record']
 if select:
  # round 2 of the ladder test (20 Nov 2026): up to 2 more picks, opened by 11.10 when the first does not open
  i=a['index'];more=[j for j in dict.fromkeys(a.get('more') or []) if 1<=j<=len(hits) and j!=i]
  t['chosen']=hits[i-1] if 1<=i<=len(hits) else {}
  t['alternates']=[hits[j-1] for j in more[:2]] if t['chosen'] else []
  t['selection_reason']=a['reason']
 else:
  doc=t.get('document',{});ts=texts(doc.get('text',''));date=a['published_date'].strip();cut=t.get('cutoff') or p['run']['as_of'][:10]
  anchor=a['date_quote'].strip().strip(MARKS).strip()
  ps,gap=matched(a['quote'],ts)
  # a branch ticket (5.3) asks finding and limitation to start each answer with its question's code ("Q1: …") so that
  # 5.5 can file it question by question: the code is no name and no figure (Codex letter 58, 26 Nov 2026: WWDC's
  # "Q1, Q2" came back as names not in the quote, and the answer without them gave 5.5 nothing to file)
  said=re.sub(r'\bQ\d+\s*[:：]',' ',a['finding'])
  # a number the finding states is in the words quoted for it (owner 25 Nov 2026 "แก้มาเลย": Best Buy's finding said
  # 6.1% from the company's release, the quote had no 6.1%, and Part 2's card check held the story three times) ·
  # asked once, like a quote not word for word; years aside; the second answer stands as it is
  if not gap and a['supports'] and job.get('attempt')==1:
   # the date_quote is the document's own words as well (checked word for word below): its day is in the document
   miss=sorted(numbers(said)-numbers(' '.join([*ps,anchor])))
   if miss:gap='finding มีตัวเลข '+', '.join(miss)+' ที่ไม่มีใน quote · ยกท่อนของเอกสารที่มีตัวเลขนั้นมาใน quote ด้วย (คั่นด้วย …) หรือเอาตัวเลขที่ท่อนที่ยกมาไม่ได้บอกออกจาก finding'
  # the same for a name (round 17, owner 25 Nov 2026 evening: Huawei's finding named T-Mobile, Cisco and Fujitsu as
  # victims, the quote only T-Mobile's Tappy; the editor built the angle on the list and Part 2's card check sent the
  # story back twice) · the issuer and the document's own title are no new names
  if not gap and a['supports'] and job.get('attempt')==1:
   known=' '.join([*ps,a.get('issuer') or '',t.get('chosen',{}).get('title') or '']).casefold()
   miss=sorted(n for n in names(said) if n.casefold() not in known)
   if miss:gap='finding มีชื่อ '+', '.join(miss)+' ที่ไม่มีใน quote · ยกท่อนของเอกสารที่มีชื่อนั้นมาใน quote ด้วย (คั่นด้วย …) หรือเอาชื่อที่ท่อนที่ยกมาไม่ได้บอกออกจาก finding'
  # an empty published_date: the document does not say when it came out (closing round 7, below), nothing to check
  if date:
   gap=gap or ('' if anchor and any(flat(anchor) in x for x in ts) else 'date_quote ไม่มีในเอกสารแบบตรงตัว')
   gap=gap or ('' if precision(date) else f'published_date "{date}" ต้องเป็น YYYY-MM-DD หรือ YYYY-MM หรือ YYYY ตามที่เอกสารระบุ หรือค่าว่างถ้าเอกสารไม่บอกวันเผยแพร่')
  # a document that does not answer has no quote to check: no gap is kept for it (round 4 wrote "ยกได้ 1–4 ท่อน")
  gap=gap if a['supports'] else ''
  if a['supports'] and doc.get('sha256') and gap and job.get('attempt')==1:
   # once: the AI is told what did not match and answers again (the worker's retry); the second answer stands as it is
   (root/'_form_result.json').write_text(json.dumps({'retry':True,'error':'คำตอบไม่ผ่านการตรวจ: '+gap+' · quote ต้องคัดจากเนื้อเอกสารตรงตัวทุกตัวอักษร ไม่ใส่เครื่องหมายคำพูดครอบ ไม่เติมจุดท้าย ถ้าต้องใช้หลายท่อนให้คั่นด้วย … (ไม่เกิน 4 ท่อน แต่ละท่อนตรงตัว) · date_quote คัดตรงตัวเช่นกัน · published_date คือวันที่เอกสารนี้เผยแพร่ เป็น YYYY-MM-DD ถ้าเอกสารระบุแค่เดือนกับปีใช้ YYYY-MM แค่ปีใช้ YYYY ห้ามเดาวัน · ถ้าเอกสารไม่บอกวันเผยแพร่ ให้ published_date และ date_quote เป็นค่าว่าง'},ensure_ascii=False),encoding='utf8')
   sys.exit(0)
  t.pop('document',None);quote=' … '.join(ps)
  dp=precision(date) if date else None
  why_unsure=undated(date,dp,anchor,cut)
  # a day on or before the cut-off · a month or a year only when the whole of it was over before the cut-off
  before=bool(dp) and not why_unsure and (date<=cut[:10] if dp=='day' else date<cut[:len(date)])
  checks=bool(a['supports'] and not gap and a['finding'].strip() and doc.get('sha256'))
  ok=checks and a['primary'] and before
  # a report, or a document that may have come out after the cut-off: a lead for the ladder, never evidence
  lead=checks and not ok and (before or bool(why_unsure)) and t['request'].get('desk')=='follow_lead'
  t['review']={**a,'verified':ok,'lead':lead,**({'quote_gap':gap} if gap else {}),'fetch_error':doc.get('error'),'sha256':doc.get('sha256'),'url':doc.get('url'),'cutoff':cut,**({'date_precision':dp} if dp and dp!='day' else {}),**({'date_note':why_unsure} if why_unsure else {})}
  if ok or lead:
   k='D'+str(max([int(k[1:]) for k in p['sources'] if re.fullmatch(r'D\d+',k)]+[0])+1)
   p['sources'][k]={'title':t['chosen']['title'],'url':doc['url'],'issuer':a['issuer'],'excerpt':quote,'location':a['locator'],'sha256':doc['sha256'],'role':'supporting' if ok else 'lead','published_at':date,**({'date_precision':dp} if dp and dp!='day' else {}),**({'date_note':why_unsure} if why_unsure else {}),'captured_at':doc['captured_at']}
   t['review']['source_id']=k
  t.pop('hits',None)
 result={'port':'ออก','files':[{'name':'packet.json','json':p}]}
(root/('_form_before.json' if stage=='before' else '_form_result.json')).write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')

