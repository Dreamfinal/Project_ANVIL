import { useState } from "react";
import { DAY_NAMES, GATE_INFO, daysText, describeEnd, gateKey, uid } from "./model";
import type { AnvilEdge, AnvilNode, BoxData, Executor, GateConfig, GateData, GroupData, Port } from "./types";

export type GateActions = {
  valveOpen: (gid: string) => boolean;
  setValve: (gid: string, open: boolean) => void;
  fireClock: (gid: string) => void;
  schedule: { active: boolean; next: Record<string, string> } | null;
  setSchedule: (active: boolean) => void;
};

type Props = {
  nodes: AnvilNode[];
  node: AnvilNode | null;
  edge: AnvilEdge | null;
  gateActions: GateActions;
  onNodeData: (id: string, patch: Partial<BoxData> | Partial<GroupData> | Partial<GateData>) => void;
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

function GateInspector({ id, d, set, actions, onRemovePort, onDelete }: {
  id: string; d: GateData; set: (patch: Partial<GateData>) => void; actions: GateActions;
  onRemovePort: (pid: string) => void; onDelete: () => void;
}) {
  const info = GATE_INFO[gateKey(d)];
  const c = d.config;
  const cfg = (patch: Partial<GateConfig>) => set({ config: { ...c, ...patch } });
  const num = (v: string, min = 1) => Math.max(min, parseInt(v, 10) || min);
  /** Timer weekdays; an empty list or all 7 days is stored as "no days" = every day. */
  const setDays = (days: number[]) => {
    const { days: _old, ...rest } = c;
    set({ config: days.length && days.length < 7 ? { ...rest, days } : rest });
  };
  const many = d.gtype === "or" || d.gtype === "and" || d.gtype === "xor";
  return (
    <div className="inspector">
      <h3>เกต · {info?.name}</h3>
      {d.gtype === "not" ? (
        <div className="not-ready">ยังทำไม่เสร็จ<br />หา use case ใช้งานไม่ได้ เลยยังไม่ทำ
          <small>วางบนผังเพื่อลองไอเดียได้ แต่ถ้าต่อท่อเข้า NOT ผังจะยังรันไม่ได้</small></div>
      ) : <p className="muted small">{info?.hint}</p>}
      <div className="field"><label>ชื่อบนผัง</label><input value={d.label} onChange={(e) => set({ label: e.target.value })} /></div>

      {d.gtype === "and" && (
        <div className="field"><label>แบบรอ</label>
          <select value={c.mode ?? "pair"} onChange={(e) => cfg({ mode: e.target.value as "pair" | "all" })}>
            <option value="pair">คู่: ทุกขามาขาละ 1 ชิ้นของข่าวเดียวกัน</option>
            <option value="all">ครบทุกชิ้น: รอจนต้นทางเงียบ แล้วรวมทุกชิ้น</option>
          </select></div>
      )}

      {many && (
        <div className="field">
          <div className="field-head"><span>ขาเข้า ({d.inputs.length})</span>
            <button className="link" onClick={() => set({ inputs: [...d.inputs, { id: uid("in"), name: String(d.inputs.length + 1) }] })}>+ เพิ่มขา</button></div>
          {d.inputs.map((pt) => (
            <div key={pt.id} className="port-row">
              <input value={pt.name} onChange={(e) => set({ inputs: d.inputs.map((q) => q.id === pt.id ? { ...q, name: e.target.value } : q) })} />
              <button className="icon-btn" disabled={d.inputs.length <= 2} title="ลบขานี้ (ต้องเหลืออย่างน้อย 2)" onClick={() => onRemovePort(pt.id)}>✕</button>
            </div>
          ))}
        </div>
      )}

      {d.gtype === "delay" && (
        <div className="field"><label>หน่วงไว้กี่นาที (นับถอยหลังทีละชิ้น)</label>
          <input type="number" min={1} value={Math.max(1, Math.round((c.seconds ?? 60) / 60))} onChange={(e) => cfg({ seconds: num(e.target.value) * 60 })} />
          <div className="muted small">แต่ละชิ้นเริ่มนับเมื่อมาถึง ครบเวลาแล้วค่อยส่งต่อ</div></div>
      )}

      {d.gtype === "timeout" && (
        <div className="field"><label>รอได้นานกี่นาที</label>
          <input type="number" min={1} value={Math.round((c.seconds ?? 60) / 60)} onChange={(e) => cfg({ seconds: num(e.target.value) * 60 })} />
          <div className="muted small">ต่อขา "เริ่มนับ" จากจุดที่เริ่มรอ และขา "มาแล้ว" จากสิ่งที่รอ ถ้าไม่มาในเวลา จะส่งของจากขาเริ่มนับออกทาง "เกินเวลา"</div></div>
      )}

      {d.gtype === "buffer" && (
        <>
          <div className="field"><label>สะสมให้ครบกี่ชิ้นแล้วปล่อย</label>
            <input type="number" min={1} value={c.size ?? 10} onChange={(e) => cfg({ size: num(e.target.value) })} /></div>
          <div className="field"><label>สะสมข้ามรอบรันไหม</label>
            <select value={c.scope ?? "run"} onChange={(e) => cfg({ scope: e.target.value as "run" | "flow" })}>
              <option value="run">เฉพาะในรอบรันเดียวกัน</option>
              <option value="flow">ข้ามรอบได้ (สะสมต่อจากรอบก่อน)</option>
            </select>
            <div className="muted small">ไม่ปล่อยเองเมื่อหมดเวลา ถ้าต้องการ "ครบ N หรือถึงเวลา" ให้ต่อนาฬิกาเข้าขา "สั่งปล่อย"</div></div>
        </>
      )}

      {d.gtype === "filter" && (
        <div className="field"><label>เงื่อนไข</label>
          <div className="filter-row">
            <input placeholder="ชื่อค่า เช่น คะแนน" value={c.field ?? ""} onChange={(e) => cfg({ field: e.target.value })} />
            <select value={c.op ?? ">="} onChange={(e) => cfg({ op: e.target.value as GateConfig["op"] })}>
              {["=", "!=", ">", ">=", "<", "<=", "contains", "exists"].map((o) => (
                <option key={o} value={o}>{o === "contains" ? "มีคำว่า" : o === "exists" ? "มีค่านี้" : o}</option>))}
            </select>
            {c.op !== "exists" && <input placeholder="ค่า" value={String(c.value ?? "")}
              onChange={(e) => cfg({ value: e.target.value !== "" && !isNaN(Number(e.target.value)) ? Number(e.target.value) : e.target.value })} />}
          </div>
          <div className="muted small">กล่องก่อนหน้าแนบค่าได้ด้วยไฟล์คู่ <code>ชื่อไฟล์.values.json</code> เช่น {"{\"คะแนน\": 8}"}</div></div>
      )}

      {d.gtype === "valve" && (
        <div className="field"><label>สถานะตอนนี้</label>
          <div className="row-btns">
            <span className={`light-text ${actions.valveOpen(id) ? "on" : "off"}`}>{actions.valveOpen(id) ? "● เปิดอยู่" : "● ปิดอยู่"}</span>
            <button onClick={() => actions.setValve(id, !actions.valveOpen(id))}>{actions.valveOpen(id) ? "ปิดวาล์ว" : "เปิดวาล์ว"}</button>
          </div>
          <label className="small" style={{ marginTop: 8, display: "block" }}>
            <input type="checkbox" style={{ width: "auto" }} checked={c.open !== false} onChange={(e) => cfg({ open: e.target.checked })} /> ค่าเริ่มต้นเมื่อยังไม่เคยสั่ง: เปิด
          </label></div>
      )}

      {d.gtype === "clock" && (
        <div className="field"><label>ตั้งเวลา</label>
          <select value={c.every_minutes ? "every" : "daily"}
            onChange={(e) => set({ config: { ...(e.target.value === "every" ? { every_minutes: 60 } : { daily: "06:00" }),
                                               ...(c.days ? { days: c.days } : {}) } })}>
            <option value="daily">ตามเวลา…</option>
            <option value="every">ทุก N นาที</option>
          </select>
          {c.every_minutes
            ? <input type="number" min={1} value={c.every_minutes} onChange={(e) => cfg({ every_minutes: num(e.target.value) })} />
            : <input type="time" value={c.daily ?? "06:00"} onChange={(e) => cfg({ daily: e.target.value })} />}
          <label style={{ marginTop: 10 }}>วันที่ทำงาน · {daysText(c.days)}</label>
          <div className="day-row">
            {DAY_NAMES.map((n, i) => {
              const on = !c.days?.length || c.days.includes(i);
              const all = c.days?.length ? c.days : [0, 1, 2, 3, 4, 5, 6];
              const next = on ? all.filter((x) => x !== i) : [...all, i].sort((a, b) => a - b);
              return (
                <button key={i} className={`day${on ? " on" : ""}`} disabled={on && all.length === 1}
                  title={on && all.length === 1 ? "ต้องเหลืออย่างน้อย 1 วัน" : undefined}
                  onClick={() => setDays(next)}>{n}</button>
              );
            })}
          </div>
          <div className="row-btns">
            <button onClick={() => setDays([])}>ทุกวัน</button>
            <button onClick={() => setDays([0, 1, 2, 3, 4])}>จ–ศ</button>
          </div>
          <div className="row-btns">
            <button onClick={() => actions.fireClock(id)}>ทดสอบเดี๋ยวนี้</button>
            <button className={actions.schedule?.active ? "danger" : "primary"} onClick={() => actions.setSchedule(!actions.schedule?.active)}>
              {actions.schedule?.active ? "หยุดทำงานตามเวลา" : "เปิดใช้งานตามเวลา"}</button>
          </div>
          <div className="muted small">
            {actions.schedule?.active
              ? <>ทำงานตามเวลาอยู่ · ครั้งถัดไป {actions.schedule.next[id] ? new Date(actions.schedule.next[id]).toLocaleString("th-TH") : "—"}</>
              : "ยังไม่ทำงานตามเวลา กด 'เปิดใช้งานตามเวลา' แล้ว Server จะเริ่มรอบให้เองตามที่ตั้ง (ใช้ผังที่บันทึกล่าสุด)"}
          </div></div>
      )}

      <button className="danger" onClick={onDelete}>ลบเกต</button>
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
          <li>เลือกกรุ๊ปแล้วคลิกชิ้นส่วนในแถบซ้าย จะเพิ่มชิ้นนั้นเข้าไปในกรุ๊ป</li>
          <li>ลากกล่อง กรุ๊ป หรือเกตจาก<b>แถบชิ้นส่วนด้านซ้าย</b>มาวางบนผัง หรือวางลงในกรุ๊ปได้เลย</li>
          <li>กล่องทำงานทันทีที่มีของเข้า ถ้าต้องการเงื่อนไข (รอครบ, สะสม, รอเวลา) ให้วาง<b>เกต</b>ไว้หน้ากล่อง</li>
          <li>Delete หรือ Backspace เพื่อลบสิ่งที่เลือก</li>
        </ul>
      </div>
    );
  }

  const set = (patch: Partial<BoxData> | Partial<GroupData> | Partial<GateData>) => p.onNodeData(n.id, patch);

  if (n.type === "gate") {
    return <GateInspector id={n.id} d={n.data} set={set} actions={p.gateActions}
      onRemovePort={(pid) => p.onRemovePort(n.id, pid)} onDelete={() => p.onDeleteNode(n.id)} />;
  }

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

  const d = n.data as BoxData;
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

      <div className="muted small field">กล่องเริ่มทำงานทันทีที่มีของเข้า ถ้าอยากให้รอ (รอครบ, สะสม, รอเวลา ฯลฯ) ให้วางเกตไว้หน้ากล่อง</div>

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
