/** component: wheelRoll
 *  A wheel rolls exactly one turn along a line (its red rim mark paints the ground); the painted distance is then laid
 *  against diameter-length bars (3 whole + the leftover, to scale) while a counter converges to pi.
 *  opts: labels (false | {rolled,diameters,leftover,pi}) · digits '3.14' (string of pi to type out, or a number = decimals) · showBars true · radius 100 · y 0 (shift)
 *  demo: {"digits":"3.14","showBars":true}
 */
import React from 'react';
import { component } from '@motion';

type Pt = [number, number];

component('wheelRoll', (c, k, o) => {
  const { C } = k, PI = Math.PI, R = o.radius || 100, D = 2 * R, circ = PI * D;
  let digits: any = o.digits == null ? '3.14' : o.digits;
  if (typeof digits === 'number') digits = PI.toFixed(Math.max(0, digits));
  digits = String(digits); const dec = Math.max(0, digits.length - 2);
  const bars = o.showBars !== false, oy = (o.y || 0) + (bars ? 0 : 70);
  const L = o.labels === false ? null : Object.assign({ rolled: 'ROLLED', diameters: 'DIAMETERS', leftover: 'LEFT OVER', pi: 'π' }, o.labels || {});
  const x0 = 800 - circ / 2, gy = 490 + oy;
  const fr = PI - 3, frTxt = '0.' + PI.toFixed(Math.max(2, dec)).slice(2);
  // phases (fractions of ph)
  const eIn = c.p(0, 0.08, 'out'), u = c.p(0.1, bars ? 0.5 : 0.8, 'inout');
  const th = 2 * PI * u, cx = x0 + R * th, cy = gy - R;
  const els: React.ReactNode[] = [];
  const ground: React.ReactNode[] = [];
  ground.push(k.line(x0 - R - 40, gy, x0 + circ + R + 40, gy, { w: 6, color: C.muted, p: eIn }));
  ground.push(k.dot(x0, gy, 10, { fill: C.red, o: eIn }));
  if (u > 0.002) {
    ground.push(k.line(x0, gy, x0 + R * th, gy, { color: C.red, w: 12 }));
    const pts: Pt[] = []; for (let i = 0; i <= 60; i++) { const a = (th * i) / 60; pts.push([x0 + R * a - R * Math.sin(a), cy + R * Math.cos(a)]); }
    ground.push(k.poly(pts, { close: false, color: C.red, w: 4, o: 0.45, dash: '2 12' }));
    ground.push(k.dot(x0 + circ, gy, 10, { fill: C.red, o: 0.35 }));
  }
  const wheel: React.ReactNode[] = [k.circle(cx, cy, R, { w: 8, fill: C.paper })];
  for (let i = 0; i < 2; i++) { const a = th + (i * PI) / 2, p = [cx - R * Math.sin(a), cy + R * Math.cos(a)], q = [cx + R * Math.sin(a), cy - R * Math.cos(a)]; wheel.push(k.line(p[0], p[1], q[0], q[1], { w: i ? 4 : 8 })); }
  wheel.push(k.dot(cx - R * Math.sin(th), cy + R * Math.cos(th), 12, { fill: C.red }));
  wheel.push(k.dot(cx, cy, 7, { fill: C.ink }));
  ground.push(k.g(wheel, { o: eIn, pivot: [cx, cy], s: 0.9 + 0.1 * eIn }));
  els.push(k.g(ground, {}));
  // counter: rolled distance in diameters, converges to pi
  const val = PI * u, cp = c.p(0.78, 0.86, 'slam'), done = c.ph >= 0.8;
  if (L) els.push(k.text(done ? '' : L.rolled + ' · ' + L.diameters, 800, 110 + oy * 0.4, { size: 34, fill: C.muted, o: c.p(0.1, 0.16, 'out') }));
  if (u > 0.003 && !done) els.push(k.shout(val.toFixed(Math.min(2, Math.max(1, dec))), 800, 235 + oy * 0.4, { size: 120, fill: C.red }));
  if (done) els.push(k.g(k.shout((L ? L.pi + ' = ' : '') + k.typed(digits, c.p(0.8, 0.92, 'linear')), 800, 235 + oy * 0.4, { size: 130, fill: C.green }), { pivot: [800, 195], s: 0.9 + 0.1 * cp, o: Math.min(1, cp * 2) }));
  // bars laid against the painted distance (to scale)
  if (bars) for (let i = 0; i < 4; i++) {
    const a = 0.5 + i * 0.06, e = c.p(a, a + 0.1, 'slam'); if (e <= 0) continue;
    const last = i === 3, w = last ? fr * D : D, bx = x0 + i * D, by = gy + 50;
    els.push(k.g(k.rect(bx, by, w, 56, { fill: k.hatch(last ? 'red' : 'green'), w: last ? 6 : 5, color: last ? C.red : C.ink }), { y: -40 * (1 - e), o: Math.min(1, e * 1.5) }));
    if (!last) els.push(k.text(String(i + 1), bx + D / 2, by + 110, { size: 36, o: e }));
    else {
      els.push(k.line(bx, by + 86, bx + w, by + 86, { w: 6, color: C.red, p: e }));
      if (L) els.push(k.text('+' + frTxt, bx + w / 2 + 40, by + 150, { size: 40, fill: C.red, o: e }));
      if (L) els.push(k.cap(L.leftover, bx + w / 2 + 40, by + 195, { o: e }));
    }
  }
  return k.all(els);
});
