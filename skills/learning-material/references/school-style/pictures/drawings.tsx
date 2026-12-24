/* Lesson pictures for the communication book: each word is a list of closed/open paths in a 200 x 200 box,
   drawn twice from the same data: "sketch" (Rough.js ink outline + colour) and "flat" (plain colour shapes). */
import React from 'react';
import { sketch } from '@motion';
const { gen, R } = sketch;

export type Shape = { d: string; fill?: string; line?: string; w?: number; edge?: string; plain?: boolean };
const ell = (cx: number, cy: number, rx: number, ry: number) => `M${cx - rx} ${cy} A${rx} ${ry} 0 1 0 ${cx + rx} ${cy} A${rx} ${ry} 0 1 0 ${cx - rx} ${cy}Z`;
const poly = (pts: number[][]) => 'M' + pts.map((p) => p.join(' ')).join(' L') + 'Z';
const star = (cx: number, cy: number, R1: number, R2: number) => poly(Array.from({ length: 10 }, (_, i) => { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? R2 : R1; return [+(cx + Math.cos(a) * r).toFixed(1), +(cy + Math.sin(a) * r).toFixed(1)]; }));
const pent = (cx: number, cy: number, r: number) => poly(Array.from({ length: 5 }, (_, i) => { const a = -Math.PI / 2 + i * 2 * Math.PI / 5; return [+(cx + Math.cos(a) * r).toFixed(1), +(cy + Math.sin(a) * r).toFixed(1)]; }));


/* snowflake: six arms with two small side branches each */
const flake = (cx: number, cy: number, R1: number) => Array.from({ length: 6 }, (_, i) => {
  const a = i * Math.PI / 3, dx = Math.sin(a), dy = -Math.cos(a), px = -dy, py = dx;
  const tip = [cx + R1 * dx, cy + R1 * dy], mid = [cx + 0.62 * R1 * dx, cy + 0.62 * R1 * dy];
  const b1 = [mid[0] + 0.3 * R1 * (dx + px) * 0.7, mid[1] + 0.3 * R1 * (dy + py) * 0.7], b2 = [mid[0] + 0.3 * R1 * (dx - px) * 0.7, mid[1] + 0.3 * R1 * (dy - py) * 0.7];
  const f = (p: number[]) => p.map((v) => +v.toFixed(1)).join(' ');
  return `M${cx} ${cy} L${f(tip)} M${f(b1)} L${f(mid)} L${f(b2)}`;
}).join(' ');

/* clock face with the hour hand at h and the minute hand at twelve */
const clock = (h: number): Shape[] => {
  const a = -Math.PI / 2 + (h % 12) * Math.PI / 6;
  return [
    { d: ell(100, 100, 78, 78), fill: '#ffffff', edge: '#34495e' },
    { d: Array.from({ length: 12 }, (_, i) => { const b = i * Math.PI / 6; const p = (r: number) => `${(100 + r * Math.cos(b)).toFixed(1)} ${(100 + r * Math.sin(b)).toFixed(1)}`; return `M${p(62)} L${p(72)}`; }).join(' '), line: '#34495e', w: 5 },
    { d: 'M100 100 L100 42', line: '#2b2b2b', w: 7 },
    { d: `M100 100 L${(100 + 40 * Math.cos(a)).toFixed(1)} ${(100 + 40 * Math.sin(a)).toFixed(1)}`, line: '#2b2b2b', w: 12 },
    { d: ell(100, 100, 8, 8), fill: '#2b2b2b' },
  ];
};
const rays = (cx: number, cy: number, r1: number, r2: number, from: number, n: number) => Array.from({ length: n }, (_, i) => { const a = from + i * Math.PI / 4; const p = (r: number) => `${(cx + r * Math.cos(a)).toFixed(1)} ${(cy + r * Math.sin(a)).toFixed(1)}`; return `M${p(r1)} L${p(r2)}`; }).join(' ');

export const PICTURES: { name: string; shapes: Shape[] }[] = [
  { name: 'cookie', shapes: [
    { d: ell(100, 100, 74, 70), fill: '#d9a05b' },
    ...[[70, 75], [118, 68], [100, 108], [64, 125], [135, 120], [95, 150], [145, 88]].map(([x, y]) => ({ d: ell(x, y, 11, 9), fill: '#5b3a22' })) ] },
  { name: 'pizza', shapes: [
    { d: 'M100 190 L26 46 Q100 8 174 46 Z', fill: '#f2c14e' },
    { d: 'M26 46 Q100 8 174 46 L166 66 Q100 34 34 66 Z', fill: '#d98e3b' },
    ...[[84, 88, 14], [120, 100, 14], [98, 136, 12], [76, 116, 8]].map(([x, y, r]) => ({ d: ell(x, y, r, r), fill: '#b5532f' })) ] },
  { name: 'music', shapes: [
    { d: ell(62, 150, 24, 17), fill: '#34495e' }, { d: ell(138, 136, 24, 17), fill: '#34495e' },
    { d: 'M80 148 L80 52 L156 38 L156 134 L148 134 L148 60 L88 71 L88 148Z', fill: '#34495e' } ] },
  { name: 'football', shapes: [
    { d: ell(100, 100, 74, 74), fill: '#ffffff', edge: '#9a9a90' },
    { d: pent(100, 100, 26), fill: '#2b2b2b' },
    { d: 'M100 74 L100 28 M122 92 L168 78 M114 124 L142 162 M86 124 L58 162 M78 92 L32 78', line: '#2b2b2b', w: 5 },
    { d: pent(100, 36, 14), fill: '#2b2b2b' }, { d: pent(160, 82, 14), fill: '#2b2b2b' }, { d: pent(138, 158, 14), fill: '#2b2b2b' }, { d: pent(62, 158, 14), fill: '#2b2b2b' }, { d: pent(40, 82, 14), fill: '#2b2b2b' } ] },
  { name: 'apple', shapes: [
    { d: 'M100 60 Q70 38 44 62 Q18 92 36 134 Q56 182 100 170 Q144 182 164 134 Q182 92 156 62 Q130 38 100 60Z', fill: '#8bc34a' },
    { d: 'M100 62 Q98 40 110 24', line: '#6b4a2b', w: 8 },
    { d: 'M110 40 Q140 14 164 30 Q140 56 110 40Z', fill: '#4f8f32' } ] },
  { name: 'dog', shapes: [
    { d: ell(44, 84, 22, 46), fill: '#7a4a24' }, { d: ell(156, 84, 22, 46), fill: '#7a4a24' },
    { d: ell(100, 100, 56, 62), fill: '#c8955c' },
    { d: ell(100, 128, 30, 24), fill: '#ecd0a8' },
    { d: ell(100, 114, 12, 8), fill: '#2b2b2b' },
    { d: ell(78, 88, 6, 7), fill: '#2b2b2b' }, { d: ell(122, 88, 6, 7), fill: '#2b2b2b' },
    { d: 'M100 122 L100 136 M88 142 Q100 152 112 142', line: '#2b2b2b', w: 5 } ] },
  { name: 'cat', shapes: [
    { d: 'M44 80 L48 22 L86 52 Z', fill: '#9aa5b1' }, { d: 'M156 80 L152 22 L114 52 Z', fill: '#9aa5b1' },
    { d: ell(100, 108, 62, 56), fill: '#9aa5b1' },
    { d: ell(78, 100, 8, 10), fill: '#2b2b2b' }, { d: ell(122, 100, 8, 10), fill: '#2b2b2b' },
    { d: 'M94 122 L106 122 L100 130 Z', fill: '#e58fa0' },
    { d: 'M100 130 L100 140 M100 140 Q88 150 80 142 M100 140 Q112 150 120 142', line: '#2b2b2b', w: 4 },
    { d: 'M60 126 L18 118 M60 134 L20 142 M140 126 L182 118 M140 134 L180 142', line: '#2b2b2b', w: 3 } ] },
  { name: 'book', shapes: [
    { d: 'M46 30 L150 30 Q160 30 160 40 L160 170 Q160 180 150 180 L46 180 Q36 180 36 170 L36 40 Q36 30 46 30Z', fill: '#4a7fb5' },
    { d: 'M36 150 L160 150 L160 170 Q160 180 150 180 L46 180 Q36 180 36 170Z', fill: '#f6f1e4' },
    { d: 'M56 30 L56 150', line: '#2e5a8a', w: 5 },
    { d: poly([[74, 56], [138, 56], [138, 70], [74, 70]]), fill: '#f6f1e4' }, { d: poly([[74, 84], [118, 84], [118, 94], [74, 94]]), fill: '#f6f1e4' } ] },
  { name: 'plane', shapes: [
    { d: 'M20 112 Q20 88 56 84 L150 84 Q184 88 184 106 Q184 124 150 128 L56 128 Q20 128 20 112Z', fill: '#ffffff', edge: '#9a9a90' },
    { d: 'M150 84 L176 42 L190 42 L176 90Z', fill: '#4a7fb5' },
    { d: 'M86 112 L132 112 L100 162 L82 162Z', fill: '#8aa9c9' },
    { d: 'M30 112 L184 112', line: '#4a7fb5', w: 8 },
    ...[56, 76, 96, 116].map((x) => ({ d: ell(x, 98, 6, 7), fill: '#4a7fb5', plain: true })) ] },
  { name: 'star', shapes: [{ d: star(100, 104, 82, 36), fill: '#f4c542' }] },
  { name: 'planet', shapes: [
    { d: 'M18.2 126.6 A86 24 -18 0 1 181.8 73.4', line: '#b9864c', w: 9 },
    { d: ell(100, 100, 52, 52), fill: '#e8a04b' },
    { d: 'M54 82 Q100 70 146 84 M50 104 Q100 116 150 104', line: '#c07a2c', w: 6 },
    { d: 'M18.2 126.6 A86 24 -18 0 0 181.8 73.4', line: '#b9864c', w: 9 } ] },
  { name: 'banana', shapes: [
    { d: 'M36 56 Q28 140 104 168 Q160 184 182 142 Q130 156 92 118 Q66 88 66 44 Z', fill: '#f6d743' },
    { d: 'M36 56 L40 34 L68 34 L66 46Z', fill: '#6b5a2b' },
    { d: 'M178 144 L190 150 L184 160 L174 152Z', fill: '#4b3a1f' } ] },
  { name: 'cloud', shapes: [
    { d: 'M38 140 Q14 140 14 114 Q14 88 46 90 Q50 56 88 58 Q112 34 140 66 Q178 60 180 98 Q198 104 192 130 Q186 146 164 146 Z', fill: '#cfe2f3', edge: '#a9c6e0' } ] },
  { name: 'chocolate', shapes: [
    { d: 'M30 40 Q30 30 40 30 L160 30 Q170 30 170 40 L170 160 Q170 170 160 170 L40 170 Q30 170 30 160Z', fill: '#6b3f2a' },
    { d: 'M30 100 L170 100 M70 30 L70 170 M110 30 L110 170 M150 30 L150 170', line: '#4a2a1a', w: 5 },
    { d: 'M44 44 L66 44 M44 114 L66 114 M84 44 L106 44 M124 114 L146 114', line: '#9a6a4a', w: 5 } ] },

  { name: 'suitcase', shapes: [
    { d: 'M72 58 L72 40 Q72 30 82 30 L118 30 Q128 30 128 40 L128 58', line: '#2e6577', w: 9 },
    { d: 'M30 58 L170 58 Q182 58 182 70 L182 160 Q182 172 170 172 L30 172 Q18 172 18 160 L18 70 Q18 58 30 58Z', fill: '#4a90a4' },
    { d: 'M58 58 L58 172 M142 58 L142 172', line: '#2e6577', w: 7 },
    { d: poly([[88, 92], [112, 92], [112, 112], [88, 112]]), fill: '#f4c542' } ] },
  { name: 'ticket', shapes: [
    { d: 'M20 56 L180 56 L180 84 A16 16 0 0 0 180 116 L180 144 L20 144 L20 116 A16 16 0 0 1 20 84 Z', fill: '#f6e7a1' },
    { d: 'M40 82 L108 82 M40 102 L92 102 M40 122 L114 122', line: '#b5a050', w: 7 },
    ...[68, 86, 104, 122, 140].map((y) => ({ d: ell(142, y - 8, 4, 4), fill: '#b5a050', plain: true })) ] },
  { name: 'gate', shapes: [
    { d: 'M26 182 L26 74 Q26 28 100 28 Q174 28 174 74 L174 182 Z', fill: '#8a8f96' },
    { d: 'M50 182 L50 80 Q50 52 100 52 Q150 52 150 80 L150 182 Z', fill: '#cfe0f0' },
    { d: 'M100 52 L100 182', line: '#8a8f96', w: 6 },
    { d: ell(90, 124, 5, 5), fill: '#34495e' }, { d: ell(110, 124, 5, 5), fill: '#34495e' } ] },
  { name: 'window', shapes: [
    { d: 'M62 18 Q24 18 24 70 L24 132 Q24 182 62 182 L138 182 Q176 182 176 132 L176 70 Q176 18 138 18Z', fill: '#e9edf1', edge: '#a9b2bb' },
    { d: 'M70 40 Q44 40 44 78 L44 124 Q44 160 70 160 L130 160 Q156 160 156 124 L156 78 Q156 40 130 40Z', fill: '#8ec5f0' },
    { d: ell(98, 118, 28, 14), fill: '#ffffff', plain: true }, { d: ell(120, 108, 20, 14), fill: '#ffffff', plain: true }, { d: ell(76, 112, 16, 10), fill: '#ffffff', plain: true } ] },
  { name: 'train', shapes: [
    { d: 'M4 176 L196 176', line: '#7a7a7a', w: 6 },
    { d: 'M10 70 Q10 52 28 52 L92 52 L92 148 L10 148Z', fill: '#f2c14e' },
    { d: 'M108 52 L172 52 Q190 52 190 70 L190 148 L108 148Z', fill: '#f2c14e' },
    { d: 'M92 100 L108 100', line: '#34495e', w: 8 },
    ...[20, 56, 118, 154].map((x) => ({ d: poly([[x, 68], [x + 24, 68], [x + 24, 100], [x, 100]]), fill: '#8ec5f0' })),
    { d: 'M10 124 L92 124 M108 124 L190 124', line: '#34495e', w: 7 },
    { d: 'M50 52 L58 34 L82 34 M150 52 L142 34 L124 34', line: '#34495e', w: 5 },
    { d: ell(36, 160, 13, 13), fill: '#34495e' }, { d: ell(72, 160, 13, 13), fill: '#34495e' }, { d: ell(128, 160, 13, 13), fill: '#34495e' }, { d: ell(164, 160, 13, 13), fill: '#34495e' } ] },
  { name: 'rocket', shapes: [
    { d: 'M76 136 Q100 196 124 136Z', fill: '#f4c542' },
    { d: 'M58 112 L24 160 L60 148Z', fill: '#4a7fb5' }, { d: 'M142 112 L176 160 L140 148Z', fill: '#4a7fb5' },
    { d: 'M100 12 Q152 60 142 136 L58 136 Q48 60 100 12Z', fill: '#e8edf2', edge: '#9aa5b1' },
    { d: 'M100 12 Q124 32 134 66 L66 66 Q76 32 100 12Z', fill: '#4a7fb5' },
    { d: ell(100, 96, 17, 17), fill: '#8ec5f0' } ] },
  { name: 'speaker', shapes: [
    { d: 'M18 78 L58 78 L106 38 L106 162 L58 122 L18 122Z', fill: '#34495e' },
    { d: 'M126 76 Q146 100 126 124', line: '#34495e', w: 9 },
    { d: 'M142 56 Q178 100 142 144', line: '#34495e', w: 9 },
    { d: 'M156 36 Q198 100 156 164', line: '#34495e', w: 9 } ] },
  { name: 'piano', shapes: [
    { d: poly([[18, 38], [182, 38], [182, 64], [18, 64]]), fill: '#34495e' },
    { d: poly([[18, 64], [182, 64], [182, 152], [18, 152]]), fill: '#34495e' },
    { d: poly([[28, 72], [172, 72], [172, 150], [28, 150]]), fill: '#fafafa' },
    { d: 'M48.6 72 L48.6 150 M69.1 72 L69.1 150 M89.7 72 L89.7 150 M110.3 72 L110.3 150 M130.9 72 L130.9 150 M151.4 72 L151.4 150', line: '#2b2b2b', w: 3 },
    ...[48.6, 69.1, 110.3, 130.9, 151.4].map((x) => ({ d: poly([[x - 7, 72], [x + 7, 72], [x + 7, 118], [x - 7, 118]]), fill: '#2b2b2b' })) ] },
  { name: 'mountain', shapes: [
    { d: 'M8 172 L80 36 L110 88 L134 56 L194 172Z', fill: '#8e9aa6' },
    { d: 'M80 36 L58 80 L70 72 L80 88 L92 70 L102 78Z', fill: '#ffffff', edge: '#b8c4ce' },
    { d: 'M134 56 L118 88 L128 82 L136 94 L146 80 L152 88Z', fill: '#ffffff', edge: '#b8c4ce' } ] },
  { name: 'snow', shapes: [
    { d: flake(100, 100, 84), line: '#7fb2dd', w: 9 }, { d: ell(100, 100, 12, 12), fill: '#7fb2dd', plain: true } ] },
  { name: 'tent', shapes: [
    { d: 'M100 24 L188 162 L12 162Z', fill: '#f2a93b' },
    { d: 'M100 74 L136 162 L64 162Z', fill: '#5b3a22' },
    { d: 'M100 24 L100 8', line: '#6b4a2b', w: 6 },
    { d: 'M4 166 L196 166', line: '#6b8f3a', w: 9 } ] },
  { name: 'mountain_sleepy', shapes: [
    { d: 'M8 172 L80 36 L110 88 L134 56 L194 172Z', fill: '#8e9aa6' },
    { d: 'M80 36 L58 80 L70 72 L80 88 L92 70 L102 78Z', fill: '#ffffff', edge: '#b8c4ce' },
    { d: 'M134 56 L118 88 L128 82 L136 94 L146 80 L152 88Z', fill: '#ffffff', edge: '#b8c4ce' },
    { d: 'M62 126 Q74 136 86 126 M104 126 Q116 136 128 126 M84 148 Q95 156 106 148', line: '#2b2b2b', w: 5 } ] },
  { name: 'beach', shapes: [
    { d: 'M0 130 Q50 118 100 130 Q150 142 200 128 L200 170 L0 170Z', fill: '#6fb7e0' },
    { d: 'M0 158 Q100 136 200 158 L200 192 L0 192Z', fill: '#f3deb0' },
    { d: 'M100 70 L100 168', line: '#6b4a2b', w: 6 },
    { d: 'M34 74 Q60 12 100 10 Q140 12 166 74Z', fill: '#f4c542' },
    { d: 'M100 10 Q88 36 82 74 L118 74 Q112 36 100 10Z', fill: '#4a7fb5' } ] },
  { name: 'wave', shapes: [
    { d: 'M10 64 Q33 30 56 64 T102 64 T148 64 T194 64', line: '#4aa3df', w: 14 },
    { d: 'M10 106 Q33 72 56 106 T102 106 T148 106 T194 106', line: '#2f7fb8', w: 14 },
    { d: 'M10 148 Q33 114 56 148 T102 148 T148 148 T194 148', line: '#4aa3df', w: 14 } ] },
  { name: 'towel', shapes: [
    { d: poly([[22, 48], [178, 48], [178, 148], [22, 148]]), fill: '#52b7a9' },
    { d: poly([[22, 76], [178, 76], [178, 90], [22, 90]]), fill: '#ffffff' },
    { d: poly([[22, 112], [178, 112], [178, 126], [22, 126]]), fill: '#ffffff' },
    { d: 'M32 148 L32 168 M52 148 L52 168 M72 148 L72 168 M92 148 L92 168 M112 148 L112 168 M132 148 L132 168 M152 148 L152 168 M170 148 L170 168', line: '#52b7a9', w: 6 } ] },
  { name: 'water', shapes: [
    { d: 'M52 26 L148 26 L134 172 Q132 182 122 182 L78 182 Q68 182 66 172Z', fill: '#e8f3fb', edge: '#a9c6e0' },
    { d: 'M58 80 L142 80 L134 172 Q132 182 122 182 L78 182 Q68 182 66 172Z', fill: '#6fb7e0' },
    { d: 'M60 80 Q80 70 100 80 Q120 90 140 80', line: '#ffffff', w: 6 },
    { d: ell(90, 130, 6, 6), fill: '#ffffff', plain: true }, { d: ell(112, 150, 5, 5), fill: '#ffffff', plain: true }, { d: ell(104, 112, 4, 4), fill: '#ffffff', plain: true } ] },
  { name: 'face', shapes: [
    { d: star(32, 40, 16, 7), fill: '#f4c542' }, { d: star(172, 34, 14, 6), fill: '#f4c542' }, { d: star(176, 150, 12, 5), fill: '#f4c542' },
    { d: ell(100, 108, 66, 66), fill: '#f6d743' },
    { d: ell(76, 92, 9, 13), fill: '#2b2b2b' }, { d: ell(124, 92, 9, 13), fill: '#2b2b2b' },
    { d: 'M64 118 Q100 176 136 118Z', fill: '#7a3b2e' },
    { d: 'M62 68 Q76 58 90 66 M110 66 Q124 58 138 68', line: '#2b2b2b', w: 5 } ] },
  { name: 'dome', shapes: [
    { d: 'M14 156 A86 86 0 0 1 186 156Z', fill: '#2f4b7c' },
    { d: 'M100 70 L100 156 M100 70 Q66 100 50 156 M100 70 Q134 100 150 156', line: '#4a6aa0', w: 4 },
    { d: poly([[8, 156], [192, 156], [192, 174], [8, 174]]), fill: '#9aa5b1' },
    { d: star(62, 112, 12, 5), fill: '#f4c542' }, { d: star(118, 88, 10, 4), fill: '#f4c542' }, { d: star(142, 124, 11, 4.5), fill: '#f4c542' }, { d: star(88, 134, 7, 3), fill: '#fff3b0' },
    { d: ell(100, 156, 16, 7), fill: '#34495e' } ] },
  { name: 'tower', shapes: [
    { d: 'M100 28 L100 8', line: '#34495e', w: 5 },
    { d: 'M84 84 L116 84 L124 182 L76 182Z', fill: '#c9d1d9' },
    { d: 'M54 84 L146 84 L132 40 L68 40Z', fill: '#8ec5f0' },
    { d: poly([[60, 28], [140, 28], [146, 40], [54, 40]]), fill: '#34495e' },
    { d: poly([[48, 84], [152, 84], [152, 98], [48, 98]]), fill: '#34495e' } ] },
  { name: 'clock7', shapes: clock(7) },
  { name: 'clock8', shapes: clock(8) },
  { name: 'clock10', shapes: clock(10) },
  { name: 'sunrise', shapes: [
    { d: 'M52 142 A48 48 0 0 1 148 142 Z', fill: '#f4b942' },
    { d: rays(100, 142, 60, 86, -Math.PI, 5), line: '#d98e1f', w: 7 },
    { d: 'M16 144 L184 144 M40 164 L160 164 M66 182 L134 182', line: '#4f8f32', w: 7 } ] },
  { name: 'sun', shapes: [
    { d: ell(100, 100, 44, 44), fill: '#f7c531' },
    { d: rays(100, 100, 58, 86, 0, 8), line: '#d98e1f', w: 8 } ] },
  { name: 'moon', shapes: [
    { d: 'M120 22 C62 26 26 66 30 112 C36 164 98 192 150 168 C162 162 170 154 176 144 C124 160 84 130 82 90 C80 60 94 36 120 22Z', fill: '#f2d36b', edge: '#8a7a3a' },
    { d: star(152, 58, 18, 8), fill: '#f2d36b', edge: '#8a7a3a' } ] },
  { name: 'bed', shapes: [
    { d: 'M20 56 L38 56 L38 172 L20 172Z', fill: '#8a5a33' },
    { d: 'M166 108 L182 108 L182 172 L166 172Z', fill: '#8a5a33' },
    { d: 'M38 118 L166 118 L166 148 L38 148Z', fill: '#ffffff', edge: '#8a8a80' },
    { d: ell(64, 108, 24, 13), fill: '#dfe8f2', edge: '#6f8096' },
    { d: 'M90 104 Q130 90 166 108 L166 138 L90 138Z', fill: '#4a7fb5' } ] },
  { name: 'bread', shapes: [
    { d: 'M34 82 Q34 46 72 46 Q86 30 104 46 Q122 30 138 46 Q170 50 170 82 Q170 100 156 104 L156 164 L48 164 L48 104 Q34 100 34 82Z', fill: '#d9a05b' },
    { d: 'M62 96 Q62 72 84 72 Q102 62 120 72 Q142 72 142 96 L140 148 L62 148Z', fill: '#f4ddb0' } ] },
];

const INK = '#2b2118';
/* sketch look: soft colour + rough ink outline, a light hatch shadow on the lower right of each filled shape */
export function sketchPicture(i: number) {
  const p = PICTURES[i];
  return p.shapes.map((s, j) => {
    const key = `${p.name}${j}`, seed = 100 + i * 31 + j * 7;
    if (s.line) return R(key, gen.path(s.d, { seed, stroke: s.line === '#2b2b2b' ? INK : s.line, strokeWidth: (s.w || 5) * 0.9, roughness: 1.1, fill: 'none' }));
    return <g key={key}>
      <path d={s.d} fill={s.fill} />
      {R(key + 'h', gen.path(s.d, { seed: seed + 1, stroke: 'none', fill: INK, fillStyle: 'hachure', hachureAngle: -40, hachureGap: 7, fillWeight: 1.1, roughness: 1.2 }), { o: 0.16 })}
      {!s.plain && R(key + 'o', gen.path(s.d, { seed, stroke: INK, strokeWidth: 3.2, roughness: 1.3, bowing: 0.8 }))}
    </g>;
  });
}
/* flat look: plain colour shapes, no outline, round line ends */
export function flatPicture(i: number) {
  const p = PICTURES[i];
  return p.shapes.map((s, j) => s.line
    ? <path key={j} d={s.d} fill="none" stroke={s.line} strokeWidth={s.w || 5} strokeLinecap="round" strokeLinejoin="round" />
    : <path key={j} d={s.d} fill={s.fill} stroke={s.edge || s.fill} strokeWidth={s.edge ? 3 : 2} strokeLinejoin="round" />);
}
