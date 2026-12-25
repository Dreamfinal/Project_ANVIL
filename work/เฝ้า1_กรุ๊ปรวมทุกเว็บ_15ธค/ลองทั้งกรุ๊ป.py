"""รันกรุ๊ปรวมทั้งกรุ๊ปบน Server ทดสอบ (ฐานข้อมูลแยก ลบทิ้งตอนจบ) ด้วยเครื่องรับงานจริงและเว็บจริง · ไม่แตะเฝ้า 1 (อ่านผังอย่างเดียว)
server/.venv/Scripts/python.exe ลองทั้งกรุ๊ป.py"""
import collections, hashlib, importlib, json, sys, unittest, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parents[1] / "server")]
from tests import test_runtime as T  # noqa: E402 - ไม่ดึงชื่อคลาสเทสต์มาไว้ในไฟล์นี้ ไม่งั้น unittest รันเทสต์ทั้งชุด
put = importlib.import_module("วางกรุ๊ป"); mem = importlib.import_module("ก๊อปถัง")


class Combo(unittest.TestCase):
    setUpClass, tearDownClass = classmethod(T.RuntimeTests.setUpClass.__func__), classmethod(T.RuntimeTests.tearDownClass.__func__)
    workers, start_named, wait = T.RuntimeTests.workers, T.RuntimeTests.start_named, T.RuntimeTests.wait

    def test_combo(self):
        name, A = "ลองรวม", self.admin
        at = f"/api/flows/{urllib.parse.quote(name)}"
        files = put.build(); doc = put.call("GET", f"/api/flows/{put.QF}")
        fake = {k: {"id": f"ag_{'0' * 15}{i}", "name": "x", "rev": "0" * 64} for i, k in enumerate(put.MAIN)}
        nodes, edges = put.plan(doc, files, fake, {"pick": "x", "sent": "y"})
        for n in nodes:
            n.get("executor", {}).pop("agent", None); n.pop("notes", None)
        keep = {"id": "end", "kind": "gate", "parent": None, "label": "ปลายทาง", "x": 0, "y": 0, "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "store"}}
        inside = {n["id"] for n in nodes}
        big = next(n for n in nodes if n["parent"] is None)
        edges = [e for e in edges if e["to"]["node"] in inside] + [{"id": "z", "from": {"node": big["id"], "port": big["outputs"][0]["id"]}, "to": {"node": "end", "port": "in"}}]
        flow = {"schema": "anvil-flow/1", "name": name, "nodes": nodes + [keep], "edges": edges}
        for fs in files.values():
            for b in fs.values():
                urllib.request.urlopen(urllib.request.Request(f"{self.url}/api/blobs/{hashlib.sha256(b).hexdigest()}", method="PUT", data=b, headers={"Content-Type": "application/octet-stream"}))
        A.json("PUT", at, flow)
        note = lambda n, t: (lambda r: (r.get("note") or r)["id"])(A.json("POST", f"{at}/notes", {"name": n, "text": t}))
        pick, sent = note("เว็บที่เปิด", "".join(f"{s}: 3\n" for s in put.NUM)), note(put.SENT, "# x\n")
        next(n for n in nodes if n["id"] == put.new_id(put.LIST))["notes"] = [{"id": pick, "mode": "code"}, {"id": sent, "mode": "code_rw"}]
        r = A.json("POST", "/api/compile", flow); print("ผังทดสอบ:", [(i["level"], i["code"]) for i in r["issues"]])
        self.workers(1, [], slots=10, args=("--no-auto-tags",))
        f_db = self.db.factory(name)
        L, M = put.new_id(put.LIST), put.new_id(put.CARD); G = put.new_id(put.G12)

        def show(what, run):
            st = self.wait(run, timeout=240, states=("finished", "stopped", "failed"))
            lst = A.json("GET", f"{at}/claim-list/{G}")
            print(f"\n{what}: {st['state']} งาน {st['jobs']} · รายชื่อ {lst['n']} เหลือ {lst['free']} · {(st.get('series') or {}).get('empty') or ''}")
            for j in f_db.jobs.find({"run_id": run, "status": {"$ne": "DONE"}}):
                print("  งานไม่จบ:", j["box"], j["status"], str(j.get("error"))[:300])
            return st, lst
        lim = lambda **k: {"at_once": 5, "feed": {"n": 1}, **k}  # noqa: E731
        st, lst = show("1 อัปเดตรายชื่อ", self.start_named(name, flow, [{"box": L, "port": "", "blank": True}], limits=lim(), range={"boxes": [L]}))
        order = [urllib.parse.urlsplit(i["key"]).netloc for i in lst["items"]]; print("ลำดับ:", order[:12]); self.assertGreater(lst["n"], 20)
        # ความจำเก่า: ข่าว 2 ตัวแรกทำไปแล้วในกรุ๊ปรายเว็บ → ก๊อปถังแล้วต้องถูกข้าม
        from anvil.memory import ENTRIES, KEYS, _kdoc_id, normalise
        c = self.db.client[self.dbname]; now = datetime.now(timezone.utc)
        site = {h: s for h, s in importlib.import_module("สร้างไฟล์").HOSTS.items()}
        for i, it in enumerate(lst["items"][:2]):
            s, h = site[urllib.parse.urlsplit(it["key"]).netloc.removeprefix("www.")], it["key"]; b = f"v2 · ข่าว {s} ที่จองแล้ว"
            c[ENTRIES].insert_one({"_id": f"me_old{i}", "bucket": b, "at": now, "flow": name, "label": "x", "fields": {"value:url": h}, "text": h, "sims": {"value:url": normalise(h)}})
            c[KEYS].insert_one({"_id": _kdoc_id(b, "value:url", normalise(h)), "bucket": b, "entry": f"me_old{i}", "at": now})
        print("ก๊อปถัง:", mem.copy(c, True), "ซ้ำ:", mem.copy(c, True))
        l2 = A.json("GET", f"{at}/claim-list/{G}"); self.assertEqual(l2["free"], lst["free"] - 2); self.assertTrue(all(i["taken"] for i in l2["items"][:2]))
        st, l3 = show("2 ทำใบข่าว 10 ข่าว", self.start_named(name, flow, [{"box": G, "port": "in", "blank": True}], limits={"at_once": 5, "feed": {"n": 10}}, range={"boxes": [M]}))
        self.assertEqual(l3["free"], l2["free"] - 10)
        show("3 อัปเดตซ้ำ (ไม่มีข่าวใหม่ = พักงาน)", self.start_named(name, flow, [{"box": L, "port": "", "blank": True}], limits=lim(), range={"boxes": [L]}))
        A.json("PUT", f"{at}/notes/{pick}", {"text": "BBC: 5\nCNA: 5\n"})
        st, l4 = show("4 เปิดแค่ BBC CNA แล้วรันทั้งกรุ๊ปครั้งเดียว", self.start_named(name, flow, [{"box": L, "port": "", "blank": True}], limits=lim(), range={"boxes": [L, M], "label": "10"}))
        print("เว็บในรายชื่อ:", {urllib.parse.urlsplit(i["key"]).netloc for i in l4["items"]}); self.assertEqual(l4["free"], 0)
        A.json("PUT", f"{at}/notes/{pick}", {"text": "BCC: 5\n"})
        show("5 Note พิมพ์ผิด", self.start_named(name, flow, [{"box": L, "port": "", "blank": True}], limits=lim(), range={"boxes": [L]}))
        boxes = {n["id"]: n["label"] for n in flow["nodes"]}
        for b, v in A.json("GET", f"{at}/stock")["boxes"].items():
            print("  ค้างอยู่ที่", boxes.get(b, b), v)
        for p in f_db.packets.find({"items.0": {"$exists": True}}):
            if p.get("route") and "พักงาน" in boxes.get(p["route"].split(">")[-1].split(":")[0], ""):
                print("  พักงาน:", p["route"], [i["name"] for i in p["items"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
