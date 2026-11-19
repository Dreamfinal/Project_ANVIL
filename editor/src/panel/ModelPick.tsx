import { useEffect, useRef, useState } from "react";
import { costlyWhy, DEFAULT_EFFORT, lunaOf, okCostly } from "../AiPick";
import { api } from "../api";
import type { Executor } from "../types";

type Models = Awaited<ReturnType<typeof api.aiModels>>;
// thinking levels as Codex names them, with what they mean for the person
const EFFORT: Record<string, string> = {
  low: "น้อย", medium: "กลาง", high: "ลึก", xhigh: "ลึกมาก", max: "สูงสุด", ultra: "อัลตรา",
};
const PICK_KEY = "anvil.analyze.pick"; // the last model / level picked, offered first next time

export type ModelChoice = ReturnType<typeof useModelPick>;

/** Which AI model and how hard it thinks, for the panel's AI jobs (owner's request 8 Nov 2026: the job uses
 *  exactly this pick). The list is the one the Codex of this PC shows. */
export function useModelPick(executor: Executor) {
  const [models, setModels] = useState<Models | null>(null);
  const [model, setModel] = useState("");
  const [effort, setEffort] = useState("");
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    api.aiModels().then((m) => {
      if (!alive.current) return;
      setModels(m);
      let last: { model?: string; effort?: string } = {};
      try { last = JSON.parse(localStorage.getItem(PICK_KEY) || "{}"); } catch { /* ignore */ }
      const ids = m.models.map((x) => x.id);
      // the last pick or the box's own, unless costly: else Luna high, as every AI picker (AiPick.tsx · owner 19 Nov 2026)
      const ok = (x?: string) => !!x && (!ids.length || ids.includes(x)) && !costlyWhy("", x, m);
      if (ok(last.model)) { setModel(last.model!); setEffort(last.effort || DEFAULT_EFFORT); }
      else if (ok(executor.model)) { setModel(executor.model!); setEffort(executor.effort || DEFAULT_EFFORT); }
      else { setModel(lunaOf(m)); setEffort(DEFAULT_EFFORT); }
    }).catch(() => { if (alive.current) setModels({ models: [], default_model: null, default_effort: null }); });
    return () => { alive.current = false; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const info = models?.models.find((m) => m.id === model);
  // a model that does not offer the level picked: use its own default
  useEffect(() => {
    if (info && effort && !info.efforts.includes(effort)) setEffort(info.default_effort ?? info.efforts[0]);
  }, [model]); // eslint-disable-line react-hooks/exhaustive-deps
  const remember = () => { try { localStorage.setItem(PICK_KEY, JSON.stringify({ model, effort })); } catch { /* ignore */ } };
  return { models, model, setModel, effort, setEffort, efforts: info?.efforts ?? ["low", "medium", "high"], remember };
}

export default function ModelPick({ pick, note }: { pick: ModelChoice; note: string }) {
  const { models, model, setModel, effort, setEffort, efforts } = pick;
  return (
    <>
      <div className="field">
        <label>โมเดล AI</label>
        {models && models.models.length > 0 ? (
          <div className="seg wrap">
            {models.models.map((m) => (
              <button key={m.id} className={model === m.id ? "on" : ""} title={m.id}
                onClick={() => { if (m.id === model || okCostly(costlyWhy("", m.id, models))) setModel(m.id); }}>
                {m.name}{m.id === models.default_model ? " ·ค่าประจำ" : ""}
              </button>
            ))}
          </div>
        ) : (
          <input placeholder={models ? "ชื่อโมเดล เช่น gpt-6-astra (ว่าง = ค่าประจำของ Codex)" : "กำลังโหลดรายชื่อโมเดล…"}
            value={model} onChange={(e) => setModel(e.target.value.trim())}
            onBlur={() => { if (!okCostly(costlyWhy("", model, models))) { setModel(lunaOf(models)); setEffort(DEFAULT_EFFORT); } }} />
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
        <div className="muted small">คิดลึกขึ้น = ผลละเอียดขึ้น แต่ช้าขึ้นและใช้โควตามากขึ้น · {note}</div>
      </div>
    </>
  );
}
