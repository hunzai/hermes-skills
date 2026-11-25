/* drawings.tsx — the ONE shared rig of this film (macro look: nature-documentary realism, three.js inside Remotion).
   Seed LEFT, pebble RIGHT, in the glass-fronted box of wet soil; the plant is ONE continuous life driven by a plain state:
     st = { sprout, swell, bend, tall, bud, bloom, seeds, light, cam }   (see State below)
   A scene picks its moments by computing st from t:
     k.three('macro', 0, 0, 1600, 900, { setup: (T, sc) => rig(T, sc), draw: (o, t, cam) => pose(o, state(t), t, cam), fov: 30 })
   then SVG on top: macro.glassDefs / glass / vignette, lists(k, ticks, …), tag(k, …, anchor('leaf', state(t), t), o).
   Everything is a pure function of (st, t): frames render out of order. Geometry rebuilt per frame is disposed (macro.setGeo). */
import React from 'react';
import { macro, seedling } from '@motion';

type Pt = [number, number];
type Kit = any;
const { RAD, hex, lerp3 } = macro;
const { seg, eo, eio } = seedling;
const cl = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const mix = (a: number, b: number, u: number) => a + (b - a) * u;
const D = 1500;   // camera distance of the macro look (looks/macro.tsx)

/* ------------------------------------------------------------------ constants */
export const BOX: macro.Box = {
  soilY: seedling.SOIL_Y, soilBot: seedling.SOIL_BOT, gapX: seedling.J[0] + 22,
  seed: { J: seedling.J, ...seedling.SEED }, pebble: seedling.PEB,
};
/** stage layout (1600 x 900, y down). Lists: top-left (seed) and top-right (pebble) under a heading pill at the top centre. */
export const STAGE = {
  W: 1600, H: 900, soilY: seedling.SOIL_Y, soilBot: seedling.SOIL_BOT, J: seedling.J as Pt, PEB: seedling.PEB, plantX: seedling.J[0],
  heading: { cx: 800, y: 18, h: 40 },
  seedList: { x: 26, y: 70 }, pebbleList: { right: 1574, y: 70 },   // full size: ~440 x 290 each, bottom ≈ 360
  compactScale: 0.86,                                                  // o.compact: ~380 x 250, bottom ≈ 300
  labelSafe: { top: 380, left: 470, right: 1130 },                     // free sky for tags while the full lists show
};
export const LIFE: [string, string][] = [
  ['movement', 'Bewegung'], ['sensitivity', 'Reizbarkeit'], ['metabolism', 'Stoffwechsel'],
  ['growth', 'Wachstum'], ['reproduction', 'Fortpflanzung'], ['made of cells', 'Aufbau aus Zellen'],
];

export type Cam = { s: number; P: Pt; sx: number; sy: number };
export type State = {
  sprout?: number;   // seconds into seedling.sprout: 0 dry seed … 5 starts … 32 seedling done (seed leaves + first leaves)
  swell?: number;    // 0..1 the dry seed takes in water and swells (before germination)
  bend?: number;     // degrees the shoot turns toward a light on the right (phototropism); ~25 = clearly bent
  tall?: number;     // 0..1 seedling -> tall leafy plant, 4 leaf pairs, thick stem, bigger roots
  bud?: number;      // 0..1 a green flower bud forms at the top
  bloom?: number;    // 0..1 the bud opens into a sunflower head and turns to face the camera
  seeds?: number;    // 0..1 the disc florets turn into striped seeds, outer rings first
  light?: number;    // 0..1 warm light from the right (the window) on the plant
  cam?: Partial<Cam>;   // override the automatic camera (give s and P together)
};

/* ------------------------------------------------------------------ the plant: pure geometry of (st, t) */
const E_MAX = 470;                                   // epicotyl length at tall = 1 (model units above the seed-leaf node)
const NODE_F = [0.2, 0.47, 0.72, 0.9];               // leaf-pair nodes as a fraction of the epicotyl
const HEAD_R = 80, PETAL_L = 84;
type Leaf = { base: Pt; z: number; ang: number; yaw: number; roll: number; len: number };
export type Plant = ReturnType<typeof plant>;

function headingAt(pts: Pt[], i: number) {
  const a = pts[Math.max(0, i - 2)], b = pts[Math.min(pts.length - 1, i + 2)];
  return Math.atan2(b[1] - a[1], b[0] - a[0]) / RAD;
}
function walkTo(start: Pt, L: number, h: (s: number) => number) { return seedling.walk(start, L, h, 3); }

export function plant(st: State, t: number) {
  const sp = st.sprout ?? 0, tl = cl(st.tall ?? 0), bendIn = st.bend ?? 0;
  const B = bendIn * (1 - 0.55 * eo(tl));                           // new growth straightens toward the vertical as it gets tall
  const g = seedling.sprout(sp, { bend: () => B });
  const life = eo(seg(sp, 30, 34));                                  // gentle sway once the seedling stands in the air
  const sway = Math.sin(t * 0.9) * 1.3 * life;

  // epicotyl: from the seed-leaf node up, easing from the seedling's tip heading to upright, a small lean to the light
  const E = E_MAX * eio(tl), h0 = g.tipAng, hUp = -90 + bendIn * 0.3 + sway;
  const ext = E > 0.5 ? walkTo(g.tip, E, (s) => h0 + (hUp - h0) * (1 - Math.exp(-s / 80))) : [g.tip];
  const stem = g.shoot.concat(ext.slice(1));
  const nShoot = g.shoot.length - 1;
  const top = stem[stem.length - 1], topAng = headingAt(stem, stem.length - 1);
  const stemW: [number, number] = [g.shootW[0] + 16 * eo(tl), g.shootW[1] + 3 * eo(tl)];

  // roots: the seedling's root, thicker; side roots keep growing as the plant gets tall
  const root = g.root, rootW: [number, number] = [g.rootW[0] + 5 * eo(tl), g.rootW[1] + 1 * eo(tl)];
  const laterals = g.laterals.map((l, i) => {
    const more = 75 * eo(tl) * (1 - 0.15 * i);
    if (more < 1 || l.length < 2) return l;
    const h = headingAt(l, l.length - 1);
    return l.concat(walkTo(l[l.length - 1], more, (s) => h + (90 - h) * (1 - Math.exp(-s / 60)) + 6 * Math.sin(s / 25 + i)).slice(1));
  });

  // seed leaves at node 0 (the seedling tip), first leaves -> node 1, then three more pairs
  const life2 = (i: number) => (life > 0 ? Math.sin(t * 1.3 + i * 2) * 1.6 * life : 0);
  const node0 = g.tip;
  const cotyl: Leaf[] = [0, 1].map((i) => ({ base: node0, z: i ? 5 : 11, ang: g.cotAng[i] + life2(i) + (i ? 18 : -18) * eo(tl), yaw: 0, roll: i ? 0.18 : -0.18, len: g.cotLen * (1 + 0.15 * eo(tl)) }));
  const leaves: Leaf[] = [];
  const at = (s: number) => { const i = Math.min(ext.length - 1, Math.max(0, Math.round(s / 3))); return { p: ext[i], h: headingAt(ext, i) }; };
  const LMAX = [165, 150, 122, 80], SPREAD = [84, 72, 60, 46];
  for (let n = 0; n < 4; n++) {
    const born = [0, 0.14, 0.36, 0.6][n], grow = n === 0 ? 1 : eo(seg(tl, born, born + 0.4));
    const age = eo(seg(tl, born, Math.min(1, born + 0.6)));
    let len = n === 0 ? g.leafLen + (LMAX[0] - 92) * eo(seg(tl, 0, 0.6)) : LMAX[n] * grow;
    const q = n === 0 && E <= 0.5 ? { p: g.tip, h: g.tipAng } : at(E * NODE_F[n]);
    const spread = n === 0 ? 32 + (SPREAD[0] - 32) * age : 26 + (SPREAD[n] - 26) * age;
    const yaw = n % 2 ? 50 * RAD : 0;
    [0, 1].forEach((i) => {
      const w = life > 0 ? Math.sin(t * 1.7 + i * 1.3 + n) * 2.4 * life : 0;
      leaves.push({ base: q.p, z: n % 2 ? 6 : 8 + (i ? 0 : 1), ang: q.h + (i ? spread : -spread) + w, yaw, roll: i ? 0.3 : -0.3, len: Math.max(0, len) });
    });
  }

  // flower: bud on the apex, opens, turns to face the camera; seeds ripen outer rings first
  const bud = eo(cl(st.bud ?? 0)), bl = cl(st.bloom ?? 0), sd = cl(st.seeds ?? 0);
  const face = eio(seg(bl, 0.05, 0.6));
  const R = bud <= 0 ? 0 : mix(6, 24, bud) + (HEAD_R - 24) * eo(seg(bl, 0.08, 0.8));
  const bractOpen = eo(seg(bl, 0.03, 0.55)), petalOpen = eo(seg(bl, 0.22, 0.95)), petalLen = PETAL_L * eo(seg(bl, 0.12, 0.85));
  const up: Pt = [Math.cos(topAng * RAD), Math.sin(topAng * RAD)];
  const nod = Math.sin(t * 0.7) * 1.2 * bud;
  const hc: Pt = [top[0] + up[0] * R * mix(0.55, 0.12, face), top[1] + up[1] * R * mix(0.55, 0.12, face)];
  const hz = 3 + R * 0.5 * face;
  const head = { R, bud, bloom: bl, seeds: sd, face, bractOpen, petalOpen, petalLen, c: hc, z: hz, tilt: (topAng + 90) + nod };

  // highest point of the plant (for the camera)
  let yTop = Math.min(top[1], node0[1]);
  [...cotyl, ...leaves].forEach((l) => { if (l.len > 1) yTop = Math.min(yTop, l.base[1] + Math.sin(l.ang * RAD) * l.len * Math.cos(l.yaw)); });
  if (R > 0) yTop = Math.min(yTop, hc[1] - mix(R * 1.25, R + petalLen * petalOpen + 6, face));

  return { g, stem, nShoot, stemW, top, topAng, root, rootW, laterals, hairs: g.hairs, cotyl, leaves, head, yTop, ext, E, tall: tl };
}

/* ------------------------------------------------------------------ camera: frames the subject from the state */
/** camera from a stage mapping stage = s * model + c (the macro shift lens: P = c / (1 - s)) */
function camFromMap(s: number, c: Pt, t: number): Cam {
  if (Math.abs(1 - s) < 1e-4) s = 1 - 1e-4;
  const cy = (450 - c[1]) / s;                                         // model y at the frame centre
  return { s, P: [c[0] / (1 - s), c[1] / (1 - s)], sx: 800 + 22 * Math.sin(t * 0.11), sy: cy - 265 + 8 * Math.sin(t * 0.083 + 1) };
}
export function autoCam(st: State, t: number, pl: Plant = plant(st, t)): Cam {
  // A: close on the dry / swelling seed with the pebble in frame
  const sA = 1.15, cA: Pt = [820 - sA * 860, 560 - sA * 520];
  // B/C: fit the plant from its top (stage y ≈ 112) to the soil below; pull back (to ~0.68) as it gets tall
  const yTop = pl.yTop, yBot = 845 - 265 * cl((8 - yTop) / 528);
  const sB = Math.min(0.92, 770 / (yBot - yTop + 20)), cB: Pt = [800 * (1 - sB), 880 - sB * yBot];
  const w = eio(seg(st.sprout ?? 0, 13, 27));
  const breath = 1 + 0.01 * Math.sin(t * 0.21);
  const s = mix(sA, sB, w) * breath, c: Pt = [mix(cA[0], cB[0], w), mix(cA[1], cB[1], w)];
  // keep the zoom about the same frame centre when breathing
  const c2: Pt = [c[0] + 800 * (1 - breath) * 0, c[1]];
  return camFromMap(s, c2, t);
}
export function camOf(st: State, t: number, pl?: Plant): Cam {
  const a = autoCam(st, t, pl);
  return st.cam ? { ...a, ...st.cam } as Cam : a;
}
/** a camera that puts model point q at stage point to with zoom s (e.g. close on the flower head: camAt(part('flower', st, t).q, [800, 450], 2.2, t)) */
export function camAt(q: Pt, to: Pt, s: number, t = 0): Cam { return camFromMap(s, [to[0] - s * q[0], to[1] - s * q[1]], t); }
/** blend two cameras (u 0..1) through their stage mappings — use for a push-in from the automatic camera */
export function camMix(a: Cam, b: Cam, u: number): Cam {
  const ca: Pt = [a.P[0] * (1 - a.s), a.P[1] * (1 - a.s)], cb: Pt = [b.P[0] * (1 - b.s), b.P[1] * (1 - b.s)];
  const s = mix(a.s, b.s, u), c: Pt = [mix(ca[0], cb[0], u), mix(ca[1], cb[1], u)];
  const r = camFromMap(s, c, 0); return { ...r, sx: mix(a.sx, b.sx, u), sy: mix(a.sy, b.sy, u) };
}
/** model point (+ depth z toward the camera) -> stage point under camera c */
export function project(q: Pt, z: number, c: Cam): Pt {
  const f = D / (D - z), p: Pt = [c.sx + (q[0] - c.sx) * f, c.sy + (q[1] - c.sy) * f];
  return macro.zoomPt(p, c.s, c.P);
}

/* ------------------------------------------------------------------ named parts (model point + depth) and stage anchors */
export const PARTS = ['seed', 'pebble', 'root', 'root-tip', 'root-hairs', 'shoot', 'stem', 'seed-leaf', 'leaf', 'first-leaf', 'top', 'bud', 'flower', 'petal', 'seeds', 'soil'] as const;
export function part(name: string, st: State, t: number, pl: Plant = plant(st, t)): { q: Pt; z: number } {
  const S = BOX.seed!, P = BOX.pebble!, alongP = (pts: Pt[], u: number) => pts[Math.min(pts.length - 1, Math.max(0, Math.round((pts.length - 1) * u)))];
  const tipOf = (l: Leaf, u = 0.6): Pt => [l.base[0] + Math.cos(l.ang * RAD) * l.len * u * Math.cos(l.yaw), l.base[1] + Math.sin(l.ang * RAD) * l.len * u];
  const H = pl.head;
  switch (name) {
    case 'seed': return { q: [S.J[0] + Math.cos(S.ang * RAD) * S.len * 0.5, S.J[1] + Math.sin(S.ang * RAD) * S.len * 0.5 + 6], z: 20 };
    case 'pebble': return { q: [P.x, P.y], z: 30 };
    case 'soil': return { q: [880, 640], z: 0 };
    case 'root': return { q: alongP(pl.root, 0.7), z: 2 };
    case 'root-tip': return { q: pl.root[pl.root.length - 1], z: 2 };
    case 'root-hairs': {
      const h = pl.hairs.length ? pl.hairs[Math.min(pl.hairs.length - 1, Math.floor(pl.hairs.length * 0.35) * 2)] : null;
      return h ? { q: [h.x + Math.cos(h.ang * RAD) * h.len * 0.7, h.y + Math.sin(h.ang * RAD) * h.len * 0.7], z: 2 } : { q: alongP(pl.root, 0.5), z: 2 };
    }
    case 'shoot': {   // middle of the part above the soil (or of the shoot while it is still under ground)
      const above = pl.stem.filter((q) => q[1] < BOX.soilY - 4);
      return { q: above.length > 6 ? alongP(above, pl.tall > 0.05 ? 0.25 : 0.5) : alongP(pl.g.shoot, 0.6), z: 3 };
    }
    case 'stem': { const above = pl.stem.filter((q) => q[1] < BOX.soilY - 4); return { q: above.length ? alongP(above, 0.55) : alongP(pl.stem, 0.6), z: 3 }; }
    case 'seed-leaf': return { q: tipOf(pl.cotyl[1]), z: 8 };
    case 'first-leaf': return { q: tipOf(pl.leaves[1]), z: 8 };
    case 'leaf': { const i = pl.tall > 0.3 ? 2 : 1; return { q: tipOf(pl.leaves[i], 0.62), z: 8 }; }   // the big leaf on the light side
    case 'top': return { q: pl.top, z: 3 };
    case 'bud': case 'flower': return { q: pl.head.R > 0 ? pl.head.c : pl.top, z: pl.head.z };
    case 'petal': { const a = -30 * RAD, r = H.R + H.petalLen * 0.6 * H.petalOpen; return { q: [H.c[0] + Math.cos(a) * r, H.c[1] + Math.sin(a) * r * H.face], z: H.z }; }
    case 'seeds': { const a = 25 * RAD, r = H.R * 0.62; return { q: [H.c[0] + Math.cos(a) * r, H.c[1] + Math.sin(a) * r * H.face], z: H.z + 6 }; }
  }
  throw new Error('drawings.part: unknown part ' + name + ' (have: ' + PARTS.join(', ') + ')');
}
/** stage point of a named part under the current camera, for label leaders: tag(k, 'leaf · das Blatt', x, y, 'start', anchor('leaf', st, t), o) */
export function anchor(name: string, st: State, t: number): Pt {
  const pl = plant(st, t), p = part(name, st, t, pl);
  return project(p.q, p.z, camOf(st, t, pl));
}
/** model point -> stage under the state's camera (for SVG drawn in model coordinates: water drops, rays, rulers) */
export function toStage(q: Pt, st: State, t: number, z = 0): Pt { return project(q, z, camOf(st, t)); }
export const tag = macro.tag;

/* ------------------------------------------------------------------ rig: build once */
function mirrorUV(geo: any, u0: number, u1: number) {   // map the plane's u 0..1 onto u0..u1 (texture set to mirrored repeat)
  const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setX(i, u0 + (u1 - u0) * uv.getX(i)); uv.needsUpdate = true;
}
function mirrorTex(THREE: any, m: any) { ['map', 'bumpMap', 'roughnessMap'].forEach((k) => { if (m[k]) { m[k].wrapS = THREE.MirroredRepeatWrapping; m[k].wrapT = THREE.MirroredRepeatWrapping; m[k].needsUpdate = true; } }); }

/** wider world so the camera can pull back to ~0.6 without edges: soil face flanks + wider top + bigger backdrop (all mirrored, seamless) */
function widen(THREE: any, sc: any, soil: { face: any; top: any }) {
  const SY = BOX.soilY, FX0 = -120, FW = 1840, HGT = BOX.soilBot - SY + 170;
  mirrorTex(THREE, soil.face.material);
  [[-1, FX0 - FW], [1, FX0 + FW]].forEach(([side, x0]) => {
    const fg = new THREE.PlaneGeometry(FW, HGT, 300, 1); fg.translate(x0 + FW / 2, -(SY + HGT / 2), 0);
    const fp = fg.attributes.position;
    for (let i = 0; i < fp.count; i++) if (fp.getY(i) > -SY - 1) fp.setY(i, -SY + macro.topH(fp.getX(i), 0));
    mirrorUV(fg, side < 0 ? -1 : 1, side < 0 ? 0 : 2); fg.computeVertexNormals();
    const m = new THREE.Mesh(fg, soil.face.material); m.receiveShadow = true; sc.add(m);
  });
  // top: replace with a wider plane, same material, mirrored texture
  const X0 = -2700, X1 = 4300, WID = X1 - X0, DEP = 760, tg = new THREE.PlaneGeometry(WID, DEP, 560, 70);
  tg.rotateX(-Math.PI / 2); tg.translate(X0 + WID / 2, -SY, -DEP / 2);
  const tp = tg.attributes.position; for (let i = 0; i < tp.count; i++) tp.setY(i, -SY + macro.topH(tp.getX(i), tp.getZ(i)));
  mirrorUV(tg, (X0 + 700) / 3000, (X1 + 700) / 3000); tg.computeVertexNormals();
  mirrorTex(THREE, soil.top.material); soil.top.geometry.dispose(); soil.top.geometry = tg;
  // lumps in the flanks: aggregates in the face, crumbly rim, clods on top
  const r = macro.rng(313), d = new THREE.Object3D(), col = new THREE.Color();
  const lumpA = macro.lumpGeo(THREE, 3), lumpB = macro.lumpGeo(THREE, 9, 0, 0.25);
  const wet = new THREE.MeshStandardMaterial({ roughness: 0.62, metalness: 0 }), dry = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0 });
  const flankX = () => (r() < 0.5 ? -1960 + r() * 1830 : 1730 + r() * 1830);
  const add = (geo: any, mat: any, n: number, place: () => void) => {
    const m = new THREE.InstancedMesh(geo, mat, n);
    for (let i = 0; i < n; i++) { place(); d.updateMatrix(); m.setMatrixAt(i, d.matrix); m.setColorAt(i, col); }
    m.castShadow = false; m.receiveShadow = true; sc.add(m);
  };
  add(lumpA, wet, 1300, () => {
    const s = 2.2 + Math.pow(r(), 2.2) * 9, x = flankX(), y = SY + 6 + r() * (BOX.soilBot - SY + 10);
    d.position.set(x, -y, -s * (0.35 + r() * 0.4)); d.rotation.set(r() * 6, r() * 6, r() * 6); d.scale.set(s * (0.8 + r() * 0.5), s * (0.6 + r() * 0.4), s * (0.7 + r() * 0.3));
    const dim = 1 - 0.45 * (y - SY) / (BOX.soilBot - SY), v = (0.45 + r() * 0.5) * dim; col.setRGB(0.36 * v, 0.25 * v, 0.17 * v);
  });
  add(lumpB, new THREE.MeshStandardMaterial({ roughness: 0.4, metalness: 0, flatShading: true }), 1400, () => {
    const s = 0.9 + r() * 2.4, x = flankX(), y = SY + 4 + r() * (BOX.soilBot - SY + 10), v = 0.6 + r() * 0.4;
    d.position.set(x, -y, -s * 0.3); d.rotation.set(r() * 6, r() * 6, r() * 6); d.scale.set(s, s * (0.6 + r() * 0.4), s * 0.8);
    if (r() < 0.9) col.setRGB(0.74 * v, 0.64 * v, 0.5 * v); else col.setRGB(0.9, 0.89, 0.85);
  });
  add(lumpA, dry, 520, () => {
    const s = 2.5 + Math.pow(r(), 2) * 8, x = r() < 0.5 ? -1960 + r() * 1900 : 1660 + r() * 1900, z = -r() * 14;
    d.position.set(x, -SY + macro.topH(x, z) + s * 0.1, z); d.rotation.set(r() * 6, r() * 6, r() * 6); d.scale.set(s, s * (0.6 + r() * 0.3), s * (0.8 + r() * 0.4));
    const v = 0.5 + r() * 0.45; col.setRGB(0.44 * v, 0.31 * v, 0.21 * v);
  });
  add(lumpA, dry, 900, () => {
    const z = -8 - Math.pow(r(), 1.6) * 700, x = r() < 0.5 ? -2500 + r() * 2000 : 2100 + r() * 2000, s = (2 + Math.pow(r(), 2.4) * 11) * (1 - 0.4 * (-z / 700));
    d.position.set(x, -SY + macro.topH(x, z) + s * 0.2, z); d.rotation.set(r() * 6, r() * 6, r() * 6); d.scale.set(s, s * (0.55 + r() * 0.35), s * (0.8 + r() * 0.4));
    const v = 0.5 + r() * 0.5; col.setRGB(0.44 * v, 0.31 * v, 0.21 * v);
  });
  // backdrop: three times the look's own plane, the bokeh texture mirrored outward (the centre third is exactly the look's)
  const tex = macro.bokehTexture(THREE); tex.wrapS = tex.wrapT = THREE.MirroredRepeatWrapping; tex.needsUpdate = true;
  const bg = new THREE.PlaneGeometry(5200 * 3, 2200 * 3); bg.translate(800, 0, -2200);
  const uv = bg.attributes.uv; for (let i = 0; i < uv.count; i++) { uv.setX(i, uv.getX(i) * 3 - 1); uv.setY(i, uv.getY(i) * 3 - 1); } uv.needsUpdate = true;
  sc.add(new THREE.Mesh(bg, new THREE.MeshBasicMaterial({ map: tex, fog: false })));
}

/** a strap (petal / bract) as a subdivided plane: base at the origin, length 1 along +x, width profile w(s), cupped, arched */
function strapGeo(THREE: any, w: (s: number) => number, cup: number, arch: number, curl: number, base: number[], tip: number[]) {
  const g = new THREE.PlaneGeometry(1, 2, 18, 6), p = g.attributes.position, col: number[] = [];
  for (let i = 0; i < p.count; i++) {
    const s = p.getX(i) + 0.5, v = p.getY(i) / 1, ww = w(s), y = v * ww;
    const z = cup * v * v * ww + arch * Math.sin(Math.PI * s) - curl * s * s + 0.004 * Math.cos(v * Math.PI * 4) * (1 - s);
    p.setXYZ(i, s, y, z);
    const c = lerp3(base, tip, Math.pow(s, 0.6)); col.push(c[0], c[1], c[2]);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals(); return g;
}

function makeHead(THREE: any, sc: any) {
  const head = new THREE.Group(); sc.add(head);
  const green = macro.withRim(THREE, new THREE.MeshPhysicalMaterial({ color: 0x5f8f30, roughness: 0.5, sheen: 0.4, sheenColor: new THREE.Color(0xe8f4c0) }), 0xc8e870, 0.25);
  const backG = new THREE.SphereGeometry(1, 48, 20, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2); backG.rotateX(Math.PI / 2);
  const back = new THREE.Mesh(backG, green); back.castShadow = true; back.receiveShadow = true; head.add(back);
  const disc = new THREE.Mesh(new THREE.CircleGeometry(1, 72), new THREE.MeshStandardMaterial({ color: 0x24170c, roughness: 0.95 })); disc.position.z = 0.3; head.add(disc);
  const N = 380, GA = 137.50776 * RAD;
  const flo = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 7), new THREE.MeshStandardMaterial({ roughness: 0.75, metalness: 0 }), N);
  const [hmap, hbump] = macro.huskTextures(THREE);
  const sg = new THREE.SphereGeometry(1, 20, 14), sp = sg.attributes.position;   // seed: long axis y, blunt end +y, pointed -y
  for (let i = 0; i < sp.count; i++) { const x = sp.getX(i), y = sp.getY(i), z = sp.getZ(i), tp = 1 - 0.45 * Math.pow(Math.max(0, -y), 1.4); sp.setXYZ(i, x * tp, y, z * tp * 0.62); }
  sg.computeVertexNormals();
  const seeds = new THREE.InstancedMesh(sg, new THREE.MeshStandardMaterial({ map: hmap, bumpMap: hbump, bumpScale: 0.8, roughness: 0.62, metalness: 0 }), N);
  const col = new THREE.Color(), r = macro.rng(77), fcol: number[][] = [];
  for (let i = 0; i < N; i++) {
    const rho = Math.sqrt((i + 0.5) / N), j = (r() - 0.5) * 0.12;
    let c = rho < 0.32 ? lerp3(hex('#6a6524'), hex('#4a3a16'), rho / 0.32) : rho < 0.7 ? lerp3(hex('#3e2912'), hex('#33210f'), (rho - 0.32) / 0.38) : hex('#3a2610');
    if (rho > 0.7 && rho < 0.9 && r() < 0.75) c = lerp3(c, hex('#d6aa2a'), 0.55 + r() * 0.3);
    c = c.map((v) => v * (1 + j)); fcol.push(c); col.setRGB(c[0], c[1], c[2]); flo.setColorAt(i, col);
    col.setRGB(1, 1, 1); seeds.setColorAt(i, col);
  }
  [flo, seeds].forEach((m) => { m.castShadow = false; m.receiveShadow = true; m.frustumCulled = false; head.add(m); });
  const bractG = strapGeo(THREE, (s) => 0.34 * Math.pow(Math.sin(Math.PI * Math.pow(s, 0.75)), 0.9) + 0.02 * (1 - s), 0.35, 0.05, 0.12, hex('#46702a'), hex('#7da848'));
  const bracts = new THREE.InstancedMesh(bractG, macro.withRim(THREE, new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.5, sheen: 0.5, sheenColor: new THREE.Color(0xe6f6c0), side: THREE.DoubleSide }), 0xb6e05a, 0.3), 30);
  const petalG = strapGeo(THREE, (s) => 0.15 * Math.pow(Math.sin(Math.PI * Math.pow(s, 0.72)), 0.75) * (1 - 0.1 * s) + 0.03 * (1 - s), 0.45, 0.06, 0.1, [0.82, 0.62, 0.32], [1.05, 1.02, 0.95]);
  const petals = new THREE.InstancedMesh(petalG, macro.withRim(THREE, new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.48, sheen: 0.6, sheenRoughness: 0.4, sheenColor: new THREE.Color(0xfff2b0), side: THREE.DoubleSide }), 0xffd870, 0.3), 44);
  for (let i = 0; i < 44; i++) { const v = r(); col.set(v < 0.5 ? 0xf4b414 : v < 0.8 ? 0xf8c022 : 0xeea70e); petals.setColorAt(i, col); }
  [bracts, petals].forEach((m) => { m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; head.add(m); });
  return { head, back, disc, flo, seeds, bracts, petals, N, GA, fcol, jit: Array.from({ length: 80 }, () => r()) };
}

export type RigOpts = { lite?: boolean };
/** build the scene once: lights, backdrop, soil (wide), pebble, seed, root, hairs, stem, seed leaves, 4 leaf pairs, flower head, crumbs */
export function rig(THREE: any, sc: any, opts: RigOpts = {}) {
  macro.lights(THREE, sc);
  const side = new THREE.DirectionalLight(0xffd88a, 0); side.position.set(2600, 150, 700); side.target.position.set(640, -150, 0);
  sc.add(side, side.target);
  const fin = plant({ sprout: 40, tall: 1 }, 0);
  const box: macro.Box = { ...BOX, keepClear: [...fin.root, ...fin.laterals.flat(), ...fin.stem.filter((q) => q[1] > BOX.soilY - 5)] };
  if (opts.lite) macro.makeBackdrop(THREE, sc);
  const soil = macro.makeSoil(THREE, sc, box);
  if (!opts.lite) widen(THREE, sc, soil);
  const pebble = macro.makePebble(THREE, sc, box.pebble!);
  const seed = macro.makeSeed(THREE, sc, box.seed!);
  const mk = (mat: any, cast = true) => { const m = new THREE.Mesh(new THREE.BufferGeometry(), mat); m.castShadow = cast; m.receiveShadow = true; m.frustumCulled = false; sc.add(m); return m; };
  const root = mk(macro.mats.root(THREE)), hairs = mk(macro.mats.hair(THREE), false), stem = mk(macro.mats.stem(THREE));
  const blades = (kind: 'cot' | 'leaf', mat: any, n: number) => { const g = macro.bladeGeo(THREE, kind); return Array.from({ length: n }, () => { const m = new THREE.Mesh(g, mat); m.castShadow = true; m.receiveShadow = true; sc.add(m); return m; }); };
  const cots = blades('cot', macro.mats.cot(THREE), 2), leaves = blades('leaf', macro.mats.leaf(THREE), 8);
  const lump = macro.lumpGeo(THREE, 5);
  const inst = (n: number, color: number) => { const m = new THREE.InstancedMesh(lump, new THREE.MeshStandardMaterial({ color, roughness: 0.6 }), n); m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; sc.add(m); return m; };
  const crumbs = inst(27, 0x4a3222), mound = inst(16, 0x503725);
  const holeG = new THREE.CircleGeometry(1, 28); holeG.rotateX(-Math.PI / 2);
  const hole = new THREE.Mesh(holeG, new THREE.MeshStandardMaterial({ color: 0x1c120b, roughness: 1 })); sc.add(hole);
  const head = makeHead(THREE, sc);
  return { THREE, side, pebble, seed, root, hairs, stem, cots, leaves, crumbs, mound, hole, head, d: new THREE.Object3D() };
}

/* ------------------------------------------------------------------ pose: every frame, pure function of (st, t) */
const PALE = hex('#efe6b8'), GREEN = hex('#6fa442'), GREEN2 = hex('#5a8f36'), CREAM = hex('#f1e9d2'), CAP = hex('#d8c08a'), HAIR = hex('#fbf9f2');
const COT_PALE = hex('#ece2a6'), COT_GREEN = hex('#5c9a34'), COT_OLD = hex('#8fa848');

function poseHead(o: any, pl: Plant, t: number) {
  const H = pl.head, R = H.R, h = o.head, d = o.d;
  h.head.visible = R > 0.5;
  if (!h.head.visible) return;
  h.head.position.set(H.c[0], -H.c[1], H.z);
  // face-up (bud on the stem) -> facing the camera; lean with the stem
  h.head.rotation.set(-(Math.PI / 2) * (1 - H.face) - 0.08 * H.face, 0, -H.tilt * RAD * (1 - 0.6 * H.face), 'XYZ');
  h.back.scale.set(R * 1.04, R * 1.04, R * mix(0.9, 0.42, H.bloom));
  h.disc.scale.setScalar(R * 0.995);
  const N = h.N, sp = R * Math.sqrt(Math.PI / N);
  for (let i = 0; i < N; i++) {
    const rho = Math.sqrt((i + 0.5) / N), a = i * h.GA, x = Math.cos(a) * rho * R * 0.97, y = Math.sin(a) * rho * R * 0.97, z = 0.07 * R * (1 - rho * rho) + 0.6;
    const u = eo(cl((H.seeds - (1 - rho) * 0.7) / 0.3));
    const fs = Math.max(0.001, sp * 0.52 * (1 - u) * (rho > 0.7 ? 1.08 : 0.92));
    d.position.set(x, y, z + fs * 0.4); d.rotation.set(0, 0, a); d.scale.set(fs, fs, fs * 1.3); d.updateMatrix(); h.flo.setMatrixAt(i, d.matrix);
    const ss = Math.max(0.001, u), L = sp * 0.78 * ss, Wd = sp * 0.5 * ss;
    d.position.set(x, y, z + L * 0.35); d.rotation.set(42 * RAD, 0, a - Math.PI / 2, 'ZXY'); d.scale.set(Wd, L, Wd); d.updateMatrix(); h.seeds.setMatrixAt(i, d.matrix);
  }
  h.flo.instanceMatrix.needsUpdate = true; h.seeds.instanceMatrix.needsUpdate = true; h.seeds.visible = H.seeds > 0.001;
  // bracts: closed around the bud (pointing forward + inward) -> folded back behind the open head
  for (let i = 0; i < 30; i++) {
    const ring = i % 2, a = (i / 30) * Math.PI * 2 + ring * 0.1, lift = mix(ring ? 112 : 100, ring ? -28 : -12, H.bractOpen) + (h.jit[i] - 0.5) * 10;
    const L = mix(R * 1.35, R * 0.5, H.bractOpen) * (ring ? 0.9 : 1), rr = R * (ring ? 0.88 : 0.98);
    d.position.set(Math.cos(a) * rr, Math.sin(a) * rr, -R * mix(0.25, 0.18, H.bloom) - ring * 1.5);
    d.rotation.set((h.jit[i + 30] - 0.5) * 0.4, -lift * RAD, a, 'ZYX'); d.scale.set(L, L, L); d.updateMatrix(); h.bracts.setMatrixAt(i, d.matrix);
  }
  h.bracts.instanceMatrix.needsUpdate = true;
  // ray petals: two rings, folded forward in the bud, open flat, droop a little once the seeds ripen
  for (let i = 0; i < 44; i++) {
    const ring = i % 2, a = (Math.floor(i / 2) / 22) * Math.PI * 2 + ring * (Math.PI / 22) + (h.jit[i] - 0.5) * 0.05;
    const open = cl(H.petalOpen * 1.15 - ring * 0.12 - h.jit[i + 20] * 0.08);
    const lift = mix(96, ring ? -16 : -6, open) + 30 * eo(H.seeds) * (0.6 + h.jit[i + 10] * 0.6) * -1;
    const L = Math.max(0.01, H.petalLen * (ring ? 0.94 : 1) * (0.92 + h.jit[i + 5] * 0.14) * (1 - 0.12 * H.seeds));
    const rr = R * (ring ? 0.94 : 0.99);
    d.position.set(Math.cos(a) * rr, Math.sin(a) * rr, -0.5 - ring * 1.2);
    d.rotation.set((h.jit[i + 15] - 0.5) * 0.6, -lift * RAD, a, 'ZYX'); d.scale.set(L, L * 1.05, L); d.updateMatrix(); h.petals.setMatrixAt(i, d.matrix);
  }
  h.petals.instanceMatrix.needsUpdate = true; h.petals.visible = H.petalLen > 0.5;
}

export function pose(o: any, st: State, t: number, camera: any, pl: Plant = plant(st, t)) {
  const { THREE } = o, g = pl.g, c = camOf(st, t, pl), tl = pl.tall;
  macro.placeCamera(camera, c.sx, c.sy, c.s, c.P);
  o.side.intensity = 1.6 * cl(st.light ?? 0);

  const RB = macro.newBuf();   // root + side roots: cream, waxy cap at the tip
  macro.addTube(THREE, RB, pl.root, 2, (u) => pl.rootW[0] / 2 + (pl.rootW[1] / 2 - pl.rootW[0] / 2) * u, (u) => lerp3(CREAM, CAP, (u - 0.88) / 0.12), 12, 5);
  pl.laterals.forEach((l) => macro.addTube(THREE, RB, l, 1.5, (u) => (3 + 1.2 * tl) - (1.4 + 0.6 * tl) * u, (u) => lerp3(CREAM, CAP, (u - 0.85) / 0.15), 8, 5));
  macro.setGeo(THREE, o.root, RB);

  const HB = macro.newBuf();   // root hairs: white fuzz behind the tip, never at the tip
  pl.hairs.forEach((h, i) => {
    if (h.len < 1.5) return;
    [0, 1, 2].forEach((j) => {
      const a = (h.ang + (j - 1) * 14 + Math.sin(i * 3.1 + j) * 6) * RAD, len = h.len * (j === 1 ? 1 : 0.7 + 0.2 * Math.sin(i + j * 2));
      const bx = h.x + (j - 1) * 2.5 * Math.cos(h.ang * RAD + Math.PI / 2), by = h.y + (j - 1) * 2.5 * Math.sin(h.ang * RAD + Math.PI / 2);
      const ex = bx + Math.cos(a) * len, ey = by + Math.sin(a) * len, w = ((i + j) % 3 - 1) * 1.4;
      macro.addTube(THREE, HB, [[bx, by], [(bx + ex) / 2 - Math.sin(a) * w, (by + ey) / 2 + Math.cos(a) * w], [ex, ey]], 2 + (j - 1) * 2.5, (u) => (j === 1 ? 1.05 : 0.75) * (1 - 0.45 * u), () => HAIR, 4, 4, false);
    });
  });
  macro.setGeo(THREE, o.hairs, HB);

  const SB = macro.newBuf(), groundY = -BOX.soilY, L = pl.stem.length;   // stem: pale under the soil, green above, thick when tall
  const uNode = pl.nShoot / Math.max(1, L - 1), budN = pl.head.bud;
  macro.addTube(THREE, SB, pl.stem, 3, (u) => {
    const base = pl.stemW[0] / 2 + (pl.stemW[1] / 2 - pl.stemW[0] / 2) * Math.pow(u, 0.8);
    return base * (1 + 0.5 * budN * eo(cl((u - 0.94) / 0.06))) + (u > uNode - 0.01 && u < uNode + 0.01 ? 0.6 * tl : 0);
  }, (u, y) => lerp3(PALE, lerp3(GREEN, GREEN2, tl * (1 - u)), g.green * Math.min(1, Math.max(0, (y - groundY + 8) / 45))), 16, 5);
  macro.setGeo(THREE, o.stem, SB);

  const cc = lerp3(lerp3(COT_PALE, COT_GREEN, g.green), COT_OLD, 0.5 * eo(tl));   // seed leaves (age a little as the plant grows)
  o.cots[0].material.color.setRGB(cc[0], cc[1], cc[2]);
  o.cots.forEach((m: any, i: number) => {
    const l = pl.cotyl[i]; m.visible = l.len > 1;
    m.position.set(l.base[0], -l.base[1], l.z); m.rotation.set(l.roll, 0, -l.ang * RAD); m.scale.setScalar(Math.max(0.01, l.len));
  });
  o.leaves.forEach((m: any, i: number) => {
    const l = pl.leaves[i]; m.visible = l.len > 1;
    m.position.set(l.base[0], -l.base[1], l.z); m.rotation.set(l.roll, l.yaw, -l.ang * RAD); m.scale.setScalar(Math.max(0.01, l.len));
  });

  const sw = Math.max(g.swell, 1 + 0.12 * eo(cl(st.swell ?? 0)));   // seed swells, husk opens, kernel used up
  o.seed.group.scale.setScalar(sw);
  o.seed.halves[0].rotation.z = -3.5 * RAD * g.split; o.seed.halves[1].rotation.z = 3.5 * RAD * g.split;
  const ks = Math.max(0.001, 1 - g.cotScale * 1.1); o.seed.kernel.scale.setScalar(ks); o.seed.kernel.visible = ks > 0.05;

  const d = o.d, heave = eo(seg(g.p, 0.36, 0.47)), cr = g.crack;   // break-through: heave, crack, crumbs thrown aside
  g.crumbs.forEach((cm, i) => {
    const z = -3 - (i % 3) * 7;
    [0, 1, 2].forEach((j) => {
      const s = cm.o ? cm.r * (j ? 0.55 : 1.9) : 0.001, ox = j ? (j === 1 ? -1 : 1) * cm.r * 1.6 : 0, oy = j ? -cm.r * 0.4 * j : 0;
      d.position.set(cm.x + ox, -cm.y + 1 - oy, z + j * 2); d.rotation.set(i * 1.3 + j, cm.rot * RAD, i * 0.7 + cm.rot * RAD * 0.5); d.scale.set(s, s * 0.8, s);
      d.updateMatrix(); o.crumbs.setMatrixAt(i * 3 + j, d.matrix);
    });
  });
  o.crumbs.instanceMatrix.needsUpdate = true;
  for (let i = 0; i < 16; i++) {
    const ang = (i / 16) * Math.PI * 2, rr = 14 + (i % 3) * 6 + cr * 14 + 8 * tl, x = g.crackX + Math.cos(ang) * rr * 1.3, z = -9 + Math.sin(ang) * rr * 0.5;
    const s = (5 + (i % 4) * 2) * Math.max(heave * 0.7, cr);
    d.position.set(x, -BOX.soilY + macro.topH(x, z) + heave * 3 + cr * 2, z); d.rotation.set(i + cr * Math.cos(ang), i * 2.1, i * 0.4 - cr * 0.6 * Math.cos(ang));
    d.scale.set(Math.max(0.001, s * 1.2), Math.max(0.001, s * 0.7), Math.max(0.001, s)); d.updateMatrix(); o.mound.setMatrixAt(i, d.matrix);
  }
  o.mound.instanceMatrix.needsUpdate = true;
  o.hole.visible = cr > 0.01;
  o.hole.position.set(g.crackX, -BOX.soilY + macro.topH(g.crackX, -8) + 2, -8); o.hole.scale.set(Math.max(0.01, (24 + 10 * tl) * cr), 1, Math.max(0.01, (9 + 4 * tl) * cr));

  poseHead(o, pl, t);
  return c;
}

/* ------------------------------------------------------------------ the two checklists (SVG) */
export type ListOpts = {
  t?: number;                        // time for tick draw-in / pulses (default k.t)
  tickAt?: Record<number, number>;   // box n -> second its tick draws in (before that: empty)
  pulse?: number[];                  // boxes that pulse (once at pulseAt[n], else a slow continuous pulse)
  pulseAt?: Record<number, number>;
  light?: Record<number, number>;    // box n -> 0..1 row lit up in green (scene 8)
  compact?: boolean | number;        // smaller panels (0..1 blends) for scenes where the plant is tall
  only?: 'seed' | 'pebble';          // draw one list only
  o?: number;                        // opacity of everything
  hide?: boolean;
  heading?: boolean;                 // false = no heading pill
};
const FONTS = (k: Kit) => k.FONT.body + ", 'Archivo', 'Helvetica Neue', Arial, sans-serif";
const textW = (k: Kit, s: string, size: number) => k.measure(s, size) - (s.length - 1) * 2;

function panel(k: Kit, title: [string, string], ticks: number[], o: ListOpts, isSeed: boolean, x0: number, y0: number, alignRight: boolean, sc: number) {
  const t = o.t ?? k.t, SZ = 21, TS = 25, PAD = 20, ROW = 37, BOXS = 25;
  const rowsW = Math.max(...LIFE.map(([en, de]) => textW(k, en, SZ) + textW(k, ' · ' + de, SZ) * 0.93));
  const W = Math.max(PAD + BOXS + 16 + rowsW + PAD, PAD + textW(k, title[0] + ' · ' + title[1], TS) + PAD);
  const Hh = PAD + 30 + 14 + LIFE.length * ROW + 8;
  const x = alignRight ? -W : 0, green = k.C.green, ink = '#26231e', muted = '#6b645a';
  const rows = LIFE.map(([en, de], i) => {
    const n = i + 1, ry = PAD + 30 + 14 + i * ROW, cy = ry + ROW / 2;
    const at = o.tickAt && o.tickAt[n] != null ? o.tickAt[n] : null;
    const has = isSeed && (ticks.includes(n) || at != null) && (at == null || t >= at);
    const p = !has ? 0 : at == null ? 1 : cl((t - at) / 0.5);
    const pulseOn = isSeed && o.pulse && o.pulse.includes(n);
    const pa = o.pulseAt && o.pulseAt[n] != null ? o.pulseAt[n] : null;
    const pb = !pulseOn ? 0 : pa != null ? k.bump(t, pa, 1.1) : 0.5 + 0.5 * Math.sin(t * 3.4);
    const lit = isSeed && o.light && o.light[n] ? cl(o.light[n]) : 0;
    const flash = at != null && has ? k.bump(t, at, 0.9) : 0;
    const glow = Math.max(pb, lit, flash * 0.8);
    const bx = x + PAD, by = cy - BOXS / 2, bs = 1 + 0.22 * pb + 0.12 * flash;
    const d = `M${bx + 5.5} ${cy + 0.5} L${bx + 10.5} ${cy + 6.5} L${bx + 20} ${cy - 7}`;
    return <g key={'r' + n}>
      {glow > 0.01 ? <rect x={x + 8} y={ry + 2} width={W - 16} height={ROW - 4} rx={9} fill={green} opacity={0.16 * glow} /> : null}
      <g transform={`translate(${bx + BOXS / 2} ${cy}) scale(${bs}) translate(${-(bx + BOXS / 2)} ${-cy})`}>
        <rect x={bx} y={by} width={BOXS} height={BOXS} rx={5} fill={p > 0 ? '#eef5ec' : '#ffffff'} stroke={p > 0 ? green : '#9a9286'} strokeWidth={2.2} />
        {p > 0 ? k.ink(d, p, { color: green, w: 4.4 }) : null}
      </g>
      <text x={bx + BOXS + 14} y={cy + SZ * 0.36} fontFamily={FONTS(k)} fontSize={SZ} letterSpacing={0.2}>
        <tspan fill={lit > 0.3 ? green : ink} fontWeight={700}>{en}</tspan><tspan fill={muted} fontWeight={600}>{' · ' + de}</tspan>
      </text>
    </g>;
  });
  return <g key={isSeed ? 'list-seed' : 'list-pebble'} transform={`translate(${x0} ${y0}) scale(${sc}) translate(${alignRight ? 0 : 0} 0)`}>
    <rect x={x} y={0} width={W} height={Hh} rx={18} fill="#fbfaf6" opacity={0.88} filter="url(#dwPanel)" />
    <rect x={x + 0.75} y={0.75} width={W - 1.5} height={Hh - 1.5} rx={17.5} fill="none" stroke="#ffffff" strokeOpacity={0.9} strokeWidth={1.5} />
    <text x={x + PAD} y={PAD + 24} fontFamily={FONTS(k)} fontSize={TS} letterSpacing={0.3}>
      <tspan fill={ink} fontWeight={800}>{title[0]}</tspan><tspan fill={muted} fontWeight={600}>{' · ' + title[1]}</tspan>
    </text>
    <rect x={x + PAD} y={PAD + 36} width={W - 2 * PAD} height={1.4} fill="#26231e" opacity={0.14} />
    {rows}
  </g>;
}

/** the two frosted checklists: seed top-left, pebble top-right (always empty), heading pill once at the top centre */
export function lists(k: Kit, ticks: number[], o: ListOpts = {}) {
  if (o.hide) return null;
  const cp = typeof o.compact === 'number' ? cl(o.compact) : o.compact ? 1 : 0, sc = mix(1, STAGE.compactScale, cp);
  const y = mix(STAGE.seedList.y, 56, cp), HS = 22 * mix(1, 0.8, cp);
  const head = 'characteristics of life', headDe = ' · Kennzeichen des Lebendigen';
  const hw = textW(k, head, HS) + textW(k, headDe, HS) * 0.93 + 44, hh = STAGE.heading.h * mix(1, 0.8, cp);
  return <g key="dw-lists" opacity={o.o != null ? cl(o.o) : undefined}>
    <defs><filter id="dwPanel" x="-10%" y="-15%" width="120%" height="140%"><feDropShadow dx="0" dy="4" stdDeviation="7" floodColor="#1a1208" floodOpacity="0.32" /></filter></defs>
    {o.heading === false ? null : <g key="dw-head">
      <rect x={800 - hw / 2} y={STAGE.heading.y * mix(1, 0.7, cp)} width={hw} height={hh} rx={hh / 2} fill="#fbfaf6" opacity={0.88} filter="url(#dwPanel)" />
      <text x={800} y={STAGE.heading.y * mix(1, 0.7, cp) + hh / 2 + HS * 0.36} textAnchor="middle" fontFamily={FONTS(k)} fontSize={HS} letterSpacing={0.2}>
        <tspan fill="#26231e" fontWeight={800}>{head}</tspan><tspan fill="#6b645a" fontWeight={600}>{headDe}</tspan>
      </text>
    </g>}
    {o.only === 'pebble' ? null : panel(k, ['seed', 'der Samen'], ticks, o, true, STAGE.seedList.x, y, false, sc)}
    {o.only === 'seed' ? null : panel(k, ['pebble', 'der Kieselstein'], [], o, false, STAGE.pebbleList.right, y, true, sc)}
  </g>;
}

/* ------------------------------------------------------------------ chapter-card pictures */
/** camera that shows the model rectangle centred on (mx, my), mw wide, in a W x H canvas (any aspect) */
export function placeView(cam: any, mx: number, my: number, mw: number, W: number, H: number, sx = mx, sy = my - 265) {
  cam.fov = 30; cam.near = 20; cam.far = 8000; cam.aspect = W / H; cam.zoom = 1;
  cam.position.set(sx, -sy, D); cam.rotation.set(0, 0, 0);
  const Hf = 2 * D * Math.tan(15 * RAD), Wf = Hf * cam.aspect, mh = mw * H / W;
  cam.setViewOffset(Wf, Hf, mx - mw / 2 - (sx - Wf / 2), my - mh / 2 - (sy - Hf / 2), mw, mh);
}
type CardDef = { st: State; view: (pl: Plant) => [number, number, number]; aspect: number; badge?: boolean };
const CARDS: Record<string, CardDef> = {
  'seed-and-pebble': { st: { sprout: 0 }, view: () => [880, 520, 760], aspect: 1.35 },
  'swelling-seed': { st: { sprout: 0, swell: 1 }, view: () => [665, 470, 360], aspect: 1.25 },
  'seedling': { st: { sprout: 32 }, view: () => [660, 330, 560], aspect: 0.8 },
  'bent-seedling': { st: { sprout: 32, bend: 26, light: 1 }, view: () => [680, 330, 560], aspect: 0.8 },
  'leafy-plant': { st: { sprout: 40, tall: 1, bend: 26 }, view: (pl) => [690, (pl.yTop + 600) / 2, 820], aspect: 0.74 },
  'sunflower': { st: { sprout: 40, tall: 1, bend: 26, bud: 1, bloom: 1, seeds: 0.15 }, view: (pl) => [pl.head.c[0], pl.head.c[1] + 120, 560], aspect: 0.74 },
  'all-six': { st: { sprout: 40, tall: 1, bend: 26, bud: 1, bloom: 1, seeds: 1 }, view: (pl) => [700, (pl.yTop + 560) / 2, 900], aspect: 0.74, badge: true },
};
export const CARD_NAMES = [...Object.keys(CARDS), 'leaf-cells'];

/** a framed photo of the rig in a fixed state, for scene(fn, { card: cardArt('seedling') }) */
export function cardArt(name: string) {
  if (name === 'leaf-cells') return (k: Kit, cx: number, cy: number, w: number, h: number) => leafCells(k, cx, cy, Math.min(w, h) * 0.48);
  const C = CARDS[name];
  if (!C) throw new Error('drawings.cardArt: unknown card ' + name + ' (have: ' + CARD_NAMES.join(', ') + ')');
  return (k: Kit, cx: number, cy: number, w: number, h: number) => {
    const pw = Math.min(w, h * C.aspect), ph = pw / C.aspect, x = cx - pw / 2, y = cy - ph / 2, id = 'dwCard-' + name;
    const pl0 = plant(C.st, 40), [mx, my, mw] = C.view(pl0);
    return <g key={id}>
      <defs>
        <clipPath id={id + '-clip'}><rect x={x} y={y} width={pw} height={ph} rx={22} /></clipPath>
        <filter id={id + '-sh'} x="-10%" y="-10%" width="120%" height="125%"><feDropShadow dx="0" dy="8" stdDeviation="12" floodColor="#2a1e10" floodOpacity="0.3" /></filter>
      </defs>
      <rect x={x} y={y} width={pw} height={ph} rx={22} fill="#3a2c1c" filter={`url(#${id}-sh)`} />
      <g clipPath={`url(#${id}-clip)`}>
        {k.three(id, x, y, pw, ph, {
          fov: 30, px: 1.5,
          setup: (T: any, sc: any) => rig(T, sc, { lite: true }),
          draw: (o: any, t: number, cam: any) => { const st = { ...C.st, sprout: C.st.sprout != null && C.st.sprout >= 32 ? 40 : C.st.sprout }; pose(o, st, 40 + t, cam); placeView(cam, mx, my, mw, pw, ph); },
        })}
        <rect x={x} y={y} width={pw} height={ph} fill="url(#dwCardVig)" />
      </g>
      <defs><radialGradient id="dwCardVig" cx="0.5" cy="0.48" r="0.75"><stop offset="0.6" stopColor="#140d06" stopOpacity="0" /><stop offset="1" stopColor="#0b0703" stopOpacity="0.45" /></radialGradient></defs>
      <rect x={x + 1.5} y={y + 1.5} width={pw - 3} height={ph - 3} rx={21} fill="none" stroke="#ffffff" strokeOpacity={0.85} strokeWidth={3} />
      {C.badge ? sixBadge(k, x + pw - 18, y + 18) : null}
    </g>;
  };
}
function sixBadge(k: Kit, xr: number, y0: number) {
  const W = 58, R = 30, H = 14 + 6 * R;
  return <g key="six">
    <rect x={xr - W} y={y0} width={W} height={H} rx={14} fill="#fbfaf6" opacity={0.92} />
    {[0, 1, 2, 3, 4, 5].map((i) => { const bx = xr - W / 2 - 11, cy = y0 + 7 + R * i + R / 2; return <g key={i}>
      <rect x={bx} y={cy - 11} width={22} height={22} rx={5} fill="#eef5ec" stroke={k.C.green} strokeWidth={2} />
      <path d={`M${bx + 5} ${cy + 0.5} L${bx + 9.5} ${cy + 5.5} L${bx + 17.5} ${cy - 6}`} fill="none" stroke={k.C.green} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" />
    </g>; })}
  </g>;
}
/** microscope view of leaf cells: a round field of brick-like plant cells with cell walls, chloroplasts and a nucleus */
export function leafCells(k: Kit, cx: number, cy: number, r: number, o: { t?: number; mark?: number } = {}) {
  const rnd = k.rand(7), cells: React.ReactNode[] = [], cw = r * 0.34, chh = r * 0.17, id = 'dwCells' + Math.round(r);
  for (let row = -7; row <= 7; row++) {
    const off = (row % 2 ? 0.5 : 0) * cw + (rnd() - 0.5) * 8;
    for (let col = -5; col <= 5; col++) {
      const x = cx + col * cw + off - cw / 2, y = cy + row * chh - chh / 2, w = cw - 3 + (rnd() - 0.5) * 6, h = chh - 3 + (rnd() - 0.5) * 3;
      if (Math.hypot(x + w / 2 - cx, y + h / 2 - cy) > r + cw) continue;
      const g = 0.85 + rnd() * 0.25, fill = `rgb(${Math.round(120 * g)},${Math.round(178 * g)},${Math.round(84 * g)})`;
      cells.push(<g key={row + '_' + col}>
        <rect x={x} y={y} width={w} height={h} rx={h * 0.32} fill={fill} stroke="#e9f3d4" strokeWidth={2.4} />
        {Array.from({ length: 7 }, (_, q) => <ellipse key={q} cx={x + w * (0.12 + 0.76 * rnd())} cy={y + h * (0.22 + 0.56 * rnd())} rx={w * 0.055} ry={h * 0.11} fill="#3f7a26" opacity={0.85} />)}
        <circle cx={x + w * (0.3 + 0.4 * rnd())} cy={y + h * 0.5} r={h * 0.15} fill="#cfdcae" opacity={0.75} />
      </g>);
    }
  }
  return <g key={id}>
    <defs>
      <clipPath id={id + 'c'}><circle cx={cx} cy={cy} r={r} /></clipPath>
      <radialGradient id={id + 'v'} cx="0.5" cy="0.5" r="0.5"><stop offset="0.7" stopColor="#0b0703" stopOpacity="0" /><stop offset="1" stopColor="#0b0703" stopOpacity="0.55" /></radialGradient>
      <radialGradient id={id + 'h'} cx="0.35" cy="0.3" r="0.5"><stop offset="0" stopColor="#ffffff" stopOpacity="0.28" /><stop offset="1" stopColor="#ffffff" stopOpacity="0" /></radialGradient>
    </defs>
    <circle cx={cx} cy={cy} r={r + 16} fill="#1d1a17" />
    <g clipPath={`url(#${id}c)`}>
      <rect x={cx - r} y={cy - r} width={2 * r} height={2 * r} fill="#d9ebbf" />
      {cells}
      <rect x={cx - r} y={cy - r} width={2 * r} height={2 * r} fill={`url(#${id}v)`} />
      <rect x={cx - r} y={cy - r} width={2 * r} height={2 * r} fill={`url(#${id}h)`} />
    </g>
    <circle cx={cx} cy={cy} r={r + 8} fill="none" stroke="#3a352f" strokeWidth={14} />
    <circle cx={cx} cy={cy} r={r + 1} fill="none" stroke="#8c857a" strokeWidth={2} opacity={0.6} />
  </g>;
}
