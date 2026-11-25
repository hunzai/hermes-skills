/** component: balance
 *  A balance scale: the beam pivots on a post, two hanging pans; weights drop onto either pan (labelled blocks) and the beam tilts by the
 *  computed weight difference (settles with a small wobble). With unresolved:true it ends slightly off-level and keeps a faint sway with a '?'.
 *  opts: left {label} · right {label} · weights [{side:'left'|'right', label, w}] · unresolved false · maxTilt 16 (deg at full imbalance)
 *  demo: {"left":{"label":"WANTS"},"right":{"label":"NEEDS"},"weights":[{"side":"left","label":"PHONE","w":3},{"side":"right","label":"RENT","w":5},{"side":"left","label":"GAMES","w":2},{"side":"right","label":"FOOD","w":2}],"unresolved":true}
 */
import React from 'react';
import { component } from '@motion';

type Side = 'left' | 'right';

component('balance', (c, k, o) => {
  const L = (o.left && o.left.label) || 'LEFT', R = (o.right && o.right.label) || 'RIGHT';
  const W = (o.weights && o.weights.length ? o.weights : [{ side: 'left', label: 'A', w: 3 }, { side: 'right', label: 'B', w: 5 }])
    .map((w: any) => ({ side: (w.side === 'right' ? 'right' : 'left') as Side, label: String(w.label || ''), w: Number(w.w) || 1 }));
  const maxTilt = o.maxTilt || 16, PX = 800, PY = 300, HB = 340, DROP = 170;       // pivot, half beam, string length
  const tot: Record<Side, number> = { left: 0, right: 0 }; W.forEach((w: any) => (tot[w.side as Side] += w.w));
  const den = Math.max(tot.left, tot.right, 1e-9), n = W.length;
  // timeline: post+beam 0..0.12, weights land evenly in 0.18..0.80, settle after
  const t0 = 0.18, t1 = 0.80, step = (t1 - t0) / Math.max(1, n), fall = Math.min(0.1, step * 0.8);
  const land = (i: number) => t0 + i * step + fall;
  // current effective weights (contribution ramps in just after landing) -> computed tilt, plus damped wobble after each impact
  const eff: Record<Side, number> = { left: 0, right: 0 }; let wob = 0;
  W.forEach((w: any, i: number) => {
    const r = c.p(land(i), land(i) + 0.05, 'out'); eff[w.side as Side] += w.w * r;
    const s = c.ph - land(i); if (s > 0) wob += (w.w / den) * 4 * Math.sin(s * 70) * Math.exp(-s * 18);
  });
  let target = Math.max(-1, Math.min(1, (eff.right - eff.left) / den)) * maxTilt;
  if (o.unresolved) target *= 0.65;
  const settled = c.p(0.86, 1, 'out'), sway = o.unresolved ? 1.1 * Math.sin(c.ph * 22) * settled : 0;
  const ang = (target + wob + sway) * c.p(0, 0.12, 'out'), a = (ang * Math.PI) / 180;
  const E: Record<Side, [number, number]> = { left: [PX - HB * Math.cos(a), PY - HB * Math.sin(a)], right: [PX + HB * Math.cos(a), PY + HB * Math.sin(a)] };
  const enter = c.p(0, 0.1, 'out');
  const els: React.ReactNode[] = [];
  // base + post
  els.push(k.g([
    k.poly([[PX - 150, 760], [PX + 150, 760], [PX + 90, 700], [PX - 90, 700]], { fill: k.C.ink, w: 8 }),
    k.line(PX, 700, PX, PY, { w: 14 }),
  ], { o: enter, y: 30 * (1 - enter) }));
  // beam + pivot
  els.push(k.line(E.left[0], E.left[1], E.right[0], E.right[1], { w: 14 }));
  els.push(k.dot(PX, PY, 22, { fill: k.C.gold }), k.circle(PX, PY, 22, { w: 6 }));
  // pans (hang vertically from the beam ends)
  const pan: Record<Side, [number, number]> = { left: [0, 0], right: [0, 0] };
  (['left', 'right'] as Side[]).forEach((s) => {
    const e = E[s], px = e[0], py = e[1] + DROP, hw = 125;
    pan[s] = [px, py];
    els.push(k.line(e[0], e[1], px - hw, py, { w: 5 }), k.line(e[0], e[1], px + hw, py, { w: 5 }));
    els.push(k.dot(e[0], e[1], 9, {}));
    els.push(k.path(`M${px - hw - 10} ${py}L${px + hw + 10} ${py}Q${px + hw - 10} ${py + 50} ${px} ${py + 52}Q${px - hw + 10} ${py + 50} ${px - hw - 10} ${py}Z`, { fill: k.C.paper, w: 8, o: enter }));
    els.push(k.label(s === 'left' ? L : R, px, py + 112, { size: 36, o: c.p(0.08, 0.16, 'out') }));
  });
  // weights: stacked on their pan, dropping from above
  const stack: Record<Side, number> = { left: 0, right: 0 };
  W.forEach((w: any, i: number) => {
    const s = w.side as Side, h = 64, bw = Math.min(260, Math.max(110, w.label.length * 24 + 40)), lvl = stack[s]++;
    const d = c.p(t0 + i * step, land(i), 'in'); if (d <= 0) return;
    const p = pan[s], bx = p[0], by = p[1] - (lvl + 1) * (h + 4) + 2 - (1 - d) * 520;
    const col = s === 'left' ? k.C.green : k.C.red;
    els.push(k.g([
      k.rect(bx - bw / 2, by, bw, h, { fill: k.C.paper, w: 8, color: col }),
      k.text(w.label.toUpperCase(), bx, by + h / 2 + 12, { size: 32, fill: col }),
    ], { o: Math.min(1, d * 4) }));
  });
  if (o.unresolved) els.push(k.shout('?', PX, PY - 70, { size: 90, fill: k.C.muted, o: c.p(0.84, 0.94, 'out') }));
  return k.all(els);
});
