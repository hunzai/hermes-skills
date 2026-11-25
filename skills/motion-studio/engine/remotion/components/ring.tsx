/** component: ring
 *  A true-circle ring filling to value/max with the % counting in the middle; optional ghost tick marking an earlier value.
 *  opts: value 71 · dec (decimals shown; default = decimals of value, e.g. 56.7 → 1) · max 100 · ghost (earlier value, e.g. 71) · ghostLabel ('' → "was N%") · label '' (under the ring) · color 'green'|'red'|'ink'|hex · r 190 · y 440
 *  demo: {"value":38,"max":100,"ghost":71,"ghostLabel":"1999: 71%","label":"STILL TRUST THEM","color":"red"}
 */
import React from 'react';
import { component } from '@motion';

component('ring', (c, k, o) => {
  const val = o.value == null ? 70 : o.value, max = o.max || 100, r = o.r || 230, cx = 800, cy = o.y || 440, W = 38;
  const col = o.color ? (k.C[o.color] || o.color) : k.C.green, e = c.p(0.06, 0.7, 'out');
  const dec = o.dec != null ? o.dec : ((String(o.value).split('.')[1]) || '').length, pct = (v: number) => (v / max * 100).toFixed(dec);
  const els: React.ReactNode[] = [];
  els.push(k.circle(cx, cy, r, { color: k.C.ink, w: W, o: 0.14 * c.p(0, 0.08, 'out') }));
  if (e * val > 0.001) els.push(k.circle(cx, cy, r, { color: col, w: W, p: Math.min(1, val / max) * e }));
  if (o.ghost != null) {
    const ge = c.p(0.5, 0.64, 'out'), ang = 90 - 360 * Math.min(1, o.ghost / max), a = k.pt(cx, cy, r - W / 2 - 6, ang), b = k.pt(cx, cy, r + W / 2 + 14 + 10 * ge, ang);
    if (ge > 0.01) {
      els.push(k.line(a[0], a[1], b[0], b[1], { color: k.C.ink, w: 8, p: ge }));
      const lp = k.pt(cx, cy, r + W / 2 + 40, ang), left = lp[0] < cx - 4, mid = Math.abs(lp[0] - cx) < 4;
      els.push(k.text(o.ghostLabel || ('WAS ' + pct(o.ghost) + '%'), lp[0], lp[1] + (lp[1] < cy ? -4 : 30), { size: 36, anchor: mid ? 'middle' : (left ? 'end' : 'start'), w: 700, fill: k.C.muted, o: c.p(0.6, 0.72, 'out') }));
    }
  }
  els.push(k.shout(pct(val * e) + '%', cx, cy + 42, { size: 120, fill: k.C.ink }));
  if (o.label) els.push(k.text(o.label, cx, cy + r + 100, { size: 42, o: c.p(0.12, 0.26, 'out') }));
  return k.all(els);
});
