"""🔌 ส่ง API, 📋 รวมโจทย์ and the 📝 แปะข้อความ gates (phase 7 item 250, chatbox.py). Needs Mongo, no AI, no Server,
no Worker, no money: the call to OpenAI is a stand-in (chatbox.post).

Owner 2 Dec 2026: "เฝ้า 3 ส่งอะไรมา เอามาบวกกับ prompt ที่ทีมจะใส่ แล้วยิงขึ้น api" · "ให้เฉพาะฉัน(เครื่องนี้) และคนที่เป็น
admin เท่านั้นที่กดรันตรง api นี้ได้" · "กล่องอะ มันควรเป็นกล่องแบบเดิมป่าว … เราก็เพิ่มอีกเกตนึง เกตที่เอาไว้แปะ prompt
จากมนุษย์" · "พอได้คำตอบจาก gpt ก็จะเอาคำตอบจาก gpt มาใส่เกทแปะ prompt แล้วไหลต่อไป" · "รวมมาเป็น zip ไฟล์
ใช้สคิปทำเลย เพราะอยากให้เป็น word by word".
Run: cd server; python -m unittest tests.test_chatbox
"""
import io
import json
import sys
import tempfile
import unittest
import uuid
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anvil import blobs, chatbox  # noqa: E402
from anvil import queue as q  # noqa: E402
from anvil import store  # noqa: E402
from anvil.compile import compile_flow  # noqa: E402
from anvil.chatbox import ledger  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"
TEAM_PROMPT = "# หน้าที่\nเขียนข่าวไทยจากหลักฐานในไฟล์ที่แนบ"
API_BOX = {"type": "api", "provider": "openai", "model": "chat-latest"}
COMBINE_BOX = {"type": "combine"}
OUTS = ({"id": "out", "name": "ผลงาน"}, {"id": "rest", "name": "พักงาน"})


def gate(gid, mode, **cfg):
    ins = [] if mode == "prompt" else [{"id": "in", "name": "เข้า"}]
    return {"id": gid, "kind": "gate", "parent": None, "label": gid, "x": 0, "y": 0, "inputs": ins,
            "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "paste", "mode": mode, **cfg}}


def edge(eid, a, b, bp="in"):
    return {"id": eid, "from": {"node": a, "port": "out"}, "to": {"node": b, "port": bp}}


def flow(executor, outputs=OUTS, on_fail="rest", prompt=TEAM_PROMPT, answer_gate=False, examples=None):
    """📝 โจทย์ทีม ─► [ag] (─► 📝 วางคำตอบ)."""
    box = {"id": "ag", "kind": "box", "parent": None, "label": "นักข่าว ChatGPT", "x": 0, "y": 0,
           "inputs": [{"id": "in", "name": "in"}, {"id": "brief", "name": "โจทย์"}], "outputs": list(outputs),
           "executor": executor, **({"on_fail": on_fail} if on_fail else {})}
    nodes, edges = [box], []
    if prompt is not None:
        nodes.append(gate("brief", "prompt", text=prompt, **({"examples": examples} if examples is not None else {})))
        edges.append(edge("e_brief", "brief", "ag", "brief"))
    if answer_gate:
        nodes.append(gate("paste", "answer"))
        edges.append(edge("e_paste", "ag", "paste"))
    return {"schema": "anvil-flow/1", "name": "x", "nodes": nodes, "edges": edges}


def answer(text="**หัวข่าว**\n\nเนื้อข่าว", finish="stop"):
    return {"id": "chatcmpl-test", "model": "chat-latest",
            "usage": {"prompt_tokens": 1000, "completion_tokens": 200, "total_tokens": 1200,
                      "prompt_tokens_details": {"cached_tokens": 100}},
            "choices": [{"message": {"content": text}, "finish_reason": finish}]}


def codes(r):
    return {i["code"] for i in r["issues"] if i["level"] == "error"}


class ChatBoxTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000)
        self.db = self.cli[f"anvil_test_chatbox_{uuid.uuid4().hex[:8]}"]
        self.addCleanup(self.cli.close)
        self.addCleanup(self.cli.drop_database, self.db.name)
        self.name = f"แชท-{uuid.uuid4().hex[:6]}"
        self.f = store.for_flow(self.db, self.name)
        self.addCleanup(self.cli.drop_database, self.f.real.name)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        with ledger(self.dir) as db, db:
            db.execute("UPDATE policy SET usd=200")
        self.post = self.enterContext(mock.patch.object(chatbox, "post", return_value=answer()))
        self.key = self.enterContext(mock.patch.object(chatbox, "store_get", return_value="sk-test"))
        self.admin = {"_id": "m_nu", "name": "นุ"}
        self.db.members.insert_one({**self.admin, "code": "1", "status": "approved", "role": "admin", "created_at": q.now()})
        self.member = {"_id": "m_pup", "name": "ปั๊ป"}
        self.db.members.insert_one({**self.member, "code": "2", "status": "approved", "role": "edit", "created_at": q.now()})

    def start(self, executor, answer_gate=False, examples=None, **kw):
        vid = q.publish(self.db, self.name, flow(executor, answer_gate=answer_gate, examples=examples),
                        library=False)["version_id"]
        files = [("ผลเจาะ-12860144.md", "# ผลเจาะ\nตัวเลข 12.5%"), ("ข้อมูลดิบ/_data-1.json", '{"a": 1}'),
                 ("รูป.png", "\x89PNG")]
        items = [{"name": n, **blobs.put(self.db, t.encode("utf-8"))} for n, t in files]
        r = q.start_run(self.db, vid, [{"box": "ag", "port": "in", "items": items, "data": {"folder": "12860144"}}], **kw)
        return r["run_id"]

    def claim(self, tags=("chat-api",), member=None):
        return q.claim(self.db, {"_id": "w_me", "tags": list(tags), "py": [], **({"member": member} if member else {})},
                       list(tags))

    def ask(self, got):
        return chatbox.api_answer(self.dir, self.db, got["job_id"], {"_id": "w_me"}, got["token"])

    # ---- the check of the flow ----------------------------------------------------------------------------------
    def test_the_flow_check_wants_a_prompt_gate_a_priced_model_and_a_way_out(self):
        no_gate = compile_flow(flow(API_BOX, prompt=None))
        self.assertIn("PROMPT_GATE", codes(no_gate), "a box with no 📝 โจทย์ทีม piped in")
        empty = compile_flow(flow(COMBINE_BOX, prompt="  "))
        self.assertIn("GATE_CONFIG", codes(empty), "a 📝 โจทย์ทีม with nothing pasted")
        bad_model = compile_flow(flow({**API_BOX, "model": "gpt-6.2-sol"}))
        self.assertIn("API_MODEL", codes(bad_model))
        none_out = compile_flow(flow(COMBINE_BOX, outputs=({"id": "rest", "name": "พักงาน"},)))
        self.assertIn("CHAT_NO_OUT", codes(none_out), "the ⚠ way alone is no way for the answer")
        good = compile_flow(flow(API_BOX, answer_gate=True))
        self.assertFalse(codes(good), good["issues"])
        self.assertEqual(good["boxes"]["ag"]["prompt_gate"], "brief")
        self.assertIn("chat-api", good["boxes"]["ag"]["requires"], "an older worker does not take it")
        self.assertNotIn("GATE_UNUSED", {i["code"] for i in good["issues"]}, "a 📝 โจทย์ทีม has no way in on purpose")

    def test_a_prompt_gate_feeds_only_chat_boxes_and_an_answer_gate_has_no_text(self):
        f = flow(COMBINE_BOX)
        f["nodes"][0]["executor"] = {"type": "none"}
        self.assertIn("PROMPT_GATE", codes(compile_flow(f)))
        f = flow(COMBINE_BOX, answer_gate=True)
        f["nodes"][2]["gate"]["text"] = "ข้อความ"
        self.assertIn("GATE_CONFIG", codes(compile_flow(f)))
        f = flow(COMBINE_BOX)
        f["nodes"][1]["gate"]["mode"] = "อะไร"
        self.assertIn("GATE_CONFIG", codes(compile_flow(f)))

    # ---- 📋 รวมโจทย์ → 📝 วางคำตอบ -------------------------------------------------------------------------------------
    def test_the_server_packs_the_prompt_and_every_file_into_one_zip_word_for_word(self):
        run = self.start(COMBINE_BOX, answer_gate=True)
        self.assertIsNone(self.claim(tags=("chat-api", "codex", "claude")), "no machine takes it, whatever it has")
        self.assertEqual(chatbox.combine_due(self.db), 1)
        self.assertEqual(q.run_status(self.db, run)["state"], "waiting", "the story waits at 📝 วางคำตอบ")
        made = self.f.packets.find_one({"run_id": run, "origin.box": "ag", "origin.port": "out"})
        self.assertEqual([i["name"] for i in made["items"]], ["โจทย์/12860144.zip"])
        self.assertEqual(made["data"], {"folder": "12860144"})
        z = zipfile.ZipFile(io.BytesIO(blobs.read(self.db, made["items"][0]["sha256"])))
        self.assertEqual(z.namelist(), ["โจทย์.md", "ผลเจาะ-12860144.md", "ข้อมูลดิบ/_data-1.json", "รูป.png"],
                         "the prompt first, then every file under its own name, pictures too")
        self.assertEqual(z.read("โจทย์.md").decode("utf-8"), TEAM_PROMPT, "the team's prompt exactly as pasted")
        self.assertEqual(z.read("ผลเจาะ-12860144.md").decode("utf-8"), "# ผลเจาะ\nตัวเลข 12.5%", "files byte for byte")
        waiting = chatbox.paste_waiting(self.f, "paste")
        self.assertEqual([w["story"] for w in waiting], ["12860144"])
        name, data = chatbox.paste_zip(self.f, "paste", waiting[0]["id"])
        self.assertEqual(name, "12860144.zip")
        self.assertEqual(data, blobs.read(self.db, made["items"][0]["sha256"]), "the person gets the box's zip as it is")

    def test_two_files_of_one_name_both_go_in_and_one_story_makes_the_same_zip(self):
        a, b = ({"items": [{"name": "ผล.md", **blobs.put(self.db, t.encode())}]} for t in ("หนึ่ง", "สอง"))
        z = zipfile.ZipFile(io.BytesIO(chatbox.make_zip(self.f, [a, b], [("โจทย์.md", b"x")])))
        self.assertEqual(z.namelist(), ["โจทย์.md", "ผล.md", "ผล (2).md"])
        self.assertEqual(z.read("ผล (2).md").decode(), "สอง")
        self.assertEqual(chatbox.make_zip(self.f, [a, b]), chatbox.make_zip(self.f, [a, b]), "fixed dates: same zip")

    # ---- the 📝 โจทย์ทีม gate's example files (owner 2 Dec 2026: "แนบ prompt+ตัวอย่างไปด้วย") -----------------------
    def examples(self):
        def ex(name, body, **more):
            return {"name": name, **blobs.put(self.db, body), **more}
        pdf_text = blobs.put(self.db, "ข้อความในข่าวดี".encode("utf-8"))
        return [ex("แบบข่าว.md", "# พาดหัวแบบนี้".encode("utf-8")),
                ex("ข่าวดี.pdf", b"%PDF-1.4 fake", text={**pdf_text, "pages": 1, "words": 3}),
                ex("ภาพ.png", b"\x89PNG fake")]

    def test_the_zip_has_the_prompt_then_every_example_as_it_is_then_the_storys_files(self):
        exs = self.examples()
        self.start(COMBINE_BOX, answer_gate=True, examples=exs)
        self.assertEqual(chatbox.combine_due(self.db), 1)
        made = self.f.packets.find_one({"origin.box": "ag", "origin.port": "out"})
        z = zipfile.ZipFile(io.BytesIO(blobs.read(self.db, made["items"][0]["sha256"])))
        self.assertEqual(z.namelist(), ["โจทย์.md", "ตัวอย่าง/แบบข่าว.md", "ตัวอย่าง/ข่าวดี.pdf", "ตัวอย่าง/ข่าวดี.pdf.txt",
                                        "ตัวอย่าง/ภาพ.png", "ผลเจาะ-12860144.md", "ข้อมูลดิบ/_data-1.json", "รูป.png"])
        self.assertEqual(z.read("ตัวอย่าง/ภาพ.png"), b"\x89PNG fake", "byte for byte")
        self.assertEqual(z.read("ตัวอย่าง/ข่าวดี.pdf.txt").decode("utf-8"), "ข้อความในข่าวดี")
        self.assertIn("ตัวอย่าง", chatbox.ASK_LINE, "the line a person types points at the examples")

    def test_the_api_gets_the_text_examples_after_the_prompt_and_is_told_what_it_could_not_take(self):
        chatbox.allow(self.dir, self.name, "ag", True, "หัวหน้า")
        self.start(API_BOX, examples=self.examples())
        self.ask(self.claim())
        text = json.loads(self.post.call_args.args[2])["messages"][0]["content"]
        self.assertTrue(text.startswith(TEAM_PROMPT))
        self.assertLess(text.index("=== ตัวอย่าง: แบบข่าว.md ===\n# พาดหัวแบบนี้"), text.index("# ของที่ได้รับ"))
        self.assertIn("=== ตัวอย่าง: ข่าวดี.pdf.txt ===\nข้อความในข่าวดี", text, "a PDF by the text read out of it")
        self.assertIn("ภาพ.png (รูป)", text)
        self.assertNotIn("PNG fake", text)

    def test_the_flow_check_takes_examples_as_a_box_does_and_a_new_one_makes_a_new_box_version(self):
        exs = self.examples()
        good = compile_flow(flow(API_BOX, examples=exs))
        self.assertFalse(codes(good), good["issues"])
        self.assertIn("ตัวอย่าง/ภาพ.png", good["boxes"]["ag"]["files"])
        self.assertIn("PROMPT_EXAMPLES", {i["code"] for i in good["issues"]}, "a picture cannot go to the API: said")
        self.assertNotIn("PROMPT_EXAMPLES", {i["code"] for i in compile_flow(flow(COMBINE_BOX, examples=exs))["issues"]})
        fewer = compile_flow(flow(API_BOX, examples=exs[:1]))
        self.assertNotEqual(good["boxes"]["ag"]["files"], fewer["boxes"]["ag"]["files"])
        bad = compile_flow(flow(COMBINE_BOX, examples=[{"name": "ไฟล์.exe", "sha256": "0" * 64}]))
        self.assertIn("EXAMPLE_TYPE", codes(bad))
        self.assertTrue(any(i["message"].startswith("เกต 📝") for i in bad["issues"]), "said of the gate, not a box")
        f = flow(COMBINE_BOX, answer_gate=True)
        f["nodes"][2]["gate"]["examples"] = exs
        self.assertIn("GATE_CONFIG", codes(compile_flow(f)), "📝 วางคำตอบ has no examples")
        with self.assertRaises(q.QueueError) as e:
            q.publish(self.db, self.name, flow(COMBINE_BOX, examples=[{"name": "ไม่ได้อัป.md", "sha256": "1" * 64}]),
                      library=False)
        self.assertEqual(e.exception.code, "BLOB_MISSING")

    def test_the_pasted_answer_leaves_the_gate_as_the_same_story(self):
        run = self.start(COMBINE_BOX, answer_gate=True)
        chatbox.combine_due(self.db)
        held = chatbox.paste_waiting(self.f, "paste")[0]["id"]
        got = chatbox.paste_answer(self.f, "paste", held, "# พาดหัว\n\nเนื้อข่าว", "หัวหน้า")
        self.assertEqual(got["file"], "บทความ/12860144.md")
        out = self.f.packets.find_one({"run_id": run, "sink": True, "sink_port": "paste:out"})
        self.assertEqual(out["data"], {"folder": "12860144"}, "เฝ้า 5 finds the story by its folder and code line")
        self.assertEqual([i["name"] for i in out["items"]], ["บทความ/12860144.md"])
        text = blobs.read(self.db, out["items"][0]["sha256"]).decode("utf-8")
        self.assertTrue(text.startswith("**รหัสข่าว:** 12860144\n\n# พาดหัว"), text)
        self.assertEqual(chatbox.paste_waiting(self.f, "paste"), [])
        with self.assertRaises(chatbox.ChatError) as e:
            chatbox.paste_answer(self.f, "paste", held, "อีกครั้ง", "หัวหน้า")
        self.assertEqual(e.exception.status, 404, "one answer per story")
        self.assertEqual(q.run_status(self.db, run)["state"], "finished", "the run ends with the answer")
        # 🧭 walks on through the gate to the 📋 box and the story put in at ▶ (item 258: QC reads the files before)
        from anvil import lineage
        way = lineage.piece_path(self.db, run, out["_id"], lambda flow: True)
        self.assertEqual([s["kind"] for s in way["steps"]], ["start", "box", "paste"], way["steps"])
        self.assertEqual((way["steps"][2]["by"], way["steps"][2]["items"][0]["name"]), ("หัวหน้า", "บทความ/12860144.md"))
        self.assertEqual(way["steps"][1]["box"], "ag")
        # an answer pasted before item 258 says no piece: the way starts at the gate, as it did
        self.f.packets.update_one({"_id": out["_id"]}, {"$unset": {"origin.packet": ""}})
        old = lineage.piece_path(self.db, run, out["_id"], lambda flow: True)["steps"]
        self.assertEqual([(s["kind"], s["gate"]) for s in old], [("start", "paste")])

    def test_an_empty_answer_is_refused_and_the_story_still_waits(self):
        self.start(COMBINE_BOX, answer_gate=True)
        chatbox.combine_due(self.db)
        held = chatbox.paste_waiting(self.f, "paste")[0]["id"]
        with self.assertRaisesRegex(chatbox.ChatError, "ยังไม่ได้วาง"):
            chatbox.paste_answer(self.f, "paste", held, "   ", "หัวหน้า")
        self.assertEqual(len(chatbox.paste_waiting(self.f, "paste")), 1)

    # ---- 🗑 ลบ ข่าวที่รอ (item 252) ------------------------------------------------------------------------------
    # owner 3 Dec 2026: "ฉันไม่สามารถลบออกได้เลย ถ้าทีมไม่ยอมมาส่งงาน ฉันอยากให้มันลบออกได้"
    def test_a_story_thrown_away_leaves_the_gate_its_run_ends_and_a_late_answer_is_refused(self):
        run = self.start(COMBINE_BOX, answer_gate=True)
        chatbox.combine_due(self.db)
        held = chatbox.paste_waiting(self.f, "paste")[0]["id"]
        self.assertEqual(q.run_status(self.db, run)["state"], "waiting", "the run waits for the answer")
        got = chatbox.paste_drop(self.f, "paste", [held], None, "หัวหน้า")
        self.assertEqual(got, {"deleted": 1, "stories": ["12860144"]})
        self.assertEqual(chatbox.paste_waiting(self.f, "paste"), [])
        self.assertEqual(q.run_status(self.db, run)["state"], "finished", "the run does not wait for ever")
        self.assertTrue(self.f.packets.find_one({"_id": held[2:]})["deleted"], "its piece goes as 📦 ลบ's does")
        self.assertEqual(self.f.stock_log.find_one({"node": "paste"})["by"], "หัวหน้า")
        with self.assertRaisesRegex(chatbox.ChatError, "ถูกลบ") as e:
            chatbox.paste_answer(self.f, "paste", held, "# คำตอบที่มาช้า", "ปั๊ป")
        self.assertEqual(e.exception.status, 404)
        self.assertIsNone(self.f.packets.find_one({"run_id": run, "sink_port": "paste:out"}), "nothing went on")
        with self.assertRaisesRegex(chatbox.ChatError, "ถูกลบ"):
            chatbox.paste_zip(self.f, "paste", held)
        with self.assertRaisesRegex(chatbox.ChatError, "ถูกลบ"):
            chatbox.paste_drop(self.f, "paste", [held], None, "หัวหน้า")

    def test_throwing_away_is_all_or_nothing_and_all_must_be_said_with_the_list_seen(self):
        from anvil.stock import ALL
        self.start(COMBINE_BOX, answer_gate=True)
        chatbox.combine_due(self.db)
        seen = chatbox.paste_seen(self.f, "paste")
        first = chatbox.paste_waiting(self.f, "paste")[0]["id"]
        with self.assertRaisesRegex(chatbox.ChatError, "ไม่พบข่าวนี้"):
            chatbox.paste_drop(self.f, "paste", [first, "p:ไม่มีชิ้นนี้"], None, "หัวหน้า")
        self.assertEqual(len(chatbox.paste_waiting(self.f, "paste")), 1, "one wrong id: nothing is thrown away")
        self.start(COMBINE_BOX, answer_gate=True)  # a second story comes after the screen read the list
        chatbox.combine_due(self.db)
        with self.assertRaises(chatbox.ChatError) as e:
            chatbox.paste_drop(self.f, "paste", ALL, seen, "หัวหน้า")
        self.assertEqual(e.exception.status, 409)
        self.assertEqual(len(chatbox.paste_waiting(self.f, "paste")), 2, "what came unseen is not thrown away")
        got = chatbox.paste_drop(self.f, "paste", ALL, chatbox.paste_seen(self.f, "paste"), "หัวหน้า")
        self.assertEqual(got["deleted"], 2)
        self.assertEqual(chatbox.paste_waiting(self.f, "paste"), [])

    def test_the_drop_body_wants_ids_or_all_said_out_loud(self):
        from pydantic import ValidationError
        from anvil.bodies import PasteDrop
        from anvil.stock import ALL
        self.assertEqual(PasteDrop.model_validate({"ids": ["p:1"]}).chosen(), ["p:1"])
        self.assertIs(PasteDrop.model_validate({"all": True, "seen": "abc"}).chosen(), ALL)
        for bad in ({}, {"ids": []}, {"all": False, "seen": "abc"}, {"all": "true", "seen": "abc"}, {"all": True},
                    {"ids": ["p:1"], "seen": "abc"}, {"ids": ["p:1"], "all": True, "seen": "abc"}, {"ids": ["p:1"], "x": 1}):
            with self.assertRaises(ValidationError, msg=bad):
                PasteDrop.model_validate(bad)

    def test_a_story_with_no_files_fails_at_the_combine_box(self):
        vid = q.publish(self.db, self.name, flow(COMBINE_BOX, answer_gate=True), library=False)["version_id"]
        run = q.start_run(self.db, vid, [{"box": "ag", "port": "in", "items": [], "data": {"folder": "1"}}])["run_id"]
        chatbox.combine_due(self.db)
        job = self.f.jobs.find_one({"run_id": run})
        self.assertEqual(job["status"], "FAILED")
        self.assertIn("ไม่มีไฟล์", job.get("error") or "")

    # ---- 🔌 ส่ง API ----------------------------------------------------------------------------------------------
    def test_an_older_worker_does_not_take_an_api_job(self):
        self.start(API_BOX)
        self.assertIsNone(self.claim(tags=("codex",)))
        self.assertIsNotNone(self.claim())

    def test_a_box_the_owner_did_not_allow_spends_nothing(self):
        self.start(API_BOX)
        with self.assertRaisesRegex(chatbox.ChatError, "อนุญาต") as e:
            self.ask(self.claim())
        self.assertEqual(e.exception.status, 403)
        self.post.assert_not_called()
        self.key.assert_not_called()

    def test_the_owners_run_gets_the_answer_once_and_the_book_has_it(self):
        chatbox.allow(self.dir, self.name, "ag", True, "หัวหน้า")
        self.start(API_BOX)
        got = self.claim()
        r = self.ask(got)
        self.assertEqual((r["port"], r["folder"]), ("out", "12860144"), "the first way that is not ⚠")
        self.assertEqual(r["files"][0]["name"], "บทความ/12860144.md")
        self.assertTrue(r["files"][0]["text"].startswith("**รหัสข่าว:** 12860144\n\n**หัวข่าว**"))
        self.assertEqual(r["tokens"], 1200)
        sent = json.loads(self.post.call_args.args[2])
        self.assertEqual((sent["model"], sent["store"]), ("chat-latest", False))
        self.assertEqual(len(sent["messages"]), 1, "one message: the same text a person copies at 📝 วางคำตอบ")
        self.assertTrue(sent["messages"][0]["content"].startswith(TEAM_PROMPT))
        self.assertIn("ตัวเลข 12.5%", sent["messages"][0]["content"])
        # the next try of the same job: the answer already paid for, no second call
        self.assertEqual(self.ask(got)["files"], r["files"])
        self.post.assert_called_once()
        money = chatbox.usage(self.dir, self.name)
        box = money["boxes"]["ag"]
        cost = (900 * 5_000 + 100 * 500 + 200 * 30_000) / 1e9
        self.assertEqual((box["allowed"], box["calls"], box["stories"]), (True, 1, 1))
        self.assertAlmostEqual(box["usd"], cost)
        self.assertEqual(money["recent"][0]["story"], "12860144")

    def test_a_members_run_never_spends(self):
        chatbox.allow(self.dir, self.name, "ag", True, "หัวหน้า")
        self.start(API_BOX, member=self.member)
        with self.assertRaisesRegex(chatbox.ChatError, "เจ้าของและแอดมิน"):
            self.ask(self.claim(member=self.member["_id"]))
        self.post.assert_not_called()

    def test_an_admins_run_spends_only_while_they_are_still_admin(self):
        chatbox.allow(self.dir, self.name, "ag", True, "หัวหน้า")
        self.start(API_BOX, admin=self.admin)
        got = self.claim()
        self.db.members.update_one({"_id": self.admin["_id"]}, {"$set": {"role": "edit"}})
        with self.assertRaisesRegex(chatbox.ChatError, "ไม่ได้เป็นแอดมิน"):
            self.ask(got)
        self.post.assert_not_called()
        self.db.members.update_one({"_id": self.admin["_id"]}, {"$set": {"role": "admin"}})
        self.assertEqual(self.ask(got)["folder"], "12860144")

    def test_an_admins_plain_run_on_their_own_machine_spends_too(self):
        """owner 4 Dec 2026: the team's admin pressed the plain ▶ and was told "ไม่ใช่แอดมิน": the person counts, not the button"""
        chatbox.allow(self.dir, self.name, "ag", True, "หัวหน้า")
        self.start(API_BOX, member=self.admin)
        got = self.claim(member=self.admin["_id"])
        self.assertEqual(self.ask(got)["folder"], "12860144")
        self.post.assert_called_once()
        self.start(API_BOX, member=self.admin)
        got = self.claim(member=self.admin["_id"])
        self.db.members.update_one({"_id": self.admin["_id"]}, {"$set": {"status": "suspended"}})
        with self.assertRaisesRegex(chatbox.ChatError, "ไม่ได้เป็นแอดมิน"):
            self.ask(got)
        self.post.assert_called_once()

    def test_no_budget_left_sends_nothing(self):
        chatbox.allow(self.dir, self.name, "ag", True, "หัวหน้า")
        with ledger(self.dir) as db, db:
            db.execute("UPDATE policy SET usd=0")
        self.start(API_BOX)
        with self.assertRaisesRegex(chatbox.ChatError, "งบ"):
            self.ask(self.claim())
        self.post.assert_not_called()

    def test_a_cut_answer_is_billed_and_not_sent_again(self):
        chatbox.allow(self.dir, self.name, "ag", True, "หัวหน้า")
        self.post.return_value = answer(finish="length")
        self.start(API_BOX)
        got = self.claim()
        with self.assertRaisesRegex(chatbox.ChatError, "ยาวเกิน"):
            self.ask(got)
        with self.assertRaisesRegex(chatbox.ChatError, "ไม่ส่งซ้ำ"):
            self.ask(got)
        self.post.assert_called_once()
        self.assertEqual(chatbox.usage(self.dir, self.name)["recent"][0]["state"], "incomplete")

    def test_stopping_a_box_takes_its_permission_away(self):
        chatbox.allow(self.dir, self.name, "ag", True, "หัวหน้า")
        chatbox.allow(self.dir, self.name, "ag", False, "หัวหน้า")
        self.assertFalse(chatbox.allowed(self.dir, self.name, "ag"))


if __name__ == "__main__":
    unittest.main()
