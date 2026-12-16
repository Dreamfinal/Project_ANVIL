import { Handle, Position, useStore, type NodeProps } from "@xyflow/react";
import { memo, useCallback, useEffect, useRef, useState } from "react";
import { awayHeight } from "./onScreen";
import { runnable, sitting } from "./api";
import { alike, useEditor } from "./context";
import { moneyText } from "./ChatBox";
import { lockLabel } from "./AiPick";
import PresenceMark from "./PresenceMark";
import { CrewBadge } from "./CrewView";
import DonePeek from "./DonePeek";
import { LiveCard, LiveLine } from "./LiveCard";
import { ATTACH_LABEL, BOX_HEAD, BOX_W, IN_HEAD, NOTE_ROW, OUT_HEAD, PORT_HEAD, ROW, portRows } from "./model";
import { NOTE_DRAG } from "./NotesTab";
import { KIND_ICON, isKind } from "./agents/useLibrary";
import { useMainCount } from "./panel/mainCount";
import { NOTE_MODES, noteMode, type BoxNode as BoxNodeType } from "./types";
import NodeDetail from "./NodeDetail";

const ROLE_TYPES = new Set(["agent", "python", "agent-python"]);
// the ports start under the box head, its 5px margin, and the fixed "ขาเข้า / ขาออก" heading row
const PORT_TOP = BOX_HEAD + 5 + PORT_HEAD;

/** the badge counts the Main group too: every Agent has those controls */
const panelTitle = (own: number, main: number) => main > 0
  ? `แผงควบคุม: ของ Agent นี้ ${own.toLocaleString()} ปุ่ม + หมวด Main ${main.toLocaleString()} ปุ่ม (ทุก Agent มีเหมือนกัน)`
  : "กล่องนี้มีแผงควบคุม";

function BoxNodeView({ id, data, selected }: NodeProps<BoxNodeType>) {
  // only this box's part of the run and the board (phase 7 item 97): another box's numbers moving does not draw this one
  const live = useEditor((s) => s.live && { runId: s.live.runId, running: s.live.running, c: s.live.boxes[id], crew: s.live.crew[id],
    colors: s.live.colors, names: s.live.names, avg: s.live.avg[id], stats: s.live.stats[id], doneIn: s.live.doneIn[id] }, alike);
  const idleStats = useEditor((s) => s.boardStats?.[id], alike);
  const money = useEditor((s) => (data.executor.type === "api" && s.chatMoney
    ? { m: s.chatMoney.boxes[id], rate: s.chatMoney.rate } : undefined), alike);
  const startAgentDrag = useEditor((s) => s.startAgentDrag);
  const notesEdit = useEditor((s) => s.notesEdit);
  const openBoxStats = useEditor((s) => s.openBoxStats);
  const lit = useEditor((s) => !!s.noteLit && !!data.notes?.some((n) => n.id === s.noteLit));
  // 🎯 ไปดูงาน took the view here: a ring, drawn again at every move (WorkFinder.tsx)
  const flash = useEditor((s) => (s.workLit?.id === id ? s.workLit.n : 0));
  const openStats = openBoxStats ? () => openBoxStats(id, data.label, qc) : undefined;
  const main = useMainCount();
  // 📝 a Note dragged from the left tab onto this box sticks it here (phase 7 item 17)
  const [noteOver, setNoteOver] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const [hover, setHover] = useState(false);
  const noteH = data.notes?.length ? NOTE_ROW : 0;
  const qc = data.executor.role === "qc";
  const counts = live?.c;
  const active = !!live?.running && (counts?.CLAIMED ?? 0) > 0;
  // long names: inputs and outputs on rows of their own instead of side by side (model.portRows)
  const pr = portRows(data.inputs, data.outputs, BOX_W);
  const rows = pr.rows;
  const handles = <>
    {data.inputs.map((p, i) => (
      <Handle key={p.id} id={`in:${p.id}`} type="target" position={Position.Left}
        className="h h-in" style={{ top: PORT_TOP + noteH + pr.inRow(i) * ROW + ROW / 2 }} />
    ))}
    {data.outputs.map((p, i) => (
      <Handle key={p.id} id={`out:${p.id}`} type="source" position={Position.Right}
        className="h h-out" style={{ top: PORT_TOP + noteH + pr.outRow(i) * ROW + ROW / 2 }} />
    ))}
  </>;
  // far off the screen: its outline and pipe ends only, the same size (onScreen.ts, phase 7 item 97)
  const away = useStore(useCallback(awayHeight(id), [id]));
  if (away) return <div className={`box away exec-${data.executor.type}`} style={{ width: BOX_W, height: away }}>{handles}</div>;
  return (
    <div ref={root} className={`box exec-${data.executor.type}${qc ? " role-qc-box" : ""}${selected ? " selected" : ""}${active ? " live-active" : ""}${noteOver ? " note-drop" : ""}${lit ? " note-lit" : ""}`}
      style={{ width: BOX_W }} onMouseEnter={() => setHover(true)} onMouseLeave={() => setHover(false)}
      onDragOver={notesEdit ? (e) => { if (e.dataTransfer.types.includes(NOTE_DRAG)) { e.preventDefault(); e.dataTransfer.dropEffect = "copy"; setNoteOver(true); } } : undefined}
      onDragLeave={() => setNoteOver(false)}
      onDrop={notesEdit ? (e) => { const nid = e.dataTransfer.getData(NOTE_DRAG); setNoteOver(false); if (nid) { e.preventDefault(); notesEdit.stick(id, nid); } } : undefined}>
      <PresenceMark id={id} />
      {flash > 0 && <span key={flash} className="work-flash" />}
      {/* zoomed far out: the name big over the box, the small print hidden (farView.ts, phase 7 item 98) */}
      <div className="box-far" aria-hidden="true">{data.label}</div>
      {live && <span className={`lamp ${active ? "green" : "red"}`}
        title={active ? "มีเครื่องกำลังทำงานของกล่องนี้" : (counts?.READY ? "มีงานรอคิว ยังไม่มีเครื่องหยิบ" : (counts?.FAILED || counts?.DEAD) ? "มีงานพัง" : "ว่าง ไม่มีงานกำลังทำ")} />}
      {live && <CrewBadge crew={live.crew} colors={live.colors} names={live.names} />}
      <div className="box-head" style={{ height: BOX_HEAD }}>
        <div className="box-title" title={data.label}>{data.label}</div>
        <div className="box-meta">
          {/* 🔌 says its own model, never the run's (owner 3 Dec 2026: "จะทำยังไงให้ user รู้ว่ากล่องนี้มันพิเศษ มันจะไม่ใช้ค่า
              โมเดลจากการรัน"): read from the box, so it stays whatever the box is named */}
          {data.executor.type === "api"
            ? <span className="badge attach-api api-model"
                title={`🔌 ส่ง API · ใช้โมเดล ${data.executor.model || "(ยังไม่ได้เลือก)"} ที่ตั้งในกล่องนี้เสมอ · ค่าค่าย AI โมเดล และความคิดลึกที่เลือกในหน้ารันไม่มีผลกับกล่องนี้ · เปลี่ยนโมเดลได้ที่แผงขวาของกล่อง`}>
                🔌 {data.executor.model || "ยังไม่ได้เลือกโมเดล"} 🔒</span>
            : data.executor.type !== "none" && <span className={`badge attach-${data.executor.type}`}>{ATTACH_LABEL[data.executor.type] ?? data.executor.type}</span>}
          {ROLE_TYPES.has(data.executor.type) && (
            <span className={`badge role-${qc ? "qc" : "work"}`} title={qc ? "กล่องตรวจ: ให้คะแนนของที่ได้รับ" : "กล่องทำงาน"}>
              {qc ? "QC" : "Work"}</span>
          )}
          {data.executor.internet && (data.executor.type === "agent" || data.executor.type === "agent-python") && (
            <span className="badge net" title="กล่องนี้อนุญาตให้ออกเน็ต (ค้นเว็บได้)">🌐</span>
          )}
          {(data.executor.panel || main > 0) && (data.executor.type === "agent" || data.executor.type === "agent-python") && (
            <span className="badge panel-badge" title={`${data.executor.panel?.preset ? `ชุดปุ่ม: ${data.executor.panel.preset}\n` : ""}${panelTitle(data.executor.panel?.count ?? 0, main)}`}>
              🎛 {((data.executor.panel?.count ?? 0) + main).toLocaleString()} ปุ่ม
              {data.executor.panel?.preset ? ` · ${data.executor.panel.preset}` : ""}</span>
          )}
          {data.concurrency != null && <span className="badge" title={`ทำพร้อมกันไม่เกิน ${data.concurrency} งาน เสมอ (ทุกรอบรวมกัน)`}>≤{data.concurrency}</span>}
          {data.ai_lock && <span className="badge" title={`${lockLabel(data.ai_lock)}\nกล่องนี้ใช้โมเดลนี้ทุกรอบ ไม่ใช้ค่าที่เลือกในหน้ารัน`}>{lockLabel(data.ai_lock)}</span>}
          {money && <span className={`badge chat-money${money.m?.allowed ? "" : " off"}`}
            title={`${moneyText(money.m, money.rate)}\nค่าใช้จ่ายสะสมของกล่องนี้เดือนนี้ (งบรายเดือนของ Server) · ยิงข่าวเดิมซ้ำ เงินกับจำนวนครั้งขึ้น จำนวนข่าวไม่ขึ้น · คลิกกล่องแล้วดูสมุดจดในแผงขวา`}>
            {moneyText(money.m, money.rate)}</span>}
        </div>
      </div>
      {noteH > 0 && <NoteStrip boxId={id} refs={data.notes ?? []} />}
      <div className="ports" style={{ height: PORT_HEAD + rows * ROW }}>
        {/* a side with no ports says nothing: the first box has no input, the last no output
            (owner 10 Nov 2026: "มันเป็นกล่องที่เริ่มต้นสายผลิต ไม่ต้องโชวขาเข้า") */}
        {data.inputs.length > 0 && <div className="port-head in">{IN_HEAD}</div>}
        {data.outputs.length > 0 && <div className="port-head out">{OUT_HEAD}</div>}
        {data.inputs.map((p, i) => (
          <div key={p.id} className={`port-label in${pr.inWide(i) ? " wide" : ""}`} style={{ top: PORT_HEAD + pr.inRow(i) * ROW }}
            title={`${p.name}${p.format ? ` .${p.format}` : ""}${p.required === false ? " (ไม่บังคับ)" : ""}`}>
            {/* a long name is cut short, the file type never is (owner 10 Nov 2026: "ย่อชื่อได้แต่อย่าซ่อนนามสกุล") */}
            <span className="port-name">{p.name}{p.required === false ? <span className="muted"> (ไม่บังคับ)</span> : null}</span>
            {p.format && <span className="port-fmt">.{p.format}</span>}
          </div>
        ))}
        {data.outputs.map((p, i) => (
          <div key={p.id} className={`port-label out${pr.outWide(i) ? " wide" : ""}`} style={{ top: PORT_HEAD + pr.outRow(i) * ROW }} title={`${p.name}${p.format ? ` .${p.format}` : ""}${p.when ? `\nส่งเมื่อ: ${p.when}` : ""}`}>
            {p.id === data.on_fail && <span className="port-fail" title="ถ้ากล่องนี้ลองครบแล้วยังพัง แฟ้มที่รับมาจะไหลออกทางนี้">⚠ งานพัง</span>}
            <span className="port-name">{p.name}</span>{p.format && <span className="port-fmt">.{p.format}</span>}</div>
        ))}
      </div>
      {data.executor.agent ? (
        <div className="box-agent nodrag" onPointerDown={(e) => startAgentDrag?.(e, id)}
          title={`${data.executor.agent.name}\nลากไปกล่องอื่นเพื่อย้าย หรือลากออกนอกกล่องเพื่อคืนเข้าคลัง`}>
          <span className="agent-icon">{KIND_ICON[isKind(data.executor.type) ? data.executor.type : "agent"]}</span>
          <span className="agent-name">{data.executor.agent.name}</span>
        </div>
      ) : data.executor.type === "none" && (
        <div className="box-empty" title="ยังไม่มี Agent ตอนรันจะส่งของผ่านไปเฉยๆ · ลาก Agent จากคลังด้านซ้ายมาวางที่กล่องนี้">⚠ ยังไม่มี Agent</div>
      )}
      <StockStrip id={id} />
      {/* one line while a run is watched, the rest in a card beside the box (item 74): the box never grows */}
      {live ? (
        <DonePeek runIds={live.doneIn ?? [live.runId]} box={id} done={counts?.DONE ?? 0}>
          <LiveLine c={counts} crew={live.crew} colors={live.colors} avg={live.avg} stats={live.stats} qc={qc} watching onStats={openStats} />
        </DonePeek>
      ) : (
        <div className="done-peek idle-line">
          <LiveLine c={undefined} crew={undefined} colors={{}} avg={undefined} stats={idleStats} qc={qc} watching={false} onStats={openStats} />
        </div>
      )}
      {live && <LiveCard anchor={root} open={hover || !!selected} label={data.label} c={counts} crew={live.crew}
        colors={live.colors} names={live.names} avg={live.avg} ai={["agent", "agent-python", "llm-cli"].includes(data.executor.type)}
        stats={live.stats} qc={qc} />}
      <NodeDetail text={data.detail} place="below" />
      {handles}
    </div>
  );
}

/** 📝 The Notes stuck on a box (phase 7 item 17, owner 10 Nov 2026: "note มันอยู่บนสุดได้"): one row under the head,
 *  like the Agent stuck in the box · 📝 = its Agent reads it · 📝✎ = it may change it · click: open / read-write / take off */
function NoteStrip({ boxId, refs }: { boxId: string; refs: NonNullable<BoxNodeType["data"]["notes"]> }) {
  const names = useEditor((s) => refs.map((r) => s.notes?.find((n) => n.id === r.id)?.name), alike);
  const notesEdit = useEditor((s) => s.notesEdit);
  const openNote = useEditor((s) => s.openNote);
  const [menu, setMenu] = useState<string | null>(null);
  useEffect(() => {
    if (!menu) return;
    const close = () => setMenu(null);
    window.addEventListener("pointerdown", close);
    return () => window.removeEventListener("pointerdown", close);
  }, [menu]);

  return (
    <div className="note-strip nodrag" style={{ height: NOTE_ROW }} onDoubleClick={(e) => e.stopPropagation()}>
      {refs.map((r, k) => {
        const name = names[k];
        return (
          <span key={r.id} className={`note-chip ${r.mode}${name ? "" : " gone"}`}
            title={name ? noteMode(r.mode).tip(name) : "Note นี้ถูกลบแล้ว (ถอดออกได้)"}
            onPointerDown={(e) => e.stopPropagation()}
            onClick={(e) => { e.stopPropagation(); setMenu(menu === r.id ? null : r.id); }}>
            📝 <span className="note-name">{name ?? "(ถูกลบ)"}</span>{noteMode(r.mode).mark}
            {menu === r.id && (
              <span className="note-menu" onPointerDown={(e) => e.stopPropagation()}>
                {name && <button onClick={() => { setMenu(null); openNote?.(r.id); }}>📝 เปิด Note</button>}
                {notesEdit && <>
                  {NOTE_MODES.map((m) => (
                    <button key={m.mode} onClick={() => { setMenu(null); notesEdit.mode(boxId, r.id, m.mode); }}>
                      {r.mode === m.mode ? "● " : "○ "}{m.label}{m.mark}</button>
                  ))}
                  <button className="danger-link" onClick={() => { setMenu(null); notesEdit.off(boxId, r.id); }}>ถอดออกจากกล่องนี้</button>
                </>}
              </span>
            )}
          </span>
        );
      })}
    </div>
  );
}

/** phase 7 10E: the work sitting at this box over every run (click to look at it or delete it), and "▶" when
 *  something waits for this box to work on (pieces the box before it finished, or a stopped run's work) */
function StockStrip({ id }: { id: string }) {
  const st = useEditor((s) => s.stock?.[id], alike);
  const openStock = useEditor((s) => s.openStock);
  const openWaiting = useEditor((s) => s.openWaiting);
  const runBox = useEditor((s) => s.runBox);
  const bakBox = useEditor((s) => s.bakBox);
  if (!st) return null;
  const sits = sitting(st); // one per piece, however many pipes it waits on (phase 7 item 185)
  // what waits at a check in front (🛢 ถังจำ / IF) counts there, not here: the way is not known yet (phase 7 item 114),
  // "▶" here still takes it through that check
  const later = runnable(st) - st.ready;
  if (!sits && !st.ready && !later) return null;
  return (
    <div className="box-stock nodrag" onDoubleClick={(e) => e.stopPropagation()}>
      {sits > 0 && (
        <button className="stock-chip" onClick={(e) => { e.stopPropagation(); openStock?.(id); }}
          title="ของที่คาอยู่ที่กล่องนี้ (รวมทุกรอบ) · ชิ้นที่ไปต่อหลายกล่องนับเป็น 1 ชิ้น · กดเพื่อดู แบ็กอัป หรือลบ">
          📦 คา {sits.toLocaleString()}{st.held ? ` · ยังไม่ได้ทำ ${st.held.toLocaleString()}` : ""}</button>
      )}
      {/* what waits can be looked at first (owner 10 Nov 2026: "อยากดูว่ามันเสียเพราะอะไร แต่กดดูไม่ได้เพราะ … มันจะรัน
          โรงงานทันทีเลย"): 👁 opens it, ▶ runs it */}
      {st.ready > 0 && (
        <button className="stock-chip" onClick={(e) => { e.stopPropagation(); openWaiting?.(id); }}
          title={`ดูของที่รอให้กล่องนี้ทำ (มาจากกล่องไหน ทางออกไหน อ่านไฟล์ได้) · ไม่รัน${st.ready_pieces && st.ready_pieces > st.ready
            ? " · ชิ้นของเรื่องเดียวกันที่รวมกันก่อนเข้ากล่องนี้ (เกต AND) ทำเป็นงานเดียว" : ""}`}>
          👁 รอทำ {st.ready_pieces && st.ready_pieces > st.ready
            ? `${st.ready.toLocaleString()} งาน · ${st.ready_pieces.toLocaleString()} ชิ้น`
            : `${st.ready.toLocaleString()} ชิ้น`}</button>
      )}
      {(st.ready > 0 || later > 0) && (runBox
        ? <button className="stock-run" onClick={(e) => { e.stopPropagation(); runBox(id); }}
            title={(st.ready > 0 ? "กล่องนี้ทำของที่รออยู่ (จากกล่องก่อนหน้า หรืองานที่หยุดไว้)" : "")
              + (later > 0 ? `${st.ready > 0 ? " · " : ""}มีของ ${later.toLocaleString()} ชิ้นรอตรวจที่ประตูก่อนหน้า (นับที่ประตูนั้น) ▶ จะส่งผ่านประตูก่อน ชิ้นที่ไปทางนี้กล่องนี้ทำ ชิ้นที่ไปอีกทางรอที่กล่องทางนั้น` : "")
              + " · เปิดหน้าต่างรันให้เลือก AI ก่อนเริ่ม · ผลคาไว้ที่กล่องนี้ ไม่ไหลต่อเอง"}>
            ▶ ทำ</button>
        : <span className="stock-wait" title="กำลังเริ่มรอบ รอสักครู่ (หรือคุณยังไม่มีสิทธิ์รัน)">⏳</span>)}
      {sits > 0 && <><span className="grow" />
      {bakBox && <button className="stock-bak" onClick={(e) => { e.stopPropagation(); bakBox(id); }}
        title="แบ็กอัปงานที่คาอยู่ที่นี่: วางกล่อง Backup ชื่อเดียวกับกล่องนี้ไว้ข้างๆ แล้วก๊อปปี้งานเข้าไปให้ (มีชื่อนี้แล้ว = ชื่อเดิมต่อด้วย (2)) · ของเดิมยังอยู่ที่นี่ · ไม่รัน ไม่ใช้ AI">BAK</button>}</>}
    </div>
  );
}

export default memo(BoxNodeView);
