/** "🧪 เดโมการรัน" (owner 20 Nov 2026: "นายก็ทำเดโมที่มันใช้ได้จริง (ที่ไม่ต้องต่องานจริงๆ) ให้ฉันกด play ดูไง"): a big
 *  made-up flow and a made-up run whose pieces walk down it box by box, so what the board shows while a run goes
 *  (🎯 ไปดูงาน, 📌 ตามงาน, the glow, the dots on the pipes) can be tried with no Server and no machine.
 *  Dev server only, on the speed-check editor: http://127.0.0.1:5177/?demo=run (.claude/launch.json
 *  "anvil-editor-perf", whose /api goes nowhere, so nothing done here reaches the Server). Fetched by perf.ts, which
 *  is not in the built app. The small panel is plain DOM on purpose: a tool for trying the page, not part of it. */
import type { RunStatus } from "./api";
import { hooks } from "./perfClock";
import type { Flow } from "./types";

/** how long a piece stays at a box (ms), and where the pieces stand when the run starts (place in the line) */
const STAY_MS: [number, number] = [2500, 6000];
const START_AT = [2, 26, 47, 79];
const MACHINES = { w1: "เครื่องเดโม 1", w2: "เครื่องเดโม 2" };

type Piece = { id: string; at: number; since: number; until: number; w: string };

export function runDemo(flow: Flow) {
  const h = hooks();
  if (!h) return "not ready";
  h.show(flow);
  const line = flow.nodes.filter((n) => n.kind === "box").map((n) => n.id); // made in the order the work goes
  // the pipes a piece goes along from one box to the next (through the groups' ports in between)
  const pipesBetween = (a: string, b: string): string[] => {
    const walk = (from: string, depth: number): string[] | null => {
      for (const e of flow.edges.filter((x) => x.from.node === from)) {
        if (e.to.node === b) return [e.id];
        if (depth > 0 && !line.includes(e.to.node)) { const rest = walk(e.to.node, depth - 1); if (rest) return [e.id, ...rest]; }
      }
      return null;
    };
    return walk(a, 3) ?? [];
  };
  const rnd = () => STAY_MS[0] + Math.random() * (STAY_MS[1] - STAY_MS[0]);
  let pieces: Piece[] = [];
  let done: Record<string, number> = {}, pipes: Record<string, number> = {};
  let left: { id: string; box: string; w: string; t: number }[] = [];
  let results = 0, seq = 0, timer = 0, state: "running" | "done" = "running";
  const newPiece = (at: number, now: number): Piece =>
    ({ id: `p${++seq}`, at, since: now, until: now + rnd(), w: seq % 2 ? "w1" : "w2" });

  const status = (now: number): RunStatus => {
    const boxes: Record<string, Record<string, number | string>> = {};
    const claimed: Record<string, { w: string; s: number }[]> = {};
    for (const b of line) boxes[b] = { label: b, ...(done[b] ? { DONE: done[b] } : {}) };
    for (const p of pieces) {
      const b = line[p.at];
      boxes[b].CLAIMED = ((boxes[b].CLAIMED as number) ?? 0) + 1;
      (claimed[b] ??= []).push({ w: p.w, s: Math.round((now - p.since) / 1000) });
    }
    const total = Object.values(done).reduce((s, x) => s + x, 0);
    return {
      run_id: "demo", version_id: "demo", name: flow.name, state, created_at: new Date().toISOString(), inputs: START_AT.length,
      jobs: { DONE: total, ...(pieces.length ? { CLAIMED: pieces.length } : {}) }, boxes, gates: {}, edges: { ...pipes },
      results, dropped: 0, waiting_joins: 0,
      live: { claimed, workers: MACHINES,
        recent: left.map((r) => ({ id: r.id, box: r.box, w: r.w, ago: (now - r.t) / 1000, ports: ["out"] })) },
    } as unknown as RunStatus;
  };
  const tick = () => {
    const now = Date.now();
    left = left.filter((r) => now - r.t < 3000);
    for (const p of pieces) {
      if (now < p.until) continue;
      const from = line[p.at];
      done[from] = (done[from] ?? 0) + 1;
      left.push({ id: `${p.id}@${p.at}`, box: from, w: p.w, t: now });
      if (p.at + 1 >= line.length) { results++; p.at = -1; continue; }
      for (const e of pipesBetween(from, line[p.at + 1])) pipes[e] = (pipes[e] ?? 0) + 1;
      Object.assign(p, { at: p.at + 1, since: now, until: now + rnd() });
    }
    // a piece that came out at the end: a new one goes in at the start, so the run keeps going
    pieces = pieces.map((p) => (p.at < 0 ? newPiece(0, now) : p));
    h.setRun(status(now));
  };
  const play = () => { if (timer) return; state = "running"; timer = window.setInterval(tick, 500); tick(); paint(); };
  const pause = () => { window.clearInterval(timer); timer = 0; paint(); };
  const reset = () => {
    pause();
    const now = Date.now();
    pieces = START_AT.map((at) => newPiece(at, now)); done = {}; pipes = {}; left = []; results = 0;
  };
  const end = () => { pause(); pieces = []; state = "done"; h.setRun(status(Date.now())); paint(); };

  document.getElementById("run-demo")?.remove();
  const box = document.createElement("div");
  box.id = "run-demo";
  box.style.cssText = "position:fixed;left:12px;top:56px;z-index:60;background:#fff;border:2px solid #7a5af5;border-radius:12px;" +
    "padding:10px 12px;width:250px;box-shadow:0 6px 20px rgba(0,0,0,.18);font-size:13px;line-height:1.5";
  document.body.appendChild(box);
  const btn = (label: string, on: () => void, main = false) => {
    const b = document.createElement("button");
    b.textContent = label; b.onclick = on;
    b.style.cssText = `margin:6px 6px 0 0;padding:5px 10px;border-radius:8px;cursor:pointer;${main ? "background:#2e7d4f;color:#fff;border:1px solid #2e7d4f;font-weight:600" : ""}`;
    return b;
  };
  const paint = () => {
    box.replaceChildren();
    const head = document.createElement("div");
    head.innerHTML = "<b>🧪 เดโมการรัน</b><br><span style='color:#666'>งานจำลอง ไม่ต่อของจริง · ผัง 100 กล่อง</span>";
    box.append(head);
    if (timer) box.append(btn("⏸ หยุดชั่วคราว", pause), btn("⏹ จบรอบ", end));
    else box.append(btn(state === "done" ? "▶ รันใหม่" : "▶ รัน", () => { if (state === "done") reset(); play(); }, true), btn("↺ เริ่มใหม่", () => { reset(); h.setRun(null); paint(); }));
    const tip = document.createElement("div");
    tip.style.cssText = "margin-top:8px;color:#444";
    tip.innerHTML = timer
      ? "งาน 4 ชิ้นกำลังเดินไปตามผัง · ลองกด <b>🎯 ไปดูงาน</b> หรือ <b>📌 ตามงาน</b> กลางด้านบนของผัง · ลองกด ▾ ที่หัวกรุ๊ปเพื่อยุบ"
      : state === "done" ? "จบรอบแล้ว ดูปุ่มกลางด้านบนของผัง" : "กด ▶ รัน แล้วงานจะเริ่มเดินไปตามกล่อง";
    box.append(tip);
  };
  reset();
  paint();
  window.setTimeout(() => h.rf.fitView({ padding: 0.1 }), 300);
  return "demo ready";
}
