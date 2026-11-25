/** component: timeline
 *  A ribbon drawn left to right between two labelled ends with proportional ticks and markers lighting up in order; optional running count of lit markers.
 *  opts: from '1990' · to '2020' (strings, or numbers → markers' at is then a value in that range, else a 0..1 fraction) · ticks 10 (intervals) · markers [{at,label}] · counter false|true|'label' · color 'green'|'red'|'ink'|hex · y 480
 *  demo: {"from":1990,"to":2020,"ticks":6,"markers":[{"at":1994,"label":"FIRST"},{"at":2001,"label":"SECOND"},{"at":2008,"label":"THIRD"},{"at":2015,"label":"FOURTH"}],"counter":"EVENTS"}
 */
import React from 'react';
import { component } from '@motion';

component('timeline', (c, k, o) => {
  const X0 = 240, X1 = 1360, L = X1 - X0, y = o.y || 480, nt = o.ticks == null ? 10 : o.ticks, col = o.color ? (k.C[o.color] || o.color) : k.C.green;
  const num = typeof o.from === 'number' && typeof o.to === 'number', from = o.from == null ? '' : o.from, to = o.to == null ? '' : o.to;
  const ms = (o.markers || [{ at: 0.2, label: 'ONE' }, { at: 0.5, label: 'TWO' }, { at: 0.8, label: 'THREE' }]).map((m: any) => ({ ...m, f: num ? (m.at - o.from) / (o.to - o.from) : m.at }));
  const draw = c.p(0.04, 0.8, 'inout'), px = X0 + L * draw;
  const els: React.ReactNode[] = [];
  els.push(k.line(X0, y, X1, y, { color: k.C.ink, w: 10, o: 0.18 }));
  els.push(k.line(X0, y, px, y, { color: k.C.ink, w: 10, p: 1 }));
  for (let i = 0; i <= nt; i++) {
    const x = X0 + L * i / Math.max(1, nt), te = Math.min(1, Math.max(0, (px - x) / 24 + 1));
    if (x <= px + 1) els.push(k.line(x, y - 16, x, y + 16, { color: k.C.ink, w: 6, o: te }));
  }
  const ee = c.p(0, 0.08, 'out');
  els.push(k.text(String(from), X0, y + 100, { anchor: 'middle', size: 44, o: ee }));
  els.push(k.text(String(to), X1, y + 100, { anchor: 'middle', size: 44, o: c.p(0.7, 0.82, 'out') }));
  let lit = 0;
  ms.forEach((m: any, i: number) => {
    const x = X0 + L * m.f, t0 = 0.04 + 0.76 * m.f;                    // lights up as the ribbon reaches it
    const e = c.p(t0, t0 + 0.07, 'slam'); if (e > 0.01) lit++;
    if (e < 0.01) return;
    const up = i % 2 === 0, ly = up ? y - 120 : y + 190;
    els.push(k.line(x, y, x, up ? ly + 14 : ly - 40, { color: col, w: 6, p: e }));
    els.push(k.dot(x, y, 20 * e, { fill: col }));
    els.push(k.circle(x, y, 20 * e, { color: k.C.ink, w: 6 }));
    els.push(k.text(m.label, x, ly, { size: 34, o: Math.min(1, e) }));
  });
  if (o.counter) {
    const ce = c.p(0.04, 0.12, 'out');
    els.push(k.shout(lit + ' / ' + ms.length, 800, 200, { size: 130, fill: col, o: ce }));
    els.push(k.text(typeof o.counter === 'string' ? o.counter : 'SO FAR', 800, 262, { size: 36, fill: k.C.muted, o: ce }));
  }
  return k.all(els);
});
