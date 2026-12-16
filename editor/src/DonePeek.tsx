import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api, type BoxPiece } from "./api";
import FileRead, { addedPart, inputText, textFile } from "./FileRead";
import { ImageThumb, ImageViewer, isImage } from "./ImageView";
import PathDialog from "./PathDialog";

/** The work a box finished in the run being watched (owner 9 Nov 2026: "งานเสร็จ ฉันจะต้องดูได้ … เอาเม้าท์ไปชี้แล้ว
 *  ดูได้ว่ามันเป็นยังไง … มันต้องดูได้ทุกสถานี"): point at the box's counters to see every piece it made, which
 *  way it went, the score the next box gave and the start of its file; click a file to read it in full.
 *  Of every run the board adds up (phase 8 item 275): the counter is their sum, so the list is too. */
export default function DonePeek({ runIds, box, done, children }: { runIds: string[]; box: string; done: number; children: React.ReactNode }) {
  const anchor = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  const [pieces, setPieces] = useState<(BoxPiece & { run_id: string })[] | null>(null);
  const [err, setErr] = useState("");
  const [heads, setHeads] = useState<Record<string, string>>({});
  const [reading, setReading] = useState<{ file: { name: string; sha256: string }; got: BoxPiece["input_items"] } | null>(null);
  const [path, setPath] = useState<{ runId: string; packet: string } | null>(null);
  const [picture, setPicture] = useState<{ name: string; sha256: string; size: number } | null>(null);
  const loadedFor = useRef("");
  const closeTimer = useRef<number>();

  const runKey = runIds.join(",");
  // load when first shown, and again when the box has finished more since
  useEffect(() => {
    if (!open || done === 0) return;
    const key = `${runKey}|${box}|${done}`;
    if (loadedFor.current === key) return;
    loadedFor.current = key;
    setErr("");
    Promise.all(runKey.split(",").map((r) => api.boxResults(r, box).then((ps) => ps.map((p) => ({ ...p, run_id: r }))))).then(async (lists) => {
      const ps = lists.flat();
      setPieces(ps);
      // the start of what this box itself wrote: its file minus the lines it got (a file that travels the whole
      // flow is long; the part one station added sits deep inside it)
      const firsts: Record<string, string> = {};
      await Promise.all(ps.slice(-6).map(async (p) => {
        const main = mainFile(p);
        if (!main || main.size > 2_000_000) return;
        const [out, inp] = await Promise.all([api.text(main.sha256).catch(() => ""), inputText(p.input_items ?? [], main.name)]);
        firsts[main.sha256] = addedPart(out, inp).slice(0, 1200);
      }));
      setHeads((h) => ({ ...h, ...firsts }));
    }).catch((e) => setErr((e as Error).message));
  }, [open, done, runKey, box]);

  const show = () => { window.clearTimeout(closeTimer.current); setOpen(true); };
  const hide = () => { closeTimer.current = window.setTimeout(() => setOpen(false), 250); };
  const read = (p: BoxPiece, name: string, sha256: string) => setReading({ file: { name, sha256 }, got: p.input_items ?? [] });

  const r = anchor.current?.getBoundingClientRect();
  return (
    <div ref={anchor} className="done-peek nodrag" onMouseEnter={show} onMouseLeave={hide}
      onClick={(e) => { e.stopPropagation(); setOpen(true); }}>
      {children}
      {open && done > 0 && r && createPortal(
        <div className="peek-pop nowheel" style={{ left: Math.min(r.left, window.innerWidth - 440), top: Math.min(r.bottom + 4, window.innerHeight - 120) }}
          onMouseEnter={show} onMouseLeave={hide}>
          <div className="peek-head">งานที่เสร็จ {done} ชิ้น · ชี้หรือกดชื่อไฟล์เพื่ออ่านทั้งไฟล์</div>
          {err && <div className="form-error">{err}</div>}
          {!pieces && !err && <div className="muted small">กำลังโหลด…</div>}
          {pieces?.length === 0 && <div className="muted small">ยังไม่มีไฟล์ (งานที่ส่งของผ่านไปเฉยๆ ไม่มีไฟล์ของตัวเอง)</div>}
          {pieces?.slice().reverse().map((p) => {
            const main = mainFile(p);
            return (
              <div key={p.packet} className="peek-piece">
                <div className="peek-line">
                  <span className="badge">→ {p.out_port}</span>
                  {p.score != null
                    ? <span className={`badge ${p.score < 50 ? "warn" : "ok-soft"}`} title={`คะแนนที่${p.scored_by ? ` ${p.scored_by}` : "กล่องถัดไป"}ให้`}>★ {Math.round(p.score)}</span>
                    : <span className="badge" title="ยังไม่มีกล่องตรวจให้คะแนนชิ้นนี้">ยังไม่ถูกตรวจ</span>}
                  {p.metrics && <span className="muted small">⏱ {Math.round((p.metrics.seconds ?? 0) / 60 * 10) / 10} นาที · 🪙 {Math.round((p.metrics.tokens ?? 0) / 1000)}k</span>}
                  {p.trace && <span className="muted small">เรื่อง {p.trace.slice(-6)}</span>}
                  <button className="link small" onClick={() => setPath({ runId: p.run_id, packet: p.packet })}
                    title="ชิ้นนี้ผ่านสถานีไหนมาบ้าง ตั้งแต่ต้นทาง (ข้ามโรงงานด้วย) และแต่ละสถานีทำอะไรออกมา">🧭 ดูเส้นทาง</button>
                </div>
                {p.items.filter((it) => !it.name.endsWith(".values.json")).map((it) => isImage(it.name)
                  ? <ImageThumb key={it.sha256 + it.name} item={it} onOpen={setPicture} />
                  : <button key={it.sha256 + it.name} className="link peek-file" onClick={() => read(p, it.name, it.sha256)}>📄 {it.name}</button>)}
                {main && heads[main.sha256] && <>
                  {p.input_items?.length > 0 && <div className="muted small">ส่วนที่สถานีนี้เขียนเพิ่ม:</div>}
                  <pre className="peek-text">{heads[main.sha256]}{heads[main.sha256].length >= 1200 ? " …" : ""}</pre>
                </>}
              </div>
            );
          })}
        </div>, document.body)}
      {reading && <FileRead file={reading.file} got={reading.got} onClose={() => setReading(null)} />}
      {path && <PathDialog runId={path.runId} packet={path.packet} onClose={() => setPath(null)} />}
      <ImageViewer item={picture} onClose={() => setPicture(null)} />
    </div>
  );
}

/** The file worth previewing: the first text file that is not a score file. */
function mainFile(p: BoxPiece) {
  return p.items.find(textFile) ?? null;
}
