import { useState } from "react";
import { describeEnd, uid } from "./model";
import type { AnvilEdge, AnvilNode, BoxData, Executor, GroupData, Port } from "./types";

type Props = {
  nodes: AnvilNode[];
  node: AnvilNode | null;
  edge: AnvilEdge | null;
  onNodeData: (id: string, patch: Partial<BoxData> | Partial<GroupData>) => void;
  onRemovePort: (id: string, portId: string) => void;
  onEdgeData: (id: string, maxHops: number | null) => void;
  onDeleteEdge: (id: string) => void;
  onDeleteNode: (id: string) => void;
  onUngroup: (id: string) => void;
};

function PortList({ title, ports, showRequired, onChange, onRemove }: {
  title: string; ports: Port[]; showRequired?: boolean;
  onChange: (ports: Port[]) => void; onRemove: (portId: string) => void;
}) {
  return (
    <div className="field">
      <div className="field-head">
        <span>{title}</span>
        <button className="link" onClick={() => onChange([...ports, { id: uid("p"), name: `พอร์ต ${ports.length + 1}`, ...(showRequired ? { required: true } : {}) }])}>+ เพิ่ม</button>
      </div>
      {ports.length === 0 && <div className="muted small">ยังไม่มีพอร์ต</div>}
      {ports.map((p, i) => (
        <div key={p.id} className="port-row">
          <input value={p.name} onChange={(e) => onChange(ports.map((q, j) => j === i ? { ...q, name: e.target.value } : q))} />
          {showRequired && (
            <label className="small" title="ต้องมีของเข้าพอร์ตนี้ก่อน (ใช้กับโหมดรอครบ)">
              <input type="checkbox" checked={p.required !== false}
                onChange={(e) => onChange(ports.map((q, j) => j === i ? { ...q, required: e.target.checked } : q))} /> บังคับ
            </label>
          )}
          <button className="icon-btn" title="ลบพอร์ตนี้และท่อที่ต่ออยู่" onClick={() => onRemove(p.id)}>✕</button>
        </div>
      ))}
    </div>
  );
}

export default function Inspector(p: Props) {
  const [tags, setTags] = useState<string | null>(null);

  if (p.edge) {
    const e = p.edge;
    return (
      <div className="inspector">
        <h3>ท่อ</h3>
        <div className="kv"><span>จาก</span><b>{describeEnd(p.nodes, e.source, e.sourceHandle)}</b></div>
        <div className="kv"><span>ไป</span><b>{describeEnd(p.nodes, e.target, e.targetHandle)}</b></div>
        <div className="field">
          <label>เพดานรอบ (สำหรับท่อวนกลับ)</label>
          <input type="number" min={1} placeholder="ไม่จำกัด" value={e.data?.maxHops ?? ""}
            onChange={(ev) => p.onEdgeData(e.id, ev.target.value === "" ? null : Math.max(1, parseInt(ev.target.value, 10) || 1))} />
          <div className="muted small">ของเรื่องเดียวกันวิ่งผ่านท่อนี้ได้ไม่เกินกี่รอบ</div>
        </div>
        <button className="danger" onClick={() => p.onDeleteEdge(e.id)}>ลบท่อ</button>
      </div>
    );
  }

  const n = p.node;
  if (!n) {
    return (
      <div className="inspector">
        <h3>วิธีใช้</h3>
        <ul className="help">
          <li>ลากจาก <b>จุดขวา</b> (ส่ง) ไป <b>จุดซ้าย</b> (รับ) เพื่อต่อท่อ</li>
          <li>เลือกหลายกล่อง (Ctrl + คลิก หรือกด Shift ค้างแล้วลากกรอบ) แล้วกด <b>จับกรุ๊ป</b></li>
          <li>ในกรุ๊ป: จุดซ้ายด้านนอกคือทางเข้า จุดที่อยู่ข้างในคือทางส่งต่อให้กล่องแรก</li>
          <li>กด ▾ บนหัวกรุ๊ปเพื่อยุบ/ขยาย</li>
          <li>เลือกกรุ๊ปแล้วกด <b>เพิ่มกล่อง</b> จะเพิ่มกล่องเข้าไปในกรุ๊ปนั้น</li>
          <li>Delete หรือ Backspace เพื่อลบสิ่งที่เลือก</li>
        </ul>
      </div>
    );
  }

  const set = (patch: Partial<BoxData> | Partial<GroupData>) => p.onNodeData(n.id, patch);

  if (n.type === "group") {
    const d = n.data;
    return (
      <div className="inspector">
        <h3>กรุ๊ป</h3>
        <div className="field"><label>ชื่อ</label><input value={d.label} onChange={(e) => set({ label: e.target.value })} /></div>
        <PortList title="พอร์ตเข้า (ด้านซ้าย)" ports={d.inputs} onChange={(inputs) => set({ inputs })} onRemove={(pid) => p.onRemovePort(n.id, pid)} />
        <PortList title="พอร์ตออก (ด้านขวา)" ports={d.outputs} onChange={(outputs) => set({ outputs })} onRemove={(pid) => p.onRemovePort(n.id, pid)} />
        <div className="row-btns">
          <button onClick={() => p.onUngroup(n.id)}>แยกกรุ๊ป</button>
          <button className="danger" onClick={() => p.onDeleteNode(n.id)}>ลบทั้งกรุ๊ป</button>
        </div>
      </div>
    );
  }

  const d = n.data;
  const ex = d.executor;
  const setEx = (patch: Partial<Executor>) => set({ executor: { ...ex, ...patch } });
  return (
    <div className="inspector">
      <h3>กล่อง</h3>
      <div className="field"><label>ชื่อ</label><input value={d.label} onChange={(e) => set({ label: e.target.value })} /></div>
      <PortList title="พอร์ตรับ (ด้านซ้าย)" ports={d.inputs} showRequired onChange={(inputs) => set({ inputs })} onRemove={(pid) => p.onRemovePort(n.id, pid)} />
      <PortList title="พอร์ตส่ง (ด้านขวา)" ports={d.outputs} onChange={(outputs) => set({ outputs })} onRemove={(pid) => p.onRemovePort(n.id, pid)} />

      <div className="field">
        <label>ตัวทำงาน</label>
        <select value={ex.type} onChange={(e) => setEx({ type: e.target.value as Executor["type"] })}>
          <option value="passthrough">ส่งผ่าน (ทดสอบท่อ)</option>
          <option value="script">สคริปต์ / คำสั่ง</option>
          <option value="llm-cli">AI (Codex / Claude)</option>
        </select>
        {ex.type === "script" && (
          <textarea rows={3} placeholder="python my_step.py" value={ex.command ?? ""} onChange={(e) => setEx({ command: e.target.value })} />
        )}
        {ex.type === "llm-cli" && (
          <>
            <select value={ex.provider ?? "codex"} onChange={(e) => setEx({ provider: e.target.value as "codex" | "claude" })}>
              <option value="codex">Codex</option>
              <option value="claude">Claude</option>
            </select>
            <textarea rows={6} placeholder="บอกงานของกล่องนี้ เช่น อ่านข่าวแล้วสรุปไม่เกิน 3 บรรทัด เขียนลงพอร์ต สรุป" value={ex.prompt ?? ""} onChange={(e) => setEx({ prompt: e.target.value })} />
            <div className="two-col">
              <input placeholder="รุ่นโมเดล (ว่าง = ค่าเริ่มต้น)" value={ex.model ?? ""} onChange={(e) => setEx({ model: e.target.value || undefined })} />
              {(ex.provider ?? "codex") === "codex" && (
                <select value={ex.effort ?? ""} onChange={(e) => setEx({ effort: (e.target.value || undefined) as Executor["effort"] })}>
                  <option value="">ความคิดลึก: ค่าเริ่มต้น</option>
                  <option value="low">คิดน้อย (เร็ว ประหยัด)</option>
                  <option value="medium">คิดปานกลาง</option>
                  <option value="high">คิดลึก</option>
                </select>
              )}
            </div>
            <div className="muted small">กล่องนี้จะไปรันเฉพาะเครื่องที่มี {ex.provider ?? "codex"} ติดตั้งและล็อกอินไว้</div>
          </>
        )}
        <div className="muted small">อ่านของจาก in/&lt;พอร์ตรับ&gt;/ แล้วเขียนผลลง out/&lt;พอร์ตส่ง&gt;/ ไฟล์ในพอร์ตไหนจะไหลไปตามท่อของพอร์ตนั้น</div>
      </div>

      <div className="field">
        <label>โหมดรับงาน</label>
        <select value={d.trigger} onChange={(e) => set({ trigger: e.target.value as "each" | "join" })}>
          <option value="each">ทำทุกครั้งที่มีของเข้า</option>
          <option value="join">รอให้ครบทุกพอร์ตบังคับของเรื่องเดียวกัน</option>
        </select>
      </div>

      <div className="field">
        <label>ทำพร้อมกันได้สูงสุด (รวมทุกเครื่อง)</label>
        <input type="number" min={1} placeholder="ไม่จำกัด" value={d.concurrency ?? ""}
          onChange={(e) => set({ concurrency: e.target.value === "" ? null : Math.max(1, parseInt(e.target.value, 10) || 1) })} />
      </div>

      <div className="field">
        <label>ต้องใช้เครื่องที่มีแท็ก</label>
        <input placeholder="เช่น codex, gpu" value={tags ?? d.requires.join(", ")}
          onChange={(e) => setTags(e.target.value)}
          onBlur={() => { if (tags !== null) { set({ requires: tags.split(",").map((t) => t.trim()).filter(Boolean) }); setTags(null); } }} />
      </div>

      <button className="danger" onClick={() => p.onDeleteNode(n.id)}>ลบกล่อง</button>
    </div>
  );
}
