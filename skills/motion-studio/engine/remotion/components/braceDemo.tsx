/** component: braceDemo
 *  Four pinned straws form a square; pushed, it shears into a parallelogram (side lengths constant) and wobbles; one diagonal straw is added and the frame resists.
 *  opts: size 300 (side length) · shearDeg 38 · labels {wobble:'WOBBLES!', stiff:'STIFF', brace:'+ ONE STRAW'} · x 560 (left edge) · y 650 (bottom edge) · labelX 1250
 *  demo: {"size":300,"shearDeg":38,"labels":{"wobble":"WOBBLES!","stiff":"STIFF","brace":"+ ONE STRAW"}}
 */
import React from 'react';
import { component } from '@motion';

type Pt = [number, number];

component('braceDemo', (c, k, o) => {
  const C = k.C, L = o.size || 300, sh = o.shearDeg == null ? 38 : o.shearDeg, B: Pt = [o.x || 560, o.y || 650], lx = o.labelX || 1250;
  const lb = Object.assign({ wobble: 'WOBBLES!', stiff: 'STIFF', brace: '+ ONE STRAW' }, o.labels || {}), ph = c.ph;
  let th = sh * c.p(0.2, 0.44, 'inout');
  if (ph > 0.44 && ph < 0.62) th += 5 * Math.sin((ph - 0.44) * 70) * Math.exp(-(ph - 0.44) * 12);
  th *= 1 - c.p(0.54, 0.66, 'inout');
  if (ph > 0.8) th = 1.4 * Math.sin((ph - 0.8) * 110) * Math.exp(-(ph - 0.8) * 12);   // tries to move, can't
  const dx = L * Math.sin(k.rad(th)), dy = L * Math.cos(k.rad(th));
  const BL = B, BR: Pt = [B[0] + L, B[1]], TR: Pt = [BR[0] + dx, B[1] - dy], TL: Pt = [B[0] + dx, B[1] - dy];
  const joints = [BL, BR, TR, TL], stiffP = c.p(0.8, 0.88, 'out');
  const els: React.ReactNode[] = [];
  if (ph > 0.74) els.push(k.poly([BL, BR, TR], { fill: k.hatch('green'), w: 0, o: 0.5 * stiffP }));
  const edges: [Pt, Pt, Pt][] = [[BL, BR, [0, 120]], [BR, TR, [120, 0]], [TL, TR, [0, -120]], [BL, TL, [-120, 0]]];
  edges.forEach((e, i) => {
    const u = c.p(i * 0.03, 0.1 + i * 0.03, 'slam'), off = [e[2][0] * (1 - u), e[2][1] * (1 - u)];
    if (u <= 0) return;
    els.push(k.line(e[0][0] + off[0], e[0][1] + off[1], e[1][0] + off[0], e[1][1] + off[1], { color: C.ink, w: 30, o: u }));
    els.push(k.line(e[0][0] + off[0], e[0][1] + off[1], e[1][0] + off[0], e[1][1] + off[1], { color: C.gold, w: 18, o: u }));
  });
  const dp = c.p(0.66, 0.76, 'inout');
  if (dp > 0) { els.push(k.line(BL[0], BL[1], TR[0], TR[1], { color: C.ink, w: 30, p: dp }), k.line(BL[0], BL[1], TR[0], TR[1], { color: C.gold, w: 18, p: dp })); }
  if (c.p(0, 0.12) > 0) joints.forEach((j) => { els.push(k.dot(j[0], j[1], 15, { fill: C.ink }), k.dot(j[0], j[1], 7, { fill: C.paper })); });
  const push = (ph > 0.17 && ph < 0.62) || (ph > 0.78 && ph < 0.96);
  if (push) {
    const a = 0.5 + 0.5 * Math.sin(ph * 160), tip = [TL[0] - 26, TL[1]], o2 = ph < 0.7 ? c.p(0.17, 0.22, 'out') : c.p(0.78, 0.82, 'out');
    els.push(k.line(tip[0] - 150 + 24 * a, tip[1], tip[0], tip[1], { color: C.red, w: 14, o: o2 }));
    els.push(k.line(tip[0] - 26, tip[1] - 22, tip[0], tip[1], { color: C.red, w: 14, o: o2 }));
    els.push(k.line(tip[0] - 26, tip[1] + 22, tip[0], tip[1], { color: C.red, w: 14, o: o2 }));
  }
  const win = (a: number, b: number) => c.p(a, a + 0.04, 'out') * (1 - c.p(b - 0.03, b, 'in'));
  const wo = win(0.44, 0.66), br = win(0.68, 0.82);
  if (lb.wobble && wo > 0.01) els.push(k.text(lb.wobble, lx, 380, { size: 56, fill: C.red, o: wo }));
  if (lb.brace && br > 0.01) els.push(k.text(lb.brace, lx, 380, { size: 44, fill: C.ink, o: br }));
  if (lb.stiff && ph > 0.82) els.push(k.text(lb.stiff, lx, 380, { size: 64, fill: C.green, o: c.p(0.82, 0.87, 'out') }));
  return k.all(els);
});
