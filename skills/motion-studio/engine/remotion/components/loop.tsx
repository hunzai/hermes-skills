/** component: loop
 *  N labelled nodes sit on a ring, arrows between them draw one at a time, then a gold coin ($) travels the loop `laps` times, faster each lap.
 *  opts: nodes ['A','B','C','D'] (labels) · laps 3 · center '' (label inside the ring) · rx 430 · ry 270 · coin '$'
 *  demo: {"nodes":["YOU","SHOP","BANK","JOB"],"laps":3,"center":"MONEY"}
 */
import React from 'react';
import { component } from '@motion';

type P2 = [number, number];

component('loop', (c, k, o) => {
  const nodes: string[] = (o.nodes && o.nodes.length ? o.nodes : ['SPEND', 'EARN', 'SAVE', 'LEND']).map(String), N = nodes.length;
  const laps = o.laps || 3, rx = o.rx || 430, ry = o.ry || 270, cx = 800, cy = 450, coin = o.coin || '$';
  const P = (th: number): P2 => [cx + rx * Math.sin(th), cy - ry * Math.cos(th)];           // th = 0 at top, clockwise
  const nth = (i: number) => (2 * Math.PI * i) / N;
  const box = nodes.map((s, i) => { const w = Math.max(130, s.length * 22 + 56), p = P(nth(i)); return { x: p[0], y: p[1], w, h: 76 }; });
  const inBox = (p: P2, b: any, m: number) => Math.abs(p[0] - b.x) < b.w / 2 + m && Math.abs(p[1] - b.y) < b.h / 2 + m;
  // arrow i: ring arc from node i to i+1, trimmed to sit outside both boxes
  const arcs = nodes.map((_, i) => {
    const a = nth(i), b = nth(i + 1), pts: P2[] = [];
    for (let s = 0; s <= 60; s++) { const q = P(a + (b - a) * s / 60); if (!inBox(q, box[i], 10) && !inBox(q, box[(i + 1) % N], 14)) pts.push(q); }
    return pts;
  });
  const els: React.ReactNode[] = [];
  // centre label
  if (o.center) els.push(k.shout(String(o.center).toUpperCase(), cx, cy + 30, { size: 80, fill: k.C.green, o: c.p(0.0, 0.1, 'out') }));
  // arrows, one at a time (0.14 .. 0.46)
  const aS = 0.14, aE = 0.46, aStep = (aE - aS) / N;
  arcs.forEach((pts, i) => {
    const p = c.p(aS + i * aStep, aS + (i + 1) * aStep, 'inout'); if (p <= 0 || pts.length < 2) return;
    const n = Math.max(2, Math.round(pts.length * Math.min(1, p))), seg = pts.slice(0, n);
    els.push(k.poly(seg, { close: false, w: 8, fill: 'none' }));
    if (p > 0.97) {                                                              // arrowhead
      const e = pts[pts.length - 1], q = pts[pts.length - 2], d = Math.atan2(e[1] - q[1], e[0] - q[0]), L = 26;
      els.push(k.poly([[e[0] - L * Math.cos(d - 0.5), e[1] - L * Math.sin(d - 0.5)], e, [e[0] - L * Math.cos(d + 0.5), e[1] - L * Math.sin(d + 0.5)]], { close: false, w: 8 }));
    }
  });
  // nodes pop in first (0 .. 0.14)
  nodes.forEach((s, i) => {
    const u = c.p(i * 0.12 / N, i * 0.12 / N + 0.05, 'slam'); if (u <= 0) return; const b = box[i];
    els.push(k.g([k.rect(b.x - b.w / 2, b.y - b.h / 2, b.w, b.h, { fill: k.C.paper, w: 8 }), k.text(s.toUpperCase(), b.x, b.y + 13, { size: 36, fill: k.C.ink })], { s: u, o: Math.min(1, u * 2), pivot: [b.x, b.y] }));
  });
  // coin travels: lap i has speed 1 + 0.9*i  ->  duration weight 1/speed
  const cS = 0.5, cE = 0.97, wts = Array.from({ length: laps }, (_, i) => 1 / (1 + 0.9 * i)), sum = wts.reduce((a, b) => a + b, 0);
  const q = c.p(cS, cE, 'linear');
  if (c.ph >= cS - 0.03) {
    let lap = 0, f = 0, r = q * sum;
    for (let i = 0; i < laps; i++) { if (r <= wts[i] + 1e-9 || i === laps - 1) { lap = i; f = Math.min(1, r / wts[i]); break; } r -= wts[i]; }
    const e = c.p(cS - 0.03, cS, 'slam'), th = nth(0) + 2 * Math.PI * f, pt = P(th);
    els.push(k.g([
      k.dot(pt[0], pt[1], 26, { fill: k.C.gold }), k.circle(pt[0], pt[1], 26, { w: 5 }),
      k.text(coin, pt[0], pt[1] + 11, { size: 30, fill: k.C.ink, face: 'display', ls: 0 }),
    ], { s: e, pivot: [pt[0], pt[1]] }));
    els.push(k.cap('LAP ' + (lap + 1) + ' / ' + laps, cx, cy + ry + 110, { size: 28, o: e }));
  }
  return k.all(els);
});
