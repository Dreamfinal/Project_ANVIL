/** The conveyor belts: one per pipe of the flow, along the very way the board draws it. Which of them run is told from
 *  outside (flowing.ts); how many boxes ride on one is only a picture. A gold box is real: a job that finished a moment
 *  ago, going the way it left by until it comes to a station or a store. */
import * as THREE from "three";
import type { Path } from "./plan";
import { Batch, CUBE, Moving, ROUND } from "./parts";

const WIDE = 0.62, SPEED = 1.7, GAP = 4.6, GOLD_SPEED = 5;
const MOST = 1400;
/** a belt that runs lies over the still ones that share its way for a stretch */
const LIFT = 0.17;

type Belt = Path & { cum: number[]; long: number; y: number; top: THREE.Mesh; on: boolean };

function rubber(on: boolean) {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d")!;
  g.fillStyle = on ? "#2f3b43" : "#4b5358"; g.fillRect(0, 0, 64, 64);
  g.strokeStyle = on ? "#58d6a0" : "#646d72"; g.lineWidth = on ? 9 : 6; g.lineJoin = "round";
  g.beginPath(); g.moveTo(20, 10); g.lineTo(42, 32); g.lineTo(20, 54); g.stroke();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4;
  return t;
}

/** the rubber of a belt: one ribbon with square corners, its picture laid along its length */
function ribbon(pts: [number, number][], cum: number[], y: number) {
  const pos: number[] = [], uv: number[] = [], idx: number[] = [], normal: number[] = [];
  const dir = (i: number) => { const a = pts[i], b = pts[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
  pts.forEach((p, i) => {
    const a = dir(Math.max(0, i - 1)), b = dir(Math.min(pts.length - 2, i));
    const nx = -(a[1] + b[1]), nz = a[0] + b[0], l = Math.hypot(nx, nz) || 1;
    const stretch = Math.min(1.6, 1 / Math.max(0.3, (nx / l) * -a[1] + (nz / l) * a[0])) * (WIDE / 2); // reach into the corner
    for (const s of [-1, 1]) {
      pos.push(p[0] + (nx / l) * stretch * s, y, p[1] + (nz / l) * stretch * s);
      uv.push(cum[i] / 0.8, s < 0 ? 0 : 1); normal.push(0, 1, 0);
    }
    if (i) { const k = i * 2; idx.push(k - 2, k - 1, k, k, k - 1, k + 1); }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

export class Belts {
  private all = new Map<string, Belt>();
  private still = new THREE.MeshLambertMaterial({ map: rubber(false), side: THREE.DoubleSide });
  private runs = new THREE.MeshLambertMaterial({ map: rubber(true), side: THREE.DoubleSide });
  private cargo: Moving; private gold: Moving;
  private golds: { belt: Belt; s: number; hops: number }[] = [];

  constructor(paths: Path[], private onward: (id: string) => string[], to: THREE.Object3D) {
    const frame = new Batch(CUBE, { shadow: false });
    paths.forEach((p, i) => {
      const cum = [0];
      p.pts.forEach((a, k) => { if (k) cum.push(cum[k - 1] + Math.hypot(a[0] - p.pts[k - 1][0], a[1] - p.pts[k - 1][1])); });
      const y = 0.36 + (i % 9) * 0.02; // two belts that cross are not at the very same height (no flicker)
      const top = new THREE.Mesh(ribbon(p.pts, cum, y), this.still);
      top.receiveShadow = true;
      to.add(top);
      for (let k = 1; k < p.pts.length; k++) {
        const [a, b] = [p.pts[k - 1], p.pts[k]], flat = Math.abs(b[0] - a[0]) > Math.abs(b[1] - a[1]), l = cum[k] - cum[k - 1];
        frame.add((a[0] + b[0]) / 2, 0.1, (a[1] + b[1]) / 2, flat ? l + 0.2 : WIDE + 0.18, y - 0.13, flat ? WIDE + 0.18 : l + 0.2, "#8a949a");
      }
      this.all.set(p.id, { ...p, cum, long: cum[cum.length - 1], y, top, on: false });
    });
    frame.into(to);
    this.cargo = new Moving(ROUND, MOST, to);
    this.gold = new Moving(ROUND, 200, to, true);
  }

  run(on: Set<string>) {
    for (const b of this.all.values()) { b.on = on.has(b.id); b.top.material = b.on ? this.runs : this.still; b.top.position.y = b.on ? LIFT : 0; }
  }

  /** a piece sets out along each of these */
  send(ids: string[], hops = 0, to = this.golds) { for (const id of ids) { const belt = this.all.get(id); if (belt) to.push({ belt, s: 0, hops }); } }

  private at(b: Belt, s: number): [number, number, number] {
    let k = 1;
    while (k < b.cum.length - 1 && b.cum[k] < s) k++;
    const f = (s - b.cum[k - 1]) / (b.cum[k] - b.cum[k - 1] || 1), [p, n] = [b.pts[k - 1], b.pts[k]];
    return [p[0] + (n[0] - p[0]) * f, p[1] + (n[1] - p[1]) * f, Math.atan2(n[0] - p[0], n[1] - p[1])];
  }

  tick(t: number, dt: number) {
    this.runs.map!.offset.x = -((t * SPEED) / 0.8) % 1;
    this.cargo.start();
    for (const b of this.all.values()) {
      if (!b.on) continue;
      const n = Math.max(1, Math.floor(b.long / GAP)), gap = b.long / n;
      for (let i = 0; i < n; i++) {
        const [x, z, r] = this.at(b, (t * SPEED + i * gap) % b.long);
        this.cargo.one(x, b.y + LIFT + 0.19, z, 0.44, 0.38, 0.44, i % 3 ? "#d9a566" : "#c98f52", r);
      }
    }
    this.cargo.end();
    this.gold.start();
    const onward: typeof this.golds = [];
    this.golds = this.golds.filter((g) => {
      g.s += dt * GOLD_SPEED;
      if (g.s < g.belt.long) { const [x, z, r] = this.at(g.belt, g.s); this.gold.one(x, g.belt.y + LIFT + 0.26, z, 0.6, 0.52, 0.6, "#ffcf33", r); return true; }
      if (g.hops < 12) this.send(this.onward(g.belt.id), g.hops + 1, onward); // a ring of gates ends
      return false;
    }).concat(onward);
    this.gold.end();
  }
}
