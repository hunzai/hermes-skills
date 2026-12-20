# School style — one fixed look for all learner-facing material

**One look, fixed.** Every `read.pdf` and `exercises.pdf` for a child (language, maths, biology, any course) built in this
style uses it as it is. A chapter never restyles it; fix the style once in `school.sty` and refresh the course. Old chapters
keep the look they were built in until the adult asks for a rebuild.

Why this look: boxed tiles, one font size everywhere and repeated pictures were tried and rejected; a school-book page (mixed type sizes, no frames, one picture per item, colour only for sentence parts, Lexend) reads cleanest for a young or easily overloaded reader.

## The look (all of it is in `school.sty`; do not copy values into a chapter)

| Part | Rule |
|---|---|
| Page | A4, margins 15 mm, header band 40 mm, footer `page / total` in grey |
| Font | **Lexend** regular + bold (free, SIL OFL; files in `fonts/`, licence `fonts/OFL.txt`) |
| Header | ink circle with the chapter number; the big heading (31 pt bold, **English left, German right**) says **what the document is**: `\documentkind{Learning}{Lernen}` on read.pdf, `\documentkind{Exercises}{Übungen}` on exercises.pdf (the same on every page); under it a small line with the chapter title and, on read pages, the page part (`\sectionis{Examples}{Beispiele}`, `{How to do it}{So geht es}`); one ink rule. No coloured band. The check fails a chapter without `\documentkind` or with the same kind in both files |
| Sizes (mixed on purpose) | exercises: sentences 18.5 pt · instructions 14 pt bold · hints and numbers 11 pt grey; read.pdf is squeezed with `\readmode` (see Page budget below) |
| Rows | picture 24 mm column · English 73 mm · German 74 mm, one pair per row (two-language courses; the macros take the two languages as two arguments). Examples: small rows `\srow` (14 pt, 13 mm picture); exercises and worked examples: `\row` (18.5 pt, 17 mm picture) |
| No boxes round text | no tiles, no frames, no fills. Sentences are plain text; answer places are writing lines |
| Writing line | solid base line + dotted guide line above it (`\wl{len}`); worked answers sit on the line (`\wla`) |
| Rule text | no REMEMBER box; the theme table shows the rule. If a rule needs words, `\merke{EN}{DE}` (grey bar, no frame) is available but not the default |
| Task badges | ink circle with A, B, C …; English instruction left, German instruction at the German column (`\task`) |
| Colour | **only sentence parts and the chapter's theme roles** (below). Header, badges, bars, numbers are ink or grey |
| Pictures | **one picture per item**, never repeated on a page; two copies only when the task is counting. A word keeps its picture from read.pdf to exercises.pdf (it is the hint). Pictures replace "Word: …" cue lines in exercises |

## Colour = roles, one source (how the colours stay the same everywhere)

Every chapter shows its main theme (verbs, adjectives …) as a table, in the same colours as
in all the reading and all the exercises. This is enforced in four layers so it cannot drift:

1. **Roles are defined once**, in `school.sty` (`\defrole{key}{hex}{EN}{DE}`): `who` blue, `verb` red, `rest` grey,
   `verb2` dark red, `when` green, `where` gold, `adj` purple, `noun` teal. Red is only ever the verb. A course may keep its own colour code in its `COURSE.md`; change the roles once in
   `school.sty`, never per chapter.
2. **`theme.tex` per chapter** (`\themetitle`, `\useroles`, one `\themerow` per role) is `\input` by **both**
   `read.tex` and `exercises.tex`. Text is coloured only with `\role{key}{text}` (`\W \V \R` for who / verb / rest).
   A role that is not enabled in `theme.tex` stops the build.
3. **The theme table (`\themetable`) is the first thing on read.pdf page 1**, built from the same `theme.tex` as a real
   grammar table: the chapter's theme as the heading (EN | DE), the **proper grammar names as column headings** in
   their colours (pronoun / Pronomen, verb / Verb, noun / Nomen, article / Artikel, adjective / Adjektiv …, set with
   `\rolelabel`), and 4–6 example sentences cut into those columns (`\themesent`), English block left, German block
   right. Under it: a one-line say-it hint and the small-type example sentences with pictures (`\srow`). There is no
   REMEMBER box; the table is the rule. The exercises start with a
   one-line colour key (`\themekey`) with the same grammar names.
4. **`scripts/check_chapter.py`** fails the chapter when: a chapter file uses `\color`/`\textcolor`/`\colorbox`
   directly; the table is not on read page 1; the key is not on exercises page 1; an enabled role is unused in
   read or in exercises; exercises use a role read does not; a picture repeats on a page or is missing.

Choosing roles for a chapter: use the fewest that carry the lesson (2–4); name them with the correct grammar term,
not "who / rest" (who / when / where only when the chapter is about sentence questions). A grammar-theme chapter (verbs, adjectives,
nouns …) gives that theme its role colour and shows **every** example of it in that colour, in both languages,
in read and exercises. Do not colour anything else. Never use red for anything but the verb.

## Building a chapter

```
python3 ${HERMES_SKILL_DIR}/references/school-style/scripts/new_chapter.py learning/<course> chNN-slug --num N --en "…" --de "…"
```
This refreshes `<course-dir>/school/` (`school.sty`, `fonts/`, pictures) and creates `chNN-slug/` with `theme.tex`,
`read.tex`, `exercises.tex` and the guide `chNN-slug.md` from `templates/` (a complete, working 2 + 2 page example chapter, with
the page pattern: p1 theme table + concept illustration + 12 small example rows, p2 more examples + one
worked example of **every** exercise type). Then, in this order (THE RULE):

1. Write `theme.tex`. 2. Fill `## Builds on` in the guide (syllabus row, previous chapter, what comes back, the one new idea).
3. Write `read.tex` (replace all example content; exactly 2 pages; read.pdf is finished first). 4. Write the coverage table in
`chNN-slug.md`, then `exercises.tex` (2 or 4 pages, as many items as fit).
5. Delete the `TEMPLATE-CONTENT` lines; name every question word / do / not / can under `## New structures` in the guide.
6. **German + grammar:** `check_grammar.py <course-dir>/chNN-slug --write-brief`, a fresh native-German pass fills `german-native.md`
   (it sees only that file), print exactly its German (section "German is written natively"); `check_grammar.py` until no FAIL;
   `--write-audit` and the independent review (section "Grammar"). 7. `python3 …/scripts/check_chapter.py <course-dir>/chNN-slug`
   until PASS. 8. **Look at every page** (`pdftoppm -r 60 -png`): no wrapped sentence, no gap, picture matches the word, colours as the
   table says. The check proves the rules; only looking proves the page. 9. Update `PROGRESS.md`.

Allow-list: words that are allowed in exercises without being in read.pdf (page titles, say-it line) are built in;
chapter specifics go in `chNN-slug/check-allow.txt`, one word per line, each justified in the guide.

## Pictures

- Library: `pics/*.png` (transparent, 384 × 384, sketch look: soft colour fill + hand-drawn ink outline). 33 now:
  apple banana beach book cat chocolate cloud cookie dog dome face football gate mountain mountain_sleepy music piano pizza plane planet rocket snow speaker star suitcase tent ticket towel tower train water wave window.
  **A full chapter needs a distinct picture per item (about 30-40): draw what is missing before writing the chapter.**
- Source: `pictures/drawings.tsx` (each picture is a list of paths in a 200 × 200 box; `sketchPicture(i)`) and
  `pictures/scene.tsx` (15 pictures per scene, `PAGE` constant). Free: the `motion-studio` skill's drawing engine, no
  Replicate.
- Add pictures: append to `PICTURES` in `drawings.tsx` → make a silent film once (any one-scene silent script, following the `motion-studio` skill) → put `drawings.tsx` in that folder and
  `scene.tsx` into the scene folder (set `PAGE`) → `motion build <film> --scene 1` → `motion probe <film> --scene 1 --at 5`
  → `python3 ${HERMES_SKILL_DIR}/references/school-style/scripts/cut_pictures.py <probes/at_005.00.png> pictures/drawings.tsx pics --page N --only name1,name2`
  → copy the new PNGs to `pics/` here and run `new_chapter.py <course-dir>` to refresh the course.
  Delete the try-out film afterwards (try-out runs are removed once the pictures are cut).
- Look at every new picture on cream paper at 17 mm: clear silhouette, enough contrast (outline colour on white,
  pale objects get an `edge`), no red unless the thing is red (red is the verb colour: avoid red-dominant
  pictures where the colour code matters — pepperoni and tomato are brown/orange here).
- No faces of real people, no names, no text inside pictures.

## Page budget and squeeze (gated, 2026-12-19: "squeeze learning material in 2 pages, small fonts, small images, hand-style illustrations; exercises max 4 pages")

| Part | Rule | Gate in `check_chapter.py` |
|---|---|---|
| read.pdf | **exactly 2 pages** | FAIL otherwise |
| exercises.pdf | **at most 4 pages**, even (2 or 4); as many items as fit | FAIL otherwise |
| Type | `\readmode` in `read.tex`: sentences 12.5 pt, example rows 12 pt, theme table 12 pt; body type never over 14 pt | FAIL over 14 pt (measured in the PDF) |
| Pictures | row pictures 8.5-10 mm in read.pdf (at most 11 mm); exercises keep 17 mm hints | FAIL over 11 mm in read.pdf |
| Hand-drawn concept | at least one `\concept{pic}{pic or none}{pic}{EN x3}{DE x3}` per read.pdf: pictures joined by wobbly hand-drawn arrows, labels in role colours, explaining the chapter's idea (who → verb → rest, one thing grows into another …). More concept illustrations are welcome where a new idea needs one; draw new pictures when the library lacks them | FAIL when none |
| Builds on | the chapter guide `chNN-slug.md` (created by `new_chapter.py`) has `## Builds on` naming the **syllabus row** and the **previous chapter's folder**, what comes back, and the one new idea; the course folder has `syllabus.md`; read.pdf reuses at least 25% of the previous read.pdf's words | FAIL otherwise |

`\readmode` also shrinks the task badges, the writing lines and the row gaps, so a page holds the theme table, the concept
illustration, about 15 example rows and a worked example of every task type. A lesson that needs more than 2 pages is
carrying too many ideas: cut the idea, not the type size.

## The same design on read pages AND exercise pages

The approved page-1 design is not only for reading. It applies to every page of both PDFs:

| Part | read.pdf | exercises.pdf |
|---|---|---|
| Theme | `\themetable` on page 1 (grammar names as columns, role colours) | `\themekey` on page 1 (same names, same colours) |
| Sentences | small `\srow` rows (14 pt, 13 mm picture) for examples; `\row` (18.5 pt, 17 mm picture) for the worked examples | `\row` rows with the picture as the hint; no boxes |
| Colour | `\W \V \R` only | `\W \V \R` on the printed parts of a sentence; the child's writing is plain ink on `\wl` lines |
| Pictures | one per item; each exercise picture also appears in read.pdf | one per item, never twice on a page |
| Numbers | fixed | `\nn` gives automatic item numbers (`\row{\nn}{pic}{EN}{DE}`) |

Task snippets (read.pdf shows one worked example of each with the answer written on the line via `\wla`; exercises use `\wl`):

- **A finish**: `\row{\nn}{pic}{\W{I} \V{am} \wl{34mm}.}{\W{Ich} \V{bin} \wl{34mm}.}`
- **B write the verb**: `\row{\nn}{pic}{\W{You} \wl{17mm} \R{at the gate}.}{...}` plus a `\hint` listing the verbs. One answer only:
  the rest must fit one verb (`at the gate` → are), or put the verb in brackets under the gap (`(like)`); the hint lists in
  English and German give the same persons (`am · are · is` ↔ `bin · bist · ist · sind`). German `Sie ___` is never a gap.
- **C whole sentence from words**: `\rowt{\nn}{pic}{\W{he} · \V{has} · \R{a ticket}}{\W{er} · \V{hat} · \R{ein Ticket}}` then
  `\rowline{\wl{70mm}}{\wl{70mm}}` and a `\rowline{\guide{pronoun}{verb}{noun · adj.}}{...}` guide line
  (the guide names are the theme table's grammar names). **The words are printed in the form the sentence needs** — never
  `he · have` (a wrong sentence in front of him) and never `er · haben`. The task is order, capital letter and full stop. Or give
  only the subject: `\Wb{He}` / `\Wb{er}`.
- **D put in order**: `\rowt{\nn}{pic}{\V{likes} \ \R{snow} \ \W{he}}{\R{Schnee} \ \W{er} \ \V{mag}}` then `\rowline{\wl{70mm}}{\wl{70mm}}`.
  All words small (only I, names and German nouns keep a capital: a capital on `He` shows where the sentence starts). The German
  scramble must NOT be a correct sentence: `Sterne mag sie`, `ein Klavier hat sie`, `aufgeregt sind wir` are correct German (verb
  in 2nd place) so there would be two right answers; put the verb last or third: `Schnee er mag`.
- **E answer a question**: `\rowt{\nn}{pic}{{\bfseries Where is he?}\newline{\hintt (at the gate)}}{...}` then a `\rowline`.
- **F translate**: `\row{\nn}{pic}{\W{You} \V{like} \R{songs}.}{\wl{70mm}}` (given side printed, other side a line).
- **G own sentences**: `\rowline{\W{I} \wl{52mm}}{\W{Ich} \wl{52mm}}`, three per who.
Page capacity at these sizes: about 4 A + 4 B on one page, 4 C or 5 D or 5 E per page, 7 F per page, 12 G lines.

## Grammar: nothing wrong is ever printed (gate G17)

Reason: a prompt that prints `she · have · a ticket` / `sie · haben · ein Ticket`, German scrambles that are already correct sentences,
verb gaps with two right answers and mismatched English/German hint lists all happened in practice. The learner copies what he or she
sees, so a wrong form anywhere teaches the mistake.

Rules (all but the last two are checked by `scripts/check_grammar.py`, which `check_chapter.py` runs):

1. **Subject and verb agree in every cell**, also in word prompts and scrambled words (`I am`, `you are`, `he/she/it is/has/-s`,
   `we/they are/have/like`; `ich bin/habe/mag`, `du bist/hast/magst`, `er/sie/es ist/hat/mag`, `wir/sie sind/haben/mögen`).
2. **English and German of a row are the same sentence:** same person and number, same verb. Different prepositions
   (`on the S-Bahn` / `in der S-Bahn`) are a different pair: avoid or teach.
3. **a/an**, a capital letter at the start of a sentence; German nouns capitalised, the right gender and case (`einen Koffer`).
4. **One correct answer.** Gap: the rest fits one verb, or the verb is in brackets. Scramble: small letters, not already a
   sentence (German verb not in 2nd place). Question: one natural answer (`Where is he? (at the gate)`). Finish-the-sentence gap
   (`I am ___`): the row's picture must decide the answer (tower → at the airport); the reviewer lists every word that would also fit and the
   picture must rule them out. A first review found such gaps open to 6 to 10 answers.
5. **Hint lists** (`am · are · is …` / `bin · bist …`, `Use: …`) cover the same persons in both languages and every form used.
6. **Only taught structures.** A question word, do/does, not, can is used only if the previous chapter's read.pdf showed it or the
   guide's `## New structures` names it (and read.pdf shows it first). A question that needs a different pronoun in the answer
   (`Where are you?` → `I am`) is a new skill: teach it with a worked example first.
7. **True and natural** sentences (`The mountain is tired` is a picture-book joke, not a fact for a literal reader).
8. **Independent review (not checkable by script, enforced by file):** `python3 scripts/check_grammar.py learning/<course>/chNN-slug --write-audit`
   lists every sentence in `grammar-audit.md` (four verdict columns). A fresh agent that sees ONLY that file fills every cell with `ok`
   or the problem; the builder fixes the tex and repeats from `--write-audit` until all `ok` and a `Reviewer:` line. The file carries a
   hash of the sentences: any later change makes the review stale and `check_chapter.py` fails.
Sentences that are right but that the script cannot know (an irregular verb, a name) go one per line into `chNN-slug/grammar-ok.txt`
after the reviewer agreed.

## German is written natively (gate G18)

Full rules, traps table and the writer's checklist: `../german-native.md`. In the building steps: after the English is designed, run
`check_grammar.py learning/<course>/chNN-slug --write-brief`, let a fresh native-German pass fill `german-native.md` (it sees only that
file), print exactly its German, regenerate and ask again when it writes `CHANGE:`. `check_grammar.py` fails on a printed sentence
without a row, on German that differs from the row, on calques (`Ich bin kalt`, `Ich mag spielen`, `Ich bin 12`), on article / gender
errors for the nouns the writer listed, and on a noun written small. A row whose note starts `idiom:` is exempt from the "same
person, same verb" pair check, because a different German structure is the point.

## Corrections

Rules learned from the adult's feedback go into the course's `COURSE.md` as dated lines, never into the skill. Only a fix to
the style itself (`school.sty`) is made here, once, for every course.

## Third-party

Lexend (SIL Open Font License 1.1) is bundled in `fonts/`; the licence is `fonts/OFL.txt`. The pictures in `pics/` and
`pictures/drawings.tsx` are original drawings released under this repository's MIT licence.
