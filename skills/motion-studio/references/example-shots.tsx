// Worked example of the SHOT structure: one shot per narrated sentence, each a labelled, moving, information-rich diagram.
// Scene: "Who holds America's IOUs today" (6 sentences). points.json for it:
//   1 point "The loop is bigger than ever"                    show "4 named actors in a ring joined by verb-labelled arrows; dollars and bonds travel round it"
//   2 point "US national debt passed $40 trillion"            show "counter counts to $40T labelled US NATIONAL DEBT while a stack of bills grows beside it"
//   3 point "Foreigners hold about $9.3 trillion of that"     show "two named tiles, DEBT $40T and HELD BY FOREIGNERS $9.3T, and a bar showing the foreign slice of the whole"
//   4 point "Japan is still number one"                       show "three named bars JAPAN UK CHINA of US Treasuries held, Japan longest, with the unit and date as the title"
//   5 point "China holds about half its 2013 peak"            show "two named bars CHINA 2013 PEAK and CHINA NOW with the gap between them bracketed"
//   6 point "The dollar is still 57% of central-bank savings" show "ring fills to 56.7% labelled with what it measures, with a ghost tick at 71% for 1999"
// Every k.* drawing call RETURNS an element: return them (one, an array via k.all, or JSX).
import React from 'react';
import { scene } from '@motion';

export default scene((t, k) => k.all([
  // 1 — who is in the loop, and what travels between them (every actor named, every arrow has a verb)
  k.shot(1, (p, w) => w.use('flow', {
    title: 'THE DOLLAR LOOP',
    actors: [{ id: 'us', label: 'AMERICANS', obj: 'person' }, { id: 'ex', label: 'FOREIGN EXPORTERS', obj: 'factory' }, { id: 'cb', label: 'CENTRAL BANKS', obj: 'institution' }, { id: 'tr', label: 'US TREASURY', obj: 'vault' }],
    links: [{ from: 'us', to: 'ex', label: 'PAY IN DOLLARS', item: 'bill' }, { from: 'ex', to: 'cb', label: 'DEPOSIT DOLLARS', item: 'bill' },
            { from: 'cb', to: 'tr', label: 'BUY BONDS', item: 'bond', color: 'green' }, { from: 'tr', to: 'us', label: 'SPENDS IT', item: 'bill', color: 'green' }] })),
  // 2 — a figure always says what it measures; a growing stack gives the size something to look at
  k.shot(2, (p, w) => k.all([
    w.use('counter', { from: 0, to: 40, prefix: '$', suffix: 'T', label: 'US NATIONAL DEBT · AUGUST 2026', color: 'red', size: 200, y: 330 }),
    k.obj.stackBills(800, 690, Math.max(1, Math.round(14 * k.p(p, 0.05, 0.9))), 1.1),
  ])),
  // 3 — two named quantities side by side, then the slice drawn to scale
  k.shot(3, (p, w) => {
    const e = k.p(p, 0.45, 0.8), x0 = 250, W = 1100;
    return k.all([
      w.use('tiles', { title: 'AUGUST 2026', items: [{ label: 'US NATIONAL DEBT', value: 40, prefix: '$', suffix: 'T', obj: 'bond', color: 'red' }, { label: 'HELD BY FOREIGNERS', value: 9.3, prefix: '$', suffix: 'T', dec: 1, obj: 'vault', color: 'green' }] }),
      k.rect(x0, 665, W, 40, { w: 6 }), k.rect(x0, 665, W * (9.3 / 40) * e, 40, { fill: k.hatch('green'), w: 6 }),
      k.text('FOREIGN SHARE OF THE DEBT', x0 + W / 2, 735, { size: 32, o: e }),
    ]);
  }),
  // 4 — who holds the most (named bars, unit and date stated)
  k.shot(4, (p, w) => k.all([k.text('US TREASURIES HELD · $ BILLION · JUNE 2026', 800, 90, { size: 36, fill: k.C.muted }),
    w.use('bars', { items: [{ label: 'JAPAN', value: 1117, color: 'green' }, { label: 'UK', value: 940, color: 'ink' }, { label: 'CHINA', value: 633, color: 'gold' }], y: 400 })])),
  // 5 — the change, drawn as a gap between two named bars
  k.shot(5, (p, w) => k.all([k.text('CHINA · US TREASURIES · $ BILLION', 800, 90, { size: 36, fill: k.C.muted }),
    w.use('bars', { items: [{ label: 'CHINA · 2013 PEAK', value: 1270, color: 'ink' }, { label: 'CHINA · NOW', value: 633, color: 'red' }], gap: 'ABOUT HALF GONE', y: 400 })])),
  // 6 — the share, with the earlier value as a ghost; the same share as 10 coins' worth
  k.shot(6, (p, w) => {
    const els: React.ReactNode[] = [w.use('ring', { value: 56.7, ghost: 71, ghostLabel: '1999: 71%', label: 'OF CENTRAL-BANK FOREIGN-CURRENCY SAVINGS ARE IN DOLLARS', color: 'green', y: 300 })];
    for (let i = 0; i < 10; i++) {
      const f = Math.max(0, Math.min(1, 5.67 * k.p(p, 0.1, 0.7) - i));
      els.push(k.rect(380 + i * 84, 698, 64, 54, { w: 6 }));
      if (f > 0) els.push(k.rect(380 + i * 84, 698, 64 * f, 54, { fill: k.hatch('green'), w: 6 }));
    }
    return k.all(els);
  }),
]));
