/** component: disclaimer
 *  The 2 s notice that follows the brand sting, in the chapter-card look (cream paper, red bar, ink pill, Anton shout): EDUCATION & ENTERTAINMENT ONLY, then "NOT ADVICE · NO PROMISES · NO GUARANTEES". Fully readable from 0.7 s, then held; silent. The wording never promises or implies a result.
 *  opts: pill 'BEFORE YOU WATCH' · lines ['EDUCATION &','ENTERTAINMENT','ONLY'] · note 'NOT ADVICE · NO PROMISES · NO GUARANTEES'
 *  demo: {}
 */
import React from 'react';
import { component } from '@motion';

const cl = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));

component('disclaimer', (c, k, o) => {
  const t = c.lt, E = k.E, C = k.C, W = k.W, H = k.H, m = H * 0.08, x0 = m + W * 0.01, ts = H * 0.046;
  const lines: string[] = o.lines || ['EDUCATION &', 'ENTERTAINMENT', 'ONLY'], pill = String(o.pill || 'BEFORE YOU WATCH').toUpperCase(), note = o.note || 'NOT ADVICE · NO PROMISES · NO GUARANTEES';
  const els: React.ReactNode[] = [
    <rect x={0} y={0} width={W} height={H} fill={C.paper} />,
    <path d={`M0 0h${W * 0.014}v${H}h${-W * 0.014}z`} fill={C.red} />,
  ];
  const e0 = E.out(cl(t / 0.25)), pw = k.measure(pill, ts, 'body') + ts * 1.2;
  els.push(k.g([<path d={`M${x0} ${m * 0.8}h${pw}v${ts * 1.7}h${-pw}z`} fill={C.ink} />, k.text(pill, x0 + pw / 2, m * 0.8 + ts * 1.2, { size: ts, fill: C.paper })], { y: (1 - e0) * -20, o: e0 }));
  const size = 150; let y = 305;
  lines.forEach((l, i) => { const e = E.slam(cl((t - 0.05 - i * 0.1) / 0.3)); y += i ? size * 1.04 : 0; els.push(k.g(k.shout(l, x0, y, { size, anchor: 'start', fill: i === lines.length - 1 ? C.red : C.ink }), { y: (1 - e) * 36, o: Math.min(1, e * 1.4) })); });
  const en = E.out(cl((t - 0.4) / 0.25)), ul = E.inout(cl((t - 0.4) / 0.4));
  if (ul > 0) els.push(k.line(x0, y + 40, x0 + W * 0.62 * ul, y + 40, { w: 7, color: C.ink }));
  if (en > 0) els.push(k.text(note, x0, y + 120, { size: 42, anchor: 'start', fill: C.muted, ls: 4, o: en }));
  return k.all(els);
});
