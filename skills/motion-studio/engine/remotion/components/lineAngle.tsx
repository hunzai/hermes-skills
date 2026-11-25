/** component: lineAngle
 *  A point is dragged out and a line draws behind it with a live length counter; then a second ray swings about the shared point while an arc grows
 *  with a live degree counter 0 -> a -> ... (each angle in turn), ending on a right-angle square mark if the last angle is 90. Exact geometry.
 *  opts: angles [60,90] · units 'units' (length unit label) · length 16 (line length in units, 40 px each) · ray 12 (swinging ray length in units)
 *  demo: {"angles":[60,90],"units":"units"}
 */
import React from 'react';
import { component } from '@motion';

type Pt = [number, number];

component('lineAngle', (c, k, o) => {
  const angles: number[] = (o.angles && o.angles.length ? o.angles : [60, 90]).map(Number), units = o.units == null ? 'units' : o.units;
  const PXU = 40, len = (o.length || 16) * PXU, rayL = (o.ray || 12) * PXU, V: Pt = [430, 690], R = 120;
  const dragP = c.p(0.06, 0.30), x = V[0] + len * dragP;
  const els: React.ReactNode[] = [];
  // base line + endpoints + length counter
  if (dragP > 0) els.push(k.line(V[0], V[1], x, V[1], { w: 10 }));
  els.push(k.dot(V[0], V[1], 18, { o: c.p(0, 0.05, 'slam') }));
  if (dragP > 0) els.push(k.dot(x, V[1], 16));
  if (c.ph > 0.07) els.push(k.text(Math.round((x - V[0]) / PXU) + ' ' + units, (V[0] + x) / 2, V[1] + 70, { size: 44, fill: k.C.muted, o: 1 - c.p(0.40, 0.46, 'linear') * 0.35 }));
  // swinging ray: segments of [swing, hold] per angle
  const s0 = 0.38, s1 = 0.92, n = angles.length, seg = (s1 - s0) / n, hold = seg * 0.3;
  let th = 0, active = 0;
  angles.forEach((a, i) => { const from = i ? angles[i - 1] : 0, p = c.p(s0 + i * seg, s0 + (i + 1) * seg - hold); if (c.ph >= s0 + i * seg) { th = from + (a - from) * p; active = i; } });
  const vis = c.p(s0 - 0.04, s0, 'out'); if (vis <= 0) return k.all(els);
  const tip = k.pt(V[0], V[1], rayL, th), final = active === n - 1 && Math.abs(th - angles[n - 1]) < 1e-6, right = final && Math.abs(angles[n - 1] - 90) < 1e-6;
  if (th > 0.5) {
    els.push(k.poly([V, [V[0] + R, V[1]], ...Array.from({ length: 25 }, (_, i) => k.pt(V[0], V[1], R, (th * i) / 24))], { fill: right ? k.C.green : k.C.gold, w: 0, o: 0.22 }));
    if (!right) els.push(k.arc(V[0], V[1], R, 0, th, { w: 10, color: k.C.gold }));
  }
  if (right) { const s = 70; els.push(k.poly([[V[0] + s, V[1]], [V[0] + s, V[1] - s], [V[0], V[1] - s]], { close: false, w: 10, color: k.C.green })); }
  els.push(k.line(V[0], V[1], tip[0], tip[1], { w: 10, color: right ? k.C.green : k.C.gold, o: vis }));
  els.push(k.dot(V[0], V[1], 18), k.dot(tip[0], tip[1], 14, { fill: right ? k.C.green : k.C.gold }));
  // live degree counter
  const col = right ? k.C.green : k.C.ink;
  els.push(k.text(Math.round(th) + '°', 1230, 400, { size: 150, face: 'display', fill: col, o: vis }));
  if (right) els.push(k.text('RIGHT ANGLE', 1230, 480, { size: 40, fill: k.C.green, o: c.p(0.9, 0.96, 'out') }));
  return k.all(els);
});
