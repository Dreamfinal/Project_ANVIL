"""4.3 ประกอบ: ตัดแหล่งอ้างอิงที่เป็นสำนักข่าวออกก่อนขึ้นเว็บ ทุกภาษา (คุณTop 17 ธ.ค. 2569) · เดิม/w5_desk_1.py (ตัวที่กล่อง 4.3 ใช้จริง) → w5_desk.py
ทดสอบ: python ประกอบ.py --ลอง = ใช้กับทุกไฟล์ที่ขึ้นเว็บไปแล้ว (อ่านอย่างเดียว)"""
import re, sys
from pathlib import Path
H = Path(__file__).resolve().parent; b = (H / "เดิม/w5_desk_1.py").read_bytes().decode("utf-8"); crlf = "\r\n" in b; t = b.replace("\r\n", "\n")
NEW = '''# 17 Dec 2026 (คุณTop: ชื่อ Reuters กับลิงก์ Straits Times หลุดขึ้นเว็บ "ต้องแก้ที่จุดไหน เพื่อไม่ให้ครั้งหน้ามันหลุดอีก"): the last program every
# edition of every story passes before the web. Of 159 Thai pages 18 named an outlet, all 18 in the list of sources at the
# end. The program takes those lines out; a story about an outlet itself (NYT and Google) keeps its name in the text.
OUTLETS = """straitstimes.com ryt9.com infoquest.co.th channelnewsasia.com theguardian.com cnbc.com yahoo.com bbc.co.uk bbc.com coindesk.com kitco.com
thedailyupside.com reuters.com bloomberg.com apnews.com afp.com ft.com wsj.com nytimes.com washingtonpost.com cnn.com nikkei.com scmp.com xinhuanet.com
marketwatch.com barrons.com fortune.com forbes.com axios.com politico.com theinformation.com businessinsider.com investing.com marketscreener.com kiplinger.com
oilprice.com cointelegraph.com theblock.co yna.co.kr interfax.ru kommersant.ru tass.com sbs.co.kr newsis.com indianexpress.com business-standard.com
economictimes.indiatimes.com thecitizen.co.tz tf1info.fr washingtonexaminer.com euronews.com aa.com.tr detik.com rthk.hk baochinhphu.vn nationthailand.com
bangkokpost.com thestandard.co prachachat.net thansettakij.com kaohoon.com efinancethai.com""".split()
OUTLET_NAME = re.compile(r"Reuters|รอยเตอร์|로이터|Рейтер|रॉयटर्स|رويترز|Associated Press|\\bAFP\\b|Bloomberg News|Straits Times|Channel ?News ?Asia|\\bCNBC\\b|\\bBBC\\b|Yahoo Finance|CoinDesk|อินโฟเควสท์|InfoQuest", re.I)
WEB_LINK = re.compile(r"\\[([^\\]\\n]*)\\]\\((https?://[^)\\s]+)\\)")


def from_outlet(url: str) -> bool:
    host = re.sub(r"^https?://([^/:?#]+).*", r"\\1", url.strip(), flags=re.S).lower()
    return any(host == d or host.endswith("." + d) for d in OUTLETS)


def no_outlets(body: str) -> tuple[str, list[str]]:
    """(the article, the lines taken out): a list line that links to an outlet, or names one as the source of its link, goes
    whole · a link to an outlet inside a sentence leaves its words · a section left with nothing loses its heading"""
    out, gone = [], []
    for part in re.split(r"(?m)^(?=#{2,3} )", body):
        keep, cut = [], 0
        for line in part.split("\\n"):
            links = WEB_LINK.findall(line)
            bare = [u for u in re.findall(r"https?://[^\\s)\\]>]+", line) if from_outlet(u)]
            if re.match(r"\\s*(?:[-*•]|\\d+[.)])\\s", line) and (bare or any(OUTLET_NAME.search(words) for words, _ in links)):
                gone.append(line.strip()); cut += 1
                continue
            if bare:
                gone.append(line.strip()[:200])
                line = WEB_LINK.sub(lambda m: m.group(1) if from_outlet(m.group(2)) else m.group(0), line)
                line = re.sub(r"<?https?://[^\\s)\\]>]+>?", lambda m: "" if from_outlet(m.group(0).strip("<>")) else m.group(0), line)
            keep.append(line)
        if cut and part.startswith("#") and not any(x.strip() for x in keep[1:]):
            continue
        out.append("\\n".join(keep))
    return "".join(x if x.endswith("\\n") or i == len(out) - 1 else x + "\\n" for i, x in enumerate(out)).rstrip("\\n") + "\\n", gone


def pack(root: Path, ins: dict, outs: dict) -> None:'''
for a, c in (("def pack(root: Path, ins: dict, outs: dict) -> None:", NEW),
             ('        slug = f.get("slug", "")\n        pic = webps[0].read_bytes()\n', '        rest, taken = no_outlets(rest)\n        for x in taken:\n            print(f"ตัดแหล่งที่เป็นสำนักข่าว ({ed}): {x[:160]}")\n        slug = f.get("slug", "")\n        pic = webps[0].read_bytes()\n')):
    assert t.count(a) == 1, (t.count(a), a[:60]); t = t.replace(a, c)
compile(t, "w5", "exec"); (H / "w5_desk.py").write_bytes((t.replace("\n", "\r\n") if crlf else t).encode("utf-8")); print("ประกอบแล้ว")
if "--ลอง" in sys.argv:
    sys.path[:0] = [str(H), str(H.parents[1] / "ไล่หาข่าวหาย_v2_17ธค")]
    import importlib.util
    from lib import DB, blob, files, uniq
    sp = importlib.util.spec_from_file_location("w5", H / "w5_desk.py"); W5 = importlib.util.module_from_spec(sp); sp.loader.exec_module(W5)
    (H / "web_check_formula1.py").write_text(blob("9ba3436b26edaeacd71ff6ef5e6d8649ca1785745108811184b24e5eb298f656"), encoding="utf-8")
    import web_check_formula1 as W
    n = hit = same = 0
    for p in uniq(DB[6], "post_news", "out"):
        for k, v in files(p, r"--.*\.md$").items():
            v = v.replace("\r\n", "\n"); f, body = W.front(v); new, gone = W5.no_outlets(body); n += 1
            if not gone: same += new.strip() == body.strip(); continue
            hit += 1; rules = {**W.NEWS, "fixed": {}, "empty_country": False}; a, z = (W.problems(rules, f, x, {f["cover"]})[0] for x in (body, new))
            left = [u for u in re.findall(r"https?://[^\s)\]]+", new) if W5.from_outlet(u)]
            if len(z) > len(a) or left: print("!!", k, z, left)
            print(k[:60], "· ตัด", len(gone), "· ยาว", len(body), "→", len(new), "|", gone[0][:110])
    print("ไฟล์", n, "· ตัด", hit, "ไฟล์ · ที่ไม่ต้องตัดเหมือนเดิม", same, "จาก", n - hit)
