/** component: poster_main
 *  Social still that states everything the film is about: the film's title big on the left and 4-7 main points (a short key + a 2-5 word label each) as a numbered list on the right. For the one `main` image of a film.
 *  opts: title ['LINE 1','LINE 2',…] (required) · points [{k:'1944',t:'PEGGED TO GOLD'},…] (required, 4–7) · kicker '' · accent 'red'|'green'|hex · cta ''
 *  demo: {"title":["AMERICA'S","BIGGEST","EXPORT:","THE DOLLAR"],"kicker":"THE STORY IN 6 STEPS","accent":"red","points":[{"k":"1944","t":"DOLLAR PEGGED TO GOLD"},{"k":"1971","t":"NIXON ENDS THE GOLD SWAP"},{"k":"1974","t":"OIL SOLD FOR DOLLARS"},{"k":"1980s","t":"JAPAN LENDS TO THE US"},{"k":"POWER","t":"SWIFT · FREEZES · IMF VETO"},{"k":"24","t":"IMF PROGRAMMES FOR PAKISTAN"}],"cta":"THE FULL STORY"}
 */
/** component: poster_fact
 *  Social still for one fact: a giant figure, what it measures, one minimal drawn object, and ONE question in a band along the bottom.
 *  opts: stat (required, e.g. '$9.3T') · label (what the figure is, wraps to ≤3 lines) · question (required) · kicker '' · accent 'red'|'green'|hex · illus {obj:'bond',scale:1,dx:0,dy:0}
 *  demo: {"stat":"$9.3T","label":"OF US DEBT IS HELD BY FOREIGNERS","question":"Could America still borrow trillions if it couldn't print the money to repay?","kicker":"AUGUST 2026","accent":"green","illus":{"obj":"bond"}}
 */
/** component: poster_thumb
 *  Social still (not for films): 16:9 thumbnail — kicker, 2–4 line headline fitted to the left, optional stat badge, and an illustration card on the right (a film frame or a shared object).
 *  opts: headline ['LINE 1','LINE 2',…] (required, few words; sized to fit the column and height) · accent 'red'|'green'|hex (colours the last headline line) · kicker '' · stat {value,label} · illus {frame:'/abs/path.png', crop:[x,y,w,h] fractions of the frame} or {obj:'bill',scale:1,dx:0,dy:0} (scale 1 = fills the card) · cta '' (bottom-left strip)
 *  demo: {"headline":["WHO","PRINTS","THE WORLD'S","MONEY?"],"accent":"red","kicker":"THE DOLLAR, EXPLAINED","stat":{"value":"$900B","label":"US TRADE DEFICIT, 2025"},"illus":{"obj":"bill"},"cta":"FULL FILM · 12:55"}
 */
/** component: poster_stat
 *  Social still for square or vertical feeds: kicker, one huge number fitted to the width, its label, an illustration, a question line and a call-to-action bar.
 *  opts: stat (required, e.g. '$900B') · label '' · kicker '' · question '' · cta '' · accent 'green'|'red'|hex · illus {frame:'/abs/path.png', crop:[x,y,w,h] fractions of the frame} or {obj:'barrel',scale:1,dx:0,dy:0}
 *  demo: {"stat":"57%","label":"OF THE WORLD'S CENTRAL-BANK SAVINGS ARE HELD IN DOLLARS","kicker":"SLIPPING FROM 71% IN 1999","question":"For how long?","cta":"WATCH THE FULL FILM","accent":"green","illus":{"obj":"gold"}}
 */
/** component: poster_question
 *  Social still for any feed: one big question wrapped and fitted, an illustration and a call-to-action bar.
 *  opts: question (required) · kicker '' · cta '' · accent 'red'|'green'|hex · illus {frame:'/abs/path.png', crop:[x,y,w,h] fractions of the frame} or {obj:'house',scale:1,dx:0,dy:0}
 *  demo: {"question":"Who controls the money, controls the world?","kicker":"ONE QUESTION","cta":"WATCH THE FULL FILM","accent":"red","illus":{"obj":"vault"}}
 */
import React from 'react';
import { component } from '@motion';
import type { Kit } from '@motion';

// natural drawn size [w,h] of each shared object, so a poster can scale it to fit its box
const NAT: Record<string, [number, number]> = { bill: [530, 250], gold: [240, 100], barrel: [95, 140], institution: [320, 250], airliner: [400, 200], chip: [150, 150], ship: [400, 180], bond: [140, 96], coin: [52, 52], press: [220, 120], vault: [300, 300], factory: [280, 210], car: [220, 100], house: [220, 210], person: [70, 170] };
const col = (k: Kit, c: string | undefined, d: string) => (c ? k.C[c] || c : d);
// illustration inside a box [x,y,w,h]: a bordered card with a film frame, or a shared object on paper
function illus(k: Kit, o: any, x: number, y: number, w: number, h: number): React.ReactNode {
  if (!o) return null;
  const els: React.ReactNode[] = [
    <path d={`M${x + 14} ${y + 14}h${w}v${h}h${-w}z`} fill={k.C.ink} />,
    <path d={`M${x} ${y}h${w}v${h}h${-w}z`} fill="#FBEBCB" stroke={k.C.ink} strokeWidth={8} />,
  ];
  if (o.frame) {
    // crop = [x, y, w, h] as fractions of the 16:9 frame; the crop's centre is scaled to cover the card
    const cr = o.crop || [0, 0, 1, 1], sc = Math.max(w / (cr[2] * 1920), h / (cr[3] * 1080)), iw = 1920 * sc, ih = 1080 * sc;
    const ix = x + w / 2 - (cr[0] + cr[2] / 2) * iw, iy = y + h / 2 - (cr[1] + cr[3] / 2) * ih;
    els.push(<defs><clipPath id="posterclip"><path d={`M${x} ${y}h${w}v${h}h${-w}z`} /></clipPath></defs>);
    els.push(<image href={k.src(o.frame)} x={ix} y={iy} width={iw} height={ih} preserveAspectRatio="none" clipPath="url(#posterclip)" />);
    els.push(<path d={`M${x} ${y}h${w}v${h}h${-w}z`} fill="none" stroke={k.C.ink} strokeWidth={8} />);
  } else if (o.obj) {
    const n = NAT[o.obj] || [200, 200], fitS = Math.min((w * 0.82) / n[0], (h * 0.82) / n[1]);
    els.push(k.obj[o.obj](x + w / 2 + (o.dx || 0), y + h / 2 + (o.dy || 0), fitS * (o.scale || 1)));   // scale 1 = fills the box
  }
  return k.all(els);
}
function strip(k: Kit, text: string, y: number, h: number, fill: string, color: string): React.ReactNode {
  if (!text) return null;
  return k.all([
    <path d={`M0 ${y}h${k.W}v${h}h${-k.W}z`} fill={fill} />,
    k.text(text, k.W / 2, y + h / 2 + k.fit(text, k.W * 0.86, h * 0.5, 'body') * 0.35, { size: k.fit(text, k.W * 0.86, h * 0.5, 'body'), fill: color }),
  ]);
}

component('poster_thumb', (c, k, o) => {
  const W = k.W, H = k.H, m = W * 0.045, acc = col(k, o.accent, k.C.red), left = W * 0.52, els: React.ReactNode[] = [];
  let y = m + H * 0.03;
  if (o.kicker) { const s = Math.min(k.fit(o.kicker, left - m, H * 0.05, 'body'), H * 0.05); els.push(k.text(o.kicker, m, y + s, { size: s, anchor: 'start', fill: k.C.muted })); y += s * 1.9; }
  const vs = o.stat ? k.fit(o.stat.value, W * 0.24, H * 0.14, 'display') : 0, bh = vs * 1.35, by = H * 0.9 - bh - 16;
  const lines: string[] = o.headline, bottomLimit = o.stat ? by - H * 0.03 : H * 0.88, size = Math.min(...lines.map((l) => k.fit(l, left - m, H * 0.2, 'display')), H * 0.2, (bottomLimit - y) / (lines.length * 1.07));
  lines.forEach((l, i) => { y += size * 1.0; els.push(k.shout(l, m, y, { size, anchor: 'start', fill: i === lines.length - 1 ? acc : k.C.ink })); y += size * 0.06; });
  if (o.stat) {
    const ls = k.fit(o.stat.label, left - m - W * 0.27, H * 0.055, 'body', 14), bw = k.measure(o.stat.value, vs, 'display') + 44;
    els.push(<path d={`M${m} ${by}h${bw}v${bh}h${-bw}z`} fill={acc} stroke={k.C.ink} strokeWidth={7} />);
    els.push(k.shout(o.stat.value, m + 22, by + bh * 0.8, { size: vs, anchor: 'start', fill: k.C.paper }));
    els.push(k.text(o.stat.label, m + bw + 22, by + bh * 0.58, { size: ls, anchor: 'start', fill: k.C.ink }));
  }
  els.push(illus(k, o.illus, left + m * 0.6, m, W - left - m * 1.6 - 14, H - 2 * m - H * 0.1 - 14));
  els.push(strip(k, o.cta, H - H * 0.1, H * 0.1, k.C.ink, k.C.paper));
  return k.all(els);
});

component('poster_stat', (c, k, o) => {
  const W = k.W, H = k.H, m = W * 0.06, acc = col(k, o.accent, k.C.green), tall = H > W * 1.2, els: React.ReactNode[] = [];
  let y = m;
  if (o.kicker) { const s = k.fit(o.kicker, W - 2 * m, H * 0.034, 'body', 14); y += s; els.push(k.text(o.kicker, W / 2, y, { size: s, fill: k.C.muted })); y += s * 0.9; }
  const ss = k.fit(o.stat, W - 2 * m, H * (tall ? 0.2 : 0.3), 'display'); y += ss * 0.95; els.push(k.shout(o.stat, W / 2, y, { size: ss, fill: acc })); y += ss * 0.12;
  if (o.label) { const ls = Math.min(H * 0.04, W * 0.05); k.wrap(o.label, W - 2 * m, ls).forEach((l) => { y += ls * 1.25; els.push(k.text(l, W / 2, y, { size: ls })); }); }
  const barH = H * 0.1, qH = o.question ? H * 0.09 : 0, top = y + H * 0.04, bottom = H - barH - qH - H * 0.03;
  els.push(illus(k, o.illus, m, top, W - 2 * m - 14, Math.max(H * 0.2, bottom - top - 14)));
  if (o.question) { const s = k.fit(o.question, W - 2 * m, H * 0.05, 'body', 16); els.push(k.text(o.question, W / 2, H - barH - qH * 0.35, { size: s, fill: k.C.ink })); }
  els.push(strip(k, o.cta, H - barH, barH, k.C.ink, k.C.paper));
  return k.all(els);
});

component('poster_question', (c, k, o) => {
  const W = k.W, H = k.H, m = W * 0.07, acc = col(k, o.accent, k.C.red), barH = H * 0.1, els: React.ReactNode[] = [];
  let y = m;
  if (o.kicker) { const s = k.fit(o.kicker, W - 2 * m, H * 0.036, 'body', 14); y += s; els.push(k.text(o.kicker, W / 2, y, { size: s, fill: acc })); y += s * 0.8; }
  const words = String(o.question).toUpperCase(); let size = H * 0.13, lines: string[] = [];
  for (; size > 30; size -= 4) { lines = k.wrap(words, W - 2 * m, size, 'display'); if (lines.length * size * 1.08 < H * 0.38 && lines.every((l) => k.measure(l, size, 'display') <= W - 2 * m)) break; }
  lines.forEach((l, i) => { y += size * 1.02; els.push(k.shout(l, W / 2, y, { size, fill: i === lines.length - 1 ? acc : k.C.ink })); });
  const top = y + H * 0.05, bottom = H - barH - H * 0.04;
  els.push(illus(k, o.illus, m, top, W - 2 * m - 14, Math.max(H * 0.18, bottom - top - 14)));
  els.push(strip(k, o.cta, H - barH, barH, k.C.ink, k.C.paper));
  return k.all(els);
});

component('poster_main', (c, k, o) => {
  const W = k.W, H = k.H, m = H * 0.07, acc = col(k, o.accent, k.C.red), pts: any[] = o.points.slice(0, 7);
  const els: React.ReactNode[] = [<path d={`M0 0h${W * 0.014}v${H}h${-W * 0.014}z`} fill={acc} />];
  const lx = m + W * 0.01, lw = W * 0.37, title: string[] = o.title;
  let y = m;
  if (o.kicker) { const s = Math.min(k.fit(o.kicker, lw, H * 0.045, 'body'), H * 0.045); y += s; els.push(k.text(o.kicker, lx, y, { size: s, anchor: 'start', fill: acc })); y += s * 1.1; }
  const size = Math.min(...title.map((l) => k.fit(l, lw, H * 0.2, 'display')), H * 0.17, (H - m - y - H * 0.08) / (title.length * 1.06));
  title.forEach((l, i) => { y += size; els.push(k.shout(l, lx, y, { size, anchor: 'start', fill: i === title.length - 1 ? acc : k.C.ink })); y += size * 0.06; });
  if (o.cta) { const cs = Math.min(H * 0.036, W * 0.03); els.push(k.text(String(o.cta).toUpperCase(), lx, H - m * 0.7, { size: cs, anchor: 'start', fill: k.C.muted })); }
  const rx = W * 0.46, rw = W - rx - m, top = m, bot = H - m, rh = Math.min((bot - top) / pts.length, H * 0.16);
  const y0 = top + (bot - top - rh * pts.length) / 2;
  const ks = Math.min(rh * 0.36, W * 0.032), kw = Math.max(...pts.map((p) => k.measure(String(p.k).toUpperCase(), ks, 'body'))) + ks * 1.3;
  const ts = Math.min(...pts.map((p) => k.fit(String(p.t).toUpperCase(), rw - kw - ks, rh * 0.5, 'body', 12)), rh * 0.4);
  pts.forEach((p, i) => {
    const ry = y0 + i * rh, cy = ry + rh / 2;
    els.push(<path d={`M${rx} ${ry + rh * 0.12}h${kw}v${rh * 0.76}h${-kw}z`} fill={k.C.ink} />);
    els.push(k.text(String(p.k).toUpperCase(), rx + kw / 2, cy + ks * 0.35, { size: ks, fill: k.C.paper }));
    els.push(k.text(String(p.t).toUpperCase(), rx + kw + ks * 0.8, cy + ts * 0.35, { size: ts, anchor: 'start', fill: k.C.ink }));
    if (i < pts.length - 1) els.push(<path d={`M${rx} ${ry + rh}h${rw}`} stroke={k.C.muted} strokeWidth={2} opacity={0.5} />);
  });
  return k.all(els);
});

component('poster_fact', (c, k, o) => {
  const W = k.W, H = k.H, m = Math.min(W, H) * 0.07, acc = col(k, o.accent, k.C.green), wide = W > H * 1.3;
  const els: React.ReactNode[] = [<path d={`M0 0h${W * 0.014}v${H}h${-W * 0.014}z`} fill={acc} />];
  const qb = H * (wide ? 0.27 : 0.2), tx = m + W * 0.01, tw = wide ? W * 0.58 - tx : W - tx - m, area = H - qb;
  let y = m * 0.9;
  if (o.kicker) {
    const ts = Math.min(H * 0.045, W * 0.04), kt = String(o.kicker).toUpperCase(), w = k.measure(kt, ts, 'body') + ts * 1.2;
    els.push(<path d={`M${tx} ${y}h${w}v${ts * 1.7}h${-w}z`} fill={k.C.ink} />);
    els.push(k.text(kt, tx + w / 2, y + ts * 1.2, { size: ts, fill: k.C.paper })); y += ts * 1.7 + m * 0.3;
  }
  const ss = Math.min(k.fit(o.stat, tw, area * (wide ? 0.5 : 0.34), 'display'), H * 0.34);
  y += ss * 0.95; els.push(k.shout(o.stat, tx, y, { size: ss, anchor: 'start', fill: acc })); y += ss * 0.1;
  if (o.label) { const ls = Math.min(H * (wide ? 0.058 : 0.04), W * 0.05); k.wrap(String(o.label).toUpperCase(), tw, ls, 'body').slice(0, 3).forEach((l) => { y += ls * 1.3; els.push(k.text(l, tx, y, { size: ls, anchor: 'start' })); }); }
  if (o.illus && o.illus.obj) {
    const n = NAT[o.illus.obj] || [200, 200];
    const bx = wide ? W * 0.6 : m, by = wide ? m : y + m * 0.3, bw = wide ? W - bx - m : W - 2 * m, bh = wide ? area - m * 1.4 : H - qb - by - m * 0.3;
    const fitS = Math.min((bw * 0.9) / n[0], (bh * 0.9) / n[1]) * (o.illus.scale || 1);
    els.push(k.obj[o.illus.obj](bx + bw / 2 + (o.illus.dx || 0), by + bh / 2 + (o.illus.dy || 0), fitS));
  }
  els.push(<path d={`M0 ${H - qb}h${W}v${qb}h${-W}z`} fill={k.C.ink} />);
  const qm = m * 0.9; let qs = qb * 0.4, lines: string[] = [];
  for (; qs > 22; qs -= 2) { lines = k.wrap(o.question, W - 2 * qm, qs, 'body'); if (lines.length * qs * 1.22 <= qb * 0.82 && lines.every((l) => k.measure(l, qs, 'body') <= W - 2 * qm)) break; }
  let qy = H - qb + (qb - lines.length * qs * 1.22) / 2 + qs * 0.9;
  lines.forEach((l) => { els.push(k.text(l, W / 2, qy, { size: qs, fill: k.C.paper })); qy += qs * 1.22; });
  return k.all(els);
});
