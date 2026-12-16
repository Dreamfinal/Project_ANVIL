import { useEffect, useMemo, useState } from "react";
import { AI_BOX_TYPES, AiSelects, aiBody, lockLabel, RUN_AI_PICK, useAiPick } from "./AiPick";
import { api, pieceName, runnable, runnableAll, type BoxLimit, type ProjectRow, type RunPreset, type RunSettings, type SavedRun, type StockBox, type StockPiece, type WorkersState } from "./api";
import { colorOf } from "./machines";
import { NumInput } from "./NumInput";
import type { AnvilNode } from "./types";

import { groupEntries, oldSets, savedNow, toSettings, type PortInput } from "./runSettings";
export { toSettings, type PortInput };

/** a "?" that explains on hover (owner 22 Nov 2026: "ถ้ามี ? แล้วโฮเวอเม้าแล้วมีอธิบายก็จะช่วยได้มาก"); inside a label it
 *  does not pick the option */
function Tip({ text }: { text: string }) {
  return <span className="qtip" title={text} aria-label={text} role="img" onClick={(e) => e.preventDefault()}>?</span>;
}

// "จำนวนและเป้าหยุด" (phase 7 item 190, owner 22 Nov 2026: "ให้มันเป็นไปในทางเดียวกัน ไม่ใช่ตัดผ้าแปะๆ"): one rule in every
// mode, as the Server does it (queue._fill, claim): no more than n jobs of the run at once, all boxes together, and
// pieces go into the first boxes only while the run has room, so what goes on to the next box gets the free place first
const SHARE_TIP = "Session n = ทั้งรอบมีงาน AI ทำพร้อมกันรวมไม่เกิน n งาน ทุกกล่องแบ่งกันใช้ ไม่ได้แยกให้แต่ละกล่อง\n"
  + "ของเข้ากล่องแรกได้เมื่อทั้งรอบยังไม่เต็ม n เท่านั้น งานที่ไหลไปกล่องถัดไปจึงได้ช่องว่างก่อน\n"
  + "เช่น ตั้ง 20: กล่อง 1 ทำ 20 → เสร็จ 5 → กล่อง 1 ทำ 15 กล่อง 2 ทำ 5 → กล่อง 2 เสร็จ 5 กล่อง 1 เสร็จอีก 10 → กล่อง 1 ทำ 5 กล่อง 2 ทำ 10 กล่อง 3 ทำ 5";
// the three columns are named Session / Input / Output (owner 27 Nov 2026: "เอาชื่อ session input output … ส่วนคำอธิบาย
// ภาษาไทยค่อยไปใส่ตรง ?"), after "รับเข้า 1" read as one run made a run of group 4 take 1 of 33 waiting pieces
// "Input" is gone (phase 7 item 207, owner 28 Nov 2026: "งงชิบหาย ตัด input ออก จะสื่อสารง่ายกว่าป่าว"): one column
// meant sets of new pieces, waiting pieces taken, or a box's jobs started, and read as a target ("Session 5 Input 1"
// ran one job at a time). What goes in is said in part 2 in its own words: "ส่งครั้งเดียว / ส่งซ้ำ", "หยิบ n ชิ้น"
const AT_ONCE_TIP = "Session = จำนวนงาน AI ที่ทำพร้อมกันได้สูงสุด (รันขนาน) · เป็นเพดาน ถ้ามีงานน้อยกว่านี้ ช่องที่เหลือก็ว่าง\n\n" + SHARE_TIP
  + "\n\nแถวกล่อง: กล่องนี้ทำพร้อมกันได้ไม่เกินเท่านี้ จากโควตาของทั้งรอบ";
const SEND_TIP = "ส่งของชุดเดิมซ้ำ = ในรอบเดียว ส่งของที่พิมพ์หรือแนบเข้ากล่องแรกใหม่เรื่อยๆ (1 บรรทัด = 1 งาน · ไฟล์ 1 ไฟล์ = 1 งาน) "
  + "ทำพร้อมกันไม่เกิน Session ไม่มีพัก จนถึง Output หรือเงื่อนไขหยุด · ต่างจาก 🔁 วนรอบใหม่ ที่จบรอบแล้วเริ่มรอบใหม่ทั้งรอบ\n\n"
  + "ใช้เมื่อกล่องแรกได้ผลไม่เหมือนกันทุกครั้ง เช่น ให้ AI หาข่าวเอง · ถ้ากล่องแรกต้องการของคนละชิ้น อย่าใช้ จะได้ผลซ้ำกัน";
const GOOD_TIP = "Output = ผลที่ต้องการ\n\n"
  + "ทั้งรอบ: หยุดทั้งรอบเมื่อได้ผลที่ปลายทางของช่วงที่รันครบเท่านี้ · ของที่ส่งไปโรงงานอื่นนับด้วย · "
  + "กล่องแรกที่ไม่มีช่องรับ (และไม่ได้ตั้ง Output ของตัวเอง) ทำงานของตัวเองซ้ำทีละงานจนทั้งรอบครบ\n\n"
  + "แถวกล่อง: กล่องนี้ทำต่อจนส่งของออกครบเท่านี้ · นับทุกช่องที่ส่งออก (รวมช่องอย่าง \"ไม่ใช้\") ยกเว้นช่องทางงานเสีย "
  + "(เช่น พักงาน) · งานที่พัง หรือทำจบแต่ไม่ส่งอะไรออก ไม่นับ · ไม่เริ่มงานเกินที่ยังขาด · ของที่มาถึงทีหลังคาไว้หน้ากล่อง ไม่หาย\n\n"
  + "กล่องแรกที่ไม่มีช่องรับ ไม่ต้องรอใคร: ทำงานของตัวเองซ้ำทีละงานจนครบ และบอก AI ว่ายังขาดอีกกี่ชิ้น "
  + "(ถ้า AGENTS.md กำหนดจำนวนไว้เอง AI ทำตาม AGENTS.md) · ทำ 2 ครั้งติดแล้วไม่ได้ผลเลย หยุดกล่องนั้น";
const TIPS = {
  stock: "ทำของที่รออยู่หน้ากล่องตอนนี้ แล้วจบรอบ · ไม่ใส่ของใหม่ · ไม่รับของที่มาถึงทีหลัง\n\n" + SHARE_TIP,
  new: "พิมพ์หรือแนบไฟล์เป็นงานใหม่ ส่งเข้ากล่องแรก · ส่งครั้งเดียว หรือส่งซ้ำจนถึงเงื่อนไขหยุด (ตั้งในข้อทำซ้ำและเงื่อนไขหยุด) · ของที่รออยู่หน้ากล่องไม่ถูกแตะ\n\n" + SHARE_TIP,
  wait: "ทำของที่รออยู่ก่อน แล้วเฝ้ากล่องต่อ · งานที่กล่องก่อนหน้าส่งมาระหว่างนั้น (จากเครื่องไหนหรือรอบไหนก็ได้) หยิบมาทำเอง "
    + "จนหยิบครบจำนวนที่ตั้ง หรือถึงเงื่อนไขหยุด\n\n"
    + "ถ้าหน้ากล่องมีเกต 🎫 จองคิว ที่ 📋 เก็บรายชื่อไว้ จะขอจากรายชื่อนั้นมาทำทีละตัวเองด้วย (1 ตัว = หยิบ 1 ชิ้น)\n\n" + SHARE_TIP,
} as const;
const FAIL_TIP = "งานที่ลองครบทุกครั้งแล้วยังพัง (เช่น ตีกลับครบ 3 ครั้ง) ถึงจำนวนนี้ ทั้งรอบหยุดตาม \"ถึงเป้าแล้ว\" ข้างล่าง · "
  + "ครั้งที่พังแล้วยังลองใหม่ได้ไม่นับ · งานที่ส่งกลับไปแก้จนครบ \"วนได้ n รอบ\" ไม่นับ · ไม่ติ๊ก = พังเท่าไรก็รันต่อ\n\n"
  + "ถ้าไม่มีงานพังเลย และไม่ได้ตั้งเป้าอื่น ส่งซ้ำ หรือเฝ้ากล่อง จะทำไปเรื่อยๆ จนกดหยุดเอง";
// phase 7 item 239 (owner 1 Dec 2026: "ถ้ากล่อง 1.5 พักงาน มีของเข้าไป 1ชิ้น(หรือมากกว่า1ชิ้น) จะหยุดรันทันที")
const STORE_TIP = "ของไหลเข้า 📥 กล่องเก็บของที่เลือก ในรอบนี้ ครบจำนวนนี้ ทั้งรอบหยุดตาม \"ถึงเป้าแล้ว\" ข้างล่าง (อยากหยุดทันที เลือก \"หยุดทันที\") · "
  + "นับเฉพาะของที่เข้ามาในรอบนี้ ของที่คาอยู่ก่อนแล้วไม่นับ · 🔁 วนรอบใหม่: นับรวมทุกรอบ\n\n"
  + "ถ้าไม่มีของเข้ากล่องนั้นเลย และไม่ได้ตั้งเป้าอื่น ส่งซ้ำ หรือเฝ้ากล่อง จะทำไปเรื่อยๆ จนกดหยุดเอง";
const LOOP_TIP = "ทำครบรอบแล้วไม่จบ ขึ้นรอบใหม่ด้วยค่าเดิมทุกอย่าง (กล่อง/กรุ๊ป Session Output AI) วนไปจนกว่าจะกดหยุดที่ปุ่มบนสุด · "
  + "Output นับต่อรอบ (Output 1 = ทุกรอบได้ 1 ชิ้นแล้วขึ้นรอบใหม่) · ใช้ token ครบ / เวลาผ่านไป / งานพังครบ ที่ติ๊กไว้ นับรวมทุกรอบ ถึงเมื่อไรหยุดทั้งหมด\n\n"
  + "Server เป็นคนเริ่มรอบใหม่เอง ปิดหน้าเว็บได้ · ถ้ารอบใหม่เริ่มไม่ได้ (เช่น ไม่มีของรอ) ลองใหม่ทุก 1 นาที";
const GAP_TIP = "พักก่อนขึ้นรอบใหม่แต่ละครั้ง สุ่มเวลาใหม่ทุกรอบระหว่างสองเลขนี้ (เช่น 7–15 นาที) · สองเลขเท่ากัน = พักเท่านั้นทุกรอบ · "
  + "ใช้กับ 🔁 วนรอบใหม่ · อยากเว้นระยะระหว่างชิ้นในรอบด้วย ติ๊ก ⏰ เว้นระยะ ข้างบน";
// phase 7 item 243 (owner 1 Dec 2026: "ทำไมการสุ่มเวลา นายเอาไปผูกกับเงื่อนไขเดียวแบบนั้นอะ มันควรใช้ได้ทุกอันสิ")
const PACE_TIP = "ส่งของเข้ากล่องแรกทีละ 1 ชิ้น แล้วสุ่มรอระหว่างสองเลขนี้ก่อนส่งชิ้นถัดไป (เช่น 7–15 นาที สุ่มใหม่ทุกชิ้น) · สองเลขเท่ากัน = รอเท่านั้นทุกชิ้น\n\n"
  + "ใช้ได้ทุกแบบ: ครั้งเดียว = ปล่อยของที่คาอยู่ทีละชิ้นห่างๆ · ส่งของชุดเดิมซ้ำ = ส่งชุดเดิมห่างๆ · 📡 เฝ้ากล่อง = หยิบงานที่ไหลมาทีละชิ้นห่างๆ · "
  + "🔁 วนรอบใหม่ = เว้นระยะในแต่ละรอบ (พักระหว่างรอบตั้งแยกได้)\n\n"
  + "ของใหม่หลายบรรทัด เข้าพร้อมกันเป็น 1 ชุด (เว้นระยะระหว่างชุด ไม่ใช่ระหว่างบรรทัด) · Session ยังเป็นเพดานเหมือนเดิม · "
  + "Server นับเวลาเอง ปิดหน้าเว็บได้";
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
  /** phase 7 item 5: run from the team web, on the member's own machine only · 🛡 admin = a แอดมิน, who may pick the
   *  machines too (workers then holds the Server's list, mine = their own machine) */
  team?: { worker: { name: string; online: boolean } | null; admin?: boolean };
  /** "▶ ทำ" on a box (owner 12 Nov 2026: "ถ้ารันจากตรงนี้ มันจะใช้ astra สูงสุดเลย แทนที่จะเลือกโมเดลได้"): open set to
   *  that box alone, working on what waits for it, so the AI can be picked like any run */
  startBox?: string;
  /** ⚙ ปรับแต่ง on a saved run in the ▾ menu: open with it loaded, to change and save over */
  startPreset?: string;
  /** what was selected on the board when ▶ รัน was pressed (owner 12 Nov 2026: "ถ้ากดกล่องไหนคาไว้ พอกดรัน มันจะติ๊กกล่องนั้น
   *  ให้เป็นค่าเริ่ม"): a box opens set to that box, one group to that group, several boxes or groups to หลายกล่อง with
   *  those boxes ticked (phase 7 item 131: nothing filled in between) */
  pick?: string[];
  /** "▶ รันต่อ" on a gate that chooses the way (phase 7 item 245): opened set to the gate's group (pick), said on the head */
  startGate?: { label: string; n: number; ask?: string };
  /** 🎫 a จองคิว gate that keeps its list, picked in "รันอะไร" (phase 7 item 262, owner 4 Dec 2026: "ทั้งฉันทั้งทีมอะรันจาก
   *  เกท210งานนั่นไม่ได้ มันไม่มีให้เลือก"): the window opens again set to that gate, as its ▶ แจกงาน does (App.runGate) */
  onAskGate?: (gateId: string) => void;
  onUpdatePreset?: (id: string, name: string, s: SavedRun) => void;
};

// what the window opens with: the smaller way (หลักที่ 2), one job at once, one set of new pieces in · except "หยิบ":
// "ทั้งหมด" is ticked (feedOn false; owner 29 Nov 2026: "ตรงช่องหยิบทั้งหมด ควรจะติ๊กให้แบบดีฟอลนะ ว่าหยิบทั้งหมด ถ้าใครไม่อยาก
// หยิบหมดค่อยมาติ๊กออก"): the owner's choice for this one box, shown ticked with the count, and the run still says
// {"all": true} itself (runSettings.toSettings), the Server never takes a missing count as all · in 📡 เฝ้ากล่อง the
// same tick is "ไม่จำกัด", which asks for a stop target before ▶ (problems)
export const DEFAULT_RUN: SavedRun = { perSet: 1, atOnce: 1, repeat: false, feedOn: false, feedN: 1, stOut: false, nOut: 1, stTok: false, nTok: 600000,
  stTime: false, nTime: 60, stFail: false, nFail: 1, stStore: false, nStore: 1, loop: false, gapOn: false, gapMin: 7, gapMax: 15,
  paceOn: false, paceMin: 7, paceMax: 15, how: "finish" };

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



const fmt = (n: number) => n.toLocaleString("th-TH");
const tok = (n: number) => (n >= 1e6 ? `${(n / 1e6).toFixed(2).replace(/\.?0+$/, "")} ล้าน` : n >= 1000 ? `${Math.round(n / 1000)}k` : String(n));

/** phase 7 10F (owner's choice from the run-scope demo, 10 Nov 2026; demo removed 8 Dec 2026): "รันกล่องเดียว รันหลายกล่อง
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
  onStart, onStartLocalWorker, onClose, team, startBox, startPreset, onUpdatePreset, pick, startGate, onAskGate }: Props) {
  const order = useMemo(() => boxesInOrder(nodes), [nodes]);
  const rows = useMemo(() => rowsOf(order, nodes), [order, nodes]);
  // a box's or a gate's name as the canvas shows it (a 📥 store in the stop targets, phase 7 item 239), never its id ·
  // looked up once per flow, not by a walk over every node at each of its many calls (phase 7 item 241)
  const names = useMemo(() => new Map(nodes.flatMap((n) => (n.type === "box" || n.type === "gate"
    ? [[n.id, n.data.label || (n.type === "gate" ? "กล่องไม่มีชื่อ" : n.id)] as const] : []))), [nodes]);
  const label = (id: string) => names.get(id) ?? id;
  // one group selected on the board when ▶ รัน was pressed: open set to that group (phase 7 item 101)
  const [pickedGroup] = useState(() => (!startBox && pick?.length === 1 && rows.some((r) => r.label != null && r.key === pick[0]) ? pick[0] : null));
  // one box selected: "กล่องเดียว"; several: "หลายกล่อง" with those ticked
  const [picked0] = useState(() => (startBox || pickedGroup ? [] : pickedBoxes(order, nodes, pick)));
  // "รัน …" on the head (phase 7 item 241): its picker open only when the board picked nothing (maybe forgotten)
  const [whatOpen, setWhatOpen] = useState(() => !startBox && !startPreset && !pickedGroup && !picked0.length);
  // the per-box rows, folded (phase 7 item 241): ตั้งเครื่องแยกรายกล่อง · ตั้งเพดานแยกรายกล่อง
  const [boxMOpen, setBoxMOpen] = useState(false);
  const [capOpen, setCapOpen] = useState(false);
  const [s, setS] = useState<SavedRun>(() => (startBox ? { ...DEFAULT_RUN, from: startBox, to: startBox }
    : picked0.length === 1 ? { ...DEFAULT_RUN, from: picked0[0], to: picked0[0] } : DEFAULT_RUN));
  // "หลายกล่อง" (phase 7 item 131): the boxes ticked, in the strip's order
  const [ticked, setTicked] = useState<string[]>(picked0.length > 1 ? picked0 : []);
  const [presetId, setPresetId] = useState("");
  const [scope, setScopeState] = useState<Scope>(startBox ? "box" : pickedGroup ? "group" : picked0.length ? (picked0.length === 1 ? "box" : "range") : "fac");
  const [gid, setGid] = useState<string | null>(pickedGroup);
  const [naming, setNaming] = useState<string | null>(null);
  // 🛡 a แอดมิน on the team web picks machines as the owner does (owner 28 Nov 2026: "ฉันจะกดจาก laptop แล้วเลือกเครื่อง
  // ให้ไปรันบน Server แทน laptop ฉัน"), starting at the smaller way: their own machine only, as a member's run
  const admin = !!team?.admin;
  const picks = !team || admin;
  const mine = admin ? workers?.mine ?? null : null;
  // a team member's machine only takes runs that member starts (phase 7 item 2): not offered here (a แอดมิน's own is)
  const machines = (workers?.workers ?? []).filter((w) => w.approved && (!w.member || w.worker_id === mine));
  const [off, setOff] = useState<Set<string>>(new Set()); // the owner: machines not used this time
  const [adminPick, setAdminPick] = useState<Set<string> | null>(null); // a แอดมิน: machines used (null = their own only)
  const adminOn = adminPick ?? new Set(mine ? [mine] : []);
  const isOn = (id: string) => (admin ? adminOn.has(id) : !off.has(id));
  const toggleMachine = (id: string) => {
    const flip = (o: Set<string>) => { const n = new Set(o); if (n.has(id)) n.delete(id); else n.add(id); return n; };
    if (admin) setAdminPick(flip(adminOn)); else setOff(flip);
  };
  const [vals, setVals] = useState<Record<string, PortInput>>({});
  const [error, setError] = useState<string | null>(null);
  // where the pieces come from: box/range = what waits in front of the first box and/or new ones, or "📡 เฝ้ากล่อง หยิบงานที่ไหลมา" (was "⏳ รอรับงาน")
  // (phase 7 item 172): what waits now and what comes to them later; else both ticks · "ทั้งสองอย่าง" is gone (phase 7
  // item 233, owner 30 Nov 2026: "ไอรันทั้งสองอย่างอะ ไม่มีเคสให้ใช้จริงหรอกนะ ตัดออกได้เลย"); one saved with it opens
  // as "ใส่ของใหม่", the new pieces it keeps (App.runSaved runs it so too)
  const [src, setSrc] = useState<"stock" | "new" | "wait" | null>(startBox ? "stock" : null);
  // a flow that starts only at an inbox (no start box to put new pieces in): what waits there is the work
  const [useNew, setUseNew] = useState(entries.length > 0);
  const [useStock, setUseStock] = useState(entries.length === 0);
  const [onward, setOnward] = useState<"wait" | "go">("wait");
  const [facs, setFacs] = useState<ProjectRow[] | null>(null);
  const [picked, setPicked] = useState<Set<string> | null>(null);
  const [others, setOthers] = useState<Record<string, Record<string, StockBox>>>({});
  // the parts that fold (ของที่จะทำ · ทำซ้ำและเงื่อนไขหยุด, phase 7 item 241): folded, their head says what is set
  const [openSec, setOpenSec] = useState<Record<string, boolean>>({});
  // the boxes given a row by hand in a long flow ("+ ตั้งเพดานให้กล่อง…", phase 7 item 190)
  const [capExtra, setCapExtra] = useState<string[]>([]);
  // 🤖 the AI model / effort of this run (owner 10 Nov 2026: "ค่าเริ่มต้นโมเดลตอนนี้มันรันด้วย luna medium มันต้องมีปุ่ม
  // ให้ปรับก่อนกดรันนะ"): empty = each box's own setting; the last pick is offered again next time
  const aiBoxes = nodes.filter((n) => n.type === "box" && AI_BOX_TYPES.has(n.data.executor.type)).length;
  const aiPick = useAiPick(RUN_AI_PICK, aiBoxes > 0);
  // 🔒 boxes with their own model (phase 7 item 260): the pick below does not reach them, said here
  const locked = nodes.flatMap((n) => n.type === "box" && n.data.ai_lock && AI_BOX_TYPES.has(n.data.executor.type)
    ? [{ label: n.data.label, lock: n.data.ai_lock }] : []);
  const lockNote = locked.length > 0 && <div className="hint rd-api-note">
    🔒 <b>ไม่ใช้ค่านี้:</b> กล่องที่ล็อกโมเดลไว้ {fmt(locked.length)} กล่อง ใช้โมเดลของกล่องเสมอ
    ({locked.map((x) => `${x.label}: ${lockLabel(x.lock, aiPick.models).slice(2)}`).join(" · ")})
  </div>;
  // 🔌 ส่ง API boxes keep the model set in the box: the pick below never reaches them (server queue.AI_TYPES has no
  // "api", chatbox.api_answer reads the box's own) · said here so no one thinks it does (owner 3 Dec 2026: "จะทำยังไงให้
  // user รู้ว่ากล่องนี้มันพิเศษ มันจะไม่ใช้ค่าโมเดลจากการรัน")
  const apiModels = nodes.flatMap((n) => n.type === "box" && n.data.executor.type === "api"
    ? [n.data.executor.model || "ยังไม่ได้เลือกโมเดล"] : []);
  const apiNote = apiModels.length > 0 && <div className="hint rd-api-note">
    🔌 <b>ไม่ใช้ค่านี้:</b> กล่องส่ง API {fmt(apiModels.length)} กล่อง ใช้โมเดลที่ตั้งไว้ในกล่องเสมอ
    ({[...new Set(apiModels)].join(", ")})
    · เปลี่ยนได้ที่แผงขวาของกล่องนั้น</div>;
  // the parts' numbers (phase 7 item 241): 1 เครื่องที่รัน · 2 Session/Output · 3 AI ที่ใช้ (none without an AI box) ·
  // then ของที่จะทำ and ทำซ้ำและเงื่อนไขหยุด
  const srcN = aiBoxes > 0 ? 4 : 3;
  const stopN = srcN + 1;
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
  // 📋 opened from a 🎫 จองคิว gate that keeps its list (phase 7 item 262): the run asks the gate, one item per job,
  // until the list runs out (or Output / a stop target) · nothing to put in, nothing waiting to take
  const ask = startGate?.ask;
  // 🎫 the จองคิว gates holding a kept list (📦 stock says list on them only): offered in "รันอะไร" (item 262)
  const askGates = nodes.flatMap((n) => {
    const l = n.type === "gate" ? stock[n.id]?.list : undefined;
    return l ? [{ id: n.id, label: (n.data as { label?: string }).label || n.id, free: l.free, n: l.n }] : [];
  });
  // 📡 เฝ้ากล่อง: what waits now, then what comes to the boxes until a stop target (no new pieces)
  const waitOn = boxy && srcNow === "wait";
  const wantNew = boxy ? srcNow === "new" : useNew;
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
  const used = machines.filter((w) => isOn(w.worker_id));
  // 🖥 กล่องไหนรันเครื่องไหน (owner 10 Nov 2026: "เลือกเครื่องTop ให้เครื่องTopรันกล่อง 1 … เลือกเครื่องนี้ รันกล่อง 2" ·
  // "หัวหน้าใช้ได้เลย"): every machine, a team member's too (their Codex / Claude quota)
  const everyMachine = (workers?.workers ?? []).filter((w) => w.approved)
    .sort((a, b) => Number(b.online) - Number(a.online) || Number(!!a.member) - Number(!!b.member));
  const isHere = (w: { local: boolean; name: string }) => w.local || w.name === workers?.local.name;
  // the team web is not the Server: its machines named for a แอดมิน as "yours" and "the Server"
  const nameOf = (w: { worker_id: string; local: boolean; name: string }) => !team ? (isHere(w) ? "เครื่องนี้ (Server)" : w.name)
    : w.worker_id === mine ? `เครื่องของคุณ (${w.name})` : isHere(w) ? `เครื่อง Server (${w.name})` : w.name;
  const scopeBoxes = one ? order.filter((n) => n.id === from) : several ? order.filter((n) => setIds.includes(n.id)) : order;
  const [boxOn, setBoxOn] = useState<Record<string, string>>({});
  const boxWorkers = Object.fromEntries(scopeBoxes.filter((n) => boxOn[n.id]).map((n) => [n.id, [boxOn[n.id]]]));
  const boxesPicked = Object.keys(boxWorkers).length;
  // a box left without a machine of its own runs on the ones picked in "ใช้เครื่องไหน" (queue: box_workers[box] or the
  // run's workers), and its choice says so (phase 7 item 238, owner 1 Dec 2026: "ถ้าฉันเลือกเครื่องข้างบนแล้ว พวกกล่องย่อยๆ
  // ควรจะฟอลโลตามเครื่องที่ฉันกดเลือกข้างบน" · it did, but read "เครื่องไหนก็ได้", so every box was set by hand)
  const aboveText = !team && !off.size ? "ทุกเครื่อง" : used.length === 0 ? "ยังไม่ได้เลือก"
    : used.length === 1 ? nameOf(used[0]) : `${fmt(used.length)} เครื่อง`;
  // on the member's own machine, as every team run was: a member, or a แอดมิน who picked nothing else
  const ownRun = !!team && (!admin || (!boxesPicked && used.every((w) => w.worker_id === mine)));
  // 🔒 any other run goes to the Server's machines: Codex only (phase 7 item 248, queue.check_provider)
  const claudeLocked = !ownRun;
  const offPicked = scopeBoxes.filter((n) => boxOn[n.id] && !everyMachine.find((w) => w.worker_id === boxOn[n.id])?.online);
  const slots = used.filter((w) => w.online && !w.paused).reduce((a, w) => a + w.slots, 0);
  const newOn = wantNew && perSet > 0;

  const problems: string[] = [];
  if (many && !setIds.length) problems.push("ติ๊กกล่องที่จะรันอย่างน้อย 1 กล่อง");
  else if (!ask && wantNew && ports.length === 0 && !wantStock) problems.push(one ? "กล่องนี้ไม่มีพอร์ตรับ" : many ? "กล่องที่ติ๊กไม่มีพอร์ตรับ"
    : "ผังนี้ไม่มีกล่องเริ่มต้น (กล่องที่ไม่มีท่อเข้า) · ติ๊ก \"ทำต่อของที่คาอยู่\" แทน");
  if (grp && !gRow) problems.push(groupRows.length ? "กดชื่อกรุ๊ปที่จะรัน" : "ผังนี้ยังไม่มีกรุ๊ป");
  if (focusing && focusOn.size === 0) problems.push(focusList ? "โหมดโฟกัส: ติ๊กชิ้นที่จะรันอย่างน้อย 1 ชิ้น (หรือเอาโหมดโฟกัสออก)" : "กำลังโหลดของที่รอ…");
  if (scope === "multi" && chosen.length < 2) problems.push("ติ๊กโรงงานอย่างน้อย 2 โรงงาน (โรงงานเดียวใช้ \"โรงงานเดียว\")");
  const something = newOn || waitOn || (wantStock && (boxy ? firstReady : stockAll) > 0);
  if (!ask && !something && !(many && !setIds.length)) problems.push(boxy
    ? (srcNow === "stock" ? `ไม่มีของรออยู่${several ? "ที่" : "ก่อน "}${firstName} · ถ้าจะรอของที่กล่องก่อนหน้ากำลังทำ เลือก "📡 เฝ้ากล่อง" หรือ${grp ? "เลือกกรุ๊ป" : many ? "ติ๊กกล่อง" : "เลือกกล่อง"}อื่น`
      : "ใส่ของอย่างน้อย 1 งาน (พิมพ์ หรือแนบไฟล์) · ถ้าจะรอของที่กล่องก่อนหน้ากำลังทำ เลือก \"📡 เฝ้ากล่อง\"")
    : (wantStock && !useNew ? "โรงงานที่รันยังไม่มีของคา · ติ๊ก \"ใส่ของใหม่\"" : "ใส่ของอย่างน้อย 1 งาน (พิมพ์ หรือแนบไฟล์) หรือติ๊ก \"ทำต่อของที่คาอยู่\""));
  // the 📥 stores of the flow, for "มีของเข้ากล่องเก็บของ" (phase 7 item 239)
  const stores = nodes.filter((n) => n.type === "gate" && n.data.gtype === "store");
  const storeOn = !!s.stStore && !!s.storeGate && stores.some((n) => n.id === s.storeGate);
  // any stop target will do (item 239: งานพังครบ / ของเข้ากล่องเก็บของ too); one that may never come is said below
  const sureStop = s.stOut || s.stTok || s.stTime;
  const anyStop = sureStop || !!s.stFail || storeOn;
  const loopOn = !!s.loop; // "🔁 วนรอบใหม่", once "ทำงานไปเรื่อยๆ" (phase 7 item 234)
  // "ส่งของชุดเดิมซ้ำ" (phase 7 item 207) counts only with new pieces; with 🔁 too (a saved run from before item 241) it
  // is said, not guessed (times null)
  const repeatOn = !!s.repeat && wantNew;
  const times: "once" | "repeat" | "loop" | null = loopOn ? (repeatOn ? null : "loop") : repeatOn ? "repeat" : "once";
  const repeatWhy = waitOn ? "เฝ้ากล่องหยิบงานที่ไหลมาเองอยู่แล้ว" : !wantNew ? `ใช้ได้เมื่อเลือก "ใส่ของใหม่" ในข้อ ${srcN}` : null;
  const loopWhy = waitOn ? "ใช้กับเฝ้ากล่องไม่ได้ (เฝ้ากล่องรองานที่ไหลมาอยู่แล้ว)" : focusing ? "ใช้กับโหมดโฟกัสไม่ได้ (ชิ้นที่เลือกทำได้ครั้งเดียว)"
    : chosen.length > 1 ? "ใช้ได้กับรันโรงงานเดียว" : null;
  const stopProblems: string[] = [];
  if (waitOn && !s.feedOn && !anyStop) stopProblems.push(`เฝ้ากล่อง ต้องตั้งจำนวนที่หยิบในข้อ ${srcN} หรือ Output (ข้อ 2) หรือเงื่อนไขหยุดอย่างน้อย 1 ข้อ (ข้อ ${stopN}) ไม่อย่างนั้นจะรอไม่หยุด`);
  if (newOn && repeatOn && !anyStop) stopProblems.push(`ส่งของชุดเดิมซ้ำ ต้องตั้ง Output (ข้อ 2) หรือเงื่อนไขหยุดอย่างน้อย 1 ข้อ (ข้อ ${stopN}) ไม่อย่างนั้นจะไม่หยุดเลย`);
  if (s.stStore && !storeOn) stopProblems.push(`เงื่อนไขหยุด "มีของเข้า": เลือกกล่องเก็บของในข้อ ${stopN}`);
  if (times === null) stopProblems.push(`ทำกี่ครั้ง (ข้อ ${stopN}): เลือก "ส่งของชุดเดิมซ้ำ" หรือ "🔁 วนรอบใหม่" อย่างเดียว`);
  if (loopOn && loopWhy) stopProblems.push(`🔁 วนรอบใหม่${loopWhy} · เลือกทางอื่นในข้อ ${stopN}`);
  if (loopOn && s.gapOn && (s.gapMin ?? 7) > (s.gapMax ?? 15)) stopProblems.push("พักระหว่างรอบ: เลขแรกต้องไม่มากกว่าเลขหลัง");
  if (s.paceOn && (s.paceMin ?? 7) > (s.paceMax ?? 15)) stopProblems.push("⏰ เว้นระยะ: เลขแรกต้องไม่มากกว่าเลขหลัง");
  problems.push(...stopProblems);
  if (!team && machines.length > 0 && used.length === 0) problems.push("ต้องเลือกเครื่องอย่างน้อย 1 เครื่อง");
  if (admin && boxesPicked && used.length === 0) problems.push("เลือกเครื่องรายกล่องแล้ว ต้องกดเลือกเครื่องของทั้งรอบอย่างน้อย 1 เครื่องด้วย (ข้อ \"ใช้เครื่องไหน\")");
  if (newOn && perSet > 1_000_000) problems.push("รวมแล้วเกิน 1,000,000 งาน");
  // 🔒 Claude only on a member's own machine (phase 7 item 248): said, never switched to Codex by itself
  if (claudeLocked && aiBoxes > 0 && ai.provider === "claude") problems.push("รอบนี้รันด้วย Server เลือกค่าย Claude ไม่ได้ (ล็อกไว้ให้ใช้แค่ Codex) · เปลี่ยนค่ายในข้อ \"AI ที่ใช้\" เป็น Codex");

  // the stops other than Output (part 2), as the head of part "ทำซ้ำและเงื่อนไขหยุด" says them
  const moreStops = [s.stTok && `ใช้ token ครบ ${tok(s.nTok)}`, s.stTime && `ผ่านไป ${fmt(s.nTime)} นาที`,
    s.stFail && `งานพังครบ ${fmt(s.nFail ?? 1)} งาน`, storeOn && `ของเข้า ${label(s.storeGate!)} ครบ ${fmt(s.nStore ?? 1)} ชิ้น`]
    .filter(Boolean) as string[];
  const stops = [...(s.stOut ? [`Output ครบ ${fmt(s.nOut)} ชิ้น`] : []), ...moreStops];
  // ส่งซ้ำ / เฝ้ากล่อง with only stops that may never come (item 239): it is allowed, and said
  const mayNotStop = !loopOn && !sureStop && anyStop && ((newOn && repeatOn) || (waitOn && !s.feedOn))
    ? `ถ้าไม่มี${[s.stFail && "งานพัง", storeOn && `ของเข้า ${label(s.storeGate!)}`].filter(Boolean).join(" หรือ")}เลย รอบนี้จะ${waitOn ? "เฝ้า" : "ส่งซ้ำ"}ไปเรื่อยๆ จนกดหยุดเอง`
    : null;
  // "🔁 วนรอบใหม่" (phase 7 item 234): said after the stop targets, which then count over all rounds
  const gapText = loopOn && s.gapOn ? ((s.gapMin ?? 7) === (s.gapMax ?? 15) ? `${fmt(s.gapMin ?? 7)} นาที` : `${fmt(s.gapMin ?? 7)}–${fmt(s.gapMax ?? 15)} นาที (สุ่ม)`) : "";
  const loopText = loopOn ? `วนรอบใหม่จนกดหยุด${gapText ? ` · พักระหว่างรอบ ${gapText}` : " · ขึ้นรอบใหม่ทันที"}` : "";
  const minutes = (a: number, b: number) => (a === b ? `${fmt(a)} นาที` : `${fmt(a)}–${fmt(b)} นาที (สุ่ม)`);
  const paceText = s.paceOn ? `⏰ เว้นระยะ ${minutes(s.paceMin ?? 7, s.paceMax ?? 15)} ก่อนชิ้นถัดไป` : "";
  const tickNames = setIds.length > 6 ? `${setIds.slice(0, 6).map(label).join(" · ")} …` : setIds.map(label).join(" · ");
  const what = one ? `กล่อง ${from ? label(from) : ""}` : many ? `${fmt(setIds.length)} กล่อง (${tickNames})`
    : grp ? `${firstName} (${fmt(setIds.length)} กล่อง)`
    : chosen.length > 1 ? `${fmt(chosen.length)} โรงงาน (${chosen.join(" · ")})` : "ทั้งผัง";
  // what waits is done once a piece (phase 7 item 75); "หยิบ n ชิ้น" (once "Input", phase 7 item 207) counts those
  // pieces, shown only when no new pieces may go in: with them, what waits goes in whole (pickOn false → all)
  const waitingN = boxy ? firstReady : stockAll;
  const pickOn = wantStock && !wantNew;
  const stockDo = Math.min(focusing ? focusOn.size : waitingN, pickOn && !waitOn && s.feedOn ? s.feedN : Infinity);
  // the rows of the boxes: a run of one factory only (a box id is of one factory), the boxes that run
  const canCaps = chosen.length === 1;
  const caps: Record<string, BoxLimit> = canCaps ? Object.fromEntries(Object.entries(s.caps ?? {})
    .filter(([b, c]) => scopeBoxes.some((n) => n.id === b) && (c.at_once || c.good))) : {};
  const capsN = Object.keys(caps).length;
  // what 📡 เฝ้ากล่อง takes, said in the summary (phase 7 item 207)
  const pickText = s.feedOn ? `${fmt(s.feedN)} ชิ้น` : "ไม่จำกัด";
  // "Session 5" with one piece sent once: one job, the other four wait for work (owner 28 Nov 2026: "ตั้ง 5 session แต่มัน
  // ไม่ทำงาน 5 session มันทำงานทีละ1เอง"), said where the pieces are put in
  const sendNote = newOn && !repeatOn && s.atOnce > perSet
    ? `กล่องแรกเริ่ม ${fmt(perSet)} งาน · ตั้ง Session ${fmt(s.atOnce)} ไว้ ช่องที่เหลือจะว่างจนกว่ากล่องถัดไปมีงาน · อยากทำพร้อมกันมากขึ้น พิมพ์หลายบรรทัด (1 บรรทัด = 1 งาน)`
    : null;
  const pieces = [newOn && <>ของใหม่ <b>{fmt(perSet)} งาน</b>{repeatOn ? " ส่งซ้ำจนถึงเงื่อนไขหยุด" : ""}</>,
    wantStock && <>{focusing ? "🎯 " : ""}ของที่คา <b>{stockDo < waitingN ? `${fmt(stockDo)} จาก ${fmt(waitingN)} ชิ้น` : `${fmt(waitingN)} ชิ้น`}</b>{focusing ? " ที่เลือก" : ""}</>].filter(Boolean);
  // the machines take as many at once as the run asks for ("รันพร้อมกัน n ชุด", owner 10 Nov 2026: "ถ้าเลือกจะรัน 10 session
  // มันก็ต้องรันพร้อมกันได้ 10 session"), shared among the machines that are on
  const where = ownRun ? (chosen.length > 1 ? "บนเครื่องของคุณ ทุกโรงงานในรอบนี้" : "บนเครื่องของคุณ")
    : `ใช้ ${used.filter((w) => w.online).length} เครื่อง${s.atOnce > 1 ? ` · ทำพร้อมกัน ${fmt(s.atOnce)} งานจริง (เครื่องเพิ่มช่องให้เอง)` : ""}`;
  const stopText = loopOn ? <><b>🔁 {loopText}</b>{stops.length ? <> · หยุดทั้งหมดเมื่อ{moreStops.join(" หรือ ") || "กดหยุด"}{s.stOut ? ` · Output ${fmt(s.nOut)} ชิ้นต่อรอบ` : ""}</> : ""}</>
    : stops.length ? <><b>หยุดเมื่อ</b>{stops.join(" หรือ ")} แล้ว{s.how === "now" ? "หยุดทันที" : "ทำงานที่ค้างให้จบ"}</>
    : waitOn && !s.feedOn ? "ยังไม่ได้ตั้งเงื่อนไขหยุด" : waitOn ? "หยุดเมื่อหยิบครบแล้วทำจบ" : "หยุดเมื่อทำครบ";
  const capText = capsN > 0 && <> · เพดานรายกล่อง {fmt(capsN)} กล่อง</>;
  const summary = waitOn ? <>รัน <b>{what}</b> · <b>📡 เฝ้ากล่อง</b> ทำของที่คาอยู่ตอนนี้ ({fmt(firstReady)} ชิ้น) แล้วรองานที่ไหลมาถึงต่อ
    · <b>Session {fmt(s.atOnce)}</b> · หยิบ {pickText}{capText}{paceText && <> · <b>{paceText}</b></>} · {stopText}
    {" "}· {where}</> : <>รัน <b>{what}</b> · {pieces.map((p, i) => <span key={i}>{i ? " + " : ""}{p}</span>)}
    {(newOn || wantStock) && <> · <b>Session {fmt(s.atOnce)}</b>{capText}{paceText && <> · <b>{paceText}</b></>} · {stopText}</>}
    {wantStock && !newOn && stockDo < waitingN && <> · ที่เหลือคาไว้ทำทีหลัง</>}
    {" "}· {where}
    {scope === "fac" && onward === "wait" && sendsOf(flowName).length > 0 && <> · ของที่ส่งไป {sendsOf(flowName).join(", ")} รอที่นั่น</>}</>;

  // the saved run being changed (kept while its settings are changed, so it can be saved over)
  const [base, setBase] = useState<string>("");
  // a saved run from before item 207 that put new pieces in n sets: now once, said in part 2 until another is picked
  const [oldN, setOldN] = useState<number | null>(null);
  const baseP = presets.find((x) => x.id === base);
  useEffect(() => { if (startPreset) usePreset(startPreset); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const usePreset = (id: string) => {
    setPresetId(id);
    setBase(id);
    const p = presets.find((x) => x.id === id);
    setOldN(p ? oldSets(p.settings) : null);
    if (!p) return;
    setS({ ...DEFAULT_RUN, ...savedNow(p.settings) }); // one saved before item 190 / 207: read as it meant (runSettings.savedNow)
    if (p.settings.group) setGid(p.settings.group);
    // หลายกล่อง: the boxes it ticked (one from before item 131, ตั้งแต่…ถึง…: every box between its two)
    const isMany = !p.settings.group && (!!p.settings.boxes?.length || (!!p.settings.from && !!p.settings.to && p.settings.from !== p.settings.to));
    if (isMany) setTicked(savedTicks(order, p.settings));
    const boxyP = !!p.settings.group || isMany || !!(p.settings.from && p.settings.to);
    setScopeState(p.settings.group ? "group" : isMany ? "range" : p.settings.from && p.settings.to ? "box" : "fac");
    // what it works on (phase 7 item 172); one saved before says nothing: as the window opens
    const ps = p.settings.src;
    if (boxyP) setSrc(ps === "both" ? "new" : ps ?? null);
    else if (ps && ps !== "wait") { setUseNew(ps !== "stock"); setUseStock(ps !== "new"); }
    setVals({});
  };
  const saved = (): SavedRun => ({ ...s, perSet, group: grp && gRow ? gRow.key : undefined, boxes: many ? setIds : undefined,
    ...(one && from ? { from, to: from } : { from: undefined, to: undefined }),
    src: boxy ? srcNow : useNew && useStock ? "both" : useStock ? "stock" : "new",
    blanks: current.filter((v) => v.port !== "").reduce((a, v) => a + (v.count || 0), 0) });
  const submit = () => {
    if (problems.length) { setError(problems[0]); return; }
    // the owner: only when some machine is left out · a แอดมิน: whenever it is not their own machine alone
    const workersList = team ? (ownRun ? undefined : used.map((w) => w.worker_id)) : off.size ? used.map((w) => w.worker_id) : undefined;
    // only what waits goes with the same settings too (phase 7 item 75): at once, how many, the stop targets
    // what waits goes in whole when "หยิบ n ชิ้น" is not shown (new pieces may go in too)
    const sv = saved();
    if (ask) {
      // 📋 asks to the gate (item 262): one empty piece per set, sets on and on (feed all) until the list runs out
      const asked: RunSettings = toSettings({ ...sv, repeat: true, feedOn: false }, true, workersList,
        grp && gRow ? { boxes: setIds, label: gRow.label ?? "" } : undefined, canCaps ? scopeBoxes.map((n) => n.id) : undefined);
      onStart([{ box: ask, port: "in", lines: "", files: [], count: 1 }], {
        ...asked,
        ...(picks && boxesPicked ? { box_workers: boxWorkers } : {}),
        ...(aiBody(ai) ? { ai: aiBody(ai) } : {}),
      });
      return;
    }
    const base: RunSettings = toSettings(pickOn ? sv : { ...sv, feedOn: false }, newOn, workersList,
      grp && gRow ? { boxes: setIds, label: gRow.label ?? "" } : undefined, canCaps ? scopeBoxes.map((n) => n.id) : undefined);
    onStart(newOn ? current.filter((v) => packetsOf(v) > 0) : [], {
      ...base,
      ...(wantStock ? { take: boxy ? "first" : "all" } : {}),
      ...(waitOn ? { wait: true as const } : {}),
      // top first, as they are worked on
      ...(wantStock && focusing ? { pick: (focusList ?? []).map((x) => x.p.id).filter((id) => focusOn.has(id)) } : {}),
      ...(chosen.length > 1 ? { factories: chosen.filter((n) => n !== flowName) } : {}),
      ...(picks && boxesPicked ? { box_workers: boxWorkers } : {}),
      ...(aiBody(ai) ? { ai: aiBody(ai) } : {}),
    });
  };
  const opt = (v: "stock" | "new" | "wait", title: React.ReactNode, sub: string) => (
    <label className={`rd-opt${srcNow === v ? " on" : ""}`}><input type="radio" checked={srcNow === v} onChange={() => { setSrc(v); setError(null); }} />
      <span>{title} <Tip text={TIPS[v]} />{sub && <div className="hint">{sub}</div>}</span></label>
  );
  const fold = (k: string) => ({ open: !!openSec[k], onToggle: () => setOpenSec((o) => ({ ...o, [k]: !o[k] })) });

  // the one-line "what is set" shown on a folded section's head
  const online = used.filter((w) => w.online).length;
  const machineSide = team && ownRun
    ? (team.worker ? `${team.worker.name} · ${team.worker.online ? "● ออนไลน์" : "○ ปิดอยู่"}` : "ยังไม่ได้ติดตั้งเครื่องรับงาน")
    : `${machines.length === 0 ? "ยังไม่มีเครื่อง" : `ใช้ ${fmt(online)} เครื่อง`}${boxesPicked ? ` · เลือกเครื่องให้ ${fmt(boxesPicked)} กล่อง` : ""}`;
  // the parts set now and then (phase 7 item 241) fold, their head saying what is set; each opens by itself when it
  // has something to fill in or a problem, so nothing needed is ever hidden
  const srcSide = ask ? `🎫 แจกจากรายชื่อของ ${startGate!.label} · ยังว่าง ${fmt(startGate!.n)} ตัว`
    : boxy
    ? (waitOn ? `📡 เฝ้ากล่อง · ของที่คาอยู่ ${fmt(firstReady)} ชิ้น แล้วหยิบงานที่ไหลมา ${pickText}`
      : wantNew ? `ใส่ของใหม่ ${fmt(perSet)} งาน`
      : `${focusing ? "🎯 " : ""}ทำของที่คาอยู่ ${stockDo < waitingN ? `${fmt(stockDo)} จาก ${fmt(waitingN)}` : fmt(waitingN)} ชิ้น`)
    : [useNew && `ใส่ของใหม่ ${fmt(perSet)} งาน`, useStock && `ทำต่อของที่คาอยู่ ${fmt(stockAll)} ชิ้น`].filter(Boolean).join(" + ") || "ยังไม่ได้เลือก";
  const srcMust = !ask && (wantNew || !something) || firstShort > 0 || oldN != null || focusing || (waitOn && !s.feedOn && !anyStop);
  const timesText = waitOn && !loopOn ? "📡 เฝ้าจนหยิบครบหรือถึงเงื่อนไขหยุด" : times === "loop" ? `🔁 ${loopText}`
    : times === "repeat" ? "ส่งของชุดเดิมซ้ำจนถึงเงื่อนไขหยุด" : times === "once" ? "ครั้งเดียว" : "⚠ ทำกี่ครั้ง: เลือกทางเดียว";
  const stopSide = `${timesText}${paceText ? ` · ${paceText}` : ""} · ${moreStops.length ? `หยุดเมื่อ${moreStops.join(" หรือ ")}` : "ไม่มีเงื่อนไขหยุดเพิ่ม"}`
    + (stops.length && s.how === "now" ? " · ถึงเป้าแล้วหยุดทันที" : "");
  const stopMust = stopProblems.length > 0 || !!mayNotStop;
  // a part that opened by itself stays open once what opened it is fixed (it does not fold away under the hand)
  useEffect(() => { if (srcMust) setOpenSec((o) => (o.src ? o : { ...o, src: true })); }, [srcMust]);
  useEffect(() => { if (stopMust) setOpenSec((o) => (o.stop ? o : { ...o, stop: true })); }, [stopMust]);
  // what runs: the picker shows by itself when what is picked will not do
  const whatMust = (many && !setIds.length) || (grp && !gRow) || (scope === "multi" && chosen.length < 2);
  const whatShown = whatOpen || whatMust;
  // 🔁: a stop other than Output counts over all rounds, said next to it
  const allRounds = loopOn ? <span className="rd-per">รวมทุกรอบ</span> : null;
  const timesOpt = (v: "once" | "repeat" | "loop", title: React.ReactNode, sub: string, why: string | null) => {
    const on = times === v, off = !!why && !on;
    return (
      <label className={`rd-opt${on ? " on" : ""}${off ? " dim" : ""}`} title={off ? why! : undefined}>
        <input type="radio" checked={on} disabled={off} onChange={() => change(v === "once" ? { repeat: false, loop: false }
          : v === "repeat" ? { repeat: true, loop: false } : { repeat: false, loop: true })} />
        <span>{title}<div className="hint">{off ? `ใช้ไม่ได้ตอนนี้: ${why}` : sub}</div></span></label>
    );
  };
  // a box's row: each limit on its own, ticked = on (หลักที่ 2: a new one starts at the smaller way, 1)
  const setCap = (id: string, k: keyof BoxLimit, v: number | undefined) => {
    const row: BoxLimit = { ...(s.caps?.[id] ?? {}), [k]: v };
    if (v === undefined) delete row[k];
    const next = { ...(s.caps ?? {}), [id]: row };
    if (!row.at_once && !row.good) delete next[id];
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
      {v != null ? <><NumInput min={1} max={hi} value={v} onChange={(n) => setCap(id, k, n)} /> {unit}</>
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
          {/* what runs, on the head (phase 7 item 241, owner 1 Dec 2026: "กล่องที่ใช้ดูว่ารันแบบกล่องเดียวกรุ๊ปเดียวฉันแทบไม่ได้กด
              … เพราะว่าฉันใช้วิธี ติ๊กที่กล่อง หรือติ๊กที่กรุ๊ปบนผัง · เมนูตรงนี้จะได้ใช้ก็ตอนที่ฉันลืมติ๊ก"): folded when the
              board picked it, open when nothing was picked (maybe forgotten) or what is picked will not do */}
          <div className={`rd-what${whatShown ? " open" : ""}`}>
            <div className="rd-what-head">
              <span>รัน <b>{what}</b></span>
              {!whatMust && <button className="link small" onClick={() => setWhatOpen((o) => !o)}>{whatShown ? "ซ่อน ▴" : "เปลี่ยน ▾"}</button>}
            </div>
            {startGate && !ask && <div className="hint">เริ่มที่ประตู <b>{startGate.label}</b>: งานที่รออยู่ {fmt(startGate.n)} ชิ้นเข้าประตูนี้
              แล้วไปต่อตามทางที่ประตูเลือก{grp || many ? " จนสุดกรุ๊ปนี้" : ""}</div>}
            {ask && <div className="hint">เริ่มที่เกต 🎫 <b>{startGate!.label}</b>: แจกตัวที่ยังว่าง {fmt(startGate!.n)} ตัว งานละ 1 ตัว{grp || many ? " ไปต่อจนสุดกรุ๊ปนี้" : ""}</div>}
            {!ask && onAskGate && askGates.length > 0 && <div className="rd-choice">
              <span className="small">🎫 เริ่มที่เกตที่เก็บรายชื่อไว้ (แจกงานละ 1 ตัว ไม่ซ้ำกัน กี่ session ก็ได้):</span>
              {askGates.map((g) => (
                <button key={g.id} className="link small" disabled={!g.free} onClick={() => onAskGate(g.id)}
                  title={g.free ? `เปิดหน้ารันนี้ใหม่ ตั้งให้เริ่มที่ ${g.label}` : "รายชื่อของเกตนี้ถูกหยิบไปหมดแล้ว · รันกล่องที่ส่งรายชื่อมาให้เกตนี้ก่อน"}>
                  ▶ {g.label} · ว่าง {fmt(g.free)} / {fmt(g.n)}</button>
              ))}
            </div>}
            {whatShown && <div className="rd-in">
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
            </div>}
          </div>

          {/* phase 7 item 241 (owner 1 Dec 2026: "1. ฉันกดดูก่อนว่ารันเครื่องไหน 2. ฉันดูต่อว่าจะรันกี่ session ต้องการกี่ output ·
              ปรกติจะจบแค่ 2 ข้อบน"): what is set every time comes first and open; what is set now and then folds below */}
          <Sec n={1} title="เครื่องที่รัน" side={machineSide}>
            {team && !admin ? (<>
              <div className="hint">รันบนเครื่องของคุณ ใช้โควตา Codex / Claude ของคุณ ผลเก็บที่เครื่องหัวหน้า</div>
              {team.worker ? <div>{team.worker.name} {team.worker.online ? <span className="lv-ok">● ออนไลน์</span>
                : <span className="lv-warning">○ ปิดอยู่ · กดรันแล้วเครื่องรับงานเปิดเอง (ถ้าเบราว์เซอร์ถาม ให้กด "เปิด") · ถ้าไม่ขึ้น: ติดตั้งใหม่ครั้งเดียวที่หน้าแรก หรือเปิดจากไอคอน "เปิดเครื่องรับงาน ANVIL" (Mac ต้องเปิดจากไอคอน)</span>}</div>
                : <div className="lv-warning">ยังไม่ได้ติดตั้งเครื่องรับงาน · งานจะรอจนกว่าเครื่องของคุณต่อเข้ามา (หน้าแรก → ต่อเครื่องหัวหน้า → โหลดตัวติดตั้ง)</div>}
            </>) : (<>
              {admin && <div className="hint">🛡 คุณเป็นแอดมิน · ไม่เลือกเพิ่ม = รันบนเครื่องของคุณ ใช้โควตาของคุณ · กดเลือกเครื่อง Server
                (หรือเครื่องอื่น) = งานไปทำที่เครื่องนั้น ใช้โควตาของเครื่องนั้น · ผลเก็บที่เครื่องหัวหน้าเหมือนเดิม
                {workers === null && " · กำลังโหลดรายชื่อเครื่อง…"}</div>}
              <div className="rd-sub"><b className="small">ใช้เครื่องไหน</b><span className="hint"> {admin ? "กดเพื่อเลือกหรือไม่ใช้เครื่องนั้นในรอบนี้" : "กดเพื่อไม่ใช้เครื่องนั้นในรอบนี้"}</span></div>
              {machines.length === 0 ? <div className="hint">ยังไม่มีเครื่อง งานจะรอในคิวจนกว่าจะมีเครื่องมาหยิบ</div> : (
                <div className="mchips">{machines.filter((w) => w.online).map((w) => (
                  <span key={w.worker_id} className={`mchip${isOn(w.worker_id) ? "" : " off"}`} role="button" tabIndex={0}
                    onClick={() => toggleMachine(w.worker_id)}>
                    <i style={{ background: colorOf(colors, w.worker_id) }} />{team ? nameOf(w) : w.name}{w.paused ? " (พักอยู่)" : ""}
                  </span>
                ))}
                {machines.some((w) => !w.online) && <span className="hint">· ออฟไลน์อยู่ {machines.filter((w) => !w.online).length} เครื่อง</span>}</div>
              )}
              {everyMachine.length > 1 && scopeBoxes.length > 0 && (<>
                <div className="rd-sub"><button className="link small rd-more" onClick={() => setBoxMOpen((o) => !o)}>
                  {boxMOpen ? "▾" : "▸"} ตั้งเครื่องแยกรายกล่อง</button>
                  <span className="hint"> {boxesPicked ? `เลือกแยกไว้ ${fmt(boxesPicked)} กล่อง · ที่เหลือตามเครื่องข้างบน` : "ไม่ได้ตั้ง = ทุกกล่องใช้เครื่องที่เลือกข้างบน"}{boxMOpen ? " · เครื่องของน้องใช้โควตาของน้องคนนั้น" : ""}</span>
                  {boxesPicked > 0 && <button className="link small" onClick={() => setBoxOn({})}>ล้าง</button>}</div>
                {boxMOpen && <div className="rd-boxmachines">
                  {scopeBoxes.map((n) => (
                    <label key={n.id} className="rd-bm small">
                      <span className="rd-bm-name" title={label(n.id)}>{label(n.id)}</span>
                      <select value={boxOn[n.id] ?? ""} onChange={(e) => setBoxOn((b) => ({ ...b, [n.id]: e.target.value }))}>
                        <option value="">ตามข้างบน ({aboveText})</option>
                        {everyMachine.map((w) => (
                          <option key={w.worker_id} value={w.worker_id}>
                            {w.online ? "● " : "○ "}{nameOf(w)}{w.member && w.worker_id !== mine ? " · เครื่องของน้อง" : ""}{w.online ? "" : " (ปิดอยู่)"}
                          </option>
                        ))}
                      </select>
                    </label>
                  ))}
                </div>}
              </>)}
            </>)}
          </Sec>

          <Sec n={2} title="ทำพร้อมกันกี่งาน · ต้องการกี่ชิ้น">
            <div className="rd-line rd-main">
              <span className="rd-cap"><b>Session</b> <Tip text={AT_ONCE_TIP} />
                <NumInput min={1} max={10000} value={s.atOnce} onChange={(n) => change({ atOnce: n })} /> งาน</span>
              <span className="rd-cap"><label><input type="checkbox" checked={s.stOut} onChange={(e) => change({ stOut: e.target.checked })} />
                {" "}<b>Output ครบ</b></label> <Tip text={GOOD_TIP} />
                {s.stOut ? <><NumInput min={1} max={1e9} value={s.nOut} onChange={(n) => change({ nOut: n })} /> ชิ้น</>
                  : <span className="muted">ไม่จำกัด</span>}
                {loopOn && s.stOut && <span className="rd-per">ต่อรอบ</span>}</span>
            </div>
            {sendNote && <div className="hint">{sendNote}</div>}
            {canCaps ? <>
              <div className="rd-sub"><button className="link small rd-more" onClick={() => setCapOpen((o) => !o)}>
                {capOpen ? "▾" : "▸"} ตั้งเพดานแยกรายกล่อง</button>
                <span className="hint"> {capsN ? `ตั้งไว้ ${fmt(capsN)} กล่อง` : "ไม่ได้ตั้ง = ทุกกล่องแบ่ง Session ของทั้งรอบกันใช้"}</span></div>
              {capOpen && <>
                <table className="rd-limits">
                  <thead><tr><th />
                    <th>Session <Tip text={AT_ONCE_TIP} /></th>
                    <th>Output <Tip text={GOOD_TIP} /></th></tr></thead>
                  <tbody>
                    {capRows.map((n) => (
                      <tr key={n.id}><td title={label(n.id)}>{label(n.id)}</td>
                        {capCell(n.id, "at_once", "งาน")}{capCell(n.id, "good", "ชิ้น")}</tr>
                    ))}
                  </tbody>
                </table>
                {capMore.length > 0 && <div className="rd-line">
                  <select value="" onChange={(e) => { const v = e.target.value; if (v) setCapExtra((x) => [...x, v]); }}>
                    <option value="">+ ตั้งเพดานให้กล่อง… ({fmt(capMore.length)} กล่อง)</option>
                    {capMore.map((n) => <option key={n.id} value={n.id}>{label(n.id)}</option>)}
                  </select></div>}
              </>}
            </> : <div className="hint">รันหลายโรงงาน ตั้งเพดานแยกรายกล่องไม่ได้ (ใช้ได้เมื่อรันโรงงานเดียว)</div>}
          </Sec>

          {aiBoxes > 0 && (
            <Sec n={3} title="AI ที่ใช้" side={`กล่อง AI ${fmt(aiBoxes)} กล่อง${ownRun ? ` · โควตา ${ai.provider === "claude" ? "Claude" : "Codex"} ของคุณ` : ""}`}>
              <AiSelects pick={aiPick} claudeLocked={claudeLocked} />
              <div className="hint">{ai.provider === "claude"
                ? <>รอบนี้ทุกกล่อง AI ใช้ <b>Claude Code</b> · งานไปที่เครื่องที่ลง Claude Code และล็อกอินไว้ · ใช้โควตา Claude ของเครื่องนั้น</>
                : ai.provider || ai.model || ai.effort
                ? "รอบนี้ทุกกล่อง AI ใช้ค่านี้"
                : "รอบนี้ทุกกล่อง AI ใช้ Codex · Luna · ลึก"}
                {" "}· เลือกค่าย AI โมเดล และความคิดลึกที่นี่ · กล่องที่ติ๊ก 🔒 ล็อกโมเดลไว้ใช้ของกล่องเอง</div>
              {lockNote}
              {apiNote}
              {ai.provider && !team && !machines.some((w) => w.online && (w.tags ?? []).includes(ai.provider)) && (
                <div className="worker-note warn">ตอนนี้ไม่มีเครื่องที่ลง {ai.provider === "claude" ? "Claude Code" : "Codex"} ออนไลน์อยู่ งานจะรอในคิวจนกว่าจะมี</div>
              )}
            </Sec>
          )}
          {/* a flow whose only AI is 🔌 has no "AI ที่ใช้" part: the note stands on its own */}
          {aiBoxes === 0 && apiNote}

          {/* phase 7 item 241 (owner 1 Dec 2026: "เงื่อนไขการรันแบบ รันตามงานที่ค้าง หรือ โหมดเฝ้ากล่อง นั่นก็ดู แต่ลำดับความสำคัญจะอยู่
              ระดับเดียวกับเงื่อนไขการหยุด"): folded, its head says what is set · open by itself when there is something to put in
              (new pieces), nothing to work on, or a note to read */}
          <Sec n={srcN} title="ของที่จะทำ" side={srcSide} {...(srcMust ? {} : fold("src"))}>
            {ask ? <div className="hint">
              🎫 แต่ละงานของรอบนี้ ขอตัวที่ยังว่างจากรายชื่อที่ <b>{startGate!.label}</b> เก็บไว้ 1 ตัว (ตอนนี้ว่าง {fmt(startGate!.n)} ตัว)
              แล้วไปต่อจนสุดกรุ๊ป · หลาย session ไม่ได้ตัวซ้ำกัน · รายชื่อหมดเมื่อไร รอบหยุดเอง (ไม่ต้องตั้ง Output)
              · ตั้ง Output ได้ถ้าอยากได้แค่ n ชิ้น · พร้อมกัน n = ขอทีละ n ตัว
            </div> : boxy ? <div className="rd-opts">
              {opt("stock", <>ทำต่อของที่คาอยู่ <b>({fmt(firstReady)} ชิ้น)</b></>,
                firstReady ? `ของที่รอ${grp ? "กล่องใน" : ""} ${firstName} อยู่ · งานที่หยุดไว้ · ของที่โรงงานอื่นส่งมา` : `ไม่มีของรออยู่ที่${several ? firstName : "กล่องนี้"}`)}
              {firstShort > 0 && <div className="warn-note">⚠ {fmt(firstShort)} เรื่องยังไม่ครบคู่ที่ประตู AND (จับคู่) · ▶ ไม่รับเรื่องนั้น ทุกชิ้นของเรื่องนั้นยังอยู่ที่เดิม</div>}
              {opt("new", "ใส่ของใหม่", `พิมพ์หรือแนบไฟล์ ส่งเข้า ${several ? setEntries.map(label).join(", ") || firstName : firstName}`)}
              {/* phase 7 item 172 (owner 19 Nov 2026: "pc2 ตั้งให้รันกล่อง 4 5 6 เป็นเวลา 60นาที มันก็จะรัน 4 5 6 "รอ" ได้ คือยังไม่มี
                  งานเข้ามา แต่รันรองาน"): several machines can each wait at their own boxes, or at the same box */}
              {opt("wait", <>📡 เฝ้ากล่อง หยิบงานที่ไหลมา <b>({fmt(firstReady)} ชิ้นรออยู่ตอนนี้)</b></>,
                `ทำของที่คาอยู่ก่อน แล้วเฝ้า${several ? firstName : "กล่องนี้"}ต่อ · งานที่กล่องก่อนหน้าส่งมาระหว่างรัน (จากเครื่องไหนหรือรอบไหนก็ได้) หยิบมาทำเอง จนหยิบครบ หรือถึงเงื่อนไขหยุดในข้อ ${stopN} · หลายเครื่องรอกล่องเดียวกันได้ ช่วยกันหยิบ`)}
            </div> : <div className="rd-opts">
              <label className={`rd-opt${useNew ? " on" : ""}${entries.length ? "" : " dim"}`}>
                <input type="checkbox" checked={useNew} disabled={!entries.length && !useNew} onChange={(e) => { setUseNew(e.target.checked); setError(null); }} />
                <span>ใส่ของใหม่<div className="hint">{entries.length ? `พิมพ์หรือแนบไฟล์ ส่งเข้ากล่องแรก (${entries.map(label).join(", ")})`
                  : "ผังนี้ไม่มีกล่องเริ่มต้น เริ่มจากช่องรับเท่านั้น · ใส่ของที่ช่องรับ (นำเข้าไฟล์ / โฟลเดอร์)"}</div></span></label>
              <label className={`rd-opt${useStock ? " on" : ""}`}><input type="checkbox" checked={useStock} onChange={(e) => { setUseStock(e.target.checked); setError(null); }} />
                <span>ทำต่อของที่คาอยู่ <b>({fmt(stockAll)} ชิ้น)</b>
                  <div className="hint" title="ของที่หยุดไว้กลางทาง · ของที่กล่องทำเสร็จแล้วยังไม่ได้ส่งต่อ · ของที่โรงงานอื่นส่งมาหรือนำเข้าไว้ใน 📥 (เข้าครั้งเดียว ไม่ถูกส่งซ้ำ)">
                    {chosen.length > 1 ? "ในทุกโรงงานที่รัน" : "ในโรงงานนี้"} · เข้าครั้งเดียว ไม่ถูกส่งซ้ำ</div></span></label>
            </div>}
            {oldN != null && <div className="warn-note">แบบการรันนี้บันทึกไว้ว่าใส่ของใหม่ {fmt(oldN)} ชุด · ตอนนี้ไม่มีจำนวนชุดแล้ว
              จึงเปลี่ยนเป็น "ครั้งเดียว" · ถ้าต้องการส่งซ้ำ เลือก "ส่งของชุดเดิมซ้ำ" ในข้อ {stopN} ตั้งเงื่อนไขหยุด แล้วกด "บันทึกทับ"</div>}
            {/* "หยิบ n ชิ้น" (phase 7 item 207, once the "Input" of the whole run): only when no new pieces go in */}
            {pickOn && (waitOn || (boxy ? firstReady : stockAll) > 0) && <div className="rd-line">
              <span className="small">{waitOn ? "หยิบงานที่ไหลมาไม่เกิน" : "หยิบ"}</span>
              {s.feedOn && <span className="rd-cap"><NumInput min={1} max={1000000} value={s.feedN} onChange={(n) => change({ feedN: n })} /> ชิ้น</span>}
              <label className="small"><input type="checkbox" checked={!s.feedOn} onChange={(e) => change({ feedOn: !e.target.checked })} />
                {" "}{waitOn ? "ไม่จำกัด (จนถึงเงื่อนไขหยุด)" : `ทั้งหมด (${fmt(focusing ? focusOn.size : waitingN)} ชิ้น)`}</label>
              {!waitOn && s.feedOn && stockDo < (focusing ? focusOn.size : waitingN) && <span className="hint">ตามลำดับใน ⏳ รอทำ ที่เหลือคาไว้ทำทีหลัง</span>}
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
                  const name = pieceName(p);
                  return (
                    <label key={p.id} className={`rd-focus-row${on ? " on" : ""}`}>
                      <input type="checkbox" checked={on} onChange={(e) => tick(p.id, e.target.checked)} />
                      <span className="stock-pos">{n}</span>
                      {several && <span className="small muted">{label(b)}</span>}
                      {name && <b>{name}</b>}
                      {p.restored && <span className="small badge ok-soft" title="ชิ้นนี้คืนมาจากกล่อง Backup: ไฟล์ชุดเดิมทุกไฟล์">↩ คืนจาก {p.restored.from}</span>}
                      <span className="name">{p.kind === "held" ? "ยังไม่ได้ทำ (หยุดไว้)" : p.from ? `มาจาก ${p.from}` : ""}{file ? ` · ${file}` : ""}</span>
                      {/* trace "": sent by another factory, its story id comes when a run takes it */}
                      <span className="small muted">{[!p.trace && p.sender ? `ส่งมาจาก ${p.sender}` : "",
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
                  <div className="run-port-head"><b>{p.boxLabel}</b> <span className="muted">· ไม่มีขาเข้า ไม่ต้องใส่ของ เริ่มทำงานเอง</span></div>
                  <div className="run-port-row">
                    <span className="small muted">กล่องนี้เป็นสถานีแรก ทำงานได้เลยจาก AGENTS.md / แผงควบคุมของมัน</span>
                    <span className="grow" />
                    <label className="small rd-test">เริ่มกี่ครั้ง
                      <NumInput min={1} max={10000} value={v.count} onChange={(n) => set(key, v, { count: n })} />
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
                    <span className="grow" /><span className="rd-count">{packetsOf(v)} งาน</span></div>
                  <div className="small muted rd-how">พิมพ์สั่งเป็นภาษาธรรมดา · <b>1 บรรทัด = 1 งาน</b> แยกกันทำ · ไฟล์ที่แนบ 1 ไฟล์ = 1 งาน
                    {boxy && <> · ถ้ากล่องก่อนหน้ายังทำอยู่ ให้เลือก "📡 เฝ้ากล่อง" แทน ไม่ต้องใส่อะไร</>}</div>
                  <textarea rows={2} placeholder="เช่น วันนี้ติดตามเฉพาะหุ้นกลุ่มธนาคาร" value={v.lines}
                    onChange={(e) => setContent(key, v, { lines: e.target.value })} />
                  <div className="run-port-row">
                    <label className="file-btn">📎 แนบไฟล์
                      <input type="file" multiple hidden onChange={(e) => { setContent(key, v, { files: [...v.files, ...Array.from(e.target.files ?? [])] }); e.target.value = ""; }} />
                    </label>
                    {v.files.length > 0 && <span className="small rd-files">{v.files.map((f) => f.name).join(", ")} <button className="link" onClick={() => setContent(key, v, { files: [] })}>ล้าง</button></span>}
                  </div>
                  {/* "ส่งซองเปล่า" folded away (owner 28 Nov 2026: "ส่งซองเปล่า 0 นั่นฉันก็ไม่เข้าใจเลยว่ามันคืออะไร"): for tests only */}
                  <details className="rd-testfold">
                    <summary className="small muted">สำหรับทดสอบ</summary>
                    <label className="small rd-test" title={"งานที่ไม่มีไฟล์และไม่มีข้อความ กล่องทำตาม AGENTS.md ของกล่องอย่างเดียว\n"
                      + "ใส่เองเท่านั้น ระบบไม่ใส่ให้ (ใช้ทดสอบท่อ หรือกล่องที่ไม่ต้องรับของ)"}>ส่งงานว่าง (ไม่มีข้อความ ไม่มีไฟล์)
                      <NumInput min={0} max={10000} value={v.count}
                        onChange={(n) => set(key, v, { count: n })} /> งาน
                    </label>
                  </details>
                  {v.count > 0 && <div className="warn-note">⚠ งานว่าง {fmt(v.count)} งาน{repeatOn ? " ทุกครั้งที่ส่ง" : ""}: {p.boxLabel} จะได้งานที่ไม่มีอะไรเลย
                    {aiBoxes > 0 ? " · AI ทำตาม AGENTS.md อย่างเดียวและใช้โควตาทุกงาน" : ""} · ถ้าไม่ได้ตั้งใจ ใส่ 0 (ใน "สำหรับทดสอบ")</div>}
                </div>
              );
            })}
            {/* how many times the new pieces go in is set in "ทำซ้ำและเงื่อนไขหยุด" (phase 7 item 241), said here */}
            {wantNew && ports.length > 0 && <div className="hint">{repeatOn
              ? `ส่งของชุดนี้ซ้ำเรื่อยๆ จนถึงเงื่อนไขหยุด (ตั้งในข้อ ${stopN})` : `ส่งครั้งเดียว · อยากส่งซ้ำ ตั้งในข้อ ${stopN}`}</div>}
          </Sec>

          {/* phase 7 item 241 (owner 1 Dec 2026: "ส่งซ้ำไปเรื่อยๆ จนถึงเป้าหยุด" and "ทำงานไปเรื่อยๆ จนกว่าจะกดหยุดเอง" "แม้มันจะต่างกัน
              แต่มันทำคนเข้าใจผิดได้อยู่นะ … แถมมันอยู่คนละที่ด้วย"): one choice in one place, each named for what repeats (the
              pieces within the run, or the whole run), next to the stops it goes with; a way that cannot be used says why */}
          <Sec n={stopN} title="ทำซ้ำและเงื่อนไขหยุด" side={stopSide} {...(stopMust ? {} : fold("stop"))}>
            <div className="rd-sub first"><b className="small">ทำกี่ครั้ง</b></div>
            {waitOn && !loopOn ? <div className="hint">📡 เฝ้ากล่อง: ทำของที่คาอยู่ แล้วหยิบงานที่ไหลมาเรื่อยๆ จนหยิบครบ (ข้อ {srcN})
              หรือถึงเงื่อนไขหยุดข้างล่าง · ไม่ต้องตั้งทำซ้ำ</div>
            : <div className="rd-opts rd-times">
              {timesOpt("once", "ครั้งเดียว", "ทำของที่ใส่หรือที่คาอยู่จนหมด แล้วจบรอบ", null)}
              {timesOpt("repeat", <>ส่งของชุดเดิมซ้ำ <Tip text={SEND_TIP} /></>, "ในรอบเดียว ส่งของที่ใส่เข้าไปใหม่เรื่อยๆ ทำต่อเนื่องไม่พัก จนถึง Output หรือเงื่อนไขหยุด", repeatWhy)}
              {timesOpt("loop", <>🔁 วนรอบใหม่ <Tip text={LOOP_TIP} /></>, "จบรอบแล้วเริ่มรอบใหม่ด้วยค่าเดิมทุกอย่าง วนไปจนกดหยุด", loopWhy)}
            </div>}
            {times === null && <div className="warn-note">⚠ แบบการรันนี้เปิดทั้ง "ส่งของชุดเดิมซ้ำ" และ "🔁 วนรอบใหม่" ไว้ · เลือกทางเดียว</div>}
            {/* phase 7 item 243: a wait before each next piece, in every way above (it was "พักระหว่างรอบ" of 🔁 only) */}
            <div className="rd-line">
              <label className="small"><input type="checkbox" checked={!!s.paceOn} onChange={(e) => change({ paceOn: e.target.checked })} />
                {" "}⏰ เว้นระยะก่อนส่งชิ้นถัดไป</label> <Tip text={PACE_TIP} />
              {s.paceOn ? <span className="rd-cap"><NumInput min={1} max={1440} value={s.paceMin ?? 7} onChange={(n) => change({ paceMin: n })} /> ถึง
                {" "}<NumInput min={1} max={1440} value={s.paceMax ?? 15} onChange={(n) => change({ paceMax: n })} /> นาที (สุ่ม)</span>
                : <span className="hint">ไม่ติ๊ก = ส่งเข้าเต็ม Session ทันที</span>}
            </div>
            {loopOn && <div className="rd-line">
              <label className="small"><input type="checkbox" checked={!!s.gapOn} onChange={(e) => change({ gapOn: e.target.checked })} />
                {" "}⏰ พักระหว่างรอบ</label> <Tip text={GAP_TIP} />
              {s.gapOn ? <span className="rd-cap"><NumInput min={1} max={1440} value={s.gapMin ?? 7} onChange={(n) => change({ gapMin: n })} /> ถึง
                {" "}<NumInput min={1} max={1440} value={s.gapMax ?? 15} onChange={(n) => change({ gapMax: n })} /> นาที (สุ่ม)</span>
                : <span className="hint">ไม่ติ๊ก = ขึ้นรอบใหม่ทันที</span>}
            </div>}
            <div className="rd-sub"><b className="small">หยุดเมื่อ</b><span className="hint">{" "}อันไหนถึงก่อน หยุดอันนั้น · นอกจาก Output ในข้อ 2
              · กดหยุดเองได้เสมอ</span></div>
            <div className="rd-stops">
              <label><input type="checkbox" checked={s.stTok} onChange={(e) => change({ stTok: e.target.checked })} /> ใช้ token ครบ</label>
              <span><NumInput min={1} max={1e13} step={1000} value={s.nTok} onChange={(n) => change({ nTok: n })} /> token{allRounds}</span>
              <label><input type="checkbox" checked={s.stTime} onChange={(e) => change({ stTime: e.target.checked })} /> เวลาผ่านไป</label>
              <span><NumInput min={1} max={1e6} value={s.nTime} onChange={(n) => change({ nTime: n })} /> นาที{allRounds}</span>
              {/* phase 7 item 233 (owner 30 Nov 2026: ""หยุดรันเมื่อมีงานพัง" ใส่จำนวน เช่น พัง 10 จะหยุดรัน แต่ถ้าไม่ใส่ จำนวนดีฟอลคือ 1"
                  → "ติ๊กก่อนจึงหยุด"): off unless ticked; ticked, it starts at 1 */}
              <label><input type="checkbox" checked={!!s.stFail} onChange={(e) => change({ stFail: e.target.checked })} /> งานพังครบ
                {" "}<Tip text={FAIL_TIP} /></label>
              <span><NumInput min={1} max={1e6} value={s.nFail ?? 1} onChange={(n) => change({ nFail: n })} /> งาน{allRounds}</span>
              {/* phase 7 item 239: pieces into one 📥 store of the flow; ticked with none picked yet, the first one is */}
              <label className={stores.length ? "" : "dim"} title={stores.length ? undefined : "ผังนี้ไม่มี 📥 กล่องเก็บของ"}>
                <input type="checkbox" checked={!!s.stStore} disabled={!stores.length}
                  onChange={(e) => change({ stStore: e.target.checked, ...(e.target.checked && !storeOn && stores.length ? { storeGate: stores[0].id } : {}) })} />
                {" "}มีของเข้า <Tip text={STORE_TIP} /></label>
              <span>{stores.length > 0 ? <select value={storeOn ? s.storeGate : ""} disabled={!s.stStore}
                  onChange={(e) => change({ storeGate: e.target.value })}>
                  {!storeOn && <option value="">เลือกกล่องเก็บของ</option>}
                  {stores.map((n) => <option key={n.id} value={n.id}>{label(n.id)}</option>)}
                </select> : <span className="muted">ผังนี้ไม่มี 📥 กล่องเก็บของ</span>}
                {stores.length > 0 && <>{" "}ครบ <NumInput min={1} max={1e6} value={s.nStore ?? 1} onChange={(n) => change({ nStore: n })} /> ชิ้น{allRounds}</>}</span>
            </div>
            {mayNotStop && <div className="hint lv-warning">⚠ {mayNotStop}</div>}
            <div className="rd-line"><span className="small">ถึงเป้าแล้ว</span>
              <label className="small"><input type="radio" checked={s.how === "finish"} onChange={() => change({ how: "finish" })} /> ทำงานที่ค้างให้จบ แล้วหยุด</label>
              <label className="small"><input type="radio" checked={s.how === "now"} onChange={() => change({ how: "now" })} /> หยุดทันที <span className="muted">(งานที่ค้างเสีย token เปล่า)</span></label>
            </div>
            <div className="hint">ของที่ยังไม่ได้ทำตอนหยุด หรือที่มาถึงกล่องที่เต็มเพดานแล้ว ไม่หาย คาไว้ที่กล่อง ทำต่อได้ทีหลัง</div>
          </Sec>
        </div>

        <footer className="rd-foot">
          <div className={`rd-summary${problems.length ? " bad" : ""}`}>{problems.length ? <>⚠ {problems.join(" · ")}</> : summary}</div>
          {offPicked.length > 0 && picks && <div className="worker-note warn">
            เครื่องที่เลือกให้ {offPicked.map((n) => label(n.id)).join(", ")} ปิดอยู่ · งานของกล่องนั้นจะรอจนกว่าเครื่องนั้นเปิด</div>}
          {slots === 0 && !ownRun && <div className="worker-note warn">ยังไม่มีเครื่องที่เลือกออนไลน์ งานจะรอในคิว
            {!team && !workers?.local.running && <button className="link" onClick={onStartLocalWorker}>เปิด Worker บนเครื่องนี้</button>}</div>}
          {error && <div className="form-error">{error}</div>}
          {failed && !busy && <div className="form-error">⚠ {failed}</div>}
          <div className="row-btns end">
            <button onClick={onClose}>ยกเลิก</button>
            <button className="primary" disabled={busy || problems.length > 0} onClick={submit}>
              {busy ? "กำลังเริ่ม…" : waitOn ? `▶ เริ่มเฝ้ากล่อง · ทีละ ${fmt(s.atOnce)}` : !newOn && !wantStock ? "▶ รัน"
                : !newOn ? `▶ ทำของที่คา ${fmt(stockDo)} ชิ้น · ทีละ ${fmt(s.atOnce)}`
                : repeatOn ? `▶ รันส่งซ้ำ · ทีละ ${fmt(s.atOnce)}` : `▶ รัน ${fmt(perSet)} งาน · ทีละ ${fmt(s.atOnce)}`}</button>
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
