# Practice set: one teaching page + 3 level pages, A4, two languages

The format a user approved after many rounds of corrections. Start from
`templates/practice-sheet.tex` (worked example: "multiples", planes and their engines). Copy it and
change the header, the text blocks, the pictures and the questions; do not redesign.

## Living rules

In the same turn you apply a correction to a sheet: fix the sheet, add a line to the corrections log
below, update "The format" (and the template if the LaTeX changed), and tell the user in one line that
the skill changed. A correction is never about one sheet only. Learner-specific rules go to the
course's `COURSE.md`, not here.

## Workflow

1. Only the chapters the user names. Read the chapter file, `COURSE.md` (learner, languages, interests)
   and these rules.
2. **Teaching page first, always.** Make it, check it, show it; exercises start after the idea is clear on it.
3. **Show the format first** (G10): build one sample in a temp folder, render it to PNG, look, show it;
   build the full set only after a yes.
4. Copy the template into `chNN-<slug>/exercises/` and build: `tectonic -X compile <file>.tex`.
5. Check (G9, G8): `pdfinfo` shows **exactly 4 pages** and `Page size: 595.28 x 841.89 pts (A4)`;
   `pdftoppm -png -r 90` and read every page: nothing cut off or overlapping (especially the header),
   columns line up, no single word or "yes / no" stranded on a line.
6. Everything for a chapter's exercises lives in `chNN-<slug>/exercises/`: the sheet (`NN-slug-practice.tex`
   + `.pdf`, then `-v2`, `-v3`; never overwrite an older version), `answers.md` for the adult, and `art/`
   (prompts, renders, composed scenes). Every `.tex` compiles on its own (preamble inlined).
7. Facts on the teaching page (definition, rule, example answers) pass the fact gate (G14) first.

## Teaching page (page 1)

The adult teaches the idea with it. One simple, real illustration from the learner's interests (an
object that truly fits: planes and their 2 engines for multiples, cookies on plates for remainders).

**Pictures from Replicate, counts by code.** Image models miscount (asked twice for 6 cookies per
plate, a model drew 5 both times). So render the scene with the containers **empty** (illustrator),
then place the exact number of objects with code (PIL: cut-out, soft shadow, fixed grid such as 2 rows
of 3) and count every object in the final image. The second picture is the same scene with **one**
change (13 instead of 12: one cookie in the tray). Words and numbers go on the page in LaTeX, never in
the painted image; overlay only number badges, braces and answer chips.

**Calm pages** (for learners who store whole scenes visually or are put off by clutter): one idea per
page and one change between two pictures; about 40 words per language; the same order every time
(equation → instruction → picture → what each number counts → second picture → rule), the instruction
repeated word for word above the second picture; lots of white space, nothing decorative. Fixed colour
meaning, never red, never "wrong": say what was done right ("You found 2. That is right.").

## The format

**Paper**: A4 portrait always (`\documentclass[11pt,a4paper]`), checked with `pdfinfo` on every build.

**Pages**: exactly four.
- Page 1 teaches: title → one literal line about the picture → illustration with its numbers →
  Definition box → "The rule is" box → "How to do it" bar → worked examples **A, B, C**, one per kind
  of question on pages 2–4, each with its finished answer, correct and incorrect case shown.
- Pages 2–4 are **Level 1, 2, 3** (green bar, 1–3 stars) → one calm line ("You need a pencil. Take your
  time.") → **4 questions**. Level 1 with pictures or a helper; Level 2 numbers with a small helper
  (count on: 4, 8, 12, □); Level 3 no helper.
- Under each question a grey hint names its example: "→ like A" (`$\rightarrow$`: the font has no → glyph).
- Fill each page; spread the space evenly.

**Science subjects: 6 pages** — 2 picture pages (each key word as a picture so its meaning is exact,
e.g. living vs non-living things in two frames; one picture per object on same-size cards: term,
second-language term in grey, 2–4 words of meaning), 2 teaching pages (the chapter's own example and
groups, labelled; key terms numbered; a check table with drawn yes/no marks; the trick case; a "How to
answer a test question" box that explains the command words), 2 test pages in the local school's
test style (tasks headed by the command word — e.g. Name / Nenne, Match / Ordne zu, Explain / Erkläre,
Give a reason / Begründe — points per task and a total, recall first, then explain, then an experiment).
Check how schools in that place and grade test before writing it, and say in `answers.md` what the
sources confirmed.

**Page 1 teaches every question — always.** List each question type on the level pages and point to the
example on page 1 that shows it done with **the same instruction words**. A question type page 1 does
not show is not allowed; a multi-step question gets the same scaffold page 1 used.

**Languages**: first language in the left column, second in the right (`paracol`, thin line between).
Never mix two languages on one line or in one box; each block sits level with its translation; each
column is complete on its own (its own dots, boxes and yes/no pills).

**Header**: `Grade N · Chapter NN · <unit>` left, the second-language school name of the unit right.
No "Practice", "Theme:" or subject name (the long version made the two headers overlap).

**Text: minimal, literal, accurate.** Each instruction says exactly what to do with the pencil ("Draw a
circle around each group of 2 dots", never "Ring every group"). Same verb for the same action; numbers
as digits; objects named exactly ("2 dots", not "groups of two").

**Subject terms**: a proper definition first ("A factor of a number divides the number with remainder
0"), then the rule with small numbers, then one rule sentence ("The rule is: …"). Use the school word
(remainder, factor, divide), not an everyday one ("left over").

**Pictures, not number lines** on the teaching page: show steps with objects (cookies on plates, a dashed
remainder tray) and small grouped-dot rows beside each division.

**Always a correct and an incorrect case**, built from the same numbers with one change (6 cookies in 2s,
remainder 0 → 7 cookies in 2s, remainder 1), never new numbers.

**Colour code** (same everywhere, never red): green = remainder 0 / "is a factor" / the number being
tested; gold = any other remainder; grey = "is not a factor" and the incorrect-example card; dots gold,
circles around groups green.

**Question cards**: numbered card (green badge, text hanging after it), write-in boxes (`\bx`), yes/no
pills (`\pill`), room to draw circles. **No answers on the sheet**; the key is `answers.md`.

## Corrections log

Generalised from the corrections that shaped this format (2026-11-25):

| Correction | Rule now |
|---|---|
| Minimal text; show the format before the whole PDF | Workflow 3 |
| Keep the two languages in two columns, never mixed | Languages |
| "Ring every group" is not a real instruction | Text: literal verbs |
| Add an incorrect example, from the same numbers with one change | Correct and incorrect case |
| Definition first, then the rule with simple numbers | Subject terms |
| Chapter name in the header, without "Practice" / "Theme:" | Header |
| No answers on the sheet | Question cards |
| Steps as objects and circles, not text or number lines | Pictures, not number lines |
| A learner was unsure of a question page 1 had not shown | Page 1 teaches every question |
| A learner got 12 : 6 = 2 and did not see why the remainder is 0 | Teaching page: answer counts plates, remainder counts the tray |
| Illustrations from Replicate with exact counts, calm style | Pictures from Replicate, counts by code |
| Exercises live under the chapter; only requested chapters | Workflow 1, 6 |
| One learning page + 3 levels is the format for every chapter | Pages |
| One fixed paper size for every sheet | Paper: A4 |
| Science: picture pages, teaching pages, school-style test | Science subjects |
