import { Handle, Position, type NodeProps } from "@xyflow/react";
import { memo, useContext } from "react";
import { EditorContext } from "./context";
import PresenceMark from "./PresenceMark";
import { CrewBadge, SessionBars } from "./CrewView";
import DonePeek from "./DonePeek";
import LiveBadge from "./LiveBadge";
import { ATTACH_LABEL, BOX_HEAD, BOX_W, IN_HEAD, OUT_HEAD, PORT_HEAD, ROW } from "./model";
import StatsLine from "./StatsLine";
import { KIND_ICON, isKind } from "./agents/useLibrary";
import { useMainCount } from "./panel/mainCount";
import type { BoxNode as BoxNodeType } from "./types";

const ROLE_TYPES = new Set(["agent", "python", "agent-python"]);
// the ports start under the box head, its 5px margin, and the fixed "ขาเข้า / ขาออก" heading row
const PORT_TOP = BOX_HEAD + 5 + PORT_HEAD;

/** the badge counts the Main group too: every Agent has those controls */
const panelTitle = (own: number, main: number) => main > 0
  ? `แผงควบคุม: ของ Agent นี้ ${own.toLocaleString()} ปุ่ม + หมวด Main ${main.toLocaleString()} ปุ่ม (ทุก Agent มีเหมือนกัน)`
  : "กล่องนี้มีแผงควบคุม";

function BoxNodeView({ id, data, selected }: NodeProps<BoxNodeType>) {
  const { live, startAgentDrag } = useContext(EditorContext);
  const main = useMainCount();
  const qc = data.executor.role === "qc";
  const counts = live?.boxes[id];
  const active = !!live?.running && (counts?.CLAIMED ?? 0) > 0;
  const rows = Math.max(data.inputs.length, data.outputs.length, 1);
  return (
    <div className={`box exec-${data.executor.type}${selected ? " selected" : ""}${active ? " live-active" : ""}`} style={{ width: BOX_W }}>
      <PresenceMark id={id} />
      {live && <span className={`lamp ${active ? "green" : "red"}`}
        title={active ? "มีเครื่องกำลังทำงานของกล่องนี้" : (counts?.READY ? "มีงานรอคิว ยังไม่มีเครื่องหยิบ" : (counts?.FAILED || counts?.DEAD) ? "มีงานพัง" : "ว่าง ไม่มีงานกำลังทำ")} />}
      {live && <CrewBadge crew={live.crew[id]} colors={live.colors} names={live.names} />}
      <div className="box-head" style={{ height: BOX_HEAD }}>
        <div className="box-title" title={data.label}>{data.label}</div>
        <div className="box-meta">
          {data.executor.type !== "none" && <span className={`badge attach-${data.executor.type}`}>{ATTACH_LABEL[data.executor.type] ?? data.executor.type}</span>}
          {ROLE_TYPES.has(data.executor.type) && (
            <span className={`badge role-${qc ? "qc" : "work"}`} title={qc ? "กล่องตรวจ: ให้คะแนนของที่ได้รับ" : "กล่องทำงาน"}>
              {qc ? "QC" : "Work"}</span>
          )}
          {data.executor.internet && (data.executor.type === "agent" || data.executor.type === "agent-python") && (
            <span className="badge net" title="กล่องนี้อนุญาตให้ออกเน็ต (ค้นเว็บได้)">🌐</span>
          )}
          {(data.executor.panel || main > 0) && (data.executor.type === "agent" || data.executor.type === "agent-python") && (
            <span className="badge panel-badge" title={panelTitle(data.executor.panel?.count ?? 0, main)}>
              🎛 {((data.executor.panel?.count ?? 0) + main).toLocaleString()} ปุ่ม
              {data.executor.panel?.preset ? ` · ${data.executor.panel.preset}` : ""}</span>
          )}
          {data.concurrency != null && <span className="badge">≤{data.concurrency}</span>}
        </div>
      </div>
      <div className="ports" style={{ height: PORT_HEAD + rows * ROW }}>
        <div className="port-head in">{IN_HEAD}</div>
        <div className="port-head out">{OUT_HEAD}</div>
        {data.inputs.map((p, i) => (
          <div key={p.id} className="port-label in" style={{ top: PORT_HEAD + i * ROW }}>
            {p.name}{p.format && <span className="port-fmt">.{p.format}</span>}{p.required === false ? <span className="muted"> (ไม่บังคับ)</span> : null}
          </div>
        ))}
        {data.outputs.map((p, i) => (
          <div key={p.id} className="port-label out" style={{ top: PORT_HEAD + i * ROW }}>{p.name}{p.format && <span className="port-fmt">.{p.format}</span>}</div>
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
      {live && <SessionBars crew={live.crew[id]} colors={live.colors} names={live.names} avg={live.avg[id]} />}
      {live && (
        <DonePeek runId={live.runId} box={id} done={counts?.DONE ?? 0}>
          <LiveBadge c={counts} />
          <StatsLine s={live.stats[id]} qc={qc} />
        </DonePeek>
      )}
      {data.inputs.map((p, i) => (
        <Handle key={p.id} id={`in:${p.id}`} type="target" position={Position.Left}
          className="h h-in" style={{ top: PORT_TOP + i * ROW + ROW / 2 }} />
      ))}
      {data.outputs.map((p, i) => (
        <Handle key={p.id} id={`out:${p.id}`} type="source" position={Position.Right}
          className="h h-out" style={{ top: PORT_TOP + i * ROW + ROW / 2 }} />
      ))}
    </div>
  );
}

export default memo(BoxNodeView);
