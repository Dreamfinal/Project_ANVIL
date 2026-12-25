"""แผนแก้ลำต้น 5 ขั้น 0: ลองดึงหน้าที่เคยหลุดใน 42 ใบซ้ำ ด้วยตัวดึงตัวเดียวกับที่ฝังในกติกาลำต้น (ไม่เรียก AI · ไม่แตะแล็บ)

แบบ ก = เหมือนในกล่อง: ดึงทุกหน้าของใบเดียวกันพร้อมกัน งบ 80 วินาที
แบบ ข = ทีละหน้า ไม่มีงบรวม (ตัวดึงให้เวลาเอง 120 วินาทีต่อครั้ง)
ไม่ลองหลบการกันบอตของเว็บ (ไม่เปลี่ยนวิธีต่อเว็บ) · ใช้ตัวดึงเดิมเท่านั้น
ผล → ../ผล/ลองดึงซ้ำ.out.txt
"""
import base64, json, re, sys, threading, time, types, zlib, tempfile, os
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
SET = H.parent / "ชุดคนเขียน"
RULES = H.parents[1] / "เฝ้า3_ลำต้น_6ธค" / "ใหม่" / "ลำต้นย่อย" / "ลำต้นย่อย.rules.py"
t = RULES.read_text(encoding="utf-8")
m = re.search(r'FT_B64\s*=\s*\(?\s*((?:"[^"]*"\s*)+)\)?', t)
ft = types.ModuleType("fetch_text")
exec(compile(zlib.decompress(base64.b64decode("".join(re.findall(r'"([^"]*)"', m.group(1))))).decode("utf-8"), "fetch_text.py", "exec"), ft.__dict__)
BUDGET = 80
EV = "เกิดอะไรขึ้น"


def read(url):
    t0 = time.monotonic()
    raw, kind, problem = ft.download(url)
    if raw is None:
        return "ดึงไม่ได้ (" + problem[:70] + ")", time.monotonic() - t0
    if raw[:5] == b"%PDF-":
        fd, tmp = tempfile.mkstemp(suffix=".pdf"); os.close(fd)
        try:
            Path(tmp).write_bytes(raw)
            pages, bad = ft.pdf_pages(tmp)
        finally:
            os.remove(tmp)
        txt = "".join(p for p in pages if p).strip()
        res = f"ได้ PDF {len(pages)} หน้า {len(txt):,} ตัว" if txt and not bad else f"PDF ไม่มีตัวหนังสือ/อ่านไม่ได้ ({len(bad)} จาก {len(pages)} หน้า)"
        return res, time.monotonic() - t0
    if ft.is_html(raw, kind):
        txt = ft.html_text(raw, kind, []).strip()
        return (f"ได้ HTML {len(txt):,} ตัว" if txt else "HTML ไม่มีข้อความ"), time.monotonic() - t0
    return f"ชนิดอื่น ({kind})", time.monotonic() - t0


def sets():
    for nid in sorted(p.name for p in (SET / "บัญชีรอบ1").iterdir() if p.is_dir()):
        for r in (1, 2, 3):
            for pre in ("ซ่อมบัญชีรอบ", "บัญชีรอบ"):
                f = SET / f"{pre}{r}" / nid / f"_แหล่งลำต้น-{nid}.json"
                if f.exists():
                    yield nid, r, json.loads(f.read_text(encoding="utf-8"))
                    break


jobs = {}
for nid, r, d in sets():
    for k, s_ in (d.get("ดึงไม่ได้") or {}).items():
        jobs.setdefault((nid, r), []).append((k, s_["url"], s_.get("เหตุ", ""), EV in (s_.get("ใช้ตอบหัวข้อ") or [])))
rows = []
for (nid, r), lst in jobs.items():  # แบบ ก: พร้อมกันทั้งใบ งบ 80 วินาที
    got, th = {}, []
    for k, u, *_ in lst:
        x = threading.Thread(target=lambda k=k, u=u: got.__setitem__(k, read(u)), daemon=True); x.start(); th.append(x)
    t0 = time.monotonic()
    for x in th:
        x.join(max(0.0, BUDGET - (time.monotonic() - t0)))
    for k, u, why, ev in lst:
        a = got.get(k, (f"ดึงไม่เสร็จใน {BUDGET} วินาที", BUDGET))
        b = read(u)  # แบบ ข ทีละหน้า
        rows.append((nid, r, k, ev, u, why, a, b))
        print(nid, r, k, "เรื่องหลัก" if ev else "", "|", a[0], "|", b[0], f"{b[1]:.0f}s", flush=True)
ok = lambda x: x.startswith("ได้")
out = ["| ข่าว | รอบ | แหล่ง | หน้าเรื่องหลัก | เว็บ | เหตุเดิม | แบบ ก (พร้อมกัน 80 วิ) | แบบ ข (ทีละหน้า) |", "|---|---|---|---|---|---|---|---|"]
for nid, r, k, ev, u, why, a, b in rows:
    out.append(f"| {nid} | {r} | {k} | {'ใช่' if ev else ''} | {u.split('/')[2]} | {why[:50]} | {a[0]} | {b[0]} ({b[1]:.0f} วิ) |")
n, nev = len(rows), sum(1 for x in rows if x[3])
out += ["", f"หน้าที่เคยหลุด {n} (เรื่องหลัก {nev})",
        f"แบบ ก ได้ {sum(ok(x[6][0]) for x in rows)} (เรื่องหลัก {sum(ok(x[6][0]) for x in rows if x[3])})",
        f"แบบ ข ได้ {sum(ok(x[7][0]) for x in rows)} (เรื่องหลัก {sum(ok(x[7][0]) for x in rows if x[3])})",
        "หมายเหตุ: ลองวันที่ 9 ธ.ค. ห่างจากรอบวัดราว 1 วัน · หน้าที่ได้ตอนนี้อาจเพราะเว็บเปลี่ยน ไม่ใช่เพราะวิธีดึง"]
(H.parent / "ผล" / "ลองดึงซ้ำ.out.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out[-5:]))
