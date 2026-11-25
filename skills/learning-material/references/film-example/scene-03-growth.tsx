/* Scene 3 — Growth. One base picture (the shared rig) driven by the plant state; each sentence adds its change via k.at.
   Mechanisms (what moves, by how much, what it proves):
   s2  "a root comes out"      the coat splits, the pale root breaks out of the seed's point (sprout 5 -> 7.4)  -> root first
   s3  "grows down"            the root draws itself down through the soil (sprout -> 11)                     -> gravity, down
   s4  "a shoot grows up"      the hooked shoot pushes up through the soil (sprout -> 17.2)                    -> shoot second, up
   s5  "into the air"          the hook heaves the surface, cracks it, crumbs roll aside (-> 19.8)             -> out into the air
   s6  "Day after day"         counter day 1..4; at each day root + shoot step longer; a white ruler beside the plant
                               fills from root tip to plant top                                                 -> it gets longer
   s7/8 "from the inside"      gold blocks of building material leave the seed, travel up the shoot / down the root and
                               melt into the tips as they lengthen                                              -> grows from its own material
   s9  "next characteristic"   ink arrow from the shoot to box 4 of the seed's list, which pulses
   s10 "Growth."               green tick in box 4 + pill "growth · Wachstum"
   s11/12 pebble               the same ruler lifts off, turns flat and lays across the pebble; counter day 1..4, ruler fill
                               never changes; the pebble's list stays empty                                     -> no growth
   s13 "stands in the air"     seed leaves spread, first leaves unfold (sprout -> 32)
   s14 "something new"         dashed arrow from the seed leaves to the right edge
   s15 "Light."                warm gold light from the right (state.light) + glow + rays to the leaves. Held. */
import React from 'react';
import { scene, macro } from '@motion';
import { rig, pose, lists, tag, anchor, toStage, cardArt, BOX, State, plant, camOf } from '../drawings';

type Pt = [number, number];
const cl = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const seg = (p: number, a: number, b: number) => cl((p - a) / (b - a));
const eo = (x: number) => 1 - Math.pow(1 - cl(x), 3);
const eio = (x: number) => { x = cl(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const mix = (a: number, b: number, u: number) => a + (b - a) * u;
const RX = 790;                       // model x of the ruler (between the plant and the pebble)
const RY0 = 762, RY1 = 70;            // ruler span in model y (bottom of the box -> sky)

type T = Record<string, number>;
function times(k: any): T {
  const a = (s: string, o = 0) => k.at(s, o);
  const T: T = {
    root: a('a root comes out'), down: a('grows down'), shoot: a('a shoot grows up'), out: a('comes out of the soil'),
    air: a('into the air'), day: a('Day after day'), inside: a('from the inside'), mat: a('uses material'),
    next: a('the next characteristic'), growth: a('Growth.'), peb: a('And the pebble'), same: a('stays the same size'),
    stands: a('stands in the air'), nw: a('something new'), light: a('Light.'),
  };
  T.d2 = T.day + 1.6; T.d3 = T.inside - 0.4; T.d4 = T.mat + 0.4;          // the day counter steps
  T.p1 = T.peb + 1.5; T.p2 = T.same - 0.3; T.p3 = T.same + 0.45; T.p4 = T.same + 1.2;   // pebble days
  return T;
}

/* sprout (seedling-model seconds) as a function of scene time, timed to the narration */
function sproutAt(t: number, T: T) {
  const K: [number, number][] = [
    [4.4, 5], [T.root + 0.5, 7.6], [T.shoot - 0.2, 11.2], [T.out + 0.1, 17.2], [T.air + 0.6, 19.8],
  ];
  if (t < T.day) {
    if (t <= K[0][0]) return K[0][1];
    for (let i = 0; i < K.length - 1; i++) if (t < K[i + 1][0]) return mix(K[i][1], K[i + 1][1], (t - K[i][0]) / (K[i + 1][0] - K[i][0]));
    return K[K.length - 1][1];
  }
  // day steps: each day the plant steps longer (eased), then a slow creep; then the seedling finishes standing up
  const step = (at: number, d: number) => d * eio(seg(t, at, at + 1.3));
  let sp = 19.8 + step(T.d2, 1.8) + step(T.d3, 2.0) + step(T.d4, 2.0) + 1.0 * seg(t, T.d4 + 1.3, T.stands);
  sp += (32 - 26.6) * eio(seg(t, T.stands - 0.3, T.nw + 0.8));
  return sp + Math.max(0, t - (T.nw + 0.8)) * 0.4;
}
function stateAt(t: number, T: T): State {
  return { sprout: sproutAt(t, T), swell: 1, light: eo(seg(t, T.light - 0.25, T.light + 1.3)) };
}

const along = (pts: Pt[], u: number): Pt => {
  if (pts.length < 2) return pts[0];
  const f = cl(u) * (pts.length - 1), i = Math.min(pts.length - 2, Math.floor(f)), r = f - i;
  return [mix(pts[i][0], pts[i + 1][0], r), mix(pts[i][1], pts[i + 1][1], r)];
};

export default scene((t, k) => {
  const T = times(k), st = stateAt(t, T), pl = plant(st, t), cam = camOf(st, t, pl);
  const S = (q: Pt, z = 30) => toStage(q, st, t, z);
  const on = (a: number, s = 0.6) => (t < a ? 0 : k.spring(a, s));
  const off = (a: number, b: number, f = 0.45) => on(a) * (t < b ? 1 : Math.max(0, 1 - (t - b) / f));
  const W = '#fbfaf6', gold = k.C.gold;
  const P = BOX.pebble!;

  /* ---- gold blocks of building material: waiting in the seed, then flowing to the tips */
  const seedC: Pt = [668, 452];
  const blocks: React.ReactNode[] = [];
  const NB = 18, flow0 = T.inside - 0.5, flow1 = T.next - 0.6, TR = 2.4;
  const waitO = on(4.5, 0.8) * (1 - seg(t, flow1 + TR - 0.6, flow1 + TR + 0.2));
  for (let i = 0; i < NB; i++) {
    const r = k.rand(31 + i * 7), jx = (r() - 0.5) * 46, jy = (r() - 0.5) * 22, rot = r() * 40 - 20;
    const home: Pt = [seedC[0] + jx, seedC[1] + jy];
    const start = flow0 + (i / NB) * (flow1 - flow0), u = seg(t, start, start + TR);
    const up = i % 3 !== 2, path = up ? pl.stem : pl.root;
    let q: Pt = home, sz = 12, o = waitO;
    if (t >= start) {
      const e = eio(u), into: Pt = path[0];
      q = e < 0.12 ? [mix(home[0], into[0], e / 0.12), mix(home[1], into[1], e / 0.12)] : along(path, mix(0, 0.985, (e - 0.12) / 0.88));
      sz = 12 * (1 - eo(seg(u, 0.86, 1)));
      o = sz > 0.4 ? 1 : 0;
    }
    if (o <= 0.01 || sz <= 0.3) continue;
    const p = S(q, 16), s = sz * cam.s;
    blocks.push(<g key={'b' + i} transform={`translate(${p[0]} ${p[1]}) rotate(${rot})`} opacity={o}>
      <rect x={-s * 1.2} y={-s * 1.2} width={s * 2.4} height={s * 2.4} rx={s * 0.9} fill={gold} opacity={0.28} filter="url(#s3glow)" />
      <rect x={-s / 2} y={-s / 2} width={s} height={s} rx={s * 0.22} fill={gold} stroke="#fff3c2" strokeWidth={1.2} />
    </g>);
  }
  // a short glow at each tip as the blocks arrive
  const tipGlow = (q: Pt, key: string) => {
    let g = 0; for (let i = 0; i < NB; i++) { const st0 = flow0 + (i / NB) * (flow1 - flow0); if ((i % 3 !== 2) === (key === 'top')) g = Math.max(g, k.bump(t, st0 + TR * 0.9, 0.7)); }
    if (g < 0.02) return null; const p = S(q, 16);
    return <circle key={'tg' + key} cx={p[0]} cy={p[1]} r={22 * cam.s} fill={gold} opacity={0.45 * g} filter="url(#s3glow)" />;
  };

  /* ---- the ruler: beside the plant (root tip -> top), then laid flat across the pebble */
  const rootTip = pl.root[pl.root.length - 1], topY = Math.min(pl.yTop, BOX.soilY);
  const rA = S([RX, RY0]), rB = S([RX, RY1]);
  const plantR = { c: [(rA[0] + rB[0]) / 2, (rA[1] + rB[1]) / 2] as Pt, ang: -90, L: Math.hypot(rB[0] - rA[0], rB[1] - rA[1]), f0: Math.max(0, (RY0 - rootTip[1]) / (RY0 - RY1)), f1: (RY0 - topY) / (RY0 - RY1) };
  const pL = S([P.x - P.rx - 6, P.y - P.ry - 30]), pR = S([P.x + P.rx + 6, P.y - P.ry - 30]);
  const pebW = pR[0] - pL[0], pebR = { c: [(pL[0] + pR[0]) / 2, pL[1]] as Pt, ang: 0, L: pebW * 1.5, f0: 1 / 6, f1: 5 / 6 };
  const mv = eio(seg(t, T.peb + 0.1, T.p1));
  const R = { c: [mix(plantR.c[0], pebR.c[0], mv), mix(plantR.c[1], pebR.c[1], mv)] as Pt, ang: mix(plantR.ang, pebR.ang, mv), L: mix(plantR.L, pebR.L, mv), f0: mix(plantR.f0, pebR.f0, mv), f1: mix(plantR.f1, pebR.f1, mv) };
  const rulerO = on(T.day - 0.2, 0.7) * (1 - seg(t, T.p4 + 1.2, T.p4 + 1.8));
  const ruler = (() => {
    if (rulerO <= 0.01) return null;
    const a = R.ang * Math.PI / 180, dx = Math.cos(a), dy = Math.sin(a), nx = -dy, ny = dx;
    const at = (f: number): Pt => [R.c[0] + dx * R.L * (f - 0.5), R.c[1] + dy * R.L * (f - 0.5)];
    const A = at(0), B = at(1), draw = seg(t, T.day - 0.2, T.day + 0.6);
    const ticks: React.ReactNode[] = [];
    for (let i = 0; i <= 35; i++) {
      const f = i / 35; if (f > draw) break;
      const q = at(f), len = i % 5 === 0 ? 12 : 6;
      ticks.push(<line key={'rt' + i} x1={q[0]} y1={q[1]} x2={q[0] + nx * len} y2={q[1] + ny * len} stroke={W} strokeWidth={1.6} opacity={0.75} />);
    }
    const F0 = at(R.f0), F1 = at(Math.max(R.f0, R.f1)), cap = (q: Pt, kk: string) => <line key={kk} x1={q[0] - nx * 11} y1={q[1] - ny * 11} x2={q[0] + nx * 15} y2={q[1] + ny * 15} stroke={W} strokeWidth={3.4} strokeLinecap="round" />;
    // guides: plant top / root tip -> ruler (plant phase); pebble edges -> ruler (pebble phase)
    const gp = (1 - mv) * seg(t, T.day + 0.3, T.day + 0.9), gq = seg(t, T.p1 - 0.3, T.p1 + 0.3);
    const topP = S([pl.top[0], topY], 3), tipP = S(rootTip, 2);
    const pe1 = S([P.x - P.rx + 4, P.y], 30), pe2 = S([P.x + P.rx - 4, P.y], 30);
    return <g key="ruler" opacity={rulerO} filter="url(#gmLine)">
      <line x1={A[0]} y1={A[1]} x2={mix(A[0], B[0], draw)} y2={mix(A[1], B[1], draw)} stroke={W} strokeWidth={2} opacity={0.8} />
      {ticks}
      {draw > 0.9 ? <g>
        <line x1={F0[0]} y1={F0[1]} x2={F1[0]} y2={F1[1]} stroke={W} strokeWidth={7} strokeLinecap="round" opacity={0.95} />
        {cap(F0, 'c0')}{cap(F1, 'c1')}
      </g> : null}
      {gp > 0.01 ? <g opacity={gp}>
        <line x1={topP[0]} y1={topP[1]} x2={at(R.f1)[0]} y2={at(R.f1)[1]} stroke={W} strokeWidth={1.8} strokeDasharray="6 7" opacity={0.85} />
        <line x1={tipP[0]} y1={tipP[1]} x2={at(R.f0)[0]} y2={at(R.f0)[1]} stroke={W} strokeWidth={1.8} strokeDasharray="6 7" opacity={0.85} />
      </g> : null}
      {gq > 0.01 ? <g opacity={gq}>
        <line x1={pe1[0]} y1={pe1[1]} x2={F0[0]} y2={F0[1]} stroke={W} strokeWidth={1.8} strokeDasharray="6 7" opacity={0.85} />
        <line x1={pe2[0]} y1={pe2[1]} x2={F1[0]} y2={F1[1]} stroke={W} strokeWidth={1.8} strokeDasharray="6 7" opacity={0.85} />
      </g> : null}
    </g>;
  })();

  /* ---- day counter: beside the ruler top, then over the pebble */
  const plantDay = t < T.d2 ? 1 : t < T.d3 ? 2 : t < T.d4 ? 3 : 4;
  const pebDay = t < T.p2 ? 1 : t < T.p3 ? 2 : t < T.p4 ? 3 : 4;
  const inPeb = t >= T.p1 - 0.3;
  const day = inPeb ? pebDay : plantDay;
  const dayAt = inPeb ? [T.p1, T.p2, T.p3, T.p4][pebDay - 1] : [T.day, T.d2, T.d3, T.d4][plantDay - 1];
  const cA: Pt = [S([RX, RY1])[0] + 26, S([RX, 300])[1]], cB: Pt = [pebR.c[0], pebR.c[1] - 52];
  const cpos: Pt = [mix(cA[0], cB[0], mv), mix(cA[1], cB[1], mv)];
  const counterO = rulerO * (t < T.peb ? 1 : t < T.p1 - 0.3 ? 1 - 0.6 * seg(t, T.peb, T.peb + 0.3) : 1);
  const bumpS = 1 + 0.12 * k.bump(t, dayAt, 0.5);
  const counter = counterO > 0.01 ? <g key="ctr" transform={`translate(${cpos[0]} ${cpos[1]}) scale(${bumpS}) translate(${-cpos[0]} ${-cpos[1]})`}>
    {tag(k, `day ${day} · Tag ${day}`, cpos[0], cpos[1], mv > 0.5 ? 'middle' : 'start', null, counterO)}
  </g> : null;

  /* ---- s9: ink arrow from the shoot to box 4 of the seed's list */
  const box4: Pt = [478, 70 + 20 + 30 + 14 + 3 * 37 + 18.5];
  const sh = anchor('stem', st, t);
  const arrD = `M${sh[0] - 14} ${sh[1] - 6} C${sh[0] - 70} ${sh[1] - 40} ${box4[0] + 90} ${box4[1] + 30} ${box4[0] + 6} ${box4[1]}`;
  const arrP = eo(seg(t, T.next + 0.1, T.next + 1.1)), arrO = arrP > 0 ? 1 - seg(t, T.growth + 1.0, T.growth + 1.6) : 0;
  const arrow = arrO > 0.01 ? <g key="arr4" opacity={arrO} filter="url(#gmLine)">
    {k.ink(arrD, arrP, { color: W, w: 3.2 })}
    {arrP > 0.95 ? <path d={`M${box4[0] + 20} ${box4[1] - 9} L${box4[0] + 5} ${box4[1]} L${box4[0] + 20} ${box4[1] + 9}`} fill="none" stroke={W} strokeWidth={3.2} strokeLinecap="round" strokeLinejoin="round" /> : null}
  </g> : null;

  /* ---- s14/s15: the dashed arrow to the right edge, then the warm light from the right */
  const cot = anchor('seed-leaf', st, t);
  const dP = eo(seg(t, T.nw + 0.1, T.nw + 1.3)), dO = dP > 0 ? 1 - seg(t, T.light + 0.6, T.light + 1.2) : 0;
  const dash = dO > 0.01 ? <g key="dash" opacity={dO} filter="url(#gmLine)">
    <path d={`M${cot[0] + 40} ${cot[1] - 10} Q 1100 300 1545 360`} fill="none" stroke={W} strokeWidth={3} strokeDasharray="10 11" clipPath="url(#s3dashClip)" />
  </g> : null;
  const lt = st.light ?? 0;
  const lead = cot, rays = [-70, -10, 50].map((dy, i) => {
    const p = eo(seg(t, T.light + 0.3 + i * 0.18, T.light + 1.3 + i * 0.18));
    if (p <= 0) return null;
    const x0 = 1590, y0 = 300 + dy * 1.4, x1 = mix(x0, lead[0] + 50, p), y1 = mix(y0, lead[1] + dy * 0.25, p);
    return <line key={'ray' + i} x1={x0} y1={y0} x2={x1} y2={y1} stroke={gold} strokeWidth={5} strokeLinecap="round" opacity={0.55} filter="url(#s3glow)" />;
  });
  const lightGlow = lt > 0.01 ? <g key="lglow" opacity={lt}>
    <rect x={700} y={0} width={900} height={BOX.soilY + 40} fill="url(#s3light)" />
    {rays}
  </g> : null;

  return k.all([
    k.three('rig', 0, 0, 1600, 900, { setup: (TH: any, sc: any) => rig(TH, sc), draw: (o: any, tt: number, c: any) => pose(o, stateAt(tt, T), tt, c), fov: 30 }),
    <defs key="s3defs">
      <filter id="s3glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="6" /></filter>
      <radialGradient id="s3light" cx="1" cy="0.55" r="0.9"><stop offset="0" stopColor={gold} stopOpacity="0.75" /><stop offset="0.45" stopColor={gold} stopOpacity="0.18" /><stop offset="1" stopColor={gold} stopOpacity="0" /></radialGradient>
      <clipPath id="s3dashClip"><rect x={0} y={0} width={cot[0] + 40 + (1545 - cot[0] - 40) * dP} height={900} /></clipPath>
    </defs>,
    lightGlow,
    macro.glassDefs(BOX.soilY),
    macro.zoomG('glass-z', cam.s, cam.P, macro.glass(t, BOX.soilY)),
    macro.vignette(),
    blocks.length ? <g key="blocks">{blocks}</g> : null,
    tipGlow(pl.top, 'top'), tipGlow(rootTip, 'root'),
    ruler, counter,
    lists(k, [3], { tickAt: { 4: T.growth }, pulse: [4], pulseAt: { 4: T.next + 1.0 }, compact: eio(seg(t, T.stands - 0.6, T.stands + 0.6)) }),
    arrow, dash,
    tag(k, 'root · die Wurzel', 470, 720, 'end', anchor('root', st, t), off(T.root + 0.9, T.shoot + 0.2)),
    tag(k, 'shoot · der Spross', 470, 440, 'end', anchor('shoot', st, t), off(T.shoot + 0.6, T.day + 0.6)),
    tag(k, 'building material · die Baustoffe', 40, 740, 'start', S([seedC[0] - 20, seedC[1] + 20], 16), off(T.inside, T.next)),
    tag(k, 'growth · Wachstum', 40, 425, 'start', null, off(T.growth + 0.15, T.peb)),
    tag(k, 'pebble · der Kieselstein', 1330, 745, 'middle', anchor('pebble', st, t), off(T.peb + 0.2, T.p4 + 1.0)),
    tag(k, 'seed leaves · die Keimblätter', 760, 290, 'start', anchor('seed-leaf', st, t), off(T.stands + 0.3, T.nw - 0.1)),
    tag(k, 'first leaves · die ersten Laubblätter', 760, 370, 'start', anchor('first-leaf', st, t), off(T.stands + 1.2, T.nw - 0.1)),
    tag(k, 'light · das Licht', 1560, 440, 'end', null, on(T.light + 0.35)),
  ]);
}, { card: cardArt('seedling') });
