/** component: pointBanner
 *  The plain-language POINT of the sentence being spoken, in a strip along the bottom (the film draws it itself from the scene's points.json). One short statement, at most two lines, so a viewer who is not listening still gets the argument. Scene drawings keep above y=770.
 *  opts: text (required) · sub (the same point in the film's second on-screen language: one line under it, smaller and softer) · i (point number) · n (points in the scene)
 *  demo: {"text":"US national debt passed $40 trillion in August 2026","i":2,"n":6}
 */
import React from 'react';
import { component } from '@motion';

component('pointBanner', (c, k, o) => {
  const W = k.W, H = k.H, h = H * 0.125, y0 = H - h - 14, x0 = 24, w = W - 48, pad = 22, numW = h * 0.62;
  const e = c.p(0, Math.min(0.5, 0.3 / c.T), 'out');                     // slides up over 0.3 s
  const text: string = o.text, maxW = w - numW - pad * 2 - 12;
  let size = 46, lines: string[] = [text], ss = 0;
  const sub: string[] = o.sub ? [o.sub] : [];
  if (sub.length) {                                                      // two languages: one line each, the second smaller
    for (size = 42; size > 22; size -= 2) { ss = Math.round(size * 0.82); lines = [text]; if (k.measure(text, size, 'body') <= maxW && k.measure(o.sub, ss, 'body') <= maxW) break; }
    if (k.measure(text, size, 'body') > maxW) lines = k.wrap(text, maxW, size, 'body').slice(0, 1);
  } else {
    for (; size > 24; size -= 2) { lines = k.wrap(text, maxW, size, 'body'); if (lines.length <= 2 && lines.every((l) => k.measure(l, size, 'body') <= maxW)) break; }
  }
  const els: React.ReactNode[] = [
    <path d={`M${x0 + 8} ${y0 + 8}h${w}v${h}h${-w}z`} fill={k.C.ink} opacity={0.18} />,
    <path d={`M${x0} ${y0}h${w}v${h}h${-w}z`} fill={k.C.ink} />,
    <path d={`M${x0} ${y0}h${numW}v${h}h${-numW}z`} fill={k.C.red} />,
    k.text(String(o.i || ''), x0 + numW / 2, y0 + h / 2 + 16, { size: 46, fill: k.C.paper, face: 'display' }),
  ];
  if (sub.length) {
    const gap = 10, tot = size + gap + ss, ty = y0 + (h - tot) / 2 + size * 0.8;
    els.push(k.text(lines[0], x0 + numW + pad, ty, { size, anchor: 'start', fill: k.C.paper }));
    els.push(k.text(sub[0], x0 + numW + pad, ty + gap + ss, { size: ss, anchor: 'start', fill: k.C.paper, o: 0.78 }));
  } else {
    const ty = y0 + h / 2 - ((lines.length - 1) * size * 1.15) / 2 + size * 0.34;
    lines.forEach((l, j) => els.push(k.text(l, x0 + numW + pad, ty + j * size * 1.15, { size, anchor: 'start', fill: k.C.paper })));
  }
  return k.g(els, { y: (1 - e) * 60, o: e });
});
