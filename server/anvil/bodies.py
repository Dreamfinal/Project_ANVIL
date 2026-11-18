"""What a route accepts, checked before the route runs (owner 17 Nov 2026: "ออกแบบ API ให้ใช้ผิดได้ยาก").

The rule for every body (anvil_lint.py L1 holds new code to it):
  - a wrong, missing or unknown value is refused with a Thai message, never guessed. A body read by hand
    (`bool(body.get("move"))`) turned the text "false" into a move and a mistyped role into edit rights.
  - "every piece" is said out loud ({"all": true}); a list left out never means "all".
  - one model per action, so a route does one thing.

Write a model per action, on Strict, with the shared types below; the route takes it as its body parameter:

    @app.post("/api/flows/{name}/stock/delete", dependencies=[Depends(require_admin)])
    def delete_stock(name: str, body: StockDelete) -> dict[str, Any]:
        return _stock_delete(name, body)

The 📦 stock routes in api.py were the first done this way (phase 7 item 122): use them as the example.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

MAX_IDS = 5000


class Strict(BaseModel):
    """Every body: exact types ("false" is not false), no keys the route does not know (a typo is refused)."""
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
"""A name or an id: not empty, not huge."""
Ids = Annotated[list[Text], Field(min_length=1, max_length=MAX_IDS)]
"""Piece ids picked on the screen: at least one."""


def one_of(model: BaseModel, *names: str, say: str) -> None:
    """Exactly one of these fields is given (the others left out)."""
    if sum(getattr(model, n) is not None for n in names) != 1:
        raise ValueError(say)


class Pick(Strict):
    """Which pieces: ids = these ones, all = true = every one that can go. Exactly one of the two."""
    ids: Ids | None = None
    all: Literal[True] | None = None

    @model_validator(mode="after")
    def _one(self):
        one_of(self, "ids", "all", say="เลือกชิ้น (ids) หรือบอกว่าทั้งหมด (all: true) อย่างใดอย่างหนึ่ง")
        return self

    def chosen(self):
        """What stock.py takes: the list, or stock.ALL."""
        from .stock import ALL
        return ALL if self.all else list(self.ids or [])


# ---------------------------------------------------------------- 📦 ของที่คาอยู่ (stock)

class StockOrder(Strict):
    """"⏳ รอทำ" ↑↓: these waiting pieces, top first."""
    ids: Ids


class StockDelete(Strict):
    """Throw away pieces: these ids, or everything sitting at one box (node). Exactly one of the two."""
    ids: Ids | None = None
    node: Text | None = None

    @model_validator(mode="after")
    def _one(self):
        one_of(self, "ids", "node", say="บอกชิ้นที่จะลบ (ids) หรือกล่องที่จะลบทั้งหมด (node) อย่างใดอย่างหนึ่ง")
        return self


class StockToStore(Pick):
    """"ดูด" (move: true) / "ก๊อปปี้" (move: false) finished pieces at node into the 📥 กล่องเก็บของ store."""
    version_id: Text
    node: Text
    store: Text
    move: bool


class StockRestore(Pick):
    """"↩ คืนกลับ" what a 📥 กล่องเก็บของ keeps; keep: true = the backup stays in the store too."""
    version_id: Text
    store: Text
    keep: bool


# ---------------------------------------------------------------- 🖥 machines and members (phase 7 item 124)

class MemberApprove(Strict):
    """Let a member in with the rights picked on the machines tab. Never guessed: a role left out or mistyped was
    taken as "edit", the larger right."""
    role: Literal["edit", "view"]


class WorkerPause(Strict):
    """⏸ / ▶ a machine: paused true = it takes no new work, false = it takes work again."""
    paused: bool


# ---------------------------------------------------------------- ▶ runs and gates (phase 7 item 124)

class RunStop(Strict):
    """"หยุดรับงานใหม่" (finish: what was started goes on to the end) or "หยุดทันที" (now)."""
    how: Literal["finish", "now"]


class ValveSet(Strict):
    """Open (true) or shut (false) a valve, or the way out of a 📥 กล่องเก็บของ. The text "false" is not false."""
    flow: Text
    gate: Text
    open: bool


class InboxClear(Strict):
    """"ทิ้งของที่รออยู่" of one 📥 ช่องรับ. No inbox given was every inbox of the factory."""
    inbox: Text


class BoxStatsClear(Strict):
    """Clear a box's time · tokens · score: one run (run_id) or every run (all: true). Exactly one of the two.
    Bringing them back is a route of its own (…/stats/{box}/restore)."""
    run_id: Text | None = None
    all: Literal[True] | None = None

    @model_validator(mode="after")
    def _one(self):
        one_of(self, "run_id", "all", say="บอกรอบที่จะล้าง (run_id) หรือบอกว่าทุกรอบ (all: true) อย่างใดอย่างหนึ่ง")
        return self

    def chosen(self):
        """What queue.clear_box_stats takes: the run id, or stock.ALL."""
        from .stock import ALL
        return ALL if self.all else self.run_id


# ---------------------------------------------------------------- refusals in Thai

_SAY = {
    "missing": "ต้องระบุ",
    "extra_forbidden": "ไม่รู้จักช่องนี้",
    "string_type": "ต้องเป็นข้อความ",
    "bool_type": "ต้องเป็น true หรือ false",
    "int_type": "ต้องเป็นจำนวนเต็ม",
    "list_type": "ต้องเป็นรายการ",
    "dict_type": "ต้องเป็นก้อนข้อมูล {…}",
    "model_type": "ต้องเป็นก้อนข้อมูล {…}",
    "literal_error": "ค่าไม่ถูก",
    "string_too_short": "ห้ามว่าง",
    "string_too_long": "ยาวเกินไป",
    "too_short": "ต้องมีอย่างน้อยหนึ่งรายการ",
    "too_long": "มีรายการมากเกินไป",
    "json_invalid": "ไม่ใช่ JSON",
}


def thai_errors(errors: list[dict[str, Any]]) -> str:
    """FastAPI's list of validation errors as one Thai line the screen can show as it is."""
    parts = []
    for e in errors:
        where = ".".join(str(x) for x in e.get("loc", ()) if x not in ("body", "query", "path", "header"))
        if e.get("type") == "value_error":  # a model's own rule (one_of …): its message is already Thai
            say = str((e.get("ctx") or {}).get("error") or e.get("msg", ""))
        elif e.get("type") == "literal_error":
            expected = (str((e.get("ctx") or {}).get("expected", "")).replace("True", "true").replace("False", "false")
                        .replace("'", "").replace(" or ", " หรือ "))
            say = f"ต้องเป็น {expected}".strip()
        else:
            say = _SAY.get(str(e.get("type")), str(e.get("msg", "")))
        parts.append(f"{where}: {say}" if where else say)
    return "ค่าที่ส่งมาไม่ถูก · " + " · ".join(dict.fromkeys(parts))


Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Sha = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


class InboxFile(Strict):
    """A file of an imported piece, already stored; name is its path inside the folder."""
    name: Annotated[str, StringConstraints(min_length=1, max_length=1000)]
    sha256: Sha
    size: Annotated[int, Field(ge=0)]


class InboxPiece(Strict):
    """One piece: its files (a folder = one piece of many files) and, if any, its data."""
    items: Annotated[list[InboxFile], Field(min_length=1, max_length=20_000)]
    data: dict[str, Any] | None = None


class InboxImport(Strict):
    """"นำเข้าไฟล์ / โฟลเดอร์" on a 📥 ช่องรับ: up to 5000 pieces at once (more was cut without a word)."""
    inbox: Text
    pieces: Annotated[list[InboxPiece], Field(min_length=1, max_length=5000)]  # = factories.IMPORT_MAX
    label: Short | None = None
