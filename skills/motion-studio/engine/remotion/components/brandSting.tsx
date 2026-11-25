/** component: brandSting
 *  A channel's sting, version "banner" (5.0 s, in the brand's own theme): the brand banner fades up out of the paper and drifts slowly towards the plaque, "A FILM BY" settles above it, the round brand watermark stamps in beneath, and everything fades back to paper for the notice card.
 *  opts: banner (data: URI of images/banner) · seal (data: URI of images/watermark) · by 'A FILM BY'
 *  demo: {}
 */
import React from 'react';
import { component } from '@motion';

const cl = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));

component('brandSting', (c, k, o) => {
  const t = c.lt, E = k.E, C = k.C, W = k.W, H = k.H, p = (a: number, b: number, e = 'inout') => E[e](cl((t - a) / (b - a)));
  const els: React.ReactNode[] = [<rect x={0} y={0} width={W} height={H} fill={C.paper} />];
  const fin = p(0, 0.9, 'out'), drift = p(0, 5, 'sine'), s = 1 + 0.07 * drift, fout = p(4.35, 5.0, 'in');
  if (o.banner) els.push(<g opacity={fin.toFixed(3)}><g transform={`translate(${W / 2} ${H / 2}) scale(${s.toFixed(4)}) translate(${-W / 2} ${-H / 2})`}><image href={k.src(o.banner)} x={0} y={0} width={W} height={H} preserveAspectRatio="xMidYMid slice" /></g></g>);
  const eb = p(1.0, 1.7, 'out');
  if (eb > 0) els.push(k.text(o.by || 'A FILM BY', W / 2, 352 - 6 * (1 - eb), { size: 34, fill: C.ink, ls: 12, o: eb }));
  const es = E.slam(cl((t - 2.5) / 0.5));
  if (es > 0 && o.seal) { const sc = 2.4 - 1.4 * Math.min(1.04, es), rot = -9 * (1 - Math.min(1, es)); els.push(<g opacity={cl(es * 2).toFixed(3)} transform={`translate(${W / 2} 628) rotate(${rot.toFixed(2)}) scale(${sc.toFixed(3)})`}><image href={k.src(o.seal)} x={-85} y={-85} width={170} height={170} /></g>); }
  if (fout > 0) els.push(<rect x={0} y={0} width={W} height={H} fill={C.paper} opacity={fout.toFixed(3)} />);
  return k.all(els);
});
