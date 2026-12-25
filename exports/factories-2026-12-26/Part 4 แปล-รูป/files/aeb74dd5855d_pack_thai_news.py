"""Package one Thai article for ANVIL's news intake, preserving its relative image paths."""
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urlsplit

IN = Path("in")
OUT = Path("out")
HEADER = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", re.S)
FIELD = re.compile(r"^([\w-]+):[ \t]*(.*)$", re.M)
REQUIRED = "country language title category subcat slug excerpt date time tags source author cover cover_alt cover_caption impact verdict".split()


def scalar(value):
    return value.strip().strip("\"'").strip()


def image_paths(body, cover):
    refs = [cover]
    # Inline Markdown images, reference-style images and HTML image elements.
    refs.extend(a or b for a, b in re.findall(r'!\[[^\]]*\]\(\s*(?:<([^>]+)>|([^\s)]+))', body))
    definitions = {k.casefold(): a or b for k, a, b in re.findall(
        r'^ {0,3}\[([^\]]+)\]:\s*(?:<([^>]+)>|(\S+))', body, re.M)}
    for alt, label in re.findall(r'!\[([^\]]*)\](?:\[([^\]]*)\])?(?![\[(])', body):
        key = (label or alt).casefold()
        if key in definitions:
            refs.append(definitions[key])
    refs.extend(re.findall(r"""<img\b[^>]*?\bsrc\s*=\s*["']([^"']+)["']""", body, re.I))
    return refs


def main():
    articles = []
    for path in sorted(IN.rglob("*.md")):
        content = path.read_text(encoding="utf-8-sig")
        header = HEADER.match(content)
        if not header:
            continue
        fields = dict(FIELD.findall(header[1]))
        if scalar(fields.get("language", "")).lower() == "th":
            if scalar(fields.get("country", "")).lower() != "thailand":
                raise ValueError(f"ตรวจ country ของข่าวภาษาไทยใน {path.name}")
            articles.append((path, content, header, fields))
    if not articles:
        print("ไม่มีข่าวไทยสำหรับช่องข่าวสูตร1")
        return
    if len(articles) != 1:
        raise ValueError("ต้องมีข่าวไทยหนึ่งเรื่องต่อชิ้นงาน")
    path, content, header, fields = articles[0]
    missing = [key for key in REQUIRED if key not in fields]
    if missing:
        raise ValueError("ขาดช่อง " + ", ".join(missing))
    slug = scalar(fields["slug"])
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("ตรวจ slug")
    date = scalar(fields["date"])
    raw_time = scalar(fields["time"])
    stamp = re.fullmatch(r"(?:(\d{4})[:-](\d{2})[:-](\d{2})[T :])?([01]\d|2[0-3]):([0-5]\d)(?::[0-5]\d)?", raw_time)
    if not stamp or (stamp[1] and "-".join(stamp.groups()[:3]) != date):
        raise ValueError(f"ตรวจ date และ time ใน {path.name}")
    front = re.sub(r"^time:.*$", f'time: "{stamp[4]}:{stamp[5]}"', header[0], flags=re.M)
    body = content[header.end():]
    images = {}
    for ref in image_paths(body, scalar(fields["cover"])):
        url = urlsplit(ref)
        rel = Path(unquote(url.path))
        if url.scheme or url.netloc or rel.is_absolute() or ".." in rel.parts or rel.suffix.lower() != ".webp":
            raise ValueError(f"รูปต้องเป็น WebP ในชุดงาน: {ref}")
        image = path.parent / rel
        if not image.is_file() or not image.resolve().is_relative_to(path.parent.resolve()):
            raise ValueError(f"ไม่พบรูปในชุดงาน: {ref}")
        images[rel] = image
    ports = [p for p in OUT.iterdir() if p.is_dir()] if OUT.exists() else []
    if len(ports) > 1:
        raise ValueError("ตรวจการตั้งค่าพอร์ตส่งของกล่องจัดชุดข่าว")
    destination = ports[0] if ports else OUT / "output"
    destination.mkdir(parents=True, exist_ok=True)
    for rel, image in images.items():
        target = destination / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(image, target)
    (destination / f"{slug}.md").write_text(front + body, encoding="utf-8")


if __name__ == "__main__":
    main()
