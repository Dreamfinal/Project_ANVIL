import { useEffect, useMemo, useState } from "react";
import { AiSelects, aiBody, RUN_AI_PICK, useAiPick } from "./AiPick";
import { api, runnable, runnableAll, type BoxLimit, type ProjectRow, type RunPreset, type RunSettings, type SavedRun, type StockBox, type StockPiece, type WorkersState } from "./api";
import { colorOf } from "./machines";
import type { AnvilNode } from "./types";

import { groupEntries, savedNow, toSettings, type PortInput } from "./runSettings";
export { toSettings, type PortInput };

/** a "?" that explains on hover (owner 22 Nov 2026: "ถ้ามี ? แล้วโฮเวอเม้าแล้วมีอธิบายก็จะช่วยได้มาก"); inside a label it
 *  does not pick the option */
function Tip({ text }: { text: string }) {
  return <span className="qtip" title={text} aria-label={text} role="img" onClick={(e) => e.preventDefault()}>?</span>;
}

// "จำนวนและเป้าหยุด" (phase 7 item 190, owner 22 Nov 2026: "ให้มันเป็นไปในทางเดียวกัน ไม่ใช่ตัดผ้าแปะๆ"): one rule in every
// mode, as the Server does it (queue._fill, claim): no more than n jobs of the run at once, all boxes together, and
// pieces go into the first boxes only while the run has room, so what goes on to the next box gets the free place first
const SHARE_TIP = "พร้อมกัน n งาน = ทั้งรอบมีงานรวมกันไม่เกิน n งาน ทุกกล่องแบ่งกันใช้ ไม่ได้แยกให้แต่ละกล่อง\n"
  + "ของเข้ากล่องแรกได้เมื่อทั้งรอบยังไม่เต็ม n เท่านั้น งานที่ไหลไปกล่องถัดไปจึงได้ช่องว่างก่อน\n"
  + "เช่น ตั้ง 20: กล่อง 1 ทำ 20 → เสร็จ 5 → กล่อง 1 ทำ 15 กล่อง 2 ทำ 5 → กล่อง 2 เสร็จ 5 กล่อง 1 เสร็จอีก 10 → กล่อง 1 ทำ 5 กล่อง 2 ทำ 10 กล่อง 3 ทำ 5";
const AT_ONCE_TIP = SHARE_TIP + "\n\nแถวกล่อง: กล่องนี้ใช้ช่องได้ทีละไม่เกินเท่านี้ จากโควตาของทั้งรอบ";
const TAKE_TIP = "ทั้งรอบ: ของเข้ากล่องแรกไม่เกินเท่านี้ (ของใหม่นับเป็นชุด ของที่คานับเป็นชิ้น) · ไม่ติ๊ก = ทั้งหมด\n\n"
  + "แถวกล่อง: กล่องนี้เริ่มทำครบเท่านี้แล้วหยุดรับ งานที่พังก็นับ · ของที่มาถึงทีหลังคาไว้หน้ากล่อง ไม่หาย";
const GOOD_TIP = "ทั้งรอบ: หยุดทั้งรอบเมื่อได้ผลที่ปลายทางครบเท่านี้\n\n"
  + "แถวกล่อง: กล่องนี้ทำต่อจนส่งของต่อให้กล่องถัดไปได้ครบเท่านี้ งานที่พัง หรือทำจบแต่ไม่ส่งอะไรออก ไม่นับ · "
  + "ไม่เริ่มงานเกินที่ยังขาด · ของที่มาถึงทีหลังคาไว้หน้ากล่อง ไม่หาย";
const TIPS = {
  stock: "ทำของที่รออยู่หน้ากล่องตอนนี้ แล้วจบรอบ · ไม่ใส่ของใหม่ · ไม่รับของที่มาถึงทีหลัง\n\n" + SHARE_TIP,
  new: "พิมพ์หรือแนบไฟล์เป็นของชิ้นใหม่ ใส่เข้ากล่องแรก · 1 ชุด = ของทั้งหมดที่ใส่ในข้อ 2 หนึ่งครั้ง · ของที่รออยู่หน้ากล่องไม่ถูกแตะ\n\n" + SHARE_TIP,
  both: "ทำของที่รออยู่หน้ากล่องทั้งหมด และใส่ของใหม่ไปด้วยในรอบเดียว · \"รับเข้า\" นับเป็นชุดของใหม่\n\n" + SHARE_TIP,
  wait: "ทำของที่รออยู่ก่อน แล้วเฝ้ากล่องต่อ · งานที่กล่องก่อนหน้าส่งมาระหว่างนั้น (จากเครื่องไหนหรือรอบไหนก็ได้) หยิบมาทำเอง "
    + "จนรับเข้าครบ หรือถึงเป้าหยุด\n\n" + SHARE_TIP,
} as const;
const CAP_ROWS_ALL = 8; // a run of more boxes than this lists only the boxes given a row (+ ตั้งเพดานให้กล่อง…)

type Props = {
  /** the factory open in the editor */
  flowName: string;
  entries: string[];
  entryPorts?: string[];
  nodes: AnvilNode[];
  /** the pipes (for "รันเฉพาะกรุ๊ป": which boxes of the group new pieces go into) */
  edges: { source: string; target: string }[];
  workers: WorkersState | null;
  colors: Record<string, string>;
  busy: boolean;
  /** why the last ▶ did not start (phase 7 item 91: said only in the toast, under this window, gone in 3.5 s) */
  failed?: string | null;
  presets: RunPreset[];
  /** phase 7 10E: what waits at each box of this factory */
  stock: Record<string, StockBox>;
  onSavePreset: (name: string, s: SavedRun) => void;
  onDeletePreset: (id: string) => void;
  onStart: (inputs: PortInput[], settings: RunSettings) => void;
  onStartLocalWorker: () => void;
  onClose: () => void;
  /** phase 7 item 5: run from the team web, on the member's own machine only */
  team?: { worker: { name: string; online: boolean } | null };
  /** "▶ ทำ" on a box (owner 12 Nov 2026: "ถ้ารันจากตรงนี้ มันจะใช้ astra สูงสุดเลย แทนที่จะเลือกโมเดลได้"): open set to
   *  that box alone, working on what waits for it, so the AI can be picked like any run */
  startBox?: string;
  /** ⚙ ปรับแต่ง on a saved run in the ▾ menu: open with it loaded, to change and save over */
  startPreset?: string;
  /** what was selected on the board when ▶ รัน was pressed (owner 12 Nov 2026: "ถ้ากดกล่องไหนคาไว้ พอกดรัน มันจะติ๊กกล่องนั้น
   *  ให้เป็นค่าเริ่ม"): a box opens set to that box, one group to that group, several boxes or groups to หลายกล่อง with
   *  those boxes ticked (phase 7 item 131: nothing filled in between) */
  pick?: string[];
  onUpdatePreset?: (id: string, name: string, s: SavedRun) => void;
};

// what the window opens with: the smaller way (หลักที่ 2), one job at once, one set of new pieces in · except "หยิบ":
// "ทั้งหมด" is ticked (feedOn false; owner 29 Nov 2026: "ตรงช่องหยิบทั้งหมด ควรจะติ๊กให้แบบดีฟอลนะ ว่าหยิบทั้งหมด ถ้าใครไม่อยาก
// หยิบหมดค่อยมาติ๊กออก"): the owner's choice for this one box, shown ticked with the count, and the run still says
// {"all": true} itself (runSettings.toSettings), the Server never takes a missing count as all · in 📡 เฝ้ากล่อง the
// same tick is "ไม่จำกัด", which asks for a stop target before ▶ (problems)
export const DEFAULT_RUN: SavedRun = { perSet: 1, atOnce: 1, feedOn: false, feedN: 1, stOut: false, nOut: 1, stTok: false, nTok: 600000,
  stTime: false, nTime: 60, how: "finish" };

/** boxes in the order drawn, group by group: the groups (and boxes outside any) left to right, then top to bottom,
 *  and inside a group its boxes the same way; the order of "ตั้งแต่กล่อง…ถึงกล่อง…". Owner 12 Nov 2026: "ตัวกรุ๊ปมีหลายอัน
 *  แต่เวลาจะกดรัน มันยังเรียงแบบซ้ายไปขวาอยู่ … อยากให้กล่องเวลาเลือกตอนรันมันเรียงตรงกับผังหน่อย" (before, every box by x
 *  alone: กรุ๊ป 1F drawn under กรุ๊ป 1 had its boxes mixed in with 1's) */
export function boxesInOrder(nodes: AnvilNode[]): AnvilNode[] {
  const groups = new Set(nodes.filter((n) => n.type === "group").map((n) => n.id));
  const kids = new Map<string, AnvilNode[]>();
  for (const n of nodes) if (n.type === "box" || n.type === "group") {
    const k = n.parentId && groups.has(n.parentId) ? n.parentId : "";
    kids.set(k, [...(kids.get(k) ?? []), n]);
  }
  const out: AnvilNode[] = [];
  const walk = (pid: string) => {
    for (const n of [...(kids.get(pid) ?? [])].sort((a, b) => a.position.x - b.position.x || a.position.y - b.position.y)) {
      if (n.type === "box") out.push(n); else walk(n.id);
    }
  };
  walk("");
  return out;
}

/** the boxes in order cut into the groups drawn at the top of the board (boxes outside any group together): the rows of
 *  the run window's box strip, each with its group's name */
function rowsOf(order: AnvilNode[], nodes: AnvilNode[]): { key: string; label: string | null; boxes: AnvilNode[] }[] {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const top = (n: AnvilNode): AnvilNode => { const p = n.parentId ? byId.get(n.parentId) : undefined; return p && p.type === "group" ? top(p) : n; };
  const rows: { key: string; label: string | null; boxes: AnvilNode[] }[] = [];
  for (const n of order) {
    const t = top(n), g = t.type === "group" ? t : null, key = g ? g.id : "";
    const last = rows[rows.length - 1];
    if (last && last.key === key) last.boxes.push(n);
    else rows.push({ key: key || `loose${rows.length}`, label: g && g.type === "group" ? g.data.label : null, boxes: [n] });
  }
  for (const r of rows) if (r.key.startsWith("loose")) r.key = `${r.key}:${r.boxes[0].id}`;
  return rows;
}

/** what was selected on the board when ▶ รัน was pressed (boxes, groups: the boxes inside), in order: those boxes only,
 *  nothing filled in between (phase 7 item 131) */
function pickedBoxes(order: AnvilNode[], nodes: AnvilNode[], pick: string[] | undefined): string[] {
  if (!pick?.length) return [];
  const inside = (gid: string): string[] => nodes.filter((n) => n.parentId === gid).flatMap((n) => (n.type === "group" ? inside(n.id) : [n.id]));
  const ids = new Set(pick.flatMap((id) => { const n = nodes.find((m) => m.id === id); return n?.type === "group" ? inside(id) : [id]; }));
  return order.filter((n) => ids.has(n.id)).map((n) => n.id);
}

/** the boxes a saved run ticked, as they are in the flow now; one from before item 131 (ตั้งแต่…ถึง…) ticks every box
 *  between its two in the strip's order */
function savedTicks(order: AnvilNode[], s: SavedRun): string[] {
  if (s.boxes?.length) return order.filter((n) => s.boxes!.includes(n.id)).map((n) => n.id);
  const a = order.findIndex((n) => n.id === s.from), b = order.findIndex((n) => n.id === s.to);
  return a >= 0 && b >= a ? order.slice(a, b + 1).map((n) => n.id) : [];
}

const AI_TYPES = new Set(["agent", "agent-python", "llm-cli"]);


const fmt = (n: number) => n.toLocaleString("th-TH");
const tok = (n: number) => (n >= 1e6 ? `${(n / 1e6).toFixed(2).replace(/\.?0+$/, "")} ล้าน` : n >= 1000 ? `${Math.round(n / 1000)}k` : String(n));

/** phase 7 10F (owner's choice from docs/demo/phase7-run-scope.html, 10 Nov 2026): "รันกล่องเดียว รันหลายกล่อง
 *  รันโรงงานเดียว รันหลายโรงงาน รันทุกโรงงานพร้อมกัน" */
type Scope = "box" | "range" | "group" | "fac" | "multi" | "all";
const SCOPES: { k: Scope; ic: string; t: string; hint: string }[] = [
  { k: "box", ic: "▣", t: "กล่องเดียว", hint: "กดชื่อกล่องในแถบข้างล่าง · กล่องนั้นทำงานกล่องเดียว ผลคาไว้ที่กล่องนั้น (เหมือนปุ่ม ▶ ทำต่อ บนกล่อง)" },
  // phase 7 item 131 (owner 18 Nov 2026: "การเลือกหลายกล่องคือมันต้องติ๊กเลย ว่าอยากรันกล่องไหน เช่นติ๊กว่า 1 3 5 มันก็จะ
  // รันกล่อง 1 3 5 ไม่ใช่ รัน 1 2 3 4 5"): before, the first and the last box, every box between them ran
  { k: "range", ic: "▭▭", t: "หลายกล่อง", hint: "ติ๊กกล่องที่จะรันในแถบข้างล่าง (กดอีกครั้งเพื่อเอาออก) · รันเฉพาะกล่องที่ติ๊ก กล่องที่ไม่ติ๊กไม่รัน" },
  // phase 7 item 101 (owner 17 Nov 2026: "จริงๆมันคือโหมดรันหลายกล่องนั่นแหละ แต่แทนที่ user จะกดเลือกกล่องไหนถึงกล่องไหน
  // ก็เป็นเลือกกรุ๊ปแทนไง")
  { k: "group", ic: "▢", t: "กรุ๊ปเดียว", hint: "กดชื่อกรุ๊ป (หรือกล่องไหนก็ได้ในกรุ๊ป) ในแถบข้างล่าง · ทุกกล่องในกรุ๊ปทำงาน ของที่ไหลออกนอกกรุ๊ปคาไว้รอกล่องถัดไป" },
  { k: "fac", ic: "🏭", t: "โรงงานเดียว", hint: "ทั้งผังที่เปิดอยู่" },
  { k: "multi", ic: "🏭🏭", t: "หลายโรงงาน", hint: "ติ๊กโรงงานที่จะรัน · ของไหลข้ามท่อแล้วทำต่อที่โรงงานถัดไปในรอบเดียวกัน" },
  { k: "all", ic: "🌐", t: "ทุกโรงงาน", hint: "ทุกโรงงานพร้อมกัน · ใส่ของใหม่ที่โรงงานนี้ และ/หรือ ทำต่อของที่คาอยู่ในทุกโรงงาน" },
];
/** what waits in a factory: pieces any box there would take (a piece going to two boxes counts twice; one waiting for a
 *  gate that chooses the way counts once, at that gate) */
const waiting = (st: Record<string, StockBox> | undefined) => Object.values(st ?? {}).reduce((a, b) => a + b.ready + (b.check ?? 0), 0);

export default function RunDialog({ flowName, entries, entryPorts, nodes, edges, workers, colors, busy, failed, presets, stock, onSavePreset, onDeletePreset,
  onStart, onStartLocalWorker, onClose, team, startBox, startPreset, onUpdatePreset, pick }: Props) {
  const order = useMemo(() => boxesInOrder(nodes), [nodes]);
  const rows = useMemo(() => rowsOf(order, nodes), [order, nodes]);
  const label = (id: string) => { const n = nodes.find((m) => m.id === id); return n && n.type === "box" ? n.data.label : id; };
  // one group selected on the board when ▶ รัน was pressed: open set to that group (phase 7 item 101)
  const [pickedGroup] = useState(() => (!startBox && pick?.length === 1 && rows.some((r) => r.label != null && r.key === pick[0]) ? pick[0] : null));
  // one box selected: "กล่องเดียว"; several: "หลายกล่อง" with those ticked
  const [picked0] = useState(() => (startBox || pickedGroup ? [] : pickedBoxes(order, nodes, pick)));
  const [s, setS] = useState<SavedRun>(() => (startBox ? { ...DEFAULT_RUN, from: startBox, to: startBox }
    : picked0.length === 1 ? { ...DEFAULT_RUN, from: picked0[0], to: picked0[0] } : DEFAULT_RUN));
  // "หลายกล่อง" (phase 7 item 131): the boxes ticked, in the strip's order
  const [ticked, setTicked] = useState<string[]>(picked0.length > 1 ? picked0 : []);
  const [presetId, setPresetId] = useState("");
  const [scope, setScopeState] = useState<Scope>(startBox ? "box" : pickedGroup ? "group" : picked0.length ? (picked0.length === 1 ? "box" : "range") : "fac");
  const [gid, setGid] = useState<string | null>(pickedGroup);
  const [naming, setNaming] = useState<string | null>(null);
  // a team member's machine only takes runs that member starts (phase 7 item 2): not offered here
  const machines = (workers?.workers ?? []).filter((w) => w.approved && !w.member);
  const [off, setOff] = useState<Set<string>>(new Set()); // machines not used this time
  const [vals, setVals] = useState<Record<string, PortInput>>({});
  const [error, setError] = useState<string | null>(null);
  // where the pieces come from: box/range = what waits in front of the first box and/or new ones, or "📡 เฝ้ากล่อง หยิบงานที่ไหลมา" (was "⏳ รอรับงาน")
  // (phase 7 item 172): what waits now and what comes to them later; else both ticks
  const [src, setSrc] = useState<"stock" | "new" | "both" | "wait" | null>(startBox ? "stock" : null);
  // a flow that starts only at an inbox (no start box to put new pieces in): what waits there is the work
  const [useNew, setUseNew] = useState(entries.length > 0);
  const [useStock, setUseStock] = useState(entries.length === 0);
  const [onward, setOnward] = useState<"wait" | "go">("wait");
  const [facs, setFacs] = useState<ProjectRow[] | null>(null);
  const [picked, setPicked] = useState<Set<string> | null>(null);
  const [others, setOthers] = useState<Record<string, Record<string, StockBox>>>({});
  // the parts that fold (เครื่องที่รัน · จำนวนชุดและเป้าหยุด): folded, their head says what is set
  const [openSec, setOpenSec] = useState<Record<string, boolean>>({});
  // the boxes given a row by hand in a long flow ("+ ตั้งเพดานให้กล่อง…", phase 7 item 190)
  const [capExtra, setCapExtra] = useState<string[]>([]);
  // 🤖 the AI model / effort of this run (owner 10 Nov 2026: "ค่าเริ่มต้นโมเดลตอนนี้มันรันด้วย luna medium มันต้องมีปุ่ม
  // ให้ปรับก่อนกดรันนะ"): empty = each box's own setting; the last pick is offered again next time
  const aiBoxes = nodes.filter((n) => n.type === "box" && AI_TYPES.has(n.data.executor.type)).length;
  const aiPick = useAiPick(RUN_AI_PICK, aiBoxes > 0);
  const amountN = aiBoxes > 0 ? 5 : 4; // "จำนวนชุดและเป้าหยุด": its number (no AI box = no part 3 "AI ที่ใช้")
  const { ai } = aiPick;

  // the factories and their pipes (for "หลายโรงงาน / ทุกโรงงาน" and "รันต่อตามท่อ"); the team web: only those open to the team
  useEffect(() => {
    let alive = true;
    api.projectsOverview().then((r) => { if (alive) setFacs(r.projects.filter((p) => !p.missing)); }).catch(() => { if (alive) setFacs([]); });
    return () => { alive = false; };
  }, []);
  const sendsOf = (n: string) => facs?.find((f) => f.name === n)?.sends ?? [];
  const chain = useMemo(() => { // this factory and every one its pipes reach
    const out = [flowName], todo = [flowName];
    while (todo.length) for (const t of sendsOf(todo.pop()!)) if (!out.includes(t) && facs?.some((f) => f.name === t)) { out.push(t); todo.push(t); }
    return out;
  }, [facs, flowName]); // eslint-disable-line react-hooks/exhaustive-deps
  const chosen: string[] = scope === "multi" ? [...(picked ?? new Set([flowName, ...sendsOf(flowName)]))].filter((n) => n === flowName || facs?.some((f) => f.name === n))
    : scope === "all" ? [flowName, ...(facs ?? []).map((f) => f.name).filter((n) => n !== flowName)]
    : scope === "fac" && onward === "go" ? chain : [flowName];
  // what waits in the other factories, asked when they come into the run
  useEffect(() => {
    for (const n of chosen) if (n !== flowName && !(n in others)) {
      api.stock(n).then((r) => setOthers((o) => ({ ...o, [n]: r.boxes }))).catch(() => setOthers((o) => ({ ...o, [n]: {} })));
    }
  }, [chosen.join("|")]); // eslint-disable-line react-hooks/exhaustive-deps

  const one = scope === "box";
  // "หลายกล่อง" (phase 7 item 131): the boxes ticked, only those; "รันเฉพาะกรุ๊ป" (phase 7 item 101): the boxes of the
  // group picked. Both go to the Server as a list of boxes, and run the same way (queue.group_range)
  const many = scope === "range";
  const grp = scope === "group";
  const groupRows = rows.filter((r) => r.label != null);
  const gRow = grp ? groupRows.find((r) => r.key === gid) ?? null : null;
  const tickSet = useMemo(() => new Set(ticked), [ticked]);
  const setIds = useMemo(() => (grp ? gRow?.boxes.map((n) => n.id) ?? [] : many ? order.filter((n) => tickSet.has(n.id)).map((n) => n.id) : []),
    [grp, many, gRow, order, tickSet]);
  const setEntries = useMemo(() => groupEntries(setIds, nodes, edges), [setIds, nodes, edges]);
  const several = grp || many;
  const boxy = one || several; // what waits in front of the boxes picked, new pieces into the first of them
  const from = one ? (s.from ?? order.find((n) => runnable(stock[n.id]) > 0)?.id ?? entries[0] ?? order[0]?.id) : undefined;
  // the box picked is brought into view in the strip (a long flow scrolls sideways); not on each tick, the strip stays
  useEffect(() => {
    document.querySelector(".rd-rows button.end, .rd-rows button.first")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [from, scope, gid]);
  // with what waits at a check in front of them (🛢 ถังจำ / IF, phase 7 item 114): "▶" takes it through the check
  const firstReady = several ? runnableAll(setIds.map((b) => stock[b])) : from ? runnable(stock[from]) : 0;
  // stories in front of an AND gate "จับคู่" still missing a leg (phase 7 item 113): ▶ does not take them
  const firstShort = several ? setIds.reduce((a, b) => a + (stock[b]?.short ?? 0), 0) : from ? stock[from]?.short ?? 0 : 0;
  const firstName = grp ? `กรุ๊ป ${gRow?.label ?? ""}` : many ? (setIds.length ? `กล่องที่ติ๊ก (${fmt(setIds.length)} กล่อง)` : "กล่องที่ติ๊ก") : from ? label(from) : "กล่องนี้";
  const srcNow = src ?? (firstReady > 0 ? "stock" : "new");
  // 📡 เฝ้ากล่อง: what waits now, then what comes to the boxes until a stop target (no new pieces)
  const waitOn = boxy && srcNow === "wait";
  const wantNew = boxy ? srcNow === "new" || srcNow === "both" : useNew;
  const wantStock = boxy ? srcNow !== "new" : useStock;
  const stockAll = chosen.reduce((a, n) => a + waiting(n === flowName ? stock : others[n]), 0);

  // 🎯 โหมดโฟกัส (phase 7 item 104, owner 17 Nov 2026: "ตอนรันจะมีเมนูให้เลือกเป็นโหมดโฟกัส ว่าอยากจะรันงานไหน เป็นพิเศษ ถ้าเลือกมันจะ
  // รันแค่งานที่เราเลือก · เช่นเขาอาจจะเลือกรันงานที่ 1 3 4 6 จากทั้งหมด 10 งาน"): what waits for the box (or the group's boxes),
  // in the order it is worked on, ticked one by one; only those are taken
  const [focus, setFocus] = useState(false);
  const [focusList, setFocusList] = useState<{ box: string; p: StockPiece; n: number }[] | null>(null);
  const [focusMore, setFocusMore] = useState(0);
  const [focusOn, setFocusOn] = useState<Set<string>>(new Set());
  const focusBoxes = several ? setIds.filter((b) => runnable(stock[b]) > 0) : from ? [from] : [];
  const focusKey = focusBoxes.join("|");
  const canFocus = boxy && srcNow !== "new" && srcNow !== "wait" && firstReady > 0;
  useEffect(() => {
    if (!focus || !canFocus) return;
    let alive = true;
    setFocusList(null); setFocusOn(new Set());
    Promise.all(focusBoxes.map((b) => api.stockPieces(flowName, b, true).then((r) => ({ b, r }))))
      .then((all) => {
        if (!alive) return;
        const seen = new Set<string>();
        const list: { box: string; p: StockPiece; n: number }[] = [];
        for (const { b, r } of all) r.pieces.forEach((p, i) => { if (!seen.has(p.id)) { seen.add(p.id); list.push({ box: b, p, n: i + 1 }); } });
        setFocusList(list);
        setFocusMore(all.reduce((a, x) => a + x.r.more, 0));
      })
      .catch((e) => { if (alive) { setFocusList([]); setError(`โหลดของที่รอไม่ได้: ${(e as Error).message}`); } });
    return () => { alive = false; };
  }, [focus, canFocus, focusKey]); // eslint-disable-line react-hooks/exhaustive-deps
  const focusing = focus && canFocus;
  const tick = (id: string, on: boolean) => { setError(null); setFocusOn((x) => { const y = new Set(x); if (on) y.add(id); else y.delete(id); return y; }); };

  const startBoxes = one && from ? [from] : several ? setEntries : entries;
  const ports = wantNew ? startBoxes.flatMap((bid) => {
    const n = nodes.find((m) => m.id === bid);
    // a start box that also gets pieces sent back on another port: only its ports with no pipe take new pieces
    const open = (pid: string) => boxy || !entryPorts || entryPorts.includes(`${bid}:${pid}`);
    if (!n || n.type !== "box") return [];
    // a first box with no input at all (owner 10 Nov 2026: "กล่องแรก สถานีแรก มันเป็นจุดเริ่มต้น มันไม่ต้องมี input ก็ได้นิ"):
    // nothing to put in, it just starts (port "" = start it)
    if (n.data.inputs.length === 0) return [{ box: bid, boxLabel: n.data.label, port: "", portName: "" }];
    return n.data.inputs.filter((p) => open(p.id)).map((p) => ({ box: bid, boxLabel: n.data.label, port: p.id, portName: p.name }));
  }) : [];
  // a box that takes pieces starts with no blank envelope (phase 7 item 172, owner 19 Nov 2026: 14 blank envelopes went
  // into 03 บก.หาข่าว · ค่าเงิน when nothing waited there · "มันไม่ควรเกิดซองเปล่าเกิดขึ้นอีก"): one goes in only when
  // set by hand (a saved run's blanks too); a first box with no in-port just starts, once a set
  const valOf = (key: string, i: number, box: string, port: string): PortInput =>
    vals[key] ?? { box, port, lines: "", files: [], count: port === "" ? 1 : i === 0 ? s.blanks ?? 0 : 0 };
  const set = (key: string, cur: PortInput, patch: Partial<PortInput>) => { setError(null); setPresetId(""); setVals((v) => ({ ...v, [key]: { ...cur, ...patch } })); };
  const setContent = (key: string, cur: PortInput, patch: { lines?: string; files?: File[] }) => set(key, cur, patch);
  const change = (patch: Partial<SavedRun>) => { setError(null); setPresetId(""); setS((x) => ({ ...x, ...patch })); };
  const setScope = (k: Scope) => {
    setError(null); setPresetId(""); setScopeState(k); setVals({});
    // the group of the box picked so far, or the first group
    if (k === "group" && !groupRows.some((r) => r.key === gid)) setGid((groupRows.find((r) => r.boxes.some((n) => n.id === from)) ?? groupRows[0])?.key ?? null);
    // from กล่องเดียว to หลายกล่อง with nothing ticked yet: the box picked is the first tick
    if (k === "range" && !ticked.length && from) setTicked([from]);
  };
  const pickGroup = (key: string) => { setError(null); setPresetId(""); setVals({}); setGid(key); };
  // กล่องเดียว: that box · หลายกล่อง: tick it, or untick it if ticked
  const pickBox = (id: string) => {
    setError(null); setVals({});
    if (many) { setPresetId(""); setTicked((t) => (t.includes(id) ? t.filter((x) => x !== id) : [...t, id])); }
    else change({ from: id, to: id });
  };
  // หลายกล่อง: the name of a group ticks all its boxes, or unticks them when all are ticked
  const tickRow = (ids: string[]) => {
    setError(null); setVals({}); setPresetId("");
    setTicked((t) => (ids.every((id) => t.includes(id)) ? t.filter((x) => !ids.includes(x)) : [...t, ...ids.filter((id) => !t.includes(id))]));
  };
  const packetsOf = (v: PortInput) => v.lines.split("\n").filter((l) => l.trim()).length + v.files.length + (v.count || 0);
  const current = ports.map((p, i) => valOf(`${p.box}:${p.port}`, i, p.box, p.port));
  const perSet = current.reduce((a, v) => a + packetsOf(v), 0);
  const total = s.feedOn ? s.feedN : Infinity; // new sets in all
  const used = machines.filter((w) => !off.has(w.worker_id));
  // 🖥 กล่องไหนรันเครื่องไหน (owner 10 Nov 2026: "เลือกเครื่องTop ให้เครื่องTopรันกล่อง 1 … เลือกเครื่องนี้ รันกล่อง 2" ·
  // "หัวหน้าใช้ได้เลย"): every machine, a team member's too (their Codex / Claude quota)
  const everyMachine = (workers?.workers ?? []).filter((w) => w.approved)
    .sort((a, b) => Number(b.online) - Number(a.online) || Number(!!a.member) - Number(!!b.member));
  const isHere = (w: { local: boolean; name: string }) => w.local || w.name === workers?.local.name;
  const scopeBoxes = one ? order.filter((n) => n.id === from) : several ? order.filter((n) => setIds.includes(n.id)) : order;
  const [boxOn, setBoxOn] = useState<Record<string, string>>({});
  const boxWorkers = Object.fromEntries(scopeBoxes.filter((n) => boxOn[n.id]).map((n) => [n.id, [boxOn[n.id]]]));
  const boxesPicked = Object.keys(boxWorkers).length;
  // a box left without a machine of its own runs on the ones picked in "ใช้เครื่องไหน" (queue: box_workers[box] or the
  // run's workers), and its choice says so (phase 7 item 238, owner 1 Dec 2026: "ถ้าฉันเลือกเครื่องข้างบนแล้ว พวกกล่องย่อยๆ
  // ควรจะฟอลโลตามเครื่องที่ฉันกดเลือกข้างบน" · it did, but read "เครื่องไหนก็ได้", so every box was set by hand)
  const aboveText = !off.size ? "ทุกเครื่อง" : used.length === 0 ? "ยังไม่ได้เลือก"
    : used.length === 1 ? (isHere(used[0]) ? "เครื่องนี้ (Server)" : used[0].name) : `${fmt(used.length)} เครื่อง`;
  const offPicked = scopeBoxes.filter((n) => boxOn[n.id] && !everyMachine.find((w) => w.worker_id === boxOn[n.id])?.online);
  const slots = used.filter((w) => w.online && !w.paused).reduce((a, w) => a + w.slots, 0);
  const newOn = wantNew && perSet > 0;

  const problems: string[] = [];
  if (many && !setIds.length) problems.push("ติ๊กกล่องที่จะรันอย่างน้อย 1 กล่อง");
  else if (wantNew && ports.length === 0 && !wantStock) problems.push(one ? "กล่องนี้ไม่มีพอร์ตรับ" : many ? "กล่องที่ติ๊กไม่มีพอร์ตรับ"
    : "ผังนี้ไม่มีกล่องเริ่มต้น (กล่องที่ไม่มีท่อเข้า) · ติ๊ก \"ทำต่อของที่คาอยู่\" แทน");
  if (grp && !gRow) problems.push(groupRows.length ? "กดชื่อกรุ๊ปที่จะรัน" : "ผังนี้ยังไม่มีกรุ๊ป");
  if (focusing && focusOn.size === 0) problems.push(focusList ? "โหมดโฟกัส: ติ๊กชิ้นที่จะรันอย่างน้อย 1 ชิ้น (หรือเอาโหมดโฟกัสออก)" : "กำลังโหลดของที่รอ…");
  if (scope === "multi" && chosen.length < 2) problems.push("ติ๊กโรงงานอย่างน้อย 2 โรงงาน (โรงงานเดียวใช้ \"โรงงานเดียว\")");
  const something = newOn || waitOn || (wantStock && (boxy ? firstReady : stockAll) > 0);
  if (!something && !(many && !setIds.length)) problems.push(boxy
    ? (srcNow === "stock" ? `ไม่มีของรออยู่${several ? "ที่" : "ก่อน "}${firstName} · ถ้าจะรอของที่กล่องก่อนหน้ากำลังทำ เลือก "📡 เฝ้ากล่อง" หรือ${grp ? "เลือกกรุ๊ป" : many ? "ติ๊กกล่อง" : "เลือกกล่อง"}อื่น`
      : "ใส่ของอย่างน้อย 1 ชิ้นงาน (พิมพ์ หรือแนบไฟล์) · ถ้าจะรอของที่กล่องก่อนหน้ากำลังทำ เลือก \"📡 เฝ้ากล่อง\"")
    : (wantStock && !useNew ? "โรงงานที่รันยังไม่มีของคา · ติ๊ก \"ใส่ของใหม่\"" : "ใส่ของอย่างน้อย 1 ชิ้นงาน (พิมพ์ หรือแนบไฟล์) หรือติ๊ก \"ทำต่อของที่คาอยู่\""));
  const anyStop = s.stOut || s.stTok || s.stTime;
  if (waitOn && !s.feedOn && !anyStop) problems.push(`เฝ้ากล่อง ต้องติ๊ก "รับเข้าไม่เกิน" ของทั้งรอบ หรือเป้าหยุดอย่างน้อย 1 ข้อในข้อ ${amountN} ไม่อย่างนั้นจะรอไม่หยุด`);
  if (newOn && !s.feedOn && !anyStop) problems.push(`ของใหม่แบบไม่จำกัดชุด ต้องติ๊กเป้าหยุดอย่างน้อย 1 ข้อในข้อ ${amountN} (ได้ผลครบ / ใช้ token ครบ / เวลาผ่านไป) ไม่อย่างนั้นจะไม่หยุดเลย`);
  if (!team && machines.length > 0 && used.length === 0) problems.push("ต้องเลือกเครื่องอย่างน้อย 1 เครื่อง");
  if (newOn && Number.isFinite(total) && total * perSet > 1_000_000) problems.push("รวมแล้วเกิน 1,000,000 ชิ้นงาน");

  const stops = [s.stOut && `ได้ผลครบ ${fmt(s.nOut)} ชิ้น`, s.stTok && `ใช้ token ครบ ${tok(s.nTok)}`, s.stTime && `ผ่านไป ${fmt(s.nTime)} นาที`].filter(Boolean) as string[];
  const tickNames = setIds.length > 6 ? `${setIds.slice(0, 6).map(label).join(" · ")} …` : setIds.map(label).join(" · ");
  const what = one ? `กล่อง ${from ? label(from) : ""}` : many ? `${fmt(setIds.length)} กล่อง (${tickNames})`
    : grp ? `${firstName} (${fmt(setIds.length)} กล่อง)`
    : chosen.length > 1 ? `${fmt(chosen.length)} โรงงาน (${chosen.join(" · ")})` : "ทั้งผัง";
  // what waits is done once a piece (phase 7 item 75); "รับเข้าไม่เกิน" counts those pieces, or the new sets when new pieces
  // go in too (then what waits goes in whole), phase 7 item 190
  const waitingN = boxy ? firstReady : stockAll;
  const onlyStock = !newOn && wantStock && !waitOn;
  const stockDo = Math.min(focusing ? focusOn.size : waitingN, onlyStock && s.feedOn ? s.feedN : Infinity);
  // the rows of the boxes: a run of one factory only (a box id is of one factory), the boxes that run
  const canCaps = chosen.length === 1;
  const caps: Record<string, BoxLimit> = canCaps ? Object.fromEntries(Object.entries(s.caps ?? {})
    .filter(([b, c]) => scopeBoxes.some((n) => n.id === b) && (c.at_once || c.take || c.good))) : {};
  const capsN = Object.keys(caps).length;
  // new pieces count sets, whether or not anything is typed yet (wantNew: the choice made, newOn: something put in too)
  const feedText = wantNew ? (s.feedOn ? `${fmt(s.feedN)} ชุด` : "ไม่จำกัดชุด") : waitOn ? (s.feedOn ? `${fmt(s.feedN)} ชิ้น` : "ไม่จำกัด")
    : s.feedOn ? `${fmt(stockDo)} ชิ้น` : "ทั้งหมดที่คา";
  const pieces = [newOn && <>ของใหม่ <b>{s.feedOn ? `${fmt(total)} ชุด` : "ไม่จำกัดชุด"}</b> ชุดละ {fmt(perSet)} ชิ้นงาน</>,
    wantStock && <>{focusing ? "🎯 " : ""}ของที่คา <b>{stockDo < waitingN ? `${fmt(stockDo)} จาก ${fmt(waitingN)} ชิ้น` : `${fmt(waitingN)} ชิ้น`}</b>{focusing ? " ที่เลือก" : ""}</>].filter(Boolean);
  // the machines take as many at once as the run asks for ("รันพร้อมกัน n ชุด", owner 10 Nov 2026: "ถ้าเลือกจะรัน 10 session
  // มันก็ต้องรันพร้อมกันได้ 10 session"), shared among the machines that are on
  const where = team ? (chosen.length > 1 ? "บนเครื่องของคุณ ทุกโรงงานในรอบนี้" : "บนเครื่องของคุณ")
    : `ใช้ ${used.filter((w) => w.online).length} เครื่อง${s.atOnce > 1 ? ` · ทำพร้อมกัน ${fmt(s.atOnce)} งานจริง (เครื่องเพิ่มช่องให้เอง)` : ""}`;
  const stopText = stops.length ? <><b>หยุดเมื่อ</b>{stops.join(" หรือ ")} แล้ว{s.how === "now" ? "หยุดทันที" : "ทำงานที่ค้างให้จบ"}</>
    : waitOn && !s.feedOn ? "ยังไม่ได้ตั้งเป้าหยุด" : waitOn ? "หยุดเมื่อรับเข้าครบแล้วทำจบ" : "หยุดเมื่อทำครบ";
  const capText = capsN > 0 && <> · เพดานรายกล่อง {fmt(capsN)} กล่อง</>;
  const summary = waitOn ? <>รัน <b>{what}</b> · <b>📡 เฝ้ากล่อง</b> ทำของที่คาอยู่ตอนนี้ ({fmt(firstReady)} ชิ้น) แล้วรองานที่ไหลมาถึงต่อ
    · <b>พร้อมกัน {fmt(s.atOnce)} งาน</b> · รับเข้า {feedText}{capText} · {stopText}
    {" "}· {where}</> : <>รัน <b>{what}</b> · {pieces.map((p, i) => <span key={i}>{i ? " + " : ""}{p}</span>)}
    {(newOn || wantStock) && <> · <b>พร้อมกัน {fmt(s.atOnce)} งาน</b>{capText} · {stopText}</>}
    {wantStock && !newOn && stockDo < waitingN && <> · ที่เหลือคาไว้ทำทีหลัง</>}
    {" "}· {where}
    {scope === "fac" && onward === "wait" && sendsOf(flowName).length > 0 && <> · ของที่ส่งไป {sendsOf(flowName).join(", ")} รอที่นั่น</>}</>;

  // the saved run being changed (kept while its settings are changed, so it can be saved over)
  const [base, setBase] = useState<string>("");
  const baseP = presets.find((x) => x.id === base);
  useEffect(() => { if (startPreset) usePreset(startPreset); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const usePreset = (id: string) => {
    setPresetId(id);
    setBase(id);
    const p = presets.find((x) => x.id === id);
    if (!p) return;
    setS({ ...DEFAULT_RUN, ...savedNow(p.settings) }); // one saved before item 190: "n × m รอบ" read as it meant
    if (p.settings.group) setGid(p.settings.group);
    // หลายกล่อง: the boxes it ticked (one from before item 131, ตั้งแต่…ถึง…: every box between its two)
    const isMany = !p.settings.group && (!!p.settings.boxes?.length || (!!p.settings.from && !!p.settings.to && p.settings.from !== p.settings.to));
    if (isMany) setTicked(savedTicks(order, p.settings));
    const boxyP = !!p.settings.group || isMany || !!(p.settings.from && p.settings.to);
    setScopeState(p.settings.group ? "group" : isMany ? "range" : p.settings.from && p.settings.to ? "box" : "fac");
    // what it works on (phase 7 item 172); one saved before says nothing: as the window opens
    const ps = p.settings.src;
    if (boxyP) setSrc(ps ?? null);
    else if (ps && ps !== "wait") { setUseNew(ps !== "stock"); setUseStock(ps !== "new"); }
    setVals({});
  };
  const saved = (): SavedRun => ({ ...s, perSet, group: grp && gRow ? gRow.key : undefined, boxes: many ? setIds : undefined,
    ...(one && from ? { from, to: from } : { from: undefined, to: undefined }),
    src: boxy ? srcNow : useNew && useStock ? "both" : useStock ? "stock" : "new",
    blanks: current.filter((v) => v.port !== "").reduce((a, v) => a + (v.count || 0), 0) });
  const submit = () => {
    if (problems.length) { setError(problems[0]); return; }
    const workersList = !team && off.size ? used.map((w) => w.worker_id) : undefined;
    // only what waits goes with the same settings too (phase 7 item 75): at once, how many, the stop targets
    const base: RunSettings = toSettings(saved(), workersList, grp && gRow ? { boxes: setIds, label: gRow.label ?? "" } : undefined,
      canCaps ? scopeBoxes.map((n) => n.id) : undefined);
    onStart(newOn ? current.filter((v) => packetsOf(v) > 0) : [], {
      ...base,
      ...(wantStock ? { take: boxy ? "first" : "all" } : {}),
      ...(waitOn ? { wait: true as const } : {}),
      // top first, as they are worked on
      ...(wantStock && focusing ? { pick: (focusList ?? []).map((x) => x.p.id).filter((id) => focusOn.has(id)) } : {}),
      ...(chosen.length > 1 ? { factories: chosen.filter((n) => n !== flowName) } : {}),
      ...(!team && boxesPicked ? { box_workers: boxWorkers } : {}),
      ...(aiBody(ai) ? { ai: aiBody(ai) } : {}),
    });
  };
  const num = (v: string, lo: number, hi: number) => Math.max(lo, Math.min(hi, parseInt(v, 10) || 0));
  const opt = (v: "stock" | "new" | "both" | "wait", title: React.ReactNode, sub: string) => (
    <label className={`rd-opt${srcNow === v ? " on" : ""}`}><input type="radio" checked={srcNow === v} onChange={() => { setSrc(v); setError(null); }} />
      <span>{title} <Tip text={TIPS[v]} />{sub && <div className="hint">{sub}</div>}</span></label>
  );
  const fold = (k: string) => ({ open: !!openSec[k], onToggle: () => setOpenSec((o) => ({ ...o, [k]: !o[k] })) });

  // the one-line "what is set" shown on a folded section's head
  const online = used.filter((w) => w.online).length;
  const machineSide = team
    ? (team.worker ? `${team.worker.name} · ${team.worker.online ? "● ออนไลน์" : "○ ปิดอยู่"}` : "ยังไม่ได้ติดตั้งเครื่องรับงาน")
    : `${machines.length === 0 ? "ยังไม่มีเครื่อง" : `ใช้ ${fmt(online)} เครื่อง`}${boxesPicked ? ` · เลือกเครื่องให้ ${fmt(boxesPicked)} กล่อง` : ""}`;
  const amountSide = `พร้อมกัน ${fmt(s.atOnce)} งาน · รับเข้า ${feedText}${capsN ? ` · เพดาน ${fmt(capsN)} กล่อง` : ""} · `
    + (stops.length ? `หยุดเมื่อ${stops.join(" หรือ ")}` : (wantNew || waitOn) && !s.feedOn ? "ยังไม่ได้ตั้งเป้าหยุด" : "หยุดเมื่อครบ");
  // a box's row: each limit on its own, ticked = on (หลักที่ 2: a new one starts at the smaller way, 1)
  const setCap = (id: string, k: keyof BoxLimit, v: number | undefined) => {
    const row: BoxLimit = { ...(s.caps?.[id] ?? {}), [k]: v };
    if (v === undefined) delete row[k];
    const next = { ...(s.caps ?? {}), [id]: row };
    if (!row.at_once && !row.take && !row.good) delete next[id];
    change({ caps: next });
  };
  const capRows = scopeBoxes.length <= CAP_ROWS_ALL ? scopeBoxes
    : scopeBoxes.filter((n) => caps[n.id] || capExtra.includes(n.id));
  const capMore = scopeBoxes.filter((n) => !capRows.includes(n));
  const capCell = (id: string, k: keyof BoxLimit, unit: string) => {
    const v = caps[id]?.[k];
    const hi = k === "at_once" ? 10000 : 1000000;
    return <td><span className="rd-cap">
      <input type="checkbox" checked={v != null} onChange={(e) => setCap(id, k, e.target.checked ? 1 : undefined)} />
      {v != null ? <><input type="number" min={1} max={hi} value={v} onChange={(e) => setCap(id, k, num(e.target.value, 1, hi))} /> {unit}</>
        : <span className="muted">—</span>}
    </span></td>;
  };

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal run-dialog" onClick={(e) => e.stopPropagation()}>
        <header className="rd-top">
          <h3>▶ รัน <span className="rd-flow">{flowName}</span></h3>
          <div className="rd-preset">
            <select value={presetId} onChange={(e) => usePreset(e.target.value)} title="แบบการรันที่บันทึกไว้">
              <option value="">แบบการรัน: ตั้งเอง</option>
              {presets.map((p) => <option key={p.id} value={p.id}>แบบการรัน: {p.name}</option>)}
            </select>
            {baseP && onUpdatePreset && presetId !== base && (
              <button className="link small" title={`เก็บค่าที่ตั้งตอนนี้แทนของเดิมใน "${baseP.name}"`}
                onClick={() => { onUpdatePreset(baseP.id, baseP.name, saved()); setPresetId(baseP.id); }}>บันทึกทับ "{baseP.name}"</button>)}
            {presetId && <button className="link small danger-link" onClick={() => {
              const p = presets.find((x) => x.id === presetId);
              if (!window.confirm(`ลบแบบการรัน "${p?.name ?? ""}"?`)) return;
              onDeletePreset(presetId); setPresetId(""); setBase("");
            }}>ลบ</button>}
            {naming == null
              ? <button className="link small" onClick={() => setNaming("")}>บันทึกแบบนี้</button>
              : <span className="rd-name"><input autoFocus placeholder="ชื่อแบบการรัน" value={naming} onChange={(e) => setNaming(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter" && naming.trim()) { onSavePreset(naming.trim(), saved()); setNaming(null); } if (e.key === "Escape") setNaming(null); }} />
                  <button className="small" disabled={!naming.trim()} onClick={() => { onSavePreset(naming.trim(), saved()); setNaming(null); }}>บันทึก</button></span>}
          </div>
        </header>

        <div className="rd-scroll">
          <Sec n={1} title="รันอะไร">
            <div className="rd-scopes">
              {SCOPES.map((x) => (
                <button key={x.k} className={`rd-scope${scope === x.k ? " on" : ""}`} onClick={() => setScope(x.k)}
                  disabled={(x.k === "multi" || x.k === "all") && (facs?.length ?? 0) < 2}
                  title={(x.k === "multi" || x.k === "all") && (facs?.length ?? 0) < 2 ? "มีโรงงานเดียว" : x.hint}>
                  <span className="rd-scope-ic">{x.ic}</span>{x.t}</button>
              ))}
            </div>
            <div className="hint">{SCOPES.find((x) => x.k === scope)!.hint}</div>
            {boxy && <>
              <div className="rd-rows">{rows.map((row) => (
                <div key={row.key} className={`rd-row${grp && row.label == null ? " off" : ""}`}>
                  {row.label != null && (grp
                    ? <button className={`rd-glabel pick${row.key === gid ? " on" : ""}`} onClick={() => pickGroup(row.key)}>▢ {row.label}</button>
                    : many
                    ? <button className={`rd-glabel pick${row.boxes.every((n) => tickSet.has(n.id)) ? " on" : ""}`} onClick={() => tickRow(row.boxes.map((n) => n.id))}
                        title="ติ๊กทุกกล่องในกรุ๊ปนี้ (กดอีกครั้งเพื่อเอาออกทั้งหมด)">▢ {row.label}</button>
                    : <div className="rd-glabel">▢ {row.label}</div>)}
                  <div className="rd-strip pick">{row.boxes.map((n, k) => {
                    const r = runnable(stock[n.id]);
                    const on = grp ? row.key === gid : many ? tickSet.has(n.id) : n.id === from;
                    const end = grp ? on && k === 0 : !many && n.id === from;
                    return (
                      <button key={n.id} className={`${on ? "in" : ""}${end ? " end" : ""}${many && n.id === setIds[0] ? " first" : ""}`} aria-pressed={many ? on : undefined}
                        onClick={() => (grp ? row.label != null && pickGroup(row.key) : pickBox(n.id))} disabled={grp && row.label == null}
                        title={r ? `มีของรอให้กล่องนี้ทำ ${r} ชิ้น` : undefined}>
                        {many && <span className="rd-tick">{on ? "☑" : "☐"}</span>}
                        {n.type === "box" ? n.data.label : n.id}{r > 0 && <span className="rd-ready">▶ {fmt(r)}</span>}
                      </button>
                    );
                  })}</div>
                </div>
              ))}</div>
              {many && <div className="hint">{setIds.length
                ? <>ติ๊กไว้ <b>{fmt(setIds.length)} กล่อง</b>: {tickNames} · ของใหม่เข้า <b>{setEntries.map(label).join(", ")}</b>
                  {" "}· กล่องที่ไม่ติ๊กไม่รัน ของที่ไหลไปกล่องที่ไม่ติ๊กคาไว้รอที่กล่องนั้น{" "}
                  <button className="link small" onClick={() => { setError(null); setVals({}); setPresetId(""); setTicked([]); }}>ไม่เลือกเลย</button></>
                : "ยังไม่ได้ติ๊กกล่อง · กดชื่อกล่องในแถบข้างบน (กดชื่อกรุ๊ป = ติ๊กทั้งกรุ๊ป)"}</div>}
              {grp && gRow && <div className="hint">กรุ๊ป <b>{gRow.label}</b> · {fmt(setIds.length)} กล่อง · ของใหม่เข้า <b>{setEntries.map(label).join(", ") || "-"}</b> · กล่องนอกกรุ๊ปไม่รัน ของที่ไหลออกนอกกรุ๊ปคาไว้รอกล่องถัดไป</div>}
            </>}
            {scope === "fac" && sendsOf(flowName).length > 0 && (
              <div className="rd-choice">
                <span className="small">ของที่ส่งออกไป <b>{sendsOf(flowName).join(", ")}</b></span>
                <label className="small"><input type="radio" checked={onward === "wait"} onChange={() => setOnward("wait")} /> ไปรอที่โรงงานนั้น <span className="muted">(ไม่รันต่อ)</span></label>
                <label className="small"><input type="radio" checked={onward === "go"} onChange={() => setOnward("go")} /> รันต่อตามท่อจนสุด <span className="muted">({chain.join(" → ")})</span></label>
              </div>
            )}
            {scope === "multi" && (
              <div className="rd-facs">{(facs ?? []).map((f) => {
                const on = chosen.includes(f.name);
                const n = waiting(f.name === flowName ? stock : others[f.name]);
                return (
                  <label key={f.name} className={`rd-fac small${on ? " on" : ""}`}>
                    <input type="checkbox" checked={on} disabled={f.name === flowName}
                      onChange={(e) => setPicked(() => { const x = new Set(chosen); if (e.target.checked) x.add(f.name); else x.delete(f.name); return x; })} />
                    <span className="rd-fac-name">🏭 {f.name}{f.name === flowName && <span className="muted"> (เปิดอยู่)</span>}</span>
                    {f.sends.length > 0 && <span className="muted">→ {f.sends.join(", ")}</span>}
                    {on && n > 0 && <span className="rd-ready">📦 {fmt(n)}</span>}
                  </label>
                );
              })}</div>
            )}
            {scope === "all" && <div className="hint">{chosen.join(" · ")}</div>}
          </Sec>

          <Sec n={2} title="ของที่จะทำ">
            {boxy ? <div className="rd-opts">
              {opt("stock", <>ทำต่อของที่คาอยู่ <b>({fmt(firstReady)} ชิ้น)</b></>,
                firstReady ? `ของที่รอ${grp ? "กล่องใน" : ""} ${firstName} อยู่ · งานที่หยุดไว้ · ของที่โรงงานอื่นส่งมา` : `ไม่มีของรออยู่ที่${several ? firstName : "กล่องนี้"}`)}
              {firstShort > 0 && <div className="warn-note">⚠ {fmt(firstShort)} เรื่องยังไม่ครบคู่ที่ประตู AND (จับคู่) · ▶ ไม่รับเรื่องนั้น ทุกชิ้นของเรื่องนั้นยังอยู่ที่เดิม</div>}
              {opt("new", "ใส่ของใหม่", `เข้า ${several ? setEntries.map(label).join(", ") || firstName : firstName} · พิมพ์สั่ง / แนบไฟล์`)}
              {opt("both", "ทั้งสองอย่าง", "")}
              {/* phase 7 item 172 (owner 19 Nov 2026: "pc2 ตั้งให้รันกล่อง 4 5 6 เป็นเวลา 60นาที มันก็จะรัน 4 5 6 "รอ" ได้ คือยังไม่มี
                  งานเข้ามา แต่รันรองาน"): several machines can each wait at their own boxes, or at the same box */}
              {opt("wait", <>📡 เฝ้ากล่อง หยิบงานที่ไหลมา <b>({fmt(firstReady)} ชิ้นรออยู่ตอนนี้)</b></>,
                `ทำของที่คาอยู่ก่อน แล้วเฝ้า${several ? firstName : "กล่องนี้"}ต่อ · งานที่กล่องก่อนหน้าส่งมาระหว่างรัน (จากเครื่องไหนหรือรอบไหนก็ได้) หยิบมาทำเอง จนถึงเป้าหยุดในข้อ ${amountN} · หลายเครื่องรอกล่องเดียวกันได้ ช่วยกันหยิบ`)}
            </div> : <div className="rd-opts">
              <label className={`rd-opt${useNew ? " on" : ""}${entries.length ? "" : " dim"}`}>
                <input type="checkbox" checked={useNew} disabled={!entries.length && !useNew} onChange={(e) => { setUseNew(e.target.checked); setError(null); }} />
                <span>ใส่ของใหม่<div className="hint">{entries.length ? `ที่กล่องเริ่มของ ${flowName} · ทุกชุดได้ของชุดนี้เหมือนกัน`
                  : "ผังนี้ไม่มีกล่องเริ่มต้น เริ่มจากช่องรับเท่านั้น · ใส่ของที่ช่องรับ (นำเข้าไฟล์ / โฟลเดอร์)"}</div></span></label>
              <label className={`rd-opt${useStock ? " on" : ""}`}><input type="checkbox" checked={useStock} onChange={(e) => { setUseStock(e.target.checked); setError(null); }} />
                <span>ทำต่อของที่คาอยู่ <b>({fmt(stockAll)} ชิ้น)</b>
                  <div className="hint" title="ของที่หยุดไว้กลางทาง · ของที่กล่องทำเสร็จแล้วยังไม่ได้ส่งต่อ · ของที่โรงงานอื่นส่งมาหรือนำเข้าไว้ใน 📥 (เข้าครั้งเดียว ไม่ซ้ำทุกชุด)">
                    {chosen.length > 1 ? "ในทุกโรงงานที่รัน" : "ในโรงงานนี้"} · เข้าครั้งเดียว ไม่ซ้ำทุกชุด</div></span></label>
            </div>}
            {canFocus && <div className={`rd-focus${focus ? " on" : ""}`}>
              <div className="rd-focus-head">
                <label><input type="checkbox" checked={focus} onChange={(e) => { setFocus(e.target.checked); setError(null); }} />
                  <span>🎯 <b>โหมดโฟกัส</b> · เลือกเฉพาะชิ้นที่จะรัน</span></label>
                {focus && focusList && focusList.length > 0 && <>
                  <span className="grow" />
                  <span className="small muted">เลือก {fmt(focusOn.size)} จาก {fmt(focusList.length)} ชิ้น</span>
                  <button className="link small" onClick={() => { setError(null); setFocusOn(new Set(focusList.map((x) => x.p.id))); }}>เลือกทั้งหมด</button>
                  <button className="link small" onClick={() => setFocusOn(new Set())}>ไม่เลือกเลย</button>
                </>}
              </div>
              {!focus && <div className="hint">ไม่ติ๊ก = ทำทุกชิ้นที่รอ ตามลำดับใน ⏳ รอทำ (บนลงล่าง)</div>}
              {focus && !focusList && <div className="small muted">กำลังโหลดของที่รอ…</div>}
              {focus && focusList && <>
                <div className="hint">ติ๊กชิ้นที่จะรัน ชิ้นที่ไม่ติ๊กคาไว้เหมือนเดิม · ทำจากบนลงล่าง (เลื่อนลำดับได้ที่ ⏳ รอทำ ของกล่อง)</div>
                <div className="rd-focus-list">{focusList.map(({ box: b, p, n }) => {
                  const file = p.items.find((it) => !it.name.endsWith(".values.json"))?.name;
                  const on = focusOn.has(p.id);
                  return (
                    <label key={p.id} className={`rd-focus-row${on ? " on" : ""}`}>
                      <input type="checkbox" checked={on} onChange={(e) => tick(p.id, e.target.checked)} />
                      <span className="stock-pos">{n}</span>
                      {several && <span className="small muted">{label(b)}</span>}
                      <span className="name">{p.kind === "held" ? "ยังไม่ได้ทำ (หยุดไว้)" : p.from ? `มาจาก ${p.from}` : ""}{file ? ` · ${file}` : ""}</span>
                      {/* trace "": sent by another factory, its story id comes when a run takes it */}
                      <span className="small muted">{[p.trace ? `เรื่อง ${p.trace.slice(-6)}` : p.sender ? `ส่งมาจาก ${p.sender}` : "",
                        p.at ? new Date(p.at).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" }) : ""].filter(Boolean).join(" · ")}</span>
                    </label>
                  );
                })}</div>
                {focusMore > 0 && <div className="small muted">และอีก {fmt(focusMore)} ชิ้นที่ไม่ได้แสดง (เลือกได้เฉพาะชิ้นที่แสดง)</div>}
              </>}
            </div>}
            {ports.map((p, i) => {
              const key = `${p.box}:${p.port}`;
              const v = valOf(key, i, p.box, p.port);
              if (p.port === "") return (
                <div key={key} className="run-port">
                  <div className="run-port-head"><b>{p.boxLabel}</b> <span className="muted">· ไม่มีขาเข้า ไม่ต้องใส่ของ เริ่มทำงานเองทุกชุด</span></div>
                  <div className="run-port-row">
                    <span className="small muted">กล่องนี้เป็นสถานีแรก ทำงานได้เลยจาก AGENTS.md / แผงควบคุมของมัน</span>
                    <span className="grow" />
                    <label className="small rd-test">เริ่มกี่ครั้งต่อชุด
                      <input type="number" min={1} max={10000} value={v.count} onChange={(e) => set(key, v, { count: num(e.target.value, 1, 10000) })} />
                    </label>
                  </div>
                </div>
              );
              // plain words (owner 11 Nov 2026: "ตรงกำหนดรอบข่าวนั่นคืออะไร เป็นคำสั่งที่ฉันไม่เข้าใจ" · "ปรับให้อ่านง่าย"):
              // the heading is the box the pieces go into; the port shows only when that box takes new pieces at more than one
              const manyPorts = ports.filter((q) => q.box === p.box).length > 1;
              return (
                <div key={key} className="run-port">
                  <div className="run-port-head"><span className="muted">ของเข้ากล่อง</span> <b>{p.boxLabel}</b>
                    {manyPorts && <span className="muted"> · ช่อง {p.portName}</span>}
                    <span className="grow" /><span className="rd-count">{packetsOf(v)} ชิ้นงาน</span></div>
                  <div className="small muted rd-how">พิมพ์สั่งเป็นภาษาธรรมดา · <b>1 บรรทัด = 1 ชิ้นงาน</b> แยกกันทำ · ไฟล์ที่แนบ 1 ไฟล์ = 1 ชิ้นงาน
                    {boxy && <> · ถ้ากล่องก่อนหน้ายังทำอยู่ ให้เลือก "📡 เฝ้ากล่อง" แทน ไม่ต้องใส่อะไร</>}</div>
                  <textarea rows={2} placeholder="เช่น วันนี้ติดตามเฉพาะหุ้นกลุ่มธนาคาร" value={v.lines}
                    onChange={(e) => setContent(key, v, { lines: e.target.value })} />
                  <div className="run-port-row">
                    <label className="file-btn">📎 แนบไฟล์
                      <input type="file" multiple hidden onChange={(e) => { setContent(key, v, { files: [...v.files, ...Array.from(e.target.files ?? [])] }); e.target.value = ""; }} />
                    </label>
                    {v.files.length > 0 && <span className="small rd-files">{v.files.map((f) => f.name).join(", ")} <button className="link" onClick={() => setContent(key, v, { files: [] })}>ล้าง</button></span>}
                    <span className="grow" />
                    <label className="small rd-test" title={"ซองที่ไม่มีไฟล์และไม่มีข้อความ กล่องได้รับซองว่าง ทำตาม AGENTS.md ของกล่องอย่างเดียว\n"
                      + "ใส่เองเท่านั้น ระบบไม่ใส่ให้ (ใช้ทดสอบท่อ หรือกล่องที่ไม่ต้องรับของ)"}>ส่งซองเปล่า
                      <input type="number" min={0} max={10000} value={v.count}
                        onChange={(e) => set(key, v, { count: num(e.target.value, 0, 10000) })} />
                    </label>
                  </div>
                  {v.count > 0 && <div className="warn-note">⚠ ซองเปล่า {fmt(v.count)} ซองต่อชุด: {p.boxLabel} จะได้ซองที่ไม่มีอะไรเลย
                    {aiBoxes > 0 ? " · AI ทำตาม AGENTS.md อย่างเดียวและใช้โควตาทุกซอง" : ""} · ถ้าไม่ได้ตั้งใจ ใส่ 0</div>}
                </div>
              );
            })}
          </Sec>

          {aiBoxes > 0 && (
            <Sec n={3} title="AI ที่ใช้" side={`กล่อง AI ${fmt(aiBoxes)} กล่อง${team ? ` · โควตา ${ai.provider === "claude" ? "Claude" : "Codex"} ของคุณ` : ""}`}>
              <AiSelects pick={aiPick} />
              <div className="hint">{ai.provider === "claude"
                ? <>รอบนี้ทุกกล่อง AI ใช้ <b>Claude Code</b> · งานไปที่เครื่องที่ลง Claude Code และล็อกอินไว้ · ใช้โควตา Claude ของเครื่องนั้น</>
                : ai.provider || ai.model || ai.effort
                ? "รอบนี้ทุกกล่อง AI ใช้ค่านี้"
                : "รอบนี้ทุกกล่อง AI ใช้ Codex · Luna · ลึก"}
                {" "}· เลือกค่าย AI โมเดล และความคิดลึกที่นี่ที่เดียว (ในกล่องไม่มีให้ตั้ง)</div>
              {ai.provider && !team && !machines.some((w) => w.online && (w.tags ?? []).includes(ai.provider)) && (
                <div className="worker-note warn">ตอนนี้ไม่มีเครื่องที่ลง {ai.provider === "claude" ? "Claude Code" : "Codex"} ออนไลน์อยู่ งานจะรอในคิวจนกว่าจะมี</div>
              )}
            </Sec>
          )}

          <Sec n={aiBoxes > 0 ? 4 : 3} title="เครื่องที่รัน" side={machineSide} {...fold("machines")}>
            {team ? (<>
              <div className="hint">รันบนเครื่องของคุณ ใช้โควตา Codex / Claude ของคุณ ผลเก็บที่เครื่องหัวหน้า</div>
              {team.worker ? <div>{team.worker.name} {team.worker.online ? <span className="lv-ok">● ออนไลน์</span>
                : <span className="lv-warning">○ ปิดอยู่ · กดรันแล้วเครื่องรับงานเปิดเอง (ถ้าเบราว์เซอร์ถาม ให้กด "เปิด") · ถ้าไม่ขึ้น: ติดตั้งใหม่ครั้งเดียวที่หน้าแรก หรือเปิดจากไอคอน "เปิดเครื่องรับงาน ANVIL" (Mac ต้องเปิดจากไอคอน)</span>}</div>
                : <div className="lv-warning">ยังไม่ได้ติดตั้งเครื่องรับงาน · งานจะรอจนกว่าเครื่องของคุณต่อเข้ามา (หน้าแรก → ต่อเครื่องหัวหน้า → โหลดตัวติดตั้ง)</div>}
            </>) : (<>
              <div className="rd-sub"><b className="small">ใช้เครื่องไหน</b><span className="hint"> กดเพื่อไม่ใช้เครื่องนั้นในรอบนี้</span></div>
              {machines.length === 0 ? <div className="hint">ยังไม่มีเครื่อง งานจะรอในคิวจนกว่าจะมีเครื่องมาหยิบ</div> : (
                <div className="mchips">{machines.filter((w) => w.online).map((w) => (
                  <span key={w.worker_id} className={`mchip${off.has(w.worker_id) ? " off" : ""}`} role="button" tabIndex={0}
                    onClick={() => setOff((o) => { const n = new Set(o); if (n.has(w.worker_id)) n.delete(w.worker_id); else n.add(w.worker_id); return n; })}>
                    <i style={{ background: colorOf(colors, w.worker_id) }} />{w.name}{w.paused ? " (พักอยู่)" : ""}
                  </span>
                ))}
                {machines.some((w) => !w.online) && <span className="hint">· ออฟไลน์อยู่ {machines.filter((w) => !w.online).length} เครื่อง</span>}</div>
              )}
              {everyMachine.length > 1 && scopeBoxes.length > 0 && (<>
                <div className="rd-sub"><b className="small">กล่องไหนรันเครื่องไหน</b>
                  <span className="hint"> {boxesPicked ? `เลือกแยกไว้ ${fmt(boxesPicked)} กล่อง · ที่เหลือตามเครื่องข้างบน` : "ทุกกล่องใช้เครื่องที่เลือกข้างบน · เลือกแยกเฉพาะกล่องที่จะให้ไปเครื่องอื่น"} · เครื่องของน้องใช้โควตาของน้องคนนั้น</span>
                  {boxesPicked > 0 && <button className="link small" onClick={() => setBoxOn({})}>ล้าง</button>}</div>
                <div className="rd-boxmachines">
                  {scopeBoxes.map((n) => (
                    <label key={n.id} className="rd-bm small">
                      <span className="rd-bm-name" title={label(n.id)}>{label(n.id)}</span>
                      <select value={boxOn[n.id] ?? ""} onChange={(e) => setBoxOn((b) => ({ ...b, [n.id]: e.target.value }))}>
                        <option value="">ตามข้างบน ({aboveText})</option>
                        {everyMachine.map((w) => (
                          <option key={w.worker_id} value={w.worker_id}>
                            {w.online ? "● " : "○ "}{isHere(w) ? "เครื่องนี้ (Server)" : w.name}{w.member ? " · เครื่องของน้อง" : ""}{w.online ? "" : " (ปิดอยู่)"}
                          </option>
                        ))}
                      </select>
                    </label>
                  ))}
                </div>
              </>)}
            </>)}
          </Sec>

          <Sec n={amountN} title="จำนวนและเป้าหยุด" side={amountSide} {...fold("amount")}>
            <div className="hint">ใช้กติกาเดียวกันทุกโหมด · ไม่ติ๊ก = ไม่จำกัด · ชี้ที่ ? เพื่ออ่านว่าแต่ละช่องทำอะไร</div>
            <table className="rd-limits">
              <thead><tr><th />
                <th>พร้อมกันไม่เกิน <Tip text={AT_ONCE_TIP} /></th>
                <th>รับเข้าไม่เกิน <Tip text={TAKE_TIP} /></th>
                <th>ได้ผลครบ <Tip text={GOOD_TIP} /></th></tr></thead>
              <tbody>
                <tr className="run"><td>🏭 ทั้งรอบ</td>
                  <td><span className="rd-cap"><input type="number" min={1} max={10000} value={s.atOnce}
                    onChange={(e) => change({ atOnce: num(e.target.value, 1, 10000) })} /> งาน</span></td>
                  <td><span className="rd-cap"><input type="checkbox" checked={s.feedOn} onChange={(e) => change({ feedOn: e.target.checked })} />
                    {s.feedOn ? <><input type="number" min={1} max={1000000} value={s.feedN} onChange={(e) => change({ feedN: num(e.target.value, 1, 1000000) })} />
                      {" "}{wantNew ? "ชุด" : "ชิ้น"}</>
                      : <span className="muted">{wantNew || waitOn ? "ไม่จำกัด (จนถึงเป้าหยุด)" : `ทั้งหมดที่คา (${fmt(focusing ? focusOn.size : waitingN)} ชิ้น)`}</span>}</span>
                    {wantNew && wantStock && <div className="hint">ของที่คาเข้าทั้งหมด · นับเฉพาะชุดของใหม่</div>}</td>
                  <td><span className="rd-cap"><input type="checkbox" checked={s.stOut} onChange={(e) => change({ stOut: e.target.checked })} />
                    {s.stOut ? <><input type="number" min={1} value={s.nOut} onChange={(e) => change({ nOut: num(e.target.value, 1, 1e9) })} /> ชิ้น</>
                      : <span className="muted">—</span>}</span></td></tr>
                {canCaps && capRows.map((n) => (
                  <tr key={n.id}><td title={label(n.id)}>{label(n.id)}</td>
                    {capCell(n.id, "at_once", "งาน")}{capCell(n.id, "take", "ชิ้น")}{capCell(n.id, "good", "ชิ้น")}</tr>
                ))}
              </tbody>
            </table>
            {canCaps && capMore.length > 0 && <div className="rd-line">
              <select value="" onChange={(e) => { const v = e.target.value; if (v) setCapExtra((x) => [...x, v]); }}>
                <option value="">+ ตั้งเพดานให้กล่อง… ({fmt(capMore.length)} กล่อง)</option>
                {capMore.map((n) => <option key={n.id} value={n.id}>{label(n.id)}</option>)}
              </select></div>}
            {!canCaps && <div className="hint">รันหลายโรงงาน ตั้งได้แค่แถวทั้งรอบ (เพดานรายกล่องใช้ได้เมื่อรันโรงงานเดียว)</div>}
            <div className="rd-sub"><b className="small">หยุดทั้งรอบเมื่อ</b><span className="hint">{" "}อันไหนถึงก่อนหยุดอันนั้น
              (รวม "ได้ผลครบ" ของทั้งรอบข้างบน) · กดหยุดเองได้เสมอ</span></div>
            <div className="rd-stops">
              <label><input type="checkbox" checked={s.stTok} onChange={(e) => change({ stTok: e.target.checked })} /> ใช้ token ครบ</label>
              <span><input type="number" min={1000} step={1000} value={s.nTok} onChange={(e) => change({ nTok: num(e.target.value, 1, 1e13) })} /> token</span>
              <label><input type="checkbox" checked={s.stTime} onChange={(e) => change({ stTime: e.target.checked })} /> เวลาผ่านไป</label>
              <span><input type="number" min={1} value={s.nTime} onChange={(e) => change({ nTime: num(e.target.value, 1, 1e6) })} /> นาที</span>
            </div>
            <div className="rd-line"><span className="small">ถึงเป้าแล้ว</span>
              <label className="small"><input type="radio" checked={s.how === "finish"} onChange={() => change({ how: "finish" })} /> ทำงานที่ค้างให้จบ แล้วหยุด</label>
              <label className="small"><input type="radio" checked={s.how === "now"} onChange={() => change({ how: "now" })} /> หยุดทันที <span className="muted">(งานที่ค้างเสีย token เปล่า)</span></label>
            </div>
            <div className="hint">ของที่ยังไม่ได้ทำตอนหยุด หรือที่มาถึงกล่องที่เต็มเพดานแล้ว ไม่หาย คาไว้ที่กล่อง ทำต่อได้ทีหลัง</div>
          </Sec>
        </div>

        <footer className="rd-foot">
          <div className={`rd-summary${problems.length ? " bad" : ""}`}>{problems.length ? <>⚠ {problems.join(" · ")}</> : summary}</div>
          {offPicked.length > 0 && !team && <div className="worker-note warn">
            เครื่องที่เลือกให้ {offPicked.map((n) => label(n.id)).join(", ")} ปิดอยู่ · งานของกล่องนั้นจะรอจนกว่าเครื่องนั้นเปิด</div>}
          {slots === 0 && !team && <div className="worker-note warn">ยังไม่มีเครื่องที่เลือกออนไลน์ งานจะรอในคิว
            {!workers?.local.running && <button className="link" onClick={onStartLocalWorker}>เปิด Worker บนเครื่องนี้</button>}</div>}
          {error && <div className="form-error">{error}</div>}
          {failed && !busy && <div className="form-error">⚠ {failed}</div>}
          <div className="row-btns end">
            <button onClick={onClose}>ยกเลิก</button>
            <button className="primary" disabled={busy || problems.length > 0} onClick={submit}>
              {busy ? "กำลังเริ่ม…" : waitOn ? `▶ เริ่มเฝ้ากล่อง · ทีละ ${fmt(s.atOnce)}` : !newOn && !wantStock ? "▶ รัน"
                : !newOn ? `▶ ทำของที่คา ${fmt(stockDo)} ชิ้น · ทีละ ${fmt(s.atOnce)}`
                : !s.feedOn ? `▶ รันไม่จำกัดชุด · ทีละ ${fmt(s.atOnce)}` : `▶ รัน ${fmt(total)} ชุด · ทีละ ${fmt(s.atOnce)}`}</button>
          </div>
        </footer>
      </div>
    </div>
  );
}

/** one numbered part of the run dialog; onToggle: it folds, its head then says what is set (side) */
function Sec({ n, title, side, open, onToggle, children }: { n: number; title: string; side?: React.ReactNode; open?: boolean;
  onToggle?: () => void; children: React.ReactNode }) {
  const folds = !!onToggle;
  const shown = !folds || open;
  return (
    <section className={`rd-sec${folds ? " folds" : ""}${shown ? "" : " shut"}`}>
      <div className="rd-head" {...(folds ? { role: "button", tabIndex: 0, "aria-expanded": shown, onClick: onToggle,
        onKeyDown: (e: React.KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onToggle!(); } } } : {})}>
        <span className="rd-num">{n}</span><b>{title}</b>
        {side && <span className="rd-side" title={typeof side === "string" ? side : undefined}>{side}</span>}
        {folds && <span className="rd-caret">{shown ? "ซ่อน ▴" : "แก้ ▾"}</span>}
      </div>
      {shown && <div className="rd-in">{children}</div>}
    </section>
  );
}
