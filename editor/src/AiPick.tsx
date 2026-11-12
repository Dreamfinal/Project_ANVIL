import { useEffect, useState } from "react";
import { api } from "./api";

/** The AI a job runs with: provider, model, effort (empty = Codex with the defaults of the machine that runs it).
 *  One picker for the run dialog's "AI ที่ใช้" and the read test window (owner 12 Nov 2026: "ฉันเลือกโมเดลไม่ได้เหรอ
 *  ว่าจะทดสอบอ่านด้วยโมเดลอะไร"), so both look and remember the same way. */
export type AiChoice = { provider: string; model: string; effort: string };
type Models = Awaited<ReturnType<typeof api.aiModels>>;

/** the AI tools a machine may run (owner 10 Nov 2026: "ในอนาคตจะได้ใช้ค่ายไหนก็ได้ในการรันโรงงาน") */
export const PROVIDERS = [{ id: "codex", name: "Codex (OpenAI)" }, { id: "claude", name: "Claude Code (Anthropic)" }];
/** Claude Code's model names that always mean the newest of their kind */
export const CLAUDE_MODELS = [{ id: "fable", name: "Fable (เก่งสุด)" }, { id: "opus", name: "Opus (เก่งมาก)" },
  { id: "sonnet", name: "Sonnet (สมดุล)" }, { id: "haiku", name: "Haiku (เร็ว ประหยัด)" }];
/** claude --effort (Claude Code 2.1.321 on the owner's machine, 10 Nov 2026) */
export const CLAUDE_EFFORTS = ["low", "medium", "high", "xhigh", "max"];
export const EFFORT_TH: Record<string, string> = { low: "น้อย", medium: "กลาง", high: "ลึก", xhigh: "ลึกมาก", max: "สูงสุด", ultra: "อัลตรา" };

/** what the server gets: only the parts picked (nothing picked = undefined) */
export function aiBody(ai: AiChoice): Partial<AiChoice> | undefined {
  if (!ai.provider && !ai.model && !ai.effort) return undefined;
  return { ...(ai.provider ? { provider: ai.provider } : {}), ...(ai.model ? { model: ai.model } : {}), ...(ai.effort ? { effort: ai.effort } : {}) };
}

/** the pick, remembered under storageKey and offered again next time (nothing kept there yet: the one kept
 *  under fallbackKey); the model list loads when on */
export function useAiPick(storageKey: string, on = true, fallbackKey?: string) {
  const [models, setModels] = useState<Models | null>(null);
  useEffect(() => { if (on) api.aiModels().then(setModels).catch(() => setModels({ models: [], default_model: null, default_effort: null })); }, [on]);
  const [ai, setAi] = useState<AiChoice>(() => {
    try {
      const j = JSON.parse(localStorage.getItem(storageKey) || (fallbackKey && localStorage.getItem(fallbackKey)) || "{}");
      return { provider: PROVIDERS.some((p) => p.id === j.provider) ? j.provider : "", model: String(j.model || ""), effort: String(j.effort || "") };
    } catch { return { provider: "", model: "", effort: "" }; }
  });
  const effortsFor = (m: string) => models?.models.find((x) => x.id === (m || models.default_model))?.efforts ?? ["low", "medium", "high", "xhigh"];
  const nameOf = (id: string) => models?.models.find((x) => x.id === id)?.name ?? id;
  const pickAi = (p: Partial<AiChoice>) => {
    setAi((a) => {
      const n = { ...a, ...p };
      // a model that does not offer the level picked: back to the default
      if (n.provider !== "claude" && p.model !== undefined && n.effort && !effortsFor(n.model).includes(n.effort)) n.effort = "";
      if (n.provider === "claude" && n.effort && !CLAUDE_EFFORTS.includes(n.effort)) n.effort = "";
      try { localStorage.setItem(storageKey, JSON.stringify(n)); } catch { /* private window */ }
      return n;
    });
  };
  /** in words: "gpt-6-astra · ลึก", "ค่าประจำของเครื่อง (…)" */
  const label = () => {
    if (ai.provider === "claude") {
      return `Claude Code · ${CLAUDE_MODELS.find((m) => m.id === ai.model)?.name ?? "รุ่นประจำ"}${ai.effort ? ` · ${EFFORT_TH[ai.effort] ?? ai.effort}` : ""}`;
    }
    const m = ai.model ? nameOf(ai.model) : `ค่าประจำของเครื่อง${models?.default_model ? ` (${nameOf(models.default_model)})` : ""}`;
    const e = ai.effort || (ai.model ? "" : models?.default_effort ?? "");
    return `${m}${e ? ` · ${EFFORT_TH[e] ?? e}` : ""}`;
  };
  return { models, ai, pickAi, effortsFor, nameOf, label };
}

export type AiPickState = ReturnType<typeof useAiPick>;

/** ค่าย · โมเดล · ความคิดลึก, as three drop-downs */
export function AiSelects({ pick }: { pick: AiPickState }) {
  const { models, ai, pickAi, effortsFor, nameOf } = pick;
  return (
    <div className="rd-ai">
      <label><span className="rd-lbl">ค่าย</span>
        <select value={ai.provider} onChange={(e) => pickAi({ provider: e.target.value, model: "", effort: "" })}>
          <option value="">Codex (ค่าประจำ)</option>
          {PROVIDERS.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </label>
      <label><span className="rd-lbl">โมเดล</span>
        {ai.provider === "claude" ? (
          <select value={ai.model} onChange={(e) => pickAi({ model: e.target.value })}>
            <option value="">ค่าประจำของ Claude Code</option>
            {CLAUDE_MODELS.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
        ) : models && models.models.length > 0 ? (
          <select value={ai.model} onChange={(e) => pickAi({ model: e.target.value })}>
            <option value="">ค่าประจำของเครื่อง{models.default_model ? ` (${nameOf(models.default_model)})` : ""}</option>
            {models.models.map((m) => <option key={m.id} value={m.id}>{m.name}{m.id === models.default_model ? " · ค่าประจำ" : ""}</option>)}
          </select>
        ) : (
          <input placeholder="ว่าง = ค่าประจำของเครื่อง" value={ai.model} onChange={(e) => pickAi({ model: e.target.value.trim() })} />
        )}
      </label>
      <label title="คิดลึกขึ้น = ละเอียดขึ้น แต่ช้าขึ้นและใช้โควตามากขึ้น"><span className="rd-lbl">ความคิดลึก</span>
        <select value={ai.effort} onChange={(e) => pickAi({ effort: e.target.value })}>
          {ai.provider === "claude"
            ? <option value="">ค่าประจำของ Claude Code</option>
            : <option value="">ค่าประจำของเครื่อง{models?.default_effort ? ` (${EFFORT_TH[models.default_effort] ?? models.default_effort})` : ""}</option>}
          {(ai.provider === "claude" ? CLAUDE_EFFORTS : effortsFor(ai.model)).map((e) => <option key={e} value={e}>{EFFORT_TH[e] ?? e} ({e})</option>)}
        </select>
      </label>
    </div>
  );
}
