# Authoring a scene on Remotion (`scene.tsx`)

The only scene engine. A scene is a React/Remotion component that is **one pure function of time**:
```tsx
import React from 'react';
import { scene } from '@motion';
export default scene((t, k) => k.all([ /* …every element visible at time t… */ ]));
```
Same `t` → same frame, so Remotion renders any frame on its own and geometry can be *computed* (angles, lengths, rotations)
instead of faked. Every `k.*` drawing call **returns** an SVG element (or `null`): return one, an array through `k.all([...])`,
or JSX. Read [style.md](style.md) for palette and type, then once each: [example-cabin-rows.tsx](example-cabin-rows.tsx)
(Remotion tools: springs, self-drawing ink, watercolour art, a sum linked to the picture),
[example-shots.tsx](example-shots.tsx) (one shot per sentence from library components) and
[example-triangle-angles.tsx](example-triangle-angles.tsx) (exact geometry).

## Pick the look (once per film, in legend.md) and the tool (per shot)
The film draws its own pictures in code; no image is generated for it. The **look** is chosen once per film with the user
and written at the top of `<film>/legend.md` (`Look: macro`); every scene uses it. Looks shipped in the library:
- **macro** — nature-documentary realism in three.js: the subject against the glass front of a soil / water / tissue box,
  physical materials, back-lit leaf rims, soft shadows, warm out-of-focus background, glass streaks, white pill labels
  (`import { macro } from '@motion'`: `macro.lights`, `makeSoil(THREE, sc, box)`, `makeSeed`, `makePebble`, `makeBackdrop`,
  `mats.root/stem/hair/cot/leaf`, `addTube`+`setGeo` for anything that grows, `bladeGeo`, `lumpGeo`, `placeCamera`/`zoomPt`
  for a push-in with labels that follow, `glass`, `vignette`, `tag`). Best for living things, materials, real objects.
  **People's hands:** never model hands from tubes — use the real hand model: `k.three(id, …, { load: macro.loadHands,
  setup: (THREE, sc, cam, C, H) => { const R = macro.makeHand(THREE, H, 'right', { scale: 1800 }); … } })`, pose it with
  `macro.poseHand(THREE, R, { curl, spread, thumb })` (fingers point down in model space; `group.rotation.y = ∓π/2` shows the
  back of the right/left hand), skin from `macro.skinMaterial`; add a tapered forearm from the wrist in code.
  Full worked shot: [example-macro-germination.tsx](example-macro-germination.tsx).
- **sketch** — a clean hand-drawn sketchbook with Rough.js: ink outlines, hachure fills over soft colour washes, paper tags
  (`import { sketch } from '@motion'`: `sketch.R(key, sketch.gen.rectangle(..., { seed }))`, `once` for static drawings,
  `sides` for tubes, `leafShape/cotShape/seedHalf`). Best for diagrams, lists, explaining a step. Every rough shape gets a
  fixed `seed`; shapes that grow are drawn once in local coordinates and placed with a transform (no line flicker).
  Full worked shot: [example-sketch-germination.tsx](example-sketch-germination.tsx).
- **plain** — the kit's own flat SVG (`k.path/poly/circle/ink`, components) for maths, money, timelines and charts.
Do not use `k.pencil` (the old coloured-pencil grain was rejected for looking badly drawn); it stays only for old films.

Then per shot pick the simplest tool inside the look:
1. **Models first.** A growth or process with a real order is a model in code, shared by every scene and every look:
   `import { seedling } from '@motion'` — `seedling.sprout(t, { J, soilY, T0, T1, bend, tall })` gives a germination in
   botanical order (swell, coat splits, root first and down, hairs behind the tip, side roots, hooked shoot breaks the soil,
   straightens and greens, seed leaves open, first leaves; `bend(t)` bends the shoot toward a side light, `tall` grows it on).
   Draw what the model returns; never hand-animate an order the model already gets right. A new process (a cell dividing,
   blood flowing) gets its own model in `<film>/drawings.tsx` (or the library when it is reusable).
2. **Library components** (`k.use`, `k.obj`) for flows, bars, counters, timelines, rings — before writing your own.
3. **SVG on top** for labels, arrows, ticks and numbers in every look (crisp, never inside a 3D layer).
4. **`k.art` pictures** only when the film folder already holds art that the user supplied (film.json `"art_dirs"`).
Recurring objects are drawn ONCE in the film's `<film>/drawings.tsx` (written before the scenes, checked with one build +
probe); scenes import from `'../drawings'`. Any `.ts`/`.tsx` file in the film folder is part of every scene's build.
`k.three(id, x, y, w, h, { load?, setup, draw })`: `load(THREE)` (optional) returns a Promise of assets such as glTF models, and Remotion waits for it before the first frame; `setup(THREE, scene, camera, C, assets)` builds once, `draw(objs, t, camera)` poses
for second t and must be a pure function of t (frames render in any order, in separate tabs; dispose geometry you rebuild).

## Chapter card first
Every scene opens with the film's automatic chapter card (drawn by the engine, never by you): the narration's FIRST sentence
— or the script's `**Title:**` concept heading, word and sum — while the narrator says sentence 1; the card lasts until that
sentence ends plus a short hold, and the clock gives that moment as `k.spec.lead`. Sentence 1 is therefore NOT animated:
`motion points init` pre-skips it and you write no shot for it. The first `k.shot` is sentence 2, it starts under the fading
card (a crossfade) and every later shot continues that answer. Do not open with a shout that repeats the card's question.

## The one rule: show the mechanism moving
A beat is a *verb the viewer watches*, not a label appearing. Before drawing, write one line per beat: "what moves, by how
much, what does it prove?"
- Measuring → the ruler/arc/string visibly sweeps and the number counts up from the real geometry.
- Comparing → both things are laid against each other on one scale and the difference is the highlighted gap.
- Grouping and sharing (maths) → the things themselves move into equal groups; an outline closes round each group; what is
  left over goes into a visible LEFT OVER place (an empty one shows 0).
- Processes → the object travels the steps (rolls, unrolls, folds, tears, fills, flows).
- Cause → effect: apply the force, show the response, then show the fix.
Labels follow the motion by 0.2–0.4 s; they never replace it. Hold still only after a transition so the viewer can read.

## Remotion's own tools (use them — they are why the engine exists)
- **Calm settling:** `k.spring(at, seconds = 0.7)` — Remotion `spring()` from second `at`, critically damped (no bounce);
  multiply opacity/scale by it so things *settle into place* (seats, coins, dots arriving one by one with a small stagger).
- **Self-drawing ink:** `k.ink(d, p, {color, w, dash})` — Remotion `evolvePath` draws any path string from 0 to 1;
  `k.inkLine([[x1, y1], [x2, y2], …], seed)` gives a hand-drawn path string (tiny deterministic wobble). Use it for aisles,
  walls, group outlines, brackets, arrows. (`k.line/poly/path/circle/arc` with `{p}` also draw on.)
- **Linking a figure to what it counts:** `k.bump(t, at, len)` is a soft 0→1→0 pulse. When a sum appears, pulse the things
  each number counts at the moment that number appears (18 → every seat, 6 → one row, 3 → the rows in turn).
- **Camera moves:** wrap a group in `<g transform={`translate(…) scale(${k.lerp(1, 7, zoom)}) translate(…)`}>` with `zoom`
  from `k.p` — an establishing push-in (the whole aeroplane, then into its cabin) costs four lines.
- **Looks, models and 3D:** `macro`, `sketch`, `seedling` from `'@motion'` and `k.three(id, x, y, w, h, {setup, draw, fov})` (see "Pick the look").
- **Pictures (only user-supplied art):** `k.art('seat.png', cx, cy, w, h, {rot, o, s})` draws a cut-out (searched in the scene folder, the film
  folder, film.json `"art_dirs"` and the brand's images; `motion build` copies it into Remotion's public folder — file://
  paths do not work in Remotion). `k.asset(name)` gives the URL for your own `<image>`/`<Img>`.
- Anything from `remotion` and `@remotion/paths` may be imported (`interpolate`, `Easing`, `spring`, `evolvePath`,
  `getLength`, `interpolatePath` …). Never use React state, effects, timers or `Math.random()` (use `k.rand(seed)`): every
  frame is rendered in its own tab and must not depend on any other frame.

## Compose from components first
`motion components` lists the tested, reusable animations (options included); `motion components test NAME` renders a
frame sheet. Use them from `scene.tsx` — each takes a time window (seconds or a spoken phrase) and options:
```tsx
export default scene((t, k) => k.all([
  k.use('title', 0.2, 'Look around', { text: 'WHAT IS A SHAPE?' }),
  k.use('wheelRoll', 'Now try this', 'fifteen digits', { digits: 3.14 }),
  k.use('counter', 'forty trillion', null, { from: 0, to: 40, suffix: 'T', label: 'US DEBT' }),
]));
```
`k.use(name, start, end|null, {opts, at:[dx,dy], scale})`; `null` = until the scene ends; it fades out just after `end`.
Only write custom drawing for a beat no component covers; if a custom animation is likely to be reused, say so in your
report so it can be added to the library (`vendor/motion/remotion/components/`) with a test.

## Shared drawings: `k.obj`
Always use these instead of redrawing: `k.obj.bill(x,y,scale,{o,rot})`, `gold`, `barrel`, `institution`, `airliner`,
`chip`, `ship`, `bond(x,y,s,{text})`, `coin`, `press`, `stackBills(x,y,n,s)`, `vault`, `factory`, `car`, `house`, `person`,
`flag(x,y,'JP',color,scale)` (generic pennant, no real flags). Map: `k.obj.world(x,y,w,{only,fill})` and
`k.obj.ll(lon,lat,x,y,w)`. Showcase: `motion components test objects`.

## The kit `k` (all coordinates 1600×900, y down; rendered at 1920×1080)
- Time: `k.at('phrase', off)` seconds when the phrase is spoken — word-exact from the narration (unique phrase; throws if
  absent — mind that sentence 1 is the card: `k.at('factor of eighteen.')` with the full stop picks the later sentence).
  `k.p(t,a,b,ease='inout')` eased 0→1 (eases `linear in out inout slam back sine`; `slam` ≈ 4% overshoot — never in a calm
  brand). `k.pulse(t,a,b,edge)` 0→1→0 window. `k.spring`, `k.bump` (above). `k.between`, `k.clamp`, `k.lerp`, `k.lerpPt`,
  `k.rand(seed)`. `k.t`, `k.frame`, `k.fps`, `k.spec` (lead, dur, sentences, card).
- Draw (options `{color,w,fill,o,p,dash}`; `p` = draw-on 0–1): `k.line(x1,y1,x2,y2)`, `k.poly(pts,{close})`, `k.path(d)`,
  `k.circle(cx,cy,r)`, `k.arc(cx,cy,r,a0,a1)` (math degrees, counter-clockwise), `k.rect(x,y,w,h)`, `k.dot(x,y,r)`,
  `k.ink(d,p)`, `k.pencil([...])`, `k.three(…)`, `k.art(…)`, `k.raw(svgString)`. `import { THREE } from '@motion'` gives three.js.
- Geometry: `k.pt(cx,cy,r,deg)`, `k.angleOf(v,p)`, `const [arc, deg] = k.angleMark(v,a,b,r,opts)` (the element and the
  angle), `k.along(pts,u,closed)`, `k.dist`, `k.rad`, `k.deg`.
- Text: `k.text(s,x,y,{size,fill,anchor,face,w,o})`, `k.shout` (display face 120), `k.label` (body bold 38), `k.cap`
  (muted 26), `k.typed(str,p)`. `k.measure/fit/wrap` measure in the loaded brand font.
- **Second on-screen language** (film.json `"screen_lang": "de"`): every label is `k.bi('3 ROWS', '3 Reihen', x, y,
  {size})` — English, and under it the same words smaller and muted (allow `1.8 × size` of height); every `points.json`
  point gets a `"de"` line; every chapter card `| de: "…"`. Numbers and sums are written once, as that school writes them
  (German: `12 : 3 = 4`, `3 · 4 = 12`). The narration stays in English.
- Group: `k.g(children, {x,y,rot,s,pivot:[cx,cy],o})` — children are elements or an array (NOT a callback); rotation is
  clockwise degrees about `pivot`, then translate.
- Colours `k.C.{ink,paper,red,green,gold,muted,blue,sky,leaf}` (the brand theme re-colours them; never literal hex);
  hatch fills `k.hatch('green'|'ink'|'red'|'gold')`.

## Patterns
- Enter/exit: opacity `k.pulse(t,a,b,0.35)`, or settle in with `k.spring(a)`; leave up/down via `y`.
- Parametrised state: derive every moving quantity from `t` (`angle = 38 * k.p(t,a,b)`); a wobble is
  `A*sin(ω(t−a))*exp(−λ(t−a))`.
- Fly a piece to a computed target: compute the rotation `target−start` (`g` rot is clockwise, math angles counter-clockwise
  → pass `-Δ`), interpolate rot, x, y with the same eased progress.
- Counters/equations: compute the number from geometry and print `k.typed()` or `Math.round(v)` — never hard-code a figure
  the animation could compute. A sum can build token by token (`<tspan opacity={…}>`) as the narrator says each number.
- Palette ≤3 colours per frame; one shout per screen; ≤12 short text elements besides the banner; clear each screen as
  the next subject enters (never a blank frame).

## One shot per narrated sentence (hard rule)
The unit of animation is the **narrated sentence**: each gets its own shot that shows what it says, so the screen changes
with the narration and a viewer with the sound off can follow.
1. **Plan first.** `motion points init --scene N`, then for every sentence write in `points.json`: `point` (the sentence's
   **anchor**, ≤10 words, carrying its figures — the figure with what it measures, or its one relation, as a headline in its
   own words, never the narration with words removed) and `show` (what is drawn and moves: named actors, arrows with verbs,
   figures with what they measure; ≥8 words), or a `skip` reason for a pure transition (≤30%). `motion points check
   --scene N` must print `POINTS OK`.
2. **One `k.shot(s, (p, w) => …)` per sentence** (or `k.shot([a, b], …)` for two sentences forming one idea): it returns
   that sentence's picture and fades in and out by itself. `w.use('flow' | 'tiles' | 'bars' | 'ring' | 'counter' |
   'timeline' …, opts)` runs a library component across the shot. A scene whose objects PERSIST across sentences (seats that
   never move once placed) may instead draw one base picture from `t` and use `k.at` per sentence — as
   example-cabin-rows.tsx does — as long as every sentence still adds its own visible change.
3. **Rich but clean.** Per shot: ≥2 named things and the relation between them drawn and moving; every figure as `WHAT ·
   VALUE`; every object named (≤4 words); every arrow with a verb; a proportional visual for every quantity. **One signal per
   shot** with `legend.md`'s colour meanings. **Nothing decorative.** **Source caption**: a `[caption]` figure gets
   `k.cap('US TREASURY · 2025', x, y)` under it.
4. **Keep the drawing above y = 770** when the brand shows the point banner.
5. **Never empty, never frozen.** Every shot changes through its whole length. `motion build` renders the scene every
   0.5 s and warns `nothing moves for N s`; `motion verify` fails a 12 s freeze. Judge density yourself on the probe sheets
   (the engine no longer counts elements).
6. **The model so far, then the layer.** A recap sentence redraws the film's core model exactly as earlier scenes did; the
   next shot adds that scene's one new layer.
7. **The aha belongs to the viewer.** The motion reaches its result 0.2–0.4 s before the label names it.

## Workflow
1. Read the film's `legend.md` and `beats.md`; list each beat's mechanism in a comment block at the top of `scene.tsx`.
2. Write `points.json` first, then `scene.tsx` (only those two files). `motion build <dir> --scene N` bundles it with
   Remotion and renders every 0.5 s: a TypeScript/JSX or runtime error fails here with its message.
3. Check the motion, not just poses: `motion probe <dir> --scene N --range a,b,9` (nine frames across one beat) and
   `--at t1,t2,…`; Read `probes/sheet.png`. Look for overlap, clipping, off-centre layouts, labels colliding with shapes, a
   mechanism that jumps instead of moving. **Frame edges:** add `--at` times for the moment every counter reaches its final
   value, every `k.bump` peaks and every long `english · deutsch` label is fully shown, and check all four edges of each
   frame: no word, digit or drawing may touch or cross them (keep ≥ 40 px). Size text from its LONGEST state, not the
   first frame: estimate width ≈ 0.55 × size × characters (bold ≈ 0.6) × the largest bump scale, and check
   x + width ≤ 1560 for `anchor: 'start'`. Near the right edge anchor `'end'` at the panel's inner edge (or put the
   number under its row); a counter beside a panel goes inside that panel. Example of the failure: ch02 scene 3 put
   `about 250,000` at x = 1400, `anchor: 'start'`, size 30 × 1.12 — it runs to ≈ 1630 and is cut at 1600.
   `motion build` checks this itself: every 0.5 s frame, any visible text crossing the frame edge prints
   `FAIL text cut off by the frame edge at t=… "text" spans x …` and `motion verify` fails until it is fixed
   (only text that is partly on screen counts — a label wholly outside, e.g. slid out with the camera, is not a cut;
   drawings are not measured — check those on the probe sheet). `motion preview --scene N` opens the scene in Remotion Studio to scrub it.
4. Fix; at most 3 probe rounds. Delete `probes/`.
5. Report ≤3 lines: beats simplified, `[VERIFY]` figures, engine gaps you hit.
