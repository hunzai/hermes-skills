/** component: endCard
 *  The film's closing card, in the film's own look (cream paper, ink type, red accent, like the chapter cards): the RESEARCH SOURCES from the script, one group per page with rows slamming in, then "THANK YOU FOR WATCHING / STAY TUNED <brand handle>".
 *  opts: groups [{group, items: [{name, note, domain}]}] (the script's ## Sources) · handle · studio (from the brand folder) · banner (a data: URI of the brand banner, drawn as a framed print instead of the heart) · logo (a data: URI of the brand logo: the card then closes on FOLLOW FOR MORE + the handle + the plain logo — no frame, no people, no banner; wins over banner)
 *  demo: {"groups":[{"group":"Trade data","items":[{"name":"US BEA","note":"International Trade in Goods and Services","domain":"bea.gov"},{"name":"IMF","note":"COFER data brief","domain":"data.imf.org"}]}]}
 */
import React from 'react';
import { component } from '@motion';
import type { Kit } from '@motion';

const cl = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const back = (x: number) => { const c1 = 1.4, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const out3 = (x: number) => 1 - Math.pow(1 - x, 3);
const pageDur = (n: number) => 0.9 + 0.45 * n + 1.8;
// the card's length (motion/intro.py outro_length computes the same)
const endCardLength = (groups: any[]) => 0.5 + (groups || []).reduce((s, g) => s + pageDur(Math.min(7, g.items.length)), 0) + 0.4 + 6.0;
const clip = (k: Kit, s: string, w: number, size: number) => { let t = s; while (t.length > 8 && k.measure(t, size, 'body') > w) t = t.slice(0, -2); return t === s ? s : t.replace(/\s+\S*$/, '') + '…'; };

component('endCard', (c, k, o) => {
  const W = k.W, H = k.H, C = k.C, t = c.lt, m = H * 0.07, x0 = m + W * 0.01;
  const groups = (o.groups || []).map((g: any) => ({ group: g.group, items: g.items.slice(0, 7) })), handle = o.handle || '', studio = o.studio || '';
  const pages: { g: any; t0: number; t1: number }[] = []; let tp = 0.5; groups.forEach((g: any) => { const d = pageDur(g.items.length); pages.push({ g, t0: tp, t1: tp + d }); tp += d; });
  const T0 = tp + 0.4, total = endCardLength(groups), fadeOut = cl((t - (total - 0.5)) / 0.5);
  const els: React.ReactNode[] = [
    <rect x={0} y={0} width={W} height={H} fill={C.paper} />,
    <path d={`M0 0h${W * 0.014}v${H}h${-W * 0.014}z`} fill={C.red} />,
  ];
  const pill = (txt: string, x: number, y: number, fill: string, size: number): [number, React.ReactNode] => {
    const w = k.measure(txt, size, 'body') + size * 1.2;
    return [w, k.all([<path d={`M${x} ${y}h${w}v${size * 1.7}h${-w}z`} fill={fill} />, k.text(txt, x + w / 2, y + size * 1.2, { size, fill: C.paper })])];
  };
  // ---- sources, one group per page
  const page = pages.find((p) => t >= p.t0 && t < p.t1);
  if (page) {
    const lt = t - page.t0, dur = page.t1 - page.t0, po = 1 - cl((lt - dur + 0.35) / 0.35), n = page.g.items.length, ts = H * 0.046;
    const pe: React.ReactNode[] = [];
    const e0 = out3(cl(lt / 0.35));
    const [w, p1] = pill('RESEARCH SOURCES', x0, m * 0.8, C.red, ts), [, p2] = pill((page.g.group || 'SOURCES').toUpperCase(), x0 + w + ts * 0.5, m * 0.8, C.ink, ts);
    pe.push(k.g([p1, p2], { y: (1 - e0) * -18, o: e0 }));
    const top = m * 0.8 + ts * 1.7 + m * 0.7, rh = Math.min(128, (H - top - m) / n), kw = rh * 0.74;
    page.g.items.forEach((it: any, i: number) => {
      const e = back(cl((lt - 0.6 - i * 0.45) / 0.45)); if (e <= 0) return;
      const y = top + i * rh;
      pe.push(k.g([
        <path d={`M${x0} ${y + rh * 0.1}h${kw}v${rh * 0.74}h${-kw}z`} fill={C.ink} />,
        k.text(String(i + 1), x0 + kw / 2, y + rh * 0.1 + rh * 0.52, { size: rh * 0.4, fill: C.paper }),
        k.text(clip(k, it.name, 1150, rh * 0.42), x0 + kw + 28, y + rh * 0.44, { size: rh * 0.42, anchor: 'start', fill: C.ink, ls: 1 }),
        k.text(clip(k, [it.domain, it.note].filter(Boolean).join('  ·  '), 1180, rh * 0.28), x0 + kw + 28, y + rh * 0.8, { size: rh * 0.28, w: 600, anchor: 'start', fill: C.muted, ls: 0.5 }),
        i < n - 1 ? <path d={`M${x0} ${y + rh}h${W - x0 - m}`} stroke={C.muted} strokeWidth={2} opacity={0.35} /> : null,
      ], { x: (1 - Math.min(1, e)) * -60, o: Math.min(1, e * 1.5) }));
    });
    els.push(k.g(pe, { o: po }));
  }
  // ---- follow for more: the plain brand logo, nothing else (no framed picture, no people)
  if (t > T0 && o.logo) {
    const lt = t - T0;
    const line = (s: string, y: number, size: number, delay: number, fill: string) => { const e = back(cl((lt - delay) / 0.6)); if (e <= 0) return; els.push(k.g(k.shout(s, x0, y, { size, anchor: 'start', fill }), { y: (1 - Math.min(1, e)) * 40, o: Math.min(1, e * 1.4) })); };
    line('FOLLOW', 300, 190, 0, C.ink); line('FOR MORE', 470, 150, 0.35, C.red);
    const e3 = back(cl((lt - 1.1) / 0.5)), e4 = out3(cl((lt - 1.9) / 0.6)), eh = back(cl((lt - 0.9) / 0.7));
    if (e3 > 0) { const size = 56, w = k.measure(handle, size, 'body') + 80; els.push(k.g([<path d={`M${x0} 560h${w}v96h${-w}z`} fill={C.ink} />, k.text(handle, x0 + w / 2, 560 + 66, { size, fill: C.paper, ls: 2 })], { y: (1 - Math.min(1, e3)) * 22, o: Math.min(1, e3 * 1.4) })); }
    if (e4 > 0) els.push(k.text('A FILM BY ' + studio, x0, H - m * 0.55, { size: H * 0.034, anchor: 'start', fill: C.muted, o: e4 }));
    if (eh > 0) { const ls = 300; els.push(k.g(<image href={k.src(o.logo)} x={-ls / 2} y={-ls / 2} width={ls} height={ls} preserveAspectRatio="xMidYMid meet" />, { x: 1230, y: 420, s: Math.min(1, eh), pivot: [0, 0], o: Math.min(1, eh * 1.4) })); }
  } else if (t > T0) {
    const lt = t - T0;
    const line = (s: string, y: number, size: number, delay: number, fill: string) => { const e = back(cl((lt - delay) / 0.6)); if (e <= 0) return; els.push(k.g(k.shout(s, x0, y, { size, anchor: 'start', fill }), { y: (1 - Math.min(1, e)) * 40, o: Math.min(1, e * 1.4) })); };
    line('THANK YOU', 300, 190, 0, C.ink); line('FOR WATCHING', 470, 150, 0.35, C.red);
    const e2 = out3(cl((lt - 1.1) / 0.5)), e3 = back(cl((lt - 1.6) / 0.5)), e4 = out3(cl((lt - 2.4) / 0.6));
    if (e2 > 0) els.push(k.text('STAY TUNED', x0, 580, { size: 40, anchor: 'start', fill: C.muted, ls: 10, o: e2 }));
    if (e3 > 0) { const size = 56, w = k.measure(handle, size, 'body') + 80; els.push(k.g([<path d={`M${x0} 622h${w}v96h${-w}z`} fill={C.ink} />, k.text(handle, x0 + w / 2, 622 + 66, { size, fill: C.paper, ls: 2 })], { y: (1 - Math.min(1, e3)) * 22, o: Math.min(1, e3 * 1.4) })); }
    if (e4 > 0) els.push(k.text('A FILM BY ' + studio, x0, H - m * 0.55, { size: H * 0.034, anchor: 'start', fill: C.muted, o: e4 }));
    // a hand-drawn heart, ink outline, red fill, beating gently
    const eh = back(cl((lt - 0.9) / 0.7)), beat = 1 + 0.045 * Math.sin(lt * 4);
    if (eh > 0 && o.banner) {
      const bw = 600, bh = Math.round((bw * 9) / 16);
      els.push(k.g(<g transform="translate(1200 700) rotate(-3)">
        <path d={`M${-bw / 2 - 14} ${-bh / 2 - 14}h${bw + 28}v${bh + 28}h${-bw - 28}z`} fill={C.paper} stroke={C.ink} strokeWidth={7} strokeLinejoin="round" />
        <image href={k.src(o.banner)} x={-bw / 2} y={-bh / 2} width={bw} height={bh} preserveAspectRatio="xMidYMid slice" />
        <path d={`M${-bw / 2} ${-bh / 2}h${bw}v${bh}h${-bw}z`} fill="none" stroke={C.ink} strokeWidth={3} />
      </g>, { y: (1 - Math.min(1, eh)) * 50, o: Math.min(1, eh * 1.4) }));
    } else if (eh > 0) {
      els.push(k.g(<path d="M0 62C-110 -10 -80 -96 -30 -78C-8 -70 0 -52 0 -44C0 -52 8 -70 30 -78C80 -96 110 -10 0 62Z" fill={C.red} stroke={C.ink} strokeWidth={9} strokeLinejoin="round" />,
        { x: 1230, y: 400, s: Math.min(1.1, eh) * 2.1 * beat, pivot: [0, 0], o: Math.min(1, eh * 1.4) }));
    }
  }
  if (fadeOut > 0) els.push(<rect x={0} y={0} width={W} height={H} fill={C.paper} opacity={fadeOut} />);
  return k.all(els);
});
