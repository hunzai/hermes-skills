/* example-sketch-germination.tsx — the "sketch" look (Rough.js) with the seedling model: the same germination shot as
   example-macro-germination.tsx, drawn as a clean hand-drawn sketchbook. Copy as the starting point of a sketch shot. */
/* Scene 3 — Growth · STYLE A: hand-drawn sketchbook (Rough.js).
   Geometry: the shared germination model (growth.ts). Look: warm watercolour-like underpaint + Rough.js ink outlines
   (double strokes, varied weight) + hachure / cross-hatch shading in soft colour. Static parts are memoised; growing parts
   are drawn per side from the base (stable sketch lines) or in local coords placed by transform (no re-randomising). */
import React from 'react';
import { scene, sketch, seedling } from '@motion';
const { sprout, tube, smooth, SOIL_Y, SOIL_BOT, J, SEED, PEB, W, seg } = seedling;
const { gen, R, once, rng, mix, ptsD, sides, cotShape, leafShape, seedHalf } = sketch;

type Pt = [number, number];
const D = Math.PI / 180;
const INK = '#3b2a1e';

// ---------- static soil block (memoised) ----------
const topLine: Pt[] = (() => { const r = rng(7), out: Pt[] = []; for (let x = -20; x <= W + 20; x += 22) out.push([x, SOIL_Y + (r() - 0.5) * 8 + Math.sin(x / 140) * 3.5 + Math.sin(x / 47 + 1) * 2]); return out; })();
const soilPoly: Pt[] = [...topLine, [W + 20, SOIL_BOT], [-20, SOIL_BOT]];
const avoid = (x: number, y: number, pad = 0) =>
  (Math.hypot((x - PEB.x) / (PEB.rx + 14 + pad), (y - PEB.y) / (PEB.ry + 14 + pad)) < 1) ||
  (Math.hypot(x - (J[0] + 60), y - (J[1] - 22)) < 82 + pad) || (x > 560 - pad && x < 690 + pad && y > 440);

function soil() {
  return once('soil', () => {
    const r = rng(11), els: React.ReactElement[] = [];
    els.push(<path key="under" d={ptsD(soilPoly, true)} fill="url(#soilG)" />);
    // ink hatching over the whole cut face, then cross-hatching that darkens with depth
    els.push(R('h1', gen.path(ptsD(soilPoly, true), { seed: 21, stroke: 'none', fill: '#3d2616', fillStyle: 'hachure', hachureAngle: -48, hachureGap: 7, fillWeight: 1.1, roughness: 1.6 }), { o: 0.32 }));
    els.push(R('h2', gen.rectangle(-20, 560, W + 40, SOIL_BOT - 560, { seed: 22, stroke: 'none', fill: '#2a190e', fillStyle: 'hachure', hachureAngle: 38, hachureGap: 8, fillWeight: 1, roughness: 1.8 }), { o: 0.26 }));
    els.push(R('h3', gen.rectangle(-20, 660, W + 40, SOIL_BOT - 660, { seed: 23, stroke: 'none', fill: '#22140a', fillStyle: 'cross-hatch', hachureAngle: -10, hachureGap: 9, fillWeight: 1, roughness: 1.8 }), { o: 0.22 }));
    // fine grains
    for (let i = 0; i < 700; i++) {
      const x = r() * W, y = SOIL_Y + 8 + r() * (SOIL_BOT - SOIL_Y - 10), lt = r() < 0.45;
      els.push(<circle key={'g' + i} cx={x.toFixed(1)} cy={y.toFixed(1)} r={(0.8 + r() * 1.6).toFixed(2)} fill={lt ? '#b08a62' : '#24160c'} opacity={(0.45 + r() * 0.4).toFixed(2)} />);
    }
    // crumbs (little clods), paler near the top
    for (let i = 0; i < 340; i++) {
      const x = r() * W, y = SOIL_Y + 14 + Math.pow(r(), 1.2) * (SOIL_BOT - SOIL_Y - 24), rx = 3 + r() * 7, ry = rx * (0.55 + r() * 0.35);
      if (avoid(x, y)) continue;
      const depth = (y - SOIL_Y) / (SOIL_BOT - SOIL_Y), c = mix('#9a7049', '#4b2f1b', depth + (r() - 0.5) * 0.4);
      els.push(R('c' + i, gen.ellipse(x, y, rx * 2, ry * 2, { seed: 100 + i, roughness: 1.1, stroke: mix(c, '#1c1008', 0.6), strokeWidth: 0.9, fill: c, fillStyle: 'solid' })));
    }
    // bits of old roots and plant fibre
    for (let i = 0; i < 26; i++) {
      const x = r() * W, y = SOIL_Y + 30 + r() * (SOIL_BOT - SOIL_Y - 50), a = r() * Math.PI, L = 14 + r() * 26;
      if (avoid(x, y, 20)) continue;
      const pts: Pt[] = [0, 0.33, 0.66, 1].map((u) => [x + Math.cos(a) * L * u + Math.sin(u * 5 + i) * 3, y + Math.sin(a) * L * u + Math.cos(u * 4 + i) * 3]);
      els.push(R('f' + i, gen.curve(pts as any, { seed: 700 + i, roughness: 0.8, stroke: r() < 0.5 ? '#2a1a0d' : '#a07a4c', strokeWidth: 1.2 + r() }), { o: 0.7 }));
    }
    // a few small stones
    for (let i = 0; i < 14; i++) {
      const x = 40 + r() * (W - 80), y = SOIL_Y + 40 + r() * (SOIL_BOT - SOIL_Y - 70), rx = 7 + r() * 9, ry = rx * (0.6 + r() * 0.25);
      if (avoid(x, y, 10)) continue;
      const c = ['#a8a090', '#bdb3a0', '#8f8a80', '#c2a985'][i % 4];
      els.push(R('s' + i, gen.ellipse(x, y, rx * 2, ry * 2, { seed: 400 + i, roughness: 0.9, stroke: '#3a332c', strokeWidth: 1.2, fill: c, fillStyle: 'solid' })));
      els.push(R('sh' + i, gen.ellipse(x + rx * 0.2, y + ry * 0.25, rx * 1.5, ry * 1.3, { seed: 430 + i, roughness: 1, stroke: 'none', fill: '#4d463e', fillStyle: 'hachure', hachureGap: 3, hachureAngle: -40, fillWeight: 0.8 }), { o: 0.6 }));
    }
    // surface: clods sitting on the uneven top line, then the ink line itself
    for (let i = 0; i < 40; i++) {
      const cxl = 30 + r() * (W - 60), n = 1 + Math.floor(r() * 3);
      for (let j = 0; j < n; j++) {
        const x = cxl + (r() - 0.5) * 40, big = r() < 0.18, rx = big ? 14 + r() * 10 : 3 + r() * 8, ry = rx * (0.45 + r() * 0.35);
        if (Math.abs(x - 642) < 64) continue;
        const c = mix('#9a7049', '#5e3d24', r()), y = SOIL_Y - ry * (0.1 + r() * 0.5);
        els.push(R('k' + i + '_' + j, gen.ellipse(x, y, rx * 2, ry * 2, { seed: 600 + i * 5 + j, roughness: 1.3, stroke: '#2b1a0e', strokeWidth: big ? 1.4 : 1, fill: c, fillStyle: big ? 'cross-hatch' : 'hachure', hachureGap: big ? 3.6 : 2.8, hachureAngle: -30 + r() * 40, fillWeight: 1.1 })));
      }
    }
    els.push(R('top', gen.curve(topLine as any, { seed: 31, roughness: 1.1, stroke: '#24150b', strokeWidth: 2.6 })));
    els.push(R('bot', gen.line(-20, SOIL_BOT, W + 20, SOIL_BOT, { seed: 32, roughness: 1, stroke: '#24150b', strokeWidth: 2 })));
    return <g key="soil">{els}</g>;
  });
}

// ---------- the pebble (never changes) ----------
function pebble() {
  return once('pebble', () => {
    const { x, y, rx, ry, rot } = PEB, r = rng(5), sp: React.ReactElement[] = [];
    for (let i = 0; i < 60; i++) {
      const a = r() * Math.PI * 2, d = Math.sqrt(r()) * 0.88;
      sp.push(<circle key={i} cx={(Math.cos(a) * rx * d).toFixed(1)} cy={(Math.sin(a) * ry * d).toFixed(1)} r={(0.7 + r() * 1.5).toFixed(2)} fill={r() < 0.5 ? '#5d5a55' : '#efece4'} opacity="0.75" />);
    }
    return (
      <g key="peb" transform={`translate(${x} ${y}) rotate(${rot})`}>
        <ellipse cx={8} cy={ry * 0.82} rx={rx * 0.95} ry={ry * 0.22} fill="#1f120a" opacity="0.35" />
        <ellipse cx={0} cy={0} rx={rx} ry={ry} fill="url(#pebG)" />
        {R('ph', gen.path(`M${rx * 0.95} ${-ry * 0.1} A${rx} ${ry} 0 0 1 ${-rx * 0.7} ${ry * 0.68} Q${rx * 0.1} ${ry * 0.35} ${rx * 0.95} ${-ry * 0.1}Z`, { seed: 51, stroke: 'none', fill: '#55524d', fillStyle: 'hachure', hachureAngle: -55, hachureGap: 4, fillWeight: 1, roughness: 1 }), { o: 0.55 })}
        {R('pc', gen.path(`M${rx * 0.98} ${ry * 0.05} A${rx} ${ry} 0 0 1 ${-rx * 0.45} ${ry * 0.9}`, { seed: 54, stroke: 'none', fill: '#3e3b37', fillStyle: 'cross-hatch', hachureAngle: 20, hachureGap: 5, fillWeight: 0.8, roughness: 1 }), { o: 0.3 })}
        {sp}
        {R('hl', gen.arc(-rx * 0.2, -ry * 0.25, rx * 1.1, ry * 0.9, Math.PI * 1.08, Math.PI * 1.5, false, { seed: 52, stroke: '#ffffff', strokeWidth: 3, roughness: 0.8 }), { o: 0.8 })}
        {R('po', gen.ellipse(0, 0, rx * 2, ry * 2, { seed: 53, roughness: 0.7, bowing: 0.6, stroke: '#2f2c28', strokeWidth: 2.2 }))}
      </g>
    );
  });
}

// ---------- the seed: two striped coat halves that open at the point ----------
const seedParts = (() => {
  const { len, wid } = SEED;
  const half = (side: 1 | -1) => {
    const pts = seedHalf(len, wid, side), d = ptsD([...pts, [len, 0], [0, 0]], true), sd = 70 + (side > 0 ? 0 : 10);
    const stripes = [0.3, 0.62, 0.86].map((v, i) => R('st' + i, gen.curve(seedHalf(len, wid * v, side).slice(3, 24) as any, { seed: sd + i + 3, roughness: 0.7, stroke: '#e9e2cc', strokeWidth: 3.2 - i * 0.6 })));
    return (
      <g>
        <path d={d} fill="#2c2620" />
        {R('sf', gen.path(d, { seed: sd, stroke: 'none', fill: '#5a5046', fillStyle: 'hachure', hachureAngle: 30, hachureGap: 3.5, fillWeight: 1, roughness: 0.8 }), { o: 0.7, ns: true })}
        {stripes}
        {R('so', gen.curve(pts as any, { seed: sd + 1, roughness: 0.6, stroke: '#140f0b', strokeWidth: 2.2 }), { ns: true })}
        {R('sc', gen.line(0, 0, len, 0, { seed: sd + 2, roughness: 0.5, stroke: '#140f0b', strokeWidth: 1.2 }), { o: 0.6, ns: true })}
      </g>
    );
  };
  const kernel = [...seedHalf(SEED.len * 0.94, SEED.wid * 0.84, 1), ...seedHalf(SEED.len * 0.94, SEED.wid * 0.84, -1).reverse()] as Pt[];
  const lip = (side: 1 | -1) => { const q = seedHalf(len * 0.97, 13, (-side) as 1 | -1); return (
    <g><path d={ptsD([...q, [len * 0.97, 0], [0, 0]], true)} fill="#a39580" />
      {R('lp', gen.curve(q as any, { seed: 88 + side, roughness: 0.5, stroke: '#2a221b', strokeWidth: 1.3 }), { ns: true })}</g>); };
  return { up: half(1), dn: half(-1), lipU: lip(1), lipD: lip(-1), kernel: <path d={ptsD(kernel, true)} fill="#efe2bf" stroke="#9c8558" strokeWidth={1.5} /> };
})();

// ---------- leaves (built once in local coords) ----------
const COT = cotShape(), LEAF = leafShape();
function cotyledon(key: string, s: number, green: number) {
  const fill = mix('#e8dd9c', '#86b450', green), hat = mix('#c4b56a', '#4f8030', green), line = mix('#8a7a3a', '#2f5418', green);
  return (
    <g key={key}>
      <path d={ptsD(COT, true)} fill={fill} />
      {R('h', gen.path(ptsD(COT, true), { seed: s, stroke: 'none', fill: hat, fillStyle: 'hachure', hachureAngle: 60, hachureGap: 4.5, fillWeight: 1.1, roughness: 0.9 }), { o: 0.75, ns: true })}
      <path d="M14 -8 Q40 -15 64 -7" fill="none" stroke="#ffffff" strokeWidth={3} strokeLinecap="round" opacity={0.35} vectorEffect="non-scaling-stroke" />
      {R('m', gen.curve([[6, 0], [40, 1.5], [70, 0]] as any, { seed: s + 1, roughness: 0.5, stroke: line, strokeWidth: 1.2 }), { o: 0.7, ns: true })}
      {R('o', gen.path(ptsD(COT, true), { seed: s + 2, roughness: 0.7, bowing: 0.5, stroke: line, strokeWidth: 1.8 }), { ns: true })}
    </g>
  );
}
function trueLeaf(key: string, s: number) {
  const veins = [0.3, 0.5, 0.7].flatMap((u, i) => [
    R('v' + i, gen.line(92 * u, 0, 92 * (u + 0.13), -13 * (1 - u * 0.6), { seed: s + 10 + i, roughness: 0.4, stroke: '#2f5418', strokeWidth: 1 }), { o: 0.7, ns: true }),
    R('w' + i, gen.line(92 * u, 0, 92 * (u + 0.13), 13 * (1 - u * 0.6), { seed: s + 20 + i, roughness: 0.4, stroke: '#2f5418', strokeWidth: 1 }), { o: 0.7, ns: true })]);
  return (
    <g key={key}>
      <path d={ptsD(LEAF, true)} fill="#6fa83e" />
      {R('h', gen.path(ptsD(LEAF, true), { seed: s, stroke: 'none', fill: '#3f7424', fillStyle: 'hachure', hachureAngle: -35, hachureGap: 4, fillWeight: 1.1, roughness: 0.9 }), { o: 0.6, ns: true })}
      {veins}
      {R('m', gen.line(2, 0, 84, 0, { seed: s + 1, roughness: 0.4, stroke: '#2a4c14', strokeWidth: 1.6 }), { ns: true })}
      {R('o', gen.path(ptsD(LEAF, true), { seed: s + 2, roughness: 0.6, stroke: '#24440f', strokeWidth: 1.8 }), { ns: true })}
    </g>
  );
}
const cotA = cotyledon('ca', 801, 0), cotB = cotyledon('cb', 811, 0);   // pale versions are recomputed per green level below
const leafA = trueLeaf('la', 851), leafB = trueLeaf('lb', 861);

// a growing organ: watercolour underpaint, a shade line, and two rough ink sides drawn from the base
function organ(key: string, pts: Pt[], w0: number, w1: number, fill: string, shade: string, line: string, s: number, lw = 1.7) {
  if (pts.length < 2) return null;
  const sub = pts.filter((_, i) => i % 3 === 0 || i === pts.length - 1);
  const [L, Rr] = sides(sub, w0, w1), [, Ri] = sides(sub, w0 * 0.45, w1 * 0.45), [Li] = sides(sub, w0 * 0.55, w1 * 0.55);
  return (
    <g key={key}>
      <path d={tube(pts, w0, w1)} fill={fill} />
      <path d={smooth(Ri)} fill="none" stroke={shade} strokeWidth={w0 * 0.32} strokeLinecap="round" opacity={0.8} />
      <path d={smooth(Li)} fill="none" stroke="#ffffff" strokeWidth={1.4} strokeLinecap="round" opacity={0.55} />
      {L.length > 2 ? R('l', gen.curve(L as any, { seed: s, roughness: 0.55, bowing: 0.3, stroke: line, strokeWidth: lw })) : null}
      {Rr.length > 2 ? R('r', gen.curve(Rr as any, { seed: s + 1, roughness: 0.55, bowing: 0.3, stroke: line, strokeWidth: lw * 1.25 })) : null}
    </g>
  );
}

export default scene((t, k) => {
  const g = sprout(t), C = k.C;
  const gm = Math.round(g.green * 12) / 12;   // greening in 12 steps (memo key)
  const cot = (once('cot' + gm, () => <g>{cotyledon('a', 801, gm)}{cotyledon('b', 811, gm)}</g>).props as any).children as React.ReactElement[];

  // seed
  const sa = 14 * g.split;
  const kernelO = 1 - seg(g.p, 0.32, 0.52);
  const seedEl = (
    <g key="seed" transform={`translate(${J[0]} ${J[1]}) rotate(${SEED.ang}) scale(${g.swell.toFixed(4)})`}>
      <ellipse cx={SEED.len * 0.5} cy={SEED.wid * 0.45} rx={SEED.len * 0.48} ry={SEED.wid * 0.25} fill="#140a04" opacity={0.3} />
      {kernelO > 0.01 && g.split > 0 ? <g opacity={kernelO}>{seedParts.kernel}</g> : null}
      <g transform={`rotate(${sa.toFixed(2)} ${SEED.len} 0)`}>{g.split > 0.05 ? <g opacity={g.split}>{seedParts.lipU}</g> : null}{seedParts.up}</g>
      <g transform={`rotate(${(-sa).toFixed(2)} ${SEED.len} 0)`}>{g.split > 0.05 ? <g opacity={g.split}>{seedParts.lipD}</g> : null}{seedParts.dn}</g>
    </g>
  );

  // root + hairs + side roots
  const rootFill = '#f4ead0', rootShade = '#d9c48f', rootLine = '#6f5636';
  const hairs = g.hairs.map((h, i) => {
    const a = h.ang * D, sx = h.x + Math.cos(a) * 4, sy = h.y + Math.sin(a) * 4, ex = h.x + Math.cos(a) * (4 + h.len), ey = h.y + Math.sin(a) * (4 + h.len);
    const bend = (i % 3 - 1) * 3, mx = (sx + ex) / 2 - Math.sin(a) * bend, my = (sy + ey) / 2 + Math.cos(a) * bend;
    return <path key={'h' + i} d={`M${sx.toFixed(1)} ${sy.toFixed(1)}Q${mx.toFixed(1)} ${my.toFixed(1)} ${ex.toFixed(1)} ${ey.toFixed(1)}`} stroke="#f7efda" strokeWidth={1.3} fill="none" strokeLinecap="round" opacity={0.92} />;
  });
  const rt = g.root[g.root.length - 1], rp = g.root[Math.max(0, g.root.length - 2)], ra = Math.atan2(rt[1] - rp[1], rt[0] - rp[0]) / D;
  const rootCap = g.root.length > 3 ? (
    <g key="cap" transform={`translate(${rt[0].toFixed(1)} ${rt[1].toFixed(1)}) rotate(${ra.toFixed(1)})`}>
      <path d="M-7 -3.6 Q2 -4.4 5 0 Q2 4.4 -7 3.6 Z" fill="#e4cb8a" />
      {R('cap', gen.path('M-7 -3.6 Q2 -4.4 5 0 Q2 4.4 -7 3.6', { seed: 77, roughness: 0.4, stroke: rootLine, strokeWidth: 1.2 }))}
    </g>) : null;

  // shoot colour: pale yellow in the dark -> green in the light
  const sF = mix('#ece4a8', '#8ab84f', g.green), sS = mix('#cfc178', '#5d8f34', g.green), sL = mix('#7d6d36', '#2f5418', g.green);

  // seed leaves at the tip: pressed together in the hook, then spring open
  const tip = g.tip, cs = Math.max(0.001, g.cotScale), sep = 5 * (1 - g.cotOpen);
  const cotEls = g.shoot.length > 3 && g.cotScale > 0.02 ? [0, 1].map((i) => (
    <g key={'cot' + i} transform={`translate(${tip[0].toFixed(1)} ${tip[1].toFixed(1)}) rotate(${g.cotAng[i].toFixed(2)}) scale(${cs.toFixed(3)}) translate(0 ${(i ? sep : -sep).toFixed(2)})`}>{cot[i]}</g>)) : [];
  const leafEls = g.leaf > 0.01 ? [0, 1].map((i) => (
    <g key={'lf' + i} transform={`translate(${tip[0].toFixed(1)} ${tip[1].toFixed(1)}) rotate(${g.leafAng[i].toFixed(2)}) scale(${g.leaf.toFixed(3)})`}>{i ? leafB : leafA}</g>)) : [];

  // crack + pushed crumbs
  const cr = g.crack, cx = g.crackX;
  const crack = cr > 0.01 ? (
    <g key="crack">
      <path d={`M${cx - 34 * cr} ${SOIL_Y - 1}Q${cx} ${SOIL_Y + 16 * cr} ${cx + 34 * cr} ${SOIL_Y - 1}Q${cx} ${SOIL_Y - 9 * cr} ${cx - 34 * cr} ${SOIL_Y - 1}Z`} fill="#1e1209" />
      {R('ck', gen.path(`M${cx - 38 * cr} ${SOIL_Y - 2}Q${cx} ${SOIL_Y + 18 * cr} ${cx + 38 * cr} ${SOIL_Y - 2}`, { seed: 91, roughness: 0.8, stroke: '#140b05', strokeWidth: 2 }))}
    </g>) : null;
  const crumbs = g.crumbs.map((c, i) => c.o > 0 ? (
    <g key={'cm' + i} transform={`translate(${c.x.toFixed(1)} ${c.y.toFixed(1)}) rotate(${c.rot.toFixed(1)})`}>
      {once('crumb' + i, () => R('c', gen.ellipse(0, 0, c.r * 2.6, c.r * 1.9, { seed: 950 + i, roughness: 1.3, stroke: '#26160b', strokeWidth: 1.1, fill: i % 2 ? '#7d5634' : '#94683f', fillStyle: 'hachure', hachureGap: 2.6, fillWeight: 1.2 })))}
    </g>) : null);

  // light after the shoot stands: a soft warm glow from the upper right that breathes
  const lightO = k.p(t, 31, 35) * (0.75 + 0.25 * Math.sin(t * 0.9));

  // labels: paper tag with a rough outline + a leader drawn on to the part
  const label = (key: string, s: string, at: number, x: number, y: number, side: 'l' | 'r' | 'c', target: Pt, seedN: number) => {
    if (t < at) return null;
    const a = k.spring(at, 0.6), size = 30, w = k.measure(s, size) * 0.92 + 46, h = 48;
    const x0 = Math.max(18, side === 'l' ? x - w : side === 'r' ? x : x - w / 2), y0 = y - 34;
    const ex = Math.max(x0, Math.min(x0 + w, target[0])), ey = Math.max(y0, Math.min(y0 + h, target[1]));
    const lp = k.p(t, at, at + 0.7, 'out');
    const lead = `M${ex.toFixed(1)} ${ey.toFixed(1)}L${target[0].toFixed(1)} ${target[1].toFixed(1)}`;
    return (
      <g key={key} opacity={a.toFixed(3)}>
        {k.ink(lead, lp, { color: INK, w: 2.2 })}
        {lp > 0.95 ? <circle cx={target[0]} cy={target[1]} r={4.5} fill={INK} /> : null}
        {once('tag' + key + w.toFixed(0), () => (
          <g>
            <rect x={x0} y={y0} width={w} height={h} rx={10} fill="#fbf6ea" opacity={0.94} />
            {R('t', gen.rectangle(x0, y0, w, h, { seed: seedN, roughness: 0.9, bowing: 1.2, stroke: INK, strokeWidth: 1.6 }))}
          </g>))}
        {k.text(s, x0 + w / 2, y0 + 34, { size, fill: C.ink, ls: 0.5 })}
      </g>);
  };
  const at = (pts: Pt[], u: number): Pt => pts[Math.max(0, Math.min(pts.length - 1, Math.round((pts.length - 1) * u)))];
  const midHair = g.hairs.length ? g.hairs.filter((h) => Math.cos(h.ang * D) < 0)[Math.floor(g.hairs.filter((h) => Math.cos(h.ang * D) < 0).length / 2)] : null;
  const hairT: Pt = midHair ? [midHair.x + Math.cos(midHair.ang * D) * (4 + midHair.len * 0.8), midHair.y + Math.sin(midHair.ang * D) * (4 + midHair.len * 0.8)] : [600, 560];
  let shootT: Pt = g.shoot[0];
  if (g.shoot.length > 2) { const minY = Math.min(...g.shoot.map((q) => q[1])), want = Math.max(minY + 8, 300); shootT = g.shoot.reduce((b, q) => (Math.abs(q[1] - want) < Math.abs(b[1] - want) ? q : b)); }
  const ca = g.cotAng[1] * D, cotT: Pt = [tip[0] + Math.cos(ca) * g.cotLen * 0.55, tip[1] + Math.sin(ca) * g.cotLen * 0.55];
  const la = g.leafAng[1] * D, leafT: Pt = [tip[0] + Math.cos(la) * g.leafLen * 0.6, tip[1] + Math.sin(la) * g.leafLen * 0.6];

  return k.all([
    <defs key="defs">
      <linearGradient id="soilG" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#8d6644" /><stop offset="0.35" stopColor="#6b4a30" /><stop offset="1" stopColor="#3a2416" />
      </linearGradient>
      <radialGradient id="pebG" cx="0.36" cy="0.3" r="0.8">
        <stop offset="0" stopColor="#e4e1da" /><stop offset="0.55" stopColor="#b9b5ad" /><stop offset="1" stopColor="#8a867f" />
      </radialGradient>
      <linearGradient id="airG" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#fdfaf2" /><stop offset="1" stopColor="#f3e9d3" />
      </linearGradient>
      <linearGradient id="washG" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#000" /><stop offset="0.55" stopColor="#000" /><stop offset="1" stopColor="#fff" />
      </linearGradient>
      <mask id="washM" maskUnits="userSpaceOnUse" x="0" y="0" width={W} height={SOIL_Y + 10}><rect x={0} y={0} width={W} height={SOIL_Y + 10} fill="url(#washG)" /></mask>
      <radialGradient id="sunG" cx="1" cy="0" r="1">
        <stop offset="0" stopColor="#f3d27a" stopOpacity="0.55" /><stop offset="0.6" stopColor="#f3d27a" stopOpacity="0.12" /><stop offset="1" stopColor="#f3d27a" stopOpacity="0" />
      </radialGradient>
    </defs>,
    once('paper', () => <g key="paper">
      <rect x={0} y={0} width={W} height={SOIL_Y + 10} fill="url(#airG)" />
      <g mask="url(#washM)">{R('wash', gen.rectangle(-20, 250, W + 40, SOIL_Y - 250, { seed: 41, stroke: 'none', fill: '#c9b48e', fillStyle: 'hachure', hachureAngle: 86, hachureGap: 11, fillWeight: 0.9, roughness: 2.2 }), { o: 0.16 })}
      {R('wash2', gen.rectangle(-20, 335, W + 40, SOIL_Y - 335, { seed: 42, stroke: 'none', fill: '#b39a70', fillStyle: 'hachure', hachureAngle: 92, hachureGap: 7, fillWeight: 0.9, roughness: 2 }), { o: 0.18 })}</g>
    </g>),
    <rect key="sun" x={W - 900} y={0} width={900} height={SOIL_Y} fill="url(#sunG)" opacity={lightO.toFixed(3)} />,
    soil(),
    crack,
    k.all([pebble(),
    seedEl,
    ...g.laterals.map((l, i) => organ('lat' + i, l, 6, 3.5, rootFill, rootShade, rootLine, 300 + i * 7, 1.3)),
    organ('root', g.root, g.rootW[0], g.rootW[1], rootFill, rootShade, rootLine, 201),
    ...hairs,
    rootCap,
    organ('shoot', g.shoot, g.shootW[0], g.shootW[1], sF, sS, sL, 251, 1.8),
    ...cotEls,
    ...leafEls,
    ...crumbs]),
    label('peb', 'pebble · der Kieselstein', 6, PEB.x, 712, 'c', [PEB.x + 6, PEB.y + PEB.ry - 6], 1001),
    label('root', 'root · die Wurzel', 8, 545, 735, 'l', at(g.root, 0.72), 1002),
    label('hair', 'root hairs · die Wurzelhaare', 13, 545, 470, 'l', hairT, 1003),
    label('shoot', 'shoot · der Spross', 19, 500, 300, 'l', shootT, 1004),
    label('cot', 'seed leaves · die Keimblätter', 24, 790, 240, 'r', cotT, 1005),
    label('leaf', 'first leaves · die ersten Laubblätter', 29, 790, 80, 'r', leafT, 1006),
  ]);
});
