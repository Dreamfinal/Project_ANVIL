import hashlib
import json
import re
import unicodedata
from pathlib import Path

def clean(x):
    return ' '.join(unicodedata.normalize('NFKC',str(x)).casefold().split())

def fingerprint(*parts):
    raw=json.dumps(parts,ensure_ascii=False,separators=(',',':'),sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def take():
    ports=read('ports.json')
    folder=Path(next(iter(ports['inputs'].values())))
    docs=[p for p in folder.rglob('*.json') if not p.name.startswith('_') and not p.name.endswith('.values.json')]
    if len(docs)!=1:raise ValueError('ต้องรับแฟ้มมุมข่าวครั้งละหนึ่งชิ้น')
    side=[read(p) for p in folder.rglob('_data*.json')]
    return read(docs[0]),next((d['ถังจำ'] for d in side if 'ถังจำ' in d),{})

def send(port,doc,values=None,name='packet.json'):
    folder=Path(read('ports.json')['outputs'][port])
    (folder/name).write_text(json.dumps(doc,ensure_ascii=False),encoding='utf8')
    if values:
        (folder/(name+'.values.json')).write_text(json.dumps(values,ensure_ascii=False),encoding='utf8')

def identifier(parent,card):
    return fingerprint('question/v1',clean(parent),*[clean(card[k]) for k in ('exposure','mechanism','metric')])

def slot_key(parent,index):
    return fingerprint('slot/v1',clean(parent),index)

def slot_values(d,register):
    slot=slot_key(d['parent'],d['slot'])
    vals={'angle_slot':slot}
    if register:
        raw=json.dumps(d['card'],ensure_ascii=False,separators=(',',':'))
        if len(raw)>1680:raise ValueError('ใบมุมยาวเกินช่องทะเบียน')
        for i in range(4):
            vals['angle_data'+str(i)]=slot+'|'+raw[420*i:420*(i+1)]+'|'
    return vals

def load_card(proof,d):
    fields=proof['ชนกับ']['fields']
    slot=slot_key(d['parent'],d['slot'])
    if fields['value:angle_slot']!=slot:raise ValueError('ทะเบียนมุมชี้คนละเหตุหรือช่อง')
    parts=[fields['value:angle_data'+str(i)] for i in range(4)]
    if not all(s.startswith(slot+'|') for s in parts):raise ValueError('ส่วนของใบมุมไม่ตรงรายการ')
    return json.loads(''.join(s[len(slot)+1:-1] for s in parts))


