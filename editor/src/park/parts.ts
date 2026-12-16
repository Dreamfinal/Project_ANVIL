/** Small building pieces of the 3D estate. Hundreds of plain blocks are drawn as one InstancedMesh each (Batch), so a
 *  factory of 60 stations is a few dozen draws, not thousands. */
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

export const CUBE = new THREE.BoxGeometry(1, 1, 1);
export const ROUND = new RoundedBoxGeometry(1, 1, 1, 2, 0.14);
export const DRUM = new THREE.CylinderGeometry(0.5, 0.5, 1, 18);
export const BALL = new THREE.SphereGeometry(0.5, 14, 10);
export const CONE = new THREE.ConeGeometry(0.5, 1, 10);
/** shared by every place: kept when a place is taken down */
const SHARED = new Set<THREE.BufferGeometry>([CUBE, ROUND, DRUM, BALL, CONE]);

/** a rectangle on the floor: centre and full size */
export type Rect = { x: number; z: number; w: number; d: number };
const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), e3 = new THREE.Euler(), p3 = new THREE.Vector3(), s3 = new THREE.Vector3();
export function put(mesh: THREE.InstancedMesh, i: number, x: number, y: number, z: number, w: number, h: number, d: number, ry = 0, rx = 0, rz = 0) {
  mesh.setMatrixAt(i, m4.compose(p3.set(x, y, z), q4.setFromEuler(e3.set(rx, ry, rz, "YXZ")), s3.set(w, h, d)));
}

/** blocks of one shape that never move. y = the underside of the block */
export class Batch {
  private list: { at: number[]; color: THREE.Color }[] = [];
  constructor(private shape: THREE.BufferGeometry, private look: { glow?: boolean; shadow?: boolean } = {}) {}
  add(x: number, y: number, z: number, w: number, h: number, d: number, color: THREE.ColorRepresentation, ry = 0, rx = 0, rz = 0) {
    this.list.push({ at: [x, y + h / 2, z, w, h, d, ry, rx, rz], color: new THREE.Color(color) });
    return this;
  }
  into(to: THREE.Object3D) {
    if (!this.list.length) return;
    const mesh = new THREE.InstancedMesh(this.shape, this.look.glow ? new THREE.MeshBasicMaterial() : new THREE.MeshLambertMaterial(), this.list.length);
    this.list.forEach(({ at, color }, i) => { put(mesh, i, ...(at as [number, number, number, number, number, number, number, number, number])); mesh.setColorAt(i, color); });
    mesh.castShadow = !this.look.glow && this.look.shadow !== false;
    mesh.receiveShadow = !this.look.glow;
    to.add(mesh);
  }
}

/** blocks of one shape whose number, places and colours change: start(), one(…) each, end() */
export class Moving {
  readonly mesh: THREE.InstancedMesh;
  private n = 0;
  private c = new THREE.Color();
  constructor(shape: THREE.BufferGeometry, private max: number, to: THREE.Object3D, glow = false) {
    this.mesh = new THREE.InstancedMesh(shape, glow ? new THREE.MeshBasicMaterial() : new THREE.MeshLambertMaterial(), Math.max(1, max));
    this.mesh.frustumCulled = false; // its blocks move: the bounds worked out once would hide them
    this.mesh.castShadow = !glow;
    this.mesh.setColorAt(0, this.c); // makes the colour list, so the material is built with it
    this.mesh.count = 0;
    to.add(this.mesh);
  }
  start() { this.n = 0; }
  one(x: number, y: number, z: number, w: number, h: number, d: number, color: THREE.ColorRepresentation, ry = 0, rx = 0, rz = 0) {
    if (this.n >= this.max) return;
    put(this.mesh, this.n, x, y, z, w, h, d, ry, rx, rz);
    this.mesh.setColorAt(this.n++, this.c.set(color));
  }
  end() {
    this.mesh.count = this.n;
    this.mesh.instanceMatrix.needsUpdate = true;
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
  }
}

const FONT = '"Noto Sans Thai", "Leelawadee UI", "Sukhumvit Set", "Segoe UI", system-ui, sans-serif';
/** Thai has no spaces between words: cut where the browser says a word ends, so no vowel is left without its letter */
const words = (s: string): string[] => {
  const Seg = (Intl as unknown as { Segmenter?: new (l: string, o: { granularity: "word" }) => { segment: (s: string) => Iterable<{ segment: string }> } }).Segmenter;
  return Seg ? [...new Seg("th", { granularity: "word" }).segment(s)].map((x) => x.segment) : s.split(/( )/);
};
function wrap(g: CanvasRenderingContext2D, text: string, width: number, most: number): string[] {
  const lines: string[] = [""];
  for (const w of words(text)) {
    const at = lines.length - 1;
    if (g.measureText(lines[at] + w).width <= width || !lines[at]) lines[at] += w;
    else if (lines.length < most) lines.push(w.trimStart());
    else { lines[at] = `${lines[at].trimEnd()}…`; break; }
  }
  return lines.map((l) => l.trim());
}

export type SignLook = { bg: string; ink: string; sub?: string; size?: number; wide?: number; lines?: number; edge?: string };
/** A name board: a picture of text that always faces the one walking (board = false: hangs where it is put). It is
 *  painted again only when its words change. */
export class Sign {
  readonly at: THREE.Object3D;
  private canvas = document.createElement("canvas");
  private tex = new THREE.CanvasTexture(this.canvas);
  private shown = "";
  private grown = 1;
  private size: [number, number] = [1, 1];
  constructor(private metres: number, private look: SignLook, flat = false) {
    this.tex.colorSpace = THREE.SRGBColorSpace;
    this.tex.anisotropy = 4;
    this.at = flat ? new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: this.tex, transparent: true }))
      : new THREE.Sprite(new THREE.SpriteMaterial({ map: this.tex, transparent: true, depthWrite: false }));
    if (!flat) (this.at as THREE.Sprite).center.set(0.5, 0);
  }
  set(title: string, sub = "", tint = this.look.sub ?? "#5c6b73") {
    const key = `${title}\n${sub}\n${tint}`;
    if (key === this.shown) return;
    this.shown = key;
    const size = this.look.size ?? 44, pad = 22, wide = this.look.wide ?? 512;
    const g = this.canvas.getContext("2d")!;
    g.font = `600 ${size}px ${FONT}`;
    const lines = wrap(g, title, wide - pad * 2, this.look.lines ?? 2);
    const row = size * 1.32, subSize = Math.round(size * 0.72);
    const high = Math.ceil(pad * 1.5 + lines.length * row + (sub ? subSize * 1.5 : 0));
    if (this.canvas.width !== wide || this.canvas.height !== high) { this.canvas.width = wide; this.canvas.height = high; this.tex.dispose(); }
    g.clearRect(0, 0, wide, high);
    g.fillStyle = this.look.bg;
    g.beginPath(); g.roundRect(3, 3, wide - 6, high - 6, 20); g.fill();
    if (this.look.edge) { g.strokeStyle = this.look.edge; g.lineWidth = 6; g.stroke(); }
    g.textAlign = "center"; g.textBaseline = "middle";
    g.fillStyle = this.look.ink; g.font = `600 ${size}px ${FONT}`;
    lines.forEach((l, i) => g.fillText(l, wide / 2, pad * 0.75 + row * (i + 0.5)));
    if (sub) { g.fillStyle = tint; g.font = `600 ${subSize}px ${FONT}`; g.fillText(sub, wide / 2, pad * 0.75 + lines.length * row + subSize * 0.7, wide - pad * 2); }
    this.tex.needsUpdate = true;
    this.size = [this.metres, (this.metres * high) / wide];
    this.grow(this.grown);
  }
  /** bigger, to be read from far above */
  grow(k: number) { this.grown = k; this.at.scale.set(this.size[0] * k, this.size[1] * k, 1); }
}

/** give back what the card holds for a place that is left */
export function takeDown(root: THREE.Object3D) {
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (m.geometry && !SHARED.has(m.geometry) && !(o instanceof THREE.Sprite)) m.geometry.dispose();
    for (const mat of m.material ? (Array.isArray(m.material) ? m.material : [m.material]) : []) {
      (mat as THREE.MeshBasicMaterial).map?.dispose();
      mat.dispose();
    }
    if (o instanceof THREE.InstancedMesh) o.dispose();
  });
  root.clear();
}

/** the sky, the sun and the soft light from above; the sun's shadow follows the one walking (world.ts) */
export function daylight(scene: THREE.Scene, sky: string, far: number) {
  scene.background = new THREE.Color(sky);
  scene.fog = new THREE.Fog(sky, far * 0.45, far);
  scene.add(new THREE.HemisphereLight("#f3f8ff", "#8d8a7c", 2.1));
  const sun = new THREE.DirectionalLight("#fff3dc", 2.4);
  sun.name = "sun";
  sun.shadow.mapSize.set(2048, 2048);
  const c = sun.shadow.camera;
  c.left = c.bottom = -48; c.right = c.top = 48; c.near = 1; c.far = 160;
  sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.04;
  scene.add(sun, sun.target);
}
