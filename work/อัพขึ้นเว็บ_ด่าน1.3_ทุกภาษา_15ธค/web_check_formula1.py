"""โรงงานอัพขึ้นเว็บ · ตรวจไฟล์ก่อนยิง (owner 25 Nov 2026: "ท่อขึ้นเว็บ … ให้ทำเป็นโรงงานใหม่แยกขึ้นมาเลย … โรงงานอื่นๆจะ
ต่อมาที่โรงงานนี้และอัพขึ้นเว็บ ตามท่อต่างๆให้").

One script for every lane; the box's way-in port says the lane ("รับไฟล์ · ข่าว": a Python box is not told its id). What a factory sends in is the website's own file: one .md in the
web team's template (front matter between --- lines, then the body) and the .webp pictures it names (cover and
pictures in the body), in one piece. This box only checks; it changes nothing. Ready → "พร้อมยิง" (the same files),
not ready → "ไฟล์ไม่ครบ" with เหตุที่พัก.txt saying every missing or wrong field at once.

A lane with no template yet holds everything with that reason (its team adds the rules here first).
"""
import json
import re
import shutil
from datetime import date
from pathlib import Path

# the web team's register of news categories (settings.json → categories, owner 25 Nov 2026 evening): one category,
# one subcat that is its child · tags are optional (an empty [] is fine)
NEWS_TREE = {"central-bank": ["boe", "boj", "bot", "central-banks", "ecb", "fed", "fed-chair", "fomc", "interest-rate", "pboc", "rba"], "economic-data": ["consumer-confidence", "cpi", "gdp", "inflation", "non-farm", "pce", "pmi", "retail-sales", "trade-balance", "unemployment"], "economy": ["china-economy", "emerging-markets", "europe-economy", "global-economy", "india-economy", "japan-economy", "recession", "thailand-economy", "us-debt", "us-economy"], "forex": ["aud", "cad", "chf", "cny", "currency-war", "eur", "forex-market", "fx-intervention", "gbp", "inr", "jpy", "krw", "nzd", "reserves", "sgd", "thb", "usd"], "commodity": ["agriculture", "copper", "energy", "gold", "natural-gas", "oil", "opec", "silver"], "stock-market": ["china-stocks", "dow-jones", "europe-stocks", "hang-seng", "india-stocks", "indices", "japan-stocks", "nasdaq", "set-index", "sp500", "thai-stocks-news", "us-stocks"], "stocks": ["ai", "banking-stocks", "dividend", "earnings", "energy-stocks", "ev", "ipo", "mna", "semiconductor", "tech-stocks"], "crypto": ["altcoin", "bitcoin", "crypto", "crypto-regulation", "defi", "ethereum", "solana", "usdt", "xrp"], "investment": ["bond", "etf", "forex-cfd", "funds", "investing"], "geopolitics": ["international", "trade-war", "us", "war"], "people": ["cathie-wood", "elon-musk", "jamie-dimon", "jensen-huang", "larry-fink", "michael-saylor", "ray-dalio", "sam-altman", "trump", "warren-buffett"]}
NEWS = {
    "keys": ["country", "language", "title", "category", "subcat", "slug", "excerpt", "date", "time", "tags", "source",
             "author", "cover", "cover_alt", "cover_caption", "impact", "verdict"],
    "lists": ["tags", "impact"],
    "may_be_empty": ["tags"],
    "fixed": {"country": "thailand", "language": "th"},
    "tree": NEWS_TREE,
}
# บทความทั่วไป: the front matter "Part 2 บทความทั่วไป" 08 ทีมประกอบ makes (owner 25 Nov 2026 evening: "template
# บทความทั่วไป … ใส่ตัว 01 แล้วเริ่มงานได้เลย") · articles come in many languages, so country and language are not fixed ·
# category and subcat of articles are not in the news register and may be blank there, so they are not asked for yet
ARTICLE = {
    "keys": ["title", "country", "language", "slug", "excerpt", "date", "tags", "cover", "cover_alt"],
    "lists": ["tags"],
    "may_be_empty": ["tags"],
    "fixed": {},
}
# lane → its rules (None = no template yet)
LANES = {
    "ข่าว": NEWS,
    "บทความทั่วไป": ARTICLE,
    "รีวิวโบรกเกอร์ฟอเรค": None,
    "รีวิวโบรกเกอร์หุ้น": None,
    "รีวิวโบรกเกอร์คริปโต": None,
    "บทความวิเคราะห์": None,
}
# The 21 open editions of โรงงานเฝ้าคู่แข่ง (เฝ้า 5 แปลข่าว, box 2.3 ทีมประกอบ): its news comes in by 1.1ง.
# The edition is the file's name before "--" (gl--<slug>.md; a slug never has two hyphens together), not the stamp
# "(เฝ้าคู่แข่ง) " in the title: คุณTop shut the stamp's valve on 15 Dec 2026, and every edition but th was held here.
WATCH_EDITIONS = {
    "th": ("th", "thailand"),
    "gl": ("en", "global"),
    "kr": ("ko", "south-korea"),
    "tr": ("tr", "turkiye"),
    "bd": ("bn", "bangladesh"),
    "br": ("pt", "brazil"),
    "ph": ("fil", "philippines"),
    "my": ("ms", "malaysia"),
    "ru": ("ru", "russia"),
    "co": ("es", "colombia"),
    "mx": ("es", "mexico"),
    "in": ("hi", "india"),
    "eg": ("ar", "egypt"),
    "pk": ("ur", "pakistan"),
    "sa": ("ar", "saudi-arabia"),
    "ng": ("en", "nigeria"),
    "ae": ("ar", "united-arab-emirates"),
    "za": ("en", "south-africa"),
    "ar": ("es", "argentina"),
    "ke": ("en", "kenya"),
    "sg": ("en", "singapore"),
}

SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PICTURE = re.compile(r"!\[([^\]]*)\]\(\s*([^\s)]+)(?:\s+\"[^\"]*\")?\s*\)")


def front(text):
    """the front matter of a web .md as {key: text or [items]}, and the body after it"""
    m = re.match(r"^﻿?---\r?\n(.*?)\r?\n---\r?\n(.*)$", text, re.S)
    if not m:
        raise ValueError("ไฟล์ต้องขึ้นต้นด้วยส่วนหัวระหว่างบรรทัด --- สองบรรทัด")
    fields = {}
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        k, sep, v = line.partition(":")
        if not sep:
            raise ValueError(f"ส่วนหัวบรรทัด «{line[:60]}» ไม่ใช่รูปแบบ ชื่อ: ค่า")
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            # items may be quoted ("1,723" keeps its comma) or plain (the template's [asset:xauusd, asset:dxy])
            v = [a or b.strip() for a, b in re.findall(r'\s*(?:"((?:[^"\\]|\\.)*)"|([^,]+))\s*(?:,|$)', v[1:-1]) if (a or b).strip()]
        else:
            v = v.strip("\"'")
        fields[k.strip()] = v
    return fields, m.group(2)


def problems(rules, fields, body, have):
    bad = []
    for k in rules["keys"]:
        v = fields.get(k)
        if k in rules["lists"]:
            if not isinstance(v, list):
                bad.append(f"{k}: ต้องเป็นรายการในวงเล็บ [ ]")
            elif not v and k not in rules.get("may_be_empty", []):
                bad.append(f"{k}: ต้องมีอย่างน้อย 1 อย่าง")
        elif k == "country" and rules.get("empty_country") and v == "":
            continue
        elif not isinstance(v, str) or not v.strip():
            bad.append(f"{k}: ว่าง")
        elif "<<" in v:
            bad.append(f"{k}: ยังเป็นข้อความตัวอย่างของแม่แบบ ({v[:40]})")
    for k, want in rules["fixed"].items():
        if fields.get(k) and fields[k] != want:
            bad.append(f"{k}: ต้องเป็น {want} (ได้ {fields[k]})")
    tree, cat, sub = rules.get("tree"), fields.get("category"), fields.get("subcat")
    if tree and isinstance(cat, str) and cat and cat not in tree:
        bad.append(f"category: {cat} ไม่อยู่ในทะเบียนหมวดของเว็บ ({', '.join(tree)})")
    elif tree and isinstance(sub, str) and sub and sub not in tree.get(cat, []):
        bad.append(f"subcat: {sub} ไม่ใช่หมวดย่อยของ {cat} ({', '.join(tree.get(cat, []))})")
    if isinstance(fields.get("slug"), str) and fields["slug"] and not SLUG.match(fields["slug"]):
        bad.append("slug: ต้องเป็นภาษาอังกฤษตัวเล็กหรือตัวเลข คั่นด้วยขีดกลาง")
    if isinstance(fields.get("date"), str) and fields["date"]:
        try:
            date.fromisoformat(fields["date"])
        except ValueError:
            bad.append("date: ต้องเป็น YYYY-MM-DD")
    if isinstance(fields.get("time"), str) and fields["time"] and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", fields["time"]):
        bad.append("time: ต้องเป็น HH:MM")
    pictures = [fields["cover"]] if isinstance(fields.get("cover"), str) and fields["cover"] else []
    pictures += [src for _, src in PICTURE.findall(body)]
    for name in pictures:
        if not name.lower().endswith(".webp"):
            bad.append(f"รูป {name}: ต้องเป็นไฟล์ .webp")
        elif name not in have:
            bad.append(f"รูป {name}: ไม่มีไฟล์นี้มาในชิ้นงาน")
    if not body.strip():
        bad.append("เนื้อหา: ว่าง")
    return bad, pictures


def run(root):
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    (port, folder), = ports["inputs"].items()
    lane = port.split("·")[-1].strip()
    src = root / folder
    # one folder per port = one piece: ANVIL counts each loose file in a port as a piece of its own (25 Nov 2026
    # evening, the first live news came out of here as 3 pieces)
    out_ok = root / ports["outputs"]["พร้อมยิง"] / "ชิ้นงาน"
    out_bad = root / ports["outputs"]["ไฟล์ไม่ครบ"] / "ชิ้นงาน"
    files = [p for p in src.rglob("*") if p.is_file() and not p.name.startswith("_")]
    rules = LANES.get(lane)
    mds = [p for p in files if p.suffix.lower() == ".md"]
    try:
        if rules is None:
            raise ValueError(f"ช่อง {lane} ยังไม่มีแบบไฟล์ · ทีมที่จะต่อช่องนี้ ใส่กติกาของแม่แบบไว้ใน web_check.py ก่อน")
        if len(mds) != 1:
            raise ValueError(f"ต้องมีไฟล์ .md หนึ่งไฟล์ (ได้ {len(mds)})")
        fields, body = front(mds[0].read_text(encoding="utf-8-sig"))
        if lane == "ข่าว":
            edition, separator, _ = mds[0].stem.partition("--")
            if separator:
                pair = WATCH_EDITIONS.get(edition)
                if pair is None or (fields.get("language"), fields.get("country")) != pair:
                    raise ValueError(f"ภาษาและประเทศไม่ตรงกับทะเบียนทีมแปลสำหรับฉบับ {edition}")
                rules = {**rules, "fixed": {}, "empty_country": pair[1] == ""}
        bad, pictures = problems(rules, fields, body, {p.name for p in files})
        if bad:
            raise ValueError("\n".join(bad))
    except ValueError as e:
        out_bad.mkdir(parents=True, exist_ok=True)
        for p in files:
            shutil.copy2(p, out_bad / p.name)
        (out_bad / "เหตุที่พัก.txt").write_text(f"ช่อง {lane}\n{e}\n", encoding="utf-8")
        print("HOLD")
        return
    out_ok.mkdir(parents=True, exist_ok=True)
    # every file of the piece goes on (an article places its pictures with <!-- IMAGE n --> marks, not links)
    for p in files:
        shutil.copy2(p, out_ok / p.name)
    (out_ok / "_ช่อง.json").write_text(json.dumps({"lane": lane}, ensure_ascii=False), encoding="utf-8")
    print("READY")


def src_file(files, name):
    return next(p for p in files if p.name == name)


if __name__ == "__main__":
    run(Path.cwd())
