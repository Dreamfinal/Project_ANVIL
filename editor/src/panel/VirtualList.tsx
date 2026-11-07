import { forwardRef, useEffect, useImperativeHandle, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from "react";

export type VirtualListHandle = { scrollToIndex: (i: number) => void; scrollToTop: () => void };

/** Draws only the rows on screen (plus a few around them), whatever the number of rows: a panel with
 *  20,000 controls draws a few dozen at a time (phase 4 section 7, method 3). Row heights are known up front. */
const VirtualList = forwardRef<VirtualListHandle, {
  heights: number[]; render: (i: number) => ReactNode; className?: string; overscan?: number;
  onWidth?: (w: number) => void;
}>(function VirtualList({ heights, render, className, overscan = 400, onWidth }, ref) {
  const box = useRef<HTMLDivElement>(null);
  const frame = useRef(0);
  const [top, setTop] = useState(0);
  const [view, setView] = useState(600);
  const offsets = useMemo(() => {
    const o = new Float64Array(heights.length + 1);
    for (let i = 0; i < heights.length; i++) o[i + 1] = o[i] + heights[i];
    return o;
  }, [heights]);
  const total = offsets[heights.length];

  useLayoutEffect(() => {
    const el = box.current;
    if (!el) return;
    const ro = new ResizeObserver(() => { setView(el.clientHeight); onWidth?.(el.clientWidth); });
    ro.observe(el);
    setView(el.clientHeight);
    onWidth?.(el.clientWidth);
    return () => ro.disconnect();
  }, [onWidth]);
  useEffect(() => { if (top > total) setTop(Math.max(0, total - view)); }, [total, top, view]);

  useImperativeHandle(ref, () => ({
    scrollToIndex: (i: number) => { if (box.current) box.current.scrollTop = offsets[Math.max(0, Math.min(i, heights.length))]; },
    scrollToTop: () => { if (box.current) box.current.scrollTop = 0; },
  }), [offsets, heights.length]);

  // first row on screen: binary search over the offsets
  const find = (y: number) => {
    let lo = 0, hi = heights.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (offsets[mid + 1] <= y) lo = mid + 1; else hi = mid; }
    return lo;
  };
  const first = find(Math.max(0, top - overscan));
  const rows: ReactNode[] = [];
  for (let i = first; i < heights.length && offsets[i] < top + view + overscan; i++) {
    rows.push(<div key={i} className="vrow" style={{ top: offsets[i], height: heights[i] }}>{render(i)}</div>);
  }
  return (
    <div ref={box} className={`vlist ${className ?? ""}`}
      onScroll={(e) => {
        const y = (e.target as HTMLDivElement).scrollTop;
        cancelAnimationFrame(frame.current);
        frame.current = requestAnimationFrame(() => setTop(y)); // at most one redraw per screen frame
      }}>
      <div className="vlist-inner" style={{ height: total }}>{rows}</div>
    </div>
  );
});

export default VirtualList;
