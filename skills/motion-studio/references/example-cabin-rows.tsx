// Worked Remotion example (maths film, chapter "What is a factor?", scene 3). Narration: "Is six a factor of eighteen? On a Boeing 737-800, every row from row two has six seats. Seats A, B, C, the aisle, then D, E, F. Rows two, three and four hold eighteen seats. No seat is left over. So six is a factor of eighteen."
// Scene 3 — See it: rows of a Boeing 737-800 (a watercolour brand: watercolour cut-outs, calm springs, self-drawing ink).
// Real configuration (learner/facts.md): every row from row 2 has six seats, A B C | aisle | D E F; A and F are windows; nose at the top.
// 2 the whole 737 from above, then the camera pushes into its FRONT cabin (rows 2–4 are near the front); walls, aisle, FRONT arrow draw;
//   row 2 settles in seat by seat, counted 1..6; 1 ROW = 6 SEATS
// 3 the letters A B C, the aisle glows (AISLE / Gang), D E F; WINDOW / Fenster over A and F
// 4 a group outline closes round row 2 (6); rows 3 and 4 settle in with their outlines; running counts +6 -> 12, 18; 3 ROWS = 18 SEATS
// 5 the outlines turn green row by row; the LEFT OVER box stays empty and shows 0
// 6 the sum builds and is LINKED to the picture: 6 -> row 2 pulses, 18 -> every seat pulses, 3 -> the three rows pulse in turn
import React from 'react';
import { scene } from '@motion';

const AISLE = 800, SW = 76, SH = 125, PITCH = 86, GAP = 62;
const COLS = ['A', 'B', 'C', 'D', 'E', 'F'];
const seatX = (c: number) => (c < 3 ? AISLE - GAP - SW / 2 - (2 - c) * PITCH : AISLE + GAP + SW / 2 + (c - 3) * PITCH);
const ROWS = [2, 3, 4];
const rowY = (r: number) => 275 + (r - 2) * 167;
const WALL_L = seatX(0) - SW / 2 - 35, WALL_R = seatX(5) + SW / 2 + 35;
const OUT_X = seatX(0) - SW / 2 - 16, OUT_W = seatX(5) - seatX(0) + SW + 32;
const boxD = (x: number, y: number, w: number, h: number, r = 22) =>
  `M${x + r} ${y} H${x + w - r} Q${x + w} ${y} ${x + w} ${y + r} V${y + h - r} Q${x + w} ${y + h} ${x + w - r} ${y + h} H${x + r} Q${x} ${y + h} ${x} ${y + h - r} V${y + r} Q${x} ${y} ${x + r} ${y} Z`;

export default scene((t, k) => {
  const C = k.C, els: React.ReactNode[] = [];
  const every = k.at('every row from row two'), rowTwo = k.at('row two has'), six = k.at('six seats'), aisle = k.at('the aisle'), letters = k.at('Seats A');
  const rowsAt = k.at('Rows two'), r3 = k.at('three and four'), r4 = k.at('four hold'), eighteen = k.at('eighteen seats');
  const noSeat = k.at('No seat'), left = k.at('left over'), so = k.at('So six'), sixF = k.at('six is a factor'), factor = k.at('factor of eighteen.'), of18 = k.at('of eighteen.');
  const ROW_AT: Record<number, number> = { 2: rowTwo + 0.25, 3: r3, 4: r4 };
  const ease = (a: number, b: number) => k.p(t, a, b);

  // stations: part 3 of five
  const st = ease(k.spec.lead - 0.3, k.spec.lead + 0.2);
  els.push(k.g(<>{k.line(600, 52, 1000, 52, { color: C.muted, w: 3 })}{[0, 1, 2, 3, 4].map((i) => <circle cx={600 + i * 100} cy={52} r={i === 2 ? 12 : 8} fill={i === 2 ? C.gold : C.paper} stroke={i === 2 ? C.ink : C.muted} strokeWidth={3} />)}</>, { o: st }));

  // establishing: the whole Boeing 737-800, then the push-in into its front cabin
  const zoom = ease(every, every + 1.0), planeO = ease(k.at('On a Boeing') - 0.2, k.at('On a Boeing') + 0.5) * (1 - ease(every + 0.35, every + 1.0));
  if (planeO > 0) {
    els.push(<g opacity={planeO} transform={`translate(800 470) scale(${k.lerp(1, 7, zoom)}) translate(-800 -${k.lerp(470, 265, zoom)})`}>
      {k.art('plane737.png', 800, 470, 680, 680)}
      {k.g(k.bi('BOEING 737-800', 'Boeing 737-800', 290, 450, { size: 34 }), { o: ease(k.at('Boeing'), k.at('Boeing') + 0.5) * (1 - zoom * 3) })}
    </g>);
  }

  // the cabin: walls, aisle (glows on "the aisle"), FRONT arrow, ROW header
  const cab = ease(every + 0.5, every + 1.1), glow = k.bump(t, aisle, 1.2);
  els.push(k.g(<>
    {k.ink(k.inkLine([[WALL_L, 165], [WALL_L, 718]], 5), ease(every + 0.5, every + 1.3), { color: C.muted, w: 4 })}
    {k.ink(k.inkLine([[WALL_R, 165], [WALL_R, 718]], 6), ease(every + 0.5, every + 1.3), { color: C.muted, w: 4 })}
    {k.ink(k.inkLine([[AISLE, 165], [AISLE, 718]], 7), ease(every + 0.6, every + 1.5), { color: glow > 0.05 ? C.gold : C.ink, w: 5 + 3 * glow })}
    {k.g(<>{k.line(AISLE, 142, AISLE, 104, { w: 4 })}{k.poly([[AISLE - 12, 116], [AISLE, 102], [AISLE + 12, 116]], { w: 4, close: false })}{k.bi('FRONT', 'vorne', AISLE + 30, 124, { size: 24, anchor: 'start' })}</>, { o: ease(every + 1.0, every + 1.5) })}
    {k.g(k.bi('ROW', 'Reihe', WALL_L - 34, 190, { size: 22, anchor: 'end' }), { o: ease(ROW_AT[2], ROW_AT[2] + 0.5) })}
  </>, { o: cab }));

  // seats, row numbers and a group outline round each row of six
  const allPulse = k.bump(t, of18 - 0.1, 0.9);
  ROWS.forEach((r) => {
    const y = rowY(r), oa = r === 2 ? rowsAt + 0.2 : ROW_AT[r] + 0.25, outP = ease(oa, oa + 0.55);
    const green = ease(noSeat + 0.15 + (r - 2) * 0.22, noSeat + 0.5 + (r - 2) * 0.22);
    const rp = (r === 2 ? k.bump(t, sixF, 0.9) : 0) + k.bump(t, of18 + 0.35 + (r - 2) * 0.35, 0.6);
    els.push(k.ink(boxD(OUT_X, y - SH / 2 - 12, OUT_W, SH + 24), outP, { color: green > 0.5 ? C.green : C.gold, w: 4 + 4 * rp }));
    COLS.forEach((_, c) => {
      const s = k.spring(ROW_AT[r] + c * (r === 2 ? 0.12 : 0.045), 0.6);
      if (s > 0.001) els.push(k.art('seat.png', seatX(c), y, SW, SH, { rot: 180, o: s, s: 0.85 + 0.15 * s + 0.08 * allPulse }));
    });
    els.push(k.text(r, WALL_L - 34, y + 15, { size: 44, anchor: 'end', o: ease(ROW_AT[r], ROW_AT[r] + 0.4), face: 'body', w: 800 }));
  });

  // row 2 counted 1..6 above its seats, then the seat letters take their place
  COLS.forEach((col, c) => {
    const cnt = ease(ROW_AT[2] + c * 0.12 + 0.1, ROW_AT[2] + c * 0.12 + 0.4) * (1 - ease(letters - 0.2, letters + 0.1));
    const la = c < 3 ? k.at(['A', 'B', 'C'][c] + ',') : k.at(['D, E', 'E, F', 'F.'][c - 3]), lo = ease(la - 0.05, la + 0.3);
    els.push(k.text(c + 1, seatX(c), 200, { size: 28, fill: C.gold, o: cnt }));
    els.push(k.text(col, seatX(c), 202 - 8 * (1 - lo), { size: 34, o: lo }));
  });
  const win = ease(k.at('F.') + 0.2, k.at('F.') + 0.6);
  els.push(k.g(k.bi('WINDOW', 'Fenster', seatX(0), 152, { size: 19 }), { o: win }), k.g(k.bi('WINDOW', 'Fenster', seatX(5), 152, { size: 19 }), { o: win }));
  els.push(k.g(k.bi('AISLE', 'Gang', AISLE, 752, { size: 26 }), { o: ease(aisle, aisle + 0.4) * (1 - ease(rowsAt - 0.3, rowsAt)) }));

  // right: what one row is, then the running counts 6, 12, 18
  els.push(k.g(k.bi('1 ROW = 6 SEATS', '1 Reihe = 6 Sitze', WALL_R + 50, rowY(2) + 4, { size: 34, anchor: 'start' }), { o: ease(six, six + 0.5) * (1 - ease(rowsAt - 0.3, rowsAt)) }));
  ROWS.forEach((r, i) => {
    const at = r === 2 ? rowsAt + 0.2 : ROW_AT[r] + 0.2, o = ease(at, at + 0.4), g = ease(eighteen, eighteen + 0.4);
    els.push(k.g(<>{i > 0 ? k.text('+6', WALL_R + 50, rowY(r) + 13, { size: 25, w: 600, fill: C.muted, anchor: 'start' }) : null}
      {k.text(6 * (i + 1), WALL_R + 108, rowY(r) + 18, { size: 54, w: 800, anchor: 'start', fill: i === 2 && g > 0.5 ? C.green : C.gold })}</>, { o, y: 8 * (1 - o) }));
  });

  // left: the LEFT OVER box stays empty -> 0
  els.push(k.g(<>{k.bi('LEFT OVER', 'Rest', 240, 535, { size: 29 })}
    {k.ink(boxD(150, 575, 180, 142, 18), ease(noSeat, noSeat + 0.6), { color: C.muted, w: 4, dash: '12 10' })}
    {k.text(0, 240, 670, { size: 70, w: 800, fill: C.green, o: ease(left, left + 0.35) })}</>, { o: ease(noSeat - 0.1, noSeat + 0.3) }));

  // bottom: 3 rows = 18 seats, then the conclusion with the sum linked to the picture
  els.push(k.g(k.bi('3 ROWS = 18 SEATS', '3 Reihen = 18 Sitze', AISLE, 762, { size: 36 }), { o: ease(eighteen, eighteen + 0.4) * (1 - ease(so - 0.3, so)) }));
  els.push(k.g(k.bi('6 IS A FACTOR OF 18', '6 ist ein Teiler von 18', AISLE, 752, { size: 34, fill: C.green }), { o: ease(factor, factor + 0.4) }));
  els.push(<text x={AISLE} y={866} textAnchor="middle" fontFamily={k.FONT.body} fontWeight={800} fontSize={64} fill={C.ink}>
    <tspan opacity={ease(of18 - 0.2, of18 + 0.15)}>18 : </tspan><tspan opacity={ease(sixF - 0.05, sixF + 0.3)} fill={C.green}>6</tspan><tspan opacity={ease(of18 + 0.2, of18 + 0.55)}> = 3</tspan></text>);

  return k.all(els);
});
