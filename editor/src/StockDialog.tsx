import { useCallback, useEffect, useRef, useState } from "react";
import { ALL, api, idsOf, pieceName, runnable, sitting, type Pick, type StockBox, type StockLog, type StockPiece } from "./api";
import FileRead, { addedPart, inputText, textFile } from "./FileRead";
import { ImageThumb, ImageViewer, isImage } from "./ImageView";
import PathDialog from "./PathDialog";

type Props = {
  flow: string; box: string; label: string; stock: StockBox | undefined;
  /** what waits for this box ("👁 รอทำ"), not what sits at it */
  waiting?: boolean;
  /** a team member with "ดูอย่างเดียว" looks, does not delete (nor move what waits up or down) */
  canDelete: boolean;
  /** "▶" on this box (undefined: a run is being watched, nothing waits, or not allowed) */
  onRun?: () => void;
  /** "▶ ปล่อยออก" on a 📥 กล่องเก็บของ (phase 7 item 49; undefined: not a store, nothing to let out, or not now) */
  onRelease?: () => void;
  store?: boolean;
  /** "ดูด / ก๊อปปี้" (phase 7 item 53): the 📥 กล่องเก็บของ a pipe from this box leads to (shut: the closed valve on the way);
   *  from a store, the boxes its pipe leads to as well (box: what goes there waits for "▶" on that box) */
  stores?: { id: string; label: string; shut: string | null; box?: boolean }[];
  /** move = "ดูด" (gone from this box), else "ก๊อปปี้" (stays here too); ids: these pieces, else all · undefined: not allowed */
  onToStore?: (store: string, pick: Pick, move: boolean) => Promise<boolean>;
  /** this is a 🗄 กล่อง Backup (phase 7 item 163): copies, each going back to where it came from */
  backup?: boolean;
  /** "🗄 แบ็กอัป": the backup boxes of this flow (no pipe needed) and putting a copy into one · undefined: not allowed */
  backups?: { id: string; label: string }[];
  onBackup?: (backup: string, pick: Pick) => Promise<boolean>;
  /** "↩ คืนที่เดิม" (a backup box only): each copy back to where it was copied from · move: the copy is gone from
   *  here once it went back (item 167, the box "คืนแล้วลบสำเนาในกล่อง Backup ทิ้ง"), else it stays here too */
  onRestore?: (pick: Pick, move: boolean) => Promise<boolean>;
  /** "↻ ทำใหม่ที่ …" (a 📥 กล่องเก็บของ, phase 7 item 173): failed pieces back to the way in of the box that failed */
  /** box (phase 7 item 196): a piece held on purpose goes there, picked by the owner */
  onRedo?: (pick: Pick, box?: string) => Promise<boolean>;
  onChanged: () => void; onClose: () => void; say: (m: string) => void;
  /** "ดูแฟ้มใน 6.4" from the run window (phase 7 item 116): the piece to show first, marked */
  focus?: string;
};

/** what a box that gave up put on the piece it sent down its ⚠ ทางของงานพัง (phase 7 item 116) */
const failedOf = (d: unknown) => {
  const f = d && typeof d === "object" ? (d as { failed?: { box?: string; tries?: number; error?: string } }).failed : undefined;
  return f && typeof f === "object" ? f : null;
};

const KIND: Record<StockPiece["kind"], string> = { on: "เสร็จแล้ว", result: "ผลสุดท้าย", held: "ยังไม่ได้ทำ (หยุดไว้)", waiting: "รอทำ", kept: "📥 เก็บไว้",
  backup: "🗄 สำเนา", inbox: "📥 ส่งมารอ" };
const when = (at: string | null) => (at ? new Date(at).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" }) : "");
/** 🕘 one line, as seen from this box (phase 7 item 185) */
const logText = (l: StockLog) => {
  const o = l.other ?? "";
  const t: Record<StockLog["act"], [string, string]> = {
    backup: [`🗄 แบ็กอัปไป ${o}`, `🗄 แบ็กอัปเข้ามาจาก ${o}`],
    restore: [`↩ คืนกลับมาจาก ${o}`, `↩ คืนกลับไปที่ ${o}`],
    delete: ["🗑 ลบ", "🗑 ลบ"],
    copy: [`📋 ก๊อปปี้ไป ${o}`, `📋 ก๊อปปี้เข้ามาจาก ${o}`],
    pull: [`📥 ดูดไป ${o}`, `📥 ดูดเข้ามาจาก ${o}`],
    redo: [`↻ ส่งงานพังกลับไปทำใหม่ที่ ${o}`, `↻ งานพังจาก ${o} กลับมารอทำใหม่`],
    clear: ["🗑 ลบประวัติ", "🗑 ลบประวัติ"],
    list_clear: ["🗑 ล้างรายชื่อ 📋", "🗑 ล้างรายชื่อ 📋"],
  };
  return `${t[l.act][l.here ? 0 : 1]} ${l.n.toLocaleString()} ${l.act === "redo" ? "งาน" : l.act === "clear" ? "บรรทัด" : l.act === "list_clear" ? "ตัว" : "ชิ้น"}`;
};
/** a copy in a backup box: what ↩ would do with it now (phase 7 item 185: told before pressing, not after) */
const stateText = (p: StockPiece) => p.state === "there"
  ? `ยังอยู่ที่ ${p.home?.label ?? "ที่เดิม"}${p.waits_for?.length ? ` รอ ${p.waits_for.join(", ")}` : ""} · ยังไม่ต้องคืน`
  : p.state === "leaving" ? "คืนแล้ว · สำเนานี้จะหายเองเมื่อกล่องถัดไปรับงานไปแล้ว"
  : p.state === "gone" ? "ที่เดิมไม่มีในผังแล้ว คืนไม่ได้" : "";

/** The work sitting at one box over every run (phase 7 10E, owner 10 Nov 2026: "ถ้าเคยรันก็โชวคาไว้แบบนั้นแหละ" ·
 *  "ลบงานชิ้นนั้นในกล่องนั้นทิ้ง … เวลางานไม่ได้คุณภาพก็แค่ลบทิ้งลองกดรันใหม่"): read each piece, delete it. */
export default function StockDialog({ flow, box, label, stock, waiting = false, canDelete, onRun, onRelease, store = false, stores = [], onToStore, backup = false, backups = [], onBackup, onRestore, onRedo, onChanged, onClose, say, focus }: Props) {
  const [pieces, setPieces] = useState<StockPiece[] | null>(null);
  const [more, setMore] = useState(0);
  // the stamp of what this list shows: "🗑 ลบทั้งหมด" throws away only that (phase 7 item 185) · 🕘 of the box
  const [seen, setSeen] = useState("");
  const [log, setLog] = useState<StockLog[]>([]);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [reading, setReading] = useState<{ file: { name: string; sha256: string }; got: StockPiece["input_items"] } | null>(null);
  const [path, setPath] = useState<string | null>(null);  // 🧭 ดูเส้นทาง of this row (its id), found in this factory
  const [picture, setPicture] = useState<{ name: string; sha256: string; size: number } | null>(null);

  const load = useCallback(async () => {
    setErr("");
    try {
      const r = await api.stockPieces(flow, box, waiting);
      setPieces(r.pieces);
      setMore(r.more);
      setSeen(r.seen ?? "");
      setLog(r.log ?? []);
    } catch (e) { setErr((e as Error).message); }
  }, [flow, box, waiting]);
  useEffect(() => { load(); }, [load]);
  // Esc closes this window, unless a window opened from it (a file, 🧭 the path, a picture) is on top
  const inner = reading || path || picture;
  useEffect(() => {
    if (inner) return;
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [inner, onClose]);

  // 🗑 (phase 7 item 185): all of the box = what this list shows (seen), so a piece another member put back a moment
  // ago is never thrown away unseen · first = 🗄 แบ็กอัปก่อนแล้วลบ: a copy goes into the chosen backup box first, and
  // nothing is deleted when that fails. Nothing deleted comes back (the database is cleared of it), so it is said
  // before, piece by piece, whether a copy is kept anywhere.
  const remove = async (what: { ids: string[] } | { all: true }, ask: string, first?: Pick) => {
    if (!window.confirm(ask)) return;
    setBusy(true);
    try {
      if (first && (!onBackup || !bk || !(await onBackup(bk.id, first)))) return;
      const r = await api.stockDelete(flow, "all" in what ? { node: box, seen } : what);
      say(`ลบแล้ว ${r.deleted.toLocaleString()} ชิ้น${first && bk ? ` · สำเนาอยู่ใน ${bk.label}` : ""}`);
      onChanged();
    } catch (e) { say(`ลบไม่ได้: ${(e as Error).message}`); }
    finally { await load(); setBusy(false); }
  };
  /** what the question before 🗑 says about copies: kept in which backup box, or none anywhere */
  const copyNote = (ps: StockPiece[]) => {
    const bare = ps.filter((p) => p.kind !== "held" && p.kind !== "backup" && !(p.backed_up?.length)).length;
    const kept = [...new Set(ps.flatMap((p) => p.backed_up ?? []))];
    return [bare ? `⚠ ${bare.toLocaleString()} ชิ้นไม่มีสำเนาที่ไหนเลย ลบแล้วหายถาวร กู้คืนไม่ได้` : "",
      kept.length ? `ชิ้นที่มีสำเนา ยังมีสำเนาอยู่ใน ${kept.join(", ")}` : ""].filter(Boolean).join("\n");
  };
  // 🗑 ลบประวัติ (owner 4 Dec 2026, after 🗑 ลบถาวร of the box numbers: "อันนี้ด้วยอะ"): every 🕘 line of the box goes
  // for good; one line stays, who cleared how many, so the team still sees it was cleared
  const clearLog = async () => {
    if (!window.confirm(`ลบประวัติทั้งหมดของกล่อง "${label}" ถาวร?\nลบออกจากฐานข้อมูลเลย เอาคืนไม่ได้ · บรรทัดที่เกี่ยวกับกล่องอื่น (ย้าย / ก๊อปปี้ไปมา) จะหายจากประวัติของกล่องนั้นด้วย\nจะเหลือบรรทัดเดียวว่าใครลบประวัติ · ชิ้นงานในกล่องไม่ถูกแตะ`)) return;
    setBusy(true);
    try {
      const r = await api.stockLogClear(flow, box);
      say(`ลบประวัติแล้ว ${r.deleted.toLocaleString()} บรรทัด`);
    } catch (e) { say(`ลบประวัติไม่ได้: ${(e as Error).message}`); }
    finally { await load(); setBusy(false); }
  };
  // ↑↓ (phase 7 item 104, owner 17 Nov 2026: "เวลาทำงานจะทำงานจากบนลงล่าง คุณสามารถเลื่อนลำดับได้ ว่าอยากให้ทำงานไหนก่อนหลัง"):
  // what waits is listed in the order it is worked on; moved here, the next run takes it in the new order
  const move = async (i: number, to: number) => {
    if (!pieces || to < 0 || to >= pieces.length || to === i) return;
    const next = [...pieces];
    const [p] = next.splice(i, 1);
    next.splice(to, 0, p);
    setPieces(next);
    try { await api.stockOrder(flow, next.map((x) => x.id)); }
    catch (e) { say(`เลื่อนลำดับไม่ได้: ${(e as Error).message}`); await load(); }
  };
  // a piece waiting for this box was not made by it: its whole file, no "what this station wrote"
  const read = (p: StockPiece, name: string, sha256: string) => setReading({ file: { name, sha256 }, got: p.kind === "held" ? [] : p.input_items });


  // ดูด / ก๊อปปี้: into which store (the first open one; a choice when several)
  const [target, setTarget] = useState(() => (stores.find((s) => !s.shut) ?? stores[0])?.id ?? "");
  const dest = stores.find((s) => s.id === target) ?? stores[0];
  const canPut = !!onToStore && !!dest && !dest.shut && !busy;
  // shut: a valve on the way, or (from a store) its own way out, "ช่องออกของ …"
  const ownExit = !!dest?.shut?.startsWith("ช่องออกของ");
  const shutWhy = !dest?.shut ? "" : ownExit ? `${dest.shut} ปิดอยู่ · กดเปิดช่องออกที่กล่องนี้ก่อน`
    : `วาล์ว ${dest.shut} ที่อยู่ระหว่างทางไป ${dest.label} ปิดอยู่ · เปิดวาล์วก่อน`;
  const putTitle = (move: boolean) => !dest ? "" : dest.shut ? shutWhy
    : dest.box ? `${move ? "ย้าย" : "ทำสำเนา"}ไปรอที่ขาเข้าของ ${dest.label} ยังไม่รัน · กด ▶ ที่ ${dest.label} เมื่อจะให้ทำ${move ? " · หายจากกล่องนี้" : " · ของเดิมยังเก็บไว้ที่นี่"}`
    : move ? `ย้ายเข้า ${dest.label} ไม่ต้องรัน · หายจากกล่องนี้${store ? "" : " กล่องถัดไปจะไม่ได้ชิ้นนี้"}` : `ทำสำเนาเข้า ${dest.label} ไม่ต้องรัน · ของเดิมยังรอกล่องอื่นตามท่อเดิม · ท่อที่ไป ${dest.label} นับว่าส่งแล้ว ไม่ค้างรอ (ข้อ 185)`;
  const put = async (pick: Pick, move: boolean, n: number) => {
    if (!onToStore || !dest) return;
    if (move && "all" in pick && !window.confirm(dest.box
      ? `ดูดของที่เก็บไว้ ${n.toLocaleString()} ชิ้นจาก ${label} ไปรอที่ ${dest.label}?
ของจะหายจากกล่องนี้ ไปรอให้ ${dest.label} ทำ (กด ▶ ที่ ${dest.label} เอง) · อยากเก็บสำรองไว้ที่นี่ด้วย ใช้ ก๊อปปี้`
      : store
      ? `ดูดของที่เก็บไว้ ${n.toLocaleString()} ชิ้นจาก ${label} เข้า ${dest.label}?\nของจะย้ายไปอยู่ที่ ${dest.label} หายจากกล่องนี้ (อยากให้ยังอยู่ที่นี่ด้วย ใช้ ก๊อปปี้)`
      : `ดูดของที่เสร็จแล้ว ${n.toLocaleString()} ชิ้นจาก ${label} เข้า ${dest.label}?\nของจะหายจากกล่องนี้ กล่องถัดไปจะไม่ได้ของพวกนี้ (ปล่อยออกจากกล่องเก็บของได้ภายหลัง)`)) return;
    setBusy(true);
    try {
      if (await onToStore(dest.id, pick, move)) await load();
    } finally { setBusy(false); }
  };
  // what can go: a box's finished pieces, or what a store keeps (into the next store, owner 12 Nov 2026)
  const movable = (p: StockPiece) => p.kind === "on" || p.kind === "kept";
  const finished = pieces?.filter(movable).length ?? 0;
  // 🗄 แบ็กอัป (phase 7 item 163, owner 19 Nov 2026: "แค่เลือกว่าจะ backup ไปกล่องไหน (โดยไม่ต้องต่อท่อ …)"): a copy of
  // what sits here (finished, a result, kept in a store, or what another factory sent waiting in a 📥 ช่องรับ: item 199)
  // into a backup box of the flow; the piece stays here
  const backable = (p: StockPiece) => p.kind === "on" || p.kind === "result" || p.kind === "kept" || p.kind === "inbox";
  const nBackable = pieces?.filter(backable).length ?? 0;
  const [bkId, setBkId] = useState(() => backups[0]?.id ?? "");
  const bk = backups.find((b) => b.id === bkId) ?? backups[0];
  const canBackup = !!onBackup && !!bk && !busy;
  const bkTitle = !bk ? "" : `ทำสำเนาเก็บไว้ใน ${bk.label} · ของเดิมยังอยู่ที่นี่ · ไม่ต้องต่อท่อ ไม่รัน ไม่ใช้ AI`;
  const doBackup = async (pick: Pick) => {
    if (!onBackup || !bk) return;
    setBusy(true);
    try {
      if (await onBackup(bk.id, pick)) await load();
    } finally { setBusy(false); }
  };
  // ↩ คืนที่เดิม ("เวลากดคืน ก็จะคืนกลับมาที่เดิมเสมอ"): each copy back to where it was copied from. It stays here
  // too, unless "คืนแล้วลบสำเนาทิ้ง" is ticked (item 167, owner 19 Nov 2026: "ค่าดีฟอลคือ มันจะไม่ติ๊ก คนที่อยากให้หาย
  // ต้องมาติ๊กเอง"): unticked each time the window opens, never remembered
  // item 185: each copy says before pressing whether ↩ would put it back now (a Server before 185 sends no state: as before)
  const canGo = (p: StockPiece) => p.kind === "backup" && !!p.home && (p.state ?? "ready") === "ready";
  const goers = (pieces ?? []).filter(canGo);
  const stillThere = (pieces ?? []).filter((p) => p.state === "there").length;
  const homes = [...new Set(goers.map((p) => p.home!.label))];
  const canBack = backup && !!onRestore && !busy;
  const [dropCopy, setDropCopy] = useState(false);
  const copyAfter = dropCopy ? "สำเนาจะหายจากกล่องนี้เองเมื่อกล่องถัดไปรับงานไปแล้ว (ถ้างานที่คืนไปถูกลบ สำเนายังอยู่)" : "สำเนายังเก็บไว้ที่นี่";
  const backTitle = (to: string) => `กลับไปอยู่ที่ ${to} ที่เดิม รอกล่องถัดไปเหมือนตอนแบ็กอัป · ${copyAfter} · ไม่ต้องรัน ไม่ต้องต่อท่อ ไม่ใช้ AI`;
  const restore = async (pick: Pick, n: number) => {
    if (!onRestore) return;
    if ("all" in pick && !window.confirm(`คืนสำเนา ${n.toLocaleString()} ชิ้นกลับไปที่เดิม (${homes.join(", ")})?
แต่ละชิ้นกลับไปอยู่ที่ที่มันมา รอกล่องถัดไปเหมือนตอนแบ็กอัป · ${copyAfter}${stillThere ? `\nอีก ${stillThere.toLocaleString()} ชิ้นยังอยู่ที่เดิม ไม่คืนซ้ำ` : ""}`)) return;
    setBusy(true);
    try {
      if (await onRestore(pick, dropCopy)) await load();
    } finally { setBusy(false); }
  };

  // ↻ ทำใหม่ (item 173): a failed piece a store keeps goes back to the way in of the box that failed, as its job got it
  const again = (p: StockPiece) => (p.redo && "box" in p.redo ? p.redo : null);
  const nAgain = pieces?.filter(again).length ?? 0;
  const againTo = [...new Set((pieces ?? []).map(again).filter(Boolean).map((r) => r!.label))];
  const canAgain = store && !!onRedo && !busy;
  const againTitle = (to: string) => `ไปรอที่ขาเข้าของ ${to} เหมือนตอนที่งานนั้นรับมา หายจากกล่องนี้ · แก้สาเหตุที่กล่องนั้นก่อน แล้วกด ▶ ที่ ${to} · ไม่ต้องต่อท่อ ยังไม่รัน`;
  const redo = async (pick: Pick, n: number) => {
    if (!onRedo) return;
    if ("all" in pick && !window.confirm(`ส่งงานพัง ${n.toLocaleString()} ชิ้นกลับไปรอทำใหม่ที่กล่องที่พัง (${againTo.join(", ")})?
แต่ละงานกลับไปรอที่ขาเข้าของกล่องนั้นเหมือนตอนที่รับมา และหายจากกล่องนี้ · ยังไม่รัน กด ▶ ที่กล่องนั้นเอง`)) return;
    setBusy(true);
    try {
      if (await onRedo(pick)) await load();
    } finally { setBusy(false); }
  };

  // ↻ ทำใหม่ที่ [เลือกกล่อง] (item 196): a piece held on purpose (3.3 sent a picture 3.2 ruled "พัก" to 3.4) goes, on its
  // own story, to a box the owner picks among those its story passed: a piece put in by hand would get a new story and
  // never meet its pair at an AND "จับคู่" · never guessed, the box the one it came out of sends back to is only preselected
  const heldWays = (p: StockPiece) => (p.redo && "choices" in p.redo ? p.redo : null);
  const [toBox, setToBox] = useState<Record<string, string>>({});
  const chosenBox = (p: StockPiece) => toBox[p.id] ?? heldWays(p)?.suggest ?? "";
  const redoHeld = async (p: StockPiece) => {
    const box = chosenBox(p);
    const to = heldWays(p)?.choices.find((c) => c.box === box);
    if (!onRedo || !to) return;
    if (!window.confirm(`ส่งชิ้นนี้กลับไปรอทำใหม่ที่ ${to.label}?
ไฟล์ทั้งหมดของชิ้นนี้ไปด้วย รวมเหตุที่ถูกพัก ให้กล่องนั้นอ่าน · ยังเป็นเรื่องเดิม จึงจับคู่กับงานคู่ของมันต่อได้ · หายจากกล่องนี้ · ยังไม่รัน กด ▶ ที่ ${to.label} เอง`)) return;
    setBusy(true);
    try {
      if (await onRedo({ ids: idsOf(p) }, box)) await load();
    } finally { setBusy(false); }
  };

  const total = sitting(stock);  // one per piece (item 185)
  const files = stock?.files ?? stock?.here ?? 0;
  // a gate that chooses the way (phase 7 item 114): what waits for it to look · at a box: what may come through one
  const checking = waiting && (stock?.check ?? 0) > 0 && (stock?.ready ?? 0) === 0;
  const later = runnable(stock) - (stock?.ready ?? 0);
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal wide stock-dialog" onClick={(e) => e.stopPropagation()}>
        {/* the title and ✕ stay at the top while the list scrolls (owner 29 Nov 2026: a bigger window, closed from the top) */}
        <div className="stock-head">
          <h3>{waiting ? (checking ? `🔎 ของที่รอ ${label} ตรวจ` : `⏳ ของที่รอให้ ${label} ทำ`) : backup ? `🗄 สำเนาที่เก็บไว้ใน ${label}`
            : store ? `📥 ของที่เก็บไว้ใน ${label}` : `📦 ของที่คาอยู่ที่ ${label}`}</h3>
          <button onClick={onClose} title="ปิดหน้าต่างนี้ (กด Esc ก็ได้)">✕ ปิด</button>
        </div>
        <div className="small muted">{waiting
          ? checking ? "ยังไม่รู้ว่าจะไปทางไหน จึงนับที่นี่จุดเดียว · ดูก่อนได้ ยังไม่รัน · กด ▶ ที่กล่องหลังประตูนี้ หรือรันกรุ๊ป เพื่อให้ตรวจแล้วไปต่อตามทางที่ได้"
            : "ดูก่อนได้ ยังไม่รัน · แต่ละชิ้นบอกว่ามาจากกล่องไหน ออกทางไหน · กด ▶ เมื่อจะให้กล่องนี้ทำ"
          : backup ? "สำเนาที่แบ็กอัปไว้ ไม่ไหลไปไหน · กด ↩ คืนที่เดิม งานกลับไปอยู่ที่ที่มันมา รอกล่องถัดไปเหมือนตอนแบ็กอัป · สำเนายังอยู่ที่นี่"
          : store ? "เก็บไว้ข้ามรอบ ไม่หาย และไม่ไหลต่อเอง · ต่อท่อจากขา 'ปล่อยออก' แล้วกด ▶ ปล่อยออก เมื่อจะใช้ของ"
          : "งานเป็นของโรงงาน ไม่หายเมื่อเริ่มรอบใหม่ · ของที่เสร็จแล้วอยู่ที่นี่จนกว่ากล่องถัดไปจะหยิบไป (กด ▶ ที่กล่องนั้น)"}</div>
        <div className="stock-bar">
          {waiting
            ? checking ? <span>รอตรวจที่นี่ <b>{(stock?.check ?? 0).toLocaleString()}</b> ชิ้น</span>
              : <span>รอให้กล่องนี้ทำ <b>{(stock?.ready ?? 0).toLocaleString()}</b> ชิ้น{later > 0 && <> · รอตรวจที่ประตูก่อนหน้า <b>{later.toLocaleString()}</b> ชิ้น (ไปทางนี้หรือทางอื่นก็ได้)</>}</span>
            : backup ? <span>สำเนา <b>{files.toLocaleString()}</b> ชิ้น{goers.length < files && <> · คืนได้ตอนนี้ <b>{goers.length.toLocaleString()}</b></>}</span>
            : <span>เสร็จแล้ว/ผล <b>{files.toLocaleString()}</b> ชิ้น{(stock?.here ?? 0) > files && <span className="muted"> (ไปต่อ {(stock?.here ?? 0).toLocaleString()} ทาง)</span>} · ยังไม่ได้ทำ <b>{(stock?.held ?? 0).toLocaleString()}</b></span>}
          <span className="grow" />
          {onRun && (checking || (stock?.ready ?? 0) === 0 && runnable(stock) === 0
            ? <button className="primary" onClick={onRun} title="เปิดหน้าต่างรัน เริ่มที่ประตูนี้ (เลือก AI ได้): ของที่รออยู่เข้าประตูนี้ แล้วไปต่อตามทางที่เลือก จนสุดกรุ๊ปที่ประตูนี้อยู่">
                ▶ รันต่อจากประตูนี้ {((stock?.check ?? 0) || sitting(stock)).toLocaleString()} ชิ้น</button>
            : <button className="primary" onClick={onRun} title="เปิดหน้าต่างรัน (เลือก AI ได้) ให้กล่องนี้ทำของที่รออยู่ ผลคาไว้ที่กล่องนี้ ไม่ไหลต่อเอง">
                ▶ ทำของที่รออยู่ {runnable(stock).toLocaleString()} ชิ้น</button>)}
          {onRelease && <button className="primary" onClick={onRelease} title="ส่งของที่เก็บไว้ทั้งหมดออกทางท่อ 'ปล่อยออก' ไหลต่อจนสุดผัง">
            ▶ ปล่อยออก {(stock?.release ?? 0).toLocaleString()} ชิ้น</button>}
          {/* phase 7 item 185: all = what this list shows (`seen`): what came since is not thrown away unseen */}
          {!waiting && canDelete && total > 0 && !backup && onBackup && bk && nBackable > 0 && <button disabled={busy || !seen || !canBackup}
            title={`ทำสำเนาทุกชิ้นเข้า ${bk.label} ก่อน แล้วค่อยลบออกจากกล่องนี้ · แบ็กอัปไม่ได้ = ไม่ลบอะไรเลย`}
            onClick={() => remove({ all: true }, `แบ็กอัปของทั้งหมดที่คาอยู่ที่ ${label} เข้า ${bk.label} ก่อน แล้วลบออกจากกล่องนี้?\nสำเนาจะอยู่ใน ${bk.label} คืนกลับมาได้ด้วย ↩ คืนที่เดิม`, ALL)}>
            🗄 แบ็กอัปก่อนแล้วลบทั้งหมด</button>}
          {!waiting && canDelete && total > 0 && <button className="danger" disabled={busy || !seen}
            onClick={() => remove({ all: true }, [`ลบของทั้งหมด ${total.toLocaleString()} ชิ้นที่คาอยู่ที่ ${label} ตามรายการที่เห็นอยู่นี้?`,
              copyNote(pieces ?? []), more > 0 ? `(รวมอีก ${more.toLocaleString()} ชิ้นที่ไม่ได้แสดง)` : "",
              "ลบแล้วกู้คืนไม่ได้ · ตัวเลขสะสมของกล่องจะไม่นับชิ้นที่ลบ"].filter(Boolean).join("\n"))}>
            🗑 ลบทั้งหมด</button>}
        </div>
        {!waiting && onToStore && dest && (
          <div className="stock-put">
            <span>{store ? "📤 ส่งตามท่อ ไม่ต้องรัน:" : "📥 ส่งเข้ากล่องเก็บของ ไม่ต้องรัน:"}</span>
            {stores.length > 1
              ? <select value={dest.id} onChange={(e) => setTarget(e.target.value)}>
                  {stores.map((s) => <option key={s.id} value={s.id}>{s.box ? "" : "📥 "}{s.label}{s.box ? " (ไปรอให้ทำ)" : ""}{s.shut ? " (ปิดอยู่)" : ""}</option>)}
                </select>
              : <b>{dest.box ? "" : "📥 "}{dest.label}{dest.box ? " (ไปรอให้ทำ)" : ""}</b>}
            <span className="grow" />
            <button disabled={!canPut || finished === 0} title={putTitle(true)} onClick={() => put(ALL, true, files || finished)}>
              📥 ดูดทั้งหมด</button>
            <button disabled={!canPut || finished === 0} title={putTitle(false)} onClick={() => put(ALL, false, files || finished)}>
              📋 ก๊อปปี้ทั้งหมด</button>
            <div className="small muted stock-put-note">{dest.shut
              ? ownExit ? <>⚠ <b>{dest.shut}</b> ปิดอยู่ ของจึงส่งเข้าไม่ได้ · กดเปิดช่องออกที่กล่องนี้ก่อน แล้วค่อยกด</>
                : <>⚠ วาล์ว <b>{dest.shut}</b> ที่อยู่ระหว่างทางปิดอยู่ ของจึงส่งเข้าไม่ได้ · เปิดวาล์วก่อน แล้วค่อยกด</>
              : dest.box
                ? <><b>ดูด</b> = ย้ายไปรอที่ขาเข้าของ {dest.label} หายจากกล่องนี้ · <b>ก๊อปปี้</b> = ทำสำเนาไปรอ ของเดิมยังเก็บไว้ที่นี่ · ยังไม่รัน ไม่ใช้ AI · กด ▶ ที่ {dest.label} เองเมื่อจะให้ทำ</>
                : <><b>ดูด</b> = ย้ายเข้ากล่องเก็บของ หายจากกล่องนี้ · <b>ก๊อปปี้</b> = ทำสำเนาเข้าไป ของเดิมยังอยู่ · ทั้งสองแบบไม่ใช้ AI ไม่เสียโควตา</>}</div>
          </div>
        )}
        {!waiting && !backup && onBackup && bk && nBackable > 0 && (
          <div className="stock-put">
            <span>🗄 แบ็กอัปไป:</span>
            {backups.length > 1
              ? <select value={bk.id} onChange={(e) => setBkId(e.target.value)}>
                  {backups.map((b) => <option key={b.id} value={b.id}>{b.label}</option>)}
                </select>
              : <b>{bk.label}</b>}
            <span className="grow" />
            <button disabled={!canBackup} title={bkTitle} onClick={() => doBackup(ALL)}>🗄 แบ็กอัปทั้งหมด</button>
            <div className="small muted stock-put-note"><b>แบ็กอัป</b> = ทำสำเนาเก็บไว้ในกล่อง Backup ของเดิมยังอยู่ที่นี่ · ไม่ต้องต่อท่อ ไม่รัน ไม่ใช้ AI ·
              กด ↩ คืนที่เดิม ที่กล่อง Backup แล้วงานกลับมาอยู่ที่นี่ · ชิ้นที่แบ็กอัปไว้แล้วไม่เก็บซ้ำ</div>
          </div>
        )}
        {!waiting && !backup && onBackup && !bk && nBackable > 0 && (
          <div className="small muted">💡 อยากแบ็กอัปงานพวกนี้: วาง <b>🗄 กล่อง Backup</b> ในผัง (แถบชิ้นส่วน หมวดข้อมูล) ไม่ต้องต่อท่อ แล้วกลับมากด 🗄 แบ็กอัป ที่หน้าต่างนี้</div>
        )}
        {!waiting && backup && onRestore && (pieces ?? []).some((p) => p.kind === "backup" && p.home) && (
          <div className="stock-put">
            <span>↩ คืนที่เดิม ไม่ต้องรัน:</span>
            <b>{homes.join(", ") || "—"}</b>
            <span className="grow" />
            {/* the count is what goes back now (item 185, "Backup กรอง Matrix": 91 copies, 4 went back, nobody was told why) */}
            <button disabled={!canBack || goers.length === 0} title={backTitle(homes.join(", "))}
              onClick={() => restore(ALL, goers.length)}>↩ คืนที่เดิม {goers.length.toLocaleString()} ชิ้น</button>
            <label className="small stock-put-note" title="ติ๊ก = สำเนาที่คืนแล้วจะหายจากกล่องนี้เมื่อกล่องถัดไปรับงานนั้นไปแล้ว (ระหว่างนั้นถ้างานถูกลบ สำเนายังอยู่) · ไม่ติ๊ก = สำเนายังเก็บไว้ที่นี่">
              <input type="checkbox" checked={dropCopy} disabled={busy} onChange={(e) => setDropCopy(e.target.checked)} />
              {" "}คืนแล้วลบสำเนาในกล่อง Backup ทิ้ง (เมื่องานไปต่อแล้ว)</label>
            <div className="small muted stock-put-note"><b>คืนที่เดิม</b> = งานกลับไปอยู่ที่ที่มันมาเสมอ (กล่องที่คา ผลท้ายผัง หรือกล่องเก็บของ) รอกล่องถัดไปเหมือนตอนแบ็กอัป ·
              {" "}{copyAfter}{stillThere > 0 && <> · <b>{stillThere.toLocaleString()} ชิ้นยังอยู่ที่เดิม</b> ไม่ต้องคืน (ไม่คืนซ้ำ)</>} · ไม่ต้องต่อท่อ ไม่รัน ไม่ใช้ AI</div>
          </div>
        )}
        {!waiting && store && onRedo && nAgain > 0 && (
          <div className="stock-put">
            <span>↻ งานพังกลับไปทำใหม่ ไม่ต้องรัน:</span>
            <b>{againTo.join(", ")}</b>
            <span className="grow" />
            <button disabled={!canAgain} title={againTitle(againTo.join(", "))} onClick={() => redo(ALL, nAgain)}>↻ ส่งงานพังทั้งหมดกลับไปทำใหม่</button>
            <div className="small muted stock-put-note"><b>ทำใหม่</b> = งานที่พังกลับไปรอที่ขาเข้าของกล่องที่พัง พร้อมไฟล์และข้อมูลเดิม หายจากกล่องนี้ ·
              แก้สาเหตุที่กล่องนั้นก่อน แล้วกด ▶ ที่กล่องนั้น · ไม่ต้องต่อท่อ ไม่ใช้ AI จนกว่าจะกด ▶</div>
          </div>
        )}
        {!waiting && !store && onToStore && !dest && finished > 0 && (
          <div className="small muted">💡 อยากเก็บงานพวกนี้ไว้ก่อน: ต่อท่อจากขาออกของกล่องนี้ไป 📥 กล่องเก็บของ (ผ่านวาล์วได้) แล้วกด <b>ดูด</b> หรือ <b>ก๊อปปี้</b> ที่หน้าต่างนี้ ไม่ต้องรัน</div>
        )}
        {!waiting && store && onToStore && !dest && finished > 0 && (
          <div className="small muted">💡 อยากส่งของพวกนี้ไปไหน (กล่องงาน หรือ 📥 กล่องเก็บของอีกกล่อง): ต่อท่อจากขา 'ปล่อยออก' ไปที่นั่น เปิดช่องออก แล้วกด <b>ดูด</b> หรือ <b>ก๊อปปี้</b> ที่หน้าต่างนี้ ไม่ต้องรัน</div>
        )}
        {!waiting && (stock?.ready ?? 0) > 0 && <div className="small">มีของจากกล่องก่อนหน้ารอให้กล่องนี้ทำ {(stock?.ready ?? 0).toLocaleString()} ชิ้น
          {!onRun && <span className="muted"> · กด ▶ ได้เมื่อไม่มีรอบที่ดูอยู่กำลังรัน</span>}</div>}
        {waiting && !onRun && runnable(stock) > 0 && <div className="small muted">กด ▶ ได้เมื่อไม่มีรอบที่ดูอยู่กำลังรัน</div>}
        {waiting && (pieces?.length ?? 0) > 1 && <div className="stock-order-note">
          ⬇ <b>ทำจากบนลงล่าง</b> ชิ้นที่ 1 ทำก่อน · {canDelete ? <>กด <b>↑ ↓</b> เลื่อนลำดับได้ ว่าอยากให้ชิ้นไหนทำก่อนหลัง (<b>⤒</b> = ขึ้นไปบนสุด)</> : "ลำดับนี้ใช้ตอนกดรัน"}
          {more > 0 && <span className="muted"> · เลื่อนได้ในชิ้นที่แสดง {pieces!.length.toLocaleString()} ชิ้นแรก</span>}</div>}
        {err && <div className="form-error">{err}</div>}
        {!pieces && !err && <div className="muted small">กำลังโหลด…</div>}
        {pieces?.length === 0 && <div className="muted small">{waiting ? "ไม่มีของรอให้กล่องนี้ทำ"
          : backup ? "ยังไม่มีสำเนาในกล่องนี้ · กด 📦 ที่กล่องที่มีงานคา แล้วกด 🗄 แบ็กอัป" : "ไม่มีของคาอยู่ที่กล่องนี้"}</div>}
        <div className="stock-list">
          {pieces?.map((p, i) => (
            <div key={p.id} className={`peek-piece stock-${p.kind}${p.id === focus ? " focus" : ""}`}
              ref={p.id === focus ? (el) => { if (el && !el.dataset.seen) { el.dataset.seen = "1"; el.scrollIntoView({ block: "center" }); } } : undefined}>
              <div className="peek-line">
                {waiting && <span className="stock-pos" title="ลำดับที่ทำ">{i + 1}</span>}
                {waiting && canDelete && pieces.length > 1 && <span className="stock-move">
                  <button className="link small" disabled={i === 0} title="ขึ้นไปบนสุด (ทำก่อนทุกชิ้น)" onClick={() => move(i, 0)}>⤒</button>
                  <button className="link small" disabled={i === 0} title="เลื่อนขึ้น (ทำก่อน)" onClick={() => move(i, i - 1)}>↑</button>
                  <button className="link small" disabled={i === pieces.length - 1} title="เลื่อนลง (ทำทีหลัง)" onClick={() => move(i, i + 1)}>↓</button>
                </span>}
                <span className={`badge ${p.kind === "held" ? "warn" : p.kind === "result" || p.kind === "kept" || p.kind === "backup" ? "ok-soft" : ""}`}>{KIND[p.kind]}</span>
                {(p.kind === "on" || p.kind === "inbox") && p.to.length > 0 && <span className="small">→ รอไป {p.to.join(", ")}</span>}
                {p.sender && <span className="small">ส่งมาจาก <b>{p.sender}</b></span>}
                {/* where ▶ ปล่อยออก would send it, not where it went (owner 12 Nov 2026: "มันบอกว่าปล่อยออกไปแล้ว … ทั้งที่ฉันแค่ก๊อบเอง") */}
                {p.kind === "kept" && p.to.length > 0 && <span className="muted small">ถ้ากดปล่อยออก จะไป {p.to.join(", ")}</span>}
                {p.kind === "backup" && (p.home ? <span className="small">มาจาก <b>{p.home.label}</b> · ขา {p.home.port}</span>
                  : <span className="small lv-error" title="กล่องหรือขาออกที่สำเนานี้มา ไม่มีในผังแล้ว">ที่เดิมไม่มีในผังแล้ว คืนไม่ได้</span>)}
                {/* phase 7 item 185: what ↩ would do with this copy now, told before pressing */}
                {p.kind === "backup" && p.home && stateText(p) && <span className={`small ${p.state === "there" ? "muted" : "badge"}`}>{stateText(p)}</span>}
                {p.kind === "backup" && p.kept_back && <span className="small badge warn" title="คืนไปแล้วแบบติ๊กลบสำเนา แต่งานที่คืนไปถูกลบก่อนไปต่อ สำเนาจึงยังเก็บไว้ที่นี่">
                  งานที่คืนไปถูกลบ สำเนายังอยู่</span>}
                {/* a piece put back: from where and by whom, so it does not look like the one deleted a moment before */}
                {p.restored && <span className="small badge ok-soft" title="ชิ้นนี้คืนมาจากกล่อง Backup">
                  ↩ คืนจาก {p.restored.from}{p.restored.by ? ` · โดย ${p.restored.by}` : ""}{p.restored.at ? ` · ${when(p.restored.at)}` : ""}</span>}
                {(p.ways ?? 1) > 1 && <span className="muted small" title="ชิ้นเดียวกันที่ไปต่อหลายกล่อง นับเป็น 1 ชิ้น ทุกปุ่มทำกับทุกทางพร้อมกัน">· ไปต่อ {p.ways} ทาง</span>}
                {p.kind !== "backup" && p.kind !== "held" && p.kind !== "waiting" && backups.length > 0 && (p.backed_up?.length
                  ? <span className="small" title="ลบชิ้นนี้ที่นี่แล้ว ยังคืนกลับมาได้จากกล่อง Backup">🗄 มีสำเนาใน {p.backed_up.join(", ")}</span>
                  : <span className="muted small" title="ยังไม่ได้แบ็กอัป · ลบแล้วหายถาวร">ยังไม่มีสำเนา</span>)}
                {p.kind === "waiting" && p.from && <span className="small">มาจาก <b>{p.from}</b>{p.out_port ? <> · ออกทาง <b>{p.out_port}</b></> : ""}</span>}
                {p.kind !== "waiting" && p.out_port && <span className="muted small">ออกที่ {p.out_port}</span>}
                {p.score != null && <span className={`badge ${p.score < 50 ? "warn" : "ok-soft"}`}>★ {Math.round(p.score)}</span>}
                {p.metrics && <span className="muted small">⏱ {Math.round(((p.metrics.seconds ?? 0) / 60) * 10) / 10} นาที · 🪙 {Math.round((p.metrics.tokens ?? 0) / 1000)}k</span>}
                <span className="muted small">{[pieceName(p), when(p.at)].filter(Boolean).join(" · ")}{p.by ? ` · 👤 ${p.by}` : ""}</span>
                {/* every row, whatever box (owner 29 Nov 2026: "ควรดูได้หมดนะไม่ว่าจะกล่องไหน"): a 🗄 Backup's copy and what
                    waits in a 📥 ช่องรับ too · a job not done yet shows the way of the piece it got */}
                <button className="link small" onClick={() => setPath(p.id)}
                  title={p.kind === "held" ? "ชิ้นนี้ยังไม่ได้ทำที่นี่: ดูว่าของที่มันได้รับผ่านสถานีไหนมาบ้าง"
                    : "ชิ้นนี้ผ่านสถานีไหนมาบ้าง ตั้งแต่ต้นทาง (ข้ามโรงงานด้วย) และแต่ละสถานีทำอะไรออกมา"}>🧭 ดูเส้นทาง</button>
                {p.copy && (p.copy_of
                  ? <span className="muted small" title="สำเนา ได้เลขเรื่องใหม่ของตัวเอง ระบบจะไม่นับเป็นเรื่องเดียวกับต้นฉบับ">· ก๊อปจาก เรื่อง {p.copy_of.slice(-6)}</span>
                  : <span className="muted small" title="เข้ามาด้วยปุ่มดูด ไม่ได้มาจากการรัน">· ดูดมา</span>)}
                <span className="grow" />
                {movable(p) && onToStore && dest && <>
                  <button className="link small" disabled={!canPut} title={putTitle(true)} onClick={() => put({ ids: idsOf(p) }, true, 1)}>📥 ดูด</button>
                  <button className="link small" disabled={!canPut} title={putTitle(false)} onClick={() => put({ ids: idsOf(p) }, false, 1)}>📋 ก๊อปปี้</button>
                </>}
                {backable(p) && onBackup && bk && <button className="link small" disabled={!canBackup} title={bkTitle}
                  onClick={() => doBackup({ ids: idsOf(p) })}>🗄 แบ็กอัป</button>}
                {canGo(p) && onRestore && <button className="link small" disabled={!canBack} title={backTitle(p.home!.label)}
                  onClick={() => restore({ ids: idsOf(p) }, 1)}>↩ คืน {p.home!.label}</button>}
                {again(p) && onRedo && <button className="link small" disabled={!canAgain} title={againTitle(again(p)!.label)}
                  onClick={() => redo({ ids: idsOf(p) }, 1)}>↻ ทำใหม่ที่ {again(p)!.label}</button>}
                {heldWays(p) && onRedo && <>
                  <select className="small" value={chosenBox(p)} disabled={!canAgain}
                    title="กล่องที่เรื่องนี้ผ่านมาแล้ว ก่อนกล่องที่ส่งมาพัก · ส่งไปแล้วยังเป็นเรื่องเดิม"
                    onChange={(e) => setToBox((x) => ({ ...x, [p.id]: e.target.value }))}>
                    <option value="" disabled>เลือกกล่อง…</option>
                    {heldWays(p)!.choices.map((c) => <option key={c.box} value={c.box}>{c.label}{c.box === heldWays(p)!.suggest ? " (แนะนำ)" : ""}</option>)}
                  </select>
                  <button className="link small" disabled={!canAgain || !chosenBox(p)} onClick={() => redoHeld(p)}
                    title="ส่งชิ้นนี้กลับไปรอทำใหม่ที่กล่องที่เลือก โดยเป็นเรื่องเดิม · ยังไม่รัน">↻ ทำใหม่ที่กล่องนี้</button>
                </>}
                {canDelete && backable(p) && onBackup && bk && !(p.backed_up?.length) && <button className="link small" disabled={!canBackup}
                  title={`ทำสำเนาเข้า ${bk.label} ก่อน แล้วค่อยลบออกจากกล่องนี้ · แบ็กอัปไม่ได้ = ไม่ลบ`}
                  onClick={() => remove({ ids: idsOf(p) }, `แบ็กอัปชิ้นนี้เข้า ${bk.label} ก่อน แล้วลบออกจาก ${label}?\nคืนกลับมาได้ด้วย ↩ คืนที่เดิม ที่ ${bk.label}`, { ids: idsOf(p) })}>
                  🗄 แบ็กอัปแล้วลบ</button>}
                {canDelete && <button className="link small danger-link" disabled={busy}
                  onClick={() => remove({ ids: idsOf(p) }, [`ลบชิ้นนี้${pieceName(p) ? ` (${pieceName(p)})` : ""} ที่ ${label}?${(p.ways ?? 1) > 1 ? ` (ทั้ง ${p.ways} ทางที่ไปต่อ)` : ""}`,
                    p.kind === "backup" ? "นี่คือสำเนาในกล่อง Backup ลบแล้วคืนไม่ได้อีก" : copyNote([p]),
                    "ลบแล้วกู้คืนไม่ได้ · ของที่กล่องถัดไปทำจากมันไปแล้วยังอยู่"].filter(Boolean).join("\n"))}>🗑 ลบ</button>}
              </div>
              {(() => {
                const f = failedOf(p.data);
                return f ? <div className="small lv-error" title={f.error}>
                  ⛔ งานพังที่ {p.home?.label ?? f.box}{f.tries ? ` หลังลอง ${f.tries} ครั้ง` : ""} · เหตุ: {(f.error ?? "").split("\n")[0].slice(0, 200)}
                  {p.id === focus && <b> · ชิ้นของรอบที่เพิ่งดู</b>}
                  {p.redo && "why" in p.redo && <span className="muted"> · ส่งกลับไปทำใหม่ไม่ได้: {p.redo.why}</span>}</div> : null;
              })()}
              {p.why && <div className="small lv-warning">🎫 {p.why}</div>}
              {p.kind === "held" && <div className="muted small">ของที่จะเข้ากล่องนี้ (กด ▶ เพื่อทำ):</div>}
              {p.items.filter((it) => !it.name.endsWith(".values.json")).map((it) => isImage(it.name)
                ? <ImageThumb key={it.sha256 + it.name} item={it} onOpen={setPicture} />
                : (
                <span key={it.sha256 + it.name} className="stock-file">
                  <button className="link peek-file" onClick={() => read(p, it.name, it.sha256)}>📄 {it.name}</button>
                  <a className="link small" href={`/api/blobs/${it.sha256}`} download={it.name}>ดาวน์โหลด</a>
                </span>
              ))}
              {p.items.length === 0 && p.data != null && <pre className="peek-text">{JSON.stringify(p.data, null, 1).slice(0, 600)}</pre>}
              {p.kind !== "held" && <AddedHead p={p} />}
            </div>
          ))}
          {more > 0 && <div className="muted small">และอีก {more.toLocaleString()} ชิ้น ({waiting ? `แสดง ${pieces?.length ?? 0} ชิ้นแรกตามลำดับที่ทำ` : `แสดงล่าสุด ${pieces?.length ?? 0} ชิ้น`})</div>}
        </div>
        {/* 🕘 who did what here (phase 7 item 185: on 20 Nov 2026 nobody could tell who deleted what was just put back) */}
        {!waiting && log.length > 0 && (
          <details className="stock-log">
            <summary className="small">🕘 ประวัติของกล่องนี้ ({log.length.toLocaleString()} ครั้งล่าสุด · เก็บ 30 วัน)</summary>
            {log.map((l, i) => (
              <div key={i} className="small"><span className="muted">{when(l.at)}</span> · <b>{l.by || "ไม่ทราบ"}</b> {logText(l)}</div>
            ))}
            {canDelete && log.some((l) => l.act !== "clear") && (
              <button className="small danger" disabled={busy} onClick={clearLog} title="ลบประวัติของกล่องนี้ออกจากฐานข้อมูล เอาคืนไม่ได้">🗑 ลบประวัติกล่องนี้</button>
            )}
          </details>
        )}
      </div>
      {reading && <FileRead file={reading.file} got={reading.got} onClose={() => setReading(null)} />}
      {path && <PathDialog flow={flow} piece={path} onClose={() => setPath(null)} />}
      <ImageViewer item={picture} onClose={() => setPicture(null)} />
    </div>
  );
}

/** The start of what this box itself wrote into a piece's main file (a file that travels the flow is long), read when
 *  the piece scrolls into view: every piece has it, not only the newest few (owner 29 Nov 2026: it showed on some
 *  pieces and not on others, because only the newest 6 were read). */
function AddedHead({ p }: { p: StockPiece }) {
  const [text, setText] = useState("");
  const el = useRef<HTMLDivElement>(null);
  const main = p.items.find(textFile);
  const got = p.input_items;
  useEffect(() => {
    const node = el.current;
    if (!main || !node) return;
    let gone = false;
    const seen = new IntersectionObserver(async (es) => {
      if (!es.some((e) => e.isIntersecting)) return;
      seen.disconnect();
      const [out, inp] = await Promise.all([api.text(main.sha256).catch(() => ""), inputText(got, main.name)]);
      if (!gone) setText(addedPart(out, inp).slice(0, 1200));
    }, { rootMargin: "300px 0px" });
    seen.observe(node);
    return () => { gone = true; seen.disconnect(); };
  }, [main?.sha256, main?.name, got.map((it) => it.sha256).join()]);
  if (!main) return null;
  return (
    <div ref={el}>
      {text && <>
        {p.input_items.length > 0 && <div className="muted small">ส่วนที่สถานีนี้เขียนเพิ่ม:</div>}
        {(p.kind === "waiting" || p.kind === "inbox") && <div className="muted small">ต้นไฟล์ (กดชื่อไฟล์เพื่ออ่านทั้งหมด):</div>}
        <pre className="peek-text">{text}{text.length >= 1200 ? " …" : ""}</pre>
      </>}
    </div>
  );
}

