"""สร้างสคริปต์กล่องของแต่ละเว็บจากแม่แบบ/ → กล่อง/<เว็บ>/ · ของที่ต่างกันต่อเว็บอยู่ที่นี่ที่เดียว (แก้ที่นี่แล้วรันใหม่ อย่าแก้ใน กล่อง/)"""
from pathlib import Path

H = Path(__file__).resolve().parent
RSS = '''

def items(page):
    """the items of an RSS 2.0 feed · raises ValueError when it is not one"""
    try:
        root = ET.fromstring(page.encode("utf-8"))
    except ET.ParseError as e:
        raise ValueError(f"ไม่ใช่ฟีด XML ที่อ่านได้ ({e})") from None
    out = []
    for it in root.iter("item"):
        link, title = (it.findtext("link") or "").strip(), text(it.findtext("title"))
        if link.startswith("https://") and title:
            d, t = when(it.findtext("pubDate"))
            cats = [text(c.text) for c in it.findall("category") if text(c.text)]
            out.append({"url": link, "title": title, "หมวด": ", ".join(cats[:3]), "day": d, "เวลา": t})
    return out'''
KITCO = '''

def items(page):
    """Kitco has no feed: links /news/article/<YYYY-MM-DD>/<slug> · the date is in the link, no time · the title is the
    longest text of the links to the same article (a picture link has none)"""
    best = {}
    for m in re.finditer(r'<a\\b[^>]*href="(/news/article/(\\d{4}-\\d{2}-\\d{2})/[^"#?]+)"[^>]*>(.*?)</a>', page, re.S):
        best[m.group(1)] = max(best.get(m.group(1), (m.group(2), "")), (m.group(2), text(m.group(3))), key=lambda x: len(x[1]))
    return [{"url": "https://www.kitco.com" + p, "title": t, "หมวด": "", "day": date.fromisoformat(d), "เวลา": ""} for p, (d, t) in best.items() if t]'''
COINDESK = '''

def items(page):
    """CoinDesk's feed refuses programs but its pages open: links /<หมวด>/<YYYY>/<MM>/<DD>/<slug> · the date is in the
    link, no time · the title is the longest text of the links to the same article"""
    best = {}
    for m in re.finditer(r'<a\\b[^>]*href="(/([a-z-]+)/(\\d{4})/(\\d{2})/(\\d{2})/[^"#?]+)"[^>]*>(.*?)</a>', page, re.S):
        was = best.get(m.group(1), ("", None, ""))
        t = text(m.group(6))
        best[m.group(1)] = (m.group(2), date(*map(int, m.group(3, 4, 5))), t if len(t) > len(was[2]) else was[2])
    return [{"url": "https://www.coindesk.com" + p, "title": t, "หมวด": c, "day": d, "เวลา": ""} for p, (c, d, t) in best.items() if t]'''
YAHOO = '''

def items(page):
    """Yahoo Finance has no feed: the page carries its data as <script type="application/json"> blocks whose "body" is JSON
    again · a story = a dict with a title and contentAttributes (time, link), and whether it is for members"""
    out = []

    def walk(x):
        if isinstance(x, list):
            for i in x:
                walk(i)
        elif isinstance(x, dict):
            c = x.get("contentAttributes")
            if isinstance(c, dict) and x.get("title") and c.get("canonicalUrl"):
                d, t = when(c.get("pubDate"))
                link = str(c["canonicalUrl"])
                out.append({"url": link, "title": text(x["title"]), "หมวด": "", "day": d, "เวลา": t,
                            "ข้าม": not link.startswith("https://finance.yahoo.com/") or bool(x.get("isPremiumNews")) or bool(x.get("isLiveBlog"))})
            for v in x.values():
                walk(v)

    for s in re.findall(r'<script type="application/json"[^>]*>(.*?)</script>', page, re.S):
        try:
            d = json.loads(s)
            walk(json.loads(d["body"]) if isinstance(d, dict) and isinstance(d.get("body"), str) else d)
        except ValueError:
            continue
    return out'''
NOISE = r"Sign up\b|Subscribe\b|Advertisement$|Copyright ©|©\s*\d{4}|Join our\b|Download the\b|Follow us\b|Read more:?$|Read also:?$|Join us\b|Top image credit:|Listen to .{0,60} on BBC Sounds|BBC InDepth is the home|Tips on stories\?|Join [\d,]+\+ readers|This story was originally featured on|Follow .{0,60} on X\b"
PROMO = r"More on this topic$|Must Read$|Most Read from\b|Related:?$|Recommended reading|What to read next"

S = {  # slug: ชื่อ, แหล่งรายชื่อ (อธิบาย), หน้าที่เปิด {ลิงก์: หมวด}, ลิงก์ที่ไม่ใช่ข่าวปกติ, ตัวอ่านรายชื่อ, โดเมน, ROOT, DROP, NOISE เพิ่ม, END
    "bbc": ("BBC", "ฟีดทางการ: ธุรกิจ หน้าหนึ่ง โลก", {"https://feeds.bbci.co.uk/news/business/rss.xml": "ธุรกิจ", "https://feeds.bbci.co.uk/news/rss.xml": "หน้าหนึ่ง",
             "https://feeds.bbci.co.uk/news/world/rss.xml": "โลก"}, r"/(?:videos|av|sounds|live|sport|iplayer|newsround)/", RSS,
            {"bbc.co.uk", "bbc.com"}, 'a.get("data-block") in ("text", "subheadline", "list", "table", "unorderedList", "orderedList")', 'False', r"|Follow BBC\b|Get our .*newsletter", ""),
    "cna": ("CNA", "ฟีดทางการ: ธุรกิจ ล่าสุด เอเชีย โลก", {"https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6936": "ธุรกิจ",
             "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml": "ล่าสุด",
             "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6511": "เอเชีย",
             "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6311": "โลก"},
            r"/(?:watch|listen|podcasts?|sport)/|//(?!www\.)", RSS, {"channelnewsasia.com"}, '"text-long" in a.get("class", "").split()', '"in-article-games" in a.get("class", "").split()', "", ""),
    "cnbc": ("CNBC", "ฟีดทางการ: การเงิน ข่าวเด่น", {"https://www.cnbc.com/id/10000664/device/rss/rss.html": "การเงิน",
              "https://www.cnbc.com/id/100003114/device/rss/rss.html": "ข่าวเด่น"}, r"/(?:video|pro|select|investingclub)/", RSS, {"cnbc.com"},
             'a.get("data-module") == "ArticleBody"',
             'bool(re.search(r"InlineVideo|InlineImage|PlaceHolder|RelatedContent|googlePreferred|cnbcNewsStory|MobileAdhesion|endMark|RelatedQuotes", a.get("class", "") + a.get("data-module", "")))', "", ""),
    "coindesk": ("CoinDesk", "หน้าแรกและหน้าหมวด markets (ฟีดกันโปรแกรม หน้าเว็บเปิดได้)", {"https://www.coindesk.com/": "หน้าแรก", "https://www.coindesk.com/markets": "ตลาด"},
                 r"/(?:press-release|sponsored-content|video|podcasts|newsletters)/", COINDESK, {"coindesk.com"},
                 '"document-body" in a.get("class", "").split() and "text-subtle" not in a.get("class", "").split()',
                 'tag == "article"', "", r"Disclosure & Pol"),  # <article> = ข่าวถัดไปที่หน้าเว็บต่อท้ายให้
    "dailyupside": ("Daily Upside", "ฟีดทางการ", {"https://www.thedailyupside.com/feed/": "ล่าสุด"}, r"/(?:podcasts?|events?)/", RSS, {"thedailyupside.com"},
                    '"tdu-post-content" in a.get("class", "").split()', 'bool(re.search(r"subscribe|related|author", a.get("class", "")))', "", ""),
    "guardian": ("Guardian", "ฟีดทางการ: ธุรกิจ โลก เทคโนโลยี สหรัฐ เงิน",
                 {"https://www.theguardian.com/business/rss": "ธุรกิจ", "https://www.theguardian.com/world/rss": "โลก", "https://www.theguardian.com/technology/rss": "เทคโนโลยี",
                  "https://www.theguardian.com/us-news/rss": "สหรัฐ", "https://www.theguardian.com/money/rss": "เงิน"},
                 r"/(?:live|video|audio|gallery|podcasts?|sport|football|ng-interactive)/", RSS,
                 {"theguardian.com"}, '"article-body-commercial-selector" in a.get("class", "").split()', 'tag == "gu-island"', "", ""),
    "kitco": ("Kitco", "หน้ารวมข่าว (ไม่มีฟีด)", {"https://www.kitco.com/news": "รวม"}, r"/(?:video|podcast)/", KITCO, {"kitco.com"},
              '"articleBodyStyles" in a.get("class", "")', 'False', "", r"See live precious metals prices"),
    "straitstimes": ("Straits Times", "ฟีดทางการ: ธุรกิจ เอเชีย โลก", {"https://www.straitstimes.com/news/business/rss.xml": "ธุรกิจ",
                      "https://www.straitstimes.com/news/asia/rss.xml": "เอเชีย", "https://www.straitstimes.com/news/world/rss.xml": "โลก"},
                     r"/(?:multimedia|videos?|podcasts?|sport)/", RSS,
                     {"straitstimes.com"}, '"storyline-wrapper" in a.get("class", "").split()', 'a.get("data-testid") == "more-on-this-topic-test-id"', "", ""),
    "yahoo": ("Yahoo Finance", "หน้ารวมข่าวล่าสุด (ไม่มีฟีด)", {"https://finance.yahoo.com/topic/latest-news/": "ล่าสุด", "https://finance.yahoo.com/news/": "ข่าว"},
              r"/(?:video|videos|live|quote)/", YAHOO, {"finance.yahoo.com"}, 'a.get("data-testid") == "article-body"',
              'bool(re.search(r"(?:^|[\\s_-])ad(?:$|[\\s_-])|promo|recommend", a.get("class", "") + " " + a.get("data-testid", "")))', "", ""),
}


def build():
    out = {}
    for slug, (name, src, pages, not_news, items, hosts, root, drop, noise, end) in S.items():
        note = f"ข่าว {name} ที่ส่งในรายการแล้ว"
        lst = f"PAGES = {pages!r}\nNOT_NEWS = r\"{not_news}\"\n{items}\n"
        art = (f"HOSTS = {sorted(hosts)!r}\nROOT = lambda tag, a: {root}  # noqa: E731\nDROP = lambda tag, a: {drop}  # noqa: E731\n"
               f"NOISE = r\"{NOISE}{noise}\"\nPROMO = r\"{PROMO}\"\nEND = r\"{end}\"")
        d = H / "กล่อง" / slug
        d.mkdir(parents=True, exist_ok=True)
        for tpl, site in (("ดูรายชื่อ.py", lst), ("ทำใบข่าว.py", art)):
            t = (H / "แม่แบบ" / tpl).read_text(encoding="utf-8")
            for k, v in (("{SOURCE}", src), ("{NOTE}", note), ("{SLUG}", slug), ("#{SITE}#", site.rstrip("\n"))):
                t = t.replace(k, v)
            # {NAME} is filled where the template wants the text itself; inside f-strings it stays the variable
            t = t.replace('SLUG, NAME = "' + slug + '", "{NAME}"', f'SLUG, NAME = "{slug}", "{name}"').replace('"""ดูรายชื่อข่าว {NAME}', f'"""ดูรายชื่อข่าว {name}').replace('"""ทำใบข่าว {NAME}', f'"""ทำใบข่าว {name}')
            compile(t, tpl, "exec")
            (d / f"{tpl[:-3]} {name}.py").write_text(t, encoding="utf-8", newline="\n")
        out[slug] = {"name": name, "note": note}
    return out


if __name__ == "__main__":
    for s, x in build().items():
        print(s, x["name"])
