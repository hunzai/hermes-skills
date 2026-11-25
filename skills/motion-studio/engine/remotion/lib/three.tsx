/* three.tsx — a three.js layer inside a scene: k.three(id, x, y, w, h, { load?, setup, draw, camera }).
   Use it only when the sentence needs real depth: a body turning to show its other side, a cell cut open in 3D, an orbit,
   a volume filling. Everything flat (labels, arrows, ticks, diagrams) stays SVG. The layer is a canvas in a foreignObject,
   so it sits in the SVG's drawing order: SVG drawn after it lies on top of it.
   load(THREE) (optional) returns a Promise of assets (e.g. glTF models: macro.loadHands); Remotion waits for it (delayRender)
   before the first frame is drawn, and setup gets the result as its 5th argument.
   setup(THREE, scene, camera, C, assets) builds the objects ONCE and returns them; draw(objs, t, camera) poses them for second t.
   draw must be a pure function of t (frames render in any order, in separate tabs) — never accumulate state between frames. */
import React, { useLayoutEffect, useRef, useState } from 'react';
import { cancelRender, continueRender, delayRender } from 'remotion';
import * as THREE from 'three';

THREE.ColorManagement.enabled = false;   // brand hex values pass through untouched

export type ThreeOpts = {
  load?: (three: typeof THREE) => Promise<any>;
  setup: (three: typeof THREE, scene: THREE.Scene, camera: THREE.PerspectiveCamera, C: Record<string, string>, assets?: any) => any;
  draw: (objs: any, t: number, camera: THREE.PerspectiveCamera) => void;
  fov?: number; o?: number; px?: number;   // px: canvas pixels per drawing unit (default 1.2 = 1920/1600)
};

type Live = { renderer: THREE.WebGLRenderer; scene: THREE.Scene; camera: THREE.PerspectiveCamera; objs: any };

const ThreeLayer: React.FC<{ x: number; y: number; w: number; h: number; t: number; C: Record<string, string>; opts: ThreeOpts }> = ({ x, y, w, h, t, C, opts }) => {
  const ref = useRef<HTMLCanvasElement>(null), live = useRef<Live | null>(null), released = useRef(false);
  const [assets, setAssets] = useState<{ v: any } | null>(opts.load ? null : { v: undefined });
  const [handle] = useState(() => (opts.load ? delayRender('loading 3D assets') : null));
  useLayoutEffect(() => {
    if (!opts.load || assets) return;
    let alive = true;
    opts.load(THREE).then((v) => { if (alive) { setAssets({ v }); } })
      .catch((e) => cancelRender(new Error('k.three load failed: ' + (e && e.message ? e.message : e))));
    return () => { alive = false; };
  }, []);
  const px = opts.px || 1.2, cw = Math.round(w * px), ch = Math.round(h * px);
  useLayoutEffect(() => {
    if (!assets) return;
    if (!live.current) {
      const renderer = new THREE.WebGLRenderer({ canvas: ref.current!, antialias: true, alpha: true, preserveDrawingBuffer: true });
      renderer.setPixelRatio(1); renderer.setSize(cw, ch, false); renderer.setClearColor(0x000000, 0);
      renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
      const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(opts.fov || 35, w / h, 0.1, 1000);
      camera.position.set(0, 0, 10);
      live.current = { renderer, scene, camera, objs: opts.setup(THREE, scene, camera, C, assets.v) };
    }
    const L = live.current;
    opts.draw(L.objs, t, L.camera);
    L.camera.updateProjectionMatrix();
    L.renderer.render(L.scene, L.camera);
    if (handle != null && !released.current) { released.current = true; continueRender(handle); }
  });
  useLayoutEffect(() => () => { live.current?.renderer.dispose(); live.current = null; }, []);
  return (
    <foreignObject x={x} y={y} width={w} height={h} opacity={opts.o != null && opts.o < 1 ? opts.o : undefined}>
      <canvas ref={ref} width={cw} height={ch} style={{ width: '100%', height: '100%', display: 'block' }} />
    </foreignObject>
  );
};

export const threeLayer = (id: string, x: number, y: number, w: number, h: number, t: number, C: Record<string, string>, opts: ThreeOpts) =>
  <ThreeLayer key={'three-' + id} x={x} y={y} w={w} h={h} t={t} C={C} opts={opts} />;

export { THREE };
