/** component: angleSum
 *  A triangle's three corner wedges tear off, rotate/slide (computed) into one straight line, a half-protractor sweeps 180°, and the sum equation types in.
 *  opts: angles [70,60,50] (must sum to 180; apex computed) · colors ['red','green','gold'] (names or hex) · labels true · base 520 (base width) · eq (override equation text) · y 600 (triangle base y) · lineY 790
 *  demo: {"angles":[70,60,50],"labels":true,"base":520}
 */
import React from 'react';
import { component } from '@motion';

type Pt = [number, number];

component('angleSum', (c, k, o) => {
  const C = k.C, nm = (v: string) => C[v] || v;
  let [a, b] = o.angles || [70, 60, 50]; let cc = o.angles && o.angles[2] != null ? o.angles[2] : 180 - a - b;
  if (Math.abs(a + b + cc - 180) > 0.01) { cc = 180 - a - b; }                  // keep it a real triangle
  const cols: string[] = (o.colors || ['red', 'green', 'gold']).map(nm), labels = o.labels !== false;
  const baseY = o.y || 600, lineY = o.lineY || 790;
  let W = o.base || 520;
  const side = (w: number) => (w * Math.sin(k.rad(b))) / Math.sin(k.rad(cc));
  const hOf = (w: number) => side(w) * Math.sin(k.rad(a));
  if (hOf(W) > 420) W *= 420 / hOf(W);                                          // keep tall triangles on stage
  const apex0 = k.pt(0, 0, side(W), a), xs = [0, W, apex0[0]], x0 = 800 - (Math.min(...xs) + Math.max(...xs)) / 2;
  const A: Pt = [x0, baseY], B: Pt = [x0 + W, baseY], Ap: Pt = [x0 + apex0[0], baseY + apex0[1]];
  const V: Pt[] = [A, B, Ap], R = Math.max(50, Math.min(120, W * 0.22, hOf(W) * 0.3));
  const wedge = (v: Pt, p: Pt, q: Pt) => { const da = k.angleOf(v, p), db = k.angleOf(v, q), s = (((db - da) % 360) + 360) % 360; return s <= 180 ? { a0: da, span: s } : { a0: db, span: 360 - s }; };
  const Wd = [wedge(A, B, Ap), wedge(B, Ap, A), wedge(Ap, A, B)];
  const target: Pt = [800, lineY], order = [0, 2, 1], start: Record<number, number> = {};
  let acc = 0; order.forEach((i) => { start[i] = acc; acc += Wd[i].span; });
  const drawP = c.p(0, 0.14, 'inout'), shade = c.p(0.14, 0.24, 'out'), tear = c.p(0.26, 0.36, 'out'), fly = c.p(0.38, 0.66, 'inout');
  const sector = (v: Pt, w: { a0: number; span: number }, r: number) => { const s = k.pt(v[0], v[1], r, w.a0), e = k.pt(v[0], v[1], r, w.a0 + w.span); return `M${v[0]} ${v[1]}L${s[0]} ${s[1]}A${r} ${r} 0 0 0 ${e[0]} ${e[1]}Z`; };
  const els: React.ReactNode[] = [];
  const outline = 1 - c.p(0.4, 0.55, 'in');
  if (outline > 0) { els.push(k.poly(V, { p: drawP, w: 8, color: C.ink, o: outline }), k.poly(V, { fill: k.hatch('ink'), w: 0, o: 0.18 * shade * outline })); }
  const lp = c.p(0.36, 0.46, 'out');
  els.push(k.line(target[0] - 260, target[1], target[0] + 260, target[1], { p: lp, w: 6, color: C.ink }));
  V.forEach((v, i) => {
    const w = Wd[i], mid = w.a0 + w.span / 2, pop = k.pt(0, 0, 38 * tear, mid), dest = [target[0] - v[0], target[1] - v[1]];
    const rot = -(start[i] - w.a0) * fly, seen = c.p(0.14, 0.24, 'out');
    if (seen > 0) els.push(k.g(k.path(sector(v, w, R), { fill: cols[i], color: C.ink, w: 5, o: 0.92 }),
      { x: pop[0] * (1 - fly) + dest[0] * fly, y: pop[1] * (1 - fly) + dest[1] * fly, rot, s: 1 + 0.2 * fly, pivot: v, o: seen }));
    if (labels) {
      const txt = Math.round(w.span) + '°', col = cols[i] === C.gold ? C.ink : cols[i];
      const p1 = k.pt(v[0], v[1], R + 62, mid);
      els.push(k.text(txt, p1[0], p1[1] + 12, { size: 34, fill: col, o: (1 - c.p(0.38, 0.5, 'in')) * seen }));
      const p2 = k.pt(target[0], target[1], R * 1.2 + 34 + 30, start[i] + w.span / 2);
      els.push(k.text(txt, p2[0], p2[1] + 12, { size: 30, fill: col, o: c.p(0.66, 0.74, 'out') }));
    }
  });
  if (c.ph > 0.64) els.push(k.dot(target[0], target[1], 9, { fill: C.ink }));
  const sw = c.p(0.68, 0.8, 'inout');
  if (sw > 0) {
    const r = R * 1.2 + 32;
    els.push(k.arc(target[0], target[1], r, 0, 180, { p: sw, w: 6, color: C.ink, dash: '' }));
    [0, 30, 60, 90, 120, 150, 180].forEach((d, j) => { if (j / 6 > sw + 0.001) return; const p1 = k.pt(target[0], target[1], r - 10, d), p2 = k.pt(target[0], target[1], r + 10, d); els.push(k.line(p1[0], p1[1], p2[0], p2[1], { w: 4, color: C.ink })); });
  }
  const eq = o.eq || `${Math.round(a)}° + ${Math.round(b)}° + ${Math.round(cc)}° = 180°`, ep = c.p(0.8, 0.94, 'linear');
  if (ep > 0) els.push(k.text(k.typed(eq, ep), 800, 190, { size: 64, fill: C.ink }));
  if (c.ph > 0.9) els.push(k.shout('180°', 800, 330, { size: 130, fill: C.green, o: c.p(0.9, 0.98, 'out') }));
  return k.all(els);
});
