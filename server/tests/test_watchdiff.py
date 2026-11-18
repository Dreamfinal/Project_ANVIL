"""📄 เฝ้าแหล่งแล้วเทียบฉบับ (phase 7 item 140): what changed between two originals, and the replay request.

The rules here are the ones of the known-answer cases Claude and Codex agreed on 18 Nov 2026 (38 cases, made from
real pages), written again with small made-up files so the test needs no copy of anyone's page."""

import gzip
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from anvil import watchdiff as w  # noqa: E402
from pdf_helper import tiny_pdf  # noqa: E402

HTML = "text/html; charset=utf-8"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
BODY = ("ราคาข้าวขาว 5% ส่งออกเฉลี่ยตันละ 356 ดอลลาร์สหรัฐ ลดลงจากเดือนก่อน ผู้ส่งออกคาดว่าปีหน้าจะส่งออกได้ "
        "ราว 7.5 ล้านตัน เพราะคู่แข่งในภูมิภาคเสนอราคาต่ำกว่า และค่าเงินบาทยังแข็ง")


def article(body=BODY, related=("ข่าวแนะนำ ก", "ข่าวแนะนำ ข"), extra=""):
    links = "".join(f'<li><a href="/news/{i}">{t}</a></li>' for i, t in enumerate(related))
    return (f"<html><head><title>ข่าวข้าว</title></head><body><h1>ราคาข้าวส่งออก</h1><p>{body}</p>{extra}"
            f"<p>อีกย่อหน้าหนึ่งที่ยาวพอให้หน้านี้มีเนื้อความมากกว่าสองร้อยตัวอักษร {BODY}</p>"
            f"<ul>{links}</ul></body></html>").encode()


def listing(rows):
    items = "".join(f'<tr><td>{name}</td><td><a href="{href}">{text}</a></td></tr>' for name, text, href in rows)
    return f"<html><body><h2>Leaflets</h2><table>{items}</table></body></html>".encode()


def table_json(rows, date="2026-11-18", extra_key=None):
    d = {"last_updated": date, "post_title": f"โครงสร้างราคา {date}",
         "structure_label": [{"key": "1", "label": "PRODUCT"}, {"key": "13", "label": "RETAIL"}],
         "structure_price": rows}
    return json.dumps(d, ensure_ascii=False).encode()


PRICES = [{"1": "GASOHOL95 E10", "13": "38.84"}, {"1": "H-DIESEL", "13": "39.99"}, {"1": "LPG (BAHT/KILOGRAM)", "13": "25.87"}]


class Num(str):
    """A number written into the sheet as Excel stores it (e.g. 38.840000000000003), not as text."""


def xlsx(cells, sheet="Oil Price Structure", doctype=False):
    """A small .xlsx: {address: value}, numbers stored as numbers and text in the shared words, as Excel writes it."""
    shared, xml_cells = [], {}
    for ref, v in cells.items():
        if isinstance(v, str) and not isinstance(v, Num):
            shared.append(v)
            xml_cells[ref] = f'<c r="{ref}" t="s"><v>{len(shared) - 1}</v></c>'
        else:
            xml_cells[ref] = f'<c r="{ref}"><v>{v}</v></c>'
    rows = {}
    for ref, c in xml_cells.items():
        rows.setdefault(int("".join(ch for ch in ref if ch.isdigit())), []).append(c)
    data = "".join(f'<row r="{n}">{"".join(cs)}</row>' for n, cs in sorted(rows.items()))
    m = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    head = '<?xml version="1.0"?>' + ('<!DOCTYPE x [<!ENTITY a "a">]>' if doctype else "")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("xl/workbook.xml", f'<?xml version="1.0"?><workbook xmlns="{m}" xmlns:r="{r}"><sheets>'
                                      f'<sheet name="{sheet}" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", f'<?xml version="1.0"?><sst xmlns="{m}">'
                   + "".join(f"<si><t>{s}</t></si>" for s in shared) + "</sst>")
        z.writestr("xl/worksheets/sheet1.xml", f'{head}<worksheet xmlns="{m}"><sheetData>{data}</sheetData></worksheet>')
    return out.getvalue()


def eppo(diesel="39.99", day=46344, e10="38.840000000000003", ex=22.5, lpg="25.866752999999999"):
    """EPPO's daily price file, cut down: the columns between EX-REFIN. and RETAIL have no header here, as a file
    may have (the real one names all twelve)."""
    return xlsx({"B4": day, "B6": "UNIT: BAHT/LITRE", "C6": "EX-REFIN.", "N6": "RETAIL",
                 "B7": "GASOHOL95 E10", "C7": 20.1, "N7": Num(e10), "B12": "H-DIESEL", "C12": ex, "N12": Num(diesel),
                 "B16": "LPG (BAHT/KILOGRAM)", "N16": Num(lpg)})


SPEC = {"sheet": "Oil Price Structure", "header_row": 6, "label_column": "B", "rows": "7-16", "columns": "C-N",
        "data_date_cell": "B4", "unit_cell": "B6"}


def kinds(r):
    return [c["kind"] for c in r["changes"]]


class ArticleTests(unittest.TestCase):
    def test_a1_related_links_turning_over_is_not_a_change(self):
        r = w.compare(article(), article(related=("ข่าวแนะนำ ค", "ข่าวแนะนำ ง")), HTML, "u", "article")
        self.assertEqual(r["status"], "unchanged", r["changes"])

    def test_a2_a_number_edited_in_the_story_is_shown_old_and_new(self):
        r = w.compare(article(), article(BODY.replace("356", "365")), HTML, "u", "article")
        self.assertEqual(kinds(r), ["edited"])
        self.assertIn({"old": "356", "new": "365"}, r["changes"][0]["pieces"])
        self.assertEqual(r["changes"][0]["where_after"]["heading"], "ราคาข้าวส่งออก", "pointed at by the heading above")

    def test_a3_a_correction_note_added_is_one_added_block(self):
        note = "<p>แก้ไขเมื่อ 19 พ.ย. 2569: ปรับตัวเลขราคาข้าวขาว 5% ในเดือนตุลาคม</p>"
        r = w.compare(article(), article(extra=note), HTML, "u", "article")
        self.assertEqual(kinds(r), ["added"])
        self.assertIn("แก้ไขเมื่อ", r["changes"][0]["new"])

    def test_a4_a_pdf_line_edited_names_its_page(self):
        words = " and prices of food energy and services kept rising across the country" * 6
        r = w.compare(tiny_pdf("CPI rose 4.1 percent in October" + words), tiny_pdf("CPI rose 4.3 percent in October" + words),
                      "application/pdf", "u", "article")
        self.assertEqual(kinds(r), ["edited"])
        self.assertEqual(r["changes"][0]["where_after"]["page"], 1)
        self.assertIn({"old": "4.1", "new": "4.3"}, r["changes"][0]["pieces"])


class ListingTests(unittest.TestCase):
    ROWS = [("Health certificates", "Download", "https://x/a.pdf"), ("Transit leaflet", "Download", "https://x/b.pdf")]

    def test_l1_the_same_name_in_two_rows_is_told_apart_and_a_new_target_is_a_move(self):
        moved = [self.ROWS[0], ("Transit leaflet", "Download", "https://x/b-v2.pdf")]
        r = w.compare(listing(self.ROWS), listing(moved), HTML, "u", "listing")
        self.assertEqual(kinds(r), ["link_moved"])
        self.assertEqual((r["changes"][0]["old"], r["changes"][0]["new"]), (["https://x/b.pdf"], ["https://x/b-v2.pdf"]))
        self.assertIn("Transit leaflet", r["changes"][0]["where"]["row"])

    def test_l2_a_link_gone_and_a_link_added(self):
        r = w.compare(listing(self.ROWS), listing(self.ROWS[:1]), HTML, "u", "listing")
        self.assertEqual(kinds(r), ["link_removed"])
        r = w.compare(listing(self.ROWS[:1]), listing(self.ROWS), HTML, "u", "listing")
        self.assertEqual(kinds(r), ["link_added"])

    def test_l3_a_number_in_a_table_is_not_seen_by_a_listing_watch(self):
        a = b"<html><body><table><tr><td>Diesel</td><td>30.00</td></tr></table><a href='/x'>x</a></body></html>"
        r = w.compare(a, a.replace(b"30.00", b"31.50"), HTML, "u", "listing")
        self.assertEqual(r["status"], "unchanged", "a listing watch looks at links only: the table mode is for figures")


class TableTests(unittest.TestCase):
    def test_t1_a_price_changed_on_the_same_date_is_not_called_a_correction(self):
        new = [PRICES[0], {"1": "H-DIESEL", "13": "40.29"}, PRICES[2]]
        r = w.compare(table_json(PRICES), table_json(new), "application/json", "u", "table")
        self.assertEqual(r["change_type"], "revision_same_date")
        c = r["changes"][0]
        self.assertEqual((c["row"], c["column"], c["old"], c["new"], c["paired_by"]), ("H-DIESEL", "RETAIL", "39.99", "40.29", "name"))
        self.assertIsNone(c["unit"], "the JSON names no unit: none is made up")
        self.assertIn("คำชี้แจงจากต้นทาง", r["reading"])

    def test_t2_a_new_date_with_every_figure_the_same(self):
        r = w.compare(table_json(PRICES), table_json(PRICES, "2026-11-19"), "application/json", "u", "table")
        self.assertEqual((r["change_type"], r["cells_changed"], r["structure_same"]), ("new_period", 0, True))
        self.assertEqual(r["reading"], "มีตารางงวดใหม่ ตัวเลขทุกช่องเท่างวดก่อน")

    def test_t3_a_row_label_states_its_own_unit(self):
        new = [PRICES[0], PRICES[1], {"1": "LPG (BAHT/KILOGRAM)", "13": "26.87"}]
        r = w.compare(table_json(PRICES), table_json(new, "2026-11-19"), "application/json", "u", "table")
        self.assertEqual(r["changes"][0]["unit"]["unit"], "BAHT/KILOGRAM")

    def test_t4_a_column_only_a_later_row_has_is_seen_and_no_cell_is_not_a_blank(self):
        new = [PRICES[0], {"1": "H-DIESEL", "13": "39.99", "99": "0.50"}, {**PRICES[2], "99": ""}]
        r = w.compare(table_json(PRICES), table_json(new), "application/json", "u", "table")
        cc = next(c for c in r["changes"] if c["kind"] == "columns_changed")
        self.assertEqual(cc["added"], ["99"])
        self.assertEqual(cc["added_values"]["99"], {"H-DIESEL": "0.50", "LPG (BAHT/KILOGRAM)": ""})
        self.assertEqual(cc["added_values_count"]["99"]["rows_without_column"], ["GASOHOL95 E10"])
        self.assertTrue(r["structure_same"], "a new column alone keeps the old figures comparable")
        self.assertIn("มีคอลัมน์ใหม่ 1 คอลัมน์", r["reading"])

    def test_t5_a_row_gone_means_the_figures_cannot_be_said_to_have_stayed(self):
        r = w.compare(table_json(PRICES), table_json(PRICES[:2]), "application/json", "u", "table")
        self.assertFalse(r["structure_same"])
        self.assertEqual(r["structure_issues"][0]["kind"], "row_removed")
        self.assertTrue(r["reading"].startswith("ยังบอกไม่ได้"))

    def test_t6_cells_paired_by_place_under_a_changed_header_are_not_reported_as_changed(self):
        a = b"<table><tr><th>P</th><th>X</th><th>X</th></tr><tr><td>D</td><td>1.00</td><td>2.00</td></tr></table>"
        b = b"<table><tr><th>P</th><th>New</th><th>X</th><th>X</th></tr><tr><td>D</td><td>9.00</td><td>1.00</td><td>2.00</td></tr></table>"
        r = w.compare(a, b, HTML, "u", "table")
        self.assertFalse(r["structure_same"])
        self.assertIn("columns_unconfirmed", kinds(r))
        self.assertTrue(all(c["paired_by"] == "position_unconfirmed" for c in r["changes"] if c["kind"] == "cell_changed"))
        self.assertIn("ห้ามรายงานเป็นตัวเลขที่เปลี่ยน", r["reading"])

    def test_t7_a_broken_json_file_cannot_be_compared(self):
        r = w.compare(table_json(PRICES), b"{not json", "application/json", "u", "table")
        self.assertEqual(r["status"], "cannot_compare")


class ExcelTests(unittest.TestCase):
    def test_x1_a_retail_price_in_the_official_file_with_its_cell_date_and_unit(self):
        only = {"columns": ["RETAIL"], "rows": ["GASOHOL95 E10", "H-DIESEL"]}
        r = w.compare(eppo(), eppo("39.49", 46345), XLSX, "u", "table", SPEC, only)
        self.assertEqual((r["change_type"], r["cells_changed"], r["structure_same"]), ("new_period", 1, True))
        c = next(c for c in r["changes"] if c["kind"] == "cell_changed")
        self.assertEqual((c["row"], c["column"], c["old"], c["new"]), ("H-DIESEL", "RETAIL", "39.99", "39.49"))
        self.assertEqual((c["cell_before"], c["cell_after"]), ("Oil Price Structure!N12", "Oil Price Structure!N12"))
        self.assertEqual(c["unit"]["unit"], "BAHT/LITRE")
        self.assertEqual(c["unit"]["stated_in"], "Oil Price Structure!B6", "the unit of that day's own file")
        self.assertEqual(r["data_date"]["after"]["value"], "2026-11-19", "B4 = 46345 days counted the way Excel does")
        self.assertEqual(r["data_date"]["after"]["cell"], "Oil Price Structure!B4")

    def test_x2_a_cell_outside_what_is_watched_is_left_out(self):
        r = w.compare(eppo(), eppo(), XLSX, "u", "table", SPEC, {"columns": ["RETAIL"]})
        self.assertEqual(r["status"], "unchanged")
        r = w.compare(eppo(), eppo(ex=23.5), XLSX, "u", "table", SPEC, {"columns": ["RETAIL"]})
        self.assertEqual((r["status"], r["changes"]), ("unchanged", []), "EX-REFIN. is not watched")
        r = w.compare(eppo(), eppo(ex=23.5), XLSX, "u", "table", SPEC)
        self.assertEqual([(c["column"], c["paired_by"]) for c in r["changes"]], [("EX-REFIN.", "name")],
                         "a blank header elsewhere does not turn the table to pairing by place")

    def test_x3_numbers_are_shown_as_excel_shows_them_and_what_the_file_stores_is_kept(self):
        r = w.compare(eppo(), eppo(e10="38.340000000000003"), XLSX, "u", "table", SPEC)
        c = next(c for c in r["changes"] if c["row"] == "GASOHOL95 E10")
        self.assertEqual((c["old"], c["new"]), ("38.84", "38.34"))
        self.assertEqual(c["stored_new"], "38.340000000000003")
        self.assertEqual(r["changes"] and r["changes"][0]["unit"]["unit"], "BAHT/LITRE")

    def test_x4_a_watched_row_not_in_the_file_is_a_structure_issue(self):
        r = w.compare(eppo(), eppo("39.49"), XLSX, "u", "table", SPEC, {"rows": ["H-DIESEL", "ULG95 (Premium)"]})
        self.assertFalse(r["structure_same"])
        miss = [c for c in r["changes"] if c["kind"] == "watched_missing"]
        self.assertEqual({c["version"] for c in miss}, {"before", "after"})
        self.assertEqual(miss[0]["rows"], ["ULG95 (Premium)"])

    def test_x5_lpg_names_its_own_unit_over_the_corner_cell(self):
        c = w.compare(eppo(), eppo(lpg="26.5"), XLSX, "u", "table", SPEC)["changes"][0]
        self.assertEqual((c["row"], c["unit"]["unit"]), ("LPG (BAHT/KILOGRAM)", "BAHT/KILOGRAM"))

    def test_x6_what_cannot_be_read_says_why_and_a_wrong_request_is_refused(self):
        r = w.compare(eppo(), eppo("1"), XLSX, "u", "table", {**SPEC, "sheet": "Sheet9"})
        self.assertEqual(r["status"], "cannot_compare")
        self.assertIn("Sheet9", r["why"])
        r = w.compare(eppo(), xlsx({"B7": "x"}, doctype=True), XLSX, "u", "table", SPEC)
        self.assertEqual(r["status"], "cannot_compare")
        self.assertIn("DOCTYPE", r["why"])
        r = w.compare(eppo(), b"PK\x03\x04 not a zip", XLSX, "u", "table", SPEC)
        self.assertEqual(r["status"], "cannot_compare")
        r = w.compare(eppo(), eppo().replace(b"<v>22.5</v>", b"<v>23.5</v>"), XLSX, "u", "table", SPEC)
        self.assertEqual(r["status"], "cannot_compare", "a part changed after the file was packed (its check sum)")
        with self.assertRaises(ValueError):
            w.compare(eppo(), eppo("1"), XLSX, "u", "table")  # an Excel file without where the table is
        self.assertIn("header_row", w.check_table_spec({**SPEC, "header_row": "6"}))
        self.assertIn("rows", w.check_table_spec({**SPEC, "rows": "5-4"}))
        self.assertIn("ไม่รู้จัก", w.check_table_spec({**SPEC, "range": "B6:N16"}))


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, data):
        (self.base / name).write_bytes(data)
        return name

    def req(self, before, after, **extra):
        r = {"watch_id": "eppo-retail", "source": "replay", "mode": "table", "url": "https://www.eppo.go.th/x.xlsx",
             "table": SPEC, "only": {"columns": ["RETAIL"]},
             "replay": {"before": {"file": before, "content_type": XLSX, "seen_at": "2026-11-17T14:00:00+07:00"},
                        "after": {"file": after, "content_type": XLSX, "seen_at": "2026-11-18T14:00:00+07:00"}}}
        r.update(extra)
        return r

    def test_r1_a_replay_pair_gives_the_agreed_sheet_and_is_marked_as_a_replay(self):
        req = w.check_request(self.req(self.put("before.xlsx", eppo()), self.put("after.xlsx", eppo("39.49", 46345))), self.base)
        s = w.replay_sheet(req, "2026-11-18T10:00:00+00:00")
        self.assertEqual((s["format"], s["run_kind"], s["status"]), ("anvil-watch/0", "replay", "changed"))
        self.assertEqual({v["source"] for v in s["versions"].values()}, {"replay"})
        self.assertEqual(s["change_window"]["from"], "2026-11-17T14:00:00+07:00")
        self.assertIn("ผู้ป้อนระบุ", s["change_window"]["basis"])
        self.assertIsNone(s["published_at"], "a time the feeder gives is never when the source published")
        self.assertEqual(s["data_date"]["after"]["value"], "2026-11-19")
        self.assertEqual(s["changes"][0]["id"], "C1")
        v = w.sheet_values(s)
        self.assertEqual((v["run_kind"], v["cells_changed"], v["structure_same"]), ("replay", 1, True))

    def test_r2_the_same_file_twice_is_unchanged(self):
        name = self.put("a.xlsx", eppo())
        s = w.replay_sheet(w.check_request(self.req(name, name), self.base), "now")
        self.assertEqual(s["status"], "unchanged")
        self.assertIsNone(s["change_window"])

    def test_r3_a_gzip_file_keeps_two_hashes(self):
        page = listing(ListingTests.ROWS)
        req = self.req(self.put("b.html.gz", gzip.compress(page)), self.put("a.html", page), mode="listing")
        for k in ("table", "only"):
            req.pop(k)
        for side in ("before", "after"):
            req["replay"][side]["content_type"] = "text/html"
        s = w.replay_sheet(w.check_request(req, self.base), "now")
        self.assertEqual(s["status"], "unchanged", "the HTML inside is the same page")
        b = s["versions"]["before"]
        self.assertEqual(b["decoded"], "gzip")
        self.assertNotEqual(b["file_sha256"], b["sha256"])
        self.assertEqual(b["sha256"], s["versions"]["after"]["sha256"])

    def test_r4_a_request_that_is_wrong_is_refused_in_thai(self):
        name = self.put("a.xlsx", eppo())
        ok = self.req(name, name)
        for bad, word in (({**ok, "source": None}, "source"), ({**ok, "source": "test"}, "source"),
                          ({**ok, "colour": "red"}, "ไม่รู้จัก"), ({**ok, "watch_id": "a b/c"}, "watch_id"),
                          ({**ok, "mode": "diff"}, "mode"), ({**ok, "only": {"rows": []}}, "only"),
                          ({**ok, "replay": {"before": ok["replay"]["before"]}}, "replay.after"),
                          ({**ok, "replay": {**ok["replay"], "after": {"file": "../x.xlsx", "content_type": XLSX}}}, "นอกชิ้นงาน"),
                          ({**ok, "replay": {**ok["replay"], "after": {"file": "none.xlsx", "content_type": XLSX}}}, "ไม่พบไฟล์"),
                          ({**ok, "replay": {**ok["replay"], "after": {"file": name}}}, "content_type"),
                          ({**ok, "source": "live", "replay": ok["replay"]}, "replay")):
            with self.assertRaises(w.BadRequest, msg=str(bad)[:80]) as e:
                w.check_request(bad, self.base)
            self.assertIn(word, str(e.exception))
        self.assertEqual(w.check_request(ok, self.base)["source"], "replay")


class BoxTests(unittest.TestCase):
    """The box on a worker: a piece with a pair sheet in, one piece per request out, nothing else touched."""

    def setUp(self):
        from anvil import worker
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.job = type("FakeJob", (), {"dir": self.dir})()
        self.run = lambda box, i, o: worker.Job._run_watch(self.job, box, i, o)
        self.box = {"label": "📄 เฝ้า", "inputs": [{"id": "in", "name": "in"}], "outputs": [{"id": "out", "name": "out"}]}
        self.ins, self.outs = {"in": self.dir / "in"}, {"out": self.dir / "out"}
        for d in (*self.ins.values(), *self.outs.values()):
            d.mkdir()
        piece = self.ins["in"] / "คู่ สนพ"
        piece.mkdir()
        (piece / "before.xlsx").write_bytes(eppo())
        (piece / "after.xlsx").write_bytes(eppo("39.49", 46345))
        self.piece = piece

    def tearDown(self):
        self.tmp.cleanup()

    def sheet(self, *reqs):
        (self.piece / "ใบคู่ต้นฉบับ.json").write_text(
            json.dumps({"format": "anvil-watch-pair/0", "watch_requests": list(reqs)}, ensure_ascii=False), encoding="utf-8")

    def req(self, wid="eppo-retail", **extra):
        return {"watch_id": wid, "source": "replay", "mode": "table", "url": "https://www.eppo.go.th/x.xlsx",
                "table": SPEC, "only": {"columns": ["RETAIL"]},
                "replay": {"before": {"file": "before.xlsx", "content_type": XLSX},
                           "after": {"file": "after.xlsx", "content_type": XLSX}}, **extra}

    def test_b1_each_request_is_a_piece_with_its_sheet_the_originals_and_values_for_the_gates(self):
        self.sheet(self.req(), self.req("same", replay={"before": {"file": "before.xlsx", "content_type": XLSX},
                                                         "after": {"file": "before.xlsx", "content_type": XLSX}}))
        self.run(self.box, self.ins, self.outs)
        out = self.outs["out"]
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ["eppo-retail", "eppo-retail.values.json", "same", "same.values.json"])
        s = json.loads((out / "eppo-retail" / "ผลเทียบ.json").read_text(encoding="utf-8"))
        self.assertEqual((s["format"], s["run_kind"], s["status"], s["cells_changed"]), ("anvil-watch/0", "replay", "changed", 1))
        self.assertEqual(s["versions"]["after"]["file_in_piece"], "ต้นฉบับ/after.xlsx")
        self.assertEqual((out / "eppo-retail" / "ต้นฉบับ" / "after.xlsx").read_bytes(), eppo("39.49", 46345))
        v = json.loads((out / "same.values.json").read_text(encoding="utf-8"))
        self.assertEqual((v["status"], v["run_kind"]), ("unchanged", "replay"), "unchanged goes out too")
        self.assertIn("eppo-retail · replay · changed", (self.dir / "log.txt").read_text(encoding="utf-8"))

    def test_b2_live_and_replay_mixed_and_live_alone_are_refused_for_now(self):
        self.sheet(self.req(), {"watch_id": "live1", "source": "live", "mode": "article", "url": "https://x.test/"})
        with self.assertRaisesRegex(RuntimeError, "ปนกัน"):
            self.run(self.box, self.ins, self.outs)
        self.sheet({"watch_id": "live1", "source": "live", "mode": "article", "url": "https://x.test/"})
        with self.assertRaisesRegex(RuntimeError, "ยังไม่เปิด"):
            self.run(self.box, self.ins, self.outs)
        self.assertEqual(list(self.outs["out"].iterdir()), [], "nothing goes out of a refused piece")

    def test_b3_a_wrong_request_stops_the_job_with_the_file_named(self):
        self.sheet(self.req(source=None))
        with self.assertRaisesRegex(RuntimeError, "ใบคู่ต้นฉบับ.json: .*source"):
            self.run(self.box, self.ins, self.outs)
        self.sheet(self.req(), self.req())
        with self.assertRaisesRegex(RuntimeError, "ซ้ำ"):
            self.run(self.box, self.ins, self.outs)
        (self.piece / "ใบคู่ต้นฉบับ.json").unlink()
        with self.assertRaisesRegex(RuntimeError, "watch_requests"):
            self.run(self.box, self.ins, self.outs)


if __name__ == "__main__":
    unittest.main()
