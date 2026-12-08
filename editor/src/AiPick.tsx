import { useEffect, useState } from "react";
import { api } from "./api";
import { TEAM } from "./team/mode";
import type { AiLock } from "./types";

/** The AI a job runs with: provider, model, effort (empty = Codex with the defaults of the machine that runs it).
 *  One picker for the run dialog's "AI ที่ใช้" and the read test window (owner 12 Nov 2026: "ฉันเลือกโมเดลไม่ได้เหรอ
 *  ว่าจะทดสอบอ่านด้วยโมเดลอะไร"), so both look and remember the same way. */
export type AiChoice = { provider: string; model: string; effort: string };
type Models = Awaited<ReturnType<typeof api.aiModels>>;
/** the boxes an AI works in, the ones the run's pick or a box's 🔒 lock reach (server queue.AI_TYPES) */
export const AI_BOX_TYPES = new Set(["agent", "agent-python", "llm-cli"]);

/** the AI tools a machine may run (owner 10 Nov 2026: "ในอนาคตจะได้ใช้ค่ายไหนก็ได้ในการรันโรงงาน") */
export const PROVIDERS = [{ id: "codex", name: "Codex (OpenAI)" }, { id: "claude", name: "Claude Code (Anthropic)" }];
/** 🔒 Claude is locked on the Server (phase 7 item 248, owner 1 Dec 2026: "ช่วยเมคชัวด้วยนะว่ามันลอคได้จริงๆ ฉันไม่อยาก
 *  ให้โควต้านายกับฉันหมดซะก่อน" · "รวมถึง admin ที่สั่ง server รันด้วย"): the owner's runs and a แอดมิน's on the machines
 *  picked are Codex only; a member's run on their own machine may use Claude (their quota). The Server refuses it
 *  anyway (queue.check_provider) and its own worker never starts Claude (--no-claude): this only says so up front. */
export const CLAUDE_LOCK_WHY = "🔒 ล็อกไว้: รันด้วย Server ใช้ได้แค่ Codex (กันโควตา Claude ของเจ้าของหมด) · Claude ใช้ได้เฉพาะรอบของสมาชิกที่รันบนเครื่องตัวเอง";
/** Claude Code's model names that always mean the newest of their kind */
export const CLAUDE_MODELS = [{ id: "fable", name: "Fable (เก่งสุด)" }, { id: "opus", name: "Opus (เก่งมาก)" },
  { id: "sonnet", name: "Sonnet (สมดุล)" }, { id: "haiku", name: "Haiku (เร็ว ประหยัด)" }];
/** claude --effort (Claude Code 2.1.321 on the owner's machine, 10 Nov 2026) */
export const CLAUDE_EFFORTS = ["low", "medium", "high", "xhigh", "max"];
export const EFFORT_TH: Record<string, string> = { low: "น้อย", medium: "กลาง", high: "ลึก", xhigh: "ลึกมาก", max: "สูงสุด", ultra: "อัลตรา" };

/** The pick every AI picker opens with (owner 19 Nov 2026: "อยากให้มันตั้งค่าดีฟอลเป็น Luna high เพื่อป้องกันไม่ให้ทีม
 *  กดเลือกโมเดลแพงโดยไม่ตั้งใจ"): Luna (the first of Codex's list, gpt-6-luna when there is no list) at high.
 *  Not the machine's own default: on the owner's PC that is gpt-6.2-astra. */
export const DEFAULT_EFFORT = "high";
/** where the run window keeps its last pick (also what ▾ รันเร็ว and the read test start from) */
export const RUN_AI_PICK = "anvil.run.ai";
const FALLBACK_LUNA = "gpt-6-luna";
const tokens = (id: string) => id.toLowerCase().split(/[-_.:\s]+/);
export function lunaOf(models: Models | null): string {
  return models?.models.find((m) => tokens(m.id).includes("luna") && m.efforts.includes(DEFAULT_EFFORT))?.id ?? FALLBACK_LUNA;
}

/** The costly models (same request: "ถ้าเขาเลือก Astra / Sol หรือ Fable / Opus ระบบจะต้องมี popup แจ้งเตือนทันที"):
 *  why a pick is costly in words, or null when it is not. */
export function costlyWhy(provider: string, model: string, models: Models | null): string | null {
  // no model named: the Server runs Luna high / Sonnet high (phase 7 item 182), never the machine's own default
  if (!model) return null;
  if (provider === "claude") return model === "fable" || model === "opus" ? (CLAUDE_MODELS.find((m) => m.id === model)?.name ?? model) : null;
  if (!tokens(model).some((t) => t === "astra" || t === "sol")) return null;
  return models?.models.find((m) => m.id === model)?.name ?? model;
}

/** the popup before a costly pick goes in: true = the person means it */
export function okCostly(why: string | null): boolean {
  return !why || window.confirm(`⚠ ${why} เป็นโมเดลราคาแพง ใช้โควตา AI มากกว่ารุ่นประหยัด (Luna / Sonnet) หลายเท่า\n\n`
    + `ค่าเริ่มต้นของระบบคือ Luna · ลึก (high) ซึ่งพอสำหรับงานส่วนใหญ่\nยืนยันจะใช้ ${why} ใช่ไหม?`);
}

/** what the server gets: only the parts picked (nothing picked = undefined) */
export function aiBody(ai: AiChoice): Partial<AiChoice> | undefined {
  if (!ai.provider && !ai.model && !ai.effort) return undefined;
  return { ...(ai.provider ? { provider: ai.provider } : {}), ...(ai.model ? { model: ai.model } : {}), ...(ai.effort ? { effort: ai.effort } : {}) };
}

/** The pick remembered under storageKey (or fallbackKey), as a picker opens with it: a costly or unnamed model is not
 *  offered again by itself, Luna high is. Also what ▾ รันเร็ว runs with (phase 7 item 182: it sent none, and the
 *  machine's own default, gpt-6.2-astra, ran unasked). */
export function keptPick(storageKey: string, fallbackKey?: string): AiChoice {
  // the owner's screen runs on the Server only: a Claude pick kept from before the lock opens as Luna high (item 248)
  const fresh = { provider: "", model: FALLBACK_LUNA, effort: DEFAULT_EFFORT };
  try {
    const j = JSON.parse(localStorage.getItem(storageKey) || (fallbackKey && localStorage.getItem(fallbackKey)) || "{}");
    const kept = { provider: PROVIDERS.some((p) => p.id === j.provider) ? j.provider : "", model: String(j.model || ""), effort: String(j.effort || "") };
    return kept.model && !costlyWhy(kept.provider, kept.model, null) && !(kept.provider === "claude" && !TEAM) ? kept : fresh;
  } catch { return fresh; }
}

/** the pick in words: "GPT-6-Luna · ลึก" (names from the model list when there is one) */
export function aiLabel(ai: AiChoice, models: Models | null = null): string {
  if (ai.provider === "claude") {
    return `Claude Code · ${CLAUDE_MODELS.find((m) => m.id === ai.model)?.name ?? "Sonnet"}${ai.effort ? ` · ${EFFORT_TH[ai.effort] ?? ai.effort}` : ""}`;
  }
  const m = ai.model ? models?.models.find((x) => x.id === ai.model)?.name ?? ai.model : "Luna";
  const e = ai.effort || (ai.model ? models?.default_effort ?? "" : DEFAULT_EFFORT);
  return `${m}${e ? ` · ${EFFORT_TH[e] ?? e}` : ""}`;
}

/** the pick, remembered under storageKey and offered again next time (nothing kept there yet: the one kept
 *  under fallbackKey); the model list loads when on. A costly or "machine's own default" pick is not offered
 *  again by itself: the picker opens at Luna high, and picking it again asks again. */
export function useAiPick(storageKey: string, on = true, fallbackKey?: string) {
  const [models, setModels] = useState<Models | null>(null);
  useEffect(() => {
    if (!on) return;
    api.aiModels().then((m) => {
      setModels(m);
      // the stand-in name, and this PC's Codex calls its Luna otherwise: that one
      setAi((a) => a.provider !== "claude" && a.model === FALLBACK_LUNA && m.models.length > 0 && !m.models.some((x) => x.id === a.model)
        ? { ...a, model: lunaOf(m) } : a);
    }).catch(() => setModels({ models: [], default_model: null, default_effort: null }));
  }, [on]);
  const [ai, setAi] = useState<AiChoice>(() => keptPick(storageKey, fallbackKey));
  const effortsFor = effortsOf(models);
  const nameOf = (id: string) => models?.models.find((x) => x.id === id)?.name ?? id;
  const pickAi = (p: Partial<AiChoice>) => {
    setAi((a) => {
      const n = fitEffort({ ...a, ...p }, p, effortsFor);
      try { localStorage.setItem(storageKey, JSON.stringify(n)); } catch { /* private window */ }
      return n;
    });
  };
  /** in words: "GPT-6-Luna · ลึก" */
  const label = () => aiLabel(ai, models);
  return { models, ai, pickAi, effortsFor, nameOf, label };
}

const effortsOf = (models: Models | null) => (m: string) =>
  models?.models.find((x) => x.id === (m || models.default_model))?.efforts ?? ["low", "medium", "high", "xhigh"];

/** a model that does not offer the level picked: back to the default (every picker the same) */
function fitEffort(n: AiChoice, p: Partial<AiChoice>, effortsFor: (m: string) => string[]): AiChoice {
  if (n.provider !== "claude" && p.model !== undefined && n.effort && !effortsFor(n.model).includes(n.effort)) return { ...n, effort: "" };
  if (n.provider === "claude" && n.effort && !CLAUDE_EFFORTS.includes(n.effort)) return { ...n, effort: "" };
  return n;
}

/** The picker of a box's 🔒 locked model (phase 7 item 260): the same three drop-downs as the run dialog (AiSelects),
 *  kept in the box, not in this browser · the provider and model always named, as the Server wants. */
export function useLockPick(lock: AiLock, save: (l: AiLock) => void): AiPickState {
  const [models, setModels] = useState<Models | null>(null);
  useEffect(() => {
    api.aiModels().then(setModels).catch(() => setModels({ models: [], default_model: null, default_effort: null }));
  }, []);
  const ai: AiChoice = { provider: lock.provider, model: lock.model, effort: lock.effort ?? "" };
  const effortsFor = effortsOf(models);
  const pickAi = (p: Partial<AiChoice>) => {
    const n = fitEffort({ ...ai, ...p }, p, effortsFor);
    const provider = n.provider === "claude" ? "claude" : "codex";
    save({ provider, model: n.model || (provider === "claude" ? "sonnet" : lunaOf(models)), ...(n.effort ? { effort: n.effort } : {}) });
  };
  return { models, ai, pickAi, effortsFor, nameOf: (id: string) => models?.models.find((x) => x.id === id)?.name ?? id,
    label: () => aiLabel(ai, models) };
}

/** a lock in words: "🔒 GPT-6-Luna · ลึก" (Claude: "🔒 Claude Code · Sonnet …") */
export function lockLabel(lock: AiLock, models: Models | null = null): string {
  return `🔒 ${aiLabel({ provider: lock.provider === "claude" ? "claude" : "", model: lock.model, effort: lock.effort ?? "" }, models)}`;
}

export type AiPickState = ReturnType<typeof useAiPick>;

/** ค่าย · โมเดล · ความคิดลึก, as three drop-downs; a costly model asks first (okCostly) · claudeLocked = this run
 *  goes to the Server's machines (item 248): Claude shows, greyed out, with why */
export function AiSelects({ pick, claudeLocked }: { pick: AiPickState; claudeLocked: boolean }) {
  const { models, ai, pickAi, effortsFor } = pick;
  const pickModel = (model: string) => { if (okCostly(costlyWhy(ai.provider, model, models))) pickAi({ model }); };
  // another provider starts at its thrifty pick (Codex: Luna high · Claude Code: Sonnet high), not at a costly default
  const pickProvider = (provider: string) => pickAi(provider === "claude"
    ? { provider, model: "sonnet", effort: DEFAULT_EFFORT } : { provider, model: lunaOf(models), effort: DEFAULT_EFFORT });
  return (
    <div className="rd-ai">
      <label><span className="rd-lbl">ค่าย</span>
        <select value={ai.provider} onChange={(e) => pickProvider(e.target.value)}>
          <option value="">Codex (ค่าประจำ)</option>
          {PROVIDERS.map((p) => {
            const locked = claudeLocked && p.id === "claude";
            return <option key={p.id} value={p.id} disabled={locked} title={locked ? CLAUDE_LOCK_WHY : undefined}>{p.name}{locked ? " 🔒 ล็อกไว้" : ""}</option>;
          })}
        </select>
      </label>
      <label><span className="rd-lbl">โมเดล</span>
        {ai.provider === "claude" ? (
          <select value={ai.model} onChange={(e) => pickModel(e.target.value)}>
            {CLAUDE_MODELS.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
        ) : models && models.models.length > 0 ? (
          // no "the machine's own default" any more (phase 7 item 182): a run that names no model is Luna high
          <select value={ai.model} onChange={(e) => pickModel(e.target.value)}>
            {models.models.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
        ) : (
          // typed by hand: asked once the name is whole (on leaving the box), not at every letter
          <input placeholder="ว่าง = Luna" value={ai.model} onChange={(e) => pickAi({ model: e.target.value.trim() })}
            onBlur={() => { if (!okCostly(costlyWhy(ai.provider, ai.model, models))) pickAi({ model: lunaOf(models), effort: DEFAULT_EFFORT }); }} />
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
      {claudeLocked && <div className="hint rd-ai-lock">{CLAUDE_LOCK_WHY}</div>}
    </div>
  );
}
