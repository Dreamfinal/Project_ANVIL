import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))  # pdf_helper

from anvil.compile import compile_flow  # noqa: E402


def box(nid, parent=None, ins=("in",), outs=("out",), **extra):
    n = {"id": nid, "kind": "box", "parent": parent, "label": nid, "x": 0, "y": 0,
         "inputs": [{"id": p, "name": p} for p in ins],
         "outputs": [{"id": p, "name": p} for p in outs]}
    n.update(extra)
    return n


def group(nid, parent=None, ins=("gin",), outs=("gout",)):
    return {"id": nid, "kind": "group", "parent": parent, "label": nid, "x": 0, "y": 0, "w": 300, "h": 200,
            "inputs": [{"id": p, "name": p} for p in ins],
            "outputs": [{"id": p, "name": p} for p in outs]}


def edge(eid, a, ap, b, bp, **extra):
    e = {"id": eid, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}
    e.update(extra)
    return e


def flow(nodes, edges):
    return {"schema": "anvil-flow/1", "name": "t", "nodes": nodes, "edges": edges}


def codes(result, level=None):
    return [i["code"] for i in result["issues"] if level is None or i["level"] == level]


def targets(result, key):
    return [(r["box"], r["port"]) for r in result["routes"].get(key, [])]


class CompileTests(unittest.TestCase):
    def test_simple_chain(self):
        r = compile_flow(flow([box("a"), box("b"), box("c")],
                              [edge("e1", "a", "out", "b", "in"), edge("e2", "b", "out", "c", "in")]))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(targets(r, "a:out"), [("b", "in")])
        self.assertEqual(targets(r, "b:out"), [("c", "in")])
        self.assertEqual(r["entries"], ["a"])
        self.assertEqual(r["sinks"], ["c:out"])

    def test_group_to_group_flattens_to_inner_first_and_last_boxes(self):
        # A (group: a1 -> a2) -> B (group: b1 -> ... -> b20) -> x
        nodes = [group("A"), box("a1", "A"), box("a2", "A"), group("B")]
        edges = [edge("A1", "A", "gin", "a1", "in"), edge("A2", "a1", "out", "a2", "in"),
                 edge("A3", "a2", "out", "A", "gout"), edge("AB", "A", "gout", "B", "gin")]
        for i in range(1, 21):
            nodes.append(box(f"b{i}", "B"))
            if i > 1:
                edges.append(edge(f"B{i}", f"b{i-1}", "out", f"b{i}", "in"))
        edges += [edge("Bin", "B", "gin", "b1", "in"), edge("Bout", "b20", "out", "B", "gout")]
        nodes.append(box("x"))
        edges.append(edge("Bx", "B", "gout", "x", "in"))
        r = compile_flow(flow(nodes, edges))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(targets(r, "a2:out"), [("b1", "in")])
        self.assertEqual(r["routes"]["a2:out"][0]["via"], ["A3", "AB", "Bin"])
        self.assertEqual(targets(r, "b20:out"), [("x", "in")])
        self.assertEqual(r["boxes"]["b7"]["path"], ["B"])
        self.assertEqual(r["sinks"], ["x:out"])

    def test_nested_groups_three_levels(self):
        nodes = [box("src"), group("G1"), group("G2", "G1"), group("G3", "G2"), box("deep", "G3"), box("dst")]
        edges = [edge("e1", "src", "out", "G1", "gin"), edge("e2", "G1", "gin", "G2", "gin"),
                 edge("e3", "G2", "gin", "G3", "gin"), edge("e4", "G3", "gin", "deep", "in"),
                 edge("e5", "deep", "out", "G3", "gout"), edge("e6", "G3", "gout", "G2", "gout"),
                 edge("e7", "G2", "gout", "G1", "gout"), edge("e8", "G1", "gout", "dst", "in")]
        r = compile_flow(flow(nodes, edges))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(targets(r, "src:out"), [("deep", "in")])
        self.assertEqual(targets(r, "deep:out"), [("dst", "in")])
        self.assertEqual(r["boxes"]["deep"]["path"], ["G1", "G2", "G3"])

    def test_mixed_group_and_plain_box_fan_out(self):
        # one output feeds a group and a plain box at the same time
        nodes = [box("a"), group("G"), box("g1", "G"), box("b")]
        edges = [edge("e1", "a", "out", "G", "gin"), edge("e2", "G", "gin", "g1", "in"),
                 edge("e3", "a", "out", "b", "in")]
        r = compile_flow(flow(nodes, edges))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(targets(r, "a:out"), [("b", "in"), ("g1", "in")])

    def test_group_port_fans_out_inside(self):
        nodes = [box("a"), group("G"), box("x", "G"), box("y", "G")]
        edges = [edge("e1", "a", "out", "G", "gin"), edge("e2", "G", "gin", "x", "in"),
                 edge("e3", "G", "gin", "y", "in")]
        r = compile_flow(flow(nodes, edges))
        self.assertEqual(targets(r, "a:out"), [("x", "in"), ("y", "in")])

    def test_fan_in(self):
        r = compile_flow(flow([box("a"), box("b"), box("c")],
                              [edge("e1", "a", "out", "c", "in"), edge("e2", "b", "out", "c", "in")]))
        self.assertTrue(r["ok"])
        self.assertEqual(r["entries"], ["a", "b"])

    def test_group_pass_through_inside(self):
        nodes = [box("a"), group("G"), box("b")]
        edges = [edge("e1", "a", "out", "G", "gin"), edge("e2", "G", "gin", "G", "gout"),
                 edge("e3", "G", "gout", "b", "in")]
        r = compile_flow(flow(nodes, edges))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(targets(r, "a:out"), [("b", "in")])

    def test_pipe_crossing_group_border_is_rejected(self):
        nodes = [box("a"), group("G"), box("inside", "G")]
        r = compile_flow(flow(nodes, [edge("e1", "a", "out", "inside", "in")]))
        self.assertFalse(r["ok"])
        self.assertIn("EDGE_SCOPE", codes(r, "error"))

    def test_wrong_direction_is_rejected(self):
        r = compile_flow(flow([box("a"), box("b")], [edge("e1", "a", "in", "b", "in")]))
        self.assertIn("EDGE_DIRECTION", codes(r, "error"))

    def test_dead_end_at_group_port(self):
        nodes = [box("a"), group("G"), box("g1", "G")]
        r = compile_flow(flow(nodes, [edge("e1", "a", "out", "G", "gin")]))
        self.assertIn("DEAD_END", codes(r, "warning"))
        self.assertEqual(r["routes"].get("a:out"), None)

    def test_loop_back_with_and_without_limit(self):
        nodes = [box("writer", outs=("draft",)), box("referee", outs=("pass", "fail"))]
        no_limit = compile_flow(flow(nodes, [edge("e1", "writer", "draft", "referee", "in"),
                                             edge("e2", "referee", "fail", "writer", "in")]))
        self.assertIn("LOOP_NO_LIMIT", codes(no_limit, "warning"))
        self.assertTrue(no_limit["ok"])
        limited = compile_flow(flow(nodes, [edge("e1", "writer", "draft", "referee", "in"),
                                            edge("e2", "referee", "fail", "writer", "in", maxHops=3)]))
        self.assertIn("LOOP", codes(limited, "info"))
        self.assertEqual(limited["routes"]["referee:fail"][0]["maxHops"], 3)
        self.assertEqual(limited["sinks"], ["referee:pass"])

    def test_group_port_loop_without_box(self):
        nodes = [box("a"), group("G")]
        edges = [edge("e1", "a", "out", "G", "gin"), edge("e2", "G", "gin", "G", "gout"),
                 edge("e3", "G", "gout", "G", "gin")]
        r = compile_flow(flow(nodes, edges))
        self.assertIn("GROUP_LOOP", codes(r, "error"))

    def test_parent_cycle_and_bad_refs(self):
        nodes = [group("G1", "G2"), group("G2", "G1"), box("a", "nope")]
        r = compile_flow(flow(nodes, [edge("e1", "a", "out", "zzz", "in")]))
        c = codes(r, "error")
        self.assertIn("PARENT_CYCLE", c)
        self.assertIn("PARENT_MISSING", c)
        self.assertIn("EDGE_NODE", c)

    def test_join_never_fires_warning(self):
        nodes = [box("a"), box("j", ins=("x", "y"), trigger="join")]
        r = compile_flow(flow(nodes, [edge("e1", "a", "out", "j", "x")]))
        self.assertIn("JOIN_NEVER", codes(r, "warning"))

    def test_ai_box_requires_its_tool(self):
        ai = box("ai", executor={"type": "llm-cli", "provider": "codex", "prompt": "สรุป"}, requires=["gpu"])
        r = compile_flow(flow([ai], []))
        self.assertEqual(sorted(r["boxes"]["ai"]["requires"]), ["codex", "gpu"])
        empty = compile_flow(flow([box("ai", executor={"type": "llm-cli", "provider": "claude"})], []))
        self.assertIn("PROMPT_EMPTY", codes(empty, "warning"))
        self.assertEqual(empty["boxes"]["ai"]["requires"], ["claude"])

    def test_gates_route_like_boxes_and_know_their_upstream(self):
        g_and = {"id": "and1", "kind": "gate", "parent": "G", "label": "AND", "x": 0, "y": 0,
                 "gate": {"type": "and", "mode": "all"},
                 "inputs": [{"id": "a", "name": "a"}, {"id": "b", "name": "b"}], "outputs": [{"id": "out", "name": "out"}]}
        nodes = [box("src"), box("tr"), box("img"), group("G"), g_and, box("asm")]
        edges = [edge("e1", "src", "out", "tr", "in"), edge("e2", "src", "out", "img", "in"),
                 edge("e3", "tr", "out", "G", "gin"), edge("e4", "G", "gin", "and1", "a"),
                 edge("e5", "img", "out", "and1", "b"),  # crosses the group border: must be rejected
                 edge("e6", "and1", "out", "G", "gout"), edge("e7", "G", "gout", "asm", "in")]
        bad = compile_flow(flow(nodes, edges))
        self.assertIn("EDGE_SCOPE", codes(bad, "error"))
        g_and["parent"] = None
        nodes = [box("src"), box("tr"), box("img"), g_and, box("asm")]
        edges = [edge("e1", "src", "out", "tr", "in"), edge("e2", "src", "out", "img", "in"),
                 edge("e3", "tr", "out", "and1", "a"), edge("e5", "img", "out", "and1", "b"),
                 edge("e6", "and1", "out", "asm", "in")]
        r = compile_flow(flow(nodes, edges))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(targets(r, "tr:out"), [("and1", "a")])
        self.assertEqual(targets(r, "and1:out"), [("asm", "in")])
        self.assertEqual(r["upstream"]["and1"], ["img", "src", "tr"])
        self.assertEqual(r["gates"]["and1"]["type"], "and")

    def test_gate_ports_and_config_are_checked(self):
        def gate(gtype, ins, outs, **cfg):
            return {"id": "g", "kind": "gate", "parent": None, "label": "g", "x": 0, "y": 0, "gate": {"type": gtype, **cfg},
                    "inputs": [{"id": p, "name": p} for p in ins], "outputs": [{"id": p, "name": p} for p in outs]}
        self.assertIn("GATE_INPUTS", codes(compile_flow(flow([gate("or", ["a"], ["out"])], [])), "error"))
        self.assertIn("GATE_PORTS", codes(compile_flow(flow([gate("buffer", ["in"], ["out"], size=3)], [])), "error"))
        self.assertIn("GATE_CONFIG", codes(compile_flow(flow([gate("buffer", ["in", "release"], ["out"], size=0)], [])), "error"))
        self.assertIn("GATE_CONFIG", codes(compile_flow(flow([gate("clock", [], ["tick"], daily="25:00")], [])), "error"))
        ok = compile_flow(flow([gate("clock", [], ["tick"], daily="06:00"), box("b")], [edge("e", "g", "tick", "b", "in")]))
        self.assertTrue(ok["ok"], ok["issues"])

    def test_timer_weekdays_are_checked(self):
        def clock(**cfg):
            g = {"id": "g", "kind": "gate", "parent": None, "label": "g", "x": 0, "y": 0,
                 "gate": {"type": "clock", "daily": "06:00", **cfg}, "inputs": [], "outputs": [{"id": "tick", "name": "tick"}]}
            return compile_flow(flow([g, box("b")], [edge("e", "g", "tick", "b", "in")]))
        for bad in ([], [7], [-1], ["1"], [True], "0,1"):
            self.assertIn("GATE_CONFIG", codes(clock(days=bad), "error"), bad)
        self.assertTrue(clock(days=[0, 1, 2, 3, 4])["ok"])
        self.assertTrue(clock()["ok"])


SHA = "a" * 64


class AttachedTests(unittest.TestCase):
    """Phase 3: what a box has attached (Agent / Python / Agent + Python)."""

    def one(self, executor):
        return compile_flow(flow([box("b", executor=executor)], []))

    def test_nothing_attached_is_a_warning_and_passes_through(self):
        r = self.one({"type": "none"})
        self.assertTrue(r["ok"])
        self.assertIn("NOTHING_ATTACHED", codes(r, "warning"))

    def test_agent_needs_agents_md(self):
        self.assertIn("AGENTS_MD_EMPTY", codes(self.one({"type": "agent", "agents_md": "  \n"}), "error"))
        r = self.one({"type": "agent", "agents_md": "# หน้าที่\nสรุปข่าว\n"})
        self.assertTrue(r["ok"], r["issues"])
        import hashlib
        self.assertEqual(r["boxes"]["b"]["files"], {"AGENTS.md": hashlib.sha256("# หน้าที่\nสรุปข่าว\n".encode()).hexdigest()})
        self.assertEqual(r["boxes"]["b"]["requires"], ["codex"], "agent boxes go to machines that have the AI tool")

    def test_very_long_agents_md_warns(self):
        self.assertIn("AGENTS_MD_LONG", codes(self.one({"type": "agent", "agents_md": "x" * 70_000}), "warning"))

    def test_python_needs_scripts_and_a_main_file(self):
        self.assertIn("SCRIPTS_EMPTY", codes(self.one({"type": "python", "scripts": []}), "error"))
        s = [{"name": "ทำงาน.py", "sha256": SHA, "size": 10}]
        self.assertIn("SCRIPT_MAIN", codes(self.one({"type": "python", "scripts": s}), "error"))
        self.assertIn("SCRIPT_MAIN", codes(self.one({"type": "python", "scripts": s, "main": "อื่น.py"}), "error"))
        r = self.one({"type": "python", "scripts": s, "main": "ทำงาน.py"})
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(r["boxes"]["b"]["files"], {"ทำงาน.py": SHA})
        self.assertEqual(r["boxes"]["b"]["requires"], [], "python boxes need no AI tool")

    def test_script_names_are_checked(self):
        for bad in ("../x.py", "a/b.py", "notes.txt", ".py "):
            r = self.one({"type": "python", "scripts": [{"name": bad, "sha256": SHA}], "main": bad})
            self.assertIn("SCRIPT_NAME", codes(r, "error"), bad)
        r = self.one({"type": "python", "main": "a.py",
                      "scripts": [{"name": "a.py", "sha256": SHA}, {"name": "A.py", "sha256": SHA}]})
        self.assertIn("SCRIPT_DUP", codes(r, "error"))
        r = self.one({"type": "python", "main": "a.py", "scripts": [{"name": "a.py", "sha256": "nope"}]})
        self.assertIn("SCRIPT_FILE", codes(r, "error"))

    def test_agent_python_needs_both(self):
        s = [{"name": "ปรับขนาด.py", "sha256": SHA}]
        self.assertIn("AGENTS_MD_EMPTY", codes(self.one({"type": "agent-python", "scripts": s}), "error"))
        self.assertIn("SCRIPTS_EMPTY", codes(self.one({"type": "agent-python", "agents_md": "ทำรูป"}), "error"))
        r = self.one({"type": "agent-python", "agents_md": "ทำรูป", "scripts": s, "provider": "claude"})
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(sorted(r["boxes"]["b"]["files"]), ["AGENTS.md", "ปรับขนาด.py"])
        self.assertEqual(r["boxes"]["b"]["requires"], ["claude"])

    def test_older_box_kinds_still_compile(self):
        for ex in ({"type": "passthrough"}, {"type": "script", "command": "python x.py"},
                   {"type": "llm-cli", "provider": "codex", "prompt": "x"}):
            self.assertTrue(self.one(ex)["ok"], ex)


class RoleTests(unittest.TestCase):
    """Phase 3 step 5: a box is Work (makes things, the default) or QC (checks and gives a score)."""

    def test_work_and_qc(self):
        for ex in ({"type": "agent", "agents_md": "x"}, {"type": "agent", "agents_md": "x", "role": "work"},
                   {"type": "agent", "agents_md": "x", "role": "qc"},
                   {"type": "python", "role": "qc", "main": "a.py", "scripts": [{"name": "a.py", "sha256": SHA}]}):
            r = compile_flow(flow([box("b", executor=ex)], []))
            self.assertTrue(r["ok"], (ex, r["issues"]))
        for ex in ({"type": "agent", "agents_md": "x", "role": "boss"}, {"type": "none", "role": "qc"}):
            self.assertIn("ROLE", codes(compile_flow(flow([box("b", executor=ex)], [])), "error"), ex)

    def test_internet_switch(self):
        ok = compile_flow(flow([box("b", executor={"type": "agent", "agents_md": "x", "internet": True})], []))
        self.assertTrue(ok["ok"], ok["issues"])
        self.assertIn("INTERNET", codes(compile_flow(flow([box("b", executor={"type": "agent", "agents_md": "x",
                                                                               "internet": "yes"})], [])), "error"))
        self.assertIn("INTERNET_UNUSED", codes(compile_flow(flow([box("b", executor={"type": "none", "internet": True})], [])),
                                                "warning"))

    def test_reading_the_tokens_an_ai_tool_used(self):
        from anvil.worker import check_qc_scores, claude_tokens, codex_tokens, QcNoScore
        self.assertEqual(codex_tokens("codex\nสวัสดี\ntokens used\n17,925\nสวัสดี\n"), 17925)
        self.assertEqual(codex_tokens("tokens used\n10\n...\ntokens used\n1,234\n"), 1234, "the last one counts")
        self.assertIsNone(codex_tokens("no numbers here"))
        self.assertEqual(claude_tokens('{"result": "x", "usage": {"input_tokens": 10, "output_tokens": 5, '
                                       '"cache_read_input_tokens": 100}}'), 115)
        self.assertIsNone(claude_tokens("not json"))
        self.assertEqual(check_qc_scores({"o": [{"items": [{"name": "a"}], "data": {"values": {"score": 82}}}]}), [82.0])
        for bad in ({}, {"o": [{"items": [{"name": "a"}], "data": None}]},
                    {"o": [{"items": [{"name": "a"}], "data": {"values": {"score": True}}}]},
                    {"o": [{"items": [{"name": "a"}], "data": {"values": {"score": "8"}}}]},
                    {"o": [{"items": [{"name": "a"}], "data": {"values": {"score": 101}}}]},
                    {"o": [{"items": [{"name": "a"}], "data": {"values": {"score": -1}}}]}):
            with self.assertRaises(QcNoScore):
                check_qc_scores(bad)


class ExampleTests(unittest.TestCase):
    """Phase 3 step 4: example files (md, txt, pdf, jpg, png) given to an agent."""

    def one(self, examples, type_="agent"):
        return compile_flow(flow([box("b", executor={"type": type_, "agents_md": "ทำงาน", "examples": examples,
                                                     "scripts": [{"name": "x.py", "sha256": SHA}]})], []))

    def test_every_kind_is_versioned_with_the_box(self):
        T = "b" * 64
        ex = [{"name": n, "sha256": SHA, "size": 10} for n in ("ข่าว.md", "a.txt", "รูป.JPG", "b.jpeg", "c.png")]
        ex.append({"name": "คู่มือ.pdf", "sha256": SHA, "size": 10, "text": {"sha256": T, "size": 5, "pages": 1, "words": 2}})
        for t in ("agent", "agent-python"):
            r = self.one(ex, t)
            self.assertTrue(r["ok"], r["issues"])
            files = r["boxes"]["b"]["files"]
            self.assertEqual(files["ตัวอย่าง/คู่มือ.pdf.txt"], T, "the PDF's text is versioned too")
            self.assertEqual(sorted(k for k in files if k.startswith("ตัวอย่าง/")),
                             sorted([f"ตัวอย่าง/{e['name']}" for e in ex] + ["ตัวอย่าง/คู่มือ.pdf.txt"]))
        from anvil.compile import file_refs
        refs = file_refs({"type": "agent", "examples": ex})
        self.assertEqual([x["sha256"] for x in refs].count(T), 1, "publish checks the PDF text is uploaded")
        self.assertEqual(file_refs({"type": "python", "examples": ex, "scripts": []}), [], "python boxes have no examples")

    def test_names_and_kinds_are_checked(self):
        for bad, code in (("../x.md", "EXAMPLE_NAME"), ("a/b.md", "EXAMPLE_NAME"), ("a,b.png", "EXAMPLE_NAME"),
                          (".md ", "EXAMPLE_NAME"), ("x.docx", "EXAMPLE_TYPE"), ("x", "EXAMPLE_TYPE")):
            self.assertIn(code, codes(self.one([{"name": bad, "sha256": SHA}]), "error"), bad)
        self.assertIn("EXAMPLE_FILE", codes(self.one([{"name": "a.md", "sha256": "nope"}]), "error"))
        self.assertIn("EXAMPLE_DUP", codes(self.one([{"name": "a.md", "sha256": SHA}, {"name": "A.MD", "sha256": SHA}]), "error"))
        # a PDF's text file name may not clash with another example
        clash = [{"name": "a.pdf", "sha256": SHA, "text": {"sha256": SHA}}, {"name": "a.pdf.txt", "sha256": SHA}]
        self.assertIn("EXAMPLE_DUP", codes(self.one(clash), "error"))

    def test_many_or_big_examples_warn(self):
        self.assertNotIn("EXAMPLES_BIG", codes(self.one([{"name": f"{i}.md", "sha256": SHA, "size": 100} for i in range(5)])))
        self.assertIn("EXAMPLES_BIG", codes(self.one([{"name": f"{i}.md", "sha256": SHA, "size": 100} for i in range(11)]), "warning"))
        self.assertIn("EXAMPLES_BIG", codes(self.one([{"name": "big.png", "sha256": SHA, "size": 11 * 1024 * 1024}]), "warning"))
        self.assertIn("EXAMPLES_TOO_MANY", codes(self.one([{"name": f"{i}.md", "sha256": SHA} for i in range(51)]), "error"))

    def test_pdf_text_is_read_out(self):
        from anvil.examples import pdf_text
        from pdf_helper import tiny_pdf
        r = pdf_text(tiny_pdf("Hello ANVIL"))
        self.assertEqual((r["pages"], r["words"]), (1, 2))
        self.assertIn("Hello ANVIL", r["text"])
        with self.assertRaises(ValueError):
            pdf_text(b"not a pdf")


class PackageTests(unittest.TestCase):
    """Phase 3 step 3: packages the scripts import → only machines that have them take the job."""

    def test_finds_packages_but_not_stdlib_own_scripts_or_optional_imports(self):
        from anvil.pyscan import needed_packages
        src = (
            "import os, json\nimport numpy as np\nfrom PIL import Image\nfrom helper import go\n"
            "from . import local\nimport yaml.constructor\nfrom __future__ import annotations\n"
            "try:\n    import ujson\nexcept ImportError:\n    ujson = None\n"
            "try:\n    import requests\nfinally:\n    pass\n"
            "def f():\n    import pandas\n"
        )
        got = needed_packages({"หลัก.py": src, "helper.py": "import re\n"})
        self.assertEqual(got, ["PIL", "numpy", "pandas", "requests", "yaml"])

    def test_broken_script_still_scanned_line_by_line(self):
        from anvil.pyscan import needed_packages
        self.assertEqual(needed_packages({"x.py": "import cv2, sys\nfrom bs4 import X\ndef (:\n"}), ["bs4", "cv2"])

    def test_pip_names_for_the_usual_packages(self):
        from anvil.pyscan import pip_name
        self.assertEqual((pip_name("PIL"), pip_name("cv2"), pip_name("numpy")), ("pillow", "opencv-python", "numpy"))

    def test_this_machine_lists_its_packages(self):
        from anvil.pyscan import installed_packages
        got = installed_packages()
        self.assertIn("anvil", got, "a package on sys.path is listed")
        self.assertNotIn("json", got, "the standard library is not listed")

    def test_packages_become_machine_needs(self):
        s = [{"name": "a.py", "sha256": SHA}]
        r = compile_flow(flow([box("b", executor={"type": "python", "scripts": s, "main": "a.py",
                                                  "packages": ["PIL", "numpy"]}, requires=["gpu"])], []))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(r["boxes"]["b"]["requires"], ["gpu", "py:PIL", "py:numpy"])
        r = compile_flow(flow([box("b", executor={"type": "agent-python", "agents_md": "x", "scripts": s,
                                                  "packages": ["PIL"]})], []))
        self.assertEqual(r["boxes"]["b"]["requires"], ["codex", "py:PIL"])
        r = compile_flow(flow([box("b", executor={"type": "python", "scripts": s, "main": "a.py",
                                                  "packages": ["bad name"]})], []))
        self.assertIn("PACKAGE_NAME", codes(r, "error"))


class ReadReceiptTests(unittest.TestCase):
    """Read check layer 2: the worker picks lines and checks the agent's receipt."""

    MD = "# หน้าที่\nสรุปข่าว\n\n## ขั้นตอน\n" + "\n".join(f"ข้อ {i}" for i in range(1, 27)) + "\n# ข้อห้าม\nห้ามเดา\n"

    def setUp(self):
        import tempfile
        from pathlib import Path
        from anvil import worker
        self.w = worker
        self.lines = worker.md_lines(self.MD)
        self.path = Path(tempfile.mkdtemp()) / worker.RECEIPT

    def write(self, lines, heads):
        import json
        self.path.write_text(json.dumps({"บรรทัด": lines, "หัวข้อ": heads}, ensure_ascii=False), encoding="utf-8")

    def test_picks_one_filled_line_from_each_third(self):
        import random
        for seed in range(50):
            got = self.w.pick_check_lines(self.lines, random.Random(seed))
            self.assertEqual(len(got), 3)
            self.assertTrue(all(self.lines[n - 1].strip() for n in got), "never a blank line")
            n = len(self.lines)
            self.assertLess(got[0], got[1])
            self.assertLess(got[1], got[2])
            self.assertLessEqual(got[0], n // 2)
            self.assertGreater(got[2], n // 2)
        self.assertEqual(self.w.pick_check_lines(["a", "", "b"]), [1, 3], "short files: every filled line")

    def test_matching_receipt_passes(self):
        check = [2, 15, 32]
        self.write({str(n): self.lines[n - 1] for n in check}, ["หน้าที่", "ขั้นตอน", "ข้อห้าม"])
        r = self.w.check_receipt(self.path, self.lines, check)
        self.assertEqual(r, {"ok": True, "lines": check, "headings": 3})

    def test_small_copy_differences_are_accepted(self):
        check = [2, 15]
        self.write({"2": "  สรุปข่าว ", "15": f"15 | {self.lines[14]}"}, ["# หน้าที่", "## ขั้นตอน", "ข้อห้าม"])
        self.assertTrue(self.w.check_receipt(self.path, self.lines, check)["ok"])

    def test_wrong_line_missing_heading_or_no_file_fails(self):
        check = [2, 15]
        self.write({"2": "สรุปข่าว", "15": "ข้ออื่น"}, ["หน้าที่", "ขั้นตอน", "ข้อห้าม"])
        with self.assertRaisesRegex(self.w.ReadCheckFailed, "บรรทัด 15"):
            self.w.check_receipt(self.path, self.lines, check)
        self.write({"2": "สรุปข่าว", "15": self.lines[14]}, ["หน้าที่", "ขั้นตอน"])
        with self.assertRaisesRegex(self.w.ReadCheckFailed, "ข้อห้าม"):
            self.w.check_receipt(self.path, self.lines, check)
        self.path.unlink()
        with self.assertRaisesRegex(self.w.ReadCheckFailed, "ไม่ได้เขียน"):
            self.w.check_receipt(self.path, self.lines, check)

    def test_file_without_headings_needs_an_empty_list(self):
        lines = ["ทำงาน", "ส่งผล"]
        self.write({"1": "ทำงาน"}, [])
        self.assertTrue(self.w.check_receipt(self.path, lines, [1])["ok"])
        self.write({"1": "ทำงาน"}, ["ทำงาน"])
        with self.assertRaises(self.w.ReadCheckFailed):
            self.w.check_receipt(self.path, lines, [1])


class TimerNextFire(unittest.TestCase):
    """_next_due works in the server's local time; 6 Nov 2026 is a Friday (weekday 4)."""

    @staticmethod
    def at(day, hh, mm=0):
        from datetime import datetime
        return datetime(2026, 11, day, hh, mm).astimezone()

    def nxt(self, cfg, after):
        from anvil.gates import _next_due
        return _next_due(cfg, after).astimezone()

    def test_daily_every_day(self):
        self.assertEqual(self.nxt({"daily": "06:00"}, self.at(6, 10)), self.at(7, 6))
        self.assertEqual(self.nxt({"daily": "06:00"}, self.at(6, 5)), self.at(6, 6))

    def test_daily_weekdays_skip_the_weekend(self):
        weekdays = {"daily": "06:00", "days": [0, 1, 2, 3, 4]}
        self.assertEqual(self.nxt(weekdays, self.at(6, 10)), self.at(9, 6))   # Fri 10:00 -> Mon 06:00
        self.assertEqual(self.nxt(weekdays, self.at(6, 5)), self.at(6, 6))    # Fri 05:00 -> Fri 06:00

    def test_daily_once_a_week(self):
        monday = {"daily": "08:00", "days": [0]}
        self.assertEqual(self.nxt(monday, self.at(9, 9)), self.at(16, 8))     # Mon after 08:00 -> next Mon
        self.assertEqual(self.nxt(monday, self.at(7, 12)), self.at(9, 8))     # Sat -> Mon

    def test_every_minutes_only_on_chosen_days(self):
        weekdays = {"every_minutes": 30, "days": [0, 1, 2, 3, 4]}
        self.assertEqual(self.nxt(weekdays, self.at(6, 10)), self.at(6, 10, 30))
        self.assertEqual(self.nxt(weekdays, self.at(6, 23, 50)), self.at(9, 0))  # crosses into Sat -> Mon 00:00
        self.assertEqual(self.nxt({"every_minutes": 30}, self.at(6, 23, 50)), self.at(7, 0, 20))

    def test_large_flow(self):
        nodes, edges = [], []
        for i in range(2000):
            nodes.append(box(f"n{i}"))
            if i:
                edges.append(edge(f"e{i}", f"n{i-1}", "out", f"n{i}", "in"))
        r = compile_flow(flow(nodes, edges))
        self.assertTrue(r["ok"])
        self.assertEqual(r["entries"], ["n0"])
        self.assertEqual(r["sinks"], ["n1999:out"])


if __name__ == "__main__":
    unittest.main()
