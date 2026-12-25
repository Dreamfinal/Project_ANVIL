"""ANVIL Formula 1 · off 4 13.2 นักเจาะภาพ (รวม 13.3 เดิม 30 พ.ย. 2569).

AI เขียนรายการภาพ JSON แล้วเรียก: python -X utf8 เครื่องมือ/download_images.py <ไฟล์รายการ.json>
สคริปต์ดาวน์โหลด ตรวจ แปลงเป็น PNG แล้ววางชุด out/ภาพอ้างอิง/<รหัสข่าว>/
ไม่ผ่านทั้งหมด = ไม่เขียนอะไรลง out/ พิมพ์เหตุผล และจบด้วย exit 2 ให้ AI ตัดสินใจต่อ
"""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


# Source publishers used across financial desks. Extend only after reviewing ownership.
PUBLISHERS = set("""
federalreserve.gov treasury.gov bea.gov bls.gov census.gov eia.gov usda.gov
sec.gov usmint.gov uscurrency.gov fred.stlouisfed.org nasa.gov energy.gov
boj.or.jp stat.go.jp mof.go.jp ecb.europa.eu europa.eu bankofengland.co.uk
bot.or.th nso.go.th set.or.th mof.go.th imf.org worldbank.org bis.org
oecd.org wto.org iea.org opec.org eia.gov un.org gold.org lbma.org.uk
bankofcanada.ca rba.gov.au rbnz.govt.nz snb.ch bundesbank.de
pboc.gov.cn stats.gov.cn rbi.org.in bi.go.id bcb.gov.br resbank.co.za
bankofkorea.or.kr bok.or.kr mas.gov.sg bnm.gov.my bsp.gov.ph
nyse.com nasdaq.com cmegroup.com ice.com euronext.com eia.gov
commons.wikimedia.org upload.wikimedia.org
""".split())
EXACT_PUBLISHERS = {'www.amd.com', 'www.bis.gov', 'www.gjsteel.co.th', 'www.hafen-hamburg.de', 'www.nvidia.com', 'thumb.wikimedia.org'}
FILE_LIMIT = 12 * 1024 * 1024
PNG_LIMIT = 5_000_000


def approved(url):
    p = urlsplit(url)
    host = (p.hostname or '').lower()
    publisher_known = host in EXACT_PUBLISHERS or any(host == d or host.endswith('.' + d) for d in PUBLISHERS)
    if (p.scheme != 'https' or p.username is not None or p.password is not None
            or p.port not in (None, 443) or not publisher_known):
        raise ValueError('URL อยู่นอกแหล่ง HTTPS ที่อนุมัติ')
    return url


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, approved(newurl))


def read_public(url, accept, limit):
    request = Request(approved(url), headers={'User-Agent': 'ANVIL-NewsImage/1.0', 'Accept': accept})
    with build_opener(PublicRedirect).open(request, timeout=15) as response:
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError('ไฟล์ต้นทางใหญ่เกินกำหนด')
        return response.geturl(), data, response.headers.get_content_type()


class PageImages(HTMLParser):
    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.page = page
        self.images = {}
        self.links = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'base' and a.get('href'):
            self.page = urljoin(self.page, a['href'])
        if tag == 'a' and a.get('href'):
            self.links.add(urljoin(self.page, a['href']))
        if tag in ('img', 'source'):
            values = [a.get('src'), a.get('data-src')]
            values.extend(s.strip().split()[0] for s in (a.get('srcset') or '').split(',') if s.strip())
            for v in filter(None, values):
                self.images[urljoin(self.page, v)] = a.get('alt') or ''
        if tag == 'meta' and a.get('property') == 'og:image' and a.get('content'):
            self.images.setdefault(urljoin(self.page, a['content']), '')


def commons_thumbnail(page, wanted, published):
    """Use a size-limited preview of the exact original linked by Commons."""
    original = urlsplit(wanted)
    source_page = urlsplit(page)
    if source_page.hostname != 'commons.wikimedia.org' or original.hostname not in {'commons.wikimedia.org', 'upload.wikimedia.org'}:
        return None
    approved(wanted)
    path = unquote(original.path)
    if original.hostname == 'commons.wikimedia.org':
        alias = re.fullmatch(r'/wiki/Special:Redirect/file/([^/]+)', path)
        if not alias or unquote(source_page.path) != '/wiki/File:' + alias[1]:
            return None
        paths = {unquote(urlsplit(u).path) for u in published if urlsplit(u).hostname == 'upload.wikimedia.org'}
        paths = {p for p in paths if re.fullmatch(r'/wikipedia/commons/[0-9a-f]/[0-9a-f]{2}/' + re.escape(alias[1]), p)}
        if len(paths) != 1:
            return None
        path = paths.pop()
    match = re.fullmatch(r'/wikipedia/commons/([0-9a-f]/[0-9a-f]{2}/([^/]+\.(svg|jpe?g|png)))', path, re.I)
    if not match:
        return None
    if not any(urlsplit(u).hostname == 'upload.wikimedia.org' and unquote(urlsplit(u).path) == path for u in published):
        return None
    preview_path = '/wikipedia/commons/thumb/' + match[1] + '/'
    preview_name = match[2] + ('.png' if match[3].lower() == 'svg' else '')
    choices = []
    for url in published:
        parts = urlsplit(url)
        if parts.hostname not in {'thumb.wikimedia.org', 'upload.wikimedia.org'}:
            continue
        size = re.fullmatch(re.escape(preview_path) + r'(\d+)px-' + re.escape(preview_name), unquote(parts.path))
        if size and 24 <= int(size[1]) <= 1600:
            choices.append((int(size[1]), url))
    return approved(max(choices)[1]) if choices else None


def select_image(item):
    page, raw, mime = read_public(item['page_url'], 'text/html,image/*', 3_000_000)
    if mime.startswith('image/'):
        return page, page
    parser = PageImages(page)
    parser.feed(raw.decode('utf-8', 'replace'))
    wanted = item.get('image_url')
    if wanted:
        resolved = urljoin(parser.page, wanted)
        published = parser.images.keys() | parser.links
        rendered = commons_thumbnail(page, resolved, published)
        if rendered:
            return page, rendered
        if resolved in published:
            return page, approved(resolved)
    def words(value):
        return ' '.join(re.findall(r'\w+', str(value or '').casefold()))
    alt = words(item.get('alt'))
    candidates = [u for u, a in parser.images.items() if len(alt) >= 5 and alt in words(a)]
    if not candidates and alt:
        # A search result may append the institution to the original image label.
        # Keep only unique, complete and descriptive source labels.
        for u, label in parser.images.items():
            phrase = re.sub(r'^(?:image|photo|picture|photograph) (?:of )?', '', words(label))
            if len(phrase.split()) >= 4 and len(phrase) >= 20 and f' {phrase} ' in f' {alt} ':
                candidates.append(u)
    if not candidates and not wanted and not alt:
        candidates = [u for u, a in parser.images.items() if len(a.strip()) >= 8 and not
                      re.search(r'logo|banner|bullet|icon|button|pixel|masthead|social|navigation|seal', u+' '+a, re.I)]
    if len(candidates) != 1:
        raise ValueError('ยืนยัน URL ภาพจากหน้าแหล่งไม่ได้ หรือพบหลายภาพ กรุณาระบุ URL ไฟล์หรือ alt ให้เจาะจง')
    return page, approved(candidates[0])


def convert_png(raw, output):
    try:
        from PIL import Image
    except ImportError:
        # Stock Windows Worker includes GDI+. Script and paths are internal constants.
        ps = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
        source = output.with_suffix('.download')
        source.write_bytes(raw)
        code = """
        $ErrorActionPreference='Stop'
        Add-Type -AssemblyName System.Drawing
        $im=[Drawing.Image]::FromFile($env:ANVIL_REF_INPUT)
        try {
          if (([long]$im.Width*$im.Height -gt 40000000) -or [math]::Min($im.Width,$im.Height) -lt 24) {throw 'invalid dimensions'}
          $scale=[math]::Min(1.0,1600.0/[math]::Max($im.Width,$im.Height))
          do {
            $w=[math]::Max(1,[int]($im.Width*$scale)); $h=[math]::Max(1,[int]($im.Height*$scale))
            $b=[Drawing.Bitmap]::new($w,$h)
            try { $g=[Drawing.Graphics]::FromImage($b)
              try {$g.InterpolationMode='HighQualityBicubic'; $g.DrawImage($im,0,0,$w,$h)} finally {$g.Dispose()}
              $b.Save($env:ANVIL_REF_OUTPUT,[Drawing.Imaging.ImageFormat]::Png)
            } finally {$b.Dispose()}
            $scale*=0.8
          } while ((Get-Item -LiteralPath $env:ANVIL_REF_OUTPUT).Length -gt 5000000)
          $verify=[Drawing.Image]::FromFile($env:ANVIL_REF_OUTPUT)
          try {Write-Output "$($verify.Width)x$($verify.Height)"} finally {$verify.Dispose()}
        } finally {$im.Dispose()}
        """
        try:
            result = subprocess.run([str(ps), '-NoProfile', '-NonInteractive', '-Command', code],
                                    env={**os.environ, 'ANVIL_REF_INPUT': str(source.resolve()),
                                         'ANVIL_REF_OUTPUT': str(output.resolve())},
                                    capture_output=True, timeout=35, check=True)
            dims = result.stdout.decode().strip()
        finally:
            source.unlink(missing_ok=True)
    else:
        with Image.open(io.BytesIO(raw)) as original:
            w, h = original.size
            if min(w, h) < 24 or w*h > 40_000_000:
                raise ValueError('ขนาดภาพต้นทางอยู่นอกช่วงที่รับได้')
            original.thumbnail((1600, 1600))
            image = original.convert('RGBA')
            while True:
                image.save(output, 'PNG')
                if output.stat().st_size <= PNG_LIMIT:
                    break
                image.thumbnail(tuple(max(1, int(v*0.8)) for v in image.size))
        with Image.open(output) as check:
            check.load()
            dims = '%dx%d' % check.size
    if output.read_bytes()[:8] != bytes.fromhex('89504e470d0a1a0a') or output.stat().st_size > PNG_LIMIT:
        raise ValueError('ตรวจ PNG หลังแปลงไม่ผ่าน')
    return dims


def find_brief():
    """บรีฟภาพที่กล่องได้รับ: ไฟล์ .md เดียวใน in/ (ไม่นับไฟล์ที่ขึ้นต้น _)"""
    briefs = [p for p in Path('in').rglob('*.md') if not p.name.startswith('_')]
    if len(briefs) != 1:
        raise ValueError(f'ต้องมีบรีฟภาพ .md หนึ่งไฟล์ใน in/ (พบ {len(briefs)})')
    return briefs[0]


def story_of(brief_file, brief):
    m = re.search(r'\*\*รหัสข่าว:\*\*\s*`?([^`\s]+)', brief)
    return m.group(1) if m else brief_file.stem


def package(source, out, staging):
    m = json.loads(source.read_text(encoding='utf-8-sig'))
    if isinstance(m, list):
        m = {'images': m}
    brief_file = find_brief()
    brief = brief_file.read_text(encoding='utf-8-sig')
    story = m.get('story_id') or story_of(brief_file, brief)
    if not isinstance(story, str) or not re.fullmatch(r'[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)+', story) or len(story) > 100:
        raise ValueError(f'รหัสข่าวไม่ถูกต้อง: {story!r}')
    images = m['images']
    if not isinstance(images, list) or not 1 <= len(images) <= 4:
        raise ValueError('ต้องระบุ 1–4 ภาพ')
    folder = staging / story
    folder.mkdir()
    failures = [str(v) for v in m.get('missing', [])]
    descriptions = []
    hashes = set()
    for n, item in enumerate(images, 1):
        if not isinstance(item, dict):
            failures.append(f'รายการที่ {n} ไม่ใช่ข้อมูลภาพ')
            continue
        target = folder / f'reference-{n:02}.png'
        try:
            if not item.get('caption'):
                raise ValueError('ขาดคำอธิบาย')
            page, url = select_image(item)
            url, raw, mime = read_public(url, 'image/*', FILE_LIMIT)
            if mime in ('text/html','image/svg+xml') or raw.lstrip().startswith(b'<'):
                raise ValueError('ต้นทางตอบเอกสารแทนไฟล์ภาพ raster')
            digest = hashlib.sha256(raw).hexdigest()
            if digest in hashes:
                raise ValueError('ภาพซ้ำ')
            dims = convert_png(raw, target)
            hashes.add(digest)
            credit = item.get('credit') or f'เผยแพร่บน {urlsplit(page).hostname} · ยังไม่พบชื่อผู้ถ่ายหรือผู้สร้าง'
            descriptions.append(f'## {target.name}\n{item["caption"]}\n\nเครดิต {credit}\n\nสิทธิ์ {item.get("license") or "ยังไม่ยืนยัน ใช้เป็นภาพอ้างอิงภายใน"}\n\nหน้าแหล่ง {page}\n\nไฟล์ภาพ {url}\n\n{dims} px · {target.stat().st_size:,} bytes · SHA-256 ต้นทาง {digest}')
        except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as e:
            target.unlink(missing_ok=True)
            failures.append(f'{item.get("page_url", "")} {item.get("image_url", "")} — {e}')
    if not descriptions:
        raise ValueError('\n'.join(failures))
    shutil.copyfile(brief_file, folder / brief_file.name)
    one_line = next((line.strip() for line in brief.splitlines()
                     if 'one-line news sentence' in line.casefold()), '')
    notes = '\n\n'.join(filter(None, [one_line, f'# ภาพอ้างอิง {story}', *descriptions]))
    if failures:
        notes += '\n\n## รายการที่ยังขาด\n' + '\n'.join('- ' + v for v in failures)
    (folder/'คำอธิบายภาพ.md').write_text(notes, encoding='utf-8')
    dest = out/'ภาพอ้างอิง'/story
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(folder), dest)
    return story, len(descriptions), failures


def main():
    if len(sys.argv) != 2:
        print('ใช้: python -X utf8 เครื่องมือ/download_images.py <ไฟล์รายการ.json>', file=sys.stderr)
        return 2
    source = Path(sys.argv[1])
    staging = Path('งาน')/'_ภาพชั่วคราว'
    try:
        if not source.is_file() or source.stat().st_size > 300_000:
            raise ValueError(f'ไม่พบไฟล์รายการภาพ {source} หรือไฟล์ใหญ่เกิน')
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True)
        story, done, failures = package(source, Path('out'), staging)
    except (ValueError, OSError, KeyError, TypeError) as e:
        print(f'ไม่ผ่าน: {e}', file=sys.stderr)
        return 2
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    print(f'ผ่าน: out/ภาพอ้างอิง/{story}/ ได้ {done} ภาพ')
    for f in failures:
        print(f'ยังขาด: {f}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
