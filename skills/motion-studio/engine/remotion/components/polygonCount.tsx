/** component: polygonCount
 *  A pointer traces each side of a regular polygon while a counter ticks; then the polygon gains a side (vertices always on
 *  a circle) and the next one is counted, each named once counted.
 *  opts: sides [3,4,5,6] · names (array matching sides; default Triangle/Square/Pentagon/Hexagon by side count) · labels (false | {sides}) · radius 210 · y 0
 *  demo: {"sides":[3,4,5,6]}
 */
import React from 'react';
import { component } from '@motion';

type Pt = [number, number];

component('polygonCount', (c, k, o) => {
  const { C } = k, sides: number[] = o.sides || [3, 4, 5, 6], N = sides.length, Rr = o.radius || 210, oy = o.y || 0, cxy: Pt = [800, 450 + oy];
  const DEF: Record<number, string> = { 3: 'TRIANGLE', 4: 'SQUARE', 5: 'PENTAGON', 6: 'HEXAGON', 7: 'HEPTAGON', 8: 'OCTAGON', 9: 'NONAGON', 10: 'DECAGON' };
  const names: string[] = o.names || sides.map((n) => DEF[n] || '');
  const L = o.labels === false ? null : Object.assign({ sides: 'SIDES' }, o.labels || {});
  const ngon = (n: number): Pt[] => Array.from({ length: n }, (_, j) => k.pt(cxy[0], cxy[1], Rr, 90 + (360 * j) / n));
  const si = Math.min(N - 1, Math.floor(c.ph * N)), u = c.ph * N - si, n = sides[si];
  const tgt = ngon(n), prev = si > 0 ? ngon(sides[si - 1]) : null;
  const m = si === 0 ? 1 : k.clamp(u / 0.16);   // morph 0..1 (old polygon -> new)
  const mo = m * m * (3 - 2 * m);
  const pts: Pt[] = prev ? tgt.map((p, j) => k.lerpPt(k.along(prev, j / n, true), p, mo)) : tgt;
  const appear = si === 0 ? Math.min(1, u / 0.12) : 1;
  const t0 = 0.2, t1 = 0.78, tu = k.clamp((u - t0) / (t1 - t0)), done = u >= t1;
  const els: React.ReactNode[] = [];
  const inner: React.ReactNode[] = [];
  inner.push(k.circle(cxy[0], cxy[1], Rr, { w: 3, color: C.muted, dash: '10 12', o: 0.5 }));
  if (done) inner.push(k.poly(pts, { fill: C.gold, w: 0, o: 0.5 * k.clamp((u - t1) / 0.06) }));
  inner.push(k.poly(pts, { w: 9, color: C.ink, o: tu <= 0 && !done ? 0.3 : done ? 1 : 0.3 }));
  for (let i = 0; i < n; i++) { const s = k.clamp(tu * n - i); if (s > 0 && !done) { const e = k.lerpPt(pts[i], pts[(i + 1) % n], s); inner.push(k.line(pts[i][0], pts[i][1], e[0], e[1], { w: 11, color: C.green })); } }
  pts.forEach((p) => inner.push(k.dot(p[0], p[1], 9, { fill: C.ink })));
  els.push(k.g(inner, { pivot: cxy, s: 0.9 + 0.1 * appear, o: appear }));
  if (tu > 0 && !done) { const pp = k.along(pts, tu, true); els.push(k.dot(pp[0], pp[1], 19, { fill: C.red }), k.dot(pp[0], pp[1], 8, { fill: C.paper })); }
  let cnt = 0;
  for (let i = 0; i < n; i++) {
    const tb = (i + 0.55) / n; if (!(tu >= tb) && !done) continue; cnt = i + 1;
    const a = pts[i], b = pts[(i + 1) % n], mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], dx = mid[0] - cxy[0], dy = mid[1] - cxy[1], Ld = Math.hypot(dx, dy) || 1;
    const bp = [mid[0] + (dx / Ld) * 34, mid[1] + (dy / Ld) * 34], r = 21 * (done ? 1 : k.clamp((tu - tb) / 0.08 + 0.01));
    if (r > 0.5) { els.push(k.dot(bp[0], bp[1], r, { fill: C.ink })); if (r > 12) els.push(k.text(String(i + 1), bp[0], bp[1] + 10, { size: 28, fill: C.paper })); }
  }
  if (done) cnt = n;
  if (cnt > 0 && m >= 1) els.push(k.shout(String(cnt), 800, 150 + oy * 0.5, { size: 120, fill: C.green }));
  if (L && cnt > 0 && m >= 1) els.push(k.cap(L.sides, 800, 195 + oy * 0.5, { o: 0.9 }));
  if (done && names[si]) { const q = k.clamp((u - t1) / 0.08); els.push(k.g(k.text(names[si], 800, 790 + oy, { size: 70 }), { pivot: [800, 770 + oy], s: 0.85 + 0.15 * q, o: q })); }
  return k.all(els);
});
