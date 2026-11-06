import { Handle, Position, type NodeProps } from "@xyflow/react";
import { memo, useContext } from "react";
import { EditorContext } from "./context";
import LiveBadge from "./LiveBadge";
import { BOX_HEAD, BOX_W, ROW } from "./model";
import type { BoxNode as BoxNodeType } from "./types";

const EXEC_LABEL: Record<string, string> = { passthrough: "ส่งผ่าน", script: "สคริปต์", "llm-cli": "AI" };

function BoxNodeView({ id, data, selected }: NodeProps<BoxNodeType>) {
  const { live } = useContext(EditorContext);
  const counts = live?.boxes[id];
  const active = !!live?.running && (counts?.CLAIMED ?? 0) > 0;
  const rows = Math.max(data.inputs.length, data.outputs.length, 1);
  return (
    <div className={`box exec-${data.executor.type}${selected ? " selected" : ""}${active ? " live-active" : ""}`} style={{ width: BOX_W }}>
      {live && <span className={`lamp ${active ? "green" : "red"}`}
        title={active ? "มีเครื่องกำลังทำงานของกล่องนี้" : (counts?.READY ? "มีงานรอคิว ยังไม่มีเครื่องหยิบ" : (counts?.FAILED || counts?.DEAD) ? "มีงานพัง" : "ว่าง ไม่มีงานกำลังทำ")} />}
      <div className="box-head" style={{ height: BOX_HEAD }}>
        <div className="box-title" title={data.label}>{data.label}</div>
        <div className="box-meta">
          <span className="badge">{EXEC_LABEL[data.executor.type] ?? data.executor.type}</span>
          {data.trigger === "join" && <span className="badge">รอครบ</span>}
          {data.concurrency != null && <span className="badge">≤{data.concurrency}</span>}
        </div>
      </div>
      <div className="ports" style={{ height: rows * ROW }}>
        {data.inputs.map((p, i) => (
          <div key={p.id} className="port-label in" style={{ top: i * ROW }}>
            {p.name}{p.required === false ? <span className="muted"> (ไม่บังคับ)</span> : null}
          </div>
        ))}
        {data.outputs.map((p, i) => (
          <div key={p.id} className="port-label out" style={{ top: i * ROW }}>{p.name}</div>
        ))}
      </div>
      {live && <LiveBadge c={counts} />}
      {data.inputs.map((p, i) => (
        <Handle key={p.id} id={`in:${p.id}`} type="target" position={Position.Left}
          className="h h-in" style={{ top: BOX_HEAD + i * ROW + ROW / 2 }} />
      ))}
      {data.outputs.map((p, i) => (
        <Handle key={p.id} id={`out:${p.id}`} type="source" position={Position.Right}
          className="h h-out" style={{ top: BOX_HEAD + i * ROW + ROW / 2 }} />
      ))}
    </div>
  );
}

export default memo(BoxNodeView);
