import { useEffect, useMemo, useRef, useState } from "react";
import type { PanelBuild } from "../types";
import { selectedSource } from "./ControlEditor";
import type { Press } from "./usePanel";
import VirtualList, { type VirtualListHandle } from "./VirtualList";
import { compareLines, excerpt, type DocChange, type Piece } from "./wordDiff";

const LINE_H = 18;
type Row = { ln: number } | { gone: string };
type Shown = { change: DocChange | null; press: Press; at: number };

/** a text file to the viewer's computer (the box's name may hold characters a file name cannot) */
function saveMd(name: string, text: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown;charset=utf-8" }));
  a.download = name.replace(/[\\/:*?"<>|]+/g, "-");
  a.click();
  URL.revokeObjectURL(a.href);
}

const draw = (pieces: Piece[]) => pieces.map((p, k) =>
  p.t === "=" ? <span key={k}>{p.s}</span> : <span key={k} className={p.t === "+" ? "tn-ins" : "tn-del"}>{p.s}</span>);

/** AGENTS.md ที่ใช้จริง beside the strips (phase 7 item 204), always on. A press is compared with the text from before
 *  its burst (a drag of one knob is one burst): the changed words stay marked until the next press, lines that went
 *  away stay struck through, and the line above the text says what was pressed, from which value to which. */
export default function LiveDoc({ build, press, label, locked, agentsMd, nowValue, onHide, onPick }: {
  build: PanelBuild | null; press: Press; label: string; locked: boolean; agentsMd: string;
  /** the value a control has now, as the owner reads it */
  nowValue: (id: string) => string | undefined;
  onHide: () => void; onPick: (text: string) => void;
}) {
  const text = build?.text;
  const lines = useMemo(() => (text ?? "").split("\n"), [text]);
  const marked = useMemo(() => {
    const s = new Set<number>();
    for (const [a, z] of build?.marks ?? []) for (let k = a; k <= z; k++) s.add(k - 1);
    return s;
  }, [build]);

  // ---- before → after: the text before the burst began, kept until a new burst
  const prev = useRef<string[] | null>(null);
  const base = useRef<{ lines: string[]; burst: number } | null>(null);
  const seen = useRef(press.n);
  const [shown, setShown] = useState<Shown | null>(null);
  useEffect(() => {
    if (text === undefined) return;
    const old = prev.current;
    prev.current = lines;
    if (!old || press.n === seen.current) return;
    seen.current = press.n;
    if (!base.current || base.current.burst !== press.burst) base.current = { lines: old, burst: press.burst };
    setShown({ change: compareLines(base.current.lines, lines), press, at: Date.now() });
  }, [text]); // eslint-disable-line react-hooks/exhaustive-deps

  const rows = useMemo(() => {
    const out: Row[] = [];
    const gone = shown?.change?.gone ?? [];
    let g = 0;
    for (let i = 0; i < lines.length; i++) {
      while (g < gone.length && gone[g].at === i) out.push({ gone: gone[g++].text });
      out.push({ ln: i });
    }
    while (g < gone.length) out.push({ gone: gone[g++].text });
    return out;
  }, [lines, shown]);
  const heights = useMemo(() => rows.map(() => LINE_H), [rows]);
  const list = useRef<VirtualListHandle>(null);
  useEffect(() => {
    const ch = shown?.change;
    if (!ch) return;
    const first = rows.findIndex((r) => ("gone" in r) || ch.lines.has(r.ln));
    if (first >= 0) requestAnimationFrame(() => list.current?.scrollToIndex(Math.max(0, first - 4)));
  }, [shown]); // eslint-disable-line react-hooks/exhaustive-deps

  // ---- the line above the text: what was pressed, and where the text changed
  const status = (() => {
    if (!shown) return null;
    const p = shown.press, ch = shown.change;
    const what = p.ctrl ? <><b>{p.what}</b> {p.from ?? ""} → <b>{nowValue(p.ctrl) ?? ""}</b></> : <b>{p.what}</b>;
    if (!ch) return <div className="tn-status same">{what} · AGENTS.md ไม่เปลี่ยน (ค่านี้ได้ข้อความเดียวกับค่าเดิม)</div>;
    const nums = [...ch.lines.keys()].map((i) => i + 1);
    const where = [nums.length ? `บรรทัด ${nums.length > 4 ? `${nums[0].toLocaleString()}–${nums[nums.length - 1].toLocaleString()}` : nums.map((n) => n.toLocaleString()).join(", ")}` : "",
      ch.gone.length ? `เอาออก ${(ch.gone.length + ch.goneMore).toLocaleString()} บรรทัด` : ""].filter(Boolean).join(" · ");
    const firstPieces = [...ch.lines.values()].find((ps) => ps.some((x) => x.t !== "="));
    return (
      <div className="tn-status">
        {what} · {where}
        {firstPieces ? <span className="ex">{draw(excerpt(firstPieces))}</span>
          : ch.gone[0] ? <span className="ex"><span className="tn-del">{ch.gone[0].text.slice(0, 120)}</span></span> : null}
      </div>
    );
  })();

  const [picked, setPicked] = useState<{ text: string; ok: boolean } | null>(null);
  const [big, setBig] = useState(false);
  const fresh = shown && Date.now() - shown.at < 1500;
  return (
    <aside className={`tn-doc${big ? " big" : ""}`} aria-label="AGENTS.md ที่ Agent จะได้รับ">
      <div className="tn-dhead">
        <div className="tn-dtitle">
          <span className="tn-live">สด</span><b>AGENTS.md ที่ Agent จะได้รับ</b>
          <span>{lines.length.toLocaleString()} บรรทัด · {(build?.chars ?? 0).toLocaleString()} ตัวอักษร</span>
          <span className="grow" />
          <button className="link small" disabled={!text} onClick={() => saveMd(`AGENTS (ที่ใช้จริง · ${label}).md`, text ?? "")}>⬇ ดาวน์โหลด</button>
          <button className="link small tn-narrow-only" onClick={() => setBig((b) => !b)}>{big ? "ย่อลง" : "ขยาย"}</button>
          <button className="link small" onClick={onHide} title="ซ่อนข้อความ (แผงเปิดเร็วขึ้นเมื่อมีปุ่มเป็นหมื่น)">ซ่อน</button>
        </div>
        {status ?? <div className="tn-status same">ยังไม่ได้ปรับ · หมุนหรือกดปุ่มทางซ้าย แล้วประโยคที่เปลี่ยนจะขึ้นสีส้มตรงนี้ (คำเดิมขีดฆ่าแดง)</div>}
        {!locked && (picked ? (
          <div className={`ps-pick${picked.ok ? "" : " bad"}`}>
            <span className="ps-pick-text">เลือกไว้: <q>{picked.text.length > 90 ? `${picked.text.slice(0, 90)}…` : picked.text}</q></span>
            {picked.ok
              ? <button className="primary" onClick={() => { onPick(picked.text); setPicked(null); }}>🎛 ทำเป็นปุ่ม</button>
              : <span className="small">ข้อความนี้มาจากปุ่มบนแผง ไม่ใช่คำสั่งเดิม · เลือกส่วนที่ไม่มีพื้นสีเหลือง</span>}
            <button className="link small" onClick={() => { setPicked(null); window.getSelection()?.removeAllRanges(); }}>ยกเลิก</button>
          </div>
        ) : <div className="small muted">✋ ลากคลุมประโยคไหนก็ได้ แล้วกด “ทำเป็นปุ่ม” · <span className="from-panel">พื้นเหลือง</span> = มาจากแผง</div>)}
      </div>
      <div className="tn-dbody" onMouseUp={(e) => {
        if (locked) return;
        const t = selectedSource(e.currentTarget, lines).trim();
        if (t) setPicked({ text: t, ok: agentsMd.replace(/\r\n?/g, "\n").includes(t) });
      }}>
        {text === undefined ? <div className="muted small" style={{ padding: 12 }}>กำลังประกอบ AGENTS.md…</div> : (
          <VirtualList ref={list} heights={heights} render={(i) => {
            const r = rows[i];
            if ("gone" in r) return <div className="md-line tn-gone"><span className="ln">ลบ</span>{r.gone}</div>;
            const pieces = shown?.change?.lines.get(r.ln);
            if (pieces) {
              return <div className={`md-line tn-chg${fresh ? " pulse" : ""}`} key={`c${shown!.at}`} data-ln={r.ln}><span className="ln">{r.ln + 1}</span>{draw(pieces)}</div>;
            }
            return <div className={`md-line${marked.has(r.ln) ? " from-panel" : ""}`} data-ln={r.ln}><span className="ln">{r.ln + 1}</span>{lines[r.ln]}</div>;
          }} />
        )}
      </div>
    </aside>
  );
}
