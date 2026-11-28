# Silent films (no voice, no ElevenLabs)

A silent film is a normal film whose timing comes from the script instead of a recorded voice. Use it when
the user wants an animation without narration, wants to avoid the paid voice, or will add their own voice or
music later in an editor.

## Make one

```bash
bash ${HERMES_SKILL_DIR}/scripts/setup.sh          # no --with-voice: no Python packages, no key
M=${HERMES_SKILL_DIR}/scripts/motion
$M init script.md --brand NAME --silent            # writes "silent": true into film.json
```

Then the usual steps, minus the voice: legend + `drawings.tsx` (G4, G6), one subagent per scene with
`points.json` (G7) and `scene.tsx`, then `$M build`, `$M render --jobs 3`, `$M assemble`, `$M verify --fix`.
There is no `voice`, `narrate` or `translate` step; those commands refuse on a silent film.

## What the script text is for

The `**Narration:**` text of each chapter is not spoken. It does three jobs:

1. **Pace.** The estimate is its word count at `timing.wpm` (default 145; set it in `film.json` before `build`,
   e.g. 120 for a slower film). A chapter lasts the larger of its script slot (`(30s)` in the heading) and
   the estimated reading time, rounded up to 5 s, plus the closing pause.
2. **Storyboard.** Every sentence still needs a point and a shot (`$M points check` → `POINTS OK`).
3. **Meaning.** With no voice, the sentence must be understandable from the screen. Write each point as what
   a viewer reads or sees: a label, a caption, a number with what it measures, an arrow with its verb.

Write the sentences as you would for a voice (one idea each, short): the explain-back test (G11) reads
cards and points only, so it checks a silent film exactly as it checks a narrated one.

## What `verify` checks differently

Same checks as a narrated film (scene lengths, points, thin shots, frame edges, frozen stretches, no audio
track in `film.mp4`, `film-full.mp4` = sting + film + end card, `final/` is current), with these changes:

- scene lengths are compared to the script pacing instead of `narration.json`;
- no `narration.mp3`, `narration-full.mp3` or `film-with-audio.mp4` is expected, and `verify` **fails** if a
  narration file or a voice is present in a silent film;
- the finished file is `final/<name>.mp4` (the film with the brand sting and end card). The sting carries its
  own sound; the film itself has none.

## Adding a voice later

Do not edit `film.json` to remove `"silent"`: lengths would change and the checks would be wrong. Start a new
film from the same script with `$M init script.md --brand NAME` (no `--silent`), run `setup.sh --with-voice`,
and follow the narrated procedure; the scene files can be copied over and rebuilt.
