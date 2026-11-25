/** component: hexTiling
 *  Regular hexagons tile outward ring by ring from a centre cell, exact geometry (no gaps). With compare, circles are packed
 *  on the same lattice beside it and the leftover is shown in red with the true gap fraction 1-pi/(2*sqrt3) = 9.3%.
 *  opts: rings 3 · compare false · labels (false | {hex,circles,nogap,gap}) · y 0 (vertical shift)
 *  demo: {"rings":3,"compare":true}
 */
import React from 'react';
import { component } from '@motion';

component('hexTiling', (c, k, o) => {
  const { C } = k, PI = Math.PI, S3 = Math.sqrt(3), n = Math.max(1, o.rings || 3), cmp = !!o.compare, oy = o.y || 0;
  const L = o.labels === false ? null : Object.assign({ hex: 'HEXAGONS', circles: 'CIRCLES', nogap: 'NO GAPS', gap: 'GAPS' }, o.labels || {});
  const R = Math.min(560 / (2 + 3 * n), (cmp ? 660 : 1300) / (S3 * (2 * n + 1)), 70), w = R * S3;
  const cy = 430 + oy, centres = cmp ? [420, 1180] : [800];
  const gap = (1 - PI / (2 * S3)) * 100;
  const cells: { ring: number; dx: number; dy: number; ang: number }[] = [];
  for (let q = -n; q <= n; q++) for (let r = -n; r <= n; r++) {
    const ring = Math.max(Math.abs(q), Math.abs(r), Math.abs(q + r)); if (ring > n) continue;
    cells.push({ ring, dx: w * (q + r / 2), dy: 1.5 * R * r, ang: Math.atan2(r, q + r / 2) });
  }
  cells.sort((a, b) => a.ring - b.ring);
  const span = 0.7, step = span / (n + 1), hexOf = (x: number, y: number) => Array.from({ length: 6 }, (_, j) => k.pt(x, y, R, 90 + 60 * j));
  const els: React.ReactNode[] = [];
  centres.forEach((cx, pi) => {
    const circles = cmp && pi === 1;
    cells.forEach((cl) => {
      const ta = 0.04 + cl.ring * step + ((cl.ang + PI) / (2 * PI)) * step * 0.4, s = c.p(ta, ta + step * 0.8, 'slam'); if (s <= 0) return;
      const x = cx + cl.dx, y = cy + cl.dy;
      if (!circles) els.push(k.g(k.poly(hexOf(x, y), { fill: C.gold, color: C.ink, w: 5 }), { pivot: [x, y], s }));
      else {
        els.push(k.poly(hexOf(x, y), { fill: C.red, w: 0, o: 0.85 * c.p(ta + step * 0.5, ta + step * 1.2, 'out') }));
        els.push(k.g(k.circle(x, y, w / 2, { fill: C.gold, color: C.ink, w: 5 }), { pivot: [x, y], s }));
      }
    });
    if (L) {
      const ly = cy + ((2 + 3 * n) * R) / 2 + 50, e = c.p(0.76, 0.84, 'out');
      if (circles) els.push(k.text(L.circles + ': ' + (gap * c.p(0.78, 0.95, 'out')).toFixed(1) + '% ' + L.gap, cx, ly, { size: 40, fill: C.red, o: e }));
      else els.push(k.text(cmp ? L.hex + ': ' + L.nogap : L.nogap, cx, ly, { size: 40, fill: C.green, o: e }));
    }
  });
  return k.all(els);
});
