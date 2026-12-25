"""ANVIL Formula 1. Fetch and decode public editorial reference images."""
import hashlib
import io
import json
import ipaddress
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


# 15 ธ.ค. 2569 (คุณBig "ค้นหาไปทุกเว็บเพื่อได้ภาพมา"): เลิกรายชื่อเว็บที่อนุมัติ โหลดได้ทุกเว็บ HTTPS ·
# กันแค่ที่อยู่ที่ไม่ใช่อินเทอร์เน็ตสาธารณะ (localhost วงแลน 10.x 192.168.x 169.254.x ฯลฯ) เพื่อไม่ให้ลิงก์ไปเปิดของในเครื่องหรือวงแลนของเครื่องที่รัน ·
# w5_desk.py ของกล่อง 2.2 ก็เลิกรายชื่อเว็บพร้อมกัน
FILE_LIMIT = 12 * 1024 * 1024
READ_SECONDS = 25  # เพดานเวลารวมของการโหลดหนึ่งไฟล์
PNG_LIMIT = 5_000_000
USER_AGENT = 'Mozilla/5.0 (compatible; ANVIL-NewsImage/1.0)'
NAT64 = ipaddress.ip_network('64:ff9b::/96')
# ภาพแชร์กลางทั้งเว็บ (CC 15 ธ.ค.: jpx.co.jp ให้ ogp.png ป้ายชื่อเว็บ ไม่ใช่ตึก) · ไม่กรองคำว่า logo เพราะรายการ "โลโก้ X" ต้องการภาพนั้น
GENERIC_SHARE = re.compile(r'(?:^|[/_.-])(ogp?|og-?image|default|share|social|noimage|no-image|placeholder)(?:[-_.\d][^/]*)?\.(?:png|jpe?g|gif|webp)$', re.I)


def public_host(host):
    """every address the name resolves to is on the public internet"""
    if not host or host == 'localhost' or host.endswith(('.localhost', '.local', '.internal')):
        return False
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except (OSError, UnicodeError):
        return False
    addrs = {ipaddress.ip_address(i[4][0].split('%')[0]) for i in infos}

    def inner(a):  # NAT64 64:ff9b::/96 = ที่อยู่ IPv4 ข้างใน (CC 15 ธ.ค.)
        if a.version == 6 and a in NAT64:
            return ipaddress.IPv4Address(int(a) & 0xffffffff)
        return a
    return bool(addrs) and all(inner(a).is_global and not a.is_multicast for a in addrs)


def approved(url):
    p = urlsplit(url)
    host = (p.hostname or '').lower()
    if (p.scheme != 'https' or p.username is not None or p.password is not None
            or p.port not in (None, 443) or not public_host(host)):
        raise ValueError('URL ไม่ใช่ HTTPS บนอินเทอร์เน็ตสาธารณะ')
    return url


# 17 ธ.ค. 2569 (คุณBig · CC): เว็บไทยที่ใช้ WordPress ตั้งชื่อไฟล์ภาพเป็นภาษาไทย (มติชน .../ศาลอาญาคดีทุจริต.jpg) ·
# urllib ส่งได้แต่ ASCII จึงล้ม 'ascii' codec can't encode · แปลงเฉพาะตอนส่งคำขอ ไม่แตะ URL ที่ใช้เทียบหาภาพในหน้า ·
# เก็บ % ไว้ URL ที่เข้ารหัสมาแล้วจึงไม่ถูกเข้ารหัสซ้ำ
URL_SAFE = ":/?#[]@!$&'()*+,;=%~"


def ascii_url(url):
    return quote(url, safe=URL_SAFE)


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, ascii_url(approved(newurl)))


def read_public(url, accept, limit, referer=None):
    headers = {'User-Agent': USER_AGENT, 'Accept': accept}
    if referer:  # บางเว็บไม่ให้โหลดไฟล์ภาพถ้าไม่ได้มาจากหน้าของเว็บเอง
        headers['Referer'] = ascii_url(referer)  # หัว HTTP รับแค่ latin-1
    request = Request(ascii_url(approved(url)), headers=headers)
    with build_opener(PublicRedirect).open(request, timeout=15) as response:
        # timeout=15 นับแค่ช่วงที่เว็บเงียบ เว็บที่ส่งทีละน้อยค้างได้ไม่จำกัด จึงอ่านทีละก้อนแล้วตัดตามเวลารวม (CC 17 ธ.ค.)
        end, data = time.monotonic() + READ_SECONDS, bytearray()
        while len(data) <= limit:
            if time.monotonic() > end:
                raise TimeoutError(f'เว็บส่งไฟล์ช้าเกิน {READ_SECONDS} วินาที')
            chunk = response.read1(65536)
            if not chunk:
                break
            data += chunk
        if len(data) > limit:
            raise ValueError('ไฟล์ต้นทางใหญ่เกินกำหนด')
        size = response.headers.get('Content-Length', '')
        if size.isdigit() and len(data) < int(size):  # เน็ตหลุดกลางทาง: read ไม่แจ้ง error ได้ไฟล์ขาดเงียบ ๆ
            raise ValueError('ไฟล์มาไม่ครบ')
        return response.geturl(), bytes(data), response.headers.get_content_type()


class PageImages(HTMLParser):
    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.page = page
        self.images = {}
        self.links = set()
        self.main = []  # ภาพหลักที่หน้าเว็บประกาศไว้ (og:image / twitter:image) ตามลำดับที่เจอ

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
        key = (a.get('property') or a.get('name') or '').lower()
        if tag == 'meta' and key in ('og:image', 'og:image:url', 'og:image:secure_url', 'twitter:image') and a.get('content'):
            u = urljoin(self.page, a['content'])
            self.images.setdefault(u, '')
            if u not in self.main:
                self.main.append(u)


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


# 17 ธ.ค. 2569 (คุณBig ทาง ก · CC): รายการโลโก้ถูกตัดสองชั้น (aipass.go.th: og:image = logo-og.jpg ถูก GENERIC_SHARE ตัด แล้ว
# ทางสำรองตัดทุกภาพที่มีคำ logo) · รายการที่ caption/alt บอกว่าเป็นโลโก้ ตรา สัญลักษณ์: ไม่กรองภาพแชร์ ไม่ตัดคำ logo/seal
# และถ้าเหลือหลายภาพ เลือกภาพโลโก้ภาพแรกในหน้า · รายการคน/สถานที่ใช้ทางเดิมทุกอย่าง
LOGO_WORDS = re.compile(r'โลโก้|ตราสัญลักษณ์|ตราประจำ|สัญลักษณ์|logo|emblem|seal', re.I)  # ไม่ใช้ "ตรา" ลอย ๆ เพราะชนคำว่า อัตรา
SKIP_ALWAYS = r'banner|bullet|icon|button|pixel|masthead|social|navigation'


def raster(url, raw, mime):
    """(url, raw, mime) of a picture file · anything else raises"""
    if mime in ('text/html','image/svg+xml') or raw.lstrip().startswith(b'<'):
        raise ValueError('ต้นทางตอบเอกสารแทนไฟล์ภาพ raster')
    return url, raw, mime


def select_image(item):
    caption = str(item.get('caption') or '').strip()
    is_logo = (not re.match(r'(?:คน|สถานที่)', caption)  # ช่องคน/สถานที่ ใช้ทางเดิมแม้ caption มีคำโลโก้ (CC)
               and bool(LOGO_WORDS.search(f"{caption} {item.get('alt') or ''}")))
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
    if is_logo and len(candidates) != 1:
        # โลโก้: ภาพที่ alt เป็นชื่อสิ่งที่ caption ระบุ ดีกว่าภาพแชร์ของหน้า (aipass: alt "TH-AI Passport" = โลโก้โครงการตัวจริง
        # ส่วน og:image เป็นโลโก้แอป AiPASS) · หลายภาพเอาภาพแรกในหน้า
        cap = f" {words(item.get('caption'))} "
        named = [u for u, a in parser.images.items() if len(words(a)) >= 5 and f" {words(a)} " in cap]
        if named:
            return page, approved(named[0])
    if len(candidates) != 1:
        # 15 ธ.ค. 2569: เปิดทุกเว็บแล้ว หน้าข่าว/บทความทั่วไปมีหลายภาพ · ใช้ภาพหลักที่หน้าประกาศไว้ (ภาพที่ขึ้นเวลาแชร์ลิงก์)
        main = [u for u in parser.main if urlsplit(u).scheme == 'https' and (is_logo or not GENERIC_SHARE.search(unquote(urlsplit(u).path)))]
        if main:
            return page, approved(main[0])
    if not candidates and not wanted and not alt:
        skip = SKIP_ALWAYS if is_logo else SKIP_ALWAYS + '|logo|seal'
        candidates = [u for u, a in parser.images.items() if len(a.strip()) >= 8 and not re.search(skip, u+' '+a, re.I)]
    if is_logo and len(candidates) > 1:
        logos = [u for u in candidates if LOGO_WORDS.search(u + ' ' + parser.images.get(u, ''))]
        if logos:  # ไม่มีภาพโลโก้เลย = ไม่เดาภาพแรกของหน้า ให้ลงรายการที่ยังขาด (CC)
            candidates = logos[:1]
    if len(candidates) != 1:
        raise ValueError('ยืนยัน URL ภาพจากหน้าแหล่งไม่ได้ หรือพบหลายภาพ กรุณาระบุ URL ไฟล์หรือ alt ให้เจาะจง')
    return page, approved(candidates[0])


def to_srgb_rgba(original):
    """แปลงเป็นสีจอ sRGB แบบ RGBA และไม่พกใบกำกับสี (ICC) ติดไป
    18 ธ.ค. 2569: ภาพ CMYK ของ Wikimedia (FOGRA39) ถูก convert ตรง ๆ แล้วใบกำกับ CMYK ติดไปกับ PNG สี RGB
    เครื่องมือดูภาพของนักทำรูป 2.4C เห็นเป็นสีเนกาทีฟ ไม่ใช้ภาพคนหลัก งานลงพักงาน (ข่าว 4ccba151aa0133)"""
    from PIL import Image
    icc = original.info.get('icc_profile')
    image = None
    if icc and original.mode in ('CMYK', 'RGB', 'RGBA', 'L'):
        try:
            from PIL import ImageCms
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            dst = ImageCms.createProfile('sRGB')
            out_mode = 'RGBA' if original.mode == 'RGBA' else 'RGB'
            image = ImageCms.profileToProfile(original, src, dst, outputMode=out_mode)
        except Exception:
            image = None  # ใบกำกับเสียหรือไม่ตรงชนิดภาพ: แปลงแบบปกติแทน
    if image is None:
        image = original
    image = image.convert('RGBA')
    image.info.pop('icc_profile', None)
    return image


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
        with Image.open(io.BytesIO(raw), formats=('PNG', 'JPEG', 'WEBP', 'GIF', 'BMP')) as original:
            w, h = original.size
            if min(w, h) < 24 or w*h > 40_000_000:
                raise ValueError('ขนาดภาพต้นทางอยู่นอกช่วงที่รับได้')
            original.thumbnail((1600, 1600))
            image = to_srgb_rgba(original)
            while True:
                image.save(output, 'PNG')  # ไม่มี icc_profile ใน image.info แล้ว จึงไม่ฝังใบกำกับสี
                if output.stat().st_size <= PNG_LIMIT:
                    break
                image.thumbnail(tuple(max(1, int(v*0.8)) for v in image.size))
        with Image.open(output) as check:
            check.load()
            dims = '%dx%d' % check.size
    if output.read_bytes()[:8] != bytes.fromhex('89504e470d0a1a0a') or output.stat().st_size > PNG_LIMIT:
        raise ValueError('ตรวจ PNG หลังแปลงไม่ผ่าน')
    return dims


IMAGE_MAX = 6  # เท่ากับ DIG_MAX ของ w5_desk.py (กล่อง 2.2) · 14 ธ.ค. 2569 เดิม 4


def fetch(item):
    """(page, file URL, bytes, mime) of one image · file_url: 2.2C has downloaded this very file once (17 ธ.ค. 2569)"""
    tried = item.get('file_url'), item.get('file_page')
    if all(isinstance(v, str) and v for v in tried):
        try:
            return tried[1], *raster(*read_public(tried[0], 'image/*', FILE_LIMIT, referer=tried[1]))
        except Exception:  # noqa: BLE001 - ลิงก์ไฟล์หมดอายุหรือมาไม่ครบ (IncompleteRead ฯลฯ): หาจากหน้าใหม่เหมือนเดิม
            pass
    page, url = select_image(item)
    return page, *raster(*read_public(url, 'image/*', FILE_LIMIT, referer=page))


def attempt(item):
    """fetch for a thread: the exception comes back as a value"""
    try:
        if not isinstance(item, dict):
            return None
        if not item.get('caption'):
            raise ValueError('ขาดคำอธิบาย')
        return fetch(item)
    except Exception as e:
        return e


def package(m, out, staging):
    story = m['story_id']
    if not isinstance(story, str) or (not story or story in ('.','..') or story[-1] in '. ' or
            any(ord(c) < 32 or c in '<>:"/\\|?*' for c in story) or
            story.split('.')[0].upper() in {'CON','PRN','AUX','NUL', *(f'COM{i}' for i in range(1,10)), *(f'LPT{i}' for i in range(1,10))}) or len(story) > 100:
        raise ValueError('รหัสข่าวไม่ถูกต้อง')
    brief = m['brief']
    if not isinstance(brief, str) or story not in brief:
        raise ValueError('บรีฟไม่มีรหัสข่าวตรงกับรายการ')
    images = m.get('images')
    images = images[:IMAGE_MAX] if isinstance(images, list) else []
    folder = staging / story
    folder.mkdir()
    failures = [str(v) for v in m.get('missing', [])]
    descriptions = []
    hashes = set()
    with ThreadPoolExecutor(IMAGE_MAX) as pool:  # 17 ธ.ค. 2569: โหลดพร้อมกันทุกภาพ (เดิมทีละภาพ)
        fetched = list(pool.map(attempt, images))
    for n, (item, got) in enumerate(zip(images, fetched), 1):
        if not isinstance(item, dict):
            failures.append(f'รายการที่ {n} ไม่ใช่ข้อมูลภาพ')
            continue
        target = folder / f'reference-{n:02}.png'
        try:
            if isinstance(got, Exception):
                raise got
            page, url, raw, mime = got
            digest = hashlib.sha256(raw).hexdigest()
            if digest in hashes:
                raise ValueError('ภาพซ้ำ')
            dims = convert_png(raw, target)
            hashes.add(digest)
            credit = item.get('credit') or f'เผยแพร่บน {urlsplit(page).hostname}'
            descriptions.append(f'## {target.name}\n{item["caption"]}\n\nเครดิต {credit}\n\nหน้าแหล่ง {page}\n\nไฟล์ภาพ {url}\n\n{dims} px · {target.stat().st_size:,} bytes · SHA-256 ต้นทาง {digest}')
        except Exception as e:
            # An optional external asset must never discard a valid editorial brief.
            target.unlink(missing_ok=True)
            failures.append(f'{item.get("page_url", "")} {item.get("image_url", "")} — {e}')
    if not descriptions:
        descriptions.append('ไม่มีภาพอ้างอิงที่ยืนยันได้ ให้สร้างปกเชิงแนวคิดจากบรีฟเดิม ห้ามใช้ภาพที่โหลดไม่สำเร็จ')
    (folder / (story + '.md')).write_text(brief, encoding='utf-8')
    one_line = next((line.strip() for line in brief.splitlines()
                     if 'one-line news sentence' in line.casefold()), '')
    notes = '\n\n'.join(filter(None, [one_line, f'# ภาพอ้างอิง {story}', *descriptions]))
    if failures:
        notes += '\n\n## รายการที่ยังขาด\n' + '\n'.join('- ' + v for v in failures)
    (folder/'คำอธิบายภาพ.md').write_text(notes, encoding='utf-8')
    shutil.move(str(folder), free_folder(out, story))


def free_folder(out, story):
    """a folder not there yet: shutil.move would put a second set of the same story inside the first"""
    k, dest = 1, out/'ภาพอ้างอิง'/story
    while dest.exists():
        k += 1
        dest = out/'ภาพอ้างอิง'/f'{story}-{k}'
    return dest


def joined(out, note, now=None):
    """17 ธ.ค. 2569 (สาย C · คุณBig "แตกงานรายการละงาน"): the box gets one answer per picture from 2.2C; join_images keeps
    them in the box's Note until the story is whole, then it is downloaded and sent as one, as before the split"""
    import join_images
    got = join_images.gather(Path('in'), note, now)
    for name, text in got.held:
        (out/'พักงาน'/(name+'.md')).write_text(text, encoding='utf-8')
    for doc in got.ready:
        try:
            if doc['images']:
                with tempfile.TemporaryDirectory(dir='.') as tmp:
                    package(doc, out, Path(tmp))
            else:  # ไม่เจอภาพจริงเลยสักรายการ: 2.4 วาดภาพแนวคิด
                folder = free_folder(out, doc['story_id'])
                folder.mkdir()
                for name, text in join_images.concept_files(doc).items():
                    (folder/name).write_text(text, encoding='utf-8')
        except (ValueError, OSError, KeyError, TypeError) as e:
            (out/'พักงาน'/(doc['story_id']+'.md')).write_text(f"# พักงาน {doc['story_id']}\n\n{e}\n\n{doc['brief']}", encoding='utf-8')
    got.save()  # ท้ายสุด: ล้มก่อนถึงตรงนี้ ของที่รอยังอยู่ครบใน Note


SUB_JOB_LINE = re.compile(r'^\*\*งานย่อย:\*\* \d+/\d+ · ชุด [0-9a-f]{12}', re.M)


def split_job(path):
    """the list came from one item of a split brief (2.1C ใส่บรรทัดงานย่อยไว้ในบรีฟ)"""
    try:
        doc = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return False
    return isinstance(doc, dict) and bool(SUB_JOB_LINE.search(str(doc.get('brief') or '')))


def main():
    out = Path('out')
    for name in ('พักงาน','ภาพอ้างอิง'):
        (out/name).mkdir(parents=True, exist_ok=True)
    ports = json.loads(Path('ports.json').read_text(encoding='utf-8-sig')) if Path('ports.json').is_file() else {}
    notes = [Path(n['file']) for n in (ports.get('notes') or {}).values() if n.get('editable')]
    if len(notes) == 1:
        return joined(out, notes[0])
    files = [p for p in Path('in').rglob('*.json') if not p.name.startswith('_')]
    try:
        if any(split_job(p) for p in files):
            # งานแตกต้องรวมด้วย Note ไม่อย่างนั้นข่าวเดียวได้หลายชุดไป 2.4C (CC 17 ธ.ค.)
            raise ValueError(f'งานแตกต้องรวมที่ Note แต่กล่องนี้มี Note แบบโปรแกรมอ่าน+แก้ได้ {len(notes)} ใบ (ต้องมี 1 ใบ)')
        if len(files) != 1 or files[0].stat().st_size > 300_000:
            raise ValueError('ต้องมีรายการภาพ JSON หนึ่งไฟล์ต่อข่าว')
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            package(json.loads(files[0].read_text(encoding='utf-8-sig')), out, Path(tmp))
    except (ValueError, OSError, KeyError, TypeError) as e:
        label = files[0].stem if len(files)==1 else 'image-request'
        (out/'พักงาน'/(label+'.md')).write_text(f'# พักงาน {label}\n\n{e}\n', encoding='utf-8')


if __name__ == '__main__':
    main()
