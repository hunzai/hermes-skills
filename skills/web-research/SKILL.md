---
name: web-research
description: >
  Research a topic into one clean, sourced markdown document (research.md plus
  a source manifest). Takes a topic or question, optionally grounded in URLs,
  local files or folders (.md/.txt/.pdf/.docx) or pasted text; reads every
  supplied source, searches the web where current or missing facts are needed,
  and never states a fact it could not confirm. Use when asked to "research
  this", "gather material on X", "pull these articles into a brief", or as the
  research step of a course, book or illustration project. Builds no PDF and
  renders no images.
version: 1.0.0
author: hunzai
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [Research, Writing, Sources]
    related_skills: [illustrator, learning-material]
    requires_toolsets: [web]
  house:
    risk: none
    gates: [G1, G2, G3]
    migrated_from: [researcher/research, firecrawl, perplexity]
required_environment_variables: []
---

# Web research → one research document

Produces content, not pixels: its single output is `<project>/research.md`, a document
that stands on its own and that `illustrator` or `learning-material` reads next.

## When to Use

- A topic, question or brief to turn into a researched document, with or without sources.
- A list of URLs or a folder of files to merge into one brief.
- Not for illustrating (use `illustrator`) or building a PDF (use `publisher`).

## Quick Reference

```bash
bash ${HERMES_SKILL_DIR}/scripts/setup.sh                 # once: venv with python-docx
PY=${HERMES_HOME:-$HOME/.hermes}/venvs/web-research/bin/python
$PY ${HERMES_SKILL_DIR}/scripts/ingest.py <file-or-folder> --out <project>/.research
```

Output contract (other skills depend on it):

```
<project>/
  research.md        # the deliverable: # Title, ordered sections, attributed claims
  .research/
    corpus.txt       # every supplied source, normalized (ingest.py)
    sources.json     # ordered manifest with char offsets for attribution
    web/             # pages fetched with web_extract, one .md per URL
    pasted.txt       # pasted text, when supplied
```

Use `outputs/<topic-slug>/` as `<project>` unless the user names a path.

## Procedure

1. **Gather supplied sources** (skip what was not given):
   - URLs → `web_extract` each one and save the markdown to `<project>/.research/web/<slug>.md`.
     Never fetch pages with ad-hoc `curl`.
   - Pasted text → write it to `<project>/.research/pasted.txt`.
   - Then run `ingest.py` over `.research/` and over every local file or folder supplied.
2. **Read the whole corpus** (`corpus.txt`, `sources.json`) before searching.
3. **Search the web** with `web_search` only where the topic needs current, external or missing
   facts; open the best results with `web_extract` and keep their URLs. For a broad question,
   split it into 2–4 sub-questions first and answer each from its own sources.
4. **Write `research.md`**: a `# Title`, then the topic developed as one readable narrative in
   ordered sections. Merge overlapping sources, split sprawling ones, prefer concrete, scene-able
   passages over abstract summary, and attribute claims that matter (`[n]` → a `## Sources` list).
5. End with `## What the sources do not show`: every point you could not confirm.

## Gates

- **G1 readable sources only** — if `ingest.py` fails (missing `pdftotext` or python-docx, unreadable
  file) relay the error and stop. Never paraphrase a source you could not read.
- **G2 no invented facts** — a claim without a source or search result is not written as fact; it goes
  under "What the sources do not show".
- **G3 tools, not workarounds** — URLs given but the `web` toolset is unavailable → stop and say so.
  Do not substitute hand-written HTTP calls or answer from memory.

## Pitfalls

- A link dump or a pile of excerpts is not a research document; synthesize.
- Search snippets are not sources; open the page before citing it.
- Old pages: note the publication date for anything time-sensitive.

## Verification

- `research.md` exists, starts with `# `, and every `[n]` has a matching entry under `## Sources`.
- `.research/sources.json` lists every supplied file; spot-check two claims against `corpus.txt`.
