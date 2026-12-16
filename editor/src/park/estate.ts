/** The estate outside: one building per factory, side by side in the order the work goes, along a road in a loop. A
 *  factory at work has lit windows, smoke and trucks on the road to the one it sends to. */
import * as THREE from "three";
import { BALL, Batch, CONE, CUBE, DRUM, Moving, ROUND, Sign, daylight, type Rect } from "./parts";
import type { Place } from "./world";

export type Building = { name: string; sends: string[]; off: boolean; doing: number; ready: number; known: boolean };
type House = { b: Building; x: number; z: number; w: number; d: number; h: number; face: 1 | -1; sign: Sign; tint: string };

const TINTS = ["#2f7f9f", "#4f9b62", "#d08a35", "#b9534a", "#7a62c4", "#2f9b93", "#a0682f", "#5c79c9"];
const STEP = 62, ROAD = 11, YARD = 17; // the road's width, and from its middle to a door

/** the houses in the order the work goes: from the one nobody sends to, along what each sends to */
export function inOrder(names: string[], sends: (n: string) => string[]): string[] {
  const left = [...names].sort((a, b) => a.localeCompare(b, "th")), out: string[] = [];
  const got = new Set(names.flatMap((n) => sends(n).filter((t) => t !== n)));
  const walk = (n: string) => { const i = left.indexOf(n); if (i < 0) return; left.splice(i, 1); out.push(n); sends(n).forEach(walk); };
  [...left].filter((n) => !got.has(n)).forEach(walk);
  while (left.length) walk(left[0]); // a ring: it has no first one
  return out;
}

export class EstateYard implements Place {
  readonly scene = new THREE.Scene();
  readonly solid: Rect[] = [];
  readonly edge: Rect;
  readonly zones: Rect[] = [];
  spawn: { x: number; z: number; yaw: number };
  readonly houses: House[];
  private smoke: Moving; private glass: Moving; private trucks: Moving; private cabs: Moving; private wheels: Moving;
  private far: number;

  constructor(title: string, list: Building[], cameFrom: string | null) {
    const per = Math.ceil(list.length / 2), long = per * STEP;
    this.far = long / 2 + 22;
    this.edge = { x: 0, z: 0, w: this.far * 2 + 26, d: 150 };
    daylight(this.scene, "#bfe0f5", 460);
    const s = this.scene, cubes = new Batch(CUBE), flat = new Batch(CUBE, { shadow: false }), round = new Batch(ROUND), drums = new Batch(DRUM), balls = new Batch(BALL), cones = new Batch(CONE), glow = new Batch(CUBE, { glow: true });

    // ---- ground and roads: a wide road through the middle, the houses on both sides
    flat.add(0, -0.5, 0, 900, 0.4, 900, "#8fb377");
    flat.add(0, -0.1, 0, this.far * 2 + 34, 0.1, 132, "#a9c48f");
    flat.add(0, -0.02, 0, this.far * 2 + 34, 0.06, ROAD + 5, "#cfcfc8");
    flat.add(0, 0, 0, this.far * 2 + 34, 0.07, ROAD, "#4a5257");
    for (let x = -this.far - 12; x < this.far + 14; x += 6) flat.add(x, 0.03, 0, 2.8, 0.06, 0.24, "#f2e6b0");

    this.houses = list.map((b, i) => {
      // out along the north side, back along the south: the next factory is always next door or across the road
      const north = i < per, col = north ? i : per * 2 - 1 - i, x = (col - (per - 1) / 2) * STEP;
      const w = 40, d = 30, h = 12 + (i % 3), face = north ? 1 : -1, z = -face * (YARD + ROAD / 2 + d / 2), tint = TINTS[i % TINTS.length];
      const front = z + face * d / 2, at = (o: number) => front + face * o;
      flat.add(x, 0.005, front + face * (YARD / 2), 13, 0.05, YARD + 1, "#bfc1bb");
      cubes.add(x, 0, z, w, h, d, "#ece7dc");
      cubes.add(x, 0, z, w + 0.5, 1.3, d + 0.5, "#8d979c");
      cubes.add(x, h - 1.8, z, w + 0.4, 1.8, d + 0.4, tint);
      for (let k = 0; k < 5; k++) { // saw-tooth roof
        const rx = x - w / 2 + (w / 5) * (k + 0.5);
        cubes.add(rx, h - 1.1, z, 0.5, 3.6, d, "#dfe5e6", 0, 0, 0); cubes.add(rx + w / 10 - 0.4, h - 0.4, z, w / 5 + 1, 0.4, d, tint, 0, 0, -0.42);
      }
      for (const o of [-0.34, -0.2]) drums.add(x + w * o, h, z - face * d * 0.28, 2, 9, 2, "#c9c2b5"), drums.add(x + w * o, h + 7.6, z - face * d * 0.28, 2.1, 0.8, 2.1, "#b9534a");
      // the door one walks into, and a dock beside it
      cubes.add(x, 0, at(0.15), 10, 7, 0.6, "#4d5a62"); glow.add(x, 0, at(0.5), 8, 6, 0.1, "#1d3542"); glow.add(x, 0.05, at(1.4), 8, 0.06, 2, "#f3c74b");
      for (const o of [-15, 14]) { cubes.add(x + o, 0, at(0.3), 6, 4.6, 0.5, "#69767d"); for (let k = 0; k < 5; k++) cubes.add(x + o, 0.5 + k * 0.8, at(0.6), 5.2, 0.5, 0.1, "#9aa6ac"); }
      // the number big on the wall
      const no = new Sign(7, { bg: "#00000000", ink: tint, size: 300, wide: 512 }, true);
      no.set(String(i + 1)); no.at.position.set(x + face * 14.5, h - 5, at(0.3)); no.at.rotation.y = face > 0 ? 0 : Math.PI; s.add(no.at);
      const sign = new Sign(15, { bg: "#14212b", ink: "#ffffff", size: 50, wide: 720, edge: tint }, true);
      sign.at.position.set(x - face * 2, h + 0.7, at(0.9)); sign.at.rotation.y = face > 0 ? 0 : Math.PI; s.add(sign.at);
      // solid but for the doorway
      const side = (w - 8) / 2;
      this.solid.push({ x: x - 4 - side / 2, z, w: side + 1, d: d + 1.4 }, { x: x + 4 + side / 2, z, w: side + 1, d: d + 1.4 }, { x, z: z - face * 3, w: 8, d: d - 4 });
      this.zones.push({ x, z, w, d });
      for (const o of [-23, 23]) for (const k of [2, 9]) this.tree(x + o, at(k), drums, balls, cones, (i + k) % 3 === 0);
      for (const o of [-8, 8]) { drums.add(x + o, 0, at(YARD - 1), 0.22, 5.4, 0.22, "#56636b"); balls.add(x + o, 5.2, at(YARD - 1), 0.8, 0.8, 0.8, "#fff4cf"); }
      return { b, x, z, w, d, h, face: face as 1 | -1, sign, tint };
    });

    // ---- the gate of the estate, a fence round it, hills far off
    const gx = -this.far - 8;
    for (const o of [-1, 1]) cubes.add(gx, 0, o * (ROAD / 2 + 2.5), 2, 9, 2, "#2f5d73");
    cubes.add(gx, 8.4, 0, 1.4, 2.4, ROAD + 8, "#2f5d73");
    for (const o of [1, -1]) {
      const board = new Sign(14, { bg: "#2f5d73", ink: "#ffffff", size: 64, wide: 900, lines: 1 }, true);
      board.set(title); board.at.position.set(gx + o * 0.8, 9.6, 0); board.at.rotation.y = (o * Math.PI) / 2; s.add(board.at);
    }
    for (const o of [-1, 1]) for (let x = -this.far - 12; x <= this.far + 12; x += 5) { cubes.add(x, 0, o * 74, 0.2, 2, 0.2, "#7d898f"); cubes.add(x + 2.5, 1.5, o * 74, 5, 0.12, 0.1, "#9aa6ac"); cubes.add(x + 2.5, 0.7, o * 74, 5, 0.12, 0.1, "#9aa6ac"); }
    for (let i = 0; i < 26; i++) { const a = (i / 26) * Math.PI * 2, r = 250 + (i * 37) % 60; balls.add(Math.cos(a) * r, -26, Math.sin(a) * r, 120, 46 + (i * 13) % 24, 90, i % 2 ? "#86ab74" : "#7ba06c"); }
    for (let i = 0; i < 46; i++) { const x = -this.far - 10 + ((i * 53) % (this.far * 2 + 20)); this.tree(x, (i % 2 ? 1 : -1) * (80 + (i * 17) % 34), drums, balls, cones, i % 3 === 0); }
    for (const b of [cubes, flat, round, drums, balls, cones, glow]) b.into(s);

    this.smoke = new Moving(BALL, list.length * 24, s); this.smoke.mesh.castShadow = false;
    this.glass = new Moving(CUBE, list.length * 16, s, true);
    this.trucks = new Moving(ROUND, 80, s); this.cabs = new Moving(ROUND, 40, s); this.wheels = new Moving(DRUM, 160, s);
    const from = this.houses.find((x) => x.b.name === cameFrom);
    this.spawn = from ? { x: from.x, z: from.z + from.face * (from.d / 2 + 6), yaw: from.face > 0 ? Math.PI : 0 } : { x: -this.far - 2, z: 2, yaw: -Math.PI / 2 };
    this.paint();
  }

  private tree(x: number, z: number, drums: Batch, balls: Batch, cones: Batch, pine: boolean) {
    const s = 0.8 + ((Math.abs(x * 7 + z * 3) % 10) / 10) * 0.7;
    drums.add(x, 0, z, 0.5 * s, 2 * s, 0.5 * s, "#8a6a4a");
    if (pine) { cones.add(x, 1.4 * s, z, 3.6 * s, 3.6 * s, 3.6 * s, "#4f8a56"); cones.add(x, 3.3 * s, z, 2.7 * s, 3 * s, 2.7 * s, "#5a9a61"); }
    else { balls.add(x, 1.5 * s, z, 3.4 * s, 3.2 * s, 3.4 * s, "#67a55a"); balls.add(x + 0.8 * s, 2.7 * s, z + 0.5 * s, 2.3 * s, 2.2 * s, 2.3 * s, "#74b266"); }
  }

  set(name: string, live: { doing: number; ready: number }) {
    const h = this.houses.find((x) => x.b.name === name);
    if (h) { Object.assign(h.b, live, { known: true }); this.paint(); }
  }

  private paint() {
    this.glass.start();
    for (const { b, x, z, w, d, h, face, sign } of this.houses) {
      sign.set(b.name, b.off ? "⏸ ปิดใช้งานอยู่" : !b.known ? "กำลังดูงาน…" : b.doing ? `● Agent ทำงานอยู่ ${b.doing}${b.ready ? ` · รอ ${b.ready}` : ""}` : b.ready ? `รอเครื่องรับงาน ${b.ready}` : "ว่าง ไม่มีงานวิ่ง",
        b.off ? "#ff9c8f" : b.doing ? "#5df2a5" : b.ready ? "#ffcf66" : "#a9b8c0");
      const lit = b.off ? "#39444b" : b.doing ? "#ffe9a0" : "#8fb4c6";
      for (let k = 0; k < 8; k++) { const o = (k - 3.5) * (w / 8.6); if (Math.abs(o) > 5.5) this.glass.one(x + o, h - 3.6, z + face * (d / 2 + 0.1), 3, 1.9, 0.16, lit); }
    }
    this.glass.end();
  }

  tick(t: number) {
    this.smoke.start();
    for (const { b, x, z, w, d, h, face } of this.houses) if (b.doing) for (const [j, o] of [-0.34, -0.2].entries()) for (let k = 0; k < 10; k++) {
      const a = (t * 0.16 + k / 10 + j * 0.05) % 1, r = (1.2 + a * 5) * Math.min(1, (1 - a) * 3);
      this.smoke.one(x + w * o + a * a * 13 + Math.sin(k * 3 + t) * 0.4, h + 9 + a * 17, z - face * d * 0.28 + Math.sin(k * 5) * a * 2, r, r * 0.9, r, "#f4f6f6");
    }
    this.smoke.end();

    // the trucks: from a door to the door of the factory it sends to, while the one that sends is at work
    this.trucks.start(); this.cabs.start(); this.wheels.start();
    for (const a of this.houses) for (const to of a.b.sends) {
      const b = this.houses.find((h) => h.b.name === to);
      if (!b || b === a) continue;
      const door = (h: House, side: number): [number, number] => [h.x + side * 10.5, h.z + h.face * (h.d / 2 + 5)];
      const [p, q] = [door(a, 1), door(b, -1)], lane = (q[0] >= p[0] ? 1 : -1) * 2.6;
      const way: [number, number][] = [p, [p[0], lane], [q[0], lane], q];
      const cum = [0]; way.forEach((c, i) => { if (i) cum.push(cum[i - 1] + Math.hypot(c[0] - way[i - 1][0], c[1] - way[i - 1][1])); });
      const all = cum[3], n = a.b.doing ? 2 : 0;
      for (let k = 0; k < n; k++) {
        const s = (t * 8 + (k * all) / n) % all; let i = 1; while (i < 3 && cum[i] < s) i++;
        const f = (s - cum[i - 1]) / (cum[i] - cum[i - 1] || 1), u = way[i - 1], v = way[i];
        this.truck(u[0] + (v[0] - u[0]) * f, u[1] + (v[1] - u[1]) * f, Math.atan2(v[0] - u[0], v[1] - u[1]), a.tint);
      }
      if (!n) this.truck(p[0], p[1], a.face > 0 ? 0 : Math.PI, a.tint); // parked at its door
    }
    this.trucks.end(); this.cabs.end(); this.wheels.end();
  }
  private truck(x: number, z: number, r: number, tint: string) {
    const at = (fwd: number, side: number): [number, number] => [x + Math.sin(r) * fwd + Math.cos(r) * side, z + Math.cos(r) * fwd - Math.sin(r) * side];
    let [a, b] = at(-0.7, 0); this.trucks.one(a, 1.95, b, 2.2, 2.3, 4.6, "#f4f3ee", r); this.trucks.one(a, 1.7, b, 2.24, 0.5, 4.64, tint, r);
    [a, b] = at(2.5, 0); this.cabs.one(a, 1.45, b, 2.1, 1.8, 1.6, tint, r);
    for (const f of [-2.2, -0.2, 2.4]) for (const s of [-1, 1]) { const [p, q] = at(f, s); this.wheels.one(p, 0.48, q, 0.85, 0.3, 0.85, "#20282d", r, 0, Math.PI / 2); }
  }

  /** the factory whose doorway one stands in */
  doorway(x: number, z: number): string | null {
    const h = this.houses.find((b) => Math.abs(x - b.x) < 3.9 && (z - (b.z + b.face * b.d / 2)) * b.face < 0.9 && Math.abs(z - b.z) < b.d / 2 + 1);
    return h?.b.name ?? null;
  }
  front(name: string) { const h = this.houses.find((b) => b.b.name === name); return h ? { x: h.x, z: h.z + h.face * (h.d / 2 + 15.5), yaw: h.face > 0 ? 0 : Math.PI, pitch: 0.24 } : null; }
}
