/** component: objects
 *  Shared drawings, usable from any scene as k.obj.NAME(x, y, scale, {o, rot}) — bill, gold, barrel, institution, airliner, chip, ship, flag, bond, press, coin, stackBills, vault, factory, car, house, person, world — so every scene draws the same object the same way. This entry is a showcase of all of them.
 *  opts: (none) — showcase only; call the objects directly: k.obj.bill(800, 400, 1.2), k.obj.flag(x, y, 'JP', '#2E6FB7'), k.obj.world(x, y, w) + k.obj.ll(lon, lat, x, y, w)
 *  demo: {}
 */
import React from 'react';
import { component, objects } from '@motion';
import type { Kit } from '@motion';

objects((k: Kit) => {
  const C = k.C, o: Record<string, any> = {};
  const P = (d, fill = 'none', stroke = C.ink, sw = 8) => `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round"></path>`;
  const T = (txt, x, y, size, fill, face) => `<text x="${x}" y="${y}" text-anchor="middle" font-family="${face === 'display' ? "Anton, sans-serif" : "Archivo, sans-serif"}" ${face === 'display' ? '' : 'font-weight="700"'} font-size="${size}" fill="${fill}" letter-spacing="2">${txt}</text>`;
  // place an authored-at-origin drawing: anchor = its own centre in source coordinates
  const place = (svg, anchor, x, y, s = 1, opt = {}) => k.g(k.raw(svg), { x: x - anchor[0], y: y - anchor[1], s, rot: opt.rot || 0, o: opt.o, pivot: anchor });
  const box = (x, y, w, h) => `M${x} ${y}h${w}v${h}h${-w}z`;

  o.bill = (x, y, s = 1, opt) => place(
    P('M536 272c176-9 352-11 528-5 6 83 6 160 0 243-176 8-355 8-528 2-6-80-6-160 0-240z', '#DCE4D4', C.ink, 10) +
    P('M566 300c158-7 316-8 468-4 5 70 5 136 0 200-156 6-312 6-468 0-5-66-5-130 0-196z', 'none', '#1F4D3A', 5) +
    P('M800 350c44 2 72 32 72 72s-30 70-73 70-71-30-71-70 29-72 72-72z', '#EEF2E9', '#1F4D3A', 8) +
    P('M800 336v172M774 376c17-5 36-5 53-2M774 438c17 5 36 5 53 2', 'none', '#1F4D3A', 11) +
    P('M604 334c18-2 36-2 54 0 2 13 2 24 0 36-18 2-36 2-54 0-2-12-2-23 0-36z', 'none', '#1F4D3A', 5) +
    P('M944 448c18-2 36-2 54 0 2 13 2 24 0 36-18 2-36 2-54 0-2-12-2-23 0-36z', 'none', '#1F4D3A', 5), [800, 392], x, y, s, opt);
  o.gold = (x, y, s = 1, opt) => place(P('M700 420c66-4 132-4 198 0l34 72c-88 5-178 5-266 0z', C.gold, C.ink, 8) + P('M700 420l18-22c56-3 110-3 164 0l16 22', '#C9A227', C.ink, 8), [816, 445], x, y, s, opt);
  o.barrel = (x, y, s = 1, opt) => place(
    P('M706 414c3 40 1 80 2 112 5 14 76 15 82 0 2-32 0-72 2-112z', '#2F3338', C.ink, 7) + P('M706 414c0-10 19-17 43-17s43 7 43 17-19 17-43 17-43-7-43-17z', '#4A5055', C.ink, 7) +
    P('M708 462c27 5 56 5 82 0M708 496c27 5 56 5 82 0', 'none', '#A33B12', 12), [749, 463], x, y, s, opt);
  o.institution = (x, y, s = 1, opt) => place(
    P('M660 420c92-4 184-4 276 0 3 60 3 118 0 178-92 4-184 4-276 0-3-60-3-118 0-178z', '#E6E2D8', C.ink, 8) + P('M640 420l158-70 160 70z', '#D8D3C6', C.ink, 8) +
    P('M706 450v120M760 450v120M836 450v120M890 450v120', 'none', C.ink, 8) + P('M648 594c100-4 200-4 300 0', 'none', C.ink, 10), [799, 474], x, y, s, opt);
  o.airliner = (x, y, s = 1, opt) => place(
    P('M212 480c-16-26-30-52-42-78-4-9 1-14 9-11 32 14 62 31 90 50z', '#2E6FB7', C.ink, 7) +
    P('M196 496c28-13 86-24 164-28 68-3 142-1 198 6 36 5 56 13 56 23 0 10-22 17-58 21-58 7-132 8-198 5-80-4-136-14-162-27z', '#EDF1F4', C.ink, 7) +
    P('M236 506c72-9 164-12 254-9', 'none', '#2E6FB7', 9) + P('M320 518l-36 52c-5 7-1 11 7 10l94-16 34-38z', '#CBD4DA', C.ink, 7), [365, 490], x, y, s, opt);
  o.chip = (x, y, s = 1, opt) => { let pins = ''; for (let i = 0; i < 5; i++) pins += P(`M${-50 + i * 25} -52v-22M${-50 + i * 25} 52v22M-52 ${-50 + i * 25}h-22M52 ${-50 + i * 25}h22`, 'none', C.ink, 7); return place(pins + P(box(-52, -52, 104, 104), '#2F3A45', C.ink, 8) + `<circle cx="0" cy="0" r="20" fill="#4A90D9" stroke="${C.ink}" stroke-width="5"></circle>`, [0, 0], x, y, s, opt); };
  o.ship = (x, y, s = 1, opt) => place(
    P('M-200 0h400l-60 70h-280z', '#2F3338', C.ink, 7) + P(box(-170, -34, 340, 34), '#C94F2A', C.ink, 6) + P(box(90, -110, 70, 76), '#EDF1F4', C.ink, 6) + P(box(-150, -64, 52, 30), '#4A90D9', C.ink, 5) + P(box(-90, -64, 52, 30), '#E3B008', C.ink, 5) + P(box(-30, -64, 52, 30), '#8AB86B', C.ink, 5), [0, 0], x, y, s, opt);
  o.flag = (x, y, code, color = '#2E6FB7', s = 1, opt) => place(P(box(-75, -48, 150, 96), color, C.ink, 6) + T(code, 0, 15, 44, C.paper, 'display'), [0, 0], x, y, s, opt);
  o.bond = (x, y, s = 1, opt = {}) => place(P(box(-70, -48, 140, 96), '#F3EAD0', C.ink, 6) + P(box(-58, -36, 116, 72), 'none', C.green, 3) + T(opt.text || 'BOND', 0, 8, 26, C.green) + `<circle cx="0" cy="28" r="10" fill="none" stroke="${C.red}" stroke-width="4"></circle>`, [0, 0], x, y, s, opt);
  o.coin = (x, y, s = 1, opt) => place(`<circle cx="0" cy="0" r="26" fill="${C.gold}" stroke="${C.ink}" stroke-width="6"></circle>` + T('$', 0, 10, 28, C.ink, 'display'), [0, 0], x, y, s, opt);
  o.press = (x, y, s = 1, opt) => place(P(box(-110, -20, 220, 100), '#9AA3A8', C.ink, 8) + P(box(-80, -70, 160, 50), '#6E7880', C.ink, 8) + P('M-30 -20v-20M30 -20v-20', 'none', C.ink, 8) + P(box(-70, 80, 140, 18), '#E6E2D8', C.ink, 6), [0, 0], x, y, s, opt);
  o.stackBills = (x, y, n = 5, s = 1, opt) => { let g = ''; for (let i = 0; i < n; i++) g += P(box(-75 + (i % 2) * 4, -(i + 1) * 12, 150, 22), '#DCE4D4', C.ink, 5); return place(g, [0, 0], x, y, s, opt); };
  o.vault = (x, y, s = 1, opt = {}) => place(P(box(-150, -150, 300, 300), '#8C979E', C.ink, 10) + P(box(-120, -120, 240, 240), '#B7C0C6', C.ink, 6) + `<circle cx="0" cy="0" r="62" fill="#6E7880" stroke="${C.ink}" stroke-width="8"></circle><circle cx="0" cy="0" r="14" fill="${C.gold}" stroke="${C.ink}" stroke-width="5"></circle>` + P('M0 -62v-26M0 62v26M-62 0h-26M62 0h26', 'none', C.ink, 8), [0, 0], x, y, s, opt);
  o.factory = (x, y, s = 1, opt) => place(P('M-140 60v-120l60 40v-40l60 40v-40l60 40v-40l60 40v120z', '#D8D3C6', C.ink, 7) + P(box(70, -150, 34, 100), '#9AA3A8', C.ink, 6) + P(box(-110, 10, 36, 30), '#4A90D9', C.ink, 4) + P(box(-50, 10, 36, 30), '#4A90D9', C.ink, 4) + P(box(10, 10, 36, 30), '#4A90D9', C.ink, 4), [0, 0], x, y, s, opt);
  o.car = (x, y, s = 1, opt) => place(P('M-110 30l10-40c4-14 14-20 30-20h60c14 0 24 6 32 16l22 24c12 2 18 8 18 20v10h-172z', '#C94F2A', C.ink, 7) + `<circle cx="-62" cy="32" r="22" fill="#2F3338" stroke="${C.ink}" stroke-width="6"></circle><circle cx="52" cy="32" r="22" fill="#2F3338" stroke="${C.ink}" stroke-width="6"></circle>`, [0, 0], x, y, s, opt);
  o.house = (x, y, s = 1, opt) => place(P(box(-90, -40, 180, 130), '#F3EAD0', C.ink, 7) + P('M-110 -40l110-80 110 80z', C.red, C.ink, 7) + P(box(-20, 20, 40, 70), '#8AB86B', C.ink, 5) + P(box(-72, -10, 36, 36), '#CFE3F0', C.ink, 5) + P(box(36, -10, 36, 36), '#CFE3F0', C.ink, 5), [0, 0], x, y, s, opt);
  o.person = (x, y, s = 1, opt = {}) => place(`<circle cx="0" cy="-70" r="22" fill="${opt.fill || '#F3EAD0'}" stroke="${C.ink}" stroke-width="6"></circle>` + P('M0 -48v70M0 -30l-34 28M0 -30l34 28M0 22l-26 60M0 22l26 60', 'none', C.ink, 7), [0, 0], x, y, s, opt);

  // flat world map from hand-simplified continent outlines (equirectangular)
  const CONT = { namerica: [[-168, 66], [-150, 71], [-125, 70], [-95, 72], [-80, 68], [-62, 60], [-55, 50], [-66, 44], [-76, 36], [-81, 25], [-97, 26], [-105, 22], [-117, 32], [-125, 42], [-135, 56], [-155, 58], [-168, 60]],
    greenland: [[-52, 62], [-40, 65], [-22, 72], [-30, 82], [-60, 82], [-72, 76], [-58, 68]], camerica: [[-97, 26], [-92, 18], [-84, 14], [-80, 8], [-77, 8], [-86, 11], [-95, 16]],
    samerica: [[-77, 8], [-62, 10], [-50, 0], [-35, -6], [-39, -20], [-48, -27], [-58, -38], [-66, -50], [-72, -53], [-74, -40], [-71, -20], [-81, -6], [-80, 2]],
    europe: [[-10, 36], [-9, 43], [-2, 48], [4, 52], [10, 56], [18, 62], [28, 70], [40, 68], [40, 56], [36, 46], [28, 41], [20, 38], [12, 38], [4, 40]],
    africa: [[-17, 21], [-10, 35], [10, 37], [32, 31], [35, 22], [43, 12], [51, 11], [40, -2], [40, -16], [33, -28], [20, -35], [14, -24], [12, -5], [8, 4], [-8, 5], [-17, 14]],
    asia: [[40, 56], [50, 70], [80, 74], [110, 76], [140, 72], [170, 68], [160, 56], [140, 50], [132, 36], [122, 30], [121, 22], [108, 12], [104, 2], [98, 8], [92, 22], [80, 12], [73, 20], [66, 25], [56, 26], [50, 30], [44, 38], [36, 36], [40, 46]],
    arabia: [[36, 31], [44, 30], [56, 26], [58, 20], [52, 14], [44, 13], [38, 22]], australia: [[114, -22], [122, -17], [131, -12], [142, -11], [150, -22], [153, -30], [146, -39], [135, -34], [123, -34], [115, -33]],
    japan: [[130, 31], [136, 34], [141, 38], [142, 44], [140, 41], [137, 36], [131, 33]], uk: [[-5, 50], [1, 51], [0, 57], [-5, 58], [-6, 54]], indonesia: [[95, 4], [106, -6], [116, -8], [128, -8], [120, -1], [108, 0], [100, 2]] };
  o.ll = (lon, lat, x = 0, y = 0, w = 1600) => [x + (lon + 180) / 360 * w, y + (90 - lat) / 180 * (w / 2)];
  const smooth = pts => { const n = pts.length; let d = `M${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`; for (let i = 0; i < n; i++) { const p0 = pts[(i - 1 + n) % n], p1 = pts[i], p2 = pts[(i + 1) % n], p3 = pts[(i + 2) % n]; d += `C${(p1[0] + (p2[0] - p0[0]) / 6 * .9).toFixed(1)} ${(p1[1] + (p2[1] - p0[1]) / 6 * .9).toFixed(1)} ${(p2[0] - (p3[0] - p1[0]) / 6 * .9).toFixed(1)} ${(p2[1] - (p3[1] - p1[1]) / 6 * .9).toFixed(1)} ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`; } return d + 'Z'; };
  o.world = (x = 0, y = 0, w = 1600, opt = {}) => k.raw(Object.entries(CONT).filter(([n]) => !opt.only || opt.only.includes(n)).map(([n, pts]) => P(smooth(pts.map(([a, b]) => o.ll(a, b, x, y, w))), opt.fill || '#CFC6B0', C.ink, opt.sw || 4)).join(''));
  return o;
});

component('objects', (c, k, o) => {
  const names = ['bill', 'gold', 'barrel', 'institution', 'airliner', 'chip', 'ship', 'bond', 'press', 'coin', 'vault', 'factory', 'car', 'house', 'person'];
  const e = c.p(0, 0.2, 'slam'), els: React.ReactNode[] = [];
  names.forEach((n, i) => { const col = i % 5, row = Math.floor(i / 5); els.push(k.g(k.obj[n](260 + col * 270, 230 + row * 220, 0.55), { o: e })); els.push(k.text(n, 260 + col * 270, 330 + row * 220, { size: 22, w: 600, fill: k.C.muted, o: e })); });
  els.push(k.g(k.obj.flag(1300, 120, 'JP', '#2E6FB7', 0.5), { o: e }));
  return k.all(els);
});
