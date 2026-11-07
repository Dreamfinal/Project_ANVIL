import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api";
import type { Control, Executor } from "../types";

const LEVELS: [string, string][] = [
  ["น้อย", "เฉพาะสิ่งสำคัญที่ปรับบ่อย"], ["กลาง", "ทุกความสามารถและเงื่อนไขหลัก"], ["มาก", "แตกทุกเงื่อนไขย่อยเป็นปุ่ม"],
];
type Result = Awaited<ReturnType<typeof api.panelAnalyzeResult>>;

/** "ให้ AI วิเคราะห์" (phase 4 step 4): the AI drafts the controls; the person decides what to keep.
 *  Controls that are still there keep their values; new ones get their defaults; ones that disappeared
 *  are listed for the person to confirm before they are deleted. */
export default function AnalyzeDialog({ label, executor, requires, current, onApply, onClose }: {
  label: string; executor: Executor; requires: string[]; current: Control[];
  onApply: (controls: Control[], removed: string[]) => void; onClose: () => void;
}) {
  const [level, setLevel] = useState("กลาง");
  const [runId, setRunId] = useState<string | null>(null);
  const [res, setRes] = useState<Result | null>(null);
  const [err, setErr] = useState("");
  const [drop, setDrop] = useState<Set<string>>(new Set());
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);

  const start = async () => {
    setErr("");
    try {
      const r = await api.panelAnalyze({ label, executor, requires }, level, current.map((c) => ({ id: c.id, name: c.name, type: String(c.type) })));
      setRunId(r.run_id);
      const tick = async () => {
        if (!alive.current) return;
        try {
          const x = await api.panelAnalyzeResult(r.run_id);
          if (!alive.current) return;
          setRes(x);
          if (x.state === "finished" || x.state === "cancelled") return;
        } catch { /* try again */ }
        window.setTimeout(tick, 2000);
      };
      tick();
    } catch (e) { setErr((e as Error).message); }
  };
  const close = () => { if (runId && res?.state !== "finished") api.cancelRun(runId).catch(() => {}); onClose(); };

  // what the new list means for the panel as it is
  const plan = useMemo(() => {
    if (!res?.panel) return null;
    const byId = new Map(current.map((c) => [c.id, c]));
    const byName = new Map(current.map((c) => [`${c.name}|${c.type}`, c]));
    const used = new Set<string>();
    const controls = res.panel.controls.map((c) => {
      const same = byId.get(c.id) ?? byName.get(`${c.name}|${c.type}`);
      if (same && !used.has(same.id)) { used.add(same.id); return { ...c, id: same.id }; }
      return c;
    });
    const kept = controls.filter((c) => used.has(c.id)).length;
    const missing = current.filter((c) => !used.has(c.id));
    return { controls, kept, fresh: controls.length - kept, missing };
  }, [res, current]);
  const apply = () => {
    if (!plan) return;
    // controls the AI did not list again stay unless the person ticked them for deletion
    const stay = plan.missing.filter((c) => !drop.has(c.id));
    onApply([...plan.controls, ...stay], [...drop]);
  };
  const parts = res?.parts ?? [];

  return (
    <div className="modal-back" onClick={close}>
      <div className="modal wide analyze" onClick={(e) => e.stopPropagation()}>
        <h3>🤖 ให้ AI วิเคราะห์ · {label}</h3>
        {!runId && (
          <>
            <p className="small">AI อ่าน AGENTS.md ต้นฉบับ แล้วหาทุกความสามารถ เงื่อนไข และค่าที่ปรับได้ มาทำเป็นปุ่ม ·
              ไฟล์ยาวจะแบ่งเป็นช่วงตามหัวข้อ ส่งไปหลายงานพร้อมกัน · ใช้โควตา AI ช่วงละ 1 งาน ·
              รายการที่ผิดรูปแบบ หรืออ้างข้อความที่ไม่มีในต้นฉบับ ระบบให้ทำช่วงนั้นใหม่เอง</p>
            <div className="field">
              <label>ความละเอียด</label>
              <div className="seg">
                {LEVELS.map(([v, h]) => <button key={v} className={level === v ? "on" : ""} title={h} onClick={() => setLevel(v)}>{v}</button>)}
              </div>
              <div className="muted small">{LEVELS.find(([v]) => v === level)?.[1]}</div>
            </div>
            <div className="row-btns end"><button onClick={close}>ยกเลิก</button><button className="primary" onClick={start}>เริ่มวิเคราะห์</button></div>
          </>
        )}
        {runId && (
          <>
            <div className="small">
              {parts.length === 0 && "กำลังส่งงาน…"}
              {parts.map((p) => (
                <div key={p.part} className={p.status === "FAILED" || p.status === "DEAD" ? "lv-error" : ""}>
                  ช่วงที่ {p.part}: {p.status === "DONE" ? `✓ ได้ ${p.controls} ปุ่ม` : p.status === "CLAIMED" ? "AI กำลังวิเคราะห์…"
                    : p.status === "READY" ? "รอเครื่องว่าง" : p.status === "FAILED" || p.status === "DEAD" ? `✗ ไม่สำเร็จ: ${p.error ?? ""}` : p.status}
                  {p.wrong > 0 && <span className="muted"> · รายการผิด {p.wrong} ครั้ง (ทำใหม่ให้แล้ว)</span>}
                </div>
              ))}
            </div>
            {plan && (
              <div className="field">
                <b>ผลวิเคราะห์: {plan.controls.length} ปุ่ม</b>
                <div className="small">ปุ่มเดิมที่ยังอยู่ {plan.kept} (ค่าที่ตั้งไว้ไม่หาย) · ปุ่มใหม่ {plan.fresh} (ได้ค่าเริ่มต้น)</div>
                {plan.missing.length > 0 && (
                  <div className="small analyze-missing">
                    <div>ปุ่มเดิม {plan.missing.length} ปุ่มที่ AI ไม่ได้เสนออีก · ติ๊กปุ่มที่จะลบ (ไม่ติ๊ก = เก็บไว้)</div>
                    {plan.missing.slice(0, 200).map((c) => (
                      <label key={c.id} className="check">
                        <input type="checkbox" checked={drop.has(c.id)} onChange={(e) => setDrop((s) => { const n = new Set(s); if (e.target.checked) n.add(c.id); else n.delete(c.id); return n; })} />
                        {c.name}
                      </label>
                    ))}
                  </div>
                )}
              </div>
            )}
            {err && <div className="form-error">{err}</div>}
            <div className="row-btns end">
              <button onClick={close}>{plan ? "ไม่ใช้ผลนี้" : "ยกเลิก"}</button>
              {plan && <button className="primary" disabled={!plan.controls.length && !plan.missing.length} onClick={apply}>ใช้ผลนี้กับแผง</button>}
            </div>
          </>
        )}
        {err && !runId && <div className="form-error">{err}</div>}
      </div>
    </div>
  );
}
