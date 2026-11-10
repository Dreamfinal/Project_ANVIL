import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api, type BoxPiece } from "./api";
import { ImageThumb, ImageViewer, isImage } from "./ImageView";

/** The work a box finished in the run being watched (owner 9 Nov 2026: "งานเสร็จ ฉันจะต้องดูได้ … เอาเม้าท์ไปชี้แล้ว
 *  ดูได้ว่ามันเป็นยังไง … มันต้องดูได้ทุกสถานี"): point at the box's counters to see every piece it made, which
 *  way it went, the score the next box gave and the start of its file; click a file to read it in full. */
export default function DonePeek({ runId, box, done, children }: { runId: string; box: string; done: number; children: React.ReactNode }) {
  const anchor = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  const [pieces, setPieces] = useState<BoxPiece[] | null>(null);
  const [err, setErr] = useState("");
  const [heads, setHeads] = useState<Record<string, string>>({});
  const [reading, setReading] = useState<{ name: string; sha256: string; text: string | null; added: string | null; whole: boolean } | null>(null);
  const [picture, setPicture] = useState<{ name: string; sha256: string; size: number } | null>(null);
  const loadedFor = useRef("");
  const closeTimer = useRef<number>();

  // load when first shown, and again when the box has finished more since
  useEffect(() => {
    if (!open || done === 0) return;
    const key = `${runId}|${box}|${done}`;
    if (loadedFor.current === key) return;
    loadedFor.current = key;
    setErr("");
    api.boxResults(runId, box).then(async (ps) => {
      setPieces(ps);
      // the start of what this box itself wrote: its file minus the lines it got (a file that travels the whole
      // flow is long; the part one station added sits deep inside it)
      const firsts: Record<string, string> = {};
      await Promise.all(ps.slice(-6).map(async (p) => {
        const main = mainFile(p);
        if (!main || main.size > 2_000_000) return;
        const [out, inp] = await Promise.all([api.text(main.sha256).catch(() => ""), inputText(p, main.name)]);
        firsts[main.sha256] = addedPart(out, inp).slice(0, 1200);
      }));
      setHeads((h) => ({ ...h, ...firsts }));
    }).catch((e) => setErr((e as Error).message));
  }, [open, done, runId, box]);

  const show = () => { window.clearTimeout(closeTimer.current); setOpen(true); };
  const hide = () => { closeTimer.current = window.setTimeout(() => setOpen(false), 250); };
  const read = async (p: BoxPiece, name: string, sha256: string) => {
    setReading({ name, sha256, text: null, added: null, whole: false });
    const [text, inp] = await Promise.all([api.text(sha256).catch((e) => `อ่านไฟล์ไม่ได้: ${(e as Error).message}`), inputText(p, name)]);
    const added = inp ? addedPart(text, inp) : null;
    setReading({ name, sha256, text, added, whole: !added });
  };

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
      {reading && createPortal(
        <div className="modal-back" onClick={() => setReading(null)}>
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
        </div>, document.body)}
      <ImageViewer item={picture} onClose={() => setPicture(null)} />
    </div>
  );
}

/** The text of the file this piece's job got under the same name (or its first text file), or null. */
async function inputText(p: BoxPiece, name: string): Promise<string | null> {
  const ins = (p.input_items ?? []).filter((it) => /\.(md|txt|json|csv)$/i.test(it.name) && it.size < 2_000_000);
  const same = ins.find((it) => it.name === name) ?? ins[0];
  return same ? api.text(same.sha256).catch(() => null) : null;
}

/** What a box added to the file it got: the lines of its output that were not in its input (in order; a gap
 *  where lines it kept were skipped is shown as …). No input = the whole output. */
export function addedPart(out: string, inp: string | null): string {
  if (!inp) return out.trim();
  const have = new Map<string, number>();
  for (const l of inp.split(/\r?\n/)) have.set(l, (have.get(l) ?? 0) + 1);
  const res: string[] = [];
  let skipped = false;
  for (const l of out.split(/\r?\n/)) {
    const n = have.get(l) ?? 0;
    if (n > 0) { have.set(l, n - 1); if (l.trim()) skipped = true; continue; }
    if (skipped && res.length && res[res.length - 1] !== "…") res.push("…");
    skipped = false;
    res.push(l);
  }
  const text = res.join("\n").trim();
  return text || "(สถานีนี้ไม่ได้เขียนอะไรเพิ่มในไฟล์ ส่งต่อไฟล์เดิม)";
}

/** The file worth previewing: the first text file that is not a score file. */
function mainFile(p: BoxPiece) {
  return p.items.find((it) => /\.(md|txt|json|csv)$/i.test(it.name) && !it.name.endsWith(".values.json")) ?? null;
}
