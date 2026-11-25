# House style

Read this before writing any markup.

## The one-line rule

**The drawing is by hand. The type never is.** Objects are sketched line work; every word is cleanly set in Anton or Archivo. Breaking this in either direction collapses the style.

## Palette

| Token | Hex | Used for |
| --- | --- | --- |
| Paper cream | `#FFF4E0` | Every background. Never white. |
| Marker black | `#141210` | All outlines, all primary type. Never pure black. |
| Alarm red | `#D93A1E` | Pressure applied to someone: a gap, a sanction, a loss, a condition — the stakes. Never decoration, so it keeps its punch. |
| Accent green | `#0E6B45` | The subject's own positive quantity (money, growth, supply). |
| Gold | `#E3B008` | A scarce or historical asset. Retire it once the story says it is gone. |
| Muted | `#6E6558` | Source lines, secondary labels. |

**Real objects get real colour. Data stays hatched in the palette.** An airliner is white and blue; a bar chart is hatched green or ink. This keeps the things being counted visually separate from the counting.

Three colours maximum in any one frame, counting cream and black. Red and green never touch.

**Signals stay consistent for the whole film.** A colour, a slam entrance or a push-in says "this is the important bit"; each means one thing from the first scene to the last (red always pressure, green always the subject's own quantity, gold always the scarce asset), written once in the film's `legend.md` and used by every scene. One signal per shot, on the thing the sentence is about.

## Type

Anton and Archivo, from Google Fonts in the artifact and from npm when rendering.

| Role | Face | Size at 1600×900 | Use |
| --- | --- | --- | --- |
| The shout | Anton | 90–140px | The question, the answer, end cards. One or two words a line. **One per screen.** |
| The label | Archivo Bold 700 | 34–44px | Figures and facts. `letter-spacing: 2`. |
| The caption | Archivo Semibold 600 | 24–30px | Dates, sources, attributions. Muted. |

All caps for the shout. For 9:16, cap the shout at 90px and break to three lines.

## Drawing

1. **No straight lines, no true circles.** Every path wobbles slightly. Draw rectangles as paths with curved edges — never `<rect>`.
2. **Hatching, not flat fill, for data.** Diagonal pattern at 14px spacing, 38°, 3.4px stroke; red hatch denser at 9px and −42°. Objects use flat realistic colour instead.
3. **8–10px stroke**, `stroke-linecap="round"`, `stroke-linejoin="round"`.
4. **Outline in marker black**, whatever the fill. Red objects outline in red.
5. **If it disappears at 120px wide, cut it.** Everything must survive a thumbnail.
6. **Generic objects only.** No real logos, no real faces.

## Information on screen: complete enough to follow without sound

Someone watching with the sound off must be able to say what each chapter claims. Two layers do that, and both are required:
- **The point banner** (drawn by the film itself from `points.json`): one plain statement per narrated sentence, at the bottom, while it is spoken. Scene drawings keep above y = 770.
- **On-screen text is the anchor, never the transcript.** Reading and listening compete for the viewer: the narration explains, the screen shows. The banner is the number, keyword or relation to keep (`GAP · $901B`, `JAPAN LENDS TO THE US`), written in its own words, never the spoken sentence; labels are names and verbs, not clauses. The only word-for-word text is the chapter card, shown in silence before the narration starts.
- **Sources on screen**: a figure the script tags `[caption]` carries a muted source caption under it (`US TREASURY · 2025`, ≤ 4 words + year, the caption face), inside the drawing area; the strongest claim may show its document — a drawn, labelled report cover or chart (document frame). Every other source lives on the end card.
- **Labelled drawings**: every figure names *what it measures* (`US NATIONAL DEBT · $40T`, never a bare `$40T`); every actor, object, flag or node is labelled on first appearance (≤4 words: `JAPAN`, `US TREASURY BONDS`); every arrow or flow carries its verb (`LENDS`, `BUYS OIL`, `PAYS IN $`); every comparison shows both sides with their names.
- **Break the narration into shots**: one picture per narrated sentence (see author-remotion.md), so the screen changes as often as the narration does.
- **Show the mechanism, not a decoration**: what the sentence says happens must be what moves (money flowing from X to Y, a stack growing, a gap measured). If the drawing could illustrate any sentence, it illustrates none.
- **Never empty, never frozen**: a drawn subject is always present and something changes at least every 8 s (`motion build` warns, `motion verify` fails past 12 s).
- Budget: ≤12 short text elements besides the banner (names, verbs, figures), one shout per screen. Space goes to the drawing and its labels.

## Frame templates

- **Question frame** — shout centred, nothing else. Opens a scene.
- **Comparison frame** — two horizontal hatched bars, labels above left, measured bracket below for the difference.
- **Object frame** — one drawn object centred, label beneath. Answers and end cards.
- **Document frame** — a drawn report cover or chart, hatched, with the source's name and year as its label (`IMF COFER · 2025`). Says "this is real, go look"; once per film is enough.
- **Map frame** — flat outline, hatched highlight on the places in play, flows as drawn arrows.
- **Loop frame** — nodes in a ring, arrows between, one object travelling the loop.

## Layout grid at 1600×900

- Side margin 240px; content width 1120px.
- Bar rows at y=352 and y=560, height 86, label 22px above the bar.
- Bracket for a difference at y=672–696, its figure at y=748.
- The strip below y = 770 belongs to the point banner (when the brand shows it), so a source caption sits directly under its figure inside the drawing area (e.g. y ≈ 736 for an object centred at (800, 410)).
- Centred shout baseline at y=492; object centre at (800, 410).

## Reusing objects across scenes

Build each recurring object once and reuse it everywhere. Repetition is what makes an argument stick: an object that returns carries the meaning it earned the first time. Keep them in one place in the project and copy the group wholesale. The film's **core model** (its loop, flow or stack, named in the script's summary and in `legend.md`) is the main recurring drawing: it comes back in later chapters with one new layer each time and the same actor labels, so the viewer keeps extending one picture instead of learning a new one.

## Concept scenes

When the point of a scene is to *explain a mechanism*, the drawing is **exact, not sketchy**: straight lines are straight, circles are circles, angles are the real angles, because the viewer is meant to trust the geometry. Keep the palette, type, hatching and 8–10 px round-capped ink strokes; drop the wobble. Motion is continuous *during* a demonstration (rotating, rolling, unrolling, counting) and still only while the viewer reads the result. Smooth easing is right for demonstrations; slam/overshoot is for labels and objects arriving.
