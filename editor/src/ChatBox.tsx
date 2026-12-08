/** 🔌 ส่ง API and the 📝 แปะข้อความ gates (phase 7 item 250, owner 2 Dec 2026, server chatbox.py): the team's prompt sits
 *  in a 📝 โจทย์ทีม gate and goes with everything a box received to another company's AI. 🔌: the Server asks it and
 *  pays (💰 here: what it cost this month, and the owner's "อนุญาต"). 📋 รวมโจทย์ → 📝 วางคำตอบ: a person copies the
 *  prompt into the AI's chat page and pastes the answer back at the gate. */
import { useEffect, useState } from "react";
import { ApiError, api, type ChatMoney, type ChatUsage, type PasteDrop, type PasteWaiting } from "./api";
import { ExampleFiles } from "./ExampleFiles";
import { TEAM } from "./team/mode";
import type { ExampleRef, Executor } from "./types";

/** the companies and models the Server has prices for (compile.CHAT_MODELS) */
export const CHAT_MODELS: Record<string, { name: string; models: string[] }> = {
  openai: { name: "OpenAI (ChatGPT)", models: ["chat-latest"] },
};
export const CHAT_DEFAULT: Partial<Executor> = { provider: "openai", model: "chat-latest" };

const when = (iso: string) => new Date(iso).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" });
const usd = (n: number) => `$${n.toFixed(n < 1 ? 3 : 2)}`;
const STATE: Record<string, string> = { done: "ได้คำตอบ", reserved: "กันวงเงินไว้ (ยังไม่รู้ผล)", incomplete: "ตอบไม่ครบ (จ่ายแล้ว)",
  rejected: "ถูกปฏิเสธ (ไม่เสียเงิน)", archived_rejection: "ถูกปฏิเสธ (ไม่เสียเงิน)" };

/** "💰 $0.42 · 2 ข่าว · ยิง 3 ครั้ง · ≈ 14 บาท" of one box, this month: the times asked too, since one story asked again
 *  adds money and no story (owner 3 Dec 2026: "ยอดนี้ มันนับรายข่าว มันไม่ได้นับสะสมเหรอ") */
export function moneyText(m: ChatMoney | undefined, rate: number): string {
  if (!m) return "💰 ยังไม่อนุญาต";
  const thb = Math.round(m.usd * rate);
  return `💰 ${usd(m.usd)} · ${m.stories.toLocaleString()} ข่าว · ยิง ${m.calls.toLocaleString()} ครั้ง`
    + `${m.usd ? ` · ≈ ${thb.toLocaleString()} บาท` : ""}${m.allowed ? "" : " · ปิดอยู่"}`;
}

/** 🔌 in the box's settings: the company and model, what this box cost this month, and (owner) allow / stop */
export function ChatApiField({ ex, setEx, flow, box }: {
  ex: Executor; setEx: (patch: Partial<Executor>) => void; flow?: string; box: string;
}) {
  const [use, setUse] = useState<ChatUsage | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const load = () => { if (flow) api.chatUsage(flow).then((u) => { setUse(u); setErr(""); }).catch((e) => setErr((e as Error).message)); };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(load, [flow, box]);
  const provider = ex.provider && CHAT_MODELS[ex.provider] ? ex.provider : "openai";
  const mine = use?.boxes[box];
  const calls = (use?.recent ?? []).filter((c) => c.box === box).slice(0, 20);
  const allow = async (on: boolean) => {
    if (!flow) return;
    if (on && !window.confirm("อนุญาตให้กล่องนี้ใช้เงินจริงจากงบรายเดือนของ Server?\nรันได้เฉพาะรอบของหัวหน้าและแอดมิน")) return;
    setBusy(true);
    try { await api.chatAllow(flow, box, on); load(); }
    catch (e) { setErr(e instanceof ApiError ? e.message : String(e)); }
    finally { setBusy(false); }
  };
  return (
    <div className="field">
      <label>ส่งไปที่</label>
      <select value={provider} onChange={(e) => setEx({ provider: e.target.value as Executor["provider"], model: CHAT_MODELS[e.target.value].models[0] })}>
        {Object.entries(CHAT_MODELS).map(([k, v]) => <option key={k} value={k}>{v.name}</option>)}
      </select>
      <select value={ex.model ?? ""} onChange={(e) => setEx({ model: e.target.value })}>
        {!CHAT_MODELS[provider].models.includes(ex.model ?? "") && <option value={ex.model ?? ""}>เลือกโมเดล</option>}
        {CHAT_MODELS[provider].models.map((m) => <option key={m} value={m}>{m}</option>)}
      </select>
      <div className="muted small">Server ยิงเองด้วยคีย์ที่เก็บไว้บน Server · ใช้เงินจริงจากงบรายเดือนเดียวกับนักเขียน API ทุกตัว
        · รันได้เฉพาะรอบของหัวหน้าและแอดมิน (กด ▶ แบบไหนก็ได้ · รอบที่สมาชิกธรรมดาสั่ง กล่องนี้จะไม่ยิง) · โจทย์ = AGENTS.md ข้างล่าง + ทุกไฟล์ข้อความที่กล่องได้รับ
        · คำตอบออกทางแรกเป็น <code>บทความ/&lt;รหัสข่าว&gt;.md</code></div>
      <div className="field-head" style={{ marginTop: 8 }}>
        <span>💰 ค่าใช้จ่ายเดือนนี้{use ? ` (${use.month})` : ""}</span>
        <button className="link" onClick={load}>โหลดใหม่</button>
      </div>
      {err && <div className="form-error">{err}</div>}
      {use && (
        <>
          <div><b>{moneyText(mine, use.thb_per_usd)}</b></div>
          <div className="muted small">ทั้ง Server เดือนนี้ใช้ไป {usd(use.month_usd)} จากงบ ${use.budget_usd}
            {" "}· ≈ บาท คิดที่ {use.thb_per_usd} บาทต่อดอลลาร์ (บิลจริงเป็นดอลลาร์)</div>
          {!TEAM && (mine?.allowed
            ? <button disabled={busy} onClick={() => allow(false)}>⏸ หยุดให้กล่องนี้ใช้เงิน</button>
            : <button disabled={busy} onClick={() => allow(true)}>💰 อนุญาตให้กล่องนี้ใช้เงิน</button>)}
          {TEAM && !mine?.allowed && <div className="warn-note small">หัวหน้ายังไม่ได้อนุญาตให้กล่องนี้ใช้เงิน · รันแล้วกล่องจะไม่ยิง</div>}
          {calls.length > 0 && (
            <details className="small">
              <summary>สมุดจด {calls.length} รายการล่าสุดของกล่องนี้</summary>
              <table className="chat-calls">
                <thead><tr><th>เมื่อ</th><th>ข่าว</th><th>โทเคน เข้า/ออก</th><th>เงิน</th><th>ผล</th></tr></thead>
                <tbody>{calls.map((c) => (
                  <tr key={`${c.job}-${c.at}`}>
                    <td>{when(c.at)}</td><td>{c.story}</td>
                    <td>{c.tokens_in?.toLocaleString() ?? "-"} / {c.tokens_out?.toLocaleString() ?? "-"}</td>
                    <td>{usd(c.usd)}</td><td>{STATE[c.state] ?? c.state}</td>
                  </tr>))}</tbody>
              </table>
            </details>
          )}
        </>
      )}
    </div>
  );
}

/** 📝 โจทย์ทีม in the gate's settings (phase 7 item 250): the team's prompt, pasted or uploaded, read by every 🔌 / 📋
 *  box it is piped into */
export function PromptGateField({ text, setText, examples, setExamples }: {
  text: string; setText: (t: string) => void; examples: ExampleRef[]; setExamples: (next: ExampleRef[]) => void;
}) {
  const unread = examples.filter((f) => !/\.(md|txt)$/i.test(f.name) && !f.text?.words).map((f) => f.name);
  const load = async (f: File | undefined) => {
    if (!f) return;
    if (text.trim() && !window.confirm(`แทนที่โจทย์เดิมด้วยไฟล์ ${f.name}?`)) return;
    setText(await f.text());
  };
  const download = () => {
    const url = URL.createObjectURL(new Blob([text], { type: "text/markdown;charset=utf-8" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: "โจทย์ทีม.md" });
    a.click();
    URL.revokeObjectURL(url);
  };
  return (
    <div className="field">
      <div className="field-head">
        <span>โจทย์ของทีม (prompt)</span>
        <span className="head-actions">
          <label className="link-btn">อัปโหลด .md
            <input type="file" accept=".md,.txt,text/markdown,text/plain" hidden
              onChange={(e) => { void load(e.target.files?.[0]); e.target.value = ""; }} /></label>
          <button type="button" className="link-btn" disabled={!text} onClick={download}>ดาวน์โหลด</button>
        </span>
      </div>
      <textarea className="agents-md" rows={14} value={text} onChange={(e) => setText(e.target.value)}
        placeholder={"แปะ prompt ของทีมที่นี่ เช่น\n# หน้าที่\nเขียนข่าวไทยจากหลักฐานในไฟล์ที่แนบ\n# รูปแบบคำตอบ\nบทความ markdown มีพาดหัว"} />
      <div className="md-stats small">{text.split("\n").length.toLocaleString()} บรรทัด · {text.length.toLocaleString()} ตัวอักษร</div>
      <div className="muted small">ต่อท่อจากเกตนี้เข้ากล่อง <b>🔌 ส่ง API</b> หรือ <b>📋 รวมโจทย์</b> · ทุกข่าวได้โจทย์นี้ไปด้วย
        (📋 ใส่เป็นไฟล์ <b>โจทย์.md</b> ใน zip ของข่าว ตรงตามที่แปะทุกตัวอักษร) · บันทึกผังแล้ว รอบถัดไปใช้ฉบับใหม่</div>
      <ExampleFiles list={examples} setList={setExamples}
        empty="ยังไม่มี · แนบงานตัวอย่างที่ดีไปกับโจทย์ได้ (md, txt, pdf, jpg, png)"
        many="ตัวอย่างเยอะ ทุกไฟล์ไปกับทุกข่าว ยิ่งเยอะยิ่งช้าและเปลือง แนะนำ 2–5 ไฟล์แบบสั้น">
        📋 ใส่ทุกไฟล์ในโฟลเดอร์ <b>ตัวอย่าง/</b> ของ zip ครบทุกไบต์ · 🔌 ส่ง API ได้แค่ตัวหนังสือ (md, txt และข้อความที่อ่านจาก PDF)
        ต่อท้ายโจทย์ · อ้างในโจทย์ได้ เช่น "เขียนตามแบบ <code>ตัวอย่าง/{examples[0]?.name ?? "ข่าวดี-01.md"}</code>"
        {unread.length > 0 && <> · <b>{unread.join(", ")}</b> ไปแค่ใน zip</>}
      </ExampleFiles>
    </div>
  );
}

/** 📝 วางคำตอบ in the gate's settings: how to use it in 4 steps, and the button with how many stories wait (owner 2 Dec
 *  2026: "ตรงนี้โครตงง สรุปก๊อบตรงไหน วางตรงไหน งงไปหมด") */
export function PasteAnswerField({ flow, gate, label }: { flow?: string; gate: string; label: string }) {
  const [open, setOpen] = useState(false);
  const [n, setN] = useState<number | null>(null);
  useEffect(() => {
    if (!flow) return;
    let alive = true;
    api.pasteList(flow, gate).then((r) => { if (alive) setN(r.waiting.length); }).catch(() => { if (alive) setN(null); });
    return () => { alive = false; };
  }, [flow, gate, open]);
  return (
    <div className="field hand-field">
      {/* the button first, at the top of the side panel (owner 3 Dec 2026: no scrolling down to it) */}
      <div className="row-btns">
        <button className="primary" disabled={!flow} onClick={() => setOpen(true)}>
          📝 เปิดข่าวที่รอ{n === null ? "" : n ? ` (${n} ข่าว)` : " (ยังไม่มี)"}</button>
      </div>
      <label>วิธีใช้เกตนี้</label>
      <ol className="hand-steps">
        <li>กดปุ่ม <b>📝 เปิดข่าวที่รอ</b> ข้างบน</li>
        <li>ที่ข่าวที่จะทำ กด <b>⬇ ดาวน์โหลด zip</b></li>
        <li>เปิด ChatGPT ลากไฟล์ zip ใส่ พิมพ์ให้ทำตามโจทย์.md ในนั้น แล้วส่ง รอจนตอบเสร็จ</li>
        <li>ก๊อบคำตอบของ ChatGPT กลับมาวางในช่องใต้ข่าวนั้น แล้วกด <b>ส่งคำตอบ</b></li>
      </ol>
      <div className="muted small">zip = ที่กล่อง 📋 รวมโจทย์ ทำให้: <b>โจทย์.md</b> (โจทย์ทีม) + <b>ตัวอย่าง/</b> (ถ้าทีมแนบ)
        + ไฟล์ทุกไฟล์ของข่าว ครบทุกคำ ไม่มีย่อ ·
        คำตอบไหลออกจากเกตนี้เป็นข่าวเดิม · ไม่ใช้เงินของ Server ·
        ข่าวที่ไม่มีใครทำ กด <b>🗑 ลบข่าวนี้</b> ในหน้าต่างได้ (รอบรันจะไม่รอข่าวนั้นอีก)</div>
      {open && flow && <PasteDialog flow={flow} gate={gate} label={label} onClose={() => setOpen(false)} />}
    </div>
  );
}

/** what a person types with the zip (chatbox.ASK_LINE): the team's prompt is the zip's โจทย์.md */
const ASK_LINE = "ทำตามไฟล์ โจทย์.md ในไฟล์ zip นี้ทุกข้อ ดูแบบจากโฟลเดอร์ ตัวอย่าง (ถ้ามี) ใช้ไฟล์อื่นใน zip เป็นหลักฐาน";
const CHAT_PAGE = "https://chatgpt.com/";

function PasteDialog({ flow, gate, label, onClose }: { flow: string; gate: string; label: string; onClose: () => void }) {
  const [list, setList] = useState<PasteWaiting[] | null>(null);
  const [err, setErr] = useState("");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState("");
  const [got, setGot] = useState("");
  const [lineCopied, setLineCopied] = useState("");
  const [sent, setSent] = useState<string[]>([]);
  const [dropped, setDropped] = useState<string[]>([]);
  const [seen, setSeen] = useState("");
  const load = () => api.pasteList(flow, gate).then((r) => { setList(r.waiting); setSeen(r.seen); setErr(""); })
    .catch((e) => setErr((e as Error).message));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, [flow, gate]);
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onClose]);
  const download = async (w: PasteWaiting) => {
    setBusy(w.id); setErr("");
    try {
      const blob = await api.pasteZip(flow, gate, w.id);
      const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: `${w.story || "ข่าว"}.zip` });
      a.click();
      window.setTimeout(() => URL.revokeObjectURL(a.href), 2000);
      setGot(w.id);
    } catch (e) { setErr(`ดาวน์โหลด zip ไม่ได้: ${(e as Error).message}`); }
    finally { setBusy(""); }
  };
  const copyLine = async (w: PasteWaiting) => {
    try { await navigator.clipboard.writeText(ASK_LINE); setLineCopied(w.id); }
    catch { setErr("ก๊อบไม่ได้ · พิมพ์ข้อความเองได้เลย"); }
  };
  const send = async (w: PasteWaiting) => {
    const text = (answers[w.id] ?? "").trim();
    if (!text) { setErr("ยังไม่ได้วางคำตอบ"); return; }
    setBusy(w.id); setErr("");
    try {
      await api.pasteAnswer(flow, gate, w.id, text);
      setSent((s) => [w.story, ...s]);
      setAnswers((a) => { const { [w.id]: _gone, ...rest } = a; return rest; });
      await load();
    } catch (e) { setErr(`ส่งคำตอบไม่ได้: ${(e as Error).message}`); }
    finally { setBusy(""); }
  };
  // 🗑 ลบ (item 252, owner 3 Dec 2026: "ถ้าทีมไม่ยอมมาส่งงาน ฉันอยากให้มันลบออกได้"): the story leaves the gate, its run
  // stops waiting for it, an answer pasted for it later is refused. All = said out loud with the list seen
  const drop = async (what: PasteDrop, ask: string) => {
    if (!window.confirm(`${ask}\n\nรอบรันจะไม่รอข่าวนี้อีก · คำตอบที่ส่งมาทีหลังจะถูกปฏิเสธ · กู้คืนไม่ได้ (ถ้ายังอยากได้ ต้องรันข่าวนั้นใหม่)`)) return;
    setBusy("ids" in what ? what.ids[0] : "*"); setErr("");
    try {
      const r = await api.pasteDrop(flow, gate, what);
      setDropped((d) => [...r.stories, ...d]);
      if ("ids" in what) setAnswers((a) => { const { [what.ids[0]]: _gone, ...rest } = a; return rest; });
      else setAnswers({});
      await load();
    } catch (e) { setErr(`ลบไม่ได้: ${(e as Error).message}`); await load(); }
    finally { setBusy(""); }
  };
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal wide hand-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>📝 ข่าวที่รอวางคำตอบ · {label}</h3>
        {err && <div className="form-error">{err}</div>}
        {sent.length > 0 && <div className="hand-sent">✓ ส่งแล้ว: ข่าว {sent.join(", ")} (ไปต่อเป็นข่าวเดิมแล้ว)</div>}
        {dropped.length > 0 && <div className="hand-sent">🗑 ลบแล้ว: ข่าว {dropped.join(", ")} (รอบรันไม่รอข่าวนี้แล้ว)</div>}
        {list === null ? <div className="muted">กำลังโหลด…</div> : list.length === 0 ? (
          <div className="muted">ไม่มีข่าวรอ ✓ · ข่าวจะมารอเมื่อรอบรันส่งมาถึงเกตนี้</div>
        ) : list.map((w) => {
          const answer = answers[w.id] ?? "";
          return (
            <div key={w.id} className="hand-row">
              <div className="hand-title"><b>ข่าว {w.story}</b>
                <span className="muted small"> · รอตั้งแต่ {when(w.since)}</span>
                <button className="danger hand-drop" disabled={!!busy}
                  onClick={() => drop({ ids: [w.id] }, `ลบข่าว ${w.story} ออกจากเกตนี้?${answer.trim() ? "\n(คำตอบที่วางไว้ในช่องที่ 3 จะหายไปด้วย)" : ""}`)}>
                  {busy === w.id ? "กำลังลบ…" : "🗑 ลบข่าวนี้"}</button></div>
              <div className="hand-step">
                <span className="hand-num">1</span>
                <button disabled={!!busy} onClick={() => download(w)}>
                  {busy === w.id ? "กำลังเตรียม…" : got === w.id ? "✓ ดาวน์โหลดแล้ว · กดอีกครั้งได้" : "⬇ ดาวน์โหลด zip"}</button>
                {got === w.id && <span className="small">ไฟล์ {w.story}.zip อยู่ในโฟลเดอร์ดาวน์โหลด</span>}
              </div>
              <div className="hand-step">
                <span className="hand-num">2</span>
                <span>เปิด <a href={CHAT_PAGE} target="_blank" rel="noreferrer">ChatGPT ↗</a> ลากไฟล์ zip ใส่ช่องแชท แล้วพิมพ์
                  <i> “{ASK_LINE}” </i>
                  <button className="link-btn" onClick={() => copyLine(w)}>{lineCopied === w.id ? "✓ ก๊อบแล้ว" : "ก๊อบข้อความนี้"}</button>
                  แล้วส่ง · รอจนตอบเสร็จ</span>
              </div>
              <div className="hand-step top">
                <span className="hand-num">3</span>
                <textarea rows={6} placeholder="ก๊อบคำตอบของ ChatGPT ทั้งหมด แล้ววาง (Ctrl+V) ที่ช่องนี้" value={answer}
                  onChange={(e) => setAnswers((a) => ({ ...a, [w.id]: e.target.value }))} />
              </div>
              <div className="hand-step">
                <span className="hand-num">4</span>
                <button className="primary" disabled={!!busy || !answer.trim()} onClick={() => send(w)}>
                  {busy === w.id ? "กำลังส่ง…" : "ส่งคำตอบ"}</button>
                {!answer.trim() && <span className="muted small">วางคำตอบในช่องที่ 3 ก่อน</span>}
              </div>
            </div>
          );
        })}
        <div className="row-btns"><button onClick={load}>โหลดใหม่</button><button onClick={onClose}>ปิด</button>
          {list && list.length > 1 && seen && (
            <button className="danger" disabled={!!busy}
              onClick={() => drop({ all: true, seen }, `ลบข่าวที่รออยู่ที่เกตนี้ทั้งหมด ${list.length.toLocaleString()} ข่าว?`)}>
              {busy === "*" ? "กำลังลบ…" : `🗑 ลบทั้งหมด (${list.length.toLocaleString()} ข่าว)`}</button>)}</div>
      </div>
    </div>
  );
}
