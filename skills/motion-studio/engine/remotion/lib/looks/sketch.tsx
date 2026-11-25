/* looks/sketch.tsx — the "sketch" look: a clean hand-drawn sketchbook built with Rough.js (generator -> toPaths -> React <path>):
   ink outlines, hachure / cross-hatch fills over soft flat colour washes, labels on paper tags. NOT the old k.pencil grain.
   `import { sketch } from '@motion'; sketch.R('soil', sketch.gen.rectangle(0, 400, 1600, 370, { seed: 3, fill: '#6b4a33', fillStyle: 'hachure' }))`
   Worked example of a full shot: skills/film/references/example-sketch-germination.tsx.
   Every rough shape has a fixed seed. Shapes that grow or turn are drawn ONCE in local coordinates and placed with an SVG
   transform (non-scaling strokes), so their sketch lines never re-randomise from frame to frame. */
import React from 'react';
import rough from 'roughjs';

type Pt = [number, number];
export const gen = rough.generator();
const f = (n: number) => n.toFixed(1);

/** mulberry32: deterministic layout randomness */
export function rng(seed: number) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** a rough drawable -> React <path> elements (fills first, outline after) */
export function R(key: string, drawable: any, o: { o?: number; ns?: boolean; lc?: string } = {}) {
  const paths = gen.toPaths(drawable);
  return (
    <g key={key} opacity={o.o != null ? o.o : undefined}>
      {paths.map((p: any, i: number) => (
        <path key={i} d={p.d} stroke={p.stroke === 'none' ? undefined : p.stroke} strokeWidth={p.strokeWidth} fill={p.fill || 'none'}
          strokeLinecap="round" strokeLinejoin="round" vectorEffect={o.ns ? 'non-scaling-stroke' : undefined} />
      ))}
    </g>
  );
}

/** memoise static rough drawings (soil, pebble) — computed once per bundle */
const memo = new Map<string, React.ReactElement>();
export function once(key: string, make: () => React.ReactElement) {
  if (!memo.has(key)) memo.set(key, make());
  return memo.get(key)!;
}

export const mix = (a: string, b: string, u: number) => {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16)), pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  return '#' + pa.map((v, i) => Math.round(v + (pb[i] - v) * Math.max(0, Math.min(1, u))).toString(16).padStart(2, '0')).join('');
};

export const ptsD = (pts: Pt[], close = false) => 'M' + pts.map((q) => `${f(q[0])} ${f(q[1])}`).join('L') + (close ? 'Z' : '');

/** offset the two sides of a tapered tube along a centreline (each side starts at the base -> stable rough randomness) */
export function sides(pts: Pt[], w0: number, w1: number): [Pt[], Pt[]] {
  const n = pts.length, L: Pt[] = [], Rr: Pt[] = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], m = Math.hypot(dx, dy) || 1;
    const w = (w0 + (w1 - w0) * (i / Math.max(1, n - 1))) / 2, nx = -dy / m, ny = dx / m;
    L.push([pts[i][0] + nx * w, pts[i][1] + ny * w]); Rr.push([pts[i][0] - nx * w, pts[i][1] - ny * w]);
  }
  return [L, Rr];
}

/** seed-leaf (cotyledon) outline, local: base at (0,0), along +x, length 78 — thick, blunt oval */
export function cotShape(): Pt[] {
  const out: Pt[] = [], L = 78, W = 22;
  for (let i = 0; i <= 24; i++) { const u = i / 24, x = L * u; out.push([x, -W * Math.pow(Math.sin(Math.PI * u), 0.62) * (0.7 + 0.3 * u)]); }
  for (let i = 24; i >= 0; i--) { const u = i / 24, x = L * u; out.push([x, W * Math.pow(Math.sin(Math.PI * u), 0.62) * (0.7 + 0.3 * u)]); }
  return out;
}

/** first true leaf, local: base (0,0) along +x, length 92 — pointed tip, serrated margin */
export function leafShape(): Pt[] {
  const up: Pt[] = [], dn: Pt[] = [], L = 92, W = 22, N = 30;
  for (let i = 0; i <= N; i++) {
    const u = i / N, base = W * Math.pow(Math.sin(Math.PI * Math.pow(u, 0.85)), 1.1) * (u < 0.12 ? u / 0.12 * 0.6 + 0.4 : 1);
    const tooth = u > 0.2 && u < 0.95 && i % 2 === 0 ? 2.6 * (1 - u) + 1 : 0;
    up.push([L * u, -(base + tooth)]); dn.push([L * u, base + tooth]);
  }
  return [...up, ...dn.reverse()];
}

/** sunflower seed half (upper +1 / lower -1), local: point at (0,0), blunt end at (len,0) */
export function seedHalf(len: number, wid: number, side: 1 | -1): Pt[] {
  const out: Pt[] = [];
  for (let i = 0; i <= 26; i++) { const u = i / 26; out.push([len * u, -side * (wid / 2) * Math.pow(u, 0.55) * Math.pow(1 - u, 0.32) * 1.75]); }
  return out;
}
