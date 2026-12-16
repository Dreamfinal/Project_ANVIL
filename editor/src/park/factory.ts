/** Inside one factory: the board as a hall one can walk in. Every box is a station with its Agents, every gate a machine
 *  of its own, every pipe a belt. What moves is what the Server says is in hand (SceneLive); nothing is made up but the
 *  number of boxes riding on a belt. */
import * as THREE from "three";
import { sitting, type SceneLive, type StockBox } from "../api";
import { colorOf } from "../machines";
import { Belts } from "./belts";
import { Ways } from "./flowing";
import { BALL, Batch, CUBE, DRUM, Moving, ROUND, Sign, daylight, type Rect } from "./parts";
import type { Floor, Spot } from "./plan";
import { Crew, type Robot } from "./robots";
import type { Place } from "./world";

const WALL = 7.5, MARGIN = 8, PER_ROW = 6, ROWS = 3, PILE = 12;
/** seconds the way of a finished piece goes on running after it */
const AFTER = 16;
const ZONES = ["#cfe0ef", "#d6ead7", "#f1e3c8", "#ecd5d3", "#ddd6ec", "#cfe7e5", "#f0dbc3", "#dbe3c6"];
const DARK = "#3c474f";
/** gates that keep pieces: a rack, with a box for each piece kept (up to a full rack) */
const KEEPS = new Set(["store", "backup"]);
const AI = new Set(["agent", "agent-python", "llm-cli"]);

export type StationInfo = { id: string; label: string; detail: string; kind: string; doing: number; ready: number; kept: number; open?: boolean;
  /** 📦 counts are known (asked less often than the jobs) */ counted: boolean;
  agent: string | null; qc: boolean; group: string;
  sessions: { machine: string; color: string; s: number; model?: string; effort?: string; last?: string }[] };

type Station = Spot & { sign: Sign; group: string; info: StationInfo; high: number };

const KIND: Record<string, string> = { agent: "Agent", "agent-python": "Agent + Python", "llm-cli": "Agent", python: "Python", script: "Python", passthrough: "ส่งผ่าน",
  or: "OR", and: "AND", xor: "XOR", timeout: "จับเวลา", buffer: "พักของ", filter: "IF", switch: "แยกทาง", valve: "วาล์ว", clock: "นาฬิกา", delay: "หน่วงเวลา", not: "NOT",
  send: "ส่งไปโรงงานอื่น", receive: "รับจากโรงงานอื่น", memory: "ถังจำ", claim: "จองคิว", store: "กล่องเก็บของ", backup: "กล่อง Backup", paste: "แปะข้อความ" };

export class Factory implements Place {
  readonly scene = new THREE.Scene();
  readonly spawn: { x: number; z: number; yaw: number };
  readonly solid: Rect[] = [];
  readonly edge: Rect;
  readonly door: Rect;
  readonly zones: Rect[] = [];
  readonly stations: Station[];
  /** one walks here as someone a third taller, with a longer step: the hall is that much smaller, and nothing in it is
   *  left out or drawn coarser */
  readonly big = 1.35;
  private ways: Ways; private seen = new Set<string>(); private went = new Map<string, number>();
  private belts: Belts; private crew: Crew; private lamps: Moving; private piles: Moving; private presses: Moving; private bars: Moving;
  private live: SceneLive | null = null;
  private stock: Record<string, StockBox> | null = null;
  private valves: Record<string, boolean> = {};
  private born = new Map<string, number>();
  private now = 0;
  private boards: Sign[] = [];
  private tall = false;

  get name() { return this.floor.name; }

  constructor(private floor: Floor, private colors: Record<string, string>) {
    const { w, d } = floor, W = w / 2 + MARGIN, D = d / 2 + MARGIN;
    this.edge = { x: 0, z: 0, w: W * 2 - 1.2, d: D * 2 - 1.2 };
    daylight(this.scene, "#cfe3f2", 520);
    const s = this.scene;
    const cubes = new Batch(CUBE), flat = new Batch(CUBE, { shadow: false }), round = new Batch(ROUND), drums = new Batch(DRUM), glow = new Batch(CUBE, { glow: true }), balls = new Batch(BALL);

    // ---- the hall: floor, walls with a row of windows, columns, beams overhead (no roof: the sun comes in)
    flat.add(0, -0.4, 0, W * 2 + 60, 0.3, D * 2 + 60, "#9db48a");
    flat.add(0, -0.1, 0, W * 2, 0.1, D * 2, "#c9ccca");
    const grid = new THREE.GridHelper(Math.max(W, D) * 2, Math.round(Math.max(W, D) / 3), "#b6bbb9", "#bdc1bf");
    grid.position.y = 0.005; (grid.material as THREE.Material).transparent = true; (grid.material as THREE.Material).opacity = 0.55;
    grid.scale.set((W * 2) / (Math.max(W, D) * 2), 1, (D * 2) / (Math.max(W, D) * 2));
    s.add(grid);
    const wall = (x: number, z: number, ww: number, dd: number) => {
      const along = ww > dd, l = along ? ww : dd;
      cubes.add(x, 0, z, ww, 2.2, dd, "#e8e4da");
      cubes.add(x, WALL - 1.4, z, ww, 1.4, dd, "#2f6f8f");
      const n = Math.max(2, Math.round(l / 9));
      for (let i = 0; i <= n; i++) { const o = -l / 2 + (l * i) / n; cubes.add(along ? x + o : x, 0, along ? z : z + o, 0.7, WALL + 0.3, 0.7, "#56636b"); }
    };
    wall(0, -D, W * 2, 0.5); wall(0, D, W * 2, 0.5); wall(W, 0, 0.5, D * 2);
    const gap = 9, half = (D * 2 - gap) / 2; // the way out: the middle of the west wall
    wall(-W, -(gap / 2 + half / 2), 0.5, half); wall(-W, gap / 2 + half / 2, 0.5, half);
    cubes.add(-W, 5.4, 0, 0.9, 1.5, gap + 1, "#2f6f8f");
    glow.add(-W - 0.4, 0, 0, 0.1, 5.4, gap - 1, "#eaf6ff");
    this.door = { x: -W, z: 0, w: 1.6, d: gap - 1 };
    const out = new Sign(7, { bg: "#173f53", ink: "#ffffff", size: 54, sub: "#a8e0ff" }, true);
    out.set("🚪 ออกไปนิคม", "เดินเข้าประตูนี้"); out.at.position.set(-W + 0.6, 6.1, 0); out.at.rotation.y = Math.PI / 2; s.add(out.at);
    this.spawn = { x: -W + 6, z: 0, yaw: -Math.PI / 2 };

    // ---- the groups: painted floors with their name on a tall board
    const name = new Map(floor.spots.map((x) => [x.id, x.label]));
    floor.spots.filter((x) => x.kind === "group").forEach((g, i) => {
      const y = 0.01 + g.depth * 0.02, c = new THREE.Color(ZONES[i % ZONES.length]);
      flat.add(g.x, y - 0.02, g.z, g.w, 0.03, g.d, "#f3c74b");
      flat.add(g.x, y - 0.015, g.z, g.w - 0.5, 0.032, g.d - 0.5, c);
      this.zones.push({ x: g.x, z: g.z, w: g.w, d: g.d });
      const top = 5.2 - Math.min(g.depth, 2) * 0.9, sx = g.x - g.w / 2 + 0.6, sz = g.z - g.d / 2 + 0.2;
      drums.add(sx, 0, sz, 0.22, top, 0.22, DARK);
      const sign = new Sign(Math.min(11, Math.max(6, g.w * 0.45)), { bg: "#ffffffee", ink: "#1d2a33", size: 46, wide: 640, edge: "#f3c74b" });
      sign.set(g.label); sign.at.position.set(sx, top, sz); s.add(sign.at); this.boards.push(sign);
    });

    // ---- the stations
    const parts = { cubes, flat, round, drums, glow, balls };
    this.stations = floor.spots.filter((x) => x.kind !== "group").map((x) => {
      const gtype = x.gate?.type ?? "", kind = x.kind === "box" ? x.work?.type ?? "passthrough" : gtype;
      const high = x.kind === "box" ? this.station(x, parts) : this.gate(x, gtype, parts);
      const sign = new Sign(x.kind === "box" ? 4.6 : 3.4, { bg: x.kind === "box" ? "#14212bee" : "#f7f4ecee", ink: x.kind === "box" ? "#ffffff" : "#26343d", size: 42 });
      sign.at.position.set(x.x, high + 0.25, x.z - (x.kind === "box" ? x.d * 0.2 : 0));
      s.add(sign.at);
      const up = x.node.parentId ? name.get(x.node.parentId) ?? "" : "";
      return { ...x, sign, group: up, high, info: { id: x.id, label: x.label, detail: x.detail, kind: KIND[kind] ?? kind, doing: 0, ready: 0, kept: 0, counted: false,
        agent: x.work?.agent ?? null, qc: x.work?.role === "qc", group: up, sessions: [] } };
    });
    for (const b of [cubes, flat, round, drums, glow, balls]) b.into(s);

    const valves = new Map(this.stations.filter((x) => x.gate?.type === "valve").map((x) => [x.id, x]));
    this.ways = new Ways(floor.nodes, floor.edges, (id) => { const v = valves.get(id); return !!v && !this.open(v); });
    this.belts = new Belts(floor.paths, (id) => this.ways.onward(id), s);
    this.crew = new Crew(this.stations.length * 2 + 400, s);
    this.lamps = new Moving(BALL, this.stations.length, s, true);
    this.piles = new Moving(ROUND, this.stations.length * 36, s);
    this.presses = new Moving(CUBE, this.stations.length, s);
    this.bars = new Moving(CUBE, this.stations.length * 2, s);
    this.paint();
  }

  // ---------------------------------------------------------------- what a station is built of

  private station(x: Spot, p: Record<"cubes" | "flat" | "round" | "drums" | "glow", Batch>): number {
    const ai = AI.has(x.work?.type ?? ""), qc = x.work?.role === "qc";
    const tone = ai ? (qc ? "#e08a3c" : "#2f8fb0") : "#7a62c4";
    p.round.add(x.x, 0, x.z, x.w, 0.22, x.d, "#eef1f1");
    p.cubes.add(x.x, 0.2, x.z - x.d / 2 + 0.18, x.w - 0.6, 0.1, 0.16, tone);
    if (ai) {
      // a long desk with a screen for each of the front row; the Agents stand behind it and face the aisle
      const z = this.deskZ(x), w = x.w - 1.6;
      p.round.add(x.x, 0.78, z, w, 0.1, 0.8, "#d9c3a0");
      for (const s of [-1, 1]) p.cubes.add(x.x + s * (w / 2 - 0.2), 0.2, z, 0.14, 0.6, 0.6, DARK);
      for (let i = 0; i < PER_ROW; i++) {
        const sx = x.x + (i - (PER_ROW - 1) / 2) * (w / PER_ROW);
        p.cubes.add(sx, 0.88, z + 0.12, 0.56, 0.36, 0.04, DARK, 0, 0.18);
        p.cubes.add(sx, 0.88, z - 0.14, 0.5, 0.03, 0.22, "#58646c");
      }
    } else {
      // a machine: Python works with no Agent in it
      const w = Math.min(x.w - 2, 4), z = x.z - x.d * 0.12;
      p.round.add(x.x, 0.2, z, w, 1.5, 1.7, tone);
      p.cubes.add(x.x, 0.75, z + 0.83, w * 0.6, 0.6, 0.08, "#1b262d");
      for (const s of [-1, 1]) p.cubes.add(x.x + s * w * 0.34, 1.6, z, 0.24, 1.5, 0.24, DARK);
      p.cubes.add(x.x, 3, z, w * 0.82, 0.28, 0.6, DARK);
    }
    p.drums.add(x.x + x.w / 2 - 0.4, 0.2, x.z - x.d / 2 + 0.4, 0.09, 2.1, 0.09, DARK);
    this.solid.push({ x: x.x, z: x.z - x.d * 0.12, w: x.w - 1.4, d: Math.max(1.2, x.d * 0.6) });
    return ai ? 2.7 : 3.5;
  }
  private deskZ(x: Spot) { return x.z + Math.min(0.35, x.d * 0.1); }

  private gate(x: Spot, type: string, p: Record<"cubes" | "flat" | "round" | "drums" | "glow" | "balls", Batch>): number {
    const { x: cx, z: cz, w, d } = x, color = x.gate?.color;
    p.round.add(cx, 0, cz, w, 0.16, d, "#e3e6e5");
    const wall = (h: number, ww = w * 0.7, dd = Math.min(d * 0.6, 1.6)) => this.solid.push({ x: cx, z: cz, w: ww, d: dd * (h > 0 ? 1 : 0) });
    if (type === "valve") {
      for (const s of [-1, 1]) p.drums.add(cx + s * w * 0.36, 0.1, cz, 0.28, 1.7, 0.28, DARK);
      return 2.1; // the bar itself moves: paint()
    }
    if (KEEPS.has(type) && x.gate?.mode !== "cabinet") {
      const c = color ?? (type === "backup" ? "#6c7f92" : "#c0713a");
      for (const sx of [-1, 1]) for (const sz of [-1, 1]) p.cubes.add(cx + sx * (w / 2 - 0.35), 0.1, cz + sz * 0.5, 0.12, 2.7, 0.12, c);
      for (const y of [0.35, 1.2, 2.05]) p.cubes.add(cx, y, cz, w - 0.6, 0.08, 1.1, c);
      wall(1, w - 0.4, 1.3);
      return 2.9;
    }
    if (type === "store") { // 🗂 ตู้เอกสาร
      for (let i = 0; i < 3; i++) {
        const sx = cx + (i - 1) * 1.2;
        p.round.add(sx, 0.1, cz, 1.1, 2.2, 1, color ?? "#5f7f8c");
        for (let k = 0; k < 4; k++) { p.cubes.add(sx, 0.24 + k * 0.51, cz + 0.5, 0.94, 0.44, 0.05, "#dfe7ea"); p.cubes.add(sx, 0.44 + k * 0.51, cz + 0.55, 0.3, 0.06, 0.05, DARK); }
      }
      wall(1, 3.7, 1.2);
      return 2.5;
    }
    if (type === "memory") {
      p.drums.add(cx, 0.1, cz, 2.1, 2.3, 2.1, "#3f8f9b"); p.balls.add(cx, 1.9, cz, 2.1, 1, 2.1, "#3f8f9b");
      for (const y of [0.7, 1.5]) p.drums.add(cx, y, cz, 2.2, 0.14, 2.2, "#d7e9ea");
      wall(1, 2, 2);
      return 3.1;
    }
    if (type === "send" || type === "receive") {
      const s = type === "send" ? 1 : -1, c = type === "send" ? "#c9563f" : "#3f7fc9";
      p.round.add(cx + s * 0.4, 0.7, cz, w * 0.62, 1.9, 1.9, "#f2f2ee"); p.cubes.add(cx + s * 0.4, 1.3, cz, w * 0.63, 0.4, 1.93, c);
      p.round.add(cx + s * (w * 0.31 + 0.95), 0.45, cz, 1, 1.5, 1.7, c); p.cubes.add(cx + s * (w * 0.31 + 1.3), 1.15, cz, 0.36, 0.55, 1.4, "#1b262d");
      for (const ox of [-0.8, 0.5, w * 0.31 + 0.9]) for (const oz of [-0.85, 0.85]) p.drums.add(cx + s * ox, 0.12, cz + oz, 0.7, 0.24, 0.7, "#20282d", 0, Math.PI / 2);
      wall(1, w * 0.9, 1.9);
      return 2.8;
    }
    if (type === "clock") {
      p.drums.add(cx, 0.1, cz, 0.24, 2.3, 0.24, DARK); p.drums.add(cx, 2.2, cz, 1.3, 0.2, 1.3, "#ffffff", 0, Math.PI / 2);
      p.cubes.add(cx, 2.3, cz + 0.13, 0.07, 0.42, 0.03, DARK); p.cubes.add(cx + 0.14, 2.28, cz + 0.13, 0.32, 0.06, 0.03, "#c9563f");
      return 3.1;
    }
    if (type === "claim") {
      p.round.add(cx, 0.1, cz, 1.7, 1.2, 1.1, "#e6b33d"); p.cubes.add(cx, 1.3, cz - 0.3, 1.5, 0.9, 0.16, "#1b262d"); p.glow.add(cx, 1.5, cz - 0.2, 1.1, 0.5, 0.04, "#ffd76a");
      wall(1, 1.8, 1.3);
      return 2.5;
    }
    if (type === "paste") {
      p.round.add(cx, 0.1, cz, 2.2, 0.8, 1.1, "#d9c3a0"); p.cubes.add(cx, 0.92, cz, 0.8, 0.04, 0.62, "#ffffff", 0.2); p.cubes.add(cx, 0.95, cz - 0.28, 0.26, 0.06, 0.1, DARK, 0.2);
      wall(1, 2.2, 1.2);
      return 1.6;
    }
    // what decides or joins: a low cabinet with a lit diamond on it
    p.round.add(cx, 0.1, cz, Math.min(w * 0.5, 1.9), 0.9, Math.min(d * 0.6, 1.4), "#5b6a73");
    p.glow.add(cx, 1.15, cz, 0.46, 0.46, 0.12, type === "filter" || type === "switch" ? "#ffb74a" : "#7cc7ff", 0, 0, Math.PI / 4);
    wall(1, Math.min(w * 0.5, 1.9), 1.2);
    return 1.9;
  }

  // ---------------------------------------------------------------- what the Server said

  setLive(live: SceneLive) {
    for (const r of live.recent) {
      if (this.seen.has(r.id)) continue;
      this.seen.add(r.id);
      if (!r.ports?.length) continue;
      for (const id of this.ways.gone(r.box, r.ports)) this.went.set(id, this.now + AFTER);
      if (this.live) this.belts.send(this.ways.out(r.box, r.ports)); // the ones there when one walks in were on their way already
    }
    this.live = live; this.paint();
  }
  setStock(stock: Record<string, StockBox>) { this.stock = stock; this.paint(); }
  setValves(v: Record<string, boolean>) { this.valves = v; this.paint(); }
  setColors(c: Record<string, string>) { this.colors = c; this.paint(); }

  private open(v: { id: string; gate?: Spot["gate"] }) { return this.valves[v.id] ?? v.gate?.open ?? true; }

  private paint() {
    const { live, stock } = this, robots: Robot[] = [];
    this.lamps.start(); this.piles.start(); this.bars.start();
    for (const st of this.stations) {
      const at = live?.boxes[st.id] ?? { ready: 0, doing: 0 }, i = st.info, held = stock?.[st.id];
      i.doing = at.doing; i.ready = at.ready; i.counted = !!stock;
      i.kept = sitting(held);
      i.open = st.gate?.type === "valve" ? this.open(st) : undefined;
      i.sessions = (live?.claimed[st.id] ?? []).map((j) => ({ machine: live?.workers[j.w] ?? j.w, color: colorOf(this.colors, j.w), s: j.s, model: j.p?.model, effort: j.p?.effort, last: j.p?.last }));
      if (st.kind === "box") {
        const lamp = i.doing ? "#37e08a" : i.ready ? "#ffbe3d" : "#7d8a91";
        this.lamps.one(st.x + st.w / 2 - 0.4, 2.4, st.z - st.d / 2 + 0.4, 0.36, 0.36, 0.36, lamp);
        if (AI.has(st.work?.type ?? "")) robots.push(...this.agents(st, i));
        this.pile(st.x - st.w / 2 + 0.75, st.z + st.d / 2 - 0.65, Math.min(PILE, i.ready), 0.4, 0.22);
        st.sign.set(st.label, i.doing ? `● กำลังทำ ${i.doing}${i.ready ? ` · รอ ${i.ready}` : ""}` : i.ready ? `รอเครื่องรับ ${i.ready}` : i.kept ? `มีของ ${i.kept}` : "",
          i.doing ? "#5df2a5" : i.ready ? "#ffcf66" : "#a9b8c0");
      } else {
        const t = st.gate?.type ?? "";
        if (t === "valve") {
          // open = the bar stands up · shut = across the way, red
          if (i.open) this.bars.one(st.x + st.w * 0.36, 1.85, st.z, 0.16, st.w * 0.66, 0.16, "#37c27c", 0, 0, -0.14);
          else this.bars.one(st.x, 1.15, st.z, st.w * 0.82, 0.26, 0.18, "#d9463a");
          st.sign.set(st.label, i.open ? "เปิดอยู่" : "ปิดอยู่", i.open ? "#1c8a55" : "#c23b30");
        } else {
          if (KEEPS.has(t) && st.gate?.mode !== "cabinet") this.rack(st, Math.min(24, i.kept));
          st.sign.set(st.label, i.kept ? `${i.kept.toLocaleString()} ชิ้น` : "", "#8a4b16");
        }
      }
    }
    this.lamps.end(); this.piles.end(); this.bars.end();
    this.crew.set(robots);
    const on = this.ways.toward(live?.boxes ?? {});
    for (const [id, until] of this.went) if (until > this.now) on.add(id); else this.went.delete(id);
    this.belts.run(on);
  }

  /** one Agent lives at each station; while it works there is one for every job in hand, as many as fit */
  private agents(st: Station, i: StationInfo): Robot[] {
    const n = Math.min(PER_ROW * ROWS, Math.max(1, i.doing)), step = (st.w - 1.6) / PER_ROW, z = this.deskZ(st) - 0.75;
    return Array.from({ length: n }, (_, k) => {
      const row = Math.floor(k / PER_ROW), inRow = Math.min(PER_ROW, n - row * PER_ROW), key = `${st.id}:${k}`;
      if (!this.born.has(key)) this.born.set(key, this.live ? this.now : -9);
      return { key, x: st.x + ((k % PER_ROW) - (inRow - 1) / 2) * step, z: z - row * 0.85, y: 0.22 + row * 0.12, on: k < i.doing,
        shell: i.qc ? "#f0a35a" : "#e9eef0", light: i.sessions[k]?.color ?? "#37e08a", born: this.born.get(key)! };
    });
  }
  private pile(x: number, z: number, n: number, size: number, y0: number) {
    for (let k = 0; k < n; k++) this.piles.one(x + (k % 2) * (size + 0.03), y0 + size / 2 + Math.floor(k / 4) * (size + 0.01), z - (Math.floor(k / 2) % 2) * (size + 0.03), size, size, size, k % 3 ? "#d9a566" : "#c98f52");
  }
  private rack(st: Station, n: number) {
    const per = 8, step = (st.w - 1.1) / per;
    for (let k = 0; k < n; k++) this.piles.one(st.x + ((k % per) - (per - 1) / 2) * step, 0.43 + Math.floor(k / per) * 0.85 + 0.25, st.z, step * 0.84, 0.5, 0.7, (k * 7) % 5 ? "#d9a566" : "#b97f45");
  }

  tick(t: number, dt: number, cam: THREE.Camera, high: boolean) {
    this.now = t;
    this.belts.tick(t, dt);
    this.crew.tick(t);
    // the press of a Python machine goes up and down while it works
    this.presses.start();
    for (const st of this.stations) if (st.kind === "box" && !AI.has(st.work?.type ?? ""))
      this.presses.one(st.x, 2.25 + (st.info.doing ? Math.abs(Math.sin(t * 3 + st.x)) * 0.55 : 0.55), st.z - st.d * 0.12, Math.min(st.w - 2, 4) * 0.5, 0.5, 1, st.info.doing ? "#ffcf33" : "#9aa5ab");
    this.presses.end();
    if (high !== this.tall) { this.tall = high; this.boards.forEach((b) => b.grow(high ? 2.1 : 1)); this.stations.forEach((x) => x.sign.grow(high ? 1.8 : 1)); }
    const far = high ? 150 : 62;
    for (const st of this.stations) st.sign.at.visible = Math.hypot(cam.position.x - st.x, cam.position.z - st.z) < (st.kind === "box" ? far : far * 0.6);
  }

  /** the station in front of the one walking: near, and the closest to the middle of the view */
  facing(x: number, z: number, yaw: number, high: boolean): StationInfo | null {
    let best: Station | null = null, score = high ? 40 : 11;
    for (const st of this.stations) {
      const dx = st.x - x, dz = st.z - z, far = Math.hypot(dx, dz), off = far < 1 ? 1 : (dx * -Math.sin(yaw) + dz * -Math.cos(yaw)) / far;
      if (off < 0.6) continue;
      const s = far * (2.2 - off);
      if (s < score) { score = s; best = st; }
    }
    return best?.info ?? null;
  }
  /** a place to stand with the station in front, looking at its Agents' faces */
  before(id: string) {
    const st = this.stations.find((x) => x.id === id);
    if (!st) return null;
    const free = (z: number) => !this.solid.some((r) => Math.abs(r.x - st.x) < r.w / 2 + 0.8 && Math.abs(r.z - z) < r.d / 2 + 0.8);
    const away = [4.2, 3.4, 2.6, 1.8].find((a) => free(st.z + st.d / 2 + a)) ?? 1.8; // the next row may stand close behind
    return { x: st.x, z: st.z + st.d / 2 + away, yaw: 0, pitch: -0.12 };
  }
  working(): StationInfo[] { return this.stations.map((x) => x.info).filter((i) => i.doing || i.ready).sort((a, b) => b.doing - a.doing || b.ready - a.ready); }
}
