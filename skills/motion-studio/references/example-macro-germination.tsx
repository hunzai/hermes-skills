/* example-macro-germination.tsx — the "macro" look (nature-documentary realism, three.js) with the seedling model.
   A seed germinates against the glass front of a soil box beside a pebble that never changes; the camera pushes in on the
   seed, eases out as the shoot rises; white pill labels follow their parts. Everything comes from '@motion':
     macro.*     soil box, seed, pebble, backdrop, lights, living-tissue materials, tube builder, camera, glass, tags
     seedling.*  sprout(t, opts): root, hairs, side roots, hooked shoot, seed leaves, first leaves, crumbs (botanical order)
   Copy this as the starting point of any macro shot; change the box, the subject and the labels. */
import React from 'react';
import { scene, macro, seedling } from '@motion';

type Pt = [number, number];
const { RAD, hex, lerp3 } = macro;
const BOX: macro.Box = {
  soilY: seedling.SOIL_Y, soilBot: seedling.SOIL_BOT, gapX: seedling.J[0] + 22,
  seed: { J: seedling.J, ...seedling.SEED }, pebble: seedling.PEB,
};
const PALE = hex('#efe6b8'), GREEN = hex('#6fa442'), CREAM = hex('#f1e9d2'), CAP = hex('#d8c08a'), HAIR = hex('#fbf9f2');
const COT_PALE = hex('#ece2a6'), COT_GREEN = hex('#5c9a34');
const { seg, eo, eio } = seedling;

/* camera: push in on the seed while root and hairs grow, ease out as the shoot rises, slow breathing at the end */
function cam(t: number): { s: number; P: Pt; sx: number; sy: number } {
  const s = 1 + 0.22 * eio(seg(t, 1.5, 13)) - 0.22 * eio(seg(t, 17.5, 28)) + 0.035 * eio(seg(t, 31, 43));
  return { s, P: t < 30 ? [660, 480] : [620, 392], sx: 800 + 22 * Math.sin(t * 0.11), sy: 185 + 8 * Math.sin(t * 0.083 + 1) };
}

function setup(THREE: any, sc: any, camera: any) {
  macro.placeCamera(camera, 800, 185);
  macro.lights(THREE, sc);
  // keep loose crumbs off the plant's final path
  const fin = seedling.sprout(60); BOX.keepClear = [...fin.root, ...fin.laterals.flat(), ...fin.shoot.filter((q) => q[1] > BOX.soilY - 5)];
  macro.makeBackdrop(THREE, sc); macro.makeSoil(THREE, sc, BOX); macro.makePebble(THREE, sc, BOX.pebble!);
  const seed = macro.makeSeed(THREE, sc, BOX.seed!);
  const mk = (mat: any, cast = true) => { const m = new THREE.Mesh(new THREE.BufferGeometry(), mat); m.castShadow = cast; m.receiveShadow = true; sc.add(m); return m; };
  const root = mk(macro.mats.root(THREE)), hairs = mk(macro.mats.hair(THREE), false), shoot = mk(macro.mats.stem(THREE));
  const blade = (kind: 'cot' | 'leaf', mat: any) => { const g = macro.bladeGeo(THREE, kind); return [0, 1].map(() => { const m = new THREE.Mesh(g, mat); m.castShadow = true; m.receiveShadow = true; sc.add(m); return m; }); };
  const cots = blade('cot', macro.mats.cot(THREE)), leaves = blade('leaf', macro.mats.leaf(THREE));
  const lump = macro.lumpGeo(THREE, 5);
  const inst = (n: number, color: number) => { const m = new THREE.InstancedMesh(lump, new THREE.MeshStandardMaterial({ color, roughness: 0.6 }), n); m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; sc.add(m); return m; };
  const crumbs = inst(27, 0x4a3222), mound = inst(16, 0x503725);
  const holeG = new THREE.CircleGeometry(1, 28); holeG.rotateX(-Math.PI / 2);
  const hole = new THREE.Mesh(holeG, new THREE.MeshStandardMaterial({ color: 0x1c120b, roughness: 1 })); sc.add(hole);
  return { THREE, root, hairs, shoot, cots, leaves, crumbs, mound, hole, seed, d: new THREE.Object3D() };
}

function draw(o: any, t: number, camera: any) {
  const { THREE } = o, g = seedling.sprout(t), life = Math.max(0, t - 32), c = cam(t);
  macro.placeCamera(camera, c.sx, c.sy, c.s, c.P);

  const RB = macro.newBuf();   // root + side roots: cream, waxy cap at the tip
  macro.addTube(THREE, RB, g.root, 2, (u) => g.rootW[0] / 2 + (g.rootW[1] / 2 - g.rootW[0] / 2) * u, (u) => lerp3(CREAM, CAP, (u - 0.88) / 0.12), 12, 5);
  g.laterals.forEach((l) => macro.addTube(THREE, RB, l, 1.5, (u) => 3 - 1.4 * u, (u) => lerp3(CREAM, CAP, (u - 0.85) / 0.15), 8, 5));
  macro.setGeo(THREE, o.root, RB);

  const HB = macro.newBuf();   // root hairs: each model hair plus two finer neighbours -> white fuzz, never at the tip
  g.hairs.forEach((h, i) => {
    if (h.len < 1.5) return;
    [0, 1, 2].forEach((j) => {
      const a = (h.ang + (j - 1) * 14 + Math.sin(i * 3.1 + j) * 6) * RAD, len = h.len * (j === 1 ? 1 : 0.7 + 0.2 * Math.sin(i + j * 2));
      const bx = h.x + (j - 1) * 2.5 * Math.cos(h.ang * RAD + Math.PI / 2), by = h.y + (j - 1) * 2.5 * Math.sin(h.ang * RAD + Math.PI / 2);
      const ex = bx + Math.cos(a) * len, ey = by + Math.sin(a) * len, w = ((i + j) % 3 - 1) * 1.4;
      macro.addTube(THREE, HB, [[bx, by], [(bx + ex) / 2 - Math.sin(a) * w, (by + ey) / 2 + Math.cos(a) * w], [ex, ey]], 2 + (j - 1) * 2.5, (u) => (j === 1 ? 1.05 : 0.75) * (1 - 0.45 * u), () => HAIR, 4, 4, false);
    });
  });
  macro.setGeo(THREE, o.hairs, HB);

  const SB = macro.newBuf(), groundY = -BOX.soilY;   // shoot: pale in the dark soil, greening above the surface
  macro.addTube(THREE, SB, g.shoot, 3, (u) => g.shootW[0] / 2 + (g.shootW[1] / 2 - g.shootW[0] / 2) * u,
    (u, y) => lerp3(PALE, GREEN, g.green * Math.min(1, Math.max(0, (y - groundY + 8) / 45))), 14, 5);
  macro.setGeo(THREE, o.shoot, SB);

  const tip = g.tip, cc = lerp3(COT_PALE, COT_GREEN, g.green);   // seed leaves + first leaves
  o.cots[0].material.color.setRGB(cc[0], cc[1], cc[2]);
  o.cots.forEach((m: any, i: number) => {
    m.visible = g.cotLen > 1; const a = g.cotAng[i] + (life > 0 ? Math.sin(t * 1.3 + i * 2) * 1.6 : 0);
    m.position.set(tip[0], -tip[1], i ? 5 : 11); m.rotation.set(i ? 0.18 : -0.18, 0, -a * RAD); m.scale.setScalar(Math.max(0.01, g.cotLen));
  });
  o.leaves.forEach((m: any, i: number) => {
    m.visible = g.leafLen > 1; const a = g.leafAng[i] + (life > 0 ? Math.sin(t * 1.7 + i * 1.3) * 2.4 : 0);
    m.position.set(tip[0], -tip[1], 8); m.rotation.set(i ? 0.3 : -0.3, 0, -a * RAD); m.scale.setScalar(Math.max(0.01, g.leafLen));
  });

  o.seed.group.scale.setScalar(g.swell);   // seed swells, husk opens a little, kernel used up as the seed leaves leave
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
    const ang = (i / 16) * Math.PI * 2, rr = 14 + (i % 3) * 6 + cr * 14, x = g.crackX + Math.cos(ang) * rr * 1.3, z = -9 + Math.sin(ang) * rr * 0.5;
    const s = (5 + (i % 4) * 2) * Math.max(heave * 0.7, cr);
    d.position.set(x, -BOX.soilY + macro.topH(x, z) + heave * 3 + cr * 2, z); d.rotation.set(i + cr * Math.cos(ang), i * 2.1, i * 0.4 - cr * 0.6 * Math.cos(ang));
    d.scale.set(Math.max(0.001, s * 1.2), Math.max(0.001, s * 0.7), Math.max(0.001, s)); d.updateMatrix(); o.mound.setMatrixAt(i, d.matrix);
  }
  o.mound.instanceMatrix.needsUpdate = true;
  o.hole.visible = cr > 0.01;
  o.hole.position.set(g.crackX, -BOX.soilY + macro.topH(g.crackX, -8) + 2, -8); o.hole.scale.set(Math.max(0.01, 24 * cr), 1, Math.max(0.01, 9 * cr));
}

export default scene((t, k) => {
  const g = seedling.sprout(t), c = cam(t), Z = (q: Pt) => macro.zoomPt(q, c.s, c.P), on = (at: number) => (t < at ? 0 : k.spring(at, 0.7));
  const at = (pts: Pt[], u: number) => pts[Math.min(pts.length - 1, Math.max(0, Math.round((pts.length - 1) * u)))];
  const hi = g.hairs.length ? Math.min(g.hairs.length - 1, Math.floor(g.hairs.length * 0.35) * 2) : -1, h = hi >= 0 ? g.hairs[hi] : null;
  const hairPt: Pt | null = h ? [h.x + Math.cos(h.ang * RAD) * h.len * 0.7, h.y + Math.sin(h.ang * RAD) * h.len * 0.7] : null;
  const cotPt: Pt = [g.tip[0] + Math.cos(g.cotAng[1] * RAD) * g.cotLen * 0.6, g.tip[1] + Math.sin(g.cotAng[1] * RAD) * g.cotLen * 0.6];
  const leafPt: Pt = [g.tip[0] + Math.cos(g.leafAng[1] * RAD) * g.leafLen * 0.6, g.tip[1] + Math.sin(g.leafAng[1] * RAD) * g.leafLen * 0.6];
  const P = BOX.pebble!;
  return k.all([
    k.three('macro', 0, 0, 1600, 900, { setup, draw, fov: 30 }),
    macro.glassDefs(BOX.soilY),
    macro.zoomG('glass-z', c.s, c.P, macro.glass(t, BOX.soilY)),
    macro.vignette(),
    macro.tag(k, 'pebble · der Kieselstein', 1300, 752, 'middle', Z([P.x + 30, P.y + P.ry - 14]), on(6)),
    macro.tag(k, 'root · die Wurzel', 470, 752, 'end', Z(at(g.root, 0.8)), on(8)),
    macro.tag(k, 'root hairs · die Wurzelhaare', 470, 560, 'end', hairPt ? Z(hairPt) : null, on(13)),
    macro.tag(k, 'shoot · der Spross', 470, 300, 'end', Z(at(g.shoot, 0.5)), on(19)),
    macro.tag(k, 'seed leaves · die Keimblätter', 820, 200, 'start', Z(cotPt), on(24)),
    macro.tag(k, 'first leaves · die ersten Laubblätter', 820, 72, 'start', Z(leafPt), on(29)),
  ]);
});
