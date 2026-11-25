/* stage.tsx — what every frame is drawn on: the brand's fonts (loaded before the first frame), the paper and texture,
   the chapter card (spoken question, then fading into the answer), the scene itself, and the bottom point banner. */
import React, { useEffect, useRef, useState } from 'react';
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { makeKit, SpecCtx, Spec } from './kit';

const parchment = (W: number, H: number) => `<defs><filter id="pgrain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9 0.35" numOctaves="3" seed="7"/><feColorMatrix values="0 0 0 0 0.35  0 0 0 0 0.26  0 0 0 0 0.12  0 0 0 0.55 -0.08"/></filter><radialGradient id="pvig" cx="50%" cy="50%" r="75%"><stop offset="62%" stop-color="#3a2a10" stop-opacity="0"/><stop offset="100%" stop-color="#3a2a10" stop-opacity="0.38"/></radialGradient></defs><rect x="0" y="0" width="${W}" height="${H}" filter="url(#pgrain)" opacity="0.5"/><rect x="0" y="0" width="${W}" height="${H}" fill="url(#pvig)"/>`;
const sketchDefs = (W: number, H: number) => {
  const R = `filterUnits="userSpaceOnUse" x="0" y="0" width="${W}" height="${H}"`;
  return `<filter id="skInk" ${R}><feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="3.4" xChannelSelector="R" yChannelSelector="G"/></filter>`
    + `<filter id="skPencil" ${R}><feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0.33  0 0 0 0 0.33  0 0 0 0 0.37  -0.3 -0.59 -0.11 0 1" result="g0"/><feComposite in="g0" in2="SourceAlpha" operator="in" result="g"/><feMorphology in="g" operator="dilate" radius="1" result="d"/><feTurbulence type="fractalNoise" baseFrequency="0.011" numOctaves="2" seed="11" result="n2"/><feDisplacementMap in="d" in2="n2" scale="10" xChannelSelector="G" yChannelSelector="R" result="m"/><feGaussianBlur in="m" stdDeviation="0.8"/></filter>`
    + `<filter id="skGrain" ${R}><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="5"/><feColorMatrix values="0 0 0 0 0.3  0 0 0 0 0.3  0 0 0 0 0.3  0 0 0 0.4 -0.08"/></filter>`;
};

const useFonts = (faces: { family: string; weight: number; src: string }[]) => {
  const [handle] = useState(() => delayRender('loading the brand fonts'));
  const [ready, setReady] = useState(false);
  useEffect(() => {
    Promise.all((faces || []).map((f) => new FontFace(f.family, `url(${staticFile(f.src)})`, { weight: String(f.weight) }).load()))
      .then((ls) => { ls.forEach((f) => document.fonts.add(f)); setReady(true); continueRender(handle); })
      .catch((e) => { throw new Error('font failed to load: ' + e); });
  }, [handle]);
  return ready;
};

/* Off-frame text check: after every rendered frame, any visible text whose box crosses the frame edge is logged as
   `MOTION_OFFFRAME {...}`; driver.mjs collects these lines in `motion build`, which reports them and `motion verify` fails. */
const EDGE_TOL = 4;   // viewBox px; covers the sketch look's 2.5 px offset copy
const visibleOpacity = (el: Element, root: Element) => {
  let o = 1;
  for (let e: Element | null = el; e && e !== root; e = e.parentElement) {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') return 0;
    o *= Number(cs.opacity || 1);
  }
  return o;
};
const useOffFrameCheck = (svg: React.RefObject<SVGSVGElement>, frame: number, t: number, W: number, H: number) => {
  useEffect(() => {
    const root = svg.current;
    if (!root) return;
    const R = root.getBoundingClientRect();
    if (!R.width || !R.height) return;
    const sx = W / R.width, sy = H / R.height;
    root.querySelectorAll('text').forEach((el) => {
      const text = (el.textContent || '').trim();
      if (!text || visibleOpacity(el, root) < 0.05) return;
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      const x0 = (r.left - R.left) * sx, x1 = (r.right - R.left) * sx, y0 = (r.top - R.top) * sy, y1 = (r.bottom - R.top) * sy;
      const seen = x1 > 0 && x0 < W && y1 > 0 && y0 < H;   // wholly outside = not on screen (slid out), not a cut
      if (seen && (x0 < -EDGE_TOL || y0 < -EDGE_TOL || x1 > W + EDGE_TOL || y1 > H + EDGE_TOL))
        console.log('MOTION_OFFFRAME ' + JSON.stringify({ t: Math.round(t * 100) / 100, text: text.slice(0, 60), x0: Math.round(x0), x1: Math.round(x1), y0: Math.round(y0), y1: Math.round(y1), W, H }));
    });
  }, [frame]);
};

export const Stage: React.FC<{ spec: Spec; Scene: React.FC }> = ({ spec, Scene }) => {
  const frame = useCurrentFrame(), { fps } = useVideoConfig(), t = frame / fps;
  const ready = useFonts(spec.fontFaces);
  const k = makeKit(spec, t, frame, fps), W = k.W, H = k.H, TH = spec.theme || {}, card = spec.card, lead = spec.lead || 0;
  const svgRef = useRef<SVGSVGElement>(null);
  useOffFrameCheck(svgRef, frame, t, W, H);
  if (!ready) return <AbsoluteFill style={{ backgroundColor: k.C.paper }} />;
  const XF = 0.35, cardOnly = card && t < lead - XF;
  const pt = spec.points && TH.points !== false && !(card && t < lead) ? (spec.points as any[]).find((p) => t >= p.t0 && t < p.t1) : null;
  const body = (
    <>
      {cardOnly ? null : <Scene />}
      {card && t < lead ? k.use('chapterCard', 0, lead, Object.assign({ exit: false }, card, (Scene as any).cardDraw ? { draw: (Scene as any).cardDraw } : {})) : null}
      {pt ? k.use('pointBanner', pt.t0, pt.t1, Object.assign({ exit: false }, pt)) : null}
    </>
  );
  return (
    <AbsoluteFill style={{ backgroundColor: k.C.paper }}>
      <SpecCtx.Provider value={{ spec, t, frame, fps }}>
        <svg ref={svgRef} viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
          <defs>{/* hatch fills: k.hatch('ink' | 'green' | 'red' | 'gold') */}
            <pattern id="hInk" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><path d="M0 0v14" stroke={k.C.ink} strokeWidth="3.4" /></pattern>
            <pattern id="hGreen" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><path d="M0 0v14" stroke={k.C.green} strokeWidth="3.6" /></pattern>
            <pattern id="hRed" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(-42)"><path d="M0 0v9" stroke={k.C.red} strokeWidth="3.6" /></pattern>
            <filter id="pencil" x="-15%" y="-15%" width="130%" height="130%">{/* region = the drawing's own box (+15%), so it works at any transform */}{/* k.pencil: wobbling edge + pencil grain */}
              <feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="2" seed="3" result="wob" />
              <feDisplacementMap in="SourceGraphic" in2="wob" scale="3.5" xChannelSelector="R" yChannelSelector="G" result="shape" />
              <feTurbulence type="fractalNoise" baseFrequency="0.55 0.07" numOctaves="2" seed="9" result="grain" />
              <feColorMatrix in="grain" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  2.2 0 0 0 -0.35" result="strokes" />
              <feComposite in="shape" in2="strokes" operator="in" result="tex" />
              <feComponentTransfer in="shape" result="base"><feFuncA type="linear" slope="0.7" /></feComponentTransfer>
              <feMerge><feMergeNode in="base" /><feMergeNode in="tex" /></feMerge>
            </filter>
            <pattern id="hGold" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><path d="M0 0v12" stroke={k.C.gold} strokeWidth="4" /></pattern>
          </defs>
          <rect x={0} y={0} width={W} height={H} fill={k.C.paper} />
          {TH.texture === 'sketch' ? (
            <>
              <defs dangerouslySetInnerHTML={{ __html: sketchDefs(W, H) }} />
              <g filter="url(#skInk)">{body}</g>
              <g filter="url(#skPencil)" opacity={0.55} style={{ mixBlendMode: 'multiply' }} transform="translate(-2.5 2)">{body}</g>
              <rect x={0} y={0} width={W} height={H} filter="url(#skGrain)" opacity={0.45} />
            </>
          ) : body}
          {TH.texture === 'parchment' ? <g dangerouslySetInnerHTML={{ __html: parchment(W, H) }} /> : null}
        </svg>
      </SpecCtx.Provider>
    </AbsoluteFill>
  );
};
