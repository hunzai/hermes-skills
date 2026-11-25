/* looks/macro.tsx — the "macro" look: nature-documentary realism in three.js (a subject photographed against the glass front
   of a soil / water / tissue box: physical materials, back-lit rims, soft key + warm bounce + rim light, soft shadows,
   out-of-focus warm background, glass streaks, vignette, white pill labels). Use: `import { macro } from '@motion'`.
   World: stage (x, y) 1600x900 y-down -> three (x, -y, z), z toward the camera; the front plane is z = 0.
   Camera: shift lens — the z = 0 plane maps exactly onto the stage (zoomed by s around P), so SVG labels line up.
   Everything is a pure function of its inputs (seeded noise, no Math.random): safe for out-of-order frame rendering.
   M (the box) = { soilY, soilBot, seed?: {J:[x,y], len, wid, ang}, pebble?: {x,y,rx,ry,rot}, keepClear?: Pt[] , gapX? } */
import React from 'react';
export { loadHands, makeHand, poseHand, skinMaterial } from './hands';
export type { Hand } from './hands';
type Pt = [number, number];
export type Box = { soilY: number; soilBot: number; seed?: { J: Pt; len: number; wid: number; ang: number }; pebble?: { x: number; y: number; rx: number; ry: number; rot: number }; keepClear?: Pt[]; gapX?: number };

export const RAD = Math.PI / 180;
export const rng = (seed: number) => () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const hash = (x: number, y: number, s = 0) => { let h = (x * 374761393 + y * 668265263 + s * 982451653) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const sm = (t: number) => t * t * (3 - 2 * t);
export const vnoise = (x: number, y: number, s = 0) => {
  const xi = Math.floor(x), yi = Math.floor(y), xf = sm(x - xi), yf = sm(y - yi);
  const a = hash(xi, yi, s), b = hash(xi + 1, yi, s), c = hash(xi, yi + 1, s), d = hash(xi + 1, yi + 1, s);
  return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf;
};
export const fbm = (x: number, y: number, s = 0, oct = 4) => { let v = 0, a = 0.5, f = 1; for (let i = 0; i < oct; i++) { v += a * vnoise(x * f, y * f, s + i * 17); f *= 2.03; a *= 0.5; } return v; };
export const hex = (h: string) => { const v = parseInt(h.slice(1), 16); return [(v >> 16 & 255) / 255, (v >> 8 & 255) / 255, (v & 255) / 255]; };
export const lerp3 = (a: number[], b: number[], u: number) => a.map((v, i) => v + (b[i] - v) * Math.max(0, Math.min(1, u)));

/* ---------- camera: shift lens with zoom s around model point P ---------- */
const D = 1500, FOV = 30;
export function placeCamera(cam: any, sx: number, sy: number, s = 1, P: Pt = [800, 450]) {
  cam.fov = FOV; cam.near = 20; cam.far = 8000; cam.aspect = 1600 / 900; cam.zoom = 1;
  cam.position.set(sx, -sy, D); cam.rotation.set(0, 0, 0);
  const Hf = 2 * D * Math.tan((FOV / 2) * RAD), Wf = Hf * cam.aspect;
  cam.setViewOffset(Wf, Hf, Wf / 2 - sx + P[0] - P[0] / s, Hf / 2 - sy + P[1] - P[1] / s, 1600 / s, 900 / s);
}
/** model point -> stage point under the same zoom */
export const zoomPt = (q: Pt, s: number, P: Pt): Pt => [P[0] + s * (q[0] - P[0]), P[1] + s * (q[1] - P[1])];

/* ---------- materials: a thin fresnel rim (translucent, back-lit edge) on physical materials ---------- */
export function withRim(THREE: any, mat: any, color: number, strength: number, power = 2.6) {
  const c = new THREE.Color(color);
  mat.onBeforeCompile = (sh: any) => {
    sh.uniforms.rimCol = { value: new THREE.Vector3(c.r * strength, c.g * strength, c.b * strength) };
    sh.fragmentShader = 'uniform vec3 rimCol;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>',
      '#include <emissivemap_fragment>\n totalEmissiveRadiance += rimCol * pow(1.0 - abs(dot(normalize(vViewPosition), normal)), ' + power.toFixed(2) + ');');
  };
  mat.customProgramCacheKey = () => 'rim' + color + '_' + strength + '_' + power;
  return mat;
}

/* ---------- canvas textures (deterministic) ---------- */
function canvas(w: number, h: number) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
const rgba = (c: number[], a: number) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;

/** soil pressed against glass: dark wet loam, lit sand grains, perlite, pores, fibres -> {map, bump, rough} */
export function soilFaceTextures(THREE: any, wU: number, hU: number) {
  const W = 2560, H = Math.round(W * hU / wU), r = rng(7), sc = W / wU;
  const c = canvas(W, H), g = c.getContext('2d')!, img = g.createImageData(W, H);
  const b = canvas(W, H), bg = b.getContext('2d')!, bimg = bg.createImageData(W, H);
  const q = canvas(W, H), qg = q.getContext('2d')!, qimg = qg.createImageData(W, H);
  const top = [86, 61, 42], deep = [40, 28, 20];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const u = y / H, n = fbm(x / 70, y / 70, 3), n2 = fbm(x / 12, y / 12, 9, 3), cell = vnoise(x / 3.2, y / 3.2, 21), wet = fbm(x / 160, y / 120, 31, 3);
    const k = 0.6 + 0.6 * n + 0.35 * (n2 - 0.5) + (cell > 0.82 ? -0.22 : cell < 0.1 ? 0.1 : 0) - (wet > 0.58 ? 0.12 : 0);
    const i = (y * W + x) * 4, f = Math.pow(u, 0.9);
    img.data[i] = (top[0] + (deep[0] - top[0]) * f) * k; img.data[i + 1] = (top[1] + (deep[1] - top[1]) * f) * k; img.data[i + 2] = (top[2] + (deep[2] - top[2]) * f) * k; img.data[i + 3] = 255;
    const h = 120 + 80 * (n2 - 0.5) + (cell > 0.82 ? -45 : 0); bimg.data[i] = bimg.data[i + 1] = bimg.data[i + 2] = h; bimg.data[i + 3] = 255;
    const ro = wet > 0.58 ? 120 : 225 - 40 * n2; qimg.data[i] = qimg.data[i + 1] = qimg.data[i + 2] = ro; qimg.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0); bg.putImageData(bimg, 0, 0); qg.putImageData(qimg, 0, 0);
  // pores / air gaps against the glass
  for (let i = 0; i < 420; i++) {
    const x = r() * W, y = r() * H, s = (1.5 + r() * 5) * sc;
    g.fillStyle = 'rgba(14,9,6,0.85)'; bg.fillStyle = 'rgba(0,0,0,0.9)';
    g.beginPath(); g.ellipse(x, y, s, s * (0.4 + r() * 0.5), r() * 3, 0, 7); g.fill(); bg.beginPath(); bg.ellipse(x, y, s, s * 0.6, 0, 0, 7); bg.fill();
  }
  // fibres (old rootlets), pale and dark
  g.lineCap = 'round';
  for (let i = 0; i < 160; i++) {
    let x = r() * W, y = r() * H, a = r() * 6.28; const pale = r() < 0.55;
    g.strokeStyle = pale ? `rgba(${168 + r() * 30 | 0},${140 + r() * 24 | 0},${100 + r() * 20 | 0},${0.35 + r() * 0.3})` : 'rgba(22,14,9,0.6)';
    g.lineWidth = (0.25 + r() * 0.45) * sc; g.beginPath(); g.moveTo(x, y);
    for (let j = 0, n = 5 + r() * 9; j < n; j++) { a += (r() - 0.5) * 0.8; x += Math.cos(a) * 3 * sc; y += Math.sin(a) * 3 * sc; g.lineTo(x, y); } g.stroke();
  }
  // grains, lit from the upper left: shadow, body, highlight
  const sand = [[176, 146, 106], [150, 128, 98], [196, 178, 150], [128, 100, 70], [170, 160, 146]];
  for (let i = 0; i < 26000; i++) {
    const x = r() * W, y = r() * H, kind = r(), s = (kind < 0.7 ? 0.35 + r() * 0.9 : 0.6 + r() * 1.8) * sc, rot = r() * 3, e = 0.55 + r() * 0.45;
    const col = kind < 0.55 ? sand[(r() * sand.length) | 0] : kind < 0.93 ? [30 + r() * 30, 20 + r() * 20, 12 + r() * 12] : [228, 224, 214];
    const dim = 1 - 0.35 * (y / H);
    g.fillStyle = 'rgba(8,5,3,0.55)'; g.beginPath(); g.ellipse(x + s * 0.35, y + s * 0.45, s, s * e, rot, 0, 7); g.fill();
    g.fillStyle = rgba(col.map((v) => v * dim), 0.95); g.beginPath(); g.ellipse(x, y, s, s * e, rot, 0, 7); g.fill();
    if (kind < 0.55 || kind >= 0.93) { g.fillStyle = 'rgba(255,248,230,0.45)'; g.beginPath(); g.ellipse(x - s * 0.3, y - s * 0.35, s * 0.35, s * 0.25 * e, rot, 0, 7); g.fill(); }
    bg.fillStyle = kind < 0.93 ? 'rgba(255,255,255,0.55)' : 'rgba(255,255,255,0.8)'; bg.beginPath(); bg.ellipse(x, y, s, s * e, rot, 0, 7); bg.fill();
    if (kind < 0.55) { qg.fillStyle = 'rgba(90,90,90,0.8)'; qg.beginPath(); qg.ellipse(x, y, s, s * e, rot, 0, 7); qg.fill(); }
  }
  const T = [c, b, q].map((cv) => { const t = new THREE.CanvasTexture(cv); t.anisotropy = 8; t.needsUpdate = true; return t; });
  return { map: T[0], bump: T[1], rough: T[2] };
}

/** soil top: crumbly, gets out of focus with distance (canvas top row = far) */
export function soilTopTexture(THREE: any) {
  const W = 2048, H = 512, r = rng(11), c = canvas(W, H), g = c.getContext('2d')!, img = g.createImageData(W, H);
  const col = [104, 76, 52];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const n = fbm(x / 26, y / 13, 5), cell = vnoise(x / 3, y / 1.6, 8), k = 0.62 + 0.62 * n + (cell > 0.8 ? -0.25 : cell < 0.15 ? 0.14 : 0);
    const i = (y * W + x) * 4; img.data[i] = col[0] * k; img.data[i + 1] = col[1] * k; img.data[i + 2] = col[2] * k; img.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  for (let i = 0; i < 9000; i++) {
    const x = r() * W, y = r() * H, s = 0.6 + r() * 2.2, light = r() < 0.45;
    g.fillStyle = 'rgba(10,6,4,0.5)'; g.beginPath(); g.ellipse(x + 0.6, y + 0.5, s, s * 0.55, 0, 0, 7); g.fill();
    g.fillStyle = light ? `rgba(${170 + r() * 30 | 0},${140 + r() * 24 | 0},${104 + r() * 20 | 0},0.8)` : 'rgba(34,22,14,0.8)';
    g.beginPath(); g.ellipse(x, y, s, s * 0.55, 0, 0, 7); g.fill();
  }
  // depth of field: blur increases toward the far rows
  const sharp = canvas(W, H); sharp.getContext('2d')!.drawImage(c, 0, 0);
  for (let k = 1; k <= 6; k++) {
    const y1 = H * (1 - k / 6.5); g.save(); g.beginPath(); g.rect(0, 0, W, y1); g.clip(); g.filter = `blur(${k * 1.6}px)`; g.drawImage(sharp, 0, 0); g.restore();
  }
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t;
}

/** out-of-focus garden behind the box: warm gradient, blurred foliage, soft bokeh discs */
export function bokehTexture(THREE: any) {
  const W = 1024, H = 512, r = rng(41), c = canvas(W, H), g = c.getContext('2d')!;
  const gr = g.createLinearGradient(0, 0, 0, H);
  gr.addColorStop(0, '#2c2a17'); gr.addColorStop(0.35, '#6f6430'); gr.addColorStop(0.62, '#b8994f'); gr.addColorStop(0.8, '#d6c08a'); gr.addColorStop(1, '#9c8656');
  g.fillStyle = gr; g.fillRect(0, 0, W, H);
  g.filter = 'blur(38px)';
  for (let i = 0; i < 26; i++) { g.fillStyle = r() < 0.6 ? `rgba(${40 + r() * 40 | 0},${58 + r() * 40 | 0},${22 + r() * 16 | 0},0.55)` : 'rgba(240,214,150,0.35)'; g.beginPath(); g.ellipse(r() * W, r() * H * 0.75, 40 + r() * 110, 30 + r() * 70, r() * 3, 0, 7); g.fill(); }
  const sun = g.createRadialGradient(W * 0.22, H * 0.18, 10, W * 0.22, H * 0.18, W * 0.45);
  sun.addColorStop(0, 'rgba(255,240,200,0.55)'); sun.addColorStop(1, 'rgba(255,240,200,0)'); g.filter = 'none'; g.fillStyle = sun; g.fillRect(0, 0, W, H);
  g.filter = 'blur(2.2px)';
  for (let i = 0; i < 70; i++) {
    const x = r() * W, y = Math.pow(r(), 0.8) * H * 0.78, R = 5 + Math.pow(r(), 2) * 30, a = 0.1 + r() * 0.28;
    const col = r() < 0.55 ? [255, 236, 190] : r() < 0.5 ? [214, 230, 160] : [255, 214, 140];
    g.fillStyle = rgba(col, a); g.beginPath(); g.arc(x, y, R, 0, 7); g.fill();
    g.strokeStyle = rgba(col, a * 0.9); g.lineWidth = 1.2; g.beginPath(); g.arc(x, y, R * 0.96, 0, 7); g.stroke();
  }
  g.filter = 'none';
  const t = new THREE.CanvasTexture(c); return t;
}

/** sunflower husk: grey-black with pale stripes along the seed, fine grain -> {map, bump} */
export function huskTextures(THREE: any) {
  const W = 1024, H = 512, r = rng(23), c = canvas(W, H), g = c.getContext('2d')!, b = canvas(W, H), bg = b.getContext('2d')!;
  g.fillStyle = '#242226'; g.fillRect(0, 0, W, H); bg.fillStyle = '#808080'; bg.fillRect(0, 0, W, H);
  // stripes run along the seed's long axis (sphere v, pole to pole) -> vertical bands at fixed u
  const stripes = [0.04, 0.11, 0.19, 0.27, 0.36, 0.45, 0.54, 0.62, 0.71, 0.79, 0.88, 0.96];
  stripes.forEach((s) => {
    const w = (6 + r() * 9);
    for (let y = 0; y < H; y += 2) {
      const ww = w * Math.pow(Math.sin((y / H) * Math.PI), 0.6) * (0.8 + 0.4 * vnoise(y / 25, s * 40, 3)), x = s * W + Math.sin(y / 60 + s * 9) * 3;
      g.fillStyle = `rgba(${200 + r() * 22 | 0},${198 + r() * 18 | 0},${190 + r() * 14 | 0},0.92)`; g.fillRect(x - ww / 2, y, ww, 2.4);
      bg.fillStyle = 'rgba(200,200,200,0.5)'; bg.fillRect(x - ww / 2, y, ww, 2.4);
    }
  });
  for (let i = 0; i < 9000; i++) { const x = r() * W, y = r() * H, l = 4 + r() * 18; g.fillStyle = r() < 0.5 ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.2)'; g.fillRect(x, y, 1, l); bg.fillStyle = r() < 0.5 ? 'rgba(255,255,255,0.25)' : 'rgba(0,0,0,0.25)'; bg.fillRect(x, y, 1, l); }
  return [c, b].map((cv) => { const t = new THREE.CanvasTexture(cv); t.anisotropy = 8; return t; });
}

/** leaf blade: veins + slightly mottled green; mapped onto the shape's uv (x 0..1, y +-0.38) */
export function leafTexture(THREE: any, base: number[], vein: number[], kind: 'leaf' | 'cot') {
  const W = 512, H = 400, r = rng(kind === 'leaf' ? 51 : 52), c = canvas(W, H), g = c.getContext('2d')!, img = g.createImageData(W, H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const n = fbm(x / 18, y / 18, 4, 3), cy = Math.abs(y - H / 2) / (H / 2), k = 0.88 + 0.2 * (n - 0.5) + 0.1 * (1 - cy);
    const i = (y * W + x) * 4; img.data[i] = base[0] * k; img.data[i + 1] = base[1] * k; img.data[i + 2] = base[2] * k; img.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0); g.lineCap = 'round';
  const mid = H / 2, vc = rgba(vein, 0.75);
  g.strokeStyle = vc; g.lineWidth = kind === 'leaf' ? 5 : 3.5; g.beginPath(); g.moveTo(0, mid); g.lineTo(W * 0.97, mid); g.stroke();
  if (kind === 'leaf') {
    for (let i = 0; i < 7; i++) {
      const x0 = W * (0.2 + i * 0.1), L = W * (0.24 - i * 0.018);
      [1, -1].forEach((sd) => {
        g.strokeStyle = rgba(vein, 0.55); g.lineWidth = 2.4 - i * 0.18; g.beginPath(); g.moveTo(x0, mid);
        g.quadraticCurveTo(x0 + L * 0.35, mid + sd * L * 0.42, x0 + L * 0.95, mid + sd * L * 0.62); g.stroke();
      });
    }
    g.strokeStyle = rgba(vein, 0.2); g.lineWidth = 0.9;   // fine net
    for (let i = 0; i < 700; i++) { const x = r() * W, y = r() * H, a = r() * 6.28, l = 5 + r() * 9; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
    for (let i = 0; i < 2500; i++) { g.fillStyle = 'rgba(240,250,220,0.08)'; g.fillRect(r() * W, r() * H, 1, 1); }
  } else {
    [0.32, -0.32].forEach((sd) => { g.strokeStyle = rgba(vein, 0.3); g.lineWidth = 1.6; g.beginPath(); g.moveTo(W * 0.05, mid); g.quadraticCurveTo(W * 0.45, mid + sd * H * 0.5, W * 0.9, mid + sd * H * 0.12); g.stroke(); });
  }
  const t = new THREE.CanvasTexture(c); t.repeat.set(1, 1 / 0.76); t.offset.set(0, 0.5); t.anisotropy = 8; return t;
}

/** pebble: fine grey speckle */
export function pebbleTexture(THREE: any) {
  const W = 1024, H = 512, r = rng(61), c = canvas(W, H), g = c.getContext('2d')!, img = g.createImageData(W, H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const n = fbm(x / 60, y / 40, 2, 4), f = fbm(x / 6, y / 6, 7, 2), v = 150 + 40 * (n - 0.5) + 26 * (f - 0.5);
    const i = (y * W + x) * 4; img.data[i] = v; img.data[i + 1] = v * 0.99; img.data[i + 2] = v * 0.96; img.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  for (let i = 0; i < 5000; i++) { g.fillStyle = r() < 0.5 ? 'rgba(60,58,56,0.45)' : 'rgba(235,232,226,0.45)'; g.fillRect(r() * W, r() * H, 1 + r() * 2, 1 + r() * 1.5); }
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t;
}

/* ---------- tapered tube along a planar centreline (rebuilt every frame) ---------- */
export type Buf = { pos: number[]; nor: number[]; col: number[]; idx: number[] };
export const newBuf = (): Buf => ({ pos: [], nor: [], col: [], idx: [] });
export function addTube(THREE: any, B: Buf, pts: Pt[], z: number, r: (u: number) => number, c: (u: number, y: number) => number[], radial = 10, segLen = 6, tip = true) {
  if (pts.length < 2) return;
  let L = 0; for (let i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  if (L < 0.5) return;
  const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(p[0], -p[1], z)));
  const n = Math.max(2, Math.round(L / segLen)), P: any[] = curve.getSpacedPoints(n);
  const rings: { p: any; T: any; N: any; r: number; u: number; tn: number }[] = [];
  for (let i = 0; i <= n; i++) {
    const a = P[Math.max(0, i - 1)], b = P[Math.min(n, i + 1)], T = new THREE.Vector3().subVectors(b, a).normalize();
    rings.push({ p: P[i], T, N: new THREE.Vector3(-T.y, T.x, 0), r: r(i / n), u: i / n, tn: 0 });
  }
  if (tip) {
    const e = rings[rings.length - 1], r1 = e.r;
    for (let k = 1; k <= 4; k++) { const ph = (k / 4) * (Math.PI / 2); rings.push({ p: e.p.clone().addScaledVector(e.T, r1 * 1.15 * Math.sin(ph)), T: e.T, N: e.N, r: Math.max(0.05, r1 * Math.cos(ph)), u: 1, tn: Math.sin(ph) }); }
  }
  const base = B.pos.length / 3;
  rings.forEach((R) => {
    const col = c(R.u, R.p.y);
    for (let j = 0; j <= radial; j++) {
      const a = (j / radial) * Math.PI * 2, ca = Math.cos(a), sa = Math.sin(a);
      const nx = R.N.x * ca, ny = R.N.y * ca, nz = sa, k = Math.sqrt(1 - R.tn * R.tn);
      B.pos.push(R.p.x + R.r * nx, R.p.y + R.r * ny, R.p.z + R.r * nz);
      B.nor.push(nx * k + R.T.x * R.tn, ny * k + R.T.y * R.tn, nz * k);
      B.col.push(col[0], col[1], col[2]);
    }
  });
  for (let i = 0; i < rings.length - 1; i++) for (let j = 0; j < radial; j++) {
    const a = base + i * (radial + 1) + j, b = a + radial + 1;
    B.idx.push(a, a + 1, b, b, a + 1, b + 1);
  }
}
export function setGeo(THREE: any, mesh: any, B: Buf) {
  mesh.geometry.dispose();
  const g = new THREE.BufferGeometry();
  if (B.idx.length) {
    g.setAttribute('position', new THREE.Float32BufferAttribute(B.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(B.nor, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(B.col, 3));
    g.setIndex(B.idx);
  }
  mesh.geometry = g; mesh.visible = B.idx.length > 0;
}

/* ---------- static props ---------- */
export const topH = (x: number, z: number) => 4 * (fbm(x / 50, z / 40, 2) - 0.5) + 2.5 * (fbm(x / 11, z / 11, 4) - 0.5) + (z < -40 ? 12 * (fbm(x / 240, z / 180, 6) - 0.5) * Math.min(1, (-z - 40) / 200) : 0);

/** irregular rounded lump (shared by all crumb instances) */
export function lumpGeo(THREE: any, seed: number, detail = 1, amt = 0.35) {
  const g = detail ? new THREE.SphereGeometry(1, 10, 7) : new THREE.SphereGeometry(1, 6, 4), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), f = 1 + amt * (fbm(x * 1.7 + seed, y * 1.7 + z * 1.1, seed, 2) - 0.5) * 2; p.setXYZ(i, x * f, y * f, z * f); }
  g.computeVertexNormals(); return g;
}

/** keep face crumbs off the seed, the pebble and any points the scene will draw (e.g. a plant's final root + shoot) */
function clearOf(M: Box) {
  const S = M.seed, P = M.pebble, pts = M.keepClear || [];
  const sc = S ? [S.J[0] + Math.cos(S.ang * RAD) * S.len / 2, S.J[1] + Math.sin(S.ang * RAD) * S.len / 2] : [0, 0];
  return (x: number, y: number, rad: number) => {
    if (S) {
      const dx = x - sc[0], dy = y - sc[1], ca = Math.cos(-S.ang * RAD), sa = Math.sin(-S.ang * RAD);
      const lx = dx * ca - dy * sa, ly = dx * sa + dy * ca;
      if ((lx / (S.len / 2 + 14 + rad)) ** 2 + (ly / (S.wid / 2 + 14 + rad)) ** 2 < 1) return true;
    }
    if (P && Math.hypot((x - P.x) / (P.rx + 6 + rad), (y - P.y) / (P.ry + 6 + rad)) < 1) return true;
    for (const q of pts) if (Math.abs(q[0] - x) < 30 && Math.hypot(q[0] - x, q[1] - y) < 9 + rad) return true;
    return false;
  };
}

export function makeSoil(THREE: any, sc: any, M: Box) {
  const SOIL_Y = M.soilY, SOIL_BOT = M.soilBot, GX = M.gapX ?? -9999;
  const FX0 = -120, FX1 = 1720, FW = FX1 - FX0, HGT = SOIL_BOT - SOIL_Y + 170;
  const tex = soilFaceTextures(THREE, FW, HGT);
  const fg = new THREE.PlaneGeometry(FW, HGT, 300, 1); fg.translate(FX0 + FW / 2, -(SOIL_Y + HGT / 2), 0);
  const fp = fg.attributes.position;
  for (let i = 0; i < fp.count; i++) if (fp.getY(i) > -SOIL_Y - 1) fp.setY(i, -SOIL_Y + topH(fp.getX(i), 0));
  fg.computeVertexNormals();
  const face = new THREE.Mesh(fg, new THREE.MeshStandardMaterial({ map: tex.map, bumpMap: tex.bump, bumpScale: 3, roughnessMap: tex.rough, roughness: 1, metalness: 0 }));
  face.receiveShadow = true; sc.add(face);

  const X0 = -700, X1 = 2300, WID = X1 - X0, DEP = 760, tg = new THREE.PlaneGeometry(WID, DEP, 300, 70);
  tg.rotateX(-Math.PI / 2); tg.translate(X0 + WID / 2, -SOIL_Y, -DEP / 2);
  const tp = tg.attributes.position;
  for (let i = 0; i < tp.count; i++) tp.setY(i, -SOIL_Y + topH(tp.getX(i), tp.getZ(i)));
  tg.computeVertexNormals();
  const top = new THREE.Mesh(tg, new THREE.MeshStandardMaterial({ map: soilTopTexture(THREE), roughness: 0.95, metalness: 0 }));
  top.receiveShadow = true; sc.add(top);

  const r = rng(99), d = new THREE.Object3D(), col = new THREE.Color(), clear = clearOf(M);
  const add = (geo: any, mat: any, n: number, place: (i: number) => boolean, cast = true) => {
    const m = new THREE.InstancedMesh(geo, mat, n);
    for (let i = 0; i < n; i++) { if (!place(i)) d.scale.set(0.001, 0.001, 0.001); d.updateMatrix(); m.setMatrixAt(i, d.matrix); m.setColorAt(i, col); }
    m.castShadow = cast; m.receiveShadow = true; sc.add(m); return m;
  };
  const lumpA = lumpGeo(THREE, 3), lumpB = lumpGeo(THREE, 9, 0, 0.25);
  const wetMat = new THREE.MeshStandardMaterial({ roughness: 0.62, metalness: 0 });
  const gritMat = new THREE.MeshStandardMaterial({ roughness: 0.4, metalness: 0, flatShading: true });
  const dryMat = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0 });

  // aggregates half-sunk into the cut face (dark, moist)
  add(lumpA, wetMat, 1100, () => {
    const s = 2.2 + Math.pow(r(), 2.2) * 9, x = r() * 1600, y = SOIL_Y + 6 + r() * (SOIL_BOT - SOIL_Y + 10);
    d.position.set(x, -y, -s * (0.35 + r() * 0.4)); d.rotation.set(r() * 6, r() * 6, r() * 6); d.scale.set(s * (0.8 + r() * 0.5), s * (0.6 + r() * 0.4), s * (0.7 + r() * 0.3));
    const dim = 1 - 0.45 * (y - SOIL_Y) / (SOIL_BOT - SOIL_Y), v = (0.45 + r() * 0.5) * dim; col.setRGB(0.36 * v, 0.25 * v, 0.17 * v);
    return !clear(x, y, s);
  });
  // sand and grit grains (glinty), perlite (white), small stones
  add(lumpB, gritMat, 1500, () => {
    const kind = r(), s = kind < 0.9 ? 0.9 + r() * 2 : 2 + r() * 2.8, x = r() * 1600, y = SOIL_Y + 4 + r() * (SOIL_BOT - SOIL_Y + 10);
    d.position.set(x, -y, -s * 0.3); d.rotation.set(r() * 6, r() * 6, r() * 6); d.scale.set(s, s * (0.6 + r() * 0.4), s * 0.8);
    if (kind < 0.9) { const v = 0.6 + r() * 0.4, w = r(); col.setRGB(0.74 * v, (0.62 + 0.08 * w) * v, (0.45 + 0.15 * w) * v); } else col.setRGB(0.9, 0.89, 0.85);
    return !clear(x, y, s);
  });
  add(lumpB, wetMat, 70, () => {
    const s = 4 + r() * 6, x = r() * 1600, y = SOIL_Y + 14 + r() * (SOIL_BOT - SOIL_Y - 10);
    d.position.set(x, -y, -s * 0.45); d.rotation.set(r() * 6, r() * 6, r() * 6); d.scale.set(s * (0.9 + r() * 0.4), s * (0.6 + r() * 0.3), s * 0.8);
    const v = 0.45 + r() * 0.3, w = r() < 0.5; col.setRGB((w ? 0.62 : 0.55) * v, (w ? 0.5 : 0.54) * v, (w ? 0.36 : 0.5) * v);
    return !clear(x, y, s);
  });
  // crumbly rim where the cut face meets the top, and clods on the top surface (fewer + smaller with distance)
  add(lumpA, dryMat, 260, (i) => {
    const s = 2.5 + Math.pow(r(), 2) * 8, x = -60 + (i / 260) * 1720 + r() * 6, z = -r() * 14;
    d.position.set(x, -SOIL_Y + topH(x, z) + s * 0.1, z); d.rotation.set(r() * 6, r() * 6, r() * 6); d.scale.set(s, s * (0.6 + r() * 0.3), s * (0.8 + r() * 0.4));
    const v = 0.5 + r() * 0.45; col.setRGB(0.44 * v, 0.31 * v, 0.21 * v);
    return Math.abs(x - GX) > 36;
  });
  add(lumpA, dryMat, 650, () => {
    const z = -8 - Math.pow(r(), 1.6) * 700, x = X0 + 200 + r() * (WID - 400), s = (2 + Math.pow(r(), 2.4) * 11) * (1 - 0.4 * (-z / 700));
    d.position.set(x, -SOIL_Y + topH(x, z) + s * 0.2, z); d.rotation.set(r() * 6, r() * 6, r() * 6); d.scale.set(s, s * (0.55 + r() * 0.35), s * (0.8 + r() * 0.4));
    const v = 0.5 + r() * 0.5; col.setRGB(0.44 * v, 0.31 * v, 0.21 * v);
    return !(Math.abs(x - GX) < 46 && z > -50);
  });
  return { face, top };
}

export function makeBackdrop(THREE: any, sc: any) {
  const g = new THREE.PlaneGeometry(5200, 2200); g.translate(800, 0, -2200);
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: bokehTexture(THREE), fog: false })); sc.add(m); return m;
}

/** smooth grey river pebble, matte, speckled — never changes */
export function makePebble(THREE: any, sc: any, PEB: NonNullable<Box['pebble']>) {
  const g = new THREE.SphereGeometry(1, 96, 64); g.rotateY(-Math.PI / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), n = fbm(x * 1.4 + 3, y * 1.4 + z * 1.2, 4, 3), f = 1 + 0.06 * (n - 0.5); p.setXYZ(i, x * f, y * f, z * f); }
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({ map: pebbleTexture(THREE), roughness: 0.7, clearcoat: 0.12, clearcoatRoughness: 0.5, metalness: 0 }));
  m.scale.set(PEB.rx, PEB.ry, 40); m.position.set(PEB.x, -PEB.y, -8); m.rotation.z = -PEB.rot * RAD;
  m.castShadow = true; m.receiveShadow = true; sc.add(m); return m;
}

/** striped seed: two husk halves hinged at the blunt end, pale kernel inside */
export function makeSeed(THREE: any, sc: any, SEED: NonNullable<Box['seed']>) {
  const J = SEED.J, [map, bump] = huskTextures(THREE), L = SEED.len, Wd = SEED.wid;
  const shape = (g: any, k: number) => {
    g.rotateZ(-Math.PI / 2);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), taper = 1 - 0.4 * Math.pow(Math.max(0, -x), 1.5) + 0.03 * Math.max(0, x);
      const y = p.getY(i), ridge = 1 + 0.04 * Math.cos(Math.atan2(p.getZ(i), y) * 2);
      p.setXYZ(i, x * (L / 2) * k, y * (Wd / 2) * taper * k * ridge, p.getZ(i) * (Wd / 2) * 0.6 * taper * k * ridge);
    }
    g.computeVertexNormals(); return g;
  };
  const coat = new THREE.MeshStandardMaterial({ map, bumpMap: bump, bumpScale: 1.2, roughness: 0.82, metalness: 0 });
  const inner = new THREE.MeshStandardMaterial({ color: 0xd9cfb6, roughness: 0.9, side: THREE.BackSide });
  const group = new THREE.Group(), halves: any[] = [];
  [-Math.PI / 2, Math.PI / 2].forEach((ps) => {
    const pivot = new THREE.Group(); pivot.position.set(L / 2, 0, 0);
    const out = new THREE.Mesh(shape(new THREE.SphereGeometry(1, 48, 28, ps, Math.PI), 1), coat);
    const inn = new THREE.Mesh(shape(new THREE.SphereGeometry(1, 48, 28, ps, Math.PI), 0.965), inner);
    [out, inn].forEach((m) => { m.position.x = -L / 2; m.castShadow = true; m.receiveShadow = true; pivot.add(m); });
    group.add(pivot); halves.push(pivot);
  });
  const kernel = new THREE.Mesh(shape(new THREE.SphereGeometry(1, 32, 20), 0.86), new THREE.MeshPhysicalMaterial({ color: 0xece2c2, roughness: 0.55, sheen: 0.4, sheenColor: new THREE.Color(0xfff8e0) }));
  group.add(kernel);
  const c = [J[0] + Math.cos(SEED.ang * RAD) * L / 2, J[1] + Math.sin(SEED.ang * RAD) * L / 2];
  group.position.set(c[0], -c[1], -6); group.rotation.z = -SEED.ang * RAD;
  sc.add(group);
  return { group, halves, kernel };
}

/** blade geometry: base at origin, length 1 along +x. leaf = serrated ovate with stalk; cot = thick fleshy oval */
export function bladeGeo(THREE: any, kind: 'leaf' | 'cot') {
  const sh = new THREE.Shape(), N = 48, top: number[][] = [];
  if (kind === 'leaf') {
    for (let i = 0; i <= N; i++) {
      const s = i / N, x = 0.18 + 0.82 * s, w = 0.33 * Math.pow(Math.sin(Math.PI * Math.pow(s, 0.7)), 0.85) * (1 - 0.1 * s);
      const tooth = i > 3 && i < N - 2 ? ((i % 3) / 3) * 0.03 * Math.min(1, w * 8) : 0;   // forward-pointing saw teeth
      top.push([x + (i % 3 === 2 ? 0.006 : 0), w + tooth]);
    }
    sh.moveTo(0, 0.022); sh.lineTo(0.18, 0.02); top.forEach(([x, y]) => sh.lineTo(x, y));
    for (let i = top.length - 1; i >= 0; i--) sh.lineTo(top[i][0], -top[i][1]);
    sh.lineTo(0.18, -0.02); sh.lineTo(0, -0.022); sh.closePath();
  } else {
    for (let i = 0; i <= N; i++) { const s = i / N, x = 0.04 + 0.96 * s, w = 0.21 * Math.pow(Math.sin(Math.PI * Math.pow(s, 0.85)), 0.7); top.push([x, w + 0.012]); }
    sh.moveTo(0, 0.03); top.forEach(([x, y]) => sh.lineTo(x, y));
    for (let i = top.length - 1; i >= 0; i--) sh.lineTo(top[i][0], -top[i][1]);
    sh.lineTo(0, -0.03); sh.closePath();
  }
  const thick = kind === 'leaf' ? 0.008 : 0.03;
  const g = new THREE.ExtrudeGeometry(sh, { depth: thick, bevelEnabled: true, bevelThickness: thick, bevelSize: kind === 'leaf' ? 0.006 : 0.022, bevelSegments: kind === 'leaf' ? 1 : 3, curveSegments: 4 });
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i);
    p.setZ(i, p.getZ(i) + (kind === 'leaf' ? 0.55 : 0.8) * y * y - 0.07 * Math.sin(Math.PI * x) + (kind === 'leaf' ? 0.012 * Math.sin(x * 40) * Math.abs(y) * 4 : 0));
  }
  g.computeVertexNormals(); return g;
}

/* ---------- SVG overlay: glass front, vignette, labels ---------- */
export function glassDefs(SOIL_Y = 400) {
  return <defs key="gm-defs">
    <linearGradient id="gmStreak" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stopColor="#fff" stopOpacity="0" /><stop offset="0.45" stopColor="#fffaf0" stopOpacity="0.11" />
      <stop offset="0.55" stopColor="#fffaf0" stopOpacity="0.13" /><stop offset="1" stopColor="#fff" stopOpacity="0" />
    </linearGradient>
    <linearGradient id="gmEdge" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stopColor="#fff" stopOpacity="0.05" /><stop offset="0.3" stopColor="#fff" stopOpacity="0.5" /><stop offset="0.7" stopColor="#fff" stopOpacity="0.25" /><stop offset="1" stopColor="#fff" stopOpacity="0.04" />
    </linearGradient>
    <radialGradient id="gmVig" cx="0.45" cy="0.48" r="0.75">
      <stop offset="0.55" stopColor="#140d06" stopOpacity="0" /><stop offset="0.85" stopColor="#140d06" stopOpacity="0.28" /><stop offset="1" stopColor="#0b0703" stopOpacity="0.55" />
    </radialGradient>
    <filter id="gmShadow" x="-20%" y="-40%" width="140%" height="190%"><feDropShadow dx="0" dy="3" stdDeviation="5" floodColor="#000" floodOpacity="0.35" /></filter>
    <filter id="gmLine" x="-10%" y="-10%" width="120%" height="120%"><feDropShadow dx="0" dy="1" stdDeviation="1.2" floodColor="#000" floodOpacity="0.6" /></filter>
    <clipPath id="gmGlassClip"><rect x={-200} y={SOIL_Y - 70} width={2000} height={600} /></clipPath>
  </defs>;
}
/** glass pane: top edge catching light, two soft diagonal reflection streaks (model coords; wrap in the zoom transform) */
export function glass(t: number, SOIL_Y = 400) {
  const drift = 30 * Math.sin(t * 0.05);
  return <g key="gm-glass">
    <g clipPath="url(#gmGlassClip)">
      <polygon points={`${1060 + drift},${SOIL_Y - 70} ${1255 + drift},${SOIL_Y - 70} ${1010 + drift},900 ${830 + drift},900`} fill="url(#gmStreak)" />
      <polygon points={`${1285 + drift},${SOIL_Y - 70} ${1335 + drift},${SOIL_Y - 70} ${1095 + drift},900 ${1060 + drift},900`} fill="url(#gmStreak)" />
      <rect x={-200} y={SOIL_Y - 70} width={2000} height={650} fill="#e8f0e8" opacity={0.03} />
    </g>
    <rect x={-200} y={SOIL_Y - 71.5} width={2000} height={1.8} fill="url(#gmEdge)" opacity={0.6} />
    <rect x={-200} y={SOIL_Y - 69.5} width={2000} height={1} fill="#000" opacity={0.1} />
  </g>;
}
export const vignette = () => <rect key="gm-vig" x={0} y={0} width={1600} height={900} fill="url(#gmVig)" />;

/** label: white tag with soft shadow, thin white leader ending in a small ring */
export function tag(k: any, text: string, x: number, y: number, anchor: 'start' | 'end' | 'middle', to: Pt | null, o: number) {
  if (o <= 0.001) return null;
  const size = 30, w = k.measure(text, size) + 26, h = 46;
  const x0 = anchor === 'start' ? x - 13 : anchor === 'end' ? x - w + 13 : x - w / 2, y0 = y - 32;
  let lead: React.ReactNode = null;
  if (to) {
    const sx = to[0] < x0 ? x0 : to[0] > x0 + w ? x0 + w : to[0], sy = to[1] < y0 ? y0 + h / 2 : to[1] > y0 + h ? y0 + h : to[1];
    const sy2 = sx === to[0] ? (to[1] < y0 ? y0 : y0 + h) : sy;
    lead = <g filter="url(#gmLine)">
      <line x1={sx} y1={sy2} x2={to[0]} y2={to[1]} stroke="#fbfaf6" strokeWidth={2} strokeLinecap="round" />
      <circle cx={to[0]} cy={to[1]} r={4.5} fill="none" stroke="#fbfaf6" strokeWidth={2} />
    </g>;
  }
  return <g key={'tag-' + text} opacity={o}>
    {lead}
    <rect x={x0} y={y0} width={w} height={h} rx={h / 2} fill="#fbfaf6" opacity={0.94} filter="url(#gmShadow)" />
    {k.text(text, x0 + w / 2, y, { size, fill: '#26231e', ls: 0.5, w: 600 })}
  </g>;
}

/* ---------- lights + shadows (the look's fixed lighting) ---------- */
export function lights(THREE: any, sc: any, o: { fog?: boolean } = {}) {
  sc.onBeforeRender = (r: any) => { if (!r.shadowMap.enabled) { r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; } };
  if (o.fog !== false) sc.fog = new THREE.Fog(0x9a8256, 1700, 4200);
  sc.add(new THREE.HemisphereLight(0xfff1d8, 0x3e2a1c, 1.25));
  const key = new THREE.DirectionalLight(0xfff0d8, 2.5); key.position.set(-350, 950, 1000); key.target.position.set(800, -450, 0);
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 6; key.shadow.bias = -0.0004; key.shadow.normalBias = 0.5;
  Object.assign(key.shadow.camera, { left: -1100, right: 1100, top: 900, bottom: -900, near: 200, far: 4200 });
  const bounce = new THREE.DirectionalLight(0xffc98c, 0.55); bounce.position.set(1900, -1200, 700); bounce.target.position.set(800, -450, 0);
  const rim = new THREE.DirectionalLight(0xfff0c4, 1.5); rim.position.set(300, 500, -1400); rim.target.position.set(650, -250, 0);
  sc.add(key, key.target, bounce, bounce.target, rim, rim.target);
  return { key, bounce, rim };
}

/** materials of living tissue (vertex-coloured tubes) */
export const mats = {
  root: (THREE: any) => withRim(THREE, new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.48, clearcoat: 0.45, clearcoatRoughness: 0.35, sheen: 0.3, sheenColor: new THREE.Color(0xfff6e0) }), 0xfff2d6, 0.16),
  hair: (THREE: any) => new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.4, transparent: true, opacity: 0.9, depthWrite: false, emissive: new THREE.Color(0x4a4640) }),
  stem: (THREE: any) => withRim(THREE, new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.42, clearcoat: 0.25, clearcoatRoughness: 0.4, sheen: 0.4, sheenColor: new THREE.Color(0xf2f8d6) }), 0xdff0a0, 0.22),
  cot: (THREE: any) => withRim(THREE, new THREE.MeshPhysicalMaterial({ map: leafTexture(THREE, [226, 230, 214], [252, 253, 240], 'cot'), roughness: 0.34, clearcoat: 0.35, clearcoatRoughness: 0.3, sheen: 0.3, sheenColor: new THREE.Color(0xf4fadc) }), 0xc8e870, 0.3),
  leaf: (THREE: any) => withRim(THREE, new THREE.MeshPhysicalMaterial({ map: leafTexture(THREE, [78, 140, 44], [168, 210, 120], 'leaf'), roughness: 0.5, sheen: 0.6, sheenRoughness: 0.45, sheenColor: new THREE.Color(0xe6f6c0), side: THREE.DoubleSide }), 0xb6e05a, 0.38),
};

/** zoom group for SVG drawn in stage coordinates under the camera's push-in */
export const zoomG = (key: string, s: number, P: Pt, children: React.ReactNode) =>
  <g key={key} transform={`translate(${P[0]} ${P[1]}) scale(${s}) translate(${-P[0]} ${-P[1]})`}>{children}</g>;
