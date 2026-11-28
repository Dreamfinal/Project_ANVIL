/** What a press changed in AGENTS.md ที่ใช้จริง, word by word (phase 7 item 204, owner 28 Nov 2026: "ปรับปุ่มแล้วต้อง
 *  เห็นเลยนะว่ามันเปลี่ยนไปยังไง"). Lines are compared first (the same lines at the top and the bottom are skipped),
 *  then each changed line with the line it replaced, in words (Thai has no spaces: Intl.Segmenter cuts the words). */

export type Piece = { t: "=" | "+" | "-"; s: string };
export type DocChange = {
  /** new line index → its pieces (a line that is new as a whole is one "+" piece) */
  lines: Map<number, Piece[]>;
  /** lines that are gone, shown struck through before new line `at` */
  gone: { at: number; text: string }[];
  /** more gone lines than are shown */
  goneMore: number;
};

// Intl.Segmenter is in every browser ANVIL runs in; the TypeScript library this project builds with does not list it yet
type Segmenter = { segment: (s: string) => Iterable<{ segment: string }> };
const SegmenterOf = (Intl as unknown as { Segmenter?: new (lang: string, o: { granularity: "word" }) => Segmenter }).Segmenter;
const seg = SegmenterOf ? new SegmenterOf("th", { granularity: "word" }) : null;
const tokens = (s: string) => (seg ? Array.from(seg.segment(s), (x) => x.segment) : Array.from(s));

const MAX_CELLS = 400_000; // words × words of one line pair; longer pairs are shown as replaced whole
const MAX_LINES = 400;     // changed lines compared word by word; a bigger change (↺ คืนค่าทั้งแผง) is marked by line
const MAX_GONE = 200;

export function wordDiff(a: string, b: string): Piece[] {
  const A = tokens(a), B = tokens(b), n = A.length, m = B.length;
  if (n * m > MAX_CELLS) return [...(a ? [{ t: "-" as const, s: a }] : []), ...(b ? [{ t: "+" as const, s: b }] : [])];
  const w = m + 1, dp = new Uint32Array((n + 1) * w);
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
    dp[i * w + j] = A[i] === B[j] ? dp[(i + 1) * w + j + 1] + 1 : Math.max(dp[(i + 1) * w + j], dp[i * w + j + 1]);
  const out: Piece[] = [];
  const push = (t: Piece["t"], s: string) => { const l = out[out.length - 1]; if (l && l.t === t) l.s += s; else out.push({ t, s }); };
  let i = 0, j = 0;
  while (i < n && j < m) {
    if (A[i] === B[j]) { push("=", A[i]); i++; j++; } else if (dp[(i + 1) * w + j] >= dp[i * w + j + 1]) push("-", A[i++]); else push("+", B[j++]);
  }
  while (i < n) push("-", A[i++]);
  while (j < m) push("+", B[j++]);
  // a lone space between two changes reads better as part of the change ("5 หัวข้อ" → "6 หัวข้อ", not "5"/"6" alone)
  const tidy: Piece[] = [];
  for (let k = 0; k < out.length; k++) {
    const p = out[k];
    if (p.t === "=" && !p.s.trim() && k > 0 && k < out.length - 1 && out[k - 1].t !== "=" && out[k + 1].t !== "=") {
      tidy.push({ t: "-", s: p.s }, { t: "+", s: p.s });
    } else tidy.push(p);
  }
  const merged: Piece[] = [];
  for (const p of tidy) { const l = merged[merged.length - 1]; if (l && l.t === p.t) l.s += p.s; else merged.push({ ...p }); }
  // removed words before added words in each run of changes, so the line reads "old new"
  for (let k = 0; k < merged.length - 1; k++) if (merged[k].t === "+" && merged[k + 1].t === "-") [merged[k], merged[k + 1]] = [merged[k + 1], merged[k]];
  return merged;
}

/** before → after, as lines of AGENTS.md; null when nothing changed */
export function compareLines(before: string[], after: string[]): DocChange | null {
  let p = 0;
  while (p < before.length && p < after.length && before[p] === after[p]) p++;
  if (p === before.length && p === after.length) return null;
  let s = 0;
  while (s < before.length - p && s < after.length - p && before[before.length - 1 - s] === after[after.length - 1 - s]) s++;
  const removed = before.slice(p, before.length - s), added = after.slice(p, after.length - s);
  const lines = new Map<number, Piece[]>();
  const pairs = Math.min(removed.length, added.length);
  const words = removed.length + added.length <= MAX_LINES;
  for (let k = 0; k < added.length; k++) {
    if (k < pairs && words) lines.set(p + k, wordDiff(removed[k], added[k]));
    else if (added[k].trim()) lines.set(p + k, [{ t: "+", s: added[k] }]); // a new blank line is not worth a mark
  }
  const goneAll = removed.slice(words ? pairs : 0).filter((t) => t.trim());
  const gone = goneAll.slice(0, MAX_GONE).map((text) => ({ at: p + (words ? pairs : added.length), text }));
  return { lines, gone, goneMore: goneAll.length - gone.length };
}

/** a short piece of a changed line around its first change, for the status line above the text */
export function excerpt(pieces: Piece[], room = 70): Piece[] {
  const first = pieces.findIndex((x) => x.t !== "=");
  if (first < 0) return pieces;
  const out = pieces.map((x) => ({ ...x }));
  if (first > 0) { const b = out[first - 1]; if (b.s.length > room / 2) b.s = "…" + b.s.slice(-room / 2); }
  let used = 0;
  for (let k = first; k < out.length; k++) {
    if (used > room) { out.splice(k); out.push({ t: "=", s: "…" }); break; }
    if (out[k].t === "=" && out[k].s.length > room / 2 && k > first) out[k].s = out[k].s.slice(0, room / 2) + "…";
    used += out[k].s.length;
  }
  return out;
}
