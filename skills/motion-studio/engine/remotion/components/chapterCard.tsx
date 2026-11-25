/** component: chapterCard
 *  The card every chapter opens with (the film runs it automatically from the scene's `card`): ONE big question or statement — the chapter's first sentence, spoken aloud while the card is shown — and one minimal drawn object. No chapter number, no tags, no film title: nothing else to read while listening. Fades out in its last 0.35 s into the animation that answers it.
 *  opts: text (required) · sub (the same question in the film's second on-screen language, drawn smaller in muted under it) · obj 'gold' · draw (set by scene(fn, { card }): the picture drawn in code, wins over art) · art (an asset name or data: URI to draw instead of obj) · art_ratio (width / height) · upper false (keep the sentence's own capitals) · accent 'red'|'green'|hex · max_size (largest question size as a share of the frame height, e.g. 0.1; default and upper limit 0.2) · grid {cols, rows, count, aisle, rot} (draw `art` as an exact grid of tiles, e.g. 3 rows of 6 seats with an aisle after seat 3, so the picture is the sum)
 *  concept title (the script's **Title:** line): heading · heading_sub (the word in the second language) · sum ('18 : 6 = 3') — shown INSTEAD of the question: the heading big, the word muted under it, the sum in the accent colour; the question is still spoken  (n, total, tags, film, sub_lang, heading_lang are accepted and ignored)
 *  demo: {"text":"Without gold, why would the world keep wanting dollars?","obj":"gold"}
 */
import React from 'react';
import { component } from '@motion';

const NAT: Record<string, [number, number]> = { bill: [530, 250], gold: [240, 100], barrel: [95, 140], institution: [320, 250], airliner: [400, 200], chip: [150, 150], ship: [400, 180], bond: [140, 96], coin: [52, 52], press: [220, 120], vault: [300, 300], factory: [280, 210], car: [220, 100], house: [220, 210], person: [70, 170] };

component('chapterCard', (c, k, o) => {
  const W = k.W, H = k.H, m = H * 0.1, acc = o.accent ? k.C[o.accent] || o.accent : k.C.red;
  const out = Math.min(1, Math.max(0, (c.T - c.lt) / 0.35));            // fade out in the last 0.35 s, revealing the first answering shot underneath
  const x0 = m + W * 0.01, top = m, bottom = H - m, tw = W * 0.6 - x0, th = bottom - top;
  const els: React.ReactNode[] = [
    <rect x={0} y={0} width={W} height={H} fill={k.C.paper} />,
    <path d={`M0 0h${W * 0.014}v${H}h${-W * 0.014}z`} fill={acc} />,
  ];
  if (o.heading) {                                                       // concept title: heading, its word in the second language, one worked sum
    const hw = o.upper === false ? o.heading : String(o.heading).toUpperCase(); let hs = H * 0.17, hl: string[] = [];
    for (; hs > 40; hs -= 3) { hl = k.wrap(hw, tw, hs, 'display'); if (hl.length <= 2 && hl.every((l) => k.measure(l, hs, 'display') <= tw) && hl.length * hs * 1.04 + hs * 1.6 <= th * 0.62) break; }
    const ws = Math.max(30, Math.round(hs * 0.42)), sumS = Math.min(H * 0.14, hs * 0.95);
    let y = top + (th - (hl.length * hs * 1.04 + (o.heading_sub ? ws * 1.5 : 0) + sumS * 1.9)) / 2;
    hl.forEach((l, i) => { const e = c.p(0.0 + i * 0.02, 0.06 + i * 0.02, 'out'); y += hs; els.push(k.g(k.shout(l, x0, y, { size: hs, anchor: 'start', fill: k.C.ink }), { y: (1 - e) * 30, o: Math.min(1, e * 1.4) })); y += hs * 0.04; });
    if (o.heading_sub) { const e = c.p(0.06, 0.14, 'out'); y += ws * 1.5; els.push(k.g(k.text(o.heading_sub, x0, y - ws * 0.2, { size: ws, anchor: 'start', fill: k.C.muted, face: 'body' }), { o: e })); }
    if (o.sum) { const e = c.p(0.12, 0.22, 'out'); y += sumS * 1.9; els.push(k.g(k.shout(o.sum, x0, y, { size: sumS, anchor: 'start', fill: acc }), { y: (1 - e) * 24, o: e })); }
  } else {
    const words = o.upper === false ? o.text : String(o.text).toUpperCase(); let size = H * Math.min(0.2, o.max_size || 0.2), lines: string[] = [], sl: string[] = [], ss = 0;
    const subH = () => (sl.length ? size * 0.35 + sl.length * ss * 1.2 : 0);
    for (; size > 30; size -= 3) {
      lines = k.wrap(words, tw, size, 'display');
      if (o.sub) { ss = Math.max(26, Math.round(size * 0.42)); sl = k.wrap(o.sub, tw, ss, 'body'); }
      if (lines.length * size * 1.04 + subH() <= th && lines.every((l) => k.measure(l, size, 'display') <= tw) && sl.every((l) => k.measure(l, ss, 'body') <= tw)) break;
    }
    let y = top + (th - lines.length * size * 1.04 - subH()) / 2;
    lines.forEach((l, i) => {
      const e = c.p(0.0 + i * 0.02, 0.05 + i * 0.02, 'slam');
      y += size; els.push(k.g(k.shout(l, x0, y, { size, anchor: 'start', fill: i === lines.length - 1 ? acc : k.C.ink }), { y: (1 - e) * 36, o: Math.min(1, e * 1.4) })); y += size * 0.04;
    });
    if (sl.length) {
      const e = c.p(0.06, 0.14, 'out'); y += size * 0.35;
      sl.forEach((l) => { y += ss * 1.2; els.push(k.g(k.text(l, x0, y - ss * 0.2, { size: ss, anchor: 'start', fill: k.C.muted, face: 'body' }), { o: e })); });
    }
  }
  if (o.art && o.grid) {                                                 // the picture IS the sum: cols x rows tiles (count may stop early), an aisle gap after column `aisle`, tiles appear one by one
    const g = o.grid, cols = g.cols || 1, rows = g.rows || 1, n = g.count || cols * rows, r = o.art_ratio || 1, bx = W * 0.62, bw = W - bx - m, href = k.src(o.art);
    const gapF = 0.14, aisF = g.aisle ? 0.7 : 0, rowsH = Math.ceil(n / cols);
    const tiw = Math.min((bw * 0.94) / (cols + (cols - 1) * gapF + aisF), (th * 0.86 * r) / (rowsH + (rowsH - 1) * gapF)), tih = tiw / r;
    const gw = cols * tiw + (cols - 1) * tiw * gapF + aisF * tiw, gh = rowsH * tih + (rowsH - 1) * tih * gapF, gx = bx + (bw - gw) / 2, gy = top + (th - gh) / 2;
    for (let q = 0; q < n; q++) {
      const col = q % cols, row = Math.floor(q / cols), e = c.p(0.04 + (0.3 * q) / Math.max(1, n), 0.1 + (0.3 * q) / Math.max(1, n), 'out');
      const x = gx + col * tiw * (1 + gapF) + (g.aisle && col >= g.aisle ? aisF * tiw : 0), y = gy + row * tih * (1 + gapF), cx = x + tiw / 2, cy = y + tih / 2;
      els.push(k.g(<image href={href} x={x} y={y} width={tiw} height={tih} preserveAspectRatio="xMidYMid meet" transform={g.rot ? `rotate(${g.rot} ${cx} ${cy})` : undefined} />, { o: e, s: 0.92 + 0.08 * e, pivot: [cx, cy] }));
    }
  } else if (o.draw) {                                                   // the scene draws the card's picture in code (scene(fn, { card }))
    const bx = W * 0.62, bw = W - bx - m, e = c.p(0.04, 0.12, 'slam'), cx = bx + bw / 2, cy = top + th / 2;
    els.push(k.g(o.draw(k, cx, cy, bw * 0.92, th * 0.92), { s: 0.9 + 0.1 * e, pivot: [cx, cy], o: e }));
  } else if (o.art) {
    const bx = W * 0.62, bw = W - bx - m, e = c.p(0.04, 0.12, 'slam'), r = o.art_ratio || 0.56, iw = Math.min(bw * 0.92, th * 0.92 * r), ih = iw / r, cx = bx + bw / 2, cy = top + th / 2;
    els.push(k.g(<image href={k.src(o.art)} x={cx - iw / 2} y={cy - ih / 2} width={iw} height={ih} preserveAspectRatio="xMidYMid meet" />, { s: 0.9 + 0.1 * e, pivot: [cx, cy], o: e }));
  } else if (o.obj && NAT[o.obj] && k.obj[o.obj]) {
    const n = NAT[o.obj], bx = W * 0.62, bw = W - bx - m, fitS = Math.min((bw * 0.9) / n[0], (th * 0.9) / n[1]), e = c.p(0.04, 0.12, 'slam');
    els.push(k.g(k.obj[o.obj](bx + bw / 2, top + th / 2, fitS), { s: 0.9 + 0.1 * e, pivot: [bx + bw / 2, top + th / 2], o: e }));
  }
  return k.g(els, { o: out });
});
