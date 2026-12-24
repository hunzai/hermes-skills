---
name: publisher
description: >
  Typeset printable A4 PDFs with pandoc + tectonic. `book`: a folder of
  NN_<slug>/chapter.md chapters with images → a calm A4 book (chapter-opener,
  two-column, facing-plates or half-page bilingual layouts; RTL/Urdu aware;
  theme via book.yaml). `sheet`: one markdown list of numbered questions → a
  minimal A4 worksheet or answer key. Every PDF is checked by rendering its
  pages and looking at them. Use when asked to "build the book PDF", "compile
  this book", "make a printable PDF", "print these questions", "worksheet" or
  "answer key PDF".
version: 1.0.1
author: hunzai
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [PDF, Books, Worksheets, LaTeX, Printing]
    related_skills: [illustrator, learning-material]
    requires_toolsets: [terminal]
  house:
    risk: none
    gates: [G1, G2]
    migrated_from: [publisher/book, publisher/sheet]
required_environment_variables: []
---

# Publisher: markdown → A4 PDF

Compiles only. Images must already exist (`illustrator`); chapters must already be written.
Needs `pandoc`, `tectonic` and `pdftoppm`/`pdfinfo` (poppler-utils) on PATH.

## When to Use

- A chaptered folder → book PDF (`build.py`).
- A list of numbered questions → one-page worksheet or answer key (`sheet.py`).
- Not for single-chapter previews: build the whole book, it is fast.

## Quick Reference

```bash
bash ${HERMES_SKILL_DIR}/scripts/setup.sh       # once: venv with PyYAML; checks pandoc + tectonic
PY=${HERMES_HOME:-$HOME/.hermes}/venvs/publisher/bin/python
B=${HERMES_SKILL_DIR}/scripts/build.py
$PY $B --input <project>/ --lang en --output <project>/<name>.pdf
$PY $B --input <project>/ --two-column | --facing-plates | --half-page
$PY $B --input <project>/ --md-only | --tex-only
$PY $B --input <project>/ --config theme.yaml --subtitle "..." --epigraph "..." --author "..."
python3 ${HERMES_SKILL_DIR}/scripts/sheet.py --input questions.md --output questions.pdf --one-page
python3 ${HERMES_SKILL_DIR}/scripts/sheet.py --input answers.md --output answers.pdf --answers
```

Book input, layouts, theming and markdown features: `references/book.md`. Sheet input: `references/sheet.md`.

## Procedure

1. Run `setup.sh` once; if it reports a missing binary, stop and tell the user which.
2. Book: give `--lang` and `--output` explicitly (otherwise both are guessed from folder names).
   Sheet: one `# Title`, numbered items, `<!-- lines: N -->` per item where needed.
3. Build.
4. Check (G2), fix the source, rebuild, check again.

## Gates

- **G1 real metadata** — an epigraph must be a real, attributed quote supplied or confirmed by the user; never invent one.
- **G2 look before handing over** — `pdfinfo <pdf>` (page count, A4 = 595.28 x 841.89 pts), then
  `pdftoppm -r 60 -png <pdf> <tmp>/p` and open every page image: nothing cut off or overlapping,
  pictures where they belong, the right language on each page. A sheet built with `--one-page` exits 1
  if it runs to a second page: shorten it, never ignore it.

## Pitfalls

- `- [ ]` task lists do not compile; use a LaTeX tick box (see `references/book.md`).
- `bidi` (RTL) overrides `titlesec`: prefer `--half-page` for RTL picture books.
- The build overwrites `<slug>.pdf` in place: give `--output` with a new name to keep an earlier version.

## Verification

- `pdfinfo` shows the expected page count and A4 size.
- Every page image was opened and read (G2); say which page you fixed, if any.
