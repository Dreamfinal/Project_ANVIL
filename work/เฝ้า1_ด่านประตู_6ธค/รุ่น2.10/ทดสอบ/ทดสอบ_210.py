"""เทสต์รุ่น 2.10 ไม่เรียก AI: เทสต์เดิมของ 4.1ข ทั้งชุดบนกติกาใหม่ + ของใหม่ (ตลาด 2% · เหตุกับผู้ใช้ · ต่อเข้า 2.0ก ตัวใหม่)
python ทดสอบ_210.py"""
import json, sys, unittest
from pathlib import Path
H = Path(__file__).resolve().parent; G = H.parent; W1 = G.parent; W2 = W1.parent / "เฝ้า2_ด่านขนาด_6ธค"
sys.path[:0] = [str(W1 / "ทดสอบ"), str(W2 / "ทดสอบ")]
import ทดสอบ_ด่านประตู as nv
BOX = G / "เฝ้า1" / "4.1ข News Value"
nv.RULES = BOX / "ด่านประตู.rules.py"; nv.SCHEMA = json.loads((BOX / "ด่านประตู.schema.json").read_text(encoding="utf-8"))
NOPE = {"เกิดอะไร": "ไม่มี", "ผู้ใช้คือใคร": "ไม่มีผู้ใช้ทั่วไป", "ท่อน": 0}
HIT = {"เกิดอะไร": "บริการหยุดหรือใช้ไม่ได้แล้ว", "ผู้ใช้คือใคร": "คนไทยใช้ได้โดยตรง", "ท่อน": 2}
_move, _ans = nv.move, nv.ans
nv.move = lambda **k: {"ช่วงเวลา": "วันเดียว", **_move(**k)}
def ans(*a, user=None, **k):
    d = _ans(*a, **k); d["record"]["เหตุกับผู้ใช้"] = dict(user or NOPE)
    for m in d["record"]["การขยับ"]: m.setdefault("ช่วงเวลา", "วันเดียว")
    return d
nv.ans = ans
DAY, USER = "ราคาตลาดขยับเกิน 2% ในวันเดียว", "บริการล่มหรือข้อมูลผู้ใช้รั่ว"
MK = dict(ตัวขับ="สินทรัพย์", ชนิด="ราคาตลาดที่ขึ้นลงทุกวัน", ถึงใคร="นักลงทุนไทยที่ถือหุ้น กองทุน ทอง หรือเงินตราตัวนี้", เกิดแล้ว=True)
class T(nv.T):
    # ---- เทสต์เดิมที่กติกาเปลี่ยนโดยตั้งใจ ----
    def test_v29_gold_daily_counts_without_the_line(self):
        for pct, port in ((0.42, "ทิ้ง"), (2.0, "ทิ้ง"), (2.01, "คิวข")):
            r, _ = self.card(nv.ans(moves=[nv.move(**MK, เปอร์เซ็นต์=pct)], ptype="ราคาตลาดรายวัน", gold=True)); self.assertEqual(r["port"], port, (pct, r))
    def test_v28_gold_price_is_not_dropped(self): pass  # เลิกข้อยกเว้นทองคำ ดูข้อบน
    def test_v28_legacy_kept_kinds_only_two_names(self):
        for ptype, money in (("เงินรัฐในโครงการ", nv.Q_MONEY), ("บริษัทเทคระดับโลก", "")):
            r, rec = self.card(nv.ans(moves=[], ptype=ptype, money=money)); self.assertEqual(r["port"], "คิวข", r)
            kinds = rec["News Value"]["ผลกระทบ"]["ชนิดที่เก็บ"]; self.assertEqual(sorted(kinds), sorted([*nv.KEEP, DAY, USER]))
            self.assertEqual([k for k, v in kinds.items() if v["มี"]], [k for k, t in nv.TYPE_OF.items() if t == ptype])
    # ---- ของใหม่ ----
    def kinds(self, rec): return [k for k, v in rec["News Value"]["ผลกระทบ"]["ชนิดที่เก็บ"].items() if v["มี"] and v["เป็นเรื่องหลักของข่าว"]]
    def test_day_span(self):
        for span, port in (("วันเดียว", "คิวข"), ("นานกว่าหนึ่งวัน", "ทิ้ง"), ("ข่าวไม่บอก", "ทิ้ง")):
            for pt in ("ราคาตลาดรายวัน", None):
                r, rec = self.card(nv.ans(moves=[nv.move(**MK, เปอร์เซ็นต์=-6.0, ช่วงเวลา=span)], ptype=pt)); self.assertEqual(r["port"], port, (span, pt, r))
                self.assertEqual(self.kinds(rec), [DAY] if port == "คิวข" else [])
    def test_span_is_ignored_for_set_prices(self):
        r, _ = self.card(nv.ans(moves=[nv.move(ช่วงเวลา="ข่าวไม่บอก")])); self.assertEqual(r["port"], "คิวข", r)
    def test_small_daily_price_is_thrown_even_when_trending(self):
        r, _ = self.card(nv.ans(moves=[nv.move(**MK, เปอร์เซ็นต์=1.0)], ptype="ราคาตลาดรายวัน"), trend=nv.TREND_BOT); self.assertEqual(r["port"], "ทิ้ง", r)
    def test_user_event(self):
        r, rec = self.card(nv.ans(moves=[], user=HIT)); self.assertEqual((r["port"], self.kinds(rec)), ("คิวข", [USER]), r)
        for bad in ({**HIT, "ผู้ใช้คือใคร": "เฉพาะคนในประเทศอื่น"}, {**HIT, "ผู้ใช้คือใคร": "ไม่มีผู้ใช้ทั่วไป"}, NOPE, {**HIT, "เกิดอะไร": "ไม่มี", "ท่อน": 0}):
            r, rec = self.card(nv.ans(moves=[], user=bad)); self.assertEqual((r["port"], self.kinds(rec)), ("ทิ้ง", []), (bad, r))
        _, r = self.go(nv.ans(moves=[], user={**HIT, "ท่อน": 0})); self.assertIs(r.get("retry"), True, r)
        r, _ = self.card(nv.ans(moves=[], user=HIT, source=False)); self.assertEqual(r["port"], "ทิ้ง", r)
        r, _ = self.card(nv.ans(moves=[], user=HIT, ptype="คาดการณ์")); self.assertEqual(r["port"], "ทิ้ง", r)
    def market(self, title, *paras):
        f = nv.files(); md = next(k for k in f if k.endswith(".md")); t = f[md].decode("utf-8"); i = t.index("## เนื้อข่าว")
        head = "\n".join(f"- หัวข้อข่าว: {title}" if ln.startswith("- หัวข้อข่าว:") else ln for ln in t[:i].splitlines())
        f[md] = (head + "\n## เนื้อข่าว\n\n" + "\n\n".join(paras)).encode("utf-8")
        d = next(k for k in f if k.startswith("_data")); v = json.loads(f[d]); v["values"]["title"] = title; f[d] = json.dumps(v, ensure_ascii=False).encode("utf-8")
        j = nv.Job(nv.RULES, nv.PORTS, f, {"ลำดับเทรนด์": (nv.TREND_NONE, False)}); self.jobs.append(j); b = j.run("before")
        self.assertNotIn("error", b, b)
        if "result" not in b: return "AI", None, j
        made, _ = j.deliver(b["result"]); return b["result"]["port"], json.loads(next(x for k, x in made.items() if k.startswith("_คัดข่าว-"))), made
    def test_program_decides_thai_market_news(self):
        fs = lambda x: ("ภาวะตลาดหุ้นไทยปิดลบ 28 จุด", f"SET ปิดที่ 1,400.00 จุด ลดลง 28.00 จุด (-{x}%) มูลค่าซื้อขาย 50,000 ล้านบาท")
        au = lambda d: (f"ราคาทองในประเทศเช้านี้ปรับลงบาททองคำละ {d}", f"เปิดตลาดเช้านี้ปรับลงบาททองคำละ {d} บาท", "โดยสมาคมค้าทองคำ ประกาศราคา", "– ทองคำแท่ง รับซื้อ บาททองคำละ 59,800 บาท ขายออก บาททองคำละ 60,000 บาท")
        bt = lambda x: ("บิตคอยน์ร่วงแรง", f"ราคาบิตคอยน์ปรับตัวลง {x} มาอยู่ที่ 46,866.2 ดอลลาร์ ณ เวลา 13.57 น. ตามเวลาประเทศไทย")
        oi = lambda x: ("ภาวะตลาดน้ำมัน WTI ปิดลบ", f"สัญญาน้ำมันดิบ WTI ส่งมอบเดือนม.ค. ลดลง 1.60 ดอลลาร์ หรือ {x}% ปิดที่ 78.00 ดอลลาร์/บาร์เรล")
        nk = "ดัชนีนิกเกอิปิดที่ 57,000.00 จุด ลดลง 2,200.00 จุด หรือ -3.76%"
        for args, want in ((fs("2.00"), "ทิ้ง"), (fs("2.01"), "คิวข"), (au("1,200"), "ทิ้ง"), (au("1,300"), "คิวข"), (bt("4% ในวันนี้"), "คิวข"), (bt("10% ในสัปดาห์นี้"), "ทิ้ง"),
                           (oi("2.00"), "ทิ้ง"), (oi("2.05"), "คิวข"), (("ภาวะตลาดหุ้นโตเกียว: นิกเกอิปิดร่วง 3.76%", nk), "คิวข"),
                           (("Asia Marketsสรุปภาวะตลาดหุ้นในภูมิภาคเอเชีย", nk), "ทิ้ง"), (("ภาวะตลาดหุ้นฮ่องกงฮั่งเส็งเปิดร่วงตามนิกเกอิ", nk), "ทิ้ง"),
                           (("BIG LOTวันนี้ BSET100 มูลค่าสูงสุด", "ตาราง"), "ทิ้ง"), (("ภาวะตลาดน้ำมัน WTI ปิดร่วงเกือบ 6%", "สัญญาน้ำมันดิบ WTI ปิดลดลงแรง นักลงทุนกังวลอุปทาน"), "AI"),
                           (("ภาวะตลาดทองคำนิวยอร์ก: ทองปิดร่วงแรง", "สัญญาทองคำตลาด COMEX ปิดลบ 3.10% ที่ 3,900 ดอลลาร์"), "AI"),
                           (("ภาวะตลาดทองคำนิวยอร์ก: ทองปิดลบ", "สัญญาทองคำตลาด COMEX ปิดลบ 1.47% ที่ 3,900 ดอลลาร์"), "ทิ้ง"), (("ภาวะตลาดหุ้นไทยเปิดลบ", "SET เปิดที่ 1,400.00 จุด ลดลง 40.00 จุด (-2.78%)"), "ทิ้ง"), (("บริษัท ก จ่อออกหุ้นกู้ ชูดอกเบี้ย 6%", "เนื้อ"), "AI"), (("กบน.ลดราคาขายปลีกน้ำมันดีเซล 70 สต.", "เนื้อ"), "AI"), (("ครม.อนุมัติมาตรการ", "เนื้อ"), "AI")):
            got, rec, _ = self.market(*args); got = "คิวข" if got == "คิวก" else got; self.assertEqual(got, want, (args, rec and rec["เหตุผลบัตรคิว"]))
            if got != "AI": self.assertEqual(self.kinds(rec), [DAY] if got == "คิวข" else [], args)
    def test_tech_stock_named_in_the_headline_is_kept(self):
        """คุณTop 14 ธ.ค.: หุ้นเทคโลกร่วงแรงหลายวัน ต้องทำ แม้ AI ตอบชนิดเป็นราคาตลาดรายวัน"""
        NV = "'Just getting out of the way': Investors sell AI trade as Nvidia touches 2026 lows"
        def go(title, pct=-8.0, stage=nv.DONE, ptype="ราคาตลาดรายวัน", **k):
            f = nv.files(); d = next(x for x in f if x.startswith("_data")); v = json.loads(f[d]); v["values"]["title"] = title; f[d] = json.dumps(v, ensure_ascii=False).encode("utf-8")
            j = nv.Job(nv.RULES, nv.PORTS, f, {"ลำดับเทรนด์": (nv.TREND_NONE, False)}); self.jobs.append(j); b = j.run("before"); self.assertIn("prompt", b, b)
            a = nv.resolve(nv.ans(moves=[nv.move(**{**MK, "เปอร์เซ็นต์": pct, "ช่วงเวลา": "นานกว่าหนึ่งวัน", **k})], ptype=ptype, stage=stage), nv.pieces_of(b["prompt"]))
            r = j.run("after", a); made, _ = j.deliver(r); return r["port"], self.kinds(json.loads(next(x for n, x in made.items() if n.startswith("_คัดข่าว-"))))
        self.assertEqual(go(NV), ("คิวข", ["บริษัทเทคระดับโลก"])); self.assertEqual(go("หุ้นเทสลาร่วง 9% ในสัปดาห์นี้"), ("คิวข", ["บริษัทเทคระดับโลก"]))
        for args in ((NV, -1.5), ("Nasdaq slides as Nvidia falls",), ("Oil falls for a third week",), (NV, -8.0, "เป็นแค่คาดการณ์หรือความเห็น"), (NV, -8.0, nv.DONE, "คาดการณ์")):
            self.assertEqual(go(*args), ("ทิ้ง", []), args)
        self.assertEqual(go(NV, ตรงหัวข่าว=False), ("ทิ้ง", []))
    def test_reaches_the_new_watch2_box(self):
        """ชนิดใหม่เข้า 2.0ก: ตัวเดิมหยุดงานหรือจอด ตัวใหม่ไปถาม AI และมีผู้อ่านตามชนิดเมื่อ AI ไม่เจอกลุ่ม"""
        reg = (W1.parent / "เฝ้า123_วางทฤษฎี_5ธค" / "ทะเบียนผู้อ่าน_ร่าง1.md").read_text(encoding="utf-8")
        ports = ["กลุ่มผู้อ่าน", "จอด", "พักงาน"]
        def a2(rules, made, data):
            j = nv.Job(rules, ports, nv.as_folder_piece(made, data), {"ทะเบียนผู้อ่าน": (reg, False)}); self.jobs.append(j); return j, j.run("before")
        old, new = (p / "2.0ก คิดผู้อ่าน" / "คิดผู้อ่าน.rules.py" for p in (W2 / "ใหม่", G / "เฝ้า2"))
        for a in (nv.ans(moves=[], user=HIT), nv.ans(moves=[nv.move(**MK, เปอร์เซ็นต์=-6.0)], ptype="ราคาตลาดรายวัน")):
            j, r = self.go(a); made, data = j.deliver(r)
            _, b = a2(old, made, data); self.assertIn("ยังไม่มีผู้อ่านตามชนิด", b.get("error", ""), b)
            j2, b = a2(new, made, data); self.assertIn("prompt", b, b)
            r2 = j2.run("after", {"record": {"กลุ่ม": []}, "port": "กลุ่มผู้อ่าน"}); self.assertEqual(r2.get("port"), "กลุ่มผู้อ่าน", r2)
if __name__ == "__main__":
    unittest.main(verbosity=1, defaultTest="T")
