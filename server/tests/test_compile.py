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

    def test_start_box_that_also_gets_pieces_sent_back(self):
        # a takes new pieces on "new" and pieces sent back by b on "back": a is still where a run starts
        r = compile_flow(flow([box("a", ins=("new", "back")), box("b", outs=("out", "again"))],
                              [edge("e1", "a", "out", "b", "in"), edge("e2", "b", "again", "a", "back", maxHops=2)]))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(r["entries"], ["a"])
        self.assertEqual(r["entry_ports"], ["a:new"])
        # a box waiting for all its ports ("join") with one port piped is not a start box
        r = compile_flow(flow([box("s"), box("j", ins=("x", "y"), trigger="join")], [edge("e1", "s", "out", "j", "x")]))
        self.assertEqual(r["entries"], ["s"])
        self.assertEqual(r["entry_ports"], ["s:in"])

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

    def test_port_file_format(self):
        # owner 9 Nov 2026: a port says what kind of file goes through it (md, pdf, jpg …); none = any
        b = box("a")
        b["outputs"] = [{"id": "out", "name": "รายงาน", "format": "PDF"}, {"id": "o2", "name": "อื่น"}]
        b["inputs"] = [{"id": "in", "name": "เบาะแส", "format": "md"}]
        r = compile_flow(flow([b], []))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual([p.get("format") for p in r["boxes"]["a"]["outputs"]], ["pdf", None])
        self.assertEqual(r["boxes"]["a"]["inputs"][0]["format"], "md")
        b["outputs"][0]["format"] = "p d f"
        self.assertIn("PORT_FORMAT", codes(compile_flow(flow([b], [])), "error"))

    def test_output_says_when_and_where_it_goes(self):
        # owner 18 Nov 2026: a desk head picks which reporter gets each story (the team kept the list in a Note).
        # An output carries its ➡ ส่งเมื่อ… and the next stops read off the pipes, through a group's ports too
        agent = {"type": "agent", "agents_md": "# งาน\nแจกข่าว\n"}
        head = box("head", outs=("pol", "eco", "end"), executor=agent)
        head["outputs"][0]["when"] = "  ข่าวสภา เลือกตั้ง "
        head["outputs"][1]["when"] = "หุ้น ค่าเงิน"
        head["outputs"][2]["when"] = "ไม่ใช่ข่าว"
        r1, r2 = box("r1", label="นักข่าวการเมือง"), box("r2", parent="G", label="นักข่าวเศรษฐกิจ")
        nodes = [head, r1, group("G"), r2]
        edges = [edge("e1", "head", "pol", "r1", "in"), edge("e2", "head", "eco", "G", "gin"), edge("e3", "G", "gin", "r2", "in")]
        r = compile_flow(flow(nodes, edges))
        self.assertTrue(r["ok"], r["issues"])
        outs = {p["id"]: p for p in r["boxes"]["head"]["outputs"]}
        self.assertEqual(outs["pol"]["when"], "ข่าวสภา เลือกตั้ง", "trimmed")
        self.assertEqual(outs["pol"]["to"], ["นักข่าวการเมือง"])
        self.assertEqual(outs["eco"]["to"], ["นักข่าวเศรษฐกิจ"], "through the group's port")
        self.assertEqual(outs["end"]["to"], [], "no pipe: the end of the line")
        self.assertNotIn("PORT_WHEN_MISSING", codes(r))
        # some ways said, one not: the AI would pick that one by its name alone
        del head["outputs"][2]["when"]
        r = compile_flow(flow(nodes, edges))
        self.assertEqual([i["message"] for i in r["issues"] if i["code"] == "PORT_WHEN_MISSING"],
                         ['กล่อง head: ช่องส่ง end ยังไม่ได้เขียน "ส่งเมื่อ…" AI จะเลือกช่องนี้จากชื่ออย่างเดียว'])
        # … unless that one is the way broken work leaves (the box does not choose it)
        head["on_fail"] = "end"
        self.assertNotIn("PORT_WHEN_MISSING", codes(compile_flow(flow(nodes, edges))))
        del head["on_fail"]
        # no "ส่งเมื่อ" at all is as before: no warning
        for p in head["outputs"]:
            p.pop("when", None)
        self.assertNotIn("PORT_WHEN_MISSING", codes(compile_flow(flow(nodes, edges))))
        # a wrong value is refused, not guessed
        for bad in (["ข่าว"], 5, "ก" * 301):
            head["outputs"][0]["when"] = bad
            self.assertIn("PORT_WHEN", codes(compile_flow(flow(nodes, edges)), "error"), bad)
        head["outputs"][0].pop("when")
        head["inputs"][0]["when"] = "ข่าว"
        self.assertIn("PORT_WHEN_IN", codes(compile_flow(flow(nodes, edges)), "error"))

    def test_box_before_a_switch_is_told_its_ways(self):
        # phase 7 item 244 (owner 1 Dec 2026, "เพิ่ม หลังติดตั้ง Nu"): each way of a ⑂ แยกทาง says when to take it; the box
        # whose output goes into the gate (through a group's port too) gets the ways, for its AI and its rules
        from anvil.worker import form_block
        agent = {"type": "agent", "agents_md": "# งาน\nแจกข่าว\n"}
        head = box("head", outs=("order", "hold"), executor=agent)
        sw = {"id": "sw", "kind": "gate", "parent": "G", "label": "⑂ นักเขียน", "x": 0, "y": 0,
              "gate": {"type": "switch", "field": "นักเขียน"}, "inputs": [{"id": "in", "name": "เข้า"}],
              "outputs": [{"id": "a", "name": "Toh", "when": "  ค่าเงิน "}, {"id": "b", "name": "Joey"},
                          {"id": "other", "name": "ไม่ตรงทางไหน"}]}
        nodes = [head, group("G"), sw, box("ta", parent="G"), box("tb", parent="G"), box("h")]
        edges = [edge("e1", "head", "order", "G", "gin"), edge("e2", "G", "gin", "sw", "in"), edge("e3", "sw", "a", "ta", "in"),
                 edge("e4", "sw", "b", "tb", "in"), edge("e5", "sw", "other", "G", "gout"), edge("e7", "G", "gout", "h", "in"),
                 edge("e6", "head", "hold", "h", "in")]
        r = compile_flow(flow(nodes, edges))
        self.assertTrue(r["ok"], r["issues"])
        outs = {p["id"]: p for p in r["boxes"]["head"]["outputs"]}
        self.assertEqual(outs["order"]["ways"], {"gate": "⑂ นักเขียน", "field": "นักเขียน", "other": "ไม่ตรงทางไหน",
                                                 "ways": [{"name": "Toh", "when": "ค่าเงิน"}, {"name": "Joey"}]})
        self.assertNotIn("ways", outs["hold"], "a port that goes to no ⑂ has none")
        text = form_block("head", ["order", "hold"], False, {"order": outs["order"]["ways"]})
        self.assertIn('  - "Toh" · ส่งเมื่อ: ค่าเงิน\n', text)
        self.assertIn('  - "Joey"\n', text)
        self.assertIn('ไปทาง "ไม่ตรงทางไหน"', text)
        self.assertEqual(form_block("head", ["order"], False), form_block("head", ["order"], False, {}), "no ⑂: as before")
        for bad in (["ข่าว"], 5, "ก" * 301):
            sw["outputs"][0]["when"] = bad
            self.assertIn("PORT_WHEN", codes(compile_flow(flow(nodes, edges)), "error"), bad)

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

    def test_stickers_are_only_marks(self):
        def sticker(nid, parent=None, **s):
            return {"id": nid, "kind": "sticker", "parent": parent, "label": nid, "x": 0, "y": 0,
                    "inputs": [], "outputs": [], "sticker": {"mark": "check", **s}}
        chain = [edge("e1", "a", "out", "b", "in")]
        # stuck on the canvas and inside a group: the run is the same as without them
        r = compile_flow(flow([box("a"), box("b"), group("g", ins=(), outs=()), sticker("s1"),
                               sticker("s2", parent="g", mark="7", color="#c23b30"), sticker("s3", size=120),
                               sticker("s4", mark="note", size=300, width=500, text="ยังไม่ได้เช็ก\nบรรทัดสอง")], chain))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(sorted(r["boxes"]), ["a", "b"])
        self.assertEqual(targets(r, "a:out"), [("b", "in")])
        self.assertIn("GROUP_EMPTY", codes(r, "info"))  # a sticker is not a box inside the group
        # what a sticker may not be
        for bad in ({"mark": "star"}, {"mark": "check", "color": "red"}, {"mark": "check", "size": 2},
                    {"mark": "check", "size": 401}, {"mark": "check", "size": True}, {"mark": "check", "size": "40"},
                    {"mark": "check", "kind": "x"}, {"mark": "check", "text": "x"}, {"mark": "check", "width": 60},
                    {"mark": "note", "size": 59}, {"mark": "note", "width": 801}, {"mark": "note", "text": 5},
                    {"mark": "note", "text": "ก" * 2001}):
            n = sticker("s")
            n["sticker"] = bad
            self.assertIn("STICKER", codes(compile_flow(flow([box("a"), box("b"), n], chain)), "error"), bad)
        no_data = sticker("s")
        del no_data["sticker"]
        self.assertIn("STICKER", codes(compile_flow(flow([box("a"), box("b"), no_data], chain)), "error"))
        with_port = sticker("s")
        with_port["outputs"] = [{"id": "out", "name": "out"}]
        self.assertIn("STICKER", codes(compile_flow(flow([box("a"), box("b"), with_port], chain)), "error"))
        # no pipe reaches a sticker · it sits in a group or on the canvas · its id is its own
        r = compile_flow(flow([box("a"), box("b"), sticker("s")], [*chain, edge("e2", "s", "out", "b", "in")]))
        self.assertIn("EDGE_NODE", codes(r, "error"))
        self.assertIn("PARENT_NOT_GROUP", codes(compile_flow(flow([box("a"), box("b"), sticker("s", parent="a")], chain)), "error"))
        self.assertIn("NODE_DUP", codes(compile_flow(flow([box("a"), box("b"), sticker("a")], chain)), "error"))

    def test_ai_lock_and_one_at_a_time(self):
        """Phase 7 item 260 (owner 4 Dec 2026: "กล่องนี้จะรันแค่ 1 ต้องมีให้ติ๊ก" · "ติ๊ก lock model ด้วย"): a box's 🔒 locked
        model is kept in its spec as given; a lock that names no model, an unknown provider or field, a Claude level
        Claude Code has not, or a lock on a box that is not AI is an error · "ไม่เกิน n งาน" must be a whole number ≥ 1."""
        ai = {"type": "agent", "provider": "codex", "agents_md": "x"}
        ok = compile_flow(flow([box("a", executor=ai, ai_lock={"provider": "codex", "model": "gpt-6-luna", "effort": "high"},
                                    concurrency=1)], []))
        self.assertTrue(ok["ok"], ok["issues"])
        self.assertEqual(ok["boxes"]["a"]["ai_lock"], {"provider": "codex", "model": "gpt-6-luna", "effort": "high"})
        self.assertEqual(ok["boxes"]["a"]["concurrency"], 1)
        no_effort = compile_flow(flow([box("a", executor=ai, ai_lock={"provider": "claude", "model": "sonnet", "effort": ""})], []))
        self.assertEqual(no_effort["boxes"]["a"]["ai_lock"], {"provider": "claude", "model": "sonnet"}, "no level = the AI's own")
        self.assertNotIn("ai_lock", compile_flow(flow([box("a", executor=ai, ai_lock=None)], []))["boxes"]["a"])
        for bad in ({"provider": "codex"}, {"provider": "codex", "model": " "}, {"provider": "gemini", "model": "x"},
                    {"provider": "codex", "model": "gpt-6-luna", "temperature": 1}, {"provider": "claude", "model": "opus", "effort": "ultra"},
                    {"provider": "codex", "model": "gpt 6"}, "gpt-6-luna"):
            r = compile_flow(flow([box("a", executor=ai, ai_lock=bad)], []))
            self.assertIn("AI_LOCK", codes(r, "error"), bad)
            self.assertNotIn("ai_lock", r["boxes"]["a"])
        r = compile_flow(flow([box("a", executor={"type": "passthrough"}, ai_lock={"provider": "codex", "model": "gpt-6-luna"})], []))
        self.assertIn("AI_LOCK_NOT_AI", codes(r, "error"))
        for bad in (0, -1, 1.5, "1", True):
            r = compile_flow(flow([box("a", concurrency=bad)], []))
            self.assertIn("CONCURRENCY", codes(r, "error"), bad)
            self.assertIsNone(r["boxes"]["a"]["concurrency"], bad)

    def test_picture_hours_of_a_box_and_of_a_store(self):
        """🖼 phase 8 item 283: a whole number of hours 3–720, off unless set; a store's only among the gates."""
        ok = compile_flow(flow([box("a", picture_hours=24), {"id": "s", "kind": "gate", "parent": None, "label": "s", "x": 0, "y": 0,
                                "gate": {"type": "store", "picture_hours": 48}, "inputs": [{"id": "in", "name": "in"}],
                                "outputs": [{"id": "out", "name": "out"}]}], [edge("e", "a", "out", "s", "in")]))
        self.assertTrue(ok["ok"], ok["issues"])
        self.assertEqual((ok["boxes"]["a"]["picture_hours"], ok["gates"]["s"]["config"]["picture_hours"]), (24, 48))
        self.assertNotIn("picture_hours", compile_flow(flow([box("a")], []))["boxes"]["a"])
        for bad in (0, 2, 721, "24", True, 2.5):
            self.assertIn("PICTURE_HOURS", codes(compile_flow(flow([box("a", picture_hours=bad)], [])), "error"), bad)
        gate = {"id": "o", "kind": "gate", "parent": None, "label": "o", "x": 0, "y": 0, "gate": {"type": "or", "picture_hours": 24},
                "inputs": [{"id": "a", "name": "a"}, {"id": "b", "name": "b"}], "outputs": [{"id": "out", "name": "out"}]}
        self.assertIn("GATE_CONFIG", codes(compile_flow(flow([gate], [])), "error"))


SHA = "a" * 64


class AttachedTests(unittest.TestCase):
    """Phase 3: what a box has attached (Agent / Python / Agent + Python)."""

    def one(self, executor):
        return compile_flow(flow([box("b", executor=executor)], []))

    def test_nothing_attached_is_a_warning_and_passes_through(self):
        r = self.one({"type": "none"})
        self.assertTrue(r["ok"])
        self.assertIn("NOTHING_ATTACHED", codes(r, "warning"))

    def test_comment_boxes_are_code_only_and_collect_says_when_late_answers_have_nowhere_to_go(self):
        """💬 เปิดคำขอ / รวมคำตอบ (phase 7 item 82): code only, no AI tool needed · รวมคำตอบ without a "late" way out
        is warned that late answers have nowhere to go."""
        r = self.one({"type": "comments-open"})
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(r["boxes"]["b"]["requires"], [], "no AI tool needed")
        self.assertIn("COMMENTS_NO_LATE", codes(self.one({"type": "comments-collect"}), "warning"))
        r = compile_flow(flow([box("b", outs=("out", "pending", "late"), executor={"type": "comments-collect"})], []))
        self.assertTrue(r["ok"], r["issues"])
        self.assertNotIn("COMMENTS_NO_LATE", codes(r))
        # phase 7 item 83: set to need the desk's must_ask, a box with no "ขาดผู้รับ" way out cannot be published
        self.assertIn("COMMENTS_NO_SHORT", codes(self.one({"type": "comments-open", "require_must_ask": True}), "error"))
        r = compile_flow(flow([box("b", outs=("out", "ขาดผู้รับ"), executor={"type": "comments-open", "require_must_ask": True})], []))
        self.assertNotIn("COMMENTS_NO_SHORT", codes(r))

    def test_watch_box_is_code_only_and_needs_a_way_out(self):
        """📄 เฝ้าแหล่งแล้วเทียบฉบับ (phase 7 item 140): no AI tool · every sheet goes out the first way, so a box
        with none cannot be published and a second way out is warned that nothing comes out there."""
        r = self.one({"type": "docs-watch"})
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(r["boxes"]["b"]["requires"], [], "no AI tool needed")
        self.assertIn("WATCH_NO_OUT", codes(compile_flow(flow([box("b", outs=(), executor={"type": "docs-watch"})], [])), "error"))
        self.assertIn("WATCH_MANY_OUT", codes(compile_flow(flow([box("b", outs=("out", "x"), executor={"type": "docs-watch"})], [])), "warning"))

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

    def test_extras_a_box_may_use(self):
        """Phase 7 item 73: "เครื่องมือเสริมของ AI" absent (boxes made before) = everything; a list = only those."""
        for ex in ({"type": "agent", "agents_md": "x"}, {"type": "agent", "agents_md": "x", "extras": []},
                   {"type": "agent", "agents_md": "x", "extras": ["image", "plugins", "subagents"]}):
            r = compile_flow(flow([box("b", executor=ex)], []))
            self.assertTrue(r["ok"], (ex, r["issues"]))
        for bad in ("image", ["browser"], [1]):
            self.assertIn("EXTRAS", codes(compile_flow(flow([box("b", executor={"type": "agent", "agents_md": "x",
                                                                                  "extras": bad})], [])), "error"), bad)

    def test_form_answer_settings(self):
        """Phase 7 item 80, round 2: a form box needs a schema (.json), may have rules (.py); its two files are part of
        the version; attach_kb is 0-2000. Item 183: the internet switch goes with it (the AI may search, nothing else)."""
        ref = lambda n: {"name": n, "sha256": "a" * 64, "size": 1}  # noqa: E731
        ok = {"type": "agent", "agents_md": "x", "answer": "form", "form": {"schema": ref("f.schema.json"), "rules": ref("f.rules.py")}}
        r = compile_flow(flow([box("b", executor=ok)], []))
        self.assertTrue(r["ok"], r["issues"])
        r = compile_flow(flow([box("b", executor={**ok, "internet": True})], []))
        self.assertTrue(r["ok"], r["issues"])
        self.assertNotIn("INTERNET_UNUSED", codes(r, "warning"))
        from anvil.compile import file_refs
        self.assertEqual([f["name"] for f in file_refs(ok)], ["f.schema.json", "f.rules.py"])
        self.assertTrue(compile_flow(flow([box("b", executor={**ok, "form": {"schema": ref("f.schema.json")}})], []))["ok"],
                        "rules are optional")
        for bad, code in (({**ok, "form": {}}, "FORM_FILE"), ({**ok, "form": {"schema": ref("f.txt")}}, "FORM_FILE"),
                          ({**ok, "type": "python", "scripts": [ref("a.py")], "main": "a.py"}, "FORM_KIND"),
                          ({**ok, "answer": "text"}, "ANSWER"), ({"type": "agent", "agents_md": "x", "attach_kb": -1}, "ATTACH_KB")):
            self.assertIn(code, codes(compile_flow(flow([box("b", executor=bad)], [])), "error"), bad)

    def test_item186_a_note_for_the_programs_needs_a_program(self):
        """Phase 7 item 186: a note stuck as code / code_rw is read by the box's programs only (the AI never sees it),
        so a box with none (an Agent alone, a form with no rules) is told nobody reads it; the modes go to the version."""
        ref = lambda n: {"name": n, "sha256": "a" * 64, "size": 1}  # noqa: E731
        form = {"type": "agent", "agents_md": "x", "answer": "form", "form": {"schema": ref("f.schema.json")}}
        have = {"python": {"type": "python", "scripts": [ref("a.py")], "main": "a.py"},
                "agent-python": {"type": "agent-python", "agents_md": "x", "scripts": [ref("a.py")]},
                "form rules": {**form, "form": {**form["form"], "rules": ref("f.rules.py")}},
                "check": {"type": "agent", "agents_md": "x", "check": {**ref("c.py"), "name": "c.py"}}}
        none = {"agent": {"type": "agent", "agents_md": "x"}, "form, no rules": form}
        for mode in ("code", "code_rw"):
            notes = [{"id": "nt_1", "mode": mode}]
            for why, ex in have.items():
                r = compile_flow(flow([box("b", executor=ex, notes=notes)], []))
                self.assertNotIn("NOTE_NO_PROGRAM", codes(r), (mode, why))
                self.assertEqual(r["boxes"]["b"]["notes"], notes)
            for why, ex in none.items():
                self.assertIn("NOTE_NO_PROGRAM", codes(compile_flow(flow([box("b", executor=ex, notes=notes)], [])), "warning"),
                              (mode, why))
        self.assertNotIn("NOTE_NO_PROGRAM", codes(compile_flow(flow([box("b", executor=none["agent"],
                                                                         notes=[{"id": "nt_1", "mode": "rw"}])], []))))
        from anvil.compile import clean_box_notes
        self.assertEqual(clean_box_notes([{"id": "a", "mode": "code_rw"}, {"id": "b", "mode": "ทั้งหมด"}]),
                         [{"id": "a", "mode": "code_rw"}, {"id": "b", "mode": "r"}], "an unknown mode is read-only for the AI")

    def test_item120_manual_stores_and_the_example_files_not_sent(self):
        """Phase 7 item 120 (Codex 17 Nov 2026): a store set "✋ ใช้เก็บสำเนาด้วยมือ" with no pipe in is information,
        not a warning; a store that takes work as it runs and has no pipe in still warns; the form mode names the
        example files it does not send."""
        def store(nid, **cfg):
            return {"id": nid, "kind": "gate", "parent": None, "label": nid, "x": 0, "y": 0,
                    "gate": {"type": "store", **cfg}, "inputs": [{"id": "in", "name": "in"}], "outputs": [{"id": "out", "name": "out"}]}
        r = compile_flow(flow([box("a"), store("bk", manual=True), store("auto")], []))
        self.assertEqual([(i["level"], i["code"], i["node"]) for i in r["issues"] if i["node"] in ("bk", "auto")],
                         [("info", "STORE_MANUAL", "bk"), ("warning", "GATE_UNUSED", "auto")])
        piped = compile_flow(flow([box("a"), store("bk", manual=True)], [edge("e1", "a", "out", "bk", "in")]))
        self.assertNotIn("STORE_MANUAL", codes(piped), "a pipe in: nothing to say")
        self.assertIn("GATE_CONFIG", codes(compile_flow(flow([store("bk", manual="yes")], [])), "error"))
        ref = lambda n: {"name": n, "sha256": "a" * 64, "size": 1}  # noqa: E731
        # phase 7 item 125: text, pictures and a PDF with text go with the prompt; only a PDF with no text cannot
        read = {**ref("คู่มือ.pdf"), "text": {"sha256": "b" * 64, "size": 1, "pages": 1, "words": 5}}
        ex = {"type": "agent", "agents_md": "x", "answer": "form", "form": {"schema": ref("f.schema.json")},
              "examples": [ref("ตัวอย่าง1.md"), ref("ภาพ.png"), read]}
        self.assertNotIn("FORM_EXAMPLES", codes(compile_flow(flow([box("b", executor=ex)], []))))
        scans = [ref("สแกน.pdf"), {**ref("สแกน2.pdf"), "text": {"sha256": "c" * 64, "size": 1, "pages": 3, "words": 0}}]
        msg = next(i["message"] for i in compile_flow(flow([box("b", executor={**ex, "examples": ex["examples"] + scans})], []))["issues"]
                   if i["code"] == "FORM_EXAMPLES")
        self.assertIn("ไม่ได้ส่งไป 2 ไฟล์: สแกน.pdf, สแกน2.pdf", msg)

    def test_item163_a_backup_box_has_no_pipe(self):
        """Phase 7 item 163 (owner 19 Nov 2026: "ฉันอยากเพิ่มกล่อง Backup มาต่างหาก … โดยไม่ต้องต่อท่อ"): a 🗄 กล่อง Backup
        has no way in or out, and having no pipe is nothing to warn about."""
        def backup(nid, ins=(), outs=()):
            return {"id": nid, "kind": "gate", "parent": None, "label": nid, "x": 0, "y": 0, "gate": {"type": "backup"},
                    "inputs": [{"id": p, "name": p} for p in ins], "outputs": [{"id": p, "name": p} for p in outs]}
        r = compile_flow(flow([box("a"), backup("bk")], []))
        self.assertTrue(r["ok"])
        self.assertEqual([i for i in r["issues"] if i["node"] == "bk"], [], "no pipe: nothing to say")
        self.assertIn("GATE_PORTS", codes(compile_flow(flow([box("a"), backup("bk", ins=("in",))], [])), "error"))
        self.assertIn("GATE_PORTS", codes(compile_flow(flow([box("a"), backup("bk", outs=("out",))], [])), "error"))

    def test_item185_a_store_beside_the_real_line_says_use_a_backup_box(self):
        """Phase 7 item 185 (Part 2 หาข่าว 20 Nov 2026: 12 📥 "backup" stores piped beside the valve to the same box kept
        the pieces before them waiting forever): a store whose pipe out reaches a box the same way out already reaches
        another way is a backup done the old way, said; a store that is the only way on, or feeds nothing, is not."""
        def gate(nid, gtype, ins=("in",), outs=("out",), **cfg):
            return {"id": nid, "kind": "gate", "parent": None, "label": nid, "x": 0, "y": 0, "gate": {"type": gtype, **cfg},
                    "inputs": [{"id": p, "name": p} for p in ins], "outputs": [{"id": p, "name": p} for p in outs]}
        old = flow([box("a"), box("b"), gate("v", "valve", open=True), gate("st", "store", open=False)],
                   [edge("e1", "a", "out", "v", "in"), edge("e2", "v", "out", "b", "in"),
                    edge("e3", "a", "out", "st", "in"), edge("e4", "st", "out", "b", "in")])
        r = compile_flow(old)
        self.assertEqual([(i["code"], i["node"], i["level"]) for i in r["issues"] if i["code"] == "STORE_AS_BACKUP"],
                         [("STORE_AS_BACKUP", "st", "warning")])
        self.assertIn("กล่อง Backup", next(i["message"] for i in r["issues"] if i["code"] == "STORE_AS_BACKUP"))
        only = flow([box("a"), box("b"), gate("st", "store", open=False)],
                    [edge("e3", "a", "out", "st", "in"), edge("e4", "st", "out", "b", "in")])
        self.assertNotIn("STORE_AS_BACKUP", codes(compile_flow(only)), "the only way to b: a store that holds work, fine")
        end = flow([box("a"), box("b"), gate("st", "store", open=False)],
                   [edge("e1", "a", "out", "b", "in"), edge("e3", "a", "out", "st", "in")])
        self.assertNotIn("STORE_AS_BACKUP", codes(compile_flow(end)), "keeps what a makes, feeds nothing: fine")

    def test_one_set_of_switches_for_codex_and_claude(self):
        """Phase 7 item 105: the form mode is for Codex and Claude both, the run picks the AI (a box that still says
        provider claude is fine); a run with Claude keeps the box's internet and form switches."""
        from anvil.queue import picked
        ref = lambda n: {"name": n, "sha256": "a" * 64, "size": 1}  # noqa: E731
        ex = {"type": "agent", "agents_md": "x", "answer": "form", "form": {"schema": ref("f.json")}, "provider": "claude", "model": "old"}
        self.assertTrue(compile_flow(flow([box("b", executor=ex)], []))["ok"], "no FORM_PROVIDER any more")
        cl = picked({**ex, "internet": True}, {"provider": "claude", "model": "m"})
        self.assertEqual((cl["provider"], cl["answer"], cl["internet"], cl["model"]), ("claude", "form", True, "m"))
        self.assertEqual(picked(ex, None)["provider"], "codex", "nothing picked: Codex, whatever the box says")

    def test_no_model_picked_is_luna_high(self):
        """Phase 7 item 182 (owner 20 Nov 2026: "ค่าประจำเครื่องก็ไม่ควรเป็น astra ฉันเคยตั้งดีฟอลไว้เป็น luna high"): a run
        that names no model (▾ รันเร็ว, ▶ ปล่อยออก, one the Server starts, one kept from before) works with Luna high
        (Claude Code: Sonnet high), never the machine's own default; a model picked keeps its effort as sent."""
        from anvil.queue import picked, with_default
        ex = {"type": "agent", "agents_md": "x", "provider": "codex", "model": "gpt-6.2-astra", "effort": "low"}
        got = picked(ex, None)
        self.assertEqual((got["provider"], got["model"], got["effort"]), ("codex", "gpt-6-luna", "high"), "not the box's Astra")
        self.assertEqual(with_default(None), {"model": "gpt-6-luna", "effort": "high"})
        self.assertEqual(with_default({"effort": "medium"}), {"model": "gpt-6-luna", "effort": "medium"})
        self.assertEqual(with_default({"provider": "claude"}), {"provider": "claude", "model": "sonnet", "effort": "high"})
        self.assertEqual(with_default({"model": "gpt-6.1-terra"}), {"model": "gpt-6.1-terra"}, "a picked model is left as it is")
        self.assertEqual(picked({"type": "python", "file": "a.py"}, None), {"type": "python", "file": "a.py"}, "not an AI box")

    def test_codex_options_for_the_extras_not_ticked(self):
        from anvil.worker import codex_extras_args
        feats = {"plugins", "apps", "browser_use", "computer_use", "image_generation", "multi_agent", "goals", "hooks"}
        self.assertEqual(codex_extras_args(None, feats, ["node_repl"]), [], "no list: everything, as before")
        self.assertEqual(codex_extras_args([], None, ["node_repl"]), [], "could not tell what this Codex knows")
        none = codex_extras_args([], feats, ["node_repl"])
        self.assertEqual({none[i + 1] for i in range(0, len(none), 2) if none[i] == "--disable"}, feats)
        self.assertEqual(none[-2:], ["-c", "mcp_servers.node_repl.enabled=false"])
        some = codex_extras_args(["image", "plugins"], feats, ["node_repl"])
        self.assertNotIn("image_generation", some)
        self.assertNotIn("plugins", some)
        self.assertNotIn("-c", some, "plugins ticked: the MCP servers stay")
        self.assertIn("multi_agent", some)
        # an older Codex without some of the names: only the names it knows (an unknown one would stop it)
        self.assertEqual(codex_extras_args([], {"hooks", "plugins"}, []), ["--disable", "hooks", "--disable", "plugins"])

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

    def test_text_too_long_to_read_at_once_warns(self):
        """Phase 8 item 271: an Agent box opens its examples itself and Codex cuts a long output in the middle."""
        from anvil.compile import EXAMPLES_READ
        T = "b" * 64
        half = {"sha256": SHA, "size": EXAMPLES_READ // 2}
        self.assertNotIn("EXAMPLES_CUT", codes(self.one([{"name": "a.md", **half}, {"name": "b.txt", **half}])), "just fits")
        long = [{"name": f"{i}.md", **half} for i in range(4)]
        for t in ("agent", "agent-python"):
            r = self.one(long, t)
            self.assertIn("EXAMPLES_CUT", codes(r, "warning"), t)
            said = next(i["message"] for i in r["issues"] if i["code"] == "EXAMPLES_CUT")
            self.assertTrue(said.startswith("กล่อง "), "the box is named: " + said)
            self.assertIn("ราว 50%", said, "how much is seen")
            self.assertIn("AI คิดอย่างเดียว", said, "what to do")
        # pictures are not read as text; a PDF counts by the text read out of it
        big = 5 * EXAMPLES_READ
        self.assertNotIn("EXAMPLES_CUT", codes(self.one([{"name": "a.png", "sha256": SHA, "size": big}])))
        pdf = {"name": "a.pdf", "sha256": SHA, "size": big}
        self.assertNotIn("EXAMPLES_CUT", codes(self.one([{**pdf, "text": {"sha256": T, "size": 900, "words": 100}}])))
        self.assertIn("EXAMPLES_CUT", codes(self.one([{**pdf, "size": 900, "text": {"sha256": T, "size": big, "words": 100}}]), "warning"))
        # 🧠 AI คิดอย่างเดียว has them whole in the prompt: no warning
        from anvil.compile import Issues, _check_examples
        issues = Issues()
        _check_examples({"type": "agent", "answer": "form", "examples": long}, "ก", "b", {}, issues)
        self.assertNotIn("EXAMPLES_CUT", str(vars(issues)))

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

    def test_a_line_repeated_elsewhere_is_not_picked(self):
        """Phase 7 item 89 (Codex 16 Nov 2026): a label on many lines ("ตัวอย่างผลที่ต้องการ …") is not asked
        while its third has other lines; a file of only such lines still gets three."""
        import random
        label = "  ตัวอย่างผลที่ต้องการ (เรื่องสมมติ):"
        lines = []
        for i in range(1, 31):
            lines += [f"- ข้อที่ {i}", label, f"  > ตัวอย่างที่ {i}", ""]
        for seed in range(100):
            got = self.w.pick_check_lines(lines, random.Random(seed))
            self.assertEqual(len(got), 3)
            self.assertFalse(any(" ".join(lines[n - 1].split()) == " ".join(label.split()) for n in got), got)
        self.assertEqual(len(self.w.pick_check_lines([label] * 9 + ["x"] * 0, random.Random(1))), 3,
                         "nothing but the same line: still three")
        # a panel line wanted: one that is not repeated, when there is one
        lines2 = lines + ["ค่า: 1", "ค่า: 1", "ค่า: 2"]
        for seed in range(50):
            got = self.w.pick_check_lines(lines2, random.Random(seed), prefer={len(lines) + 1, len(lines) + 2, len(lines) + 3})
            self.assertIn(len(lines) + 3, got)
        # the live result says how many lines the file has, blank ones too
        from pathlib import Path
        import tempfile
        md = self.w.md_lines("# หัว\nก\n\nข\n\nค\n")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            rw = self.w.ReceiptWatch(d, md, [4])
            import json
            (d / self.w.RECEIPT).write_text(json.dumps({"บรรทัด": {"4": "ค"}, "หัวข้อ": ["หัว"]}, ensure_ascii=False), encoding="utf-8")
            rw.look()
            rw.look()
            said = (d / self.w.RECEIPT_RESULT).read_text(encoding="utf-8")
            self.assertIn(f"ไฟล์นี้มี {len(md)} บรรทัด นับบรรทัดว่างด้วย", said)

    def test_matching_receipt_passes(self):
        check = [2, 15, 32]
        self.write({str(n): self.lines[n - 1] for n in check}, ["หน้าที่", "ขั้นตอน", "ข้อห้าม"])
        r = self.w.check_receipt(self.path, self.lines, check)
        self.assertEqual(r, {"ok": True, "lines": check, "headings": 3})

    def test_small_copy_differences_are_accepted(self):
        check = [2, 15]
        self.write({"2": "  สรุปข่าว ", "15": f"15 | {self.lines[14]}"}, ["# หน้าที่", "## ขั้นตอน", "ข้อห้าม"])
        self.assertTrue(self.w.check_receipt(self.path, self.lines, check)["ok"])

    def test_a_dropped_list_dash_or_bold_marks_are_accepted(self):
        """Owner 27 Nov 2026 ("โอเคอันนี้ยอม"): Matrix boxes of Part 3 เขียน were sent back for "- แต่ละคู่ส่งได้ช่องเดียว"
        copied without its "- " and "13. **สังคมสูงวัย** — …" without its **. Those two only: words still count."""
        lines = self.w.md_lines("# หน้าที่\n- แต่ละคู่ส่งได้ช่องเดียว\n13. **สังคมสูงวัยและบำนาญ** — เทียบผู้จ่าย\n"
                                "* **ข้อห้าม:** ห้ามเดา\n---\n**\n> คำพูด\n4. อนุพันธ์\n12 | ตาราง\n")
        heads = ["หน้าที่"]
        # 1 # หน้าที่ · 2 - แต่ละคู่… · 3 13. **…** · 4 * **ข้อห้าม:** … · 5 --- · 6 ** · 7 > คำพูด · 8 4. อนุพันธ์ · 9 12 | ตาราง
        for n, copied in ((2, "แต่ละคู่ส่งได้ช่องเดียว"), (3, "13. สังคมสูงวัยและบำนาญ — เทียบผู้จ่าย"),
                          (4, "ข้อห้าม: ห้ามเดา"), (4, "- **ข้อห้าม:** ห้ามเดา"), (2, "3 | แต่ละคู่ส่งได้ช่องเดียว"),
                          (9, "12 | ตาราง"), (5, "---"), (6, "**")):
            self.write({str(n): copied}, heads)
            self.assertTrue(self.w.check_receipt(self.path, lines, [n])["ok"], (n, copied))
        # still refused: other words, a number or a quote mark left out, another line, a line of marks only not
        # copied as it is
        for n, copied in ((2, "แต่ละคู่ส่งได้สองช่อง"), (3, "สังคมสูงวัยและบำนาญ — เทียบผู้จ่าย"), (7, "คำพูด"),
                          (8, "- สภาพคล่อง"), (6, ""), (6, "-"), (5, "")):
            self.write({str(n): copied}, heads)
            with self.assertRaises(self.w.ReadCheckFailed, msg=(n, copied)):
                self.w.check_receipt(self.path, lines, [n])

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

    def test_file_without_headings_needs_no_heading(self):
        lines = ["ทำงาน", "ส่งผล"]
        self.write({"1": "ทำงาน"}, [])
        self.assertTrue(self.w.check_receipt(self.path, lines, [1])["ok"])
        self.write({"1": "ทำงาน"}, ["หน้าที่"])
        with self.assertRaisesRegex(self.w.ReadCheckFailed, "ไม่มีในไฟล์ หน้าที่"):
            self.w.check_receipt(self.path, lines, [1])

    def test_a_real_line_listed_as_a_heading_is_no_reason_to_redo(self):
        # owner 9 Nov 2026: Codex listed the label line "กติกาของแฟ้ม" as a heading 3 times, each one a paid retry
        lines = self.w.md_lines("# หน้าที่\nสรุปข่าว\n\nกติกาของแฟ้ม\n- ส่งไฟล์เดียว\n\n**ต้องทำ**\n- ตรวจ\n"
                                "```markdown\n# แฟ้มเรื่อง: <หัวเรื่อง>\n```\n## ขั้นตอน\nข้อ 1\n")
        heads = ["หน้าที่", "กติกาของแฟ้ม", "ต้องทำ", "แฟ้มเรื่อง: <หัวเรื่อง>", "ขั้นตอน"]
        self.write({"2": "สรุปข่าว"}, heads)
        r = self.w.check_receipt(self.path, lines, [2])
        # a "# …" line inside a ``` block is a form template, not a heading: listed = a real line, left out = fine
        self.assertEqual((r["ok"], r["headings"], r["extra"]), (True, 2, ["กติกาของแฟ้ม", "ต้องทำ", "แฟ้มเรื่อง: <หัวเรื่อง>"]))
        self.write({"2": "สรุปข่าว"}, ["หน้าที่", "ขั้นตอน"])
        self.assertTrue(self.w.check_receipt(self.path, lines, [2])["ok"], "the template line may be left out")
        # still caught: a heading left out, or a "heading" that is nowhere in the file
        self.write({"2": "สรุปข่าว"}, ["หน้าที่", "กติกาของแฟ้ม"])
        with self.assertRaisesRegex(self.w.ReadCheckFailed, "ขาด ขั้นตอน"):
            self.w.check_receipt(self.path, lines, [2])
        self.write({"2": "สรุปข่าว"}, [*heads, "บทสรุป"])
        with self.assertRaisesRegex(self.w.ReadCheckFailed, "ไม่มีในไฟล์ บทสรุป"):
            self.w.check_receipt(self.path, lines, [2])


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


class DiscoveryTests(unittest.TestCase):
    """Phase 5 C5 / C6: the signed address in the Google Sheet, and what a Worker accepts. No network."""

    def setUp(self):
        from anvil import discovery as d, ed25519
        self.d, self.e = d, ed25519
        self.secret = bytes(range(32))
        self.trusted = {"anvil-t": d.b64(ed25519.public_key(self.secret))}

    def row(self, **kw):
        return self.d.sign_row(self.secret, "anvil-t", "https://quiet-river-1.trycloudflare.com", "srv1", **kw)

    def test_ed25519_rfc8032_vectors(self):
        e = self.e
        sk = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
        pk = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
        sig = bytes.fromhex("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
        self.assertEqual(e.public_key(sk), pk)
        self.assertEqual(e.sign(sk, b""), sig)
        self.assertTrue(e.verify(pk, b"", sig))
        self.assertFalse(e.verify(pk, b"x", sig))

    def test_signed_row_is_followed_only_when_it_checks_out(self):
        d = self.d
        self.assertEqual(d.check_row(self.row(status="ready"), self.trusted),
                         {"origin": "https://quiet-river-1.trycloudflare.com", "server_id": "srv1"})
        cases = {
            "BAD_SIGNATURE": {**self.row(status="ready"), "anvil_url": "https://evil-1.trycloudflare.com"},
            "UNTRUSTED_KEY": {**self.row(status="ready"), "anvil_key_id": "other"},
            "PAUSED": self.row(status="paused"),
        }
        for code, row in cases.items():
            with self.assertRaises(d.DiscoveryError) as e:
                d.check_row(row, self.trusted)
            self.assertEqual(e.exception.code, code)
        from datetime import datetime, timedelta, timezone
        old = self.d.sign_row(self.secret, "anvil-t", "https://quiet-river-1.trycloudflare.com", "srv1", "ready",
                              now=datetime.now(timezone.utc) - timedelta(minutes=20))
        with self.assertRaises(d.DiscoveryError) as e:
            d.check_row(old, self.trusted)
        self.assertEqual(e.exception.code, "EXPIRED", "an old address is never used")

    def test_only_public_https_addresses(self):
        d = self.d
        for bad in ("http://quiet-river-1.trycloudflare.com", "https://localhost", "https://192.168.1.10",
                    "https://x.trycloudflare.com/path", "https://user:pw@x.trycloudflare.com", "https://x.local"):
            with self.assertRaises(d.DiscoveryError, msg=bad):
                d.public_origin(bad)
        self.assertEqual(d.check_url("http://127.0.0.1:8790"), "http://127.0.0.1:8790")
        self.assertEqual(d.check_url("http://192.168.1.20:8790/"), "http://192.168.1.20:8790", "same home network")
        self.assertEqual(d.check_url("https://a-b.trycloudflare.com"), "https://a-b.trycloudflare.com")
        with self.assertRaises(d.DiscoveryError):
            d.check_url("http://anvil.example.com:8790")

    def test_reads_its_own_columns_beside_wcb(self):
        d = self.d
        r = self.row(status="ready")
        head = ["api_url", "status", "next_api_url", "", *d.COLUMNS]
        body = ["https://old-wcb.trycloudflare.com", "offline", "https://next.trycloudflare.com", "", *[r[c] for c in d.COLUMNS]]
        import csv
        import io
        buf = io.StringIO()
        csv.writer(buf).writerows([head, body])
        orig = d._get
        d._get = lambda url, sheet=False, timeout=15: buf.getvalue().encode("utf-8")
        try:
            self.assertEqual(d.read_row(), r)
        finally:
            d._get = orig
        with self.assertRaises(d.DiscoveryError):
            d.read_row("https://evil.example.com/spreadsheets/d/x/export?format=csv")

    def test_tunnel_waits_longer_and_keeps_its_address(self):
        """Item 279: no address → wait longer each time, 2 minutes at least once Cloudflare says "too many"; and a
        working address is kept while this Server itself is too busy to answer. No network, no cloudflared."""
        import tempfile
        from pathlib import Path
        from anvil import gateway as g
        self.assertEqual([g.pause_after(n) for n in (1, 2, 3, 8, 50)], [5, 10, 20, 600, 600])
        self.assertEqual([g.pause_after(n, True) for n in (1, 2, 7)], [120, 120, 320])
        g_print, g.print = getattr(g, "print", print), lambda *a, **k: None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                gw = g.Gateway(Path(tmp), 1, lambda: "id", Path(tmp) / "s.json")
                waits, starts = [], []

                class Stop:
                    stopped = False

                    def is_set(self):
                        return self.stopped

                    def wait(self, s):
                        waits.append(s)
                        self.stopped = len(waits) >= 8
                        return self.stopped

                class Alive:
                    def poll(self):
                        return None

                    def terminate(self):
                        pass

                    def wait(self, timeout=None):
                        pass

                def refused():
                    starts.append(1)
                    raise g.TooMany("no")

                gw._adopt = lambda: None  # (the real tunnels of this machine are not looked at)
                gw.stop_ev, gw._start_tunnel = Stop(), refused
                gw._run()
                self.assertEqual(waits, [120, 120, 120, 120, 120, 160, 320, 600])

                def opened():
                    starts.append(1)
                    gw.proc = Alive()
                    return "https://a.trycloudflare.com"

                answers = iter([True])  # reached once, then never again
                gw._reachable = lambda url: next(answers, False)
                gw._sheet = lambda *a: None
                for home, want in ((False, 1), (True, 2)):  # busy Server: the address stays · else a new one is opened
                    waits.clear(), starts.clear()
                    answers = iter([True])
                    gw.stop_ev, gw._start_tunnel, gw._home_answers = Stop(), opened, lambda home=home: home
                    gw._run()
                    self.assertEqual(len(starts), want)
        finally:
            g.print = g_print

    def test_tunnel_left_by_the_server_before_is_used_again(self):
        """Item 279: a tunnel still running that reaches this very Server is taken, one that reaches another is not;
        stopping the Server leaves it for the next one, closing the way in stops it."""
        import tempfile
        from pathlib import Path
        from anvil import gateway as g
        was = {k: getattr(g, k) for k in ("tunnels_here", "cloudflared_on", "OldTunnel")}
        ended = []

        class Old:
            def __init__(self, pid):
                self.pid = pid

            def poll(self):
                return None

            def terminate(self):
                ended.append(self.pid)

            def wait(self, timeout=None):
                return 0

        try:
            g.tunnels_here = lambda: [(20241, "https://other.trycloudflare.com"), (20242, "https://ours.trycloudflare.com"),
                                      (20243, "https://ours-too.trycloudflare.com")]
            g.cloudflared_on, g.OldTunnel = (lambda port: port), Old
            with tempfile.TemporaryDirectory() as tmp:
                for remember, want in ((False, []), (True, [20242])):
                    gw = g.Gateway(Path(tmp), 1, lambda: "id", Path(tmp) / "s.json")
                    gw._reachable = lambda url: "ours" in url
                    gw._sheet = lambda *a: None
                    gw._start_tunnel = lambda: self.fail("a new address was asked for")
                    gw.thread = g.threading.Thread(target=gw._run, daemon=True)
                    gw.thread.start()
                    end = g.time.time() + 5
                    while gw.view()["status"] != "ready" and g.time.time() < end:
                        g.time.sleep(0.01)
                    self.assertEqual(gw.view()["url"], "https://ours.trycloudflare.com")
                    gw.close(remember=remember)
                    self.assertEqual(ended, want)
                gw = g.Gateway(Path(tmp), 1, lambda: "id", Path(tmp) / "s.json")
                gw._reachable = lambda url: False
                self.assertIsNone(gw._adopt())
        finally:
            for k, v in was.items():
                setattr(g, k, v)

    def test_sheet_writes_only_anvil_columns(self):
        """The Server writes header + signed row into S1:Y2 and reads it back; it refuses to write over
        anything else found there. Fake Google, no network."""
        import json as _json
        from anvil import gateway as g
        d = self.d
        calls, cells = [], {"values": []}

        class Resp:
            def __init__(self, body):
                self.body = _json.dumps(body).encode()

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, *a):
                return self.body

        class Fake:
            def open(self, req, timeout=None):
                calls.append((req.get_method(), req.full_url.split("?")[0]))
                if req.full_url == g.TOKEN_URI:
                    return Resp({"access_token": "at", "expires_in": 3600})
                assert req.headers.get("Authorization") == "Bearer at"
                assert req.full_url.split("?")[0].endswith("%21S1%3AY2"), "only ANVIL's columns"
                if req.get_method() == "PUT":
                    cells["values"] = _json.loads(req.data)["values"]
                    return Resp({})
                return Resp(cells)

        orig = d.NO_REDIRECT
        d.NO_REDIRECT = Fake()
        try:
            s = g.Sheet({"client_id": "c", "client_secret": "s", "refresh_token": "r"})
            row = self.row(status="ready")
            s.publish(row)
            self.assertEqual(cells["values"], [list(d.COLUMNS), [row[c] for c in d.COLUMNS]])
            self.assertEqual([m for m, _ in calls], ["POST", "GET", "PUT", "GET"], "token once, read, write, read back")
            cells["values"] = [["something", "else"]]
            with self.assertRaises(RuntimeError):
                s.publish(row)
            self.assertEqual(cells["values"], [["something", "else"]], "never writes over other data")
        finally:
            d.NO_REDIRECT = orig

    def test_the_fixed_address_first_and_the_sheet_only_when_it_is_down(self):
        """Owner 16 Nov 2026: "ใช้ของทีม dev เสมอ แต่ถ้าของ dev ล่มระบบ google sheet จะเป็นระบบสำรอง … อย่าให้มันอ่านสองอัน"."""
        from unittest import mock
        from anvil import discovery
        calls = []

        def health(url, expected_id=None, timeout=15):
            calls.append(("health", url))
            if "down" in url:
                raise discovery.DiscoveryError("UNREACHABLE", "ต่อไม่ได้")
            return {"service": "anvil", "server_id": expected_id or "S1"}

        def sheet(csv_url=discovery.CSV_URL, expected_id=None):
            calls.append(("sheet", csv_url))
            return {"origin": "https://from-sheet.example.com", "server_id": "S1"}
        with mock.patch.object(discovery, "server_health", health), mock.patch.object(discovery, "resolve", sheet):
            got = discovery.locate("S1", primary="https://fixed.example.com")
            self.assertEqual((got["origin"], got["via"]), ("https://fixed.example.com", "primary"))
            self.assertNotIn("sheet", [c[0] for c in calls], "the Sheet is not read while the fixed address answers")
            calls.clear()
            got = discovery.locate("S1", primary="https://down.example.com")
            self.assertEqual((got["origin"], got["via"]), ("https://from-sheet.example.com", "sheet"))
            self.assertEqual([c[0] for c in calls], ["health", "sheet"])
        # on again 18 Nov 2026 (the dev team let /api/* skip Cloudflare's Browser Integrity Check): by default the
        # dev team's address is asked first, and the Sheet is not read while it answers
        self.assertEqual(discovery.PRIMARY_URL, "https://anvil-api.suptewa.com")
        calls.clear()
        with mock.patch.object(discovery, "server_health", health), mock.patch.object(discovery, "resolve", sheet):
            self.assertEqual(discovery.locate("S1")["via"], "primary")
        self.assertEqual(calls, [("health", discovery.PRIMARY_URL)], "the Sheet is not read")

    def test_requests_say_they_are_anvil(self):
        """18 Nov 2026: Cloudflare's Browser Integrity Check answered Python's default name ("Python-urllib") with
        error 1010. A Worker's requests and the finder's go out with ANVIL's own name instead."""
        import http.server
        import threading
        from anvil import discovery
        from anvil.worker import Client
        seen = []

        class Note(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.headers.get("User-Agent"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), Note)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            url = f"http://127.0.0.1:{srv.server_port}"
            Client(url).json("GET", "/api/health")
            discovery._get(url + "/api/health")
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertEqual(seen, [discovery.USER_AGENT] * 2)
        self.assertNotIn("Python", discovery.USER_AGENT)

    def test_a_closed_tunnel_is_not_taken_for_anvil(self):
        """16 Nov 2026: after the Server reopened its tunnel, Cloudflare answered the old address with 530 and a JSON
        body (error 1016); the machine took it for ANVIL and never read the new address from the Sheet."""
        from anvil.worker import ApiError
        self.assertFalse(ApiError(530, {"title": "Error 1016: Origin DNS error", "error_code": 1016}).from_anvil)
        self.assertFalse(ApiError(530, {"detail": "x"}).from_anvil, "52x/530 come from Cloudflare, never from ANVIL")
        self.assertFalse(ApiError(404, {"error_code": 1016, "cloudflare_error": True}).from_anvil)
        self.assertFalse(ApiError(502, None).from_anvil, "a page that is not JSON")
        self.assertTrue(ApiError(409, {"detail": "ใบจองหมดอายุ", "code": "LEASE_LOST"}).from_anvil)
        self.assertTrue(ApiError(401, {"detail": "Not authenticated"}).from_anvil)

    def test_requests_with_a_key_never_follow_redirects(self):
        import http.server
        import threading
        from anvil.worker import ApiError, Client
        seen = []

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                seen.append((self.path, self.headers.get("Authorization")))
                self.rfile.read(int(self.headers.get("Content-Length") or 0))  # read the body first, or Windows may reset the connection
                self.send_response(307)
                self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/stolen")
                self.end_headers()

            def log_message(self, *a):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with self.assertRaises(ApiError):
                Client(f"http://127.0.0.1:{srv.server_port}", "wk_secret", timeout=5).json("POST", "/api/worker/claim", {})
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertEqual([p for p, _ in seen], ["/api/worker/claim"], "the key was not sent on to /stolen")



class TeamFilesTests(unittest.TestCase):
    def test_the_team_carries_every_file_a_box_needs(self):
        """Phase 7 item 91 (Big 16 Nov 2026): a box's code check (item 85) and its form's schema and rules (item
        80) were not among the files a flow opened to the team carries, so a member's browser never sent them up
        and nobody else could run it. Every file the Server asks for at publish is one the team carries."""
        from anvil.compile import file_refs
        from anvil.teamshare import executor_refs
        h = lambda c: c * 64
        ex = {"type": "agent", "agents_md": "x", "answer": "form",
              "form": {"schema": {"name": "a.schema.json", "sha256": h("1")}, "rules": {"name": "a.rules.py", "sha256": h("2")}},
              "check": {"name": "evidence_check.py", "sha256": h("3")},
              "examples": [{"name": "e.md", "sha256": h("4")}],
              "panel": {"controls": {"sha256": h("5")}, "values": {"sha256": h("6")}}}
        want = {f["sha256"] for f in file_refs(ex)}
        self.assertEqual(want, {h(c) for c in "123456"})
        self.assertTrue(want <= set(executor_refs(ex)), want - set(executor_refs(ex)))


class TeamWebPythonTests(unittest.TestCase):
    """The team web checks a flow with the Server's own compile.py, run in the browser with only the files
    editor/src/team/py.worker.ts bundles (phase 7 item 130, owner 18 Nov 2026: the team web's ▶ รัน said "ต่อ Server
    ไม่ได้" on every factory with a 🛢 ถังจำ, because compile.py reached memory.py, which is not there)."""
    ROOT = os.path.join(os.path.dirname(__file__), "..", "..")

    def bundled(self):
        import re
        src = open(os.path.join(self.ROOT, "editor", "src", "team", "py.worker.ts"), encoding="utf-8").read()
        names = re.findall(r'server/anvil/([a-z_]+)\.py\?raw', src)
        self.assertIn("compile", names)
        return names

    def test_the_bundled_files_import_only_each_other(self):
        import ast
        have = set(self.bundled())
        for name in have:
            tree = ast.parse(open(os.path.join(self.ROOT, "server", "anvil", f"{name}.py"), encoding="utf-8").read())
            for node in ast.walk(tree):  # lazy imports inside functions count too: they break only when reached
                if isinstance(node, ast.ImportFrom) and node.level == 1:
                    wanted = [node.module] if node.module else [a.name for a in node.names]
                    for w in wanted:
                        self.assertIn(w.split(".")[0], have, f"{name}.py imports .{w}, which the team web does not bundle")

    def test_a_flow_with_a_memory_gate_checks_with_only_the_bundled_files(self):
        import json
        import shutil
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "anvil"))
            open(os.path.join(tmp, "anvil", "__init__.py"), "w").close()
            for name in self.bundled():
                shutil.copy(os.path.join(self.ROOT, "server", "anvil", f"{name}.py"), os.path.join(tmp, "anvil"))
            shutil.copy(os.path.join(self.ROOT, "editor", "src", "team", "bridge.py"), os.path.join(tmp, "anvil_bridge.py"))
            gate = {"id": "m", "kind": "gate", "parent": None, "label": "ถังจำ", "x": 0, "y": 0,
                    "gate": {"type": "memory", "bucket": "ข่าว", "keys": [{"from": "value", "field": "url"}]},
                    "inputs": [{"id": "in", "name": "in"}], "outputs": [{"id": "new", "name": "new"}, {"id": "dup", "name": "dup"}]}
            flow = {"schema": "anvil-flow/1", "name": "t", "nodes": [box("a"), gate, box("b"), box("c")],
                    "edges": [edge("e1", "a", "out", "m", "in"), edge("e2", "m", "new", "b", "in"), edge("e3", "m", "dup", "c", "in")]}
            code = ("import json, sys; sys.path.insert(0, '.'); import anvil_bridge; "
                    "r = json.loads(anvil_bridge.compile_json(sys.stdin.read(), '[]', '[]')); print(json.dumps(r['ok']))")
            # -I: the real anvil package (and anything installed for it) is not on the path, like the browser
            p = subprocess.run([sys.executable, "-I", "-c", code], cwd=tmp, input=json.dumps(flow), capture_output=True,
                               text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip(), "true")


if __name__ == "__main__":
    unittest.main()
