#!/usr/bin/env python3
"""Prepare and check explicit article/image pairs. Uses Python standard library only."""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

MAX_BYTES = 200_000
SAFE = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
REQUIRED = ('country', 'title', 'category', 'subcat', 'date', 'author', 'source', 'cover', 'cover_alt', 'cover_caption')
# Editions whose country slug is explicitly empty in the station 15 registry.
EMPTY_COUNTRY_EDITIONS = {('es', 'co'), ('es', 'ar'), ('ar', 'sa')}


def read_manifest(path):
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding='utf-8'))
    entries = data.get('articles')
    if not isinstance(entries, list) or not entries:
        raise ValueError('manifest ต้องมี articles เป็นรายการที่ไม่ว่าง')
    result, seen = [], set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError('แต่ละรายการใน articles ต้องเป็น object')
        for field in ('article', 'image', 'language', 'edition', 'slug'):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise ValueError(f'แต่ละรายการต้องมี {field}')
        for field in ('language', 'edition', 'slug'):
            if not SAFE.fullmatch(entry[field]):
                raise ValueError(f'{field} ต้องเป็นตัวพิมพ์เล็กอังกฤษ ตัวเลข หรือขีดกลาง: {entry[field]}')
        key = (entry['language'], entry['edition'], entry['slug'])
        if key in seen:
            raise ValueError(f'ปลายทางซ้ำ: {key}')
        seen.add(key)
        resolved = dict(entry)
        for field in ('article', 'image'):
            p = Path(entry[field]).expanduser()
            resolved[field] = (source.parent / p).resolve() if not p.is_absolute() else p.resolve()
        result.append(resolved)
    return result


def webp_error(path):
    if not path.is_file():
        return 'ไม่พบไฟล์รูป'
    if path.suffix.lower() != '.webp':
        return 'รูปต้องใช้นามสกุล .webp'
    if path.stat().st_size > MAX_BYTES:
        return 'รูปเกิน 200 KB (200,000 ไบต์)'
    with path.open('rb') as f:
        header = f.read(12)
    if len(header) != 12 or header[:4] != b'RIFF' or header[8:12] != b'WEBP':
        return 'ส่วนหัวไฟล์ไม่ใช่ WebP'
    return None


def prepare(entries, root):
    report = []
    for e in entries:
        item = {'article': str(e['article']), 'image': str(e['image']), 'status': 'blocked', 'issues': []}
        if not e['article'].is_file() or e['article'].suffix.lower() != '.md':
            item['issues'].append('ไม่พบไฟล์บทความ .md')
        error = webp_error(e['image'])
        if error:
            item['issues'].append(error)
        if item['issues']:
            report.append(item)
            continue
        dest = root / e['language'] / e['edition'] / e['slug']
        article_dest = dest / (e['slug'] + '.md')
        image_dest = dest / e['image'].name
        # Inspect both targets before copying; never overwrite a different file.
        conflicts = [str(d) for s, d in ((e['article'], article_dest), (e['image'], image_dest))
                     if d.exists() and (not d.is_file() or d.read_bytes() != s.read_bytes())]
        if conflicts:
            item['issues'].append('ปลายทางมีไฟล์ต่างกันอยู่แล้ว: ' + ', '.join(conflicts))
            report.append(item)
            continue
        dest.mkdir(parents=True, exist_ok=True)
        copied = []
        for s, d in ((e['article'], article_dest), (e['image'], image_dest)):
            if not d.exists():
                shutil.copy2(s, d)
                copied.append(str(d))
        item.update(status='prepared', directory=str(dest), article_out=str(article_dest), image_out=str(image_dest), copied=copied)
        report.append(item)
    return report


def parse_frontmatter(path):
    text = path.read_text(encoding='utf-8-sig')
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---':
        return {}, ['ไม่พบ frontmatter ที่ต้นไฟล์']
    try:
        end = lines.index('---', 1)
    except ValueError:
        return {}, ['frontmatter ไม่มีเครื่องหมายปิด']
    fields, issues = {}, []
    for line in lines[1:end]:
        if not line.strip():
            issues.append('มีบรรทัดว่างใน frontmatter')
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$', line)
        if m:
            key, value = m.groups()
            if key in fields:
                issues.append('คีย์ซ้ำ: ' + key)
            value = value.strip()
            if value in ('""', "''"):
                fields[key] = ''
            else:
                fields[key] = value.strip('"\'') or None
    return fields, issues


def check(entries, root):
    results = []
    for e in entries:
        dest = root / e['language'] / e['edition'] / e['slug']
        article, image = dest / (e['slug'] + '.md'), dest / e['image'].name
        issues = []
        error = webp_error(image)
        if error:
            issues.append(error)
        if not article.is_file():
            issues.append('ไม่พบบทความที่เตรียมแล้ว')
        else:
            try:
                fields, fm_errors = parse_frontmatter(article)
                issues.extend(fm_errors)
                for key in REQUIRED:
                    if key == 'country' and (e['language'], e['edition']) in EMPTY_COUNTRY_EDITIONS:
                        if fields.get(key) != '':
                            issues.append('ทะเบียนกำหนดให้ระบุ country เป็นสตริงว่างสำหรับฉบับนี้')
                        continue
                    if not fields.get(key) or fields[key] in ('null', '~'):
                        issues.append('ขาดหรือยังไม่กรอก: ' + key)
                if fields.get('cover') and fields['cover'] != image.name:
                    issues.append('cover ไม่ตรงชื่อไฟล์ภาพ')
                if fields.get('language') and fields['language'] != e['language']:
                    issues.append('language ไม่ตรง manifest')
                if fields.get('date') and not re.fullmatch(r'\d{4}-\d{2}-\d{2}', fields['date']):
                    issues.append('date ไม่อยู่ในรูปแบบ YYYY-MM-DD')
                if fields.get('cover_alt') and fields.get('cover_alt') == fields.get('cover_caption'):
                    issues.append('cover_alt ซ้ำ cover_caption')
            except UnicodeError:
                issues.append('บทความไม่ใช่ UTF-8 ที่อ่านได้')
        results.append({'directory': str(dest), 'status': 'blocked' if issues else 'basic_checks_passed', 'issues': issues})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'check'])
    parser.add_argument('--manifest', required=True, help='JSON ระบุคู่บทความและรูปที่ยืนยันแล้ว')
    parser.add_argument('--output', required=True, help='โฟลเดอร์ปลายทางชุดบทความ')
    args = parser.parse_args()
    try:
        entries = read_manifest(args.manifest)
        root = Path(args.output).expanduser().resolve()
        items = prepare(entries, root) if args.action == 'prepare' else check(entries, root)
        print(json.dumps({'action': args.action, 'total': len(items), 'passed': sum(x['status'] != 'blocked' for x in items), 'blocked': sum(x['status'] == 'blocked' for x in items), 'items': items, 'note': 'check เป็นการตรวจพื้นฐาน ไม่ใช่ตัวตรวจ YAML หรือทะเบียนและไม่ยืนยันเนื้อหา'}, ensure_ascii=False, indent=2))
        return 1 if any(x['status'] == 'blocked' for x in items) else 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

if __name__ == '__main__':
    sys.exit(main())
