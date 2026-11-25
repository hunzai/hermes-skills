# Script format

```
# Film title
## Scene 1 — Title
**Title:** "Factors" | de: "Teiler" | sum: "18 : 6 = 3"  (optional, usually scene 1 only: the card then shows this concept heading, its word in the second on-screen language and one worked sum instead of the question, which is still spoken; give the card an exact picture of the sum with `card.art` + `card.grid` {cols, rows, count, aisle, rot} in `spec.json`, e.g. 3 rows of 6 seats for 18 : 6 = 3)
**Card:** "The first sentence of this chapter's narration, word for word" | object: vault  (a film with a second on-screen language adds `| de: "the same sentence in German"`; it is drawn under the question, not spoken)
**Narration:** One or more paragraphs; bullet and numbered lists are spoken as sentences.
**On screen (0:00–0:35) — optional frame note:**
1. **"trigger phrase"** — what appears, how it moves
2. **Step 1** — ...
**Key facts:** figures with sources        (also: Title card, Final card, Note for accuracy)
## Sources                                  (not a scene — shown in the end card)
**Group name**
- [Source name — what it supports](https://url)
```

- Scene heading: `## Scene N — Title` (em dash, en dash, colon or hyphen).
- **Every chapter must have a `**Card:**` line** (right under the heading). The film opens each chapter with a full-screen chapter card — ONE big question or statement and one drawing, nothing else — and the narrator **speaks that sentence while the card is shown**; the animation then answers it (sentences 2..n). Rules, enforced by `motion check` and `motion init`:
  - the card text is the narration's **first sentence, word for word**, at most 14 words — the chapter's one clear question or statement;
  - chapter n+1's first sentence picks up chapter n's closing sentence (shares a key word) — `motion check` warns when it does not;
  - tags are optional and are not drawn (kept only for the social package);
  - `object:` one of `bill gold barrel institution airliner chip ship bond coin press vault factory car house person`.
- Beats are numbered lines under `**On screen**`; the bold part is the narration trigger (a phrase that appears in the narration, or a label like "Step 1"); the rest is the visual direction.
- `(m:ss–m:ss)` is the intended slot; the real length comes from the narration audio, so scenes usually run longer.
- Every on-screen figure should appear in the beat text or **Key facts**; the authoring agent treats anything else as `[VERIFY]`.
- `motion init` rejects a script with no scenes, no narration, or no beats.
- `## Sources` is shown on the film's end card: group the links under `**Group name**` lines and write each item as `[Source name — what it supports](URL)` (the part before the dash is the headline, the part after it the one-line note, the URL's domain is shown). At most 7 items per group are shown; keep names short. `motion check` warns when the section or a dash-separated note is missing.
