"""ANVIL เฝ้า 5 Dev · สาย B · ขั้นรวมภาพของ 2.3B (17 ธ.ค. 2569 · คุณBig "แตกงานรายการละงาน") · formula1_reference_images.py เรียก

2.1B ส่งบรีฟรายการละใบ · 2.2B เจาะพร้อมกันงานละหนึ่งภาพ · ที่นี่รับผลทีละใบ จดลง Note จนครบทุกใบของข่าว แล้วคืนเป็นชุดเดียว
ใช้ Note แทนเกต "AND ครบทุกชิ้น" เพราะเกตนั้นไม่รู้ว่าต้นทางเสร็จเมื่อรันทีละกล่อง (15 ธ.ค. จับคู่รูปผิดข่าวที่ เฝ้า 5)

รับ <รหัส>.json จาก 2.2B (หาเจอหรือหาไม่พบ) · บรีฟ .md ของใบที่ 2.2B ทำไม่สำเร็จ (ช่องพักงานของ 2.2B) นับเป็นหาไม่พบ
    <รหัส>.json ที่ไม่ได้แตกงาน (ไม่มีบรรทัด **งานย่อย:**) ผ่านไปเลย
กล่องต้องมี Note แบบ code_rw 1 ใบ และทำพร้อมกันได้ไม่เกิน 1"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Callable, NamedTuple

IMAGE_MAX = 6  # เท่ากับ DIG_MAX (2.2B) และ IMAGE_MAX (formula1_reference_images.py)
KEEP = 86400
NOTE_MAX = 150_000  # ANVIL ตัด Note ที่ 200,000 ตัวอักษรโดยไม่บอก
NOTE_HEAD = "# ที่เก็บงานเจาะ สาย B · โปรแกรมของกล่องรวมภาพเขียนเอง ห้ามแก้ด้วยมือ"
CODE = re.compile(r"^\*\*รหัสข่าว:\*\*[ \t]*(\S+)[ \t]*$", re.M)
SUB = re.compile(r"^\*\*งานย่อย:\*\* (\d+)/(\d+) · ชุด ([0-9a-f]{12})[ \t]*\n", re.M)
LOOK = "## ภาพที่ต้องค้นหา\n"
OTHERS = "\n## รายการอื่นของข่าวนี้ (งานอื่นค้นอยู่ ไม่ต้องค้น)\n"
CONCEPT_LINE = "งานนี้ไม่มีไฟล์ภาพจริงมาด้วย วาดเป็นภาพแนวคิดจากแกนข่าวในบรีฟ ไม่ต้องหาหรือรอภาพจริง"  # = w5_desk.py


class Bad(Exception):
    pass


def text_of(raw: bytes) -> str:
    return raw.decode("utf-8-sig").replace("\r\n", "\n")


def whole(text: str) -> dict:
    """the split brief → {key, i, n, sid, item, brief}: the brief as 2.1B wrote it, proved by the sha in its line"""
    m, code = SUB.search(text), CODE.search(text)
    if not m or not code or text.count(LOOK) != 1 or not re.fullmatch(r"[A-Za-z0-9._-]+", code.group(1)):
        raise Bad("บรีฟรายการละใบรูปแบบไม่ตรง")
    i, n, key = int(m.group(1)), int(m.group(2)), m.group(3)
    head, _, tail = (text[:m.start()] + text[m.end():]).partition(LOOK)
    mine, _, rest = tail.partition(OTHERS)
    items = {i: mine.strip()[1:].strip()}
    for line in rest.split("\n"):
        k = re.match(r"(\d+)\. (.+)$", line)
        if k:
            items[int(k.group(1))] = k.group(2)
    full = head + LOOK + "".join(f"- {items[k]}\n" for k in sorted(items))
    if sorted(items) != list(range(1, n + 1)) or hashlib.sha256(full.encode("utf-8")).hexdigest()[:12] != key:
        raise Bad("ประกอบบรีฟเต็มกลับไม่ตรงกับที่ 2.1B เขียน")
    return {"key": key, "i": i, "n": n, "sid": code.group(1), "item": items[i], "brief": full}


def files_of(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*")
                  if p.is_file() and not p.name.startswith("_") and not p.name.endswith(".values.json"))


def record(p: Path, now: int) -> dict | None:
    """what one input file says about one item · None = an answer to a brief that was not split"""
    raw = text_of(p.read_bytes())
    if p.suffix.lower() == ".json":
        doc = json.loads(raw)
        if not isinstance(doc, dict) or not isinstance(doc.get("brief"), str) or not isinstance(doc.get("story_id"), str):
            raise Bad("ไฟล์ .json ไม่ใช่ผลของ 2.2B")
        if not SUB.search(doc["brief"]):
            return None
        r = whole(doc["brief"])
        images = [x for x in doc.get("images") or [] if isinstance(x, dict) and x.get("page_url")]
        r.update(image=images[0] if images else None, advice=str(doc.get("concept_advice") or ""),
                 why="" if images else str((doc.get("missing") or [""])[0]) or f"{r['item']}: ไม่เจอหน้าที่ใช้ได้")
    elif p.suffix.lower() == ".md" and SUB.search(raw):
        r = whole(raw)
        r.update(image=None, advice="", failed=True, why=f"{r['item']}: งานเจาะของรายการนี้ทำไม่สำเร็จ (ดูรอบรันของ 2.2B)")
    else:
        raise Bad("ไม่ใช่ผลของ 2.2B และไม่ใช่บรีฟรายการละใบ")
    return {**r, "at": now}


def story(rows: list[dict]) -> dict:
    """the whole story, every item answered, in the shape 2.2B gives one that was not split"""
    rows = sorted(rows, key=lambda r: r["i"])
    images, missing, pages = [], [], {}
    for r in rows:
        if not r["image"]:
            missing.append(r["why"])
        elif r["image"]["page_url"] in pages:  # the second would be dropped as the same picture
            missing.append(f"{r['item']}: ได้หน้าเดียวกับรายการที่ {pages[r['image']['page_url']]} จึงใช้ครั้งเดียว")
        elif len(images) >= IMAGE_MAX:
            missing.append(f"{r['item']}: เกินโควตา {IMAGE_MAX} ภาพ")
        else:
            images.append(r["image"])
            pages[r["image"]["page_url"]] = r["i"]
    return {"story_id": rows[0]["sid"], "brief": rows[0]["brief"], "images": images, "missing": missing,
            "concept_advice": " · ".join(dict.fromkeys(r["advice"] for r in rows if r["advice"]))}


def concept_files(doc: dict) -> dict[str, str]:
    """what 2.4B gets when no item has a picture, as 2.2B writes it for a story with nothing to look for"""
    sid = doc["story_id"]
    return {f"{sid}.md": doc["brief"],
            f"{sid}_คำแนะนำภาพ.md": f"# คำแนะนำภาพ\n\n**รหัสข่าว:** {sid}\n\n{CONCEPT_LINE}\n\n## สิ่งที่ให้วาด\n"
                                    f"{doc.get('concept_advice') or 'วาดจากแนวทางภาพในบรีฟ ใช้วัตถุ ฉาก หรือสัญลักษณ์ที่สื่อแกนข่าว'}\n"}


def load(text: str) -> dict[str, dict[int, dict]]:
    sets: dict[str, dict[int, dict]] = {}
    for line in text.split("\n"):  # ไม่ใช้ splitlines: U+2028/U+0085 ในคำบรรยายจะตัดบรรทัดเป็นสองท่อน (CC)
        try:
            r = json.loads(line) if line.startswith("{") else None
            if r:
                put(sets, {**r, "i": int(r["i"]), "n": int(r["n"]), "at": int(r["at"]), "sid": str(r["sid"]), "item": str(r["item"]),
                           "brief": str(r["brief"]), "why": str(r["why"]), "advice": str(r["advice"]), "image": r["image"], "failed": r.get("failed") is True})
        except (ValueError, KeyError, TypeError):
            print(f"ข้ามบรรทัดที่อ่านไม่ได้ใน Note: {line[:80]}")
    return sets


def put(sets: dict, r: dict) -> None:
    """the newest answer of an item wins, but "not found" never replaces a picture"""
    had = sets.setdefault(r["key"], {}).get(r["i"])
    if had is None or r["image"] or not had["image"]:
        sets[r["key"]][r["i"]] = r


class Got(NamedTuple):
    ready: list[dict]  # whole stories
    held: list[tuple[str, str]]  # (file name, text) for พักงาน
    save: Callable[[], Any]  # writes what still waits back to the Note


def gather(inp: Path, note: Path, now: float | None = None) -> Got:
    now = int(now or time.time())
    ready, held, sets = [], [], load(text_of(note.read_bytes()))

    def hold(name: str, text: str) -> None:
        k = sum(n == name or n.startswith(f"{name}-") for n, _ in held)
        held.append((f"{name}-{k + 1}" if k else name, text))

    for p in files_of(inp):
        try:
            r = record(p, now)
            if r is None:
                ready.append({"images": [], "missing": [], **json.loads(text_of(p.read_bytes()))})
                print(f"{p.name}: ไม่ได้แตกงาน ทำเหมือนเดิม")
            else:
                put(sets, r)
                print(f"ข่าว {r['sid']}: รับใบที่ {r['i']}/{r['n']} ({'ได้ภาพ' if r['image'] else 'หาไม่พบ'})")
        except (Bad, ValueError, TypeError, AttributeError) as e:
            hold(p.stem, f"# พักงาน — 2.3B ขั้นรวมภาพ\n\n- ไฟล์: {p.name}\n- เหตุผล: {e}\n\n{p.read_bytes().decode('utf-8', 'replace')}\n")
            print(f"HOLD {p.name}: {e}")
    for key, rows in list(sets.items()):
        n = next(iter(rows.values()))["n"]
        if all(i in rows for i in range(1, n + 1)):
            if all(r.get("failed") for r in rows.values()):  # เครื่องหรือโควตามีปัญหา ไม่ใช่หาภาพไม่เจอ: เหมือนเดิมเมื่อ 2.2B ล้ม (CC)
                r = rows[1]
                hold(r["sid"], f"# พักงาน — 2.3B ขั้นรวมภาพ\n\n**รหัสข่าว:** {r['sid']}\n\n- เหตุผล: งานเจาะภาพล้มครบทั้ง {n} ใบ ดูรอบรันของ 2.2B "
                               f"แล้วรันใหม่จาก 2.1B\n\n{r['brief']}")
                print(f"HOLD ข่าว {r['sid']}: งานเจาะล้มทุกใบ")
                del sets[key]
                continue
            ready.append(story([rows[i] for i in range(1, n + 1)]))
            print(f"ข่าว {ready[-1]['story_id']}: ครบ {n} ใบ ได้ {len(ready[-1]['images'])} ภาพ ขาด {len(ready[-1]['missing'])}")
            del sets[key]
        else:
            print(f"ข่าว {next(iter(rows.values()))['sid']}: ได้ {len(rows)}/{n} ใบ รอใบที่เหลือ")
    size = lambda: sum(len(json.dumps(r, ensure_ascii=False)) + 1 for s in sets.values() for r in s.values())  # noqa: E731
    for key in sorted(sets, key=lambda k: max(r["at"] for r in sets[k].values())):
        rows = sets[key]
        late = now - max(r["at"] for r in rows.values()) > KEEP
        if late or size() > NOTE_MAX:
            r = next(iter(rows.values()))
            gone = [i for i in range(1, r["n"] + 1) if i not in rows]
            hold(f"{r['sid']}_ไม่ครบ", f"# พักงาน — 2.3B ขั้นรวมภาพ\n\n**รหัสข่าว:** {r['sid']}\n\n- เหตุผล: {'รอเกิน 1 วัน' if late else 'ที่จดงานใกล้เต็ม'} ยังไม่ได้ใบที่ {gone} "
                                        f"จาก {r['n']} ใบ · ถ้าข่าวนี้มีรูปแล้ว (รันซ้ำบางใบ) ไม่ต้องทำอะไร "
                                        f"· ถ้ายังไม่มี ให้รันใหม่จาก 2.1B\n\n{r['brief']}")
            del sets[key]
    lines = [json.dumps(s[i], ensure_ascii=False) for s in sets.values() for i in sorted(s)]
    return Got(ready, held, lambda: note.write_bytes(("\n".join([NOTE_HEAD, *lines]) + "\n").encode("utf-8")))
