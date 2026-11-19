import { useCallback, useEffect, useState } from "react";
import { ALL, api, runnable, type Pick, type StockBox, type StockPiece } from "./api";
import { addedPart } from "./DonePeek";
import { ImageThumb, ImageViewer, isImage } from "./ImageView";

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
  onRedo?: (pick: Pick) => Promise<boolean>;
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
/** "เรื่อง …": a piece another factory sent has no story id here until a run takes it */
const story = (p: StockPiece) => (p.trace ? `เรื่อง ${p.trace.slice(-6)}` : "");
const when = (at: string | null) => (at ? new Date(at).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" }) : "");
const textFile = (it: { name: string; size: number }) => /\.(md|txt|json|csv)$/i.test(it.name) && !it.name.endsWith(".values.json") && it.size < 2_000_000;

/** The work sitting at one box over every run (phase 7 10E, owner 10 Nov 2026: "ถ้าเคยรันก็โชวคาไว้แบบนั้นแหละ" ·
 *  "ลบงานชิ้นนั้นในกล่องนั้นทิ้ง … เวลางานไม่ได้คุณภาพก็แค่ลบทิ้งลองกดรันใหม่"): read each piece, delete it. */
export default function StockDialog({ flow, box, label, stock, waiting = false, canDelete, onRun, onRelease, store = false, stores = [], onToStore, backup = false, backups = [], onBackup, onRestore, onRedo, onChanged, onClose, say, focus }: Props) {
  const [pieces, setPieces] = useState<StockPiece[] | null>(null);
  const [more, setMore] = useState(0);
  const [err, setErr] = useState("");
  const [heads, setHeads] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [reading, setReading] = useState<{ name: string; sha256: string; text: string | null; added: string | null; whole: boolean } | null>(null);
  const [picture, setPicture] = useState<{ name: string; sha256: string; size: number } | null>(null);

  const load = useCallback(async () => {
    setErr("");
    try {
      const r = await api.stockPieces(flow, box, waiting);
      setPieces(r.pieces);
      setMore(r.more);
      // the start of what this box itself wrote, for the newest few (a file that travels the flow is long)
      const firsts: Record<string, string> = {};
      await Promise.all(r.pieces.filter((p) => p.kind !== "held").slice(0, 6).map(async (p) => {
        const main = p.items.find(textFile);
        if (!main) return;
        const [out, inp] = await Promise.all([api.text(main.sha256).catch(() => ""), inputText(p, main.name)]);
        firsts[p.id] = addedPart(out, inp).slice(0, 1200);
      }));
      setHeads(firsts);
    } catch (e) { setErr((e as Error).message); }
  }, [flow, box, waiting]);
  useEffect(() => { load(); }, [load]);

  const remove = async (what: { ids: string[] } | { node: string }, ask: string) => {
    if (!window.confirm(ask)) return;
    setBusy(true);
    try {
      const r = await api.stockDelete(flow, what);
      say(`ลบแล้ว ${r.deleted.toLocaleString()} ชิ้น`);
      onChanged();
      await load();
    } catch (e) { say(`ลบไม่ได้: ${(e as Error).message}`); }
    finally { setBusy(false); }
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
  const read = async (p: StockPiece, name: string, sha256: string) => {
    setReading({ name, sha256, text: null, added: null, whole: false });
    const [text, inp] = await Promise.all([api.text(sha256).catch((e) => `อ่านไฟล์ไม่ได้: ${(e as Error).message}`),
      p.kind === "held" ? Promise.resolve(null) : inputText(p, name)]);
    const added = inp ? addedPart(text, inp) : null;
    setReading({ name, sha256, text, added, whole: !added });
  };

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
    : move ? `ย้ายเข้า ${dest.label} ไม่ต้องรัน · หายจากกล่องนี้${store ? "" : " กล่องถัดไปจะไม่ได้ชิ้นนี้"}` : `ทำสำเนาเข้า ${dest.label} ไม่ต้องรัน · ของเดิมยังอยู่ที่กล่องนี้`;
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
  // what sits here (finished, a result, kept in a store) into a backup box of the flow; the piece stays here
  const backable = (p: StockPiece) => p.kind === "on" || p.kind === "result" || p.kind === "kept";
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
  const homes = [...new Set((pieces ?? []).filter((p) => p.kind === "backup" && p.home).map((p) => p.home!.label))];
  const canBack = backup && !!onRestore && !busy;
  const [dropCopy, setDropCopy] = useState(false);
  const copyAfter = dropCopy ? "สำเนาที่คืนแล้วจะหายจากกล่องนี้" : "สำเนายังเก็บไว้ที่นี่";
  const backTitle = (to: string) => `กลับไปอยู่ที่ ${to} ที่เดิม รอกล่องถัดไปเหมือนตอนแบ็กอัป · ${copyAfter} · ไม่ต้องรัน ไม่ต้องต่อท่อ ไม่ใช้ AI`;
  const restore = async (pick: Pick, n: number) => {
    if (!onRestore) return;
    if ("all" in pick && !window.confirm(`คืนสำเนา ${n.toLocaleString()} ชิ้นกลับไปที่เดิม (${homes.join(", ")})?
แต่ละชิ้นกลับไปอยู่ที่ที่มันมา รอกล่องถัดไปเหมือนตอนแบ็กอัป · ${dropCopy ? "สำเนาที่คืนแล้วจะถูกลบจากกล่องนี้ กู้คืนไม่ได้" : "สำเนายังเก็บไว้ที่นี่"}`)) return;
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

  const total = (stock?.here ?? 0) + (stock?.held ?? 0);
  // a gate that chooses the way (phase 7 item 114): what waits for it to look · at a box: what may come through one
  const checking = waiting && (stock?.check ?? 0) > 0 && (stock?.ready ?? 0) === 0;
  const later = runnable(stock) - (stock?.ready ?? 0);
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal wide stock-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>{waiting ? (checking ? `🔎 ของที่รอ ${label} ตรวจ` : `⏳ ของที่รอให้ ${label} ทำ`) : backup ? `🗄 สำเนาที่เก็บไว้ใน ${label}`
          : store ? `📥 ของที่เก็บไว้ใน ${label}` : `📦 ของที่คาอยู่ที่ ${label}`}</h3>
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
            : backup ? <span>สำเนา <b>{(stock?.here ?? 0).toLocaleString()}</b> ชิ้น</span>
            : <span>เสร็จแล้ว/ผล <b>{(stock?.here ?? 0).toLocaleString()}</b> · ยังไม่ได้ทำ <b>{(stock?.held ?? 0).toLocaleString()}</b></span>}
          <span className="grow" />
          {onRun && <button className="primary" onClick={onRun} title="เปิดหน้าต่างรัน (เลือก AI ได้) ให้กล่องนี้ทำของที่รออยู่ ผลคาไว้ที่กล่องนี้ ไม่ไหลต่อเอง">
            ▶ ทำของที่รออยู่ {runnable(stock).toLocaleString()} ชิ้น</button>}
          {onRelease && <button className="primary" onClick={onRelease} title="ส่งของที่เก็บไว้ทั้งหมดออกทางท่อ 'ปล่อยออก' ไหลต่อจนสุดผัง">
            ▶ ปล่อยออก {(stock?.release ?? 0).toLocaleString()} ชิ้น</button>}
          {!waiting && canDelete && total > 0 && <button className="danger" disabled={busy}
            onClick={() => remove({ node: box }, `ลบของทั้งหมด ${total.toLocaleString()} ชิ้นที่คาอยู่ที่ ${label}?\nกู้คืนไม่ได้ · ตัวเลขสะสมของกล่องจะไม่นับชิ้นที่ลบ`)}>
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
            <button disabled={!canPut || finished === 0} title={putTitle(true)} onClick={() => put(ALL, true, stock?.here ?? finished)}>
              📥 ดูดทั้งหมด</button>
            <button disabled={!canPut || finished === 0} title={putTitle(false)} onClick={() => put(ALL, false, stock?.here ?? finished)}>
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
        {!waiting && backup && onRestore && homes.length > 0 && (
          <div className="stock-put">
            <span>↩ คืนที่เดิม ไม่ต้องรัน:</span>
            <b>{homes.join(", ")}</b>
            <span className="grow" />
            <button disabled={!canBack} title={backTitle(homes.join(", "))}
              onClick={() => restore(ALL, pieces?.filter((p) => p.kind === "backup" && p.home).length ?? 0)}>↩ คืนที่เดิมทั้งหมด</button>
            <label className="small stock-put-note" title="ติ๊ก = กด ↩ คืน แล้วสำเนาชิ้นนั้นหายจากกล่องนี้ · ไม่ติ๊ก = สำเนายังเก็บไว้ที่นี่">
              <input type="checkbox" checked={dropCopy} disabled={busy} onChange={(e) => setDropCopy(e.target.checked)} />
              {" "}คืนแล้วลบสำเนาในกล่อง Backup ทิ้ง</label>
            <div className="small muted stock-put-note"><b>คืนที่เดิม</b> = งานกลับไปอยู่ที่ที่มันมาเสมอ (กล่องที่คา ผลท้ายผัง หรือกล่องเก็บของ) รอกล่องถัดไปเหมือนตอนแบ็กอัป ·
              {dropCopy ? " สำเนาที่คืนแล้วหายจากกล่องนี้ (ชิ้นที่ไม่ได้คืนยังอยู่)" : " สำเนายังเก็บไว้ที่นี่"} · ชิ้นที่ยังอยู่ที่เดิมไม่คืนซ้ำ · ไม่ต้องต่อท่อ ไม่รัน ไม่ใช้ AI</div>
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
                {p.kind === "waiting" && p.from && <span className="small">มาจาก <b>{p.from}</b>{p.out_port ? <> · ออกทาง <b>{p.out_port}</b></> : ""}</span>}
                {p.kind !== "waiting" && p.out_port && <span className="muted small">ออกที่ {p.out_port}</span>}
                {p.score != null && <span className={`badge ${p.score < 50 ? "warn" : "ok-soft"}`}>★ {Math.round(p.score)}</span>}
                {p.metrics && <span className="muted small">⏱ {Math.round(((p.metrics.seconds ?? 0) / 60) * 10) / 10} นาที · 🪙 {Math.round((p.metrics.tokens ?? 0) / 1000)}k</span>}
                <span className="muted small">{[story(p), when(p.at)].filter(Boolean).join(" · ")}{p.by ? ` · 👤 ${p.by}` : ""}</span>
                {p.copy && (p.copy_of
                  ? <span className="muted small" title="สำเนา ได้เลขเรื่องใหม่ของตัวเอง ระบบจะไม่นับเป็นเรื่องเดียวกับต้นฉบับ">· ก๊อปจาก เรื่อง {p.copy_of.slice(-6)}</span>
                  : <span className="muted small" title="เข้ามาด้วยปุ่มดูด ไม่ได้มาจากการรัน">· ดูดมา</span>)}
                <span className="grow" />
                {movable(p) && onToStore && dest && <>
                  <button className="link small" disabled={!canPut} title={putTitle(true)} onClick={() => put({ ids: [p.id] }, true, 1)}>📥 ดูด</button>
                  <button className="link small" disabled={!canPut} title={putTitle(false)} onClick={() => put({ ids: [p.id] }, false, 1)}>📋 ก๊อปปี้</button>
                </>}
                {backable(p) && onBackup && bk && <button className="link small" disabled={!canBackup} title={bkTitle}
                  onClick={() => doBackup({ ids: [p.id] })}>🗄 แบ็กอัป</button>}
                {p.kind === "backup" && p.home && onRestore && <button className="link small" disabled={!canBack} title={backTitle(p.home.label)}
                  onClick={() => restore({ ids: [p.id] }, 1)}>↩ คืน {p.home.label}</button>}
                {again(p) && onRedo && <button className="link small" disabled={!canAgain} title={againTitle(again(p)!.label)}
                  onClick={() => redo({ ids: [p.id] }, 1)}>↻ ทำใหม่ที่ {again(p)!.label}</button>}
                {canDelete && <button className="link small danger-link" disabled={busy}
                  onClick={() => remove({ ids: [p.id] }, `ลบชิ้นนี้${story(p) ? ` (${story(p)})` : ""} ที่ ${label}?\nกู้คืนไม่ได้ · ของที่กล่องถัดไปทำจากมันไปแล้วยังอยู่`)}>🗑 ลบ</button>}
              </div>
              {(() => {
                const f = failedOf(p.data);
                return f ? <div className="small lv-error" title={f.error}>
                  ⛔ งานพังที่ {p.home?.label ?? f.box}{f.tries ? ` หลังลอง ${f.tries} ครั้ง` : ""} · เหตุ: {(f.error ?? "").split("\n")[0].slice(0, 200)}
                  {p.id === focus && <b> · ชิ้นของรอบที่เพิ่งดู</b>}
                  {p.redo && "why" in p.redo && <span className="muted"> · ส่งกลับไปทำใหม่ไม่ได้: {p.redo.why}</span>}</div> : null;
              })()}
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
              {heads[p.id] && <>
                {p.input_items.length > 0 && <div className="muted small">ส่วนที่สถานีนี้เขียนเพิ่ม:</div>}
                {(p.kind === "waiting" || p.kind === "inbox") && <div className="muted small">ต้นไฟล์ (กดชื่อไฟล์เพื่ออ่านทั้งหมด):</div>}
                <pre className="peek-text">{heads[p.id]}{heads[p.id].length >= 1200 ? " …" : ""}</pre>
              </>}
            </div>
          ))}
          {more > 0 && <div className="muted small">และอีก {more.toLocaleString()} ชิ้น ({waiting ? `แสดง ${pieces?.length ?? 0} ชิ้นแรกตามลำดับที่ทำ` : `แสดงล่าสุด ${pieces?.length ?? 0} ชิ้น`})</div>}
        </div>
        <div className="row-btns end"><button onClick={onClose}>ปิด</button></div>
      </div>
      {reading && (
        <div className="modal-back" onClick={(e) => { e.stopPropagation(); setReading(null); }}>
          <div className="modal wide peek-read" onClick={(e) => e.stopPropagation()}>
            <div className="peek-read-head">
              <h3>📄 {reading.name}</h3>
              {reading.added && (
                <span className="seg small">
                  <button className={reading.whole ? "" : "on"} onClick={() => setReading({ ...reading, whole: false })}>เฉพาะที่สถานีนี้เขียน</button>
                  <button className={reading.whole ? "on" : ""} onClick={() => setReading({ ...reading, whole: true })}>ทั้งไฟล์</button>
                </span>
              )}
              <a className="link-btn" href={`/api/blobs/${reading.sha256}`} download={reading.name}>ดาวน์โหลด</a>
              <button onClick={() => setReading(null)}>ปิด</button>
            </div>
            {reading.text == null ? <div className="muted">กำลังโหลด…</div>
              : <pre className="peek-full">{reading.whole || !reading.added ? reading.text : reading.added}</pre>}
          </div>
        </div>
      )}
      <ImageViewer item={picture} onClose={() => setPicture(null)} />
    </div>
  );
}

/** The text of the file this piece's job got under the same name (or its first text file), or null. */
async function inputText(p: StockPiece, name: string): Promise<string | null> {
  const ins = p.input_items.filter(textFile);
  const same = ins.find((it) => it.name === name) ?? ins[0];
  return same ? api.text(same.sha256).catch(() => null) : null;
}
