/** component: quote
 *  Full-frame ink card with a white quote that types in (word-wrapped, centred) and an attribution that fades in after; holds.
 *  opts: text (required) · by '' (attribution) · size 64 (quote font px; shrinks automatically if the quote is long) · width 1180 (wrap width) · color 'ink'|… card colour
 *  demo: {"text":"Money is a tool, not a goal.","by":"a wise teacher"}
 */
import React from 'react';
import { component } from '@motion';

component('quote', (c, k, o) => {
  const text = String(o.text || ''), by = o.by || '', wrapW = o.width || 1180;
  const card = o.color ? k.C[o.color] || o.color : k.C.ink, white = '#FFFFFF';
  let size = o.size || 64, lines: string[];
  const wrap = (sz: number) => {           // greedy word wrap using Archivo-bold average glyph width ~0.56em (+2px letter-spacing)
    const cw = sz * 0.56 + 2, max = Math.max(8, Math.floor(wrapW / cw)), out: string[] = []; let cur = '';
    text.split(/\s+/).forEach((w) => { if (cur && (cur + ' ' + w).length > max) { out.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w; });
    if (cur) out.push(cur); return out;
  };
  lines = wrap(size);
  while (lines.length > 1 && lines.length * size * 1.3 > 460 && size > 30) { size -= 4; lines = wrap(size); }
  const lh = size * 1.3, blockH = lines.length * lh, byH = by ? 90 : 0;
  const y0 = 450 - (blockH + byH) / 2 + size * 0.9;
  const cardIn = c.p(0, 0.08, 'out');
  const els: React.ReactNode[] = [k.rect(-400, -300, 2400, 1500, { fill: card, w: 0, o: cardIn })];
  const total = lines.reduce((a, l) => a + l.length, 0), shown = Math.round(total * c.p(0.08, 0.62, 'linear'));
  // big open-quote mark, a fixed decoration above the block
  els.push(k.text('“', 800, y0 - size * 1.1, { size: size * 2.2, face: 'display', fill: k.C.gold, o: c.p(0.02, 0.12, 'out') }));
  let left = shown;
  lines.forEach((l, i) => {                         // hidden tail keeps the full line centred while it types
    const n = Math.min(l.length, Math.max(0, left)); left -= l.length;
    if (n > 0) els.push(<text x={800} y={(y0 + i * lh).toFixed(1)} textAnchor="middle" fontFamily="Archivo, 'Helvetica Neue', Arial, sans-serif" fontWeight={700} fontSize={size} letterSpacing={2} fill={white}>{l.slice(0, n)}<tspan fillOpacity={0}>{l.slice(n)}</tspan></text>);
  });
  if (by) {
    const e = c.p(0.66, 0.78, 'out');
    els.push(k.line(740, y0 + blockH - size * 0.4, 860, y0 + blockH - size * 0.4, { w: 5, color: k.C.gold, p: e }));
    els.push(k.text('— ' + by, 800, y0 + blockH + 50, { size: Math.max(28, size * 0.5), fill: k.C.gold, w: 600, o: e }));
  }
  return k.all(els);
});
