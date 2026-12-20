# German written natively, never translated word by word (gate G18)

For every EN | DE course. Reason: German made from the English words by the builder goes wrong in predictable ways: dictionary-form verbs printed in a
prompt (`sie · haben · ein Ticket` for "she has a ticket"), scrambles that are already correct German, `Sie ___`, bare `Was haben sie?`
("what is wrong with them?"), `Ich bin kalt`. The learner copies what is printed, so German must be written natively, from the meaning.

## The rule

1. **The German is written by a separate native-German pass, from the meaning.** Not by the builder who wrote the English, and not
   from the English words. The writer sees only the English sentence, the picture / situation and the learner's level; it writes what a
   German parent would say in that situation. Different structure, other words, another preposition: all wanted.
2. **A file proves it:** `check_grammar.py <chapter> --write-brief` writes `german-native.md` (English sentences, picture name,
   empty German columns, instructions). A FRESH agent (Claude Code: the Agent tool; Hermes: a separate delegated call) that sees ONLY
   that file fills: German, a literal English back-translation of ITS German, the nouns with article and gender, a note
   (`idiom: …` when the structure is not the English one; `CHANGE: …` when the English itself should change), and the `Writer:` line.
3. **The tex uses exactly that German.** `check_chapter.py` fails when a printed sentence has no row, when the printed German differs
   from the row, when there is no `Writer:` line. If the writer says `CHANGE`, change the English (and the picture if needed) and ask the
   writer again; never keep an English sentence German cannot say naturally.
4. **A different structure is not an error.** The pair check (same person, same verb) is skipped for a row whose note starts with
   `idiom:`, so `I am cold` / `Mir ist kalt` can be taught on purpose, with the contrast shown in read.pdf.
5. **Script checks on every printed German cell** (`check_grammar.py`): known English-pattern calques (see below); gender of the nouns the
   writer listed: article ↔ gender, `am/im/zum/vom/beim` only with der/das nouns, `zur` only with die nouns, the masculine object after
   haben/mögen/sehen/… in the accusative (`einen Koffer`, not `ein Koffer`); a noun written with a small letter, also in a scramble.
6. **Then the independent grammar audit** (G17, `grammar-audit.md`) reviews English and German again, as a second pair of eyes.

## Writer's checklist (also in the brief)

- Meaning and situation first. Say it the way a parent says it to a 12-year-old: short, present tense, du.
- Verb in 2nd place in a main clause; verb last in a subordinate clause (`weil`, `dass`, `wenn`); separable verbs split
  (`Ich stehe um 7 Uhr auf.`); with a modal the second verb goes last (`Ich kann schwimmen.`).
- Nouns: capital letter, the right article for the gender, the right case (accusative object: `den / einen` for der-nouns, `die/eine`,
  `das/ein` unchanged; dative after `in/an/auf/bei/mit/von/zu/aus/nach` when "where"; `am = an dem`, `im = in dem`, `zum = zu dem`,
  `zur = zu der`). Plurals as the dictionary gives them (Duden / DWDS: look up, never guess).
- `sie` = she, they; `Sie` = formal you or a sentence start: the verb tells which (`sie hat` / `sie haben`). A learner sentence never
  needs formal `Sie`.
- Negation: `nicht` (verb, adjective) / `kein-` (a noun with ein-).
- Questions: the verb is first or after the W-word (`Wo ist er?`, `Was hast du?`, `Hast du ein Zelt?`).
- Order of the middle part: time, reason, manner, place (`Ich fahre morgen mit dem Bus zur Schule.`).
- If unsure of a gender, a plural, a case or a collocation: look it up in DWDS or Duden; never fill from the English.

## English patterns that are NOT said that way in German (script calques + more)

| English | NOT (word by word) | Native German |
|---|---|---|
| I am cold / warm / hot | Ich bin kalt | Mir ist kalt / Mir ist warm / Mir ist heiß |
| I am 12 | Ich bin 12 · Ich habe 12 Jahre | Ich bin zwölf Jahre alt |
| I am fine | Ich bin gut | Mir geht es gut |
| How are you? | Wie bist du? | Wie geht es dir? |
| What is your name? | Was ist dein Name? | Wie heißt du? |
| I like playing football | Ich mag spielen Fußball | Ich spiele gern Fußball |
| I like football (the thing) | Ich mag Fußball | Ich mag Fußball (fine) / Fußball gefällt mir |
| I am hungry / thirsty / afraid | Ich bin ein Hunger | Ich habe Hunger / Durst / Angst |
| I go to school | Ich gehe in die Schule / zu die Schule | Ich gehe zur Schule (Weg) / Ich bin in der Schule (Ort) |
| I go to sleep | Ich gehe zu schlafen | Ich gehe schlafen |
| on Monday | in Montag | am Montag |
| at the airport / gate / beach | beim / an dem … | am Flughafen / am Gate / am Strand |
| on the S-Bahn / bus | auf der S-Bahn | in der S-Bahn / im Bus |
| I have breakfast / a bath | Ich habe Frühstück | Ich frühstücke / Ich bade |
| I have a good time | Ich habe eine gute Zeit | Ich habe Spaß |
| It makes sense | Es macht Sinn | Das ergibt Sinn |
| She is tired (a person) | — | Sie ist müde (fine). A mountain is not tired (picture-book joke: avoid) |

## Scrambles and gaps (German side)

- A scrambled German sentence must not be a correct sentence itself: the main clause's verb is in 2nd place, so `Sterne mag sie`
  and `aufgeregt sind wir` are correct and give two right answers. Put the verb last or third; all words small except nouns.
- `Sie ___` is never a gap (hat or haben?). Use er, es, du, ich, wir, a name, or give the verb.

## How the pipeline runs (every chapter)

1. English design (theme, structure, the one new idea, pictures) → `read.tex` / `exercises.tex` with the English; the German cells
   hold a draft or `?`. 2. `check_grammar.py <ch> --write-brief`. 3. Fresh native-German pass fills `german-native.md`.
4. Put the German of that file into the tex (if `CHANGE`, fix the English first, regenerate, ask again). 5. `check_grammar.py <ch>`
   until no NATIVE / SUBJECT-VERB / PAIR FAIL. 6. `--write-audit` + independent reviewer. 7. `check_chapter.py` PASS. 8. Look at every page.
