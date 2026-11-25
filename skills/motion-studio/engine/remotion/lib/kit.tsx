/* kit.tsx — the motion-studio drawing kit on Remotion. A scene is fn(t, k) => JSX: draw everything visible at time t
   (seconds). Same t => same pixels, so Remotion can render any frame on its own and geometry stays exact.
   k mirrors the old kin.js kit (k.p, k.at, k.shot, k.use, k.bi …) but every drawing call RETURNS an SVG element, and
   Remotion's own tools are on it too: k.frame, k.fps, k.spring(at) (calm physical motion), k.ink(d, p) (evolvePath). */
import React, { createContext, useContext } from 'react';
import { spring, staticFile } from 'remotion';
import { evolvePath } from '@remotion/paths';
import { threeLayer, ThreeOpts } from './three';

export type Pt = [number, number];
export type O = Record<string, any>;
export type Spec = Record<string, any>;
type Comp = (c: CompClock, k: Kit, o: O) => React.ReactNode;
export type CompClock = { t: number; lt: number; T: number; ph: number; p: (a: number, b: number, ease?: string) => number };

export const DEFAULT_C = { paper: '#FFF4E0', ink: '#141210', red: '#D93A1E', green: '#0E6B45', gold: '#E3B008', muted: '#6E6558', blue: '#2E6FB7', leaf: '#8AB86B', sky: '#CFE3F0' };
export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const E: Record<string, (x: number) => number> = {
  linear: (x) => x, in: (x) => x * x * x, out: (x) => 1 - Math.pow(1 - x, 3),
  inout: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  slam: (x) => { const c1 = 0.55, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },   // ~4% overshoot
  back: (x) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
  sine: (x) => -(Math.cos(Math.PI * x) - 1) / 2,
};
const f = (x: number) => Math.round(x * 1000) / 1000;
const kids = (a: React.ReactNode[]) => React.Children.toArray(a);

// ---------------------------------------------------------------- component registry (reusable, tested animations)
const REG: Record<string, Comp> = {};
/** component(name, (c, k, o) => JSX): c = {t, lt, T, ph, p(a, b, ease)}; ph = 0..1 progress through the window given by k.use,
 *  so the animation fits whatever beat it is given; draw in W x H coordinates (1600 x 900 for a film) centred on (800, 450). */
export const component = (name: string, fn: Comp) => { REG[name] = fn; return fn; };
export const componentNames = () => Object.keys(REG);
type ObjFn = (x: number, y: number, s?: number, o?: any, ...rest: any[]) => React.ReactNode;
const OBJ: ((k: Kit) => Record<string, ObjFn>)[] = [];
/** objects(k => ({ name: (x, y, scale, opts) => JSX })): shared drawings, available everywhere as k.obj.name(...) */
export const objects = (fn: (k: Kit) => Record<string, ObjFn>) => { OBJ.push(fn); };

export const SpecCtx = createContext<{ spec: Spec; t: number; frame: number; fps: number } | null>(null);

export type Kit = ReturnType<typeof makeKit>;

export function makeKit(spec: Spec, t: number, frame: number, fps: number) {
  const THEME = spec.theme || {};
  const FONT = Object.assign({ display: 'Anton', body: 'Archivo' }, THEME.fonts || {});
  const C: Record<string, string> = Object.assign({}, DEFAULT_C, THEME.palette || {});
  const narr: string = spec.narration || '';
  const attrs = (o: O = {}) => ({
    fill: o.fill || 'none', stroke: o.color || o.stroke || C.ink, strokeWidth: o.w == null ? 8 : o.w,
    strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, opacity: o.o != null && o.o < 1 ? f(o.o) : undefined,
  });
  // draw-on: o.p in 0..1 of the stroke length (pathLength normalised)
  const drawn = (Tag: 'path' | 'circle', geom: O, o: O = {}) => {
    const p = o.p != null ? clamp(o.p) : 1;
    if (p <= 0.004) return null;
    const a = attrs(o);
    const dash = p >= 1 ? (o.dash ? { strokeDasharray: o.dash } : {}) : { strokeDasharray: `${f(p)} 2`, pathLength: 1 };
    return <Tag {...geom} {...a} {...dash} />;
  };
  const k = {
    spec, t, frame, fps, C, E, FONT, W: (spec.w || 1600) as number, H: (spec.h || 900) as number, clamp,
    lerp: (a: number, b: number, u: number) => a + (b - a) * u,
    lerpPt: (a: Pt, b: Pt, u: number): Pt => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u],
    dist: (a: Pt, b: Pt) => Math.hypot(b[0] - a[0], b[1] - a[1]),
    rad: (d: number) => (d * Math.PI) / 180, deg: (r: number) => (r * 180) / Math.PI,
    pt: (cx: number, cy: number, r: number, d: number): Pt => [cx + r * Math.cos((d * Math.PI) / 180), cy - r * Math.sin((d * Math.PI) / 180)],   // math angle, counter-clockwise on screen
    angleOf: (v: Pt, p: Pt) => (Math.atan2(-(p[1] - v[1]), p[0] - v[0]) * 180) / Math.PI,
    along(pts: Pt[], u: number, closed?: boolean): Pt {                       // point at fraction u of a polyline's length
      const P = closed ? pts.concat([pts[0]]) : pts; let L = 0; const seg: number[] = [];
      for (let i = 0; i < P.length - 1; i++) { const d = k.dist(P[i], P[i + 1]); seg.push(d); L += d; }
      let r = clamp(u) * L;
      for (let i = 0; i < seg.length; i++) { if (r <= seg[i] || i === seg.length - 1) return k.lerpPt(P[i], P[i + 1], seg[i] ? r / seg[i] : 0); r -= seg[i]; }
      return P[P.length - 1];
    },
    // ---- time
    p: (tt: number, a: number, b: number, ease = 'inout') => E[ease](clamp((tt - a) / (b - a))),   // eased 0..1 progress between a and b
    between: (tt: number, a: number, b: number) => tt >= a && tt < b,
    pulse: (tt: number, a: number, b: number, edge = 0.25) => clamp((tt - a) / edge) * clamp((b - tt) / edge),   // 0 -> 1 -> 0 window
    bump: (tt: number, at: number, len = 0.8) => { const u = (tt - at) / len; return u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u); },   // a soft 0 -> 1 -> 0 pulse that links a figure to what it counts
    spring: (at: number, seconds = 0.7, damping = 200) => spring({ frame: frame - Math.round(at * fps), fps, config: { damping }, durationInFrames: Math.round(seconds * fps) }),   // Remotion spring; damping 200 = no overshoot (calm)
    at(phrase: string, off = 0): number {                                    // seconds when a phrase is spoken: word-exact when the narration recorded word timing
      const i = narr.toLowerCase().indexOf(phrase.toLowerCase());
      if (i < 0) throw new Error('at(): phrase not in narration: ' + phrase);
      let tt = spec.lead;
      const s = (spec.sentences || []).find((x: O) => i < x.c1);
      if (s && s.m) {
        const x = i - s.c0; let w = s.m[s.m.length - 1][1];
        for (let q = 0; q < s.m.length - 1; q++) if (x >= s.m[q][0] && x <= s.m[q + 1][0]) { w = s.m[q][1] + ((s.m[q + 1][1] - s.m[q][1]) * (x - s.m[q][0])) / Math.max(1, s.m[q + 1][0] - s.m[q][0]); break; }
        tt = s.t0 + w;
      } else if (s) tt = s.t0 + (s.t1 - s.t0) * Math.max(0, (i - s.c0) / Math.max(1, s.c1 - s.c0));
      return Math.round((tt + off) * 100) / 100;
    },
    rand: (seed: number) => { let s = seed >>> 0 || 1; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; },
    hatch: (c: string) => (({ ink: 'url(#hInk)', green: 'url(#hGreen)', red: 'url(#hRed)', gold: 'url(#hGold)' } as O)[c] || c),
    // ---- text measuring (canvas; the Stage renders nothing until the fonts are loaded)
    measure(txt: string, size: number, face?: string) {
      const cv: HTMLCanvasElement = ((k as O)._cv = (k as O)._cv || document.createElement('canvas'));
      const c = cv.getContext('2d')!; c.font = (face === 'display' ? '' : '700 ') + size + 'px ' + (face === 'display' ? FONT.display : FONT.body);
      return c.measureText(txt).width + (txt.length - 1) * 2;
    },
    fit(txt: string, maxW: number, size = 120, face = 'display', min = 18) { let s = size; while (s > min && k.measure(txt, s, face) > maxW) s -= 2; return s; },
    wrap(txt: string, maxW: number, size: number, face = 'body') { const lines: string[] = []; let cur = ''; txt.split(/\s+/).forEach((w) => { const tt = cur ? cur + ' ' + w : w; if (cur && k.measure(tt, size, face) > maxW) { lines.push(cur); cur = w; } else cur = tt; }); if (cur) lines.push(cur); return lines; },
    typed: (s: string, p: number) => s.slice(0, Math.round(s.length * clamp(p))),
    // ---- assets: a file named in the scene (copied into the render's public folder by `motion build`)
    asset(name: string) { const m = (spec.assets || {})[name]; if (!m) throw new Error('asset not found: ' + name + ' (motion build copies every k.asset(\'…\') / k.art(\'…\') the scene names)'); return staticFile(m); },
    src: (x: string) => (/^(data:|https?:)/.test(x) ? x : k.asset(x)),     // an image reference from opts: a data:/http URI as is, anything else a copied asset
    // ---- drawing: every call returns an SVG element (null when invisible); put them in JSX or in k.all([...])
    all: (a: React.ReactNode[]) => <>{kids(a)}</>,
    line: (x1: number, y1: number, x2: number, y2: number, o?: O) => drawn('path', { d: `M${f(x1)} ${f(y1)}L${f(x2)} ${f(y2)}` }, o),
    poly: (pts: Pt[], o?: O) => drawn('path', { d: `M${pts.map((q) => f(q[0]) + ' ' + f(q[1])).join('L')}${o && o.close === false ? '' : 'Z'}` }, o),
    path: (d: string, o?: O) => drawn('path', { d }, o),
    circle(cx: number, cy: number, r: number, o: O = {}) {
      const p = o.p != null ? o.p : 1, out: React.ReactNode[] = [];
      if (o.fill && o.fill !== 'none' && p >= 1) out.push(<circle cx={f(cx)} cy={f(cy)} r={f(r)} fill={o.fill} stroke="none" opacity={o.o != null ? f(o.o) : undefined} />);
      if (p > 0) out.push(<g transform={`rotate(-90 ${f(cx)} ${f(cy)})`}>{drawn('circle', { cx: f(cx), cy: f(cy), r: f(r) }, Object.assign({}, o, { fill: 'none' }))}</g>);
      return k.all(out);
    },
    dot: (x: number, y: number, r = 10, o: O = {}) => <circle cx={f(x)} cy={f(y)} r={f(r)} fill={o.fill || o.color || C.ink} opacity={o.o != null ? f(o.o) : undefined} />,
    rect: (x: number, y: number, w: number, h: number, o?: O) => k.poly([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], o),
    arc(cx: number, cy: number, r: number, a0: number, a1: number, o?: O) {    // math degrees, from a0 sweeping to a1
      const s = k.pt(cx, cy, r, a0), e = k.pt(cx, cy, r, a1), sweep = a1 >= a0 ? 0 : 1;
      return drawn('path', { d: `M${f(s[0])} ${f(s[1])}A${f(r)} ${f(r)} 0 ${Math.abs(a1 - a0) > 180 ? 1 : 0} ${sweep} ${f(e[0])} ${f(e[1])}` }, o);
    },
    angleMark(v: Pt, a: Pt, b: Pt, r: number, o?: O): [React.ReactNode, number] {   // arc at vertex v between rays v->a and v->b; returns [element, angle in degrees]
      const da = k.angleOf(v, a); let db = k.angleOf(v, b); while (db < da) db += 360; let span = db - da;
      if (span > 180) { span = 360 - span; return [k.arc(v[0], v[1], r, db, da + 360, o), span]; }
      return [k.arc(v[0], v[1], r, da, db, o), span];
    },
    // an ink path that draws itself with Remotion's evolvePath (p 0..1); hand-drawn lines: k.inkLine
    ink(d: string, p: number, o: O = {}) {
      if (p <= 0.004) return null;
      const ev = evolvePath(clamp(p), d);
      return <path d={d} {...attrs(o)} strokeDasharray={p >= 1 && o.dash ? o.dash : ev.strokeDasharray} strokeDashoffset={p >= 1 && o.dash ? 0 : ev.strokeDashoffset} />;
    },
    inkLine(pts: Pt[], seed = 1, amp = 1.6) {                                // a path string through pts with a tiny deterministic hand wobble
      let d = '';
      for (let s = 0; s < pts.length - 1; s++) {
        const [ax, ay] = pts[s], [bx, by] = pts[s + 1], L = Math.hypot(bx - ax, by - ay) || 1, nx = -(by - ay) / L, ny = (bx - ax) / L, n = Math.max(4, Math.round(L / 40));
        for (let i = s === 0 ? 0 : 1; i <= n; i++) { const u = i / n, w = amp * Math.sin(Math.PI * u) * Math.sin(u * 9 + seed * 2.1 + s); d += `${i === 0 && s === 0 ? 'M' : 'L'}${f(ax + (bx - ax) * u + nx * w)} ${f(ay + (by - ay) * u + ny * w)} `; }
      }
      return d;
    },
    text(s: string | number, x: number, y: number, o: O = {}) {
      const fam = o.face === 'display' ? FONT.display + ", 'Anton', 'Haettenschweiler', sans-serif" : FONT.body + ", 'Archivo', 'Helvetica Neue', Arial, sans-serif";
      return <text x={f(x)} y={f(y)} textAnchor={o.anchor || 'middle'} fontFamily={fam} fontSize={o.size || 40} fontWeight={o.face === 'display' ? undefined : o.w || 700}
        fill={o.fill || C.ink} letterSpacing={o.ls == null ? 2 : o.ls} opacity={o.o != null ? f(o.o) : undefined}>{String(s)}</text>;
    },
    shout: (s: string | number, x: number, y: number, o: O = {}) => k.text(s, x, y, Object.assign({ size: 120, face: 'display' }, o)),
    label: (s: string | number, x: number, y: number, o: O = {}) => k.text(s, x, y, Object.assign({ size: 38 }, o)),
    cap: (s: string | number, x: number, y: number, o: O = {}) => k.text(s, x, y, Object.assign({ size: 26, w: 600, fill: C.muted, ls: 1 }, o)),
    // a label in two languages: English, and under it the same words in the film's second on-screen language (film.json "screen_lang"), smaller and muted
    bi(en: string, de: string | null | undefined, x: number, y: number, o: O = {}) {
      const s = o.size || 38;
      return <>{k.text(en, x, y, Object.assign({ size: s }, o))}{de ? k.text(de, x, y + s * 0.98, Object.assign({}, o, { size: Math.round(s * 0.74), fill: o.subFill || C.muted, w: 600 })) : null}</>;
    },
    // a picture from the art folder or the brand: k.art('seat.png', cx, cy, w, h, {rot, o, s})
    art(name: string, cx: number, cy: number, w: number, h: number, o: O = {}) {
      return <g opacity={o.o != null ? f(o.o) : undefined} transform={`translate(${f(cx)} ${f(cy)}) rotate(${f(o.rot || 0)}) scale(${f(o.s == null ? 1 : o.s)})`}>
        <image href={k.asset(name)} x={f(-w / 2)} y={f(-h / 2)} width={f(w)} height={f(h)} preserveAspectRatio="xMidYMid meet" /></g>;
    },
    raw: (svg: string) => <g dangerouslySetInnerHTML={{ __html: svg }} />,
    // coloured-pencil look for drawn things (plants, animals, organs, cells): soft wobbling edges and visible pencil grain in
    // every fill and stroke. Wrap a drawing: k.pencil([k.path(leaf, {fill: k.C.leaf, color: k.C.green, w: 4}), …]). Labels stay outside.
    pencil: (children: React.ReactNode, o: O = {}) => <g filter="url(#pencil)" opacity={o.o != null ? f(o.o) : undefined}>{Array.isArray(children) ? kids(children) : children}</g>,
    // a three.js layer (real 3D) at x, y, w, h — only when the sentence needs depth (something turning, a body in the round, an orbit);
    // see lib/three.tsx. Everything flat stays SVG and may be drawn on top of it.
    three: (id: string, x: number, y: number, w: number, h: number, o: ThreeOpts) => threeLayer(id, x, y, w, h, t, C, o),
    // group with a transform: opacity o, translate (x, y), rotate rot deg (clockwise on screen) about local pivot [cx, cy], scale s
    g(children: React.ReactNode, o: O = {}) {
      if (children == null || children === false) return null;
      const [cx, cy] = o.pivot || [0, 0];
      return <g transform={`translate(${f(o.x || 0)} ${f(o.y || 0)}) translate(${f(cx)} ${f(cy)}) rotate(${f(o.rot || 0)}) scale(${f(o.s == null ? 1 : o.s)}) translate(${f(-cx)} ${f(-cy)})`}
        opacity={o.o != null ? f(o.o) : undefined}>{Array.isArray(children) ? kids(children) : children}</g>;
    },
    obj: {} as Record<string, ObjFn>,   // shared drawings (components/objects.tsx), filled below
    // k.use(name, t0, t1, opts): run a library component from t0 to t1 (seconds or a spoken phrase; t1 null = to the end), fading out after t1
    use(name: string, t0: number | string, t1: number | string | null, o: O = {}): React.ReactNode {
      const fn = REG[name];
      if (!fn) throw new Error('unknown component: ' + name + ' (have: ' + Object.keys(REG).join(', ') + ')');
      const a = typeof t0 === 'string' ? k.at(t0) : t0, b = t1 == null ? null : typeof t1 === 'string' ? k.at(t1) : t1;
      if (t < a) return null;
      const T = b == null ? Math.max(0.1, spec.dur - a) : Math.max(0.1, b - a), lt = t - a, ph = clamp(lt / T);
      const fade = b == null || o.exit === false ? 1 : clamp((b + 0.3 - t) / 0.3);
      if (fade <= 0) return null;
      const c: CompClock = { t, lt, T, ph, p: (x, y, ease = 'inout') => E[ease](clamp((ph - x) / (y - x))) };
      return k.g(fn(c, k, o), { x: o.at ? o.at[0] : 0, y: (o.at ? o.at[1] : 0) + (1 - fade) * 40, s: o.scale || 1, pivot: [k.W / 2, k.H / 2], o: fade });
    },
    // k.shot(s | [a, b], (p, w) => JSX): the animation for narrated sentence(s) a..b, drawn only while they are spoken; p = 0..1 progress,
    // w = {t0, t1, lt, dur, use(name, opts)}; fades in/out over 0.25 s. The first answering shot starts under the fading chapter card.
    shot(sel: number | [number, number], fn: (p: number, w: O) => React.ReactNode): React.ReactNode {
      const sh: O[] = spec.shots || [], a = Array.isArray(sel) ? sel[0] : sel, b = Array.isArray(sel) ? sel[1] : sel;
      const F = sh.find((x) => x.s === a), L = sh.find((x) => x.s === b);
      if (!F || !L) throw new Error('k.shot: no narrated sentence ' + sel + ' (is there a points.json?)');
      const first = sh.find((x) => !x.card) || sh[0];
      const t0 = spec.card && a === first.s ? Math.min(F.t0, spec.lead - 0.35) : F.t0, t1 = L.t1;
      if (t < t0 - 0.001 || t >= t1 + 0.25) return null;
      const lt = t - t0, dur = Math.max(0.1, t1 - t0);
      const w = { t0, t1, lt, dur, use: (name: string, o2?: O) => k.use(name, t0, t1, Object.assign({ exit: false }, o2 || {})) };
      return k.g(fn(clamp(lt / dur), w), { o: Math.min(clamp(lt / 0.25), t >= t1 ? clamp(1 - (t - t1) / 0.25) : 1) });
    },
  };
  OBJ.forEach((fn) => Object.assign(k.obj, fn(k)));
  return k;
}

export const useK = (): Kit => {
  const ctx = useContext(SpecCtx);
  if (!ctx) throw new Error('useK() outside <Stage>');
  return makeKit(ctx.spec, ctx.t, ctx.frame, ctx.fps);
};

/** scene((t, k) => JSX, { card }): a chapter's animation (the default export of scene.tsx). `card: (k, cx, cy, w, h) => JSX` draws the
 *  chapter card's picture in code (fitted in the w x h box centred on cx, cy) instead of the spec.json card `art` image. */
export type CardDraw = (k: Kit, cx: number, cy: number, w: number, h: number) => React.ReactNode;
export const scene = (fn: (t: number, k: Kit) => React.ReactNode, opts: { card?: CardDraw } = {}): React.FC => {
  const Scene: React.FC = () => { const k = useK(); return <>{fn(k.t, k)}</>; };
  (Scene as any).cardDraw = opts.card;
  return Scene;
};
