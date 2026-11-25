// Scene 4 — why triangles stay stiff, and why a triangle's angles add up to 180°. Frame-pure: geometry is computed from t.
import React from 'react';
import { scene } from '@motion';
import type { Pt } from '@motion';

export default scene((t, k) => {
  const { C } = k, P = k.p, out: React.ReactNode[] = [];
  const tStraws = k.at('Try it with straws'), tPush = k.at('push on it'), tWob = k.at('It wobbles'), tBrace = k.at('add one straw'),
        tStiff = k.at('stays stiff'), tTear = k.at('Tear off'), tLine = k.at('line them up'), tStraight = k.at('They make a straight line'), t180 = k.at('one hundred eighty');
  const tP1End = tTear - 0.7;

  // ---- opening question
  if (t < tStraws) out.push(k.g(k.shout('WHY TRIANGLES?', 800, 480, { size: 130 }), { y: -80 * (1 - k.pulse(t, 0, tStraws - 0.2, 0.4)), o: k.pulse(t, 0.2, tStraws - 0.2, 0.4) }));

  // ---- phase 1: a straw square vs a braced square
  if (t >= tStraws - 0.2 && t < tP1End + 0.6) {
    const L = 320, B: Pt = [640, 650], fade = 1 - P(t, tP1End, tP1End + 0.5, 'in');
    // shear angle: pushed to ~38°, wobbles, springs back on the brace, then resists a push
    let th = 38 * P(t, tPush + 0.3, tWob + 0.7, 'inout');
    th += 5 * Math.sin((t - tWob) * 10) * Math.exp(-(t - tWob) * 1.6) * (t > tWob ? 1 : 0);
    th *= 1 - P(t, tBrace - 0.9, tBrace - 0.1, 'inout');
    const braced = t > tBrace + 0.9;
    if (braced) th = 1.4 * Math.sin((t - (tStiff - 1.2)) * 22) * Math.exp(-(t - (tStiff - 1.2)) * 3) * (t > tStiff - 1.2 ? 1 : 0);   // tries to move, can't
    const dx = L * Math.sin(k.rad(th)), dy = L * Math.cos(k.rad(th));
    const BL = B, BR: Pt = [B[0] + L, B[1]], TR: Pt = [BR[0] + dx, B[1] - dy], TL: Pt = [B[0] + dx, B[1] - dy];
    const g: React.ReactNode[] = [];
    if (braced || t > tBrace + 0.7) g.push(k.poly([BL, BR, TR], { fill: k.hatch('green'), w: 0, o: 0.55 * P(t, tStiff, tStiff + 0.6, 'out') }));
    // straws: each slides in from outside, staggered (ink wide, colour narrow = a straw)
    const edges: [Pt, Pt, Pt][] = [[BL, BR, [0, 120]], [BR, TR, [120, 0]], [TL, TR, [0, -120]], [BL, TL, [-120, 0]]];
    edges.forEach((e, i) => {
      const u = P(t, tStraws + i * 0.18, tStraws + 0.55 + i * 0.18, 'slam'), off = [e[2][0] * (1 - u), e[2][1] * (1 - u)];
      g.push(k.line(e[0][0] + off[0], e[0][1] + off[1], e[1][0] + off[0], e[1][1] + off[1], { color: C.ink, w: 30, o: u > 0 ? 1 : 0 }));
      g.push(k.line(e[0][0] + off[0], e[0][1] + off[1], e[1][0] + off[0], e[1][1] + off[1], { color: C.gold, w: 18, o: u > 0 ? 1 : 0 }));
    });
    const dp = P(t, tBrace + 0.1, tBrace + 0.9, 'inout');
    if (dp > 0) g.push(k.line(BL[0], BL[1], TR[0], TR[1], { color: C.ink, w: 30, p: dp }), k.line(BL[0], BL[1], TR[0], TR[1], { color: C.gold, w: 18, p: dp }));
    [BL, BR, TR, TL].forEach((j) => g.push(k.dot(j[0], j[1], 15, { fill: C.ink }), k.dot(j[0], j[1], 7, { fill: C.paper })));
    out.push(k.g(g, { o: fade * (t < tStraws ? 0 : 1) }));
    // push arrow (red = pressure) from the left toward the top-left joint
    const pushing = (t > tPush && t < tWob + 0.6) || (t > tStiff - 1.3 && t < tStiff + 0.5);
    if (pushing && fade > 0) {
      const a = 0.5 + 0.5 * Math.sin(t * 14), tip = [TL[0] - 26, TL[1]];
      out.push(k.line(tip[0] - 150 + 24 * a, tip[1], tip[0], tip[1], { color: C.red, w: 14 }), k.line(tip[0] - 26, tip[1] - 22, tip[0], tip[1], { color: C.red, w: 14 }), k.line(tip[0] - 26, tip[1] + 22, tip[0], tip[1], { color: C.red, w: 14 }));
    }
    if (t > tWob && t < tBrace - 0.3) out.push(k.text('WOBBLES!', 1290, 380, { size: 56, fill: C.red, o: fade }));
    if (t > tStiff && fade > 0) out.push(k.text('STIFF', 1290, 380, { size: 64, fill: C.green, o: fade * P(t, tStiff, tStiff + 0.3, 'out') }));
    if (t > tBrace + 0.8 && t < tStiff) out.push(k.text('+ ONE STRAW', 1290, 380, { size: 44, fill: C.ink, o: fade }));
  }

  // ---- phase 2: tear off the corners and line them up (computed rotations)
  if (t >= tTear - 0.6) {
    const A: Pt = [520, 590], Bv: Pt = [1080, 590];                  // angles 70° at A, 50° at B, 60° at the apex
    const side = (560 * Math.sin(k.rad(50))) / Math.sin(k.rad(60)), Ap = k.pt(A[0], A[1], side, 70);
    const V: Pt[] = [A, Bv, Ap], col = [C.red, C.green, C.gold];
    const wedge = (v: Pt, p: Pt, q: Pt) => { const da = k.angleOf(v, p), db = k.angleOf(v, q); const s = (((db - da) % 360) + 360) % 360; return s <= 180 ? { a0: da, span: s } : { a0: db, span: 360 - s }; };
    const W = [wedge(A, Bv, Ap), wedge(Bv, Ap, A), wedge(Ap, A, Bv)];
    const R = 125, target = [800, 840];
    const order = [0, 2, 1], start: Record<number, number> = {};      // pieces end side by side: 70°, 60°, 50°
    let acc = 0; order.forEach((i) => { start[i] = acc; acc += W[i].span; });
    const triP = P(t, tTear - 0.5, tTear + 0.7, 'inout');
    const sector = (v: Pt, w: { a0: number; span: number }, r: number) => { const s = k.pt(v[0], v[1], r, w.a0), e = k.pt(v[0], v[1], r, w.a0 + w.span); return `M${v[0]} ${v[1]}L${s[0]} ${s[1]}A${r} ${r} 0 0 0 ${e[0]} ${e[1]}Z`; };
    out.push(k.poly(V, { p: triP, w: 8, color: C.ink }), k.poly(V, { fill: k.hatch('ink'), w: 0, o: 0.18 * P(t, tTear - 0.1, tTear + 0.6, 'out') }));
    const tear = P(t, tTear + 0.4, tTear + 1.1, 'out'), fly = P(t, tLine, tLine + 2.2, 'inout');
    V.forEach((v, i) => {
      const w = W[i], mid = w.a0 + w.span / 2, pop = k.pt(0, 0, 38 * tear, mid), dest = [target[0] - v[0], target[1] - v[1]], rotM = start[i] - w.a0;
      if (t > tTear - 0.1) {
        out.push(k.g(k.path(sector(v, w, R), { fill: col[i], color: C.ink, w: 5, o: 0.92 }), { x: pop[0] * (1 - fly) + dest[0] * fly, y: pop[1] * (1 - fly) + dest[1] * fly, rot: -rotM * fly, s: 1 + 0.2 * fly, pivot: v }));
        const lp = k.pt(v[0], v[1], R + 52, mid);                     // the angle value, near its corner until the pieces fly
        out.push(k.text(Math.round(w.span) + '°', lp[0], lp[1] + 14, { size: 34, fill: col[i] === C.gold ? C.ink : col[i], o: (1 - fly) * tear }));
      }
    });
    // the straight line they land on, a 180° protractor sweep, the equation
    out.push(k.line(target[0] - 260, target[1], target[0] + 260, target[1], { p: P(t, tLine - 0.2, tLine + 0.7, 'out'), w: 6, color: C.ink }));
    if (t > tStraight) out.push(k.dot(target[0], target[1], 9, { fill: C.ink }));
    const sw = P(t, tStraight + 0.2, tStraight + 1.6, 'inout');
    if (sw > 0) out.push(k.arc(target[0], target[1], R * 1.2 + 34, 0, 180, { p: sw, w: 6, color: C.ink }));
    if (t > t180 - 0.2) {
      out.push(k.text(k.typed('70° + 60° + 50° = 180°', P(t, t180 - 0.2, t180 + 1.3, 'linear')), 1290, 300, { size: 50, fill: C.ink }));
      out.push(k.shout('180°', 1290, 470, { size: 150, fill: C.green, o: P(t, t180 + 1.0, t180 + 1.5, 'out') }));
    }
  }
  return k.all(out);
});
