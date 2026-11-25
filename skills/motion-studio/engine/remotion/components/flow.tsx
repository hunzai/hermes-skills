/** component: flow
 *  A labelled diagram of WHO does WHAT to WHOM: named actors (a drawing + a name) joined by arrows that carry a verb and optionally a figure, with small items travelling along each arrow. The workhorse for "A pays B", "B lends to C", "oil is bought with dollars".
 *  opts: actors [{id,label,obj?,at?:[x,y]}] (2–6; obj is a shared drawing: bill gold barrel institution airliner chip ship bond coin press vault factory car house person; without obj a labelled box) · links [{from,to,label,value?,item?,color?:'red'|'green'|'ink'}] (each appears in order) · title '' (≤4 words, top)
 *  demo: {"actors":[{"id":"us","label":"US","obj":"institution"},{"id":"jp","label":"JAPAN","obj":"factory"}],"links":[{"from":"jp","to":"us","label":"SELLS CARS","item":"car"},{"from":"us","to":"jp","label":"PAYS IN DOLLARS","item":"bill","color":"green"}],"title":"TRADE"}
 */
import React from 'react';
import { component } from '@motion';
import type { Kit } from '@motion';

const NAT: Record<string, [number, number]> = { bill: [530, 250], gold: [240, 100], barrel: [95, 140], institution: [320, 250], airliner: [400, 200], chip: [150, 150], ship: [400, 180], bond: [140, 96], coin: [52, 52], press: [220, 120], vault: [300, 300], factory: [280, 210], car: [220, 100], house: [220, 210], person: [70, 170] };
const lcol = (k: Kit, c?: string) => (c === 'red' ? k.C.red : c === 'green' ? k.C.green : k.C.ink);

component('flow', (c, k, o) => {
  const A: any[] = o.actors || [], L: any[] = o.links || [], n = A.length, cx = 800, cy = o.cy || 380;
  const pos: [number, number][] = A.map((a, i) => {
    if (a.at) return a.at;
    if (n === 1) return [cx, cy];
    if (n === 2) return [i ? 1200 : 400, cy];
    if (n === 3) return ([[300, cy + 60], [800, cy - 130], [1300, cy + 60]] as [number, number][])[i];
    const ang = -Math.PI / 2 + (2 * Math.PI * i) / n; return [cx + 540 * Math.cos(ang), cy + 215 * Math.sin(ang)];
  });
  const idx = (id: string) => A.findIndex((a) => a.id === id);
  const els: React.ReactNode[] = [];
  if (o.title) els.push(k.text(o.title.toUpperCase(), 800, 78, { size: 40, fill: k.C.muted }));
  // arrows first (under the actors); their labels are drawn last so nothing travels over them
  const labels: any[] = [];
  L.forEach((l, i) => {
    const a = idx(l.from), b = idx(l.to); if (a < 0 || b < 0) return;
    const t0 = 0.16 + (i * 0.62) / Math.max(1, L.length), e = c.p(t0, t0 + 0.12, 'out'); if (e <= 0) return;
    const [x1, y1] = pos[a], [x2, y2] = pos[b], dx = x2 - x1, dy = y2 - y1, d = Math.hypot(dx, dy) || 1, ux = dx / d, uy = dy / d, nx = -uy, ny = ux;
    const both = L.some((m) => m.from === l.to && m.to === l.from), off = both ? 30 : 0, r = 100;
    const sx = x1 + ux * r + nx * off, sy = y1 + uy * r + ny * off, ex = x2 - ux * (r + 6) + nx * off, ey = y2 - uy * (r + 6) + ny * off, col = lcol(k, l.color);
    els.push(k.line(sx, sy, sx + (ex - sx) * e, sy + (ey - sy) * e, { color: col, w: 8 }));
    if (e >= 1) {
      els.push(k.poly([[ex, ey], [ex - ux * 30 + nx * 17, ey - uy * 30 + ny * 17], [ex - ux * 30 - nx * 17, ey - uy * 30 - ny * 17]], { close: true, fill: col, color: col, w: 3 }));
      if (l.item && k.obj[l.item]) {                     // items travel along the arrow
        const nat = NAT[l.item] || [100, 100], sc = Math.min(54 / nat[0], 54 / nat[1]);
        for (let j = 0; j < 3; j++) { const u = (c.lt * 0.35 + j / 3) % 1, px = sx + (ex - sx - ux * 34) * u, py = sy + (ey - sy - uy * 34) * u; els.push(k.obj[l.item](px, py, sc)); }
      }
      labels.push({ sx, sy, ex, ey, nx, ny, off, l, col });
    }
  });
  labels.forEach(({ sx, sy, ex, ey, nx, ny, off, l, col }) => {
    const both = off !== 0, mx = (sx + ex) / 2 + nx * (both ? 62 : 34), my = (sy + ey) / 2 + ny * (both ? 62 : 34), txt = (l.label || '') + (l.value ? ' · ' + l.value : ''), sz = k.fit(txt, 380, 34, 'body', 20), w = k.measure(txt, sz, 'body') + 24;
    els.push(<path d={`M${mx - w / 2} ${my - sz * 0.9}h${w}v${sz * 1.35}h${-w}z`} fill={k.C.paper} opacity={0.95} />);
    els.push(k.text(txt, mx, my + sz * 0.15, { size: sz, fill: col }));
  });
  A.forEach((a, i) => {
    const [x, y] = pos[i], e = c.p(i * 0.05, i * 0.05 + 0.1, 'slam'), s = 0.85 + 0.15 * e;
    const g: React.ReactNode[] = [];
    if (a.obj && k.obj[a.obj]) { const nat = NAT[a.obj] || [120, 120]; g.push(k.obj[a.obj](x, y - 14, Math.min(150 / nat[0], 130 / nat[1]))); }
    else { g.push(<path d={`M${x - 105} ${y - 45}h210v90h-210z`} fill="#FBEBCB" stroke={k.C.ink} strokeWidth={7} />); }
    const lab = (a.label || '').toUpperCase(), sz = k.fit(lab, 260, 36, 'body', 18);
    g.push(k.text(lab, x, y + (a.obj ? 100 : 10), { size: sz, fill: k.C.ink }));
    els.push(k.g(g, { s, pivot: [x, y], o: e }));
  });
  return k.all(els);
});
