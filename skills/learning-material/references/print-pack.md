# Print pack: one lesson as a PDF

One pack = everything for one lesson (or week): a sheet for the adult, the learner's pages,
pictures, and a short sheet to record how it went. Label every page with who it is for.

## Folder

```
learning/<course>/chNN-<slug>/print/dayNN/
  book.yaml                      # image_width_frac: 1.0  (full-width pictures)
  00_<slug>/chapter.md           # lowest NN = cover + adult sheet
  01_<slug>/chapter.md
  01_<slug>/prompts/<name>.json  # one Replicate request body per picture
  01_<slug>/images/<name>.jpg    # rendered by illustrator, same stem
  dayNN.pdf
```

The H1 of the lowest-numbered chapter is the PDF title (split on " — ").

## Steps

1. Read the day in the chapter file and all feedback in `PROGRESS.md`. Reuse the learner's own
   words and places; slow down where the last pack was too hard.
2. Write the chapters. LaTeX snippets that compile: the `publisher` skill's `references/book.md`.
3. Pictures: prompt JSON = bare request body, e.g. `{"prompt": "…", "aspect_ratio": "4:3", "resolution": "2K"}`.
   Several clear, separate events when the picture tells a story; no text in the image unless a
   sign is needed. **Gate G6**: show the prompts and the image count, wait for a yes, then render
   with `illustrator` (run it yourself; it skips images that already exist).
4. Build with `publisher`, always with `--lang` and `--output`:
   `$PY $B --input . --lang en --front-matter-title "Parent sheet for day N" --output dayNN.pdf`.
   Pages are numbered from the cover, so the adult sheet can refer to printed page numbers.
5. **Gate G8/G9**: `pdfinfo dayNN.pdf`, `pdftoppm -r 50 -png dayNN.pdf <tmp>/p`, read every PNG;
   `pdftotext -layout dayNN.pdf -` for wording.
6. `PROGRESS.md`: status `built`. Offer to send the PDF through the user's messaging channel.

## Corrections log

| Date | Correction | Rule now |
|---|---|---|
| 2026-11-25 | (migrated baseline) | rules above |
