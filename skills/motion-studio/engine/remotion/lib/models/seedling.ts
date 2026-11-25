/* models/seedling.ts — a botanically ordered germination as pure geometry of time t (seconds in the scene), for any look.
   `import { seedling } from '@motion'; const g = seedling.sprout(t, { J: [620, 472], T0: 5, T1: 32, bend: (t) => 0 });`
   Draw g.root / g.hairs / g.laterals / g.shoot / cotyledons / leaves / crumbs in your look (macro: see looks/macro.tsx).
   Order (epigeal seed, e.g. sunflower/bean):
     swell (water in) -> coat splits at the pointed end -> root (radicle) out first, turns DOWN (gravity), root hairs behind
     the tip (never at the tip) -> hooked shoot (hypocotyl hook) pushes up, seed leaves pulled out backwards, pale ->
     hook breaks the soil, crumbs pushed aside -> hook straightens, seed leaves lifted, they green in the light ->
     seed leaves (cotyledons) spring open -> side roots branch -> first true leaves grow from between them.
   Screen coords: 1600 x 900, y down. Heading in degrees: 0 = right, 90 = down, -90 = up. */
export type Pt = [number, number];

export const W = 1600, H = 900;
export const SOIL_Y = 400, SOIL_Y0 = 400, SOIL_BOT = 768, SOIL_X0 = 0, SOIL_X1 = 1600;  // cut-open soil block
export const J: Pt = [620, 472]; const J0 = J;                                           // the seed's pointed end: root and shoot start here
export const SEED = { len: 128, wid: 70, ang: -20 };                       // axis from J to the blunt end (up-right)
export const PEB = { x: 1130, y: 560, rx: 112, ry: 76, rot: -8 };            // the pebble: never changes
export const T0 = 5, T1 = 32; const T00 = 5, T10 = 32;                                              // germination runs t 5 s -> 32 s, then holds + sways

const cl = (x: number) => Math.max(0, Math.min(1, x));
export const seg = (p: number, a: number, b: number) => cl((p - a) / (b - a));
export const eo = (x: number) => 1 - Math.pow(1 - cl(x), 3);
export const eio = (x: number) => { x = cl(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
/** underdamped spring 0 -> 1 (damping ratio ~0.55, ~6 % overshoot), settles by x = 1 */
export const spr = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 - Math.exp(-6 * x) * Math.cos(9.5 * x) * (1 - x * 0.02));
const R = Math.PI / 180;

export function walk(start: Pt, L: number, heading: (s: number) => number, step = 3): Pt[] {
  const pts: Pt[] = [[start[0], start[1]]]; let x = start[0], y = start[1];
  for (let s = 0; s < L; s += step) { const ds = Math.min(step, L - s), h = heading(s) * R; x += Math.cos(h) * ds; y += Math.sin(h) * ds; pts.push([x, y]); }
  return pts;
}

/** Catmull-Rom through points -> smooth SVG path d (open) */
export function smooth(pts: Pt[]): string {
  if (pts.length < 2) return '';
  let d = `M${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
    const c1: Pt = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6], c2: Pt = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += `C${c1[0].toFixed(1)} ${c1[1].toFixed(1)} ${c2[0].toFixed(1)} ${c2[1].toFixed(1)} ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
  }
  return d;
}

/** closed outline of a tapered tube along pts: width w0 at start -> w1 at end, round tip */
export function tube(pts: Pt[], w0: number, w1: number): string {
  if (pts.length < 2) return '';
  const n = pts.length, L: Pt[] = [], Rr: Pt[] = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], m = Math.hypot(dx, dy) || 1;
    const w = (w0 + (w1 - w0) * (i / (n - 1))) / 2, nx = -dy / m, ny = dx / m;
    L.push([pts[i][0] + nx * w, pts[i][1] + ny * w]); Rr.push([pts[i][0] - nx * w, pts[i][1] - ny * w]);
  }
  const e = pts[n - 1], ang = Math.atan2(e[1] - pts[n - 2][1], e[0] - pts[n - 2][0]), r = w1 / 2;
  const cap: Pt = [e[0] + Math.cos(ang) * r, e[1] + Math.sin(ang) * r];
  const f = (q: Pt) => `${q[0].toFixed(1)} ${q[1].toFixed(1)}`;
  return `M${f(L[0])}` + L.slice(1).map((q) => `L${f(q)}`).join('') + `Q${f(cap)} ${f(Rr[n - 1])}` + Rr.slice(0, -1).reverse().map((q) => `L${f(q)}`).join('') + 'Z';
}

export type Hair = { x: number; y: number; ang: number; len: number };
export type Crumb = { x: number; y: number; r: number; rot: number; o: number };
export type Sprout = {
  p: number; t: number;
  swell: number; split: number;                       // seed scale 1 -> 1.12; coat split 0 -> 1 (halves open ~14 deg)
  root: Pt[]; rootW: [number, number];                 // main root centreline (from J), width base -> tip
  hairs: Hair[];                                       // root hairs, behind the tip only
  laterals: Pt[][];                                    // side roots
  shoot: Pt[]; shootW: [number, number];               // hypocotyl centreline (from J)
  tip: Pt; tipAng: number;                             // end of the shoot and its heading
  cotScale: number; cotOpen: number; cotAng: [number, number]; cotLen: number;   // seed leaves (cotyledons) at the tip
  green: number;                                       // 0 pale yellow (in the dark soil) -> 1 green (in light)
  leaf: number; leafAng: [number, number]; leafLen: number;                       // first true leaves
  crack: number; crackX: number; crumbs: Crumb[];      // soil breaking at the surface
  pebble: typeof PEB;
};

const ROOT_MAX0 = 285, LH = 70;

export type SeedlingOpts = {
  J?: Pt; soilY?: number; T0?: number; T1?: number;
  bend?: (t: number) => number;   // degrees the upper shoot bends (+ = toward the right): phototropism toward a side light
  tall?: number;                  // extra shoot length after germination (units), e.g. grown over days later in the film
  rootMax?: number;
};

export function sprout(t: number, o: SeedlingOpts = {}): Sprout {
  const J = o.J || J0, SOIL_Y = o.soilY ?? SOIL_Y0, T0 = o.T0 ?? T00, T1 = o.T1 ?? T10, ROOT_MAX = o.rootMax ?? ROOT_MAX0, B = o.bend ? o.bend(t) : 0;
  const p = cl((t - T0) / (T1 - T0)), sway = p > 0.6 ? Math.sin(t * 1.1) * 1.6 * eo(seg(p, 0.6, 0.75)) : 0;
  const swell = 1 + 0.12 * eo(seg(p, 0, 0.08)), split = eo(seg(p, 0.07, 0.14));

  // root: out first, starts down-left along the seed's point, bends to straight down (gravitropism), slight meander
  const Lr = ROOT_MAX * (0.72 * eo(seg(p, 0.08, 0.45)) + 0.28 * seg(p, 0.45, 1));
  const rootH = (s: number) => 90 + 40 * Math.exp(-s / 60) + 4 * Math.sin(s / 30);
  const root = walk(J, Lr, rootH);
  const hairs: Hair[] = [];
  for (let s = 26, i = 0; s < Lr - 36; s += 9, i++) {
    const idx = Math.min(root.length - 1, Math.round(s / 3)), q = root[idx], side = i % 2 ? 1 : -1;
    const len = 19 * cl((Lr - 36 - s) / 46) * (0.75 + 0.25 * Math.sin(i * 2.3));
    hairs.push({ x: q[0], y: q[1], ang: rootH(s) + side * 72, len });
  }
  const laterals: Pt[][] = [];
  [95, 145, 195, 240].forEach((s, i) => {
    const ps = 0.55 + 0.08 * i, L = 95 * eo(seg(p, ps, ps + 0.3)) * (1 - i * 0.12);
    if (L < 1 || s > Lr - 55) return;
    const base = rootH(s) + (i % 2 ? 62 : -62), q = root[Math.min(root.length - 1, Math.round(s / 3))];
    laterals.push(walk(q, L, (u) => base + (90 - base) * (1 - Math.exp(-u / 70))));
  });

  // shoot: hooked hypocotyl pushes up; the hook clears the soil at p 0.5, straightens 0.52 -> 0.66, keeps lengthening
  const Ls = 130 * eio(seg(p, 0.2, 0.5)) + 60 * eo(seg(p, 0.5, 0.66)) + 170 * eo(seg(p, 0.66, 1)) + (o.tall || 0);
  const theta = 180 * (1 - eio(seg(p, 0.52, 0.66)));
  const shootH = (s: number) => -90 + theta * cl((s - (Ls - LH)) / LH) + sway * (s / Math.max(1, Ls)) + B * Math.pow(s / Math.max(1, Ls), 2) * 2;
  const shoot = walk(J, Ls, shootH);
  const tip = shoot[shoot.length - 1], tipAng = shootH(Ls);

  const cotOpen = spr(seg(p, 0.66, 0.8)), cotScale = eo(cl(Ls / 60));
  const cotAng: [number, number] = [tipAng - 78 * cotOpen, tipAng + 78 * cotOpen];
  const leaf = eo(seg(p, 0.78, 1));
  const leafAng: [number, number] = [tipAng - 32, tipAng + 32];

  // the soil cracks where the hook comes through; crumbs are pushed out and roll aside
  const crackX = J[0] + 22, crack = eo(seg(p, 0.46, 0.54)), u = seg(p, 0.47, 0.6);
  const crumbs: Crumb[] = [];
  for (let i = 0; i < 9; i++) {
    const dir = i % 2 ? 1 : -1, vx = dir * (26 + 13 * i), up = 38 + (i % 3) * 14, e = eo(u);
    crumbs.push({ x: crackX + vx * e, y: SOIL_Y - 4 - up * Math.sin(Math.PI * Math.min(1, u * 1.3)) * (1 - e * 0.6) + 0 * e, r: 4 + (i % 4) * 1.6, rot: dir * 140 * e, o: u > 0 ? 1 : 0 });
  }

  return {
    p, t, swell, split, root, rootW: [11, 6], hairs, laterals, shoot, shootW: [14, 11], tip, tipAng,
    cotScale, cotOpen, cotAng, cotLen: 78 * cotScale, green: eo(seg(p, 0.55, 0.76)),
    leaf, leafAng, leafLen: 92 * leaf, crack, crackX, crumbs, pebble: PEB,
  };
}
