"""Render the judge's notes into a report for an existing review run."""

import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re
import sys
import time

from review_tools import (FAIL_REASON, PASS_SCORE, RULES, ReviewError, grade, load_run,
                          rubric_table, validate_files, verdict)


FIELDS = {
    'title', 'date', 'purpose', 'scope', 'gate', 'cap', 'gate_reason', 'checked',
    'strength', 'weakness', 'first_fix', 'more_checks',
}
ROLES = {'article': 'บทความที่ประเมิน', 'brief': 'Brief ส่งต่อ', 'image': 'ภาพส่งต่อ'}


def read_notes(text):
    values, scores, claims = {}, {}, []
    for index, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if '|' in line:
            parts = [part.strip() for part in line.split('|')]
            if len(parts) != 4 or not all(parts):
                raise ReviewError(f'Incomplete entry at line {index}')
            key, *cells = parts
            if key == 'claim':
                claims.append((*cells, index))
            elif key in {f'C{i}' for i in range(1, 11)} and key not in scores:
                if cells[0] not in '0 1 2 3 4 5'.split():
                    raise ReviewError(f'Invalid level at line {index}')
                scores[key] = cells
            else:
                raise ReviewError(f'Unexpected or duplicate entry at line {index}')
        else:
            key, separator, value = line.partition(':')
            if not separator or key not in FIELDS or key in values or not value.strip():
                raise ReviewError(f'Unexpected, empty or duplicate field at line {index}')
            values[key] = value.strip()
    if set(values) != FIELDS or len(scores) != 10 or not claims:
        raise ReviewError('Required fields, ten levels or claim evidence are missing')
    return values, scores, claims


def score_cap(rule_path, selection, recorded_cap):
    """Apply only gates selected by the judge, using the bound rule table."""
    table = re.findall(r'^\|\s*(G[1-7])\s*\|[^|\n]+\|\s*(\d+)\s*\|[ \t]*$',
                       rule_path.read_text(encoding='utf-8-sig'), re.M)
    caps = {key: int(cap) for key, cap in table}
    if len(table) != 7 or len(caps) != 7 or any(not 0 < cap < 100 for cap in caps.values()):
        raise ReviewError('Invalid gatekeeper table in the rule file')
    gates = [] if selection == 'ไม่มี' else [key.strip() for key in selection.split(',')]
    if len(set(gates)) != len(gates) or any(key not in caps for key in gates):
        raise ReviewError('Record each selected gate once, separated by commas, or use ไม่มี')
    cap = min((caps[key] for key in gates), default=100)
    if recorded_cap != str(cap):
        raise ReviewError(f'Recorded cap does not match the selected gates: expected {cap}')
    return Decimal(cap)


def row(*cells):
    return '| ' + ' | '.join(str(cell).replace('|', r'\|') for cell in cells) + ' |'


def source_links(text, line=None):
    """Render `source name URL, source name URL` as Markdown links (nothing may follow a URL)."""
    if text == 'ไม่มี':
        return 'ไม่มีแหล่งที่ยืนยันได้'
    links = []
    remaining = text
    while remaining:
        match = re.match(r'(.+?)\s+(https?://[^\s<>]+?)(?:,\s+|$)', remaining)
        if not match:
            where = f'claim at line {line}: ' if line else ''
            raise ReviewError(f'{where}write each source as "name (date) URL" separated by ", "; '
                              f'nothing may follow a URL. Could not read: {remaining[:80]}')
        label, url = match.groups()
        label = label.replace('[', r'\[').replace(']', r'\]')
        links.append(f'[{label}](<{url}>)')
        remaining = remaining[match.end():]
    return ', '.join(links)


def render(state, values, scores, claims):
    root = Path(state['root'])
    table = rubric_table(root / RULES[0])  # criterion names and weights both come from the manual
    weights = {key: weight for key, (_, weight) in table.items()}
    cap = score_cap(root / 'AGENTS.md', values['gate'], values['cap'])
    score_rows = []
    raw_score = Decimal(0)
    for i in range(1, 11):
        key = f'C{i}'
        label = table[key][0]
        level, evidence, reason = scores[key]
        points = (Decimal(level) / 5 * weights[key]).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        raw_score += points
        score_rows.append(row(key, label, level, f'{points:.2f}/{weights[key]:g}', evidence, reason))

    final_score = min(raw_score, cap)
    decision = verdict(final_score)
    files = state['files']
    article_name = next(item['name'] for item in files if item['role'] == 'article')
    target = state['pass'] if decision == 'ผ่าน' else state['fail']
    destination = Path(target).relative_to(state['root']).as_posix()
    images = sum(item['role'] == 'image' for item in files)
    port = ('พอร์ต ผลงาน/รูป/Brief' if decision == 'ผ่าน'
            else f'พอร์ต ตกQC พร้อม `{FAIL_REASON}`')
    sections = [
        '# ผลตรวจบทความ', '', '## ข้อมูลต้นเรื่อง', '',
        f"- รหัส / ชื่อบทความ / รอบตรวจ: {state['id']} / {state['set']} / r{state['round']:02d}",
        f"- ชื่อบทความ / ไฟล์บทความ: {values['title']} · `{article_name}`",
        f"- วันที่ตรวจ / วันอ้างอิงข้อมูล: {values['date']}",
        f"- หน้าที่บทความ / คำถามหลัก: {values['purpose']}",
        f"- ขอบเขตแหล่งที่ตรวจ / สิ่งที่ยังยืนยันไม่ได้: {values['scope']}",
        '', '## ผลรวม', '', row('รายการ', 'ผล'), row('---', '---'),
        row('คะแนนดิบ', f'{raw_score:.2f}/100'), row('Gatekeeper', values['gate']),
        row('เพดาน', cap), row('คะแนนสุดท้าย', f'{final_score:.2f}/100'),
        row('ระดับ', grade(final_score)),
        row('ผลตัดสิน', f'{decision} (เส้นผ่าน {PASS_SCORE:g} คะแนน)'), '', values['gate_reason'], '',
        '## คะแนนรายข้อ', '',
        row('ID', 'เกณฑ์', 'ระดับ 0–5', 'คะแนนถ่วงน้ำหนัก', 'หลักฐานในบทความ', 'เหตุผลและสิ่งที่ควรแก้'),
        row('---', '---', '---:', '---:', '---', '---'), *score_rows, '',
        '## การตรวจข้ออ้างและแหล่งอ้างอิง', '', values['checked'], '',
        row('ข้ออ้างและตำแหน่งในบทความ', 'ผลตรวจและข้อจำกัด', 'แหล่งต้นทาง / วันที่ข้อมูลหรือวันที่เข้าถึง'),
        row('---', '---', '---'),
        *(row(claim, finding, source_links(sources, line)) for claim, finding, sources, line in claims), '',
        '## คำตัดสิน', '',
        f"- จุดแข็งที่สุด: {values['strength']}",
        f"- จุดอ่อนที่กระทบผู้อ่านมากที่สุด: {values['weakness']}",
        f"- การแก้ไขลำดับแรก: {values['first_fix']}",
        f"- ข้อเท็จจริงหรือแหล่งที่ต้องตรวจเพิ่ม: {values['more_checks']}", '',
        '## ชุดงานที่เก็บและส่งต่อ', '', f'ปลายทาง: `{destination}/` ({port})', '',
        row('ชื่อไฟล์จริง', 'บทบาท'), row('---', '---'),
        *(row(item['name'], ROLES[item['role']]) for item in files), '',
        f'จำนวน: บทความ 1 / Brief 1 / ภาพ {images} / รวม {len(files)} ไฟล์ ไม่รวมรายงาน', '',
    ]
    return '\n'.join(sections)


def decision_of(content):
    for line in content.splitlines():
        if line.startswith('| ผลตัดสิน |'):
            return line.split('|')[2].strip().split(' ')[0]
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', required=True, help='UTF-8 notes file, or - to read stdin')
    parser.add_argument('--token', required=True)
    parser.add_argument('--remove-record', action='store_true',
                        help='delete the notes file after the report is written')
    args = parser.parse_args()
    started = time.perf_counter()
    try:
        state = load_run(args.token)
        validate_files(state)
        report = Path(state['report'])
        notes = (sys.stdin.buffer.read().decode('utf-8-sig') if args.record == '-'
                 else Path(args.record).read_text(encoding='utf-8-sig'))
        content = render(state, *read_notes(notes))
        if '{{' in content or '}}' in content:
            raise ReviewError('Record contains unresolved placeholders')
        report.parent.mkdir(parents=True, exist_ok=True)
        with report.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(content)
    except (OSError, UnicodeError, ReviewError, KeyError) as exc:
        parser.exit(1, f'{exc}\n')
    removed = None
    if args.remove_record and args.record != '-':
        try:
            Path(args.record).unlink()
            removed = True
        except OSError:
            removed = False  # report is written; delete the notes file by hand
    print(json.dumps({'report_path': str(report), 'verdict': decision_of(content),
                      'record_removed': removed,
                      'render_seconds': round(time.perf_counter() - started, 6)}, ensure_ascii=True))


if __name__ == '__main__':
    main()
