# learning-material — migration parity

Sources: project skill `learning/learning-material` (SKILL.md, `references/practice-sheet.md`,
`references/print-pack.md`, `references/practice-sheet/template.tex`), the research-gate and QA parts of
plugin `content-studio` 0.2.1, and the composite skill `media/illustration-pipeline`.

| Gate | Source rule | Where it lives now | Enforced by |
|---|---|---|---|
| G1 | "Ask (one question at a time)" | Procedure 1 | instruction |
| G2 | "The user has to accept the report before the book is planned" | Procedure 2 | instruction |
| G3 | "Show [syllabus] and wait for a yes" | Procedure 3 | instruction |
| G4 | "Set up tracking (new course only, before the first pack)" | Procedure 4, `references/tracking.md` | instruction |
| G5 | "Never mark something approved yourself" | Gates, `references/tracking.md` | instruction |
| G6 | "Stop and show the prompts and the number of images"; spend gates; missing key → stop | Gates, `references/print-pack.md` step 3; illustrator G3 | instruction + illustrator `--dry-run` |
| G7 | Privacy: no name, school or photo in anything sent out | Gates | instruction |
| G8 | "Verify by looking: render the pages to PNG and read them" | Gates, print-pack step 5, publisher G2 | instruction |
| G9 | `pdfinfo` exactly N pages, A4 | Gates, practice-sheet Workflow 5 | instruction + `pdfinfo` |
| G10 | "Show the format first" (one sample sheet) | practice-sheet Workflow 3 | instruction |
| G11 | "Only for the chapters the user names" | practice-sheet Workflow 1 | instruction |
| G12 | "Move to the next chapter only when its check is passed" | Procedure 8 | instruction |
| G13 | "Honest limits… never a replacement for a teacher, therapist or doctor" | Gates | instruction |
| G14 | content-studio research + QA gates (claims with verbatim quotes, tiers, independent QA, no untagged facts) | `scripts/factcheck.py`, `references/fact-check.md` | script + independent subagent |
| G15 | read.pdf exactly 2 pages (squeezed: small type, small pictures, hand-drawn concept illustration); exercises.pdf at most 4 | Gates, `references/school-style/school-style.md` | script (`check_chapter.py` page, type-size, picture-size and `\concept` checks) |
| G16 | Each lesson builds on the syllabus and the previous chapter | Gates, guide `## Builds on` | script (`check_chapter.py` guide + 25% word carry-over checks) |
| G17 | Grammar right everywhere it is printed; independent review | Gates, `references/school-style/school-style.md` "Grammar" | script (`check_grammar.py`, run by `check_chapter.py`) + fresh-agent review file with hash |
| G18 | German written natively, never word by word | Gates, `references/german-native.md` | script (`german-native.md` rows, calques, gender articles) + separate native-German pass |
| G19 | Research first: material starts from `learning/research/latest/` | Procedure (Research first), Gates, guide `## Research` | script (`check_research.py`, run by `check_chapter.py`) |

## Changes made for a public repo

- Everything identifying the original learner (age, diagnosis, family, city, file paths of a real course)
  is removed. The calm-page rules stay as general rules; learner-specific rules now go in the course's
  `COURSE.md`, never in the skill.
- The template no longer needs the original course's images: `\pic` draws a labelled placeholder when an
  image is missing, so `templates/practice-sheet.tex` compiles on its own (checked: 4 A4 pages).
- The course tracker file is `COURSE.md` (was `CLAUDE.md`, a Claude Code auto-load file).
- "Corrections update this skill" now uses Hermes `skill_manage`; general rules only.

## Added for the biology course (the tools chapter 1 was built with)

- `references/chapter-format.md`: the approved chapter structure (syllabus quote, big question, "How it
  works" for the film, words to know, exam practice with school command words, model answers in two languages).
- `templates/science-practice.tex`: the 6-page science sheet (picture pages, teaching pages, school-style test);
  compiles on its own to 6 A4 pages (tested).
- `references/film-recipe.md` + `references/film-example/` (legend, scene brief, the shared 3D rig, one scene)
  from the approved chapter-1 film; learner details removed.
- Exercise art: the course folder's one-off `trim.py`/`crop.py` became `illustrator/scripts/art_tools.py`
  (`trim`, `crop`, `style-ref`), tested.

## Added for the school style (1.2.0)

- `references/school-style/`: the fixed learner-facing look (`school.sty`, Lexend + licence, 33 pictures and their drawing
  source, chapter templates, `new_chapter.py`, `check_chapter.py`, `cut_pictures.py`). SKILL.md Procedure 7b.
- G8 gains a script half: `check_chapter.py` fails raw colour, a missing theme table or colour key, unused roles, repeated or
  missing pictures, odd page counts, not-A4 and exercise words that `read.pdf` never shows (G9 and THE RULE); looking at every
  page stays an instruction.
- Learner details removed: the source's parent quotes, course names and dated corrections are not carried over; the
  corrections rule is the existing "Corrections update the skill" (general rules only).

- 1.4.1: `check_grammar.py` reads the bold role macros (the template's task C had printed `he · like · cats`; fixed), refuses a where-subject-verb scramble, keeps audit verdicts of unchanged sentences, adds `answers-extra.txt`.
- 1.4.0: G17 (grammar right everywhere it is printed, independent review) and G18 (German written natively by a separate pass, never word by word), script-checked by `check_grammar.py`; task snippet C no longer prints dictionary-form verbs; `references/german-native.md`.
- 1.3.0: G15 (read.pdf exactly 2 squeezed pages, exercises.pdf at most 4) and G16 (builds on the syllabus and the previous chapter), both script-checked; the school-style template is now 2 + 2 pages with a hand-drawn `\concept` illustration.
- 1.2.1: the school-style header says what the document is (`\documentkind`: Learning / Exercises); `check_chapter.py` fails a chapter without it.

## Not carried over yet

- content-studio's film stage, packaging and its `content` CLI state machine (needs motion-studio).
- Extra outputs: play-world, stem, audiobook, animator, editor. Procedure 6 tells the agent to use an
  installed skill or say it is missing, as the source did. Films: the `motion-studio` skill.
- Telegram delivery: Hermes's own messaging gateway replaces the `/telegram:media` offer.
- 1.5.0: G19 research first (`check_research.py`, `## Research` in the guide); time words and a German column order in the school style; nine pictures.
