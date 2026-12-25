"""สถานีกว้าง (wide station) of Part 1: what its two program boxes share, 5.3 ส่งใบกิ่งทีละใบ (wide_route.py) and
5.5 รวมกิ่ง (wide_merge.py). Agreed with Codex and the owner on 26 Nov 2026 (letters 53–55): the trunk ladder (2.2 ·
2.3) stays as it is, the branch's tickets go to the same search team (group 3) and market desk (group 4), one at a time
per file, and come back here through the IF gate 5.4 (the file has wide_ticket at its top), never through 2.3.

The packet keeps everything of the station under packet["wide"]:
    input     what 5.1 and 5.2 read (made by 5.1's rules, w1/w1_form.py: a form box gets no other script)
    w1 · w2   their answers as they stood
    tickets   5.2's tickets, each with status and tries (every search or measure it had)
    queue     the codes of the tickets not sent yet · current: the one out now
    stash     the trunk's market slot, kept aside while a branch's market ticket is out
    answers · usable · open · gaps · kind · spent   5.5's result for the writers
"""
import json
from pathlib import Path

MAX_DOC_ATTEMPTS = 2           # document searches a story may spend (5.2's budget: 200k, ~67k a search)
MAX_MARKET = 1


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def take():
    """the one packet of this job, from whichever input port it came in by (5.3 has two)"""
    ports = read("ports.json")
    docs = [p for folder in ports["inputs"].values() for p in Path(folder).rglob("*.json")
            if not p.name.startswith("_") and not p.name.endswith(".values.json")]
    if len(docs) != 1:
        raise ValueError(f"ต้องรับแฟ้มข่าวครั้งละหนึ่งชิ้น (ได้ {len(docs)})")
    return read(docs[0])


def send(port, doc, name="packet.json"):
    folder = Path(read("ports.json")["outputs"][port])
    (folder / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf8")
