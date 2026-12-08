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

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .panel import LEVELS as PANEL_LEVELS, MAX_CONTROLS  # panel.py imports nothing of ANVIL's

MAX_IDS = 5000


class Strict(BaseModel):
    """Every body: exact types ("false" is not false), no keys the route does not know (a typo is refused)."""
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class StrictQuery(BaseModel):
    """The ?key=value of a GET route, taken as `q: Annotated[TheModel, Query()]` (item 189, ตัวอ่านผลกล่อง was the
    first): no keys the route does not know (?statu=FAILED is refused, never read as "every status"). Not strict
    like Strict: a value in a query is always text, so "20" has to be read as the number 20."""
    model_config = ConfigDict(extra="forbid", frozen=True)


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
"""A name or an id: not empty, not huge."""
Ids = Annotated[list[Text], Field(min_length=1, max_length=MAX_IDS)]
"""Piece ids picked on the screen: at least one."""


class DisclosureWindow(Strict):
    key: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    start: Text
    after: Text
    through: Text

    @model_validator(mode="after")
    def _times(self):
        try:
            start, after, through = map(datetime.fromisoformat, (self.start, self.after, self.through))
            if start.utcoffset() is not None and start <= after <= through:
                return self
        except (ValueError, TypeError, OverflowError):
            pass
        raise ValueError("ระบุช่วงเวลาดัชนีตามลำดับและใส่เขตเวลาให้ครบ")


class DisclosureReserve(DisclosureWindow):
    resume: bool


class DisclosureRow(Strict):
    issuer: Text
    title: Annotated[str, StringConstraints(min_length=1, max_length=4000)]
    locator: Annotated[str, StringConstraints(min_length=1, max_length=4000)]
    url: Annotated[str, StringConstraints(min_length=1, max_length=4000, pattern=r"^https?://[^/\s]+")]
    first: Text | None
    last: Text | None

    @model_validator(mode="after")
    def _times(self):
        if self.first is None and self.last is None:
            return self
        try:
            first, last = map(datetime.fromisoformat, (self.first, self.last))
            if first.utcoffset() is not None and first <= last:
                return self
        except (ValueError, TypeError, OverflowError):
            pass
        raise ValueError("ระบุเวลาเริ่มและเวลาสิ้นสุดพร้อมเขตเวลา หรือระบุ null ทั้งคู่")


DisclosureLines = Annotated[list[Annotated[str, StringConstraints(min_length=1, max_length=4000)]], Field(max_length=250)]


class DisclosureSave(Strict):
    window: DisclosureWindow
    complete: bool
    coverage: DisclosureLines
    gaps: DisclosureLines
    source_notes: Annotated[DisclosureLines, Field(min_length=1)]
    rows: Annotated[list[DisclosureRow], Field(max_length=5000)]

    @model_validator(mode="after")
    def _coverage(self):
        if self.complete and (not self.coverage or self.gaps):
            raise ValueError("ผลค้นที่ครบต้องระบุหน้าที่ตรวจและไม่มีช่วงขาด")
        if not self.complete and not self.gaps:
            raise ValueError("ผลค้นที่ไม่ครบต้องระบุช่วงที่ขาด")
        return self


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
    """Throw away pieces: these ids, or everything sitting at one box (node). Exactly one of the two. node goes with
    seen, the stamp of the list the screen showed (phase 7 item 185): what came to the box since is not thrown away
    unseen, the delete is refused instead."""
    ids: Ids | None = None
    node: Text | None = None
    seen: Text | None = None

    @model_validator(mode="after")
    def _one(self):
        one_of(self, "ids", "node", say="บอกชิ้นที่จะลบ (ids) หรือกล่องที่จะลบทั้งหมด (node) อย่างใดอย่างหนึ่ง")
        if (self.node is None) != (self.seen is None):
            raise ValueError("ลบทั้งกล่อง (node) ต้องส่ง seen ของรายการที่เห็นบนจอมาด้วย · ลบทีละชิ้น (ids) ไม่ต้องส่ง seen")
        return self


class StockToStore(Pick):
    """"ดูด" (move: true) / "ก๊อปปี้" (move: false) finished pieces at node into the 📥 กล่องเก็บของ store."""
    version_id: Text
    node: Text
    store: Text
    move: bool


class StockBackup(Pick):
    """"🗄 แบ็กอัป" (phase 7 item 163): a copy of pieces sitting at node into the 🗄 กล่อง Backup backup. No pipe."""
    version_id: Text
    node: Text
    backup: Text


class StockRestore(Pick):
    """"↩ คืนที่เดิม" (phase 7 item 163): copies in the 🗄 กล่อง Backup backup go back to where each one sat.
    Only a backup box puts back (a 📥 กล่องเก็บของ no longer does: one box, one job). move (phase 7 item 167, the
    screen's "คืนแล้วลบสำเนาในกล่อง Backup ทิ้ง", unticked at first): true = a copy put back is gone from the backup,
    false = it stays there too. Always said: left out is refused, not taken as either."""
    version_id: Text
    backup: Text
    move: bool


class StockRedo(Pick):
    """"↻ ทำใหม่ที่ …" (phase 7 item 173): failed pieces kept in the 📥 กล่องเก็บของ store go back to the way in of the
    box that failed, as that job got them, waiting for "▶" there. They leave the store.
    box (item 196): pieces held there on purpose (not failed) go, on their story, to this box the owner picked (one the
    story passed before the box it came out of) · only with ids · port: the box's way in, when it has several."""
    version_id: Text
    store: Text
    box: Text | None = None
    port: Text | None = None


class StockListClear(Strict):
    """🗑 ล้างรายชื่อ: the whole 📋 list a 🎫 จองคิว gate keeps (the gate is in the path). all is said."""
    all: Literal[True]


class StockLogClear(Strict):
    """🗑 ลบประวัติ: every 🕘 line of one box, for good. all is said, never taken from a missing field."""
    node: Text
    all: Literal[True]


# ---------------------------------------------------------------- 🖥 machines and members (phase 7 item 124)

class MemberApprove(Strict):
    """Let a member in with the rights picked on the machines tab. Never guessed: a role left out or mistyped was
    taken as "edit", the larger right. "admin" = "edit" and ▶ รัน on the machines picked (members.ROLES)."""
    role: Literal["admin", "edit", "view"]


class MemberRoleSet(Strict):
    """🛡 The right of someone already let in, changed (members.set_role): said every time, never guessed."""
    role: Literal["admin", "edit", "view"]


class WorkerPause(Strict):
    """⏸ / ▶ a machine: paused true = it takes no new work, false = it takes work again."""
    paused: bool


class NoticePost(Strict):
    """📢 ประกาศ (phase 7 item 208): the text every approved member sees in the middle of their screen. Takes the
    place of the notice up before it. Empty or only spaces is refused, never a blank popup."""
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class NoticeDelete(Strict):
    """ลบประกาศ: the id of the notice the owner saw, so a press on an old one never takes a newer one down."""
    id: Text


# ---------------------------------------------------------------- ▶ runs and gates (phase 7 item 124)

class RunStop(Strict):
    """"หยุดรับงานใหม่" (finish: what was started goes on to the end) or "หยุดทันที" (now)."""
    how: Literal["finish", "now"]


JobStatus = Literal["READY", "HELD", "CLAIMED", "DONE", "FAILED", "DEAD", "CANCELLED"]
"""Every status a job can be in (anvil/queue.py)."""


class BoxJobsQuery(StrictQuery):
    """ตัวอ่านผลกล่อง (item 189): which jobs of one box in one run to read. trace = the piece's whole trace or its end
    (6 letters or more, as the screens show it); every job it matches comes back, never a guess at one. No trace = every
    job of the box in that run. limit: 20 unless asked, at most 200; the answer says when there were more."""
    trace: Annotated[str, StringConstraints(min_length=6, max_length=120, pattern=r"^[A-Za-z0-9_]+$")] | None = None
    status: JobStatus | None = None
    limit: Annotated[int, Field(ge=1, le=200)] = 20


class PiecePathQuery(StrictQuery):
    """🧭 ดูเส้นทาง (item 200): which piece of the run, by its packet id (a result, one at a box, one a box made). One
    piece always: there is no "every piece" here."""
    packet: Annotated[str, StringConstraints(min_length=4, max_length=120, pattern=r"^pk_[A-Za-z0-9_]+$")]


class StockPathQuery(StrictQuery):
    """🧭 ดูเส้นทาง of one row of the 📦 window, in the factory of the route (lineage.stock_path): a piece (pk_), what
    another factory sent waiting in a 📥 ช่องรับ (ib_), or a job not done yet (job_). One row always."""
    piece: Annotated[str, StringConstraints(min_length=4, max_length=120, pattern=r"^(pk|ib|job)_[A-Za-z0-9_]+$")]


class ValveSet(Strict):
    """Open (true) or shut (false) a valve, or the way out of a 📥 กล่องเก็บของ. The text "false" is not false."""
    flow: Text
    gate: Text
    open: bool


class TeamValveSet(Strict):
    """The same switch from the team web: the factory is the one in the path (/api/team/flows/{name}/valves)."""
    gate: Text
    open: bool


# ---- 🔗 ลิงก์อ่าน of a 📥 กล่องเก็บของ (phase 7 item 237 · readlink.py): the factory is the one in the path

class ReadLinkGate(Strict):
    """Make, renew, close or set the plain page of the link of this store: one route each."""
    gate: Text


class ReadLinkPage(Strict):
    """The factory's own .html (uploaded first with PUT /api/blobs/<sha256>) as the page of the link."""
    gate: Text
    sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    name: Text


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


class BoxStatsPurge(Strict):
    """🗑 ลบถาวร: delete for good every job whose numbers were cleared from a box. It cannot be undone, so "every"
    is said out loud ({"all": true})."""
    all: Literal[True]


# ---------------------------------------------------------------- ▶ starting a run (phase 7 item 126)
# POST /api/runs did four things picked by which key was sent ("stock", "release", "factories", or a plain run), and
# a range sent empty ran the whole factory. Now a route each, and a range is whole or refused.

Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
"""A label or a choice that may be left empty."""
Machines = Annotated[list[Text], Field(min_length=1, max_length=500)]


class RunInput(Strict):
    """One piece put into a box's in-port: text or numbers (data), files (items already uploaded), or both.
    blank = true: a blank envelope on purpose (no file, no text; at most a test number {"n": k}). A blank one sent
    into a box that takes pieces without saying so is refused by queue.start_run (owner 19 Nov 2026: 14 blank
    envelopes went into 03 บก.หาข่าว · ค่าเงิน, "มันไม่ควรเกิดซองเปล่าเกิดขึ้นอีก")."""
    box: Text
    port: Short  # may be empty: a first box with no in-port (test p13)
    items: Annotated[list[dict[str, Any]], Field(max_length=1000)] = []
    data: Any = None
    blank: bool = False

    @model_validator(mode="after")
    def _blank(self):
        if self.blank and (self.items or not (self.data is None or (isinstance(self.data, dict) and set(self.data) <= {"n"}))):
            raise ValueError("ซองเปล่า (blank) ต้องไม่มีไฟล์และไม่มีข้อความ · ถ้ามีของให้ใส่ ไม่ต้องบอก blank")
        return self


class StoreTarget(Strict):
    """"มีของเข้ากล่องเก็บของครบ n ชิ้น" (phase 7 item 239): gate = a 📥 store of the flow (queue._clean_limits checks it
    is one) · n = pieces that came into it in this run."""
    gate: Text
    n: Annotated[int, Field(ge=1, le=10**6)]


class StopTargets(Strict):
    """Stop the whole run when this many results (at the flow's end) / tokens / minutes / jobs that gave up for good
    (failed, phase 7 item 233) / pieces into one 📥 store (store, item 239), whichever comes first."""
    results: Annotated[int, Field(ge=1, le=10**9)] | None = None
    tokens: Annotated[int, Field(ge=1, le=10**13)] | None = None
    minutes: Annotated[int, Field(ge=1, le=10**6)] | None = None
    failed: Annotated[int, Field(ge=1, le=10**6)] | None = None
    store: StoreTarget | None = None


MAX_FEED = 1_000_000  # pieces or sets one run takes in (queue.MAX_SETS keeps new sets lower)


class Feed(Strict):
    """How much goes into the run (once "รับเข้าไม่เกิน" / "Input"): n = this many (new pieces: sets, the run window
    sends 1 = "ส่งครั้งเดียว" · what waits: pieces, "หยิบ n ชิ้น"), all = true = every piece that waits now (with new
    pieces: "ส่งซ้ำ", on and on until a stop target; phase 7 item 207). Exactly one of the two: nothing sent is never
    "all" (หลักที่ 2)."""
    n: Annotated[int, Field(ge=1, le=MAX_FEED)] | None = None
    all: Literal[True] | None = None

    @model_validator(mode="after")
    def _one(self):
        one_of(self, "n", "all", say="รับเข้า: บอกจำนวน (n) หรือบอกว่าทั้งหมด (all: true) อย่างใดอย่างหนึ่ง")
        return self


class BoxLimits(Strict):
    """One box's row of the limits table (phase 7 item 190, owner 22 Nov 2026: "3 ระบบนี้มันตั้งค่าแยกกันได้"), each on
    its own: at_once = no more than this many of its jobs at once ("Session") · good = go on until it has sent this
    many pieces on ("Output"; a job that fails, or sends nothing, does not count: owner "งานพังไม่นับสิ มันจะยัง 29
    อยู่"). What comes to a full box waits in front of it. Its "Input" (take: start this many jobs, then no more) is
    gone since phase 7 item 207 (owner 28 Nov 2026: "งงชิบหาย ตัด input ออก"): sent, it is refused as unknown."""
    at_once: Annotated[int, Field(ge=1, le=10_000)] | None = None
    good: Annotated[int, Field(ge=1, le=MAX_FEED)] | None = None

    @model_validator(mode="after")
    def _some(self):
        if self.at_once is None and self.good is None:
            raise ValueError("เพดานกล่อง: ตั้งอย่างน้อย 1 ช่อง (at_once / good) หรือไม่ต้องส่งกล่องนั้นมา")
        return self


class LoopGap(Strict):
    """A wait drawn at random each time, min to max minutes (min = max: that many each time): "พักระหว่างรอบ" of
    🔁 วนรอบใหม่ (gap, phase 7 item 234) and "⏰ เว้นระยะ" before each next piece goes in (pace, item 243)."""
    min: Annotated[int, Field(ge=1, le=1440)]
    max: Annotated[int, Field(ge=1, le=1440)]

    @model_validator(mode="after")
    def _order(self):
        if self.min > self.max:
            raise ValueError("เวลาสุ่ม: นาทีน้อยสุด (min) ต้องไม่มากกว่านาทีมากสุด (max)")
        return self


class RunLimits(Strict):
    """"จำนวนและเป้าหยุด" of the run window (phase 7 item 190, owner 22 Nov 2026: "ให้มันเป็นไปในทางเดียวกัน ไม่ใช่
    ตัดผ้าแปะๆ"). One meaning in every mode: at_once = jobs of the run at once, all boxes together; pieces go into the
    first boxes only while the run has room (queue._fill), so what is further along gets the free places first.
    boxes = the rows of the boxes (box id or name → BoxLimits). stop / how = when the whole run stops, and how."""
    at_once: Annotated[int, Field(ge=1, le=10_000)]
    feed: Feed
    boxes: Annotated[dict[Text, BoxLimits], Field(max_length=2000)] = {}
    stop: StopTargets = StopTargets()
    how: Literal["finish", "now"] = "finish"
    # "ทำงานไปเรื่อยๆ จนกว่าจะกดหยุดเอง" (phase 7 item 234): a round that ends starts the next with the same settings
    # (Output counted per round), after gap when given; only with loop
    loop: bool = False
    gap: LoopGap | None = None
    # "⏰ เว้นระยะ" (phase 7 item 243, owner 1 Dec 2026: "ทำไมการสุ่มเวลา นายเอาไปผูกกับเงื่อนไขเดียวแบบนั้นอะ มันควรใช้ได้
    # ทุกอันสิ"): in every way of running, one piece (or set) goes in, then a wait drawn in min–max minutes before the next
    pace: LoopGap | None = None

    @model_validator(mode="after")
    def _gap(self):
        if self.gap is not None and not self.loop:
            raise ValueError("พักระหว่างรอบ (gap) ใช้คู่กับ 🔁 วนรอบใหม่ (loop: true) เท่านั้น")
        return self

    def plain(self) -> dict[str, Any]:
        """What queue.start_run takes."""
        return {"at_once": self.at_once, "feed": "all" if self.feed.all else self.feed.n,
                "boxes": {b: lim.model_dump(exclude_none=True) for b, lim in self.boxes.items()},
                "stop": self.stop.model_dump(exclude_none=True), "how": self.how,
                **({"loop": True, **({"gap": self.gap.model_dump()} if self.gap else {})} if self.loop else {}),
                **({"pace": self.pace.model_dump()} if self.pace else {})}


class RunRange(Strict):
    """Which boxes run: from–to (both said), or a list of boxes: the boxes of one group ("รันเฉพาะกรุ๊ป", label = the
    group's name) or the boxes ticked in "หลายกล่อง" (phase 7 item 131, no label). Exactly one of the two: a range sent
    empty was taken as no range, so the whole factory ran."""
    from_: Text | None = Field(default=None, alias="from")
    to: Text | None = None
    boxes: Annotated[list[Text], Field(min_length=1, max_length=2000)] | None = None
    label: Short | None = None

    @model_validator(mode="after")
    def _one(self):
        span, group = self.from_ is not None or self.to is not None, self.boxes is not None
        if span == group:
            raise ValueError("ช่วงที่จะรัน: บอกกล่องแรกและกล่องสุดท้าย (from, to) หรือรายชื่อกล่อง (boxes) อย่างใดอย่างหนึ่ง")
        if span and (self.from_ is None or self.to is None):
            raise ValueError("ช่วงที่จะรัน: ต้องบอกทั้งกล่องแรก (from) และกล่องสุดท้าย (to)")
        if span and self.label is not None:
            raise ValueError("ช่วงที่จะรัน: label ใช้กับรายชื่อกล่อง (boxes) เท่านั้น")
        return self

    def plain(self) -> dict[str, Any]:
        """What queue.start_run takes."""
        if self.boxes:
            return {"boxes": list(self.boxes), **({"label": self.label} if self.label else {})}
        return {"from": self.from_, "to": self.to}


class AiPick(Strict):
    """The run dialog's "AI ที่ใช้รอบนี้". No model named = Luna high (Claude Code: Sonnet high), never the box's own
    or the machine's (queue.with_default, phase 7 item 182)."""
    provider: Short | None = None
    model: Short | None = None
    effort: Short | None = None


class _RunWith(Strict):
    """What a plain run takes, the owner's and the team web's alike."""
    inputs: Annotated[list[RunInput], Field(max_length=100_000)] = []
    limits: RunLimits | None = None
    range: RunRange | None = None
    take: Literal["first", "all"] | None = None
    pick: Ids | None = None
    ai: AiPick | None = None
    max_attempts: Annotated[int, Field(ge=1, le=20)] | None = None
    # "📡 เฝ้ากล่อง" (was "⏳ รอรับงาน", phase 7 item 172, owner 19 Nov 2026: "pc2 ตั้งให้รันกล่อง 4 5 6 เป็นเวลา 60นาที มันก็จะรัน 4 5 6
    # "รอ" ได้"): the run keeps taking what comes to its boxes until a stop target (queue.feed_waiting)
    wait: bool = False

    @model_validator(mode="after")
    def _pick(self):
        if self.pick is not None and self.take is None:
            raise ValueError("เลือกชิ้นที่จะรัน (pick) ได้เฉพาะตอนทำต่อของที่คาอยู่ (take)")
        if self.pick is not None and self.limits is not None and self.limits.loop:
            raise ValueError("🔁 วนรอบใหม่ ใช้กับโหมดโฟกัสไม่ได้ (ชิ้นที่เลือกทำได้ครั้งเดียว)")
        return self

    @model_validator(mode="after")
    def _wait(self):
        if not self.wait:
            return self
        if self.range is None or self.take != "first":
            raise ValueError("เฝ้ากล่อง ต้องเลือกกล่อง หลายกล่อง หรือกรุ๊ป และทำของที่คาหน้ากล่องนั้น (take: first)")
        if self.inputs:
            raise ValueError("เฝ้ากล่อง ใส่ของใหม่พร้อมกันไม่ได้ · รอบนี้ทำของที่คาอยู่และของที่ไหลมาถึงเท่านั้น")
        if self.pick is not None:
            raise ValueError("เฝ้ากล่อง ใช้กับโหมดโฟกัสไม่ได้ (งานที่จะมาถึงยังเลือกไม่ได้)")
        if self.limits is not None and self.limits.loop:
            raise ValueError("เฝ้ากล่อง ใช้กับ 🔁 วนรอบใหม่ไม่ได้ · เฝ้ากล่องรองานที่ไหลมาอยู่แล้ว")
        # any stop target will do, งานพังครบ and ของเข้ากล่องเก็บของ too (phase 7 item 239): one that may never come
        # is the owner's call, as "ทำงานไปเรื่อยๆ" is, and the window says so
        if self.limits is None or (self.limits.feed.all and not self.limits.stop.model_dump(exclude_none=True)):
            raise ValueError("เฝ้ากล่อง ต้องตั้งหยิบกี่ชิ้น หรือ Output / เงื่อนไขหยุดอย่างน้อย 1 ข้อ ไม่อย่างนั้นจะรอไม่หยุด")
        return self

    def run_kw(self) -> dict[str, Any]:
        """The keyword arguments of queue.start_run besides the version and the inputs."""
        return {"limits": self.limits.plain() if self.limits else None,
                "range_": self.range.plain() if self.range else None, "take": self.take,
                "pick": list(self.pick) if self.pick else None, "ai": self.ai.model_dump() if self.ai else None,
                "max_attempts": self.max_attempts, "wait": self.wait}

    def plain_inputs(self) -> list[dict[str, Any]]:
        return [i.model_dump() for i in self.inputs]


class RunStart(_RunWith):
    """▶ รัน (the owner): the version published, or a saved flow by name (published first). Exactly one of the two.
    workers = only these machines · box_workers = box → its machines · inbox = also what waits in the inboxes."""
    version_id: Text | None = None
    flow: Text | None = None
    workers: Machines | None = None
    box_workers: dict[Text, Machines] | None = None
    inbox: bool = False
    lease_seconds: Annotated[int, Field(ge=1, le=86_400)] | None = None

    @model_validator(mode="after")
    def _version(self):
        one_of(self, "version_id", "flow", say="บอกผังที่จะรัน: version_id หรือ flow อย่างใดอย่างหนึ่ง")
        return self


class TeamRunStart(_RunWith):
    """▶ รัน from the team web: every job goes to the member's own machine, so no machines to pick, no inboxes."""
    version_id: Text


class TeamRunOn(TeamRunStart):
    """🛡 ▶ รัน of a แอดมิน on the machines picked (the Server's too): workers = the run's machines, said every time
    (a run without it is TeamRunStart, on their own machine) · box_workers = box → its machines, as the owner's."""
    workers: Machines
    box_workers: dict[Text, Machines] | None = None

    def machines(self) -> tuple[list[str], dict[str, list[str]] | None]:
        return list(self.workers), {k: list(v) for k, v in self.box_workers.items()} if self.box_workers else None


class RunBox(Strict):
    """"▶" on a box: that box alone, with what waits for it."""
    version_id: Text
    box: Text


class TeamRunRelease(Strict):
    """"ปล่อยออก" on a 📥 กล่องเก็บของ: what is kept there goes along its pipe through the rest of the flow."""
    version_id: Text
    gate: Text
    ai: AiPick | None = None


class RunRelease(TeamRunRelease):
    workers: Machines | None = None


class TeamRunGroup(Strict):
    """"หลายโรงงาน / ทุกโรงงาน": a run in this factory and in each of these, as a group. take "all" = each also works
    on what waits in it. A group run has no range and no pick (each factory runs whole)."""
    version_id: Text
    factories: Annotated[list[Text], Field(min_length=1, max_length=50)]
    inputs: Annotated[list[RunInput], Field(max_length=100_000)] = []
    limits: RunLimits | None = None
    take: Literal["all"] | None = None
    ai: AiPick | None = None
    max_attempts: Annotated[int, Field(ge=1, le=20)] | None = None

    @model_validator(mode="after")
    def _no_box_rows(self):
        if self.limits is not None and self.limits.boxes:
            # a box id belongs to one factory: the rows of the boxes are for a run of one factory
            raise ValueError("เพดานรายกล่องใช้ได้กับการรันโรงงานเดียว · รันหลายโรงงานตั้งได้แค่แถวทั้งรอบ")
        return self

    def opts(self) -> dict[str, Any]:
        """What factories.start_group takes (workers and box_workers added for the owner)."""
        return {"inputs": [i.model_dump() for i in self.inputs], "limits": self.limits.plain() if self.limits else None,
                "max_attempts": self.max_attempts, "take": self.take == "all", "ai": self.ai.model_dump() if self.ai else None,
                "workers": None, "box_workers": None}


class RunGroup(TeamRunGroup):
    workers: Machines | None = None
    box_workers: dict[Text, Machines] | None = None

    def opts(self) -> dict[str, Any]:
        return {**super().opts(), "workers": list(self.workers) if self.workers else None,
                "box_workers": {k: list(v) for k, v in self.box_workers.items()} if self.box_workers else None}


class TeamRunGroupOn(RunGroup):
    """🛡 several factories, a แอดมิน's run on the machines picked: workers said every time (as TeamRunOn)."""
    workers: Machines


# ---------------------------------------------------------------- 🗂 flows, projects, editing together, the team's
# shelf, Notes, run settings (phase 7 item 134)
# Read by hand before: an empty body to /delete was the REAL delete (and to /restore the real restore), a shelf sync
# with no `have` wiped the member's whole shelf, the text "false" opened a flow to the team. Now each is said out loud.

Sha = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
"""A stored file's sha256."""
Note = Annotated[str, StringConstraints(max_length=1_000_000)]
"""A Note's text (notes.py refuses one over its own limit with its own message)."""


class FlowDoc(BaseModel):
    """A flow document (ผัง.anvil.json): the whole body of PUT /api/flows/{name} and POST /api/compile.

    The ONE model that keeps keys it does not list (extra="allow"): a flow carries more than these (anvil_project,
    a bundle's own keys …) and its own shape, box by box, is checked by compile.compile_flow, which reports it to
    the screen as issues. Here only "is this a flow at all": schema, and nodes / edges as lists of objects."""
    model_config = ConfigDict(extra="allow", strict=True, frozen=True)
    schema_: Literal["anvil-flow/1"] = Field(alias="schema")
    name: str | None = None
    nodes: Annotated[list[dict[str, Any]], Field(max_length=20_000)]
    edges: Annotated[list[dict[str, Any]], Field(max_length=100_000)]

    def doc(self) -> dict[str, Any]:
        """The flow as it was sent (keys left out stay out)."""
        return self.model_dump(by_alias=True, exclude_unset=True)


class ProjectCreate(Strict):
    """+ สร้างโปรเจกต์: <root>/<name>, empty or a copy of copy_from. root left out = this machine's projects folder."""
    name: Text
    root: Text | None = None
    copy_from: Text | None = None


class ProjectPath(Strict):
    """A folder to look at before opening it (writes nothing)."""
    path: Text


class ProjectOpen(Strict):
    """Put a folder on this machine's list: open (no other project of that name), replace (this folder takes the
    other one's place) or new (a project of its own, new_name, with its own run history)."""
    path: Text
    mode: Literal["open", "replace", "new"] = "open"
    new_name: Text | None = None

    @model_validator(mode="after")
    def _new(self):
        if (self.mode == "new") != (self.new_name is not None):
            raise ValueError("ชื่อใหม่ (new_name) ใช้กับการเปิดเป็นโปรเจกต์ใหม่ (mode: new) เท่านั้น และต้องมีเมื่อเปิดแบบนั้น")
        return self


class ProjectPanel(Strict):
    """A control panel's autosave into the folder: panel = its two files, or null = the box has no panel now.
    Required: a panel left out was taken as "remove the panel"."""
    box: Text
    panel: dict[str, Any] | None


class EditRestore(Strict):
    """ย้อนผังไปจุดนี้: dry true = only what would change, false = go back. Required: an empty body went back."""
    dry: bool


class SlotSave(Strict):
    """💾 บันทึกลงช่อง: an optional label for the slot."""
    label: Short = ""


class ImportAdd(Strict):
    """A record of work brought in from the team web: its backup (a stored .anvil file) to go back to."""
    backup: Sha
    received: Sha | None = None
    kind: Literal["import", "undo"] = "import"
    by: Annotated[str, StringConstraints(max_length=80)] = ""
    note: Annotated[str, StringConstraints(max_length=4000)] = ""
    made_at: Annotated[str, StringConstraints(min_length=1, max_length=40)] | None = None
    changes: Annotated[list[Annotated[str, StringConstraints(max_length=300)]], Field(max_length=500)] = []


class ProjectRename(Strict):
    """✏️ เปลี่ยนชื่อ: folder true = the folder is renamed too, false = the name only. Required: the text "false" was true."""
    new_name: Text
    folder: bool


class TeamFlowRename(Strict):
    """✏️ from the team web: the name only (the folder on the owner's machine keeps its name)."""
    new_name: Text


class ProjectDelete(Strict):
    """🗑 ลบโรงงาน: dry true = only what it would take away, false = delete. Required: an empty body deleted."""
    dry: bool


class ProjectTeam(Strict):
    """เปิดผังนี้ให้ทีม (true) or close it (false)."""
    open: bool


class FactorySwitch(Strict):
    """⏸ / ▶ เปิดปิดโรงงาน (phase 7 item 251): on true = it works again, false = switched off (no run of it starts,
    its jobs are not taken, the Server does not look at it). Required, and only true or false: the text "false"
    is refused, never read as on."""
    on: bool


class FactoriesSwitch(Strict):
    """⏸ / ▶ many factories at once (item 251, owner 2 Dec 2026: "ปิดโรงงานทุกโรงงานทีเดียวได้ หรือปิดเฉพาะหมวดๆ"):
    names = these factories (a หมวด is its names, sent by the screen), all = true = every factory the page lists.
    Exactly one of the two: names left out never means all."""
    on: bool
    names: Annotated[list[Text], Field(min_length=1, max_length=MAX_IDS)] | None = None
    all: Literal[True] | None = None

    @model_validator(mode="after")
    def _one(self):
        one_of(self, "names", "all", say="บอกโรงงานที่จะเปิดปิด (names) หรือบอกว่าทุกโรงงาน (all: true) อย่างใดอย่างหนึ่ง")
        return self


NO_GROUP ="ไม่มีกลุ่ม"
"""Where the left tab lists a project in no group: not a name a group may take."""


class ProjectGroup(Strict):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    projects: Annotated[list[Text], Field(max_length=MAX_IDS)]
    """its projects, top first; [] = an empty group (kept until the owner deletes it)"""


class ProjectGroups(Strict):
    """🗂 จัดกลุ่มโปรเจกต์ (phase 7 item 164): the whole layout at once, groups top first. A project in no group is
    listed under "ไม่มีกลุ่ม"; groups [] = no groups at all. Required: an empty body would have wiped every group."""
    groups: Annotated[list[ProjectGroup], Field(max_length=500)]

    @model_validator(mode="after")
    def _once(self):
        names = [g.name.casefold() for g in self.groups]
        if NO_GROUP.casefold() in names:
            raise ValueError(f'ตั้งชื่อกลุ่มว่า "{NO_GROUP}" ไม่ได้ ชื่อนี้ใช้กับโปรเจกต์ที่ยังไม่อยู่ในกลุ่มไหน')
        twice = sorted({g.name for g in self.groups if names.count(g.name.casefold()) > 1})
        if twice:
            raise ValueError(f"มีกลุ่มชื่อซ้ำกัน: {', '.join(twice)}")
        seen: set[str] = set()
        for p in (p for g in self.groups for p in g.projects):
            if p in seen:
                raise ValueError(f"โปรเจกต์ {p} อยู่ได้กลุ่มเดียว")
            seen.add(p)
        return self


class TeamFlowCreate(Strict):
    """+ โรงงานใหม่ from the team web: empty, or a copy of a flow opened to the team."""
    name: Text
    copy_from: Text | None = None


LiveKey = Annotated[str, StringConstraints(max_length=200)]
MAX_LIVE_OPS = 500  # the editor (live.ts) sends at most this many changes in one sync, the rest the next second


class TeamLiveSync(Strict):
    """One sync of a page editing a flow together (live.py): who it is (cid), what it has seen (epoch + since, both
    or neither), its changes (ops), its selection, the locks it wants now (want = [] lets go of every lock)."""
    cid: Annotated[str, StringConstraints(min_length=1, max_length=40)]
    epoch: Text | None = None
    since: Annotated[int, Field(ge=0)] | None = None
    ops: Annotated[list[dict[str, Any]], Field(max_length=MAX_LIVE_OPS)]
    selected: Annotated[list[LiveKey], Field(max_length=MAX_IDS)]
    want: Annotated[list[LiveKey], Field(max_length=MAX_IDS)]

    @model_validator(mode="after")
    def _seen(self):
        if (self.epoch is None) != (self.since is None):
            raise ValueError("บอกสิ่งที่หน้านี้เห็นแล้วทั้งสองค่า (epoch และ since) หรือไม่บอกทั้งคู่")
        return self


class LiveSync(TeamLiveSync):
    """The owner's sync: also "ขอแก้แทน" (takeover = the lock to take from whoever holds it)."""
    takeover: Text | None = None


class LiveKick(Strict):
    """🚪 Send one open page out of a flow for a while (live.kick; owner only): its cid as the room lists it (people),
    and for how many minutes it may not come back (no default: the caller says)."""
    cid: Annotated[str, StringConstraints(min_length=1, max_length=40)]
    minutes: Annotated[int, Field(ge=1, le=30)]


# ---- 🧰 the AI tool (phase 7 item 189 · toolchange.py) · Sha is the one above

TOOL_TEXT_MAX = 20_000  # one sentence or paragraph of AGENTS.md changed at a time, not the whole file


class ToolJoin(Strict):
    """The AI tool trades its one-time ticket (in the zip) for its key."""
    ticket: Annotated[str, StringConstraints(min_length=10, max_length=100)]


class ToolTicketDrop(Strict):
    """The installer takes back the unused ticket of the kit it ran (it kept this machine's key)."""
    ticket: Annotated[str, StringConstraints(min_length=10, max_length=100)]


class ToolKit(Strict):
    """"โหลดชุดเครื่องมือ AI" (item 189 step 5): the address the web reached this Server at, and whether the tool
    finds the Server through the Google Sheet when that address stops answering (as MemberInstaller; one zip for
    Windows and Mac)."""
    server: Annotated[str, StringConstraints(max_length=2000)]
    sheet: bool


class ToolBase(Strict):
    """What the tool read of one box (read_box's "base"): the box, and its library Agent (null = it has none).
    Both are said: a box whose Agent changed in the library since is refused like a box changed in the room."""
    node: Sha
    agent: Sha | None


class ToolEditText(Strict):
    """In the box's AGENTS.md: these words (found exactly once) become those.
    agent, only for a box whose library Agent other boxes use too (item 189 step 2ข): "this_box" = the box gets a
    copy of the Agent of its own and the copy is changed (the Agent and the other boxes stay) · "all_boxes" = the
    Agent itself is changed, every box using it with it. Not said for a shared Agent, or said for one only this box
    uses = refused: one way, never guessed."""
    do: Literal["edit_text"]
    box: Text
    old: Annotated[str, StringConstraints(min_length=1, max_length=TOOL_TEXT_MAX)]
    new: Annotated[str, StringConstraints(max_length=TOOL_TEXT_MAX)]
    agent: Literal["this_box", "all_boxes"] | None = None

    @model_validator(mode="after")
    def _differs(self):
        if self.old == self.new:
            raise ValueError("คำเดิม (old) กับคำใหม่ (new) เหมือนกัน ไม่มีอะไรให้เปลี่ยน")
        return self


# ---- the box's files (item 189 step 2ค; plan: data/เครื่องมือAIทีม/แผนขั้น2.md "2ค", checked by Codex)
TOOL_MD_MAX = 200_000  # a whole AGENTS.md (pull_box / push_box): compile warns from 60 000 (AGENTS_MD_LONG)
FileName = Annotated[str, StringConstraints(min_length=1, max_length=200)]  # as it is: compile checks it (never stripped)


class ToolFile(Strict):
    """One file of a box: its name in the box and its content's sha256 (stored before: PUT /api/team/tool/blobs)."""
    name: FileName
    sha256: Sha


class ToolFiles(Strict):
    """The places of a box's files this change sets, each WHOLE (not only what changed): a place not said stays as it
    is · examples / scripts: [] = every file of it goes · form_schema / form_rules / check: the same file (its name)
    with a new content only (the screen adds or takes them off). A PDF's text is read by the Server, as the screen's
    is (/api/examples/pdf-text); the packages scripts import too (/api/scripts/packages)."""
    examples: Annotated[list[ToolFile], Field(max_length=50)] | None = None
    scripts: Annotated[list[ToolFile], Field(max_length=50)] | None = None
    form_schema: ToolFile | None = None
    form_rules: ToolFile | None = None
    check: ToolFile | None = None

    @model_validator(mode="after")
    def _said(self):
        nulls = [k for k in self.model_fields_set if getattr(self, k) is None]
        if nulls:
            raise ValueError(f"{', '.join(sorted(nulls))}: ไม่แตะก็ไม่ต้องใส่ (null ไม่ได้แปลว่าลบ · ลบทั้งหมวดใส่ [])")
        if not self.model_fields_set:
            raise ValueError("files ต้องบอกอย่างน้อยหนึ่งหมวด (examples, scripts, form_schema, form_rules, check)")
        return self


class ToolSetFiles(Strict):
    """The box's files as the member's folder has them (pull_box → edit → push_box): agents_md = the whole AGENTS.md,
    files = the places that change. agent: as ToolEditText's (a shared library Agent says which)."""
    do: Literal["set_files"]
    box: Text
    agents_md: Annotated[str, StringConstraints(min_length=1, max_length=TOOL_MD_MAX)] | None = None
    files: ToolFiles | None = None
    agent: Literal["this_box", "all_boxes"] | None = None

    @model_validator(mode="after")
    def _something(self):
        if self.agents_md is None and self.files is None:
            raise ValueError("set_files ต้องบอก agents_md หรือ files อย่างน้อยหนึ่งอย่าง")
        return self


# ---- boxes and pipes (item 189 step 3; plan: data/เครื่องมือAIทีม/แผนขั้น3.md, checked by Codex)
ToolKey = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,19}$")]  # a new box's name within one request
PortName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
# the gates the tool may add: not a clock (it starts runs by itself), not "not" (it cannot run)
TOOL_GATES = ("receive", "send", "or", "xor", "and", "filter", "memory", "claim", "store", "delay", "timeout", "buffer", "valve")
TOOL_ADD_MAX, TOOL_REMOVE_MAX, TOOL_PIPES_MAX = 10, 5, 60  # pipes 30 → 60 (item 228: the judges of เฝ้า 4 in one request)
TOOL_CHANGES_MAX = 120  # 50 → 120 (item 228, the same)


class ToolAddBox(Strict):
    """A new AI box (agents_md = its AGENTS.md) or an empty one (agents_md null). group = the group it goes in, or
    null = the top of the flow (said, never guessed). The Server gives it its id and its place; the changes after it
    in the same request name it by key."""
    do: Literal["add_box"]
    key: ToolKey
    label: Text
    group: Text | None
    inputs: Annotated[list[PortName], Field(max_length=10)]
    outputs: Annotated[list[PortName], Field(max_length=10)]
    agents_md: Annotated[str, StringConstraints(min_length=1, max_length=TOOL_TEXT_MAX)] | None


class ToolAddGate(Strict):
    """A new gate; its ports are its kind's. config = its settings, checked as the screen's are (ตรวจผัง); a receive
    gate not told autostart does not start runs by itself."""
    do: Literal["add_gate"]
    key: ToolKey
    gate: Literal[TOOL_GATES]  # type: ignore[valid-type]
    label: Text
    group: Text | None
    config: Annotated[dict[str, Any], Field(max_length=20)] = {}


class ToolRemoveBox(Strict):
    """A box or a gate goes, with its pipes (its base must be in base: what was not read is not removed). Its library
    Agent stays in the library."""
    do: Literal["remove_box"]
    box: Text


class ToolAddPort(Strict):
    do: Literal["add_port"]
    box: Text
    side: Literal["in", "out"]
    name: PortName


class ToolEnd(Strict):
    """One end of a pipe: a box or gate (its id, or the key of one added in this request) and its port (its name,
    found once on that side, or its id)."""
    box: Text
    port: PortName


class ToolConnect(Strict):
    """One pipe from a way out to a way in; through the frames of groups the Server adds only the ports missing."""
    do: Literal["connect"]
    from_: ToolEnd = Field(alias="from")
    to: ToolEnd
    max_hops: Annotated[int, Field(ge=1, le=1000)] | None = None


class ToolDisconnect(Strict):
    """That one pipe goes (its pieces inside groups too); what another pipe still uses stays."""
    do: Literal["disconnect"]
    from_: ToolEnd = Field(alias="from")
    to: ToolEnd


# ---- the layout of a flow (phase 7 item 228; plan: data/เครื่องมือAIทีม/แผนขั้น6.md): groups, moving into them,
# names, ports, places · owner 30 Nov 2026, after the judges of เฝ้า 4 went in with everybody sent out: a change of
# that size goes in as one, through the same checks, nobody sent out
Coord = Annotated[int, Field(ge=-200_000, le=200_000)]
Size = Annotated[int, Field(ge=40, le=200_000)]
Detail = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]
TOOL_PLACE_MAX = 300


def _both_or_neither(m: Any) -> Any:
    if (m.x is None) != (m.y is None):
        raise ValueError("ใส่ x กับ y คู่กัน หรือไม่ใส่ทั้งคู่ (ไม่ใส่ = Server วางให้ใต้ของที่มีอยู่)")
    return m


class ToolAddGroup(Strict):
    """A new group. group = the group it goes in, or null = the top of the flow (said, never guessed). x, y = where
    in it (both or neither: neither = below what is there) · w, h its size. Its ports come with the pipes through it
    (connect), or add_port names one. The changes after it name it by key."""
    do: Literal["add_group"]
    key: ToolKey
    label: Text
    detail: Detail = ""
    group: Text | None
    x: Coord | None = None
    y: Coord | None = None
    w: Size = 420
    h: Size = 260

    @model_validator(mode="after")
    def _xy(self):
        return _both_or_neither(self)


class ToolMoveInto(Strict):
    """A box, gate or group goes into another group (null = the top of the flow). Every pipe of it still goes where
    it went: the pieces through the frames of groups are laid again. x, y as add_group's."""
    do: Literal["move_into"]
    box: Text
    group: Text | None
    x: Coord | None = None
    y: Coord | None = None

    @model_validator(mode="after")
    def _xy(self):
        return _both_or_neither(self)


class ToolRename(Strict):
    """The name and / or the detail of a box, gate or group ("" = no detail)."""
    do: Literal["rename"]
    box: Text
    label: Text | None = None
    detail: Detail | None = None

    @model_validator(mode="after")
    def _something(self):
        if self.label is None and self.detail is None:
            raise ValueError("rename ต้องบอก label หรือ detail อย่างน้อยหนึ่งอย่าง")
        return self


class ToolRenamePort(Strict):
    """A port of a box or a group gets another name (its id, and so its pipes, stay)."""
    do: Literal["rename_port"]
    box: Text
    side: Literal["in", "out"]
    port: PortName
    name: PortName


class ToolRemovePort(Strict):
    """A port with no pipe at it goes (disconnect its pipes first, in the same request)."""
    do: Literal["remove_port"]
    box: Text
    side: Literal["in", "out"]
    port: PortName


class ToolSetFailPort(Strict):
    """The way out a box's work goes when it fails (พักงาน): one of its outputs, or null = none (said)."""
    do: Literal["set_fail_port"]
    box: Text
    port: PortName | None


class ToolPlaceItem(Strict):
    """Where one box, gate, group or sticker sits in its group; w, h only for a group or a sticker."""
    box: Text
    x: Coord
    y: Coord
    w: Size | None = None
    h: Size | None = None


class ToolPlace(Strict):
    """Places only: who drags it later wins (as on the screen)."""
    do: Literal["place"]
    items: Annotated[list[ToolPlaceItem], Field(min_length=1, max_length=TOOL_PLACE_MAX)]


ToolChange = Annotated[ToolEditText | ToolSetFiles | ToolAddBox | ToolAddGate | ToolRemoveBox | ToolAddPort | ToolConnect | ToolDisconnect
                       | ToolAddGroup | ToolMoveInto | ToolRename | ToolRenamePort | ToolRemovePort | ToolSetFailPort | ToolPlace,
                       Field(discriminator="do")]


class ToolChangesTry(Strict):
    """ลอง: what these changes would do. Nothing is written: not the room, not the library, not the history.
    base = what was read of every box whose words or files change or that is removed (and of no other)."""
    base: Annotated[dict[Text, ToolBase], Field(max_length=50)]
    changes: Annotated[list[ToolChange], Field(min_length=1, max_length=TOOL_CHANGES_MAX)]

    @model_validator(mode="after")
    def _few(self):
        n = lambda *k: sum(1 for c in self.changes if c.do in k)  # noqa: E731
        if n("add_box", "add_gate") > TOOL_ADD_MAX:
            raise ValueError(f"เพิ่มกล่อง/เกตได้ครั้งละไม่เกิน {TOOL_ADD_MAX}")
        if n("remove_box") > TOOL_REMOVE_MAX:
            raise ValueError(f"ลบกล่องได้ครั้งละไม่เกิน {TOOL_REMOVE_MAX}")
        if n("connect", "disconnect") > TOOL_PIPES_MAX:
            raise ValueError(f"ต่อ/ถอดท่อได้ครั้งละไม่เกิน {TOOL_PIPES_MAX} เส้น")
        if n("add_group") > TOOL_ADD_MAX:
            raise ValueError(f"เพิ่มกรุ๊ปได้ครั้งละไม่เกิน {TOOL_ADD_MAX}")
        keys = [c.key for c in self.changes if c.do in ("add_box", "add_gate", "add_group")]
        if len(keys) != len(set(keys)):
            raise ValueError("key ของกล่องใหม่ซ้ำกันในชุดเดียว")
        return self


class ToolChanges(ToolChangesTry):
    """ส่งจริง: the same changes, all of them or none.
    request_id = the tool's own id of this request: sent again (the answer was lost on the way), it is done once.
    scope = what ลอง said it touches (its "scope"): anything else touched by now and nothing is done.
    rollback = boxes this change puts an older version back on, on purpose (why says why); none = an older version
    is refused."""
    request_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{8,64}$")]
    why: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]
    scope: Sha
    rollback: Annotated[list[Text], Field(max_length=50)] = []


class FlowOpenHave(Strict):
    """What the browser already holds of a flow: its stored files, and each library Agent's digest from last time."""
    blobs: Annotated[list[Sha], Field(max_length=20_000)]
    agents: Annotated[dict[Text, Text], Field(max_length=MAX_IDS)]


class BlobsMissing(Strict):
    """Which of these stored files the owner's machine does not have yet."""
    shas: Annotated[list[Sha], Field(min_length=1, max_length=5000)]


class UnusedFilesDelete(Strict):
    """🧹 Delete the stored files nothing names and nobody used for 7 days (phase 7 item 166; GET /api/files/unused
    counts them first). Every one of them, said out loud: {"all": true}. No list of files: which ones they are is
    worked out again at the moment of deleting, and a file used since then stays."""
    all: Literal[True]


class PublishAgent(Strict):
    """An Agent a member's flow carries (share/state.ts ShareAgent): its work goes into the boxes that hold it."""
    id: Text
    name: Annotated[str, StringConstraints(max_length=200)]
    category: Annotated[str, StringConstraints(max_length=200)]
    total: Annotated[int, Field(ge=0, le=100_000)]
    def_: dict[str, Any] = Field(alias="def")


class TeamPublish(Strict):
    """The flow as the member drew it in the team web: a version to run, its boxes' Agents from the factory library
    (phase 7 item 221). agents: what a team web from before item 221 still sends, the copies its browser keeps.
    Not used to run (they were the bug), only to tell that page which Agents it holds old. Kept just until the
    new team web is on Cloudflare, then taken out (left out here = the new web)."""
    flow: FlowDoc
    agents: Annotated[list[PublishAgent], Field(max_length=MAX_IDS)] | None = None


class NoteCreate(Strict):
    """+ Note: its name and text (notes.py tidies the name and refuses an empty one or a text over its limit)."""
    name: Annotated[str, StringConstraints(max_length=1000)]
    text: Note


class NoteSave(Strict):
    """Save a Note: its new name, its new text, or both (left out = stays as it is)."""
    name: Annotated[str, StringConstraints(max_length=1000)] | None = None
    text: Note | None = None

    @model_validator(mode="after")
    def _some(self):
        if self.name is None and self.text is None:
            raise ValueError("บอกชื่อ (name) หรือข้อความ (text) ของ Note ที่จะบันทึก")
        return self


class NoteHistClear(Strict):
    """🗑 ลบประวัติ Note: every older version of one Note, for good (the Note itself stays). all is said."""
    all: Literal[True]


class RunPresetSave(Strict):
    """แบบการรัน: its name and the run settings it keeps (new, or saved over one)."""
    name: Text
    settings: dict[str, Any]


# ---------------------------------------------------------------- 〰 the pipes as laid (phase 7 item 165)

Points = Annotated[list[float], Field(max_length=2000)]
"""x, y, x, y … on the canvas"""
Part = Annotated[str, StringConstraints(max_length=4000)]
"""what else a pipe or a box is laid from (its ends, its ports …), as the screen writes it; may be empty"""


class LaidNode(Strict):
    """A box or group as the pipes were laid around it: its id, what it is (s) and where (n: x, y, w, h, ports)."""
    id: Text
    s: Part
    n: Points


class LaidPipe(Strict):
    """One pipe: its id, what it is (s), and its route (pts, hops), or pts null when no right-angled way was found."""
    id: Text
    s: Part
    pts: Points | None
    hops: Points


class RoutesSave(Strict):
    """เส้นท่อ.json: every pipe of the flow as the screen last laid it, and the boxes it was laid around. Only kept to
    draw them at once the next time (it never changes the flow or a run). laying = how the screen lays pipes: one
    laid another way is not used."""
    laying: Annotated[int, Field(ge=1)]
    nodes: Annotated[list[LaidNode], Field(max_length=20_000)]
    pipes: Annotated[list[LaidPipe], Field(max_length=100_000)]


# ---------------------------------------------------------------- 🤖 the Agent library, 🎛 control panels, publishing,
# 🛢 memory, inbox import, clocks (phase 7 item 135)
# Read by hand before: {"all": "false"} emptied a memory bucket, {"force": "false"} started a paid AI run on a panel
# that needed none, {"active": "false"} turned the clocks ON, a mistyped level became "กลาง", requires sent as one
# text became its letters, an Agent's category was cut at 80 without a word, more than 5000 pieces were cut silently.

class FileRef(Strict):
    """A file already stored on the Server (PUT /api/blobs/{sha256}): its sha256 and size (and its name, if it has one)."""
    sha256: Sha
    size: Annotated[int, Field(ge=0)]
    name: Annotated[str, StringConstraints(max_length=1000)] | None = None


AgentName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
AgentCategory = Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)]
AgentTotal = Annotated[int, Field(ge=1, le=1000)]  # = agents.MAX_TOTAL
AgentId = Annotated[str, StringConstraints(pattern=r"^ag_[0-9A-Za-z]{6,40}$")]


class AgentFull(Strict):
    """POST /api/flows/<name>/agents/full (phase 7 item 178): these Agents with all their settings. The list says which ones,
    at least one and at most 1000 a call: never "every Agent" (the 21.6 MB that made the page slow)."""
    ids: Annotated[list[AgentId], Field(min_length=1, max_length=1000)]


class AgentCreate(Strict):
    """+ Agent in the library: id only when an old box (or a flow from elsewhere) brings the id its boxes point to.
    def is the Agent's settings as the box holds them; agents.py checks its kind and size."""
    id: AgentId | None = None
    name: AgentName
    category: AgentCategory = ""
    total: AgentTotal = 1
    def_: dict[str, Any] = Field(alias="def")


class AgentPick(Strict):
    """ลบ in the factory's library (phase 7 item 203): which Agents, always said one by one (at least one, at most
    1000). There is no "every Agent": "เลือกทุกตัวที่ว่างในผลค้นหา" on the screen sends the ids it ticked."""
    ids: Annotated[list[AgentId], Field(min_length=1, max_length=1000)]


class AgentRestore(Strict):
    """เลิกทำ one ลบ: the key that ลบ gave back (undo)."""
    undo: Annotated[str, StringConstraints(pattern=r"^un_[0-9a-f]{20}$")]


class AgentTake(Strict):
    """คัดลอกมาโรงงานนี้: these Agents of another factory (from = its name) become copies of this factory's own."""
    from_: Text = Field(alias="from")
    ids: Annotated[list[AgentId], Field(min_length=1, max_length=1000)]


class AgentRegroup(Strict):
    """ย้ายหมวด: these Agents into this group ("" = no group)."""
    ids: Annotated[list[AgentId], Field(min_length=1, max_length=1000)]
    category: AgentCategory


class AgentSearch(StrictQuery):
    """🔎 ค้นหาข้ามโรงงาน: the words (none = every Agent, up to agents.SEARCH_MAX) · skip = the factory open on the
    screen (its own Agents are the other tab)."""
    q: Annotated[str, StringConstraints(max_length=200)] = ""
    skip: Annotated[str, StringConstraints(max_length=200)] = ""


class AgentUpdate(Strict):
    """Change an Agent: only the fields sent change (left out = stays). null is refused: it is not "leave it".
    A new name or def says which version it was made from: base = the rev the Agent had when read (agents/full),
    so a change made from an older one is refused instead of written over a newer one (phase 7 item 189 step 2ก)."""
    name: AgentName | None = None
    category: AgentCategory | None = None
    total: AgentTotal | None = None
    def_: dict[str, Any] | None = Field(default=None, alias="def")
    base: Sha | None = None

    @model_validator(mode="after")
    def _some(self):
        if not self.model_fields_set - {"base"}:
            raise ValueError("บอกสิ่งที่จะเปลี่ยนของ Agent (name, category, total หรือ def)")
        if any(getattr(self, n) is None for n in self.model_fields_set):
            raise ValueError("ช่องที่ไม่เปลี่ยนให้ไม่ต้องส่งมา (ส่ง null ไม่ได้)")
        if self.model_fields_set & {"name", "def_"} and "base" not in self.model_fields_set:
            raise ValueError("แก้ชื่อหรือค่าของ Agent ต้องบอก base (รุ่นที่อ่านมา: rev จาก agents/full) มาด้วย")
        return self


PanelLevel = Literal[tuple(PANEL_LEVELS)]  # type: ignore[valid-type]  # น้อย · กลาง · มาก (panel.LEVELS)


class PanelBox(Strict):
    """The box a panel job works for: its name, its settings (the Agent, with its AGENTS.md and AI tool), its machine
    tags. requires is a list: one text was taken letter by letter."""
    label: Short = ""
    executor: dict[str, Any]
    requires: Annotated[list[Text], Field(max_length=100)] = []


class _AiChoice(Strict):
    """The model / effort picked in the dialog. Left out = the box's own setting · sent "" = no model named, which is
    Luna high (queue.with_default, phase 7 item 182; it was the machine's own default) · sent = that one. null is
    refused (it said neither)."""
    model: Short | None = None
    effort: Short | None = None

    @model_validator(mode="after")
    def _no_null(self):
        if any(getattr(self, n) is None for n in ("model", "effort") if n in self.model_fields_set):
            raise ValueError("model / effort: ส่งชื่อ (\"\" = Luna · ลึก) หรือไม่ส่งเลย (= ของกล่อง) ห้ามส่ง null")
        return self

    def ai(self, ex: dict[str, Any]) -> tuple[Any, Any]:
        """(model, effort) the job runs with: the pick when sent, else the box's own."""
        return (self.model if "model" in self.model_fields_set else ex.get("model"),
                self.effort if "effort" in self.model_fields_set else ex.get("effort"))


class PanelControlSeen(Strict):
    """A control the panel has already (the analysis is told, so it does not make it again)."""
    id: Annotated[str, StringConstraints(max_length=200)]
    name: Annotated[str, StringConstraints(max_length=1000)]
    type: Annotated[str, StringConstraints(max_length=40)]


class PanelAnalyze(_AiChoice):
    """"ให้ AI วิเคราะห์": the box, how many controls (level, a mistyped one was taken as "กลาง"), what it has now."""
    box: PanelBox
    level: PanelLevel
    existing: Annotated[list[PanelControlSeen], Field(max_length=50_000)] = []


class PanelHealth(Strict):
    """"ปรับปรุงแผง", before any AI: the panel document (anvil-panel/1) to look at; panel.py checks its shape."""
    controls: dict[str, Any]


class PanelImprove(_AiChoice):
    """"ปรับปรุงแผง": the box and its panel now. force true = even a panel that scores 100 (a paid AI run); the text
    "false" was taken as true."""
    box: PanelBox
    controls: dict[str, Any]
    force: bool = False


class PanelFake(Strict):
    """A fake panel of count controls, for measuring the panel screen's speed."""
    count: Annotated[int, Field(ge=1, le=MAX_CONTROLS)]


class PanelMainSet(Strict):
    """The Main group's controls file (a stored anvil-panel/1): every Agent's panel changes with it."""
    controls: FileRef


class PanelBuild(Strict):
    """"AGENTS.md ที่ใช้จริง": the original, the controls file, and the values (a stored file, or values_doc not saved
    yet: exactly one). with_text false = only the problems and sizes (the preview pane is closed). Required both ways."""
    agents_md: Annotated[str, StringConstraints(max_length=10_000_000)]
    controls: FileRef
    values: FileRef | None = None
    values_doc: dict[str, Any] | None = None
    with_text: bool

    @model_validator(mode="after")
    def _one(self):
        one_of(self, "values", "values_doc", say="บอกค่าของแผง: ไฟล์ค่า (values) หรือค่าที่ยังไม่บันทึก (values_doc) อย่างใดอย่างหนึ่ง")
        return self


class MemoryCreate(Strict):
    """+ ถังจำ: its name (memory.py checks it)."""
    name: Text


class MemoryDelete(Pick):
    """Take entries out of a 🛢 bucket: these ids, or all: true = empty it. The text "false" emptied it."""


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


class ScheduleSet(Strict):
    """⏰ เปิด (true, with the flow as drawn, else the saved one) or ปิด (false) the clock gates of a factory."""
    active: bool
    flow: FlowDoc | None = None

    @model_validator(mode="after")
    def _flow(self):
        if self.flow is not None and not self.active:
            raise ValueError("ส่งผัง (flow) มาได้เฉพาะตอนเปิดนาฬิกา (active: true)")
        return self


class ClockFire(Strict):
    """"ทดสอบเดี๋ยวนี้" on a clock gate: the version (version_id), or a factory by name (flow, published first: as drawn
    with flow_doc, else as saved). Exactly one way: a flow_doc with no name was published under ""."""
    gate: Text
    version_id: Text | None = None
    flow: Text | None = None
    flow_doc: FlowDoc | None = None

    @model_validator(mode="after")
    def _one(self):
        if self.flow_doc is not None and self.flow is None:
            raise ValueError("ผังที่วาด (flow_doc) ต้องมากับชื่อโรงงาน (flow)")
        one_of(self, "version_id", "flow", say="บอกผังของนาฬิกา: version_id หรือ flow อย่างใดอย่างหนึ่ง")
        return self


# ---------------------------------------------------------------- 🖥 the machines at work, 👥 joining, 💬 comment
# requests, 📄 documents, the small tools (phase 7 item 136)
# Read by hand before: a fail with no "retryable" (or the text "false") was tried again, a complete with no outputs
# finished the job empty and its pieces vanished, a mistyped os gave a Windows installer, {"open": "false"} opened the
# way in from other houses, {"action": "slots"} STOPPED this machine's worker and forgot it was wanted, tags sent as one
# text became its letters, a script that was not an object gave a 500.
#
# The machine protocol (register · claim · heartbeat · complete · fail · docs · comments) is what worker.py sends, and a
# team member's machine may run an older worker.py: every key any worker version sent stays accepted, a key added later
# is optional. What a box or a desk file wrote (outputs, notes, read_check, a file's must_ask …) stays free-form here:
# queue.py and comments.py check it and say what is wrong in the job's own result, where refusing the whole call would
# fail the job (and a refused heartbeat would let its lease run out).

Tag = Annotated[str, StringConstraints(min_length=1, max_length=100)]
Tags = Annotated[list[Tag], Field(max_length=200)]
"""What a machine has (codex, claude, gpu …): a list; one text was taken letter by letter."""
Token = Annotated[str, StringConstraints(min_length=1, max_length=200)]
"""A job's lease token, or the request_id that makes a result count once."""
Free = Annotated[str, StringConstraints(max_length=100_000)]
"""Text a worker passes on from what a person or an AI wrote (a box's name, an error note); the route keeps its own cut."""


class WorkerRegister(Strict):
    """A machine joins: its name, what it has (tags), how many jobs at once (slots; left out = 1)."""
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    tags: Tags = []
    slots: Annotated[int, Field(ge=1, le=10_000)] = 1


class WorkerClaim(Strict):
    """A machine asks for a job: its tags now (left out = the ones it registered with) and its Python packages (py: only
    when the list changed since the last claim; workers before 7 Nov 2026 sent only tags). n = how many jobs it takes
    at most in this one call (phase 7 item 149): its free slots; left out = one, what a worker before it asks for."""
    tags: Tags | None = None
    py: Annotated[list[Annotated[str, StringConstraints(max_length=1000)]], Field(max_length=100_000)] | None = None
    n: Annotated[int, Field(ge=1, le=64)] = 1


class JobProgress(Strict):
    """How the job goes, as the AI tool's log says: the model and effort, steps taken, the latest one, seconds since it
    last wrote anything. Any of it may be unknown (null)."""
    model: str | None = None
    effort: str | None = None
    steps: int | None = None
    last: str | None = None
    quiet: int | None = None


class ChatLease(Strict):
    """The worker holding a 🔌 ส่ง API job asks the Server for its answer with the job's lease token."""
    token: Token


class ChatAllow(Strict):
    """💰 อนุญาต of a 🔌 ส่ง API box (phase 7 item 250): the owner lets this box spend money (allow: true) or stops it."""
    box: Text
    allow: bool


class PasteAnswer(Strict):
    """📝 วางคำตอบ (phase 7 item 250): what the person pasted back from the AI's chat page."""
    text: Annotated[str, StringConstraints(min_length=1, max_length=400_000)]


class PasteDrop(Pick):
    """🗑 ลบ ข่าวที่รอที่เกต 📝 วางคำตอบ (phase 7 item 252): ids = these stories, all: true = every story waiting there.
    all goes with seen, the stamp of the list the screen showed (as StockDelete's node): a story that came since is not
    thrown away unseen, the delete is refused instead."""
    seen: Text | None = None

    @model_validator(mode="after")
    def _seen_with_all(self):
        if bool(self.all) != (self.seen is not None):
            raise ValueError("ลบทั้งหมด (all: true) ต้องส่ง seen ของรายการที่เห็นบนจอมาด้วย · ลบทีละข่าว (ids) ไม่ต้องส่ง seen")
        return self


class JobBeat(Strict):
    """The lease kept: the job's token, and how it goes (progress: left out by a script and by older workers)."""
    token: Token
    progress: JobProgress | None = None


class MachineBeatJob(Strict):
    """One job in a machine's beat: as JobBeat, with the job it is for."""
    job_id: Annotated[str, StringConstraints(min_length=1, max_length=200)]
    token: Token
    progress: JobProgress | None = None


class MachineBeat(Strict):
    """Every job a machine works on, in one beat (phase 7 item 150): before, each job beat on its own, every 5 s."""
    jobs: Annotated[list[MachineBeatJob], Field(min_length=1, max_length=2000)]


class JobFile(Strict):
    """log.txt or _แหล่งที่มา.md of a try, already stored (PUT /api/blobs); truncated = only its end was kept."""
    name: Annotated[str, StringConstraints(max_length=1000)]
    sha256: Sha
    size: Annotated[int, Field(ge=0)]
    truncated: bool = False


class JobMetrics(Strict):
    """Time and cost of a try: seconds, AI tokens (null = the AI tool did not say), where the time went (timing)."""
    seconds: float
    tokens: int | None = None
    timing: dict[str, Any] | None = None


class _JobEnd(Strict):
    """What a finished try sends either way: its lease token, its request_id (the same on every resend, so it counts
    once), and what it left: log.txt, the time it took, an internet box's sources, the panel's random rolls."""
    token: Token
    request_id: Token
    log: JobFile | None = None
    metrics: JobMetrics | None = None
    sources: JobFile | None = None
    rolls: dict[str, Any] | None = None


class JobComplete(_JobEnd):
    """A job done: what came out of each port, required (none sent finished the job empty and its pieces vanished);
    {} = a box with no way out. read_check and notes (📝 Notes the box may change) as the worker found them."""
    outputs: dict[str, list[dict[str, Any]]]
    read_check: dict[str, Any] | None = None
    notes: list[dict[str, Any]] | None = None


class JobFail(_JobEnd):
    """A job failed: why, and whether to try it again, said out loud (none sent or the text "false" was tried again).
    kind = the check that failed (READ_CHECK, AGENT_TOOLS, QC_SCORE, PANEL_CHECK, AFTER_CHECK, WORKER_PYTHON, FORM_CHECK …): the
    ones in queue.FAIL_KINDS are counted on the box, any other is kept as a plain failure."""
    error: str
    retryable: bool
    kind: Annotated[str, StringConstraints(max_length=40)] | None = None


class DocRecord(Strict):
    """A document a 📄 box fetched, its original already stored (PUT /api/blobs): the URL's newest version."""
    url: Annotated[str, StringConstraints(max_length=10_000)]
    sha256: Sha
    content_type: Annotated[str, StringConstraints(max_length=1000)]
    final_url: Annotated[str, StringConstraints(max_length=10_000)]
    last_modified: Annotated[str, StringConstraints(max_length=1000)] | None


class DocWanted(Strict):
    """A document a 📄 box could not get (status failed / blocked, and why): listed for the team to bring in by hand.
    request = the box's own document request, as its file wrote it."""
    url: Annotated[str, StringConstraints(max_length=10_000)]
    status: Annotated[str, StringConstraints(max_length=40)]
    note: Free
    request: dict[str, Any]
    run: Annotated[str, StringConstraints(max_length=200)] | None
    box: Free
    flow: Free | None = None


CommentReqs = Annotated[list[dict[str, Any]], Field(max_length=500)]
CaseId = Annotated[str, StringConstraints(max_length=1000)]


class CommentsCheck(Strict):
    """💬 เปิดคำขอ asks first (item 83): who the desk's must_ask[] names that the file does not hear from yet. must_ask
    and deferred are the desk file's own, whatever it wrote: comments.must_ask_gaps reports a wrong one as a gap, so
    the file goes out "ขาดผู้รับ" saying why (refusing it here would fail the whole job instead)."""
    requests: CommentReqs
    must_ask: Any
    deferred: Any = None
    case_id: CaseId
    file: dict[str, Any]


class CommentsOpen(Strict):
    """💬 เปิดคำขอ: a file's comment_requests[] into the queue, for this case, from this run's box."""
    requests: CommentReqs
    case_id: CaseId
    run: Annotated[str, StringConstraints(max_length=200)] | None
    box: Free
    late_port: Free
    news_version: Free


class CommentsCollect(CommentsOpen):
    """💬 รวมคำตอบ: what the queue has now for these requests, with who the file defers (deferred: null for a file heard
    through documents) and hears through documents (file). Both only for a file that is a JSON object."""
    deferred: Any = None
    file: dict[str, Any] | None = None


class CommentFile(Strict):
    """A file kept by POST /api/comments/file (a proof of contact, an answer's original), as that route gave it."""
    sha256: Sha
    name: Annotated[str, StringConstraints(max_length=1000)] = ""
    size: Annotated[int, Field(ge=0)] | None = None
    content_type: Annotated[str, StringConstraints(max_length=200)] = ""


CommentPoints = Annotated[list[Annotated[str, StringConstraints(max_length=1000)]], Field(max_length=50)]


class CommentSent(Strict):
    """"บันทึกการส่ง": the channel, to whom, by whom (empty = whoever records it), when (left out = now), and the proof
    of contact: a note, a file or both (comments.mark_sent refuses neither: no proof = still "รอคนส่ง")."""
    channel: Annotated[str, StringConstraints(max_length=200)]
    to: Annotated[str, StringConstraints(max_length=500)] = ""
    by: Annotated[str, StringConstraints(max_length=200)] = ""
    at: Annotated[str, StringConstraints(max_length=100)] | None = None
    proof_note: Annotated[str, StringConstraints(max_length=4000)] = ""
    proof_file: CommentFile | None = None


class CommentAnswer(Strict):
    """"บันทึกคำตอบ": full / partial / declined, who answered and in what role, when (left out = now), the original
    (text, file or both), how they may be named, what was and was not answered; answer_id = a fix to that answer."""
    kind: Literal["full", "partial", "declined"]
    responder: Annotated[str, StringConstraints(max_length=300)]
    role: Annotated[str, StringConstraints(max_length=300)] = ""
    received_at: Annotated[str, StringConstraints(max_length=100)] | None = None
    text: Annotated[str, StringConstraints(max_length=40_000)] = ""
    file: CommentFile | None = None
    attribution: Annotated[str, StringConstraints(max_length=1000)] = ""
    answered_points: CommentPoints = []
    unanswered_points: CommentPoints = []
    answer_id: Annotated[str, StringConstraints(max_length=60)] | None = None
    claim_ids: CommentPoints = []


class CommentUnreachable(Strict):
    """"ติดต่อไม่ได้": which ways were tried and failed (comments.mark_unreachable refuses an empty note)."""
    note: Annotated[str, StringConstraints(max_length=4000)]


class MemberRequest(Strict):
    """"ขอสิทธิ์รัน" from the team web: the name the member types (the box on the screen takes 40 letters)."""
    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)]


class MemberInstaller(Strict):
    """"⬇ โหลดตัวติดตั้ง": the address the web reached this Server at, which installer (os: a mistyped one gave the
    Windows one), sheet = the installer finds the Server through the Google Sheet (false = at that address)."""
    server: Annotated[str, StringConstraints(max_length=2000)]
    os: Literal["windows", "mac"]
    sheet: bool


class ViewLinkSet(Strict):
    """The team web's view-only link: "new" (the old one stops at once) or "off"."""
    action: Literal["new", "off"]


class GatewaySet(Strict):
    """Open (true) or close (false) the way in from other houses. The text "false" opened it."""
    open: bool


class LocalWorkerSet(Strict):
    """The worker of this machine: start (slots = jobs at once; left out = the number set last time, else 2) or stop.
    Any other action STOPPED it and forgot it was wanted. No low ceiling on slots (owner 17 Nov 2026)."""
    action: Literal["start", "stop"]
    slots: Annotated[int, Field(ge=1, le=10_000)] | None = None

    @model_validator(mode="after")
    def _slots(self):
        if self.action == "stop" and self.slots is not None:
            raise ValueError("จำนวนงานพร้อมกัน (slots) ใช้กับการเปิด (action: start) เท่านั้น")
        return self


class ScriptFile(FileRef):
    """A box's script, already stored: its name is the file's name (the packages are read per file)."""
    name: Annotated[str, StringConstraints(min_length=1, max_length=1000)]


class ScriptPackages(Strict):
    """The Python packages these scripts of a box import."""
    scripts: Annotated[list[ScriptFile], Field(max_length=1000)]


class ExamplePdf(Strict):
    """An uploaded example PDF whose text is read out once, for every agent."""
    sha256: Sha


class ReadTest(Strict):
    """"ทดสอบอ่าน": the box (its name, Agent settings and machine tags, as the editor sends it) and the AI picked in the
    window (left out = Codex with Luna high, queue.with_default)."""
    box: PanelBox
    ai: AiPick | None = None


# ---------------------------------------------------------------- refusals in Thai

_SAY = {
    "missing": "ต้องระบุ",
    "extra_forbidden": "ไม่รู้จักช่องนี้",
    "string_type": "ต้องเป็นข้อความ",
    "bool_type": "ต้องเป็น true หรือ false",
    "int_type": "ต้องเป็นจำนวนเต็ม",
    "int_parsing": "ต้องเป็นจำนวนเต็ม",
    "list_type": "ต้องเป็นรายการ",
    "dict_type": "ต้องเป็นก้อนข้อมูล {…}",
    "model_type": "ต้องเป็นก้อนข้อมูล {…}",
    "literal_error": "ค่าไม่ถูก",
    "string_too_short": "ห้ามว่าง",
    "string_too_long": "ยาวเกินไป",
    "too_short": "ต้องมีอย่างน้อยหนึ่งรายการ",
    "too_long": "มีรายการมากเกินไป",
    "json_invalid": "ไม่ใช่ JSON",
    "string_pattern_mismatch": "รูปแบบไม่ถูก",
    "greater_than_equal": "น้อยเกินไป",
    "less_than_equal": "มากเกินไป",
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
