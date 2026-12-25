"""Reusable set binding, arithmetic checks and pass/fail routing; JSON state stays on stdout.

This helper never decides scores or evaluates article, brief or image content.
Tokens are local run state, not proof that the reviewer has read any rule document.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import time
import unicodedata
import zlib


class ReviewError(ValueError):
    pass


RULES = ('AGENTS.md',)  # one-file manual: rules, templates, weights and calibration notes
WEIGHT_HEADING = '### เกณฑ์ 10 ข้อและน้ำหนักปัจจุบัน'
HEADINGS = ('ข้อมูลต้นเรื่อง', 'ผลรวม', 'คะแนนรายข้อ',
            'การตรวจข้ออ้างและแหล่งอ้างอิง', 'คำตัดสิน', 'ชุดงานที่เก็บและส่งต่อ')
TIMING_HEADING = '## ผลตรวจระบบและเวลา'
PASS_SCORE = Decimal(70)
INPUT_DIR = 'input'
PASS_DIR = 'output'
FAIL_DIR = 'ตกQC'
REPORT_DIR = 'รายงาน'
FAIL_REASON = 'เหตุผลที่ตก.md'
ARTICLE_RE = re.compile(r'WCB_article_([A-Z][A-Z0-9-]*)\.md')
IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.bmp', '.avif',
             '.tif', '.tiff', '.heic', '.heif', '.ico'}
STATE_VERSION = 2


def utcnow():
    return datetime.now(timezone.utc)


def encode(data):
    raw = json.dumps(data, ensure_ascii=True, separators=(',', ':')).encode('ascii')
    return base64.urlsafe_b64encode(zlib.compress(raw)).decode('ascii')


def decode(token):
    try:
        data = json.loads(zlib.decompress(base64.urlsafe_b64decode(token)))
    except Exception as exc:
        raise ReviewError('Invalid state token') from exc
    if not isinstance(data, dict):
        raise ReviewError('Invalid state token')
    return data


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def no_links(path):
    """Reject symlinks and Windows junction/reparse components before resolving."""
    path = Path(os.path.abspath(path))
    for part in (path, *path.parents):
        try:
            attrs = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(attrs.st_mode) or getattr(attrs, 'st_file_attributes', 0) & 0x400:
            raise ReviewError(f'Symlink/reparse path is not allowed: {part}')
    return path


def root_path(path):
    root = no_links(Path(path)).resolve(strict=True)
    if not root.is_dir():
        raise ReviewError('Root must be an existing directory')
    return root


def inside(root, path, parent=None):
    path = no_links(path).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise ReviewError(f'Path escapes root: {path}') from exc
    if parent is not None and path.parent != parent:
        raise ReviewError(f'Unexpected target parent: {path}')
    return path


def rules_snapshot(root):
    result = {}
    for rel in RULES:
        path = inside(root, root / rel)
        if not path.is_file():
            raise ReviewError(f'Missing required rule: {rel}')
        result[rel] = sha(path)
    return result


def rules(root, known=None):
    root = root_path(root)
    current = rules_snapshot(root)
    previous = decode(known).get('rules') if known else None
    changed = [p for p, value in current.items() if previous is None or previous.get(p) != value]
    return {'rules_token': encode({'root': str(root), 'rules': current}),
            'changed': changed, 'unchanged': previous is not None and not changed,
            'reading_verified': False}


def component(value):
    """Letters (any script, including combining marks such as Thai vowels/tones), digits, - and _."""
    if (not value or value in ('.', '..') or
            not all(unicodedata.category(c)[0] in 'LMN' or c in '-_' for c in value)):
        raise ReviewError('ID and set name allow letters, digits, underscore and hyphen only')
    return value


def paths(root, set_name, stem):
    """All run targets, rebuilt from root + names so a token cannot redirect them."""
    return {'stage': inside(root, root / INPUT_DIR / set_name, root / INPUT_DIR),
            'pass': inside(root, root / PASS_DIR / set_name, root / PASS_DIR),
            'fail': inside(root, root / FAIL_DIR / set_name, root / FAIL_DIR),
            'report': inside(root, root / REPORT_DIR / f'{stem}_review.md', root / REPORT_DIR)}


def next_round(root, article_id):
    """1 + the highest round already reported for this article ID (r01 when none)."""
    folder = root / REPORT_DIR
    pattern = re.compile(re.escape(article_id) + r'_.+_r(\d{2,})_review\.md')
    rounds = []
    if folder.is_dir():
        for p in folder.iterdir():
            m = pattern.fullmatch(p.name)
            if p.is_file() and m:
                rounds.append(int(m.group(1)))
    return max(rounds, default=0) + 1


def classify(stage):
    """Split one AND set folder into article, brief and images; refuse anything ambiguous."""
    article, briefs, images, other = [], [], [], []
    for child in sorted(stage.iterdir(), key=lambda p: p.name):
        no_links(child)
        if child.is_dir():
            raise ReviewError(f'Set folder must not contain subfolders: {child.name}')
        suffix = child.suffix.lower()
        if child.name.casefold() == FAIL_REASON.casefold():
            raise ReviewError(f'Set contains {FAIL_REASON}: it looks like a failed set sent back; '
                              'ask the user before reviewing it again')
        if ARTICLE_RE.fullmatch(child.name):
            article.append(child)
        elif child.name.startswith('WCB_article_'):
            raise ReviewError(f'Article name must be WCB_article_[CODE].md: {child.name}')
        elif suffix in ('.md', '.json'):
            briefs.append(child)
        elif suffix in IMAGE_EXT:
            images.append(child)
        else:
            other.append(child.name)
    if other:
        raise ReviewError(f'Unknown files in set; ask the user: {", ".join(other)}')
    if len(article) != 1:
        raise ReviewError('Set needs exactly one WCB_article_[CODE].md')
    if len(briefs) != 1:
        raise ReviewError('Set needs exactly one brief .md or .json; ask the user which one')
    return article[0], briefs[0], images


def begin(root, set_path, known=None, start_at=None):
    """Bind one set folder input/[ชื่อบทความ]/ from AND: article, brief, images, round and targets."""
    stamp = utcnow()
    mono = time.perf_counter()
    root = root_path(root)
    stage = no_links(set_path).resolve(strict=True)
    if not stage.is_dir() or stage.parent != root / INPUT_DIR:
        raise ReviewError(f'Set must be a folder directly inside {INPUT_DIR}/')
    set_name = component(stage.name)
    article, brief, images = classify(stage)
    article_id = ARTICLE_RE.fullmatch(article.name).group(1)
    revision = next_round(root, article_id)
    stem = f'{article_id}_{set_name}_r{revision:02d}'
    targets = paths(root, set_name, stem)
    if any(targets[k].exists() for k in ('pass', 'fail', 'report')):
        raise ReviewError('Output, ตกQC set or report already exists; refusing overwrite')
    files = []
    names = set()
    for role, source in [('article', article), ('brief', brief), *[('image', p) for p in images]]:
        key = source.name.casefold()
        if key in names or key == FAIL_REASON.casefold():
            raise ReviewError(f'Duplicate or reserved basename: {source.name}')
        names.add(key)
        files.append({'role': role, 'name': source.name,
                      'sha256': sha(source), 'bytes': source.stat().st_size})
    rule_info = rules(root, known)
    current_rules = decode(rule_info['rules_token'])['rules']
    if start_at:
        start = datetime.fromisoformat(start_at.replace('Z', '+00:00'))
        if start.tzinfo is None or start > stamp + timedelta(seconds=1):
            raise ReviewError('Start time must be timezone-aware and not in the future')
        mono -= (stamp - start).total_seconds()
        stamp = start.astimezone(timezone.utc)
    state = {'version': STATE_VERSION, 'root': str(root), 'set': set_name, 'id': article_id,
             'round': revision, 'stem': stem,
             **{key: str(path) for key, path in targets.items()},
             'files': files, 'rules': current_rules, 'start_utc': stamp.isoformat(),
             'start_mono': mono, 'marks': []}
    state['marks'].append({'label': 'เตรียมชุดงาน', 'elapsed': elapsed(state)})
    return output(state, rules_changed=rule_info['changed'],
                  rules_unchanged=rule_info['unchanged'], reading_verified=False)


def elapsed(state):
    duration = time.perf_counter() - state['start_mono']
    if duration < 0:
        raise ReviewError('Run token has an incompatible monotonic clock')
    return duration


def output(state, **extra):
    return {'token': encode(state), 'id': state['id'], 'round': state['round'],
            'set_path': state['stage'], 'pass_path': state['pass'], 'fail_path': state['fail'],
            'report_path': state['report'], 'pass_score': float(PASS_SCORE),
            'count': len(state['files']), 'elapsed_seconds': round(elapsed(state), 3), **extra}


def load_run(token):
    state = decode(token)
    if state.get('version') != STATE_VERSION:
        raise ReviewError('Unknown run token version; begin a fresh run')
    root = root_path(state['root'])
    set_name = component(state['set'])
    article_id = state['id']
    if not re.fullmatch(r'[A-Z][A-Z0-9-]*', article_id) or not isinstance(state['round'], int):
        raise ReviewError('Invalid run identity')
    stem = f'{article_id}_{set_name}_r{state["round"]:02d}'
    if state['stem'] != stem:
        raise ReviewError('Invalid run stem')
    # Reconstruct targets instead of trusting paths in a supplied state token.
    for key, path in paths(root, set_name, stem).items():
        if Path(state[key]) != path:
            raise ReviewError('Run target does not match root/set')
    if rules_snapshot(root) != state['rules']:
        raise ReviewError('Rule files changed during review; reread and begin a fresh run')
    return state


def mark(token, label):
    state = load_run(token)
    if not label.strip() or '\n' in label or '|' in label:
        raise ReviewError('Checkpoint label must be a nonempty single line without pipes')
    state['marks'].append({'label': label, 'elapsed': elapsed(state)})
    return output(state)


def rubric_weights(path):
    """C1–C10 weights from the table under WEIGHT_HEADING in AGENTS.md (single source of truth)."""
    return {key: weight for key, (_, weight) in rubric_table(path).items()}


def rubric_labels(path):
    """C1–C10 criterion names from the same table, so each line's manual can name its own criteria."""
    return {key: label for key, (label, _) in rubric_table(path).items()}


def rubric_table(path):
    """{'C1': (name, weight), …} from the table under WEIGHT_HEADING in AGENTS.md."""
    lines = Path(path).read_text(encoding='utf-8-sig').splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == WEIGHT_HEADING)
    except StopIteration:
        raise ReviewError(f'Weight table not found in {Path(path).name}: {WEIGHT_HEADING}') from None
    weights = {}
    labels = {}
    started = False
    for line in lines[start + 1:]:
        if line.lstrip().startswith('#'):
            break
        if not line.startswith('|'):
            if started:
                break
            continue
        started = True
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if re.fullmatch(r'C(?:[1-9]|10)', cells[0]):
            if cells[0] in weights or len(cells) != 3 or not cells[1]:
                raise ReviewError(f'Bad weight row: {line.strip()}')
            try:
                weights[cells[0]] = Decimal(cells[2])
            except InvalidOperation:
                raise ReviewError(f'Bad weight value: {line.strip()}') from None
            if not 0 < weights[cells[0]] <= 100:
                raise ReviewError(f'Bad weight value: {line.strip()}')
            labels[cells[0]] = cells[1]
    if len(weights) != 10 or sum(weights.values()) != 100:
        raise ReviewError('Expected ten rubric weights totaling 100')
    return {key: (labels[key], weights[key]) for key in weights}


def number(text):
    found = re.search(r'(?<![\w.])[-+]?\d+(?:\.\d+)?', text.replace('**', ''))
    if not found:
        raise ReviewError(f'No numeric value: {text}')
    return Decimal(found.group())


def verdict(final):
    return 'ผ่าน' if final >= PASS_SCORE else 'ไม่ผ่าน'


def grade(score):
    for threshold, name in [(90, 'Exceptional'), (80, 'Strong'), (70, 'Publishable'), (60, 'Weak'), (50, 'Poor')]:
        if score >= threshold:
            return name
    return 'Rewrite'


def validate_report(state):
    report = Path(state['report'])
    if not report.is_file():
        raise ReviewError('Report does not exist')
    text = report.read_text(encoding='utf-8-sig')
    for title in HEADINGS:
        if not re.search(r'^##\s+' + re.escape(title) + r'\s*$', text, re.M):
            raise ReviewError(f'Missing report section: {title}')
    if '{{' in text or '}}' in text:
        raise ReviewError('Report contains unresolved placeholders')
    weights = rubric_weights(Path(state['root']) / RULES[0])
    rows, summary = {}, {}
    for line in text.splitlines():
        if not line.startswith('|'):
            continue
        cells = [c.strip().replace('**', '') for c in re.split(r'(?<!\\)\|', line)[1:-1]]
        if not cells:
            continue
        if re.fullmatch(r'C(?:[1-9]|10)', cells[0]):
            if cells[0] in rows or len(cells) < 6 or not cells[4] or not cells[5]:
                raise ReviewError('Each criterion needs one row, evidence and reason')
            level = number(cells[2])
            if level != level.to_integral() or not 0 <= level <= 5:
                raise ReviewError('Criterion level must be an integer from 0 to 5')
            points = number(cells[3])
            expected = (level / 5 * weights[cells[0]]).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
            if points != expected:
                raise ReviewError(f'Weighted points mismatch: {cells[0]}')
            if '/' in cells[3] and number(cells[3].split('/', 1)[1]) != weights[cells[0]]:
                raise ReviewError(f'Weight mismatch: {cells[0]}')
            rows[cells[0]] = points
        elif cells[0] in ('คะแนนดิบ', 'เพดาน', 'เพดานคะแนน', 'คะแนนสุดท้าย', 'ระดับ', 'ผลตัดสิน',
                          'Gatekeeper', 'Gatekeeper ที่เข้าเงื่อนไข'):
            if len(cells) > 1:
                summary[cells[0]] = cells[1]
    if set(rows) != set(weights):
        raise ReviewError('Report must contain C1 through C10 exactly once')
    try:
        raw = number(summary['คะแนนดิบ'])
        cap = number(summary.get('เพดาน', summary.get('เพดานคะแนน', '')))
        final = number(summary['คะแนนสุดท้าย'])
    except KeyError as exc:
        raise ReviewError('Report needs raw, cap and final summary rows') from exc
    if raw != sum(rows.values()) or not 0 <= cap <= 100 or final != min(raw, cap):
        raise ReviewError('Raw, cap or final arithmetic mismatch')
    if not (summary.get('Gatekeeper') or summary.get('Gatekeeper ที่เข้าเงื่อนไข')):
        raise ReviewError('Gatekeeper decision must be recorded')
    stated_grade = summary.get('ระดับ', '') + ' ' + summary['คะแนนสุดท้าย']
    if grade(final) not in stated_grade:
        raise ReviewError('Quality grade is missing or inconsistent')
    decision = verdict(final)
    if not summary.get('ผลตัดสิน', '').startswith(decision):
        raise ReviewError(f'Verdict row must state {decision} (pass at {PASS_SCORE:g})')
    for entry in state['files']:
        if entry['name'] not in text:
            raise ReviewError(f'File missing from report inventory: {entry["name"]}')
    return {'criteria': 10, 'raw': float(raw), 'cap': float(cap), 'final': float(final),
            'grade': grade(final), 'verdict': decision}


def validate_files(state):
    root = Path(state['root'])
    stage = inside(root, Path(state['stage']), root / INPUT_DIR)
    expected = {x['name']: x for x in state['files']}
    if not stage.is_dir() or set(p.name for p in stage.iterdir()) != set(expected):
        raise ReviewError('Set file inventory changed since begin')
    for name, entry in expected.items():
        if Path(name).name != name or name in ('.', '..'):
            raise ReviewError('Invalid set filename')
        target = inside(root, stage / name, stage)
        if not target.is_file() or sha(target) != entry['sha256']:
            raise ReviewError(f'File changed since begin: {name}')


def section(text, title):
    match = re.search(r'^##\s+' + re.escape(title) + r'\s*$(.*?)(?=^##\s|\Z)', text, re.M | re.S)
    return match.group(1).strip() if match else ''


def fail_reason(state, report_text, validation):
    rel = Path(state['report']).relative_to(state['root']).as_posix()
    return (f'# เหตุผลที่ตก: {state["stem"]}\n\n'
            f'- คะแนนสุดท้าย {validation["final"]:.2f}/100 ต่ำกว่าเส้นผ่าน {PASS_SCORE:g} '
            f'(คะแนนดิบ {validation["raw"]:.2f}, เพดาน {validation["cap"]:g}, ระดับ {validation["grade"]})\n'
            f'- รายงานฉบับเต็ม: `{rel}`\n\n'
            f'## ผลรวม\n\n{section(report_text, "ผลรวม")}\n\n'
            f'## คะแนนรายข้อ\n\n{section(report_text, "คะแนนรายข้อ")}\n\n'
            f'## สิ่งที่ต้องแก้\n\n{section(report_text, "คำตัดสิน")}\n')


def check(token):
    state = load_run(token)
    validate_files(state)
    result = validate_report(state)
    return output(state, validation=result, hashes_match=True)


def finalize(token, delivered=False):
    """After the report is delivered, move the set out of input/ to output/ (pass) or ตกQC/ (fail)."""
    if not delivered:
        raise ReviewError('Finalize requires --report-delivered after the report has been delivered')
    state = load_run(token)
    validate_files(state)
    validation = validate_report(state)
    root = Path(state['root'])
    stage = Path(state['stage'])
    passed = validation['verdict'] == 'ผ่าน'
    dest = inside(root, Path(state['pass' if passed else 'fail']),
                  root / (PASS_DIR if passed else FAIL_DIR))
    report = inside(root, Path(state['report']), root / REPORT_DIR)
    if dest.exists():
        raise ReviewError('Destination set already exists; refusing overwrite')
    original = report.read_text(encoding='utf-8-sig')
    if TIMING_HEADING in original:
        raise ReviewError('Report already contains helper timing results')
    state['marks'].append({'label': 'ตรวจรายงานและชุดไฟล์', 'elapsed': elapsed(state)})
    moved = []
    reason = None
    dest.mkdir(parents=True)
    try:
        for entry in state['files']:
            source = inside(root, stage / entry['name'], stage)
            target = inside(root, dest / entry['name'], dest)
            if target.exists():
                raise ReviewError('Destination filename collision')
            source.rename(target)
            moved.append((source, target))
        for entry in state['files']:
            if sha(dest / entry['name']) != entry['sha256']:
                raise ReviewError('Destination hash mismatch')
        if not passed:
            reason = inside(root, dest / FAIL_REASON, dest)
            with reason.open('x', encoding='utf-8', newline='\n') as stream:
                stream.write(fail_reason(state, original, validation))
        finished = utcnow()
        total = elapsed(state)
        marks = [*state['marks'], {'label': 'ย้ายและตรวจไฟล์หลังย้าย', 'elapsed': total}]
        rows, previous = [], 0.0
        for checkpoint in marks:
            rows.append(f'| {checkpoint["label"]} | {checkpoint["elapsed"] - previous:.3f} |')
            previous = checkpoint['elapsed']
        start = datetime.fromisoformat(state['start_utc'])
        bkk = timezone(timedelta(hours=7))
        count = {role: sum(x['role'] == role for x in state['files']) for role in ('article', 'brief', 'image')}
        where = dest.relative_to(root).as_posix()
        footer = (f'\n\n{TIMING_HEADING}\n\n'
                  f'- เริ่ม {start.astimezone(bkk).isoformat(timespec="milliseconds")}; จัดเก็บเสร็จ {finished.astimezone(bkk).isoformat(timespec="milliseconds")} (Asia/Bangkok)\n'
                  f'- เวลารวม **{total:.3f} วินาที** ตั้งแต่เริ่มรอบตรวจถึงตรวจหลังย้าย ไม่รวมการพิมพ์คำตอบสุดท้าย\n'
                  '- ช่วงเวลาวัดจากจุดที่ผู้ตรวจเรียกบันทึกจริง รวมเวลารอและร่างข้อความก่อนจุดนั้น ไม่ใช่เวลาทำงานแต่ละหน้าที่แยกขาดจากกัน และไม่บวกเวลาผู้ช่วยซ้ำ\n\n'
                  '| ช่วงงาน | วินาที |\n| --- | ---: |\n' + '\n'.join(rows) +
                  f'\n| **รวม** | **{total:.3f}** |\n\n'
                  f'- ตรวจคะแนนครบ 10 ข้อ: ดิบ {validation["raw"]:.2f}, เพดาน {validation["cap"]:g}, สุดท้าย {validation["final"]:.2f} ({validation["grade"]}) · ผลตัดสิน **{validation["verdict"]}** (เส้นผ่าน {PASS_SCORE:g})\n'
                  f'- ย้ายชุดออกจาก `{INPUT_DIR}/` ไป `{where}/` ครบ {len(state["files"])} ไฟล์: บทความ {count["article"]}, brief {count["brief"]}, ภาพ {count["image"]}; อยู่ระดับเดียวกัน SHA-256 ก่อน–หลังตรงกันทุกไฟล์'
                  + (f' และเพิ่ม `{FAIL_REASON}`' if reason else '') + '\n')
        report.write_text(original.rstrip() + footer, encoding='utf-8')
        stage.rmdir()
    except Exception:
        if reason is not None and reason.exists():
            reason.unlink()
        for source, target in reversed(moved):
            if target.exists() and not source.exists():
                target.rename(source)
        if dest.exists() and not any(dest.iterdir()):
            dest.rmdir()
        # A failed write can leave undecodable partial UTF-8, so restore directly.
        report.write_text(original, encoding='utf-8')
        raise
    return {'destination': str(dest), 'verdict': validation['verdict'], 'report_path': str(report),
            'fail_reason_path': str(reason) if reason else None,
            'count': len(state['files']), 'elapsed_seconds': round(total, 3),
            'validation': validation, 'hashes_match': True, 'input_set_removed': True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    rule_parser = sub.add_parser('rules')
    rule_parser.add_argument('--root', required=True)
    rule_parser.add_argument('--known-rules-token')
    begin_parser = sub.add_parser('begin')
    begin_parser.add_argument('--root', required=True)
    begin_parser.add_argument('--set', required=True, help='input/[ชื่อบทความ]/ folder from AND')
    begin_parser.add_argument('--known-rules-token')
    begin_parser.add_argument('--start-at')
    for name in ('mark', 'check', 'finalize'):
        child = sub.add_parser(name)
        child.add_argument('--token', required=True)
        if name == 'mark':
            child.add_argument('--label', required=True)
        if name == 'finalize':
            child.add_argument('--report-delivered', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.command == 'rules':
            result = rules(args.root, args.known_rules_token)
        elif args.command == 'begin':
            result = begin(args.root, args.set, args.known_rules_token, args.start_at)
        elif args.command == 'mark':
            result = mark(args.token, args.label)
        elif args.command == 'check':
            result = check(args.token)
        else:
            result = finalize(args.token, args.report_delivered)
    except (ReviewError, OSError, KeyError, StopIteration, ValueError, TypeError) as exc:
        print(json.dumps({'error': str(exc)}, ensure_ascii=True))
        return 1
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
