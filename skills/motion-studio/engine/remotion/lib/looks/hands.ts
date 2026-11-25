/* looks/hands.ts — realistic human hands for the macro look: the WebXR generic hand models (MIT, Amazon; a smooth skinned
   anatomical hand with 25 joints: wrist, thumb 4, each finger metacarpal + 3 phalanges + tip), posed by bending joints.
   Use inside k.three:  { load: macro.loadHands, setup: (T, sc, cam, C, H) => { const L = macro.makeHand(T, H, 'left', { scale: 900 }); … },
                         draw: (o, t) => macro.poseHand(THREE, o.L, { curl: 0.35, spread: 0.1 }) }
   The model's units are metres (a hand is ~0.19 m long); `scale` turns that into stage units. The hand points along its
   local -Z from the wrist, palm toward -Y; orient it with the returned group (`hand.group`). */
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
// the two binary models ship as files (assets/hands/*.glb, MIT, see assets/LICENSE-webxr-hands.md); driver.mjs bundles
// every .glb as an inline data: URI, so scenes still need no files at render time
// @ts-ignore — webpack asset module
import LEFT_GLB from '../../assets/hands/left.glb';
// @ts-ignore — webpack asset module
import RIGHT_GLB from '../../assets/hands/right.glb';

const b64 = (s: string) => { const bin = atob(s.slice(s.indexOf(',') + 1)), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u.buffer; };
const parse = (THREE: any, s: string) => new Promise<any>((res, rej) => new GLTFLoader().parse(b64(s), '', (g: any) => res(g.scene), rej));

/** both hand models, parsed once per layer: pass as k.three's `load` */
export async function loadHands(THREE: any) {
  const [left, right] = await Promise.all([parse(THREE, LEFT_GLB), parse(THREE, RIGHT_GLB)]);
  return { left, right };
}

export type Hand = { group: any; mesh: any; bones: Record<string, any>; rest: Record<string, any>; restPos: Record<string, any>; side: 'left' | 'right'; mat: any };

/** a skin material: warm subsurface-like rim, soft sheen, slightly pinker where `pink` (0..1) */
export function skinMaterial(THREE: any, o: { color?: number; rim?: number } = {}) {
  const m = new THREE.MeshPhysicalMaterial({ color: o.color ?? 0xe2a98a, roughness: 0.52, sheen: 0.55, sheenRoughness: 0.5, sheenColor: new THREE.Color(0xffd9c4), clearcoat: 0.12, clearcoatRoughness: 0.6 });
  const rim = new THREE.Color(0xff9a7a);
  m.onBeforeCompile = (sh: any) => {
    sh.uniforms.rimCol = { value: new THREE.Vector3(rim.r * (o.rim ?? 0.35), rim.g * (o.rim ?? 0.35), rim.b * (o.rim ?? 0.35)) };
    sh.fragmentShader = 'uniform vec3 rimCol;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>',
      '#include <emissivemap_fragment>\n totalEmissiveRadiance += rimCol * pow(1.0 - abs(dot(normalize(vViewPosition), normal)), 2.2);');
  };
  m.customProgramCacheKey = () => 'skinrim' + (o.rim ?? 0.35);
  return m;
}

/** one posable hand (a clone, so a layer may hold several); scale: stage units per metre */
export function makeHand(THREE: any, H: { left: any; right: any }, side: 'left' | 'right', o: { scale?: number; material?: any } = {}): Hand {
  const root = cloneSkinned(H[side]), group = new THREE.Group(), bones: Record<string, any> = {}, rest: Record<string, any> = {};
  let mesh: any = null;
  root.traverse((n: any) => {
    if (n.isSkinnedMesh) { mesh = n; n.castShadow = true; n.receiveShadow = true; n.frustumCulled = false; }
    if (n.isBone || /finger|thumb|wrist/.test(n.name || '')) { bones[n.name] = n; rest[n.name] = n.quaternion.clone(); }
  });
  // the model's joints are a FLAT list under the armature (WebXR sends every joint pose on its own), so a finger is posed
  // by forward kinematics in armature space: each joint turns about the previous joint's pivot (see poseHand)
  const restPos: Record<string, any> = {};
  Object.keys(bones).forEach((n) => { restPos[n] = bones[n].position.clone(); });
  const mat = o.material || skinMaterial(THREE);
  if (mesh) mesh.material = mat;   // keep the model's own normals: recomputing them from the winding flips them on the mirrored hand
  root.scale.setScalar(o.scale ?? 1000);
  group.add(root);
  return { group, mesh, bones, rest, restPos, side, mat };
}

const FINGERS = ['index-finger', 'middle-finger', 'ring-finger', 'pinky-finger'];
const SEGS = ['phalanx-proximal', 'phalanx-intermediate', 'phalanx-distal'];

/** pose: curl 0 (open) .. 1 (fist), per-finger override `fingers` [index, middle, ring, little], spread -1..1 (fan),
    thumb 0..1. Pure: always starts from the rest pose. */
export function poseHand(THREE: any, h: Hand, p: { curl?: number; fingers?: number[]; spread?: number; thumb?: number } = {}) {
  const P = h.restPos, B = h.bones, V = (n: string) => P[n].clone();
  Object.keys(h.rest).forEach((n) => { B[n].quaternion.copy(h.rest[n]); B[n].position.copy(P[n]); });
  // hand frame from the rest pose (armature space): across = index -> little knuckle, palm = the side the thumb lies on
  const across = V('pinky-finger-phalanx-proximal').sub(V('index-finger-phalanx-proximal')).normalize();
  const fdir = V('middle-finger-tip').sub(V('middle-finger-phalanx-proximal')).normalize();
  const nrm = new THREE.Vector3().crossVectors(across, fdir).normalize();
  const palm = V('thumb-tip').sub(V('index-finger-phalanx-proximal')).dot(nrm) > 0 ? 1 : -1;   // +angle about `across` moves tips along +nrm
  const chain = (names: string[], axis: any, angles: number[], fan = 0, fanAxis: any = null) => {
    let R = new THREE.Quaternion(); const q = new THREE.Quaternion();
    if (fan && fanAxis) R.setFromAxisAngle(fanAxis, fan);
    let pivot = V(names[0]), prevRest = V(names[0]);
    names.forEach((n, k) => {
      if (!B[n]) return;
      if (k > 0) { pivot = pivot.clone().add(P[n].clone().sub(prevRest).applyQuaternion(R)); prevRest = V(n); }
      if (k < angles.length) R = q.setFromAxisAngle(axis, angles[k]).clone().multiply(R);
      B[n].position.copy(pivot); B[n].quaternion.copy(R.clone().multiply(h.rest[n]));
    });
  };
  ['index-finger', 'middle-finger', 'ring-finger', 'pinky-finger'].forEach((f, i) => {
    const c = p.fingers && p.fingers[i] != null ? p.fingers[i] : p.curl ?? 0.2, g = palm * c * (1 + 0.06 * i);
    chain([f + '-phalanx-proximal', f + '-phalanx-intermediate', f + '-phalanx-distal', f + '-tip'], across, [1.25 * g, 1.5 * g, 0.9 * g], (i - 1.3) * 0.09 * (p.spread || 0), nrm);
  });
  const tc = p.thumb ?? (p.curl ?? 0.2) * 0.5;
  const tdir = V('thumb-tip').sub(V('thumb-phalanx-proximal')).normalize();
  const taxis = new THREE.Vector3().crossVectors(tdir, nrm).normalize();
  const tip0 = V('thumb-tip'), probe = tip0.clone().sub(V('thumb-phalanx-proximal')).applyQuaternion(new THREE.Quaternion().setFromAxisAngle(taxis, 0.1));
  const ts = probe.dot(V('middle-finger-phalanx-proximal').sub(V('thumb-phalanx-proximal'))) > tip0.clone().sub(V('thumb-phalanx-proximal')).dot(V('middle-finger-phalanx-proximal').sub(V('thumb-phalanx-proximal'))) ? 1 : -1;
  chain(['thumb-phalanx-proximal', 'thumb-phalanx-distal', 'thumb-tip'], taxis, [ts * tc * 0.5, ts * tc * 0.8]);
}
