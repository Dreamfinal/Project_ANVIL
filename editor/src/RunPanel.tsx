import { memo, useEffect, useState } from "react";
import { EXAMPLE_FILE, api, type BoxLogs, type BoxRolls, type LogRef, type ReadCheck, type ResultItem, type RunStatus,
  type PieceAt, type RunWhere, type WhereKind, type WherePiece } from "./api";
import { scoreText, secText, sizeText, tokText } from "./model";
import StartWorker from "./StartWorker";
import { ImageThumb, ImageViewer, isImage } from "./ImageView";
import PathDialog from "./PathDialog";
import { TEAM } from "./team/mode";
import type { FileRef } from "./types";

type Props = {
  run: RunStatus; portLabel: (key: string) => string; boxLabel: (id: string) => string; onClose: () => void;
  /** "ใช้ผลนี้เป็นตัวอย่าง": copy a result file into the example files of the box that made it;
   *  returns what happened, in words, or null when that box cannot take examples */
  useAsExample?: (box: string, item: FileRef) => Promise<string>;
  canTakeExamples?: (box: string) => boolean;
  /** numbers on boxes: this run, or every run of the flow (flowRuns = how many) */
  statsMode?: "run" | "all"; setStatsMode?: (m: "run" | "all") => void; flowRuns?: number | null;
  /** "ดูแฟ้มใน 6.4" (phase 7 item 116): open a store at the very piece a failed job left there */
  openPiece?: (node: string, piece: string) => void;
  /** 📍 a press on a piece of the "ชิ้นงานอยู่ที่ไหน" list: the board goes to its box (another factory: opens it first) */
  goToPiece?: (p: PieceAt) => void;
};

/** the first line of a long error, short enough for one row (the whole text is on hover) */
const firstLine = (e: string) => { const l = (e.split("\n").find((x) => x.trim()) ?? "").trim(); return l.length > 160 ? `${l.slice(0, 160)}…` : l; };

/** What failed while the window is open (phase 7 item 116, 17 Nov 2026: 6.2 showed "พัง 1" and 6.4 looked empty until
 *  the window was closed): the try that comes next and why the last one failed, then, once a box gives up, after how
 *  many tries, why, and where the Server put its files, with a button to that very piece. Only what the Server says. */
function Failing({ run, openPiece }: { run: RunStatus; openPiece?: (node: string, piece: string) => void }) {
  const again = run.retrying ?? [];
  const gave = (run.errors ?? []).filter((e) => e.tries != null);
  if (!again.length && !gave.length) return null;
  return (
    <div className="fail-strip small">
      {again.map((r) => (
        <div key={r.job_id} className="fail-row" title={r.error}>
          <span className="lv-warning">🔁 {r.label}: {r.doing ? "กำลังลองครั้งที่" : "รอลองครั้งที่"} {r.try} จาก {r.max}</span>
          <span className="muted"> · ครั้งก่อนพังเพราะ {firstLine(r.error)}</span>
        </div>
      ))}
      {gave.map((e) => {
        const w = e.went;
        const stores = (w?.to ?? []).filter((x) => x.kind === "store");
        const others = (w?.to ?? []).filter((x) => x.kind !== "store");
        return (
          <div key={e.job_id ?? e.label} className="fail-row" title={e.error}>
            <b className="lv-error">⛔ {e.label} ล้มเหลวหลังลอง {e.tries} ครั้ง</b>
            <span className="muted"> · เหตุ: {firstLine(e.error)}</span>
            {w && w.port == null && <div className="fail-to muted">แฟ้มค้างที่กล่อง {e.label} · กล่องนี้ยังไม่ได้เลือก "⚠ ทางของงานพัง" (ตั้งได้ที่แผงขวาของกล่อง)</div>}
            {w && w.port != null && !w.to?.length && <div className="fail-to lv-warning">ส่งออกทาง "{w.port_name}" แล้ว แต่ไม่ถึงปลายทาง (ท่อปิดอยู่ หรือวนเกินเพดาน)</div>}
            {stores.map((x) => (
              <div key={x.packet} className="fail-to">
                ✅ เก็บแฟ้มใน {x.label} พักงานแล้ว (ทาง "{w!.port_name}")
                {openPiece && <button className="small" onClick={() => openPiece(x.node, x.packet)}>ดูแฟ้มใน {x.label}</button>}
              </div>
            ))}
            {others.map((x) => (
              <div key={x.packet} className="fail-to">
                {x.kind === "here" ? `⏸ รอที่ช่อง "${w!.port_name}" ของ ${x.label} (ปลายทางอยู่นอกรอบนี้)` : `➡ ส่งต่อไป ${x.label} แล้ว (ทาง "${w!.port_name}")`}
              </div>
            ))}
          </div>
        );
      })}
    </div>
  );
}

/** 📍 where each piece is, in words (one row: one story at one place) */
const WHERE_TEXT: Record<WhereKind, (p: WherePiece) => string> = {
  failed: () => "⛔ พังค้างที่กล่องนี้",
  held: () => "⏸ หยุดไว้ ยังไม่ได้ทำ (รันต่อได้)",
  cancelled: () => "✖ ยกเลิกตอนรอกล่องนี้",
  doing: () => "⚙ กำลังทำ",
  queued: () => "⏳ รอเครื่องมาทำ",
  join: () => "⏳ รอของอีกขาให้ครบ",
  gate: () => "⏳ รออยู่ที่เกตนี้",
  parked: (p) => `📦 คาไว้ รอเข้า ${p.to.join(", ")}${p.why && WHY[p.why] ? ` (${WHY[p.why]})` : ""}`,
  sent: () => "📨 ส่งไปถึงแล้ว รอที่ช่องรับนี้ (ยังไม่มีรอบไหนหยิบไปทำ)",
  store: (p) => `📥 เก็บไว้ในกล่องเก็บของ${p.why ? ` · 🎫 ${p.why}` : ""}`,
  result: (p) => `✅ ถึงปลายทาง${p.port ? ` (ออกทาง "${p.port}")` : ""}`,
};
const WHY: Record<string, string> = { OUT_OF_RANGE: "อยู่นอกช่วงที่รัน", VALVE_CLOSED: "วาล์วปิด", BOX_FULL: "กล่องรับครบเพดานแล้ว", SENT_IN: "ปล่อยออกจากกล่องเก็บของ" };
const KIND_SHORT: Record<WhereKind, string> = { failed: "⛔ พัง", held: "⏸ หยุดไว้", cancelled: "✖ ยกเลิก", doing: "⚙ กำลังทำ", queued: "⏳ รอเครื่อง",
  join: "⏳ รอของอีกขา", gate: "⏳ รอที่เกต", parked: "📦 คาไว้", sent: "📨 ส่งไปโรงงานอื่น", store: "📥 เก็บไว้", result: "✅ ถึงปลายทาง" };
const groupText = (label: string) => (label.startsWith("กรุ๊ป") ? label : `กรุ๊ป ${label}`);
/** rows drawn at first in the 📍 list, then this many more per click */
const WHERE_PAGE = 20;

/** 📍 ชิ้นงานอยู่ที่ไหน (owner 26 Nov 2026: "ตอนที่รันจบ (หรือหยุด) ชิ้นงานแต่ละชิ้นคาอยู่กล่องไหน", ชิ้นที่ 1 อยู่ โรงงาน AAA ·
 *  กรุ๊ป 3 · กล่อง 3.7, and a press on it takes the board to that box): once the run is over, read from the Server
 *  (stock.run_where) each time what it counts moves. Only what the Server says; nothing is worked out here. */
function Whereabouts({ run, goToPiece }: { run: RunStatus; goToPiece?: (p: PieceAt) => void }) {
  const over = run.state === "finished" || run.state === "stopped" || run.state === "cancelled";
  const j = run.jobs;
  const key = over ? [run.run_id, run.state, j.DONE, j.FAILED, j.DEAD, j.HELD, j.CANCELLED, run.results, run.dropped].join("|") : null;
  const [where, setWhere] = useState<{ key: string; got: RunWhere | null; error?: string } | null>(null);
  const [open, setOpenState] = useState(() => { try { return localStorage.getItem("anvil.runpanel.where") !== "0"; } catch { return true; } });
  const setOpen = (v: boolean) => { setOpenState(v); try { localStorage.setItem("anvil.runpanel.where", v ? "1" : "0"); } catch { /* ignore */ } };
  const [shown, setShown] = useState(WHERE_PAGE);
  useEffect(() => {
    if (!key) return;
    let gone = false;
    api.runWhere(run.run_id).then((got) => { if (!gone) setWhere({ key, got }); })
      .catch((e: Error) => { if (!gone) setWhere({ key, got: null, error: e.message }); });
    return () => { gone = true; };
  }, [key, run.run_id]);
  useEffect(() => setShown(WHERE_PAGE), [run.run_id]);
  if (!over || !where || !where.key.startsWith(`${run.run_id}|`)) return null;
  // a Server started before this list existed answers "Not Found" (the team route: "ไม่รู้จักคำขอนี้"): nothing to
  // show until it starts again with it · local to this list (the page is live vite, the Server restarts only when free)
  if (!where.got && (where.error === "Not Found" || where.error === "ไม่รู้จักคำขอนี้")) return null;
  if (!where.got) return <div className="where-strip small muted">📍 อ่านไม่ได้ว่าชิ้นงานอยู่ที่ไหน: {where.error}</div>;
  const rows = where.got.pieces;
  if (!rows.length) return <div className="where-strip small muted">📍 ไม่มีชิ้นงานของรอบนี้คาอยู่ที่ไหนแล้ว</div>;
  const kinds = new Map<WhereKind, number>();
  for (const p of rows) kinds.set(p.kind, (kinds.get(p.kind) ?? 0) + p.count);
  const stories = new Set(rows.map((p) => `${p.flow}|${p.trace}`)).size;
  return (
    <div className="where-strip small">
      <button className="link where-head" onClick={() => setOpen(!open)} title={open ? "ซ่อนรายการ" : "ดูทีละชิ้น กดที่ชิ้นไหน ผังจะเลื่อนไปที่กล่องนั้น"}>
        {open ? "▾" : "▸"} 📍 ชิ้นงานอยู่ที่ไหน{run.state === "finished" ? "ตอนจบ" : "ตอนหยุด"} · {stories.toLocaleString()} ชิ้น
      </button>
      <span className="muted"> · {[...kinds].map(([k, n]) => `${KIND_SHORT[k]} ${n.toLocaleString()}`).join(" · ")}</span>
      {open && <>
        {rows.slice(0, shown).map((p, i) => {
          const place = [`โรงงาน ${p.flow}`, ...p.groups.map((g) => groupText(g.label)),
            `${p.kind === "gate" || p.kind === "store" || p.kind === "sent" ? "" : "กล่อง "}${p.label}`].join(" · ");
          return (
            <div key={`${p.run_id}|${p.trace}|${p.kind}|${p.node}|${i}`} className="where-row">
              <button className="link" onClick={() => goToPiece?.(p)} disabled={!goToPiece}
                title={`กดเพื่อเลื่อนผังไปที่ ${p.label}${p.trace ? ` · เรื่อง ${p.trace.slice(-6)}` : ""}`}>
                <b>{p.n ? `ชิ้นที่ ${p.n}` : "ชิ้นงาน"}</b> อยู่ {place}
              </button>
              <span className={p.kind === "failed" ? "lv-error" : p.kind === "result" ? "lv-ok" : "muted"}>
                {" "}{WHERE_TEXT[p.kind](p)}{p.count > 1 ? ` × ${p.count.toLocaleString()}` : ""}</span>
            </div>
          );
        })}
        {rows.length > shown && (
          <button className="link small" onClick={() => setShown((n) => n + WHERE_PAGE)}>
            แสดงอีก {Math.min(WHERE_PAGE, rows.length - shown)} แถว (เหลือ {rows.length - shown})</button>
        )}
        {where.got.more > 0 && <div className="muted">และอีก {where.got.more.toLocaleString()} แถวที่ไม่ได้แสดง</div>}
      </>}
    </div>
  );
}

const STATE: Record<RunStatus["state"], string> = {
  running: "กำลังรัน", waiting: "รอที่เกต", finished: "เสร็จแล้ว", cancelled: "ยกเลิกแล้ว",
  stopping: "กำลังหยุด", stopped: "หยุดแล้ว",
};
/** the other factories of a run group (phase 7 10F) */
const GROUP_STATE: Record<string, string> = { running: "กำลังทำ", stopped: "หยุดแล้ว", cancelled: "ยกเลิกแล้ว", finished: "เสร็จแล้ว" };
const kTok = (n: number) => (n >= 1e6 ? `${(n / 1e6).toFixed(2).replace(/\.?0+$/, "")} ล้าน` : n >= 1000 ? `${Math.round(n / 1000)}k` : String(n));
function Target({ name, v, max, text }: { name: string; v: number; max: number; text: string }) {
  const p = Math.min(100, (v / max) * 100);
  return <span className="target">{name} <span className={`bar sm${p >= 85 ? " hot" : ""}`}><div style={{ width: `${p}%` }} /></span> {text}</span>;
}

/** a requirement as people read it: py:PIL → แพ็กเกจ Python PIL */
/** results and log rows drawn at first, then this many more per click (phase 7 item 154): a run has up to 1,000
 *  results here (the Server's default, 10,000 at most), and every one was drawn with its files at once */
const PAGE = 50;

const need = (t: string) => (t.startsWith("py:") ? `แพ็กเกจ Python ${t.slice(3)}` : t === "codex" || t === "claude" ? `${t} CLI` : `แท็ก ${t}`);

function RunPanel({ run, portLabel, boxLabel, onClose, useAsExample, canTakeExamples,
  statsMode = "run", setStatsMode, flowRuns, openPiece, goToPiece }: Props) {
  const [results, setResults] = useState<ResultItem[] | null>(null);
  const [shown, setShown] = useState(PAGE);  // results drawn
  const [logsShown, setLogsShown] = useState<Record<string, number>>({});  // log rows drawn, per box
  const [mini, setMiniState] = useState(() => { try { return localStorage.getItem("anvil.runpanel.full") !== "1"; } catch { return true; } });
  const setMini = (v: boolean) => { setMiniState(v); try { localStorage.setItem("anvil.runpanel.full", v ? "0" : "1"); } catch { /* ignore */ } };
  const [used, setUsed] = useState<Record<string, string>>({});
  const asExample = async (key: string, box: string, it: FileRef) => {
    if (!useAsExample) return;
    setUsed((u) => ({ ...u, [key]: "กำลังเพิ่ม…" }));
    let msg: string;
    try { msg = await useAsExample(box, it); } catch (e) { msg = `เพิ่มไม่สำเร็จ: ${(e as Error).message}`; }
    setUsed((u) => ({ ...u, [key]: msg }));
  };
  const [checks, setChecks] = useState<ReadCheck[]>([]);
  const [logs, setLogs] = useState<BoxLogs[]>([]);
  const [rolls, setRolls] = useState<BoxRolls[]>([]);
  const [viewing, setViewing] = useState<{ title: string; log: LogRef; text: string | null; file: string } | null>(null);
  const [picture, setPicture] = useState<{ name: string; sha256: string; size: number } | null>(null);
  const [path, setPath] = useState<string | null>(null);  // 🧭 ดูเส้นทาง of this result (phase 7 item 200)
  const errors = run.errors ?? [];
  const waitingFor = run.waiting_for ?? [];
  const open = async () => {
    const [r, c, l, ro] = await Promise.all([api.runResults(run.run_id), api.readChecks(run.run_id).catch(() => []),
      api.runLogs(run.run_id).catch(() => []), api.runRolls(run.run_id).catch(() => [] as BoxRolls[])]);
    setChecks(c); setLogs(l); setRolls(ro); setResults(r); setShown(PAGE); setLogsShown({});
  };
  const showLog = async (title: string, log: LogRef, file = "log.txt") => {
    setViewing({ title, log, text: null, file });
    try { const text = await api.text(log.sha256); setViewing({ title, log, text, file }); }
    catch (e) { setViewing({ title, log, text: `เปิดไฟล์ไม่ได้: ${(e as Error).message}`, file }); }
  };
  const j = run.jobs;
  const total = Object.values(j).reduce((a, n) => a + (n ?? 0), 0);
  const done = j.DONE ?? 0;
  const bad = (j.FAILED ?? 0) + (j.DEAD ?? 0);
  const ser = run.series;
  const held = j.HELD ?? 0;
  const pct = ser && !ser.waiting && ser.total ? Math.round((ser.finished / ser.total) * 100)
    : total ? Math.round(((done + bad + (j.CANCELLED ?? 0)) / total) * 100) : 0;
  const goes = run.state === "running" || run.state === "waiting";
  const t = ser?.targets ?? {};
  const mm = ser ? Math.floor(ser.minutes) : 0;
  const ss = ser ? Math.floor((ser.minutes % 1) * 60) : 0;
  // golden triangle of the whole run: tokens of finished jobs, and what failed tries cost
  const all = Object.values(run.stats ?? {});
  const tokens = all.reduce((a, s) => a + (s.tokens?.sum ?? 0), 0);
  // owner 12 Nov 2026: "ตรงนี้นายมีบอก token รวม แต่นายลืมบอกเวลารวมอะ": start of the run → now (still going) or its last job
  const work = all.reduce((a, s) => a + (s.seconds?.sum ?? 0), 0);
  const timeTitle = `เวลารวมของรอบนี้ ตั้งแต่เริ่มรอบ${goes ? "จนถึงตอนนี้" : "จนงานสุดท้ายเสร็จ"}`
    + (work > 0 ? ` · ถ้านับเวลาทำงานทุกกล่องบวกกัน ${secText(work)} (หลายงานทำพร้อมกันได้ จึงมากกว่าเวลาจริง)` : "");
  const timeChip = run.elapsed != null && (done + bad > 0 || goes) ? <span title={timeTitle}>⏱ {secText(run.elapsed)}</span> : null;
  const lost = all.reduce((a, s) => ({ tries: a.tries + (s.wasted?.tries ?? 0), tokens: a.tokens + (s.wasted?.tokens ?? 0),
    seconds: a.seconds + (s.wasted?.seconds ?? 0) }), { tries: 0, tokens: 0, seconds: 0 });

  // phase 7 item 5: a team member's run goes only to that member's machine, with their Codex quota
  const by = run.by ? <span className="muted small" title={`รันบนเครื่องของ ${run.by.name} เท่านั้น ใช้โควตา Codex ของ ${run.by.name}`}>
    👤 {run.mine ? "รอบของคุณ" : `รันโดย ${run.by.name}`} · โควตา Codex ของ{run.mine ? "คุณ" : ` ${run.by.name}`}</span>
    // 🛡 a แอดมิน's run on the machines they picked: those machines' quota
    : run.by_admin ? <span className="muted small" title="แอดมินสั่งจากเว็บทีม ให้ไปรันบนเครื่องที่เลือก ใช้โควตาของเครื่องนั้น">
      🛡 {run.mine ? "รอบของคุณ" : `รันโดย ${run.by_admin.name} (แอดมิน)`} · บนเครื่องที่เลือก</span> : null;
  const noMachine = run.by
    ? <b className="lv-error" title="งานของรอบนี้ไปได้เฉพาะเครื่องของคนที่สั่งรัน">
      ⚠ {run.mine
        ? run.by.machine === false
          ? "คุณยังไม่ได้ติดตั้งเครื่องรับงาน งานรอเครื่องของคุณ (ไฟล์ ▾ → หน้าแรก → 🔗 ต่อเครื่องหัวหน้า → ⬇ โหลดตัวติดตั้งเครื่องรับงาน)"
          : "เครื่องรับงานของคุณปิดอยู่ งานรอเครื่องของคุณ (เปิดจากไอคอน \"เปิดเครื่องรับงาน ANVIL\")"
        : run.by.machine === false ? `${run.by.name} ยังไม่ได้ติดตั้งเครื่องรับงาน งานรออยู่` : `เครื่องของ ${run.by.name} ปิดอยู่ งานรออยู่`}</b>
    : <><b className="lv-error" title="งานรออยู่ในคิว แต่ไม่มีเครื่องไหนออนไลน์มาหยิบ">⚠ ไม่มีเครื่องรับงาน งานไม่เดิน</b>{!TEAM && <StartWorker note={false} />}</>;
  const canAct = run.mine !== false; // in the team web: only the member's own run is stopped from here
  // a factory of a group with nothing to do yet waits for what the others send through the pipes (phase 7 10F)
  const stateText = run.state === "waiting" && ser?.wait ? "⏳ กำลังรองาน"
    : run.state === "waiting" && ser?.next_in ? "⏰ รอเว้นระยะ" // item 243: not a gate holding pieces
    : run.state === "waiting" && run.group?.some((g) => g.state === "running") ? "รอของจากโรงงานอื่นในรอบ" : STATE[run.state];
  // 📡 เฝ้ากล่อง (เดิม ⏳ รอรับงาน, phase 7 item 172, owner 19 Nov 2026: "ไม่งั้นคนกดรันจะคิดว่าตัวเองค้าง ควรมีอะไรบางอย่างเขียนว่ากำลังรองาน"):
  // which boxes it waits at, what it took so far, how long is left
  const waitAt = run.range ? (run.range.group != null ? `กรุ๊ป ${run.range.group}` : run.range.boxes != null ? `${run.range.boxes} กล่องที่ติ๊ก`
    : boxLabel(run.range.from)) : "";
  const left = ser?.wait && t.minutes != null ? Math.max(0, t.minutes - ser.minutes) : null;
  const waitNote = ser?.wait && (run.state === "waiting" || run.state === "running") ? (
    <span className="lv-wait" title={`รอบนี้ไม่ได้ค้าง · งานที่กล่องก่อนหน้าส่งมาที่ ${waitAt} (จากเครื่องไหนหรือรอบไหนก็ได้) หยิบมาทำเอง ทั้งรอบ Session ไม่เกิน ${ser.conc.toLocaleString()} งาน จนหยิบครบหรือถึงเงื่อนไขหยุด`}>
      {run.state === "waiting" ? <>เฝ้า <b>{waitAt}</b> อยู่<span className="dots" /> ยังไม่มีงานเข้ามา ไม่ได้ค้าง</> : <>📡 เฝ้า <b>{waitAt}</b></>}
      {" "}· หยิบมาแล้ว {(run.taken ?? 0).toLocaleString()}{ser.pieces != null ? `/${ser.pieces.toLocaleString()}` : ""} ชิ้น · ผลลัพธ์ {run.results.toLocaleString()}
      {left != null && <> · เหลือเวลา {Math.floor(left)}:{String(Math.floor((left % 1) * 60)).padStart(2, "0")} นาที</>}
    </span>) : null;
  // "ทำงานไปเรื่อยๆ" (phase 7 item 234): which round, and between rounds when the next one starts
  const lp = run.loop;
  const nextAt = lp?.next_at ? new Date(lp.next_at) : null;
  const loopNote = lp ? (
    <span className="lv-wait" title={lp.going ? "🔁 วนรอบใหม่จนกว่าจะกดหยุด · Server เริ่มรอบใหม่เอง ปิดหน้าเว็บได้" : undefined}>
      🔁 รอบที่ {lp.round.toLocaleString()}
      {lp.going && run.state === "waiting" && nextAt ? <> · รอบถัดไปเริ่ม {nextAt.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" })}
        {lp.wait_minutes ? ` (พัก ${lp.wait_minutes} นาที)` : ""}</> : lp.going && run.state === "waiting" ? " · กำลังเริ่มรอบถัดไป" : ""}
      {lp.error && <> · <b className="lv-error">รอบถัดไปยังเริ่มไม่ได้: {lp.error}</b> (ลองใหม่ทุก 1 นาที)</>}
      {!lp.going && lp.end && <> · จบการวน: {lp.end}</>}
    </span>) : null;
  // ⏰ เว้นระยะ (phase 7 item 243): when the next piece goes in, so a run with nothing being worked on does not look stuck
  const nextIn = ser?.next_in ? new Date(ser.next_in) : null;
  const paceNote = ser?.pace && nextIn && run.state !== "stopped" && run.state !== "cancelled" ? (
    <span className="lv-wait" title={`⏰ เว้นระยะ ${ser.pace.min === ser.pace.max ? `${ser.pace.min}` : `${ser.pace.min}–${ser.pace.max} (สุ่ม)`} นาที ก่อนส่งชิ้นถัดไป · Server นับเวลาเอง ปิดหน้าเว็บได้ · ถ้าถึงเวลาแล้วไม่มีของเหลือ รอบนี้จบเอง`}>
      ⏰ ชิ้นถัดไปเข้า {nextIn.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" })}
      {ser.pace_minutes ? ` (เว้น ${ser.pace_minutes} นาที)` : ""}
    </span>) : null;
  const canOpen = !(run.results === 0 && errors.length === 0 && done + bad === 0 && !Object.values(run.boxes).some((b) => b.READ_FAILS || b.TOOL_FAILS));
  return (
    <div className={`run-panel ${run.state}${mini ? " mini" : ""}`}>
      {mini ? (
        // folded (the default): one line, so the board keeps its room (owner 9 Nov 2026)
        <div className="run-line">
          <b>{stateText}</b>
          {waitNote}{paceNote}{loopNote}
          <div className="bar"><div style={{ width: `${pct}%` }} /></div>
          <span>งานเสร็จ {done}/{total}</span>
          {(j.CLAIMED ?? 0) > 0 && <span className="busy-text">กำลังทำ {j.CLAIMED}</span>}
          {held > 0 && <span className="lv-warning">เก็บไว้ {held}</span>}
          {bad > 0 && <span className="lv-error">พัง {bad}</span>}
          {by}
          {waitingFor.length > 0 && (waitingFor.some((w) => !w.machines)
            ? noMachine
            : <span className="lv-warning" title={waitingFor.map((w) => `${w.label}: รอเครื่องที่มี ${w.missing.map(need).join(", ")}`).join("\n")}>⏳ รอเครื่องที่มี {[...new Set(waitingFor.flatMap((w) => w.missing))].map(need).join(", ")}</span>)}
          {timeChip}
          {tokens > 0 && <span>🪙 {tokText(tokens)}</span>}
          <span className="grow" />
          <button className="small" onClick={open} disabled={!canOpen}>ดูผลลัพธ์</button>
          <button className="link small" onClick={() => setMini(false)} title="แสดงตัวเลขและปุ่มทั้งหมดของรอบนี้">▴ ขยาย</button>
        </div>
      ) : <>
      <div className="run-line">
        <b>{stateText}</b>
        {by}
        {run.stop && <span className="lv-warning">{run.stop.why}{run.state === "stopping" ? (run.stop.how === "now" ? " · หยุดทันที" : " · รองานที่ทำอยู่ให้จบ") : ""}</span>}
        {waitNote}{paceNote}{loopNote}
        {/* "จำนวนและเป้าหยุด" in the words of the run window (phase 7 item 190) */}
        <span className="muted small">{ser ? `พร้อมกัน ${ser.conc.toLocaleString()} งาน`
          + (ser.waiting && !ser.wait ? ` · ของที่คาเข้าแล้ว ${(ser.taken ?? 0).toLocaleString()}${ser.pieces != null ? `/${ser.pieces.toLocaleString()}` : ""} ชิ้น` : "")
          + (run.inputs ? ` · ส่งครั้งละ ${run.inputs} งาน` : "")
          : `${run.run_id} · ใส่ของ ${run.inputs} ซอง`}</span>
        <div className="bar"><div style={{ width: `${pct}%` }} /></div>
        {/* "ส่งซ้ำ" (phase 7 item 207, once "Input n ชุด"): how many times the new pieces went in and were done; sent once says nothing */}
        {ser && run.inputs > 0 && ser.total !== 1 && <span>ส่งเสร็จ <b>{ser.finished.toLocaleString()}</b>{ser.total == null ? "" : `/${ser.total.toLocaleString()}`} ครั้ง</span>}
        {ser?.boxes && Object.entries(ser.boxes).map(([b, x]) => (
          <span key={b} className="lv-cap" title={`เพดานของ ${x.label} ในรอบนี้ · ของที่มาถึงตอนเต็มคาไว้หน้ากล่อง ไม่หาย`}>
            {x.label}: {[x.good != null && `ได้ผล ${x.made.toLocaleString()}/${x.good.toLocaleString()}`,
              x.at_once != null && `ทำอยู่ ${x.running}/${x.at_once}`,
              x.gave_up != null && `ทำ ${x.gave_up} ครั้งติดไม่ได้ผล หยุดแล้ว`].filter(Boolean).join(" · ")}</span>))}
        <span>งานเสร็จ {done}/{total}</span>
        {held > 0 && <span className="lv-warning" title="ของที่ยังไม่ได้ทำตอนหยุด เก็บไว้ไม่หาย">เก็บไว้ {held}</span>}
        {(j.READY ?? 0) > 0 && <span className="muted">รอ {j.READY}</span>}
        {(j.CLAIMED ?? 0) > 0 && <span className="busy-text">กำลังทำ {j.CLAIMED}</span>}
        {bad > 0 && <span className="lv-error">พัง {bad}</span>}
        {run.dropped > 0 && <span className="lv-warning" title="ซองที่วนเกินเพดานรอบ">ทิ้งเพราะวนเกิน {run.dropped}</span>}
        {run.waiting_joins > 0 && <span className="muted" title="กล่องที่ตั้งให้รอครบยังรอของอีกฝั่ง">รอรวม {run.waiting_joins}</span>}
        <span>ผลลัพธ์ <b>{run.results}</b></span>
        {timeChip}
        {tokens > 0 && <span title={`token ของงานที่สำเร็จในรอบนี้ ${tokens.toLocaleString()}`}>🪙 {tokText(tokens)}</span>}
        {lost.tries > 0 && (
          <span className="lv-warning" title={`งานที่ทำไม่ผ่านแล้วลองใหม่ ${lost.tries} ครั้ง ใช้ไป ${lost.tokens.toLocaleString()} token · เวลาเครื่อง ${secText(lost.seconds)} คือเวลาของทุกครั้งบวกกัน งานที่ทำพร้อมกันนับแยกกัน จึงยาวกว่าเวลาที่รอจริง (ไม่นับรวมในตัวเลขเฉลี่ยของกล่อง)`}>
            ลองใหม่ {lost.tries} ครั้ง · ใช้ไป {lost.tokens > 0 ? `${tokText(lost.tokens)} token · ` : ""}เวลาเครื่องรวม {secText(lost.seconds)}</span>
        )}
        {setStatsMode && (
          <span className="seg small" title="ตัวเลขเวลา · token · คะแนนบนกล่อง">
            <button className={statsMode === "run" ? "on" : ""} onClick={() => setStatsMode("run")}>รอบนี้</button>
            <button className={statsMode === "all" ? "on" : ""} onClick={() => setStatsMode("all")}>
              สะสมทุกรอบ{statsMode === "all" && flowRuns ? ` (${flowRuns})` : ""}</button>
          </span>
        )}
        <span className="grow" />
        <button onClick={open} disabled={!canOpen}>ดูผลลัพธ์</button>
        {run.state === "waiting" && !ser?.wait && !ser?.next_in && <span className="muted small" title="ไม่มีงานให้ทำตอนนี้ แต่มีเกตถือของรออยู่ (Buffer ยังไม่ครบ วาล์วปิด AND รออีกขา หรือกำลังจับเวลา)">ดูไฟแดงบนผัง</span>}
        {/* หยุด / รันต่อ / ยกเลิกรอบ live on the ▶ รัน button at the top, which turns into them while a run goes
            (owner 10 Nov 2026: "ปุ่มรันข้างบนควรเปลี่ยนเป็นหยุด … ไม่ใช่เอาปุ่มหยุด มาไว้แทปล่าง") */}
        {canAct && (goes || run.state === "stopping") && <span className="muted small">หยุด / ยกเลิก ที่ปุ่มบนสุด</span>}
        <button onClick={onClose} title="ปิดแถบนี้ · รอบที่ยังรันอยู่ยังแสดงบนผัง และหยุดได้จากปุ่มหยุดข้างบน">ปิด</button>
        <button className="link small" onClick={() => setMini(true)} title="เหลือบรรทัดเดียว">▾ ย่อ</button>
      </div>
      {ser && (
        <div className="run-line small targets">
          {Object.keys(t).length ? <span className="muted">เงื่อนไขหยุด (อันไหนถึงก่อน)</span> : <span className="muted">ไม่ได้ตั้งเงื่อนไขหยุด · หยุดเมื่อทำครบ</span>}
          {t.results != null && <Target name="ชิ้นงาน" v={ser.results} max={t.results} text={`${ser.results.toLocaleString()}/${t.results.toLocaleString()}`} />}
          {t.tokens != null && <Target name="token" v={ser.tokens} max={t.tokens} text={`${kTok(ser.tokens)}/${kTok(t.tokens)}`} />}
          {t.minutes != null && <Target name="เวลา" v={ser.minutes} max={t.minutes} text={`${mm}:${String(ss).padStart(2, "0")}/${t.minutes}:00 นาที`} />}
          {/* "งานพังครบ n" (phase 7 item 233): the jobs that gave up for good, as queue._failed counts them */}
          {t.failed != null && <Target name="งานพัง" v={bad} max={t.failed} text={`${bad.toLocaleString()}/${t.failed.toLocaleString()} งาน`} />}
          {/* "มีของเข้ากล่องเก็บของครบ n" (phase 7 item 239): what came into that store in this run (queue._stored) */}
          {t.store != null && <Target name={`ของเข้า ${t.store.label ?? boxLabel(t.store.gate)}`} v={ser.stored ?? 0} max={t.store.n}
            text={`${(ser.stored ?? 0).toLocaleString()}/${t.store.n.toLocaleString()} ชิ้น`} />}
          {Object.keys(t).length > 0 && <span className="muted">ถึงแล้ว{ser.how === "now" ? "หยุดทันที" : "ทำงานที่ค้างให้จบ"}</span>}
          {run.range && (run.range.group != null
            ? <span className="muted">· รันเฉพาะกรุ๊ป {run.range.group} ({run.range.boxes} กล่อง)
              {run.range.out_of_range > 0 && ` · ${run.range.out_of_range} ซองไหลออกนอกกรุ๊ป คาไว้รอกล่องถัดไป`}</span>
            : run.range.boxes != null // the boxes ticked in "หลายกล่อง" (phase 7 item 131)
            ? <span className="muted">· รันเฉพาะ {run.range.boxes} กล่องที่ติ๊ก
              {run.range.out_of_range > 0 && ` · ${run.range.out_of_range} ซองไหลไปกล่องที่ไม่ติ๊ก คาไว้รอที่นั่น`}</span>
            : <span className="muted">· รันเฉพาะ {boxLabel(run.range.from)} → {boxLabel(run.range.to ?? "")}
              {run.range.out_of_range > 0 && ` (ไม่ทำ ${run.range.out_of_range} ซองที่ไหลออกนอกช่วง)`}</span>)}
          {run.workers && <span className="muted">· ใช้ {run.workers.length} เครื่องที่เลือก</span>}
        </div>
      )}
      {run.group && run.group.length > 0 && (
        <div className="run-line small">
          <span className="muted">🏭 รอบนี้รันหลายโรงงานพร้อมกัน:</span>
          <span><b>{run.name}</b> (ที่เปิดอยู่)</span>
          {run.group.map((g) => (
            <span key={g.run_id}>· {g.flow} <span className={g.state === "running" ? "lv-ok" : g.state === "stopped" ? "lv-warning" : "muted"}>
              {GROUP_STATE[g.state] ?? g.state}</span></span>
          ))}
          <span className="muted">· หยุด/รันต่อ/ยกเลิก มีผลทุกโรงงานในรอบนี้ · เปิดโรงงานนั้นจากแถบซ้ายเพื่อดูกล่อง</span>
        </div>
      )}
      {run.by && waitingFor.some((w) => !w.machines) ? <div className="run-line waiting-for small">{noMachine}</div>
        : waitingFor.map((w) => (
        <div key={w.box} className="run-line waiting-for small">
          <span className="lv-warning">⏳ {w.label}</span>
          <span>รอเครื่องที่มี {w.missing.map(need).join(", ")}</span>
          <span className="muted">
            {w.machines ? (run.by ? `เครื่องของ${run.mine ? "คุณ" : ` ${run.by.name}`}ยังไม่มี` : `เครื่องที่ออนไลน์ ${w.machines} เครื่องยังไม่มี`) : "ยังไม่มีเครื่องไหนออนไลน์"}
            {w.missing.some((m) => m.startsWith("py:")) && " · ติดตั้งแพ็กเกจบนเครื่อง Worker แล้วเครื่องรู้เองภายใน 1 นาที"}
          </span>
          {!w.machines && !TEAM && <StartWorker note={false} />}
        </div>
      ))}
      </>}
      <Failing run={run} openPiece={openPiece} />
      <Whereabouts run={run} goToPiece={goToPiece} />

      {results && (
        <div className="modal-back" onClick={() => setResults(null)}>
          <div className="modal wide" onClick={(e) => e.stopPropagation()}>
            <h3>ผลลัพธ์ ({results.length})</h3>
            <div className="results">
              {checks.length > 0 && (
                <div className="result read-checks">
                  <b className="small">ใบยืนยันการอ่าน AGENTS.md</b>
                  {checks.map((c) => (
                    <div key={c.box} className="small">
                      <span className={c.wrong ? "lv-warning" : "lv-ok"}>{c.wrong ? "⚠" : "✓"}</span> {c.label}: อ่านครบ {c.passed} งาน
                      {c.wrong > 0 && <> · ไม่ตรง {c.wrong} ครั้ง (ทำใหม่ให้แล้ว)</>}
                      {c.last_wrong && <div className="muted">ล่าสุด: {c.last_wrong}</div>}
                    </div>
                  ))}
                </div>
              )}
              {rolls.some((b) => b.controls.length) && (
                <div className="result rolls small">
                  <b>ผลทอยปุ่มสุ่ม (แผงควบคุม)</b>
                  {rolls.map((b) => (
                    <div key={b.box}>
                      <div className="muted">{b.label} · {b.jobs.toLocaleString()} งาน</div>
                      {b.controls.map((c) => {
                        const total = Object.values(c.counts).reduce((s, n) => s + n, 0) || 1;
                        return (
                          <div key={c.id} className="roll-row">
                            🎲 <b>{c.name}</b>:{" "}
                            {Object.keys(c.set).map((k) => `${k} ${(c.counts[k] ?? 0).toLocaleString()}`).join(" · ")}
                            <span className="muted"> (ตั้งไว้ {Object.entries(c.set).map(([k, v]) => `${k} ${v}%`).join(" / ")}
                              · ได้จริง {Object.keys(c.set).map((k) => `${Math.round(((c.counts[k] ?? 0) * 100) / total)}%`).join(" / ")})</span>
                          </div>
                        );
                      })}
                    </div>
                  ))}
                </div>
              )}
              {errors.map((e, i) => (
                <div key={i} className="result run-error small">
                  <b className="lv-error">พัง</b> {e.label}
                  {e.log && <button className="link" onClick={() => showLog(`${e.label} · ครั้งที่ ${e.log!.attempt}`, e.log!)}>ดู log</button>}
                  <pre>{e.error}</pre>
                </div>
              ))}
              {logs.length > 0 && (
                <div className="result logs small">
                  <b>ข้อความที่สคริปต์ / Agent พิมพ์ (log.txt)</b>
                  {logs.map((b) => (
                    <details key={b.box}>
                      <summary>{b.label} · {b.total} งาน{b.total > b.jobs.length ? ` (แสดงล่าสุด ${b.jobs.length})` : ""}</summary>
                      {b.jobs.slice(0, logsShown[b.box] ?? PAGE).map((jb) => (
                        <div key={jb.job_id} className="log-row">
                          <span className="muted">เรื่อง {jb.trace.slice(-6)}</span>
                          {jb.logs.map((lg) => (
                            <button key={`${lg.attempt}-${lg.sha256}`} className={`link ${lg.ok ? "" : "lv-error"}`}
                              onClick={() => showLog(`${b.label} · เรื่อง ${jb.trace.slice(-6)} · ครั้งที่ ${lg.attempt}`, lg)}>
                              {lg.ok ? "✓" : "✗"} ครั้งที่ {lg.attempt} ({sizeText(lg.size)})
                            </button>
                          ))}
                        </div>
                      ))}
                      {b.jobs.length > (logsShown[b.box] ?? PAGE) && (
                        <button className="link small" onClick={() => setLogsShown((m) => ({ ...m, [b.box]: (m[b.box] ?? PAGE) + PAGE }))}>
                          แสดงอีก {Math.min(PAGE, b.jobs.length - (logsShown[b.box] ?? PAGE))} งาน (เหลือ {b.jobs.length - (logsShown[b.box] ?? PAGE)})
                        </button>
                      )}
                    </details>
                  ))}
                </div>
              )}
              {results.slice(0, shown).map((r) => (
                <div key={r.packet} className="result">
                  <div className="muted small">ออกที่ {portLabel(r.port)} · เรื่อง {r.trace.slice(-6)}
                    {" · "}<button className="link" onClick={() => setPath(r.packet)}
                      title="ชิ้นนี้ผ่านสถานีไหนมาบ้าง ตั้งแต่ต้นทาง (ข้ามโรงงานด้วย) และแต่ละสถานีทำอะไรออกมา">🧭 ดูเส้นทาง</button>
                    {r.metrics?.seconds != null && <> · ⏱ {secText(r.metrics.seconds)}</>}
                    {r.metrics?.tokens != null && r.metrics.tokens > 0 && <> · 🪙 {r.metrics.tokens.toLocaleString()} token</>}
                    {r.score != null && <> · ★ {scoreText(r.score)}</>}
                    {r.internet && (r.sources
                      ? <> · <button className="link" onClick={() => showLog(`เรื่อง ${r.trace.slice(-6)}`,
                          { attempt: 0, ok: true, sha256: r.sources!.sha256, size: r.sources!.size, truncated: false, at: null }, "_แหล่งที่มา.md")}>🌐 แหล่งที่มา</button></>
                      : <span className="lv-warning"> · 🌐 Agent ไม่ได้เขียนแหล่งที่มา</span>)}
                  </div>
                  {r.data != null && <pre>{JSON.stringify(r.data, null, 1)}</pre>}
                  {r.items.map((it) => {
                    const box = r.port.split(":")[0];
                    const key = `${r.packet}:${it.sha256}`;
                    const can = useAsExample && EXAMPLE_FILE.test(it.name) && (canTakeExamples?.(box) ?? true);
                    return (
                      <div key={it.sha256}>
                        {isImage(it.name) && <ImageThumb item={it} onOpen={setPicture} />}
                        <a href={`/api/blobs/${it.sha256}`} download={it.name}>{it.name} ({sizeText(it.size)})</a>
                        {can && !used[key] && (
                          <button className="link use-example small" onClick={() => asExample(key, box, it)}
                            title="คัดลอกไฟล์นี้เป็นไฟล์ตัวอย่างของกล่องที่ทำผลนี้ (ในผังที่เปิดอยู่)">ใช้ผลนี้เป็นตัวอย่าง</button>
                        )}
                        {used[key] && <span className="muted small use-example">{used[key]}</span>}
                      </div>
                    );
                  })}
                </div>
              ))}
              {results.length > shown && (
                <div className="row-btns">
                  <button onClick={() => setShown((n) => n + PAGE)}>
                    แสดงอีก {Math.min(PAGE, results.length - shown)} ชิ้น (แสดงอยู่ {shown} จาก {results.length})
                  </button>
                </div>
              )}
            </div>
            <div className="row-btns end"><button onClick={() => setResults(null)}>ปิด</button></div>
          </div>
        </div>
      )}

      <ImageViewer item={picture} onClose={() => setPicture(null)} />
      {path && <PathDialog runId={run.run_id} packet={path} onClose={() => setPath(null)} go={goToPiece} />}
      {viewing && (
        <div className="modal-back" onClick={() => setViewing(null)}>
          <div className="modal wide" onClick={(e) => e.stopPropagation()}>
            <h3>{viewing.file} · {viewing.title}</h3>
            {viewing.log.truncated && <div className="muted small">log ยาวมาก เก็บไว้เฉพาะช่วงท้าย</div>}
            <pre className="log-view">{viewing.text ?? "กำลังเปิด…"}</pre>
            <div className="row-btns end">
              <a className="link-btn" href={`/api/blobs/${viewing.log.sha256}`} download={viewing.file}>ดาวน์โหลด</a>
              <button onClick={() => setViewing(null)}>ปิด</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// drawn again only when its props change (phase 7 item 152; App hands it useSteadyProps)
export default memo(RunPanel);
