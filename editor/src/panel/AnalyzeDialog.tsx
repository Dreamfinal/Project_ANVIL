import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api";
import StartWorker, { ensureLocalWorker } from "../StartWorker";
import type { Control, Executor } from "../types";

const LEVELS: [string, string][] = [
  ["น้อย", "เฉพาะสิ่งสำคัญที่ปรับบ่อย"], ["กลาง", "ทุกความสามารถและเงื่อนไขหลัก"], ["มาก", "แตกทุกเงื่อนไขย่อยเป็นปุ่ม"],
];
type Result = Awaited<ReturnType<typeof api.panelAnalyzeResult>>;
type Models = Awaited<ReturnType<typeof api.aiModels>>;
// thinking levels as Codex names them, with what they mean for the person
const EFFORT: Record<string, string> = {
  low: "น้อย", medium: "กลาง", high: "ลึก", xhigh: "ลึกมาก", max: "สูงสุด", ultra: "อัลตรา",
};
const PICK_KEY = "anvil.analyze.pick"; // the last model / level picked, offered first next time

/** "ให้ AI วิเคราะห์" (phase 4 step 4): the AI drafts the controls; the person decides what to keep.
 *  Controls that are still there keep their values; new ones get their defaults; ones that disappeared
 *  are listed for the person to confirm before they are deleted. */
export default function AnalyzeDialog({ label, executor, requires, current, onApply, onClose }: {
  label: string; executor: Executor; requires: string[]; current: Control[];
  onApply: (controls: Control[], removed: string[]) => void; onClose: () => void;
}) {
  const [level, setLevel] = useState("กลาง");
  // which AI model and how hard it thinks (owner's request 8 Nov 2026): the job uses exactly this pick
  const [models, setModels] = useState<Models | null>(null);
  const [model, setModel] = useState("");
  const [effort, setEffort] = useState("");
  useEffect(() => {
    api.aiModels().then((m) => {
      if (!alive.current) return;
      setModels(m);
      let last: { model?: string; effort?: string } = {};
      try { last = JSON.parse(localStorage.getItem(PICK_KEY) || "{}"); } catch { /* ignore */ }
      const ids = m.models.map((x) => x.id);
      const pick = [last.model, executor.model, m.default_model, ids[0]].find((x) => x && (!ids.length || ids.includes(x))) ?? "";
      setModel(pick);
      setEffort(last.effort || executor.effort || m.default_effort || "medium");
    }).catch(() => setModels({ models: [], default_model: null, default_effort: null }));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const modelInfo = models?.models.find((m) => m.id === model);
  const efforts = modelInfo?.efforts ?? ["low", "medium", "high"];
  // a model that does not offer the level picked: use its own default
  useEffect(() => {
    if (modelInfo && effort && !modelInfo.efforts.includes(effort)) setEffort(modelInfo.default_effort ?? modelInfo.efforts[0]);
  }, [model]); // eslint-disable-line react-hooks/exhaustive-deps
  // the analysis run of this box is remembered, so closing the page (or a reload) does not throw away
  // the AI work already paid for: opening the dialog again picks the same run up
  const KEY = `anvil.analyze.${label}`;
  const remember = (id: string | null) => { try { if (id) localStorage.setItem(KEY, id); else localStorage.removeItem(KEY); } catch { /* ignore */ } };
  const [runId, setRunId] = useState<string | null>(() => { try { return localStorage.getItem(KEY); } catch { return null; } });
  const [res, setRes] = useState<Result | null>(null);
  const [err, setErr] = useState("");
  const [drop, setDrop] = useState<Set<string>>(new Set());
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);

  const watch = (id: string) => {
    const tick = async () => {
      if (!alive.current) return;
      try {
        const x = await api.panelAnalyzeResult(id);
        if (!alive.current) return;
        if (x.state === "cancelled") { remember(null); setRunId(null); setRes(null); return; }
        setRes(x);
        if (x.state === "finished") return;
      } catch (e) {
        if ((e as Error).message.includes("404") || (e as Error).message.includes("ไม่พบ")) { remember(null); setRunId(null); return; }
      }
      window.setTimeout(tick, 2000);
    };
    tick();
  };
  useEffect(() => { if (runId) watch(runId); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const start = async () => {
    setErr("");
    try {
      await ensureLocalWorker(); // the Codex of this PC does it, no need to turn the worker on first
      try { localStorage.setItem(PICK_KEY, JSON.stringify({ model, effort })); } catch { /* ignore */ }
      const r = await api.panelAnalyze({ label, executor, requires }, level, current.map((c) => ({ id: c.id, name: c.name, type: String(c.type) })),
        model, effort);
      setRunId(r.run_id);
      remember(r.run_id);
      watch(r.run_id);
    } catch (e) { setErr((e as Error).message); }
  };
  const close = () => {
    if (runId && res?.state !== "finished") api.cancelRun(runId).catch(() => {});
    remember(null);
    onClose();
  };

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
    remember(null);
    onApply([...plan.controls, ...stay], [...drop]);
  };
  const parts = res?.parts ?? [];

  return (
    <div className="modal-back" onClick={close}>
      <div className="modal wide analyze" onClick={(e) => e.stopPropagation()}>
        <h3>🤖 ให้ AI วิเคราะห์ · {label}</h3>
        {!runId && (
          <>
            <p className="small">AI อ่าน AGENTS.md ต้นฉบับ แล้วหาสิ่งที่คุณอาจอยากปรับ มาทำเป็นปุ่ม พร้อมคำอธิบายเปิด/ปิด และตัวอย่างผลงานของแต่ละค่า ·
              ไฟล์ยาวจะแบ่งเป็นช่วงตามหัวข้อ ส่งไปหลายงานพร้อมกัน แล้ว<b>ตรวจทานทั้งแผงอีก 1 งาน</b> (รวมปุ่มซ้ำ จัดหมวด เอาปุ่มที่ไม่ควรมีออก) ·
              ใช้โควตา AI ช่วงละ 1 งาน + ตรวจทาน 1 งาน · รายการที่ผิดรูปแบบ ระบบให้ทำใหม่เอง</p>
            <div className="field">
              <label>ความละเอียด</label>
              <div className="seg">
                {LEVELS.map(([v, h]) => <button key={v} className={level === v ? "on" : ""} title={h} onClick={() => setLevel(v)}>{v}</button>)}
              </div>
              <div className="muted small">{LEVELS.find(([v]) => v === level)?.[1]}</div>
            </div>
            <div className="field">
              <label>โมเดล AI</label>
              {models && models.models.length > 0 ? (
                <div className="seg wrap">
                  {models.models.map((m) => (
                    <button key={m.id} className={model === m.id ? "on" : ""} title={m.id} onClick={() => setModel(m.id)}>
                      {m.name}{m.id === models.default_model ? " ·ค่าประจำ" : ""}
                    </button>
                  ))}
                </div>
              ) : (
                <input placeholder={models ? "ชื่อโมเดล เช่น gpt-6-astra (ว่าง = ค่าประจำของ Codex)" : "กำลังโหลดรายชื่อโมเดล…"}
                  value={model} onChange={(e) => setModel(e.target.value.trim())} />
              )}
            </div>
            <div className="field">
              <label>ความคิดลึก</label>
              <div className="seg wrap">
                {efforts.map((e) => (
                  <button key={e} className={effort === e ? "on" : ""} title={e} onClick={() => setEffort(e)}>
                    {EFFORT[e] ?? e} <span className="muted">({e})</span>
                  </button>
                ))}
              </div>
              <div className="muted small">คิดลึกขึ้น = ผลละเอียดขึ้น แต่ช้าขึ้นและใช้โควตามากขึ้น · ใช้ทั้งตอนวิเคราะห์และตอนตรวจทานทั้งแผง</div>
            </div>
            <div className="row-btns end"><button onClick={close}>ยกเลิก</button>
              <button className="primary" disabled={!models} onClick={start}>เริ่มวิเคราะห์</button></div>
          </>
        )}
        {runId && (
          <>
            <div className="small">
              {parts.length === 0 && "กำลังส่งงาน…"}
              {parts.map((p) => (
                <div key={p.part} className={p.status === "FAILED" || p.status === "DEAD" ? "lv-error" : ""}>
                  ช่วงที่ {p.part}: {p.status === "DONE" ? `✓ ได้ ${p.controls} ปุ่ม` : p.status === "CLAIMED" ? "AI กำลังวิเคราะห์…"
                    : p.status === "READY" ? "รอคิว" : p.status === "FAILED" || p.status === "DEAD" ? `✗ ไม่สำเร็จ: ${p.error ?? ""}` : p.status}
                  {p.wrong > 0 && <span className="muted"> · รายการผิด {p.wrong} ครั้ง (ทำใหม่ให้แล้ว)</span>}
                </div>
              ))}
            </div>
            {res?.state === "reviewing" && (
              <div className="worker-note ok">ทุกช่วงเสร็จแล้ว · AI กำลัง<b>ตรวจทานทั้งแผง</b>: รวมปุ่มซ้ำ จัดหมวด ตั้งชื่อให้อ่านง่าย
                และเอาปุ่มที่ไม่ควรมีออก (ใช้โควตาอีก 1 งาน)</div>
            )}
            {res?.review?.state === "done" && (
              <div className="small analyze-review">
                ✓ ตรวจทานแล้ว: เก็บ <b>{res.review.kept}</b> จาก {res.review.before} ปุ่ม · {res.review.groups} หมวด
                {(res.review.removed?.length ?? 0) > 0 && (
                  <details><summary>เอาออก {res.review.removed!.length} ปุ่ม (ดูเหตุผล)</summary>
                    <ul>{res.review.removed!.slice(0, 300).map((r) => <li key={r.id}><b>{r.name}</b> — {r.why}</li>)}</ul>
                  </details>
                )}
              </div>
            )}
            {res?.review?.state === "failed" && (
              <div className="worker-note warn">ตรวจทานทั้งแผงไม่สำเร็จ ({res.review.error}) · ผลนี้ยังไม่ได้ตรวจทาน อาจมีปุ่มซ้ำหรือชื่อที่อ่านยาก</div>
            )}
            {parts.some((p) => p.status === "READY") && (
              <div className="worker-note warn">มีช่วงที่ยังรอคิว <StartWorker /></div>
            )}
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
