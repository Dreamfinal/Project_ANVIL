/** The eye and the feet: one renderer, one camera, WASD and the mouse. A Place (the yard, a factory) says what there is;
 *  the world walks in it. */
import * as THREE from "three";
import { takeDown, type Rect } from "./parts";

export interface Place {
  scene: THREE.Scene;
  spawn: { x: number; z: number; yaw: number };
  solid: Rect[];
  /** how far one may walk */
  edge: Rect;
  zones: Rect[];
  /** how big the one walking is here (1 = a person): the eye's height and the step */
  big?: number;
  tick(t: number, dt: number, cam: THREE.Camera, high: boolean): void;
}

/** px between two looks at the mouse: more than a hand moves it in one frame */
const JUMP = 260;
const EYE = 1.75, WALK = 8, RUN = 22, BODY = 0.45;
const inside = (r: Rect, x: number, z: number, pad: number) => Math.abs(x - r.x) < r.w / 2 + pad && Math.abs(z - r.z) < r.d / 2 + pad;
/** the keys are told by their place on the keyboard (event.code): W is W with the Thai keyboard on too */
const KEYS = new Set(["KeyW", "KeyA", "KeyS", "KeyD", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "ShiftLeft", "ShiftRight", "Space"]);

export class World {
  readonly camera = new THREE.PerspectiveCamera(68, 1, 0.2, 900);
  private gl: THREE.WebGLRenderer;
  private place: Place | null = null;
  private down = new Set<string>();
  private x = 0; private z = 0; private y = 0; private vy = 0; private vx = 0; private vz = 0;
  private yaw = 0; private pitch = 0;
  private high = 0; // 0 = on foot … 1 = from above
  private wantHigh = false;
  private frame = 0; private last = 0; private clock = 0;
  private drag: { id: number; x: number; y: number } | null = null;
  private off: (() => void)[] = [];
  private slow = 0; private level = 0; private ratio: number;
  /** milliseconds a frame takes to draw here, smoothed */
  cost = 0;
  /** every frame, after the walk */
  onStep: ((x: number, z: number) => void) | null = null;

  constructor(private box: HTMLElement) {
    this.gl = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    this.ratio = Math.min(window.devicePixelRatio || 1, 2);
    const dbg = this.gl.getContext().getExtension("WEBGL_debug_renderer_info");
    const card = dbg ? String(this.gl.getContext().getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : "";
    if (/swiftshader|basic render|llvmpipe|software/i.test(card)) this.level = 2; // no graphics card: start light
    this.gl.shadowMap.type = THREE.PCFShadowMap;
    this.gl.toneMapping = THREE.ACESFilmicToneMapping;
    this.gl.toneMappingExposure = 1.05;
    this.quality();
    const c = this.gl.domElement;
    c.className = "park-canvas"; c.tabIndex = 0;
    box.appendChild(c);
    const on = <K extends keyof WindowEventMap>(el: Window | HTMLElement | Document, what: K | string, f: (e: never) => void, o?: AddEventListenerOptions) => {
      el.addEventListener(what, f as EventListener, o); this.off.push(() => el.removeEventListener(what, f as EventListener, o));
    };
    on(window, "keydown", (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || (e.target as HTMLElement)?.tagName === "INPUT") return;
      if (KEYS.has(e.code)) { this.down.add(e.code); e.preventDefault(); }
      if (e.code === "KeyV" && !e.repeat) this.wantHigh = !this.wantHigh;
    });
    on(window, "keyup", (e: KeyboardEvent) => this.down.delete(e.code));
    on(window, "blur", () => this.down.clear());
    // look round: only while a button is held down on the picture (14 Dec 2026, the owner: "มุมกล้อง … มันจะหมุนมั่วไปเลย").
    // The page never takes the mouse (pointer lock): the moves a browser reports then can jump by a whole screen, most of
    // all over a remote screen, and one click was enough to fall into it. Places are compared instead, and a move with no
    // button down ends the drag, so a release the page did not hear of cannot leave the view tied to the mouse.
    on(c, "pointerdown", (e: PointerEvent) => {
      if (this.drag || (e.button !== 0 && e.button !== 2)) return;
      this.drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; c.setPointerCapture(e.pointerId); c.focus();
    });
    on(c, "pointermove", (e: PointerEvent) => {
      if (this.drag?.id !== e.pointerId) return;
      if (!e.buttons) { this.drag = null; return; }
      const dx = e.clientX - this.drag.x, dy = e.clientY - this.drag.y;
      this.drag.x = e.clientX; this.drag.y = e.clientY;
      if (Math.abs(dx) < JUMP && Math.abs(dy) < JUMP) this.turn(dx, dy, 0.0042); // a jump is the mouse put elsewhere, not a hand
    });
    const letGo = () => { this.drag = null; };
    for (const what of ["pointerup", "pointercancel", "lostpointercapture"]) on(c, what, letGo);
    on(window, "blur", letGo);
    on(c, "contextmenu", (e: MouseEvent) => e.preventDefault());
    const size = new ResizeObserver(() => this.fit());
    size.observe(box); this.off.push(() => size.disconnect());
    this.fit();
    this.frame = requestAnimationFrame(this.step);
  }

  private turn(dx: number, dy: number, k: number) {
    this.yaw -= dx * k;
    this.pitch = Math.max(-1.35, Math.min(1.2, this.pitch - dy * k));
  }
  private fit() {
    const w = Math.max(1, this.box.clientWidth), h = Math.max(1, this.box.clientHeight);
    this.gl.setSize(w, h); this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }
  /** level 0 all of it · 1 the screen's own dots only · 2 no shadows · 3 fewer dots */
  private quality() {
    this.gl.setPixelRatio(this.level === 0 ? this.ratio : this.level < 3 ? Math.min(1, this.ratio) : 0.66);
    this.gl.shadowMap.enabled = this.level < 2;
    const sun = this.sun();
    if (sun) sun.castShadow = this.level < 2;
  }
  private sun() { return this.place?.scene.getObjectByName("sun") as THREE.DirectionalLight | undefined; }

  /** go into a place; the one left is taken down */
  enter(p: Place) {
    const old = this.place;
    this.place = p;
    this.wantHigh = false; this.high = 0; this.vy = this.vx = this.vz = this.y = 0;
    this.goTo(p.spawn);
    this.pitch = 0;
    this.quality();
    if (old) takeDown(old.scene);
  }
  goTo(at: { x: number; z: number; yaw: number; pitch?: number }) { this.x = at.x; this.z = at.z; this.yaw = at.yaw; this.pitch = at.pitch ?? -0.06; this.vx = this.vz = 0; this.gl.domElement.focus(); }
  where() { return { x: this.x, z: this.z, yaw: this.yaw, high: this.wantHigh }; }
  setHigh(on: boolean) { this.wantHigh = on; }

  private step = (ms: number) => {
    this.frame = requestAnimationFrame(this.step);
    const dt = Math.min(0.1, (ms - this.last) / 1000 || 0.016), gapMs = ms - this.last;
    this.last = ms;
    const p = this.place;
    if (!p) return;
    this.clock += dt;
    this.walk(p, dt);
    this.high += ((this.wantHigh ? 1 : 0) - this.high) * Math.min(1, dt * 5);
    const up = this.high, tall = Math.min(60, 18 + p.edge.d * 0.2);
    this.camera.position.set(this.x + Math.sin(this.yaw) * up * tall * 0.7, EYE * (p.big ?? 1) + this.y + up * tall, this.z + Math.cos(this.yaw) * up * tall * 0.7);
    this.camera.rotation.set(this.pitch * (1 - up * 0.6) - up * 0.85, this.yaw, 0, "YXZ");
    const sun = this.sun();
    if (sun?.castShadow) {
      const ax = this.x - Math.sin(this.yaw) * 22, az = this.z - Math.cos(this.yaw) * 22, snap = (v: number) => Math.round(v / 2) * 2; // steps: the shadows' edges do not crawl
      sun.target.position.set(snap(ax), 0, snap(az)); sun.position.set(snap(ax) + 34, 62, snap(az) + 28);
    } else if (sun) { sun.target.position.set(0, 0, 0); sun.position.set(34, 62, 28); }
    p.tick(this.clock, dt, this.camera, this.wantHigh);
    this.onStep?.(this.x, this.z);
    if (this.place !== p) return; // walked through a door just now
    this.gl.render(p.scene, this.camera);
    // slow for a while (a hidden page does not count): lighter, one level at a time
    if (gapMs < 400) this.cost = this.cost ? this.cost * 0.95 + gapMs * 0.05 : gapMs;
    this.slow = this.cost > 34 && gapMs < 400 ? this.slow + 1 : 0;
    if (this.slow > 70 && this.level < 3) { this.level++; this.slow = 0; this.cost = 0; this.quality(); }
  };

  private walk(p: Place, dt: number) {
    const on = (...k: string[]) => k.some((x) => this.down.has(x));
    if (on("ArrowLeft")) this.yaw += dt * 1.9;
    if (on("ArrowRight")) this.yaw -= dt * 1.9;
    const f = (on("KeyW", "ArrowUp") ? 1 : 0) - (on("KeyS", "ArrowDown") ? 1 : 0), r = (on("KeyD") ? 1 : 0) - (on("KeyA") ? 1 : 0);
    const l = Math.hypot(f, r) || 1, v = (on("ShiftLeft", "ShiftRight") ? RUN : WALK) * (this.wantHigh ? 2.6 : 1) * (p.big ?? 1);
    const wx = ((-Math.sin(this.yaw) * f + Math.cos(this.yaw) * r) / l) * v, wz = ((-Math.cos(this.yaw) * f - Math.sin(this.yaw) * r) / l) * v;
    const ease = Math.min(1, dt * 11);
    this.vx += (wx - this.vx) * ease; this.vz += (wz - this.vz) * ease;
    if (this.down.has("Space") && this.y <= 0 && !this.wantHigh) this.vy = 5.4;
    this.vy -= 15 * dt; this.y = Math.max(0, this.y + this.vy * dt); if (this.y === 0) this.vy = 0;
    // each way on its own, so one slides along a wall; in small steps, so running does not go through one
    const free = (x: number, z: number) => this.wantHigh || !p.solid.some((s) => inside(s, x, z, BODY));
    const steps = Math.ceil((Math.hypot(this.vx, this.vz) * dt) / 0.3) || 1, stuck = !free(this.x, this.z);
    for (let i = 0; i < steps; i++) {
      const nx = this.x + (this.vx * dt) / steps, nz = this.z + (this.vz * dt) / steps;
      if (stuck || free(nx, this.z)) this.x = nx;
      if (stuck || free(this.x, nz)) this.z = nz;
    }
    const e = p.edge;
    this.x = Math.max(e.x - e.w / 2, Math.min(e.x + e.w / 2, this.x)); this.z = Math.max(e.z - e.d / 2, Math.min(e.z + e.d / 2, this.z));
  }

  dispose() {
    cancelAnimationFrame(this.frame);
    this.off.forEach((f) => f());
    if (this.place) takeDown(this.place.scene);
    this.place = null;
    this.gl.dispose(); this.gl.forceContextLoss();
    this.gl.domElement.remove();
  }
}
