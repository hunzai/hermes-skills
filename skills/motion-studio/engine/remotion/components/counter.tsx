/** component: counter
 *  A big number counting from→to (odometer feel; digits optionally settle left to right) with a label under it.
 *  opts: from 0 · to 100 · dec 0 · prefix '' · suffix '' · label '' · comma true · settle true (digits lock left→right) · color 'ink'|'green'|'red'|hex · size 230 · y 450
 *  demo: {"from":0,"to":1250000,"prefix":"$","label":"RAISED SO FAR","color":"green"}
 */
import React from 'react';
import { component } from '@motion';

component('counter', (c, k, o) => {
  const from = o.from == null ? 0 : o.from, to = o.to == null ? 100 : o.to, dec = o.dec || 0, size = o.size || 230, y = o.y || 450;
  const comma = o.comma !== false, settle = o.settle !== false, col = o.color ? (k.C[o.color] || o.color) : k.C.ink;
  const fmt = (v: number) => { let s = Math.abs(v).toFixed(dec); if (comma) { const [i, d] = s.split('.'); s = i.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (d ? '.' + d : ''); } return (v < 0 ? '-' : '') + s; };
  const e = c.p(0.04, 0.78, 'out'), v = from + (to - from) * e, fin = fmt(to);
  let cur = fmt(v);
  if (settle) {                                        // left digits lock to the final value, the rest keep rolling
    const lock = Math.floor(fin.length * c.p(0.3, 0.86, 'linear'));
    const pad = cur.padStart(fin.length, ' ');
    cur = fin.slice(0, lock) + pad.slice(lock);
    if (c.ph >= 0.86) cur = fin;
  }
  const str = (o.prefix || '') + cur.trim() + (o.suffix || '');
  const pitchOf = (ch: string) => /\d/.test(ch) ? 0.5 : (ch === ',' || ch === '.') ? 0.26 : (ch === ' ' ? 0.2 : 0.56);
  const pp = str.split('').map((ch) => pitchOf(ch) * size), tw = pp.reduce((a, b) => a + b, 0);
  const sc = Math.min(1, 1300 / tw), ent = c.p(0, 0.08, 'slam');
  const digits: React.ReactNode[] = [];
  let x = 800 - tw / 2;
  str.split('').forEach((ch, i) => { digits.push(k.shout(ch, x + pp[i] / 2, y, { size, fill: col })); x += pp[i]; });
  return k.all([
    k.g(digits, { s: sc * (0.94 + 0.06 * ent), pivot: [800, y], o: ent }),
    o.label ? k.text(o.label, 800, y + 90, { size: 42, o: c.p(0.1, 0.22, 'out') }) : null,
  ]);
});
