import { useEffect, useRef } from "react";
import type { Rect } from "./parts";

export type MapView = { edge: Rect; zones: Rect[]; dots: (Rect & { on: boolean; wait: boolean })[]; me: { x: number; z: number; yaw: number } };
const MOST_W = 210, MOST_H = 170;

/** the place from above, and where one stands · a press goes there */
export default function MiniMap({ view, onGo }: { view: MapView; onGo: (x: number, z: number) => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const { edge } = view, k = Math.min(MOST_W / edge.w, MOST_H / edge.d), w = Math.round(edge.w * k), h = Math.round(edge.d * k);
  useEffect(() => {
    const g = canvas.current?.getContext("2d");
    if (!g) return;
    const at = (x: number, z: number): [number, number] => [(x - edge.x + edge.w / 2) * k, (z - edge.z + edge.d / 2) * k];
    const block = (r: Rect, c: string, least = 0) => { const [x, y] = at(r.x, r.z), a = Math.max(least, r.w * k), b = Math.max(least, r.d * k); g.fillStyle = c; g.fillRect(x - a / 2, y - b / 2, a, b); };
    g.clearRect(0, 0, w, h);
    view.zones.forEach((z) => block(z, "#ffffff2e"));
    view.dots.forEach((d) => { if (!d.on && !d.wait) block(d, "#9fb4c0", 2); });
    view.dots.forEach((d) => { if (d.on || d.wait) block(d, d.on ? "#3dee93" : "#ffc34a", 5); });
    const [x, y] = at(view.me.x, view.me.z);
    g.save(); g.translate(x, y); g.rotate(-view.me.yaw);
    g.fillStyle = "#ff5a48"; g.strokeStyle = "#fff"; g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(0, -8); g.lineTo(5.5, 6); g.lineTo(0, 3); g.lineTo(-5.5, 6); g.closePath(); g.fill(); g.stroke(); g.restore();
  });
  return <canvas ref={canvas} className="park-map" width={w} height={h} title="กดเพื่อไปตรงนั้น" aria-label="แผนที่ กดเพื่อไปตรงนั้น"
    onClick={(e) => { const r = e.currentTarget.getBoundingClientRect(); onGo((e.clientX - r.left) / k + edge.x - edge.w / 2, (e.clientY - r.top) / k + edge.z - edge.d / 2); }} />;
}
