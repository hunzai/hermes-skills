---
name: motion-studio
description: >
  Question to finished explainer film or animation, with or without a voice.
  Researches a question into a fact-checked script of question-led chapters,
  then renders a motion-graphic film drawn in code (macro: nature-documentary
  3D in three.js; sketch: hand-drawn Rough.js; plain: flat SVG), one labelled
  moving shot per script sentence, the channel's brand sting and a sources end
  card, checked end to end by `motion verify`. SILENT by choice (no voice, no
  key, no account: the script sets the pace) or NARRATED (one optional
  ElevenLabs narration with word-exact timing). Use when asked to "make a
  film / explainer / animation", "a silent animation", "write a script
  about…", "animate this chapter", or to turn a course chapter into a film.
version: 1.1.0
author: hunzai
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [Video, Animation, Explainer, Education, Remotion, Silent, Narration]
    related_skills: [web-research, learning-material]
    requires_toolsets: [terminal, web]
    config:
      - key: motion_studio.brand_dir
        description: "Folder that holds your brand folders (each films/brand/<name>/ as in references/brand.md). Leave empty when films live in a project with films/brand/."
        default: ""
        prompt: "Brand folder root (optional)"
  house:
    risk: spend
    gates: [G1, G2, G3, G4, G5, G6, G7, G8, G9, G10, G11, G12, G13, G14]
    migrated_from: [motion-studio/script, motion-studio/film, motion-studio/engine]
required_environment_variables:
  - name: ELEVENLABS_API_KEY
    prompt: "ElevenLabs API key (only for narrated films — leave empty for silent ones)"
    help: "Create one at https://elevenlabs.io/app/settings/api-keys (text-to-speech permission). Narration is billed per character. Silent films never use it."
    required_for: "narrated films only; scripts, silent films and every render work without it"
    optional: true
---

# motion-studio: question → script → film (silent or narrated)

The `motion` CLI does everything deterministic (parsing, timing, rendering, joining, checking, and the optional
narration); you research, write and author the scenes. Pictures are drawn in code; no images are generated.
**Voice is optional.** A *silent* film needs no ElevenLabs, no key and no Python packages: its script text is
only the pacing and the storyboard (words at 145 wpm by default), and every sentence still gets a shot. A
*narrated* film adds one ElevenLabs narration whose timing replaces that estimate. Decide once, at step 0.

## When to Use

- "Write a script about X", "explain why/how X as a short film" → Script procedure (`references/script.md`).
- "Make the film from this script", "animate chapter N" → Film procedure (`references/film.md`).
- "A silent animation / explainer without voice", "just the animation" → the same procedures with `--silent`
  (`references/silent.md`).
- A course chapter that should become a film: `learning-material` decides when; this skill makes it.

## Quick Reference

```bash
M=${HERMES_SKILL_DIR}/scripts/motion          # the CLI (absolute path: give it to every subagent)
bash ${HERMES_SKILL_DIR}/scripts/setup.sh     # once: tools, Remotion engine + headless Chrome (silent films)
bash ${HERMES_SKILL_DIR}/scripts/setup.sh --with-voice   # also the ElevenLabs SDK (only for narrated films)
$M --help
$M new <slug>                     # films/<slug>/motion-studio/ for a new script
$M check <script.md>              # script format, chapter lengths, cadence
$M brand --list | $M brand        # brand folders; the one this film uses (fails on a broken folder)
$M init <script.md> --brand NAME [--silent]   # chapter folders, film.json, sources.json (--silent: no narration ever)
$M points init|check --scene N    # one point + show per narrated sentence
$M build [--scene N] | $M probe --scene N --range a,b,9
$M narrate --dry | $M narrate     # narrated films only: characters billed first, then one narration
$M render --jobs 3 | $M assemble | $M verify --fix
```

When the skill config `motion_studio.brand_dir` is set, run motion commands as `MOTION_BRAND_DIR=<that value> $M …`.

| Read | When |
|---|---|
| `references/script.md`, `references/story-craft.md`, `references/script-format.md` | writing or revising a script |
| `references/film.md` | making the film (every step, timing contract, end card) |
| `references/author-remotion.md`, `references/style.md`, `references/example-*.tsx` | authoring scenes (give subagents these absolute paths) |
| `references/silent.md` | a film with no voice: what changes and what the script text is for |
| `references/brand.md` | brand folder structure; making a new brand |

## Procedure

0. **Mode** — ask once: *silent* or *narrated* (G14). Silent: `init --silent`, skip steps 5 and 7. Narrated:
   `setup.sh --with-voice` and the key. Never decide by skipping `narrate` later; the mode is in `film.json`.
1. **Setup** — run `setup.sh` (`--with-voice` for narrated films); stop on any missing tool (G1).
2. **Script** — follow `references/script.md`: frame the question, research with `web_search`/`web_extract`
   (primary sources, two per on-screen figure), question ladder and so/but/therefore chain, write the script,
   `$M check` clean, honesty check with every source re-opened (G3). New topic: `$M new <slug>` and save as
   `script.md` there; a revision edits the same file.
3. **Brand** — `$M brand --list`, ask which brand folder (G2), `$M init <script.md> --brand <name>`,
   `$M brand` must print `structure OK`. Read the brand's `style.md`.
4. **Legend, look, shared drawings** — write `legend.md` (first line `Look: macro|sketch|plain`, ask once if
   unknown: G4), then `drawings.tsx` with every recurring object, checked with one `$M build --scene 1` +
   `$M probe` before any scene is authored (G6).
5. **Voice** (narrated only) — first film or the user dislikes the pace: sample voices, ask, `$M voice use <id> --preset clear` (G5).
6. **Scenes** — one subagent per scene (delegation toolset, at most 6 at once), each briefed as in
   `references/film.md` §3 with absolute paths; each writes `points.json` (`POINTS OK`, G7) then `scene.tsx`,
   builds and probes until no frame-edge or frozen-shot failures (G9).
7. **Narrate** (narrated only) — `$M narrate --dry`, show the character count, wait for a yes (G8), then `$M narrate`.
8. **Build, render, assemble, verify** — `$M build`, `$M render --jobs 3`, `$M assemble`, `$M verify --fix`
   → `VERIFIED` (G10). Then the explain-back test with a fresh subagent (G11).
9. **Report** — narrated: `final/<slug>-with-audio.mp4` first; silent: `final/<slug>.mp4` first. Then `timeline.md`,
   per-scene durations, characters narrated (narrated only), `[VERIFY]` figures, simplified beats, and what you
   could not check (narrated: you cannot hear the audio; silent: the pace is an estimate, say so).

## Gates

- **G1 setup** — `ffmpeg`, `ffprobe`, `node`, `npm`, the Remotion engine and its browser must be in place; any failure stops with the exact error. No fallbacks.
- **G2 brand folder** — every film asks which brand folder; never assume one or reuse the last film's. A broken folder stops with every problem listed. No brand → the film sets `"intro": false`.
- **G3 script truth** — research before writing; every figure tagged `[solid|estimate|disputed]` with source and date; `[VERIFY]` items are reported, never smoothed; `$M check` has no errors; every source URL re-opened before handing over.
- **G4 the look** — asked once per film or course (macro, sketch, plain); never the old pencil look by default.
- **G5 voice** (narrated films) — the user picks the narrator from samples (aim 140–155 wpm); never `tuned-spoken` for explainers.
- **G6 shared drawings first** — `legend.md` and `drawings.tsx` exist and one build + probe passed before any scene subagent starts.
- **G7 points** — every scene's `$M points check` prints `POINTS OK`; a point is the sentence's anchor, never its transcript.
- **G8 narration spend** (narrated films) — `$M narrate --dry` first; show the characters to be billed and wait for a yes. A 401/403 stops before anything is generated.
- **G9 frame** — no text cut by the frame edge, nothing frozen over 12 s; `$M build` failures are fixed, not ignored.
- **G10 verified** — `$M verify --fix` prints `VERIFIED` before the film is called done; narrated: `final/<slug>-with-audio.mp4` exists; silent: `final/<slug>.mp4` exists and there is no narration file.
- **G11 explain-back** — a fresh subagent given only cards and points explains each chapter back; a chapter it cannot explain is fixed.
- **G12 tools, not one-offs** — timing, narration, rendering, joining and checks only through `motion` subcommands; a missing operation is reported, not improvised.
- **G13 nothing overwritten** — an existing film name becomes `-v2`, `-v3`; a different finished file becomes `<slug>-v2.mp4`.
- **G14 mode chosen once** — ask silent or narrated before `init`; a silent film is made with `init --silent` (then `narrate`, `voice` and `translate` refuse, and `verify` fails if narration or a voice is present); a film is never "silenced" by skipping `narrate`, and a voiced film is never passed off as silent. Silent films must read from the screen alone: every point is shown as on-screen text or a labelled action.

## Pitfalls

- `k.at('…')` finds the first occurrence; sentence 1 is the card, so add punctuation to disambiguate.
- Remotion's Chrome refuses `file://`: art and fonts reach scenes only through `k.art` and the brand theme (rbuild copies them).
- Changing a scene's narration after `narrate` makes `build` refuse it: re-narrate (unchanged chapters are cached, not re-billed).
- Silent films have no voice to carry the meaning: each sentence's point must be visible (label, caption, arrow with its verb). The explain-back test (G11) is the check.
- The estimate sets the length: change `timing.wpm` in `film.json` (e.g. 120 for a slower read) before `build`, not after.
- Scene code uses `k.C.*` colours and `k.shout/label/cap/text`, never literal hex or fonts, or the brand theme cannot apply.
- No real logos or faces on screen; every figure on screen comes from the script.

## Verification

- `$M verify` → `VERIFIED` (timing, points, density, silent `film.mp4`, `film-full.mp4` = sting + film + end card; narrated films also: audible narration in every chapter).
- Narrated: `final/<slug>.mp4`, `<slug>.mp3` and `<slug>-with-audio.mp4` exist. Silent: `final/<slug>.mp4` exists and no `.mp3`.
- Open `probes/sheet.png` of two scenes and look. Narrated: say plainly that you could not listen to the narration.
