# Book: input, layouts, theming, LaTeX that works

## Input and output

```
<project>/
  book.yaml                       # optional theme override (deep-merged over config.yaml)
  00_preface/chapter.md  images/<img>.jpg   # lowest NN = cover chapter
  01_<slug>/chapter.md   images/<img>.jpg
  ...
→ <project>/<slug>.md  <slug>.tex  <slug>.pdf  [<slug>-2col.pdf]
```

- The lowest-numbered chapter is front matter: its image is the cover, its H1 the book title
  (split on " — " into title and subtitle); `--front-matter-title` renames its heading.
- Title-page metadata from HTML comments at the top of the cover chapter:
  `<!-- subtitle: ... -->`, `<!-- epigraph: ... -->` (CLI flags override).
- Chapter sources and images are never modified. Legacy `visuals/images/` is also read.
- `tectonic` is taken from PATH, or a `./tectonic` binary found walking up from the input folder.

## Layouts

| Flag | Page shape | Use for |
|---|---|---|
| (default) | chapter-opener banner image + flowing prose | long-form books |
| `--two-column` | banner across, body in 2 columns | handouts |
| `--facing-plates` | text page + full-page caption-less plate | picture books |
| `--half-page` | image in the upper half, `::: bilingual` columns below | same-page bilingual picture books |

RTL/Urdu: `--lang ur` or any `::: ur` div loads `bidi` + a Nastaliq font. Font lookup:
`fonts.urdu.file` in config → `<walk-up>/fonts/NotoNastaliqUrdu-Regular.ttf`.

## Theming

Defaults in the skill's `config.yaml`: A4, Linux Libertine 11pt / 1.45 leading, 28/30 mm margins,
images 0.7 × text width, cream / charcoal / sage palette. Override any subset with `<project>/book.yaml`
or `--config <file>` (e.g. `image_width_frac: 1.0` for full-width pictures).

## Markdown features

H1 = chapter title, H2 sections, blockquotes, pipe tables, footnotes, raw LaTeX blocks, and fenced
divs mapped by the Lua filter: `::: bilingual` / `::: en` / `::: de` (side-by-side columns),
`::: oknotok` (two 1:1 images side by side).

## LaTeX snippets (definitions in a raw block in the first chapter)

````markdown
```{=latex}
\providecommand{\en}[1]{{\small\itshape #1}}
```
````

- Second-language line under a sentence: end the line with `\`, next line `\en{translation}`.
- Tick box (in a `| …` line block): `\noindent\fbox{\rule{0pt}{1.4ex}\hspace{1.4ex}}`. Never `- [ ]`.
- Writing line: `\rule{0pt}{24pt}\rule{0.85\textwidth}{0.3pt}`.
- Short blank inside a sentence: `\_\_\_\_` (an inline `\rule` wraps badly).
- Coloured tiles: `\definecolor{name}{RGB}{r,g,b}`, then
  `\fcolorbox{name}{white}{\parbox[c][h][c]{w}{\centering …}}` with `\setlength{\fboxrule}{1.6pt}`.
- Keep a table on one page: `\newpage` before it. Pipe-table column widths follow the dashes in the separator row.
- Two-language page titles: `# Meine Welt · My world`.
