"""ANVIL Formula 1, image handoff. The input is the new artwork from station 14."""
import re
import shutil
import tempfile
from pathlib import Path

from PIL import Image
from wcb_export_webp import export_webp
from wcb_resize_reframe import render


def finish():
    inputs = Path('in')
    sources = list(inputs.rglob('*.png'))
    if len(sources) != 1:
        raise ValueError('ต้องมีภาพข่าวต้นฉบับ PNG จากสถานี 14 หนึ่งไฟล์')
    source = sources[0]
    story = source.stem
    if len(story) > 100 or not re.fullmatch(r'[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)+', story):
        raise ValueError('ชื่อ PNG ต้องเป็นรหัสข่าว')
    with Image.open(source) as check:
        if check.format != 'PNG' or min(check.size) < 256 or check.width*check.height > 40_000_000:
            raise ValueError('ต้นฉบับภาพข่าวมีรูปแบบหรือขนาดไม่ตรงเกณฑ์')
        check.verify()
    canvas = (1024, 576)
    with tempfile.TemporaryDirectory(dir='.') as temp:
        temporary = Path(temp)
        folder = temporary / story
        folder.mkdir()
        resized = temporary / 'resized.png'
        render(source, resized, canvas)
        target = folder / (story + '.webp')
        result = export_webp(resized, target, canvas=canvas, quality=85, max_bytes=200*1024)
        with Image.open(target) as check:
            check.load()
        metadata = next(inputs.rglob('ข้อมูลภาพ.md'), None)
        info = metadata.read_text(encoding='utf-8-sig') + '\n\n' if metadata else ''
        info += f'รหัสข่าว {story}\n\nภาพประกอบสร้างโดยสถานี 14 · WebP 1024×576 · {result["bytes"]:,} ไบต์\n'
        (folder/'ข้อมูลภาพ.md').write_text(info, encoding='utf-8')
        dest = Path('out/รูป')
        dest.mkdir(parents=True, exist_ok=True)
        shutil.move(str(folder), dest/story)


if __name__ == '__main__':
    finish()
