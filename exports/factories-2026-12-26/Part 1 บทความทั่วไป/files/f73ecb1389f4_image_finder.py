"""ช่วยนักเจาะภาพ (02-NX) หาและดาวน์โหลดภาพจากหน้าเว็บ · เพิ่ม 2026-12-17 (คุณBig เลือกทาง ข) · รอบแก้ 1 ตาม CC

    python -X utf8 เครื่องมือ/image_finder.py list "<URL หน้าเว็บ>" [--max 40]
        อ่านหน้าเว็บหนึ่งครั้ง แล้วพิมพ์ JSON รายการภาพในหน้า: url, alt, caption (ข้อความใต้ภาพ), width, height, from
        (img / srcset / data-src / og:image / ลิงก์ไปไฟล์ภาพ) และ likely_decor (ชื่อไฟล์หรือขนาดบอกว่าน่าจะเป็นโลโก้ ไอคอน หรือปุ่ม)
    python -X utf8 เครื่องมือ/image_finder.py get "<URL ภาพ>" "<พาธที่จะบันทึก>" [--page "<URL หน้าเว็บ>"]
        ดาวน์โหลดภาพหนึ่งไฟล์ ตรวจว่าเป็นภาพจริง และนามสกุลของพาธตรงกับชนิดภาพ แล้วพิมพ์ JSON
        saved, bytes, sha256, format, width, height
        ภาพ webp gif bmp tiff ให้ตั้งพาธเป็น .png แล้วโปรแกรมแปลงเป็น png ให้ (converted_from บอกชนิดเดิม · gif ที่ขยับได้
        ใช้ภาพแรก) เพิ่ม 2026-12-17 ทาง ข ของคุณBig: QC โหมดซิ่งแนบให้ AI ดูได้เฉพาะ png และ jpg
    ใส่ URL และพาธในเครื่องหมายคำพูดเสมอ (URL มักมี & หรือ ? ที่ shell ตีความเอง)

ทั้งสองคำสั่งใช้ User-Agent ที่บอกตรง ๆ ว่าเป็นโปรแกรม ขอหน้าละหนึ่งครั้ง ไม่ลองซ้ำ ไม่หลบการบล็อก
(ห้ามปลอม User-Agent ตามคู่มือ) · `--page` ส่ง Referer เป็นหน้าที่ภาพนั้นอยู่ ซึ่งเป็นสิ่งที่เบราว์เซอร์ส่งตามปกติ
ถูกบล็อก (401/403/429 หรือหน้าขอยืนยันว่าเป็นคน) = status "blocked" · ผิดพลาดอื่น = status "error"
exit code 0 เสมอเมื่อพิมพ์ JSON ได้ (AI อ่านช่อง status เอง) · exit 2 เฉพาะเมื่อสั่งผิดรูปแบบ
รับเฉพาะ http/https · จำกัดขนาดทั้งก่อนและหลังขยายไฟล์บีบอัด · จำกัดเวลา (กรณีแย่สุดราว 105 วินาทีต่อคำสั่ง)
ไม่เขียนไฟล์ใดนอกจากพาธที่สั่งใน get และไม่เขียนทับไฟล์ที่มีอยู่แล้ว
"""
from __future__ import annotations

import hashlib
import html.parser
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

UA = "ANVIL-image-finder/1.0 (article research team; reads each page or image once)"
PAGE_TIMEOUT = 20
IMAGE_TIMEOUT = 30
TOTAL_SECONDS = 45  # เพดานเวลาอ่านเนื้อของหนึ่งคำขอ · กรณีแย่สุดรวมเวลาเชื่อมต่อและรอคำตอบราว 105 วินาทีต่อคำสั่ง
MAX_PAGE = 5_000_000
MAX_IMAGE = 15_000_000
CHUNK = 65_536
DEFAULT_MAX = 40
# คำในชื่อไฟล์ (ตัดนามสกุลแล้ว) ที่บอกว่าน่าจะเป็นโลโก้หรือส่วนของหน้า · จับทั้งคำ · ไม่มีคำที่ภาพเทรดใช้บ่อย
# (share, close, flag, arrow เช่น market-share, bull-flag) เพื่อไม่ให้ภาพเนื้อหาถูกมองเป็นโลโก้
DECOR = re.compile(r"(?<![a-z])(logo|logos|icon|icons|sprite|avatar|favicon|badge|emoji|button|btn|spacer|pixel|tracking"
                   r"|placeholder|loader|spinner|search|menu|social|banner-ad)(?![a-z])", re.I)
WP_SIZE = re.compile(r"-\d{2,5}x\d{2,5}(?=\.\w+$)")
IMAGE_LINK = re.compile(r"\.(png|jpe?g|gif|webp|bmp|tiff?|svg)(\?|#|$)", re.I)
SRCSET_SPLIT = re.compile(r",\s+(?=\S)")
BLOCK_CODES = {401, 403, 429}
# วลีของหน้ากั้น (ดูเฉพาะชื่อหน้า หรือหน้าสั้นที่ไม่มีภาพ) · ไม่ใช้คำ captcha เดี่ยว ๆ เพราะหน้าปกติมักโหลด reCAPTCHA ไว้ในหัวหน้า
BLOCK_WORDS = ("verify you are human", "are you a robot", "complete the captcha", "just a moment", "attention required",
               "access denied", "request blocked", "ddos protection")
SHORT_PAGE = 20_000
# ชนิดภาพจากไบต์ต้น ๆ ของไฟล์ → นามสกุลที่ยอมรับ (ตรงกับ revision_guard.IMAGE_EXTENSIONS)
MAGIC = [
    (b"\x89PNG\r\n\x1a\n", "png", {".png"}),
    (b"\xff\xd8\xff", "jpeg", {".jpg", ".jpeg"}),
    (b"GIF87a", "gif", {".gif"}),
    (b"GIF89a", "gif", {".gif"}),
    (b"BM", "bmp", {".bmp"}),
    (b"II*\x00", "tiff", {".tif", ".tiff"}),
    (b"MM\x00*", "tiff", {".tif", ".tiff"}),
]
TO_PNG = {"webp", "gif", "bmp", "tiff"}  # QC โหมดซิ่งดูภาพเหล่านี้ไม่ได้ (ANVIL แนบให้ AI เฉพาะ png/jpg): แปลงเป็น png


def out(data: dict) -> int:
    print(json.dumps(data, ensure_ascii=False, indent=1))
    return 0


def sniff(data: bytes) -> tuple[str, set[str]] | None:
    """ชนิดภาพจากเนื้อไฟล์ ไม่เชื่อ Content-Type หรือนามสกุลใน URL"""
    for magic, name, exts in MAGIC:
        if data.startswith(magic):
            return name, exts
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", {".webp"}
    head = data[:600].lstrip().lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in head):
        return "svg", {".svg"}
    return None


def decode_body(data: bytes, encoding: str | None, limit: int) -> bytes:
    """ขยาย gzip/deflate โดยไม่เกิน limit ไบต์ (กันไฟล์ที่ขยายแล้วใหญ่ผิดปกติ)"""
    encoding = (encoding or "").lower()
    if encoding not in ("gzip", "x-gzip", "deflate"):
        return data
    wbits = 16 + zlib.MAX_WBITS if "gzip" in encoding else zlib.MAX_WBITS
    try:
        unpack = zlib.decompressobj(wbits)
        body = unpack.decompress(data, limit + 1)
    except zlib.error:
        unpack = zlib.decompressobj(-zlib.MAX_WBITS)
        body = unpack.decompress(data, limit + 1)
    if len(body) > limit or unpack.unconsumed_tail:
        raise ValueError(f"ไฟล์ใหญ่เกิน {limit // 1_000_000} MB หลังขยาย")
    return body


def fetch(url: str, limit: int, timeout: int, referer: str | None = None) -> tuple[int, bytes, dict, str]:
    """(สถานะ HTTP, เนื้อ, หัว, URL สุดท้ายหลัง redirect) · ขอครั้งเดียว ไม่ลองซ้ำ · เกินขนาดหรือเวลา = ValueError/TimeoutError"""
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        raise ValueError("รับเฉพาะ URL แบบ http หรือ https")
    headers = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate"}
    if referer:
        headers["Referer"] = referer
    request = urllib.request.Request(url, headers=headers)
    start = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if urllib.parse.urlparse(response.geturl()).scheme not in ("http", "https"):
                raise ValueError("ถูกส่งต่อไป URL ที่ไม่ใช่ http/https")
            parts, size = [], 0
            while True:
                piece = response.read(CHUNK)
                if not piece:
                    break
                parts.append(piece)
                size += len(piece)
                if size > limit:
                    raise ValueError(f"ไฟล์ใหญ่เกิน {limit // 1_000_000} MB")
                if time.monotonic() - start > TOTAL_SECONDS:
                    raise TimeoutError(f"ใช้เวลาเกิน {TOTAL_SECONDS} วินาที")
            status, final = response.status, response.geturl()
            head = {k.lower(): v for k, v in response.headers.items()}
    except urllib.error.HTTPError as error:
        return error.code, b"", {}, url
    return status, decode_body(b"".join(parts), head.get("content-encoding"), limit), head, final


def text_of(data: bytes, head: dict) -> str:
    match = re.search(r"charset=([\w-]+)", head.get("content-type", ""), re.I)
    for name in ([match.group(1)] if match else []) + ["utf-8", "cp874", "latin-1"]:
        try:
            return data.decode(name)
        except (LookupError, UnicodeDecodeError):
            continue
    return data.decode("utf-8", "replace")


def biggest_from_srcset(value: str) -> str | None:
    best, best_size = None, -1.0
    for part in SRCSET_SPLIT.split(value.strip()):
        bits = part.strip().rstrip(",").split()
        if not bits:
            continue
        size = 0.0
        if len(bits) > 1:
            match = re.match(r"([\d.]+)([wx])", bits[1])
            if match:
                size = float(match.group(1)) * (1 if match.group(2) == "w" else 1000)
        if size > best_size:
            best, best_size = bits[0], size
    return best


def number(value: str | None) -> int | None:
    match = re.match(r"\s*(\d+)", value or "")
    return int(match.group(1)) if match else None


class Collector(html.parser.HTMLParser):
    """เก็บภาพจาก <img>, <source srcset>, og:image/twitter:image, และ <a href=ไฟล์ภาพ> พร้อมข้อความใต้ภาพใน <figure>"""

    def __init__(self, base: str):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.base_seen = False
        self.items: list[dict] = []
        self.figures: list[list[int]] = []  # ดัชนีของภาพในแต่ละ <figure> ที่ยังเปิดอยู่
        self.caption: list[str] | None = None

    def add(self, url: str | None, source: str, alt: str = "", width=None, height=None):
        if not url or url.strip().startswith("data:"):
            return
        url = urllib.parse.urljoin(self.base, url.strip())
        if not url.startswith(("http://", "https://")):
            return
        self.items.append({"url": url, "alt": alt.strip(), "caption": "", "width": width, "height": height,
                           "from": source})
        for figure in self.figures:
            figure.append(len(self.items) - 1)

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "base" and a.get("href") and not self.base_seen:
            self.base, self.base_seen = urllib.parse.urljoin(self.base, a["href"]), True
        elif tag == "figure":
            self.figures.append([])
        elif tag == "figcaption" and self.figures:
            self.caption = []
        elif tag == "img":
            width, height = number(a.get("width")), number(a.get("height"))
            lazy = a.get("data-src") or a.get("data-lazy-src") or a.get("data-original") or a.get("data-url")
            srcset = a.get("srcset") or a.get("data-srcset")
            if srcset:
                self.add(biggest_from_srcset(srcset), "srcset", a.get("alt", ""), width, height)
            elif lazy:
                self.add(lazy, "data-src", a.get("alt", ""), width, height)
            else:
                self.add(a.get("src"), "img", a.get("alt", ""), width, height)
        elif tag == "source" and (a.get("srcset") or a.get("data-srcset")):
            self.add(biggest_from_srcset(a.get("srcset") or a.get("data-srcset")), "srcset")
        elif tag == "meta" and (a.get("property") or a.get("name") or "").lower() in ("og:image", "twitter:image"):
            self.add(a.get("content"), "og:image")
        elif tag == "a" and IMAGE_LINK.search(a.get("href", "")):
            self.add(a.get("href"), "link")

    def handle_endtag(self, tag):
        if tag == "figcaption" and self.caption is not None and self.figures:
            text = re.sub(r"\s+", " ", "".join(self.caption)).strip()
            for index in self.figures[-1]:
                if not self.items[index]["caption"]:  # figure ชั้นในใส่ไว้แล้ว ไม่เขียนทับ
                    self.items[index]["caption"] = text[:300]
            self.caption = None
        elif tag == "figure" and self.figures:
            self.figures.pop()

    def handle_data(self, data):
        if self.caption is not None:
            self.caption.append(data)


def stem(url: str) -> str:
    name = urllib.parse.unquote(urllib.parse.urlparse(url).path.rsplit("/", 1)[-1])
    return name.rsplit(".", 1)[0] if "." in name else name


def images_in(page_html: str, base: str, limit: int = DEFAULT_MAX) -> list[dict]:
    collector = Collector(base)
    try:
        collector.feed(page_html)
        collector.close()
    except Exception:  # หน้าที่ HTML พังยังได้ภาพที่เก็บไว้ก่อนพัง
        pass
    seen, result = {}, []
    for item in collector.items:
        if item["width"] is not None and item["height"] is not None and item["width"] <= 2 and item["height"] <= 2:
            continue  # พิกเซลติดตาม
        # ภาพเดียวกันหลายขนาด (เช่น WordPress a-300x200.jpg กับ a.jpg) นับเป็นภาพเดียว เก็บตัวที่ไม่มีขนาดต่อท้าย
        key = WP_SIZE.sub("", item["url"].split("?", 1)[0]) if WP_SIZE.search(item["url"].split("?", 1)[0]) else item["url"]
        if key in seen:
            kept = seen[key]
            if WP_SIZE.search(kept["url"]) and not WP_SIZE.search(item["url"]):
                kept.update(url=item["url"])
            kept["alt"] = kept["alt"] or item["alt"]
            kept["caption"] = kept["caption"] or item["caption"]
            continue
        small = (item["width"] or 999) < 80 or (item["height"] or 999) < 80
        item["likely_decor"] = bool(DECOR.search(stem(item["url"]))) or small
        seen[key] = item
        result.append(item)
    # ภาพเนื้อหาขึ้นก่อน ภาพปก (og:image) ถัดมา โลโก้หรือภาพเล็กไว้ท้าย · ในกลุ่มเดียวกันคงลำดับเดิมในหน้า
    result.sort(key=lambda item: (item["likely_decor"], item["from"] == "og:image"))
    return result[:limit]


def blocked_page(status: int, text: str) -> bool:
    """หน้ากั้น = HTTP 401/403/429 หรือชื่อหน้าเป็นวลีขอยืนยัน หรือหน้าสั้นไม่มีภาพที่มีวลีขอยืนยัน · ไม่ดูสคริปต์ในหัวหน้า"""
    if status in BLOCK_CODES:
        return True
    title = re.search(r"<title[^>]*>(.*?)</title>", text[:SHORT_PAGE], re.I | re.S)
    if title and any(word in title.group(1).lower() for word in BLOCK_WORDS):
        return True
    lower = text.lower()
    return len(text) < SHORT_PAGE and "<img" not in lower and any(word in lower for word in BLOCK_WORDS)


def cmd_list(url: str, limit: int) -> int:
    try:
        status, data, head, final = fetch(url, MAX_PAGE, PAGE_TIMEOUT)
    except Exception as error:  # หมดเวลา DNS SSL ใหญ่เกิน หรือไม่ใช่ http
        return out({"page": url, "status": "error", "images": [], "note": f"{type(error).__name__}: {error}"[:300]})
    text = text_of(data, head) if data else ""
    if blocked_page(status, text):
        return out({"page": url, "status": "blocked", "images": [],
                    "note": f"HTTP {status} หรือหน้าขอยืนยันว่าเป็นคน · ห้ามหลบ ให้หาแหล่งอื่น และจดใน Note เว็บเข้าไม่ได้ตามคู่มือ"})
    if status >= 400:
        return out({"page": url, "status": "error", "images": [], "note": f"HTTP {status}"})
    found = images_in(text, final, limit)
    note = ("ไม่พบภาพใน HTML ของหน้า (หน้าอาจสร้างภาพด้วยสคริปต์ หรือเป็นกราฟโต้ตอบ) ให้หาแหล่งอื่น"
            if not found else "likely_decor = true คือน่าจะเป็นโลโก้ ไอคอน หรือภาพเล็ก มักไม่ใช่ภาพเนื้อหา")
    result = {"page": url, "status": "ok", "count": len(found), "images": found, "note": note}
    if final != url:
        result["final_url"] = final
    return out(result)


def cmd_get(url: str, target: str, page: str | None) -> int:
    path = Path(target)
    if path.exists():
        return out({"status": "error", "note": f"มีไฟล์ {target} อยู่แล้ว ไม่เขียนทับ ให้ใช้ชื่ออื่น"})
    try:
        status, data, head, _ = fetch(url, MAX_IMAGE, IMAGE_TIMEOUT, referer=page)
    except Exception as error:
        return out({"status": "error", "url": url, "note": f"{type(error).__name__}: {error}"[:300]})
    if status in BLOCK_CODES:
        return out({"status": "blocked", "url": url, "note": f"HTTP {status} · ห้ามหลบ ให้หาภาพอื่น"})
    if status >= 400 or not data:
        return out({"status": "error", "url": url, "note": f"HTTP {status} ไม่ได้ไฟล์"})
    kind = sniff(data)
    if kind is None:
        sample = text_of(data[:3000], head)
        why = "ได้หน้าเว็บแทนไฟล์ภาพ (มักเป็นหน้าบล็อกหรือหน้าล็อกอิน)" if "<html" in sample.lower() else "ไม่ใช่ไฟล์ภาพ"
        return out({"status": "blocked" if blocked_page(status, sample) else "error", "url": url, "note": why})
    name, exts = kind
    converted = None
    if name in TO_PNG:
        exts = {".png"}
    if path.suffix.lower() not in exts:
        why = f" (ภาพ {name} ต้องบันทึกเป็น .png โปรแกรมแปลงให้)" if name in TO_PNG else ""
        return out({"status": "error", "url": url, "format": name,
                    "note": f"ไฟล์จริงเป็น {name} แต่พาธใช้นามสกุล {path.suffix or '(ไม่มี)'} ให้สั่งใหม่ด้วยนามสกุล {sorted(exts)[0]}{why}"})
    width = height = None
    if name != "svg":
        try:
            from PIL import Image
            with Image.open(io.BytesIO(data)) as image:
                width, height = image.size
                if name in TO_PNG:  # first frame of an animated gif/webp · keeps transparency
                    frames = getattr(image, "n_frames", 1)
                    image.seek(0)
                    keep = image.convert("RGBA" if image.mode in ("P", "PA", "LA", "RGBA", "La") or "transparency" in image.info else "RGB")
                    buffer = io.BytesIO()
                    keep.save(buffer, format="PNG", optimize=True)
                    if len(buffer.getvalue()) > MAX_IMAGE:
                        return out({"status": "error", "url": url, "note": "แปลงเป็น png แล้วใหญ่เกินเพดาน ให้หาภาพอื่น"})
                    converted = {"from": name, "frames": frames}
                    data, name = buffer.getvalue(), "png"
        except ImportError:
            return out({"status": "error", "url": url, "note": "เครื่องนี้ไม่มี Pillow (python -m pip install pillow) จึงตรวจหรือแปลงภาพไม่ได้"})
        except Exception as error:
            return out({"status": "error", "url": url, "note": f"เปิดภาพไม่ได้: {error}"[:300]})
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "xb") as handle:  # x = ไม่เขียนทับ แม้มีไฟล์เกิดขึ้นระหว่างดาวน์โหลด
            handle.write(data)
    except FileExistsError:
        return out({"status": "error", "note": f"มีไฟล์ {target} อยู่แล้ว ไม่เขียนทับ ให้ใช้ชื่ออื่น"})
    except OSError as error:
        return out({"status": "error", "url": url, "note": f"บันทึกไฟล์ไม่ได้: {error}"[:300]})
    result = {"status": "ok", "saved": str(path), "url": url, "bytes": len(data),
              "sha256": hashlib.sha256(data).hexdigest(), "format": name, "width": width, "height": height}
    if converted:
        result["converted_from"] = converted["from"]
        result["note"] = f"แปลงจาก {converted['from']} เป็น png แล้ว" + (
            f" (ภาพขยับได้ {converted['frames']} เฟรม ใช้เฟรมแรก)" if converted["frames"] > 1 else "")
    if name == "svg":
        result["note"] = ("ภาพ svg เบลอด้วย Pillow ไม่ได้ และ QC ตรวจภาพ svg ไม่ได้ ให้หาภาพ png/jpg แทน "
                          "ใช้ svg เฉพาะเมื่อไม่มีภาพอื่นและไม่มีสิ่งที่ต้องเบลอ")
    return out(result)


USAGE = ('ใช้: image_finder.py list "<URL หน้าเว็บ>" [--max N]\n'
         '    image_finder.py get "<URL ภาพ>" "<พาธที่จะบันทึก>" [--page "<URL หน้าเว็บ>"]')


def main(argv: list[str]) -> int:
    args = list(argv)
    try:
        if len(args) >= 2 and args[0] == "list":
            limit = DEFAULT_MAX
            if "--max" in args:
                at = args.index("--max")
                limit = max(1, min(200, int(args[at + 1])))
                del args[at:at + 2]
            if len(args) == 2:
                return cmd_list(args[1], limit)
        if len(args) >= 3 and args[0] == "get":
            page = None
            if "--page" in args:
                at = args.index("--page")
                page = args[at + 1]
                del args[at:at + 2]
            if len(args) == 3:
                return cmd_get(args[1], args[2], page)
    except (ValueError, IndexError):
        pass
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
