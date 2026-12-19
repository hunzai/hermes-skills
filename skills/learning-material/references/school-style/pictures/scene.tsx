/* Picture grid for the school style: 15 pictures per scene on a 5 x 3 grid (cells 320 x 300 at 1600 x 900, so the
   1920 x 1080 still cuts into 384 x 360 cells). PAGE 0 shows pictures 0-14 of PICTURES, PAGE 1 shows 15-29, ...
   Copy this file to films/<film>/motion-studio/<scene>/scene.tsx (one scene per page, set PAGE) and put
   drawings.tsx in films/<film>/motion-studio/. */
import React from 'react';
import { scene } from '@motion';
import { PICTURES, sketchPicture } from '../drawings';
const PAGE = 0;
export default scene((t, k) => (
  <g>
    {PICTURES.slice(PAGE * 15, PAGE * 15 + 15).map((p, j) => {
      const i = PAGE * 15 + j, c = j % 5, r = Math.floor(j / 5), cx = 160 + 320 * c, cy = 150 + 300 * r;
      return <g key={p.name} transform={`translate(${cx - 140} ${cy - 140}) scale(1.4)`}>{sketchPicture(i)}</g>;
    })}
  </g>
));
