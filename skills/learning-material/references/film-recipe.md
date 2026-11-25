# Film recipe for a course chapter

How a chapter becomes a narrated film with the `motion-studio` skill. Approved on a school biology course
(the "macro" look: nature-documentary 3D); `film-example/` holds that film's legend, scene brief, shared rig
and one scene, as working references.

## Where it lives

`learning/<course>/<chNN-slug>/films/<film>/motion-studio/`: create `films/` in the chapter folder, put the
film script there, then `motion new` / `motion init` find it. One place per chapter (text, exercises, films).

## Steps

1. **Script from "How it works".** One film chapter per numbered step of the chapter's "How it works"
   section, in the same order. Scene 1 opens very simply, on the core comparison ("This is a seed, and this
   is a pebble. What is the difference?"). Facts in the script come from the chapter's claims (G14).
   Show the script as text and wait for a yes before any voice is made (G6).
2. **Brand and look, once per course.** Ask which brand folder (motion-studio G2) and which look (G4);
   record both in the course's `COURSE.md` so every later chapter uses the same ones without asking again.
3. **legend.md** (first line `Look: macro`): the one core model with fixed positions (e.g. one glass-fronted
   pot of wet soil, seed LEFT, pebble RIGHT, always), the one continuous state change across the whole film
   (seed → swelling → seedling → bent to light → leafy plant → flower with seeds → leaf cells), checklists
   whose boxes tick one per chapter, and every on-screen label in both languages exactly as the course's
   word list writes them. See `film-example/legend.md`.
4. **drawings.tsx — the shared rig, before any scene.** Every recurring object as a function with state
   options (`rig`, `pose(state(t))`, `lists`, `tag`, `cardArt(name)`); check it with one build + probe.
   Scene subagents import it and never redraw those objects. See `film-example/drawings.tsx`.
5. **SCENE-BRIEF.md** — what every scene subagent reads, in order (legend, rig, skill docs, its beats).
   See `film-example/SCENE-BRIEF.md`. Then the motion-studio Procedure from step 5 (voice) on.

## Rules that held for the approved films

- Every term on screen as `course language · school language` with the school's exact terms.
- Labels as white pills (`macro.tag`), checklists as frosted glass; motion realism from a model with a real
  botanical order (`seedling`), not from the drawing style.
- No generated images in films: drawn parts can move (a root grows, a stem bends), a pasted picture cannot.
- Learner-specific protections (for example: never red, because red reads as "wrong") are written in the
  course's `COURSE.md` and repeated in every legend.
