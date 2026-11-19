"""anvil_lint.py (phase 7 item 122): the code passes its own rules, and each rule catches what it is for."""

from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import anvil_lint as L  # noqa: E402


def hits(rule, src: str, **kw):
    tree = ast.parse(src)
    if rule is L.rule_l3:
        return rule("x.py", tree, L._reaches({"x.py": tree}))
    if rule is L.rule_l4:
        return rule("x.py", tree, L._factory_collections())
    return rule("x.py", tree)


class LintTests(unittest.TestCase):
    def test_the_code_keeps_to_the_rules(self):
        """New code that breaks a rule fails here, and so does a baseline that still counts what is fixed."""
        new, stale = L.compare(L.check(), L.load_baseline())
        self.assertEqual(new, [], "\n" + "\n".join(new))
        self.assertEqual(stale, [], "run: .venv/Scripts/python.exe anvil_lint.py --shrink\n" + "\n".join(stale))

    def test_l1_a_body_read_by_hand(self):
        src = '''
@app.post("/api/x", dependencies=[Depends(require_admin)])
def x(body: dict[str, Any] = Body(...)):
    return f(bool(body.get("move")), body["ids"])

@app.post("/api/y", dependencies=[Depends(require_admin)])
def y(body: StockDelete):
    return body.ids

def helper(name: str, body: dict[str, Any]):
    return body.get("version_id")
'''
        got = [(h.func, h.what) for h in hits(L.rule_l1, src)]
        self.assertEqual(sorted(f for f, _ in got), ["helper", "x", "x", "x"])

    def test_l2_a_route_with_no_permission_check(self):
        src = '''
@app.get("/api/a", dependencies=[Depends(require_admin)])
def a(): ...

@app.get("/api/b")
def b(member: dict = Depends(require_member)): ...

@app.get("/api/c")
@open_route("anyone: says it is ANVIL")
def c(): ...

@app.get("/api/d")
def d(): ...

@app.get("/api/e")
def e(x: str = Depends(something_else)): ...
'''
        self.assertEqual([h.func for h in hits(L.rule_l2, src)], ["d", "e"])

    def test_l3_a_team_route_that_never_checks_it_is_open(self):
        src = '''
def _helper(db, name):
    check_open(db, name)

@app.get("/api/team/flows/{name}/a")
def a(name, member=Depends(require_member)):
    check_open(get_db(), name)

@app.get("/api/team/flows/{name}/b")
def b(name, member=Depends(require_member)):
    _helper(get_db(), name)

@app.get("/api/team/flows/{name}/c")
def c(name, member=Depends(require_member)):
    return stuff(name)

@app.get("/api/team/runs/{run_id}")
def d(run_id, member=Depends(require_member)):
    return status(run_id)

@app.get("/api/team/flows")
def e(member=Depends(require_member)): ...
'''
        self.assertEqual([h.func for h in hits(L.rule_l3, src)], ["c", "d"])

    def test_l4_a_factory_collection_through_the_central_database(self):
        src = '''
def a():
    db = get_db()
    db.workers.find_one({})
    db.runs.find_one({})
    db = q.on_run(db, "r")
    db.runs.find_one({})

def b(db):
    c = store.central(db)
    c["packets"].find()
    db.jobs.find()

def c():
    get_db().jobs.find()
'''
        self.assertEqual([(h.func, h.line) for h in hits(L.rule_l4, src)], [("a", 5), ("b", 11), ("c", 15)])

    def test_l5_a_file_stored_checked_or_deleted_past_blobs_py(self):
        src = '''
import gridfs
NAMES = ("blobs.files", "blobs.chunks")

def a(db):
    return gridfs.GridFSBucket(db, bucket_name="blobs").open_download_stream_by_name("x").read()

def b(db, h, data):
    if not db["blobs.files"].find_one({"filename": h}):
        gridfs.GridFSBucket(db, bucket_name="blobs").upload_from_stream(h, data)

def c(db, h):
    """says "blobs.files" in a sentence: fine"""
    bucket = gridfs.GridFSBucket(db, bucket_name="blobs")
    bucket.delete(h)
    other.delete(h)
    return blobs.have(db, [h])
'''
        got = [(h.func, h.line) for h in hits(L.rule_l5, src)]
        self.assertEqual(got, [("<module>", 3), ("<module>", 3), ("b", 9), ("b", 10), ("c", 15)],
                         "a read (a) and another object's delete are not caught")
        self.assertEqual(L.rule_l5("anvil/blobs.py", ast.parse(src)), [], "blobs.py is where it is done")
        self.assertEqual(L.rule_l5("anvil/backup.py", ast.parse(src)), [], "backup copies the bucket as it is")

    def test_the_baseline_only_goes_down(self):
        h = [L.Hit("L1", "anvil/api.py", "f", 1, ""), L.Hit("L1", "anvil/api.py", "f", 2, "")]
        new, stale = L.compare(h, {"L1": {"anvil/api.py::f": 1}})
        self.assertEqual((len(new), stale), (1, []), "one more than the baseline allows")
        new, stale = L.compare(h[:1], {"L1": {"anvil/api.py::f": 2}})
        self.assertEqual((new, len(stale)), ([], 1), "fixed but still counted: the baseline must be lowered")
        self.assertEqual(L.shrink(h, {"L1": {"anvil/api.py::f": 1}}), {"L1": {"anvil/api.py::f": 1}}, "never raised")
        self.assertEqual(L.shrink([], {"L1": {"anvil/api.py::f": 2}}), {}, "fixed places leave the list")


if __name__ == "__main__":
    unittest.main()
