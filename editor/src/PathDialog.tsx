import { Fragment, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { api, type PieceAt, type PiecePath, type PathStep } from "./api";
import FamilyTree from "./FamilyTree";
import FileRead from "./FileRead";
import { ImageThumb, ImageViewer, isImage } from "./ImageView";
import { secText, sizeText, tokText } from "./model";

type Item = { name: string; sha256: string; size: number };
type Box = Extract<PathStep, { kind: "box" }>;

const STATUS: Record<string, [string, string]> = {
  DONE: ["✓ เสร็จ", "lv-ok"], FAILED: ["✗ พัง", "lv-error"], DEAD: ["✗ พัง", "lv-error"], CANCELLED: ["ยกเลิก", "muted"],
  HELD: ["⏸ พักไว้", "lv-warning"], READY: ["รอคิว", "muted"], CLAIMED: ["กำลังทำ", "lv-warning"],
};
const when = (t: string | null | undefined) => (t ? new Date(t).toLocaleString("th-TH", { dateStyle: "medium", timeStyle: "short" }) : "");
const num = (i: number) => (i < 20 ? String.fromCharCode(0x2460 + i) : `(${i + 1})`);

/** 🧭 ดูเส้นทาง (phase 7 item 200, owner 27 Nov 2026: "บอสฉันอยากเห็นว่าข่าวชิ้นนึงมันผ่าน อะไรมาบ้าง … ผ่าน 1 2 3 4 5
 *  ข้ามโรงงาน แล้วทำต่อ 1 2 3 4 5 … ไล่ได้ว่า แต่ละสถาณี งานออกมาเป็นอย่างไร (ต้องดูผลลัพท์ได้)"): one piece, from where
 *  it started to here, station by station and factory by factory, each with what came out of it (read in FileRead,
 *  "เฉพาะที่สถานีนี้เขียน" first). What else a station got (a pair, many at once) opens a walk of its own here, ← back.
 *  go: the board goes to a station's box (another factory: opens it first), where the caller can.
 *  Started from a piece of a run (runId · packet), or from a row of the 📦 window (flow · piece: found in that factory,
 *  a 🗄 Backup's copy and what waits in a 📥 ช่องรับ too; owner 29 Nov 2026: "ควรดูได้หมดนะไม่ว่าจะกล่องไหน"). */
type Start = { runId: string; packet: string } | { flow: string; piece: string };
export default function PathDialog({ onClose, go, ...start }: Start & { onClose: () => void; go?: (p: PieceAt) => void }) {
  const [stack, setStack] = useState<Start[]>([start]);
  const at = stack[stack.length - 1];
  const [got, setGot] = useState<{ key: string; path: PiecePath | null; error?: string } | null>(null);
  const [reading, setReading] = useState<{ file: { name: string; sha256: string }; got: Item[] } | null>(null);
  const [picture, setPicture] = useState<Item | null>(null);
  const [tree, setTree] = useState(false);  // 🌳 Family tree of the piece shown (item 270) instead of its way
  const key = "piece" in at ? `${at.flow}|${at.piece}` : `${at.runId}|${at.packet}`;
  useEffect(() => {
    let gone = false;
    ("piece" in at ? api.stockPath(at.flow, at.piece) : api.piecePath(at.runId, at.packet))
      .then((path) => { if (!gone) setGot({ key, path }); })
      .catch((e: Error) => { if (!gone) setGot({ key, path: null, error: e.message }); });
    return () => { gone = true; };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  // Esc closes it, unless a file or a picture is open over it (that one closes first)
  const inner = reading || picture;
  useEffect(() => {
    if (inner) return;
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") { e.stopPropagation(); onClose(); } };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [inner, onClose]);
  const path = got?.key === key ? got.path : null;
  // the tree is asked in the piece's own factory: a row of the 📦 window says it, a piece of a run by its last station
  const last = path?.steps[path.steps.length - 1];
  const treeAt = "piece" in at ? { flow: at.flow, piece: at.piece } : last ? { flow: last.flow, piece: at.packet } : null;

  const files = (items: Item[], before: Item[]) => items.filter((it) => !it.name.endsWith(".values.json")).map((it) => isImage(it.name)
    ? <ImageThumb key={it.sha256 + it.name} item={it} onOpen={setPicture} />
    : <button key={it.sha256 + it.name} className="link peek-file" onClick={() => setReading({ file: it, got: before })}
        title="อ่านไฟล์นี้ (เปิดที่ส่วนที่สถานีนี้เขียนเพิ่มก่อน)">📄 {it.name} <span className="muted small">({sizeText(it.size)})</span></button>);
  const data = (s: { data: string; data_cut: boolean }) => s.data && s.data !== "null" && s.data !== "{}" && (
    <details className="small"><summary className="muted">ข้อมูลที่แนบมากับชิ้นนี้</summary>
      <pre className="peek-text">{s.data}{s.data_cut ? " …(ตัด)" : ""}</pre></details>);

  let n = 0;
  let place = "";
  const body = path?.steps.map((s, i) => {
    // a new factory or a new run starts a heading (a piece a store carried from an earlier run is still this piece)
    const here = s.kind === "box" ? `${s.flow}|${s.run_id}` : s.kind === "start" ? `${s.flow}|${s.run_id}` : place;
    const head = s.kind !== "cross" && s.kind !== "gone" && s.kind !== "saved" && here !== place
      ? <div className="path-head">โรงงาน <b>{s.flow}</b>{s.kind === "box" && s.run_at ? <> · รอบ {when(s.run_at)}</> : null}</div> : null;
    place = here;
    if (s.kind === "start") return (
      <Fragment key={i}>{head}
        <div className="path-step start">
          <div className="peek-line"><b>▶ {s.gate ? `เริ่มจาก ${s.gate}` : "ของที่ใส่ตอนกดรัน"}</b>
            {s.trace && <span className="muted small">เรื่อง {s.trace.slice(-6)}</span>}</div>
          {files(s.items, [])}{data(s)}
        </div>
      </Fragment>);
    if (s.kind === "cross") return (
      <div key={i} className="path-cross small">
        {s.imported ? <>📥 นำเข้าเองที่ช่องรับ <b>{s.inbox}</b> ของโรงงาน <b>{s.flow}</b>{s.by ? ` (โดย ${s.by})` : ""} · ก่อนหน้านี้ไม่มีเส้นทาง</>
          : <>⤵ ส่งข้ามจากโรงงาน <b>{s.from_flow}</b> ทาง <b>{s.send_gate}</b> เข้าช่องรับ <b>{s.inbox}</b> ของโรงงาน <b>{s.flow}</b>
            {s.hidden ? <span className="lv-warning"> · หัวหน้ายังไม่ได้เปิดโรงงาน {s.from_flow} ให้ทีม จึงดูทางก่อนหน้านี้ไม่ได้</span>
              : !s.found ? <span className="lv-warning"> · ระบบไม่ได้จดว่าเป็นชิ้นไหนของโรงงานนั้น (ส่งมาก่อนมีปุ่มนี้ หรือรอบนั้นถูกลบแล้ว)</span> : null}</>}
      </div>);
    // item 258: the answer pasted at a 📝 gate, made from the piece above (what waited there for it)
    if (s.kind === "paste") return (
      <div key={i} className="path-step start">
        <div className="peek-line"><b>📝 วางคำตอบที่ {s.gate}</b>{s.by && <span className="muted small"> โดย {s.by}</span>}</div>
        {files(s.items, [])}{data(s)}
      </div>);
    if (s.kind === "gone") return <div key={i} className="path-cross small lv-warning">⋯ {s.why} · ก่อนหน้านี้ดูไม่ได้</div>;
    // item 255 (owner 3 Dec 2026: "ถ้างานเข้ากล่องแบ๊คอัพ แล้วรีกลับมา จะไม่สามารถดู "เส้นทาง" ของมันได้อีกเลย"): the runs
    // above were cleared away; what is above was saved with the copy when it was kept
    if (s.kind === "saved") return (
      <div key={i} className="path-cross small" title="รอบรันเดิมถูกเคลียร์ออกจากฐานข้อมูลแล้ว ระบบจึงแสดงเส้นทางที่จดไว้ตอนชิ้นนี้เข้ากล่อง (ไม่มี log)">
        🗄 ข้างบนคือเส้นทางที่บันทึกไว้ตอนเข้า <b>{s.label}</b>{s.at ? ` เมื่อ ${when(s.at)}` : ""} · รอบรันเดิมถูกเคลียร์ไปแล้ว</div>);
    return <Fragment key={i}>{head}<Station s={s} i={n++} files={files} data={data} go={s.saved ? undefined : go}
      onSide={(p) => setStack((x) => [...x, { runId: s.run_id, packet: p }])} openLog={(s) => s.log && setReading({
        file: { name: `log ของ ${s.label} ครั้งที่ ${s.log.attempt}.txt`, sha256: s.log.sha256 }, got: [] })} /></Fragment>;
  });
  const t = path?.total;
  return createPortal(
    <div className="modal-back" onClick={(e) => { e.stopPropagation(); onClose(); }}>
      <div className="modal wide peek-read path-dialog" onClick={(e) => e.stopPropagation()}>
        <div className="peek-read-head path-top">
          {stack.length > 1 && <button onClick={() => setStack((x) => x.slice(0, -1))} title="กลับไปเส้นทางก่อนหน้า">← กลับ</button>}
          <h3>{tree ? "🌳 Family tree ของชิ้นงานนี้" : "🧭 เส้นทางของชิ้นงานนี้"}</h3>
          {(tree || treeAt) && <button onClick={() => setTree((x) => !x)}
            title={tree ? "กลับไปดูเส้นทางที่ชิ้นนี้เดินมา" : "ดูทั้งตระกูล: ข่าวแม่แตกเป็นกี่ชิ้น แต่ละชิ้นตอนนี้อยู่ไหน ข้ามโรงงานด้วย"}>
            {tree ? "🧭 เส้นทาง" : "🌳 Family tree"}</button>}
          <button onClick={onClose} title="ปิดหน้าต่างนี้ (กด Esc ก็ได้)">✕ ปิด</button>
        </div>
        {tree && treeAt ? <FamilyTree flow={treeAt.flow} piece={treeAt.piece}
          open={(flow, piece) => { setTree(false); setStack((x) => [...x, { flow, piece }]); }} /> : <>
        {t && <div className="small muted path-total">
          {t.stations.toLocaleString()} สถานี{t.factories > 1 ? ` · ${t.factories} โรงงาน` : ""}
          {t.again > 0 ? ` · ผ่านกล่องเดิมซ้ำ ${t.again} ครั้ง (ถูกส่งกลับมาแก้)` : ""}
          {t.tokens > 0 ? ` · 🪙 ทั้งเส้น ${tokText(t.tokens)}` : ""}{t.seconds > 0 ? ` · ⏱ ${secText(t.seconds)}` : ""}
          {" · "}เรียงจากต้นทางลงมาถึงชิ้นนี้ กดชื่อไฟล์เพื่ออ่านว่าสถานีนั้นทำอะไรออกมา</div>}
        {!got || got.key !== key ? <div className="muted">กำลังไล่เส้นทาง…</div>
          // a Server started before this route existed answers "Not Found" (live vite reaches the page first)
          : !path ? <div className="form-error">ไล่เส้นทางไม่ได้: {got.error === "Not Found" || got.error === "ไม่รู้จักคำขอนี้"
            ? "Server ยังเป็นรุ่นก่อนมีปุ่มนี้ ต้องเปิด Server ใหม่ก่อน" : got.error}</div>
          : <div className="path-list">
            {path.note && <div className="path-cross small">⏸ {path.note}</div>}
            {path.steps.length === 0 && !path.note && <div className="muted small">ไม่มีสถานีให้ไล่</div>}
            {path.cut && <div className="path-cross small lv-warning">⋯ เส้นทางยาวเกิน 300 สถานี แสดงเฉพาะ 300 สถานีล่าสุด</div>}
            {body}
          </div>}
        </>}
      </div>
      {reading && <FileRead file={reading.file} got={reading.got} onClose={() => setReading(null)} />}
      <ImageViewer item={picture} onClose={() => setPicture(null)} />
    </div>, document.body);
}

function Station({ s, i, files, data, go, onSide, openLog }: {
  s: Box; i: number; files: (items: Item[], before: Item[]) => React.ReactNode; data: (s: Box) => React.ReactNode;
  go?: (p: PieceAt) => void; onSide: (packet: string) => void; openLog: (s: Box) => void;
}) {
  const [word, cls] = STATUS[s.status] ?? [s.status, "muted"];
  return (
    <div className={`path-step${s.status === "DONE" ? "" : " off"}`}>
      <div className="peek-line">
        <span className="path-n">{num(i)}</span>
        {go ? <button className="link" onClick={() => go({ flow: s.flow, run_id: s.run_id, node: s.box, label: s.label })}
          title={`เลื่อนผังไปที่กล่อง ${s.label}`}><b>{s.label}</b></button> : <b>{s.label}</b>}
        <span className={`small ${cls}`}>{word}</span>
        {s.round > 1 && <span className="badge warn small" title="เรื่องนี้ถูกส่งกลับมาที่กล่องนี้อีกครั้ง">รอบที่ {s.round} ที่ผ่านกล่องนี้</span>}
        {s.attempt > 1 && <span className="small lv-warning" title="ลองใหม่ในงานเดียวกัน (พังแล้วทำซ้ำ)">ลอง {s.attempt} ครั้ง</span>}
        {s.metrics?.seconds != null && <span className="muted small">⏱ {secText(s.metrics.seconds)}</span>}
        {!!s.metrics?.tokens && <span className="muted small">🪙 {tokText(s.metrics.tokens)}</span>}
        {s.out_port && <span className={`small ${s.on_fail ? "lv-error" : "muted"}`}>ออกทาง {s.out_port}</span>}
        {s.log && <button className="link small" onClick={() => openLog(s)}>ดู log</button>}
      </div>
      {s.error && <pre className="small lv-error path-error">{s.error.slice(0, 600)}</pre>}
      {files(s.items, s.got_items)}
      {!s.items.length && <span className="muted small">สถานีนี้ไม่มีไฟล์ของตัวเอง (ส่งข้อมูลต่ออย่างเดียว)</span>}
      {data(s)}
      {s.side.length > 0 && (
        <div className="small path-side">
          <span className="muted">รับของทางอื่นด้วย:</span>
          {s.side.map((x) => (
            <span key={x.packet}> · ช่อง <b>{x.port}</b>{x.from ? <> จาก {x.from}</> : null}{" "}
              {x.missing || s.saved ? <span className="muted">{x.missing ? "(ถูกลบแล้ว)" : "(รอบเดิมถูกเคลียร์แล้ว)"}</span>
                : <button className="link" onClick={() => onSide(x.packet)} title="ไล่เส้นทางของชิ้นนี้แทน (กด ← กลับ เพื่อกลับมา)">🧭 ดูทางของชิ้นนี้</button>}</span>
          ))}
          {s.side_more > 0 && <span className="muted"> · และอีก {s.side_more.toLocaleString()} ชิ้น</span>}
        </div>
      )}
    </div>
  );
}
