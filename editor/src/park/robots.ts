/** The Agents at their stations. One robot is nine blocks; all the robots of a place are nine draws in all. The ones at
 *  work type, nod and blink; the ones with nothing to do sleep with their heads down and are not moved at all. */
import * as THREE from "three";
import { BALL, DRUM, Moving, ROUND } from "./parts";

export type Robot = { key: string; x: number; z: number; y: number; on: boolean;
  /** its shell (Work / QC) · the colour of the machine whose job it does */
  shell: string; light: string; born: number };

const SLEEP = "#59636b";
const turn = new THREE.Matrix4(), v = new THREE.Vector3();

export class Crew {
  private list: Robot[] = [];
  private body: Moving; private head: Moving; private visor: Moving; private eye: Moving; private arm: Moving; private foot: Moving; private bulb: Moving;
  private still = -1;
  constructor(max: number, to: THREE.Object3D) {
    this.body = new Moving(ROUND, max * 2, to); this.head = new Moving(ROUND, max, to); this.visor = new Moving(ROUND, max, to);
    this.eye = new Moving(BALL, max * 2, to, true); this.arm = new Moving(ROUND, max * 2, to); this.foot = new Moving(DRUM, max, to);
    this.bulb = new Moving(BALL, max * 2, to, true);
  }
  set(list: Robot[]) { this.list = list; this.still = -1; }

  tick(t: number) {
    const moving = this.list.some((r) => r.on || t - r.born < 1);
    if (!moving && this.still === this.list.length) return; // everyone asleep: as drawn last
    this.still = moving ? -1 : this.list.length;
    const parts = [this.body, this.head, this.visor, this.eye, this.arm, this.foot, this.bulb];
    parts.forEach((p) => p.start());
    this.list.forEach((r, i) => {
      const s = Math.min(1, 0.35 + (t - r.born) * 1.6); // a new one pops up
      const beat = t * 9 + i * 1.7;
      const bob = r.on ? Math.sin(t * 3 + i) * 0.025 : 0;
      const lean = r.on ? 0.1 : 0.2, nod = r.on ? 0.12 + Math.sin(t * 1.3 + i * 2) * 0.1 : 0.5;
      const look = r.on ? Math.sin(t * 0.7 + i * 3) * 0.22 : 0;
      const y = r.y + bob, light = r.on ? r.light : SLEEP, shell = r.shell;
      this.foot.one(r.x, r.y + 0.12 * s, r.z, 0.5 * s, 0.24 * s, 0.5 * s, "#39434b");
      this.body.one(r.x, y + 0.36 * s, r.z, 0.2 * s, 0.3 * s, 0.2 * s, "#6d7880");
      this.body.one(r.x, y + 0.76 * s, r.z, 0.6 * s, 0.56 * s, 0.4 * s, shell, 0, lean);
      this.bulb.one(r.x, y + 0.84 * s, r.z + 0.22 * s, 0.13 * s, 0.13 * s, 0.06 * s, light);
      // the head turns about the neck: face, eyes and bulb go with it
      turn.makeRotationFromEuler(new THREE.Euler(nod, look, 0, "YXZ"));
      const on = (x: number, yy: number, z: number) => v.set(x, yy, z).multiplyScalar(s).applyMatrix4(turn).add(new THREE.Vector3(r.x, y + 1.08 * s, r.z + 0.05));
      let p = on(0, 0.22, 0);
      this.head.one(p.x, p.y, p.z, 0.58 * s, 0.44 * s, 0.46 * s, shell, look, nod);
      p = on(0, 0.22, 0.22);
      this.visor.one(p.x, p.y, p.z, 0.46 * s, 0.24 * s, 0.06 * s, "#141d24", look, nod);
      const blink = !r.on ? 0.14 : (t * 0.45 + i * 0.37) % 1 < 0.04 ? 0.15 : 1;
      for (const side of [-1, 1]) {
        p = on(side * 0.11, 0.23, 0.255);
        this.eye.one(p.x, p.y, p.z, 0.09 * s, 0.11 * s * blink, 0.03, r.on ? "#8ff4ff" : "#4b6570", look, nod);
        const reach = r.on ? -1.25 + Math.sin(beat + (side > 0 ? Math.PI : 0)) * 0.16 : -0.1;
        // an arm hangs from the shoulder: its middle is half its length down the way it points
        const half = 0.24 * s;
        this.arm.one(r.x + side * 0.38 * s, y + 0.96 * s - Math.cos(reach) * half, r.z - Math.sin(reach) * half, 0.13 * s, 0.5 * s, 0.13 * s, shell, 0, reach);
      }
      p = on(0, 0.52, 0);
      this.bulb.one(p.x, p.y, p.z, 0.12 * s, 0.12 * s, 0.12 * s, light);
    });
    parts.forEach((p) => p.end());
  }
}
