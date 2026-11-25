/** component: tiles
 *  1–4 labelled figure tiles side by side: a drawing, a counting-up value and what it measures. For "three numbers that tell the story".
 *  opts: items [{label,value,obj?,prefix?,suffix?,dec?,color?:'green'|'red'|'ink'}] (label ≤4 words: WHAT the value measures) · title '' (≤4 words)
 *  demo: {"items":[{"label":"US NATIONAL DEBT","value":40,"prefix":"$","suffix":"T","obj":"bond","color":"red"},{"label":"HELD BY FOREIGNERS","value":9.3,"prefix":"$","suffix":"T","dec":1,"obj":"vault","color":"green"}],"title":"AUGUST 2026"}
 */
import React from 'react';
import { component } from '@motion';

const NAT: Record<string, [number, number]> = { bill: [530, 250], gold: [240, 100], barrel: [95, 140], institution: [320, 250], airliner: [400, 200], chip: [150, 150], ship: [400, 180], bond: [140, 96], coin: [52, 52], press: [220, 120], vault: [300, 300], factory: [280, 210], car: [220, 100], house: [220, 210], person: [70, 170] };

component('tiles', (c, k, o) => {
  const I: any[] = (o.items || []).slice(0, 4), m = I.length, gap = 40, w = Math.min(400, (1440 - gap * (m - 1)) / m), h = 470, x0 = 800 - (w * m + gap * (m - 1)) / 2, y0 = 150;
  const els: React.ReactNode[] = [];
  if (o.title) els.push(k.text(o.title.toUpperCase(), 800, 100, { size: 40, fill: k.C.muted }));
  I.forEach((it, i) => {
    const e = c.p(i * 0.16, i * 0.16 + 0.12, 'slam'), v = c.p(i * 0.16 + 0.08, i * 0.16 + 0.5, 'out'), x = x0 + i * (w + gap), col = it.color ? (k.C[it.color] || it.color) : k.C.ink;
    const g: React.ReactNode[] = [
      <path d={`M${x + 12} ${y0 + 12}h${w}v${h}h${-w}z`} fill={k.C.ink} />,
      <path d={`M${x} ${y0}h${w}v${h}h${-w}z`} fill="#FBEBCB" stroke={k.C.ink} strokeWidth={7} />,
    ];
    if (it.obj && k.obj[it.obj]) { const nat = NAT[it.obj] || [120, 120]; g.push(k.obj[it.obj](x + w / 2, y0 + 105, Math.min(130 / nat[0], 110 / nat[1]))); }
    const val = (it.prefix || '') + (it.value * v).toFixed(it.dec || 0).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (it.suffix || '');
    g.push(k.shout(val, x + w / 2, y0 + 285, { size: k.fit(val, w - 40, 120, 'display'), fill: col }));
    const lines = k.wrap((it.label || '').toUpperCase(), w - 40, 34, 'body').slice(0, 2);
    lines.forEach((l, j) => g.push(k.text(l, x + w / 2, y0 + 360 + j * 42, { size: 34, fill: k.C.ink })));
    els.push(k.g(g, { s: 0.88 + 0.12 * e, pivot: [x + w / 2, y0 + h / 2], o: e }));
  });
  return k.all(els);
});
