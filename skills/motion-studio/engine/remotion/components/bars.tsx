/** component: bars
 *  Horizontal comparison bars growing from the left, proportional to value, label above each; optional red hatched GAP segment + bracket + label between the first two.
 *  opts: items [{label,value,color}] · unit '' (suffix on value) · dec (default: as many decimals as the values have) · gap false|true|'label' (true = auto "value difference") · y 450 (centre of the block) · colors 'ink'|'green'|'red'|'gold'|hex
 *  demo: {"items":[{"label":"WHAT IT COSTS","value":84,"color":"green"},{"label":"WHAT IT PAYS","value":52,"color":"ink"}],"unit":"%","gap":"THE GAP"}
 */
import React from 'react';
import { component } from '@motion';

component('bars', (c, k, o) => {
  const items: any[] = (o.items && o.items.length ? o.items : [{ label: 'FIRST', value: 80, color: 'green' }, { label: 'SECOND', value: 50, color: 'ink' }]);
  const n = items.length, X0 = 240, W = 1120, H = n > 3 ? 56 : 86, unit = o.unit || '', dec = o.dec != null ? o.dec : Math.max(0, ...items.map((it) => ((String(it.value).split('.')[1]) || '').length));
  const max = Math.max(...items.map((i) => +i.value), 1e-9), sc = W / max;
  const hasGap = !!o.gap && n >= 2 && items[0].value !== items[1].value;
  const pitch = n === 2 ? 208 : Math.min(150, 520 / Math.max(1, n - 1)), cy = o.y || 450;
  const top = cy - (n - 1) * pitch / 2 - (hasGap && n === 2 ? 60 : 0) - H / 2;
  const fmt = (v: number) => (+v).toFixed(dec).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + unit;
  const col = (i: any) => (i.color ? (k.C[i.color] ? i.color : i.color) : 'ink');
  const hatch = (i: any) => { const cc = col(i); return k.hatch(cc); };
  const stroke = (i: any) => k.C[col(i)] || col(i);
  const els: React.ReactNode[] = [];
  items.forEach((it, i) => {
    const y = top + i * pitch, a = 0.04 + i * 0.1, e = c.p(a, a + 0.34, 'out');
    const len = it.value * sc * e, lab = c.p(a - 0.02, a + 0.1, 'out');
    els.push(k.text(it.label, X0, y - 22, { anchor: 'start', size: 36, o: lab }));
    if (len > 3) {
      els.push(k.rect(X0, y, len, H, { fill: hatch(it), color: stroke(it), w: 8 }));
      els.push(k.rect(X0, y, len, H, { color: k.C.ink, w: 8 }));
    }
    const inGap = hasGap && i < 2 && it.value < items[i ? 0 : 1].value;   // shorter bar of the gap pair: value sits inside, the gap owns the right side
    if (e > 0.02) els.push(k.text(fmt(it.value * e), inGap ? X0 + len - 16 : Math.min(X0 + len + 18, 1560), y + H / 2 + 14, { anchor: inGap ? 'end' : 'start', size: 40, fill: k.C.ink, o: Math.min(1, e * 2) }));
  });
  if (hasGap) {
    const a = items[0], b = items[1], hi = Math.max(a.value, b.value), lo = Math.min(a.value, b.value);
    const ri = a.value >= b.value ? 1 : 0, y = top + ri * pitch;
    const gx0 = X0 + lo * sc, gx1 = X0 + hi * sc, ge = c.p(0.58, 0.72, 'out');
    if (ge > 0.02) {
      const w = (gx1 - gx0) * ge;
      els.push(k.rect(gx0, y, w, H, { fill: k.hatch('red'), color: k.C.red, w: 8 }));
      const by = Math.max(top + pitch * (n === 2 ? 1 : ri) + H + 34, y + H + 34), be = c.p(0.72, 0.84, 'out');
      els.push(k.line(gx0, by, gx1, by, { color: k.C.red, p: be, w: 8 }));
      els.push(k.line(gx0, by - 14, gx0, by + 14, { color: k.C.red, p: be, w: 8 }));
      els.push(k.line(gx1, by - 14, gx1, by + 14, { color: k.C.red, p: be, w: 8 }));
      const lt = typeof o.gap === 'string' ? o.gap : fmt(hi - lo) + ' GAP', fe = c.p(0.84, 0.94, 'out');
      els.push(k.text(lt, (gx0 + gx1) / 2, by + 62, { size: 44, fill: k.C.red, o: fe }));
    }
  }
  return k.all(els);
});
