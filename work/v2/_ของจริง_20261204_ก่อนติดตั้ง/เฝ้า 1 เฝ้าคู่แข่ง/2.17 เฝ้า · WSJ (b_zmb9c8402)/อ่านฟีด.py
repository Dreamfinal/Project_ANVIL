# -*- coding: utf-8 -*-
"""อ่านฟีดข่าว (RSS 2.0 / Atom / RDF) หรือหน้า HTML หนึ่งครั้ง แล้วพิมพ์ผลเป็น JSON (UTF-8)

ใช้แทนสคริปต์ PowerShell เดิมของผู้เฝ้าเว็บคู่แข่ง ใช้แต่ไลบรารีมาตรฐานของ Python
อ่านอย่างเดียว ไม่เขียนไฟล์ใด ๆ ยกเว้นเมื่อสั่ง --save

ตัวอย่าง:
  python -X utf8 เครื่องมือ/อ่านฟีด.py https://feeds.bbci.co.uk/news/business/rss.xml --strip at_medium,at_campaign
  python -X utf8 เครื่องมือ/อ่านฟีด.py https://www.kitco.com/news --html --next-query newsLandingPage
  python -X utf8 เครื่องมือ/อ่านฟีด.py URL --html --save งานชั่วคราว/หน้า.html

ผลลัพธ์ (JSON):
  url, final_url, http_status (null ถ้าไม่ได้รับ response), content_type, error, failure_layer
  โหมดฟีด: feed_type, channel_title, count, items[]
    items[]: title, link, link_clean, guid, categories[], published_raw, published_iso,
             published_bkk, has_timezone, updated_raw, description_text, article_id, article_id12
  โหมด --html: json_ld[] (ทุกบล็อก application/ld+json ที่ parse ได้), has_next_data,
             next_query (ค่า state.data ของ query ที่ queryKey[0] ตรงกับ --next-query)
"""
import argparse
import datetime as dt
import email.utils
import hashlib
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BKK = dt.timezone(dt.timedelta(hours=7))
UA = "Mozilla/5.0 (compatible; news-watch-reader/1.0)"


def out(obj):
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=1))


def fetch(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return {
                "http_status": r.status,
                "final_url": r.geturl(),
                "content_type": r.headers.get("Content-Type", ""),
                "retry_after": r.headers.get("Retry-After"),
                "body": body,
                "error": None,
                "failure_layer": None,
            }
    except urllib.error.HTTPError as e:
        return {
            "http_status": e.code,
            "final_url": url,
            "content_type": e.headers.get("Content-Type", "") if e.headers else "",
            "retry_after": e.headers.get("Retry-After") if e.headers else None,
            "body": b"",
            "error": "http_%s" % e.code,
            "failure_layer": "source",
        }
    except Exception as e:  # เครือข่าย/DNS/socket/timeout — ไม่มี HTTP response จากต้นทาง
        return {
            "http_status": None,
            "final_url": url,
            "content_type": "",
            "retry_after": None,
            "body": b"",
            "error": "%s: %s" % (type(e).__name__, e),
            "failure_layer": "environment",
        }


def decode(body, content_type):
    m = re.search(r"charset=([\w-]+)", content_type or "", re.I)
    for enc in ([m.group(1)] if m else []) + ["utf-8", "latin-1"]:
        try:
            return body.decode(enc)
        except Exception:
            continue
    return body.decode("utf-8", "replace")


def local(tag):
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def child_text(el, *names):
    for c in el:
        if local(c.tag) in names:
            t = "".join(c.itertext()).strip()
            if t:
                return t
            if c.get("href"):
                return c.get("href").strip()
    return None


def children_text(el, *names):
    res = []
    for c in el:
        if local(c.tag) in names:
            t = "".join(c.itertext()).strip() or (c.get("term") or "").strip()
            if t:
                res.append(t)
    return res


def parse_time(raw):
    """คืน (iso, iso_bkk, has_timezone) ไม่เดาเขตเวลา"""
    if not raw:
        return None, None, None
    s = raw.strip()
    d = None
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:
        d = None
    if d is None:
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None, None, None
    # parsedate_to_datetime คืน naive เมื่อสตริงไม่มีเขตเวลา หรือมี -0000
    tz_in_text = bool(re.search(r"([+-]\d{2}:?\d{2}|\bGMT\b|\bUTC\b|\bUT\b|Z$|\b[ECMP][SD]T\b)", s))
    if d.tzinfo is None or not tz_in_text:
        return d.replace(tzinfo=None).isoformat(), None, False
    return d.isoformat(), d.astimezone(BKK).isoformat(), True


def clean_link(link, strip):
    if not link:
        return link
    link = html.unescape(link.strip())
    if not strip:
        return link
    p = urllib.parse.urlsplit(link)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True) if k not in strip]
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), p.fragment))


def strip_html(s, limit=800):
    if not s:
        return None
    s = re.sub(r"<[^>]+>", " ", html.unescape(s))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit] if s else None


def parse_feed(text, strip):
    head = text[:4000]
    if re.search(r"<!DOCTYPE|<!ENTITY", head, re.I):
        raise ValueError("feed_has_dtd: ปฏิเสธ DTD/ENTITY (เทียบ DtdProcessing=Prohibit)")
    root = ET.fromstring(text.encode("utf-8"))
    rt = local(root.tag)
    if rt == "rss":
        ch = next((c for c in root if local(c.tag) == "channel"), None)
        if ch is None:
            raise ValueError("schema_changed: ไม่พบ rss/channel")
        nodes = [c for c in ch if local(c.tag) == "item"]
        ftype, title = "rss2", child_text(ch, "title")
    elif rt == "feed":
        nodes = [c for c in root if local(c.tag) == "entry"]
        ftype, title = "atom", child_text(root, "title")
    elif rt == "RDF":
        nodes = [c for c in root if local(c.tag) == "item"]
        ch = next((c for c in root if local(c.tag) == "channel"), None)
        ftype, title = "rdf", child_text(ch, "title") if ch is not None else None
    else:
        raise ValueError("schema_changed: root <%s> ไม่ใช่ RSS/Atom/RDF" % rt)
    items = []
    for n in nodes:
        link = child_text(n, "link")
        if ftype == "atom":
            alt = [c for c in n if local(c.tag) == "link" and c.get("rel", "alternate") == "alternate"]
            if alt:
                link = alt[0].get("href")
        pub_raw = child_text(n, "pubDate", "published", "date", "issued")
        upd_raw = child_text(n, "updated", "modified")
        iso, bkk, has_tz = parse_time(pub_raw)
        lc = clean_link(link, strip)
        aid = hashlib.sha256(lc.encode("utf-8")).hexdigest() if lc else None
        items.append({
            "title": html.unescape(child_text(n, "title") or "").strip() or None,
            "link": link,
            "link_clean": lc,
            "guid": child_text(n, "guid", "id"),
            "categories": children_text(n, "category", "subject"),
            "creator": child_text(n, "creator", "author"),
            "published_raw": pub_raw,
            "published_iso": iso,
            "published_bkk": bkk,
            "has_timezone": has_tz,
            "updated_raw": upd_raw,
            "description_text": strip_html(child_text(n, "description", "summary", "encoded", "content")),
            "article_id": aid,
            "article_id12": aid[:12] if aid else None,
        })
    return ftype, title, items


def find_queries(obj):
    try:
        return obj["props"]["pageProps"]["dehydratedState"]["queries"]
    except Exception:
        return None


def parse_html(text, next_query):
    res = {"json_ld": [], "has_next_data": False, "next_query": None, "next_query_matches": None}
    for m in re.finditer(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', text, re.S | re.I):
        try:
            res["json_ld"].append(json.loads(m.group(1).strip()))
        except Exception:
            res["json_ld"].append({"_parse_error": True})
    m = re.search(r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>', text, re.S | re.I)
    if m:
        res["has_next_data"] = True
        if next_query:
            data = json.loads(m.group(1))
            qs = find_queries(data)
            if qs is None:
                res["next_query"] = "schema_changed: ไม่พบ props.pageProps.dehydratedState.queries"
            else:
                hits = [q for q in qs if isinstance(q.get("queryKey"), list) and q["queryKey"] and q["queryKey"][0] == next_query]
                res["next_query_matches"] = len(hits)
                if len(hits) == 1:
                    res["next_query"] = (hits[0].get("state") or {}).get("data")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--strip", default="", help="ชื่อ query tracking ที่โปรไฟล์ยืนยันให้ตัด คั่นด้วย ,")
    ap.add_argument("--html", action="store_true", help="อ่านเป็นหน้า HTML (JSON-LD / __NEXT_DATA__)")
    ap.add_argument("--next-query", default=None, help="queryKey[0] ที่ต้องการจาก __NEXT_DATA__")
    ap.add_argument("--save", default=None, help="บันทึกเนื้อหาดิบลงไฟล์นี้ (ใช้ชั่วคราว ไม่ใช่ถาดส่ง)")
    ap.add_argument("--timeout", type=int, default=30)
    a = ap.parse_args()
    strip = {s.strip() for s in a.strip.split(",") if s.strip()}

    r = fetch(a.url, a.timeout)
    result = {k: r[k] for k in ("http_status", "final_url", "content_type", "retry_after", "error", "failure_layer")}
    result = {"url": a.url, "checked_at": dt.datetime.now(BKK).isoformat(), **result}
    if r["error"]:
        out(result)
        return
    text = decode(r["body"], r["content_type"])
    if a.save:
        with open(a.save, "w", encoding="utf-8") as f:
            f.write(text)
        result["saved_to"] = a.save
    try:
        if a.html:
            result.update(parse_html(text, a.next_query))
        else:
            if re.match(r"\s*<!doctype html|\s*<html", text[:500], re.I):
                raise ValueError("not_xml: ได้หน้า HTML แทนฟีด ห้าม parse เป็นชุดข่าว")
            ftype, title, items = parse_feed(text, strip)
            result.update({"feed_type": ftype, "channel_title": title, "count": len(items), "items": items})
    except Exception as e:
        result["error"] = "%s" % e
        result["failure_layer"] = "parse"
    out(result)


if __name__ == "__main__":
    main()
