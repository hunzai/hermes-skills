# Scene brief — ch01 "What makes something alive?" in the macro look (every scene agent reads this)

Film: <absolute path of the film's motion-studio folder>

Read in this order:
1. `legend.md` (look, core model, ticks per scene, exact English · German labels, NEVER red).
2. `drawings.tsx` — the shared rig. It is the ONLY place the soil box, seed, pebble, plant (seedling → bent → tall → bud →
   sunflower → seeds), lists and card pictures are drawn. Use it: `k.three('rig', 0, 0, 1600, 900, { setup: (T, sc) => rig(T, sc),
   draw: (o, t, cam) => pose(o, state(t), t, cam) })`, `lists(k, ticks, opts)`, `anchor(name, state, t)` / `toStage` for label
   leaders, `tag` for labels, `leafCells` for the microscope view, `cardArt(name)` for the chapter card
   (names: seed-and-pebble, swelling-seed, seedling, bent-seedling, leafy-plant, sunflower, all-six, leaf-cells).  Do NOT edit drawings.tsx (shared by 8 agents running in parallel); if it
   lacks something essential, build it locally in your scene and report it.
3. Skill docs (absolute paths under the motion-studio skill): references/author-remotion.md,
   example-macro-germination.tsx, example-shots.tsx; library engine/remotion/lib/looks/macro.tsx, lib/models/seedling.ts, lib/kit.tsx.
4. Your scene folder: beats.md (approved storyboard — do not skip, merge or invent beats), spec.json, points.json.

Write `<scene>/scene.tsx`: `export default scene((t, k) => …, { card: cardArt('…') })`, ONE `k.shot` (or a clearly timed
section via `k.at('phrase')`) per narrated sentence from sentence 2 (sentence 1 is the spoken chapter card). The 3D rig is
the picture; every narrated idea is shown as something MOVING in it (water drops entering and the seed swelling, gold food
particles flowing, the shoot turning to the light, CO2 / water / O2 particles in and out of the leaf, seeds filling the disc…),
plus white `tag` labels and arrows in SVG on top. Signal colours only via `k.C.*` (green tick/glow, gold food/light, blue water/
oxygen); natural materials keep their own colours. Never red. Labels `english · deutsch` exactly as in the legend.
Keep the drawing above y = 770 (the points banner sits below). Camera moves are welcome (push-in on the detail the sentence
is about, pull back for the whole), labels must follow their anchors. Continuity: your scene starts in the plant state the
previous scene ended in (legend + beats), with the earlier ticks already shown.
`points.json` was written for the old pot film: update any `show` text that no longer matches; `motion points check --scene N`
must print POINTS OK.

Build + look: `motion build <film> --scene N` (renders every 0.5 s: errors, thin or frozen stretches), then
`motion probe <film> --scene N --range a,b,12` and `--at …`, LOOK at `<scene>/probes/sheet.png` and full-size stills; fix
overlaps, clipping, unreadable text, jumps, anything that looks cheap. 3–5 probe rounds. Do NOT render (`motion render`) —
the lead renders all scenes together. Do not edit the skill, drawings.tsx, legend.md or other scenes.
Report ≤5 lines: beats simplified, anything missing from drawings.tsx you had to build, problems, best still path.
