/** component: title
 *  One big shout that slams in, holds, and leaves; optional small caption under it.
 *  opts: text (required) · size 130 · color 'ink'|'red'|'green'|… or a hex · y 450 · sub '' (caption line)
 *  demo: {"text":"WHAT CHANGED?","sub":"a small caption"}
 */
import React from 'react';
import { component } from '@motion';

component('title', (c, k, o) => {
  const e = c.p(0, 0.1, 'slam'), y = o.y || 450, col = o.color ? k.C[o.color] || o.color : k.C.ink;
  return k.g([
    k.shout(o.text, 800, y, { size: o.size || 130, fill: col }),
    o.sub ? k.cap(o.sub, 800, y + 80, { o: c.p(0.12, 0.2, 'out') }) : null,
  ], { y: (1 - e) * 60, s: 0.92 + 0.08 * e, o: e, pivot: [800, y] });
});
